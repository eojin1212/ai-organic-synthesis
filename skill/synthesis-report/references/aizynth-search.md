# 연구 방법 마무리와 AiZynthFinder 탐색 비교 · Solar Pro 4 작성용 근거

01의 방법 마무리, 탐색 비교, 경로 점수와 후보 선정에 적용한다. 아래는 근거 색인이며 본문에 복사할 문안이 아니다. `raw/`와 `tables/`는 각각 `results/propranolol/` 아래의 폴더다.

## 연구 방법 마무리

- 실제 수행한 절차와 관찰 결과는 과거형으로, 일반적인 과학적 사실과 모델의 작동 원리는 필요에 따라 현재형으로 쓴다. ‘그대로 사용한다’, ‘CSV에 연결하며’, ‘구분해 사용한다’ 같은 지시문 대신 분석한 자료와 비교 기준을 구체화한다.
- 표 아래 도구 목록을 되풀이하지 않는다. 필요한 경우에만 연구에서 어떤 기준으로 경로를 비교했는지 한 문장으로 연결한다. `TAB-8`, `evidence_raw`, 파일 관리 지침은 노출하지 않는다. 보고서 작성 단계의 API 호출·가중치 다운로드·설치 여부는 방법에서 빼고, 필요할 때만 재현성 절에서 실제 확인 범위로 한정한다. 과거 모델 실행과 보고서 작성은 구별한다.

## 최초 등장 시 설명할 개념

- USPTO는 미국 특허상표청이다. 여기서 USPTO 반응 데이터는 미국 특허에서 추출한 화학 반응 기록을 뜻한다. 반응 템플릿은 반응 중심 부근의 구조·결합 변화 양상을 일반화한 규칙이다. 이번 탐색은 두 실행 모두 USPTO 기반 확장·필터 정책을 사용했다. 설정 파일에 있는 다른 정책을 실제 선택한 것으로 간주하지 않는다.
- 몬테카를로 트리 탐색(MCTS)은 후보 가지를 탐색하면서 평가 결과를 다음 가지 선택에 반영하는 반복 탐색법이다. 목표 분자에서 시작해 확장 정책이 제안한 템플릿을 역방향으로 적용하고, 필터로 후보를 거르며 재고에 없는 전구체를 더 탐색하는 관계를 간결히 설명한다.
- ZINC 재고는 출발물질로 인정할 화합물을 판정하는 ZINC 유래 목록이다. 탐색 가지 끝의 모든 전구체가 선택한 재고 기준을 충족하면 해결로 판정한다. 등록 여부가 실제 구매 가능성을 보장하지 않는다는 한계는 이 정의와 함께 본문에서 한 번만 설명한다. 표 1이나 뒤 문단에 수량·가격·공급사 설명을 반복하지 않는다.

## 두 실행의 수치 대조용 표 · 본문 자산 아님

| 실행 | 재고 | 반복 상한 | 실제 반복 | 전체 경로 | 해결 경로 | 파일 저장 경로 |
|---|---|---:|---:|---:|---:|---:|
| 첫 번째 | 기본 ZINC | 100 | 100 | 107 | 36 | 25 |
| 두 번째 | 기본 ZINC와 에피클로로히드린 별도 카탈로그 | 300 | 300 | 305 | 76 | 25 |

