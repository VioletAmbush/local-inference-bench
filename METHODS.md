# Measurement and reproduction

## What can be reproduced

[Overview](README.md) · [Detailed results](RESULTS.md) · [Model files and hashes](data/models.json) · [Licenses](LICENSE.md)

The archive contains a portable analysis, frozen synthetic inputs, model receipts, recorded timings and sampled telemetry. The Python analysis runs offline with the standard library. It reconstructs the shared observations, checks serialized request hashes against the inputs, integrates the power samples, scores the retrieval responses and redraws all four figures. It does not launch a model or modify a GPU.

From the extracted directory, run these commands with Python 3.10.

```text
python -B verify.py
python -B rebuild.py
python -B verify.py
```

The first check verifies the distributed files. The last checks whether rebuilding changed their bytes. Keep the original line endings. SHA-256 provides a consistency check against this copy of the manifest. It does not authenticate a publisher.

## System

Measurements ran from 15 to 20 December 2026 on one Dell RTX 3090 with 24 GiB VRAM and a 350 W default limit. The host used an Intel Core i9-7980XE, ASUS ROG Rampage VI Extreme and eight 16 GiB DDR4 modules reporting 3,200 MT/s. Slots A through D were populated. Quad-channel operation was reported by the operator. Ambient and intake temperatures were unmeasured.

The operator reported a mesh-front case with three 120 mm front fans, one 120 mm rear fan and no top fans. Fan directions were unverified. The GPU had previously been repasted with Thermal Grizzly Kryonaut and fitted with Thermalright Extreme Odyssey pads. The CPU cooler was a PC Cooler GI-D66A Halo FRGB and the power supply was a Cooler Master XG Plus 750 Platinum. The room was air-conditioned. The initial 24 °C thermostat setting cannot establish intake temperature across sessions. No cooling hardware comparison was performed.

Windows 10 Pro build 19045, NVIDIA 621.47, Strata CLI 0.2.24, control build 0.1.72 and engine 0.1.73. One active request at a time over a local streaming chat-completions endpoint. Model files and supporting assets are identified by byte lengths and SHA-256 in [models.json](data/models.json). These identify the tested local files. Model weights, runtime binaries, proprietary fixture prompts and credentials are excluded.

