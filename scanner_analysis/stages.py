"""Stage-by-stage analyses and figures for the scanner experiment."""

from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.optimize import curve_fit
from scipy.signal import find_peaks
from scipy.spatial import cKDTree
from scipy import stats

from .preprocessing import ProcessedRun, pin_to_pitch_deg
from .statistics import pairwise_effects, summarize_repeats


def _condition(item: ProcessedRun, name: str, default: Any = np.nan) -> Any:
    conditions = item.metadata.get("conditions", {})
    if name in conditions and not pd.isna(conditions[name]):
        return conditions[name]
    cfg_names = {"pin_deg": "PIN_DEG", "rpm": "POS_MAX_RPM"}
    return item.cfg.get(cfg_names.get(name, name), default)


def _source(item: ProcessedRun) -> str:
    return str(item.source) if item.source is not None else "<memory>"


def _difference_at(frame: pd.DataFrame, column: str, start_s: float, end_s: float) -> float:
    subset = frame[["time_s", column]].dropna().sort_values("time_s")
    if len(subset) < 2 or not np.isfinite([start_s, end_s]).all():
        return np.nan
    t = subset["time_s"].to_numpy(dtype=float)
    y = subset[column].to_numpy(dtype=float)
    if start_s < t[0] or end_s > t[-1]:
        return np.nan
    return float(np.interp(end_s, t, y) - np.interp(start_s, t, y))


def analyze_calibration(runs: Iterable[ProcessedRun]) -> dict[str, Any]:
    """Stage 0: stationary bias/noise, actual tilt, and echo availability."""

    records = []
    for item in runs:
        bias = item.metadata.get("gyro_bias_dps", {})
        noise = item.metadata.get("gyro_noise_dps", {})
        records.append(
            {
                "path": _source(item),
                "pin_deg": _condition(item, "pin_deg"),
                "theta_deg": item.metadata.get("theta_deg", np.nan),
                "gravity_g": item.metadata.get("gravity_g", np.nan),
                **{f"{axis}_bias_dps": bias.get(axis, np.nan) for axis in ("gx", "gy", "gz")},
                **{f"{axis}_noise_dps": noise.get(axis, np.nan) for axis in ("gx", "gy", "gz")},
                "echo_reception_rate": item.metadata.get("echo_reception_rate", np.nan),
            }
        )
    metrics = pd.DataFrame.from_records(records)
    values = [
        "theta_deg",
        "gravity_g",
        "gx_bias_dps",
        "gy_bias_dps",
        "gz_bias_dps",
        "gx_noise_dps",
        "gy_noise_dps",
        "gz_noise_dps",
    ]
    summary = summarize_repeats(metrics, ["pin_deg"], values) if not metrics.empty else pd.DataFrame()

    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    if not metrics.empty:
        axes[0].scatter(metrics["pin_deg"], metrics["theta_deg"], alpha=0.75)
        finite = metrics[["pin_deg", "theta_deg"]].dropna()
        if len(finite) >= 2 and finite["pin_deg"].nunique() >= 2:
            slope, intercept = np.polyfit(finite["pin_deg"], finite["theta_deg"], 1)
            x = np.linspace(finite["pin_deg"].min(), finite["pin_deg"].max(), 100)
            axes[0].plot(x, slope * x + intercept, label=f"θ={slope:.3f}·pin{intercept:+.2f}°")
            axes[0].legend()
        for axis in ("gx", "gy", "gz"):
            axes[1].scatter(metrics["pin_deg"], metrics[f"{axis}_bias_dps"], label=axis, alpha=0.75)
    axes[0].set(xlabel="Pin angle (deg)", ylabel="Accelerometer tilt θ (deg)", title="Pin-to-tilt calibration")
    axes[1].set(xlabel="Pin angle (deg)", ylabel="Stationary gyro bias (deg/s)", title="Gyro bias")
    axes[1].legend()
    fig.tight_layout()
    return {"metrics": metrics, "summary": summary, "figures": [fig]}


