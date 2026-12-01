# ex5test1

- 상태: `fault`
- 명령: `MOVE 0`

## 입력 조건

| 항목 | 값 |
|---|---|
| layout | far_side |
| reference_m | 0.2 |
| spacing_m | 0.11 |
| configuration | AB |
| pin_deg | 0 |
| group_id | far_side_D0.2_s0.11 |

## 펌웨어 설정

| 항목 | 값 |
|---|---|
| mode | MOVE |
| PIN_DEG | 0 |
| POS_MAX_RPM | 1.0 |
| POS_ACCEL | 1400 |
| POS_DECEL | 1400 |
| SAMPLE_MS | 60 |
| REST_MS | 2000 |
| STATIC_MS | 10000 |
| SETTLE_MS | 240 |
| TAIL_MS | 400 |
| SONAR_EVERY_N_FRAMES | 1 |
| SOUND_SPEED_M_S | 343 |
| ECHO_TIMEOUT_US | 30000 |
| START_DEG | -60.0 |
| END_DEG | 60.0 |
| ARRIVE_TOL_DEG | 1.0 |
| COUNTS_PER_REV | 2800.0 |

## Quick-look

| 항목 | 값 |
|---|---|
| rows | 373 |
| echo_rate_pct | 99.7319 |
| mean_distance_m | 0.453183 |
| gx_bias_dps | -4.81113 |
| gx_noise_dps | 0.13373 |
| gy_bias_dps | -6.34743 |
| gy_noise_dps | 0.138366 |
| gz_bias_dps | 0.599566 |
| gz_noise_dps | 0.19444 |
| gravity_g | 0.995611 |
| accel_tilt_deg | 3.22363 |

## 경고

- Line 62, gx: unit '��/s' differs from header unit '°/s'

## 그림

![ex5test1_angle_range.png](ex5test1_angle_range.png)
![ex5test1_xy.png](ex5test1_xy.png)
