"""Check saved PM7 text, structures and reporting data without chemistry packages."""
from decimal import Decimal as D
from math import dist
import re

KEYWORDS = 'PM7 PRECISE CHARGE=0 SINGLET GRAPHF'
TITLE = '경로 물질의 기상 PM7 계산 결과'
HEADER = ['물질', '생성열', 'HOMO', 'LUMO', '간격', '쌍극자']
FIELDS = ('hof','homo','lumo','gap','dipole')
NAMES = {'propranolol':'프로프라놀롤','1_naphthol':'1-나프톨','epichlorohydrin':'에피클로로히드린',
         '1_naphthyl_glycidyl_ether':'1-나프틸 글리시딜 에터','isopropylamine':'이소프로필아민'}
CENTERS = {'propranolol':6,'epichlorohydrin':3,'1_naphthyl_glycidyl_ether':8}
RADII = {'C':0.76,'H':0.31,'O':0.66,'N':0.71,'Cl':1.02}
SUMMARY = {
    'runtime_env_and_checkpoint':'synth_env Python·RDKit 2023.09.6 → 로컬 mopac.CMD | '+KEYWORDS+' (기상 중성 단일항)',
    'actually_executed':'예 (5종 각각 MMFF94 후보 중 선택한 구조 하나로 실행)',
    'success_and_failure_record':'5종 SCF 수렴·정상 종료. 4종 EF 기준 충족. 프로프라놀롤 L-BFGS Herbert 판정 충족(기존 기하 파서 플래그는 거짓)',
    'performance_metrics':'원본 출력과 5종 요약·109개 전하 대조. 실험 정확도 평가가 아님',
    'key_limitations':'분자별 기상 단일 배좌, 입체 미지정 중 세 키랄 구조만 R. 진동수·전이상태 미계산. 생성열·궤도 간격·부분 전하만으로 안정성 순위·속도·선택성·수율 확정 불가',
}


def check(ok, reason):
    if not ok:
        raise ValueError('PM7: '+reason)


def values(text, pattern):
    matches = list(re.finditer(pattern,text,re.M))
    check(len(matches)==1,pattern)
    return tuple(map(D,matches[0].groups()))


def verify_output(text, mid, result, row):
    check(all(s in text for s in ('MOPAC v23.2.5', KEYWORDS,'CHARGE ON SYSTEM = 0',
          'SINGLET STATE CALCULATION','SCF FIELD WAS ACHIEVED','JOB ENDED NORMALLY')) and
          result['converged_scf'] and result['job_ended_normally'] and row['converged']=='True', mid+' SCF/end')
    grad, per = values(text,r'GRADIENT NORM\s*=\s*([.\d]+)\s*=\s*([.\d]+) PER ATOM')
    check(grad==D(row['gradient_norm'])==result['gradient_norm'],mid+' gradient')
    if mid=='propranolol':
        check('Geometry optimization using L-BFGS' in text and 'HERBERTS TEST WAS SATISFIED IN BFGS' in text
              and result['converged_geometry'] is False and per==D('0.03124'),mid+' Herbert / legacy flag')
    else:
        g, limit = values(text,r'GRADIENT =\s*([.\d]+) IS LESS THAN CUTOFF =\s*([.\d]+)')
        check('GEOMETRY OPTIMISED USING EIGENVECTOR FOLLOWING (EF)' in text and result['converged_geometry']
              and grad==g<limit==D('0.05'),mid+' EF')
    kcal,kj = values(text,r'FINAL HEAT OF FORMATION\s*=\s*([-.\d]+) KCAL/MOL\s*=\s*([-.\d]+) KJ/MOL')
    homo,lumo = values(text,r'HOMO LUMO ENERGIES \(EV\)\s*=\s*([-.\d]+)\s+([-.\d]+)')
    x,y,z,mu = values(text,r'^\s*SUM\s+([-.\d]+)\s+([-.\d]+)\s+([-.\d]+)\s+([-.\d]+)\s*$')
    check(abs(kcal*D('4.184')-kj)<D('0.000027') and abs((x*x+y*y+z*z).sqrt()-mu)<D('0.0014'),mid+' units/vector')
    for field,v in dict(heat_of_formation_kcal_mol=kcal,heat_of_formation_kj_mol=kj,homo_ev=homo,
                        lumo_ev=lumo,homo_lumo_gap_ev=lumo-homo,dipole_debye=mu).items():
        check(v==result[field]==D(row[field]),mid+' '+field)


