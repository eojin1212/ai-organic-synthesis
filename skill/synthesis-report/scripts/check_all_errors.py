"""Collect actionable errors in memory. Never edit the manuscript. Official validate() is mandatory."""
import argparse
import json
import re
from collections import Counter
from decimal import Decimal, InvalidOperation
from pathlib import Path

from build_report_context import EXTRA, records, reference
from condition_evidence import HEADER as CONDITION_HEADER, TITLE as CONDITION_TITLE
import yield_evidence as ye
import mopac_evidence as pm
import ds_evidence
import epi_evidence as epi
from check_numbers import ASSET, CORE, ESSENTIAL, MARK, validate
from report_facts import PROJECT, VALIDATION, build_facts, rows
from report_tables import AUTO_TABLES, expand_table_markers

SHORT = re.compile(r'\{\{([A-Za-z0-9_.]+)\}\}')
# Multi-word topics are indivisible in the official checker.
TOPICS = ['자유염기','AiZynthFinder','SynthEx','ASKCOS','Parrot','Yield-BERT','DRFP','MOPAC',
          'Discovery Studio','EPI Suite','OOD','진단','적용 불가','단일','정성','DB','참고문헌','Solar Pro 4']
# Academic facts that must be explained in author-written prose, not satisfied solely by auto-generated tables.
PROSE_CORE = set('''target.name target.cas target.smiles target.formula target.mw target.epi_mw
az1.routes az1.solved az1.exported az1.iterations
az2.routes az2.solved az2.exported az2.iterations az2.top
az.rank az.steps az.score
sx1.status sx1.rating sx2.status sx2.http sx2.rating
ask.S2.2.temp
yieldbert.r2 yieldbert.mae yieldbert.train yieldbert.test yieldbert.controls
drfp.r2 drfp.mae drfp.train drfp.test drfp.controls
pm.1_naphthol.O1 pm.isopropylamine.N4
ds.count ds.DS02 ds.DS10
epi.isopropylamine.bp.cas epi.isopropylamine.bp.db epi.isopropylamine.bp.abs
epi.propranolol.mp.cas epi.propranolol.wskow.smiles epi.propranolol.wskow.cas'''.split())
RULES = 'skill/synthesis-report/SKILL.md'
KEY_GUIDE = 'skill/synthesis-report/references/key-guide.md'
ASSETS = 'validation/report_asset_manifest.csv#asset_id,file_path'
TABLES = 'results/propranolol/tables/'
UNITS = r'(?:°[CFK]|℃|℉|K|K|(?:k?cal|k?J|m?g)/mol|(?:m?g|mol)/L|mmHg|atm·m³/mol|L/kg 습중량|L/kg wet-wt|eV|%p?|D|e|s|Å)(?![A-Za-z])'
VERSION_EXEMPT = (
    r'https?://\S+|\b(?:FIG-|TAB-|SUP-F)\d+|'
    r'(?<![A-Za-z0-9_.])v?\d+\.\d+\.\d+(?![A-Za-z0-9_]|\.\d|\s*(?:%p?|°[CFK]|eV|mg/L|g/mol|kcal/mol|kJ/mol|/10))|'
    r'\b[A-Za-z]+\d+\b|'
    r'(?<![\w.,])(?:[1-6]\s*(?:단계|종|개|건|회|층|가지)|[1-3]\s*(?:위|순위)|전략\s*[12]|10\s*점(?=\s*(?:척도|만점|점수)))|'
    r'(?<![\w.,])(?:섭씨\s*)?25\s*°C'
)
BARE = re.compile(
    r'(?<![\w.,])\d+(?:,\d{3})*\s*(?:건|개|장|회|종|경로|위|단계|점|초|시간)|'
    r'HTTP\s*\d+|\d+-\d+-\d+|'
    r'(?<![\w.,])[−-]?\d+(?:,\d{3})*(?:\.\d+)?\s*(?:%p?|°C|eV|mg/L|g/mol|kcal/mol|kJ/mol|/10)|'
    r'(?<![\w.,])[−-]?\d+(?:,\d{3})*\.\d+'
)
OVERALL = re.compile(r'(?:전체|총|종합)\s*(?:합성\s*)?수율[^\n|%]{0,18}\d+(?:\.\d+)?\s*%')
MOL_HINTS = {
    'propranolol': ('프로프라놀롤', '목표', '자유염기'),
    '1_naphthol': ('1-나프톨', '나프톨'),
    'epichlorohydrin': ('에피클로로히드린',),
    '1_naphthyl_glycidyl_ether': ('1-나프틸 글리시딜 에터', '글리시딜 에터', '중간체'),
    'isopropylamine': ('이소프로필아민',),
}
AUTO_TOKEN = re.compile(
    r'HTTP\s*\d+|(?<![A-Za-z0-9_.-])\d+-\d+-\d+(?![A-Za-z0-9_-]|\.\d)|'
    r'(?<![A-Za-z0-9_.,])[+−-]?\d+(?:,\d{3})*(?:\.\d+)?(?:e[+-]\d+)?'
    r'(?:\s*(?:%p|%|°C|K|kcal/mol|kJ/mol|g/mol|mg/L|mmHg|atm·m³/mol|L/kg 습중량|eV|D|e|s|/10))?'
    r'(?![A-Za-z0-9_]|\.\d)'
)
PROTECTED_SPAN = re.compile(r'\{\{[^{}\n]+\}\}|https?://\S+')


def _build_auto_index(facts):
    """Map exact formatted scientific values (never bare integers) to candidate keys."""
    full_map, num_map = {}, {}
    for key, fact in facts.items():
        disp = fact.display()
        # Only bind specific measurements, decimals, ratios (/10), HTTP codes, or CAS numbers.
        is_specific = bool(
            '.' in disp or '/10' in disp or disp.startswith('HTTP ') or re.fullmatch(r'\d+-\d+-\d+', disp)
        )
        if not is_specific:
            continue
        norm_full = re.sub(r'\s+', ' ', disp.replace('−', '-')).strip()
        full_map.setdefault(norm_full, []).append(key)
        parts = norm_full.split(' ', 1)
        if len(parts) == 2:
            num_map.setdefault(parts[0], []).append((key, parts[1]))
    return full_map, num_map


def _context_allows(key, line, before, after):
    """Verify local context matches the candidate key; never guess across conflicting scopes."""
    group, *parts = key.split('.')
    local = re.split(r'[;,.!?。]|\{\{.*?\}\}', before)[-1][-55:]
    clause = re.split(r'[.!?。]', before)[-1]

    if group in ('pm', 'epi'):
        mid = parts[0]
        hints = MOL_HINTS.get(mid, ())
        if not any(h in line for h in hints):
            return False
        # Check whether the immediate preceding text explicitly names a different molecule only.
        recent_mols = [m for m, hs in MOL_HINTS.items() if any(h in local for h in hs)]
        if recent_mols and mid not in recent_mols:
            return False
        if group == 'pm' and re.fullmatch(r'[A-Z][a-z]?\d+', parts[-1]):
            atom = re.search(r'(?<![A-Za-z0-9])((?:Cl|[CNHO])\d+)\s*[:=(]?\s*$', local)
            if atom and atom[1] != parts[-1]:
                return False
        if group == 'epi' and parts[-1] in ('cas', 'db', 'smiles'):
            modes = re.findall(r'DB|SMILES|CAS|예측', local, re.I)
            if modes:
                mode = modes[-1].lower()
                if mode == '예측' and len(modes) > 1 and modes[-2].lower() in ('cas', 'smiles'):
                    mode = modes[-2].lower()
                if (mode == '예측' and parts[-1] == 'db') or (mode != '예측' and mode != parts[-1]):
                    return False
        if group == 'epi' and parts[-1] == 'abs' and re.search(r'온도.*(?:범위|하한|최소)|이상 상회', local + after[:10]):
            return False

    if group in ('ask', 'par', 'yieldbert', 'drfp', 'ae') or (group == 'az' and parts[-1:] == ['policy']):
        stage = parts[0] if parts and parts[0] in ('S1', 'S2') else None
        if stage:
            stages = set(re.findall(r'(?<![A-Za-z0-9])S[12](?!\d)', local))
            if not stages:
                stages = set(re.findall(r'(?<![A-Za-z0-9])S[12](?!\d)', clause))
            if len(stages) == 1 and stage not in stages:
                return False
        models = {'ask': 'ASKCOS', 'par': 'Parrot', 'yieldbert': 'Yield-BERT', 'drfp': 'DRFP'}
        if group in models:
            found = [k for k, v in models.items() if v.lower() in local.lower()]
            if len(found) == 1 and group not in found:
                return False

    if group in ('sx1', 'sx2'):
        strategies = set(re.findall(r'전략\s*([12])(?!\d)', local))
        if len(strategies) == 1 and group[-1] not in strategies:
            return False
        if parts[-1] in ('rating', 'feasibility', 'green'):
            hints = re.findall(r'종합|타당성|친환경성?', local)
            if len(set(hints)) == 1:
                expected = {'종합': 'rating', '타당성': 'feasibility'}.get(hints[0], 'green')
                if parts[-1] != expected:
                    return False
    return True


