"""Create a DOCX and check its PDF export. Constrained Markdown per SKILL.md."""
import argparse
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata
from pathlib import Path
from zipfile import ZipFile

try:
    import pymupdf
    from PIL import Image
    from docx import Document
    from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT, WD_TAB_LEADER
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Cm, Emu, Pt, RGBColor
except ImportError as exc:
    raise SystemExit(f'Missing document dependency: {exc.name}. See validation/document_conversion_test.md') from None

from decimal import InvalidOperation

from build_report_context import update_progress_record
from check_numbers import ASSET, MARK, bound_provenance_path, build_facts, validate, validate_file
from report_facts import PROJECT, require

CHAPTER_PT = 13
RECOMMENDED_MAX_PAGES = 22
MAX_PAGES = 23
REVIEW_NOTICE_PREFIX = '[검토용 부분 검증·미검증 보고서]'


def run(paragraph, text, size=10, bold=False):
    part = paragraph.add_run(text)
    part.font.name = 'Calibri'
    part.font.size = Pt(size)
    part.font.bold = bold
    part._element.get_or_add_rPr().rFonts.set(qn('w:eastAsia'), '맑은 고딕')
    if bold:
        part.font.color.rgb = RGBColor.from_string('153D57')
    return part


def paragraph(doc, text, size=10, bold=False, center=False, keep=False, style=None):
    p = doc.add_paragraph(style=style)
    if center:
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.keep_with_next = keep
    run(p, text, size, bold)
    return p


def column_widths(rows, available):
    # Balance typical and longest entries, counting full-width glyphs twice.
    # Dampen outliers and reserve a minimum for short labels and numbers.
    weights = []
    for column in zip(*rows):
        lengths = [sum(2 if unicodedata.east_asian_width(c) in 'WF' else 1 for c in text)
                   for text in column]
        demand = 0.7 * sum(lengths) / len(lengths) + 0.3 * max(lengths)
        weights.append(1.5 + demand ** 0.5)
    floor = Pt(35)
    extra = available - floor * len(weights)
    # Only enforce the floor on narrow columns, not at the expense of prose.
    shares = [max(0, available * w / sum(weights) - floor) for w in weights]
    return [Emu(round(floor + extra * s / sum(shares))) for s in shares]


def table(doc, lines, available, *, asset_id=None):
    cells = [[s.strip() for s in line[1:-1].split('|')] for line in lines]
    require(len(cells) >= 3 and all(re.fullmatch(':?-{3,}:?', s) for s in cells[1]), 'table divider / data row')
    n = len(cells[0])
    require(1 < n <= 7 and all(len(row) == n for row in cells), 'table columns (2–7, consistent)')
    del cells[1]
    # Only the overview uses digit typography for these Korean labels. Keep
    # the validated Markdown and all other tables (including raw scores) intact.
    if asset_id == 'TAB-8':
        labels = (('첫 단계 반응', '1단계 반응'), ('두 번째 단계 반응', '2단계 반응'),
                  ('상위 세 개 예측 결과', '상위 3개 예측 결과'))
        for row in cells[1:]:
            for j, text in enumerate(row):
                for source, display in labels:
                    text = text.replace(source, display)
                row[j] = text
    obj = doc.add_table(rows=len(cells),cols=n)
    obj.style = 'Table Grid'
    obj.autofit = False
    widths = column_widths(cells, available)
    for column, width in zip(obj.columns, widths):
        column.width = width
    margins = OxmlElement('w:tblCellMar')
    for side in ('left', 'right'):
        margin = OxmlElement('w:' + side)
        margin.set(qn('w:type'), 'dxa')
        margin.set(qn('w:w'), str(Pt(4).twips))
        margins.append(margin)
    obj._tbl.tblPr.insert_element_before(margins, 'w:tblLook')
    for i, row in enumerate(cells):
        props = obj.rows[i]._tr.get_or_add_trPr()
        props.append(OxmlElement('w:cantSplit'))
        if i == 0:
            props.append(OxmlElement('w:tblHeader'))
        for cell, text, width in zip(obj.rows[i].cells, row, widths):
            cell.width = width
            p = cell.paragraphs[0]
            p.paragraph_format.space_after = Pt(2)
            p.paragraph_format.space_before = Pt(2)
            p.paragraph_format.line_spacing = 1.0
            p.paragraph_format.keep_with_next = i == 0 or (asset_id == 'TAB-4' and i < len(cells)-1)
            if i == 0:
                shade = OxmlElement('w:shd')
                shade.set(qn('w:fill'), 'E4F0F5')
                cell._tc.get_or_add_tcPr().append(shade)
            run(p,text,9,i==0)


