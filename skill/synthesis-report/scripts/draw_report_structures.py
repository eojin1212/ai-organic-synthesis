"""Maintainer only. Draw FIG-1/2 from saved evidence, never rerun search or write results/."""
import argparse
import hashlib
import json
import re
from pathlib import Path
import xml.etree.ElementTree as ET

from PIL import Image, ImageDraw, ImageFont

from project_paths import PROJECT, font_path
from report_facts import RAW, RES, build_facts, require

OUTPUT = PROJECT / 'report-assets/structures'
NAMES = ('propranolol_target', 'candidate_1_epichlorohydrin_2step')
NAVY, TEAL, RULE = '#162B48', '#00676B', '#ACBFCA'
W = 1200


class Panel:
    def __init__(self, height):
        self.root = ET.Element('svg', xmlns='http://www.w3.org/2000/svg', width=str(W),
                               height=str(height), viewBox=f'0 0 {W} {height}')
        self.box(0, 0, W, height, '#FFFFFF')

    def box(self, x, y, w, h, color):
        ET.SubElement(self.root, 'rect', x=str(x), y=str(y), width=str(w), height=str(h), fill=color)

    def path(self, d, color=NAVY, width=3):
        ET.SubElement(self.root, 'path', d=d, stroke=color, fill='none', **{'stroke-width':str(width)})

    def text(self, x, y, value, size=26, color=NAVY, anchor='middle', bold=True):
        attrs = {'font-size':str(size), 'font-family':'Malgun Gothic, Noto Sans CJK KR, sans-serif',
                 'font-weight':'700' if bold else '400', 'text-anchor':anchor}
        node = ET.SubElement(self.root, 'text', x=str(x), y=str(y), fill=color, **attrs)
        node.text = value
        return node

    def structure(self, smiles, cx, cy, *, large=False):
        from rdkit import Chem
        from rdkit.Chem.Draw import rdMolDraw2D
        molecule = Chem.MolFromSmiles(smiles)
        require(molecule and Chem.GetFormalCharge(molecule) == 0, smiles)
        drawing = rdMolDraw2D.MolDraw2DSVG(1100, 600)
        opt = drawing.drawOptions()
        opt.clearBackground = False
        opt.padding = 0
        opt.fixedBondLength = 58 if large else 30
        opt.fixedFontSize = 38 if large else 33
        opt.bondLineWidth = 3.6 if large else 3.1
        opt.updateAtomPalette({6:(.07,.14,.22), 7:(.06,.25,.72), 8:(.76,.10,.12), 17:(.0,.43,.21)})
        drawing.DrawMolecule(molecule)
        drawing.FinishDrawing()
        offset_x, offset_y = cx - 550, cy - 300
        group = ET.SubElement(self.root, 'g', transform=f'translate({offset_x} {offset_y})',
                              **{'data-smiles':smiles})
        for element in ET.fromstring(drawing.GetDrawingText()):
            if element.tag.endswith('}path'):
                element.tag = 'path'
                group.append(element)
        pts = [drawing.GetDrawCoords(i) for i in range(molecule.GetNumAtoms())]
        return [(round(p.x + offset_x), round(p.y + offset_y)) for p in pts]

    def save(self, path):
        ET.indent(self.root)
        for label in self.root.findall('text'):
            if len(label):
                label.text = None
                for span in label:
                    span.tail = None
        ET.ElementTree(self.root).write(path, encoding='utf-8', xml_declaration=True)


def target_panel(smiles, facts):
    from rdkit import Chem
    from rdkit.Chem import Descriptors, rdMolDescriptors
    m = Chem.MolFromSmiles(smiles)
    formula = rdMolDescriptors.CalcMolFormula(m)
    mass = f'{Descriptors.MolWt(m):.3f} g/mol'
    require(formula == facts['target.formula'].display() and mass == facts['target.mw'].display(), 'target data')
    require(Chem.FindMolChiralCenters(m, includeUnassigned=True) == [(5, '?')], 'stereochemistry')
    panel = Panel(438)
    xy = panel.structure(smiles, 417, 227, large=True)
    # Locate the annotated atoms from the structure, not screen coordinates.
    for pattern, index, label, baseline in [('[CX4][NH][CX4]', 1, '이차 아민', 408),
                                            ('[CH]([OH])([CH2])[CH2]', 1, '이차 알코올', 39),
                                            ('[c][OX2][CX4]', 1, '아릴 에터', 408),
                                            ('c1ccc2ccccc2c1', None, '나프탈렌 골격', 39)]:
        atoms = m.GetSubstructMatch(Chem.MolFromSmarts(pattern))
        require(atoms, label)
        atom = min(atoms, key=lambda i: xy[i][1]) if index is None else atoms[index]
        x, y = xy[atom]
        bottom = baseline > y
        start = y + 23 if bottom else y - (9 if index is None else 23)
        end = baseline - 30 if bottom else baseline + 10
        ET.SubElement(panel.root, 'path', d=f'M{x} {start} V{end}', stroke=TEAL,
                      **{'stroke-width':'2', 'stroke-dasharray':'6 4'})
        panel.text(x, baseline, label, 27, TEAL)
    panel.box(844, 30, 2, 378, RULE)
    panel.text(885, 78, '프로프라놀롤', 36, anchor='start')
    panel.text(886, 124, '자유염기', 28, TEAL, 'start')
    for y, title, value in [(189, '분자식', formula), (281, '몰질량', mass), (373, '입체화학', '미지정')]:
        panel.text(886, y, title, 24, '#455E74', 'start', False)
        text = panel.text(886, y+39, value, 30, NAVY, 'start')
        if value == formula:
            # The Korean font lacks some Unicode subscript digits (notably 6).
            text.text = None
            for part in re.findall(r'[A-Za-z]+|\d+', formula):
                sub = part.isdigit()
                ET.SubElement(text, 'tspan', y=str(y+39+ (7 if sub else 0)),
                              **{'font-size':'22' if sub else '30'}).text = part
    return panel


