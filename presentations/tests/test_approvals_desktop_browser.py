"""Approvals on the Split (#2948, first on a desktop in #2816): the authorization reef's real screen (controllers/openfga/ui/)
inside the real portal, on a stand-in API that records every decision. The screen is the kit's Split frame at every width: the
requests at the left with a filter field, chips and the requester filter with its chip, the chosen request at the right with
Reject and Approve in its header; the tabs, the title and the live state are the shell's, declared by the screen. The keys A
(after a confirmation) and R (the reject dialog) decide the chosen request. Each tab at 900 x 800, 1280 x 720 and 1920 x 1080 in
en-US and pt-BR with nothing cut, the whole width and nothing chosen, A typed in a field deciding nothing, Cancel sending
nothing, Approve sending once and choosing the next, and the phone's one pane at 340, 360, 390 and 412 px in both languages.
Skips when there is no browser."""
import http.server
import json
import pathlib
import threading

import pytest

HERE = pathlib.Path(__file__).resolve().parent
UI = HERE.parents[2] / "controllers" / "openfga" / "ui"


def load(name, path):
  import importlib.machinery
  import importlib.util
  loader = importlib.machinery.SourceFileLoader(name, str(path))
  module = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
  loader.exec_module(module)
  return module


baseline = load("approvals_baseline", HERE / "test_approvals_baseline_browser.py")
navigation, portal = baseline.navigation, baseline.portal
NOW = baseline.NOW
ITEMS = baseline.ITEMS


def request(name, who, created, kind, target, place, phase, expires="2026-11-25T14:00:00Z", verb="create", decisions=None):
  organization, _, project = place.partition("/")
  spec = {"target": {"reef": "environment", "kind": kind, "name": target}, "verb": verb, "requestedBy": who,
          "organization": organization, "project": project, "expiresAt": expires}
  if decisions:
    spec["decisions"] = decisions
  return {"metadata": {"name": name, "namespace": "nereus-system", "creationTimestamp": created}, "spec": spec, "status": {"phase": phase}}


def decide_items():
  return [
    request("env-pr-2799", "ana", "2026-11-24T12:10:00Z", "environments", "env-pr-2799", "team/shop", "Pending"),
    request("secret-pay-db", "bruno", "2026-11-24T13:30:00Z", "secrets", "secret-pay-db", "team/pay", "Pending", verb="read"),
    request("delivery-shop-14", "ana", "2026-11-24T13:55:00Z", "deliveries", "delivery-shop-1.4", "team/shop", "Pending", verb="deliver"),
    request("env-qa-3", "carla", "2026-11-24T14:05:00Z", "environments", "env-qa-3", "team/core", "Pending"),
  ]


HISTORY = [
  request("env-shop-dev", "silvio", "2026-11-23T17:50:00Z", "environments", "env-shop-dev", "team/shop", "Approved",
          decisions=[{"by": "ana", "decision": "approved", "at": "2026-11-23T18:02:00Z"}]),
  request("secret-ci-token", "ana", "2026-11-23T10:00:00Z", "secrets", "secret-ci-token", "team/core", "Rejected",
          decisions=[{"by": "ana", "decision": "rejected", "reason": "Use the team Room", "at": "2026-11-23T10:15:00Z"}]),
  request("env-load-test", "davi", "2026-11-22T09:00:00Z", "environments", "env-load-test", "team/core", "Expired"),
]
MINE = [
  request("env-demo-tv", "ana", "2026-11-24T14:00:00Z", "environments", "env-demo-tv", "team/shop", "Pending"),
  request("env-shop-dev", "ana", "2026-11-23T17:50:00Z", "environments", "env-shop-dev", "team/shop", "Approved"),
]


class Stand:
  """The portal's files, the authorization reef's screen and the approvals routes; a decision is recorded and moves the
  request from To decide to History."""

  def __init__(self):
    files = portal.files()
    self.decisions = []
    # The names whose decision the API refuses (#2817), and every decision asked, refused or not.
    self.refuse = set()
    # The status a refusal answers (#2931: a 403 is about the request), and whether the list To decide reads fails.
    self.refuse_status = 403
    self.fail_decide = False
    self.asked = []
    self.decide = decide_items()
    self.history = list(HISTORY)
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

      def do_POST(self):
        path = self.path.partition("?")[0]
        size = int(self.headers.get("Content-Length") or 0)
        body = json.loads(self.rfile.read(size) or b"{}")
        parts = path.split("/")
        if len(parts) == 6 and parts[:4] == ["", "v1", "authorization", "approvals"] and parts[5] in ("approve", "reject"):
          stand.asked.append(parts[4])
          if parts[4] in stand.refuse:
            self.json(stand.refuse_status, {"error": {"code": "Forbidden", "message": f"{parts[4]}: the gate refused this decision"}})
            return
          stand.decisions.append((parts[4], parts[5], body))
          moved = [each for each in stand.decide if each["metadata"]["name"] == parts[4]]
          stand.decide = [each for each in stand.decide if each not in moved]
          for each in moved:
            each["status"]["phase"] = "Approved" if parts[5] == "approve" else "Rejected"
            stand.history.insert(0, each)
          self.json(200, {})
        else:
          self.json(404, {})

      def do_GET(self):
        path, _, query = self.path.partition("?")
        js = "text/javascript; charset=utf-8"
        lists = {"decidable=true": stand.decide, "mine=true": MINE, "decided=true": stand.history}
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
        elif path.startswith("/reefs/authorization/ui/") and (UI / path.rsplit("/", 1)[1]).is_file():
          name = path.rsplit("/", 1)[1]
          self.secure(200, js if name.endswith(".js") else "text/css; charset=utf-8", (UI / name).read_bytes())
        elif path == "/v1/authorization/approvals" and query == "decidable=true" and stand.fail_decide:
          self.json(500, {"error": {"code": "Internal", "message": "the approvals could not be listed"}})
        elif path == "/v1/authorization/approvals" and query in lists:
          self.json(200, {"items": lists[query]})
        elif path == "/sw.js":
          self.secure(404, "text/plain", b"no worker on the stand\n")
        elif path in files:
          self.secure(200, portal.content_type(files[path]), files[path].read_bytes())
        else:
          self.json(404, {})

    self.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    self.url = f"http://127.0.0.1:{self.server.server_port}"
    threading.Thread(target=self.server.serve_forever, daemon=True).start()

  def close(self):
    self.server.shutdown()


