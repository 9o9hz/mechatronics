# ex1test1

- 상태: `fault`
- 명령: `MOVE 0`

## 입력 조건

| 항목 | 값 |
|---|---|
| pin_deg | 0 |
| note | 주변물체 치움 |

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
| rows | 376 |
| echo_rate_pct | 100 |
| mean_distance_m | 0.568355 |
| gx_bias_dps | -4.77449 |
| gx_noise_dps | 0.0531542 |
| gy_bias_dps | -6.41874 |
| gy_noise_dps | 0.0623776 |
| gz_bias_dps | 0.51685 |
| gz_noise_dps | 0.037765 |
| gravity_g | 0.998433 |
| accel_tilt_deg | 2.25747 |
| imu_to_encoder_sign | -1 |
| final_angle_error_deg | 6.12357 |
| mean_rate_difference_dps | 0.27945 |

## 경고

- Non-numeric value for gz: '0.52678°/s)'
- Line 8, gz: non-numeric value '0.52678°/s)'

## 그림

![ex1test1_imu_encoder.png](ex1test1_imu_encoder.png)
![ex1test1_angle_range.png](ex1test1_angle_range.png)
