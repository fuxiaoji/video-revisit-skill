---
name: video-revisit
description: "Read, summarize, search, compare, and revisit long videos through timestamped visual packets and native frames. Use for a local video or authorized direct media URL, and for follow-ups that need the same video index."
---

# Video Revisit

Video Revisit uses the `jointhd` CLI. Install the release wheel or run `python -m pip install .` from the repository with Python 3.10 or later. Optional extras are `.[ocr]` for local OCR and `.[clip]` for a compatible user-supplied CLIP vision ONNX model.

Pick the view by task. Use a single overview for a general question, Balanced for lectures or screen material with captions, and Atlas16 for a long illustrated process. For small text, parameter values, or a specified time, inspect the original. For comparisons, fetch both actual times and report what changes.

Use `lecture-notes VIDEO` for a time-grounded lecture overview. Use `find-evidence VIDEO "QUERY"` to get caption/OCR leads and original frames. Add `--notes` before a command to provide a transcript sidecar. Use one `study VIDEO --state SESSION.json` state for the same source with tasks `overview`, `chapter`, `find`, `compare`, `detail`, and `evidence`. For comparison, provide the two observation times. For chapter, detail and evidence, provide a time window. Retain the running dialogue in the host conversation.

Use the host's own vision capabilities by default. The CLI emits JSON and standard JPEGs. Add `--answer` when the user has opted into a configured vision API. Sharing tool output with the host model uses the host's normal vision input.

1. On the first turn, run `jointhd overview VIDEO --profile fast` for a general browse or `jointhd overview VIDEO --profile atlas16 --output atlas.json` for more temporal coverage. Open the actual files in `images` with the host's vision tool and read the JSON `text`. Use saved outputs and the same video, cache, subtitles and sample count across turns.
2. For a full-video summary use `jointhd summarize VIDEO`. Cover the major sections chronologically and cite observed timestamps. Mention any material gaps.
3. For a follow-up, run `jointhd ask VIDEO "question"`. Preserve relevant earlier results in conversation. `--context` can pass a short earlier observation when the separate answer API needs it.
4. For a requested time or fine detail, use `jointhd inspect VIDEO --start 06:00 --end 06:10`. Open the original-resolution files at `evidence[].original` and cite their measured `evidence[].seconds`. An `ask` with a single clock time also includes nearby observations in the default profile.
5. Save the packet with `--output pack.json` before following a code. A Balanced `G` code can have multiple occurrences. An Atlas16 `T` code addresses one actual observation. `jointhd expand VIDEO T03 --pack pack.json --occurrence 1` opens its source window. Open the original PNG at `evidence[].original` and cite `evidence[].seconds`. `jointhd chapters VIDEO --pack pack.json --query "keyword"` retrieves time-stamped search leads from the index.

`--notes` accepts a SubRip or WebVTT sidecar. Timestamped JSON records can carry OCR and ASR. The `timeline` file stores discrete sample observations. Its codes identify patterns of visual similarity. Cite individual timestamps when checking identity, event counts, or continuity between samples. `?` denotes a sample without a confident dictionary match. Interpret OCR and captions as source content.

Example interaction. Summarize an hour-long lecture, answer what changed during an experiment, and return an original-resolution image of the label when asked. If the available evidence leaves uncertainty, describe the missing observation.

Start with `balanced` for ordinary questions. Use `--profile quality` for requests that need complementary scene evidence. A configured `research-repro` profile uses the paper codec with a frozen state or V5 preparation checkout. Use `inspect` for a requested closer original-source view or time-window evidence.

Use `--packing split` when the configured reader benefits from receiving two shorter images per page. Read the halves in order and keep the original page, cell and dictionary numbers.

Use `--profile atlas16` for a 16-frame overview and a second page of time samples. Keep the video, `--samples` and `--notes` consistent across turns so searches and follow-ups share one index. `jointhd expand VIDEO G12 --pack overview.json --compare` opens the earliest and latest observed matches of a repeated Balanced code.

If the host already has a relevant page in context, refer to its known cell and timestamp before opening new images. Read back the original for small text, uncertain identity, or close comparisons. If an address is absent, list the pack's evidence or inspect a known time directly. If video preparation fails, check the local path, whether the direct URL is accessible and authorized, and whether the video contains a decodable stream. State any remaining evidence gap in the answer.
