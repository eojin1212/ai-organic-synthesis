# 실행 전용 | 원고 조립 색인

## 형식과 수치 연결 규칙

- UTF-8, `01.md` 첫 줄 `# 제목`, `## 장`, `### 소제목`, 한 줄 한 문단. 일반 문장과 서지·URL은 평문(백틱·별표·HTML·일반 링크 제외). 화학식은 유니코드 아래첨자, SMILES와 등록값은 원형.
- `{{키}}`는 값 자리에만 삽입(단위 포함 표시값으로 자동 치환되므로 뒤에 단위나 동일 값 괄호를 중복 표기하지 않음). `resolve_fact_keys.py` 조립 시 문맥이 일치하는 단일 근거 수치(소수·점수·물성값 등)는 자동 연결되지만, 복수 후보가 공유하는 값(`0.994040`, `0.997629`, `3.16` 등)과 아래 필수 45개 키는 `{{키}}`로 명시한다.
- 일반 서술의 소규모 분류사 표현(`6단계`, `2단계`, `10점 척도`, `1~3위`, `상온 25 °C`)은 허용되나, 과학적 결과 수치·소수·비율·대규모 건수는 반드시 등록 키 또는 표를 통해 근거와 연결한다. 등록되지 않은 반올림 근사 차이는 산문에 새로 만들지 않는다.
- 필수 용어: 자유염기, 아홉 도구명(AiZynthFinder, SynthEx, ASKCOS, Parrot, Yield-BERT, DRFP, MOPAC, Discovery Studio, EPI Suite), OOD, 진단, 적용 불가, 단일, 정성, DB, Solar Pro 4(기여 고지), 참고문헌.
- 자산은 필수 그림 7개 + 표 6개만 각 1회, 빈 줄 사이 독립 행. 표 2~6은 `{{TABLE:TAB-N}}` 한 줄로 자동 조립.

## 01 | 배경·방법·역합성

- 그림 1 `FIG-1` `report-assets/structures/propranolol_target.png`
- 표 1 `TAB-8` 아홉 도구 종합 비교표 (Solar는 Markdown 표 본문 9행만 작성; 등록 캡션 `[TAB-8 AI 모델 및 추가 분석 도구의 주요 결과와 한계](validation/model_execution_summary.csv)`과 표 번호는 조립 스크립트가 자동 부여)
- 그림 2 `FIG-2` `report-assets/structures/candidate_1_epichlorohydrin_2step.png`
- 그림 3 `FIG-3` `report-assets/synthex/strategy_comparison.png`

필수 23:
- `{{target.name}}` → `프로프라놀롤` (첫 등장 영문 병기), `{{target.cas}}` → `525-66-6`, `{{target.formula}}` → `C16H21NO2`, `{{target.smiles}}` → `CC(C)NCC(O)COc1cccc2ccccc12`, `{{target.mw}}` → `259.349 g/mol`, `{{target.epi_mw}}` → `259.351 g/mol`
- Run 1: `{{az1.routes}}` → `107`, `{{az1.solved}}` → `36`, `{{az1.exported}}` → `25`, `{{az1.iterations}}` → `100`
- Run 2: `{{az2.routes}}` → `305`, `{{az2.solved}}` → `76`, `{{az2.exported}}` → `25`, `{{az2.iterations}}` → `300`, `{{az2.top}}` → `0.997629`
- 선정 후보: `{{az.rank}}` → `3`, `{{az.steps}}` → `2`, `{{az.score}}` → `0.994040`
- SynthEx: `{{sx1.status}}` → `ok`, `{{sx1.rating}}` → `9/10`, `{{sx2.status}}` → `review_failed`, `{{sx2.http}}` → `HTTP 400`, `{{sx2.rating}}` → `2/10`

주요 보조: `{{az.S1.policy}}`, `{{az.S2.policy}}`, `{{ae.S1}}`, `{{ae.S2}}`, `{{sx1.verdict}}`, `{{sx1.feasibility}}`, `{{sx1.green}}`, `{{sx2.verdict}}`, `{{sx2.feasibility}}`, `{{sx2.green}}`, `{{sx.calls}}`, `{{sx.ok_calls}}`, `{{sx.seconds}}`.

