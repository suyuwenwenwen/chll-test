#!/usr/bin/env python3
"""生成《汉字电写能力诊断系统 — 项目进展说明》docx（给导师的简要汇报）。

用法：
    python docs/build_progress_doc.py
输出：
    docs/项目进展说明_2026-12.docx
"""
import os

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "docs", "项目进展说明_2026-12.docx")

BODY_FONT = "宋体"
HEAD_FONT = "黑体"
INK = RGBColor(0x2D, 0x2A, 0x26)
GREY = RGBColor(0x6B, 0x64, 0x59)
ACCENT = RGBColor(0xB0, 0x3A, 0x2E)


def set_run_font(run, name=BODY_FONT, size=10.5, bold=False, color=None):
    run.font.name = name
    run.font.size = Pt(size)
    run.bold = bold
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    for attr in ("w:ascii", "w:hAnsi", "w:eastAsia"):
        rfonts.set(qn(attr), name)
    if color is not None:
        run.font.color.rgb = color


def add_para(doc, text="", size=10.5, bold=False, color=INK, space_after=6,
             space_before=0, align=None, indent_left=None, keep_with_next=False):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.space_before = Pt(space_before)
    pf.space_after = Pt(space_after)
    pf.line_spacing = 1.45
    pf.keep_with_next = keep_with_next
    if align is not None:
        p.alignment = align
    if indent_left is not None:
        pf.left_indent = Cm(indent_left)
    if text:
        run = p.add_run(text)
        set_run_font(run, size=size, bold=bold, color=color)
    return p


def add_heading(doc, text, space_before=14):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.space_before = Pt(space_before)
    pf.space_after = Pt(6)
    pf.keep_with_next = True
    run = p.add_run(text)
    set_run_font(run, name=HEAD_FONT, size=14, bold=True, color=INK)
    return p


def add_bullet(doc, text, size=10.5):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.left_indent = Cm(0.75)
    pf.first_line_indent = Cm(-0.35)
    pf.space_before = Pt(0)
    pf.space_after = Pt(4)
    pf.line_spacing = 1.4
    run = p.add_run("•  " + text)
    set_run_font(run, size=size, color=INK)
    return p


def shade(cell, fill):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    tc_pr.append(shd)


def fix_table_layout(table, widths):
    """固定列宽（否则 Word 会按内容自动分配，设计的宽度不生效）。"""
    tbl = table._tbl
    tbl_pr = tbl.tblPr
    layout = OxmlElement("w:tblLayout")
    layout.set(qn("w:type"), "fixed")
    tbl_pr.append(layout)

    cell_mar = OxmlElement("w:tblCellMar")
    for side in ("left", "right"):
        el = OxmlElement("w:" + side)
        el.set(qn("w:w"), "90")
        el.set(qn("w:type"), "dxa")
        cell_mar.append(el)
    tbl_pr.append(cell_mar)

    for i, width in enumerate(widths):
        table.columns[i].width = Cm(width)
    for row in table.rows:
        for i, cell in enumerate(row.cells):
            cell.width = Cm(widths[i])


def set_row_flags(table):
    """行内不跨页；表头行跨页重复。"""
    for row in table.rows:
        tr_pr = row._tr.get_or_add_trPr()
        cant_split = OxmlElement("w:cantSplit")
        tr_pr.append(cant_split)
    header_pr = table.rows[0]._tr.get_or_add_trPr()
    tbl_header = OxmlElement("w:tblHeader")
    tbl_header.set(qn("w:val"), "true")
    header_pr.append(tbl_header)


def keep_table_together(table):
    """让整张表不跨页：除最后一行外，所有段落与下一段同页。"""
    for row in table.rows[:-1]:
        for cell in row.cells:
            for paragraph in cell.paragraphs:
                paragraph.paragraph_format.keep_with_next = True


def add_table(doc, headers, rows, widths, keep_together=False):
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False

    header_cells = table.rows[0].cells
    for i, head in enumerate(headers):
        header_cells[i].width = Cm(widths[i])
        p = header_cells[i].paragraphs[0]
        p.paragraph_format.space_before = Pt(2)
        p.paragraph_format.space_after = Pt(2)
        run = p.add_run(head)
        set_run_font(run, name=HEAD_FONT, size=9.5, bold=True, color=RGBColor(0x1F, 0x3B, 0x57))
        shade(header_cells[i], "E8EEF6")

    for row in rows:
        cells = table.add_row().cells
        for i, value in enumerate(row):
            cells[i].width = Cm(widths[i])
            p = cells[i].paragraphs[0]
            p.paragraph_format.space_before = Pt(2)
            p.paragraph_format.space_after = Pt(2)
            p.paragraph_format.line_spacing = 1.25
            run = p.add_run(str(value))
            set_run_font(run, size=9.5, color=INK)
    fix_table_layout(table, widths)
    set_row_flags(table)
    if keep_together:
        keep_table_together(table)
    return table


