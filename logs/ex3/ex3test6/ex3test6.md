# ex3test6

- 상태: `ok`
- 명령: `STATIC`

## 입력 조건

| 항목 | 값 |
|---|---|
| reference_m | 0.3 |
| pin_deg | 15 |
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
| mean_distance_m | 0.286004 |
| gx_bias_dps | -4.88668 |
| gx_noise_dps | 0.0471453 |
| gy_bias_dps | -6.40989 |
| gy_noise_dps | 0.0565196 |
| gz_bias_dps | 0.64301 |
| gz_noise_dps | 0.0481509 |
| gravity_g | 0.998011 |
| accel_tilt_deg | 6.45992 |
| mean_error_mm | -13.9958 |
| mae_mm | 13.9958 |
| error_sd_mm | 4.19285 |

## 경고

- Line 88, gx: unit '��/s' differs from header unit '°/s'

## 그림

![ex3test6_distance_hist.png](ex3test6_distance_hist.png)
![ex3test6_angle_range.png](ex3test6_angle_range.png)
