---
name: synthesis-report
description: 저장된 프로프라놀롤 자유염기 합성 분석을 바탕으로 Solar Pro 4가 한국어 학술 보고서를 집필하고 검증한 뒤 Markdown·DOCX·PDF를 생성한다.
---

# 프로프라놀롤 합성 분석 | v35

## 1. 실행 범위와 안전한 Windows 실행

- 시작·재개 시 실제 모델 `solar-pro4` 확인. 다른 모델이거나 확인 불가 시 자료 점검까지만 하고 전환 요청. Solar Pro 4가 본문·해석·표 1 내용·캡션·결론·참고문헌과 모든 수정을 직접 집필한다.
- 프로젝트 루트(`skill/synthesis-report/SKILL.md`와 `results/propranolol/input.json`이 있는 작업 디렉터리)에서 저장 자료만 사용한다. 기존 보고서(`report/solar-01/`~`report/solar-11/`, `report/final-*`)와 로컬 이력은 열람·복사·재사용 대상에서 제외한다. 코드·설정·입력 변경, 검증기 `.py` 내부 열람, 화학 모델 실행, 패키지 설치, 외부 드라이브 접근, 추가 API 호출, 그림 재제작 금지.
- **Windows PowerShell 실행 규칙**: 현재 프로젝트 작업 디렉터리에서 `python`을 직접 한 줄씩 실행한다. CMD 전용 `cd /d`와 PowerShell 미지원 `&&` 연결을 사용하지 않는다.
- **신규 출력 경로 자동 초기화 (1회)**: 아래 명령이 입력·근거 무결성과 활성 Skill 버전·SHA-256을 확인하고 `report/solar-NN/`의 **기존 최대 번호 + 1**(최초 빈 번호로 결번을 채우지 않음; 예: `report/solar-05/`, `report/solar-07/`, `report/solar-08/`, `report/solar-11/`이 있으면 `report/solar-12/`)을 자동 생성한 뒤 `NEXT_OUT_DIR`을 출력한다.
  `python -B -X utf8 -S skill/synthesis-report/scripts/build_report_context.py --init-run`
- 출력된 `<OUT_DIR>` 한 곳에만 `sections/01.md`~`04.md`, `progress.md`, `report.md`, `report.docx`, `report.pdf`를 저장한다. 기존 `solar-NN` 폴더는 재사용·덮어쓰기 차단 대상이다. 명시적 재개 시에만 기존 `progress.md`의 `<OUT_DIR>`과 누적 수정 횟수를 이어 쓴다. 한도 임박·Rate Limit 시 `progress.md` 저장 후 중단한다.

## 2. 집필 원칙과 분량 관리 (약 20~22쪽 목표, 상한 23쪽)

대학 유기합성학 독자를 위해 자연스러운 한국어 학술 문체(‘~다’체)로 집필한다. 각 분석 절은 **관찰 결과 → 관련 화학적·계산과학적 원리 → 과학적 해석 → 전체 합성 분석에서의 의미**가 자연스럽게 이어지도록 전개한다.

