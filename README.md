# Content Pipeline

一个可扩展的多模态内容处理框架，用来替代原来的 `reddit_analyzer.py` 单文件脚本。

当前支持：

- **输入 source**
  - Reddit（API / RSS）
  - YouTube URL
  - 本地文字文件 / 直接文字输入
  - 本地图片文件
  - 本地视频文件
- **输出 artifact**
  - bilingual Markdown
  - JSON
  - NotebookLM bundle（第一阶段先做 bundle/export，不直接自动发布）

## 为什么重写

原项目只有一条 Reddit-only 链路：

```text
main()
  -> api/rss 抓取
  -> 归一化 dict
  -> Markdown
  -> 写文件
```

现在改成统一 pipeline：

```text
python -m content_pipeline run
  -> CLI 解析 AnalysisRequest
  -> PipelineRunner
  -> Ingestion Provider
  -> Extraction / Transcription
  -> Generation
  -> Translation
  -> Renderer / NotebookLM Publisher
  -> output/<run-id>/...
```

## 安装

```bash
pip3 install -e .
```

如果你未来要直接接 `notebooklm-py` 做自动发布，可以额外安装：

```bash
pip3 install -e .[notebooklm]
playwright install chromium
```

## 通用 CLI

### Reddit API

```bash
python3 -m content_pipeline run \
  --source reddit \
  --mode api \
  --subreddit technology \
  --posts 3 \
  --comments 2 \
  --languages zh,en \
  --outputs bilingual_markdown json notebooklm_bundle
```

### Reddit RSS

```bash
python3 -m content_pipeline run \
  --source reddit \
  --mode rss \
  --subreddit Python \
  --posts 3 \
  --comments 0 \
  --languages zh,en \
  --outputs bilingual_markdown json
```

### YouTube

```bash
python3 -m content_pipeline run \
  --source youtube \
  --url "https://www.youtube.com/watch?v=dQw4w9WgXcQ" \
  --languages zh,en \
  --outputs notebooklm_bundle json
```

### Text

```bash
python3 -m content_pipeline run \
  --source text \
  --text-file ./fixtures/sample.txt \
  --languages zh,en \
  --outputs bilingual_markdown json notebooklm_bundle
```

### Image

```bash
python3 -m content_pipeline run \
  --source image \
  --file ./fixtures/sample.png \
  --title "Sample image" \
  --languages zh,en \
  --outputs bilingual_markdown json
```

### Video

```bash
python3 -m content_pipeline run \
  --source video \
  --file ./fixtures/sample.mp4 \
  --title "Sample video" \
  --languages zh,en \
  --outputs bilingual_markdown json notebooklm_bundle
```

## Reddit API 凭据

仅当 `--source reddit --mode api` 时需要：

```bash
export REDDIT_CLIENT_ID=你的client_id
export REDDIT_CLIENT_SECRET=你的client_secret
```

注册入口：<https://www.reddit.com/prefs/apps>

## 输出目录结构

每次运行都会生成一个独立目录：

```text
output/
  reddit_technology_20260611_103015/
    bilingual.md
    pipeline.json
    notebooklm_bundle/
      manifest.json
      README.md
      documents/
      assets/
```

## 架构目录

```text
src/content_pipeline/
  cli.py
  config.py
  domain/
  pipeline/
  providers/
  translators/
  generators/
  renderers/
  publishers/notebooklm/
  io/
```

## 当前默认实现说明

这次重写重点是**架构彻底抽象好**，不是硬绑某个单一生成后端：

- Reddit API / RSS 已迁移为 provider
- Text / image / video / YouTube 已有统一入口
- bilingual 输出已打通
- NotebookLM 第一阶段输出 bundle
- translation / transcription / 自动 NotebookLM 发布目前采用可插拔接口

默认 translator 是一个 **placeholder translator**：

- 它会保留原文并明确标记“尚未配置真实翻译后端”
- 目的是先把 pipeline、artifact、接口、数据模型彻底稳定下来
- 后续可直接替换成真实翻译服务而不改主链路

`reddit_analyzer.py` 已退役，不再是主入口。
