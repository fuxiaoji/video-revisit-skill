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

## Two-page research profile

The installed research profile processed the same original from a cold cache. A later run used the explicit elapsed-seconds instruction and summarized standing poses, mat work, and the final title card. When asked what appeared by the mat at 636 seconds, it reported a cat and the instructor holding a standing pose with hands together. A local time-window request returned 1280×720 source frames including 636.503 seconds. The revised summary used 1,801 input tokens and the contextual follow-up used 1,794. Each used one model call. The local frame request used zero.

See [five real long-video workflows](APPLICATIONS.md) for lectures, technical procedures, software interfaces, repeat scenes, and extended reading.
