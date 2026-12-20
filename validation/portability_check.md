# 이식성 정비 · 2026-12-18

## 구조 및 변경 이력

- 기존 경로 의존 스크립트 18개(A 11개, B 7개)를 정비했다. [변경표](script_path_changes.csv)에 파일별 사유·행 수·변경 전후 SHA-256·문법 결과를 기록한다. 이전 버전은 로컬 `.local-history/before-portability/`에 보존했다.
- `project_paths.py`가 자신의 상위 폴더에서 스킬과 `results/propranolol/input.json`이 함께 있는 위치를 찾는다. 상위 외부 작업 공간과 프로젝트 루트를 구별한다. 기존 복합 그림 생성기는 이미 위치 기반으로 동작해 미수정이다. 사본이 필요한 입력은 로컬 raw 우선, 없으면 `evidence/raw/`의 동일 하위 경로를 읽는다.
- 교수 예시가 없으면 AiZynthFinder·조건·수율 스크립트는 교수 대조 부분만 생략한다. 기존 수업 경로가 없어도 AiZynthFinder의 본인 결과를 읽는다. 한글 폰트는 기기별 후보를 찾고 없으면 설정 방법을 표시한다. 원래 계산식, 모델 인자 및 표 열은 유지한다.
- `validate_project.py`는 과거 비교 전용이다. 출력은 `validation/legacy-output/`에 격리하고 최신 자산·체크리스트를 읽어 복사한다. C04는 기존 구조 5건과 R형 3개 번호를 매핑한다. 과거 실행 문구는 당시 환경 기준이다. 현행 자료 검사는 [읽기 전용 검사기](../skill/synthesis-report/scripts/check_report_inputs.py)를 쓴다.
- 수정 전 검증 문서의 로컬 링크는 현행 문서로 교체했다. 기존 결과 메모의 41개 로컬 링크는 원본을 보존하면서 공개용 사본에서 대상 파일 기준 상대경로로 변경했다. 비공개 경로 자체를 입력으로 쓰지 않는다.

## 외부 모델 전용 설정 (보고서에는 불필요)

루트의 비공개 `.local-paths.json`은 UTF-8 JSON 객체다. 상대값은 항상 프로젝트 루트 기준이며 `workspace` 기본값은 프로젝트의 상위 폴더다. 예: `{"workspace":"../external","parrot_dir":"../external/Parrot"}`. 키나 인증값은 넣지 않는다. 가상환경은 해당 Python 실행 파일을 명령행에서 선택한다. CLI에 직접 넘긴 경로는 일반 명령행 규칙에 따라 해석한다. 원본 보존 폴더에서 모델·분석 스크립트를 실행하지 않는다.

| 대상 | 지정 방법 |
|---|---|
| AiZynthFinder | `aizynth_config` 또는 `--config`, `--input`, `--outdir`. YAML 안의 가중치·재고 경로는 외부 준비 필요 |
| SynthEx | `synthex_repo`, `aizynth_config`, `asset_manifest` 및 기존 backend 옵션. 저장소 src와 자산 별도 |
| ASKCOS | `docker` 실행 파일 또는 PATH, `--base-url`, `--container-name` |
| Parrot | `parrot_dir` 또는 `--parrot-dir`, `parrot_python`, `--config-rel`의 YAML에서 checkpoint 지정 |
| Yield-BERT | `rxn_yields_repo`, `yieldbert_checkpoint`, `yieldbert_class_results`, `bh_xlsx` |
| DRFP+RF | `drfp_repo`, `drfp_checkpoint`, `drfp_class_results`, `az_dir` |
| MOPAC | `mopac` 실행 파일 또는 PATH |
| 분석용 글꼴 | `font_regular`, `font_bold` (기존 Malgun Gothic 또는 설치된 한글 지원 글꼴) |

## 검사 범위

- Python 22개 소스를 메모리에서 compile하여 문법 확인. 원래 18개에 고정 드라이브 경로가 남아 있는지도 검사했다. 모델 실행이나 렌더링 성공을 뜻하지 않는다.
- 공개 후보만 복사한 임시 경로(공백·변경된 루트명·다른 실행 위치)에서 표준 라이브러리 점검을 수행했다. 기존 `synth_env`로 임시 복사본에서만 `analyze_conditions.py`, `analyze_yields.py`, `verify_route_steps.py`를 실행했다. 세 명령 종료 0. 조건 Top-3, 수율 적용표, 수율 대조군 CSV는 줄바꿈을 정규화하여 기존 내용과 일치했다.
- 나머지 분석·렌더링·GUI, 예시가 있을 때의 비교 분기, 실제 모델·Docker·별도 운영체제·외부 체크포인트는 실행 미검증. EPI 원본 검증기는 별도 로컬 CSV/DOCX가 필요하다. [보고서용 검사](report_reproduction_precheck.md)는 이 검증기를 실행하지 않는다.
