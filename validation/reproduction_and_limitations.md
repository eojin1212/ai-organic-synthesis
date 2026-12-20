# 독립 재현 시험 이력, 검증 결과 및 과학적·재현성 한계 기록

본 문서는 프로프라놀롤 자유염기 AI 유기합성 분석 보고서 생성 Skill(`skill/synthesis-report/`)을 대상으로 수행한 **1~13차 Solar Pro 4 독립 재현 시험**의 실제 기록, 최종 제출본(**13차 `report/solar-12/`, `skill-frozen-v35`**)과 과거 주요 기록(`report/solar-06/`, `report/solar-08/`)의 검증 결과, 그리고 확인된 오류와 한계를 사실 그대로 정리한 공식 기록이다.

- 자동 검증 실패를 `PASS`로 변경하거나 확인된 사실 오류·한계를 숨기지 않는다.
- 21-2차에 직접 오류를 교정·편집한 로컬 검토본(`report/final-reviewed/`, 21쪽)은 **내부 검토 참고용으로만 사용하고 GitHub 최종 제출본에서는 제외**하였다(로컬 원본은 미삭제 보존).

---

## 1. 1~13차 독립 재현 시험 요약

| 차수 | 실행 폴더 | 실행 일시 (KST) | 자동 검증 상태 | 산출물 생성 상태 | 핵심 결과 및 실패·중단 원인 |
|---|---|---|---|---|---|
| **1차** | `report/solar-01/` (최초) | 2026-12-20 | `FAIL` (69건) | 미생성 (`sections`만) | `resolve_fact_keys.py` 69건(`bare` 45, `conditions-row` 12 등) 실패, 수정 2회 소진 중단. **주의:** 3차(20-6차) 실행이 같은 폴더에 덮어써 최초 1차 원고 파일은 유실(당시 해시·진단 기록만 로컬 이력 보존). |
| **2차** | `report/solar-02/` | 2026-12-20 22:32~22:42 | `FAIL` (3건) | 미생성 (`sections`만) | `23.2.5에서` 3단 버전 유니코드 경계 결함(2건) + 비표적 CAS 맨숫자(1건)로 실패; 원문/조립행 정보 부재로 반복 추론 후 중단. 이후 자동 표 조립(`report_tables.py`) 및 상세 진단 도입. |
| **3차** | `report/solar-01/` (20-6차) | 2026-12-20 23:24~23:36 | `PASS` (당시 기준) | `report.md` 생성 (후속 변환 22쪽) | 최초 통과본(로컬 `review-local/solar-20-6-preserved/` 보존). 별도 시각·학술 감사에서 그림 번호 불일치(`그림 6~9` vs `4~7`), 표 6(`TAB-1`) 누락, 프로프라놀롤 녹는점 DB/예측 혼동, 백틱·일본어 혼입 등 다수 결함 발견 → 로컬 검토본 `final-reviewed`(21쪽) 작성 후 제출본에서는 제외. |
| **4차** | `report/solar-04/` | 2026-12-21 00:39~00:41 | `PASS` (당시 기준) | MD·DOCX·PDF 생성 (20쪽) | Skill 1차 보완 후 독립 실행 완료. |
| **5차** | `report/solar-05/` | 2026-12-21 01:11~01:29 | `PASS` (당시 기준) | MD 생성 후 환경 수정 뒤 DOCX·PDF 생성 | 초기 `-S` 플래그 및 `pywintypes` 경로 문제로 7단계 변환 실패 기록 → `md_to_docx.py` 호출 지침 수정 후 변환 성공. |
| **6차 (과거 제출 기록)** | `report/solar-06/` | 2026-12-21 01:45~01:51 | `PASS` (6차 당시 Skill 기준) | MD·DOCX·PDF 완료 (22쪽, 그림 7·표 6) | 과거 최종 제출본으로 기록되었던 6차 원본(보존). 사후 정밀 감사에서 표 1 MOPAC 범위 5항목 오기, 후보 6 점수 모순, `sx1.steps` 오용, 문체 한계 확인(아래 §2). |
| **7차** | `report/solar-03/` | 2026-12-21 02:17~02:20 | `FAIL` (잔여 4건) | 미생성 (`sections`만) | 결번 폴더(`solar-03`)에 실행. 1차 96건 수정 후 2차에서 4건(`candidate` 1, `context` 2, `ds-panel` 1 — 스크립트 오탐 포함) 잔여, 수정 2회 한계로 검증 단계에서 중단(`report.md`·DOCX·PDF 미생성). |
| **8차** | `report/solar-07/` | 2026-12-21 02:30~02:35 | `FAIL` (잔여 1건) | 미생성 (`sections`만) | `기존 최대 번호 + 1` 규칙 적용. `03.md:33` `epi-interpretation` 1건으로 검증 단계에서 중단(`report.md`·DOCX·PDF 미생성). |
| **9차 (과거 v24-2 기록)** | `report/solar-08/` | 2026-12-21 02:58~03:01 | `FAIL` (잔여 2건 — 2건 모두 오탐) | 검토용 MD·DOCX·PDF·요약 완료 (17쪽, 그림 7·표 6) | `skill-frozen-v24-2`(58/58 SHA-256 일치) 독립 실행 기록(보존). 검토용 출력 절차로 전체 산출물 생성 성공. 단, 자동 검증 2건 오탐 외 별도 사실 오류 3건·1장 제목 누락·수정 횟수 초과 기록 확인(아래 §4). |
| **10차** | `report/solar-09/` (로컬 보존) | 2026-12-21 03:34~03:36 | `PASS` (당시 v26 기준) | MD·DOCX·PDF 생성 (16쪽) | `v26` Skill 기반 실행(로컬 보존). 분량 단축 및 과학적 심층 해석 보강 필요로 후속 개선 진행. |
| **11차** | `report/solar-10/` (로컬 보존) | 2026-12-21 04:08~04:10 | `FAIL` (잔여 74건) | 검토용 MD·DOCX·PDF·요약 생성 | `v29` Skill 실행(로컬 보존). `bare` 63건 등 수치 키 부담 집중 및 선택 그림 중복 배치로 `FAIL` → v32 자동 근거 연결 도입 계기. |
| **12차** | `report/solar-11/` (로컬 보존) | 2026-12-21 04:35~04:44 | `FAIL` (잔여 18건) | 검토용 `report.md`만 생성(DOCX·PDF 실패) | `v32` Skill 실행(로컬 보존; `progress.md`에 `v24-2` 오기). `bare` 0건 달성했으나 TAB-8 등록 캡션 누락이 15건 연쇄 오류와 DOCX·PDF 변환 중단을 유발, S1 공통 용매·`pm.conformers` 오탐 및 과학적 표현 오류(EF 오역 등) 확인 → v35 안정화 계기. |
| **13차 (최종 제출본)** | **`report/solar-12/`** | **2026-12-21 05:14~05:16** | **`PASS` (0 diagnostics, 공식 검증 통과)** | **MD·DOCX·PDF·진행 기록 완료 (19쪽, 그림 7·표 6)** | **최종 고정 Skill(`skill-frozen-v35`, 58/58 SHA-256 일치)로 OpenCode / Upstage Console / Solar Pro 4(Reasoning: Max)에서 무수정 원본 생성 완료. 최종 제출본으로 확정.** 단, 실제 자체 수정 횟수 **4회**(2회 지침 초과) 및 변환기 본문 10pt 실측은 아래 §7에 투명하게 기록. |

