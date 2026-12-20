# 03 EPI Suite 물성·출처·표·그림 작성 기준

Solar 집필용 대조 자료. 숫자는 등록된 `{{epi.*}}` 키를 우선 사용하고, 내부 자산 ID·파일명 나열·작성 지시는 본문에서 제외한다. 근거는 `evidence/raw/episuite/episuite_execution_record.json`·`episuite_verified_extracted.json`, `results/propranolol/tables/episuite_file_verification.csv`·`episuite_property_comparison.csv`·`episuite_prediction_errors.csv`·`episuite_condition_comparison.csv`, `validation/episuite_ui_reference_notes.md`, `validation/episuite_environment_outputs.csv`, `results/propranolol/notes/episuite_property_analysis.md`다.

## 1. 분석 목적·환경·확인 기능 및 미확인 버전

- **분석 목적:** 프로프라놀롤 2단계 경로 5종 물질의 순물질 물성(녹는점·끓는점·증기압·수용해도·Log Kow)과 환경거동 참고 지표를 비교하고, ASKCOS 예측 반응 온도와의 정합성·휘발성·조회 방식별 차이를 예비 점검한다.
- **사용 환경:** US EPA 공식 웹 베타(`https://episuite.dev/EpiWebSuite/#/`, Public Domain, 로컬 설치판과 구별). 사용자가 2026-12-18 브라우저에서 5종 × 2방식(SMILES·CAS) = 10회 수동 조회 후 CSV·DOCX 20개 원본 파일을 `results/propranolol/raw/episuite/`에 저장했다. 이중 확장자(`propranolol_smiles.csv.csv`, `.docx.docx`)는 내부 정상 파일이며 원본 보존했다.
- **확인된 기능:** 핵심 비교에 사용한 `MPBPWIN`(MP·BP·VP), `KOWWIN`(Log Kow), `WSKOWWIN`·`WaterNT`(수용해도)와, `validation/episuite_environment_outputs.csv`에 원본 그대로 보존된 `HENRYWIN`(HLC), `BCFBAF`(BCF·BAF), `BIOWIN`(BioWin1~7), `KOCWIN`(Log Koc), `AOPWIN`(대기 반감기), `Fugacity`·`STP` 분배 출력.
- **미확인 버전:** 원본 CSV·DOCX 내보내기 파일에 EPI Suite 웹 베타 버전 문자열과 개별 모듈 버전이 수록되지 않아 확인 불가다(`episuite_execution_record.json`의 `web_version_string`). 버전을 추정해 적지 않는다.

## 2. 5종 물질 SMILES·CAS 조회 및 물성 비교 방법

- **대상 5종(중성 단일 분자 `charge=0`, `fragments=1`):** 1-나프톨(`90-15-3`), 에피클로로히드린(`106-89-8`), 1-나프틸 글리시딜 에터(`2461-42-9`), 이소프로필아민(`75-31-0`), 프로프라놀롤 자유염기(`525-66-6`, `C16H21N1O2`, EPI 몰질량 `259.3511 g/mol` — 염산염 CAS 318-98-9와 구별). 20개 파일 모두 `Status = success`, RDKit Canonical SMILES·정규화 분자식·분자량(±0.02 g/mol) 일치, CSV–DOCX 수치 모순 0건(표시 반올림 차이만 존재). 파생 계산은 전체 정밀도가 보존된 CSV 기준이다.
- **조회 방식별 비교:** `MP`, `BP`, `Log Kow`, `WaterNT` 예측값은 5종 모두 SMILES 조회와 CAS 조회가 표시 정밀도에서 일치한다. DB 수록값이 존재하는 4종에서는 `WSKOWWIN` 수용해도와 `VP` 예측값이 조회별로 다르게 출력된다(예: 프로프라놀롤 WSKOWWIN SMILES `1,293.10 mg/L` vs CAS `136.94 mg/L`, WaterNT는 양 조회 모두 `1,717.25 mg/L`; 1-나프틸 글리시딜 에터는 비교 물성 DB 칸이 모두 `N/A`이며 두 조회 예측값이 일치).
- **조회 차이 해석 제한:** 내보내기 요약 파일에는 중간 입력값 대체 이력이 기록되지 않는다. 따라서 **CAS 조회 시 DB 값이 실제 내부 입력으로 자동 대체되었는지 여부와 항목별(Log Kow·MP·BP) 기여도는 미확인**으로 서술한다.

