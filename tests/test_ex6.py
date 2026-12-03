import numpy as np
import pandas as pd

from scanner_analysis.ex6 import angular_size_deg, target_arc_metrics


def test_ex6_angular_size_formulas():
    can = angular_size_deg({"target": "can", "d_front_m": 0.25, "can_diameter_m": 0.066})
    expected_can = np.degrees(2 * np.arcsin(0.033 / 0.283))
    assert np.isclose(can, expected_can)
    plate = angular_size_deg({
        "target": "plate", "d_front_m": 0.25, "plate_width_m": 0.2,
        "rotation_deg": 0,
    })
    assert np.isclose(plate, np.degrees(2 * np.arctan(0.1 / 0.25)))


def test_ex6_selects_long_target_interval_and_metrics():
    angles = np.arange(-10, 11, 1.0)
    distance = np.where((angles >= -5) & (angles <= 6), 25.0, 100.0)
    frame = pd.DataFrame({
        "time_ms": np.arange(len(angles)) * 60,
        "enc_deg": angles,
        "distance_cm": distance,
        "echo_ok": 1,
    })
    result = target_arc_metrics(
        frame,
        {"target": "can", "d_front_m": 0.25, "can_diameter_m": 0.066},
    )
    assert result["target_start_deg"] == -5
    assert result["target_end_deg"] == 6
    assert result["W_deg"] == 11
    assert result["center_deg"] == 0.5
