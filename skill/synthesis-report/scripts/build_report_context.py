"""Deterministic, offline evidence view. Default is a read-only freshness check."""
import argparse
import csv
import hashlib
import io
import json
import re
from functools import lru_cache
from pathlib import Path

import check_report_inputs
import yield_evidence
import epi_evidence
from route_labels import check_label_text
from check_numbers import CORE, ESSENTIAL
from report_facts import PROJECT, VALIDATION, RAW, TABLES, EVIDENCE, ROUTE_METRICS, build_facts, read_json, require, rows

CONTEXT = PROJECT / 'report-context'
TOOLS = ('AiZynthFinder', 'SynthEx', 'ASKCOS', 'Parrot', 'Yield-BERT', 'DRFP', 'MOPAC', 'Discovery Studio', 'EPI Suite')
EXTRA = {'az1.exported', 'az2.exported', 'az2.top', 'az1.iterations', 'az2.iterations',
         'yieldbert.test', 'drfp.test', 'ask.S2.2.temp', 'target.epi_mw',
         'yieldbert.train', 'drfp.train', 'yieldbert.controls', 'drfp.controls'}
SOURCES = {
    'pmcalc': EVIDENCE/'mopac/mopac_summary.json',
    'dr': EVIDENCE/'drfp_route_results.json', 'ysplit': yield_evidence.AUDIT,
    'mol': TABLES/'episuite_input_molecules.csv', 'a1': RAW/'aizynth_plain_summary.json',
    'a2': RAW/'aizynth_extended_summary.json', 'az': TABLES/'aizynth_multistep_candidates.csv',
    'sx': TABLES/'synthex_routes_summary.csv', 'review': RAW/'synthex_run/reviewed_routes.json',
    'calls': EVIDENCE/'synthex_execution_metadata.json', 'c': TABLES/'conditions_top3_comparison.csv',
    'y': TABLES/'yield_applicability_comparison.csv', 'yb': EVIDENCE/'yieldbert_route_results.json',
    'rf': EVIDENCE/'drfp_heldout_metrics.json', 'pm': TABLES/'mopac_quantum_summary.csv',
    'q': TABLES/'mopac_atomic_charges.csv', 'ds': TABLES/'ds_image_verification.csv',
    'e': TABLES/'episuite_property_comparison.csv', 'err': TABLES/'episuite_prediction_errors.csv',
    'env': VALIDATION/'episuite_environment_outputs.csv',
    'route': RAW/'aizynth_selected_route.json',
    'forward': RAW/'route_reactions.json', 'metrics': ROUTE_METRICS,
    'analyses': RAW/'synthex_run/analyses.json', 'sxrun': EVIDENCE/'synthex_run/manifest.json',
}


@lru_cache(None)
def records(alias):
    return rows(SOURCES[alias].stem, SOURCES[alias].parent)


def cell(alias, field, **filters):
    hits = [i for i, r in enumerate(records(alias), 1) if all(r[k].startswith(v) if k == 'model'
            else r[k] == v for k, v in filters.items())]
    require(len(hits) == 1 and field in records(alias)[0], f'{alias} {filters}: {field}')
    return f'{alias}:{hits[0]}:{field}'


