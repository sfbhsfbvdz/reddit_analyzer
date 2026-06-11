from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Optional


@dataclass
class AppConfig:
    output_root: Path
    default_generator: str = "structured"
    default_translator: str = "placeholder"
    default_notebooklm_publisher: str = "bundle"
    default_notebooklm_storage: str = ""
    default_notebooklm_profile: str = "default"
    default_notebooklm_title_template: str = "{title}"
    default_notebooklm_blog_prompt: str = ""
    request_timeout_seconds: int = 15
    notebooklm_wait_timeout_seconds: int = 180


def load_config(output_dir: Optional[str] = None) -> AppConfig:
    configured_output = output_dir or os.getenv("CONTENT_PIPELINE_OUTPUT_DIR", "output")
    root = Path(configured_output).expanduser().resolve()
    return AppConfig(
        output_root=root,
        default_notebooklm_publisher=os.getenv("CONTENT_PIPELINE_NOTEBOOKLM_PUBLISHER", "bundle"),
        default_notebooklm_storage=os.getenv("CONTENT_PIPELINE_NOTEBOOKLM_STORAGE", ""),
        default_notebooklm_profile=os.getenv("CONTENT_PIPELINE_NOTEBOOKLM_PROFILE", "default"),
        default_notebooklm_title_template=os.getenv("CONTENT_PIPELINE_NOTEBOOKLM_TITLE_TEMPLATE", "{title}"),
        default_notebooklm_blog_prompt=os.getenv("CONTENT_PIPELINE_NOTEBOOKLM_BLOG_PROMPT", ""),
        request_timeout_seconds=int(os.getenv("CONTENT_PIPELINE_REQUEST_TIMEOUT_SECONDS", "15")),
        notebooklm_wait_timeout_seconds=int(os.getenv("CONTENT_PIPELINE_NOTEBOOKLM_WAIT_TIMEOUT_SECONDS", "180")),
    )
