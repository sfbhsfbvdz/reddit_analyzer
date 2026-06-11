from __future__ import annotations

import abc

from content_pipeline.config import AppConfig
from content_pipeline.domain import AnalysisRequest, ContentItem, Document
from content_pipeline.pipeline.context import PipelineContext


class GenerationProvider(abc.ABC):
    @property
    @abc.abstractmethod
    def name(self) -> str:
        raise NotImplementedError

    @abc.abstractmethod
    def generate(
        self,
        items: list[ContentItem],
        documents: list[Document],
        request: AnalysisRequest,
        config: AppConfig,
        context: PipelineContext,
    ) -> list[Document]:
        raise NotImplementedError
