from __future__ import annotations

import html
import os
import re
import time
import xml.etree.ElementTree as ET
from urllib.parse import urlsplit

import requests

from content_pipeline.domain import AssetRole, ContentAsset, ContentItem, Document, DocumentKind, Modality, SourceRef

BASE = "https://oauth.reddit.com"
RSS_BASE = "https://www.reddit.com"
TOKEN_URL = "https://www.reddit.com/api/v1/access_token"
USER_AGENT = "content-pipeline:v0.1 (reddit provider)"
ATOM_NS = {"atom": "http://www.w3.org/2005/Atom"}


def authenticate() -> dict[str, str]:
    client_id = os.environ.get("REDDIT_CLIENT_ID")
    client_secret = os.environ.get("REDDIT_CLIENT_SECRET")
    if not client_id or not client_secret:
        raise RuntimeError("Missing REDDIT_CLIENT_ID / REDDIT_CLIENT_SECRET for reddit api mode")
    response = requests.post(
        TOKEN_URL,
        auth=(client_id, client_secret),
        data={"grant_type": "client_credentials"},
        headers={"User-Agent": USER_AGENT},
        timeout=15,
    )
    response.raise_for_status()
    token = response.json()["access_token"]
    return {"User-Agent": USER_AGENT, "Authorization": f"bearer {token}"}


def fetch_json(url: str, headers: dict[str, str], params: dict = None, retries: int = 3):
    for attempt in range(retries):
        response = requests.get(url, headers=headers, params=params, timeout=15)
        if response.status_code == 200:
            return response.json()
        if response.status_code == 429:
            time.sleep(2 ** attempt)
            continue
        response.raise_for_status()
    raise RuntimeError(f"Failed after retries: {url}")


def fetch_text(url: str, headers: dict[str, str], params: dict = None, retries: int = 3) -> str:
    for attempt in range(retries):
        response = requests.get(url, headers=headers, params=params, timeout=15)
        if response.status_code == 200:
            return response.text
        if response.status_code == 429:
            time.sleep(2 ** attempt)
            continue
        response.raise_for_status()
    raise RuntimeError(f"Failed after retries: {url}")


def absolute_reddit_url(path_or_url: str) -> str:
    if not path_or_url:
        return ""
    if path_or_url.startswith("http://") or path_or_url.startswith("https://"):
        return path_or_url
    return f"{RSS_BASE}{path_or_url}"


def strip_html_text(raw_html: str) -> str:
    text = html.unescape(re.sub(r"<[^>]+>", " ", raw_html or ""))
    text = re.sub(r"\s+", " ", text).strip()
    text = re.sub(r"\s*submitted by\s+/u/.*?\[comments\]\s*$", "", text, flags=re.IGNORECASE)
    return text.strip()


def normalize_api_post(payload: dict, fallback_subreddit: str) -> ContentItem:
    permalink = absolute_reddit_url(payload.get("permalink", ""))
    assets = [
        ContentAsset(
            modality=Modality.TEXT,
            role=AssetRole.PRIMARY,
            uri=permalink,
            mime_type="text/plain",
            metadata={"url": payload.get("url", permalink)},
        )
    ]
    source_ref = SourceRef(
        provider="reddit",
        source_type="subreddit_post",
        external_id=payload.get("name", ""),
        canonical_url=permalink,
        fetch_mode="api",
        params={"subreddit": payload.get("subreddit", fallback_subreddit)},
    )
    return ContentItem(
        source_ref=source_ref,
        title=payload.get("title", ""),
        author=payload.get("author", "[deleted]"),
        body_text=(payload.get("selftext") or "").strip(),
        metrics={
            "score": payload.get("score", 0),
            "num_comments": payload.get("num_comments", 0),
            "url": payload.get("url", permalink),
        },
        assets=assets,
        metadata={"subreddit": payload.get("subreddit", fallback_subreddit), "source": "api"},
    )


def normalize_rss_entry(entry: ET.Element, fallback_subreddit: str) -> ContentItem:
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
    source_ref = SourceRef(
        provider="reddit",
        source_type="subreddit_post",
        external_id=permalink,
        canonical_url=permalink,
        fetch_mode="rss",
        params={"subreddit": subreddit},
    )
    return ContentItem(
        source_ref=source_ref,
        title=title,
        author=author,
        body_text=body,
        summary_text=body[:280],
        metrics={"score": None, "num_comments": None, "url": permalink},
        assets=[ContentAsset(modality=Modality.TEXT, role=AssetRole.PRIMARY, uri=permalink, mime_type="text/plain")],
        metadata={"subreddit": subreddit, "source": "rss"},
    )


def parse_comment_listing(data: list, limit: int) -> list[ContentItem]:
    comment_listing = data[1]["data"]["children"]
    comments: list[ContentItem] = []
    for child in comment_listing:
        if child.get("kind") != "t1":
            continue
        payload = child["data"]
        body = (payload.get("body") or "").strip()
        if not body or body in {"[deleted]", "[removed]"}:
            continue
        source_ref = SourceRef(
            provider="reddit",
            source_type="comment",
            external_id=payload.get("name", ""),
            canonical_url=absolute_reddit_url(payload.get("permalink", "")),
            fetch_mode="comment",
            params={},
        )
        comments.append(
            ContentItem(
                source_ref=source_ref,
                title=body[:80],
                author=payload.get("author", "[deleted]"),
                body_text=body,
                metrics={"score": payload.get("score", 0)},
                metadata={"kind": "comment"},
            )
        )
    comments.sort(key=lambda item: item.metrics.get("score", 0), reverse=True)
    return comments[:limit]


def get_top_comments_api(permalink: str, headers: dict[str, str], limit: int) -> list[ContentItem]:
    path = urlsplit(permalink).path if permalink.startswith("http") else permalink
    url = f"{BASE}{path}.json"
    data = fetch_json(url, headers=headers, params={"limit": 100, "sort": "top"})
    return parse_comment_listing(data, limit)


def get_top_comments_public_json(permalink: str, headers: dict[str, str], limit: int) -> list[ContentItem]:
    path = urlsplit(permalink).path if permalink.startswith("http") else permalink
    url = f"{RSS_BASE}{path}.json"
    data = fetch_json(url, headers=headers, params={"limit": 100, "sort": "top"})
    return parse_comment_listing(data, limit)


def items_to_documents(items: list[ContentItem]) -> list[Document]:
    documents: list[Document] = []
    for item in items:
        comments_block = "\n".join(
            f"- u/{comment.author} (score={comment.metrics.get('score', 0)}): {comment.body_text}"
            for comment in item.children
        )
        text = "\n".join(
            part
            for part in [
                f"Title: {item.title}",
                f"Author: {item.author}",
                f"URL: {item.source_ref.canonical_url}",
                f"Metrics: {item.metrics}",
                f"Body:\n{item.body_text}" if item.body_text else "",
                f"Top comments:\n{comments_block}" if comments_block else "",
            ]
            if part
        )
        asset_ids = [asset.asset_id for asset in item.assets]
        documents.append(
            Document(
                kind=DocumentKind.SOURCE_TEXT,
                language="source",
                title=item.title,
                text=text,
                source_item_id=item.item_id,
                source_asset_ids=asset_ids,
                provenance={"provider": "reddit", "mode": item.source_ref.fetch_mode, "url": item.source_ref.canonical_url},
                metadata={"subreddit": item.metadata.get("subreddit", "")},
            )
        )
    return documents
