# Six-turn application evaluation

The instructional panel enrolls complete MIT OpenCourseWare and Harvard CS50 lectures. Each video uses a frozen overview, chapter, untimed fact, comparison, detail and native-read request. JointHD starts with Atlas16. The uniform arm starts with one uniform 16-frame page. The upstream arm uses the video-understander multiframe pack. All three share eligible official captions, time-window information and identical source tools.

The portable application and the arithmetic replay run on a clean checkout. For the integrated table, run:

```sh
python benchmarks/replay_application.py
```

Its output shows the number of sources with all six turns in all three arms. It also shows the denominator of planned turns, accumulated input tokens and proposition scores for those complete sources. The CSV preserves missing calls, exact original-read PTS, and the per-turn input accounting.

The result marked semantic is a separate text-only read by DeepSeek Flash of shuffled candidate answers and frozen facts. It was performed independently of the three main answer-model endpoints. It covers each primary reader's chapter turns and the MiniMax comparison turns. Its input excludes method names and primary mechanical scores. The reference facts and original matching results remain in the data.

Provider input totals include earlier interaction context resubmitted to the reader and any optional extra model call. Local download, indexing, search and frame decoding have separate measurements. GLM tariff equivalents apply published rates to measured usage. The MiniMax and Codex subscription rows record tokens.

The repository distributes application receipt data and the portable codec. Exact byte-for-byte reruns of the older Fast, Balanced and Quality protocols require the prepared research inputs described in [research replay](../docs/research-repro.md).
