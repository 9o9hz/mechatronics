"""Export successful tests in the exact order expected by the professor notebook."""

from __future__ import annotations

import json
from pathlib import Path
import pprint
import re
from typing import Any

from scanner_analysis.parsing import parse_log


ALLOWED_RUN_INFO = ("condition", "reference_m", "bearing_deg", "spacing_m", "layout")
BASE_CFG_FIELDS = {
    "mode", "POS_MAX_RPM", "POS_ACCEL", "POS_DECEL", "SAMPLE_MS", "REST_MS",
    "STATIC_MS", "SETTLE_MS", "TAIL_MS", "SONAR_EVERY_N_FRAMES", "SOUND_SPEED_M_S",
    "ECHO_TIMEOUT_US", "START_DEG", "END_DEG", "ARRIVE_TOL_DEG", "COUNTS_PER_REV",
}
HEADERS = {
    "MOVE": "time(ms),gx(°/s),gy(°/s),gz(°/s),ax(g),ay(g),az(g),N(count),echo_us(µs),echo_ok(0/1),distance(cm)",
    "STATIC": "time(ms),gx(°/s),gy(°/s),gz(°/s),ax(g),ay(g),az(g),N(count),echo_us(µs),echo_ok(0/1),distance(cm)",
    "IMU": "time(ms),gx(°/s),gy(°/s),gz(°/s),ax(g),ay(g),az(g)",
    "ENCODER": "time(ms),N(count)",
    "HC": "time(ms),echo_us(µs),echo_ok(0/1),distance(cm)",
}


def _test_number(path: Path) -> int:
    match = re.search(r"test(\d+)$", path.name)
    return int(match.group(1)) if match else 10**9


def _load_test(test_dir: Path) -> tuple[Path, dict[str, Any]] | None:
    test_id = test_dir.name
    meta_path = test_dir / f"{test_id}_meta.json"
    raw_path = test_dir / f"{test_id}_raw.txt"
    if not meta_path.exists() or not raw_path.exists():
        return None
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    if meta.get("status") != "ok":
        return None
    lines = [line for line in raw_path.read_text(encoding="utf-8-sig").splitlines() if line.strip()]
    if len(lines) < 3 or not lines[0].startswith("#CFG,"):
        raise ValueError(f"{raw_path}: 첫 줄이 #CFG가 아닙니다.")
    if sum(line.startswith("#CFG,") for line in lines) != 1:
        raise ValueError(f"{raw_path}: 한 test에는 #CFG가 하나여야 합니다.")
    run_indices = [index for index, line in enumerate(lines) if line.startswith("#RUN,")]
    cfg, _, parsed_run = parse_log(raw_path)
    if cfg.get("_warnings"):
        print(f"제외: {raw_path} — 손상되거나 경고가 있는 행")
        return None
    mode = str(cfg.get("mode", ""))
    expected_fields = set(BASE_CFG_FIELDS)
    if mode == "MOVE" and "PIN_DEG" in cfg:
        expected_fields.add("PIN_DEG")
    if mode in {"IMU", "ENCODER", "HC"}:
        expected_fields.add("DURATION_MS")
    actual_fields = {key for key in cfg if not key.startswith("_")}
    if actual_fields != expected_fields:
        raise ValueError(f"{raw_path}: 교수님 노트북 #CFG 필드와 다릅니다.")
    if mode not in HEADERS or lines[1] != HEADERS[mode]:
        raise ValueError(f"{raw_path}: #CFG 바로 다음 열 제목이 mode={mode}와 다릅니다.")
    if mode in {"MOVE", "STATIC"}:
        if len(run_indices) != 1 or run_indices[0] != len(lines) - 1:
            raise ValueError(f"{raw_path}: #RUN은 한 번, 마지막 줄에 있어야 합니다.")
    if mode in {"MOVE", "STATIC"} and parsed_run is None:
        raise ValueError(f"{raw_path}: #RUN 파싱에 실패했습니다.")
    return raw_path, meta


def export_colab(
    selection: str,
    *,
    log_root: str | Path = "logs",
    output_root: str | Path = "colab",
) -> tuple[Path, Path, int]:
    log_root, output_root = Path(log_root), Path(output_root)
    experiments = [selection] if selection != "all" else [f"ex{i}" for i in range(1, 6)]
    tests: list[tuple[Path, dict[str, Any]]] = []
    for experiment in experiments:
        root = log_root / experiment
        for test_dir in sorted(root.glob(f"{experiment}test*"), key=_test_number):
            loaded = _load_test(test_dir)
            if loaded:
                tests.append(loaded)
    if not tests:
        raise ValueError(f"{selection}: status=ok인 test가 없습니다.")
    output_root.mkdir(parents=True, exist_ok=True)
    raw_output = output_root / f"{selection}_all.txt"
    info_output = output_root / f"{selection}_RUN_INFO.py"
    blocks = [path.read_text(encoding="utf-8-sig").strip() for path, _ in tests]
    raw_output.write_text("\n".join(blocks) + "\n", encoding="utf-8")
    run_info: dict[str, dict[str, Any]] = {}
    for index, (_, meta) in enumerate(tests, 1):
        conditions = meta.get("conditions", {})
        entry: dict[str, Any] = {"condition": meta["test_id"]}
        for key in ALLOWED_RUN_INFO[1:]:
            if key in conditions and conditions[key] not in (None, ""):
                entry[key] = conditions[key]
        run_info[f"M{index:02d}"] = entry
    info_output.write_text(
        "RUN_INFO = " + pprint.pformat(run_info, sort_dicts=False, width=100) + "\n",
        encoding="utf-8",
    )
    return raw_output, info_output, len(tests)

