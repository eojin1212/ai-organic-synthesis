# 통합 검증 이력 및 제출 준비 현황 · 2026-12-18

## 이번 정비

- [이식성](portability_check.md) · [개별 변경 전후 해시](script_path_changes.csv) · [공개 전 검사](github_preflight_check.md) · [공개 후보 인벤토리](project_inventory.csv)
- [보고서 자료 점검](report_reproduction_precheck.md) · [그림 및 표](report_asset_manifest.csv) · [원본/사본 대응](evidence_map.csv) · [요구사항](assignment_requirements_checklist.csv) · [하네스](harness_environment_survey.md)
- 정비 전 269개 파일 기준 SHA-256을 로컬 보관했다. 기존 results 178개, logs 28개, references 31개 및 SKILL.md 1개는 변경 전후 238/238 일치. 기존 이미지·캡션도 보존했다. 기존 생성 로그는 [여기](../logs/submission_preparation.log), 후속 기록은 [별도 파일](../logs/submission_preparation_portability.log)이다.
- 본문 그림 10개, 표 8개 및 보충자료 등록. 복합 그림은 FIG-6, FIG-7, SUP-F6. 기술 재생성·레이아웃 검증은 하지 않았다. 원본 캡션의 ‘12장’은 전체 풀이다. 패널에 쓰인 서로 다른 원본은 9개다.
- 현재 정적 검사 범위는 경로·자료·보존 및 일부 오프라인 분석 비교다. 최종 스킬, Solar 보고서, 실제 하네스 비교, GitHub 제출은 미완료다.

## 이전 17:25 통합 검증과의 차이

기존 254개(10.21 MiB)는 validation 폴더 제외 시점 수치다. 당시 검증 산출물 9개와 이후 복합 그림 관련 6개를 포함하면 인계 시 269개다. 기존 목록 254개 중 프로젝트 검증 로그만 당시와 달랐다. 교수 예시는 실제 31개였다. 기존 문서·코드·목록 원본은 `.local-history/before-portability/`에 로컬 보관했다. 현재 목록은 공개 후보 기준이라 이전 집계와 직접 비교하지 않는다.

[기존 교차 판정](cross_model_consistency.csv)은 **과거** C01~C08의 8개 PASS를 인용한다. 당시 C04는 상수였으며 C07/08은 기존 검증표의 판정에 의존했다. 독립 자동검증 8건으로 해석하지 않는다. 현재 C04 코드는 구조표와 번호표 대조로 수정했다. 기존 CSV의 근거 경로만 현행 공개 사본에 맞추고 scope를 붙였다. 별도 [실행 요약](model_execution_summary.csv)도 근거 경로를 정리했다. 기존 분석 결론은 [통합 메모](integrated_analysis.md) 참조.

## 해석 범위

AiZynthFinder/​SynthEx의 2단계 일치는 계산상 일치다. SynthEx의 내부 확장은 독립 검증이 아니며 전략 2의 HTTP 400 review_failed를 유지한다. ASKCOS의 충돌 조건 및 Parrot의 누락은 실제 권장 조건이 아니다. 수율 표 네 행의 False는 유효 수율 미산정 뜻이다. MOPAC PM7과 Discovery Studio의 단일 배좌는 입체 선택성·SASA·활성화에너지 검증이 아니다. [EPI 출처](episuite_ui_reference_notes.md)는 DB 수록값과 직접 측정을 구분한다.
