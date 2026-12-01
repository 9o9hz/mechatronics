from __future__ import annotations

from pathlib import Path
import shutil
import signal
import subprocess


TOPICS = [
    "/scanner/raw",
    "/scanner/event",
    "/scanner/row",
    "/scanner/imu",
    "/scanner/joint",
    "/scanner/encoder_count",
    "/scanner/range",
    "/scanner/point",
    "/scanner/cmd",
]


class BagRecorder:
    def __init__(self, test_dir: Path):
        self.test_dir = test_dir
        self.process: subprocess.Popen | None = None

    def start(self) -> None:
        if shutil.which("ros2") is None:
            raise RuntimeError("--bag을 사용하려면 ros2 명령이 PATH에 있어야 합니다.")
        destination = self.test_dir / "bag"
        self.process = subprocess.Popen(
            ["ros2", "bag", "record", "-o", str(destination), *TOPICS],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.STDOUT,
        )

    def stop(self) -> None:
        if self.process is None or self.process.poll() is not None:
            return
        self.process.send_signal(signal.SIGINT)
        try:
            self.process.wait(timeout=8)
        except subprocess.TimeoutExpired:
            self.process.terminate()
            self.process.wait(timeout=3)