## 3. 값 유형 4단계 구분 및 데이터 출처

- **예측값 (`ESTIMATED`):** EPI Suite 개별 모델이 산출한 추정치.
- **DB 수록값 (`Experimental` 열):** 원본 CSV·DOCX에는 `Reference`와 측정 조건이 없다. `validation/episuite_ui_reference_notes.md`를 대조해 아래 네 층위로 구분한다.
  - **웹 UI 문헌 출처 표시(원문·측정 조건 미검증):** 프로프라놀롤 Log Kow(`3.48`, `AVDEEF,A (1997)`)·수용해도(`61.7 mg/L`, `MCFARLAND,JW ET AL. (2001)`), 1-나프톨 Log Kow(`2.85`, `HANSCH,C ET AL. (1995)`), 에피클로로히드린 Log Kow(`0.45`, `DENEER,JW ET AL. (1988)`)·수용해도(`65,900 mg/L`, `YALKOWSKY,SH & DANNENFELSER,RM (1992)`), 이소프로필아민 Log Kow(`0.26`, `HANSCH,C ET AL. (1995)`).
  - **비직접 측정 유추(`analogy`) 기반 DB 수록값:** 1-나프톨 MP(`95.00 °C`, `Phenols slope analogy`), 이소프로필아민 MP(`-95.13 °C`, `Amine slope analogy`).
  - **비직접 측정 계산 유도(`calculated`) DB 수록값:** 에피클로로히드린 MP(`-57.20 °C`, `Physprop calculated - based upon VP / Water Sol data`).
  - **출처·직접 측정 여부 미확인 DB 수록값:** 프로프라놀롤 DB 녹는점(`{{epi.propranolol.mp.db}}`, `96.00 °C`), 1-나프톨 DB BP(`288.00 °C`)·VP(`2.740e-4 mmHg`), 에피클로로히드린 DB BP(`116.11 °C`)·VP(`16.40 mmHg`), 이소프로필아민 DB BP(`31.76 °C`)·VP(`580.00 mmHg`).
  - **프로프라놀롤 녹는점 혼동 방지(핵심 주의):** 출처와 직접 측정 여부가 미확인인 값은 반드시 **DB 수록값 `{{epi.propranolol.mp.db}}`(96.00 °C)**이며, **MPBPWIN 예측값 `{{epi.propranolol.mp.cas}}`(132.76 °C)**과 구별해야 한다.
    - 올바른 예: “프로프라놀롤의 DB 수록 녹는점(`{{epi.propranolol.mp.db}}`)은 출처와 직접 측정 여부가 미확인이며, MPBPWIN 예측값(`{{epi.propranolol.mp.cas}}`)과 큰 차이를 보인다.”
    - 잘못된 예: “프로프라놀롤 녹는점(`{{epi.propranolol.mp.cas}}`)은 출처·직접 측정 여부가 미확인이다.” (예측값 키를 DB 수록값으로 오용)
- **직접 실측값(독립 검증 실험값):** 본 저장 자료에는 원문 문헌과 측정 조건을 직접 검증한 독립 실험값이 없으므로 `Experimental` 열 수치를 검증된 실측 실험값으로 단정하지 않는다. 결측(`N/A`)을 0으로 해석하지 않는다.
- **계산값:** 분석 스크립트에서 산출한 `예측값 − DB 수록값` 부호 차이·절대차·`CAS/SMILES` 비율 및 위 DB 내 계산 유도값(에피클로로히드린 MP).

## 4. 물성·환경거동 지표의 단위와 해석 한계

