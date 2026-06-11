from __future__ import annotations

import abc

from content_pipeline.domain import OutputArtifact
from content_pipeline.io.artifact_store import ArtifactStore
from content_pipeline.pipeline.context import PipelineContext


class Renderer(abc.ABC):
    @property
    @abc.abstractmethod
    def name(self) -> str:
        raise NotImplementedError

    @abc.abstractmethod
    def render(self, context: PipelineContext, store: ArtifactStore) -> list[OutputArtifact]:
        raise NotImplementedError
