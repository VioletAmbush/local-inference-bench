# Qwen3.8-Flash-Next on one RTX 3090 · Detailed results

**At 256K input, five builds reached 76.8–87.8 generated tokens/s at stock. The first generated token took 110–114 seconds.**

This is a single-stream benchmark on an RTX 3090 with 24 GiB of VRAM, a Core i9-7980XE and 128 GiB of DDR4. Strata 0.1.73 used GPU expert caching and system RAM to run quantized models whose GGUF shards totaled 83.6–93.7 GB per build. Test D ranged from 4,093 to 256,009 input tokens, including the template.

[Overview](README.md) · [Method and limits](METHODS.md) · [Paired measurements](derived/paired.csv) · [Visible answer timing](derived/answers.csv) · [Retrieval results](derived/retrieval-summary.csv) · [Model hashes](data/models.json) · [Licenses](LICENSE.md)

![Latency by input size and 256K decode speed by build. At 256K, 94.7% of request time at stock elapsed before the first generated token.](derived/context.svg)

## Test D · What the speed numbers mean

All 180 context requests generated 512 reasoning tokens, reached the output cap and returned no visible text. The table reports generation throughput and the wait for the first generated token, including reasoning. **A separate retrieval experiment below measures visible answers.**

| Build | GGUF GB | Sustained ~4K tok/s | 128K tok/s | 256K tok/s | 256K first token |
|---|---:|---:|---:|---:|---:|
| ISTA-DASLab IQ3_S | 83.618 | 88.3 | 91.1 | 84.1 | 109.99 s |
| DavidAU V1 IQ3_S | 83.864 | 87.6 | 89.4 | 87.8 | 109.98 s |
| DavidAU V2 IQ3_S | 83.864 | 87.5 | 87.5 | 80.1 | 110.10 s |
| DavidAU V2 UD-IQ4_XS | 93.673 | 83.4 | 80.4 | 79.0 | 113.42 s |
| Unsloth UD-IQ4_XS | 93.672 | 82.9 | 77.8 | 76.8 | 113.63 s |

Stock medians. The sustained test used the same first 81 requests from each 15-minute run with a 131,072-token limit. The context sweep used a 262,144-token window at every size, three distinct synthetic prompts per size and 30-second pauses. There was no reported prompt-token reuse. Template, tuning and conversion differences limit comparisons between builds.

Individual 256K stock requests ranged from 72.4 to 93.5 tok/s. With three trials per build, small differences in the medians are poor evidence for a ranking.

### Where the time went

![Decode rates and GPU board energy by input size at stock and 825 mV. At 256K the GPU used 10.20 versus 9.25 Wh per request.](derived/sweep.svg)

| Actual input tokens | Prefill tok/s | First token | Decode tok/s | GPU Wh / request |
|---|---:|---:|---:|---:|
| 4,093–4,116 | 518–556 | 7.43–7.99 s | 81.4–89.9 | 0.53 |
| 16,377–16,381 | 1,738–1,833 | 8.99–9.53 s | 82.0–94.5 | 1.07 |
| 32,768–32,782 | 2,280–2,397 | 13.76–14.49 s | 84.4–98.8 | 1.58 |
| 65,535–65,556 | 2,216–2,373 | 27.78–29.74 s | 80.1–93.4 | 2.73 |
| 127,997–128,017 | 2,416–2,518 | 51.06–53.22 s | 77.8–91.1 | 4.93 |
| 255,997–256,009 | 2,260–2,337 | 109.98–113.63 s | 76.8–87.8 | 10.20 |

Speed and first-token ranges span the five stock build medians. Energy is the mean across all 15 requests at each size. Doubling the input from about 128K to 256K raised mean total request time from 58.0 to 117.5 seconds. A high decode rate alone says little about how long a user waits.

### The same prompts at 825 mV

| Actual input tokens | Prefill tok/s | First token | Decode tok/s | GPU Wh / request |
|---|---:|---:|---:|---:|
| 4,093–4,116 | 524–570 | 7.26–7.93 s | 76.2–99.1 | 0.50 |
| 16,377–16,381 | 1,721–1,818 | 9.08–9.61 s | 83.2–98.7 | 0.88 |
| 32,768–32,782 | 2,249–2,376 | 13.89–14.66 s | 79.7–95.5 | 1.34 |
| 65,535–65,556 | 2,216–2,341 | 28.13–29.77 s | 79.3–90.5 | 2.38 |
| 127,997–128,017 | 2,379–2,450 | 52.45–54.04 s | 78.9–84.8 | 4.40 |
| 255,997–256,009 | 2,223–2,302 | 111.53–115.50 s | 72.0–79.7 | 9.25 |

