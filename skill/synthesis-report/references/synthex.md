# SynthEx: 01 작성용 근거 및 재현성 기록

Solar가 원고를 작성할 때 확인할 자료다. 아래 경로는 프로젝트 루트 기준이며 `run/`은 `results/propranolol/raw/synthex_run/`을 줄인 표기다. 실행 당시 결과와 이번 소스 대조를 구분한다.

경로 단계 대응, 원문 중 고리 이름의 오류, 그림 3과 역합성 종합 해석은 [전략별 화학 검산](synthex-chemistry.md)을 적용한다. `risks`와 요약표 `main_risks`는 모델 발언의 기록이다.

## 본문에 남길 정보

- 작동 원리는 2~3문장 이내로, 목표 구조에서 결합을 거슬러 전구체를 찾는 과정 → 필요한 경우에만 수정 → 남은 경로의 평가와 별도 재고 보완 순으로 설명한다. 구성 요소 영문명과 로그를 줄줄이 나열하지 않는다.
- 전략별로 검토 결과와 Analyst 평가를 연결한다. `{{sx1.status}}`·`{{sx2.status}}`·`{{sx2.http}}`는 해당 결과 옆에 한 번만, 등급은 `{{sx1.verdict}}`·`{{sx2.verdict}}`, 종합은 `{{sx1.rating}}`·`{{sx2.rating}}`. 타당성은 `{{sx1.feasibility}}`·`{{sx2.feasibility}}`, 친환경성은 `{{sx1.green}}`·`{{sx2.green}}`. 필요시 두 전략의 세 점수를 같은 순서로 압축한다. 표와 본문에 중복 기재하지 않는다. 전략층 단계는 `sx1.steps`·`sx2.steps`로 구분한다.
- 전략 2의 검토 중단과 최초 경로에 대한 후속 평가·확장을 한 곳에서만 다룬다. 오류와 낮은 평가 사이의 인과를 부여하지 않는다. 위험은 모델이 제시한 가능성으로 귀속한다. ‘정확히 판정’, ‘합성 불가능 입증’, ‘전문가 검증’ 등은 근거가 없다.
- 지시문 대신 척도의 차이를 설명한다. AiZynthFinder 상태 점수의 근거는 말단 재고 충족 비율과 최대 깊이, Analyst 점수의 근거는 텍스트로 제시된 다면적 평가 기준이다. 두 척도에 공통된 확률 보정이나 실험 기준이 없다. 세부 설정·버전·시간·호출 내역은 아래 재현성 기록 및 실행 요약에 남긴다. 내부 키·설정·인증 정보는 본문에 노출하지 않는다.

## 소스 대조: 역할과 흐름

