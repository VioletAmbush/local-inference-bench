# 256K context with 84-94 GB models on one RTX 3090, X299 and DDR4

I wanted to see how far I could push the 9-year-old X299 workstation I have.

**i9-7980XE** on ASUS ROG Rampage VI Extreme X299 | **128 GB DDR4 RAM** (4-channel, 3200 MT/s, 8 DIMMs) | **1x Dell OEM 3090 24 GB**

## 1. Questions

- What kind of performance I could expect out of it?
- How many token/sec?
- How long until first token?
- How long until first visible token under different tasks?
- Can I trust model's answers across a full context?
- What kinds of thermals this setup will have under inference load?
- How much power can I save using undervolting?

Strata let me use the machine’s 128 GB of system DDR4 RAM alongside the GPU (Although its reported expert cache was below 64 GB RAM). I ran 6 tests against 5 builds of Qwen3.8-flash-next each.

## 2. Short answers

At 256K, the first token took **111 seconds** on average at stock. The next 511 took **6 seconds**. All 512 were reasoning tokens.

- **Speed** — 76.8–87.8 tok/s at 256K, stock (per-build medians).
- **First visible text** — 9 s for math, 13 s for chat, 39 s for Python (4K, stock). For 256K ticket lookups at 825 mV, per-build medians ranged from 139 to 150 s. Individual requests took 121–159 s.
- **Accuracy** — At 256K, 100/100 correct lookups and pairs for existing tickets. For missing tickets, I still got a receipt in 9/25 replies.
- **Stock → 825 mV** — 293 → 257 W across 4K–256K. **10.8% less GPU energy, 1.7% longer runtime.** Sustained 4K saved 3.6%.
- **Thermals** — Peak core temperature fell from 79.3 to 76.5 °C in the context test. Memory hit **100 °C** on both profiles.

## 3. Long answers

