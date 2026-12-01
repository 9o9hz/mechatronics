# ex3test9

- 상태: `ok`
- 명령: `STATIC`

## 입력 조건

| 항목 | 값 |
|---|---|
| reference_m | 0.2 |
| pin_deg | 30 |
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
| mean_distance_m | 0.174865 |
| gx_bias_dps | -5.06906 |
| gx_noise_dps | 0.0406944 |
| gy_bias_dps | -6.4237 |
| gy_noise_dps | 0.049229 |
| gz_bias_dps | 0.985052 |
| gz_noise_dps | 0.044156 |
| gravity_g | 0.99455 |
| accel_tilt_deg | 19.2501 |
| mean_error_mm | -25.1349 |
| mae_mm | 25.1349 |
| error_sd_mm | 0.573641 |

## 경고

- Non-numeric value for gx: '-5.145�'
- Line 94, gx: non-numeric value '-5.145�'

## 그림

![ex3test9_distance_hist.png](ex3test9_distance_hist.png)
![ex3test9_angle_range.png](ex3test9_angle_range.png)
