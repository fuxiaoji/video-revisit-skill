# Measured input across five readers

These measurements use the same 40 questions from 32 videos. A question enters this bridge table when all three arms have usable receipts from all five readers. Each cell contains correct answers out of 40 and mean provider-reported input tokens per question.

| Reader | Uniform 16 | JointHD Balanced | Full upstream | Balanced input saved vs. upstream |
| --- | ---: | ---: | ---: | ---: |
| DeepSeek Flash | 27 · 927 | 25 · 1,192 | 25 · 4,204 | 71.6% |
| MiniMax M3 | 23 · 1,764 | 24 · 2,021 | 20 · 8,514 | 76.3% |
| GLM-5.3-Flash | 27 · 1,602 | 22 · 1,860 | 25 · 8,343 | 77.7% |
| GLM-5.4 | 27 · 1,602 | 21 · 1,860 | 28 · 8,343 | 77.7% |
| GPT-6.2 Sol (Codex) | 28 · 22,720 | 28 · 23,088 | 27 · 29,090 | 20.6% |

Each savings percentage is computed before rounding within that reader. Codex host input includes conversation and tool context. Tokenizer and image accounting vary by endpoint. The complete-case bridge measures performance on the shared archive questions. Wider model-specific cohorts and the official visual-only public benchmark have separate denominators and protocols.

Balanced uses a visual dictionary, sampled time trace and compact text. Uniform 16 uses sixteen uniformly spaced observations. The full upstream pipeline uses its multiframe preparation.

## Reproduce the comparison

The [matched anonymized receipts](../benchmarks/data/common-bridge.csv) contain all 600 question–reader–arm entries behind the table. Install Matplotlib and run this command from the repository root.

```sh
python benchmarks/plot_model_comparison.py benchmarks/data/common-bridge.csv docs/model-input-tokens.svg
```

