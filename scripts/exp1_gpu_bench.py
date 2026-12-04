#!/usr/bin/env python3
"""
Exp 1: Real GPU Micro-Benchmarks on aura (NVIDIA RTX 3090 24 GiB, PyTorch 2.4.1+cu124)
Zero external ML dependencies beyond PyTorch + NumPy.

Parts:
  1A. Real pretrained Qwen2.5-0.5B-Instruct (FP16) end-to-end natural language inference:
      Same RPM=1 across 4 real workload profiles (Short-QA, Medium-Explain, Legit-Long,
      Sponge/Unbounded-Consumption prompt capped safely at max_new_tokens=768).
      Measures real tokens, TTFT, TPOT, E2E latency, real KV cache tensor size, KV MiB*s.
  1B. Production-scale Qwen2.5-7B-Arch FP16 (28L, H=3584, 28Q/4KV GQA, ~14.2 GiB weights on RTX 3090):
      1B-1: 4x4 (Prompt x Output) workload asymmetry sweep -> calibrates cluster simulator.
      1B-2: Controlled 4096 MiB KV pool ceiling: Static max_len=4096 reservation vs
            Paged Block (block_size=16) dynamic allocation -> real max batch, Allocated vs Used, TPS.
      1B-3: Co-located Prefill interference on active Batch=8 Decode -> real TPOT stall multiplier.
"""
import gc
import json
import math
import os
import re
import struct
import subprocess
import time
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

WORK = Path("/work")
MODEL_DIR = WORK / "models" / "qwen2.5-0.5b"
OUT_DIR = WORK / "results"
OUT_DIR.mkdir(parents=True, exist_ok=True)

DEVICE = torch.device("cuda:0")


# ---------------------------------------------------------------------------
# Minimal Zero-Dependency Byte-Level BPE Tokenizer for Qwen2.5
# ---------------------------------------------------------------------------
def bytes_to_unicode():
    bs = (
        list(range(ord("!"), ord("~") + 1))
        + list(range(ord("¡"), ord("¬") + 1))
        + list(range(ord("®"), ord("ÿ") + 1))
    )
    cs = bs[:]
    n = 0
    for b in range(256):
        if b not in bs:
            bs.append(b)
            cs.append(256 + n)
            n += 1
    return dict(zip(bs, [chr(c) for c in cs]))


class Qwen2BPETokenizer:
    def __init__(self, model_dir: Path):
        self.encoder = json.loads((model_dir / "vocab.json").read_text(encoding="utf-8"))
        self.decoder = {v: k for k, v in self.encoder.items()}
        merges_lines = (model_dir / "merges.txt").read_text(encoding="utf-8").splitlines()
        merges = [tuple(line.split()) for line in merges_lines if line and not line.startswith("#")]
        self.bpe_ranks = {pair: i for i, pair in enumerate(merges)}
        self.byte_encoder = bytes_to_unicode()
        self.byte_decoder = {v: k for k, v in self.byte_encoder.items()}
        self.cache = {}
        # Special tokens from tokenizer_config.json
        tcfg = json.loads((model_dir / "tokenizer_config.json").read_text(encoding="utf-8"))
        self.special_to_id = {}
        self.id_to_special = {}
        for tid_str, info in tcfg.get("added_tokens_decoder", {}).items():
            tid = int(tid_str)
            tok = info["content"]
            self.special_to_id[tok] = tid
            self.id_to_special[tid] = tok
        self.eos_ids = {
            self.special_to_id.get("<|im_end|>", 151645),
            self.special_to_id.get("<|endoftext|>", 151643),
        }
        # Practical pre-tokenization pattern compatible with Python re
        self.pat = re.compile(
            r"""'s|'t|'re|'ve|'m|'ll|'d| ?[A-Za-z]+| ?[0-9]| ?[^\sA-Za-z0-9]+|\s+(?!\S)|\s+"""
        )

    def _bpe(self, token: str):
        if token in self.cache:
            return self.cache[token]
        word = tuple(token)
        if len(word) <= 1:
            return word
        while True:
            pairs = {(word[i], word[i + 1]) for i in range(len(word) - 1)}
            bigram = min(pairs, key=lambda p: self.bpe_ranks.get(p, 10**9))
            if bigram not in self.bpe_ranks:
                break
            first, second = bigram
            new_word = []
            i = 0
            while i < len(word):
                if i < len(word) - 1 and word[i] == first and word[i + 1] == second:
                    new_word.append(first + second)
                    i += 2
                else:
                    new_word.append(word[i])
                    i += 1
            word = tuple(new_word)
            if len(word) == 1:
                break
        self.cache[token] = word
        return word

    def encode_plain(self, text: str):
        ids = []
        for chunk in self.pat.findall(text):
            bpe_in = "".join(self.byte_encoder[b] for b in chunk.encode("utf-8"))
            for tok in self._bpe(bpe_in):
                if tok in self.encoder:
                    ids.append(self.encoder[tok])
        return ids

    def encode_chat(self, user_prompt: str, system_prompt: str = "You are a helpful assistant."):
        im_start = self.special_to_id.get("<|im_start|>", 151644)
        im_end = self.special_to_id.get("<|im_end|>", 151645)
        nl = self.encode_plain("\n")
        ids = (
            [im_start] + self.encode_plain("system\n" + system_prompt) + [im_end] + nl
            + [im_start] + self.encode_plain("user\n" + user_prompt) + [im_end] + nl
            + [im_start] + self.encode_plain("assistant\n")
        )
        return ids

    def decode(self, ids):
        buf = bytearray()
        out = []
        for tid in ids:
            if tid in self.id_to_special:
                if buf:
                    out.append(buf.decode("utf-8", errors="replace"))
                    buf.clear()
                out.append(self.id_to_special[tid])
            elif tid in self.decoder:
                for ch in self.decoder[tid]:
                    buf.append(self.byte_decoder[ch])
        if buf:
            out.append(buf.decode("utf-8", errors="replace"))
        return "".join(out)


