# 프로프라놀롤 자유염기의 AI 기반 역합성 경로 분석 및 다중 도구 교차 검증

[검토용 부분 검증·미검증 보고서] 학술적 자동 검증 상태: FAIL (잔여 오류 2건). 본 문서는 최대 수정 횟수 도달 또는 동일 오류 반복으로 자체 수정을 종료한 뒤 검토용으로 조립된 미검증·부분 검증 보고서이며 최종 검증 통과본이 아니다. 미등록 수치·누락된 근거·미해결 표식은 추정하거나 보완하지 않고 원고 상태 그대로 보존했으며, 잔여 오류의 위치·유형·원인 및 과학적 영향 범위는 같은 폴더의 validation_summary.md를 확인한다.

{{target.name=프로프라놀롤}}(Propranolol)은 비선택적 베타 차단제로, 고혈압 관리, 관상동맥 질환에 따른 협심증의 발작 빈도 감소와 운동 내성 개선, 빠른 심실 반응을 동반한 심방세동의 심실박동수 조절, 편두통 예방, 가족성 본태성 떨림 관리 등에 사용된다(미국 NLM DailyMed). 나프탈렌 골격에 아릴 에터 결합과 이소프로필아미노 알코올 측쇄가 결합된 구조는 역합성 경로 탐색과 단계별 조건·수율 분석을 검증하기에 적합하다. 중국 공개특허 CN113511979A에는 1-나프톨과 에피클로로히드린을 출발물질로 하고 이후 이소프로필아민 반응을 거치는 합성 경로가 공개되어 있어, 인공지능이 제안한 출발물질 및 핵심 변환 순서와의 대조가 가능하다.

본 연구는 {{target.name=프로프라놀롤}} 자유염기({{target.cas=525-66-6}}, {{target.formula=C16H21NO2}}, {{target.smiles=CC(C)NCC(O)COc1cccc2ccccc12}}, RDKit 계산 몰질량 {{target.mw=259.349 g/mol}})를 분석 대상으로 한다. 염산염은 임상 제제에서 사용되나, 본 연구에서는 중성 자유염기의 물성을 평가하였다. EPI Suite 계산 몰질량은 {{target.epi_mw=259.351 g/mol}}로 RDKit 값과 근소한 차이를 보인다.

![FIG-1 프로프라놀롤 자유염기 구조. 나프탈렌 골격의 아릴 에터 결합과 이차 알코올·이차 아민이 포함된 측쇄 및 입체중심의 구조적 특징을 나타낸다.](report-assets/structures/propranolol_target.png)

구조상 나프탈렌 골격에 아릴 에터 결합(Ar-O-CH2)이 형성되어 있고, 개환된 아미노알코올 부분에는 이차 알코올과 이차 아민 작용기가 존재한다. 수산기가 결합된 탄소는 서로 다른 두 탄소 사슬과 수소, 수산기가 결합하여 입체중심을 이루나, 입력 SMILES에는 해당 중심의 입체 배정이 명시되어 있지 않아 R/S 배치나 단일 거울상 이성질체 여부를 이 정보만으로 판별할 수 없다.

## 연구 방법

역합성 경로 탐색에는 AiZynthFinder의 템플릿 기반 트리 탐색과 SynthEx의 다중 에이전트 전략 설계를 사용하였다. AiZynthFinder는 목표 분자에서 시작하여 확장 정책이 제안한 반응 템플릿을 역방향으로 적용하고, 필터로 후보를 거르며 ZINC 재고 기준에 없는 전구체를 더 탐색하는 몬테카를로 트리 탐색(MCTS) 방식으로 작동한다. 두 실행 모두 USPTO 기반 확장·필터 정책을 사용하였으며, ZINC 재고는 출발물질로 인정할 화합물을 판정하는 기준 목록으로, 탐색 가지 끝의 모든 전구체가 이 기준을 충족하면 해결로 판정한다. 등록 여부가 실제 구매 가능성을 보장하지는 않는다.

단계별 조건 검토에는 ASKCOS의 반응 컨텍스트 추천기와 Parrot 조건 예측 모델을 사용하였다. ASKCOS는 반응물 쪽 전체와 생성물 쪽 각각의 원자 주변 부분구조를 반경 3의 2048비트 Morgan 지문으로 변환하고, 반응물에서 생성물 방향으로 이어 붙여 반응 지문을 구성한 뒤 빔 탐색으로 성분 조합을 추천한다. Parrot은 반응물과 생성물 SMILES를 각각 정규화하고 BERT 인코더로 문맥을 표현한 뒤 Transformer 디코더가 촉매, 용매, 시약의 고정 슬롯열에 따라 조건 토큰을 순차적으로 예측한다.

수율 모델 적용성 평가에는 Yield-BERT와 DRFP+RF 조합을 사용하였다. Yield-BERT는 반응 문자열에서 문맥을 학습한 사전학습 가중치에 수율 정답으로 미세조정한 회귀 모델이며, DRFP는 양측 원자 중심 부분구조 집합의 대칭차를 {{drfp.bits=2048}}비트 이진 지문으로 변환하고, 이 지문으로 결정트리 {{drfp.trees=1000}}개의 Random Forest 회귀를 수행한다. 두 모델 모두 조건 성분 정보 없이 단계별 반응 SMILES만을 입력으로 사용한다.

전자적 특성 분석에는 MOPAC PM7 반경험적 방법을 적용하였다. PM7은 원자가전자 중심의 NDDO(Neglect of Diatomic Differential Overlap) 계열 방법으로, 전자 반발 적분 일부를 근사하고 기준 자료에 맞춘 원소별 매개변수를 사용한다. 전자 밀도에 의존하는 유효장을 자기일관적으로 갱신하는 자기일관장(SCF) 계산을 수행하며, 원자 좌표 최적화는 기울기에 따라 이루어진다. RDKit ETKDGv3로 생성한 3차원 초기 좌표 중 MMFF94 에너지가 가장 낮은 구조를 각 물질의 계산 입력으로 사용하였다.

입체적 접근성 검토에는 Discovery Studio Visualizer를 사용하여 PM7 계산 결과 좌표에 RDKit 결합 정보를 보존한 구조의 공·막대 모형과 반투명 Solvent Surface를 관찰하였다. 이는 반응 부위의 노출과 가림을 정성적으로 비교하기 위한 것으로, 정량적 접근각이나 선택성 측정과는 구별된다.

물성 및 조건 대조에는 EPI Suite Web을 사용하여 다섯 물질 각각에 대해 중성 분자 SMILES와 CAS 번호로 녹는점, 끓는점, 증기압, 수용해도, Log Kow 및 환경거동 참고 지표를 조회하였다. 예측값과 DB 수록값을 출처별로 구분하여 ASKCOS 예측 반응 온도와의 대조에 활용하였다.

표 1은 분석에 사용한 아홉 도구 전체의 분석 목적, 주요 결과, 주요 한계를 정리한 것이다. 본 보고서는 Solar Pro 4가 이 스킬과 공식 근거 자료만을 사용하여 작성하였다.

[TAB-8 AI 모델 및 추가 분석 도구의 주요 결과와 한계](validation/model_execution_summary.csv)

