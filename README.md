# 프로프라놀롤 자유염기 | AI 유기합성학 기말 프로젝트

## 1. 연구 목적 및 프로프라놀롤 선정 이유

본 프로젝트는 **프로프라놀롤 자유염기**(Propranolol free base, CAS `525-66-6`, `C16H21NO2`, SMILES `CC(C)NCC(O)COc1cccc2ccccc12`, RDKit 계산 몰질량 `259.349 g/mol`)를 대상으로 6개 AI 합성 모델과 3개 보충 계산·시각화·물성 도구의 출력을 교차 검증하고, 저장된 공식 근거와 전용 Skill만으로 학술 보고서를 독립 재현·검증하는 것을 목적으로 한다.

- **선정 이유:** 프로프라놀롤은 비선택적 베타 차단제로 고혈압·협심증·심방세동·편두통 예방·가족성 본태성 떨림 등에 널리 쓰이며(미국 NLM DailyMed 염산염 정제 라벨 기준), 나프탈렌 아릴 에터와 이차 알코올·이차 아민 측쇄 및 입체중심을 함께 지녀 역합성·조건·수율·전자·입체·물성 다중 검증에 적합하다. 중국 공개특허 `CN113511979A`의 1-나프톨·에피클로로히드린·이소프로필아민 경로와 구조적 대조가 가능하다. 임상 제제인 염산염(Propranolol HCl)과 분석 대상인 중성 자유염기를 구별하여 평가한다.

## 2. 사용 도구 구성 (6개 AI 도구 + 3개 보충 분석 도구)

- **필수 AI 합성 도구 6종:**
  - 역합성 경로 탐색: **AiZynthFinder** (`v4.4.1`), **SynthEx** (`v0.1.0`)
  - 반응 조건 예측: **ASKCOS** (`context_recommender v2 FP`), **Parrot** (`USPTO-Condition`)
  - 수율 모델 적용성 평가: **Yield-BERT** (`rxn_yields v0.0.1`), **DRFP + Random Forest** (`drfp v0.2.6`)
- **보충 분석 도구 3종:**
  - 양자화학 전자 특성: **MOPAC** (`v23.2.5`, PM7 기상 단일 배좌)
  - 입체 접근성 정성 시각화: **BIOVIA Discovery Studio Visualizer 2025** (`Client v25.1.0`)
  - 순물질 물성·환경거동 비교: **US EPA EPI Suite Web BETA**

각 도구의 입력, 실행 결과 및 핵심 한계 요약은 [validation/model_execution_summary.csv](validation/model_execution_summary.csv)와 [validation/integrated_analysis.md](validation/integrated_analysis.md)에 정리되어 있다.

## 3. 저장소 폴더 구성

```text
.
├── README.md
├── .gitignore / .gitattributes
├── skill/synthesis-report/              # 최종 고정 Skill (skill-frozen-v24-2, 총 58개 파일)
│   ├── SKILL.md                         # 보고서 재생성 진입 지침
│   ├── references/                      # 절별 근거·작성 기준 16개 파일 (key-guide.md 포함)
│   └── scripts/                         # 검증·자동 표 조립·DOCX/PDF 변환·이력 스크립트 41개
├── report/
│   ├── solar-06/                        # [최종 제출 보고서] 6차 Solar Pro 4 독립 실행본 (22페이지, 무수정 원본)
│   └── solar-08/                        # [최신 Skill 9차 독립 재현 증빙] skill-frozen-v24-2 실행본 (17페이지, 검토용 출력)
├── report-context/                      # 공식 수치 카탈로그(424 keys / 74 core), 자산 색인, 근거 요약
├── report-assets/                       # 본문·보충용 공식 그림 자산 (structures, synthex, mopac, episuite, candidates)
├── results/propranolol/                 # 모델별 정제 표, 분석 메모, 시각화 그림, 공개 허용 원시 결과
├── evidence/                            # 로컬 경로를 제거한 비식별 실행 메타데이터·결과 사본·로그
├── logs/                                # 공개 허용 준비 로그 (submission_preparation*, skill_preparation.log)
└── validation/                          # 통합 분석, 자산 목록, 고정 Skill SHA-256 manifest, 1~9차 재현·한계 기록
```

