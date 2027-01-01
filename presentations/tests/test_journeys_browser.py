"""The Journeys screen on a phone (#4430, spec 0020): the reference board Reef's real screen (controllers/reference/ui/
journeys*.js) inside the real portal, signed in through the stand-in of oidc-client-ts, on a stand-in of GET /v1/board/journeys
with the nine invented journeys of the approved mockup (docs/specs/board-journeys/journeys.html). It moves with next, the
picker and a swipe, folds and pins; what cannot be shown is said in words; nothing passes the screen's edge at four widths in
both languages. Screenshot baselines as in test_approvals_baseline_browser.py. Skips when there is no browser."""
import contextlib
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

ITEMS = [{"reef": "board", "tab": "Journeys", "element": "nereus-journeys", "module": "journeys.js", "icon": "account-tree"}]
JOURNEYS = "/v1/board/journeys"
NOW = datetime.datetime(2026, 12, 25, 14, 20, tzinfo=datetime.timezone.utc)
# number, title, state, closed, steps, owner, next, agents, open pull requests, merged a day, red rounds, closed by day.
MOCKUP = [
  (9101, "Backups restore themselves in a rehearsal every night", "moving", 4, 9, "halia", "Compare the restored rows", 2, 2, 3, 1, [0, 0, 0, 0, 1, 1, 2]),
  (9131, "Rate limits hold across every replica", "waits", 5, 7, "doto", "Write the limits in the guide", 0, 1, 2, 0, [1, 0, 1, 1, 1, 1, 0]),
  (9141, "Secrets rotate with no caller noticing", "red", 3, 6, "ianira", "Drop the old version when unused", "not known", 1, 1, 2, [0, 1, 0, 1, 0, 0, 1]),
  (9111, "Every API answers in under 200 ms from the second call", "moving", 6, 8, "nesaea", "Fail the check over the budget", 1, 1, 3, 0, [1, 0, 0, 1, 1, 2, 1]),
  (9121, "A new Reef installs with one command and no restart", "moving", 1, 8, "galene", "Check it before it is installed", 1, 0, 1, 0, [0, 0, 0, 0, 0, 0, 1]),
  (9171, "Webhooks arrive once, even after a retry", "quiet", 4, 5, "halia", "Send a delivery again by hand", 0, 0, 0.6, 0, [0, 1, 1, 0, 1, 1, 0]),
  (9161, "The audit answers who read what, and when", "quiet", 7, 10, "galene", "Export a search", 0, 1, 0.7, 1, [1, 0, 1, 1, 1, 0, 0]),
  (9151, "The portal opens on a train with a poor signal", "quiet", 2, 6, "nesaea", "Keep the last screen read", 0, 0, 0.3, 0, [0, 0, 1, 1, 0, 0, 0]),
  (9181, "Every error says what to do next", "quiet", 3, 12, "ianira", "Rewrite the storage errors", 0, 0, 0.4, 0, [1, 1, 1, 0, 0, 0, 0]),
]


def journey(place, number, title, state, done, total, owner, step, agents, pulls, per_day, reds, days, whole=True):
  """A Journey as the API answers it: whole; else from an API that computes nothing but that it is too early (#4428's)."""
  words = {"en": {"line": "50% by Wed · 85% by Fri next week", "p50": "50% by Wed", "p85": "85% by Fri next week"}, "pt-BR": {"line": "50% até qua · 85% até sex da semana que vem", "p50": "50% até qua", "p85": "85% até sex da semana que vem"}}
  # From the 26th, tomorrow; 50% by Wednesday the 30th, 85% by Friday the 8th.
  histogram = [{"date": (NOW.date() + datetime.timedelta(days=day)).isoformat(), "share": share} for day, share in enumerate((.02, .09, .13, .16, .14, .1, .07, .05, .04, .03, .02, .01, .01, .01, .04, .03, .02, .02, .01), 1)]
  # Two at work, or one; the first in progress reported at 14:06.
  last = {"item": f"example/api#{number + done + 1}", "agent": owner, "worker": f"step-{number + done + 1}", "line": "The first copy is back, the rows are being compared", "at": "2026-12-25T14:06:00Z"}
  # The one that waits: the agent's last word is a question.
  asks = {**last, "line": "Should a call over the limit wait or fail at once?"}
  activity = {"agents": agents, **({"last": asks, "asks": [asks]} if state == "waits" else {"last": last} if state != "quiet" else {})}
  computed = {"state": state, "activity": activity, "redRounds": {"count": reds, "hours": 24}, "forecast": {"words": words, "p50": "2026-12-30", "p85": "2027-01-08", "histogram": histogram} if done >= 3 else {"tooEarly": True}, "pace": {"mergedPerHour": round(per_day / 24, 3), "mergedPerDay": per_day, "stepsClosedByDay": days}}
  return {
    "apiVersion": "board.getnereus.dev/v1alpha1", "kind": "Journey", "metadata": {"name": f"example-api-2d2582a082-{number}"}, "spec": {"priority": place},
    "status": {"repository": "example/api", "number": number, "title": title, "state": "open", "progress": {"done": done, "total": total}, "owner": owner, "next": {"number": number + done + 2, "title": step}, "pullRequests": {"open": pulls}},
    "activity": {"agents": "not known"}, "forecast": {"tooEarly": True}, **(computed if whole else {}),
  }


