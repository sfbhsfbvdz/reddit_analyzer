from __future__ import annotations

from pathlib import Path

from content_pipeline.config import AppConfig
from content_pipeline.domain import AnalysisRequest, AssetRole, ContentAsset, ContentItem, Document, DocumentKind, Modality, SourceRef
from content_pipeline.pipeline.context import PipelineContext
from content_pipeline.providers.base import ExtractionProvider, IngestionProvider


class LocalTextProvider(IngestionProvider, ExtractionProvider):
    name = "text"

    def supports(self, request: AnalysisRequest) -> bool:
        return request.source == "text"

    def fetch(self, request: AnalysisRequest, config: AppConfig, context: PipelineContext) -> list[ContentItem]:
        if request.text_file:
            path = Path(request.text_file).expanduser().resolve()
            text = path.read_text(encoding="utf-8")
            asset = ContentAsset(modality=Modality.TEXT, role=AssetRole.PRIMARY, uri=str(path), mime_type="text/plain")
            source_ref = SourceRef(provider="text", source_type="file", external_id=path.name, canonical_url=str(path), fetch_mode="local_file")
            title = request.title or path.stem
        elif request.text:
            text = request.text
            asset = ContentAsset(modality=Modality.TEXT, role=AssetRole.PRIMARY, uri="inline:text", mime_type="text/plain")
            source_ref = SourceRef(provider="text", source_type="inline", external_id="inline-text", canonical_url="inline:text", fetch_mode="inline")
            title = request.title or "inline-text"
        else:
            raise ValueError("text source requires --text or --text-file")
        return [ContentItem(source_ref=source_ref, title=title, body_text=text, summary_text=text[:280], assets=[asset])]

    def extract(self, items: list[ContentItem], request: AnalysisRequest, config: AppConfig, context: PipelineContext) -> list[Document]:
        documents: list[Document] = []
        for item in items:
            documents.append(
                Document(
                    kind=DocumentKind.SOURCE_TEXT,
                    language=request.primary_language(),
                    title=item.title,
                    text=item.body_text,
                    source_item_id=item.item_id,
                    source_asset_ids=[asset.asset_id for asset in item.assets],
                    provenance={"provider": "text", "mode": item.source_ref.fetch_mode},
                )
            )
        return documents
