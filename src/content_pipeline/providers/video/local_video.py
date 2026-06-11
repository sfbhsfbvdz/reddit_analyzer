from __future__ import annotations

from pathlib import Path

from content_pipeline.config import AppConfig
from content_pipeline.domain import AnalysisRequest, AssetRole, ContentAsset, ContentItem, Document, DocumentKind, Modality, SourceRef
from content_pipeline.pipeline.context import PipelineContext
from content_pipeline.providers.base import ExtractionProvider, IngestionProvider


class LocalVideoProvider(IngestionProvider, ExtractionProvider):
    name = "video"

    def supports(self, request: AnalysisRequest) -> bool:
        return request.source == "video"

    def fetch(self, request: AnalysisRequest, config: AppConfig, context: PipelineContext) -> list[ContentItem]:
        if not request.file_path:
            raise ValueError("video source requires --file")
        path = Path(request.file_path).expanduser().resolve()
        stat = path.stat()
        asset = ContentAsset(
            modality=Modality.VIDEO,
            role=AssetRole.PRIMARY,
            uri=str(path),
            mime_type=f"video/{path.suffix.lstrip('.').lower() or 'unknown'}",
            metadata={"size_bytes": stat.st_size},
        )
        return [
            ContentItem(
                source_ref=SourceRef(provider="video", source_type="file", external_id=path.name, canonical_url=str(path), fetch_mode="local_file"),
                title=request.title or path.stem,
                summary_text=f"Local video file: {path.name}",
                assets=[asset],
                metadata={"size_bytes": stat.st_size, "suffix": path.suffix.lower()},
            )
        ]

    def extract(self, items: list[ContentItem], request: AnalysisRequest, config: AppConfig, context: PipelineContext) -> list[Document]:
        docs: list[Document] = []
        for item in items:
            asset = item.assets[0]
            docs.append(
                Document(
                    kind=DocumentKind.METADATA,
                    language=request.primary_language(),
                    title=item.title,
                    text=(
                        f"Video asset path: {asset.uri}\n"
                        f"Mime type: {asset.mime_type}\n"
                        f"Metadata: {asset.metadata}\n"
                        "A transcription backend is not configured yet; this document preserves file metadata so future speech-to-text or frame extraction providers can be added cleanly."
                    ),
                    source_item_id=item.item_id,
                    source_asset_ids=[asset.asset_id],
                    provenance={"provider": "video", "mode": item.source_ref.fetch_mode},
                )
            )
        return docs