def _collapse_epi_mode_pairs(keys, facts, before):
    """Collapse identical epi.<mol>.<prop>.cas/.smiles pairs to one canonical key."""
    if len(keys) == 2 and all(k.startswith('epi.') for k in keys):
        k1, k2 = sorted(keys)
        if k1.endswith('.cas') and k2.endswith('.smiles') and k1[:-4] == k2[:-7]:
            if facts[k1].display() == facts[k2].display():
                local = re.split(r'[;,.!?。]|\{\{.*?\}\}', before)[-1][-35:]
                return [k2] if re.search(r'SMILES', local, re.I) else [k1]
    return keys


def auto_bind_line(line, facts, index=None):
    """Conservatively bind exact, unambiguous, context-verified values to {{key=value}}.

    Never binds ambiguous multi-key values, wrong units, bare integers, or out-of-context numbers.
    Returns (bound_line, count).
    """
    stripped = line.strip()
    if (
        not stripped
        or stripped.startswith('#')
        or ASSET.fullmatch(stripped)
        or (stripped.startswith('|') and re.fullmatch(r'\|(?:\s*:?-{3,}:?\s*\|)+', stripped))
    ):
        return line, 0
    full_map, num_map = index if index is not None else _build_auto_index(facts)
    out = []
    pos = 0
    bound_count = 0

    def bind_segment(seg, seg_offset):
        nonlocal bound_count
        pieces = []
        last = 0
        for m in AUTO_TOKEN.finditer(seg):
            raw = m.group(0)
            start = seg_offset + m.start()
            end = seg_offset + m.end()
            before = line[:start]
            after = line[end:]
            # Normalize commas, spacing, minus sign, and optional leading '+' for positive values.
            norm = re.sub(r'\s+', ' ', raw.replace('−', '-')).strip()
            norm = re.sub(r'(?<=\d),(?=\d{3}\b)', '', norm)
            if norm.startswith('+'):
                norm_unsigned = norm[1:]
            else:
                norm_unsigned = norm
            # Ensure space before unit if glued (e.g. '84.6%' -> '84.6 %', '18.13°C' -> '18.13 °C')
            norm_spaced = re.sub(
                r'([0-9])(%p|%|°C|K|kcal/mol|kJ/mol|g/mol|mg/L|mmHg|atm·m³/mol|L/kg 습중량|eV|D|e|s)$',
                r'\1 \2',
                norm_unsigned,
            )

            candidates = list(full_map.get(norm_spaced, []))
            if not candidates and ' ' not in norm_spaced and norm_spaced in num_map:
                # Only match unitless number to a unit-bearing fact if NOT followed by a conflicting unit or '초'.
                if not re.match(r'\s*(?:' + UNITS + r'|초)', after):
                    candidates = [k for k, unit in num_map[norm_spaced] if unit != 's']
            if not candidates:
                continue

            # If matched with leading '+' only allow positive facts.
            if norm.startswith('+'):
                candidates = [k for k in candidates if not facts[k].display().startswith('-')]
            # Filter by local context.
            candidates = [k for k in candidates if _context_allows(k, line, before, after)]
            candidates = _collapse_epi_mode_pairs(candidates, facts, before)
            if len(candidates) != 1:
                continue
            key = candidates[0]
            disp = facts[key].display()
            # Guard against introducing an adjacent trailing unit or duplicate parenthesized value.
            if re.match(r'\s*`?\s*\(?\s*(' + UNITS + ')', after):
                continue
            pieces.append(seg[last:m.start()])
            pieces.append('{{' + key + '=' + disp + '}}')
            last = m.end()
            bound_count += 1
        pieces.append(seg[last:])
        return ''.join(pieces)

    for prot in PROTECTED_SPAN.finditer(line):
        if prot.start() > pos:
            out.append(bind_segment(line[pos:prot.start()], pos))
        out.append(prot.group(0))
        pos = prot.end()
    if pos < len(line):
        out.append(bind_segment(line[pos:], pos))
    return ''.join(out), bound_count


def expand(text, facts):
    def resolve(match):
        key = match[1]
        if key not in facts:
            return match[0]
        return '{{' + key + '=' + facts[key].display() + '}}'
    # A full marker is never changed, even if it is wrong.
    return SHORT.sub(resolve, text)


def _display_path(file):
    try:
        return file.resolve().relative_to(PROJECT).as_posix()
    except ValueError:
        return file.name


def read_with_origins(path):
    files = [path / f'{i:02}.md' for i in range(1, 5)] if path.is_dir() else [path]
    raw_lines, raw_origins = [], []
    for file in files:
        content = file.read_text('utf-8-sig').splitlines()
        if not any(line.strip() for line in content):
            raise ValueError(f'empty checkpoint: {file.name}')
        rel = _display_path(file)
        if raw_lines:
            raw_lines.append('')
            raw_origins.append(dict(
                source_file=rel,
                short_name=file.name,
                source_line=0,
                raw_text='',
            ))
        for i, line in enumerate(content, 1):
            raw_lines.append(line)
            raw_origins.append(dict(
                source_file=rel,
                short_name=file.name,
                source_line=i,
                raw_text=line,
            ))
    return raw_lines, raw_origins


def read_source(path):
    raw_lines, raw_origins = read_with_origins(path)
    locations = {}
    for idx, origin in enumerate(raw_origins, 1):
        if origin['source_line']:
            locations[idx] = f"{origin['short_name']}:{origin['source_line']}"
    return '\n'.join(raw_lines) + '\n', locations


def prepare_source(path, facts, *, expand_keys=True, expand_tables=True, auto_bind=True):
    """Merge sections, optionally expand {{TABLE:...}}, {{key}}, and safe exact-match facts."""
    raw_lines, raw_origins = read_with_origins(path)
    if expand_tables:
        assembled_lines, origins, marker_issues = expand_table_markers(raw_lines, raw_origins)
    else:
        assembled_lines = list(raw_lines)
        origins = {
            idx: dict(origin, merged_line=idx, auto_table=None, data_source=None)
            for idx, origin in enumerate(raw_origins, 1)
        }
        marker_issues = []
    auto_index = _build_auto_index(facts) if (expand_keys and auto_bind) else None
    if expand_keys:
        final_lines = []
        for idx, line in enumerate(assembled_lines, 1):
            expanded = expand(line, facts)
            bound_n = 0
            if auto_bind and not origins[idx].get('auto_table'):
                expanded, bound_n = auto_bind_line(expanded, facts, auto_index)
            final_lines.append(expanded)
            origins[idx]['expanded_text'] = expanded
            origins[idx]['auto_bound'] = bound_n
    else:
        final_lines = assembled_lines
        for idx, line in enumerate(final_lines, 1):
            origins[idx]['expanded_text'] = line
            origins[idx]['auto_bound'] = 0
    locations = {}
    for idx, origin in origins.items():
        if origin['source_line']:
            base = f"{origin['short_name']}:{origin['source_line']}"
            locations[idx] = f"{base} [자동표 {origin['auto_table']}]" if origin.get('auto_table') else base
    return '\n'.join(final_lines) + '\n', locations, origins, marker_issues


def _pm_extrema(facts):
    extrema = {}
    for field in pm.FIELDS:
        pairs = []
        for mid in pm.NAMES:
            key = f'pm.{mid}.{field}'
            if key in facts:
                pairs.append((Decimal(str(facts[key].value)), key))
        if len(pairs) == len(pm.NAMES):
            extrema[field] = (min(pairs, key=lambda x: x[0])[1], max(pairs, key=lambda x: x[0])[1])
    return extrema


