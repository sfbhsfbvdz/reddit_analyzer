from __future__ import annotations

import xml.etree.ElementTree as ET

from content_pipeline.config import AppConfig
from content_pipeline.domain import AnalysisRequest, ContentItem, Document
from content_pipeline.pipeline.context import PipelineContext
from content_pipeline.providers.base import ExtractionProvider, IngestionProvider

from .common import ATOM_NS, RSS_BASE, USER_AGENT, fetch_text, get_top_comments_public_json, items_to_documents, normalize_rss_entry


class RedditRssProvider(IngestionProvider, ExtractionProvider):
    name = "reddit_rss"

    def supports(self, request: AnalysisRequest) -> bool:
        return request.source == "reddit" and request.mode == "rss"

    def fetch(self, request: AnalysisRequest, config: AppConfig, context: PipelineContext) -> list[ContentItem]:
        headers = {"User-Agent": USER_AGENT}
        url = f"{RSS_BASE}/r/{request.subreddit}/top/.rss"
        xml_text = fetch_text(url, headers=headers, params={"t": request.time_filter})
        root = ET.fromstring(xml_text)
        entries = root.findall("atom:entry", ATOM_NS)
        posts = [normalize_rss_entry(entry, request.subreddit) for entry in entries[: request.posts]]
        if request.comments > 0:
            for post in posts:
                try:
                    post.children = get_top_comments_public_json(post.source_ref.canonical_url, headers, request.comments)
                except Exception as exc:  # noqa: BLE001
                    context.add_warning(f"reddit rss comments failed for {post.title[:40]}: {exc}")
        return posts

    def extract(self, items: list[ContentItem], request: AnalysisRequest, config: AppConfig, context: PipelineContext) -> list[Document]:
        return items_to_documents(items)
