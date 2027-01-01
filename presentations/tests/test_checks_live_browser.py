"""The test live view (#3766, journey #3596): the reference data Reef's real screen (controllers/reference/ui/checks*.js) inside
the real portal, signed in through the stand-in of oidc-client-ts, on a stand-in API whose followed list the test writes to:
a run starts, advances and ends with no reload, on a large screen and on a phone; a failure takes the main shot; Mine; no
Access, no data and an API that does not answer are said in words. The checks and the layers have made-up names, since the
screen names none. Screenshot baselines as in test_approvals_baseline_browser.py (NEREUS_UPDATE_BASELINES=1 writes them
again). Skips when there is no browser."""
import datetime
import http.server
import importlib.machinery
import importlib.util
import json
import pathlib
import re
import threading

import pytest

HERE = pathlib.Path(__file__).resolve().parent
UI = HERE.parents[2] / "controllers" / "reference" / "ui"


def load(name, path):
  loader = importlib.machinery.SourceFileLoader(name, str(path))
  module = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
  loader.exec_module(module)
  return module


navigation = load("portal_navigation_browser", HERE / "test_portal_navigation_browser.py")
baseline = load("approvals_baseline_browser", HERE / "test_approvals_baseline_browser.py")
baseline.PIXELS = 12  # as in test_usage_shell_browser.py
portal = navigation.portal

ITEMS = [{"reef": "data", "tab": "Checks", "element": "nereus-checks", "module": "checks.js", "icon": "science"}]
PRODUCT = "/v1/data/products/nereus-checks"
NOW = datetime.datetime(2026, 12, 24, 12, 0, tzinfo=datetime.timezone.utc)


def ago(seconds):
  return (NOW - datetime.timedelta(seconds=seconds)).strftime("%Y-%m-%dT%H:%M:%SZ")


def event(run, word, *, at=5, started=100, number=1, person="ana", **data):
  return {
    "id": f"{person}-{run}.{number}", "source": f"//data/products/nereus-checks/runs/{person}-{run}", "type": f"dev.getnereus.data.run.{word}.v1",
    "time": ago(at), "received": ago(at), "actor": f"user:{person}-sub", "actorname": person, "sequence": number,
    "data": {"run_id": run, "status": "running", "suite": run, "layer": "blue", "started": ago(started), "budget_seconds": 600, "machine": "machine-10482213", **data},
  }


NIX, FIG = {"agent": "nix", "session_title": "sort the shells"}, {"agent": "fig", "session_title": "count the waves"}
RUNS = [
  event("grault", "alive", started=580, step="rinse", **NIX), event("plugh", "alive", started=245, layer="green", step="pour", waits_for="the kettle", **NIX),
  event("corge", "alive", started=372, person="bia", budget_seconds=300, step="fold", **FIG), event("waldo", "alive", started=12, person="bia", **FIG), event("fred", "started", started=9, person="bia", **FIG),
  event("garply", "alive", started=44, layer="green", budget_seconds=60),
  event("xyzzy", "finished", number=9, at=1500, started=1700, status="fail", person="bia", **FIG), event("thud", "finished", number=9, at=700, started=790, status="stopped"),
]
PAST = [{"layer": layer, "suite": suite, "status": status, "started": ago(4000 + 900 * place), "duration_seconds": took, "agent": "nix", "session_title": "sort the shells", "machine": "machine-10482213",
         "actor": "user:ana-sub", "sent_by": "ana", "run_id": f"{suite}-past-{place}", "failure": None, "budget_seconds": 600}
        for layer, suite, took, ends in (("blue", "grault", 560, ("pass", "pass", "fail", "pass", "stopped")), ("green", "garply", 71, ("pass",) * 5), ("red", "babble", 30, ("pass", "fail"))) for place, status in enumerate(ends)]
LAYERS = [{"layer": "green", "median_seconds": 71, "budget_seconds": 60, "status": "over budget"}, {"layer": "blue", "median_seconds": 540, "budget_seconds": 600, "status": "within budget"},
          {"layer": "red", "median_seconds": 30, "budget_seconds": None, "status": "no budget"}]
STEPS = [{"suite": "grault", "run_status": "pass", "position": place, "step": step, "status": "pass", "duration_seconds": took, "wait_seconds": waited, "steps": 5, "actor": "user:ana-sub", "run_id": "grault-before", "started": ago(4000)}
         for place, (step, took, waited) in enumerate((("sort", 4, 0), ("soak", 158, 40), ("rinse", 301, 0), ("spin", 62, 0), ("fold", 35, 0)), 1)]


def kept(run, suite, layer, seconds_ago, took, status="pass", person="ana", agent="nix", machine="machine-10482213", budget=600):
  """A row of the History tab's queries."""
  return {"layer": layer, "suite": suite, "status": status, "started": ago(seconds_ago), "duration_seconds": took, "sent_by": person, "actor": f"user:{person}-sub", "agent": agent,
          "session_title": agent and "sort the shells", "machine": machine, "run_id": run, "failure": f"tests/test_{suite}.py::test_the_{suite}_is_dry" if status == "fail" else None, "budget_seconds": budget}


