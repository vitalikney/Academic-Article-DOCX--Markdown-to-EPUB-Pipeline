from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml


@dataclass
class ChapterDetectionConfig:
    mode: str = "auto"
    uppercase_threshold: float = 0.75
    max_chars: int = 120
    require_bold_if_available: bool = True


@dataclass
class PipelineConfig:
    chapter_detection: ChapterDetectionConfig = field(default_factory=ChapterDetectionConfig)


def load_yaml(path: Path | None) -> dict[str, Any]:
    if not path or not path.exists():
        return {}
    with path.open("r", encoding="utf-8") as handle:
        data = yaml.safe_load(handle) or {}
    if not isinstance(data, dict):
        raise ValueError(f"Metadata YAML must contain a mapping: {path}")
    return data


def load_config(metadata: dict[str, Any]) -> PipelineConfig:
    raw = metadata.get("chapter_detection") or {}
    if not isinstance(raw, dict):
        raw = {}
    return PipelineConfig(
        chapter_detection=ChapterDetectionConfig(
            mode=str(raw.get("mode", "auto")),
            uppercase_threshold=float(raw.get("uppercase_threshold", 0.75)),
            max_chars=int(raw.get("max_chars", 120)),
            require_bold_if_available=bool(raw.get("require_bold_if_available", True)),
        )
    )

