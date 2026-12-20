# 문서 변환 시험 · 2026-12-18

## 환경 및 절차

교수 예시의 변환기는 `python-docx` 기반 서식·표·그림 처리 방식이었다. 예시 코드를 로드하거나 복사하지 않고 [전용 변환기](../skill/synthesis-report/scripts/md_to_docx.py)를 작성했다. 예시 스킬에 20쪽 이하 조건이 있고, 확인한 유기합성 강의자료에서 별도 제외 규칙은 찾지 못했다. 표지 겸 목차와 참고문헌을 포함한 실제 PDF 전체를 센다.

현재 Windows에서 Python 3.14.6, python-docx 1.2.0, Pillow 12.3.0, pywin32 312, PyMuPDF 2.1과 Word 데스크톱을 확인했다. Pandoc도 존재하나 이 변환기는 사용하지 않는다. 외부 설치나 온라인 변환은 없다. 다른 PC의 Word·글꼴·Python 환경은 별도 확인해야 한다.

1. `python -B -X utf8 skill/synthesis-report/scripts/test_report_tools.py --word`로 예시 없는 임시 위치에서 단독 시험한다.
2. 실제 작성 이후에만 `python -B -X utf8 skill/synthesis-report/scripts/md_to_docx.py report/report.md --out report`를 실행한다. 숫자·자료 검사를 내부에서 다시 수행한다. 기존 DOCX/PDF를 덮어쓰지 않는다. 수정본은 빈 별도 출력 폴더를 지정한다.
3. Windows 외에는 `--engine libreoffice` 경로가 있다. 기존 `soffice`와 한글 글꼴이 있어야 하며 이번 PC에서 해당 엔진은 미검증이다. 없으면 설치를 진행하지 말고 필요한 프로그램을 알린다.

## 시험 결과

| 항목 | 결과 |
|---|---|
| 짧은 변환 시험용 원고 → DOCX → Word PDF | 통과, 총 2쪽. 시험 파일은 임시 디렉터리에만 생성 후 정리 |
| 구성 | A4 여백 2 cm, 본문 10 pt·줄간격 1.25, 표지와 절 제목 목록형 목차, 본문·참고문헌, PAGE 필드 |
| 한글과 영문 | PDF에서 혼합 텍스트, 음수 eV·°C 및 참고문헌 제목 추출 확인 |
| 표와 그림 | 표 1개·기존 PNG 1개. Pillow 검증과 디코딩, DOCX ZIP·객체 수, PDF 이미지 및 순번 캡션·각 쪽 번호 확인 |
| 누락·상한 | 경로 불일치 시 중단. 21쪽 빈 시험 PDF의 상한 초과 거부 확인 |

시험용 자료는 최종 본문이 아니다. 검사기 표식 처리와 변환기를 연결하되 시험 함수만 전체 필수 표식 요구를 생략한다. 실사용 CLI는 전체 요구를 검사한다. 지원하는 Markdown 부분집합은 [스킬](../skill/synthesis-report/SKILL.md)에 명시했다. 목차는 자동 페이지 링크가 없는 제목 목록이다. PDF 이미지 개수와 한글 텍스트 추출은 화면의 모든 픽셀·수식·잘림을 보증하지 않는다. 실제 원고에서 쪽 나눔, 캡션의 그림 대응, 표 열 폭, 한글 글꼴 대체, 가독성, DOCX 인쇄 쪽수는 최종 수동 검토 대상이다.
