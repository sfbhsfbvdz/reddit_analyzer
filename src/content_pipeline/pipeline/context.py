from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional

from content_pipeline.domain import AnalysisRequest, ContentItem, Document, OutputArtifact


@dataclass
class PipelineContext:
    request: AnalysisRequest
    items: list[ContentItem] = field(default_factory=list)
    extracted_documents: list[Document] = field(default_factory=list)
    generated_documents: list[Document] = field(default_factory=list)
    translated_documents: list[Document] = field(default_factory=list)
    artifacts: list[OutputArtifact] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    trace: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)
    run_dir: Optional[Path] = None

    def add_warning(self, message: str) -> None:
        self.warnings.append(message)
        self.trace.append(f"[WARN] {message}")

    def add_error(self, message: str) -> None:
        self.errors.append(message)
        self.trace.append(f"[ERROR] {message}")

    def add_trace(self, message: str) -> None:
        self.trace.append(message)

    def all_documents(self) -> list[Document]:
        return [*self.extracted_documents, *self.generated_documents, *self.translated_documents]

    def to_dict(self) -> dict[str, Any]:
        return {
            "request": self.request.to_dict(),
            "run_dir": str(self.run_dir) if self.run_dir else "",
            "items": [item.to_dict() for item in self.items],
            "extracted_documents": [doc.to_dict() for doc in self.extracted_documents],
            "generated_documents": [doc.to_dict() for doc in self.generated_documents],
            "translated_documents": [doc.to_dict() for doc in self.translated_documents],
            "artifacts": [artifact.to_dict() for artifact in self.artifacts],
            "warnings": list(self.warnings),
            "errors": list(self.errors),
            "trace": list(self.trace),
            "metadata": dict(self.metadata),
        }
