# 섹션별 본문 키·자동 표·자산 안내 (Solar Pro 4 집필용)

전체 424개 카탈로그(`report-context/required_facts.json`)를 반복 검색하지 않도록, Solar Pro 4가 `01.md`~`04.md` 본문에서 직접 쓰는 **필수 본문 키(`PROSE_CORE` 45개)**와 주요 보조 키, **자동 생성 표 표식(`{{TABLE:...}}`)**, **그림 경로**를 절별로 정리한 기준표다. 모든 표시값은 `report-context/required_facts.json`과 동일하다.

## 공통 작성 규칙 (오류 예방 핵심)

- **자동 생성 표 표식 (5종 모두 필수):** `TAB-3`, `TAB-4`, `TAB-5`, `TAB-6`, `TAB-1`은 표 본문을 직접 작성하지 말고 빈 줄 사이의 **독립 행**에 `{{TABLE:TAB-3}}`처럼 표식 한 줄만 넣는다. `resolve_fact_keys.py`가 검증된 저장 데이터로 캡션·열·행·결측(`N/A`, `미예측`, `—`)을 자동 조립한다. `TAB-8`(표 1, 도구 요약표)만 Solar Pro 4가 직접 작성한다.
- **최종 표·그림 번호 대응(자산 ID 숫자 착각 금지):**
  - 표 6개(전부 필수): 표 1=`TAB-8`(01), 표 2=`TAB-3`(02), 표 3=`TAB-4`(02), 표 4=`TAB-5`(03), 표 5=`TAB-6`(03), 표 6=`TAB-1`(04).
  - 그림 7개(전부 필수, 선택 `FIG-4`·`FIG-5` 미포함 기준): **그림 1=`FIG-1`(01)**, **그림 2=`FIG-2`(01)**, **그림 3=`FIG-3`(01)**, **그림 4=`FIG-6`(03)**, **그림 5=`FIG-7`(03)**, **그림 6=`FIG-8`(03)**, **그림 7=`FIG-9`(03)**. 본문에서 `FIG-6~9`를 `그림 6~9`로 쓰면 번호 불일치 오류가 발생한다.
