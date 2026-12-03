from datetime import datetime
from pathlib import Path

import pandas as pd

from scanner_collect.exporter import export_colab
from scanner_collect.models import CaptureResult
from scanner_collect.protocol import LiveProtocol
from scanner_collect.presets import prompt_spec
from scanner_collect.models import TestSpec as CaptureSpec
from scanner_collect.session import CollectorSession
from scanner_collect.storage import reserve_test, save_capture
from scanner_analysis import pin_to_pitch_deg
from scanner_analysis.parsing import parse_log


FIXTURE = Path(__file__).parent / "fixtures" / "sample_static.txt"


def test_live_protocol_and_shared_file_parser():
    protocol = LiveProtocol()
    messages = [protocol.feed(line) for line in FIXTURE.read_text(encoding="utf-8").splitlines()]
    assert sum(message.kind == "row" for message in messages) == 4
    assert next(message for message in messages if message.kind == "cfg").value["mode"] == "STATIC"
    assert next(message for message in messages if message.kind == "run").value["completion"] == "ok"
    cfg, frame, run = parse_log(FIXTURE)
    assert len(frame) == 4
    assert pd.isna(frame.loc[2, "distance"])
    assert "#ERR,transient_test_marker" in cfg["_warnings"]
    assert run["rows"] == 4


def test_storage_numbering_quicklook_and_colab_export(tmp_path: Path):
    log_root = tmp_path / "logs"
    test_id, test_dir = reserve_test(log_root, "ex3")
    second_id, _ = reserve_test(log_root, "ex3")
    assert (test_id, second_id) == ("ex3test1", "ex3test2")
    # The second reservation intentionally remains empty and is ignored by export.
    protocol = LiveProtocol()
    lines = [
        line for line in FIXTURE.read_text(encoding="utf-8").splitlines()
        if not line.startswith("#ERR")
    ]
    result = CaptureResult(
        test_id=test_id,
        experiment="ex3",
        test_dir=test_dir,
        command="STATIC",
        conditions={"reference_m": 0.5, "pin_deg": 0, "target": "plate", "temperature_c": 23},
        raw_lines=lines,
        all_lines=lines,
        started_at=datetime(2026, 12, 1, 10, 0, 0),
    )
    for line in lines:
        message = protocol.feed(line)
        if message.kind == "cfg":
            result.cfg = message.value
        elif message.kind == "header":
            result.header = message.value["columns"]
        elif message.kind == "row":
            result.rows.append(message.value)
        elif message.kind == "run":
            result.run = message.value
    saved = save_capture(result, port="TEST", log_root=log_root)
    assert (test_dir / "ex3test1_raw.txt").exists()
    csv_frame = pd.read_csv(test_dir / "ex3test1.csv")
    assert {"time_ms", "gz_dps", "N_count", "distance_cm", "t_s", "enc_deg"}.issubset(csv_frame)
    assert saved["metrics"]["mae_mm"] < 0.1
    raw, run_info, count = export_colab("ex3", log_root=log_root, output_root=tmp_path / "colab")
    assert count == 1
    assert raw.read_text(encoding="utf-8").startswith("#CFG,")
    assert "'reference_m': 0.5" in run_info.read_text(encoding="utf-8")


def test_pin_sign_convention():
    assert pin_to_pitch_deg(60) == -60
    assert pin_to_pitch_deg(0) == 0
    assert pin_to_pitch_deg(-30) == 30


