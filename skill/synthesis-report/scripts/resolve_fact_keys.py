"""Merge four checkpoints (or read one draft), assemble auto tables, expand known keys, validate, then create a NEW file."""
import argparse
import re
from collections import Counter
from pathlib import Path

from build_report_context import build, verify
from check_all_errors import diagnose, output, prepare_source
from check_numbers import validate
from report_facts import build_facts

REVIEW_NOTICE_PREFIX = '[검토용 부분 검증·미검증 보고서]'

IMPACT_MAP = {
    # Numerical / factual fidelity
    'value': '높음 — 등록 근거 수치·단위 불일치(정량 사실 정확도에 직접 영향)',
    'unknown': '높음 — 미등록 키 사용(근거 미확인·미해결 표식 잔존)',
    'unresolved': '높음 — 미치환 단축 키 잔존(수치 누락 상태)',
    'braces': '높음 — 표식 구문 손상(수치 검증 불가)',
    'bare': '높음 — 미등록 수치·식별자 직접 기재(근거 연결 누락)',
    'unit': '높음 — 단위 중복 또는 불일치(정량 표기 오류)',
    'pm-range': '높음 — MOPAC 5종 전체 수치 범위 오류(정량 요약 왜곡)',
    'overall-yield': '높음 — 산정 불가한 전체 수율 기재(과학적 적용 한계 위반)',
    'balance': '높음 — 반응 단계 원자수지 오서술(화학양론 오류)',
    'rounding': '중간~높음 — 전하 합계 반올림 잔차 오서술',
    'atom': '높음 — 원자 번호 체계(파일 순번 vs DS 번호) 혼동',
    'official': '높음 — 공식 수치 검증기(check_numbers.py) 최종 기준 미충족',
    # Scientific interpretation & validity
    'context': '높음 — 실행·단계·물질·모델 문맥과 키 불일치(과학적 사실 왜곡)',
    'candidate': '높음 — 후보 경로 상태 점수·순위 사실 오류',
    'pm-interpretation': '높음 — 양자화학(PM7) 수렴·전하·안정성 해석 오류',
    'ds-interpretation': '높음 — Discovery Studio 구조·접근성 해석 오류',
    'ds-panel': '높음 — Discovery Studio 그림 패널·물질 대응 오류',
    'epi-interpretation': '높음 — EPI Suite 물성·물리적 상태·DB/예측 구분 해석 오류',
    'yield-interpretation': '높음 — 수율 모델 분할·OOD·신뢰구간 해석 오류',
    'conditions': '높음 — 조건 예측(ASKCOS/Parrot) 화학적 의미·위험 해석 오류',
    'safety': '높음 — 미검증 실험 조작·안전 단정',
    'interpretation': '높음 — 모델 간 척도·비교 해석 오류',
    'verification': '중간~높음 — 검증 이력·수행 범위 오서술',
    'harness': '중간 — 실행 하네스·변환 엔진 개념 혼동',
    # Missing required evidence / assets / topics
    'missing-core': '높음 — 필수 core 근거 수치 누락',
    'academic': '중간~높음 — 필수 학술 보조 근거 수치 누락',
    'prose-required': '중간~높음 — 본문 산문 내 필수 학술 근거 설명 누락',
    'prose-topic': '중간~높음 — 본문 산문 내 필수 학술 용어 설명 누락',
    'topic': '높음 — 필수 분석 도구·핵심 학술 주제 누락',
    'missing-asset': '높음 — 필수 표·그림 자산 누락',
    'missing-file': '높음 — 참조 자산 파일 누락(문서 변환 불가 가능)',
    'asset-path': '높음 — 등록 자산 경로 불일치',
    'asset-format': '중간~높음 — 자산 형식(PNG/CSV) 불일치',
    'table-marker': '높음 — 자동 표 삽입 표식 오류',
    # Table / figure structural integrity
    'conditions-row': '중간~높음 — 표 2 조건 행·키 정합성 오류',
    'conditions-header': '중간 — 표 2 열 제목 불일치',
    'conditions-caption': '중간 — 표 2 캡션·순서 불일치',
    'conditions-count': '중간~높음 — 표 2 조건 행 수 불일치',
    'yield-row': '중간~높음 — 표 3 수율 행·키 정합성 오류',
    'yield-header': '중간 — 표 3 열 제목 불일치',
    'yield-caption': '중간 — 표 3 캡션·순서 불일치',
    'yield-count': '중간~높음 — 표 3 행 수 불일치',
    'yield-section': '중간 — 수율 절 소제목 구조 불일치',
    'pm-row': '중간~높음 — 표 4 PM7 행·키 정합성 오류',
    'pm-header': '중간 — 표 4 열 제목 불일치',
    'pm-caption': '중간 — 표 4 캡션 불일치',
    'pm-count': '중간~높음 — 표 4 물질 행 수 불일치',
    'epi-row': '중간~높음 — 표 5 EPI Suite 행·키 정합성 오류',
    'epi-header': '중간 — 표 5 열 제목 불일치',
    'epi-caption': '중간 — 표 5 캡션 불일치',
    'epi-count': '중간~높음 — 표 5 물질 행 수 불일치',
    'figure-caption': '중간~높음 — 그림 캡션과 실제 이미지 구성 불일치',
    'figure-number': '중간 — 본문 그림 번호 참조 불일치',
    'table-number': '중간 — 본문 표 번호 참조 불일치',
    'table-format': '중간~높음 — Markdown 표 문법 오류(변환 실패 가능)',
    'table-rows': '중간~높음 — 표 데이터 행 누락',
    'columns': '중간 — 표 열 수 허용 범위(2~7열) 초과',
    'width': '중간~높음 — 표 행별 열 수 불일치',
    'divider': '중간~높음 — 표 구분선 문법 오류',
    # Style / formatting
    'meta-instruction': '낮음 — 내부 작성 지침·절 파일명 본문 노출(문체 한계)',
    'markdown-markup': '낮음 — 원시 Markdown 기호(`·*) 평문 노출(가독성 저하)',
    'foreign-script': '낮음 — 한국어 보고서 내 외국어 문자 혼입(문체 오류)',
    'typo': '낮음~중간 — 전문 용어·화학적 표기 오탈자',
    'dup-value': '낮음 — 표식과 동일 값 괄호 중복 표기',
    'duplicate': '낮음~중간 — 자산 ID 또는 문장 중복',
    'duplicate-heading': '낮음 — 장·소제목 중복(목차 가독성 저하)',
    'internal-id': '낮음 — 내부 자산 식별자(TAB-N/FIG-N) 본문 노출',
    'supplement': '낮음 — 보충자료 내부 ID 노출',
    'yield-internal': '낮음 — 내부 CSV 필드명 노출',
    'ds-duplicate': '낮음 — 보충 전용 중복 그림 본문 배치',
    'link': '중간 — 비지원 Markdown 링크·주석 포함',
    'syntax': '중간 — 비지원 Markdown 블록 문법 포함',
    'title': '중간 — 문서 제목(# 제목) 형식 오류',
    'references': '중간 — 참고문헌 절 위치·누락 오류',
}