## 4. 최종 제출 보고서 및 최신 Skill 독립 재현 증빙

### 최종 제출 보고서 (`report/solar-06/`, 6차 독립 실행 원본)

- **최종 PDF (22페이지):** [report/solar-06/report.pdf](report/solar-06/report.pdf)
- **최종 DOCX:** [report/solar-06/report.docx](report/solar-06/report.docx)
- **최종 Markdown:** [report/solar-06/report.md](report/solar-06/report.md)
- **진행 기록 및 섹션 원본:** [report/solar-06/progress.md](report/solar-06/progress.md), `report/solar-06/sections/01.md`~`04.md`
- **선정 이유:** `report/solar-06/`은 Solar Pro 4가 기존 보고서를 복사하지 않고 독립 실행하여 당시 자동 검증(`resolve_fact_keys.py`, `check_numbers.py`, `md_to_docx.py`)을 통과해 22페이지 정식 보고서(표지·목차·6장 구조·그림 7개·표 6개 완전, 검토 경고 배너 없음)로 생성에 성공한 원본 산출물이다. 별도 수동 교정을 거친 로컬 검토본(`final-reviewed`)은 제출 대상에서 제외하고 무수정 AI 독립 실행본을 최종 제출본으로 확정하였다.

### 최신 고정 Skill 9차 독립 재현 증빙 (`report/solar-08/`)

- **9차 검토용 PDF (17페이지):** [report/solar-08/report.pdf](report/solar-08/report.pdf)
- **9차 검토용 DOCX:** [report/solar-08/report.docx](report/solar-08/report.docx)
- **9차 검토용 Markdown:** [report/solar-08/report.md](report/solar-08/report.md)
- **자동 검증 요약 (잔여 오류·영향 범위·변환 결과):** [report/solar-08/validation_summary.md](report/solar-08/validation_summary.md)
- **9차 진행 기록 및 섹션 원본:** [report/solar-08/progress.md](report/solar-08/progress.md), `report/solar-08/sections/01.md`~`04.md`
- **고정 Skill 버전 기록 및 SHA-256 Manifest:** [validation/skill_frozen_v24_2_info.md](validation/skill_frozen_v24_2_info.md), [validation/skill_frozen_v24_2_manifest.json](validation/skill_frozen_v24_2_manifest.json)
- **1~9차 전체 재현 시험 및 과학적 한계 상세 기록:** [validation/reproduction_and_limitations.md](validation/reproduction_and_limitations.md)
- **9차 실행 결과 요약:** 현재 저장소에 포함된 최종 고정 Skill(`skill-frozen-v24-2`, 실행 전후 58/58 파일 SHA-256 완전 일치)로 신규 OpenCode 세션에서 Solar Pro 4가 독립 실행하여 17페이지(그림 7개·표 6개·목차 11/11 일치) 전체 산출물을 생성하였다. 자동 검증은 `FAIL`(잔여 2건: `yield-interpretation`, `epi-interpretation`)로 기록되었으며, 정밀 감사 결과 해당 2건은 검증기 정규식 오탐으로 확인되었으나 별도의 실제 사실 오류(Parrot S1 3순위 용매 오기, 표 1 SynthEx 전략 2 평가 여부 오기, 통합절 DRFP 학습군 오기)와 1장 제목 누락이 확인되어 검토용 재현 증빙으로 투명하게 수록한다.

## 5. Solar Pro 4를 이용한 보고서 생성 방법 (평가·독립 재현 안내)

