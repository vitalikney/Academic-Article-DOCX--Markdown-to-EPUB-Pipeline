from src.config import ChapterDetectionConfig
from src.detect_chapters import detect_chapter_indices, uppercase_ratio
from src.parse_docx import ParagraphBlock, TextRun


def test_uppercase_ratio_cyrillic():
    assert uppercase_ratio("НЕОКОНСЕРВАТИЗМ И ВОЙНА") == 1.0


def test_detects_bold_uppercase_heading():
    blocks = [
        ParagraphBlock("НЕОКОНСЕРВАТИЗМ И ВОЙНА", [TextRun("НЕОКОНСЕРВАТИЗМ И ВОЙНА", bold=True)], mostly_bold=True),
        ParagraphBlock("Обычный текст абзаца.", [TextRun("Обычный текст абзаца.")]),
    ]
    assert detect_chapter_indices(blocks, ChapterDetectionConfig()) == [0]