@pytest.fixture
def opened():
  """opened(width, height, locale) opens the portal's Approvals tab on a fresh stand; at the end: no page error, no CSP
  violation, nothing requested outside."""
  pytest.importorskip("playwright")
  from playwright import sync_api
  stands, checks = [], []
  with sync_api.sync_playwright() as playwright:
    browser = navigation.chromium(playwright)

    def open_page(width, height, locale="en-US", scheme="light", setup=None):
      stand = Stand()
      stands.append(stand)
      if setup:
        setup(stand)
      context = browser.new_context(viewport={"width": width, "height": height}, device_scale_factor=1, color_scheme=scheme,
                                    locale=locale, timezone_id="UTC", reduced_motion="reduce")
      outside = []

      def route(request_route):
        outside.append(request_route.request.url)
        request_route.abort()

      context.route(lambda url: not url.startswith((stand.url, "blob:", "data:")), route)
      page = context.new_page()
      page.clock.set_fixed_time(NOW)
      errors = []
      page.add_init_script(navigation.LISTENER)
      page.on("pageerror", lambda error: errors.append(str(error)))
      page.goto(stand.url + "/")
      navigation.through_the_menu(page, 1)
      checks.append((page, errors, outside))
      return page, stand, sync_api.expect

    yield open_page
    for page, errors, outside in checks:
      assert page.evaluate("window.__csp") == []
      assert errors == [] and outside == []
    browser.close()
  for stand in stands:
    stand.close()


# Nothing cut: the page does not scroll sideways, and no cell, badge, button or line of the screen is wider than its box or
# reaches past the window. A row's one line under its name is the kit's to shorten (the item shows it whole).
CUT = """() => {
  const screen = document.querySelector("nereus-approvals").shadowRoot;
  const width = document.documentElement.clientWidth;
  const bad = [];
  if (document.documentElement.scrollWidth > width) bad.push("page scrolls sideways");
  for (const el of screen.querySelectorAll(".wrap *")) {
    const box = el.getBoundingClientRect();
    // .sr: the words said to a screen reader alone, drawn nowhere.
    if (!box.width || el.closest(".nk-chips, .swipe-under, .nk-pane-row-meta, .sr") || el.matches(".nk-pane-summary")) continue;
    if (box.right > width + 1) bad.push(`${el.tagName}.${el.className} reaches ${Math.round(box.right)} of ${width}`);
    if (el.scrollWidth > el.clientWidth + 1 && getComputedStyle(el).display !== "inline") bad.push(`${el.tagName}.${el.className} is cut: ${el.scrollWidth} > ${el.clientWidth}`);
  }
  return bad;
}"""

TABS = {"decide": "To decide", "mine": "My requests", "history": "History"}
PT = {"decide": "Para decidir", "mine": "Meus pedidos", "history": "Histórico"}
LOCALES = ["en-US", "pt-BR"]


def screen(page):
  return page.locator("nereus-approvals")


def rows(page):
  return screen(page).locator(".nk-pane-rows .row")


def chosen(page):
  return screen(page).locator(".nk-pane-row[aria-current=true]")


def show(page, expect, view):
  """The tabs are the shell's (#2948): a pick there reaches the screen, which says what is selected."""
  tab = page.locator(f"#reef-tabs [data-own={view}]")
  if view != "decide":
    tab.click()
  expect(tab).to_have_attribute("aria-selected", "true")


def box(page, selector):
  """The element's box once it is in sight. bounding_box() answers None for an element not shown yet, and for one the
  screen is drawing again at that moment (a redraw puts new buttons in the item's head): asked again, 100 times at
  most, 50 ms apart (#3263)."""
  found = screen(page).locator(selector)
  for _ in range(100):
    found.wait_for(state="visible")
    measured = found.bounding_box()
    if measured:
      return measured
    page.wait_for_timeout(50)
  raise AssertionError(f"{selector} never had a box")