---

## 2. 6차 최종 제출 보고서(`report/solar-06/`) 검증 결과 및 확인된 오류·한계

### 2.1 성공 사항
- Solar Pro 4 독립 실행으로 `report.md`(73,132 B, 176개 고유 키), `report.docx`(3,275,421 B), `report.pdf`(1,889,217 B, **총 22쪽**, 그림 7개·표 6개, 표지·목차 6개 장 완전 일치, 경고 배너 없음)를 무수정 원본으로 확보하였다.

### 2.2 6차 실행 당시 Skill 6개 파일의 정확한 복구 불가
- 6차 실행 당시 `SKILL.md`의 SHA-256은 `863E35175BB24DFD34D4A885FD725BE978EAB9CBE43FBE95063DB7BC2F911AFE`였으나, 로컬 작업공간·백업(`.local-history/`, `review-local/`)·`.git/objects` 전수 조사 결과 해당 해시 파일은 존재하지 않는다(`.git` 인덱스에는 `00:09:46` 시점의 이전 버전 `93448168...`만 존재).
- 전체 58개 Skill 파일 중 **52개 파일**(`references/` 14개, `scripts/` 38개)은 6차 실행 이전(`<= 2026-12-21 01:27:34`) 이후 변경되지 않아 6차 당시 상태 그대로 보존되어 있으나, **6개 파일**(`SKILL.md`, `references/tool-summary.md`, `references/candidates.md`, `scripts/epi_evidence.py`, `scripts/check_all_errors.py`, `scripts/test_context_workflow.py`)은 6차 이후(`02:03~02:26`) 덮어써져 정확한 바이트 복구가 불가능하다. 임의 재구성으로 동일 버전을 주장하지 않고 복구 불가 사실을 명시한다.

