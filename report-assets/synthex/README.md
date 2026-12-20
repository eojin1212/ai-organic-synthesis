# SynthEx 합성 전략 비교 자료

- [두 전략의 비교](strategy_comparison.png) · [벡터](strategy_comparison.svg): 공통 에폭시화 뒤의 두 조립 순서를 비교한다. 맨 위의 공통 반응도 내부 AiZynthFinder 확장에 속한다. 핵심 단계 번호는 전략별 정방향 순서다.
- [전략 2 전체 구조](strategy_2_expanded.png) · [벡터](strategy_2_expanded.svg): 앞의 두 반응은 내부 AiZynthFinder, 마지막 반응은 SynthEx가 제안한 경로다. 주요 반응물과 목표 생성물 중심으로 표시했으며 실험 결과가 아니다.
- 출처: [저장된 접합 경로](../../results/propranolol/raw/synthex_run/stitched_routes.json)의 `strategic_tree`, `stitched_tree`와 [원본 전략](../../results/propranolol/raw/synthex_run/routes.json). [화학적 대조](../../skill/synthesis-report/references/synthex-chemistry.md)와 [검산 기록](verification.json)에 근거와 범위를 정리했다.
- 제작: 프로젝트 루트에서 `skill/synthesis-report/scripts/draw_synthex.py`의 `svg`(RDKit·Pillow), `png`(PyMuPDF·Pillow) 순으로 도식화했다. 원자 기호와 결합은 동일 배율이며 맑은 고딕 기준이다. `paths_to_C8`은 원자 맵 최단 경로로서 가정한 폐환의 크기 검산에 사용했다. 생성물이나 확률을 예측한 자료가 아니다. 보고서 작성 시 저장된 PNG를 사용한다.