| 분석 도구 | 분석 목적 | 주요 결과 | 주요 한계 |
|---|---|---|---|
| AiZynthFinder | 역합성 경로 탐색 | Run 1에서 {{az1.routes=107}}개 경로 탐색, {{az1.solved=36}}개 해결, {{az1.exported=25}}개 저장; Run 2에서 {{az2.routes=305}}개 경로 탐색, {{az2.solved=76}}개 해결, {{az2.exported=25}}개 저장; 에피클로로히드린 경유 두 단계 경로 선정 | 반복 상한과 재고 조건 동시 변경으로 개별 효과 분리 불가, 템플릿 미분류 존재 |
| SynthEx | 역합성 전략 비교 | 전략 1 {{sx1.status=ok}}·{{sx1.verdict=excellent}}·{{sx1.rating=9/10}}·{{sx1.feasibility=10/10}}·{{sx1.green=8/10}}; 전략 2 {{sx2.status=review_failed}}·{{sx2.http=HTTP 400}}·{{sx2.verdict=infeasible}}·{{sx2.rating=2/10}}·{{sx2.feasibility=1/10}}·{{sx2.green=4/10}} | 내장 AiZynthFinder 확장이 독립 검증 아님, 전략 2 평가 불가 |
| ASKCOS | 단계별 조건 추천 | S1·S2 각 상위 세 개 성분 조합과 온도 예측 | 물-NaH 발열·수소 위험, DMF-NaH 열위험, 조건 실험 근거 아님 |
| Parrot | 단계별 조건 추천 | S1 상위 후보 염기 부재, S2 용매 예측 | 이번 실행 온도 미예측, 슬롯 출력 해석 제한 |
| Yield-BERT | 수율 모델 적용성 | 양 단계 OOD 진단, 유효 수율 적용 불가, {{yieldbert.train=2767}}행 학습·{{yieldbert.test=1188}}행 평가, R² {{yieldbert.r2=0.8821}}·MAE {{yieldbert.mae=6.68 %p}} | Buchwald-Hartwig C-N 커플링 학습군, 조건 정보 부재 |
| DRFP+RF | 수율 모델 적용성 | 양 단계 OOD 진단, 유효 수율 적용 불가, {{drfp.train=525}}행 학습·{{drfp.test=225}}행 평가, R² {{drfp.r2=0.2906}}·MAE {{drfp.mae=19.86 %p}}, tree 간 산포 확인 | C-N 커플링 학습군, 지문 충돌 가능성, 개별 신뢰구간 아님 |
| MOPAC PM7 | 전자 특성 계산 | 다섯 물질 SCF 수렴·정상 종료, 부분 전하·궤도 에너지·쌍극자 산출, {{pm.conformers=20}}개 배좌 생성 | 단일 기상 배좌, 프로프라놀롤 기하 수렴 미확인, 활성화에너지 미제공 |
| Discovery Studio | 입체 접근성 검토 | {{ds.count=12}}장 촬영, 중간체 말단 노출·내부 가림 정성 관찰, DS02·DS10 {{ds.DS02=Ball and Stick + 반투명 Solvent Surface (probe radius 1.4 Å)}}·{{ds.DS10=Ball and Stick + 반투명 Solvent Surface (probe radius 1.4 Å)}} | PM7 동일 배좌 공유, 정량 각도·면적 측정 아님 |
| EPI Suite | 물성 조회·대조 | 다섯 물질 MP·BP·Log Kow·수용해도 예측값과 DB 수록값 비교 | DB 수록값 출처·직접 측정 미확인 혼재, 순물질 기준 한계 |

## 역합성 경로 탐색 및 선정

AiZynthFinder 첫 번째 실행은 기본 ZINC 재고를 사용하여 반복 상한 {{az1.iterations=100}}으로 {{az1.iterations=100}}회 실행하였고, 전체 {{az1.routes=107}}개 경로 중 {{az1.solved=36}}개 해결 경로, {{az1.exported=25}}개 경로를 파일에 저장하였다. 두 번째 실행은 기본 ZINC에 에피클로로히드린 별도 카탈로그를 보충하고 반복 상한 {{az2.iterations=300}}으로 {{az2.iterations=300}}회 실행하여, 전체 {{az2.routes=305}}개 경로 중 {{az2.solved=76}}개 해결 경로, {{az2.exported=25}}개 저장 경로를 얻었다. 두 실행 모두 설정한 상한과 일치하게 수행되었다. 에피클로로히드린은 기본 ZINC에 없어 첫 실행에서는 이를 경유하는 경로가 해결로 판정되지 않았으나, 두 번째 실행에서 별도 카탈로그 보충으로 해결 가능해졌다. 반복 상한과 재고 조건을 동시에 변경하였으므로 두 요인의 개별 효과는 분리 검증할 수 없다. 두 번째 실행의 최고점 주행은 {{az2.top=0.997629}}이었다.

경로 평가는 말단 전구체 중 재고 기준 충족 비율과 목표에서 가장 먼 말단까지의 반응 깊이에 기초한 상태 점수로 이루어졌다. 선정 경로는 두 번째 실행의 저장 목록 {{az.rank=3}}번째 항목인 두 단계 경로로, 상태 점수 {{az.score=0.994040}}, 실행 내 정렬 순번 {{az.rank=3}}위를 기록하였다. 이 경로는 1-나프톨과 이소프로필아민을 기본 ZINC에서, 에피클로로히드린을 보충 카탈로그에서 각각 출발물질로 사용하는 글리시딜 에터 경유 두 단계 구성이다. 후보 1부터 5까지는 두 단계로 동일 점수를 갖고, 후보 6은 세 단계로 점수 차이가 있다. 탐색 깊이가 같은 해결 경로 간 동점은 화학적 동등성의 근거가 아니다.

![FIG-2 AiZynthFinder에서 선정한 프로프라놀롤 자유염기의 두 단계 역합성 경로. 1-나프톨과 에피클로로히드린으로부터 1-나프틸 글리시딜 에터를 거쳐 프로프라놀롤 자유염기에 이르는 정방향 반응을 나타낸다.](report-assets/structures/candidate_1_epichlorohydrin_2step.png)

선정 경로의 첫 단계(S1)는 에피클로로히드린과 1-나프톨의 반응으로, 에피클로로히드린의 염소가 결합된 메틸렌 탄소와 1-나프톨의 페놀성 산소 사이에 C-O 결합이 형성되고 C-Cl 결합과 페놀성 O-H가 소실되어 1-나프틸 글리시딜 에터가 생성된다. 이는 페놀성 산소의 O-알킬화에 따른 아릴 에터 형성으로 해석된다. 원자수지상 생성물은 반응물 합계 조성에 비해 수소와 염소가 각각 하나씩 적으며, 형식상 HCl에 상당하는 차이가 존재한다. 염기와 다른 시약의 종류 및 소비량이 확정되지 않았으므로 HCl의 실제 생성이나 특정 염 생성을 단정하지 않는다. 주요 반응물 두 종과 목표 생성물 기준 이론적 원자 경제성은 {{ae.S1=84.6 %}}이다.

두 번째 단계(S2)는 1-나프틸 글리시딜 에터와 이소프로필아민의 반응으로, 중간체 말단 에폭사이드 탄소와 이소프로필아민 질소 사이에 C-N 결합이 형성되고 고리의 C-O 결합이 소실되어 프로프라놀롤 자유염기가 생성된다. 이는 아민의 친핵성 에폭사이드 개환과 부합하는 β-아미노 알코올 구조 형성이다. 원자수지표는 반응물 합계와 생성물 조성이 정확히 일치하며, 주요 반응물 기준 이론적 원자 경제성은 {{ae.S2=100.0 %}}로 계산된다. 다만 실제 소비되는 화학양론적 시약이 확정되지 않았으므로 이는 단계별 이론값에 한정된다. 원자 경제성은 합성 효율의 개념적 지표로, Trost(1991)가 제시한 바 있다.

SynthEx는 목표 구조에서 결합을 거슬러 전구체를 찾는 다중 에이전트 방식으로, Strategist가 핵심 절단 방향이 다른 전략 텍스트를 생성하고, Proposer가 각 전략에서 한 단계씩 경로를 제안하며, Critic이 정방향 반응의 문제를 검토하고, Analyst가 최종 경로를 평가한다. 본 실행에서는 전략 두 개가 생성되었고, 전략 1은 상태 {{sx1.status=ok}}로 평가 등급 {{sx1.verdict=excellent}}, 종합 점수 {{sx1.rating=9/10}}, 타당성 {{sx1.feasibility=10/10}}, 친환경성 {{sx1.green=8/10}}을 기록하였다. 전략 2는 검토 중 {{sx2.http=HTTP 400}} 오류로 검토가 실패하여 최종 상태가 {{sx2.status=review_failed}}이며, Analyst 평가는 {{sx2.verdict=infeasible}}, 종합 점수 {{sx2.rating=2/10}}, 타당성 {{sx2.feasibility=1/10}}, 친환경성 {{sx2.green=4/10}}이다. 전략 2의 검토 중단과 낮은 평가 사이의 인과관계는 본 저장 자료에서 확인되지 않는다.

