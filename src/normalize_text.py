from __future__ import annotations

from pathlib import Path

from .parse_docx import ParagraphBlock
from .utils import ensure_parent


def write_normalized_markdown(chapters: list[tuple[str, list[ParagraphBlock]]], output_path: Path) -> None:
    ensure_parent(output_path)
    lines: list[str] = []
    for title, blocks in chapters:
        lines.append(f"# {title}")
        lines.append("")
        for block in blocks:
            lines.append(block.text)
            lines.append("")
    output_path.write_text("\n".join(lines).strip() + "\n", encoding="utf-8")

