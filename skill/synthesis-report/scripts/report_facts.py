"""Read saved evidence only; never invoke chemistry or network clients."""
import csv
import io
import json
import re
from collections import Counter
from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP

from project_paths import PROJECT
import synthex_evidence
import condition_evidence
import yield_evidence
import mopac_evidence
import ds_evidence
import epi_evidence

RES = PROJECT / 'results/propranolol'
RAW = RES / 'raw'
EVIDENCE = PROJECT / 'evidence/raw'
TABLES = RES / 'tables'
VALIDATION = PROJECT / 'validation'
ROUTE_METRICS = PROJECT / 'skill/synthesis-report/references/route-metrics.json'


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_json(path):
    return json.loads(path.read_text('utf-8-sig'), parse_float=Decimal)


def rows(name, directory=TABLES):
    with (directory / (name + '.csv')).open(encoding='utf-8-sig', newline='') as stream:
        return list(csv.DictReader(stream))


@dataclass(frozen=True)
class Fact:
    value: str
    unit: str = ''
    places: tuple | None = None
    sci: bool = False

    def display(self, digits=None):
        if self.places is None:
            return self.value
        digits = self.places[1] if digits is None else digits
        if self.sci:
            val = Decimal(self.value)
            if val != 0 and abs(val) < Decimal('0.01'):
                return f'{val:.{digits}e} {self.unit}'.strip()
            number = val.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
            return f'{number:.2f} {self.unit}'.strip()
        number = Decimal(self.value).quantize(Decimal(1).scaleb(-digits), rounding=ROUND_HALF_UP)
        return f'{number:.{digits}f} {self.unit}'.strip()

    def matches(self, text):
        if self.places is None:
            return text == self.value
        if self.sci:
            return text.replace('−', '-') == self.display()
        match = re.fullmatch(r'(-?[0-9]+)(?:\.([0-9]+))?(?: (.+))?', text.replace('−', '-'))
        if not match or (match[3] or '') != self.unit:
            return False
        digits = len(match[2] or '')
        return self.places[0] <= digits <= self.places[1] and self.display(digits) == text.replace('−', '-')


def close(actual, expected, places, key):
    require(abs(Decimal(str(actual)) - Decimal(str(expected))) <= Decimal('0.5').scaleb(-places),
            f'inconsistent evidence: {key}')


def route_leaves(node, depth=0):
    """Count only reaction edges in the alternating molecule/reaction tree."""
    if not node.get('children'):
        yield depth, node['in_stock']
    for reaction in node.get('children', []):
        for precursor in reaction['children']:
            yield from route_leaves(precursor, depth + 1)


def check_route_scores(add, routes, selected_score, metrics):
    config = metrics['scorer']
    version = read_json(EVIDENCE / 'aizynth_execution_metadata.json')['versions']['aizynthfinder']
    require(version == config['version'] == '4.4.1', 'review AiZynthFinder scorer version')
    stock, depth, center = (config[k] for k in ('stock_weight', 'depth_weight', 'depth_center'))
    require(stock + depth == 1 and stock > 0 and depth > 0, 'state score weights')
    summary = read_json(RAW / 'aizynth_extended_summary.json')
    scores = []
    for tree, row in zip(routes, summary['route_summaries'], strict=True):
        leaves = list(route_leaves(tree))
        fraction = Decimal(sum(flag for _, flag in leaves)) / len(leaves)
        longest = max(d for d, _ in leaves)
        computed = stock * fraction + depth / (1 + Decimal(longest - center).exp())
        score = tree['scores']['state score']
        close(computed, score, 14, 'Run 2 state score')
        require(score == row['state_score'], 'Run 2 summary score')
        scores.append(score)
    require(len(scores) == summary['exported_route_count'] and max(scores) == summary['statistics']['top_score'],
            'Run 2 saved scores')
    add('az.stock_weight', stock, '', (2, 2))
    add('az.depth_weight', depth, '', (2, 2))
    add('az.depth_center', center)
    for field, value in [('top_ties', max(scores)), ('selected_ties', selected_score)]:
        count = scores.count(value)  # compare before display rounding, include the reference route
        require(count == metrics['run2'][field], field)
        add('az2.' + field, count)


def formula_atoms(formula):
    # Flat, neutral formulas in the saved route, including implicit hydrogens.
    require(re.fullmatch(r'(?:[A-Z][a-z]?[0-9]*)+', formula), 'unsupported formula: ' + formula)
    atoms = Counter()
    for element, count in re.findall(r'([A-Z][a-z]?)([0-9]*)', formula):
        atoms[element] += int(count or 1)
    return atoms


