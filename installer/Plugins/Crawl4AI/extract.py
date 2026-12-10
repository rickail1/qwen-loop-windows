"""Convert an already rendered page to Markdown without starting a browser."""
import contextlib
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "lib"))
os.environ["CRAWL4_AI_BASE_DIRECTORY"] = str(ROOT)


os.environ["LITELLM_LOCAL_MODEL_COST_MAP"] = "True"


def main():
    payload = json.load(sys.stdin)
    with contextlib.redirect_stdout(sys.stderr):
        from crawl4ai.content_filter_strategy import BM25ContentFilter
        from crawl4ai.markdown_generation_strategy import DefaultMarkdownGenerator

        query = payload.get("query", "").strip()
        filter_ = BM25ContentFilter(user_query=query) if query else None
        result = DefaultMarkdownGenerator(content_filter=filter_).generate_markdown(
            payload["html"], base_url=payload["url"], citations=False,
            options={"ignore_images": True, "body_width": 0, "mark_code": False},
        )
    print(json.dumps({"markdown": result.raw_markdown, "relevant": result.fit_markdown or ""},
                     ensure_ascii=True))


if __name__ == "__main__":
    main()
