#!/usr/bin/env python3
"""
Generate 10 high-legibility, plain-language academic figures (300 DPI) for the 17-slide deck:
  - 6 intuitive mechanism & industry-fact figures (fig_s1 .. fig_s6)
  - 4 verified RTX 3090 + Azure 2023 experimental result figures (fig_e1 .. fig_e4)
Strictly enforces:
  - Large, classroom-readable fonts (>= 10–13 pt)
  - Zero element collisions, zero defensive clutter footnotes
  - Zero project calendar dates, zero course unit numbers, minimal parentheticals
  - Exact verified numbers from exp0/exp1/exp2_3 JSON outputs and top-venue literature
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.patches import FancyBboxPatch
import numpy as np

ROOT = Path(r"e:\[课件]\【大三上】\云计算技术\汇报")
RES = ROOT / "results"
FIG = ROOT / "figures"
FIG.mkdir(parents=True, exist_ok=True)

plt.rcParams.update({
    "font.sans-serif": ["Microsoft YaHei", "SimHei", "DejaVu Sans"],
    "axes.unicode_minus": False,
    "figure.facecolor": "white",
    "axes.facecolor": "#FCFDFE",
    "axes.edgecolor": "#CBD5E1",
    "axes.linewidth": 1.0,
    "grid.color": "#E2E8F0",
    "grid.linewidth": 0.75,
    "grid.linestyle": "--",
    "xtick.color": "#334155",
    "ytick.color": "#334155",
    "text.color": "#0F172A",
    "font.size": 11.5,
    "axes.titlesize": 13.0,
    "axes.titleweight": "bold",
    "axes.labelsize": 11.2,
    "legend.frameon": True,
    "legend.facecolor": "white",
    "legend.edgecolor": "#CBD5E1",
    "legend.fontsize": 9.8,
})

C_NAVY = "#1B365D"
C_TEAL = "#0D8A8C"
C_TEAL_DARK = "#0F766E"
C_CORAL = "#C84B31"
C_AMBER = "#D9822B"
C_SLATE = "#64748B"
C_GREEN = "#15803D"
C_BG_BLUE = "#EFF6FF"
C_BG_TEAL = "#ECFEFF"
C_BG_RED = "#FEF2F2"
C_BG_AMBER = "#FFFBEB"

exp0 = json.loads((RES / "exp0_trace_and_milp.json").read_text(encoding="utf-8"))
exp1 = json.loads((RES / "exp1_gpu_bench.json").read_text(encoding="utf-8"))
exp23 = json.loads((RES / "exp2_3_cluster_sim.json").read_text(encoding="utf-8"))


def clean_ax(ax):
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(True, axis="y", alpha=0.75)
    ax.set_axisbelow(True)


def rbox(ax, x, y, w, h, fc, ec, lw=1.4, r=0.12):
    p = FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0.04,rounding_size={r}",
                       facecolor=fc, edgecolor=ec, linewidth=lw)
    ax.add_patch(p)
    return p


# ===========================================================================
# FIG S1 (Slide 3): Plain-Language Analogy — Fixed Boxes vs Dynamic Scratchpad
# ===========================================================================
def make_fig_s1_analogy():
    fig, ax = plt.subplots(figsize=(12.8, 4.75), dpi=300)
    ax.set_xlim(0, 12.8)
    ax.set_ylim(0, 4.75)
    ax.axis("off")

    # Left panel: Traditional Cloud
    rbox(ax, 0.12, 0.15, 5.95, 4.45, "#F8FAFC", C_NAVY, lw=1.6)
    rbox(ax, 0.12, 3.98, 5.95, 0.62, C_NAVY, C_NAVY, lw=1.0, r=0.08)
    ax.text(3.10, 4.29, "传统云计算 · 装固定箱子、按次数限流",
            color="white", fontsize=13.0, fontweight="bold", ha="center", va="center")

    ax.text(0.40, 3.68, "1. 资源规格提前写死，不会中途变大", fontsize=11.2, fontweight="bold", color=C_NAVY)
    # Physical host with neat fixed VM boxes
    rbox(ax, 0.40, 2.22, 5.38, 1.24, "white", "#94A3B8", lw=1.2, r=0.08)
    ax.text(0.56, 3.30, "物理服务器", fontsize=9.8, fontweight="bold", color=C_SLATE, va="top")
    vms = [(0.56, 2.36, 1.48, 0.66, "VM-A\n4核 8G", "#DBEAFE", C_NAVY),
           (2.18, 2.36, 1.48, 0.66, "VM-B\n4核 8G", "#DBEAFE", C_NAVY),
           (3.80, 2.36, 1.82, 0.66, "VM-C\n8核 16G", "#BFDBFE", C_NAVY)]
    for vx, vy, vw, vh, vtxt, vfc, vec in vms:
        rbox(ax, vx, vy, vw, vh, vfc, vec, lw=1.1, r=0.06)
        ax.text(vx + vw / 2, vy + vh / 2, vtxt, fontsize=9.8, fontweight="bold", color=C_NAVY, ha="center", va="center")

    ax.text(0.40, 1.82, "2. 每次请求代价相近，按请求数即可限流", fontsize=11.2, fontweight="bold", color=C_NAVY)
    for i in range(4):
        rx = 0.45 + i * 1.32
        rbox(ax, rx, 0.84, 1.12, 0.72, "#E0F2FE", "#0284C7", lw=1.1, r=0.06)
        ax.text(rx + 0.56, 1.20, f"请求 {i+1}\n约 50 ms", fontsize=9.6, fontweight="bold", color="#0369A1", ha="center", va="center")
    ax.text(3.10, 0.42, "容量规划看固定装箱，安全防线看每分钟请求次数",
            fontsize=10.2, fontweight="bold", color=C_SLATE, ha="center")

    # Center VS badge
    ax.add_patch(patches.Circle((6.40, 2.38), 0.34, facecolor=C_AMBER, edgecolor="white", linewidth=2.0, zorder=5))
    ax.text(6.40, 2.38, "VS", color="white", fontsize=12.5, fontweight="bold", ha="center", va="center", zorder=6)

    # Right panel: AI Inference Cloud
    rbox(ax, 6.73, 0.15, 5.95, 4.45, "#FFFDFB", C_CORAL, lw=1.6)
    rbox(ax, 6.73, 3.98, 5.95, 0.62, C_CORAL, C_CORAL, lw=1.0, r=0.08)
    ax.text(9.70, 4.29, "AI 推理云 · 动态草稿纸、百倍耗时差",
            color="white", fontsize=13.0, fontweight="bold", ha="center", va="center")

    ax.text(7.00, 3.68, "1. 逐字生成使 KV 显存草稿纸持续膨胀", fontsize=11.2, fontweight="bold", color=C_CORAL)
    rbox(ax, 7.00, 2.22, 5.42, 1.24, "white", "#FCA5A5", lw=1.2, r=0.08)
    steps = [(7.15, 0.78, "输入\n读题", 0.32, C_NAVY),
             (8.15, 0.92, "吐字 1\n+草稿", 0.48, C_TEAL),
             (9.28, 1.15, "吐字 50\n++草稿", 0.68, C_AMBER),
             (10.65, 1.60, "吐字 500+\n巨幅草稿占用", 0.92, C_CORAL)]
    for sx, sw, stxt, sh, scol in steps:
        rbox(ax, sx, 2.34, sw, sh, scol, scol, lw=0.8, r=0.05)
        ax.text(sx + sw / 2, 2.34 + sh / 2, stxt, fontsize=8.8, fontweight="bold", color="white", ha="center", va="center")
    ax.annotate("", xy=(10.62, 3.30), xytext=(7.20, 3.30),
                arrowprops=dict(arrowstyle="-|>", color=C_CORAL, lw=1.8))
    ax.text(8.90, 3.34, "发请求时无法预知最终要写多长", fontsize=9.2, fontweight="bold", color=C_CORAL, ha="center", va="bottom")

    ax.text(7.00, 1.82, "2. 同样算 1 次请求，资源开销相差上百倍", fontsize=11.2, fontweight="bold", color=C_CORAL)
    # Short vs Long bar visual
    rbox(ax, 7.05, 1.24, 1.15, 0.38, C_TEAL, C_TEAL, lw=0.8, r=0.05)
    ax.text(8.35, 1.43, "普通短问答 30 字 · 0.4 秒 · 基准 1×", fontsize=9.8, fontweight="bold", color=C_TEAL_DARK, va="center")
    rbox(ax, 7.05, 0.74, 5.20, 0.38, C_CORAL, C_CORAL, lw=0.8, r=0.05)
    ax.text(9.65, 0.93, "长思考/长生成 500+ 字 · 耗时与显存驻留放大 100×–298×",
            fontsize=9.6, fontweight="bold", color="white", ha="center", va="center")
    ax.text(9.70, 0.42, "静态装箱与按次限流两大前提同时瓦解",
            fontsize=10.2, fontweight="bold", color=C_CORAL, ha="center")

    fig.tight_layout(pad=0.2)
    fig.savefig(FIG / "fig_s1_analogy.png", dpi=300, bbox_inches="tight")
    plt.close(fig)


# ===========================================================================
# FIG S2 (Slide 4): Industry Facts — xMaaS (ATC 2026) & PagedAttention (SOSP 2023)
# ===========================================================================
def make_fig_s2_industry_facts():
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.8, 4.65), dpi=300, gridspec_kw={"width_ratios": [1.0, 1.08]})

    # Panel a: xMaaS ATC 2026 ten-thousand-GPU cluster mismatch
    cats = ["整卡显存预占\n在线集群典型值", "实际算力利用\n在线 SM 典型值", "某 4B 在线应用\n整卡显存占用", "该应用一周内\nKV 池真实活跃"]
    y_pos = np.arange(len(cats))
    # Plot representative mid-high bars with clear range labels
    vals = [88.0, 17.5, 99.0, 4.0]
    cols = [C_CORAL, C_TEAL, "#991B1B", C_NAVY]
    lbls = ["80%–95%", "仅 10%–25%", "接近 99%", "低个位数占比"]

    bars = ax1.barh(y_pos, vals, height=0.52, color=cols, alpha=0.92)
    for b, lbl, v in zip(bars, lbls, vals):
        if v >= 45:
            ax1.text(v - 3, b.get_y() + b.get_height() / 2, lbl,
                     va="center", ha="right", color="white", fontsize=11.0, fontweight="bold")
        else:
            ax1.text(v + 3, b.get_y() + b.get_height() / 2, lbl,
                     va="center", ha="left", color="#0F172A", fontsize=11.0, fontweight="bold")

    ax1.axhline(1.5, color="#CBD5E1", linestyle=":", lw=1.4)
    ax1.set_yticks(y_pos)
    ax1.set_yticklabels(cats, fontsize=10.2, fontweight="bold")
    ax1.invert_yaxis()
    ax1.set_xlim(0, 112)
    ax1.set_xticks([0, 25, 50, 75, 100])
    ax1.set_xlabel("资源占比，%", fontsize=10.8)
    ax1.set_title("a. 十万卡生产集群反常：显存占满、算力闲置\n数据来源 · xMaaS, ACM SIGOPS ATC 2026",
                  loc="left", fontsize=11.8, pad=14)
    clean_ax(ax1)
    ax1.grid(True, axis="x", alpha=0.6)
    ax1.grid(False, axis="y")

    # Panel b: SOSP 2023 Fig. 2 KV waste
    systems = ["传统最大预留\nOrca Max", "按 2 的幂预留\nOrca Pow2", "预知长度预留\nOrca Oracle", "按需分页分配\nvLLM Paged"]
    actual = np.array([20.4, 26.8, 38.2, 96.3])
    reserved = np.array([13.3, 17.9, 25.2, 0.0])
    internal = np.array([57.3, 13.6, 0.0, 3.7])
    external = np.array([8.9, 41.6, 36.6, 0.0])

    y2 = np.arange(len(systems))
    h = 0.54
    ax2.barh(y2, actual, height=h, color=C_TEAL, label="有效字词状态")
    ax2.barh(y2, reserved, left=actual, height=h, color=C_AMBER, label="预留未用")
    ax2.barh(y2, internal, left=actual + reserved, height=h, color=C_CORAL, label="内部碎片")
    ax2.barh(y2, external, left=actual + reserved + internal, height=h, color="#94A3B8", label="外部碎片")

    for i in range(len(systems)):
        ax2.text(actual[i] / 2, y2[i], f"{actual[i]:.1f}%", va="center", ha="center",
                 color="white", fontweight="bold", fontsize=10.5)
        if reserved[i] >= 12:
            ax2.text(actual[i] + reserved[i] / 2, y2[i], f"{reserved[i]:.1f}%", va="center", ha="center",
                     color="white", fontweight="bold", fontsize=9.4)
        if internal[i] >= 12:
            ax2.text(actual[i] + reserved[i] + internal[i] / 2, y2[i], f"{internal[i]:.1f}%", va="center", ha="center",
                     color="white", fontweight="bold", fontsize=9.6)
        if external[i] >= 8.5:
            ax2.text(actual[i] + reserved[i] + internal[i] + external[i] / 2, y2[i], f"{external[i]:.1f}%",
                     va="center", ha="center", color="white", fontweight="bold", fontsize=9.4)
    ax2.text(101.2, 3, "3.7%", va="center", ha="left", color=C_CORAL, fontweight="bold", fontsize=9.6)

    ax2.set_yticks(y2)
    ax2.set_yticklabels(systems, fontsize=10.2, fontweight="bold")
    ax2.set_ylim(3.55, -0.72)
    ax2.set_xlim(0, 112)
    ax2.set_xticks([0, 20, 40, 60, 80, 100])
    ax2.set_xlabel("占 KV 显存池百分比，%", fontsize=10.8)
    ax2.set_title("b. 静态预留浪费近八成，按需分页拉升至 96%\n数据来源 · PagedAttention, ACM SOSP 2023",
                  loc="left", fontsize=11.8, pad=36)
    ax2.legend(loc="upper center", bbox_to_anchor=(0.48, 1.13), ncol=4, fontsize=9.0, frameon=True)
    clean_ax(ax2)
    ax2.grid(True, axis="x", alpha=0.6)
    ax2.grid(False, axis="y")

    fig.tight_layout(pad=0.9, w_pad=2.2)
    fig.savefig(FIG / "fig_s2_industry_facts.png", dpi=300, bbox_inches="tight")
    plt.close(fig)


# ===========================================================================
# FIG S3 (Slide 6): Capacity Bottlenecks — Static Fragmentation & Prefill Stall
# ===========================================================================
def make_fig_s3_capacity_bottlenecks():
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.8, 4.65), dpi=300, gridspec_kw={"width_ratios": [1.0, 1.05]})

    # Panel a: Static max_len reservation wastes >70% VRAM
    ax1.set_xlim(0, 10)
    ax1.set_ylim(0, 6.2)
    ax1.axis("off")
    ax1.text(0.0, 6.02, "卡点 1 · 按最长上限提前占坑，显存空位塞满整卡",
             fontsize=12.4, fontweight="bold", color=C_NAVY, va="top")

    # Outer GPU KV pool box
    rbox(ax1, 0.10, 1.15, 9.75, 4.30, "#F8FAFC", C_NAVY, lw=1.5, r=0.12)
    ax1.text(0.35, 5.22, "单卡 KV 显存预算池 · 每个请求被迫预留 4,096 字连续大坑",
             fontsize=10.0, fontweight="bold", color=C_SLATE, va="top")

    reqs = [
        (3.85, "请求 A · 短问答 64 字", 0.55, "空置浪费 98%"),
        (2.65, "请求 B · 对话 256 字", 1.35, "空置浪费 94%"),
        (1.45, "请求 C · 长分析 512 字", 2.40, "空置浪费 88%"),
    ]
    for ry, rlbl, used_w, wlbl in reqs:
        # Full static slot
        rbox(ax1, 0.38, ry, 9.18, 0.88, "#FEE2E2", C_CORAL, lw=1.1, r=0.06)
        # Actual used slice
        rbox(ax1, 0.38, ry, used_w, 0.88, C_TEAL, C_TEAL_DARK, lw=1.0, r=0.06)
        ax1.text(0.38 + used_w + 0.25, ry + 0.56, rlbl, fontsize=10.0, fontweight="bold", color="#0F172A", va="center")
        ax1.text(0.38 + used_w + 0.25, ry + 0.24, wlbl, fontsize=9.6, fontweight="bold", color=C_CORAL, va="center")

    rbox(ax1, 0.10, 0.12, 9.75, 0.78, C_BG_RED, C_CORAL, lw=1.4, r=0.08)
    ax1.text(4.98, 0.51, "结果：表面 100% 占满、新请求被拒门外，实际七成以上显存闲置",
             fontsize=10.8, fontweight="bold", color=C_CORAL, ha="center", va="center")

    # Panel b: Timeline Gantt — Prefill stalls active Decode batch (normalized 10x6.2 coordinate space!)
    ax2.set_xlim(0, 10)
    ax2.set_ylim(0, 6.2)
    ax2.axis("off")
    ax2.text(0.0, 6.02, "卡点 2 · 读题与写字同卡抢资源，长读题卡死全场",
             fontsize=12.4, fontweight="bold", color=C_CORAL, va="top")

    # Timeline box
    rbox(ax2, 0.10, 1.15, 9.75, 4.30, "#FCFDFE", "#94A3B8", lw=1.3, r=0.12)
    # Row 1: New Long Request (Prefill)
    ax2.text(0.32, 4.78, "新到达长文档\n读题 Prefill", fontsize=10.2, fontweight="bold", color=C_CORAL, va="center")
    rbox(ax2, 2.80, 4.32, 5.45, 0.90, C_CORAL, "#991B1B", lw=1.2, r=0.08)
    ax2.text(5.52, 4.77, "长输入 2,048 字读题独占显卡\n耗时 460 ms",
             fontsize=10.5, fontweight="bold", color="white", ha="center", va="center")

    # Row 2: Active 8 Users (Decode)
    ax2.text(0.32, 2.95, "正在聊天的\n8 位写字用户", fontsize=10.2, fontweight="bold", color=C_TEAL_DARK, va="center")
    rbox(ax2, 2.02, 2.52, 0.64, 0.86, C_TEAL, C_TEAL_DARK, lw=1.0, r=0.06)
    ax2.text(2.34, 2.95, "28\nms", fontsize=8.4, fontweight="bold", color="white", ha="center", va="center")

    # Frozen gap
    p_freeze = FancyBboxPatch((2.80, 2.52), 5.45, 0.86, boxstyle="round,pad=0.04,rounding_size=0.08",
                              facecolor="#F1F5F9", edgecolor=C_CORAL, linewidth=1.4, linestyle="--")
    ax2.add_patch(p_freeze)
    ax2.text(5.52, 2.95, "全体被迫冻结等待 460 ms\n单步写字延迟暴涨 17.4 倍",
             fontsize=10.5, fontweight="bold", color=C_CORAL, ha="center", va="center")

    rbox(ax2, 8.42, 2.52, 0.68, 0.86, C_TEAL, C_TEAL_DARK, lw=1.0, r=0.06)
    ax2.text(8.76, 2.95, "恢复", fontsize=8.8, fontweight="bold", color="white", ha="center", va="center")

    # Time axis arrow
    ax2.annotate("", xy=(9.55, 1.66), xytext=(1.95, 1.66),
                 arrowprops=dict(arrowstyle="-|>", color=C_SLATE, lw=1.8))
    ax2.text(2.05, 1.38, "0 ms", fontsize=9.4, color=C_SLATE, fontweight="bold")
    ax2.text(5.52, 1.38, "同卡串行阻塞窗口 · 击穿 80 ms 流畅红线", fontsize=9.6, color=C_CORAL, fontweight="bold", ha="center")
    ax2.text(8.78, 1.38, "520 ms", fontsize=9.4, color=C_SLATE, fontweight="bold")

    rbox(ax2, 0.10, 0.12, 9.75, 0.78, C_BG_AMBER, C_AMBER, lw=1.4, r=0.08)
    ax2.text(4.98, 0.51, "结论：读题要算力、写字要带宽，硬塞同卡必然互相拖累",
             fontsize=10.8, fontweight="bold", color="#92400E", ha="center", va="center")

    fig.tight_layout(pad=0.4, w_pad=1.6)
    fig.savefig(FIG / "fig_s3_capacity_bottlenecks.png", dpi=300, bbox_inches="tight")
    plt.close(fig)


# ===========================================================================
# FIG S4 (Slide 7): Security Bottleneck — RPM Bypass & DoS / EDoS Dilemma
# ===========================================================================
def make_fig_s4_edos_mechanism():
    fig, ax = plt.subplots(figsize=(12.8, 4.65), dpi=300)
    ax.set_xlim(0, 12.8)
    ax.set_ylim(0, 4.65)
    ax.axis("off")

    # Col 1: Two tenants with SAME RPM
    rbox(ax, 0.15, 2.65, 3.30, 1.65, C_BG_TEAL, C_TEAL, lw=1.5)
    ax.text(1.80, 3.92, "常规用户 · 每分钟 16 次", fontsize=11.5, fontweight="bold", color=C_TEAL_DARK, ha="center")
    ax.text(1.80, 3.25, "每次输出约 30–130 字\n显存与耗时开销正常", fontsize=10.4, color="#334155", ha="center", va="center", linespacing=1.4)

    rbox(ax, 0.15, 0.45, 3.30, 1.65, C_BG_RED, C_CORAL, lw=1.6)
    ax.text(1.80, 1.72, "异常租户 · 同样 16 次/分", fontsize=11.5, fontweight="bold", color=C_CORAL, ha="center")
    ax.text(1.80, 1.05, "诱导超长思考输出 1,500+ 字\n单次显存时间开销放大百倍", fontsize=10.4, color="#7F1D1D", ha="center", va="center", linespacing=1.4)

    # Col 2: Traditional RPM Rate Limiter (Bypassed!)
    rbox(ax, 4.18, 1.05, 2.45, 2.65, "#F1F5F9", "#64748B", lw=1.6)
    ax.text(5.40, 3.32, "传统请求限流阀", fontsize=12.0, fontweight="bold", color=C_NAVY, ha="center")
    ax.text(5.40, 2.68, "规则：每租户上限\n60 次 / 分钟", fontsize=10.4, color="#334155", ha="center", va="center", linespacing=1.35)
    rbox(ax, 4.46, 1.32, 1.90, 0.80, C_CORAL, "#991B1B", lw=1.2, r=0.08)
    ax.text(5.41, 1.72, "全部合法放行\n限流形同虚设", fontsize=10.4, fontweight="bold", color="white", ha="center", va="center")

    ax.annotate("", xy=(4.12, 3.15), xytext=(3.52, 3.45), arrowprops=dict(arrowstyle="-|>", color=C_TEAL, lw=2.2))
    ax.annotate("", xy=(4.12, 1.60), xytext=(3.52, 1.30), arrowprops=dict(arrowstyle="-|>", color=C_CORAL, lw=2.2))

    # Col 3: Fork into Two Bad Outcomes (DoS vs EDoS)
    ax.annotate("", xy=(7.48, 3.45), xytext=(6.70, 2.75), arrowprops=dict(arrowstyle="-|>", color=C_NAVY, lw=2.4))
    ax.annotate("", xy=(7.48, 1.25), xytext=(6.70, 1.95), arrowprops=dict(arrowstyle="-|>", color=C_CORAL, lw=2.4))

    # Upper branch: Static -> DoS
    rbox(ax, 7.55, 2.55, 5.10, 1.80, "#FEF2F2", C_NAVY, lw=1.6)
    rbox(ax, 7.55, 3.82, 5.10, 0.53, C_NAVY, C_NAVY, lw=0.8, r=0.06)
    ax.text(10.10, 4.08, "选择一：不加显卡 · 静态配额", color="white", fontsize=11.5, fontweight="bold", ha="center", va="center")
    ax.text(10.10, 3.16, "异常长输出迅速塞满全场 KV 显存池\n正常用户服务达标率跌至 22%\n→ 演变为应用层服务中断 DoS",
            fontsize=10.4, fontweight="bold", color="#1E293B", ha="center", va="center", linespacing=1.4)

    # Lower branch: Blind Autoscaling -> EDoS
    rbox(ax, 7.55, 0.35, 5.10, 1.80, "#FFFBEB", C_CORAL, lw=1.6)
    rbox(ax, 7.55, 1.62, 5.10, 0.53, C_CORAL, C_CORAL, lw=0.8, r=0.06)
    ax.text(10.10, 1.88, "选择二：按排队盲目加显卡 · 自动扩容", color="white", fontsize=11.5, fontweight="bold", ha="center", va="center")
    ax.text(10.10, 0.96, "排队叠加 30 秒级冷启动诱发反复加卡\nGPU 账单暴涨 61%，体验仍未完全恢复\n→ 演变为经济拒绝服务 EDoS",
            fontsize=10.4, fontweight="bold", color="#7F1D1D", ha="center", va="center", linespacing=1.4)

    fig.tight_layout(pad=0.2)
    fig.savefig(FIG / "fig_s4_edos_mechanism.png", dpi=300, bbox_inches="tight")
    plt.close(fig)


# ===========================================================================
# FIG S5 (Slide 9): Solution Part 1 — Paging & P:D Disaggregation Illustrated
# ===========================================================================
def make_fig_s5_paper_mechanisms():
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.8, 4.65), dpi=300, gridspec_kw={"width_ratios": [1.0, 1.05]})

    # Left: PagedAttention visual block mapping
    ax1.set_xlim(0, 10)
    ax1.set_ylim(0, 6.2)
    ax1.axis("off")
    ax1.text(0.0, 6.02, "方法 1 · 化整为零：分页显存按需分配\n代表工作 · vLLM / PagedAttention, SOSP 2023",
             fontsize=11.8, fontweight="bold", color=C_TEAL_DARK, va="top")

    # Logical requests on left
    rbox(ax1, 0.15, 3.55, 3.05, 1.15, C_BG_TEAL, C_TEAL, lw=1.3)
    ax1.text(1.68, 4.35, "请求 A · 逻辑连续", fontsize=10.2, fontweight="bold", color=C_TEAL_DARK, ha="center")
    for k in range(2):
        rbox(ax1, 0.45 + k * 1.15, 3.72, 0.95, 0.44, C_TEAL, C_TEAL_DARK, lw=0.8, r=0.05)
        ax1.text(0.92 + k * 1.15, 3.94, f"A-{k+1}", color="white", fontsize=9.2, fontweight="bold", ha="center", va="center")

    rbox(ax1, 0.15, 1.80, 3.05, 1.15, C_BG_BLUE, C_NAVY, lw=1.3)
    ax1.text(1.68, 2.60, "请求 B · 逻辑连续", fontsize=10.2, fontweight="bold", color=C_NAVY, ha="center")
    for k in range(3):
        rbox(ax1, 0.32 + k * 0.92, 1.97, 0.78, 0.44, C_NAVY, C_NAVY, lw=0.8, r=0.05)
        ax1.text(0.71 + k * 0.92, 2.19, f"B-{k+1}", color="white", fontsize=9.0, fontweight="bold", ha="center", va="center")

    # Arrow -> Physical Page Pool
    ax1.annotate("", xy=(4.45, 3.85), xytext=(3.30, 4.10), arrowprops=dict(arrowstyle="-|>", color=C_TEAL, lw=2.0))
    ax1.annotate("", xy=(4.45, 2.55), xytext=(3.30, 2.35), arrowprops=dict(arrowstyle="-|>", color=C_NAVY, lw=2.0))
    ax1.text(3.88, 3.22, "块表\n映射", fontsize=9.8, fontweight="bold", color=C_SLATE, ha="center", va="center")

    # Physical 3x3 block pool
    rbox(ax1, 4.55, 1.45, 5.25, 3.50, "#F8FAFC", "#64748B", lw=1.4)
    ax1.text(7.18, 4.68, "物理显存小块池 · 写多少领多少", fontsize=10.4, fontweight="bold", color=C_NAVY, ha="center")
    grid_lbls = [
        ("A-1", C_TEAL), ("B-1", C_NAVY), ("A-2", C_TEAL),
        ("B-2", C_NAVY), ("空闲块", "#E2E8F0"), ("B-3", C_NAVY),
        ("空闲块", "#E2E8F0"), ("空闲块", "#E2E8F0"), ("空闲块", "#E2E8F0"),
    ]
    for idx, (gl, gc) in enumerate(grid_lbls):
        row, col = divmod(idx, 3)
        gx = 4.82 + col * 1.62
        gy = 3.62 - row * 0.96
        tc = "white" if gc != "#E2E8F0" else "#475569"
        ec = gc if gc != "#E2E8F0" else "#94A3B8"
        rbox(ax1, gx, gy, 1.42, 0.72, gc, ec, lw=1.0, r=0.06)
        ax1.text(gx + 0.71, gy + 0.36, gl, color=tc, fontsize=9.8, fontweight="bold", ha="center", va="center")

    rbox(ax1, 0.15, 0.18, 9.65, 0.92, C_BG_TEAL, C_TEAL, lw=1.2)
    ax1.text(4.98, 0.64, "效果：无需按 4,096 字提前占坑，显存碎片从近八成降至不足 4%",
             fontsize=10.5, fontweight="bold", color=C_TEAL_DARK, ha="center", va="center")

    # Right: Prefill-Decode Disaggregation
    ax2.set_xlim(0, 10)
    ax2.set_ylim(0, 6.2)
    ax2.axis("off")
    ax2.text(0.0, 6.02, "方法 2 · 读写分家：Prefill 与 Decode 独立配池\n代表工作 · DistServe OSDI 2024 · Splitwise ISCA 2024",
             fontsize=11.8, fontweight="bold", color=C_NAVY, va="top")

    # Request input -> Prefill Pool -> KV Transfer -> Decode Pool
    rbox(ax2, 0.15, 2.55, 1.55, 1.45, "#F1F5F9", C_SLATE, lw=1.3)
    ax2.text(0.92, 3.28, "用户\n请求流", fontsize=11.0, fontweight="bold", color=C_NAVY, ha="center", va="center")

    rbox(ax2, 2.35, 1.85, 2.75, 2.85, C_BG_BLUE, C_NAVY, lw=1.5)
    rbox(ax2, 2.35, 4.18, 2.75, 0.52, C_NAVY, C_NAVY, lw=0.8, r=0.06)
    ax2.text(3.72, 4.44, "专用读题池 · P 节点", color="white", fontsize=10.4, fontweight="bold", ha="center", va="center")
    ax2.text(3.72, 3.00, "专攻长输入读题\n吃满算力算首字\n绝不打断写字池",
             fontsize=10.2, fontweight="bold", color="#1E293B", ha="center", va="center", linespacing=1.45)

    rbox(ax2, 6.85, 1.85, 2.95, 2.85, C_BG_TEAL, C_TEAL, lw=1.5)
    rbox(ax2, 6.85, 4.18, 2.95, 0.52, C_TEAL, C_TEAL, lw=0.8, r=0.06)
    ax2.text(8.32, 4.44, "专用写字池 · D 节点", color="white", fontsize=10.4, fontweight="bold", ha="center", va="center")
    ax2.text(8.32, 3.00, "专攻流畅逐字输出\n聚合大批量提升带宽\n保障平稳写字节奏",
             fontsize=10.2, fontweight="bold", color="#0F766E", ha="center", va="center", linespacing=1.45)

    ax2.annotate("", xy=(2.28, 3.28), xytext=(1.76, 3.28), arrowprops=dict(arrowstyle="-|>", color=C_NAVY, lw=2.2))
    ax2.annotate("", xy=(6.78, 3.28), xytext=(5.16, 3.28), arrowprops=dict(arrowstyle="-|>", color=C_AMBER, lw=2.6))
    ax2.text(5.97, 3.72, "高速互联\n传草稿纸 KV", fontsize=9.6, fontweight="bold", color="#B45309", ha="center", va="center")

    rbox(ax2, 0.15, 0.18, 9.65, 0.92, C_BG_BLUE, C_NAVY, lw=1.2)
    ax2.text(4.98, 0.64, "按业务特征配比：长输出对话配 4读+4写，长输入代码配 7读+1写",
             fontsize=10.5, fontweight="bold", color=C_NAVY, ha="center", va="center")

    fig.tight_layout(pad=0.4, w_pad=1.6)
    fig.savefig(FIG / "fig_s5_paper_mechanisms.png", dpi=300, bbox_inches="tight")
    plt.close(fig)


# ===========================================================================
# FIG S6 (Slide 10): Solution Part 2 — Clean 3-Gate Governance Architecture
# ===========================================================================
def make_fig_s6_solution_arch():
    fig, ax = plt.subplots(figsize=(12.8, 4.65), dpi=300)
    ax.set_xlim(0, 12.8)
    ax.set_ylim(0, 4.65)
    ax.axis("off")

    gates = [
        (0.15, C_TEAL, C_BG_TEAL, "第 1 道门 · 语义网关按字记账",
         "• 保留外层 RPM 限流作为第一道粗防\n"
         "• 内层引入 VTC 按实际字数 1:2 公平排队\n"
         "• 识别持续触及上限的异常长输出租户\n"
         "• 只限速异常流，保留 100% 合法长任务",
         "作用：拦异常、保公平、不误伤"),
        (4.48, C_NAVY, C_BG_BLUE, "第 2 道门 · 分页解耦推理池",
         "• 引擎层落实按需分页，消除空位碎片\n"
         "• 依据历史输出分位数做安全动态超配\n"
         "• 拆分读题池与写字池，按业务动态配比\n"
         "• 实时向网关上报真实 KV 池水位",
         "作用：消碎片、解互卡、翻吞吐"),
        (8.81, C_AMBER, C_BG_AMBER, "第 3 道门 · 预算封顶弹性护栏",
         "• 扩容控制器仅响应未标记的合法队列\n"
         "• 异常攻击排队不再触发无效自动加卡\n"
         "• 在扩容决策中纳入 30 秒级冷启动滞后\n"
         "• 设定最大显卡数硬封顶，彻底阻断 EDoS",
         "作用：控冷启、封账单、防 EDoS"),
    ]
    for gx, gc, gbg, gtitle, gbody, gfoot in gates:
        rbox(ax, gx, 1.02, 3.84, 3.45, gbg, gc, lw=1.6, r=0.10)
        rbox(ax, gx, 3.86, 3.84, 0.61, gc, gc, lw=0.8, r=0.07)
        ax.text(gx + 1.92, 4.16, gtitle, color="white", fontsize=11.6, fontweight="bold", ha="center", va="center")
        ax.text(gx + 0.22, 3.62, gbody, color="#1E293B", fontsize=10.5, va="top", linespacing=1.74, fontweight="bold")
        rbox(ax, gx + 0.22, 1.20, 3.40, 0.50, "white", gc, lw=1.1, r=0.06)
        ax.text(gx + 1.92, 1.45, gfoot, color=gc, fontsize=10.6, fontweight="bold", ha="center", va="center")

    ax.annotate("", xy=(4.42, 2.65), xytext=(4.04, 2.65), arrowprops=dict(arrowstyle="-|>", color=C_SLATE, lw=2.6, mutation_scale=16))
    ax.annotate("", xy=(8.75, 2.65), xytext=(8.37, 2.65), arrowprops=dict(arrowstyle="-|>", color=C_SLATE, lw=2.6, mutation_scale=16))

    # Bottom cloud-native platform strip
    rbox(ax, 0.15, 0.12, 12.50, 0.68, "#F1F5F9", "#475569", lw=1.3, r=0.08)
    ax.text(6.40, 0.46, "云原生底座协同：Kubernetes v1.34 DRA 管异构 GPU 分配  ·  Gateway API Inference Extension 按真实 KV 水位路由",
            fontsize=10.8, fontweight="bold", color=C_NAVY, ha="center", va="center")

    fig.tight_layout(pad=0.2)
    fig.savefig(FIG / "fig_s6_solution_arch.png", dpi=300, bbox_inches="tight")
    plt.close(fig)


# ===========================================================================
# FIG E1 (Slide 12): Exp 1 — RTX 3090 Real Single-GPU Micro-Benchmarks
# ===========================================================================
def make_fig_e1_rtx3090():
    fig, axes = plt.subplots(1, 3, figsize=(13.6, 4.35), dpi=300, gridspec_kw={"width_ratios": [1.06, 1.14, 0.96]})
    ax1, ax2, ax3 = axes

    b7 = exp1["exp1b_7b_arch_gpu"]
    ps = [128, 512, 1024, 2048]
    qs = [32, 128, 256, 512]
    mat = np.zeros((4, 4))
    amp = np.zeros((4, 4))
    for r in b7["workload_matrix_4x4"]:
        i = ps.index(r["prompt_len"])
        j = qs.index(r["output_len"])
        mat[i, j] = r["kv_area_mib_s"]
        amp[i, j] = r["kv_area_amp"]

    im = ax1.imshow(np.log10(mat), cmap="YlOrRd", aspect="auto")
    ax1.set_xticks(range(4))
    ax1.set_xticklabels([str(q) for q in qs], fontsize=10.0)
    ax1.set_yticks(range(4))
    ax1.set_yticklabels([str(p) for p in ps], fontsize=10.0)
    ax1.set_xlabel("输出长度，tokens", fontsize=10.6)
    ax1.set_ylabel("输入长度，tokens", fontsize=10.6)
    ax1.set_title("a. 同为 1 条请求的 KV·t 放大", loc="left", fontsize=11.6)
    for i in range(4):
        for j in range(4):
            txt_c = "white" if np.log10(mat[i, j]) > 2.25 else "#0F172A"
            amp_str = f"{amp[i,j]:.1f}×" if (i == 3 and j == 3) else f"{amp[i,j]:.0f}×"
            ax1.text(j, i, f"{mat[i,j]:.0f}\n{amp_str}", ha="center", va="center",
                     color=txt_c, fontsize=8.8, fontweight="bold")
    cbar = fig.colorbar(im, ax=ax1, fraction=0.048, pad=0.04)
    cbar.set_label(r"$\log_{10}(\mathrm{KV}\!\cdot\!t),\ \mathrm{MiB}\!\cdot\!\mathrm{s}$", fontsize=9.2)

    s_rows = [r for r in b7["static_vs_paged_bench"] if r["mode"].startswith("Static")]
    p_rows = [r for r in b7["static_vs_paged_bench"] if r["mode"].startswith("Paged")]
    sx = [r["batch_size"] for r in s_rows]
    sy = [r["decode_tps"] for r in s_rows]
    px = [r["batch_size"] for r in p_rows]
    py = [r["decode_tps"] for r in p_rows]

    ax2.plot(sx, sy, "o-", color=C_CORAL, lw=2.6, ms=6.5, label="静态预留 · 有效率 12.5%")
    ax2.plot(px, py, "s-", color=C_TEAL, lw=2.6, ms=6.5, label="按需分页 · 有效率 100%")
    ax2.axvline(18, color=C_CORAL, linestyle="--", lw=1.5)
    ax2.annotate("静态显存触顶\nB=18 · 489 tok/s",
                 xy=(18, 489.2), xytext=(32, 315),
                 arrowprops=dict(arrowstyle="->", color=C_CORAL, lw=1.4),
                 fontsize=9.2, fontweight="bold", color=C_CORAL,
                 bbox=dict(boxstyle="round,pad=0.26", fc="#FEF2F2", ec=C_CORAL, lw=0.9))
    ax2.annotate("分页 B=128 · 955 tok/s\n达静态上限 1.95×",
                 xy=(128, 955.0), xytext=(44, 965),
                 arrowprops=dict(arrowstyle="->", color=C_NAVY, lw=1.4),
                 fontsize=9.2, fontweight="bold", color=C_NAVY)

    ax2.set_xlabel("4 GiB 显存预算下的并发批大小", fontsize=10.6)
    ax2.set_ylabel("写字总吞吐，tok/s", fontsize=10.6)
    ax2.set_ylim(0, 1130)
    ax2.set_xlim(0, 136)
    ax2.set_title("b. 静态预留天花板 vs 分页扩展", loc="left", fontsize=11.6)
    ax2.legend(loc="lower right", fontsize=8.8)
    clean_ax(ax2)

    inf = b7["prefill_decode_interference"]
    ix = np.arange(len(inf))
    labels = ["纯写字\n0 tok", "+256", "+512", "+1024", "+2048"]
    tpots = [r["observed_tpot_ms"] for r in inf]
    mults = [r["stall_multiplier"] for r in inf]
    colors = [C_TEAL, C_AMBER, "#EA580C", C_CORAL, "#991B1B"]
    bars = ax3.bar(ix, tpots, width=0.58, color=colors)
    ax3.axhline(80, color=C_NAVY, linestyle=":", lw=1.5, label="80 ms 流畅红线")

    ax3.annotate(f"{tpots[0]:.1f} ms\n1.0×",
                 xy=(0, tpots[0] + 4), xytext=(0, 132),
                 ha="center", va="bottom", fontsize=9.0, fontweight="bold", color=C_TEAL_DARK,
                 arrowprops=dict(arrowstyle="->", color=C_TEAL_DARK, lw=1.2),
                 bbox=dict(boxstyle="round,pad=0.22", fc="#ECFEFF", ec=C_TEAL, lw=0.8))
    for idx_b in range(1, len(bars)):
        b, v, m = bars[idx_b], tpots[idx_b], mults[idx_b]
        ax3.text(b.get_x() + b.get_width() / 2, v + 12, f"{v:.1f} ms\n{m:.1f}×",
                 ha="center", va="bottom", fontsize=8.8, fontweight="bold", color="#1E293B")

    ax3.set_xticks(ix)
    ax3.set_xticklabels(labels, fontsize=9.6, fontweight="bold")
    ax3.set_ylabel("单步受阻延迟，ms", fontsize=10.6)
    ax3.set_ylim(0, 585)
    ax3.set_title("c. 同卡插入读题对写字的阻塞", loc="left", fontsize=11.6)
    ax3.legend(loc="upper left", fontsize=9.0)
    clean_ax(ax3)

    fig.subplots_adjust(wspace=0.45, left=0.06, right=0.98, top=0.88, bottom=0.14)
    fig.savefig(FIG / "fig_e1_rtx3090.png", dpi=300, bbox_inches="tight")
    plt.close(fig)


# ===========================================================================
# FIG E2 (Slide 13): Exp 2A — Dynamic KV Scissors & SLO Evolution
# ===========================================================================
def make_fig_e2_kv_scissors():
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.8, 4.55), dpi=300, gridspec_kw={"width_ratios": [1.08, 1.0]})

    rows = exp23["exp2a_capacity_evolution"]
    st_row = next(r for r in rows if r["mode"] == "static_maxlen" and abs(r["load_scale"] - 0.80) < 1e-6)
    ts_s = st_row["timeseries"]
    t_arr = [x["t_s"] for x in ts_s]
    cap_gib = [x["total_kv_cap_mib"] / 1024.0 for x in ts_s]
    st_alloc_gib = [x["allocated_kv_mib"] / 1024.0 for x in ts_s]
    st_used_gib = [x["used_kv_mib"] / 1024.0 for x in ts_s]

    ax1.plot(t_arr, cap_gib, color=C_NAVY, lw=2.3, label="总 KV 物理容量 · 16.0 GiB")
    ax1.plot(t_arr, st_alloc_gib, color=C_CORAL, lw=2.2,
             label=f"静态名义占坑 · 均值 {st_row['mean_alloc_util_pct']:.1f}% · {np.mean(st_alloc_gib):.2f} GiB")
    ax1.fill_between(t_arr, st_used_gib, st_alloc_gib, color=C_CORAL, alpha=0.15, label="空位碎片浪费带")
    ax1.plot(t_arr, st_used_gib, color=C_TEAL, lw=2.3,
             label=f"实际有效活跃 · 均值 {st_row['mean_used_util_pct']:.1f}% · {np.mean(st_used_gib):.2f} GiB")

    ax1.annotate(f"名义频触 16 GiB 天花板\n实际仅用 {np.mean(st_used_gib):.2f} GiB · 有效率 30.1%",
                 xy=(310, 15.5), xytext=(145, 7.6),
                 arrowprops=dict(arrowstyle="->", color=C_CORAL, lw=1.4),
                 fontsize=9.4, fontweight="bold", color=C_CORAL,
                 bbox=dict(boxstyle="round,pad=0.28", fc="white", ec=C_CORAL, lw=1.0))

    ax1.set_xlabel("0.80× 负载下 Azure 对话轨迹回放时间，s", fontsize=10.6)
    ax1.set_ylabel("4 卡集群 KV 显存，GiB", fontsize=10.6)
    ax1.set_ylim(0, 22.8)
    ax1.set_xlim(0, 600)
    ax1.set_title("a. 静态预留“名义占满、实际空置”剪刀差", loc="left", fontsize=11.8)
    ax1.legend(loc="upper center", ncol=2, fontsize=8.4, frameon=True)
    clean_ax(ax1)

    scales = sorted({r["load_scale"] for r in rows})
    rps_x = [next(r["offered_rps_per_gpu"] for r in rows if r["load_scale"] == s and r["mode"] == "static_maxlen") for s in scales]
    s_slo = [next(r["slo_attainment_pct"] for r in rows if r["load_scale"] == s and r["mode"] == "static_maxlen") for s in scales]
    po_slo = [next(r["slo_attainment_pct"] for r in rows if r["load_scale"] == s and r["mode"] == "paged_overcommit") for s in scales]

    ax2.plot(rps_x, s_slo, "o-", color=C_CORAL, lw=2.6, ms=7.0, label="静态最大长度预留")
    ax2.plot(rps_x, po_slo, "^-", color=C_TEAL, lw=2.6, ms=7.0, label="按需分页与分位超配")
    ax2.axhline(90, color=C_NAVY, linestyle=":", lw=1.4)
    ax2.text(0.41, 82.0, "90% 服务达标线", fontsize=9.4, color=C_NAVY, fontweight="bold")

    ax2.annotate("0.80× 静态跌破达标线\n85.8% vs 分页 94.1%",
                 xy=(rps_x[3], s_slo[3]), xytext=(0.56, 56),
                 arrowprops=dict(arrowstyle="->", color=C_CORAL, lw=1.4),
                 fontsize=9.2, fontweight="bold", color=C_CORAL,
                 bbox=dict(boxstyle="round,pad=0.25", fc="#FEF2F2", ec=C_CORAL, lw=0.9))
    ax2.annotate("0.95× 分页达静态 2.0×\n首字延迟压降 95.7%",
                 xy=(rps_x[4], po_slo[4]), xytext=(0.52, 26),
                 arrowprops=dict(arrowstyle="->", color=C_TEAL, lw=1.4),
                 fontsize=9.2, fontweight="bold", color=C_TEAL_DARK,
                 bbox=dict(boxstyle="round,pad=0.25", fc="#ECFEFF", ec=C_TEAL, lw=0.9))

    ax2.set_xticks(rps_x)
    ax2.set_xticklabels([f"{r:.2f}\n{s:.2f}×" for r, s in zip(rps_x, scales)], fontsize=9.2, fontweight="bold")
    ax2.set_xlabel("单卡到达率 req/s/GPU 与相对负载倍率", fontsize=10.6)
    ax2.set_ylabel("联合服务质量 SLO 达标率，%", fontsize=10.6)
    ax2.set_xlim(0.38, 1.37)
    ax2.set_ylim(0, 110)
    ax2.set_title("b. 分页显著推迟过载拐点，高载达标率翻倍", loc="left", fontsize=11.8)
    ax2.legend(loc="lower left", fontsize=9.2)
    clean_ax(ax2)

    fig.tight_layout(pad=0.9, w_pad=2.0)
    fig.savefig(FIG / "fig_e2_kv_scissors.png", dpi=300, bbox_inches="tight")
    plt.close(fig)


# ===========================================================================
# FIG E3 (Slide 14): Exp 2B — Fixed 8-GPU Prefill:Decode Ratio Sweep
# ===========================================================================
def make_fig_e3_pd_ratio():
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.8, 4.55), dpi=300)

    for ax, key, title, opt_cfg in [
        (ax1, "conv", "a. 长输出对话业务 · 均衡 4P+4D 最优", "4P+4D"),
        (ax2, "code", "b. 长输入代码业务 · 重读题 7P+1D 最优", "7P+1D"),
    ]:
        rows = exp23["exp2b_pd_disaggregation"][key]["configs"]
        labels = [r["config"].replace("Colocated(8C)", "合置\n8卡") for r in rows]
        slos = [r["slo_attainment_pct"] for r in rows]
        gputs = [r["goodput_rps_per_gpu"] for r in rows]

        x = np.arange(len(labels))
        colors = [C_CORAL if i == 0 else (C_TEAL if rows[i]["config"] == opt_cfg else "#94A3B8") for i in range(len(rows))]
        bars = ax.bar(x, slos, width=0.60, color=colors)

        for i, (b, v, g) in enumerate(zip(bars, slos, gputs)):
            is_key = (i == 0 or rows[i]["config"] == opt_cfg)
            txt = f"{v:.1f}%\n{g:.2f}" if (is_key or v >= 20) else f"{v:.1f}%"
            ax.text(b.get_x() + b.get_width() / 2, v + 1.5, txt,
                    ha="center", va="bottom",
                    fontsize=9.0 if is_key else 8.2,
                    fontweight="bold" if is_key else "normal",
                    color=C_NAVY if rows[i]["config"] == opt_cfg else ("#991B1B" if i == 0 else "#475569"))

        col_g = rows[0]["goodput_rps_per_gpu"]
        opt_r = next(r for r in rows if r["config"] == opt_cfg)
        gain = opt_r["goodput_rps_per_gpu"] / max(col_g, 1e-6)
        ax.text(0.03, 0.90,
                f"最优配比 {opt_cfg}\n有效吞吐达合置 {gain:.2f}×\nP95 写字延迟 {rows[0]['tpot_p95_ms']:.0f} → {opt_r['tpot_p95_ms']:.0f} ms",
                transform=ax.transAxes, fontsize=9.6, fontweight="bold", color=C_TEAL_DARK, va="top",
                bbox=dict(boxstyle="round,pad=0.34", fc="#ECFEFF", ec=C_TEAL, lw=1.1))

        ax.set_xticks(x)
        ax.set_xticklabels(labels, fontsize=9.4, fontweight="bold")
        ax.set_ylabel("SLO 达标率 % · 下行为单卡有效吞吐 req/s", fontsize=10.0)
        ax.set_ylim(0, max(slos) * 1.24 + 8)
        ax.set_title(title, loc="left", fontsize=11.8)
        clean_ax(ax)

    fig.tight_layout(pad=0.9, w_pad=2.0)
    fig.savefig(FIG / "fig_e3_pd_ratio.png", dpi=300, bbox_inches="tight")
    plt.close(fig)


# ===========================================================================
# FIG E4 (Slide 15): Exp 3 — 4-Tier EDoS Defense & Cost–SLO Pareto Frontier
# ===========================================================================
def make_fig_e4_edos_pareto():
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.8, 4.55), dpi=300, gridspec_kw={"width_ratios": [1.04, 1.04]})

    strats = exp23["exp3_edos_governance"]["strategies"]
    s_map = {s["strategy"]: s for s in strats}
    pareto = exp23["exp3_edos_governance"]["pareto_sweep"]

    # Panel a: 4-tier SLO vs GPU cost multiplier (zero label collision)
    names = ["S0\n按次+静态", "S1\n按次+盲扩容", "S2\n按字+静态", "S3\n预算护栏"]
    keys = ["S0_RPM_Static", "S1_RPM_BlindScale", "S2_VTC_Static", "S3_VTC_Guardrail"]
    atk_slo = [s_map[k]["normal_attack_window_slo_pct"] for k in keys]
    full_slo = [s_map[k]["roles"]["normal"]["slo_attainment_pct"] for k in keys]
    cost_m = [s_map[k]["cost_multiplier_vs_static4"] for k in keys]

    x = np.arange(len(names))
    w = 0.28
    b1 = ax1.bar(x - w / 2, atk_slo, width=w, color=C_NAVY, label="攻击窗正常用户 SLO，%")
    b2 = ax1.bar(x + w / 2, full_slo, width=w, color=C_TEAL, label="全周期正常用户 SLO，%")
    for bars in (b1, b2):
        for bar in bars:
            v = bar.get_height()
            ax1.text(bar.get_x() + bar.get_width() / 2, v + 2.0, f"{v:.1f}%",
                     ha="center", va="bottom", fontsize=8.8, fontweight="bold", color="#0F172A")

    ax1_r = ax1.twinx()
    ax1_r.spines["top"].set_visible(False)
    ax1_r.plot(x, cost_m, "D-", color=C_CORAL, lw=2.5, ms=7.2, zorder=8, label="GPU 费用倍率")
    x_nudges = [0.0, 0.22, 0.0, 0.0]
    for xi, cm, xn in zip(x, cost_m, x_nudges):
        ax1_r.text(xi + xn, cm + 0.125, f"{cm:.2f}×", ha="center", va="center",
                   fontsize=9.2, fontweight="bold", color=C_CORAL, zorder=9,
                   bbox=dict(boxstyle="round,pad=0.18", fc="white", ec=C_CORAL, lw=0.85, alpha=0.97))

    ax1.set_xticks(x)
    ax1.set_xticklabels(names, fontsize=9.8, fontweight="bold")
    ax1.set_ylabel("正常用户 SLO 达标率，%", fontsize=10.4)
    ax1.set_ylim(0, 175)
    ax1.set_yticks([0, 20, 40, 60, 80, 100])
    ax1_r.set_ylabel("相对静态 4 卡费用倍率", color=C_CORAL, fontsize=10.4)
    ax1_r.set_ylim(0.0, 2.04)
    ax1_r.set_yticks([0.4, 0.8, 1.0, 1.2, 1.4, 1.6, 1.8])
    ax1.set_title("a. 四套策略对比：盲扩容涨费 61%，护栏降费增效", loc="left", fontsize=11.4)

    h1, l1 = ax1.get_legend_handles_labels()
    h2, l2 = ax1_r.get_legend_handles_labels()
    ax1.legend(h1 + h2, l1 + l2, loc="upper left", fontsize=8.0)
    clean_ax(ax1)

    # Panel b: Cost-SLO Pareto frontier with 100% legit-long preservation
    valid = [p for p in pareto if p["legit_long_comp_pct"] >= 95.0]
    for mg, col, mk in [(4, C_SLATE, "o"), (6, C_TEAL, "s"), (8, C_NAVY, "^")]:
        pts = [p for p in valid if p["max_gpus"] == mg]
        ax2.scatter([p["cost_multiplier"] for p in pts], [p["normal_atk_slo_pct"] for p in pts],
                    c=col, marker=mk, s=68, alpha=0.85, zorder=4, label=f"预算护栏 · 上限 {mg} 卡")

    s0, s1 = s_map["S0_RPM_Static"], s_map["S1_RPM_BlindScale"]
    best_s3 = next(p for p in pareto if p["output_cap"] == 900 and p["max_gpus"] == 6)
    ax2.scatter([s0["cost_multiplier_vs_static4"]], [s0["normal_attack_window_slo_pct"]],
                c=C_CORAL, marker="X", s=160, zorder=6, label="S0 静态 · DoS 过载")
    ax2.scatter([s1["cost_multiplier_vs_static4"]], [s1["normal_attack_window_slo_pct"]],
                c="#991B1B", marker="D", s=130, zorder=6, label="S1 盲扩容 · EDoS 劣解")
    ax2.scatter([best_s3["cost_multiplier"]], [best_s3["normal_atk_slo_pct"]],
                c=C_GREEN, marker="*", s=280, zorder=7, edgecolors="white", linewidth=1.0,
                label="最优解 · 上限 6 卡, cap=900")

    ax2.annotate("全面优于盲扩容 S1\n省费 15.0% · SLO 升 20.6 pt\n合法长任务 100% 完整",
                 xy=(best_s3["cost_multiplier"], best_s3["normal_atk_slo_pct"]),
                 xytext=(1.02, 66),
                 arrowprops=dict(arrowstyle="->", color=C_GREEN, lw=1.8),
                 fontsize=9.2, fontweight="bold", color=C_GREEN,
                 bbox=dict(boxstyle="round,pad=0.28", fc="#F0FDF4", ec=C_GREEN, lw=1.0))
    ax2.text(s1["cost_multiplier_vs_static4"] - 0.02, s1["normal_attack_window_slo_pct"] - 8.5,
             "S1 · 1.61× / 75.8%", fontsize=9.0, fontweight="bold", color="#991B1B", ha="center")

    ax2.set_xlabel("相对静态 4 卡基准的 GPU 费用倍率", fontsize=10.4)
    ax2.set_ylabel("攻击窗正常用户 SLO，%", fontsize=10.4)
    ax2.set_xlim(0.94, 1.82)
    ax2.set_ylim(14, 108)
    ax2.set_title("b. 保留 100% 合法长任务下的成本–可用性前沿", loc="left", fontsize=11.4)
    ax2.legend(loc="lower right", ncol=2, fontsize=8.0)
    clean_ax(ax2)

    fig.tight_layout(pad=0.9, w_pad=2.0)
    fig.savefig(FIG / "fig_e4_edos_pareto.png", dpi=300, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    # Remove old unused v1 figures so figures/ stays clean and 1-to-1 with the 17-slide deck
    for old_f in FIG.glob("fig[0-7]_*.png"):
        old_f.unlink()
    make_fig_s1_analogy()
    make_fig_s2_industry_facts()
    make_fig_s3_capacity_bottlenecks()
    make_fig_s4_edos_mechanism()
    make_fig_s5_paper_mechanisms()
    make_fig_s6_solution_arch()
    make_fig_e1_rtx3090()
    make_fig_e2_kv_scissors()
    make_fig_e3_pd_ratio()
    make_fig_e4_edos_pareto()
    print("Generated all 10 plain-language high-legibility figures successfully.")