# Twenty runs of each layer: blue and red have one check each, green has five, whose runs are seconds.
SMALL = ("sort", "fold", "soak", "spin", "a-longer-name")
WHO = (("ana", "nix"), ("bia", "fig"), ("ana", None))
HISTORY = [
  *(kept(f"b{at}", "grault", "blue", 4000 + 3000 * at, 420 + 37 * (at * 7 % 9), "fail" if at in (3, 11) else "stopped" if at == 6 else "pass", *WHO[at % 3]) for at in range(20)),
  *(kept(f"g{at}", SMALL[at % 5], "green", 3700 + 15 * at, 2 + at % 5 * 6, machine="machine-20917734", budget=60) for at in range(20)),
  *(kept(f"r{at}", "babble", "red", 9000 + 7000 * at, 1500 + 90 * (at * 5 % 7), "fail" if at == 1 else "pass", *WHO[at % 2], budget=None) for at in range(7)),
]
FAILURES = [*(each for each in HISTORY if each["status"] == "fail"), *(kept(f"o{at}", suite, "green", 90000 * (at + 1), 4, "fail", *WHO[at % 3], budget=60) for at, suite in enumerate(SMALL[:3]))]
CHECKS = [each for suite in ("grault", *SMALL, "babble") for each in [row for row in HISTORY if row["suite"] == suite][:10]]
RECORDED = {"past": HISTORY, "failures": FAILURES, "checks": CHECKS}
DENIED = (403, {"error": {"code": "AccessRequired", "message": "you have no granted Access to nereus-checks"}})


class Stand:
  """The portal's files, the data Reef's screen and the routes it reads. The followed list gives `events`, then each one say()
  adds, until end(). refusal answers the product's routes with a status and a body instead."""

  def __init__(self, events=(), past=PAST, layers=LAYERS, steps=STEPS, failures=(), checks=(), refusal=None):
    files = portal.files()
    self.events, self.refusal, self.asked, self.over, self.changed = list(events), refusal, [], False, threading.Condition()
    self.now = NOW
    stand = self
    answers = {
      "/config.json": {"issuer": "https://auth.example.com/realms/nereus", "clientId": "nereus-portal", "publicUrl": "https://portal.example.com"},
      "/v1/me": {**navigation.ANA, "user": "ana"}, "/v1/screens": {"items": ITEMS}, "/v1/status": navigation.GOOD,
      f"{PRODUCT}/queries/last-runs": {"rows": past}, f"{PRODUCT}/queries/layer-budgets": {"rows": layers},
      f"{PRODUCT}/queries/last-steps": {"rows": steps}, f"{PRODUCT}/queries/last-failures": {"rows": list(failures)}, f"{PRODUCT}/queries/last-check-runs": {"rows": list(checks)},
    }

    class Handler(http.server.BaseHTTPRequestHandler):
      def log_message(self, *args):
        pass

      def date_time_string(self, timestamp=None):
        return stand.now.strftime("%a, %d %b %Y %H:%M:%S GMT")

      def begin(self, code, kind, length=None):
        self.send_response(code)
        self.send_header("Content-Type", kind)
        if length is not None:
          self.send_header("Content-Length", str(length))
        for key, value in portal.headers("https://auth.example.com").items():
          self.send_header(key, value)
        self.end_headers()

      def whole(self, code, kind, data):
        self.begin(code, kind, len(data))
        self.wfile.write(data)

      def json(self, code, body):
        self.whole(code, "application/json", json.dumps(body).encode())

      def followed(self):
        self.begin(200, "application/x-ndjson")
        given, whole = 0, False
        while True:
          with stand.changed:
            stand.changed.wait_for(lambda: not whole or len(stand.events) > given or stand.over or stand.refusal, 30)
            fresh, given, over = stand.events[given:], len(stand.events), stand.over or stand.refusal
          try:
            self.wfile.write(("".join(json.dumps(each) + "\n" for each in fresh) + ("" if whole else "\n")).encode())
            self.wfile.flush()
            first, whole = not whole, True
          except OSError:
            return
          if over or not (fresh or first):
            return

      def do_GET(self):
        path = self.path.partition("?")[0]
        js = "text/javascript; charset=utf-8"
        stand.asked.append(self.path)
        if path == "/vendor/oidc-client-ts-3.5.0.min.js":
          self.whole(200, js, navigation.OIDC.encode())
        elif path.startswith(PRODUCT) and stand.refusal:
          self.json(*stand.refusal)
        elif path == f"{PRODUCT}/events/follow":
          self.followed()
        elif path == f"{PRODUCT}/events":
          self.json(200, {"items": stand.events})
        elif path in answers:
          self.json(200, answers[path])
        elif path.startswith("/reefs/data/ui/") and (UI / path.rsplit("/", 1)[1]).is_file():
          name = path.rsplit("/", 1)[1]
          self.whole(200, js if name.endswith(".js") else "text/css; charset=utf-8", (UI / name).read_bytes())
        elif path != "/sw.js" and path in files:
          self.whole(200, portal.content_type(files[path]), files[path].read_bytes())
        else:
          self.json(404, {})

    self.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    self.url = f"http://127.0.0.1:{self.server.server_port}"
    threading.Thread(target=self.server.serve_forever, daemon=True).start()

  def say(self, *events):
    with self.changed:
      self.events += events
      self.changed.notify_all()

  def refuse(self, refusal):
    with self.changed:
      self.refusal = refusal
      self.changed.notify_all()

  def close(self):
    with self.changed:
      self.over = True
      self.changed.notify_all()
    self.server.shutdown()


