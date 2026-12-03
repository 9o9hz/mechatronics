"""Non-overwriting test storage and experiment index."""

from __future__ import annotations

import csv
from datetime import datetime
import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from scanner_analysis.parsing import parse_log

from .models import CaptureResult


CSV_NAMES = {
    "time": "time_ms",
    "gx": "gx_dps",
    "gy": "gy_dps",
    "gz": "gz_dps",
    "ax": "ax_g",
    "ay": "ay_g",
    "az": "az_g",
    "N": "N_count",
    "echo_us": "echo_us",
    "echo_ok": "echo_ok",
    "distance": "distance_cm",
}

INDEX_COLUMNS = [
    "test_id", "experiment", "started_at", "mode", "pin_deg", "rpm", "status", "rows",
    "reference_m", "bearing_deg", "spacing_m", "offset_m", "layout", "group_id", "configuration",
    "mean_distance_m", "echo_rate_pct", "mean_error_mm", "mae_mm", "detection_rate_pct",
    "final_angle_error_deg", "actual_rpm", "rpm_error", "reach_time_s", "path", "conditions_json",
    "imu_missing_rows", "max_imu_gap_ms", "corrupt_line_count",
    "d_front_m", "target", "rotation_deg", "placement", "phi_deg", "W_deg",
    "beta_M1_deg", "beta_M2_deg", "center_deg", "curvature_mm_per_deg2", "range_span_mm",
]


def reserve_test(log_root: str | Path, experiment: str) -> tuple[str, Path]:
    root = Path(log_root) / experiment
    root.mkdir(parents=True, exist_ok=True)
    number = 1
    while True:
        test_id = f"{experiment}test{number}"
        destination = root / test_id
        try:
            destination.mkdir()
            return test_id, destination
        except FileExistsError:
            number += 1


def _json_safe(value: Any):
    if isinstance(value, dict):
        return {str(key): _json_safe(item) for key, item in value.items() if not str(key).startswith("_")}
    if isinstance(value, (list, tuple)):
        return [_json_safe(item) for item in value]
    if isinstance(value, (np.integer,)):
        return int(value)
    if isinstance(value, (np.floating, float)):
        return None if not np.isfinite(value) else float(value)
    return value


def _normalized_frame(frame: pd.DataFrame, cfg: dict[str, Any]) -> pd.DataFrame:
    renamed = frame.rename(columns=CSV_NAMES).copy()
    if "time_ms" in renamed:
        renamed["t_s"] = renamed["time_ms"] / 1000.0
    if "N_count" in renamed:
        renamed["enc_deg"] = renamed["N_count"] * 360.0 / float(cfg.get("COUNTS_PER_REV", 2800.0))
    return renamed


def _write_markdown(
    path: Path,
    result: CaptureResult,
    metrics: dict[str, Any],
    images: list[str],
) -> None:
    lines = [f"# {result.test_id}", "", f"- 상태: `{result.status}`", f"- 명령: `{result.command}`", ""]
    lines += ["## 입력 조건", "", "| 항목 | 값 |", "|---|---|"]
    lines += [f"| {key} | {value} |" for key, value in result.conditions.items()]
    lines += ["", "## 펌웨어 설정", "", "| 항목 | 값 |", "|---|---|"]
    lines += [f"| {key} | {value} |" for key, value in result.cfg.items() if not key.startswith("_")]
    lines += ["", "## Quick-look", "", "| 항목 | 값 |", "|---|---|"]
    lines += [f"| {key} | {value:.6g} |" if isinstance(value, (int, float)) else f"| {key} | {value} |" for key, value in metrics.items()]
    if result.warnings or result.errors:
        lines += ["", "## 경고", ""] + [f"- {text}" for text in result.warnings + result.errors]
    if images:
        lines += ["", "## 그림", ""] + [f"![{name}]({name})" for name in images]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _index_row(meta: dict[str, Any], test_dir: Path) -> dict[str, Any]:
    conditions = meta.get("conditions", {})
    metrics = dict(meta.get("quicklook", {}))
    cfg = meta.get("cfg", {})
    status = meta.get("status")
    rows = meta.get("rows")
    test_id = str(meta.get("test_id", test_dir.name))
    raw_path = test_dir / f"{test_id}_raw.txt"
    if raw_path.exists():
        try:
            parsed_cfg, parsed_frame, parsed_run = parse_log(raw_path)
            normalized = _normalized_frame(parsed_frame, parsed_cfg)
            from .quality import quality_metrics

            metrics.update(quality_metrics(normalized, parsed_cfg.get("_corrupt_line_count", 0)))
            rows = len(normalized)
            raw_lines = raw_path.read_text(encoding="utf-8-sig", errors="replace").splitlines()
            if any(line.startswith("#FAULT") for line in raw_lines):
                status = "fault"
            elif parsed_run is not None and parsed_run.get("completion") in {"ok", "fault", "stopped"}:
                status = parsed_run["completion"]
        except (OSError, ValueError):
            pass
    return {
        "test_id": test_id,
        "experiment": meta.get("experiment"),
        "started_at": meta.get("started_at"),
        "mode": cfg.get("mode", str(meta.get("command", "")).split(maxsplit=1)[0].upper()),
        "pin_deg": conditions.get("pin_deg"),
        "rpm": cfg.get("POS_MAX_RPM"),
        "status": status,
        "rows": rows,
        "path": str(test_dir),
        "conditions_json": json.dumps(conditions, ensure_ascii=False, sort_keys=True),
        **{key: conditions.get(key) for key in INDEX_COLUMNS if key in conditions},
        **{key: metrics.get(key) for key in INDEX_COLUMNS if key in metrics},
    }