def graph_check(path, symbols, xyz, mid):
    lines = path.read_text('utf-8-sig').splitlines()
    n,b = map(int,lines[3].split()[:2])
    check(n==len(symbols),mid+' SDF atom count')
    for i,line in enumerate(lines[4:4+n]):
        cols=line.split()
        check(cols[3]==symbols[i] and dist(list(map(float,cols[:3])),xyz[i])<0.00009,mid+' SDF coordinate')
    edges = {tuple(sorted((int(line[:3]),int(line[3:6])))) for line in lines[4+n:4+n+b]}
    # Same distance rule as the preserved 3-D rendering. Verify against the saved bond graph.
    plotted = {(i+1,j+1) for i in range(n) for j in range(i+1,n)
               if 0.4 < dist(xyz[i],xyz[j]) <= 1.25*(RADII[symbols[i]]+RADII[symbols[j]])}
    check(plotted==edges and len(edges)==b,mid+' plotted edges '+str(plotted^edges))
    if mid in ('epichlorohydrin','1_naphthyl_glycidyl_ether'):
        a= CENTERS[mid]
        check(symbols[a-1:a+2]==['C','C','O'] and {(a,a+1),(a,a+2),(a+1,a+2)}<=edges,mid+' epoxide')
        if a==8:
            check(symbols[5]=='O' and {(5,6),(6,7)}<=edges,mid+' ether O6')


def verify(raw, data, meta, summary, charges):
    check(data['mopac_version']==meta['mopac_version']=='MOPAC version 23.2.5' and
          data['calculation_keywords']==meta['keywords']==KEYWORDS and data['rdkit_version']==meta['rdkit_version']=='2023.09.6'
          and meta['all_converged'] and meta['molecules_count']==5,'execution metadata')
    check([r['mol_id'] for r in summary]==list(NAMES) and len(charges)==109,'molecules / atoms')
    for m,row in zip(data['molecules'],summary,strict=True):
        mid=m['mol_id']; rd=m['rdkit_3d_init']; result=m['results']
        def lines(suffix):
            return (raw/'mopac'/(mid+suffix)).read_text('utf-8-sig',errors='replace').splitlines()
        inp=lines('.mop'); text='\n'.join(lines('.out'))
        check(mid==row['mol_id'] and row['name_ko']==NAMES[mid] and m['exit_code']==0 and
              inp[0].strip()==m['mopac_keywords']==KEYWORDS and m['smiles_input']==rd['canonical_smiles']==row['smiles']
              and '@' not in row['smiles'] and row['formula']==rd['formula'] and int(row['formal_charge'])==rd['formal_charge']==0
              and rd['num_conformers_generated']==20 and rd['mmff94_converged'],mid+' input')
        center=CENTERS.get(mid)
        for key,label in [('input_chiral_centers','?'),('selected_3d_chiral_centers','R')]:
            check(rd[key]==([dict(atom_idx=center-1,label=label)] if center else []),mid+' stereochemistry')
        verify_output(text,mid,result,row)
        atoms=[r for r in charges if r['mol_id']==mid]
        n=len(atoms)
        check(n==rd['num_atoms_with_h']==result['num_atoms_parsed'],mid+' atoms')
        xyz=lines('_opt.xyz')[2:]; init=lines('_init.xyz')[2:]
        initial=[line.split() for line in inp[3:] if line.strip()]
        final=text.rsplit('CARTESIAN COORDINATES',1)[1].strip().splitlines()[:n]
        qblock=text.split('NET ATOMIC CHARGES AND DIPOLE CONTRIBUTIONS')[1].split('DIPOLE')[0]
        qrows=[line.split() for line in qblock.splitlines() if re.match(r'^\s*\d+\s+[A-Z]',line)]
        total=D(0); coords=[]; symbols=[]
        for i,(a,c,v,q,s,t,f,h) in enumerate(zip(atoms,result['atomic_charges'],result['optimized_coordinates'],
                qrows,initial,init,final,xyz,strict=True),1):
            f=f.split(); t=t.split(); h=h.split(); el=a['element']
            check(int(a['atom_no'])==int(q[0])==int(f[0])==v['atom_no']==c['atom_no']==i and
                  el==f[1]==q[1]==c['element']==v['element']==s[0]==t[0]==h[0],mid+' atom order')
            check(D(q[2])==c['net_charge']==D(a['net_atomic_charge_e']) and
                  D(q[3])==c['num_electrons']==D(a['num_electrons']),mid+' charge '+str(i))
            total+=D(q[2]); symbols.append(el)
            check(s[2::2]==['1']*3 and s[1::2]==t[1:],mid+' initial XYZ')
            pos=[v[k] for k in 'xyz']
            check(list(map(D,f[2:5]))==pos and all(abs(D(h[j+1])-p)<=D('0.000000006') for j,p in enumerate(pos)),mid+' final XYZ')
            coords.append(list(map(float,pos)))
        check(total==result['charge_sum'] and abs(total)<=n*D('0.0000005'),mid+' summed charge')
        graph_check(raw/'discovery_studio'/(mid+'_mopac_pm7.sdf'),symbols,coords,mid)