def context_errors(line, header, report, facts=None):
    """Conservative contradictions, not a proof of the meaning of free prose."""
    row = line.startswith('|')
    cells = [s.strip() for s in line.strip('|').split('|')] if row else [line]
    plain = MARK.sub('', line)
    rendered_line = MARK.sub(lambda m: m[2], line)
    problem = ds_evidence.contradiction(rendered_line)
    if problem:
        report('ds-interpretation', plain[:70], problem, 'skill/synthesis-report/references/discovery-studio.md', '구조와 패널 근거 확인')
    epi_problem = epi.contradiction(rendered_line)
    if epi_problem:
        report('epi-interpretation', plain[:70], epi_problem, 'skill/synthesis-report/references/episuite.md', '예측·DB·실측 구분 및 적용 범위 확인')
    if facts:
        extrema = _pm_extrema(facts)
        for rm in re.finditer(r'\{\{(pm\.[a-z0-9_]+\.([a-z]+))=[^}]+\}\}\s*(?:~|～|–|—)\s*\{\{(pm\.[a-z0-9_]+\.\2)=[^}]+\}\}', line):
            k1, field, k2 = rm[1], rm[2], rm[3]
            if field in extrema and (k1, k2) != extrema[field]:
                lo, hi = extrema[field]
                report('pm-range', f'{k1}~{k2}',
                       f'5종 실제 범위는 {lo}({facts[lo].display()})~{hi}({facts[hi].display()})',
                       'results/propranolol/tables/mopac_quantum_summary.csv',
                       f'임의 물질 범위 연결 금지; 정성 요약 또는 {{{{{lo}}}}}~{{{{{hi}}}}} 사용')
    cand_all = re.search(r'(?:모든|전부|전체|여섯\s*개?\s*모두)\s*(?:다단계\s*)?후보(?:의|가|들?은?)\s*(?:상태\s*)?점수(?:가|는)\s*(?:모두\s*)?(?:0\.994040|같|동일)', rendered_line)
    if cand_all and not re.search(r'같지[는도]?\s*않|동일하지[는도]?\s*않|같은\s*것은\s*아|동일한\s*것은\s*아|않다|않으며|아니다|(?:서술하지|쓰지|기재하지|표기하지)\s*않', rendered_line[cand_all.start():cand_all.end() + 28]):
        report('candidate', '모든 후보 동일 상태 점수', '후보 1~5(2단계)만 0.994040, 후보 6(3단계)은 0.986553',
               'skill/synthesis-report/references/candidates.md', '후보 1~5의 동점과 후보 6(0.986553)을 구분해 서술')
    for idx, cell in enumerate(cells):
        label = header[idx] if row and idx < len(header) else ''
        for match in MARK.finditer(cell):
            key, val = match[1], match[2]
            group, *parts = key.split('.')
            before, after = cell[:match.start()], cell[match.end():]
            local = re.split(r'[;,.。]|\{\{.*?\}\}', before)[-1][-42:]
            def conflict(expected):
                report('context', key, expected, reference(key), '행·열·문맥과 키 재대조')
            unit = re.match(r'\s*`?\s*\(?\s*(' + UNITS + ')', after)
            if unit:
                report('unit', key + ' +' + unit[1], '단위는 표식 내부만', reference(key), '외부 단위 제거 전 키 확인')
            dup = re.match(r'\s*\(\s*([^()\n]+?)\s*\)', after)
            if dup:
                norm_val = re.sub(r'\s+', ' ', val.replace('−', '-')).strip().lower()
                norm_dup = re.sub(r'\s+', ' ', dup[1].replace('−', '-')).strip().lower()
                val_head = norm_val.split(' ')[0] if ' ' in norm_val else ''
                if norm_dup == norm_val or (val_head and norm_dup == val_head and re.fullmatch(r'-?\d+(?:\.\d+)?(?:/\d+)?', val_head)):
                    report('dup-value', f'{key} ({dup[1]})', '표식과 같은 값 괄호 중복 금지', KEY_GUIDE, f'괄호 ({dup[1]}) 제거 후 {{{{{key}}}}}만 기재')
            pre_dup = re.search(r'([A-Za-z0-9_./%-]+)\s*\(\s*$', before)
            if pre_dup and re.match(r'\s*\)', after):
                norm_val = re.sub(r'\s+', ' ', val.replace('−', '-')).strip().lower()
                norm_pre = re.sub(r'\s+', ' ', pre_dup[1].replace('−', '-')).strip().lower()
                if norm_pre == norm_val:
                    report('dup-value', f'{pre_dup[1]}({key})', '표식 앞 동일 값 괄호 중복 금지', KEY_GUIDE, f'중복 "{pre_dup[1]}("와 ")" 제거 후 {{{{{key}}}}}만 기재')
            if key == 'sx1.steps' and (re.search(r'전략\s*$', before) or re.match(r'\s*개', after)):
                conflict('sx1.steps는 전략 1의 핵심 단계 수(SynthEx 전략 개수 키가 아님; 전략 개수는 한글 "두 전략" 사용)')
            if key == 'drfp.bits' and re.search(r'Morgan|ASKCOS', before[-90:] + after[:25], re.I) and 'drfp' not in (local + after[:15]).lower():
                conflict('drfp.bits는 DRFP 지문 길이 전용(ASKCOS Morgan 지문 길이에 혼용 금지)')
            if group in ('az1', 'az2'):
                def _find_runs(s):
                    found = set(re.findall(r'(?:Run|실행)\s*([12])(?!\d)', s, re.I))
                    for a, b in re.findall(r'(?:Run|실행)\s*([12])\s*(?:[·,/~–-]|및|과|와)\s*([12])(?!\d)', s, re.I):
                        found.update((a, b))
                    return found
                runs = _find_runs(local)
                if not runs:
                    clause = re.split(r'[;,.!?。]', MARK.sub('', before))[-1]
                    runs = _find_runs(clause)
                if not runs and row:
                    meta_cells = [MARK.sub('', c) for i, c in enumerate(cells[:2]) if i != idx]
                    runs = _find_runs(' '.join([label, *meta_cells]))
                if len(runs) == 1 and group[-1] not in runs:
                    conflict('Run ' + next(iter(runs)))
            if group in ('sx1', 'sx2') and parts[-1] in ('rating', 'feasibility', 'green'):
                strategies = set(re.findall(r'전략\s*([12])(?!\d)', plain if row else local))
                if len(strategies) == 1 and group[-1] not in strategies:
                    conflict('전략 ' + next(iter(strategies)))
                hints = re.findall(r'종합|타당성|친환경성?', label if row else local)
                if len(set(hints)) == 1:
                    field = {'종합': 'rating', '타당성': 'feasibility'}.get(hints[0], 'green')
                    if parts[-1] != field:
                        conflict(hints[0])
            if group == 'ae' or (group == 'az' and parts[-1:] == ['policy']):
                stages = set(re.findall(r'(?<![A-Za-z0-9])S[12](?!\d)', plain if row else local))
                if len(stages) == 1 and parts[0] not in stages:
                    conflict(next(iter(stages)))
            if group in ('ask', 'par', 'yieldbert', 'drfp'):
                stages = set(re.findall(r'(?<![A-Za-z0-9])S[12](?!\d)', plain if row else local))
                if parts[0] in ('S1', 'S2') and len(stages) == 1 and parts[0] not in stages:
                    conflict(next(iter(stages)))
                models = {'ask': 'ASKCOS', 'par': 'Parrot', 'yieldbert': 'Yield-BERT', 'drfp': 'DRFP'}
                scope = plain if row else local
                names = [k for k, v in models.items() if v.lower() in scope.lower()]
                if len(names) == 1 and group not in names:
                    conflict(models[names[0]])
                if row and group in ('ask', 'par'):
                    for name, value in zip(header, cells):
                        if name.lower() in ('rank', '순위') and value in ('1', '2', '3') and parts[1] != value:
                            conflict('rank ' + value)
                if group == 'drfp' and parts[-1] == 'diagnostic' and re.search(r'표준편차|tree_std', label + local[-8:] + after[:11]):
                    conflict('raw_diagnostic_output_percent ≠ diagnostic_uncertainty_or_detail.tree_std')
            if group in ('pm', 'epi') and row and key != 'pm.conformers':
                for mid, name in [('propranolol', '프로프라놀롤'), ('isopropylamine', '이소프로필아민'), ('1_naphthol', '1-나프톨'),
                                  ('epichlorohydrin', '에피클로로히드린'), ('1_naphthyl_glycidyl_ether', '1-나프틸 글리시딜 에터')]:
                    if name in cells[:2] and parts[0] != mid:
                        conflict(mid)
            if group in ('pm', 'epi') and not row and key != 'pm.conformers':
                mids = [m['mol_id'] for m in records('e') if m['name_ko'].split(' (')[0] in local]
                if len(mids) == 1 and parts[0] != mids[0]:
                    conflict(mids[0])
            if row and label and (key.endswith(('.temp', '.kelvin', '.hof', '.hof_kj', '.mae')) or group in ('epi', 'pm')):
                column_unit = re.search(r'\((' + UNITS + r')\)', label)
                if column_unit and val not in ('미예측', 'N/A') and not val.endswith(' ' + column_unit[1]):
                    conflict(column_unit[1])
            if group == 'pm' and row:
                expected = {'HOMO': 'homo', 'LUMO': 'lumo', '간격': 'gap', '쌍극자': 'dipole'}.get(label.split(' (')[0])
                if expected and parts[-1] != expected:
                    conflict(expected)
            if group == 'pm' and not row and re.fullmatch(r'[A-Z][a-z]?\d+', parts[-1]):
                atom = re.search(r'(?<![A-Za-z0-9])((?:Cl|[CNHO])\d+)\s*[:=(]?\s*$', local)
                if atom and atom[1] != parts[-1]:
                    conflict(atom[1])
            if group == 'epi':
                hint = label if row else local
                if row and re.search(r'\b(MP|BP)\b', hint, re.I):
                    prop = re.search(r'\b(MP|BP)\b', hint, re.I)[1].lower()
                    if parts[1] != prop:
                        conflict(prop)
                if parts[-1] in ('cas', 'db', 'smiles'):
                    modes = re.findall(r'DB|SMILES|CAS|예측', hint, re.I)
                    if modes:
                        mode = modes[-1].lower()
                        if mode == '예측' and len(modes) > 1 and modes[-2].lower() in ('cas', 'smiles'):
                            mode = modes[-2].lower()
                        if (mode == '예측' and parts[-1] == 'db') or (mode != '예측' and mode != parts[-1]):
                            conflict(mode)
                if parts[-1] == 'abs' and re.search('온도.*(?:범위|하한|최소)|이상 상회', label + local + after[:10]):
                    conflict('예측−DB 절댓값 ≠ 온도−DB')
                if key == 'epi.propranolol.mp.cas' and re.search(r'출처[^.!?]{0,20}미확인', local + after[:45]) and not re.search(r'epi\.propranolol\.mp\.db|예측|MPBPWIN', local + after[:45]):
                    conflict('출처 미확인 대상은 DB 수록값(epi.propranolol.mp.db), 예측값(mp.cas) 아님')
            scope = plain if row else local
            if key == 'az.score' and re.search(r'후보\s*[2-9]', scope):
                report('candidate', key, '선정 후보 1 전용', TABLES + 'aizynth_multistep_candidates.csv#candidate_id,state_score', '해당 후보의 점수 키 사용')
            if row and header and header[0] == '후보':
                candidate = re.match(r'(?:후보\s*)?([1-6])\b', cells[0])
                if candidate and (group == 'cand' or key in ('az.rank', 'az.steps', 'az.score')):
                    if candidate[1] != (parts[0] if group == 'cand' else '1'):
                        conflict('후보 ' + candidate[1])
                    expected = {'합성 단계 수': 'steps', '상태 점수': 'score'}.get(label)
                    if expected and parts[-1] != expected:
                        conflict(label)
    if re.search(r'((?=[^.!?]*Analyst)(?=[^.!?]*Stitcher)[^.!?]{18,}[.!?])\s*\1', plain):
        report('duplicate', 'Analyst·Stitcher', '후속 처리 설명 한 번', RULES + ' §3', '중복 문장 확인')
    if re.search(r'(?:SynthEx|Analyst|상태 점수|두 점수)[^.]*직접 비교하지 않는다', plain):
        report('interpretation', '직접 비교하지 않는다', '평가 목적·산출 근거·척도 차이',
               'skill/synthesis-report/references/synthex-chemistry.md', '지침 대신 근거와 해석 한계 설명')
    if re.search(r'(?i)\b(?:TAB|FIG)-\d+(?!\d)', plain):
        report('internal-id', 'TAB/FIG', '실제 표·그림 번호', RULES + ' §3', '본문에서 내부 표·그림 식별자(TAB-N·FIG-N) 제거')
    if re.search(r'에폭사이드 산소[ (:`]*O6\b|에폭사이드[^.]{0,30}탄소(?:는|가|들이) 양전하|'
                 r'(?:HOMO[–-]LUMO|궤도)\s*(?:에너지\s*)?(?:차이|간격)(?:이|은|는) (?:곧 )?활성화에너지(?:이다|다)|'
                 r'프로프라놀롤[^.]{0,35}기하 (?:최적화|수렴)(?:가|는|이)?\s*(?:실패|미확인)|단일 R형 기상 conformer|'
                 r'생성열이 낮을수록 (?:더 )?안정하다|부분 전하만으로 [^.]*(?:선택성|반응성)을 입증했다|'
                 r'(?:엔터테인먼트\s*피드백|Entertainment\s*Feedback)|'
                 r'(?:단일\s*R형[^.\n]{0,30}라세미\s*혼합물\s*전체|R\s*배치[^.\n]{0,50}라세미체\s*수준에서의\s*계산)', plain, re.I):
        report('pm-interpretation', plain[:70], 'PM7 원본 및 결합 대응(EF=Eigenvector Following, 단일 R형 배좌≠라세미 전체 계산)', 'skill/synthesis-report/references/mopac.md', '기하·전하·용어·해석 범위 확인')
    if re.search(r'후보\s*5[^.\n]{0,35}낮은\s*(?:상태\s*)?점수|전략\s*2[^.\n]{0,35}AiZynthFinder에서도\s*낮은\s*(?:상태\s*)?점수|'
                 r'역순\s*경로\([^)\n]*후보\s*5[^)\n]*\)[^.\n]{0,25}두\s*도구\s*모두에서\s*낮은\s*평가', plain):
        report('candidate', plain[:70], '후보 5는 AiZynthFinder 상태 점수 0.994040(후보 1~4와 동점)이며 SynthEx 전략 2만 낮은 Analyst 평가(2/10)',
               'skill/synthesis-report/references/candidates.md', 'AiZynthFinder 상태 점수(0.994040)와 SynthEx 전략 2의 낮은 Analyst 평가·화학적 한계를 구분')
    if re.search(r'표\s*5(?:는|가|에|에서)[^.\n]{0,35}(?:녹는점|끓는점)(?![^.\n]{0,20}(?:포함되지|제외|없|아니))', plain):
        report('epi-interpretation', plain[:70], '표 5(TAB-6)는 Log Kow·수용해도 표이며 녹는점·끓는점은 그림 6·그림 7에서 비교',
               'skill/synthesis-report/references/episuite.md', '표 5 열 구성(Log Kow·수용해도)과 그림 6·7(녹는점·끓는점) 구분')
    if re.search(r'(?i)applicable_as_yield|raw_diagnostic_output_percent|tree_std|tree_prediction_std_pp|'
                 r'max_train(?:ing)?_tanimoto|diagnostic_uncertainty_or_detail|yield_\w+\.csv', plain):
        report('yield-internal', plain[:64], '한국어 지표명', RULES + ' §3', '내부 필드·경로 제거')
    # A similarity below one describes a fingerprint, not an OOD decision threshold.
    for comparison in re.finditer(r'(?i)(?:Tanimoto|유사도)[^.!?]{0,42}(?:1\s*미만|<\s*1)(?!\d)', plain):
        tail = re.split(r'[.!?;|]', plain[comparison.end():], maxsplit=1)[0]
        if not re.search(r'보조 (?:관찰|근거).*임계값.*(?:없|아니)|만으로.*(?:판정|확정)할 수 없', tail):
            report('yield-evidence', comparison[0], '유사도의 의미와 적용성 판단 근거',
                   'skill/synthesis-report/references/yields.md', '반응군·조건 정보와 지문 비교의 구분 확인')
            break
    if re.search(r'(?i)(?:학습|평가)\s*(?:수천|수백)\s*건|완전\s*OOD|'
                 r'(?:트리|나무)\s*간?\s*표준편차(?:는|가)\s*(?:보정된\s*)?(?:신뢰구간|예측구간)이다|'
                 r'두\s*(?:수율\s*)?모델\s*모두\s*Buchwald[–-]Hartwig|'
                 r'Yield-BERT[^.!?]{0,48}(?:독립 시험 성능이다|전체(?: 시험셋| 평가 분할)?을? 다시 평가했다)', plain):
        report('yield-interpretation', plain[:64], '학습·평가 분할과 적용 근거 대조',
               'skill/synthesis-report/references/yields.md', '반응군·조건 정보·평가 출처 검토')
    if re.search(r'Parrot(?:(?!S2)[^.!?\n]){0,45}S1(?:(?!S2)[^.!?\n]){0,65}(?:tert-뷰탄올|t-BuOH)', plain):
        report('conditions', 'Parrot S1 용매 순위 오류', 'Parrot S1은 물·아세톤·DMF 순(tert-뷰탄올은 S2 3순위)',
               'skill/synthesis-report/references/conditions.md', 'S1(물·아세톤·DMF)과 S2(IPA·MeOH·tert-뷰탄올) 구분')
    for m_common in re.finditer(r'두\s*모델이\s*공통으로[^.!?\n]{0,45}아세톤', plain):
        span = m_common.group(0)
        before_acetone = span[:span.rfind('아세톤')]
        after_acetone = plain[m_common.end():m_common.end() + 35]
        in_separate_clause = bool(re.search(r'(?:이며|이고|이나|이지만|반면|다만)[,\s]|;\s*', before_acetone))
        parrot_only = bool(re.search(r'Parrot(?:에서|에서만|만|\s*단독|\s*\(2순위\))|단독\s*추천', after_acetone))
        negated_common = bool(re.search(r'공통(?:이|은|으로)?\s*아니|제외', after_acetone))
        if not (in_separate_clause and (parrot_only or negated_common)):
            report('conditions', 'S1 공통 용매에 아세톤 오기', 'S1 공통 추천 용매는 물과 DMF이며 아세톤은 Parrot 단독 추천',
                   'skill/synthesis-report/references/conditions.md', '공통 용매(물·DMF)와 Parrot 단독 추천(아세톤) 구분')
            break
    if re.search(r'전략\s*2[^.!?\n]{0,20}평가\s*불가(?!\s*(?:상태|상황)?(?:가|는|도)?\s*아니)', plain):
        report('interpretation', '전략 2 평가 불가', '전략 2는 Critic 검토 실패(review_failed) 후 Analyst 평가 완료(infeasible, 2/10)',
               'skill/synthesis-report/references/synthex.md', 'Critic 검토 실패와 Analyst 평가 완료 구분')
    cond_workup = re.search(r'후처리에(?:는|도)?\s*타당', plain)
    if cond_workup:
        report('conditions', cond_workup[0], 'ASKCOS 온도는 반응 조건 온도(후처리 타당성 근거 아님)',
               'skill/synthesis-report/references/conditions.md', '후처리 타당성 단정 제거 후 반응 조건 온도로 서술')
    cond_eos = re.search(r'\[EOS\][^.]{0,45}예측 구조가 완전하지 않', plain)
    if cond_eos:
        report('conditions', cond_eos[0], '[EOS]는 정상 시퀀스 종료 기호(구조 불완전 판정 아님)',
               'skill/synthesis-report/references/conditions.md', '종료 기호의 시퀀스 의미를 원자료 기준으로 서술')
    cond_cmp = re.search(r'(?:ASKCOS|Parrot|두 모델의 점수)[^.]*직접 (?:비교하지 않는다|우열을 매기지 않는다)', plain)
    if cond_cmp and not re.search(r'서로 다른 방식|계산 방식|평가 단위|척도|확률\s*곱|로그\s*확률|가변|고정\s*슬롯', cond_cmp[0]):
        report('conditions', cond_cmp[0], '비교 금지 지시문 단독 기재 대신 평가 단위·척도 차이 근거를 함께 서술',
               'skill/synthesis-report/references/conditions.md', '예: "평가 단위와 척도가 달라 동일 기준으로 우열을 비교할 수 없다"')
    if re.search(r'\bSUP-F1\b', plain):
        report('supplement', 'SUP-F1', '다단계 후보 경로의 구조와 단계별 기록',
               'report-assets/candidates/README.md', '내부 자산 ID 대신 자료명과 상대경로 사용')
    if re.search(r'(?:환류|밀폐)[^.|]{0,22}(?:필요|권장|해야)(?!하지 않)', plain):
        report('safety', '조작 단정', '위험·압력 검토만', RULES + ' §3', '미검증 조작 권고 제거')
    if re.search(r'하네스 비교\s*\([^)]*(?:Word|변환기)', plain):
        report('harness', '변환 엔진', 'OpenCode/Pi/Feynman', 'validation/harness_environment_survey.md', '하네스와 엔진 구분')
    if re.search(r'두 단계 모두 원자 수 균형이 맞', plain):
        report('balance', '양 단계 균형', 'S1 Cl:-1, H:-1', 'results/propranolol/raw/step_verification.json#steps[0].atom_balance_product_minus_reactants', '연속성과 원자수지 구분')
    if re.search(r'1순위와 2순위에는 물.*NaH.*함께 포함', plain):
        report('conditions', 'S1 1·2순위 물', '2순위에 물 없음', reference('ask.S1.2.agents'), '조건별 위험 구분')
    if re.search(r'전하 합계.*모두 0 e', plain):
        report('rounding', '정확히 0', '미세 잔차', 'evidence/raw/mopac/mopac_summary.json#molecules[].results.charge_sum', '반올림과 정확한 합계 구분')
    if re.search(r'에폭사이드 산소\(O5, O6\)', plain):
        report('atom', 'O5, O6', '파일 순번 O5, O10', TABLES + 'ds_reaction_centers.csv#atom_label_file_order', 'DS 원소별 번호와 분리')
    if re.search(r'check_numbers.py --catalog .*통과', plain):
        report('verification', '카탈로그를 수치 검사로 표기', '카탈로그 조회 ≠ 원고 검사', 'validation/report_number_validation_test.md', '실제 실행 이력 구분')
    if re.search(r'DOCX·PDF\s*변환[^\n]{0,30}(?:완료|수행)되었', plain):
        report('verification', '변환 완료 사전 단정', '실제 변환 성공 여부는 변환 실행 후 progress.md와 validation_summary.md에 기록', RULES + ' §5', '원고 본문에서 사전 확정적 변환 완료 표현 제거')
    if re.search(r'[\u3040-\u309f\u30a0-\u30ff]', plain):
        report('foreign-script', plain[:70], '일본어 혼입 금지(한국어 학술 평서문)', RULES + ' §4', '일본어 표현을 한국어로 수정')
    typo = re.search(r'(?<![A-Za-z0-9])(?:NNDO|DR\s+FP|CASP|PMF7)(?![A-Za-z0-9])|Approxim이션|수용도|수소화\s*위험|실험\s*화면|1·두\s*단계', plain)
    if typo:
        report('typo', typo[0], 'NDDO / DRFP / CAS / PM7 / 근사 / 수용해도 / 발열·수소 발생 위험 / 시각화 화면 / 두 단계', RULES + ' §4', '전문 용어·화학적 표현 철자 교정')
    meta = re.search(
        r'서술해서는 안 된다|직후 배치한다|(?<!\d)0[1-4]절|등록 키가 없|등록 키를 통해|등록 키로\s*(?:근거|서술|제시|표기|작성|연결)|'
        r'원시 숫자로 쓰지 않|원시 숫자(?:나| 대신)|백틱으로 감싸지 않|'
        r'(?:키 뒤에|표시값에)[^.\n]{0,35}덧붙이지 않|pm\s*키를 인용|맨숫자로|숫자\+분류사|'
        r'수치(?:를|는) 산문(?:에서|으로) 반복하지 않|본문에서 명시하였다|본문 산문에서 직접 설명|내부 자산 ID|'
        r'본문에서는 [^\n.]{1,25}(?:으로 지칭|용어를 사용)|최초 언급에서[^.\n]{0,45}한 번만 표기|'
        r'(?:이 정의와 함께|뒤 절에) 한 번만 (?:설명|둔다)|변환기가 부여하는 표\s*1|'
        r'본문 표식은|반복 횟수 키는|송출 또는 성공률로 표기하지 않|'
        r'미확인으로 서술한다|예측값을 DB 수록값으로 오용하지 않|직접 비교 측정하였다고 서술하지 않는다|전달된 것으로 설명하지 않는다|'
        r'각\s*행을\s*목록으로\s*다시\s*나열하지\s*않|수치들을\s*다시\s*길게\s*나열하지\s*않|반복하여\s*명시한다|'
        r'(?:모든|전부|전체|여섯\s*개?\s*모두)\s*(?:다단계\s*)?후보(?:의|가|들?은?)\s*(?:상태\s*)?점수(?:가|는)\s*(?:모두\s*)?(?:0\.994040(?:으?로)?\s*)?(?:같다|동일하다)["\'“”‘’]?고\s*(?:서술하지|쓰지|기재하지|표기하지)\s*않',
        plain,
    )
    if meta:
        report('meta-instruction', meta[0], '내부 작성 지침·절 호칭 노출 금지', RULES + ' §4', '규칙 자체를 본문에 옮기지 말고 객관적 학술 평서문으로 서술')
    no_url = re.sub(r'https?://\S+', '', plain)
    if '`' in no_url or re.search(r'\*\*[^*\n]+\*\*|(?<![/\w])\*[^*\s\n][^*\n]*[^*\s\n]\*(?![\w.])', no_url):
        report('markdown-markup', plain[:70], '백틱(`)·별표(*) 금지(Word/PDF 평문 노출)', RULES + ' §4', '백틱과 이탤릭·굵게 기호 제거 후 평문 기재')


