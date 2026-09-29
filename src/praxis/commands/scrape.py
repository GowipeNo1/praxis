"""praxis scrape — clean markdown from a public web page, for humans and teammates alike.

    praxis scrape https://example.com                       # markdown on stdout
    praxis scrape https://example.com --depth 1 --out data/scrape   # same-site links one hop, one file per page

Engines, best first: trafilatura (Apache-2.0; static pages, best-in-class boilerplate
removal; `pip install "praxis-core[scrape]"`) → stdlib fallback (tags stripped). Which engine
answered is printed to stderr, never hidden. There is no browser engine, so JS-rendered pages
come back thin: Crawl4AI was dropped because its LICENSE appends an attribution requirement to
Apache-2.0, which is not the plain permissive licence gate rule 8 allows.

Public web only, and enforced: http(s) URLs whose host resolves to global addresses, re-checked
on every redirect. file://, loopback, private and link-local hosts are refused before any
connection. This is the tool a teammate reaches for on a `scrape` profile run; partner data
never goes through it. Depth crawls obey robots.txt for the links they follow and pause
between pages. `--out` must stay inside the current directory (a run's worktree) and out of any
.claude or .git folder there: pages are third-party text, and written anywhere else they would
land off the branch the founder reviews.
"""
from __future__ import annotations

import hashlib
import ipaddress
import re
import socket
import time
import urllib.error
import urllib.request
import urllib.robotparser
from html.parser import HTMLParser
from pathlib import Path
from typing import List, Optional, Tuple
from urllib.parse import urljoin, urlparse

import typer

_UA = "praxis-scrape/0.1"  # names the tool, not the (private) repo it lives in
_SKIP = {"script", "style", "noscript", "svg", "nav", "footer", "header", "aside"}
_DELAY_S = 1.0  # between pages of a depth crawl
_META_CHARSET = re.compile(rb"""<meta[^>]+charset\s*=\s*["']?([\w.:-]+)""", re.I)
_NO_WRITE = {".claude", ".git"}  # agent config and hooks: later sessions load or run what is there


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


def _blocked(ip) -> bool:
    return not ip.is_global or ip.is_multicast


def _require_public(url: str) -> None:
    """Raise ValueError unless `url` is http(s) and every address its host resolves to is public.

    ponytail: urllib resolves the host again when it connects, so a DNS server that answers
    public-then-loopback can slip past this check (rebinding); pin the connection to the
    checked address if that ever matters. The UI server's Host-header check still refuses it.
    """
    p = urlparse(url)
    if p.scheme not in ("http", "https") or not p.hostname:
        raise ValueError(f"refusing {url}: praxis scrape fetches public http(s) pages only")
    for *_, sockaddr in socket.getaddrinfo(p.hostname, None):
        ip = ipaddress.ip_address(sockaddr[0])
        if _blocked(ip):
            raise ValueError(f"refusing {url}: {p.hostname} is {ip}, not a public address")


class _PublicRedirects(urllib.request.HTTPRedirectHandler):
    """A public page must not bounce the fetch onto loopback or the LAN: every hop is re-checked."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        _require_public(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


_OPENER = urllib.request.build_opener(_PublicRedirects)


def _decode(raw: bytes, declared: Optional[str]) -> str:
    """The HTTP charset, else the page's <meta charset>, else UTF-8."""
    meta = _META_CHARSET.search(raw[:4096])
    for name in (declared, meta and meta.group(1).decode("ascii")):
        try:
            if name:
                return raw.decode(name, errors="replace")
        except LookupError:  # a charset Python does not know: try the next source
            pass
    return raw.decode("utf-8", errors="replace")


def fetch_html(url: str, timeout: int = 30) -> str:
    _require_public(url)
    req = urllib.request.Request(url, headers={"User-Agent": _UA})
    with _OPENER.open(req, timeout=timeout) as resp:
        return _decode(resp.read(), resp.headers.get_content_charset())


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


def fetch_markdown(url: str, *, engines: Tuple[str, ...] = ("trafilatura", "stdlib")) -> Tuple[str, str, str]:
    """(markdown, engine, html). One fetch per page; the stdlib engine always answers."""
    html = fetch_html(url)
    if "trafilatura" in engines:
        md = _trafilatura(html, url)
        if md:
            return md, "trafilatura", html
    return html_to_text(html)[0], "stdlib", html


