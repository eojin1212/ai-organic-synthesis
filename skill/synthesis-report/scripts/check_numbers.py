"""Validate source-bound Markdown. No model calls or writes. See SKILL.md."""
import argparse
import re
from decimal import InvalidOperation
from pathlib import Path

from report_facts import PROJECT, VALIDATION, build_facts, require, rows

MARK = re.compile(r'\{\{([A-Za-z0-9_.]+)=([^{}\n]+)\}\}')
ASSET = re.compile(r'(!?)\[((?:FIG-|TAB-|SUP-F)\d+) ([^\]\n]+)\]\(([^()\n]+)\)')
CORE = set('''target.name target.cas target.smiles target.formula target.mw
az1.routes az1.solved az2.routes az2.solved az.rank az.steps az.score
sx1.status sx1.rating sx2.status sx2.http sx2.rating
yieldbert.r2 yieldbert.mae drfp.r2 drfp.mae
ds.count ds.DS02 ds.DS10 pm.1_naphthol.O1 pm.isopropylamine.N4
epi.isopropylamine.bp.cas epi.isopropylamine.bp.db epi.isopropylamine.bp.abs
epi.propranolol.mp.cas epi.propranolol.logkow.cas epi.propranolol.wskow.smiles epi.propranolol.wskow.cas'''.split())
CORE.update(f'{model}.S{n}.diagnostic' for model in ('yieldbert','drfp') for n in (1,2))
CORE.update(f'{model}.S{n}.1.{field}' for model in ('ask','par') for n in (1,2) for field in ('temp','agents','score'))
CORE.update(f'pm.{mid}.{field}' for mid in ('propranolol','1_naphthol','1_naphthyl_glycidyl_ether','epichlorohydrin','isopropylamine')
            for field in ('hof','homo','lumo','gap','dipole'))
ESSENTIAL = set('FIG-1 FIG-2 FIG-3 FIG-6 FIG-7 FIG-8 FIG-9 TAB-3 TAB-4 TAB-5 TAB-6'.split())


def claims(line, facts, seen):
    def match(m):
        key, value = m.groups()
        require(key in facts, 'unknown key ' + key)
        require(facts[key].matches(value), f'{key}: expected {facts[key].display()} (check units/rounding)')
        seen.add(key)
        return value

    result = MARK.sub(match, line)
    rest = MARK.sub(' ', line)
    require('{{' not in rest and '}}' not in rest, 'broken fact marker')
    # Non-result integers, benign discourse counts (6단계, 2단계, 10점 척도, 2위, 상온 25 °C) and 3-part software versions require manual review only.
    rest = re.sub(
        r'https?://\S+|\b(?:FIG-|TAB-|SUP-F)\d+|'
        r'(?<![A-Za-z0-9_.])v?\d+\.\d+\.\d+(?![A-Za-z0-9_]|\.\d|\s*(?:%p?|°[CFK]|eV|mg/L|g/mol|kcal/mol|kJ/mol|/10))|'
        r'\b[A-Za-z]+\d+\b|'
        r'(?<![\w.,])(?:[1-6]\s*(?:단계|종|개|건|회|층|가지)|[1-3]\s*(?:위|순위)|전략\s*[12]|10\s*점(?=\s*(?:척도|만점|점수)))|'
        r'(?<![\w.,])(?:섭씨\s*)?25\s*°C',
        '',
        rest,
    )
    require(not re.search(r'(?<![\w.,])\d+(?:,\d{3})*\s*(?:건|개|장|회|종|경로|위|단계|점|초|시간)', rest),
            'unmarked count: bind to a source or use a label like S1')
    require(not re.search(r'(?<![\w.,])\d+(?:,\d{3})*[.]\d+|\d+(?:,\d{3})*\s*(?:%|°C|eV|mg/L|g/mol|kcal/mol|kJ/mol|/10)|HTTP\s*\d+|\d+-\d+-\d+', rest),
            'unmarked measurement/identifier: use {{key=value}}')
    return result