- 설정: `evidence/raw/aizynth_execution_metadata.json`의 `settings_comparison`과 `raw/aizynth_plain_summary.json`, `raw/aizynth_extended_summary.json`의 `limits.iteration_limit`, `selected_stocks`를 대조한다. 실제 반복은 `statistics.profiling.iterations`다. 두 실행 모두 설정한 상한과 일치했으므로 실측 키 `{{az1.iterations}}`, `{{az2.iterations}}`를 각각 한 번만 쓰고 상한까지 수행했음을 밝힌다(같은 문장에 `반복 상한 100`, `반복 상한을 300으로`처럼 맨정수를 중복 기재하지 않는다). 최초 해결 시점이나 확장 호출 수와 혼동하지 않는다.
- 전체는 탐색 종료 시 자식이 없는 노드 기준의 경로 수(`statistics.number_of_routes`), 해결은 그중 재고 기준을 충족한 수(`statistics.number_of_solved_routes`)다. 화학적으로 고유한 합성법 수나 실험 성공 건수로 해석하지 않는다. 파일 저장 수(`exported_route_count`)는 후처리로 저장한 경로 배열의 길이다. ‘내보내기되었다’ 대신 파일에 저장한 경로 수로 명시한다. 두 실행의 키는 각각 `{{az1.routes}}`, `{{az1.solved}}`, `{{az1.exported}}` 및 `{{az2.routes}}`, `{{az2.solved}}`, `{{az2.exported}}`다.
- 분량: 위 수치는 실행별로 같은 순서의 짧은 서술 한 번으로 제시한다. 두 실행 전용 비교표는 현재 등록 자산에 없다. 후보 비교표나 도구 간 비교표의 ID를 전용하지 않는다. 추후 정식 등록하여 23쪽 안에서 표가 서술을 대체할 경우에만 해당 수치를 표에 한 번 배치한다.

## 기본 재고에서 끝낼 수 없었던 범위

- `evidence/raw/aizynth_execution_metadata.json`의 `stock_check`에서 에피클로로히드린(`ClCC1CO1`)은 기본 ZINC에 없었다. `raw/aizynth_catalog_stock.json`은 원래 ZINC 파일을 바꾸지 않고 별도 카탈로그를 보충한 기록이다.
- 저장 배열의 첫 항목을 1로 세면 `raw/aizynth_plain_routes.json`의 7번째 경로와 `raw/aizynth_extended_routes.json`의 3번째 경로에 같은 글리시딜 에터 중간체가 있다. 전자는 에피클로로히드린의 `in_stock=false`로 그 지점에서 두 단계 경로를 해결로 판정할 수 없었지만, 해당 가지를 더 확장해 재고 기준을 충족했다. 후자는 `in_stock=true`로 거기서 끝났다. 첫 실행에서 에피클로로히드린을 경유하는 모든 경로가 미해결이었다고 일반화하지 않는다. 배열 위치는 내부 대조용이다.
- 위의 특정 재고 판정과 전체 경로 수 차이의 원인을 구별한다. 반복 상한과 재고 조건을 동시에 바꿔 두 요인의 개별 효과는 분리 검증하지 못했다.

## 경로 점수와 단계별 정책 확률