def scientific_impact(issue_type):
    return IMPACT_MAP.get(issue_type, '중간 — 자동 검증 규칙 위반(세부 내용 검토 필요)')


def _format_official_error(exc, origins):
    msg = str(exc)
    match = re.match(r'line (\d+):\s*(.*)', msg)
    if match and origins:
        merged_no = int(match.group(1))
        origin = origins.get(merged_no)
        if origin and origin.get('source_line'):
            loc = f"{origin['source_file']}:{origin['source_line']} (조립행 {merged_no})"
            if origin.get('auto_table'):
                loc += f" [자동표 {origin['auto_table']}, 원본: {origin['data_source']}]"
            return f"{loc}: {match.group(2)}"
    return msg


def _insert_review_notice(text, issue_count):
    notice = (
        f"{REVIEW_NOTICE_PREFIX} 학술적 자동 검증 상태: FAIL (잔여 오류 {issue_count}건). "
        "본 문서는 최대 수정 횟수 도달 또는 동일 오류 반복으로 자체 수정을 종료한 뒤 검토용으로 조립된 "
        "미검증·부분 검증 보고서이며 최종 검증 통과본이 아니다. 미등록 수치·누락된 근거·미해결 표식은 "
        "추정하거나 보완하지 않고 원고 상태 그대로 보존했으며, 잔여 오류의 위치·유형·원인 및 과학적 영향 "
        "범위는 같은 폴더의 validation_summary.md를 확인한다."
    )
    lines = text.splitlines()
    for idx, line in enumerate(lines):
        if line.strip().startswith('# '):
            updated = lines[:idx + 1] + ['', notice] + lines[idx + 1:]
            return '\n'.join(updated) + '\n'
    return notice + '\n\n' + text


def _check_assembly_structure(text):
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if not lines:
        return '조립된 원고 내용이 비어 있음'
    if not any(line.startswith('# ') for line in lines):
        return "문서 제목('# 제목') 행이 없어 안전하게 조립·변환할 수 없음"
    if not any(line.startswith('## ') for line in lines):
        return "절 제목('## 절 제목')이 하나도 없어 보고서 구조를 조립할 수 없음"
    return None


