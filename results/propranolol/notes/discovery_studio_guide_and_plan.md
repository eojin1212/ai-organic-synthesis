> 공개 검토용 사본 · 경로만 정리. 과거 환경/계획은 현재 실행 지시가 아님.

# BIOVIA Discovery Studio 2025 3차원 구조 및 반응 부위 접근성 분석 계획서 · 초보자 GUI 실습 가이드

> **현재 실행 상태: `미실행 (사용자 GUI 직접 실행 및 캡처 대기)`**
>
> - 이 문서는 **실제 Discovery Studio GUI를 아직 실행하지 않은 준비 단계**에서 작성되었습니다.
> - Discovery Studio 2025는 마우스로 화면을 돌려가며 보는 그래픽(GUI) 프로그램이므로, 터미널에서 억지로 자동화하지 않고 **검증된 3차원 분자 파일**과 **초보자용 클릭 순서 안내서**를 먼저 준비했습니다.
> - **중요 원칙:** 기존에 RDKit이나 MOPAC 단계에서 만든 이미지는 절대로 Discovery Studio 결과로 사용하지 않으며, 실제로 계산하지 않은 표면적(SASA)·거리·에너지 수치도 임의로 만들지 않습니다.

---

## 1. 설치된 BIOVIA Discovery Studio 환경 및 무료/유료 기능 구분

| 항목 | 실제 확인 결과 |
|---|---|
| 프로그램명 | BIOVIA Discovery Studio 2025 Client |
| 버전 / 빌드 | `25.1.0` (`buildinfo.txt`: `518165 20241010 2048`) |
| 개발사 | Dassault Systèmes |
| 실행 파일 위치 | `<system-drive>/Program Files\BIOVIA\Discovery Studio 2025\bin\DiscoveryStudio2025.exe` |
| 라이선스 폴더 확인 | `<system-drive>/Program Files (x86)\BIOVIA\LicensePack\share\license\data\tempdata.dat`만 확인됨 (상용 서버 라이선스 파일 미확인) |
| 예상 사용 가능 모드 | **무료 Discovery Studio Visualizer 클라이언트 기능** |

### 무료 Visualizer 기능 vs 유료/서버 기능 구분

- **무료 Visualizer에서 사용 가능한 기능 (이번 프로젝트에서 사용)**
  1. `.sdf` / `.mol` 3차원 분자 파일 열기
  2. **Ball and Stick (공과 막대)** 모양으로 결합과 원자 확인
  3. **CPK (Space-Filling, 공간 채움)** 모양으로 원자의 실제 부피(반데르발스 반지름)와 빽빽함(입체장애) 확인
  4. **분자 표면(Molecular Surface / Solvent Surface)** 표시 및 투명도 조절
  5. 특정 반응 중심 원자 선택 및 색상 강조
  6. 3차원 화면 회전(친핵체 후면 접근 시점 관찰) 및 `.png` 이미지 저장
- **유료 또는 Discovery Studio Server 라이선스가 필요한 기능 (이번 프로젝트에서 사용 금지 / 미확인)**
  - CHARMm 힘장 에너지 최소화, 분자동역학(Simulation), 도킹(Docking), ADMET 프로토콜 등 서버 기반 유료 계산 기능
  - **용매 접근 가능 표면적(SASA) 정량 계산:** 무료 Visualizer의 표면 표시 기능에서 정량 수치(Å²)를 직접 제공하는지 여부는 실제 GUI에서 확인해야 합니다. 지원되지 않으면 억지로 수치를 추정하지 않고 **정성적 시각화 결과(CPK 및 분자 표면 관찰)**로 명확히 구분하여 보고서에 기록합니다.

---

## 2. 수업 자료 요구사항 요약

교수님 수업 자료(`week4-formal-charge-ds-mopac-concise.pptx`, `w13_수율과_반응조건_코딩에이전트_활용_실습용.pptx` 19~21쪽 4.4~4.5절)의 핵심 분석 순서는 다음과 같습니다.

1. **3차원 분자 구조 열기 및 확인:** MOPAC 등으로 최적화한 3D 구조(`.sdf`/`.mol`)를 열고 수소(H)와 결합이 올바르게 표시되는지 확인합니다.
2. **반응 중심 원자 색상 강조:** 반응이 일어나는 핵심 원자(예: 1-나프틸 글리시딜 에터의 에폭사이드 바깥쪽 말단 탄소 vs 안쪽 내부 탄소)를 서로 다른 눈에 띄는 색으로 칠합니다.
3. **CPK (Space-Filling) 전환:** 원자의 실제 부피를 보여 주는 CPK 모드로 바꿔서 주변 원자들이 반응 중심을 얼마나 가리고 있는지(입체장애) 관찰합니다.
4. **후면 공격(Backside Approach) 방향에서 관찰:** 친핵체가 다가오는 방향(끊어질 C-O 결합의 반대쪽)으로 분자를 돌려 보며, 어느 탄소가 공간적으로 더 열려 있는지 시각적으로 비교합니다.