### 2.3 6차 보고서에서 확인된 과학적 오류 및 문체상 한계
1. **표 1 MOPAC PM7 5종 수치 범위 오류 5항목 ([report/solar-06/report.md:L41](../report/solar-06/report.md)):**
   바로 뒤 표 4(`mopac_quantum_summary.csv` 자동 조립)의 실제 5종 최솟값~최댓값과 5개 항목 모두 불일치한다.

   | 항목 | 6차 보고서 표 1 오기 | 실제 5종 정확한 범위 (표 4 기준) |
   |---|---|---|
   | 생성열 (HOF) | `-61.31424 ~ -15.25495 kcal/mol` | **`-61.31424` (프로프라놀롤) ~ `-5.28159 kcal/mol` (1-나프톨)** |
   | HOMO | `-8.508 ~ -8.653 eV` *(대소 역전 + 범위 누락)* | **`-10.806` (에피클로로히드린) ~ `-8.508 eV` (프로프라놀롤)** |
   | LUMO | `0.371 ~ 3.591 eV` | **`-0.470` (1-나프톨) ~ `3.591 eV` (이소프로필아민)** |
   | HOMO–LUMO 간격 | `8.183 ~ 11.177 eV` | **`8.139` (프로프라놀롤) ~ `12.880 eV` (이소프로필아민)** |
   | 쌍극자 모멘트 | `1.681 ~ 2.067 D` | **`0.512` (에피클로로히드린) ~ `2.067 D` (프로프라놀롤)** |

2. **AiZynthFinder 후보 6 상태 점수 모순 ([report/solar-06/report.md:L285](../report/solar-06/report.md)):**
   바로 아래 표 6(L295)에 후보 6(알릴 클로라이드, 3단계)의 상태 점수가 `0.986553`으로 수록되어 있음에도, 본문에서 `"모든 후보의 상태 점수가 0.994040로 같은 것은 재고 충족이 공통 조건임을 보여 주며"`라고 전 후보 동점으로 오서술하였다(실제는 후보 1~5만 `0.994040` 동점).
3. **등록 키 의미 오용 및 괄호 중복:**
   - L81: 전략 1의 핵심 단계 수 키(`{{sx1.steps=2}}`)를 SynthEx 전체 전략 개수로 혼용(`"이 실행은 전략 2개로 진행했으며"`).
   - L83·L85: `ok({{sx1.status=ok}})`, `review_failed({{sx2.status=review_failed}})` 동일 값 앞·뒤 괄호 중복.
