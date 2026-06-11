from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any

from content_pipeline.domain import AnalysisRequest


class ArtifactStore:
    def __init__(self, root: Path) -> None:
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)

    def prepare_run_dir(self, request: AnalysisRequest) -> Path:
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        run_dir = self.root / f"{self.slugify(request.source)}_{self.slugify(request.display_name())}_{stamp}"
        run_dir.mkdir(parents=True, exist_ok=True)
        return run_dir

    def ensure_dir(self, path: Path) -> Path:
        path.mkdir(parents=True, exist_ok=True)
        return path

    def slugify(self, value: str) -> str:
        cleaned = re.sub(r"[^a-zA-Z0-9_-]+", "-", value.strip())
        cleaned = re.sub(r"-+", "-", cleaned).strip("-")
        return cleaned.lower() or "artifact"

    def save_text(self, base_dir: Path, relative_path: str, content: str) -> Path:
        path = base_dir / relative_path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return path

    def save_json(self, base_dir: Path, relative_path: str, payload: Any) -> Path:
        path = base_dir / relative_path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        return path
