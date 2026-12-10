"""Capture the active Cloak tab and keep bounded, in-memory article excerpts."""
from collections import OrderedDict
import json
from pathlib import Path
import re
import subprocess
import sys
import unicodedata
from urllib.parse import urldefrag, urlsplit
from uuid import uuid4

ROOT = Path(__file__).resolve().parent
ARTICLES = OrderedDict()
MAX_HTML = 800_000
BLOCK_SIZE = 6_000
OUTLINE_LIMIT = 640
NUMBERED = re.compile(r"^(\d+(?:\.\d+)*)\.?[ \t]+(.+)")
ANCHORED = re.compile(r"^ {0,3}(\d+(?:\.\d+)*)\[\]\(([^)]+)\)\.[ \t]+(.+)")
HEADING = re.compile(r"^ {0,3}(#{1,6})[ \t]+(.+)")
SECTION_NUMBER = re.compile(r"(?:section\s+|第\s*)?(\d+(?:\.\d+)*)(?:\s*(?:章节|节|章)|\.)?",re.I)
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


def article_headings(markdown, url):
    """Index explicit Markdown headings and same-page numbered section anchors."""
    found = {}
    offset = 0
    fence = ""
    origin = urldefrag(url).url
    for line in markdown.splitlines(keepends=True):
        text = line.rstrip("\r\n")
        code = re.match(r"^ {0,3}(`{3,}|~{3,})",text)
        a = ANCHORED.match(text)
        page_anchor = bool(a and urldefrag(a[2]).url==origin and
                           urlsplit(a[2]).fragment.lower()==f"section-{a[1]}")
        if code:
            marker = code.group(1)
            if not fence:
                fence = marker
            elif marker[0]==fence[0] and len(marker)>=len(fence) and not text[code.end():].strip():
                fence = ""
        elif not fence or page_anchor:
            h = HEADING.match(text)
            # RFC pages wrap real document headings in one large preformatted block.
            if page_anchor:
                number,title,level=a[1],a[3],1+a[1].count(".")
            elif h:
                numbered=NUMBERED.match(h[2])
                number,title=(numbered[1],numbered[2]) if numbered else ("",h[2])
                level=len(h[1])
            else:
                offset+=len(line)
                continue
            title=re.sub(r"\[([^\]]*)\]\([^)]+\)",r"\1",title).strip().rstrip("#").strip()
            if title:
                found[(number,title.casefold())]=(number,title,level,offset)
        offset+=len(line)
    return sorted(found.values(),key=lambda heading:heading[3])


def outline_text(headings):
    prioritized=sorted(headings,key=lambda heading:(heading[2],heading[3]))[:12]
    entries=[]
    for number,title,_,offset in sorted(prioritized,key=lambda heading:heading[3]):
        label=f"{number} {title}" if number else title
        row=f"- {label[:76]} (offset={offset})\n"
        if sum(map(len,entries))+len(row)>OUTLINE_LIMIT:
            break
        entries.append(row)
    return "Sections (use number, heading, or offset):\n"+"".join(entries)+"\n" if entries else ""


def section_offset(markdown, section, headings):
    requested=unicodedata.normalize("NFKC",section).strip()
    number=SECTION_NUMBER.fullmatch(requested)
    if number:
        matched=[heading for heading in headings if heading[0]==number[1]]
        if len(matched)==1:
            return matched[0][3]
        raise ValueError("Section number not uniquely identified. Use a heading or offset from the outline.")
    needle=" ".join(requested.casefold().split())
    exact=[]
    for heading in headings:
        number,title,_,_=heading
        name=" ".join(unicodedata.normalize("NFKC",title).casefold().split())
        if needle==name or (number and needle in (f"{number} {name}",f"{number}. {name}")):
            exact.append(heading)
    if len(exact)==1:
        return exact[0][3]
    matches=list(re.finditer(re.escape(section),markdown,re.IGNORECASE))
    if not matches:
        raise ValueError("Section text was not found. Use a heading or next_offset to continue.")
    for match in reversed(matches):
        line_start=markdown.rfind("\n",0,match.start())+1
        if re.fullmatch(r"\s*(?:#{1,6}\s+|\d+(?:\.\d+)*\.?\s+)",markdown[line_start:match.start()]):
            return line_start
    return markdown.rfind("\n",0,matches[0].start())+1


def excerpt(key, relevant="", offset=0, section="", size=BLOCK_SIZE):
    if key not in ARTICLES:
        raise ValueError("Article expired or unknown. Open it in Cloak and read_article again.")
    url, title, markdown = ARTICLES[key]
    if not isinstance(offset, int) or not 0 <= offset < len(markdown):
        raise ValueError("Offset is outside this article")
    initial=offset==0 and not section
    headings=article_headings(markdown,url) if section or (initial and len(markdown)>size) else []
    if section:
        offset=section_offset(markdown,section,headings)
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
            f"Source: {url}\nTitle: {title[:220]}\n\n"
            + (outline_text(headings) if initial else "") + body)