| Code | Model source | Quant |
|---|---|---|
| base | [ISTA-DASLab/Qwen3.8-Flash-Next-GSQ-RCO-GGUF](https://huggingface.co/ISTA-DASLab/Qwen3.8-Flash-Next-GSQ-RCO-GGUF/tree/ed59f92082b1e93c0e96d60a8b11aab089b52f09/IQ3_S) | IQ3_S |
| v1 | [DavidAU/Qwen3.8-Flash-Next-Abliterated-Uncensored-Turbo-Brilliance-50x-Reasoning-Instruct-GSQ-RCO-GGUF](https://huggingface.co/DavidAU/Qwen3.8-Flash-Next-Abliterated-Uncensored-Turbo-Brilliance-50x-Reasoning-Instruct-GSQ-RCO-GGUF/tree/68b66cad38a158be1663e1bf177eb3a0ef8360c5) | IQ3_S |
| d3 | DavidAU/Qwen3.8-Flash-Next-Abliterated-Uncensored-Turbo-Brilliance-V2.0-50x-GSQ-RCO-GGUF | IQ3_S |
| v2 | Same DavidAU V2 source | UD-IQ4_XS |
| u4 | unsloth/Qwen3.8-Flash-Next-GGUF | UD-IQ4_XS |

Both IQ4 builds used a Strata BF16 compatibility pack with 460 recorded tensor conversions. The IQ3 builds recorded zero conversions. The files, templates, quantization and tuning vary. Cross-build differences cannot be attributed to bit depth alone.

Use the linked revision for DavidAU V1. The repository replaced the first IQ3_S shard under the same filename. At the time of the retrieval experiment the newer file matched V2. The V1 first shard used here is 55,063,664,928 bytes and the V2 first shard is 55,063,686,304 bytes. Check the complete SHA-256 values in the model receipts. All three IQ3_S builds share a byte-identical second shard.

## Repeating the workloads on a configured host

1. Match the recorded package, quantization, tokenizer, chat template and MTP files. Use the context and expert placement information from each stage's `run.json`. The recorded profiles used automatic expert caching and prefill, INT8 KV with 32,768 resident tokens, prompt-cache spread, vision enabled for a text-only workload, MTP with speculative depth 4 and minimum probability 0.5. B–F inherited the runtime's thinking and sampling defaults. A used Strata's own fixture protocol. Expert cache size varied with available VRAM.
2. Use one GPU profile throughout a capture. The stock comparison used factory settings. The UV profile was a user-applied curve with a nominal 825 mV plateau, observed under load around 1,650–1,665 MHz. This is a description of one machine. No GPU tuning procedure is included.
3. Load a fresh instance for each stage. Record startup and resident idle separately. Allow about 15 seconds of resident idle. Use the exact case order from each `requests.json`. B begins with a smoke check and warm-up. C/E share one warm-up. D excludes one warm-up. F excludes a warm-up and a separate pilot. Use a 30-second idle pause before each measured D request and before the F pilot and scored requests.
4. For B–F, construct the JSON body with `inputs()` in [rebuild.py](rebuild.py). For each label, insert the recorded model ID first and then the fields from the matching stage and label. Only the message text, generation limit and stream options go to the model. Never send a retrieval key or placement metadata. Serialize with compact separators. These requests used no temperature or random seed overrides. Seeds in the corpus control synthetic text generation.
5. Measure first nonempty content or reasoning and first non-whitespace visible text separately. Count accepted completion tokens once. Record the engine's prompt and predicted rates, usage including reasoning, prompt reuse, finish reason and total wall time. Retain capped or wrong replies. Rejected draft tokens do not count. D and B use fixed outputs and measure throughput. C and E permit longer responses and measure the visible-answer delay.
6. To collect equivalent telemetry, align both streams to a common time base. Preserve the hardware's own safety protections. Repeating measurements requires an independently configured host, monitoring and a local streaming client. The archive supplies an offline analysis and the B–F workloads. Host-specific launchers and privileged sensor tools are excluded.

### Export exact request bodies

[export_requests.py](export_requests.py) writes one JSON object per line to a new file. These examples reconstruct the Unsloth retrieval run and the ISTA-DASLab stock context sweep.

```text
python -B export_requests.py u4 uv F retrieval.jsonl
python -B export_requests.py base stock D sweep.jsonl
```

Choose a build code from the table, profile `stock` or `uv`, and stage `B`, `CE`, `D` or `F`. F has only `uv`. Every line contains a chat-completions request, checked against its recorded hash before writing. Lines include setup requests in their original positions. Match them by order to the corresponding `requests.json`. The F example contains 17 lines including warm-up and pilot. D has 19 including warm-up. The export sends nothing and excludes answer keys. A different local model alias changes the serialized request hash. Repeating the same requests can produce different responses and timings.

To inspect one payload in Python, use the same input function as the analysis.

```python
from rebuild import ROOT, inputs, read

plans, _ = inputs()
model = read(ROOT / "data/models.json")["u4"]["profile"]["model_name"]
payload = dict(model=model, **plans["F"]["F_256000_1"])
```

## Test definitions

| Stage | Context limit | Workload | Comparison |
|---|---:|---|---|
| A | 131,072 | 22 engine fixture records per profile including 12 sanity checks | Summarized separately from the synthetic tests |
| B | 131,072 | At least 15 minutes after warm-up, distinct ~4K inputs, 512 generated tokens each | First 81 requests across all ten captures |
| C | 131,072 | Three short briefings with an 8,192-token output budget | First visible text and natural finish |
| D | 262,144 | Library planning logs, six input lengths, three rotating rounds, 512 generated tokens | Same 18 requests per configuration |
| E | 131,072 | Code, arithmetic reasoning, creative prose and chat, three each, 4,096-token cap | Timing and completion only |
| F | 262,144 | Ticket register, three input lengths, five rotating rounds, 4,096-token cap | Exploratory retrieval on the 825 mV curve for the builds in the retrieval table |

A used the same Strata thinking fixtures across all ten configurations. The two ISTA-DASLab captures used the engine's custom track. The other eight replayed its fixture set locally. Each included a warm-up capped at 128 output tokens, three rounds of short, 4K and 16K performance requests capped at 512, and twelve checks capped at 2,048. The checks covered instruction following, retrieval and tool calls, four each. The archive includes timing and pass records only. No official benchmark conformance is claimed.

All measured B requests are in the data. The faster runs completed more requests, so only the shared first 81 per configuration contribute to the comparison. D excludes all earlier short-window sweeps. Its 4K prompts followed different preceding loads from B. In two rounds they immediately followed 256K prompts with a 30-second idle gap. A warm expert cache can influence results even when zero input tokens are reused.

**Output budgets affect the interpretation.** The tested Strata control build enables answer room by default. With thinking enabled and no explicit reasoning limit, the applicable branch in `serve/server.py` uses an automatic budget starting at a 1,024-token output cap. At 4,096 it reserves 1,024 tokens for the answer and begins the transition out of reasoning around 3,072 tokens. The closing sequence can add tokens. The 512-token B and D caps fall below this threshold. Use the recorded per-request reasoning count for analysis. A normal stop does not establish that thinking would have ended at the same point with a different cap.

### Reading the F scores

Each included build received the same 15 scored inputs in the same order, with 32,766, 128,004 and 256,002 tokens including the template. A separate 4K warm-up and a 32K pilot preceded them. The pilot had to produce parseable JSON before scoring began. Its accuracy did not count toward the score. The retrieval summary groups each build separately. Its `all` row combines only that build's three lengths. Test F provides no stock comparison.

All F sessions used the same engine build. Where the desktop no longer retained 0.1.73, a temporary copy came from the [official Windows CUDA 13 package](https://github.com/Niko1221/Strata/releases/tag/v0.2.25). The engine manifest and all seven component files matched the original checksums. The first preflight for DavidAU V2 UD-IQ4_XS stopped before model loading because the HWiNFO reading was stale. A fresh check passed before the full run. Each included capture preserves all 15 scored trials in order.

The frozen synthetic register uses unique six-digit keys and unique six-digit receipt codes. Each prompt asks five questions. Three are exact lookups near 6%, 50% and 94% of the message. One asks for two codes near 24% and 76% in a specified order. The last requires recognizing an absent key. Their letter assignments vary. Every queried ID has a one-digit distractor. The ordered pair counts as one item and receives no partial credit. The corpus includes token-position fractions measured with the local tokenizer.

[Scoring](retrieval_score.py) uses visible text only. A JSON object can earn item credit for exact values even with a single enclosing Markdown code fence or exact six-digit integers. Missing, incorrect or malformed answers lose item credit. Duplicate keys invalidate the response. Strict success requires a natural finish, a bare JSON object with precisely the five requested string fields and all five values exact. Capped replies remain in the denominator. Time to visible text only includes requests that produced it. Energy per strict success includes the cost of all scored attempts. It is undefined when no request meets the strict criterion.

The generator deliberately includes the ticket one higher than each queried ID, or one lower when the final digit is 9. A wrong receipt can therefore be traced back to a very similar ID. This is a stress test of exact matching in a highly regular register. Five prompts per size and multiple related items per prompt give a small, correlated sample. No general document understanding, code correctness, multi-turn memory or maximum reliable context is established.

Two ISTA-DASLab IQ3_S retrieval attempts stopped at the 102 °C memory junction cutoff. The first completed four scored requests. A fresh retry after cooldown completed thirteen. Both stops occurred during 256,002-token inputs. Both attempts are excluded. The temperature triggered the stops independently of the clock and thermal flag checks.

## Energy and latency

Reported prompt and decode speeds come from Strata's native timings. Client times begin at dispatch. For stock versus 825 mV, each pair shares the model, input payload hash, actual prompt count, zero reused prompt tokens and 512 generated tokens. B uses the first 81 timed requests in each capture. D uses the full six-size sweep. When combining builds, sum each profile's energy or time first, then compute the percent change relative to stock. The 90 pairs are repeated workloads on one machine, with 18 distinct prompts. They are not independent machines or 90 distinct prompts.

NVIDIA board power was sampled about once per second. Treat each reading as representing the preceding second and place it at the midpoint, 0.5 seconds earlier. Interpolate linearly, clip at the client request boundaries and integrate the trapezoids. Reject intervals shorter than four seconds, gaps over 1.6 seconds and extrapolation. Active watts equal total joules divided by summed active time. A separate NVML energy counter supplies a consistency check. Both depend on the GPU's telemetry. The reported energy includes prompt processing and generation. It excludes idle pauses, model loading, CPU, RAM, power supply losses and other system loads. No wall meter was used.

Power and temperature samples are asynchronous. Thermal peaks are maxima within measured request intervals. The thermal guard also ran during loading, warm-up and the pauses. Trial-to-trial spread, prompt order, automatic placement, generated content and the nonrandom order of profile runs all limit fine performance rankings.

The [phase table](derived/phases.csv) uses the load and resident idle boundaries in each `run.json` for B, C/E, D and F. These windows are separate from measured requests. The [sustained table](derived/sustained.csv) starts at the first timed B dispatch. Each request is assigned in full to the minute in which it began, including the last request that ended just after 900 seconds. The `first3` and `last3` rows summarize requests starting in seconds 0–179 and 720–899 respectively. Within each block the analysis takes median decode, summed energy divided by summed request time, and maximum temperatures. The plot takes the median of each of those values across the five builds. Where curves overlap, both profiles reported the same median.

## Monitoring and exclusions

[Test D operating conditions](derived/conditions.csv) use the client request intervals, including the start and excluding the end. VRAM is the board-wide NVIDIA reading across all active samples. The voltage and clock columns are separate medians of HWiNFO readings during those intervals with GPU load of at least 90% and both fields present. Each profile's aggregate pools the samples from five builds, so longer requests contribute more observations. The 90% filter is used only for the operating-point summary. Power, latency and peak temperature statistics still cover full active requests.

The experiment used a one-second NVIDIA stream, a fast NVIDIA stream around 10 Hz, and HWiNFO sensors and limit indicators. All runs used 83 °C core and 100 °C hotspot cutoffs. The memory junction cutoff was 102 °C through guard version 5 and 105 °C for version 6. A single reading at or above a cutoff stops the capture. These thresholds govern the benchmark only. The GPU's own protections did not change. A power brake, lost telemetry or a confirmed hardware thermal event also stopped the capture. Low-power startup in some later stages allowed up to 18 seconds for HWiNFO while NVIDIA continued sampling. During inference HWiNFO kept the eight-second freshness threshold.

The sustained clock test compares two successive three-sample windows within the same request under at least 90% utilization in P2. It stops on a clock loss of at least 10% in all three later samples with either a 15% median power loss or two software thermal polls. A sustained 20% clock loss alone suffices. Short bursts of work in B left few eligible windows. In a retained stock DavidAU IQ4 run at 128K two overlapping windows had lower clocks while median power rose. Neither reached the stop criterion. No claim of throttle-free operation follows from a completed run.

The hardware flag confirmation policy evolved between sessions. Each stage's `run.json` records the version and counts.

| Version | Hardware indication handling |
|---|---|
| 2 | Stop on the first hardware indication. |
| 3 | On a stable high-load baseline, an isolated fast-reader indication starts a one-second watch. Counter increases, corroborating limits and clock or power loss remain stop conditions. |
| 4 | Identical consecutive fast readings less than 300 ms from onset count once. The watch does not restart. |
| 5 | A simultaneous one-second and fast reading can count once during stable load in the same request. Clock, utilization and P-state must agree, temperature must differ by less than 1 °C and power by at most 0.01 W within less than 300 ms. Unmatched one-second indications still stop the run. |
| 6 | Same logic as version 5, with a 105 °C memory junction cutoff for subsequent Test F runs on the restored ISTA-DASLab and DavidAU V1 builds. The change followed two temperature stops on ISTA-DASLab. Each F stage records its cutoffs in `run.json`. |

NVIDIA's software thermal duration counter advanced even during idle periods without a live flag. The counters in the data are changes from each stage's initial reading. They cannot establish time lost to throttling here. A brief event may fall between polls.

One earlier fixture run ended in a system restart of unknown cause. Hardware indications interrupted other A, D and C/E attempts. Some loads stopped on missing sensor updates or an engine-version mismatch. An earlier B run ended in a verification error. The comparison contains completed replacements only, without stitching partial attempts into scored runs. It excludes a separate 131,072-window D series and measurements on a different driver. The excluded attempts remain in the original local record. No failure rate can be estimated from this selected dataset.

## File layout

* `data/<build>/<profile>/<stage>/` holds per-stage records. The profile names are `stock` and `uv`. CE combines C and E. Times in sensor CSVs and request boundaries are elapsed seconds relative to that stage's load start. Samples may begin before zero. The GPU file contains average and instantaneous board readings. The analysis uses the average reading. The fast and limit streams are retained for inspection.
* `corpus/` contains exact synthetic inputs. B uses the first segment of the longer sustained sequence present in each run. C, D and E use the original cases plus the separate longest inputs for D. F stores questions, answer keys and positions alongside the text. Only F retains the synthetic visible replies. No private reasoning text is included.
* `derived/` contains rebuilt tables and four SVG figures. The pair table uses the same model order within both profiles. Rows marked `all` pool requests across the five builds. The trial table includes the full B runs, including requests beyond the common prefix. The retrieval table keeps scored attempts, including mistakes.
