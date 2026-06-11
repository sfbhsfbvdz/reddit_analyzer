from __future__ import annotations

import abc

from content_pipeline.config import AppConfig
from content_pipeline.domain import AnalysisRequest, Document
from content_pipeline.pipeline.context import PipelineContext


class TranslationProvider(abc.ABC):
    @property
    @abc.abstractmethod
    def name(self) -> str:
        raise NotImplementedError

    @abc.abstractmethod
    def translate(
        self,
        documents: list[Document],
        target_languages: list[str],
        request: AnalysisRequest,
        config: AppConfig,
        context: PipelineContext,
    ) -> list[Document]:
        raise NotImplementedError
