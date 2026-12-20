"""Offline, read-only check of saved report inputs. Python 3.10+, stdlib only."""
import csv
import hashlib
import json
import xml.etree.ElementTree as ET
from pathlib import Path
from project_paths import PROJECT, saved
import synthex_evidence
import synthex_routes
import condition_evidence
import yield_evidence
import mopac_evidence as pm
import ds_evidence
import epi_evidence
from route_labels import check_label_text, execution_limitations, selected_label_note


def check(ok, message):
    if not ok:
        raise SystemExit('FAIL: ' + message)


def rows(path):
    with path.open(encoding='utf-8-sig', newline='') as fh:
        return list(csv.DictReader(fh))


def check_structure_figures(p, assets, files):
    folder = PROJECT / 'report-assets/structures'
    registry = {a['asset_id']: a['file_path'] for a in assets}
    synthex_routes.verify_panels(registry, files)
    names = ['propranolol_target', 'candidate_1_epichlorohydrin_2step']
    originals = {p/'figures'/(name+'.png') for name in names}
    active = {folder/(name+ext) for name in names for ext in ('.png','.svg')}
    check(active <= files and all(PROJECT/registry[f'FIG-{n}'] == folder/(name+'.png')
          for n,name in enumerate(names,1)), 'revised figure registration')
    digests = json.loads((folder/'sha256.json').read_text('utf8'))
    for path in active | originals | {p/'figures/propranolol_target.svg'}:
        check(hashlib.sha256(path.read_bytes()).hexdigest() == digests[path.relative_to(PROJECT).as_posix()], str(path))

    def raw(name):
        return json.loads((p/'raw'/name).read_text('utf-8-sig'))

    target = json.loads((p/'input.json').read_text('utf8'))['smiles']
    steps = raw('route_reactions.json')['steps']
    tree = raw('aizynth_selected_route.json')
    product = raw('step_verification.json')['steps'][1]['product']
    for i,name in enumerate(names):
        svg = ET.parse(folder/(name+'.svg'))
        structures = [node.get('data-smiles') for node in svg.findall('{*}g')]
        labels = [''.join(node.itertext()) for node in svg.findall('{*}text')]
        if i == 0:
            formula = svg.find('{*}text/{*}tspan/..')
            check(formula is not None and all((int(s.get('y')) > int(formula.get('y'))) == s.text.isdigit()
                  for s in formula), 'FIG-1 formula subscripts')
            check(structures == [target] and product['formula'] in labels and f"{product['mw']:.3f} g/mol" in labels
                  and {'몰질량','미지정','자유염기','이차 아민','이차 알코올','아릴 에터','나프탈렌 골격'} <= set(labels), name)
        else:
            check(structures == [s for step in steps for s in [*step['reactants'],step['product']]]
                  and structures[2] == structures[4] and structures[-1] == target, name)
            check([x.split()[-1] for x in labels if x.startswith('정책 확률')] ==
                  [f"{step['policy_probability']:.4f}" for step in steps] and
                  [x.split()[-1] for x in labels if x.startswith('경로 상태 점수')] ==
                  [f"{tree['scores']['state score']:.6f}"], 'FIG-2 displayed scores')
    return originals


