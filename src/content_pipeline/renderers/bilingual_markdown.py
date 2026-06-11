from __future__ import annotations

from content_pipeline.domain import OutputArtifact, OutputType
from content_pipeline.io.artifact_store import ArtifactStore
from content_pipeline.pipeline.context import PipelineContext

from .base import Renderer

LANGUAGE_TITLES = {
    "zh": "中文版",
    "en": "English Version",
}


class BilingualMarkdownRenderer(Renderer):
    name = "bilingual_markdown"

    def render(self, context: PipelineContext, store: ArtifactStore) -> list[OutputArtifact]:
        generated = {doc.language: doc for doc in context.generated_documents}
        translated = {doc.language: doc for doc in context.translated_documents}
        sections = [
            f"# Bilingual Output · {context.request.display_name()}",
            "",
            f"> source={context.request.source} | mode={context.request.mode or 'n/a'} | outputs={','.join(context.request.normalized_outputs())}",
            "",
            "## Input items",
            "",
        ]
        for index, item in enumerate(context.items, 1):
            sections.append(f"### {index}. {item.title}")
            if item.author:
                sections.append(f"- author: {item.author}")
            if item.source_ref.canonical_url:
                sections.append(f"- url: {item.source_ref.canonical_url}")
            if item.metrics:
                sections.append(f"- metrics: {item.metrics}")
            snippet = item.body_text or item.summary_text
            if snippet:
                sections.append(f"> {snippet[:320].replace(chr(10), chr(10) + '> ')}")
            sections.append("")
        for language in context.request.normalized_languages():
            document = generated.get(language) or translated.get(language)
            if not document:
                continue
            sections.append(f"## {LANGUAGE_TITLES.get(language, language)} ({language})")
            sections.append("")
            sections.append(document.text.strip())
            sections.append("")
        path = store.save_text(context.run_dir, "bilingual.md", "\n".join(sections).strip() + "\n")
        return [
            OutputArtifact(
                artifact_type=OutputType.BILINGUAL_MARKDOWN,
                path=str(path),
                format="markdown",
                language="multi",
                metadata={"languages": context.request.normalized_languages()},
            )
        ]