def locator(key):
    """CSV record numbers exclude the header. JSON array indices start at zero."""
    group, *parts = key.split('.')
    field = parts[-1]
    if group == 'cand':
        column = dict(position='route_rank_in_run',steps='num_steps',score='state_score')[field]
        return f'az:{parts[0]}:{column}'
    if group == 'az2' and field in ('top_ties', 'selected_ties'):
        return 'metrics:run2.' + field
    if group == 'ae':
        return 'metrics:formal_ae_percent.' + field
    if group == 'target':
        if field == 'epi_mw':
            return cell('e', 'mw_g_mol', mol_id='propranolol')
        return cell('mol', dict(name='name_ko', cas='cas_ref_neutral', smiles='smiles_input',
                                formula='formula', mw='mw_g_mol')[field], mol_id='propranolol')
    if group in ('az1', 'az2'):
        return 'a' + group[-1] + ':' + dict(iterations='statistics.profiling.iterations',
            routes='statistics.number_of_routes', solved='statistics.number_of_solved_routes',
            exported='exported_route_count', multistep='exported_multistep_solved_count',
            top='statistics.top_score', seconds='statistics.search_time')[field]
    if group == 'az':
        if field in ('stock_weight', 'depth_weight', 'depth_center'):
            return 'metrics:scorer.' + field
        if field == 'policy':
            return f'forward:steps.{int(parts[0][1:]) - 1}.policy_probability'
        if field == 'score':
            return 'route:scores.state score'
        selected = next(r['candidate_id'] for r in records('az') if '추천' in r['candidate_id'])
        return cell('az', dict(rank='route_rank_in_run', steps='num_steps')[field], candidate_id=selected)
    if group == 'sx':
        return dict(calls='calls:actual_llm_calls_attempted', ok_calls='sxrun:llm_usage.calls',
                    limit='calls:max_llm_calls_hard_cap', seconds='calls:elapsed_seconds',
                    strategies='calls:bounded_config.agents.strategy_count')[field]
    if group in ('sx1', 'sx2'):
        if field in ('feasibility','green'):
            return f'analyses:{int(group[-1])-1}.details.route_score.{field}'
        if field == 'error_call':
            return 'calls:llm_call_logs.9.call_index'
        if field == 'http':
            return 'review:1.failure.message'
        return cell('sx', dict(status='review_status', verdict='analyst_verdict', rating='analyst_overall_score_10',
                    steps='strategic_steps', expanded='stitched_total_steps_zinc')[field], strategy_index=group[-1])
    if group in ('ask', 'par'):
        return cell('c', dict(temp='temperature_C', kelvin='temperature_K', agents='added_components_raw_smiles',
                    names='added_components_ko', score='model_score')[field], forward_step=parts[0][-1],
                    rank=parts[1], model='ASKCOS' if group == 'ask' else 'Parrot')
    if group in ('yieldbert', 'drfp'):
        if field in ('tanimoto','spread'):
            column = dict(tanimoto='max_training_tanimoto_similarity',spread='tree_prediction_std_pp')[field]
            return f'dr:route_step_results.{int(parts[0][1:])-1}.{column}'
        if field == 'controls':
            return 'ysplit:'+('hte' if group=='yieldbert' else 'az')+'.controls'
        if field in ('bits','trees','shared','control_max_error'):
            return dict(bits='rf:fingerprint_config.n_folded_length',trees='rf:regressor.n_estimators',
                        shared='ysplit:az.shared_unique_inputs',
                        control_max_error='yb:reexecuted_in_domain_controls_same_substrate.2.absolute_error_pp')[field]
        if field == 'train':
            return 'rf:train_samples' if group=='drfp' else 'yb:existing_class_heldout_metrics.train_samples'
        if field == 'diagnostic':
            return cell('y', 'raw_diagnostic_output_percent', step_id=parts[0],
                        model='Yield-BERT' if group == 'yieldbert' else 'DRFP')
        if field == 'test' and group == 'drfp':
            return 'rf:test_samples'
        base = 'yb:existing_class_heldout_metrics.' if group == 'yieldbert' else 'rf:reexecuted_heldout_metrics.'
        return base + dict(r2='test_r2', mae='test_mae_pp', test='test_samples')[field]
    if group == 'pm':
        if field == 'conformers':
            return 'pmcalc:molecules.0.rdkit_3d_init.num_conformers_generated'
        if field == 'gradient':
            return cell('pm','gradient_norm',mol_id=parts[0])
        atom = re.fullmatch(r'([A-Z][a-z]?)(\d+)', field)
        if atom:
            return cell('q', 'net_atomic_charge_e', mol_id=parts[0], element=atom[1], atom_no=atom[2])
        return cell('pm', dict(hof='heat_of_formation_kcal_mol', hof_kj='heat_of_formation_kj_mol',
                    homo='homo_ev', lumo='lumo_ev', gap='homo_lumo_gap_ev', dipole='dipole_debye')[field], mol_id=parts[0])
    if group == 'ds':
        return 'ds:count:shot_id' if field == 'count' else cell('ds', 'actual_display_style', shot_id=field)
    if len(parts) == 2:
        mid, prop = parts
        return cell('env', epi_evidence.FIELDS[prop][0], mol_id=mid, query_mode='cas')
    mid, prop, mode = parts
    if mode in ('error', 'abs'):
        return cell('err', 'abs_error' if mode == 'abs' else 'signed_error_pred_minus_db', mol_id=mid,
                    property=dict(mp='Melting Point (MP)', bp='Boiling Point (BP)', logkow='Log Kow')[prop])
    suffix = '_C' if prop in ('mp', 'bp') else '' if prop == 'logkow' else '_mg_L'
    return cell('e', prop + ('_db_exp_slot' if mode == 'db' else '_pred_' + mode) + suffix, mol_id=mid)