def check_step_metrics(add, chosen, route, metrics):
    verification = read_json(RAW / 'step_verification.json')
    steps, continuity = verification['steps'], verification['continuity']
    intermediate = steps[0]['product']['smiles_canonical']
    require(continuity['step1_product_matches_step2_reactant'] and continuity['step2_product_matches_target']
            and intermediate == continuity['step1_product_canonical']
            and intermediate in [r['smiles_canonical'] for r in steps[1]['reactants']]
            and steps[1]['product']['smiles_canonical'] == continuity['target_canonical']
            and chosen['smiles'] == route['target_smiles'] == steps[1]['product']['smiles_input'],
            'selected route continuity')
    molecules = {row['smiles_input']: row for row in rows('episuite_input_molecules')}
    # The selected linear tree runs from target to precursors, opposite to forward steps.
    last = chosen['children'][0]
    first = next(m for m in last['children'] if m.get('children'))['children'][0]
    for i, (step, record, reaction) in enumerate(zip(route['steps'], steps, (first, last), strict=True), 1):
        stage = f'S{i}'
        meta = reaction['metadata']
        require(step['id'] == record['id'] == stage and step['forward_step'] == record['forward_step'] == i
                and step['reaction_smiles'] == record['reaction_smiles'] == '.'.join(step['reactants']) + '>>' + step['product']
                and step['reactants'] == [r['smiles_input'] for r in record['reactants']]
                and step['product'] == record['product']['smiles_input'], stage + ' reaction')
        probability = step['policy_probability']
        require(meta['template_code'] == step['template_code'] == record['aizynth_template_code']
                and meta['classification'] == record['aizynth_original_label'] == '0.0 Unrecognized'
                and meta['policy_probability'] == probability == record['aizynth_policy_probability']
                and 0 <= probability <= 1, stage + ' template evidence')
        add('az.' + stage + '.policy', probability, '', (4, 4))

        product, reactants = record['product'], record['reactants']
        require(len(reactants) == 2 and sorted(r['smiles'] for r in reaction['children']) == sorted(step['reactants']),
                stage + ' principal reactants')
        for item in [product, *reactants]:
            row = molecules[item['smiles_input']]
            require(item['formula'] == row['formula'] and item['mw'] == Decimal(row['mw_g_mol']) > 0,
                    stage + ' formula/molar mass')
        balance = formula_atoms(product['formula'])
        for item in reactants:
            balance.subtract(formula_atoms(item['formula']))
        expected = {'Cl': -1, 'H': -1} if i == 1 else {}
        require({k:v for k,v in balance.items() if v} == record['atom_balance_product_minus_reactants'] == expected,
                stage + ' elemental balance')
        # Formal 1:1 reactant basis only; no unspecified reagents or yield corrections.
        ae = 100 * product['mw'] / sum(item['mw'] for item in reactants)
        rounded = ae.quantize(Decimal('0.1'), rounding=ROUND_HALF_UP)
        require(rounded == metrics['formal_ae_percent'][stage], stage + ' formal atom economy')
        add('ae.' + stage, rounded, '%', (1, 1) if i == 1 else (0, 1))


