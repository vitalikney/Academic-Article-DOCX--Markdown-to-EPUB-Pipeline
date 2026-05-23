from __future__ import annotations

from pathlib import Path
import re
from typing import Any

from ebooklib import epub

from .parse_docx import ParagraphBlock, TextRun
from .utils import ensure_parent, html_escape, safe_filename


SUPERSCRIPT_DIGITS = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹", "0123456789")
MOJIBAKE_SUPERSCRIPT = {"В№": "1", "ВІ": "2", "Ві": "3"}
BRACKET_MARKER_RE = re.compile(r"\[(?:\^)?(\d{1,3})\]")


class RenderContext:
    def __init__(self, note_ids: set[str]):
        self.note_ids = note_ids
        self.references: dict[str, list[str]] = {}
        self.counter = 0

    def marker_link(self, note_id: str) -> str:
        self.counter += 1
        ref_id = f"fnref-{note_id}-{self.counter}"
        self.references.setdefault(note_id, []).append(ref_id)
        label = html_escape(note_id)
        return f'<a epub:type="noteref" id="{ref_id}" href="notes.xhtml#fn-{note_id}"><sup>{label}</sup></a>'


def _render_text_with_bracket_markers(text: str, context: RenderContext) -> str:
    parts: list[str] = []
    cursor = 0
    for match in BRACKET_MARKER_RE.finditer(text):
        note_id = match.group(1)
        if note_id not in context.note_ids:
            continue
        parts.append(html_escape(text[cursor : match.start()]))
        parts.append(context.marker_link(note_id))
        cursor = match.end()
    parts.append(html_escape(text[cursor:]))
    return "".join(parts)


def _render_run(run: TextRun, context: RenderContext) -> str:
    stripped = run.text.strip().translate(SUPERSCRIPT_DIGITS)
    if run.superscript and stripped.isdigit() and stripped in context.note_ids:
        return context.marker_link(stripped)
    for source, note_id in MOJIBAKE_SUPERSCRIPT.items():
        if source in run.text and note_id in context.note_ids:
            return html_escape(run.text).replace(html_escape(source), context.marker_link(note_id))

    rendered = _render_text_with_bracket_markers(run.text, context)
    if run.italic:
        rendered = f"<em>{rendered}</em>"
    if run.bold:
        rendered = f"<strong>{rendered}</strong>"
    return rendered


def render_paragraph(block: ParagraphBlock, context: RenderContext) -> str:
    content = "".join(_render_run(run, context) for run in block.runs) or html_escape(block.text)
    if block.style == "PageMarker":
        return f'<p class="page-marker">{content}</p>'
    return f"<p>{content}</p>"


def _chapter_content(title: str, blocks: list[ParagraphBlock], context: RenderContext) -> str:
    body = "\n".join(render_paragraph(block, context) for block in blocks)
    return f"""<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" lang="ru">
<head><title>{html_escape(title)}</title><link rel="stylesheet" type="text/css" href="style/nav.css"/></head>
<body>
<section epub:type="chapter">
<h1>{html_escape(title)}</h1>
{body}
</section>
</body>
</html>"""


def _title_page(metadata: dict[str, Any]) -> str:
    title = html_escape(str(metadata.get("title", "Translated Article")))
    authors = metadata.get("authors") or []
    if isinstance(authors, str):
        authors = [authors]
    author_line = ", ".join(html_escape(str(author)) for author in authors)
    description = html_escape(str(metadata.get("description", "")))
    return f"""<html xmlns="http://www.w3.org/1999/xhtml" lang="{html_escape(str(metadata.get('language', 'ru')))}">
<head><title>{title}</title><link rel="stylesheet" type="text/css" href="style/nav.css"/></head>
<body>
<section epub:type="titlepage">
<h1>{title}</h1>
<p class="authors">{author_line}</p>
<p>{description}</p>
</section>
</body>
</html>"""


