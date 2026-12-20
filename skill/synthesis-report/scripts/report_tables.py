"""Deterministic Markdown table assembly from verified saved data. No new science or edits."""
import argparse
import re
from pathlib import Path

import condition_evidence as ce
import epi_evidence as epi
import mopac_evidence as pm
import yield_evidence as ye
from report_facts import PROJECT, VALIDATION, rows

TABLE_MARKER = re.compile(r'^\{\{TABLE:([A-Za-z0-9_-]+)\}\}$')
ANY_TABLE_MARKER = re.compile(r'\{\{TABLE:([^}\n]*)\}\}')
TABLE_CAPTION_RE = re.compile(r'^\[(TAB-\d+) ([^\]\n]+)\]\(([^()\n]+)\)$')

# Canonical table order, numbers, and registered Markdown titles shared across scripts.
TAB8_TITLE = 'AI 모델 및 추가 분석 도구의 주요 결과와 한계'
TOOL_NAME_HINTS = (
    'AiZynthFinder', 'SynthEx', 'ASKCOS', 'Parrot',
    'Yield-BERT', 'DRFP', 'MOPAC', 'Discovery Studio', 'EPI Suite',
)

# Verified plain-text short labels for TAB-3 (derived solely from conditions_top3_comparison.csv).
CONDITION_LABELS = {
    'DMF (N,N-디메틸포름아마이드) + 물 (H2O) + 수소화나트륨 (NaH)': 'DMF·물·NaH',
    'DMF (N,N-디메틸포름아마이드) + 수소화나트륨 (NaH)': 'DMF·NaH',
    '물 (H2O) + 수산화나트륨 (NaOH)': '물·NaOH',
    '물 (H2O)': '물',
    '아세톤': '아세톤',
    'DMF (N,N-디메틸포름아마이드)': 'DMF',
    '이소프로판올 (IPA)': 'IPA',
    '메탄올 (MeOH)': 'MeOH',
    '에탄올 (EtOH)': 'EtOH',
    'tert-뷰탄올 (t-BuOH)': 't-BuOH',
}

# Verified 6-candidate summary rows matching skill/synthesis-report/references/candidates.md exactly.
CANDIDATE_TITLE = 'AiZynthFinder 다단계 후보 경로 비교표'
CANDIDATE_HEADER = ['후보', '주요 경로 특징', '합성 단계 수', '상태 점수', '재고 기준 충족 여부', '비교 의견']
CANDIDATE_ROWS = [
    ('후보 1', '에피클로로히드린 경유', '{{az.steps}}', '{{az.score}}', '충족·보충', '선정, 글리시딜 에터 경유'),
    ('후보 2', '디클로로프로판올', '{{cand.2.steps}}', '{{cand.2.score}}', '충족·ZINC', '클로로히드린의 아민 치환'),
    ('후보 3', '디브로모프로판올', '{{cand.3.steps}}', '{{cand.3.score}}', '충족·ZINC', '브로모히드린의 아민 치환'),
    ('후보 4', '알릴 에터 에폭시화', '{{cand.4.steps}}', '{{cand.4.score}}', '충족·ZINC', '같은 에폭사이드, 산화제 필요'),
    ('후보 5', '아민 먼저 도입', '{{cand.5.steps}}', '{{cand.5.score}}', '충족·보충', '같은 출발물질, 결합 형성 순서 반대'),
    ('후보 6', '알릴 클로라이드', '{{cand.6.steps}}', '{{cand.6.score}}', '충족·ZINC', '에피클로로히드린 형성 단계 추가'),
]

AUTO_TABLES = ('TAB-1', 'TAB-3', 'TAB-4', 'TAB-5', 'TAB-6')
TABLE_ORDER = ('TAB-8', 'TAB-3', 'TAB-4', 'TAB-5', 'TAB-6', 'TAB-1')
TABLE_NUMBERS = {tid: idx for idx, tid in enumerate(TABLE_ORDER, 1)}
TABLE_TITLES = {
    'TAB-8': TAB8_TITLE,
    'TAB-3': ce.TITLE,
    'TAB-4': ye.TITLE,
    'TAB-5': pm.TITLE,
    'TAB-6': epi.TITLE,
    'TAB-1': CANDIDATE_TITLE,
}


def _manifest_paths():
    return {r['asset_id']: r['file_path'] for r in rows('report_asset_manifest', VALIDATION)}


