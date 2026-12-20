> 공개 검토용 사본 · 경로만 정리. 과거 환경/계획은 현재 실행 지시가 아님.

# EPI Suite 공식 웹 베타 물성 예측 및 ASKCOS 반응 조건 연계 분석 메모

> **실행 및 검증 상태:** **사용자 웹 베타 수동 조회 완료(2026-12-18) · 원본 20개 파일 무결성 및 구조 일치 검증 완료(`20/20 통과`) · 예측값·DB 수록값·계산값 구분 및 ASKCOS 조건 비교·시각화 완료**
>
> - 공식 웹사이트: `https://episuite.dev/EpiWebSuite/#/` (US EPA Public Domain, 로컬 설치판과 구별됨)
> - 웹·모듈 버전 문자열: **확인 불가** (내보낸 원본 CSV·DOCX 파일에 EPI Suite 웹 베타 버전 문자열 및 개별 모듈 버전이 수록되지 않음)
> - 작업 분담: **사용자**가 공식 웹 베타에서 5개 물질 × 2종 조회(SMILES·CAS) = 10회 수동 조회 후 CSV·DOCX 총 20개 원본 파일을 저장하고 웹 UI 화면 출처([episuite_ui_reference_notes.md](../../../validation/episuite_ui_reference_notes.md))를 별도 기록했으며, **AI**가 원본 파일을 수정 없이 읽어 검증·추출·기술적 차이 계산·ASKCOS 연계 비교·시각화를 수행했습니다.

---

## 1. 원본 20개 파일 검증 요약 및 데이터 출처 구분 원칙

검증 스크립트([verify_episuite_results.py](../../../skill/synthesis-report/scripts/verify_episuite_results.py), [epi_evidence.py](../../../skill/synthesis-report/scripts/epi_evidence.py))를 통해 `results/propranolol/raw/episuite/`의 20개 파일을 점검한 결과([episuite_file_verification.csv](../tables/episuite_file_verification.csv)):

- **파일 존재 · 손상 · 중복:** 5개 물질 × 2가지 조회 방식(SMILES, CAS) × 2가지 형식(CSV, DOCX) = **20개 파일 모두 존재, 손상 0건, 중복 0건**, CSV 10개 모두 `Status = success`, `Error = ""` 확인.
- **이중 확장자 원본 보존 기록:** `propranolol_smiles.csv.csv`와 `propranolol_smiles.docx.docx`는 저장 시 이중 확장자가 붙어 있으나 파일 내부는 정상적인 CSV 및 DOCX이며, 원본 보존 원칙에 따라 이름을 바꾸거나 수정하지 않았습니다.
- **RDKit 구조 및 중성 자유염기 입력 일치 확인:** 20개 파일 모두 기존 합성 경로([route_reactions.json](../raw/route_reactions.json)) 및 MOPAC 입력과 Canonical SMILES, 정규화 분자식, 분자량(±0.02 g/mol 이내), 중성 단일 분자(`charge=0`, `fragments=1`)가 100% 일치했습니다.
  - **프로프라놀롤 자유염기 확인:** `propranolol_cas.csv`에서 `CAS = 525-66-6`, `Name = PROPRANOLOL`, `Molecular Formula = C16H21N1O2`, `MW = 259.3511 g/mol`로 확인되어 **프로프라놀롤 염산염(CAS 318-98-9, C16H22ClNO2, MW 약 295.8 g/mol)이 아닌 중성 자유염기 구조**가 조회되었음이 확인되었습니다. 단, 이는 계산 입력 구조의 확인이며 실제 수용액 내 pH 의존적 이온화나 염 형태 제형의 물성과는 구별됩니다.
