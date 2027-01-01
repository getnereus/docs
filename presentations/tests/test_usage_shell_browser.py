"""Usage in the portal's shell (#2950, journey #2942): the reference Reef's real screen (controllers/reference/ui/) inside
the real portal (index.html, app.js, kit.css, split.js), signed in through the stand-in of oidc-client-ts, on a stand-in
API with fixed data. Week, Days and Days off are the shell's tabs and Add a day off its main action; Week and Days are the
board (the week's card and today's beside the chart's card), Days off the kit's Split, whose rows write through the same
routes the sheets do (a dated day's reason and its delete, a day of every week's reason and its delete, a new day off, and
the exceptions of #3630, a work day on one date of a day off), each write read back; a tap on a day of the chart still opens its sheet; before the first read the board is the kit's skeleton.
Screenshot baselines as in test_approvals_baseline_browser.py (NEREUS_UPDATE_BASELINES=1 writes them again). Skips when
there is no browser."""
import datetime
import http.server
import json
import pathlib
import threading
import time

import pytest

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parents[2]
UI = REPO / "controllers" / "reference" / "ui"


def load(name, path):
  import importlib.machinery
  import importlib.util
  loader = importlib.machinery.SourceFileLoader(name, str(path))
  module = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
  loader.exec_module(module)
  return module


navigation = load("portal_navigation_browser", HERE / "test_portal_navigation_browser.py")
baseline = load("approvals_baseline_browser", HERE / "test_approvals_baseline_browser.py")
# This copy of the comparison only: besides the faint pixel of the home Approvals allows for, the shell's FAB (#3153), drawn
# when the screen declares it, lands on one of two antialiased edges from one load to the next (five pixels at its corners).
baseline.PIXELS = 12
portal = navigation.portal

ITEMS = [{"reef": "usage", "tab": "Usage", "element": "nereus-usage", "module": "usage.js", "icon": "gauge"}]
# The frozen clock: four minutes after the reading below.
NOW = "2026-11-26T22:10:00Z"


def day(date, kind, share, total, adjusted, allowance, spent, off=None, **more):
  return {"date": date, "start": f"{date}T03:00:00Z", "kind": kind, "share": share, "total": total, "estimate": False, "ideal": adjusted,
          "adjusted": adjusted, "allowance": allowance, "spent": spent, **({"off": off} if off else {}), **more}


# A Thursday's reading: a Tuesday off (dated) and the weekend off (the work week), the plan to the reset. Made-up figures.
WINDOW = {
  "name": "weekly", "account": "aaa111", "used": 57.4, "resetsAt": "2026-11-30T03:00:00Z", "readAt": "2026-11-26T22:06:00Z",
  "timeZone": "America/Sao_Paulo", "ready": True, "reset": False, "forecast": 92.0, "pace": "steady", "todayGoal": 64,
  "days": [
    day("2026-11-23", "gone", 18, 18, 16, 16, 18),
    day("2026-11-24", "gone", 0, 18, 18, 0, 0, off="Sick"),
    day("2026-11-25", "gone", 20, 38, 36, 18, 20),
    day("2026-11-26", "today", 20, 58, 54, 26, 20, projected=61),
    day("2026-11-27", "plan", 34, 92, 100, 21, 34, projected=92),
    day("2026-11-28", "plan", 0, 92, 100, 0, 0, off="Weekend", projected=92),
    day("2026-11-29", "plan", 0, 92, 100, 0, 0, off="Weekend", projected=92),
  ],
}
DAYOFFS = {"items": [{"date": "2026-11-24", "weekday": "tue", "reason": "Sick", "account": "aaa111"},
                     {"date": "2026-12-25", "weekday": "fri", "reason": "Christmas", "account": "aaa111"}]}
WORKWEEK = {"off": [{"weekday": "sat", "reason": "Weekend"}, {"weekday": "sun", "reason": "Weekend"}], "account": "aaa111"}

# #3630, the approved mockup exceptions.html: that week with its Saturday worked, three exceptions to the Saturdays (one before
# the week) and one to Christmas.
RELEASE = {"/v1/usage/windows/weekly": {**WINDOW, "days": [
  *WINDOW["days"][:4],
  day("2026-11-27", "plan", 17, 75, 77, 17, 17, projected=75),
  day("2026-11-28", "plan", 17, 92, 100, 17, 17, projected=92),
  WINDOW["days"][6],
]}, "/v1/usage/workdays": {"items": [
  {"date": "2026-11-14", "weekday": "sat", "reason": "Inventory", "account": "aaa111"},
  {"date": "2026-11-28", "weekday": "sat", "reason": "Release", "account": "aaa111"},
  {"date": "2026-12-12", "weekday": "sat", "reason": "", "account": "aaa111"},
  {"date": "2026-12-25", "weekday": "fri", "reason": "Year-end close", "account": "aaa111"},
]}}


class Stand:
  """The portal's files, the reference Reef's screen and the usage routes. A write is kept in writes as [method, path, body]
  and changes what is read after it, as the API does (kept). hold keeps the week's answer back until release(), to show the
  loading state; slow, an Event, keeps every write's until it is set; more gives other answers, by path (None for a 404, an API
  with no such route). refuse, when set, is every write's (code, body), refusals one path's alone, and failing one read's."""

  def __init__(self, hold=False, more=None):
    files = portal.files()
    self.writes = []
    self.held = threading.Event()
    if not hold:
      self.held.set()
    answers = {"/v1/usage/windows/weekly": WINDOW, "/v1/usage/dayoffs": DAYOFFS, "/v1/usage/workdays": {"items": []}, "/v1/usage/workweek": WORKWEEK, **(more or {})}
    answers = {path: json.loads(json.dumps(answer)) for path, answer in answers.items() if answer is not None}
    self.answers = answers
    self.refuse = None
    self.refusals, self.failing, self.reads = {}, {}, []
    self.slow = threading.Event()
    self.slow.set()
    stand = self

    class Handler(http.server.BaseHTTPRequestHandler):
      def log_message(self, *args):
        pass

      def secure(self, code, kind, data):
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(data)))
        for key, value in portal.headers("https://auth.example.com").items():
          self.send_header(key, value)
        self.end_headers()
        self.wfile.write(data)

      def json(self, code, body):
        self.secure(code, "application/json", json.dumps(body).encode())

      def do_GET(self):
        path = self.path.partition("?")[0]
        js = "text/javascript; charset=utf-8"
        if path == "/vendor/oidc-client-ts-3.5.0.min.js":
          self.secure(200, js, navigation.OIDC.encode())
        elif path == "/config.json":
          self.json(200, {"issuer": "https://auth.example.com/realms/nereus", "clientId": "nereus-portal", "publicUrl": "https://portal.example.com"})
        elif path == "/v1/me":
          self.json(200, navigation.ANA)
        elif path == "/v1/screens":
          self.json(200, {"items": ITEMS})
        elif path == "/v1/status":
          self.json(200, navigation.GOOD)
        elif path.startswith("/reefs/usage/ui/") and (UI / path.rsplit("/", 1)[1]).is_file():
          name = path.rsplit("/", 1)[1]
          self.secure(200, js if name.endswith(".js") else "text/css; charset=utf-8", (UI / name).read_bytes())
        elif path in stand.failing:
          self.json(*stand.failing[path])
        elif path in answers:
          stand.reads.append(path)
          if path == "/v1/usage/windows/weekly":
            stand.held.wait(30)
          self.json(200, answers[path])
        elif path == "/sw.js":
          self.secure(404, "text/plain", b"no worker on the stand\n")
        elif path in files:
          self.secure(200, portal.content_type(files[path]), files[path].read_bytes())
        else:
          self.json(404, {})

      def write(self, method):
        length = int(self.headers.get("Content-Length") or 0)
        body = json.loads(self.rfile.read(length)) if length else None
        stand.writes.append([method, self.path, body])
        stand.slow.wait(30)
        self.json(*(stand.refuse or stand.refusals.get(self.path.partition("?")[0]) or stand.kept(method, self.path.partition("?")[0], body or {})))

      def do_PUT(self):
        self.write("PUT")

      def do_DELETE(self):
        self.write("DELETE")

    self.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    self.url = f"http://127.0.0.1:{self.server.server_port}"
    threading.Thread(target=self.server.serve_forever, daemon=True).start()

  def off_by(self, date):
    """The reason of the day off a date has, the dated one first; None for none."""
    weekday = datetime.date.fromisoformat(date).strftime("%a").lower()
    dated = [each for each in self.answers["/v1/usage/dayoffs"]["items"] if each["date"] == date]
    weekly = [each for each in self.answers["/v1/usage/workweek"]["off"] if each["weekday"] == weekday]
    return (dated or weekly or [{"reason": None}])[0]["reason"]

  def kept(self, method, path, body):
    """A write as the API does it (cli/src/nereus/usage_days.py), and its (code, answer): the days off and the work days it
    leaves, and which days of the week are off. The week's figures stay."""
    group, _, date = path.removeprefix("/v1/usage/").partition("/")
    if group == "workweek":
      self.answers[path] = {"off": body["off"], "account": body.get("account", "")}
    else:
      items = self.answers[f"/v1/usage/{group}"]["items"]
      there = [each for each in items if each["date"] == date]
      if method == "DELETE" and not there:
        return 404, {"error": {"code": "NotFound", "message": f"{group} {date} does not exist"}}
      if method == "PUT" and group == "workdays" and self.off_by(date) is None:
        return 400, {"error": {"code": "Invalid", "message": f"{date} is not a day off: a work day is an exception to one"}}
      items[:] = [each for each in items if each["date"] != date]
      if method == "PUT":
        weekday = datetime.date.fromisoformat(date).strftime("%a").lower()
        items.append({"date": date, "weekday": weekday, "reason": body.get("reason", ""), "account": body.get("account", "")})
        items.sort(key=lambda each: each["date"])
    works = self.answers.get("/v1/usage/workdays", {"items": []})["items"]
    works[:] = [each for each in works if self.off_by(each["date"]) is not None]
    for each in self.answers["/v1/usage/windows/weekly"]["days"]:
      off = None if each["date"] in [work["date"] for work in works] else self.off_by(each["date"])
      each.pop("off", None)
      if off is not None and (group != "workweek" or each["kind"] != "gone"):
        each["off"] = off
    return 200, {"result": "ok"}

  def release(self):
    self.held.set()

  def close(self):
    self.held.set()
    self.slow.set()
    self.server.shutdown()