@pytest.fixture
def checks():
  """Opens the portal's Checks at a size and a scheme, the clock at NOW and motion reduced. At the end: no page error, no CSP
  violation, no request to another origin."""
  pytest.importorskip("playwright")
  from playwright import sync_api
  opens = []
  with sync_api.sync_playwright() as playwright:
    browser = navigation.chromium(playwright)

    def opened(width=1440, height=900, scheme="light", locale="en-US", **stand):
      stand = Stand(**stand)
      context = browser.new_context(viewport={"width": width, "height": height}, device_scale_factor=1, color_scheme=scheme, locale=locale, timezone_id="UTC", reduced_motion="reduce")
      outside, errors = [], []

      def refused(route):
        outside.append(route.request.url)
        route.abort()

      context.route(lambda url: not url.startswith((stand.url, "blob:", "data:")), refused)
      page = context.new_page()
      page.stand = stand
      page.clock.set_fixed_time(NOW)
      page.add_init_script(navigation.LISTENER)
      page.on("pageerror", lambda error: errors.append(str(error)))
      page.goto(stand.url + "/")
      page.locator("#tabs [data-tab]").nth(2).evaluate("(tab) => tab.click()")
      opens.append((page, errors, outside))
      return page

    yield opened, sync_api.expect
    for page, errors, outside in opens:
      page.wait_for_function("() => window.__csp.length === 0")
      assert errors == [] and outside == []
      page.stand.close()
    browser.close()


def test_a_run_starts_advances_and_ends_with_no_reload_on_a_large_screen(checks):
  opened, expect = checks
  page = opened()
  screen, stand = page.locator("nereus-checks"), page.stand
  expect(screen.locator("#item h2")).to_have_text("Nothing is running")
  expect(screen.locator(".nk-refresh:visible").first).not_to_contain_text("Not read yet", timeout=2000)  # said while its data is on the screen
  stand.say(event("grault", "started", started=10, at=0, **NIX))
  expect(screen.locator(".group .short")).to_have_text("grault, 10s")
  expect(screen.locator("#item h2")).to_have_text("Only short checks are running")
  page.clock.set_fixed_time(NOW + datetime.timedelta(seconds=25))
  expect(screen.locator("#item h2")).to_have_text("grault")
  expect(screen.locator("#item .big")).to_have_text("35s")
  stand.say(event("grault", "alive", number=2, started=10, at=-25, step="rinse", **NIX))
  expect(screen.locator(".third")).to_contain_text("At step rinse")
  page.clock.set_fixed_time(NOW + datetime.timedelta(seconds=30))
  stand.say(event("grault", "finished", number=3, started=10, at=-30, status="fail", **NIX))
  expect(screen.locator("#item .nk-state-chip")).to_have_text("Failed")
  expect(screen.locator("#item .big")).to_have_text("40s")
  expect(screen.locator(".failure")).to_contain_text("Not passed since")
  assert sum(asked.startswith(f"{PRODUCT}/events") for asked in stand.asked) == 1


@pytest.mark.parametrize("size", [(1440, 900), (390, 844)])
def test_the_steps_of_the_last_passing_run_stand_beside_the_step_now_and_give_way_to_its_own(checks, size):
  opened, expect = checks
  steps = list(STEPS)
  page = opened(*size, events=[event("grault", "alive", started=580, step="rinse", **NIX)], steps=steps)
  screen = page.locator("nereus-checks")
  if size[0] < 600:
    expect(screen.locator("#item")).not_to_be_visible()
    screen.locator(".card", has_text="grault").click()
  expect(screen.locator(".steps li")).to_have_count(5)
  expect(screen.locator(".steps [aria-current=step]")).to_contain_text("rinse")
  page.stand.say(event("grault", "alive", number=2, at=1, started=580, step="spin", **NIX))
  expect(screen.locator(".steps [aria-current=step]")).to_contain_text("spin")
  baseline.assert_no_overflow(page)
  steps[:0] = [{**STEPS[0], "run_status": "fail", "position": place, "step": step, "status": status, "duration_seconds": took, "steps": 2, "actor": "user:ana-sub", "run_id": "grault", "started": ago(580)}
               for place, (step, took, status) in enumerate((("sort", 5, "pass"), ("soak", 575, "fail")), 1)]
  page.stand.say(event("grault", "finished", number=3, at=0, started=580, status="fail", **NIX))
  # The end reaches the page before its clock moves: the next read of the steps is due from the time the page hears it (#4166).
  expect(screen.locator("#item")).to_contain_text("Failed after")
  page.clock.set_fixed_time(NOW + datetime.timedelta(seconds=10))
  expect(screen.locator(".steps li")).to_have_count(2)
  expect(screen.locator("#item")).to_contain_text("Its steps")
  expect(screen.locator(".steps li").nth(1)).to_contain_text("9m35s")