- **CSV와 DOCX 간 정밀도 차이:** 10쌍(CSV vs DOCX)에서 **수치 모순은 0건**이며, 모든 차이는 표시 반올림 차이입니다. CSV는 전체 IEEE 754 부동소수점 정밀도(예: `132.7578887939453 °C`, `1717.2503662109375 mg/L`)를 저장하는 반면, DOCX는 소수점 3자리 또는 유효숫자 4자리 과학적 표기(예: `132.758`, `1.717e+3`)로 반올림해 출력합니다. 본 분석의 모든 파생 계산은 전체 정밀도가 보존된 CSV를 기준으로 수행했습니다.
- **데이터 출처 및 값 유형 4단계 구분 원칙 (원본 CSV·DOCX + [episuite_ui_reference_notes.md](../../../validation/episuite_ui_reference_notes.md) 근거):**
  1. **예측값 (Predicted / `ESTIMATED`):** EPI Suite 모델(`MPBPWIN`, `KOWWIN`, `WSKOWWIN`, `WaterNT` 등)이 산출한 추정치입니다.
  2. **DB 수록값 (`Experimental` 열 수록값):** 원본 CSV·DOCX의 `Experimental ...` 열에 수록된 값으로, 내보내기 파일 자체에는 문헌 출처(`Reference`)와 측정 조건이 포함되지 않습니다. 사용자 웹 UI 별도 기록([episuite_ui_reference_notes.md](../../../validation/episuite_ui_reference_notes.md))을 대조한 결과 다음과 같이 세분합니다.
     - **웹 UI 문헌 출처 표시 DB 수록값 (원문·측정 조건 미검증):** 프로프라놀롤 Log Kow (`3.48`, `AVDEEF,A (1997)`), 프로프라놀롤 수용해도 (`61.7 mg/L`, `MCFARLAND,JW ET AL. (2001)`), 1-나프톨 Log Kow (`2.85`, `HANSCH,C ET AL. (1995)`), 에피클로로히드린 Log Kow (`0.45`, `DENEER,JW ET AL. (1988)`), 에피클로로히드린 수용해도 (`65,900 mg/L`, `YALKOWSKY,SH & DANNENFELSER,RM (1992)`), 이소프로필아민 Log Kow (`0.26`, `HANSCH,C ET AL. (1995)`). 원문 문헌과 온도·pH·제형 등 측정 조건은 직접 검증하지 않았습니다.
     - **비직접 측정 DB 수록값 — 유추(analogy) 기반:** 1-나프톨 녹는점 (`95.00 °C`, `Phenols slope analogy`), 이소프로필아민 녹는점 (`-95.13 °C`, `Amine slope analogy`). `Experimental` 칸에 표시되나 직접 측정된 실험값이 아닙니다.
     - **비직접 측정 DB 수록값 — 계산 유도(calculated):** 에피클로로히드린 녹는점 (`-57.20 °C`, `Physprop calculated - based upon VP / Water Sol data`). 역시 직접 측정된 실험값이 아닌 DB 내 계산 유도값입니다.
     - **출처 미확인 DB 수록값:** 웹 UI 기록에 출처가 확인되지 않은 나머지 `Experimental` 열 항목(프로프라놀롤 MP `96.00 °C`, 1-나프톨 BP `288.00 °C`·VP `2.740e-4 mmHg`, 에피클로로히드린 BP `116.11 °C`·VP `16.40 mmHg`, 이소프로필아민 BP `31.76 °C`·VP `580.00 mmHg` 등)은 출처와 직접 측정 여부 모두 미확인입니다.
  3. **실험값 (독립 검증된 직접 실측값):** 본 분석에서는 원문 문헌과 측정 조건을 직접 검증한 독립 실험값을 확보하지 않았으므로, `Experimental` 열 수치를 일괄적으로 검증된 실험값으로 단정하지 않습니다.
  4. **계산값 (Calculated / Derived):** 본 분석 스크립트에서 CSV 수치를 이용해 산출한 파생 지표(`예측값 − DB 수록값` 차이, 절대차, `CAS/SMILES` 비율) 및 위 DB 내 계산 유도값(에피클로로히드린 MP)을 구분하여 표기합니다.

---

## 2. 5개 물질 EPI Suite 물성 추출 결과 (SMILES 조회 vs CAS 조회)

상세 CSV: [episuite_property_comparison.csv](../tables/episuite_property_comparison.csv) · 환경거동 포함 전체 대조 CSV: [episuite_environment_outputs.csv](../../../validation/episuite_environment_outputs.csv)  
시각화: [episuite_mp_bp_comparison.png](../figures/episuite_mp_bp_comparison.png) ([SVG](../figures/episuite_mp_bp_comparison.svg))

