# AiZynthFinder 4.4.1 | 탐색 비교, 재고 보충 및 경로 선정 근거

## 두 실행의 결과와 재고 보충의 의미

AiZynthFinder는 목표 분자에서 USPTO 특허 반응 템플릿을 역방향으로 적용하는 확장 정책과 필터 정책을 결합한 MCTS 탐색 엔진으로, 말단 전구체가 모두 재고 목록에 포함되면 해결로 판정한다.

- **Run 1**(기본 ZINC 재고, 반복 상한 `{{az1.iterations}}`): `{{az1.routes}}`개 경로 탐색, `{{az1.solved}}`개 해결, `{{az1.exported}}`개 저장(`{{az1.seconds}}`).
- **Run 2**(ZINC + 에피클로로히드린 보충 카탈로그, 반복 상한 `{{az2.iterations}}`): `{{az2.routes}}`개 경로 탐색, `{{az2.solved}}`개 해결, `{{az2.exported}}`개 저장(`{{az2.seconds}}`), 최고 상태 점수 `{{az2.top}}`.

반복 상한과 재고 조건을 동시에 변경해 두 요인의 개별 효과를 수치로 분리할 수는 없으나, 경로 구조 대조로 재고 보충의 핵심 역할을 확인할 수 있다. 산업적 핵심 출발물질인 에피클로로히드린이 기본 ZINC에 없어 Run 1에서는 글리시딜 에터 가지(후보 6)가 알릴 클로라이드와 mCPBA의 에폭시화까지 거슬러 올라간 3단계 경로(`{{cand.6.score}}`)로만 해결되었다. 반면 Run 2에서 에피클로로히드린을 보충하자 동일한 가지가 즉시 말단 조건을 충족해 2단계 경로(저장 순번 `{{az.rank}}`, 상태 점수 `{{az.score}}`)로 단축·해결되었다. 이는 템플릿 기반 역합성에서 출발물질 재고 정의가 경로 깊이와 우선순위를 직접 좌우함을 보여 준다.

## 상태 점수와 정책 확률의 의미 및 선정 이유

상태 점수는 말단 재고 충족 비율과 반응 깊이를 결합한 지표(`S = 0.95 f + 0.05 / (1 + exp(d − 4))`)다. 해결 경로(f = 1)에서는 깊이가 같으면 점수가 동일해져, Run 2에서 1단계 해결 경로 두 건이 `{{az2.top}}`으로 공동 1·2위, 2단계 해결 경로 아홉 건이 `{{az.score}}`으로 동점을 이루고 3단계인 후보 6은 `{{cand.6.score}}`으로 낮아진다. 따라서 저장 순번 `{{az.rank}}`는 2단계 동점군 아홉 개 가운데 첫 항목이라는 뜻이며, 깊이 점수만으로는 같은 단계 수 후보 간의 화학적 우열을 가를 수 없다.

반면 확장 정책 확률은 USPTO 학습 자료에 기반한 역방향 템플릿 모델의 사전 선택 확률이며, 실제 문헌 전례의 확보 정도나 실험 성공 가능성을 직접 뜻하지 않는다. 선정 경로의 S1 정책 확률(`{{az.S1.policy}}`)과 S2 정책 확률(`{{az.S2.policy}}`)은 다른 2단계 후보들(한 단계의 정책 확률이 극히 낮음)에 비해 두 단계 모두 상대적으로 높은 템플릿 정책 지지를 보인다. 선정 경로(후보 1)는 ① 공개 특허 CN113511979A의 알려진 산업 합성 틀과의 일치, ② 2단계의 간결한 구성, ③ 두 단계 모두 높은 템플릿 정책 지지, ④ 과산화물 산화제(mCPBA)·이중 치환 위험 디할로프로판올·불안정 아미노클로로히드린 회피라는 화학적 타당성에 근거해 채택되었다.

근거: evidence/raw/aizynth_execution_metadata.json, results/propranolol/raw/aizynth_plain_summary.json 및 aizynth_extended_summary.json, aizynth_selected_route.json, results/propranolol/tables/aizynth_multistep_candidates.csv.
구현: https://github.com/MolecularAI/aizynthfinder/blob/v4.4.1/aizynthfinder/context/scoring/scorers.py#L115-L144