NINE = [journey(place, *each) for place, each in enumerate(MOCKUP, 1)]
TODAY = [journey(place, *each, whole=False) for place, each in enumerate(MOCKUP, 1)]
ITEMS_OF = "/v1/board/items"
FOLLOW = "/v1/data/products/nereus-board/events/follow"


def steps_of(each):
  """The Items of a Journey of the stand: closed up to its progress, the next one in progress when it moves, the rest to do."""
  status, items = each["status"], []
  done, total = status["progress"]["done"], status["progress"]["total"]
  for order in range(1, total + 1):
    number, moving = status["number"] + order, order == done + 1 and each.get("state") != "quiet"
    url = f"https://git.example.com/example/api/issues/{number}"
    item = {"metadata": {"name": f"example-api-2d2582a082-{number}"}, "status": {"repository": "example/api", "number": number, "title": status["next"]["title"] if number == status["next"]["number"] else f"Step {order} of the journey", "url": url, "order": order, "state": "closed" if order <= done else "inProgress" if moving else "todo", "pullRequests": []}, "activity": {"agents": 0}}
    if order <= done:
      item["status"]["closedAt"] = (NOW - datetime.timedelta(hours=20 * (done + 1 - order))).isoformat()
    if moving:
      item["status"]["pullRequests"] = [{"number": 9200 + order, "state": "open", "url": f"https://git.example.com/example/api/pull/{9200 + order}"}]
      if "last" in each["activity"]:
        last = each["activity"]["last"]
        item["activity"] = {"agents": 1, "working": [{"item": last["item"], "agent": last["agent"], "worker": last["worker"], "since": "2026-12-25T13:10:00Z"}], "last": last} if each["activity"]["agents"] else {"agents": 0, "last": last}
        item["activity"] |= {name: said for name, said in each["activity"].items() if name == "asks"}
    items.append(item)
  return items


LONG = "The portal, the CLI and every agent say the same words for the same thing, in every language a person may choose, on any screen"
DENIED = (403, {"error": {"code": "Forbidden", "message": "not allowed"}})
MISSING = (404, {"error": {"code": "NotFound", "message": "journey 1 does not exist"}})
AWAY = (503, {"error": {"code": "ReefMissing", "message": "the board reef is not installed"}})