| 물질 (CAS) | 녹는점 MP (°C)<br>예측 / DB수록* | 끓는점 BP (°C)<br>예측 / DB수록* | Log Kow (무차원, log10)<br>예측 / DB수록* | WSKOWWIN 수용해도 (mg/L)†<br>예측(SMILES) / 예측(CAS) | WaterNT 수용해도 (mg/L)†<br>예측(SMILES = CAS) | DB 수용해도*†<br>(mg/L) | 증기압 VP (mmHg, 25 °C)‡<br>예측(SMILES) / 예측(CAS) / DB* |
|---|---|---|---|---|---|---|---|
| **1-나프톨**<br>(`90-15-3`) | 67.72 / **95.00**<sup>a</sup> | 282.86 / **288.00**<sup>u</sup> | 2.6888 / **2.85**<sup>r</sup> | 1,545.48 / **955.39** | 1,244.50 | N/A | 6.933e-4 / 2.735e-4 / **2.740e-4**<sup>u</sup> |
| **에피클로로히드린**<br>(`106-89-8`) | -58.39 / **-57.20**<sup>c</sup> | 123.37 / **116.11**<sup>u</sup> | 0.6262 / **0.45**<sup>r</sup> | 35,801.44 / **86,443.38** | 64,047.29 | **65,900.00**<sup>r</sup> | 13.47 / 18.58 / **16.40**<sup>u</sup> |
| **1-나프틸 글리시딜 에터**<br>(`2461-42-9`) | 87.04 / **N/A** | 318.99 / **N/A** | 2.7896 / **N/A** | 180.92 / **180.92** | 45.29 | N/A | 1.796e-4 / 1.796e-4 / **N/A** |
| **이소프로필아민**<br>(`75-31-0`) | -83.69 / **-95.13**<sup>a</sup> | 47.27 / **31.76**<sup>u</sup> | 0.2702 / **0.26**<sup>r</sup> | 821,466.00 / **736,994.06** | 653,787.75 | N/A | 325.77 / 590.44 / **580.00**<sup>u</sup> |
| **프로프라놀롤 (자유염기)**<br>(`525-66-6`) | 132.76 / **96.00**<sup>u</sup> | 386.48 / **N/A** | 2.5974 / **3.48**<sup>r</sup> | 1,293.10 / **136.94** | 1,717.25 | **61.70**<sup>r</sup> | 3.820e-8 / 9.438e-8 / **N/A** |

*\*DB수록* 구분(근거: [episuite_ui_reference_notes.md](../../../validation/episuite_ui_reference_notes.md)): <sup>r</sup>웹 UI 문헌 출처 표시 DB 수록값(원문·측정 조건 미검증), <sup>a</sup>유추(analogy) 기반 비직접 측정 DB 수록값, <sup>c</sup>계산 유도(calculated) 비직접 측정 DB 수록값, <sup>u</sup>웹 UI 출처 및 직접 측정 여부 미확인 DB 수록값. `MP`, `BP`, `Log Kow`, `WaterNT`의 예측값은 5개 물질 모두 SMILES 조회와 CAS 조회에서 표시 정밀도 기준 일치했습니다.*  
*†수용해도(WSKOWWIN·WaterNT·DB)의 원본 CSV 열 단위는 `mg/L`이며, 온도·pH·제형 조건은 원본 CSV 헤더에 명시되지 않았습니다.*  
*‡증기압(VP)의 원본 CSV 열 단위는 `mmHg at 25 °C`이며, 예측값은 `Pa at 25 °C` 열(`Pa/mmHg ≈ 133.322`)도 함께 수록되어 있습니다.*

### SMILES 조회 vs CAS 조회 간 `WSKOWWIN`·`VP` 출력 차이 관찰 및 해석 한계

시각화: [episuite_solubility_smiles_vs_cas.png](../figures/episuite_solubility_smiles_vs_cas.png) ([SVG](../figures/episuite_solubility_smiles_vs_cas.svg))

