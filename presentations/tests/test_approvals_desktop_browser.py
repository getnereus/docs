"""Approvals on a desktop (#2816): the authorization reef's real screen (controllers/openfga/ui/) inside the real portal, on a
stand-in API that records every decision. From 1280 px the screen is a zebra table with the selected request open beside it, a
filter by requester with its chip, and the keys A (after a confirmation) and R (the reject dialog); on a phone the rows read as
sentences. Each tab at 1280 x 720 and 1920 x 1080 in en-US and pt-BR with nothing cut, the filter and its chip, A typed in a
field deciding nothing, Cancel sending nothing, Approve sending once and selecting the next, R opening the dialog, and the phone
at 340, 360, 390 and 412 px in both languages. Skips when there is no browser."""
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
      page.locator("#tabs [data-tab]").nth(1).click()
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
# reaches past the window.
CUT = """() => {
  const screen = document.querySelector("nereus-approvals").shadowRoot;
  const width = document.documentElement.clientWidth;
  const bad = [];
  if (document.documentElement.scrollWidth > width) bad.push("page scrolls sideways");
  for (const el of screen.querySelectorAll(".wrap *")) {
    const box = el.getBoundingClientRect();
    if (!box.width || el.closest(".nk-chips, .swipe-under")) continue;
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


def show(page, expect, view):
  if view != "decide":
    screen(page).locator(f"[data-view={view}]").click()
  expect(screen(page).locator(f"[data-view={view}]")).to_have_attribute("aria-selected", "true")


@pytest.mark.parametrize("view", ["decide", "mine", "history"])
@pytest.mark.parametrize("locale", LOCALES)
@pytest.mark.parametrize("size", [(1280, 720), (1920, 1080)])
def test_each_tab_is_a_desktop_table_with_nothing_cut(opened, size, locale, view):
  page, _, expect = opened(*size, locale)
  show(page, expect, view)
  nk = screen(page)
  expect(nk.locator(".nk-desk")).to_be_visible()
  expect(nk.locator(f"[data-view={view}]")).to_contain_text((PT if locale == "pt-BR" else TABS)[view])
  expect(nk.locator("table.desk-table tbody tr").first).to_be_visible()
  # The requester filter applies to To decide and History, not to My requests.
  expect(nk.locator("[data-field=requester]")).to_have_count(0 if view == "mine" else 1)
  assert nk.locator(".nk-desk").bounding_box()["width"] <= 1440
  assert page.evaluate(CUT) == []
  if view == "decide":
    expect(nk.locator(".desk-detail")).to_be_visible()
    expect(nk.locator("tr[aria-selected=true]")).to_have_attribute("data-name", "env-pr-2799")
    assert nk.locator("th[data-col]").evaluate_all("els => els.map(e => e.dataset.col)") == ["kind", "where", "who", "waiting", "left", "name"]
  # The frame stops at 1440 px and is centred.
  box = nk.locator(".nk-desk").bounding_box()
  if size[0] == 1920:
    assert box["width"] <= 1440


def test_the_requester_filters_to_decide_and_history_and_the_chip_clears_it(opened):
  page, _, expect = opened(1920, 1080)
  nk = screen(page)
  expect(nk.locator("table.desk-table tbody tr")).to_have_count(4)
  nk.locator("tr[data-name=secret-pay-db] [data-action=requester]").click()
  expect(nk.locator("table.desk-table tbody tr")).to_have_count(1)
  expect(nk.locator(".req-chip")).to_contain_text("Requested by bruno · 1 waiting")
  nk.locator("[data-view=history]").click()
  expect(nk.locator("table.desk-table tbody tr")).to_have_count(0)
  nk.locator(".req-chip").click()
  expect(nk.locator(".req-chip")).to_have_count(0)
  expect(nk.locator("table.desk-table tbody tr")).to_have_count(3)
  nk.locator("[data-view=decide]").click()
  expect(nk.locator("table.desk-table tbody tr")).to_have_count(4)
  nk.locator("[data-field=requester]").select_option("ana")
  expect(nk.locator("table.desk-table tbody tr")).to_have_count(2)
  expect(nk.locator(".req-chip")).to_contain_text("Requested by ana · 2 waiting")


def test_a_typed_in_the_free_text_input_decides_nothing(opened):
  page, stand, expect = opened(1920, 1080)
  nk = screen(page)
  expect(nk.locator("tr[aria-selected=true]")).to_have_count(1)
  page.keyboard.press("r")
  expect(nk.locator(".sheet[role=dialog]")).to_be_visible()
  nk.locator("[data-field=free]").click()
  page.keyboard.type("a")
  assert nk.locator("[data-field=free]").input_value() == "a"
  expect(nk.locator(".confirm-dialog")).to_have_count(0)
  assert stand.decisions == []


def test_a_asks_first_cancel_sends_nothing_and_approve_sends_once_and_selects_the_next(opened):
  page, stand, expect = opened(1920, 1080)
  nk = screen(page)
  expect(nk.locator("tr[aria-selected=true]")).to_have_attribute("data-name", "env-pr-2799")
  page.keyboard.press("a")
  dialog = nk.locator(".confirm-dialog")
  expect(dialog).to_be_visible()
  expect(dialog).to_contain_text("Approve this request?")
  assert stand.decisions == []
  dialog.locator("[data-action=confirm-cancel]").click()
  expect(dialog).to_have_count(0)
  assert stand.decisions == []
  page.keyboard.press("a")
  dialog.locator("[data-action=confirm-go]").click()
  expect(nk.locator("tr[data-name=env-pr-2799]")).to_have_count(0)
  assert [(name, action) for name, action, _ in stand.decisions] == [("env-pr-2799", "approve")]
  expect(nk.locator(".snackbar")).to_have_count(0)
  expect(nk.locator("tr[aria-selected=true]")).to_have_attribute("data-name", "secret-pay-db")
  expect(nk.locator("#count")).to_have_text("3")


def test_r_opens_the_reject_reasons_as_a_centred_dialog(opened):
  page, stand, expect = opened(1920, 1080)
  nk = screen(page)
  expect(nk.locator("tr[aria-selected=true]")).to_have_count(1)
  page.keyboard.press("r")
  sheet = nk.locator(".sheet[role=dialog]")
  expect(sheet).to_be_visible()
  expect(nk.locator(".sheet .nk-chip")).to_have_count(3)
  box = sheet.bounding_box()
  assert abs((box["x"] + box["width"] / 2) - 960) < 2 and abs((box["y"] + box["height"] / 2) - 540) < 2
  nk.locator(".sheet .nk-chip").first.click()
  nk.locator(".reject-go").click()
  expect(nk.locator("tr[data-name=env-pr-2799]")).to_have_count(0)
  assert [(name, action) for name, action, _ in stand.decisions] == [("env-pr-2799", "reject")]


@pytest.mark.parametrize("view", ["decide", "history"])
@pytest.mark.parametrize("locale", LOCALES)
@pytest.mark.parametrize("width", [340, 360, 390, 412])
def test_the_phone_rows_read_as_sentences_with_nothing_cut(opened, width, locale, view):
  page, _, expect = opened(width, 844, locale)
  show(page, expect, view)
  nk = screen(page)
  expect(nk.locator(".nk-desk")).to_have_count(0)
  expect(nk.locator("li.row").first).to_be_visible()
  title = nk.locator("li.row .nk-row-title").first.inner_text()
  assert (" wants a new " in title or " quer um novo " in title or " asks to " in title or " pede para " in title or " em " in title or " in " in title), title
  expect(nk.locator("li.row .nk-row-icon[data-kind]").first).to_be_visible()
  assert page.evaluate(CUT) == []
  if view == "decide":
    nk.locator("li.row [data-action=requester]").first.click()
    expect(nk.locator(".req-chip")).to_be_visible()
    assert page.evaluate(CUT) == []


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("size", [(1280, 720), (1920, 1080)])
@pytest.mark.parametrize("view", ["decide", "history"])
def test_the_desktop_matches_its_baseline(opened, view, size, scheme):
  """The desktop screen against the PNG in baselines/ (#2706, #2816): NEREUS_UPDATE_BASELINES=1 writes it again."""
  page, _, expect = opened(*size, "en-US", scheme)
  show(page, expect, view)
  expect(screen(page).locator("table.desk-table tbody tr").first).to_be_visible()
  baseline.matches(page, f"approvals-{view}-desktop-{size[0]}x{size[1]}-{scheme}")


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
  expect(nk.locator("tr[data-name=env-pr-2799]")).to_have_count(0)
  expect(nk.locator("#count")).to_have_text("3")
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
  baseline.matches(page, f"approvals-approve-all-desktop-1280x720-{scheme}")


# A single decision the API refuses (#2931): a 4xx other than 401 is told on its request and the screen stays; the portal's
# problem (dl.problem, which replaces the panel) is kept for what is not about one request, such as a list that cannot be read.
def refuse_all(stand):
  stand.refuse = {each["metadata"]["name"] for each in stand.decide}


def test_a_refused_approve_stays_on_its_request_on_the_desktop(opened):
  page, stand, expect = opened(1920, 1080, setup=refuse_all)
  nk = screen(page)
  expect(nk.locator("tr[aria-selected=true]")).to_have_attribute("data-name", "env-pr-2799")
  page.keyboard.press("a")
  nk.locator(".confirm-dialog [data-action=confirm-go]").click()
  expect(nk.locator(".desk-detail[data-name=env-pr-2799] .line.error")).to_contain_text("env-pr-2799: the gate refused this decision")
  assert stand.asked == ["env-pr-2799"] and stand.decisions == []
  expect(page.locator("dl.problem")).to_have_count(0)
  expect(nk.locator("table.desk-table tbody tr")).to_have_count(4)
  expect(nk.locator("tr[aria-selected=true]")).to_have_attribute("data-name", "env-pr-2799")
  # Another request can be selected, and nothing else on the screen changed.
  nk.locator("tr[data-name=secret-pay-db] td").last.click()
  expect(nk.locator("tr[aria-selected=true]")).to_have_attribute("data-name", "secret-pay-db")


def test_a_refused_approve_stays_on_its_request_on_the_phone(opened):
  page, stand, expect = opened(390, 844, setup=refuse_all)
  nk = screen(page)
  nk.locator("li.row[data-name=env-pr-2799] .row-head").click()
  nk.locator(".detail-view [data-action=approve]").click()
  # The Undo's five seconds pass, then the API refuses it.
  expect(nk.locator(".detail-view .line.error")).to_contain_text("env-pr-2799: the gate refused this decision", timeout=10000)
  expect(page.locator("dl.problem")).to_have_count(0)
  nk.locator(".detail-back").click()
  expect(nk.locator("li.row")).to_have_count(4)
  expect(nk.locator("li.row[data-name=env-pr-2799] .line.error")).to_contain_text("the gate refused this decision")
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
  """The refused request (#2931), in the desktop's side panel and in the phone's row, against the PNG in baselines/:
  NEREUS_UPDATE_BASELINES=1 writes it again."""
  page, _, expect = opened(*size, "en-US", scheme, setup=refuse_all)
  nk = screen(page)
  if size[0] >= 1280:
    expect(nk.locator("tr[aria-selected=true]")).to_have_attribute("data-name", "env-pr-2799")
    page.keyboard.press("a")
    nk.locator(".confirm-dialog [data-action=confirm-go]").click()
    expect(nk.locator(".desk-detail .line.error")).to_be_visible()
    name = f"approvals-refused-desktop-{size[0]}x{size[1]}-{scheme}"
  else:
    nk.locator("li.row[data-name=env-pr-2799] .row-head").click()
    nk.locator(".detail-view [data-action=approve]").click()
    expect(nk.locator(".detail-view .line.error")).to_be_visible(timeout=10000)
    nk.locator(".detail-back").click()
    expect(nk.locator("li.row[data-name=env-pr-2799] .line.error")).to_be_visible()
    name = f"approvals-refused-phone-{size[0]}x{size[1]}-{scheme}"
  baseline.matches(page, name)