def test_a_failure_takes_the_main_shot_until_the_person_brings_another_run(checks):
  opened, expect = checks
  page = opened(events=RUNS)
  screen = page.locator("nereus-checks")
  expect(screen.locator("#item h2")).to_have_text("grault")
  page.stand.say(event("quuz", "finished", number=2, at=1, started=14, status="fail", person="bia"))
  expect(screen.locator("#item h2")).to_have_text("quuz")
  expect(screen.locator(".why")).to_have_text("Shown first: it failed")
  screen.locator(".card", has_text="corge").click()
  expect(screen.locator(".nk-item-title")).to_contain_text("corge")
  expect(screen.locator("#item .say")).to_have_text("1m12s over budget")
  screen.locator("[data-split-close]:visible").first.click()
  expect(screen.locator("#item h2")).to_have_text("quuz")


def test_a_phone_says_first_whether_something_failed_and_a_tap_opens_a_run(checks):
  opened, expect = checks
  page = opened(390, 844, events=RUNS)
  screen = page.locator("nereus-checks")
  expect(screen.locator(".verdict")).to_contain_text("No check is failing")
  expect(screen.locator(".count")).to_have_text(["5running", "1waiting"])
  expect(screen.locator(".layers-card")).to_contain_text("1 layer over budget")
  expect(screen.locator("#item")).to_be_hidden()
  page.stand.say(event("quuz", "finished", number=2, at=1, started=14, status="fail", person="bia"))
  expect(screen.locator(".verdict")).to_contain_text("quuz failed")
  screen.locator(".verdict").click()
  expect(screen.locator("#item .big")).to_have_text("13s")
  expect(screen.locator("#list-pane")).to_be_hidden()
  screen.locator("[data-split-close]:visible").first.click()
  expect(screen.locator(".verdict")).to_be_visible()


def test_a_phone_s_count_shows_its_runs_as_cards_and_a_second_touch_the_whole_screen(checks):
  opened, expect = checks
  page = opened(390, 844, events=[event("grault", "alive", started=580), event("waldo", "alive", started=12), event("xyzzy", "finished", number=9, at=1500, started=1700, status="fail")])
  screen = page.locator("nereus-checks")
  running, cards = screen.locator("button.count"), screen.locator(".group .card")
  expect(running).to_have_text("2running")  # the waiting ones are none, which is no button
  expect(screen.locator(".count")).to_have_text(["2running", "Nonewaiting"])
  expect(cards).to_have_count(1)
  running.click()
  expect(running).to_have_attribute("aria-pressed", "true")
  expect(cards.locator(".card-name")).to_have_text(["grault", "waldo"])
  expect(cards.last).to_be_in_viewport(ratio=1)
  expect(screen.locator(".picked-on")).to_have_text("Only what is running. Touch the count again for the whole screen")
  expect(screen.locator(".layers-card, .failure")).to_have_count(0)
  # A run opened from there gives the same list back.
  cards.last.click()
  expect(screen.locator("#list-pane")).to_be_hidden()
  screen.locator("[data-split-close]:visible").first.click()
  expect(cards).to_have_count(2)
  running.press("Enter")
  expect(running).to_have_attribute("aria-pressed", "false")
  expect(cards).to_have_count(1)
  expect(screen.locator(".layers-card")).to_be_visible()
  expect(screen.locator(".failure")).to_have_count(1)


def test_a_count_whose_last_run_ends_gives_the_whole_screen_back(checks):
  opened, expect = checks
  page = opened(390, 844, events=[event("grault", "alive", started=580), event("plugh", "alive", started=245, waits_for="the kettle")])
  screen = page.locator("nereus-checks")
  screen.locator("button.count", has_text="waiting").click()
  expect(screen.locator(".group .card-name")).to_have_text(["plugh"])
  page.stand.say(event("plugh", "finished", number=2, at=1, started=245, status="pass"))
  expect(screen.locator(".group .card-name")).to_have_text(["grault"])
  expect(screen.locator("button.count")).to_be_focused()  # the other count: the one touched is no button any more
  expect(screen.locator(".layers-card")).to_be_visible()
  expect(screen.locator("[aria-pressed=true]")).to_have_count(0)


def test_a_count_picked_in_a_short_window_brings_its_cards_into_view_and_two_panes_show_every_run(checks):
  opened, expect = checks
  page = opened(700, 360, events=RUNS)
  screen = page.locator("nereus-checks")
  screen.locator("button.count", has_text="running").click()
  expect(screen.locator(".group .card").first).to_be_in_viewport(ratio=1)
  page.set_viewport_size({"width": 1440, "height": 900})
  expect(screen.locator(".group .card-name", has_text="plugh")).to_be_visible()  # it waits


