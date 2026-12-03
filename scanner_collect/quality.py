"""Run-level data-quality counters used by reports and the global index."""

from __future__ import annotations

import numpy as np
import pandas as pd


IMU_COLUMNS = ("gx_dps", "gy_dps", "gz_dps", "ax_g", "ay_g", "az_g")


def quality_metrics(frame: pd.DataFrame, corrupt_line_count: int = 0) -> dict[str, float | int]:
    available = [name for name in IMU_COLUMNS if name in frame]
    if not available:
        missing = pd.Series(False, index=frame.index)
    else:
        # A complete six-axis sample is needed by the IMU calculations.
        missing = frame[available].isna().any(axis=1)
    max_gap_ms = 0.0
    if missing.any() and "time_ms" in frame:
        time_ms = pd.to_numeric(frame["time_ms"], errors="coerce")
        finite_steps = time_ms.diff().where(lambda item: item > 0)
        nominal = float(finite_steps.median()) if finite_steps.notna().any() else 0.0
        groups = missing.ne(missing.shift(fill_value=False)).cumsum()
        for _, indices in frame.index[missing].to_series().groupby(groups[missing]):
            values = time_ms.loc[indices].dropna()
            if len(values):
                max_gap_ms = max(max_gap_ms, float(values.max() - values.min() + nominal))
    return {
        "imu_missing_rows": int(missing.sum()),
        "max_imu_gap_ms": max_gap_ms,
        "corrupt_line_count": int(corrupt_line_count),
    }
