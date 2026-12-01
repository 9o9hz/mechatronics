# ex3test1

- 상태: `ok`
- 명령: `STATIC`

## 입력 조건

| 항목 | 값 |
|---|---|
| reference_m | 0.3 |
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
| mean_distance_m | 0.294781 |
| gx_bias_dps | -4.84738 |
| gx_noise_dps | 0.0629887 |
| gy_bias_dps | -6.33372 |
| gy_noise_dps | 0.0878895 |
| gz_bias_dps | 0.564532 |
| gz_noise_dps | 0.0505174 |
| gravity_g | 1.00066 |
| accel_tilt_deg | 3.67705 |
| mean_error_mm | -5.21923 |
| mae_mm | 5.21923 |
| error_sd_mm | 0.405621 |

## 경고

- Non-numeric value for time: '82�0'
- Non-numeric value for gx: '-4.8779(°/s�'
- Line 140, time: non-numeric value '82�0'
- Line 150, gx: non-numeric value '-4.8779(°/s�'

## 그림

![ex3test1_distance_hist.png](ex3test1_distance_hist.png)
![ex3test1_angle_range.png](ex3test1_angle_range.png)