def analyze_rotation(runs: Iterable[ProcessedRun]) -> dict[str, Any]:
    """Stage 1: motor response and IMU angle before/after both corrections."""

    records: list[dict[str, Any]] = []
    for item in runs:
        frame = item.data
        if "encoder_angle_deg" not in frame:
            continue
        start_s = float(item.metadata.get("cmd_s", np.nan))
        reached_s = float((item.run or {}).get("reached_us") or np.nan) * 1e-6
        stop_s = float(item.metadata.get("stop_s", np.nan))
        end_s = reached_s if np.isfinite(reached_s) else stop_s
        encoder_delta = _difference_at(frame, "encoder_angle_deg", start_s, end_s)
        scan = frame.loc[frame["is_scan"], ["time_s", "encoder_angle_deg"]].dropna()
        if len(scan) >= 2:
            slope = stats.linregress(scan["time_s"], scan["encoder_angle_deg"]).slope
            actual_rpm = abs(float(slope)) / 6.0
            angular_step = float(scan["encoder_angle_deg"].diff().abs().median())
            scan_span = float(scan["encoder_angle_deg"].max() - scan["encoder_angle_deg"].min())
        else:
            actual_rpm = np.nan
            angular_step = scan_span = np.nan
        valid_scan_echoes = int(frame.loc[frame["is_scan"], "echo_valid"].sum()) if "echo_valid" in frame else 0
        record: dict[str, Any] = {
            "path": _source(item),
            "pin_deg": _condition(item, "pin_deg"),
            "theta_deg": item.metadata.get("theta_deg", np.nan),
            "target_rpm": _condition(item, "rpm"),
            "actual_rpm": actual_rpm,
            "rpm_error": actual_rpm - float(_condition(item, "rpm")),
            "encoder_delta_deg": encoder_delta,
            "reach_time_s": reached_s - start_s if np.isfinite(reached_s) else np.nan,
            "imu_sign": item.metadata.get("imu_to_encoder_sign", np.nan),
            "angular_step_deg_per_ping": angular_step,
            "valid_points_per_degree": valid_scan_echoes / scan_span if scan_span > 0 else np.nan,
        }
        variants = {
            "raw_gz": "imu_gz_raw_angle_deg",
            "bias_only_gz": "imu_gz_corrected_angle_deg",
            "raw_projected": "imu_yaw_raw_angle_deg",
            "corrected_projected": "imu_yaw_corrected_angle_deg",
        }
        for label, column in variants.items():
            value = _difference_at(frame, column, start_s, end_s) if column in frame else np.nan
            record[f"imu_{label}_delta_deg"] = value
            record[f"error_{label}_deg"] = encoder_delta - value
            record[f"abs_error_{label}_deg"] = abs(encoder_delta - value)
        records.append(record)
    metrics = pd.DataFrame.from_records(records)
    if metrics.empty:
        return {"metrics": metrics, "summary": pd.DataFrame(), "effects": pd.DataFrame(), "figures": []}

    outcomes = [
        "actual_rpm",
        "rpm_error",
        "reach_time_s",
        "error_raw_gz_deg",
        "error_bias_only_gz_deg",
        "error_raw_projected_deg",
        "error_corrected_projected_deg",
        "abs_error_raw_gz_deg",
        "abs_error_bias_only_gz_deg",
        "abs_error_raw_projected_deg",
        "abs_error_corrected_projected_deg",
        "angular_step_deg_per_ping",
        "valid_points_per_degree",
    ]
    summary = summarize_repeats(metrics, ["pin_deg", "target_rpm"], outcomes)
    effect_frames = []
    for factor in ("target_rpm", "pin_deg"):
        for outcome in outcomes:
            effect = pairwise_effects(metrics, factor, outcome)
            effect.insert(0, "factor", factor)
            effect_frames.append(effect)
    effects = pd.concat(effect_frames, ignore_index=True)

    fig, axes = plt.subplots(1, 3, figsize=(15, 4))
    labels = ["raw gz", "bias-corrected gz", "raw projected", "fully corrected"]
    error_columns = [
        "error_raw_gz_deg",
        "error_bias_only_gz_deg",
        "error_raw_projected_deg",
        "error_corrected_projected_deg",
    ]
    axes[0].boxplot([metrics[column].dropna() for column in error_columns])
    axes[0].set_xticks(range(1, len(labels) + 1), labels=labels)
    axes[0].tick_params(axis="x", rotation=25)
    axes[0].axhline(0, color="black", linewidth=0.8)
    axes[0].set(ylabel="Encoder − IMU angle (deg)", title="Correction ablation")
    for pin, subset in metrics.groupby("pin_deg", dropna=False):
        axes[1].scatter(subset["target_rpm"], subset["actual_rpm"], label=f"pin {pin:g}")
        axes[2].scatter(subset["target_rpm"], subset["reach_time_s"], label=f"pin {pin:g}")
    limits = metrics[["target_rpm", "actual_rpm"]].to_numpy(dtype=float)
    if np.isfinite(limits).any():
        low, high = np.nanmin(limits), np.nanmax(limits)
        axes[1].plot([low, high], [low, high], "k--", linewidth=0.8)
    axes[1].set(xlabel="Command rpm", ylabel="Measured rpm", title="Speed tracking")
    axes[2].set(xlabel="Command rpm", ylabel="Reach time (s)", title="Target arrival")
    axes[1].legend()
    fig.tight_layout()

    timing_fit = None
    valid = metrics[["actual_rpm", "reach_time_s"]].dropna()
    if len(valid) >= 2 and valid["actual_rpm"].nunique() >= 2:
        x = 1.0 / valid["actual_rpm"]
        timing_fit = stats.linregress(x, valid["reach_time_s"])
    return {
        "metrics": metrics,
        "summary": summary,
        "effects": effects,
        "timing_fit": timing_fit,
        "figures": [fig],
    }


