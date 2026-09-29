"""The bot UI page (brain/ui/index.html) in a real browser, against a stub API.

The stub is a stdlib server on 127.0.0.1:0 that serves the real page and canned
JSON, and records every request. Nothing here runs claude, pushes, or talks to a
real `praxis bot ui` — the page's own behaviour is what is under test: one click
is one paid request, the free brain Q&A never turns into a paid run, and the
page never claims nothing left the machine when it cannot know that.
"""
import json
import queue
import re
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

from praxis.brain.bots import slug as bot_slug

sync_api = pytest.importorskip("playwright.sync_api")

PAGE = Path(__file__).resolve().parents[1] / "src" / "praxis" / "brain" / "ui" / "index.html"
NOW = "2026-09-26T10:00:00+00:00"


def bot(name, memory=None, color="teal"):
    return {"name": name, "job": f"{name} does {name.lower()} things.", "profiles": ["web"], "memory": memory or [],
            "color": color, "created": NOW, "ships": True, "slug": bot_slug(name)}  # GET /api/bots sends the slug


def run(rid, bot_name="Engineer", status="done", **kw):
    r = {"id": rid, "bot": bot_name, "task": "tidy the readme", "status": status, "queued": NOW, "started": NOW,
         "finished": NOW, "result": {"ok": True, "report": "did it", "branch": f"praxis/{rid}", "worktree": f"/wt/{rid}",
                                     "commits": 0, "turns": 3, "cost_usd": 0.12},
         "events": [], "source": "praxis bot ui", "hops": 0, "pr_url": "", "learned": [], "handoffs": [],
         "handoff_runs": [], "ships": True, "proposed_by": "", "error_kind": ""}
    r.update(kw)
    return r


class Stub:
    def __init__(self):
        self.brain = {"claims": 3, "entities": 1, "models": ["fake:1b"], "model": None, "tasks_enabled": True,
                      "repo_path": "/x/repo"}
        self.bots = [bot("Engineer"), bot("Researcher", color="violet")]
        self.runs, self.routines, self.watches, self.sessions = [], [], [], []
        self.playbooks = {}  # session id -> (delay, payload)
        self.catalog = {"categories": ["Sales"], "bots": []}
        self.spend = {"today_usd": 1.5, "by_bot": {"Engineer": 1.5}, "daily_cap_usd": 20.0, "max_concurrent": 2,
                      "running": 0}
        self.connected = {"servers": [{"name": "exa", "status": "connected", "personal": False}], "github_token": True}
        self.replies = {}  # POST path -> (status, payload, delay)
        self.get_delays = {}  # GET path -> delay
        self.posts, self.gets, self.raw_gets = [], [], []
        self.sse = queue.Queue()

    def posted(self, path):
        return [b for p, b in self.posts if p == path]


def handler_for(stub):
    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _send(self, payload, code=200, ctype="application/json"):
            body = payload if isinstance(payload, bytes) else json.dumps(payload).encode()
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):  # noqa: N802
            path = self.path.split("?")[0]
            stub.gets.append(path)
            stub.raw_gets.append(self.path)
            time.sleep(stub.get_delays.get(path, 0))
            if path == "/":
                return self._send(PAGE.read_bytes(), ctype="text/html; charset=utf-8")
            if path == "/api/ask":
                return self._stream()
            m = re.fullmatch(r"/api/sessions/([^/]+)/playbook", path)
            if m:
                delay, payload = stub.playbooks[m.group(1)]
                time.sleep(delay)
                return self._send(payload)
            m = re.fullmatch(r"/api/runs/([^/]+)", path)
            if m:  # one run in full, with its feed
                found = next((r for r in stub.runs if r["id"] == m.group(1)), None)
                return self._send(found) if found else self._send({"error": "no such run"}, 404)
            runs = ([{k: v for k, v in r.items() if k != "events"} for r in stub.runs]
                    if "events=0" in self.path else stub.runs)  # the list poll leaves every feed out
            table = {"/api/brain": stub.brain, "/api/bots": stub.bots, "/api/runs": runs,
                     "/api/routines": stub.routines, "/api/catalog": stub.catalog, "/api/watch": stub.watches,
                     "/api/sessions": stub.sessions, "/api/spend": stub.spend, "/api/connected": stub.connected}
            self._send(table[path]) if path in table else self._send({"error": "not found"}, 404)

        def _stream(self):
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.end_headers()
            while True:
                try:
                    item = stub.sse.get(timeout=15)
                except queue.Empty:
                    return
                if item is None:  # drop the connection without a 'done'
                    return
                raw = item if isinstance(item, str) else f"event: {item[0]}\ndata: {json.dumps(item[1])}\n\n"
                self.wfile.write(raw.encode())
                self.wfile.flush()
                if not isinstance(item, str) and item[0] == "done":
                    return

        def do_POST(self):  # noqa: N802
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
            stub.posts.append((self.path, body))
            status, payload, delay = stub.replies.get(self.path, (200, None, 0))
            time.sleep(delay)
            if payload is None:
                payload = self._default(body)
            self._send(payload, status)

        def _default(self, body):
            if self.path == "/api/do":
                return run(f"n{len(stub.posts)}", body.get("bot") or "", "queued")
            if self.path == "/api/routines/pause":
                stub.spend = {**stub.spend, "routines_paused": bool(body.get("paused"))}
                return {"paused": bool(body.get("paused"))}
            if self.path == "/api/teach":
                return {"routine": {"id": "rt", "bot": body.get("bot"), "task": "t", "every": body.get("every")},
                        "run": None}
            if self.path == "/api/bots":
                return {"bot": bot("Sales Outbound"), "routine": None} if body.get("template") else bot(body.get("name") or "X")
            m = re.fullmatch(r"/api/runs/([^/]+)/(\w+)", self.path)
            if m:
                new = {"cancel": "cancelled", "start": "queued", "dismiss": "dismissed", "discard": "discarded",
                       "approve": "shipped"}[m.group(2)]
                old = next((r for r in stub.runs if r["id"] == m.group(1)), run(m.group(1)))
                return {**old, "status": new}
            return {}
    return H


@pytest.fixture(scope="module")
def browser():
    with sync_api.sync_playwright() as p:
        try:
            b = p.chromium.launch()
        except Exception as exc:  # noqa: BLE001 — no browser installed: nothing to drive
            pytest.skip(f"chromium unavailable: {exc}")
        yield b
        b.close()