class Stand:
  """The portal's files, the board Reef's screen and the one route it reads. answer is a list of journeys, or a status and a
  body; held, when set, keeps the answer until it is released."""

  def __init__(self, answer=NINE, held=False, events=None, may=False):
    files = portal.files()
    self.answer, self.asked, self.free = answer, [], threading.Event()
    # steps: a status and a body in the place of a journey's own Items; closed: the journeys only their own route answers.
    # slow: the end of the one name whose steps wait for steps_free; None, everyone's.
    self.steps, self.closed, self.steps_free, self.slow = None, [], threading.Event(), None
    self.steps_free.set()
    # events: what the followed list gives, then each one say() adds, until cut(); None, there is no such list. refusal: a status and
    # a body in its place.
    # now: the server's clock, the page's until a test sets another.
    self.now = NOW
    # may: can-i's answer on the order of the journeys, None for none. orders: the ones asked for. version: the order's, which a saved
    # one moves. ordering: a status and a body in the place of the order's answer; it waits for order_free.
    self.may, self.orders, self.version, self.ordering, self.order_free = may, [], "a" * 12, None, threading.Event()
    self.order_free.set()
    self.events, self.refusal, self.cuts, self.changed = events, None, 0, threading.Condition()
    if not held:
      self.free.set()
    stand = self
    answers = {
      "/config.json": {"issuer": "https://auth.example.com/realms/nereus", "clientId": "nereus-portal", "publicUrl": "https://portal.example.com"},
      "/v1/me": {**navigation.ANA, "user": "ana"}, "/v1/screens": {"items": ITEMS}, "/v1/status": navigation.GOOD,
    }

    class Handler(http.server.BaseHTTPRequestHandler):
      def log_message(self, *args):
        pass

      def date_time_string(self, timestamp=None):
        return stand.now.strftime("%a, %d %b %Y %H:%M:%S GMT")

      def whole(self, code, kind, data):
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(data)))
        for key, value in portal.headers("https://auth.example.com").items():
          self.send_header(key, value)
        self.end_headers()
        with contextlib.suppress(OSError):
          self.wfile.write(data)

      def json(self, code, body):
        self.whole(code, "application/json", json.dumps(body).encode())

      def followed(self):
        self.send_response(200)
        self.send_header("Content-Type", "application/x-ndjson")
        self.end_headers()
        given, whole, cuts = 0, False, stand.cuts
        while True:
          with stand.changed:
            stand.changed.wait_for(lambda: not whole or len(stand.events) > given or stand.cuts != cuts, 30)
            fresh, given = stand.events[given:], len(stand.events)
          try:
            self.wfile.write(("".join(json.dumps(each) + "\n" for each in fresh) + ("" if whole else "\n")).encode())
            self.wfile.flush()
          except OSError:
            return
          whole = True
          if stand.cuts != cuts:
            return

      def do_GET(self):
        path = self.path.partition("?")[0]
        js = "text/javascript; charset=utf-8"
        stand.asked.append(self.path)
        if path == "/vendor/oidc-client-ts-3.5.0.min.js":
          self.whole(200, js, navigation.OIDC.encode())
        elif path == FOLLOW and (stand.refusal or stand.events is not None):
          if stand.refusal:
            self.json(*stand.refusal)
          else:
            self.followed()
        elif path == JOURNEYS:
          stand.free.wait(30)
          self.json(*(stand.answer if isinstance(stand.answer, tuple) else (200, {"version": stand.version, "items": stand.answer})))
        elif path == ITEMS_OF:
          name = self.path.partition("journey=")[2]
          if stand.slow is None or name.endswith(stand.slow):
            stand.steps_free.wait(30)
          self.json(*(stand.steps if isinstance(stand.steps, tuple) else (200, {"items": steps_of(stand.found(name))}) if stand.found(name) else MISSING))
        elif path.startswith(f"{JOURNEYS}/"):
          found = stand.found(path.rpartition("/")[2])
          self.json(*((200, {"object": found}) if found else MISSING))
        elif path in answers:
          self.json(200, answers[path])
        elif path.startswith("/reefs/board/ui/") and (UI / path.rsplit("/", 1)[1]).is_file():
          name = path.rsplit("/", 1)[1]
          self.whole(200, js if name.endswith(".js") else "text/css; charset=utf-8", (UI / name).read_bytes())
        elif path != "/sw.js" and path in files:
          self.whole(200, portal.content_type(files[path]), files[path].read_bytes())
        else:
          self.json(404, {})

      def body(self):
        return json.loads(self.rfile.read(int(self.headers["Content-Length"])))

      def do_POST(self):
        asked = self.body()
        known = self.path == "/v1/authorization/can-i" and asked == {"verb": "apply", "reef": "board", "kinds": "journeys"} and stand.may is not None
        self.json(*((200, {"allowed": stand.may}) if known else AWAY))

      def do_PUT(self):
        asked = self.body()
        stand.orders.append((self.path, asked))
        stand.order_free.wait(30)
        refusal = stand.ordering.pop(0) if isinstance(stand.ordering, list) and stand.ordering else stand.ordering  # a list: one for each write
        if refusal:
          self.json(*refusal)
          return
        stand.reorder(asked["journeys"], "b" * 12)
        self.json(200, {"version": stand.version, "result": "configured", "previous": asked["version"], "replaced": [], "journeys": asked["journeys"]})

    self.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    self.url = f"http://127.0.0.1:{self.server.server_port}"
    threading.Thread(target=self.server.serve_forever, daemon=True).start()

  def found(self, name):
    """The Journey with this name or number, one of the list or a closed one."""
    listed = self.answer if isinstance(self.answer, list) else NINE
    return next((each for each in [*listed, *self.closed] if name in (each["metadata"]["name"], str(each["status"]["number"]))), None)

  def reorder(self, names, version):
    """The order as somebody saved it."""
    self.answer = [{**self.found(str(name)), "spec": {"priority": place}} for place, name in enumerate(names, 1)]
    self.version = version

  def say(self, *events):
    with self.changed:
      self.events += events
      self.changed.notify_all()

  def cut(self, refusal=None):
    """Ends the followed list; refusal, a status and a body, answers the next ones."""
    with self.changed:
      self.refusal, self.cuts = refusal, self.cuts + 1
      self.changed.notify_all()

  def close(self):
    self.cut()
    self.free.set()
    self.steps_free.set()
    self.order_free.set()
    self.server.shutdown()


@pytest.fixture
def journeys():
  """Opens the portal's Journeys on a phone, the clock at NOW and motion reduced. At the end: no page error, no CSP violation,
  no request to another origin."""
  pytest.importorskip("playwright")
  from playwright import sync_api
  opens = []
  with sync_api.sync_playwright() as playwright:
    browser = navigation.chromium(playwright)

    def opened(width=390, height=844, scheme="light", locale="en-US", **stand):
      stand = Stand(**stand)
      context = browser.new_context(viewport={"width": width, "height": height}, device_scale_factor=1, color_scheme=scheme, locale=locale, timezone_id="UTC", reduced_motion="reduce", has_touch=True)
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


def screen_of(page):
  return page.locator("nereus-journeys")


def refresh(page):
  """The read a timer makes, asked now."""
  screen_of(page).evaluate("(screen) => screen.refresh()")


