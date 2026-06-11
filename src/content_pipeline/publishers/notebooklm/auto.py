from __future__ import annotations

import asyncio
import traceback
from pathlib import Path
from typing import Any

from content_pipeline.config import AppConfig
from content_pipeline.domain import OutputArtifact
from content_pipeline.io.artifact_store import ArtifactStore
from content_pipeline.pipeline.context import PipelineContext

from .base import (
    NotebookLMBundlePublisher,
    NotebookLMPublisher,
    build_blog_artifact,
    build_bundle_artifacts,
    build_publish_receipt_artifact,
    iter_notebooklm_documents,
)


class NotebookLMAutoPublisher(NotebookLMPublisher):
    name = "auto"

    def publish(self, context: PipelineContext, store: ArtifactStore, config: AppConfig) -> list[OutputArtifact]:
        receipt, blog = asyncio.run(self._publish_async(context, store, config))
        artifacts: list[OutputArtifact] = [build_publish_receipt_artifact(store, context, receipt)]
        if blog:
            artifacts.append(build_blog_artifact(store, context, blog["title"], blog["content"]))
        return artifacts

    async def _publish_async(self, context: PipelineContext, store: ArtifactStore, config: AppConfig) -> tuple[dict[str, Any], dict[str, str] | None]:
        options = dict(context.request.options.get("notebooklm", {}))
        publisher_name = options.get("publisher") or config.default_notebooklm_publisher
        storage = options.get("storage") or config.default_notebooklm_storage
        profile = options.get("profile") or config.default_notebooklm_profile
        notebook_title = options.get("title") or config.default_notebooklm_title_template.format(title=context.request.display_name())
        blog_prompt = options.get("blog_prompt") or config.default_notebooklm_blog_prompt
        receipt: dict[str, Any] = {
            "publisher": publisher_name,
            "status": "failed",
            "title": notebook_title,
            "profile": profile,
            "storage": storage,
            "sources": [],
            "errors": [],
        }
        blog_artifact: dict[str, str] | None = None

        try:
            NotebookLMClient = self._load_client_class()
            async with self._open_client(NotebookLMClient, storage, profile) as client:
                notebook = await self._call(client, [("notebooks", "create")], notebook_title)
                notebook_id = getattr(notebook, "id", None) or notebook.get("id")
                receipt["notebook_id"] = notebook_id
                receipt["status"] = "partial"

                for asset_record in self._iter_url_assets(context):
                    try:
                        result = await self._call(
                            client,
                            [("sources", "add_url")],
                            notebook_id,
                            asset_record["uri"],
                            wait=True,
                            wait_timeout=float(config.notebooklm_wait_timeout_seconds),
                        )
                        receipt["sources"].append({
                            "type": "url",
                            "uri": asset_record["uri"],
                            "source_id": self._extract_id(result),
                        })
                    except Exception as exc:  # noqa: BLE001
                        message = f"NotebookLM add_url failed for {asset_record['uri']}: {exc}"
                        context.add_warning(message)
                        receipt["errors"].append(message)

                for document in iter_notebooklm_documents(context):
                    try:
                        result = await self._call(
                            client,
                            [("sources", "add_text")],
                            notebook_id,
                            document.title,
                            document.text,
                            wait=True,
                            wait_timeout=float(config.notebooklm_wait_timeout_seconds),
                            idempotent=True,
                        )
                        receipt["sources"].append({
                            "type": "text",
                            "title": document.title,
                            "document_id": document.document_id,
                            "source_id": self._extract_id(result),
                        })
                    except Exception as exc:  # noqa: BLE001
                        message = f"NotebookLM add_text failed for {document.title}: {exc}"
                        context.add_warning(message)
                        receipt["errors"].append(message)

                for file_record in self._iter_file_assets(context):
                    try:
                        kwargs = {
                            "wait": True,
                            "wait_timeout": float(config.notebooklm_wait_timeout_seconds),
                            "title": file_record["title"],
                        }
                        if file_record["mime_type"]:
                            kwargs["mime_type"] = file_record["mime_type"]
                        result = await self._call(
                            client,
                            [("sources", "add_file")],
                            notebook_id,
                            file_record["path"],
                            **kwargs,
                        )
                        receipt["sources"].append({
                            "type": "file",
                            "path": file_record["path"],
                            "source_id": self._extract_id(result),
                        })
                    except Exception as exc:  # noqa: BLE001
                        message = f"NotebookLM add_file failed for {file_record['path']}: {exc}"
                        context.add_warning(message)
                        receipt["errors"].append(message)

                if blog_prompt:
                    try:
                        answer = await self._call(client, [("chat", "ask")], notebook_id, blog_prompt)
                        answer_text = getattr(answer, "answer", None) or answer.get("answer") or str(answer)
                        receipt["blog_prompt"] = blog_prompt
                        receipt["blog_answer_preview"] = answer_text[:500]
                        blog_artifact = {
                            "title": f"{notebook_title}-blog-draft",
                            "content": answer_text,
                        }
                    except Exception as exc:  # noqa: BLE001
                        message = f"NotebookLM chat.ask failed: {exc}"
                        context.add_warning(message)
                        receipt["errors"].append(message)

                receipt["status"] = "success" if not receipt["errors"] else "partial"
        except Exception as exc:  # noqa: BLE001
            message = f"NotebookLM auto publish failed: {exc}"
            context.add_error(message)
            receipt["errors"].append(message)
            receipt["traceback"] = traceback.format_exc(limit=5)
            receipt["status"] = "failed"
        return receipt, blog_artifact

    def _load_client_class(self):
        try:
            from notebooklm import NotebookLMClient
        except ImportError as exc:  # noqa: BLE001
            raise RuntimeError(
                "NotebookLM auto publish requires notebooklm-py. Install with: pip3 install -e .[notebooklm]"
            ) from exc
        return NotebookLMClient

    def _open_client(self, NotebookLMClient, storage: str, profile: str):
        kwargs = {}
        if storage:
            kwargs["path"] = storage
        if profile:
            kwargs["profile"] = profile
        return NotebookLMClient.from_storage(**kwargs)

    async def _call(self, client, path_segments: list[tuple[str, str]], *args, **kwargs):
        target = client
        for object_name, method_name in path_segments:
            target = getattr(target, object_name)
            target = getattr(target, method_name)
        return await target(*args, **kwargs)

    def _extract_id(self, value: Any) -> str:
        if value is None:
            return ""
        if hasattr(value, "id"):
            return str(value.id)
        if isinstance(value, dict):
            return str(value.get("id", ""))
        return ""

    def _iter_url_assets(self, context: PipelineContext) -> list[dict[str, str]]:
        records = []
        for item in context.items:
            for asset in item.assets:
                uri = asset.uri or ""
                if uri.startswith("http://") or uri.startswith("https://"):
                    records.append({"uri": uri, "title": item.title})
        return records

    def _iter_file_assets(self, context: PipelineContext) -> list[dict[str, str]]:
        records = []
        allowed_suffixes = {".txt", ".md", ".pdf"}
        for item in context.items:
            for asset in item.assets:
                if not asset.uri:
                    continue
                path = Path(asset.uri)
                if path.exists() and path.suffix.lower() in allowed_suffixes:
                    records.append({
                        "path": str(path),
                        "title": item.title,
                        "mime_type": asset.mime_type,
                    })
        return records


class NotebookLMAutoBundlePublisher(NotebookLMPublisher):
    name = "auto_bundle"

    def __init__(self) -> None:
        self.bundle_publisher = NotebookLMBundlePublisher()
        self.auto_publisher = NotebookLMAutoPublisher()

    def publish(self, context: PipelineContext, store: ArtifactStore, config: AppConfig) -> list[OutputArtifact]:
        artifacts = []
        artifacts.extend(self.bundle_publisher.publish(context, store, config))
        artifacts.extend(self.auto_publisher.publish(context, store, config))
        return artifacts
