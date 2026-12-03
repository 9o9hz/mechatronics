"""Interactive condition prompts and firmware commands."""

from __future__ import annotations

from typing import Any, Callable

from .models import TestSpec


PIN_ANGLES = (60, 45, 30, 15, 0, -15, -30)
LAYOUTS = ("near_side", "far_side", "front_back")
CONFIGURATIONS = ("A", "B", "AB")
EX6_TARGETS = ("can", "plate", "stand_only", "none")


def _positive_float(text: str) -> float:
    value = float(text)
    if value <= 0:
        raise ValueError
    return value


def _nonnegative_float(text: str) -> float:
    value = float(text)
    if value < 0:
        raise ValueError
    return value


def _positive_int(text: str) -> int:
    value = int(text)
    if value <= 0:
        raise ValueError
    return value


def _ask(
    label: str,
    key: str,
    previous: dict[str, Any],
    convert: Callable[[str], Any] = str,
    *,
    default: Any | None = None,
    allowed: tuple[Any, ...] | None = None,
) -> Any:
    old = previous.get(key, default)
    suffix = f" [{old}]" if old is not None and old != "" else ""
    while True:
        text = input(f"{label}{suffix}: ").strip()
        if not text and old is not None:
            value = old
        else:
            try:
                value = convert(text)
            except (TypeError, ValueError):
                print("  값을 다시 입력하세요.")
                continue
        if allowed is not None and value not in allowed:
            print("  허용값: " + ", ".join(map(str, allowed)))
            continue
        return value


def _pin(previous: dict[str, Any]) -> int:
    return _ask("핀각 (pitch = -핀각)", "pin_deg", previous, int, default=0, allowed=PIN_ANGLES)


def prompt_spec(experiment: str, previous: dict[str, Any] | None = None) -> TestSpec:
    previous = dict(previous or {})
    conditions: dict[str, Any] = {}
    if experiment == "ex1":
        conditions["pin_deg"] = _pin(previous)
        conditions["note"] = _ask("메모", "note", previous, default="")
        return TestSpec(experiment, "MOVE", f"MOVE {conditions['pin_deg']}", conditions)
    if experiment == "ex2":
        conditions["pin_deg"] = _pin(previous)
        return TestSpec(experiment, "MOVE", f"MOVE {conditions['pin_deg']}", conditions)
    if experiment == "ex3":
        conditions["reference_m"] = _ask("기준거리 d (m)", "reference_m", previous, _positive_float)
        conditions["pin_deg"] = _pin(previous)
        conditions["target"] = _ask("표적 종류", "target", previous, default="flat_plate")
        conditions["temperature_c"] = _ask("온도 (°C)", "temperature_c", previous, float, default=20.0)
        return TestSpec(experiment, "STATIC", "STATIC", conditions)
    if experiment == "ex4":
        conditions["bearing_deg"] = _ask("방위각 α (°)", "bearing_deg", previous, float)
        conditions["reference_m"] = _ask("실측 거리 d (m)", "reference_m", previous, _positive_float)
        conditions["tolerance_mm"] = _ask("판정 허용오차 (mm)", "tolerance_mm", previous, _nonnegative_float, default=30.0)
        conditions["pin_deg"] = _pin(previous)
        return TestSpec(experiment, "STATIC", "STATIC", conditions)
    if experiment == "ex5":
        conditions["layout"] = _ask("배치", "layout", previous, default="near_side", allowed=LAYOUTS)
        conditions["reference_m"] = _ask("거리 D (m)", "reference_m", previous, _positive_float)
        conditions["spacing_m"] = _ask("간격 s (m)", "spacing_m", previous, _nonnegative_float)
        if conditions["layout"] == "front_back":
            conditions["offset_m"] = _ask(
                "앞뒤 오프셋 offset (m)",
                "offset_m",
                previous,
                _nonnegative_float,
                default=0.0,
            )
        conditions["configuration"] = _ask("구성", "configuration", previous, default="AB", allowed=CONFIGURATIONS)
        conditions["pin_deg"] = _pin(previous)
        group_id = f"{conditions['layout']}_D{conditions['reference_m']:g}_s{conditions['spacing_m']:g}"
        if "offset_m" in conditions:
            group_id += f"_offset{conditions['offset_m']:g}"
        conditions["group_id"] = group_id
        return TestSpec(experiment, "MOVE", f"MOVE {conditions['pin_deg']}", conditions)
    if experiment == "ex6":
        conditions["target"] = _ask(
            "표적", "target", previous, default="can", allowed=EX6_TARGETS
        )
        if conditions["target"] != "none":
            conditions["d_front_m"] = _ask(
                "센서 앞면~표적 앞면 거리 d_front (m)",
                "d_front_m", previous, _positive_float, default=0.25,
            )
        if conditions["target"] == "can":
            conditions["can_diameter_m"] = _ask(
                "캔 지름 (m)", "can_diameter_m", previous, _positive_float, default=0.066
            )
            conditions["can_height_m"] = _ask(
                "캔 높이 (m)", "can_height_m", previous, _positive_float, default=0.122
            )
            conditions["stack_count"] = _ask(
                "쌓은 캔 수", "stack_count", previous, _positive_int, default=1
            )
        elif conditions["target"] == "plate":
            conditions["plate_width_m"] = _ask(
                "평판 폭 (m)", "plate_width_m", previous, _positive_float, default=0.20
            )
            conditions["plate_height_m"] = _ask(
                "평판 높이 (m)", "plate_height_m", previous, _positive_float, default=0.20
            )
            conditions["rotation_deg"] = _ask(
                "평판 회전각 (°, 0=정면)", "rotation_deg", previous, float, default=0.0
            )
        conditions["placement"] = _ask(
            "배치 반복 번호", "placement", previous, _positive_int, default=1
        )
        conditions["pin_deg"] = _ask(
            "핀각 (ex6는 수평 0°)", "pin_deg", previous, int, default=0, allowed=(0,)
        )
        conditions["note"] = _ask("메모", "note", previous, default="")
        return TestSpec(experiment, "MOVE", "MOVE 0", conditions)
    if experiment == "static":
        conditions["pin_deg"] = _pin(previous)
        conditions["note"] = _ask("메모", "note", previous, default="")
        return TestSpec(experiment, "STATIC", "STATIC", conditions)
    if experiment == "free":
        command = _ask("보낼 명령", "command", previous)
        name = command.split(maxsplit=1)[0].upper()
        mode = "MOVE" if name in {"MOVE", "SWEEP"} else name
        if mode in {"MOVE", "STATIC"}:
            conditions["pin_deg"] = _pin(previous)
        conditions["command"] = command
        return TestSpec(experiment, mode, command, conditions)
    raise ValueError(f"지원하지 않는 예제: {experiment}")