def contents(doc, headings, available):
    paragraph(doc, '목차', 13, True, keep=True)
    for number, title in enumerate(headings, 1):
        row = paragraph(doc, f'{number}.', 11, True)
        fmt = row.paragraph_format
        fmt.keep_together = True
        fmt.space_after = Pt(8)
        fmt.left_indent, fmt.first_line_indent = Pt(28), Pt(-28)
        fmt.tab_stops.add_tab_stop(Pt(28))
        fmt.tab_stops.add_tab_stop(Emu(available), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)
        run(row, f'\t{title}\t', 11)
        field = OxmlElement('w:fldSimple')
        field.set(qn('w:instr'), f'PAGEREF Chapter{number}')
        field.set(qn('w:dirty'), 'true')
        field.append(run(row, '?', 11, True)._r)
        row._p.append(field)


def chapter(doc, number, title):
    p = paragraph(doc, f'{number}. {title}', CHAPTER_PT, True, keep=True, style='Heading 1')
    start = OxmlElement('w:bookmarkStart')
    start.set(qn('w:name'), f'Chapter{number}')
    start.set(qn('w:id'), str(number))
    p.runs[0]._r.addprevious(start)
    end = OxmlElement('w:bookmarkEnd')
    end.set(qn('w:id'), str(number))
    p._p.append(end)


def _style_callout(p, fill='FDECEC', border='B42318'):
    pPr = p._p.get_or_add_pPr()
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear')
    shd.set(qn('w:color'), 'auto')
    shd.set(qn('w:fill'), fill)
    pPr.append(shd)
    pBdr = OxmlElement('w:pBdr')
    for side in ('top', 'left', 'bottom', 'right'):
        el = OxmlElement('w:' + side)
        el.set(qn('w:val'), 'single')
        el.set(qn('w:sz'), '8')
        el.set(qn('w:space'), '4')
        el.set(qn('w:color'), border)
        pBdr.append(el)
    pPr.append(pBdr)


def _add_review_banner(doc, banner_text):
    head = doc.add_paragraph()
    head.paragraph_format.space_before = Pt(4)
    head.paragraph_format.space_after = Pt(2)
    head.paragraph_format.keep_with_next = True
    head.paragraph_format.keep_together = True
    head.paragraph_format.left_indent = Cm(0.4)
    head.paragraph_format.right_indent = Cm(0.4)
    _style_callout(head)
    r1 = run(head, '[검토용 미검증·부분 검증 보고서 — 자동 검증 FAIL]', 10.5, True)
    r1.font.color.rgb = RGBColor.from_string('912018')

    detail = doc.add_paragraph()
    detail.paragraph_format.space_before = Pt(0)
    detail.paragraph_format.space_after = Pt(14)
    detail.paragraph_format.line_spacing = 1.1
    detail.paragraph_format.keep_together = True
    detail.paragraph_format.left_indent = Cm(0.4)
    detail.paragraph_format.right_indent = Cm(0.4)
    _style_callout(detail)
    r2 = run(detail, banner_text, 9, False)
    r2.font.color.rgb = RGBColor.from_string('7A271A')


