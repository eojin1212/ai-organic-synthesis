> 공개 검토용 사본 · 경로만 정리. 과거 환경/계획은 현재 실행 지시가 아님.

# EPI Suite 물성 예측 환경 조사 · 실행 계획 및 초보자 안내서

> **현재 실행 상태: `미실행 (로컬 PC 미설치 · 사용자 직접 웹 조회 또는 설치 승인 대기)`**
>
> - 이 문서는 EPI Suite 물성 예측을 수행하기 전 **환경 조사, 5개 물질 SMILES 검증, 예측 계획 및 초보자용 클릭 가이드**를 정리한 준비 문서입니다.
> - **절대 원칙:** 아직 EPI Suite를 직접 실행하지 않았으므로 **끓는점(BP)·녹는점(MP) 등의 물성값을 임의로 생성하거나, 교수님 수업 슬라이드의 예시 숫자를 우리 실행 결과로 복사하지 않았습니다.**

---

## 1. 기존 교수님 수업 자료 조사 결과

PC에 보관된 수업 슬라이드 2종에서 EPI Suite 관련 실습 지침과 가산점 요구사항을 직접 확인했습니다.

1. **`w3-1_environmental_fate_epa_suite_exercise.pptx` (3주차 물성 실습, 13~16쪽)**
   - **검색 방식:** EPI Suite에서 **CAS 번호 또는 물질명(또는 SMILES)** 으로 검색
   - **끓는점/녹는점 모듈:** **`MPBPWIN`** — 반드시 **추정값(`ESTIMATED`)** 과 **실험 측정값(`EXPERIMENTAL`)** 및 **출처(`REFERENCE`)** 를 구분하여 읽음
   - **추가 물성 예시(16쪽):** 물 용해도 조회 시 **`WSKOWWIN`** (ESTIMATED), **`WATERNT`** (ESTIMATED), **`EXPERIMENTAL`** 처럼 **예측에 사용한 세부 모델명까지 반드시 기록**
2. **`w13_수율과_반응조건_코딩에이전트_활용_실습용.pptx` (32~33쪽, 4.1~4.2절 가산점 분석)**
   - **가산점 핵심 질문:** *"반응 온도에서 반응물이 고체나 기체가 되어 반응이 어려워지지 않는가?"*
   - **교수님이 사용한 실제 프로그램:** 미국 EPA 공식 **EPI Suite 웹 베타 (`https://episuite.dev/EpiWebSuite/#/`)**
   - **교수님 3단계 분석 절차:**
     1. 경로 단계의 반응물·생성물과 조건 모델(**ASKCOS**)의 예측 반응 온도를 정리한다.
     2. EPI Suite(**MPBPWIN**)에서 5개 물질의 **녹는점(MP, °C)** 과 **끓는점(BP, °C)** 을 조회한다. 이때 **실험값(EXPERIMENTAL)과 예측값(ESTIMATED)을 명확히 구분**한다.
     3. 우리 신규 ASKCOS 예측 반응 온도와 각 물질의 녹는점·끓는점을 비교해, 반응 온도에서 고체(용매 용해 필요)인지, 액체인지, 끓는점 초과(기화·환류/밀폐 관리 필요)인지 점검한다.

---

## 2. 로컬 PC 설치 여부 및 미국 EPA 공식 배포처 조사

### 2-1. 로컬 PC 설치 점검 결과: **미설치**
- 표준 설치 경로(`<system-drive>/EPISuite*`, `<system-drive>/EPI*`, `<system-drive>/Program Files\EPI*`, `<system-drive>/Program Files (x86)\EPI*`, `EPA*`), Windows 프로그램 제거 레지스트리, 시작 메뉴, 시스템 PATH, `Downloads` 폴더를 모두 점검한 결과 **로컬 PC에 EPI Suite가 설치되어 있지 않습니다.**
- 본 단계에서는 사용자 승인 없이 프로그램을 설치하거나 비공식 사이트에서 다운로드하지 않았습니다.

### 2-2. 미국 EPA 공식 배포처 · 버전 · 무료 여부 · Windows 호환성

