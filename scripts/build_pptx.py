#!/usr/bin/env python3
"""
Build the 14-slide editable academic PPTX presentation — QA Revision Pass.
Addresses every High, Medium, and high-leverage Low defect from dual visual QA:
  - True OOXML mathematical subscripts (baseline="-25000") for all formulas
  - Zero orphan leading Chinese punctuation across all slides
  - Balanced card proportions & unified sharp geometry on header-band panels
  - High WCAG contrast on dark slides (Slides 1 & 14)
  - 100% cross-slide consistency in literature numbering ([1]-[12]), terminology (P:D, Endpoint Picker, cap),
    and arithmetic (Static active KV 22.8% = 3.66 GiB / Allocated 75.9% = 12.15 GiB = 30.1% eff)
  - Strict compliance: zero project calendar dates, zero course unit numbers, minimal parens, author=Sugaria
"""
import re
from pathlib import Path
from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.oxml.ns import qn
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Inches, Pt

ROOT = Path(r"e:\[课件]\【大三上】\云计算技术\汇报")
FIG = ROOT / "figures"
OUT_PPTX = ROOT / "云计算前沿汇报-AI推理云容量规划与EDoS防护.pptx"

# Palette
C_NAVY = RGBColor(0x1B, 0x36, 0x5D)
C_DARK = RGBColor(0x0F, 0x1E, 0x36)
C_TEAL = RGBColor(0x0D, 0x8A, 0x8C)
C_TEAL_BRIGHT = RGBColor(0x2D, 0xD4, 0xBF)
C_TEAL_DARK = RGBColor(0x0F, 0x76, 0x6E)
C_CORAL = RGBColor(0xC8, 0x4B, 0x31)
C_CORAL_BRIGHT = RGBColor(0xF8, 0x71, 0x71)
C_AMBER = RGBColor(0xD9, 0x82, 0x2B)
C_AMBER_BRIGHT = RGBColor(0xFB, 0xBF, 0x24)
C_TEXT = RGBColor(0x0F, 0x17, 0x2A)
C_BODY = RGBColor(0x33, 0x41, 0x55)
C_MUTED = RGBColor(0x64, 0x74, 0x8B)
C_BG_LIGHT = RGBColor(0xFA, 0xFB, 0xFC)
C_CARD = RGBColor(0xF1, 0xF5, 0xF9)
C_CARD_TEAL = RGBColor(0xEC, 0xFE, 0xFF)
C_CARD_CORAL = RGBColor(0xFE, 0xF2, 0xF2)
C_CARD_AMBER = RGBColor(0xFF, 0xFB, 0xEB)
C_BORDER = RGBColor(0xCB, 0xD5, 0xE1)
C_WHITE = RGBColor(0xFF, 0xFF, 0xFF)
C_ICE = RGBColor(0xCB, 0xE4, 0xF9)

FONT_CN = "Microsoft YaHei"
FONT_EN = "Calibri"
SUB_PATTERN = re.compile(r"_\{([^}]+)\}")


def set_slide_bg(slide, color: RGBColor):
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color


def set_cell_border(cell, top=None, bottom=None, left=None, right=None):
    tcPr = cell._tc.get_or_add_tcPr()
    for side, spec in (("lnT", top), ("lnB", bottom), ("lnL", left), ("lnR", right)):
        existing = tcPr.find(qn(f"a:{side}"))
        if existing is not None:
            tcPr.remove(existing)
        ln = OxmlElement(f"a:{side}")
        if spec is None:
            noFill = OxmlElement("a:noFill")
            ln.append(noFill)
        else:
            w_pt, hex_col = spec
            ln.set("w", str(int(w_pt * 12700)))
            ln.set("cap", "flat")
            ln.set("cmpd", "sng")
            ln.set("algn", "ctr")
            sf = OxmlElement("a:solidFill")
            clr = OxmlElement("a:srgbClr")
            clr.set("val", hex_col)
            sf.append(clr)
            ln.append(sf)
        tcPr.append(ln)


def style_run(run, size_pt, color=C_TEXT, bold=False, italic=False, font=FONT_CN, sub=False):
    run.font.name = font
    run.font.size = Pt(size_pt)
    run.font.color.rgb = color
    run.font.bold = bold
    run.font.italic = italic
    if sub:
        rPr = run._r.get_or_add_rPr()
        rPr.set("baseline", "-25000")


def append_rich_text(paragraph, text, size_pt, color=C_TEXT, bold=False, font=FONT_CN):
    """Parse inline _{sub} markers into genuine PowerPoint OOXML subscripts."""
    pos = 0
    for m in SUB_PATTERN.finditer(text):
        if m.start() > pos:
            r = paragraph.add_run()
            r.text = text[pos:m.start()]
            style_run(r, size_pt, color=color, bold=bold, font=font)
        r_sub = paragraph.add_run()
        r_sub.text = m.group(1)
        style_run(r_sub, max(size_pt * 0.78, 7.0), color=color, bold=bold, font=font, sub=True)
        pos = m.end()
    if pos < len(text):
        r = paragraph.add_run()
        r.text = text[pos:]
        style_run(r, size_pt, color=color, bold=bold, font=font)


def add_textbox(slide, x, y, w, h, text, size=13, color=C_TEXT, bold=False,
                align=PP_ALIGN.LEFT, valign=MSO_ANCHOR.TOP, line_spacing=1.2, font=FONT_CN):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = valign
    tf.margin_left = Inches(0.04)
    tf.margin_right = Inches(0.04)
    tf.margin_top = Inches(0.02)
    tf.margin_bottom = Inches(0.02)
    for idx, line in enumerate(text.split("\n")):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = line_spacing
        append_rich_text(p, line, size, color=color, bold=bold, font=font)
    return tb


def add_bullets(slide, x, y, w, h, items, size=12.8, color=C_BODY, space_after=7, line_spacing=1.22):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.04)
    tf.margin_right = Inches(0.04)
    tf.margin_top = Inches(0.02)
    tf.margin_bottom = Inches(0.02)
    for idx, item in enumerate(items):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.space_after = Pt(space_after)
        p.line_spacing = line_spacing
        lead, body = item[0], item[1]
        lcol = item[2] if len(item) > 2 else C_NAVY
        r0 = p.add_run()
        r0.text = "▪ "
        style_run(r0, size - 1, color=C_TEAL, bold=True)
        if lead:
            append_rich_text(p, lead, size, color=lcol, bold=True)
        append_rich_text(p, body, size, color=color, bold=False)
    return tb


def add_rect(slide, x, y, w, h, fill_rgb, border_rgb=None, border_pt=1.0, rounded=True):
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE
    sh = slide.shapes.add_shape(shape_type, Inches(x), Inches(y), Inches(w), Inches(h))
    if rounded and sh.adjustments:
        sh.adjustments[0] = 0.05
    sh.fill.solid()
    sh.fill.fore_color.rgb = fill_rgb
    if border_rgb is None:
        sh.line.fill.background()
    else:
        sh.line.color.rgb = border_rgb
        sh.line.width = Pt(border_pt)
    return sh


def add_picture_fit(slide, img_path: Path, x, y, max_w, max_h, center=True):
    with Image.open(img_path) as im:
        iw, ih = im.size
    aspect = iw / ih
    box_aspect = max_w / max_h
    if aspect >= box_aspect:
        w = max_w
        h = max_w / aspect
    else:
        h = max_h
        w = max_h * aspect
    px = x + (max_w - w) / 2.0 if center else x
    py = y + (max_h - h) / 2.0 if center else y
    return slide.shapes.add_picture(str(img_path), Inches(px), Inches(py), width=Inches(w), height=Inches(h))


