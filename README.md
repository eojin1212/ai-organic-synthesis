# 프로프라놀롤 자유염기 | AI 유기합성학 기말 프로젝트

## 1. 연구 목적 및 표적 물질 선정 이유

본 프로젝트는 **프로프라놀롤 자유염기**(Propranolol free base, CAS `525-66-6`, `C16H21NO2`, SMILES `CC(C)NCC(O)COc1cccc2ccccc12`, RDKit 계산 몰질량 `259.349 g/mol`, EPI Suite 계산 몰질량 `259.351 g/mol`)를 표적 물질로 선정하여, 6개 필수 AI 합성 모델과 3개 추가 계산·시각화·물성 도구의 분석 결과를 교차 검증하고, 저장된 공식 근거 자료와 전용 Skill(`v35`)만으로 학술 보고서를 독립 재현·검증하는 것을 목적으로 한다.

- **선정 이유:** 프로프라놀롤은 비선택적 베타 아드레날린 수용체 차단제로 고혈압, 관상동맥 협심증, 심방세동 심실박동수 조절, 편두통 예방, 본태성 떨림 관리 등에 널리 활용된다(미국 NLM DailyMed 염산염 경구 정제 허가 정보 기준). 분자 구조는 소수성 나프탈렌 고리에 아릴 에터(`Ar–O–CH₂`) 결합과 극성 β-아미노 알코올 측쇄 및 키랄 입체중심이 직렬로 연결되어 있어, 역합성 결합 순서·반응 조건·수율 모델 적용성·전자 구조·입체 접근성·순물질 물성을 다중 도구로 교차 검증하기에 적합하다. 중국 공개특허 `CN113511979A`의 1-나프톨·에피클로로히드린·이소프로필아민 경로를 기준선으로 대조할 수 있으며, 임상 염산염 제제가 아닌 **중성 자유염기**를 전 도구의 공통 기준으로 삼는다.

## 2. 사용 도구 구성 (필수 AI 모델 6종 + 추가 분석 도구 3종)

- **필수 AI 합성 모델 6종:**
  - 역합성 경로 탐색: **AiZynthFinder** (`v4.4.1`), **SynthEx** (`v0.1.0`)
  - 반응 조건 예측: **ASKCOS** (`context_recommender v2 FP`), **Parrot** (`USPTO-Condition`)
  - 수율 모델 적용성 평가: **Yield-BERT** (`rxn_yields v0.0.1`), **DRFP + Random Forest** (`drfp v0.2.6`)
- **추가 분석 도구 3종:**
  - 반경험적 양자화학 전자 특성: **MOPAC** (`v23.2.5`, PM7 기상 단일 배좌)
  - 3차원 입체 접근성 정성 시각화: **BIOVIA Discovery Studio Visualizer 2025** (`Client v25.1.0`)
  - 순물질 물성·환경거동 조회 및 대조: **US EPA EPI Suite Web BETA**

각 도구의 입력, 실행 결과 및 핵심 한계 요약은 [validation/model_execution_summary.csv](validation/model_execution_summary.csv)와 [validation/integrated_analysis.md](validation/integrated_analysis.md)에 정리되어 있다.

## 3. 최종 제출본 및 13차 독립 재현 시험 결과 (`report/solar-12/`, Skill `v35`)

### 최종 제출 보고서 (무수정 Solar Pro 4 원본)

- **최종 Skill 진입 파일 (`v35`):** [skill/synthesis-report/SKILL.md](skill/synthesis-report/SKILL.md)
- **최종 보고서 PDF (19쪽):** [report/solar-12/report.pdf](report/solar-12/report.pdf)
- **최종 보고서 DOCX:** [report/solar-12/report.docx](report/solar-12/report.docx)
- **최종 보고서 Markdown:** [report/solar-12/report.md](report/solar-12/report.md)
- **독립 재현 진행 기록:** [report/solar-12/progress.md](report/solar-12/progress.md)
- **섹션 원본:** `report/solar-12/sections/01.md`~`04.md` (근거 대조용 `.report_bound.md` 포함)
- **최종 Skill `v35` 무결성 및 최종 보고서 SHA-256 기록:** [validation/skill_frozen_v35_info.md](validation/skill_frozen_v35_info.md), [validation/skill_frozen_v35_manifest.json](validation/skill_frozen_v35_manifest.json), [validation/skill_frozen_v35_manifest.csv](validation/skill_frozen_v35_manifest.csv)
- **1~13차 전체 재현 시험 및 한계 기록:** [validation/reproduction_and_limitations.md](validation/reproduction_and_limitations.md)

