# ex6test4

- 상태: `ok`
- 명령: `MOVE 0`

## 입력 조건

| 항목 | 값 |
|---|---|
| target | can |
| d_front_m | 0.25 |
| can_diameter_m | 0.066 |
| can_height_m | 0.122 |
| stack_count | 1 |
| placement | 1 |
| pin_deg | 0 |
| note | 해당 시험부터는 rpm을 0.5로 변경함 |

## 펌웨어 설정

| 항목 | 값 |
|---|---|
| mode | MOVE |
| PIN_DEG | 0 |
| POS_MAX_RPM | 0.5 |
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
| rows | 707 |
| imu_missing_rows | 0 |
| max_imu_gap_ms | 0 |
| corrupt_line_count | 0 |
| echo_rate_pct | 100 |
| mean_distance_m | 0.373138 |
| gx_bias_dps | -5.30534 |
| gx_noise_dps | 0.0705962 |
| gy_bias_dps | -5.4338 |
| gy_noise_dps | 0.120375 |
| gz_bias_dps | -0.630557 |
| gz_noise_dps | 0.0553342 |
| gravity_g | 0.745781 |
| accel_tilt_deg | 6.47779 |
| phi_deg | 13.3927 |
| target_start_deg | -23.0143 |
| target_end_deg | 31.8857 |
| W_deg | 54.9 |
| center_deg | 4.43571 |
| median_range_error_mm | 23.89 |
| beta_M1_deg | 54.9 |
| beta_M2_deg | 41.5073 |
| curvature_mm_per_deg2 | 0.0455465 |
| range_span_mm | 37.9 |
| within_range_sd_mm | 10.9159 |
| left_edge_slope_mm_per_deg | -0.161538 |
| right_edge_slope_mm_per_deg | 0.22037 |
| outside_5deg_no_echo_pct | 0 |
| target_points | 279 |

## 그림

![ex6test4_angle_range.png](ex6test4_angle_range.png)