- **최고점**: `raw/aizynth_plain_summary.json`과 `raw/aizynth_extended_summary.json`의 `statistics.top_score`는 모두 0.9976287063411217이다. 실행별 키는 `{{az1.top}}`, `{{az2.top}}`(0.997629). 각 파일의 `route_summaries`와 대응하는 `*_routes.json`에서 첫 실행 1번, 두 번째 실행 1·2번은 각각 반응 하나로 끝나는 경로다. 두 번째 실행의 두 경로는 공동 최고점이다. ‘한 단계로 완결되는 경로’와 ‘두 단계 경로에서 첫 번째로 수행하는 반응(S1)’을 구별한다.
- **선정 경로**: `raw/aizynth_extended_routes.json`의 세 번째 항목(배열 인덱스 2)은 `raw/aizynth_selected_route.json`과 동일하다. `scores["state score"]`는 0.994039853898894, 본문은 `{{az.score}}`(0.994040). 두 번째 실행의 저장 목록 3~11번은 동점이다. `{{az.rank}}`는 단일 단계까지 포함한 실행 내 정렬 목록의 순번이다. ‘3위’는 이 순번을 가리키며, 세 번째로 높은 서로 다른 점수나 모든 탐색 노드의 고유 순위를 뜻하지 않는다.
- **평가 기준**: 상태 점수는 현재 전구체 집합에 대한 평가다. 이 실행에서는 경로를 정렬할 때도 그 경로가 도달한 상태의 점수를 사용했다. `evidence/raw/aizynth_execution_metadata.json`의 `versions`·`config_content`, `skill/synthesis-report/scripts/run_aizynth_propranolol.py`의 `run_single_experiment` 확인: 4.4.1, USPTO 확장·필터, 별도 평가 함수 지정 없이 `build_routes()` 호출. 공식 기본 설정만으로 추정하지 말고 실제 JSON의 점수 이름과 값도 확인한다.
- **산식(근거 확인용)**: `S = 0.95 f + 0.05 / (1 + exp(d − 4))`. `f`는 말단 전구체 중 해당 실행의 재고 기준을 충족하는 비율, `d`는 목표에서 가장 먼 말단까지의 반응 깊이다. 분기 경로에서는 반응 총수와 다를 수 있다. 위 두 점수는 같은 척도이며 양쪽 모두 `f=1`이다. `d=1`과 `d=2`의 차이로 점수가 달라진다. 단계별 정책 확률을 합산하거나 곱한 값이 아니다. 재고 설정이 다른 실행 간 점수만으로 방법의 우열을 판단하지 않는다.
- **정책 확률**: 각 역합성 대상 분자에 대해 USPTO 확장 정책이 해당 변환 템플릿에 부여한 사전 확률이다. `raw/aizynth_selected_route.json`의 역합성 트리는 목표에서 시작하므로 `raw/route_reactions.json`의 `steps[].forward_step`과 대조해 정방향으로 읽는다. 중간체를 분해하는 템플릿은 정방향 S1(0.8419), 목표를 분해하는 템플릿은 S2(0.3531)에 대응한다. 서로 다른 분자에서 얻은 값이며, 템플릿 순번과 경로 순번도 별개다. 경로 점수와 정책 확률 모두 실험 성공 가능성이나 생성물의 실험 수율을 측정한 값이 아니다.

## 후보 1의 선정 기록과 후속 확인

- **이름**: 본문·후보 비교표·그림 참조에서 ‘후보 1’은 공통으로 두 번째 실행의 `Route #3`을 가리킨다. 최초 언급에 실행·`{{az.rank}}`·`{{az.steps}}`를 연결한다. `tables/aizynth_multistep_candidates.csv`는 두 실행의 대표 다단계 경로를 모아 별도 번호를 붙였다. `tables/aizynth_all_2plus_routes_run2.csv`에서 첫 데이터 행에 해당하지만 전체 목록에는 한 단계 경로 둘이 앞선다.
- **선정 당시 기록**: `skill/synthesis-report/scripts/analyze_aizynth_routes.py`의 `candidates_spec`, `find_route_by_signature`, `selected_route_dict`는 두 번째 실행에서 단계 수와 지정 물질이 맞는 대표 경로를 찾아 추천 후보 1로 지정했다. `results/propranolol/step_notes.md` §2가 밝힌 이유는 알려진 합성 틀, 단순한 두 단계 구성, 비교 후보 중 두 단계 모두에 대한 상대적인 정책 지지다. 한 단계인 공동 최고점 경로들은 이 다단계 비교 범위에 속하지 않는다. 정책 확률 임계값이나 가중 종합점수로 자동 선발했다는 기록은 없다.
- **대조 범위**: 선정 경로의 말단은 1-나프톨·이소프로필아민(기본 ZINC)과 에피클로로히드린(보충 카탈로그)으로 모두 재고 기준을 충족했다. 1-나프틸 글리시딜 에터는 중간체다. 후보 2~5도 상태 점수는 같지만 일부 단계의 정책 확률이 상대적으로 낮고, 후보 6은 에피클로로히드린까지 추가 탐색한 더 긴 경로다. 재고 충족은 해결 조건이지 후보 1만의 우위가 아니다. 정책 지지를 반응의 화학적 우수성·안전성·산업 표준의 증거로 확대하지 않는다.
- **사후 확인**: 후속 조건·수율 적용성 분석은 선정 경로의 활용 결과다. 알려진 경로에 대한 문헌 근거가 필요하면 [배경의 공개특허](background.md)를 참고하되 선정 당시 문헌으로 평가했다고 소급하지 않는다. 교수 예시 대조는 로컬 사후 비교로만 관리하며 재생성 입력이나 실험적 검증 근거로 삼지 않는다.
- **분량·표식**: 그림 2 외부 캡션에서 AiZynthFinder 기반 선정 경로라는 점을 분명히 한다. 본문에 정책 확률이 특정 분자에 대해 확장 정책이 반응 템플릿에 부여하는 사전 확률이라는 설명을 유지한다. 그림의 상태 점수 0.994040은 본문 `{{az.score}}`와 같다. [후보 비교 기준](candidates.md)에 따라 TAB-1을 쓰고, 다른 후보에 선정 점수를 재사용하지 않는다. 후보 CSV의 `figure_file`은 과거 그림이므로 본문은 현행 자산 목록을 따른다.
- **선택 수치**: 재고 가중치 `{{az.stock_weight}}`, 깊이 가중치 `{{az.depth_weight}}`, 깊이 변환의 중심 `{{az.depth_center}}`(탐색 깊이 상한과 구별), 정방향 단계에 대응하는 `{{az.S1.policy}}`·`{{az.S2.policy}}`. 두 번째 실행의 저장 경로만 대상으로 원점수가 최고점인 수 `{{az2.top_ties}}`, 선정 경로와 같은 점수인 수 `{{az2.selected_ties}}`는 기준 경로 자체도 포함한다. [검산 기준](route-metrics.json)과 정방향 경로 JSON을 사용하며 계수·동점 수·확률을 본문에 일괄 나열하지 않는다.

