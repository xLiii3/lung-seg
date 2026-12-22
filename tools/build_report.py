from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / "artifacts"
OUT = ROOT / "胸片肺野分割项目复盘.docx"

BODY_FONT = "SimSun"
HEAD_FONT = "Microsoft YaHei"
CODE_FONT = "Consolas"
DARK = "1F3864"
BLUE = "2F5597"
GRAY = "595959"
LIGHT = "EEF3FA"
LIGHT2 = "F7F9FC"
BORDER = "D9E2F3"


def set_east_asia(font_obj, east):
    font_obj.name = east
    rpr = font_obj.element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    rfonts.set(qn("w:ascii"), east)
    rfonts.set(qn("w:hAnsi"), east)
    rfonts.set(qn("w:eastAsia"), east)


def style_font(style, latin, east, size, bold=False, color=None, italic=False):
    style.font.name = latin
    style.font.size = Pt(size)
    style.font.bold = bold
    style.font.italic = italic
    if color:
        style.font.color.rgb = RGBColor.from_string(color)
    rpr = style.element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    rfonts.set(qn("w:ascii"), latin)
    rfonts.set(qn("w:hAnsi"), latin)
    rfonts.set(qn("w:eastAsia"), east)


def add_bottom_border(paragraph, color=DARK, size=8, space=4):
    ppr = paragraph._p.get_or_add_pPr()
    pbdr = ppr.find(qn("w:pBdr"))
    if pbdr is None:
        pbdr = OxmlElement("w:pBdr")
        ppr.append(pbdr)
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), str(size))
    bottom.set(qn("w:space"), str(space))
    bottom.set(qn("w:color"), color)
    pbdr.append(bottom)


def add_page_number(paragraph):
    run = paragraph.add_run("第 ")
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = "PAGE"
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    run._r.append(fld_begin)
    run._r.append(instr)
    run._r.append(fld_end)
    paragraph.add_run(" 页")


def shade_cell(cell, color):
    tcpr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), color)
    shd.set(qn("w:val"), "clear")
    tcpr.append(shd)


def set_cell_margins(cell, top=80, bottom=80, left=100, right=100):
    tcpr = cell._tc.get_or_add_tcPr()
    tcmar = OxmlElement("w:tcMar")
    for side, val in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        node = OxmlElement(f"w:{side}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcmar.append(node)
    tcpr.append(tcmar)


def set_table_borders(table):
    tblpr = table._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), "4")
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), BORDER)
        borders.append(el)
    tblpr.append(borders)


def set_repeat_header(row):
    trpr = row._tr.get_or_add_trPr()
    header = OxmlElement("w:tblHeader")
    header.set(qn("w:val"), "true")
    trpr.append(header)


def no_split(row):
    trpr = row._tr.get_or_add_trPr()
    cant = OxmlElement("w:cantSplit")
    cant.set(qn("w:val"), "true")
    trpr.append(cant)


def set_col_widths(table, widths):
    for idx, width in enumerate(widths):
        table.columns[idx].width = Cm(width)
    for row in table.rows:
        for cell, width in zip(row.cells, widths):
            cell.width = Cm(width)


def write_cell(cell, text, bold=False, color=None, size=9, align=WD_ALIGN_PARAGRAPH.LEFT):
    cell.text = ""
    p = cell.paragraphs[0]
    p.alignment = align
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.15
    run = p.add_run(str(text))
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.name = HEAD_FONT
    run._element.rPr.rFonts.set(qn("w:eastAsia"), "微软雅黑")
    if color:
        run.font.color.rgb = RGBColor.from_string(color)