4. **문체상 한계 (작성 지침투 잔존):**
   - `"표 수치는 산문에서 반복하지 않는다."` 3회 노출(L121·L195·L242), `"본문에서는 시각화 화면이라는 용어를 사용한다."`(L208), `"(좌·우 배치나 점선 화살표는 없다)"`(L87), `"~서술하지 않는다"` / `"~분류하지 않는다"` 방어적 지침투(L7·L236·L240·L271), 소제목 내 그림 번호 직접 표기(`### 선정된 경로와 그림 2`, L61).

---

## 3. 7·8차 중단 이후 보고서 생성 정책 개선 및 고정 검증 (`skill-frozen-v24-2`)

- **배경:** 7차(`solar-03`)·8차(`solar-07`)에서 자동 검증 오류(각 4건·1건)가 남아 수정 횟수 한계에 도달하자 `report.md` 자체가 생성되지 않아 평가자가 결과물을 확인할 수 없는 문제가 발생하였다.
- **개선 내용 (과학적 검증 기준 무약화):**
  - `resolve_fact_keys.py` 및 `md_to_docx.py`의 기본 엄격 모드를 100% 유지하면서, 별도 `--review-output` 검토용 출력 절차를 신설하였다.
  - 최대 2회 자체 수정 또는 동일 오류 반복으로 수정이 종료되면 `--review-output`으로 전환하여 `report.md`, `report.docx`, `report.pdf`, `progress.md`, `validation_summary.md`를 생성하되, **종료 코드 `2`**, **1쪽 붉은색 `[검토용 미검증·부분 검증 보고서 — 자동 검증 FAIL]` 고지 박스**, **전 쪽 바닥글 `[검토용 미검증·부분 검증본]`**, **`validation_summary.md`의 학술적 검증 상태 vs 파일 생성 상태 분리 판정**을 강제하였다. 미해결 표식·미등록 수치는 추정·조작하지 않는다.
- **고정 전 회귀 시험 통과:**
  - `build_report_context.py` (읽기 전용): **PASS** (`31 manifest rows / 84 files, 26 mapped copies`, `9 tools / 74 core / 424 keys`)
  - `test_context_workflow.py`: **30/30 통과** (기존 과학적 오류 탐지 전부 유지 + 정상/검토용 출력/생성 불가 경로 회귀 시험 포함)
  - `test_report_tools.py --word`: **8/8 통과** (Windows Word COM 정상 변환 + 23쪽 상한/24쪽 거부 + `--review-output` 변환·배너·바닥글·무조작 시험 포함)
  - 8차 원고(`report/solar-07/sections`) 임시 경로 실전 시험에서 엄격 모드 거부(`exit 1`)와 검토용 16쪽 DOCX·PDF·`validation_summary.md` 생성(`exit 2`) 확인 후 `skill-frozen-v24-2`로 고정하였다([validation/skill_frozen_v24_2_manifest.json](skill_frozen_v24_2_manifest.json)).

---

## 4. 9차 최신 고정 Skill 독립 재현(`report/solar-08/`) 정밀 감사 결과

### 4.1 버전 일치 및 산출물 생성 성공
- 실행 전후 `skill/synthesis-report/` 전체 **58/58개 파일이 `skill-frozen-v24-2` SHA-256 manifest와 100% 일치**하였다(불일치 0건).
- 기존 보고서 폴더 덮어쓰기 0건, 기존 보고서 산문 복사 정황 없음(`solar-06`·`final-reviewed`와 60자 초과 산문 0/62 일치; 타 회차와의 일치 5~6행은 `references/*.md`의 고정 참고문헌 서지).
- 검토용 출력 절차로 **17쪽 PDF, 그림 7개, 표 6개, 목차 11/11 쪽수 일치, 미해결 키 0건, 깨진 글자·원시 Markdown 기호 0건**의 전체 산출물 9개 파일 생성에 성공하였다.
- `solar-06`의 핵심 오류였던 표 1 MOPAC 5종 범위 오류, 후보 6 상태 점수 모순, `sx1.steps` 의미 혼용은 모두 해소되었다.