# Chromium refuses to load these (net::ERR_UNSAFE_PORT), and port 0 can hand one out where the OS's
# dynamic range starts at 1025, as it does on this Windows machine.
CHROMIUM_UNSAFE_PORTS = {1719, 1720, 1723, 2049, 3659, 4045, 4190, 5060, 5061, 6000, 6566,
                         6665, 6666, 6667, 6668, 6669, 6679, 6697, 10080}


def _stub_server(stub):
    while True:
        httpd = ThreadingHTTPServer(("127.0.0.1", 0), handler_for(stub))
        if httpd.server_address[1] not in CHROMIUM_UNSAFE_PORTS:
            return httpd
        httpd.server_close()


@pytest.fixture
def ui(browser):
    stub = Stub()
    httpd = _stub_server(stub)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    ctx = browser.new_context(reduced_motion="reduce")
    page = ctx.new_page()
    page.set_default_timeout(5000)
    errors = []
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    stub.url = f"http://127.0.0.1:{httpd.server_address[1]}/"
    yield stub, page
    stub.sse.put(None)
    ctx.close()
    httpd.shutdown()
    assert not errors, f"the page threw: {errors}"


def open_page(stub, page, bot_name=None):
    page.goto(stub.url)
    page.wait_for_selector(".bot-row .name")
    if bot_name:
        page.locator(".bot-row", has=page.locator(".name", has_text=re.compile(f"^{bot_name}$"))).click()
        page.wait_for_function("n => document.querySelector('#who .t')?.textContent === n", arg=bot_name)


def wait_for(cond, seconds=5.0):
    end = time.time() + seconds
    while time.time() < end:
        if cond():
            return True
        time.sleep(0.05)
    return cond()


# ── one click, one paid request (finding 29) ────────────────────────────────
def test_double_clicking_do_it_again_starts_one_run(ui):
    stub, page = ui
    stub.runs = [run("r1")]
    stub.replies["/api/do"] = (202, None, 0.5)
    open_page(stub, page, "Engineer")
    page.get_by_role("button", name="Do it again").dblclick()
    page.wait_for_selector("text=Started")
    time.sleep(0.6)
    assert len(stub.posted("/api/do")) == 1


def test_double_clicking_teach_it_creates_one_routine(ui):
    stub, page = ui
    stub.replies["/api/teach"] = (201, None, 0.5)
    open_page(stub, page, "Engineer")
    page.click("#teachBtn")
    page.fill("#tName", "Weekly")
    page.fill("#tSteps", "pull numbers")
    page.dblclick("#tSave")
    assert wait_for(lambda: not page.locator("#tdlg[open]").count())
    assert len(stub.posted("/api/teach")) == 1


def test_double_clicking_create_makes_one_bot(ui):
    stub, page = ui
    stub.replies["/api/bots"] = (201, None, 0.5)
    open_page(stub, page)
    page.click("#newbot")
    page.fill("#bName", "Sales Outbound")
    page.fill("#bJob", "Pipeline.")
    page.dblclick("#bSave")
    assert wait_for(lambda: not page.locator("#dlg[open]").count())
    assert len(stub.posted("/api/bots")) == 1


# ── the brain Q&A stream (findings 61, 62, 63) ─────────────────────────────
ANSWER = {"question": "q", "refused": False, "refusal": "", "answer": "Migrations need the DBA.",
          "evidence": [{"statement": "Schema migrations require approval from the DBA.", "object": "approval from the DBA",
                        "evidence_url": "docs/handbook.md#L12"}]}


def ask(page, text):
    page.fill("#q", text)
    page.press("#q", "Enter")


def test_turning_think_off_mid_stream_still_renders_the_evidence(ui):
    stub, page = ui
    open_page(stub, page)
    page.click("#mThink")
    ask(page, "who approves migrations?")
    for item in (("status", {"text": "Scanning"}), ("answer", ANSWER), ("status", {"text": "Thinking with fake:1b"}),
                 ("token", {"text": "The DBA does."})):
        stub.sse.put(item)
    page.wait_for_selector(".prose.stream", state="attached")
    page.wait_for_function("document.querySelector('.prose')?.textContent.includes('The DBA does.')")
    page.click("#mThink")  # Think off while the model is still talking
    stub.sse.put(("done", {}))
    page.wait_for_selector(".evc")
    assert page.locator(".note", has_text="evidence below is authoritative").count() == 1
    assert page.locator(".prose.stream").count() == 0


def test_leaving_the_brain_mid_answer_does_not_block_bots_or_lose_the_question(ui):
    stub, page = ui
    open_page(stub, page)
    ask(page, "who approves migrations?")
    stub.sse.put(("status", {"text": "Scanning"}))
    page.wait_for_selector(".status .shimmer")
    page.locator(".bot-row", has=page.locator(".name", has_text=re.compile("^Engineer$"))).click()
    ask(page, "tidy the readme")
    assert wait_for(lambda: len(stub.posted("/api/do")) == 1), "a bot task was blocked by the brain stream"
    page.locator(".bot-row", has=page.locator(".name", has_text="Company brain")).click()
    assert page.locator(".msg.user", has_text="who approves migrations?").count() == 1
    stub.sse.put(("answer", ANSWER))
    stub.sse.put(("done", {}))
    page.wait_for_selector(".evc")


def test_a_dropped_stream_frees_the_composer_and_does_not_re_ask(ui):
    stub, page = ui
    open_page(stub, page)
    ask(page, "who approves migrations?")
    stub.sse.put("retry: 100\n\n")  # a reconnecting EventSource would come back within 100 ms
    stub.sse.put(None)
    page.wait_for_function("!document.querySelector('.shimmer')")
    time.sleep(0.8)
    assert stub.gets.count("/api/ask") == 1
    page.fill("#q", "again")
    assert page.is_enabled("#send")


