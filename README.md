# Reddit Analyzer

抓取 Reddit 热帖并输出 Markdown，方便阅读/学习。
当前同时支持两种模式：

- **API 模式（默认）**：走 Reddit 官方只读 API（OAuth），支持热帖分数、评论数、高赞评论
- **RSS 模式**：免凭据先抓帖子，再 best-effort 尝试通过帖子 permalink 的 public `.json` 抓评论

（翻译功能预留接口，后续可接 Claude API 生成中英对照。）

## 两种模式怎么选

| 模式 | 是否需要凭据 | 能拿到什么 | 适合场景 |
| --- | --- | --- | --- |
| API | 需要 | 帖子标题、分数、评论数、正文、高赞评论 | 做完整 Reddit 热帖分析 |
| RSS | 不需要 | 帖子标题、作者、原帖链接、正文摘要，评论会 best-effort 尝试 | 快速抓帖、免注册原型 |

> 注意：RSS 模式是 best-effort 数据源，不保证热度排序语义与官方 API 完全一致；public `.json` 评论抓取也不保证成功，可能返回 403 或空结果。需要稳定评论能力时，请使用 API 模式。

## 为什么还保留 API 模式

如果你需要：

- 更稳定的 top/day/week/month 排序
- 热度分数与评论数
- 更稳定的高赞评论抓取

就应该使用 **官方只读 API**。

## API 模式准备凭据

如果你只打算用 RSS，可以跳过这一节。

1. 登录 https://www.reddit.com/prefs/apps ，点 **create another app...**
2. 类型选 **script**；redirect uri 填 `http://localhost:8080`
3. 创建后：
   - **client_id** = app 名称正下方那串字符
   - **client_secret** = `secret` 字段
4. 设置环境变量：
   ```bash
   export REDDIT_CLIENT_ID=你的client_id
   export REDDIT_CLIENT_SECRET=你的client_secret
   ```

## 安装与运行

```bash
pip3 install -r requirements.txt

# 默认 API 模式：抓 r/popular 前 5 帖，每帖 5 条高赞评论
python3 reddit_analyzer.py

# API 模式：指定子版块 / 帖子数 / 评论数 / 时间范围
python3 reddit_analyzer.py -s api -r technology -p 8 -c 6 -t week

# RSS 模式：免凭据抓帖子，并 best-effort 尝试评论
python3 reddit_analyzer.py -s rss -r AskReddit -p 8 -c 3

# RSS 模式也支持传时间范围，但语义为 best-effort，不保证与 API 等价
python3 reddit_analyzer.py -s rss -r Python -t month -c 2

# 任意模式下都可以用 -c 0 只抓帖子不抓评论
python3 reddit_analyzer.py -s rss -r Python -c 0
```

参数：

- `-s` 数据源：`api` / `rss`
- `-r` 子版块
- `-p` 帖子数
- `-c` 每帖评论数（API 模式稳定；RSS 模式 best-effort 尝试 public `.json`；设为 `0` 可跳过）
- `-t` 时间范围：`hour/day/week/month/year/all`
- `-o` 输出文件名

## 输出

默认生成：

- `reddit_<子版块>_api_<日期>.md`
- `reddit_<子版块>_rss_<日期>.md`

这样同一天分别跑 API / RSS 时不会互相覆盖。

输出内容说明：

- **API 模式**：每帖标题、热度、评论数、原帖链接、正文摘要、高赞评论列表
- **RSS 模式**：每帖标题、作者、原帖链接、正文摘要；热度/评论数可能显示为 `N/A`；当 public `.json` 可用时会附带评论，否则跳过评论继续输出
