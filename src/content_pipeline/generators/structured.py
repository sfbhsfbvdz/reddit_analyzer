from __future__ import annotations

from content_pipeline.config import AppConfig
from content_pipeline.domain import AnalysisRequest, ContentItem, Document, DocumentKind
from content_pipeline.pipeline.context import PipelineContext

from .base import GenerationProvider

LABELS = {
    "zh": {
        "overview": "输入概览",
        "highlights": "重点内容",
        "assets": "素材与介质",
        "next_steps": "后续接入建议",
        "title_prefix": "内容管道分析",
    },
    "en": {
        "overview": "Input overview",
        "highlights": "Key content",
        "assets": "Assets and modalities",
        "next_steps": "Recommended next steps",
        "title_prefix": "Content pipeline analysis",
    },
}


class StructuredSummaryGenerator(GenerationProvider):
    name = "structured"

    def generate(
        self,
        items: list[ContentItem],
        documents: list[Document],
        request: AnalysisRequest,
        config: AppConfig,
        context: PipelineContext,
    ) -> list[Document]:
        language = request.primary_language()
        labels = LABELS.get(language, LABELS["en"])
        title = request.title or f"{labels['title_prefix']} · {request.display_name()}"
        lines: list[str] = [f"# {title}", "", f"## {labels['overview']}", ""]
        lines.append(f"- source: {request.source}")
        if request.mode:
            lines.append(f"- mode: {request.mode}")
        lines.append(f"- items: {len(items)}")
        lines.append(f"- documents: {len(documents)}")
        lines.append("")
        lines.append(f"## {labels['highlights']}")
        lines.append("")
        for index, item in enumerate(items, 1):
            lines.append(f"### {index}. {item.title}")
            if item.author:
                lines.append(f"- author: {item.author}")
            if item.source_ref.canonical_url:
                lines.append(f"- source_url: {item.source_ref.canonical_url}")
            if item.metrics:
                lines.append(f"- metrics: {item.metrics}")
            snippet = item.body_text or item.summary_text
            if snippet:
                lines.append(f"- snippet: {snippet[:500]}")
            if item.children:
                lines.append(f"- child_items: {len(item.children)}")
            lines.append("")
        lines.append(f"## {labels['assets']}")
        lines.append("")
        for item in items:
            for asset in item.assets:
                lines.append(f"- {item.title}: modality={asset.modality.value}, role={asset.role.value}, uri={asset.uri}, metadata={asset.metadata}")
        lines.append("")
        lines.append(f"## {labels['next_steps']}")
        lines.append("")
        lines.append("- Replace the placeholder translator with a real translation backend to produce true zh/en parallel content.")
        lines.append("- Add OCR / transcription providers to enrich image and video sources without changing the pipeline contract.")
        lines.append("- Keep NotebookLM as an optional publisher so source ingestion and article generation stay provider-agnostic.")
        return [
            Document(
                kind=DocumentKind.ANALYSIS,
                language=language,
                title=title,
                text="\n".join(lines).strip() + "\n",
                provenance={"generator": self.name, "source": request.source, "mode": request.mode},
                metadata={"item_count": len(items)},
            )
        ]
