#!/usr/bin/env python3
"""Reddit Analyzer — 抓取当天热度最高的帖子及其高赞评论，输出 Markdown。

数据来源：Reddit 官方只读 API（app-only OAuth）。
  公开 .json 接口已被 Reddit 边缘反爬封锁，故改走 oauth.reddit.com。

前置准备（一次性，约3分钟，免费）：
  1. 登录 https://www.reddit.com/prefs/apps ，点 "create another app..."
  2. 类型选 "script"，redirect uri 随便填 http://localhost:8080
  3. 创建后：client_id 是 app 名称下方那串字符；secret 是 "secret" 字段
  4. 设置环境变量：
       export REDDIT_CLIENT_ID=你的id
       export REDDIT_CLIENT_SECRET=你的secret

翻译：当前版本不翻译，translate() 留作扩展位，将来接 Claude API 即可生成中英对照。

用法示例：
    python3 reddit_analyzer.py                          # 默认 r/popular，前5帖，每帖前5条评论
    python3 reddit_analyzer.py -r technology -p 8 -c 6  # 指定子版块/帖子数/评论数
    python3 reddit_analyzer.py -r AskReddit -o out.md   # 指定输出文件
"""
import argparse
import os
import sys
import time
from datetime import datetime

import requests

# OAuth 鉴权后所有数据请求都走这个 host（公开 www.reddit.com/.json 已被封）
BASE = "https://oauth.reddit.com"
TOKEN_URL = "https://www.reddit.com/api/v1/access_token"
USER_AGENT = "macos:reddit-analyzer:v0.1 (by /u/learner)"

# 取到 token 后填充，附在每个请求头里
HEADERS = {"User-Agent": USER_AGENT}


def authenticate():
    """用 client_id/secret 走 app-only OAuth 拿只读 token，写入全局 HEADERS。"""
    cid = os.environ.get("REDDIT_CLIENT_ID")
    secret = os.environ.get("REDDIT_CLIENT_SECRET")
    if not cid or not secret:
        sys.exit(
            "❌ 缺少凭据：请先设置环境变量 REDDIT_CLIENT_ID 和 REDDIT_CLIENT_SECRET\n"
            "   注册入口见脚本顶部注释（https://www.reddit.com/prefs/apps）"
        )
    resp = requests.post(
        TOKEN_URL,
        auth=(cid, secret),
        data={"grant_type": "client_credentials"},
        headers={"User-Agent": USER_AGENT},
        timeout=15,
    )
    resp.raise_for_status()
    token = resp.json()["access_token"]
    HEADERS["Authorization"] = f"bearer {token}"
    print("🔑 OAuth 鉴权成功")


def fetch_json(url, params=None, retries=3):
    """带重试地拉取 Reddit JSON。失败抛异常。"""
    for attempt in range(retries):
        resp = requests.get(url, headers=HEADERS, params=params, timeout=15)
        if resp.status_code == 200:
            return resp.json()
        if resp.status_code == 429:  # 被限流，退避后重试
            wait = 2 ** attempt
            print(f"  [限流] 等待 {wait}s 重试...", file=sys.stderr)
            time.sleep(wait)
            continue
        resp.raise_for_status()
    raise RuntimeError(f"多次重试后仍失败: {url}")


def get_top_posts(subreddit, limit, time_filter="day"):
    """取某子版块当天热度最高的帖子列表。"""
    url = f"{BASE}/r/{subreddit}/top.json"
    data = fetch_json(url, params={"t": time_filter, "limit": limit})
    posts = []
    for child in data["data"]["children"]:
        d = child["data"]
        posts.append({
            "title": d.get("title", ""),
            "score": d.get("score", 0),
            "author": d.get("author", "[deleted]"),
            "num_comments": d.get("num_comments", 0),
            "permalink": d.get("permalink", ""),
            "url": d.get("url", ""),
            "selftext": d.get("selftext", "").strip(),
            "subreddit": d.get("subreddit", subreddit),
        })
    return posts


