"""Small synchronous serial transport with safe port discovery."""

from __future__ import annotations

import threading
import time
from typing import Callable


def discover_ports() -> list[str]:
    try:
        from serial.tools import list_ports
    except ImportError as exc:  # pragma: no cover - depends on host installation
        raise RuntimeError("pyserial이 없습니다. python -m pip install -e . 를 실행하세요.") from exc
    devices = [port.device for port in list_ports.comports()]

    def rank(device: str) -> tuple[int, str]:
        upper = device.upper()
        if upper.startswith("COM"):
            return (0, upper)
        if "/DEV/TTYACM" in upper:
            return (0, upper)
        if "/DEV/TTYUSB" in upper:
            return (1, upper)
        return (2, upper)

    return sorted(devices, key=rank)


class SerialTransport:
    def __init__(self, port: str | None = None, baudrate: int = 115200, timeout: float = 0.1):
        self.port = port
        self.baudrate = baudrate
        self.timeout = timeout
        self.serial = None
        self._write_lock = threading.Lock()
        self.on_write: Callable[[str], None] | None = None

    def open(self) -> str:
        try:
            import serial
        except ImportError as exc:  # pragma: no cover
            raise RuntimeError("pyserial이 없습니다. python -m pip install -e . 를 실행하세요.") from exc
        if self.port is None:
            ports = discover_ports()
            if not ports:
                raise RuntimeError("Arduino 시리얼 포트를 찾지 못했습니다. USB 연결을 확인하세요.")
            self.port = ports[0]
            if len(ports) > 1:
                print(f"자동 선택: {self.port} (후보: {', '.join(ports)})")
        try:
            self.serial = serial.Serial(
                self.port, self.baudrate, timeout=self.timeout, write_timeout=1
            )
        except (serial.SerialException, OSError) as exc:
            raise RuntimeError(
                f"{self.port}를 열 수 없습니다. Arduino 시리얼 모니터나 다른 run.py를 닫으세요.\n{exc}"
            ) from exc
        return self.port

    @property
    def is_open(self) -> bool:
        return bool(self.serial is not None and self.serial.is_open)

    def close(self) -> None:
        if self.serial is not None and self.serial.is_open:
            self.serial.close()

    def write(self, command: str) -> None:
        if not self.is_open:
            raise RuntimeError("시리얼 포트가 열려 있지 않습니다.")
        clean = command.strip()
        with self._write_lock:
            self.serial.write((clean + "\n").encode("utf-8"))
            self.serial.flush()
        if self.on_write:
            self.on_write(clean)

    def read_line(self) -> str | None:
        if not self.is_open:
            return None
        raw = self.serial.readline()
        if not raw:
            return None
        return raw.decode("utf-8", errors="replace").rstrip("\r\n")

    def drain(self, seconds: float, callback: Callable[[str], None] | None = None) -> list[str]:
        deadline = time.monotonic() + seconds
        lines: list[str] = []
        while time.monotonic() < deadline:
            line = self.read_line()
            if line is None:
                continue
            lines.append(line)
            if callback:
                callback(line)
        return lines

    def __enter__(self):
        self.open()
        return self

    def __exit__(self, exc_type, exc, traceback):
        self.close()

