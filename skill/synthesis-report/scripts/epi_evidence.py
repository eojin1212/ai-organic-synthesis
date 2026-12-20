"""Saved EPI Web BETA exports only. No web client, model or Word installation."""
import csv
from decimal import Decimal as D, InvalidOperation
from hashlib import sha256
import json
import re
from xml.etree import ElementTree as ET
from zipfile import ZipFile
from project_paths import PROJECT

RES=PROJECT/'results/propranolol'
RAW=RES/'raw/episuite'
ENV=PROJECT/'validation/episuite_environment_outputs.csv'
TITLE='경로 물질의 Log Kow와 수용해도 예측값 및 DB 수록값'
HEADER=['물질','Log Kow 예측','Log Kow DB','WSKow SMILES','WSKow CAS','WaterNT CAS','수용해도 DB']
SLOTS=['logkow.cas','logkow.db','wskow.smiles','wskow.cas','waternt.cas','watersol.db']
VP='Predicted Vapor Pressure (mmHg at 25 °C)'
HLC='Selected HLC (atm-m3/mol at 25 °C)'
FIELDS={'vp':(VP,'mmHg',3),'hlc':(HLC,'atm·m³/mol',3),
        'bcf':('Bioconcentration Factor (L/kg wet-wt)','L/kg 습중량',2),
        'baf':('Bioaccumulation Factor (L/kg wet-wt)','L/kg 습중량',2),
        'bio3':('BioWin3 (Ultimate Biodegradation Timeframe)','',3),
        'bio4':('BioWin4 (Primary Biodegradation Timeframe)','',3)}
MP_NOTES={'1_naphthol':'Phenols slope analogy','epichlorohydrin':'Physprop calculated - based upon VP / Water Sol data',
          'isopropylamine':'Amine slope analogy'}
SUMMARY={
    'runtime_env_and_checkpoint':'사용자 웹 브라우저 수동 조회. 로컬 설치판과 구별. 개별 모듈 버전 미수록',
    'training_data_and_scope':'기존 분석: MPBPWIN·KOWWIN·WSKOWWIN·WaterNT. 내보내기에서 추가 대조: HLC·BCF·BAF·BioWin 및 환경거동 지표',
    'key_outputs':'이소프로필아민 BP 예측 47.27 °C, DB 31.76 °C. 자유염기 WSKow SMILES 1293.10 / CAS 136.94 mg/L. 조회별 입력 대체 과정 미확인',
    'performance_metrics':'DB 대비 평균 절대차: MP 4종 19.17 °C, BP 3종 9.30 °C, Log Kow 4종 0.31. 독립 실험 성능이 아님',
    'key_limitations':'DB에 유추·계산값 포함. 수용해도 pH·제형 미확인. 이온화·혼합계·환경 노출 조건에 따라 해석 제한',
}


def check(ok, message):
    if not ok:
        raise ValueError('EPI: '+message)


def compare_doc(raw, path):
    with ZipFile(path) as doc:
        root=ET.fromstring(doc.read('word/document.xml'))
    pairs=[[''.join(c.itertext()) for c in r.findall('{*}tc')] for r in root.findall('.//{*}tr')]
    check(len(pairs)==106 and set(dict(pairs))==set(list(raw)[:106]),path.name+' fields')
    for field,shown in pairs:
        value=raw[field]
        if value==shown:
            continue
        try:
            d=D(shown)
            check(abs(D(value)-d)<=D('0.5').scaleb(d.as_tuple().exponent),path.name+' '+field)
        except InvalidOperation:
            raise ValueError('EPI: '+path.name+' blank/text mismatch '+field) from None


def extract(rec):
    csv_path=RAW/rec['csv_file']; doc_path=RAW/rec['docx_file']
    with csv_path.open(encoding='utf-8-sig',newline='') as stream:
        raw,=csv.DictReader(stream)
    check(raw['Status']=='success' and len(raw)==110,csv_path.name)
    compare_doc(raw,doc_path)
    # Keep the physical/partition, hydrolysis, air, bioconcentration and fate fields verbatim.
    # Skip exposure-dose fields and empty model families, not zero-valued measurements.
    return {'mol_id':rec['mol_id'],'query_mode':rec['query_mode'],'csv_file':csv_path.name,'docx_file':doc_path.name,
            'csv_sha256':sha256(csv_path.read_bytes()).hexdigest(),'docx_sha256':sha256(doc_path.read_bytes()).hexdigest(),
            **{k:v for i,(k,v) in enumerate(raw.items()) if i<42 or 44<=i<=77 or k in ('Submitted Chemical','Status')}}


def write_supplement(records):
    output=[extract(rec) for rec in records]
    with ENV.open('w',encoding='utf-8-sig',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=list(output[0]));writer.writeheader();writer.writerows(output)