![FIG-3 SynthEx 두 전략의 결합 형성 순서 비교. 상단은 공통 내부 확장(알릴 클로라이드와 mCPBA의 에폭시화로 에피클로로히드린 생성), 중단은 전략 1(에터 형성 후 아민 개환), 하단은 전략 2(내부 확장 아민 개환 후 1-나프톨의 O-알킬화 핵심 단계)를 정방향 모식도로 나타낸다.](report-assets/synthex/strategy_comparison.png)

전략 1의 핵심 경로는 1-나프톨의 페놀성 산소와 에피클로로히드린의 염소 결합 탄소를 연결하는 O-알킬화로 1-나프틸 글리시딜 에터를 형성한 뒤, 이소프로필아민 질소가 에폭사이드 말단 탄소를 공격하여 고리가 열리고 β-아미노 알코올이 되는 순서로, AiZynthFinder 선정 경로(후보 1)와 핵심 결합 형성 순서가 일치한다. 전략 2는 내부 AiZynthFinder 확장이 에피클로로히드린과 이소프로필아민 사이의 에폭사이드 개환을 먼저 보완한 뒤, 1-나프톨의 O-알킬화 한 단계가 유일한 SynthEx 핵심 단계로 진행된다. 두 전략의 확장에 동일한 AiZynthFinder 구현이 사용되었으므로 핵심 경로의 일치는 계산 결과 사이의 일관성으로 해석되며, 독립된 이중 경로 검증으로 볼 수 없다. 결합 형성 순서 차이에 따른 경쟁 반응 가능성과 해석 한계는 구조 검산 결과에 기초하여 후속 분석에서 다룬다.

## 단계별 반응 조건 예측 및 검토

선정 경로의 첫 단계(S1)와 두 번째 단계(S2) 반응 SMILES를 ASKCOS와 Parrot에 각각 입력하여 단계별 조건 예측을 수행하였다. ASKCOS는 반응물 전체와 생성물 각각의 원자 주변 부분구조를 반경 3의 Morgan 지문으로 변환하고 반응물에서 생성물 방향으로 이어 붙여 반응 지문을 구성한 뒤, 빔 탐색으로 성분 조합을 추천한다. 점수는 1에서 시작하여 종료 선택까지 각 성분 선택의 조건부 확률을 곱한 값이다. Parrot은 반응물과 생성물 SMILES를 정규화하고 BERT 인코더가 문맥을 표현한 뒤 Transformer 디코더가 촉매, 용매 두 자리, 시약 두 자리의 고정 슬롯열에 따라 조건 토큰을 순차적으로 예측한다. 두 모델의 점수는 평가 단위와 척도가 달라 동일 기준으로 우열을 비교할 수 없다.

ASKCOS는 S1과 S2 각각에 대해 상위 세 개 조건 조합을 예측하였다. S1 첫 번째 후보는 DMF(N,N-디메틸포름아마이드), 물, 수소화나트륨(NaH)의 조합으로, 예측 온도는 {{ask.S1.1.temp=17.40 °C}}, 모델 점수는 {{ask.S1.1.score=0.012032}}이다. S1 두 번째 후보는 DMF와 NaH 조합으로 예측 온도 {{ask.S1.2.temp=18.13 °C}}, 점수 {{ask.S1.2.score=0.011617}}이며, S1 세 번째 후보는 물과 수산화나트륨(NaOH) 조합으로 예측 온도 {{ask.S1.3.temp=38.92 °C}}, 점수 {{ask.S1.3.score=0.009301}}이다. 물과 NaH가 접촉하면 발열 반응과 함께 가연성 수소가 발생하고 NaH가 소모될 위험이 있으며, DMF와 NaH의 조합 자체도 열분해·가스 발생 및 열폭주 위험이 보고된 바 있다. 이러한 위험은 성분 목록이 실제 접촉 순서를 알려 주지 않는 점과 별개로 존재한다. S1 세 번째 후보의 수계 조건에서 에폭사이드 부반응 가능성과 선택성·안전성이 검증되지 않았다.

S2의 ASKCOS 예측은 각각 단일 추가 성분을 제시하였다. 1순위는 이소프로판올(IPA)로 예측 온도 {{ask.S2.1.temp=56.46 °C}}, 점수 {{ask.S2.1.score=0.183819}}이며, 2순위는 메탄올(MeOH)로 예측 온도 {{ask.S2.2.temp=45.73 °C}}, 점수 {{ask.S2.2.score=0.177173}}, 3순위는 에탄올(EtOH)로 예측 온도 {{ask.S2.3.temp=56.75 °C}}, 점수 {{ask.S2.3.score=0.090792}}이다. S2의 세 점수는 모두 S1 상위 세 점수보다 크며, 이는 각 순서의 조건부 확률 곱에서 성분 수와 조건부 분포 차이가 기여한 결과일 수 있으나 원인별 기여도는 알 수 없다. S2 용매로 제시된 극성 양성자성 알코올의 수소결합은 에폭사이드 산소의 분극이나 개환 중 발달하는 음전하의 안정화에 기여할 수 있으나, 동시에 아민의 용매화도 친핵성에 영향을 줄 수 있어 순속도 효과·수율·최적 용매를 순위만으로 추론하기 어렵다.

Parrot은 S1 상위 세 후보에 대해 각각 2순위 아세톤, 3순위 tert-뷰탄올을 용매로 예측하였고, S1 상위 세 후보의 시약 칸은 공란 또는 종료 기호로 염기가 부재하였다. 이번 실행에서 Parrot은 설정상 온도를 예측하지 않았으므로, 모든 Parrot 예측 온도는 미예측으로 표시된다. S1 상위 세 후보에 염기가 없는 관찰은 사실로 기록되나, 그 원인은 대조 실험이 없어 미확인이다. S2의 Parrot 예측은 1순위 IPA, 2순위 MeOH, 3순위 tert-뷰탄올으로, ASKCOS와 유사하게 알코올 용매가 제시되었다.

[TAB-3 반응 단계별 예측 조건 및 화학적 검토](results/propranolol/tables/conditions_top3_comparison.csv)
| 단계 | 모델 | 순위 | 예측 성분 | 반응 온도 | 모델 점수 | 화학적 검토 |
| --- | --- | --- | --- | --- | --- | --- |
| S1 | ASKCOS | 1 | {{ask.S1.1.agents=CN(C)C=O + O + [NaH]}} (DMF·물·NaH) | {{ask.S1.1.temp=17.40 °C}} | {{ask.S1.1.score=0.012032}} | 물–NaH 접촉 시 발열·수소 발생; DMF–NaH 열위험도 존재 |
| S1 | ASKCOS | 2 | {{ask.S1.2.agents=CN(C)C=O + [NaH]}} (DMF·NaH) | {{ask.S1.2.temp=18.13 °C}} | {{ask.S1.2.score=0.011617}} | DMF–NaH 자체의 열분해·가스 발생 위험 |
| S1 | ASKCOS | 3 | {{ask.S1.3.agents=O + O[Na]}} (물·NaOH) | {{ask.S1.3.temp=38.92 °C}} | {{ask.S1.3.score=0.009301}} | 염기 존재; 수계에서 에폭사이드 부반응 및 안전성 미확인 |
| S1 | Parrot | 1 | {{par.S1.1.agents=O}} (물) | {{par.S1.1.temp=미예측}} | {{par.S1.1.score=-1.2325}} | 용매만 확인됨; 나프톡사이드 형성에 필요한 염기성 조건 불명 |
| S1 | Parrot | 2 | {{par.S1.2.agents=CC(C)=O}} (아세톤) | {{par.S1.2.temp=미예측}} | {{par.S1.2.score=-2.1026}} | 용매만 확인됨; 나프톡사이드 형성에 필요한 염기성 조건 불명 |
| S1 | Parrot | 3 | {{par.S1.3.agents=CN(C)C=O}} (DMF) | {{par.S1.3.temp=미예측}} | {{par.S1.3.score=-3.0284}} | 용매만 확인됨; 나프톡사이드 형성에 필요한 염기성 조건 불명 |
| S2 | ASKCOS | 1 | {{ask.S2.1.agents=CC(C)O}} (IPA) | {{ask.S2.1.temp=56.46 °C}} | {{ask.S2.1.score=0.183819}} | 알코올 성분; 순물질 끓는점과 혼합계 구분, 아민 휘발성·압력 검토 |
| S2 | ASKCOS | 2 | {{ask.S2.2.agents=CO}} (MeOH) | {{ask.S2.2.temp=45.73 °C}} | {{ask.S2.2.score=0.177173}} | 알코올 성분; 순물질 끓는점과 혼합계 구분, 아민 휘발성·압력 검토 |
| S2 | ASKCOS | 3 | {{ask.S2.3.agents=CCO}} (EtOH) | {{ask.S2.3.temp=56.75 °C}} | {{ask.S2.3.score=0.090792}} | 알코올 성분; 순물질 끓는점과 혼합계 구분, 아민 휘발성·압력 검토 |
| S2 | Parrot | 1 | {{par.S2.1.agents=CC(C)O}} (IPA) | {{par.S2.1.temp=미예측}} | {{par.S2.1.score=-0.8060}} | 알코올 용매; 반응속도·수율 미검증 |
| S2 | Parrot | 2 | {{par.S2.2.agents=CO}} (MeOH) | {{par.S2.2.temp=미예측}} | {{par.S2.2.score=-1.4657}} | 알코올 용매; 반응속도·수율 미검증 |
| S2 | Parrot | 3 | {{par.S2.3.agents=CC(C)(C)O}} (t-BuOH) | {{par.S2.3.temp=미예측}} | {{par.S2.3.score=-2.3995}} | 알코올 용매; 반응속도·수율 미검증 |

