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
    request_timeout_seconds: int = 15


def load_config(output_dir: Optional[str] = None) -> AppConfig:
    configured_output = output_dir or os.getenv("CONTENT_PIPELINE_OUTPUT_DIR", "output")
    root = Path(configured_output).expanduser().resolve()
    return AppConfig(output_root=root)
