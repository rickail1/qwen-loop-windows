"""Capture the active Cloak tab and keep bounded, in-memory article excerpts."""
from collections import OrderedDict
import json
from pathlib import Path
import re
import subprocess
import sys
from urllib.parse import urldefrag
from uuid import uuid4

ROOT = Path(__file__).resolve().parent
ARTICLES = OrderedDict()
MAX_HTML = 800_000
BLOCK_SIZE = 6_000
CAPTURE = r"""() => {
  const page = document.querySelector('main, [role="main"]') || document.body;
  if (!page) return null;
  const copy = page.cloneNode(true);
  for (const node of copy.querySelectorAll('script,style,template,iframe,form,input,textarea,nav,aside,header,footer,[hidden],[aria-hidden="true"]')) node.remove();
  for (const link of copy.querySelectorAll('a[href]')) {
    try {
      const url = new URL(link.getAttribute('href'), location.href);
      if (!/^https?:$/.test(url.protocol) || url.username || url.password ||
          /(?:access_token|password|api[_-]?key)=/i.test(url.search)) link.removeAttribute('href');
      else link.setAttribute('href', url.href);
    } catch { link.removeAttribute('href'); }
  }
  const html = copy.outerHTML;
  return html.length <= 800000 ? {html,url:location.href,title:document.title} : null;
}"""


def capture(raw, url, query=""):
    response = raw("browser_evaluate", {"function": CAPTURE})
    match = re.search(r"(?ms)^### Result\s*\n(?:```(?:json|text)?\s*\n)?(\{.*?\})(?=\s*(?:```|^### |\Z))", response)
    if not match:
        raise ValueError("Could not capture readable HTML in the current Cloak tab")
    page = json.loads(match.group(1))
    if urldefrag(page["url"]).url != urldefrag(url).url:
        raise ValueError("The Cloak tab changed before article extraction")
    if len(page["html"]) > MAX_HTML:
        raise ValueError("This page exceeds the local HTML capture limit")
    process = subprocess.run(
        [sys.executable, "-B", str(ROOT / "extract.py")],
        input=json.dumps(page | {"query":query}, ensure_ascii=True), capture_output=True,
        text=True, encoding="utf-8", timeout=16, creationflags=subprocess.CREATE_NO_WINDOW,
    )
    if process.returncode:
        raise ValueError("Local Crawl4AI conversion failed")
    result = json.loads(process.stdout)
    article = result["markdown"].strip()
    if not article or len(article) > MAX_HTML:
        raise ValueError("Crawl4AI returned no article or the article exceeds the local limit")
    key = uuid4().hex[:12]
    ARTICLES[key] = (page["url"], page["title"], article)
    if len(ARTICLES) > 8:
        ARTICLES.popitem(last=False)
    return key, result["relevant"].strip()


def excerpt(key, relevant="", offset=0, section="", size=BLOCK_SIZE):
    if key not in ARTICLES:
        raise ValueError("Article expired or unknown. Open it in Cloak and read_article again.")
    url, title, markdown = ARTICLES[key]
    if not isinstance(offset, int) or not 0 <= offset < len(markdown):
        raise ValueError("Offset is outside this article")
    if section:
        matches = list(re.finditer(re.escape(section), markdown, re.IGNORECASE))
        if not matches:
            raise ValueError("Section text was not found. Read by next_offset or use a shorter exact heading.")
        # RFC tables of contents often mention a heading before its section body.
        matching_line = matches[0]
        for item in reversed(matches):
            line_start = markdown.rfind("\n",0,item.start())+1
            prefix = markdown[line_start:item.start()]
            if re.fullmatch(r"\s*(?:#{1,6}\s+|\d+(?:\.\d+)*(?:\[\]\([^)]+\))?\.?\s+)",prefix):
                matching_line = item
                break
        offset = markdown.rfind("\n",0,matching_line.start())+1
        relevant = ""
    end = min(len(markdown),offset+size)
    if end < len(markdown):
        split = markdown.rfind("\n",offset+size//2,end)
        if split > offset:
            end = split+1
    next_hint = f"next_offset={end}" if end < len(markdown) else "end of article"
    if relevant and len(markdown)>size:
        body = "Query-ranked excerpt; use section or offset for unfiltered text.\n"+relevant[:size]
        next_hint = "use offset=0 for the article in order"
    else:
        body = markdown[offset:end]
    return (f"Crawl4AI | page_id={key} | {len(markdown):,} characters | {next_hint}\n"
            f"Source: {url}\nTitle: {title[:220]}\n\n{body}")