# ── teach + watch (findings 64, 65, 92) ────────────────────────────────────
def test_teach_after_watch_posts_the_bot_the_dialog_names(ui):
    stub, page = ui
    stub.watches = [{"bot": "Researcher", "started": NOW}]
    stub.replies["/api/watch/stop"] = (200, {"bot": "Researcher", "name": "Weekly", "steps": ["pull numbers"],
                                             "sessions": [{"id": "s", "project": "p", "actions": 2}]}, 0.6)
    open_page(stub, page, "Researcher")
    page.click("#watchBtn")
    page.locator(".bot-row", has=page.locator(".name", has_text=re.compile("^Engineer$"))).click()
    page.wait_for_selector("#tdlg[open]")
    assert page.text_content("#tBot") == "Researcher"
    page.uncheck("#tNow")
    page.click("#tSave")
    assert wait_for(lambda: stub.posted("/api/teach"))
    assert stub.posted("/api/teach")[0]["bot"] == "Researcher"


def test_a_failed_watch_stop_resyncs_the_button(ui):
    stub, page = ui
    stub.watches = [{"bot": "Engineer", "started": NOW}]
    open_page(stub, page, "Engineer")
    page.wait_for_selector("#watchBtn.rec")
    stub.replies["/api/watch/stop"] = (400, {"error": "Engineer was not watching"}, 0)
    stub.watches = []  # the server restarted: it has no watches
    page.click("#watchBtn")
    page.wait_for_selector("#watchBtn:not(.rec)")
    assert "Watching" not in page.text_content("#watchBtn")


def test_picking_sessions_keeps_the_latest_pick_and_follows_its_name(ui):
    stub, page = ui
    stub.sessions = [{"id": "a", "project": "p", "first_prompt": "metrics", "actions": 2},
                     {"id": "b", "project": "p", "first_prompt": "deploy", "actions": 3}]
    stub.playbooks = {"a": (0.8, {"name": "Weekly metrics", "steps": ["pull numbers"], "sessions": [{"actions": 2}]}),
                      "b": (0.0, {"name": "Deploy", "steps": ["run deploy"], "sessions": [{"actions": 3}]})}
    stub.get_delays["/api/sessions"] = 0.3
    open_page(stub, page, "Engineer")
    page.click("#teachBtn")
    page.click("#tCancel")
    page.click("#teachBtn")  # reopened while the first session list is still loading
    page.wait_for_selector("#tFrom option[value=b]", state="attached")
    time.sleep(0.5)
    assert page.locator("#tFrom option").count() == 3
    page.select_option("#tFrom", "a")
    page.select_option("#tFrom", "b")
    time.sleep(1.1)  # session a's slow answer lands after b's
    assert page.input_value("#tName") == "Deploy" and page.input_value("#tSteps") == "run deploy"
    page.select_option("#tFrom", "")
    assert page.input_value("#tSteps") == "" and page.input_value("#tName") == ""


# ── reserved ids, consent, freshness (findings 66, 67, 87) ─────────────────
def test_bots_named_brain_or_explore_do_not_hijack_the_brain_or_the_gallery(ui):
    stub, page = ui
    stub.bots = [bot("Brain"), bot("Explore"), bot("Engineer")]
    open_page(stub, page)
    page.locator(".bot-row", has=page.locator(".name", has_text="Company brain")).click()
    ask(page, "who approves migrations?")
    assert wait_for(lambda: "/api/ask" in stub.gets)
    assert not stub.posted("/api/do"), "the free brain Q&A started a paid run"
    stub.sse.put(("done", {}))
    page.locator(".bot-row", has=page.locator(".name", has_text=re.compile("^Explore$"))).click()
    assert page.text_content("#who .t") == "Explore"


def test_add_to_team_does_not_schedule_a_routine_unless_asked(ui):
    stub, page = ui
    stub.catalog = {"categories": ["Sales"], "bots": [
        {"slug": "sales-outbound", "name": "Sales Outbound", "job": "Pipeline.", "category": "Sales", "color": "teal",
         "profiles": ["web"], "routine": {"every": "weekly", "task": "research accounts"}, "on_team": False}]}
    open_page(stub, page)
    page.click(".explore-row")
    page.wait_for_selector(".card-bot .rt input", state="attached")
    assert not page.is_checked(".card-bot .rt input")
    page.click("[data-add]")
    assert wait_for(lambda: stub.posted("/api/bots"))
    assert stub.posted("/api/bots")[0]["with_routine"] is False


def test_memory_learned_by_a_run_shows_up_without_a_reload(ui):
    stub, page = ui
    stub.runs = [run("r1", status="running", result=None)]
    open_page(stub, page, "Engineer")
    stub.bots = [bot("Engineer", memory=["prospects live in data/p.csv"]), bot("Researcher")]
    stub.runs = [run("r1")]
    page.wait_for_selector(".mem li:has-text('prospects live in data/p.csv')", timeout=9000)


# ── motion, drawer, keyboard (findings 88, 89, 90, 91) ─────────────────────
def test_reduced_motion_stops_pseudo_element_animations(ui):
    stub, page = ui
    open_page(stub, page)
    count = page.evaluate("getComputedStyle(document.querySelector('.bot-row .blob:not(.brain)'), '::before').animationIterationCount")
    assert count == "1"


def test_the_mobile_drawer_closes_on_escape_and_on_the_backdrop(ui):
    stub, page = ui
    page.set_viewport_size({"width": 375, "height": 812})
    open_page(stub, page)
    inert = "document.querySelector('aside').inert"
    assert page.evaluate(inert) is True
    page.click("#toggle")
    assert "side-open" in page.get_attribute("#app", "class") and page.evaluate(inert) is False
    page.keyboard.press("Escape")
    assert "side-open" not in page.get_attribute("#app", "class") and page.evaluate(inert) is True
    page.click("#toggle")
    page.mouse.click(350, 400)
    assert "side-open" not in page.get_attribute("#app", "class")


def test_keyboard_and_screen_reader_basics(ui):
    stub, page = ui
    stub.runs = [run("r1", handoffs=[{"bot": "Researcher", "task": "find three accounts"}], handoff_runs=["p1"]),
                 run("p1", "Researcher", "proposed", result=None, proposed_by="r1", task="find three accounts")]
    open_page(stub, page, "Engineer")
    assert page.get_attribute("#toast", "aria-live") == "polite"
    assert page.evaluate("document.querySelector('.hand').tagName") == "BUTTON"
    assert page.evaluate("[...document.querySelectorAll('#bColors > *')].every(x => x.tagName === 'BUTTON')")
    assert page.evaluate("document.querySelector('.chip.more').tagName") == "BUTTON"
    unlabeled = page.evaluate("""[...document.querySelectorAll('dialog label')].filter(l =>
        !l.querySelector('input,select,textarea') && !(l.htmlFor && document.getElementById(l.htmlFor))).map(l => l.textContent)""")
    assert unlabeled == []
    page.focus(".explore-row")
    page.keyboard.press("Enter")
    assert page.evaluate("document.activeElement.classList.contains('explore-row')")