def _distance_observations(runs: Iterable[ProcessedRun]) -> pd.DataFrame:
    records = []
    for item in runs:
        reference = _condition(item, "reference_distance_m")
        if pd.isna(reference):
            reference = _condition(item, "target_distance_m")
        if pd.isna(reference):
            continue
        frame = item.data
        if "echo_valid" not in frame:
            continue
        for _, row in frame.loc[frame["echo_valid"]].iterrows():
            records.append(
                {
                    "path": _source(item),
                    "reference_distance_m": float(reference),
                    "pin_deg": _condition(item, "pin_deg"),
                    "raw_m": row.get("distance_m_raw", np.nan),
                    "filtered_m": row.get("distance_m_filtered", np.nan),
                }
            )
    return pd.DataFrame.from_records(records)


def analyze_distance(runs: Iterable[ProcessedRun]) -> dict[str, Any]:
    """Stage 2: fit r=a·d+b and compare raw, filtered and calibrated errors."""

    runs = list(runs)
    observations = _distance_observations(runs)
    if observations.empty:
        return {
            "observations": observations,
            "run_metrics": pd.DataFrame(),
            "calibration": None,
            "summary": pd.DataFrame(),
            "figures": [],
        }
    run_rows = []
    for item in runs:
        reference = _condition(item, "reference_distance_m")
        if pd.isna(reference):
            reference = _condition(item, "target_distance_m")
        if pd.isna(reference) or "distance_m_raw" not in item.data:
            continue
        valid = item.data.get("echo_valid", pd.Series(False, index=item.data.index)).astype(bool)
        temperature = _condition(item, "temperature_c")
        configured_c = float(item.cfg.get("SOUND_SPEED_M_S", 343.0))
        temperature_c = float(temperature) if not pd.isna(temperature) else np.nan
        actual_c = 331.3 + 0.606 * temperature_c if np.isfinite(temperature_c) else np.nan
        filtered_mean = float(item.data.loc[valid, "distance_m_filtered"].mean())
        run_rows.append(
            {
                "path": _source(item),
                "reference_distance_m": float(reference),
                "pin_deg": _condition(item, "pin_deg"),
                "raw_m": float(item.data.loc[valid, "distance_m_raw"].mean()),
                "filtered_m": filtered_mean,
                "temperature_corrected_m": filtered_mean * actual_c / configured_c if np.isfinite(actual_c) else np.nan,
                "temperature_c": temperature_c,
                "configured_sound_speed_m_s": configured_c,
                "n_echo": int(valid.sum()),
                "n_ping": len(item.data),
                "echo_reception_rate": float(valid.mean()) if len(item.data) else np.nan,
            }
        )
    run_means = pd.DataFrame.from_records(run_rows)
    fit_data = run_means[["reference_distance_m", "filtered_m"]].dropna()
    if len(fit_data) < 2 or fit_data["reference_distance_m"].nunique() < 2:
        raise ValueError("Distance calibration needs at least two different reference distances")
    fit = stats.linregress(fit_data["reference_distance_m"], fit_data["filtered_m"])
    a, b = float(fit.slope), float(fit.intercept)
    if abs(a) < 1e-12:
        raise ValueError("Distance calibration slope is zero")
    for frame in (observations, run_means):
        frame["calibrated_m"] = (frame["filtered_m"] - b) / a
        frame["error_raw_mm"] = 1000.0 * (frame["raw_m"] - frame["reference_distance_m"])
        frame["error_filtered_mm"] = 1000.0 * (frame["filtered_m"] - frame["reference_distance_m"])
        if "temperature_corrected_m" in frame:
            frame["error_temperature_mm"] = 1000.0 * (
                frame["temperature_corrected_m"] - frame["reference_distance_m"]
            )
        frame["error_calibrated_mm"] = 1000.0 * (frame["calibrated_m"] - frame["reference_distance_m"])
        for error_name in (
            "error_raw_mm",
            "error_filtered_mm",
            "error_temperature_mm",
            "error_calibrated_mm",
        ):
            if error_name in frame:
                frame["abs_" + error_name] = frame[error_name].abs()
    summary = summarize_repeats(
        run_means,
        ["reference_distance_m", "pin_deg"],
        [
            "error_raw_mm", "error_filtered_mm", "error_temperature_mm", "error_calibrated_mm",
            "abs_error_raw_mm", "abs_error_filtered_mm", "abs_error_temperature_mm",
            "abs_error_calibrated_mm", "echo_reception_rate",
        ],
    )

    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    axes[0].scatter(run_means["reference_distance_m"], run_means["filtered_m"], alpha=0.75)
    x = np.linspace(run_means["reference_distance_m"].min(), run_means["reference_distance_m"].max(), 100)
    axes[0].plot(x, x, "k--", label="ideal")
    axes[0].plot(x, a * x + b, label=f"r={a:.4f}d{b:+.4f} m")
    axes[0].set(xlabel="Reference d (m)", ylabel="Measured r (m)", title="Distance calibration")
    axes[0].legend()
    error_columns = ["error_raw_mm", "error_filtered_mm", "error_temperature_mm", "error_calibrated_mm"]
    distance_labels = ["raw", "median", "temperature", "regression"]
    axes[1].boxplot([run_means[c].dropna() for c in error_columns])
    axes[1].set_xticks(range(1, len(distance_labels) + 1), labels=distance_labels)
    axes[1].axhline(0, color="black", linewidth=0.8)
    axes[1].set(ylabel="Error (mm)", title="Before/after correction")
    fig.tight_layout()
    assumed_c = float(run_means["configured_sound_speed_m_s"].median())
    calibration = {
        "a": a,
        "b_m": b,
        "r_squared": float(fit.rvalue**2),
        "sound_speed_equivalent_m_s": assumed_c * a,
        "formula": "d_corrected = (r_measured - b_m) / a",
    }
    return {
        "observations": observations,
        "run_metrics": run_means,
        "calibration": calibration,
        "summary": summary,
        "mae_mm": {
            label: float(run_means[column].abs().mean())
            for label, column in {
                "raw": "error_raw_mm",
                "median": "error_filtered_mm",
                "temperature": "error_temperature_mm",
                "regression": "error_calibrated_mm",
            }.items()
        },
        "figures": [fig],
    }


