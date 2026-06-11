from __future__ import annotations

import abc

from content_pipeline.config import AppConfig
from content_pipeline.domain import AnalysisRequest, ContentItem, Document
from content_pipeline.pipeline.context import PipelineContext


class IngestionProvider(abc.ABC):
    @property
    @abc.abstractmethod
    def name(self) -> str:
        raise NotImplementedError

    @abc.abstractmethod
    def supports(self, request: AnalysisRequest) -> bool:
        raise NotImplementedError

    @abc.abstractmethod
    def fetch(self, request: AnalysisRequest, config: AppConfig, context: PipelineContext) -> list[ContentItem]:
        raise NotImplementedError


class ExtractionProvider(abc.ABC):
    @property
    @abc.abstractmethod
    def name(self) -> str:
        raise NotImplementedError

    @abc.abstractmethod
    def supports(self, request: AnalysisRequest) -> bool:
        raise NotImplementedError

    @abc.abstractmethod
    def extract(
        self,
        items: list[ContentItem],
        request: AnalysisRequest,
        config: AppConfig,
        context: PipelineContext,
    ) -> list[Document]:
        raise NotImplementedError