def test_the_count_and_the_group_s_figure_are_the_same_after_each_run_that_starts_or_ends(checks):
  opened, expect = checks
  page = opened(390, 844, events=[event("grault", "alive", started=580)])
  screen = page.locator("nereus-checks")
  count, group = screen.locator(".count").first, screen.locator(".group-count")
  for number, said in enumerate((None, event("waldo", "started", started=1), event("fred", "started", started=1), event("waldo", "finished", number=2, at=0, started=1, status="fail"), event("fred", "finished", number=2, at=0, started=1, status="pass"))):
    if said:
      page.stand.say(said)
    figure = (1, 2, 3, 2, 1)[number]
    expect(count).to_have_text(f"{figure}running")
    expect(group).to_have_text(f"{figure} running")


@pytest.mark.parametrize("size", [(1440, 900), (390, 844)])
def test_mine_shows_the_person_s_runs_and_their_agents_says_so_and_is_remembered(checks, size):
  opened, expect = checks
  page = opened(*size, events=[*RUNS, event("quuz", "finished", number=2, at=1, started=14, status="fail", person="bia")])
  screen = page.locator("nereus-checks")
  names = screen.locator(".group .card-name, .failure b.ell")
  expect(names.filter(has_text="corge")).to_have_count(1)
  screen.locator("[data-action=mine]").click()
  expect(screen.locator("[data-action=mine]")).to_have_attribute("aria-pressed", "true")
  expect(screen.locator(".mine-on")).to_have_text("Only your runs and your agents': 5 other runs are not shown")
  expect(names.filter(visible=True)).to_have_text(["plugh", "garply"] if size[0] > 1000 else ["grault", "plugh", "garply"])  # grault is on the main shot
  expect(screen.locator(".group-head b")).to_have_text(["nix", "ana"])
  page.wait_for_function("() => localStorage.getItem('nereus.checks.mine') === 'on'")
  if size[0] > 1000:
    expect(screen.locator("#item h2")).to_have_text("grault")
    expect(screen.locator(".cell")).to_have_count(3)  # the layers stay everyone's


@pytest.mark.parametrize("size", [(1440, 900), (390, 844)])
@pytest.mark.parametrize("stand, title", [
  ({"refusal": DENIED}, "You have no approved Access to nereus-checks"), ({"past": [], "layers": []}, "No check run is recorded yet"),
  ({"refusal": (503, {"error": {"code": "Unavailable", "message": "try again in a moment"}})}, "The live runs could not be read"),
])
def test_what_cannot_be_shown_is_said_in_words(checks, size, stand, title):
  opened, expect = checks
  screen = opened(*size, **stand).locator("nereus-checks")
  expect(screen.locator("#empty h2")).to_have_text(title)
  expect(screen.locator("#frame, #strip")).to_have_count(2)
  expect(screen.locator("#frame")).to_be_hidden()


def test_an_access_that_ends_takes_the_runs_off_the_screen(checks):
  opened, expect = checks
  page = opened(events=RUNS)
  screen = page.locator("nereus-checks")
  expect(screen.locator("#item h2")).to_have_text("grault")
  page.stand.refuse(DENIED)
  expect(screen.locator("#empty h2")).to_have_text("You have no approved Access to nereus-checks", timeout=10000)
  expect(screen.locator("#frame")).to_be_hidden()
  expect(screen.locator("#frame")).not_to_contain_text("grault")


def test_with_live_off_it_reads_once_and_again_on_the_person_s_refresh(checks):
  opened, expect = checks
  page = opened(events=RUNS)
  screen, stand = page.locator("nereus-checks"), page.stand
  expect(screen.locator("#item h2")).to_have_text("grault")
  page.evaluate("() => { document.documentElement.setAttribute('data-live', 'off'); document.dispatchEvent(new CustomEvent('nereus-prefs')); }")
  expect(screen.locator(".nk-refresh").first).to_contain_text("Updated")
  stand.say(event("quuz", "finished", number=2, at=1, started=14, status="fail", person="bia"))
  page.wait_for_timeout(1500)
  expect(screen.locator("#item h2")).to_have_text("grault")
  screen.locator(".nk-refresh button:visible").first.click()
  expect(screen.locator("#item h2")).to_have_text("quuz")


def test_the_list_is_left_while_another_screen_shows(checks):
  opened, expect = checks
  page = opened(events=RUNS)
  screen = page.locator("nereus-checks")
  expect(screen.locator("#item h2")).to_have_text("grault")
  page.wait_for_function("() => document.querySelector('nereus-checks').caught")
  page.locator("#tabs [data-tab]").first.evaluate("(tab) => tab.click()")
  page.wait_for_function("() => !document.querySelector('nereus-checks').left")
  # The answer, not the page's word: the stand-in API may take the call after the page made it.
  with page.expect_response(lambda answer: answer.url.endswith("/events/follow?mark=true&again=true")):
    navigation.through_the_menu(page, 1)
  page.wait_for_function("() => Boolean(document.querySelector('nereus-checks').left)")
  expect(screen.locator("#item h2")).to_have_text("grault")
  assert page.stand.asked.count(f"{PRODUCT}/events/follow?mark=true&again=true") == 1


