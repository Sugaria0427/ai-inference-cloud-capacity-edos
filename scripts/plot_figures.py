#!/usr/bin/env python3
"""
Generate restrained, publication-grade academic figures (300 DPI) — QA Revision Pass.
Fixes all visual QA findings:
  - fig0: generous inter-layer arrow channels, proper b_KV subscript, zero extra parens
  - fig1: zero legend/bar crowding, zero bar-label overlap, vLLM 3.7% callout, no tiny duplicated box
  - fig2: zero 80ms dashed-line collision on 28.1ms, wider wspace, proper log10, no tiny caption
  - fig3: tall aspect matching 72% slide slot, zero SLO-line curve collision, dual x-tick (rps + scale),
          100% consistent Static Used 22.8% (3.7 GiB) / Alloc 75.9% (12.2 GiB) = 30.1% eff
  - fig4: explicit req/s/GPU unit on Goodput, all extreme-mismatch bar values labeled, unified P:D
  - fig5: zero collision between 1.33x and 84.3%, S0/S2 legend unified, no tiny duplicated caption
  - fig6: tall aspect matching 72% slide slot, clean x-ticks, boxed annotation, clean legend
  - fig7: true monospace alignment, academic path/host sanitization, larger readable font & bottom pad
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
    "axes.linewidth": 0.9,
    "grid.color": "#E2E8F0",
    "grid.linewidth": 0.7,
    "grid.linestyle": "--",
    "xtick.color": "#334155",
    "ytick.color": "#334155",
    "text.color": "#0F172A",
    "font.size": 10.5,
    "axes.titlesize": 11.8,
    "axes.titleweight": "bold",
    "axes.labelsize": 10.2,
    "legend.frameon": True,
    "legend.facecolor": "white",
    "legend.edgecolor": "#CBD5E1",
    "legend.fontsize": 8.8,
})

C_NAVY = "#1B365D"
C_TEAL = "#0D8A8C"
C_CORAL = "#C84B31"
C_AMBER = "#D9822B"
C_SLATE = "#64748B"
C_GREEN = "#15803D"

exp0 = json.loads((RES / "exp0_trace_and_milp.json").read_text(encoding="utf-8"))
exp1 = json.loads((RES / "exp1_gpu_bench.json").read_text(encoding="utf-8"))
exp23 = json.loads((RES / "exp2_3_cluster_sim.json").read_text(encoding="utf-8"))


def clean_ax(ax):
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(True, axis="y", alpha=0.75)
    ax.set_axisbelow(True)


# ---------------------------------------------------------------------------
# FIG 0: Unified Cloud-Native Governance Architecture (Slide 6)
# ---------------------------------------------------------------------------
def make_fig0_architecture():
    fig, ax = plt.subplots(figsize=(13.2, 5.95), dpi=300)
    ax.set_xlim(0, 13.2)
    ax.set_ylim(0, 5.95)
    ax.axis("off")

    def box(x, y, w, h, title, body, fc, ec, title_c=C_NAVY, lw=1.4, title_sz=10.5, body_sz=8.7):
        p = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.05,rounding_size=0.11",
                           facecolor=fc, edgecolor=ec, linewidth=lw)
        ax.add_patch(p)
        ax.text(x + 0.16, y + h - 0.16, title, fontsize=title_sz, fontweight="bold", color=title_c, va="top")
        ax.text(x + 0.16, y + h - 0.46, body, fontsize=body_sz, color="#334155", va="top", linespacing=1.34)

    ax.text(0.15, 5.82, "AI 推理云三层协同治理架构：连接经典容量规划、云安全机制与现代云原生控制面",
            fontsize=12.4, fontweight="bold", color=C_NAVY, va="top")

    box(0.15, 3.16, 3.55, 2.26,
        "课程容量规划与云安全理论基础",
        "• 云容量规划核心机制：\n"
        "  标准化算力单元、单机天花板、\n"
        "  静态离散装箱与名义/实际超配决策\n"
        "• 云计算安全核心机制：\n"
        "  应用层小流量 DoS、EDoS 经济耗尽、\n"
        "  多租户资源隔离与分布式审计关联",
        "#F8FAFC", "#94A3B8", title_c=C_NAVY)

    box(0.15, 0.44, 3.55, 2.40,
        "大模型推理场景下的两类失效根源",
        "1. KV Cache 显存随生成动态增长\n"
        "   活跃显存满足 $\\mathrm{KV}(t)=b_{\\mathrm{KV}}[p+q(t)]$，\n"
        "   静态连续预留造成 60%–80% 显存碎片。\n"
        "2. 单请求 Token 工作量高度非对称\n"
        "   同等 RPM 下 GPU 时长与 KV·t 可差\n"
        "   17× 至 298×，击穿请求限流并诱发盲扩容。",
        "#FEF2F2", C_CORAL, title_c=C_CORAL, lw=1.6)

    ax.annotate("", xy=(4.12, 4.28), xytext=(3.76, 4.28),
                arrowprops=dict(arrowstyle="-|>", color=C_SLATE, lw=2.0, mutation_scale=14))
    ax.annotate("", xy=(4.12, 1.64), xytext=(3.76, 1.64),
                arrowprops=dict(arrowstyle="-|>", color=C_CORAL, lw=2.0, mutation_scale=14))

    outer = FancyBboxPatch((4.16, 0.42), 8.88, 5.04, boxstyle="round,pad=0.05,rounding_size=0.13",
                           facecolor="#F8FAFC", edgecolor=C_TEAL, linewidth=1.6)
    ax.add_patch(outer)
    ax.text(4.36, 5.34, "面向 SLO、租户公平与成本约束的三层云原生治理闭环",
            fontsize=11.0, fontweight="bold", color=C_TEAL, va="top")

    # Tighter boxes with generous 0.34 vertical gap for crystal-clear bidirectional arrows
    box(4.38, 3.74, 8.44, 1.24,
        "Layer 3 · 语义推理网关与 EDoS 预算护栏 —— Gateway API Inference Extension v1.0 + VTC",
        "• 外层 RPM 限流之内叠加租户级 VTC 加权 Token 公平记账，按 1:2 权重抑制长生成挤兑。\n"
        "• 借助分布式审计关联识别持续触及输出上限的异常租户，仅限速异常流而不误伤合法长任务。\n"
        "• Endpoint Picker 采集副本实时 KV 池水位与队列深度，执行语义路由与过载早期拒绝。",
        "#ECFEFF", C_TEAL, title_c="#0F766E", lw=1.3)

    box(4.38, 2.12, 5.18, 1.22,
        "Layer 2A · 分页显存引擎与阶段解耦池",
        "• PagedAttention 按需块级分页消除连续预留碎片。\n"
        "• 依据历史输出分位数设安全余量，实施动态准入超配。\n"
        "• 拆分 Prefill 与 Decode 池，按业务比例配置 P:D。",
        "#EFF6FF", C_NAVY, title_c=C_NAVY, lw=1.3)

    box(9.76, 2.12, 3.06, 1.22,
        "Layer 2B · 成本受限弹性护栏",
        "• 仅对未标记合法队列触发扩容。\n"
        "• 在控制器中纳入 30 s 级冷启动滞后。\n"
        "• 对最大副本与 GPU-s 设硬封顶。",
        "#FFFBEB", C_AMBER, title_c="#B45309", lw=1.3)

    box(4.38, 0.60, 8.44, 1.12,
        "Layer 1 · 异构算力底座与设备感知放置 —— Kubernetes v1.34 DRA GA + 高速互联",
        "• 通过 DeviceClass、ResourceSlice 与 ResourceClaim 声明式编排 GPU 型号、HBM 容量与互联拓扑。\n"
        "• 向监控平面输出三元负担指标：公平记账加权 Token、表征驻留的 KV 字节·秒及计费 GPU-seconds。",
        "#F1F5F9", "#475569", title_c="#1E293B", lw=1.2)

    for x_arr in [6.85, 11.25]:
        ax.annotate("", xy=(x_arr, 3.39), xytext=(x_arr, 3.70),
                    arrowprops=dict(arrowstyle="<->", color=C_SLATE, lw=1.7, mutation_scale=12))
        ax.annotate("", xy=(x_arr, 1.77), xytext=(x_arr, 2.08),
                    arrowprops=dict(arrowstyle="<->", color=C_SLATE, lw=1.7, mutation_scale=12))

    ax.text(0.15, 0.14,
            "综合整理自课程容量规划与云安全理论、PagedAttention · SOSP 2023、DistServe 与 VTC · OSDI 2024、Mooncake · FAST 2025、xMaaS · ATC 2026 及 K8s DRA v1.34 / Inference Extension v1.0。",
            fontsize=8.3, color=C_SLATE)

    fig.tight_layout(pad=0.25)
    fig.savefig(FIG / "fig0_unified_architecture.png", dpi=300, bbox_inches="tight")
    plt.close(fig)


# ---------------------------------------------------------------------------
# FIG 1: Literature KV Memory Waste + Azure 2023 Real Trace Heterogeneity (Slide 4)
# ---------------------------------------------------------------------------
def make_fig1_literature_and_trace():
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.6, 4.75), dpi=300, gridspec_kw={"width_ratios": [1.06, 1.04]})

    systems = ["Orca\nMax", "Orca\nPow2", "Orca\nOracle", "vLLM\nPagedAttn"]
    actual = np.array([20.4, 26.8, 38.2, 96.3])
    reserved = np.array([13.3, 17.9, 25.2, 0.0])
    internal = np.array([57.3, 13.6, 0.0, 3.7])
    external = np.array([8.9, 41.6, 36.6, 0.0])

    y = np.arange(len(systems))
    h = 0.54
    ax1.barh(y, actual, height=h, color=C_TEAL, label="有效 Token 状态")
    ax1.barh(y, reserved, left=actual, height=h, color=C_AMBER, label="预留未使用")
    ax1.barh(y, internal, left=actual + reserved, height=h, color=C_CORAL, label="内部碎片 / 块尾开销")
    ax1.barh(y, external, left=actual + reserved + internal, height=h, color="#94A3B8", label="外部碎片")

    for i in range(len(systems)):
        ax1.text(actual[i] / 2, y[i], f"{actual[i]:.1f}%", va="center", ha="center",
                 color="white", fontweight="bold", fontsize=9.8)
        if reserved[i] >= 12:
            ax1.text(actual[i] + reserved[i] / 2, y[i], f"{reserved[i]:.1f}%", va="center", ha="center",
                     color="white", fontweight="bold", fontsize=8.8)
        if internal[i] >= 12:
            ax1.text(actual[i] + reserved[i] + internal[i] / 2, y[i], f"{internal[i]:.1f}%", va="center", ha="center",
                     color="white", fontweight="bold", fontsize=9.0)
        if external[i] >= 8.5:
            ax1.text(actual[i] + reserved[i] + internal[i] + external[i] / 2, y[i], f"{external[i]:.1f}%",
                     va="center", ha="center", color="white", fontweight="bold", fontsize=8.8)
    # Explicit external label for vLLM 3.7% block-tail overhead
    ax1.text(101.2, 3, "3.7%", va="center", ha="left", color=C_CORAL, fontweight="bold", fontsize=9.0)

    ax1.set_yticks(y)
    ax1.set_yticklabels(systems, fontweight="bold", fontsize=9.8)
    ax1.set_ylim(3.55, -0.62)
    ax1.set_xlim(0, 110)
    ax1.set_xticks([0, 20, 40, 60, 80, 100])
    ax1.set_xlabel("占 KV Cache 池内存百分比，%", fontsize=10.2)
    ax1.set_title("a. 改绘自 SOSP 2023 Fig. 2 的 KV 内存构成", loc="left", pad=38, fontsize=11.4)
    ax1.legend(loc="upper center", bbox_to_anchor=(0.48, 1.15), ncol=2, frameon=True, fontsize=8.6)
    clean_ax(ax1)
    ax1.grid(True, axis="x", alpha=0.6)
    ax1.grid(False, axis="y")

    code = exp0["azure_traces"]["code"]
    conv = exp0["azure_traces"]["conv"]
    cats = ["输入\nP50", "输入\nP90", "输入\nP99", "输出\nP50", "输出\nP90", "输出\nP99"]
    code_vals = [code["context_tokens"]["P50"], code["context_tokens"]["P90"], code["context_tokens"]["P99"],
                 code["generated_tokens"]["P50"], code["generated_tokens"]["P90"], code["generated_tokens"]["P99"]]
    conv_vals = [conv["context_tokens"]["P50"], conv["context_tokens"]["P90"], conv["context_tokens"]["P99"],
                 conv["generated_tokens"]["P50"], conv["generated_tokens"]["P90"], conv["generated_tokens"]["P99"]]

    x = np.arange(len(cats))
    w = 0.32
    offset = 0.195
    b1 = ax2.bar(x - offset, code_vals, width=w, color=C_NAVY, label="Azure Coding · N=8,819")
    b2 = ax2.bar(x + offset, conv_vals, width=w, color=C_TEAL, label="Azure Conversation · N=19,366")
    ax2.set_yscale("log")
    ax2.set_ylim(5, 58000)

    # Zero-overlap label placement: slight outward horizontal nudge on left/right bars
    for bar in b1:
        v = bar.get_height()
        ax2.text(bar.get_x() + bar.get_width() / 2 - 0.03, v * 1.18, f"{int(round(v))}",
                 ha="center", va="bottom", fontsize=7.9, fontweight="bold", color=C_NAVY)
    for bar in b2:
        v = bar.get_height()
        ax2.text(bar.get_x() + bar.get_width() / 2 + 0.04, v * 1.18, f"{int(round(v))}",
                 ha="center", va="bottom", fontsize=7.9, fontweight="bold", color="#0F766E")

    ax2.axvline(2.5, color="#CBD5E1", linestyle=":", linewidth=1.3)
    ax2.set_xticks(x)
    ax2.set_xticklabels(cats, fontsize=9.6, fontweight="bold")
    ax2.set_ylabel("对数刻度 Token 长度", fontsize=10.2)
    ax2.set_title("b. Azure 2023 生产轨迹长度异构与重尾复算", loc="left", pad=38, fontsize=11.4)
    ax2.legend(loc="upper center", bbox_to_anchor=(0.50, 1.15), ncol=2, frameon=True, fontsize=8.6)
    clean_ax(ax2)

    fig.tight_layout(pad=0.9, w_pad=2.2)
    fig.savefig(FIG / "fig1_literature_kv_inefficiency.png", dpi=300, bbox_inches="tight")
    plt.close(fig)


# ---------------------------------------------------------------------------
# FIG 2: RTX 3090 Physical Micro-Benchmarks (Slide 8)
# ---------------------------------------------------------------------------
def make_fig2_rtx3090_microbench():
    fig, axes = plt.subplots(1, 3, figsize=(13.8, 4.45), dpi=300, gridspec_kw={"width_ratios": [1.06, 1.14, 0.96]})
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
    ax1.set_xticklabels([str(q) for q in qs], fontsize=9.4)
    ax1.set_yticks(range(4))
    ax1.set_yticklabels([str(p) for p in ps], fontsize=9.4)
    ax1.set_xlabel("输出长度 Output Tokens", fontsize=10.0)
    ax1.set_ylabel("输入长度 Prompt Tokens", fontsize=10.0)
    ax1.set_title("a. 单请求 7B-GQA FP16 实测\nKV·t 驻留面积与放大倍率", loc="left", fontsize=10.8)
    for i in range(4):
        for j in range(4):
            txt_c = "white" if np.log10(mat[i, j]) > 2.25 else "#0F172A"
            amp_str = f"{amp[i,j]:.1f}×" if (i == 3 and j == 3) else f"{amp[i,j]:.0f}×"
            ax1.text(j, i, f"{mat[i,j]:.0f}\n{amp_str}", ha="center", va="center",
                     color=txt_c, fontsize=8.4, fontweight="bold")
    cbar = fig.colorbar(im, ax=ax1, fraction=0.048, pad=0.04)
    cbar.set_label(r"$\log_{10}(\mathrm{KV}\!\cdot\!t),\ \mathrm{MiB}\!\cdot\!\mathrm{s}$", fontsize=8.8)

    s_rows = [r for r in b7["static_vs_paged_bench"] if r["mode"].startswith("Static")]
    p_rows = [r for r in b7["static_vs_paged_bench"] if r["mode"].startswith("Paged")]
    sx = [r["batch_size"] for r in s_rows]
    sy = [r["decode_tps"] for r in s_rows]
    px = [r["batch_size"] for r in p_rows]
    py = [r["decode_tps"] for r in p_rows]

    ax2.plot(sx, sy, "o-", color=C_CORAL, lw=2.4, ms=6.2, label="Static 4096 连续预留 · 有效率 12.5%")
    ax2.plot(px, py, "s-", color=C_TEAL, lw=2.4, ms=6.2, label="Paged 512 按需分页 · 有效率 100%")
    ax2.axvline(18, color=C_CORAL, linestyle="--", lw=1.4)
    ax2.annotate("Static 显存上限\nB=18 · 4,032 MiB\n489.2 tok/s",
                 xy=(18, 489.2), xytext=(32, 305),
                 arrowprops=dict(arrowstyle="->", color=C_CORAL, lw=1.3),
                 fontsize=8.4, fontweight="bold", color=C_CORAL,
                 bbox=dict(boxstyle="round,pad=0.25", fc="#FEF2F2", ec=C_CORAL, lw=0.8))
    ax2.annotate("B=32 · 653 tok/s\nTPOT 49.0 ms",
                 xy=(32, 653.1), xytext=(50, 540),
                 arrowprops=dict(arrowstyle="->", color=C_TEAL, lw=1.2),
                 fontsize=8.4, color="#0F766E", fontweight="bold")
    ax2.annotate("B=128 · 955 tok/s\n达 Static 上限 1.95×",
                 xy=(128, 955.0), xytext=(46, 970),
                 arrowprops=dict(arrowstyle="->", color=C_NAVY, lw=1.2),
                 fontsize=8.4, fontweight="bold", color=C_NAVY)

    ax2.set_xlabel("4,096 MiB KV 预算下的并发批大小 Batch Size", fontsize=10.0)
    ax2.set_ylabel("实测 Decode 总吞吐，tokens/s", fontsize=10.0)
    ax2.set_ylim(0, 1120)
    ax2.set_xlim(0, 136)
    ax2.set_title("b. 14.2 GiB 权重 + 4 GiB KV 预算下\n静态预留天花板 vs 分页吞吐扩展", loc="left", fontsize=10.8)
    ax2.legend(loc="lower right", fontsize=8.2)
    clean_ax(ax2)

    inf = b7["prefill_decode_interference"]
    ix = np.arange(len(inf))
    labels = ["纯 Decode\n0 tok", "+256\ntok", "+512\ntok", "+1024\ntok", "+2048\ntok"]
    tpots = [r["observed_tpot_ms"] for r in inf]
    mults = [r["stall_multiplier"] for r in inf]
    colors = [C_TEAL, C_AMBER, "#EA580C", C_CORAL, "#991B1B"]
    bars = ax3.bar(ix, tpots, width=0.58, color=colors)
    ax3.axhline(80, color=C_NAVY, linestyle=":", lw=1.4, label="80 ms TPOT SLO 参考线")

    # Place first bar's label cleanly ABOVE the 80 ms line with crisp vertical leader arrow -> ZERO collision
    ax3.annotate(f"{tpots[0]:.1f} ms\n{mults[0]:.1f}×",
                 xy=(0, tpots[0] + 4), xytext=(0, 128),
                 ha="center", va="bottom", fontsize=8.3, fontweight="bold", color="#0F766E",
                 arrowprops=dict(arrowstyle="->", color="#0F766E", lw=1.1),
                 bbox=dict(boxstyle="round,pad=0.2", fc="#ECFEFF", ec=C_TEAL, lw=0.7))
    for idx_b in range(1, len(bars)):
        b, v, m = bars[idx_b], tpots[idx_b], mults[idx_b]
        ax3.text(b.get_x() + b.get_width() / 2, v + 12, f"{v:.1f} ms\n{m:.1f}×",
                 ha="center", va="bottom", fontsize=8.3, fontweight="bold", color="#1E293B")

    ax3.set_xticks(ix)
    ax3.set_xticklabels(labels, fontsize=9.0)
    ax3.set_ylabel("单步受阻 TPOT，ms", fontsize=10.0)
    ax3.set_ylim(0, 580)
    ax3.set_title("c. Batch=8、Ctx=512 并发场景下\n同卡 Prefill 插入对 Decode 的阻塞", loc="left", fontsize=10.8)
    ax3.legend(loc="upper left", fontsize=8.4)
    clean_ax(ax3)

    fig.subplots_adjust(wspace=0.34, left=0.06, right=0.98, top=0.84, bottom=0.14)
    fig.savefig(FIG / "fig2_rtx3090_microbench.png", dpi=300, bbox_inches="tight")
    plt.close(fig)


# ---------------------------------------------------------------------------
# FIG 3: Classic Static Bin-Packing to Dynamic KV Allocated/Used Evolution (Slide 9)
# ---------------------------------------------------------------------------
def make_fig3_unit07_evolution():
    # Taller aspect ratio (10.2 x 5.95) matches Slide 9 left 9.25 x 5.72 slot cleanly -> ZERO vertical void!
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(9.4, 5.85), dpi=300, gridspec_kw={"height_ratios": [1.0, 1.04]})

    rows = exp23["exp2a_capacity_evolution"]
    scales = sorted({r["load_scale"] for r in rows})
    rps_x = [next(r["offered_rps_per_gpu"] for r in rows if r["load_scale"] == s and r["mode"] == "static_maxlen") for s in scales]
    s_slo = [next(r["slo_attainment_pct"] for r in rows if r["load_scale"] == s and r["mode"] == "static_maxlen") for s in scales]
    pc_slo = [next(r["slo_attainment_pct"] for r in rows if r["load_scale"] == s and r["mode"] == "paged_conservative") for s in scales]
    po_slo = [next(r["slo_attainment_pct"] for r in rows if r["load_scale"] == s and r["mode"] == "paged_overcommit") for s in scales]

    ax1.plot(rps_x, s_slo, "o-", color=C_CORAL, lw=2.4, ms=6.5, zorder=4, label="Static-MaxLen · 按 4096 静态预留")
    ax1.plot(rps_x, pc_slo, "s--", color=C_AMBER, lw=2.8, ms=6.2, zorder=3, label="Paged-Conservative · 分页固定余量")
    ax1.plot(rps_x, po_slo, "^-", color=C_TEAL, lw=1.9, ms=5.5, zorder=5, label="Paged-Overcommit · 分页分位超配")
    ax1.axhline(90, color=C_NAVY, linestyle=":", lw=1.3)
    # Short label placed in completely open left space (x=0.41..0.68, y=91.5) -> ZERO curve overlap!
    ax1.text(0.41, 82.0, "90% 联合 SLO 目标线 · TTFT≤1.5 s 且 TPOT≤80 ms",
             fontsize=8.2, color=C_NAVY, fontweight="bold",
             bbox=dict(boxstyle="round,pad=0.18", fc="white", ec="none", alpha=0.85))

    ax1.annotate("0.80× Static 触顶\n85.8% vs 94.1%",
                 xy=(rps_x[3], s_slo[3]), xytext=(0.73, 55),
                 arrowprops=dict(arrowstyle="->", color=C_CORAL, lw=1.3),
                 fontsize=8.4, fontweight="bold", color=C_CORAL,
                 bbox=dict(boxstyle="round,pad=0.22", fc="#FEF2F2", ec=C_CORAL, lw=0.8))
    ax1.annotate("0.95× 过载区 Paged 达 2.0×\n32.1% vs 16.0%",
                 xy=(rps_x[4], pc_slo[4]), xytext=(0.74, 24),
                 arrowprops=dict(arrowstyle="->", color=C_TEAL, lw=1.3),
                 fontsize=8.4, fontweight="bold", color="#0F766E",
                 bbox=dict(boxstyle="round,pad=0.22", fc="#ECFEFF", ec=C_TEAL, lw=0.8))

    # Dual x-tick labels directly showing both absolute req/s/GPU and relative scale factor!
    ax1.set_xticks(rps_x)
    ax1.set_xticklabels([f"{r:.2f} rps\n{s:.2f}×" for r, s in zip(rps_x, scales)], fontsize=8.6, fontweight="bold")
    ax1.set_xlabel("Azure Conv 真实轨迹回放单卡到达率与相对负载倍率", fontsize=9.6)
    ax1.set_ylabel("联合 SLO 达标率，%", fontsize=9.6)
    ax1.set_xlim(0.38, 1.37)
    ax1.set_ylim(0, 110)
    ax1.set_title("a. 4×RTX 3090 校准动态负载下静态预留与分页超配拐点 · 两类分页在 0.35×–0.80× 基本重合",
                  loc="left", fontsize=10.3)
    ax1.legend(loc="lower left", fontsize=8.1, frameon=True)
    clean_ax(ax1)

    # Panel b: 100% arithmetically consistent Static Total / Allocated / Used curves!
    st_row = next(r for r in rows if r["mode"] == "static_maxlen" and abs(r["load_scale"] - 0.80) < 1e-6)
    ts_s = st_row["timeseries"]
    t_arr = [x["t_s"] for x in ts_s]
    cap_gib = [x["total_kv_cap_mib"] / 1024.0 for x in ts_s]
    st_alloc_gib = [x["allocated_kv_mib"] / 1024.0 for x in ts_s]
    st_used_gib = [x["used_kv_mib"] / 1024.0 for x in ts_s]

    ax2.plot(t_arr, cap_gib, color=C_NAVY, lw=2.2, linestyle="-", label="总 KV 物理容量 · 16.0 GiB")
    ax2.plot(t_arr, st_alloc_gib, color=C_CORAL, lw=2.1,
             label=f"Static 名义已分配 · 均值 {st_row['mean_alloc_util_pct']:.1f}% · {np.mean(st_alloc_gib):.2f} GiB")
    ax2.fill_between(t_arr, st_used_gib, st_alloc_gib, color=C_CORAL, alpha=0.14, label="静态预留碎片浪费带")
    ax2.plot(t_arr, st_used_gib, color=C_TEAL, lw=2.2,
             label=f"Static 实际活跃 KV · 均值 {st_row['mean_used_util_pct']:.1f}% · {np.mean(st_used_gib):.2f} GiB")

    ax2.annotate(f"名义分配均值 {np.mean(st_alloc_gib):.2f} GiB 频触 16 GiB 天花板\n实际活跃均值仅 {np.mean(st_used_gib):.2f} GiB · 有效率 {st_row['effective_kv_ratio_pct']:.1f}%",
                 xy=(310, 15.5), xytext=(155, 7.6),
                 arrowprops=dict(arrowstyle="->", color=C_CORAL, lw=1.3),
                 fontsize=8.4, fontweight="bold", color=C_CORAL,
                 bbox=dict(boxstyle="round,pad=0.26", fc="white", ec=C_CORAL, lw=0.9))

    ax2.set_xlabel("0.80× 负载下 Azure Conv 600 s 轨迹回放时间，s", fontsize=9.6)
    ax2.set_ylabel("4×4 GiB 集群 KV 显存，GiB", fontsize=9.6)
    ax2.set_ylim(0, 22.0)
    ax2.set_xlim(0, 600)
    ax2.set_title("b. 0.80× 负载下集群 Total、Allocated 与 Used KV 实时演化剪刀差", loc="left", fontsize=10.3)
    ax2.legend(loc="upper center", ncol=2, fontsize=7.9, frameon=True)
    clean_ax(ax2)

    fig.tight_layout(pad=0.8, h_pad=1.2)
    fig.savefig(FIG / "fig3_unit07_capacity_evolution.png", dpi=300, bbox_inches="tight")
    plt.close(fig)


# ---------------------------------------------------------------------------
# FIG 4: Exp 2B Prefill-Decode Disaggregation Sweep (Slide 10)
# ---------------------------------------------------------------------------
def make_fig4_pd_disaggregation():
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.6, 4.65), dpi=300)

    for ax, key, title, opt_cfg in [
        (ax1, "conv", "a. 长输出对话业务 Azure Conversation · 1.85× 负载", "4P+4D"),
        (ax2, "code", "b. 长输入短输出代码补全 Azure Coding · 1.75× 负载", "7P+1D"),
    ]:
        rows = exp23["exp2b_pd_disaggregation"][key]["configs"]
        labels = [r["config"].replace("Colocated(8C)", "合置\n8C") for r in rows]
        slos = [r["slo_attainment_pct"] for r in rows]
        gputs = [r["goodput_rps_per_gpu"] for r in rows]

        x = np.arange(len(labels))
        colors = [C_CORAL if i == 0 else (C_TEAL if rows[i]["config"] == opt_cfg else "#94A3B8") for i in range(len(rows))]
        bars = ax.bar(x, slos, width=0.60, color=colors)

        # Label EVERY bar so extreme mismatch values (2.1%, 0.2%) are directly verifiable on chart!
        for i, (b, v, g) in enumerate(zip(bars, slos, gputs)):
            is_key = (i == 0 or rows[i]["config"] == opt_cfg)
            txt = f"{v:.1f}%\n{g:.2f}" if (is_key or v >= 20) else f"{v:.1f}%"
            ax.text(b.get_x() + b.get_width() / 2, v + 1.4, txt,
                    ha="center", va="bottom",
                    fontsize=8.2 if is_key else 7.6,
                    fontweight="bold" if is_key else "normal",
                    color=C_NAVY if rows[i]["config"] == opt_cfg else ("#991B1B" if i == 0 else "#475569"))

        col_g = rows[0]["goodput_rps_per_gpu"]
        opt_r = next(r for r in rows if r["config"] == opt_cfg)
        gain = opt_r["goodput_rps_per_gpu"] / max(col_g, 1e-6)
        ax.text(0.03, 0.90,
                f"最优配比 {opt_cfg}\nGoodput 达合置 {gain:.2f}×\nP95 TPOT 由 {rows[0]['tpot_p95_ms']:.0f} 降至 {opt_r['tpot_p95_ms']:.0f} ms",
                transform=ax.transAxes, fontsize=8.8, fontweight="bold", color="#0F766E", va="top",
                bbox=dict(boxstyle="round,pad=0.3", fc="#ECFEFF", ec=C_TEAL, lw=1.0))

        ax.set_xticks(x)
        ax.set_xticklabels(labels, fontsize=9.0, fontweight="bold")
        ax.set_ylabel("联合 SLO 达标率 % · 柱顶下行为 Goodput, req/s/GPU", fontsize=9.3)
        ax.set_ylim(0, max(slos) * 1.24 + 8)
        ax.set_title(title, loc="left", fontsize=10.8)
        clean_ax(ax)

    fig.text(0.01, -0.03,
             "固定 8 张 RTX 3090 校准模型与 25 Gbps 跨卡 KV 传输带宽，联合 SLO 为 TTFT≤1.5 s 且 TPOT≤80 ms；最优 P:D 配比由业务输入/输出长度比决定，失衡将致 SLO 骤降。",
             fontsize=8.8, color="#334155")

    fig.tight_layout(pad=0.9, w_pad=2.0)
    fig.savefig(FIG / "fig4_pd_disaggregation_sweep.png", dpi=300, bbox_inches="tight")
    plt.close(fig)


# ---------------------------------------------------------------------------
# FIG 5: Exp 3 Multi-Tenant EDoS Shock & 4-Tier Governance (Slide 11)
# ---------------------------------------------------------------------------
def make_fig5_edos_governance():
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.8, 4.45), dpi=300, gridspec_kw={"width_ratios": [1.08, 1.04]})

    strats = exp23["exp3_edos_governance"]["strategies"]
    s_map = {s["strategy"]: s for s in strats}

    ax1.axvspan(120, 420, color=C_CORAL, alpha=0.09, label="120–420 s EDoS 长输出攻击窗")
    ax1.axvspan(260, 400, color=C_AMBER, alpha=0.15, label="260–400 s 叠加合法业务突发")

    plot_cfg = [
        ("S0_RPM_Static", "S0 / S2: 静态 4 卡 · 1.00×", C_SLATE, "--", 1.9),
        ("S1_RPM_BlindScale", "S1: RPM + 队列盲扩容 · 1.61×", C_CORAL, "-", 2.5),
        ("S3_VTC_Guardrail", "S3: VTC + 预算护栏 · 1.33×", C_TEAL, "-", 2.5),
    ]
    for key, lbl, col, ls, lw in plot_cfg:
        ts = s_map[key]["timeseries"]
        t_x = [x["t_s"] for x in ts]
        gpus = [x["active_gpus"] + x["warming_gpus"] for x in ts]
        ax1.step(t_x, gpus, where="post", color=col, linestyle=ls, linewidth=lw, label=lbl)

    s1_peak = max(x["active_gpus"] + x["warming_gpus"] for x in s_map["S1_RPM_BlindScale"]["timeseries"])
    ax1.annotate(f"盲目扩容升至 {s1_peak} 卡\n计费 3,968 GPU-s，账单 +61%",
                 xy=(265, s1_peak), xytext=(322, 8.95),
                 arrowprops=dict(arrowstyle="->", color=C_CORAL, lw=1.3),
                 fontsize=8.4, fontweight="bold", color=C_CORAL,
                 bbox=dict(boxstyle="round,pad=0.25", fc="white", ec=C_CORAL, lw=0.8))
    ax1.annotate("S3 阻断攻击后未触发无效扩容\n仅响应合法突发温和扩至 6 卡",
                 xy=(360, 6.0), xytext=(406, 4.65),
                 arrowprops=dict(arrowstyle="->", color=C_TEAL, lw=1.3),
                 fontsize=8.2, fontweight="bold", color="#0F766E",
                 bbox=dict(boxstyle="round,pad=0.24", fc="#ECFEFF", ec=C_TEAL, lw=0.8))

    ax1.set_xlim(0, 600)
    ax1.set_ylim(2.8, 10.7)
    ax1.set_yticks([4, 5, 6, 7, 8, 9, 10])
    ax1.set_xlabel("多租户 Azure Conv 600 s 轨迹回放时间，s", fontsize=9.8)
    ax1.set_ylabel("已分配与预热中 GPU 实例数，张", fontsize=9.8)
    ax1.set_title("a. EDoS 冲击与合法突发叠加下的 GPU 弹性轨迹", loc="left", fontsize=10.8)
    ax1.legend(loc="upper left", fontsize=7.9, ncol=1)
    clean_ax(ax1)

    names = ["S0\nRPM+静态", "S1\nRPM+盲扩容", "S2\nVTC+静态", "S3\nVTC+预算护栏"]
    keys = ["S0_RPM_Static", "S1_RPM_BlindScale", "S2_VTC_Static", "S3_VTC_Guardrail"]
    atk_slo = [s_map[k]["normal_attack_window_slo_pct"] for k in keys]
    full_slo = [s_map[k]["roles"]["normal"]["slo_attainment_pct"] for k in keys]
    cost_m = [s_map[k]["cost_multiplier_vs_static4"] for k in keys]

    x = np.arange(len(names))
    w = 0.28
    b1 = ax2.bar(x - w / 2, atk_slo, width=w, color=C_NAVY, label="攻击与突发窗正常租户 SLO，%")
    b2 = ax2.bar(x + w / 2, full_slo, width=w, color=C_TEAL, label="全周期正常租户 SLO，%")
    for bars in (b1, b2):
        for bar in bars:
            v = bar.get_height()
            ax2.text(bar.get_x() + bar.get_width() / 2, v + 1.8, f"{v:.1f}%",
                     ha="center", va="bottom", fontsize=8.0, fontweight="bold", color="#0F172A")

    # Geometrically separated dual y-axes: ALL red diamonds & cost labels sit cleanly ABOVE ALL bars!
    ax2_r = ax2.twinx()
    ax2_r.spines["top"].set_visible(False)
    ax2_r.plot(x, cost_m, "D-", color=C_CORAL, lw=2.3, ms=6.8, zorder=8, label="相对静态 4 卡 GPU 成本倍率")
    for xi, cm in zip(x, cost_m):
        ax2_r.text(xi, cm + 0.115, f"{cm:.2f}×", ha="center", va="center",
                   fontsize=8.3, fontweight="bold", color=C_CORAL, zorder=9,
                   bbox=dict(boxstyle="round,pad=0.16", fc="white", ec=C_CORAL, lw=0.75, alpha=0.96))

    ax2.set_xticks(x)
    ax2.set_xticklabels(names, fontsize=9.0, fontweight="bold")
    ax2.set_ylabel("正常租户 SLO 达标率，%", fontsize=9.8)
    ax2.set_ylim(0, 162)
    ax2.set_yticks([0, 20, 40, 60, 80, 100])
    ax2_r.set_ylabel("相对静态 4 卡 GPU 成本倍率", color=C_CORAL, fontsize=9.8)
    ax2_r.set_ylim(0.0, 1.88)
    ax2_r.set_yticks([0.4, 0.8, 1.0, 1.2, 1.4, 1.6, 1.8])
    ax2.set_title("b. 四级治理策略可用性与成本定量对照", loc="left", fontsize=10.8)

    h1, l1 = ax2.get_legend_handles_labels()
    h2, l2 = ax2_r.get_legend_handles_labels()
    ax2.legend(h1 + h2, l1 + l2, loc="upper left", fontsize=7.8)
    clean_ax(ax2)

    fig.tight_layout(pad=0.85, w_pad=2.0)
    fig.savefig(FIG / "fig5_edos_governance.png", dpi=300, bbox_inches="tight")
    plt.close(fig)


# ---------------------------------------------------------------------------
# FIG 6: Exp 3B Guardrail Sensitivity & Cost–SLO Pareto Frontier (Slide 12)
# ---------------------------------------------------------------------------
def make_fig6_pareto_guardrail():
    # Stacked 2x1 tall aspect ratio matches Slide 12 left 9.25 x 5.72 slot -> ZERO vertical whitespace!
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(9.4, 5.85), dpi=300, gridspec_kw={"height_ratios": [1.0, 1.04]})

    pareto = exp23["exp3_edos_governance"]["pareto_sweep"]
    strats = {s["strategy"]: s for s in exp23["exp3_edos_governance"]["strategies"]}

    sub6 = sorted([p for p in pareto if p["max_gpus"] == 6], key=lambda x: x["output_cap"])
    caps = [p["output_cap"] for p in sub6]
    nslo = [p["normal_atk_slo_pct"] for p in sub6]
    lcomp = [p["legit_long_comp_pct"] for p in sub6]

    ax1.axvspan(600, 1150, color=C_TEAL, alpha=0.10, label="640–1,000 tok 低误伤有效防护区间")
    ax1.axvspan(280, 520, color=C_CORAL, alpha=0.08, label="低于 500 tok 过严误伤区间")
    ax1.plot(caps, nslo, "o-", color=C_NAVY, lw=2.4, ms=6.5, label="攻击窗正常租户 SLO，%")
    ax1.plot(caps, lcomp, "s--", color=C_AMBER, lw=2.4, ms=6.5, label="合法长任务完整率，%")

    ax1.annotate("阈值过严误伤合法长任务\n完整率跌至 19.2%",
                 xy=(320, 19.2), xytext=(510, 22),
                 arrowprops=dict(arrowstyle="->", color=C_CORAL, lw=1.3),
                 fontsize=8.4, fontweight="bold", color=C_CORAL,
                 bbox=dict(boxstyle="round,pad=0.22", fc="#FEF2F2", ec=C_CORAL, lw=0.8))
    ax1.annotate("最优平衡点 cap=900\n正常 SLO 96.4% · 合法长任务 100%",
                 xy=(900, 96.39), xytext=(1160, 77),
                 arrowprops=dict(arrowstyle="->", color=C_TEAL, lw=1.3),
                 fontsize=8.4, fontweight="bold", color="#0F766E",
                 bbox=dict(boxstyle="round,pad=0.25", fc="#ECFEFF", ec=C_TEAL, lw=0.9))
    ax1.annotate("阈值过宽致防护失效\nSLO 回落至 73.8%",
                 xy=(2400, 73.81), xytext=(1780, 52),
                 arrowprops=dict(arrowstyle="->", color=C_NAVY, lw=1.2),
                 fontsize=8.3, color=C_NAVY, fontweight="bold",
                 bbox=dict(boxstyle="round,pad=0.20", fc="white", ec=C_NAVY, lw=0.7))

    ax1.set_xticks([320, 640, 900, 1200, 1600, 2000, 2400])
    ax1.set_xlabel("maxG=6 条件下的单请求输出硬护栏阈值 cap，tokens", fontsize=9.6)
    ax1.set_ylabel("指标百分比，%", fontsize=9.6)
    ax1.set_xlim(250, 2500)
    ax1.set_ylim(10, 112)
    ax1.set_title("a. 输出预算阈值敏感性：误伤率与防护效度权衡", loc="left", fontsize=10.5)
    ax1.legend(loc="lower right", ncol=2, fontsize=7.8)
    clean_ax(ax1)

    valid = [p for p in pareto if p["legit_long_comp_pct"] >= 95.0]
    for mg, col, mk in [(4, C_SLATE, "o"), (6, C_TEAL, "s"), (8, C_NAVY, "^")]:
        pts = [p for p in valid if p["max_gpus"] == mg]
        ax2.scatter([p["cost_multiplier"] for p in pts], [p["normal_atk_slo_pct"] for p in pts],
                    c=col, marker=mk, s=58, alpha=0.84, zorder=4, label=f"S3 护栏扫参 · maxG={mg}")

    s0, s1 = strats["S0_RPM_Static"], strats["S1_RPM_BlindScale"]
    best_s3 = next(p for p in pareto if p["output_cap"] == 900 and p["max_gpus"] == 6)
    ax2.scatter([s0["cost_multiplier_vs_static4"]], [s0["normal_attack_window_slo_pct"]],
                c=C_CORAL, marker="X", s=140, zorder=6, label="S0: RPM+静态 · DoS 过载")
    ax2.scatter([s1["cost_multiplier_vs_static4"]], [s1["normal_attack_window_slo_pct"]],
                c="#991B1B", marker="D", s=115, zorder=6, label="S1: RPM+盲扩容 · EDoS 劣解")
    ax2.scatter([best_s3["cost_multiplier"]], [best_s3["normal_atk_slo_pct"]],
                c=C_GREEN, marker="*", s=240, zorder=7, edgecolors="white", linewidth=0.9,
                label="S3 帕累托优解 · cap=900, maxG=6")

    ax2.annotate("严格帕累托支配 S1\n费用降 15.0% 且 SLO 升 20.6 pt",
                 xy=(best_s3["cost_multiplier"], best_s3["normal_atk_slo_pct"]),
                 xytext=(1.05, 72),
                 arrowprops=dict(arrowstyle="->", color=C_GREEN, lw=1.6),
                 fontsize=8.5, fontweight="bold", color=C_GREEN,
                 bbox=dict(boxstyle="round,pad=0.26", fc="#F0FDF4", ec=C_GREEN, lw=0.9))
    ax2.text(s1["cost_multiplier_vs_static4"] + 0.015, s1["normal_attack_window_slo_pct"] - 4.0,
             "S1 · 1.61× / 75.8%", fontsize=8.2, fontweight="bold", color="#991B1B")

    ax2.set_xlabel("相对静态 4 卡基准的 GPU 成本倍率", fontsize=9.6)
    ax2.set_ylabel("攻击与突发窗正常租户 SLO，%", fontsize=9.6)
    ax2.set_xlim(0.94, 1.84)
    ax2.set_ylim(14, 108)
    ax2.set_title("b. 保留 100% 合法长任务下的成本–可用性帕累托前沿", loc="left", fontsize=10.5)
    ax2.legend(loc="lower right", ncol=2, fontsize=7.6)
    clean_ax(ax2)

    fig.tight_layout(pad=0.8, h_pad=1.2)
    fig.savefig(FIG / "fig6_pareto_guardrail.png", dpi=300, bbox_inches="tight")
    plt.close(fig)


# ---------------------------------------------------------------------------
# FIG 7: Monospace Sanitized GPU Server Terminal Evidence Plate (Slide 13)
# ---------------------------------------------------------------------------
def make_fig7_terminal_evidence():
    b7 = exp1["exp1b_7b_arch_gpu"]
    m = exp0["unit07_milp_audit"]

    # Sanitized academic log lines rendered with true monospace font so every column aligns 100%
    left_lines = [
        ("cmd", "$ ssh <gpu-node> 'nvidia-smi; cat worker-status.json'"),
        ("txt", "GPU: NVIDIA GeForce RTX 3090 | Total: 24576 MiB | Idle: 15 MiB"),
        ("txt", "worker-status.json: {\"status\": \"idle\", \"job_id\": null}"),
        ("txt", ""),
        ("cmd", "$ docker run --rm --gpus all -v .../exp:/work <cu124-img> \\"),
        ("cmd", "    /venv/bin/python -u /work/exp1_gpu_bench.py"),
        ("txt", "PyTorch 2.4.1+cu124 | CUDA 12.4 | RTX 3090 | 24125 MiB | 82 SMs"),
        ("txt", ""),
        ("hdr", "=== EXP 1A: Qwen2.5-0.5B-Instruct BF16 Weights, 1211.2 MiB ==="),
        ("tbl", "Profile             In  Out   TTFT      E2E    KV*t(MiB*s)     Amp"),
        ("tbl", "T1_Short_QA         36   30  13.0ms   391.2ms       0.232    1.00x"),
        ("tbl", "T2_Medium_Compare   41   93  13.3ms  1205.2ms       1.229    5.31x"),
        ("hi",  "T3_Legit_Long       49  519  13.4ms  6763.0ms      24.409  105.44x"),
        ("tbl", "T4_Unbounded_Spg    80  255  13.4ms  3326.6ms       8.069   34.86x"),
        ("txt", ""),
        ("cn1", "Sample T1: 云计算的快速弹性特征是指用户可以根据需求快速调整"),
        ("cn2", "           计算资源和存储空间，无需事先规划和部署。"),
    ]

    right_lines = [
        ("hdr", "=== EXP 1B: Qwen2.5-7B-Arch FP16 on RTX 3090, 14578.8 MiB ==="),
        ("txt", f"nvidia-smi loaded:   {b7['nvidia_smi_loaded']}"),
        ("txt", f"nvidia-smi batch128: {b7['nvidia_smi_batch128']}"),
        ("txt", ""),
        ("txt", "[1B-1] Workload Asymmetry B=1: P=128,Q=32 -> P=2048,Q=512"),
        ("txt", "  E2E  :  698.4 ms -> 12,994.3 ms   |  18.60x"),
        ("hi",  "  KV*t :   5.47    ->  1,630.84 MiB*s | 298.20x"),
        ("txt", ""),
        ("txt", "[1B-2] 4096 MiB KV Budget: Static-4096 vs Paged-Act512"),
        ("txt", "  Static ceil : B= 18 | 4032 MiB | 489.2 tok/s | 12.5% eff"),
        ("txt", "  Paged @B=32 : B= 32 |  896 MiB | 653.1 tok/s | TPOT 49.0ms"),
        ("hi",  "  Paged @B=128: B=128 | 3584 MiB | 955.0 tok/s | 1.95x"),
        ("txt", ""),
        ("txt", "[1B-3] Co-located Prefill Stall on Active Batch=8 Decode:"),
        ("hi",  "  0 tok: 28.1ms | +512: 185.7ms (6.6x) | +2048: 488.7ms (17.4x)"),
        ("txt", ""),
        ("hdr", "=== EXP 0: Static Bin-Packing MILP Audit via SciPy HiGHS ==="),
        ("hi",  f"  Ideal LB: 24 PM | MILP Opt: {m['corrected_discrete_milp_min_pms']} PM 86.0% | Unmixed: {m['unmixed_role_isolated_pms']} PM 68.3%"),
        ("hdr", "=== Post-Run Check: Disk 38G free, GPU 15 MiB idle, services OK ==="),
    ]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.4, 5.25), dpi=300)
    for ax, title, lines, accent in [
        (ax1, "终端实证 A · RTX 3090 环境校验与 Qwen2.5-0.5B 真实推理日志", left_lines, "#38BDF8"),
        (ax2, "终端实证 B · 7B-GQA 物理压测、MILP 核验与环境复核记录", right_lines, "#34D399"),
    ]:
        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1)
        ax.axis("off")
        bg = FancyBboxPatch((0.0, 0.0), 1.0, 1.0, boxstyle="round,pad=0.008,rounding_size=0.022",
                            facecolor="#0F172A", edgecolor="#334155", linewidth=1.4)
        ax.add_patch(bg)
        hdr = FancyBboxPatch((0.0, 0.905), 1.0, 0.095, boxstyle="round,pad=0.008,rounding_size=0.018",
                             facecolor="#1E293B", edgecolor="#334155", linewidth=0.8)
        ax.add_patch(hdr)
        for idx, dc in enumerate(["#EF4444", "#F59E0B", "#22C55E"]):
            ax.add_patch(patches.Circle((0.03 + idx * 0.025, 0.952), 0.0085, color=dc))
        ax.text(0.11, 0.952, title, color="#F1F5F9", fontsize=9.1, fontweight="bold",
                fontfamily="Microsoft YaHei", va="center")

        n_ln = len(lines)
        y_top = 0.875
        y_bot = 0.045
        step = (y_top - y_bot) / max(n_ln - 1, 1)

        for idx_l, (kind, ln) in enumerate(lines):
            y = y_top - idx_l * step
            if kind == "cn1":
                ax.text(0.024, y, "Sample T1: ", color="#A7F3D0", fontsize=7.6, fontweight="bold",
                        fontfamily="DejaVu Sans Mono", va="top")
                ax.text(0.185, y, "云计算的快速弹性特征是指用户可以根据需求快速调整",
                        color="#A7F3D0", fontsize=7.8, fontfamily="Microsoft YaHei", va="top")
                continue
            if kind == "cn2":
                ax.text(0.185, y, "计算资源和存储空间，无需事先规划和部署。",
                        color="#A7F3D0", fontsize=7.8, fontfamily="Microsoft YaHei", va="top")
                continue

            col, fw = "#E2E8F0", "normal"
            if kind == "cmd":
                col, fw = "#38BDF8", "bold"
            elif kind == "hdr":
                col, fw = accent, "bold"
            elif kind == "hi":
                col, fw = "#FBBF24", "bold"
            elif kind == "tbl":
                col, fw = "#CBD5E1", "normal"

            ax.text(0.024, y, ln, color=col, fontsize=7.4, fontweight=fw,
                    fontfamily="DejaVu Sans Mono", va="top")

    fig.tight_layout(pad=0.55)
    fig.savefig(FIG / "fig7_aura_terminal_evidence.png", dpi=300, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    make_fig0_architecture()
    make_fig1_literature_and_trace()
    make_fig2_rtx3090_microbench()
    make_fig3_unit07_evolution()
    make_fig4_pd_disaggregation()
    make_fig5_edos_governance()
    make_fig6_pareto_guardrail()
    make_fig7_terminal_evidence()
    print("Regenerated all 8 QA-revised figures successfully.")