- **표·본문 역할 분리(중복 제거)**: 자동 생성 표 5개(`TAB-3`~`TAB-6`, `TAB-1`)에 상세 수치·순위·온도·물성 일람을 맡기고, 본문은 핵심 경향과 화학적 의미에 집중한다. 표 1(`TAB-8`)은 아홉 도구의 학술적 비교 내용만 Markdown 표로 작성하면 조립 스크립트가 등록 캡션과 표 번호(표 1)를 자동 부여한다. 표 2의 상세 순위·온도나 표 4·5의 전체 값을 본문에서 다시 나열하지 않으며, 통합 분석에서도 앞선 결과를 되풀이하지 않고 결과 간 관계와 연구 의의를 설명한다.
- **정확한 자산 구성(필수 그림 7개 + 표 6개)**: 필수 그림 7개(`FIG-1`, `FIG-2`, `FIG-3`, `FIG-6`, `FIG-7`, `FIG-8`, `FIG-9`)와 표 6개(표 1 `TAB-8` + 자동 표 5개)만 정해진 절에 한 번씩 배치한다. 선택 그림(`FIG-4`, `FIG-5`, `FIG-10`)은 삽입하지 않으며 `TAB-1`을 수동 재작성하지 않는다.
- **학술 문체와 균형 잡힌 한계 서술**: 확인된 사실과 합리적 해석은 명확히 밝히되 정책 확률·정성 관찰·계산 결과를 문헌 전례 확보나 실험 성공·입증으로 과장하지 않는다. 도구 전반의 공통 한계(습식 실험 미수행, 기상 단일 배좌 제약, 약효·독성·안전성 미입증 등)는 문단 끝마다 반복하지 않고 `## 적용 한계 및 불확실성`에서 종합한다. 작성자 대상 지침 문구(“각 행을 나열하지 않고”, “수치들을 다시 길게 나열하지 않고”, “혼동하지 않아야 한다”, “반복하여 명시한다”), 자동 조립·키 설명, CSV 필드명(`applicable_as_yield` 등)은 본문에 쓰지 않는다.
- **근거 열람 순서**: 먼저 [조립 색인](references/key-guide.md)에서 형식·필수 키를 확인한 뒤, 해당 [학술 자료]와 `report-context/evidence_brief.md`의 관련 항목을 읽고 독자적인 산문으로 작성한다. 충돌 시 원출력·비식별 사본 > 정제표 > 메모 순이다.

## 3. 학술 구성 (네 파일 분할 집필)

- `01.md` (약 6쪽): `# 제목` 다음 독립 장 `## 연구 배경과 선정 이유`([대상 선정·자유염기 구조·입체중심](references/background.md), 그림 1) → `## 연구 방법`([분석 설계](references/methods.md)·[도구 요약](references/tool-summary.md), 표 1: 작동 원리·목적·핵심 결과·한계 요약) → `## 역합성 경로 탐색 및 선정`([AiZynthFinder 탐색·점수·정책](references/aizynth-search.md), [정방향 화학·원자 경제성](references/route-chemistry.md), 그림 2, [SynthEx 실행·평가 구분](references/synthex.md), [두 전략 결합 순서·경쟁 반응](references/synthex-chemistry.md), 그림 3).
- `02.md` (약 4쪽): `## 반응 조건 및 수율 예측`에서 [ASKCOS·Parrot 화학적 해석과 안전성](references/conditions.md)과 표 2(`{{TABLE:TAB-3}}`) → `### 수율 예측 결과 및 모델 적용 한계`에서 [학습 반응군·기전 차이·진단 의미·개선 방향](references/yields.md)과 표 3(`{{TABLE:TAB-4}}`).
- `03.md` (약 6쪽): `## 계산화학과 물성 분석`에서 [MOPAC PM7 전자 특성·기하 수렴·반응 전후 변화](references/mopac.md)와 표 4(`{{TABLE:TAB-5}}`) → `## Discovery Studio 구조 및 입체 접근성 검토`([공간 노출·가림과 PM7 연계](references/discovery-studio.md), 그림 4~5) → `## EPI Suite 물성 조회 및 조건 대조`([물성·이온화·온도 대조·환경거동](references/episuite.md), 표 5 `{{TABLE:TAB-6}}`, 그림 6~7).
- `04.md` (약 4~5쪽): 다섯 독립 장(`## ` 계층 유지) — `## 통합 분석`에서 표 6(`{{TABLE:TAB-1}}`, [후보 6종 비교](references/candidates.md))과 [아홉 도구 연결·의의](references/integrated-conclusion.md) → `## 적용 한계 및 불확실성` → `## 결론` → `## 재현 범위와 AI 기여`(수행한 연구·집필 범위만 서술; 실행 성공·검증 통과·DOCX/PDF 변환 완료를 사전에 확정 서술하지 않음) → `## 참고문헌`(본문 인용과 일대일 대조, 반드시 `## ` 계층).

## 4. 통독, 조립 및 제한 수정

