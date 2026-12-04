# JointHD 长视频理解

用一张视觉证据页和简短时间轨迹了解长视频，再按时间读取原始分辨率画面。

```sh
python -m pip install .
jointhd index video.mp4
jointhd overview video.mp4
jointhd summarize video.mp4
jointhd ask video.mp4 "整个演示的结果是什么？"
jointhd inspect video.mp4 --start 360 --end 370
```

默认由本地工具生成证据包，宿主 Agent 读取 `images` 和 `text`，并据此回答。需要独立调用多模态 API 时，按英文说明配置接口后添加 `--answer`。`--notes` 可接已有 SRT 或带时间戳的 OCR/ASR JSON。安装 OCR 扩展后可通过 `--ocr` 本地识字。

保持缓存和输入选项一致可复用索引。字典编号只代表与参考画面相似的真实采样，`?` 表示未知。引用原片时以解码出的实际时间为准。对局部文字或短暂事件，可用 `inspect` 打开原分辨率 PNG 核验。

冻结科研版本在 14 部视频的 42 道题上与匹配上游各答对 26 题。DeepSeek Flash 输入 token 减少 69.8%，该实验统一费率费用减少 65.2%。[实验范围](benchmarks/README.md) · [英文安装/API 说明](README.md)