def finger(page):
  """A real finger's touch through the browser's own input, never a synthetic event."""
  cdp = page.context.new_cdp_session(page)

  def drag(node, dx, dy):
    box = node.bounding_box()
    x, y = box["x"] + box["width"] / 2, box["y"] + min(box["height"] / 2, 60)
    cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": x, "y": y}]})
    for part in range(1, 6):
      cdp.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [{"x": x + dx * part / 5, "y": y + dy * part / 5}]})
    cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})

  return drag


def test_the_one_that_waits_is_on_the_main_shot_and_the_others_follow_by_priority(journeys):
  opened, expect = journeys
  page = opened()
  screen = screen_of(page)
  expect(screen.locator("#title")).to_have_text("#9131 Rate limits hold across every replica")
  expect(screen.locator(".shot .nk-state-chip")).to_have_text("Waits for you")
  expect(screen.locator(".shot .pos")).to_have_text("2 of 9")
  expect(screen.locator(".row .jtitle .num")).to_have_text(["#9101", "#9141", "#9111", "#9121"])
  expect(screen.locator(".head .line")).to_have_text("3 moving · 1 waits for you · 1 red · 4 quiet")
  screen.get_by_role("button", name="4 quiet").click()
  expect(screen.locator(".row .jtitle .num")).to_have_text(["#9101", "#9141", "#9111", "#9121", "#9171", "#9161", "#9151", "#9181"])
  expect(screen.get_by_role("button", name="Prioritise")).to_have_count(0)  # this person may not (#4439)
  expect(screen.locator(".report")).to_contain_text("doto step-9137 #9137 asks: Should a call over the limit wait or fail at once? · 14 min ago")
  expect(screen.locator(".forecast").get_by_role("img", name="50% by Wed · 85% by Fri next week")).to_be_visible()
  assert {path for path in page.stand.asked if path.startswith("/v1/board")} == {JOURNEYS}


def test_with_what_the_api_says_today_every_journey_has_its_row_and_nothing_is_invented(journeys):
  opened, expect = journeys
  screen = screen_of(opened(answer=TODAY))
  expect(screen.locator(".shot .pos")).to_have_text("1 of 9")
  expect(screen.locator(".row")).to_have_count(8)
  expect(screen.locator(".head .line")).to_have_text("9 open")
  expect(screen.locator(".figures > div")).to_have_text(["Agents nownot known", "Open pull requests2"])
  expect(screen.locator(".nk-state-chip")).to_have_count(0)
  expect(screen.locator(".forecast")).to_have_text("ForecastToo early to forecast")


def test_next_previous_a_row_and_a_swipe_move_the_main_shot(journeys):
  opened, expect = journeys
  page = opened()
  screen, drag = screen_of(page), finger(page)
  position = screen.locator(".shot .pos")
  screen.locator(".shot").get_by_role("button", name="Next journey").click()
  expect(position).to_have_text("3 of 9")
  expect(screen.locator(".shot").get_by_role("button", name="Next journey")).to_be_focused()
  drag(screen.locator(".shot .under"), -140, 5)
  expect(position).to_have_text("4 of 9")
  drag(screen.locator(".shot .under"), 140, 5)
  expect(position).to_have_text("3 of 9")
  drag(screen.locator(".shot .under"), 20, -140)  # a scroll, not a swipe
  expect(position).to_have_text("3 of 9")
  screen.locator(".row", has_text="#9101").click()
  expect(position).to_have_text("1 of 9")
  expect(position).to_be_focused()
  screen.locator(".shot").get_by_role("button", name="Previous journey").click()
  expect(position).to_have_text("9 of 9")
  refresh(page)
  expect(position).to_have_text("9 of 9")  # the person went there: the ladder does not take it back


def test_the_picker_goes_to_a_journey_and_the_phone_s_back_closes_it(journeys):
  opened, expect = journeys
  page = opened()
  screen, drag = screen_of(page), finger(page)
  picker, position, address = screen.locator("#picker"), screen.locator(".shot .pos"), page.url
  stepped = "() => history.state && history.state.nereusLayer === true"
  position.click()
  expect(picker).to_be_visible()
  expect(picker.locator(".prow")).to_have_count(9)
  expect(picker.locator("[aria-current]")).to_be_focused()
  page.wait_for_function(stepped)
  page.go_back()
  expect(picker).to_be_hidden()
  expect(position).to_be_focused()
  assert page.url == address
  position.click()
  page.wait_for_function(stepped)
  picker.locator(".prow", has_text="#9161").click()
  expect(picker).to_be_hidden()
  expect(position).to_have_text("7 of 9")
  page.wait_for_function("() => !(history.state && history.state.nereusLayer)")
  for close in (lambda: page.keyboard.press("Escape"), lambda: page.mouse.click(195, 60), lambda: drag(screen.locator(".picker-head"), 4, 150)):
    position.click()
    page.wait_for_function(stepped)
    close()
    expect(picker).to_be_hidden()
    page.wait_for_function("() => !(history.state && history.state.nereusLayer)")
  expect(position).to_have_text("7 of 9")