@pytest.mark.parametrize("view", ["decide", "mine", "history"])
@pytest.mark.parametrize("locale", LOCALES)
@pytest.mark.parametrize("size", [(900, 800), (1280, 720), (1920, 1080)])
def test_each_tab_is_a_split_side_by_side_with_nothing_cut(opened, size, locale, view):
  page, _, expect = opened(*size, locale)
  show(page, expect, view)
  nk = screen(page)
  expect(nk.locator(".nk-split")).to_have_attribute("data-panes", "two")
  expect(page.locator(f"#reef-tabs [data-own={view}]")).to_contain_text((PT if locale == "pt-BR" else TABS)[view])
  # The tabs are the shell's: the screen draws none, and no desktop frame of its own.
  expect(nk.locator(".nk-tabs, .nk-desk, table")).to_have_count(0)
  expect(rows(page).first).to_be_visible()
  # The requester filter applies to To decide and History, not to My requests.
  expect(nk.locator("[data-field=requester]")).to_have_count(0 if view == "mine" else 1)
  assert page.evaluate(CUT) == []
  # The frame takes the whole content area; the list is its 340 px column.
  area, frame = page.locator("main.card").bounding_box(), box(page, ".nk-split")
  for key in ("x", "y", "width", "height"):
    assert frame[key] == pytest.approx(area[key], abs=1), key
  assert box(page, ".nk-pane-list")["width"] == pytest.approx(340, abs=1)
  if view == "history":
    # History opens with nothing chosen.
    expect(chosen(page)).to_have_count(0)
    expect(nk.locator(".nk-nothing")).to_be_visible()
    expect(nk.locator(".nk-item-head")).to_be_hidden()
    expect(nk.locator(".nk-nothing .nk-tile")).to_have_count(3)
    return
  expect(chosen(page)).to_have_attribute("data-name", "env-pr-2799" if view == "decide" else "env-demo-tv")
  expect(nk.locator(".nk-item-head")).to_be_visible()
  expect(nk.locator(".nk-item-own .nk-button")).to_have_count(2 if view == "decide" else 0)
  expect(nk.locator(".nk-item-body .nk-card")).to_have_count(3)
  if view == "decide":
    labels = nk.locator(".nk-facts dt").all_inner_texts()
    assert labels == (["Kind", "Where", "Asked by", "Asked", "Expires", "Approvers"] if locale == "en-US" else ["Tipo", "Onde", "Pedido por", "Pedido", "Expira", "Aprovadores"])
  # The numbers of the period sit in the side column from a frame of 1256 px, under the cards before it.
  main, side = box(page, ".nk-item-main"), box(page, ".nk-side")
  if size[0] == 1920:
    assert side["x"] >= main["x"] + main["width"] and side["width"] == pytest.approx(320, abs=1)
  else:
    assert side["y"] >= main["y"] + main["height"]


def test_the_screen_declares_its_tabs_its_title_and_its_live_state_to_the_shell(opened):
  page, _, expect = opened(1440, 900)
  own = page.locator("#reef-tabs [data-own]")
  expect(own).to_have_count(3)
  # The count comes with the list, after the tabs: wait for it before reading the tabs' texts once (#3263).
  expect(page.locator("#reef-tabs [data-own=decide] .tab-count")).to_have_text("4")
  assert [" ".join(text.split()) for text in own.all_inner_texts()] == ["To decide 4", "My requests", "History"]
  # The chosen request is the path's item, beside its list: no back arrow.
  expect(page.locator("#app-title")).to_have_text("env-pr-2799")
  expect(page.locator("#app-subtitle")).to_have_text("Approvals")
  expect(page.locator("#app-back")).to_be_hidden()
  # Approvals has no main action; it is read every 30 seconds, so it is live.
  expect(page.locator("#shell-fab")).to_be_hidden()
  expect(page.locator("#shell-live")).to_have_text("Live")
  expect(page.locator("#shell-updated")).to_have_text("updated 02:10 PM")
  show(page, expect, "history")
  expect(page.locator("#app-title")).to_have_text("Approvals")
  rows(page).first.locator(".row-head").click()
  expect(page.locator("#app-title")).to_have_text("env-shop-dev")


def test_the_item_takes_the_whole_width_and_the_close_button_leaves_nothing_chosen(opened):
  page, _, expect = opened(1440, 900)
  nk = screen(page)
  expect(chosen(page)).to_have_attribute("data-name", "env-pr-2799")
  widen = nk.locator("[data-split-widen]")
  expect(widen).to_have_attribute("aria-label", "Hide the list")
  widen.click()
  expect(nk.locator(".nk-pane-list")).to_be_hidden()
  expect(widen).to_have_attribute("aria-label", "Show the list")
  assert box(page, ".nk-pane-item")["width"] == pytest.approx(page.locator("main.card").bounding_box()["width"], abs=1)
  page.keyboard.press("Escape")
  expect(nk.locator(".nk-pane-list")).to_be_visible()
  expect(chosen(page)).to_have_attribute("data-name", "env-pr-2799")
  nk.locator(".nk-item-close").click()
  expect(chosen(page)).to_have_count(0)
  expect(nk.locator(".nk-nothing")).to_contain_text("No request chosen")
  expect(page.locator("#app-title")).to_have_text("Approvals")
  # A click on a row chooses it, and a click on the chosen one leaves nothing chosen again.
  rows(page).nth(1).locator(".row-head").click()
  expect(chosen(page)).to_have_attribute("data-name", "secret-pay-db")
  chosen(page).click()
  expect(chosen(page)).to_have_count(0)