### 4.2 자동 검증 `FAIL` 2건의 실제 오탐 판정 및 근거 (상태는 `FAIL` 그대로 보존)
1. **`yield-interpretation` (`report/solar-08/sections/02.md:23`, `report.md:101`) — 검증기 오탐:**
   - **원문:** `"최대 Tanimoto 유사도는 학습 DRFP 이진 지문 기준 S1과 S2 모두 1 미만이며, 이는 비트 패턴이 학습 반응과 같지 않다는 보조 관찰일 뿐 검증된 OOD 임계값이나 유사도별 오차 보정이 있는 것은 아니다."`
   - **원인·근거:** `check_all_errors.py:L307`의 정규식 `(?:Tanimoto|유사도)[^.!?]{0,42}(?:1\s*미만|<\s*1)`가 부정·한정 문맥 예외 없이 문자열 자체를 매칭함. 공식 근거(`skill/synthesis-report/references/yields.md:L27`)의 `"1 미만은 비트 패턴이 같지 않다는 뜻일 뿐이다. … 검증된 OOD 임계값이나 유사도별 오차 보정이 없으며"`와 과학적으로 일치한다.
2. **`epi-interpretation` (`report/solar-08/sections/03.md:37`, `report.md:153`) — 검증기 오탐 (지침투 문체 유발):**
   - **원문:** `"...DB 끓는점 31.76 °C는 상온(섭씨 25도, 1기압)에서 액체 상태를 유지하는 값보다 높아 상온에서 저비점 액체로 존재한다. ... 에피클로로히드린을 고체 출발물질로 분류하거나 이소프로필아민의 끓는점이 상온보다 낮다고 서술해서는 안 된다."`
   - **원인·근거:** `epi_evidence.py:L127`의 정규식이 부정 종결(`~서술해서는 안 된다`)에 대한 음의 전방탐색이 없어 마지막 문장의 `"이소프로필아민의 끓는점이 상온보다 낮"`에 매칭됨. 과학적 내용(DB BP `31.76 °C` > 상온 `25 °C`, 상온 저비점 액체) 자체는 공식 근거(`references/episuite.md:L33-L35`)와 일치하나, 금지된 방어적 지침투 문장 노출이 오탐을 유발하였다.

### 4.3 9차 보고서에서 추가 발견된 실제 사실 오류·구조 결함 및 절차 위반
자동 검증을 통과한 영역에서도 수동 정밀 감사를 통해 아래 실제 오류가 확인되었다.
1. **Parrot S1 3순위 용매 오기 및 1순위 누락 ([report/solar-08/report.md:L69](../report/solar-08/report.md)):** 본문에 `"Parrot은 S1 상위 세 후보에 대해 각각 2순위 아세톤, 3순위 tert-뷰탄올을 용매로 예측하였고"`라고 기재했으나, 바로 아래 표 2(L78) 및 원본 `conditions_top3_comparison.csv` 기준 **S1 Parrot 1~3순위는 `물(O)` → `아세톤` → `DMF`**이다(`tert-뷰탄올`은 S2 3순위).
2. **SynthEx 전략 2 평가 여부 오기 ([report/solar-08/report.md:L33](../report/solar-08/report.md)):** 표 1 한계 열에 `"전략 2 평가 불가"`라고 기재했으나, 실제로는 Critic **검토 실패(`review_failed`, `HTTP 400`)** 후 유지된 최초 경로에 대해 Analyst가 **`infeasible`(2/10·1/10·4/10)로 평가를 완료**하였다.
3. **DRFP+RF 학습 반응군 오서술 ([report/solar-08/report.md:L173](../report/solar-08/report.md)):** 통합 분석 절에서 `"두 모델 모두 Buchwald-Hartwig C-N 커플링 반응군을 학습하였으며"`라고 서술했으나, DRFP+RF 학습군은 **AstraZeneca ELN C–N 커플링**(아릴 트리플레이트 기질 포함)이며 `references/yields.md`에서 HTE 기질·단일 기전으로 일반화하지 않도록 명시되어 있다.
4. **MOPAC 표 1 요약 부정확 ([report/solar-08/report.md:L39](../report/solar-08/report.md)):** `"프로프라놀롤 기하 수렴 미확인"`으로 요약했으나, 원본(L109)은 `L-BFGS HERBERTS TEST WAS SATISFIED IN BFGS`(전체 노름 `0.19758`) 충족이며 EF 중심 기존 파서의 불리언 플래그만 거짓이다.
5. **1장 제목 누락 및 참고문헌 인용 불일치:** `sections/01.md`에 `## 연구 배경과 선정 이유` 장 제목이 누락되어 2쪽 상단 배경 문단과 그림 1이 장 제목 없이 배치되고 목차가 `1. 연구 방법`부터 시작한다. 또한 참고문헌에 수록된 `NOAA CAMEO Chemicals`, `Q. Yang 외 (2019)`가 본문 NaH 위험 서술에서 인용 연결되지 않았다.
6. **수정 횟수 제한 초과 기록:** `report/solar-08/progress.md`에 `수정 횟수: 5회 이상 (반복 수정 시도와 검토용 출력 절차 전환)`으로 기록되어 있어, Skill의 최대 2회 자체 수정 제한을 초과한 뒤 검토용 절차로 전환했음을 확인하였다.