초안 저장 후 1회 통독하며 핵심 사실 정합성을 점검한다: ① ASKCOS S1 1위 DMF·물·NaH(물–NaH 위험), 2위 DMF·NaH(물 없음, DMF–NaH 열위험), 3위 물·NaOH; S1 공통 용매는 물·DMF(아세톤은 Parrot 단독); Parrot `[EOS]`는 정상 종료 기호; ASKCOS 온도는 반응 온도(후처리 온도 아님); Parrot S1(물·아세톤·DMF) 대 S2(IPA·MeOH·tert-뷰탄올), ② 두 수율 모델은 자체 OOD 판정기가 아닌 회귀 모델이며 본 연구의 적용성 평가로 OOD(적용 불가) 판단, 원시 진단값·트리 표준편차·최대 유사도 구분 및 학습군 구분(Yield-BERT HTE 대 DRFP+RF AZ ELN), ③ AiZynthFinder 후보 1~5 동점(0.994040) 대 후보 6(0.986553), SynthEx 전략 2 Critic 검토 실패와 Analyst 평가 완료 구분, ④ MOPAC 네 분자 Eigenvector Following(EF) 대 프로프라놀롤 L-BFGS Herbert 충족과 기존 파서 플래그 구분, 단일 R형 기상 배좌 계산과 라세미 혼합물 전체 구분, ⑤ EPI Suite 표 5는 Log Kow·수용해도 표(녹는점·끓는점은 그림 6·7).

1. 조립 및 진단(문맥 일치·단일 근거 수치 자동 연결, 정상 키 실제 수치 치환, TAB-8 등록 캡션 자동 부여):
   `python -B -X utf8 -S skill/synthesis-report/scripts/resolve_fact_keys.py <OUT_DIR>/sections --out <OUT_DIR>/report.md`
2. 통독과 진단에서 확인된 수정은 합산 **최대 2회** 일괄 처리한다. 매회 원인을 확인한 뒤 해당 절만 수정하여 1을 재실행한다(스크립트가 `progress.md`에 실제 수정 횟수·검증 상태·오류 건수를 자동 기록). 같은 원인·키 재발 또는 두 번째 수정 후 잔여 오류 시 추가 수정을 즉시 중단한다.
3. 정상 조립 성공 시 수치 최종 검증 후 DOCX·PDF 변환(변환 시 `-S` 미사용):
   `python -B -X utf8 -S skill/synthesis-report/scripts/check_numbers.py <OUT_DIR>/report.md`
   `python -B -X utf8 skill/synthesis-report/scripts/md_to_docx.py <OUT_DIR>/report.md --out <OUT_DIR>`
4. 검증 실패가 남으면 검토용 출력으로 전환한다(코드 2는 FAIL 고지 원고·`validation_summary.md`·검토용 DOCX/PDF 생성 완료, 코드 1은 생성 불가):
   `python -B -X utf8 -S skill/synthesis-report/scripts/resolve_fact_keys.py <OUT_DIR>/sections --out <OUT_DIR>/report.md --review-output`
   `python -B -X utf8 skill/synthesis-report/scripts/md_to_docx.py <OUT_DIR>/report.md --out <OUT_DIR> --review-output`

## 5. 인도

DOCX 인쇄 레이아웃과 PDF 각 쪽의 표·그림 잘림, 제목·번호·목차 시작 쪽을 확인한다(본문 11pt 서식 유지, 표지·목차·참고문헌 포함 권장 약 20~22쪽, 22쪽 이내, 상한 23쪽). 활성 Skill 버전·SHA-256 검증 결과·검증 상태·잔여 오류·자체 수정 횟수·파일 생성 여부·실제 쪽수는 스크립트가 `progress.md`와 `validation_summary.md`에 자동 기록하며, 확인하지 않은 실행 성공이나 파일 무결성을 임의로 기재하지 않는다. 최종 응답에 **학술적 자동 검증 상태**(PASS/FAIL), **파일 생성 성공 여부**(MD·DOCX·PDF·진행 기록·검토 요약 경로, 실제 쪽수), 실제 수정 횟수와 잔여 문제를 각각 보고한다.
