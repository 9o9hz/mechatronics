"""Parser for Project.ino serial logs.

The public ``parse_log`` function deliberately returns the three objects requested
by the project brief.  Units and non-fatal diagnostics are retained without
changing that API:

* ``cfg["_units"]`` contains units from ``#CFG``.
* ``cfg["_warnings"]`` contains ``#ERR``/``#FAULT`` lines and parser warnings.
* ``df.attrs["units"]`` contains units from the tabular header.
* ``run["_units"]`` contains units from ``#RUN`` when present.
"""

from __future__ import annotations

from pathlib import Path
import csv
import re
from typing import Any

import numpy as np
import pandas as pd


_VALUE_UNIT_RE = re.compile(r"^\s*(.*?)\s*(?:\(([^()]*)\))?\s*$")

RUN_FIELDS = (
    "kind",
    "rows",
    "counts_per_rev",
    "sign",
    "origin_angle_deg",
    "origin_n",
    "cmd_us",
    "stop_us",
    "reached_us",
    "pos_max_rpm",
    "end_deg",
    "sonar_every_n_frames",
    "sound_speed_m_s",
    "min_range_cm",
    "max_range_cm",
    "completion",
)


def _split_csv(line: str) -> list[str]:
    return next(csv.reader([line], skipinitialspace=True))


def _number_or_text(text: str) -> Any:
    text = text.strip()
    if text == "":
        return None
    lowered = text.lower()
    if lowered in {"nan", "+nan", "-nan"}:
        return np.nan
    try:
        value = float(text)
    except ValueError:
        return text
    return int(value) if value.is_integer() and not any(c in text.lower() for c in (".", "e")) else value


def split_value_unit(token: str) -> tuple[Any, str | None]:
    """Split ``3060(µs)`` into ``(3060, "µs")``.

    Parentheses are interpreted as a unit only when they are the final part of a
    token. Text values such as ``ok`` remain strings.
    """

    match = _VALUE_UNIT_RE.match(token)
    if not match:  # pragma: no cover - the regular expression accepts all text
        return _number_or_text(token), None
    value_text, unit = match.groups()
    return _number_or_text(value_text), unit


def _parse_cfg(line: str, warnings: list[str]) -> dict[str, Any]:
    cfg: dict[str, Any] = {"_units": {}, "_warnings": warnings}
    for token in _split_csv(line)[1:]:
        if "=" not in token:
            warnings.append(f"Malformed #CFG field: {token}")
            continue
        key, raw = token.split("=", 1)
        value, unit = split_value_unit(raw)
        key = key.strip()
        cfg[key] = value
        if unit is not None:
            cfg["_units"][key] = unit
    return cfg


def parse_cfg_line(line: str, warnings: list[str] | None = None) -> dict[str, Any]:
    """Parse one firmware ``#CFG`` line for live collectors."""

    if not line.startswith("#CFG,"):
        raise ValueError("Expected a #CFG line")
    return _parse_cfg(line, warnings if warnings is not None else [])


def _parse_header(tokens: list[str]) -> tuple[list[str], dict[str, str]]:
    columns: list[str] = []
    units: dict[str, str] = {}
    for token in tokens:
        name, unit = split_value_unit(token)
        name = str(name).strip()
        if not name:
            raise ValueError("Empty column name in log header")
        if name in columns:
            raise ValueError(f"Duplicate column name in log header: {name}")
        columns.append(name)
        if unit is not None:
            units[name] = unit
    return columns, units


def parse_header_line(line: str) -> tuple[list[str], dict[str, str]]:
    """Parse a comma-separated firmware header and its units."""

    return _parse_header(_split_csv(line))


def _parse_run(line: str, warnings: list[str]) -> dict[str, Any]:
    tokens = _split_csv(line)[1:]
    if len(tokens) != len(RUN_FIELDS):
        warnings.append(
            f"#RUN has {len(tokens)} fields; expected {len(RUN_FIELDS)}. "
            "Missing fields are set to None and extras are preserved."
        )
    result: dict[str, Any] = {"_units": {}}
    for index, name in enumerate(RUN_FIELDS):
        raw = tokens[index] if index < len(tokens) else ""
        value, unit = split_value_unit(raw)
        result[name] = value
        if unit is not None:
            result["_units"][name] = unit
    if len(tokens) > len(RUN_FIELDS):
        result["_extra"] = tokens[len(RUN_FIELDS) :]
    return result


