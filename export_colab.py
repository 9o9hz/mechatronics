#!/usr/bin/env python3
import argparse

from scanner_collect.exporter import export_colab


def main() -> int:
    parser = argparse.ArgumentParser(description="교수님 Scanner_Analysis.ipynb 입력 내보내기")
    parser.add_argument("selection", choices=["ex1", "ex2", "ex3", "ex4", "ex5", "ex6", "all"])
    parser.add_argument("--logs-dir", default="logs")
    parser.add_argument("--output-dir", default="colab")
    args = parser.parse_args()
    try:
        raw, info, count = export_colab(
            args.selection, log_root=args.logs_dir, output_root=args.output_dir
        )
    except ValueError as exc:
        print(f"오류: {exc}")
        return 2
    print(f"{count}개 test 내보냄\n- {raw}\n- {info}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

