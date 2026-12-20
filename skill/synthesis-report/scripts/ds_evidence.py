"""Offline replay of the saved structure and image checks, without launching DS."""
from collections import Counter
from decimal import Decimal as D
from hashlib import sha256
import json
import re
from project_paths import PROJECT

BASE = PROJECT/'results/propranolol'
RAW = BASE/'raw/discovery_studio'
EVIDENCE = PROJECT/'evidence/raw/discovery_studio'
AUDIT = PROJECT/'validation/ds_visual_audit.json'
SUMMARY = {
    'training_data_and_scope':'공·막대 결합 배치, CPK 투영 가림, 반투명 Solvent Surface 외형(기록된 탐침 1.4 Å)',
    'actually_executed':'사용자가 Windows GUI에서 12장 저장. 파일 기술 검사와 화면 판독은 별도 수행',
    'elapsed_time':'GUI 소요 시간 미기록 (완료 기록일 2026-12-18 UTC)',
    'key_limitations':'PM7과 같은 기상 단일 배좌. 분자별 관찰 방향과 색상은 측정값이 아니며, 독립 실험·선택성 검증이 아님',
    'raw_evidence_paths':'results/propranolol/raw/discovery_studio/ds_execution_record.json; evidence/raw/discovery_studio/ds_structure_conversion_verification.json; validation/ds_visual_audit.json',
}
PANELS = {'FIG-6':['DS03','DS04','DS04b'], 'FIG-7':['DS05','DS06','DS08b'],
          'SUP-F6':['DS01','DS03','DS05','DS08','DS09']}
TITLES = {'FIG-6':'에피클로로히드린의 클로로메틸기와 에폭사이드 말단 비교',
          'FIG-7':'글리시딜 에터의 에폭사이드 고리와 이소프로필아민의 질소 주변 배치'}


def load(path):
    return json.loads(path.read_text('utf-8-sig'),parse_float=D)


def check(ok, detail):
    if not ok:
        raise ValueError('DS: '+detail)


def verify_structures(pm, structures, centers):
    conversion=load(EVIDENCE/'ds_structure_conversion_verification.json')
    audit=load(AUDIT)
    check(conversion['rdkit_version']=='2023.09.6' and len(structures)==5 and len(centers)==18,'record counts')
    records=(RAW/'all_5_propranolol_route_mopac_pm7.sdf').read_text('utf8').split('$$$$')
    check(len(records)==6 and not records[-1].strip(),'combined SDF')
    for m,row,src,record in zip(pm['molecules'],structures,conversion['molecules'],records[:-1],strict=True):
        mid=m['mol_id']
        check(row['mol_id']==src['mol_id']==mid and row['all_6_checks_passed']=='True',mid+' identity')
        blocks=[]
        for ext in ('mol','sdf'):
            path=RAW/(mid+'_mopac_pm7.'+ext)
            check(PROJECT/row[ext+'_file']==path,mid+' path')
            blocks.append(path.read_text('utf8').split('M  END')[0].strip())
        block=blocks[0]
        check(block==blocks[1]==record.split('M  END')[0].strip() and
              sha256(block.encode()).hexdigest()==audit['verified_v2000'][mid],mid+' audited atom/bond block')
        lines=block.splitlines(); n,b=map(int,lines[3].split()[:2])
        check((n,b)==(int(row['atom_count']),int(row['bond_count'])),mid+' counts')
        counts=Counter(); labels={}; maximum=D(0)
        for i,(line,p) in enumerate(zip(lines[4:4+n],m['results']['optimized_coordinates'],strict=True),1):
            fields=line.split(); el=fields[3]; counts[el]+=1
            check(p['atom_no']==i and p['element']==el,mid+' element order')
            labels[i]=(el,el+str(i),el+str(counts[el]))
            maximum=max(maximum,*(abs(D(fields[j])-p[k]) for j,k in enumerate('xyz')))
        check(maximum<=D('0.00005') and maximum==audit['max_axis_delta_A'][mid] and
              round(maximum,6)==D(row['max_3d_coord_diff_A']),mid+' XYZ rounding')
        for ext in ('mol','sdf'):
            v=src[ext+'_verification']
            check(all(v[k] is True for k in ('atom_count_match','element_order_match','bond_connectivity_and_order_match',
                  'coord_within_v2000_tolerance','stereochem_match','smiles_match_original')) and
                  (v['atom_count'],v['bond_count'])==(n,b) and v['max_coord_diff_angstrom']==round(maximum,6)
                  and v['reloaded_canonical_smiles']==m['smiles_input'],mid+' '+ext)
            check([(a['atom_idx_0based'],a['label']) for a in v['stereochem_3d']]==
                  [(a['atom_idx'],a['label']) for a in m['rdkit_3d_init']['selected_3d_chiral_centers']],mid+' stereo')
        selected=[r for r in centers if r['mol_id']==mid]
        check(sorted(int(r['atom_no_1based']) for r in selected)==sorted(r['atom_no_1based'] for r in src['reaction_centers']),mid+' centers')
        for r in selected:
            i=int(r['atom_no_1based'])
            check(int(r['rdkit_index_0based'])==i-1 and labels.get(i)==
                  (r['element'],r['atom_label_file_order'],r['ds_element_label']),mid+' atom '+str(i))
            if mid=='1_naphthyl_glycidyl_ether' and i in (6,10):
                check(('아릴 에터' if i==6 else '에폭사이드') in r['reaction_center_role'],mid+' oxygen role')