def _snippet(text, token='', limit=110):
    text = text.strip()
    if len(text) <= limit:
        return text
    if token:
        pos = text.find(str(token))
        if pos != -1:
            start = max(0, pos - 35)
            end = min(len(text), pos + len(str(token)) + 55)
            prefix = '...' if start > 0 else ''
            suffix = '...' if end < len(text) else ''
            return prefix + text[start:end] + suffix
    return text[:limit - 3] + '...'


def _describe_bare(tokens):
    tips = []
    if '525-66-6' in tokens:
        tips.append('525-66-6 → {{target.cas}} 사용')
    non_target_cas = [t for t in tokens if re.fullmatch(r'\d+-\d+-\d+', t) and t != '525-66-6']
    if non_target_cas:
        tips.append('비표적 CAS(' + ', '.join(non_target_cas[:4]) + ')는 본문 생략 후 episuite_input_molecules.csv 안내')
    counts = [t for t in tokens if re.search(r'(?:건|개|장|회|종|경로|위|단계|점|초|시간)$', t)]
    if counts:
        tips.append('숫자+분류사(' + ', '.join(counts[:4]) + ')는 등록 키 또는 한글(두 단계·다섯 물질 등)로 변경')
    if any(t.startswith('HTTP') for t in tokens):
        tips.append('HTTP 400은 {{sx2.http}} 사용, 미등록 HTTP 200 등은 "정상 응답"으로 서술')
    decimals = [t for t in tokens if re.search(r'\d+\.\d+|%|°C|eV|mg/L|g/mol|kcal/mol|kJ/mol|/10', t)]
    if decimals:
        tips.append('수치·단위(' + ', '.join(decimals[:4]) + ')는 등록 키 사용 또는 미등록 값 생략')
    return '; '.join(tips)


