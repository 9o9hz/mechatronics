"""Ex6 beam-width/target-shape analysis and ex4/ex5 reinterpretation.

Run with ``python -m scanner_analysis.stage_ex6`` after collecting ex6 runs.
The statistical unit is always one firmware run, never an individual ping.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

from .ex6 import matching_components, stand_angles, target_arc_metrics
from .parsing import parse_log


CSV_NAMES = {
    "time": "time_ms", "gx": "gx_dps", "gy": "gy_dps", "gz": "gz_dps",
    "ax": "ax_g", "ay": "ay_g", "az": "az_g", "N": "N_count",
    "echo_us": "echo_us", "echo_ok": "echo_ok", "distance": "distance_cm",
}


def _normalise(frame: pd.DataFrame, cfg: dict[str, Any]) -> pd.DataFrame:
    result = frame.rename(columns=CSV_NAMES).copy()
    if "time_ms" in result:
        result["t_s"] = pd.to_numeric(result["time_ms"], errors="coerce") / 1000
    if "N_count" in result:
        result["enc_deg"] = (
            pd.to_numeric(result["N_count"], errors="coerce")
            * 360 / float(cfg.get("COUNTS_PER_REV", 2800))
        )
    return result


def _load_runs(log_root: Path, experiment: str) -> list[dict[str, Any]]:
    runs: list[dict[str, Any]] = []
    for meta_path in sorted((log_root / experiment).glob(f"{experiment}test*/{experiment}test*_meta.json")):
        test_id = meta_path.parent.name
        raw_path = meta_path.with_name(f"{test_id}_raw.txt")
        if not raw_path.exists():
            continue
        try:
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
            cfg, frame, run = parse_log(raw_path)
        except (OSError, ValueError, json.JSONDecodeError):
            continue
        fault = any(line.startswith("#FAULT") for line in raw_path.read_text(
            encoding="utf-8-sig", errors="replace"
        ).splitlines())
        if fault or run is None or str(run.get("completion")) != "ok":
            continue
        runs.append({
            "test_id": test_id,
            "meta": meta,
            "conditions": meta.get("conditions", {}),
            "cfg": cfg,
            "run": run,
            "frame": _normalise(frame, cfg),
            "corrupt_line_count": int(cfg.get("_corrupt_line_count", 0)),
        })
    return runs


def _finite_mean_sd(values: pd.Series) -> tuple[float, float, int]:
    clean = pd.to_numeric(values, errors="coerce").dropna()
    return (
        float(clean.mean()) if len(clean) else np.nan,
        float(clean.std(ddof=1)) if len(clean) > 1 else np.nan,
        int(len(clean)),
    )


def _column(frame: pd.DataFrame, name: str) -> pd.Series:
    source = frame[name] if name in frame else pd.Series(index=frame.index, dtype=float)
    return pd.to_numeric(source, errors="coerce")


def _model(can: pd.DataFrame) -> dict[str, Any]:
    if not {"phi_deg", "W_deg"}.issubset(can):
        return {"n": 0, "verdict": "insufficient_data"}
    valid = can.dropna(subset=["phi_deg", "W_deg"])
    if len(valid) < 3 or valid["phi_deg"].nunique() < 2:
        return {"n": int(len(valid)), "verdict": "insufficient_data"}
    fit = stats.linregress(valid["phi_deg"], valid["W_deg"])
    critical = float(stats.t.ppf(0.975, len(valid) - 2))
    low, high = fit.slope - critical * fit.stderr, fit.slope + critical * fit.stderr
    contains_0, contains_1 = low <= 0 <= high, low <= 1 <= high
    if contains_0 and not contains_1:
        verdict = "M1"
    elif contains_1 and not contains_0:
        verdict = "M2"
    else:
        verdict = "intermediate"
    return {
        "n": int(len(valid)), "intercept_beta_deg": float(fit.intercept),
        "slope_b": float(fit.slope), "slope_ci95_low": float(low),
        "slope_ci95_high": float(high), "r_squared": float(fit.rvalue**2),
        "p_value": float(fit.pvalue), "verdict": verdict,
    }


def _analyse_ex5(log_root: Path, beta_deg: float, model: str) -> pd.DataFrame:
    rows: list[dict[str, Any]] = []
    for item in _load_runs(log_root, "ex5"):
        c = item["conditions"]
        d, spacing = c.get("reference_m"), c.get("spacing_m")
        if d is None or spacing is None or float(d) <= 0:
            continue
        expected = np.degrees(np.arctan(float(spacing) / (2 * float(d))))
        parts = matching_components(item["frame"], float(d), run=item["run"])
        intervals = []
        for part in parts:
            start, end = float(part["_angle"].iloc[0]), float(part["_angle"].iloc[-1])
            intervals.append((start, end, (start + end) / 2, end - start))
        intervals = sorted(intervals, key=lambda values: values[3], reverse=True)[:2]
        for target_index, expected_angle in enumerate((-expected, expected), 1):
            if not intervals:
                measured = width = np.nan
            else:
                start, end, measured, width = min(
                    intervals, key=lambda values: abs(values[2] - expected_angle)
                )
            rows.append({
                "test_id": item["test_id"], "target_index": target_index,
                "layout": c.get("layout"), "configuration": c.get("configuration"),
                "D_m": float(d), "s_m": float(spacing),
                "expected_deg": float(expected_angle), "measured_center_deg": measured,
                "direction_error_before_deg": measured - expected_angle if np.isfinite(measured) else np.nan,
                "direction_error_after_deg": measured - expected_angle if np.isfinite(measured) else np.nan,
                "absolute_error_reduction_deg": 0.0 if np.isfinite(measured) else np.nan,
                "observed_width_deg": width,
                "M2_trimmed_width_deg": max(0.0, width - beta_deg) if np.isfinite(width) else np.nan,
                "beta_used_deg": beta_deg, "selected_model": model,
            })
    return pd.DataFrame(rows)


def _analyse_ex4(log_root: Path, beta_deg: float) -> pd.DataFrame:
    rows = []
    for item in _load_runs(log_root, "ex4"):
        c, quick = item["conditions"], item["meta"].get("quicklook", {})
        if c.get("bearing_deg") is None:
            continue
        rows.append({
            "test_id": item["test_id"], "reference_m": c.get("reference_m"),
            "bearing_deg": float(c["bearing_deg"]),
            "detection_rate_pct": quick.get("detection_rate_pct"),
        })
    data = pd.DataFrame(rows)
    if data.empty:
        return data
    summaries = []
    for distance, group in data.groupby("reference_m", dropna=False):
        detected = group[pd.to_numeric(group["detection_rate_pct"], errors="coerce") > 0]
        boundary = float(detected["bearing_deg"].abs().max()) if len(detected) else np.nan
        summaries.append({
            "reference_m": distance, "runs_n": len(group),
            "observed_detection_boundary_deg": boundary,
            "beta_half_deg": beta_deg / 2,
            "boundary_minus_beta_half_deg": boundary - beta_deg / 2 if np.isfinite(boundary) else np.nan,
        })
    return pd.DataFrame(summaries)


def analyze_ex6(
    log_root: str | Path = "logs",
    output_root: str | Path = "results/ex6",
    report_path: str | Path = "results/ex6_REPORT.md",
    temporary_beta_deg: float = 40.0,
) -> dict[str, Any]:
    log_root, output_root, report_path = Path(log_root), Path(output_root), Path(report_path)
    output_root.mkdir(parents=True, exist_ok=True)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    runs = _load_runs(log_root, "ex6")

    stands: list[tuple[float, np.ndarray]] = []
    for item in runs:
        c = item["conditions"]
        if c.get("target") == "stand_only" and c.get("d_front_m") is not None:
            d = float(c["d_front_m"])
            stands.append((d, stand_angles(item["frame"], d, item["run"])))

    run_rows = []
    for item in runs:
        c, frame = item["conditions"], item["frame"]
        excluded: list[float] = []
        if c.get("target") in {"can", "plate"} and c.get("d_front_m") is not None:
            d = float(c["d_front_m"])
            for stand_d, angles in stands:
                if abs(stand_d - d) <= 0.005:
                    excluded.extend(angles.tolist())
        metrics = target_arc_metrics(frame, c, run=item["run"], excluded_angles_deg=excluded)
        echo = frame.get("echo_ok", pd.Series(dtype=float))
        row = {
            "test_id": item["test_id"], "target": c.get("target"),
            "d_front_m": c.get("d_front_m"), "rotation_deg": c.get("rotation_deg", 0.0),
            "placement": c.get("placement"), "stack_count": c.get("stack_count"),
            "corrupt_line_count": item["corrupt_line_count"],
            "echo_rate_pct": float(100 * echo.eq(1).mean()) if len(echo) else np.nan,
            **metrics,
        }
        run_rows.append(row)
    run_table = pd.DataFrame(run_rows)
    run_table.to_csv(output_root / "runs.csv", index=False, encoding="utf-8-sig")

    summary_rows = []
    if not run_table.empty:
        group_keys = ["target", "d_front_m", "rotation_deg"]
        for keys, group in run_table.groupby(group_keys, dropna=False):
            row = dict(zip(group_keys, keys))
            row["runs_n"] = len(group)
            for column in ("W_deg", "center_deg", "median_range_error_mm", "curvature_mm_per_deg2",
                           "range_span_mm", "outside_5deg_no_echo_pct"):
                mean, sd, n = _finite_mean_sd(group.get(column, pd.Series(dtype=float)))
                row[f"{column}_mean"] = mean
                row[f"{column}_sd"] = sd
                row[f"{column}_n"] = n
            summary_rows.append(row)
    summary = pd.DataFrame(summary_rows)
    summary.to_csv(output_root / "condition_summary.csv", index=False, encoding="utf-8-sig")

    can = run_table[run_table.get("target", pd.Series(index=run_table.index, dtype=str)).eq("can")].copy()
    model = _model(can)
    pd.DataFrame([model]).to_csv(output_root / "beam_model.csv", index=False, encoding="utf-8-sig")
    beta = float(model.get("intercept_beta_deg", temporary_beta_deg))
    selected = str(model.get("verdict", "temporary"))
    if selected == "M1" and not can.empty:
        beta = float(can["W_deg"].mean())
    elif selected == "M2" and not can.empty:
        beta = float((can["W_deg"] - can["phi_deg"]).mean())
    elif selected in {"insufficient_data", "intermediate"}:
        selected = "temporary" if model.get("n", 0) < 3 else "intermediate"
    run_table["selected_beta_deg"] = beta
    run_table.to_csv(output_root / "runs.csv", index=False, encoding="utf-8-sig")

    placement_rows = []
    if not can.empty:
        for distance, group in can.groupby("d_front_m"):
            w_mean, w_sd, n = _finite_mean_sd(_column(group, "W_deg"))
            r_mean, r_sd, _ = _finite_mean_sd(_column(group, "median_range_error_mm"))
            within_mean, _, _ = _finite_mean_sd(_column(group, "within_range_sd_mm"))
            placement_rows.append({
                "d_front_m": distance, "runs_n": n, "W_mean_deg": w_mean,
                "W_between_placement_sd_deg": w_sd, "range_error_mean_mm": r_mean,
                "range_between_placement_sd_mm": r_sd,
                "within_run_range_sd_mean_mm": within_mean,
            })
    placement = pd.DataFrame(placement_rows)
    placement.to_csv(output_root / "placement_variability.csv", index=False, encoding="utf-8-sig")

    shape_rows = []
    plate0 = run_table[(run_table.get("target") == "plate") & (run_table.get("rotation_deg") == 0)] \
        if not run_table.empty and {"target", "rotation_deg"}.issubset(run_table) else pd.DataFrame()
    for distance in sorted(set(can.get("d_front_m", [])) & set(plate0.get("d_front_m", []))):
        row = {"d_front_m": distance}
        for label, group in (("can", can[can["d_front_m"] == distance]),
                             ("plate0", plate0[plate0["d_front_m"] == distance])):
            row[f"{label}_n"] = len(group)
            for column in ("W_deg", "curvature_mm_per_deg2", "range_span_mm",
                           "left_edge_slope_mm_per_deg", "right_edge_slope_mm_per_deg"):
                row[f"{label}_{column}_mean"] = _column(group, column).mean()
                row[f"{label}_{column}_sd"] = _column(group, column).std(ddof=1)
        for column in ("W_deg", "curvature_mm_per_deg2", "range_span_mm",
                       "left_edge_slope_mm_per_deg", "right_edge_slope_mm_per_deg"):
            difference = row[f"plate0_{column}_mean"] - row[f"can_{column}_mean"]
            variability = row[f"can_{column}_sd"]
            row[f"delta_{column}"] = difference
            row[f"abs_delta_over_can_placement_sd_{column}"] = (
                abs(difference) / variability
                if np.isfinite(variability) and variability > 0 else np.nan
            )
        shape_rows.append(row)
    shape = pd.DataFrame(shape_rows)
    shape.to_csv(output_root / "shape_comparison.csv", index=False, encoding="utf-8-sig")

    rotation = pd.DataFrame()
    if not run_table.empty and {"target", "d_front_m", "rotation_deg"}.issubset(run_table):
        plate25 = run_table[(run_table["target"] == "plate") & np.isclose(
            pd.to_numeric(run_table["d_front_m"], errors="coerce"), 0.25
        )]
        rot_rows = []
        for angle, group in plate25.groupby("rotation_deg"):
            center_mean = _column(group, "center_deg").mean()
            rot_rows.append({
                "rotation_deg": angle, "runs_n": len(group),
                "normal_direction_deg": angle,
                "center_deg_mean": center_mean,
                "center_minus_normal_deg": center_mean - float(angle),
                "W_deg_mean": _column(group, "W_deg").mean(),
                "echo_rate_pct_mean": _column(group, "echo_rate_pct").mean(),
                "outside_no_echo_pct_mean": _column(group, "outside_5deg_no_echo_pct").mean(),
            })
        rotation = pd.DataFrame(rot_rows)
    rotation.to_csv(output_root / "plate_rotation.csv", index=False, encoding="utf-8-sig")

    ex5 = _analyse_ex5(log_root, beta, selected)
    ex5.to_csv(output_root / "ex5_beta_reinterpretation.csv", index=False, encoding="utf-8-sig")
    ex4 = _analyse_ex4(log_root, beta)
    ex4.to_csv(output_root / "ex4_beta_consistency.csv", index=False, encoding="utf-8-sig")

    if {"phi_deg", "W_deg"}.issubset(can) and len(can.dropna(subset=["phi_deg", "W_deg"])):
        fig, ax = plt.subplots(figsize=(7, 4.5))
        ax.scatter(can["phi_deg"], can["W_deg"], label="individual run")
        means = can.groupby("phi_deg")["W_deg"].agg(["mean", "std", "count"]).reset_index()
        ax.errorbar(means["phi_deg"], means["mean"], yerr=means["std"], fmt="o",
                    capsize=4, color="black", label="condition mean ± SD")
        if "slope_b" in model:
            x = np.linspace(can["phi_deg"].min(), can["phi_deg"].max(), 100)
            ax.plot(x, model["intercept_beta_deg"] + model["slope_b"] * x, label="fit")
        ax.set(xlabel="Target angular size φ (deg)", ylabel="Observed width W (deg)",
               title="Can runs: W = β + bφ")
        ax.grid(alpha=0.25)
        ax.legend()
        fig.tight_layout()
        fig.savefig(output_root / "beam_model.png", dpi=180)
        plt.close(fig)

    model_line = (
        f"b={model['slope_b']:.4g}, 95% CI [{model['slope_ci95_low']:.4g}, "
        f"{model['slope_ci95_high']:.4g}], n={model['n']}, 판정={model['verdict']}"
        if "slope_b" in model else f"모델 적합 자료 부족(n={model.get('n', 0)})"
    )
    h2 = "불확실(자료 부족)"
    if selected in {"M1", "M2"} and not can.empty:
        beta_by_run = _column(can, "W_deg")
        if selected == "M2":
            beta_by_run = beta_by_run - _column(can, "phi_deg")
        beta_distance = pd.DataFrame({"d": can["d_front_m"], "beta": beta_by_run}).groupby("d")["beta"].mean()
        spread = float(beta_distance.max() - beta_distance.min()) if len(beta_distance) else np.nan
        verdict = "지지" if np.isfinite(spread) and spread <= 4.8 else "불확실"
        h2 = f"{verdict}(거리별 β 평균 범위 {spread:.3g}°, n={beta_by_run.notna().sum()})"
    shape_sentence = "형태 판정 자료가 아직 없습니다."
    h3_shape = "불확실(자료 부족)"
    if not shape.empty:
        ratio_columns = [name for name in shape if name.startswith("abs_delta_over_can_placement_sd_")]
        ratios = shape[ratio_columns].to_numpy(float) if ratio_columns else np.empty((0, 0))
        distinguishable = bool(np.isfinite(ratios).any() and np.nanmax(ratios) > 1)
        if distinguishable:
            h3_shape = f"지지(동일 거리 {len(shape)}조건에서 형태 차이가 캔 재배치 SD를 넘는 지표 존재)"
            shape_sentence = "평판과 원기둥은 호의 폭·거리 추세가 달라, 초음파 스캔으로 표적 형태를 추정할 수 있다."
        else:
            h3_shape = f"불확실 또는 기각(동일 거리 비교 {len(shape)}조건에서 재배치 SD를 넘는 차이 미확인)"
            shape_sentence = "초음파는 수직 반사점까지의 거리만 돌려주므로 평판과 원기둥 모두 거리가 일정한 호로 보인다. 형태를 구분하려면 표적 방향이나 센서 위치를 바꾼 추가 스캔이 필요하다."
    rotation_note = "회전 비교 자료 부족"
    if len(rotation) >= 2:
        normal = rotation.iloc[(rotation["rotation_deg"].abs()).argmin()]
        rotated = rotation.iloc[(rotation["rotation_deg"] - 20).abs().argmin()]
        rotation_note = (
            f"0° 대비 약 20°: 중심 {rotated['center_deg_mean']-normal['center_deg_mean']:+.3g}°, "
            f"W {rotated['W_deg_mean']-normal['W_deg_mean']:+.3g}°, "
            f"echo {rotated['echo_rate_pct_mean']-normal['echo_rate_pct_mean']:+.3g}%p"
        )
    lines = [
        "# Ex6 빔폭·표적 형태 분석", "",
        f"- 유효 ex6 run: {len(run_table)}", f"- 빔 모델: {model_line}",
        f"- 분석에 사용한 β: {beta:.4g}° ({selected})", "",
        "## 가설 판정", "", f"- H2(넓고 일정한 빔폭): {h2}",
        f"- H3(표적 형태 구분): {h3_shape}", f"- 평판 회전 비교: {rotation_note}",
        f"- 형태 결론: {shape_sentence}",
        "- 모델 해석에는 헤드 스틱-슬립에 따른 각도 약 ±2.4°가 섞일 수 있습니다.", "",
        "## 보정 적용", "",
        f"- ex5 재해석 행: {len(ex5)}; M1은 구간 중심을 방향으로 사용하고, M2는 양쪽 경계를 β/2={beta/2:.4g}°씩 자릅니다.",
        "- 대칭적으로 β/2를 자르면 호 중심은 변하지 않으므로, ex5 방향 오차의 전후 차이는 0°이고 폭 추정만 바뀝니다.",
        f"- ex4 거리별 검출 경계 비교: {len(ex4)}개 조건.", "",
        "## 산출물", "",
        "- `ex6/runs.csv`: run별 수치와 개별 점", "- `ex6/condition_summary.csv`: 반복 mean±SD의 원자료",
        "- `ex6/beam_model.csv`, `beam_model.png`: W=β+bφ 적합", "- `ex6/placement_variability.csv`: 배치 반복 변동",
        "- `ex6/shape_comparison.csv`, `plate_rotation.csv`: 형태·회전 비교",
        "- `ex6/ex5_beta_reinterpretation.csv`, `ex4_beta_consistency.csv`: 기존 실험 재해석", "",
        "모든 n은 firmware #RUN completion=ok이고 #FAULT가 없는 run 수입니다. 손상된 데이터 행은 제외했습니다.",
    ]
    report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return {"runs": run_table, "summary": summary, "model": model, "beta_deg": beta,
            "ex5": ex5, "ex4": ex4, "report": report_path}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="ex6 빔폭·표적 형태 분석")
    parser.add_argument("--logs-dir", default="logs")
    parser.add_argument("--output-dir", default="results/ex6")
    parser.add_argument("--report", default="results/ex6_REPORT.md")
    parser.add_argument("--temporary-beta", type=float, default=40.0,
                        help="ex6 자료가 없을 때 ex5 재해석에 쓸 임시 β (deg)")
    args = parser.parse_args(argv)
    result = analyze_ex6(args.logs_dir, args.output_dir, args.report, args.temporary_beta)
    print(f"ex6 run {len(result['runs'])}개 분석 → {result['report']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