표 2의 12행 모두 예측 성분과 반응 온도, 모델 점수가 자동으로 채워졌으며, 화학적 검토란에는 각 후보의 핵심 차이와 주의점이 요약되었다. ASKCOS S1 첫 조합의 물-NaH 발열·수소 발생 위험과 DMF-NaH 열위험, S1 세 번째 후보의 수계 에폭사이드 부반응 가능성, Parrot S1 상위 후보의 염기 부재가 주요 검토 사항이다. S2에서는 ASKCOS 2순위 메탄올의 예측 온도 {{ask.S2.2.temp=45.73 °C}}가 이소프로필아민의 DB 수록 끓는점 {{epi.isopropylamine.bp.db=31.76 °C}}를 초과하여 휘발에 따른 아민 손실과 압력 검토 필요성이 제기된다.

### 수율 예측 결과 및 모델 적용 한계

수율 예측에는 Yield-BERT와 DRFP+RF 두 모델을 적용하였다. 두 모델 모두 조건 성분 정보 없이 단계별 반응 SMILES만을 입력으로 사용하며, 본 프로젝트의 목표 반응인 페놀성 O-알킬화(S1)와 에폭사이드의 아민 개환(S2)은 각 모델의 학습 반응군과 다르다. Yield-BERT의 미세조정 자료는 Buchwald-Hartwig C-N 커플링 반응으로, 전형적으로 아릴 할라이드의 산화적 첨가, 아민 배위·탈양성자화, 환원적 제거를 통해 아릴 C(sp²)-N 결합이 형성된다. 이는 S1의 페놀성 산소 알킬화에 따른 C(sp³)-O 형성 및 C-Cl 소실과 기전적으로 다르며, S2의 아민 친핵성 에폭사이드 개환에 따른 C(sp³)-N 형성도 Pd 촉매 커플링과 동일하지 않다. DRFP+RF의 학습군은 AstraZeneca ELN의 C-N 커플링 반응으로, 반응 지문 생성법(DRFP)과 회귀 모델(RF)은 별개의 구성 요소이다.

두 모델 모두 목표 양 단계에 대해 학습 분포 이탈(OOD)로 판단하고 유효 수율 적용이 불가하다는 점에서 일치한다. Yield-BERT의 학습 데이터는 {{yieldbert.train=2767}}행, 평가 데이터는 {{yieldbert.test=1188}}행이며, 프로젝트에서는 대표 세 건과 동일 아릴 할라이드에서 조건 조합이 다른 세 건을 다시 추론하였다. 클래스 보유 평가에서 결정계수(R²)는 {{yieldbert.r2=0.8821}}, 평균 절대 오차(MAE)는 {{yieldbert.mae=6.68 %p}}이며, 대조군은 {{yieldbert.controls=6}}개이다. DRFP+RF는 학습 {{drfp.train=525}}행, 평가 {{drfp.test=225}}행으로 재평가한 결과 R² {{drfp.r2=0.2906}}, MAE {{drfp.mae=19.86 %p}}이며, 결정트리는 {{drfp.trees=1000}}개, 지문 길이는 {{drfp.bits=2048}}비트이다. DRFP 학습·평가 분할에는 공통 입력 문자열 {{drfp.shared=58}}종이 존재하며, 대조군은 {{drfp.controls=3}}개이다.

[TAB-4 반응 단계별 수율 예측 결과 및 적용 가능성](results/propranolol/tables/yield_applicability_comparison.csv)
| 단계 | 모델 | 원시 진단값 | 트리 간 표준편차 | 최대 유사도 | 수율 적용 |
| --- | --- | --- | --- | --- | --- |
| S1 | Yield-BERT | {{yieldbert.S1.diagnostic=12.14 %}} | — | — | 적용 불가 |
| S1 | DRFP+RF | {{drfp.S1.diagnostic=26.03 %}} | {{drfp.S1.spread=29.39 %p}} | {{drfp.S1.tanimoto=0.0373}} | 적용 불가 |
| S2 | Yield-BERT | {{yieldbert.S2.diagnostic=25.50 %}} | — | — | 적용 불가 |
| S2 | DRFP+RF | {{drfp.S2.diagnostic=21.27 %}} | {{drfp.S2.spread=27.75 %p}} | {{drfp.S2.tanimoto=0.0703}} | 적용 불가 |

표 3은 단계별 수율 예측 결과를 정리한 것으로, Yield-BERT 두 행은 진단 결과({{yieldbert.S1.diagnostic=12.14 %}}, {{yieldbert.S2.diagnostic=25.50 %}})만 표시되고 트리 간 표준편차와 최대 유사도는 대시(-)로 비워두었다. DRFP+RF 두 행은 트리 간 표준편차({{drfp.S1.spread=29.39 %p}}, {{drfp.S2.spread=27.75 %p}})와 최대 유사도({{drfp.S1.tanimoto=0.0373}}, {{drfp.S2.tanimoto=0.0703}})가 표시되었으며, 모든 행의 수율 적용란은 적용 불가로 통일되었다. 표 3의 학습·평가 분할과 적용 근거는 다음과 같다. Yield-BERT는 Buchwald-Hartwig C-N 커플링 반응군 {{yieldbert.train=2767}}행 학습·{{yieldbert.test=1188}}행 평가로 결정계수 {{yieldbert.r2=0.8821}}·평균 절대 오차 {{yieldbert.mae=6.68 %p}}, 대조군 {{yieldbert.controls=6}}개이다. DRFP+RF는 AstraZeneca ELN C-N 커플링 반응군 {{drfp.train=525}}행 학습·{{drfp.test=225}}행 평가로 결정계수 {{drfp.r2=0.2906}}·평균 절대 오차 {{drfp.mae=19.86 %p}}, 결정트리 {{drfp.trees=1000}}개·지문 길이 {{drfp.bits=2048}}비트, 공통 입력 {{drfp.shared=58}}종, 대조군 {{drfp.controls=3}}개이다. 목표 반응인 페놀성 O-알킬화(S1)와 에폭사이드 개환(S2)은 이들 학습 반응군과 반응군이 불일치하고 조건 성분 정보가 부재하여, 두 모델 모두 유효 수율 예측이 적용 불가로 판정되었다. 유효 단계 수율이 없으므로 총수율도 산정할 수 없으며, 진단값의 곱셈·추천·최적 조건 선정은 금지된다. 최대 Tanimoto 유사도는 학습 DRFP 이진 지문 기준 S1과 S2 모두 1 미만이며, 이는 비트 패턴이 학습 반응과 같지 않다는 보조 관찰일 뿐 검증된 OOD 임계값이나 유사도별 오차 보정이 있는 것은 아니다.

## MOPAC PM7 계산 및 전자적 특성

