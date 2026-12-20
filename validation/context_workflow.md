# 보고서 근거 패키지와 오프라인 시험

이 문서는 유지관리용이다. 집필 진입점은 루트 README → `skill/synthesis-report/SKILL.md`. 이전 검증 문서는 각 작성 시점의 시험 기록이다. 공개할 때 `project_inventory.csv`의 상대경로와 목록 자체만 사용한다. `report/`, `review-local/`, `.local-history/`, 루트 임시 검사 파일·인증 설정은 제외한다. Git의 기존 추적 파일은 ignore만으로 제외되지 않으므로 공개 목록도 확인한다.

## 저장 자료와 결정론적 처리

- `build_report_context.py` 기본 모드는 쓰기 없이 `check_report_inputs.py`와 `report_facts.build_facts()`를 호출하고 네 파일을 메모리에서 재생성하여 바이트까지 비교한다. 불일치 시 중단한다. 원자료 변경 승인을 별도로 받은 관리자가 변경 원인을 검토한 경우에만 `--write`로 파생 파일을 갱신하고 인벤토리도 다시 산출한다. 인증·화학 모델·원고·네트워크 입력 없음.
- `evidence_brief.md`는 검증 요약 CSV의 원래 14개 열 전부와 9개 레코드, 교차 검사 이력, 선택한 원자료 필드이다. 값의 의미가 충돌하면 원본 필드를 우선 확인한다. 예를 들어 선정 경로의 S2 원본 분류와 과거 요약 라벨을 구분한다. 미등록 측정치는 보충자료로 연결한다.
- `required_facts.json`에서 `facts[key]`는 `[표시값, 출처, core 여부]`. `sources`에서 별칭을 상대경로로 변환한다. CSV `별칭:레코드:열`은 헤더 제외 1부터(`count`는 행 수), JSON `별칭:경로`는 점으로 구분하고 배열은 0부터. 정밀도·단위·부호·DS Å·평점 /10·HTTP 추출은 `report_facts.py` 기준이다. `asset_index.csv`는 원본 목록의 동일 ID/열, 세미콜론은 보충자료 경로 구분자. `coverage.json`은 필수 74개와 학술 요건에서 추가로 사용하는 기존 키 9개, 필수 자산 및 파일 해시를 기록한다. 343개 카탈로그 자체를 바꾸지 않는다.
- `check_all_errors.py <파일 또는 4단위 폴더> [--keys] [--json]` 읽기 전용. `--keys`는 메모리상 단축 키 확장. JSON의 `line`은 병합 행, `location`은 원래 파일:행, `0`은 문서 수준. `official`은 원래 검증기에서 받은 첫 실패(상세 진단과 중복 가능). `manual_review`는 표식 밖 숫자가 있는 병합 행 번호다. 누락·격리된 진단과 독립된 공식 판정 중 어느 쪽이든 오류가 있으면 종료값은 0이 아니다. 입력 자체가 손상되면 원고 판정 전에 중단한다.
- `resolve_fact_keys.py <파일 또는 4단위 폴더> --out <새 .md>`는 완전 표식을 보존하고 `{{key}}`만 확장한다. 4단위 폴더에서는 01~04를 순서대로 빈 줄로 연결한다. 오류 시 출력 없음, 성공도 덮어쓰기 금지. 공식 `check_numbers.py` 및 `md_to_docx.py`는 독립적으로 원자료를 다시 검사한다. 단계·물질·모델·단위·특정 모순 검사는 규칙 기반이므로 자유 서술의 모든 문맥·서지·제한 사항을 보증하지 않는다. 키의 의미 검토와 모든 쪽의 인쇄/화면 확인은 별도다. 수정 2회 한도와 중단 복구는 스킬 및 `progress.md`에서 관리한다. 공급자의 재시도 정책을 바꾸지 않는다.

## 시험 명령 (루트 기준)

```text
python -B -X utf8 -S skill/synthesis-report/scripts/build_report_context.py
python -B -X utf8 -S skill/synthesis-report/scripts/test_context_workflow.py
python -B -X utf8 skill/synthesis-report/scripts/test_report_tools.py --word
```

세 번째는 Windows Word와 기존 문서 의존성이 있을 때만 임시 시험용 자료로 실행한다. `-S`를 빼야 외부 문서 모듈이 로드된다. Word가 없으면 `-S`를 쓰고 `--word`를 빼서 비변환 시험만 수행하고 변환 미시험을 표시한다. 시험용 문서는 실제 보고서가 아니다.

이식성 시험은 인벤토리 SHA-256 일치를 확인한 파일과 인벤토리 자체를 비어 있는 한글·공백 경로로 복사한 뒤 `report/`가 없는 상태에서 루트 밖을 작업 디렉터리로 하여 위 스크립트의 절대경로로 실행한다. 원본에서 음성 시험을 위해 파일을 이동하지 않는다. 독립 재생성 평가는 별도 Solar Pro 4 세션에서 공개 리비전 링크와 ‘이 스킬 참고해서 보고서 작성해줘’만으로 진행한다. 문구·페이지의 바이트 일치가 아니라 저장 근거, 수치, 포함 범위, 검증 및 20쪽 상한을 비교한다.