def verify(records,env,table,files,errors,raw_dir=RAW):
    expected={(r['mol_id'],m) for r in table for m in ('smiles','cas')}
    check(len(env)==len(expected)==10 and {(r['mol_id'],r['query_mode']) for r in env}==expected,'query pairs')
    digests={r['filename']:r['sha256_prefix16'] for r in files}
    check(len(digests)==20,'export list')
    present=sum((raw_dir/name).is_file() for name in digests)
    check(present in (0,20),'incomplete local exports')
    by_id={r['mol_id']:r for r in table}
    for rec,r in zip(records,env,strict=True):
        mid,mode=r['mol_id'],r['query_mode']; ident=rec['identity']; current=by_id[mid]
        check((mid,mode)==(rec['mol_id'],rec['query_mode']) and r['Status']=='success' and
              r['SMILES']==ident['smiles_output'] and r['Submitted Chemical']==ident['submitted_chemical'] and
              r['Molecular Formula']==ident['formula_raw'] and current['formula']==ident['formula_norm'] and
              ident['neutral_free_base_verified'] and round(D(r['Molecular Weight']),3)==D(current['mw_g_mol']),mid+' identity')
        for ext in ('csv','docx'):
            filename=r[ext+'_file']
            check(filename==rec[ext+'_file'] and r[ext+'_sha256'].startswith(digests[filename]),mid+' source '+ext)
        if present:
            check(r==extract(rec),mid+' export drift')
        for field,value in rec['properties_csv'].items():
            check(r[field]=='' if value is None else D(r[field])==D(str(value)),mid+' '+field)
        for field,col in [(VP,'vp_pred_'+mode+'_mmHg_25C')]+([('Experimental Vapor Pressure (mmHg at 25 °C)','vp_db_exp_slot_mmHg_25C')] if mode=='cas' else []):
            v=current[col]
            check(v=='N/A' if not r[field] else v!='N/A' and abs(D(r[field])-D(v))<=D('0.5').scaleb(D(v).as_tuple().exponent),mid+' '+col)
        check(abs(D(r['Predicted Vapor Pressure (Pa at 25 °C)'])/D(r[VP])-D('133.322'))<D('0.01'),mid+' pressure units')
        method=r['Preferred Predicted HLC Method']
        check(method==('Group' if mid=='1_naphthol' else 'Bond') and r['Selected HLC Value Type']=='ESTIMATED'
              and not r['Experimental HLC (atm-m3/mol at 25 °C)'] and
              r[HLC]==r['Preferred Predicted HLC (atm-m3/mol at 25 °C)']==r[f'Predicted HLC, {method} Method (atm-m3/mol at 25 °C)'],mid+' HLC')
        for family in ('Fugacity Model','STP Model'):
            values=[D(v) for k,v in r.items() if k.startswith(family) and k.endswith('Mass Percentage')]
            check(len(values)==4 and abs(sum(values)-100)<D('0.001'),mid+' '+family)
    ui=(PROJECT/'validation/episuite_ui_reference_notes.md').read_text('utf8')
    for mid,source in MP_NOTES.items():
        record,=[r for r in errors if r['mol_id']==mid and r['property']=='Melting Point (MP)']
        check(source in ui and source in record['direct_measurement_verified'],mid+' MP provenance')


def contradiction(text):
    if re.search(r'(?:Experimental|DB 수록값|CAS 조회값)[^.\n]{0,30}(?:모두 |전부 )?(?:직접 측정한 |실측한 )?실험값(?:이다|으로 확인)(?!고\s*(?:단정|확정|볼 수 없|할 수 없))|'
                 r'CAS 조회[^.\n]{0,60}(?:자동 대체한다|자동 대체했다|자동 대체되었다)(?!고\s*(?:단정|확정|보기|볼 수 없|할 수 없)|는지\s*(?:미확인|알 수 없))|'
                 r'Parrot[^.\n]{0,18}온도 예측 미지원',text,re.I):
        return '예측·DB·실측과 조회별 차이 구분'
    if re.search(r'Log\s*Kow(?:는|가|와)?\s*(?:=|≡|와 동일한|는)?\s*Log\s*D(?:와 같다|와 동일하다|이다|$)(?!고\s*(?:단정|확정|볼 수 없|할 수 없))|'
                 r'자유염기(?:는|가) (?:항상 중성|이온화되지 않는다|염산염이다)(?!고\s*(?:단정|확정|볼 수 없|할 수 없))|'
                 r'(?:Log\s*Kow|수용해도|EPI Suite|BCF|BioWin|생분해성|생물농축)[^.\n]{0,55}(?:막 투과성|약효|독성|제형 용해도|안전성|수율|합성 성공|위해성)(?:을|를|이|가)?\s*(?:입증|확정|보장)(?:했다|하였다|한다|된다)(?!고\s*(?:단정|확정|볼 수 없|할 수 없))|'
                 r'(?:BCF|BioWin|생분해성|생물농축)[^.\n]{0,42}환경적으로 안전하다(?!고\s*(?:단정|확정|볼 수 없|할 수 없))',text,re.I):
        return '이온화·제형·환경 노출 및 적용 범위'
    if re.search(r'고체\s*출발물질\s*\([^)\n]*에피클로로히드린|에피클로로히드린(?:은|는)[^.\n]{0,25}고체(?:이다|다|로 존재)', text):
        return '에피클로로히드린은 상온(25 °C, 1기압) 순물질 액체(고체 출발물질 아님)'
    if re.search(r'녹는점만으로[^.\n]{0,20}용해도(?:를|가)?\s*(?:결정|판단|입증|확정)(?:한다|했다|하였다|된다)(?!고\s*(?:단정|확정|볼 수 없|할 수 없))', text):
        return '녹는점만으로 용해도 판단 불가'
    if re.search(r'이소프로필아민[^.\n]{0,70}끓는점(?:이|은)?[^.\n]{0,25}상온(?:보다| 이하| 미만)\s*'
                 r'(?:낮(?!지 않|다고 서술해서는 안 된다)|미만|이하)', text):
        return '이소프로필아민 DB 끓는점(31.76 °C)은 상온(25 °C)보다 높아 상온 순물질 액체(상온 미만 아님)'
    return None