def _write_validation_summary(
    summary_path,
    *,
    source,
    destination,
    academic_status,
    artifact_status,
    issues,
    review_lines,
    locations,
    fatal_reason=None,
):
    summary_path.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        '# 보고서 자동 검증 및 산출물 생성 요약',
        '',
        '## 1. 판정 요약 (학술적 검증 상태와 파일 생성 상태 별도 판정)',
        '',
        f'- **원본 원고 경로:** `{source}`',
        f'- **대상 보고서 경로:** `{destination}`',
        f'- **학술적 자동 검증 상태:** **{academic_status}**',
        f'- **파일 생성 상태 (Markdown 조립 단계):** **{artifact_status}**',
        f'- **잔여 오류 건수:** {len(issues)}건',
    ]
    if fatal_reason:
        lines.append(f'- **실제 생성 불가 사유:** {fatal_reason}')
    lines.extend([
        '',
        '> **고지:** 검증 실패는 절대 PASS로 처리하지 않으며, 미등록 수치·누락된 근거·미해결 표식(`{{...}}`)은 '
        '임의로 추정하거나 조작하지 않고 원고 상태 그대로 보존한다.',
        '',
    ])

    if issues:
        counts = Counter(item['type'] for item in issues)
        lines.extend([
            '## 2. 잔여 오류 유형별 요약 및 과학적 영향 범위',
            '',
            '| 오류 유형 | 건수 | 과학적 영향 범위 |',
            '| --- | ---: | --- |',
        ])
        for kind, cnt in counts.most_common():
            lines.append(f'| `{kind}` | {cnt} | {scientific_impact(kind)} |')
        lines.extend([
            '',
            '## 3. 잔여 오류 상세 목록',
            '',
        ])
        for idx, item in enumerate(issues, 1):
            if item.get('source_file') and item.get('source_line'):
                loc_str = f"{item['source_file']}:{item['source_line']}"
                if item.get('merged_line'):
                    loc_str += f" (조립행 {item['merged_line']})"
            elif item.get('merged_line'):
                loc_str = f"{locations.get(item['line'], '문서 전체')} (조립행 {item['merged_line']})"
            else:
                loc_str = locations.get(item['line'], '문서 전체')
            impact = scientific_impact(item['type'])
            lines.append(f"### [{idx}] `{item['type']}` — {loc_str}")
            lines.append(f"- **구분:** {item.get('origin', '원본 본문')}")
            if item.get('excerpt'):
                lines.append(f"- **원문 발췌:** `{item['excerpt']}`")
            lines.append(f"- **원인:** {item.get('reason', '')}")
            lines.append(f"- **과학적 영향 범위:** {impact}")
            lines.append(f"- **참조 규칙:** `{item.get('source', '')}`")
            if item.get('example'):
                lines.append(f"- **권고 조치:** {item['example']}")
            elif item.get('action'):
                lines.append(f"- **권고 조치:** {item['action']}")
            lines.append('')
    else:
        lines.extend([
            '## 2. 잔여 오류 상세',
            '',
            '- 검출된 자동 검증 오류 없음 (`0 diagnostics`, 공식 수치 검증 통과).',
            '',
        ])

    if review_lines:
        locs = [locations[n] for n in review_lines if n in locations]
        lines.extend([
            '## 4. 수동 숫자 검토 대상 행',
            '',
            f'- 총 {len(review_lines)}행: ' + (', '.join(locs[:60]) + (' ...' if len(locs) > 60 else '') if locs else '없음'),
            '',
        ])

    summary_path.write_text('\n'.join(lines), encoding='utf-8', newline='\n')


