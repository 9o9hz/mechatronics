# ex5test4

- 상태: `fault`
- 명령: `MOVE 0`

## 입력 조건

| 항목 | 값 |
|---|---|
| layout | near_side |
| reference_m | 0.2 |
| spacing_m | 0.16 |
| configuration | AB |
| pin_deg | 0 |
| group_id | near_side_D0.2_s0.16 |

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
| rows | 372 |
| echo_rate_pct | 99.7312 |
| mean_distance_m | 0.451479 |
| gx_bias_dps | -4.81963 |
| gx_noise_dps | 0.0537872 |
| gy_bias_dps | -6.32823 |
| gy_noise_dps | 0.0566402 |
| gz_bias_dps | 0.604814 |
| gz_noise_dps | 0.04428 |
| gravity_g | 0.995391 |
| accel_tilt_deg | 3.41354 |

## 경고

- Non-numeric value for gy: '/5.7328'
- Non-numeric value for gx: '-�.1527'
- Non-numeric value for gz: '-2.92378°/s)'
- Line 41, gy: non-numeric value '/5.7328'
- Line 69, gx: non-numeric value '-�.1527'
- Line 98, gz: non-numeric value '-2.92378°/s)'

## 그림

![ex5test4_angle_range.png](ex5test4_angle_range.png)
![ex5test4_xy.png](ex5test4_xy.png)