def relative(p):
    return p.relative_to(PROJECT).as_posix()


def reference(key):
    alias, address = locator(key).split(':', 1)
    return relative(SOURCES[alias]) + '#' + address


def brief(models):
    lines = ['# 저장 실행과 비교 자료',
             '출처: validation/model_execution_summary.csv. raw_evidence_paths는 실행별 근거 경로다.']
    for i, model in enumerate(models):
        lines.append('\n## ' + TOOLS[i])
        lines.extend(f'- {field}: {value}' for field, value in model.items())
    # Use the same rows as the detailed results, not historical audit prose.
    lines += ['\n## 반응별 근거',
              'Unrecognized는 미분류다. 결합 변화와 반응명은 구조 기반 해석이다.',
              '조건 추천과 수율 추론의 공통 입력은 정방향 반응식이다. 수율 입력에는 추천 조건이 없다.']
    for path, data, fields in [
        (RAW/'step_verification.json', read_json(RAW/'step_verification.json')['steps'],
         'id reaction_smiles atom_balance_product_minus_reactants aizynth_original_label functional_group_checks'),
        (SOURCES['y'], records('y'), 'step_id model raw_diagnostic_output_percent applicable_as_yield'),
        (SOURCES['az'], records('az'), 'candidate_id source_run route_rank_in_run num_steps state_score'),
        (SOURCES['sx'], records('sx'), 'strategy_index strategic_steps stitched_total_steps_zinc review_status analyst_verdict'),
        (SOURCES['c'], records('c'), 'step_id model rank added_components_ko temperature_C'),
        (SOURCES['e'], records('e'), 'name_ko mp_pred_cas_C mp_db_exp_slot_C bp_pred_cas_C bp_db_exp_slot_C')]:
        lines.append(f'\n## {relative(path)}' + ('#steps' if path.suffix == '.json' else ''))
        lines.append(fields.replace(' ', ' | '))
        lines.extend(' | '.join(str(record[k]) for k in fields.split()) for record in data)
    lines += ['\n## 기하 최적화와 원자 대응',
              '다섯 물질 모두 SCF 수렴·정상 종료. 네 물질은 Eigenvector Following(EF), 프로프라놀롤은 L-BFGS Herbert 기준을 충족했다. 기존 파서가 후자의 종료 문구를 누락했다.',
              '출처: results/propranolol/raw/mopac/propranolol.out, results/propranolol/tables/ds_reaction_centers.csv. 시각화와 전자 특성은 같은 PM7 좌표에 근거한다.']
    text = '\n'.join(lines) + '\n'
    check_label_text(text, 'evidence_brief.md')
    return text


def compact(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(',', ':'))


