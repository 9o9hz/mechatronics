import numpy as np
import pandas as pd

from scanner_analysis.preprocessing import preprocess_run
from scanner_analysis.stages import (
    analyze_calibration,
    analyze_detection_range,
    analyze_distance,
    analyze_rotation,
    analyze_separation,
    build_point_cloud,
    classify_floor_points,
    propagate_position_error,
)


def make_run(reference_m: float):
    time_s = np.arange(0, 2.1, 0.1)
    counts = np.where(time_s < 0.2, -467, -467 + (time_s - 0.2) * 46.7)
    measured = reference_m * 1.02 + 0.01 + np.sin(np.arange(len(time_s))) * 0.001
    frame = pd.DataFrame(
        {
            "time": time_s * 1000,
            "gx": 0.0,
            "gy": 0.0,
            "gz": np.where(time_s < 0.2, 1.0, 7.0),
            "ax": 0.0,
            "ay": 0.0,
            "az": 1.0,
            "N": counts,
            "echo_us": measured * 2e6 / 343,
            "echo_ok": 1.0,
            "distance": measured * 100,
        }
    )
    frame.attrs["units"] = {"time": "ms"}
    cfg = {
        "mode": "MOVE",
        "REST_MS": 200,
        "COUNTS_PER_REV": 2800,
        "PIN_DEG": 0,
        "POS_MAX_RPM": 1,
        "SOUND_SPEED_M_S": 343,
        "_warnings": [],
    }
    run = {
        "cmd_us": 200000,
        "stop_us": 2000000,
        "reached_us": 2000000,
        "counts_per_rev": 2800,
        "origin_n": 0,
        "origin_angle_deg": 0,
        "sign": 1,
    }
    result = preprocess_run(frame, cfg, run)
    result.metadata["conditions"] = {
        "reference_distance_m": reference_m,
        "target_distance_m": reference_m,
        "target_range_m": reference_m,
        "temperature_c": 23,
        "bearing_deg": 0,
        "separation_m": 0.1,
        "layout": "side_by_side",
        "pin_deg": 0,
        "rpm": 1,
    }
    return result


def test_stage_pipeline_smoke():
    runs = [make_run(0.2), make_run(0.2), make_run(0.6), make_run(0.6)]
    assert len(analyze_calibration(runs)["metrics"]) == 4
    assert len(analyze_rotation(runs)["metrics"]) == 4
    distance = analyze_distance(runs)
    assert np.isclose(distance["calibration"]["a"], 1.02, atol=0.01)
    assert not analyze_detection_range(runs)["detection"].empty
    assert not analyze_separation(runs)["trials"].empty
    cloud = build_point_cloud(runs, distance_calibration=distance["calibration"])
    assert len(cloud) == sum(len(run.data) for run in runs)
    assert set(classify_floor_points(cloud)["class"]) == {"floor"}
    budget = propagate_position_error(
        range_m=[0.2, 0.6], angle_error_deg=1, distance_error_m=0.01,
        tilt_error_deg=1, beam_width_deg=15,
    )
    assert len(budget) == 2
    assert (budget["predicted_3d_error_m"] > 0).all()

