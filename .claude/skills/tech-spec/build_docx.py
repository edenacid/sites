"""Собирает Word-файл ТЗ из Markdown по оформлению шаблона UPROCK.

Запуск:  python -I build_docx.py <текст.md> <база.docx> <итог.docx>

База — шаблон-технического-задания.docx (или шаблон-брифа.docx той же серии): из неё берутся
стили, шрифты Roboto, логотип на обложке и подвал. Тело документа и подвал с подписями собираются
заново из Markdown. Только стандартная библиотека Python.

Разметка Markdown:
  # Заголовок                  — заголовок обложки
  **Проект:** ...              — строка проекта на обложке
  строки до первого «## »      — строки обложки (Дизайнер, Старт, Дедлайн)
  ## Раздел                    — новая страница + заголовок раздела
  *подсказка* сразу после ##   — серая курсивная подпись раздела
  *текст* отдельной строкой    — курсив (подсказка внутри раздела)
  ### Подраздел                — подзаголовок
  - пункт                      — «✦ пункт»
    - вложенный пункт          — «— пункт»
  | a | b |                    — таблица: в таблице из двух колонок все строки одинаковые, жирная —
                                 первая колонка; в таблице из 3+ колонок первая строка — шапка;
                                 <br> внутри ячейки — перенос строки
  **Подготовлено:** ...        — служебные строки в конце
  ## Подписи + таблица         — не печатается в тело, уходит в подвал на каждой странице:
     | | Заказчик | Исполнитель |
     | Имя | ... | ... |
     | Подпись | ... | ... |
     | Дата | ... | ... |
Внутри строк: **жирный**, [текст](https://ссылка), `код` (печатается как текст).
"""
import re
import sys
import zipfile
from xml.sax.saxutils import escape

W_NS = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
R_HYPER = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink'

ROBOTO = '<w:rFonts w:ascii="Roboto" w:cs="Roboto" w:eastAsia="Roboto" w:hAnsi="Roboto"/>'
SYMBOL_FONT = '<w:rFonts w:ascii="Arial Unicode MS" w:cs="Arial Unicode MS" w:eastAsia="Arial Unicode MS" w:hAnsi="Arial Unicode MS"/>'


