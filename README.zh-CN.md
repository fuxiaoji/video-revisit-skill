# JointHD 长视频理解

用 16 帧全景和一张附有真实时间戳的紧凑图谱浏览、搜索与回看长视频。需要核对细节时，可按编号展开原分辨率帧。已实测 **150.3 分钟完整 CS50 课程**。现有视觉 Agent 可直接读取证据包，无需另配 API 密钥，也支持 DeepSeek、MiniMax、GLM 和 OpenAI 兼容接口。

[English](README.md) · [五个真实演示](examples/APPLICATIONS.md) · [公开基准和复算](docs/model-benchmarks.md)

```sh
python -m pip install .
jointhd overview lecture.mp4 --profile atlas16 --output atlas.json
jointhd expand lecture.mp4 T01 --pack atlas.json --occurrence 1
```

<!-- public-results-snapshot -->
**Video-MME Long** 的 GLM-5.3-Flash 三臂共同题中，Atlas16 答对 **343/525**，U16 答对 324/525，U32 答对 332/525。Atlas16 较 U32 少用 **32.5%** 的费率折算费用。HERBench 的两种配置均为 55/126，Atlas16 输入少 33.6%。[按模型的结果与复算](docs/model-benchmarks.md#video-mme-long-progress)
<!-- /public-results-snapshot -->

<!-- grand-benchmark -->
[冻结的公开评测](docs/model-benchmarks.md#grand-benchmark-receipt-snapshot)包含 Video-MME、HERBench 和三家模型的同题结果。
<!-- /grand-benchmark -->

```sh
python -m pip install .
jointhd index video.mp4
jointhd overview video.mp4
jointhd summarize video.mp4
jointhd ask video.mp4 "整个演示的结果是什么？"
jointhd ask video.mp4 "06:05 时画面发生了什么？"
jointhd overview video.mp4 --output pack.json
jointhd chapters video.mp4 --pack pack.json
jointhd expand video.mp4 G04 --pack pack.json --occurrence 1
jointhd inspect video.mp4 --start 06:00 --end 06:10
```

默认由本地工具生成证据包，宿主 Agent 读取 `images` 和 `text`，并据此回答。需要独立调用多模态 API 时，按英文说明配置接口后添加 `--answer`。`--notes` 可接已有 SRT 或带时间戳的 OCR/ASR JSON。安装 OCR 扩展后可通过 `--ocr` 本地识字。

保持缓存和输入选项一致可复用索引。字典编号只代表与参考画面相似的真实采样，`?` 表示未知。引用原片时以解码出的实际时间为准。对局部文字或短暂事件，可用 `inspect` 打开原分辨率 PNG 核验。

冻结科研版本在 14 部视频的 42 道题上与匹配上游各答对 26 题。DeepSeek Flash 输入 token 减少 69.8%，该实验统一费率费用减少 65.2%。[实验范围](benchmarks/README.md) · [英文安装/API 说明](README.md)

## 听课、查证和连续阅读

```sh
jointhd --notes lecture.srt lecture-notes lecture.mp4
jointhd --notes lecture.srt find-evidence lecture.mp4 "例题中写的矩阵是什么？"
jointhd --notes lecture.srt study lecture.mp4 --state study.json
jointhd --notes lecture.srt study lecture.mp4 --state study.json --task chapter --start 18:00 --end 19:30
jointhd --notes lecture.srt study lecture.mp4 --state study.json --task compare --start 18:20 --end 45:10
jointhd --notes lecture.srt study lecture.mp4 --state study.json --task evidence --start 45:09 --end 45:12
```

课程笔记使用图谱和全片时间分布的字幕候选。查证按字幕或 OCR 线索打开原片并保留实际时间。连续阅读在本地保存任务和原片引用，不需要另配 API 即可在宿主内继续追问。配置独立推理服务后可用 `--answer` 保存模型答案及用量。

## 五个真实用户场景

[课程板书](examples/demo-records/lecture.json) · [教程操作顺序](examples/demo-records/process.json) · [软件界面](examples/demo-records/software.json) · [两次场景比较](examples/demo-records/comparison.json) · [113 分钟视频连续阅读](examples/demo-records/long-session.json)。

20 部教学视频的六轮 MiniMax M3 实验中，JointHD 较上游多图工作流少用 50.0% 累计输入，较均匀 16 帧多 6.8%。三臂共享原片工具。[实验口径和复算](benchmarks/final-application.md) · [五个实测工作流](examples/APPLICATIONS.md) · [150 分钟哈佛 CS50 演示](examples/APPLICATIONS.md#complete-programming-lecture)

## 选择阅读方式

`fast` 生成单页图片及紧凑文本，`balanced` 再附上视觉字典时间轨迹，`quality` 按真实观测的未匹配覆盖收益追加一页。现有已匹配观测保持原编号。`--additions 8` 或 `--additions 16` 控制候选数量。

使用 `--profile research-repro --reference-state reference-state.json` 可运行论文采用的编码器。参考状态包含冻结 V5 基础 JPEG 和本地索引。也可通过 `--reference-checkout` 指向已配置的 V5 科研环境从原片生成状态。两个模式默认只生成宿主可读的证据包。

`--packing split` 可将每张 4×4 证据页按上下两行拆成两张 1280×400 图片，保留原格编号、时间戳和字典引用。默认整页传输；拆页是否划算取决于接口的实际回执。

时间图谱保留完整 16 帧全景页，并附一张 640×400 观测页。Atlas16 每个基础锚点的时间区间最多加一帧，Atlas64 最多加四帧。标签对应实际求取的原片时间戳。选择图谱时可以直接让宿主读图。

```sh
jointhd overview video.mp4 --profile atlas --output atlas.json
jointhd expand video.mp4 T03 --pack atlas.json --occurrence 1
jointhd expand video.mp4 G12 --pack pack.json --compare
```

## 复现公开基准

[评测说明](benchmarks/README.md#official-public-benchmarks)提供 Video-MME 等官方数据集的版本链接、独立安装方式、四臂运行命令和评分方法。纯视觉评测中，U16 与 Atlas16 共享相同的首张 JPEG。逐题回执保存模型实际输入、输出和用量，并按完整题单保留缺失原片和请求失败。GLM 正式推理接受获准的标准 API 密钥及显式费用上限。

![五款读出模型在同一 40 题上的输入节省与答对数](docs/model-input-tokens.svg)

同一 40 题、32 部视频上，Balanced 相比完整上游的输入节省为 20.6%–77.7%。右侧同时显示答对数。Codex 一行包含宿主上下文，百分比均在同一个模型内计算。[各模型实测用量、U16 对照与复算数据](docs/model-benchmarks.md)。