def apply_distance_calibration(values: pd.Series | np.ndarray, calibration: dict[str, float] | None):
    """Apply the inverse of the measured-distance regression."""

    if calibration is None:
        return values
    return (values - calibration["b_m"]) / calibration["a"]


def analyze_detection_range(
    runs: Iterable[ProcessedRun], *, tolerance_m: float = 0.05, target_width_m: float = 0.0,
    detection_threshold: float = 0.8,
) -> dict[str, Any]:
    """Stage 3: detection-rate map and effective beam width.

    Fixed-sensor STATIC runs use ``bearing_deg`` from conditions. MOVE runs use
    encoder angle for each ping. A hit obeys ``|r-d| <= tolerance_m`` and the
    denominator includes missing echoes.
    """

    rows = []
    for item in runs:
        target = _condition(item, "target_distance_m")
        if pd.isna(target):
            target = _condition(item, "reference_distance_m")
        if pd.isna(target):
            continue
        fixed_bearing = _condition(item, "bearing_deg")
        for _, sample in item.data.iterrows():
            bearing = sample.get("encoder_angle_deg", fixed_bearing)
            if pd.isna(bearing):
                bearing = fixed_bearing
            distance = sample.get("distance_m_filtered", np.nan)
            hit = bool(np.isfinite(distance) and abs(distance - float(target)) <= tolerance_m)
            rows.append(
                {
                    "path": _source(item),
                    "bearing_deg": float(bearing),
                    "target_distance_m": float(target),
                    "hit": hit,
                    "echo_valid": bool(sample.get("echo_valid", False)),
                }
            )
    samples = pd.DataFrame.from_records(rows)
    if samples.empty:
        return {"samples": samples, "detection": pd.DataFrame(), "beam": pd.DataFrame(), "figures": []}
    # Encoder angles rarely repeat exactly, so use a one-degree bin for MOVE data.
    samples["bearing_bin_deg"] = samples["bearing_deg"].round()
    detection = (
        samples.groupby(["target_distance_m", "bearing_bin_deg"], dropna=False)
        .agg(detection_rate=("hit", "mean"), echo_rate=("echo_valid", "mean"), n=("hit", "size"))
        .reset_index()
    )
    beam_rows = []
    for distance, subset in detection.groupby("target_distance_m"):
        detected = subset.loc[subset["detection_rate"] >= detection_threshold]
        angular_size = np.degrees(2 * np.arctan2(target_width_m, 2 * distance)) if target_width_m > 0 else 0.0
        observed = detected["bearing_bin_deg"].max() - detected["bearing_bin_deg"].min() if len(detected) else np.nan
        beam_rows.append(
            {
                "target_distance_m": distance,
                "observed_width_deg": observed,
                "target_angular_size_deg": angular_size,
                "beta_effective_deg": max(0.0, observed - angular_size) if np.isfinite(observed) else np.nan,
                "detection_threshold": detection_threshold,
            }
        )
    beam = pd.DataFrame.from_records(beam_rows)
    pivot = detection.pivot(index="target_distance_m", columns="bearing_bin_deg", values="detection_rate")
    fig, ax = plt.subplots(figsize=(9, 4))
    image = ax.imshow(
        pivot.to_numpy(), aspect="auto", origin="lower", vmin=0, vmax=1,
        extent=[pivot.columns.min(), pivot.columns.max(), pivot.index.min(), pivot.index.max()],
    )
    ax.set(xlabel="Bearing α (deg)", ylabel="Target distance (m)", title="Detection rate (missing echoes included)")
    fig.colorbar(image, ax=ax, label="Detection rate")
    fig.tight_layout()
    return {"samples": samples, "detection": detection, "beam": beam, "figures": [fig]}