---

## 5. 기록 보존 및 검증 범위의 한계

- **최초 1차 원고 덮어쓰기:** 20-6차(3차) 실행이 `report/solar-01/`에 저장되면서 최초 1차 실패 원고 5개 파일은 덮어써져 복구 불가하다(20-3차 진단 집계 및 당시 해시 기록만 로컬 이력 보존).
- **원본 API·도구 호출 로그 부재:** 별도 OpenCode 세션에서 수행된 Solar Pro 4의 실제 API 요청·응답 로그, 파일 열람(read tool) 이력, 9차 “5회 이상”의 정확한 수정 횟수는 저장소에 보존되어 있지 않아 저장소 파일만으로 독립 실행 전 과정을 100% 증명할 수는 없다.
- **수동 교정본(`final-reviewed`) 제외:** 21-2차에 사람이 직접 교정·편집한 `report/final-reviewed/`(21쪽)는 로컬 검토 자료로만 보존하고, AI 독립 실행 원칙에 따라 GitHub 최종 제출본에서 제외하였다.

---

## 6. 최종 제출본(`report/solar-06/`) 및 9차 증빙(`report/solar-08/`) SHA-256 목록

### 6차 최종 제출 보고서 (`report/solar-06/`, 8개 파일)

| 파일 | 크기 (Bytes) | SHA-256 |
|---|---:|---|
| `report/solar-06/report.md` | 73,132 | `C13C8CBAFEF965BFBCD9CF6119117C63B8863B27EAF52034706E22EB4328BCBB` |
| `report/solar-06/report.docx` | 3,275,421 | `A7D122195EC7D795B24A1CE3AF58F33BD22AAD225C8CE010BE453F71CB7AD236` |
| `report/solar-06/report.pdf` | 1,889,217 | `DE306837626BBF448E5D6151553F3D538027F79FBDC49F1A8C678A30220987A3` |
| `report/solar-06/progress.md` | 459 | `BE70621239D075EA4CC2453A2BB9B1F07D4E343B741655AFF842325D06B1F655` |
| `report/solar-06/sections/01.md` | 22,006 | `BB854507AAC2A1602E2AA821705C66A7F345BD896CD7465C6DB053F82D8F3A1E` |
| `report/solar-06/sections/02.md` | 12,284 | `475DCD6B41C23E58CB71317FD98D54F326D08B69F680B6E222D860F1322E6034` |
| `report/solar-06/sections/03.md` | 16,498 | `FA75AC922157E41CF6506E5B0817F706B7F09BE98215F35160AEDF345B8E53BA` |
| `report/solar-06/sections/04.md` | 13,044 | `01B5D133078FE50CDE664362A9234D45DE106F88DC7AF8CDF39164D7543D8454` |