def rebuild_index(log_root: str | Path) -> Path:
    """Rebuild the index from authoritative metadata, also upgrading old headers."""

    root = Path(log_root)
    index_path = root / "index.csv"
    rows: list[dict[str, Any]] = []
    for meta_path in root.glob("*/*/*_meta.json"):
        try:
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        rows.append(_index_row(meta, meta_path.parent))
    rows.sort(key=lambda item: (str(item.get("started_at", "")), str(item.get("test_id", ""))))
    index_path.parent.mkdir(parents=True, exist_ok=True)
    with index_path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(
            stream, fieldnames=INDEX_COLUMNS, extrasaction="ignore", lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(rows)
    return index_path


def save_capture(result: CaptureResult, *, port: str, log_root: str | Path = "logs") -> dict[str, Any]:
    from .quicklook import create_quicklook

    prefix = result.test_dir / result.test_id
    raw_path = prefix.with_name(prefix.name + "_raw.txt")
    raw_path.write_text("\n".join(result.raw_lines) + ("\n" if result.raw_lines else ""), encoding="utf-8")

    frame = pd.DataFrame.from_records(result.rows, columns=result.header)
    cfg, run = result.cfg, result.run
    if any(line.startswith("#CFG,") for line in result.raw_lines):
        try:
            cfg, parsed, parsed_run = parse_log(raw_path)
            parser_warnings = list(cfg.get("_warnings", []))
            result.warnings.extend(text for text in parser_warnings if text not in result.warnings)
            if not parsed.empty:
                frame = parsed
            if parsed_run is not None:
                run = parsed_run
        except (OSError, ValueError) as exc:
            result.warnings.append(f"저장본 재파싱 실패: {exc}")
            # A host-side reparse problem is a warning; firmware completion and
            # #FAULT are the status authority.
    normalized = _normalized_frame(frame, cfg)
    mode = str(cfg.get("mode", "")).upper()
    has_fault = any(line.startswith("#FAULT") for line in result.raw_lines)
    if has_fault:
        result.status = "fault"
    if mode in {"MOVE", "STATIC"}:
        if run is None:
            result.warnings.append("MOVE/STATIC 저장본에 #RUN이 없습니다.")
            if not result.interrupted:
                result.status = "fault"
        else:
            expected_rows = run.get("rows")
            if expected_rows is not None and int(expected_rows) != len(normalized):
                result.warnings.append(
                    f"#RUN rows={expected_rows}, 실제 저장 행={len(normalized)}가 다릅니다."
                )
            completion = str(run.get("completion", ""))
            if not has_fault:
                result.status = completion if completion in {"ok", "fault", "stopped"} else "fault"
        nonempty = [line for line in result.raw_lines if line.strip()]
        if nonempty and not nonempty[-1].startswith("#RUN,"):
            result.warnings.append("raw 마지막 줄이 #RUN이 아닙니다.")
    csv_path = prefix.with_suffix(".csv")
    normalized.to_csv(csv_path, index=False, encoding="utf-8-sig")

    metrics, images, quick_warnings = create_quicklook(
        result.experiment, normalized, cfg, run, result.conditions, prefix,
        corrupt_line_count=int(cfg.get("_corrupt_line_count", 0)),
    )
    result.warnings.extend(quick_warnings)
    meta = {
        "test_id": result.test_id,
        "experiment": result.experiment,
        "command": result.command,
        "conditions": result.conditions,
        "cfg": cfg,
        "run": run,
        "started_at": result.started_at.isoformat(),
        "ended_at": (result.ended_at or datetime.now()).isoformat(),
        "port": port,
        "warnings": result.warnings,
        "errors": result.errors,
        "status": result.status,
        "rows": len(normalized),
        "quicklook": metrics,
    }
    prefix.with_name(prefix.name + "_meta.json").write_text(
        json.dumps(_json_safe(meta), ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    _write_markdown(prefix.with_suffix(".md"), result, metrics, images)

    rebuild_index(log_root)
    return {"frame": normalized, "metrics": metrics, "images": images, "meta": meta}

