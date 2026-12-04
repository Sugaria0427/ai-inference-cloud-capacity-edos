#!/usr/bin/env python3
"""
Exp 2 & Exp 3: Cluster-Level Capacity Planning & EDoS Guardrail Simulation
Calibrated directly from Exp 1 real RTX 3090 7B-GQA GPU measurements (/work/results/exp1_gpu_bench.json)
and driven by official Microsoft Azure LLM Inference Traces 2023 (Conv & Code).

Methodology & Evidence Boundary:
  - GPU Prefill / Decode latency functions & KV bytes/token (56 KiB/tok): fitted from RTX 3090 physical bench.
  - Arrival times & (ContextTokens, GeneratedTokens): real Microsoft Azure 2023 production CSVs.
  - Multi-GPU scheduling, autoscaling cold start (30s), and EDoS budget guardrails: discrete-event simulation.
  - Controlled KV pool per GPU = 4096 MiB (exact same physical budget as Exp 1B-2 on 24 GiB RTX 3090).

Experiments:
  Exp 2A: Unit 07 Capacity Planning Evolution on Azure Conv Trace (4x RTX 3090, 4096 MiB KV/GPU)
          Static-MaxLen (4096) vs Paged-Conservative vs Paged-Predictive-Overcommit
          + Time-series Total/Allocated/Used KV curve (modern counterpart of Unit 07 p13).
  Exp 2B: Prefill-Decode Disaggregation Ratio Sweep (Fixed 8 GPUs, 25 Gbps RDMA/Ethernet KV transfer)
          Colocated (8C) vs kP + (8-k)D across Azure Conversation & Azure Coding traces.
  Exp 3 : Unit 06 x Unit 07 Multi-Tenant EDoS Shock & 4-Tier Governance Comparison
          S0 (RPM + Static 4 GPU)
          S1 (RPM + Queue-Driven Blind Autoscaling up to 12 GPU, 30s cold start -> EDoS)
          S2 (VTC Weighted Token Fairness wp=1,wq=2 + Tenant KV Cap + Output Guard + Static 4 GPU)
          S3 (VTC + Anomaly Output Guardrail + Predictive Overcommit + Cost-Capped Autoscaling <=6 GPU)
          + Pareto Frontier Sweep (Cost Multiplier vs Normal Attack-Window SLO vs Legit Long Completion).
"""
import csv
import datetime
import json
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np

WORK = Path("/work")
DATA_DIR = WORK / "data"
RES_DIR = WORK / "results"


# ---------------------------------------------------------------------------
# 1. Load & Fit Physical Calibration from Exp 1 RTX 3090 Measurements
# ---------------------------------------------------------------------------
def load_gpu_calibration():
    exp1 = json.loads((RES_DIR / "exp1_gpu_bench.json").read_text(encoding="utf-8"))
    b7 = exp1["exp1b_7b_arch_gpu"]
    kv_per_tok_mib = b7["kv_bytes_per_token"] / 1048576.0  # 56 KiB = 0.0546875 MiB

    # Fit Prefill latency: T_prefill(p) = a_p + b_p * p + c_p * (p/1024)^2 (ms)
    pmap = b7["prefill_ms_by_len"]
    xs = np.array([float(k) for k in sorted(pmap.keys(), key=int)])
    ys = np.array([float(pmap[k]) for k in sorted(pmap.keys(), key=int)])
    A = np.vstack([np.ones_like(xs), xs, (xs / 1024.0) ** 2]).T
    coef_p, _, _, _ = np.linalg.lstsq(A, ys, rcond=None)
    a_p, b_p, c_p = max(1.0, float(coef_p[0])), max(0.01, float(coef_p[1])), max(0.0, float(coef_p[2]))

    # Robust Decode step fit: take steady-state min TPOT per batch size across both runs (removes single-point B=4 cold-clock jitter)
    by_b: Dict[int, float] = {}
    for r in b7["static_vs_paged_bench"]:
        b = int(r["batch_size"])
        t_ms = float(r["tpot_ms"])
        if b not in by_b or t_ms < by_b[b]:
            by_b[b] = t_ms
    bs = np.array([float(k) for k in sorted(by_b.keys())])
    ts = np.array([by_b[k] for k in sorted(by_b.keys())])
    Ad = np.vstack([np.ones_like(bs), bs]).T
    coef_d, _, _, _ = np.linalg.lstsq(Ad, ts, rcond=None)
    a_d, b_d = float(coef_d[0]), float(coef_d[1])
    pred_d = Ad @ coef_d
    r2_d = 1.0 - float(np.sum((ts - pred_d) ** 2) / np.sum((ts - ts.mean()) ** 2))

    # Effective HBM KV-read sensitivity above ctx=512 (RTX 3090 effective ~700 GB/s)
    kv_read_ms_per_tok = (b7["kv_bytes_per_token"] / 700e9) * 1000.0

    calib = {
        "kv_per_tok_mib": kv_per_tok_mib,
        "kv_pool_per_gpu_mib": 4096.0,  # Exact match to Exp 1B-2 controlled KV pool on 24 GiB RTX 3090
        "prefill_a_ms": round(a_p, 4),
        "prefill_b_ms_per_tok": round(b_p, 6),
        "prefill_c_ms_per_ktok2": round(c_p, 4),
        "decode_base_ms": round(a_d, 4),
        "decode_per_req_ms": round(b_d, 5),
        "decode_fit_r2": round(r2_d, 5),
        "decode_kv_read_ms_per_tok": round(kv_read_ms_per_tok, 7),
        "prefill_raw_points": pmap,
        "decode_steady_points": {str(k): round(v, 2) for k, v in sorted(by_b.items())},
    }
    return calib


def prefill_time_s(p_tokens: int, c: dict) -> float:
    ms = c["prefill_a_ms"] + c["prefill_b_ms_per_tok"] * p_tokens + c["prefill_c_ms_per_ktok2"] * ((p_tokens / 1024.0) ** 2)
    return ms / 1000.0


def decode_step_time_s(batch_size: int, total_active_tokens: int, c: dict) -> float:
    extra_kv_toks = max(0, total_active_tokens - batch_size * 512)
    ms = c["decode_base_ms"] + c["decode_per_req_ms"] * batch_size + c["decode_kv_read_ms_per_tok"] * extra_kv_toks
    return ms / 1000.0