def _enrich_issue(item, raw_lines, origins, by_line_types):
    merged_no = item['line']
    origin = origins.get(merged_no) if origins else None
    item['merged_line'] = merged_no if merged_no else None
    if origin:
        item['source_file'] = origin['source_file']
        item['source_line'] = origin['source_line'] or None
        if origin.get('auto_table'):
            item['origin'] = f"자동표 {origin['auto_table']} (표식: {origin['source_file']}:{origin['source_line']}, 원본: {origin['data_source']})"
            line_text = origin.get('expanded_text', '')
        else:
            item['origin'] = '원본 본문'
            line_text = origin.get('raw_text', '')
    else:
        item['source_file'] = None
        item['source_line'] = None
        item['origin'] = '문서 전체' if not merged_no else '원본 본문'
        line_text = raw_lines[merged_no - 1] if 1 <= merged_no <= len(raw_lines) else ''

    kind = item['type']
    actual = item['actual']
    expected = item['expected']

    if not item.get('excerpt') and line_text:
        focus = actual[0] if isinstance(actual, list) and actual else str(actual).split()[0] if actual else ''
        item['excerpt'] = _snippet(line_text, focus)

    if not item.get('reason'):
        if kind == 'bare':
            item['reason'] = f'표식({{{{키}}}}) 밖에 미등록 수치·식별자가 직접 기재됨: {actual}'
            item['example'] = _describe_bare(actual)
        elif kind == 'unit':
            key_name = str(actual).split(' +')[0]
            item['reason'] = f'키 {key_name}의 표시값에 단위가 이미 포함되었거나 허용되지 않는 외부 단위가 붙음({actual})'
            item['example'] = f'외부 단위 제거 → {{{{{key_name}}}}}만 기재'
        elif kind == 'dup-value':
            key_name = str(actual).split(' (')[0]
            item['reason'] = f'키 {key_name} 바로 뒤에 동일한 값을 괄호로 중복 기재함({actual})'
            item['example'] = f'중복 괄호 제거 → {{{{{key_name}}}}}만 기재'
        elif kind == 'context':
            item['reason'] = f'주변 문맥({expected})과 참조 키({actual})의 대상·실행·단계·열이 불일치함'
            if str(expected).startswith('Run ') and str(actual).startswith(('az1.', 'az2.')):
                target_prefix = 'az' + str(expected)[-1]
                item['example'] = f'Run 문맥에 맞는 키 사용 → {{{{{target_prefix}.{str(actual).split(".", 1)[1]}}}}}'
        elif kind == 'missing-asset':
            item['reason'] = f'필수 자산 {actual}이(가) 본문에 배치되지 않음'
            if actual in AUTO_TABLES:
                item['example'] = f'해당 절 독립 행에 {{{{TABLE:{actual}}}}} 삽입'
            else:
                item['example'] = f'해당 절 독립 행에 ![{actual} 캡션]({expected}) 삽입'
        elif kind in ('missing-core', 'academic'):
            label = '필수 core' if kind == 'missing-core' else '필수 academic_extra'
            item['reason'] = f'{label} 키 {actual} (표시값: {expected})이(가) 조립 보고서에 한 번도 사용되지 않음'
            item['example'] = f'관련 문맥에 {{{{{actual}}}}} 삽입'
        elif kind == 'prose-required':
            item['reason'] = f'필수 학술 키 {actual} (표시값: {expected})이(가) 본문 산문에 없음(자동 생성 표만으로 학술 설명 대체 불가)'
            item['example'] = f'관련 본문 문단에 {{{{{actual}}}}}와 해석을 직접 서술'
        elif kind == 'prose-topic':
            item['reason'] = f'필수 학술 용어 "{expected}"이(가) 본문 산문에 없음(자동 생성 표 셀만으로 충족 불가)'
            item['example'] = f'관련 절 본문에 "{expected}"의 의미와 한계를 직접 서술'
        elif kind == 'yield-section':
            item['reason'] = f'TAB-4 직전 소제목 불일치(현재: {actual!r} / 필요: {expected!r})'
            item['example'] = f'{{{{TABLE:TAB-4}}}} 직전 소제목을 "### {expected}"로 두고 중간에 "### 표 3:" 금지'
        elif kind == 'unknown':
            item['reason'] = f'등록되지 않은 키 {{{{{actual}}}}} 사용'
            item['example'] = f'{KEY_GUIDE}에서 정확한 키 확인(미등록 수치는 생략)'
        elif kind == 'value':
            item['reason'] = f'수동 작성 표식 값 불일치(실제: {actual} / 기대: {expected})'
            item['example'] = f'값 직접 입력 대신 단축 키 {{{{{str(actual).split("=")[0]}}}}} 사용'
        elif kind == 'official':
            peers = [t for t in by_line_types.get(merged_no, []) if t != 'official']
            if peers:
                item['reason'] = f'공식 수치 검증기(check_numbers.py) 실패: {actual} (같은 행의 [{", ".join(peers)}] 수정 시 함께 해소)'
            else:
                item['reason'] = f'공식 수치 검증기(check_numbers.py) 실패: {actual}'
        elif kind == 'figure-number':
            item['reason'] = f'본문 그림 번호 참조 불일치({actual} / 허용: {expected}) — 내부 자산 ID(FIG-6~9)와 실제 자동 번호(그림 4~7) 혼동 주의'
            item['example'] = 'FIG-1~3=그림 1~3, FIG-6=그림 4, FIG-7=그림 5, FIG-8=그림 6, FIG-9=그림 7로 교정'
        elif kind == 'table-number':
            item['reason'] = f'본문 표 번호 참조 불일치({actual} / 현재 배치: {expected}) — 필수 표 누락({{{{TABLE:TAB-1}}}} 등) 또는 번호 확인 필요'
            item['example'] = '표 1=TAB-8, 표 2=TAB-3, 표 3=TAB-4, 표 4=TAB-5, 표 5=TAB-6, 표 6=TAB-1 일치 확인'
        elif kind == 'markdown-markup':
            item['reason'] = 'Word/PDF 변환기가 인라인 백틱(`)이나 강조 별표(*)를 평문 그대로 노출함'
            item['example'] = '백틱(`)과 별표(*)를 모두 제거하고 평문으로 작성({{키}}를 백틱으로 감싸지 않음)'
        elif kind == 'foreign-script':
            item['reason'] = '한국어 보고서 본문에 일본어(히라가나·가타카나)가 혼입됨'
            item['example'] = '일본어 표현을 정확한 한국어 학술 표현으로 교체'
        elif kind == 'typo':
            item['reason'] = f'전문 용어·표기 오탈자 검출({actual})'
            item['example'] = 'NNDO→NDDO, DR FP→DRFP, CASP→CAS, 실험 화면→시각화 화면, 1·두 단계→두 단계'
        elif kind == 'meta-instruction':
            item['reason'] = f'내부 작성 지침·절 파일명·작업 메모({actual})가 보고서 본문/캡션에 노출됨'
            item['example'] = '지침 문구·01절/04절 표현 제거 후 객관적 학술 평서문으로 서술'
        elif kind == 'figure-caption':
            item['reason'] = f'그림 캡션에 실제 이미지와 맞지 않는 요소가 기재됨({expected})'
            item['example'] = item.get('action', '실제 그림 구성에 맞게 캡션 교정')
        elif kind == 'pm-range':
            item['reason'] = f'MOPAC 5종 수치 범위 연결 오류({actual}) — {expected}'
            item['example'] = item.get('action', '정성 요약 또는 저장 근거 5종 최솟값~최댓값만 사용')
        elif kind == 'duplicate-heading':
            item['reason'] = f'동일한 장·소제목("{actual}")이 중복 사용됨({expected})'
            item['example'] = '중복 제목 제거(수율 소제목은 한 번만 두고 본문과 TAB-4를 함께 배치)'
        elif kind == 'table-caption':
            item['reason'] = f'등록 표 캡션 누락({actual}) — 단순 형식 문제이며 표 본문 행마다 중복 보고하지 않음'
            item['example'] = f'표 직전에 등록 캡션({expected}) 배치(TAB-8은 조립 스크립트가 자동 부여)'
        elif kind == 'references-level':
            item['reason'] = f'참고문헌 절은 문서 끝에 존재하나 제목 계층이 H3({actual})로 작성됨 — 목차 반영을 위해 H2({expected}) 필요'
            item['example'] = '### 참고문헌 → ## 참고문헌으로 수정'
        elif kind == 'conditions':
            item['reason'] = f'조건 해석 오류({actual}) — {expected}'
            item['example'] = item.get('action', '토큰·반응 온도·평가 척도 근거 대조')
        else:
            item['reason'] = f'{actual} → {expected}'
    item.setdefault('example', '')


