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

The first frozen batch registers 300 of the 900 official Long questions. All 300 have verified local originals. Scores below use the revised parser and describe the received intersections.

| Reader and arms | Paired | U16 | Atlas16 | U32 | Full upstream |
| --- | ---: | ---: | ---: | ---: | ---: |
| GLM-5.3-Flash, core | 221 | 134 | 148 | 141 | — |
| GLM-5.4, core | 223 | 149 | 139 | 131 | — |
| GLM-5.3-Flash, all four | 56 | 36 | 35 | 37 | 35 |
| GLM-5.4, all four | 57 | 41 | 36 | 36 | 40 |

The strict GLM-5.4 four-arm scores were 39, 34, 36 and 37. The Flash four-arm scores were unchanged. The received Flash counts are 225, 221, 225 and 56 per arm. See the [public benchmark guide](../benchmarks/README.md#official-public-benchmarks) for offline replay.