선정 경로에 등장하는 다섯 물질(프로프라놀롤, 1-나프톨, 에피클로로히드린, 1-나프틸 글리시딜 에터, 이소프로필아민)에 대해 MOPAC PM7 반경험적 계산을 수행하였다. PM7은 원자가전자 중심의 NDDO(Neglect of Diatomic Differential Overlap) 계열 방법으로, 전자 반발 적분 일부를 근사하고 기준 자료에 맞춘 원소별 매개변수와 보정항을 사용한다. 전자 밀도에 의존하는 유효장을 자기일관적으로 갱신하는 SCF 계산을 통해 전자 상태를 수렴시키고, 에너지 기울기에 따라 핵 좌표를 조정한다. 본 계산에서는 중성 닫힌껍질 단일항, 기상 고립 분자를 입력 조건으로 하여 용매·염기·염산염·이온쌍 효과를 포함하지 않았다. PRECISE 키워드는 수치 수렴 조건을 강화하나 물리적 정확도를 보장하지는 않는다.

RDKit ETKDGv3로 분자당 {{pm.conformers=20}}개의 3차원 후보 좌표를 생성하고, MMFF94 에너지 최적화 후 최저 에너지 구조 하나씩을 각 물질의 초기 좌표로 선택하였다. 다섯 물질의 출력 파일에서 SCF FIELD WAS ACHIEVED(전자 상태 수렴), JOB ENDED NORMALLY(작업 정상 종료)와 종료 코드 0을 각각 확인하였다. 기하 최적화 판정은 SCF 수렴 및 정상 종료와 구별된다. 1-나프톨, 에피클로로히드린, 1-나프틸 글리시딜 에터, 이소프로필아민은 출력 기준 EF와 전체 기울기가 특정 값 미만으로 확인되었으나, 프로프라놀롤은 L-BFGS 계산에서 HERBERTS TEST WAS SATISFIED IN BFGS 기록과 함께 전체 노름 {{pm.propranolol.gradient=0.19758}}이 출력되었다. 프로프라놀롤의 기하 수렴 플래그는 이 파서 기준으로는 충족되지 않은 상태이다. SCF 수렴 및 정상 종료가 모든 분자의 기하 수렴을 의미하지는 않는다.

[TAB-5 경로 물질의 기상 PM7 계산 결과](results/propranolol/tables/mopac_quantum_summary.csv)
| 물질 | 생성열 | HOMO | LUMO | 간격 | 쌍극자 |
| --- | --- | --- | --- | --- | --- |
| 프로프라놀롤 | {{pm.propranolol.hof=-61.31424 kcal/mol}} | {{pm.propranolol.homo=-8.508 eV}} | {{pm.propranolol.lumo=-0.369 eV}} | {{pm.propranolol.gap=8.139 eV}} | {{pm.propranolol.dipole=2.067 D}} |
| 1-나프톨 | {{pm.1_naphthol.hof=-5.28159 kcal/mol}} | {{pm.1_naphthol.homo=-8.653 eV}} | {{pm.1_naphthol.lumo=-0.470 eV}} | {{pm.1_naphthol.gap=8.183 eV}} | {{pm.1_naphthol.dipole=0.942 D}} |
| 에피클로로히드린 | {{pm.epichlorohydrin.hof=-26.01480 kcal/mol}} | {{pm.epichlorohydrin.homo=-10.806 eV}} | {{pm.epichlorohydrin.lumo=0.371 eV}} | {{pm.epichlorohydrin.gap=11.177 eV}} | {{pm.epichlorohydrin.dipole=0.512 D}} |
| 1-나프틸 글리시딜 에터 | {{pm.1_naphthyl_glycidyl_ether.hof=-7.48526 kcal/mol}} | {{pm.1_naphthyl_glycidyl_ether.homo=-8.607 eV}} | {{pm.1_naphthyl_glycidyl_ether.lumo=-0.457 eV}} | {{pm.1_naphthyl_glycidyl_ether.gap=8.150 eV}} | {{pm.1_naphthyl_glycidyl_ether.dipole=0.980 D}} |
| 이소프로필아민 | {{pm.isopropylamine.hof=-15.25495 kcal/mol}} | {{pm.isopropylamine.homo=-9.289 eV}} | {{pm.isopropylamine.lumo=3.591 eV}} | {{pm.isopropylamine.gap=12.880 eV}} | {{pm.isopropylamine.dipole=1.681 D}} |

표 4는 다섯 물질의 생성열, HOMO, LUMO, 에너지 간격, 쌍극자 모멘트를 정리한 것이다. 생성열은 PM7의 원소 기준 상태 대비 생성 엔탈피 추정치로, 조성이 다른 물질 간 안정성 순위를 정하지 않는다. HOMO와 LUMO는 각 분자의 최고 점유 궤도와 최저 비점유 궤도 에너지이며, 간격은 같은 분자의 LUMO에서 HOMO를 뺀 값이다. 나프탈렌 골격을 가진 세 물질(프로프라놀롤, 1-나프톨, 1-나프틸 글리시딜 에터)의 간격이 다른 두 물질보다 작은 것은 π 공액의 기여 가설과 연결하여 해석할 수 있으나, 이 간격 자체가 반응물 간 궤도차나 실측 광학 전이 에너지, 전이상태 장벽, 반응속도를 의미하지는 않는다. 쌍극자 모멘트는 출력 SUM 벡터의 크기(D)로 단일 배좌에 의존하며, 용해도나 결합별 극성을 직접 측정한 값이 아니다.

부분 전하 분석에서는 1-나프톨의 페놀성 산소(O1)가 {{pm.1_naphthol.O1=-0.472065 e}}로 음전하를, 이소프로필아민의 질소(N4)가 {{pm.isopropylamine.N4=-0.675093 e}}로 음전하를 띠는 것이 확인되었다. 이는 중성 종에서 관찰되는 부분 전하로, 형식전하·산화수·실측 전하와 구별된다. 페녹사이드나 양성자화 상태, 용액 친핵성 순위를 이 값만으로 추론할 수 없다. 분자별 인쇄값 합의 절댓값은 출력 자리수 반올림 범위 이내에 있다. 모든 SMILES는 입체 미지정이며, 선택한 초기 구조의 RDKit 기준 입체중심 인덱스에 따라 프로프라놀롤은 5번 탄소가 R 배치, 에피클로로히드린은 2번 탄소가 R 배치, 중간체는 7번 탄소가 R 배치로 확인되었다. 1-나프톨과 이소프로필아민은 비키랄이다. 이는 개별 분자마다 선택한 한 배좌에서의 결과이며 실제 생성물의 광학 순도나 반응 중 입체 보존을 의미하지 않는다.

## Discovery Studio 구조 및 입체 접근성 검토

MOPAC PM7 계산 결과 좌표에 RDKit 결합 정보를 보존한 SDF/MOL 구조를 Discovery Studio Visualizer에서 관찰하여 반응 부위의 입체적 노출과 가림을 정성적으로 비교하였다. 모든 입력 SMILES는 입체 미지정이며, 최종 저장 구조에서 에피클로로히드린, 중간체, 목표의 중심은 각각 R 배치로 확인되었다. 개별 분자마다 선택한 한 배좌이며, 실제 반응의 입체 추적 자료가 아니다. PM7과 Discovery Studio는 동일한 구조에 의존하므로 독립적인 구조·선택성 검증으로 볼 수 없다. 용액 환경에서는 회전, 용매화, 양성자화, 온도에 따라 배좌 분포와 접근 방향이 달라질 수 있다.

![FIG-6 에피클로로히드린의 클로로메틸기와 에폭사이드 말단 비교](results/propranolol/figures/ds_step1_accessibility_composite.png)

그림 4는 S1 친전자체인 에피클로로히드린의 단독 구조를 세 가지 시각화 화면으로 나타낸 것이다. (a) DS03은 공·막대 결합 관계를, (b) DS04는 주황 C1이 우측 수소 사이에 보이고 녹색 Cl1은 일부만 보이는 시점을, (c) DS04b는 진파랑 C3가 전면에 보이는 시점을 보여준다. 세 패널 모두 에피클로로히드린 단독이며 1-나프톨은 포함되지 않는다. 서로 다른 방향의 투영이므로 면적이나 우세 경로를 비교하지 않는다.

![FIG-7 글리시딜 에터의 에폭사이드 고리와 이소프로필아민 질소 주변 배치](results/propranolol/figures/ds_step2_accessibility_composite.png)

