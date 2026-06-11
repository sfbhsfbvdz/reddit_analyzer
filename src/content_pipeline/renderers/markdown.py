from __future__ import annotations

from content_pipeline.domain import OutputArtifact, OutputType
from content_pipeline.io.artifact_store import ArtifactStore
from content_pipeline.pipeline.context import PipelineContext

from .base import Renderer


class MarkdownRenderer(Renderer):
    name = "markdown"

    def render(self, context: PipelineContext, store: ArtifactStore) -> list[OutputArtifact]:
        document = context.generated_documents[0]
        path = store.save_text(context.run_dir, "summary.md", document.text)
        return [
            OutputArtifact(
                artifact_type=OutputType.MARKDOWN,
                path=str(path),
                format="markdown",
                language=document.language,
                metadata={"document_id": document.document_id},
            )
        ]
