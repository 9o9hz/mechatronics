from __future__ import annotations

import argparse
from pathlib import Path

from .presets import prompt_spec
from .serial_transport import SerialTransport
from .session import CollectorSession


EXPERIMENTS = ("ex1", "ex2", "ex3", "ex4", "ex5", "ex6", "static", "free")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="회전 초음파 스캐너 데이터 수집기")
    parser.add_argument("experiment", choices=EXPERIMENTS)
    parser.add_argument("--port", help="COM3 또는 /dev/ttyACM0; 생략하면 자동 탐색")
    parser.add_argument("--no-ros", action="store_true", help="ROS 2 퍼블리시 비활성화")
    parser.add_argument("--bag", action="store_true", help="각 test 폴더에 rosbag2 기록")
    parser.add_argument("--logs-dir", default="logs")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    transport = SerialTransport(args.port)
    session = None
    try:
        port = transport.open()
        print(f"연결: {port} @ 115200 baud")
        session = CollectorSession(
            transport,
            log_root=Path(args.logs_dir),
            ros_enabled=not args.no_ros,
            use_bag=args.bag,
        )
        session.read_boot()
        previous = {}
        spec = prompt_spec(args.experiment, previous)
        while True:
            # STATIC distance/detection tests also establish a meaningful zero
            # so the required front-angle check is quantitative.
            if spec.mode == "MOVE" or args.experiment in {"ex3", "ex4"}:
                session.ensure_zero()
            if args.experiment in {"ex3", "ex4"}:
                session.check_front()
            result, _ = session.capture(spec)
            # Keep dimensions from other ex6 target types during this process.
            previous.update(spec.conditions)
            choice = input("[Enter] 같은 조건 반복 / c 조건 변경 / q 종료: ").strip().lower()
            if choice == "q":
                break
            if choice == "c":
                spec = prompt_spec(args.experiment, previous)
            if result.status == "fault" and spec.mode == "MOVE":
                session.zeroed = False
        return 0
    except RuntimeError as exc:
        print(f"오류: {exc}")
        return 2
    finally:
        if session is not None:
            session.close()
        transport.close()