## 02 | 조건·수율

- 표 2 조건 `{{TABLE:TAB-3}}`
- `### 수율 예측 결과 및 모델 적용 한계` 직후 본문과 표 3 `{{TABLE:TAB-4}}`

필수 11:
- `{{ask.S2.2.temp}}` → `45.73 °C`
- `{{yieldbert.train}}` → `2767`, `{{yieldbert.test}}` → `1188`, `{{yieldbert.controls}}` → `6`, `{{yieldbert.r2}}` → `0.8821`, `{{yieldbert.mae}}` → `6.68 %p`
- `{{drfp.train}}` → `525`, `{{drfp.test}}` → `225`, `{{drfp.controls}}` → `3`, `{{drfp.r2}}` → `0.2906`, `{{drfp.mae}}` → `19.86 %p`

주요 보조: `{{drfp.bits}}`, `{{drfp.trees}}`, `{{drfp.shared}}`, `{{yieldbert.control_max_error}}`, `{{drfp.S1.spread}}`, `{{drfp.S2.spread}}`, `{{drfp.S1.tanimoto}}`, `{{drfp.S2.tanimoto}}`.

## 03 | PM7·입체·물성

- 표 4 PM7 `{{TABLE:TAB-5}}`
- 그림 4 S1 `FIG-6` `results/propranolol/figures/ds_step1_accessibility_composite.png`
- 그림 5 S2 `FIG-7` `results/propranolol/figures/ds_step2_accessibility_composite.png`
- 표 5 물성 `{{TABLE:TAB-6}}`
- 그림 6 녹는점·끓는점 `FIG-8` `report-assets/episuite/episuite_mp_bp_comparison.png`
- 그림 7 반응 온도 `FIG-9` `report-assets/episuite/episuite_askcos_temp_comparison.png`

필수 11:
- `{{pm.1_naphthol.O1}}` → `-0.472065 e`, `{{pm.isopropylamine.N4}}` → `-0.675093 e`
- `{{ds.count}}` → `12`, `{{ds.DS02}}` → `Ball and Stick + 반투명 Solvent Surface (probe radius 1.4 Å)`, `{{ds.DS10}}` → `Ball and Stick + 반투명 Solvent Surface (probe radius 1.4 Å)`
- `{{epi.isopropylamine.bp.cas}}` → `47.27 °C`, `{{epi.isopropylamine.bp.db}}` → `31.76 °C`, `{{epi.isopropylamine.bp.abs}}` → `15.51 °C`
- `{{epi.propranolol.mp.cas}}` → `132.76 °C`, `{{epi.propranolol.wskow.smiles}}` → `1293.10 mg/L`, `{{epi.propranolol.wskow.cas}}` → `136.94 mg/L`

주요 보조: `{{pm.conformers}}`, `{{pm.propranolol.gradient}}`, `{{pm.1_naphthol.H12}}`, `{{pm.1_naphthyl_glycidyl_ether.O6}}`, `{{pm.1_naphthyl_glycidyl_ether.O10}}`, `{{pm.1_naphthyl_glycidyl_ether.C8}}`, `{{pm.1_naphthyl_glycidyl_ether.C9}}`, `{{pm.propranolol.N4}}`, `{{pm.propranolol.O7}}`, `{{pm.propranolol.H31}}`, `{{epi.propranolol.mp.db}}`, `{{epi.propranolol.mp.abs}}`, `{{epi.isopropylamine.vp}}`, `{{epi.epichlorohydrin.vp}}`, `{{epi.propranolol.vp}}`, `{{epi.propranolol.bcf}}`, `{{epi.propranolol.baf}}`, `{{epi.propranolol.bio3}}`, `{{epi.propranolol.bio4}}`.

## 04 | 통합

표 6 후보 `{{TABLE:TAB-1}}` (자동 조립 전용; 01.md에 수동 재작성 금지). 후보 6 점수 `{{cand.6.score}}` → `0.986553`.