def build():
    records.cache_clear()
    check_report_inputs.main()
    facts = build_facts()
    require(len(CORE) == 74 and len(facts) == 424 and CORE | EXTRA <= facts.keys(), 'catalog drift')
    models = rows('model_execution_summary', VALIDATION)
    for name, record in zip(TOOLS, models, strict=True):
        require(name in record['model_name'] and all(v and v.strip() for v in record.values()), name)
    label = read_json(RAW/'aizynth_selected_route.json')['children'][0]['metadata']['classification']
    require(label == read_json(RAW/'step_verification.json')['steps'][1]['aizynth_original_label'] == '0.0 Unrecognized', 'S2 classification changed; review source note')
    require('HERBERTS TEST WAS SATISFIED IN BFGS' in (RAW/'mopac/propranolol.out').read_text('utf8',errors='replace'), 'Herbert evidence')
    paths = {name: relative(path) for name, path in SOURCES.items()}
    # One record per line for bounded lookup; no second copy of the core values.
    lines = ['{"sources":' + compact(paths) + ',',
             '"columns":["display","source:record(1-based):column or source:json.path(0-based)","core"],',
             '"facts":{']
    lines.append(',\n'.join(compact(k) + ':' + compact([facts[k].display(), locator(k), int(k in CORE)])
                             for k in sorted(facts, key=lambda k: (k not in CORE, k))))
    lines.append('}}')
    assets = rows('report_asset_manifest', VALIDATION)
    stream = io.StringIO()
    writer = csv.writer(stream, lineterminator='\n')
    cols = ['asset_id', 'file_path', 'related_model', 'source_provenance']
    writer.writerow(['required', *cols])
    for row in assets:
        writer.writerow([int(row['asset_id'] in ESSENTIAL), *(row[k] for k in cols)])
    outputs = {'required_facts.json':'\n'.join(lines) + '\n', 'evidence_brief.md':brief(models),
               'asset_index.csv':stream.getvalue()}
    coverage = dict(schema=1, author='solar-pro4', tools=TOOLS, model_source='validation/model_execution_summary.csv',
                    model_fields=list(models[0]), assets_source='validation/report_asset_manifest.csv',
                    essential=sorted(ESSENTIAL), core=sorted(CORE), academic_extra=sorted(EXTRA), catalog=len(facts),
                    parts=['배경·방법·역합성','조건·수율','PM7·입체·물성','통합·한계·결론·재현성·참고문헌'],
                    sha256={name:hashlib.sha256(text.encode()).hexdigest() for name, text in outputs.items()})
    outputs['coverage.json'] = json.dumps(coverage, ensure_ascii=False, indent=2) + '\n'
    return {name: text.encode() for name, text in outputs.items()}


def verify(outputs):
    bad = [name for name, data in outputs.items() if not (CONTEXT/name).is_file() or (CONTEXT/name).read_bytes() != data]
    require(not bad, 'missing/stale context: ' + ', '.join(bad))


SKILL_ROOT = PROJECT / 'skill/synthesis-report'
AUTO_RECORD_HEADER = '## 자동 실행 기록 (스크립트 자동 갱신)'


def _rel_display(path):
    p = Path(path)
    try:
        return p.resolve().relative_to(PROJECT.resolve()).as_posix()
    except ValueError:
        return str(p)


