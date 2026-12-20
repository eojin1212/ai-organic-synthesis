# 이전 SynthEx 분석 보완 메모

> 본 문서는 4단계에서 수행한 프로프라놀롤 SynthEx 분석의 해석을 보다 엄밀하고 객관적으로 보완하기 위해 별도로 작성한 메모입니다. 기존의 원본 SynthEx 출력(`raw/synthex_run/*`)과 이전 6개 모델의 결과 파일은 수정하지 않았습니다.

---

## 1. 전략 2 Review 단계의 부분 실패 명시

- 전략 2는 `review_failed`였다. 9번째 응답의 도구 요청 한 건과 10번째 호출의 `BadRequestError (Error code: 400)`는 Editor 후속 턴과 부합한다. 호출별 역할명과 도구 실행 상세 및 정확한 원인은 로그에서 확인되지 않는다.
- 전략 1은 Critic 검토를 정상 통과(`ok`)했고, 전략 2는 리뷰 실패 후 기존 생성 경로를 유지한 채 Analyst와 Stitcher 단계가 이어서 수행되었습니다.

## 2. AiZynthFinder와 SynthEx 경로 일치의 의미 한계

- AiZynthFinder(Run 2, 후보 1)와 SynthEx(전략 1 전략층)가 모두 동일한 2단계 경로(에피클로로히드린 + 1-나프톨 → 1-나프틸 글리시딜 에터 → + 이소프로필아민 → 프로프라놀롤)를 제시한 것은 **두 AI 모델 간 결과의 일관성**을 보여줄 뿐, **실제 실험에서의 합성 성공이나 수율을 입증하지 않습니다.**

## 3. SynthEx 3단계 확장 경로(`stitched_routes`)의 비독립성

- SynthEx 전략 1의 3단계 ZINC 완성 경로(알릴 클로라이드 + mCPBA → 에피클로로히드린 추가)는 **SynthEx 내부의 `AiZynthFinderLeafCompleter`가 동일한 로컬 AiZynthFinder(`uspto + zinc`)를 호출해 연결한 결과**입니다.
- 따라서 3단계 확장 경로가 AiZynthFinder Run 1 후보 6과 일치하는 것은 두 모델의 완전히 독립적인 교차 검증 결과로 볼 수 없습니다.

## 4. AiZynthFinder 점수와 SynthEx Analyst 점수의 비비교성

- AiZynthFinder 상태 점수는 재고 충족 비율과 최대 깊이로 계산하며 정책 확률은 대상 분자에 대한 템플릿 사전 확률이다. SynthEx Analyst는 종합·타당성·친환경성을 별도 항목으로 정성 평가했다.
- 상태 점수는 탐색 경로의 깊이와 재고 충족을, Analyst는 전략층의 품질과 예상 위험 등을 평가했다. 공통된 실험 성과 척도나 수율 보정 근거는 없다.

### 전략 2의 고리화: 원문과 사후 검산

- `analyses.json`의 아지리딘 언급은 모델의 위험 예측이다. 저장된 아미노클로로히드린에서 염소 결합 탄소로 이어지는 경로는 O7–C6–C8 또는 N4–C5–C6–C8이다. 각각 직접 폐환 시 에폭사이드 또는 아제티딘 골격에 해당한다. 이탈하는 Cl은 고리에 포함되지 않는다. 실제 생성·우세·중합은 확인되지 않았다.

## 5. RDKit 구조 검증의 한계

- `synthex_rdkit_verification.json`에서 통과한 RDKit 검증은 분자 SMILES 파싱, 연결 연속성, 형식적 원자 수 차이를 확인한 **구조적·전산적 무결성 점검**일 뿐, **실제 실험에서의 반응 진행 가능성, 선택성, 수율, 안전성을 보장하지 않습니다.**

## 6. 총 토큰 차이(`20,049` 토큰)의 Thinking 토큰 여부 (원본 확인 → 추정 표기)

- `synthex_run/manifest.json` 및 `synthex_execution_metadata.json`의 원본 메타데이터 확인 결과, `synthex/src/synthex/integrations/gemini.py`의 OpenAI 호환 어댑터는 응답에서 `prompt_tokens`(`34,496`), `completion_tokens`(`5,230`), `total_tokens`(`59,775`)만 수집하며 `thought_tokens` 필드는 `None`(`0`)으로 기록됩니다.
- 즉, 원본 응답 메타데이터에 별도의 `thought_tokens` 세부 항목이 저장되지 않았으므로, **`total_tokens - input_tokens - output_tokens = 20,049` 토큰이 실제로 Gemini 3.1 Pro의 내부 추론(Thinking) 토큰인지 여부는 직접 확인 불가능하며 추정 사항으로만 기록**합니다.

## 7. 실제 AIMy 차감 크레딧 및 추가 과금 여부 (미확인 상태 기록)

- 게이트웨이 모델 단가표(입력 $2/1M, 출력·추론 $12/1M) 기준 참고 환산 원가는 약 $0.37 수준으로 계산되지만, **이번 실행으로 실제로 차감된 정확한 AIMy 크레딧 수치와 추가 과금 발생 여부는 사용자가 AIMy 계정 크레딧 관리 화면을 직접 확인하기 전까지 "미확인" 상태로 기록**합니다.
