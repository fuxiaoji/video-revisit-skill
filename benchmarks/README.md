# Reproducing the quality–cost comparison

The source-disjoint Video-MME panel contains 42 official questions across 14 original long videos. Each questionnaire arm uses DeepSeek Flash. The frozen V5 reference compares the upstream balanced video-understander, 48 uniform frames, V2, compact text, and JointHD D. B, D, and the unordered H control use the exact same JPEG for each question. Baseline and method receipts are summarized using a fixed CNY 1 per million input tokens and CNY 4 per million output tokens. The provider's actual time-dependent and cache-sensitive charge is a separate quantity.

The standalone CLI shares the trace implementation and evidence representation. Its portable sampling and localization policy is separate from the frozen evaluation pipeline. The archived research outputs record both configurations where applicable. Accuracy counts every planned question, including abstentions. Timing from the product demo is reported separately from benchmark summary statistics.

The bundled `score.py` recomputes counts and standardized costs from released receipt projections. Obtain the official source videos independently under their original terms.

```sh
python benchmarks/score.py benchmarks/independent42.csv --planned 42
python benchmarks/score.py benchmarks/trace42.csv --planned 42
python benchmarks/score.py benchmarks/replication72.csv --planned 72
python benchmarks/score.py benchmarks/development-v6.csv --planned 72
python benchmarks/score.py benchmarks/low-budget-v7.csv --planned 102
```

On the 102 frozen-source questions, the added uniform 16-frame control scored 54/102 at CNY 0.001199 per question. Uniform 20 scored 47/102 at CNY 0.001407. Balanced D received 101 responses and scored 54/102 using the full planned denominator at CNY 0.001452. On 101 paired replies, D tied U16 with five wins and five losses. The V7 CSV contains the anonymized receipt projections for the frozen methods and both new controls.

The historical V5 release obtained 69 pairs on its 72-question prospective roster. V6 obtained the three missing questions with the frozen configuration before reusing that cohort for development. On those 72 questions, Fast M answered 45 at CNY 0.001260 per question, Balanced D answered 42 at CNY 0.001452, and Quality C16 answered 46 at CNY 0.002118. Uniform 20 answered 45 at CNY 0.001392, and uniform 36 answered 45 at CNY 0.002040. Upstream answered 46 at CNY 0.004530. C16's one-question lead over U36 is limited evidence of equal-cost superiority. The receipt projection is `development-v6.csv`.

For a new portable run with a configured paid provider, prepare a JSON list of rows with `id`, `source`, `video`, `question`, `options`, and `answer`. Run `python benchmarks/run_panel.py panel.json results.csv --cache eval-cache --profile balanced --limit 20`. This uses the same CLI as a normal user. The limit is required, and the CSV and request cache let a repeated command resume. Choose a separate `fast` run to compare the package profiles. This portable workflow is distinct from the frozen paper reference.

The [research profile guide](../docs/research-repro.md) describes the exact JPEG and prompt replay used to verify the installed implementation. The [final application protocol and receipt replay](final-application.md) covers the six-turn instructional study, matching rules, blind grading and pricing scope.