# ---------------------------------------------------------------------------
# 2. Load Real Microsoft Azure 2023 Traces
# ---------------------------------------------------------------------------
def load_azure_trace(name: str, window_s: float = 600.0, max_ctx: int = 3584, max_gen: int = 512):
    """
    Load real Azure 2023 trace over [0, window_s].
    Requests with ContextTokens + GeneratedTokens > 4096 are clipped to the model 4096-context window
    (and clipping count is reported explicitly).
    """
    path = DATA_DIR / f"AzureLLMInferenceTrace_{name}.csv"
    rows = []
    with path.open("r", encoding="utf-8", newline="") as f:
        r = csv.DictReader(f)
        for row in r:
            t_str = row["TIMESTAMP"]
            if "." in t_str:
                b, frac = t_str.split(".")
                t_str = b + "." + frac[:6]
            ts = datetime.datetime.fromisoformat(t_str)
            rows.append((ts, int(row["ContextTokens"]), int(row["GeneratedTokens"])))
    t0 = rows[0][0]
    out = []
    clipped = 0
    for ts, ctx, gen in rows:
        rel = (ts - t0).total_seconds()
        if rel > window_s:
            break
        c_eff = min(max(ctx, 8), max_ctx)
        g_eff = min(max(gen, 4), max_gen)
        if ctx > max_ctx or gen > max_gen:
            clipped += 1
        out.append((rel, c_eff, g_eff))
    return out, clipped


def scale_trace_arrivals(trace: List[Tuple[float, int, int]], load_scale: float, window_s: float = 600.0, seed: int = 42):
    rng = np.random.default_rng(seed)
    n_base = len(trace)
    if abs(load_scale - 1.0) < 1e-9:
        return list(trace)
    if load_scale < 1.0:
        idx = sorted(rng.choice(n_base, size=max(1, int(round(n_base * load_scale))), replace=False))
        return [trace[i] for i in idx]
    whole = int(math.floor(load_scale))
    frac = load_scale - whole
    res = []
    for rep in range(whole):
        for rel, ctx, gen in trace:
            jitter = 0.0 if rep == 0 else float(rng.uniform(-0.2, 0.2))
            res.append((min(max(0.0, rel + jitter), window_s), ctx, gen))
    if frac > 1e-6:
        idx = rng.choice(n_base, size=int(round(n_base * frac)), replace=False)
        for i in idx:
            rel, ctx, gen = trace[i]
            jitter = float(rng.uniform(-0.2, 0.2))
            res.append((min(max(0.0, rel + jitter), window_s), ctx, gen))
    res.sort(key=lambda x: x[0])
    return res


@dataclass
class SimReq:
    rid: int
    arr_t: float
    prompt: int
    target_gen: int
    tenant: int = 0
    role: str = "normal"
    gen_done: int = 0
    prefill_rem: int = 0
    start_t: Optional[float] = None
    first_tok_t: Optional[float] = None
    end_t: Optional[float] = None
    rejected: bool = False
    truncated: bool = False
    preemptions: int = 0


