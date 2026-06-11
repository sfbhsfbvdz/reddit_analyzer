import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from content_pipeline.config import load_config
from content_pipeline.domain import AnalysisRequest
from content_pipeline.pipeline import PipelineRunner


class PipelineRunnerTest(unittest.TestCase):
    def test_text_source_produces_json_and_bundle(self):
        with tempfile.TemporaryDirectory() as tmp:
            request = AnalysisRequest(
                source="text",
                text="This is a reusable pipeline test.",
                languages=["zh", "en"],
                outputs=["bilingual_markdown", "json", "notebooklm_bundle"],
                output_dir=tmp,
            )
            runner = PipelineRunner(load_config(tmp))
            context = runner.run(request)
            artifact_types = {artifact.artifact_type.value for artifact in context.artifacts}
            self.assertEqual(artifact_types, {"bilingual_markdown", "json", "notebooklm_bundle"})
            pipeline_json = next(Path(tmp).rglob("pipeline.json"))
            payload = json.loads(pipeline_json.read_text(encoding="utf-8"))
            self.assertEqual(payload["request"]["source"], "text")
            self.assertTrue(payload["generated_documents"])

    def test_notebooklm_publish_failure_does_not_block_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            request = AnalysisRequest(
                source="text",
                text="Failure isolation test.",
                languages=["zh", "en"],
                outputs=["json", "notebooklm_bundle"],
                output_dir=tmp,
                options={"notebooklm": {"publisher": "auto"}},
            )
            runner = PipelineRunner(load_config(tmp))
            with mock.patch.object(runner.notebooklm_registry, "get", side_effect=RuntimeError("boom")):
                context = runner.run(request)
            artifact_types = {artifact.artifact_type.value for artifact in context.artifacts}
            self.assertEqual(artifact_types, {"json"})
            self.assertTrue(context.errors)
