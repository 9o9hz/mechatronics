"""Small statistical utilities used in result tables."""

from __future__ import annotations

from itertools import combinations
from typing import Iterable

import numpy as np
import pandas as pd
from scipy import stats


def summarize_repeats(
    frame: pd.DataFrame, group_columns: Iterable[str], value_columns: Iterable[str]
) -> pd.DataFrame:
    """Return mean, SD, n and a t-based 95% CI for repeated runs."""

    groups = list(group_columns)
    values = [column for column in value_columns if column in frame]
    records: list[dict[str, float | str]] = []
    grouped = frame.groupby(groups, dropna=False) if groups else [((), frame)]
    for key, subset in grouped:
        keys = key if isinstance(key, tuple) else (key,)
        record: dict[str, float | str] = dict(zip(groups, keys))
        for value in values:
            sample = pd.to_numeric(subset[value], errors="coerce").dropna()
            n = len(sample)
            mean = float(sample.mean()) if n else np.nan
            sd = float(sample.std(ddof=1)) if n > 1 else np.nan
            half = float(stats.t.ppf(0.975, n - 1) * sd / np.sqrt(n)) if n > 1 else np.nan
            record.update(
                {
                    f"{value}_mean": mean,
                    f"{value}_sd": sd,
                    f"{value}_n": n,
                    f"{value}_ci95_low": mean - half if np.isfinite(half) else np.nan,
                    f"{value}_ci95_high": mean + half if np.isfinite(half) else np.nan,
                }
            )
        records.append(record)
    return pd.DataFrame.from_records(records)


def hedges_g(first: Iterable[float], second: Iterable[float]) -> float:
    """Bias-corrected standardized mean difference (first minus second)."""

    a = pd.Series(first, dtype=float).dropna().to_numpy()
    b = pd.Series(second, dtype=float).dropna().to_numpy()
    if len(a) < 2 or len(b) < 2:
        return np.nan
    degrees = len(a) + len(b) - 2
    pooled = np.sqrt(((len(a) - 1) * a.var(ddof=1) + (len(b) - 1) * b.var(ddof=1)) / degrees)
    if pooled == 0:
        return 0.0 if a.mean() == b.mean() else np.sign(a.mean() - b.mean()) * np.inf
    correction = 1.0 - 3.0 / (4.0 * degrees - 1.0) if degrees > 1 else 1.0
    return float(correction * (a.mean() - b.mean()) / pooled)


def pairwise_effects(frame: pd.DataFrame, factor: str, outcome: str) -> pd.DataFrame:
    """Pairwise Hedges' g values for all levels of a condition."""

    if factor not in frame or outcome not in frame:
        return pd.DataFrame(columns=[factor + "_a", factor + "_b", "outcome", "hedges_g"])
    records = []
    for first, second in combinations(frame[factor].dropna().unique(), 2):
        records.append(
            {
                factor + "_a": first,
                factor + "_b": second,
                "outcome": outcome,
                "hedges_g": hedges_g(
                    frame.loc[frame[factor].eq(first), outcome],
                    frame.loc[frame[factor].eq(second), outcome],
                ),
            }
        )
    return pd.DataFrame.from_records(records)

