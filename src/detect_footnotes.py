from __future__ import annotations

from dataclasses import dataclass, field
import re

from .parse_docx import ParagraphBlock
from .utils import clean_text


SUPERSCRIPT_DIGITS = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹", "0123456789")
MOJIBAKE_SUPERSCRIPT = {"В№": "1", "ВІ": "2", "Ві": "3"}
NOTE_HEADINGS = {
    "NOTES",
    "FOOTNOTES",
    "ENDNOTES",
    "SNOSKI",
    "PRIMECHANIYA",
    "СНОСКИ",
    "ПРИМЕЧАНИЯ",
}
NOTE_ENTRY_RE = re.compile(r"^\s*(?:\[\^?(\d{1,3})\]:?|\(?(\d{1,3})\)?[.)]?|([⁰¹²³⁴⁵⁶⁷⁸⁹]+)|([В][№Іі]))\s+(.+)$")
BRACKET_MARKER_RE = re.compile(r"\[(?:\^)?(\d{1,3})\]")
MARKDOWN_NOTE_ENTRY_RE = re.compile(r"^\s*\[\^(\d{1,3})\]:\s+")


@dataclass
class FootnoteData:
    body_blocks: list[ParagraphBlock]
    notes: dict[str, str] = field(default_factory=dict)
    marker_count: int = 0
    warnings: list[str] = field(default_factory=list)


def _normalize_note_id(value: str | None) -> str | None:
    if not value:
        return None
    if value in MOJIBAKE_SUPERSCRIPT:
        return MOJIBAKE_SUPERSCRIPT[value]
    translated = value.translate(SUPERSCRIPT_DIGITS)
    return translated if translated.isdigit() else None


def _is_notes_heading(text: str) -> bool:
    normalized = clean_text(text).upper()
    return normalized in NOTE_HEADINGS


def _parse_note_entry(text: str) -> tuple[str, str] | None:
    match = NOTE_ENTRY_RE.match(text)
    if not match:
        return None
    note_id = _normalize_note_id(next(group for group in match.groups()[:4] if group))
    if not note_id:
        return None
    return note_id, clean_text(match.group(5))


def _find_notes_start(blocks: list[ParagraphBlock]) -> tuple[int, bool] | None:
    for index, block in enumerate(blocks):
        if _is_notes_heading(block.text):
            return index + 1, True

    search_from = max(0, int(len(blocks) * 0.65))
    consecutive = 0
    first: int | None = None
    for index in range(search_from, len(blocks)):
        if _parse_note_entry(blocks[index].text):
            if MARKDOWN_NOTE_ENTRY_RE.match(blocks[index].text):
                return index, False
            consecutive += 1
            first = index if first is None else first
            if consecutive >= 2:
                return first, False
        elif consecutive:
            consecutive = 0
            first = None
    return None


def split_endnotes(blocks: list[ParagraphBlock], true_notes: dict[str, str] | None = None) -> FootnoteData:
    warnings: list[str] = []
    notes: dict[str, str] = dict(true_notes or {})
    start_info = _find_notes_start(blocks)
    body_blocks = blocks

    if start_info is not None:
        start, has_heading = start_info
        body_end = max(0, start - 1) if has_heading else start
        body_blocks = blocks[:body_end]
        current_id: str | None = None
        for block in blocks[start:]:
            parsed = _parse_note_entry(block.text)
            if parsed:
                current_id, text = parsed
                notes[current_id] = text
            elif current_id:
                notes[current_id] = clean_text(f"{notes[current_id]} {block.text}")
    elif not notes:
        warnings.append("No final notes section or true DOCX footnotes were detected.")

    marker_count = count_body_markers(body_blocks, set(notes))
    if notes and marker_count == 0:
        warnings.append("Footnote entries were found, but no matching body markers were detected.")
    if notes and marker_count != len(notes):
        warnings.append(f"Footnote marker count ({marker_count}) differs from note entry count ({len(notes)}).")

    return FootnoteData(body_blocks=body_blocks, notes=notes, marker_count=marker_count, warnings=warnings)


def count_body_markers(blocks: list[ParagraphBlock], note_ids: set[str]) -> int:
    if not note_ids:
        return 0
    count = 0
    for block in blocks:
        for run in block.runs:
            run_text = run.text.translate(SUPERSCRIPT_DIGITS)
            if run.superscript and run_text.strip().isdigit() and run_text.strip() in note_ids:
                count += 1
            for match in BRACKET_MARKER_RE.finditer(run.text):
                if match.group(1) in note_ids:
                    count += 1
            for source, normalized in MOJIBAKE_SUPERSCRIPT.items():
                if source in run.text and normalized in note_ids:
                    count += run.text.count(source)
    return count