- **녹는점(MP)·끓는점(BP) 및 상온(섭씨 25도, 1기압) 순물질 물리적 상태 구분:** `°C`, 순물질 1기압 기준. 물질의 물리적 상태를 언급할 때는 반드시 **상온 기준 온도·압력(본문 표기: `상온(섭씨 25도, 1기압)`, 미등록 `25 °C` 맨숫자 금지)의 순물질 기준**임을 밝히고, 저장 근거(`episuite_property_comparison.csv`, `episuite_condition_comparison.csv`)의 MP·BP에 따라 아래와 같이 정확히 구분한다.
  - **1-나프톨:** 상온(25 °C, 1기압) 순물질 **고체**(DB MP `95.00 °C`[analogy], 예측 MP `67.72 °C` > 25 °C; S1 ASKCOS 예측 온도 `17.40~38.92 °C`도 MP 미만).
  - **에피클로로히드린:** 상온(25 °C, 1기압) 순물질 **액체**(DB MP `-57.20 °C`[calculated]·DB BP `116.11 °C`, 예측 MP `-58.39 °C`·예측 BP `123.37 °C`; 25 °C DB VP `16.40 mmHg`). **1-나프톨과 함께 고체 출발물질로 묶어 분류하지 않는다.**
  - **이소프로필아민:** 상온(25 °C, 1기압) 순물질 **저비점·고휘발성 액체**(DB MP `-95.13 °C`[analogy]·DB BP `31.76 °C`, 예측 BP `47.27 °C`, 25 °C DB VP `580.00 mmHg`; S2 ASKCOS 예측 온도 `45.73~56.75 °C`는 DB BP 초과).
  - **1-나프틸 글리시딜 에터:** MP·BP DB 수록값 없음(`N/A`), 예측 MP `87.04 °C`·예측 BP `318.99 °C`로 순물질 예측값 기준 25 °C 고체로 추정되나 실제 녹는점·용매 용해도는 미확인이다.
  - **프로프라놀롤 자유염기:** 상온(25 °C, 1기압) 순물질 **고체**(DB MP `96.00 °C`[출처 미확인], 예측 MP `132.76 °C` > 25 °C; DB BP `N/A`). 고비점 물질(1-나프틸 글리시딜 에터, 프로프라놀롤)의 고온 열분해 가능성은 미확인이다.
  - **상태·용해도 해석 제한:** 순물질(1기압)의 물리적 상태와 용매·염기·온도·압력이 작용하는 실제 반응 혼합계의 상태를 반드시 구분하며, **녹는점만으로 용해도(또는 반응계 내 용해 여부)를 판단하지 않는다.**
- **증기압(VP):** `mmHg at 25 °C`(원본 CSV에 `Pa at 25 °C` 병기, `Pa/mmHg ≈ 133.322`). 25 °C 순물질 기준이므로 반응 온도에서의 실제 증기압이나 용액 분압과 다르다.
- **수용해도(WSKOWWIN·WaterNT·DB):** `mg/L`. 원본 CSV 헤더에 온도·pH·제형 조건이 기재되지 않았다. 비수계 유기용매(DMF·IPA·MeOH·EtOH) 용해도는 출력하지 않으며, 염 형태(프로프라놀롤 염산염 등) 제형 용해도와 구별한다.
- **Log Kow:** 무차원(`log10`), 중성 단일 분자 기준. 산·염기 이온화(1-나프톨 페놀, 이소프로필아민·프로프라놀롤 아민)가 반영된 pH 의존적 분배계수 **`Log D`와 동일하지 않다.**
- **환경거동 지표(`validation/episuite_environment_outputs.csv`):** HLC(`atm·m³/mol at 25 °C`, 5종 모두 `ESTIMATED`, 1-나프톨 Group·나머지 Bond), BCF·BAF(`L/kg wet-wt`), BioWin3·BioWin4(무차원 시간틀 지표), Log Koc(무차원), 대기 반감기(`hours`/`days`), Fugacity·STP 분배(`%`, 합 100%). 모두 모델 추정 참고치이며 실제 환경 노출·위해성·환경 안전성 평가가 아니다.

## 5. 예측값과 DB 수록값 차이 및 절대차 해석 기준

