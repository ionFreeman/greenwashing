# Extraction Run Times and Computational Performance Audit
**Project:** GreenwashingTriples — Corporate SEC Form 10-K Climate Claims Extraction  
**Author:** Ion Freeman, DPS Candidate, Pace University  
**Date:** November 21, 2026  

---

### 1. Executive Summary & Hardware Setup

All local language model inference was executed on a single standard consumer workstation without multi-GPU pooling or enterprise cloud dependencies:
- **Local GPU:** Single **NVIDIA GeForce RTX 4060 (8 GB VRAM)**
- **Quantization:** 4-bit (`Q4_K_M`) via Ollama engine
- **Context Window:** `num_ctx = 8,192` tokens
- **Inference Parameter:** `temperature = 0.0` (fully deterministic decoding)
- **Scope per Pass:** 100 SEC Form 10-K filings (S&P 100 seed set) containing **1,265 candidate 800-word context windows** (averaging 13.3 windows per company).

---

### 2. Comprehensive Extraction Run Times Comparison

| Extraction Run | Architecture / Execution Engine | Corpus Scope | Active Duration | Avg Time / Filing | Avg Time / Window | Windows / Min |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: |
| **Round 1 (Baseline)** | Qwen 2.5 7B (Naive Zero-Shot Prompt) on local RTX 4060 | 100 S&P 100 10-Ks | **1h 47m 09s** (107.2 min) | 64.3 sec | 5.08 sec | 11.8 win/min |
| **Gemini Cloud Benchmark** | Gemini 4 Argon & Gemini 3.1 Pro (Cloud REST API) | 100 S&P 100 10-Ks (7 Batches) | **3h 03m 56s** (183.9 min) | 110.4 sec | 8.72 sec | 6.9 win/min |
| **Round 2 Iter 1** | Qwen 2.5 7B (Prompt Iter 1) on local RTX 4060 | 100 S&P 100 10-Ks | **1h 09m 54s** (69.9 min) | 41.9 sec | 3.32 sec | 18.1 win/min |
| **Round 2 Iter 2** | Qwen 2.5 7B (Prompt Iter 2) on local RTX 4060 | 100 S&P 100 10-Ks | **1h 01m 54s** (61.9 min) | 37.1 sec | 2.94 sec | 20.4 win/min |
| **Round 2 Iter 3 (Converged)** | Qwen 2.5 7B (Prompt Iter 3) on local RTX 4060 | 100 S&P 100 10-Ks | **1h 16m 00s** (76.0 min) | 45.6 sec | 3.61 sec | 16.6 win/min |
| **Round 2 Iter 4** | Qwen 2.5 7B (Prompt Iter 4) on local RTX 4060 | 100 S&P 100 10-Ks | **1h 17m 06s** (77.1 min) | 46.3 sec | 3.66 sec | 16.4 win/min |

> **Key Finding for Chapter 3 & 4:**  
> Running **Qwen 2.5 7B locally on an 8 GB consumer GPU** achieved an average extraction speed of **3.38 seconds per context window** (~42.7 seconds per 10-K filing). This represents a **2.6x speedup over remote Cloud API batches** (which were throttled by rate limits and network latency), while incurring **$0.00 marginal compute cost** and zero external data transmission.

---

### 3. Detailed Round 2 Convergence Loop Timeline (Nov 19, 2026)

The entire automated 4-iteration prompt convergence pipeline ran autonomously from start to finish in **4 hours, 54 minutes, and 59 seconds**:

- **Start Time (UTC):** `2026-11-19T06:33:33` (01:33:33 EST)
- **Finish Time (UTC):** `2026-11-19T11:28:32` (06:28:32 EST)
- **Total Local GPU Inference Time:** 4 hours 44 minutes 54 seconds (284.9 minutes) across 5,060 context window evaluations.
- **Total Bipartite Hungarian Evaluation Time:** 6.0 seconds cumulative across all 4 iterations.
- **Total Frontier Optimizer (Neon) Audit Time:** 6.6 minutes cumulative across all 3 optimization turns.

```
01:33:33 EST  [Pipeline Launch] Preflight checks & baseline evaluation loaded
01:35:02 EST  ├── Iteration 1 Qwen Extraction Started (100 filings)
02:45:22 EST  │   └── Extraction Finished [69.9 min] -> Eval (1.2s) -> Neon Audit (2.1 min)
02:47:28 EST  ├── Iteration 2 Qwen Extraction Started (100 filings)
03:49:51 EST  │   └── Extraction Finished [61.9 min] -> Eval (1.8s) -> Neon Audit (2.7 min)
03:52:36 EST  ├── Iteration 3 Qwen Extraction Started (100 filings)
05:09:06 EST  │   └── Extraction Finished [76.0 min] -> Eval (1.4s) -> Neon Audit (1.8 min)
05:10:58 EST  ├── Iteration 4 Qwen Extraction Started (100 filings)
06:28:30 EST  │   └── Extraction Finished [77.1 min] -> Eval (1.6s)
06:28:32 EST  [Convergence Achieved] Pareto stability confirmed; Winning Prompt: Round 2 Iter 3
```
