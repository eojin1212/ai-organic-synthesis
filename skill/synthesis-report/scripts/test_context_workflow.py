"""Offline contract tests. Fixtures are mechanical tokens and asset stubs, never a report."""
import contextlib
import io
import json
import re
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

import build_report_context as ctx
from check_all_errors import PROSE_CORE, TOPICS, diagnose, expand, output, prepare_source, read_source
from check_numbers import CORE, ESSENTIAL, bound_provenance_path, validate, validate_file
from report_facts import PROJECT, build_facts, read_json, rows, VALIDATION
from report_tables import AUTO_TABLES, TABLE_TITLES, render_table
from resolve_fact_keys import REVIEW_NOTICE_PREFIX, issue_category, resolve, resolve_report
from route_labels import check_label_text, selected_label_note
from condition_evidence import HEADER, TITLE
import yield_evidence as ye
import mopac_evidence as pm
import ds_evidence as ds
import epi_evidence as epi


def fixture(keys):
    lines = ['# TEST', '## 참고문헌', ' / '.join(TOPICS)]
    lines.extend('{{' + key + '}}' for key in sorted(keys))
    for r in sorted(rows('report_asset_manifest', VALIDATION), key=lambda r:r['asset_id']!='TAB-8'):
        key = r['asset_id']
        if key == 'TAB-3':
            lines.extend(['[TAB-3 '+TITLE+']('+r['file_path']+')', '| '+' | '.join(HEADER)+' |', '| --- '*7+'|'])
            for item in rows('conditions_top3_comparison'):
                model = item['model'].split()[0]
                step, rank = item['step_id'],item['rank']
                prefix = ('ask' if model=='ASKCOS' else 'par')+'.'+step+'.'+rank+'.'
                values = ['{{'+prefix+field+'}}' for field in ('agents','temp','score')]
                lines.append('| '+' | '.join([step,model,rank,*values,'TEST'])+' |')
        elif key == 'TAB-4':
            lines.extend(['### '+ye.SECTION, '[TAB-4 '+ye.TITLE+']('+r['file_path']+')',
                          '| '+' | '.join(ye.HEADER)+' |', '| --- '*6+'|'])
            for step in ('S1','S2'):
                lines.append('| '+step+' | Yield-BERT | {{yieldbert.'+step+'.diagnostic}} | — | — | 적용 불가 |')
                rf = ['{{drfp.'+step+'.'+field+'}}' for field in ('diagnostic','spread','tanimoto')]
                lines.append('| '+' | '.join([step,'DRFP+RF',*rf,'적용 불가'])+' |')
        elif key=='TAB-5':
            lines.extend(['[TAB-5 '+pm.TITLE+']('+r['file_path']+')', '| '+' | '.join(pm.HEADER)+' |', '| --- '*6+'|'])
            for mid,name in pm.NAMES.items():
                line = [name]+['{{pm.'+mid+'.'+k+'}}' for k in ('hof','homo','lumo','gap','dipole')]
                lines.append('| '+' | '.join(line)+' |')
        elif key=='TAB-6':
            lines.extend(['[TAB-6 '+epi.TITLE+']('+r['file_path']+')', '| '+' | '.join(epi.HEADER)+' |', '| --- '*7+'|'])
            for item in rows('episuite_property_comparison'):
                line = [item['name_ko']]+['{{epi.'+item['mol_id']+'.'+s+'}}' for s in epi.SLOTS]
                lines.append('| '+' | '.join(line)+' |')
        elif key in ESSENTIAL or key=='TAB-8':
            table = key.startswith('TAB-')
            lines.append(('' if table else '!') + '[' + key + ' TEST](' + r['file_path'] + ')')
            if table:
                lines.extend(['| a | b |','| --- | --- |','| x | y |'])
    return '\n'.join(lines) + '\n'


