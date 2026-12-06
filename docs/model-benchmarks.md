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

Balanced uses a visual dictionary, sampled time trace and compact text. Uniform 16 uses sixteen uniformly spaced observations. The full upstream pipeline uses its multiframe preparation. The native Qwen research experiments with B392 and RATC measure a different representation and have their own tables and byte accounting.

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

These 514 Video-MME Long questions have both arms for all three readers. Corresponding prompts and JPEGs match across providers.

| Model | Atlas16 correct | U32 correct | Atlas16 / U32 input tokens | Input saved |
| --- | ---: | ---: | ---: | ---: |
| GLM-5.3-Flash | 333/514 | 325/514 | 1,825 / 2,787 | 34.5% |
| DeepSeek Flash | 279/514 | 300/514 | 975 / 1,390 | 29.8% |
| MiniMax M3 | 234/514 | 263/514 | 1,982 / 2,949 | 32.8% |

[Frozen arm-level CSV](../benchmarks/data/frozen-public-results.csv) includes mean input, JPEG bytes, matched counts and tariff equivalents where applicable. See [the scoring workflow](../benchmarks/README.md) to replay a public receipt ledger.