def test_enter_that_confirms_an_ime_candidate_does_not_send(ui):
    stub, page = ui
    open_page(stub, page, "Engineer")
    page.fill("#q", "にほんご")
    page.evaluate("""document.getElementById('q').dispatchEvent(new KeyboardEvent('keydown',
        {key: 'Enter', keyCode: 229, isComposing: true, bubbles: true, cancelable: true}))""")
    time.sleep(0.4)
    assert not stub.posted("/api/do") and page.input_value("#q") == "にほんご"


# ── new server features in the contract ────────────────────────────────────
def test_stop_cancels_a_running_run(ui):
    stub, page = ui
    stub.runs = [run("r1", status="running", result=None)]
    open_page(stub, page, "Engineer")
    page.get_by_role("button", name="Stop").click()
    assert wait_for(lambda: stub.posted("/api/runs/r1/cancel"))


def test_a_proposed_hand_off_waits_for_start_or_dismiss(ui):
    stub, page = ui
    stub.runs = [run("r0", handoff_runs=["p1", "p2"]),
                 run("p1", "Researcher", "proposed", result=None, proposed_by="r0", source="hand-off from Engineer (run r0)"),
                 run("p2", "Researcher", "proposed", result=None, proposed_by="r0", task="another")]
    open_page(stub, page, "Researcher")
    card = page.locator("[data-run=p1]")
    card.get_by_role("button", name="Start").click()
    assert wait_for(lambda: stub.posted("/api/runs/p1/start"))
    page.locator("[data-run=p2]").get_by_role("button", name="Dismiss").click()
    assert wait_for(lambda: stub.posted("/api/runs/p2/dismiss"))
    assert not stub.posted("/api/do")


def test_review_says_keep_for_bots_that_do_not_ship(ui):
    stub, page = ui
    res = {"ok": True, "report": "r", "branch": "praxis/x", "worktree": "/wt/x", "commits": 1, "turns": 2, "cost_usd": 0.1}
    stub.runs = [run("r1", status="review", result=res, ships=False),
                 run("r2", status="review", result=res, ships=True, task="second")]
    stub.replies["/api/runs/r1/approve"] = (200, run("r1", status="kept", result=res, ships=False), 0)
    open_page(stub, page, "Engineer")
    assert page.locator("[data-run=r1] [data-act=approve]").text_content() == "Looks good, keep it"
    assert page.locator("[data-run=r2] [data-act=approve]").text_content() == "Looks good, ship it"
    page.click("[data-run=r1] [data-act=approve]")
    page.wait_for_selector("[data-run=r1] .status:has-text('Kept')")


def test_approve_errors_are_honest_about_what_left_the_machine(ui):
    stub, page = ui
    res = {"ok": True, "report": "r", "branch": "praxis/x", "worktree": "/wt/x", "commits": 1, "turns": 2, "cost_usd": 0.1}
    stub.runs = [run("r1", status="review", result=res)]
    stub.replies["/api/runs/r1/approve"] = (400, {"error": "Your local branch has 2 commit(s) not on origin/main; pushing "
                                                           "this run would publish them too. Push them first, or approve with force."}, 0)
    open_page(stub, page, "Engineer")
    page.click("[data-run=r1] [data-act=approve]")
    page.wait_for_selector("[data-run=r1] .err:has-text('nothing has left this machine')")
    stub.replies["/api/runs/r1/approve"] = (502, {"error": "the branch IS on origin but the PR could not be opened"}, 0)
    page.click("[data-run=r1] [data-act=force]")
    page.wait_for_selector("[data-run=r1] .err:has-text('IS on origin')")
    assert stub.posted("/api/runs/r1/approve")[-1] == {"force": True}
    assert "nothing has left this machine" not in page.text_content("[data-run=r1] .err")


def test_the_spend_chip_shows_today_against_the_cap(ui):
    stub, page = ui
    open_page(stub, page)
    page.wait_for_selector("#spend:has-text('$1.50')")
    assert "$20" in page.text_content("#spend")


def test_the_spend_chip_stays_hidden_when_the_server_reports_no_spend(ui):
    stub, page = ui
    stub.spend = None
    open_page(stub, page)
    time.sleep(0.3)
    assert page.is_hidden("#spend")


def test_forgetting_a_memory_item(ui):
    stub, page = ui
    stub.bots = [bot("Engineer", memory=["prospects live in data/p.csv"]), bot("Researcher")]
    open_page(stub, page, "Engineer")
    page.get_by_role("button", name="Forget prospects live in data/p.csv").click()
    assert wait_for(lambda: stub.posted("/api/bots/engineer/forget"))
    assert stub.posted("/api/bots/engineer/forget")[0] == {"note": "prospects live in data/p.csv"}


def test_why_a_run_stopped_is_spelled_out(ui):
    stub, page = ui
    stub.runs = [run("r1", status="failed", error_kind="usage_limit"),
                 run("r2", status="failed", error_kind="daily_cap", result=None, task="b"),
                 run("r3", status="cancelled", task="c"), run("r4", status="interrupted", task="d"),
                 run("r5", status="kept", task="e"), run("r6", status="dismissed", result=None, task="f"),
                 run("r7", status="failed", error_kind="harness", task="g")]
    open_page(stub, page, "Engineer")
    page.wait_for_selector("[data-run=r7]")
    text = {rid: page.text_content(f"[data-run={rid}] .status") for rid in ("r1", "r2", "r3", "r4", "r5", "r6", "r7")}
    assert text["r1"] == "Paused: subscription usage limit"
    assert "daily spend cap" in text["r2"]
    assert text["r3"].startswith("Stopped") and text["r4"].startswith("Interrupted")
    assert text["r5"].startswith("Kept") and text["r6"] == "Dismissed"
    # 'harness' is also what a run gets when claude never started: it must not say a paid run happened
    assert "harness" in text["r7"] and "after the run" not in text["r7"]