- `results/propranolol/tables/episuite_prediction_errors.csv` 기준: 부호 차이는 `예측값 − DB 수록값`, 절대차는 `|예측값 − DB 수록값|`이다.
- 소표본 요약: MP `n=4`(평균 절대차 `19.17 °C`, 최대 `36.76 °C`), BP `n=3`(평균 절대차 `9.30 °C`, 최대 `15.51 °C`), Log Kow `n=4`(평균 절대차 `0.31`, 최대 `0.88`).
- 이 수치는 **기술적 차이**이지 독립 실험 정확도가 아니다. 표본이 작고 MP 4종 중 3종이 유추·계산값이며 측정 조건 동등성이 미검증이므로 EPI Suite 전체 성능으로 일반화하지 않는다. 다만 프로프라놀롤 MP(`36.76 °C`)·이소프로필아민 BP(`15.51 °C`) 같은 큰 차이는 예측값 단독 의존의 한계를 보여 주는 근거로 쓴다.

## 6. ASKCOS·Parrot 연계 범위 및 한계

- `results/propranolol/tables/episuite_condition_comparison.csv` 기준: ASKCOS S1 예측 온도 `17.40~38.92 °C`, S2 `45.73~56.75 °C`. Parrot은 이번 실행 설정(`use_temperature: false`)에서 온도 **미예측**이므로 온도 비교에서 제외한다(모델 기능 자체의 미지원으로 단정하지 않는다).
- **이소프로필아민 핵심 대조:** 예측 BP `47.27 °C` vs DB 수록 BP `31.76 °C`(차이 `15.51 °C`, 25 °C DB VP `580.00 mmHg`). ASKCOS S2 2순위(`45.73 °C`, MeOH)는 예측 BP 미만이지만 DB BP 초과이며, S2 세 온도 모두 DB BP를 `13.97~24.99 °C` 초과한다.
- **연계 한계:** 순물질 1기압(상온 섭씨 25도 기준) 참고 판단이다. 1-나프톨은 상온 고체, 에피클로로히드린은 상온 액체(일정 증기압), 이소프로필아민은 저비점 액체로 구분하되, 순물질의 물리적 상태와 실제 알코올·DMF·수계 반응 혼합계의 상태(용해·끓음·증기압·이온화·실제 압력)를 혼동하지 않는다. 녹는점만으로 용해도를 판단하지 않으며, 밀폐 가열 등 미검증 조작을 권고하지 않는다. ASKCOS 당량 예측과의 인과관계도 단정하지 않는다.

## 7. 직접 미입증 범위

- EPI Suite 물성·환경거동 지표와 반응 온도 대조는 예비적·정성적 검토에 한한다. **합성 성공, 수율, 실험 안전성, 막 투과성, 약효, 독성, 제형 용해도, 환경적 안전성**을 직접 입증하거나 보장하지 않는다.

## 8. 표·그림 작성·배치 기준 및 공식 파일 경로

보고서 본문 그림은 **`report-assets/episuite/` 경로를 공식 자산으로 사용**한다(`results/propranolol/figures/` 구 사본 사용 금지). 전체 23쪽 상한과 기존 표·그림 번호 체계를 유지하며, 본문에서 내부 자산 ID(`TAB-6`, `FIG-8` 등)를 직접 쓰지 않는다.

