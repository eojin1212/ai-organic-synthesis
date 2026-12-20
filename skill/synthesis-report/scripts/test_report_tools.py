"""Offline checks. Optional --word exercises only a temporary layout fixture."""
import sys
import tempfile
import unittest
from pathlib import Path

from check_numbers import CORE, ESSENTIAL, build_facts, claims, validate
from report_facts import VALIDATION, rows

WORD = '--word' in sys.argv
SAMPLE = '''# 변환 시험 / Layout test
## 시험 항목
한글과 English, 단위 °C 및 음수 − 기호 확인
[TAB-5 열과 단위 시험](results/propranolol/tables/mopac_quantum_summary.csv)
| 구분 | 시험 셀 |
| --- | --- |
| 단위 | {{pm.propranolol.homo=-8.508 eV}} |
![FIG-1 삽입 시험](report-assets/structures/propranolol_target.png)
## 참고문헌
- 시험용 내부 경로: validation/report_asset_manifest.csv
'''


class ReportTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.facts = build_facts()

    def test_all_markers(self):
        self.assertTrue(CORE <= self.facts.keys())
        for key, fact in self.facts.items():
            self.assertEqual(claims('{{'+key+'='+fact.display()+'}}',self.facts,set()),fact.display())

    def test_rounding(self):
        for tag in ['target.mw=259.35 g/mol','az.score=0.9940','pm.1_naphthol.O1=−0.4721 e','epi.isopropylamine.bp.abs=15.51 °C']:
            claims('{{'+tag+'}}',self.facts,set())

    def test_incorrect(self):
        for tag in ['target.name=프로프라놀롤 염산염','target.formula=C16H22ClNO2','target.smiles=CCO',
                    'target.mw=259.36 g/mol','az1.routes=0','az.rank=1','az.score=0.99','az.score=0.9940000',
                    'sx2.http=HTTP 200','sx2.status=ok','ask.S1.1.temp=17.40 K','par.S2.1.temp=56.46 °C',
                    'yieldbert.S1.diagnostic=22.14 %','drfp.mae=19.86 %','pm.propranolol.homo=8.508 eV',
                    'pm.1_naphthol.O1=-0.4721 eV','ds.count=15','ds.DS10=CPK','epi.isopropylamine.bp.db=47.27 °C',
                    'epi.propranolol.wskow.cas=1293.10 mg/L','epi.propranolol.bp.db=0.00 °C','unknown=1']:
            with self.subTest(tag=tag), self.assertRaises(ValueError):
                claims('{{'+tag+'}}',self.facts,set())

    def test_strict_contract(self):
        # A machine-only set of tags and empty labels, never a report or a saved output.
        lines = ['# TEST','## 참고문헌','자유염기 AiZynthFinder SynthEx ASKCOS Parrot Yield-BERT DRFP MOPAC Discovery Studio EPI Suite OOD 진단 적용 불가 단일 정성 DB Solar Pro 4']
        lines += ['{{'+k+'='+self.facts[k].display()+'}}' for k in sorted(CORE)]
        for x in rows('report_asset_manifest',VALIDATION):
            if x['asset_id'] in ESSENTIAL:
                tab = x['asset_id'].startswith('TAB-')
                lines.append(('' if tab else '!')+'['+x['asset_id']+' TEST]('+x['file_path']+')')
                if tab:
                    lines.extend(['| A | B |','| --- | --- |','| x | y |'])
        data = '\n'.join(lines)
        validate(data,self.facts)
        for altered in [data.replace('{{sx2.status=review_failed}}',''),data+'\n전체 수율 98.00%',data.replace('![FIG-1 ','![FIG-8 ')]:
            with self.assertRaises(ValueError):
                validate(altered,self.facts)

    def test_missing(self):
        for altered in [SAMPLE.replace('propranolol_target.png','missing.png'),SAMPLE.replace('mopac_quantum_summary.csv','wrong.csv'),SAMPLE.replace('=-8.508 eV','='),SAMPLE.replace('=-8.508 eV}}','=-8.508 eV')]:
            with self.assertRaises(ValueError):
                validate(altered,self.facts,sample=True)
        with self.assertRaises(ValueError):
            validate(SAMPLE,self.facts)

    def test_version_and_bare_boundaries(self):
        for ok in ['AiZynthFinder v4.4.1, RDKit 2023.09.6', 'SynthEx v0.1.0, DRFP v0.2.6, scikit-learn 1.9.1',
                   'MOPAC v23.2.5, Visualizer 2025 Client 25.1.0.', 'MOPAC 버전 23.2.5에서 실행하고 v4.4.1의 결과를 확인',
                   '두 단계 경로와 다섯 물질', '6단계 순차 분석과 2단계 경로', '10점 척도 평가와 2위 후보',
                   '전략 2 경로 검토 및 상온 25 °C 기준']:
            with self.subTest(ok=ok):
                claims(ok, self.facts, set())
        _, _, _, review = validate(SAMPLE + '도구 버전 v4.4.1 및 MOPAC 버전 23.2.5에서\n', self.facts, sample=True)
        self.assertTrue(review)
        for bad in ['107개 경로', '424개 키', '58종 문자열', '1,000개 트리', '1.0-cpu', '0.0 Unrecognized', '평균 0.31',
                    '탐침 1.4 Å', 'CAS 90-15-3', '525-66-6', 'HTTP 200', '1.2.3.4', '1.2.3 %', '1.2.3a', '버전 23.2에서']:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    claims(bad, self.facts, set())

    @unittest.skipUnless(WORD,'--word required for Word conversion')
    def test_word(self):
        from md_to_docx import MAX_PAGES, convert, pymupdf, inspect_pdf
        self.assertEqual(MAX_PAGES, 23)
        with tempfile.TemporaryDirectory() as d:
            folder = Path(d)
            sample = folder/'sample.md'
            sample.write_text(SAMPLE,encoding='utf-8')
            convert(sample,folder,'word',sample=True)
            with pymupdf.open(folder/'conversion-sample.pdf') as pdf:
                text = ''.join(''.join(page.get_text().split()) for page in pdf)
                for token in ['한글과English','-8.508eV','삽입시험','참고문헌','°C']:
                    self.assertIn(token,text)
                self.assertEqual(len(pdf),2)
            with pymupdf.open(folder/'conversion-sample.pdf') as src_pdf, pymupdf.open() as at_limit:
                at_limit.insert_pdf(src_pdf)
                for pno in range(len(at_limit) + 1, MAX_PAGES + 1):
                    page = at_limit.new_page()
                    page.insert_text((72, 72), f'Page {pno}')
                    page.insert_text((280, page.rect.height - 25), str(pno))
                at_limit.save(folder/'limit23.pdf')
            pages23, _ = inspect_pdf(folder/'limit23.pdf', 0, 0)
            self.assertEqual(pages23, 23)
            with pymupdf.open() as overflow:
                for _ in range(MAX_PAGES + 1):
                    overflow.new_page()
                overflow.save(folder/'limit24.pdf')
            with self.assertRaisesRegex(ValueError, f'{MAX_PAGES + 1} pages'):
                inspect_pdf(folder/'limit24.pdf',0,0)

    @unittest.skipUnless(WORD, '--word required for Word conversion')
    def test_word_review_output(self):
        from md_to_docx import REVIEW_NOTICE_PREFIX, convert, pymupdf
        review_md = (
            '# 검토용 변환 시험\n\n'
            f'{REVIEW_NOTICE_PREFIX} 학술적 자동 검증 상태: FAIL (잔여 오류 2건). 상세는 validation_summary.md 확인.\n\n'
            '## 시험 절\n'
            '검증된 값 {{pm.propranolol.homo=-8.508 eV}}, 미해결 표식 {{unknown.metric}}, 미등록 5종 물질.\n'
            '[TAB-5 열과 단위 시험](results/propranolol/tables/mopac_quantum_summary.csv)\n'
            '| 구분 | 시험 셀 |\n'
            '| --- | --- |\n'
            '| 단위 | {{pm.propranolol.homo=-8.508 eV}} |\n'
            '![FIG-1 삽입 시험](report-assets/structures/propranolol_target.png)\n'
            '## 참고문헌\n'
            '- 시험용 내부 경로: validation/report_asset_manifest.csv\n'
        )
        with tempfile.TemporaryDirectory() as d:
            folder = Path(d)
            md_file = folder / 'report.md'
            md_file.write_text(review_md, encoding='utf-8')
            # Strict mode MUST still reject review-output draft
            with self.assertRaises(ValueError):
                convert(md_file, folder / 'strict_out', 'word', review_output=False)
            # Review-output mode MUST produce DOCX + PDF with FAIL banner & footer and return exit code 2
            rev_out = folder / 'review_out'
            code = convert(md_file, rev_out, 'word', review_output=True)
            self.assertEqual(code, 2)
            self.assertTrue((rev_out / 'report.docx').is_file())
            self.assertTrue((rev_out / 'report.pdf').is_file())
            self.assertTrue((rev_out / 'validation_summary.md').is_file())
            with pymupdf.open(rev_out / 'report.pdf') as pdf:
                full_text = ''.join(page.get_text() for page in pdf)
                compact = ''.join(full_text.split())
                self.assertIn('검토용미검증·부분검증보고서', compact)
                self.assertIn('자동검증FAIL', compact)
                self.assertIn('검토용미검증·부분검증본', compact)
                self.assertIn('{{unknown.metric}}', full_text)  # never fabricated
                self.assertIn('-8.508 eV', full_text)
            summary_text = (rev_out / 'validation_summary.md').read_text('utf-8')
            self.assertIn('FAIL — 미검증·부분 검증', summary_text)
            self.assertIn('검토용 미검증 report.docx·report.pdf 생성 완료', summary_text)

    @unittest.skipUnless(WORD, '--word required for Word conversion')
    def test_word_v35_rendered_provenance_and_uncaptioned_review_table(self):
        from check_numbers import bound_provenance_path, render_verified_text
        from md_to_docx import convert, pymupdf
        with tempfile.TemporaryDirectory() as d:
            folder = Path(d)
            # 1. Clean rendered Markdown paired with .sample_bound.md passes strict mode
            md_clean = folder / 'sample.md'
            md_clean.write_text(render_verified_text(SAMPLE, self.facts), encoding='utf-8')
            bound_provenance_path(md_clean).write_text(SAMPLE, encoding='utf-8')
            self.assertNotIn('{{pm.propranolol.homo=', md_clean.read_text('utf-8'))
            strict_out = folder / 'strict_clean'
            code0 = convert(md_clean, strict_out, 'word', sample=True, review_output=False)
            self.assertEqual(code0, 0)
            self.assertTrue((strict_out / 'conversion-sample.docx').is_file())
            self.assertTrue((strict_out / 'conversion-sample.pdf').is_file())

            # 2. Uncaptioned Markdown table fails strict mode, succeeds in review-output mode (exit code 2) with warning
            uncap_md = (
                '# 캡션 누락 검토 시험\n\n'
                '## 시험 절\n'
                '본문 설명입니다.\n\n'
                '| 분석 도구 | 요약 |\n'
                '| --- | --- |\n'
                '| AiZynthFinder | 테스트 |\n'
                '| SynthEx | 테스트 |\n\n'
                '### 참고문헌\n'
                '1. 테스트 문헌\n'
            )
            uncap_file = folder / 'uncap.md'
            uncap_file.write_text(uncap_md, encoding='utf-8')
            with self.assertRaises(ValueError):
                convert(uncap_file, folder / 'strict_uncap', 'word', review_output=False)
            rev_uncap = folder / 'rev_uncap'
            code2 = convert(uncap_file, rev_uncap, 'word', review_output=True)
            self.assertEqual(code2, 2)
            self.assertTrue((rev_uncap / 'report.docx').is_file())
            self.assertTrue((rev_uncap / 'report.pdf').is_file())
            with pymupdf.open(rev_uncap / 'report.pdf') as pdf:
                full = ''.join(page.get_text() for page in pdf)
                self.assertIn('AiZynthFinder', full)
                self.assertIn('자동 검증 FAIL', full)
            summary = (rev_uncap / 'validation_summary.md').read_text('utf-8')
            self.assertIn('등록 캡션 없는 Markdown 표를 검토용으로 렌더링함', summary)
            prog = (rev_uncap / 'progress.md').read_text('utf-8')
            self.assertIn('DOCX 생성 여부: 예', prog)
            self.assertIn('PDF 생성 여부: 예', prog)


if __name__ == '__main__':
    unittest.main(argv=[sys.argv[0]],verbosity=2)
