# JointHD

Browse, search, and revisit complete videos. JointHD sends a 16-frame overview and a compact page of additional timestamped observations to your existing vision agent. Open any cited frame at its original resolution. The workflow was tested on a **150.3-minute CS50 lecture** and works with DeepSeek, MiniMax, GLM, and OpenAI-compatible endpoints. The host-only workflow needs no additional API key.

[简体中文](README_zh.md) · [Five real demonstrations](examples/APPLICATIONS.md) · [Public results and replay](docs/model-benchmarks.md)

![A full video feeds a visual dictionary, a timeline, and source readback](docs/flow.svg)

```sh
python -m pip install .
jointhd overview lecture.mp4 --profile atlas16 --output atlas.json
jointhd expand lecture.mp4 T01 --pack atlas.json --occurrence 1
```

On the 20-video instructional panel, the MiniMax M3 run used **50.0% less cumulative input** than the upstream multiframe baseline and **6.8% more** than uniform 16 frames. Both baselines had the same source tools. [Application measurements and replay](benchmarks/final-application.md).

<!-- public-results-snapshot -->
**Video-MME Long** · GLM-5.3-Flash answered **343/525** with Atlas16 (324/525 with U16 and 332/525 with U32), at **32.5% less tariff-equivalent cost** than U32. Atlas16 and U32 tied on HERBench Flash at 55/126, with 33.6% fewer input tokens from Atlas16. [Matched results and replay](docs/model-benchmarks.md#video-mme-long-progress).
<!-- /public-results-snapshot -->

<!-- grand-benchmark -->
The [frozen benchmark](docs/model-benchmarks.md#grand-benchmark-receipt-snapshot) includes the completed Video-MME, HERBench and matched three-provider results.
<!-- /grand-benchmark -->

### Read, search, and return evidence

```sh
python -m pip install .
jointhd --notes lecture.srt lecture-notes lecture.mp4 --output notes.json
jointhd --notes lecture.srt find-evidence lecture.mp4 "Which matrix is used in the worked example?"
jointhd --notes lecture.srt study lecture.mp4 --state study.json
jointhd --notes lecture.srt study lecture.mp4 --state study.json --task chapter --start 18:00 --end 19:30
jointhd --notes lecture.srt study lecture.mp4 --state study.json --task find --question "Where does the example change?"
jointhd --notes lecture.srt study lecture.mp4 --state study.json --task compare --start 18:20 --end 45:10
jointhd --notes lecture.srt study lecture.mp4 --state study.json --task detail --start 45:09 --end 45:12
jointhd --notes lecture.srt study lecture.mp4 --state study.json --task evidence --start 45:09 --end 45:12
```

**Lecture Notes** adds timestamped excerpts from across the video to an Atlas overview. **Find Evidence** opens original observations around indexed caption or OCR leads. **Study Session** reuses the index and saves task and source references. An image-capable host retains its answers in the conversation. A configured API can save answers with `--answer`. Original evidence export runs locally.

### See a real reading session

| Task | What worked | Recorded run |
| --- | --- | --- |
| University lecture | Read the Weierstrass model from the original board at 205.267 seconds. | [Lecture](examples/demo-records/lecture.json) |
| Technical tutorial | Recover the order of four coffee preparations from the atlas. | [Process](examples/demo-records/process.json) |
| Software interface | Find the software demonstration and inspect an original frame at 293.840 seconds. | [Software](examples/demo-records/software.json) |
| Repeat scene | Open two actual moments before deciding whether the artworks match. | [Comparison](examples/demo-records/comparison.json) |
| Over two hours | Browse 150 minutes of CS50 and inspect the `meow(3)` call at 6763.000 seconds. | [CS50 session](examples/APPLICATIONS.md#complete-programming-lecture) |

The [five release examples](examples/demo-records/final-demos.json) give each public source, replay commands, the measured highlight, and timestamps. The [150-minute CS50 walkthrough](examples/APPLICATIONS.md#complete-programming-lecture) includes the complete Study Session sequence.

In a 12-video, six-turn MiniMax M3 pilot, JointHD answered 10/12 factual follow-ups, compared with 6/12 for uniform 16 frames and 8/12 for the complete upstream workflow. The three methods shared direct source tools. JointHD used 51.0% fewer input tokens than upstream and 5.5% more than uniform. In the eight questions using the overview and earlier turns, the corresponding scores were 6, 2, and 4.

On 42 questions from 14 videos, JointHD and the matched upstream Skill each answered 26 correctly. JointHD used **69.8% fewer input tokens** and **65.2% less standardized API cost** in that cohort. The [evaluation](benchmarks/README.md) documents the measured settings and uniform baselines.

```sh
python -m pip install .
jointhd summarize lecture.mp4
jointhd ask lecture.mp4 "Where did the instructor explain why the experiment failed?"
jointhd ask lecture.mp4 "What changes at 06:05?"
jointhd ask lecture.mp4 "Which two procedures are demonstrated?" --profile quality
jointhd inspect lecture.mp4 --start 06:00 --end 06:10
jointhd overview lecture.mp4 --output pack.json
jointhd chapters lecture.mp4 --pack pack.json
jointhd expand lecture.mp4 G04 --pack pack.json
jointhd expand lecture.mp4 G04 --pack pack.json --occurrence 1
jointhd overview lecture.mp4 --profile atlas --output atlas.json
jointhd expand lecture.mp4 T03 --pack atlas.json --occurrence 1
```

The default returns local JPEG or PNG paths and timestamped text for your current agent. Start with a full-video summary, follow up on a section, then retrieve the original frame at the cited time. See the [verified workflows](examples/README.md) and [中文说明](README.zh-CN.md).

In the installed demo, a 31-minute video produced a two-page dictionary and a trace including `08:30–08:55 G06 ×3` and `10:00–11:04 G05 ×6`. The follow-up located a cat next to the yoga mat at 636 seconds. JointHD returned the original 1280×720 frame at 636.503 seconds with a local command.

### Evidence tiers

- `fast` returns one page and compact measured text.
- `balanced` includes a trace of which scene anchor each observation matches.
- `atlas` preserves a uniform 16-frame overview and adds a page of real time samples. Use `inspect` for a native-resolution detail at a known time.
- `quality` keeps the base JPEG and adds a page of up to 16 observed frames. Choose `--additions 8` for a smaller search. Both observed sizes can have the same image-token cost when the provider bills by image dimensions.
- `research-repro` uses the same V6 selection, exact-PTS renderer and trace serializer as the paper. A frozen reference state supplies the V5 base JPEG, aligned feature index and measured text. Without a state, point `--reference-checkout` at the original V5 implementation and configure its local dependencies to prepare one from the source video.

```sh
jointhd ask lecture.mp4 "QUESTION" --profile research-repro --reference-state reference-state.json
```

Add `--reference-tier fast` or `--reference-tier balanced` to match the single-page paper request. The portable profiles use a simpler base index and are distinct from these exact research profiles. The reference-state exporter and examples stay local when they contain private media paths. The package does not distribute model weights or benchmark media.

The `extra4`, `atlas16` and `atlas64` profiles use the same 1280×800 uniform 16-frame overview from the shared index. They append one 640×400 JPEG with actual samples and time labels. Empty atlas cells have no available observation. A saved pack identifies each cell's measured PTS and lets you expand it at original resolution. `--profile research-repro --reference-tier atlas16` runs the atlas codec directly from the local index. Exact replay of historical JPEGs requires their frozen inputs.

## Install and use

Use Python 3.10 or later. PyAV supplies video decoding. The core runs on CPU and needs no model download. The `clip` extra accepts a local CLIP ONNX vision export with `pixel_values` input and `image_embeds` output. The `ocr` extra supplies optional local OCR. Use local videos or direct HTTP(S) media URLs you can legitimately read. A watch page may require an authorized local export first.

```sh
python -m pip install '.[clip,ocr]'
jointhd index lecture.mp4
jointhd --notes lecture.srt summarize lecture.mp4
jointhd --ocr ask lecture.mp4 "What does the final slide say?"
```

Use a common cache (`--cache DIR` or `JOINTHD_CACHE`) and the same optional index settings on follow-ups. `--notes` accepts SubRip, WebVTT or JSON timestamp records with `start`, optional `end`, `text`, and optional `kind` such as `ocr` or `asr`. The JSON output includes image paths, sample timestamps, index reuse, and local latency. `inspect` returns original-resolution PNG files. `--profile fast` omits the trace. The default balanced profile includes it. `inspect` provides explicit deeper reading.

The portable `ask` command prioritizes a single `MM:SS` or `HH:MM:SS` clock time in the question and fills the local slots with nearby source frames. The returned times are measured frame timestamps. Use `inspect` for a larger time span or full-resolution files.

### Agent skill

Install the CLI, then place [the skill folder](skills/jointhd) in the host's skill directory. For a Codex checkout, `.agents/skills/jointhd` enables project discovery. Ask the host to use `$jointhd` on the video. The host reads the generated evidence images and supplies the answer.

### Standalone API answer

Set `JOINTHD_API_BASE`, `JOINTHD_MODEL`, and `JOINTHD_API_KEY` for an authorized Chat Completions vision endpoint. Use `JOINTHD_IMAGE_DETAIL` only when your endpoint supports the selected value. DeepSeek Flash has been exercised with standard JPEG input. Endpoint compatibility and cost can vary across accounts and model versions.

`JOINTHD_PROVIDER` can supply the standard endpoint and request defaults for `deepseek`, `minimax`, or `glm`. For `glm`, use the BigModel standard API with an authorized inference key, `JOINTHD_MODEL=glm-5.4` or `glm-5.3-flash`, and `--max-tokens 1024`. For a custom authorized endpoint, keep the default `openai-compatible` profile and provide `JOINTHD_API_BASE`.

```sh
jointhd summarize lecture.mp4 --answer --output summary.json
```

Provider receipts record actual usage. To attach a cost computed from the provider's tariff, configure `JOINTHD_INPUT_PER_MILLION`, `JOINTHD_CACHED_INPUT_PER_MILLION`, `JOINTHD_OUTPUT_PER_MILLION`, and `JOINTHD_CURRENCY`. Exact matching paid requests use the existing receipt. The host mode makes zero model API calls from the CLI.

`--packing split` sends the same observations as two 1280×400 images per 4×4 page. Cell and dictionary codes keep their original numbering. In an eight-question calibration with MiniMax M3, the single-page and split layouts scored 5/8 and 6/8, with 2,080 and 2,118 mean input tokens. The default is the single-page layout.

## Benchmark results

![Input-token reductions and correct answers for five readers on the same 40 questions](docs/model-input-tokens.svg)

Across the same 40 questions from 32 videos, Balanced used 20.6–77.7% fewer input tokens than the upstream multiframe workflow. The accuracy trade-off varied by reader. [Per-model tokens, U16 baseline, and reproducible source data](docs/model-benchmarks.md).

On a previously held-out 42-question video panel, supplying the time trace with fixed images and short text raised DeepSeek Flash accuracy from 19/42 to 26/42. The archived bridge study separately reports GLM-5.4 Atlas16 at 84/126, U16 at 84/126 and upstream at 79/126. Those are matched subsets. The [public benchmark guide](benchmarks/README.md#official-public-benchmarks) explains visual-only Video-MME evaluation, fixed rosters and how to reproduce the accuracy, coverage and tariff tables.

On the four-way intersection of the prespecified Video-MME Long visual-only batch, Atlas16 scored 35/56 on GLM-5.3-Flash and 36/57 on GLM-5.4. The full upstream pack scored 35/56 and 40/57, respectively. Atlas16 reduced tariff-equivalent cost by 77.4% and 78.3% on those same questions. The register contains all 300 planned questions, including missing responses. [Strict and revised scores](docs/model-benchmarks.md#video-mme-long-progress).

## Research and citation

*JointHD: Source-Addressable Visual Coding for Cost-Efficient Long-Video Agents*. Research manuscript in preparation. The [evaluation notes](benchmarks/README.md) give protocol and scope. Code is MIT-licensed. Video sources and separately acquired model files follow their respective terms.