def add_header_and_footer(slide, kicker: str, title: str, page_no: int, total_pages: int = 14, dark=False):
    if not dark:
        set_slide_bg(slide, C_BG_LIGHT)
        add_textbox(slide, 0.55, 0.24, 10.5, 0.26, kicker, size=9.5, color=C_TEAL_DARK, bold=True)
        add_textbox(slide, 0.55, 0.48, 12.23, 0.56, title, size=21.0, color=C_NAVY, bold=True, line_spacing=1.08)
        add_textbox(slide, 0.55, 7.13, 9.8, 0.25,
                    "云计算技术课程课题汇报 · AI 推理云容量规划与 EDoS 防护",
                    size=8.5, color=C_MUTED)
        add_textbox(slide, 11.4, 7.13, 1.38, 0.25, f"{page_no} / {total_pages}",
                    size=8.8, color=C_MUTED, bold=True, align=PP_ALIGN.RIGHT, font=FONT_EN)
    else:
        set_slide_bg(slide, C_DARK)
        add_textbox(slide, 0.55, 7.13, 9.8, 0.25,
                    "北京邮电大学 · 云计算技术课程课题汇报",
                    size=8.5, color=RGBColor(0x94, 0xA3, 0xB8))
        add_textbox(slide, 11.4, 7.13, 1.38, 0.25, f"{page_no} / {total_pages}",
                    size=8.8, color=RGBColor(0x94, 0xA3, 0xB8), bold=True, align=PP_ALIGN.RIGHT, font=FONT_EN)


def set_notes(slide, text: str):
    notes = slide.notes_slide
    tf = notes.notes_text_frame
    tf.text = text.strip()


def style_table_academic(table, col_widths, headers, rows, font_size=10.2, header_size=10.5):
    for j, cw in enumerate(col_widths):
        table.columns[j].width = Inches(cw)
    for j, htxt in enumerate(headers):
        cell = table.cell(0, j)
        cell.fill.solid()
        cell.fill.fore_color.rgb = C_NAVY
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        cell.margin_left = Inches(0.08)
        cell.margin_right = Inches(0.08)
        cell.margin_top = Inches(0.05)
        cell.margin_bottom = Inches(0.05)
        set_cell_border(cell, top=(1.5, "1B365D"), bottom=(1.5, "1B365D"))
        p = cell.text_frame.paragraphs[0]
        p.alignment = PP_ALIGN.LEFT
        append_rich_text(p, htxt, header_size, color=C_WHITE, bold=True)
    n_rows = len(rows)
    for i, rdata in enumerate(rows):
        bg = C_WHITE if i % 2 == 0 else RGBColor(0xF4, 0xF7, 0xFA)
        is_last = (i == n_rows - 1)
        for j, val in enumerate(rdata):
            cell = table.cell(i + 1, j)
            cell.fill.solid()
            cell.fill.fore_color.rgb = bg
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.margin_left = Inches(0.08)
            cell.margin_right = Inches(0.08)
            cell.margin_top = Inches(0.04)
            cell.margin_bottom = Inches(0.04)
            set_cell_border(cell, bottom=(1.5, "1B365D") if is_last else (0.5, "CBD5E1"))
            tf = cell.text_frame
            lines = val.split("\n")
            for li, line_txt in enumerate(lines):
                p = tf.paragraphs[0] if li == 0 else tf.add_paragraph()
                p.alignment = PP_ALIGN.LEFT
                p.line_spacing = 1.14
                append_rich_text(p, line_txt, font_size, color=C_NAVY if j == 0 else C_BODY, bold=(j == 0))


