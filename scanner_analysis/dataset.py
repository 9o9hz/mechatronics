"""Dataset discovery and condition-table helpers."""

from __future__ import annotations

from pathlib import Path
import re
from typing import Iterable, Literal

import numpy as np
import pandas as pd

from .preprocessing import ProcessedRun, preprocess_log


_FILENAME_PATTERNS = {
    "pin_deg": re.compile(r"(?:^|_)pin(-?\d+(?:\.\d+)?)", re.I),
    "rpm": re.compile(r"(?:^|_)rpm(\d+(?:\.\d+)?)", re.I),
    "run_number": re.compile(r"(?:^|_)run(\d+)", re.I),
    "distance_m": re.compile(r"(?:^|_)(?:d|D)(\d+(?:\.\d+)?)", re.I),
    "separation_m": re.compile(r"(?:^|_)s(\d+(?:\.\d+)?)", re.I),
}

CONDITION_ALIASES = {
    "file": "path",
    "filename": "path",
    "log": "path",
    "d_m": "reference_distance_m",
    "d": "reference_distance_m",
    "distance_m": "reference_distance_m",
    "alpha_deg": "bearing_deg",
    "alpha": "bearing_deg",
    "D_m": "target_range_m",
    "s_m": "separation_m",
    "h_m": "sensor_height_m",
    "temperature": "temperature_c",
    "temp_c": "temperature_c",
}


def discover_logs(root: str | Path = "data") -> list[Path]:
    """Find firmware text/CSV logs, excluding the conditions table."""

    root = Path(root)
    paths = sorted([*root.rglob("*.txt"), *root.rglob("*.log"), *root.rglob("*.csv")])
    return [p for p in paths if p.name.lower() != "conditions.csv"]


def filename_conditions(path: str | Path) -> dict[str, float]:
    """Extract the naming-convention fields that are safe to infer."""

    stem = Path(path).stem
    values: dict[str, float] = {}
    for name, pattern in _FILENAME_PATTERNS.items():
        match = pattern.search(stem)
        if match:
            values[name] = float(match.group(1))
    return values


def load_conditions(path: str | Path = "data/conditions.csv") -> pd.DataFrame:
    """Read and normalize hand-measured run conditions."""

    path = Path(path)
    if not path.exists():
        return pd.DataFrame(columns=["path"])
    conditions = pd.read_csv(path)
    conditions = conditions.rename(
        columns={column: CONDITION_ALIASES.get(column, column) for column in conditions.columns}
    )
    if "path" not in conditions:
        raise ValueError("conditions.csv needs a path (or file/filename/log) column")
    conditions["path"] = conditions["path"].astype(str).str.replace("\\", "/", regex=False)
    conditions["basename"] = conditions["path"].map(lambda value: Path(value).name)
    return conditions


def condition_for(path: str | Path, conditions: pd.DataFrame | None) -> dict[str, object]:
    """Match a log to one conditions row, with filename values as fallbacks."""

    path = Path(path)
    result: dict[str, object] = filename_conditions(path)
    if conditions is None or conditions.empty:
        return result
    normalized = path.as_posix()
    matches = conditions[
        conditions["path"].eq(normalized)
        | conditions["path"].map(lambda value: normalized.endswith(str(value)))
        | conditions.get("basename", pd.Series("", index=conditions.index)).eq(path.name)
    ]
    if len(matches) > 1:
        raise ValueError(f"More than one conditions row matches {path}")
    if len(matches) == 1:
        for key, value in matches.iloc[0].items():
            if key != "basename" and not (isinstance(value, float) and np.isnan(value)):
                result[key] = value
    return result


def load_dataset(
    root: str | Path = "data",
    *,
    conditions_path: str | Path | None = None,
    tilt_axis: Literal["pitch", "roll", "magnitude"] = "pitch",
    median_window: int = 3,
) -> list[ProcessedRun]:
    """Discover, parse and preprocess all logs under ``root``."""

    root = Path(root)
    condition_file = Path(conditions_path) if conditions_path else root / "conditions.csv"
    conditions = load_conditions(condition_file)
    runs: list[ProcessedRun] = []
    for path in discover_logs(root):
        processed = preprocess_log(path, tilt_axis=tilt_axis, median_window=median_window)
        processed.metadata["conditions"] = condition_for(path, conditions)
        runs.append(processed)
    return runs


def runs_table(runs: Iterable[ProcessedRun]) -> pd.DataFrame:
    """One-row inventory useful for spotting missing metadata before analysis."""

    records = []
    for item in runs:
        condition = dict(item.metadata.get("conditions", {}))
        records.append(
            {
                "path": str(item.source) if item.source else None,
                "mode": item.cfg.get("mode"),
                "rows": len(item.data),
                "pin_deg": condition.get("pin_deg", item.cfg.get("PIN_DEG")),
                "rpm": condition.get("rpm", item.cfg.get("POS_MAX_RPM")),
                "theta_deg": item.metadata.get("theta_deg"),
                "echo_reception_rate": item.metadata.get("echo_reception_rate"),
                "warnings": " | ".join(item.warnings),
                **condition,
            }
        )
    return pd.DataFrame.from_records(records)