- **원시 Markdown 기호·외국어·내부 지침 노출 전면 금지:** Word/PDF 변환기가 평문 그대로 출력하므로 본문·캡션·참고문헌에서 백틱(`` ` ``), 이탤릭(`*`), 굵게(`**`)를 절대 쓰지 않는다(특히 `` `{{키}}` `` 금지). 일본어(히라가나·가타카나), 오탈자(`NNDO`→`NDDO`, `DR FP`→`DRFP`, `CASP`→`CAS`, `실험 화면`→`시각화 화면`)를 금지한다. **작성 규칙 자체를 본문에 옮겨 쓰지 않는다:** `등록 키`, `원시 숫자로`, `백틱으로 감싸지`, `키 뒤에 e를`, `pm 키`, `표 N의 수치를 산문에서 반복하지`, `내부 자산 ID`, `본문 산문에서 직접 설명`, `그림 4(FIG-6)`처럼 본문 내 `FIG-N`/`TAB-N` 병기, `01절`/`04절`, `직후 배치한다`, `맨숫자` 등 모든 내부 지침·작업 메모를 보고서 본문·캡션에 노출하지 않는다.
- **단위·값 중복 금지:** 키의 표시값에 이미 단위(`°C`, `%`, `%p`, `eV`, `g/mol`, `mg/L`, `e`, `L/kg 습중량`, `/10`, `HTTP 400`, `미예측`, `N/A`)가 포함된 경우 뒤에 단위를 덧붙이지 않는다(예: `{{pm.1_naphthol.O1}} e` 금지). 또한 `{{sx1.status}}(ok)`, `{{sx1.rating}}(9/10)`처럼 **키와 같은 값을 괄호에 반복**하거나, `{{az1.iterations}}`·`{{az2.iterations}}`와 같은 문장에 맨정수 `100`·`300`을 중복 기재하지 않는다.
- **본문 학술 설명 분리:** `{{TABLE:...}}`로 자동 삽입된 표의 키·용어(`OOD`, `적용 불가`, `DB`, `az.score`, `ask.S2.2.temp`, `epi.propranolol.wskow.smiles/cas` 등)라도 아래 `[필수]` 키와 필수 학술 용어는 **본문 산문에서 직접 해석**해야 한다.
- **맨숫자 금지:** 표식 밖에 숫자+분류사(`2단계`, `5종`, `424개` 등), 미등록 소수(`0.0 Unrecognized`의 `0.0`, `0.31`, `1.4 Å`, `1.0-cpu`), 비표적 CAS(`90-15-3` 등), `HTTP 200`을 쓰지 않는다. 3단 소프트웨어 버전(`v4.4.1`, `2023.09.6`, `23.2.5에서`, `25.1.0`)만 수동 검토 대상으로 허용된다.

## 01.md · 배경·방법·역합성

- **자산(최종 번호 대응):**
  - 그림 1: `![FIG-1 프로프라놀롤 자유염기 구조](report-assets/structures/propranolol_target.png)` (실선 지시선만 존재, 점선 없음)
  - 표 1: `[TAB-8 AI 모델 및 추가 분석 도구의 주요 결과와 한계](validation/model_execution_summary.csv)` (Solar가 4열 9행 직접 작성; 소개 문장은 아홉 도구 전체 요약)
  - 그림 2: `![FIG-2 프로프라놀롤의 두 단계 선정 역합성 경로](report-assets/structures/candidate_1_epichlorohydrin_2step.png)`
  - 그림 3: `![FIG-3 SynthEx 두 전략의 결합 형성 순서 비교](report-assets/synthex/strategy_comparison.png)` (상단 공통 확장·중단 전략 1·하단 전략 2의 3단 수직 배치, 모두 실선 화살표 — 좌·우 배치나 점선 화살표 없음)
- **필수 본문 키 (23개):**
  - 목표 물질: `{{target.name}}` → `프로프라놀롤`, `{{target.cas}}` → `525-66-6`, `{{target.formula}}` → `C16H21NO2`, `{{target.smiles}}` → `CC(C)NCC(O)COc1cccc2ccccc12`, `{{target.mw}}` → `259.349 g/mol`, `{{target.epi_mw}}` → `259.351 g/mol`
  - AiZynthFinder Run 1: `{{az1.routes}}` → `107`, `{{az1.solved}}` → `36`, `{{az1.exported}}` → `25`, `{{az1.iterations}}` → `100`
  - AiZynthFinder Run 2: `{{az2.routes}}` → `305`, `{{az2.solved}}` → `76`, `{{az2.exported}}` → `25`, `{{az2.iterations}}` → `300`, `{{az2.top}}` → `0.997629`
  - 선정 경로(후보 1 전용): `{{az.rank}}` → `3`, `{{az.steps}}` → `2`, `{{az.score}}` → `0.994040`
  - SynthEx: `{{sx1.status}}` → `ok`, `{{sx1.rating}}` → `9/10`, `{{sx2.status}}` → `review_failed`, `{{sx2.http}}` → `HTTP 400`, `{{sx2.rating}}` → `2/10`
- **주요 보조 키 (필요 시):** `{{az.S1.policy}}` → `0.8419`, `{{az.S2.policy}}` → `0.3531`, `{{ae.S1}}` → `84.6 %`, `{{ae.S2}}` → `100.0 %`, `{{sx1.verdict}}` → `excellent`, `{{sx1.feasibility}}` → `10/10`, `{{sx1.green}}` → `8/10`, `{{sx2.verdict}}` → `infeasible`, `{{sx2.feasibility}}` → `1/10`, `{{sx2.green}}` → `4/10`, `{{cand.6.position}}` → `7`
- **01 주의:** Run 2 문맥에 `{{az1.iterations}}`를 쓰지 말고 반드시 `{{az2.iterations}}`를 쓰며, 같은 문장에 맨정수 `100`·`300`을 중복 기재하지 않는다. `{{sx1.status}}`·`{{sx1.verdict}}` 뒤에 `(ok)`·`(excellent)`를 덧붙이지 않는다. S1·S2 반응 설명에는 반응물 두 종·결합 변화·생성물을 빠짐없이 적고, 산문 원자수지 화학식은 유니코드 아래첨자(`C₃H₅ClO` 등)로 쓴다. 원자 경제성 서술에 `(Trost, 1991)`을 인용 연결한다.

## 02.md · 조건·수율

- **자동 생성 표 표식 (독립 행):**
  - 조건표: `{{TABLE:TAB-3}}` (`표 2`, 12행 7열 자동 조립 — `ask/par.*.1~3.{agents,temp,score}` 포함)
  - 수율표: 반드시 `### 수율 예측 결과 및 모델 적용 한계` 소제목 아래(중간에 `### 표 3:` 금지)에 `{{TABLE:TAB-4}}` (`표 3`, 4행 6열 자동 조립 — `yieldbert/drfp.S1/S2.*` 및 `—`·`적용 불가` 포함)
- **필수 본문 키 (11개):**
  - 조건·끓는점 비교: `{{ask.S2.2.temp}}` → `45.73 °C` (S2 2순위 온도 — 이소프로필아민 예측/DB BP와 대조해 본문에서 직접 설명)
  - Yield-BERT 분할·성능: `{{yieldbert.train}}` → `2767`, `{{yieldbert.test}}` → `1188`, `{{yieldbert.controls}}` → `6`, `{{yieldbert.r2}}` → `0.8821`, `{{yieldbert.mae}}` → `6.68 %p`
  - DRFP+RF 분할·성능: `{{drfp.train}}` → `525`, `{{drfp.test}}` → `225`, `{{drfp.controls}}` → `3`, `{{drfp.r2}}` → `0.2906`, `{{drfp.mae}}` → `19.86 %p`
- **주요 보조 키 (필요 시):** `{{ask.S1.1.names}}` → `DMF (N,N-디메틸포름아마이드) + 물 (H2O) + 수소화나트륨 (NaH)`, `{{ask.S1.2.names}}` → `DMF (N,N-디메틸포름아마이드) + 수소화나트륨 (NaH)`, `{{ask.S1.3.names}}` → `물 (H2O) + 수산화나트륨 (NaOH)`, `{{ask.S2.1.names}}` → `이소프로판올 (IPA)`, `{{ask.S2.2.names}}` → `메탄올 (MeOH)`, `{{ask.S2.3.names}}` → `에탄올 (EtOH)`, `{{yieldbert.control_max_error}}` → `18.05 %p`, `{{drfp.shared}}` → `58`, `{{drfp.bits}}` → `2048`, `{{drfp.trees}}` → `1000`
- **02 주의:** `{{yieldbert.mae}}`, `{{drfp.mae}}`, `{{yieldbert.control_max_error}}` 뒤에 `%p`를 덧붙이지 않는다. DRFP 지문 길이(`{{drfp.bits}}`비트)와 RF 결정트리 수(`{{drfp.trees}}`개)는 반드시 등록 키를 사용해 근거와 연결한다(원시 `2048`/`2,048`·`천 개` 및 오기 `DR FP` 금지). `{{epi.isopropylamine.bp.abs}}`(`15.51 °C`)는 **예측 BP − DB BP 절대차**이지 ASKCOS 온도−DB 차이가 아니다.

## 03.md · PM7·입체·물성

- **자동 생성 표 표식 (독립 행) 및 그림(최종 번호 대응):**
  - 표 4(PM7 표): `{{TABLE:TAB-5}}` (5행 6열 자동 조립 — `pm.*.{hof,homo,lumo,gap,dipole}` 25개 포함)
  - DS 그림(본문 참조는 반드시 **그림 4·그림 5**):
    - 그림 4: `![FIG-6 에피클로로히드린의 클로로메틸기와 에폭사이드 말단 비교](results/propranolol/figures/ds_step1_accessibility_composite.png)` (세 패널 DS03·DS04·DS04b 모두 **에피클로로히드린 단독**, 1-나프톨 미포함)
    - 그림 5: `![FIG-7 글리시딜 에터의 에폭사이드 고리와 이소프로필아민 질소 주변 배치](results/propranolol/figures/ds_step2_accessibility_composite.png)`
  - 표 5(EPI 물성표): `{{TABLE:TAB-6}}` (5행 7열 자동 조립 — 5종 Log Kow·수용해도 및 결측 `N/A` 키 포함)
  - EPI 그림(공식 경로 `report-assets/episuite/`, 본문 참조는 반드시 **그림 6·그림 7**):
    - 그림 6: `![FIG-8 EPI Suite 다섯 물질 녹는점·끓는점 예측값 vs DB 수록값](report-assets/episuite/episuite_mp_bp_comparison.png)`
    - 그림 7: `![FIG-9 ASKCOS 두 단계 예측 온도 띠와 다섯 물질 순물질 녹는점·끓는점 비교](report-assets/episuite/episuite_askcos_temp_comparison.png)` (캡션에 `직후 배치한다` 등 지시문 삽입 금지)
- **필수 본문 키 (11개):**
  - MOPAC 부분전하: `{{pm.1_naphthol.O1}}` → `-0.472065 e`, `{{pm.isopropylamine.N4}}` → `-0.675093 e` (단위 `e` 포함이므로 뒤에 `e`나 백틱 금지)
  - Discovery Studio: `{{ds.count}}` → `12`, `{{ds.DS02}}` → `Ball and Stick + 반투명 Solvent Surface (probe radius 1.4 Å)`, `{{ds.DS10}}` → `Ball and Stick + 반투명 Solvent Surface (probe radius 1.4 Å)`
  - EPI Suite 핵심 대조: `{{epi.isopropylamine.bp.cas}}` → `47.27 °C`, `{{epi.isopropylamine.bp.db}}` → `31.76 °C`, `{{epi.isopropylamine.bp.abs}}` → `15.51 °C`, `{{epi.propranolol.mp.cas}}` → `132.76 °C` (MPBPWIN 예측값; 출처 미확인 DB 수록값은 `{{epi.propranolol.mp.db}}` `96.00 °C`로 구별), `{{epi.propranolol.wskow.smiles}}` → `1293.10 mg/L`, `{{epi.propranolol.wskow.cas}}` → `136.94 mg/L`
- **주요 보조 키 (필요 시):** `{{pm.conformers}}` → `20`, `{{pm.propranolol.gradient}}` → `0.19758`, `{{epi.propranolol.mp.db}}` → `96.00 °C`, `{{epi.propranolol.mp.abs}}` → `36.76 °C`, `{{epi.propranolol.logkow.db}}` → `3.48`, `{{epi.propranolol.watersol.db}}` → `61.70 mg/L`, `{{epi.1_naphthol.mp.db}}` → `95.00 °C`, `{{epi.1_naphthol.logkow.db}}` → `2.85`, `{{epi.epichlorohydrin.mp.db}}` → `-57.20 °C`, `{{epi.epichlorohydrin.logkow.db}}` → `0.45`, `{{epi.epichlorohydrin.watersol.db}}` → `65900.00 mg/L`, `{{epi.isopropylamine.mp.db}}` → `-95.13 °C`, `{{epi.isopropylamine.logkow.db}}` → `0.26`
- **03 주의:** 본문 그림 참조는 반드시 `그림 4`(FIG-6)·`그림 5`(FIG-7)·`그림 6`(FIG-8)·`그림 7`(FIG-9)로 쓴다. 프로프라놀롤 출처 미확인 녹는점은 DB 수록값 `{{epi.propranolol.mp.db}}`이며 예측값 `{{epi.propranolol.mp.cas}}`과 혼동하지 않는다. 표적 CAS는 `{{target.cas}}`만 쓰고 비표적 네 물질의 CAS 번호(`90-15-3` 등)는 본문에 직접 쓰지 않고 `results/propranolol/tables/episuite_input_molecules.csv`만 안내한다. 본문에서 `pm.*`·`epi.*` 키를 쓸 때는 해당 물질명을 키 바로 앞에 짝짓고, `{{pm.1_naphthol.O1}}`·`{{pm.isopropylamine.N4}}`·`epi.*.bcf`·`baf` 뒤에 단위(`e`, `L/kg 습중량`)를 덧붙이지 않는다.

## 04.md · 통합·한계·결론·재현성·참고문헌

- **자동 생성 표 표식 (필수, 독립 행):**
  - 후보 비교표: `{{TABLE:TAB-1}}` (`표 6`, 6행 6열 자동 조립 — `az.steps`, `az.score`, `cand.2~6.{steps,score}` 포함). **절대 누락 금지.**
- **본문 연결 키 (필요 시 재인용):** `{{ae.S1}}` → `84.6 %`, `{{ae.S2}}` → `100.0 %`, `{{drfp.shared}}` → `58`, `{{az.S1.policy}}` → `0.8419`, `{{az.S2.policy}}` → `0.3531`
- **04 주의:** 마지막 `##` 장 제목에 `참고문헌`을 포함한다. 참고문헌의 모든 항목은 본문에서 실제 인용된 자료만 수록하며, 별표(`*`)나 백틱(`` ` ``) 없이 평문으로 적는다. `01절`/`04절` 같은 내부 파일명 절 호칭과 `424개`·`74개`·`31개`·`84개`·`26개` 같은 검증 집계 숫자를 본문에 쓰지 말고 `report-context/coverage.json`을 평문으로 안내한다.
