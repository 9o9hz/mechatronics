# ex2test1

- 상태: `fault`
- 명령: `MOVE 0`

## 입력 조건

| 항목 | 값 |
|---|---|
| pin_deg | 0 |

## 펌웨어 설정

| 항목 | 값 |
|---|---|
| mode | MOVE |
| PIN_DEG | 0 |
| POS_MAX_RPM | 0.5 |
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
| rows | 708 |
| echo_rate_pct | 99.8588 |
| mean_distance_m | 0.514711 |
| gx_bias_dps | -4.85212 |
| gx_noise_dps | 0.286652 |
| gy_bias_dps | -6.33217 |
| gy_noise_dps | 0.266744 |
| gz_bias_dps | 0.748751 |
| gz_noise_dps | 1.57289 |
| gravity_g | 0.997426 |
| accel_tilt_deg | 1.60068 |
| imu_to_encoder_sign | -1 |
| final_angle_error_deg | 16.1319 |
| mean_rate_difference_dps | -0.0674338 |
| actual_rpm | 0.504075 |
| target_rpm | 0.5 |
| rpm_error | 0.00407493 |
| reach_time_s | 39.467 |

## 경고

- Non-numeric value for time: '28�42'
- Line 433, gz: unit '��/s' differs from header unit '°/s'
- Line 472, time: non-numeric value '28�42'

## 그림

![ex2test1_imu_encoder.png](ex2test1_imu_encoder.png)
![ex2test1_angle_range.png](ex2test1_angle_range.png)
