# Reproducing the quality–cost comparison

The source-disjoint Video-MME panel contains 42 official questions across 14 original long videos. Each questionnaire arm uses DeepSeek Flash. The frozen V5 reference compares the upstream balanced video-understander, 48 uniform frames, V2, compact text, and JointHD D. B, D, and the unordered H control use the exact same JPEG for each question. Baseline and method receipts are summarized using a fixed CNY 1 per million input tokens and CNY 4 per million output tokens. The provider's actual time-dependent and cache-sensitive charge is a separate quantity.

The standalone CLI shares the trace implementation and evidence representation. Its portable sampling and localization policy is separate from the frozen evaluation pipeline. The archived research outputs record both configurations where applicable. Accuracy counts every planned question, including abstentions. Timing from the product demo is reported separately from benchmark summary statistics.

The bundled `score.py` recomputes counts and standardized costs from released receipt projections. Obtain the official source videos independently under their original terms.

```sh
python benchmarks/score.py benchmarks/independent42.csv --planned 42
python benchmarks/score.py benchmarks/trace42.csv --planned 42
```