@pytest.fixture
def usage_shell():
  """Opens the portal's Usage at a size, a scheme and a language, the clock frozen at NOW and motion reduced; any request
  to another origin is aborted. At the end: no page error, no CSP violation, nothing outside."""
  pytest.importorskip("playwright")
  from playwright import sync_api
  stands, checks = [], []
  with sync_api.sync_playwright() as playwright:
    browser = navigation.chromium(playwright)

    def opened(width=1440, height=900, scheme="light", locale="en-US", hold=False, motion="reduce", prefs=None, before=None, more=None, failing=None):
      stand = Stand(hold, more)
      stand.failing = failing or {}
      stands.append(stand)
      context = browser.new_context(viewport={"width": width, "height": height}, device_scale_factor=1, color_scheme=scheme, locale=locale,
                                    timezone_id="UTC", reduced_motion=motion)
      outside = []

      def route(request_route):
        outside.append(request_route.request.url)
        request_route.abort()

      context.route(lambda url: not url.startswith((stand.url, "blob:", "data:")), route)
      page = context.new_page()
      page.stand = stand
      page.clock.set_fixed_time(NOW)
      errors = []
      page.add_init_script(navigation.LISTENER)
      if prefs:
        page.add_init_script("".join(f"localStorage.setItem({json.dumps(key)}, {json.dumps(value)});" for key, value in prefs.items()))
      page.on("pageerror", lambda error: errors.append(str(error)))
      # A test's own preparation before the page loads, such as a route that rewrites a stylesheet (#3046).
      if before:
        before(page)
      page.goto(stand.url + "/")
      navigation.through_the_menu(page, 1)
      if not hold:
        page.locator("nereus-usage #board:not([data-loading]) .chart-card .corridor svg").wait_for()
      checks.append((page, errors, outside))
      return page

    yield opened, sync_api.expect
    for page, errors, outside in checks:
      assert page.evaluate("window.__csp") == []
      assert errors == [] and outside == []
    browser.close()
  for stand in stands:
    stand.close()


def settled(page):
  """The shell's FAB and the tabs arrive with the screen's declaration: a moment for them to settle before a picture."""
  page.wait_for_timeout(500)


def box(locator):
  return locator.bounding_box()


def test_the_shell_draws_week_days_and_days_off_as_tabs_and_add_a_day_off_as_the_action(usage_shell):
  opened, expect = usage_shell
  page = opened()
  screen = page.locator("nereus-usage")
  expect(page.locator("#reef-tabs [data-own]")).to_have_count(3)
  expect(page.locator("#reef-tabs [data-own=week]")).to_have_attribute("aria-selected", "true")
  expect(page.locator("#reef-tabs [data-own=days]")).to_have_text("Days")
  expect(page.locator("#reef-tabs [data-own=off] .tab-count")).to_have_text("4")
  expect(page.locator("#shell-fab")).to_have_attribute("aria-label", "Add")
  # The screen draws no segmented button and no folds of its own; the week's card and today's sit beside the chart.
  expect(screen.locator(".views, .fold")).to_have_count(0)
  week, today, chart = box(screen.locator(".week-card")), box(screen.locator(".today-card")), box(screen.locator(".chart-card"))
  assert abs(week["width"] - 340) < 1 and chart["x"] > week["x"] + week["width"] and abs(chart["y"] - week["y"]) < 1
  assert today["y"] > week["y"] + week["height"]
  expect(screen.locator(".big[data-count-up]")).to_have_text("58%")
  expect(screen.locator("path.c-curve.nk-draw")).not_to_have_count(0)


def test_days_draws_a_bar_per_day_that_grows_and_the_choice_is_kept(usage_shell):
  opened, expect = usage_shell
  page = opened()
  screen = page.locator("nereus-usage")
  page.locator("#reef-tabs [data-own=days]").click()
  expect(page.locator("#reef-tabs [data-own=days]")).to_have_attribute("aria-selected", "true")
  expect(screen.locator(".corridor.days svg g.nk-grow")).to_have_count(7)
  expect(screen.locator(".chart-card .nk-card-title")).to_have_text("Each day against its allowance")
  assert page.evaluate("localStorage.getItem('nereus-usage-view')") == "days"


def test_the_board_is_one_column_on_a_phone_and_a_day_s_tap_opens_its_sheet(usage_shell):
  opened, expect = usage_shell
  page = opened(390, 844)
  screen = page.locator("nereus-usage")
  week, chart = box(screen.locator(".week-card")), box(screen.locator(".chart-card"))
  assert chart["y"] > week["y"] + week["height"] and abs(chart["x"] - week["x"]) < 1
  screen.locator(".week thead button[data-date='2026-11-25']").click()
  expect(page.get_by_role("dialog", name="Wed 25 Nov")).to_be_visible()
  expect(screen.locator(".sheet h2")).to_have_text("Wed 25 Nov")