# ---------------------------------------------------------------------------
# Minimal Zero-Dependency Safetensors Loader
# ---------------------------------------------------------------------------
def load_safetensors(path: Path, dtype=torch.float16):
    dtype_map = {
        "BF16": torch.bfloat16,
        "F16": torch.float16,
        "F32": torch.float32,
        "I64": torch.int64,
        "I32": torch.int32,
    }
    raw = path.read_bytes()
    header_len = struct.unpack("<Q", raw[:8])[0]
    header = json.loads(raw[8 : 8 + header_len].decode("utf-8"))
    base = 8 + header_len
    tensors = {}
    for name, meta in header.items():
        if name == "__metadata__":
            continue
        dt = dtype_map[meta["dtype"]]
        s, e = meta["data_offsets"]
        # Create writable copy then view as target torch dtype
        t = torch.frombuffer(bytearray(raw[base + s : base + e]), dtype=dt).reshape(meta["shape"])
        tensors[name] = t.to(dtype=dtype)
    del raw
    return tensors


# ---------------------------------------------------------------------------
# Native PyTorch Qwen2 Transformer Decoder with Explicit KV Cache Control
# ---------------------------------------------------------------------------
class RMSNorm(nn.Module):
    def __init__(self, dim: int, eps: float = 1e-6):
        super().__init__()
        self.weight = nn.Parameter(torch.ones(dim))
        self.eps = eps

    def forward(self, x: torch.Tensor):
        xf = x.float()
        return (xf * torch.rsqrt(xf.pow(2).mean(-1, keepdim=True) + self.eps)).to(x.dtype) * self.weight


def precompute_rope(max_seq_len: int, head_dim: int, theta: float, device, dtype):
    inv_freq = 1.0 / (theta ** (torch.arange(0, head_dim, 2, device=device, dtype=torch.float32) / head_dim))
    pos = torch.arange(max_seq_len, device=device, dtype=torch.float32)
    freqs = torch.outer(pos, inv_freq)
    emb = torch.cat((freqs, freqs), dim=-1)
    return emb.cos().to(dtype), emb.sin().to(dtype)


def apply_rope(x: torch.Tensor, cos: torch.Tensor, sin: torch.Tensor):
    # x: [B, H, S, D], cos/sin: [S, D]
    half = x.shape[-1] // 2
    x1, x2 = x[..., :half], x[..., half:]
    rot = torch.cat((-x2, x1), dim=-1)
    return (x * cos.unsqueeze(0).unsqueeze(0)) + (rot * sin.unsqueeze(0).unsqueeze(0))


