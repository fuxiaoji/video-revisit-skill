# Reproducing the quality–cost comparison

The source-disjoint Video-MME panel contains 42 official questions across 14 original long videos. Each questionnaire arm uses DeepSeek Flash. The frozen V5 reference compares the upstream balanced video-understander, 48 uniform frames, V2, compact text, and JointHD D. B, D, and the unordered H control use the exact same JPEG for each question. Baseline and method receipts are summarized using a fixed CNY 1 per million input tokens and CNY 4 per million output tokens. The provider's actual time-dependent and cache-sensitive charge is a separate quantity.

The standalone CLI shares the trace implementation and evidence representation. Its portable sampling and localization policy is separate from the frozen evaluation pipeline. The archived research outputs record both configurations where applicable. Accuracy counts every planned question, including abstentions. Timing from the product demo is reported separately from benchmark summary statistics.

The bundled `score.py` recomputes counts and standardized costs from released receipt projections. Obtain the official source videos independently under their original terms.

```sh
python benchmarks/score.py benchmarks/independent42.csv --planned 42
python benchmarks/score.py benchmarks/trace42.csv --planned 42
python benchmarks/score.py benchmarks/replication72.csv --planned 72
```

The prospective replication froze 72 questions from 24 new sources. All five arms returned paired receipts for 69 questions, with one source omitted under the expense cap. JointHD D answered 41, video-understander 44, and uniform 48 answered 49 on those 69. JointHD D had 68.0% lower standardized cost than video-understander, while uniform 48 was more accurate at higher cost.

For a new portable run with a configured paid provider, prepare a JSON list of rows with `id`, `source`, `video`, `question`, `options`, and `answer`. Run `python benchmarks/run_panel.py panel.json results.csv --cache eval-cache --profile balanced --limit 20`. This uses the same CLI as a normal user. The limit is required, and the CSV and request cache let a repeated command resume. Choose a separate `fast` run to compare the package profiles. This portable workflow is distinct from the frozen paper reference.