def test_static_session_sends_info_and_saves(monkeypatch, tmp_path: Path):
    lines = [
        line for line in FIXTURE.read_text(encoding="utf-8").splitlines()
        if not line.startswith(("#ERR", "#RUN"))
    ]
    run_line = next(
        line for line in FIXTURE.read_text(encoding="utf-8").splitlines()
        if line.startswith("#RUN")
    )

    class FakeTransport:
        port = "FAKE"

        def __init__(self):
            self.queue = []
            self.commands = []

        def write(self, command):
            self.commands.append(command)
            if command == "STATIC":
                self.queue.extend(lines)
            elif command == "INFO":
                self.queue.append(run_line)

        def read_line(self):
            return self.queue.pop(0) if self.queue else None

        def drain(self, seconds, callback=None):
            result, self.queue = self.queue, []
            if callback:
                for line in result:
                    callback(line)
            return result

    monkeypatch.setattr("builtins.input", lambda prompt="": "")
    transport = FakeTransport()
    session = CollectorSession(transport, log_root=tmp_path / "logs", ros_enabled=False)
    spec = CaptureSpec("ex3", "STATIC", "STATIC", {"reference_m": 0.5, "pin_deg": 0})
    result, saved = session.capture(spec)
    assert result.status == "ok"
    assert transport.commands == ["STATIC", "INFO"]
    assert len(saved["frame"]) == 4
    assert result.raw_lines[-1].startswith("#RUN")


def test_damaged_numeric_token_is_dropped_but_run_remains_ok(tmp_path: Path):
    log_root = tmp_path / "logs"
    test_id, test_dir = reserve_test(log_root, "ex3")
    lines = [line for line in FIXTURE.read_text(encoding="utf-8").splitlines() if not line.startswith("#ERR")]
    lines[2] = lines[2].replace("0(ms)", "0�(ms)")
    result = CaptureResult(
        test_id, "ex3", test_dir, "STATIC", {"reference_m": 0.5, "pin_deg": 0}, raw_lines=lines
    )
    saved = save_capture(result, port="TEST", log_root=log_root)
    assert result.status == "ok"
    assert len(saved["frame"]) == 3
    assert saved["metrics"]["corrupt_line_count"] == 1
    assert any("non-numeric" in warning for warning in result.warnings)


def test_fault_event_overrides_ok_run(tmp_path: Path):
    log_root = tmp_path / "logs"
    test_id, test_dir = reserve_test(log_root, "ex3")
    lines = FIXTURE.read_text(encoding="utf-8").splitlines()
    lines.insert(-1, "#FAULT,test_fault")
    result = CaptureResult(
        test_id, "ex3", test_dir, "STATIC", {"reference_m": 0.5, "pin_deg": 0},
        raw_lines=lines,
    )
    save_capture(result, port="TEST", log_root=log_root)
    assert result.status == "fault"


def test_front_back_prompts_for_offset(monkeypatch):
    answers = iter(["front_back", "0.6", "0.1", "0.2", "AB", "0"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(answers))
    spec = prompt_spec("ex5")
    assert spec.conditions["offset_m"] == 0.2
    assert spec.conditions["group_id"] == "front_back_D0.6_s0.1_offset0.2"


def test_ex6_can_preset(monkeypatch):
    answers = iter(["can", "0.25", "", "", "2", "3", "", "memo"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(answers))
    spec = prompt_spec("ex6")
    assert spec.command == "MOVE 0"
    assert spec.conditions["can_diameter_m"] == 0.066
    assert spec.conditions["stack_count"] == 2
    assert spec.conditions["placement"] == 3


def test_ex6_colab_run_info_contains_only_reference(tmp_path: Path):
    log_root = tmp_path / "logs"
    test_id, test_dir = reserve_test(log_root, "ex6")
    lines = [line for line in FIXTURE.read_text(encoding="utf-8").splitlines()
             if not line.startswith("#ERR")]
    result = CaptureResult(
        test_id, "ex6", test_dir, "MOVE 0",
        {"target": "can", "d_front_m": 0.25, "can_diameter_m": 0.066,
         "placement": 1, "pin_deg": 0},
        raw_lines=lines,
    )
    save_capture(result, port="TEST", log_root=log_root)
    _, info_path, count = export_colab("ex6", log_root=log_root, output_root=tmp_path / "colab")
    info = info_path.read_text(encoding="utf-8")
    assert count == 1
    assert "'reference_m': 0.25" in info
    assert "target" not in info and "placement" not in info

