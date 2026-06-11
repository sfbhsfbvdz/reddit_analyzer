from __future__ import annotations

from content_pipeline.config import AppConfig
from content_pipeline.domain import AnalysisRequest
from content_pipeline.generators import create_default_generator_registry
from content_pipeline.io import ArtifactStore
from content_pipeline.pipeline.context import PipelineContext
from content_pipeline.providers import create_default_provider_registry
from content_pipeline.publishers.notebooklm import create_default_notebooklm_registry
from content_pipeline.renderers import create_default_renderer_registry
from content_pipeline.translators import create_default_translator_registry


class PipelineRunner:
    def __init__(self, config: AppConfig) -> None:
        self.config = config
        self.provider_registry = create_default_provider_registry()
        self.generator_registry = create_default_generator_registry()
        self.translator_registry = create_default_translator_registry()
        self.renderer_registry = create_default_renderer_registry()
        self.notebooklm_registry = create_default_notebooklm_registry()
        self.store = ArtifactStore(config.output_root)

    def run(self, request: AnalysisRequest) -> PipelineContext:
        context = PipelineContext(request=request)
        context.run_dir = self.store.prepare_run_dir(request)
        context.metadata["run_dir"] = str(context.run_dir)

        print(
            f"[INFO] pipeline started source={request.source} mode={request.mode or 'n/a'} "
            f"languages={','.join(request.normalized_languages())} outputs={','.join(request.normalized_outputs())}"
        )

        ingestion_provider = self.provider_registry.resolve_ingestion(request)
        print(f"[INFO] ingestion provider={ingestion_provider.name}")
        context.items = ingestion_provider.fetch(request, self.config, context)
        context.add_trace(f"ingestion provider={ingestion_provider.name} items={len(context.items)}")
        print(f"[INFO] fetched items={len(context.items)}")

        extraction_provider = self.provider_registry.resolve_extraction(request)
        if extraction_provider is not None:
            print(f"[INFO] extraction provider={extraction_provider.name}")
            context.extracted_documents = extraction_provider.extract(context.items, request, self.config, context)
        context.add_trace(f"extracted_documents={len(context.extracted_documents)}")
        print(f"[INFO] extracted documents={len(context.extracted_documents)}")

        generator = self.generator_registry.get(self.config.default_generator)
        print(f"[INFO] generation provider={generator.name}")
        context.generated_documents = generator.generate(
            context.items,
            context.extracted_documents,
            request,
            self.config,
            context,
        )
        context.add_trace(f"generated_documents={len(context.generated_documents)}")
        print(f"[INFO] generated documents={len(context.generated_documents)}")

        if len(request.normalized_languages()) > 1:
            translator = self.translator_registry.get(self.config.default_translator)
            print(f"[INFO] translation provider={translator.name}")
            context.translated_documents = translator.translate(
                context.generated_documents,
                request.normalized_languages(),
                request,
                self.config,
                context,
            )
        context.add_trace(f"translated_documents={len(context.translated_documents)}")
        print(f"[INFO] translated documents={len(context.translated_documents)}")

        notebooklm_options = dict(request.options.get("notebooklm", {}))
        selected_notebooklm_publisher = notebooklm_options.get("publisher") or self.config.default_notebooklm_publisher

        for output_name in request.normalized_outputs():
            if output_name == "notebooklm_bundle":
                try:
                    publisher = self.notebooklm_registry.get(selected_notebooklm_publisher)
                    print(f"[INFO] notebooklm publisher={selected_notebooklm_publisher}")
                    artifacts = publisher.publish(context, self.store, self.config)
                except Exception as exc:  # noqa: BLE001
                    context.add_error(f"NotebookLM publish failed: {exc}")
                    artifacts = []
            else:
                renderer = self.renderer_registry.get(output_name)
                artifacts = renderer.render(context, self.store)
            context.artifacts.extend(artifacts)
            for artifact in artifacts:
                print(f"[INFO] artifact created type={artifact.artifact_type.value} path={artifact.path}")

        print(f"[INFO] pipeline finished run_dir={context.run_dir}")
        return context