def parse_run_line(line: str, warnings: list[str] | None = None) -> dict[str, Any]:
    """Parse one firmware ``#RUN`` line for live collectors."""

    if not line.startswith("#RUN,"):
        raise ValueError("Expected a #RUN line")
    return _parse_run(line, warnings if warnings is not None else [])


def parse_data_line(
    line: str,
    columns: list[str],
    units: dict[str, str] | None = None,
) -> dict[str, float]:
    """Parse one unit-bearing data row, preserving blanks as NaN."""

    tokens = _split_csv(line)
    if len(tokens) != len(columns):
        raise ValueError(f"{len(tokens)} values for {len(columns)} columns")
    result: dict[str, float] = {}
    for column, token in zip(columns, tokens):
        value, unit = split_value_unit(token)
        if value is not None and units and column in units and unit != units[column]:
            raise ValueError(
                f"Unexpected unit for {column}: {unit!r}; expected {units[column]!r}"
            )
        if value is None:
            result[column] = np.nan
        elif isinstance(value, (int, float, np.number)):
            result[column] = float(value)
        else:
            raise ValueError(f"Non-numeric value for {column}: {value!r}")
    return result


def parse_log(path: str | Path) -> tuple[dict[str, Any], pd.DataFrame, dict[str, Any] | None]:
    """Parse one firmware log.

    The parser accepts MOVE/STATIC and the IMU, ENCODER and HC single-sensor
    modes. Blank numeric fields become ``NaN``. A malformed data row is dropped
    as a whole and noted in ``cfg["_warnings"]``.  This keeps partially damaged
    serial lines from looking like valid measurements.
    """

    path = Path(path)
    warnings: list[str] = []
    cfg: dict[str, Any] = {"_units": {}, "_warnings": warnings}
    run: dict[str, Any] | None = None
    columns: list[str] | None = None
    column_units: dict[str, str] = {}
    rows: list[list[float]] = []
    corrupt_line_numbers: list[int] = []

    with path.open("r", encoding="utf-8-sig", errors="replace") as stream:
        for line_no, raw_line in enumerate(stream, 1):
            line = raw_line.strip()
            if not line:
                continue
            if line.startswith("#CFG"):
                cfg = parse_cfg_line(line, warnings)
                continue
            if line.startswith("#RUN"):
                run = parse_run_line(line, warnings)
                continue
            if line.startswith(("#ERR", "#FAULT")):
                warnings.append(line)
                continue
            if line.startswith("#"):
                continue

            tokens = _split_csv(line)
            if columns is None:
                columns, column_units = _parse_header(tokens)
                continue
            if len(tokens) != len(columns):
                warnings.append(
                    f"Line {line_no}: {len(tokens)} values for {len(columns)} columns"
                )
                corrupt_line_numbers.append(line_no)
                continue
            parsed_row: list[float] = []
            corrupt = False
            for column, token in zip(columns, tokens):
                value, unit = split_value_unit(token)
                if value is not None and column in column_units and unit != column_units[column]:
                    warnings.append(
                        f"Line {line_no}, {column}: unit {unit!r} differs from header "
                        f"unit {column_units[column]!r}"
                    )
                    corrupt = True
                if value is None:
                    parsed_row.append(np.nan)
                elif isinstance(value, (int, float, np.number)):
                    parsed_row.append(float(value))
                else:
                    warnings.append(f"Line {line_no}, {column}: non-numeric value {value!r}")
                    corrupt = True
            if corrupt:
                corrupt_line_numbers.append(line_no)
            else:
                rows.append(parsed_row)

    if columns is None:
        warnings.append("No tabular header found")
        df = pd.DataFrame()
    else:
        df = pd.DataFrame(rows, columns=columns)
        df.attrs["units"] = column_units
        df.attrs["source"] = str(path)
        df.attrs["warnings"] = warnings
    cfg["_corrupt_line_numbers"] = sorted(set(corrupt_line_numbers))
    cfg["_corrupt_line_count"] = len(cfg["_corrupt_line_numbers"])
    return cfg, df, run

