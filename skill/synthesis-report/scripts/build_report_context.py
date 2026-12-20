"""Deterministic, offline evidence view. Default is a read-only freshness check."""
import argparse
import csv
import hashlib
import io
import json
import re
from functools import lru_cache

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
    lines = ['# 실행 자료 색인 · 인용 전 조회 유형과 단계 확인',
             'validation/model_execution_summary.csv · model_name 및 아래 원래 열 이름 기준. raw_evidence_paths는 저장된 실행 근거.',
             '원자료/비식별 실행 사본 > 정제표 > 설명 메모. 표식 값은 required_facts.json 기준. 미등록 수치 직접 입력 금지.']
    for i, model in enumerate(models):
        lines.append('\n## ' + TOOLS[i])
        lines.extend(f'- {field}: {value}' for field, value in model.items())
    lines += ['\n## 원본 우선 · 메모와 대조할 항목',
              '- 선정 트리의 metadata.classification은 아래 aizynth_original_label과 대조한다. Unrecognized는 미분류 값이다. RDKit 자동 검사는 구조·조성·작용기·연속성·입체 중심에 한정한다.',
              '- verified_reaction_class_ko·bond_change_summary_ko는 사전 작성 해설이며 독립 자동 판정이 아니다. 수율 자료의 동명 필드도 같다. 해석은 skill/synthesis-report/references/route-chemistry.md를 참조하고 HCl 방출은 단정하지 않는다.',
              '- SynthEx: skill/synthesis-report/references/synthex.md. 검토 실패는 통신 오류 기록, infeasible은 유지된 최초 경로에 대한 별도 LLM 평가다. 평가와 재고 확장 모두 검토 단계의 경로를 사용했다. 종합은 별도 출력이며 친환경성은 정성 평가다.',
              '- 전략 비교·그림 3: skill/synthesis-report/references/synthex-chemistry.md. 전략 2의 아미노클로로히드린 생성은 내부 확장이다. Analyst의 aziridine 언급과 달리 염소 결합 탄소에 대한 질소의 직접 폐환은 아제티딘 골격에 해당한다(구조 검산).',
              '- 조건·표 2: skill/synthesis-report/references/conditions.md. ASKCOS는 조합별 반응 온도, Parrot은 이번 설정에서 미예측. [EOS]는 물질이 아니며 S1 상위 세 후보의 염기 부재 원인은 미확인. 물–NaH 및 DMF–NaH 위험을 구별한다.',
              '- 수율·표 3: skill/synthesis-report/references/yields.md 및 validation/yield_split_audit.json. HTE 평가 자료는 체크포인트 선택에 쓰였고 AZ 평가 자료는 학습과 같은 입력 문자열이 일부 있다. 적용성 판단은 반응군·조건 정보 중심이며 최대 유사도는 보조 근거다.',
              '\n## 교차 검증 이력 · validation/cross_model_consistency.csv (C04 과거 고정 판정)']
    for record in rows('cross_model_consistency', VALIDATION):
        lines.append('- ' + ' | '.join(f'{k}: {v}' for k, v in record.items()))
    for path, data, fields in [
        (RAW/'step_verification.json', read_json(RAW/'step_verification.json')['steps'],
         'id reaction_smiles atom_balance_product_minus_reactants aizynth_original_label functional_group_checks'),
        (SOURCES['y'], records('y'), 'step_id model raw_diagnostic_output_percent applicable_as_yield'),
        (SOURCES['az'], records('az'), 'candidate_id source_run route_rank_in_run num_steps state_score'),
        (TABLES/'ds_reaction_centers.csv', rows('ds_reaction_centers'), 'mol_id rdkit_index_0based atom_label_file_order ds_element_label'),
        (SOURCES['e'], records('e'), 'mol_id vp_pred_smiles_mmHg_25C vp_pred_cas_mmHg_25C vp_db_exp_slot_mmHg_25C')]:
        lines.append(f'\n## {relative(path)}' + ('#steps' if path.suffix == '.json' else ''))
        lines.append(fields.replace(' ', ' | '))
        lines.extend(' | '.join(str(record[k]) for k in fields.split()) for record in data)
    lines.append('\n## evidence/raw/mopac/mopac_summary.json#molecules[].results')
    for m in read_json(EVIDENCE/'mopac/mopac_summary.json')['molecules']:
        lines.append(m['mol_id'] + ' ' + ' '.join(f'{k}={m["results"][k]}' for k in
                     ('converged_geometry', 'converged_scf', 'job_ended_normally', 'gradient_norm', 'charge_sum')))
    lines += ['- skill/synthesis-report/references/mopac.md: 기하 플래그는 기존 파서 결과. 목표는 원본 L-BFGS Herbert 충족, 나머지는 EF 충족. 중간체 MOPAC O6은 에터, O10은 에폭사이드 산소.',
              '- results/propranolol/raw/mopac/propranolol.out#HERBERTS TEST; results/propranolol/mopac_analysis_addendum.md#수렴',
              '- skill/synthesis-report/references/discovery-studio.md 및 validation/ds_visual_audit.json: 단계별 두 그림은 서로 다른 6개 시점. 전체 구조 비교와 12장 원본은 보충용. 같은 PM7 배좌의 화면상 가림이며 정량 접근성이나 독립 검증이 아님.',
              '- results/propranolol/figures/ds_composite_captions.md#구성 패널; validation/episuite_ui_reference_notes.md',
              '- skill/synthesis-report/references/episuite.md, results/propranolol/notes/episuite_property_analysis.md, validation/episuite_environment_outputs.csv: 예측값·DB 수록값(유추/계산 포함)·직접 실측 미확인·계산값 구분. 보고서 그림 공식 경로는 report-assets/episuite/. FIG-8 녹는점 출처는 UI 출처 기록·차이표·분석 메모와 함께 참조.',
              '- 통합·결론: skill/synthesis-report/references/integrated-conclusion.md, validation/integrated_analysis.md. 아홉 도구 일치·충돌·비독립성 3쌍·이질적 지표 비비교·실험 검증 부재·학술적 의의 및 남은 연구 과제 연결.',
              '- 재현: skill/synthesis-report/scripts/run_*.py (실행 금지), validation/evidence_map.csv#public_copy, validation/harness_environment_survey.md']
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


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true', help='maintainer only: regenerate four derived files')
    args = parser.parse_args()
    outputs = build()
    if args.write:
        CONTEXT.mkdir(exist_ok=True)
        for name, data in outputs.items():
            require((CONTEXT/name).resolve().parent == CONTEXT and not (CONTEXT/name).is_symlink(), name)
            (CONTEXT/name).write_bytes(data)
    verify(outputs)
    print('PASS: 9 tools / 74 core / 424 keys;', sum(map(len, outputs.values())), 'bytes')