### 13차 독립 재현 시험 요약

| 항목 | 실측·검증 결과 |
|---|---|
| **최종 Skill 버전** | `v35` (`skill-frozen-v35`, 58/58 Skill 파일 및 62/62 전체 번들 SHA-256 일치) |
| **보고서 생성 모델 / 환경** | `Solar Pro 4` / 하네스 `OpenCode` / Provider `Upstage Console` / 추론 설정 `Max` |
| **자동 검증 상태** | **`PASS`** (`check_all_errors.py` 잔여 오류 **0건**, `check_numbers.py` 201개 고유 등록 근거·13개 자산 통과) |
| **미해결 수치 키** | `report/solar-12/report.md` 내 미해결 `{{...}}` 표식 **0건** (정상 키 전부 실제 수치 치환 완료) |
| **PDF 실제 분량 및 구성** | **19쪽** (상한 23쪽 이내, 검토용 경고 배너 없음), 필수 그림 **7개**, 필수 표 **6개**, 10개 장(`Heading 1`) |
| **실제 자체 수정 횟수** | **4회** (`progress.md` 자동 기록 원본 유지; Skill 2회 중단 지침 초과 사실 명시) |
| **글꼴 크기 실측** | 본문(`Normal`) **10.0 pt**(`md_to_docx.py` 기본값), 목차·소제목(`Heading 2`) **11.0 pt**, 장 제목 **13.0 pt**, 표·캡션 **9.0 pt** |
| **편집 여부** | Solar Pro 4 생성 원본 그대로 무수정 제출 |

### 과거 재현 시험 보존 기록 (참고용)

- **6차 과거 제출 기록 (`report/solar-06/`, 22페이지):** [report/solar-06/report.pdf](report/solar-06/report.pdf), [report/solar-06/progress.md](report/solar-06/progress.md) — 과거 제출본으로 사용되었으나 사후 감사에서 표 1 MOPAC 범위 5항목 오기, 후보 6 점수 모순 등이 확인되어 과거 기록으로 구분 보존.
- **9차 `v24-2` 과거 재현 기록 (`report/solar-08/`, 17페이지, 검토용 출력):** [report/solar-08/report.pdf](report/solar-08/report.pdf), [report/solar-08/validation_summary.md](report/solar-08/validation_summary.md), [validation/skill_frozen_v24_2_info.md](validation/skill_frozen_v24_2_info.md) — 과거 `v24-2` 검증 실패(`FAIL` 2건 오탐 및 별도 사실 오류 3건) 기록 보존.
- **1~12차 전체 실패·개선 이력:** [validation/reproduction_and_limitations.md](validation/reproduction_and_limitations.md)에 누락 없이 수록.

## 4. 저장소 폴더 구성