def candidate_steps():
    """Match each curated linear route to its saved run; expose forward steps for audit."""
    candidates = rows('aizynth_multistep_candidates')
    runs = {n: (read_json(RAW / f'aizynth_{mode}_routes.json'),
                read_json(RAW / f'aizynth_{mode}_summary.json')['route_summaries'])
            for n, mode in enumerate(('plain','extended'), 1)}
    for i, (row, run) in enumerate(zip(candidates, (2,1,1,2,2,1), strict=True), 1):
        tag = f'후보 {i}'
        require(row['candidate_id'].split(' (')[0] == tag and f'Run {run} ' in row['source_run'], tag)
        rank = int(row['route_rank_in_run'])
        trees, summaries = runs[run]
        tree, info = trees[rank-1], summaries[rank-1]
        require(info['route_rank'] == rank and tree['metadata']['is_solved'] and info['is_solved']
                and row['all_in_stock'] == 'True' and all(flag for _,flag in route_leaves(tree)), tag+' stock')
        score = tree['scores']['state score']
        require(score == info['state_score'] and Decimal(row['state_score']) == score.quantize(Decimal('0.000001')),
                tag+' score')
        reverse = []
        node = tree
        for step in info['steps_retro']:
            reaction, = node['children']
            parts = reaction['children']
            meta = reaction['metadata']
            require(node['smiles'] == step['product_smiles'] and
                    [(x['smiles'],x['in_stock']) for x in parts] ==
                    [(x['smiles'],x['in_stock']) for x in step['reactants']] and
                    all(meta[k] == step[k] for k in ('template_code','classification','policy_probability')),
                    tag+' tree vs summary')
            require(meta['classification'] == '0.0 Unrecognized', tag+' review template classification')
            reverse.append(step)
            branches = [x for x in parts if x.get('children')]
            require(len(branches) <= 1, tag+' non-linear route')
            node = branches[0] if branches else None
        count = len(reverse)
        require(node is None and count == info['number_of_reactions'] == int(row['num_steps']), tag+' length')
        probabilities = []
        for j, step in enumerate(reversed(reverse), 1):
            prob = f"{step['policy_probability']:.4f}"
            probabilities.append(f'{j}단계: {prob}')
            yield dict(candidate=i, run=run, saved_position=rank, num_steps=count, state_score=f'{score:.6f}',
                       all_leaves_in_stock=True, forward_step=j, reactants='.'.join(x['smiles'] for x in step['reactants']),
                       product=step['product_smiles'], policy_probability=prob, template_code=step['template_code'],
                       original_label=step['classification'], source_figure=row['figure_file'])
        require(' / '.join(probabilities) == row['step_policy_probabilities'], tag+' policies')


def candidate_csv(records):
    stream = io.StringIO(newline='')
    writer = csv.DictWriter(stream, fieldnames=list(records[0]), lineterminator='\n')
    writer.writeheader()
    writer.writerows(records)
    return stream.getvalue()