def main():
    v = PROJECT / 'validation'
    p = PROJECT / 'results/propranolol'
    tables = p / 'tables'
    check('synthesis-report' in (PROJECT / 'skill/synthesis-report/SKILL.md').read_text('utf-8'), 'skill file')
    target = json.loads((p / 'input.json').read_text('utf-8'))
    check(target['smiles'] == 'CC(C)NCC(O)COc1cccc2ccccc12', 'target')
    assets = rows(v / 'report_asset_manifest.csv')
    ids = [a['asset_id'] for a in assets]
    check(len(ids) == len(set(ids)), 'duplicate asset ID')
    for group, count in [('FIG', 10), ('TAB', 8)]:
        check({x for x in ids if x.startswith(group + '-')} == {f'{group}-{i+1}' for i in range(count)}, group)
    files = set()
    for asset in assets:
        for name in asset['file_path'].split('; '):
            path = (PROJECT / name).resolve()
            check(path.is_relative_to(PROJECT) and path.is_file() and path.stat().st_size, asset['asset_id'])
            if path.suffix == '.csv':
                check(bool(rows(path)), asset['asset_id'])
            if path.suffix == '.md':
                check(bool(path.read_text('utf-8-sig').strip()), asset['asset_id'])
            files.add(path)
    check(len([x for x in files if x.name.endswith('_composite.png')]) == 3, 'composites')
    originals = check_structure_figures(p, assets, files)
    pm_dir = PROJECT/'report-assets/mopac'
    pm_hashes = json.loads((pm_dir/'sha256.json').read_text('utf8'))
    pm_sources = set((p/'figures').glob('mopac_*.png'))
    pm_edits = {pm_dir/('mopac_'+suffix+'.png') for suffix in ('partial_charges_viz','homo_lumo_gap')}
    check(len(pm_sources)==4 and pm_edits<=files and {PROJECT/k for k in pm_hashes}==pm_sources|pm_edits,
          'PM7 reviewed figures')
    for name,digest in pm_hashes.items():
        check(hashlib.sha256((PROJECT/name).read_bytes()).hexdigest()==digest, name)
    originals.update(p/'figures'/f.name for f in pm_edits)
    epi_dir = PROJECT/'report-assets/episuite'
    epi_names = ('episuite_mp_bp_comparison', 'episuite_askcos_temp_comparison', 'episuite_solubility_smiles_vs_cas')
    epi_pngs = {epi_dir/(name+'.png') for name in epi_names}
    epi_svgs = {epi_dir/(name+'.svg') for name in epi_names}
    registry = {a['asset_id']: a['file_path'] for a in assets}
    check(epi_pngs <= files and epi_svgs <= files and all(PROJECT/registry[f'FIG-{n}'] == epi_dir/(name+'.png')
          for n, name in enumerate(epi_names, 8)), 'EPI Suite reviewed figures')
    originals.update(p/'figures'/(name+'.png') for name in epi_names)
    svg_originals = {p/'figures'/(name+'.svg') for name in epi_names}
    for ext, count in [('png', 31), ('svg', 4)]:
        group = set((p / 'figures').glob('*.' + ext))
        check(len(group) == count and group - files == (originals if ext == 'png' else svg_originals), ext + ' coverage')
    mapped = rows(v / 'evidence_map.csv')
    check(len({x['public_copy'] for x in mapped}) == len(mapped) == 26, 'evidence map')
    for row in mapped:
        path = (PROJECT / row['public_copy']).resolve()
        check(path.is_relative_to(PROJECT) and hashlib.sha256(path.read_bytes()).hexdigest() == row['copy_sha256'], 'evidence digest')
    summary = rows(v / 'model_execution_summary.csv')
    check(len(summary) == 9, 'execution summary')
    pm_row, = [r for r in summary if r['model_name']=='MOPAC (PM7 양자화학)']
    check(all(pm_row[k]==v for k,v in pm.SUMMARY.items()),'PM7 execution summary')
    check([r['proposed_title'] for r in assets if r['asset_id']=='TAB-5']==[pm.TITLE],'PM7 title')
    for name, fields in yield_evidence.summary_fields().items():
        record, = [r for r in summary if r['model_name'] == name]
        check(all(record[k]==v for k,v in fields.items()), 'yield summary: '+name)
    check([r['proposed_title'] for r in assets if r['asset_id']=='TAB-4']==[yield_evidence.TITLE], 'yield title')
    for name, fields in condition_evidence.summary_fields().items():
        record, = [r for r in summary if r['model_name'] == name]
        check(all(record[k] == v for k,v in fields.items()), 'condition summary: '+name)
    check([r['proposed_title'] for r in assets if r['asset_id']=='TAB-3'] == [condition_evidence.TITLE], 'condition title')
    sx, = [r for r in summary if r['model_name'] == 'SynthEx']
    for key, value in synthex_evidence.summary_fields().items():
        check(sx[key] == value, 'SynthEx summary: '+key)
    note = selected_label_note()
    check([r['key_limitations'] for r in summary if r['model_name'] == 'AiZynthFinder']
          == [execution_limitations(note)], 'AiZynthFinder summary differs from selected templates')
    comparison = rows(tables / 'aizynth_vs_synthex_comparison.csv')
    synthex_evidence.check_derived_text('\n'.join(r['synthex'] for r in comparison))
    for name in ('synthex_analysis_and_comparison.md', 'synthex_analysis_addendum.md'):
        synthex_evidence.check_derived_text((p/name).read_text('utf-8-sig'))
    check([r['aizynthfinder'] for r in comparison if r['item'] == '반응 유형 및 분류 품질'] == [note],
          'AiZynthFinder comparison differs from selected templates')
    skill = PROJECT / 'skill/synthesis-report'
    for path in [*files, skill/'SKILL.md', *(skill/'references').glob('*.md')]:
        if path.suffix in ('.csv', '.md'):
            check_label_text(path.read_text('utf-8-sig'), path.relative_to(PROJECT))
    for record in summary + rows(v / 'cross_model_consistency.csv'):
        for ref in (record.get('raw_evidence_paths') or record['evidence_files']).split('; '):
            check(any(x.is_file() for x in PROJECT.glob(ref)), 'missing evidence: ' + ref)

    def data(filename):
        return json.loads(saved(p / 'raw' / filename).read_text('utf-8'))

    route = [s['reaction_smiles'] for s in data('route_reactions.json')['steps']]
    check(len(route) == 2 and route[-1].endswith('>>' + target['smiles']), 'two steps / target')
    check(route == [s['request']['smiles'] for s in data('askcos_raw.json')], 'ASKCOS')
    check(route == (p / 'raw/parrot_input.txt').read_text('utf-8').splitlines(), 'Parrot')
    conditions = rows(tables / 'conditions_top3_comparison.csv')
    check(len(conditions) == 12 and all(sum(x['model'] == name for x in conditions) == 6
          for name in ('ASKCOS v2 FP', 'Parrot (USPTO-Condition)')), 'condition records')
    for label in ('yieldbert', 'drfp'):
        steps = data(label + '_route_results.json')['route_step_results']
        check(route == [s['forward_reaction_smiles'] for s in steps], label)
    yields = rows(tables / 'yield_applicability_comparison.csv')
    check(len(yields) == 4 and len({(x['model'], x['step_id']) for x in yields}) == 4
          and all(x['applicable_as_yield'] == 'False' for x in yields), 'OOD')
    sx = data('synthex_rdkit_verification.json')['strategies']
    check(sx[0]['strategic_matches_aizynth_selected_2step'] and 'review_failed' in str(sx[1]), 'SynthEx')
    epi_row, = [r for r in summary if r['model_name']=='US EPA EPI Suite Web BETA']
    check(all(epi_row[k]==v for k,v in epi_evidence.SUMMARY.items()), 'EPI execution summary')
    check([r['proposed_title'] for r in assets if r['asset_id']=='TAB-6']==[epi_evidence.TITLE], 'EPI title')
    for epi_doc in (p/'notes/episuite_property_analysis.md', PROJECT/'skill/synthesis-report/references/episuite.md',
                    PROJECT/'skill/synthesis-report/references/integrated-conclusion.md', v/'integrated_analysis.md'):
        doc_text = epi_doc.read_text('utf-8-sig')
        check(epi_evidence.contradiction(doc_text) is None, 'EPI contradiction: '+epi_doc.name)
        check(ds_evidence.contradiction(doc_text) is None, 'DS contradiction: '+epi_doc.name)
    epi = rows(tables / 'episuite_file_verification.csv')
    check(len(epi) == 20 and all(x['integrity_ok'] == x['csv_docx_value_consistent'] == 'True' for x in epi), 'EPI saved flags')
    check({x['output_cas_norm'] for x in epi if x['mol_id'] == 'propranolol' and x['query_mode'].lower() == 'cas'} == {'525-66-6'}, 'CAS')
    mol = rows(tables / 'mopac_quantum_summary.csv')
    check(len(mol) == 5 and all('JOB ENDED NORMALLY' in (p / 'raw/mopac' / (x['mol_id'] + '.out')).read_text('utf-8', errors='replace') for x in mol), 'PM7 termination')
    ds_record, = [r for r in summary if r['model_name']=='BIOVIA Discovery Studio Visualizer 2025']
    check(all(ds_record[k]==v for k,v in ds_evidence.SUMMARY.items()),'DS execution summary')
    ds_evidence.verify_images(rows(tables/'ds_image_verification.csv'),assets)
    structures = rows(tables / 'ds_structure_verification.csv')
    centers = rows(tables / 'ds_reaction_centers.csv')
    expected = {'propranolol': '#6 C5(R)', 'epichlorohydrin': '#3 C2(R)',
                '1_naphthyl_glycidyl_ether': '#8 C7(R)'}
    check(len(structures) == 5 and {x['mol_id'] for x in structures} == {x['mol_id'] for x in mol}
          and all(x['stereochem_match'] == 'True' for x in structures), 'DS structure flags')
    for key, label in expected.items():
        check(any(x['mol_id'] == key and x['stereochem_3d'] == label for x in structures)
              and any(x['mol_id'] == key and f"#{x['atom_no_1based']} {x['ds_element_label']}(R)" == label
                      for x in centers), 'C04 saved numbering: ' + key)
    print(f'PASS: {len(assets)} manifest rows / {len(files)} files, {len(mapped)} mapped copies, saved report inputs only.')


if __name__ == '__main__':
    main()