---

## 3. 입력 파일 준비 및 6항목 자동 검증 결과

MOPAC 23.2.5(PM7)로 최적화한 5개 물질의 3차원 좌표를 그대로 유지하면서, **XYZ 파일에서 결합을 추측하지 않고 기존 RDKit 분자의 정확한 결합 연결성과 결합 차수를 보존**하여 `.sdf` 및 `.mol` 파일로 변환했습니다.

- 변환·검증 스크립트: `final-project/skill/synthesis-report/scripts/prepare_ds_structures.py`
- 검증 원본 JSON: `final-project/results/propranolol/raw/discovery_studio/ds_structure_conversion_verification.json`
- 검증 요약 CSV: `final-project/results/propranolol/tables/ds_structure_verification.csv`
- 실행 로그: `final-project/logs/prepare_ds_structures.log`

| 물질 | 준비된 SDF 파일 (`results/propranolol/raw/discovery_studio/`) | 원자 수 | 결합 수 | 최대 좌표 오차 (Å) | 결합 길이 범위 (Å) | 3D 입체화학 | 6항목 검증 통과 |
|---|---|---:|---:|---:|---|---|---|
| 프로프라놀롤 | `propranolol_mopac_pm7.sdf` (`.mol` 포함) | 40 | 41 | 0.000049 | 0.9799 ~ 1.5459 | `#6 C5(R)` | **모두 통과 (True)** |
| 1-나프톨 | `1_naphthol_mopac_pm7.sdf` (`.mol` 포함) | 19 | 20 | 0.000049 | 0.9886 ~ 1.4279 | 비카이랄 | **모두 통과 (True)** |
| 에피클로로히드린 | `epichlorohydrin_mopac_pm7.sdf` (`.mol` 포함) | 10 | 10 | 0.000042 | 1.0876 ~ 1.7783 | `#3 C2(R)` | **모두 통과 (True)** |
| 1-나프틸 글리시딜 에터 | `1_naphthyl_glycidyl_ether_mopac_pm7.sdf` (`.mol` 포함) | 27 | 29 | 0.000049 | 1.0833 ~ 1.5120 | `#8 C7(R)` | **모두 통과 (True)** |
| 이소프로필아민 | `isopropylamine_mopac_pm7.sdf` (`.mol` 포함) | 13 | 12 | 0.000046 | 1.0045 ~ 1.5364 | 비카이랄 | **모두 통과 (True)** |

> **참고:** 6개 검증 항목은 ① 원자 개수 일치, ② 원소 종류 및 순서 일치, ③ 결합 연결성 및 결합 차수 일치, ④ 3D 좌표 오차 ≤ 0.0001 Å(V2000 소수점 4자리 정밀도 한계), ⑤ 3D 입체화학(R/S) 일치, ⑥ 기존 canonical SMILES 일치입니다. 5개 물질 모두 `.sdf`와 `.mol` 양쪽에서 6항목을 전부 통과했습니다.

---

## 4. 초보자용 BIOVIA Discovery Studio 2025 클릭 순서 안내

### 1단계: 프로그램 켜고 파일 열기
1. 바탕화면이나 시작 메뉴에서 **Discovery Studio 2025**를 실행합니다.
   - 경로: `<system-drive>/Program Files\BIOVIA\Discovery Studio 2025\bin\DiscoveryStudio2025.exe`
2. 왼쪽 위 메뉴에서 **`File` → `Open...`** 을 누릅니다.
3. 아래 폴더로 이동해서 원하는 물질의 `.sdf` 파일을 엽니다.
   - 폴더 경로: `results/propranolol/raw/discovery_studio/`
   - (한 번에 1개 물질씩 열어서 작업하는 것이 초보자에게 가장 헷갈리지 않습니다.)

### 2단계: 마우스로 분자 돌려 보기 (기본 조작)
- **오른쪽 마우스 버튼 누른 채 드래그:** 분자를 360도 회전
- **마우스 휠 굴리기 (또는 왼쪽+오른쪽 동시 드래그):** 확대 / 축소
- **가운데 휠 버튼 누른 채 드래그:** 화면 상하좌우 이동
- **왼쪽 마우스 클릭:** 원자 1개 선택 (`Shift` 키를 누른 채 클릭하면 여러 개 동시 선택)

