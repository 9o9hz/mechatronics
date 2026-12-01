"""Analysis helpers for the rotating ultrasonic scanner project.

Heavy plotting/scipy modules are imported lazily so the serial collector can
reuse the parser without paying analysis startup cost or requiring a display.
"""

from importlib import import_module

from .parsing import parse_log


_LAZY_EXPORTS = {
    "ProcessedRun": ("preprocessing", "ProcessedRun"),
    "pin_to_pitch_deg": ("preprocessing", "pin_to_pitch_deg"),
    "preprocess_log": ("preprocessing", "preprocess_log"),
    "preprocess_run": ("preprocessing", "preprocess_run"),
    "discover_logs": ("dataset", "discover_logs"),
    "load_conditions": ("dataset", "load_conditions"),
    "load_dataset": ("dataset", "load_dataset"),
    "runs_table": ("dataset", "runs_table"),
    "analyze_calibration": ("stages", "analyze_calibration"),
    "analyze_detection_range": ("stages", "analyze_detection_range"),
    "analyze_distance": ("stages", "analyze_distance"),
    "analyze_rotation": ("stages", "analyze_rotation"),
    "analyze_separation": ("stages", "analyze_separation"),
    "build_point_cloud": ("stages", "build_point_cloud"),
    "classify_floor_points": ("stages", "classify_floor_points"),
    "compare_point_cloud_to_truth": ("stages", "compare_point_cloud_to_truth"),
    "plot_point_cloud": ("stages", "plot_point_cloud"),
    "propagate_position_error": ("stages", "propagate_position_error"),
}


def __getattr__(name):
    if name not in _LAZY_EXPORTS:
        raise AttributeError(name)
    module_name, attribute = _LAZY_EXPORTS[name]
    value = getattr(import_module(f"{__name__}.{module_name}"), attribute)
    globals()[name] = value
    return value


__all__ = ["parse_log", *_LAZY_EXPORTS]

