from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

from .enums import AssetRole, DocumentKind, Modality, OutputType


def new_id(prefix: str) -> str:
    return f"{prefix}_{uuid4().hex[:12]}"


def _serialize(value: Any) -> Any:
    if isinstance(value, Path):
        return str(value)
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, list):
        return [_serialize(item) for item in value]
    if isinstance(value, dict):
        return {key: _serialize(item) for key, item in value.items()}
    return value


@dataclass
class SourceRef:
    provider: str
    source_type: str
    external_id: str = ""
    canonical_url: str = ""
    fetch_mode: str = ""
    params: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return _serialize(asdict(self))


@dataclass
class ContentAsset:
    modality: Modality
    role: AssetRole
    uri: str
    mime_type: str = ""
    language: str = ""
    duration_seconds: float = None
    metadata: dict[str, Any] = field(default_factory=dict)
    asset_id: str = field(default_factory=lambda: new_id("asset"))

    def to_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["modality"] = self.modality.value
        payload["role"] = self.role.value
        return _serialize(payload)


@dataclass
class ContentItem:
    source_ref: SourceRef
    title: str
    author: str = ""
    published_at: str = ""
    body_text: str = ""
    summary_text: str = ""
    metrics: dict[str, Any] = field(default_factory=dict)
    tags: list[str] = field(default_factory=list)
    assets: list[ContentAsset] = field(default_factory=list)
    children: list["ContentItem"] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)
    item_id: str = field(default_factory=lambda: new_id("item"))

    def to_dict(self) -> dict[str, Any]:
        return {
            "item_id": self.item_id,
            "source_ref": self.source_ref.to_dict(),
            "title": self.title,
            "author": self.author,
            "published_at": self.published_at,
            "body_text": self.body_text,
            "summary_text": self.summary_text,
            "metrics": _serialize(self.metrics),
            "tags": list(self.tags),
            "assets": [asset.to_dict() for asset in self.assets],
            "children": [child.to_dict() for child in self.children],
            "metadata": _serialize(self.metadata),
        }


@dataclass
class Document:
    kind: DocumentKind
    language: str
    title: str
    text: str
    source_item_id: str = ""
    source_asset_ids: list[str] = field(default_factory=list)
    provenance: dict[str, Any] = field(default_factory=dict)
    metadata: dict[str, Any] = field(default_factory=dict)
    document_id: str = field(default_factory=lambda: new_id("doc"))

    def to_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["kind"] = self.kind.value
        return _serialize(payload)


@dataclass
class OutputArtifact:
    artifact_type: OutputType
    path: str
    format: str
    language: str
    metadata: dict[str, Any] = field(default_factory=dict)
    artifact_id: str = field(default_factory=lambda: new_id("artifact"))

    def to_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["artifact_type"] = self.artifact_type.value
        return _serialize(payload)


@dataclass
class AnalysisRequest:
    source: str
    mode: str = ""
    url: str = ""
    file_path: str = ""
    text: str = ""
    text_file: str = ""
    title: str = ""
    subreddit: str = "popular"
    posts: int = 5
    comments: int = 5
    time_filter: str = "day"
    languages: list[str] = field(default_factory=lambda: ["zh", "en"])
    outputs: list[str] = field(default_factory=lambda: [
        OutputType.BILINGUAL_MARKDOWN.value,
        OutputType.JSON.value,
        OutputType.NOTEBOOKLM_BUNDLE.value,
    ])
    output_dir: str = "output"
    provider_overrides: dict[str, str] = field(default_factory=dict)
    options: dict[str, Any] = field(default_factory=dict)

    def normalized_languages(self) -> list[str]:
        seen: set[str] = set()
        values: list[str] = []
        for raw in self.languages or ["zh", "en"]:
            value = raw.strip().lower()
            if value and value not in seen:
                seen.add(value)
                values.append(value)
        return values or ["zh", "en"]

    def primary_language(self) -> str:
        return self.normalized_languages()[0]

    def normalized_outputs(self) -> list[str]:
        seen: set[str] = set()
        values: list[str] = []
        for raw in self.outputs:
            value = raw.strip().lower()
            if value and value not in seen:
                seen.add(value)
                values.append(value)
        return values

    def display_name(self) -> str:
        if self.title:
            return self.title
        if self.source == "reddit":
            return f"reddit-{self.subreddit}"
        if self.source == "youtube" and self.url:
            return self.url.rsplit("/", 1)[-1]
        if self.file_path:
            return Path(self.file_path).stem
        return self.source

    def to_dict(self) -> dict[str, Any]:
        return _serialize(asdict(self))
