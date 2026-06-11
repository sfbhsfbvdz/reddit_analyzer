from __future__ import annotations

from dataclasses import dataclass, field

from .base import Renderer
from .bilingual_markdown import BilingualMarkdownRenderer
from .json import JsonRenderer
from .markdown import MarkdownRenderer


@dataclass
class RendererRegistry:
    providers: dict[str, Renderer] = field(default_factory=dict)

    def register(self, provider: Renderer) -> None:
        self.providers[provider.name] = provider

    def get(self, name: str) -> Renderer:
        return self.providers[name]


def create_default_renderer_registry() -> RendererRegistry:
    registry = RendererRegistry()
    registry.register(MarkdownRenderer())
    registry.register(BilingualMarkdownRenderer())
    registry.register(JsonRenderer())
    return registry
