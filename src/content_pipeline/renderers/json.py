from __future__ import annotations

from content_pipeline.domain import OutputArtifact, OutputType
from content_pipeline.io.artifact_store import ArtifactStore
from content_pipeline.pipeline.context import PipelineContext

from .base import Renderer


class JsonRenderer(Renderer):
    name = "json"

    def render(self, context: PipelineContext, store: ArtifactStore) -> list[OutputArtifact]:
        path = store.save_json(context.run_dir, "pipeline.json", context.to_dict())
        return [
            OutputArtifact(
                artifact_type=OutputType.JSON,
                path=str(path),
                format="json",
                language="multi",
                metadata={"items": len(context.items), "documents": len(context.all_documents())},
            )
        ]
