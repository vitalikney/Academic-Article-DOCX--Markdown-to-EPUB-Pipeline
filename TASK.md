# TASK: Academic Article Translator / DOCX-or-Markdown-to-EPUB Pipeline

## Current Requirement Update

The pipeline must support both DOCX and Markdown input. DOCX input remains
supported with `--docx input/translation.docx`; Markdown input is additionally
supported with `--md input/translation.md`.

If both `input/translation.docx` and `input/translation.md` exist, use only the
file explicitly passed through the CLI.

Markdown input must support page markers such as `[СТРАНИЦА 191]`, headings
starting with `#`, `##`, or `###`, Markdown footnote markers such as `[^1]`,
and footnote definitions such as `[^1]: text`.

## Goal

Build a local Python project that automates my workflow for turning translated academic articles into EPUB files suitable for upload to Yandex Books.

The project should support this workflow:

1. Input:
   - original English article as PDF;
   - Russian translation as DOCX;
   - optional manual metadata YAML file.

2. Output:
   - clean EPUB file;
   - optional normalized DOCX/Markdown intermediate file;
   - validation report.

The immediate priority is NOT full automatic translation via API.

The first version must reliably convert an already translated DOCX into a high-quality EPUB.

Later, the project should be extendable to support automatic page-by-page translation through the OpenAI API.

---

## My Typical Input

I usually have:

- `input/original.pdf` — original English academic article.
- `input/translation.docx` — Russian translation.

The translation contains:

- body text;
- footnote markers in the text;
- footnotes placed at the end of the document;
- headings written in bold uppercase Russian text.

Example headings:

- `НЕОКОНСЕРВАТИЗМ И ВОЙНА В ИРАКЕ`
- `РЕАЛИЗМ И ВОЙНА В ИРАКЕ`
- `ГОВОРИТЬ ИСТИНУ ВЛАСТИ?`

These uppercase bold headings must become chapter starts in the EPUB.

---

## Required Project Structure

Create the following structure:

    article_epub_pipeline/
      README.md
      requirements.txt
      pyproject.toml
      .gitignore

      input/
        original.pdf
        translation.docx
        metadata.yml

      output/
        book.epub
        normalized_translation.md
        validation_report.md

      src/
        __init__.py
        main.py
        config.py
        extract_pdf_metadata.py
        parse_docx.py
        normalize_text.py
        detect_chapters.py
        detect_footnotes.py
        build_epub.py
        validate_epub.py
        utils.py

      tests/
        test_chapter_detection.py
        test_footnote_detection.py

If a simpler structure is better, use it, but keep the project clean and understandable.

---

## Core Requirements

### 1. CLI Interface

Implement a command-line interface.

Example command:

    python -m src.main \
      --pdf input/original.pdf \
      --docx input/translation.docx \
      --metadata input/metadata.yml \
      --output output/book.epub

Also support:

    python src/main.py --help

The CLI should be user-friendly.

---

### 2. Metadata Handling

The project must create EPUB metadata.

Metadata should be collected from two sources:

1. `metadata.yml`, if provided.
2. Original PDF metadata / first pages, if possible.

Manual YAML metadata must override automatically extracted metadata.

Example `metadata.yml`:

    title: "Доктрина Буша и война в Ираке: неоконсерваторы против реалистов"
    original_title: "The Bush Doctrine and the Iraq War: Neoconservatives Versus Realists"
    authors:
      - "Brian C. Schmidt"
      - "Michael C. Williams"
    language: "ru"
    source_language: "en"
    translator: "Machine translation edited by Georgii Fatakhov"
    publisher: "Personal EPUB edition"
    original_publisher: "Security Studies / Taylor & Francis"
    date: "2008"
    created: "auto"
    doi: "10.1080/09636410802098990"
    identifier: "auto-uuid"
    description: "Russian translation of an academic article for personal reading."
    subject:
      - "history"
      - "international relations"
      - "Iraq War"
      - "neoconservatism"
      - "realism"

The EPUB must include at least:

- title;
- creator/author;
- language;
- identifier;
- date;
- description if available;
- publisher if available;
- source/original title/DOI if available.

Use EPUB 3 if practical.

---

### 3. DOCX Parsing

Parse the DOCX while preserving:

- paragraphs;
- bold text information;
- headings;
- footnote markers;
- basic italics if possible.

Use `python-docx` or another robust library.

The parser must detect paragraphs that are:

- mostly uppercase;
- bold;
- not too long;
- likely section/chapter titles.

These paragraphs become chapter headings.

Important: do not require me to manually list chapter names every time.

---

### 4. Chapter Detection

Implement automatic chapter detection.

A paragraph should be treated as a chapter heading if:

- it is written mostly in uppercase Cyrillic/Latin letters;
- and/or it is bold;
- and it is not too long;
- and it does not end like a normal sentence;
- and it has few punctuation marks.

Make this configurable.

Default configuration:

    chapter_detection:
      mode: "auto"
      uppercase_threshold: 0.75
      max_chars: 120
      require_bold_if_available: true

Also allow manual override in `metadata.yml`:

    chapters:
      - "НЕОКОНСЕРВАТИЗМ И ВОЙНА В ИРАКЕ"
      - "РЕАЛИЗМ И ВОЙНА В ИРАКЕ"
      - "ГОВОРИТЬ ИСТИНУ ВЛАСТИ?"

If manual chapter list exists, use it in addition to auto-detection.