```text
.
├── README.md
├── .gitignore / .gitattributes
├── skill/synthesis-report/              # 최종 고정 Skill (v35, 총 58개 파일)
│   ├── SKILL.md                         # 보고서 재생성 진입 지침
│   ├── references/                      # 절별 근거·작성 기준 16개 파일 (key-guide.md 포함)
│   └── scripts/                         # 자동 표 조립·수치 검증·DOCX/PDF 변환·회귀 시험 스크립트 41개
├── report/
│   ├── solar-12/                        # [최종 제출본] 13차 Solar Pro 4 독립 재현본 (v35, PASS, 19쪽, 무수정 원본)
│   ├── solar-06/                        # [과거 기록] 6차 실행본 (22페이지)
│   └── solar-08/                        # [과거 기록] 9차 v24-2 검토용 실행본 (17페이지)
├── report-context/                      # 공식 수치 카탈로그(424 keys / 74 core), 자산 색인, 근거 요약
├── report-assets/                       # 본문·보충용 공식 그림 자산 (structures, synthex, mopac, episuite, candidates)
├── results/propranolol/                 # 모델별 정제 표, 분석 메모, 시각화 그림, 공개 허용 원시 결과
├── evidence/                            # 로컬 경로를 제거한 비식별 실행 메타데이터·결과 사본·로그
├── logs/                                # 공개 허용 준비 로그 (submission_preparation*, skill_preparation.log)
└── validation/                          # 통합 분석, 자산 목록, v35/v24-2 SHA-256 manifest, 1~13차 재현·한계 기록
```

## 5. Skill을 활용한 보고서 재현 안내

교수님 또는 평가자가 별도의 복잡한 지침 없이 본 저장소를 기반으로 보고서를 새로 작성하려면, 최종 진입 지침인 **[skill/synthesis-report/SKILL.md](skill/synthesis-report/SKILL.md)**를 지정해 아래와 같이 요청한다.

```text
@skill/synthesis-report/SKILL.md

이 Skill을 참고해서 보고서를 작성해 줘.
```

- 에이전트는 기존 보고서(`report/solar-12/`, `report/solar-06/`, `report/solar-08/` 등)를 열람·복사·재사용하지 않고, 저장된 공식 근거 자료만으로 **신규 출력 폴더(`report/solar-13/` 등 기존 최대 번호 + 1)**에 `sections/01.md`~`04.md`를 새로 작성한 뒤 조립·검증·변환한다.
- 자동 검증이 실패하여 수정 제한에 도달하면 오류를 숨기지 않고 `--review-output` 검토용 출력으로 전환해 `validation_summary.md`와 검토 경고 표지·바닥글이 포함된 DOCX·PDF를 생성한다.

### 필요한 실행 환경 및 표준 명령

- **Python:** Python 3.10 이상 (오프라인 검증: 표준 라이브러리만 사용, `-B -X utf8 -S`)
- **문서 변환 패키지:** `python-docx`, `pymupdf`, `Pillow` (Windows PDF 변환 시 Microsoft Word + `pywin32`, Linux/macOS 시 LibreOffice `soffice` — 상세: [validation/document_conversion_test.md](validation/document_conversion_test.md))
- **외부 API·모델 가중치 불필요:** 보고서 재생성에는 추가 화학 모델 실행이나 체크포인트 다운로드가 필요하지 않다.

```powershell
# 1. 근거·입력 무결성 확인 및 신규 출력 경로 자동 초기화 (NEXT_OUT_DIR 출력)
python -B -X utf8 -S skill/synthesis-report/scripts/build_report_context.py --init-run

# 2. <OUT_DIR>/sections/01.md~04.md 작성 후 자동 표 조립·수치 키 치환·진단
python -B -X utf8 -S skill/synthesis-report/scripts/resolve_fact_keys.py <OUT_DIR>/sections --out <OUT_DIR>/report.md

# 3. 정상 검증 통과(종료 코드 0) 시 공식 수치 검증 및 DOCX·PDF 변환 (허용 상한 23쪽)
python -B -X utf8 -S skill/synthesis-report/scripts/check_numbers.py <OUT_DIR>/report.md
python -B -X utf8 skill/synthesis-report/scripts/md_to_docx.py <OUT_DIR>/report.md --out <OUT_DIR>

# 4. 검증 실패 잔존 시 검토용 출력 전환 (종료 코드 2: FAIL 고지 원고·validation_summary.md·검토용 DOCX/PDF)
python -B -X utf8 -S skill/synthesis-report/scripts/resolve_fact_keys.py <OUT_DIR>/sections --out <OUT_DIR>/report.md --review-output
python -B -X utf8 skill/synthesis-report/scripts/md_to_docx.py <OUT_DIR>/report.md --out <OUT_DIR> --review-output
```