## 확인한 공식 근거

재생성 시 외부 접속 없이 위 확인 범위를 활용한다. 아래는 공식 문서와 버전별 구현의 출처다.

- AiZynthFinder 4.4.1 공식 문서: [탐색 원리·USPTO·ZINC](https://molecularai.github.io/aizynthfinder/), [재고 조회](https://molecularai.github.io/aizynthfinder/stocks.html), [반복 상한 설정](https://molecularai.github.io/aizynthfinder/configuration.html).
- MolecularAI v4.4.1 구현: [반복 계수](https://github.com/MolecularAI/aizynthfinder/blob/v4.4.1/aizynthfinder/search/mcts/search.py), [해결 상태](https://github.com/MolecularAI/aizynthfinder/blob/v4.4.1/aizynthfinder/search/mcts/state.py), [MCTS 경로 집계](https://github.com/MolecularAI/aizynthfinder/blob/v4.4.1/aizynthfinder/analysis/tree_analysis.py).
- [채점 개요](https://molecularai.github.io/aizynthfinder/scoring.html) 및 v4.4.1 [기본 보상](https://github.com/MolecularAI/aizynthfinder/blob/v4.4.1/aizynthfinder/context/config.py#L40), [경로 평가 함수 선택](https://github.com/MolecularAI/aizynthfinder/blob/v4.4.1/aizynthfinder/aizynthfinder.py#L307-L315), [StateScorer](https://github.com/MolecularAI/aizynthfinder/blob/v4.4.1/aizynthfinder/context/scoring/scorers.py#L115-L144), [재고 비율](https://github.com/MolecularAI/aizynthfinder/blob/v4.4.1/aizynthfinder/context/scoring/scorers_mols.py#L36-L57), [최대 깊이](https://github.com/MolecularAI/aizynthfinder/blob/v4.4.1/aizynthfinder/context/scoring/scorers_reactions.py#L30-L45), [깊이 변환](https://github.com/MolecularAI/aizynthfinder/blob/v4.4.1/aizynthfinder/context/scoring/scorers_base.py#L53), [정책 확률 저장](https://github.com/MolecularAI/aizynthfinder/blob/v4.4.1/aizynthfinder/context/policy/expansion_strategies.py#L333-L345).