### 3단계: 원하는 반응 중심 원자 정확히 찾아서 색칠하기
1. 키보드에서 **`Ctrl + H`** 를 누르면 왼쪽에 **Hierarchy(계층 구조) 창**이 열립니다.
2. 왼쪽 계층 목록에서 분자 이름 옆의 작은 화살표(`▸`)를 펼쳐 원자 목록을 봅니다.
   - **초보자 꿀팁:** 3D 화면에서 마우스로 원자를 클릭하면 왼쪽 목록에서도 그 원자가 자동으로 노란색으로 선택됩니다! 반대로 왼쪽 목록에서 원자 이름(`O1`, `C8` 등)을 클릭하면 3D 화면에서 그 원자가 노란색으로 반짝입니다.
3. 색을 바꿀 원자를 선택한 상태에서:
   - 마우스 **오른쪽 클릭 → `Display Style...`** (또는 상단 메뉴 **`View` → `Display Style`**)
   - **`Atom`** 탭에서 **`Color`** 를 **`Custom`** 으로 바꾸고, 아래 표의 추천 색(주황, 파랑, 빨강 등)을 고른 뒤 **`Apply`** 를 누릅니다.
   - *(선택)* 원자 번호/이름 라벨을 화면에 띄우고 싶으면 상단 메뉴 **`Structure` → `Labels` → `Add...`** 에서 `Atom Name`을 선택해 켤 수 있습니다.

### 4단계: 표시 모양 바꾸기 (Ball and Stick / CPK / 분자 표면)
1. **배경색을 흰색으로 바꾸기 (보고서용으로 훨씬 깔끔함):**
   - 3D 화면 빈 곳에서 **오른쪽 클릭 → `Display Style...`** → **`Graphics`** 탭 → **`Background`** 색상을 **흰색(White)**으로 변경
2. **Ball and Stick (공과 막대) 보기:**
   - 아무것도 선택하지 않은 상태에서 3D 빈 공간 **오른쪽 클릭 → `Display Style...`** → **`Atom`** 탭 → Display style을 **`Ball and Stick`** 으로 선택
3. **CPK (Space-Filling, 공간 채움) 보기:**
   - 같은 **`Display Style...` → `Atom`** 탭에서 **`CPK`** 를 선택합니다. (원자들이 풍선처럼 커져서 실제 부피와 가림 현상이 한눈에 보입니다.)
4. **분자 표면(Molecular Surface) 씌우기:**
   - 상단 메뉴 **`Chemistry` → `Surface` → `Add...`** (또는 3D 빈 공간 **오른쪽 클릭 → `Surface` → `Add...`**)
   - Surface Type에서 **`Solvent`** (또는 `Soft` / `Van der Waals`) 선택
   - **`Transparency` (투명도)** 를 `50% ~ 70%` 정도로 설정하면 겉표면과 안쪽 Ball and Stick 구조를 동시에 볼 수 있습니다.
   - 표면을 지우려면 왼쪽 계층 창(`Ctrl+H`)에서 `Surface` 항목을 클릭하고 `Delete` 키를 누르면 됩니다.

### 5단계: 이미지(PNG) 저장하기
1. 분자가 잘 보이게 각도를 맞춥니다.
2. 상단 메뉴 **`File` → `Save As...`** 를 누릅니다.
3. 저장 폴더를 반드시 **`results/propranolol/figures/`** 로 지정합니다.
4. 파일 형식을 **`Image Files (*.png)`** 로 바꾸고, 아래 6절 표의 **정확한 파일명**으로 저장합니다.
   - *(만약 `Save As`에 PNG가 보이지 않으면 `File` → `Export` → `Image` 또는 Windows 캡처 도구 `Win + Shift + S`로 3D 화면만 깔끔하게 잘라 같은 파일명으로 저장해도 됩니다.)*

### 6단계: 정량 SASA(용매 접근 가능 표면적) 무료 지원 여부 확인 (선택)
- 분자 표면을 만든 뒤 왼쪽 계층 창(`Ctrl+H`)에서 `Surface`를 클릭하고, 오른쪽 아래 **Properties Explorer (`Ctrl + E`)** 에서 표면적(Area, Å²) 숫자가 표시되는지 확인해 주세요.
- 숫자가 보이면 기록해 두시고, 보이지 않으면(무료 Visualizer 미지원) **정량 SASA = 미지원(N/A)** 으로 두고 정성적 CPK/표면 시각화 결과만 사용합니다.

---

## 5. 물질별 강조할 반응 중심 원자 안내표

