# ex1test5

- 상태: `fault`
- 명령: `MOVE 0`

## 입력 조건

| 항목 | 값 |
|---|---|
| pin_deg | 0 |
| note | 주변 자리 비움 |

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
| rows | 371 |
| echo_rate_pct | 99.7305 |
| mean_distance_m | 0.585182 |
| gx_bias_dps | -4.90124 |
| gx_noise_dps | 0.797652 |
| gy_bias_dps | -6.14644 |
| gy_noise_dps | 0.53728 |
| gz_bias_dps | 0.971315 |
| gz_noise_dps | 2.01599 |
| gravity_g | 0.99647 |
| accel_tilt_deg | 1.87178 |
| imu_to_encoder_sign | -1 |
| final_angle_error_deg | -3.15416 |
| mean_rate_difference_dps | -0.361505 |

## 경고

- Non-numeric value for gz: '2.9313(°/s9'
- Non-numeric value for gz: '-10>1374'
- Line 99, gz: non-numeric value '2.9313(°/s9'
- Line 113, gz: non-numeric value '-10>1374'
- Line 129, gz: unit '°/\x7f' differs from header unit '°/s'

## 그림

![ex1test5_imu_encoder.png](ex1test5_imu_encoder.png)
![ex1test5_angle_range.png](ex1test5_angle_range.png)