class Doc:
    def __init__(self):
        self.parts = []
        self.links = []  # (rid, url)
        self.bm = 100

    def rid_for(self, url):
        for rid, u in self.links:
            if u == url:
                return rid
        rid = 'rIdL%d' % (len(self.links) + 1)
        self.links.append((rid, url))
        return rid

    # ---------- runs ----------
    def runs(self, text, base_rpr='', link_color='0000ee'):
        """Разбор **жирного**, [ссылок](url) и `кода` внутри строки."""
        out = []
        pos = 0
        pat = re.compile(r'\*\*(.+?)\*\*|\[([^\]]+)\]\((https?://[^)\s]+)\)|`([^`]+)`|(?<!\*)\*([^*]+)\*(?!\*)')
        for m in pat.finditer(text):
            if m.start() > pos:
                out.append(self.run(text[pos:m.start()], base_rpr))
            if m.group(1) is not None:
                out.append(self.run(m.group(1), base_rpr + '<w:b w:val="1"/><w:bCs w:val="1"/>'))
            elif m.group(5) is not None:
                out.append(self.run(m.group(5), base_rpr + '<w:i w:val="1"/><w:iCs w:val="1"/>'))
            elif m.group(2) is not None:
                rid = self.rid_for(m.group(3))
                rpr = base_rpr + '<w:color w:val="%s"/><w:u w:val="single"/>' % link_color
                out.append('<w:hyperlink r:id="%s">%s</w:hyperlink>' % (rid, self.run(m.group(2), rpr)))
            else:
                out.append(self.run(m.group(4), base_rpr))
            pos = m.end()
        if pos < len(text):
            out.append(self.run(text[pos:], base_rpr))
        return ''.join(out)

    @staticmethod
    def run(text, rpr=''):
        return '<w:r><w:rPr>%s<w:rtl w:val="0"/></w:rPr><w:t xml:space="preserve">%s</w:t></w:r>' % (rpr, escape(text))

    def bookmark(self):
        self.bm += 1
        return '<w:bookmarkStart w:colFirst="0" w:colLast="0" w:name="_tz%d" w:id="%d"/><w:bookmarkEnd w:id="%d"/>' % (self.bm, self.bm, self.bm)

    # ---------- paragraphs ----------
    def title(self, text):
        self.parts.append(
            '<w:p><w:pPr><w:pStyle w:val="Title"/><w:keepNext w:val="0"/><w:keepLines w:val="0"/>'
            '<w:shd w:fill="ffffff" w:val="clear"/><w:spacing w:after="240" w:before="480" w:line="340" w:lineRule="auto"/>'
            '<w:rPr><w:b w:val="1"/><w:bCs w:val="1"/></w:rPr></w:pPr>%s%s</w:p>'
            % (self.bookmark(), self.run(text, '<w:b w:val="1"/><w:bCs w:val="1"/>')))

    def project(self, label, value):
        rpr = ROBOTO + '<w:b w:val="1"/><w:bCs w:val="1"/><w:color w:val="0f1115"/><w:sz w:val="30"/><w:szCs w:val="30"/>'
        self.parts.append(
            '<w:p><w:pPr><w:pStyle w:val="Heading3"/><w:keepNext w:val="0"/><w:keepLines w:val="0"/>'
            '<w:shd w:fill="ffffff" w:val="clear"/><w:spacing w:after="240" w:before="480" w:line="360" w:lineRule="auto"/>'
            '<w:rPr>%s</w:rPr></w:pPr>%s%s%s</w:p>'
            % (rpr, self.bookmark(), self.run(label, rpr), self.runs(' ' + value, rpr.replace('0f1115', '000000'))))

    def cover_lines(self, lines):
        rpr = ROBOTO + '<w:sz w:val="24"/><w:szCs w:val="24"/>'
        body = []
        for i, line in enumerate(lines):
            if i:
                body.append('<w:r><w:rPr>%s</w:rPr><w:br w:type="textWrapping"/></w:r>' % rpr)
            if ':' in line:
                k, v = line.split(':', 1)
                body.append(self.run(k + ': ', rpr + '<w:color w:val="0f1115"/>'))
                body.append(self.runs(v.strip(), rpr))
            else:
                body.append(self.runs(line, rpr))
        self.parts.append(
            '<w:p><w:pPr><w:shd w:fill="ffffff" w:val="clear"/><w:spacing w:after="240" w:before="240" w:lineRule="auto"/>'
            '<w:rPr>%s</w:rPr></w:pPr>%s</w:p>' % (rpr, ''.join(body)))

    def page_break(self):
        self.parts.append('<w:p><w:pPr><w:rPr/></w:pPr><w:r><w:br w:type="page"/></w:r></w:p>')

    def h1(self, text):
        self.parts.append(
            '<w:p><w:pPr><w:pStyle w:val="Heading1"/><w:spacing w:after="200" w:before="0" w:lineRule="auto"/><w:rPr/></w:pPr>%s%s</w:p>'
            % (self.bookmark(), self.run(text)))

    def h3(self, text):
        self.parts.append('<w:p><w:pPr><w:pStyle w:val="Heading3"/><w:rPr/></w:pPr>%s%s</w:p>' % (self.bookmark(), self.runs(text)))

    def grey_hint(self, text):
        rpr = '<w:i w:val="1"/><w:iCs w:val="1"/><w:color w:val="b7b7b7"/>'
        self.parts.append('<w:p><w:pPr><w:rPr>%s</w:rPr></w:pPr>%s</w:p>' % (rpr, self.runs(text, rpr)))

    def italic(self, text):
        rpr = '<w:i w:val="1"/><w:iCs w:val="1"/>'
        self.parts.append('<w:p><w:pPr><w:rPr>%s</w:rPr></w:pPr>%s</w:p>' % (rpr, self.runs(text, rpr)))

    def para(self, text, rpr=''):
        self.parts.append('<w:p><w:pPr><w:rPr>%s</w:rPr></w:pPr>%s</w:p>' % (rpr, self.runs(text, rpr)))

    def bullet(self, text):
        self.parts.append('<w:p><w:pPr><w:rPr/></w:pPr>%s%s</w:p>' % (self.run('✦ ', SYMBOL_FONT), self.runs(text)))

    def dash(self, text):
        self.parts.append('<w:p><w:pPr><w:ind w:left="360"/><w:rPr/></w:pPr>%s</w:p>' % self.runs('— ' + text))

    def empty(self):
        self.parts.append('<w:p><w:pPr><w:rPr/></w:pPr></w:p>')

    def table(self, rows):
        ncol = max(len(r) for r in rows)
        total = 9375
        if ncol == 1:
            widths = [total]
        elif ncol == 2:
            widths = [2985, 6390]
        else:
            first = 2400 if ncol == 3 else 2000
            rest = (total - first) // (ncol - 1)
            widths = [first] + [rest] * (ncol - 1)
        border = ''.join('<w:%s w:color="000000" w:space="0" w:sz="8" w:val="single"/>' % b
                         for b in ('top', 'left', 'bottom', 'right', 'insideH', 'insideV'))
        grid = ''.join('<w:gridCol w:w="%d"/>' % w for w in widths)
        xml = ['<w:tbl><w:tblPr><w:tblStyle w:val="Table1"/><w:tblW w:w="%d" w:type="dxa"/><w:jc w:val="left"/>'
               '<w:tblBorders>%s</w:tblBorders><w:tblLayout w:type="fixed"/><w:tblLook w:val="0600"/></w:tblPr>'
               '<w:tblGrid>%s</w:tblGrid>' % (total, border, grid)]
        for ri, row in enumerate(rows):
            row = row + [''] * (ncol - len(row))
            is_head = ri == 0 and ncol > 2
            xml.append('<w:tr><w:trPr><w:cantSplit w:val="0"/><w:tblHeader w:val="%d"/></w:trPr>' % (1 if is_head else 0))
            for ci, cell in enumerate(row):
                bold = is_head or (ci == 0 and ncol <= 2)
                rpr = ROBOTO + ('<w:b w:val="1"/><w:bCs w:val="1"/>' if bold else '') + \
                    '<w:color w:val="0f1115"/><w:sz w:val="%d"/><w:szCs w:val="%d"/>' % ((24, 24) if ncol == 2 else (20, 20))
                paras = cell.split('<br>') if cell else ['']
                cell_xml = ''.join(
                    '<w:p><w:pPr><w:widowControl w:val="0"/><w:spacing w:line="240" w:lineRule="auto"/><w:rPr>%s</w:rPr></w:pPr>%s</w:p>'
                    % (rpr, self.runs(p.strip(), rpr)) for p in paras)
                xml.append('<w:tc><w:tcPr><w:tcW w:w="%d" w:type="dxa"/><w:tcMar><w:top w:w="80" w:type="dxa"/>'
                           '<w:left w:w="100" w:type="dxa"/><w:bottom w:w="80" w:type="dxa"/><w:right w:w="100" w:type="dxa"/>'
                           '</w:tcMar></w:tcPr>%s</w:tc>' % (widths[ci], cell_xml))
            xml.append('</w:tr>')
        xml.append('</w:tbl>')
        self.parts.append(''.join(xml))
        self.empty()

    def label_line(self, label, value):
        rpr = ROBOTO + '<w:sz w:val="24"/><w:szCs w:val="24"/>'
        self.parts.append('<w:p><w:pPr><w:rPr><w:b w:val="1"/><w:bCs w:val="1"/></w:rPr></w:pPr>%s%s</w:p>'
                          % (self.run(label, '<w:b w:val="1"/><w:bCs w:val="1"/>'), self.runs(' ' + value, rpr)))


