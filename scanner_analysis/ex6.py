"""Geometry and run-level metrics shared by the ex6 collector and analysis."""

from __future__ import annotations

from typing import Any, Iterable

import numpy as np
import pandas as pd


def angular_size_deg(conditions: dict[str, Any]) -> float:
    """Return the target's theoretical angular size at the scanner axis."""

    target = str(conditions.get("target", ""))
    d = float(conditions.get("d_front_m", np.nan))
    if not np.isfinite(d) or d <= 0:
        return np.nan
    if target == "can":
        radius = float(conditions.get("can_diameter_m", np.nan)) / 2.0
        if not np.isfinite(radius) or radius <= 0:
            return np.nan
        return float(np.degrees(2.0 * np.arcsin(np.clip(radius / (d + radius), -1, 1))))
    if target == "plate":
        width = float(conditions.get("plate_width_m", np.nan))
        rotation = np.radians(float(conditions.get("rotation_deg", 0.0)))
        if not np.isfinite(width) or width <= 0:
            return np.nan
        # The plate centre is (d, 0).  At rotation=0 its tangent is +y.
        tangent = np.array([-np.sin(rotation), np.cos(rotation)])
        centre = np.array([d, 0.0])
        endpoints = np.vstack((centre - width / 2 * tangent, centre + width / 2 * tangent))
        angles = np.unwrap(np.arctan2(endpoints[:, 1], endpoints[:, 0]))
        return float(abs(np.degrees(angles[1] - angles[0])))
    return np.nan


def scan_window(frame: pd.DataFrame, run: dict[str, Any] | None) -> pd.Series:
    """Select the commanded sweep, excluding the pre/post stationary periods."""

    selected = pd.Series(True, index=frame.index)
    if "time_ms" not in frame or not run:
        return selected
    time_ms = pd.to_numeric(frame["time_ms"], errors="coerce")
    cmd_ms = float(run.get("cmd_us") or np.nan) / 1000.0
    stop_ms = float(run.get("stop_us") or np.nan) / 1000.0
    if np.isfinite(cmd_ms):
        selected &= time_ms >= cmd_ms
    if np.isfinite(stop_ms):
        selected &= time_ms <= stop_ms
    return selected


def matching_components(
    frame: pd.DataFrame,
    d_front_m: float,
    *,
    run: dict[str, Any] | None = None,
    excluded_angles_deg: Iterable[float] | None = None,
    gap_deg: float = 2.5,
) -> list[pd.DataFrame]:
    """Return connected angle components in the ex6 distance band."""

    if not {"enc_deg", "distance_cm"}.issubset(frame):
        return []
    angle = pd.to_numeric(frame["enc_deg"], errors="coerce")
    distance = pd.to_numeric(frame["distance_cm"], errors="coerce") / 100.0
    echo = frame.get("echo_ok", pd.Series(1, index=frame.index)).eq(1)
    selected = (
        scan_window(frame, run)
        & angle.notna()
        & distance.notna()
        & echo
        & distance.between(d_front_m - 0.02, d_front_m + 0.05)
    )
    excluded = np.asarray(
        list(excluded_angles_deg) if excluded_angles_deg is not None else [], dtype=float
    )
    excluded = excluded[np.isfinite(excluded)]
    if len(excluded):
        values = angle.to_numpy(float)
        near_stand = np.min(np.abs(values[:, None] - excluded[None, :]), axis=1) <= gap_deg / 2
        selected &= ~pd.Series(near_stand, index=frame.index)
    chosen = frame.loc[selected].copy()
    if chosen.empty:
        return []
    chosen["_angle"] = pd.to_numeric(chosen["enc_deg"], errors="coerce")
    chosen["_distance_m"] = pd.to_numeric(chosen["distance_cm"], errors="coerce") / 100.0
    chosen = chosen.sort_values("_angle")
    group = chosen["_angle"].diff().gt(gap_deg).cumsum()
    return [part.copy() for _, part in chosen.groupby(group, sort=True)]


def _edge_slope(part: pd.DataFrame, head: bool) -> float:
    edge = part.head(3) if head else part.tail(3)
    if len(edge) < 2 or edge["_angle"].nunique() < 2:
        return np.nan
    return float(np.polyfit(edge["_angle"], edge["_distance_m"] * 1000.0, 1)[0])


def target_arc_metrics(
    frame: pd.DataFrame,
    conditions: dict[str, Any],
    *,
    run: dict[str, Any] | None = None,
    excluded_angles_deg: Iterable[float] | None = None,
) -> dict[str, float]:
    """Calculate the prescribed ex6 quick-look metrics for one run."""

    phi = angular_size_deg(conditions)
    metrics: dict[str, float] = {"phi_deg": phi}
    d = float(conditions.get("d_front_m", np.nan))
    if not np.isfinite(d):
        return metrics
    components = matching_components(
        frame, d, run=run, excluded_angles_deg=excluded_angles_deg
    )
    if not components:
        metrics.update(target_points=0)
        return metrics
    # Prefer the widest connected target interval; proximity to 0 breaks ties.
    def score(part: pd.DataFrame) -> tuple[float, int, float]:
        width = float(part["_angle"].iloc[-1] - part["_angle"].iloc[0])
        centre = float((part["_angle"].iloc[-1] + part["_angle"].iloc[0]) / 2)
        return width, len(part), -abs(centre)

    part = max(components, key=score)
    start = float(part["_angle"].iloc[0])
    end = float(part["_angle"].iloc[-1])
    width = end - start
    centre = (start + end) / 2.0
    ranges_mm = part["_distance_m"].to_numpy(float) * 1000.0
    x = part["_angle"].to_numpy(float) - centre
    curvature = np.nan
    if len(part) >= 3 and np.unique(x).size >= 3:
        curvature = float(np.polyfit(x, ranges_mm, 2)[0])

    angle = pd.to_numeric(frame.get("enc_deg"), errors="coerce")
    echo = frame.get("echo_ok", pd.Series(0, index=frame.index)).eq(1)
    window = scan_window(frame, run)
    left = window & angle.ge(start - 5) & angle.lt(start)
    right = window & angle.gt(end) & angle.le(end + 5)
    outside = left | right
    no_echo = float(100.0 * (~echo[outside]).mean()) if outside.any() else np.nan
    metrics.update(
        target_start_deg=start,
        target_end_deg=end,
        W_deg=width,
        center_deg=centre,
        median_range_error_mm=float(np.nanmedian(ranges_mm) - d * 1000.0),
        beta_M1_deg=width,
        beta_M2_deg=width - phi if np.isfinite(phi) else np.nan,
        curvature_mm_per_deg2=curvature,
        range_span_mm=float(np.nanmax(ranges_mm) - np.nanmin(ranges_mm)),
        within_range_sd_mm=float(np.nanstd(ranges_mm, ddof=1)) if len(ranges_mm) > 1 else np.nan,
        left_edge_slope_mm_per_deg=_edge_slope(part, True),
        right_edge_slope_mm_per_deg=_edge_slope(part, False),
        outside_5deg_no_echo_pct=no_echo,
        target_points=int(len(part)),
    )
    return metrics


def stand_angles(frame: pd.DataFrame, d_front_m: float, run: dict[str, Any] | None = None) -> np.ndarray:
    """Angles occupied by a stand-only run in the target distance band."""

    parts = matching_components(frame, d_front_m, run=run)
    if not parts:
        return np.array([], dtype=float)
    return np.concatenate([part["_angle"].to_numpy(float) for part in parts])