> **원자 이름 읽는 법:** Discovery Studio는 `.sdf` 파일을 열 때 보통 **원소별 순서 이름(`C1, C2, ..., O1, N1`)**으로 표시합니다. 혹시 파일 줄 번호로 표시되는 경우를 대비해 `줄 번호(1-based)`도 함께 적었습니다. 가장 확실한 방법은 **3D 그림을 보며 직접 클릭해 확인**하는 것입니다.

### ① 1-나프톨 (`1_naphthol_mopac_pm7.sdf`) — 1단계 친핵체
| 원소별 이름 (DS 표기) | 파일 줄 번호 | 원소 | 역할 | 추천 강조 색 |
|---|---:|---|---|---|
| **`O1`** | `#1` (`O1`) | O | **핵심 반응 중심:** 페놀성 산소(-OH). 염기가 수소를 떼어내면 친핵체가 됨 | 빨강 또는 주황 |
| `H1` | `#12` (`H12`) | H | 페놀 -OH의 산성 수소 | 연두 |
| `C1` | `#2` (`C2`) | C | -OH가 붙어 있는 나프탈렌 1번 탄소 | 노랑 |

### ② 에피클로로히드린 (`epichlorohydrin_mopac_pm7.sdf`) — 1단계 친전자체
| 원소별 이름 (DS 표기) | 파일 줄 번호 | 원소 | 역할 | 추천 강조 색 |
|---|---:|---|---|---|
| **`C1`** | `#2` (`C2`) | C | **핵심 반응 중심 (CH2-Cl 탄소):** 염소(Cl)가 붙은 1차 탄소 (SN2 공격 자리) | 주황 |
| **`Cl1`** | `#1` (`Cl1`) | Cl | 이탈기(빠져나가는 염소 원자) | 초록 |
| **`C3`** | `#4` (`C4`) | C | 에폭사이드 바깥쪽 말단 탄소 (경쟁적 개환 공격 가능 자리) | 파랑 |
| `C2` | `#3` (`C3`) | C | 에폭사이드 안쪽 내부 탄소 (카이랄 중심 `#3 C2(R)`) | 하늘 |
| `O1` | `#5` (`O5`) | O | 삼각형 에폭사이드 고리의 산소 | 빨강 |

### ③ 1-나프틸 글리시딜 에터 (`1_naphthyl_glycidyl_ether_mopac_pm7.sdf`) — 2단계 핵심 기질 ★가장 중요★
| 원소별 이름 (DS 표기) | 파일 줄 번호 | 원소 | 역할 | 추천 강조 색 |
|---|---:|---|---|---|
| **`C8`** | `#9` (`C9`) | C | **핵심 반응 중심 — 에폭사이드 말단 탄소 (CH2):** 이소프로필아민의 질소가 주로 공격하는 바깥쪽 탄소 | **주황 (Orange)** |
| **`C7`** | `#8` (`C8`) | C | **비교 대상 — 에폭사이드 내부 탄소 (CH):** 나프톡시메틸기가 붙은 안쪽 카이랄 탄소 (`#8 C7(R)`) | **파랑 (Blue)** |
| `O2` | `#10` (`O10`) | O | 에폭사이드 고리 산소 (2단계에서 열리며 -OH가 됨) | 빨강 |
| `O1` | `#6` (`O6`) | O | 나프탈렌 고리와 연결된 아릴 에터 산소 | 보라 |

- **수업 4.5절 핵심 관찰 포인트:** `C8`(주황, 바깥쪽)과 `C7`(파랑, 안쪽)을 서로 다른 색으로 칠한 뒤 **CPK 모드**로 바꾸고, `O2`(에폭사이드 산소)의 반대쪽(친핵체 후면 공격 방향)에서 바라보세요. 바깥쪽 `C8`이 안쪽 `C7`에 비해 얼마나 덜 가려져 있는지(접근성 차이) 비교하는 것이 핵심입니다!

### ④ 이소프로필아민 (`isopropylamine_mopac_pm7.sdf`) — 2단계 친핵체
| 원소별 이름 (DS 표기) | 파일 줄 번호 | 원소 | 역할 | 추천 강조 색 |
|---|---:|---|---|---|
| **`N1`** | `#4` (`N4`) | N | **핵심 친핵성 원자:** 비공유 전자쌍으로 에폭사이드를 공격하는 아민 질소(-NH2) | 파랑 |
| `C2` | `#2` (`C2`) | C | 양쪽 두 메틸기(-CH3)가 붙어 질소 주변 부피를 만드는 메틴 탄소 | 노랑 |