def verify_images(shots,assets):
    audit=load(AUDIT); run=load(RAW/'ds_execution_record.json'); tech=load(EVIDENCE/'ds_image_technical_check.json')
    check(run['software']=='BIOVIA Discovery Studio Visualizer 2025 Client (25.1.0, build 518165 20241010 2048)' and
          run['execution_status']=='COMPLETED_BY_USER_GUI_AND_VERIFIED' and
          run['verified_image_count']==run['visually_inspected_count']==len(shots)==12,'GUI record')
    check(run['quantitative_metrics_computed']==dict(quantitative_sasa=False,exact_backside_approach_angle=False,
          steric_hindrance_energy=False,activation_energy=False) and
          run['visual_parameters']['solvent_surface_probe_radius_angstrom']==
          tech['settings_recorded']['solvent_surface_probe_radius_angstrom']==D('1.4'),'scope / probe')
    registry={r['asset_id']:r for r in assets}
    check(registry['SUP-F4']['file_path'].split('; ')==[r['relative_path'] for r in shots],'original order')
    groups=Counter()
    for row,image in zip(shots,tech['images'],strict=True):
        sid=row['shot_id']; style=row['actual_display_style']
        check(all(row[k]==image[k] for k in ('shot_id','filename','mol_id','actual_display_style','sha256_prefix16')),
              sid+' style / molecule')
        path=BASE/'figures'/row['filename']; content=path.read_bytes()
        check(PROJECT/row['relative_path']==path and content[:8]==b'\x89PNG\r\n\x1a\n' and
              (int.from_bytes(content[16:20],'big'),int.from_bytes(content[20:24],'big'),content[25])==(2000,1801,2)
              and sha256(content).hexdigest().startswith(row['sha256_prefix16']),sid+' PNG')
        kind='surface' if 'Solvent Surface' in style else 'CPK' if style.startswith('CPK') else 'sticks'
        check(sid in audit['styles'][kind],sid+' view');groups[kind]+=1
    check(groups==dict(sticks=5,CPK=4,surface=3),'style counts')
    for key,panel in audit['panels'].items():
        path=PROJECT/registry[key]['file_path']
        check(panel['shots']==PANELS[key] and sha256(path.read_bytes()).hexdigest()==panel['sha256'],key+' panels')
    check(set(audit['panels'])==set(PANELS) and all(registry[k]['proposed_title']==v for k,v in TITLES.items()),'figure registration')


def contradiction(text):
    # Only flag explicit positive claims; a qualitative observation is not a measurement.
    if re.search(r'(?:DS0[267]|DS10|CPK|Discovery Studio|입체장애|표면|SASA)[^.\n]{0,65}'
                 r'(?:SASA|접근\s*각도|입체\s*장애(?:\s*에너지)?|표면적|활성화에너지)(?:를|을)?\s*(?:정량적으로?\s*)?(?:계산|측정|산출|정량화)(?:했다|하였다|됐다|되었다|함)',text,re.I):
        return '정량 측정 미수행'
    if re.search(r'(?:DS02|DS07|DS10)(?:은|는|의|에서)?\s*(?:실제\s*)?(?:표시(?:는|가)\s*)?CPK(?:이다|였다|로 표시|\s*\+)|'
                 r'(?:DS06|CPK|Discovery Studio|시각화)[^.]{0,55}(?:반응속도|선택성|반응 경로|수율)(?:을|를)?\s*(?:확정|입증|증명)(?:했다|하였다|한다|함)|'
                 r'(?:DS06|Discovery Studio)[^.]{0,40}독립적?인? 실험 검증(?:이다|을 수행했다)|'
                 r'사용자 지정 색상(?:은|이) 부분\s*전하를 (?:표시한다|나타낸다)',text):
        return '시각화 범위·표시 방식'
    if re.search(r'(?:DS0[567]|중간체|글리시딜 에터)[^.]{0,55}(?:말단 탄소\(?\s*C7(?!\d)|내부 탄소\(?\s*C8(?!\d)|'
                 r'에폭사이드 (?:고리 )?산소\(?\s*O1(?!\d)|아릴 에터 산소\(?\s*O2(?!\d)|O1\(에폭사이드|O2\(에터)',text) and not re.search(r'MOPAC|파일 순번',text):
        return 'DS 중간체: 내부 C7·말단 C8, 에터 O1·고리 O2'
    if re.search(r'DS04b(?:의|는|에서)?\s*(?:주황|C1)|DS04(?:의|는|에서)?\s*(?:진파랑|C3)',text):
        return 'DS04 C1 / DS04b C3'
    if re.search(r'DS03[^.\n]{0,45}1-나프톨|1-나프톨[^.\n]{0,45}DS03',text) and not re.search(r'DS01|DS02|미포함|포함하지|포함되지|단독|제외|없다|없음|보충',text):
        return 'DS03은 에피클로로히드린 단독 구조(1-나프톨 미포함)'
    return None