def test_the_filter_field_keeps_what_is_typed_and_the_chips_keep_a_kind(opened):
  page, _, expect = opened(1440, 900)
  nk = screen(page)
  expect(rows(page)).to_have_count(4)
  assert [text.split() for text in nk.locator(".nk-pane-head .nk-chip").all_inner_texts()] == [["All", "4"], ["Delivery", "1"], ["Environment", "2"], ["Secret", "1"]]
  find = nk.locator("#find")
  find.click()
  page.keyboard.type("pay")
  expect(rows(page)).to_have_count(1)
  expect(rows(page).first).to_have_attribute("data-name", "secret-pay-db")
  # The field is the frame's own: it keeps its text and the keyboard while the rows change.
  assert find.input_value() == "pay"
  assert page.evaluate("document.querySelector('nereus-approvals').shadowRoot.activeElement.id") == "find"
  page.keyboard.type("zzz")
  expect(nk.locator(".nk-pane-rows .nk-pane-none")).to_have_text("No request matches")
  find.fill("")
  expect(rows(page)).to_have_count(4)
  nk.locator(".nk-pane-head .nk-chip", has_text="Environment").click()
  expect(rows(page)).to_have_count(2)
  expect(nk.locator(".nk-pane-head .nk-chip[aria-pressed=true]")).to_contain_text("Environment")


def test_the_requester_filters_to_decide_and_history_and_the_chip_clears_it(opened):
  page, _, expect = opened(1920, 1080)
  nk = screen(page)
  expect(rows(page)).to_have_count(4)
  rows(page).nth(1).locator(".row-head").click()
  # The asker in the item's facts filters the list to that person.
  nk.locator(".nk-facts [data-action=requester]").click()
  expect(rows(page)).to_have_count(1)
  expect(nk.locator(".req-chip")).to_contain_text("Requested by bruno · 1 waiting")
  # Its name starts with the words on it, then says what a tap does (WCAG 2.5.3).
  expect(nk.locator(".req-chip")).to_have_accessible_name("Requested by bruno · 1 waiting Show every requester")
  show(page, expect, "history")
  expect(rows(page)).to_have_count(0)
  nk.locator(".req-chip").click()
  expect(nk.locator(".req-chip")).to_have_count(0)
  expect(rows(page)).to_have_count(3)
  page.locator("#reef-tabs [data-own=decide]").click()
  expect(rows(page)).to_have_count(4)
  nk.locator("[data-field=requester]").select_option("ana")
  expect(rows(page)).to_have_count(2)
  expect(nk.locator(".req-chip")).to_contain_text("Requested by ana · 2 waiting")


def test_a_typed_in_the_free_text_input_decides_nothing(opened):
  page, stand, expect = opened(1920, 1080)
  nk = screen(page)
  expect(chosen(page)).to_have_count(1)
  page.keyboard.press("r")
  expect(nk.locator(".sheet[role=dialog]")).to_be_visible()
  nk.locator("[data-field=free]").click()
  page.keyboard.type("a")
  assert nk.locator("[data-field=free]").input_value() == "a"
  expect(nk.locator(".confirm-dialog")).to_have_count(0)
  assert stand.decisions == []


def test_a_asks_first_cancel_sends_nothing_and_approve_sends_once_and_chooses_the_next(opened):
  page, stand, expect = opened(1920, 1080)
  nk = screen(page)
  expect(chosen(page)).to_have_attribute("data-name", "env-pr-2799")
  page.keyboard.press("a")
  dialog = nk.locator(".confirm-dialog")
  expect(dialog).to_be_visible()
  expect(dialog).to_contain_text("Approve this request?")
  assert stand.decisions == []
  dialog.locator("[data-action=confirm-cancel]").click()
  expect(dialog).to_have_count(0)
  assert stand.decisions == []
  # The header's Approve asks the same.
  nk.locator(".nk-item-bar [data-action=approve]").click()
  dialog.locator("[data-action=confirm-go]").click()
  expect(rows(page)).to_have_count(3)
  assert [(name, action) for name, action, _ in stand.decisions] == [("env-pr-2799", "approve")]
  expect(nk.locator(".snackbar")).to_have_count(0)
  expect(chosen(page)).to_have_attribute("data-name", "secret-pay-db")
  expect(nk.locator(".nk-item-titles")).to_have_attribute("data-name", "secret-pay-db")
  expect(page.locator("#reef-tabs [data-own=decide] .tab-count")).to_have_text("3")


def test_r_opens_the_reject_reasons_as_a_centred_dialog(opened):
  page, stand, expect = opened(1920, 1080)
  nk = screen(page)
  expect(chosen(page)).to_have_count(1)
  page.keyboard.press("r")
  sheet = nk.locator(".sheet[role=dialog]")
  expect(sheet).to_be_visible()
  expect(nk.locator(".sheet .nk-chip")).to_have_count(3)
  found = sheet.bounding_box()
  assert abs((found["x"] + found["width"] / 2) - 960) < 2 and abs((found["y"] + found["height"] / 2) - 540) < 2
  nk.locator(".sheet .nk-chip").first.click()
  nk.locator(".reject-go").click()
  expect(nk.locator(".row[data-name=env-pr-2799]")).to_have_count(0)
  assert [(name, action) for name, action, _ in stand.decisions] == [("env-pr-2799", "reject")]