- **조회 간 동일하게 관찰된 예측값 (`KOWWIN`, `MPBPWIN MP·BP`, `WaterNT`):** 5개 물질 모두 SMILES 조회와 CAS 조회에서 예측값이 동일하게 출력되었습니다.
- **조회 간 차이가 관찰된 예측값 (`WSKOWWIN`, `MPBPWIN Vapor Pressure`):** DB 수록값이 존재하는 4개 물질에서는 SMILES 조회와 CAS 조회의 `WSKOWWIN` 수용해도 및 `VP` 예측값이 다르게 출력되었습니다. 다만 **내보낸 요약 CSV·DOCX 파일에는 중간 입력값 대체 이력이 기록되지 않으므로, CAS 조회 시 DB 값이 실제 입력으로 대체되었는지 여부와 각 항목(Log Kow, MP, BP)의 개별 기여도는 확인되지 않았습니다.**
  - **프로프라놀롤 (`525-66-6`):** CAS 조회에 DB Log Kow(`3.48`, 예측 `2.5974`)와 DB MP(`96.00 °C`, 예측 `132.76 °C`)가 수록되어 있으며, `WSKOWWIN` 예측값은 SMILES `1,293.10 mg/L`에서 CAS `136.94 mg/L`로 변동(계산 비율 `CAS/SMILES = 0.1059`, 약 9.4배 차이)했고 DB 수용해도(`61.70 mg/L`)와의 격차가 줄어든 형태로 출력되었습니다. 예측 VP는 `3.820e-8 → 9.438e-8 mmHg (25 °C)`로 변동했으며, `WaterNT`는 두 조회 모두 `1,717.25 mg/L`로 동일했습니다.
  - **1-나프톨 (`90-15-3`):** CAS 조회에 DB Log Kow(`2.85`, 예측 `2.6888`), DB MP(`95.00 °C`, 유추 기반), DB BP(`288.00 °C`)가 수록되어 있으며, `WSKOWWIN`은 `1,545.48 → 955.39 mg/L`(계산 비율 `0.6182`), 예측 VP는 `6.933e-4 → 2.735e-4 mmHg (25 °C)`(DB `2.740e-4 mmHg`)로 출력되었습니다.
  - **에피클로로히드린 (`106-89-8`):** CAS 조회에 DB Log Kow(`0.45`, 예측 `0.6262`), DB MP(`-57.20 °C`, 계산 유도), DB BP(`116.11 °C`, 예측 `123.37 °C`)가 수록되어 있으며, `WSKOWWIN`은 `35,801.44 → 86,443.38 mg/L`(계산 비율 `2.4145`), 예측 VP는 `13.47 → 18.58 mmHg (25 °C)`(DB `16.40 mmHg`)로 출력되었습니다.
  - **이소프로필아민 (`75-31-0`):** CAS 조회에 DB Log Kow(`0.26`, 예측 `0.2702`), DB MP(`-95.13 °C`, 유추 기반), DB BP(`31.76 °C`, 예측 `47.27 °C`)가 수록되어 있으며, `WSKOWWIN`은 `821,466.00 → 736,994.06 mg/L`(계산 비율 `0.8972`), 예측 VP는 `325.77 → 590.44 mmHg (25 °C)`(DB `580.00 mmHg`)로 출력되었습니다.
  - **대조 사례 — 1-나프틸 글리시딜 에터 (`2461-42-9`):** CAS 내보내기에서 비교 물성 DB 칸이 모두 비어 있고(`N/A`), SMILES 조회와 CAS 조회의 `WSKOWWIN` (`180.92 mg/L`)과 `VP` (`1.796e-4 mmHg, 25 °C`) 예측값이 표시 정밀도 기준 일치했습니다.

---

## 3. 예측값과 데이터베이스 수록값 차이 비교 (기술적 비교)

상세 CSV: [episuite_prediction_errors.csv](../tables/episuite_prediction_errors.csv)

