# Video Revisit · 让视觉 Agent 可以回看长视频

用现有视觉 Agent 浏览、搜索和比较视频，在需要时打开原分辨率画面。已实测 **150.3 分钟**的完整编程课程，可以定位 `printf` 手册，也能回到 **1:52:43** 核对 `meow(3)`。

[English](README.md) · [五个实测示例](examples/launch-demos.md) · [多模型结果](docs/model-benchmarks.md) · [Skill](skills/video-revisit/SKILL.md)

![全景图、时间图谱与原片回看](docs/flow.svg)

## 快速开始

使用 Python 3.10 或更新版本。下载并安装 [v1.0.0 发布页](https://github.com/fuxiaoji/video-revisit-skill/releases/tag/v1.0.0)里的 wheel，或在已检出的源码目录执行 `python -m pip install .`。

```sh
python -m pip install ./jointhd_video-1.0.0-py3-none-any.whl
jointhd overview lecture.mp4 --profile atlas16 --output atlas.json
jointhd expand lecture.mp4 T01 --pack atlas.json --occurrence 1 --output original.json
```

使用证据包中实际存在的 `T` 编号。让视觉宿主打开 JSON 里 `images` 指向的图片，再读证据文本。CLI 的宿主模式不发起额外模型请求，图片仍由你选择的宿主处理。

在 Codex 中，将 `skills/video-revisit` 复制到技能目录，通常为 `~/.codex/skills/`，在对话调用 `$video-revisit`。wheel 也会在 `<环境>/share/jointhd/skills/video-revisit` 安装相同的 Skill。其他宿主可直接使用 CLI 和 [SKILL.md](skills/video-revisit/SKILL.md)。

## 为什么值得用

少量全景图适合初读，但短事件可能落在两帧之间。Video Revisit 保留可读的 16 帧全景，用第二张紧凑图谱补充其他时刻。遇到小字、界面细节或跨时比较时，Agent 可以沿图格编号回到原片。

## 根据任务选择入口

- 用 `summarize` 阅读全片，用 `lecture-notes` 生成带时间的课程笔记。
- 用 `find-evidence` 查找提及的内容，也可通过 `--notes` 提供已有字幕。
- 用 `inspect` 查看原片时间窗，用 `expand` 跟进已有图格编号。
- 用 `study --state study.json` 继续追问、比较两处真实画面或回读一段视频。

## 三个实测示例

- **两小时课程**。用已有字幕找到 `printf`，再打开 `meow(3)` 的真实原片。[课程示例](examples/launch-demos.md#a-study-a-150-minute-course)
- **操作顺序**。MiniMax 从 34 分钟咖啡视频中恢复四种饮品的演示顺序。[技术操作](examples/launch-demos.md#b-find-the-order-of-a-technical-operation)
- **GPT 宿主跨时对比**。Sol 区分两组字符串数组与一个 `person` 结构体数组。[GPT 示例](examples/launch-demos.md#c-compare-video-moments-in-a-gpt-host)

## 实测成本与支持的模型

教学六轮阅读在三种主要读出器上，累计输入较上游多帧流程减少 **48.7%–50.0%**，每种读出器最多有 20 部视频完成配对。Video-MME Long 的 525 道配对题中，GLM‑5.3‑Flash 使用 Atlas16 答对 343 题，Uniform‑32 答对 332 题，费率折算费用低 **32.5%**。不同读出器的正确率与输入取舍见[多模型结果](docs/model-benchmarks.md)。

![三个模型在同一 514 道题上的实测输入](docs/matched-reader-input.svg)

这 514 道共同题上，Atlas16 的输入比 U32 少 **29.8%–34.5%**。独立的 HERBench 时间证据核对中，Atlas16 少传 **25.9% JPEG 字节**，总命中数是 U32 的 **92.6%**。两者共同命中 918 项，占 U32 命中的 **84.1%**。[证据命中定义及明细](docs/model-benchmarks.md#what-the-atlas-observes)

GPT‑6 Luna、GPT‑6.1 Terra 和 GPT‑6.2 Sol 已通过 Codex 视觉宿主实测。也可以给 CLI 配置获准的 GLM、DeepSeek、MiniMax 或 OpenAI 兼容 API 并显式使用 `--answer`。同一视频续读时，保持视频、字幕和采样参数一致以复用索引。

## 复现与许可

[公开基准指南](benchmarks/README.md)包含协议和复算入口，[研究配置](docs/research-repro.md)说明独立的历史工作点。引用软件时可使用仓库和 `v1.0.0` 版本号。代码采用 [MIT 许可证](LICENSE)。演示视频和字幕沿用各自的来源条款，请使用有权限的原始文件。