미국 환경보호청(US EPA)은 EPI Suite™를 **완전 무료(Public Domain, 유료 라이선스 불필요)** 로 두 가지 공식 방식으로 제공합니다.

| 구분 | 방법 A: **EPI Suite™ 웹 베타 v1.0** *(추천 · 교수님 수업 방식)* | 방법 B: **EPI Suite™ v4.11 Windows 설치판** |
|---|---|---|
| 공식 주소 | `https://episuite.dev/EpiWebSuite/#/`<br>(안내 페이지: `https://www.epa.gov/tsca-screening-tools/epi-suitetm-estimation-program-interface`) | `https://www.epa.gov/tsca-screening-tools/download-epi-suitetm-estimation-program-interface-v411` |
| 배포처 / 비용 | US EPA 공식 (Public Domain, **완전 무료**) | US EPA 공식 (Public Domain, **완전 무료**, `EPI411.exe` 약 70.4 MB) |
| 설치 필요 여부 | **설치 불필요** (웹 브라우저에서 즉시 실행) | PC 설치 필요 (기본 경로 `<system-drive>/EPISUITE41`) |
| Windows 10/11 호환성 | **매우 좋음** (OS 호환성 문제 없음) | **주의:** EPA 공식 공지상 구버전 v4.11은 최신 Windows 10/11에서 실행 오류가 발생할 수 있어, 오류 시 공식 웹 베타(방법 A) 사용을 권장함 |
| 장점 | 설치 오류 없음, 교수님 슬라이드 33과 100% 동일 도구, SMILES/CAS 검색 + JSON/PDF/텍스트 출력 저장 용이 | 오프라인 실행 및 `episuite_batch_input.txt` 일괄 배치 실행 지원 |

---

## 3. 분석 대상 5개 물질 RDKit 검증 결과

기존 합성 경로([route_reactions.json](../raw/route_reactions.json)) 및 MOPAC 계산([mopac_summary.json](../../../evidence/raw/mopac/mopac_summary.json))에서 사용한 동일한 SMILES를 불러와 RDKit(`2023.09.6`)으로 검증했습니다.

- 검증 스크립트: [prepare_episuite_inputs.py](../../../skill/synthesis-report/scripts/prepare_episuite_inputs.py)
- 입력 물질 검증 CSV: [episuite_input_molecules.csv](../tables/episuite_input_molecules.csv)
- 배치/복사용 텍스트 파일: [episuite_batch_input.txt](../raw/episuite/episuite_batch_input.txt)
- 실행 로그: [prepare_episuite_inputs.log](../../../evidence/logs/prepare_episuite_inputs.log)

| 물질 | 영문명 | 검증된 Canonical SMILES | 분자식 | 분자량 (g/mol) | 전하 / 조각 수 | 참고 CAS 번호 (중성 기준) |
|---|---|---|---|---:|---|---|
| **프로프라놀롤** | Propranolol (free base) | `CC(C)NCC(O)COc1cccc2ccccc12` | `C16H21NO2` | 259.349 | `0` / `1` (중성 자유염기) | **`525-66-6`** *(염산염 `318-98-9` 금지!)* |
| **1-나프톨** | 1-Naphthol | `Oc1cccc2ccccc12` | `C10H8O` | 144.173 | `0` / `1` (중성) | `90-15-3` |
| **에피클로로히드린** | Epichlorohydrin | `ClCC1CO1` | `C3H5ClO` | 92.525 | `0` / `1` (중성) | `106-89-8` |
| **1-나프틸 글리시딜 에터** | 1-Naphthyl glycidyl ether | `c1ccc2c(OCC3CO3)cccc2c1` | `C13H12O2` | 200.237 | `0` / `1` (중성) | `2461-42-9` |
| **이소프로필아민** | Isopropylamine | `CC(C)N` | `C3H9N` | 59.112 | `0` / `1` (중성 자유염기) | `75-31-0` |

- 5개 물질 모두 `rdkit_valid=True`, `formula_matches_mopac=True`, `matches_route_reactions_json=True`, `is_neutral_non_salt=True` 확인 완료.

---

## 4. 물성 예측 계획 및 필수 화학적 주의사항

