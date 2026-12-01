# ex1test4

- 상태: `fault`
- 명령: `MOVE 15`

## 입력 조건

| 항목 | 값 |
|---|---|
| pin_deg | 15 |
| note | 주변 자리 비움 |

## 펌웨어 설정

| 항목 | 값 |
|---|---|
| mode | MOVE |
| PIN_DEG | 15 |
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
| rows | 371 |
| echo_rate_pct | 99.4609 |
| mean_distance_m | 0.550335 |
| gx_bias_dps | -4.84297 |
| gx_noise_dps | 0.0831104 |
| gy_bias_dps | -6.37012 |
| gy_noise_dps | 0.127753 |
| gz_bias_dps | 0.580177 |
| gz_noise_dps | 0.0478219 |
| gravity_g | 0.99732 |
| accel_tilt_deg | 8.18173 |
| imu_to_encoder_sign | -1 |
| final_angle_error_deg | 7.71133 |
| mean_rate_difference_dps | 0.273164 |

## 경고

- 10 values for 11 columns
- Non-numeric value for time: '14401(ms/'
- Line 141: 10 values for 11 columns
- Line 141, time: unit '°/s' differs from header unit 'ms'
- Line 141, time: non-numeric value '8281(ms)<-4.9160'
- Line 141, gz: unit 'g' differs from header unit '°/s'
- Line 141, az: unit 'count' differs from header unit 'g'
- Line 141, N: unit 'µs' differs from header unit 'count'
- Line 141, echo_us: unit '0/1' differs from header unit 'µs'
- Line 141, echo_ok: unit 'cm' differs from header unit '0/1'
- Line 243, time: non-numeric value '14401(ms/'

## 그림

![ex1test4_imu_encoder.png](ex1test4_imu_encoder.png)
![ex1test4_angle_range.png](ex1test4_angle_range.png)