### 9차 최신 고정 Skill 독립 재현 증빙 (`report/solar-08/`, 9개 파일)

| 파일 | 크기 (Bytes) | SHA-256 |
|---|---:|---|
| `report/solar-08/report.md` | 53,910 | `490DBDC7150FAAA73F15ABF9F590F6FD89F96E7C80B0279264913E7C6CA851E2` |
| `report/solar-08/report.docx` | 3,268,833 | `EB0527D6B13FE4C06EF05D274F1EBBB2F1197C6A69E0F576C8CBC5B56B8DFE5B` |
| `report/solar-08/report.pdf` | 1,689,203 | `E776C21355EB4CB8DB10A6EBBB88DE3213D6DD8A0FC934A832F17ACECB90F3DE` |
| `report/solar-08/progress.md` | 3,800 | `A3BD10BF17E755337FEF1FC1D7DBED18C1CBED4FF66CA690DD7291DAFDE167E1` |
| `report/solar-08/validation_summary.md` | 4,200 | `158A7ABF92EE86E9AE811376F0C6F75F0EC3F47BB1EBE1DFAF4BE4B20CB384A4` |
| `report/solar-08/sections/01.md` | 14,261 | `AF45D619DBD04176438A6876409BFF8A1563552B6BAA177069AB3693229183F6` |
| `report/solar-08/sections/02.md` | 7,810 | `6C4C6C803EA561AF5637253F84622B9127C82BA150DEE8219EB13168FC7DEECD` |
| `report/solar-08/sections/03.md` | 12,267 | `29AE619D2AD8EACA513491C90FA2013D6072A75DC93DD4594F84AE6497ACCE87` |
| `report/solar-08/sections/04.md` | 9,984 | `348B3DC77DB68CE1EA7AAFE7FA5A276D89E13F337EDE4F7B31B7C9622FE70A07` |

---

## 7. 13차 최종 제출본(`report/solar-12/`, `skill-frozen-v35`) 검증 결과 및 한계

### 7.1 실행 환경 및 최종 확정 사유
- **실행 환경:** OpenCode 하네스, Provider `Upstage Console`, 모델 `Solar Pro 4` (추론 설정 `Max`), 최종 고정 Skill `skill-frozen-v35` ([validation/skill_frozen_v35_info.md](skill_frozen_v35_info.md)).
- **무결성 및 자동 검증 통과:**
  - 활성 `skill/synthesis-report/` 전체 **58/58개 파일** 및 `report-context/` 포함 **62/62개 파일**이 `skill-frozen-v35` SHA-256 manifest와 100% 일치한다.
  - `check_numbers.py report/solar-12/report.md`: **PASS** (`201 distinct marked facts, 13 assets`, `.report_bound.md` 근거 대조 일치).
  - `check_all_errors.py --keys report/solar-12/sections`: **PASS** (`0 diagnostics`).
  - `report/solar-12/report.md` 내 미해결 `{{...}}` 표식 **0건** (조립 단계에서 정상 키 전부 실제 수치 치환 완료).
  - 실제 생성 산출물: **PDF 19쪽** (상한 23쪽 이내, 검토용 경고 배너 없음), **그림 7개**, **표 6개**, **10개 장(`Heading 1`)** 완전 구성.
- **무수정 원본 제출:** Solar Pro 4가 생성한 `report/solar-12/` 원본(`report.md`, `report.docx`, `report.pdf`, `progress.md`, `sections/01.md~04.md`)을 일체 수동 수정하지 않고 최종 제출본으로 확정하였다.

