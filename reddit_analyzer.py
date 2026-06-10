#!/usr/bin/env python3
"""Reddit Analyzer — 抓取 Reddit 热帖并输出 Markdown。

支持两种数据源：
  1. API 模式（默认）：走 Reddit 官方只读 API（app-only OAuth），可抓热帖 + 高赞评论
  2. RSS 模式：免凭据先抓帖子，再 best-effort 尝试通过 public `.json` 抓评论

API 模式前置准备（一次性，约 3 分钟，免费）：
  1. 登录 https://www.reddit.com/prefs/apps ，点 "create another app..."
  2. 类型选 "script"，redirect uri 可填 http://localhost:8080
  3. 创建后：client_id 是 app 名称下方那串字符；secret 是 "secret" 字段
  4. 设置环境变量：
       export REDDIT_CLIENT_ID=你的id
       export REDDIT_CLIENT_SECRET=你的secret

翻译：当前版本不翻译，translate() 留作扩展位，将来接 Claude API 即可生成中英对照。

用法示例：
    python3 reddit_analyzer.py                                    # 默认 API 模式，r/popular
    python3 reddit_analyzer.py -s api -r technology -p 8 -c 6     # API：抓热帖 + 高赞评论
    python3 reddit_analyzer.py -s rss -r AskReddit -p 8 -c 3      # RSS：免凭据抓帖子，并 best-effort 尝试评论
    python3 reddit_analyzer.py -s rss -r Python -o out.md         # 指定输出文件
"""
import argparse
import html
import os
import re
import sys
import time
import xml.etree.ElementTree as ET
from datetime import datetime
from urllib.parse import urlsplit

import requests

# OAuth 鉴权后所有稳定数据请求都走这个 host；RSS 模式会 best-effort 尝试 public permalink .json
BASE = "https://oauth.reddit.com"
RSS_BASE = "https://www.reddit.com"
TOKEN_URL = "https://www.reddit.com/api/v1/access_token"
USER_AGENT = "macos:reddit-analyzer:v0.3 (by /u/learner)"
ATOM_NS = {"atom": "http://www.w3.org/2005/Atom"}
DEFAULT_SUBREDDIT = "popular"
DEFAULT_POSTS = 5
DEFAULT_COMMENTS = 5
DEFAULT_TIME = "day"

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


def fetch_text(url, params=None, retries=3):
    """带重试地拉取文本内容（RSS/Atom）。失败抛异常。"""
    for attempt in range(retries):
        resp = requests.get(url, headers=HEADERS, params=params, timeout=15)
        if resp.status_code == 200:
            return resp.text
        if resp.status_code == 429:
            wait = 2 ** attempt
            print(f"  [限流] 等待 {wait}s 重试...", file=sys.stderr)
            time.sleep(wait)
            continue
        resp.raise_for_status()
    raise RuntimeError(f"多次重试后仍失败: {url}")


def absolute_reddit_url(path_or_url):
    """把相对 permalink 统一转成绝对 Reddit URL。"""
    if not path_or_url:
        return ""
    if path_or_url.startswith("http://") or path_or_url.startswith("https://"):
        return path_or_url
    return f"{RSS_BASE}{path_or_url}"


def normalize_api_post(d, fallback_subreddit):
    """把 API 返回的帖子数据整理成统一结构。"""
    permalink = absolute_reddit_url(d.get("permalink", ""))
    return {
        "title": d.get("title", ""),
        "score": d.get("score", 0),
        "author": d.get("author", "[deleted]"),
        "num_comments": d.get("num_comments", 0),
        "permalink": permalink,
        "url": d.get("url") or permalink,
        "selftext": d.get("selftext", "").strip(),
        "subreddit": d.get("subreddit", fallback_subreddit),
        "comments": [],
        "source": "api",
    }


def get_top_posts_api(subreddit, limit, time_filter=DEFAULT_TIME):
    """取某子版块热度最高的帖子列表（API 模式）。"""
    url = f"{BASE}/r/{subreddit}/top.json"
    data = fetch_json(url, params={"t": time_filter, "limit": limit})
    posts = []
    for child in data["data"]["children"]:
        posts.append(normalize_api_post(child["data"], subreddit))
    return posts