## 6. 저장된 분석 근거 기반 보고서 생성과 전체 화학 분석 모델 재실행의 구분

- **저장된 분석 근거 기반 보고서 재현 (본 저장소에서 즉시 가능):** 이미 실행·검증되어 저장된 `report-context/`(424개 수치 근거, 74개 필수 핵심 근거), `report-assets/`, `results/propranolol/`, `evidence/`, `validation/` 자료와 `skill/synthesis-report/`만으로 새로운 보고서를 독립 작성·조립·검증·변환하는 절차다.
- **전체 화학 분석 모델 재실행 (별도 연산·상용/웹 환경 필요):** `skill/synthesis-report/scripts/run_*.py`는 AiZynthFinder·SynthEx·ASKCOS·Parrot·Yield-BERT·DRFP+RF·MOPAC 실행 이력 보존용 스크립트이며, 실제 재실행 시 별도 GPU/Docker 환경, 모델 가중치, ZINC/USPTO/HTE/AZ 학습 데이터셋, LLM API 키 및 Windows GUI(Discovery Studio Visualizer)·웹 수동 조회(EPI Suite Web BETA)가 필요하다. 보고서 재현 시에는 이 스크립트를 재실행하지 않는다.

## 7. 연구 및 재현성 한계

- **과학적·실험적 한계:**
  - 습식 합성 실험, 공정 안전성 시험, 약효·독성·환경 위해성 실측 검증은 수행하지 않았다. 계산 도구 간 일치가 실험 성공·수율·안전성·약효를 입증하지 않는다.
  - Yield-BERT와 DRFP+RF는 자체 OOD 판정기가 없는 회귀 모델이며, 학습 반응군 불일치(Buchwald–Hartwig HTE / AstraZeneca ELN C–N 커플링 vs 페놀성 O-알킬화·에폭사이드 개환)와 조건 입력 부재로 본 연구의 적용성 평가상 두 단계 모두 **OOD 진단 전용(유효 단계 수율·총수율 산정 불가)**이다.
  - SynthEx 전략 2는 Critic 단계 HTTP 400 오류(`review_failed`) 이후 유지 경로에 대해 Analyst가 `infeasible` 평가를 완료했으며, 말단 확장은 내장 AiZynthFinder를 공유해 독립 이중 경로 검증이 아니다.
  - MOPAC PM7과 Discovery Studio는 동일한 기상 단일 배좌(키랄 3종 R형 단일 배좌, 비키랄 2종; 라세미 혼합물 전체 계산 아님)를 공유하며, 진동수·용액상 다배좌·전이상태·정량 입체 지표는 미계산이다.
  - EPI Suite DB 수록값에는 유추·계산 유도·출처 미확인 값이 혼재하며 순물질 물성 예측을 혼합계 상거동·Log D와 직접 동일시할 수 없다.
- **재현성 및 운영 한계:**
  - 13차 최종 제출본(`report/solar-12/`)은 공식 자동 검증 `PASS`(잔여 오류 0건, 19쪽)에 도달했으나, 스크립트가 자동 기록한 실제 자체 수정 횟수는 **4회**로 Skill의 2회 자체 수정 중단 지침을 초과하였다.
  - OpenCode 세션의 원시 API 요청·응답 로그와 도구 호출 기록은 저장소에 포함되어 있지 않아, 사용자 개입 부재 여부를 저장소 파일만으로 독립 증명할 수는 없다(확인 불가).
  - `md_to_docx.py` 기본 글꼴 크기(`10pt`)와 `SKILL.md` 본문 `11pt` 안내 간 차이가 실측되었으나, 무수정 원본 제출 원칙에 따라 변환기와 제출본을 변경하지 않고 실측값(`10.0 pt`)을 그대로 공개한다.
  - 1~12차 재현 시험에서 발생한 실패·오탐·사실 오류 내역은 숨기지 않고 [validation/reproduction_and_limitations.md](validation/reproduction_and_limitations.md)에 모두 보존하였다.
