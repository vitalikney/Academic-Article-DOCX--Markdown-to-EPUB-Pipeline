from __future__ import annotations

import argparse
from pathlib import Path
import sys

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.build_epub import build_epub
from src.config import load_config, load_yaml
from src.detect_chapters import detect_chapter_indices, split_chapters
from src.detect_footnotes import split_endnotes
from src.extract_pdf_metadata import extract_pdf_metadata
from src.normalize_text import write_normalized_markdown
from src.parse_docx import extract_true_docx_footnotes, parse_docx
from src.parse_markdown import parse_markdown
from src.utils import merge_metadata
from src.validate_epub import internal_epub_checks, write_validation_report


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Convert an already translated DOCX or Markdown academic article into EPUB."
    )
    input_group = parser.add_mutually_exclusive_group()
    input_group.add_argument("--docx", type=Path, help="Translated DOCX file.")
    input_group.add_argument("--md", type=Path, help="Translated Markdown file.")
    parser.add_argument("--pdf", type=Path, default=Path("input/original.pdf"), help="Optional original PDF file.")
    parser.add_argument("--metadata", type=Path, default=Path("input/metadata.yml"), help="Optional metadata YAML.")
    parser.add_argument("--output", type=Path, default=Path("output/book.epub"), help="Output EPUB path.")
    parser.add_argument(
        "--report",
        type=Path,
        default=Path("output/validation_report.md"),
        help="Validation report path.",
    )
    parser.add_argument(
        "--normalized-md",
        type=Path,
        default=Path("output/normalized_translation.md"),
        help="Normalized Markdown output path.",
    )
    return parser.parse_args(argv)


def _resolve_input(args: argparse.Namespace) -> tuple[str, Path] | None:
    if args.docx:
        return "docx", args.docx
    if args.md:
        return "markdown", args.md

    default_docx = Path("input/translation.docx")
    default_md = Path("input/translation.md")
    docx_exists = default_docx.exists()
    md_exists = default_md.exists()
    if docx_exists and md_exists:
        print("Both input/translation.docx and input/translation.md exist. Pass --docx or --md explicitly.", file=sys.stderr)
        return None
    if docx_exists:
        return "docx", default_docx
    if md_exists:
        return "markdown", default_md
    print("No input found. Pass --docx input/translation.docx or --md input/translation.md.", file=sys.stderr)
    return None


def run(args: argparse.Namespace) -> int:
    warnings: list[str] = []
    resolved = _resolve_input(args)
    if resolved is None:
        return 2
    input_type, input_path = resolved
    if not input_path.exists():
        print(f"Input file not found: {input_path}", file=sys.stderr)
        return 2

    manual_metadata = load_yaml(args.metadata)
    auto_metadata = extract_pdf_metadata(args.pdf)
    if auto_metadata.get("pdf_metadata_warning"):
        warnings.append(str(auto_metadata.pop("pdf_metadata_warning")))
    metadata = merge_metadata(auto_metadata, manual_metadata)
    config = load_config(manual_metadata)

    true_notes: dict[str, str] = {}
    if input_type == "docx":
        blocks = parse_docx(input_path)
        true_notes = extract_true_docx_footnotes(input_path)
    else:
        blocks = parse_markdown(input_path)
    if not blocks:
        print(f"No paragraphs found in input file: {input_path}", file=sys.stderr)
        return 3

    footnotes = split_endnotes(blocks, true_notes)
    warnings.extend(footnotes.warnings)

    chapter_indices = detect_chapter_indices(
        footnotes.body_blocks,
        config.chapter_detection,
        manual_chapters=manual_metadata.get("chapters") or [],
    )
    chapters = split_chapters(footnotes.body_blocks, chapter_indices)
    write_normalized_markdown(chapters, args.normalized_md)

    build_epub(chapters, footnotes.notes, metadata, args.output)
    warnings.extend(internal_epub_checks(args.output))

    chapter_titles = [title for title, _ in chapters]
    write_validation_report(
        args.report,
        metadata,
        chapter_titles,
        footnotes.marker_count,
        len(footnotes.notes),
        warnings,
        args.output,
        input_type=input_type,
        input_path=input_path,
    )
    print(f"Wrote EPUB: {args.output}")
    print(f"Wrote validation report: {args.report}")
    if warnings:
        print(f"Completed with {len(warnings)} warning(s). See the validation report.")
    return 0


def main(argv: list[str] | None = None) -> int:
    return run(parse_args(argv))


if __name__ == "__main__":
    raise SystemExit(main())
