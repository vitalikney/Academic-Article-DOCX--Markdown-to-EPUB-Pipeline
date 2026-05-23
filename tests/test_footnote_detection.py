from src.detect_footnotes import split_endnotes
from src.parse_docx import ParagraphBlock, TextRun


def test_detects_manual_notes_section_and_markers():
    blocks = [
        ParagraphBlock("Body text with note [1].", [TextRun("Body text with note [1].")]),
        ParagraphBlock("NOTES", [TextRun("NOTES", bold=True)], mostly_bold=True),
        ParagraphBlock("1. Note text", [TextRun("1. Note text")]),
    ]
    data = split_endnotes(blocks)
    assert data.notes == {"1": "Note text"}
    assert data.marker_count == 1
    assert len(data.body_blocks) == 1