---

### 5. Footnote Detection and Clickable Notes

The translation DOCX often has footnotes placed at the end of the document.

The project must:

- detect footnote markers in the body;
- detect footnote text at the end;
- convert markers into clickable links;
- convert footnotes into backlinks to the body.

Support common marker formats:

- superscript numbers: `¹`, `²`, `³`, etc.;
- normal numbers like `1`, `2`, `3` if clearly used as notes;
- bracketed notes: `[1]`;
- Markdown-like notes: `[^1]`.

The EPUB should contain working footnote links:

- body marker links to the note;
- note links back to the body.

Footnotes may be placed:

- at the end of each chapter; or
- in one final `Notes` chapter.

Prefer one final notes chapter for version 1.

Important:

If the project cannot confidently detect footnotes, it must not silently produce a broken EPUB. It must write warnings to `validation_report.md`.

---

### 6. EPUB Building

Use a reliable Python library, preferably `ebooklib`.

The EPUB should contain:

- title page if no cover image is provided;
- table of contents;
- chapters split by detected headings;
- clickable footnotes;
- metadata;
- simple CSS;
- valid XHTML.

Output file:

    output/book.epub

Use clean typography for Russian text:

- UTF-8;
- paragraphs separated clearly;
- no random line breaks from PDF extraction;
- no broken hyphenation if possible.

---

### 7. Validation Report

Create:

    output/validation_report.md

It should include:

- detected title;
- detected authors;
- detected DOI;
- number of chapters;
- list of detected chapters;
- number of detected footnote markers in body;
- number of detected footnote entries;
- warnings if counts mismatch;
- output EPUB path.

Example report:

    # Validation Report

    ## Metadata

    Title: ...
    Authors: ...
    DOI: ...

    ## Chapters

    Detected 4 chapters:

    1. ...
    2. ...

    ## Footnotes

    Body markers detected: 98
    Footnote entries detected: 98
    Status: OK

    ## Warnings

    None.

---

### 8. Optional PDF Metadata Extraction

Try to extract from the original PDF:

- English title;
- authors;
- journal;
- DOI;
- publication year;
- page range.

Use `pypdf`, `pdfplumber`, or similar.

This does not need to be perfect. It should be best-effort.

Manual `metadata.yml` always overrides auto extraction.

---

### 9. README

Write a clear `README.md` explaining:

- how to install dependencies;
- how to put input files;
- how to create `metadata.yml`;
- how to run the tool;
- how to inspect the validation report;
- known limitations.

---

### 10. Dependencies

Use stable libraries only.

Suggested dependencies:

    ebooklib
    python-docx
    PyYAML
    pypdf
    beautifulsoup4
    lxml
    regex
    tqdm

Add anything else only if needed.

---

## Future Extension: OpenAI API Translation

Do not implement full API translation in the first version unless the base EPUB pipeline is complete.

But design the project so that later we can add:

    src/translate_openai.py

Future translation requirements:

- split PDF into pages;
- translate page by page;
- preserve page markers;
- preserve footnotes;
- save intermediate JSON/Markdown;
- support resume after interruption;
- log translated page ranges;
- never skip pages silently.

Future command:

    python -m src.translate_openai \
      --pdf input/original.pdf \
      --output output/translation.md \
      --model gpt-5.5 \
      --pages 191-220

The translation prompt should enforce literal academic translation into Russian, with no summaries and no omissions.

---

## Quality Priorities

Priority order:

1. Correct EPUB structure.
2. Correct metadata.
3. Correct chapter splitting.
4. Clickable footnotes.
5. Clean typography.
6. Pretty formatting.

Do not over-engineer the first version.

Implement a working version first, then improve.

---

## Important Constraints

- Do not upload files anywhere.
- Everything should run locally.
- Do not require paid services for version 1.
- Do not require Calibre for version 1.
- If EPUB validation through external tools is unavailable, do internal consistency checks.
- Keep the code readable and modular.

---

## First Implementation Milestone

Implement the minimum working version that can:

1. read `input/translation.docx`;
2. read metadata from `input/metadata.yml`;
3. optionally extract metadata from `input/original.pdf`;
4. detect uppercase bold chapter headings;
5. detect endnotes;
6. build `output/book.epub`;
7. add EPUB metadata;
8. write `output/validation_report.md`.

After implementing, run the tool on the sample files in `input/` and fix obvious bugs.

---

## Important Implementation Notes

The code should be practical and robust.

Do not assume that DOCX footnotes are true Word footnotes. In my workflow, notes may be manually collected at the end of the document.

Therefore, support both:

1. real DOCX footnotes if accessible;
2. manually written endnotes at the end of the document.

When detecting manually written endnotes, try patterns such as:

- `1. Text of note`
- `1 Text of note`
- `[1] Text of note`
- `¹ Text of note`
- `[^1]: Text of note`

The parser should separate body and notes if it detects a final notes section.

Possible Russian headings for notes:

- `СНОСКИ`
- `ПРИМЕЧАНИЯ`
- `NOTES`
- `FOOTNOTES`

If no notes section heading is found, attempt heuristic detection near the end of the document.

---

## Expected Result

At the end, I want to run one command and receive:

    output/book.epub
    output/validation_report.md

The EPUB should open correctly in common readers and should be suitable for upload to Yandex Books.

The tool does not need to be perfect, but it must warn me when something is suspicious instead of silently producing a broken file.