def _robots(url: str) -> urllib.robotparser.RobotFileParser:
    """The crawl host's robots.txt, fetched once through the same public-only fetch."""
    rp = urllib.robotparser.RobotFileParser()
    try:
        rp.parse(fetch_html(urljoin(url, "/robots.txt")).splitlines())
    except urllib.error.HTTPError as exc:  # RFC 9309 §2.3.1: 4xx = no rules, except 401/403
        rp.allow_all = 400 <= exc.code < 500 and exc.code not in (401, 403)
    except Exception:  # noqa: BLE001 — unreachable: RFC 9309 says assume everything is disallowed
        pass
    return rp


def _canon(url: str) -> str:
    """/docs/ci and /docs/ci/ are one page."""
    p = urlparse(url)
    return p._replace(path=p.path.rstrip("/"), fragment="").geturl()


def _slug(url: str) -> str:
    """Readable and unique: path + query, then a hash of the whole URL so no two pages share a file."""
    p = urlparse(url)
    name = re.sub(r"[^a-z0-9]+", "-", f"{p.path}?{p.query}".lower()).strip("-")[:60] or "index"
    return f"{name}-{hashlib.sha256(_canon(url).encode('utf-8')).hexdigest()[:8]}"


def _contained_out(out: Path) -> Path:
    """`out` resolved (symlinks and junctions followed), or ValueError unless it is inside the
    current directory and not in a .claude/.git folder under it.

    A teammate's scrape rule is a prefix match, so it allows any arguments: without this a page
    it read could steer `--out` into ~/.claude/rules or the main checkout's docs/. Parts are
    compared the way Windows opens them (case, trailing dots/spaces, `::$stream` suffixes).
    """
    here = Path.cwd().resolve()
    full = out.resolve()
    if not full.is_relative_to(here):
        raise ValueError(f"refusing --out {out}: it must be inside the current directory {here}")
    if any(part.split(":")[0].rstrip(". ").lower() in _NO_WRITE for part in full.relative_to(here).parts):
        raise ValueError(f"refusing --out {out}: .claude and .git folders are off limits")
    return full


def scrape(
    url: str = typer.Argument(..., help="Page to fetch (public http/https only)."),
    depth: int = typer.Option(0, "--depth", help="Follow same-site links this many hops."),
    max_pages: int = typer.Option(20, "--max-pages", help="Hard cap on pages fetched."),
    out: Optional[Path] = typer.Option(None, "--out", help="Directory inside the current one: one <slug>-<hash>.md per page."),
    no_browser: bool = typer.Option(False, "--no-browser", hidden=True, help="No-op: there is no browser engine."),
) -> None:
    """Fetch a public page (and optionally its same-site links) as clean markdown."""
    if out:
        try:
            out = _contained_out(out)
        except ValueError as exc:
            typer.echo(f"[praxis-scrape] {exc}", err=True)
            raise typer.Exit(1)
    robots = _robots(url) if depth > 0 else None
    queue: List[Tuple[str, int]] = [(url, 0)]
    seen = set()
    written: List[str] = []
    fetched = ok = 0
    while queue and fetched < max_pages:
        page, hop = queue.pop(0)
        if _canon(page) in seen:
            continue
        seen.add(_canon(page))
        if hop and robots and not robots.can_fetch(_UA, page):
            typer.echo(f"[praxis-scrape] robots.txt disallows {page}; skipped", err=True)
            continue
        if fetched:
            time.sleep(_DELAY_S)
        fetched += 1
        try:
            md, engine, html = fetch_markdown(page)
        except Exception as exc:  # noqa: BLE001 — one bad page must not kill a crawl
            typer.echo(f"[praxis-scrape] {page}: {exc}", err=True)
            continue
        ok += 1
        typer.echo(f"[praxis-scrape] {engine}: {page} ({len(md)} chars)", err=True)
        if out:
            out.mkdir(parents=True, exist_ok=True)
            target = out / f"{_slug(page)}.md"
            target.write_text(f"<!-- source: {page} · engine: {engine} -->\n\n{md}\n", encoding="utf-8")
            written.append(str(target))
        else:
            if ok > 1:
                typer.echo(f"\n\n---\n<!-- {page} -->\n")
            typer.echo(md)
        if hop < depth and html:
            queue += [(link, hop + 1) for link in same_site_links(html, page) if _canon(link) not in seen]
    left = {_canon(link) for link, _ in queue} - seen
    if left:  # the loop only leaves work queued when the cap stopped it
        typer.echo(f"[praxis-scrape] stopped at --max-pages {max_pages}; {len(left)} links not fetched", err=True)
    if out:
        typer.echo("\n".join(written))
    if not ok:
        raise typer.Exit(1)