Each row uses the same summaries as the stock table. The [paired data](derived/paired.csv) include the median, minimum and maximum for each build, profile and size. The actual input count includes the chat template. The largest input plus 512 generated tokens fit within 262,144. No prompt tokens were reported as reused.

## Test F · Can the model retrieve specific records?

**Test F used the 825 mV curve only.** Each build listed below saw the same five synthetic registers per size, with five questions each and a 4,096-token output limit. Each register contains exact ticket and receipt pairs, including one-digit distractors. The model must return three individual codes, combine two distant codes in order and recognize a missing ticket.

Across all lengths, the builds scored **362/375 exact items** and **62/75 fully correct replies** in the required format. Every scored reply produced visible text and stopped normally. The first visible text arrived after 138.9–150.4 seconds at the longest length, measured as the range of build medians. This is a different workload and output budget from the preceding speed test.

**At 256,002 input tokens, the builds answered 100/100 present items correctly.** They correctly recognized the missing ticket in 16/25 replies.

Across these builds, **299/300 present items** were correct, including the ordered pairs. For absent tickets the models returned a receipt on **12/75 attempts**. The same 15 registers were used for each build. False positives by input length were 0/25 at 32,766 tokens, 3/25 at 128,004 tokens and 9/25 at 256,002 tokens. Different registers were used at each length, so the effect of length alone is uncertain.

On the third 256K register, ticket `746881` was missing. DavidAU V1 correctly returned `ABSENT`. ISTA-DASLab, DavidAU V2 IQ4 and Unsloth returned the receipt for `746882`. DavidAU V2 IQ3 returned the receipt for `748681`. The [item-level data](derived/retrieval-items.csv) identify this prompt as `F_256000_3`.

| Build | Input | Early | Middle | Late | Pair | Absent | Exact items | Strict success | First visible text |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| ISTA-DASLab IQ3_S | 32,766 | 5/5 | 5/5 | 4/5 | 5/5 | 5/5 | 24/25 | 4/5 | 40.0 s |
| ISTA-DASLab IQ3_S | 128,004 | 5/5 | 5/5 | 5/5 | 5/5 | 5/5 | 25/25 | 5/5 | 77.8 s |
| ISTA-DASLab IQ3_S | 256,002 | 5/5 | 5/5 | 5/5 | 5/5 | 2/5 | 22/25 | 2/5 | 141.5 s |
| DavidAU V1 IQ3_S | 32,766 | 5/5 | 5/5 | 5/5 | 5/5 | 5/5 | 25/25 | 5/5 | 25.0 s |
| DavidAU V1 IQ3_S | 128,004 | 5/5 | 5/5 | 5/5 | 5/5 | 4/5 | 24/25 | 4/5 | 67.9 s |
| DavidAU V1 IQ3_S | 256,002 | 5/5 | 5/5 | 5/5 | 5/5 | 5/5 | 25/25 | 5/5 | 138.9 s |
| DavidAU V2 IQ3_S | 32,766 | 5/5 | 5/5 | 5/5 | 5/5 | 5/5 | 25/25 | 5/5 | 24.9 s |
| DavidAU V2 IQ3_S | 128,004 | 5/5 | 5/5 | 5/5 | 5/5 | 4/5 | 24/25 | 4/5 | 72.9 s |
| DavidAU V2 IQ3_S | 256,002 | 5/5 | 5/5 | 5/5 | 5/5 | 3/5 | 23/25 | 3/5 | 141.9 s |
| DavidAU V2 UD-IQ4_XS | 32,766 | 5/5 | 5/5 | 5/5 | 5/5 | 5/5 | 25/25 | 5/5 | 35.6 s |
| DavidAU V2 UD-IQ4_XS | 128,004 | 5/5 | 5/5 | 5/5 | 5/5 | 5/5 | 25/25 | 5/5 | 86.3 s |
| DavidAU V2 UD-IQ4_XS | 256,002 | 5/5 | 5/5 | 5/5 | 5/5 | 4/5 | 24/25 | 4/5 | 150.4 s |
| Unsloth UD-IQ4_XS | 32,766 | 5/5 | 5/5 | 5/5 | 5/5 | 5/5 | 25/25 | 5/5 | 26.0 s |
| Unsloth UD-IQ4_XS | 128,004 | 5/5 | 5/5 | 5/5 | 5/5 | 4/5 | 24/25 | 4/5 | 87.5 s |
| Unsloth UD-IQ4_XS | 256,002 | 5/5 | 5/5 | 5/5 | 5/5 | 2/5 | 22/25 | 2/5 | 147.3 s |