def get_top_comments(permalink, limit):
    """取某帖子下高赞评论（按 score 降序，过滤置顶机器人/已删除）。"""
    url = f"{BASE}{permalink}.json"
    data = fetch_json(url, params={"limit": 100, "sort": "top"})
    # 返回结构是 [帖子, 评论]，评论在 data[1]
    comment_listing = data[1]["data"]["children"]
    comments = []
    for child in comment_listing:
        if child.get("kind") != "t1":  # 跳过 "more" 等非评论项
            continue
        d = child["data"]
        body = (d.get("body") or "").strip()
        if not body or body in ("[deleted]", "[removed]"):
            continue
        comments.append({
            "author": d.get("author", "[deleted]"),
            "score": d.get("score", 0),
            "body": body,
        })
    comments.sort(key=lambda c: c["score"], reverse=True)
    return comments[:limit]


def translate(text):
    """扩展位：将来接 Claude API 返回中文译文。当前返回 None 表示不翻译。"""
    return None


def render_markdown(posts, subreddit, time_filter):
    """把抓到的数据渲染成 Markdown 字符串。"""
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    lines = [
        f"# Reddit 热帖摘录 · r/{subreddit}",
        "",
        f"> 时间范围：{time_filter} ｜ 生成于：{now} ｜ 数据源：Reddit 公开 JSON",
        "",
    ]
    for i, post in enumerate(posts, 1):
        lines.append(f"## {i}. {post['title']}")
        lines.append("")
        lines.append(
            f"**👍 {post['score']}** ｜ 💬 {post['num_comments']} ｜ "
            f"u/{post['author']} ｜ [原帖](https://www.reddit.com{post['permalink']})"
        )
        lines.append("")
        if post["selftext"]:
            snippet = post["selftext"]
            if len(snippet) > 500:
                snippet = snippet[:500] + " …"
            lines.append("> " + snippet.replace("\n", "\n> "))
            lines.append("")
        comments = post.get("comments", [])
        if comments:
            lines.append("**高赞评论：**")
            lines.append("")
            for c in comments:
                lines.append(f"- **(👍 {c['score']}) u/{c['author']}**: {c['body']}")
                zh = translate(c["body"])
                if zh:
                    lines.append(f"  - 🀄 {zh}")
            lines.append("")
        lines.append("---")
        lines.append("")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description="Reddit 当天热帖 + 高赞评论摘录工具")
    parser.add_argument("-r", "--subreddit", default="popular", help="子版块名（默认 popular）")
    parser.add_argument("-p", "--posts", type=int, default=5, help="抓取的帖子数（默认5）")
    parser.add_argument("-c", "--comments", type=int, default=5, help="每帖取多少条高赞评论（默认5）")
    parser.add_argument("-t", "--time", default="day",
                        choices=["hour", "day", "week", "month", "year", "all"],
                        help="热度时间范围（默认 day）")
    parser.add_argument("-o", "--output", default=None, help="输出 md 文件名（默认按日期命名）")
    args = parser.parse_args()

    authenticate()
    print(f"📡 抓取 r/{args.subreddit} 的 top {args.posts} 帖（{args.time}）...")
    posts = get_top_posts(args.subreddit, args.posts, args.time)
    print(f"✅ 拿到 {len(posts)} 个帖子，开始抓评论...")

    for i, post in enumerate(posts, 1):
        print(f"  [{i}/{len(posts)}] {post['title'][:50]}...")
        try:
            post["comments"] = get_top_comments(post["permalink"], args.comments)
        except Exception as e:
            print(f"    ⚠️ 评论抓取失败：{e}", file=sys.stderr)
            post["comments"] = []
        time.sleep(1)  # 友好限速，避免被 Reddit 限流

    md = render_markdown(posts, args.subreddit, args.time)
    out = args.output or f"reddit_{args.subreddit}_{datetime.now().strftime('%Y%m%d')}.md"
    with open(out, "w", encoding="utf-8") as f:
        f.write(md)
    print(f"\n🎉 完成！已写入 {out}（{len(posts)} 帖）")


if __name__ == "__main__":
    main()