def test_done_runs_can_be_discarded_and_shipped_ones_need_not_be(ui):
    stub, page = ui
    stub.runs = [run("r1"), run("r2", status="shipped", pr_url="https://github.com/o/r/pull/1", task="b")]
    open_page(stub, page, "Engineer")
    page.click("[data-run=r1] [data-act=discard]")
    assert wait_for(lambda: stub.posted("/api/runs/r1/discard"))
    # approving removes the local worktree once the branch is on origin; a Discard here could only fail
    assert page.locator("[data-run=r2] [data-act=discard]").count() == 0


# ── second pass: identity, feed, memory, hand-offs, cap, layout, phones ─────
def test_bots_whose_names_share_no_ascii_keep_their_own_threads(ui):
    stub, page = ui
    stub.bots = [bot("営業"), bot("調査")]
    open_page(stub, page, "調査")
    ids = page.evaluate("[...document.querySelectorAll('.bot-row[data-id]')].map(b => b.dataset.id)")
    assert len(set(ids)) == len(ids) == 3
    ask(page, "tidy the readme")
    assert wait_for(lambda: stub.posted("/api/do"))
    assert stub.posted("/api/do")[0]["bot"] == "調査"


def test_the_live_feed_follows_the_newest_tool_calls_past_the_server_cap(ui):
    stub, page = ui

    def evs(a, b):
        return [{"tool": "Bash", "summary": f"e{i}", "ok": None if i == b - 1 else True, "at": NOW, "id": f"t{i}"}
                for i in range(a, b)]
    stub.runs = [run("r1", status="running", result=None, events=evs(0, 200))]
    open_page(stub, page, "Engineer")
    page.wait_for_function("document.querySelectorAll('[data-run=r1] .ev').length === 200")
    stub.runs = [run("r1", status="running", result=None, events=evs(50, 250))]  # the server trimmed the oldest 50
    rows = "[...document.querySelectorAll('[data-run=r1] .ev span')].map(s => s.textContent)"
    page.wait_for_function(f"{rows}.pop() === '→ e249'", timeout=6000)
    shown = page.evaluate(rows)
    assert len(shown) == 200 and shown[0] == "→ e50"
    live = "[...document.querySelectorAll('[data-run=r1] .ev.live span')].map(s => s.textContent)"
    assert page.evaluate(live) == ["→ e249"]


def test_every_remembered_note_can_be_seen_and_forgotten(ui):
    stub, page = ui
    stub.bots = [bot("Engineer", memory=[f"note {i}" for i in range(12)]), bot("Researcher")]
    open_page(stub, page, "Engineer")
    assert page.locator(".memwrap .forget").count() == 12  # every note the brief carries, not just the last five
    page.click(".memwrap summary")
    page.get_by_role("button", name="Forget note 0", exact=True).click()
    assert wait_for(lambda: stub.posted("/api/bots/engineer/forget"))
    assert stub.posted("/api/bots/engineer/forget")[0] == {"note": "note 0"}


def test_only_hand_offs_the_server_proposed_become_buttons(ui):
    stub, page = ui
    stub.runs = [run("r0", handoffs=[{"bot": "Researcher", "task": "compare X and Y"}, {"bot": "Nobody", "task": "do z"}],
                     handoff_runs=["p1"]),
                 run("p1", "Researcher", "proposed", result=None, proposed_by="r0", task="compare X and Y",
                     queued="2026-09-26T10:00:01+00:00"),
                 run("r9", hops=2, handoffs=[{"bot": "Researcher", "task": "one hop too far"}], task="deep",
                     queued="2026-09-26T10:00:02+00:00")]
    open_page(stub, page, "Engineer")
    page.wait_for_selector("[data-run=r9] .after")
    assert page.locator(".hand").count() == 1
    assert "compare X and Y" in page.text_content("[data-run=r0] .hand")
    after = page.text_content("[data-run=r0] .after")
    assert "not proposed" in after and "Nobody" in after
    assert page.locator("[data-run=r9] .hand").count() == 0
    assert "one hop too far" in page.text_content("[data-run=r9] .after")
    page.click("[data-run=r0] .hand")
    page.wait_for_function("document.querySelector('#who .t')?.textContent === 'Researcher'")
    page.wait_for_selector("[data-run=p1] [data-act=start]")


def test_a_zero_daily_cap_reads_as_runs_off_not_as_no_cap(ui):
    stub, page = ui
    stub.spend = {"today_usd": 0.0, "by_bot": {}, "daily_cap_usd": 0.0, "max_concurrent": 2, "running": 0}
    open_page(stub, page)
    page.wait_for_selector("#spend.bad")
    assert "$0" in page.text_content("#spend") and "runs off" in page.text_content("#spend")


def test_a_tall_thread_scrolls_in_place_and_brain_tokens_never_move_it(ui):
    stub, page = ui
    page.set_viewport_size({"width": 1280, "height": 720})
    long = {"ok": True, "report": "\n\n".join(f"paragraph {i}" for i in range(12)), "branch": "", "worktree": "",
            "commits": 0, "turns": 1, "cost_usd": 0.01}
    stub.runs = [run(f"r{i}", task=f"task {i}", result=long) for i in range(12)]
    open_page(stub, page)
    page.click("#mThink")
    ask(page, "who approves migrations?")
    stub.sse.put(("answer", ANSWER))
    page.wait_for_selector(".prose.stream", state="attached")
    page.locator(".bot-row", has=page.locator(".name", has_text=re.compile("^Engineer$"))).click()
    page.wait_for_function("document.querySelector('#who .t')?.textContent === 'Engineer'")
    # the header stays put and the thread scrolls inside #wrap, not the whole document
    assert page.evaluate("document.scrollingElement.scrollHeight <= innerHeight")
    assert page.evaluate("document.querySelector('.top').getBoundingClientRect().top") == 0
    assert page.evaluate("(w => w.scrollHeight > w.clientHeight)(document.getElementById('wrap'))")
    time.sleep(0.3)
    page.evaluate("document.getElementById('wrap').scrollTop = 0")
    for i in range(20):
        stub.sse.put(("token", {"text": f"w{i} "}))
    time.sleep(0.8)
    assert page.evaluate("document.getElementById('wrap').scrollTop") == 0, "brain tokens scrolled the Engineer thread"
    page.locator(".bot-row", has=page.locator(".name", has_text="Company brain")).click()
    page.wait_for_function("document.querySelector('.prose.stream')?.textContent.includes('w19')")
    stub.sse.put(("done", {}))