def test_what_is_read_while_the_picker_is_open_waits_for_it_to_close(journeys):
  opened, expect = journeys
  page = opened(answer=NINE[:1] + NINE[3:])
  screen = screen_of(page)
  position = screen.locator(".shot .pos")
  expect(position).to_have_text("1 of 7")
  position.click()
  page.wait_for_function("() => history.state && history.state.nereusLayer === true")
  page.stand.answer = NINE
  refresh(page)
  expect(position).to_have_text("1 of 7")
  page.keyboard.press("Escape")
  expect(position).to_have_text("2 of 9")


def test_fold_leaves_the_strip_and_every_row_and_pin_holds_against_the_ladder(journeys):
  opened, expect = journeys
  page = opened(answer=NINE[:1] + NINE[3:])
  screen = screen_of(page)
  expect(screen.locator("#title")).to_contain_text("#9101")
  screen.locator(".shot").get_by_role("button", name="Pin").click()
  expect(screen.locator(".shot [data-action=pin]")).to_have_attribute("aria-pressed", "true")
  expect(screen.locator("#said")).to_have_text("Pinned on #9101")
  page.stand.answer = NINE
  refresh(page)
  expect(screen.locator(".shot .pos")).to_have_text("1 of 9")
  screen.locator(".shot [data-action=fold]").click()
  expect(screen.locator(".shot")).to_have_count(0)
  expect(screen.locator(".row")).to_have_count(9)
  expect(screen.locator("#compact .name")).to_be_visible()
  expect(screen.locator("#compact [data-action=fold]")).to_be_focused()
  screen.locator("#compact").get_by_role("button", name="Next journey").click()
  expect(screen.locator(".row[aria-current]")).to_contain_text("#9131")  # the pin follows the person
  screen.locator("#compact [data-action=fold]").click()
  expect(screen.locator(".shot .pos")).to_have_text("2 of 9")
  expect(screen.locator(".shot [data-action=pin]")).to_have_attribute("aria-pressed", "true")
  page.stand.answer = NINE[:1] + NINE[2:]
  refresh(page)
  expect(screen.locator("#title")).to_contain_text("#9141")  # the one pinned was closed: the ladder chooses again
  expect(screen.locator(".shot [data-action=pin]")).to_have_attribute("aria-pressed", "false")


def test_the_strip_comes_back_in_a_compact_header_once_the_title_scrolls_away(journeys):
  opened, expect = journeys
  screen = screen_of(opened())
  compact = screen.locator("#compact")
  expect(screen.locator("#title")).to_be_visible()
  expect(compact).to_be_hidden()
  screen.locator("#scroll").evaluate("(node) => { node.scrollTop = 300; }")
  expect(compact).to_be_visible()
  compact.get_by_role("button", name="Next journey").click()
  expect(compact.locator(".pos")).to_have_text("3 of 9")
  expect(compact.get_by_role("button", name="Next journey")).to_be_focused()


def test_the_screen_says_nothing_live_itself_and_the_shell_does(journeys):
  opened, expect = journeys
  page = opened()
  expect(screen_of(page).locator("#title")).to_be_visible()
  expect(page.locator("#shell-live-text")).to_have_text("Live")
  expect(screen_of(page).locator(".nk-refresh, .nk-fab")).to_have_count(0)
  expect(page.locator(".nk-fab-menu")).to_be_hidden()


def test_the_first_load_has_the_shape_of_the_card_and_three_rows(journeys):
  opened, expect = journeys
  page = opened(held=True)
  screen = screen_of(page)
  expect(screen.locator("#scroll")).to_have_attribute("aria-busy", "true")
  expect(screen.locator(".shot")).to_have_count(1)
  expect(screen.locator("div.row")).to_have_count(3)
  expect(screen.locator("button:visible")).to_have_count(0)
  page.wait_for_timeout(300)
  baseline.matches(page, "journeys-loading-390x844-light")
  page.stand.free.set()
  expect(screen.locator("#title")).to_be_visible()
  expect(screen.locator("#scroll")).to_have_attribute("aria-busy", "false")


@pytest.mark.parametrize("locale", ["en-US", "pt-BR"])
@pytest.mark.parametrize(("answer", "title", "action"), [
  ([], {"en-US": "No journeys yet", "pt-BR": "Ainda não há jornadas"}, None),
  (DENIED, {"en-US": "You may not read the journeys", "pt-BR": "Você não pode ler as jornadas"}, None),
  (AWAY, {"en-US": "The journeys could not be read", "pt-BR": "Não foi possível ler as jornadas"}, {"en-US": "Try again", "pt-BR": "Tentar de novo"}),
])
def test_what_cannot_be_shown_is_said_in_words(journeys, answer, title, action, locale):
  opened, expect = journeys
  page = opened(answer=answer, locale=locale)
  screen = screen_of(page)
  expect(screen.locator(".nk-empty h2")).to_have_text(title[locale])
  baseline.assert_no_overflow(page)
  if action is None:
    expect(screen.locator("button:visible")).to_have_count(0)
    return
  expect(screen.locator(".nk-empty-text")).to_have_text("the board reef is not installed")
  expect(screen.locator(".nk-empty .nk-button")).to_have_css("height", "44px")
  page.stand.answer = NINE
  screen.get_by_role("button", name=action[locale]).click()
  expect(screen.locator("#title")).to_be_visible()