def test_days_off_is_a_split_of_every_week_s_days_and_the_dates_found_by_name(usage_shell):
  opened, expect = usage_shell
  page = opened()
  screen = page.locator("nereus-usage")
  page.locator("#reef-tabs [data-own=off]").click()
  expect(screen).to_have_attribute("data-frame", "split")
  expect(screen.locator(".nk-group-title")).to_have_text(["Every week · 2", "Dates · 2"])
  expect(screen.locator(".nk-pane-row-name")).to_have_text(["Saturday", "Sunday", "Tue 24 Nov", "Fri 25 Dec"])
  expect(screen.locator(".nk-pane-row[aria-current=true] .nk-pane-row-name")).to_have_text("Saturday")
  expect(screen.locator(".nk-item-title > span:first-child")).to_have_text("Saturday")
  expect(screen.locator(".nk-facts dd")).to_have_text(["Every Saturday", "Weekend", "Every week", "none", "counts"])
  expect(page.locator("#app-title")).to_contain_text("Saturday")
  screen.locator("#find").fill("christ")
  expect(screen.locator(".nk-pane-row-name")).to_have_text(["Fri 25 Dec"])
  screen.locator("#find").fill("")
  screen.locator(".nk-chip[data-chip=dated]").click()
  expect(screen.locator(".nk-pane-row-name")).to_have_text(["Tue 24 Nov", "Fri 25 Dec"])


def menu_of(screen):
  """The kit's menu open now in the screen's shadow root: its entries' words."""
  screen.locator(".nk-menu .nk-menu-item").first.wait_for()
  return screen.locator(".nk-menu .nk-menu-item").all_text_contents()


def test_a_dated_day_off_changes_its_reason_and_its_delete_asks_first(usage_shell):
  opened, expect = usage_shell
  page = opened()
  screen = page.locator("nereus-usage")
  page.locator("#reef-tabs [data-own=off]").click()
  screen.locator(".nk-pane-row[data-key='date:2026-12-25']").click()
  screen.locator("#off-reason").fill("Holiday")
  screen.locator("[data-action=off-save]").click()
  expect(screen.locator(".nk-pane-row[data-key='date:2026-12-25']")).to_have_attribute("aria-current", "true")
  # #3226: freeing a day is the item's Delete, through the kit's confirmation, which shows the CLI's command.
  expect(screen.locator(".nk-item-own button")).to_have_text(["Save", "Edit", "Delete"])
  screen.locator(".nk-item-bar [data-act=delete]").click()
  dialog = screen.locator(".nk-dialog")
  expect(dialog.locator(".nk-dialog-title")).to_have_text("Delete Fri 25 Dec?")
  dialog.locator('[data-act="cli"]').click()
  expect(page.locator(".nk-cli .nk-term")).to_contain_text("nereus usage dayoff delete 2026-12-25")
  page.keyboard.press("Escape")
  expect(page.locator(".nk-cli")).to_have_count(0)
  dialog.locator('[data-act="cancel"]').click()
  expect(dialog).to_have_count(0)
  assert len(page.stand.writes) == 1
  screen.locator(".nk-item-bar [data-act=delete]").click()
  screen.locator('.nk-dialog [data-act="ok"]').click()
  deleted(screen, expect)
  assert page.stand.writes == [
    ["PUT", "/v1/usage/dayoffs/2026-12-25", {"reason": "Holiday", "account": "aaa111"}],
    ["DELETE", "/v1/usage/dayoffs/2026-12-25?account=aaa111", None],
  ]


def test_a_day_of_every_week_changes_the_work_week_s_reason_and_its_delete_asks_first(usage_shell):
  opened, expect = usage_shell
  page = opened()
  screen = page.locator("nereus-usage")
  page.locator("#reef-tabs [data-own=off]").click()
  screen.locator("#off-reason").fill("Rest")
  screen.locator("[data-action=off-save]").click()
  expect(screen.locator(".nk-pane-row-meta").first).to_contain_text("Every Saturday · Rest")
  screen.locator(".nk-item-bar [data-act=delete]").click()
  expect(screen.locator(".nk-dialog")).to_contain_text("Saturday is a work day every week from today on.")
  screen.locator('.nk-dialog [data-act="ok"]').click()
  deleted(screen, expect)
  week = {"off": [{"weekday": "sat", "reason": "Rest"}, {"weekday": "sun", "reason": "Weekend"}], "account": "aaa111"}
  assert page.stand.writes == [
    ["PUT", "/v1/usage/workweek", week],
    ["PUT", "/v1/usage/workweek", {"off": [{"weekday": "sun", "reason": "Weekend"}], "account": "aaa111"}],
  ]


def deleted(screen, expect):
  """The green over the dialog closed (#4473), and no message says it a second time."""
  expect(screen.locator(".nk-outcome-said")).to_contain_text("deleted")
  expect(screen.locator(".nk-dialog")).to_have_count(0)
  expect(screen.locator(".nk-snack")).to_have_count(0)


def red(screen, expect, says, way="form"):
  """The red over a form or a dialog, and the way out of it."""
  panel = screen.locator('.nk-outcome[data-kind="failed"]')
  expect(panel.locator(".nk-outcome-why")).to_contain_text(says)
  for act in ("again", "form"):
    expect(panel.locator(f'[data-act="{act}"]')).to_be_in_viewport(ratio=1)
  if way:
    panel.locator(f'[data-act="{way}"]').click()
    expect(panel).to_have_count(0)


def add(page, which):
  """The FAB opens the sheet that asks which of the two to add (#3630): add-off, a day off, or add-work, a work day."""
  page.locator("#shell-fab").click()
  page.locator(f"nereus-usage .sheet [data-action={which}]").click()


def test_add_a_day_off_opens_a_new_row_at_the_top_of_the_list_and_marks_it(usage_shell):
  opened, expect = usage_shell
  page = opened()
  screen = page.locator("nereus-usage")
  add(page, "add-off")
  expect(page.locator("#reef-tabs [data-own=off]")).to_have_attribute("aria-selected", "true")
  expect(screen.locator(".nk-pane-row").first).to_have_attribute("data-key", "new")
  expect(screen.locator(".nk-pane-row[data-key=new]")).to_have_attribute("aria-current", "true")
  expect(screen.locator(".nk-item-title > span:first-child")).to_have_text("New day off")
  screen.locator("#off-date").fill("2026-12-24")
  screen.locator("#off-reason").fill("Christmas Eve")
  screen.locator("[data-action=off-mark]").click()
  expect(screen.locator(".nk-pane-row[data-key=new]")).to_have_count(0)
  assert page.stand.writes == [["PUT", "/v1/usage/dayoffs/2026-12-24", {"reason": "Christmas Eve", "account": "aaa111"}]]


def row_menu(screen, key):
  """A row's menu, the NDS list row's (#3622): its long press or context menu opens its actions in the kit's menu."""
  screen.locator(f".nk-swipe[data-key='{key}'] .nk-pane-row").click(button="right")


def test_the_week_card_has_no_menu_and_each_row_s_menu_is_the_item_s(usage_shell):
  """#3226: the week card's ⋮ is gone (Days off is a tab, Add a day off the FAB); every saved row is the NDS list row
  (#3622), with no ⋮ of its own: its context menu gives the item's menu, its Edit opens that day off with its reason
  field focused, and from 600 px a hover shows the same actions over the row's end."""
  opened, expect = usage_shell
  page = opened()
  screen = page.locator("nereus-usage")
  expect(screen.locator(".week-card")).to_be_visible()
  expect(screen.locator(".week-card .more")).to_have_count(0)
  page.locator("#reef-tabs [data-own=off]").click()
  # The item's own are in its command bar (#3800), beside Save.
  item = ["Edit", "Delete"]
  expect(screen.locator(".nk-item-own button")).to_have_text(["Save", *item])
  expect(screen.locator("#rows [data-action=off-more]")).to_have_count(0)
  expect(screen.locator("#rows .nk-swipe")).to_have_count(4)
  screen.locator(".nk-swipe[data-key='weekly:sun'] .nk-pane-row").hover()
  expect(screen.locator(".nk-swipe[data-key='weekly:sun'] .nk-swipe-act")).to_have_text(["Edit", "Delete"])
  expect(screen.locator(".nk-swipe[data-key='weekly:sun'] .nk-swipe-act[data-id=delete]")).to_be_visible()
  row_menu(screen, "date:2026-12-25")
  assert menu_of(screen) == item
  screen.locator(".nk-menu .nk-menu-item", has_text="Edit").click()
  expect(screen.locator(".nk-pane-row[data-key='date:2026-12-25']")).to_have_attribute("aria-current", "true")
  expect(screen.locator("#off-reason")).to_be_focused()
  assert page.stand.writes == []


