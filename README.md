# JointHD

Understand a long video with one image, a compact time trace, and original frames when you need a closer look.

![JointHD evidence flow](docs/flow.svg)

On a 42-question, 14-video research panel, frozen JointHD D and the matched video-understander baseline each answered 26 questions correctly. JointHD D used **69.8% fewer billed input tokens** and **65.2% less standardized cloud cost** with the same DeepSeek Flash reader. See [the evaluation](benchmarks/README.md) for the dataset, controls, and scope. The installable CLI exposes the same evidence representation with a portable sampling and localization policy.

```sh
python -m pip install .
jointhd summarize lecture.mp4
jointhd ask lecture.mp4 "Where did the instructor explain why the experiment failed?"
jointhd inspect lecture.mp4 --start 360 --end 370
```

The default returns local JPEG or PNG paths and timestamped text for your current agent. For example, summarize a full lecture and ask a follow-up, then retrieve the original frame at the cited time. See the [verified demo](examples/README.md) and [中文说明](README.zh-CN.md).

## Install and use

Use Python 3.10 or later. PyAV supplies video decoding. The core runs on CPU and needs no model download. The `clip` extra accepts a local CLIP ONNX vision export with `pixel_values` input and `image_embeds` output. The `ocr` extra supplies optional local OCR. Use local videos or direct HTTP(S) media URLs you can legitimately read. A watch page may require an authorized local export first.

```sh
python -m pip install '.[clip,ocr]'
jointhd index lecture.mp4
jointhd --notes lecture.srt summarize lecture.mp4
jointhd --ocr ask lecture.mp4 "What does the final slide say?"
```

Use a common cache (`--cache DIR` or `JOINTHD_CACHE`) and the same optional index settings on follow-ups. `--notes` accepts SubRip or JSON timestamp records with `start`, optional `end`, `text`, and optional `kind` such as `ocr` or `asr`. The JSON output includes image paths, sample timestamps, index reuse, and local latency. `inspect` returns original-resolution PNG files. `--profile fast` omits the trace. The default balanced profile includes it. `inspect` provides explicit deeper reading.

### Agent skill

Install the CLI, then place [the skill folder](skills/jointhd) in the host's skill directory. For a Codex checkout, `.agents/skills/jointhd` enables project discovery. Ask the host to use `$jointhd` on the video. The host reads the generated evidence images and supplies the answer.

### Standalone API answer

Set `JOINTHD_API_BASE`, `JOINTHD_MODEL`, and `JOINTHD_API_KEY` for an authorized Chat Completions vision endpoint. Use `JOINTHD_IMAGE_DETAIL` only when your endpoint supports the selected value. DeepSeek Flash has been exercised with standard JPEG input. Endpoint compatibility and cost can vary across accounts and model versions.

```sh
jointhd summarize lecture.mp4 --answer --output summary.json
```

Provider receipts record actual usage. To attach a cost computed from the provider's tariff, configure `JOINTHD_INPUT_PER_MILLION`, `JOINTHD_CACHED_INPUT_PER_MILLION`, `JOINTHD_OUTPUT_PER_MILLION`, and `JOINTHD_CURRENCY`. Exact matching paid requests use the existing receipt. The host mode makes zero model API calls from the CLI.

## Research and citation

*JointHD: Visual Dictionary and Temporal Trace Coding for Cost-Efficient Long-Video Agents*. Research manuscript in preparation. The [evaluation notes](benchmarks/README.md) give protocol and scope. Code is MIT-licensed. Video sources and separately acquired model files follow their respective terms.