def add_table(headers, rows, widths, caption, font_size=9, align=None):
    cap = doc.add_paragraph(style="TableCaption")
    cap.add_run(caption)
    table = doc.add_table(rows=1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.style = "Table Grid"
    table.autofit = False
    set_table_borders(table)

    header_row = table.rows[0]
    set_repeat_header(header_row)
    no_split(header_row)
    for i, text in enumerate(headers):
        cell = header_row.cells[i]
        shade_cell(cell, DARK)
        set_cell_margins(cell)
        write_cell(cell, text, bold=True, color="FFFFFF", size=font_size)

    for row_idx, row in enumerate(rows):
        cells = table.add_row().cells
        no_split(table.rows[-1])
        for i, text in enumerate(row):
            if row_idx % 2 == 1:
                shade_cell(cells[i], LIGHT2)
            set_cell_margins(cells[i])
            alignment = WD_ALIGN_PARAGRAPH.LEFT
            if align and i in align:
                alignment = align[i]
            write_cell(cells[i], text, size=font_size, align=alignment)

    set_col_widths(table, widths)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return table


def add_figure(path, caption, width_cm):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(2)
    p.add_run().add_picture(str(path), width=Cm(width_cm))
    cap = doc.add_paragraph(caption, style="FigureCaption")
    return cap


def add_code(text):
    p = doc.add_paragraph(style="CodeBlock")
    for idx, line in enumerate(text.splitlines()):
        if idx:
            p.add_run().add_break()
        p.add_run(line)
    return p


def add_bullets(items):
    for item in items:
        p = doc.add_paragraph(style="List Bullet Custom")
        p.add_run(item)


def H1(text):
    p = doc.add_heading(text, level=1)
    return p


def H2(text):
    return doc.add_heading(text, level=2)


def H3(text):
    return doc.add_heading(text, level=3)


def P(text):
    return doc.add_paragraph(text, style="Body")


def Lead(text):
    return doc.add_paragraph(text, style="Lead")


def build():
    global doc
    doc = Document()
    doc.core_properties.title = "胸片肺野分割项目复盘"
    doc.core_properties.subject = "U-Net 肺野分割课程项目复盘"
    doc.core_properties.author = "项目实践记录"

    section = doc.sections[0]
    section.page_width = Cm(21)
    section.page_height = Cm(29.7)
    section.left_margin = Cm(2.2)
    section.right_margin = Cm(2.2)
    section.top_margin = Cm(2.4)
    section.bottom_margin = Cm(2.4)
    section.header_distance = Cm(1.2)
    section.footer_distance = Cm(1.2)
    section.different_first_page_header_footer = True

    styles = doc.styles

    normal = styles["Normal"]
    style_font(normal, BODY_FONT, BODY_FONT, 10.5, color="000000")
    normal.paragraph_format.line_spacing = 1.5
    normal.paragraph_format.space_after = Pt(6)

    body = styles.add_style("Body", 1)
    body.base_style = normal
    style_font(body, BODY_FONT, BODY_FONT, 10.5)
    body.paragraph_format.first_line_indent = Cm(0.74)
    body.paragraph_format.line_spacing = 1.5
    body.paragraph_format.space_after = Pt(6)
    body.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

    lead = styles.add_style("Lead", 1)
    lead.base_style = normal
    style_font(lead, HEAD_FONT, HEAD_FONT, 10.5, color=GRAY, italic=False)
    lead.paragraph_format.line_spacing = 1.4
    lead.paragraph_format.space_after = Pt(10)

    h1 = styles["Heading 1"]
    style_font(h1, HEAD_FONT, HEAD_FONT, 18, bold=True, color=DARK)
    h1.paragraph_format.space_before = Pt(18)
    h1.paragraph_format.space_after = Pt(8)
    h1.paragraph_format.keep_with_next = True
    add_bottom_border_to_style(h1)

    h2 = styles["Heading 2"]
    style_font(h2, HEAD_FONT, HEAD_FONT, 13, bold=True, color=BLUE)
    h2.paragraph_format.space_before = Pt(14)
    h2.paragraph_format.space_after = Pt(5)
    h2.paragraph_format.keep_with_next = True

    h3 = styles["Heading 3"]
    style_font(h3, HEAD_FONT, HEAD_FONT, 11.5, bold=True, color=DARK)
    h3.paragraph_format.space_before = Pt(9)
    h3.paragraph_format.space_after = Pt(3)
    h3.paragraph_format.keep_with_next = True

    fig_cap = styles.add_style("FigureCaption", 1)
    fig_cap.base_style = normal
    style_font(fig_cap, HEAD_FONT, HEAD_FONT, 9, color=GRAY)
    fig_cap.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    fig_cap.paragraph_format.space_after = Pt(10)
    fig_cap.paragraph_format.line_spacing = 1.2

    tbl_cap = styles.add_style("TableCaption", 1)
    tbl_cap.base_style = normal
    style_font(tbl_cap, HEAD_FONT, HEAD_FONT, 9, bold=True, color=DARK)
    tbl_cap.paragraph_format.space_before = Pt(6)
    tbl_cap.paragraph_format.space_after = Pt(3)
    tbl_cap.paragraph_format.keep_with_next = True
    tbl_cap.paragraph_format.line_spacing = 1.2

    code = styles.add_style("CodeBlock", 1)
    code.base_style = normal
    style_font(code, CODE_FONT, CODE_FONT, 8.5, color="1F1F1F")
    code.paragraph_format.left_indent = Cm(0.35)
    code.paragraph_format.right_indent = Cm(0.2)
    code.paragraph_format.space_before = Pt(4)
    code.paragraph_format.space_after = Pt(8)
    code.paragraph_format.line_spacing = 1.0
    ppr = code.element.get_or_add_pPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), "F4F6FA")
    shd.set(qn("w:val"), "clear")
    ppr.append(shd)

    bullet = styles.add_style("List Bullet Custom", 1)
    bullet.base_style = styles["List Bullet"]
    style_font(bullet, BODY_FONT, BODY_FONT, 10.5)
    bullet.paragraph_format.left_indent = Cm(0.74)
    bullet.paragraph_format.first_line_indent = Cm(-0.37)
    bullet.paragraph_format.space_after = Pt(3)
    bullet.paragraph_format.line_spacing = 1.4
    bullet.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT

    toc_head = styles["TOC Heading"]
    style_font(toc_head, HEAD_FONT, HEAD_FONT, 22, bold=True, color=DARK)
    toc_head.paragraph_format.space_before = Pt(8)
    toc_head.paragraph_format.space_after = Pt(8)
    e = toc_head.element.get_or_add_pPr()
    pbdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), "8")
    bottom.set(qn("w:space"), "4")
    bottom.set(qn("w:color"), DARK)
    pbdr.append(bottom)
    e.append(pbdr)

    # Header / footer
    header = section.header
    hp = header.paragraphs[0]
    hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    hp.paragraph_format.space_after = Pt(0)
    hr = hp.add_run("胸片肺野分割项目复盘  ·  2026.12")
    hr.font.size = Pt(8)
    hr.font.color.rgb = RGBColor.from_string("7F7F7F")
    hr.font.name = HEAD_FONT
    hr._element.rPr.rFonts.set(qn("w:eastAsia"), "微软雅黑")
    add_bottom_border(hp, color=BORDER, size=4, space=2)

    footer = section.footer
    fp = footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_page_number(fp)
    for run in fp.runs:
        run.font.size = Pt(8)
        run.font.color.rgb = RGBColor.from_string("7F7F7F")

    # Page numbering: cover is 0, first content page is 1.
    sect_pr = section._sectPr
    pg_num = OxmlElement("w:pgNumType")
    pg_num.set(qn("w:start"), "0")
    cols = sect_pr.find(qn("w:cols"))
    if cols is not None:
        cols.addprevious(pg_num)
    else:
        sect_pr.append(pg_num)

    # Cover
    for _ in range(3):
        doc.add_paragraph().paragraph_format.space_after = Pt(0)
    label = doc.add_paragraph()
    label.paragraph_format.space_after = Pt(18)
    lr = label.add_run("PROJECT REVIEW  /  2026")
    lr.font.size = Pt(10)
    lr.font.bold = True
    lr.font.color.rgb = RGBColor.from_string(BLUE)
    lr.font.name = HEAD_FONT
    lr._element.rPr.rFonts.set(qn("w:eastAsia"), "微软雅黑")

    title = doc.add_paragraph()
    title.paragraph_format.space_after = Pt(6)
    tr = title.add_run("胸片肺野分割")
    tr.font.size = Pt(36)
    tr.font.bold = True
    tr.font.color.rgb = RGBColor.from_string(DARK)
    tr.font.name = HEAD_FONT
    tr._element.rPr.rFonts.set(qn("w:eastAsia"), "微软雅黑")

    subtitle = doc.add_paragraph()
    subtitle.paragraph_format.space_after = Pt(14)
    sr = subtitle.add_run("从 704 对有掩码胸片到可复现的 U-Net 系统")
    sr.font.size = Pt(17)
    sr.font.color.rgb = RGBColor.from_string(GRAY)
    sr.font.name = HEAD_FONT
    sr._element.rPr.rFonts.set(qn("w:eastAsia"), "微软雅黑")

    rule = doc.add_paragraph()
    rule.paragraph_format.space_before = Pt(2)
    rule.paragraph_format.space_after = Pt(18)
    add_bottom_border(rule, color=DARK, size=12, space=1)

    intro = doc.add_paragraph()
    intro.paragraph_format.line_spacing = 1.8
    intro.paragraph_format.space_after = Pt(24)
    ir = intro.add_run(
        "这是一份按时间顺序写下来的项目复盘：我怎样把数据、模型、训练、评估和演示页面"
        "一步步做出来，途中遇到了什么问题，最后怎样验收。它不是问答合集，也不是代码说明书。"
    )
    ir.font.size = Pt(12)
    ir.font.color.rgb = RGBColor.from_string("404040")
    ir.font.name = BODY_FONT
    ir._element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")

    result = doc.add_table(rows=2, cols=3)
    result.alignment = WD_TABLE_ALIGNMENT.LEFT
    result.autofit = False
    set_table_borders(result)
    for i, text in enumerate(["测试集 Dice", "Otsu 基线", "训练时间"]):
        c = result.rows[0].cells[i]
        shade_cell(c, DARK)
        set_cell_margins(c, 120, 120, 120, 120)
        write_cell(c, text, bold=True, color="FFFFFF", size=9, align=WD_ALIGN_PARAGRAPH.CENTER)
    for i, text in enumerate(["0.9652", "0.3422", "约 4 分钟"]):
        c = result.rows[1].cells[i]
        shade_cell(c, LIGHT)
        set_cell_margins(c, 140, 140, 120, 120)
        write_cell(c, text, bold=True, color=DARK, size=15, align=WD_ALIGN_PARAGRAPH.CENTER)
    set_col_widths(result, [5.2, 5.2, 5.2])

    doc.add_paragraph().paragraph_format.space_after = Pt(8)
    info = doc.add_paragraph()
    info.paragraph_format.line_spacing = 1.5
    ir2 = info.add_run("项目路径：D:\\lung-seg\n文档日期：2026 年 12 月")
    ir2.font.size = Pt(10)
    ir2.font.color.rgb = RGBColor.from_string(GRAY)
    ir2.font.name = HEAD_FONT
    ir2._element.rPr.rFonts.set(qn("w:eastAsia"), "微软雅黑")

    doc.add_page_break()

    # Contents
    doc.add_paragraph("阅读路线", style="TOC Heading")
    P(
        "这份文档按项目推进的顺序写，建议从第 1 章读到第 8 章；"
        "如果时间紧，可以先看第 1、5、6、8 章，再回到第 9 章照着跑一遍。"
    )
    add_table(
        ["章", "标题", "这一章讲什么"],
        [
            ["01", "起点：我到底要做成什么", "目标、最终结果，以及整条路线"],
            ["02", "环境与数据：先让项目能跑", "PyCharm、解释器、800/704/96、划分和检查"],
            ["03", "让每张图正确进入模型", "Dataset、归一化、增强、缓存、256 的取舍"],
            ["04", "模型与训练：U-Net 和 30 轮", "结构、损失、训练曲线、最佳轮次"],
            ["05", "测试：0.9652 与 Otsu 的 0.34", "指标、来源拆分、Otsu 失败的真正原因"],
            ["06", "错误分析：少数难例", "肺内高密度影、腹部假阳性、肺尖漏分"],
            ["07", "演示与工程化", "Streamlit 页面、首帧耗时、浏览器验收"],
            ["08", "面试讲述：把线讲成 3 分钟", "3 分钟版、1 分钟版、讲述边界"],
            ["09", "复现清单：从新电脑到结果", "命令、预期输出、验收清单"],
            ["10", "局限与下一步", "现在没做什么，以及我会先做什么"],
        ],
        widths=[1.2, 6.4, 8.8],
        caption="表 A  文档阅读路线",
        font_size=9,
        align={0: WD_ALIGN_PARAGRAPH.CENTER},
    )
    doc.add_page_break()

    # Chapter 1
    H1("01 起点：我到底要做成什么")
    Lead("先把目标、结果和整条路线说清楚，后面再回到每个环节。")
    P("这张图是我实际走的六个环节：")
    add_figure(ART / "workflow.png", "图 1  从 704 对数据到 Streamlit 演示的六个环节", 13.2)
    P(
        "这张图没有把“调参”单独列成一步。原因很简单：这个项目里真正花时间的不是改学习率，"
        "而是让数据配对、划分、缓存、评估和页面都能站得住。"
        "后面每一章都对应图里的一个环节，遇到问题就在发生的地方讲，解决完继续往前走。"
    )
    P(
        "这个项目开始于一个很具体的任务：给一张正面胸片，标出左右肺野的像素范围。"
        "它不是给胸片分类，也不是判断有没有肺炎；模型只回答一个二值问题——每个像素是不是肺野。"
    )
    P(
        "我拿到项目目录时，里面已经有 800 张 PNG 和 704 张 mask，还有两个没写完的脚本。"
        "第一眼看上去是“数据有了，只差模型”，但真正开始跑才发现，数据配对、患者划分、掩码检查、"
        "缓存和评估口径，任何一个环节没处理好，后面的 0.96 都可能只是碰巧。"
    )
    P("我给自己的验收标准不是“模型能跑”，而是四件事：")
    add_bullets(
        [
            "数据划分能解释：训练、验证、测试三套之间没有同一患者的图片；",
            "训练能复现：从同一份 csv 和同一个随机种子，能重新得到同一组划分；",
            "评估有数字：在没参与训练的 108 张测试图上，有 Dice、IoU、Precision、Recall；",
            "演示能用：别人上传一张胸片，能看到掩码并下载结果。",
        ]
    )
    P(
        "最后这四件事都做到了。测试集 108 张，U-Net 的 Dice 是 0.9652，Otsu 阈值基线是 0.3422；"
        "训练 30 轮总共约 250 秒，最佳轮次是第 29 轮，验证集 Dice 0.9619。"
    )

    # Chapter 2
    H1("02 环境与数据：先让项目能跑")
    Lead("模型之前，先把解释器、目录和 800/704/96 这三个数字理清。")
    H2("2.1 先在 PyCharm 里固定解释器")
    P(
        "机器默认的 Python 是 3.15，但当时 PyTorch 对 3.15 的支持还不确定。"
        "我没有在系统 Python 上硬装，而是用 Python 3.12.10 建了一个项目虚拟环境，"
        "再让 PyCharm 指向 .venv\\Scripts\\python.exe。这样后面不管 PyCharm 的终端还是系统终端，"
        "用的都是同一套包，不会出现“我在终端能跑、点 Run 就报错”的情况。"
    )
    P("这次实际用到的环境如下。版本写在这里，是为了让别人复现时知道差异可能从哪里来。")
    add_table(
        ["项目", "版本 / 配置"],
        [
            ["操作系统", "Windows"],
            ["Python", "3.12.10"],
            ["PyTorch", "2.11.0+cu128"],
            ["CUDA", "12.8"],
            ["GPU", "NVIDIA GeForce RTX 5060 Ti，16GB 显存"],
            ["NumPy", "2.5.5"],
            ["pandas", "3.1.2"],
            ["scikit-image", "0.26.0"],
            ["SciPy", "1.18.1"],
            ["Streamlit", "1.68.0"],
            ["Pillow", "13.0.0"],
            ["Matplotlib", "3.11.2"],
        ],
        widths=[4.2, 11.2],
        caption="表 2  本次运行环境",
        font_size=9,
    )
    P("在项目根目录建环境、装依赖的命令是：")
    add_code(
        "python -m venv .venv\n"
        ".\\.venv\\Scripts\\Activate.ps1\n"
        "python -m pip install --upgrade pip\n"
        "python -m pip install -r requirements.txt"
    )
    P(
        "装完以后，先跑一次显卡检查。这个命令看起来简单，但它能区分“torch 装了”和“torch 能用 GPU”这两件不同的事。"
    )
    add_code(
        "python -c \"import torch; print(torch.__version__, torch.cuda.is_available(), torch.cuda.get_device_name(0))\""
    )
    P(
        "如果 cuda.is_available() 是 False，先不要怀疑模型。大概率是装成了 CPU 版 torch，"
        "或者虚拟环境里根本没有装对版本。按 PyTorch 官网当前 CUDA 12.8 的命令重装 torch，再检查一次。"
    )

    H2("2.2 原目录里的两个脚本不能直接跑")
    P(
        "原目录里已经有 config.py 和 prepare_data.py，但 prepare_data.py 有几处笔误。"
        "如果直接运行，会先被语法错误拦住；即使把语法改到能跑，算出来的划分也可能是错的。"
        "我先把脚本从头读了一遍，把问题分成两类：一类是语法/拼写，一类是逻辑。"
    )
    add_table(
        ["位置", "原来的问题", "修法"],
        [
            ["导入", "from pip._internal.models import candidate", "删掉这行无关导入"],
            ["patient_id", "if patient_id 后面缺冒号", "补上冒号，保持函数结构"],
            ["变量名", "condidate 拼写不一致", "统一成 candidate"],
            ["字典", "defaultdicts 不是标准库里的名字", "改成 defaultdict"],
            ["求和", "sum(group_sizes.values) 少了括号", "改成 sum(group_sizes.values())"],
            ["文件名", "parts 长度判断不严谨", "只有 len(parts) >= 2 时才取前两段"],
        ],
        widths=[3.0, 7.8, 4.6],
        caption="表 3  原脚本里几处真实错误",
        font_size=9,
    )
    P(
        "这些问题都不难，但它们很容易让人误判成“数据有问题”。比如 sum 少了括号，"
        "报错位置可能在很后面；condidate 拼错，看起来像少了一个变量。"
        "我修完之后先单独跑 prepare_data.py，直到它能稳定输出 data/splits.csv，才开始写模型。"
    )

    H2("2.3 数据目录和 800/704/96")
    P(
        "数据放在 data/raw 下，原图在 CXR_png，掩码在 masks。"
        "掩码的查找规则是：先找 <原图名>_mask.png，再找和原图同名的 <原图名>.png。"
        "这样既能兼容带 _mask 后缀的命名，也能兼容两个目录里文件名完全一样的命名。"
    )
    P(
        "但这套数据有一个必须先说清楚的事实：原图是 800 张，mask 只有 704 张。"
        "差的 96 张是 Shenzhen 数据集里没有对应 mask 的图片。"
        "我没有拿它们做伪标签，也没有硬塞进训练集；原因是没有 ground truth，"
        "把它们混进去只会让评估数字变得不可解释。最后所有训练、验证、测试都只使用 704 对有掩码的图。"
    )
    P(
        "原图有两种来源：MCUCXR 开头的是 Montgomery，CHNCXR 开头的是 Shenzhen。"
        "文件名里的患者编号是前两段，例如 CHNCXR_0001_0 和 CHNCXR_0001_1 属于同一个患者。"
        "这几个函数是整个数据管线的入口："
    )
    add_code(
        "def patient_id(stem):\n"
        "    parts = stem.split(\"_\")\n"
        "    if len(parts) >= 2:\n"
        "        return f\"{parts[0]}_{parts[1]}\"\n"
        "    return stem\n\n"
        "def source_of(stem):\n"
        "    if stem.startswith(\"MCUCXR\"):\n"
        "        return \"montgomery\"\n"
        "    if stem.startswith(\"CHNCXR\"):\n"
        "        return \"shenzhen\"\n"
        "    return \"other\""
    )
    P(
        "这两段看起来不起眼，但它们决定了后面会不会出现“同一个患者的两张图，一张在训练集、一张在测试集”的泄漏。"
        "一张胸片的左右位、前后位或多次检查，可能在视觉上非常接近；如果按图片随机分，"
        "测试集里就会出现训练集见过的患者，Dice 会虚高。"
    )

    H2("2.4 划分：按患者分组，而不是按图片随机")
    P(
        "我的做法是：先按 source 分层，再在每个 source 内部按 patient_id 分组；"
        "每个患者组作为一个整体，只能进一个 split。目标比例是 70%/15%/15%，"
        "但组的样本数不一样，所以不能保证精确等于目标。实际做法是随机打乱组，"
        "每次把当前组补给“距离目标缺口最大”的集合。"
    )
    add_code(
        "targets = {\n"
        "    \"train\": int(total * 0.70),\n"
        "    \"val\": int(total * 0.15),\n"
        "}\n"
        "targets[\"test\"] = total - targets[\"train\"] - targets[\"val\"]\n"
        "for gid in group_ids:\n"
        "    split = max(\n"
        "        (\"train\", \"val\", \"test\"),\n"
        "        key=lambda name: targets[name] - counts[name],\n"
        "    )\n"
        "    assigned[split].append(gid)\n"
        "    counts[split] += group_sizes[gid]"
    )
    P(
        "这段代码不复杂，但它解释了为什么最后是 492/104/108，而不是 493/105/106。"
        "我还在脚本里加了两条断言：任意两个 split 之间不能有同名样本；同一个 patient_id 不能出现在两个 split。"
        "如果以后换了数据，这两条断言会先于模型报错，提醒我划分有问题。"
    )
    add_table(
        ["split", "总数", "Montgomery", "Shenzhen", "Other"],
        [
            ["train", "492", "96", "396", "0"],
            ["val", "104", "20", "84", "0"],
            ["test", "108", "22", "86", "0"],
            ["合计", "704", "138", "566", "0"],
        ],
        widths=[4.0, 3.2, 3.2, 3.2, 2.4],
        caption="表 4  按来源统计的划分结果",
        font_size=9,
        align={
            0: WD_ALIGN_PARAGRAPH.CENTER,
            1: WD_ALIGN_PARAGRAPH.CENTER,
            2: WD_ALIGN_PARAGRAPH.CENTER,
            3: WD_ALIGN_PARAGRAPH.CENTER,
            4: WD_ALIGN_PARAGRAPH.CENTER,
        },
    )
    P(
        "测试集里 Shenzhen 有 86 张，Montgomery 只有 22 张。这个比例会影响后面的解读："
        "按来源拆开看 Montgomery 的 Dice 是 0.9753，Shenzhen 是 0.9626，"
        "但 Montgomery 只有 22 张，均值波动会更大，不能只凭 0.9753 就说它对 Montgomery 一定更好。"
    )

    H2("2.5 检查数据：不要等训练报错")
    P(
        "划分完以后，我跑了 check_data.py。它检查 mask 是不是 0/255 二值、有没有全黑或全白、"
        "原图和 mask 尺寸是否一致、前景占比是否异常。704 张全部通过，问题数 0。"
        "重采样到 256×256 后，前景占比最小 0.084、最大 0.433、均值 0.253。"
    )
    P(
        "这一轮检查让我确认了三件事。第一，mask 是干净的，不需要二值化以外的清洗；"
        "第二，原图尺寸差异很大，有的接近 5000×4000，有的 3000×3000 左右，必须统一缩放；"
        "第三，Montgomery 的图有明显的黑边，Shenzhen 的对比度和裁剪方式也不完全一样。"
        "这些差异后面都会影响模型和基线。"
    )
    add_figure(ART / "data_preview.png", "图 2  四对胸片与掩码样例。不同来源的尺寸、黑边和对比度差异很明显", 9.4)
    P(
        "图里的前两行是 Montgomery，后两行是 Shenzhen。Montgomery 的黑边如果在阈值方法里处理不好，"
        "会被当成“暗区”；Shenzhen 的肺野灰度又和纵隔、腹部软组织重叠。"
        "这两点，后面解释 Otsu 的失败时会再遇到。"
    )

    # Chapter 3
    H1("03 让每张图正确进入模型")
    Lead("这一章让每张图以正确的方式进入模型。")
    H2("3.1 Dataset 只做四件事")
    P(
        "dataset.py 里每个样本做四步：读图、缩放到 256×256、归一化、读 mask 并二值化。"
        "听起来很普通，但这里有两个容易错的细节：图像和 mask 的插值方式不能一样，"
        "以及图像和 mask 必须使用同一套几何增强。"
    )
    add_code(
        "image = image.convert(\"L\").resize((IMG_SIZE, IMG_SIZE), Image.Resampling.BILINEAR)\n"
        "image = (np.asarray(image, dtype=np.float32) / 255.0 - 0.5) / 0.5\n"
        "# mask 用最近邻，保持 0/1，不要产生灰色边界\n"
        "mask = mask.convert(\"L\").resize((IMG_SIZE, IMG_SIZE), Image.Resampling.NEAREST)\n"
        "mask = (np.asarray(mask, dtype=np.float32) > 127).astype(np.float32)"
    )
    P(
        "图像归一化到 [-1, 1]，而不是 [0, 1]。这和模型里的卷积、归一化配合没有特殊要求，"
        "只是我在训练前固定下来的输入约定；如果以后换预训练模型，要按对方的预处理改。"
        "mask 归一化到 0/1，用 BCEWithLogitsLoss 训练，模型输出 logits，不在模型里再做 sigmoid。"
    )

    H2("3.2 增强：翻转、旋转、亮度")
    P(
        "训练时我做三种增强：水平翻转、±5° 旋转、亮度扰动。翻转和旋转会同时作用于图像和 mask；"
        "亮度只作用于图像。验证集和测试集不做增强，保持和真实输入一致。"
        "水平翻转会交换左右肺，但这个任务的标签是“肺野”二值掩码，不区分左肺和右肺，"
        "所以不会把标签弄错。"
    )
    P(
        "旋转角度我没有开得很大。胸片是正面位，大角度旋转在真实场景里很少见，"
        "而且旋转后图像边缘会出现黑边；±5° 是一个小幅度、接近摆位误差的范围。"
        "亮度扰动也只是轻微变化，目的是让模型不要太依赖某一个灰度阈值。"
    )

    H2("3.3 缓存：第一轮 81 秒的原因")
    P(
        "第一次训练时，epoch 1 用了 81 秒，epoch 2 突然只要 5.8 秒。"
        "我一开始怀疑是显存或磁盘，后来看日志才确认：dataset 在第一次访问某个样本时，"
        "才把原图读进来、缩放到 256×256，并缓存成数组。"
        "第一轮要把 492 张训练图都读一遍，所以慢；后面每轮直接拿缓存，所以快。"
    )
    P(
        "这个缓存是有代价的：内存里会保存 256×256 的图像和 mask。按 704 张、单通道 float32 估算，"
        "图像和 mask 加起来是几百 MB，对 16GB 内存的机器可以接受。"
        "如果以后把输入改成 512×512，缓存会按面积变成四倍，那时候就要重新评估内存。"
        "这也是我暂时没有直接上 512 的原因之一。"
    )
    P(
        "缓存还带来一个使用上的注意点：换数据、换尺寸或换增强之后，必须重新开一个进程，"
        "否则内存里可能还是上一组样本。现在的 train.py 每次启动都会新建 Dataset，所以这个问题不会出现在课程演示里；"
        "如果以后做交互式 notebook，要显式清缓存。"
    )

    H2("3.4 为什么是 256")
    P(
        "原图普遍在 3000×3000 左右，直接进 U-Net 显存和时间都不现实。"
        "256×256 是课程项目里比较实用的折中：肺野是大结构，256 已经能把大致形状和边界保留下来；"
        "训练 30 轮只要 4 分钟，迭代成本低。代价是细小边界会变粗，"
        "比如肺尖、肋膈角和肋骨边缘的细节会损失。"
    )
    P(
        "我没有一开始就上 512。原因不是 512 不好，而是 512 会让缓存、显存、每轮时间和调参成本一起上升。"
        "如果后面要做更细的边界，512 是我会先试的改动，但在那之前，我想先把 256 这条线跑稳。"
    )

    # Chapter 4
    doc.add_page_break()
    H1("04 模型与训练：U-Net 和 30 轮")
    Lead("这一章解释 U-Net 为什么长这样，以及 30 轮训练里发生了什么。")
    add_figure(ART / "architecture.png", "图 3  U-Net（base=32）的结构。虚线是 skip connection", 13.0)
    H2("4.1 结构：编码、瓶颈、解码、跳连")
    P(
        "模型是标准 U-Net，base=32。编码器有四次下采样，bottleneck 在 16×16，"
        "解码器有四次上采样，最后用 1×1 卷积输出单通道 logits。"
        "每次下采样是 2×2 max pool，每次上采样是 2×2 转置卷积；"
        "上采样后的特征会和编码器同层的特征在通道维度拼接。"
    )
    P(
        "skip connection 是这个结构里最重要的部分。下采样会丢掉空间细节，"
        "上采样只能恢复分辨率，恢复不了被丢掉的边界；跳连把编码器里保留下来的高分辨率特征直接送到解码器，"
        "所以边界能对得更准。对肺野分割这种“大区域 + 细边界”的任务，这比单纯堆深度更有效。"
    )
    P(
        "base=32 的参数量是 7,762,465。我在 model.py 里打印过参数量，和 checkpoint 里存的值一致。"
        "这个规模不算大，16GB 显存的卡跑 256×256、batch 8 很轻松；"
        "如果数据量再大，可能要考虑更深或更宽的模型，但课程项目里没有必要。"
    )

    H2("4.2 损失：BCE 和 Dice 各管一半")
    P(
        "损失函数是 0.5 倍 BCE 加 0.5 倍 Soft Dice。BCE 逐像素判断“这个像素是不是肺野”，"
        "Dice 直接看预测区域和真实区域的重叠；前者给每个像素一个梯度，后者对整体形状更敏感。"
        "如果只用 BCE，背景像素通常占多数，模型容易偏向“少分一点”；Dice 项可以在前景占比不平衡时把重叠拉回来。"
    )
    add_code(
        "bce = F.binary_cross_entropy_with_logits(logits, target)\n"
        "probs = torch.sigmoid(logits)\n"
        "inter = (probs * target).sum(dim=(1, 2, 3))\n"
        "dice = 1 - (2 * inter + eps) / (probs.sum(dim=(1, 2, 3)) + target.sum(dim=(1, 2, 3)) + eps)\n"
        "loss = 0.5 * bce + 0.5 * dice.mean()"
    )
    P(
        "BCE 用的是 with_logits 版本，所以模型输出不要提前 sigmoid；否则既会破坏数值稳定性，"
        "也会让 BCE 和 Dice 的输入不一致。这个细节在改代码时很容易被忽略，"
        "我在训练前专门检查过输出层和损失函数的接口。"
    )

    H2("4.3 训练配置")
    P(
        "优化器是 Adam，学习率 1e-3，batch size 8，训练 30 个 epoch。"
        "没有加学习率调度器，也没有早停；每轮在验证集上算一次 Dice，"
        "只有比当前最好值高时才覆盖 artifacts/unet_best.pth。"
        "checkpoint 里保存模型权重、输入尺寸、阈值和最佳验证 Dice，"
        "这样评估和页面都能从同一个文件恢复配置，不需要再硬编码一遍。"
    )
    P(
        "验证集是 104 张，训练集 492 张，测试集 108 张。验证集不大，所以单轮 Dice 的波动会明显；"
        "我没有用测试集选模型，也没有在测试集上调阈值。模型选择只看验证集，"
        "测试集只在最后评估一次，这样 0.9652 才是一个相对干净的测试结果。"
    )

    H2("4.4 30 轮里发生了什么")
    P(
        "第一轮训练 loss 0.3755，验证 Dice 已经到 0.9204；第二轮 loss 降到 0.2331，"
        "验证 Dice 0.9529；到第 15 轮 loss 0.0556，验证 Dice 0.9607。"
        "第 29 轮是最好的一次，验证 Dice 0.9619，训练 loss 0.0490。"
        "第 30 轮训练 loss 继续降到 0.0486，但验证 Dice 掉到 0.9515。"
        "训练 loss 还在降、验证 Dice 却掉了，说明模型开始更贴近训练集的细节，"
        "但在这个小验证集上没有继续变好；也可能是单轮波动。"
    )
    doc.add_page_break()
    add_table(
        ["epoch", "train loss", "val Dice", "单轮时间"],
        [
            ["1", "0.3755", "0.9204", "81.0 s"],
            ["2", "0.2331", "0.9529", "5.8 s"],
            ["4", "0.1215", "0.9573", "6.1 s"],
            ["11", "0.0606", "0.9594", "5.8 s"],
            ["15", "0.0556", "0.9607", "5.8 s"],
            ["20", "0.0526", "0.9609", "5.8 s"],
            ["29", "0.0490", "0.9619", "5.8 s"],
            ["30", "0.0486", "0.9515", "5.8 s"],
        ],
        widths=[2.4, 4.2, 4.2, 4.4],
        caption="表 5  训练过程中几个关键轮次",
        font_size=9,
        align={
            0: WD_ALIGN_PARAGRAPH.CENTER,
            1: WD_ALIGN_PARAGRAPH.CENTER,
            2: WD_ALIGN_PARAGRAPH.CENTER,
            3: WD_ALIGN_PARAGRAPH.CENTER,
        },
    )
    add_figure(ART / "train_curve.png", "图 4  训练 loss 与验证 Dice。虚线标出最佳轮次 29", 15.6)
    P(
        "因为保存的是验证集最优权重，最后用的不是第 30 轮，而是第 29 轮。"
        "这也是为什么评估和页面里加载的模型，验证 Dice 是 0.9619；测试集 Dice 是 0.9652，"
        "两者不是同一个集合，数值接近但不应该混着说。"
    )
    P(
        "整个 30 轮大约 250 秒，第一轮 81 秒，后面平均 5.83 秒。"
        "这个时间说明这个项目可以在普通实验环境里快速迭代；但也提醒我，"
        "如果只看总时间，很容易忽略第一轮的缓存成本。"
    )

    # Chapter 5
    H1("05 测试：0.9652 与 Otsu 的 0.34")
    Lead("这一章把 0.9652 拆开看，也解释 Otsu 为什么只有 0.34。")
    H2("5.1 测试集上的数字")
    P(
        "测试集 108 张，其中 Montgomery 22 张、Shenzhen 86 张。"
        "每张图先算 Dice、IoU、Precision、Recall，再求均值。"
        "Dice 衡量重叠，IoU 衡量交并比，Precision 是预测为肺的像素里有多少是真的肺，"
        "Recall 是真的肺像素里有多少被模型找到了。"
    )
    add_table(
        ["方法", "来源", "n", "Dice", "Dice std", "IoU", "Precision", "Recall"],
        [
            ["U-Net", "all", "108", "0.9652", "0.0277", "0.9340", "0.9684", "0.9636"],
            ["U-Net", "Montgomery", "22", "0.9753", "0.0206", "0.9526", "0.9857", "0.9658"],
            ["U-Net", "Shenzhen", "86", "0.9626", "0.0288", "0.9293", "0.9640", "0.9630"],
            ["Otsu", "all", "108", "0.3422", "0.3727", "0.2751", "0.9908", "0.2787"],
            ["Otsu", "Montgomery", "22", "0.1817", "0.3074", "0.1382", "0.9940", "0.1401"],
            ["Otsu", "Shenzhen", "86", "0.3832", "0.3783", "0.3101", "0.9900", "0.3142"],
        ],
        widths=[1.7, 3.0, 1.1, 1.8, 1.7, 1.6, 2.0, 1.8],
        caption="表 6  测试集指标（U-Net 与 Otsu 对比）",
        font_size=8.5,
        align={
            0: WD_ALIGN_PARAGRAPH.CENTER,
            1: WD_ALIGN_PARAGRAPH.CENTER,
            2: WD_ALIGN_PARAGRAPH.CENTER,
            3: WD_ALIGN_PARAGRAPH.CENTER,
            4: WD_ALIGN_PARAGRAPH.CENTER,
            5: WD_ALIGN_PARAGRAPH.CENTER,
            6: WD_ALIGN_PARAGRAPH.CENTER,
            7: WD_ALIGN_PARAGRAPH.CENTER,
        },
    )
    P(
        "U-Net 的均值是 0.9652，最差的一张是 0.8147；Otsu 的均值是 0.3422，最差 0。"
        "Montgomery 的 U-Net Dice 0.9753 比 Shenzhen 的 0.9626 高，但前者只有 22 张，"
        "这个差距不能直接当成“模型对 Montgomery 更好”的结论；样本量和来源差异都要考虑。"
    )
    P(
        "另外，Dice 0.9652 不是“诊断准确率 96.52%”。它只说明这 108 张测试图的肺野像素重叠度高，"
        "不等于模型能判断疾病，也不等于换一家医院的数据还能保持。这一点在后面讲局限时还会说。"
    )

    H2("5.2 Otsu 为什么只有 0.34")
    P(
        "我一开始也怀疑 Otsu 的代码写错了，因为 0.34 看起来低得离谱。"
        "检查后确认：阈值计算、连通域过滤和面积范围都没有跑错；真正的原因是，"
        "胸片的肺野并不是“全图最暗的一类”。"
    )
    P(
        "以 CHNCXR_0152_0 为例，肺野内的像素中位灰度约 0.623，而全图 Otsu 阈值约 0.496。"
        "阈值比肺野的中位灰度低了 0.127，所以按 image < threshold 取出来的不是整个肺野，"
        "而是肺野里最暗的那一小块。再加上纵隔、心脏、腹部软组织和肺野灰度大量重叠，"
        "肋骨又在肺野里形成亮纹理，全局阈值不可能把整个肺野干净地分出来。"
    )
    P(
        "最后的结果看起来就很矛盾：Precision 0.9908，Recall 只有 0.2787。"
        "也就是说，它分出来的像素几乎都是肺野（因为只挑了最暗、最确定的那一小块），"
        "但大部分肺野它根本没分到。这个“高精度、低召回”的组合，正好说明它不是一个调参问题，"
        "而是方法本身缺少空间上下文。"
    )
    P(
        "我试过全图 Otsu、只在前景上算 Otsu、先平滑再求阈值、以及多级 Otsu。"
        "这些变体在样例上都能看到同一种现象：要么把背景/体外黑边当成肺，"
        "要么只抓到肺内最暗的斑块，要么把腹部软组织一起带进来。"
        "所以最后我保留了一个最简单的 Otsu 实现，把它当作“朴素基线”，而不是一个经过精心调参的强基线。"
    )
    P(
        "这个失败对项目反而有价值。它让我能具体解释：为什么肺野分割需要学习空间上下文，"
        "为什么 U-Net 的 skip connection 和逐像素监督有用，而不是一句“深度学习效果更好”。"
        "如果面试官问 Otsu 为什么低，我可以直接给出 0.496 和 0.623 这两个数，以及 0.99/0.28 的 Precision/Recall。"
    )

    H2("5.3 最差、中位、最好长什么样")
    P(
        "评估脚本除了算数字，还保存了最差、中位、最好三张样例。"
        "我最开始只存了最差，后来发现只看最差会让人误会模型“什么都不行”；"
        "加上中位和最好，才能同时看到平均表现和边界。"
    )
    add_figure(ART / "test_samples.png", "图 5  测试集最差（上，0.815）、中位（中，0.974）、最好（下，0.988）样例；红=多分，绿=漏分，黄=重叠", 11.8)

    # Chapter 6
    doc.add_page_break()
    H1("06 错误分析：少数难例")
    Lead("平均值会掩盖少数难例，这一章只看失败的图。")
    P(
        "评估脚本输出了 Dice 最低的 10 张图，最低 0.815，最高 0.927。"
        "我把它们按错误类型分了三类，而不是只看 Dice 排序。"
    )
    add_table(
        ["样例", "来源", "Dice", "Precision", "Recall", "主要现象"],
        [
            ["CHNCXR_0511_1", "Shenzhen", "0.815", "0.988", "0.693", "大片高密度影，漏分"],
            ["CHNCXR_0002_0", "Shenzhen", "0.862", "0.937", "0.798", "肺尖漏分"],
            ["CHNCXR_0338_1", "Shenzhen", "0.887", "0.984", "0.808", "肺内高密度影，漏分"],
            ["CHNCXR_0550_1", "Shenzhen", "0.890", "0.843", "0.942", "腹部/胃泡假阳性"],
            ["MCUCXR_0301_1", "Montgomery", "0.903", "0.966", "0.848", "肺底边界漏分"],
        ],
        widths=[4.8, 2.6, 1.7, 2.1, 1.8, 5.2],
        caption="表 7  几个典型失败样例",
        font_size=8.5,
        align={
            2: WD_ALIGN_PARAGRAPH.CENTER,
            3: WD_ALIGN_PARAGRAPH.CENTER,
            4: WD_ALIGN_PARAGRAPH.CENTER,
        },
    )
    add_figure(ART / "worst_cases.png", "图 6  Dice 最低的 10 张测试图。红=多分，绿=漏分，黄=重叠", 16.2)
    P(
        "第一类是漏分。CHNCXR_0511_1 的 Precision 0.988，但 Recall 只有 0.693，"
        "预测前景占比 0.189，真实前景占比 0.270。它的肺野里有大片高密度影，"
        "灰度变亮后，模型把一部分肺野当成了背景。这类错误在高密度影、渗出、实变、胸腔积液里都可能出现。"
    )
    P(
        "第二类是多分。CHNCXR_0550_1 的 Precision 0.843，Recall 0.942，"
        "预测前景占比 0.289，真实 0.258。模型在腹部/胃泡附近多分了一块。"
        "胃泡是暗的，形状又接近肺底，模型如果没有足够的全局空间信息，容易把它当成肺野。"
    )
    P(
        "第三类是边界偏移。肺尖、肋膈角、膈肌和肋骨边缘最容易出现细条状的红/绿边。"
        "有的是模型保守，少分了一点；有的是多分了一点。"
        "这些错误不一定让 Dice 掉很多，但在临床使用里，边界恰恰最影响测量和后续判断。"
    )
    P(
        "我没有在测试集上调阈值来救这些个案。原因是：在 108 张上挑一个让平均 Dice 更高的阈值，"
        "很容易变成对测试集的过拟合；更合理的做法是在验证集上选阈值，或者用更强的模型/输入。"
        "现在的模型、阈值 0.5 和后处理都没有针对测试集改过，所以 0.9652 是一个一致的测试结果。"
    )
    P(
        "如果继续做，我会按这个顺序试：先把输入从 256 提到 512，看边界和肺尖有没有改善；"
        "再加测试时增强（水平翻转 + 多尺度平均），不改变训练数据；"
        "然后考虑更强的增强（CLAHE、随机对比度、轻微噪声）和 boundary loss。"
        "形态学后处理也可以试，但它必须在验证集上确认不会伤到正常样例。"
        "最后，如果要做成一个能拿去面试或答辩的东西，外部数据验证比再涨 0.005 Dice 更重要。"
    )

    # Chapter 7
    H1("07 演示与工程化：从命令行到页面")
    Lead("模型要拿给别人看，最后一步是把命令行变成能上传图片的页面。")
    H2("7.1 为什么用 Streamlit")
    P(
        "训练和评估都在命令行里，但我需要让别人上传一张胸片、看到结果、下载掩码。"
        "Streamlit 对我来说刚好：不用写前后端协议，一个 Python 文件就能做上传、图像展示和下载按钮。"
        "它不是这个项目的核心，但它是把项目交出去的最后一公里。"
    )
    P(
        "页面只做一件事：上传一张 PNG/JPG，输出原图、红色叠加图、前景占比、模型前向耗时、输入尺寸，"
        "以及一个“下载二值掩码 PNG”的按钮。没有登录、数据库、批量推理，也没有展示 ground truth，"
        "因为用户上传的图上没有 mask，页面是推理场景。"
    )
    add_figure(ART / "app_screenshot.png", "图 7  Streamlit 页面。上传 MCUCXR_0090_0 后的原图与分割结果", 16.0)
    P(
        "页面上有一行固定的提示：这是一个课程项目，不作为临床诊断依据。"
        "这句话不是客套，因为 Dice 0.9652 只是在 108 张同分布测试图上的分割重叠度，"
        "不能外推成临床结论。"
    )

    H2("7.2 首帧 859.9 ms 的坑")
    P(
        "第一次截图时，页面显示“推理耗时 859.9 ms”。我以为是模型太慢，"
        "但单独跑 benchmark 只有 2.8 ms 左右。后来才定位到：第一次请求要初始化 CUDA 内核、"
        "创建 sigmoid 和 CPU 回传路径，这些一次性成本被算进了用户看到的“推理耗时”。"
    )
    P(
        "我在加载模型时加了一次空跑：先用一个 1×1×256×256 的零张量跑一遍 model、sigmoid 和回传，"
        "再做 CUDA 同步。这样第一个用户请求就不会再承担启动成本。改完后页面里的数字降到 14.7 ms 左右，"
        "独立 benchmark 仍然是 2.87 ms/张（batch=1）和 3.19 ms/张（batch=8）。"
    )
    add_code(
        "with torch.no_grad():\n"
        "    logits = model(torch.zeros(1, 1, 256, 256, device=device))\n"
        "    _ = torch.sigmoid(logits)[0, 0].cpu().numpy()\n"
        "if device.type == \"cuda\":\n"
        "    torch.cuda.synchronize()"
    )
    P(
        "我也把页面里的指标从“推理耗时”改成了“模型前向”，并在下面注明："
        "耗时统计模型前向与结果回传，不含图片读取、缩放和界面渲染。"
        "这样口径更清楚。一个看起来很快但不知道包含什么的数字，不如一个稍慢但能解释的数字。"
    )

    H2("7.3 页面怎么验收")
    P(
        "我没有只看“页面能打开”，而是用 Playwright 驱动本机 Chrome 做了两次真实上传："
        "一次是 Montgomery 的 MCUCXR_0090_0，一次是 Shenzhen 的 CHNCXR_0511_1。"
        "两次都检查了：原图尺寸、分割结果、前景占比、模型前向耗时、输入尺寸和下载按钮。"
        "另外用 Streamlit 自带的 AppTest 跑了初始页，确认没有异常。"
    )
    P(
        "为什么不用单元测试代替？因为 Streamlit 的上传、rerun、下载这些行为，"
        "在真实浏览器里才会暴露问题；只测函数，测不到页面状态。"
        "这一步做完后，我才把 artifacts/app_screenshot.png 放进这份文档。"
    )
    P(
        "在 PyCharm 里启动页面有一个坑：直接运行 app.py 不会启动服务，"
        "要通过 streamlit 模块运行。我的运行配置是 Module name 填 streamlit，"
        "Parameters 填 run app.py，Working directory 填 D:\\lung-seg，解释器选 .venv。"
        "在终端里等价于 python -m streamlit run app.py。"
    )

    # Chapter 8
    H1("08 面试讲述：把线讲成 3 分钟")
    Lead("把前面七章压缩成一条可以自然说出来的线。")
    H2("8.1 三分钟版")
    P(
        "我做的项目是胸片肺野分割：输入一张正面胸片，输出左右肺野的二值掩码。"
        "目标不是判断疾病，而是把肺野区域完整、准确地分出来。"
    )
    P(
        "我拿到数据时，原图有 800 张，但 mask 只有 704 张，差的 96 张是 Shenzhen 里没有标注的图。"
        "我没有拿它们做伪标签，因为那样评估会变得不可解释。数据按来源分层，"
        "再按 patient_id 分组划分，避免同一患者的两张图落进不同集合；最后是 492/104/108。"
        "这一步看起来是数据工作，但它决定了后面的测试数字可不可信。"
    )
    P(
        "模型是标准 U-Net，base=32，输入 256×256，损失是 0.5 BCE 加 0.5 Soft Dice，"
        "Adam 学习率 1e-3，batch 8，训练 30 轮。第一轮 81 秒，是因为第一次读原图、"
        "缩放到 256 并缓存；后面每轮 5.8 秒左右。最佳轮次是第 29 轮，验证集 Dice 0.9619。"
    )
    P(
        "测试集 108 张，U-Net 的 Dice 0.9652，IoU 0.9340，Precision 0.9684，Recall 0.9636。"
        "我也跑了一个 Otsu 阈值基线，Dice 只有 0.3422；它不是调错了，而是胸片的肺野和纵隔、"
        "腹部灰度大量重叠，全局阈值只能切到肺内最暗的一小块，Precision 0.99 但 Recall 只有 0.28。"
        "这个对比正好解释了为什么这类任务需要学习空间上下文。"
    )
    P(
        "错误分析里，最差的是 CHNCXR_0511_1，Dice 0.815。它的肺野里有大片高密度影，"
        "模型漏分，Recall 0.693。还有一些图在腹部胃泡处多分，或者肺尖漏分。"
        "这些个案让我意识到，平均 Dice 0.9652 不能替代对失败模式的分析。"
    )
    P(
        "最后我用 Streamlit 做了一个单页演示，能上传 PNG/JPG、看叠加图、下载二值 mask。"
        "页面里的推理耗时一开始是 859.9 ms，我加了预热，降到约 15 ms；"
        "独立 benchmark 的模型前向是 2.87 ms/张。"
        "如果继续做，我会先上 512 输入和测试时增强，再做外部数据验证。"
    )
    P(
        "这个项目我最深的体会不是 U-Net 有多复杂，而是：数据划分、缓存、评估口径、"
        "Otsu 的失败、页面首帧的耗时，这些细节才决定一个模型能不能被复现、被解释、被别人使用。"
    )

    H2("8.2 一分钟版")
    P(
        "我做的是胸片肺野分割。数据是 800 张胸片、704 张 mask，按 patient_id 分组成 492/104/108。"
        "模型是 base=32 的 U-Net，256 输入，BCE + Dice，训练 30 轮，验证集最佳 0.9619。"
        "测试集 108 张，Dice 0.9652；对比 Otsu 只有 0.3422，因为全局阈值只能抓到肺内最暗的部分。"
        "最差样例是 0.815，主要是肺内高密度影导致漏分。"
        "我还做了 Streamlit 演示，能上传、显示、下载 mask。"
        "如果继续，我会先做 512 输入、测试时增强和外部验证。"
    )

    H2("8.3 讲述时的几条边界")
    P(
        "如果面试官继续问，通常不会跳出这条线。我最想守住的边界是："
        "不要把 0.9652 说成“诊断准确率”，它只是 108 张同分布测试图上的 Dice；"
        "不要把 Otsu 说成一个调得很好的强基线，它只是朴素阈值，低分的原因要说清楚；"
        "不要回避 96 张没有 mask 的图，要说清楚我为什么没用；"
        "也不要说“模型已经可以临床使用”，这个项目离临床还很远。"
    )
    P(
        "如果被问“为什么不用现成的分割库”，我的回答是：这个项目的目的不是刷榜，"
        "而是把数据、训练、评估、演示这条线走通，并且能解释每一个块。手写 U-Net 让我能讲清楚"
        "编码器、bottleneck、解码器和 skip connection；以后要换成现成模型，我也不会被结构挡住。"
    )
    P(
        "如果被问“数据有没有泄漏”，我会说：按 patient_id 分组，并且在 prepare_data.py 里加了断言，"
        "同名样本不能跨 split，同一个患者不能跨 split；测试集只在最后评估一次，没有拿来选模型或调阈值。"
    )
    P(
        "如果被问“为什么是 256”，我会说：这是显存、时间和边界细节的折中；"
        "3000 多的原图直接进网络不现实，256 让 30 轮只要 4 分钟；"
        "代价是肺尖和肋膈角的细边界会粗，所以下一步是 512 和测试时增强。"
    )

    # Chapter 9
    H1("09 复现清单：从新电脑到结果")
    Lead("换一台电脑，按这个顺序能重新跑出结果。")
    H2("9.1 从新电脑开始")
    P(
        "最省事的做法是直接把整个 D:\\lung-seg 拷过去，保留 .venv 可以省安装，"
        "但换机器后 .venv 不一定可用，所以更稳的是重建环境。"
        "先装 Python 3.12，再按第 2 章的命令建 .venv、装 requirements；"
        "如果要用 GPU，确认 torch 是 cu128 版本。"
    )
    P(
        "数据按 data/raw/CXR_png 和 data/raw/masks 放置。原图和 mask 的命名规则见 2.3。"
        "如果你只想看推理结果，不想重新训练，可以只保留 artifacts/unet_best.pth 和 app.py；"
        "如果要从头训练，建议先把原来的 artifacts/unet_best.pth 备份，因为 train.py 会覆盖它。"
    )
    H2("9.2 命令和预期输出")
    add_table(
        ["步骤", "命令", "预期结果"],
        [
            ["建环境", "python -m venv .venv 后安装 requirements", "torch 能 import，cuda 可用"],
            ["划分", "python prepare_data.py", "704 对，跳过 96；492/104/108"],
            ["检查", "python check_data.py", "问题数 0；前景占比 0.084–0.433"],
            ["训练", "python train.py", "30 轮，约 250 秒；最佳 val Dice 0.9619"],
            ["曲线", "python plot_history.py", "artifacts/train_curve.png"],
            ["评估", "python evaluate.py", "test Dice 0.9652；Otsu 0.3422"],
            ["耗时", "python benchmark.py", "batch1 约 2.87 ms/张"],
            ["页面", "python -m streamlit run app.py", "本机 8501 端口，上传后出结果"],
        ],
        widths=[2.8, 7.2, 6.4],
        caption="表 8  复现命令与预期输出",
        font_size=9,
    )
    P(
        "如果只做最小验证，可以按这个顺序：准备数据 -> prepare_data.py -> check_data.py -> 直接运行 app.py "
        "（前提是已有 unet_best.pth）。这一条路径不需要训练，适合答辩前快速确认环境。"
        "如果要证明训练可复现，再跑 train.py 和 evaluate.py。"
    )
    H2("9.3 验收清单")
    add_table(
        ["验收项", "标准", "本次结果"],
        [
            ["数据配对", "704 对；96 张无 mask 被跳过", "通过"],
            ["患者隔离", "同一 patient_id 不跨 split", "通过"],
            ["数据检查", "mask 二值、无全黑/全白、尺寸一致", "0 个问题"],
            ["模型规模", "U-Net base=32 参数量", "7,762,465"],
            ["验证集", "最佳 epoch 的 Dice", "0.9619（epoch 29）"],
            ["测试集", "108 张的 Dice", "0.9652"],
            ["基线", "Otsu Dice", "0.3422"],
            ["页面", "上传、显示、下载", "Montgomery/Shenzhen 各测一张"],
            ["耗时", "预热后模型前向", "2.87 ms/张（batch=1）"],
        ],
        widths=[3.8, 8.0, 4.6],
        caption="表 9  本次验收清单",
        font_size=9,
    )
    P(
        "这份清单里，我最看重的是“患者隔离”和“页面下载”两项。前者决定测试数字是否可信，"
        "后者决定这个项目能不能被别人实际用起来。模型参数和 Dice 只是结果，不是全部。"
    )

    # Chapter 10
    doc.add_page_break()
    H1("10 局限与下一步")
    Lead("哪些事现在还没做，以及我下一步会先做什么。")
    P(
        "数据层面，这个项目只用了 704 对有掩码的公开胸片，没有外部测试集、没有跨中心验证，"
        "也没有使用 96 张无 mask 的图。测试集和训练集来自同一个公开数据分布，"
        "所以 0.9652 只能说明“在这个划分上表现好”，不能说明“在别的医院也好”。"
    )
    P(
        "方法层面，输入是 256×256，只做二值肺野，不区分左右肺，也没有做测试时增强、"
        "形态学后处理、边界损失或不确定性估计。模型选择只看验证集，但验证集只有 104 张，"
        "单轮波动会比较大；我没有做多次随机种子重复实验，也没有报告置信区间。"
    )
    P(
        "工程层面，页面只支持单张 PNG/JPG，不支持 DICOM、批量上传、登录和审计；"
        "代码有编译检查和页面冒烟测试，但还没有完整的单元测试和 CI。"
        "这些都是“从课程项目走向可用工具”需要补的，不是现在这一版已经具备的。"
    )
    P(
        "如果还有时间，我会先做三件事：第一，把输入提到 512，观察肺尖和肋膈角的边界；"
        "第二，加水平翻转和多尺度测试时增强，看看最差样例能不能从 0.815 往上走；"
        "第三，找一个外部胸片数据集做一次不参与调参的测试。"
        "在这三件事之后，再考虑更强的增强、boundary loss 和形态学后处理，"
        "因为前两件直接决定“能不能解释”，后两件更偏向“能不能再涨一点”。"
    )
    P(
        "写代码和写这份文档时，我刻意避开两种东西：一种是看起来漂亮但解释不了的数字，"
        "另一种是把简单问题包装成复杂架构。代码里每个脚本都能单独跑，注释只写“为什么”，"
        "不写“这里定义了一个变量”；文档里保留了我走过的弯路，包括 Otsu 的失败和页面首帧的 859.9 ms。"
        "这些东西不完美，但它们是这个项目真实的一部分。"
    )

    # Appendix
    H1("附录：项目文件地图")
    add_table(
        ["文件 / 目录", "作用"],
        [
            ["config.py", "路径、超参数、随机种子"],
            ["prepare_data.py", "扫描、配对、按 patient_id 划分"],
            ["check_data.py", "检查 mask、尺寸、前景占比"],
            ["dataset.py", "读取、归一化、增强、缓存"],
            ["model.py", "U-Net（base=32）"],
            ["utils.py", "权重加载、推理、指标、Otsu"],
            ["train.py", "训练与最佳权重保存"],
            ["evaluate.py", "测试集评估、对比 Otsu、样例图"],
            ["app.py", "Streamlit 页面"],
            ["benchmark.py", "推理耗时"],
            ["artifacts/", "权重、日志、指标、图表、截图"],
            ["data/splits.csv", "训练/验证/测试划分"],
        ],
        widths=[4.2, 11.2],
        caption="表 10  项目文件地图",
        font_size=8.5,
    )
    H2("参考资料")
    ref = P(
        "Candemir S, Jaeger S, Palaniappan S, et al. Lung Segmentation in Chest Radiographs Using Anatomical Atlases "
        "With Nonrigid Registration. IEEE Transactions on Medical Imaging, 2014, 33(2): 577-590. "
        "doi:10.1109/TMI.2013.2290491."
    )
    ref.alignment = WD_ALIGN_PARAGRAPH.LEFT
    for run in ref.runs:
        run.font.name = "Times New Roman"
        run.font.size = Pt(9.5)
    ref = P(
        "Jaeger S, Candemir S, Antani S, et al. Two Public Chest X-ray Datasets for Computer-Aided Screening of "
        "Pulmonary Diseases. Quantitative Imaging in Medicine and Surgery, 2014, 4(6): 475-477. "
        "doi:10.3978/j.issn.2223-4292.2014.11.20."
    )
    ref.alignment = WD_ALIGN_PARAGRAPH.LEFT
    for run in ref.runs:
        run.font.name = "Times New Roman"
        run.font.size = Pt(9.5)

    doc.save(OUT)
    print("saved:", OUT)


def add_bottom_border_to_style(style):
    ppr = style.element.get_or_add_pPr()
    pbdr = ppr.find(qn("w:pBdr"))
    if pbdr is None:
        pbdr = OxmlElement("w:pBdr")
        ppr.append(pbdr)
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), "8")
    bottom.set(qn("w:space"), "4")
    bottom.set(qn("w:color"), DARK)
    pbdr.append(bottom)


if __name__ == "__main__":
    build()
