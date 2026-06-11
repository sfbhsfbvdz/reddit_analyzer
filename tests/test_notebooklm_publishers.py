import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from content_pipeline.config import load_config
from content_pipeline.domain import AnalysisRequest, AssetRole, ContentAsset, ContentItem, Document, DocumentKind, Modality, SourceRef
from content_pipeline.io import ArtifactStore
from content_pipeline.pipeline.context import PipelineContext
from content_pipeline.publishers.notebooklm.auto import NotebookLMAutoBundlePublisher, NotebookLMAutoPublisher


class _FakeCreateResult:
    def __init__(self, value):
        self.id = value


class _FakeAskResult:
    def __init__(self, answer):
        self.answer = answer


class _FakeNotebooks:
    def __init__(self, calls):
        self.calls = calls

    async def create(self, title):
        self.calls.append(("create", title))
        return _FakeCreateResult("nb_123")


class _FakeSources:
    def __init__(self, calls):
        self.calls = calls

    async def add_url(self, notebook_id, url, **kwargs):
        self.calls.append(("add_url", notebook_id, url, kwargs))
        return {"id": f"url_{len(self.calls)}"}

    async def add_text(self, notebook_id, title, content, **kwargs):
        self.calls.append(("add_text", notebook_id, title, content[:40], kwargs))
        return {"id": f"text_{len(self.calls)}"}

    async def add_file(self, notebook_id, file_path, **kwargs):
        self.calls.append(("add_file", notebook_id, file_path, kwargs))
        return {"id": f"file_{len(self.calls)}"}


class _FakeChat:
    def __init__(self, calls):
        self.calls = calls

    async def ask(self, notebook_id, prompt):
        self.calls.append(("ask", notebook_id, prompt))
        return _FakeAskResult("# Blog Draft\n\nHello from NotebookLM")


class _FakeClient:
    def __init__(self):
        self.calls = []
        self.notebooks = _FakeNotebooks(self.calls)
        self.sources = _FakeSources(self.calls)
        self.chat = _FakeChat(self.calls)

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, tb):
        return False


class NotebookLMPublisherTest(unittest.TestCase):
    def _build_context(self, tmp: str) -> tuple[PipelineContext, ArtifactStore]:
        request = AnalysisRequest(
            source="youtube",
            url="https://www.youtube.com/watch?v=test123",
            languages=["zh", "en"],
            outputs=["notebooklm_bundle"],
            output_dir=tmp,
            options={
                "notebooklm": {
                    "publisher": "auto",
                    "profile": "work",
                    "title": "YT Notebook",
                    "blog_prompt": "Turn this into a blog post",
                }
            },
        )
        context = PipelineContext(request=request)
        item = ContentItem(
            source_ref=SourceRef(provider="youtube", source_type="video_url", canonical_url=request.url, fetch_mode="url"),
            title="Test video",
            assets=[ContentAsset(modality=Modality.VIDEO, role=AssetRole.PRIMARY, uri=request.url, mime_type="video/youtube")],
        )
        local_doc_path = Path(tmp) / "source.md"
        local_doc_path.write_text("source material", encoding="utf-8")
        context.items = [item]
        context.extracted_documents = [
            Document(kind=DocumentKind.NOTEBOOKLM_NOTE, language="zh", title="note", text="note body"),
            Document(kind=DocumentKind.ANALYSIS, language="zh", title="analysis", text="analysis body"),
        ]
        context.generated_documents = [Document(kind=DocumentKind.ANALYSIS, language="zh", title="summary", text="summary body")]
        context.translated_documents = [Document(kind=DocumentKind.TRANSLATION, language="en", title="summary [en]", text="english body")]
        store = ArtifactStore(Path(tmp))
        context.run_dir = store.prepare_run_dir(request)
        item.assets.append(ContentAsset(modality=Modality.TEXT, role=AssetRole.ATTACHMENT, uri=str(local_doc_path), mime_type="text/markdown"))
        return context, store

    def test_auto_publisher_creates_receipt_and_blog_artifact(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, store = self._build_context(tmp)
            publisher = NotebookLMAutoPublisher()
            fake_client = _FakeClient()
            with mock.patch.object(publisher, "_load_client_class", return_value=object()), mock.patch.object(
                publisher,
                "_open_client",
                return_value=fake_client,
            ):
                artifacts = publisher.publish(context, store, load_config(tmp))
            artifact_types = {artifact.artifact_type.value for artifact in artifacts}
            self.assertIn("notebooklm_publish", artifact_types)
            self.assertIn("markdown", artifact_types)
            call_names = [call[0] for call in fake_client.calls]
            self.assertIn("create", call_names)
            self.assertIn("add_url", call_names)
            self.assertIn("add_text", call_names)
            self.assertIn("add_file", call_names)
            self.assertIn("ask", call_names)

    def test_auto_bundle_publisher_returns_bundle_and_publish_artifacts(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, store = self._build_context(tmp)
            publisher = NotebookLMAutoBundlePublisher()
            fake_client = _FakeClient()
            with mock.patch.object(publisher.auto_publisher, "_load_client_class", return_value=object()), mock.patch.object(
                publisher.auto_publisher,
                "_open_client",
                return_value=fake_client,
            ):
                artifacts = publisher.publish(context, store, load_config(tmp))
            artifact_types = {artifact.artifact_type.value for artifact in artifacts}
            self.assertIn("notebooklm_bundle", artifact_types)
            self.assertIn("notebooklm_publish", artifact_types)

    def test_auto_publisher_dependency_failure_returns_receipt(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, store = self._build_context(tmp)
            publisher = NotebookLMAutoPublisher()
            with mock.patch.object(publisher, "_load_client_class", side_effect=RuntimeError("missing dependency")):
                artifacts = publisher.publish(context, store, load_config(tmp))
            self.assertEqual(artifacts[0].artifact_type.value, "notebooklm_publish")
            receipt = json.loads(Path(artifacts[0].path).read_text(encoding="utf-8"))
            self.assertEqual(receipt["status"], "failed")
            self.assertTrue(receipt["errors"])
