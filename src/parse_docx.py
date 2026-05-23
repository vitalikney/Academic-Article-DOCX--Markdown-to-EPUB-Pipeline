from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from zipfile import ZipFile
import re
import xml.etree.ElementTree as ET

from docx import Document

from .utils import clean_text


@dataclass
class TextRun:
    text: str
    bold: bool = False
    italic: bool = False
    superscript: bool = False


@dataclass
class ParagraphBlock:
    text: str
    runs: list[TextRun] = field(default_factory=list)
    style: str = ""
    mostly_bold: bool = False


def _is_superscript(run) -> bool:
    font = run.font
    if font.superscript:
        return True
    try:
        return bool(run._element.rPr.vertAlign.val == "superscript")
    except AttributeError:
        return False


def parse_docx(path: Path) -> list[ParagraphBlock]:
    document = Document(str(path))
    blocks: list[ParagraphBlock] = []
    for paragraph in document.paragraphs:
        runs: list[TextRun] = []
        for run in paragraph.runs:
            if run.text:
                runs.append(
                    TextRun(
                        text=run.text,
                        bold=bool(run.bold),
                        italic=bool(run.italic),
                        superscript=_is_superscript(run),
                    )
                )
        text = clean_text("".join(run.text for run in runs) or paragraph.text)
        if not text:
            continue
        bold_chars = sum(len(run.text) for run in runs if run.bold)
        total_chars = sum(len(run.text) for run in runs if run.text.strip())
        blocks.append(
            ParagraphBlock(
                text=text,
                runs=runs or [TextRun(text=text)],
                style=paragraph.style.name if paragraph.style else "",
                mostly_bold=bool(total_chars and bold_chars / total_chars >= 0.55),
            )
        )
    return blocks


def extract_true_docx_footnotes(path: Path) -> dict[str, str]:
    """Best-effort extraction of Word footnotes from the raw DOCX package."""
    notes: dict[str, str] = {}
    if not path.exists():
        return notes
    try:
        with ZipFile(path) as archive:
            xml_bytes = archive.read("word/footnotes.xml")
    except (KeyError, OSError):
        return notes

    ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
    root = ET.fromstring(xml_bytes)
    for footnote in root.findall("w:footnote", ns):
        note_id = footnote.attrib.get(f"{{{ns['w']}}}id")
        if not note_id or note_id.startswith("-"):
            continue
        text_parts = [node.text for node in footnote.findall(".//w:t", ns) if node.text]
        text = clean_text(" ".join(text_parts))
        if text:
            notes[str(note_id)] = re.sub(r"^\d+\s*", "", text)
    return notes