def test_a_page_with_no_connection_says_so_of_itself_and_never_that_the_runs_lost_contact(checks):
  opened, expect = checks
  page = opened(events=RUNS)
  screen = page.locator("nereus-checks")
  expect(screen.locator("#item h2")).to_have_text("grault")
  page.wait_for_function("() => document.querySelector('nereus-checks').caught")
  with page.expect_response(lambda response: response.status == 503):
    page.stand.refuse((503, {"error": {"code": "Unavailable", "message": "try again in a moment"}}))
  page.clock.set_fixed_time(NOW + datetime.timedelta(minutes=4))
  expect(screen.locator(".nk-refresh:visible").first).to_contain_text("ast read", timeout=15000)
  expect(screen.locator("#item h2")).to_have_text("grault")
  expect(screen.locator("[data-state=lost]")).to_have_count(0)


def test_a_browser_whose_clock_is_ahead_loses_no_run(checks):
  opened, expect = checks
  page = opened(events=RUNS)
  expect(page.locator("nereus-checks #item h2")).to_have_text("grault")
  page.clock.set_fixed_time(NOW + datetime.timedelta(minutes=70))
  page.evaluate("() => document.querySelector('nereus-checks').leave()")
  page.wait_for_function("() => document.querySelector('nereus-checks').skew < -4000000", timeout=15000)
  expect(page.locator("nereus-checks #item h2")).to_have_text("grault")
  expect(page.locator("nereus-checks [data-state=lost]")).to_have_count(0)


def test_a_replay_cut_short_is_asked_for_whole_again(checks):
  opened, expect = checks
  page = opened(events=RUNS)
  expect(page.locator("nereus-checks #item h2")).to_have_text("grault")
  page.evaluate("() => { const screen = document.querySelector('nereus-checks'); screen.caught = null; screen.leave(); }")
  page.wait_for_function("() => Boolean(document.querySelector('nereus-checks').left)")
  page.wait_for_timeout(300)
  assert [asked for asked in page.stand.asked if "/events/follow" in asked] == [f"{PRODUCT}/events/follow?mark=true"] * 2


def test_the_focus_stays_when_a_card_above_goes_away(checks):
  opened, expect = checks
  page = opened(events=RUNS)
  card = page.locator("nereus-checks .card", has_text="garply")
  card.focus()
  page.stand.say(event("corge", "finished", number=2, at=0, started=372, status="pass", person="bia", **FIG))
  expect(page.locator("nereus-checks .card", has_text="corge")).to_have_count(0)
  expect(card).to_be_focused()


def test_a_redraw_keeps_the_focus(checks):
  opened, expect = checks
  page = opened(events=RUNS)
  card = page.locator("nereus-checks .card", has_text="corge")
  card.focus()
  page.stand.say(event("quuz", "finished", number=2, at=1, started=14, status="fail", person="bia"))
  expect(page.locator("nereus-checks #item h2")).to_have_text("quuz")
  expect(card).to_be_focused()


FAILED = event("quuz", "finished", number=2, at=20, started=333, status="fail", person="bia", step="knead", **FIG)


@pytest.mark.parametrize("size", [(1440, 900), (390, 844)])
@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_the_live_runs_match_their_baseline(checks, size, scheme):
  opened, expect = checks
  page = opened(*size, scheme=scheme, events=[*RUNS, FAILED])
  expect(page.locator("nereus-checks .card").first).to_be_visible()
  page.wait_for_timeout(500)  # the shell's line and tabs arrive with the screen's declaration
  baseline.matches(page, baseline.split_name("checks-live", size, scheme))


@pytest.mark.parametrize("size", [(1440, 900), (390, 844)])
@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_a_run_s_steps_match_their_baseline(checks, size, scheme):
  opened, expect = checks
  page = opened(*size, scheme=scheme, events=RUNS)
  if size[0] < 600:
    page.locator("nereus-checks .card", has_text="grault").click()
  expect(page.locator("nereus-checks .steps [aria-current=step]")).to_be_visible()
  page.wait_for_timeout(500)
  baseline.matches(page, baseline.split_name("checks-live-steps", size, scheme))


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_nothing_running_matches_its_baseline(checks, scheme):
  opened, expect = checks
  page = opened(scheme=scheme)
  expect(page.locator("nereus-checks .last li").first).to_be_visible()
  page.wait_for_timeout(500)
  baseline.matches(page, baseline.split_name("checks-live-quiet", (1440, 900), scheme))