### 4-1. 예측할 물성 항목 및 사용 모듈
- **필수 항목 (교수님 수업 4.2절 핵심):**
  - **녹는점 (Melting Point, MP, °C)** — `MPBPWIN` 모듈
  - **끓는점 (Boiling Point, BP, °C)** — `MPBPWIN` 모듈 (정상 대기압 760 mmHg 기준 확인)
- **추가 기록 가능 항목 (EPI Suite 실행 시 함께 표시되는 주요 물성, 선택 참고용):**
  - 증기압 (`MPBPWIN` Vapor Pressure, mmHg at 25 °C) — 휘발성 보조 판단
  - 옥탄올-물 분배계수 (`KOWWIN`, Log Kow) — 소수성/극성 참고
  - 물 용해도 (`WSKOWWIN` / `WATERNT`, mg/L at 25 °C) — 용매 선택 및 수계 반응 참고 (반드시 세부 모델명 함께 기록)
- **비교 대상 반응 온도 (우리 신규 ASKCOS 실행 결과 기준):**
  - **1단계 (`S1`):** 1순위 `17.40 °C` (DMF+H2O+NaH, 충돌 주의), 2순위 `18.13 °C` (DMF+NaH), 3순위 `38.92 °C` (H2O+NaOH)
  - **2단계 (`S2`):** 1순위 `56.46 °C` (IPA), 2순위 `45.73 °C` (MeOH), 3순위 `56.75 °C` (EtOH)

### 4-2. 해석 시 반드시 지켜야 할 5가지 화학적 주의사항
1. **실험 문헌값 vs 프로그램 예측값 철저 구분:** EPI Suite는 내부 실험 데이터베이스(PhysProp)에 값이 있으면 `EXPERIMENTAL`(실험값)과 출처를 함께 보여 주고, 동시에 `ESTIMATED`(MPBPWIN 추정값)도 계산합니다. **두 값을 절대 섞지 말고 표에 별도 열(`experimental_mp_C`, `predicted_mp_C`, `experimental_bp_C`, `predicted_bp_C`)로 나란히 기록**합니다.
2. **자유염기 vs 염산염 혼용 절대 금지:**
   - 본 합성 경로의 최종 생성물은 **프로프라놀롤 자유염기 (`CC(C)NCC(O)COc1cccc2ccccc12`, CAS `525-66-6`)** 입니다.
   - 시판 의약품 정제에 흔히 쓰이는 **프로프라놀롤 염산염 (Propranolol HCl, CAS `318-98-9`)** 은 이온 결합 염이라 녹는점이 훨씬 높고 물 용해도도 완전히 다르므로 **절대로 혼용하지 않습니다.** (이소프로필아민도 자유염기 `75-31-0`만 사용!)
3. **입체화학 (라세미체 vs 단일 거울상 이성질체):** 에피클로로히드린, 1-나프틸 글리시딜 에터, 프로프라놀롤은 카이랄 중심이 1개 있으나 입력 SMILES에는 입체화학이 지정되지 않았습니다. 실험 녹는점은 라세미체(±)와 순수 (R)/(S) 이성질체 사이에 큰 차이가 날 수 있으므로 출처의 형태를 확인해 기록합니다.
4. **압력 조건 (대기압 vs 감압) 및 열분해(`dec.`):**
   - `MPBPWIN` 추정 끓는점은 **1기압(760 mmHg)** 기준이지만, 분자량이 큰 물질(예: 1-나프틸 글리시딜 에터, 프로프라놀롤)은 실제 실험에서 감압 증류 조건의 끓는점이 보고되거나 고온에서 **열분해(decomposition)** 가 일어날 수 있습니다.
   - 실험 끓는점이 없거나 감압값인 경우 이를 그대로 명시하고, 1기압 추정 끓는점을 실제 증류 가능 온도로 단정하지 않습니다.
5. **순물질 물성 ≠ 실제 반응 혼합물 거동:** 녹는점·끓는점은 순물질 기준이므로, 실제 용매에 녹은 상태나 염기(NaOH/NaH)와 반응해 이온화된 상태(예: 1-나프톨 → 나프톡사이드 염)의 실제 용해도·끓는점과는 다를 수 있음을 함께 서술합니다.

---

