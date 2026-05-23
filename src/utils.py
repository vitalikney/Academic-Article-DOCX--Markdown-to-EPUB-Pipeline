from __future__ import annotations

import html
import re
import uuid
from pathlib import Path
from typing import Any


SPACE_RE = re.compile(r"\s+")
DOI_RE = re.compile(r"\b10\.\d{4,9}/[-._;()/:A-Z0-9]+\b", re.I)


def clean_text(text: str) -> str:
    return SPACE_RE.sub(" ", text or "").strip()


def safe_filename(text: str, fallback: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9_-]+", "_", text).strip("_")
    return cleaned[:60] or fallback


def ensure_parent(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)


def html_escape(text: str) -> str:
    return html.escape(text, quote=True)


def normalize_authors(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, str):
        return [clean_text(part) for part in re.split(r";|, and | and ", value) if clean_text(part)]
    if isinstance(value, list):
        return [clean_text(str(item)) for item in value if clean_text(str(item))]
    return [clean_text(str(value))]


def merge_metadata(auto: dict[str, Any], manual: dict[str, Any]) -> dict[str, Any]:
    merged = dict(auto)
    for key, value in manual.items():
        if value not in (None, "", []):
            merged[key] = value
    merged.setdefault("language", "ru")
    if not merged.get("identifier") or merged.get("identifier") == "auto-uuid":
        merged["identifier"] = f"urn:uuid:{uuid.uuid4()}"
    if not merged.get("title"):
        merged["title"] = merged.get("original_title") or "Translated Article"
    return merged


def find_doi(text: str) -> str | None:
    match = DOI_RE.search(text or "")
    return match.group(0) if match else None