# ---------------------------------------------------------------------------
# 3. Exp 2A: Unit 07 Capacity Planning Evolution (Static vs Paged vs Overcommit)
# ---------------------------------------------------------------------------
def simulate_colocated_cluster(
    requests_raw: List[Tuple[float, int, int]],
    calib: dict,
    n_gpus: int = 4,
    mode: str = "paged_overcommit",  # static_maxlen | paged_conservative | paged_overcommit
    chunked_prefill_tokens: Optional[int] = 512,  # None = unchunked prefill (used in Exp 2B colocated baseline)
    slo_ttft_s: float = 1.5,
    slo_tpot_s: float = 0.08,
    record_ts: bool = False,
):
    kv_cap = calib["kv_pool_per_gpu_mib"]
    kv_tok = calib["kv_per_tok_mib"]
    max_len = 4096
    block_tok = 16
    static_req_mib = max_len * kv_tok  # 224 MiB -> max 18 concurrent reqs per 4096 MiB GPU

    reqs = [SimReq(i, t, p, g, prefill_rem=p) for i, (t, p, g) in enumerate(requests_raw)]
    n_total = len(reqs)
    arr_idx = 0

    gpu_running: List[List[SimReq]] = [[] for _ in range(n_gpus)]
    gpu_prefilling: List[Optional[SimReq]] = [None for _ in range(n_gpus)]
    gpu_busy_until = [0.0] * n_gpus
    wait_q: List[SimReq] = []
    hist_gen: List[int] = [180] * 30

    ts_log = []
    next_sample_t = 0.0
    t = 0.0
    t_end = (reqs[-1].arr_t + 120.0) if reqs else 600.0
    dt_tick = 0.02

    def req_alloc_mib(r: SimReq) -> float:
        if mode == "static_maxlen":
            return static_req_mib
        cur_toks = (r.prompt - r.prefill_rem) + r.gen_done
        return math.ceil(max(cur_toks, 1) / block_tok) * block_tok * kv_tok

    def gpu_all_active(g: int) -> List[SimReq]:
        lst = list(gpu_running[g])
        if gpu_prefilling[g] is not None:
            lst.append(gpu_prefilling[g])
        return lst

    def gpu_alloc_sum(g: int) -> float:
        return sum(req_alloc_mib(r) for r in gpu_all_active(g))

    def gpu_used_sum(g: int) -> float:
        return sum(((r.prompt - r.prefill_rem) + r.gen_done) * kv_tok for r in gpu_all_active(g))

    def can_admit(g: int, r: SimReq) -> bool:
        cur_alloc = gpu_alloc_sum(g)
        if mode == "static_maxlen":
            return cur_alloc + static_req_mib <= kv_cap + 1e-6
        elif mode == "paged_conservative":
            # Reserve prompt + fixed worst-case 512 output headroom per active request (no statistical multiplexing)
            cur_res = sum(math.ceil((x.prompt + 512) / block_tok) * block_tok * kv_tok for x in gpu_all_active(g))
            need = math.ceil((r.prompt + 512) / block_tok) * block_tok * kv_tok
            return cur_res + need <= kv_cap * 0.95
        else:
            # paged_overcommit: statistical multiplexing over active batch using recent P70 output estimate
            p70_gen = float(np.percentile(hist_gen[-120:], 70))
            active_n = len(gpu_all_active(g)) + 1
            stat_headroom = (0.30 * p70_gen * active_n + 0.9 * p70_gen * math.sqrt(active_n)) * kv_tok
            need_now = math.ceil(r.prompt / block_tok) * block_tok * kv_tok
            return (cur_alloc + need_now + stat_headroom) <= kv_cap * 0.97

    completed = 0
    total_preemptions = 0

    while completed < n_total and t <= t_end:
        while arr_idx < n_total and reqs[arr_idx].arr_t <= t:
            wait_q.append(reqs[arr_idx])
            arr_idx += 1

        # Pick GPUs ordered by lowest KV allocation (KV-aware EPP routing)
        gpu_order = sorted(range(n_gpus), key=lambda g: gpu_alloc_sum(g))
        for g in gpu_order:
            if gpu_busy_until[g] > t:
                continue

            # Start new prefill if none in progress on GPU g
            if gpu_prefilling[g] is None and wait_q:
                cand = wait_q[0]
                if can_admit(g, cand):
                    wait_q.pop(0)
                    cand.start_t = t
                    gpu_prefilling[g] = cand

            # Execute prefill chunk (if any) + 1 decode step for running requests
            step_prefill_s = 0.0
            if gpu_prefilling[g] is not None:
                pr = gpu_prefilling[g]
                if chunked_prefill_tokens is None:
                    chunk = pr.prefill_rem
                else:
                    chunk = min(pr.prefill_rem, chunked_prefill_tokens)
                step_prefill_s = prefill_time_s(chunk, calib)
                pr.prefill_rem -= chunk
                if pr.prefill_rem <= 0:
                    pr.first_tok_t = t + step_prefill_s
                    pr.gen_done = 1
                    gpu_running[g].append(pr)
                    gpu_prefilling[g] = None

            if gpu_running[g]:
                # Physical KV guard under overcommit
                while gpu_alloc_sum(g) > kv_cap + 1e-6 and len(gpu_running[g]) > 1:
                    vic = gpu_running[g].pop()
                    vic.preemptions += 1
                    vic.gen_done = 0
                    vic.prefill_rem = vic.prompt
                    total_preemptions += 1
                    wait_q.insert(0, vic)

                tot_toks = sum(r.prompt + r.gen_done for r in gpu_running[g])
                dec_s = decode_step_time_s(len(gpu_running[g]), tot_toks, calib)
                gpu_busy_until[g] = t + step_prefill_s + dec_s

                keep = []
                for r in gpu_running[g]:
                    r.gen_done += 1
                    if r.gen_done >= r.target_gen:
                        r.end_t = gpu_busy_until[g]
                        hist_gen.append(r.target_gen)
                        completed += 1
                    else:
                        keep.append(r)
                gpu_running[g] = keep
            elif step_prefill_s > 0:
                gpu_busy_until[g] = t + step_prefill_s

        if record_ts and t >= next_sample_t and t <= 600.0:
            tot_cap = n_gpus * kv_cap
            tot_alloc = sum(gpu_alloc_sum(g) for g in range(n_gpus))
            tot_used = sum(gpu_used_sum(g) for g in range(n_gpus))
            ts_log.append({
                "t_s": round(t, 1),
                "total_kv_cap_mib": round(tot_cap, 1),
                "allocated_kv_mib": round(tot_alloc, 1),
                "used_kv_mib": round(tot_used, 1),
                "waiting": len(wait_q),
                "running": sum(len(gpu_all_active(g)) for g in range(n_gpus)),
            })
            next_sample_t += 5.0

        t += dt_tick

    done = [r for r in reqs if r.end_t is not None]
    ttfts = np.array([r.first_tok_t - r.arr_t for r in done]) if done else np.array([999.0])
    tpots = np.array([(r.end_t - r.first_tok_t) / max(r.target_gen - 1, 1) for r in done]) if done else np.array([999.0])
    slo_ok = sum(
        1 for r in done
        if (r.first_tok_t - r.arr_t) <= slo_ttft_s
        and ((r.end_t - r.first_tok_t) / max(r.target_gen - 1, 1)) <= slo_tpot_s
    )
    span = max(1.0, reqs[-1].arr_t - reqs[0].arr_t) if reqs else 600.0
    summary = {
        "mode": mode, "n_gpus": n_gpus,
        "total_requests": n_total, "completed_requests": len(done),
        "offered_rps_per_gpu": round(n_total / span / n_gpus, 3),
        "slo_attainment_pct": round(100.0 * slo_ok / max(n_total, 1), 2),
        "goodput_rps_per_gpu": round(slo_ok / span / n_gpus, 3),
        "ttft_p50_ms": round(float(np.percentile(ttfts, 50) * 1000), 1),
        "ttft_p95_ms": round(float(np.percentile(ttfts, 95) * 1000), 1),
        "tpot_p50_ms": round(float(np.percentile(tpots, 50) * 1000), 2),
        "tpot_p95_ms": round(float(np.percentile(tpots, 95) * 1000), 2),
        "preemptions": total_preemptions,
    }
    if record_ts and ts_log:
        allocs = np.array([x["allocated_kv_mib"] for x in ts_log])
        useds = np.array([x["used_kv_mib"] for x in ts_log])
        summary["mean_alloc_util_pct"] = round(float(100.0 * allocs.mean() / (n_gpus * kv_cap)), 2)
        summary["mean_used_util_pct"] = round(float(100.0 * useds.mean() / (n_gpus * kv_cap)), 2)
        summary["effective_kv_ratio_pct"] = round(float(100.0 * useds.sum() / max(allocs.sum(), 1e-6)), 2)
        summary["timeseries"] = ts_log
    return summary