- **TAB-6 (필수, 본문 — 자동 생성 표식 권장):** 03절 물성 비교 위치의 독립 행에 `{{TABLE:TAB-6}}`만 삽입하면 `resolve_fact_keys.py`가 아래 계약과 정확히 일치하는 5행 7열 표(공백 포함 `프로프라놀롤 (자유염기)` 및 DB 결측 `N/A` 키 포함)를 자동 조립한다. 단, `DB` 수록값 출처 한계와 `{{epi.propranolol.wskow.smiles}}` vs `{{epi.propranolol.wskow.cas}}`, `{{epi.propranolol.mp.cas}}`, `{{epi.isopropylamine.bp.cas}}`·`db`·`abs` 해석은 본문 산문에서 직접 설명해야 한다.
- **TAB-6 수동 계약 기준:** `results/propranolol/tables/episuite_property_comparison.csv` — 5종 물질의 Log Kow·수용해도 예측값과 DB 수록값을 비교한다. 표 바로 위에 별도 `### 표 5: …` 소제목을 달지 않으며, 아래의 **정확한 캡션·7열 헤더·물질명(특히 공백 포함 `프로프라놀롤 (자유염기)`)·5행 순서**를 그대로 따른다. DB 결측(`N/A`) 셀도 직접 `N/A`를 쓰지 말고 등록된 `{{epi.<mol_id>.<slot>}}` 키를 사용한다(표시값이 `N/A`). 필수 키(`epi.isopropylamine.bp.cas`, `db`, `abs`, `epi.propranolol.mp.cas`, `logkow.cas`, `wskow.smiles`, `wskow.cas`)를 본문·표에 정확히 연결하고, 표 수치를 산문으로 반복하지 않는다.

```markdown
[TAB-6 경로 물질의 Log Kow와 수용해도 예측값 및 DB 수록값](results/propranolol/tables/episuite_property_comparison.csv)
| 물질 | Log Kow 예측 | Log Kow DB | WSKow SMILES | WSKow CAS | WaterNT CAS | 수용해도 DB |
| --- | --- | --- | --- | --- | --- | --- |
| 1-나프톨 | {{epi.1_naphthol.logkow.cas}} | {{epi.1_naphthol.logkow.db}} | {{epi.1_naphthol.wskow.smiles}} | {{epi.1_naphthol.wskow.cas}} | {{epi.1_naphthol.waternt.cas}} | {{epi.1_naphthol.watersol.db}} |
| 에피클로로히드린 | {{epi.epichlorohydrin.logkow.cas}} | {{epi.epichlorohydrin.logkow.db}} | {{epi.epichlorohydrin.wskow.smiles}} | {{epi.epichlorohydrin.wskow.cas}} | {{epi.epichlorohydrin.waternt.cas}} | {{epi.epichlorohydrin.watersol.db}} |
| 1-나프틸 글리시딜 에터 | {{epi.1_naphthyl_glycidyl_ether.logkow.cas}} | {{epi.1_naphthyl_glycidyl_ether.logkow.db}} | {{epi.1_naphthyl_glycidyl_ether.wskow.smiles}} | {{epi.1_naphthyl_glycidyl_ether.wskow.cas}} | {{epi.1_naphthyl_glycidyl_ether.waternt.cas}} | {{epi.1_naphthyl_glycidyl_ether.watersol.db}} |
| 이소프로필아민 | {{epi.isopropylamine.logkow.cas}} | {{epi.isopropylamine.logkow.db}} | {{epi.isopropylamine.wskow.smiles}} | {{epi.isopropylamine.wskow.cas}} | {{epi.isopropylamine.waternt.cas}} | {{epi.isopropylamine.watersol.db}} |
| 프로프라놀롤 (자유염기) | {{epi.propranolol.logkow.cas}} | {{epi.propranolol.logkow.db}} | {{epi.propranolol.wskow.smiles}} | {{epi.propranolol.wskow.cas}} | {{epi.propranolol.waternt.cas}} | {{epi.propranolol.watersol.db}} |
```