def diagnose(text, facts, *, origins=None, marker_issues=None):
    manifest = {r['asset_id']: r['file_path'] for r in rows('report_asset_manifest', VALIDATION)}
    raw_lines = text.splitlines()
    issues, review, seen, used, rendered = [], [], set(), set(), []
    prose_seen, prose_rendered, prose_lines = set(), [], []
    has_auto_tables = bool(origins and any(o.get('auto_table') for o in origins.values()))
    title, headings, all_headings, first, table = [], [], [], None, None
    uncaptioned_table = None
    subsection = None
    seen_headings = {}

    if marker_issues:
        issues.extend(dict(item) for item in marker_issues)

    def add(n, kind, actual, expected, source=RULES, action='해당 행 재검토'):
        issues.append(dict(line=n, type=kind, actual=actual, expected=expected, source=source, action=action))

    def finish_table():
        if table and table['rows'] < 3:
            add(table['line'], 'table-rows', table['rows'], '헤더·구분선·데이터 ≥3행', ASSETS, '표 본문 추가')
        if table and table['id'] == 'TAB-3' and table['rows'] != 14:
            add(table['line'], 'conditions-count', table['rows'] - 2, '12개 조건')
        if table and table['id'] == 'TAB-4' and table['rows'] != 6:
            add(table['line'], 'yield-count', table['rows'] - 2, '4개 진단 결과')
        if table and table['id'] == 'TAB-5' and table['rows'] != 7:
            add(table['line'], 'pm-count', table['rows'] - 2, '5개 물질')
        if table and table['id'] == 'TAB-6' and table['rows'] != 7:
            add(table['line'], 'epi-count', table['rows'] - 2, '5개 물질')

    for n, raw in enumerate(raw_lines, 1):
        is_auto = bool(origins and origins.get(n, {}).get('auto_table'))
        line = raw.strip()
        if not line:
            if table and table['rows']:
                finish_table()
                table = None
            uncaptioned_table = None
            continue
        first = first or n
        header = []
        if not line.startswith('|'):
            finish_table()
            table = None
            uncaptioned_table = None
        asset = ASSET.fullmatch(line)
        if asset:
            bang, key, caption, path = asset.groups()
            if key == 'SUP-F6':
                add(n, 'ds-duplicate', key, '전체 구조 비교는 보충자료 전용')
            if key == 'FIG-1' and '점선' in caption:
                add(n, 'figure-caption', caption[:70], 'FIG-1에는 점선이 없고 실선 지시선만 존재', 'skill/synthesis-report/references/background.md', '점선 언급 제거 후 실제 구조 특징만 서술')
            if key == 'FIG-3' and re.search(r'점선|왼쪽|오른쪽|좌측|우측', caption):
                add(n, 'figure-caption', caption[:70], 'FIG-3은 상단·중단·하단 3단 수직 배치 및 실선 화살표', 'skill/synthesis-report/references/synthex-chemistry.md', '좌·우 배치 및 점선 화살표 표현을 상·중·하 수직 배치로 교정')
            if key in ('FIG-6', 'FIG-7'):
                bad_panel = '화살표' in caption
                if key == 'FIG-6':
                    if re.search(r'DS0[568]|이소프로필아민|글리시딜 에터', caption):
                        bad_panel = True
                    elif any(
                        not re.match(r'(?:은|는|이|을)?\s*(?:미포함|포함하지\s*않|포함되지\s*않|제외|없[다며음]|나타나지\s*않)', caption[m.end():m.end() + 25])
                        for m in re.finditer(r'1-나프톨', caption)
                    ):
                        bad_panel = True
                elif re.search(r'DS0[34]|에피클로로히드린', caption):
                    bad_panel = True
                if bad_panel:
                    add(n, 'ds-panel', caption, ds_evidence.TITLES[key])
            if key in used:
                add(n, 'duplicate', key, 'ID 한 번', ASSETS, '중복 제거')
            used.add(key)
            if manifest.get(key) != path:
                add(n, 'asset-path', path, manifest.get(key, '등록된 단일 자산 ID'), ASSETS, 'ID·경로 대조')
            else:
                file = (PROJECT / path).resolve()
                if not file.is_relative_to(PROJECT) or not file.is_file() or not file.stat().st_size:
                    add(n, 'missing-file', path, '저장소 내부 비어있지 않은 파일', ASSETS, '입력 확인 후 중단')
            if (bang, Path(path).suffix) not in [('!', '.png'), ('', '.csv')]:
                add(n, 'asset-format', bang + key, '! PNG / 표 CSV', ASSETS, '형식 수정')
            if not bang:
                table = dict(line=n, rows=0, header=[], id=key)
                if key == 'TAB-5' and caption != pm.TITLE:
                    add(n, 'pm-caption', caption, pm.TITLE)
                if key == 'TAB-6' and caption != epi.TITLE:
                    add(n, 'epi-caption', caption, epi.TITLE)
                if key == 'TAB-3':
                    if caption != CONDITION_TITLE:
                        add(n, 'conditions-caption', caption, CONDITION_TITLE)
                    elif {k for k in used if k.startswith('TAB-')} != {'TAB-8', 'TAB-3'}:
                        add(n, 'conditions-caption', '표 순서 불일치(표 1 TAB-8 미배치 또는 순서 어긋남)', '표 1(TAB-8) 직후 표 2(TAB-3)')
                if key == 'TAB-4':
                    if subsection != ye.SECTION:
                        add(n, 'yield-section', subsection, ye.SECTION)
                    if caption != ye.TITLE:
                        add(n, 'yield-caption', caption, ye.TITLE)
                    elif {k for k in used if k.startswith('TAB-')} != {'TAB-8', 'TAB-3', 'TAB-4'}:
                        add(n, 'yield-caption', '표 순서 불일치(표 1~2 선행 배치 필요)', '표 1(TAB-8)·표 2(TAB-3) 직후 표 3(TAB-4)')
            line = caption
        else:
            if '](' in line or '![' in line or '<!--' in line:
                add(n, 'link', line[:80], '등록 캡션 또는 평문 URL')
            if line.startswith('# '):
                title.append(n)
            elif line.startswith('## '):
                headings.append((n, line))
                all_headings.append((n, line))
                hkey = re.sub(r'\s+', ' ', line[3:]).strip()
                if hkey in seen_headings:
                    add(n, 'duplicate-heading', hkey, f'이전 {seen_headings[hkey]}행과 중복', RULES + ' §4', '중복 제목 제거')
                else:
                    seen_headings[hkey] = n
                subsection = None
            elif line.startswith('### '):
                all_headings.append((n, line))
                subsection = line[4:]
                hkey = re.sub(r'\s+', ' ', subsection).strip()
                if hkey in seen_headings:
                    add(n, 'duplicate-heading', hkey, f'이전 {seen_headings[hkey]}행과 중복', RULES + ' §4', '중복 소제목 제거(수율 소제목은 1회만 작성)')
                else:
                    seen_headings[hkey] = n
            elif line.startswith(('#', '```')) and not line.startswith('### '):
                add(n, 'syntax', line[:40], '지원되는 제목·문단')
            if line.startswith('|'):
                if not line.endswith('|'):
                    add(n, 'table-format', line[:45], '양끝 | 구분자')
                if not table:
                    if uncaptioned_table is None:
                        add(n, 'table-caption', line[:45], '[TAB-N 표 제목](등록 경로)')
                        uncaptioned_table = dict(rows=0, header=[])
                    cells = [x.strip() for x in line[1:-1].split('|')] if line.endswith('|') else [x.strip() for x in line[1:].split('|')]
                    if not 2 <= len(cells) <= 7:
                        add(n, 'columns', len(cells), '2~7', RULES + ' §4', '핵심 열로 재구성')
                    if not uncaptioned_table['rows']:
                        uncaptioned_table['header'] = cells
                    header = uncaptioned_table['header']
                    if len(cells) != len(header):
                        add(n, 'width', len(cells), len(header))
                    if uncaptioned_table['rows'] == 1 and not all(re.fullmatch(':?-{3,}:?', x) for x in cells):
                        add(n, 'divider', line[:65], '각 열 ---')
                    uncaptioned_table['rows'] += 1
                else:
                    cells = [x.strip() for x in line[1:-1].split('|')]
                    if not 2 <= len(cells) <= 7:
                        add(n, 'columns', len(cells), '2~7', RULES + ' §4', '핵심 열로 재구성')
                    if not table['rows']:
                        table['header'] = cells
                    header = table['header']
                    if table['id'] == 'TAB-5':
                        index = table['rows'] - 2
                        if index == -2 and header != pm.HEADER:
                            add(n, 'pm-header', header, pm.HEADER)
                        if 0 <= index < len(pm.NAMES):
                            mid = list(pm.NAMES)[index]
                            expected = [pm.NAMES[mid]] + [f'pm.{mid}.{k}' for k in pm.FIELDS]
                            actual = [cells[0]] + [m[1] if (m := MARK.fullmatch(c)) else None for c in cells[1:]]
                            if actual != expected:
                                add(n, 'pm-row', actual, expected)
                    if table['id'] == 'TAB-6':
                        index = table['rows'] - 2
                        if index == -2 and header != epi.HEADER:
                            add(n, 'epi-header', header, epi.HEADER)
                        epi_rows = records('e')
                        if 0 <= index < len(epi_rows):
                            mid = epi_rows[index]['mol_id']
                            expected = [epi_rows[index]['name_ko']] + [f'epi.{mid}.{s}' for s in epi.SLOTS]
                            actual = [cells[0]] + [m[1] if (m := MARK.fullmatch(c)) else None for c in cells[1:]]
                            if actual != expected:
                                add(n, 'epi-row', actual, expected)
                    if table['id'] == 'TAB-4':
                        index = table['rows'] - 2
                        if index == -2 and header != ye.HEADER:
                            add(n, 'yield-header', header, ye.HEADER)
                        if 0 <= index < 4:
                            stage = f'S{index // 2 + 1}'
                            name, model = ye.MODELS[index % 2]
                            prefix = model + '.' + stage + '.'
                            extra = [prefix + 'spread', prefix + 'tanimoto'] if model == 'drfp' else ['—', '—']
                            expected = [stage, name, prefix + 'diagnostic', *extra, '적용 불가']
                            actual = [m[1] if (m := MARK.fullmatch(c)) else c for c in cells]
                            if actual != expected or not all(MARK.fullmatch(c) or c == '—' for c in cells[2:5]):
                                add(n, 'yield-row', actual, expected)
                    if table['id'] == 'TAB-3':
                        index = table['rows'] - 2
                        if index == -2 and header != CONDITION_HEADER:
                            add(n, 'conditions-header', header, CONDITION_HEADER)
                        if 0 <= index < 12 and len(cells) == 7:
                            stage = f'S{index // 6 + 1}'
                            model, prefix = ('ASKCOS', 'ask') if index % 6 < 3 else ('Parrot', 'par')
                            rank = str(index % 3 + 1)
                            keys = [f'{prefix}.{stage}.{rank}.{field}' for field in ('agents', 'temp', 'score')]
                            actual = [[m[1] for m in MARK.finditer(c)] for c in cells[3:6]]
                            if (cells[:3] != [stage, model, rank] or actual != [[k] for k in keys]
                                    or not all(MARK.fullmatch(c) for c in cells[4:6]) or not cells[6]):
                                add(n, 'conditions-row', cells[:3], [stage, model, rank, *keys])
                    if len(cells) != len(header):
                        add(n, 'width', len(cells), len(header))
                    if table['rows'] == 1 and not all(re.fullmatch(':?-{3,}:?', x) for x in cells):
                        add(n, 'divider', line[:65], '각 열 ---')
                    table['rows'] += 1
        valid = set()
        for m in MARK.finditer(line):
            key, value = m.groups()
            if key not in facts:
                add(n, 'unknown', key, '등록된 키', 'report-context/required_facts.json', '근거 확인 또는 미등록 수치 생략')
                continue
            try:
                ok = facts[key].matches(value)
            except InvalidOperation:
                ok = False
            if not ok:
                add(n, 'value', key + '=' + value, facts[key].display(), reference(key), 'Solar가 값·단위·정밀도 대조')
            valid.add(key)
            seen.add(key)
            if not is_auto:
                prose_seen.add(key)
        for m in SHORT.finditer(line):
            add(n, 'unresolved' if m[1] in facts else 'unknown', m[1], '등록된 완전 표식', 'report-context/required_facts.json', '키 확인 후 resolver 사용')
        rest = SHORT.sub(' ', MARK.sub(' ', line))
        if '{{' in rest or '}}' in rest:
            if not any(it['line'] == n and it['type'] == 'table-marker' for it in issues):
                add(n, 'braces', rest[:85], '{{key=value}}')
        if not asset and re.search(r'\d', rest):
            review.append(n)
        bare = BARE.findall(re.sub(VERSION_EXEMPT, '', rest))
        if bare:
            add(n, 'bare', bare, '검증 표식', 'report-context/required_facts.json', '셀·단위별 키 확인')
        clean = MARK.sub(lambda m: m[0] if m[1] in valid else ' ', line)
        context_errors(clean, header, lambda *args: add(n, *args), facts=facts)
        display = MARK.sub(lambda m: m[2], line)
        if OVERALL.search(display):
            add(n, 'overall-yield', OVERALL.search(display)[0], '전체 수율 산정 불가', TABLES + 'yield_applicability_comparison.csv', 'OOD 출력과 분리')
        rendered.append(display)
        if not is_auto:
            prose_rendered.append(display)
            if not asset:
                prose_lines.append((n, display))
    finish_table()
    if len(title) != 1 or title[0] != first:
        add(0, 'title', title, '첫 줄 # 제목 1개')
    if not headings or '참고문헌' not in headings[-1][1]:
        if all_headings and '참고문헌' in all_headings[-1][1] and all_headings[-1][1].startswith('### '):
            add(all_headings[-1][0], 'references-level', all_headings[-1][1], '## 참고문헌', RULES + ' §3', '### 참고문헌 → ## 참고문헌으로 제목 계층 변경')
        else:
            add(0, 'references', headings[-1] if headings else None, '마지막 ## 참고문헌')
    for key in sorted((CORE | EXTRA) - seen):
        add(0, 'missing-core' if key in CORE else 'academic', key, facts[key].display(), reference(key), '관련 본문·표에 삽입')
    if has_auto_tables:
        for key in sorted((PROSE_CORE & seen) - prose_seen):
            add(0, 'prose-required', key, facts[key].display(), KEY_GUIDE, '자동표 외 본문 산문에 해석과 키 직접 서술')
    for key in sorted(ESSENTIAL - used):
        add(0, 'missing-asset', key, manifest.get(key), ASSETS, '자산 배치')
    if has_auto_tables and 'TAB-1' not in used:
        add(0, 'missing-asset', 'TAB-1', manifest.get('TAB-1'), ASSETS, '04.md 역합성 통합 해석 위치 독립 행에 {{TABLE:TAB-1}} 삽입')
    fig_count = sum(1 for k in used if k.startswith('FIG-'))
    tab_count = sum(1 for k in used if k.startswith('TAB-'))
    standard_7_figs = {'FIG-1', 'FIG-2', 'FIG-3', 'FIG-6', 'FIG-7', 'FIG-8', 'FIG-9'} <= used and not ({'FIG-4', 'FIG-5'} & used)
    for ln, txt in prose_lines:
        for m in re.finditer(r'그림\s*(\d+)', txt):
            num = int(m[1])
            if num < 1 or (fig_count and num > fig_count):
                add(ln, 'figure-number', f'그림 {num}', f'그림 1~그림 {fig_count}', KEY_GUIDE, f'실제 배치 순서(총 {fig_count}개)에 맞게 그림 번호 교정')
            elif standard_7_figs and num in (6, 7) and re.search(r'DS0[3-8]|에피클로로히드린|글리시딜 에터|이소프로필아민|Discovery Studio|S[12]\s*단계', txt) and not re.search(r'녹는점|끓는점|EPI|ASKCOS|온도', txt):
                add(ln, 'figure-number', f'그림 {num}', 'FIG-6=그림 4, FIG-7=그림 5', KEY_GUIDE, '선택 FIG-4·5 미포함 시 Discovery Studio 그림은 그림 4·그림 5')
        for m in re.finditer(r'표\s*(\d+)', txt):
            num = int(m[1])
            if num < 1 or (tab_count and num > tab_count):
                add(ln, 'table-number', f'표 {num}', f'표 1~표 {tab_count}', KEY_GUIDE, f'실제 배치된 표는 총 {tab_count}개 — 누락 표 삽입 또는 번호 교정')
    body = '\n'.join(rendered)
    prose_body = '\n'.join(prose_rendered)
    for topic in TOPICS:
        if topic not in body:
            add(0, 'topic', '누락', topic)
        elif has_auto_tables and topic not in prose_body:
            add(0, 'prose-topic', '자동표에만 존재', topic, RULES + ' §3', '본문 산문에서 직접 설명')
    # An independent final decision guards against any drift in the diagnostic mirror.
    try:
        validate(text, facts)
    except (ValueError, InvalidOperation, KeyError, OSError, IndexError) as exc:
        location = re.match(r'line (\d+):', str(exc))
        add(int(location[1]) if location else 0, 'official', str(exc), 'PASS', 'skill/synthesis-report/scripts/check_numbers.py', '공식 검사 실패·관련 진단 확인')

    by_line_types = {}
    for it in issues:
        by_line_types.setdefault(it['line'], []).append(it['type'])
    for it in issues:
        _enrich_issue(it, raw_lines, origins, by_line_types)
    return issues, review


