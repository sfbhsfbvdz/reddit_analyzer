# Reddit Analyzer

抓取 Reddit 当天热度最高的帖子及其高赞评论，输出 Markdown，方便阅读/学习。
（翻译功能预留接口，后续可接 Claude API 生成中英对照。）

## 为什么需要注册

Reddit 已封锁未登录的公开 `.json` 接口（任意 UA 都返回 403），所以本工具走**官方只读 API**。
注册只需一次，免费，约 3 分钟。

## 准备凭据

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

python3 reddit_analyzer.py                          # 默认 r/popular，前5帖，每帖5条评论
python3 reddit_analyzer.py -r technology -p 8 -c 6  # 指定子版块/帖子数/评论数
python3 reddit_analyzer.py -r AskReddit -t week     # 按周热度
```

参数：`-r` 子版块 ｜ `-p` 帖子数 ｜ `-c` 每帖评论数 ｜ `-t` 时间范围(hour/day/week/month/year/all) ｜ `-o` 输出文件名

## 输出

默认生成 `reddit_<子版块>_<日期>.md`，含每帖标题、热度、原帖链接、正文摘要、高赞评论列表。
