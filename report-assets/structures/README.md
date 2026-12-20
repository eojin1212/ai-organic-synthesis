# 보고서 그림 1·2의 출처와 생성 기록

보고서 작성에는 이 폴더의 PNG를 사용한다. SVG는 구조 확대용으로, 결합과 원소 기호는 RDKit 경로, 한국어는 텍스트다. 글꼴은 맑은 고딕 기준이다. `results/propranolol/figures/`의 동명 원본과 이 폴더의 네 파일은 `sha256.json`으로 구별한다.

## 구조와 수치 대조

- `results/propranolol/input.json`의 `smiles`와 `raw/route_reactions.json`의 최종 생성물은 동일하다. 각 SVG의 `data-smiles`에 실제 그린 분자 입력을 기록했다. RDKit 2023.09.6으로 전하, 분자식, 몰질량, 미지정 입체중심 및 주석 위치를 확인했다. 점선은 SMARTS로 찾은 아민 질소, 알코올·에터 산소 및 나프탈렌 골격의 상단 원자를 가리킨다.
- `results/propranolol/raw/`의 `aizynth_selected_route.json`을 `analyze_aizynth_routes.py`의 `retro_to_forward_steps`로 정방향 변환하고 `route_reactions.json`과 대조한다. S1 39137(0.8419), S2 11284(0.3531). 상태 점수 `scores["state score"]`는 0.994040이다. `step_verification.json`과 `tables/episuite_input_molecules.csv`는 분자식 및 몰질량 대조 근거다.
- `aizynth_catalog_stock.json`의 에피클로로히드린과 `tables/aizynth_multistep_candidates.csv`의 추천 행, 선정 트리 말단의 `in_stock`을 대조했다. 나프톨·이소프로필아민은 ZINC, 에피클로로히드린은 보충 카탈로그 기준이다. 현재 공급 가능 여부와 무관하다. 반응 유형 표기는 `skill/synthesis-report/references/route-chemistry.md`의 화학적 해석이다.

## 유지관리용 생성 절차

보고서 재생성 시에는 그림을 다시 만들지 않는다. 별도 작업 사본에서 `final-project/` 기준으로 `skill/synthesis-report/scripts/draw_report_structures.py`를 먼저 RDKit·Pillow 환경에서 `svg` 인수로, 다음으로 PyMuPDF·Pillow 환경에서 `png` 인수로 실행했다. 두 번째 단계는 같은 SVG 구조 위에 문자를 넣고 출력 이미지와 해시 목록을 저장한다. `check_report_inputs.py`에서 그림 경로·해시·SVG의 구조 입력·표시값을 원본과 대조한다. 검토 시 17 cm 폭에서 레이아웃과 한글 글꼴을 확인한다.
