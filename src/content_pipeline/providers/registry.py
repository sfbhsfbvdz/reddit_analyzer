from __future__ import annotations

from dataclasses import dataclass, field

from .base import ExtractionProvider, IngestionProvider


@dataclass
class ProviderRegistry:
    ingestion: list[IngestionProvider] = field(default_factory=list)
    extraction: list[ExtractionProvider] = field(default_factory=list)

    def register_ingestion(self, provider: IngestionProvider) -> None:
        self.ingestion.append(provider)

    def register_extraction(self, provider: ExtractionProvider) -> None:
        self.extraction.append(provider)

    def resolve_ingestion(self, request):
        for provider in self.ingestion:
            if provider.supports(request):
                return provider
        raise ValueError(f"No ingestion provider found for source={request.source} mode={request.mode}")

    def resolve_extraction(self, request):
        for provider in self.extraction:
            if provider.supports(request):
                return provider
        return None


def create_default_provider_registry() -> ProviderRegistry:
    from content_pipeline.providers.image.local_image import LocalImageProvider
    from content_pipeline.providers.reddit.api import RedditApiProvider
    from content_pipeline.providers.reddit.rss import RedditRssProvider
    from content_pipeline.providers.text.local_text import LocalTextProvider
    from content_pipeline.providers.video.local_video import LocalVideoProvider
    from content_pipeline.providers.youtube.notebooklm import YouTubeNotebookLMProvider

    registry = ProviderRegistry()
    providers = [
        RedditApiProvider(),
        RedditRssProvider(),
        LocalTextProvider(),
        LocalImageProvider(),
        LocalVideoProvider(),
        YouTubeNotebookLMProvider(),
    ]
    for provider in providers:
        registry.register_ingestion(provider)
        registry.register_extraction(provider)
    return registry