def make_document(lines, path, *, review_banner=None, allow_missing_refs=False, allow_uncaptioned_tables=False):
    doc = Document()
    doc.core_properties.author = ''
    doc.core_properties.last_modified_by = ''
    section = doc.sections[0]
    section.page_width, section.page_height = Cm(21), Cm(29.7)
    section.left_margin = section.right_margin = section.top_margin = section.bottom_margin = Cm(2)
    section.footer_distance = Cm(1)
    available = section.page_width - section.left_margin - section.right_margin
    normal = doc.styles['Normal'].paragraph_format
    normal.space_after, normal.line_spacing = Pt(5), 1.2
    normal.widow_control = True
    for name, before in [('Heading 1', 14), ('Heading 2', 9)]:
        heading = doc.styles[name].paragraph_format
        heading.space_before, heading.space_after = Pt(before), Pt(4)
        heading.line_spacing = 1.1
        heading.keep_together = True
    footer = section.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    if review_banner:
        tag = run(footer, '[검토용 미검증·부분 검증본]   ', 8.5, True)
        tag.font.color.rgb = RGBColor.from_string('912018')
    field = OxmlElement('w:fldSimple')
    field.set(qn('w:instr'),'PAGE')
    footer._p.append(field)
    title = paragraph(doc,lines[0][2:],19,True,True,style='Title').paragraph_format
    title.space_before, title.space_after = Pt(26 if review_banner else 38), Pt(14 if review_banner else 26)
    title.left_indent = title.right_indent = Cm(1.5)
    if review_banner:
        _add_review_banner(doc, review_banner)
    headings = [l[3:] for l in lines if l.startswith('## ')]
    if allow_missing_refs:
        require(bool(headings), 'at least one ## heading required')
    else:
        require(headings and any('참고문헌' in h for h in headings), 'headings / references required')
    contents(doc, headings, available)
    chapters = iter(enumerate(headings, 1))
    # Start the body on a fresh page without a standalone break paragraph.
    first_body = len(doc.paragraphs)
    references = False
    i, figures, tables = 1, 0, 0
    while i < len(lines):
        line = lines[i]
        i += 1
        asset = ASSET.fullmatch(line)
        if asset and asset[1]:
            source = PROJECT / asset[4]
            with Image.open(source) as image:
                w, h = image.size
                image.verify()
            with Image.open(source) as image:
                image.load()
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.keep_with_next = True
            p.paragraph_format.keep_together = True
            p.paragraph_format.space_before = Pt(5)
            p.paragraph_format.space_after = Pt(1)
            p.paragraph_format.line_spacing = 1.0
            # Leave room for two landscape panels, but give portrait diagrams
            # more height for small labels. Preserve the original aspect ratio.
            height_limit = Cm(17 if h > w else 11.3)
            width = Emu(min(available, height_limit * w / h))
            p.add_run().add_picture(str(source),width=width)
            figures += 1
            caption = paragraph(doc,f'그림 {figures}. {asset[3]}',9,True,True)
            caption.paragraph_format.keep_together = True
            caption.paragraph_format.keep_with_next = False
            caption.paragraph_format.line_spacing = 1.05
        elif asset:
            tables += 1
            caption = paragraph(doc,f'표 {tables}. {asset[3]}',9,True,keep=True)
            caption.paragraph_format.keep_together = True
            caption.paragraph_format.space_after = Pt(3)
            start = i
            while i < len(lines) and lines[i].startswith('|'):
                i += 1
            table(doc, lines[start:i], available, asset_id=asset[2])
        elif allow_uncaptioned_tables and line.startswith('|'):
            tables += 1
            caption = paragraph(doc, f'표 {tables}. [등록 캡션 누락 — 검토용 렌더링]', 9, True, keep=True)
            caption.paragraph_format.keep_together = True
            caption.paragraph_format.space_after = Pt(3)
            start = i - 1
            while i < len(lines) and lines[i].startswith('|'):
                i += 1
            table(doc, lines[start:i], available, asset_id=None)
        elif line.startswith('## '):
            references = '참고문헌' in line
            chapter(doc, *next(chapters))
        elif line.startswith('### '):
            paragraph(doc,line[4:],11,True,keep=True,style='Heading 2')
        else:
            require(not line.startswith(('#','|','```')), 'unsupported syntax')
            bullet = line.startswith('- ')
            p = paragraph(doc,line[2:] if bullet else line,style='List Bullet' if bullet else None)
            if references:
                fmt = p.paragraph_format
                fmt.keep_together = True
                fmt.line_spacing, fmt.space_after = 1.1, Pt(3)
                if not bullet and re.match(r'\d+[.)]\s', line):
                    fmt.left_indent, fmt.first_line_indent = Pt(17), Pt(-17)
    doc.paragraphs[first_body].paragraph_format.page_break_before = True
    doc.save(path)
    with ZipFile(path) as archive:
        require(archive.testzip() is None, 'DOCX ZIP error')
    doc = Document(path)
    require(len(doc.inline_shapes)==figures and len(doc.tables)==tables,'DOCX object count')
    return figures,tables