def split_row(line):
    cells = line.strip().strip('|').split('|')
    return [c.strip() for c in cells]


def parse(md, doc):
    lines = md.splitlines()
    i = 0
    signatures = None
    cover = []
    section_started = False
    first_section = True
    prev_kind = None  # 'text' | 'head' | 'hint'
    pending_blank = False

    def body_gap():
        if pending_blank and prev_kind == 'text':
            doc.empty()

    while i < len(lines):
        line = lines[i].rstrip()
        s = line.strip()
        if not s:
            pending_blank = True
            i += 1
            continue
        if s.startswith('<!--'):
            while '-->' not in lines[i]:
                i += 1
                if i >= len(lines):
                    sys.exit('Ошибка: комментарий <!-- не закрыт (нет -->)')
            i += 1
            continue
        if not section_started:
            if s.startswith('# '):
                doc.title(s[2:].strip())
            elif s.startswith('**Проект:**'):
                doc.project('Проект:', s[len('**Проект:**'):].strip())
            elif s.startswith('## '):
                if cover:
                    doc.cover_lines(cover)
                section_started = True
                continue
            else:
                cover.append(s)
            i += 1
            continue
        if s.startswith('## '):
            name = s[3:].strip()
            if name == 'Подписи':
                rows = []
                i += 1
                while i < len(lines) and (not lines[i].strip() or lines[i].strip().startswith('|')):
                    if lines[i].strip().startswith('|') and not re.match(r'^\|[\s\-:|]+\|$', lines[i].strip()):
                        rows.append(split_row(lines[i]))
                    i += 1
                signatures = rows
                continue
            doc.page_break()
            doc.h1(name)
            first_section = False
            prev_kind, pending_blank = 'head', False
            if i + 1 < len(lines) and re.match(r'^\*[^*].*\*$', lines[i + 1].strip()):
                doc.grey_hint(lines[i + 1].strip()[1:-1])
                i += 1
            i += 1
            continue
        if s.startswith('### '):
            doc.h3(s[4:].strip())
            prev_kind, pending_blank = 'head', False
            i += 1
            continue
        if s.startswith('|'):
            rows = []
            while i < len(lines) and lines[i].strip().startswith('|'):
                if not re.match(r'^\|[\s\-:|]+\|$', lines[i].strip()):
                    rows.append(split_row(lines[i]))
                i += 1
            doc.table(rows)
            prev_kind, pending_blank = 'head', False
            continue
        m = re.match(r'^\*\*(Подготовлено|Дата|Для):\*\*\s*(.*)$', s)
        if m:
            doc.label_line(m.group(1) + ':', m.group(2))
            prev_kind, pending_blank = 'head', False
            i += 1
            continue
        body_gap()
        if re.match(r'^ {2,}- ', line):
            doc.dash(s[2:])
        elif s.startswith('- '):
            doc.bullet(s[2:])
        elif re.match(r'^\*[^*].*\*$', s):
            doc.italic(s[1:-1])
        else:
            doc.para(s)
        prev_kind, pending_blank = 'text', False
        i += 1
    return signatures


