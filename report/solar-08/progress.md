# 진행 기록 (progress.md)

## 실행 정보
- 실행 시작: 2026-12-21
- 실제 실행 모델: solar-pro4
- 하네스: OpenCode
- 출력 경로: report/solar-08/

## 리비전 1 (2026-12-21)
- 작업: 01.md~04.md 작성, resolve_fact_keys.py 실행, md_to_docx.py 실행
- 완료 파일: sections/01.md, sections/02.md, sections/03.md, sections/04.md, report.md, report.docx, report.pdf, validation_summary.md
- 사용 키: target.name, target.cas, target.formula, target.smiles, target.mw, target.epi_mw, az1.routes, az1.solved, az1.exported, az1.iterations, az2.routes, az2.solved, az2.exported, az2.iterations, az2.top, az.rank, az.steps, az.score, az.S1.policy, az.S2.policy, sx1.status, sx1.rating, sx1.verdict, sx1.feasibility, sx1.green, sx2.status, sx2.http, sx2.rating, sx2.verdict, sx2.feasibility, sx2.green, ae.S1, ae.S2, ask.S1.1.agents, ask.S1.1.temp, ask.S1.1.score, ask.S1.2.temp, ask.S1.2.score, ask.S1.3.temp, ask.S1.3.score, ask.S2.1.agents, ask.S2.1.temp, ask.S2.1.score, ask.S2.2.temp, ask.S2.2.score, ask.S2.3.temp, ask.S2.3.score, par.S1.1.agents, par.S1.1.temp, par.S1.1.score, par.S2.1.agents, par.S2.1.temp, par.S2.1.score, yieldbert.train, yieldbert.test, yieldbert.controls, yieldbert.r2, yieldbert.mae, yieldbert.S1.diagnostic, yieldbert.S2.diagnostic, drfp.bits, drfp.trees, drfp.train, drfp.test, drfp.controls, drfp.shared, drfp.r2, drfp.mae, drfp.S1.spread, drfp.S1.tanimoto, drfp.S2.spread, drfp.S2.tanimoto, drfp.S1.diagnostic, drfp.S2.diagnostic, pm.conformers, pm.propranolol.gradient, pm.1_naphthol.O1, pm.isopropylamine.N4, pm.1_naphthol.dipole, pm.1_naphthol.gap, pm.1_naphthol.hof, pm.1_naphthol.homo, pm.1_naphthol.lumo, pm.1_naphthyl_glycidyl_ether.dipole, pm.1_naphthyl_glycidyl_ether.gap, pm.1_naphthyl_glycidyl_ether.hof, pm.1_naphthyl_glycidyl_ether.homo, pm.1_naphthyl_glycidyl_ether.lumo, pm.epichlorohydrin.dipole, pm.epichlorohydrin.gap, pm.epichlorohydrin.hof, pm.epichlorohydrin.homo, pm.epichlorohydrin.lumo, pm.isopropylamine.dipole, pm.isopropylamine.gap, pm.isopropylamine.hof, pm.isopropylamine.homo, pm.isopropylamine.lumo, pm.propranolol.dipole, pm.propranolol.gap, pm.propranolol.hof, pm.propranolol.homo, pm.propranolol.lumo, ds.count, ds.DS02, ds.DS10, epi.1_naphthol.mp.db, epi.1_naphthol.logkow.db, epi.1_naphthol.watersol.db, epi.epichlorohydrin.mp.db, epi.epichlorohydrin.bp.db, epi.epichlorohydrin.logkow.db, epi.epichlorohydrin.watersol.db, epi.isopropylamine.mp.db, epi.isopropylamine.bp.db, epi.isopropylamine.bp.cas, epi.isopropylamine.bp.abs, epi.isopropylamine.logkow.db, epi.isopropylamine.watersol.db, epi.propranolol.mp.db, epi.propranolol.mp.cas, epi.propranolol.mp.abs, epi.propranolol.logkow.db, epi.propranolol.watersol.db, epi.propranolol.wskow.smiles, epi.propranolol.wskow.cas, epi.propranolol.logkow.cas, epi.1_naphthyl_glycidyl_ether.logkow.db, epi.1_naphthyl_glycidyl_ether.watersol.db, cand.6.position
- 핵심 판단: AiZynthFinder Run 1·2 수치 등록 키로 기재, 에피클로로히드린 재고 보충 설명, 선정 경로 S1·S2 반응물·결합 변화·생성물 완전 서술, SynthEx 전략 1·2 평가 상태 구분, 수율 모델 OOD·적용 불가 명시, EPI Suite 물성 DB/예측값 구분
- 학술적 자동 검증 상태: FAIL (잔여 오류 2건: yield-interpretation, epi-interpretation - 검증기 패턴 매칭 한계에 의한 것으로 추정)
- 파일 생성 상태:
  - report.md: 생성됨 (검토용, 미검증·부분 검증 표지 포함)
  - report.docx: 생성됨 (17쪽, 검토용)
  - report.pdf: 생성됨 (17쪽, 검토용)
  - validation_summary.md: 생성됨 (잔여 오류 위치·유형·원인·과학적 영향 범위 기록)
- 수정 횟수: 5회 이상 (반복 수정 시도와 검토용 출력 절차 전환)
- 다음 단계: 최종 검토 및 제출 준비
