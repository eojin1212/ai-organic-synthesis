"""Offline checks and safe summary fields for the recorded SynthEx run only."""
import hashlib
import json
from decimal import Decimal

from project_paths import PROJECT

RUN = PROJECT / 'results/propranolol/raw/synthex_run'
PUBLIC = PROJECT / 'evidence/raw'
STAGES = ('strategies', 'routes', 'reviewed_routes', 'analyses', 'stitched_routes')


def check(condition, field):
    if not condition:
        raise ValueError('SynthEx: ' + field)


def execution():
    def load(path):
        return json.loads(path.read_text('utf-8-sig'), parse_float=Decimal)

    meta = load(PUBLIC/'synthex_execution_metadata.json')
    manifest = load(PUBLIC/'synthex_run/manifest.json')
    check(meta['mode'] == 'live_execute' and meta['success'] and meta['error'] is None and
          manifest['status'] == meta['manifest_status'] == 'complete' and not manifest['failure'] and
          tuple(manifest['completed_stages']) == STAGES, 'live stages')
    cfg = meta['bounded_config']
    check(cfg == manifest['config'] and manifest['code_revision'] == meta['synthex_git_commit'] + '+dirty'
          and manifest['dependency_versions']['synthex'] == meta['synthex_version']
          and meta['backend_requested'] == meta['backend_info']['backend'] == 'aimy'
          and manifest['model'] == cfg['llm']['model'] == meta['model_requested'] == meta['backend_info']['model'],
          'configuration and revision')
    logs = meta['llm_call_logs']
    ok = [x for x in logs if x['status'] == 'ok']
    check([x['call_index'] for x in logs] == list(range(1,13)) and
          len(logs) == meta['actual_llm_calls_attempted'] <= meta['max_llm_calls_hard_cap'] == 20 and
          len(ok) == manifest['llm_usage']['calls'] == 11 and
          all(x['model'] == manifest['model'] for x in ok) and logs[8]['tool_calls_count'] == 1 and
          logs[9]['status'] == 'error', 'call accounting')
    stages = manifest['stage_durations_seconds']
    check(0 <= meta['elapsed_seconds'] - sum(stages[s] for s in STAGES) < 1,
          'elapsed time vs. five recorded stages')
    check(cfg['completion']['enabled'] and cfg['completion']['stocks'] == ['zinc'] and
          cfg['completion']['expansion_policies'] == cfg['completion']['filter_policies'] == ['uspto'],
          'completion settings')
    artifacts = []
    for stage in STAGES:
        path = RUN/(stage+'.json')
        entry = manifest['artifacts'][stage]
        check(path.name == entry['path'] and hashlib.sha256(path.read_bytes()).hexdigest() == entry['sha256'], stage)
        artifacts.append(load(path))
    strategies, routes, reviews, analyses, stitched = artifacts
    check(strategies['origin'] == 'generated' and len(strategies['strategies']) == cfg['agents']['strategy_count'] == 2,
          'strategy count')
    check(reviews[0]['status'] == 'ok' and reviews[0]['final_critique']['is_satisfactory'] is True
          and not reviews[0]['final_critique']['problematic_steps'], 'first critique')
    failure = reviews[1]['failure']
    check(reviews[1]['status'] == 'review_failed' and reviews[1]['final_critique'] is None
          and failure['category'] == logs[9]['error_type'] == 'BadRequestError'
          and failure['message'] == logs[9]['error_message'] == 'Error code: 400', 'review exception')
    for strategy, route, review, analysis, result in zip(strategies['strategies'], routes, reviews, analyses, stitched, strict=True):
        check(strategy == route['strategy'] == review['strategy'] and not review['iterations'] and
              route['route'] == review['route'] == result['strategic_route'], 'retained strategic route')
        check(route['status'] == analysis['status'] == result['status'] == 'ok' and result['is_solved']
              and len(result['completions']) == 1, 'individual stages')
        completion = result['completions'][0]['result']
        check(completion['backend'] == 'aizynthfinder' and completion['status'] == 'solved', 'leaf completion')
        details = analysis['details']
        check(details['feasibility_verdict']['overall_rating'] == analysis['feasibility_category'], 'verdict')
        for key in ('overall','feasibility','green'):
            score = details['route_score'][key]
            check(type(score) is int and 1 <= score <= 10, key)
    return meta, manifest, analyses, stitched


def reaction_count(node):
    children = node.get('children', [])
    if not children:
        check(node['type'] == 'mol' and node['in_stock'] is True, 'non-stock terminal')
    return int(node['type'] == 'reaction') + sum(reaction_count(child) for child in children)


def check_derived_text(text):
    for stale in ('총 HTTP 호출 시도', '모든 단계 원자 보존 검증 통과', '스스로 걸러냈습니다',
                  '구조 무결성 보장', 'LLM 5단계 에이전트', 'ExitCode: 0', '치명적 결함이 있다고 정확히 판정',
                  '완벽한 교차 일치', 'AiZynthFinder와 100% 동일!', '입체화학 미제어(라세미체 생성)'):
        check(stale not in text, 'stale summary: ' + stale)


def summary_fields():
    meta, manifest, analyses, _ = execution()
    scores = [a['details']['route_score'] for a in analyses]
    ratings = '; '.join(f"전략 {i}: {a['feasibility_category']}" for i,a in enumerate(analyses,1))
    marks = '; '.join(f"전략 {i}: {s['overall']}·{s['feasibility']}·{s['green']}" for i,s in enumerate(scores,1))
    return {
        'version_or_commit': f"v{meta['synthex_version']} ({manifest['code_revision']})",
        'official_repo_or_url': 'https://github.com/schwallergroup/synthex/tree/'+meta['synthex_git_commit'],
        'runtime_env_and_checkpoint': (f"synth_env (Python {meta['python_version']}) | AIMy/FactChat Gateway API + "
                                       f"{manifest['model']} + 내장 AiZynthFinder"),
        'input_data': (f"프로프라놀롤 SMILES ({manifest['target']}), "
                       f"strategy_count={manifest['config']['agents']['strategy_count']}, "
                       f"max_llm_calls={meta['max_llm_calls_hard_cap']}"),
        'training_data_and_scope': '전략 생성·경로 구성, 조건부 검토·수정, LLM 평가 및 별도 말단 경로 확장',
        'actually_executed': '실행 완료(live_execute); 별도 사전 점검 제외',
        'elapsed_time': (f"{meta['elapsed_seconds']:.2f}s (LLM 호출 시도 {meta['actual_llm_calls_attempted']}회, "
                         f"응답 성공 {manifest['llm_usage']['calls']}회, 상한 {meta['max_llm_calls_hard_cap']}회)"),
        'key_outputs': 'Analyst 타당성 등급: '+ratings,
        'success_and_failure_record': '전체 5단계 완료; 전략 2 검토 중 10번째 호출 HTTP 400(review_failed), 최초 경로 유지',
        'performance_metrics': 'Analyst 종합·타당성·친환경성 순(각 10점 만점, 개별 출력): '+marks,
        'key_limitations': '정성 평가로 실험 수율·성공 확률·환경영향 측정값과 다름; 내장 AiZynthFinder 확장의 비독립성',
        'raw_evidence_paths': '; '.join(['evidence/raw/synthex_execution_metadata.json', 'evidence/raw/synthex_run/manifest.json',
                                         'results/propranolol/raw/synthex_rdkit_verification.json'] +
                                        ['results/propranolol/raw/synthex_run/'+s+'.json' for s in STAGES]),
    }
