#!/usr/bin/env python3
"""Deprecated entrypoint for the old Reddit-only script."""

import sys


def main() -> None:
    sys.stderr.write(
        "[DEPRECATED] reddit_analyzer.py has been retired.\n"
        "Use the new general CLI instead:\n\n"
        "  python3 -m content_pipeline run --source reddit --mode api --subreddit technology --posts 3 --comments 2 --languages zh,en --outputs bilingual_markdown json notebooklm_bundle\n"
    )
    raise SystemExit(1)


if __name__ == "__main__":
    main()