def test_a_row_s_delete_on_hover_asks_first_and_sends_the_day_off_s_delete(usage_shell):
  """#3622: the NDS list row's Delete, shown on hover from 600 px, does what the item's Delete does."""
  opened, expect = usage_shell
  page = opened()
  screen = page.locator("nereus-usage")
  page.locator("#reef-tabs [data-own=off]").click()
  screen.locator(".nk-swipe[data-key='date:2026-12-25'] .nk-pane-row").hover()
  screen.locator(".nk-swipe[data-key='date:2026-12-25'] .nk-swipe-act[data-id=delete]").click()
  expect(screen.locator(".nk-dialog")).to_be_visible()
  screen.locator('.nk-dialog [data-act="ok"]').click()
  deleted(screen, expect)
  assert page.stand.writes == [["DELETE", "/v1/usage/dayoffs/2026-12-25?account=aaa111", None]]


def test_before_the_first_read_the_board_is_the_kit_s_skeleton_at_its_final_size(usage_shell):
  opened, expect = usage_shell
  page = opened(hold=True)
  screen = page.locator("nereus-usage")
  expect(screen.locator("#board[data-loading]")).to_be_attached()
  expect(screen.locator("#board .week-card")).to_be_visible()
  held = box(screen.locator("#board .week-card")), box(screen.locator("#board .chart-card"))
  page.stand.release()
  expect(screen.locator("#board[data-loading]")).to_have_count(0)
  expect(screen.locator(".big")).to_have_text("58%")
  arrived = box(screen.locator("#board .week-card")), box(screen.locator("#board .chart-card"))
  for before, after in zip(held, arrived):
    assert abs(before["width"] - after["width"]) < 1 and abs(before["height"] - after["height"]) < 24


def test_the_screen_declares_its_tabs_and_action_in_portuguese(usage_shell):
  opened, expect = usage_shell
  page = opened(locale="pt-BR")
  expect(page.locator("#reef-tabs [data-own=week]")).to_have_text("Semana")
  expect(page.locator("#reef-tabs [data-own=off]")).to_contain_text("Folgas")
  expect(page.locator("#shell-fab")).to_have_attribute("aria-label", "Adicionar")


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_week_at_1440_matches_its_baseline(usage_shell, scheme):
  opened, expect = usage_shell
  page = opened(scheme=scheme)
  settled(page)
  baseline.matches(page, f"usage-week-desktop-1440x900-{scheme}")


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("size", [(1440, 900), (390, 844)])
def test_days_off_matches_its_baseline(usage_shell, size, scheme):
  """Usage's Split, at the two sizes and in the two schemes every screen on the Split has a baseline at (#2954): the list
  beside its first day at 1440, the list alone on a phone."""
  opened, expect = usage_shell
  page = opened(*size, scheme=scheme)
  page.locator("#reef-tabs [data-own=off]").click()
  expect(page.locator("nereus-usage .nk-pane-row-name").first).to_have_text("Saturday")
  if size[0] >= 840:
    expect(page.locator("nereus-usage .nk-item-title > span:first-child")).to_have_text("Saturday")
  settled(page)
  baseline.matches(page, baseline.split_name("usage-dayoffs", size, scheme))


# Found by the Fable review of #3226.
def test_a_cancelled_delete_on_another_row_keeps_the_typed_reason_and_the_open_day(usage_shell):
  opened, expect = usage_shell
  page = opened()
  screen = page.locator("nereus-usage")
  page.locator("#reef-tabs [data-own=off]").click()
  expect(screen.locator(".nk-item-title > span:first-child")).to_have_text("Saturday")
  screen.locator("#off-reason").fill("Rest")
  row_menu(screen, "date:2026-12-25")
  screen.locator(".nk-menu .nk-menu-item", has_text="Delete").click()
  screen.locator('.nk-dialog [data-act="cancel"]').click()
  expect(screen.locator(".nk-dialog")).to_have_count(0)
  # A chip draws the screen again: the open day off is still Saturday, its typed reason still there.
  screen.locator(".nk-chip[data-chip=all]").click()
  expect(screen.locator(".nk-pane-row[aria-current=true]")).to_have_attribute("data-key", "weekly:sat")
  expect(screen.locator("#off-reason")).to_have_value("Rest")
  screen.locator("[data-action=off-save]").click()
  page.wait_for_timeout(200)
  assert page.stand.writes[0][0:2] == ["PUT", "/v1/usage/workweek"]
  assert page.stand.writes[0][2]["off"][0] == {"weekday": "sat", "reason": "Rest"}


def test_edit_on_the_open_day_off_keeps_its_typed_reason(usage_shell):
  opened, expect = usage_shell
  page = opened()
  screen = page.locator("nereus-usage")
  page.locator("#reef-tabs [data-own=off]").click()
  screen.locator("#off-reason").fill("Rest")
  screen.locator(".nk-item-bar [data-act=edit]").click()
  expect(screen.locator("#off-reason")).to_have_value("Rest")
  expect(screen.locator("#off-reason")).to_be_focused()


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("size", [(1440, 900), (390, 844)])
def test_a_day_off_s_menu_matches_its_baseline(usage_shell, size, scheme):
  """#3226: a dated day off's row with the kit's menu open, Edit then Delete in its own group."""
  opened, expect = usage_shell
  page = opened(*size, scheme=scheme)
  page.locator("#reef-tabs [data-own=off]").click()
  screen = page.locator("nereus-usage")
  expect(screen.locator(".nk-pane-row-name").first).to_have_text("Saturday")
  settled(page)
  row_menu(screen, "date:2026-12-25")
  expect(screen.locator(".nk-menu .nk-menu-item")).to_have_count(2)
  baseline.matches(page, baseline.split_name("usage-dayoff-menu", size, scheme))


def test_week_at_390_matches_its_baseline(usage_shell):
  opened, expect = usage_shell
  page = opened(390, 844)
  settled(page)
  baseline.matches(page, "usage-week-390x844-light")


def test_settings_open_the_first_item_off_and_live_updates_off_reach_days_off_and_the_status_bar(usage_shell):
  """#2951's General tab: with Open the first item off the list opens with nothing chosen; with Live updates off the screen
  says Manual and its 30-second read stops; the Split takes the density chosen there."""
  opened, expect = usage_shell
  page = opened(prefs={"nereus.first-item": "off", "nereus.live": "off", "nereus.density": "compact"})
  screen = page.locator("nereus-usage")
  expect(page.locator("#shell-live-text")).to_have_text("Manual")
  page.locator("#reef-tabs [data-own=off]").click()
  expect(screen.locator(".nk-split")).to_have_attribute("data-density", "compact")
  expect(screen.locator(".nk-pane-row[aria-current=true]")).to_have_count(0)
  expect(screen.locator("#nothing")).to_be_visible()


