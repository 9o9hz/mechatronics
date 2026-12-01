# ex5test9

- 상태: `fault`
- 명령: `MOVE 0`

## 입력 조건

| 항목 | 값 |
|---|---|
| layout | near_side |
| reference_m | 0.1 |
| spacing_m | 0.1 |
| configuration | AB |
| pin_deg | 0 |
| group_id | near_side_D0.1_s0.1 |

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
| rows | 350 |
| echo_rate_pct | 100 |
| mean_distance_m | 0.289859 |
| gx_bias_dps | -4.84645 |
| gx_noise_dps | 0.741156 |
| gy_bias_dps | -6.38037 |
| gy_noise_dps | 0.331356 |
| gz_bias_dps | 0.223117 |
| gz_noise_dps | 1.16844 |
| gravity_g | 0.996639 |
| accel_tilt_deg | 2.77911 |

## 경고

- Non-numeric value for gz: '/3.3588'
- Line 91, gz: non-numeric value '/3.3588'
- #FAULT,encoder_lost
- #FAULT,encoder_lost

## 그림

![ex5test9_angle_range.png](ex5test9_angle_range.png)
![ex5test9_xy.png](ex5test9_xy.png)