def parse_comment_listing(data, limit):
    """把 Reddit 帖子 JSON 里的评论列表整理成统一结构。"""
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


def get_top_comments_api(permalink, limit):
    """取某帖子下高赞评论（API 模式）。"""
    path = urlsplit(permalink).path if permalink.startswith("http") else permalink
    url = f"{BASE}{path}.json"
    data = fetch_json(url, params={"limit": 100, "sort": "top"})
    return parse_comment_listing(data, limit)


def get_top_comments_public_json(permalink, limit):
    """best-effort 用公开 permalink.json 抓评论；失败时交由调用方处理。"""
    path = urlsplit(permalink).path if permalink.startswith("http") else permalink
    url = f"{RSS_BASE}{path}.json"
    data = fetch_json(url, params={"limit": 100, "sort": "top"})
    return parse_comment_listing(data, limit)


def strip_html_text(raw_html):
    """把 RSS entry 中的 HTML 摘要压平成纯文本。"""
    text = html.unescape(re.sub(r"<[^>]+>", " ", raw_html or ""))
    text = re.sub(r"\s+", " ", text).strip()
    text = re.sub(
        r"\s*submitted by\s+/u/.*?\[comments\]\s*$",
        "",
        text,
        flags=re.IGNORECASE,
    )
    return text.strip()


def normalize_rss_entry(entry, fallback_subreddit):
    """把 RSS entry 整理成与 API 模式一致的帖子结构。"""
    title = (entry.findtext("atom:title", default="", namespaces=ATOM_NS) or "").strip()
    link_el = entry.find("atom:link", ATOM_NS)
    permalink = absolute_reddit_url(link_el.attrib.get("href", "") if link_el is not None else "")

    author_name = entry.findtext("atom:author/atom:name", default="[deleted]", namespaces=ATOM_NS)
    author = author_name[3:] if author_name.startswith("/u/") else author_name

    category = entry.find("atom:category", ATOM_NS)
    subreddit = fallback_subreddit
    if category is not None:
        label = category.attrib.get("label", "")
        term = category.attrib.get("term", "")
        subreddit = label.removeprefix("r/") or term or fallback_subreddit

    content = entry.findtext("atom:content", default="", namespaces=ATOM_NS)
    summary = entry.findtext("atom:summary", default="", namespaces=ATOM_NS)
    body = strip_html_text(content or summary)

    return {
        "title": title,
        "score": None,
        "author": author,
        "num_comments": None,
        "permalink": permalink,
        "url": permalink,
        "selftext": body,
        "subreddit": subreddit,
        "comments": [],
        "source": "rss",
    }


def get_top_posts_rss(subreddit, limit, time_filter=DEFAULT_TIME):
    """从 Reddit 的 RSS/Atom feed 里抓帖子（免凭据）。"""
    url = f"{RSS_BASE}/r/{subreddit}/top/.rss"
    xml_text = fetch_text(url, params={"t": time_filter})
    root = ET.fromstring(xml_text)
    entries = root.findall("atom:entry", ATOM_NS)
    return [normalize_rss_entry(entry, subreddit) for entry in entries[:limit]]


def translate(text):
    """扩展位：将来接 Claude API 返回中文译文。当前返回 None 表示不翻译。"""
    return None


def fmt_metric(value):
    """把缺失指标显示成 N/A，避免误导成真实的 0。"""
    return "N/A" if value is None else str(value)