def export_pdf(docx,pdf,engine):
    if engine == 'word':
        import win32com.client
        app = win32com.client.DispatchEx('Word.Application')
        try:
            app.Visible = False
            app.DisplayAlerts = 0
            app.AutomationSecurity = 3
            opened = app.Documents.Open(str(docx),ReadOnly=True,AddToRecentFiles=False,Visible=False)
            try:
                opened.Repaginate()
                require(opened.Fields.Update() == 0, 'Word could not resolve contents fields')
                opened.Repaginate()
                require(opened.Fields.Update() == 0, 'Word could not refresh contents pages')
                opened.ExportAsFixedFormat(str(pdf),17,False,0,0,1,1,0,False)
            finally:
                opened.Close(False)
        finally:
            app.Quit(False)
    else:
        office = shutil.which('soffice')
        require(office, 'soffice not found')
        subprocess.run([office,'-env:UserInstallation='+(docx.parent/'office').as_uri(),
                        '--headless','--convert-to','pdf','--outdir',str(docx.parent),str(docx)],check=True,timeout=120)


def inspect_pdf(pdf,figures,tables):
    with pymupdf.open(pdf) as doc:
        require(1 <= len(doc) <= MAX_PAGES, f'{len(doc)} pages; revise Markdown to fit {MAX_PAGES} including cover')
        text, images = [],0
        figure_pages = []
        for page in doc:
            t = page.get_text()
            require(t.strip() and '\ufffd' not in t,'blank page or replacement glyph')
            footer = page.get_text(clip=pymupdf.Rect(0,page.rect.height-55,page.rect.width,page.rect.height))
            require(str(page.number+1) in footer.split(),f'page number {page.number+1}')
            count = len(page.get_image_info())
            images += count
            figure_pages.extend([page.number] * count)
            text.append(t)
        compact = re.sub(r'\s+','',''.join(text))
        require('목차' in compact and '참고문헌' in compact, 'PDF Korean / headings')
        require(images >= figures,'PDF missing image')
        for i, page_number in enumerate(figure_pages[:min(figures, 2)], 1):
            require(re.search(rf'그림{i}\.', re.sub(r'\s+', '', text[page_number])),
                    f'figure {i} and caption must share a page')
        for label,count in [('그림',figures),('표',tables)]:
            for n in range(1,count+1):
                require(f'{label}{n}.' in compact, f'caption {label}{n}')
        return len(doc),images


def verify_contents(docx, pdf):
    """Check the rendered cover against actual chapter starts and cache live fields."""
    doc = Document(docx)
    titles = [p.text for p in doc.paragraphs if p.style.name == 'Heading 1']
    fields = doc._element.body.xpath('./w:p/w:fldSimple')
    require(titles and len(titles) == len(fields), 'missing contents entries')
    compact = lambda text: re.sub(r'\s+', '', text)
    with pymupdf.open(pdf) as pages:
        cover = pages[0]
        text = compact(cover.get_text(clip=pymupdf.Rect(0, 0, cover.rect.width, cover.rect.height-55)))
        entries = []
        for page in pages[1:]:
            # Match the chapter style, allowing for Word's font size rounding.
            spans = (span for block in page.get_text('dict', flags=0)['blocks']
                     for line in block['lines'] for span in line['spans'])
            headings = compact(''.join(s['text'] for s in spans if abs(s['size']-CHAPTER_PT) < 0.3))
            while headings:
                i = len(entries)
                require(i < len(titles) and headings.startswith(compact(titles[i])),
                        f'unexpected chapter heading on page {page.number+1}')
                label = compact(titles[i])
                headings = headings[len(label):]
                number = str(page.number+1)
                entries.append(re.escape(label) + r'[.·…]*' + number)
                field = fields[i]
                require(field.get(qn('w:instr')) == f'PAGEREF Chapter{i+1}', 'wrong chapter reference')
                field.find(qn('w:r') + '/' + qn('w:t')).text = number
        require(len(entries) == len(titles) and re.search('목차' + ''.join(entries) + '$', text),
                'page 1 contents missing or inconsistent with actual chapter starts')
    # Word exports read-only; retain the validated numbers even in viewers that
    # do not evaluate PAGEREF. Keep the bookmarks and fields for future reflow.
    doc.save(docx)


