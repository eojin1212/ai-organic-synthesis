> 공개 검토용 사본 · 경로만 정리. 과거 환경/계획은 현재 실행 지시가 아님.

# SynthEx 기존 환경 조사 및 유료 API 실행 전 사전 점검 보고서

> 본 문서는 **유료 API 호출 없이** 기존 수업 환경의 `SynthEx` 설치 상태, 코드, 과거 아스피린 실행 기록, 오류 원인, 연동 가능한 LLM 옵션, 예상 호출 횟수 및 비용을 조사하여 정리한 사전 점검 자료입니다. API 키·비밀번호 등 인증 정보는 일절 기록하지 않았습니다.

---

## 1. 설치된 SynthEx 버전 및 코드 상태

- **공식 저장소:** `https://github.com/schwallergroup/synthex/tree/submission`
- **설치 버전:** `synthex 0.1.0` (`synth_env`에 editable 설치, 위치: `<workspace>\synthex\src\synthex`)
- **Git Commit:** `e4ff392ef0e9bdd58799922444901d6e76e5e6fd` (공식 submission 브랜치와 일치)
- **연동 패키지 버전:** `google-genai 3.5.0`, `openai 3.55.0`, `pydantic 2.14.3`, `aizynthfinder 4.4.1`, `rdkit 2023.9.6`
- **로컬 수정 사항 (`git status` 확인):**
  - 수업 중 `src/synthex/application.py`, `src/synthex/artifacts.py`, `src/synthex/integrations/gemini.py` 3개 파일이 수정되어 있음.
  - 특히 `application.py`에서 CLI(`synthex plan`) 실행 시 OpenAI 호환 프록시(`https://factchat-cloud.mindlogic.ai/v1/gateway`, AIMy/FactChat 게이트웨이)로 연결되도록 하드코딩되어 있음.

## 2. SynthEx의 합성 경로 탐색 방식 (초보자용 쉬운 설명)

- **AiZynthFinder와의 차이:**
  - **AiZynthFinder**는 과거 특허에서 뽑아 둔 반응 규칙 사전(USPTO 템플릿) 안에서 골라 조합하는 방식입니다(로컬 무료 실행).
  - **SynthEx**는 거대 언어 모델(LLM)이 화학자처럼 직접 전략을 세우고, 10가지 원자 편집 명령(**ReactionJSON**: 결합 끊기, 결합 만들기 등)으로 합성 경로(**RouteJSON**)를 직접 작성한 뒤, 비평·수정하고 마지막에 사기 어려운 출발물질만 AiZynthFinder로 이어 붙이는(stitching) **5단계 AI 에이전트 파이프라인**입니다.
- **5단계 파이프라인 구조:**
  1. `StrategyGenerator` — 전체 합성 전략 여러 개 제안 (LLM 호출)
  2. `RouteBuilder` — 각 전략을 단계별 ReactionJSON 경로로 구체화 (LLM 호출)
  3. `Critic` & `Editor` — 화학적 오류를 점검하고 수정 반복 (LLM 다회 호출)
  4. `Analyst` — 완성된 경로의 타당성·핵심 단계·위험 요소 평가 (LLM 호출)
  5. `AiZynthFinderLeafCompleter` — 재고에 없는 출발물질을 로컬 AiZynthFinder로 마무리 연결 (로컬 무료)

## 3. 기존 수업 아스피린 실행 기록 및 API 오류 원인

`runs/` 폴더의 3가지 과거 실행 기록을 조사한 결과는 다음과 같습니다.

1. **`runs/aspirin`:** Windows 기본 인코딩(`cp949`)으로 UTF-16/BOM 파일을 읽으려다 `UnicodeDecodeError`로 시작 전 실패.
2. **`runs/aspirin_run`:** 공식 Google Gemini 엔드포인트(`generativelanguage.googleapis.com`)로 호출했으나 **`401 UNAUTHENTICATED (API key not valid)`** 오류로 1단계(`strategies`)에서 실패.
3. **`runs/aspirin_final`:** `tmp_run_plan2.py`를 통해 AIMy/FactChat OpenAI 호환 게이트웨이(`https://factchat-cloud.mindlogic.ai/v1/gateway`, 모델 `gemini-3.1-pro-preview`)로 실행함.
   - `strategies`(11.7초), `routes`(99.2초) 단계까지 **LLM 11회 호출(총 41,779 토큰)** 성공.
   - **`reviewed_routes` 단계에서 `APIStatusError: Error code: 402` (Payment Required — 결제/크레딧 잔액 부족 또는 한도 초과)**가 발생해 중단됨.