def registered_caption(asset_id, path=None):
    """Return canonical Markdown registered table caption shared by assembly, validation, and conversion."""
    if asset_id not in TABLE_TITLES:
        raise ValueError(f'unknown table asset: {asset_id}')
    rel = path if path is not None else _manifest_paths()[asset_id]
    return f'[{asset_id} {TABLE_TITLES[asset_id]}]({rel})'


def _is_tab8_table_block(block_lines):
    """Identify an uncaptioned author-written TAB-8 nine-tool overview Markdown table."""
    if len(block_lines) < 3:
        return False
    header_line = block_lines[0].strip()
    if not (header_line.startswith('|') and header_line.endswith('|')):
        return False
    header_cells = [c.strip() for c in header_line[1:-1].split('|')]
    if not (2 <= len(header_cells) <= 7):
        return False
    body_text = '\n'.join(block_lines[2:]).lower()
    matched_tools = sum(1 for name in TOOL_NAME_HINTS if name.lower() in body_text)
    if matched_tools >= 5:
        return True
    first_col = header_cells[0]
    header_joined = ' '.join(header_cells)
    if (
        matched_tools >= 1
        and ('분석 도구' in first_col or '도구' in first_col)
        and not any(tok in header_joined for tok in ('단계', '후보', '물질', '순위'))
    ):
        return True
    return False


def _md_row(cells):
    return '| ' + ' | '.join(cells) + ' |'


def _divider(width):
    return '| ' + ' | '.join(['---'] * width) + ' |'


def render_table(asset_id):
    """Return (markdown_lines, data_source_relpath) for a deterministic confirmed-data table."""
    if asset_id not in AUTO_TABLES:
        raise ValueError(f'unsupported auto table: {asset_id}')
    manifest = _manifest_paths()
    path = manifest[asset_id]

    if asset_id == 'TAB-1':
        source_rows = rows('aizynth_multistep_candidates')
        if len(source_rows) != 6:
            raise ValueError('TAB-1: unexpected candidate row count')
        lines = [
            registered_caption('TAB-1', path),
            _md_row(CANDIDATE_HEADER),
            _divider(len(CANDIDATE_HEADER)),
        ]
        for row in CANDIDATE_ROWS:
            lines.append(_md_row(list(row)))
        return lines, path

    if asset_id == 'TAB-3':
        source_rows = rows('conditions_top3_comparison')
        if len(source_rows) != 12:
            raise ValueError('TAB-3: unexpected condition row count')
        lines = [
            registered_caption('TAB-3', path),
            _md_row(ce.HEADER),
            _divider(len(ce.HEADER)),
        ]
        for item in source_rows:
            step = item['step_id']
            model = 'ASKCOS' if item['model'].startswith('ASKCOS') else 'Parrot'
            prefix = 'ask' if model == 'ASKCOS' else 'par'
            rank = item['rank']
            ko = item['added_components_ko']
            if ko not in CONDITION_LABELS:
                raise ValueError(f'TAB-3: unknown component label {ko}')
            short = CONDITION_LABELS[ko]
            agents = f'{{{{{prefix}.{step}.{rank}.agents}}}} ({short})'
            temp = f'{{{{{prefix}.{step}.{rank}.temp}}}}'
            score = f'{{{{{prefix}.{step}.{rank}.score}}}}'
            caution = item['chemical_caution']
            lines.append(_md_row([step, model, rank, agents, temp, score, caution]))
        return lines, path

    if asset_id == 'TAB-4':
        source_rows = rows('yield_applicability_comparison')
        if len(source_rows) != 4:
            raise ValueError('TAB-4: unexpected yield row count')
        lines = [
            registered_caption('TAB-4', path),
            _md_row(ye.HEADER),
            _divider(len(ye.HEADER)),
        ]
        for step in ('S1', 'S2'):
            lines.append(_md_row([step, 'Yield-BERT', f'{{{{yieldbert.{step}.diagnostic}}}}', '—', '—', '적용 불가']))
            lines.append(_md_row([
                step,
                'DRFP+RF',
                f'{{{{drfp.{step}.diagnostic}}}}',
                f'{{{{drfp.{step}.spread}}}}',
                f'{{{{drfp.{step}.tanimoto}}}}',
                '적용 불가',
            ]))
        return lines, path

    if asset_id == 'TAB-5':
        source_rows = rows('mopac_quantum_summary')
        if [r['mol_id'] for r in source_rows] != list(pm.NAMES):
            raise ValueError('TAB-5: unexpected molecule order')
        lines = [
            registered_caption('TAB-5', path),
            _md_row(pm.HEADER),
            _divider(len(pm.HEADER)),
        ]
        for mid, name in pm.NAMES.items():
            cells = [name] + [f'{{{{pm.{mid}.{field}}}}}' for field in pm.FIELDS]
            lines.append(_md_row(cells))
        return lines, path

    if asset_id == 'TAB-6':
        source_rows = rows('episuite_property_comparison')
        if len(source_rows) != 5:
            raise ValueError('TAB-6: unexpected EPI molecule count')
        lines = [
            registered_caption('TAB-6', path),
            _md_row(epi.HEADER),
            _divider(len(epi.HEADER)),
        ]
        for item in source_rows:
            mid = item['mol_id']
            cells = [item['name_ko']] + [f'{{{{epi.{mid}.{slot}}}}}' for slot in epi.SLOTS]
            lines.append(_md_row(cells))
        return lines, path

    raise ValueError(f'unhandled table: {asset_id}')


