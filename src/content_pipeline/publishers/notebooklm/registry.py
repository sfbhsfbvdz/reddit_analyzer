from __future__ import annotations

from dataclasses import dataclass, field

from .auto import NotebookLMAutoBundlePublisher, NotebookLMAutoPublisher
from .base import NotebookLMBundlePublisher, NotebookLMPublisher


@dataclass
class NotebookLMPublisherRegistry:
    providers: dict[str, NotebookLMPublisher] = field(default_factory=dict)

    def register(self, provider: NotebookLMPublisher) -> None:
        self.providers[provider.name] = provider

    def get(self, name: str) -> NotebookLMPublisher:
        return self.providers[name]


def create_default_notebooklm_registry() -> NotebookLMPublisherRegistry:
    registry = NotebookLMPublisherRegistry()
    registry.register(NotebookLMBundlePublisher())
    registry.register(NotebookLMAutoPublisher())
    registry.register(NotebookLMAutoBundlePublisher())
    return registry