def _render_review_claims(line, facts):
    """Expand only verified {{key=value}} markers; keep unknown/mismatched/unresolved markers verbatim."""
    def _sub(match):
        key, val = match.groups()
        if key in facts:
            try:
                if facts[key].matches(val):
                    return val
            except InvalidOperation:
                pass
        return match.group(0)
    return MARK.sub(_sub, line)


def parse_review_lines(text, facts):
    """Parse an unverified review draft safely without guessing or fabricating values."""
    output, review, parse_warnings = [], [], []
    banner = None
    pending = False
    in_table = False
    widths = []
    for num, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line:
            in_table = False
            continue
        if line.startswith(REVIEW_NOTICE_PREFIX):
            banner = line[len(REVIEW_NOTICE_PREFIX):].strip() or (
                '학술적 자동 검증 상태: FAIL (미검증·부분 검증). 상세 오류는 validation_summary.md를 확인한다.'
            )
            continue
        asset = ASSET.fullmatch(line)
        if pending:
            require(line.startswith('|'), f'line {num}: missing table after caption')
            pending, in_table = False, True
        if asset:
            bang, key, caption, name = asset.groups()
            source_file = (PROJECT / name).resolve()
            require(source_file.is_relative_to(PROJECT) and source_file.is_file() and source_file.stat().st_size,
                    f'line {num}: missing asset file {name}')
            if bang:
                require(source_file.suffix.lower() == '.png', f'line {num}: image asset must be .png ({key})')
            pending, in_table = not bang, False
            output.append(f'{bang}[{key} {_render_review_claims(caption, facts)}]({name})')
            continue
        if line.startswith('|'):
            require(line.endswith('|'), f'line {num}: table row missing closing pipe')
            if not in_table:
                in_table = True
                parse_warnings.append(
                    f'line {num}: 등록 캡션 없는 Markdown 표를 검토용으로 렌더링함(최종 제출 전 등록 캡션 필요)'
                )
            cells = [cell.strip() for cell in line[1:-1].split('|')]
            width = len(cells)
            require(2 <= width <= 7, f'line {num}: table needs 2–7 columns')
            if not widths or widths[-1][0] != len(output):
                widths.append([len(output), width, 0])
            current = widths[-1]
            require(current[1] == width, f'line {num}: inconsistent column count')
            if current[2] == 1:
                require(all(re.fullmatch(':?-{3,}:?', c) for c in cells), f'line {num}: invalid Markdown divider')
            current[0] += 1
            current[2] += 1
        else:
            in_table = False
            require(not (line.startswith('#') and not line.startswith(('# ', '## ', '### '))) and not line.startswith('```'),
                    f'line {num}: unsupported Markdown block syntax')
        if re.search(r'\d', MARK.sub('', line)):
            review.append(num)
        output.append(_render_review_claims(line, facts))
    require(not pending, 'missing table after caption')
    require(all(x[2] >= 3 for x in widths), 'table missing data rows')
    require(output and output[0].startswith('# '), 'title (# 제목) required on first line')
    require(any(l.startswith('## ') for l in output), 'at least one ## heading required')
    if banner is None:
        banner = (
            '학술적 자동 검증 상태: FAIL (미검증·부분 검증). 본 문서는 검토용으로 변환된 미검증·부분 검증본이며 '
            '최종 검증 통과본이 아니다. 잔여 오류 상세는 validation_summary.md를 확인한다.'
        )
    return output, review, banner, parse_warnings


