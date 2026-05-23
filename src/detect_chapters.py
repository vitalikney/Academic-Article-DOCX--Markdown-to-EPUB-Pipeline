from __future__ import annotations

import regex as re

from .config import ChapterDetectionConfig
from .parse_docx import ParagraphBlock


LETTER_RE = re.compile(r"\p{L}")
PUNCT_RE = re.compile(r"[\p{P}]")


def uppercase_ratio(text: str) -> float:
    letters = LETTER_RE.findall(text)
    if not letters:
        return 0.0
    upper = [char for char in letters if char.upper() == char and char.lower() != char]
    return len(upper) / len(letters)


def is_likely_chapter(block: ParagraphBlock, config: ChapterDetectionConfig, manual: set[str] | None = None) -> bool:
    text = block.text.strip()
    if block.style == "PageMarker":
        return False
    if manual and text in manual:
        return True
    if config.mode == "manual":
        return False
    if len(text) > config.max_chars or len(text) < 3:
        return False
    if text.endswith((".", ";", ":")):
        return False
    tokens = text.split()
    bold_heading_fallback = block.mostly_bold and 1 <= len(tokens) <= 14 and not text.endswith((".", ","))
    if bold_heading_fallback:
        return True
    punctuation_count = len(PUNCT_RE.findall(text))
    if punctuation_count > max(3, len(text) // 20):
        return False
    ratio = uppercase_ratio(text)
    style_heading = block.style.lower().startswith("heading")
    bold_ok = block.mostly_bold or not config.require_bold_if_available
    return style_heading or (ratio >= config.uppercase_threshold and bold_ok)


def detect_chapter_indices(
    blocks: list[ParagraphBlock],
    config: ChapterDetectionConfig,
    manual_chapters: list[str] | None = None,
) -> list[int]:
    manual = {item.strip() for item in manual_chapters or [] if item and item.strip()}
    indices: list[int] = []
    for index, block in enumerate(blocks):
        if is_likely_chapter(block, config, manual):
            indices.append(index)
    if not indices:
        indices.insert(0, 0)
    elif indices[0] != 0:
        leading_blocks = blocks[: indices[0]]
        if any(block.style != "PageMarker" for block in leading_blocks):
            indices.insert(0, 0)
    return sorted(set(indices))


def split_chapters(blocks: list[ParagraphBlock], indices: list[int]) -> list[tuple[str, list[ParagraphBlock]]]:
    chapters: list[tuple[str, list[ParagraphBlock]]] = []
    for position, start in enumerate(indices):
        end = indices[position + 1] if position + 1 < len(indices) else len(blocks)
        title = blocks[start].text if start < len(blocks) else f"Chapter {position + 1}"
        body_start = start + 1 if start != 0 or len(indices) > 1 else start
        body = blocks[body_start:end]
        if position == 0 and start > 0 and all(block.style == "PageMarker" for block in blocks[:start]):
            body = [*blocks[:start], *body]
        if start == 0 and len(indices) == 1:
            title = "Text"
        chapters.append((title, body))
    return chapters