def resolve_report(source, destination, *, review_output=False, summary_path=None):
    """Run strict validation; in review_output mode, emit unverified review artifacts on FAIL.

    Returns (exit_code, info):
      0 = Academic validation PASS, verified report.md created
      2 = Academic validation FAIL, unverified review report.md + validation_summary.md created
      1 = Validation FAIL (strict mode) or fatal error / assembly impossible
    """
    if destination.suffix.lower() != '.md' or destination.exists() or destination.is_symlink():
        raise ValueError('choose a new .md path; no overwriting')

    summary = summary_path if summary_path is not None else (destination.parent / 'validation_summary.md')

    try:
        verify(build())
        facts = build_facts()
        result, locations, origins, marker_issues = prepare_source(
            source, facts, expand_keys=True, expand_tables=True
        )
    except (ValueError, OSError, KeyError) as exc:
        if review_output:
            _write_validation_summary(
                summary,
                source=source,
                destination=destination,
                academic_status='FAIL (필수 입력 누락 또는 조립 불가)',
                artifact_status='생성 불가 (report.md 미생성 — 기존 원고·실패 기록 보존)',
                issues=[],
                review_lines=[],
                locations={},
                fatal_reason=str(exc),
            )
            print(f'VALIDATION: FAIL | ARTIFACT: FAILED ({exc})')
            print('Summary:', summary)
            return 1, dict(academic_status='FAIL', artifact_status='FAILED', summary=summary, reason=str(exc))
        raise

    issues, review = diagnose(result, facts, origins=origins, marker_issues=marker_issues)
    output(issues, review, locations, origins=origins)

    if not issues:
        try:
            validate(result, facts)
        except ValueError as exc:
            formatted = _format_official_error(exc, origins)
            if not review_output:
                raise ValueError(formatted) from None
            issues.append(dict(
                line=0,
                merged_line=None,
                source_file=None,
                source_line=None,
                origin='문서 전체',
                type='official',
                actual=formatted,
                expected='PASS',
                reason=f'공식 수치 검증기(check_numbers.py) 실패: {formatted}',
                source='skill/synthesis-report/scripts/check_numbers.py',
                action='공식 검사 실패 항목 확인',
                example='',
            ))

    if not issues:
        destination.parent.mkdir(parents=True, exist_ok=True)
        with destination.open('x', encoding='utf-8', newline='\n') as stream:
            stream.write(result)
        if review_output or summary_path is not None:
            _write_validation_summary(
                summary,
                source=source,
                destination=destination,
                academic_status='PASS (0 diagnostics, 공식 수치 검증 통과)',
                artifact_status='최종 검증본 report.md 생성 완료',
                issues=[],
                review_lines=review,
                locations=locations,
            )
            print('Summary:', summary)
        print('Created:', destination)
        return 0, dict(academic_status='PASS', artifact_status='VERIFIED_CREATED', destination=destination, summary=summary, errors=0)

    if not review_output:
        return 1, dict(academic_status='FAIL', artifact_status='NOT_CREATED', errors=len(issues))

    structure_problem = _check_assembly_structure(result)
    if structure_problem:
        _write_validation_summary(
            summary,
            source=source,
            destination=destination,
            academic_status=f'FAIL (잔여 오류 {len(issues)}건, 문서 구조 조립 불가)',
            artifact_status='생성 불가 (report.md 미생성 — 기존 원고·실패 기록 보존)',
            issues=issues,
            review_lines=review,
            locations=locations,
            fatal_reason=structure_problem,
        )
        print(f'VALIDATION: FAIL (잔여 오류 {len(issues)}건) | ARTIFACT: FAILED ({structure_problem})')
        print('Summary:', summary)
        return 1, dict(academic_status='FAIL', artifact_status='FAILED', summary=summary, errors=len(issues), reason=structure_problem)

    review_text = _insert_review_notice(result, len(issues))
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open('x', encoding='utf-8', newline='\n') as stream:
        stream.write(review_text)
    _write_validation_summary(
        summary,
        source=source,
        destination=destination,
        academic_status=f'FAIL — 미검증·부분 검증 (잔여 오류 {len(issues)}건)',
        artifact_status='검토용 미검증 report.md 생성 완료 (최종 PASS 아님)',
        issues=issues,
        review_lines=review,
        locations=locations,
    )
    print(f'VALIDATION: FAIL (잔여 오류 {len(issues)}건, 미검증·부분 검증) | ARTIFACT: REVIEW_DRAFT_CREATED ({destination})')
    print('Summary:', summary)
    return 2, dict(academic_status='FAIL', artifact_status='REVIEW_DRAFT_CREATED', destination=destination, summary=summary, errors=len(issues))


def resolve(source, destination):
    code, _ = resolve_report(source, destination, review_output=False)
    return code == 0


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('--out', required=True, type=Path)
    parser.add_argument(
        '--review-output',
        action='store_true',
        help='If validation fails after self-fix stops, still generate an explicitly marked unverified review report.md and validation_summary.md (exit code 2).',
    )
    parser.add_argument('--summary', type=Path, default=None, help='Optional path for validation_summary.md (default: <out dir>/validation_summary.md)')
    args = parser.parse_args()
    try:
        code, _ = resolve_report(args.source, args.out, review_output=args.review_output, summary_path=args.summary)
        raise SystemExit(code)
    except (ValueError, OSError) as exc:
        raise SystemExit(f'FAIL: {exc}') from None
