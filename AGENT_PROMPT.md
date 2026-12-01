# 에이전트 작업 지시서

먼저 아래 파일을 읽고 프로젝트를 이해해 줘.
- `PROJECT_BRIEF.md`: 프로젝트 전체 설명. 특히 2.1절(핀 부호), 3절(펌웨어), 3.7절(교수님 노트북), 5절(방향)
- `firmware/Project.ino`: 보드에 올라가 있는 펌웨어. 수정 금지
- `reference/Scanner_Analysis.ipynb`: 교수님 분석 노트북. 수정 금지. 입력 형식과 RUN_INFO 규칙의 기준
- `data/sample_*.txt`: 실제 시리얼 출력 샘플(있으면)

## 목표
오늘 강의자료 예시 1~5 실험을 모두 수행해 로그를 남기고, 나중에 그 로그를 종합 분석해서 새로운 실험법을 찾는다.
이번 작업 범위는 **Python 데이터 수집 도구**(수집 → 자동 저장 → quick-look)다. 본 분석은 다음 단계에서 한다.

## 1. 실행 방식
- 한 줄 실행: `python run.py ex1` (`ex1`~`ex5`, `static`, `free`)
- 옵션: `--port`(자동 탐색: Windows `COM*`, Linux `/dev/ttyACM*`), `--no-ros`, `--bag`
- 대화형 흐름:
  1. 포트 연결 → 보드 리셋 대기(약 2 s) → 부팅 메시지(`#IMU,...`) 확인. `selected=0x0`이면 경고
  2. 이번 세션에서 ZERO 전이면 "헤드를 정면에 두고 Enter" → `ZERO` 전송 → `#ZERO,OK` 확인
     (MOVE를 쓰는 예제만 필수. `#FAULT` 발생 후에는 펌웨어가 영점을 해제하므로 다시 요구)
  3. 조건 입력. 직전 값을 기본값으로 보여 주고, Enter를 누르면 재사용
  4. Enter → 명령 전송 → 한 줄 실시간 진행 표시(경과 시간, 행 수, 엔코더각, gz, 최근 거리)
  5. 종료 자동 감지
     - MOVE/STATIC: 데이터 행이 1 s 이상 끊기면 `INFO` 전송 → `#RUN` 수신
     - IMU/ENCODER/HC: `#CFG`의 DURATION_MS 경과
  6. 자동 저장 → 요약 출력 → "[Enter] 같은 조건 반복 / c 조건 변경 / q 종료"
- `#ERR`, `#FAULT`는 눈에 띄게 표시한다. 해당 test도 저장하되 status=fault로 남긴다.
- Ctrl+C: `STOP`을 보내고 받은 데이터까지 저장한다.

## 2. ROS 2 topic 형태
- 핵심(시리얼, 파서, 저장)은 순수 Python 모듈로 만들고, ROS는 그 위의 퍼블리셔 계층으로 둔다.
- `rclpy`를 import할 수 있으면 노드를 띄워 퍼블리시한다. 아니면, 또는 `--no-ros`면 ROS 없이 똑같이 동작한다. 오늘 노트북은 Windows일 수 있다.
- 커스텀 msg는 쓰지 않는다. 표준 메시지만 사용해서 빌드 없이 실행되게 한다.

| 토픽 | 타입 | 내용 |
|---|---|---|
| `/scanner/raw` | std_msgs/String | 시리얼 한 줄 그대로 |
| `/scanner/event` | std_msgs/String | `#CFG #RUN #ERR #FAULT #ZERO #IMU` 줄 |
| `/scanner/row` | std_msgs/Float64MultiArray | 데이터 한 행 전체(보드 time 포함). layout label에 열 이름 |
| `/scanner/imu` | sensor_msgs/Imu | rad/s, m/s². orientation_covariance[0] = −1 |
| `/scanner/joint` | sensor_msgs/JointState | name `scan_yaw`, position = 엔코더각(rad) |
| `/scanner/encoder_count` | std_msgs/Int32 | 엔코더 카운트 |
| `/scanner/range` | sensor_msgs/Range | ULTRASOUND, min 0.02 m, max 4.0 m. 무에코는 +inf |
| `/scanner/point` | geometry_msgs/PointStamped | x, y, z. pitch = −PIN_DEG, ψ = 엔코더각 |
| `/scanner/cmd` | std_msgs/String (구독) | 받은 문자열을 시리얼로 전송 |

- header.stamp는 PC 수신 시각이다. 분석 기준 시간은 보드 `time(ms)`이며, `/scanner/row`와 CSV에 항상 남긴다.
- `--bag`이면 test 폴더에 rosbag2도 녹화한다.

## 3. 자동 저장
- 폴더: `logs/ex1/ex1test1/`. test 번호는 자동 증가하며, 기존 폴더는 절대 덮어쓰지 않는다.

| 파일 | 내용 |
|---|---|
| `ex1test1_raw.txt` | 받은 줄 그대로, `#CFG`부터 마지막 데이터, `#RUN`까지. 노트북 `CSV_PATHS`에 바로 넣을 수 있어야 한다. `#RUN` 뒤에 데이터 줄이 오면 안 된다 |
| `ex1test1.csv` | 단위를 제거한 숫자 데이터. 열 이름에 단위(`gz_dps`, `ax_g`, `N_count`, `echo_us`, `distance_cm`), 빈칸은 NaN, 파생열 `t_s`, `enc_deg` |
| `ex1test1_meta.json` | 입력 조건, `#CFG` 전체, `#RUN` 파싱값, 시각, 포트, 경고, status(ok/fault/stopped) |
| `ex1test1.md` | 사람이 읽는 보고서: 조건 표, 펌웨어 설정, quick-look 수치, 경고, 그림 링크 |
| `ex1test1_*.png` | quick-look 그림 |

