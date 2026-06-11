import tempfile
import unittest
from pathlib import Path

from content_pipeline.domain import AnalysisRequest, Document, DocumentKind
from content_pipeline.io import ArtifactStore
from content_pipeline.pipeline.context import PipelineContext
from content_pipeline.renderers.bilingual_markdown import BilingualMarkdownRenderer


class RendererTest(unittest.TestCase):
    def test_bilingual_renderer_writes_markdown(self):
        with tempfile.TemporaryDirectory() as tmp:
            request = AnalysisRequest(source="text", text="demo", output_dir=tmp)
            context = PipelineContext(request=request)
            store = ArtifactStore(Path(tmp))
            context.run_dir = store.prepare_run_dir(request)
            context.generated_documents = [Document(kind=DocumentKind.ANALYSIS, language="zh", title="demo", text="# 中文稿\n内容")]
            context.translated_documents = [Document(kind=DocumentKind.TRANSLATION, language="en", title="demo [en]", text="# English\ncontent")]
            artifacts = BilingualMarkdownRenderer().render(context, store)
            self.assertEqual(artifacts[0].artifact_type.value, "bilingual_markdown")
            output = Path(artifacts[0].path).read_text(encoding="utf-8")
            self.assertIn("中文版", output)
            self.assertIn("English Version", output)
