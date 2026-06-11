from __future__ import annotations

import abc
import shutil
from pathlib import Path

from content_pipeline.domain import OutputArtifact, OutputType
from content_pipeline.io.artifact_store import ArtifactStore
from content_pipeline.pipeline.context import PipelineContext


class NotebookLMPublisher(abc.ABC):
    @property
    @abc.abstractmethod
    def name(self) -> str:
        raise NotImplementedError

    @abc.abstractmethod
    def publish(self, context: PipelineContext, store: ArtifactStore) -> list[OutputArtifact]:
        raise NotImplementedError


class NotebookLMBundlePublisher(NotebookLMPublisher):
    name = "bundle"

    def publish(self, context: PipelineContext, store: ArtifactStore) -> list[OutputArtifact]:
        bundle_dir = store.ensure_dir(context.run_dir / "notebooklm_bundle")
        docs_dir = store.ensure_dir(bundle_dir / "documents")
        assets_dir = store.ensure_dir(bundle_dir / "assets")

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
                }
            )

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
                    }
                )

        manifest = {
            "title": context.request.display_name(),
            "source": context.request.source,
            "mode": context.request.mode,
            "languages": context.request.normalized_languages(),
            "outputs": context.request.normalized_outputs(),
            "documents": document_records,
            "assets": asset_records,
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
        return [
            OutputArtifact(
                artifact_type=OutputType.NOTEBOOKLM_BUNDLE,
                path=str(bundle_dir),
                format="directory",
                language="multi",
                metadata={"documents": len(document_records), "assets": len(asset_records)},
            )
        ]
