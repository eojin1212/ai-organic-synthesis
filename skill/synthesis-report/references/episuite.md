# EPI Suite Web BETA | 물성, 이온화, ASKCOS 온도 대조 및 환경거동 해석

표 5(`{{TABLE:TAB-6}}`)에는 다섯 물질의 **Log Kow 예측·DB, WSKow(SMILES·CAS), WaterNT(CAS), 수용해도 DB** 여섯 지표만 수록된다(녹는점·끓는점은 표 5에 포함되지 않으며 그림 6 `FIG-8`과 그림 7 `FIG-9`에서 비교한다).

## 조회 구성과 값 출처 구분

US EPA EPI Suite Web BETA에서 다섯 물질의 중성 SMILES와 CAS 번호를 총 10회 조회(CSV·DOCX 20개 무결성 통과)하였다. 예측값(ESTIMATED)과 DB 수록값(Experimental 열)을 구분하며, DB 녹는점 중 1-나프톨(`{{epi.1_naphthol.mp.db}}`)과 이소프로필아민(`{{epi.isopropylamine.mp.db}}`)은 각각 Phenols·Amine slope analogy 유추값, 에피클로로히드린(`{{epi.epichlorohydrin.mp.db}}`)은 Physprop 계산 유도값이다. 프로프라놀롤 DB 녹는점(`{{epi.propranolol.mp.db}}`)은 출처·직접 측정 여부가 미확인이며, 1-나프틸 글리시딜 에터는 비교 물성 DB가 N/A다.

## 물질별 물리적 상태, 수용해도·Log Kow 및 이온화(Log D)

- **녹는점·끓는점과 상온(25 °C, 1기압) 물리적 상태 (그림 6)**: 강직한 나프탈렌 고리와 수소결합을 지닌 1-나프톨·프로프라놀롤 자유염기(DB MP `{{epi.propranolol.mp.db}}` 대 예측 `{{epi.propranolol.mp.cas}}`, 차이 `{{epi.propranolol.mp.abs}}`)는 상온 고체이며, 중간체도 예측 기준 상온 고체로 추정된다. 반면 소분자 지방족 출발물질인 에피클로로히드린(DB BP `{{epi.epichlorohydrin.bp.db}}`)과 이소프로필아민(DB BP `{{epi.isopropylamine.bp.db}}` > 25 °C)은 모두 상온 순물질 액체(이소프로필아민은 저비점 액체)다.
- **수용해도와 Log Kow의 구조적 대비 (표 5)**: 작은 극성 지방족 출발물질(이소프로필아민·에피클로로히드린)은 낮은 Log Kow와 매우 높은 수용해도를 보이는 반면, 나프탈렌 고리를 지닌 세 물질(1-나프톨·중간체·프로프라놀롤 자유염기)은 높은 Log Kow와 낮은 중성 수용해도를 나타낸다. 이 극명한 친수성·친유성 대비는 반응 후 수세·액-액 추출로 미반응 아민과 무기염을 수층으로 분리하고 유기층에서 자유염기를 회수하는 일반 후처리 원리와 부합한다. 한편 분자 조각 모델(`KOWWIN`, `MPBPWIN MP·BP`, `WaterNT`)은 SMILES·CAS 조회가 동일하지만 `WSKOWWIN`(예: 프로프라놀롤 SMILES `{{epi.propranolol.wskow.smiles}}` 대 CAS `{{epi.propranolol.wskow.cas}}`)과 증기압은 DB 수록값이 있는 네 물질에서만 달라졌다(내부 입력 대체 이력은 내보내기에 미기록).
- **자유염기 이온화와 Log D**: Log Kow는 중성 종의 분배계수인 반면 **Log D**는 특정 pH에서 이온화 종까지 반영한다. 프로프라놀롤 자유염기의 염기성 이차 아민은 중성·산성 수용액에서 양성자화되므로 실제 수용액 유효 친유성(Log D)은 중성 Log Kow(`{{epi.propranolol.logkow.db}}`)보다 낮아지고 수용해도는 크게 상승한다(임상 염산염 제형화의 화학적 배경). 1-나프톨 역시 염기 조건에서 수용성 나프톡사이드 음이온으로 전환된다.

## ASKCOS 반응 온도와 순물질 물성 대조 (그림 7)

- **S1 대조**: ASKCOS S1 반응 온도(`{{ask.S1.1.temp}}`~`{{ask.S1.3.temp}}`)는 상온 고체인 1-나프톨의 녹는점(`{{epi.1_naphthol.mp.db}}`)보다 훨씬 낮아 용매 용해 또는 염기 탈양성자화가 필수적이며, 에피클로로히드린은 액체 영역이나 25 °C 증기압(`{{epi.epichlorohydrin.vp}}`)에 따른 증기 관리가 필요하다.
- **S2 대조 (핵심 발견)**: 이소프로필아민의 예측 끓는점(`{{epi.isopropylamine.bp.cas}}`)과 DB 수록 끓는점(`{{epi.isopropylamine.bp.db}}`) 사이에 `{{epi.isopropylamine.bp.abs}}`의 큰 격차가 존재한다. 예측 끓는점만 보면 ASKCOS S2 2순위 메탄올 온도(`{{ask.S2.2.temp}}`)가 끓는점 미만으로 보이지만, DB 끓는점 기준으로는 S2 세 예측 온도(`{{ask.S2.2.temp}}`~`{{ask.S2.3.temp}}`) 전부가 순물질 끓는점을 크게 상회한다. 따라서 S2 공정 설계에서는 저비점 아민의 휘발 손실과 압력 검토가 핵심 제약으로 부각된다(혼합계 기포점은 용매·농도·압력에 의존하므로 특정 장치를 단정하지 않음).

## 휘발성 및 환경거동 지표의 화학적 의미

- **휘발성(VP·HLC)**: 이소프로필아민(`{{epi.isopropylamine.vp}}`)과 에피클로로히드린(`{{epi.epichlorohydrin.vp}}`)은 높은 증기압·헨리상수로 공기 중 휘발 및 증기 노출 관리의 핵심 대상이며, 방향족 고분자량 계열 특히 프로프라놀롤(`{{epi.propranolol.vp}}`, `{{epi.propranolol.hlc}}`)은 사실상 비휘발성이다.
- **생물축적(BCF·BAF)과 생분해(BioWin3·4)**: 생물농축·축적 추정치는 친수성 지방족 출발물질에서 매우 낮고, 나프탈렌 고리로 친유성이 커진 프로프라놀롤(`{{epi.propranolol.bcf}}`, `{{epi.propranolol.baf}}`)에서 가장 높다. 생분해 지표 역시 단순 지방족 이소프로필아민(`{{epi.isopropylamine.bio3}}`, `{{epi.isopropylamine.bio4}}`)이 가장 높고, 융합 방향족·에터·아민을 지닌 프로프라놀롤(`{{epi.propranolol.bio3}}`, `{{epi.propranolol.bio4}}`)과 중간체에서 낮아 구조 복잡도에 따른 난분해성 경향을 반영한다(실측 반감기·위해성 판정이 아닌 예비 선별 지표).

출처: https://episuite.dev/EpiWebSuite/#/, results/propranolol/tables/episuite_property_comparison.csv, validation/episuite_environment_outputs.csv, validation/episuite_ui_reference_notes.md.
