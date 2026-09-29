"""praxis scrape: the stdlib extractor, same-site link discovery, the engine chain, the public-web-only
guard and the crawl itself (no network: fetches are faked, or refused before they connect)."""
import re
import threading
import urllib.error
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest
import typer
from typer.testing import CliRunner

from praxis.commands import scrape

ROOT = Path(__file__).resolve().parents[1]

HTML = """<html><head><title>T</title><style>.x{}</style><script>var a=1</script></head>
<body><nav><a href="/nav">nav</a></nav>
<h1>Company handbook</h1><p>Deploys require a green CI run.</p>
<ul><li><a href="/docs/ci">CI</a></li><li><a href="https://other.example/x">other</a></li>
<li><a href="/docs/ci#frag">CI again</a></li></ul>
<footer>footer text</footer></body></html>"""


def test_stdlib_text_drops_scripts_styles_and_chrome():
    text, links = scrape.html_to_text(HTML)
    assert "Company handbook" in text and "Deploys require a green CI run." in text
    assert "var a=1" not in text and ".x{}" not in text and "footer text" not in text and "nav" not in text.lower()
    assert "/docs/ci" in links


def test_same_site_links_are_absolute_deduped_and_on_host():
    links = scrape.same_site_links(HTML, "https://acme.example/handbook")
    # nav links count: on a docs site they are the site map. Off-host and #fragment duplicates do not.
    assert links == ["https://acme.example/nav", "https://acme.example/docs/ci"]


def test_engine_chain_ends_at_stdlib_and_says_which_answered(monkeypatch):
    monkeypatch.setattr(scrape, "fetch_html", lambda url, timeout=30: HTML)
    md, engine, html = scrape.fetch_markdown("https://acme.example/handbook", engines=("stdlib",))
    assert engine == "stdlib" and "Deploys require a green CI run." in md and html == HTML


def test_trafilatura_absence_falls_through(monkeypatch):
    monkeypatch.setattr(scrape, "fetch_html", lambda url, timeout=30: HTML)
    monkeypatch.setattr(scrape, "_trafilatura", lambda html, url: None)
    md, engine, _ = scrape.fetch_markdown("https://acme.example/handbook")
    assert engine == "stdlib" and "Company handbook" in md


def test_each_page_is_fetched_once_by_a_static_engine(monkeypatch):
    calls = []
    monkeypatch.setattr(scrape, "fetch_html", lambda url, timeout=30: calls.append(url) or HTML)
    # a browser engine, were one wired back in, would fetch the page a second time and keep 404 bodies
    monkeypatch.setattr(scrape, "_crawl4ai", lambda url: "# rendered elsewhere", raising=False)
    md, engine, _ = scrape.fetch_markdown("https://acme.example/handbook")
    assert engine in ("trafilatura", "stdlib") and calls == ["https://acme.example/handbook"]


@pytest.mark.parametrize("url", [
    "file:///C:/Users/someone/.praxis/teammate_runs.jsonl",
    "data:text/html,<p>hi</p>",
    "ftp://127.0.0.1:9/x",
    "http://127.0.0.1:9/api/runs",
    "http://localhost:9/",
    "http://[::1]:9/",
    "http://[::ffff:127.0.0.1]:9/",
    "http://0.0.0.0:9/",
    "http://10.0.0.5:9/",
    "http://169.254.169.254:9/latest/meta-data/",
])
def test_fetch_refuses_anything_but_public_http(url):
    with pytest.raises(ValueError, match="public"):
        scrape.fetch_html(url, timeout=1)


def test_a_redirect_onto_a_private_host_is_refused(monkeypatch):
    hits = []

    class Redirect(BaseHTTPRequestHandler):
        def do_GET(self):
            hits.append(self.path)
            self.send_response(302)
            self.send_header("Location", f"http://[::1]:{port}/secret")
            self.end_headers()

        def log_message(self, *args):
            pass

    srv = ThreadingHTTPServer(("127.0.0.1", 0), Redirect)
    port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    # stand-in for "a public host": let IPv4 loopback through so the first hop reaches the test server
    monkeypatch.setattr(scrape, "_blocked", lambda ip: ip.version == 6)
    try:
        with pytest.raises(ValueError, match="public"):
            scrape.fetch_html(f"http://127.0.0.1:{port}/", timeout=5)
    finally:
        srv.shutdown()
        srv.server_close()
    assert hits == ["/"]


