"""praxis scrape: the stdlib extractor, same-site link discovery, and the engine chain (no network)."""
from praxis.commands import scrape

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


def test_crawl4ai_absence_falls_through(monkeypatch):
    monkeypatch.setattr(scrape, "fetch_html", lambda url, timeout=30: HTML)
    monkeypatch.setattr(scrape, "_crawl4ai", lambda url: None)
    monkeypatch.setattr(scrape, "_trafilatura", lambda html, url: None)
    md, engine, _ = scrape.fetch_markdown("https://acme.example/handbook")
    assert engine == "stdlib" and "Company handbook" in md
