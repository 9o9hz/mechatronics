from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any


@dataclass
class TestSpec:
    experiment: str
    mode: str
    command: str
    conditions: dict[str, Any]


@dataclass
class CaptureResult:
    test_id: str
    experiment: str
    test_dir: Path
    command: str
    conditions: dict[str, Any]
    raw_lines: list[str] = field(default_factory=list)
    all_lines: list[str] = field(default_factory=list)
    cfg: dict[str, Any] = field(default_factory=dict)
    run: dict[str, Any] | None = None
    rows: list[dict[str, float]] = field(default_factory=list)
    header: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    status: str = "ok"
    started_at: datetime = field(default_factory=datetime.now)
    ended_at: datetime | None = None
    interrupted: bool = False