def render_markdown(posts, subreddit, time_filter, source):
    """把抓到的数据渲染成 Markdown 字符串。"""
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    source_label = {
        "api": "Reddit 官方 API（OAuth）",
        "rss": "Reddit RSS + public .json（best-effort）",
    }[source]
    lines = [
        f"# Reddit 热帖摘录 · r/{subreddit}",
        "",
        f"> 时间范围：{time_filter} ｜ 生成于：{now} ｜ 数据源：{source_label}",
        "",
    ]
    if source == "rss":
        lines.extend([
            "> 说明：RSS 模式免凭据发现帖子，并会 best-effort 尝试通过 public `.json` 获取评论；若 403/失败会跳过评论继续输出。热度分数/评论数仍可能缺失，API 仍是更可靠方案。",
            "",
        ])
    for i, post in enumerate(posts, 1):
        lines.append(f"## {i}. {post['title']}")
        lines.append("")
        lines.append(
            f"**👍 {fmt_metric(post['score'])}** ｜ "
            f"💬 {fmt_metric(post['num_comments'])} ｜ "
            f"u/{post['author']} ｜ [原帖]({post['permalink']})"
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
                lines.append(f"- **(👍 {fmt_metric(c['score'])}) u/{c['author']}**: {c['body']}")
                zh = translate(c["body"])
                if zh:
                    lines.append(f"  - 🀄 {zh}")
            lines.append("")
        lines.append("---")
        lines.append("")
    return "\n".join(lines)


def enrich_comments(posts, limit, fetcher, label, sleep_seconds=1):
    """逐帖抓评论；失败时保留帖子并记录 warning。"""
    if limit <= 0:
        print(f"ℹ️ [{label}] 已设置 -c 0，跳过评论抓取。", file=sys.stderr)
        return
    print(f"✅ [{label}] 拿到 {len(posts)} 个帖子，开始抓评论...")
    for i, post in enumerate(posts, 1):
        print(f"  [{i}/{len(posts)}] {post['title'][:50]}...")
        try:
            post["comments"] = fetcher(post["permalink"], limit)
            print(f"    ↳ 拿到 {len(post['comments'])} 条评论")
        except Exception as e:
            print(f"    ⚠️ 评论抓取失败：{e}", file=sys.stderr)
            post["comments"] = []
        time.sleep(sleep_seconds)


def main():
    parser = argparse.ArgumentParser(description="Reddit 热帖摘录工具（支持 API / RSS）")
    parser.add_argument(
        "-s",
        "--source",
        default="api",
        choices=["api", "rss"],
        help="数据源：api=官方 OAuth 接口，rss=免凭据 RSS（默认 api）",
    )
    parser.add_argument(
        "-r",
        "--subreddit",
        default=DEFAULT_SUBREDDIT,
        help=f"子版块名（默认 {DEFAULT_SUBREDDIT}）",
    )
    parser.add_argument("-p", "--posts", type=int, default=DEFAULT_POSTS, help=f"抓取的帖子数（默认{DEFAULT_POSTS}）")
    parser.add_argument(
        "-c",
        "--comments",
        type=int,
        default=DEFAULT_COMMENTS,
        help=f"每帖取多少条高赞评论（默认{DEFAULT_COMMENTS}；API 稳定，RSS 走 public .json best-effort；设为 0 可跳过）",
    )
    parser.add_argument(
        "-t",
        "--time",
        default=DEFAULT_TIME,
        choices=["hour", "day", "week", "month", "year", "all"],
        help=f"热度时间范围（默认 {DEFAULT_TIME}）",
    )
    parser.add_argument("-o", "--output", default=None, help="输出 md 文件名（默认按日期+source 命名）")
    args = parser.parse_args()

    if args.source == "api":
        authenticate()
        print(f"📡 [API] 抓取 r/{args.subreddit} 的 top {args.posts} 帖（{args.time}）...")
        posts = get_top_posts_api(args.subreddit, args.posts, args.time)
        enrich_comments(posts, args.comments, get_top_comments_api, "API")
    else:
        print(f"📡 [RSS] 抓取 r/{args.subreddit} 的 top feed（{args.time}，best-effort）...")
        print("ℹ️ RSS 模式先抓帖子，再尝试用每帖 permalink + .json 抓评论；若 403/失败会跳过。", file=sys.stderr)
        if args.time != DEFAULT_TIME:
            print("ℹ️ RSS 通过 /top/.rss?t=... 获取结果，排序语义不保证与 API 完全一致。", file=sys.stderr)
        posts = get_top_posts_rss(args.subreddit, args.posts, args.time)
        enrich_comments(posts, args.comments, get_top_comments_public_json, "RSS/public-json")

    md = render_markdown(posts, args.subreddit, args.time, args.source)
    out = args.output or f"reddit_{args.subreddit}_{args.source}_{datetime.now().strftime('%Y%m%d')}.md"
    with open(out, "w", encoding="utf-8") as f:
        f.write(md)
    print(f"\n🎉 完成！已写入 {out}（{len(posts)} 帖，source={args.source}）")


if __name__ == "__main__":
    main()
