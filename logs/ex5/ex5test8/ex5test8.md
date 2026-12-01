# ex5test8

- 상태: `fault`
- 명령: `MOVE 0`

## 입력 조건

| 항목 | 값 |
|---|---|
| layout | near_side |
| reference_m | 0.1 |
| spacing_m | 0.145 |
| configuration | AB |
| pin_deg | 0 |
| group_id | near_side_D0.1_s0.145 |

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
| rows | 378 |
| echo_rate_pct | 100 |
| mean_distance_m | 0.235602 |
| gx_bias_dps | -4.80001 |
| gx_noise_dps | 0.139229 |
| gy_bias_dps | -6.39825 |
| gy_noise_dps | 0.15464 |
| gz_bias_dps | 0.571657 |
| gz_noise_dps | 0.140137 |
| gravity_g | 0.995288 |
| accel_tilt_deg | 3.12633 |

## 경고

- Non-numeric value for gy: '-7.0687(°/s/'
- Non-numeric value for time: '213618ms)'
- Line 112, gy: non-numeric value '-7.0687(°/s/'
- Line 359, time: non-numeric value '213618ms)'

## 그림

![ex5test8_angle_range.png](ex5test8_angle_range.png)
![ex5test8_xy.png](ex5test8_xy.png)
