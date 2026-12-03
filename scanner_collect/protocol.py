"""Incremental parser built on :mod:`scanner_analysis.parsing`."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Literal

from scanner_analysis.parsing import (
    parse_cfg_line,
    parse_data_line,
    parse_header_line,
    parse_run_line,
)


MessageKind = Literal["cfg", "header", "row", "run", "event", "text"]


@dataclass
class ProtocolMessage:
    kind: MessageKind
    raw: str
    value: Any = None


class LiveProtocol:
    """Parse one serial stream without imposing acquisition state."""

    EVENT_PREFIXES = ("#CFG", "#RUN", "#ERR", "#FAULT", "#ZERO", "#IMU")

    def __init__(self) -> None:
        self.cfg: dict[str, Any] = {}
        self.columns: list[str] = []
        self.units: dict[str, str] = {}
        self.expect_header = False
        self.warnings: list[str] = []
        self.corrupt_line_count = 0

    def feed(self, raw: str) -> ProtocolMessage:
        line = raw.strip().lstrip("\ufeff")
        if line.startswith("#CFG,"):
            self.cfg = parse_cfg_line(line, self.warnings)
            self.expect_header = True
            self.columns = []
            return ProtocolMessage("cfg", raw, self.cfg)
        if line.startswith("#RUN,"):
            return ProtocolMessage("run", raw, parse_run_line(line, self.warnings))
        if line.startswith("#"):
            return ProtocolMessage("event", raw, line)
        if self.expect_header:
            self.columns, self.units = parse_header_line(line)
            self.expect_header = False
            return ProtocolMessage("header", raw, {"columns": self.columns, "units": self.units})
        if self.columns and "," in line:
            try:
                return ProtocolMessage("row", raw, parse_data_line(line, self.columns, self.units))
            except ValueError as exc:
                self.warnings.append(str(exc))
                self.corrupt_line_count += 1
        return ProtocolMessage("text", raw, line)