def _format_review(review, locations, origins=None):
    if not review:
        return '없음'
    if origins:
        grouped = {}
        for n in review:
            orig = origins.get(n)
            if orig and orig.get('source_line'):
                tag = orig['short_name'] + (f" [자동표 {orig['auto_table']}]" if orig.get('auto_table') else '')
                grouped.setdefault(tag, []).append(str(orig['source_line']))
            elif n in locations:
                grouped.setdefault('기타', []).append(locations[n])
        parts = []
        for tag, nums in grouped.items():
            uniq = list(dict.fromkeys(nums))
            parts.append(f'{tag}({len(uniq)}행: ' + ', '.join(uniq) + ')')
        return ' ; '.join(parts)
    return ', '.join(locations[n] for n in review if n in locations)


def output(issues, review, locations, as_json=False, *, origins=None):
    for issue in issues:
        issue['location'] = locations.get(issue['line'], '문서 전체')
    if as_json:
        print(json.dumps(dict(errors=issues, manual_review=review), ensure_ascii=False, indent=2))
        return
    if not issues:
        print('PASS: 0 diagnostics | 수동 숫자 검토:', _format_review(review, locations, origins))
        return
    counts = Counter(item['type'] for item in issues)
    summary = ', '.join(f'{k}={v}' for k, v in counts.items())
    print(f'FAIL: 총 {len(issues)}건 ({summary})')
    for idx, item in enumerate(issues, 1):
        if item.get('source_file') and item.get('source_line'):
            loc_str = f"{item['source_file']}:{item['source_line']}"
            if item.get('merged_line'):
                loc_str += f" (조립행 {item['merged_line']})"
        elif item.get('merged_line'):
            loc_str = f"{item['location']} (조립행 {item['merged_line']})"
        else:
            loc_str = item['location']
        origin_tag = f" | 구분: {item['origin']}" if item.get('origin') else ''
        print(f"[{idx}] {loc_str}{origin_tag} | 유형: {item['type']}")
        if item.get('excerpt'):
            print(f"    원문: {item['excerpt']}")
        print(f"    이유: {item['reason']}")
        guide = f"    규칙: {item['source']}"
        if item.get('example'):
            guide += f" | 예시: {item['example']}"
        elif item.get('action'):
            guide += f" | 조치: {item['action']}"
        print(guide)
    print('수동 숫자 검토:', _format_review(review, locations, origins))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path, help='Markdown or directory with 01.md through 04.md')
    parser.add_argument('--json', action='store_true')
    parser.add_argument('--keys', action='store_true', help='expand {{TABLE:...}} and {{key}} in memory before checking')
    args = parser.parse_args()
    facts = build_facts()
    text, locations, origins, marker_issues = prepare_source(
        args.source, facts, expand_keys=args.keys, expand_tables=args.keys
    )
    issues, review = diagnose(text, facts, origins=origins, marker_issues=marker_issues)
    output(issues, review, locations, args.json, origins=origins)
    raise SystemExit(1 if issues else 0)