- **본문 키·단위·미등록 수치·번호 작성 주의:**
  - **최종 본문 그림 번호:** 선택 그림 `FIG-4`·`FIG-5` 미포함 기본 배치에서 `FIG-8`은 **그림 6**, `FIG-9`는 **그림 7**이다. 본문에서 자산 ID 숫자를 그대로 옮겨 `그림 8`·`그림 9`로 쓰지 않는다. 약어 `CAS` 철자 오기(`CASP` 금지)와 백틱(`` ` ``) 노출을 피한다.
  - 본문에서 DB 수록값·예측값을 인용할 때는 원시 숫자 대신 `{{epi.<mol_id>.<prop>.db|cas|smiles}}` 키를 쓰고, 각 키 바로 앞에 해당 물질명과 값 유형(예측값 vs DB 수록값)을 정확히 짝짓는다.
  - `{{epi.<mol_id>.bcf}}`·`baf`·`vp`·`hlc` 및 `mp`·`bp`·`wskow`·`waternt`·`watersol` 키는 표시값에 이미 단위(`L/kg 습중량`, `°C`, `mg/L` 등)가 포함되어 있으므로 뒤나 괄호에 단위를 덧붙이지 않는다.
  - 위 §2·§5·§6의 비표적 CAS 번호, 분자량 허용오차(`±0.02 g/mol`), 소표본 평균 절대차(`19.17 °C`, `9.30 °C`, `0.31`), 온도−DB 초과 범위(`13.97~24.99 °C`)는 등록 키가 없는 근거 확인용 수치다. 본문에 원시 숫자를 직접 적거나 개별 물질의 `.abs` 키를 평균·온도 초과 범위로 전용하지 말고, “소표본 요약은 보충 표(episuite_prediction_errors.csv)에 정리되어 있다”처럼 객관적 학술 평서문으로 안내한다(“등록 키가 없는 근거 확인용 수치이며 본문에서 맨숫자로 반복하지 않는다” 같은 작성 지침 문구 금지). `4단계`·`5종`·`4종`·`3종` 대신 `네 층위`·`다섯 물질`·`네 물질`·`세 물질`로 쓴다.
- **TAB-7 (선택, 본문):** `results/propranolol/tables/episuite_condition_comparison.csv` — ASKCOS 단계별 온도와 순물질 물성 연계표. 23쪽 초과 시 우선 축소·생략 가능하다.
- **FIG-8 (필수, 기본 배치 그림 6):** `report-assets/episuite/episuite_mp_bp_comparison.png` — 다섯 물질 녹는점·끓는점 예측값 vs DB 수록값 비교. **중요:** FIG-8 하단 주석은 원본 CSV/DOCX 요약 한계만 다루므로, **녹는점 세 물질의 유추·계산 유도 출처와 프로프라놀롤 DB 녹는점(`{{epi.propranolol.mp.db}}`) 출처 미확인은 반드시 `validation/episuite_ui_reference_notes.md`, `results/propranolol/tables/episuite_prediction_errors.csv`, `results/propranolol/notes/episuite_property_analysis.md`를 함께 참조해 본문에 명시한다.**
- **FIG-9 (필수, 기본 배치 그림 7):** `report-assets/episuite/episuite_askcos_temp_comparison.png` — ASKCOS 두 단계 예측 온도 띠와 다섯 물질 순물질 MP·BP 비교. 이소프로필아민 끓는점 차이와 S2 2순위 온도 비교 문단 직후에 배치한다. **캡션 작성 주의:** “직후 배치한다” 같은 배치 지시문이나 “1·두 단계” 같은 어색한 혼용을 캡션에 넣지 말고 그림이 보여 주는 내용만 서술한다(예시: `![FIG-9 ASKCOS 두 단계 예측 온도 띠와 다섯 물질 순물질 녹는점·끓는점 비교. 이소프로필아민 끓는점의 예측값·DB 수록값 차이와 S2 2순위 예측 온도의 상대 위치를 함께 나타낸다.](report-assets/episuite/episuite_askcos_temp_comparison.png)`).
- **FIG-10 (선택, 본문):** `report-assets/episuite/episuite_solubility_smiles_vs_cas.png` — SMILES vs CAS 조회별 WSKOWWIN·WaterNT·DB 수용해도 비교. 23쪽 범위 내에서 필요 시 배치하며, 조회 간 차이만으로 내부 입력 대체를 단정하지 않는다.
- **SUP-T4 (보충 자료):** `results/propranolol/tables/episuite_file_verification.csv`, `results/propranolol/tables/episuite_input_molecules.csv`, `results/propranolol/tables/episuite_prediction_errors.csv`, `validation/episuite_environment_outputs.csv`.
- **SUP-F5 (보충 벡터 SVG):** `report-assets/episuite/episuite_mp_bp_comparison.svg`, `report-assets/episuite/episuite_askcos_temp_comparison.svg`, `report-assets/episuite/episuite_solubility_smiles_vs_cas.svg`.