- `logs/index.csv`에 test마다 한 줄을 추가한다: test_id, 예제, 시각, 모드, 핀각, rpm, 조건값, status, 행 수, 주요 quick-look 수치.
- **교수님 노트북용 내보내기**: `python export_colab.py ex3`(또는 `all`)
  - `colab/ex3_all.txt`: status=ok인 raw를 순서대로 이어 붙인 파일
  - `colab/ex3_RUN_INFO.py`: 같은 순서의 `RUN_INFO = {"M01": {...}, ...}`
    - 허용 키만 사용: `condition, reference_m, bearing_deg, spacing_m, layout`
    - condition에는 test_id를 넣는다.
  - `reference/Scanner_Analysis.ipynb`의 `parse_monitor`, `parse_sensor_run`, `read_settings` 규칙으로 내보낸 파일이 실제로 파싱되는지 테스트한다.

## 4. 예제별 프리셋
핀 부호: pitch = −핀각(핀 60 = 60° 아래, 0 = 수평). 핀각은 60, 45, 30, 15, 0, −15, −30만 허용한다.

| 예제 | 입력 조건 | 명령 | quick-look |
|---|---|---|---|
| ex1 | 핀각, 메모 | `MOVE <핀각>` | 정지 2 s 자이로 바이어스와 가속도 θ. IMU각(바이어스 제거, ω·u 투영, 사다리꼴 적분, 부호를 엔코더에 맞춤)과 엔코더각, 각도 차의 시간 그래프. 최종 각도 차, 스캔 구간 평균 각속도 차. 미보정·gz만 쓴 결과도 같이 |
| ex2 | 핀각 (rpm은 `#CFG`에서 자동. 속도는 펌웨어 `POS_MAX_RPM` 수정 후 재업로드로 바꾼다) | `MOVE <핀각>` | 도달 시간 = reachedUs − cmdUs, 등속 구간 N–t 직선 피팅으로 실측 rpm과 목표 대비 오차, 명령 시각 기준 Yaw 곡선 |
| ex3 | 기준거리 d(m, 센서 앞면~표적 면), 핀각, 표적 종류, 온도(°C) | `STATIC` | 평균 r, e = 1000(r − d) mm의 평균·MAE·표준편차, 수신률, 히스토그램. RUN_INFO에 reference_m = d |
| ex4 | 방위각 α(°, 정면 기준), 실측 거리 d(m), 판정 허용오차(기본 30 mm), 핀각 | `STATIC` | 검출률 = \|r − d\| ≤ 허용오차인 발사 / 전체 발사, 평균 r. RUN_INFO에 reference_m = d, bearing_deg = α |
| ex5 | 배치 layout(near_side / far_side / front_back), D(m), s(m), 구성(A / B / AB), 핀각 | `MOVE <핀각>` | 엔코더각–거리 그래프, 위에서 본 x–y 그래프. 같은 배치·간격의 A, B, AB를 묶는 group_id를 meta에 저장. RUN_INFO에 layout, spacing_m = s, reference_m = D |
| static | 핀각, 메모 | `STATIC` | 자이로 바이어스·노이즈, θ |
| free | 직접 입력한 명령 | 그대로 전송 | 받은 결과를 test로 저장 |

- STATIC은 펌웨어가 핀각을 기록하지 않으므로, 입력받은 핀각을 meta와 index에 반드시 남긴다.
- ex3·ex4(STATIC)는 헤드가 정면(엔코더 0°)을 봐야 한다. MOVE가 끝나면 헤드는 +60°에 멈춰 있다.
  - ZERO가 된 세션이면 측정 직후 평균 엔코더각을 표시하고, |엔코더각| > 2°이면 경고한다.
  - 측정 전 확인용으로 `ENCODER 0.5`를 보내 현재 각도를 보여 주는 단계도 넣는다.
- 모든 MOVE test에는 엔코더각–거리 그래프를 기본으로 추가한다.

## 5. 기타 조건
- `requirements.txt`: Python 3.10+, pyserial, numpy, pandas, matplotlib
- 포트가 이미 사용 중이면 "Arduino 시리얼 모니터나 다른 run.py를 닫으세요"라고 안내한다.
- 포트를 열면 Uno가 리셋되어 ZERO가 풀린다. 세션마다 ZERO 상태를 추적한다.
- 파서 요구사항:
  - 단위 괄호 제거
  - 빈칸은 NaN
  - 데이터 중간에 끼어든 `#ERR` 줄 무시
  - 단독 모드 헤더(`IMU`, `ENCODER`, `HC`) 지원
  - `data/sample_*.txt`로 단위 테스트
- 펌웨어 수정이 꼭 필요하다고 판단되면, 먼저 이유와 변경안을 제안하고 내 확인을 받는다.
- `README.md`: 설치, 실행(ROS 있음/없음), 토픽 확인(`ros2 topic echo`, `rqt_plot`), 폴더 구조, 노트북 내보내기 방법

**먼저 폴더 구조와 모듈 설계를 짧게 보여 주고, 내가 확인하면 구현해 줘.**