def route_panel(tree, reactions, facts):
    from analyze_aizynth_routes import retro_to_forward_steps, collect_leaves, mol_name
    steps = retro_to_forward_steps(tree)
    leaves = dict(collect_leaves(tree))
    require(len(leaves) == 3 and all(leaves.values()), 'stock at search time')
    require(steps[0]['product']['smiles'] == steps[1]['reactants'][1]['smiles'], 'intermediate')
    panel = Panel(780)
    panel.box(0, 0, W, 68, NAVY)
    panel.text(25, 46, '프로프라놀롤의 2단계 합성 경로', 33, '#FFFFFF', 'start')
    panel.text(1174, 45, '경로 상태 점수   ' + facts['az.score'].display(), 27, '#FFFFFF', 'end')
    for i, (step, record) in enumerate(zip(steps, reactions, strict=True)):
        require(step['forward_reaction_smiles'] == record['reaction_smiles'] and
                step['template_code'] == record['template_code'], 'reaction order or template')
        stage = record['id']
        y = 68 + i*302
        panel.box(0, y, W, 57, '#EAF2F5')
        panel.text(25, y+38, stage, 30, TEAL, 'start')
        title = ['O-알킬화에 의한 아릴 에터 형성', '친핵성 에폭사이드 개환에 의한 β-아미노 알코올 형성'][i]
        panel.text(94, y+38, title, 27, NAVY, 'start')
        panel.text(1174, y+38, '정책 확률   '+facts[f'az.{stage}.policy'].display(), 26, TEAL, 'end')
        mid = y+156
        panel.path(f'M269 {mid} h34 M286 {mid-17} v34', NAVY, 4)
        panel.path(f'M663 {mid} H751 M732 {mid-12} L752 {mid} L732 {mid+12}', NAVY, 4)
        for n, (x, comp) in enumerate(zip((134, 480, 978), [*step['reactants'], step['product']], strict=True)):
            smi = comp['smiles']
            panel.structure(smi, x, mid)
            label = '프로프라놀롤 자유염기' if smi == tree['smiles'] else mol_name(smi)
            panel.text(x, y+282, label, 25, TEAL if n == 2 else NAVY)
    panel.box(0, 672, W, 2, RULE)
    panel.text(600, 714, '탐색 재고 기준 충족   |   ZINC: 1-나프톨·이소프로필아민    /    보충 카탈로그: 에피클로로히드린', 24)
    panel.text(600, 758, '주요 반응물만 표시한 경로이며, 상태 점수와 정책 확률은 실험 수율이나 성공 확률이 아니다.', 24, '#354D64', bold=False)
    return panel


def draw():
    from rdkit import rdBase
    facts = build_facts()
    tree = json.loads((RAW/'aizynth_selected_route.json').read_text('utf8'))
    reactions = json.loads((RAW/'route_reactions.json').read_text('utf8'))['steps']
    require(tree['smiles'] == facts['target.smiles'].display(), 'free base')
    OUTPUT.mkdir(parents=True, exist_ok=True)
    target_panel(tree['smiles'], facts).save(OUTPUT/(NAMES[0]+'.svg'))
    route_panel(tree, reactions, facts).save(OUTPUT/(NAMES[1]+'.svg'))
    print('RDKit', rdBase.rdkitVersion, OUTPUT)


def rasterize(path):
    # Render the same SVG paths; use the project's Korean fonts for text because
    # MuPDF's SVG font substitution does not reliably support Hangul.
    import pymupdf
    root = ET.parse(path).getroot()
    labels = root.findall('{*}text')
    for item in labels:
        root.remove(item)
    ET.register_namespace('', 'http://www.w3.org/2000/svg')
    scale = 3
    with pymupdf.open(stream=ET.tostring(root), filetype='svg') as doc:
        pix = doc[0].get_pixmap(matrix=pymupdf.Matrix(scale, scale))
    image = Image.frombytes('RGB', (pix.width, pix.height), pix.samples)
    canvas = ImageDraw.Draw(image)
    for label in labels:
        a = label.attrib
        if len(label):
            x = int(a['x'])*scale
            for span in label:
                font = ImageFont.truetype(str(font_path(True)), int(span.get('font-size'))*scale)
                canvas.text((x,int(span.get('y'))*scale), span.text, font=font, anchor='ls', fill=a['fill'])
                x += canvas.textlength(span.text, font=font)
            continue
        font = ImageFont.truetype(str(font_path(a['font-weight']=='700')), int(a['font-size'])*scale)
        point = (int(a['x'])*scale, int(a['y'])*scale)
        anchor = {'start':'ls', 'middle':'ms', 'end':'rs'}[a['text-anchor']]
        l,t,r,b = canvas.textbbox(point, label.text, font=font, anchor=anchor)
        require(0 <= l < r <= image.width and 0 <= t < b <= image.height, label.text)
        canvas.text(point, label.text, font=font, anchor=anchor, fill=a['fill'])
    image.save(path.with_suffix('.png'), dpi=(538,538))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['svg','png'])
    if parser.parse_args().action == 'svg':
        draw()
    else:
        for name in NAMES:
            rasterize(OUTPUT/(name+'.svg'))
        paths = [folder/(name+ext) for folder in (OUTPUT, RES/'figures') for name in NAMES
                 for ext in ('.svg','.png') if folder == OUTPUT or ext == '.png' or name == NAMES[0]]
        digests = {p.relative_to(PROJECT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
        (OUTPUT/'sha256.json').write_text(json.dumps(digests, indent=2)+'\n', encoding='utf8')