@pytest.mark.parametrize("view", ["decide", "history"])
@pytest.mark.parametrize("locale", LOCALES)
@pytest.mark.parametrize("width", [340, 360, 390, 412])
def test_a_phone_shows_one_pane_the_list_then_the_request_with_nothing_cut(opened, width, locale, view):
  page, _, expect = opened(width, 844, locale)
  show(page, expect, view)
  nk = screen(page)
  expect(nk.locator(".nk-split")).to_have_attribute("data-panes", "one")
  expect(rows(page).first).to_be_visible()
  expect(nk.locator(".nk-pane-item")).to_be_hidden()
  expect(rows(page).first.locator(".nk-pane-row-tile[data-kind]")).to_be_visible()
  assert page.evaluate(CUT) == []
  # A row opens its request alone, under the shell's back arrow, which returns to the list.
  rows(page).first.locator(".row-head").click()
  expect(nk.locator(".nk-item-head")).to_be_visible()
  expect(nk.locator(".nk-pane-list")).to_be_hidden()
  expect(page.locator("#app-back")).to_be_visible()
  expect(nk.locator("[data-split-widen]")).to_be_hidden()
  assert page.evaluate(CUT) == []
  if view == "decide":
    for action in ("reject", "approve"):
      # The command bar's one form (#3800): 28 px high, and 44 px for the finger.
      page.wait_for_function("""(action) => parseFloat(getComputedStyle(document.querySelector("nereus-approvals").shadowRoot.querySelector(`.nk-item-bar [data-action=${action}]`), "::before").height) >= 44""", arg=action)
    nk.locator(".nk-facts [data-action=requester]").click()
    expect(page.locator("#app-back")).to_be_visible()
  page.locator("#app-back").click()
  expect(nk.locator(".nk-pane-list")).to_be_visible()
  expect(page.locator("#app-back")).to_be_hidden()
  if view == "decide":
    expect(nk.locator(".req-chip")).to_be_visible()
    assert page.evaluate(CUT) == []


def test_a_swipe_on_a_phone_s_row_approves_through_the_undo_and_undo_sends_nothing(opened):
  page, stand, expect = opened(390, 844)
  nk = screen(page)
  row = rows(page).first
  expect(row).to_have_attribute("data-swipe", "")
  found = row.bounding_box()
  y = found["y"] + found["height"] / 2
  page.mouse.move(found["x"] + 60, y)
  page.mouse.down()
  for step in range(1, 9):
    page.mouse.move(found["x"] + 60 + step * 25, y)
  page.mouse.up()
  expect(nk.locator(".snackbar")).to_contain_text("Approving env-pr-2799")
  nk.locator(".snackbar .undo").click()
  expect(nk.locator(".snackbar")).to_have_count(0)
  expect(rows(page)).to_have_count(4)
  assert stand.asked == []


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("size", [(900, 800), (1280, 720), (1440, 900), (1920, 1080)])
@pytest.mark.parametrize("view", ["decide", "history"])
def test_the_split_matches_its_baseline(opened, view, size, scheme):
  """The screen side by side against the PNG in baselines/ (#2706, #2948): a tablet under the rail (To decide only), a
  desktop, the 1440 x 900 every screen on the Split has a baseline at (#2954) and a wide desktop with its side column. NEREUS_UPDATE_BASELINES=1 writes it again."""
  if size[0] == 900 and view == "history":
    pytest.skip("the tablet's baseline is To decide")
  page, _, expect = opened(*size, "en-US", scheme)
  show(page, expect, view)
  expect(rows(page).first).to_be_visible()
  if view == "decide":
    # The numbers of the period arrive with the History, read once the frame is side by side.
    expect(screen(page).locator(".numbers-card")).to_be_visible()
  baseline.matches(page, f"approvals-{view}-{'tablet' if size[0] == 900 else 'desktop'}-{size[0]}x{size[1]}-{scheme}")


@pytest.mark.parametrize("size", [(390, 844), (1440, 900)])
def test_the_filter_folds_and_what_is_beside_it_stays(opened, size):
  """#4013: the button outlives the summary, which each read draws again; the field and the chips fold; the Organization,
  Project and requester menus stay, since a menu that filters is never hidden without being named."""
  page, _, expect = opened(*size)
  nk = screen(page)
  toggle, menus = nk.locator(".nk-filter-toggle"), nk.locator(".list-menus")
  expect(rows(page).first).to_be_visible()
  expect(toggle).to_have_count(1)
  toggle.click()
  expect(nk.locator("#find")).to_be_hidden()
  expect(nk.locator("#chips .nk-chips")).to_be_hidden()
  expect(menus).to_be_visible()
  nk.locator('#summary [data-action="refresh"]').click()
  expect(toggle).to_be_visible()
  expect(toggle).to_have_attribute("aria-expanded", "false")
  toggle.click()
  nk.locator("#chips .nk-chips .nk-chip").nth(1).click()
  toggle.click()
  expect(nk.locator(".nk-filter-on")).to_contain_text("Filtered: ")


