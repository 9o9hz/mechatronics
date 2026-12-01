# ex3test3

- 상태: `ok`
- 명령: `STATIC`

## 입력 조건

| 항목 | 값 |
|---|---|
| reference_m | 0.2 |
| pin_deg | 0 |
| target | plate |
| temperature_c | 20.0 |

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
| mean_distance_m | 0.205124 |
| gx_bias_dps | -4.85805 |
| gx_noise_dps | 0.0602277 |
| gy_bias_dps | -6.33385 |
| gy_noise_dps | 0.0551751 |
| gz_bias_dps | 0.564854 |
| gz_noise_dps | 0.053139 |
| gravity_g | 1.00034 |
| accel_tilt_deg | 3.6667 |
| mean_error_mm | 5.12399 |
| mae_mm | 5.12399 |
| error_sd_mm | 1.48678 |

## 경고

- Non-numeric value for time: '420�ms)'
- Non-numeric value for time: '8643�ms)'
- Line 10, time: non-numeric value '420�ms)'
- Line 147, time: non-numeric value '8643�ms)'

## 그림

![ex3test3_distance_hist.png](ex3test3_distance_hist.png)
![ex3test3_angle_range.png](ex3test3_angle_range.png)