[Tests](#tests) · [Speed](#speed-vs-context) · [Builds](#five-builds-at-256k) · [Answers](#time-to-first-visible-text) · [Retrieval](#retrieval) · [Undervolting](#undervolting) · [Thermals](#thermals) · [Settings](#settings) · [Requests](#request-a-benchmark) · [Support](#support-this-project)

### Tests

All five builds. A–E at stock and 825 mV. F at 825 mV only.

| Test | Task | Results |
|---|---|---|
| **A · Basic checks** | Instructions, retrieval, tool calls and speed | 120/120 checks passed. In 26/90 speed trials, the model finished before the 512-token limit. |
| **B · Sustained load** | 4K library logs, 15 minutes per run | 853 requests across 10 runs |
| **C · Briefing** | 150–200 words on three events, 4K input | 30 replies |
| **D · Context** | 4K–256K, 3 library logs per size | 180 requests |
| **E · Everyday tasks** | Math, chat, fiction and Python at 4K | 120 replies |
| **F · Retrieval** | Ticket lookups at 32K, 128K and 256K | 75 replies, 375 scored items |

B and D used 512 reasoning tokens per request. No visible answer. With higher limits (8,192 for C, 4,096 for E and F), all 225 replies finished normally. I scored accuracy only in A and F.

### Speed vs context

Test D, stock. 15 requests per row. Median speeds and first-token times. Mean total time.

| Input tokens | Read tok/s | First token | Generate tok/s | Total |
|---:|---:|---:|---:|---:|
| 4,093–4,116 | 548 | 7.5 s | 85.9 | 12.8 s |
| 16,377–16,381 | 1,806 | 9.1 s | 91.3 | 14.8 s |
| 32,768–32,782 | 2,323 | 14.2 s | 89.0 | 21.2 s |
| 65,535–65,556 | 2,316 | 28.4 s | 89.3 | 33.9 s |
| 127,997–128,017 | 2,473 | 52.0 s | 86.7 | 58.0 s |
| **255,997–256,009** | **2,332** | **110.1 s** | **81.0** | **117.5 s** |

At 256K, **94.7% of the wait** came before the first token. All 180 prompts fit. Zero reported prompt-token reuse.

Model already loaded. Loading took **86.8 s** (median of 35 loads, range 82.6–99.0 s).

### Five builds at 256K

Test D. Median of 3 prompts per build and profile. GGUF sizes in decimal GB.

| Build | Size | First token, stock | First token, 825 mV | Stock tok/s | 825 mV tok/s |
|---|---:|---:|---:|---:|---:|
| ISTA-DASLab IQ3_S | 83.62 GB | 110.0 s | 111.6 s | 84.1 | 78.7 |
| DavidAU V1 IQ3_S | 83.86 GB | 110.0 s | 111.7 s | **87.8** | **79.7** |
| DavidAU V2 IQ3_S | 83.86 GB | 110.1 s | 111.5 s | 80.1 | 77.4 |
| DavidAU V2 UD-IQ4_XS | 93.67 GB | 113.4 s | 113.5 s | 79.0 | 73.9 |
| Unsloth UD-IQ4_XS | 93.67 GB | 113.6 s | 115.5 s | 76.8 | 72.0 |

DavidAU V1 led on both profiles. Individual stock runs spanned 72.4–93.5 tok/s. Tuning, templates and conversions varied too.

V1’s first shard changed under the same filename. I used revision `68b66cad38a158be1663e1bf177eb3a0ef8360c5` (shard 1, 55,063,664,928 bytes).

### Time to first visible text

At stock, chat and Python both started reasoning after about 4.5 s. I waited **nearly 3× as long** for code to appear.

| Task | Visible, stock | Visible, 825 mV | Finished, stock |
|---|---:|---:|---:|
| Allocate 8 spare chairs | 9.1 s | 9.2 s | 10.6 s |
| Advise a volunteer | 13.4 s | 13.5 s | 14.6 s |
| Write a story | 31.5 s | 33.2 s | 33.8 s |
| Write a memo | 32.1 s | 32.3 s | 34.0 s |
| Write a Python function | 39.2 s | 41.3 s | 43.5 s |

Tests C and E. About 4K input tokens. 15 requests per task and profile, medians shown.

### Retrieval

Test F, 825 mV. Five builds × five synthetic registers per length. Each prompt asked for 3 receipts, 1 ordered pair and 1 missing ticket. Each queried ID had a near match one digit away.

| Input tokens | Present items correct | Missing ticket identified | Fully correct JSON replies |
|---:|---:|---:|---:|
| 32,766 | 99/100 | 25/25 | 24/25 |
| 128,004 | 100/100 | 22/25 | 22/25 |
| **256,002** | **100/100** | **16/25** | **16/25** |

**Ticket `746881` was missing.** Three builds gave me receipt `581420` for `746882`. One used `748681`. Only DavidAU V1 answered `ABSENT`.

**362/375 items correct.** 62/75 replies passed all five checks in the required JSON format. Registers varied by length. I didn’t test recall on real documents.

### Undervolting

Stock → 825 mV. Same build, prompt and output length in each pair. GPU board only.

| Workload | Pairs | Average power | Energy | Time |
|---|---:|---:|---:|---:|
| Sustained 4K | 405 | 185.5 → 175.9 W | −3.6% | +1.7% |
| **4K–256K** | **90** | **293.2 → 257.2 W** | **−10.8%** | **+1.7%** |
| 256K subset | 15 | 312.4 → 278.8 W | −9.3% | +1.7% |

**Test D by input size** · 15 pairs per row

| Input | Median tok/s | Mean Wh per request | Energy saved |
|---:|---:|---:|---:|
| 4K | 85.9 → 81.4 | 0.53 → 0.50 | 4.8% |
| 16K | 91.3 → 87.7 | 1.07 → 0.88 | 17.9% |
| 32K | 89.0 → 87.9 | 1.58 → 1.34 | 15.0% |
| 64K | 89.3 → 83.1 | 2.73 → 2.38 | 12.8% |
| 128K | 86.7 → 82.1 | 4.93 → 4.40 | 10.6% |
| **256K** | **81.0 → 78.7** | **10.20 → 9.25** | **9.3%** |

**85/90 requests used less energy** in Test D. At 256K, generation slowed 3.4–9.2% by build. Mean request time rose from 117.5 to 119.5 s.

I integrated NVIDIA board power at 1 Hz during prompt processing and generation. Percentages use unrounded totals. CPU, RAM, PSU losses, loading and pauses excluded.

### Thermals

Test D. Peak temperatures during requests. Median HWiNFO voltage and clock at ≥90% GPU load.

| Reading | Stock | 825 mV |
|---|---:|---:|
| Core voltage | 0.8875 V | 0.8250 V |
| Core clock | 1,710 MHz | 1,650 MHz |
| GPU core | 79.3 °C | 76.5 °C |
| Hotspot | 94.9 °C | 93.0 °C |
| Memory junction | 100 °C | 100 °C |

**15 minutes at 4K** (Test B). First vs last 3 minutes. Medians across five builds.

| Profile | Minutes | Generate tok/s | Board power | Core peak | Memory peak |
|---|---:|---:|---:|---:|---:|
| Stock | 1–3 | 86.60 | 185.9 W | 70.4 °C | 86 °C |
| Stock | 13–15 | 87.25 | 185.9 W | 70.9 °C | 90 °C |
| 825 mV | 1–3 | 85.35 | 173.3 W | 66.3 °C | 86 °C |
| 825 mV | 13–15 | 83.10 | 176.0 W | 67.3 °C | 92 °C |

B ran continuously. I used all 853 requests here and the first 81 per run for the energy comparison.

**Excluded runs** — My initial 102 °C memory junction cutoff stopped two Test F attempts. I excluded both and raised the benchmark cutoff to 105 °C for the final two runs. Memory peaked at 100 °C across completed Test F runs.

### Settings

**How did 84–94 GB fit?** In Test D, Strata reported 46.84–56.24 GiB for model experts in RAM. The GPU cached 14.57–14.81 GiB of experts within 22.21–22.40 GiB of total VRAM use.

| Setting | Configuration |
|---|---|
| Software | Windows 10 Pro 19045 · NVIDIA 621.47 · Strata CLI 0.2.24 / control 0.1.72 / engine 0.1.73 |
| GPU | Dell OEM 3090, 350 W limit · Stock vs MSI Afterburner curve targeting 1,650 MHz at 825 mV |
| Context window | 131,072 tokens for A–C and E · 262,144 for D and F at every size |
| Inference | Auto expert cache and prefill · INT8 KV cache, 32,768 resident tokens · Multi-token prediction depth 4, minimum probability 0.5 |
| Requests | One at a time, text only · Vision and prompt-cache spread enabled · Default thinking and sampling for B–F |
| Order | Fresh load per test (C and E shared one), 15 s idle, warm-up. D and F rotated input sizes with 30 s pauses. |
| Cooling | Mesh front · 3 × 120 mm front, 1 × 120 mm rear, none on top · GPU: Stock cooler · Kryonaut paste and Thermalright Extreme Odyssey pads · Air conditioned room. |
| CPU cooler and PSU | PC Cooler GI-D66A Halo FRGB · Cooler Master XG Plus 750 Platinum |

---

### Request a benchmark

**Same RTX 3090 with a i7-6700?** I’m considering that comparison next.

I take paid benchmark requests. Send the model, hardware and comparison you need. I’ll confirm scope and price upfront. You get the report and measurements.

[**violetambush@protonmail.com**](mailto:violetambush@protonmail.com)

### Support this project

Donations help fund future benchmarks and hardware upgrades. **USDT preferred. USDC and BNB welcome.**

> **Use BNB Smart Chain (BEP20) only.** If you choose the wrong network, you may lose your funds permanently.

```text
0xcad90E41947a12bdd68E4d23eca16F49c2382FBf
```

### Licenses

Original Python code · [MIT](https://opensource.org/license/mit)  
Original report, charts, synthetic prompts and dataset · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) where rights apply. Third-party material retains its own terms.

*VioletAmbush · 15–20 December 2026 · v1.0*