def build_facts():
    facts = {}

    def add(key, value, unit='', places=None, sci=False):
        require(key not in facts and value is not None and str(value).strip(), f'missing/duplicate: {key}')
        if places is not None:
            require(Decimal(str(value)).is_finite(), key)
        facts[key] = Fact(str(value), unit, places, sci)

    target = read_json(RES / 'input.json')
    mol = next(x for x in rows('episuite_input_molecules') if x['mol_id'] == target['name'])
    require(mol['smiles_input'] == target['smiles'] and mol['is_neutral_non_salt'] == 'True', 'neutral target')
    for field, col in [('name', 'name_ko'), ('cas', 'cas_ref_neutral'), ('formula', 'formula'), ('smiles', 'smiles_input')]:
        add('target.' + field, mol[col])
    add('target.mw', mol['mw_g_mol'], 'g/mol', (2, 3))
    for i, mode in enumerate(('plain', 'extended'), 1):
        run = read_json(RAW / f'aizynth_{mode}_summary.json')
        stats = run['statistics']
        require(run['target_smiles'] == target['smiles'] and stats['is_solved'], mode)
        prefix = f'az{i}.'
        add(prefix + 'iterations', stats['profiling']['iterations'])
        add(prefix + 'routes', stats['number_of_routes'])
        add(prefix + 'solved', stats['number_of_solved_routes'])
        add(prefix + 'exported', run['exported_route_count'])
        add(prefix + 'multistep', run['exported_multistep_solved_count'])
        add(prefix + 'top', stats['top_score'], '', (4, 6))
        add(prefix + 'seconds', stats['search_time'], 's', (2, 4))
    choice = next(x for x in rows('aizynth_multistep_candidates') if '추천' in x['candidate_id'])
    rank = int(choice['route_rank_in_run'])
    chosen = read_json(RAW / 'aizynth_selected_route.json')
    route = read_json(RAW / 'route_reactions.json')
    routes = read_json(RAW / 'aizynth_extended_routes.json')
    require(routes[rank - 1] == chosen
            and route['source'].endswith(f'Route #{rank}') and len(route['steps']) == int(choice['num_steps']), 'selected route')
    score = chosen['scores']['state score']
    close(score, choice['state_score'], 5, 'selected score')
    add('az.rank', rank)
    add('az.steps', len(route['steps']))
    add('az.score', score, '', (4, 6))
    metrics = read_json(ROUTE_METRICS)
    check_route_scores(add, routes, score, metrics)
    check_step_metrics(add, chosen, route, metrics)
    comparison = list(candidate_steps())
    supplement = PROJECT/'report-assets/candidates/steps.csv'
    require(supplement.read_text(encoding='utf-8-sig') == candidate_csv(comparison), 'stale candidate supplement')
    for item in comparison:
        if item['candidate'] == 1 or item['forward_step'] != 1:
            continue  # Candidate 1 retains az.rank, az.steps and az.score.
        prefix = f"cand.{item['candidate']}."
        add(prefix+'position', item['saved_position'])
        add(prefix+'steps', item['num_steps'])
        add(prefix+'score', item['state_score'], '', (6,6))

    reviews = read_json(RAW / 'synthex_run/reviewed_routes.json')
    strategies = read_json(RAW / 'synthex_rdkit_verification.json')['strategies']
    meta, manifest, analyses, stitched = synthex_evidence.execution()
    pairs = zip(rows('synthex_routes_summary'), strategies, reviews, analyses, stitched, strict=True)
    for number, (row, check, review, analysis, result) in enumerate(pairs, 1):
        idx = row['strategy_index']
        key = f'sx{idx}.'
        require(idx == str(number) and row['stitched_is_solved_zinc'] == str(result['is_solved'])
                and int(row['stitched_total_steps_zinc']) == synthex_evidence.reaction_count(result['stitched_tree']),
                key+' stitched tree')
        require(row['review_status'] == review['status'] == check['review_status']
                and row['analyst_verdict'] == check['analyst_rating']
                and int(row['analyst_overall_score_10']) == check['analyst_scores']['overall'], key)
        add(key + 'status', row['review_status'])
        add(key + 'verdict', row['analyst_verdict'])
        add(key + 'rating', row['analyst_overall_score_10'] + '/10')
        scores = analysis['details']['route_score']
        require(row['analyst_verdict'] == analysis['feasibility_category'] and scores == check['analyst_scores']
                and int(row['strategic_steps']) == len(review['route']['steps']), key+' primary evidence')
        for field in ('feasibility', 'green'):
            require(int(row['analyst_'+field+'_score_10']) == scores[field], key+field)
            add(key+field, str(scores[field])+'/10')
        add(key + 'steps', row['strategic_steps'])
        add(key + 'expanded', row['stitched_total_steps_zinc'])
        if review.get('failure'):
            code = re.search(r'Error code: (\d+)', review['failure']['message'])
            require(code, 'SynthEx failure code')
            add(key + 'http', 'HTTP ' + code[1])
    add('sx.calls', meta['actual_llm_calls_attempted'])
    add('sx.ok_calls', manifest['llm_usage']['calls'])
    add('sx.limit', meta['max_llm_calls_hard_cap'])
    add('sx.seconds', meta['elapsed_seconds'], 's', (2,4))
    add('sx.strategies', meta['bounded_config']['agents']['strategy_count'])
    add('sx2.error_call', meta['llm_call_logs'][9]['call_index'])

    ask = read_json(RAW / 'askcos_raw.json')
    parrot = {}
    raw_parrot = rows('parrot_raw', RAW)
    comparison = rows('conditions_top3_comparison')
    condition_evidence.verify(ask, raw_parrot, comparison, read_json(EVIDENCE / 'parrot_execution_metadata.json'))
    for pred in raw_parrot:
        if pred['rxn_smiles']:
            rxn = pred['rxn_smiles']
        parrot[rxn, pred['top-k']] = pred
    for row in comparison:
        n, rank = int(row['forward_step']), int(row['rank'])
        model = 'ask' if row['model'].startswith('ASKCOS') else 'par'
        key = f'{model}.S{n}.{rank}.'
        require(row['reaction_smiles'] == route['steps'][n - 1]['reaction_smiles'], key)
        if model == 'ask':
            pred = ask[n - 1]['response'][rank - 1]
            parts = [x['smi_or_name'] for x in pred['agents'] if x.get('role') != 'REACTANT']
            close(pred['temperature'] - Decimal('273.15'), row['temperature_C'], 2, key + 'C')
            close(pred['temperature'], row['temperature_K'], 2, key + 'K')
            close(pred['score'], row['model_score'], 6, key + 'score')
            add(key + 'temp', row['temperature_C'], '°C', (2, 2))
            add(key + 'kelvin', row['temperature_K'], 'K', (2, 2))
        else:
            pred = parrot[row['reaction_smiles'], f'top-{rank}']
            parts = [pred[x] for x in ('catalyst1','solvent1','solvent2','reagent1','reagent2') if pred[x] not in ('','[EOS]')]
            close(pred['scores'], row['model_score'], 4, key + 'score')
            require(row['temperature_C'] == condition_evidence.NO_TEMP, key + 'temp')
            add(key + 'temp', row['temperature_C'])
        require(' + '.join(parts) == row['added_components_raw_smiles'], key + 'agents')
        add(key + 'agents', row['added_components_raw_smiles'])
        add(key + 'names', row['added_components_ko'])
        add(key + 'score', row['model_score'], '', (6, 6) if model == 'ask' else (4, 4))

    drfp = read_json(EVIDENCE / 'drfp_heldout_metrics.json')
    runs = {name:read_json(EVIDENCE / f'{name}_route_results.json') for name in ('yieldbert','drfp')}
    audit = read_json(yield_evidence.AUDIT)
    comparison = rows('yield_applicability_comparison')
    yield_evidence.verify(runs['yieldbert'], drfp, runs['drfp'], audit, rows('yield_controls_verification'), comparison)
    add('drfp.bits', drfp['fingerprint_config']['n_folded_length'])
    add('drfp.trees', drfp['regressor']['n_estimators'])
    add('drfp.shared', audit['az']['shared_unique_inputs'])
    add('yieldbert.control_max_error', runs['yieldbert']['reexecuted_in_domain_controls_same_substrate'][2]['absolute_error_pp'], '%p', (2,2))
    for model, label in [('yieldbert', 'Yield-BERT'), ('drfp', 'DRFP')]:
        run = runs[model]
        add(model + '.controls', audit['hte' if model=='yieldbert' else 'az']['controls'])
        stats = run['existing_class_heldout_metrics'] if model == 'yieldbert' else drfp['reexecuted_heldout_metrics']
        add(model + '.train', (stats if model == 'yieldbert' else drfp)['train_samples'])
        add(model + '.r2', stats['test_r2'], '', (3, 4))
        add(model + '.mae', stats['test_mae_pp'], '%p', (2, 2))
        add(model + '.test', (stats if model == 'yieldbert' else drfp)['test_samples'])
        require(run['overall_route_yield_calculated'] is False, model + ' overall')
        for step in run['route_step_results']:
            row, = [x for x in comparison if x['model'].startswith(label) and x['step_id'] == step['step_id']]
            require(row['reaction_smiles']==step['forward_reaction_smiles']==route['steps'][step['forward_step']-1]['reaction_smiles'], model+' reaction')
            require(row['applicable_as_yield'] == 'False' and step['applicable_as_yield_prediction'] is False
                    and Decimal(row['raw_diagnostic_output_percent']) == step['raw_diagnostic_output_percent'], model + ' OOD')
            add(model + '.' + row['step_id'] + '.diagnostic', row['raw_diagnostic_output_percent'], '%', (2, 2))
            if model == 'drfp':
                prefix = 'drfp.' + row['step_id'] + '.'
                add(prefix+'tanimoto', step['max_training_tanimoto_similarity'], '', (4,4))
                add(prefix+'spread', step['tree_prediction_std_pp'], '%p', (2,2))

    pm_data = read_json(EVIDENCE / 'mopac/mopac_summary.json')
    summary = rows('mopac_quantum_summary')
    charges = rows('mopac_atomic_charges')
    mopac_evidence.verify(RAW, pm_data, read_json(EVIDENCE/'mopac/mopac_execution_metadata.json'),summary,charges)
    results = {m['mol_id']:m['results'] for m in pm_data['molecules']}
    add('pm.conformers',pm_data['molecules'][0]['rdkit_3d_init']['num_conformers_generated'])
    for row in summary:
        mid = row['mol_id']
        add(f'pm.{mid}.gradient',row['gradient_norm'],'',(5,5))
        result = results[mid]
        if mid == target['name']:
            require(mol['formula'] == row['formula'] and mol['mw_g_mol'] == row['mw_g_mol'], 'target mass/formula')
        for field, col, unit, places in [('hof','heat_of_formation_kcal_mol','kcal/mol',5), ('hof_kj','heat_of_formation_kj_mol','kJ/mol',5),
                                         ('homo','homo_ev','eV',3), ('lumo','lumo_ev','eV',3), ('gap','homo_lumo_gap_ev','eV',3), ('dipole','dipole_debye','D',3)]:
            close(row[col],result[col],places,mid + col)
            add(f'pm.{mid}.{field}',row[col],unit,(2,places))
        close(result['lumo_ev'] - result['homo_ev'],row['homo_lumo_gap_ev'],3,mid + ' gap')
    for row in charges:
        mid = row['mol_id']
        atom = results[mid]['atomic_charges'][int(row['atom_no']) - 1]
        require(row['element'] == atom['element'] and int(row['atom_no']) == atom['atom_no'], mid + ' atom')
        close(row['net_atomic_charge_e'],atom['net_charge'],6,mid + ' charge')
        add(f"pm.{mid}.{row['element']}{row['atom_no']}",row['net_atomic_charge_e'],'e',(4,6))

    shots = rows('ds_image_verification')
    ds_evidence.verify_structures(pm_data,rows('ds_structure_verification'),rows('ds_reaction_centers'))
    originals = {f.name for f in (RES / 'figures').glob('ds_[0-9]*.png')}
    require(originals == {x['filename'] for x in shots}, 'DS original set')
    add('ds.count',len(originals))
    for shot in shots:
        add('ds.' + shot['shot_id'],shot['actual_display_style'].replace(' A)', ' Å)'))

    records = read_json(EVIDENCE / 'episuite/episuite_verified_extracted.json')['records']
    epi_env = rows('episuite_environment_outputs', VALIDATION)
    epi_table = rows('episuite_property_comparison')
    epi_files = rows('episuite_file_verification')
    epi_errors = rows('episuite_prediction_errors')
    epi_evidence.verify(records, epi_env, epi_table, epi_files, epi_errors)
    props = {(r['mol_id'],r['query_mode']):r['properties_csv'] for r in records}
    log = (PROJECT / 'evidence/logs/episuite_analysis.log').read_text('utf-8-sig')
    for mid, mode in props:
        require(re.search(rf'\[OK\]\s+{re.escape(mid)}\s+\|\s*{mode.upper()}\s*\| CSV=True DOCX=True',log), 'EPI log ' + mid)
    columns = [('mp','Melting Point','_C','°C',2), ('bp','Boiling Point','_C','°C',2), ('logkow','Log Kow','','',4),
               ('wskow','Water Solubility, WSKow (mg/L)','_mg_L','mg/L',2), ('waternt','Water Solubility, WaterNT (mg/L)','_mg_L','mg/L',2)]
    for row in epi_table:
        mid = row['mol_id']
        if mid == target['name']:
            add('target.epi_mw',row['mw_g_mol'],'g/mol',(2,3))
        for label, prop, suffix, unit, places in columns:
            for mode in ('smiles','cas','db'):
                if mode == 'db' and label == 'waternt':
                    continue
                if mode == 'db':
                    name = 'watersol' if label == 'wskow' else label
                    col = name + '_db_exp_slot' + suffix
                    source = props[mid,'cas']['Experimental ' + ('Water Solubility (mg/L)' if name == 'watersol' else prop)]
                else:
                    name = label
                    col = f'{name}_pred_{mode}{suffix}'
                    source = props[mid,mode]['Predicted ' + prop]
                key = f'epi.{mid}.{name}.{mode}'
                if source is None:
                    require(row[col] == 'N/A',key)
                    add(key,'N/A')
                else:
                    close(source,row[col],places,key)
                    digits = min(places, max(2, -Decimal(row[col]).as_tuple().exponent))
                    add(key,row[col],unit,(2,digits))
    for row in epi_errors:
        label = {'Melting Point (MP)':'mp','Boiling Point (BP)':'bp','Log Kow':'logkow'}[row['property']]
        key = f"epi.{row['mol_id']}.{label}."
        db = facts[key + 'db'].value
        if db == 'N/A':
            require(row['comparable'] == 'False' and row['abs_error'] == 'N/A',key)
            continue
        delta = Decimal(facts[key+'smiles'].value) - Decimal(db)
        digits = 4 if label == 'logkow' else 2
        for suffix,col,expected in [('error','signed_error_pred_minus_db',delta),('abs','abs_error',abs(delta))]:
            close(row[col],expected,digits,key+suffix)
            add(key+suffix,row[col],facts[key+'smiles'].unit,(digits,digits))
    for env_row in epi_env:
        if env_row['query_mode'] != 'cas':
            continue
        mid = env_row['mol_id']
        for field, (col, unit, digits) in epi_evidence.FIELDS.items():
            add(f'epi.{mid}.{field}', env_row[col], unit, (2, digits), sci=field in ('vp', 'hlc'))
    return facts