## 4. 외부 API 연결 옵션 및 Solar Pro 4 연결 가능 여부

기존 `synthex` 폴더를 전혀 수정하지 않고도, `final-project` 안의 실행 스크립트(`run_synthex_propranolol.py`)에서 `GeminiClient`와 `SynthexPipeline`을 직접 조합하면 아래 3가지 LLM 연결 방식을 선택할 수 있습니다.

| 선택지 | 연결 대상 (Endpoint) | 예상 모델 | 인증 키 존재 여부 *(값 미출력)* | 주의사항 / 리스크 |
| :--- | :--- | :--- | :--- | :--- |
| **옵션 A (Upstage Solar Pro 4)** | `https://api.upstage.ai/v1` (OpenAI 호환) | `solar-pro4` | OpenCode DB에 활성화된 Upstage 인증 존재 (환경변수에는 별도 미설정) | SynthEx가 요구하는 OpenAI `response_format: json_schema (strict: True)` + `tools` 함수 호출을 Upstage API가 완전히 지원하는지 실제 호출 전 미검증. 유료 API 과금 발생. |
| **옵션 B (AIMy / FactChat 게이트웨이 — 기존 수업 방식)** | `https://factchat-cloud.mindlogic.ai/v1/gateway` | `gemini-3.1-pro-preview` 등 | 시스템 환경변수 `AIMY_API_KEY`, `AIMY_GPT_API_KEY` 존재 | 기존 아스피린 실행에서 **`Error code: 402`(크레딧/한도 오류)**가 발생했던 게이트웨이이므로, 현재 크레딧 잔액이 없으면 다시 402 오류가 발생할 수 있음. |
| **옵션 C (Google Gemini 공식 API — 원본 공식 방식)** | Google GenAI (`generativelanguage.googleapis.com`) | `gemini-3.1-pro-preview` 또는 경량 Flash 모델 | 시스템 환경변수 `GEMINI_API_KEY` 존재 | 과거 `runs/aspirin_run`에서 `401 UNAUTHENTICATED`가 났던 이력이 있어 현재 키의 유효성·과금 여부 확인 필요. |
| **옵션 D (유료 API 미호출 / 미실행 기록)** | 로컬 오프라인 데모(`demo/run_demo.py`)만 검증 | 시뮬레이션 | 불필요 (비용 0원) | 교수님 예시처럼 프로프라놀롤에 대해 SynthEx는 유료 API 제약으로 미실행 처리하고 6절·7절에 정직하게 기록. |

## 5. 안전한 호출 제한 설정 및 예상 비용 (승인 전 기준)

기본 `synthex.manuscript.yml` 설정은 `strategy_count=3`, `edit_iteration_limit=6`, `editor_turn_limit=60`으로 매우 커서 한 분자당 수십~수백 회 호출될 위험이 있습니다. 이를 막기 위해 `run_synthex_propranolol.py`에는 다음과 같은 **안전 제한(하드 캡)**을 설계했습니다.

- **안전 설정:** `strategy_count=2`, `route_step_limit=8`, `route_proposal_attempts=2`, `edit_iteration_limit=1`, `editor_turn_limit=8`, `max_attempts=2`, `timeout_seconds=120`
- **강제 차단 안전장치 (Circuit Breaker):** 스크립트 차원에서 총 LLM 호출 횟수가 **최대 20회**를 넘으면 즉시 중단하도록 코드로 제한.
- **예상 호출 횟수:** 약 **7 ~ 17회** (전략 1회 + 경로 2~4회 + 비평/수정 2~10회 + 분석 2회 + 로컬 AiZynthFinder 0회)
- **예상 토큰 수:** 약 **25,000 ~ 70,000 토큰** (기존 아스피린 11회 = 41,779 토큰 기준 추정)
- **예상 비용 (추정치):**
  - 경량 모델 기준: 약 **$0.01 ~ $0.10** (약 15 ~ 150원)
  - Pro / Solar Pro 4 급 기준: 약 **$0.10 ~ $0.80** (약 150 ~ 1,200원, 요금제·재시도에 따라 변동 가능)
