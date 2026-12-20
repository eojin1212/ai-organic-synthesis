"""Saved yield evidence only; no checkpoints, chemical libraries or inference needed."""
from decimal import Decimal
from project_paths import PROJECT

AUDIT = PROJECT/'validation/yield_split_audit.json'
SECTION = '수율 예측 결과 및 모델 적용 한계'
TITLE = '반응 단계별 수율 예측 결과 및 적용 가능성'
HEADER = ['단계','모델','원시 진단값','트리 간 표준편차','최대 유사도','수율 적용']
MODELS = [('Yield-BERT','yieldbert'),('DRFP+RF','drfp')]


def check(ok, field):
    if not ok:
        raise ValueError('yield evidence: '+field)


def verify(yb, rf, dr, audit, controls, comparison):
    old = yb['existing_class_heldout_metrics']
    scaler = yb['scaler']
    check(yb['training_data_sha256']==audit['hte']['sha256'] and
          old['train_samples']==2767 and old['test_samples']==1188 and
          old['train_samples']+old['test_samples']==audit['hte']['rows'] and
          old['best_epoch']==scaler['epoch']==6 and round(scaler['r2'],4)==old['test_r2'] and
          round(scaler['mae'],2)==old['test_mae_pp'], 'HTE split and selected epoch')
    check(rf['dataset_sha256']==audit['az']['sha256'] and rf['split_fold_index']==1 and
          rf['train_samples']==525 and rf['test_samples']==225 and
          rf['train_samples']+rf['test_samples']==audit['az']['rows'] and
          audit['az']['shared_unique_inputs']==58, 'AZ row split / identical inputs')
    check(rf['fingerprint_config']==dict(n_folded_length=2048,radius=3,rings=True,include_hydrogens=True)
          and rf['regressor']['n_estimators']==1000 and rf['regressor']['retrained'] is False,
          'fingerprint / forest')
    for key in ('test_r2','test_mae_pp'):
        check(rf['existing_class_reported_metrics'][key]==rf['reexecuted_heldout_metrics'][key]
              ==dr['heldout_summary'][key], 'AZ metrics '+key)
    groups = [yb['reexecuted_in_domain_controls_diverse'],yb['reexecuted_in_domain_controls_same_substrate'],
              rf['reexecuted_controls_3']]
    check([len(g) for g in groups]==[3,3,3] and sum(map(len,groups[:2]))==audit['hte']['controls']
          and len(groups[2])==audit['az']['controls'] and len(controls)==9, 'control counts')
    check([c['az_record_id'] for c in groups[2]]==audit['az']['control_ids'], 'AZ control IDs')
    excel_rows = audit['hte']['control_excel_rows_in_saved_order']
    check(len(set(excel_rows))==6 and all(old['train_samples']+1 < r <= audit['hte']['rows']+1
          for r in excel_rows), 'HTE controls in evaluation rows')
    for c,row in zip(sum(groups,[]),controls,strict=True):
        check(c['control_id']==row['control_id'] and c['in_training_domain'] is True and
              c['predicted_yield_percent']==Decimal(row['reexecuted_predicted_percent']) and
              c['true_yield_percent']==Decimal(row['true_yield_percent']) and
              c['absolute_error_pp']==Decimal(row['absolute_error_pp']), 'control '+row['control_id'])
        # True and predicted values were independently rounded before display.
        check(abs(abs(c['predicted_yield_percent']-c['true_yield_percent'])-c['absolute_error_pp'])
              <=Decimal('0.01'), 'control rounding')
        if 'class_previous_predicted_percent' in c:
            check(c['class_previous_predicted_percent']==c['predicted_yield_percent'], 'prior controls')
    check(groups[1][-1]['absolute_error_pp']==max(c['absolute_error_pp'] for c in sum(groups[:2],[])),
          'largest HTE control error')
    for run in (yb,dr):
        check(len(run['route_step_results'])==2, 'two steps')
        check(run['applicable_route_step_count']==0 and run['overall_route_yield_calculated'] is False,
              'no route yield')
        for i,step in enumerate(run['route_step_results'],1):
            check(step['step_id']==f'S{i}' and step['model_input_variant']=='structure_only_reactants_to_product'
                  and step['reported_yield_percent'] is None and all(step[k] is False for k in
                  ('matches_training_reaction_class','conditions_present_in_input','applicable_as_yield_prediction')),
                  'structure-only diagnostic')
    for i,(y,d) in enumerate(zip(yb['route_step_results'],dr['route_step_results'],strict=True)):
        check(y['unknown_token_count']==0 and not y['input_truncated'] and
              abs(y['normalized_model_output']*scaler['std']+scaler['mean']-y['raw_unclipped_percent'])
              < Decimal('0.00007') and round(y['raw_unclipped_percent'],2)==y['raw_diagnostic_output_percent'],
              'inverse transform')
        near = d['nearest_training_reactions']
        sims = [n['tanimoto_similarity'] for n in near]
        matched = audit['az']['nearest'][i]
        check(len(near)==3 and sims==sorted(sims,reverse=True) and matched['step']==d['step_id'] and
              [n['training_yield_percent'] for n in near]==matched['yields'] and
              matched['training_ids_in_saved_order'][0]==(779,145)[i] and
              sims[0]==d['max_training_tanimoto_similarity']==matched['similarity']
              and d['drfp_total_bits']==2048, 'nearest training examples')
        row, = [x for x in comparison if x['model'].startswith('DRFP') and x['step_id']==d['step_id']]
        check(row['diagnostic_uncertainty_or_detail']==
              f"tree_std={d['tree_prediction_std_pp']}%p, active_bits={d['active_drfp_bits']}/2048, max_train_tanimoto={sims[0]}",
              'tree spread / similarity')


def summary_fields():
    return {
        'Yield-BERT (rxn_yields)': {
            'key_outputs':'S1·S2 모두 OOD 진단 전용. 유효 수율 적용 불가, 전체 수율 미산정',
            'training_data_and_scope':'rxnfp 사전학습 후 Buchwald–Hartwig HTE FullCV_01 수율 회귀 미세조정: 학습 2,767건·평가 1,188건',
            'performance_metrics':'기존 수업 평가 R²=0.8821, MAE=6.68%p. 평가 분할을 체크포인트 선택에도 사용. 프로젝트에서는 그중 6건 추론 확인',
            'key_limitations':'별도 독립 검증 분할 미확인. S1·S2는 미세조정 반응군 밖이며 조건 성분 미포함',
        },
        'DRFP + Random Forest': {
            'training_data_and_scope':'AstraZeneca ELN C–N 커플링 (Fold 1: 학습 525 / 평가 225). HTE와 별도 자료. DRFP 2048비트 지문으로 RF 회귀',
            'actually_executed':'예 (저장 RF로 225건 재평가, 그중 3건 별도 점검 및 S1·S2 추론)',
            'input_data':'조건 성분 없는 S1·S2 및 AZ ELN 평가 분할 225건(대표 대조 3건 포함)',
            'key_outputs':'두 단계 모두 OOD 진단 전용. 최대 Tanimoto는 표현 의존적 보조 자료이며 판정 임계값은 미확인',
            'performance_metrics':'저장 RF로 AZ ELN Fold 1 평가 분할 전체 재평가: R²=0.2906, MAE=19.86%p. 기존 기록과 표시 정밀도에서 일치',
            'key_limitations':'분할 간 같은 입력 문자열 존재. 트리 간 표준편차는 산포이며 보정된 예측구간이 아님. 단계별·전체 수율 미산정',
        },
    }
