# ex6test1

- 상태: `fault`
- 명령: `MOVE 0`

## 입력 조건

| 항목 | 값 |
|---|---|
| target | can |
| d_front_m | 0.15 |
| can_diameter_m | 0.055 |
| can_height_m | 0.207 |
| stack_count | 1 |
| placement | 1 |
| pin_deg | 0 |
| note | . |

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
| rows | 356 |
| imu_missing_rows | 0 |
| max_imu_gap_ms | 0 |
| corrupt_line_count | 2 |
| echo_rate_pct | 100 |
| mean_distance_m | 0.364044 |
| gx_bias_dps | -5.31251 |
| gx_noise_dps | 0.0631943 |
| gy_bias_dps | -5.41265 |
| gy_noise_dps | 0.105563 |
| gz_bias_dps | -0.670424 |
| gz_noise_dps | 0.0518552 |
| gravity_g | 0.746224 |
| accel_tilt_deg | 6.39668 |
| phi_deg | 17.8254 |
| target_start_deg | -21.7286 |
| target_end_deg | 30.2143 |
| W_deg | 51.9429 |
| center_deg | 4.24286 |
| median_range_error_mm | 17.9 |
| beta_M1_deg | 51.9429 |
| beta_M2_deg | 34.1174 |
| curvature_mm_per_deg2 | 0.0307457 |
| range_span_mm | 36.19 |
| within_range_sd_mm | 8.13889 |
| left_edge_slope_mm_per_deg | 0.0508547 |
| right_edge_slope_mm_per_deg | -2.4617 |
| outside_5deg_no_echo_pct | 0 |
| target_points | 136 |

## 경고

- #ERR,no_finished_log
- 7 values for 11 columns
- 12 values for 11 columns
- Line 285: 7 values for 11 columns
- Line 286: 12 values for 11 columns
- MOVE/STATIC 저장본에 #RUN이 없습니다.
- raw 마지막 줄이 #RUN이 아닙니다.
- #RUN 수신 시간 초과

## 그림

![ex6test1_angle_range.png](ex6test1_angle_range.png)