def detect_skill_integrity():
    """Inspect active SKILL.md version and verify SHA-256 against matching frozen manifest if present."""
    skill_md = SKILL_ROOT / 'SKILL.md'
    version = 'unknown'
    if skill_md.is_file():
        first_head = next((ln.strip() for ln in skill_md.read_text('utf-8-sig').splitlines() if ln.strip().startswith('# ')), '')
        m = re.search(r'\|\s*(v[0-9A-Za-z._-]+)\b', first_head)
        if m:
            version = m.group(1)

    active_files = {}
    for fp in sorted(SKILL_ROOT.rglob('*')):
        if fp.is_file() and '__pycache__' not in fp.parts and fp.suffix != '.pyc':
            rel = fp.relative_to(PROJECT).as_posix()
            active_files[rel] = hashlib.sha256(fp.read_bytes()).hexdigest()

    frozen_name = f'skill-frozen-{version}'
    manifest_path = PROJECT / 'review-local' / frozen_name / 'skill_sha256_manifest.json'
    if manifest_path.is_file():
        data = json.loads(manifest_path.read_text('utf-8-sig'))
        entries = data.get('files', [])
        expected = {item['path'].replace('\\', '/'): item['sha256'].lower() for item in entries}
        matched = sum(1 for p, h in expected.items() if active_files.get(p, '').lower() == h)
        mismatched = sorted(p for p, h in expected.items() if active_files.get(p, '').lower() != h)
        extra = sorted(set(active_files) - set(expected))
        total = len(expected)
        if matched == total and not extra:
            status = f'{frozen_name} 기준 {matched}/{total} 파일 SHA-256 일치'
        else:
            status = f'{frozen_name} 기준 {matched}/{total} 일치 (불일치 {len(mismatched)}건, 추가 {len(extra)}건)'
        return dict(
            version=version,
            frozen_name=frozen_name,
            manifest_exists=True,
            total_files=total,
            matched_files=matched,
            mismatched_files=mismatched,
            extra_files=extra,
            status=status,
        )

    skill_md_hash = active_files.get('skill/synthesis-report/SKILL.md', '')[:16]
    return dict(
        version=version,
        frozen_name=frozen_name,
        manifest_exists=False,
        total_files=len(active_files),
        matched_files=None,
        mismatched_files=[],
        extra_files=[],
        status=f'{frozen_name} 동결 manifest 미존재 (활성 {len(active_files)}개 파일, SKILL.md SHA-256 앞 16자: {skill_md_hash})',
    )


def hash_sections(source_path):
    """Compute a deterministic SHA-256 digest of sections/01.md~04.md or a single draft file."""
    p = Path(source_path)
    files = [p / f'{i:02}.md' for i in range(1, 5)] if p.is_dir() else [p]
    digest = hashlib.sha256()
    for fp in files:
        if not fp.is_file():
            return None
        digest.update(fp.name.encode('utf-8'))
        digest.update(b'\0')
        digest.update(fp.read_bytes())
        digest.update(b'\0')
    return digest.hexdigest()