def test_approve_all_lists_the_requesters_requests_and_approves_each_ticked_one_alone(opened):
  """#2817: with To decide filtered to ana, Approve all 2… opens a dialog with both ticked; Cancel sends nothing; an unticked
  one is left alone; each ticked one is its own decision with the reason, and a refused one stays in the dialog with why."""
  page, stand, expect = opened(1920, 1080)
  nk = screen(page)
  expect(nk.locator(".bulk-open")).to_have_count(0)
  nk.locator("[data-field=requester]").select_option("ana")
  button = nk.locator(".bulk-open")
  expect(button).to_have_text("Approve all 2…")
  button.click()
  dialog = nk.locator(".bulk-dialog")
  expect(dialog).to_be_visible()
  expect(dialog.locator(".bulk-row")).to_have_count(2)
  expect(dialog.locator("input[data-field=bulk-pick]:checked")).to_have_count(2)
  expect(dialog.locator(".kind-badge")).to_have_count(2)
  expect(dialog).to_contain_text("delivery-shop-1.4")
  assert page.evaluate(CUT) == []
  dialog.locator("[data-action=bulk-cancel]").click()
  expect(dialog).to_have_count(0)
  assert stand.asked == []
  button.click()
  stand.refuse = {"delivery-shop-14"}
  dialog.locator("[data-field=bulk-reason]").fill("sprint demo")
  expect(dialog.locator(".bulk-go")).to_have_text("Approve 2")
  dialog.locator(".bulk-go").click()
  expect(dialog.locator(".bulk-row[data-name=env-pr-2799]")).to_have_count(0)
  expect(dialog.locator(".bulk-row[data-name=delivery-shop-14]")).to_contain_text("the gate refused this decision")
  assert stand.asked == ["env-pr-2799", "delivery-shop-14"]
  assert [(name, action, body.get("reason")) for name, action, body in stand.decisions] == [("env-pr-2799", "approve", "sprint demo")]
  expect(nk.locator(".row[data-name=env-pr-2799]")).to_have_count(0)
  expect(page.locator("#reef-tabs [data-own=decide] .tab-count")).to_have_text("3")
  # Unticked, the one left is not sent; Cancel then closes the dialog.
  dialog.locator("input[data-field=bulk-pick]").uncheck()
  expect(dialog.locator(".bulk-go")).to_have_text("Approve 0")
  expect(dialog.locator(".bulk-go")).to_be_disabled()
  dialog.locator("[data-action=bulk-cancel]").click()
  expect(dialog).to_have_count(0)
  assert stand.asked == ["env-pr-2799", "delivery-shop-14"]


@pytest.mark.parametrize("locale", LOCALES)
def test_the_approve_all_dialog_has_nothing_cut_at_1280(opened, locale):
  page, _, expect = opened(1280, 720, locale)
  nk = screen(page)
  nk.locator("[data-field=requester]").select_option("ana")
  nk.locator(".bulk-open").click()
  expect(nk.locator(".bulk-dialog")).to_be_visible()
  expect(nk.locator(".bulk-dialog .bulk-go")).to_have_text("Aprovar 2" if locale == "pt-BR" else "Approve 2")
  assert page.evaluate(CUT) == []


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_the_approve_all_dialog_matches_its_baseline(opened, scheme):
  """The dialog against the PNG in baselines/ (#2706, #2817): NEREUS_UPDATE_BASELINES=1 writes it again."""
  page, _, expect = opened(1280, 720, "en-US", scheme)
  nk = screen(page)
  nk.locator("[data-field=requester]").select_option("ana")
  nk.locator(".bulk-open").click()
  expect(nk.locator(".bulk-dialog")).to_be_visible()
  expect(nk.locator(".numbers-card")).to_be_visible()
  baseline.matches(page, f"approvals-approve-all-desktop-1280x720-{scheme}")


# A single decision the API refuses (#2931): a 4xx other than 401 is told on its request and the screen stays; the portal's
# problem (dl.problem, which replaces the panel) is kept for what is not about one request, such as a list that cannot be read.
def refuse_all(stand):
  stand.refuse = {each["metadata"]["name"] for each in stand.decide}


def test_a_refused_approve_stays_on_its_request_on_the_desktop(opened):
  page, stand, expect = opened(1920, 1080, setup=refuse_all)
  nk = screen(page)
  expect(chosen(page)).to_have_attribute("data-name", "env-pr-2799")
  page.keyboard.press("a")
  nk.locator(".confirm-dialog [data-action=confirm-go]").click()
  expect(nk.locator(".nk-item-head .nk-notice[role=alert]")).to_contain_text("env-pr-2799: the gate refused this decision")
  assert stand.asked == ["env-pr-2799"] and stand.decisions == []
  expect(page.locator("dl.problem")).to_have_count(0)
  expect(rows(page)).to_have_count(4)
  expect(chosen(page)).to_have_attribute("data-name", "env-pr-2799")
  # Another request can be chosen, and nothing else on the screen changed.
  rows(page).nth(1).locator(".row-head").click()
  expect(chosen(page)).to_have_attribute("data-name", "secret-pay-db")
  expect(nk.locator(".nk-item-head .nk-notice[role=alert]")).to_have_count(0)


