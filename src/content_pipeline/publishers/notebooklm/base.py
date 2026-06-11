from __future__ import annotations

import abc
import shutil
from pathlib import Path

from content_pipeline.config import AppConfig
from content_pipeline.domain import Document, OutputArtifact, OutputType
from content_pipeline.io.artifact_store import ArtifactStore
from content_pipeline.pipeline.context import PipelineContext


class NotebookLMPublisher(abc.ABC):
    @property
    @abc.abstractmethod
    def name(self) -> str:
        raise NotImplementedError

    @abc.abstractmethod
    def publish(self, context: PipelineContext, store: ArtifactStore, config: AppConfig) -> list[OutputArtifact]:
        raise NotImplementedError


class NotebookLMBundlePublisher(NotebookLMPublisher):
    name = "bundle"

    def publish(self, context: PipelineContext, store: ArtifactStore, config: AppConfig) -> list[OutputArtifact]:
        return build_bundle_artifacts(context, store)


def collect_document_records(context: PipelineContext, store: ArtifactStore, bundle_dir: Path, docs_dir: Path) -> list[dict]:
    document_records = []
    for index, document in enumerate(context.all_documents(), 1):
        file_name = f"doc_{index:02d}_{store.slugify(document.language + '_' + document.title)}.md"
        path = store.save_text(docs_dir, file_name, document.text)
        document_records.append(
            {
                "document_id": document.document_id,
                "title": document.title,
                "kind": document.kind.value,
                "language": document.language,
                "path": str(path.relative_to(bundle_dir)),
                "text": document.text,
                "document": document,
            }
        )
    return document_records


def collect_asset_records(context: PipelineContext, bundle_dir: Path, assets_dir: Path) -> list[dict]:
    asset_records = []
    for item in context.items:
        for asset in item.assets:
            copied_path = ""
            if asset.uri and Path(asset.uri).exists():
                target = assets_dir / Path(asset.uri).name
                shutil.copy2(asset.uri, target)
                copied_path = str(target.relative_to(bundle_dir))
            asset_records.append(
                {
                    "asset_id": asset.asset_id,
                    "item_title": item.title,
                    "modality": asset.modality.value,
                    "role": asset.role.value,
                    "uri": asset.uri,
                    "copied_path": copied_path,
                    "metadata": asset.metadata,
                    "asset": asset,
                    "item": item,
                }
            )
    return asset_records


def build_bundle_payload(context: PipelineContext, store: ArtifactStore) -> tuple[Path, list[dict], list[dict], dict]:
    bundle_dir = store.ensure_dir(context.run_dir / "notebooklm_bundle")
    docs_dir = store.ensure_dir(bundle_dir / "documents")
    assets_dir = store.ensure_dir(bundle_dir / "assets")

    document_records = collect_document_records(context, store, bundle_dir, docs_dir)
    asset_records = collect_asset_records(context, bundle_dir, assets_dir)

    manifest = {
        "title": context.request.display_name(),
        "source": context.request.source,
        "mode": context.request.mode,
        "languages": context.request.normalized_languages(),
        "outputs": context.request.normalized_outputs(),
        "documents": [
            {
                "document_id": record["document_id"],
                "title": record["title"],
                "kind": record["kind"],
                "language": record["language"],
                "path": record["path"],
            }
            for record in document_records
        ],
        "assets": [
            {
                "asset_id": record["asset_id"],
                "item_title": record["item_title"],
                "modality": record["modality"],
                "role": record["role"],
                "uri": record["uri"],
                "copied_path": record["copied_path"],
                "metadata": record["metadata"],
            }
            for record in asset_records
        ],
        "suggested_prompts": [
            "Summarize the source material into a blog outline.",
            "Extract the main arguments and produce a publishable article.",
            "Generate bilingual notes for Chinese and English readers.",
        ],
    }
    store.save_json(bundle_dir, "manifest.json", manifest)
    store.save_text(
        bundle_dir,
        "README.md",
        (
            "# NotebookLM Bundle\n\n"
            "This bundle is designed for manual or future automated NotebookLM import.\n\n"
            "## Included\n"
            "- manifest.json\n"
            "- documents/\n"
            "- assets/\n\n"
            "## First-phase behavior\n"
            "- The pipeline does not hard-bind NotebookLM into ingestion or generation.\n"
            "- This bundle is the stable handoff artifact for NotebookLM workflows.\n"
        ),
    )
    return bundle_dir, document_records, asset_records, manifest


def build_bundle_artifacts(context: PipelineContext, store: ArtifactStore) -> list[OutputArtifact]:
    bundle_dir, document_records, asset_records, _manifest = build_bundle_payload(context, store)
    return [
        OutputArtifact(
            artifact_type=OutputType.NOTEBOOKLM_BUNDLE,
            path=str(bundle_dir),
            format="directory",
            language="multi",
            metadata={"documents": len(document_records), "assets": len(asset_records)},
        )
    ]


def build_publish_receipt_artifact(store: ArtifactStore, context: PipelineContext, receipt: dict) -> OutputArtifact:
    publish_dir = store.ensure_dir(context.run_dir / "notebooklm_publish")
    receipt_path = store.save_json(publish_dir, "result.json", receipt)
    return OutputArtifact(
        artifact_type=OutputType.NOTEBOOKLM_PUBLISH,
        path=str(receipt_path),
        format="json",
        language="multi",
        metadata={
            "status": receipt.get("status", "unknown"),
            "publisher": receipt.get("publisher", ""),
            "notebook_id": receipt.get("notebook_id", ""),
        },
    )


def build_blog_artifact(store: ArtifactStore, context: PipelineContext, title: str, content: str) -> OutputArtifact:
    publish_dir = store.ensure_dir(context.run_dir / "notebooklm_publish")
    file_name = f"blog_{store.slugify(title)}.md"
    blog_path = store.save_text(publish_dir, file_name, content)
    return OutputArtifact(
        artifact_type=OutputType.MARKDOWN,
        path=str(blog_path),
        format="markdown",
        language="multi",
        metadata={"publisher": "notebooklm", "title": title},
    )


def iter_notebooklm_documents(context: PipelineContext) -> list[Document]:
    priority = {
        "notebooklm_note": 0,
        "source_text": 1,
        "transcript": 2,
        "ocr_text": 3,
        "summary": 4,
        "analysis": 5,
        "translation": 6,
        "metadata": 7,
    }
    return sorted(context.all_documents(), key=lambda document: priority.get(document.kind.value, 99))
