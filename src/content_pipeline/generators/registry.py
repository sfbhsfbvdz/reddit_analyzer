from __future__ import annotations

from dataclasses import dataclass, field

from .base import GenerationProvider
from .structured import StructuredSummaryGenerator


@dataclass
class GeneratorRegistry:
    providers: dict[str, GenerationProvider] = field(default_factory=dict)

    def register(self, provider: GenerationProvider) -> None:
        self.providers[provider.name] = provider

    def get(self, name: str) -> GenerationProvider:
        return self.providers[name]


def create_default_generator_registry() -> GeneratorRegistry:
    registry = GeneratorRegistry()
    registry.register(StructuredSummaryGenerator())
    return registry
