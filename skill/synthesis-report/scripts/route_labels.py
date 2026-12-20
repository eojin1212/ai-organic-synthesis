"""Offline provenance checks for the selected route and its derived summaries."""
import json
import re

from project_paths import PROJECT


def selected_label_note(raw=PROJECT / 'results/propranolol/raw'):
    def load(name):
        return json.loads((raw / name).read_text(encoding='utf-8-sig'))

    # The tree is retrosynthetic. Match by template code, not traversal order.
    def metadata(node):
        if node['type'] == 'reaction':
            yield node['metadata']
        for child in node.get('children', []):
            yield from metadata(child)

    recorded = list(metadata(load('aizynth_selected_route.json')))
    labels = {m['template_code']: m['classification'] for m in recorded}
    steps = load('route_reactions.json')['steps']
    checks = load('step_verification.json')['steps']
    if len(recorded) != 2 or len(labels) != 2 or {s['template_code'] for s in steps} != labels.keys():
        raise ValueError('Selected route template mismatch')
    for i, (step, record) in enumerate(zip(steps, checks, strict=True), 1):
        code = step['template_code']
        if not (step['id'] == record['id'] == f'S{i}' and code == record['aizynth_template_code']
                and labels[code] == record['aizynth_original_label'] == '0.0 Unrecognized'):
            raise ValueError(f'S{i}: review selected route classification before using summaries')
    return f"선정 경로 S1·S2 템플릿: {labels[steps[0]['template_code']]}(미분류)"


def execution_limitations(note):
    return (f'경로 점수≠실험 성공확률; {note}; '
            'Run 1→2 반복횟수·재고 동시 변경으로 개별 효과 미분리; 재고 기록≠실시간 구매 가능')


def check_label_text(text, source):
    # Scope: this fixed project's report inputs, never historical/professor data.
    if re.search(r'reductive[\s_-]*amination|환원적?\s*아민화|템플릿\s*라벨\s*오분류|'
                 r'Unrecognized.{0,20}비어\s*있|RDKit으로 별도 화학 분류', text, re.I):
        raise ValueError(f'{source}: stale selected-route classification')