def test_a_refused_approve_stays_on_its_request_on_the_phone(opened):
  page, stand, expect = opened(390, 844, setup=refuse_all)
  nk = screen(page)
  nk.locator(".row[data-name=env-pr-2799] .row-head").click()
  nk.locator(".nk-item-bar [data-action=approve]").click()
  # The Undo's five seconds pass, then the API refuses it.
  expect(nk.locator(".nk-item-head .nk-notice[role=alert]")).to_contain_text("env-pr-2799: the gate refused this decision", timeout=10000)
  expect(page.locator("dl.problem")).to_have_count(0)
  page.locator("#app-back").click()
  expect(rows(page)).to_have_count(4)
  expect(nk.locator(".row[data-name=env-pr-2799] .line.error")).to_contain_text("the gate refused this decision")
  assert stand.asked == ["env-pr-2799"] and stand.decisions == []
  assert page.evaluate(CUT) == []


def test_a_list_that_cannot_be_read_still_shows_the_panels_error(opened):
  def failing(stand):
    stand.fail_decide = True

  page, _, expect = opened(1920, 1080, setup=failing)
  expect(page.locator("dl.problem")).to_be_visible()
  expect(page.locator("dl.problem")).to_contain_text("the approvals could not be listed")


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("size", [(1280, 720), (390, 844)])
def test_a_refused_request_matches_its_baseline(opened, size, scheme):
  """The refused request (#2931), in the item's header on a desktop and under the phone's row, against the PNG in
  baselines/: NEREUS_UPDATE_BASELINES=1 writes it again."""
  page, _, expect = opened(*size, "en-US", scheme, setup=refuse_all)
  nk = screen(page)
  if size[0] >= 1280:
    expect(chosen(page)).to_have_attribute("data-name", "env-pr-2799")
    expect(nk.locator(".numbers-card")).to_be_visible()
    page.keyboard.press("a")
    nk.locator(".confirm-dialog [data-action=confirm-go]").click()
    expect(nk.locator(".nk-item-head .nk-notice[role=alert]")).to_be_visible()
    name = f"approvals-refused-desktop-{size[0]}x{size[1]}-{scheme}"
  else:
    nk.locator(".row[data-name=env-pr-2799] .row-head").click()
    nk.locator(".nk-item-bar [data-action=approve]").click()
    expect(nk.locator(".nk-item-head .nk-notice[role=alert]")).to_be_visible(timeout=10000)
    page.locator("#app-back").click()
    expect(nk.locator(".row[data-name=env-pr-2799] .line.error")).to_be_visible()
    name = f"approvals-refused-phone-{size[0]}x{size[1]}-{scheme}"
  baseline.matches(page, name)


# The portal's actions (#3227, the rule of #3153): each request's ⋮ on its row and on its item is the kit's menu with Copy
# link, and History's period opens the kit's menu.
def menu_items(page):
  items = screen(page).locator(".nk-menu .nk-menu-item")
  items.first.wait_for()
  return items.all_text_contents()


def open_item(page, expect, name):
  """Chooses a request: side by side the oldest is chosen already (a tap on it would leave nothing chosen)."""
  head = screen(page).locator(f".row[data-name={name}] .row-head")
  if head.get_attribute("aria-current") != "true":
    head.click()
  expect(screen(page).locator('.nk-item-bar [data-act="copy-link"]')).to_have_count(1)


@pytest.mark.parametrize("size", [(1440, 900), (390, 844)])
def test_the_row_s_menu_is_in_the_item_s_bar_and_copy_link_copies_the_request_s_link(opened, size):
  page, stand, expect = opened(*size)
  page.context.grant_permissions(["clipboard-read", "clipboard-write"])
  nk = screen(page)
  row = nk.locator(".row[data-name=env-pr-2799]")
  more = row.locator(".nk-pane-row-more")
  expect(more).to_have_attribute("aria-label", "More for env-pr-2799")
  more.click()
  from_row = menu_items(page)
  assert from_row == ["Copy link"]
  page.keyboard.press("Escape")
  expect(nk.locator(".nk-menu")).to_have_count(0)
  expect(more).to_be_focused()
  open_item(page, expect, "env-pr-2799")
  # Approve and Reject stay in sight in the item's command bar, which offers the same Copy link, there or in its More.
  expect(nk.locator(".nk-item-bar [data-action=approve]")).to_be_visible()
  expect(nk.locator(".nk-item-bar [data-action=reject]")).to_be_visible()
  expect(nk.locator('.nk-item-bar [data-act="copy-link"]')).to_have_text(from_row)
  nk.locator('.nk-item-bar [data-act="copy-link"]').click()
  expect(nk.locator(".nk-snack .nk-snack-text")).to_have_text("Link copied")
  assert page.evaluate("navigator.clipboard.readText()") == f"{stand.url}/#/authorization/approvals/env-pr-2799"
  assert page.evaluate(CUT) == []
  assert stand.decisions == []