| 물성 (모듈, 단위) | 물질 | 예측값 (`ESTIMATED`) | DB 수록값 (`EXPERIMENTAL` 칸) | 차이 (예측 − DB, 계산값) | 절대차 (계산값) | DB 출처 및 측정 성격 ([UI 기록](../../../validation/episuite_ui_reference_notes.md)) |
|---|---|---:|---:|---:|---:|---|
| **녹는점 MP**<br>(`MPBPWIN`, °C) | 1-나프톨 | 67.72 | 95.00 | -27.28 | **27.28** | 비직접 측정(유추): `Phenols slope analogy` |
| | 에피클로로히드린 | -58.39 | -57.20 | -1.19 | **1.19** | 비직접 측정(계산 유도): `Physprop calculated - based upon VP / Water Sol data` |
| | 1-나프틸 글리시딜 에터 | 87.04 | N/A | N/A | **N/A** | DB 수록값 없음 (N/A) |
| | 이소프로필아민 | -83.69 | -95.13 | +11.44 | **11.44** | 비직접 측정(유추): `Amine slope analogy` |
| | 프로프라놀롤 (자유염기) | 132.76 | 96.00 | +36.76 | **36.76** | DB 수록값 (UI 출처·직접 측정 여부 미확인) |
| **끓는점 BP**<br>(`MPBPWIN`, °C) | 1-나프톨 | 282.86 | 288.00 | -5.14 | **5.14** | DB 수록값 (UI 출처·직접 측정 여부 미확인) |
| | 에피클로로히드린 | 123.37 | 116.11 | +7.26 | **7.26** | DB 수록값 (UI 출처·직접 측정 여부 미확인) |
| | 1-나프틸 글리시딜 에터 | 318.99 | N/A | N/A | **N/A** | DB 수록값 없음 (N/A) |
| | 이소프로필아민 | 47.27 | 31.76 | +15.51 | **15.51** | DB 수록값 (UI 출처·직접 측정 여부 미확인) |
| | 프로프라놀롤 (자유염기) | 386.48 | N/A | N/A | **N/A** | DB 수록값 없음 (N/A) |
| **Log Kow**<br>(`KOWWIN`, 무차원) | 1-나프톨 | 2.6888 | 2.85 | -0.1612 | **0.1612** | UI 문헌 출처 표시 (`HANSCH,C ET AL. (1995)`), 원문·조건 미검증 |
| | 에피클로로히드린 | 0.6262 | 0.45 | +0.1762 | **0.1762** | UI 문헌 출처 표시 (`DENEER,JW ET AL. (1988)`), 원문·조건 미검증 |
| | 1-나프틸 글리시딜 에터 | 2.7896 | N/A | N/A | **N/A** | DB 수록값 없음 (N/A) |
| | 이소프로필아민 | 0.2702 | 0.26 | +0.0102 | **0.0102** | UI 문헌 출처 표시 (`HANSCH,C ET AL. (1995)`), 원문·조건 미검증 |
| | 프로프라놀롤 (자유염기) | 2.5974 | 3.48 | -0.8826 | **0.8826** | UI 문헌 출처 표시 (`AVDEEF,A (1997)`), 원문·조건 미검증 |

- **소표본 기술 통계 요약 (독립 실험 성능 아님 · 일반화 금지):** 위 차이(`예측값 − DB 수록값`)는 본 분석 스크립트가 산출한 기술적 계산값이며, 비교 가능한 항목은 녹는점 `n=4`(평균 절대차 `19.17 °C`, 최대 `36.76 °C`), 끓는점 `n=3`(평균 절대차 `9.30 °C`, 최대 `15.51 °C`), Log Kow `n=4`(평균 절대차 `0.31`, 최대 `0.88`)뿐입니다.
- 특히 녹는점 비교 대상 4종 중 3종은 유추(`analogy`) 또는 계산 유도(`calculated`) DB 수록값이고, 나머지 항목도 원문 문헌·측정 조건의 동등성이 검증되지 않았습니다. 따라서 **이 수치만으로 EPI Suite의 독립 실험 정확도나 일반적 예측 성능을 단정할 수 없으며**, 반대로 프로프라놀롤 녹는점(`36.76 °C` 차이)과 이소프로필아민 끓는점(`15.51 °C` 차이)처럼 큰 괴리가 나타나므로 **예측값 단독 의존도 주의가 필요합니다.**

---

## 4. ASKCOS 및 Parrot 반응 조건과의 연계 비교

상세 CSV: [episuite_condition_comparison.csv](../tables/episuite_condition_comparison.csv)  
시각화: [episuite_askcos_temp_comparison.png](../figures/episuite_askcos_temp_comparison.png) ([SVG](../figures/episuite_askcos_temp_comparison.svg))

- **비교 기준 온도 (°C):**
  - **ASKCOS 1단계 (`S1`):** 1순위 `17.40 °C` (DMF+H2O+NaH, 충돌 주의), 2순위 `18.13 °C` (DMF+NaH), 3순위 `38.92 °C` (H2O+NaOH) → **`17.40 ~ 38.92 °C`**
  - **ASKCOS 2단계 (`S2`):** 1순위 `56.46 °C` (IPA), 2순위 `45.73 °C` (MeOH), 3순위 `56.75 °C` (EtOH) → **`45.73 ~ 56.75 °C`**
  - **Parrot (USPTO-Condition):** 이번 실행 설정(`use_temperature: false`)에서 온도를 예측하지 않았으므로(미예측 상태) 온도 기반 상 비교 대상에서 제외합니다.

