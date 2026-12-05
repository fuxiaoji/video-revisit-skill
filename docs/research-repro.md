# Replaying a research evidence pack

The standard wheel includes portable Atlas and native source readback. These run from a fresh local video. To regenerate aggregate paper tables, use [the public application data and script](../benchmarks/final-application.md). Exact JPEG and prompt replay of a historical Fast, Balanced or Quality request requires the corresponding frozen version-1 inputs below.

Install the wheel and obtain the original video legally. With the corresponding prepared version-1 state, run:

```sh
jointhd ask VIDEO "EXACT QUESTION" --profile research-repro --reference-state state.json
jointhd ask VIDEO "EXACT QUESTION" --profile research-repro --reference-state state.json --reference-tier balanced
```

Each command returns the image paths, JPEG SHA-256 values, and the exact prompt without a model call. Quality additionally returns the complete local trajectory and the indices of runs included in the prompt. Use these fields to compare with an experiment receipt. Fast is available with `--reference-tier fast`. Add `--answer` only when you intend to call your configured provider.

The state contains the question, source SHA-256, relative paths to the frozen base JPEG and feature NPZ, the base JPEG SHA-256, the dictionary and full sampled PTS timeline, aligned OCR and relevance observations, and the original prompt, trace, and short measured text. The feature arrays are named `vectors` and `pts`. They follow the sample order in `timeline.observations`. Inspect `src/jointhd/reference.py` for the exact file contract.

To build a state from a new video with the original research stack, supply `--reference-checkout PATH` in place of `--reference-state`. This requires the existing JointHD V5 research checkout with its V2–V4 dependencies, FFmpeg, and the local model export used by that checkout. Its assets and source videos follow their original terms. The wheel also has self-contained portable profiles for video analysis with an optional local feature model.
