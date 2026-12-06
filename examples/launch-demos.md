# Five recorded Video Revisit demos

Run these commands with an authorized copy of the source under the filename shown. The commands build local evidence. The quoted findings and usage are from archived model turns. Video pixels and full subtitles stay with the source distributor. The [evidence replay cards](replay-preview.svg) show how the recorded results look together.

## A. Study a 150-minute course

Ask which function the instructor's manual page describes, then verify the argument in a later `meow` example. MiniMax M3 identified `printf` in the hosted study. It answered `meow(4)` on the detail turn. The installed native read at **6763.000 s** shows `meow(3)`. A person checked the original at the supplied time. The installed lookup makes no model call. The [CS50 record](demo-records/cs50-code-readback.json) gives the actual model reply, native PTS and time.

```sh
jointhd --samples 96 --notes lecture1.srt lecture-notes lecture1-360p.mp4 --output notes.json
jointhd --samples 96 --notes lecture1.srt study lecture1-360p.mp4 --state cs50.json --task overview
jointhd --samples 96 --notes lecture1.srt study lecture1-360p.mp4 --state cs50.json --task find --question "Which C function does the displayed manual describe?"
jointhd --samples 96 --notes lecture1.srt study lecture1-360p.mp4 --state cs50.json --task evidence --start 6761 --end 6765 --output native.json
```

[CS50 Week 1 source and captions](https://cs50.harvard.edu/x/2026/weeks/1/), [course license](https://cs50.harvard.edu/x/license/).

Open the JPEGs and text referenced by notes.json in your vision host. For exact source evidence, use native.json and select the entry whose recorded time is 6763.000 s.

## B. Find the order of a technical operation

Ask which drinks are demonstrated and in what order. From the 34-minute recording, MiniMax M3 read **manual espresso, piccolo latte, dirty chai, Vienna coffee**. The original read near **21:29.955** provides a check against the overview. The archived [process receipt](demo-records/process.json) contains the exact request, answer, comparison arms and input usage.

```sh
jointhd overview coffee.mp4 --profile atlas16 --output coffee.json
jointhd inspect coffee.mp4 --start 21:27 --end 21:33 --output check.json
```

[Original tutorial](https://www.youtube.com/watch?v=lVeNTofDB2k).

## C. Compare video moments in a GPT host

Ask how the two implementations store names and phone numbers around **52:19** and **59:48**. GPT‑6.2 Sol answered that the first uses two parallel string arrays and the second an array of `person` structs. The recorded comparison turn used **22,965 Codex host input tokens**, including host context. Open the exported images in the host together. [Host model measurements](../docs/model-benchmarks.md#gpt-host-measurements)

```sh
jointhd study lecture3.mp4 --state arrays.json --task compare --start 52:19 --end 59:48 --output compare.json
```

[CS50 Week 3 source](https://cs50.harvard.edu/x/2026/weeks/3/), [course license](https://cs50.harvard.edu/x/license/).

## D. Compare input when the task is identical

Use Atlas16 as the first visual read on the same Video-MME Long questions. On the 514-question three-reader intersection, the matching prompts and JPEGs were verified byte for byte across providers. Mean Atlas16/U32 input was **1825/2787** for GLM Flash, **975/1390** for DeepSeek, and **1982/2949** for MiniMax. Correct answers were **333/325**, **279/300**, and **234/263** respectively. The frozen CSV and active scoring entry point reproduce the comparisons offline.

```sh
python benchmarks/run_panel.py public --help
python benchmarks/public_score.py --help
```

[Frozen results](../docs/model-benchmarks.md#same-questions-across-three-readers), [official source benchmark](https://video-mme.github.io/).

## E. Follow an atlas address back to the original

Ask to open what is shown in atlas cell **T13**. For the tested CS50 source, that resolves to **6951.208 s**, decoded PTS **85,416,448**. The wheel returns the native PNG and neighboring PTS values, with zero model calls. The file with the exact observation is in `evidence[].original` and the associated time in `evidence[].seconds`. This is a different moment from the `meow(3)` check in Demo A.

```sh
jointhd --samples 96 overview lecture1-360p.mp4 --profile atlas16 --output atlas.json
jointhd --samples 96 expand lecture1-360p.mp4 T13 --pack atlas.json --occurrence 1 --output t13.json
```

[CS50 Week 1 source](https://cs50.harvard.edu/x/2026/weeks/1/), [measured frame details](APPLICATIONS.md#complete-programming-lecture).

[More recorded readings](APPLICATIONS.md) include lecture boards, laboratory work, software interaction and repeated scenes.