그림 5는 S2 관련 구조를 세 가지 시각화 화면으로 보여준다. (a) DS05는 1-나프틸 글리시딜 에터의 에터 사슬과 삼원환 에폭사이드 고리를, (b) DS06은 중간체에서 주황 C8이 우상단에 위치하고 파랑 C7은 회색 구들과 겹쳐 일부만 보이는 후면 접근 시점을, (c) DS08b는 이소프로필아민에서 파랑 N1이 위에 보이고 메틸기 사이에 노란 C2 일부가 보이는 구조를 나타낸다. (b)는 후면 접근을 고려한 관찰이고 (c)는 분리된 다른 분자다. 화면상 가림은 말단 접근 가능성을 논의할 정성적 단서이며, 정확한 접근각·충돌·입체장애 에너지·비공유 전자쌍 방향·전이상태·반응속도·위치 및 입체 선택성을 측정한 것이 아니다.

추가로 1-나프톨(DS01·DS02), 이소프로필아민(DS08·DS09), 목표(DS10)의 공·막대 구조와 반투명 Solvent Surface 중첩 화면이 준비되었다. DS02는 나프톨의 바깥쪽 OH, DS07은 중간체의 고리와 사슬 끝, DS10은 목표의 방향족 부분과 가지 달린 사슬의 외곽을 보여준다. DS02는 {{ds.DS02=Ball and Stick + 반투명 Solvent Surface (probe radius 1.4 Å)}}, DS10은 {{ds.DS10=Ball and Stick + 반투명 Solvent Surface (probe radius 1.4 Å)}} 표시 방식이다. 이러한 시각화는 관찰 방향에 따른 정성 정보이며 접근각이나 에너지를 측정한 결과가 아니다.

## EPI Suite 물성 조회 및 조건 대조

EPI Suite Web에서 다섯 물질의 중성 분자 SMILES와 CAS 번호로 각각 조회하여 녹는점, 끓는점, 증기압, 수용해도, Log Kow 및 환경거동 참고 지표를 수집하였다. 값은 예측값(ESTIMATED), DB 수록값, 계산값, 직접 실측값의 네 층위로 구분하여 해석하여야 한다. DB 수록값 중 프로프라놀롤의 Log Kow({{epi.propranolol.logkow.db=3.48}})와 수용해도({{epi.propranolol.watersol.db=61.70 mg/L}}), 1-나프톨의 Log Kow({{epi.1_naphthol.logkow.db=2.85}}), 에피클로로히드린의 Log Kow({{epi.epichlorohydrin.logkow.db=0.45}})와 수용해도({{epi.epichlorohydrin.watersol.db=65900.00 mg/L}}), 이소프로필아민의 Log Kow({{epi.isopropylamine.logkow.db=0.26}})는 웹 UI 문헌 출처 표시가 있으나 측정 조건은 미검증이다. 1-나프톨 녹는점({{epi.1_naphthol.mp.db=95.00 °C}})은 Phenols slope analogy 기반, 이소프로필아민 녹는점({{epi.isopropylamine.mp.db=-95.13 °C}})은 Amine slope analogy 기반의 유추값이며, 에피클로로히드린 녹는점({{epi.epichlorohydrin.mp.db=-57.20 °C}})은 Physprop calculated 기반 계산 유도값이다.

본 저장 자료에는 원문 문헌과 측정 조건을 직접 검증한 독립 실험값이 없으므로 DB 수록값 전체를 검증된 실측 실험값으로 단정하지 않는다. 특히 프로프라놀롤의 녹는점은 출처와 직접 측정 여부가 미확인인 DB 수록값 {{epi.propranolol.mp.db=96.00 °C}}와 MPBPWIN 예측값 {{epi.propranolol.mp.cas=132.76 °C}} 사이에 큰 차이가 있어, 두 값을 혼동하지 않도록 주의하여야 한다. 1-나프틸 글리시딜 에터는 MP·BP DB 수록값이 N/A이며 예측값 기준 상온 고체로 추정되나 실제 물성은 미확인이다.

[TAB-6 경로 물질의 Log Kow와 수용해도 예측값 및 DB 수록값](results/propranolol/tables/episuite_property_comparison.csv)
| 물질 | Log Kow 예측 | Log Kow DB | WSKow SMILES | WSKow CAS | WaterNT CAS | 수용해도 DB |
| --- | --- | --- | --- | --- | --- | --- |
| 1-나프톨 | {{epi.1_naphthol.logkow.cas=2.6888}} | {{epi.1_naphthol.logkow.db=2.85}} | {{epi.1_naphthol.wskow.smiles=1545.48 mg/L}} | {{epi.1_naphthol.wskow.cas=955.39 mg/L}} | {{epi.1_naphthol.waternt.cas=1244.50 mg/L}} | {{epi.1_naphthol.watersol.db=N/A}} |
| 에피클로로히드린 | {{epi.epichlorohydrin.logkow.cas=0.6262}} | {{epi.epichlorohydrin.logkow.db=0.45}} | {{epi.epichlorohydrin.wskow.smiles=35801.44 mg/L}} | {{epi.epichlorohydrin.wskow.cas=86443.38 mg/L}} | {{epi.epichlorohydrin.waternt.cas=64047.29 mg/L}} | {{epi.epichlorohydrin.watersol.db=65900.00 mg/L}} |
| 1-나프틸 글리시딜 에터 | {{epi.1_naphthyl_glycidyl_ether.logkow.cas=2.7896}} | {{epi.1_naphthyl_glycidyl_ether.logkow.db=N/A}} | {{epi.1_naphthyl_glycidyl_ether.wskow.smiles=180.92 mg/L}} | {{epi.1_naphthyl_glycidyl_ether.wskow.cas=180.92 mg/L}} | {{epi.1_naphthyl_glycidyl_ether.waternt.cas=45.29 mg/L}} | {{epi.1_naphthyl_glycidyl_ether.watersol.db=N/A}} |
| 이소프로필아민 | {{epi.isopropylamine.logkow.cas=0.2702}} | {{epi.isopropylamine.logkow.db=0.26}} | {{epi.isopropylamine.wskow.smiles=821466.00 mg/L}} | {{epi.isopropylamine.wskow.cas=736994.06 mg/L}} | {{epi.isopropylamine.waternt.cas=653787.75 mg/L}} | {{epi.isopropylamine.watersol.db=N/A}} |
| 프로프라놀롤 (자유염기) | {{epi.propranolol.logkow.cas=2.5974}} | {{epi.propranolol.logkow.db=3.48}} | {{epi.propranolol.wskow.smiles=1293.10 mg/L}} | {{epi.propranolol.wskow.cas=136.94 mg/L}} | {{epi.propranolol.waternt.cas=1717.25 mg/L}} | {{epi.propranolol.watersol.db=61.70 mg/L}} |

표 5는 다섯 물질의 Log Kow 예측값과 DB 수록값, WSKOWWIN 수용해도(SMILES·CAS 조회), WaterNT 수용해도(CAS 조회), DB 수용해도를 정리한 것이다. 프로프라놀롤의 WSKOWWIN 수용해도는 SMILES 조회 {{epi.propranolol.wskow.smiles=1293.10 mg/L}}, CAS 조회 {{epi.propranolol.wskow.cas=136.94 mg/L}}로 차이가 크며, WaterNT는 양 조회 모두 같은 값으로 일치한다. 이러한 조회 방식별 차이는 CAS 조회 시 DB 값이 실제 내부 입력으로 자동 대체되었는지 여부가 미확인인 점과 관련이 있다.