See the [six-turn application protocol](../benchmarks/final-application.md) for repeated reading and the [public benchmark guide](../benchmarks/README.md#official-public-benchmarks) for the portable Atlas16 comparison.

## Atlas16 on the frozen HERBench panel

This visual-only study registered 128 official questions from 16 clips. Both GLM readers received the same question roster and per-method evidence. U16 and Atlas16 had byte-identical first pages. Atlas16 sent additional real time observations in a 640×400 JPEG. All figures below use the four-arm intersection for the respective reader.

| Reader | U16 | Atlas16 | U32 | Full upstream | Atlas16 / upstream input | Atlas16 tariff reduction vs. upstream |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GLM-5.3-Flash | 47/126 | 55/126 | 55/126 | 49/126 | 1,899 / 6,445 | 67.4% |
| GLM-5.4 | 59/127 | 57/127 | 54/127 | 64/127 | 1,899 / 6,449 | 67.5% |

On Flash, Atlas16 tied U32 and used 33.6% fewer reported input tokens. On GLM-5.4, the full upstream pack yielded the most correct answers. Costs are tariff estimates derived from metered usage. The run received 1,021 of 1,024 planned replies. The three requests without usage remain in the planned denominator.

The strict GLM-5.4 counts were 56, 55, 53 and 64 in the same arm order. The revised scorer recovered 11 explicit letter-plus-option responses, six correct. Flash scores were unchanged.

## Video-MME Long progress

The initial batch registers 300 of 900 official Long questions. These observed intersections use the same receipt snapshot as the paper.

| Reader and arms | Paired | U16 | Atlas16 | U32 | Full upstream |
| --- | ---: | ---: | ---: | ---: | ---: |
| GLM-5.3-Flash, first 300 core | 290 | 173 | 191 | 177 | — |
| GLM-5.3-Flash, all received Long core | 525 | 324 | 343 | 332 | — |
| GLM-5.3-Flash, first 300 four-arm | 56 | 36 | 35 | 37 | 35 |
| GLM-5.4, first 300 core | 237 | 155 | 145 | 139 | — |
| GLM-5.4, first 300 four-arm | 57 | 41 | 36 | 36 | 40 |

Flash first-300 received counts for U16, Atlas16 and U32 are 297, 294, 297. See the [public benchmark guide](../benchmarks/README.md#official-public-benchmarks) for offline replay.

## Grand Benchmark receipt snapshot

The table gives visual-only receipt intersections. Each row lists its registered question count and available full source media. Atlas16 and U32 receive the same official question and share the same local index. CNY savings use the published tariff for the relevant provider and measured usage. Subscription usage is reported in tokens.

| Panel | Media ready / registered | Matched | Correct in U16 / Atlas16 / U32 / Extra4 | Atlas16 vs U32 | Tariff saving |
| --- | ---: | ---: | --- | ---: | ---: |
| Flash Long | 897/900 | 525 | 324/525 / 343/525 / 332/525 / — | +2.10 pp | 32.5% |
| Flash HERBench | 1002/1002 | 361 | — / 184/361 / 196/361 / — | -3.32 pp | 31.5% |
| Flash Medium | 900/900 | 81 | 44/81 / 40/81 / 52/81 / — | -14.81 pp | 31.6% |
| Flash Short | 201/900 | 56 | 44/56 / 44/56 / 43/56 / — | +1.79 pp | 33.8% |
| Flash LVBench | 214/1549 | 78 | — / 32/78 / 33/78 / — | -1.28 pp | 33.4% |
| GLM-5.4 first 300 | 300/300 | 237 | 155/237 / 145/237 / 139/237 / — | +2.53 pp | 33.5% |
| Flash MLVU | 0/2175 | 0 | — / — / — / — | — | — |
| Flash equal-area Extra4 | 150/150 | 150 | 78/150 / 81/150 / — / 78/150 | — | — |
| Flash Long · phase 1 | 585/585 | 490 | 298/490 / 318/490 / 306/490 / — | +2.45 pp | 32.5% |
| Flash HERBench · phase 1 | 1002/1002 | 361 | — / 184/361 / 196/361 / — | -3.32 pp | 31.5% |
| Flash Medium · phase 1 | 84/84 | 81 | 44/81 / 40/81 / 52/81 / — | -14.81 pp | 31.6% |
| Flash Short · phase 1 | 117/117 | 56 | 44/56 / 44/56 / 43/56 / — | +1.79 pp | 33.8% |
| Flash LVBench · phase 1 | 78/78 | 78 | — / 32/78 / 33/78 / — | -1.28 pp | 33.4% |
| DeepSeek Flash Long | 897/900 | 897 | — / 466/897 / 503/897 / — | -4.12 pp | 29.6% |
| DeepSeek Flash HERBench | 1002/1002 | 136 | — / 62/136 / 67/136 / — | -3.68 pp | 29.1% |
| DeepSeek Flash Long first 300 U16 | 300/300 | 0 | — / — / — / — | — | — |
| MiniMax M3 Long | 897/900 | 767 | — / 341/767 / 387/767 / — | -6.00 pp | — |
| MiniMax M3 HERBench | 1002/1002 | 141 | — / 37/141 / 32/141 / — | +3.55 pp | — |
| MiniMax M3 Long first 300 U16 | 300/300 | 0 | — / — / — / — | — | — |
| DeepSeek bridge | 64/64 | 63 | — / 30/63 / 29/63 / — | +1.59 pp | 33.0% |
| MiniMax bridge | 96/96 | 94 | — / 38/94 / 40/94 / — | -2.13 pp | — |

| Panel | Shared across three readers | GLM Atlas16 / U32 | DeepSeek | MiniMax | Identical prompt and JPEGs |
| --- | ---: | ---: | ---: | ---: | ---: |
| Video-MME Long | 514/900 | 333／325 | 279／300 | 234／263 | 1028/1028 |
| HERBench | 44/1002 | 18／12 | 17／19 | 16／9 | 88/88 |

## Same questions across three readers

These 514 Video-MME Long questions have both arms for all three readers. Corresponding prompts and JPEGs match across providers. Paired Atlas16 minus U32 accuracy differences and source-cluster 95% intervals are +1.56 pp [−2.72, 5.94] for GLM Flash, −4.09 pp [−7.80, −0.39] for DeepSeek, and −5.64 pp [−9.73, −1.74] for MiniMax (20,000 resamples of 176 source videos).

| Model | Atlas16 correct | U32 correct | Atlas16 / U32 input tokens | Input saved |
| --- | ---: | ---: | ---: | ---: |
| GLM-5.3-Flash | 333/514 | 325/514 | 1,825 / 2,787 | 34.5% |
| DeepSeek Flash | 279/514 | 300/514 | 975 / 1,390 | 29.8% |
| MiniMax M3 | 234/514 | 263/514 | 1,982 / 2,949 | 32.8% |

[Frozen arm-level CSV](../benchmarks/data/frozen-public-results.csv) includes mean input, JPEG bytes, matched counts and tariff equivalents where applicable. See [the scoring workflow](../benchmarks/README.md) to replay a public receipt ledger.

## What the atlas observes

The offline HERBench audit contains 1,002 distinct official questions over 16 media clocks from 15 original sources. The 913 annotated questions supply 3,718 windows. A hit requires an actual transmitted observation in the interval. Point annotations use the nearest decoded source frame.

| Window type | U16 hits | Atlas16 hits | U32 hits | Atlas16 only | Both | U32 only |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| All 3,718 | 861 | 1,010 | 1,091 | 92 | 918 | 173 |
| 453 nonzero windows up to 1 s | 27 | 77 | 99 | 27 | 50 | 49 |

Atlas16 achieves **92.6% as many annotated-window hits as U32** with **25.9% fewer JPEG bytes** on these media. The shared 918 hits account for **84.1% of U32's hits**. In the annotated Flash extension, Atlas16 and U32 hit all annotated windows for 213 and 215 of 355 questions, and both hit every window and gave the correct answer on 132 and 144 questions, respectively. Users can reopen the original frame when a sampled image is too small to identify the action or text.

## GPT host measurements

The model names below are the logged Codex host labels. Host input includes text, context and tool interactions. These counts use a different unit of accounting from API-metered image requests. Each panel retains its own protocol and denominator.

| Codex reader | Fast | Balanced | Uniform 20 | Upstream |
| --- | ---: | ---: | ---: | ---: |
| GPT-6 Luna | 7/12 | 9/12 | 6/12 | 8/12 |
| GPT-6.1 Terra | 8/12 | 8/12 | 8/12 | 8/12 |
| GPT-6.2 Sol | 7/12 | 9/12 | 8/12 | 7/12 |

In Sol's 95-question three-arm panel, U16/Balanced/upstream answered **70/68/69 of 95**, at **22,764/23,061/29,174** mean host input tokens. The 95-question panel covers 49 source videos. On the five-reader 40-question intersection above, Sol Balanced returned 28 correct, upstream 27, with 20.6% lower mean host input. In a separate six-turn study across four sources, Sol used **484,851** cumulative host input tokens for the compact workflow and **538,578** for upstream. These cohorts partly overlap.

| Two-source application demonstration | Video Revisit | U16 | Host input across Video Revisit / U16 |
| --- | ---: | ---: | ---: |
| GPT-6 Luna | 14/20 | 14/20 | 124,068 / 123,047 |
| GPT-6.1 Terra | 15/20 | 15/20 | 128,182 / 127,553 |
| GPT-6.2 Sol | 20/20 | 18/20 | 139,077 / 136,578 |

The three readers returned 36 recorded replies in this two-source demonstration. Each score counts matched reference facts. [Machine-readable host measurements](../benchmarks/data/gpt-host-results.json) retain the individual panels. [Open the recorded Sol comparison](../examples/launch-demos.md#c-compare-video-moments-in-a-gpt-host).

## Equal-area layout comparison

This interleaved replay used the same 150 registered questions, exact source times, cell labels and prompts. Each EqualRes-32 page uses 1012 × 632 pixels. Atlas16 keeps its larger overview and smaller time atlas.

| Reader | Paired | Atlas16 / EqualRes-32 correct | Mean input tokens | Paired accuracy difference (95% source interval) |
| --- | ---: | ---: | ---: | --- |
| GLM-5.3-Flash | 150/150 | 78 / 69 | 1,835 / 1,858 | +6.00 pp [-3.29, 15.62] |
| GLM-5.4 | 150/150 | 79 / 78 | 1,835 / 1,858 | +0.67 pp [-9.33, 9.46] |
| DeepSeek Flash | 150/150 | 72 / 71 | 987 / 981 | +0.67 pp [-5.97, 7.34] |

Actual token counts depend on how each reader meters the page dimensions. This is a layout experiment using the same source evidence. Choose the released Atlas16 profile for the supported two-page overview.

## Choose a profile

| Reader | Start here | When to open the source |
| --- | --- | --- |
| GPT host | `fast` for a general glance, `balanced` for a time or text-assisted trace, or `atlas16` for additional observations | Pass the emitted images into the host and open exact timestamps with `expand` or `inspect`. |
| GLM | `atlas16` for a general long-video read | Use the unchanged overview and inspect small details locally. |
| DeepSeek Flash | `atlas16` if input is constrained, `balanced` for a dialogue with measured notes | Request exact original frames when the question depends on rescaled details. |
| MiniMax M3 | `study` for repeated reading with `atlas16` as its first packet | Use short source windows for dense action, captions or code. |

Provider answering is optional. With an authorized endpoint, set `JOINTHD_PROVIDER` to `glm`, `deepseek`, `minimax`, or `openai-compatible`, then configure `JOINTHD_API_KEY` and `JOINTHD_MODEL`. For OpenAI-compatible endpoints also set `JOINTHD_API_BASE`. Use `--answer` only on turns you want independently billed by that provider. Without it the CLI returns evidence for your existing host.