def test_a_failed_read_keeps_the_list_with_the_time_of_the_last_good_one(journeys):
  opened, expect = journeys
  page = opened()
  screen = screen_of(page)
  expect(screen.locator("#title")).to_be_visible()
  page.stand.answer = AWAY
  refresh(page)
  expect(screen.locator(".nk-notice")).to_contain_text("Could not update · last read 14:20")
  expect(screen.locator(".row")).to_have_count(4)
  page.stand.answer = NINE
  screen.get_by_role("button", name="Try again").click()
  expect(screen.locator(".nk-notice")).to_have_count(0)
  expect(screen.locator(".shot .pos")).to_be_focused()
  screen.locator(".shot .pos").click()
  expect(screen.locator("#picker")).to_be_visible()
  page.stand.answer = DENIED
  refresh(page)
  expect(screen.locator("#picker")).to_be_hidden()
  expect(screen.locator(".nk-empty h2")).to_have_text("You may not read the journeys")
  expect(screen).not_to_contain_text("9101")  # what the person may no longer read leaves the page


def test_a_failed_read_over_an_empty_list_is_said_above_the_empty_state(journeys):
  opened, expect = journeys
  page = opened(answer=[])
  screen = screen_of(page)
  expect(screen.locator(".nk-empty h2")).to_have_text("No journeys yet")
  page.stand.answer = AWAY
  refresh(page)
  expect(screen.locator(".nk-notice")).to_contain_text("Could not update · last read 14:20")
  expect(screen.locator(".nk-empty h2")).to_have_text("No journeys yet")
  page.stand.answer = NINE
  screen.get_by_role("button", name="Try again").click()
  expect(screen.locator(".shot .pos")).to_be_focused()


def test_unpinned_the_ladder_chooses_again_at_the_next_read(journeys):
  opened, expect = journeys
  page = opened()
  screen = screen_of(page)
  screen.locator(".shot").get_by_role("button", name="Next journey").click()
  screen.locator(".shot [data-action=pin]").click()
  refresh(page)
  expect(screen.locator(".shot .pos")).to_have_text("3 of 9")
  screen.locator(".shot [data-action=pin]").click()
  expect(screen.locator(".shot .pos")).to_have_text("3 of 9")
  refresh(page)
  expect(screen.locator(".shot .pos")).to_have_text("2 of 9")


def press(page, node):
  """A finger put down on a node: up() lifts it where it is, cancel() is the browser's own."""
  node.scroll_into_view_if_needed()
  cdp, box = page.context.new_cdp_session(page), node.bounding_box()
  cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": box["x"] + 40, "y": box["y"] + 20}]})
  return lambda: cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []}), lambda: cdp.send("Input.dispatchTouchEvent", {"type": "touchCancel", "touchPoints": []})


@pytest.mark.parametrize("where", [".shot .under", ".row", ".head"])
def test_nothing_is_drawn_under_a_finger_and_what_was_read_is_drawn_once_it_lifts(journeys, where):
  opened, expect = journeys
  page = opened()
  screen = screen_of(page)
  expect(screen.locator("#title")).to_be_visible()
  for answer, count in ((AWAY, 1), (NINE, 0)):  # a read that fails, then one that recovers
    _, cancel = press(page, screen.locator(where).first)
    page.stand.answer = answer
    refresh(page)
    page.wait_for_timeout(300)
    expect(screen.locator(".nk-notice")).to_have_count(1 - count)
    cancel()
    expect(screen.locator(".nk-notice")).to_have_count(count)
  up, _ = press(page, screen.locator(".head"))
  page.stand.answer = AWAY
  refresh(page)
  up()
  expect(screen.locator(".nk-notice")).to_have_count(1)


def test_a_tap_on_a_row_is_not_lost_to_a_read_that_ends_under_it(journeys):
  opened, expect = journeys
  page = opened()
  screen = screen_of(page)
  up, _ = press(page, screen.locator(".row", has_text="#9111"))
  page.stand.answer = AWAY
  refresh(page)
  up()
  expect(screen.locator("#title")).to_contain_text("#9111")
  expect(screen.locator(".nk-notice")).to_have_count(1)


def test_a_refusal_takes_the_journeys_away_even_under_a_finger(journeys):
  opened, expect = journeys
  page = opened()
  screen = screen_of(page)
  press(page, screen.locator(".shot .under"))
  page.stand.answer = DENIED
  refresh(page)
  expect(screen.locator(".nk-empty h2")).to_have_text("You may not read the journeys")


def reads(page):
  return page.stand.asked.count(JOURNEYS)


def later(page, seconds):
  """The page's clock, moved on; its timers run on the real one."""
  page.clock.set_fixed_time(NOW + datetime.timedelta(seconds=seconds))