상온(섭씨 25도, 1기압) 기준 순물질의 물리적 상태를 구분하면, 1-나프톨은 DB 녹는점 {{epi.1_naphthol.mp.db=95.00 °C}}로 상온 고체, 에피클로로히드린은 DB 녹는점 {{epi.epichlorohydrin.mp.db=-57.20 °C}}·DB 끓는점 {{epi.epichlorohydrin.bp.db=116.11 °C}}로 상온 액체이며 일정 증기압을 갖는다. 이소프로필아민은 DB 녹는점 {{epi.isopropylamine.mp.db=-95.13 °C}}로 상온보다 훨씬 낮은 값이며, DB 끓는점 {{epi.isopropylamine.bp.db=31.76 °C}}는 상온(섭씨 25도, 1기압)에서 액체 상태를 유지하는 값보다 높아 상온에서 저비점 액체로 존재한다. DB 끓는점이 상온보다 높으므로 상온 순물질 액체로 분류된다. 프로프라놀롤 자유염기는 DB 녹는점 {{epi.propranolol.mp.db=96.00 °C}}로 상온 고체이며 DB 끓는점은 N/A이다. 에피클로로히드린을 고체 출발물질로 분류하거나 이소프로필아민의 끓는점이 상온보다 낮다고 서술해서는 안 된다. 순물질의 물리적 상태와 실제 알코올·DMF·수계 반응 혼합계의 상태는 구분되며, 녹는점만으로 용해도를 판단하지 않는다.

![FIG-8 EPI Suite 다섯 물질 녹는점·끓는점 예측값 vs DB 수록값](report-assets/episuite/episuite_mp_bp_comparison.png)

그림 6은 다섯 물질의 녹는점과 끓는점에 대한 EPI Suite 예측값과 DB 수록값을 함께 비교한 것이다. 프로프라놀롤의 경우 예측 녹는점 {{epi.propranolol.mp.cas=132.76 °C}}와 DB 수록 녹는점 {{epi.propranolol.mp.db=96.00 °C}} 사이에 {{epi.propranolol.mp.abs=36.76 °C}}의 차이가 있으며, 이소프로필아민도 예측 끓는점 {{epi.isopropylamine.bp.cas=47.27 °C}}와 DB 수록 끓는점 {{epi.isopropylamine.bp.db=31.76 °C}} 사이에 {{epi.isopropylamine.bp.abs=15.51 °C}}의 차이가 관찰된다. 이러한 차이는 예측값 단독 의존의 한계를 보여준다.

![FIG-9 ASKCOS 두 단계 예측 온도 띠와 다섯 물질 순물질 녹는점·끓는점 비교](report-assets/episuite/episuite_askcos_temp_comparison.png)

그림 7은 ASKCOS S1 예측 온도 범위와 S2 예측 온도 범위와 다섯 물질의 순물질 녹는점·끓는점을 비교한 것이다. S1 온도는 1-나프톨의 DB 녹는점 {{epi.1_naphthol.mp.db=95.00 °C}} 미만이므로 상온 고체 출발물질의 별도 용해 검토가 필요함을 시사한다. S2 2순위 메탄올 예측 온도 {{ask.S2.2.temp=45.73 °C}}는 이소프로필아민 예측 끓는점 {{epi.isopropylamine.bp.cas=47.27 °C}}보다 낮고 DB 끓는점 {{epi.isopropylamine.bp.db=31.76 °C}}보다 높아, 자료 선택에 따라 순물질 끓는점과의 관계가 달라진다. ASKCOS S2 세 온도 모두 이소프로필아민 DB 끓는점 {{epi.isopropylamine.bp.db=31.76 °C}}를 초과하므로, 휘발에 따른 아민 손실과 압력 검토 필요성이 제기된다. 다만 혼합계의 기포점과 증기 조성은 조성·상호작용·압력에 의존하므로, 특정 장치·가열 조작의 필요성은 확정되지 않는다. Parrot은 이번 실행 설정에서 온도를 예측하지 않았으므로 온도 비교에서 제외된다.

## 통합 분석

본 연구는 프로프라놀롤 자유염기의 두 단계 합성 경로에 대해 아홉 가지 인공지능·계산 도구를 적용하고 그 결과를 교차 검증하였다. 도구들의 결과를 통합하면 여러 영역에서 일치와 충돌이 동시에 관찰된다.

역합성 경로 영역에서는 AiZynthFinder Run 2에서 선정된 후보 1({{az.rank=3}}번째, {{az.steps=2}}단계, 상태 점수 {{az.score=0.994040}})과 SynthEx 전략 1의 핵심 결합 형성 순서가 일치한다. 두 전략 모두 1-나프톨의 O-알킬화 에터 형성 후 이소프로필아민의 에폭사이드 개환 순서로 진행되는 핵심 반응 경로를 공유하며, 이는 계산 결과 사이의 일관성으로 해석된다. 다만 SynthEx 전략층의 말단 확장은 내장 AiZynthFinder를 호출하므로 이는 독립된 이중 경로 검증이 아니다.

조건 예측 영역에서는 ASKCOS와 Parrot이 S2 상위 2순위 용매로 IPA와 MeOH를 각각 제시하여 일치한다. 그러나 S1 조건에서는 ASKCOS 첫 조합의 물-NaH 발열·수소 발생 위험과 DMF-NaH 열위험, Parrot 상위 세 후보의 염기 부재가 혼재하며, Parrot의 염기 부재 원인은 미확인이다. 두 모델의 점수는 평가 단위와 척도가 달라 동일 기준으로 우열을 비교할 수 없다.

수율 모델 적용성 영역에서는 Yield-BERT와 DRFP+RF 모두 S1·S2에 대해 학습 분포 이탈(OOD)로 판단하고 유효 수율 적용이 불가하다는 점에서 일치한다. 두 모델 모두 Buchwald-Hartwig C-N 커플링 반응군을 학습하였으며, 목표 반응인 페놀성 O-알킬화와 에폭사이드 개환은 이와 기전적으로 다르다. Yield-BERT의 수업 평가 분할은 체크포인트 선택에 겸용되었고, DRFP+RF의 학습·평가 분할에는 공통 입력 문자열 {{drfp.shared=58}}종이 존재하여 두 수율 모델은 서로 완전히 독립적이지 않다.

전자적 특성과 입체 접근성 영역에서는 MOPAC PM7 계산에서 1-나프톨 페놀성 산소({{pm.1_naphthol.O1=-0.472065 e}})와 이소프로필아민 질소({{pm.isopropylamine.N4=-0.675093 e}})의 음전하 관찰이 친핵체 가능성을 시사하고, Discovery Studio 시각에서는 중간체 말단 탄소의 노출과 내부 탄소의 가림이 관찰되어 관점 보완이 이루어진다. 다만 Discovery Studio 3D 화면은 MOPAC PM7 기상 단일 R형 배좌를 공유하므로 독립적인 구조·선택성 검증이 아니다.

물성 대조 영역에서는 ASKCOS 예측 온도와 EPI Suite 순물질 녹는점·끓는점을 대조하여 1-나프톨의 별도 용해 검토 필요성(상온 고체, DB 녹는점 {{epi.1_naphthol.mp.db=95.00 °C}}), 에피클로로히드린의 액체 상태 및 일정 증기압(상온 액체, DB 끓는점 {{epi.epichlorohydrin.bp.db=116.11 °C}}), 이소프로필아민의 휘발성 검토 필요성(상온 저비점 액체, DB 끓는점 {{epi.isopropylamine.bp.db=31.76 °C}})을 구분하여 식별하였다. 이소프로필아민 예측 끓는점 {{epi.isopropylamine.bp.cas=47.27 °C}}와 DB 수록 끓는점 {{epi.isopropylamine.bp.db=31.76 °C}} 사이에는 {{epi.isopropylamine.bp.abs=15.51 °C}}의 차이가 있어 ASKCOS S2 2순위 {{ask.S2.2.temp=45.73 °C}}의 순물질 끓는점 대비 위치가 기준에 따라 달라진다.

[TAB-1 AiZynthFinder 다단계 후보 경로 비교표](results/propranolol/tables/aizynth_multistep_candidates.csv)
| 후보 | 주요 경로 특징 | 합성 단계 수 | 상태 점수 | 재고 기준 충족 여부 | 비교 의견 |
| --- | --- | --- | --- | --- | --- |
| 후보 1 | 에피클로로히드린 경유 | {{az.steps=2}} | {{az.score=0.994040}} | 충족·보충 | 선정, 글리시딜 에터 경유 |
| 후보 2 | 디클로로프로판올 | {{cand.2.steps=2}} | {{cand.2.score=0.994040}} | 충족·ZINC | 클로로히드린의 아민 치환 |
| 후보 3 | 디브로모프로판올 | {{cand.3.steps=2}} | {{cand.3.score=0.994040}} | 충족·ZINC | 브로모히드린의 아민 치환 |
| 후보 4 | 알릴 에터 에폭시화 | {{cand.4.steps=2}} | {{cand.4.score=0.994040}} | 충족·ZINC | 같은 에폭사이드, 산화제 필요 |
| 후보 5 | 아민 먼저 도입 | {{cand.5.steps=2}} | {{cand.5.score=0.994040}} | 충족·보충 | 같은 출발물질, 결합 형성 순서 반대 |
| 후보 6 | 알릴 클로라이드 | {{cand.6.steps=3}} | {{cand.6.score=0.986553}} | 충족·ZINC | 에피클로로히드린 형성 단계 추가 |

