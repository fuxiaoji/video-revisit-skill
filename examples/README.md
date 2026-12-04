# A complete video interaction

Use an authorized long video. The commands reuse the same source index.

```sh
jointhd summarize VIDEO --answer --output summary.json
jointhd ask VIDEO "What was the main demonstration trying to establish?" --answer --output followup.json
jointhd inspect VIDEO --start 360 --end 370 --output evidence.json
```

Use the actual support time returned in the summary or follow-up for the final command. Its output names the local original-resolution evidence files. Provider receipts in `summary.json` and `followup.json` include input and output usage. A host agent can use the same interaction by omitting `--answer` and reading the emitted image and text.

## Verified host example

In a 31-minute yoga video, a Codex host using the installed CLI summarized the progression from seated warm-up to standing flow and floor work. A follow-up requested visible details. The host opened an original-resolution frame at **636.503 s** and verified a gray cat, then opened another at **1393.492 s** to confirm a reclining stretch. The first local overview took 11.8 s and a warm summary pack took 0.8 s in this run. The CLI made zero additional model calls in host mode. The host's own API usage and latency are separate.
