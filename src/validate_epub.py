from __future__ import annotations

from pathlib import Path
from typing import Any
from zipfile import ZipFile

from .utils import ensure_parent, normalize_authors


def internal_epub_checks(epub_path: Path) -> list[str]:
    warnings: list[str] = []
    if not epub_path.exists():
        return [f"EPUB was not created: {epub_path}"]
    try:
        with ZipFile(epub_path) as archive:
            names = set(archive.namelist())
            if "mimetype" not in names:
                warnings.append("EPUB archive is missing mimetype.")
            if "META-INF/container.xml" not in names:
                warnings.append("EPUB archive is missing META-INF/container.xml.")
            if not any(name.endswith(".opf") for name in names):
                warnings.append("EPUB archive is missing an OPF package file.")
            if not any(name.endswith("nav.xhtml") for name in names):
                warnings.append("EPUB archive is missing navigation document.")
    except Exception as exc:  # noqa: BLE001
        warnings.append(f"Could not inspect EPUB archive: {exc}")
    return warnings


def write_validation_report(
    path: Path,
    metadata: dict[str, Any],
    chapter_titles: list[str],
    marker_count: int,
    note_count: int,
    warnings: list[str],
    epub_path: Path,
    input_type: str | None = None,
    input_path: Path | None = None,
) -> None:
    ensure_parent(path)
    authors = ", ".join(normalize_authors(metadata.get("authors"))) or "Unknown"
    warning_lines = "\n".join(f"- {warning}" for warning in warnings) if warnings else "None."
    chapter_lines = "\n".join(f"{index}. {title}" for index, title in enumerate(chapter_titles, start=1))
    status = "OK" if marker_count == note_count else "Check warnings"
    content = f"""# Validation Report

## Metadata

Title: {metadata.get("title", "Unknown")}
Authors: {authors}
DOI: {metadata.get("doi", "Not detected")}

## Input

Type: {input_type or "Unknown"}
Path: {input_path or "Unknown"}

## Chapters

Detected {len(chapter_titles)} chapters:

{chapter_lines}

## Footnotes

Body markers detected: {marker_count}
Footnote entries detected: {note_count}
Status: {status}

## Output

EPUB: {epub_path}

## Warnings

{warning_lines}
"""
    path.write_text(content, encoding="utf-8")
