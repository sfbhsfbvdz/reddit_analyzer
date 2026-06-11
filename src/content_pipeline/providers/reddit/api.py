from __future__ import annotations

from content_pipeline.config import AppConfig
from content_pipeline.domain import AnalysisRequest, ContentItem, Document
from content_pipeline.pipeline.context import PipelineContext
from content_pipeline.providers.base import ExtractionProvider, IngestionProvider

from .common import BASE, authenticate, fetch_json, get_top_comments_api, items_to_documents, normalize_api_post


class RedditApiProvider(IngestionProvider, ExtractionProvider):
    name = "reddit_api"

    def supports(self, request: AnalysisRequest) -> bool:
        return request.source == "reddit" and (request.mode or "api") == "api"

    def fetch(self, request: AnalysisRequest, config: AppConfig, context: PipelineContext) -> list[ContentItem]:
        headers = authenticate()
        context.metadata["reddit_headers_mode"] = "oauth"
        url = f"{BASE}/r/{request.subreddit}/top.json"
        data = fetch_json(url, headers=headers, params={"t": request.time_filter, "limit": request.posts})
        posts = [normalize_api_post(child["data"], request.subreddit) for child in data["data"]["children"]]
        if request.comments > 0:
            for post in posts:
                try:
                    post.children = get_top_comments_api(post.source_ref.canonical_url, headers, request.comments)
                except Exception as exc:  # noqa: BLE001
                    context.add_warning(f"reddit api comments failed for {post.title[:40]}: {exc}")
        return posts

    def extract(self, items: list[ContentItem], request: AnalysisRequest, config: AppConfig, context: PipelineContext) -> list[Document]:
        return items_to_documents(items)
