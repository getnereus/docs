"""Usage in the portal's shell (#2950, journey #2942): the reference Reef's real screen (controllers/reference/ui/) inside
the real portal (index.html, app.js, kit.css, split.js), signed in through the stand-in of oidc-client-ts, on a stand-in
API with fixed data. Week, Days and Days off are the shell's tabs and Add a day off its main action; Week and Days are the
board (the week's card and today's beside the chart's card), Days off the kit's Split, whose rows write through the same
routes the sheets do (a dated day's reason and its freeing, a day of every week's reason and its freeing on one date, a
new day off); a tap on a day of the chart still opens its sheet; before the first read the board is the kit's skeleton.
Screenshot baselines as in test_approvals_baseline_browser.py (NEREUS_UPDATE_BASELINES=1 writes them again). Skips when
there is no browser."""
import http.server
import json
import pathlib
import threading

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
WORKWEEK = {"off": [{"weekday": "sat", "reason": "Weekend"}, {"weekday": "sun", "reason": "Weekend"}], "worked": [], "account": "aaa111"}


class Stand:
  """The portal's files, the reference Reef's screen and the usage routes: every read answer fixed, every write kept in
  writes as [method, path, body]. hold keeps the week's answer back until release(), to show the loading state."""

  def __init__(self, hold=False):
    files = portal.files()
    self.writes = []
    self.held = threading.Event()
    if not hold:
      self.held.set()
    answers = {"/v1/usage/windows/weekly": WINDOW, "/v1/usage/dayoffs": DAYOFFS, "/v1/usage/workweek": WORKWEEK}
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
        elif path in answers:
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
        self.json(200, {"result": "ok"})

      def do_PUT(self):
        self.write("PUT")

      def do_DELETE(self):
        self.write("DELETE")

    self.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    self.url = f"http://127.0.0.1:{self.server.server_port}"
    threading.Thread(target=self.server.serve_forever, daemon=True).start()

  def release(self):
    self.held.set()

  def close(self):
    self.held.set()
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

    def opened(width=1440, height=900, scheme="light", locale="en-US", hold=False, motion="reduce", prefs=None, before=None):
      stand = Stand(hold)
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
      page.locator("#tabs [data-tab]").nth(1).click()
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
  expect(page.locator("#shell-fab")).to_have_attribute("aria-label", "Add a day off")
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
  expect(screen.locator(".sheet[role=dialog]")).to_be_visible()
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
  expect(screen.locator(".nk-facts dd")).to_have_text(["Every Saturday", "Weekend", "Every week", "counts"])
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
  # #3226: freeing a day is the item's ⋮ Delete, through the kit's confirmation, which shows the CLI's command.
  screen.locator(".nk-item-actions [data-action=off-more]").click()
  assert menu_of(screen) == ["Edit", "Delete"]
  screen.locator(".nk-menu .nk-menu-item", has_text="Delete").click()
  dialog = screen.locator(".nk-dialog")
  expect(dialog.locator(".nk-dialog-title")).to_have_text("Delete Fri 25 Dec?")
  dialog.locator('[data-act="cli"]').click()
  expect(page.locator(".nk-cli .nk-term")).to_contain_text("nereus usage dayoff delete 2026-12-25")
  page.keyboard.press("Escape")
  expect(page.locator(".nk-cli")).to_have_count(0)
  dialog.locator('[data-act="cancel"]').click()
  expect(dialog).to_have_count(0)
  assert len(page.stand.writes) == 1
  screen.locator(".nk-item-actions [data-action=off-more]").click()
  screen.locator(".nk-menu .nk-menu-item", has_text="Delete").click()
  screen.locator('.nk-dialog [data-act="ok"]').click()
  expect(screen.locator(".nk-snack")).to_contain_text("Day off deleted")
  assert page.stand.writes == [
    ["PUT", "/v1/usage/dayoffs/2026-12-25", {"reason": "Holiday", "account": "aaa111"}],
    ["DELETE", "/v1/usage/dayoffs/2026-12-25?account=aaa111", None],
  ]


def test_a_day_of_every_week_changes_the_work_week_s_reason_and_is_freed_on_one_date(usage_shell):
  opened, expect = usage_shell
  page = opened()
  screen = page.locator("nereus-usage")
  page.locator("#reef-tabs [data-own=off]").click()
  screen.locator("#off-reason").fill("Rest")
  screen.locator("[data-action=off-save]").click()
  expect(screen.locator("#off-reason")).to_have_value("Weekend")
  screen.locator(".nk-item-actions [data-action=off-more]").click()
  screen.locator(".nk-menu .nk-menu-item", has_text="Delete").click()
  expect(screen.locator(".dialog [data-action=only]")).to_have_text("Only Sat 28 Nov")
  screen.locator(".dialog [data-action=only]").click()
  expect(screen.locator(".dialog")).to_have_count(0)
  week = {"off": [{"weekday": "sat", "reason": "Rest"}, {"weekday": "sun", "reason": "Weekend"}], "worked": [], "account": "aaa111"}
  assert page.stand.writes == [
    ["PUT", "/v1/usage/workweek", week],
    ["PUT", "/v1/usage/workweek", {**WORKWEEK, "worked": ["2026-11-28"]}],
  ]


def test_add_a_day_off_opens_a_new_row_at_the_top_of_the_list_and_marks_it(usage_shell):
  opened, expect = usage_shell
  page = opened()
  screen = page.locator("nereus-usage")
  page.locator("#shell-fab").click()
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
  screen.locator(".nk-item-actions [data-action=off-more]").click()
  item = menu_of(screen)
  page.keyboard.press("Escape")
  expect(screen.locator(".nk-menu")).to_have_count(0)
  expect(screen.locator("#rows [data-action=off-more]")).to_have_count(0)
  expect(screen.locator("#rows .nk-swipe")).to_have_count(4)
  screen.locator(".nk-swipe[data-key='weekly:sun'] .nk-pane-row").hover()
  expect(screen.locator(".nk-swipe[data-key='weekly:sun'] .nk-swipe-act")).to_have_text(["Edit", "Delete"])
  expect(screen.locator(".nk-swipe[data-key='weekly:sun'] .nk-swipe-act[data-id=delete]")).to_be_visible()
  row_menu(screen, "date:2026-12-25")
  assert menu_of(screen) == item == ["Edit", "Delete"]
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
  expect(screen.locator(".nk-snack")).to_contain_text("Day off deleted")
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
  expect(page.locator("#shell-fab")).to_have_attribute("aria-label", "Adicionar folga")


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
  screen.locator(".nk-item-actions [data-action=off-more]").click()
  screen.locator(".nk-menu .nk-menu-item", has_text="Edit").click()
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
