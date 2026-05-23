# Academic Article DOCX / Markdown to EPUB Pipeline

Local tool for turning an already translated DOCX or Markdown article into an EPUB with
metadata, chapter splitting, clickable endnotes, and a validation report.

This first milestone does not implement OpenAI API translation.

## Install

Create a virtual environment if you like, then install dependencies:

```powershell
pip install -r requirements.txt
```

## Inputs

Put files in `input/`:

- `translation.docx` for DOCX input, or `translation.md` for Markdown input.
- `metadata.yml` is recommended.
- `original.pdf` is optional and used only for best-effort metadata extraction.

Example `metadata.yml`:

```yaml
title: "Russian article title"
original_title: "Original English title"
authors:
  - "Author One"
  - "Author Two"
language: "ru"
publisher: "Personal EPUB edition"
date: "2008"
doi: "10.1080/example"
description: "Russian translation of an academic article for personal reading."
subject:
  - "international relations"
chapters:
  - "MANUAL CHAPTER TITLE"
```

Manual metadata overrides anything extracted from the PDF.

## Run DOCX Input

```powershell
python -m src.main --pdf input/original.pdf --docx input/translation.docx --metadata input/metadata.yml --output output/book.epub
```

## Run Markdown Input

```powershell
python -m src.main --pdf input/original.pdf --md input/translation.md --metadata input/metadata.yml --output output/book.epub
```

or:

```powershell
python src/main.py --help
```

The command writes:

- `output/book.epub`
- `output/normalized_translation.md`
- `output/validation_report.md`

## Notes And Limitations

- Chapter detection is heuristic. It prefers short, mostly uppercase headings,
  especially when the paragraph is mostly bold.
- Markdown chapter detection uses `#`, `##`, and `###` headings.
- Markdown page markers such as `[СТРАНИЦА 191]` or `[PAGE 191]` are preserved
  as page-marker paragraphs and are not treated as chapters.
- Markdown footnote markers such as `[^1]` and definitions such as
  `[^1]: Note text` become clickable EPUB endnotes.
- Endnotes are detected from a final notes section such as `NOTES`,
  `FOOTNOTES`, `SNOSKI`, `PRIMECHANIYA`, `СНОСКИ`, or `ПРИМЕЧАНИЯ`.
- If no notes heading exists, the tool tries to detect note-like paragraphs
  near the end of the document.
- True Word footnotes are extracted when present in `word/footnotes.xml`, but
  manually collected endnotes are the main supported workflow.
- The EPUB is checked internally. External validators such as epubcheck are not
  required for this milestone.
