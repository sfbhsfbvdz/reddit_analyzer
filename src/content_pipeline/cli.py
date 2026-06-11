from __future__ import annotations

import argparse
import json
from typing import List, Optional

from content_pipeline.config import load_config
from content_pipeline.domain import AnalysisRequest
from content_pipeline.pipeline import PipelineRunner


def _split_csv(values: Optional[List[str]], fallback: List[str]) -> List[str]:
    if not values:
        return fallback
    flattened: List[str] = []
    for raw in values:
        flattened.extend(part.strip() for part in raw.split(","))
    return [value for value in flattened if value]


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Reusable multimodal content pipeline")
    subparsers = parser.add_subparsers(dest="command", required=True)

    run = subparsers.add_parser("run", help="Run the content pipeline")
    run.add_argument("--source", required=True, choices=["reddit", "youtube", "text", "image", "video"])
    run.add_argument("--mode", default="api", help="Source mode, e.g. api or rss")
    run.add_argument("--url", default="", help="URL for YouTube or future web sources")
    run.add_argument("--file", dest="file_path", default="", help="Local image or video file")
    run.add_argument("--text", default="", help="Inline text input")
    run.add_argument("--text-file", default="", help="Local text file input")
    run.add_argument("--title", default="", help="Optional title override")
    run.add_argument("--subreddit", default="popular", help="Reddit subreddit name")
    run.add_argument("--posts", type=int, default=5, help="Number of Reddit posts to fetch")
    run.add_argument("--comments", type=int, default=5, help="Number of comments per Reddit post")
    run.add_argument("--time", dest="time_filter", default="day", help="Reddit time filter")
    run.add_argument("--languages", nargs="+", default=["zh,en"], help="Target languages, comma or space separated")
    run.add_argument(
        "--outputs",
        nargs="+",
        default=["bilingual_markdown", "json", "notebooklm_bundle"],
        help="Outputs to build, comma or space separated",
    )
    run.add_argument("--output-dir", default="output", help="Base output directory")
    run.add_argument(
        "--notebooklm-publisher",
        choices=["bundle", "auto", "auto_bundle"],
        default="",
        help="NotebookLM publish mode: local bundle only, auto publish only, or auto publish plus bundle",
    )
    run.add_argument("--notebooklm-storage", default="", help="Path to notebooklm storage_state.json or profile storage root")
    run.add_argument("--notebooklm-profile", default="", help="NotebookLM profile name to load from storage")
    run.add_argument("--notebooklm-title", default="", help="Override NotebookLM notebook title")
    run.add_argument("--notebooklm-blog-prompt", default="", help="Optional prompt to ask NotebookLM after sources are added")
    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    request = AnalysisRequest(
        source=args.source,
        mode=args.mode if args.source == "reddit" else (args.mode if args.mode and args.mode != "api" else ""),
        url=args.url,
        file_path=args.file_path,
        text=args.text,
        text_file=args.text_file,
        title=args.title,
        subreddit=args.subreddit,
        posts=args.posts,
        comments=args.comments,
        time_filter=args.time_filter,
        languages=_split_csv(args.languages, ["zh", "en"]),
        outputs=_split_csv(args.outputs, ["bilingual_markdown", "json", "notebooklm_bundle"]),
        output_dir=args.output_dir,
        options={
            "notebooklm": {
                "publisher": args.notebooklm_publisher,
                "storage": args.notebooklm_storage,
                "profile": args.notebooklm_profile,
                "title": args.notebooklm_title,
                "blog_prompt": args.notebooklm_blog_prompt,
            }
        },
    )
    config = load_config(request.output_dir)
    runner = PipelineRunner(config)
    context = runner.run(request)
    print(json.dumps({"artifacts": [artifact.to_dict() for artifact in context.artifacts]}, ensure_ascii=False, indent=2))