def test_on_a_phone_return_adds_a_line_and_only_the_send_button_sends(ui):
    stub, page = ui
    open_page(stub, page, "Engineer")
    page.set_viewport_size({"width": 375, "height": 812})
    page.fill("#q", "line one")
    page.press("#q", "Enter")  # a phone keyboard's return key
    page.keyboard.type("line two")
    time.sleep(0.3)
    assert not stub.posted("/api/do"), "return on a phone started a paid run"
    page.click("#send")
    assert wait_for(lambda: stub.posted("/api/do"))
    assert stub.posted("/api/do")[0]["task"] == "line one\nline two"


# ── third pass: review, busy, billing, cost, polling, header ────────────────
REVIEW = {"ok": True, "report": "r", "branch": "praxis/x", "worktree": "/wt/x", "commits": 1, "turns": 2, "cost_usd": 0.1,
          "cost_known": True, "api_key_source": "none"}
TOASTS = """window.toasts = []; new MutationObserver(() => toasts.push(document.getElementById('toast').textContent))
    .observe(document.getElementById('toast'), {childList: true, characterData: true, subtree: true})"""


def click_bot(page, name):
    page.locator(".bot-row", has=page.locator(".name", has_text=re.compile(f"^{name}$"))).click()


def test_the_review_card_lists_the_changed_files_and_says_merging_is_the_certification(ui):
    stub, page = ui
    stub.runs = [run("r1", status="review", result=REVIEW,
                     diffstat=" README.md       | 2 +-\n src/app.py      | 9 +++++++--\n 2 files changed")]
    open_page(stub, page, "Engineer")
    card = page.text_content("[data-run=r1] .card.review")
    assert "README.md" in card and "src/app.py" in card
    assert "merging" in card.lower() and "that is the certification" not in card


def test_a_busy_run_holds_approve_and_discard_and_a_409_never_says_nothing_left(ui):
    stub, page = ui
    stub.runs = [run("r1", status="review", result=REVIEW, busy=True),
                 run("r2", status="review", result=REVIEW, task="second")]
    stub.replies["/api/runs/r2/approve"] = (409, {"error": "an approve or discard for this run is already in "
                                                           "progress; it may be pushing now"}, 0)
    open_page(stub, page, "Engineer")
    for act in ("approve", "discard"):  # a reloaded tab: the first click may be pushing right now
        assert page.is_disabled(f"[data-run=r1] [data-act={act}]")
    assert "may be pushing" in page.text_content("[data-run=r1] .after")
    page.click("[data-run=r2] [data-act=approve]")
    page.wait_for_selector("[data-run=r2] .err:has-text('pushing')")
    assert "nothing has left this machine" not in page.text_content("[data-run=r2] .after")
    for act in ("approve", "discard"):
        assert page.is_disabled(f"[data-run=r2] [data-act={act}]")


def test_the_budget_is_called_soft_and_billing_comes_from_the_run(ui):
    stub, page = ui
    stub.runs = [run("r0", status="running", result=None, task="live"),
                 run("r1", result={**REVIEW, "commits": 0}, task="a"),
                 run("r2", result={**REVIEW, "commits": 0, "api_key_source": "ANTHROPIC_API_KEY"}, task="b"),
                 run("r3", status="failed", error_kind="billing", task="c",
                     result={"ok": False, "report": "would bill", "error_kind": "billing", "cost_known": True,
                             "api_key_source": "ANTHROPIC_API_KEY"})]
    open_page(stub, page, "Engineer")
    live = page.text_content("[data-run=r0] .note")
    assert "soft budget" in live and "capped" not in live and "subscription" not in live
    assert "subscription" not in page.text_content("#hint")
    assert "subscription" in page.text_content("[data-run=r1] .meta")
    assert "ANTHROPIC_API_KEY" in page.text_content("[data-run=r2] .meta")
    assert "subscription" not in page.text_content("[data-run=r2] .meta")
    assert "API key" in page.text_content("[data-run=r3] .status")


def test_an_unknown_cost_is_not_shown_as_zero(ui):
    stub, page = ui
    stub.runs = [run("r1", status="failed", error_kind="timeout",
                     result={"ok": False, "report": "timed out", "cost_usd": 0.0, "cost_known": False, "commits": 0})]
    open_page(stub, page, "Engineer")
    meta = page.text_content("[data-run=r1] .meta")
    assert "cost unknown" in meta and "$0.00" not in meta


def test_the_review_toast_fires_once_and_the_thread_is_not_yanked(ui):
    stub, page = ui
    long = {**REVIEW, "commits": 0, "report": "\n\n".join(f"paragraph {i}" for i in range(12))}
    older = [run(f"o{i}", task=f"task {i}", result=long) for i in range(8)]
    later = "2026-09-26T10:00:09+00:00"

    def r1(**kw):
        return run("r1", queued=later, **kw)
    stub.runs = older + [r1(status="running", result=None,
                            events=[{"tool": "Bash", "summary": "e0", "ok": None, "at": NOW, "id": "t0"}])]
    page.set_viewport_size({"width": 1280, "height": 720})
    open_page(stub, page, "Engineer")
    page.evaluate(TOASTS)
    page.wait_for_selector("[data-run=r1] .ev")
    time.sleep(0.3)  # the page settles at the bottom first
    page.evaluate("document.getElementById('wrap').scrollTop = 0")  # the founder scrolls up to read
    stub.runs = older + [r1(status="running", result=None,
                            events=[{"tool": "Bash", "summary": f"e{i}", "ok": True, "at": NOW, "id": f"t{i}"}
                                    for i in range(6)])]
    page.wait_for_function("document.querySelectorAll('[data-run=r1] .ev').length === 6", timeout=6000)
    time.sleep(0.3)
    assert page.evaluate("document.getElementById('wrap').scrollTop") == 0, "a new tool call yanked the thread down"
    stub.runs = older + [r1(status="review", result=REVIEW)]
    page.wait_for_function("toasts.some(t => t.includes('needs your review'))", timeout=6000)
    click_bot(page, "Researcher")
    click_bot(page, "Engineer")
    page.wait_for_selector("[data-run=r1] .card.review")
    time.sleep(0.3)
    assert sum("needs your review" in t for t in page.evaluate("toasts")) == 1