### 핵심 비교 ① — 이소프로필아민 끓는점 차이(`15.51 °C`)와 2단계 온도 비교
- **수치 대비:** 이소프로필아민의 MPBPWIN 예측 끓는점은 **`47.27 °C`** 이지만, DB 수록 끓는점(출처·측정 조건 미확인)은 **`31.76 °C`** 로 **`15.51 °C` 차이**가 납니다. 25 °C 증기압도 DB 수록값 `580.00 mmHg`(출처 미확인), CAS 예측값 `590.44 mmHg`로 대기압(`760 mmHg`)에 가까운 높은 휘발성을 시사합니다.
- **ASKCOS 2단계 2순위 (`45.73 °C`, MeOH)에서의 기준값별 분류 차이:**
  - **예측 끓는점(`47.27 °C`)만** 기준으로 보면 `45.73 °C < 47.27 °C`이므로 순물질 1기압 기준 끓는점 미만으로 분류됩니다.
  - 반면 **DB 수록 끓는점(`31.76 °C`)** 을 기준으로 보면 2단계 ASKCOS 추천 온도 3개(`45.73 °C`, `56.46 °C`, `56.75 °C`) **모두가 끓는점을 `13.97 ~ 24.99 °C` 초과**합니다.
- **해석 범위:** 이 차이는 저비점 시약 검토 시 예측값 단독 의존의 위험을 보여주며, 순물질 1기압 기준에서는 휘발·손실 가능성을 검토할 필요가 있음을 시사합니다. 다만 실제 알코올 용매(IPA/MeOH/EtOH)와의 혼합계 상거동, 실제 반응 압력(환류·밀폐 여부), 그리고 ASKCOS 당량 예측(`5.9~6.8 eq`)과의 인과관계는 본 자료만으로 확인되지 않았습니다.

### 핵심 비교 ② — 나머지 4개 물질의 순물질(1기압) 기준 참고 상태
- **1-나프톨 (1단계 출발물질):** 순물질 1기압 기준 고체로 분류됩니다(DB MP `95.00 °C` [유추 기반], 예측 MP `67.72 °C` > `17.40~38.92 °C`; DB VP `2.740e-4 mmHg`, CAS 예측 `2.735e-4 mmHg`, 25 °C). 실제 용매(DMF·물 등) 내 용해도와 염기 조건에서의 탈양성자화(이온화) 상태는 별도 검토 대상입니다.
- **에피클로로히드린 (1단계 출발물질):** 순물질 1기압 기준 액체로 분류됩니다(DB MP `-57.20 °C` [계산 유도], DB BP `116.11 °C` [출처 미확인]; 25 °C DB VP `16.40 mmHg`, CAS 예측 `18.58 mmHg`). 상온~39 °C 범위에서 일정 수준의 휘발성이 예상되나, 실제 혼합계 증기압 및 취급 안전성은 미검증 상태입니다.
- **1-나프틸 글리시딜 에터 (중간체):** CAS `2461-42-9` 조회에서도 DB MP·BP·VP가 모두 `N/A`입니다. 예측 MP(`87.04 °C`) 기준으로는 1·2단계 온도(`17.40~56.75 °C`)에서 순물질 고체로 추정되나, 실제 녹는점·유기용매 용해도·고온 열분해 여부는 미확인 상태입니다.
- **프로프라놀롤 자유염기 (2단계 생성물):** 순물질 1기압 기준 고체(DB MP `96.00 °C` [출처 미확인], 예측 MP `132.76 °C` > `45.73~56.75 °C`) 및 극저휘발성(CAS 예측 VP `9.438e-8 mmHg`, SMILES 예측 `3.820e-8 mmHg`, 25 °C)으로 분류됩니다. DB 끓는점은 수록되어 있지 않으며, 예측 BP(`386.48 °C`)는 1기압 추정치로 고온 열분해 가능성을 배제할 수 없습니다.

---

## 5. 해석의 한계 및 미확인 사항 (필수 명시)