def update_progress_record(out_dir, updates=None, *, sections_source=None, count_validation_run=False):
    """Persist truthful, script-verified execution telemetry into <out_dir>/progress.md and .run_state.json."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    state_path = out / '.run_state.json'
    state = {}
    if state_path.is_file():
        try:
            state = json.loads(state_path.read_text('utf-8'))
        except (ValueError, OSError):
            state = {}

    integrity = detect_skill_integrity()
    state.setdefault('out_dir', _rel_display(out))
    state.setdefault('academic_validation_status', 'PENDING (미실행)')
    state.setdefault('residual_errors', '미실행')
    state.setdefault('self_fix_count', 0)
    state.setdefault('validation_runs', 0)
    state.setdefault('last_sections_sha256', None)
    state.setdefault('markdown_created', '아니오')
    state.setdefault('docx_created', '아니오')
    state.setdefault('pdf_created', '아니오')
    state.setdefault('pdf_pages', '미생성')

    state['active_skill_version'] = integrity['version']
    state['skill_sha256_status'] = integrity['status']
    state['out_dir'] = _rel_display(out)

    if count_validation_run and sections_source is not None:
        sec_hash = hash_sections(sections_source)
        prev_runs = int(state.get('validation_runs', 0))
        prev_hash = state.get('last_sections_sha256')
        if prev_runs >= 1 and sec_hash and prev_hash and sec_hash != prev_hash:
            state['self_fix_count'] = int(state.get('self_fix_count', 0)) + 1
        state['validation_runs'] = prev_runs + 1
        if sec_hash:
            state['last_sections_sha256'] = sec_hash

    if updates:
        for k, v in updates.items():
            if v is not None:
                state[k] = v

    state_path.write_text(json.dumps(state, ensure_ascii=False, indent=2) + '\n', encoding='utf-8', newline='\n')

    block = [
        AUTO_RECORD_HEADER,
        '',
        f"- 활성 Skill 버전: `{state['active_skill_version']}`",
        f"- Skill SHA-256 검증 결과: {state['skill_sha256_status']}",
        f"- 출력 경로: `{state['out_dir']}`",
        f"- 자동 검증 상태: {state['academic_validation_status']}",
        f"- 잔여 오류 건수: {state['residual_errors']}",
        f"- 실제 자체 수정 횟수: {state['self_fix_count']}회",
        f"- Markdown 생성 여부: {state['markdown_created']}",
        f"- DOCX 생성 여부: {state['docx_created']}",
        f"- PDF 생성 여부: {state['pdf_created']}",
        f"- 실제 PDF 페이지 수: {state['pdf_pages']}",
        '',
    ]
    progress_path = out / 'progress.md'
    if progress_path.is_file():
        existing = progress_path.read_text('utf-8-sig')
        if AUTO_RECORD_HEADER in existing:
            prefix = existing.split(AUTO_RECORD_HEADER)[0].rstrip()
        else:
            prefix = existing.rstrip()
        prefix = re.sub(r'^fix_count:\s*\d+$', f"fix_count: {state['self_fix_count']}", prefix, flags=re.M)
        text = (prefix + '\n\n' if prefix else '') + '\n'.join(block)
    else:
        header = [
            f"# 진행 기록 — {state['out_dir']}",
            '',
            f"out_dir: {state['out_dir']}",
            'model: solar-pro4',
            f"fix_count: {state['self_fix_count']}",
            '',
        ]
        text = '\n'.join(header + block)
    progress_path.write_text(text, encoding='utf-8', newline='\n')
    return state


def next_solar_run(report_dir=None):
    """Return next unused report/solar-NN path strictly as max(existing NN) + 1 (never filling gaps)."""
    base = Path(report_dir) if report_dir is not None else (PROJECT / 'report')
    max_num = 0
    if base.is_dir():
        for entry in base.iterdir():
            if entry.is_dir():
                m = re.fullmatch(r'solar-(\d+)', entry.name)
                if m:
                    max_num = max(max_num, int(m.group(1)))
    return base / f'solar-{max_num + 1:02d}'


def init_solar_run(report_dir=None):
    """Allocate a brand-new report/solar-NN directory with sections/ and starter progress.md. Never overwrites."""
    target = next_solar_run(report_dir)
    if target.exists() or target.is_symlink():
        raise ValueError(f'refusing to reuse or overwrite existing output folder: {target}')
    sections = target / 'sections'
    sections.mkdir(parents=True, exist_ok=False)
    rel = _rel_display(target)
    starter = (
        f'# 진행 기록 — {rel}\n\n'
        f'out_dir: {rel}\n'
        'revision: 0\n'
        'model: solar-pro4\n'
        'status: initialized\n'
        'fix_count: 0\n'
        'next: sections/01.md~04.md 작성\n'
    )
    with (target / 'progress.md').open('x', encoding='utf-8', newline='\n') as stream:
        stream.write(starter)
    update_progress_record(target)
    return target


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true', help='maintainer only: regenerate four derived files')
    parser.add_argument('--next-run', action='store_true', help='print the next unused report/solar-NN output path without creating it')
    parser.add_argument('--init-run', action='store_true', help='verify inputs, create the next unused report/solar-NN/sections and starter progress.md, and print NEXT_OUT_DIR')
    args = parser.parse_args()
    outputs = build()
    if args.write:
        CONTEXT.mkdir(exist_ok=True)
        for name, data in outputs.items():
            require((CONTEXT/name).resolve().parent == CONTEXT and not (CONTEXT/name).is_symlink(), name)
            (CONTEXT/name).write_bytes(data)
    verify(outputs)
    print('PASS: 9 tools / 74 core / 424 keys;', sum(map(len, outputs.values())), 'bytes')
    if args.next_run:
        nxt = next_solar_run()
        print('NEXT_OUT_DIR=' + nxt.relative_to(PROJECT).as_posix())
    elif args.init_run:
        created = init_solar_run()
        print('NEXT_OUT_DIR=' + created.relative_to(PROJECT).as_posix())