class TestContext(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.facts = build_facts()
        cls.stub = fixture(CORE | ctx.EXTRA)
        cls.full = expand(cls.stub, cls.facts)

    def test_package(self):
        files = ctx.build()
        ctx.verify(files)
        brief = files['evidence_brief.md'].decode()
        for model in rows('model_execution_summary', VALIDATION):
            for field, value in model.items():
                self.assertIn(field + ': ' + value, brief)
        coverage = json.loads(files['coverage.json'])
        self.assertEqual((len(coverage['tools']),len(coverage['core']),coverage['catalog']), (9,74,424))
        self.assertEqual(set(coverage['essential']), ESSENTIAL)
        files['coverage.json'] += b'X'
        with self.assertRaises(ValueError):
            ctx.verify(files)

    def test_conditions(self):
        for src, old, kind in [(TITLE,'TEST','conditions-caption'), ('예측 성분','components','conditions-header'),
                               ('{{par.S2.2.score}}','{{par.S2.1.score}}','conditions-row'),
                               ('{{ask.S1.2.temp}}','{{ask.S1.2.score}}','conditions-row'),
                               ('{{par.S1.1.temp}}','{{par.S1.1.temp=미지원}}','value')]:
            errors,_ = diagnose(expand(self.stub.replace(src,old),self.facts),self.facts)
            self.assertIn(kind,[e['type'] for e in errors])
        for bad in ['TAB-3에 정리', '[EOS] 토큰으로 예측 구조가 완전하지 않음',
                    '후처리에 타당', 'Parrot 점수는 직접 비교하지 않는다.',
                    'ASKCOS와 Parrot 점수는 직접 우열을 매기지 않는다.']:
            errs, _ = diagnose(self.full + bad, self.facts)
            self.assertTrue(errs, f'expected failure for: {bad}')
            if bad != 'TAB-3에 정리':
                cond = next(e for e in errs if e['type'] == 'conditions')
                self.assertIn(cond['actual'][:6], cond['excerpt'])
        # Valid overview sentence stating the scoring-method/scale basis must not false-positive
        ok_cond = '두 모델의 점수는 서로 다른 방식으로 산출되므로 직접 비교하지 않는다.'
        self.assertFalse(diagnose(self.full + ok_cond, self.facts)[0])
        for step in ('S1','S2'):
            for rank in '123':
                key = 'par.'+step+'.'+rank+'.temp'
                self.assertEqual(self.facts[key].display(), '미예측')
                with self.assertRaisesRegex(ValueError, re.escape(key)):
                    validate(self.full+'{{'+key+'=0 °C}}',self.facts)

    def test_ds_structures_and_shots(self):
        centers=rows('ds_reaction_centers')
        middle=[r for r in centers if r['mol_id']=='1_naphthyl_glycidyl_ether']
        for label,field,wrong in [('O10','ds_element_label','O1'),('C9','rdkit_index_0based','9'),
                                  ('O6','reaction_center_role','에폭사이드 산소')]:
            r,=[x for x in middle if x['atom_label_file_order']==label]
            old=r[field];r[field]=wrong
            with self.assertRaisesRegex(ValueError,'DS:'):
                ds.verify_structures(read_json(ctx.EVIDENCE/'mopac/mopac_summary.json'),rows('ds_structure_verification'),centers)
            r[field]=old
        shots=rows('ds_image_verification');shots[1]['actual_display_style']='CPK'
        with self.assertRaisesRegex(ValueError,'DS02'):
            ds.verify_images(shots,rows('report_asset_manifest',VALIDATION))

    def test_ds_interpretation(self):
        for bad in ['DS02는 CPK이다','DS04b는 C1','중간체 에폭사이드 산소 O1','DS06 말단 탄소 C7',
                    'CPK에서 입체장애를 정량적으로 계산했다','Discovery Studio에서 SASA를 측정했다',
                    'DS06으로 위치선택성을 입증했다','사용자 지정 색상은 부분 전하를 나타낸다']:
            with self.subTest(bad=bad):
                self.assertIn('ds-interpretation',[e['type'] for e in diagnose(self.full+bad,self.facts)[0]])
        self.assertIsNone(ds.contradiction('DS06에서 말단 탄소 C8이 보이며 CPK에서 접근 각도를 측정하지 않았다.'))
        self.assertNotIn('SUP-F6',ESSENTIAL)
        self.assertIn('ds-panel',[e['type'] for e in diagnose(self.full.replace('FIG-7 TEST','FIG-7 에피클로로히드린'),self.facts)[0]])

    def test_epi_evidence_and_values(self):
        sample = {'epi.propranolol.vp':'9.438e-8 mmHg','epi.propranolol.hlc':'7.981e-13 atm·m³/mol',
                  'epi.propranolol.bcf':'50.99 L/kg 습중량','epi.propranolol.baf':'250.88 L/kg 습중량',
                  'epi.propranolol.bio3':'2.752','epi.propranolol.bio4':'3.723',
                  'epi.isopropylamine.vp':'590.44 mmHg','epi.1_naphthol.hlc':'4.555e-8 atm·m³/mol'}
        for key, value in sample.items():
            with self.subTest(key=key):
                self.assertEqual(self.facts[key].display(), value)
                validate(self.full + '{{' + key + '=' + value + '}}', self.facts)
                with self.assertRaisesRegex(ValueError, re.escape(key)):
                    validate(self.full + '{{' + key + '=0.00}}', self.facts)
        records = read_json(ctx.EVIDENCE/'episuite/episuite_verified_extracted.json')['records']
        env = rows('episuite_environment_outputs', VALIDATION)
        table = rows('episuite_property_comparison')
        files = rows('episuite_file_verification')
        errors = rows('episuite_prediction_errors')
        epi.verify(records, env, table, files, errors)
        bad_env = [dict(r) for r in env]
        bad_env[0]['Fugacity Model Air Mass Percentage'] = '99.0'
        with self.assertRaisesRegex(ValueError, 'EPI:.*export drift'):
            epi.verify(records, bad_env, table, files, errors)
        with self.assertRaisesRegex(ValueError, 'EPI:.*Fugacity'):
            epi.verify(records, bad_env, table, files, errors, raw_dir=Path('nonexistent_raw_dir'))
        bad_err = [dict(r) for r in errors]
        bad_err[0]['direct_measurement_verified'] = '실험값'
        with self.assertRaisesRegex(ValueError, 'EPI:.*MP provenance'):
            epi.verify(records, env, table, files, bad_err)

    def test_epi_contract_and_contradictions(self):
        for a, b, kind in [(epi.TITLE, 'TEST', 'epi-caption'), ('Log Kow DB', 'Log Kow 실험', 'epi-header'),
                           ('{{epi.propranolol.wskow.cas}}', '{{epi.propranolol.wskow.smiles}}', 'epi-row')]:
            with self.subTest(kind=kind):
                issues, _ = diagnose(expand(self.stub.replace(a, b), self.facts), self.facts)
                self.assertIn(kind, [e['type'] for e in issues])
        for bad in ['DB 수록값은 모두 직접 측정한 실험값이다.', 'CAS 조회 시 DB 값이 자동 대체되었다.',
                    'Parrot은 온도 예측 미지원이다.', 'Log Kow는 Log D와 같다.',
                    '자유염기는 이온화되지 않는다.', 'EPI Suite 수용해도로 제형 용해도를 입증했다.',
                    'BioWin 지표로 환경적으로 안전하다.']:
            with self.subTest(bad=bad):
                self.assertIn('epi-interpretation', [e['type'] for e in diagnose(self.full + bad, self.facts)[0]])
        for ok in ['DB 수록값은 모두 직접 측정한 실험값이 아니다.', 'CAS 조회 시 DB 값이 자동 대체되었다고 단정할 수 없다.',
                   'Log Kow는 Log D와 같다고 볼 수 없다.', 'Log Kow는 Log D와 동일하지 않다.',
                   'EPI Suite 결과로 안전성을 입증하지 않는다.', 'BCF와 BioWin으로 환경적으로 안전하다고 단정할 수 없다.']:
            with self.subTest(ok=ok):
                self.assertIsNone(epi.contradiction(ok))

    def test_pm_values_and_flags(self):
        values={'pm.conformers':'20'}
        for mid,grad in zip(pm.NAMES,['0.19758','0.03094','0.03448','0.02494','0.04760'],strict=True):
            values['pm.'+mid+'.gradient']=grad
        for k,v in values.items():
            self.assertEqual(self.facts[k].display(),v)
            validate(self.full+'{{'+k+'='+v+'}}',self.facts)
            with self.assertRaisesRegex(ValueError,re.escape(k)):
                validate(self.full+'{{'+k+'=0.00000}}',self.facts)
        data=read_json(ctx.EVIDENCE/'mopac/mopac_summary.json')
        for i,word in [(0,'HERBERTS TEST WAS SATISFIED'),(1,'GEOMETRY OPTIMISED'),(2,'SCF FIELD WAS ACHIEVED'),
                       (3,'JOB ENDED NORMALLY'),(4,'3.591')]:
            m=data['molecules'][i]; mid=m['mol_id']
            text=(ctx.RAW/'mopac'/(mid+'.out')).read_text('utf8',errors='replace')
            with self.assertRaisesRegex(ValueError,'PM7'):
                pm.verify_output(text.replace(word,'XXX'),mid,m['results'],rows('mopac_quantum_summary')[i])
        charges=rows('mopac_atomic_charges')
        next(r for r in charges if r['mol_id']=='1_naphthyl_glycidyl_ether' and r['atom_no']=='10')['net_atomic_charge_e']='-0.336467'
        with self.assertRaisesRegex(ValueError,'charge 10'):
            pm.verify(ctx.RAW,data,read_json(ctx.EVIDENCE/'mopac/mopac_execution_metadata.json'),rows('mopac_quantum_summary'),charges)

    def test_pm_contract(self):
        for a,b in [(pm.TITLE,'other'),('HOMO | LUMO','LUMO | HOMO'),
                    ('{{pm.propranolol.homo}}','{{pm.propranolol.lumo}}'),
                    ('{{pm.epichlorohydrin.gap}}','{{pm.isopropylamine.gap}}')]:
            issues,_=diagnose(expand(self.stub.replace(a,b),self.facts),self.facts)
            self.assertTrue(any(x['type'].startswith('pm-') for x in issues))
        for bad in ['에폭사이드 산소 O6','에폭사이드 인접 탄소는 양전하','HOMO–LUMO 간격은 활성화에너지이다',
                    '프로프라놀롤 기하 최적화가 실패','생성열이 낮을수록 안정하다','O10 {{pm.1_naphthyl_glycidyl_ether.O6}}']:
            with self.subTest(bad=bad):
                self.assertTrue(diagnose(self.full+expand(bad,self.facts),self.facts)[0])

    def test_yield_values(self):
        values = {'yieldbert.train':'2767','drfp.train':'525','yieldbert.controls':'6','drfp.controls':'3',
                  'drfp.shared':'58','drfp.bits':'2048','drfp.trees':'1000','yieldbert.control_max_error':'18.05 %p',
                  'drfp.S1.spread':'29.39 %p','drfp.S2.spread':'27.75 %p',
                  'drfp.S1.tanimoto':'0.0373','drfp.S2.tanimoto':'0.0703'}
        for key,value in values.items():
            with self.subTest(key=key):
                self.assertEqual(self.facts[key].display(),value)
                validate(self.full+'{{'+key+'='+value+'}}',self.facts)
                with self.assertRaisesRegex(ValueError,re.escape(key)):
                    validate(self.full+'{{'+key+'=0}}',self.facts)

    def test_yield_contract(self):
        last = next(s for s in self.stub.splitlines() if s.startswith('| S2 | DRFP+RF'))
        for src, replacement, kind in [(ye.SECTION,'TEST','section'),(ye.TITLE,'TEST','caption'),
                ('최대 유사도','평균 유사도','header'),(last,'','count'),
                ('{{drfp.S1.spread}}','{{drfp.S1.diagnostic}}','row'),
                ('{{drfp.S2.tanimoto}}','{{drfp.S1.tanimoto}}','row'),
                ('— | — | 적용 불가','— | — | 적용 가능','row')]:
            with self.subTest(change=src):
                errors,_ = diagnose(expand(self.stub.replace(src,replacement), self.facts), self.facts)
                self.assertIn('yield-'+kind, [e['type'] for e in errors])
        for bad in ['Tanimoto 유사도가 S1과 S2 모두 1 미만으로 나타났다.', '학습 수천 건 이상',
                    '트리 간 표준편차는 보정된 신뢰구간이다.', 'yield_applicability_comparison.csv',
                    'applicable_as_yield False', 'Yield-BERT 전체 시험셋을 다시 평가했다.']:
            with self.subTest(bad=bad):
                self.assertTrue(any(e['type'].startswith('yield-') for e in diagnose(self.full+bad,self.facts)[0]))

    def test_scientific_qualification_vs_author_instruction(self):
        def issues(sentence):
            return {e['type'] for e in diagnose(self.full + sentence, self.facts)[0]}

        comparison = '최대 Tanimoto 유사도는 학습 DRFP 이진 지문 기준 S1과 S2 모두 1 미만'
        qualified = comparison + '이며, 이는 비트 패턴이 학습 반응과 같지 않다는 보조 관찰일 뿐 검증된 OOD 임계값이나 유사도별 오차 보정이 있는 것은 아니다.'
        self.assertFalse(issues(qualified))
        self.assertIn('yield-evidence', issues(comparison + '이므로 OOD로 판정했다.'))
        self.assertIn('yield-interpretation', issues(qualified + ' 트리 간 표준편차는 보정된 신뢰구간이다.'))
        bp = '이소프로필아민의 끓는점이 상온보다 낮'
        self.assertFalse(issues(bp + '지 않다.'))
        self.assertEqual(issues(bp + '다고 서술해서는 안 된다.'), {'meta-instruction'})
        self.assertIn('epi-interpretation', issues(bp + '다.'))

    def test_synthex_values(self):
        wrong = {'sx1.feasibility':'8/10', 'sx1.green':'10/10', 'sx2.feasibility':'4/10',
                 'sx2.green':'1/10', 'sx.limit':'12', 'sx.ok_calls':'12', 'sx.seconds':'286.0855 s',
                 'sx.strategies':'3', 'sx2.error_call':'9'}
        for key, value in wrong.items():
            with self.subTest(key=key):
                validate(self.full+expand('{{'+key+'}}', self.facts), self.facts)
                with self.assertRaisesRegex(ValueError, re.escape(key)):
                    validate(self.full+'{{'+key+'='+value+'}}', self.facts)

    def test_synthex_context(self):
        from check_all_errors import context_errors
        from synthex_evidence import check_derived_text
        row = '| 전략 1 | {{sx1.rating}} | {{sx1.feasibility}} | {{sx1.green}} |'
        repeat = 'TEST Analyst·Stitcher TEST.'
        for text, count in [(row,0), (row.replace('sx1.rating','sx2.rating'),1),
                            (row.replace('sx1.green','sx1.feasibility'),1), (repeat+' '+repeat,1)]:
            errors = []
            context_errors(expand(text,self.facts), ['전략','종합','타당성','친환경성'],
                           lambda *args: errors.append(args))
            self.assertEqual(len(errors),count)
        for old in ('총 HTTP 호출 시도', '모든 단계 원자 보존 검증 통과', '구조 무결성 보장', '완벽한 교차 일치'):
            with self.assertRaisesRegex(ValueError, 'stale summary'):
                check_derived_text(old)

    def test_synthex_ownership_and_comparison(self):
        from unittest.mock import patch
        import synthex_routes as sx
        from check_all_errors import context_errors
        recorded = sx.execution()
        second = recorded[3][1]['stitched_tree']['children'][0]
        opening = second['children'][0]['children'][0]
        with patch.object(sx, 'execution', return_value=recorded):
            with patch.dict(opening['metadata'], from_route_ops_plan=True, step_id='S2'):
                with self.assertRaisesRegex(ValueError, 'extension vs strategic'):
                    sx.routes()
            with patch.dict(second['metadata'], mapped_reaction_smiles='target>>wrong'):
                with self.assertRaisesRegex(ValueError, 'chlorohydrin maps'):
                    sx.routes()
        errors = []
        context_errors('Analyst TEST 직접 비교하지 않는다.', [], lambda *args: errors.append(args))
        self.assertEqual([x[0] for x in errors], ['interpretation'])

    def test_candidate_values_and_equal_score_swap(self):
        from check_all_errors import context_errors
        header = ['후보','주요 경로 특징','합성 단계 수','상태 점수','재고 기준 충족 여부','비교 의견']
        for n in range(2,7):
            for field in ('position','steps','score'):
                key = f'cand.{n}.{field}'
                validate(self.full+expand('{{'+key+'}}', self.facts), self.facts)
                with self.assertRaisesRegex(ValueError, re.escape(key)):
                    validate(self.full+'{{'+key+'='+('0.994041' if field == 'score' else '99')+'}}', self.facts)
        row = '| 후보 2 | x | {{cand.2.steps}} | {{cand.2.score}} | x | x |'
        for text, count in [(row,0),(row.replace('cand.2.score','cand.3.score'),1),
                            (row.replace('cand.2.steps','cand.2.position'),1)]:
            errors = []
            context_errors(expand(text, self.facts), header, lambda *args: errors.append(args))
            self.assertEqual(len(errors), count)

    def test_route_label_regressions(self):
        models = rows('model_execution_summary', VALIDATION)
        brief = ctx.brief(models)
        self.assertIn(selected_label_note(), brief)
        self.assertNotIn('verified_reaction_class_ko', brief.split('step_verification.json#steps')[-1])
        models[0]['key_limitations'] = 'S2: 1.2.1 Reductive amination'
        with self.assertRaisesRegex(ValueError, 'stale selected-route'):
            ctx.brief(models)
        with self.assertRaises(ValueError):
            check_label_text('0.0 Unrecognized로 비어 있어', 'comparison')
        with tempfile.TemporaryDirectory() as d:
            raw = Path(d)
            for name in ('aizynth_selected_route.json', 'route_reactions.json', 'step_verification.json'):
                (raw/name).write_bytes((ctx.RAW/name).read_bytes())
            path = raw/'step_verification.json'
            data = json.loads(path.read_text('utf-8-sig'))
            data['steps'][1]['aizynth_original_label'] = 'other'
            path.write_text(json.dumps(data), encoding='utf8')
            with self.assertRaisesRegex(ValueError, 'S2'):
                selected_label_note(raw)

    def test_all_source_pointers(self):
        data = read_json(ctx.CONTEXT/'required_facts.json')
        self.assertEqual(data['facts'].keys(), self.facts.keys())
        for key, (value, ptr, core) in data['facts'].items():
            with self.subTest(key=key):
                f = self.facts[key]
                self.assertEqual((value, bool(core)), (f.display(), key in CORE))
                alias, *address = ptr.split(':')
                path = ctx.PROJECT/data['sources'][alias]
                if path.suffix == '.csv':
                    table = rows(path.stem, path.parent)
                    index, col = address
                    raw = len(table) if index == 'count' else table[int(index)-1][col]
                else:
                    raw = read_json(path)
                    for field in address[0].split('.'):
                        raw = raw[int(field) if isinstance(raw,list) else field]
                if key.endswith(('.rating', '.feasibility', '.green')):
                    raw = str(raw) + '/10'
                if key == 'sx2.http':
                    raw = 'HTTP ' + re.search(r'Error code: (\d+)',raw)[1]
                if f.places:
                    self.assertEqual(Decimal(raw), Decimal(f.value))
                else:
                    self.assertEqual(str(raw).replace(' A)', ' Å)'), f.value)

    def test_full_contract_and_merge(self):
        validate(self.full, self.facts)
        self.assertFalse(diagnose(self.full, self.facts)[0])
        self.assertEqual(expand(self.full,self.facts),self.full)
        for key, f in self.facts.items():
            self.assertEqual(expand('{{'+key+'}}', self.facts), '{{'+key+'='+f.display()+'}}')
        with tempfile.TemporaryDirectory(prefix='계약 test ') as d, contextlib.redirect_stdout(io.StringIO()):
            root = Path(d)
            parts = self.stub.split('\n',3)
            for i, part in enumerate(parts,1):
                (root/f'{i:02}.md').write_text(part,encoding='utf8')
            out = root/'fixture.md'
            self.assertTrue(resolve(root,out))
            validate_file(out,self.facts)
            self.assertNotIn('{{az.score=0.994040}}', out.read_text('utf8'))
            self.assertTrue(bound_provenance_path(out).is_file())
            with self.assertRaises(ValueError):
                resolve(root,out)
            (root/'02.md').unlink()
            with self.assertRaises(FileNotFoundError):
                read_source(root)

    def test_route_metrics(self):
        pairs = {
            'az.stock_weight': ('0.95', '0.94'), 'az.depth_weight': ('0.05', '0.06'),
            'az.depth_center': ('4', '5'), 'az2.top_ties': ('2', '1'), 'az2.selected_ties': ('9', '8'),
            'az.S1.policy': ('0.8419', '0.3531'), 'az.S2.policy': ('0.3531', '0.8419'),
            'ae.S1': ('84.6 %', '84.5 %'), 'ae.S2': ('100.0 %', '99.9 %'),
        }
        for key, (correct, wrong) in pairs.items():
            with self.subTest(key=key):
                valid = expand(self.full + '{{' + key + '}}', self.facts)
                self.assertTrue(valid.endswith('{{' + key + '=' + correct + '}}'))
                validate(valid, self.facts)
                self.assertFalse(diagnose(valid, self.facts)[0])
                invalid = self.full + '{{' + key + '=' + wrong + '}}'
                with self.assertRaisesRegex(ValueError, re.escape(key)):
                    validate(invalid, self.facts)
                self.assertIn('value', [e['type'] for e in diagnose(invalid, self.facts)[0]])

    def test_simultaneous_failures(self):
        text = self.stub.replace('{{sx1.status}}','').replace('propranolol_target.png','wrong.png')
        text += ('{{ds.DS02=CPK}} {{ds.DS10=CPK}} {{bad.key}} {{drfp.mae=19.86 %}}\n'
                 '| 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |\n전체 수율 98.0%\n{{x=}}\n')
        result = expand(text,self.facts)
        issues, _ = diagnose(result,self.facts)
        types = [e['type'] for e in issues]
        self.assertEqual(types.count('value'),3)
        self.assertTrue({'unknown','missing-core','asset-path','columns','bare','overall-yield','official','braces'} <= set(types))
        self.assertIn('{{drfp.mae=19.86 %}}',result)
        with tempfile.TemporaryDirectory() as d, contextlib.redirect_stdout(io.StringIO()):
            source, out = Path(d)/'fixture.md', Path(d)/'out.md'
            source.write_text(text,encoding='utf8')
            self.assertFalse(resolve(source,out))
            self.assertFalse(out.exists())
            self.assertEqual(source.read_text('utf8'),text)

    def test_context_even_when_official_passes(self):
        for bad in ['S2 {{ask.S1.1.score}}','Parrot {{ask.S1.1.temp}}',
                    'S2 {{az.S1.policy}}', 'S1 {{ae.S2}}',
                    'DB 수록 MP {{epi.propranolol.mp.cas}}','후보 6 {{az.score}}',
                    '{{drfp.S1.diagnostic}}(나무 표준편차)','{{az.score}} K',
                    '이소프로필아민 {{epi.propranolol.mp.db}}','온도 범위 {{epi.isopropylamine.bp.abs}} 이상 상회']:
            with self.subTest(bad=bad):
                text = self.full + expand(bad,self.facts)
                validate(text,self.facts)
                self.assertTrue(diagnose(text,self.facts)[0])

    def test_official_negatives(self):
        for old,new in [('## 참고문헌','## x'), ('# TEST','## TEST'), ('---','--'),
                        ('| x | y |','| x | y | z |'), ('| x | y |',''), ('{{az.rank=3}}',''),
                        ('단일',''), ('![FIG-1 ','![FIG-2 '), ('{{sx2.http=HTTP 400}}','HTTP 400')]:
            with self.subTest(change=old):
                text = self.full.replace(old,new)
                self.assertTrue(diagnose(text,self.facts)[0])

    def test_solar01_format_regressions(self):
        # Positive: TAB-3 agents + plain-text abbreviation, 3-part versions, adjacent substance context
        ok_stub = self.stub.replace('{{ask.S1.1.agents}}', '{{ask.S1.1.agents}} (DMF·물·NaH)')
        ok_stub += ('AiZynthFinder v4.4.1, RDKit 2023.09.6, SynthEx v0.1.0, DRFP v0.2.6, MOPAC v23.2.5, Client 25.1.0\n'
                    '프로프라놀롤 {{pm.propranolol.gap}}, 1-나프톨 {{pm.1_naphthol.gap}}, '
                    '1-나프틸 글리시딜 에터 {{pm.1_naphthyl_glycidyl_ether.gap}}\n')
        ok_full = expand(ok_stub, self.facts)
        issues, review = diagnose(ok_full, self.facts)
        self.assertFalse(issues)
        self.assertTrue(review)

        # Negative: solar-01 failure patterns must remain strictly rejected
        cases = [
            ('{{ask.S1.1.agents}}', '{{ask.S1.1.names}}', 'conditions-row'),
            ('{{ask.S1.1.agents}}', '{{ask.S1.1.agents}} {{ask.S1.1.names}}', 'conditions-row'),
            ('{{par.S1.2.temp}}', '미예측', 'conditions-row'),
            ('[TAB-4 ', '### 표 3: 반응 단계별 수율 예측 결과 및 적용 가능성\n[TAB-4 ', 'yield-section'),
            ('최대 유사도', '최대 Tanimoto 유사도', 'yield-header'),
            ('{{epi.1_naphthyl_glycidyl_ether.logkow.db}}', 'N/A', 'epi-row'),
            ('| 프로프라놀롤 (자유염기) |', '| 프로프라놀롤(자유염기) |', 'epi-row'),
            ('{{az2.iterations}}', '{{az1.iterations}}', 'academic'),
        ]
        for old, new, kind in cases:
            with self.subTest(kind=kind, old=old):
                errs, _ = diagnose(expand(self.stub.replace(old, new), self.facts), self.facts)
                self.assertIn(kind, [e['type'] for e in errs])

        for line, kind in [
            ('{{yieldbert.control_max_error}}%p', 'unit'),
            ('{{epi.propranolol.bcf}}(L/kg 습중량)', 'unit'),
            ('{{epi.propranolol.baf}}(L/kg 습중량)', 'unit'),
            ('트리 간 표준편차(tree_prediction_std_pp)', 'yield-internal'),
            ('2단계 경로와 0.0 Unrecognized', 'bare'),
            ('버전 1.0-cpu 및 HTTP 200', 'bare'),
            ('평균 절대차 0.31 및 CAS 90-15-3', 'bare'),
            ('오프라인 검증 424개 등록 키', 'bare'),
        ]:
            with self.subTest(line=line):
                errs, _ = diagnose(self.full + expand(line, self.facts), self.facts)
                self.assertIn(kind, [e['type'] for e in errs])

    def _write_auto_sections(self, root):
        manifest = {r['asset_id']: r['file_path'] for r in rows('report_asset_manifest', VALIDATION)}
        prose_keys = sorted(PROSE_CORE)
        sec1 = [
            '# 합성 테스트 제목',
            '## 배경·방법·역합성',
            ' / '.join(TOPICS),
            ' '.join('{{' + k + '}}' for k in prose_keys[:23]),
            f"![FIG-1 TEST]({manifest['FIG-1']})",
            f"[TAB-8 TEST]({manifest['TAB-8']})",
            '| 도구 | 요약 |',
            '| --- | --- |',
            '| AiZynthFinder | 테스트 |',
            f"![FIG-2 TEST]({manifest['FIG-2']})",
            f"![FIG-3 TEST]({manifest['FIG-3']})",
        ]
        sec2 = [
            '## 조건·수율',
            ' '.join('{{' + k + '}}' for k in prose_keys[23:34]),
            '{{TABLE:TAB-3}}',
            '### ' + ye.SECTION,
            '{{TABLE:TAB-4}}',
        ]
        sec3 = [
            '## PM7·입체·물성',
            'MOPAC 버전 23.2.5에서 실행하였다.',
            ' '.join('{{' + k + '}}' for k in prose_keys[34:]),
            '{{TABLE:TAB-5}}',
            f"![FIG-6 TEST]({manifest['FIG-6']})",
            f"![FIG-7 TEST]({manifest['FIG-7']})",
            '{{TABLE:TAB-6}}',
            f"![FIG-8 TEST]({manifest['FIG-8']})",
            f"![FIG-9 TEST]({manifest['FIG-9']})",
        ]
        sec4 = [
            '## 통합·결론·참고문헌',
            '{{TABLE:TAB-1}}',
            '- validation/model_execution_summary.csv',
        ]
        for idx, lines in enumerate((sec1, sec2, sec3, sec4), 1):
            (root / f'{idx:02}.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')

    def test_auto_tables_contract_and_data_match(self):
        expected_rows = {'TAB-1': 6, 'TAB-3': 12, 'TAB-4': 4, 'TAB-5': 5, 'TAB-6': 5}
        for tid in AUTO_TABLES:
            with self.subTest(table=tid):
                lines, src = render_table(tid)
                self.assertTrue((PROJECT / src).is_file())
                self.assertEqual(len(lines) - 3, expected_rows[tid])
                expanded = expand('\n'.join(lines), self.facts)
                self.assertNotIn('{{' + tid, expanded)
                # Every key inside generated table must resolve to a valid registered fact.
                for m in re.finditer(r'\{\{([A-Za-z0-9_.]+)=([^{}\n]+)\}\}', expanded):
                    self.assertEqual(m.group(2), self.facts[m.group(1)].display())
        # Verify missing/unpredicted handling specifically
        t3_exp = expand('\n'.join(render_table('TAB-3')[0]), self.facts)
        self.assertEqual(t3_exp.count('=미예측}}'), 6)
        t4_exp = expand('\n'.join(render_table('TAB-4')[0]), self.facts)
        self.assertEqual(t4_exp.count('| — | — | 적용 불가 |'), 2)
        t6_exp = expand('\n'.join(render_table('TAB-6')[0]), self.facts)
        self.assertIn('| 프로프라놀롤 (자유염기) |', t6_exp)
        self.assertIn('{{epi.1_naphthyl_glycidyl_ether.logkow.db=N/A}}', t6_exp)
        self.assertIn('{{epi.1_naphthyl_glycidyl_ether.watersol.db=N/A}}', t6_exp)

        # Full end-to-end auto-table assembly + resolve + official validate on synthetic 4-section fixture
        with tempfile.TemporaryDirectory() as d, contextlib.redirect_stdout(io.StringIO()):
            root = Path(d)
            self._write_auto_sections(root)
            out = root / 'assembled.md'
            self.assertTrue(resolve(root, out))
            text = out.read_text('utf-8')
            _, seen, used, _ = validate_file(out, self.facts)
            self.assertTrue(CORE <= seen)
            self.assertTrue(ESSENTIAL <= used)
            self.assertIn('TAB-1', used)
            self.assertNotIn('{{TABLE:', text)
            self.assertNotIn('{{az.score=', text)
            self.assertIn('0.994040', text)

    def test_auto_table_markers_prose_separation_and_line_mapping(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            self._write_auto_sections(root)

            # 1) Line mapping across auto-expanded tables: inject bare CAS in 03.md:2
            s3 = root / '03.md'
            orig_s3 = s3.read_text('utf-8')
            s3.write_text(orig_s3.replace('23.2.5에서 실행하였다.', 'CAS 90-15-3을 직접 적었다.'), encoding='utf-8')
            text, locs, origins, marker_issues = prepare_source(root, self.facts)
            issues, _ = diagnose(text, self.facts, origins=origins, marker_issues=marker_issues)
            bare_issue = next(i for i in issues if i['type'] == 'bare')
            self.assertEqual(bare_issue['source_line'], 2)
            self.assertTrue(bare_issue['source_file'].endswith('03.md'))
            self.assertGreater(bare_issue['merged_line'], 35)  # shifted past expanded TAB-3 & TAB-4
            self.assertIn('90-15-3', bare_issue['excerpt'])
            self.assertIn('episuite_input_molecules.csv', bare_issue['example'])
            off_issue = next(i for i in issues if i['type'] == 'official')
            self.assertEqual(off_issue['source_line'], 2)
            self.assertEqual(off_issue['merged_line'], bare_issue['merged_line'])
            s3.write_text(orig_s3, encoding='utf-8')

            # 2) Auto-table origin reporting (yield-section error right at {{TABLE:TAB-4}})
            s2 = root / '02.md'
            orig_s2 = s2.read_text('utf-8')
            s2.write_text(orig_s2.replace('### ' + ye.SECTION, '### 잘못된 소제목'), encoding='utf-8')
            text, locs, origins, marker_issues = prepare_source(root, self.facts)
            issues, _ = diagnose(text, self.facts, origins=origins, marker_issues=marker_issues)
            ys = next(i for i in issues if i['type'] == 'yield-section')
            self.assertIn('자동표 TAB-4', ys['origin'])
            self.assertIn('yield_applicability_comparison.csv', ys['origin'])
            self.assertEqual(ys['source_line'], 5)
            s2.write_text(orig_s2, encoding='utf-8')

            # 3) Missing marker, duplicate marker, inline marker, unsupported marker
            s2.write_text(orig_s2.replace('{{TABLE:TAB-3}}\n', ''), encoding='utf-8')
            text, _, origins, mi = prepare_source(root, self.facts)
            issues, _ = diagnose(text, self.facts, origins=origins, marker_issues=mi)
            self.assertIn('missing-asset', [i['type'] for i in issues])

            s2.write_text(orig_s2 + '{{TABLE:TAB-3}}\n문장 {{TABLE:TAB-5}}\n{{TABLE:TAB-8}}\n', encoding='utf-8')
            text, _, origins, mi = prepare_source(root, self.facts)
            issues, _ = diagnose(text, self.facts, origins=origins, marker_issues=mi)
            tm = [i for i in issues if i['type'] == 'table-marker']
            self.assertEqual(len(tm), 3)
            s2.write_text(orig_s2, encoding='utf-8')

            # 4) Auto-tables must NOT satisfy prose-required academic keys or topics alone
            s1 = root / '01.md'
            orig_s1 = s1.read_text('utf-8')
            # Remove az.score from prose (still present in auto TAB-1) and remove '적용 불가' from prose (still in auto TAB-4)
            s1.write_text(orig_s1.replace('{{az.score}}', '').replace('적용 불가', ''), encoding='utf-8')
            text, _, origins, mi = prepare_source(root, self.facts)
            issues, _ = diagnose(text, self.facts, origins=origins, marker_issues=mi)
            self.assertIn(('prose-required', 'az.score'), [(i['type'], i['actual']) for i in issues])
            self.assertIn(('prose-topic', '적용 불가'), [(i['type'], i['expected']) for i in issues])
            s1.write_text(orig_s1, encoding='utf-8')

    def test_solar02_context_and_dup_value_regressions(self):
        # Run 1 vs Run 2 mismatch (caught from solar-02 01.md:46)
        errs, _ = diagnose(self.full + expand('Run 2는 반복 횟수 {{az1.iterations}}회를 적용하였다.', self.facts), self.facts)
        self.assertIn('context', [e['type'] for e in errs])
        errs_ok, _ = diagnose(self.full + expand('Run 2는 반복 횟수 {{az2.iterations}}회를 적용하였다.', self.facts), self.facts)
        self.assertFalse(errs_ok)

        # Parenthesized duplicate value right after key (caught from solar-02 01.md:56)
        for bad in ['{{sx1.status}}(ok)', '{{sx1.verdict}}(excellent)', '{{sx2.status}}(review_failed)',
                    '{{sx2.verdict}}(infeasible)', '{{par.S1.1.temp}}(미예측)']:
            with self.subTest(bad=bad):
                errs, _ = diagnose(self.full + expand(bad, self.facts), self.facts)
                self.assertIn('dup-value', [e['type'] for e in errs])

        # Plain-text Korean short label after SMILES key must remain allowed
        errs_ok2, _ = diagnose(self.full + expand('{{ask.S1.1.agents}} (DMF·물·NaH)', self.facts), self.facts)
        self.assertFalse(errs_ok2)

    def test_skill_links_stop_rule_and_key_guide_sync(self):
        skill_dir = PROJECT / 'skill/synthesis-report'
        skill_text = (skill_dir / 'SKILL.md').read_text('utf-8')
        # All markdown links in SKILL.md must exist
        links = re.findall(r'\[[^\]\n]+\]\((references/[^()\n]+)\)', skill_text)
        self.assertGreaterEqual(len(links), 15)
        for rel in links:
            self.assertTrue((skill_dir / rel).is_file(), f'missing link: {rel}')
        # Stop rules, 22-page target / 23-page ceiling, no -S on md_to_docx.py, review-output fallback, solar-08 next path, and no-.py-inspection rule preserved
        self.assertIn('최대 2회', skill_text)
        self.assertIn('즉시 중단', skill_text)
        self.assertIn('--review-output', skill_text)
        self.assertIn('validation_summary.md', skill_text)
        self.assertIn('학술적 자동 검증 상태', skill_text)
        self.assertIn('파일 생성 성공 여부', skill_text)
        self.assertIn('.py', skill_text)
        self.assertIn('22쪽 이내', skill_text)
        self.assertIn('23쪽', skill_text)
        self.assertIn('report/solar-05/', skill_text)
        self.assertIn('report/solar-08/', skill_text)
        self.assertNotIn('-S skill/synthesis-report/scripts/md_to_docx.py', skill_text)
        self.assertNotIn('20쪽', skill_text)
        self.assertNotIn('20페이지', skill_text)
        converter_text = (skill_dir / 'scripts/md_to_docx.py').read_text('utf-8')
        self.assertIn('MAX_PAGES = 23', converter_text)
        self.assertIn('RECOMMENDED_MAX_PAGES = 22', converter_text)

        # Every `{{key}}` → `display` entry in key-guide.md must match build_facts() exactly
        guide = (skill_dir / 'references/key-guide.md').read_text('utf-8')
        pairs = re.findall(r'`\{\{([A-Za-z0-9_.]+)\}\}`\s*→\s*`([^`\n]+)`', guide)
        self.assertGreaterEqual(len(pairs), len(PROSE_CORE))
        listed = {k for k, _ in pairs}
        self.assertTrue(PROSE_CORE <= listed, 'missing PROSE_CORE in key-guide.md: ' + str(PROSE_CORE - listed))
        for key, shown in pairs:
            self.assertIn(key, self.facts)
            self.assertEqual(shown, self.facts[key].display(), f'key-guide mismatch for {key}')

    def test_21_2_review_regressions(self):
        # Negative patterns found in 21/21-2 review must be caught cleanly
        bad_lines = [
            ('프로프라놀롤 녹는점({{epi.propranolol.mp.cas}})은 출처·직접 측정 여부가 미확인이다.', 'context'),
            ('DS03에서 1-나프톨과 에피클로로히드린의 결합 관계를 확인하였다.', 'ds-interpretation'),
            ('반응물 쪽과 생성물 쪽それぞれの 부분구조를 비교하였다.', 'foreign-script'),
            ('PM7은 원자가전자 중심의 NNDO 계열 반경험적 방법이다.', 'typo'),
            ('DR FP 지문과 CASP 조회 및 실험 화면을 비교하였다.', 'typo'),
            ('1-나프톨 O1 `{{pm.1_naphthol.O1}}` e로 관찰된다.', 'markdown-markup'),
            ('NLM DailyMed, *PROPRANOLOL HYDROCHLORIDE tablet*, DESCRIPTION.', 'markdown-markup'),
            ('상세 비교표는 04절에 배치하고 표 수치를 산문으로 반복하지 않는다.', 'meta-instruction'),
            ('그림 8과 그림 9에 물성 비교를 제시하였다.', 'figure-number'),
            ('그림 6은 S1 단계에서 DS04를 보여준다.', 'figure-number'),
            ('상세 비교는 표 6에 정리하였다.', 'table-number'),
            ('고체 출발물질(1-나프톨, 에피클로로히드린)의 용해를 검토하였다.', 'epi-interpretation'),
            ('에피클로로히드린은 상온에서 고체이다.', 'epi-interpretation'),
            ('DRFP 지문 길이는 등록 키를 통해 근거 자료와 연결된다. 원시 숫자로 쓰지 않는다.', 'meta-instruction'),
            ('표시값에 단위 e가 포함되어 키를 백틱으로 감싸지 않는다.', 'meta-instruction'),
            ('표 4의 수치를 산문에서 반복하지 않는다.', 'meta-instruction'),
            ('그림 4(FIG-6)는 에피클로로히드린 단독 구조이다.', 'internal-id'),
        ]
        for line, expected_type in bad_lines:
            with self.subTest(expected=expected_type, line=line):
                errs, _ = diagnose(self.full + expand(line, self.facts), self.facts)
                self.assertIn(expected_type, [e['type'] for e in errs])

        # Caption-specific regressions: FIG-1 점선, FIG-3 좌·우/점선, FIG-6 1-나프톨
        for old, new, kind in [
            ('FIG-1 TEST', 'FIG-1 점선은 구조 특징을 나타낸다.', 'figure-caption'),
            ('FIG-3 TEST', 'FIG-3 전략 1(왼쪽)과 점선 화살표', 'figure-caption'),
            ('FIG-6 TEST', 'FIG-6 1-나프톨과 에피클로로히드린 비교', 'ds-panel'),
        ]:
            with self.subTest(caption=new):
                errs, _ = diagnose(self.full.replace(old, new), self.facts)
                self.assertIn(kind, [e['type'] for e in errs])

        # Positive patterns from 21-2 corrections must pass with 0 errors
        ok_lines = [
            '프로프라놀롤의 DB 수록 녹는점({{epi.propranolol.mp.db}})은 출처와 직접 측정 여부가 미확인이며, MPBPWIN 예측값({{epi.propranolol.mp.cas}})과 큰 차이를 보인다.',
            '그림 4는 S1 단계 친전자체인 에피클로로히드린의 구조로, DS03은 에피클로로히드린 단독 공·막대 결합 관계다.',
            '그림 7은 ASKCOS 예측 온도와 이소프로필아민 순물질 끓는점을 대조한 것이다.',
            'PM7은 NDDO 계열 반경험적 방법이며 부분 전하는 1-나프톨 O1 {{pm.1_naphthol.O1}}이다.',
            'MOPAC 계산 원문: results/propranolol/raw/mopac/*.out',
            '중국 공개특허 CN113511979A, 一种普萘洛尔的合成方法与应用, 초록.',
            '상온(섭씨 25도, 1기압) 순물질 기준으로 1-나프톨은 고체, 에피클로로히드린은 액체이며 녹는점만으로 용해도를 판단하지 않는다.',
        ]
        for line in ok_lines:
            with self.subTest(ok=line):
                errs, _ = diagnose(self.full + expand(line, self.facts), self.facts)
                self.assertFalse(errs, f'unexpected error on valid line: {errs}')

        # Missing {{TABLE:TAB-1}} in auto-table workflow must be flagged
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            self._write_auto_sections(root)
            s4 = root / '04.md'
            s4.write_text(s4.read_text('utf-8').replace('{{TABLE:TAB-1}}\n', ''), encoding='utf-8')
            text, _, origins, mi = prepare_source(root, self.facts)
            errs, _ = diagnose(text, self.facts, origins=origins, marker_issues=mi)
            self.assertIn(('missing-asset', 'TAB-1'), [(e['type'], e['actual']) for e in errs])

    def test_23_14_core_error_regressions(self):
        # 1. MOPAC 5-molecule range errors (all 5 wrong pairs from solar-06 p.4)
        bad_pm_ranges = [
            '생성열({{pm.propranolol.hof}}~{{pm.isopropylamine.hof}})',
            'HOMO({{pm.propranolol.homo}}~{{pm.1_naphthol.homo}})',
            'LUMO({{pm.epichlorohydrin.lumo}}~{{pm.isopropylamine.lumo}})',
            '간격({{pm.1_naphthol.gap}}~{{pm.epichlorohydrin.gap}})',
            '쌍극자({{pm.isopropylamine.dipole}}~{{pm.propranolol.dipole}})',
        ]
        for line in bad_pm_ranges:
            with self.subTest(bad_range=line):
                errs, _ = diagnose(self.full + expand(line, self.facts), self.facts)
                self.assertIn('pm-range', [e['type'] for e in errs])

        # Exact deterministic min~max ranges across all 5 molecules must pass
        ok_pm_ranges = (
            '생성열({{pm.propranolol.hof}}~{{pm.1_naphthol.hof}}), '
            'HOMO({{pm.epichlorohydrin.homo}}~{{pm.propranolol.homo}}), '
            'LUMO({{pm.1_naphthol.lumo}}~{{pm.isopropylamine.lumo}}), '
            '간격({{pm.propranolol.gap}}~{{pm.isopropylamine.gap}}), '
            '쌍극자({{pm.epichlorohydrin.dipole}}~{{pm.propranolol.dipole}})'
        )
        errs_pm_ok, _ = diagnose(self.full + expand(ok_pm_ranges, self.facts), self.facts)
        self.assertFalse(errs_pm_ok, f'valid pm range flagged: {errs_pm_ok}')

        # 2. Candidate score contradiction, scientific terms, key semantics, meta-instructions, leading dup, duplicate heading
        bad_cases = [
            ('모든 후보의 상태 점수가 {{az.score}}로 같은 것은 재고 충족이 공통 조건임을 보여 준다.', 'candidate'),
            ('물-NaH의 발열·수소화 위험과 DMF-NaH의 열폭주 위험이 보고되어 있다.', 'typo'),
            ('생성열이 PMF7 기준이며 전자 반발 적분을 Approxim이션하고 수용도 예측값을 비교하였다.', 'typo'),
            ('이 실행은 전략 {{sx1.steps}}개로 진행했으며 단계를 완료하였다.', 'context'),
            ('ASKCOS는 반응물 쪽 전체와 생성물 쪽 각각의 원자 주변 부분구조를 반경 3의 {{drfp.bits}}비트 Morgan 지문으로 변환한다.', 'context'),
            ('이소프로필아민은 DB 수록 끓는점이 상온보다 낮은 편이어서 저비점 액체이다.', 'epi-interpretation'),
            ('Critic 검토에서 ok({{sx1.status}}) 판정을 받았고 전략 2는 review_failed({{sx2.status}})로 기록되었다.', 'dup-value'),
            ('{{yieldbert.train}}건은 등록 키로 근거와 연결한다.', 'meta-instruction'),
            ('표 수치는 산문에서 반복하지 않는다.', 'meta-instruction'),
            ('이 물질명은 본문 최초 언급에서 프로프라놀롤(Propranolol)으로 한 번만 표기하고 이후 한글명만 쓴다.', 'meta-instruction'),
            ('지문 길이와 트리 수는 원시 숫자나 한글 대신 등록 키로 서술한다.', 'meta-instruction'),
            ('표시값에 이미 %p가 포함되어 있으므로 뒤에 %p를 덧붙이지 않는다.', 'meta-instruction'),
            ('표시값에 단위 e가 포함되어 있으므로 추가 표기를 덧붙이지 않는다.', 'meta-instruction'),
            ('본문에서는 시각화 화면이라는 용어를 사용한다.', 'meta-instruction'),
            ('최종 배치 표·그림 번호는 변환기가 부여하는 표 1~표 6, 그림 1~그림 7만 사용했다.', 'meta-instruction'),
            ('각 실행의 반복 횟수 키는 각각 {{az1.iterations}}, {{az2.iterations}}이다.', 'meta-instruction'),
        ]
        for line, expected_type in bad_cases:
            with self.subTest(expected=expected_type, line=line):
                errs, _ = diagnose(self.full + expand(line, self.facts), self.facts)
                self.assertIn(expected_type, [e['type'] for e in errs])

        # Duplicate heading detection
        dup_heading_doc = self.full + '\n### 수율 예측 결과 및 모델 적용 한계\n중복 소제목 시험\n'
        errs_dh, _ = diagnose(dup_heading_doc, self.facts)
        self.assertIn('duplicate-heading', [e['type'] for e in errs_dh])

        # Normal academic sentences must NOT trigger false positives
        ok_academic = [
            '후보 1~5(두 단계)는 상태 점수가 {{az.score}}로 동일하나 후보 6(세 단계)은 {{cand.6.score}}로 다르다.',
            '물과 NaH의 접촉은 발열 및 가연성 수소 발생 위험이 있으며 DMF–NaH는 열분해 위험이 보고되어 있다.',
            'SynthEx는 두 전략으로 진행했고 전략 1은 핵심 {{sx1.steps}}단계로 구성된다.',
            'DRFP+Random Forest는 DRFP {{drfp.bits}}비트 이진 지문과 결정트리 {{drfp.trees}}개의 산술평균으로 회귀한다.',
            '이소프로필아민의 DB 수록 끓는점 {{epi.isopropylamine.bp.db}}은 상온(섭씨 25도, 1기압)보다 높은 저비점 액체이다.',
            '실제 수행한 검증은 오프라인 자동 검증으로, 등록 키·필수 항목·자산·근거 사본 대조를 포함한다.',
            'Critic 검토에서 전략 1은 {{sx1.status}} 판정을 받았고 전략 2는 {{sx2.status}}로 기록되었다.',
        ]
        for line in ok_academic:
            with self.subTest(ok=line):
                errs, _ = diagnose(self.full + expand(line, self.facts), self.facts)
                self.assertFalse(errs, f'false positive on academic prose: {errs}')

        # README.md and SKILL.md page-limit sync + solar-07 auto-selection reference
        skill_text = (PROJECT / 'skill/synthesis-report/SKILL.md').read_text('utf-8')
        readme_text = (PROJECT / 'README.md').read_text('utf-8')
        self.assertIn('report/solar-07/', skill_text)
        self.assertIn('progress.md', skill_text)
        self.assertIn('23쪽', readme_text)
        self.assertNotIn('22쪽', readme_text)

    def test_23_16_solar03_regressions(self):
        # 1. Output path rule: max existing number + 1 (no gap-filling)
        skill_text = (PROJECT / 'skill/synthesis-report/SKILL.md').read_text('utf-8')
        self.assertIn('기존 최대 번호 + 1', skill_text)
        self.assertIn('최초 빈 번호', skill_text)
        self.assertIn('report/solar-07/', skill_text)

        # 2. Candidate score accuracy vs leaked writing instruction (separate judgement)
        meta_cand = '후보 1~5는 {{az.score}}이고 후보 6은 {{cand.6.score}}이다. 모든 후보의 상태 점수가 같다고 서술하지 않는다.'
        errs_meta, _ = diagnose(self.full + expand(meta_cand, self.facts), self.facts)
        types_meta = [e['type'] for e in errs_meta]
        self.assertIn('meta-instruction', types_meta)
        self.assertNotIn('candidate', types_meta)

        for bad_cand in [
            '모든 후보의 상태 점수가 {{az.score}}로 같다.',
            '모든 후보의 상태 점수가 {{az.score}}로 같은 것은 재고 충족 때문이다.',
        ]:
            with self.subTest(bad_cand=bad_cand):
                errs, _ = diagnose(self.full + expand(bad_cand, self.facts), self.facts)
                self.assertIn('candidate', [e['type'] for e in errs])

        for ok_cand in [
            '후보 1~5는 {{az.score}}로 동점이고 후보 6은 {{cand.6.score}}로 다르다.',
            '후보 1~5만 {{az.score}}이고 후보 6은 {{cand.6.score}}이므로 모든 후보의 상태 점수가 같지는 않다.',
        ]:
            with self.subTest(ok_cand=ok_cand):
                errs, _ = diagnose(self.full + expand(ok_cand, self.facts), self.facts)
                self.assertFalse(errs, f'unexpected error on valid candidate prose: {errs}')

        # 3. Run 1 / Run 2 comparison allowed vs actual key mixup strictly blocked
        tab8_ok = (
            '[TAB-8 TEST](validation/model_execution_summary.csv)\n'
            '| 분석 도구 | 분석 목적 | 주요 결과 | 주요 한계 |\n'
            '| --- | --- | --- | --- |\n'
            '| AiZynthFinder | 역합성 경로 탐색·비교 | 두 번 실행하여 {{az1.routes}}·{{az2.routes}}개 경로, '
            '{{az1.solved}}·{{az2.solved}}개 해결 기록. | Run 1 기본 ZINC에 에피클로로히드린 누락. |'
        )
        ok_tab8_doc = self.stub.replace(
            '[TAB-8 TEST](validation/model_execution_summary.csv)\n| a | b |\n| --- | --- |\n| x | y |',
            tab8_ok,
        )
        self.assertFalse(diagnose(expand(ok_tab8_doc, self.facts), self.facts)[0])

        for ok_run in [
            'Run 1·2 각각 {{az1.routes}}·{{az2.routes}}개 경로 중 {{az1.solved}}·{{az2.solved}}개 해결을 얻었다.',
            'Run 1({{az1.routes}}개)과 Run 2({{az2.routes}}개)에서 각각 {{az1.solved}}개와 {{az2.solved}}개 해결을 얻었다.',
            'Run 1과 Run 2에서 각각 {{az1.routes}}개와 {{az2.routes}}개 경로, {{az1.solved}}개와 {{az2.solved}}개 해결을 얻었다.',
            'Run 1에서 {{az1.routes}}개 경로를 얻었고, 두 번째 실행에서는 {{az2.routes}}개 경로를 얻었다.',
        ]:
            with self.subTest(ok_run=ok_run):
                errs, _ = diagnose(self.full + expand(ok_run, self.facts), self.facts)
                self.assertFalse(errs, f'false positive on valid Run comparison: {errs}')

        for bad_run in [
            'Run 1에서 {{az2.routes}}개 경로를 얻었다.',
            'Run 1에서 {{az1.routes}}개 경로와 {{az2.solved}}개 해결을 얻었다.',
            'Run 2에서 {{az1.solved}}개 해결 경로를 얻었다.',
            'Run 2는 반복 횟수 {{az1.iterations}}회를 적용하였다.',
        ]:
            with self.subTest(bad_run=bad_run):
                errs, _ = diagnose(self.full + expand(bad_run, self.facts), self.facts)
                self.assertIn('context', [e['type'] for e in errs])

        for bad_row in [
            '| AiZynthFinder | 역합성 | Run 1은 {{az2.routes}}개, Run 2는 {{az1.routes}}개 | 한계 |',
            '| Run 1 | 역합성 | {{az2.routes}}개 경로 | 한계 |',
        ]:
            with self.subTest(bad_row=bad_row):
                bad_tab8_doc = self.stub.replace(
                    '[TAB-8 TEST](validation/model_execution_summary.csv)\n| a | b |\n| --- | --- |\n| x | y |',
                    '[TAB-8 TEST](validation/model_execution_summary.csv)\n| 분석 도구 | 목적 | 주요 결과 | 한계 |\n| --- | --- | --- | --- |\n' + bad_row,
                )
                errs, _ = diagnose(expand(bad_tab8_doc, self.facts), self.facts)
                self.assertIn('context', [e['type'] for e in errs])

        # 4. DS FIG-6 caption: accurate negation of 1-naphthol allowed, panel errors still blocked
        for ok_fig6 in [
            'FIG-6 에피클로로히드린의 클로로메틸기와 에폭사이드 말단 비교. 세 패널 모두 S1 친전자체인 에피클로로히드린 단독 구조이며 1-나프톨은 포함되지 않는다.',
            'FIG-6 에피클로로히드린 단독 구조(1-나프톨 미포함).',
            'FIG-6 에피클로로히드린 단독 구조이며 1-나프톨을 포함하지 않는다.',
        ]:
            with self.subTest(ok_fig6=ok_fig6):
                errs, _ = diagnose(self.full.replace('FIG-6 TEST', ok_fig6), self.facts)
                self.assertFalse(errs, f'false positive on valid FIG-6 caption: {errs}')

        for old, bad_fig in [
            ('FIG-6 TEST', 'FIG-6 1-나프톨과 에피클로로히드린 비교'),
            ('FIG-6 TEST', 'FIG-6 1-나프톨을 포함하며 1-나프톨은 포함되지 않는다.'),
            ('FIG-6 TEST', 'FIG-6 DS05와 에피클로로히드린 비교'),
            ('FIG-6 TEST', 'FIG-6 에피클로로히드린 반응 화살표'),
            ('FIG-7 TEST', 'FIG-7 에피클로로히드린과 중간체'),
        ]:
            with self.subTest(bad_fig=bad_fig):
                errs, _ = diagnose(self.full.replace(old, bad_fig), self.facts)
                self.assertIn('ds-panel', [e['type'] for e in errs])

    def test_review_output_halt_policy_and_verdict_separation(self):
        # 1. Valid auto-table sections: normal strict mode and review-output mode both PASS without review banner
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            sec = root / 'sections'
            sec.mkdir()
            self._write_auto_sections(sec)

            strict_out = root / 'strict_report.md'
            with contextlib.redirect_stdout(io.StringIO()):
                ok = resolve(sec, strict_out)
            self.assertTrue(ok)
            self.assertTrue(strict_out.is_file())
            self.assertNotIn(REVIEW_NOTICE_PREFIX, strict_out.read_text('utf-8'))

            review_dir = root / 'pass_review'
            review_out = review_dir / 'report.md'
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                code, info = resolve_report(sec, review_out, review_output=True)
            self.assertEqual(code, 0)
            self.assertEqual(info['academic_status'], 'PASS')
            self.assertEqual(info['artifact_status'], 'VERIFIED_CREATED')
            self.assertTrue(review_out.is_file())
            self.assertNotIn(REVIEW_NOTICE_PREFIX, review_out.read_text('utf-8'))
            summary_text = (review_dir / 'validation_summary.md').read_text('utf-8')
            self.assertIn('PASS', summary_text)
            self.assertIn('최종 검증본 report.md 생성 완료', summary_text)

        # 2. Sections with remaining scientific + unresolved marker errors:
        #    - strict mode MUST still reject (no weakening)
        #    - review-output mode MUST return code 2 (not 0/PASS), mark unverified banner, keep unresolved key verbatim,
        #      and record location, type, cause, and scientific impact scope in validation_summary.md
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            sec = root / 'sections'
            sec.mkdir()
            self._write_auto_sections(sec)
            s3 = sec / '03.md'
            s3.write_text(
                s3.read_text('utf-8')
                + '\n이소프로필아민의 끓는점은 상온보다 낮다. 미해결 표식 {{nonexistent.metric}} 및 CAS 90-15-3.\n',
                encoding='utf-8',
            )

            strict_out = root / 'strict_fail.md'
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertFalse(resolve(sec, strict_out))
            self.assertFalse(strict_out.exists())

            out_dir = root / 'fail_review'
            rev_out = out_dir / 'report.md'
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                code, info = resolve_report(sec, rev_out, review_output=True)
            out_log = buf.getvalue()
            self.assertEqual(code, 2)
            self.assertEqual(info['academic_status'], 'FAIL')
            self.assertEqual(info['artifact_status'], 'REVIEW_DRAFT_CREATED')
            self.assertIn('VALIDATION: FAIL', out_log)
            self.assertNotIn('VALIDATION: PASS', out_log)
            self.assertTrue(rev_out.is_file())

            md_text = rev_out.read_text('utf-8')
            self.assertIn(REVIEW_NOTICE_PREFIX, md_text)
            self.assertIn('{{nonexistent.metric}}', md_text)  # never fabricated or silently stripped
            # Strict check_numbers.validate() must still reject the review output
            with self.assertRaises(ValueError):
                validate(md_text, self.facts)

            summary_text = (out_dir / 'validation_summary.md').read_text('utf-8')
            self.assertIn('FAIL — 미검증·부분 검증', summary_text)
            self.assertIn('검토용 미검증 report.md 생성 완료', summary_text)
            self.assertIn('epi-interpretation', summary_text)
            self.assertIn('unknown', summary_text)
            self.assertIn('bare', summary_text)
            self.assertIn('과학적 영향 범위', summary_text)
            self.assertIn('03.md:', summary_text)

        # 3. Missing required input or un-assemblable structure -> exit code 1, no report.md, explicit reason in summary
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            sec = root / 'missing_sec'
            sec.mkdir()
            (sec / '01.md').write_text('# 제목\n## 배경\n내용\n', encoding='utf-8')
            out_dir = root / 'impossible'
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                code, info = resolve_report(sec, out_dir / 'report.md', review_output=True)
            self.assertEqual(code, 1)
            self.assertEqual(info['artifact_status'], 'FAILED')
            self.assertFalse((out_dir / 'report.md').exists())
            summary_text = (out_dir / 'validation_summary.md').read_text('utf-8')
            self.assertIn('생성 불가', summary_text)
            self.assertIn('실제 생성 불가 사유', summary_text)

    def test_29_four_scientific_error_regressions(self):
        # Negative: four recurring scientific errors observed in solar-09 must be flagged
        bad_cases = [
            ('Parrot은 S1 상위 세 후보에 대해 2순위 아세톤, 3순위 tert-뷰탄올을 용매로 예측하였다.', 'conditions'),
            ('단일 기상 배좌, 프로프라놀롤 기하 수렴 미확인, 활성화에너지 미제공', 'pm-interpretation'),
            ('두 모델 모두 Buchwald-Hartwig C-N 커플링 반응군을 학습하였으며 목표 반응과 다르다.', 'yield-interpretation'),
            ('내장 AiZynthFinder 확장이 독립 검증 아님, 전략 2 평가 불가', 'interpretation'),
        ]
        for line, expected_type in bad_cases:
            with self.subTest(expected=expected_type, line=line):
                errs, _ = diagnose(self.full + line, self.facts)
                self.assertIn(expected_type, [e['type'] for e in errs])

        # Positive: accurate scientific statements must pass cleanly
        ok_cases = [
            'Parrot은 S1 상위 후보로 물·아세톤·DMF를, S2 상위 후보로 이소프로판올·메탄올·tert-뷰탄올을 제시하였다.',
            '프로프라놀롤은 L-BFGS의 Herbert 종료 기준을 충족하였으며, 기존 파서의 거짓 플래그는 종료 문구 파싱 누락 때문이다.',
            'Yield-BERT는 Buchwald-Hartwig HTE로, DRFP+RF는 AstraZeneca ELN C-N 커플링으로 학습되었다.',
            '전략 2는 Critic 검토가 실패했으나 유지된 경로에 대한 Analyst 평가가 완료되어 infeasible 판정을 받았다.',
        ]
        for line in ok_cases:
            with self.subTest(ok=line):
                errs, _ = diagnose(self.full + line, self.facts)
                self.assertFalse(errs, f'unexpected error on valid scientific statement: {errs}')

    def test_32_auto_bind_discourse_counts_scientific_checks_and_path_protection(self):
        from check_all_errors import auto_bind_line
        from resolve_fact_keys import _guard_output_path

        # 1. Conservative auto-binding of exact, unambiguous, context-verified values
        bind_cases = [
            ('S1 이론적 원자 경제성은 84.6 %이고 S2는 100.0 %다.', ('{{ae.S1=84.6 %}}', '{{ae.S2=100.0 %}}')),
            ('ASKCOS S1 2순위 온도는 18.13 °C이며 3순위는 38.92 °C다.', ('{{ask.S1.2.temp=18.13 °C}}', '{{ask.S1.3.temp=38.92 °C}}')),
            ('1-나프톨 DB 녹는점은 95.00 °C이고 프로프라놀롤 DB 녹는점은 96.00 °C다.', ('{{epi.1_naphthol.mp.db=95.00 °C}}', '{{epi.propranolol.mp.db=96.00 °C}}')),
            ('에피클로로히드린 DB 수용해도는 65,900.00 mg/L다.', ('{{epi.epichlorohydrin.watersol.db=65900.00 mg/L}}',)),
            ('전략 1 타당성 10/10, 친환경성 8/10, 전략 2 오류 HTTP 400 및 타당성 1/10.', ('{{sx1.feasibility=10/10}}', '{{sx1.green=8/10}}', '{{sx2.http=HTTP 400}}', '{{sx2.feasibility=1/10}}')),
            ('1-나프틸 글리시딜 에터 에터 산소 O6(-0.336467 e)과 에폭사이드 산소 O10(-0.333211 e).', ('{{pm.1_naphthyl_glycidyl_ether.O6=-0.336467 e}}', '{{pm.1_naphthyl_glycidyl_ether.O10=-0.333211 e}}')),
        ]
        for raw_line, expected_markers in bind_cases:
            with self.subTest(bind=raw_line):
                bound, cnt = auto_bind_line(raw_line, self.facts)
                self.assertEqual(cnt, len(expected_markers))
                for marker in expected_markers:
                    self.assertIn(marker, bound)
                errs, _ = diagnose(self.full + bound, self.facts)
                self.assertFalse(errs, f'auto-bound line failed diagnose: {errs}')

        # 2. Ambiguous multi-key values, wrong units, wrong values, and cross-molecule mismatches MUST NOT auto-bind
        for no_bind in [
            '상태 점수가 0.994040으로 동일하며 최고점은 0.997629다.',
            '에피클로로히드린과 이소프로필아민의 BCF는 3.16 L/kg 습중량이다.',
            'DRFP+RF MAE는 19.86 %이고 S1 온도는 18.13 K이며 원자 경제성은 84.7 %다.',
            '프로프라놀롤 DB 녹는점은 95.00 °C다.',
        ]:
            with self.subTest(no_bind=no_bind):
                bound, cnt = auto_bind_line(no_bind, self.facts)
                self.assertEqual(cnt, 0, f'should not auto-bind ambiguous/wrong value: {bound}')
                self.assertEqual(bound, no_bind)

        # 3. Benign discourse counts pass; scientific/large counts remain checked
        for ok_line in [
            '6단계 순차 분석과 2단계 핵심 경로, 10점 척도 평가, 2위 후보, 전략 2 경로 검토, 상온 25 °C 기준.',
            '전략 2는 평가 불가 상태가 아니라 Critic 검토 실패 후 Analyst 평가가 완료되었다.',
        ]:
            with self.subTest(ok=ok_line):
                errs, _ = diagnose(self.full + ok_line, self.facts)
                self.assertFalse(errs, f'false positive on valid line: {errs}')

        for bad_line, expected_type in [
            ('이 온도 범위는 후처리에는 타당할 수 있다.', 'conditions'),
            ('두 모델이 공통으로 지목한 극성 비양성자성 용매(DMF, 아세톤)는 유리하다.', 'conditions'),
            ('전략 2 평가 불가', 'interpretation'),
            ('학습·평가 분할에 58종 문자열과 결정트리 1,000개가 존재한다.', 'bare'),
        ]:
            with self.subTest(bad=bad_line):
                errs, _ = diagnose(self.full + bad_line, self.facts)
                self.assertIn(expected_type, [e['type'] for e in errs])

        # 4. Automated next solar-NN path allocation (gap-preserving max + 1) and overwrite/reuse protection
        with tempfile.TemporaryDirectory() as d:
            rep = Path(d) / 'report'
            (rep / 'solar-01').mkdir(parents=True)
            (rep / 'solar-05').mkdir(parents=True)
            self.assertEqual(ctx.next_solar_run(rep).name, 'solar-06')
            created = ctx.init_solar_run(rep)
            self.assertEqual(created.name, 'solar-06')
            self.assertTrue((created / 'sections').is_dir())
            self.assertTrue((created / 'progress.md').is_file())
            self.assertEqual(ctx.next_solar_run(rep).name, 'solar-07')

        # Existing workspace report/solar-01..11 -> next must be report/solar-12, and existing folders must be blocked
        self.assertEqual(ctx.next_solar_run().name, 'solar-12')
        with self.assertRaisesRegex(ValueError, 'no overwriting|protected'):
            _guard_output_path(PROJECT / 'report/solar-10/sections', PROJECT / 'report/solar-01/report.md')
        with self.assertRaisesRegex(ValueError, 'protected'):
            _guard_output_path(PROJECT / 'report/solar-10/sections', PROJECT / 'report/solar-01/new_draft.md')
        with self.assertRaisesRegex(ValueError, 'protected'):
            _guard_output_path(PROJECT / 'report/solar-10/sections', PROJECT / 'report/final-submission/new_draft.md')
        with self.assertRaisesRegex(ValueError, 'mismatch'):
            _guard_output_path(PROJECT / 'report/solar-11/sections', PROJECT / 'report/solar-12/report.md')

    def test_35_stabilization_and_regressions(self):
        # 1. TAB-8 automatic registered caption insertion, duplicate prevention, syntax/scientific checks, single-error uncaptioned table
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            sec = root / 'sections'
            sec.mkdir()
            self._write_auto_sections(sec)
            s1 = sec / '01.md'
            orig_s1 = s1.read_text('utf-8')
            # Remove explicit [TAB-8 ...] caption so Solar writes only the Markdown table body
            no_cap_s1 = orig_s1.replace(
                '[TAB-8 TEST](validation/model_execution_summary.csv)\n| 도구 | 요약 |\n| --- | --- |\n| AiZynthFinder | 테스트 |',
                '| 분석 도구 | 분석 목적 | 주요 결과 | 주요 한계 |\n| --- | --- | --- | --- |\n'
                '| AiZynthFinder | 역합성 | Run 1에서 {{az1.routes}}개 경로 | 한계 |\n'
                '| SynthEx | 전략 | 전략 1 {{sx1.rating}} | 한계 |\n'
                '| ASKCOS | 조건 | S1·S2 추천 | 한계 |\n'
                '| Parrot | 조건 | S1·S2 추천 | 한계 |\n'
                '| Yield-BERT | 수율 | OOD 진단 | 한계 |\n'
                '| DRFP+RF | 수율 | OOD 진단 | 한계 |\n'
                '| MOPAC | PM7 | SCF 수렴 | 한계 |\n'
                '| Discovery Studio | 시각화 | 정성 관찰 | 한계 |\n'
                '| EPI Suite | 물성 | 예측·DB 대조 | 한계 |',
            )
            s1.write_text(no_cap_s1, encoding='utf-8')
            out = root / 'report.md'
            with contextlib.redirect_stdout(io.StringIO()):
                code, info = resolve_report(sec, out, review_output=False)
            self.assertEqual(code, 0)
            self.assertEqual(info['errors'], 0)
            rendered = out.read_text('utf-8')
            self.assertEqual(rendered.count('[TAB-8 '), 1)
            self.assertIn(TABLE_TITLES['TAB-8'], rendered)
            self.assertNotIn('{{az1.routes=107}}', rendered)
            self.assertIn('Run 1에서 107개 경로', rendered)
            validate_file(out, self.facts)
            # Tampering with rendered report.md must be rejected by validate_file()
            out.write_text(rendered.replace('Run 1에서 107개 경로', 'Run 1에서 999개 경로'), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'provenance'):
                validate_file(out, self.facts)

            # Scientific error inside auto-captioned TAB-8 must still be caught
            s1.write_text(no_cap_s1.replace('Run 1에서 {{az1.routes}}개 경로', 'Run 1에서 {{az2.routes}}개 경로'), encoding='utf-8')
            text_bad, _, origins_bad, mi_bad = prepare_source(sec, self.facts)
            errs_bad, _ = diagnose(text_bad, self.facts, origins=origins_bad, marker_issues=mi_bad)
            self.assertIn('context', [e['type'] for e in errs_bad])

            # Broken divider in auto-captioned TAB-8 must still be caught
            s1.write_text(no_cap_s1.replace('| --- | --- | --- | --- |', '| -- | --- | --- | --- |'), encoding='utf-8')
            text_div, _, origins_div, mi_div = prepare_source(sec, self.facts)
            errs_div, _ = diagnose(text_div, self.facts, origins=origins_div, marker_issues=mi_div)
            self.assertIn('divider', [e['type'] for e in errs_div])
            s1.write_text(no_cap_s1, encoding='utf-8')

            # Non-TAB-8 uncaptioned table must emit ONE table-caption issue (not per row) categorized as format issue
            s4 = sec / '04.md'
            s4.write_text(
                s4.read_text('utf-8') + '\n| 항목 | 값 |\n| --- | --- |\n| A | x |\n| B | y |\n| C | z |\n',
                encoding='utf-8',
            )
            text_uncap, _, origins_uncap, mi_uncap = prepare_source(sec, self.facts)
            errs_uncap, _ = diagnose(text_uncap, self.facts, origins=origins_uncap, marker_issues=mi_uncap)
            cap_errs = [e for e in errs_uncap if e['type'] == 'table-caption']
            self.assertEqual(len(cap_errs), 1)
            self.assertEqual(issue_category('table-caption'), '편집·형식 문제')

        # 2. Normal fact-key substitution vs unknown/mismatched/context-blocked keys in review-output mode
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            sec = root / 'sections'
            sec.mkdir()
            self._write_auto_sections(sec)
            s2 = sec / '02.md'
            s2.write_text(
                s2.read_text('utf-8')
                + '\n정상 키 {{ae.S1}}, 미등록 {{missing.metric}}, 불일치 {{drfp.mae=19.86 %}}, 문맥 오류 Run 2 {{az1.iterations}}.\n',
                encoding='utf-8',
            )
            out = root / 'report.md'
            with contextlib.redirect_stdout(io.StringIO()):
                code, info = resolve_report(sec, out, review_output=True)
            self.assertEqual(code, 2)
            md_text = out.read_text('utf-8')
            self.assertIn('정상 키 84.6 %', md_text)
            self.assertNotIn('{{ae.S1=84.6 %}}', md_text)
            self.assertIn('{{missing.metric}}', md_text)
            self.assertIn('{{drfp.mae=19.86 %}}', md_text)
            self.assertIn('{{az1.iterations=100}}', md_text)  # blocked due to Run 2 context conflict

        # 3. S1 common solvent positive vs negative regression
        ok_s1 = 'S1에서 두 모델이 공통으로 추천한 용매는 물과 DMF이며, 아세톤은 Parrot에서만 2순위로 추천되었다.'
        self.assertFalse(diagnose(self.full + ok_s1, self.facts)[0])
        for bad_s1 in [
            'S1에서 두 모델이 공통으로 추천한 용매는 물, DMF, 아세톤이다.',
            '두 모델이 공통으로 지목한 극성 비양성자성 용매(DMF, 아세톤)는 유리하다.',
            '두 모델이 공통으로 추천한 용매는 물과 아세톤이며, DMF는 추가되었다.',
        ]:
            with self.subTest(bad_s1=bad_s1):
                errs, _ = diagnose(self.full + bad_s1, self.facts)
                self.assertIn('conditions', [e['type'] for e in errs])

        # 4. pm.conformers common context positive vs molecule-specific negative
        ok_conf = '프로프라놀롤 자유염기에 대해 RDKit ETKDGv3로 초기 배좌 {{pm.conformers}}개(시드 42)를 생성하였다.'
        self.assertFalse(diagnose(self.full + expand(ok_conf, self.facts), self.facts)[0])
        bad_pm_mol = '프로프라놀롤 자유염기의 생성열은 {{pm.1_naphthol.hof}}이다.'
        errs_pm, _ = diagnose(self.full + expand(bad_pm_mol, self.facts), self.facts)
        self.assertIn('context', [e['type'] for e in errs_pm])

        # 5. References heading-level vs missing distinction
        h3_ref_doc = self.full.replace('## 참고문헌', '## 통합 분석') + '\n### 참고문헌\n- 문헌 1\n'
        errs_h3, _ = diagnose(h3_ref_doc, self.facts)
        self.assertIn('references-level', [e['type'] for e in errs_h3])
        self.assertNotIn('references', [e['type'] for e in errs_h3])
        self.assertEqual(issue_category('references-level'), '편집·형식 문제')

        # 6. Scientific regression guards from 12th test review
        for bad_sci, kind in [
            ('네 분자는 EF(엔터테인먼트 피드백) 최적화 기울기 기준을 충족하였다.', 'pm-interpretation'),
            ('키랄 세 물질은 R 배치로 배정되었으며, 이는 라세미체 수준에서의 계산임을 의미한다.', 'pm-interpretation'),
            ('역순 경로(후보 5, SynthEx 전략 2)는 두 도구 모두에서 낮은 평가를 받았다.', 'candidate'),
            ('표 5는 다섯 물질의 녹는점·끓는점·Log Kow·수용해도 전체 일람이다.', 'epi-interpretation'),
            ('DOCX·PDF 변환은 md_to_docx.py로 수행되었다.', 'verification'),
            ('본문에서는 각 행을 목록으로 다시 나열하지 않고 서술한다.', 'meta-instruction'),
        ]:
            with self.subTest(kind=kind, bad_sci=bad_sci):
                errs, _ = diagnose(self.full + bad_sci, self.facts)
                self.assertIn(kind, [e['type'] for e in errs])

        # 7. Automatic execution record tracking (version, SHA-256, objective self_fix_count)
        with tempfile.TemporaryDirectory() as d:
            rep = Path(d) / 'report'
            run_dir = ctx.init_solar_run(rep)
            prog0 = (run_dir / 'progress.md').read_text('utf-8')
            self.assertIn('활성 Skill 버전: `v35`', prog0)
            self.assertIn('실제 자체 수정 횟수: 0회', prog0)
            sec = run_dir / 'sections'
            self._write_auto_sections(sec)
            # First run fails (inject error) -> validation_runs=1, self_fix_count=0
            s2 = sec / '02.md'
            s2.write_text(s2.read_text('utf-8') + '\n미등록 {{bad.key}}\n', encoding='utf-8')
            with contextlib.redirect_stdout(io.StringIO()):
                resolve_report(sec, run_dir / 'report.md', review_output=False)
            prog1 = (run_dir / 'progress.md').read_text('utf-8')
            self.assertIn('실제 자체 수정 횟수: 0회', prog1)
            self.assertIn('FAIL', prog1)
            # Re-run WITHOUT editing sections -> self_fix_count stays 0
            with contextlib.redirect_stdout(io.StringIO()):
                resolve_report(sec, run_dir / 'report.md', review_output=False)
            self.assertIn('실제 자체 수정 횟수: 0회', (run_dir / 'progress.md').read_text('utf-8'))
            # Edit sections to fix error and re-run -> self_fix_count becomes 1, PASS
            s2.write_text(s2.read_text('utf-8').replace('\n미등록 {{bad.key}}\n', '\n'), encoding='utf-8')
            with contextlib.redirect_stdout(io.StringIO()):
                code, _ = resolve_report(sec, run_dir / 'report.md', review_output=False)
            self.assertEqual(code, 0)
            prog2 = (run_dir / 'progress.md').read_text('utf-8')
            self.assertIn('실제 자체 수정 횟수: 1회', prog2)
            self.assertIn('PASS', prog2)
            self.assertIn('Markdown 생성 여부: 예', prog2)


if __name__ == '__main__':
    unittest.main(verbosity=2)
