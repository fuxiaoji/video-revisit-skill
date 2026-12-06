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

## Official public benchmarks

Install the benchmark dependencies with `python -m pip install '.[benchmark]'`. The benchmark scripts are available in this checkout and in the wheel's `share/jointhd/benchmarks` directory. Obtain annotations and complete videos under the respective dataset terms. Keep those assets in a local cache.

| Dataset | Annotation source | Planned scope |
| --- | --- | --- |
| [Video-MME](https://github.com/MME-Benchmarks/Video-MME) | [Pinned release](https://huggingface.co/datasets/lmms-eval/Video-MME/tree/ead1408f75b618502df9a1d8e0950166bf0a2a0b) | Official test including all three duration groups |
| [MLVU](https://github.com/JUNJIE99/MLVU) | [Pinned objective Dev files](https://github.com/JUNJIE99/MLVU/tree/bc1a68d1efbcdb949a20a83677e1e8b4ec9f3e79/data) | Seven multiple-choice tasks |
| [LongVideoBench](https://github.com/longvideobench/LongVideoBench) | [Official validation release](https://huggingface.co/datasets/longvideobench/LongVideoBench/tree/60d1c89c1919a198b73be39c2babb213b29d6a5c) | Val, with the original duration groups |
| [LVBench](https://github.com/zai-org/LVBench) | [Pinned release](https://huggingface.co/datasets/zai-org/LVBench/tree/0caedb92002cc268bad486449e551c76f0485670) | Official annotated questions |
| [Video-MME-v2](https://github.com/MME-Benchmarks/Video-MME-v2) | [Pinned release](https://huggingface.co/datasets/MME-Benchmarks/Video-MME-v2/tree/6e4bebb03202e1ddbf3d37703e560e51c5aa2d64) | Optional source staging. Leaderboard scoring also needs the official group evaluator. |

### Frozen visual-only protocol

U16 and Atlas16 use the same base JPEG. Atlas16 adds its 640×400 page of actual source observations. U32 uses two 1280×800 pages. The upstream arm runs the external video-understander balanced extractor at resolution 336 with ASR disabled and packs all returned frames into pages. A single answer request uses the same question, options, response protocol and output cap for all four arms. The image labels are elapsed source times. Subtitles, ASR and OCR are absent in the visual-only protocol.

The reference upstream checkout is [video-understander at 1eeb019](https://github.com/qinghui316/video-understander/tree/1eeb01957d2cbb8bc1f8ba7fddfec24dcf490631). Each upstream packet records the extractor entry point's SHA-256.

Use a JSON roster with one row per official question. Required fields are `dataset`, `official_split`, `question_id`, `source_id`, `duration_group`, `task_type`, `question`, `options`, `gold`, `cohort` and `protocol`. Use `portable-atlas16-visual-v1` as the protocol. Supply a `video` path only after checking that it points to the complete source. Preserve missing-source rows. Use `gold_candidates` for an official answer appearing in multiple choices and keep unresolved annotations in the planned denominator. `public_manifest.py` imports the pinned layouts, checks annotation hashes, and can stage individual Video-MME archive members from an official ZIP index. Its `--help` documents the inputs.

For exact annotation reconstruction, place the benchmark supplement's `metadata/annotation-lock.json` in the run's `metadata` directory. The lock lists official download URLs, expected local filenames, commit IDs and SHA-256 values. The supplement also provides the Video-MME ZIP member index, the frozen question IDs and a receipt projection for scoring without the media. LongVideoBench and MLVU gated assets require permission from their dataset owners.

Recalculate both scoring versions from a complete roster and existing raw receipts with `python benchmarks/public_score.py roster.json runs/public replay.json --models glm-5.3-flash glm-5.4`. This command only reads local files. The same script is installed under `share/jointhd/benchmarks`. The revised parser accepts a final valid letter, or a final letter followed by its matching option text. The original strict result remains available for comparison.

```sh
python benchmarks/run_panel.py public roster.json runs/public \
  --cache local-cache --cohort long-first300 \
  --arms uniform16 atlas16 uniform32 upstream \
  --upstream-script /path/to/video-understander/scripts/understand.py --dry-run

python benchmarks/run_panel.py public roster.json runs/public \
  --cache local-cache --cohort long-first300 --model glm-5.3-flash glm-5.4 \
  --arms uniform16 atlas16 uniform32 upstream \
  --upstream-script /path/to/video-understander/scripts/understand.py --budget-cny 45 --key-stdin

python benchmarks/score.py public roster.json runs/public --output runs/public/summary.json
```

Prepare the upstream environment and put FFmpeg on PATH before enabling its arm. The paid command accepts an authorized BigModel standard API key through a hidden prompt or via `GLM_STANDARD_API_KEY`. The numeric cap is an example. Use one paid process per budget directory. Each confirmed charge uses the model's published tariff with the provider's measured usage. The ledger retains reserves for ambiguous requests and the cache reuses exact request receipts. The scorer reports planned counts, verified media, paired accuracy, token usage and cost. Compare methods on the same question IDs. MLVU additionally reports a task macro average when all seven tasks have received answers.

The default allows one in-flight request per model. Use `--per-model 2` if the account permits it. Creating a file named `pause-requested` in the run directory lets the existing queue finish before stopping. Remove the marker and rerun the same command to resume.

New standard GLM requests include an explicit request ID. Three consecutive transport failures stop further submissions. A dropped synchronous connection can still incur usage. Review the provider's [billing statement](https://open.bigmodel.cn/finance/expensebill/list?active=detail) before releasing any unresolved reserve.

For a different authorized visual endpoint, use a separate run directory. Set `JOINTHD_API_BASE` and `JOINTHD_API_KEY`, then pass `--provider openai-compatible --model MODEL --tariff INPUT CACHED OUTPUT` using that endpoint's CNY-per-million prices. Pass the same model ID to the scorer with `--model`.

Use `--cohort all --dataset Video-MME --split test --duration-group long` for the full 900-question long group. Supply `--dataset MLVU --split dev` or `--dataset LongVideoBench --split val` with `--cohort all` for those scopes.