def test_the_ship_confetti_does_not_replay_when_the_thread_is_redrawn(ui):
    stub, page = ui
    page.emulate_media(reduced_motion="no-preference")
    stub.runs = [run("r1", status="review", result=REVIEW)]
    open_page(stub, page, "Engineer")
    page.evaluate("""window.bursts = 0; new MutationObserver(ms => { if (ms.some(m => [...m.addedNodes].some(n =>
        n.classList && n.classList.contains('particle')))) bursts++; }).observe(document.body, {childList: true})""")
    page.click("[data-run=r1] [data-act=approve]")
    page.wait_for_function("window.bursts === 1")
    stub.runs = [run("r1", status="shipped", result=REVIEW, pr_url="https://github.com/o/r/pull/1")]
    click_bot(page, "Researcher")
    click_bot(page, "Engineer")
    page.wait_for_selector("[data-run=r1] .check")
    time.sleep(0.4)
    assert page.evaluate("window.bursts") == 1


def test_the_poll_leaves_feeds_out_and_fetches_only_the_open_threads_runs(ui):
    stub, page = ui
    evs = [{"tool": "Bash", "summary": f"e{i}", "ok": True, "at": NOW, "id": f"t{i}"} for i in range(3)]
    stub.runs = [run("r1", status="running", result=None, events=evs),
                 run("r2", "Researcher", status="running", result=None, events=evs, task="other")]
    open_page(stub, page, "Engineer")
    page.wait_for_function("document.querySelectorAll('[data-run=r1] .ev').length === 3")
    lists = [p for p in stub.raw_gets if p.split("?")[0] == "/api/runs"]
    assert lists and all("events=0" in p for p in lists), lists
    assert "/api/runs/r1" in stub.gets and "/api/runs/r2" not in stub.gets


def test_memory_or_hand_offs_that_failed_to_save_are_said(ui):
    stub, page = ui
    stub.runs = [run("r1", after_error="OSError: the state dir is read-only")]
    open_page(stub, page, "Engineer")
    after = page.text_content("[data-run=r1] .after")
    assert "not saved" in after and "read-only" in after


def test_the_session_picker_says_when_a_transcript_was_read_in_part(ui):
    stub, page = ui
    stub.sessions = [{"id": "a", "project": "p", "first_prompt": "metrics", "actions": 2, "truncated": True},
                     {"id": "b", "project": "p", "first_prompt": "deploy", "actions": 3, "truncated": False}]
    stub.playbooks = {"a": (0.0, {"name": "Weekly metrics", "steps": ["pull numbers"], "sessions": [{"actions": 2}]})}
    open_page(stub, page, "Engineer")
    page.click("#teachBtn")
    page.wait_for_selector("#tFrom option[value=b]", state="attached")
    assert "partial" in page.text_content("#tFrom option[value=a]")
    assert "partial" not in page.text_content("#tFrom option[value=b]")
    page.select_option("#tFrom", "a")
    page.wait_for_function("document.getElementById('tNote').textContent.includes('part')")


def test_a_new_bot_ships_only_when_the_founder_ticks_it(ui):
    stub, page = ui
    open_page(stub, page)
    for n, tick in enumerate((False, True), 1):
        page.click("#newbot")
        page.fill("#bName", f"Finance {n}")
        page.fill("#bJob", "Books.")
        if tick:
            page.check("#bShips")
        page.click("#bSave")
        assert wait_for(lambda: len(stub.posted("/api/bots")) == n)
        page.wait_for_selector("#dlg:not([open])", state="attached")
    assert [b["ships"] for b in stub.posted("/api/bots")] == [False, True]


def test_routines_can_all_be_paused_and_a_usage_limit_pause_is_shown(ui):
    stub, page = ui
    stub.spend = {**stub.spend, "routines_paused": False, "paused_until": time.time() + 3600}
    open_page(stub, page)
    page.wait_for_selector("#banner:has-text('usage limit')")
    page.click("#pauseAll")
    assert wait_for(lambda: stub.posted("/api/routines/pause"))
    assert stub.posted("/api/routines/pause")[0] == {"paused": True}
    page.wait_for_selector("#pauseAll:has-text('Resume')")
    stub.spend = {**stub.spend, "paused_until": None}
    page.wait_for_selector("#banner", state="hidden", timeout=10000)


def test_a_narrow_header_folds_the_tool_chips_so_the_bot_name_fits(ui):
    stub, page = ui
    page.set_viewport_size({"width": 960, "height": 800})
    open_page(stub, page, "Engineer")
    page.wait_for_selector("#conn .chip.more", state="attached")
    visible = "[...document.querySelectorAll('#conn .chip')].filter(c => c.offsetParent).length"
    assert page.evaluate(visible) == 1
    assert page.evaluate("(t => t.scrollWidth <= t.clientWidth)(document.querySelector('#who .t'))")
    page.set_viewport_size({"width": 1400, "height": 800})
    assert page.evaluate(visible) == 2


def test_an_approve_refused_because_another_tab_shipped_it_shows_the_ship_not_nothing_left(ui):
    stub, page = ui
    stub.runs = [run("r1", status="review", result=REVIEW)]
    open_page(stub, page, "Engineer")
    page.wait_for_selector("[data-run=r1] [data-act=approve]")
    assert wait_for(lambda: "/api/runs/r1" in stub.gets)  # the thread's own feed fetch has landed
    time.sleep(0.3)
    stub.runs = [run("r1", status="shipped", result=REVIEW, pr_url="https://github.com/o/r/pull/1")]
    stub.replies["/api/runs/r1/approve"] = (400, {"error": "only a run in review can be approved"}, 0)
    page.click("[data-run=r1] [data-act=approve]")  # a stale tab: the other one already pushed it
    page.wait_for_selector("[data-run=r1] .status:has-text('Shipped')")
    assert "nothing has left this machine" not in page.text_content("[data-run=r1]")