## 5. 초보자용 EPI Suite 실행 안내 (방법 A 추천 / 방법 B 선택)

### 방법 A: 미국 EPA 공식 EPI Suite 웹 베타 (설치 불필요 · 교수님 수업 방식 · 추천!)

1. 크롬/엣지 브라우저에서 공식 EPA 웹 베타 주소로 들어갑니다.
   - 주소: **`https://episuite.dev/EpiWebSuite/#/`**
2. 화면 상단 검색창에 아래 5개 물질의 **CAS 번호** 또는 **SMILES**를 **한 번에 하나씩** 입력하고 **`Search`** (또는 **`Run`**)를 누릅니다.
   - ① `525-66-6` (또는 `CC(C)NCC(O)COc1cccc2ccccc12`) — **프로프라놀롤 자유염기** *(검색 결과에 `Propranolol` 자유염기 구조가 맞는지 꼭 확인! `HCl`이나 `hydrochloride`가 붙은 것은 선택 금지!)*
   - ② `90-15-3` (또는 `Oc1cccc2ccccc12`) — **1-나프톨**
   - ③ `106-89-8` (또는 `ClCC1CO1`) — **에피클로로히드린**
   - ④ `2461-42-9` (또는 `c1ccc2c(OCC3CO3)cccc2c1`) — **1-나프틸 글리시딜 에터**
   - ⑤ `75-31-0` (또는 `CC(C)N`) — **이소프로필아민**
3. 결과 화면에서 **`MPBPWIN`** (Melting Point / Boiling Point / Vapor Pressure) 항목을 확인합니다.
   - **Estimated(예측값)** 과 **Experimental(실험값 + Reference)** 이 각각 무엇인지 확인합니다.
   - *(선택)* `WSKOWWIN`, `WATERNT`, `KOWWIN` 결과도 함께 볼 수 있습니다.
4. **원본 결과 저장 (가장 중요!):**
   - 화면 오른쪽 위의 **`Export` / `Download JSON` 또는 `Full Report / Print / Save`** 버튼이 있으면 클릭해서 아래 폴더에 물질별로 저장해 주세요!
   - 저장 폴더: `results/propranolol/raw/episuite/`
   - 권장 파일명 예시:
     - `episuite_propranolol.json` (또는 `.txt` / `.pdf` / 스크린샷 `.png`)
     - `episuite_1_naphthol.json`
     - `episuite_epichlorohydrin.json`
     - `episuite_1_naphthyl_glycidyl_ether.json`
     - `episuite_isopropylamine.json`

### 방법 B: 미국 EPA 공식 EPI Suite v4.11 Windows 설치판 (직접 설치를 원할 경우)

1. 미국 EPA 공식 다운로드 페이지에 접속합니다.
   - 주소: **`https://www.epa.gov/tsca-screening-tools/download-epi-suitetm-estimation-program-interface-v411`**
2. 공식 **`EPI411.exe`** 파일(약 70.4 MB)을 내려받습니다. (반드시 `epa.gov` 공식 사이트에서만 다운로드!)
3. `EPI411.exe`를 더블클릭해 압축을 풀면 `setup.exe`와 `epiwebsetup.msi`가 나옵니다.
4. `setup.exe`를 **관리자 권한으로 실행**해 기본 경로(`<system-drive>/EPISUITE41`)에 설치합니다.
   - *(주의: Windows 11에서 설치나 실행 오류가 나면 무리하게 해결하려 하지 말고, EPA가 공식 권장하는 **방법 A 웹 베타**를 사용하세요!)*
5. 설치에 성공하면 **EPIWEB 4.11**을 실행한 뒤:
   - **한꺼번에 실행(Batch Mode):** 상단 메뉴 **`File` → `Open Batch File`** → 미리 만들어 둔 `final-project/results/propranolol/raw/episuite/episuite_batch_input.txt` 선택 → **`Calculate`** 클릭 → 결과 텍스트 파일을 `final-project/results/propranolol/raw/episuite/episuite_v411_batch_output.txt`로 저장!
   - 또는 메인 화면 SMILES 칸에 하나씩 붙여넣고 **`Calculate`** → **`Save`** 로 원본 텍스트 저장!