표 6은 AiZynthFinder 두 실행에서 추출한 여섯 개 다단계 후보의 경로 특징, 합성 단계 수, 상태 점수, 재고 기준 충족 여부, 비교 의견을 정리한 것이다. 후보 1부터 5까지는 두 단계로 동일 점수를 갖고, 후보 6은 세 단계로 점수 차이가 있다. 모든 후보는 재고 기준을 충족하였으며, 후보 1은 에피클로로히드린 보충 카탈로그를 포함한다. 단계 수가 같은 후보 간 동점은 화학적 동등성의 근거가 아니며, 후보 선택은 알려진 합성 틀, 단순한 두 단계 구성, 두 단계에 걸친 상대적 정책 지지를 기준으로 이루어졌다.

## 적용 한계 및 불확실성

본 프로젝트는 계산·예측·저장 DB 대조에 기반한 사전 타당성 평가이며, 습식 합성·분석·안전성·약리 시험을 수행하지 않았다. 따라서 계산 모델 간 일치나 물성·환경거동 지표로 합성 성공, 실제 수율, 실험 안전성, 막 투과성, 약효, 독성, 제형 용해도, 환경적 안전성을 입증하였다고 서술할 수 없다.

AiZynthFinder Run 1과 Run 2는 반복 상한과 재고 조건을 동시에 변경하였으므로 개별 효과를 분리 검증할 수 없다. 선정 경로의 템플릿 라벨은 미분류 값(Unrecognized)으로 저장되어 있어 분류 불가 상태임을 나타내며, 이는 결측이 아니다. SynthEx 전략 2는 {{sx2.http=HTTP 400}} 오류로 검토가 중단되었고, Analyst 평가에서는 아지리딘 관련 언급이 있으나 구조 검산 결과 직접 치환으로는 아제티딘 골격이 형성 가능하며 아지리딘 생성에는 다른 결합 형성이 필요하다. 이는 실제 검출된 부산물이 아니며, 검토 실패나 낮은 평가가 구조적 불일치를 의미하지는 않는다.

조건 예측에서는 ASKCOS 첫 조합의 물-NaH 및 DMF-NaH 조합이 발열·수소 발생·열위험 측면에서 검토 대상이며, 제안 온도에서 사고가 발생했다고 단정하지 않는다. Parrot은 이번 실행에서 온도를 예측하지 않았으나, 이것이 모델 기능 자체의 미지원을 의미하지는 않는다. 수율 모델은 조건 성분 정보 없이 반응 SMILES만으로 추론하였고, 조건 예측 결과를 수율 모델에 전달한 것으로 설명하지 않는다.

물질 물성 대조는 EPI Suite 예측값과 DB 수록값을 출처별로 구분하였으나, DB 수록값에는 유추(analogy) 기반 값, 계산 유도(calculated) 기반 값, 웹 UI 문헌 출처 표시이나 측정 조건 미검증인 값, 출처·직접 측정 여부 미확인 값이 혼재한다. SMILES 조회와 CAS 조회 간 WSKOWWIN·VP 출력 차이도 내부 DB 입력 대체 여부가 미확인이다. 이러한 차이는 EPI Suite 전체 성능으로 일반화할 수 없는 소표본 기술적 차이이다.

이질적인 지표들, 즉 AiZynthFinder 상태 점수·정책 확률, SynthEx LLM 열 점 척도 정성 점수, ASKCOS 조건부 확률 곱, Parrot 누적 로그 확률, Yield-BERT·DRFP OOD 원시 진단값·트리 산포·최대 유사도, MOPAC 생성열·궤도 간격·부분전하, Discovery Studio 화면 가림, EPI Suite 물성·환경거동 추정치는 동일 척도의 성능 지표처럼 우열 비교하거나 실험 성공 확률·수율로 환산할 수 없다.

## 결론 및 남은 연구 과제

본 연구는 프로프라놀롤 자유염기의 두 단계 합성 경로에 대해 다중 AI·계산 도구의 출력을 교차 검증하여, 경로·용매의 계산적 일관성과 함께 재고 의존성, 템플릿 미분류, LLM 통신 오류, 위험 조건, 수율 OOD, 기상 단일 배좌, 정성 가림, 물성 DB 출처 한계를 투명하게 식별한 사전 설계 평가 사례로 정리된다. AiZynthFinder와 SynthEx 전략 1의 핵심 결합 형성 순서 일치, ASKCOS와 Parrot의 S2 용매 제안 일치는 계산적 일관성을 보여주나, 이는 실험 성공의 증거가 아니다.

남은 연구 과제로는 문헌·특허·공정 안전성 및 EPI Suite DB 원문 측정 조건 확인, 반응군 적합·조건 포함 수율 모델 검토, 용액·다배좌·이온화(Log D)·전이상태 계산이 있다. 프로프라놀롤은 상온 고체(DB 녹는점 {{epi.propranolol.mp.db=96.00 °C}})이므로 반응계 내 용해 조건에 대한 검토가 필요할 수 있다. 이소프로필아민은 상온 저비점 액체이므로 휘발에 따른 손실 가능성을 고려할 수 있다. 에피클로로히드린은 상온 액체이나 일정 증기압이 있어 관련 검토가 필요할 수 있다.

## 재현성 및 AI 검증 구분

본 보고서의 재현성은 고정된 저장 결과·분석 자료와 이 스킬을 사용하여 같은 근거를 추적해 보고서를 다시 구성하는 범위로 한정된다. 실제 수행한 오프라인 자동 검증(등록 키·필수 항목·자산·근거 사본 대조)만 객관적 학술 평서문으로 기록하며, 정확한 집계는 report-context/coverage.json과 validation/report_number_validation_test.md를 참조할 수 있다. 외부 환경이 필요한 화학 모델 실행 재현과 저장 근거 기반 보고서 재생성은 구별된다. validation/harness_environment_survey.md는 환경 조사이며, 동일 입력·스킬·모델의 실제 하네스 비교 실행 없이는 미수행 상태이다.

## 참고문헌

미국 NLM DailyMed, PROPRANOLOL HYDROCHLORIDE tablet, DESCRIPTION 및 INDICATIONS AND USAGE, https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=c751ee54-27b4-4ed7-829a-ced735c41312

중국 공개특허 CN113511979A, 一种普萘洛尔的合成方法与应用, https://patents.google.com/patent/CN113511979A/zh

NOAA CAMEO Chemicals, Sodium Hydride, Air & Water Reactions 및 Reactivity Profile, https://cameochemicals.noaa.gov/chemical/1489

Q. Yang 외, Explosion Hazards of Sodium Hydride in Dimethyl Sulfoxide, N,N-Dimethylformamide, and N,N-Dimethylacetamide, Organic Process Research & Development (2019), https://doi.org/10.1021/acs.oprd.9b00276

B. M. Trost, The Atom Economy—A Search for Synthetic Efficiency, Science (1991), https://doi.org/10.1126/science.1962206

AiZynthFinder 4.4.1 공식 문서, https://molecularai.github.io/aizynthfinder/

SynthEx 공식 저장소, https://github.com/schwallergroup/synthex/tree/e4ff392ef0e9bdd58799922444901d6e76e5e6fd

ASKCOS v2 FP 공식 소스, https://gitlab.com/mlpds_mit/askcosv2/context_recommender/-/tree/d3422bf7681d6dd62abec214ac2ddbb319d6031f/app/v2

Parrot 공식 커밋, https://github.com/wangxr0526/Parrot/tree/0fb2325567e21011589641544e32427c8244e2a9

EPI Suite Web, https://episuite.dev/EpiWebSuite/#/