def inspect_pdf_review(pdf, figures, tables):
    """Inspect a review-output PDF: verify readability, collect layout warnings without discarding output."""
    warnings = []
    with pymupdf.open(pdf) as doc:
        require(len(doc) >= 1, 'empty PDF')
        if len(doc) > MAX_PAGES:
            warnings.append(f'허용 상한 초과: 실제 {len(doc)}쪽 (허용 상한 {MAX_PAGES}쪽, 권장 {RECOMMENDED_MAX_PAGES}쪽 이내)')
        elif len(doc) > RECOMMENDED_MAX_PAGES:
            warnings.append(f'권장 분량 초과(상한 이내): 실제 {len(doc)}쪽 (권장 {RECOMMENDED_MAX_PAGES}쪽 이내, 상한 {MAX_PAGES}쪽)')
        text, images = [], 0
        for page in doc:
            t = page.get_text()
            require(t.strip() and '\ufffd' not in t, f'blank page or replacement glyph on page {page.number + 1}')
            footer = page.get_text(clip=pymupdf.Rect(0, page.rect.height - 55, page.rect.width, page.rect.height))
            if str(page.number + 1) not in footer.split():
                warnings.append(f'쪽번호 미검출: page {page.number + 1}')
            images += len(page.get_image_info())
            text.append(t)
        compact = re.sub(r'\s+', '', ''.join(text))
        if '참고문헌' not in compact:
            warnings.append('참고문헌 절 미검출')
        if images < figures:
            warnings.append(f'PDF 이미지 수 부족: expected >= {figures}, actual {images}')
        return len(doc), images, warnings


def _append_conversion_summary(
    summary_path,
    *,
    source,
    out,
    academic_status,
    artifact_status,
    pages=None,
    figures=None,
    tables=None,
    images=None,
    warnings=None,
    failure_reason=None,
):
    summary_path.parent.mkdir(parents=True, exist_ok=True)
    section = [
        '',
        '## 5. 파일 생성 및 문서 변환 상태 (DOCX·PDF)',
        '',
        f'- **원고 파일 (`report.md`):** `{source}` ({"존재" if source.is_file() else "미존재"})',
        f'- **학술적 자동 검증 상태:** **{academic_status}**',
        f'- **DOCX·PDF 변환 및 파일 생성 상태:** **{artifact_status}**',
    ]
    if pages is not None:
        limit_note = (
            f'권장 {RECOMMENDED_MAX_PAGES}쪽 이내 충족'
            if pages <= RECOMMENDED_MAX_PAGES
            else (f'권장 {RECOMMENDED_MAX_PAGES}쪽 초과 / 허용 상한 {MAX_PAGES}쪽 이내' if pages <= MAX_PAGES
                  else f'허용 상한 {MAX_PAGES}쪽 초과')
        )
        section.append(f'- **생성 파일:** `{out / "report.docx"}`, `{out / "report.pdf"}`')
        section.append(f'- **실제 쪽수:** {pages}쪽 ({limit_note})')
        section.append(f'- **자산 현황:** 그림 {figures}개, 표 {tables}개, PDF 이미지 {images}개')
    if warnings:
        section.append('- **레이아웃·변환 참고 경고:**')
        for w in warnings:
            section.append(f'  - {w}')
    if failure_reason:
        section.append(f'- **실제 생성 불가 사유:** {failure_reason}')
    section.append('')

    if summary_path.is_file():
        existing = summary_path.read_text('utf-8')
        marker = '\n## 5. 파일 생성 및 문서 변환 상태 (DOCX·PDF)'
        if marker in existing:
            existing = existing.split(marker)[0].rstrip()
        summary_path.write_text(existing + '\n' + '\n'.join(section), encoding='utf-8', newline='\n')
    else:
        header = [
            '# 보고서 자동 검증 및 산출물 생성 요약',
            '',
            '## 1. 판정 요약 (학술적 검증 상태와 파일 생성 상태 별도 판정)',
            '',
            f'- **학술적 자동 검증 상태:** **{academic_status}**',
            f'- **DOCX·PDF 변환 및 파일 생성 상태:** **{artifact_status}**',
        ]
        summary_path.write_text('\n'.join(header + section), encoding='utf-8', newline='\n')


