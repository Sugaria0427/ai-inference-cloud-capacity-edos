#!/usr/bin/env python3
"""
Build the 17-slide accessible, high-legibility academic PPTX presentation:
  - Slide 1: Cover (balanced 3-member roles, NO student ID, NO speaker assignment)
  - Slides 2, 5, 8, 11: Large-font section divider slides (01 背景 / 02 问题分析 / 03 方案思路 / 04 实验数据)
  - Slides 3–4, 6–7, 9–10, 12–15: Content slides with prominent large stage badge, bespoke 300-DPI visuals,
    large body fonts (>= 13.5–16 pt), and clear one-sentence stage conclusions
  - Slide 16: 05 总结 (single crisp high-clarity conclusion paragraph + concise core references)
  - Slide 17: Standalone 谢谢聆听 closing slide
Strictly enforces:
  - Zero specific project/experiment calendar dates
  - Zero course unit numbers
  - Zero defensive meta-commentary, zero cluttered qualifiers, minimal parentheticals
  - Clean core metadata set to "Sugaria"
"""
import sys
from pathlib import Path
from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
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
C_BODY = RGBColor(0x1E, 0x29, 0x3B)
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
TOTAL_SLIDES = 17


def set_slide_bg(slide, color: RGBColor):
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = color


def style_run(run, size_pt, color=C_TEXT, bold=False, font=FONT_CN):
    run.font.name = font
    run.font.size = Pt(size_pt)
    run.font.color.rgb = color
    run.font.bold = bold


def add_rect(slide, x, y, w, h, fill_rgb, border_rgb=None, border_pt=1.0, rounded=False):
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE
    sh = slide.shapes.add_shape(shape_type, Inches(x), Inches(y), Inches(w), Inches(h))
    if rounded and sh.adjustments:
        sh.adjustments[0] = 0.08
    sh.fill.solid()
    sh.fill.fore_color.rgb = fill_rgb
    if border_rgb is None:
        sh.line.fill.background()
    else:
        sh.line.color.rgb = border_rgb
        sh.line.width = Pt(border_pt)
    return sh


def add_textbox(slide, x, y, w, h, text, size=14.5, color=C_TEXT, bold=False,
                align=PP_ALIGN.LEFT, valign=MSO_ANCHOR.TOP, line_spacing=1.22, font=FONT_CN):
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
        r = p.add_run()
        r.text = line
        style_run(r, size, color=color, bold=bold, font=font)
    return tb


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


def set_notes(slide, text: str):
    slide.notes_slide.notes_text_frame.text = text.strip()