> **평가자·교수님 실행 안내:** 본 GitHub 링크와 함께 **“이 Skill을 참고해서 보고서를 작성해 줘.”**라고 요청하면, 에이전트는 **[skill/synthesis-report/SKILL.md](skill/synthesis-report/SKILL.md)를 직접 열고** 저장된 공식 근거 자료만으로 **새로운 출력 폴더(`report/solar-09/` 등 기존 최대 번호 + 1)에 새 보고서를 작성·조립·변환**해야 한다.
> - 기존 보고서(`report/solar-06/`, `report/solar-08/` 등 `report/` 하위 기존 출력물)를 **열람·복사·재사용하거나 기존 보고서 요약만으로 작업을 종료하지 않는다.**
> - 자동 검증 오류가 반복되거나 수정 횟수 제한(최대 2회)에 도달하더라도 요약·오류 보고만으로 종료하지 않고, 아래 **검토용 출력 절차(`--review-output`)**로 전환하여 실제 `report.md`, `report.docx`, `report.pdf`, `progress.md`, `validation_summary.md` 산출물까지 생성한다.

### 필요한 실행 환경 및 의존성

- **Python:** Python 3.10 이상 (검증 환경: Python 3.14.6, Windows 11)
- **문서 변환 패키지:** `python-docx`, `pymupdf`, `Pillow` (Windows 기본 PDF 변환 시 Microsoft Word + `pywin32`, Linux/macOS 또는 대체 환경 시 LibreOffice `soffice` — 상세: [validation/document_conversion_test.md](validation/document_conversion_test.md))
- **외부 API·AI 모델 가중치 불필요:** 보고서 재생성에는 추가 모델 실행, 대용량 체크포인트, 외부 API 호출이 필요하지 않다.

### 표준 실행 절차

1. **근거·입력 일괄 검증 (읽기 전용):**
   ```text
   python -B -X utf8 -S skill/synthesis-report/scripts/build_report_context.py
   ```
2. **새 출력 폴더(`report/solar-NN/`, 기존 최대 번호 + 1)에 섹션 원고 작성:**
   - [skill/synthesis-report/references/key-guide.md](skill/synthesis-report/references/key-guide.md)와 [report-context/evidence_brief.md](report-context/evidence_brief.md)를 기준으로 `<OUT_DIR>/sections/01.md`~`04.md`와 `<OUT_DIR>/progress.md`를 작성한다.
   - 확정 데이터 표 5종(`TAB-3`, `TAB-4`, `TAB-5`, `TAB-6`, `TAB-1`)은 독립 행에 `{{TABLE:TAB-N}}` 표식으로 삽입한다.
3. **표 자동 조립·키 치환·엄격 검증:**
   ```text
   python -B -X utf8 -S skill/synthesis-report/scripts/resolve_fact_keys.py <OUT_DIR>/sections --out <OUT_DIR>/report.md
   ```
4. **정상 검증 통과 시 (종료 코드 `0` → 최종 검증본 출력):**
   ```text
   python -B -X utf8 -S skill/synthesis-report/scripts/check_numbers.py <OUT_DIR>/report.md
   python -B -X utf8 skill/synthesis-report/scripts/md_to_docx.py <OUT_DIR>/report.md --out <OUT_DIR>
   ```
5. **최대 2회 자체 수정 후에도 오류가 남거나 동일 오류가 반복될 때 (검토용 출력 절차 전환):**
   ```text
   python -B -X utf8 -S skill/synthesis-report/scripts/resolve_fact_keys.py <OUT_DIR>/sections --out <OUT_DIR>/report.md --review-output
   python -B -X utf8 skill/synthesis-report/scripts/md_to_docx.py <OUT_DIR>/report.md --out <OUT_DIR> --review-output
   ```
   분량은 가능하면 22페이지 이내로 작성하고 허용 상한 **23쪽**을 준수한다.

## 6. 정상 출력과 검토용 출력의 차이

