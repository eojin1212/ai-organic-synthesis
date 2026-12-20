"""Offline interpretation and consistency rules for the saved ASKCOS and Parrot run."""
from decimal import Decimal

TITLE = '반응 단계별 예측 조건 및 화학적 검토'
HEADER = ['단계', '모델', '순위', '예측 성분', '반응 온도', '모델 점수', '화학적 검토']
ASK, PAR = 'ASKCOS v2 FP', 'Parrot (USPTO-Condition)'
SLOTS = ('catalyst1', 'solvent1', 'solvent2', 'reagent1', 'reagent2')
NO_TEMP = '미예측'
SCORES = {ASK:'조건 성분 선택 및 종료의 조건부 확률 곱', PAR:'다섯 출력 위치의 누적 확률에 대한 자연로그'}


def annotations(row):
    """Scope cautions to this dataset; no changes to model outputs or ordering."""
    model = row['model']
    fields = {'score_type': SCORES[model]}
    if model == PAR:
        fields.update(temperature_C=NO_TEMP, temperature_K=NO_TEMP+' (use_temperature=false)')
    if row['step_id'] == 'S2':
        caution = ('알코올 성분; 순물질 끓는점과 혼합계 구분, 아민 휘발성·압력 검토' if model == ASK
                   else '알코올 용매; 반응속도·수율 미검증')
    elif model == PAR:
        caution = '용매만 확인됨; 나프톡사이드 형성에 필요한 염기성 조건 불명'
    else:
        caution = {
            'CN(C)C=O + O + [NaH]':'물–NaH 접촉 시 발열·수소 발생; DMF–NaH 열위험도 존재',
            'CN(C)C=O + [NaH]':'DMF–NaH 자체의 열분해·가스 발생 위험',
            'O + O[Na]':'염기 존재; 수계에서 에폭사이드 부반응 및 안전성 미확인',
        }[row['added_components_raw_smiles']]
    fields['chemical_caution'] = caution
    return fields


def summary_fields():
    return {
        'ASKCOS context_recommender v2 FP': {
            'training_data_and_scope':'반응물·생성물 Morgan 지문 기반 성분 조합 추천 및 별도 온도 회귀; 실행 이미지의 학습 자료 구성 미확인',
            'performance_metrics':SCORES[ASK]+'; 조합 길이의 영향 가능, 온도 정확도·실험 성공률과 구별',
            'key_limitations':'S1 물–NaH 발열·수소 및 DMF–NaH 열위험; 추가 성분 역할·amt의 실험 단위 미확인',
        },
        PAR: {
            'training_data_and_scope':'USPTO-Condition 체크포인트; BERT 인코더와 Transformer 디코더로 조건 슬롯 예측',
            'key_outputs':'S1 상위 세 후보: 물·아세톤·DMF 각각 단독; S2: IPA·MeOH·t-BuOH 순',
            'success_and_failure_record':'추론 완료; 고정 길이 출력의 [EOS]는 성분 집계에서 제외',
            'performance_metrics':SCORES[PAR]+'; 동일 입력 내 후보 순위용',
            'key_limitations':'이번 실행 온도 미예측(use_temperature=false); S1 상위 세 후보에 염기 없음, 원인 미확인',
        },
    }


def verify(ask, parrot, rows, meta):
    def check(test, field):
        if not test:
            raise ValueError('conditions: '+field)
    check(meta['predicts_temperature'] is False and meta['return_code'] == 0 and
          meta['config_path'].endswith('config_inference_use_uspto.yaml'), 'Parrot settings')
    check(len(ask)==2 and len(parrot)==30, 'raw counts')
    order = [(step,model,str(rank)) for step in ('S1','S2') for model in (ASK,PAR) for rank in (1,2,3)]
    check([(x['step_id'],x['model'],x['rank']) for x in rows] == order, 'stage/model/rank')
    for i,rec in enumerate(ask):
        request, response = rec['request'], rec['response']
        check(rec['step_id']==f'S{i+1}' and rec['http_status']==200 and rec['endpoint'].endswith('/v2/condition/FP')
              and request['reagents']==[] and request['n_conditions']==len(response)==3, 'FP request')
        check(all(1 >= left['score'] >= right['score'] >= 0 for left,right in zip(response,response[1:])), 'FP scores')
        group = parrot[15*i:15*(i+1)]
        check(group[0]['rxn_smiles']==request['smiles'] and not any(x['rxn_smiles'] for x in group[1:])
              and [x['top-k'] for x in group]==[f'top-{j}' for j in range(1,16)], 'Parrot ranks')
        scores = [Decimal(x['scores']) for x in group]
        check(scores==sorted(scores,reverse=True) and scores[0]<=0, 'Parrot scores')
        for j,x in enumerate(group[:3]):
            slots = tuple(x[k] for k in SLOTS)
            reagent1 = '[EOS]' if (i,j) in ((0,1),(1,0)) else ''
            check(slots == ('',x['solvent1'],'',reagent1,'[EOS]') and
                  x['solvent1'] and 'temperatures' not in x, 'Parrot slots and EOS')
    for rank,base in [(5,'[H-].[Na+]'),(12,'O=C([O-])[O-].[K+].[K+]'),(14,'[Na+].[OH-]')]:
        check(parrot[rank-1]['reagent1']==base, 'S1 lower-ranked bases')
    for step in rows:
        check(all(step[k]==v for k,v in annotations(step).items()), 'condition annotations '+step['model'])
    check([r['added_components_raw_smiles'] for r in rows[6:]] ==
          ['CC(C)O','CO','CCO','CC(C)O','CO','CC(C)(C)O'], 'S2 alcohol order')
