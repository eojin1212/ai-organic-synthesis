"""Maintainer only: render stored SMILES, never run a search or edit original files."""
import argparse
import json
from draw_report_structures import Panel, NAVY, TEAL, W, rasterize
from synthex_routes import FOLDER, PANELS, hashes, panel_inputs, routes, check

BLUE = '#245381'
PALE = '#EAF2F5'
WHITE = '#FFFFFF'
NOTE = '정방향 합성 모식도  |  주요 반응물과 생성물만 표시 · 부산물 생략'


def molecule(p, smi, x, y):
    p.structure(smi, 550, 300)
    p.root[-1].set('transform', f'translate({x} {y}) scale(0.84) translate(-550 -300)')


def arrow(p, x, y, color=NAVY):
    p.path(f'M{x-63} {y} h126 M{x+44} {y-11} L{x+63} {y} L{x+44} {y+11}', color, 4)


def plus(p, x, y):
    p.path(f'M{x-14} {y} h28 M{x} {y-14} v28', NAVY, 4)


def comparison(inputs):
    p = Panel(774)
    p.box(0,0,W,53,NAVY)
    p.text(23,36,'공통 확장   |   내부 AiZynthFinder',27,WHITE,'start')
    p.text(1175,36,'알켄의 에폭시화',26,WHITE,'end')
    for x,s,label in zip((155,485,1013),inputs[:3],('알릴 클로라이드','mCPBA','에피클로로히드린'),strict=True):
        molecule(p,s,x,126)
        p.text(x,216,label,24)
    plus(p,311,126)
    arrow(p,739,126,BLUE)
    for i,top in enumerate((233,480)):
        p.box(0,top,W,49,PALE)
        title = ('전략 1   |   에터 형성 후 아민 도입', '전략 2   |   아민 도입 후 에터 형성')[i]
        p.text(22,top+34,title,26,NAVY,'start')
        p.text(1176,top+34,('SynthEx 핵심 두 단계','내부 확장 한 단계 + SynthEx 핵심 한 단계')[i],24,TEAL,'end')
        y = top+130
        for x,s in zip((113,500,1013),inputs[3+3*i:6+3*i],strict=True):
            molecule(p,s,x,y)
        middle = ('1-나프틸 글리시딜 에터','1-클로로-3-(이소프로필아미노)프로판-2-올')[i]
        p.text(113,top+231,'에피클로로히드린',24)
        p.text(500,top+231,middle,24)
        p.text(1013,top+231,'프로프라놀롤 자유염기',24,TEAL)
        for j,x in enumerate((266,732)):
            expansion = (i,j)==(1,0)
            color = BLUE if expansion else TEAL
            stage = '내부 확장' if expansion else ('핵심 S2' if (i,j)==(0,1) else '핵심 S1')
            p.text(x,y-45,stage,24,color)
            p.text(x,y-15,'1-나프톨' if i==j else '이소프로필아민',24)
            arrow(p,x,y+7,color)
            p.text(x,y+49,'에터 형성' if i==j else '고리 개환',24,color)
    p.box(0,727,W,47,PALE)
    p.text(600,759,NOTE,24,NAVY,bold=False)
    return p


def second(inputs):
    p = Panel(791)
    titles = ['내부 AiZynthFinder 확장   |   알켄의 에폭시화',
              '내부 AiZynthFinder 확장   |   아민에 의한 에폭사이드 개환',
              'SynthEx 전략 2 핵심 S1   |   O-알킬화에 의한 아릴 에터 형성']
    amino = '1-클로로-3-(이소프로필아미노)프로판-2-올'
    labels = ['알릴 클로라이드','mCPBA','에피클로로히드린',
              '에피클로로히드린','이소프로필아민',amino,
              '아미노클로로히드린','1-나프톨','프로프라놀롤 자유염기']
    for i,title in enumerate(titles):
        y = i*248
        p.box(0,y,W,50,BLUE if i<2 else TEAL)
        p.text(24,y+35,title,26,WHITE,'start')
        plus(p,279,y+137)
        arrow(p,662,y+137)
        for j,x in enumerate((130,444,957)):
            k = i*3+j
            molecule(p,inputs[k],x,y+137)
            p.text(x,y+231,labels[k],24,TEAL if j==2 else NAVY)
    p.box(0,744,W,47,PALE)
    p.text(600,776,NOTE,24,NAVY,bold=False)
    return p


def draw():
    from rdkit import Chem, rdBase
    trees = routes()
    mapped = trees[1][2][3]['mapped_reaction_smiles'].split('>>')[1].split('.')[0]
    m = Chem.MolFromSmiles(mapped)
    ids = {a.GetAtomMapNum():a.GetIdx() for a in m.GetAtoms()}
    paths = {}
    for element,n in [('N',4), ('O',7)]:
        check(m.GetAtomWithIdx(ids[n]).GetSymbol()==element, element)
        paths[element] = [m.GetAtomWithIdx(k).GetAtomMapNum() for k in Chem.GetShortestPath(m,ids[n],ids[8])]
    check(m.GetBondBetweenAtoms(ids[8],ids[20]) and paths=={'O':[7,6,8],'N':[4,5,6,8]}, 'connectivity')
    for a in m.GetAtoms():
        a.SetAtomMapNum(0)
    check(Chem.MolToSmiles(m)==trees[1][1][1], 'intermediate')
    FOLDER.mkdir(exist_ok=True,parents=True)
    for name,render,inputs in zip(PANELS,(comparison,second),panel_inputs(trees),strict=True):
        render(inputs).save(FOLDER/(name+'.svg'))
    data = {'rdkit':rdBase.rdkitVersion,'mapped_precursor':mapped,'paths_to_C8':paths}
    (FOLDER/'verification.json').write_text(json.dumps(data,indent=2)+'\n',encoding='utf8')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['svg','png'])
    if parser.parse_args().action == 'svg':
        draw()
    else:
        for name in PANELS:
            rasterize(FOLDER/(name+'.svg'))
        path = FOLDER/'verification.json'
        data = json.loads(path.read_text('utf8'))
        path.write_text(json.dumps(dict(data,sha256=hashes()),indent=2)+'\n',encoding='utf8')