def test_meta_charset_is_honoured_when_the_header_has_none():
    text = "Café policy – naïve résumés"
    assert text in scrape._decode(f'<meta charset="windows-1252"><p>{text}</p>'.encode("cp1252"), None)
    legacy = f'<meta http-equiv="Content-Type" content="text/html; charset=windows-1252"><p>{text}'
    assert text in scrape._decode(legacy.encode("cp1252"), None)
    assert scrape._decode("é".encode("utf-8"), "utf-8") == "é"  # the HTTP header wins when it names one
    assert scrape._decode(b"ok", "x-no-such-charset") == "ok"  # an unknown codec falls back, never crashes


def test_user_agent_names_the_tool_not_the_private_repo():
    assert "github" not in scrape._UA.lower() and "://" not in scrape._UA


def test_install_hint_names_this_distribution_and_the_extra_is_plainly_permissive():
    toml = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    name = re.search(r'^name = "([^"]+)"', toml, re.M).group(1)
    assert f'pip install "{name}[scrape]"' in scrape.__doc__
    # Crawl4AI's LICENSE appends an attribution requirement to Apache-2.0: not plain permissive (gate rule 8)
    assert "crawl4ai" not in re.search(r"^scrape = \[(.*)\]", toml, re.M).group(1)


def test_every_install_hint_names_this_distribution_not_the_unrelated_pypi_praxis():
    # `pip install praxis[...]` pulls a different PyPI project whatever this repo declares
    toml = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    name = re.search(r'^name = "([^"]+)"', toml, re.M).group(1)
    bare = [f"{f.relative_to(ROOT)}:{n}" for f in (ROOT / "src").rglob("*.py")
            for n, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1)
            if re.search(r"(?<![\w-])praxis\[", line)]
    assert bare == []
    for rel, extra in (("compiler/providers/tree_sitter.py", "code"), ("compiler/providers/source.py", "code"),
                       ("compiler/registry.py", "code"), ("brain/hardware_signing.py", "hardware")):
        assert f"{name}[{extra}]" in (ROOT / "src" / "praxis" / rel).read_text(encoding="utf-8"), rel


SITE = {
    "https://acme.example/": ('<a href="/list?page=1">1</a><a href="/list?page=2">2</a><a href="/docs/ci">ci</a>'
                              '<a href="/docs/ci/">ci again</a><a href="/gone">dead</a><a href="/private/x">p</a>'),
    "https://acme.example/list?page=1": "<p>page one</p>",
    "https://acme.example/list?page=2": "<p>page two</p>",
    "https://acme.example/docs/ci": "<p>ci docs</p>",
    "https://acme.example/docs/ci/": "<p>ci docs</p>",
    "https://acme.example/private/x": "<p>private</p>",
    "https://acme.example/robots.txt": "User-agent: *\nDisallow: /private/\n",
}


def _fake_site(monkeypatch):
    fetched, naps = [], []

    def fetch(url, timeout=30):
        if not url.endswith("/robots.txt"):
            fetched.append(url)
        if url not in SITE:
            raise urllib.error.HTTPError(url, 404, "Not Found", {}, None)
        return SITE[url]

    monkeypatch.setattr(scrape, "fetch_html", fetch)
    monkeypatch.setattr(scrape.time, "sleep", naps.append)
    return fetched, naps


def _run(*args):
    app = typer.Typer()
    app.command()(scrape.scrape)
    return CliRunner().invoke(app, list(args))