def test_a_phone_s_day_off_passes_neither_the_window_nor_its_cards(usage_shell):
  """#3037: on a phone one day off, opened from Days off, fits the window and its cards."""
  opened, expect = usage_shell
  page = opened(390, 844)
  page.locator("#reef-tabs [data-own=off]").click()
  page.locator("nereus-usage .nk-pane-row").filter(has_text="Saturday").click()
  expect(page.locator("nereus-usage .nk-item-title > span:first-child")).to_have_text("Saturday")
  expect(page.locator("nereus-usage .nk-pane-list")).to_be_hidden()
  settled(page)
  baseline.assert_no_overflow(page)


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_days_at_390_matches_its_baseline(usage_shell, scheme):
  """#3622: the Days view on a phone, each day's bar in its colour (Monday and Wednesday over, today under), the days off
  shaded, today's column lifted."""
  opened, expect = usage_shell
  page = opened(390, 844, scheme=scheme)
  page.locator("#reef-tabs [data-own=days]").click()
  expect(page.locator("nereus-usage .corridor.days svg g.nk-grow")).to_have_count(7)
  # The bars and the table in sight: the chart's card scrolled up into the window.
  page.locator("nereus-usage .chart-card").evaluate("(node) => node.scrollIntoView({ block: 'end' })")
  settled(page)
  baseline.matches(page, f"usage-days-390x844-{scheme}")


@pytest.mark.parametrize("scheme,under,over", [("light", "rgb(0, 99, 155)", "rgb(179, 38, 30)"), ("dark", "rgb(94, 196, 255)", "rgb(255, 138, 128)")])
def test_a_day_s_bar_takes_the_theme_s_token_under_and_over_its_limit(usage_shell, scheme, under, over):
  """#3622: the themes' --nereus-info and --nereus-over reach the shadow root: today's bar (+20 of +26) is blue, Monday's
  (+18 of +16) red, each the theme's own."""
  opened, expect = usage_shell
  page = opened(scheme=scheme)
  page.locator("#reef-tabs [data-own=days]").click()
  screen = page.locator("nereus-usage")
  expect(screen.locator(".d-spent.d-under")).to_have_count(1)
  expect(screen.locator(".d-spent.d-under")).to_have_css("fill", under)
  expect(screen.locator(".d-spent.d-over").first).to_have_css("fill", over)


def test_a_read_every_30_seconds_keeps_a_row_swiped_open(usage_shell):
  """#3622: a refresh that draws the same rows leaves them as they are, so a row swiped open on a phone stays open."""
  opened, expect = usage_shell
  page = opened(390, 844)
  page.locator("#reef-tabs [data-own=off]").click()
  screen = page.locator("nereus-usage")
  box = screen.locator(".nk-swipe[data-key='weekly:sat']")
  expect(box).to_have_count(1)
  # The row's own element marked: a row drawn again would lose the mark with the open state.
  box.evaluate("(node) => { node.setAttribute('data-open', ''); node.dataset.kept = 'yes'; }")
  page.evaluate("() => document.querySelector('nereus-usage').load()")
  expect(box).to_have_attribute("data-kept", "yes")
  expect(box).to_have_attribute("data-open", "")


# #3630: a day off, weekly or dated, takes an exception, a work day on one date.


def days_off(page):
  page.locator("#reef-tabs [data-own=off]").click()
  return page.locator("nereus-usage")


def test_the_list_shows_each_day_off_s_exceptions_and_day_off_again_undoes_one(usage_shell):
  opened, expect = usage_shell
  page = opened(more=RELEASE)
  screen = days_off(page)
  expect(screen.locator("#summary")).to_contain_text("4 in all · 4 exceptions")
  expect(screen.locator("#rows .off-sub .nk-pane-row-name")).to_have_text(["Sat 28 Nov", "Sat 12 Dec", "Fri 25 Dec"])
  expect(screen.locator("#rows .off-sub .nk-pane-row-meta")).to_have_text(["Release · exception · this week", "Exception to Every Saturday · in 2 weeks", "Year-end close · exception · in 4 weeks"])
  # The item's card holds every one, the earlier ones too.
  expect(screen.locator("#exceptions .nk-pane-row-name")).to_have_text(["Sat 14 Nov", "Sat 28 Nov", "Sat 12 Dec"])
  row = screen.locator("#rows .nk-swipe[data-key='work:2026-11-28']")
  row.hover()
  row.locator(".nk-swipe-act").click()
  expect(screen.locator(".nk-snack")).to_contain_text("Day off again")
  expect(screen.locator("#rows .off-sub .nk-pane-row-name")).to_have_text(["Sat 12 Dec", "Fri 25 Dec"])
  assert page.stand.writes == [["DELETE", "/v1/usage/workdays/2026-11-28?account=aaa111", None]]


def test_the_earlier_exceptions_open_in_the_item_on_a_phone(usage_shell):
  opened, expect = usage_shell
  page = opened(390, 844, more=RELEASE)
  screen = days_off(page)
  screen.locator(".off-earlier").click()
  expect(screen.locator(".nk-pane-list")).to_be_hidden()
  expect(screen.locator("#exceptions .nk-swipe[data-key='work:2026-11-14']")).to_be_visible()
  settled(page)
  baseline.assert_no_overflow(page)


def test_a_work_day_is_added_from_the_fab_on_a_day_off_only(usage_shell):
  opened, expect = usage_shell
  page = opened(390, 844)
  screen = days_off(page)
  add(page, "add-work")
  expect(screen.locator(".sheet .chip")).to_have_text(["Sat 28 Nov", "Sun 29 Nov", "Sat 5 Dec", "Sun 6 Dec", "Fri 25 Dec · Christmas"])
  expect(screen.locator("#work-go")).to_be_disabled()
  screen.locator("#reason").fill("Release")
  screen.locator(".sheet #date").fill("2026-12-23")
  expect(screen.locator("#covers")).to_have_text("Wed 23 Dec 2026 is not a day off.")
  expect(screen.locator("#work-go")).to_be_disabled()
  # Typed, the date keeps the field and the reason; a chip picks another.
  screen.locator(".sheet #date").fill("2026-12-25")
  expect(screen.locator("#covers")).to_have_text("Fri 25 Dec 2026 · exception to Christmas · dated day off")
  expect(screen.locator(".sheet .chip[aria-pressed=true]")).to_have_text("Fri 25 Dec · Christmas")
  screen.locator(".sheet .chip", has_text="Sat 5 Dec").click()
  expect(screen.locator("#reason")).to_have_value("Release")
  settled(page)
  baseline.assert_no_overflow(page)
  screen.locator("#work-go").click()
  expect(screen.locator(".sheet")).to_have_count(0)
  assert page.stand.writes == [["PUT", "/v1/usage/workdays/2026-12-05", {"reason": "Release", "account": "aaa111"}]]


def test_a_dated_day_off_is_worked_from_its_day_and_a_refusal_is_said_in_the_sheet(usage_shell):
  opened, expect = usage_shell
  page = opened(390, 844)
  screen = page.locator("nereus-usage")
  screen.locator(".week thead button[data-date='2026-11-24']").click()
  screen.locator(".sheet [data-action=work-on]").click()
  expect(screen.locator(".sheet #date")).to_have_value("2026-11-24")
  page.stand.refuse = (409, {"error": {"code": "Refused", "message": "usage/workdays/2026-11-24 is still being deleted: try again in a few seconds"}})
  screen.locator("#work-go").click()
  red(screen, expect, "is still being deleted")
  expect(screen.locator(".sheet .refused")).to_have_text("usage/workdays/2026-11-24 is still being deleted: try again in a few seconds")
  page.stand.refuse = None
  screen.locator("#work-go").click()
  expect(screen.locator(".sheet")).to_have_count(0)
  assert page.stand.writes == [["PUT", "/v1/usage/workdays/2026-11-24", {"account": "aaa111"}]] * 2