def test_it_reads_again_after_thirty_seconds_and_not_before(journeys):
  opened, expect = journeys
  page = opened()
  screen = screen_of(page)
  expect(screen.locator("#title")).to_be_visible()
  page.stand.answer = NINE[:1]
  later(page, 29)
  page.wait_for_timeout(6000)  # one tick at least
  expect(screen.locator(".shot .pos")).to_have_text("2 of 9")
  later(page, 31)
  expect(screen.locator(".shot .pos")).to_have_text("1 of 1", timeout=10000)
  assert reads(page) == 2


def test_a_read_that_hangs_ends_and_try_again_works(journeys):
  opened, expect = journeys
  page = opened(held=True)
  screen = screen_of(page)
  expect(screen.locator("#scroll")).to_have_attribute("aria-busy", "true")
  later(page, 11)
  expect(screen.locator(".nk-empty-text")).to_have_text("The platform did not answer. Check the connection.", timeout=10000)
  page.stand.free.set()
  screen.get_by_role("button", name="Try again").click()
  expect(screen.locator(".shot .pos")).to_be_focused()


LIVE = "(value) => { document.documentElement.setAttribute('data-live', value); document.dispatchEvent(new CustomEvent('nereus-prefs')); }"


def test_live_turned_off_and_on_after_a_failed_read_draws_at_once(journeys):
  opened, expect = journeys
  page = opened()
  screen = screen_of(page)
  expect(screen.locator("#title")).to_be_visible()
  page.stand.answer = AWAY
  refresh(page)
  notice = screen.locator(".nk-notice:not(#manual *)")
  expect(notice).to_have_count(1)
  asked = reads(page)
  page.evaluate(LIVE, "off")
  expect(notice).to_have_count(0, timeout=2000)  # the shell's line says it
  page.evaluate(LIVE, "on")
  expect(notice).to_have_count(1, timeout=2000)
  assert reads(page) == asked


def test_with_live_off_a_refusal_has_a_way_to_read_again(journeys):
  opened, expect = journeys
  page = opened()
  screen = screen_of(page)
  expect(screen.locator("#title")).to_be_visible()
  page.evaluate(LIVE, "off")
  page.stand.answer = DENIED
  refresh(page)
  expect(screen.locator(".nk-empty h2")).to_have_text("You may not read the journeys")
  page.stand.answer = NINE
  screen.get_by_role("button", name="Try again").click()
  expect(screen.locator(".shot .pos")).to_have_text("2 of 9")


def test_a_finger_on_a_row_of_the_picker_when_back_closes_it_chooses_nothing_and_frees_the_screen(journeys):
  opened, expect = journeys
  page = opened()
  screen = screen_of(page)
  screen.locator(".shot .pos").click()
  page.wait_for_function("() => history.state && history.state.nereusLayer === true")
  up, _ = press(page, screen.locator("#picker .prow", has_text="#9161"))
  page.go_back()
  expect(screen.locator("#picker")).to_be_hidden()
  up()
  page.wait_for_timeout(600)
  expect(screen.locator(".shot .pos")).to_have_text("2 of 9")
  page.stand.answer = AWAY
  refresh(page)
  expect(screen.locator(".nk-notice")).to_have_count(1)  # drawn: no finger is held to be down
  screen.locator(".row", has_text="#9111").click()
  expect(screen.locator(".shot .pos")).to_have_text("4 of 9")


def test_a_row_tapped_while_the_picker_closes_chooses_nothing(journeys):
  opened, expect = journeys
  page = opened()
  screen = screen_of(page)
  screen.locator(".shot .pos").click()
  page.wait_for_function("() => history.state && history.state.nereusLayer === true")
  # A phone's back is the dialog's cancel in some browsers: the step of the history is still on its way when the tap comes.
  screen.evaluate("""(screen) => { screen.shadowRoot.getElementById('picker').dispatchEvent(new Event('cancel', { cancelable: true }));
    screen.shadowRoot.querySelector('.prow:last-child').click(); }""")
  expect(screen.locator("#picker")).to_be_hidden()
  page.wait_for_timeout(200)
  expect(screen.locator(".shot .pos")).to_have_text("2 of 9")


SHOWN = "(screen) => screen.dispatchEvent(new CustomEvent('nereus-screen-shown'))"


def test_coming_back_reads_at_once_and_with_live_off_the_shell_s_line_does(journeys):
  opened, expect = journeys
  page = opened()
  screen = screen_of(page)
  expect(screen.locator("#title")).to_be_visible()
  expect(screen.locator(".nk-refresh")).to_have_count(0)
  page.stand.answer = NINE[:1]
  screen.evaluate(SHOWN)
  expect(screen.locator(".shot .pos")).to_have_text("1 of 1")
  page.evaluate(LIVE, "off")
  line = screen.locator(".nk-refresh")
  expect(line).to_be_visible()
  expect(line).to_contain_text("Updated")
  baseline.assert_no_overflow(page)
  page.stand.answer = NINE
  screen.evaluate(SHOWN)
  page.wait_for_timeout(500)
  expect(screen.locator(".shot .pos")).to_have_text("1 of 1")
  line.get_by_role("button", name="Refresh").click()
  expect(screen.locator(".row")).to_have_count(8 - 4)
  page.evaluate(LIVE, "on")
  expect(line).to_be_hidden()


