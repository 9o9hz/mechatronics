# ex3test7

- 상태: `ok`
- 명령: `STATIC`

## 입력 조건

| 항목 | 값 |
|---|---|
| reference_m | 0.3 |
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
| mean_distance_m | 0.175751 |
| gx_bias_dps | -5.10232 |
| gx_noise_dps | 0.0453857 |
| gy_bias_dps | -6.41561 |
| gy_noise_dps | 0.0453064 |
| gz_bias_dps | 1.04453 |
| gz_noise_dps | 0.0411942 |
| gravity_g | 0.99493 |
| accel_tilt_deg | 19.1502 |
| mean_error_mm | -124.249 |
| mae_mm | 124.249 |
| error_sd_mm | 3.86954 |

## 경고

- Line 76, time: unit 'os' differs from header unit 'ms'

## 그림

![ex3test7_distance_hist.png](ex3test7_distance_hist.png)
![ex3test7_angle_range.png](ex3test7_angle_range.png)