def test_depth_crawl_writes_one_distinct_file_per_page_and_is_polite(monkeypatch, tmp_path):
    fetched, naps = _fake_site(monkeypatch)
    monkeypatch.chdir(tmp_path)
    res = _run("https://acme.example/", "--depth", "1", "--out", str(tmp_path))
    assert res.exit_code == 0, res.output
    # /docs/ci/ is /docs/ci; robots.txt disallows /private/; /gone 404s and leaves no file
    assert fetched == ["https://acme.example/", "https://acme.example/list?page=1",
                       "https://acme.example/list?page=2", "https://acme.example/docs/ci", "https://acme.example/gone"]
    assert "robots.txt disallows https://acme.example/private/x" in res.stderr
    files = sorted(tmp_path.glob("*.md"))
    sources = sorted(re.search(r"source: (\S+)", f.read_text(encoding="utf-8")).group(1) for f in files)
    assert sources == ["https://acme.example/", "https://acme.example/docs/ci",
                       "https://acme.example/list?page=1", "https://acme.example/list?page=2"]
    assert sorted(res.stdout.split()) == [str(f) for f in files]
    assert len(naps) == len(fetched) - 1 and min(naps) >= 1
    assert "--max-pages" not in res.stderr  # the queue ran dry: nothing to report


def test_max_pages_caps_the_crawl_and_stdout_mode_marks_each_page(monkeypatch):
    fetched, _ = _fake_site(monkeypatch)
    res = _run("https://acme.example/", "--depth", "1", "--max-pages", "2")
    assert res.exit_code == 0, res.output
    assert fetched == ["https://acme.example/", "https://acme.example/list?page=1"]
    assert "<!-- https://acme.example/list?page=1 -->" in res.stdout and "page one" in res.stdout
    # the cap is never silent: page=2, /docs/ci (+ its trailing-slash twin), /gone and /private/x were left
    assert "stopped at --max-pages 2; 4 links not fetched" in res.stderr


def test_a_single_page_is_not_throttled_or_robots_checked(monkeypatch):
    fetched, naps = _fake_site(monkeypatch)
    assert _run("https://acme.example/private/x").exit_code == 0
    assert fetched == ["https://acme.example/private/x"] and naps == []


def test_robots_txt_errors_follow_rfc_9309(monkeypatch):
    for code, allowed in ((404, True), (403, False), (503, False)):
        def fail(url, timeout=30, code=code):
            raise urllib.error.HTTPError(url, code, "x", {}, None)
        monkeypatch.setattr(scrape, "fetch_html", fail)
        assert scrape._robots("https://acme.example/").can_fetch(scrape._UA, "https://acme.example/a") is allowed


def test_a_refused_url_fails_loudly_and_prints_nothing():
    res = _run("file:///C:/Users/someone/secret.txt")
    assert res.exit_code == 1 and "public" in res.stderr and res.stdout == ""


def _worktree(monkeypatch, tmp_path):
    """cwd = a teammate run's worktree, which itself lives under the main checkout's .claude/."""
    wt = tmp_path / "repo" / ".claude" / "worktrees" / "praxis-x"
    wt.mkdir(parents=True)
    monkeypatch.chdir(wt)
    return wt


@pytest.mark.parametrize("where", [
    lambda tmp, wt: str(tmp / "home" / ".claude" / "rules"),  # absolute, outside the worktree
    lambda tmp, wt: "../../../docs",                            # the main checkout's docs/, sealed by build
    lambda tmp, wt: ".claude/rules",                            # the run's own agent config
    lambda tmp, wt: ".CLAUDE./skills",                          # same folder on Windows
    lambda tmp, wt: "data/../.git/hooks",
])
def test_out_outside_the_worktree_or_into_agent_config_is_refused_before_any_fetch(monkeypatch, tmp_path, where):
    fetched, _ = _fake_site(monkeypatch)
    wt = _worktree(monkeypatch, tmp_path)
    res = _run("https://acme.example/", "--out", where(tmp_path, wt))
    assert res.exit_code == 1 and "refusing --out" in res.stderr and res.stdout == ""
    assert fetched == [] and list(tmp_path.rglob("*.md")) == []


def test_out_inside_the_worktree_is_allowed(monkeypatch, tmp_path):
    _fake_site(monkeypatch)
    wt = _worktree(monkeypatch, tmp_path)
    res = _run("https://acme.example/docs/ci", "--out", "data/scrape")
    assert res.exit_code == 0, res.output
    assert [f.parent for f in tmp_path.rglob("*.md")] == [wt / "data" / "scrape"]
