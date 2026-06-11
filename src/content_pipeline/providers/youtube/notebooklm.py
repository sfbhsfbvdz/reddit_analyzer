from __future__ import annotations

from content_pipeline.config import AppConfig
from content_pipeline.domain import AnalysisRequest, AssetRole, ContentAsset, ContentItem, Document, DocumentKind, Modality, SourceRef
from content_pipeline.pipeline.context import PipelineContext
from content_pipeline.providers.base import ExtractionProvider, IngestionProvider


class YouTubeNotebookLMProvider(IngestionProvider, ExtractionProvider):
    name = "youtube"

    def supports(self, request: AnalysisRequest) -> bool:
        return request.source == "youtube"

    def fetch(self, request: AnalysisRequest, config: AppConfig, context: PipelineContext) -> list[ContentItem]:
        if not request.url:
            raise ValueError("youtube source requires --url")
        source_ref = SourceRef(provider="youtube", source_type="video_url", external_id=request.url, canonical_url=request.url, fetch_mode="url")
        asset = ContentAsset(modality=Modality.VIDEO, role=AssetRole.PRIMARY, uri=request.url, mime_type="video/youtube", metadata={"notebooklm_ready": True})
        return [
            ContentItem(
                source_ref=source_ref,
                title=request.title or "youtube-video",
                summary_text="YouTube source registered for downstream NotebookLM bundle generation.",
                assets=[asset],
                metadata={"url": request.url, "bundle_strategy": "notebooklm-ready"},
            )
        ]

    def extract(self, items: list[ContentItem], request: AnalysisRequest, config: AppConfig, context: PipelineContext) -> list[Document]:
        documents: list[Document] = []
        for item in items:
            documents.append(
                Document(
                    kind=DocumentKind.NOTEBOOKLM_NOTE,
                    language=request.primary_language(),
                    title=item.title,
                    text=(
                        f"YouTube URL: {item.source_ref.canonical_url}\n"
                        "This source is prepared for NotebookLM bundle export. "
                        "The first phase intentionally keeps NotebookLM as an optional publisher instead of a hard dependency in the main pipeline."
                    ),
                    source_item_id=item.item_id,
                    source_asset_ids=[asset.asset_id for asset in item.assets],
                    provenance={"provider": "youtube", "mode": item.source_ref.fetch_mode},
                )
            )
        return documents