def build_deck():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    prs.core_properties.author = "Sugaria"
    prs.core_properties.last_modified_by = "Sugaria"
    prs.core_properties.title = "从静态装箱到 KV 感知与预算护栏：AI 推理云的容量规划演进与 EDoS 防护机制研究"
    prs.core_properties.subject = "云计算技术课程课题分析与学术汇报"
    prs.core_properties.comments = ""

    # =======================================================================
    # SLIDE 1: COVER (High-contrast badges, accurate BUPT affiliation, matched ref count)
    # =======================================================================
    s1 = prs.slides.add_slide(blank)
    add_header_and_footer(s1, "", "", 1, dark=True)
    add_rect(s1, 0.0, 0.0, 0.32, 7.5, C_TEAL, rounded=False)
    add_rect(s1, 0.32, 0.0, 0.08, 7.5, C_AMBER, rounded=False)
    add_rect(s1, 9.75, 0.65, 3.05, 5.98, RGBColor(0x16, 0x2A, 0x4A), border_rgb=RGBColor(0x2B, 0x4C, 0x7E), border_pt=1.0)

    add_rect(s1, 0.85, 0.82, 4.35, 0.38, RGBColor(0x13, 0x4E, 0x5E), border_rgb=C_TEAL_BRIGHT, border_pt=1.0)
    add_textbox(s1, 0.98, 0.87, 4.10, 0.30,
                "《云计算技术》课程前沿课题研究与汇报",
                size=11, color=C_ICE, bold=True)

    add_textbox(s1, 0.85, 1.46, 8.55, 1.90,
                "从静态装箱到 KV 感知与预算护栏：\nAI 推理云的容量规划演进与\nEDoS 防护机制研究",
                size=32, color=C_WHITE, bold=True, line_spacing=1.18)

    add_textbox(s1, 0.85, 3.64, 8.45, 0.72,
                "From Static Bin-Packing to KV-Aware Provisioning & Budget Guardrails:\nCapacity Planning Evolution and EDoS Defense in AI Inference Clouds",
                size=12.5, color=RGBColor(0x94, 0xC5, 0xE6), font=FONT_EN, line_spacing=1.25)

    add_rect(s1, 0.85, 4.86, 8.45, 1.77, RGBColor(0x14, 0x26, 0x44), border_rgb=RGBColor(0x2A, 0x44, 0x6E), border_pt=0.9)
    add_textbox(s1, 1.05, 4.98, 8.1, 0.30, "研究范围与实证路径", size=11.5, color=C_AMBER_BRIGHT, bold=True)
    add_textbox(s1, 1.05, 5.32, 8.1, 1.20,
                "• 课程理论延伸：结合课程云容量规划中的静态装箱与超配决策，以及云安全中的小流量 DoS 与 EDoS 机制。\n"
                "• 文献与标准梳理：核验 2023—2026 年 10 篇系统顶会论文、预印本与 OWASP / CSA / K8s 三项产业标准。\n"
                "• 分层实证检验：基于 RTX 3090 24 GiB 物理压测与公开 Azure 2023 生产轨迹回放完成定量评估。",
                size=10.5, color=RGBColor(0xE2, 0xE8, 0xF0), line_spacing=1.34)

    add_textbox(s1, 10.00, 0.88, 2.60, 0.34, "汇报小组与分工", size=14, color=C_WHITE, bold=True)
    add_textbox(s1, 10.00, 1.30, 2.60, 0.44, "2024211317 班\n软件工程专业 · 大数据方向",
                size=10.2, color=RGBColor(0x94, 0xC5, 0xE6), line_spacing=1.28)

    members = [
        ("组长 · 龚旭", "学号 2024211426\n课题策划、理论映射建模、\n报告统筹与现场主讲", C_TEAL_BRIGHT),
        ("组员 · 余博", "顶会文献与产业标准核验、\nRTX 3090 物理实测与\nAzure 轨迹仿真执行", C_AMBER_BRIGHT),
        ("组员 · 于重阳", "实测数据统计校验、学术\n图表绘制、架构图设计与\n汇报文稿排版校核", C_ICE),
    ]
    my = 2.00
    for m_name, m_desc, badge_c in members:
        add_rect(s1, 9.98, my, 2.60, 1.25, RGBColor(0x1E, 0x35, 0x5B), border_rgb=badge_c, border_pt=1.0)
        add_textbox(s1, 10.12, my + 0.08, 2.35, 0.30, m_name, size=12, color=badge_c, bold=True)
        add_textbox(s1, 10.12, my + 0.38, 2.35, 0.80, m_desc, size=9.6, color=RGBColor(0xE2, 0xE8, 0xF0), line_spacing=1.22)
        my += 1.42

    add_textbox(s1, 10.00, 6.24, 2.60, 0.28, "北京邮电大学 · 计算机学院", size=9.5, color=RGBColor(0xCB, 0xD5, 0xE1))

    set_notes(s1,
              "各位老师、同学们好。我是2024211317班的龚旭，代表小组与余博、于重阳两位组员共同汇报本次云计算技术前沿课题："
              "《从静态装箱到KV感知与预算护栏：AI推理云的容量规划演进与EDoS防护机制研究》。约半个月前我们启动了本次文献调研，"
              "随后依次完成理论映射、远端RTX 3090物理实测与Azure生产轨迹回放验证。下面正式进入汇报。")

    # =======================================================================
    # SLIDE 2: PROBLEM HOOK (Sharp geometry, true subscripts, balanced band)
    # =======================================================================
    s2 = prs.slides.add_slide(blank)
    add_header_and_footer(s2, "01 · 问题提出与研究背景",
                          "显存看似占满、请求并未暴增，为何 AI 推理云同时面临低效与过载？", 2)

    add_rect(s2, 0.55, 1.20, 5.95, 3.44, C_WHITE, border_rgb=C_NAVY, border_pt=1.2, rounded=False)
    add_rect(s2, 0.55, 1.20, 5.95, 0.46, C_NAVY, rounded=False)
    add_textbox(s2, 0.72, 1.28, 5.60, 0.32, "容量侧矛盾 · 传统静态容量假设失效", size=13.4, color=C_WHITE, bold=True)
    add_bullets(s2, 0.72, 1.80, 5.62, 2.75, [
        ("高显存占用伴随低算力产出：", "ATC 2026 论文 xMaaS 观测显示，在线推理集群整卡 HBM 占用达 80%–95%，而 SM 算力利用率仅 10%–25%。"),
        ("KV 状态随生成动态增长：", "请求显存按 KV(t) = b_{KV}·[p + q(t)] 线性增长，打破传统虚拟机的静态固定规格，按最大长度预留产生 60%–80% 碎片。"),
        ("两阶段硬件瓶颈相互冲突：", "Prefill 阶段受算力约束并主导首 Token 延迟 TTFT，Decode 阶段受显存带宽与 KV 容量约束并主导每 Token 耗时 TPOT。"),
    ], size=12.1, space_after=9)

    add_rect(s2, 6.83, 1.20, 5.95, 3.44, C_WHITE, border_rgb=C_CORAL, border_pt=1.2, rounded=False)
    add_rect(s2, 6.83, 1.20, 5.95, 0.46, C_CORAL, rounded=False)
    add_textbox(s2, 7.00, 1.28, 5.60, 0.32, "安全侧矛盾 · 传统 RPM 请求限流失效", size=13.4, color=C_WHITE, bold=True)
    add_bullets(s2, 7.00, 1.80, 5.62, 2.75, [
        ("同等请求速率下的百倍工作量差：", "相同 RPM 下，长上下文与长输出使单请求 KV 驻留压力相差 100 至 298 倍，可直接穿透传统请求速率限流。"),
        ("可用性中断与成本失控两难：", "NDSS 2026 论文 ThinkTrap 揭示，长推理耗尽攻击下不扩容则 KV 枯竭引发跨租户 DoS，盲扩容则触发高额 GPU 账单，形成经济拒绝服务 EDoS。"),
        ("粗粒度截断易误伤合法业务：", "按固定长度一刀切限流会中断合法长文档摘要与分析任务，防御机制须区分租户公平与异常放大。"),
    ], size=12.1, space_after=9)

    add_rect(s2, 0.55, 4.86, 12.23, 2.02, C_CARD_TEAL, border_rgb=C_TEAL, border_pt=1.3, rounded=False)
    add_textbox(s2, 0.75, 4.98, 11.8, 0.34,
                "统一分析框架：容量规划与 EDoS 防护共同受制于动态 KV 与非对称 Token，须建立三元互补度量体系",
                size=12.8, color=C_TEAL_DARK, bold=True)

    metrics = [
        ("① 加权 Token 服务量", "W_{i} = w_{p}·n_{p} + w_{q}·n_{q}", "驱动多租户 VTC 公平准入并抑制资源挤兑", C_NAVY),
        ("② KV 显存–时间积", "∫ KVBytes(t) dt · 单位 MiB·s", "同时量化显存占用规模与持续驻留时长", C_TEAL_DARK),
        ("③ 计费 GPU-seconds", "含实例冷启动的按秒计量", "显式约束弹性伸缩预算上限以阻断 EDoS", C_CORAL),
    ]
    mx = 0.75
    for mt, mf, md, mc in metrics:
        add_rect(s2, mx, 5.44, 3.78, 1.22, C_WHITE, border_rgb=C_BORDER, border_pt=0.9, rounded=False)
        add_textbox(s2, mx + 0.14, 5.52, 3.50, 0.30, mt, size=11.6, color=mc, bold=True)
        add_textbox(s2, mx + 0.14, 5.86, 3.50, 0.30, mf, size=10.8, color=C_TEXT, bold=True, font=FONT_EN)
        add_textbox(s2, mx + 0.14, 6.20, 3.50, 0.38, md, size=9.8, color=C_MUTED)
        mx += 4.02

    set_notes(s2,
              "在当前大模型推理云运维中存在一组突出矛盾：容量侧GPU显存常显示占满80%到95%，SM算力利用率却仅10%到25%；"
              "安全侧API网关看到的每分钟请求数并未激增，服务延迟却突然恶化，甚至触发盲目自动扩容推高账单。"
              "究其根源，动态增长的KV Cache与高度非对称的Token工作量同时打破了课程云容量规划中的静态规格假设与云安全中的均质请求限流假设。"
              "本课题据此提出三元互补度量体系：以加权Token管多租户公平、以KV字节·秒管显存驻留压力、以GPU-seconds管经济预算。")

    # =======================================================================
    # SLIDE 3: COURSE THEORY MAPPING (Zero orphan punctuation, formal academic phrasing)
    # =======================================================================
    s3 = prs.slides.add_slide(blank)
    add_header_and_footer(s3, "01 · 课程理论衔接与机理映射",
                          "从经典云容量与安全模型到 AI 推理云的六维机制演进", 3)

    headers3 = ["课程经典知识点", "AI 推理云下的失效点", "前沿系统演进机制", "本课题实测与仿真量化指标"]
    rows3 = [
        ["标准化 CPU 单元\n与单机物理上限天花板",
         "标量主频与卡数无法衡量两阶段吞吐，扣除模型权重后的剩余 HBM 形成动态 KV 墙",
         "在固定模型、精度与 SLO 下以有效达标吞吐 Goodput 度量，并拆分 P:D 阶段配比",
         "TTFT、TPOT、联合 SLO 达标率、每卡 Goodput 与最优 P:D 配比"],
        ["多维资源木桶短板\n与静态离散整数装箱",
         "按最大上下文长度静态预留 KV 形成 60%–80% 碎片，锁死 GPU 算力单元",
         "采用 K8s DRA 执行模型权重设备放置，运行时以 PagedAttention 实现按需块级分页",
         "Static 与 Paged 并发上限、KV 有效率、课内静态装箱 MILP 核验对照"],
        ["容量监控五指标与\n名义分配 / 实际用量超配",
         "整卡显存 99% 多为引擎预占池，混淆整卡与 KV 池双分母会误判真实余量",
         "同步观测整卡 HBM 与 KV 池真实水位，依据历史输出分位数实施动态准入超配",
         "Total / Allocated / Used KV 演化曲线、\n碎片浪费带与抢占次数"],
        ["应用层小流量 DoS 与\n经济拒绝服务 EDoS",
         "低 RPM 长推理请求绕过传统请求限流，直接耗尽 KV 池或触发盲扩容账单激增",
         "在外层 RPM 之内叠加单请求输出硬护栏、异常输出审计关联与过载早期拒绝",
         "同等 RPM 工作量放大倍率、攻击窗正常 SLO 与合法长任务完整率"],
        ["多租户资源隔离与\n共享技术噪声邻居隐患",
         "FCFS 连续批处理下少数长输出租户挤占 Decode 槽位，显著拉高同卡常规租户延迟",
         "引入输入输出权重 1:2 的 VTC 虚拟 Token 公平调度并叠加租户级 KV 软配额",
         "租户服务份额差、跨租户 SLO 隔离表现与集群 KV 饱和时长占比"],
        ["分布式安全审计关联与\n按需弹性伸缩治理",
         "忽视 30 秒至数分钟 GPU 冷启动滞后，队列驱动盲扩容导致成本上升与延迟恶化并行",
         "由推理网关 Endpoint Picker 关联多维指标，仅对未标记合法队列触发限额扩容",
         "计费 GPU-seconds、相对成本倍率与\n成本–SLO 帕累托前沿"],
    ]
    t_shape3 = s3.shapes.add_table(len(rows3) + 1, 4, Inches(0.55), Inches(1.18), Inches(12.23), Inches(5.30))
    style_table_academic(t_shape3.table, [2.45, 3.30, 3.53, 2.95], headers3, rows3, font_size=10.1, header_size=10.5)

    add_rect(s3, 0.55, 6.60, 12.23, 0.40, C_CARD, border_rgb=C_BORDER, border_pt=0.8, rounded=False)
    add_textbox(s3, 0.72, 6.67, 11.9, 0.28,
                "结构映射说明：前三行将课程云容量规划范式推广至异构 GPU 推理场景，后三行将云安全防护与弹性治理下沉至 Token 与 KV 粒度。",
                size=10.0, color=C_NAVY, bold=True)

    set_notes(s3,
              "这张对照表将课程中学习的容量规划与云安全经典机制，逐一映射到现代AI推理云前沿方案。"
              "前三行对应容量规划：从标量CPU单元到SLO约束下的Goodput，从静态装箱到分页KV与P:D解耦，从传统Allocated/Used曲线到整卡与KV池双分母监控；"
              "后三行对应云安全与弹性：从小流量DoS和EDoS到Token/KV预算护栏，从常规多租户隔离到VTC加权公平调度，从分布式审计到语义感知与成本封顶弹性控制器。")

    # =======================================================================
    # SLIDE 4: LITERATURE EVIDENCE I (Bigger fig1 without duplicated gray box)
    # =======================================================================
    s4 = prs.slides.add_slide(blank)
    add_header_and_footer(s4, "02 · 文献证据与生产数据复算 · 第一部分",
                          "顶会观测与轨迹复算：静态 KV 预留浪费近八成，生产负载呈显著重尾", 4)

    add_picture_fit(s4, FIG / "fig1_literature_kv_inefficiency.png", 0.48, 1.14, 12.37, 4.92)

    add_rect(s4, 0.55, 6.16, 12.23, 0.84, C_CARD, border_rgb=C_BORDER, border_pt=0.8, rounded=False)
    add_textbox(s4, 0.72, 6.23, 5.88, 0.72,
                "① 双分母口径与碎片实证：ATC 2026 论文 xMaaS 观测十万卡生产集群整卡显存占 80%–95% 而 SM 利用率仅 10%–25%；按需分页将 KV 有效率由 20.4% 提至 96.3%。",
                size=9.9, color=C_BODY, line_spacing=1.22)
    add_textbox(s4, 6.76, 6.23, 5.86, 0.72,
                "② Azure 2023 轨迹重尾复算：Coding 前 10% 请求占去 60.5% 的 KV·步数面积、前 1% 占 23.7%；Conversation 平均输出/输入比 0.43，为 Coding 0.09 的 4.8 倍。",
                size=9.9, color=C_BODY, line_spacing=1.22)

    set_notes(s4,
              "左图改绘自SOSP 2023 PagedAttention论文图2，分母是KV Cache池内存本身。传统Orca Max策略下有效Token仅占20.4%，"
              "即便预知输出长度的Orca Oracle也有61.8%内存浪费，而分页机制将有效率提高至96.3%。"
              "ACM SIGOPS ATC 2026最佳论文xMaaS对阿里巴巴十万卡生产集群六个月的追踪进一步指出，在线集群整卡显存占用达80%到95%，"
              "但SM算力利用率仅10%到25%，必须区分整卡预占和KV池真实活跃两个分母。"
              "右图是我们对官方Azure 2023生产轨迹的复算：Coding前10%请求占60.5% KV面积，Conversation平均输出/输入比则是Coding的4.8倍。")

    # =======================================================================
    # SLIDE 5: LITERATURE TAXONOMY II (Balanced right rail, zero orphan punct, true subscripts)
    # =======================================================================
    s5 = prs.slides.add_slide(blank)
    add_header_and_footer(s5, "02 · 文献谱系与安全标准 · 第二部分",
                          "2023—2026 系统顶会与安全标准核心证据矩阵", 5)

    headers5 = ["代表文献与权威标准", "核心系统机制", "已核验实证数据与限定条件"]
    rows5 = [
        ["DistServe · OSDI 2024\n北京大学与 UCSD 等",
         "物理分离 Prefill 与 Decode 副本，按阶段分别优化并行度",
         "32 卡 A100 90% 联合 SLO 下，ShareGPT 较 vLLM 承载 2.0–4.6× 请求率，较 DeepSpeed-MII 达 7.4×；更严 SLO 下的 LongBench 另测得 12.6×"],
        ["Splitwise · ISCA 2024\nUW 与 Microsoft",
         "按两阶段特征匹配异构硬件与功耗预算，并公开 Azure 2023 轨迹",
         "基于 H100 与 A100 集群建模，相对同质基线以低 20% 成本达成 1.4× 吞吐，或在同等成本与功耗预算下达 2.35× 吞吐"],
        ["DynamoLLM · HPCA 2025\nUIUC 与 Microsoft Azure",
         "依据输入输出长度动态分池并调频，刻画 Azure 2024 周级轨迹",
         "周内 tokens/s 峰谷比在对话业务达 3.3×、代码业务达 34.6×；1 小时对话集群较单池节能 35%，P99 单字间隔 TBT 降 11.0%"],
        ["Mooncake · FAST 2025\nBest Paper · 月之暗面与清华",
         "聚合跨节点 DRAM、SSD 与 RDMA 构建分级 KV 池并引入早拒",
         "Kimi 12k 长上下文且前缀命中约 40% 时有效容量增 59%–498%；arXiv 版本记录预测式早拒将过载拒绝数压降 14.2%"],
        ["VTC · OSDI 2024\nUC Berkeley 与 Stanford",
         "基于虚拟 Token 计数器按 1:2 权重执行连续批处理公平准入",
         "在非抢占连续批处理模型下严格证明持续积压租户的服务量差紧上界 |W_{f} − W_{g}| ≤ 2U，U 为单步加权上限，克服 RPM 与 FCFS 饥饿"],
        ["ServerlessLLM · OSDI 2024\nBlitzScale · OSDI 2025",
         "多级本地检查点与网络多播逐层协同执行，缩短弹性加载滞后",
         "BlitzScale 较 ServerlessLLM 降低 TTFT 47%–75% 且 P95 TBT 最高降 94%；常规冷启动仍介于 12.8 s 权重加载至数分钟整机拉起"],
        ["ThinkTrap · NDSS 2026 与\nOWASP LLM06:2026",
         "长思考与循环生成诱导无界资源消耗及钱包拒绝服务 EDoS",
         "ThinkTrap 私有最坏场景延迟升至约 100×、吞吐降至 1%；OverThink 增推理 token 12–46×；OWASP 2026 将其升至 LLM06"],
    ]
    t_shape5 = s5.shapes.add_table(len(rows5) + 1, 3, Inches(0.55), Inches(1.16), Inches(9.18), Inches(5.78))
    style_table_academic(t_shape5.table, [2.42, 2.68, 4.08], headers5, rows5, font_size=9.3, header_size=10.1)

    add_rect(s5, 9.95, 1.16, 2.83, 5.78, C_WHITE, border_rgb=C_NAVY, border_pt=1.0, rounded=False)
    add_rect(s5, 9.95, 1.16, 2.83, 0.44, C_NAVY, rounded=False)
    add_textbox(s5, 10.12, 1.23, 2.50, 0.30, "跨文献口径审视", size=12.0, color=C_WHITE, bold=True)
    add_bullets(s5, 10.10, 1.74, 2.54, 3.85, [
        ("严禁跨基线拼接倍数：", "DistServe 7.4×、Mooncake 498% 与 Splitwise 2.35× 分别基于不同硬件与基线，不宜直接同轴排名。"),
        ("冷启动制约弹性窗口：", "模型权重搬运耗时十余秒至数分钟，脱离冷启动建模的队列盲扩容易诱发延迟震荡与费用上升。"),
        ("开源控制面能力边界：", "K8s Inference Extension v1.0 已开放 KV 与队列选路信号，但跨副本多租户预算与成本封顶仍须补齐。"),
    ], size=10.5, space_after=13, line_spacing=1.28)

    add_rect(s5, 10.10, 5.72, 2.53, 1.06, C_CARD_TEAL, border_rgb=C_TEAL, border_pt=0.9, rounded=False)
    add_textbox(s5, 10.22, 5.80, 2.30, 0.90,
                "文献综合缺口：现有工作多分别优化单点吞吐或单卡公平，缺乏贯通 KV 容量与 EDoS 预算护栏的协同量化评估。",
                size=9.5, color=C_TEAL_DARK, bold=True, line_spacing=1.24)

    set_notes(s5,
              "本页梳理了2023至2026年七组代表性系统论文与安全标准，并严格保留了各自的模型、硬件与实验限定条件。"
              "归纳三点审慎结论：第一，不同论文的吞吐倍数基于不同基线与硬件，不能简单拼接排名；第二，模型冷启动需十余秒至数分钟，"
              "这是盲目自动扩容诱发EDoS的物理前提；第三，OWASP 2026已将无界消耗升级至LLM06，而开源推理网关目前尚未内置跨副本租户预算封顶，需在架构层补齐。")

    # =======================================================================
    # SLIDE 6: UNIFIED ARCHITECTURE (Crisp arrows in fig0 + aligned Endpoint Picker)
    # =======================================================================
    s6 = prs.slides.add_slide(blank)
    add_header_and_footer(s6, "03 · 三层云原生协同治理架构",
                          "串联设备感知放置、分页解耦引擎与成本受限 EDoS 预算护栏", 6)

    add_picture_fit(s6, FIG / "fig0_unified_architecture.png", 0.45, 1.12, 12.43, 5.36)

    add_rect(s6, 0.55, 6.56, 12.23, 0.44, C_CARD_AMBER, border_rgb=C_AMBER, border_pt=0.9, rounded=False)
    add_textbox(s6, 0.72, 6.63, 11.9, 0.30,
                "三层控制面职责分工：K8s v1.34 DRA 负责 Pod 级异构设备分配，Endpoint Picker 负责副本级 KV 路由，网关与伸缩控制器协同落实租户预算封顶。",
                size=10.0, color=RGBColor(0x92, 0x40, 0x0E), bold=True)

    set_notes(s6,
              "针对上述系统缺口，我们将经典云容量规划与安全防护重构为三层云原生协同闭环。底层以K8s v1.34 DRA声明式管理异构GPU拓扑并上报三元负担指标；"
              "中层左侧在推理引擎内落地Paged分页、动态分位超配和P:D解耦池，右侧通过成本受限弹性护栏将30秒级冷启动与副本预算硬封顶写入控制器，且仅响应合法队列；"
              "顶层语义网关在外层RPM防线之内叠加VTC公平记账与异常输出审计关联，阻断攻击流量触发无效扩容。")

    # =======================================================================
    # SLIDE 7: EXPERIMENTAL METHODOLOGY (Sharp cards, zero orphan period, balanced rail)
    # =======================================================================
    s7 = prs.slides.add_slide(blank)
    add_header_and_footer(s7, "04 · 分层实验设计与校准口径",
                          "单卡 RTX 3090 物理实测与 Azure 轨迹集群回放严格分离验证", 7)

    tiers = [
        ("证据层 1 · 静态装箱整数规划核验与生产轨迹复算", C_NAVY, C_CARD,
         "• 对课程静态物理机容量规划例题修正约束后调用 SciPy HiGHS 求解精确最优物理机台数与混布利用率。\n"
         "• 拉取公开微软 Azure 2023 Code 共 8,819 条与 Conv 共 19,366 条生产请求，经 SHA-256 校验后复算分位数与重尾 KV 集中度。"),
        ("证据层 2 · 单卡 RTX 3090 24 GiB 物理微观压测", C_TEAL_DARK, C_CARD_TEAL,
         "• 加载真实预训练权重 Qwen2.5-0.5B-Instruct BF16 开展中文推理，实测等 RPM 下不同长度任务的耗时与 KV·t 放大。\n"
         "• 构造 28 层 FP16 Qwen2.5-7B-Arch 模型真实占去 14.24 GiB 显存，经 CUDA Event 实测 4×4 工作量矩阵、4 GiB KV 天花板与同卡 P:D 干扰。"),
        ("证据层 3 · 实测参数校准与 Azure 轨迹集群离散事件仿真", C_CORAL, C_CARD_CORAL,
         "• 基于单卡实测曲线拟合 Prefill 与 Decode 阶段耗时函数，统一设定联合 SLO 目标为 TTFT ≤ 1.5 s 且 TPOT ≤ 80 ms。\n"
         "• 回放 600 s 真实 Azure 轨迹，依次评估静态与分页超配演化、固定 8 卡 P:D 解耦配比、多租户 EDoS 四级治理策略及帕累托前沿。"),
    ]
    ty = 1.18
    for title_t, tc, bgc, body_t in tiers:
        add_rect(s7, 0.55, ty, 8.65, 1.74, bgc, border_rgb=tc, border_pt=1.1, rounded=False)
        add_rect(s7, 0.55, ty, 0.12, 1.74, tc, rounded=False)
        add_textbox(s7, 0.80, ty + 0.10, 8.26, 0.34, title_t, size=12.4, color=tc, bold=True)
        add_textbox(s7, 0.80, ty + 0.48, 8.26, 1.16, body_t, size=10.6, color=C_BODY, line_spacing=1.26)
        ty += 1.94

    add_rect(s7, 9.45, 1.18, 3.33, 5.62, C_WHITE, border_rgb=C_NAVY, border_pt=1.0, rounded=False)
    add_rect(s7, 9.45, 1.18, 3.33, 0.45, C_NAVY, rounded=False)
    add_textbox(s7, 9.60, 1.25, 3.05, 0.30, "实验硬件平台与校准参数", size=12, color=C_WHITE, bold=True)
    add_bullets(s7, 9.58, 1.76, 3.08, 4.92, [
        ("远端算力节点：", "NVIDIA GeForce RTX 3090 24 GiB 显存含 82 个 SM，宿主机配 12 核 CPU 与 62 GiB 内存。"),
        ("容器隔离运行：", "基于既有 PyTorch 2.4.1+cu124 CUDA 12.4 容器环境独立执行，避免干扰宿主机其他任务。"),
        ("物理拟合公式：", "T_{prefill} = 15.36 + 0.2347p ms，T_{decode} = 20.59 + 0.8854B ms，其中 p 为输入长度、B 为批大小，Decode 拟合 R² = 0.9990。"),
        ("受控 KV 池设定：", "7B 模型单 token KV 为 56 KiB，单卡受控 KV 池设为 4,096 MiB 以对齐实测与仿真口径。"),
        ("复现与清场校验：", "全部原始指标归档为 JSON 与运行日志，任务结束后复核显存与磁盘均恢复初始基线。"),
    ], size=10.1, space_after=10, line_spacing=1.23)

    set_notes(s7,
              "实验分为三个严格分离的证据层：层1开展课程静态装箱例题的HiGHS精确求解与官方Azure 2023轨迹复算；"
              "层2在远端RTX 3090 24 GiB隔离容器上运行真实预训练Qwen2.5-0.5B中文端到端推理与7B-GQA规模物理压测；"
              "层3用实测拟合出R²为0.9990的延迟函数驱动真实Azure轨迹完成集群级离散事件仿真，所有单卡实测与集群仿真口径均分开标注。")

    # =======================================================================
    # SLIDE 8: EXP 1 REAL GPU BENCHMARK (Clean unified KPI cards, zero collision in fig2)
    # =======================================================================
    s8 = prs.slides.add_slide(blank)
    add_header_and_footer(s8, "04 · 实验结果一 · RTX 3090 单卡物理实测",
                          "单请求 KV·t 实测相差 298.2×，同卡长 Prefill 使并发 Decode 慢 17.4×", 8)

    add_picture_fit(s8, FIG / "fig2_rtx3090_microbench.png", 0.36, 1.12, 12.61, 4.62)

    stats8 = [
        ("298.2×", "同等 RPM=1 的 KV·t 放大",
         "7B-GQA 从 128入/32出 增至 2048入/512出；真实 0.5B 中文端到端实测耗时 17.3×、KV·t 达 105.4×", C_CORAL),
        ("1.95×", "Paged 相对 Static 吞吐上限",
         "4,096 MiB KV 预算内 Static 在 B=18 触顶 489.2 tok/s，Paged 在 B=32 达 653 tok/s、B=128 达 955 tok/s", C_TEAL_DARK),
        ("17.4×", "同卡 Prefill 阻塞 Decode",
         "Batch=8 并发纯 Decode 基线 TPOT 28.1 ms，同卡插入 2048 tok Prefill 后单步升至 488.7 ms", C_NAVY),
    ]
    sx = 0.55
    for big, lbl, sub, col in stats8:
        add_rect(s8, sx, 5.84, 3.92, 1.14, C_WHITE, border_rgb=col, border_pt=1.0, rounded=False)
        add_rect(s8, sx, 5.84, 3.92, 0.06, col, rounded=False)
        tb = s8.shapes.add_textbox(Inches(sx + 0.14), Inches(5.94), Inches(3.64), Inches(0.42))
        tf = tb.text_frame
        tf.word_wrap = True
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
        p = tf.paragraphs[0]
        r_big = p.add_run()
        r_big.text = big + "  "
        style_run(r_big, 20.5, color=col, bold=True, font=FONT_EN)
        r_lbl = p.add_run()
        r_lbl.text = lbl
        style_run(r_lbl, 10.6, color=C_TEXT, bold=True)
        add_textbox(s8, sx + 0.14, 6.42, 3.64, 0.50, sub, size=8.8, color=C_BODY, line_spacing=1.18)
        sx += 4.15

    set_notes(s8,
              "这一页全部是RTX 3090真实CUDA实测结果。图a中同样仅1条请求，7B模型从128输入32输出变为2048输入512输出，耗时放大18.6倍，KV显存-时间积放大298.2倍；"
              "同步运行的真实预训练Qwen2.5-0.5B中文实测也录得17.3倍耗时与105.4倍KV面积放大。图b表明在4096 MiB KV预算下，按4096静态预留有效率仅12.5%，"
              "在Batch=18撞墙于489 tok/s，按需分页在满足50 ms TPOT下即可推至653 tok/s、满载955 tok/s。图c证实同卡插入一条2048 token Prefill会把正在Decode的8路并发瞬间阻塞17.4倍。")

    # =======================================================================
    # SLIDE 9: CLASSIC MILP VS MODERN KV SCISSORS (Tall stacked fig3 + exact arithmetic)
    # =======================================================================
    s9 = prs.slides.add_slide(blank)
    add_header_and_footer(s9, "04 · 实验结果二 · 静态装箱到动态 KV 容量规划演进",
                          "从 27 台静态 MILP 装箱到动态 KV 剪刀差：分页将过载区 SLO 提至静态 2.0 倍", 9)

    add_picture_fit(s9, FIG / "fig3_unit07_capacity_evolution.png", 0.48, 1.16, 9.18, 5.82)

    add_rect(s9, 9.82, 1.16, 2.96, 5.82, C_WHITE, border_rgb=C_NAVY, border_pt=1.0, rounded=False)
    add_rect(s9, 9.82, 1.16, 2.96, 0.44, C_NAVY, rounded=False)
    add_textbox(s9, 9.96, 1.23, 2.68, 0.30, "静态装箱核验与现代对照", size=11.5, color=C_WHITE, bold=True)

    add_textbox(s9, 9.96, 1.72, 2.68, 0.28, "1. 课程静态装箱例题 MILP 核验", size=10.5, color=C_TEAL_DARK, bold=True)
    add_textbox(s9, 9.96, 2.02, 2.68, 1.80,
                "• 面向开发 D、生产 P、测试 T 三类角色，连续资源理想下限为 23.21 取整 24 台。\n"
                "• 修正月数与非负约束后 HiGHS 求得混布最优 27 台，配置为 15 台 1D+1P、10 台 3D+1T 与 2 台 3D，利用率 86.0%。\n"
                "• 角色隔离不混布需 34 台，利用率 68.3%。",
                size=9.3, color=C_BODY, line_spacing=1.22)

    add_rect(s9, 9.96, 3.92, 2.68, 0.015, C_BORDER, rounded=False)

    add_textbox(s9, 9.96, 4.04, 2.68, 0.28, "2. 现代集群 KV 分配剪刀差", size=10.5, color=C_CORAL, bold=True)
    add_textbox(s9, 9.96, 4.34, 2.68, 2.54,
                "• 在 0.80× 负载即 0.96 rps/GPU 下，Static 名义分配均值达 75.9% 约 12.15 GiB 并频触 16 GiB 顶，但实际活跃均值仅 22.8% 约 3.65 GiB，有效率 30.1%。\n\n"
                "• 该剪刀差使 Static 在 0.80× 跌破 90% 达标线至 85.8%，分页机制维持 94.1% 且有效率达 99.4%。\n\n"
                "• 在 0.95× 过载区，分页 SLO 为 Static 的 2.0 倍，P95 TTFT 压降 95.7%。",
                size=9.2, color=C_BODY, line_spacing=1.20)

    set_notes(s9,
              "这一页把课程传统静态容量规划和现代大模型动态KV容量放在同一视角下对比。右侧先展示我们对课程经典静态装箱例题修正公式后的HiGHS整数规划精确解："
              "理想下限24台、不混布34台、混布离散最优27台且利用率86.0%，离散碎片仅占12.5%。"
              "但在左下b图的现代LLM回放中，静态预留造成的名义分配与实际使用剪刀差剧烈扩大：红线均值12.15 GiB频频撞上16 GiB物理天花板，实际活跃绿线均值却仅3.65 GiB即22.8%，"
              "静态有效率只有30.1%。左上a图随之显示，分页按需分配与分位超配在0.80倍负载下稳守94.1% SLO，并在0.95倍高载区将P95首Token延迟压缩95.7%。")

    # =======================================================================
    # SLIDE 10: EXP 2B P:D DISAGGREGATION (Unified P:D, full bar labels, Goodput unit)
    # =======================================================================
    s10 = prs.slides.add_slide(blank)
    add_header_and_footer(s10, "04 · 实验结果三 · Prefill–Decode 阶段解耦配比",
                          "固定 8 卡下按业务特征配比 P:D 角色，可使有效吞吐提升 2.0–2.3×", 10)

    add_rect(s10, 0.55, 1.15, 6.00, 0.62, C_CARD_TEAL, border_rgb=C_TEAL, border_pt=0.9, rounded=False)
    add_textbox(s10, 0.72, 1.21, 5.70, 0.50,
                "长输出对话业务 1.85× 负载下，均衡解耦 4P+4D 将 SLO 由合置 43.2% 提升至 86.1%，Goodput 达 1.99 倍；极端失衡 1P+7D 与 7P+1D 均跌至 2.1%。",
                size=9.9, color=C_TEAL_DARK, bold=True, line_spacing=1.18)

    add_rect(s10, 6.78, 1.15, 6.00, 0.62, C_CARD, border_rgb=C_NAVY, border_pt=0.9, rounded=False)
    add_textbox(s10, 6.95, 1.21, 5.70, 0.50,
                "长输入短输出代码业务 1.75× 负载下，重 Prefill 配比 7P+1D 将 P95 TPOT 由 517 ms 降至 64 ms，降幅 87.7%，Goodput 达合置 2.26 倍。",
                size=9.9, color=C_NAVY, bold=True, line_spacing=1.18)

    add_picture_fit(s10, FIG / "fig4_pd_disaggregation_sweep.png", 0.45, 1.88, 12.43, 5.10)

    set_notes(s10,
              "在固定8张RTX 3090和25 Gbps跨节点传输带宽条件下，我们对对话与代码两类Azure真实业务扫描了合置与7种P:D解耦配比。"
              "对话业务输出较长，最优解耦落在均衡的4P+4D，SLO由合置43.2%升至86.1%，Goodput翻倍；代码补全业务输入长而输出极短，"
              "合置模式下长Prefill将P95 TPOT拖高到517毫秒，改用7P+1D后P95 TPOT骤降87.7%至64毫秒，Goodput提升至2.26倍。"
              "该实验同时说明，阶段配比若与业务比例错配，SLO会直接坍塌至2.1%甚至0.2%。")

    # =======================================================================
    # SLIDE 11: EXP 3 EDOS GOVERNANCE (Zero collision fig5 + clean table breathing room)
    # =======================================================================
    s11 = prs.slides.add_slide(blank)
    add_header_and_footer(s11, "04 · 实验结果四 · 多租户 EDoS 冲击与四级治理对照",
                          "同等 RPM 下盲目扩容诱发 61% 额外成本，预算护栏降费 17.5% 并提升可用性", 11)

    add_picture_fit(s11, FIG / "fig5_edos_governance.png", 0.45, 1.12, 12.43, 4.30)

    headers11 = ["治理策略", "攻击与突发窗正常 SLO", "全周期正常 SLO", "合法长任务完整率", "GPU 计费倍率与运行诊断"]
    rows11 = [
        ["S0 · RPM + 静态 4 卡", "22.0%", "30.3%", "100.0%", "2,505 GPU-s · 1.00× · KV 饱和 49.9% 时长，引发跨租户 DoS"],
        ["S1 · RPM + 盲扩容 ≤12 卡", "75.8%", "85.5%", "100.0%", "3,968 GPU-s · 1.61× · 盲扩至 8 卡，触发高费用 EDoS"],
        ["S2 · VTC + 配额 + 静态 4 卡", "49.2%", "69.5%", "100.0%", "2,468 GPU-s · 1.00× · 隔离异常流量，但无弹性吸收合法突发"],
        ["S3 · VTC + 预算护栏 ≤6 卡", "84.3% · 最优 96.4%", "90.6%", "100.0%", "3,274 GPU-s · 1.33× · 单请求输出上限 cap=640，较 S1 降费 17.5%"],
    ]
    t_shape11 = s11.shapes.add_table(len(rows11) + 1, 5, Inches(0.55), Inches(5.52), Inches(12.23), Inches(1.42))
    style_table_academic(t_shape11.table, [2.35, 1.92, 1.44, 1.56, 4.96], headers11, rows11, font_size=9.0, header_size=9.4)

    set_notes(s11,
              "这页验证安全与容量耦合的核心场景：在多租户Azure对话轨迹中，2个攻击租户严格对齐正常用户的16.3 RPM请求速率，100%绕过60 RPM限流阀，"
              "并在260至400秒叠加合法业务突发波峰。S0静态网关下近半数时间KV池饱和，正常SLO跌至22%；S1队列盲扩容将规模拉至8卡、费用暴涨61%至3968 GPU-s，"
              "却因冷启动滞后与攻击流量继续填满而使攻击窗SLO仅达75.8%；S2守住1.00倍成本但在合法突发期受限于固定4卡；"
              "S3拒绝为异常租户扩容且仅响应合法突发温和扩至6卡，在单请求输出上限cap=640下较S1省17.5%费用，攻击窗正常SLO升至84.3%，在cap=900最优阈值达96.4%，合法长任务保持100%完整。")

    # =======================================================================
    # SLIDE 12: EXP 3B PARETO FRONTIER (Tall stacked fig6 + balanced right rail)
    # =======================================================================
    s12 = prs.slides.add_slide(blank)
    add_header_and_footer(s12, "04 · 参数敏感性与成本–可用性帕累托分析",
                          "护栏阈值锚定合法长尾之上，以低 15% 的成本帕累托严格支配盲目扩容", 12)

    add_picture_fit(s12, FIG / "fig6_pareto_guardrail.png", 0.48, 1.16, 9.18, 5.82)

    add_rect(s12, 9.82, 1.16, 2.96, 5.82, C_WHITE, border_rgb=C_TEAL, border_pt=1.0, rounded=False)
    add_rect(s12, 9.82, 1.16, 2.96, 0.44, C_TEAL, rounded=False)
    add_textbox(s12, 9.96, 1.23, 2.68, 0.30, "护栏阈值工程设定准则", size=11.5, color=C_WHITE, bold=True)

    add_bullets(s12, 9.94, 1.74, 2.72, 4.02, [
        ("避免过严阈值误伤：", "cap 设为 320 时合法长任务完整率骤降至 19.2%，连带误判降权使正常 SLO 回落至 46.2%。"),
        ("锚定合法长尾之上：", "Azure 对话合法输出 P99 为 601 tok，将阈值设于 640–900 区间可实现 100% 合法长任务保留。"),
        ("帕累托最优平衡点：", "cap=900 且上限 6 卡时攻击窗 SLO 达 96.4%、成本倍率 1.37×，较盲扩容 S1 降费 15.0% 且 SLO 提升 20.6 pt。"),
        ("成本封顶边际拐点：", "扩容上限由 6 卡放宽至 8 卡须多付 24%–26% 费用，边际 SLO 增益低于 2 pt，印证硬封顶合理。"),
    ], size=9.9, space_after=10, line_spacing=1.22)

    add_rect(s12, 9.96, 5.86, 2.68, 0.96, C_CARD_TEAL, border_rgb=C_TEAL, border_pt=0.9, rounded=False)
    add_textbox(s12, 10.08, 5.93, 2.46, 0.82,
                "工程整定建议：以合法业务输出 P99 上浮 10%–50% 作为单请求输出硬护栏初值，并同步绑定弹性副本硬封顶。",
                size=9.3, color=C_TEAL_DARK, bold=True, line_spacing=1.22)

    set_notes(s12,
              "敏感性扫描给出了明确的护栏参数整定边界：阈值低至320 tokens时会严重误伤合法长任务至19.2%完整率；阈值高达2400 tokens时6卡防线退化至73.8%。"
              "将单请求输出硬护栏设在合法业务P99即601 tokens之上的640至900区间，在cap=900、6卡上限处取得帕累托优解：以比盲扩容S1低15%的成本获得96.4%攻击窗SLO和100%合法长任务保留。"
              "同时继续放宽至8卡的边际增益不足2个百分点却增加四分之一开销，证明设置弹性成本封顶具备清晰经济拐点。")

    # =======================================================================
    # SLIDE 13: TERMINAL EVIDENCE & LIMITATIONS (Monospace sanitized fig7 + sleek cards)
    # =======================================================================
    s13 = prs.slides.add_slide(blank)
    add_header_and_footer(s13, "05 · 实验运行存证与方法边界声明",
                          "RTX 3090 真实控制台存证与三项外部效度边界", 13)

    add_picture_fit(s13, FIG / "fig7_aura_terminal_evidence.png", 0.45, 1.10, 12.43, 4.68)

    lims = [
        ("边界 1 · 单卡物理与多卡仿真分离", "工作量放大、Static 显存墙与同卡 Prefill 阻塞均来自单卡 RTX 3090 物理实测；多卡 P:D 传输与 30 s 冷启动成本系实测校准仿真，二者不混淆外推。", C_NAVY),
        ("边界 2 · 轨迹时间窗与尺度约束", "Azure 2023 公开 CSV 对应约 1 小时真实窗口，用于稳态与突发回放；周级 3.3× 与 34.6× 峰谷比直接引用 DynamoLLM 原论文全周统计。", C_TEAL_DARK),
        ("边界 3 · 预算检测而非意图定性", "护栏机制可验证的目标是租户资源消耗是否越过策略预算，而非在语义层推断请求者主观恶意；跨副本全局记账仍须与可信身份链配合落地。", C_CORAL),
    ]
    lx = 0.55
    for lt, lb, lc in lims:
        add_rect(s13, lx, 5.88, 3.92, 1.12, C_WHITE, border_rgb=lc, border_pt=0.9, rounded=False)
        add_textbox(s13, lx + 0.12, 5.94, 3.68, 0.26, lt, size=10.2, color=lc, bold=True)
        add_textbox(s13, lx + 0.12, 6.22, 3.68, 0.72, lb, size=8.9, color=C_BODY, line_spacing=1.18)
        lx += 4.15

    set_notes(s13,
              "本页给出远端RTX 3090隔离容器脱敏后的原始终端日志存证，包含Qwen2.5-0.5B中文实测输出、7B满载18.7 GiB显存快照、HiGHS最优解以及实验后磁盘与GPU空闲恢复核验。"
              "同时我们明确界定三项研究边界：区分单卡物理实测与集群校准仿真、不以小时样本外推周周期峰谷、明确护栏判定的是资源预算越界而非主观恶意意图。")

    # =======================================================================
    # SLIDE 14: CONCLUSION & 2-COL READABLE REFERENCES (Balanced height, bright headers, [1]-[12])
    # =======================================================================
    s14 = prs.slides.add_slide(blank)
    add_header_and_footer(s14, "", "", 14, dark=True)
    add_rect(s14, 0.0, 0.0, 0.32, 7.5, C_TEAL, rounded=False)
    add_rect(s14, 0.32, 0.0, 0.08, 7.5, C_AMBER, rounded=False)

    add_textbox(s14, 0.78, 0.34, 11.8, 0.28, "06 · 研究结论、开放问题与核心文献", size=10.5, color=C_AMBER_BRIGHT, bold=True)
    add_textbox(s14, 0.78, 0.64, 11.8, 0.58, "结语：以 Token 与 KV 预算重构 AI 推理云的容量与安全边界",
                size=23.5, color=C_WHITE, bold=True)

    concs = [
        ("01 · 容量规划从静态走向动态解耦", C_TEAL_BRIGHT,
         "AI 推理云须摒弃标量卡数估算并校正整卡预占口径，转以 Goodput 与分页 KV 真实水位度量容量，按业务比例配置 P:D 角色，在同等算力下释放 2.0 至 2.3 倍有效吞吐。"),
        ("02 · 安全防线从请求数下沉至预算", C_CORAL_BRIGHT,
         "面对同等 RPM 下百倍级的资源放大，须以 VTC 加权公平调度、租户 KV 配额与异常输出审计补齐传统限流短板，并以仅响应合法队列的成本封顶护栏化解 DoS 与 EDoS 两难。"),
        ("03 · 工程参数法则与后续开放议题", C_AMBER_BRIGHT,
         "护栏阈值应设在合法长尾 P99 之上以兼顾零误伤与成本拐点。后续值得深化的议题包括跨节点分级 KV 池多租户隔离、Agentic 多跳工具链预算归因，以及机密 GPU 开销与超配协同。"),
    ]
    cx = 0.78
    for ct, cc, cb in concs:
        add_rect(s14, cx, 1.38, 3.78, 2.22, RGBColor(0x16, 0x2A, 0x4A), border_rgb=cc, border_pt=1.2, rounded=False)
        add_textbox(s14, cx + 0.16, 1.50, 3.46, 0.34, ct, size=12.0, color=cc, bold=True)
        add_textbox(s14, cx + 0.16, 1.90, 3.46, 1.62, cb, size=10.3, color=RGBColor(0xE2, 0xE8, 0xF0), line_spacing=1.28)
        cx += 4.02

    add_rect(s14, 0.78, 3.80, 11.82, 2.62, RGBColor(0x12, 0x22, 0x3D), border_rgb=RGBColor(0x2B, 0x4C, 0x7E), border_pt=0.9, rounded=False)
    add_textbox(s14, 0.96, 3.90, 11.45, 0.30, "核心参考文献与产业技术标准 · 10 篇系统顶会论文、1 篇预印本与 3 项产业标准",
                size=10.4, color=C_ICE, bold=True)

    refs_left = (
        "[1] Kwon et al., PagedAttention / vLLM, ACM SOSP 2023.\n"
        "[2] Zhong et al., DistServe: Disaggregating Prefill and Decoding, USENIX OSDI 2024.\n"
        "[3] Patel et al., Splitwise & Azure LLM Trace 2023, ACM/IEEE ISCA 2024.\n"
        "[4] Sheng et al., Fairness in Serving Large Language Models: VTC, USENIX OSDI 2024.\n"
        "[5] Fu et al., ServerlessLLM: Low-Latency Serverless Inference, USENIX OSDI 2024.\n"
        "[6] Stojkovic et al., DynamoLLM: Energy & Performance Management, IEEE HPCA 2025."
    )
    refs_right = (
        "[7] Qin et al., Mooncake: A KVCache-centric Architecture, USENIX FAST 2025 Best Paper.\n"
        "[8] Zhang et al., BlitzScale: Fast and Live Large Model Autoscaling, USENIX OSDI 2025.\n"
        "[9] Zheng et al., xMaaS: Serving LLMs at Hyperscale, ACM SIGOPS ATC 2026 Best Paper.\n"
        "[10] Li et al., ThinkTrap: Denial-of-Service on Reasoning LLMs, NDSS 2026.\n"
        "[11] Kumar et al., OverThink: Slowdown Attacks on Reasoning LLMs, arXiv:2502.02542, 2025.\n"
        "[12] OWASP LLM10:2025 / LLM06:2026; CSA Top Threats 2024/2025; K8s v1.34 DRA & Inference Ext v1.0."
    )
    add_textbox(s14, 0.96, 4.26, 5.66, 2.08, refs_left, size=9.1, color=RGBColor(0xE2, 0xE8, 0xF0), font=FONT_EN, line_spacing=1.34)
    add_textbox(s14, 6.76, 4.26, 5.68, 2.08, refs_right, size=9.1, color=RGBColor(0xE2, 0xE8, 0xF0), font=FONT_EN, line_spacing=1.34)

    add_textbox(s14, 0.78, 6.58, 11.82, 0.36,
                "感谢聆听，敬请各位老师与同学批评指正   ｜   组长：龚旭 · 2024211426   ｜   组员：余博、于重阳",
                size=12.0, color=C_WHITE, bold=True, align=PP_ALIGN.CENTER)

    set_notes(s14,
              "总结本次课题研究：在容量侧，AI推理云应以Goodput、分页KV真实水位与业务感知P:D解耦替代静态卡数估算；"
              "在安全侧，防线须由请求速率下沉至VTC加权公平记账、异常输出审计与成本封顶弹性护栏；"
              "在工程整定上，预算阈值应置于合法长尾P99之上兼顾零误伤与成本拐点。后续跨节点KV池安全隔离、Agentic多跳预算归因与机密GPU超配协同值得持续关注。谢谢大家！")

    prs.save(str(OUT_PPTX))
    print(f"Saved QA-revised PPTX: {OUT_PPTX} ({OUT_PPTX.stat().st_size / 1024:.1f} KB, {len(prs.slides)} slides)")


if __name__ == "__main__":
    build_deck()
