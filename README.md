# 회전 초음파 스캐너 — 오늘 실험 빠른 시작

## Ex6 빔폭·표적 형태 실험

```bash
python3 -m pip install -e '.[test]'
python3 run.py ex6 --no-ros

# 측정 완료 뒤 run 단위 반복 통계·모델 판정·ex4/ex5 재해석
python3 -m scanner_analysis.stage_ex6

# 교수님 노트북용(조건은 test_id, reference_m=d_front_m만 기록)
python3 export_colab.py ex6
```

권장 12회 순서는 `none×1 → can 0.15/0.25/0.35 m 각각×2 → plate 0° 0.15/0.25/0.35 m 각각×1 → plate 20° 0.25 m×2`입니다. 모든 run은 핀각 0°와 원래 펌웨어의 `MOVE 0`(1 rpm)을 사용합니다. 캔/평판 치수는 같은 실행 세션에서 표적을 바꿔도 직전 입력값이 유지됩니다. 같은 거리의 `stand_only`를 먼저 측정해 두면 ex6 quick-look과 최종 분석에서 받침대 각도 구간을 자동 제외합니다.

결과는 `logs/ex6/ex6testN/`, 최종 표·그림은 `results/ex6/`, 보고서는 `results/ex6_REPORT.md`에 저장됩니다. 펌웨어 `Project/Project.ino`와 루트 `Scanner_Analysis.ipynb`는 수정하지 않습니다.

```bash
# 저장소 루트에서 설치
python -m pip install -e '.[test]'

# ROS 없이 실행(Windows 포함). 포트는 자동 탐색
python run.py ex3 --no-ros

# 오늘 권장 측정 순서
python run.py ex3 --no-ros
python run.py ex4 --no-ros
python run.py ex1 --no-ros
python run.py ex2 --no-ros
python run.py ex5 --no-ros

# 포트를 직접 지정할 때
python run.py ex3 --port COM3 --no-ros
python run.py ex3 --port /dev/ttyACM0 --no-ros
```

Linux에서 `python` 명령이 없으면 위 명령의 `python`을 `python3`로 바꾸면 됩니다.

ROS 2가 설정된 터미널에서는 `--no-ros`를 빼면 표준 토픽을 자동 발행합니다. rosbag2까지 test 폴더에 남기려면 `--bag`을 붙입니다.

```bash
source /opt/ros/humble/setup.bash
python run.py ex3
python run.py ex3 --bag
```

수집 결과는 덮어쓰지 않고 `logs/ex3/ex3test1/`처럼 저장됩니다. 교수님 노트북용 파일은 다음처럼 만듭니다.

```bash
python export_colab.py ex3
# colab/ex3_all.txt, colab/ex3_RUN_INFO.py 생성
```

## 수집 중 조작

- 처음 연결하면 Uno 리셋을 약 2초 기다리고 `#IMU` 진단을 확인합니다.
- MOVE와 ex3·ex4의 정면 확인 전에는 헤드를 정면에 둔 뒤 `ZERO`합니다.
- ex3·ex4는 `HC`가 아니라 `STATIC`으로 10초 측정합니다.
- ex5에서 `front_back`을 고르면 앞뒤 거리 차이 `offset_m`을 추가로 입력합니다.
- 측정 중에는 경과시간, 행 수, 엔코더각, 거리, gz가 한 줄에 갱신됩니다.
- `Ctrl+C`를 누르면 `STOP`을 보내고 받은 데이터까지 `status=stopped`로 저장합니다.
- `#FAULT` 또는 firmware `#RUN,...,fault`이면 `status=fault`입니다. `#ERR`와 손상 행은 경고·품질 수치로 남기되, 최종 상태는 firmware `#RUN` 완료값을 따릅니다.
- quick-look, meta, `logs/index.csv`에는 IMU 누락 행 수, 최대 IMU 공백(ms), 손상 행 수가 기록됩니다.

## ROS 2 토픽 확인

```bash
ros2 topic echo /scanner/raw
ros2 topic echo /scanner/range
ros2 topic echo /scanner/joint
rqt_plot /scanner/joint/position[0]
```

발행 토픽은 `/scanner/raw`, `/scanner/event`, `/scanner/row`, `/scanner/imu`, `/scanner/joint`, `/scanner/encoder_count`, `/scanner/range`, `/scanner/point`입니다. `/scanner/cmd`에 `std_msgs/String`을 발행하면 문자열을 보드로 전달합니다.

## 수집 폴더 구조

```text
logs/
├── index.csv
└── ex3/ex3test1/
    ├── ex3test1_raw.txt
    ├── ex3test1.csv
    ├── ex3test1_meta.json
    ├── ex3test1.md
    └── ex3test1_*.png
```

