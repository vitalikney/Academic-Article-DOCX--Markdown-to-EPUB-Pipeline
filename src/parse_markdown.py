from __future__ import annotations

from pathlib import Path
import re

from .parse_docx import ParagraphBlock, TextRun
from .utils import clean_text


HEADING_RE = re.compile(r"^(#{1,3})\s+(.+?)\s*$")
PAGE_MARKER_RE = re.compile(r"^\[\s*(?:СТРАНИЦА|PAGE)\s+\d+\s*\]$", re.I)
BOLD_RE = re.compile(r"(\*\*|__)(.+?)\1")
ITALIC_RE = re.compile(r"(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)|(?<!_)_(?!_)(.+?)(?<!_)_(?!_)")


def _inline_runs(text: str) -> list[TextRun]:
    """Parse a small, conservative subset of Markdown inline emphasis."""
    runs: list[TextRun] = []
    cursor = 0
    for match in re.finditer(r"(\*\*|__)(.+?)\1|(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)|(?<!_)_(?!_)(.+?)(?<!_)_(?!_)", text):
        if match.start() > cursor:
            runs.append(TextRun(text=text[cursor : match.start()]))
        if match.group(2) is not None:
            runs.append(TextRun(text=match.group(2), bold=True))
        else:
            runs.append(TextRun(text=match.group(3) or match.group(4) or "", italic=True))
        cursor = match.end()
    if cursor < len(text):
        runs.append(TextRun(text=text[cursor:]))
    return runs or [TextRun(text=text)]


def _paragraphs(markdown: str) -> list[str]:
    chunks: list[str] = []
    current: list[str] = []
    for raw_line in markdown.splitlines():
        line = raw_line.rstrip()
        if not line.strip():
            if current:
                chunks.append(" ".join(item.strip() for item in current))
                current = []
            continue
        if HEADING_RE.match(line) or PAGE_MARKER_RE.match(line) or line.lstrip().startswith("[^"):
            if current:
                chunks.append(" ".join(item.strip() for item in current))
                current = []
            chunks.append(line.strip())
            continue
        current.append(line)
    if current:
        chunks.append(" ".join(item.strip() for item in current))
    return chunks


def parse_markdown(path: Path) -> list[ParagraphBlock]:
    markdown = path.read_text(encoding="utf-8-sig")
    blocks: list[ParagraphBlock] = []
    for chunk in _paragraphs(markdown):
        text = clean_text(chunk)
        if not text:
            continue
        heading = HEADING_RE.match(text)
        if heading:
            level = len(heading.group(1))
            title = clean_text(heading.group(2))
            blocks.append(
                ParagraphBlock(
                    text=title,
                    runs=[TextRun(title, bold=True)],
                    style=f"Heading {level}",
                    mostly_bold=True,
                )
            )
            continue
        if PAGE_MARKER_RE.match(text):
            blocks.append(ParagraphBlock(text=text, runs=[TextRun(text)], style="PageMarker"))
            continue
        blocks.append(ParagraphBlock(text=text, runs=_inline_runs(text)))
    return blocks