def validate(text, facts, *, sample=False):
    manifest = {a['asset_id']:a['file_path'] for a in rows('report_asset_manifest',VALIDATION)}
    seen, used, output, review = set(), set(), [], []
    pending = False
    widths = []
    in_table = False
    for num, raw in enumerate(text.splitlines(),1):
        line = raw.strip()
        if not line:
            in_table = False
            continue
        try:
            asset = ASSET.fullmatch(line)
            if pending:
                require(line.startswith('|'), 'missing table after caption')
                pending, in_table = False, True
            if asset:
                bang, key, caption, name = asset.groups()
                require(key in manifest and name == manifest[key] and key not in used, 'wrong/duplicate asset ' + key)
                path = (PROJECT/name).resolve()
                require(path.is_relative_to(PROJECT) and path.is_file() and path.stat().st_size, 'missing ' + key)
                require((bang, path.suffix) in [('!', '.png'), ('', '.csv')], 'asset format ' + key)
                used.add(key)
                pending, in_table = not bang, False
                output.append(f'{bang}[{key} {claims(caption, facts, seen)}]({name})')
                continue
            require('](' not in line and '![' not in line and '<!--' not in line, 'unsupported link or hidden text')
            if line.startswith('|'):
                require(in_table and line.endswith('|'), 'table needs a registered caption / closing pipe')
                cells = [cell.strip() for cell in line[1:-1].split('|')]
                width = len(cells)
                require(2 <= width <= 7, 'table needs 2–7 columns')
                if not widths or widths[-1][0] != len(output):
                    widths.append([len(output),width,0])
                current = widths[-1]
                require(current[1] == width, 'inconsistent column count')
                if current[2] == 1:
                    require(all(re.fullmatch(':?-{3,}:?', c) for c in cells), 'invalid Markdown divider')
                current[0] += 1
                current[2] += 1
            else:
                in_table = False
            if re.search(r'\d',MARK.sub('',line)):
                review.append(num)
            output.append(claims(line,facts,seen))
        except ValueError as exc:
            raise ValueError(f'line {num}: {exc}') from exc
    require(not pending,'missing table')
    require(all(x[2] >= 3 for x in widths), 'table missing data rows')
    require(sum(line.startswith('# ') for line in output)==1 and output[0].startswith('# '),'one title required')
    if not sample:
        require(CORE <= seen,'missing facts: ' + ', '.join(sorted(CORE-seen)))
        require(ESSENTIAL <= used,'missing assets: ' + ', '.join(sorted(ESSENTIAL-used)))
        body = '\n'.join(output)
        for name in ('자유염기','AiZynthFinder','SynthEx','ASKCOS','Parrot','Yield-BERT','DRFP','MOPAC','Discovery Studio','EPI Suite','OOD','진단','적용 불가','단일','정성','DB','참고문헌','Solar Pro 4'):
            require(name in body,'required topic: ' + name)
        require(not re.search(r'(?:전체|총|종합)\s*(?:합성\s*)?수율[^\n|%]{0,18}\d+(?:\.\d+)?\s*%',body), 'possible overall yield')
    return output, seen, used, review


def bound_provenance_path(md_path):
    """Return the sidecar source-bound Markdown path paired with an assembled report.md."""
    p = Path(md_path)
    return p.with_name('.' + p.stem + '_bound.md')


def render_verified_text(bound_text, facts, *, blocked_keys_by_line=None):
    """Substitute only verified, context-clean {{key=value}} markers with their display values.

    Unknown keys, mismatched values, unresolved {{key}} markers, and keys flagged with context/value
    conflicts on that line remain untouched so unverified claims are never disguised as verified text.
    """
    blocked = blocked_keys_by_line or set()
    rendered_lines = []
    for line_no, raw_line in enumerate(bound_text.splitlines(), 1):
        def _sub(match):
            key, val = match.groups()
            if (line_no, key) in blocked or key not in facts:
                return match.group(0)
            try:
                if facts[key].matches(val):
                    return val
            except InvalidOperation:
                pass
            return match.group(0)
        rendered_lines.append(MARK.sub(_sub, raw_line))
    trailing = '\n' if bound_text.endswith('\n') else ''
    return '\n'.join(rendered_lines) + trailing


def validate_file(md_path, facts, *, sample=False):
    """Validate a Markdown file strictly, supporting clean assembled reports via paired provenance."""
    path = Path(md_path)
    raw_text = path.read_text('utf-8-sig')
    if MARK.search(raw_text):
        return validate(raw_text, facts, sample=sample)
    bound_path = bound_provenance_path(path)
    if bound_path.is_file():
        bound_text = bound_path.read_text('utf-8-sig')
        result = validate(bound_text, facts, sample=sample)
        expected_rendered = render_verified_text(bound_text, facts).replace('\r\n', '\n').rstrip('\n')
        actual_rendered = raw_text.replace('\r\n', '\n').rstrip('\n')
        require(
            actual_rendered == expected_rendered,
            'rendered Markdown does not match source-bound provenance; re-run resolve_fact_keys.py',
        )
        return result
    return validate(raw_text, facts, sample=sample)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('markdown',type=Path,nargs='?')
    parser.add_argument('--catalog',choices=['core','all'])
    args = parser.parse_args()
    facts = build_facts()
    require(CORE <= facts.keys(), 'catalog missing required sources')
    if args.catalog:
        for key in sorted(CORE if args.catalog=='core' else facts):
            print('{{'+key+'='+facts[key].display()+'}}')
        return
    if not args.markdown:
        parser.error('specify a Markdown file or --catalog core/all')
    _, seen, used, review = validate_file(args.markdown, facts)
    print(f'PASS: {len(seen)} distinct marked facts, {len(used)} assets. Reading and context check still required.')
    print('Manual review (digits outside markers), lines:',review)


if __name__ == '__main__':
    try:
        main()
    except (ValueError,OSError,KeyError,IndexError,StopIteration,InvalidOperation) as exc:
        raise SystemExit(f'FAIL: {type(exc).__name__}: {exc}') from None