def test_a_day_off_on_a_work_day_and_a_failed_undo_are_refused_on_the_screen(usage_shell):
  opened, expect = usage_shell
  page = opened(more=RELEASE)
  screen = days_off(page)
  says = "2026-11-28 is already a work day: undo it first with 'nereus usage workday delete 2026-11-28'"
  page.stand.refuse = (409, {"error": {"code": "Refused", "message": says}})
  add(page, "add-off")
  screen.locator("#off-date").fill("2026-11-28")
  screen.locator("#off-reason").fill("Sick")
  screen.locator("[data-action=off-mark]").click()
  red(screen, expect, says)
  expect(screen.locator("#item .refused")).to_have_text(says)
  expect(screen.locator("#off-date")).to_have_value("2026-11-28")
  screen.locator("[data-action=off-cancel]").click()
  row = screen.locator("#rows .nk-swipe[data-key='work:2026-12-12']")
  row.hover()
  row.locator(".nk-swipe-act").click()
  expect(screen.locator(".nk-snack")).to_contain_text(says)
  expect(row).to_be_visible()


def test_an_exception_s_sheet_changes_its_reason_and_undoes_it(usage_shell):
  opened, expect = usage_shell
  page = opened(more=RELEASE)
  screen = page.locator("nereus-usage")
  mark = screen.locator(".week thead button[data-date='2026-11-28']")
  expect(mark.locator(".work")).to_have_text("work")
  expect(screen.locator(".corridor .c-exc")).to_have_count(1)
  mark.click()
  expect(screen.locator("#reason")).to_have_value("Release")
  screen.locator("#reason").fill("")
  screen.locator(".sheet [data-action=work]").click()
  expect(screen.locator(".sheet")).to_have_count(0)
  mark.click()
  screen.locator(".sheet [data-action=again]").click()
  expect(screen.locator(".sheet")).to_have_count(0)
  assert page.stand.writes == [["PUT", "/v1/usage/workdays/2026-11-28", {"account": "aaa111"}], ["DELETE", "/v1/usage/workdays/2026-11-28?account=aaa111", None]]


def test_deleting_a_day_off_with_a_work_day_says_first_that_both_go(usage_shell):
  opened, expect = usage_shell
  page = opened(more=RELEASE)
  screen = days_off(page)
  for key, says in (("date:2026-12-25", "Its work day goes too, and the date is an ordinary day."), ("weekly:sat", "and its 3 exceptions go too.")):
    row = screen.locator(f".nk-swipe[data-key='{key}']")
    row.hover()
    row.locator(".nk-swipe-act[data-id=delete]").click()
    expect(screen.locator(".nk-dialog")).to_contain_text(says)
    screen.locator('.nk-dialog [data-act="cancel"]').click()
    expect(screen.locator(".nk-dialog")).to_have_count(0)
  assert page.stand.writes == []


def test_an_api_with_no_work_days_shows_no_exception_and_adds_a_day_off_at_once(usage_shell):
  opened, expect = usage_shell
  page = opened(more={"/v1/usage/workdays": None})
  screen = days_off(page)
  expect(page.locator("#shell-fab")).to_have_attribute("aria-label", "Add a day off")
  expect(screen.locator("#exceptions")).to_have_count(0)
  expect(screen.locator(".nk-pane-row-meta").first).to_have_text("Every Saturday · Weekend")
  page.locator("#shell-fab").click()
  expect(screen.locator(".nk-pane-row[data-key=new]")).to_have_attribute("aria-current", "true")


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_the_list_with_exceptions_matches_its_baseline(usage_shell, scheme):
  opened, expect = usage_shell
  page = opened(390, 844, scheme=scheme, more=RELEASE)
  expect(days_off(page).locator("#rows .off-sub .nk-swipe")).to_have_count(3)
  settled(page)
  baseline.matches(page, f"usage-exceptions-390x844-{scheme}")


@pytest.mark.parametrize("locale, names", [("en-US", ["Tue 24 off Sick", "Sat 28 work Release", "Sun 29 off Weekend"]),
                                           ("pt-BR", ["ter 24 folga Sick", "sáb 28 trab. Release", "dom 29 folga Weekend"])])
def test_a_day_s_name_starts_with_the_words_on_it(usage_shell, locale, names):
  """WCAG 2.5.3: the weekday and the mark that are drawn, each with what it leaves out."""
  opened, expect = usage_shell
  page = opened(390, 844, locale=locale, more=RELEASE)
  page.locator("#reef-tabs [data-own=days]").click()
  days = page.locator("nereus-usage .week thead button")
  for at, name in zip((1, 5, 6), names, strict=True):
    expect(days.nth(at)).to_have_accessible_name(name)


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_days_with_a_work_day_matches_its_baseline(usage_shell, scheme):
  opened, expect = usage_shell
  page = opened(390, 844, scheme=scheme, more=RELEASE)
  page.locator("#reef-tabs [data-own=days]").click()
  expect(page.locator("nereus-usage .corridor.days .c-exc")).to_have_count(1)
  page.locator("nereus-usage .chart-card").evaluate("(node) => node.scrollIntoView({ block: 'end' })")
  settled(page)
  baseline.matches(page, f"usage-days-work-390x844-{scheme}")


# Found by the Fable review of #3630.


def soon(page, read, wanted):
  """What read() answers becomes wanted, read again for up to five seconds, as Playwright's expect() does (#2263)."""
  end = time.monotonic() + 5
  while (found := read()) != wanted and time.monotonic() < end:
    page.wait_for_timeout(50)
  assert found == wanted, found


def in_view(page):
  """The open sheet's buttons and its refusal are whole inside the window and over everything else, with no scroll."""
  out = """(parts) => parts.filter((node) => {
    const at = node.getBoundingClientRect(), top = node.getRootNode().elementFromPoint(at.x + at.width / 2, at.y + at.height / 2);
    return at.top < 0 || at.bottom > innerHeight || !node.contains(top);
  }).map((node) => `${node.textContent} ${node.getBoundingClientRect().bottom}`)"""
  soon(page, lambda: page.locator("nereus-usage .sheet :is(.actions button, .refused)").evaluate_all(out), [])


def focused(page):
  """The control with the focus, in the screen or in the shell, by what it says it does."""
  return page.evaluate("""() => {
    const at = document.activeElement.shadowRoot?.activeElement || document.activeElement;
    return at.id || (at.dataset.action ? [at.dataset.action, at.dataset.date || at.dataset.repeat || at.dataset.key].filter(Boolean).join(" ") : at.tagName);
  }""")


LEAVE = {
  "tab": lambda page: page.evaluate("document.querySelectorAll('#tabs [data-tab]')[0].click()"),
  "address": lambda page: page.evaluate("location.hash = '#/profile/preferences'"),
  "back": lambda page: page.go_back(),
  "removed": lambda page: page.evaluate("document.querySelector('nereus-usage').remove()"),
}


@pytest.mark.parametrize("way", list(LEAVE))
@pytest.mark.parametrize("what", ["sheet", "confirmation"])
def test_leaving_the_screen_closes_its_sheet_and_the_portal_still_answers(usage_shell, way, what):
  opened, expect = usage_shell
  page = opened(412, 915, more=RELEASE)
  tabs = page.locator("#tabs [data-tab]")
  screen = page.locator("nereus-usage")
  # Preferences, then Usage, each an entry of the history: the browser's Back from Usage leads to Preferences.
  page.evaluate("location.hash = '#/profile/preferences'")
  expect(screen).to_be_hidden()
  page.evaluate("location.hash = '#/usage/usage'")
  screen.locator(".week thead button[data-date='2026-11-24']").click()
  if what == "confirmation":
    screen.locator(".sheet [data-action=free]").click()
    expect(screen.locator(".nk-dialog")).to_be_visible()
  expect(screen.locator("dialog:modal")).to_have_count(1)
  LEAVE[way](page)
  if way != "removed":
    expect(screen).to_be_hidden()
  expect(screen.locator("dialog[open]")).to_have_count(0)
  tabs.nth(0).click(timeout=5000)
  expect(tabs.nth(0)).to_have_attribute("aria-current", "page")
  if way != "removed":
    # Back on the screen: no sheet, and the FAB, which a sheet hides.
    tabs.nth(2).click()
    expect(screen.locator(".week-card")).to_be_visible()
    expect(screen.locator(".sheet, .nk-dialog")).to_have_count(0)
    expect(page.locator("#shell-fab-zone")).to_be_visible()
  assert page.stand.writes == []


