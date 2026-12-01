"""Common preprocessing shared by all experiment stages."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal

import numpy as np
import pandas as pd

from .parsing import parse_log


@dataclass
class ProcessedRun:
    """A parsed and synchronized measurement run."""

    source: Path | None
    cfg: dict[str, Any]
    run: dict[str, Any] | None
    data: pd.DataFrame
    metadata: dict[str, Any] = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)


def pin_to_pitch_deg(pin_deg: float) -> float:
    """Professor-notebook convention: positive pin angles point downward."""

    return -float(pin_deg)


def _as_float(value: Any, default: float = np.nan) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _time_scale(unit: str | None) -> float:
    normalized = (unit or "ms").replace("μ", "µ").lower()
    return {"s": 1.0, "ms": 1e-3, "µs": 1e-6, "us": 1e-6}.get(normalized, 1e-3)


def _cumulative_trapezoid(values: pd.Series, time_s: pd.Series) -> np.ndarray:
    """Integrate on actual timestamps, tolerating isolated missing samples."""

    y = pd.to_numeric(values, errors="coerce")
    t = pd.to_numeric(time_s, errors="coerce").to_numpy(dtype=float)
    result = np.full(len(y), np.nan)
    valid_t = np.isfinite(t)
    if valid_t.sum() < 2 or y.notna().sum() < 2:
        return result
    # An isolated failed register read should not destroy the remainder of the
    # integral. Do not fabricate a fully absent IMU stream.
    y_filled = y.interpolate(limit=2, limit_direction="both").to_numpy(dtype=float)
    valid = valid_t & np.isfinite(y_filled)
    indices = np.flatnonzero(valid)
    if len(indices) < 2:
        return result
    start = indices[0]
    result[start] = 0.0
    for idx in range(start + 1, len(y_filled)):
        if not (valid[idx] and valid[idx - 1]):
            result[idx] = result[idx - 1]
            continue
        dt = t[idx] - t[idx - 1]
        if dt < 0:
            result[idx] = np.nan
        elif dt == 0:
            result[idx] = result[idx - 1]
        else:
            result[idx] = result[idx - 1] + 0.5 * (y_filled[idx] + y_filled[idx - 1]) * dt
    return result


def _gravity_orientation(
    frame: pd.DataFrame, rest_mask: np.ndarray, tilt_axis: Literal["pitch", "roll", "magnitude"]
) -> dict[str, Any]:
    axes = ["ax", "ay", "az"]
    if not set(axes).issubset(frame.columns):
        return {"up_vector": np.full(3, np.nan), "theta_deg": np.nan}
    rest = frame.loc[rest_mask, axes].apply(pd.to_numeric, errors="coerce").dropna()
    if rest.empty:
        return {"up_vector": np.full(3, np.nan), "theta_deg": np.nan}
    gravity = rest.mean().to_numpy(dtype=float)
    norm = np.linalg.norm(gravity)
    if not np.isfinite(norm) or norm < 1e-9:
        return {"up_vector": np.full(3, np.nan), "theta_deg": np.nan}
    up = gravity / norm
    roll = np.degrees(np.arctan2(up[1], up[2]))
    pitch = np.degrees(np.arctan2(-up[0], np.hypot(up[1], up[2])))
    magnitude = np.degrees(np.arctan2(np.hypot(up[0], up[1]), up[2]))
    theta = {"pitch": pitch, "roll": roll, "magnitude": magnitude}[tilt_axis]
    return {
        "up_vector": up,
        "gravity_g": norm,
        "roll_deg": roll,
        "pitch_deg": pitch,
        "tilt_magnitude_deg": magnitude,
        "theta_deg": theta,
        "accel_noise_g": rest.std(ddof=1).to_numpy(dtype=float),
    }


def _correlation_sign(frame: pd.DataFrame, scan_mask: np.ndarray) -> tuple[int, float]:
    needed = {"encoder_angle_deg", "gyro_yaw_corrected_dps", "time_s"}
    if not needed.issubset(frame.columns) or scan_mask.sum() < 4:
        return 1, np.nan
    subset = frame.loc[scan_mask, list(needed)].dropna().sort_values("time_s")
    if len(subset) < 4 or subset["encoder_angle_deg"].nunique() < 2:
        return 1, np.nan
    t = subset["time_s"].to_numpy(dtype=float)
    if np.any(np.diff(t) <= 0):
        return 1, np.nan
    encoder_rate = np.gradient(subset["encoder_angle_deg"].to_numpy(dtype=float), t)
    gyro_rate = subset["gyro_yaw_corrected_dps"].to_numpy(dtype=float)
    if np.nanstd(encoder_rate) < 1e-12 or np.nanstd(gyro_rate) < 1e-12:
        # Constant-rate scans have little correlation information. The median
        # direction is still a reliable sign check.
        product = np.nanmedian(encoder_rate) * np.nanmedian(gyro_rate)
        return (-1 if product < 0 else 1), np.nan
    corr = float(np.corrcoef(encoder_rate, gyro_rate)[0, 1])
    return (-1 if corr < 0 else 1), corr


def preprocess_run(
    df: pd.DataFrame,
    cfg: dict[str, Any],
    run: dict[str, Any] | None = None,
    *,
    tilt_axis: Literal["pitch", "roll", "magnitude"] = "pitch",
    median_window: int = 3,
    source: str | Path | None = None,
) -> ProcessedRun:
    """Apply the project's common synchronization and sensor corrections.

    ``tilt_axis`` must match the IMU mounting after the team identifies it. The
    default is the conventional MPU pitch definition. ``magnitude`` is useful
    before the mounting sign is known but intentionally loses up/down sign.
    """

    frame = df.copy()
    warnings = list(cfg.get("_warnings", []))
    units = dict(df.attrs.get("units", {}))
    metadata: dict[str, Any] = {"tilt_axis": tilt_axis}

    if "time" not in frame:
        raise ValueError("Log must contain a time column")
    frame["time_s"] = pd.to_numeric(frame["time"], errors="coerce") * _time_scale(units.get("time"))
    if frame["time_s"].notna().sum() > 1 and (frame["time_s"].dropna().diff().dropna() < 0).any():
        warnings.append("Timestamps are not monotonic; integrations across reversals are NaN")

    mode = str(cfg.get("mode", "")).upper()
    is_static = mode == "STATIC" or str((run or {}).get("kind", "")).lower() == "static"
    cmd_s = _as_float((run or {}).get("cmd_us")) * 1e-6
    if not np.isfinite(cmd_s):
        cmd_s = _as_float(cfg.get("REST_MS"), 0.0) * 1e-3
    stop_s = _as_float((run or {}).get("stop_us")) * 1e-6
    if not np.isfinite(stop_s):
        stop_s = float(frame["time_s"].max())
    finite_time = np.isfinite(frame["time_s"].to_numpy())
    rest_mask = (frame["time_s"].to_numpy() < cmd_s) & finite_time
    if is_static:
        rest_mask = finite_time
    elif rest_mask.sum() < 2:
        # Single-sensor IMU runs do not have cmdUs. Use at most the first two
        # seconds as a pragmatic calibration interval and make it explicit.
        cutoff = min(float(frame["time_s"].max()), 2.0)
        rest_mask = (frame["time_s"].to_numpy() <= cutoff) & np.isfinite(frame["time_s"].to_numpy())
        warnings.append("No usable pre-command interval; first up-to-2 s used as rest calibration")
    scan_mask = (
        (frame["time_s"].to_numpy() >= cmd_s)
        & (frame["time_s"].to_numpy() <= stop_s)
        & finite_time
    )
    if is_static:
        scan_mask[:] = False
    frame["is_rest"] = rest_mask
    frame["is_scan"] = scan_mask
    metadata.update({"cmd_s": cmd_s, "stop_s": stop_s})

    counts_per_rev = _as_float((run or {}).get("counts_per_rev"))
    if not np.isfinite(counts_per_rev):
        counts_per_rev = _as_float(cfg.get("COUNTS_PER_REV"), 2800.0)
    if "N" in frame:
        counts = pd.to_numeric(frame["N"], errors="coerce")
        frame["encoder_angle_raw_deg"] = counts * 360.0 / counts_per_rev
        origin_n = _as_float((run or {}).get("origin_n"), 0.0)
        origin_angle = _as_float((run or {}).get("origin_angle_deg"), 0.0)
        encoder_sign = _as_float((run or {}).get("sign"), 1.0)
        frame["encoder_angle_deg"] = origin_angle + encoder_sign * (counts - origin_n) * 360.0 / counts_per_rev
        metadata.update(
            {
                "counts_per_rev": counts_per_rev,
                "encoder_resolution_deg": 360.0 / counts_per_rev,
                "encoder_sign": encoder_sign,
            }
        )

    orientation = _gravity_orientation(frame, rest_mask, tilt_axis)
    metadata.update(orientation)

    gyro_axes = ["gx", "gy", "gz"]
    if set(gyro_axes).issubset(frame.columns) and frame[gyro_axes].notna().any().any():
        gyro = frame[gyro_axes].apply(pd.to_numeric, errors="coerce")
        bias = gyro.loc[rest_mask].mean()
        metadata["gyro_bias_dps"] = bias.to_dict()
        metadata["gyro_noise_dps"] = gyro.loc[rest_mask].std(ddof=1).to_dict()
        corrected = gyro - bias
        for axis in gyro_axes:
            frame[f"{axis}_corrected_dps"] = corrected[axis]
        up = np.asarray(orientation["up_vector"], dtype=float)
        if np.all(np.isfinite(up)):
            frame["gyro_yaw_raw_dps"] = gyro.to_numpy() @ up
            frame["gyro_yaw_corrected_dps"] = corrected.to_numpy() @ up
        else:
            frame["gyro_yaw_raw_dps"] = np.nan
            frame["gyro_yaw_corrected_dps"] = np.nan
        frame["gyro_gz_raw_dps"] = gyro["gz"]
        frame["gyro_gz_corrected_dps"] = corrected["gz"]

        imu_sign, sign_corr = _correlation_sign(frame, scan_mask)
        metadata.update({"imu_to_encoder_sign": imu_sign, "sign_correlation": sign_corr})
        for rate_name in (
            "gyro_yaw_raw_dps",
            "gyro_yaw_corrected_dps",
            "gyro_gz_raw_dps",
            "gyro_gz_corrected_dps",
        ):
            frame[rate_name] *= imu_sign
            angle_name = rate_name.replace("gyro_", "imu_").replace("_dps", "_angle_deg")
            frame[angle_name] = _cumulative_trapezoid(frame[rate_name], frame["time_s"])
    else:
        warnings.append("IMU columns are missing or entirely empty; IMU corrections were skipped")

    if "echo_ok" in frame:
        valid_echo = pd.to_numeric(frame["echo_ok"], errors="coerce").eq(1)
    else:
        valid_echo = pd.Series(False, index=frame.index)
    if "distance" in frame:
        distance_m = pd.to_numeric(frame["distance"], errors="coerce") / 100.0
        frame["echo_valid"] = valid_echo & distance_m.notna() & distance_m.ge(0)
        frame["distance_m_raw"] = distance_m.where(frame["echo_valid"])
        if median_window < 1 or median_window % 2 == 0:
            raise ValueError("median_window must be a positive odd integer")
        frame["distance_m_filtered"] = frame["distance_m_raw"].rolling(
            median_window, center=True, min_periods=1
        ).median()
        metadata["echo_reception_rate"] = float(frame["echo_valid"].mean()) if len(frame) else np.nan

    frame.attrs.update(df.attrs)
    frame.attrs["preprocessing"] = metadata
    return ProcessedRun(
        Path(source) if source is not None else None,
        cfg,
        run,
        frame,
        metadata,
        warnings,
    )


def preprocess_log(
    path: str | Path,
    *,
    tilt_axis: Literal["pitch", "roll", "magnitude"] = "pitch",
    median_window: int = 3,
) -> ProcessedRun:
    """Parse and preprocess one log file."""

    cfg, df, run = parse_log(path)
    return preprocess_run(
        df, cfg, run, tilt_axis=tilt_axis, median_window=median_window, source=path
    )

