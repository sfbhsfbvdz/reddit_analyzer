from __future__ import annotations

from dataclasses import dataclass, field

from .base import TranslationProvider
from .placeholder import PlaceholderTranslationProvider


@dataclass
class TranslatorRegistry:
    providers: dict[str, TranslationProvider] = field(default_factory=dict)

    def register(self, provider: TranslationProvider) -> None:
        self.providers[provider.name] = provider

    def get(self, name: str) -> TranslationProvider:
        return self.providers[name]


def create_default_translator_registry() -> TranslatorRegistry:
    registry = TranslatorRegistry()
    registry.register(PlaceholderTranslationProvider())
    return registry
