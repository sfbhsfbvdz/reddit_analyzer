from __future__ import annotations

from content_pipeline.config import AppConfig
from content_pipeline.domain import AnalysisRequest, Document, DocumentKind
from content_pipeline.pipeline.context import PipelineContext

from .base import TranslationProvider

_NOTICES = {
    "zh": "[提示] 当前未配置真实翻译后端，以下内容先保留原文，后续可替换为真实翻译结果。",
    "en": "[Note] No live translation backend is configured yet, so the original text is preserved for now.",
}


class PlaceholderTranslationProvider(TranslationProvider):
    name = "placeholder"

    def translate(
        self,
        documents: list[Document],
        target_languages: list[str],
        request: AnalysisRequest,
        config: AppConfig,
        context: PipelineContext,
    ) -> list[Document]:
        translated: list[Document] = []
        for document in documents:
            for language in target_languages:
                if language == document.language:
                    continue
                translated.append(
                    Document(
                        kind=DocumentKind.TRANSLATION,
                        language=language,
                        title=f"{document.title} [{language}]",
                        text=f"{_NOTICES.get(language, _NOTICES['en'])}\n\n{document.text}",
                        source_item_id=document.source_item_id,
                        source_asset_ids=list(document.source_asset_ids),
                        provenance={**document.provenance, "translated_from": document.language},
                        metadata={**document.metadata, "translation_status": "placeholder"},
                    )
                )
        if translated:
            context.add_warning("Using placeholder translator; original text is preserved in translated artifacts.")
        return translated