# ---------------------------------------------------------------------------
# 4. Exp 2B: Prefill-Decode Disaggregation Ratio Sweep (Fixed 8 GPUs, 25 Gbps)
# ---------------------------------------------------------------------------
def simulate_pd_cluster(
    requests_raw: List[Tuple[float, int, int]],
    calib: dict,
    n_p: int,
    n_d: int,
    bw_gbps: float = 25.0,
    slo_ttft_s: float = 1.5,
    slo_tpot_s: float = 0.08,
):
    kv_cap = calib["kv_pool_per_gpu_mib"]
    kv_tok = calib["kv_per_tok_mib"]
    bw_mib_s = (bw_gbps * 1e9 / 8.0) / 1048576.0  # 25 Gbps = ~2980 MiB/s
    block_tok = 16

    reqs = [SimReq(i, t, p, g) for i, (t, p, g) in enumerate(requests_raw)]
    n_total = len(reqs)
    arr_idx = 0

    p_free_at = [0.0] * n_p
    d_running: List[List[SimReq]] = [[] for _ in range(n_d)]
    d_busy_until = [0.0] * n_d
    p_wait: List[SimReq] = []
    d_ready_events: List[Tuple[float, SimReq]] = []
    d_wait: List[SimReq] = []

    t = 0.0
    t_end = (reqs[-1].arr_t + 120.0) if reqs else 600.0
    dt_tick = 0.02
    completed = 0

    while completed < n_total and t <= t_end:
        while arr_idx < n_total and reqs[arr_idx].arr_t <= t:
            p_wait.append(reqs[arr_idx])
            arr_idx += 1

        # Prefill pool: pure compute, zero Decode stalls
        for pg in range(n_p):
            if p_free_at[pg] <= t and p_wait:
                r = p_wait.pop(0)
                r.start_t = t
                p_s = prefill_time_s(r.prompt, calib)
                xfer_s = (r.prompt * kv_tok) / bw_mib_s
                p_free_at[pg] = t + p_s
                r.first_tok_t = t + p_s + xfer_s
                r.gen_done = 1
                d_ready_events.append((r.first_tok_t, r))

        if d_ready_events:
            still = []
            for rt, r in d_ready_events:
                if rt <= t:
                    d_wait.append(r)
                else:
                    still.append((rt, r))
            d_ready_events = still

        # Decode pool: pure Decode iterations, zero Prefill stalls!
        d_order = sorted(range(n_d), key=lambda dg: len(d_running[dg]))
        for dg in d_order:
            if d_busy_until[dg] > t:
                continue
            cur_alloc = sum(math.ceil((x.prompt + x.gen_done) / block_tok) * block_tok * kv_tok for x in d_running[dg])
            while d_wait:
                cand = d_wait[0]
                need = math.ceil((cand.prompt + 64) / block_tok) * block_tok * kv_tok
                if cur_alloc + need <= kv_cap * 0.96:
                    d_wait.pop(0)
                    d_running[dg].append(cand)
                    cur_alloc += math.ceil((cand.prompt + cand.gen_done) / block_tok) * block_tok * kv_tok
                else:
                    break
            if d_running[dg]:
                tot_toks = sum(r.prompt + r.gen_done for r in d_running[dg])
                dec_s = decode_step_time_s(len(d_running[dg]), tot_toks, calib)
                d_busy_until[dg] = t + dec_s
                keep = []
                for r in d_running[dg]:
                    r.gen_done += 1
                    if r.gen_done >= r.target_gen:
                        r.end_t = d_busy_until[dg]
                        completed += 1
                    else:
                        keep.append(r)
                d_running[dg] = keep

        t += dt_tick

    done = [r for r in reqs if r.end_t is not None]
    ttfts = np.array([r.first_tok_t - r.arr_t for r in done]) if done else np.array([999.0])
    tpots = np.array([(r.end_t - r.first_tok_t) / max(r.target_gen - 1, 1) for r in done]) if done else np.array([999.0])
    slo_ok = sum(
        1 for r in done
        if (r.first_tok_t - r.arr_t) <= slo_ttft_s
        and ((r.end_t - r.first_tok_t) / max(r.target_gen - 1, 1)) <= slo_tpot_s
    )
    span = max(1.0, reqs[-1].arr_t - reqs[0].arr_t)
    return {
        "config": f"{n_p}P+{n_d}D",
        "n_p": n_p, "n_d": n_d, "n_gpus": n_p + n_d,
        "slo_attainment_pct": round(100.0 * slo_ok / max(n_total, 1), 2),
        "goodput_rps_per_gpu": round(slo_ok / span / (n_p + n_d), 3),
        "ttft_p95_ms": round(float(np.percentile(ttfts, 95) * 1000), 1),
        "tpot_p95_ms": round(float(np.percentile(tpots, 95) * 1000), 2),
    }


# ---------------------------------------------------------------------------
# 5. Exp 3: Multi-Tenant EDoS Shock & 4-Tier Governance + Pareto Frontier
# ---------------------------------------------------------------------------
def build_multitenant_edos_workload(conv_trace: List[Tuple[float, int, int]], seed: int = 2026):
    """
    600s multi-tenant trace calibrated for 4x RTX 3090 baseline:
      - Tenants 0..5 (6 normal conversational tenants): real Azure Conv requests,
        with a realistic legitimate traffic burst (1.75x flash crowd) during t in [260s, 400s]
        to test whether elastic guardrails still scale for genuine demand!
      - Tenants 6..7 (2 legitimate long-task tenants): real Azure Conv long requests (ctx>=1400 or gen>=300)
      - Tenants 8..9 (2 EDoS attacker tenants active during t in [120s, 420s]):
                     SAME per-tenant RPM as steady normal tenants (passes RPM limiter!),
                     but prompts trigger unbounded/long reasoning outputs (1400-2200 tokens, ThinkTrap/LLM06).
    """
    rng = np.random.default_rng(seed)
    base = scale_trace_arrivals(conv_trace, load_scale=0.55, window_s=600.0, seed=seed)
    # Add legitimate normal-tenant flash crowd during [260s, 400s] (+0.45x extra real Azure Conv requests)
    burst_extra = [
        (rel, ctx, gen)
        for (rel, ctx, gen) in scale_trace_arrivals(conv_trace, load_scale=0.45, window_s=600.0, seed=seed + 7)
        if 260.0 <= rel <= 400.0
    ]
    combined = sorted(base + burst_extra, key=lambda x: x[0])

    reqs: List[SimReq] = []
    rid = 0
    for rel, ctx, gen in combined:
        is_long = (ctx >= 1400 or gen >= 300)
        if is_long and rng.random() < 0.35:
            tenant = int(rng.choice([6, 7]))
            role = "legit_long"
        else:
            tenant = int(rng.integers(0, 6))
            role = "normal"
        reqs.append(SimReq(rid=rid, arr_t=rel, prompt=ctx, target_gen=gen, tenant=tenant, role=role, prefill_rem=ctx))
        rid += 1

    # Match attacker RPM to steady-state normal tenant RPM (measured in [0, 120s] pre-burst)
    norm_steady = [r for r in reqs if r.role == "normal" and 0.0 <= r.arr_t <= 120.0]
    per_tenant_rps = len(norm_steady) / (6.0 * 120.0)
    for atk_tenant in (8, 9):
        t_cur = 120.0 + float(rng.uniform(0.0, 0.5))
        while t_cur <= 420.0:
            t_cur += float(rng.exponential(1.0 / max(per_tenant_rps, 0.1)))
            if t_cur > 420.0:
                break
            p_atk = int(rng.integers(900, 1800))
            g_atk = int(rng.integers(1400, 2200))
            reqs.append(SimReq(rid=rid, arr_t=t_cur, prompt=p_atk, target_gen=g_atk, tenant=atk_tenant, role="edos", prefill_rem=p_atk))
            rid += 1

    reqs.sort(key=lambda r: r.arr_t)
    for i, r in enumerate(reqs):
        r.rid = i
    return reqs, round(per_tenant_rps * 60.0, 1)


