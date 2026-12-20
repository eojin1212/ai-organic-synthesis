# 아홉 도구 요약과 표 1(TAB-8) 정합성 기준

표 1(TAB-8)은 아홉 도구의 분석 목적·핵심 결과·주요 한계를 한눈에 요약하는 정성 중심 표다. 상세 수치 일람은 자동 표 2~6에 위임하며, 표 1과 본문 사이에서 아래 핵심 사실이 일관되어야 한다.

- **AiZynthFinder**: Run 1(`{{az1.routes}}`경로/`{{az1.solved}}`해결) 대 Run 2(`{{az2.routes}}`경로/`{{az2.solved}}`해결), 에피클로로히드린 경유 2단계 경로(`{{az.score}}`) 선정. 반복 상한·재고 동시 변경, 선정 템플릿 미분류(Unrecognized).
- **SynthEx**: 전략 1 Critic 검토 `{{sx1.status}}`·Analyst `{{sx1.verdict}}`(`{{sx1.rating}}`); 전략 2는 10번째 호출 `{{sx2.http}}`로 **Critic 검토 실패(`{{sx2.status}}`)** 후 유지된 경로에 대해 **Analyst 평가 완료(`{{sx2.verdict}}`, `{{sx2.rating}}`)**. 말단 확장은 내장 AiZynthFinder 의존.
- **ASKCOS**: S1·S2 각 상위 3조합과 반응 온도 예측. S1 1순위 물–NaH 발열·수소 위험, 1·2순위 DMF–NaH 열위험 검토 필요.
- **Parrot**: S1 상위 3후보 용매 단독(물·아세톤·DMF, 염기 부재), S2 알코올 용매(IPA·MeOH·tert-뷰탄올). 이번 실행 설정(`use_temperature=false`)상 온도 미예측.
- **Yield-BERT**: **Buchwald–Hartwig HTE** 미세조정 회귀 모델(자체 OOD 판정기 없음), 본 연구 적용성 평가상 S1·S2 OOD 진단 전용(적용 불가).
- **DRFP+RF**: **AstraZeneca ELN C–N 커플링** 학습 회귀 모델(자체 OOD 판정기 없음), 본 연구 적용성 평가상 S1·S2 OOD 진단 전용(적용 불가). Yield-BERT와 학습군이 다름.
- **MOPAC PM7**: 다섯 물질 모두 SCF 수렴·정상 종료, 네 분자 **Eigenvector Following(EF)** 충족 및 **프로프라놀롤 L-BFGS Herbert 기준 충족**(`{{pm.propranolol.gradient}}`; 기존 파서 플래그 누락과 구분). 키랄 3종은 단일 R형 기상 배좌 계산(라세미 혼합물 전체 계산 아님).
- **Discovery Studio**: PM7 좌표 기반 `{{ds.count}}`장 정성 시각화(DS02·DS10은 `{{ds.DS02}}`), 중간체 말단 노출·내부 가림 관찰.
- **EPI Suite**: 다섯 물질 예측값·DB 수록값(유추·계산값 포함) 대조, 이소프로필아민 끓는점 격차(`{{epi.isopropylamine.bp.cas}}` 대 `{{epi.isopropylamine.bp.db}}`) 및 환경거동 참고 지표 확보.

검증 자료: validation/model_execution_summary.csv, validation/yield_split_audit.json, validation/ds_visual_audit.json.