def _infer_separated(item: ProcessedRun, prominence_m: float, min_peak_spacing_deg: float) -> bool:
    frame = item.data[["encoder_angle_deg", "distance_m_filtered"]].dropna().sort_values("encoder_angle_deg")
    if len(frame) < 5:
        return False
    angle_step = max(float(frame["encoder_angle_deg"].diff().abs().median()), 1e-6)
    min_samples = max(1, int(round(min_peak_spacing_deg / angle_step)))
    peaks, _ = find_peaks(-frame["distance_m_filtered"].to_numpy(), prominence=prominence_m, distance=min_samples)
    return len(peaks) >= 2


def _logistic(x, x0, scale):
    return 1.0 / (1.0 + np.exp(-(x - x0) / scale))


def analyze_separation(
    runs: Iterable[ProcessedRun], *, threshold: float = 0.8, prominence_m: float = 0.03,
    min_peak_spacing_deg: float = 2.0,
) -> dict[str, Any]:
    """Stage 4: measured separation-rate curves and threshold spacing.

    A boolean ``separated`` in conditions takes precedence. Otherwise two range
    minima are detected automatically; review that inferred label against the
    A-only/B-only scans before reporting it.
    """

    records = []
    for item in runs:
        spacing = _condition(item, "separation_m")
        if pd.isna(spacing):
            continue
        manual = _condition(item, "separated", default=np.nan)
        inferred = pd.isna(manual)
        if inferred:
            separated = _infer_separated(item, prominence_m, min_peak_spacing_deg)
        elif isinstance(manual, str):
            separated = manual.strip().lower() in {"1", "true", "yes", "y", "separated"}
        else:
            separated = bool(manual)
        records.append(
            {
                "path": _source(item),
                "layout": _condition(item, "layout", "unspecified"),
                "target_range_m": _condition(item, "target_range_m"),
                "separation_m": float(spacing),
                "separated": separated,
                "label_inferred": inferred,
            }
        )
    trials = pd.DataFrame.from_records(records)
    if trials.empty:
        return {"trials": trials, "rates": pd.DataFrame(), "fits": pd.DataFrame(), "figures": []}
    rates = (
        trials.groupby(["layout", "target_range_m", "separation_m"], dropna=False)
        .agg(separation_rate=("separated", "mean"), n=("separated", "size"), inferred_fraction=("label_inferred", "mean"))
        .reset_index()
    )
    fit_rows = []
    fig, ax = plt.subplots(figsize=(8, 5))
    for keys, subset in rates.groupby(["layout", "target_range_m"], dropna=False):
        label = f"{keys[0]}, D={keys[1]:g} m"
        ax.plot(subset["separation_m"], subset["separation_rate"], "o", label=label)
        threshold_spacing = np.nan
        x0 = scale = np.nan
        if len(subset) >= 3 and subset["separation_rate"].nunique() >= 2:
            try:
                params, _ = curve_fit(
                    _logistic,
                    subset["separation_m"],
                    subset["separation_rate"],
                    p0=[subset["separation_m"].median(), max(subset["separation_m"].std(), 0.01)],
                    bounds=([-np.inf, 1e-5], [np.inf, np.inf]),
                    maxfev=10000,
                )
                x0, scale = map(float, params)
                threshold_spacing = x0 + scale * np.log(threshold / (1 - threshold))
                x = np.linspace(subset["separation_m"].min(), subset["separation_m"].max(), 100)
                ax.plot(x, _logistic(x, *params), "-")
            except (RuntimeError, ValueError):
                pass
        if not np.isfinite(threshold_spacing):
            passing = subset.loc[subset["separation_rate"] >= threshold, "separation_m"]
            threshold_spacing = passing.min() if len(passing) else np.nan
        fit_rows.append(
            {"layout": keys[0], "target_range_m": keys[1], "x0_m": x0, "scale_m": scale,
             "threshold": threshold, "minimum_separation_m": threshold_spacing}
        )
    ax.axhline(threshold, color="black", linestyle="--", linewidth=0.8)
    ax.set(xlabel="Target separation s (m)", ylabel="Separation rate", ylim=(-0.05, 1.05), title="Two-target separation")
    ax.legend()
    fig.tight_layout()
    return {"trials": trials, "rates": rates, "fits": pd.DataFrame(fit_rows), "figures": [fig]}


