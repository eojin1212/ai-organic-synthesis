# SynthEx 0.1.0 | 실행 결과와 Critic·Analyst 평가 구분

SynthEx는 LLM(`gemini-3.1-pro-preview`, AIMy/FactChat 게이트웨이) 다중 에이전트 파이프라인으로 Strategist(전략 수립) → Proposer(핵심 경로 제안) → Critic·Editor(정방향 검토·수정) → Analyst(10점 척도 정성 평가) → Stitcher(내장 AiZynthFinder 말단 접합) 순으로 작동한다. 이번 실행은 호출 상한 `{{sx.limit}}`회 중 `{{sx.calls}}`회 시도·`{{sx.ok_calls}}`회 성공(`{{sx.seconds}}`)으로 다섯 파이프라인 단계를 완료하였다.

- **전략 1**: 핵심 `{{sx1.steps}}`단계(접합 후 `{{sx1.expanded}}`단계), Critic 검토 `{{sx1.status}}`(수정 불필요), Analyst 등급 `{{sx1.verdict}}`(종합 `{{sx1.rating}}`, 타당성 `{{sx1.feasibility}}`, 친환경성 `{{sx1.green}}`).
- **전략 2**: 핵심 `{{sx2.steps}}`단계(접합 후 `{{sx2.expanded}}`단계). Editor 후속 턴에 해당하는 `{{sx2.error_call}}`번째 호출에서 `{{sx2.http}}` 오류가 발생해 **Critic 검토가 실패(`{{sx2.status}}`, 최종 비평 null)**하였다. 그러나 Proposer의 최초 1단계 경로가 유지된 채 **후속 Analyst 평가와 Stitcher 확장은 정상 완료**되어 `{{sx2.verdict}}`(종합 `{{sx2.rating}}`, 타당성 `{{sx2.feasibility}}`, 친환경성 `{{sx2.green}}`) 판정을 받았다. Critic 검토 실패라는 기술적 오류와 유지된 경로에 대한 Analyst의 화학적 평가 완료는 서로 다른 단계의 기록이며, 저장된 실행 로그만으로 두 사건 사이의 직접적 인과관계를 단정할 수 없다.

세 점수(종합·타당성·친환경성)는 언어 모델의 10점 척도 정성 평가로 AiZynthFinder 상태 점수나 실험 수율과 평가 목적·척도가 다르지만, 두 전략의 큰 점수 격차(`{{sx1.rating}}` 대 `{{sx2.rating}}`)는 결합 형성 순서가 갖는 합성 타당성 차이를 뚜렷이 반영한다.

근거: evidence/raw/synthex_execution_metadata.json, results/propranolol/tables/synthex_routes_summary.csv, results/propranolol/raw/synthex_run/analyses.json. 공식 저장소: https://github.com/schwallergroup/synthex/tree/e4ff392ef0e9bdd58799922444901d6e76e5e6fd