def test_escape_closes_a_sheet_and_the_focus_goes_back_to_what_opened_it(usage_shell):
  opened, expect = usage_shell
  page = opened(more=RELEASE)
  screen = page.locator("nereus-usage")
  screen.locator(".week thead button[data-date='2026-11-28']").focus()
  page.keyboard.press("Enter")
  expect(page.get_by_role("dialog", name="Sat 28 Nov")).to_be_visible()
  expect(page.get_by_role("dialog")).to_have_count(1)
  page.keyboard.press("Escape")
  expect(screen.locator(".sheet")).to_have_count(0)
  soon(page, lambda: focused(page), "day 2026-11-28")
  # After a write too, the day drawn again.
  page.keyboard.press("Enter")
  screen.locator(".sheet [data-action=again]").click()
  expect(screen.locator(".sheet")).to_have_count(0)
  soon(page, lambda: focused(page), "day 2026-11-28")
  # From the list, a row; its exception gone, the day off chosen.
  days_off(page)
  row = screen.locator("#rows .nk-pane-row[data-date='2026-12-12']")
  row.click()
  page.keyboard.press("Escape")
  soon(page, lambda: focused(page), "day 2026-12-12")
  row.click()
  screen.locator(".sheet [data-action=again]").click()
  expect(row).to_have_count(0)
  soon(page, lambda: focused(page), "off-open weekly:sat")
  page.locator("#shell-fab").click()
  page.keyboard.press("Escape")
  expect(screen.locator(".sheet")).to_have_count(0)
  expect(page.locator("#shell-fab")).to_be_focused()


def test_the_focus_stays_on_the_control_used_in_a_sheet(usage_shell):
  opened, expect = usage_shell
  page = opened()
  screen = days_off(page)
  page.locator("#shell-fab").click()
  expect(page.get_by_role("dialog", name="Add")).to_be_visible()
  screen.locator(".sheet [data-action=add-work]").click()
  # Another form in the sheet: its first control.
  soon(page, lambda: focused(page), "close")
  screen.locator(".sheet .chip[data-date='2026-12-05']").click()
  soon(page, lambda: focused(page), "work-pick 2026-12-05")
  page.stand.refuse = (400, {"error": {"code": "Invalid", "message": "no"}})
  screen.locator("#work-go").click()
  red(screen, expect, "no")
  expect(screen.locator(".sheet .refused")).to_be_visible()
  soon(page, lambda: focused(page), "work-go")
  page.keyboard.press("Escape")
  page.locator("#reef-tabs [data-own=week]").click()
  screen.locator(".week thead button[data-date='2026-11-27']").click()
  screen.locator(".sheet [data-repeat=weekly]").click()
  soon(page, lambda: focused(page), "repeat weekly")


def test_a_cancelled_delete_from_a_sheet_gives_the_focus_back_to_the_day(usage_shell):
  opened, expect = usage_shell
  page = opened()
  screen = page.locator("nereus-usage")
  screen.locator(".week thead button[data-date='2026-11-24']").click()
  screen.locator(".sheet [data-action=free]").click()
  expect(page.get_by_role("alertdialog")).to_have_count(1)
  page.keyboard.press("Escape")
  expect(screen.locator(".nk-dialog")).to_have_count(0)
  soon(page, lambda: focused(page), "day 2026-11-24")


TWICE = "(node) => { node.click(); node.click(); }"


def test_a_double_tap_sends_one_write_from_the_sheet_the_row_and_the_rule(usage_shell):
  opened, expect = usage_shell
  page = opened(more=RELEASE)
  screen = page.locator("nereus-usage")
  screen.locator(".week thead button[data-date='2026-11-28']").click()
  page.stand.slow.clear()
  screen.locator(".sheet [data-action=again]").evaluate(TWICE)
  screen.locator(".sheet .filled").evaluate(TWICE)
  page.wait_for_timeout(200)
  page.stand.slow.set()
  expect(screen.locator(".sheet")).to_have_count(0)
  first = ["DELETE", "/v1/usage/workdays/2026-11-28?account=aaa111", None]
  assert page.stand.writes == [first]
  days_off(page)
  row = screen.locator("#rows .nk-swipe[data-key='work:2026-12-12']")
  row.hover()
  page.stand.slow.clear()
  row.locator(".nk-swipe-act").evaluate(TWICE)
  # Sent and not answered: the rule's reason waits its turn.
  screen.locator("#off-reason").fill("Rest")
  screen.locator("[data-action=off-save]").evaluate(TWICE)
  page.stand.slow.set()
  expect(row).to_have_count(0)
  expect(screen.locator(".nk-snack")).to_contain_text("Day off again")
  second = ["DELETE", "/v1/usage/workdays/2026-12-12?account=aaa111", None]
  assert page.stand.writes == [first, second]
  # Not lost: the reason typed is there, and Save sends it once.
  expect(screen.locator("#off-reason")).to_have_value("Rest")
  screen.locator("[data-action=off-save]").evaluate(TWICE)
  expect(screen.locator(".nk-pane-row-meta").first).to_contain_text("Every Saturday · Rest")
  assert [write[:2] for write in page.stand.writes[2:]] == [["PUT", "/v1/usage/workweek"]]


def test_a_refusal_after_the_sheet_was_closed_is_said_over_the_screen(usage_shell):
  opened, expect = usage_shell
  page = opened(more=RELEASE)
  screen = page.locator("nereus-usage")
  screen.locator(".week thead button[data-date='2026-11-28']").click()
  page.stand.slow.clear()
  page.stand.refuse = (409, {"error": {"code": "Refused", "message": "try again in a few seconds"}})
  screen.locator(".sheet [data-action=again]").click()
  page.keyboard.press("Escape")
  expect(screen.locator(".sheet")).to_have_count(0)
  page.stand.slow.set()
  expect(screen.locator(".nk-snack")).to_contain_text("try again in a few seconds")


READ_AGAIN = "() => document.querySelector('nereus-usage').load()"
DOWN = (503, {"error": {"code": "Unavailable", "message": "try again"}})


def test_a_failed_read_of_the_work_days_keeps_the_last_ones(usage_shell):
  opened, expect = usage_shell
  page = opened(more=RELEASE)
  screen = days_off(page)
  page.stand.failing = {"/v1/usage/workdays": DOWN, "/v1/usage/dayoffs": DOWN, "/v1/usage/workweek": DOWN}
  page.evaluate(READ_AGAIN)
  expect(screen.locator("#rows .off-sub .nk-pane-row-name")).to_have_text(["Sat 28 Nov", "Sat 12 Dec", "Fri 25 Dec"])
  expect(page.locator("#shell-fab")).to_have_attribute("aria-label", "Add")
  screen.locator(".nk-item-bar [data-act=delete]").click()
  expect(screen.locator(".nk-dialog")).to_contain_text("its 3 exceptions go too")