def build_epub(
    chapters: list[tuple[str, list[ParagraphBlock]]],
    notes: dict[str, str],
    metadata: dict[str, Any],
    output_path: Path,
) -> tuple[Path, dict[str, list[str]]]:
    ensure_parent(output_path)
    book = epub.EpubBook()
    book.set_identifier(str(metadata.get("identifier")))
    book.set_title(str(metadata.get("title", "Translated Article")))
    book.set_language(str(metadata.get("language", "ru")))

    authors = metadata.get("authors") or metadata.get("creator") or []
    if isinstance(authors, str):
        authors = [authors]
    for author in authors:
        book.add_author(str(author))
    for key in ("publisher", "date", "description"):
        if metadata.get(key):
            book.add_metadata("DC", key, str(metadata[key]))
    if metadata.get("doi"):
        book.add_metadata("DC", "identifier", str(metadata["doi"]), {"id": "doi"})
    if metadata.get("original_title"):
        book.add_metadata("DC", "source", str(metadata["original_title"]))

    css = epub.EpubItem(
        uid="style_nav",
        file_name="style/nav.css",
        media_type="text/css",
        content=(
            "body{font-family:serif;line-height:1.45;margin:5%;}"
            "h1{font-size:1.45em;margin:0 0 1.2em;}"
            "p{text-indent:1.2em;margin:0 0 .7em;}"
            ".authors{text-indent:0;font-style:italic;}"
            ".page-marker{text-indent:0;text-align:center;font-size:.85em;color:#666;margin:1.2em 0;}"
            "sup{font-size:.75em;}"
        ),
    )
    book.add_item(css)

    title_item = epub.EpubHtml(title="Title", file_name="title.xhtml", lang=str(metadata.get("language", "ru")))
    title_item.add_item(css)
    title_item.content = _title_page(metadata)
    book.add_item(title_item)

    context = RenderContext(set(notes))
    epub_chapters: list[epub.EpubHtml] = []
    ref_chapter_by_id: dict[str, str] = {}
    for index, (title, blocks) in enumerate(chapters, start=1):
        file_name = f"chapter_{index}_{safe_filename(title, str(index))}.xhtml"
        item = epub.EpubHtml(title=title, file_name=file_name, lang=str(metadata.get("language", "ru")))
        item.add_item(css)
        before_refs = context.counter
        item.content = _chapter_content(title, blocks, context)
        for note_refs in context.references.values():
            for ref_id in note_refs:
                ref_num = int(ref_id.rsplit("-", 1)[-1])
                if ref_num > before_refs:
                    ref_chapter_by_id[ref_id] = file_name
        book.add_item(item)
        epub_chapters.append(item)

    note_item = None
    if notes:
        note_item = epub.EpubHtml(title="Notes", file_name="notes.xhtml", lang=str(metadata.get("language", "ru")))
        note_item.add_item(css)
        note_item.content = _notes_content_with_files(notes, context.references, ref_chapter_by_id)
        book.add_item(note_item)

    spine_items = [title_item, *epub_chapters]
    if note_item:
        spine_items.append(note_item)
    book.toc = tuple(spine_items)
    book.spine = ["nav", *spine_items]
    book.add_item(epub.EpubNcx())
    book.add_item(epub.EpubNav())
    epub.write_epub(str(output_path), book)
    return output_path, context.references


def _notes_content_with_files(
    notes: dict[str, str], references: dict[str, list[str]], files: dict[str, str]
) -> str:
    items: list[str] = []
    for note_id in sorted(notes, key=lambda value: int(value) if value.isdigit() else value):
        backlinks = " ".join(
            f'<a href="{html_escape(files.get(ref_id, "chapter_1.xhtml"))}#{html_escape(ref_id)}" title="Back to text">back</a>'
            for ref_id in references.get(note_id, [])
        )
        items.append(f'<li id="fn-{html_escape(note_id)}"><p>{html_escape(notes[note_id])} {backlinks}</p></li>')
    return f"""<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" lang="ru">
<head><title>Notes</title><link rel="stylesheet" type="text/css" href="style/nav.css"/></head>
<body>
<section epub:type="endnotes">
<h1>Notes</h1>
<ol>
{''.join(items)}
</ol>
</section>
</body>
</html>"""