### ⑤ 프로프라놀롤 (`propranolol_mopac_pm7.sdf`) — 최종 생성물
| 원소별 이름 (DS 표기) | 파일 줄 번호 | 원소 | 역할 | 추천 강조 색 |
|---|---:|---|---|---|
| **`N1`** | `#4` (`N4`) | N | 2단계 반응으로 만들어진 2차 아민 질소(-NH-) | 파랑 |
| **`O1`** | `#7` (`O7`) | O | 에폭사이드가 열리며 생긴 하이드록실기 산소(-OH) | 빨강 |
| `C5` | `#6` (`C6`) | C | 프로프라놀롤의 카이랄 중심 탄소 (`#6 C5(R)`) | 주황 |
| `O2` | `#9` (`O9`) | O | 1단계에서 만들어진 아릴 에터 산소(-O-) | 보라 |

---

## 6. 저장할 스크린샷 목록 (체크리스트)

전체 체크리스트 CSV: `final-project/results/propranolol/tables/ds_screenshot_checklist.csv`  
저장 폴더: `results/propranolol/figures/`

| 번호 | 물질 | 보기 모드 | 저장할 정확한 파일명 | 우선순위 | 현재 상태 |
|---|---|---|---|---|---|
| DS01 | 1-나프톨 | Ball and Stick + 반응 중심 | `ds_01_1_naphthol_ball_stick.png` | 필수 | 미실행 |
| DS02 | 1-나프톨 | CPK + 분자 표면 | `ds_02_1_naphthol_cpk_surface.png` | 필수 | 미실행 |
| DS03 | 에피클로로히드린 | Ball and Stick + 반응 중심 | `ds_03_epichlorohydrin_ball_stick.png` | 필수 | 미실행 |
| DS04 | 에피클로로히드린 | CPK 후면 접근 시점 | `ds_04_epichlorohydrin_cpk_access.png` | 필수 | 미실행 |
| DS05 | 1-나프틸 글리시딜 에터 | Ball and Stick + 반응 중심 | `ds_05_glycidyl_ether_ball_stick.png` | **필수(핵심)** | 미실행 |
| DS06 | 1-나프틸 글리시딜 에터 | CPK 후면 접근 시점 (수업 4.5절) | `ds_06_glycidyl_ether_cpk_backside.png` | **필수(핵심)** | 미실행 |
| DS07 | 1-나프틸 글리시딜 에터 | 반투명 분자 표면 + Ball and Stick | `ds_07_glycidyl_ether_surface.png` | **필수(핵심)** | 미실행 |
| DS08 | 이소프로필아민 | Ball and Stick + CPK | `ds_08_isopropylamine_ball_cpk.png` | 필수 | 미실행 |
| DS09 | 프로프라놀롤 | Ball and Stick + 핵심 작용기 | `ds_09_propranolol_ball_stick.png` | 필수 | 미실행 |
| DS10 | 프로프라놀롤 | CPK 또는 분자 표면 | `ds_10_propranolol_cpk_surface.png` | 필수 | 미실행 |

---

## 7. 과학적 해석 주의사항 및 분석의 한계

1. **정성적 시각화 vs 정량 분석의 구분:** 무료 Discovery Studio Visualizer에서 정량 SASA 수치(Å²)를 직접 계산할 수 없다면, CPK 및 분자 표면 그림은 **정성적(눈으로 비교하는) 입체 접근성 관찰 결과**로만 기술합니다. 계산하지 않은 SASA, 원자 간 거리, 상호작용 에너지 수치를 임의로 적지 않습니다.
2. **표면 노출 ≠ 반응 경로·선택성 입증:** 3차원 표면이나 CPK 그림에서 에폭사이드 말단 탄소(`C8`)가 내부 탄소(`C7`)보다 더 열려 보인다는 시각적 관찰은 **입체장애 관점의 정성적 참고 근거**일 뿐이며, 그것만으로 실제 용액 내 반응 경로, 위치선택성(regioselectivity), 입체선택성, 또는 실험적 성공을 입증했다고 단정할 수 없습니다.
3. **단일 기상(진공) Conformer 한계:** 입력으로 사용한 3D 좌표는 MOPAC PM7 기상(진공) 조건에서 계산한 단일 R형 conformer입니다. 실제 용매(예: 에탄올, 물, DMF 등) 속에서는 분자 모양이 자유롭게 회전(conformer 분포)하고 용매 분자가 둘러싸므로, 정지된 단일 3D 구조와 차이가 있을 수 있습니다.
4. **도구 결과의 엄격한 분리:** RDKit이나 Matplotlib으로 그린 3D 그림은 절대로 Discovery Studio 결과로 표기하지 않습니다. 사용자가 실제 Discovery Studio 2025 GUI에서 저장한 PNG 파일만 Discovery Studio 결과로 기록합니다.