### 7.2 확인된 한계 및 미검증 사항 (투명 공개)
1. **자체 수정 횟수 제한 초과 (`4회 > 2회`):** [report/solar-12/progress.md](../report/solar-12/progress.md)와 `.run_state.json`에 스크립트가 자동 기록한 실제 자체 수정 횟수는 **4회**(`validation_runs: 5`)로, Skill의 최대 2회 자체 수정 중단 지침을 초과하여 수정을 계속한 뒤 최종 `PASS`에 도달하였다. 이 기록은 수정하거나 은폐하지 않고 원본 그대로 유지한다.
2. **사용자 개입 부재의 독립 증명 불가 (확인 불가):** 13차 실행은 사용자 개입 없는 독립 재현으로 수행되었으나, OpenCode 세션의 원시 API 요청·응답 로그 및 도구 호출 기록은 저장소에 포함되어 있지 않아 저장소 파일만으로 사용자 개입 부재를 암호학적으로 독립 증명하는 것은 불가하다.
3. **본문 글꼴 크기 실측 차이 (`10pt` vs `11pt`):** `SKILL.md`는 "본문 11pt 서식 유지"를 안내하나, 기존 변환기 `md_to_docx.py`의 기본 본문 설정이 `size=10`이어서 실제 `report/solar-12/report.docx` 및 `report.pdf`의 본문(`Normal`)은 **10.0 pt**, 목차·소제목(`Heading 2`)은 **11.0 pt**, 장 제목(`Heading 1`)은 **13.0 pt**, 표·캡션은 **9.0 pt**로 렌더링되었다. 무수정 원칙에 따라 변환기나 제출본을 재가공하지 않고 실측 결과를 그대로 기록한다.
4. **권장 분량 하한 대비 19쪽:** 권장 분량(약 20~22쪽, 상한 23쪽)보다 1쪽 짧은 19쪽이나, 필수 그림 7개·표 6개·10개 장과 핵심 74개·확장 201개 근거가 모두 포함되고 상한 23쪽을 준수하였다.
5. **과학적·실험적 한계:** 본 보고서는 저장된 계산·예측 근거의 교차 검증 결과이며, 습식 합성 실험, 공정 안전성 시험, 약효·독성·환경 위해성 실측 검증은 수행하지 않았다.

### 7.3 최종 제출 보고서(`report/solar-12/`, 10개 파일) SHA-256 목록

| 파일 | 크기 (Bytes) | SHA-256 |
|---|---:|---|
| `report/solar-12/report.md` | 54,240 | `54e3767eeb22f5fbe4dd85357b19919c4f0abc239fed61e25ebdd41a103de690` |
| `report/solar-12/.report_bound.md` | 60,254 | `1ce459894f91e7cb96e8daab476af2c63c8f30a53562eaf31b90f44276106c80` |
| `report/solar-12/report.docx` | 3,272,847 | `bc19382f05c5bf4f2088cd68d1cf1263fe810780335c1dc2b95bb02212eef08c` |
| `report/solar-12/report.pdf` | 1,737,621 | `99024387c75e4cc512db5d4a7ee19419a56e9caee5d07371e9609eda08efa4c8` |
| `report/solar-12/progress.md` | 652 | `cf8edf4f911b81c02982ee0c33e567dc8840d9aea7003943208195493f4075bc` |
| `report/solar-12/.run_state.json` | 540 | `2074074c6006bd28b43e901b7c6f9af1264cc1007a5a4c415fe17320e5b63639` |
| `report/solar-12/sections/01.md` | 18,947 | `3da77adc3780152604dd316754781510931212a3be68ef718051e534cb62f2a3` |
| `report/solar-12/sections/02.md` | 9,473 | `fc124a68084b84b8115c13ed73253a16761ee401c9f6f38d2778127086b822d2` |
| `report/solar-12/sections/03.md` | 14,052 | `ba8efbbc66aa4714354d0c7581b69b28326d9e0c084b2fed4387c45e8ed5494e` |
| `report/solar-12/sections/04.md` | 8,597 | `fc5635d676ad54a63297bce7dbbe577274ced6cc0446499ac6c81a35bb01340b` |
