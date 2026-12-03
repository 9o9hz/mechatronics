"""Fast, deliberately non-final plots and metrics for each test."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from scanner_analysis.ex6 import angular_size_deg, stand_angles, target_arc_metrics

from .quality import quality_metrics


def _trapz(values: np.ndarray, time_s: np.ndarray) -> np.ndarray:
    result = np.zeros(len(values), dtype=float)
    if len(values) < 2:
        return result
    dt = np.diff(time_s)
    increments = 0.5 * (values[1:] + values[:-1]) * dt
    increments[~np.isfinite(increments) | (dt < 0) | (dt > 0.5)] = 0
    result[1:] = np.cumsum(increments)
    return result


def _at(time_s: np.ndarray, values: np.ndarray, query: float) -> float:
    valid = np.isfinite(time_s) & np.isfinite(values)
    if valid.sum() < 2 or query < time_s[valid].min() or query > time_s[valid].max():
        return np.nan
    return float(np.interp(query, time_s[valid], values[valid]))


def _save(fig, prefix: Path, suffix: str, images: list[str]) -> None:
    path = prefix.with_name(prefix.name + "_" + suffix + ".png")
    fig.savefig(path, dpi=160, bbox_inches="tight")
    plt.close(fig)
    images.append(path.name)


def create_quicklook(
    experiment: str,
    frame: pd.DataFrame,
    cfg: dict[str, Any],
    run: dict[str, Any] | None,
    conditions: dict[str, Any],
    prefix: Path,
    *,
    corrupt_line_count: int = 0,
) -> tuple[dict[str, Any], list[str], list[str]]:
    metrics: dict[str, Any] = {}
    images: list[str] = []
    warnings: list[str] = []
    if frame.empty:
        return metrics, images, ["데이터 행이 없습니다."]

    t = frame.get("t_s", pd.Series(np.nan, index=frame.index)).to_numpy(float)
    echo = frame.get("echo_ok", pd.Series(0, index=frame.index)).eq(1)
    distance = frame.get("distance_cm", pd.Series(np.nan, index=frame.index)) / 100.0
    metrics["rows"] = int(len(frame))
    metrics.update(quality_metrics(frame, corrupt_line_count))
    metrics["echo_rate_pct"] = float(100 * echo.mean())
    if echo.any():
        metrics["mean_distance_m"] = float(distance[echo].mean())

    gyro_columns = ["gx_dps", "gy_dps", "gz_dps"]
    accel_columns = ["ax_g", "ay_g", "az_g"]
    cmd_s = float((run or {}).get("cmd_us") or np.nan) * 1e-6
    if not np.isfinite(cmd_s):
        cmd_s = float(cfg.get("REST_MS", 2000)) / 1000.0
    rest = np.isfinite(t) & (t < cmd_s)
    if str(cfg.get("mode", "")).upper() == "STATIC":
        rest = np.isfinite(t)
    if set(gyro_columns).issubset(frame) and frame[gyro_columns].notna().any().any():
        bias = frame.loc[rest, gyro_columns].mean()
        noise = frame.loc[rest, gyro_columns].std(ddof=1)
        for axis in ("gx", "gy", "gz"):
            metrics[f"{axis}_bias_dps"] = float(bias[f"{axis}_dps"])
            metrics[f"{axis}_noise_dps"] = float(noise[f"{axis}_dps"])
    else:
        warnings.append("IMU 값이 없어 자이로 quick-look을 생략했습니다.")

    up = np.full(3, np.nan)
    if set(accel_columns).issubset(frame):
        gravity = frame.loc[rest, accel_columns].mean().to_numpy(float)
        norm = np.linalg.norm(gravity)
        if np.isfinite(norm) and norm > 0:
            up = gravity / norm
            metrics["gravity_g"] = float(norm)
            metrics["accel_tilt_deg"] = float(np.degrees(np.arccos(np.clip(up[2], -1, 1))))

    if experiment in {"ex1", "ex2"} and "enc_deg" in frame and set(gyro_columns).issubset(frame):
        gyro = frame[gyro_columns].to_numpy(float)
        bias_vector = frame.loc[rest, gyro_columns].mean().to_numpy(float)
        if not np.isfinite(up).all() or not np.isfinite(bias_vector).all():
            warnings.append("정지구간 IMU 기준을 만들 수 없어 회전 비교를 생략했습니다.")
        else:
            projected = (gyro - bias_vector) @ up
            gz_raw = gyro[:, 2]
            gz_corrected = gyro[:, 2] - bias_vector[2]
            enc = frame["enc_deg"].to_numpy(float)
            scan = np.isfinite(t) & (t >= cmd_s)
            stop_s = float((run or {}).get("stop_us") or np.nan) * 1e-6
            if np.isfinite(stop_s):
                scan &= t <= stop_s
            enc_rate = np.gradient(enc, t, edge_order=1) if len(t) > 1 else np.full(len(t), np.nan)
            sign = -1.0 if np.nanmedian(enc_rate[scan]) * np.nanmedian(projected[scan]) < 0 else 1.0
            metrics["imu_to_encoder_sign"] = int(sign)
            yaw = _trapz(sign * projected, t)
            yaw_raw_gz = _trapz(sign * gz_raw, t)
            yaw_bias_gz = _trapz(sign * gz_corrected, t)
            enc0, yaw0 = _at(t, enc, cmd_s), _at(t, yaw, cmd_s)
            raw0, bias0 = _at(t, yaw_raw_gz, cmd_s), _at(t, yaw_bias_gz, cmd_s)
            enc_rel, yaw_rel = enc - enc0, yaw - yaw0
            raw_rel, bias_rel = yaw_raw_gz - raw0, yaw_bias_gz - bias0
            end_s = float((run or {}).get("reached_us") or np.nan) * 1e-6
            if not np.isfinite(end_s):
                end_s = float(np.nanmax(t[scan])) if scan.any() else float(np.nanmax(t))
            metrics["final_angle_error_deg"] = _at(t, enc_rel - yaw_rel, end_s)
            if scan.any():
                metrics["mean_rate_difference_dps"] = float(np.nanmean(enc_rate[scan] - sign * projected[scan]))
            fig, axes = plt.subplots(2, 1, figsize=(9, 7), sharex=True)
            axes[0].plot(t - cmd_s, enc_rel, label="encoder")
            axes[0].plot(t - cmd_s, yaw_rel, label="bias + projected IMU")
            axes[0].plot(t - cmd_s, raw_rel, ":", label="raw gz")
            axes[0].plot(t - cmd_s, bias_rel, "--", label="bias-corrected gz")
            axes[0].set(ylabel="Relative angle (deg)", title="Encoder and IMU quick-look")
            axes[0].legend(fontsize=8)
            axes[1].plot(t - cmd_s, enc_rel - yaw_rel)
            axes[1].axhline(0, color="black", linewidth=0.8)
            axes[1].set(xlabel="Time from command (s)", ylabel="Encoder − IMU (deg)")
            for axis in axes:
                axis.grid(alpha=0.25)
            fig.tight_layout()
            _save(fig, prefix, "imu_encoder", images)

            if experiment == "ex2" and scan.sum() >= 3:
                slope, intercept = np.polyfit(t[scan], frame.loc[scan, "N_count"], 1)
                actual_rpm = abs(float(slope)) * 60.0 / float(cfg.get("COUNTS_PER_REV", 2800))
                target_rpm = float(cfg.get("POS_MAX_RPM", np.nan))
                metrics.update(
                    actual_rpm=actual_rpm,
                    target_rpm=target_rpm,
                    rpm_error=actual_rpm - target_rpm,
                    reach_time_s=(float((run or {}).get("reached_us") or np.nan)
                                  - float((run or {}).get("cmd_us") or np.nan)) * 1e-6,
                )

    if experiment == "ex3" and "reference_m" in conditions:
        valid = echo & distance.notna()
        error_mm = 1000 * (distance[valid] - float(conditions["reference_m"]))
        if valid.any():
            metrics.update(
                mean_error_mm=float(error_mm.mean()),
                mae_mm=float(error_mm.abs().mean()),
                error_sd_mm=float(error_mm.std(ddof=1)),
            )
            fig, ax = plt.subplots(figsize=(7, 4))
            ax.hist(distance[valid], bins="auto", edgecolor="black")
            ax.axvline(float(conditions["reference_m"]), color="red", linestyle="--", label="reference")
            ax.set(xlabel="Distance (m)", ylabel="Count", title="Distance quick-look")
            ax.legend()
            fig.tight_layout()
            _save(fig, prefix, "distance_hist", images)

    if experiment == "ex4" and "reference_m" in conditions:
        tolerance = float(conditions.get("tolerance_mm", 30.0)) / 1000.0
        detected = echo & distance.sub(float(conditions["reference_m"])).abs().le(tolerance)
        metrics["detection_rate_pct"] = float(100 * detected.sum() / len(frame))

    if experiment == "ex6":
        excluded: list[float] = []
        d_front = conditions.get("d_front_m")
        if conditions.get("target") in {"can", "plate"} and d_front is not None:
            ex6_root = prefix.parent.parent
            for meta_path in ex6_root.glob("ex6test*/ex6test*_meta.json"):
                try:
                    import json

                    meta = json.loads(meta_path.read_text(encoding="utf-8"))
                    other = meta.get("conditions", {})
                    if other.get("target") != "stand_only":
                        continue
                    if abs(float(other.get("d_front_m")) - float(d_front)) > 0.005:
                        continue
                    csv_path = meta_path.with_name(meta_path.name.replace("_meta.json", ".csv"))
                    stand = pd.read_csv(csv_path)
                    excluded.extend(stand_angles(stand, float(d_front), meta.get("run")).tolist())
                except (OSError, ValueError, TypeError, KeyError):
                    continue
        if d_front is not None and conditions.get("target") != "none":
            metrics.update(
                target_arc_metrics(
                    frame, conditions, run=run, excluded_angles_deg=excluded
                )
            )
        else:
            metrics["phi_deg"] = angular_size_deg(conditions)

        if {"enc_deg", "distance_cm"}.issubset(frame):
            valid = frame["enc_deg"].notna() & frame["distance_cm"].notna()
            if valid.any():
                fig, ax = plt.subplots(figsize=(9, 4.5))
                ax.scatter(frame.loc[valid, "enc_deg"], frame.loc[valid, "distance_cm"] / 100, s=10)
                if d_front is not None:
                    ax.axhline(float(d_front), color="tab:red", linestyle="--", label="d_front")
                start, end = metrics.get("target_start_deg"), metrics.get("target_end_deg")
                if start is not None and end is not None:
                    ax.axvspan(start, end, color="tab:orange", alpha=0.2, label="detected interval")
                phi = metrics.get("phi_deg")
                centre = metrics.get("center_deg", 0.0)
                if phi is not None and np.isfinite(phi):
                    ax.axvspan(centre - phi / 2, centre + phi / 2, color="tab:green", alpha=0.12,
                               label="theoretical φ")
                ax.set(xlabel="Encoder angle (deg)", ylabel="Distance (m)",
                       title="Ex6 angle–range quick-look")
                ax.grid(alpha=0.25)
                ax.legend(fontsize=8)
                fig.tight_layout()
                _save(fig, prefix, "angle_range", images)

    if experiment != "ex6" and "N_count" in frame and distance.notna().any():
        valid = echo & distance.notna() & frame["enc_deg"].notna()
        if valid.any():
            fig, ax = plt.subplots(figsize=(8, 4))
            ax.scatter(frame.loc[valid, "enc_deg"], distance[valid], s=12)
            ax.set(xlabel="Encoder angle (deg)", ylabel="Distance (m)", title="Angle–range quick-look")
            ax.grid(alpha=0.25)
            fig.tight_layout()
            _save(fig, prefix, "angle_range", images)
            if experiment == "ex5":
                pitch = np.radians(-float(conditions["pin_deg"]))
                psi = np.radians(frame.loc[valid, "enc_deg"])
                radial = distance[valid] * np.cos(pitch)
                fig, ax = plt.subplots(figsize=(6, 6))
                ax.scatter(radial * np.cos(psi), radial * np.sin(psi), s=12)
                ax.set(xlabel="x (m)", ylabel="y (m)", title="Top-view quick-look", aspect="equal")
                ax.grid(alpha=0.25)
                fig.tight_layout()
                _save(fig, prefix, "xy", images)
    return metrics, images, warnings

