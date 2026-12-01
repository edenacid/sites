# -*- coding: utf-8 -*-
"""Собирает .xlsx конкурентного анализа из JSON. Только стандартная библиотека Python.

Запуск: python build_xlsx.py content.json "путь/конкурентный-анализ.xlsx"
Формат JSON — references/content-example.json.
"""
import json, sys, zipfile
from xml.sax.saxutils import escape

src, OUT = sys.argv[1], sys.argv[2]
D = json.load(open(src, encoding="utf-8"))
SITES = [(c["name"], c["url"]) for c in D["competitors"]]
N = len(SITES)

def col(i):
    s = ""
    i += 1
    while i:
        i, r = divmod(i - 1, 26)
        s = chr(65 + r) + s
    return s

def cell(ref, text, style, formula=None):
    if formula:
        return f'<c r="{ref}" s="{style}" t="str"><f>{escape(formula)}</f><v>{escape(text)}</v></c>'
    if not text:
        return f'<c r="{ref}" s="{style}"/>'
    return (f'<c r="{ref}" s="{style}" t="inlineStr"><is><t xml:space="preserve">'
            f'{escape(text)}</t></is></c>')

def sheet_main():
    ncols = N + 3
    rows = []
    cs = [cell("A1", D.get("first_header", "Название проекта"), 1)]
    for i, (name, url) in enumerate(SITES):
        n2 = name.replace('"', "'")
        u2 = url.replace('"', "%22")
        if len(u2) > 255:
            sys.exit(f"Ссылка у «{name}» длиннее 255 символов — сократите её")
        cs.append(cell(f"{col(i+1)}1", name, 7, f'HYPERLINK("{u2}","{n2}")'))
    cs.append(cell(f"{col(N+1)}1", D.get("our_header", "Наш проект"), 1))
    cs.append(cell(f"{col(N+2)}1", D.get("conclusions_header", "Выводы"), 1))
    rows.append(f'<row r="1" ht="30" customHeight="1">{"".join(cs)}</row>')
    r = 1
    for it in D["rows"]:
        r += 1
        if "section" in it:
            cs = [cell(f"{col(c)}{r}", it["section"] if c == 0 else "", 2) for c in range(ncols)]
        else:
            label = it.get("label")
            if not label:
                sys.exit(f"Строка {r}: нет названия (label)")
            cells = it.get("cells", [])
            if len(cells) != N:
                sys.exit(f"Строка «{label}»: {len(cells)} ячеек, а конкурентов {N}")
            cs = [cell(f"A{r}", label, 8 if it.get("sub") else 3)]
            cs += [cell(f"{col(i+1)}{r}", t, 4) for i, t in enumerate(cells)]
            cs.append(cell(f"{col(N+1)}{r}", it.get("ours", ""), 5))
            cs.append(cell(f"{col(N+2)}{r}", it.get("conclusions", ""), 6))
        rows.append(f'<row r="{r}">{"".join(cs)}</row>')
    widths = [26] + [40] * (N + 1) + [52]
    cols = "".join(f'<col min="{i+1}" max="{i+1}" width="{w}" customWidth="1"/>' for i, w in enumerate(widths))
    return ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
            '<sheetViews><sheetView workbookViewId="0" zoomScale="90">'
            '<pane xSplit="1" ySplit="1" topLeftCell="B2" activePane="bottomRight" state="frozen"/>'
            '</sheetView></sheetViews>'
            f'<cols>{cols}</cols><sheetData>{"".join(rows)}</sheetData></worksheet>')

def sheet_sources():
    rows = []
    for r, (a, b) in enumerate(D.get("sources", [["Что", "Где"]]), start=1):
        rows.append(f'<row r="{r}">{cell(f"A{r}", a, 1 if r == 1 else 3)}{cell(f"B{r}", b, 1 if r == 1 else 4)}</row>')
    return ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
            '<cols><col min="1" max="1" width="30" customWidth="1"/><col min="2" max="2" width="120" customWidth="1"/></cols>'
            f'<sheetData>{"".join(rows)}</sheetData></worksheet>')