def footer_xml(head, signatures):
    """Подвал: две колонки «Заказчик / Исполнитель», строки — имя, подпись, дата."""
    if signatures:
        data = {r[0]: (r[1:] + ['', ''])[:2] for r in signatures[1:] if r}
        roles = (signatures[0][1:] + ['Заказчик', 'Исполнитель'][len(signatures[0][1:]):])[:2]
    else:
        data, roles = {}, ['Заказчик', 'Исполнитель']
    names = data.get('Имя', ['ФИО / Название компании'] * 2)
    signs = data.get('Подпись', ['__________'] * 2)
    dates = data.get('Дата', ['[дата составления документа]'] * 2)
    no_border = ''.join('<w:%s w:color="ffffff" w:space="0" w:sz="8" w:val="single"/>' % b for b in ('top', 'left', 'bottom', 'right'))

    def cell(text, bold):
        rpr = ROBOTO + ('<w:b w:val="1"/><w:bCs w:val="1"/>' if bold else '') + '<w:color w:val="0f1115"/><w:sz w:val="20"/><w:szCs w:val="20"/>'
        return ('<w:tc><w:tcPr><w:tcW w:w="4680" w:type="dxa"/><w:tcBorders>%s</w:tcBorders><w:shd w:fill="auto" w:val="clear"/>'
                '<w:tcMar><w:top w:w="0" w:type="dxa"/><w:left w:w="0" w:type="dxa"/><w:bottom w:w="0" w:type="dxa"/>'
                '<w:right w:w="0" w:type="dxa"/></w:tcMar><w:vAlign w:val="top"/></w:tcPr><w:p><w:pPr>'
                '<w:spacing w:after="0" w:before="0" w:line="240" w:lineRule="auto"/><w:rPr>%s</w:rPr></w:pPr>'
                '<w:r><w:rPr>%s<w:rtl w:val="0"/></w:rPr><w:t xml:space="preserve">%s</w:t></w:r></w:p></w:tc>'
                % (no_border, rpr, rpr, escape(text)))

    def row(a, b, bold, height):
        return ('<w:tr><w:trPr><w:cantSplit w:val="0"/><w:trHeight w:val="%d" w:hRule="atLeast"/></w:trPr>%s%s</w:tr>'
                % (height, cell(a, bold), cell(b, bold)))

    border = ''.join('<w:%s w:color="ffffff" w:space="0" w:sz="8" w:val="single"/>' % b
                     for b in ('top', 'left', 'bottom', 'right', 'insideH', 'insideV'))
    tbl = ('<w:tbl><w:tblPr><w:tblStyle w:val="Table2"/><w:tblW w:w="9360" w:type="dxa"/><w:jc w:val="left"/>'
           '<w:tblBorders>%s</w:tblBorders><w:tblLayout w:type="fixed"/><w:tblLook w:val="0600"/></w:tblPr>'
           '<w:tblGrid><w:gridCol w:w="4680"/><w:gridCol w:w="4680"/></w:tblGrid>' % border)
    tbl += row(roles[0], roles[1], True, 351)
    tbl += row(names[0], names[1], False, 321)
    tbl += row(signs[0], signs[1], False, 480)
    tbl += row(dates[0], dates[1], False, 321)
    tbl += '</w:tbl>'
    return head + '<w:p><w:pPr><w:rPr/></w:pPr></w:p>' + tbl + '<w:p><w:pPr><w:rPr/></w:pPr></w:p></w:ftr>'