def test_a_phone_s_run_passes_neither_the_window_nor_its_cards(checks):
  opened, expect = checks
  page = opened(390, 844, events=[*RUNS, FAILED, event("a-check-with-a-name-longer-than-the-line-of-a-phone", "alive", started=500, step="a-step-with-a-long-name-too", waits_for="a-thing-with-a-name-that-does-not-break-anywhere", **NIX)])
  page.locator("nereus-checks .card", has_text="a-check-with").click()
  expect(page.locator("nereus-checks #item .big")).to_be_visible()
  baseline.assert_no_overflow(page)


# The History tab.


def history(page):
  page.locator("#reef-tabs [data-own=history]").click()
  return page.locator("nereus-checks")


def test_the_history_groups_the_runs_and_remembers_how(checks):
  opened, expect = checks
  page = opened(1920, 1080, **RECORDED)
  assert not any("last-failures" in asked or "last-check-runs" in asked for asked in page.stand.asked)  # the Live tab reads neither
  screen = history(page)
  expect(screen.locator(".lane")).to_have_count(3)
  expect(screen.locator("#frame")).to_be_hidden()
  expect(screen.locator(".lane", has_text="blue").locator(".run")).to_have_count(20)
  expect(screen.locator(".budget-line")).to_have_count(1)  # green has several checks, red has no budget
  for group, lanes in (("Check", 7), ("Who ran it", 3), ("Machine", 2)):
    screen.get_by_role("button", name=group, exact=True).click()
    expect(screen.locator(".lane")).to_have_count(lanes)
  assert any("last-check-runs" in asked for asked in page.stand.asked)
  page.reload()
  page.locator("#tabs [data-tab]").nth(2).evaluate("(tab) => tab.click()")
  expect(history(page).get_by_role("button", name="Machine", exact=True)).to_have_attribute("aria-pressed", "true")


@pytest.mark.parametrize("locale, failed", [("en-US", "Failed"), ("pt-BR", "Falhou")])
def test_a_run_s_name_starts_with_the_words_on_it_and_says_the_rest_once(checks, locale, failed):
  """WCAG 2.5.3: a bar and a failure of a lane, whose tooltip is not said again."""
  opened, expect = checks
  screen = history(opened(1920, 1080, locale=locale, **RECORDED))
  for button in (screen.locator(".run[data-state=failed]").first, screen.locator(".lane-failure").first):
    seen = [each.strip() for each in button.locator(".mono, .run-name, .grow > *").all_inner_texts()]
    assert len(seen) == 2
    expect(button).to_have_accessible_name(re.compile("^" + ".*".join(re.escape(each) for each in seen) + f" .*{failed} · "))
    expect(button).to_have_accessible_description("")


@pytest.mark.parametrize("size", [(1440, 900), (390, 844)])
def test_a_run_of_the_history_opens_in_a_sheet_that_escape_closes(checks, size):
  opened, expect = checks
  page = opened(*size, **RECORDED)
  screen = history(page)
  screen.locator("[data-action=past]", has_text="the_grault_is_dry").first.click()
  sheet = screen.locator("#sheet")
  expect(sheet.locator(".first-failure")).to_contain_text("tests/test_grault.py::test_the_grault_is_dry")
  baseline.assert_no_overflow(page)
  page.keyboard.press("Escape")
  expect(sheet).to_be_hidden()
  page.clock.set_fixed_time(NOW + datetime.timedelta(seconds=30))
  page.wait_for_timeout(1500)  # a redraw does not open it again
  expect(sheet).to_be_hidden()


def test_a_lane_s_other_failures_open_in_the_sheet_and_one_of_them_opens_its_run(checks):
  opened, expect = checks
  page = opened(1920, 1080, **RECORDED)
  screen = history(page)
  screen.locator(".lane", has_text="green").locator("[data-action=more]").click()
  expect(screen.locator("#sheet-title")).to_have_text("green: last failures")
  screen.locator("#sheet .failure", has_text="soak").click()
  expect(screen.locator("#sheet-title")).to_have_text("soak")
  screen.locator("#sheet-close").click()
  expect(screen.locator("#sheet")).to_be_hidden()


LIVE_OFF = "() => { document.documentElement.setAttribute('data-live', 'off'); document.dispatchEvent(new CustomEvent('nereus-prefs')); }"


def test_a_sheet_open_when_another_screen_shows_leaves_that_one_usable(checks):
  opened, expect = checks
  page = opened(**RECORDED)
  screen = history(page)
  screen.locator(".lane .run").first.click()
  expect(screen.locator("#sheet")).to_be_visible()
  page.evaluate(LIVE_OFF)
  # The sheet covers the menu, so the page itself leaves the screen, as a link or the browser's Back would.
  page.locator("#tabs [data-tab]").first.evaluate("(tab) => tab.click()")
  navigation.through_the_menu(page, 1)  # an open modal dialog would take this click
  expect(screen.locator(".lane").first).to_be_visible()
  expect(screen.locator("#sheet")).to_be_hidden()