def build_point_cloud(
    runs: Iterable[ProcessedRun], *, distance_calibration: dict[str, float] | None = None,
    sensor_offset_m: float = 0.0, sensor_height_m: float = 0.0,
    theta_override_deg: float | None = None,
) -> pd.DataFrame:
    """Stage 5: convert synchronized valid echoes to a 3D point cloud.

    Positive θ points upward. For a downward scan the signed IMU mounting axis
    must therefore produce negative θ (or pass ``theta_override_deg``).
    """

    clouds = []
    for item in runs:
        frame = item.data
        needed = {"encoder_angle_deg", "distance_m_filtered", "echo_valid"}
        if not needed.issubset(frame.columns):
            continue
        subset = frame.loc[frame["echo_valid"], ["time_s", "encoder_angle_deg", "distance_m_filtered"]].dropna().copy()
        if subset.empty:
            continue
        if theta_override_deg is not None:
            theta_deg = theta_override_deg
        else:
            pin = _condition(item, "pin_deg", item.cfg.get("PIN_DEG", np.nan))
            theta_deg = pin_to_pitch_deg(pin) if not pd.isna(pin) else item.metadata.get("theta_deg", np.nan)
        if not np.isfinite(theta_deg):
            continue
        distance = np.asarray(apply_distance_calibration(subset["distance_m_filtered"], distance_calibration), dtype=float)
        psi = np.radians(subset["encoder_angle_deg"].to_numpy(dtype=float))
        theta = np.radians(float(theta_deg))
        radial = sensor_offset_m + distance * np.cos(theta)
        subset["distance_m"] = distance
        subset["theta_deg"] = theta_deg
        subset["x_m"] = radial * np.cos(psi)
        subset["y_m"] = radial * np.sin(psi)
        subset["z_m"] = sensor_height_m + distance * np.sin(theta)
        subset["path"] = _source(item)
        # pandas propagates frame.attrs to slices. The preprocessing metadata
        # contains NumPy vectors, which makes attrs equality ambiguous during
        # concatenation across runs.
        subset.attrs = {}
        clouds.append(subset)
    return pd.concat(clouds, ignore_index=True) if clouds else pd.DataFrame(
        columns=["time_s", "encoder_angle_deg", "distance_m", "theta_deg", "x_m", "y_m", "z_m", "path"]
    )


