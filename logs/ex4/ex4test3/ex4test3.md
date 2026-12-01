# ex4test3

- 상태: `fault`
- 명령: `STATIC`

## 입력 조건

| 항목 | 값 |
|---|---|
| bearing_deg | 45.0 |
| reference_m | 0.15 |
| tolerance_mm | 30.0 |
| pin_deg | 0 |

## 펌웨어 설정

| 항목 | 값 |
|---|---|
| mode | STATIC |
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
| rows | 168 |
| echo_rate_pct | 100 |
| mean_distance_m | 0.571996 |
| gx_bias_dps | -4.8043 |
| gx_noise_dps | 0.0514833 |
| gy_bias_dps | -6.39954 |
| gy_noise_dps | 0.0514179 |
| gz_bias_dps | 0.54054 |
| gz_noise_dps | 0.0438228 |
| gravity_g | 0.998822 |
| accel_tilt_deg | 2.75604 |
| detection_rate_pct | 0 |

## 경고

- Non-numeric value for gy: '-6.381�'
- Line 41, gy: non-numeric value '-6.381�'

## 그림

![ex4test3_angle_range.png](ex4test3_angle_range.png)
