from pathlib import Path

import numpy as np

from scanner_analysis import parse_log, preprocess_log


LOG = """#CFG,mode=MOVE,PIN_DEG=0(°),POS_MAX_RPM=1.00000(rpm),SAMPLE_MS=100(ms),REST_MS=200(ms),COUNTS_PER_REV=2800.00000(count/rev)
time(ms),gx(°/s),gy(°/s),gz(°/s),ax(g),ay(g),az(g),N(count),echo_us(µs),echo_ok(0/1),distance(cm)
0(ms),0(°/s),0(°/s),1(°/s),0(g),0(g),1(g),-467(count),3000(µs),1(0/1),51.45(cm)
100(ms),0(°/s),0(°/s),1(°/s),0(g),0(g),1(g),-467(count),,0(0/1),
200(ms),0(°/s),0(°/s),11(°/s),0(g),0(g),1(g),-467(count),3000(µs),1(0/1),51.45(cm)
300(ms),0(°/s),0(°/s),11(°/s),0(g),0(g),1(g),-459(count),3000(µs),1(0/1),51.45(cm)
400(ms),0(°/s),0(°/s),11(°/s),0(g),0(g),1(g),-451(count),3000(µs),1(0/1),51.45(cm)
#FAULT,example_fault
#RUN,sweep,5(row),2800(count/rev),1(sign),0(°),0(count),200000(µs),400000(µs),400000(µs),1(rpm),60(°),1(frame/ping),343(m/s),0(cm),514.5(cm),ok
"""


def test_parser_units_blanks_and_run(tmp_path: Path):
    path = tmp_path / "run.txt"
    path.write_text(LOG, encoding="utf-8")
    cfg, frame, run = parse_log(path)
    assert cfg["PIN_DEG"] == 0
    assert cfg["_units"]["SAMPLE_MS"] == "ms"
    assert frame.attrs["units"]["echo_us"] == "µs"
    assert np.isnan(frame.loc[1, "distance"])
    assert run is not None and run["completion"] == "ok"
    assert run["cmd_us"] == 200000
    assert "#FAULT,example_fault" in cfg["_warnings"]


def test_preprocessing_bias_projection_time_and_echo(tmp_path: Path):
    path = tmp_path / "run.txt"
    path.write_text(LOG, encoding="utf-8")
    result = preprocess_log(path)
    frame = result.data
    assert np.isclose(result.metadata["gyro_bias_dps"]["gz"], 1.0)
    assert np.isclose(result.metadata["theta_deg"], 0.0)
    assert np.isclose(frame.loc[3, "gyro_yaw_corrected_dps"], 10.0)
    assert np.isclose(frame.loc[4, "imu_yaw_corrected_angle_deg"], 2.5)
    assert np.isclose(
        frame.loc[4, "imu_yaw_corrected_angle_deg"]
        - frame.loc[2, "imu_yaw_corrected_angle_deg"],
        2.0,
    )
    assert frame["echo_valid"].tolist() == [True, False, True, True, True]
    assert np.isclose(frame.loc[0, "distance_m_raw"], 0.5145)


def test_single_sensor_hc_header(tmp_path: Path):
    path = tmp_path / "hc.txt"
    path.write_text(
        "#CFG,mode=HC,DURATION_MS=1000(ms)\n"
        "time(ms),echo_us(µs),echo_ok(0/1),distance(cm)\n"
        "0(ms),1000(µs),1(0/1),17.15(cm)\n",
        encoding="utf-8",
    )
    cfg, frame, run = parse_log(path)
    assert cfg["mode"] == "HC"
    assert list(frame) == ["time", "echo_us", "echo_ok", "distance"]
    assert run is None

