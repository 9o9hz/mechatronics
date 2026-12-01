# ex5test6

- 상태: `fault`
- 명령: `MOVE 0`

## 입력 조건

| 항목 | 값 |
|---|---|
| layout | near_side |
| reference_m | 0.2 |
| spacing_m | 0.205 |
| configuration | AB |
| pin_deg | 0 |
| group_id | near_side_D0.2_s0.205 |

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
| mean_distance_m | 0.351613 |
| gx_bias_dps | -4.77168 |
| gx_noise_dps | 0.170403 |
| gy_bias_dps | -6.51123 |
| gy_noise_dps | 0.362333 |
| gz_bias_dps | 0.600011 |
| gz_noise_dps | 0.120449 |
| gravity_g | 0.997066 |
| accel_tilt_deg | 3.32295 |

## 경고

- Non-numeric value for gx: '-4.8397�°/s)'
- Non-numeric value for gz: '/14.4962'
- Line 25, gx: non-numeric value '-4.8397�°/s)'
- Line 110, gz: non-numeric value '/14.4962'

## 그림

![ex5test6_angle_range.png](ex5test6_angle_range.png)
![ex5test6_xy.png](ex5test6_xy.png)
