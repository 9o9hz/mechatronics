# ex5test11

- 상태: `fault`
- 명령: `MOVE 0`

## 입력 조건

| 항목 | 값 |
|---|---|
| layout | front_back |
| reference_m | 0.15 |
| spacing_m | 0.1 |
| configuration | AB |
| pin_deg | 0 |
| group_id | front_back_D0.15_s0.1 |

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
| mean_distance_m | 0.280832 |
| gx_bias_dps | -4.78189 |
| gx_noise_dps | 0.932867 |
| gy_bias_dps | -6.65322 |
| gy_noise_dps | 1.69466 |
| gz_bias_dps | 3.51472 |
| gz_noise_dps | 19.9706 |
| gravity_g | 0.995715 |
| accel_tilt_deg | 3.74452 |

## 경고

- Non-numeric value for gz: '0.7481(°/s/'
- Line 143, gz: non-numeric value '0.7481(°/s/'

## 그림

![ex5test11_angle_range.png](ex5test11_angle_range.png)
![ex5test11_xy.png](ex5test11_xy.png)