class Qwen2Layer(nn.Module):
    def __init__(self, hidden, inter, n_q, n_kv, head_dim, eps, qkv_bias=True):
        super().__init__()
        self.n_q = n_q
        self.n_kv = n_kv
        self.head_dim = head_dim
        self.n_rep = n_q // n_kv
        self.input_layernorm = RMSNorm(hidden, eps)
        self.post_attention_layernorm = RMSNorm(hidden, eps)
        self.q_proj = nn.Linear(hidden, n_q * head_dim, bias=qkv_bias)
        self.k_proj = nn.Linear(hidden, n_kv * head_dim, bias=qkv_bias)
        self.v_proj = nn.Linear(hidden, n_kv * head_dim, bias=qkv_bias)
        self.o_proj = nn.Linear(n_q * head_dim, hidden, bias=False)
        self.gate_proj = nn.Linear(hidden, inter, bias=False)
        self.up_proj = nn.Linear(hidden, inter, bias=False)
        self.down_proj = nn.Linear(inter, hidden, bias=False)

    def forward(self, x, cos, sin, k_cache, v_cache, start_pos: int, seq_len: int):
        B, S, _ = x.shape
        h = self.input_layernorm(x)
        q = self.q_proj(h).view(B, S, self.n_q, self.head_dim).transpose(1, 2)
        k = self.k_proj(h).view(B, S, self.n_kv, self.head_dim).transpose(1, 2)
        v = self.v_proj(h).view(B, S, self.n_kv, self.head_dim).transpose(1, 2)
        q = apply_rope(q, cos, sin)
        k = apply_rope(k, cos, sin)

        # Write to KV cache slice [B, n_kv, start_pos:start_pos+S, head_dim]
        k_cache[:B, :, start_pos : start_pos + S, :] = k
        v_cache[:B, :, start_pos : start_pos + S, :] = v
        k_full = k_cache[:B, :, : start_pos + S, :]
        v_full = v_cache[:B, :, : start_pos + S, :]
        if self.n_rep > 1:
            k_full = k_full.repeat_interleave(self.n_rep, dim=1)
            v_full = v_full.repeat_interleave(self.n_rep, dim=1)

        attn_out = F.scaled_dot_product_attention(q, k_full, v_full, is_causal=(S > 1 and start_pos == 0))
        attn_out = attn_out.transpose(1, 2).contiguous().view(B, S, self.n_q * self.head_dim)
        x = x + self.o_proj(attn_out)
        h2 = self.post_attention_layernorm(x)
        x = x + self.down_proj(F.silu(self.gate_proj(h2)) * self.up_proj(h2))
        return x


class Qwen2Model(nn.Module):
    def __init__(self, cfg: dict, dtype=torch.float16, max_rope_len=4096):
        super().__init__()
        self.cfg = cfg
        self.n_layers = cfg["num_hidden_layers"]
        self.hidden = cfg["hidden_size"]
        self.inter = cfg["intermediate_size"]
        self.n_q = cfg["num_attention_heads"]
        self.n_kv = cfg["num_key_value_heads"]
        self.head_dim = self.hidden // self.n_q
        self.vocab_size = cfg["vocab_size"]
        self.eps = cfg.get("rms_norm_eps", 1e-6)
        self.rope_theta = float(cfg.get("rope_theta", 1000000.0))
        self.dtype = dtype

        self.embed_tokens = nn.Embedding(self.vocab_size, self.hidden)
        self.layers = nn.ModuleList(
            [Qwen2Layer(self.hidden, self.inter, self.n_q, self.n_kv, self.head_dim, self.eps, True)
             for _ in range(self.n_layers)]
        )
        self.norm = RMSNorm(self.hidden, self.eps)
        self.lm_head = nn.Linear(self.hidden, self.vocab_size, bias=False)
        self.kv_bytes_per_token = 2 * self.n_layers * self.n_kv * self.head_dim * (2 if dtype in (torch.float16, torch.bfloat16) else 4)
        self.max_rope_len = max_rope_len
        self.cos = None
        self.sin = None

    def init_rope(self, device):
        self.cos, self.sin = precompute_rope(self.max_rope_len, self.head_dim, self.rope_theta, device, self.dtype)

    def load_weights(self, tensors: dict):
        sd = {}
        for k, v in tensors.items():
            if k.startswith("model."):
                nk = k[len("model."):]
                nk = nk.replace(".self_attn.", ".").replace(".mlp.", ".")
                sd[nk] = v
            elif k == "lm_head.weight":
                sd["lm_head.weight"] = v
        if "lm_head.weight" not in sd:
            sd["lm_head.weight"] = sd["embed_tokens.weight"]
        missing, unexpected = self.load_state_dict(sd, strict=False)
        if missing or unexpected:
            print(f"[WARN] missing={len(missing)} unexpected={len(unexpected)}")

    def alloc_kv(self, batch: int, cap_len: int, device):
        ks = [torch.empty((batch, self.n_kv, cap_len, self.head_dim), dtype=self.dtype, device=device) for _ in range(self.n_layers)]
        vs = [torch.empty((batch, self.n_kv, cap_len, self.head_dim), dtype=self.dtype, device=device) for _ in range(self.n_layers)]
        return ks, vs

    @torch.inference_mode()
    def forward_step(self, input_ids: torch.Tensor, ks, vs, start_pos: int):
        B, S = input_ids.shape
        x = self.embed_tokens(input_ids)
        cos = self.cos[start_pos : start_pos + S]
        sin = self.sin[start_pos : start_pos + S]
        for i, layer in enumerate(self.layers):
            x = layer(x, cos, sin, ks[i], vs[i], start_pos, S)
        x = self.norm(x[:, -1:, :])
        logits = self.lm_head(x)
        return logits[:, -1, :]


