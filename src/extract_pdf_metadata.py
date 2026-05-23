from __future__ import annotations

from pathlib import Path
from typing import Any

from .utils import clean_text, find_doi


def extract_pdf_metadata(path: Path | None) -> dict[str, Any]:
    if not path or not path.exists():
        return {}
    try:
        from pypdf import PdfReader
    except ImportError:
        return {}

    result: dict[str, Any] = {}
    try:
        reader = PdfReader(str(path))
        info = reader.metadata or {}
        if info.get("/Title"):
            result["original_title"] = clean_text(str(info.get("/Title")))
        if info.get("/Author"):
            result["authors"] = [clean_text(part) for part in str(info.get("/Author")).split(";") if clean_text(part)]
        first_text_parts = []
        for page in reader.pages[:2]:
            first_text_parts.append(page.extract_text() or "")
        first_text = clean_text(" ".join(first_text_parts))
        doi = find_doi(first_text)
        if doi:
            result["doi"] = doi
        if first_text and not result.get("original_title"):
            first_line = next((line.strip() for line in first_text.splitlines() if line.strip()), "")
            if first_line:
                result["original_title"] = first_line[:180]
    except Exception as exc:  # noqa: BLE001
        result["pdf_metadata_warning"] = f"Could not extract PDF metadata: {exc}"
    return result

