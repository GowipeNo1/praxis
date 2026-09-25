"""praxis scrape — clean markdown from a URL, for humans and teammates alike.

    praxis scrape https://example.com                       # markdown on stdout
    praxis scrape https://example.com --depth 1 --out data/scrape   # same-site links one hop, one file per page

Engines, best first, each used only if installed (`pip install praxis[scrape]`):
Crawl4AI (Apache-2.0; headless Chromium, so JS-rendered pages work) → trafilatura
(Apache-2.0; static pages, best-in-class boilerplate removal) → stdlib fallback (tags
stripped). Which engine answered is printed to stderr, never hidden. Public web only:
this is the tool a teammate reaches for on a `scrape` profile run; partner data never
goes through it.
"""
from __future__ import annotations

import re
import sys
import urllib.request
from html.parser import HTMLParser
from pathlib import Path
from typing import List, Optional, Tuple
from urllib.parse import urljoin, urlparse

import typer

_UA = "praxis-scrape (+https://github.com/GowipeNo1/praxis)"
_SKIP = {"script", "style", "noscript", "svg", "nav", "footer", "header", "aside"}


class _Text(HTMLParser):
    """Stdlib fallback: visible text plus same-document links, nothing clever."""

    def __init__(self) -> None:
        super().__init__()
        self.parts: List[str] = []
        self.links: List[str] = []
        self._skip = 0

    def handle_starttag(self, tag, attrs):
        if tag in _SKIP:
            self._skip += 1
        if tag == "a":
            href = dict(attrs).get("href")
            if href:
                self.links.append(href)
        if tag in ("p", "br", "li", "h1", "h2", "h3", "h4", "tr", "div"):
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in _SKIP and self._skip:
            self._skip -= 1

    def handle_data(self, data):
        if not self._skip:
            self.parts.append(data)


def fetch_html(url: str, timeout: int = 30) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": _UA})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode(resp.headers.get_content_charset() or "utf-8", errors="replace")


def html_to_text(html: str) -> Tuple[str, List[str]]:
    parser = _Text()
    parser.feed(html)
    text = re.sub(r"[ \t]+", " ", "".join(parser.parts))
    text = re.sub(r"\n\s*\n+", "\n\n", text).strip()
    return text, parser.links


def same_site_links(html: str, base: str) -> List[str]:
    host = urlparse(base).netloc
    out: List[str] = []
    for href in html_to_text(html)[1]:
        full = urljoin(base, href.split("#")[0])
        if urlparse(full).netloc == host and full not in out and full != base and full.startswith("http"):
            out.append(full)
    return out


def _crawl4ai(url: str) -> Optional[str]:
    try:
        import asyncio
        from crawl4ai import AsyncWebCrawler  # type: ignore
    except Exception:  # noqa: BLE001 — not installed, or its browser is not: fall through
        return None

    async def go():
        async with AsyncWebCrawler() as crawler:
            result = await crawler.arun(url=url)
            md = getattr(result, "markdown", None)
            return getattr(md, "raw_markdown", None) or (md if isinstance(md, str) else None)
    try:
        return asyncio.run(go()) or None
    except Exception as exc:  # noqa: BLE001
        sys.stderr.write(f"[praxis-scrape] crawl4ai failed ({type(exc).__name__}); trying trafilatura\n")
        return None


def _trafilatura(html: str, url: str) -> Optional[str]:
    try:
        import trafilatura  # type: ignore
    except Exception:  # noqa: BLE001
        return None
    try:
        return trafilatura.extract(html, url=url, output_format="markdown", include_links=True,
                                   include_tables=True) or None
    except Exception:  # noqa: BLE001
        return None


def fetch_markdown(url: str, *, engines: Tuple[str, ...] = ("crawl4ai", "trafilatura", "stdlib")) -> Tuple[str, str, str]:
    """(markdown, engine, html). Tries engines in order; the stdlib one always answers."""
    html = ""
    if "crawl4ai" in engines:
        md = _crawl4ai(url)
        if md:
            try:
                html = fetch_html(url)
            except Exception:  # noqa: BLE001 — links are a bonus for --depth; the page already came back
                html = ""
            return md, "crawl4ai", html
    html = fetch_html(url)
    if "trafilatura" in engines:
        md = _trafilatura(html, url)
        if md:
            return md, "trafilatura", html
    return html_to_text(html)[0], "stdlib", html


def _slug(url: str) -> str:
    path = urlparse(url).path.strip("/") or "index"
    return re.sub(r"[^a-z0-9]+", "-", path.lower()).strip("-")[:80] or "index"


def scrape(
    url: str = typer.Argument(..., help="Page to fetch."),
    depth: int = typer.Option(0, "--depth", help="Follow same-site links this many hops."),
    max_pages: int = typer.Option(20, "--max-pages", help="Hard cap on pages fetched."),
    out: Optional[Path] = typer.Option(None, "--out", help="Directory: one <slug>.md per page."),
    no_browser: bool = typer.Option(False, "--no-browser", help="Skip Crawl4AI (static engines only)."),
) -> None:
    """Fetch a page (and optionally its same-site links) as clean markdown."""
    engines = ("trafilatura", "stdlib") if no_browser else ("crawl4ai", "trafilatura", "stdlib")
    queue: List[Tuple[str, int]] = [(url, 0)]
    seen = set()
    written: List[str] = []
    while queue and len(seen) < max_pages:
        page, hop = queue.pop(0)
        if page in seen:
            continue
        seen.add(page)
        try:
            md, engine, html = fetch_markdown(page, engines=engines)
        except Exception as exc:  # noqa: BLE001 — one bad page must not kill a crawl
            typer.echo(f"[praxis-scrape] {page}: {exc}", err=True)
            continue
        typer.echo(f"[praxis-scrape] {engine}: {page} ({len(md)} chars)", err=True)
        if out:
            out.mkdir(parents=True, exist_ok=True)
            target = out / f"{_slug(page)}.md"
            target.write_text(f"<!-- source: {page} · engine: {engine} -->\n\n{md}\n", encoding="utf-8")
            written.append(str(target))
        else:
            if len(seen) > 1:
                typer.echo(f"\n\n---\n<!-- {page} -->\n")
            typer.echo(md)
        if hop < depth and html:
            queue += [(link, hop + 1) for link in same_site_links(html, page) if link not in seen]
    if out:
        typer.echo("\n".join(written))
