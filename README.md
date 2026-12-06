# Video Revisit

Give your visual AI agent a way to study a long video, find an earlier moment, and reopen the original frame. Tested on a **150.3-minute programming lecture**, including chapter notes, a question about a displayed C manual, and original-frame verification at **1:52:43**.

[简体中文](README.zh-CN.md) · [Five recorded demos](examples/launch-demos.md) · [Benchmark](docs/model-benchmarks.md) · [Agent Skill](skills/video-revisit/SKILL.md)

![Video Revisit pairs a compact overview with a timestamped path back to the source](docs/flow.svg)

## Quick start

Use Python 3.10 or later. Download the [v1.0.0 wheel](https://github.com/fuxiaoji/video-revisit-skill/releases/tag/v1.0.0), or install a checked-out source tree with `python -m pip install .`.

```sh
python -m pip install ./jointhd_video-1.0.0-py3-none-any.whl
jointhd overview lecture.mp4 --profile atlas16 --output atlas.json
jointhd expand lecture.mp4 T01 --pack atlas.json --occurrence 1 --output original.json
```

Choose a `T` code present in `atlas.json`. Ask a vision-capable host to open the JPEGs in `images` and use the packet text. `expand` returns source images and actual timestamps. Host mode makes no separate CLI model request. Your host still processes the images under its own limits.

To install the Skill for Codex, copy the `skills/video-revisit` folder to your Codex skills directory, normally `~/.codex/skills/`, and load `$video-revisit` in a chat. The wheel also installs this folder under `<environment>/share/jointhd/skills/video-revisit`. Other hosts can follow the same [SKILL.md](skills/video-revisit/SKILL.md) or call the CLI directly.

## Why Video Revisit?

A few snapshots make a fast overview, but the frame you need might be between them. Sending more full-size images costs more each time your agent answers. Video Revisit pairs a readable 16-frame overview with smaller observations at other times. The agent can follow a cell number back to the original pixels when it needs to check a line of code or compare two moments.

## What you can do

| Task | Command |
| --- | --- |
| Summarize a whole video | `jointhd summarize lecture.mp4 --profile atlas16` |
| Make timestamped lecture notes | `jointhd --notes lecture.srt lecture-notes lecture.mp4` |
| Search for evidence | `jointhd --notes lecture.srt find-evidence lecture.mp4 "Where does the function change?"` |
| Inspect an original time window | `jointhd inspect lecture.mp4 --start 06:00 --end 06:10` |
| Compare two times or continue a session | `jointhd study lecture.mp4 --state study.json --task compare --start 06:00 --end 21:10` |

Use an authorized local MP4 or direct media URL. Keep the same video, notes, cache, and sampling options across turns to reuse the index.

## Real examples

- **Read a 150-minute course.** Find the `printf` manual page, then open the frame showing `meow(3)` at 6763.000 s. [Course walkthrough](examples/launch-demos.md#a-study-a-150-minute-course)
- **Recover a technical sequence.** A recorded MiniMax session identifies the order of four drinks from a 34-minute coffee demonstration. [Operation walkthrough](examples/launch-demos.md#b-find-the-order-of-a-technical-operation)
- **Compare two real code examples with a GPT host.** Sol distinguished paired string arrays from one array of `person` structs. [Host walkthrough](examples/launch-demos.md#c-compare-video-moments-in-a-gpt-host)

## Performance

Six-turn reading used **48.7–50.0% fewer cumulative input tokens** than upstream multiframe packing across the three primary readers in the instructional study. Fully paired sessions included up to 20 sources per reader. On 525 paired Video-MME Long questions, GLM‑5.3‑Flash answered 343 correctly with Atlas16 versus 332 with Uniform‑32, at **32.5% lower tariff-equivalent cost**. Other readers made different quality–input trade-offs. [Matched results, units and raw denominators](docs/model-benchmarks.md)

![Measured Atlas16 and U32 input across three readers on the same 514 questions](docs/matched-reader-input.svg)

Across those 514 questions, Atlas16 used **29.8–34.5% fewer input tokens** than U32. On a separate HERBench evidence audit it achieved **92.6% as many annotated-window hits** with **25.9% fewer JPEG bytes**. The two methods shared 918 hits, or **84.1% of the windows U32 hit**. [Evidence counts and definition](docs/model-benchmarks.md#what-the-atlas-observes)

### Pick a starting point

| Your task | Start with |
| --- | --- |
| Browse the whole video with GLM, DeepSeek, MiniMax or a vision host | Atlas16 overview. Open both JPEGs from the saved evidence packet. |
| Search a lecture or tutorial | Find Evidence with the source captions. Open a result at its exact time. |
| Compare the same scene at two times | Study Session comparison. Reuse the index and show the original observations side by side. |
| Verify code, small text or a quick movement | Expand a cell or inspect a short original window. |

## Supported readers

Use a GPT host through its normal image tools. GPT‑6 Luna, GPT‑6.1 Terra and GPT‑6.2 Sol are recorded host labels. For an authorized image API, `--answer` supports [GLM, DeepSeek, MiniMax and OpenAI-compatible endpoints](docs/model-benchmarks.md#choose-a-profile). Atlas16 is a useful starting point for a wide overview with extra temporal samples. Use Balanced for a text-assisted trace or `inspect` when local resolution matters.

## Research and reproduction

The [benchmark guide](benchmarks/README.md) gives the visual-only protocol, receipt scoring and reproduction commands. The [research profile](docs/research-repro.md) covers separately pinned historical configurations. See [release notes](CHANGELOG.md) for v1.0.0. If referencing the software, cite the repository and version tag.

Code is [MIT licensed](LICENSE). Demo sources retain their original terms. The repository ships reproducible commands and receipt-derived examples. Obtain source media from its owner or authorized distributor.
