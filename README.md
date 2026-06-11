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
  - NotebookLM bundle
  - NotebookLM auto publish receipt / blog draft（可选）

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

如果你要启用 NotebookLM 自动发布：

```bash
pip3 install -e .[notebooklm]
playwright install chromium
```

## NotebookLM 首次登录

自动发布依赖本地 NotebookLM 登录态。首次使用前先做：

```bash
! notebooklm login
! notebooklm auth check --test --json
```

说明：
- `notebooklm-py` 是非官方库
- 首次登录是交互式
- 自动发布失败不应该影响本地 JSON / Markdown 输出

## 通用 CLI

### Reddit API

```bash
PYTHONPATH=src python3 -m content_pipeline run \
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
PYTHONPATH=src python3 -m content_pipeline run \
  --source reddit \
  --mode rss \
  --subreddit Python \
  --posts 3 \
  --comments 0 \
  --languages zh,en \
  --outputs bilingual_markdown json
```

### YouTube + NotebookLM bundle

```bash
PYTHONPATH=src python3 -m content_pipeline run \
  --source youtube \
  --url "https://www.youtube.com/watch?v=dQw4w9WgXcQ" \
  --languages zh,en \
  --outputs notebooklm_bundle json
```

### YouTube + NotebookLM auto publish

```bash
PYTHONPATH=src python3 -m content_pipeline run \
  --source youtube \
  --url "https://www.youtube.com/watch?v=dQw4w9WgXcQ" \
  --outputs notebooklm_bundle json \
  --notebooklm-publisher auto_bundle \
  --notebooklm-profile default \
  --notebooklm-title "YouTube Auto Publish" \
  --notebooklm-blog-prompt "请把这些内容整理成一篇可发布的中文博客文章"
```

### Text

```bash
PYTHONPATH=src python3 -m content_pipeline run \
  --source text \
  --text-file ./fixtures/sample.txt \
  --languages zh,en \
  --outputs bilingual_markdown json notebooklm_bundle
```

## NotebookLM publisher 模式

你现在可以选：

- `--notebooklm-publisher bundle`
  - 只生成本地 `notebooklm_bundle/`
- `--notebooklm-publisher auto`
  - 只尝试自动发布到 NotebookLM
  - 如果失败，会生成本地 publish receipt，但不会静默降级成 bundle
- `--notebooklm-publisher auto_bundle`
  - 先生成 bundle，再自动发布
  - 这是最推荐的模式

可用参数：

- `--notebooklm-storage`
- `--notebooklm-profile`
- `--notebooklm-title`
- `--notebooklm-blog-prompt`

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
  youtube_watch-v-dqw4w9wgxcq_20260611_163000/
    pipeline.json
    bilingual.md
    notebooklm_bundle/
      manifest.json
      README.md
      documents/
      assets/
    notebooklm_publish/
      result.json
      blog_youtube-auto-publish-blog-draft.md
```

## 当前默认实现说明

这套架构的核心是**pipeline 稳定 + provider 可替换**：

- Reddit API / RSS 已迁移为 provider
- Text / image / video / YouTube 已有统一入口
- bilingual 输出已打通
- NotebookLM 现在支持：
  - `bundle`
  - `auto`
  - `auto_bundle`
- translation 仍然是 placeholder translator
- image/video 仍然是 metadata-first，等待后续 OCR / transcription provider

`reddit_analyzer.py` 已退役，不再是主入口。