def add_content_chrome(slide, stage_tag: str, stage_color: RGBColor, headline: str, page_no: int):
    """Consistent bright academic canvas with prominent LARGE stage pill badge."""
    set_slide_bg(slide, C_BG_LIGHT)
    # Prominent large stage badge (e.g., '01 背景', '02 问题分析', '03 方案思路', '04 实验数据')
    badge_w = 1.75 if len(stage_tag) <= 5 else 2.15
    add_rect(slide, 0.50, 0.30, badge_w, 0.46, stage_color, rounded=False)
    add_textbox(slide, 0.50, 0.30, badge_w, 0.46, stage_tag,
                size=15.0, color=C_WHITE, bold=True, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
    # Action headline directly aligned with stage badge
    hx = 0.50 + badge_w + 0.22
    add_textbox(slide, hx, 0.27, 12.83 - hx, 0.54, headline,
                size=21.5, color=C_NAVY, bold=True, valign=MSO_ANCHOR.MIDDLE, line_spacing=1.06)
    # Clean hairline divider
    add_rect(slide, 0.50, 0.90, 12.33, 0.02, C_BORDER, rounded=False)
    # Subtle footer
    add_textbox(slide, 0.50, 7.12, 9.8, 0.26,
                "云计算技术课程课题汇报 · AI 推理云容量规划与 EDoS 防护",
                size=9.5, color=C_MUTED)
    add_textbox(slide, 11.4, 7.12, 1.43, 0.26, f"{page_no} / {TOTAL_SLIDES}",
                size=9.8, color=C_MUTED, bold=True, align=PP_ALIGN.RIGHT, font=FONT_EN)


def add_section_divider(prs, blank, num_str: str, stage_name: str, subtitle: str,
                        accent: RGBColor, active_idx: int, page_no: int, notes: str):
    """Large-font section divider slide with 5-stage navigation bar."""
    s = prs.slides.add_slide(blank)
    set_slide_bg(s, C_DARK)
    add_rect(s, 0.0, 0.0, 0.36, 7.5, C_TEAL, rounded=False)
    add_rect(s, 0.36, 0.0, 0.09, 7.5, C_AMBER, rounded=False)

    # Large background section numeral
    add_textbox(s, 0.95, 1.15, 3.6, 2.1, num_str, size=104,
                color=RGBColor(0x1D, 0x35, 0x57), bold=True, font=FONT_EN)
    # Prominent colored accent bar
    add_rect(s, 1.05, 2.85, 1.35, 0.10, accent, rounded=False)
    # Huge stage title
    add_textbox(s, 1.02, 3.10, 11.2, 1.15, f"{num_str}   {stage_name}",
                size=48, color=C_WHITE, bold=True)
    # Plain-language guiding question / theme
    add_textbox(s, 1.05, 4.35, 11.0, 0.85, subtitle,
                size=21, color=C_ICE, bold=False, line_spacing=1.25)

    # 5-stage progress strip at bottom
    stages = ["01 背景", "02 问题分析", "03 方案思路", "04 实验数据", "05 总结"]
    sx = 1.05
    for idx, st in enumerate(stages):
        is_act = (idx == active_idx)
        bg = accent if is_act else RGBColor(0x17, 0x2B, 0x4A)
        tc = C_DARK if is_act else RGBColor(0x94, 0xA3, 0xB8)
        add_rect(s, sx, 5.92, 2.10, 0.56, bg, border_rgb=accent if is_act else RGBColor(0x2B, 0x4C, 0x7E),
                 border_pt=1.0, rounded=False)
        add_textbox(s, sx, 5.92, 2.10, 0.56, st, size=14.0, color=tc,
                    bold=True, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
        sx += 2.26

    add_textbox(s, 11.4, 7.08, 1.43, 0.28, f"{page_no} / {TOTAL_SLIDES}",
                size=10.0, color=RGBColor(0x94, 0xA3, 0xB8), bold=True, align=PP_ALIGN.RIGHT, font=FONT_EN)
    set_notes(s, notes)
    return s


def add_stage_conclusion_bar(slide, label: str, text: str, bg_rgb: RGBColor, border_rgb: RGBColor,
                             label_rgb: RGBColor):
    """High-contrast large-font one-sentence stage conclusion bar at bottom of content slide."""
    add_rect(slide, 0.50, 6.08, 12.33, 0.86, bg_rgb, border_rgb=border_rgb, border_pt=1.4, rounded=False)
    add_rect(slide, 0.50, 6.08, 0.14, 0.86, border_rgb, rounded=False)
    tb = slide.shapes.add_textbox(Inches(0.78), Inches(6.14), Inches(11.90), Inches(0.74))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    p = tf.paragraphs[0]
    p.line_spacing = 1.18
    r1 = p.add_run()
    r1.text = label + "："
    style_run(r1, 15.0, color=label_rgb, bold=True)
    r2 = p.add_run()
    r2.text = text
    style_run(r2, 14.8, color=C_TEXT, bold=True)


def add_two_bottom_cards(slide, left_title, left_body, left_col, right_title, right_body, right_col):
    """Clean large-font 2-column takeaway cards below a hero figure."""
    for x, title, body, col, bg in [
        (0.50, left_title, left_body, left_col, C_WHITE),
        (6.78, right_title, right_body, right_col, C_WHITE),
    ]:
        add_rect(slide, x, 5.96, 6.05, 1.00, bg, border_rgb=col, border_pt=1.2, rounded=False)
        add_rect(slide, x, 5.96, 0.10, 1.00, col, rounded=False)
        tb = slide.shapes.add_textbox(Inches(x + 0.22), Inches(6.02), Inches(5.70), Inches(0.88))
        tf = tb.text_frame
        tf.word_wrap = True
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
        p = tf.paragraphs[0]
        p.line_spacing = 1.22
        r1 = p.add_run()
        r1.text = title + "："
        style_run(r1, 14.0, color=col, bold=True)
        r2 = p.add_run()
        r2.text = body
        style_run(r2, 13.8, color=C_BODY, bold=False)


def build_deck():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    prs.core_properties.author = "Sugaria"
    prs.core_properties.last_modified_by = "Sugaria"
    prs.core_properties.title = "从静态装箱到 KV 感知与预算护栏：AI 推理云的容量规划演进与 EDoS 防护机制研究"
    prs.core_properties.subject = "云计算技术课程课题汇报"
    prs.core_properties.comments = ""

    # =======================================================================
    # SLIDE 1: COVER (No student ID, no speaker assignment, balanced 3-member roles)
    # =======================================================================
    s1 = prs.slides.add_slide(blank)
    set_slide_bg(s1, C_DARK)
    add_rect(s1, 0.0, 0.0, 0.34, 7.5, C_TEAL, rounded=False)
    add_rect(s1, 0.34, 0.0, 0.08, 7.5, C_AMBER, rounded=False)

    add_rect(s1, 0.82, 0.78, 4.35, 0.44, RGBColor(0x13, 0x4E, 0x5E), border_rgb=C_TEAL_BRIGHT, border_pt=1.0)
    add_textbox(s1, 0.82, 0.78, 4.35, 0.44, "《云计算技术》课程前沿课题汇报",
                size=13.5, color=C_ICE, bold=True, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)

    add_textbox(s1, 0.82, 1.50, 7.75, 2.15,
                "从静态装箱到 KV 感知与预算护栏：\nAI 推理云的容量规划演进与\nEDoS 防护机制研究",
                size=32, color=C_WHITE, bold=True, line_spacing=1.20)

    add_textbox(s1, 0.82, 3.82, 7.65, 0.78,
                "From Static Bin-Packing to KV-Aware Provisioning & Budget Guardrails:\nCapacity Planning Evolution and EDoS Defense in AI Inference Clouds",
                size=12.8, color=RGBColor(0x94, 0xC5, 0xE6), font=FONT_EN, line_spacing=1.28)

    # Clear 5-stage roadmap preview on cover bottom-left
    add_rect(s1, 0.82, 5.05, 7.65, 1.48, RGBColor(0x14, 0x26, 0x44), border_rgb=RGBColor(0x2B, 0x4C, 0x7E), border_pt=1.0)
    add_textbox(s1, 1.04, 5.18, 7.20, 0.34, "汇报主线 · 五大阶段", size=13.5, color=C_AMBER_BRIGHT, bold=True)
    add_textbox(s1, 1.04, 5.58, 7.20, 0.82,
                "01 背景   →   02 问题分析   →   03 方案思路   →   04 实验数据   →   05 总结\n以动态显存与实际字数为统一刻度，同时破解 AI 推理云的显存浪费与账单失控。",
                size=12.8, color=RGBColor(0xE2, 0xE8, 0xF0), line_spacing=1.35)

    # Right panel: Balanced 3-member division (NO student ID, NO speaker label)
    add_rect(s1, 8.85, 0.62, 3.98, 6.18, RGBColor(0x16, 0x2A, 0x4A), border_rgb=RGBColor(0x2B, 0x4C, 0x7E), border_pt=1.0)
    add_textbox(s1, 9.10, 0.82, 3.50, 0.40, "汇报小组与分工", size=16.5, color=C_WHITE, bold=True)
    add_textbox(s1, 9.10, 1.26, 3.50, 0.34, "2024211317 班 · 软件工程专业",
                size=11.8, color=RGBColor(0x94, 0xC5, 0xE6))

    members = [
        ("组长 · 龚旭", "课题选题与整体框架策划、经典云容量规划与安全机制理论梳理、单卡 GPU 实测实验设计及结论统筹。", C_TEAL_BRIGHT),
        ("组员 · 余博", "前沿顶会论文与产业案例调研、微软公开生产流量数据处理、多卡集群容量与 EDoS 防护仿真实验执行。", C_AMBER_BRIGHT),
        ("组员 · 于重阳", "实验结果统计校验、核心原理示意图与数据图表绘制、汇报讲稿整理与演示文稿排版设计。", C_ICE),
    ]
    my = 1.80
    for m_name, m_desc, badge_c in members:
        add_rect(s1, 9.08, my, 3.52, 1.44, RGBColor(0x1E, 0x35, 0x5B), border_rgb=badge_c, border_pt=1.1)
        add_textbox(s1, 9.24, my + 0.10, 3.22, 0.34, m_name, size=14.0, color=badge_c, bold=True)
        add_textbox(s1, 9.24, my + 0.46, 3.22, 0.90, m_desc, size=11.0, color=RGBColor(0xE2, 0xE8, 0xF0), line_spacing=1.24)
        my += 1.56

    add_textbox(s1, 9.10, 6.44, 3.50, 0.28, "北京邮电大学 · 计算机学院", size=11.0, color=RGBColor(0xCB, 0xD5, 0xE1))
    add_textbox(s1, 0.82, 7.08, 9.0, 0.28, "北京邮电大学 · 云计算技术课程课题汇报", size=9.8, color=RGBColor(0x94, 0xA3, 0xB8))
    add_textbox(s1, 11.4, 7.08, 1.43, 0.28, f"1 / {TOTAL_SLIDES}", size=9.8, color=RGBColor(0x94, 0xA3, 0xB8),
                bold=True, align=PP_ALIGN.RIGHT, font=FONT_EN)

    set_notes(s1,
              "各位老师、同学们好。今天我们小组汇报的课题是《从静态装箱到KV感知与预算护栏：AI推理云的容量规划演进与EDoS防护机制研究》。"
              "大约半个月前我们启动了本次课题调研与实验验证，整场汇报分为五个清晰阶段：背景、问题分析、方案思路、实验数据与总结。")

    # =======================================================================
    # SLIDE 2: DIVIDER 01 · 背景
    # =======================================================================
    add_section_divider(
        prs, blank, "01", "背景",
        "当云计算遇上大模型推理，为什么传统的管机器与限流办法突然不好使了？",
        C_TEAL_BRIGHT, 0, 2,
        "首先进入第一阶段：背景。我们先用直观的对比看清楚，大模型推理和传统云业务到底有什么本质区别。"
    )

    # =======================================================================
    # SLIDE 3: 背景一 · 从固定箱子到动态草稿纸
    # =======================================================================
    s3 = prs.slides.add_slide(blank)
    add_content_chrome(s3, "01 背景", C_NAVY, "大模型把“固定箱子”变成了边写边涨的“动态草稿纸”", 3)
    add_picture_fit(s3, FIG / "fig_s1_analogy.png", 0.45, 1.02, 12.43, 4.82)
    add_two_bottom_cards(
        s3,
        "容量侧变化", "普通虚拟机规格提前定死，大模型回复每吐一字就要在显存多存一份 KV 草稿纸，且最终长度无法预知。", C_NAVY,
        "安全侧变化", "传统网页请求每次耗能接近，大模型同为 1 次请求，短问答与长思考的资源占用可相差上百倍。", C_CORAL,
    )
    set_notes(s3,
              "课程中我们学过传统云的容量规划与云安全。以前管理服务器像装固定大小的箱子，每个虚拟机要几核几G提前定死，每次请求耗时也差不多，"
              "所以按固定规格装箱、按每分钟请求次数限流非常管用。但大模型回答问题是一个字一个字生成的，每多写一个字就要在显存里多留一份KV Cache草稿纸，"
              "发请求时根本不知道最后会写30个字还是2000个字，单次请求代价相差上百倍，直接打破了传统云的两个底层前提。")

    # =======================================================================
    # SLIDE 4: 背景二 · 真实工业界的两大反常现象
    # =======================================================================
    s4 = prs.slides.add_slide(blank)
    add_content_chrome(s4, "01 背景", C_NAVY, "工业界真实观测：显存表面占满八九成，有效产出却不足两成", 4)
    add_picture_fit(s4, FIG / "fig_s2_industry_facts.png", 0.45, 1.02, 12.43, 4.92)
    add_stage_conclusion_bar(
        s4, "背景小结论",
        "大模型打破了传统云“资源固定”与“请求等价”两大前提，导致集群出现显存空耗与算力闲置并存的反常。",
        C_CARD_TEAL, C_TEAL, C_TEAL_DARK
    )
    set_notes(s4,
              "这不是理论猜测，而是工业界已经实测到的痛点。左图来自ACM SIGOPS ATC 2026最佳论文xMaaS对十万卡商业推理集群六个月的追踪："
              "在线显卡表面显存占用高达80%到95%，但实际算力利用率只有10%到25%；有应用显存预占接近99%，一周内KV池真正活跃的部分却只有个位数。"
              "右图来自SOSP 2023 PagedAttention论文：按最大长度静态预留时，显存里真正装有效字的只占20.4%，将近八成浪费在空位碎片里。")

    # =======================================================================
    # SLIDE 5: DIVIDER 02 · 问题分析
    # =======================================================================
    add_section_divider(
        prs, blank, "02", "问题分析",
        "把病根拆开来看：AI 推理云到底卡在哪三个关键环节？",
        C_CORAL_BRIGHT, 1, 5,
        "看到表面现象后，我们进入第二阶段：问题分析，把背后的病根拆解成容量侧两个卡点和安全侧一个卡点。"
    )

    # =======================================================================
    # SLIDE 6: 问题分析一 · 容量侧两大卡点
    # =======================================================================
    s6 = prs.slides.add_slide(blank)
    add_content_chrome(s6, "02 问题分析", C_CORAL, "容量侧两大卡点：提前占坑塞满显存，读题与写字同卡打架", 6)
    add_picture_fit(s6, FIG / "fig_s3_capacity_bottlenecks.png", 0.45, 1.02, 12.43, 4.82)
    add_two_bottom_cards(
        s6,
        "卡点 1 · 静态占坑", "承接课程静态装箱中的多维短板问题：按 4,096 字上限预留把显存提前锁死，空位浪费超七成。", C_NAVY,
        "卡点 2 · 读写打架", "读题 Prefill 吃算力、写字 Decode 吃带宽，同卡插入 1 条长读题就能让 8 位写字用户集体卡顿。", C_CORAL,
    )
    set_notes(s6,
              "容量侧有两个清晰卡点。左图是第一个卡点：因为不知道用户最终要写多少字，老办法只好给每个请求按4096字上限提前占一大块连续显存，"
              "结果短问答实际只用了一小格，大片红区全是空位浪费，新用户却被拒之门外。右图是第二个卡点：大模型干活分读题和写字两步，"
              "8位用户正在流畅写字，每步只需28毫秒，只要同卡插进一条2048字长文档读题，整张卡被占满460毫秒，正在写字的8个人全部卡住干等。")

    # =======================================================================
    # SLIDE 7: 问题分析二 · 安全侧按次限流失灵与 EDoS 两难
    # =======================================================================
    s7 = prs.slides.add_slide(blank)
    add_content_chrome(s7, "02 问题分析", C_CORAL, "安全侧卡点：按次限流形同虚设，诱发 DoS 与 EDoS 两难", 7)
    add_picture_fit(s7, FIG / "fig_s4_edos_mechanism.png", 0.45, 1.02, 12.43, 4.92)
    add_stage_conclusion_bar(
        s7, "问题分析小结论",
        "容量浪费与账单失控本质上是同一病根的一体两面，必须放弃按整卡预留与按请求次数限流的粗粒度管理。",
        C_CARD_CORAL, C_CORAL, C_CORAL
    )
    set_notes(s7,
              "把同一套机制放到安全视角，就出现了课程讲过的小流量DoS与EDoS经济拒绝服务的新形态。看左半边：异常租户完全遵守每分钟16次的正常频率，"
              "轻松穿过60 RPM限流阀，但每条请求都诱导模型生成上千字长思考，把单次消耗放大上百倍。此时云平台陷入两难：不加显卡，全场显存迅速占满，"
              "正常用户跌到22%达标率，变成服务中断DoS；跟着排队盲目自动加显卡，又会不断触发冷启动并把账单推高61%，变成经济拒绝服务EDoS。")

    # =======================================================================
    # SLIDE 8: DIVIDER 03 · 方案思路
    # =======================================================================
    add_section_divider(
        prs, blank, "03", "方案思路",
        "如何把管理刻度从整卡与次数，下沉到实际字数与动态显存块？",
        C_TEAL_BRIGHT, 2, 8,
        "找准三个卡点后，进入第三阶段：方案思路。我们把学术界和工业界最核心的解法提炼成通俗的三步走。"
    )

    # =======================================================================
    # SLIDE 9: 方案思路一 · 化整为零与读写分家
    # =======================================================================
    s9 = prs.slides.add_slide(blank)
    add_content_chrome(s9, "03 方案思路", C_TEAL_DARK, "先治容量浪费：分页显存化整为零，读写分家各司其职", 9)
    add_picture_fit(s9, FIG / "fig_s5_paper_mechanisms.png", 0.45, 1.02, 12.43, 4.82)
    add_two_bottom_cards(
        s9,
        "化整为零", "借鉴操作系统虚拟内存分页思想，把大显存切成小块，写多少字领几块，从源头消除近八成空位浪费。", C_TEAL_DARK,
        "读写分家", "把读题卡和写字卡彻底拆开，按业务长短配比显卡，既消除同卡阻塞又让两类硬件各自跑满。", C_NAVY,
    )
    set_notes(s9,
              "治好容量侧的两个卡点靠两步。第一步是化整为零：借鉴操作系统虚拟内存分页思想，vLLM把连续大显存切成一个个物理小块，通过块表映射，"
              "模型写多少字就动态领几块，显存碎片从近八成压到不足4%。第二步是读写分家：DistServe和Splitwise把读题和写字拆到不同显卡池，"
              "读题卡算完首字后把草稿纸状态经高速网络传给写字卡，两类角色互不打架，还能按对话或代码业务灵活配人数。")

    # =======================================================================
    # SLIDE 10: 方案思路二 · 按字记账与预算护栏三道门
    # =======================================================================
    s10 = prs.slides.add_slide(blank)
    add_content_chrome(s10, "03 方案思路", C_TEAL_DARK, "再防账单失控：三道门把按字记账与预算护栏贯通闭环", 10)
    add_picture_fit(s10, FIG / "fig_s6_solution_arch.png", 0.45, 1.02, 12.43, 4.92)
    add_stage_conclusion_bar(
        s10, "方案小结论",
        "以实际字数与动态 KV 显存为统一刻度，前门按字公平限异常、中门分页解耦提效率、后门预算封顶守账单。",
        C_CARD_TEAL, C_TEAL, C_TEAL_DARK
    )
    set_notes(s10,
              "在解决显存和读写效率后，我们把安全防护和自动扩容连成三道门。第一道门在网关层引入VTC按实际字数公平排队，同时识别持续触及上限的异常长输出租户，"
              "只限速异常流而不误伤合法长文档。第二道门在引擎层运行分页解耦池并上报真实KV水位。第三道门是预算封顶弹性护栏：规定扩容控制器只响应合法用户的真实排队，"
              "不让异常攻击骗开自动加卡，并对最大显卡数设硬上限，从而同时守住可用性与云账单。")

    # =======================================================================
    # SLIDE 11: DIVIDER 04 · 实验数据
    # =======================================================================
    add_section_divider(
        prs, blank, "04", "实验数据",
        "真机跑出实测数据：单卡 RTX 3090 压测与微软真实生产流量验证",
        C_AMBER_BRIGHT, 3, 11,
        "方案是否真正有效，要拿数据说话。下面进入第四阶段：实验数据，依次展示四组单卡实测与集群回放结果。"
    )

    # =======================================================================
    # SLIDE 12: 实验数据一 · 单卡物理实测
    # =======================================================================
    s12 = prs.slides.add_slide(blank)
    add_content_chrome(s12, "04 实验数据", C_AMBER, "单卡 RTX 3090 实测：单请求差 298 倍，同卡读题拖慢写字 17 倍", 12)
    add_picture_fit(s12, FIG / "fig_e1_rtx3090.png", 0.36, 1.02, 12.61, 4.55)

    stats12 = [
        ("298.2×", "同等 1 次请求的消耗差", "7B 实测从短问答增至长生成，KV·t 放大 298.2 倍；0.5B 真实中文实测亦达 105.4 倍。", C_CORAL),
        ("1.95×", "分页突破静态显存墙", "4 GiB 预算内静态预留在 B=18 触顶 489 tok/s，按需分页可扩至 B=128 达 955 tok/s。", C_TEAL_DARK),
        ("17.4×", "同卡读题阻塞写字", "8 路并发纯写字仅 28.1 ms，同卡插入 2,048 字读题后单步延迟骤升至 488.7 ms。", C_NAVY),
    ]
    sx = 0.50
    for big, lbl, sub, col in stats12:
        add_rect(s12, sx, 5.70, 3.94, 1.28, C_WHITE, border_rgb=col, border_pt=1.2, rounded=False)
        add_rect(s12, sx, 5.70, 3.94, 0.08, col, rounded=False)
        tb = s12.shapes.add_textbox(Inches(sx + 0.14), Inches(5.84), Inches(3.66), Inches(0.42))
        tf = tb.text_frame
        tf.word_wrap = True
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
        p = tf.paragraphs[0]
        r_big = p.add_run()
        r_big.text = big + "  "
        style_run(r_big, 22.0, color=col, bold=True, font=FONT_EN)
        r_lbl = p.add_run()
        r_lbl.text = lbl
        style_run(r_lbl, 12.8, color=C_TEXT, bold=True)
        add_textbox(s12, sx + 0.14, 6.32, 3.66, 0.58, sub, size=11.0, color=C_BODY, line_spacing=1.20)
        sx += 4.19

    set_notes(s12,
              "第一组数据全部是在单张RTX 3090显卡上真实测出来的。左图证明同样只发1条请求，7B模型长短任务的显存时间消耗相差298.2倍，"
              "我们同步用真实中文权重Qwen2.5-0.5B跑了一遍也测出105.4倍差距。中图证明在4 GiB显存预算下，静态预留在并发18就撞墙停在489 tok/s，"
              "按需分页能推到955 tok/s接近翻倍。右图证明同卡插入一条2048字长读题，会把正在流畅写字的8路用户瞬间拖慢17.4倍。")

    # =======================================================================
    # SLIDE 13: 实验数据二 · 动态显存剪刀差与分页拐点
    # =======================================================================
    s13 = prs.slides.add_slide(blank)
    add_content_chrome(s13, "04 实验数据", C_AMBER, "动态显存剪刀差：名义占满 76% 仅用 23%，分页令过载达标率翻倍", 13)
    add_picture_fit(s13, FIG / "fig_e2_kv_scissors.png", 0.45, 1.02, 12.43, 4.82)
    add_two_bottom_cards(
        s13,
        "对照课程静态装箱", "复算课程物理机装箱例题，离散最优 27 台、利用率达 86.0%；而在大模型下静态预留有效率骤降至 30.1%。", C_NAVY,
        "分页超配显著收益", "0.80× 负载下静态跌至 85.8% 而分页稳守 94.1%；0.95× 过载区分页达标率为静态 2.0 倍且首字延迟降 95.7%。", C_TEAL_DARK,
    )
    set_notes(s13,
              "第二组数据用单卡实测参数校准集群，回放微软公开的Azure真实对话流量。左图直观画出名义占坑和实际使用的巨大剪刀差："
              "静态预留红线均值高达75.9%即12.15 GiB，反复撞上16 GiB上限，但真正装着字的绿线均值只有22.8%即3.65 GiB，静态有效率仅30.1%，"
              "远不如课程里传统物理机装箱27台86%的利用率。右图显示换成按需分页后，高负载过载区的服务达标率直接达到静态预留的2倍，首字延迟压降95.7%。")

    # =======================================================================
    # SLIDE 14: 实验数据三 · 固定 8 卡读写分家配比
    # =======================================================================
    s14 = prs.slides.add_slide(blank)
    add_content_chrome(s14, "04 实验数据", C_AMBER, "读写分家仿真：固定 8 张卡按业务配比，有效吞吐翻倍", 14)
    add_picture_fit(s14, FIG / "fig_e3_pd_ratio.png", 0.45, 1.02, 12.43, 4.82)
    add_two_bottom_cards(
        s14,
        "长输出对话业务", "均衡配比 4P+4D 将达标率由合置 43.2% 提至 86.1%，有效吞吐达 1.99 倍；配比极端失衡则跌至 2.1%。", C_TEAL_DARK,
        "长输入代码补全", "重读题配比 7P+1D 将尾延迟由 517 ms 降至 64 ms，降幅 87.7%，有效吞吐达合置 2.26 倍。", C_NAVY,
    )
    set_notes(s14,
              "第三组基于单卡实测参数校准的8卡集群仿真，分别用微软真实对话流量和代码补全流量测试合置与七种读写配比。"
              "对话业务输出字数多，均衡配4张读题卡加4张写字卡效果最好，有效吞吐翻倍到合置的1.99倍；"
              "代码补全输入很长但只吐十几个字，配7张读题卡加1张写字卡把写字尾延迟压降87.7%，吞吐达到合置的2.26倍。如果配错比例，达标率会直接掉到2%以下。")

    # =======================================================================
    # SLIDE 15: 实验数据四 · 防 EDoS 攻防与预算护栏帕累托前沿
    # =======================================================================
    s15 = prs.slides.add_slide(blank)
    add_content_chrome(s15, "04 实验数据", C_AMBER, "防 EDoS 攻防对比：预算护栏省费 15%–17.5%，正常达标率达 96%", 15)
    add_picture_fit(s15, FIG / "fig_e4_edos_pareto.png", 0.45, 1.02, 12.43, 4.92)
    add_stage_conclusion_bar(
        s15, "实验小结论",
        "预算护栏在合法长任务 100% 完整的前提下，比盲目扩容省费 15%–17.5%，同时将攻击窗正常达标率提升至 84.3%–96.4%。",
        C_CARD_AMBER, C_AMBER, RGBColor(0x92, 0x40, 0x0E)
    )
    set_notes(s15,
              "最后一组数据直接测试多租户攻防：在正常流量里放进两个遵守每分钟16次规矩的异常长输出租户，并叠加合法业务突发。"
              "左图显示：S0不扩容正常达标率跌到22%；S1盲目加卡把费用拉高61%，体验却只救回75.8%；S3预算护栏拒绝为异常排队加卡，"
              "费用比盲扩容省17.5%，正常达标率反而升到84.3%。右图进一步调优阈值：把单请求上限设在合法长尾P99即601字之上的900字、上限6卡，"
              "正常达标率可达96.4%，费用仍比盲扩容低15%，且所有合法长文档任务保持100%完整。")

    # =======================================================================
    # SLIDE 16: 05 总结 (Large stage title + ONE crisp conclusion paragraph + refs)
    # =======================================================================
    s16 = prs.slides.add_slide(blank)
    set_slide_bg(s16, C_BG_LIGHT)
    add_rect(s16, 0.50, 0.34, 2.00, 0.54, C_NAVY, rounded=False)
    add_textbox(s16, 0.50, 0.34, 2.00, 0.54, "05 总结",
                size=18.0, color=C_WHITE, bold=True, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
    add_textbox(s16, 2.72, 0.32, 10.10, 0.58, "以字数与动态显存重构 AI 推理云的容量与安全边界",
                size=24.0, color=C_NAVY, bold=True, valign=MSO_ANCHOR.MIDDLE)
    add_rect(s16, 0.50, 1.02, 12.33, 0.025, C_TEAL, rounded=False)

    # ONE clear, self-contained conclusion paragraph in large readable font (no repetitive 3-column fluff!)
    add_rect(s16, 0.50, 1.28, 12.33, 2.68, C_WHITE, border_rgb=C_NAVY, border_pt=1.5, rounded=False)
    add_rect(s16, 0.50, 1.28, 0.16, 2.68, C_TEAL, rounded=False)
    add_textbox(s16, 0.88, 1.48, 11.72, 2.30,
                "大模型推理的“动态显存草稿纸”与“单请求百倍工作量差”，同时打破了传统云计算的静态装箱假设与按次限流防线，使显存浪费与 EDoS 账单失控成为同一病根的一体两面。通过将管理刻度下沉至实际字数与分页显存块，并串联按需分页、读写分池、按字公平排队与成本封顶弹性护栏，我们实测在同等硬件下将有效吞吐提升 2.0 至 2.3 倍，在低频长输出攻击下较盲目扩容节省 15% 至 17.5% 费用，同时将正常用户达标率提升至 84% 至 96% 且保持合法长任务零误伤。",
                size=16.8, color=C_TEXT, bold=False, line_spacing=1.48, valign=MSO_ANCHOR.MIDDLE)

    # Concise readable core references box
    add_rect(s16, 0.50, 4.24, 12.33, 2.62, C_CARD, border_rgb=C_BORDER, border_pt=1.0, rounded=False)
    add_textbox(s16, 0.72, 4.36, 11.88, 0.36, "核心参考文献与技术标准", size=13.5, color=C_NAVY, bold=True)

    refs_l = (
        "[1] Kwon et al., PagedAttention / vLLM, ACM SOSP 2023.\n"
        "[2] Zhong et al., DistServe: Disaggregating Prefill and Decoding, USENIX OSDI 2024.\n"
        "[3] Patel et al., Splitwise & Azure LLM Trace 2023, ACM/IEEE ISCA 2024.\n"
        "[4] Sheng et al., Fairness in Serving LLMs: VTC, USENIX OSDI 2024.\n"
        "[5] Stojkovic et al., DynamoLLM, IEEE HPCA 2025."
    )
    refs_r = (
        "[6] Qin et al., Mooncake, USENIX FAST 2025 Best Paper.\n"
        "[7] Zhang et al., BlitzScale, USENIX OSDI 2025; Fu et al., ServerlessLLM, OSDI 2024.\n"
        "[8] Zheng et al., xMaaS: Serving LLMs at Hyperscale, ACM SIGOPS ATC 2026 Best Paper.\n"
        "[9] Li et al., ThinkTrap, NDSS 2026; Kumar et al., OverThink, arXiv 2025.\n"
        "[10] OWASP LLM06:2026 Unbounded Consumption; K8s v1.34 DRA & Inference Ext v1.0."
    )
    add_textbox(s16, 0.72, 4.78, 5.88, 1.98, refs_l, size=10.4, color=C_BODY, font=FONT_EN, line_spacing=1.34)
    add_textbox(s16, 6.76, 4.78, 5.92, 1.98, refs_r, size=10.4, color=C_BODY, font=FONT_EN, line_spacing=1.34)

    add_textbox(s16, 0.50, 7.12, 9.8, 0.26, "云计算技术课程课题汇报 · AI 推理云容量规划与 EDoS 防护", size=9.5, color=C_MUTED)
    add_textbox(s16, 11.4, 7.12, 1.43, 0.26, f"16 / {TOTAL_SLIDES}", size=9.8, color=C_MUTED,
                bold=True, align=PP_ALIGN.RIGHT, font=FONT_EN)

    set_notes(s16,
              "用一段话总结本次研究：大模型的动态显存和单请求百倍工作量差，让显存浪费与EDoS账单失控成为同一病根的一体两面。"
              "把云平台的管理刻度下沉到字数和动态显存块，结合按需分页、读写分家、按字记账和成本封顶护栏，实测能把同等算力的有效吞吐翻倍，"
              "同时在防攻击场景下比盲目扩容省15%到17.5%的费用、把正常用户达标率提高到84%到96%且零误伤合法长任务。")

    # =======================================================================
    # SLIDE 17: STANDALONE 谢谢聆听 CLOSING SLIDE (No student ID, no speaker)
    # =======================================================================
    s17 = prs.slides.add_slide(blank)
    set_slide_bg(s17, C_DARK)
    add_rect(s17, 0.0, 0.0, 0.36, 7.5, C_TEAL, rounded=False)
    add_rect(s17, 0.36, 0.0, 0.09, 7.5, C_AMBER, rounded=False)

    add_rect(s17, 5.86, 2.02, 1.60, 0.09, C_TEAL_BRIGHT, rounded=False)
    add_textbox(s17, 1.0, 2.30, 11.33, 1.20, "谢谢聆听",
                size=56, color=C_WHITE, bold=True, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
    add_textbox(s17, 1.0, 3.60, 11.33, 0.65, "欢迎各位老师与同学批评指正、交流讨论",
                size=21, color=C_ICE, bold=False, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)

    add_rect(s17, 2.45, 4.92, 8.43, 0.96, RGBColor(0x16, 0x2A, 0x4A), border_rgb=RGBColor(0x2B, 0x4C, 0x7E), border_pt=1.0)
    add_textbox(s17, 2.45, 4.92, 8.43, 0.96,
                "组长：龚旭   ｜   组员：余博、于重阳\n北京邮电大学 · 计算机学院 · 2024211317 班",
                size=14.5, color=RGBColor(0xE2, 0xE8, 0xF0), bold=True, align=PP_ALIGN.CENTER,
                valign=MSO_ANCHOR.MIDDLE, line_spacing=1.35)

    add_textbox(s17, 11.4, 7.08, 1.43, 0.28, f"{TOTAL_SLIDES} / {TOTAL_SLIDES}",
                size=10.0, color=RGBColor(0x94, 0xA3, 0xB8), bold=True, align=PP_ALIGN.RIGHT, font=FONT_EN)

    set_notes(s17, "以上就是我们小组的全部汇报内容，谢谢各位老师与同学的聆听，欢迎批评指正和提问交流。")

    out_path = Path(sys.argv[1]) if len(sys.argv) > 1 else OUT_PPTX
    out_path.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(out_path))
    print(f"Saved redesigned 17-slide PPTX: {out_path} ({out_path.stat().st_size / 1024:.1f} KB, {len(prs.slides)} slides)")


if __name__ == "__main__":
    build_deck()
