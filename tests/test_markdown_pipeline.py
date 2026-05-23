from pathlib import Path

from src.config import ChapterDetectionConfig
from src.detect_chapters import detect_chapter_indices, split_chapters
from src.detect_footnotes import split_endnotes
from src.parse_markdown import parse_markdown


def test_markdown_headings_page_markers_and_footnotes(tmp_path: Path):
    source = tmp_path / "translation.md"
    source.write_text(
        """[СТРАНИЦА 191]

# First Chapter

Body with a note [^1].

## Second Chapter

More body.

[^1]: Note text.
""",
        encoding="utf-8",
    )

    blocks = parse_markdown(source)
    footnotes = split_endnotes(blocks)
    indices = detect_chapter_indices(footnotes.body_blocks, ChapterDetectionConfig())
    chapters = split_chapters(footnotes.body_blocks, indices)

    assert footnotes.notes == {"1": "Note text."}
    assert footnotes.marker_count == 1
    assert [title for title, _ in chapters] == ["First Chapter", "Second Chapter"]
    assert footnotes.body_blocks[0].style == "PageMarker"
    assert chapters[0][1][0].style == "PageMarker"
