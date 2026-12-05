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