def test_scheduling_a_routine_from_a_review_card_leaves_approve_usable(ui):
    stub, page = ui
    stub.runs = [run("r1", status="review", result=REVIEW)]
    open_page(stub, page, "Engineer")
    page.evaluate(TOASTS)
    page.once("dialog", lambda d: d.accept("weekly"))
    page.click("[data-run=r1] [data-act=routine]")
    page.wait_for_function("toasts.some(t => t.includes('Created routine'))")
    time.sleep(0.3)
    assert page.is_enabled("[data-run=r1] [data-act=approve]"), "the redrawn card kept a finished click's lock"


# ── fourth pass: held-back files, our own reply, a push that broke off, re-pinning, pruned hand-offs, header ──
def test_a_review_of_only_held_back_files_lists_them_and_offers_no_ship(ui):
    stub, page = ui
    stub.runs = [run("r1", status="review", result={**REVIEW, "commits": 0, "held": [".env.example"]}),
                 run("r2", status="review", result={**REVIEW, "held": ["config/.env"]}, task="second")]
    open_page(stub, page, "Engineer")
    card = page.text_content("[data-run=r1] .card.review")
    assert ".env.example" in card and "0 commits" not in card and "merging" not in card.lower()
    assert page.locator("[data-run=r1] [data-act=approve]").count() == 0, "Approve can only answer 'nothing is committed'"
    assert page.is_enabled("[data-run=r1] [data-act=discard]")
    assert "config/.env" in page.text_content("[data-run=r2] .card.review")  # held back beside real commits: still said
    assert page.is_enabled("[data-run=r2] [data-act=approve]")


def test_the_reply_to_our_own_approve_or_discard_does_not_read_as_another_one_in_flight(ui):
    stub, page = ui
    stub.runs = [run("r1", status="review", result=REVIEW, ships=False)]
    # the real server builds these replies inside the claim the click itself holds, so they say busy
    stub.replies["/api/runs/r1/approve"] = (200, run("r1", status="kept", result=REVIEW, ships=False, busy=True), 0)
    stub.replies["/api/runs/r1/discard"] = (200, run("r1", status="discarded", result=REVIEW, ships=False, busy=True), 0)
    open_page(stub, page, "Engineer")
    page.click("[data-run=r1] [data-act=approve]")
    stub.runs = [run("r1", status="kept", result=REVIEW, ships=False)]
    page.wait_for_selector("[data-run=r1] .status:has-text('Kept')")
    assert "pushing" not in page.text_content("[data-run=r1] .after")
    assert page.is_enabled("[data-run=r1] [data-act=discard]")
    page.click("[data-run=r1] [data-act=discard]")
    stub.runs = [run("r1", status="discarded", result=REVIEW, ships=False)]
    page.wait_for_selector("[data-run=r1] .status:has-text('Discarded')")
    assert "pushing" not in page.text_content("[data-run=r1] .after")


def test_a_push_that_broke_off_never_says_nothing_left(ui):
    stub, page = ui
    stub.runs = [run("r1", status="review", result=REVIEW)]
    stub.replies["/api/runs/r1/approve"] = (400, {"error": "git push failed: fatal: the remote end hung up unexpectedly"}, 0)
    open_page(stub, page, "Engineer")
    page.click("[data-run=r1] [data-act=approve]")
    page.wait_for_selector("[data-run=r1] .err:has-text('hung up')")
    err = page.text_content("[data-run=r1] .err")
    assert "nothing has left this machine" not in err and "origin" in err


@pytest.mark.parametrize("motion", ["reduce", "no-preference"])
def test_opening_a_bot_lands_on_its_newest_run_once_the_feeds_load(ui, motion):
    stub, page = ui
    page.emulate_media(reduced_motion=motion)
    page.set_viewport_size({"width": 1280, "height": 720})
    evs = [{"tool": "Bash", "summary": f"e{i}", "ok": True, "at": NOW, "id": f"t{i}"} for i in range(25)]
    stub.runs = [run(f"r{i}", task=f"task {i}", events=evs, queued=f"2026-09-26T10:00:0{i}+00:00") for i in range(6)]
    open_page(stub, page, "Engineer")
    page.wait_for_function("document.querySelectorAll('.ev').length === 150")  # the feeds arrive after the thread
    page.wait_for_function("(w => w.scrollHeight - w.scrollTop - w.clientHeight < 2)(document.getElementById('wrap'))",
                           timeout=4000)


def test_a_hand_off_whose_run_was_pruned_is_not_called_unproposed(ui):
    stub, page = ui
    # runs.json dropped the dismissed children; a kept parent (its branch is on disk) stays
    stub.runs = [run("r0", status="kept", handoffs=[{"bot": "Researcher", "task": "compare X and Y"}], handoff_runs=["gone1"]),
                 run("r1", status="kept", task="b", handoff_runs=["gone2"],
                     handoffs=[{"bot": "Researcher", "task": "one"}, {"bot": "Researcher", "task": "two"}])]
    open_page(stub, page, "Engineer")
    exact = page.text_content("[data-run=r0] .after")
    assert "compare X and Y" in exact and "not proposed" not in exact and "cleared" in exact
    mixed = page.text_content("[data-run=r1] .after")  # one of the two was proposed; the page cannot tell which
    assert mixed.count("since cleared, or not proposed") == 2


CROWDED = {"servers": [{"name": "exa", "status": "connected", "personal": False},
                       {"name": "firecrawl", "status": "connected", "personal": False},
                       *({"name": n, "status": "needs_auth", "personal": False} for n in ("linear", "notion", "slack")),
                       {"name": "gmail", "status": "failed", "personal": False}],
           "github_token": False}


@pytest.mark.parametrize("width", [830, 880, 1000, 1181, 1300])
def test_the_longest_catalog_name_fits_beside_a_crowded_tool_strip(ui, width):
    stub, page = ui
    stub.connected = CROWDED
    stub.bots = [bot("Recruiting Coordinator"), bot("Engineer")]
    page.set_viewport_size({"width": width, "height": 800})
    open_page(stub, page, "Recruiting Coordinator")
    page.wait_for_selector("#conn .chip.sum", state="attached")
    page.wait_for_selector("#spend:not([hidden])")
    assert page.evaluate("(t => t.scrollWidth <= t.clientWidth)(document.querySelector('#who .t'))")