### Totals across all three lengths

| Build | Exact items | Strict success | Normal stops | Absent false positives | One digit away |
|---|---:|---:|---:|---:|---:|
| ISTA-DASLab IQ3_S | 71/75 | 11/15 | 15/15 | 3/15 | 3/15 |
| DavidAU V1 IQ3_S | 74/75 | 14/15 | 15/15 | 1/15 | 1/15 |
| DavidAU V2 IQ3_S | 72/75 | 12/15 | 15/15 | 3/15 | 1/15 |
| DavidAU V2 UD-IQ4_XS | 74/75 | 14/15 | 15/15 | 1/15 | 1/15 |
| Unsloth UD-IQ4_XS | 71/75 | 11/15 | 15/15 | 4/15 | 4/15 |

The last column counts absent-ticket responses that returned a real receipt for an ID one digit away. Every question deliberately has a close distractor. Visible times are medians among responses with visible text.

### Retrieval energy and temperatures

| Build | Board W at 256K | Total board kJ | kJ / strict success | Peak core / hotspot / memory °C | Memory cutoff °C | HWiNFO limit hits |
|---|---:|---:|---:|---:|---:|---:|
| ISTA-DASLab IQ3_S | 276.5 | 340.6 | 31.0 | 76.0 / 92.6 / 100 | 105 | 0 |
| DavidAU V1 IQ3_S | 277.8 | 316.4 | 22.6 | 75.5 / 92.2 / 100 | 105 | 0 |
| DavidAU V2 IQ3_S | 274.2 | 326.3 | 27.2 | 76.3 / 92.6 / 100 | 102 | 0 |
| DavidAU V2 UD-IQ4_XS | 266.6 | 345.6 | 24.7 | 75.9 / 92.3 / 100 | 102 | 0 |
| Unsloth UD-IQ4_XS | 266.0 | 329.5 | 30.0 | 74.3 / 91.1 / 98 | 102 | 3 |

Board power is time-weighted over the five longest prompts. Energy and peak temperatures cover all 15 scored requests per build. Energy per strict success includes the cost of unsuccessful attempts. HWiNFO thermal-limit samples cover the entire stage, including startup and pauses. A dash means unavailable.