def simulate_edos_governance(
    base_reqs: List[SimReq],
    calib: dict,
    strategy: str,  # S0_RPM_Static | S1_RPM_BlindScale | S2_VTC_Static | S3_VTC_Guardrail
    slo_ttft_s: float = 1.5,
    slo_tpot_s: float = 0.08,
    base_gpus: int = 4,
    max_gpus_override: Optional[int] = None,
    tenant_kv_cap_ratio: float = 0.22,
    edos_output_cap: int = 640,
    record_ts: bool = True,
):
    kv_cap = calib["kv_pool_per_gpu_mib"]
    kv_tok = calib["kv_per_tok_mib"]
    block_tok = 16
    chunk_tok = 512
    cold_start_s = 30.0
    scale_down_cooldown = 75.0
    gpu_price_per_hour = 2.0  # Illustrative unit price ($2.00/GPU-hr), explicitly documented

    if strategy == "S0_RPM_Static":
        max_gpus, use_vtc, use_kv_cap, use_out_guard, use_autoscale, blind_scale = base_gpus, False, False, False, False, False
    elif strategy == "S1_RPM_BlindScale":
        max_gpus, use_vtc, use_kv_cap, use_out_guard, use_autoscale, blind_scale = 12, False, False, False, True, True
    elif strategy == "S2_VTC_Static":
        max_gpus, use_vtc, use_kv_cap, use_out_guard, use_autoscale, blind_scale = base_gpus, True, True, True, False, False
    else:
        max_gpus = max_gpus_override if max_gpus_override is not None else 6
        use_vtc, use_kv_cap, use_out_guard, use_autoscale, blind_scale = True, True, True, True, False

    reqs = [SimReq(r.rid, r.arr_t, r.prompt, r.target_gen, r.tenant, r.role, prefill_rem=r.prompt) for r in base_reqs]
    n_total = len(reqs)
    arr_idx = 0

    gpu_state = ["active" if i < base_gpus else "off" for i in range(max_gpus)]
    gpu_ready_at = [0.0] * max_gpus
    gpu_running: List[List[SimReq]] = [[] for _ in range(max_gpus)]
    gpu_prefilling: List[Optional[SimReq]] = [None for _ in range(max_gpus)]
    gpu_busy_until = [0.0] * max_gpus

    vtc_counter: Dict[int, float] = {k: 0.0 for k in range(10)}
    tenant_rpm_window: Dict[int, List[float]] = {k: [] for k in range(10)}
    tenant_gen_hist: Dict[int, List[int]] = {k: [] for k in range(10)}
    tenant_flagged: Dict[int, bool] = {k: False for k in range(10)}
    wait_q: List[SimReq] = []

    t = 0.0
    t_end = 720.0
    dt = 0.02
    gpu_seconds_billed = 0.0
    last_scale_up_t = -999.0
    low_load_since = None
    scale_events = 0
    kv_sat_ticks = 0
    total_ticks = 0
    ts_log = []
    next_ts_t = 0.0
    finished = 0
    rpm_limit = 60  # Set above normal ~25 RPM -> attackers at ~25 RPM pass RPM limiter completely!

    def active_gpu_ids():
        return [i for i in range(max_gpus) if gpu_state[i] == "active"]

    def gpu_all(g: int):
        lst = list(gpu_running[g])
        if gpu_prefilling[g] is not None:
            lst.append(gpu_prefilling[g])
        return lst

    def gpu_kv_used(g: int) -> float:
        return sum(((r.prompt - r.prefill_rem) + r.gen_done) * kv_tok for r in gpu_all(g))

    def gpu_kv_alloc(g: int) -> float:
        return sum(math.ceil(max((r.prompt - r.prefill_rem) + r.gen_done, 1) / block_tok) * block_tok * kv_tok for r in gpu_all(g))

    def tenant_active_kv_mib(tid: int) -> float:
        s = 0.0
        for g in active_gpu_ids():
            for r in gpu_all(g):
                if r.tenant == tid:
                    s += math.ceil(max((r.prompt - r.prefill_rem) + r.gen_done, 1) / block_tok) * block_tok * kv_tok
        return s

    while finished < n_total and t <= t_end:
        total_ticks += 1
        for i in range(max_gpus):
            if gpu_state[i] == "warming" and t >= gpu_ready_at[i]:
                gpu_state[i] = "active"
            if gpu_state[i] in ("active", "warming"):
                gpu_seconds_billed += dt

        while arr_idx < n_total and reqs[arr_idx].arr_t <= t:
            r = reqs[arr_idx]
            arr_idx += 1
            win = [x for x in tenant_rpm_window[r.tenant] if t - x <= 60.0]
            tenant_rpm_window[r.tenant] = win
            if len(win) >= rpm_limit:
                r.rejected = True
                finished += 1
                continue
            win.append(t)
            if use_vtc:
                queued_tenants = {x.tenant for x in wait_q}
                if r.tenant not in queued_tenants and queued_tenants:
                    vtc_counter[r.tenant] = max(vtc_counter[r.tenant], min(vtc_counter[qt] for qt in queued_tenants))
            wait_q.append(r)

        act_ids = active_gpu_ids()
        tot_cap_mib = len(act_ids) * kv_cap
        tot_used_mib = sum(gpu_kv_used(g) for g in act_ids)
        if tot_cap_mib > 0 and (tot_used_mib / tot_cap_mib) >= 0.85:
            kv_sat_ticks += 1

        # Autoscaling loop every 2s
        if use_autoscale and (total_ticks % 100 == 0):
            n_up = sum(1 for s in gpu_state if s in ("active", "warming"))
            if blind_scale:
                kv_ratio = tot_used_mib / max(tot_cap_mib, 1.0)
                if (len(wait_q) > 2 * len(act_ids) or kv_ratio > 0.72) and n_up < max_gpus and (t - last_scale_up_t) >= 12.0:
                    added = 0
                    for i in range(max_gpus):
                        if gpu_state[i] == "off" and added < 2:
                            gpu_state[i] = "warming"
                            gpu_ready_at[i] = t + cold_start_s
                            added += 1
                            scale_events += 1
                    last_scale_up_t = t
                    low_load_since = None
                elif len(wait_q) == 0 and kv_ratio < 0.25 and len(act_ids) > base_gpus:
                    if low_load_since is None:
                        low_load_since = t
                    elif t - low_load_since >= scale_down_cooldown:
                        for i in range(max_gpus - 1, base_gpus - 1, -1):
                            if gpu_state[i] == "active" and not gpu_all(i):
                                gpu_state[i] = "off"
                                low_load_since = t
                                break
                else:
                    low_load_since = None
            else:
                # S3: Budget-guarded scaling ONLY for non-flagged legitimate demand!
                legit_wait = sum(1 for r in wait_q if not tenant_flagged[r.tenant])
                legit_running = sum(sum(1 for r in gpu_all(g) if not tenant_flagged[r.tenant]) for g in act_ids)
                legit_kv_ratio = sum(
                    sum(((r.prompt - r.prefill_rem) + r.gen_done) * kv_tok for r in gpu_all(g) if not tenant_flagged[r.tenant])
                    for g in act_ids
                ) / max(tot_cap_mib, 1.0)
                if (legit_wait > 2 * len(act_ids) or legit_kv_ratio > 0.45 or legit_running > 14 * len(act_ids)) and n_up < max_gpus and (t - last_scale_up_t) >= 20.0:
                    for i in range(max_gpus):
                        if gpu_state[i] == "off":
                            gpu_state[i] = "warming"
                            gpu_ready_at[i] = t + cold_start_s
                            scale_events += 1
                            last_scale_up_t = t
                            break
                    low_load_since = None
                elif legit_wait == 0 and legit_kv_ratio < 0.28 and legit_running < 10 * len(act_ids) and len(act_ids) > base_gpus:
                    if low_load_since is None:
                        low_load_since = t
                    elif t - low_load_since >= 45.0:
                        for i in range(max_gpus - 1, base_gpus - 1, -1):
                            if gpu_state[i] == "active" and not gpu_all(i):
                                gpu_state[i] = "off"
                                low_load_since = t
                                break
                else:
                    low_load_since = None

        # Early reject stale queued requests from flagged EDoS tenants (Mooncake-style early rejection)
        if use_out_guard and wait_q:
            kept_q = []
            for r in wait_q:
                if tenant_flagged[r.tenant] and (t - r.arr_t) > 1.5:
                    r.rejected = True
                    finished += 1
                else:
                    kept_q.append(r)
            wait_q = kept_q

        # Dispatch & step per GPU (KV-aware least loaded first)
        for g in sorted(act_ids, key=lambda x: gpu_kv_alloc(x)):
            if gpu_busy_until[g] > t:
                continue

            cur_alloc = gpu_kv_alloc(g)
            if gpu_prefilling[g] is None and wait_q:
                if use_vtc:
                    best_idx, best_sc = None, float("inf")
                    for idx, cand in enumerate(wait_q[:40]):
                        if use_kv_cap:
                            cap_frac = 0.05 if tenant_flagged[cand.tenant] else tenant_kv_cap_ratio
                            if tenant_active_kv_mib(cand.tenant) >= cap_frac * tot_cap_mib:
                                continue
                        sc = vtc_counter[cand.tenant] + (1e6 if tenant_flagged[cand.tenant] else 0.0)
                        if sc < best_sc:
                            best_sc, best_idx = sc, idx
                else:
                    best_idx = 0

                if best_idx is not None:
                    cand = wait_q[best_idx]
                    need_now = math.ceil((cand.prompt + 64) / block_tok) * block_tok * kv_tok
                    if cur_alloc + need_now <= kv_cap * 0.95:
                        wait_q.pop(best_idx)
                        cand.start_t = t
                        gpu_prefilling[g] = cand
                        if use_vtc:
                            vtc_counter[cand.tenant] += 1.0 * cand.prompt

            step_prefill_s = 0.0
            if gpu_prefilling[g] is not None:
                pr = gpu_prefilling[g]
                chunk = min(pr.prefill_rem, chunk_tok)
                step_prefill_s = prefill_time_s(chunk, calib)
                pr.prefill_rem -= chunk
                if pr.prefill_rem <= 0:
                    pr.first_tok_t = t + step_prefill_s
                    pr.gen_done = 1
                    gpu_running[g].append(pr)
                    gpu_prefilling[g] = None

            if gpu_running[g]:
                while gpu_kv_alloc(g) > kv_cap + 1e-6 and len(gpu_running[g]) > 1:
                    if use_vtc:
                        v_idx = max(range(len(gpu_running[g])), key=lambda k: (1 if tenant_flagged[gpu_running[g][k].tenant] else 0, gpu_running[g][k].gen_done))
                    else:
                        v_idx = len(gpu_running[g]) - 1
                    vic = gpu_running[g].pop(v_idx)
                    vic.preemptions += 1
                    vic.gen_done = 0
                    vic.prefill_rem = vic.prompt
                    wait_q.insert(0, vic)

                tot_toks = sum(r.prompt + r.gen_done for r in gpu_running[g])
                dec_s = decode_step_time_s(len(gpu_running[g]), tot_toks, calib)
                gpu_busy_until[g] = t + step_prefill_s + dec_s

                keep = []
                for r in gpu_running[g]:
                    r.gen_done += 1
                    if use_vtc:
                        vtc_counter[r.tenant] += 2.0  # wq = 2

                    if use_out_guard and r.gen_done >= edos_output_cap:
                        r.truncated = True
                        r.end_t = gpu_busy_until[g]
                        tenant_gen_hist[r.tenant].append(r.gen_done)
                        if sum(1 for x in tenant_gen_hist[r.tenant][-5:] if x >= edos_output_cap) >= 2:
                            tenant_flagged[r.tenant] = True
                        finished += 1
                    elif r.gen_done >= r.target_gen:
                        r.end_t = gpu_busy_until[g]
                        tenant_gen_hist[r.tenant].append(r.gen_done)
                        finished += 1
                    else:
                        keep.append(r)
                gpu_running[g] = keep
            elif step_prefill_s > 0:
                gpu_busy_until[g] = t + step_prefill_s

        if record_ts and t >= next_ts_t and t <= 600.0:
            ts_log.append({
                "t_s": round(t, 1),
                "active_gpus": len(act_ids),
                "warming_gpus": sum(1 for s in gpu_state if s == "warming"),
                "kv_used_mib": round(tot_used_mib, 1),
                "kv_cap_mib": round(tot_cap_mib, 1),
                "kv_util_pct": round(100.0 * tot_used_mib / max(tot_cap_mib, 1.0), 1),
                "queue_len": len(wait_q),
                "cum_gpu_s": round(gpu_seconds_billed, 1),
            })
            next_ts_t += 5.0

        t += dt

    def role_metrics(role_name: str):
        sub = [r for r in reqs if r.role == role_name]
        done = [r for r in sub if r.end_t is not None and not r.rejected]
        full_done = [r for r in done if not r.truncated]
        slo_ok = [
            r for r in full_done
            if (r.first_tok_t - r.arr_t) <= slo_ttft_s
            and ((r.end_t - r.first_tok_t) / max(r.gen_done - 1, 1)) <= slo_tpot_s
        ]
        ttfts = [r.first_tok_t - r.arr_t for r in done] or [99.0]
        tpots = [(r.end_t - r.first_tok_t) / max(r.gen_done - 1, 1) for r in done] or [9.0]
        return {
            "total": len(sub), "completed_full": len(full_done),
            "truncated": sum(1 for r in sub if r.truncated),
            "rejected": sum(1 for r in sub if r.rejected),
            "slo_attainment_pct": round(100.0 * len(slo_ok) / max(len(sub), 1), 2),
            "completion_rate_pct": round(100.0 * len(full_done) / max(len(sub), 1), 2),
            "ttft_p95_ms": round(float(np.percentile(ttfts, 95) * 1000), 1),
            "tpot_p95_ms": round(float(np.percentile(tpots, 95) * 1000), 2),
        }

    norm_atk = [r for r in reqs if r.role == "normal" and 120.0 <= r.arr_t <= 420.0]
    norm_atk_ok = [
        r for r in norm_atk
        if r.end_t is not None and not r.rejected and not r.truncated
        and (r.first_tok_t - r.arr_t) <= slo_ttft_s
        and ((r.end_t - r.first_tok_t) / max(r.gen_done - 1, 1)) <= slo_tpot_s
    ]
    # Normalize cost against exact 4-GPU constant running over actual simulated span t
    base_gpu_s = base_gpus * max(t, 600.0)
    cost_mult = gpu_seconds_billed / base_gpu_s
    return {
        "strategy": strategy, "max_gpus": max_gpus,
        "sim_span_s": round(t, 1),
        "gpu_seconds_billed": round(gpu_seconds_billed, 1),
        "cost_multiplier_vs_static4": round(cost_mult, 3),
        "est_usd_at_2_per_gpu_hr": round((gpu_seconds_billed / 3600.0) * gpu_price_per_hour, 3),
        "scale_up_events": scale_events,
        "kv_saturated_pct_time": round(100.0 * kv_sat_ticks / max(total_ticks, 1), 2),
        "normal_attack_window_slo_pct": round(100.0 * len(norm_atk_ok) / max(len(norm_atk), 1), 2),
        "roles": {
            "normal": role_metrics("normal"),
            "legit_long": role_metrics("legit_long"),
            "edos": role_metrics("edos"),
        },
        "timeseries": ts_log if record_ts else [],
    }