def test_a_click_or_a_drag_inside_the_sheet_leaves_it_open_and_one_outside_closes_it(checks):
  opened, expect = checks
  page = opened(**RECORDED)
  screen = history(page)
  screen.locator(".lane .run").first.click()
  sheet = screen.locator("#sheet")
  expect(sheet).to_be_visible()
  box = sheet.bounding_box()
  inner, middle = (box["x"] + 6, box["y"] + box["height"] / 2), (box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
  page.mouse.click(*inner)
  page.mouse.move(*middle)
  page.mouse.down()
  page.mouse.move(box["x"] - 60, middle[1])
  page.mouse.up()
  page.evaluate("() => new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done)))")
  expect(sheet).to_be_visible()
  page.mouse.click(box["x"] - 60, middle[1])
  expect(sheet).to_be_hidden()


def test_the_history_follows_the_window_s_width_with_live_off(checks):
  opened, expect = checks
  page = opened(**RECORDED)
  screen = history(page)
  expect(screen.locator("#history")).to_have_attribute("data-form", "lanes")
  page.evaluate(LIVE_OFF)
  page.set_viewport_size({"width": 600, "height": 900})
  expect(screen.locator("#history")).to_have_attribute("data-form", "rows")


def test_a_run_that_ends_just_before_a_read_is_read_again_after_its_record_comes(checks):
  opened, expect = checks
  page = opened(events=RUNS)
  screen, reads = page.locator("nereus-checks"), lambda: sum(asked.endswith("/queries/last-runs") for asked in page.stand.asked)
  expect(screen.locator("#item h2")).to_have_text("grault")
  page.wait_for_function("() => document.querySelector('nereus-checks').settled")

  def read_at(seconds):
    with page.expect_response(lambda answer: answer.url.endswith("/queries/last-runs"), timeout=5000):
      page.clock.set_fixed_time(NOW + datetime.timedelta(seconds=seconds))

  read_at(20)  # the one the runs already ended ask for: the next is due a minute later
  before = reads()
  page.clock.set_fixed_time(NOW + datetime.timedelta(seconds=77))
  page.stand.say(event("quuz", "finished", number=2, at=1, started=14, status="fail", person="bia"))
  expect(screen.locator("#item h2")).to_have_text("quuz")
  assert reads() == before
  read_at(81)
  read_at(86)
  assert reads() == before + 2


def test_a_history_still_being_read_is_not_said_to_have_failed(checks):
  opened, expect = checks
  page = opened(**RECORDED)
  held = []
  page.route("**/queries/last-failures", held.append)
  page.route("**/queries/last-check-runs", held.append)
  screen = history(page)
  expect(screen.locator(".lane")).to_have_count(3)
  expect(screen.locator("#history")).not_to_contain_text("could not be read")
  screen.get_by_role("button", name="Check", exact=True).click()
  expect(screen.locator("#history")).to_contain_text("Reading the history")
  expect(screen.locator("#history")).not_to_contain_text("could not be read")
  for route in list(held):
    route.fulfill(status=500, json={})
  page.unroute("**/queries/last-failures")
  page.unroute("**/queries/last-check-runs")
  expect(screen.locator("#history")).to_contain_text("could not be read")


def test_an_access_that_ends_leaves_nothing_of_the_history_in_the_page(checks):
  opened, expect = checks
  page = opened(**RECORDED)
  screen = history(page)
  screen.locator(".lane .run").first.click()
  expect(screen.locator("#sheet")).to_be_visible()
  expect(screen.locator("#sheet-title")).not_to_be_empty()
  page.stand.refuse(DENIED)
  expect(screen.locator("#empty h2")).to_have_text("You have no approved Access to nereus-checks", timeout=10000)
  expect(screen.locator("#sheet")).to_be_hidden()
  for part in ("#history", "#sheet-title", "#sheet-body"):
    expect(screen.locator(part)).to_be_empty()


@pytest.mark.parametrize("size", [(1440, 900), (390, 844)])
def test_mine_reaches_the_history_and_says_what_it_hides(checks, size):
  opened, expect = checks
  page = opened(*size, **RECORDED)
  screen = history(page)
  screen.locator("#history [data-action=mine]").click()
  expect(screen.locator("#history .mine-on")).to_contain_text("10 other runs are not shown")


def test_a_phone_s_history_is_one_list_of_the_layer_picked(checks):
  opened, expect = checks
  page = opened(390, 844, **RECORDED)
  screen = history(page)
  expect(screen.locator("#history .lane")).to_have_count(0)
  screen.locator("#history [data-action=layer]", has_text="red").click()
  expect(screen.locator("#history section", has_text="The last runs").locator(".failure")).to_have_count(7)


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize(("size", "group"), [((1440, 900), "layer"), ((1440, 900), "check"), ((1440, 900), "who"), ((390, 844), "layer")])
def test_the_history_matches_its_baseline(checks, size, scheme, group):
  opened, expect = checks
  page = opened(*size, scheme=scheme, **RECORDED)
  screen = history(page)
  if group != "layer":
    screen.locator(f"[data-action=group][data-value={group}]").click()
  expect(screen.locator("#history .lane, #history .failure").first).to_be_visible()
  page.wait_for_timeout(500)
  baseline.matches(page, baseline.split_name(f"checks-history-{group}", size, scheme))
