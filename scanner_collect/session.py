"""Interactive acquisition state machine."""

from __future__ import annotations

from datetime import datetime
import math
import re
import time
from pathlib import Path
from typing import Any

import numpy as np

from .bag import BagRecorder
from .models import CaptureResult, TestSpec
from .protocol import LiveProtocol
from .ros_bridge import NullRosBridge, RosBridge
from .serial_transport import SerialTransport
from .storage import reserve_test, save_capture


class CollectorSession:
    def __init__(
        self,
        transport: SerialTransport,
        *,
        log_root: str | Path = "logs",
        ros_enabled: bool = True,
        use_bag: bool = False,
    ):
        self.transport = transport
        self.log_root = Path(log_root)
        self.bridge = RosBridge.create(transport.write, enabled=ros_enabled)
        self.use_bag = use_bag
        if use_bag and not self.bridge.active:
            raise RuntimeError("--bag은 활성 ROS 2 환경에서만 사용할 수 있습니다.")
        self.zeroed = False

    def close(self):
        self.bridge.close()

    def read_boot(self, seconds: float = 2.3) -> None:
        print(f"보드 리셋 대기 ({seconds:.1f} s)...")
        imu_lines: list[str] = []

        def receive(line: str):
            self.bridge.publish_line(line)
            if line.startswith("#IMU"):
                imu_lines.append(line)
                print(line)

        self.transport.drain(seconds, receive)
        selected = next((line for line in imu_lines if "selected=" in line), "")
        if selected and re.search(r"selected=0x0+(?:\D|$)", selected, re.I):
            print("\n*** 경고: IMU selected=0x0 — IMU가 인식되지 않았습니다. ***\n")
        elif not imu_lines:
            print("참고: 부팅 #IMU 진단 줄을 받지 못했습니다. 측정 행의 IMU 값도 확인합니다.")

    def _wait_for(self, prefix: str, timeout: float) -> tuple[bool, list[str]]:
        deadline = time.monotonic() + timeout
        lines = []
        while time.monotonic() < deadline:
            line = self.transport.read_line()
            if line is None:
                continue
            lines.append(line)
            self.bridge.publish_line(line)
            if line.startswith(prefix):
                return True, lines
            if line.startswith(("#ERR", "#FAULT")):
                print(f"\n*** {line} ***")
                return False, lines
        return False, lines

    def ensure_zero(self) -> None:
        if self.zeroed:
            return
        input("헤드를 정면(0°)에 두고 Enter를 누르세요. ZERO를 전송합니다.")
        self.transport.write("ZERO")
        ok, _ = self._wait_for("#ZERO,OK", 5.0)
        if not ok:
            raise RuntimeError("ZERO 확인에 실패했습니다. 헤드를 고정하고 다시 실행하세요.")
        self.zeroed = True
        print("ZERO 완료")

    def check_front(self) -> float:
        """Use the required short ENCODER run without saving it as a test."""

        self.transport.write("ENCODER 0.5")
        protocol = LiveProtocol()
        counts: list[float] = []
        deadline = time.monotonic() + 1.2
        while time.monotonic() < deadline:
            line = self.transport.read_line()
            if line is None:
                continue
            self.bridge.publish_line(line)
            message = protocol.feed(line)
            if message.kind == "row" and math.isfinite(message.value.get("N", math.nan)):
                counts.append(message.value["N"])
        if not counts:
            print("경고: 정면 확인용 엔코더 값을 받지 못했습니다.")
            return math.nan
        angle = float(np.mean(counts) * 360.0 / 2800.0)
        print(f"현재 평균 엔코더각: {angle:+.2f}°")
        if abs(angle) > 2:
            print("*** 경고: |엔코더각| > 2°. 헤드를 정면으로 옮긴 뒤 다시 측정하세요. ***")
        return angle

    @staticmethod
    def _progress(started: float, rows: int, latest: dict[str, float]) -> None:
        elapsed = time.monotonic() - started
        count = latest.get("N", math.nan)
        angle = count * 360.0 / 2800.0 if math.isfinite(count) else math.nan
        distance = latest.get("distance", math.nan)
        gz = latest.get("gz", math.nan)
        text = (
            f"\r경과 {elapsed:6.1f}s | 행 {rows:4d} | enc {angle:+7.2f}° | "
            f"거리 {distance:7.2f} cm | gz {gz:+7.3f} °/s"
        )
        print(text, end="", flush=True)

    def capture(self, spec: TestSpec) -> tuple[CaptureResult, dict[str, Any]]:
        test_id, test_dir = reserve_test(self.log_root, spec.experiment)
        result = CaptureResult(test_id, spec.experiment, test_dir, spec.command, dict(spec.conditions))
        protocol = LiveProtocol()
        self.bridge.set_context(pin_deg=spec.conditions.get("pin_deg"))
        recorder = BagRecorder(test_dir) if self.use_bag else None
        input(f"{test_id}: 준비가 끝났으면 Enter → `{spec.command}`")
        if recorder:
            recorder.start()
            time.sleep(0.5)
        started = time.monotonic()
        last_row_at: float | None = None
        last_line_at = started
        cfg_at: float | None = None
        raw_active = False
        info_sent = False
        latest: dict[str, float] = {}
        mode = spec.mode.upper()

        try:
            self.transport.write(spec.command)
            while True:
                now = time.monotonic()
                line = self.transport.read_line()
                if line is not None:
                    last_line_at = now
                    result.all_lines.append(line)
                    self.bridge.publish_line(line)
                    message = protocol.feed(line)
                    if message.kind == "cfg":
                        raw_active = True
                        cfg_at = now
                        result.cfg = message.value
                        mode = str(result.cfg.get("mode", mode)).upper()
                        self.bridge.set_context(result.cfg, spec.conditions.get("pin_deg"))
                    if raw_active:
                        result.raw_lines.append(line)
                    elif line.startswith(("#ERR", "#FAULT")):
                        result.raw_lines.append(line)

                    if message.kind == "header":
                        result.header = message.value["columns"]
                    elif message.kind == "row":
                        result.rows.append(message.value)
                        latest = message.value
                        last_row_at = now
                        self.bridge.publish_row(message.value, protocol.columns)
                    elif message.kind == "run":
                        result.run = message.value
                        completion = str(message.value.get("completion", ""))
                        if completion in {"fault", "stopped"}:
                            result.status = completion
                        break
                    elif message.kind == "event":
                        if line.startswith(("#ERR", "#FAULT")):
                            print(f"\n\n*** {line} ***\n")
                            if line.startswith("#FAULT"):
                                result.errors.append(line)
                                result.status = "fault"
                                self.zeroed = False
                            else:
                                result.warnings.append(line)
                    self._progress(started, len(result.rows), latest)

                if mode in {"MOVE", "STATIC"}:
                    if last_row_at is not None and now - last_row_at >= 1.0 and not info_sent:
                        self.transport.write("INFO")
                        info_sent = True
                    if info_sent and now - last_line_at > 3.0:
                        result.errors.append("#RUN 수신 시간 초과")
                        result.status = "fault"
                        break
                    if result.status == "fault" and cfg_at is None and now - last_line_at > 1.0:
                        break
                else:
                    duration_ms = result.cfg.get("DURATION_MS") if result.cfg else None
                    if duration_ms is not None and cfg_at is not None:
                        if now - cfg_at >= float(duration_ms) / 1000.0 + 0.4 and now - last_line_at > 0.2:
                            break
                    elif result.status == "fault" and now - last_line_at > 1.0:
                        break
                    elif spec.experiment == "free" and result.all_lines and now - last_line_at > 1.0:
                        break
                    elif spec.experiment == "free" and not result.all_lines and now - started > 3.0:
                        result.warnings.append("명령 응답이 없어 3초 후 종료했습니다.")
                        break
                if now - started > 180:
                    result.errors.append("호스트 측정 시간 제한(180 s) 초과")
                    result.status = "fault"
                    self.transport.write("STOP")
                    break
        except KeyboardInterrupt:
            print("\nCtrl+C: STOP 전송 후 현재 데이터 저장 중...")
            result.interrupted = True
            result.status = "stopped"
            self.transport.write("STOP")
            stopped_lines = self.transport.drain(1.2, self.bridge.publish_line)
            for line in stopped_lines:
                result.all_lines.append(line)
                message = protocol.feed(line)
                if raw_active:
                    result.raw_lines.append(line)
                if message.kind == "header":
                    result.header = message.value["columns"]
                elif message.kind == "row":
                    result.rows.append(message.value)
                elif message.kind == "run":
                    result.run = message.value
                    raw_active = False
            if mode in {"MOVE", "STATIC"} and result.cfg and result.run is None:
                self.transport.write("INFO")
                for line in self.transport.drain(2.0, self.bridge.publish_line):
                    result.all_lines.append(line)
                    message = protocol.feed(line)
                    if raw_active:
                        result.raw_lines.append(line)
                    if message.kind == "run":
                        result.run = message.value
                        raw_active = False
        finally:
            if recorder:
                recorder.stop()
            print()
        result.ended_at = datetime.now()
        result.warnings.extend(protocol.warnings)
        if result.run and not any(line.startswith("#FAULT") for line in result.raw_lines):
            completion = str(result.run.get("completion", ""))
            result.status = completion if completion in {"ok", "fault", "stopped"} else "fault"
        saved = save_capture(result, port=str(self.transport.port), log_root=self.log_root)
        print(f"저장: {test_dir}")
        print(f"상태 {result.status} | 행 {len(saved['frame'])} | quick-look {saved['metrics']}")
        return result, saved