def test_a_delete_says_when_the_work_days_were_never_read(usage_shell):
  opened, expect = usage_shell
  page = opened(more=RELEASE, failing={"/v1/usage/workdays": DOWN})
  screen = days_off(page)
  for key in ("weekly:sat", "date:2026-12-25"):
    row = screen.locator(f".nk-swipe[data-key='{key}']")
    row.hover()
    row.locator(".nk-swipe-act[data-id=delete]").click()
    expect(screen.locator(".nk-dialog-text")).to_have_text("What goes with it could not be read.")
    # The next read gives them: what is confirmed is asked again, as it is.
    if key.startswith("date"):
      page.stand.failing = {}
      page.evaluate(READ_AGAIN)
      screen.locator('.nk-dialog [data-act="ok"]').click()
      expect(screen.locator(".nk-dialog-text")).to_have_text("Its work day goes too, and the date is an ordinary day.")
      assert page.stand.writes == []
    screen.locator('.nk-dialog [data-act="cancel"]').click()
    expect(screen.locator(".nk-dialog")).to_have_count(0)


def test_a_day_off_every_week_is_not_written_over_a_work_week_never_read(usage_shell):
  opened, expect = usage_shell
  page = opened(failing={"/v1/usage/workweek": DOWN})
  screen = page.locator("nereus-usage")
  screen.locator(".week thead button[data-date='2026-11-27']").click()
  screen.locator(".sheet [data-reason]").first.click()
  screen.locator(".sheet [data-repeat=weekly]").click()
  screen.locator(".sheet [data-action=mark]").click()
  expect(screen.locator(".sheet .refused")).to_have_text("The days off could not be read: try again in a moment.")
  assert page.stand.writes == []


def test_a_rule_s_delete_is_built_after_its_confirmation_and_a_refusal_midway_reads_again(usage_shell):
  opened, expect = usage_shell
  # The Monday, gone, off by its own rule.
  week = {"off": [{"weekday": "mon", "reason": "Study"}, *WORKWEEK["off"]], "account": "aaa111"}
  days = [day("2026-11-23", "gone", 0, 0, 0, 0, 0, off="Study"), *WINDOW["days"][1:]]
  page = opened(more={"/v1/usage/workweek": week, "/v1/usage/windows/weekly": {**WINDOW, "days": days}})
  screen = days_off(page)
  # The Monday's column as the API answers it once the rule is gone: off by the date written first.
  page.stand.refusals = {"/v1/usage/workweek": DOWN}
  screen.locator(".nk-item-bar [data-act=delete]").click()
  # Under the confirmation the Sunday's reason changes elsewhere, and is read.
  page.stand.answers["/v1/usage/workweek"]["off"][2]["reason"] = "Family"
  page.evaluate(READ_AGAIN)
  screen.locator('.nk-dialog [data-act="ok"]').click()
  red(screen, expect, "The API failed: it may have done it.")
  screen.locator('.nk-dialog [data-act="cancel"]').click()
  expect(screen.locator("#rows .nk-pane-row-name")).to_have_text(["Monday", "Saturday", "Sunday", "Mon 23 Nov", "Tue 24 Nov", "Fri 25 Dec"])
  left = {"off": [{"weekday": "sat", "reason": "Weekend"}, {"weekday": "sun", "reason": "Family"}], "account": "aaa111"}
  assert page.stand.writes == [["PUT", "/v1/usage/dayoffs/2026-11-23", {"reason": "Study", "account": "aaa111"}], ["PUT", "/v1/usage/workweek", left]]
  page.stand.refusals = {}
  screen.locator(".nk-item-bar [data-act=delete]").click()
  screen.locator('.nk-dialog [data-act="ok"]').click()
  expect(screen.locator("#rows .nk-pane-row-name")).to_have_text(["Saturday", "Sunday", "Mon 23 Nov", "Tue 24 Nov", "Fri 25 Dec"])
  assert page.stand.writes[2:] == [["PUT", "/v1/usage/workweek", left]]


SHEETS = {"mark": "2026-11-27", "exception": "2026-11-28", "weekly": "2026-11-29", "dated": "2026-11-24", "choose": None, "work": None}
TITLES = {"mark": "Sex 27 de nov", "exception": "Sáb 28 de nov", "weekly": "Dom 29 de nov", "dated": "Ter 24 de nov", "choose": "Adicionar", "work": "Adicionar dia de trabalho"}


@pytest.mark.parametrize("locale", ["en-US", "pt-BR"])
@pytest.mark.parametrize("sheet", list(SHEETS))
def test_a_sheet_s_buttons_and_its_refusal_are_in_view_on_a_short_phone(usage_shell, sheet, locale):
  opened, expect = usage_shell
  page = opened(412, 640, locale=locale, more=RELEASE)
  screen = page.locator("nereus-usage")
  if SHEETS[sheet]:
    screen.locator(f".week thead button[data-date='{SHEETS[sheet]}']").click()
  else:
    page.locator("#shell-fab").click()
    if sheet == "work":
      screen.locator(".sheet [data-action=add-work]").click()
  expect(screen.locator(".sheet .actions")).to_be_visible()
  if locale == "pt-BR":
    expect(screen.locator(".sheet h2")).to_have_text(TITLES[sheet], ignore_case=True)
  in_view(page)
  # Scrolled to its end, the sheet's last field or choice ends above the buttons.
  soon(page, lambda: screen.locator(".sheet").evaluate("""(sheet) => {
    sheet.scrollTop = 1e6;
    const foot = sheet.querySelector(".foot"), at = foot.getBoundingClientRect();
    return at.top - foot.previousElementSibling.getBoundingClientRect().bottom >= 8 && Math.abs(at.bottom - sheet.getBoundingClientRect().bottom) < 1;
  }"""), True)
  if sheet == "choose":
    return
  if sheet == "mark":
    screen.locator(".sheet [data-reason]").first.click()
  if sheet == "work":
    screen.locator(".sheet .chip").first.click()
  says = "usage/workdays/2026-11-24 is still being deleted: try again in a few seconds"
  page.stand.refuse = (409, {"error": {"code": "Refused", "message": says}})
  screen.locator(".sheet .filled").click()
  red(screen, expect, says)
  expect(screen.locator(".sheet .refused")).to_have_text(says)
  in_view(page)


# Every text and field of the screen under the shell's FAB, none allowed: a value there cannot be read.
UNDER_FAB = """() => {
  const fab = document.getElementById("shell-fab").getBoundingClientRect(), root = document.querySelector("nereus-usage").shadowRoot, found = [];
  const walk = document.createTreeWalker(root.querySelector(".wrap"), NodeFilter.SHOW_TEXT);
  while (walk.nextNode()) {
    if (!walk.currentNode.data.trim() || walk.currentNode.parentElement.closest("style, [hidden]")) continue;
    const range = document.createRange();
    range.selectNodeContents(walk.currentNode);
    for (const at of range.getClientRects()) if (at.width && at.left < fab.right && at.right > fab.left && at.top < fab.bottom && at.bottom > fab.top) found.push(walk.currentNode.data);
  }
  return found;
}"""


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("locale", ["en-US", "pt-BR"])
def test_the_fab_covers_no_value_at_rest_or_at_the_end_of_the_scroll(usage_shell, scheme, locale):
  opened, expect = usage_shell
  for more in (None, RELEASE):
    page = opened(scheme=scheme, locale=locale, more=more)
    settled(page)
    for own, scroller in (("week", "main.card"), ("days", "main.card"), ("off", None)):
      page.locator(f"#reef-tabs [data-own={own}]").click()
      expect(page.locator("#shell-fab")).to_be_visible()
      soon(page, lambda: page.evaluate(UNDER_FAB), [])
      if scroller:
        page.evaluate(f"document.querySelector('{scroller}').scrollTop = 1e6")
      else:
        page.locator("nereus-usage #item-pane").evaluate("(node) => { node.scrollTop = 1e6; }")
      soon(page, lambda: page.evaluate(UNDER_FAB), [])
