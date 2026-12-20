# 최종 Skill 버전 고정 기록 (`skill-frozen-v35`) 및 최종 보고서 무결성 기록

## 1. 최종 고정 Skill 식별 정보

- **고정 버전 ID:** `skill-frozen-v35` (표 자동 캡션·수치 키 조립 치환 정상화·검토용 변환 복구·검증기 오탐 교정·과학적 표현 및 실행 기록 자동화 반영)
- **고정 일시:** 2026-12-21 05:06 (KST)
- **Skill 경로:** `skill/synthesis-report/` (총 58개 파일: `SKILL.md` 1, `references/` 16, `scripts/` 41)
- **전체 Skill SHA-256 Manifest:**
  - JSON: [validation/skill_frozen_v35_manifest.json](skill_frozen_v35_manifest.json)
  - CSV: [validation/skill_frozen_v35_manifest.csv](skill_frozen_v35_manifest.csv)
- **주요 파일 SHA-256:**
  - `skill/synthesis-report/SKILL.md` (9,967 B): `fe18c2c792ac1e641f6e63fd1f91c60c2039d65b7366a61269e3c4bc189a219e`
  - `skill/synthesis-report/scripts/report_tables.py` (17,013 B): `496a00189d19b66fdda11b3c57b0e58f89f4fef494dd56e959d9fa62c30e0c7c`
  - `skill/synthesis-report/scripts/check_numbers.py` (9,374 B): `f02d833335e6c9dbffcc0a611c7313f678ee60b62a2307ff8306b4a5ea4658a7`
  - `skill/synthesis-report/scripts/check_all_errors.py` (70,466 B): `f6c5e2151206b8031326c4ec9e580245ae753e009ca6181fd06600e152df9c17`
  - `skill/synthesis-report/scripts/resolve_fact_keys.py` (26,521 B): `451e91db730d0a632d136c090aa87c9c895604755b667b131036e110eb201da4`
  - `skill/synthesis-report/scripts/md_to_docx.py` (34,701 B): `6a0f07a964714b0ea31abb886258dbc7922f444613abdc158b1ea0b37f5e2542`
  - `skill/synthesis-report/scripts/build_report_context.py` (22,832 B): `2ab41faff59524070341b67ef61decd0b9e335348e7ebc5d88c53ff48c1ea970`

## 2. 검증 실행 환경 (로컬 경로 비식별화)

- **OS:** Windows 11
- **Python (오프라인 검증):** Python `3.12.10` (`-B -X utf8 -S`)
- **Python (문서 변환·PDF 검사):** Python `3.14` (Anaconda, `python-docx`, `PyMuPDF`, `Pillow`, `pywin32`)
- **PDF 변환 엔진:** Windows Microsoft Word COM (`win32com.client`; 비-Windows 환경에서는 LibreOffice `soffice` 대체 지원)

## 3. 고정 시점 회귀 시험 결과

- `build_report_context.py --next-run`: **PASS** (`31 manifest rows / 84 files, 26 mapped copies`, `9 tools / 74 core / 424 keys; 60061 bytes`)
- `test_context_workflow.py`: **34/34 OK** (TAB-8 자동 캡션·중복 방지·수치 키 치환 및 변조 차단·S1 공통 용매/`pm.conformers` 오탐 교정·참고문헌 계층 구분·과학적 오류 검출·자동 실행 기록 포함)
- `test_report_tools.py --word`: **9/9 OK** (정상 모드·치환 원고+근거본 모드·23쪽 상한/24쪽 거부·검토용 미캡션 표 렌더링 및 경고 배너·바닥글 유지 포함)

## 4. 13차 독립 재현 최종 제출본(`report/solar-12/`) 무결성 검증

- **Skill 버전 대조:** 실행 후 활성 `skill/synthesis-report/` 전체 **58/58개 파일** 및 `report-context/` 포함 번들 **62/62개 파일**이 `skill-frozen-v35` SHA-256 manifest와 **100% 일치**한다.
- **공식 자동 검증:**
  - `check_numbers.py report/solar-12/report.md`: **PASS** (`201 distinct marked facts, 13 assets`)
  - `check_all_errors.py --keys report/solar-12/sections`: **PASS** (`0 diagnostics`)
  - `report/solar-12/report.md` 미해결 `{{...}}` 표식: **0건**
- **실제 문서 구조 실측 (`report.docx` / `report.pdf`):**
  - PDF 총 페이지 수: **19쪽** (상한 23쪽 이내, 검토용 경고 배너 없음)
  - 그림 수: **7개** (`FIG-1`, `FIG-2`, `FIG-3`, `FIG-6`, `FIG-7`, `FIG-8`, `FIG-9`)
  - 표 수: **6개** (표 1 `TAB-8`, 표 2 `TAB-3`, 표 3 `TAB-4`, 표 4 `TAB-5`, 표 5 `TAB-6`, 표 6 `TAB-1`)
  - 장 구조(`Heading 1`): **10개 장** (`1. 연구 배경과 선정 이유` ~ `10. 참고문헌`)
  - 글꼴 크기 실측: 본문(`Normal`) **10.0 pt** (`md_to_docx.py` 기본 `run(..., size=10)` 적용), 목차 및 소제목(`Heading 2`) **11.0 pt**, 장 제목(`Heading 1`) **13.0 pt**, 표·캡션 **9.0 pt**, 문서 제목 **19.0 pt** (참고: `SKILL.md`에 기재된 "본문 11pt 서식 유지" 안내와 실제 변환기 기본값 10pt 간 차이가 존재하나, 무수정 제출 원칙에 따라 변환기 및 산출물을 변경하지 않고 실측값 그대로 기록한다.)
- **자체 수정 횟수 기록:** `report/solar-12/progress.md` 및 `.run_state.json`에 `실제 자체 수정 횟수: 4회` (`validation_runs: 5`)가 자동 기록되어 있다. 이는 Skill의 2회 자체 수정 중단 지침을 초과한 횟수이며, 사용자 개입 부재 여부는 OpenCode 세션 원시 API·도구 호출 로그가 저장소에 부재하여 저장소 파일만으로 독립 증명할 수 없다(확인 불가).

## 5. 최종 제출 보고서(`report/solar-12/`) 파일별 SHA-256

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