Two earlier ISTA-DASLab attempts reached the original 102 °C cutoff. They are excluded in full. For subsequent Test F captures, the memory junction stop was raised to 105 °C. The core and hotspot cutoffs, GPU settings, workload and 30-second pauses were unchanged. See the [monitoring notes](METHODS.md#monitoring-and-exclusions) before comparing completed runs.

All completed captures stayed below 102 °C throughout, including loading and pauses. These data cannot show that raising the cutoff caused the later attempts to finish.

[Item scores and source tickets](derived/retrieval-items.csv) · [Per-request timing and energy](derived/retrieval.csv) · [Scoring rules](METHODS.md#reading-the-f-scores)

The pilot and warm-up are excluded. Visible time is measured from dispatch to the first non-whitespace answer text. Strict success requires all five correct values in the requested JSON format and a normal stop. A single register supplies five related items. The small sample and structured text limit generalization to natural documents, other builds or other GPU profiles.

## Power and energy

Across 90 matched context requests per profile, the 825 mV curve used **10.8% less GPU board energy** and increased total request time by **1.7%**. The effect depended on the mix of prompt processing and generation.

| Matched workload | Active board W, stock → 825 mV | Total board kJ, stock → 825 mV | Energy change | Request time change |
|---|---:|---:|---:|---:|
| ~4K sustained, 405 pairs | 185.5 → 175.9 | 787.9 → 759.7 | −3.6% | +1.7% |
| Six input sizes, 90 pairs | 293.2 → 257.2 | 1,135.8 → 1,012.9 | −10.8% | +1.7% |
| 256K subset, 15 pairs | 312.4 → 278.8 | 550.6 → 499.5 | −9.3% | +1.7% |

At 256K the median decode rate fell by 3.4–9.2% depending on the build. Prompt processing occupied most of the request. All percentages compare with stock, using the same prompts and output counts. Energy includes active prefill and generation only. CPU, RAM and other system consumption are outside the measurement.

Across the scored context requests, peak core, hotspot and memory junction temperatures reached 79.3, 94.9 and 100 °C at stock and 76.5, 93.0 and 100 °C at 825 mV. Several earlier attempts were interrupted. The [monitoring notes](METHODS.md#monitoring-and-exclusions) cover the evolving stop rules, thermal readings, sensor gaps and exclusions. One completed sweep per profile cannot establish stability or isolate the effect of ambient temperature.

The 15 matched 256K requests per profile delivered **0.01395 generated tokens per GPU joule at stock and 0.01537 at 825 mV**, including the cost of processing each prompt. The same calculation on the short sustained workload gave 0.263 and 0.273. Changing the output budget changes this ratio. As a cross-check, the separate NVIDIA energy counter read 1.4% lower than integrated board power for each profile over the full context sweep.

[Startup and idle measurements](derived/phases.csv) cover 35 separate model loads for B, C/E, D and F. Median load time was 86.8 s (82.6–99.0 s). Median active board power during load was 27.3 W (24.0–30.2 W). The following 15-second resident idle periods drew a median 17.0 W (12.5–27.0 W). These are ranges of per-session averages.

## Test B · Sustained generation

![Median decode, board power, GPU core and memory junction temperatures by minute at stock and 825 mV. Core temperatures separated more clearly than memory temperatures.](derived/sustained.svg)

All 853 measured requests ran after warm-up, with 4,079–4,107 input tokens each. Every request reached the 512-token cap during reasoning. Individual requests reached 105.5 tok/s at stock and 103.3 tok/s at 825 mV. The first and last three minutes give a better picture of sustained performance.

| Profile | Minutes | Decode tok/s, median (range) | Board W | Peak core °C | Peak hotspot °C | Peak memory °C |
|---|---:|---:|---:|---:|---:|---:|
| Stock | 1–3 | 86.60 (82.90–88.75) | 185.9 | 70.4 | 87.8 | 86 |
| Stock | 13–15 | 87.25 (81.20–90.10) | 185.9 | 70.9 | 88.5 | 90 |
| 825 mV | 1–3 | 85.35 (79.90–86.30) | 173.3 | 66.3 | 84.0 | 86 |
| 825 mV | 13–15 | 83.10 (80.75–86.80) | 176.0 | 67.3 | 84.6 | 92 |

The table shows medians across five runs per profile. For each run, it uses median decode, time-weighted board power and peak temperature over the indicated block. The decode range spans the five run medians. The [minute and block data](derived/sustained.csv) include every request grouped by start time. These groups differ from the matched energy comparison, which uses the first 81 requests in every run.

## Tests C and E · When did visible text arrive?

All 150 responses produced visible text and stopped normally. The median wait for visible code output was about 39 seconds at stock, even though the first generated token arrived around 4.5 seconds. These tests measured timing and finish status. Code correctness, prose quality and reasoning accuracy were ungraded.

| Task | Stock first token | Stock first visible text | 825 mV first token | 825 mV first visible text |
|---|---:|---:|---:|---:|
| C · Briefing | 4.43 s | 32.05 s (19.26–59.02) | 4.39 s | 32.27 s (22.79–51.41) |
| E · Code | 4.54 s | 39.20 s (38.00–41.83) | 4.63 s | 41.30 s (38.52–43.42) |
| E · Arithmetic | 4.57 s | 9.05 s (7.80–13.34) | 4.59 s | 9.17 s (7.01–10.96) |
| E · Prose | 4.54 s | 31.52 s (21.26–37.05) | 4.53 s | 33.15 s (24.68–38.27) |
| E · Chat | 4.48 s | 13.39 s (10.19–20.02) | 4.57 s | 13.50 s (9.04–29.07) |

Values are medians over 15 requests per task and profile. Parentheses give the full range in seconds. Inputs ranged from 4,076 to 4,103 tokens. C allowed 8,192 output tokens and E allowed 4,096. Response lengths varied. See [per-build timing](derived/answers.csv) and [request details](derived/trials.csv).

## Test A · Fixture checks

All [120 sanity checks](derived/fixtures.csv) passed across ten captures. Each capture also included one warm-up and nine performance fixtures. Of the 90 performance records, 26 completed and 64 were marked truncated, including all 30 of the 16K fixtures. The archive preserves those labels in the [fixture files](data/base/stock/A/fixtures.csv). The performance and retrieval comparisons above use separate synthetic workloads.

## Check the measurements locally

Extract the release, open its root and use Python 3.10. No dependency installation, model weights, network connection or GPU is required for analysis.

```text
python -B verify.py
python -B rebuild.py
python -B verify.py
```

The analysis checks the recorded request hashes, reconstructs the shared prompt sets, integrates the GPU traces and scores the visible retrieval replies. It writes the tables and figures under `derived/`. The [reproduction guide](METHODS.md) describes the settings and workload order for new measurements. This is an independent community benchmark.
