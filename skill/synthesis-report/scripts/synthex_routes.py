"""Offline comparison of recorded reaction trees, including step ownership."""
import csv
import json
from hashlib import sha256
from xml.etree import ElementTree as ET

from project_paths import PROJECT
from synthex_evidence import check, execution

FOLDER = PROJECT / 'report-assets/synthex'
PANELS = ('strategy_comparison', 'strategy_2_expanded')
LAYERS = [('extension', 'S2', 'S1'), ('extension', 'extension', 'S1')]


def forward(node):
    if not node.get('children'):
        return
    reaction, = node['children']
    precursors = reaction['children']
    for child in precursors:
        yield from forward(child)
    meta = reaction['metadata']
    layer = meta['step_id'] if meta.get('from_route_ops_plan') else 'extension'
    yield tuple(sorted(x['smiles'] for x in precursors)), node['smiles'], layer, meta


def routes():
    _, _, analyses, stitched = execution()
    with (PROJECT/'report-assets/candidates/steps.csv').open(encoding='utf-8-sig', newline='') as f:
        candidates = list(csv.DictReader(f))
    def signature(number):
        return [(tuple(sorted(x['reactants'].split('.'))), x['product']) for x in candidates
                if int(x['candidate']) == number]

    trees = []
    for i, result in enumerate(stitched):
        steps = list(forward(result['stitched_tree']))
        check(tuple(x[2] for x in steps) == LAYERS[i], 'extension vs strategic steps')
        check([x[:3] for x in steps if x[2] != 'extension'] ==
              [x[:3] for x in forward(result['strategic_tree'])], 'strategic tree mismatch')
        original = result['strategic_route']['steps']
        keys = analyses[i]['details']['key_steps']['key_steps']
        check([(k['step_index'],k['step_description']) for k in keys] ==
              [(j,s['description']) for j,s in enumerate(original)], 'Analyst step order')
        trees.append(steps)
    a,b = trees
    check([s[:2] for s in a] == signature(6) and [s[:2] for s in a[1:]] == signature(1)
          and a[0][:2] == b[0][:2] and [s[:2] for s in b[1:]] == signature(5), 'candidate cross-check')
    check(b[2][3]['mapped_reaction_smiles'].split('>>')[1].split('.')[0] ==
          '[CH3:1][CH:2]([CH3:3])[NH:4][CH2:5][CH:6]([OH:7])[CH2:8][Cl:20]', 'chlorohydrin maps')
    return trees


def panel_inputs(trees):
    a,b = trees
    allyl, acid = a[0][0]
    epoxide, naphthol = a[1][0]
    amine, ether = a[2][0]
    amino = b[1][1]
    target = a[2][1]
    check(epoxide == a[0][1] and ether == a[1][1] and (amine,epoxide) == b[1][0]
          and (amino,naphthol) == b[2][0] and target == b[2][1], 'diagram order')
    common = [allyl, acid, epoxide]
    return [common + [epoxide, ether, target, epoxide, amino, target],
            common + [epoxide, amine, amino, amino, naphthol, target]]


def hashes():
    return {p.name:sha256(p.read_bytes()).hexdigest() for name in PANELS
            for p in (FOLDER/(name+'.svg'), FOLDER/(name+'.png'))}


def verify_panels(registry, files):
    check(PROJECT/registry['FIG-3'] == FOLDER/(PANELS[0]+'.png'), 'FIG-3 path')
    lock = json.loads((FOLDER/'verification.json').read_text('utf8'))
    check(lock['sha256'] == hashes() and all(FOLDER/n in files for n in lock['sha256']), 'figure files')
    check(lock['paths_to_C8'] == {'O':[7,6,8], 'N':[4,5,6,8]}, 'ring closure paths')
    trees = routes()
    check(lock['mapped_precursor'] == trees[1][2][3]['mapped_reaction_smiles'].split('>>')[1].split('.')[0],
          'verified precursor')
    for name, expected in zip(PANELS, panel_inputs(trees), strict=True):
        svg = ET.parse(FOLDER/(name+'.svg'))
        check([g.get('data-smiles') for g in svg.findall('{*}g')] == expected, name)
        text = [n.text for n in svg.findall('{*}text')]
        if name == PANELS[0]:
            check([x for x in text if x in ('1-나프톨','이소프로필아민')] ==
                  ['1-나프톨','이소프로필아민','이소프로필아민','1-나프톨'], 'arrow reagents')
            check([x for x in text if x.startswith('핵심 S') or x == '내부 확장'] ==
                  ['핵심 S1','핵심 S2','내부 확장','핵심 S1'], 'arrow owners')
        labels = ' '.join(text)
        check('부산물 생략' in labels and 'AiZynthFinder' in labels and 'SynthEx' in labels,
              'scheme boundaries')