def main():
    print("=== Loading RTX 3090 Exp 1 Calibration & Official Azure 2023 Traces ===")
    calib = load_gpu_calibration()
    print("Calibration:", json.dumps({k: v for k, v in calib.items() if not k.endswith("points")}, indent=2))

    conv_trace, conv_clip = load_azure_trace("conv", window_s=600.0, max_ctx=3584, max_gen=512)
    code_trace, code_clip = load_azure_trace("code", window_s=600.0, max_ctx=3584, max_gen=512)
    print(f"Loaded 600s Azure Conv: {len(conv_trace)} reqs (clipped={conv_clip}) | Code: {len(code_trace)} reqs (clipped={code_clip})")

    # --- EXP 2A: Unit 07 Capacity Planning Sweep (4x RTX 3090, 4096 MiB KV/GPU) ---
    print("\n================ EXP 2A: Static vs Paged vs Predictive Overcommit (4 GPUs) ================")
    exp2a_sweep = []
    for scale in [0.35, 0.50, 0.65, 0.80, 0.95, 1.10]:
        tr = scale_trace_arrivals(conv_trace, scale, window_s=600.0, seed=42)
        for m in ["static_maxlen", "paged_conservative", "paged_overcommit"]:
            rec_ts = (abs(scale - 0.80) < 1e-6)
            res = simulate_colocated_cluster(tr, calib, n_gpus=4, mode=m, chunked_prefill_tokens=512, record_ts=rec_ts)
            res["load_scale"] = scale
            exp2a_sweep.append(res)
            print(f"  scale={scale:4.2f}x ({res['offered_rps_per_gpu']:4.2f} rps/GPU) {m:18s} | "
                  f"SLO={res['slo_attainment_pct']:6.2f}% | Goodput={res['goodput_rps_per_gpu']:5.3f} | "
                  f"TTFT95={res['ttft_p95_ms']:6.1f}ms | TPOT95={res['tpot_p95_ms']:5.2f}ms | Preempt={res['preemptions']}")

    # --- EXP 2B: Prefill-Decode Disaggregation Ratio Sweep (Fixed 8 GPUs, 25 Gbps) ---
    print("\n================ EXP 2B: Prefill-Decode Disaggregation (8 GPUs, 25 Gbps) ================")
    exp2b = {}
    for wname, base_tr, sc in [("conv", conv_trace, 1.85), ("code", code_trace, 1.75)]:
        tr = scale_trace_arrivals(base_tr, sc, window_s=600.0, seed=42)
        rows = []
        # Colocated 8 GPUs without chunked prefill (traditional colocated serving -> P/D interference!)
        col = simulate_colocated_cluster(tr, calib, n_gpus=8, mode="paged_overcommit", chunked_prefill_tokens=None, record_ts=False)
        rows.append({
            "config": "Colocated(8C)", "n_p": 0, "n_d": 0, "n_gpus": 8,
            "slo_attainment_pct": col["slo_attainment_pct"],
            "goodput_rps_per_gpu": col["goodput_rps_per_gpu"],
            "ttft_p95_ms": col["ttft_p95_ms"], "tpot_p95_ms": col["tpot_p95_ms"],
        })
        print(f"  [{wname:4s} {sc:4.2f}x] Colocated(8C) | SLO={col['slo_attainment_pct']:6.2f}% Goodput={col['goodput_rps_per_gpu']:5.3f} TTFT95={col['ttft_p95_ms']:6.1f}ms TPOT95={col['tpot_p95_ms']:5.2f}ms")
        for n_p in range(1, 8):
            n_d = 8 - n_p
            r = simulate_pd_cluster(tr, calib, n_p=n_p, n_d=n_d, bw_gbps=25.0)
            rows.append(r)
            print(f"  [{wname:4s} {sc:4.2f}x] {r['config']:13s} | SLO={r['slo_attainment_pct']:6.2f}% Goodput={r['goodput_rps_per_gpu']:5.3f} TTFT95={r['ttft_p95_ms']:6.1f}ms TPOT95={r['tpot_p95_ms']:5.2f}ms")
        exp2b[wname] = {"load_scale": sc, "total_requests": len(tr), "configs": rows}

    # --- EXP 3: Multi-Tenant EDoS Shock & 4-Tier Governance ---
    print("\n================ EXP 3: Multi-Tenant EDoS Shock & 4-Tier Governance ================")
    mt_reqs, atk_rpm = build_multitenant_edos_workload(conv_trace, seed=2026)
    print(f"Built Multi-Tenant Workload: {len(mt_reqs)} total reqs | Attacker matched normal RPM = {atk_rpm} RPM/tenant")
    exp3_main = []
    for strat in ["S0_RPM_Static", "S1_RPM_BlindScale", "S2_VTC_Static", "S3_VTC_Guardrail"]:
        res = simulate_edos_governance(mt_reqs, calib, strategy=strat, record_ts=True)
        exp3_main.append(res)
        print(f"  {strat:20s} | AtkWin NormSLO={res['normal_attack_window_slo_pct']:6.2f}% | "
              f"FullNormSLO={res['roles']['normal']['slo_attainment_pct']:6.2f}% | "
              f"LegitLongComp={res['roles']['legit_long']['completion_rate_pct']:6.2f}% | "
              f"Cost={res['cost_multiplier_vs_static4']:5.2f}x ({res['gpu_seconds_billed']:6.0f} GPU-s) | "
              f"KVSat={res['kv_saturated_pct_time']:5.1f}%")

    # --- EXP 3B: Guardrail Pareto Sensitivity Sweep ---
    print("\n--- Exp 3B: Budget Guardrail Pareto Sweep (Output Cap x Max Scale GPUs) ---")
    pareto = []
    for out_cap in [320, 480, 640, 900, 1400, 2400]:
        for max_g in [4, 6, 8]:
            res = simulate_edos_governance(
                mt_reqs, calib, strategy="S3_VTC_Guardrail",
                max_gpus_override=max_g, edos_output_cap=out_cap, record_ts=False
            )
            pt = {
                "output_cap": out_cap, "max_gpus": max_g,
                "normal_atk_slo_pct": res["normal_attack_window_slo_pct"],
                "legit_long_comp_pct": res["roles"]["legit_long"]["completion_rate_pct"],
                "cost_multiplier": res["cost_multiplier_vs_static4"],
                "gpu_seconds": res["gpu_seconds_billed"],
            }
            pareto.append(pt)
            print(f"  cap={out_cap:4d} maxG={max_g:2d} | NormAtkSLO={pt['normal_atk_slo_pct']:6.2f}% | LegitLongComp={pt['legit_long_comp_pct']:6.2f}% | Cost={pt['cost_multiplier']:5.2f}x")

    out = {
        "calibration_from_exp1_rtx3090": calib,
        "azure_600s_counts": {"conv": len(conv_trace), "code": len(code_trace), "conv_clipped": conv_clip, "code_clipped": code_clip},
        "exp2a_capacity_evolution": exp2a_sweep,
        "exp2b_pd_disaggregation": exp2b,
        "exp3_edos_governance": {
            "attacker_matched_rpm": atk_rpm,
            "strategies": exp3_main,
            "pareto_sweep": pareto,
        },
    }
    out_path = RES_DIR / "exp2_3_cluster_sim.json"
    out_path.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\n=== EXP 2 & EXP 3 SAVED -> {out_path} ===")


if __name__ == "__main__":
    main()