def _collect_pipe_block(raw_lines, start_idx):
    block = []
    pos = start_idx
    while pos < len(raw_lines) and raw_lines[pos].strip().startswith('|'):
        block.append(raw_lines[pos])
        pos += 1
    return block


def expand_table_markers(raw_lines, raw_origins):
    """Expand {{TABLE:TAB-N}} lines and attach registered TAB-8 caption to author-written TAB-8 table."""
    assembled_lines = []
    origins = {}
    marker_issues = []
    seen_markers = {}
    manifest = _manifest_paths()
    rules = 'skill/synthesis-report/SKILL.md §4'
    seen_tab8_caption = False
    last_nonempty_is_caption = False
    in_pipe_block = False

    for idx, (raw_line, origin) in enumerate(zip(raw_lines, raw_origins, strict=True)):
        stripped = raw_line.strip()
        full_match = TABLE_MARKER.fullmatch(stripped)
        if full_match:
            asset_id = full_match.group(1)
            if asset_id == 'TAB-8' and not seen_tab8_caption:
                look = idx + 1
                while look < len(raw_lines) and not raw_lines[look].strip():
                    look += 1
                if look < len(raw_lines) and raw_lines[look].strip().startswith('|'):
                    next_block = _collect_pipe_block(raw_lines, look)
                    if _is_tab8_table_block(next_block):
                        cap_line = registered_caption('TAB-8', manifest['TAB-8'])
                        merged_no = len(assembled_lines) + 1
                        assembled_lines.append(cap_line)
                        origins[merged_no] = dict(
                            origin,
                            merged_line=merged_no,
                            auto_table=None,
                            auto_caption='TAB-8',
                            data_source=manifest['TAB-8'],
                            expanded_text=cap_line,
                        )
                        seen_tab8_caption = True
                        last_nonempty_is_caption = True
                        in_pipe_block = False
                        continue
            if asset_id not in AUTO_TABLES:
                merged_no = len(assembled_lines) + 1
                assembled_lines.append(raw_line)
                origins[merged_no] = dict(origin, merged_line=merged_no, auto_table=None, data_source=None)
                extra_hint = ' (TAB-8 요약표는 Solar Pro 4가 직접 작성)' if asset_id == 'TAB-8' else ''
                marker_issues.append(dict(
                    line=merged_no,
                    type='table-marker',
                    actual=stripped,
                    expected=', '.join(f'{{{{TABLE:{t}}}}}' for t in AUTO_TABLES),
                    source=rules,
                    action='지원되는 확정 데이터 표 표식만 사용' + extra_hint,
                    reason=f'자동 생성 대상이 아닌 표 표식({asset_id}){extra_hint}',
                    example='예시: {{TABLE:TAB-3}}, {{TABLE:TAB-4}}, {{TABLE:TAB-5}}, {{TABLE:TAB-6}}, {{TABLE:TAB-1}}',
                ))
                last_nonempty_is_caption = False
                in_pipe_block = False
                continue
            if asset_id in seen_markers:
                merged_no = len(assembled_lines) + 1
                assembled_lines.append(raw_line)
                origins[merged_no] = dict(origin, merged_line=merged_no, auto_table=None, data_source=None)
                first_loc = seen_markers[asset_id]
                marker_issues.append(dict(
                    line=merged_no,
                    type='table-marker',
                    actual=stripped,
                    expected=f'{asset_id} 표식 한 번만 사용 (최초 위치: {first_loc})',
                    source=rules,
                    action='중복된 표 삽입 표식 제거',
                    reason=f'동일한 표 표식 {asset_id}가 중복됨 (최초: {first_loc})',
                    example=f'{first_loc} 한 곳에만 {{{{TABLE:{asset_id}}}}} 유지',
                ))
                last_nonempty_is_caption = False
                in_pipe_block = False
                continue
            loc_str = f"{origin['source_file']}:{origin['source_line']}" if origin['source_line'] else origin['source_file']
            seen_markers[asset_id] = loc_str
            table_lines, data_source = render_table(asset_id)
            for tidx, tline in enumerate(table_lines):
                merged_no = len(assembled_lines) + 1
                assembled_lines.append(tline)
                kind = 'caption' if tidx == 0 else 'header' if tidx == 1 else 'divider' if tidx == 2 else f'row {tidx - 2}'
                origins[merged_no] = dict(
                    origin,
                    merged_line=merged_no,
                    auto_table=asset_id,
                    data_source=data_source,
                    table_part=kind,
                    expanded_text=tline,
                )
            last_nonempty_is_caption = False
            in_pipe_block = False
            continue

        if ANY_TABLE_MARKER.search(raw_line):
            merged_no = len(assembled_lines) + 1
            assembled_lines.append(raw_line)
            origins[merged_no] = dict(origin, merged_line=merged_no, auto_table=None, data_source=None)
            marker_issues.append(dict(
                line=merged_no,
                type='table-marker',
                actual=stripped[:80],
                expected='독립 행에 {{TABLE:TAB-N}}만 작성',
                source=rules,
                action='표 삽입 표식을 앞뒤 문장 없이 단독 행으로 분리',
                reason='표 삽입 표식이 일반 문장과 같은 행에 섞여 있거나 형식이 잘못됨',
                example='예시: 빈 줄 사이 독립 행에 {{TABLE:TAB-3}}만 기재',
            ))
            last_nonempty_is_caption = False
            in_pipe_block = False
            continue

        cap_match = TABLE_CAPTION_RE.fullmatch(stripped)
        if cap_match:
            if cap_match.group(1) == 'TAB-8':
                seen_tab8_caption = True
            last_nonempty_is_caption = True
            in_pipe_block = False
            merged_no = len(assembled_lines) + 1
            assembled_lines.append(raw_line)
            origins[merged_no] = dict(origin, merged_line=merged_no, auto_table=None, data_source=None)
            continue

        if stripped.startswith('|'):
            if not in_pipe_block:
                if not last_nonempty_is_caption and not seen_tab8_caption:
                    block_lines = _collect_pipe_block(raw_lines, idx)
                    if _is_tab8_table_block(block_lines):
                        cap_line = registered_caption('TAB-8', manifest['TAB-8'])
                        merged_no = len(assembled_lines) + 1
                        assembled_lines.append(cap_line)
                        origins[merged_no] = dict(
                            origin,
                            merged_line=merged_no,
                            auto_table=None,
                            auto_caption='TAB-8',
                            data_source=manifest['TAB-8'],
                            expanded_text=cap_line,
                        )
                        seen_tab8_caption = True
                in_pipe_block = True
                last_nonempty_is_caption = False
            merged_no = len(assembled_lines) + 1
            assembled_lines.append(raw_line)
            origins[merged_no] = dict(origin, merged_line=merged_no, auto_table=None, data_source=None)
            continue

        in_pipe_block = False
        if stripped:
            last_nonempty_is_caption = False
        merged_no = len(assembled_lines) + 1
        assembled_lines.append(raw_line)
        origins[merged_no] = dict(origin, merged_line=merged_no, auto_table=None, data_source=None)

    return assembled_lines, origins, marker_issues


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--list', action='store_true', help='list supported auto tables')
    parser.add_argument('--preview', choices=AUTO_TABLES, help='print Markdown for one table')
    args = parser.parse_args()
    if args.list:
        for tid in AUTO_TABLES:
            lines, src = render_table(tid)
            print(f'{tid} | rows={len(lines) - 3} | source={src} | caption={lines[0]}')
    elif args.preview:
        lines, _ = render_table(args.preview)
        print('\n'.join(lines))
    else:
        parser.print_help()


if __name__ == '__main__':
    main()