def classify_floor_points(
    cloud: pd.DataFrame, *, floor_z_m: float = 0.0, tolerance_m: float = 0.03
) -> pd.DataFrame:
    """Label points near the measured floor height; preserve the input cloud."""

    result = cloud.copy()
    if "z_m" not in result:
        raise ValueError("Point cloud needs a z_m column")
    result["class"] = np.where(
        result["z_m"].between(floor_z_m - tolerance_m, floor_z_m + tolerance_m),
        "floor",
        "obstacle",
    )
    return result


def compare_point_cloud_to_truth(cloud: pd.DataFrame, truth: pd.DataFrame) -> pd.DataFrame:
    """Nearest measured point for each known XYZ target location."""

    coordinate_columns = ["x_m", "y_m", "z_m"]
    if cloud.empty or truth.empty:
        return pd.DataFrame()
    if not set(coordinate_columns).issubset(cloud) or not set(coordinate_columns).issubset(truth):
        raise ValueError("Both cloud and truth need x_m, y_m and z_m columns")
    tree = cKDTree(cloud[coordinate_columns].to_numpy(dtype=float))
    distance, index = tree.query(truth[coordinate_columns].to_numpy(dtype=float))
    result = truth.reset_index(drop=True).copy()
    nearest = cloud.iloc[index].reset_index(drop=True)
    for axis in "xyz":
        result[f"measured_{axis}_m"] = nearest[f"{axis}_m"]
        result[f"error_{axis}_m"] = nearest[f"{axis}_m"] - result[f"{axis}_m"]
    result["position_error_m"] = distance
    return result


def propagate_position_error(
    *, range_m: float | np.ndarray, angle_error_deg: float | np.ndarray,
    distance_error_m: float | np.ndarray, tilt_error_deg: float | np.ndarray,
    beam_width_deg: float | np.ndarray = 0.0,
) -> pd.DataFrame:
    """First-order 3D error budget from the project brief.

    Angular inputs are treated as small one-sigma or bound values consistently;
    the caller must not mix the two interpretations. Beam height is reported
    separately and included in the RSS total.
    """

    r, yaw, dr, tilt, beam = np.broadcast_arrays(
        np.asarray(range_m, dtype=float),
        np.asarray(angle_error_deg, dtype=float),
        np.asarray(distance_error_m, dtype=float),
        np.asarray(tilt_error_deg, dtype=float),
        np.asarray(beam_width_deg, dtype=float),
    )
    lateral = r * np.radians(yaw)
    forward = np.abs(dr)
    tilt_height = r * np.radians(tilt)
    beam_height = r * np.tan(np.radians(beam) / 2.0)
    height = np.hypot(tilt_height, beam_height)
    total = np.sqrt(lateral**2 + forward**2 + height**2)
    return pd.DataFrame(
        {
            "range_m": r.ravel(),
            "lateral_error_m": lateral.ravel(),
            "forward_error_m": forward.ravel(),
            "tilt_height_error_m": tilt_height.ravel(),
            "beam_edge_height_m": beam_height.ravel(),
            "height_error_m": height.ravel(),
            "predicted_3d_error_m": total.ravel(),
        }
    )


def plot_point_cloud(cloud: pd.DataFrame, truth: pd.DataFrame | None = None):
    """Plot the integrated 3D scan and optional known target coordinates."""

    fig = plt.figure(figsize=(8, 6))
    ax = fig.add_subplot(111, projection="3d")
    if not cloud.empty:
        color = cloud["distance_m"] if "distance_m" in cloud else cloud["z_m"]
        points = ax.scatter(cloud["x_m"], cloud["y_m"], cloud["z_m"], c=color, s=5, cmap="viridis")
        fig.colorbar(points, ax=ax, label="Range (m)", shrink=0.7)
    if truth is not None and not truth.empty:
        ax.scatter(truth["x_m"], truth["y_m"], truth["z_m"], marker="x", s=60, c="red", label="truth")
        ax.legend()
    ax.set(xlabel="x (m)", ylabel="y (m)", zlabel="z (m)", title="Integrated 3D scan")
    fig.tight_layout()
    return fig