`*_raw.txt`는 `#CFG`부터 `#RUN`까지 저장되어 루트의 `Scanner_Analysis.ipynb`에서 그대로 읽을 수 있습니다. `Scanner_Analysis.ipynb`와 `Project/Project.ino`는 수정하지 않습니다.

## 분석 패키지

`Project.ino` 로그를 파싱하고, IMU·엔코더·HC-SR04의 한계를 정량화한 뒤 보정 전후를 같은 표와 그림으로 비교하는 분석 코드입니다. Jupyter/Colab에서는 [`analysis_colab.ipynb`](analysis_colab.ipynb)를 위에서부터 실행하면 됩니다.

### 분석 빠른 시작

```bash
python3 -m pip install -e '.[test]'
cp data/conditions_template.csv data/conditions.csv
pytest
```

로그는 브리프의 규칙대로 `data/<단계>/...txt`에 놓고, 손으로 잰 조건은 `data/conditions.csv`에 기록합니다. 템플릿의 빈 열은 사용하지 않아도 됩니다. 최소한 다음 값은 해당 실험에서 필요합니다.

| 단계 | 필수 조건 열 |
|---|---|
| 0, 1 | `path`, `pin_deg`, `rpm` |
| 2 거리 | `path`, `reference_distance_m` |
| 3 검출 | `path`, `target_distance_m`, STATIC 측정이면 `bearing_deg` |
| 4 분리 | `path`, `target_range_m`, `separation_m`, `layout`; 권장: 수동 `separated` |
| 5 3D | 센서 높이·회전축 오프셋은 노트북 변수, 기준점은 별도 XYZ 표 |

`path`는 전체 상대경로 또는 유일한 파일명이어야 합니다. `file`, `filename`, `log`, `d_m`, `alpha_deg`, `D_m`, `s_m`, `h_m`, `temp_c`도 별칭으로 인식합니다.

### 중요한 좌표계

전처리의 기본 `tilt_axis="pitch"`는 MPU 관례인 `atan2(-ax, √(ay²+az²))`입니다. 실제 장착에서 핀의 상하 움직임이 roll 축이면 `"roll"`로 바꿉니다. 어느 축인지 모를 때 `"magnitude"`로 크기는 확인할 수 있지만 상향/하향 부호가 사라지므로 3D 최종 결과에는 쓰지 마십시오.

교수님 노트북과 본 패키지는 `pitch = -핀각`을 사용합니다. 핀 60°는 빔이 수평보다 60° 아래, 핀 0°는 수평입니다. IMU 기반 실제 기울기는 장착 축을 확인하는 보조값입니다.

3D 좌표는 `+θ`를 위쪽으로 정의합니다. 엔코더 방향은 `#RUN`의 `sign`, `originN`, `originAngle`을 적용하고, IMU Yaw는 스캔 중 엔코더와의 상관/회전 방향으로 자동 정렬합니다.

### 코드 구성

- `scanner_analysis/parsing.py`: `parse_log(path) -> (cfg, df, run)`; 단독 모드와 빈 IMU 열 지원
- `scanner_analysis/preprocessing.py`: 실제 Δt 적분, 자이로 바이어스, 3축 수직 투영, 에코 필터
- `scanner_analysis/dataset.py`: 로그 탐색, 조건표 결합, 데이터 품질 목록
- `scanner_analysis/stages.py`: 0–5단계 표·그림, 거리 보정, 3D 점군, 오차 전파
- `scanner_analysis/statistics.py`: 반복 평균±표준편차, 95% CI, Hedges' g
- `scanner_collect/`: 시리얼 수집, ROS 2 퍼블리시, 자동 저장, quick-look
- `tests/`: 합성 로그에 대한 회귀 테스트

파서의 단위와 경고는 API를 바꾸지 않고 다음 위치에 보존됩니다.

```python
cfg["_units"]
cfg["_warnings"]
df.attrs["units"]
run["_units"]
```

### 해석상 주의

- 반복 통계의 실험 단위는 파일(run)입니다. 거리 회귀도 각 파일 평균을 사용해 한 파일의 수백 ping을 독립 반복처럼 세지 않습니다.
- 거리 회귀식이 `r = a·d + b`이면 보정식은 `d = (r-b)/a`입니다.
- 분리 단계의 자동 판정은 보조 기능입니다. 최종 보고에는 A 단독/B 단독 구간과 대응시켜 `conditions.csv`의 `separated`를 사람이 확정하는 편이 안전합니다.
- 유효 빔폭은 검출된 각도 폭에서 표적 자체의 각크기를 뺍니다. 빈 배경 반사가 표적으로 판정되지 않도록 `tolerance_m`를 사전에 고정하십시오.
- `propagate_position_error`의 입력은 모두 1σ 값끼리 또는 한계값끼리 통일해야 합니다. 섞으면 RSS 총오차의 의미가 없습니다.