CONTROLS = """(screen) => {
  const root = screen.shadowRoot, out = [];
  const within = (node, box) => { const a = node.getBoundingClientRect(), b = box.getBoundingClientRect(); return a.left >= b.left - .5 && a.right <= b.right + .5; };
  for (const strip of root.querySelectorAll('.strip')) {
    if (!strip.getClientRects().length) continue;
    const buttons = [...strip.querySelectorAll('button')], tops = new Set(buttons.map((each) => Math.round(each.getBoundingClientRect().top)));
    if (tops.size !== 1) out.push('the strip wraps');
    for (const [at, button] of buttons.entries()) {
      const size = button.getBoundingClientRect(), after = buttons[at + 1]?.getBoundingClientRect();
      if (!within(button, strip)) out.push('past the strip: ' + button.dataset.action);
      if (size.width < 44 || size.height < 44) out.push('under 44 px: ' + button.dataset.action);
      if (after && size.right > after.left + .5) out.push('over the next: ' + button.dataset.action);
      if (button.scrollWidth > button.clientWidth) out.push('cut: ' + button.dataset.action);
    }
  }
  for (const node of root.querySelectorAll('.nk-tile-label, .nk-tile-value, .nk-state-chip, .nk-button, .quiet')) if (node.scrollWidth > node.clientWidth) out.push('cut: ' + node.textContent);
  for (const button of root.querySelectorAll('button')) if (button.getClientRects().length && button.getBoundingClientRect().height < 44) out.push('low: ' + button.textContent);
  for (const id of ['scroll', 'picker-rows']) if (root.getElementById(id).scrollWidth > root.getElementById(id).clientWidth) out.push(id + ' scrolls sideways');
  return out;
}"""


@pytest.mark.parametrize("locale", ["en-US", "pt-BR"])
@pytest.mark.parametrize("width", [340, 360, 390, 412])
def test_nothing_passes_the_screen_s_edge_in_either_language(journeys, width, locale):
  opened, expect = journeys
  long = json.loads(json.dumps([*NINE, *NINE[5:]]))
  for place, each in enumerate(long, 1):
    each["metadata"]["name"] = f"example-api-2d2582a082-{9100 + place}"
    each["status"] |= {"number": 9100 + place, "title": LONG, "progress": {"done": 14, "total": 38}}
  page = opened(width, locale=locale, answer=long)
  screen = screen_of(page)

  def fits(where):
    # Read again until the page gets there, so a slow machine is no failure; what still does not fit is named.
    for _ in range(30):
      found = screen.evaluate(CONTROLS)
      if not found:
        break
      page.wait_for_timeout(100)
    assert not found, where
    baseline.assert_no_overflow(page)

  expect(screen.locator("#title")).to_contain_text(LONG)
  expect(screen.locator(".shot #title")).to_have_css("height", "50px")  # two lines, the rest behind an ellipsis
  expect(screen.locator(".row .jtitle").first).to_have_css("height", "20px")
  expect(screen.locator(".row").first).to_have_accessible_name(re.compile(re.escape(LONG)))
  fits("the list")
  screen.locator(".shot [data-action=previous]").click()
  screen.locator(".shot [data-action=previous]").click()
  screen.locator(".shot [data-action=pin]").click()
  expect(screen.locator(".shot .pos b")).to_have_text("13")
  fits("pinned, two digits")
  page.stand.answer = AWAY
  refresh(page)
  expect(screen.locator(".nk-notice")).to_be_visible()
  fits("a failed read")
  screen.locator(".shot [data-action=fold]").click()
  expect(screen.locator(".row")).to_have_count(13)
  fits("folded")
  screen.locator("#compact .pos").click()
  expect(screen.locator("#picker")).to_be_visible()
  fits("the picker")


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("locale", ["en-US", "pt-BR"])
def test_the_list_matches_its_baseline(journeys, scheme, locale):
  opened, expect = journeys
  page = opened(scheme=scheme, locale=locale)
  expect(screen_of(page).locator("#title")).to_be_visible()
  baseline.matches(page, f"journeys-{locale[:2]}-390x844-{scheme}")


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("state", ["today", "folded", "picker", "compact", "none"])
def test_each_state_matches_its_baseline(journeys, scheme, state):
  opened, expect = journeys
  page = opened(scheme=scheme, answer={"today": TODAY, "none": []}.get(state, NINE))
  screen = screen_of(page)
  expect(screen.locator("#title, .nk-empty").first).to_be_visible()
  if state == "folded":
    screen.locator(".shot [data-action=fold]").click()
    expect(screen.locator(".row")).to_have_count(9)
  if state == "picker":
    screen.locator(".shot .pos").click()
    expect(screen.locator("#picker [aria-current]")).to_be_focused()
  if state == "compact":
    screen.locator("#scroll").evaluate("(node) => { node.scrollTop = 300; }")
    expect(screen.locator("#compact")).to_be_visible()
  baseline.matches(page, f"journeys-{state}-390x844-{scheme}")