| 구분 | 정상 출력 (검증 `PASS`) | 검토용 출력 (`--review-output`, 검증 `FAIL`) |
|---|---|---|
| 학술적 자동 검증 상태 | `PASS` (`0 diagnostics`, `check_numbers.py` 통과) | `FAIL` — 미검증·부분 검증 (오류 숨김·`PASS` 위장 금지) |
| 스크립트 종료 코드 | `0` | `2` (조립·변환 불가 시 `1`, 기존 원고·실패 사유 보존) |
| 생성 산출물 | `report.md`, `report.docx`, `report.pdf`, `progress.md` | 위 4종 + **`validation_summary.md`** (잔여 오류 위치·유형·원인·과학적 영향 범위·변환 상태) |
| 표지·바닥글 표시 | 정식 보고서 표지 (경고 배너 없음) | 1쪽 붉은색 `[검토용 미검증·부분 검증 보고서 — 자동 검증 FAIL]` 고지 박스 + 전 쪽 `[검토용 미검증·부분 검증본]` 바닥글 |
| 미해결 표식·미등록 수치 | 허용되지 않음 (통과 불가) | 임의 추정·조작 금지, 원고 표식 그대로 보존 후 `validation_summary.md`에 기록 |

## 7. 기존 분석 자료 기반 보고서 재현과 전체 AI 모델 재실행의 차이

- **보고서 재현 (본 저장소 범위):** 이미 실행·검증되어 저장된 `report-context/`, `report-assets/`, `results/propranolol/`, `evidence/`, `validation/` 자료와 `skill/synthesis-report/`만으로 새로운 보고서를 독립 작성·검증·변환하는 절차다.
- **전체 AI 모델 재실행 (별도 환경 필요):** `skill/synthesis-report/scripts/run_*.py`는 AiZynthFinder·SynthEx·ASKCOS·Parrot·Yield-BERT·DRFP+RF·MOPAC 실행 이력 보존용 코드이며, 재실행 시 별도 GPU/Docker 환경, 모델 가중치, ZINC/USPTO/HTE/AZ 데이터셋, LLM API 키 및 Windows GUI(Discovery Studio)·웹 조회(EPI Suite)가 필요하다. 보고서 생성 시 이 스크립트를 재실행하지 않는다.

## 8. 재현성 및 과학적 검증의 한계

- **과학적 한계:** Yield-BERT와 DRFP+RF는 학습 반응군 불일치(Buchwald–Hartwig HTE / AstraZeneca ELN C–N 커플링 vs 페놀성 O-알킬화·에폭사이드 개환) 및 조건 정보 부재로 두 단계 모두 **OOD 진단 전용(유효 수율·총수율 산정 불가)**이다. SynthEx 전략 2는 통신 오류(`HTTP 400`, `review_failed`) 후 유지 경로가 `infeasible`로 평가되었으며 말단 확장은 내장 AiZynthFinder를 공유해 독립 이중 검증이 아니다. MOPAC PM7과 Discovery Studio는 동일 기상 단일 R형 배좌를 공유하며 전이상태·정량 입체 지표는 미계산이다. EPI Suite DB 수록값에는 유추·계산 유도·출처 미확인 값이 혼재한다. 계산 도구 간 일치가 실제 실험 성공·수율·안전성·약효를 입증하지 않는다.
- **재현성 및 제출본 한계:** 6차 최종 제출본(`report/solar-06/`) 실행 당시의 `SKILL.md` 등 6개 파일은 후속 개선으로 덮어써져 정확한 바이트 복구가 불가하며, 6차 본문 내 표 1 MOPAC 범위 5항목 오기·후보 6 상태 점수 모순·`sx1.steps` 의미 혼용 및 지침투 잔존이 확인되었다. 9차 최신 Skill 증빙(`report/solar-08/`) 역시 자동 검증 2건 오탐 외에 본문 사실 오류 3건·1장 제목 누락·수정 횟수 제한 초과 기록이 남아 있으며, OpenCode 세션의 원본 API·도구 호출 로그는 저장소에 부재하다. 모든 오류와 한계 내역은 [validation/reproduction_and_limitations.md](validation/reproduction_and_limitations.md)에 숨김 없이 기록하였다.