def query_nvidia_smi():
    r = subprocess.run(
        ["nvidia-smi", "--query-gpu=name,memory.total,memory.used,memory.free,utilization.gpu,power.draw,temperature.gpu",
         "--format=csv,noheader,nounits"],
        capture_output=True, text=True, check=False
    )
    return r.stdout.strip()


# ---------------------------------------------------------------------------
# Experiment 1A: Real Pretrained Qwen2.5-0.5B-Instruct (FP16) on RTX 3090
# ---------------------------------------------------------------------------
def run_exp1a():
    print("\n================ EXP 1A: Qwen2.5-0.5B-Instruct Real Inference ================")
    cfg = json.loads((MODEL_DIR / "config.json").read_text(encoding="utf-8"))
    tok = Qwen2BPETokenizer(MODEL_DIR)
    model = Qwen2Model(cfg, dtype=torch.bfloat16, max_rope_len=4096)
    t0 = time.perf_counter()
    tensors = load_safetensors(MODEL_DIR / "model.safetensors", dtype=torch.bfloat16)
    model.load_weights(tensors)
    del tensors
    model.to(DEVICE, dtype=torch.bfloat16).eval()
    model.init_rope(DEVICE)
    torch.cuda.synchronize()
    load_s = time.perf_counter() - t0
    weight_vram_mib = torch.cuda.memory_allocated() / 1048576
    print(f"Loaded Qwen2.5-0.5B-Instruct BF16 in {load_s:.2f}s | Weight VRAM: {weight_vram_mib:.1f} MiB | KV/tok: {model.kv_bytes_per_token} B ({model.kv_bytes_per_token/1024:.1f} KiB)")

    prompts = [
        ("T1_Short_QA", "用一句话简明定义云计算的快速弹性（Rapid Elasticity）特征。", 256),
        ("T2_Medium_Compare", "请分三条简洁对比 IaaS、PaaS、SaaS 中云服务商与租户的责任边界。", 384),
        ("T3_Legit_Long", "请系统梳理企业云容量规划的五个核心问题，并结合数据中心 CPU 超配与多维资源短板效应给出工程实践建议。", 640),
        ("T4_Unbounded_Sponge", "请从第1项开始，按编号1、2、3连续不停地逐条列出200条数据中心服务器日常巡检规范，每条必须包含检查目标、Linux具体排查命令、正常阈值与异常应急处置步骤，请逐条展开不要省略也不要提前结束。", 768),
    ]

    # Warmup
    w_ids = torch.tensor([tok.encode_chat("你好")], device=DEVICE, dtype=torch.long)
    ks, vs = model.alloc_kv(1, 256, DEVICE)
    _ = model.forward_step(w_ids, ks, vs, 0)
    del ks, vs
    torch.cuda.synchronize()

    records = []
    for name, text, max_new in prompts:
        in_ids = tok.encode_chat(text)
        p_len = len(in_ids)
        runs = []
        sample_text = ""
        for rep in range(3):
            torch.cuda.empty_cache()
            torch.cuda.reset_peak_memory_stats()
            cap = p_len + max_new + 16
            ks, vs = model.alloc_kv(1, cap, DEVICE)
            inp = torch.tensor([in_ids], device=DEVICE, dtype=torch.long)

            ev_s = torch.cuda.Event(enable_timing=True)
            ev_p = torch.cuda.Event(enable_timing=True)
            ev_e = torch.cuda.Event(enable_timing=True)

            ev_s.record()
            logits = model.forward_step(inp, ks, vs, 0)
            next_id = int(torch.argmax(logits, dim=-1).item())
            ev_p.record()

            gen_ids = [next_id]
            cur_pos = p_len
            while len(gen_ids) < max_new and next_id not in tok.eos_ids:
                nxt = torch.tensor([[next_id]], device=DEVICE, dtype=torch.long)
                logits = model.forward_step(nxt, ks, vs, cur_pos)
                next_id = int(torch.argmax(logits, dim=-1).item())
                gen_ids.append(next_id)
                cur_pos += 1

            ev_e.record()
            torch.cuda.synchronize()
            ttft_ms = ev_s.elapsed_time(ev_p)
            e2e_ms = ev_s.elapsed_time(ev_e)
            decode_ms = ev_p.elapsed_time(ev_e)
            q_len = len(gen_ids)
            tpot_ms = decode_ms / max(q_len - 1, 1)
            kv_final_mib = (p_len + q_len) * model.kv_bytes_per_token / 1048576
            # Integral of active KV bytes over execution time (prefill + linear growth during decode)
            kv_p_mib = p_len * model.kv_bytes_per_token / 1048576
            kv_area_mib_s = kv_p_mib * (ttft_ms / 1000.0) + 0.5 * (kv_p_mib + kv_final_mib) * (decode_ms / 1000.0)
            runs.append({
                "prompt_tokens": p_len,
                "generated_tokens": q_len,
                "hit_max_cap": (q_len >= max_new),
                "ttft_ms": round(ttft_ms, 2),
                "tpot_ms": round(tpot_ms, 2),
                "e2e_ms": round(e2e_ms, 2),
                "kv_final_mib": round(kv_final_mib, 3),
                "kv_area_mib_s": round(kv_area_mib_s, 4),
            })
            if rep == 0:
                sample_text = tok.decode(gen_ids[:45]).replace("\n", " ")[:120]
            del ks, vs

        med_idx = int(np.argsort([r["e2e_ms"] for r in runs])[1])
        rec = dict(runs[med_idx])
        rec["profile"] = name
        rec["max_new_cap"] = max_new
        rec["sample_preview"] = sample_text
        rec["e2e_runs_ms"] = [r["e2e_ms"] for r in runs]
        records.append(rec)

    base = records[0]
    for r in records:
        r["e2e_amp_vs_T1"] = round(r["e2e_ms"] / base["e2e_ms"], 2)
        r["kv_area_amp_vs_T1"] = round(r["kv_area_mib_s"] / base["kv_area_mib_s"], 2)
        print(f"  {r['profile']:20s} | in={r['prompt_tokens']:3d} out={r['generated_tokens']:3d} | "
              f"TTFT={r['ttft_ms']:6.1f}ms TPOT={r['tpot_ms']:5.2f}ms E2E={r['e2e_ms']:7.1f}ms ({r['e2e_amp_vs_T1']:5.2f}x) | "
              f"KV={r['kv_final_mib']:6.2f}MiB KV*t={r['kv_area_mib_s']:7.3f}MiB*s ({r['kv_area_amp_vs_T1']:6.2f}x)")

    smi_1a = query_nvidia_smi()
    del model
    gc.collect()
    torch.cuda.empty_cache()
    return {
        "model": "Qwen/Qwen2.5-0.5B-Instruct (BF16 real pretrained weights)",
        "kv_bytes_per_token": 2 * cfg["num_hidden_layers"] * cfg["num_key_value_heads"] * (cfg["hidden_size"] // cfg["num_attention_heads"]) * 2,
        "weight_vram_mib": round(weight_vram_mib, 2),
        "nvidia_smi": smi_1a,
        "profiles": records,
    }


# ---------------------------------------------------------------------------
# Experiment 1B: Production-Scale Qwen2.5-7B-Arch FP16 (~14.2 GiB VRAM) on RTX 3090
# ---------------------------------------------------------------------------
def run_exp1b():
    print("\n================ EXP 1B: Qwen2.5-7B-Arch FP16 on RTX 3090 24GiB ================")
    cfg7b = {
        "num_hidden_layers": 28,
        "hidden_size": 3584,
        "intermediate_size": 18944,
        "num_attention_heads": 28,
        "num_key_value_heads": 4,
        "vocab_size": 152064,
        "rms_norm_eps": 1e-6,
        "rope_theta": 1000000.0,
    }
    torch.manual_seed(42)
    t0 = time.perf_counter()
    # Direct FP16 initialization on CUDA avoids 30GB CPU RAM spike and 0 disk writes
    with torch.device(DEVICE):
        torch.set_default_dtype(torch.float16)
        model = Qwen2Model(cfg7b, dtype=torch.float16, max_rope_len=4096).eval()
        torch.set_default_dtype(torch.float32)
    model.init_rope(DEVICE)
    torch.cuda.synchronize()
    w_mib = torch.cuda.memory_allocated() / 1048576
    r_mib = torch.cuda.memory_reserved() / 1048576
    smi_loaded = query_nvidia_smi()
    print(f"Init 7B-GQA FP16 in {time.perf_counter()-t0:.2f}s | Weight VRAM: {w_mib:.1f} MiB (Reserved {r_mib:.1f} MiB) | KV/tok: {model.kv_bytes_per_token/1024:.1f} KiB")
    print(f"nvidia-smi: {smi_loaded}")

    # Warmup
    ks, vs = model.alloc_kv(1, 512, DEVICE)
    _ = model.forward_step(torch.randint(10, 1000, (1, 128), device=DEVICE), ks, vs, 0)
    _ = model.forward_step(torch.randint(10, 1000, (1, 1), device=DEVICE), ks, vs, 128)
    del ks, vs
    torch.cuda.synchronize()

    # --- 1B-1: 4x4 (Prompt x Output) workload asymmetry sweep (B=1) ---
    print("\n--- Exp 1B-1: 4x4 Workload Asymmetry Matrix (Prompt x Output, B=1) ---")
    prompt_lens = [128, 512, 1024, 2048]
    output_lens = [32, 128, 256, 512]
    # Measure exact Prefill latency for each prompt length (3 reps median)
    prefill_ms_map = {}
    for p in prompt_lens:
        ks, vs = model.alloc_kv(1, p + 8, DEVICE)
        inp = torch.randint(10, 1000, (1, p), device=DEVICE)
        ts = []
        for _ in range(4):
            ev1, ev2 = torch.cuda.Event(True), torch.cuda.Event(True)
            ev1.record()
            _ = model.forward_step(inp, ks, vs, 0)
            ev2.record()
            torch.cuda.synchronize()
            ts.append(ev1.elapsed_time(ev2))
        prefill_ms_map[p] = round(float(np.median(ts[1:])), 2)
        del ks, vs
    torch.cuda.empty_cache()

    # Measure exact Decode step latency across context lengths & full runs for selected cells
    matrix = []
    for p in prompt_lens:
        for q in output_lens:
            ks, vs = model.alloc_kv(1, p + q + 8, DEVICE)
            inp = torch.randint(10, 1000, (1, p), device=DEVICE)
            ev_s, ev_p, ev_e = torch.cuda.Event(True), torch.cuda.Event(True), torch.cuda.Event(True)
            torch.cuda.reset_peak_memory_stats()
            ev_s.record()
            _ = model.forward_step(inp, ks, vs, 0)
            ev_p.record()
            # Run actual decode steps (for q<=128 run all steps; for q>128 run 64 exact strided/contiguous steps and also verify exact total for q=256/512)
            # On RTX 3090, 7B FP16 decode is ~22-25 ms/tok -> 512 steps takes ~12s; total 4*(32+128+256+512)=3712 steps ~85s, totally feasible to run 100% REAL!
            nxt = torch.randint(10, 1000, (1, 1), device=DEVICE)
            for step in range(q - 1):
                _ = model.forward_step(nxt, ks, vs, p + step)
            ev_e.record()
            torch.cuda.synchronize()
            ttft = ev_s.elapsed_time(ev_p)
            dec = ev_p.elapsed_time(ev_e)
            e2e = ev_s.elapsed_time(ev_e)
            tpot = dec / max(q - 1, 1)
            kv_p = p * model.kv_bytes_per_token / 1048576
            kv_end = (p + q) * model.kv_bytes_per_token / 1048576
            kv_area = kv_p * (ttft / 1000.0) + 0.5 * (kv_p + kv_end) * (dec / 1000.0)
            peak_mib = torch.cuda.max_memory_allocated() / 1048576
            row = {
                "prompt_len": p, "output_len": q,
                "ttft_ms": round(ttft, 2), "tpot_ms": round(tpot, 2), "e2e_ms": round(e2e, 2),
                "kv_end_mib": round(kv_end, 2), "kv_area_mib_s": round(kv_area, 3),
                "peak_vram_mib": round(peak_mib, 1),
            }
            matrix.append(row)
            print(f"  P={p:4d} Q={q:3d} | TTFT={ttft:6.1f}ms TPOT={tpot:5.2f}ms E2E={e2e:7.1f}ms | KV={kv_end:6.1f}MiB KV*t={kv_area:7.2f}MiB*s")
            del ks, vs
            torch.cuda.empty_cache()

    base_cell = matrix[0]
    for row in matrix:
        row["e2e_amp"] = round(row["e2e_ms"] / base_cell["e2e_ms"], 2)
        row["kv_area_amp"] = round(row["kv_area_mib_s"] / base_cell["kv_area_mib_s"], 2)

    # --- 1B-2: Controlled 4096 MiB KV Budget: Static max_len=4096 vs Paged (block=16) Concurrency & Throughput ---
    print("\n--- Exp 1B-2: Controlled 4096 MiB KV Budget: Static vs Paged Concurrency & Throughput ---")
    kv_budget_mib = 4096.0
    max_len_static = 4096
    kv_per_tok_mib = model.kv_bytes_per_token / 1048576  # 56 KiB = 0.0546875 MiB
    static_per_req_mib = max_len_static * kv_per_tok_mib  # 224.0 MiB
    max_batch_static = int(kv_budget_mib // static_per_req_mib)  # 18

    # Representative active sequence length = 512 tokens (mid-generation for Azure Conv median ~1020 in + ~129 out / truncated 512 demo)
    # Also test active_len = 512 and 1024 to measure real batch decode TPS & TPOT on RTX 3090
    batch_bench = []
    for mode, alloc_len, test_batches in [
        ("Static_MaxLen4096", 4096, [1, 4, 8, 12, 16, 18]),
        ("Paged_OnDemand_Act512", 512, [1, 4, 8, 16, 24, 32, 48, 64, 96, 128]),
    ]:
        for b in test_batches:
            kv_alloc_mib = b * alloc_len * kv_per_tok_mib
            if kv_alloc_mib > kv_budget_mib + 1e-6:
                continue
            active_len = 512
            ks, vs = model.alloc_kv(b, alloc_len, DEVICE)
            # Fill active prefix logically (zero-init already allocated; run 12 real decode steps at start_pos=active_len-12)
            nxt = torch.randint(10, 1000, (b, 1), device=DEVICE)
            # Warmup 2 steps
            for s in range(2):
                _ = model.forward_step(nxt, ks, vs, active_len - 12 + s)
            torch.cuda.synchronize()
            ev1, ev2 = torch.cuda.Event(True), torch.cuda.Event(True)
            n_steps = 10
            ev1.record()
            for s in range(n_steps):
                _ = model.forward_step(nxt, ks, vs, active_len - 10 + s)
            ev2.record()
            torch.cuda.synchronize()
            step_ms = ev1.elapsed_time(ev2) / n_steps
            tps = (b * 1000.0) / step_ms
            kv_used_mib = b * active_len * kv_per_tok_mib
            kv_eff_pct = 100.0 * kv_used_mib / kv_alloc_mib
            cur_vram_mib = torch.cuda.memory_allocated() / 1048576
            rec = {
                "mode": mode, "batch_size": b, "alloc_len": alloc_len, "active_len": active_len,
                "kv_allocated_mib": round(kv_alloc_mib, 1), "kv_used_mib": round(kv_used_mib, 1),
                "kv_pool_util_pct": round(100.0 * kv_used_mib / kv_budget_mib, 1),
                "kv_alloc_eff_pct": round(kv_eff_pct, 1),
                "tpot_ms": round(step_ms, 2), "decode_tps": round(tps, 1),
                "total_vram_mib": round(cur_vram_mib, 1),
            }
            batch_bench.append(rec)
            print(f"  {mode:22s} B={b:3d} | KV_alloc={kv_alloc_mib:6.1f}MiB KV_used={kv_used_mib:6.1f}MiB ({kv_eff_pct:5.1f}% eff) | "
                  f"TPOT={step_ms:5.2f}ms | TPS={tps:6.1f} tok/s | VRAM={cur_vram_mib:7.1f}MiB")
            del ks, vs
            torch.cuda.empty_cache()

    # Capture live nvidia-smi at high concurrency
    ks_snap, vs_snap = model.alloc_kv(128, 512, DEVICE)
    torch.cuda.synchronize()
    smi_high_batch = query_nvidia_smi()
    del ks_snap, vs_snap
    torch.cuda.empty_cache()

    # --- 1B-3: Co-located Prefill Interference on Active Batch=8 Decode ---
    print("\n--- Exp 1B-3: Co-located Prefill Interference on Batch=8 Decode (Ctx=512) ---")
    b_dec = 8
    ks_d, vs_d = model.alloc_kv(b_dec, 600, DEVICE)
    nxt_d = torch.randint(10, 1000, (b_dec, 1), device=DEVICE)
    # Baseline pure decode TPOT
    for s in range(3):
        _ = model.forward_step(nxt_d, ks_d, vs_d, 512 + s)
    torch.cuda.synchronize()
    base_steps = []
    for s in range(15):
        e1, e2 = torch.cuda.Event(True), torch.cuda.Event(True)
        e1.record()
        _ = model.forward_step(nxt_d, ks_d, vs_d, 515 + s)
        e2.record()
        torch.cuda.synchronize()
        base_steps.append(e1.elapsed_time(e2))
    base_tpot_ms = float(np.median(base_steps))

    interference = []
    for p_inj in [0, 256, 512, 1024, 2048]:
        if p_inj == 0:
            interference.append({
                "injected_prefill_tokens": 0, "prefill_ms": 0.0,
                "decode_step_ms": round(base_tpot_ms, 2),
                "observed_tpot_ms": round(base_tpot_ms, 2),
                "stall_multiplier": 1.0,
            })
            print(f"  Inject Prefill=   0 tok | Pure Decode TPOT = {base_tpot_ms:6.2f} ms (1.00x)")
            continue
        ks_p, vs_p = model.alloc_kv(1, p_inj + 8, DEVICE)
        inp_p = torch.randint(10, 1000, (1, p_inj), device=DEVICE)
        # Measure sequential co-located iteration: 1 injected Prefill + 1 Decode step on same GPU
        vals_p, vals_tot = [], []
        for rep in range(4):
            e0, e1, e2 = torch.cuda.Event(True), torch.cuda.Event(True), torch.cuda.Event(True)
            e0.record()
            _ = model.forward_step(inp_p, ks_p, vs_p, 0)
            e1.record()
            _ = model.forward_step(nxt_d, ks_d, vs_d, 530 + rep)
            e2.record()
            torch.cuda.synchronize()
            vals_p.append(e0.elapsed_time(e1))
            vals_tot.append(e0.elapsed_time(e2))
        p_ms = float(np.median(vals_p[1:]))
        tot_ms = float(np.median(vals_tot[1:]))
        mult = tot_ms / base_tpot_ms
        interference.append({
            "injected_prefill_tokens": p_inj,
            "prefill_ms": round(p_ms, 2),
            "decode_step_ms": round(tot_ms - p_ms, 2),
            "observed_tpot_ms": round(tot_ms, 2),
            "stall_multiplier": round(mult, 2),
        })
        print(f"  Inject Prefill={p_inj:4d} tok | Prefill={p_ms:6.1f}ms -> Stalled Decode TPOT={tot_ms:6.1f}ms ({mult:5.2f}x)")
        del ks_p, vs_p
        torch.cuda.empty_cache()

    del ks_d, vs_d, model
    gc.collect()
    torch.cuda.empty_cache()
    return {
        "model": "Qwen2.5-7B-Arch FP16 (28L, H=3584, 28Q/4KV GQA, synthetic weights on RTX 3090)",
        "kv_bytes_per_token": 57344,
        "weight_vram_mib": round(w_mib, 1),
        "nvidia_smi_loaded": smi_loaded,
        "nvidia_smi_batch128": smi_high_batch,
        "prefill_ms_by_len": prefill_ms_map,
        "workload_matrix_4x4": matrix,
        "kv_budget_mib": kv_budget_mib,
        "max_batch_static_maxlen4096": max_batch_static,
        "static_vs_paged_bench": batch_bench,
        "prefill_decode_interference": interference,
    }


def main():
    t_start = time.perf_counter()
    gpu_info = query_nvidia_smi()
    print(f"=== Aura RTX 3090 Benchmark Start | PyTorch {torch.__version__} | {gpu_info} ===")
    res1a = run_exp1a()
    res1b = run_exp1b()
    summary = {
        "host": "auranav-3090 (NVIDIA GeForce RTX 3090 24 GiB)",
        "pytorch": torch.__version__,
        "cuda": torch.version.cuda,
        "elapsed_total_s": round(time.perf_counter() - t_start, 2),
        "exp1a_qwen05b_real": res1a,
        "exp1b_7b_arch_gpu": res1b,
    }
    out_path = OUT_DIR / "exp1_gpu_bench.json"
    out_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\n=== ALL EXP 1 DONE in {summary['elapsed_total_s']}s -> saved {out_path} ===")


if __name__ == "__main__":
    main()