STYLES = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">
<fonts count="5">
<font><sz val="10"/><name val="Arial"/></font>
<font><b/><sz val="10"/><color rgb="FFFFFFFF"/><name val="Arial"/></font>
<font><b/><sz val="10"/><name val="Arial"/></font>
<font><b/><u/><sz val="10"/><color rgb="FFFFFFFF"/><name val="Arial"/></font>
<font><i/><sz val="10"/><name val="Arial"/></font>
</fonts>
<fills count="7">
<fill><patternFill patternType="none"/></fill>
<fill><patternFill patternType="gray125"/></fill>
<fill><patternFill patternType="solid"><fgColor rgb="FF262626"/></patternFill></fill>
<fill><patternFill patternType="solid"><fgColor rgb="FF3C78D8"/></patternFill></fill>
<fill><patternFill patternType="solid"><fgColor rgb="FFF3F3F3"/></patternFill></fill>
<fill><patternFill patternType="solid"><fgColor rgb="FFE8F0FE"/></patternFill></fill>
<fill><patternFill patternType="solid"><fgColor rgb="FFEFEFEF"/></patternFill></fill>
</fills>
<borders count="2">
<border><left/><right/><top/><bottom/><diagonal/></border>
<border><left style="thin"><color rgb="FFD9D9D9"/></left><right style="thin"><color rgb="FFD9D9D9"/></right><top style="thin"><color rgb="FFD9D9D9"/></top><bottom style="thin"><color rgb="FFD9D9D9"/></bottom><diagonal/></border>
</borders>
<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>
<cellXfs count="9">
<xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/>
<xf numFmtId="0" fontId="1" fillId="2" borderId="1" xfId="0" applyFont="1" applyFill="1" applyBorder="1" applyAlignment="1"><alignment vertical="center" wrapText="1"/></xf>
<xf numFmtId="0" fontId="1" fillId="3" borderId="1" xfId="0" applyFont="1" applyFill="1" applyBorder="1"/>
<xf numFmtId="0" fontId="2" fillId="4" borderId="1" xfId="0" applyFont="1" applyFill="1" applyBorder="1" applyAlignment="1"><alignment vertical="top" wrapText="1"/></xf>
<xf numFmtId="0" fontId="0" fillId="0" borderId="1" xfId="0" applyBorder="1" applyAlignment="1"><alignment vertical="top" wrapText="1"/></xf>
<xf numFmtId="0" fontId="0" fillId="5" borderId="1" xfId="0" applyFill="1" applyBorder="1" applyAlignment="1"><alignment vertical="top" wrapText="1"/></xf>
<xf numFmtId="0" fontId="0" fillId="6" borderId="1" xfId="0" applyFill="1" applyBorder="1" applyAlignment="1"><alignment vertical="top" wrapText="1"/></xf>
<xf numFmtId="0" fontId="3" fillId="2" borderId="1" xfId="0" applyFont="1" applyFill="1" applyBorder="1" applyAlignment="1"><alignment vertical="center" wrapText="1"/></xf>
<xf numFmtId="0" fontId="4" fillId="4" borderId="1" xfId="0" applyFont="1" applyFill="1" applyBorder="1" applyAlignment="1"><alignment vertical="top" wrapText="1"/></xf>
</cellXfs>
</styleSheet>'''

CT = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
<Default Extension="xml" ContentType="application/xml"/>
<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>
<Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>
<Override PartName="/xl/worksheets/sheet2.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>
<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>
</Types>'''

RELS = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>
</Relationships>'''

WB = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">
<sheets><sheet name="Конкурентный анализ" sheetId="1" r:id="rId1"/><sheet name="Источники" sheetId="2" r:id="rId2"/></sheets>
</workbook>'''

WBRELS = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/>
<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet2.xml"/>
<Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>
</Relationships>'''


_name = D.get("sheet_name", "Конкурентный анализ")
if len(_name) > 31 or any(ch in _name for ch in '[]:*?/\\'):
    sys.exit("Имя листа: не длиннее 31 символа и без символов [ ] : * ? / \\")
SHEET = escape(_name, {'"': "&quot;"})
WB = WB.replace("Конкурентный анализ", SHEET)
with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
    z.writestr("[Content_Types].xml", CT)
    z.writestr("_rels/.rels", RELS)
    z.writestr("xl/workbook.xml", WB)
    z.writestr("xl/_rels/workbook.xml.rels", WBRELS)
    z.writestr("xl/styles.xml", STYLES)
    z.writestr("xl/worksheets/sheet1.xml", sheet_main())
    z.writestr("xl/worksheets/sheet2.xml", sheet_sources())
print("ok", OUT)