[공식 README와 코드](https://github.com/schwallergroup/synthex/tree/e4ff392ef0e9bdd58799922444901d6e76e5e6fd) 기준. 아래 코드 경로는 해당 리비전 `src/synthex/` 기준이다. README의 역할 구분 및 전략층 탐색 비유보다 실제 `pipeline.py`의 호출과 산출물이 우선한다.

1. **Strategist**는 `agents/strategy_generator.py`의 `StrategyGenerator`. 목표 SMILES와 선택적 제약에서 핵심 절단 방향이 다른 전략 텍스트를 요청한다. 이 실행은 추가 제약 없이 `run/strategies.json`에 전략 두 개를 저장했다.
2. **Proposer**는 `agents/route_builder.py`의 `RouteBuilder`. 각 전략에서 원자 번호가 부여된 목표와 현재 경로를 바탕으로 한 단계씩 제안한다. 형식·구조 적용 검사 실패 시 설정 범위 안에서 재제안하고 종료 신호 또는 단계 한도에서 멈춘다. 두 경로 모두 `model_finished`. 전략층 자체에서 MCTS 방문 횟수나 점수 역전파를 수행했다고 쓰지 않는다.
3. **ReactionJSON**은 에이전트가 아니라 한 반응의 구조 편집 명세다. `reactionjson/executor.py:execute_ops`는 원자 맵 번호를 매 연산 시점의 인덱스로 찾아 RDKit 분자에 순서대로 적용한다. `run/routes.json`의 `route.steps[].operations`에는 결합 절단·추가, 명시적 수소 수 설정, 원자단 추가가 있다. 결합 차수 변경도 구현돼 있으나 이번 저장 연산과 구별한다. RouteJSON은 목표·단계·설명·조건과 연산을 연결한다. 역합성 편집 방향은 합성 진행 방향과 반대이며 구조 적용 성공은 반응 메커니즘·원자수지 완결·실험 성립의 증거가 아니다.
4. **Critic**은 `agents/critic.py`에서 렌더링된 경로와 계산된 원자·입체 대응 정보를 받아 정방향 반응의 문제를 LLM으로 검토한다. `prompts/critic_v1.py`의 `is_satisfactory`는 진행을 막는 지적이 없다는 판단으로 선택적 제안은 허용한다. `agents/models.py:is_resolved`는 지적 목록이 비면 참, 그렇지 않으면 만족 플래그가 참이고 차단 지적이 없어야 참이다. `status=ok`는 검토 처리 상태이며 이 플래그와 다르다.
5. **Editor**는 미해결인 경우에만 도구로 후보 경로를 편집·제출한다. `agents/editor.py`, `pipeline.py:_review_one_route`에서 편집 결과가 돌아온 뒤에야 회차·경로를 갱신하고 Critic이 다시 본다. 이 실행은 편집 최대 1회, 회차당 최대 8턴이다. 항상 전원이 한 번씩 순서대로 실행되는 구조가 아니다.
6. **Analyst**는 `agents/analyst.py`에서 검토 단계에 남은 경로의 트리·목표·제약을 받아 평가한다. 검토 예외 자체나 확장 뒤의 경로를 채점 입력으로 삼지 않는다.
7. **Stitcher**는 별도 LLM이 아니라 `completion.py:complete_route`의 경로 접합 기능이다. 전략 경로의 미재고 말단을 정규화하고 경로 안의 중복을 묶는다. **내부 AiZynthFinder**(`integrations/aizynthfinder/completion.py`)가 해당 말단별 MCTS에서 얻은 첫 해결 트리를 반환하면 접합 후 전체 말단 재고를 다시 검사한다. ZINC만 재고로, USPTO 확장·필터를 사용했다. 전략층과 확장층의 독립성을 혼동하지 않는다.

`pipeline.py`의 실행 순서는 전략 생성 → 경로 구축 → 경로별 검토 → 평가 → 접합이다. 마지막 두 단계는 시간상 순차 실행됐지만 **둘 다 검토 산출물에서 경로를 읽는다**. 접합은 평가 등급으로 걸러낸 후보만 처리하는 단계가 아니다.

## 저장된 평가 및 해석 한계

- `prompts/analyst_v1.py` §10의 `feasibility_verdict.overall_rating`은 타당성에 대한 다섯 범주(excellent, good, acceptable, poor, infeasible) 중 하나다. 양 끝은 모델이 매우 우수하거나 실행하기 어렵다고 판단한 범주이며 점수 경계값으로 변환한 결과가 아니다.
- 같은 프롬프트의 `route_score`는 앞선 열두 관점에 기초해 각 1~10점 정수(높을수록 양호)와 근거를 요청한다. 종합은 전략·단계 효율·입체 제어·수렴성, 타당성은 시약 접근성·조건·예상 수율·위험, 친환경성은 원자 경제성·예상 E-factor·유해 시약·용매 등을 고려하는 **LLM 정성 평가**다. 정량 환경지표의 실제 계산·입력, 전과정평가나 실측 근거는 확인되지 않는다. 별도로 검산한 이론적 원자 경제성이 이 평가에 입력됐다는 근거도 없다.
- `agents/analyst.py:_parse_analysis`는 JSON 객체 또는 태그별 JSON을 읽는다. `run/analyses.json`의 `details.route_score`에는 세 점수가 별도로 저장되고 `details.feasibility_verdict.overall_rating`과 `feasibility_category`가 일치한다. 코드에 평균·가중합·확률 보정식은 없다. 사후 대조에서 전략 1은 두 세부 점수의 산술평균과 종합이 같지만 전략 2는 평균 2.5와 종합 2가 다르다. 모델 내부 산출 과정은 미확인이다.
- 전략 1: `run/reviewed_routes.json`에서 `ok`, `is_satisfactory=true`, 지적·편집 이력 없음. Analyst `excellent`, 종합 9·타당성 10·친환경성 8. 전략 2: `review_failed`, 최종 비평은 null이고 완료된 편집 이력이 없다. `false`로 대체하지 않는다. Analyst `infeasible`, 종합 2·타당성 1·친환경성 4. 모두 수율·성공 확률·실험적 검증과 다르다.

## 실행 근거와 사후 재구성

- `evidence/raw/synthex_execution_metadata.json`의 `live_execute`와 `evidence/raw/synthex_run/manifest.json`을 사용한다. `evidence/raw/synthex_preflight_check.json`은 별도 `dry_run`이다. Windows `synth_env`, Python 3.12.10, SynthEx 0.1.0, AiZynthFinder 4.4.1, RDKit 2023.09.6. 설정의 provider는 gemini이나 실제 연동은 AIMy/FactChat OpenAI 호환 게이트웨이, 요청·성공 응답 기록의 모델명은 `gemini-3.1-pro-preview`다. 서버 내부 배포판까지 확인한 것은 아니다.
- 매니페스트의 `code_revision`은 위 공식 커밋에 `+dirty`가 붙는다. 현지 설치가 참조하는 작업 트리의 공식본 대비 차이는 `integrations/gemini.py`의 호환 요청·도구·응답 변환, `application.py`의 호환 설정, `artifacts.py`의 UTF-8/LF 저장이다. 프로젝트 `scripts/run_synthex_propranolol.py`는 구성 요소를 직접 조립하고 호출 제한·시간·오류를 기록한다. 일반 `application.py` 생성 경로를 썼다고 단정하지 않는다. 프롬프트 파일 5개의 바이트 해시는 매니페스트와 일치했다. 실행 당시 모든 로컬 변경의 스냅샷은 없다.
- 제한: 전략 2개, 전략당 최대 8단계, 단계별 제안 최대 2회, 클라이언트 `max_attempts=1`, 말단 탐색 최대 깊이 6·반복 100·60초·첫 해결 우선. 전부 설정값이다. `pipeline.run` 계측은 286.0854초(약 4분 46초). `BoundedLLMClient`는 호출 전 집계해 상한 20회 중 12회 시도, `pipeline.py`의 사용량 집계는 응답 후 증가해 11회 성공이다. 실제 HTTP 전송·과금 건수와 동일시하지 않는다. 로그에 성공 및 오류 없음이 기록된 **전체 실행**에 대해 래퍼는 0을 반환하도록 구현됐다. OS 종료 코드 자체를 저장한 별도 기록은 확인되지 않았다.
- **직접 기록:** 9번째 응답의 `tool_calls_count=1`, 10번째 호출의 `BadRequestError` / `Error code: 400`이 전략 2 검토 예외와 일치한다. 11·12번째 호출은 성공했다. **코드 기반 해석:** 도구를 이용하는 Editor의 후속 턴과 부합한다. 호출별 에이전트명·도구명·실행 결과·오류의 정확한 원인은 확인되지 않는다. HTTP 400을 화학적 실패로 해석하지 않는다.
- `run/routes.json`의 최초 `route`, `run/reviewed_routes.json`의 `route`, `run/stitched_routes.json`의 `strategic_route`가 각 전략에서 동일하다. 전략 2의 최초 1단계 경로가 평가 대상이었다. 두 전략 모두 `analyses`와 `stitched_routes` 처리 상태는 `ok`, 각각 미재고 말단 1개가 `solved`, 접합 후 각각 3개 반응과 `is_solved=true`를 기록했다. 이는 재고 기준 충족이다. 검토 단계에 전략 1의 성공이 있어 최소 한 건 성공 조건을 만족했고, 전략 2도 경로가 남아 후속 처리됐다. 매니페스트 `complete`는 다섯 단계 완료를 의미한다.