def build(md_path, base_path, out_path):
    import os
    if os.path.abspath(out_path) == os.path.abspath(base_path):
        sys.exit('Ошибка: итоговый файл совпадает с шаблоном — шаблон был бы перезаписан')
    md = open(md_path, encoding='utf-8').read()
    doc = Doc()
    signatures = parse(md, doc)

    zin = zipfile.ZipFile(base_path)
    document = zin.read('word/document.xml').decode('utf-8')
    head = document[:document.index('<w:body>') + len('<w:body>')]
    body = document[document.index('<w:body>') + len('<w:body>'):document.index('</w:body>')]
    sect = body[body.rindex('<w:sectPr'):]
    # всё, что стоит до заголовка обложки (пустые строки и логотип), переносим как есть
    m_title = re.search(r'<w:pStyle w:val="Title"\s*/>', body)
    if not m_title:
        sys.exit('Ошибка: в базовом .docx нет заголовка обложки (стиль Title) — возьмите шаблон-технического-задания.docx')
    title_at = m_title.start()
    title_start = max(body.rfind('<w:p ', 0, title_at), body.rfind('<w:p>', 0, title_at))
    prefix = body[:title_start] if title_start > 0 else ''
    new_document = head + prefix + ''.join(doc.parts) + sect + '</w:body></w:document>'

    rels = zin.read('word/_rels/document.xml.rels').decode('utf-8')
    rels = re.sub(r'<Relationship [^>]*Type="%s"[^>]*/>' % re.escape(R_HYPER), '', rels)
    extra = ''.join('<Relationship Id="%s" Type="%s" Target="%s" TargetMode="External"/>' % (rid, R_HYPER, escape(url, {'"': '&quot;'}))
                    for rid, url in doc.links)
    rels = rels.replace('</Relationships>', extra + '</Relationships>')

    footer = zin.read('word/footer1.xml').decode('utf-8')
    footer_head = footer[:footer.index('<w:ftr')]
    footer_head += footer[footer.index('<w:ftr'):footer.index('>', footer.index('<w:ftr')) + 1]
    new_footer = footer_xml(footer_head, signatures)

    with zipfile.ZipFile(out_path, 'w', zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            if item.filename == 'word/document.xml':
                zout.writestr(item, new_document)
            elif item.filename == 'word/_rels/document.xml.rels':
                zout.writestr(item, rels)
            elif item.filename == 'word/footer1.xml':
                zout.writestr(item, new_footer)
            else:
                zout.writestr(item, zin.read(item.filename))
    print('ok:', out_path, '| ссылок:', len(doc.links), '| подписи:', 'есть' if signatures else 'пустые')


if __name__ == '__main__':
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    if len(sys.argv) != 4:
        print(__doc__)
        sys.exit(1)
    build(sys.argv[1], sys.argv[2], sys.argv[3])
