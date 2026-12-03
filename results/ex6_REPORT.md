# Ex6 빔폭·표적 형태 분석

- 유효 ex6 run: 0
- 빔 모델: 모델 적합 자료 부족(n=0)
- 분석에 사용한 β: 40° (temporary)

## 가설 판정

- H2(넓고 일정한 빔폭): 불확실(자료 부족)
- H3(표적 형태 구분): 불확실(자료 부족)
- 평판 회전 비교: 회전 비교 자료 부족
- 형태 결론: 형태 판정 자료가 아직 없습니다.
- 모델 해석에는 헤드 스틱-슬립에 따른 각도 약 ±2.4°가 섞일 수 있습니다.

## 보정 적용

- ex5 재해석 행: 20; M1은 구간 중심을 방향으로 사용하고, M2는 양쪽 경계를 β/2=20°씩 자릅니다.
- 대칭적으로 β/2를 자르면 호 중심은 변하지 않으므로, ex5 방향 오차의 전후 차이는 0°이고 폭 추정만 바뀝니다.
- ex4 거리별 검출 경계 비교: 1개 조건.

## 산출물

- `ex6/runs.csv`: run별 수치와 개별 점
- `ex6/condition_summary.csv`: 반복 mean±SD의 원자료
- `ex6/beam_model.csv`, `beam_model.png`: W=β+bφ 적합
- `ex6/placement_variability.csv`: 배치 반복 변동
- `ex6/shape_comparison.csv`, `plate_rotation.csv`: 형태·회전 비교
- `ex6/ex5_beta_reinterpretation.csv`, `ex4_beta_consistency.csv`: 기존 실험 재해석

모든 n은 firmware #RUN completion=ok이고 #FAULT가 없는 run 수입니다. 손상된 데이터 행은 제외했습니다.