def add_summary_box(doc, text):
    table = doc.add_table(rows=1, cols=1)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    cell = table.rows[0].cells[0]
    cell.width = Cm(16.6)
    shade(cell, "F6F1E3")
    p = cell.paragraphs[0]
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.line_spacing = 1.45
    run = p.add_run(text)
    set_run_font(run, size=10.5, bold=False, color=INK)
    fix_table_layout(table, [16.6])


def add_footer(doc):
    section = doc.sections[0]
    p = section.footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("第 ")
    set_run_font(run, size=9, color=GREY)
    field_run = p.add_run()
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = "PAGE"
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    field_run._r.append(begin)
    field_run._r.append(instr)
    field_run._r.append(end)
    set_run_font(field_run, size=9, color=GREY)
    tail = p.add_run(" 页")
    set_run_font(tail, size=9, color=GREY)


def build():
    doc = Document()

    section = doc.sections[0]
    section.page_width = Cm(21)
    section.page_height = Cm(29.7)
    section.left_margin = Cm(2.2)
    section.right_margin = Cm(2.2)
    section.top_margin = Cm(2.2)
    section.bottom_margin = Cm(2.0)

    normal = doc.styles["Normal"]
    normal.font.name = BODY_FONT
    normal.font.size = Pt(10.5)
    normal.element.rPr.rFonts.set(qn("w:eastAsia"), BODY_FONT)

    # ── 标题 ──
    add_para(doc, "汉字电写能力诊断系统", size=22, bold=True, color=INK,
             space_after=2, align=WD_ALIGN_PARAGRAPH.CENTER)
    add_para(doc, "面向华裔继承语学习者（CHLLs）的汉字视觉检索效率测试平台",
             size=11, color=GREY, space_after=2, align=WD_ALIGN_PARAGRAPH.CENTER)
    add_para(doc, "项目进展说明 · 2026 年 12 月", size=10.5, color=GREY,
             space_after=12, align=WD_ALIGN_PARAGRAPH.CENTER)

    add_summary_box(
        doc,
        "一句话：系统已经在线上运行，可以正式收集数据。被试在浏览器里完成 17 道题，"
        "系统逐毫秒记录他从看到题目到完成作答的全过程，每场自动导出一份 Excel；"
        "下一步是在账户下提供个性化练习。",
    )

    # ── 一、项目在做什么 ──
    add_heading(doc, "一、这个项目在做什么")
    add_para(doc, "拼音输入是海外华裔学习者写中文时最常用的方式之一，但「会打拼音」不等于「认得这个字」："
                  "不少学习者能读、能说，面对拼音候选框时却选不出正确的字。本项目要测的正是这段从拼音到汉字的"
                  "检索与选择过程，而不只是最后答案对不对。")
    add_para(doc, "为此我们做了一个网页测试系统：被试完成一套按 HSK 级别分级的题目，系统在后台记录每一次按键、"
                  "每一次选项变动、每一次输入法组合与修改。这样就能区分「不认识这个字」和「认识，但在候选里选错了」，"
                  "对教学干预更有参考价值。")

    # ── 二、功能 ──
    add_heading(doc, "二、系统现在能做什么")
    add_table(
        doc,
        ["模块", "现在的状态"],
        [
            ["界面语言", "中文、英语、越南语、日语、韩语五种，被试自己选，界面文字和题目提示都跟着切换"],
            ["分级题库", "A 级（HSK 1-2，学习约 6 个月–1 年）、B 级（HSK 3-4，约 1.5–2 年），每级 17 题"],
            ["题型", "五类客观题各 3 题，加 2 篇小作文"],
            ["作答体验", "不限时；选择题可预览、可改选；提交后显示对错；作文实时统计中文字数，不限字数"],
            ["行为记录", "按键、输入法组合、选项预览/更改、光标位置、提交时刻，均带毫秒级时间戳"],
            ["数据导出", "每场测试结束自动生成一个 Excel：逐题汇总 + 全量事件明细"],
            ["账户", "邀请码登录（无密码、无注册），测试自动记到账户，可查看历史记录；练习功能待开发"],
            ["部署", "已上线，被试打开链接即可使用；更新题库不会影响已收集的数据"],
        ],
        widths=[3.0, 13.6],
    )

    # ── 三、题型 ──
    add_heading(doc, "三、六类题型")
    add_table(
        doc,
        ["编号", "题型", "题量", "交互方式", "测什么"],
        [
            ["T1", "形旁辨析", "3", "四选一", "「请/清/情/晴」这类同声旁字的语义区分"],
            ["T2", "拼音输入", "3", "键盘打字", "给语境和拼音，打出正确的词，含模糊音陷阱"],
            ["T3", "模糊音判断", "3", "四选一", "平翘舌、前后鼻音、声调的辨别"],
            ["T4", "语境选词", "3", "四选一", "同音字在句子里的选择（的/地/得）"],
            ["T5", "形近字辨识", "3", "四选一", "字形相近字的视觉区分（买/卖、银/很）"],
            ["T6", "小作文", "2", "五选二后自由写作", "综合输出能力；不限时，鼓励写得越多越好"],
        ],
        widths=[1.3, 3.0, 1.4, 4.3, 6.6],
    )

    # ── 四、被试流程 ──
    add_heading(doc, "四、被试会经历什么")
    steps = [
        "打开链接，先选界面语言（五种）。",
        "输入研究者发给他的邀请码，直接进入「我的账户」，不需要注册和密码。",
        "在账户里点「开始测试」，看一页说明，再选自己的级别（A 或 B）。",
        "完成 17 题：15 道客观题，以及从 5 个话题里选 2 个、各写一篇小作文。",
        "交卷后只看到一句答谢语，不显示分数，避免影响后续被试。",
        "回到账户可以查看自己的测试记录；练习功能在下一阶段上线。",
    ]
    for i, step in enumerate(steps, 1):
        add_para(doc, f"{i}.  {step}", indent_left=0.5, space_after=3)

    # ── 五、数据 ──
    add_heading(doc, "五、会拿到哪些数据")
    add_para(doc, "每场测试自动生成一个 Excel，按邀请码分文件夹存放；包含两张工作表：", space_after=4)
    add_table(
        doc,
        ["工作表", "内容"],
        [
            ["session_summary", "每题一行：邀请码、题型、目标字、对错、反应时、五类修改行为计数、分析摘要"],
            ["action_log_detail", "每个行为事件一行：邀请码、按键、输入法组合、选项变化、时间戳等完整轨迹"],
        ],
        widths=[4.0, 12.6],
    )
    add_para(doc, "可以做的分析：", space_before=8, space_after=3, keep_with_next=True)
    for item in [
        "分题型的正确率与反应时；",
        "同音字、形近字的混淆方向（具体错成了哪个字）；",
        "修改行为类型：同音选错、拼音拼错、反复换字、整词重打、光标跳回修正；",
        "不同母语、不同 HSK 级别之间的差异；",
        "按邀请码归集同一名被试的多场测试（前测 / 后测对比）；",
        "iOS 与安卓在输入轨迹上的差异（见第八节）。",
    ]:
        add_bullet(doc, item)

    # ── 六、技术 ──
    add_heading(doc, "六、技术实现")
    add_para(doc, "后端用 Python 3 标准库（http.server + sqlite3 + openpyxl），前端是原生 HTML / CSS / JavaScript，"
                  "没有第三方框架，也没有 npm 依赖；数据存在 SQLite 里，部署在 PythonAnywhere，代码用 GitHub 管理。"
                  "改题目只需要更新 JSON 文件，服务器拉取代码后自动同步题库，旧数据不受影响。")

    # ── 七、进度 ──
    add_heading(doc, "七、目前进度")
    add_table(
        doc,
        ["时间", "做了什么"],
        [
            ["2026-06", "原型：单级别题库、行为日志、Excel 导出"],
            ["2026-07", "固定出题顺序，修复翻页时跳题的缺陷"],
            ["2026-08", "双级别题库（A/B 各 17 题）、五语言全题翻译、作文改为五话题选题池、部署上线"],
            ["2026-11", "修正数据口径（反应时、空作答、重复提交、导出截断）；上线邀请码账户，测试自动绑定"],
            ["2026-12", "账户导航改版：选语言 → 输邀请码 → 进入账户；邀请码支持自定义与顺序编号，导出按邀请码分文件夹"],
            ["下一步", "个性化练习：按测试弱项抽题、记录掌握度、展示进步"],
        ],
        widths=[2.4, 14.2],
    )

    # ── 八、限制 ──
    add_heading(doc, "八、已知限制")
    add_bullet(doc, "安卓的系统输入法不会把拼音写进网页，安卓端只能记录「提交了哪些汉字」；"
                    "iOS 端可以记录完整的拼音轨迹。分析时按数据里的 platform 字段区分，论文方法部分需要说明。")
    add_bullet(doc, "练习模块尚未开发，账户页目前是占位。")
    add_bullet(doc, "现阶段以内部走查和少量试测数据为主，正式招募后可批量收集。")

    # ── 九、访问 ──
    add_heading(doc, "九、访问方式")
    add_bullet(doc, "线上地址：https://suyuwenwenwen.pythonanywhere.com")
    add_bullet(doc, "代码仓库：GitHub（suyuwenwenwen/chll-test）")
    add_bullet(doc, "邀请码：由研究者生成后发放，每名被试一个")

    add_para(doc, "总结：系统已经可以正式收数据；下一步补上「测完 → 练什么」，随后即可开始正式施测与数据分析。",
             size=10.5, bold=True, color=ACCENT, space_before=10)

    add_footer(doc)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    doc.save(OUT)
    print("saved:", OUT)


if __name__ == "__main__":
    build()