def _describe_strict_failure(source, raw_text, facts, sample=False):
    """Determine underlying strict validation failure reason for clear reporting in review mode."""
    has_banner = REVIEW_NOTICE_PREFIX in raw_text
    if not has_banner:
        try:
            lines, _, _, review = validate_file(source, facts, sample=sample)
            return None, lines, review
        except ValueError as exc:
            return str(exc), None, None

    bound_path = bound_provenance_path(source)
    probe_text = bound_path.read_text('utf-8-sig') if bound_path.is_file() else raw_text
    stripped = '\n'.join(ln for ln in probe_text.splitlines() if not ln.strip().startswith(REVIEW_NOTICE_PREFIX))
    try:
        validate(stripped, facts, sample=sample)
        return '검토용 미검증·부분 검증 표지가 포함된 원고(조립 단계 검증 실패)', None, None
    except ValueError as exc:
        return f'검토용 미검증 원고(공식 검증 실패: {exc})', None, None


def convert(source, out, engine, *, sample=False, review_output=False, summary_path=None):
    raw_text = source.read_text('utf-8-sig')
    facts = build_facts()
    stem = 'conversion-sample' if sample else 'report'
    dest = [out / (stem + ext) for ext in ('.docx', '.pdf')]
    require(not any(x.exists() for x in dest), 'existing output: use a fresh --out directory')
    summary = summary_path if summary_path is not None else (out / 'validation_summary.md')

    if not review_output:
        require(REVIEW_NOTICE_PREFIX not in raw_text, 'review-output draft cannot be converted in strict mode')
        lines, _, _, review = validate_file(source, facts, sample=sample)
        with tempfile.TemporaryDirectory() as tmp:
            docx, pdf = (Path(tmp) / x.name for x in dest)
            figures, tables = make_document(lines, docx)
            export_pdf(docx, pdf, engine)
            pages, images = inspect_pdf(pdf, figures, tables)
            verify_contents(docx, pdf)
            out.mkdir(parents=True, exist_ok=True)
            for src, target in zip((docx, pdf), dest):
                with src.open('rb') as reader, target.open('xb') as writer:
                    shutil.copyfileobj(reader, writer)
        if not sample:
            update_progress_record(
                out,
                dict(
                    academic_validation_status='PASS (공식 수치·형식·쪽수 검증 통과)',
                    markdown_created=f'예 ({source.name})' if source.is_file() else '아니오',
                    docx_created=f'예 ({dest[0].name})',
                    pdf_created=f'예 ({dest[1].name})',
                    pdf_pages=f'{pages}쪽',
                ),
            )
        print(f'PASS: pages={pages}, figures={figures}, tables={tables}, PDF images={images}; review lines={review}')
        return 0

    # Review-output mode: check strict validation first so PASS vs FAIL is never blurred.
    strict_error, lines, review = _describe_strict_failure(source, raw_text, facts, sample=sample)

    if strict_error is None:
        try:
            with tempfile.TemporaryDirectory() as tmp:
                docx, pdf = (Path(tmp) / x.name for x in dest)
                figures, tables = make_document(lines, docx)
                export_pdf(docx, pdf, engine)
                pages, images = inspect_pdf(pdf, figures, tables)
                verify_contents(docx, pdf)
                out.mkdir(parents=True, exist_ok=True)
                for src, target in zip((docx, pdf), dest):
                    with src.open('rb') as reader, target.open('xb') as writer:
                        shutil.copyfileobj(reader, writer)
            if summary.is_file() or summary_path is not None:
                _append_conversion_summary(
                    summary,
                    source=source,
                    out=out,
                    academic_status='PASS (공식 수치·형식·쪽수 검증 통과)',
                    artifact_status='최종 검증본 report.docx·report.pdf 생성 완료',
                    pages=pages,
                    figures=figures,
                    tables=tables,
                    images=images,
                )
            if not sample:
                update_progress_record(
                    out,
                    dict(
                        academic_validation_status='PASS (공식 수치·형식·쪽수 검증 통과)',
                        markdown_created=f'예 ({source.name})' if source.is_file() else '아니오',
                        docx_created=f'예 ({dest[0].name})',
                        pdf_created=f'예 ({dest[1].name})',
                        pdf_pages=f'{pages}쪽',
                    ),
                )
            print(f'PASS: pages={pages}, figures={figures}, tables={tables}, PDF images={images}; review lines={review}')
            return 0
        except ValueError as layout_exc:
            # Page ceiling exceeded or TOC/layout strict check failed -> never treat as PASS; fall back to review-output FAIL.
            strict_error = f'레이아웃·쪽수 기준 미충족({layout_exc})'

    try:
        lines, review, banner, parse_warnings = parse_review_lines(raw_text, facts)
        if strict_error and strict_error not in banner:
            banner = f'{banner} [변환 판정: {strict_error}]'
        with tempfile.TemporaryDirectory() as tmp:
            docx, pdf = (Path(tmp) / x.name for x in dest)
            figures, tables = make_document(
                lines,
                docx,
                review_banner=banner,
                allow_missing_refs=True,
                allow_uncaptioned_tables=True,
            )
            export_pdf(docx, pdf, engine)
            pages, images, pdf_warnings = inspect_pdf_review(pdf, figures, tables)
            warnings = list(parse_warnings) + list(pdf_warnings)
            try:
                verify_contents(docx, pdf)
            except ValueError as toc_exc:
                warnings.append(f'목차 자동 대조 경고: {toc_exc}')
            out.mkdir(parents=True, exist_ok=True)
            for src, target in zip((docx, pdf), dest):
                with src.open('rb') as reader, target.open('xb') as writer:
                    shutil.copyfileobj(reader, writer)
        _append_conversion_summary(
            summary,
            source=source,
            out=out,
            academic_status=f'FAIL — 미검증·부분 검증 ({strict_error})',
            artifact_status='검토용 미검증 report.docx·report.pdf 생성 완료 (최종 PASS 아님)',
            pages=pages,
            figures=figures,
            tables=tables,
            images=images,
            warnings=warnings,
        )
        if not sample:
            update_progress_record(
                out,
                dict(
                    academic_validation_status=f'FAIL — 미검증·부분 검증 ({strict_error})',
                    markdown_created=f'예 ({source.name})' if source.is_file() else '아니오',
                    docx_created=f'예 (검토용 미검증 {dest[0].name})',
                    pdf_created=f'예 (검토용 미검증 {dest[1].name})',
                    pdf_pages=f'{pages}쪽',
                ),
            )
        print(
            f'VALIDATION: FAIL (review-output, 미검증·부분 검증) | '
            f'ARTIFACT: CREATED (pages={pages}, figures={figures}, tables={tables}, PDF images={images}; review lines={review})'
        )
        print('Summary:', summary)
        return 2
    except Exception as exc:
        _append_conversion_summary(
            summary,
            source=source,
            out=out,
            academic_status=f'FAIL — 미검증·부분 검증 ({strict_error})',
            artifact_status='DOCX·PDF 생성 불가 (기존 원고 및 validation_summary.md 보존)',
            failure_reason=str(exc),
        )
        if not sample:
            update_progress_record(
                out,
                dict(
                    academic_validation_status=f'FAIL — 미검증·부분 검증 ({strict_error})',
                    markdown_created=f'예 ({source.name})' if source.is_file() else '아니오',
                    docx_created=f'아니오 ({exc})',
                    pdf_created=f'아니오 ({exc})',
                    pdf_pages='미생성',
                ),
            )
        print(f'VALIDATION: FAIL | ARTIFACT: FAILED ({exc})')
        print('Summary:', summary)
        return 1


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('markdown', type=Path)
    parser.add_argument('--out', type=Path, default=PROJECT / 'report')
    parser.add_argument('--engine', choices=['word', 'libreoffice'], default='word' if sys.platform == 'win32' else 'libreoffice')
    parser.add_argument(
        '--review-output',
        action='store_true',
        help='Convert an unverified/partially verified review draft with explicit FAIL banners and update validation_summary.md (exit code 2).',
    )
    parser.add_argument('--summary', type=Path, default=None, help='Optional path for validation_summary.md (default: <out>/validation_summary.md)')
    args = parser.parse_args()
    code = convert(args.markdown, args.out, args.engine, review_output=args.review_output, summary_path=args.summary)
    raise SystemExit(code)
