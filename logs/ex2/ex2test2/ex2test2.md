# ex2test2

- 상태: `fault`
- 명령: `MOVE 15`

## 입력 조건

| 항목 | 값 |
|---|---|
| pin_deg | 15 |

## 펌웨어 설정

| 항목 | 값 |
|---|---|
| mode | MOVE |
| PIN_DEG | 15 |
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
| echo_rate_pct | 100 |
| mean_distance_m | 0.483342 |
| gx_bias_dps | -4.88833 |
| gx_noise_dps | 0.495178 |
| gy_bias_dps | -6.38997 |
| gy_noise_dps | 0.525566 |
| gz_bias_dps | 0.666737 |
| gz_noise_dps | 1.20942 |
| gravity_g | 0.99375 |
| accel_tilt_deg | 8.43511 |
| imu_to_encoder_sign | -1 |
| final_angle_error_deg | 10.1185 |
| mean_rate_difference_dps | 0.233161 |
| actual_rpm | 0.504026 |
| target_rpm | 0.5 |
| rpm_error | 0.00402618 |
| reach_time_s | 39.465 |

## 경고

- Non-numeric value for gx: '-4.4580(°/s/'
- Non-numeric value for gy: '/7.1679'
- Non-numeric value for gy: '-5.64?2'
- Line 232, gy: unit '��/s' differs from header unit '°/s'
- Line 240, gx: non-numeric value '-4.4580(°/s/'
- Line 286, gz: unit '°/\x7f' differs from header unit '°/s'
- Line 668, gy: non-numeric value '/7.1679'
- Line 696, gy: non-numeric value '-5.64?2'

## 그림

![ex2test2_imu_encoder.png](ex2test2_imu_encoder.png)
![ex2test2_angle_range.png](ex2test2_angle_range.png)