1. **EPI Suite 웹 베타 버전 및 내부 계산 경로 미확인:** 내보낸 CSV·DOCX 파일에는 EPI Suite 웹 베타 버전 문자열, 개별 모듈 버전, 그리고 CAS 조회 시 DB 값이 `WSKOWWIN`·`VP` 중간 입력으로 실제 대체되었는지 여부와 항목별 기여도가 수록되지 않아 확인 불가입니다.
2. **DB 수록값의 원문·측정 조건 미검증 및 비직접 측정값 혼재:** `Experimental` 열 수록값에는 유추(`analogy`, 1-나프톨·이소프로필아민 MP) 및 계산 유도(`calculated`, 에피클로로히드린 MP) 값이 포함되어 있으며, 웹 UI에서 문헌 출처 문자열이 확인된 Log Kow·수용해도 항목도 원문 문헌과 측정 조건(온도·pH·제형)을 직접 검증하지 않았습니다. 나머지 BP·VP·프로프라놀롤 MP 등은 출처 자체도 미확인입니다.
3. **순물질 물성 ≠ 용액·혼합계 및 이온화 상태 (`Log Kow ≠ Log D`):** EPI Suite의 MP·BP·Log Kow·수용해도는 중성 단일 물질(1기압 기준) 값입니다. 실제 반응·수용액 환경에서는 용매 혼합물 효과, 수소결합, 산·염기 이온화(예: 1-나프톨의 페놀성 OH, 이소프로필아민 및 프로프라놀롤의 염기성 아민)에 따라 실제 상거동과 분배·용해도가 크게 달라집니다. 특히 **중성 자유염기의 `Log Kow`는 pH 의존적 분배계수인 `Log D`와 동일하지 않으며**, 염 형태(예: 프로프라놀롤 염산염) 제형의 수용해도도 본 자료로 확인할 수 없습니다.
4. **압력·유기용매 용해도·열분해 미확인:** 실제 반응 용기의 압력(상압 개방 vs 환류 vs 가압 밀폐), 농도, 비수계 유기용매(DMF·IPA·MeOH·EtOH)에서의 용해도(EPI Suite는 수용해도만 출력), 그리고 고비점 물질(1-나프틸 글리시딜 에터, 프로프라놀롤)의 열분해 온도는 확인되지 않았습니다.
5. **소표본 일반화 및 과도한 결론 금지:** 5개 물질(비교 가능 `n=3~4`)의 기술적 차이로 EPI Suite 전체 정확도를 일반화할 수 없습니다. 또한 본 물성·환경거동 내보내기 지표([episuite_environment_outputs.csv](../../../validation/episuite_environment_outputs.csv)의 HLC `atm·m³/mol at 25 °C`, BCF·BAF `L/kg wet-wt`, BioWin 등 포함)는 예비적·정성적 참고 자료이며, **실험 안전성, 합성 성공·수율, 막 투과성, 약효, 독성, 제형 용해도 또는 환경적 안전성을 입증하지 않습니다.**

---

## 6. 재현성 기록 및 관련 파일 목록

- 웹 UI 출처 별도 기록: [episuite_ui_reference_notes.md](../../../validation/episuite_ui_reference_notes.md)
- 환경거동 포함 전체 대조 CSV: [episuite_environment_outputs.csv](../../../validation/episuite_environment_outputs.csv)
- 실행 메타데이터 JSON: [episuite_execution_record.json](../../../evidence/raw/episuite/episuite_execution_record.json)
- 검증·추출 통합 JSON: [episuite_verified_extracted.json](../../../evidence/raw/episuite/episuite_verified_extracted.json)
- 검증 및 분석 스크립트: [verify_episuite_results.py](../../../skill/synthesis-report/scripts/verify_episuite_results.py), [analyze_episuite_results.py](../../../skill/synthesis-report/scripts/analyze_episuite_results.py), [epi_evidence.py](../../../skill/synthesis-report/scripts/epi_evidence.py)
- 실행 로그: [episuite_analysis.log](../../../evidence/logs/episuite_analysis.log)
- 결과 CSV 4종:
  - [episuite_file_verification.csv](../tables/episuite_file_verification.csv)
  - [episuite_property_comparison.csv](../tables/episuite_property_comparison.csv)
  - [episuite_prediction_errors.csv](../tables/episuite_prediction_errors.csv)
  - [episuite_condition_comparison.csv](../tables/episuite_condition_comparison.csv)
- 보고서용 그래프 3종 (PNG + SVG = 6개):
  - [episuite_mp_bp_comparison.png](../figures/episuite_mp_bp_comparison.png) / [SVG](../figures/episuite_mp_bp_comparison.svg)
  - [episuite_askcos_temp_comparison.png](../figures/episuite_askcos_temp_comparison.png) / [SVG](../figures/episuite_askcos_temp_comparison.svg)
  - [episuite_solubility_smiles_vs_cas.png](../figures/episuite_solubility_smiles_vs_cas.png) / [SVG](../figures/episuite_solubility_smiles_vs_cas.svg)