def test_the_history_period_opens_the_kit_s_menu_and_a_pick_changes_the_period(opened):
  page, _, expect = opened(1440, 900)
  show(page, expect, "history")
  nk = screen(page)
  period = nk.locator(".period-box .period")
  expect(period).to_have_text("Last 7 days")
  period.click()
  assert menu_items(page) == ["Last 7 days", "Last 30 days"]
  expect(nk.locator(".nk-menu [aria-checked=true]")).to_have_text("Last 7 days")
  expect(nk.locator('.nk-menu [role="menuitemradio"]')).to_have_count(2)
  nk.locator(".nk-menu .nk-menu-item", has_text="Last 30 days").click()
  expect(nk.locator(".nk-menu")).to_have_count(0)
  expect(period).to_have_text("Last 30 days")
  # The pick is kept as before: the screen opened again reads the same period.
  page.reload()
  navigation.through_the_menu(page, 1)
  show(page, expect, "history")
  expect(screen(page).locator(".period-box .period")).to_have_text("Last 30 days")


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("size", [(1440, 900), (390, 844)])
def test_a_request_s_menu_matches_its_baseline(opened, size, scheme):
  """A row's ⋮ open (#3227) against the PNG in baselines/: NEREUS_UPDATE_BASELINES=1 writes it again."""
  page, _, expect = opened(*size, "en-US", scheme)
  nk = screen(page)
  if size[0] >= 1280:
    expect(nk.locator(".numbers-card")).to_be_visible()
  nk.locator(".row[data-name=env-qa-3] .nk-pane-row-more").click()
  menu_items(page)
  where = "desktop-" if size[0] >= 1280 else ""
  baseline.matches(page, f"approvals-menu-{where}{size[0]}x{size[1]}-{scheme}")


def test_a_row_s_menu_under_an_undo_opens_beside_its_row_and_sends_nothing_yet(opened):
  """A ⋮ tapped while an approval waits out its Undo (#3227): the menu opens at its row (the screen is not redrawn under it),
  and neither it nor a pick in it sends the approval, which its Undo still takes back."""
  page, stand, expect = opened(390, 844)
  nk = screen(page)
  row = rows(page).first
  found = row.bounding_box()
  y = found["y"] + found["height"] / 2
  page.mouse.move(found["x"] + 60, y)
  page.mouse.down()
  for step in range(1, 9):
    page.mouse.move(found["x"] + 60 + step * 25, y)
  page.mouse.up()
  expect(nk.locator(".snackbar")).to_contain_text("Approving env-pr-2799")
  more = nk.locator(".row[data-name=env-qa-3] .nk-pane-row-more")
  more.click()
  assert menu_items(page) == ["Copy link"]
  anchor, menu = more.bounding_box(), nk.locator(".nk-menu").bounding_box()
  assert abs(menu["y"] - (anchor["y"] + anchor["height"] + 4)) <= 2 or menu["y"] + menu["height"] <= anchor["y"]
  expect(more).to_have_attribute("aria-expanded", "true")
  assert stand.decisions == []
  page.keyboard.press("Escape")
  expect(more).to_be_focused()
  # A pick in the menu leaves the approval to its Undo too, which still takes it back.
  page.context.grant_permissions(["clipboard-read", "clipboard-write"])
  more.click()
  nk.locator(".nk-menu .nk-menu-item", has_text="Copy link").click()
  expect(nk.locator(".nk-snack .nk-snack-text")).to_have_text("Link copied")
  assert stand.decisions == []
  # The kit's snackbar sits where the Undo's does: closed, the Undo is in reach again.
  nk.locator('.nk-snack [data-act="close"]').click()
  nk.locator(".snackbar .undo").click()
  expect(nk.locator(".snackbar")).to_have_count(0)
  page.wait_for_timeout(200)
  assert stand.decisions == []


def test_a_phone_s_history_period_opens_the_kit_s_menu(opened):
  page, _, expect = opened(390, 844)
  show(page, expect, "history")
  nk = screen(page)
  period = nk.locator(".period-box .period")
  period.click()
  assert menu_items(page) == ["Last 7 days", "Last 30 days"]
  nk.locator(".nk-menu .nk-menu-item", has_text="Last 30 days").click()
  expect(period).to_have_text("Last 30 days")
  assert page.evaluate(CUT) == []


def test_a_and_r_decide_nothing_while_the_item_s_more_is_open(opened):
  """#3800: the bar's More is a kit menu like a row's: a key meant for it never approves the request behind it."""
  page, stand, expect = opened(1440, 900)
  nk = screen(page)
  expect(nk.locator(".nk-item-bar")).to_be_visible()
  # An item too narrow for the bar, beside its list: Copy link is in More.
  nk.locator(".nk-split").evaluate("(node) => { node.style.width = '750px'; }")
  nk.locator(".nk-item-more").click()
  expect(nk.locator(".nk-menu")).to_be_visible()
  page.keyboard.press("r")
  page.keyboard.press("a")
  expect(nk.locator(".nk-menu")).to_be_visible()
  expect(nk.locator(".sheet")).to_have_count(0)
  page.keyboard.press("Escape")
  expect(nk.locator(".nk-item-more")).to_be_focused()
  assert stand.decisions == []
