"""The portal's navigation of Material 3 (#1838), in headless Chromium under the portal's exact policy: the real
index.html, app.js, app.css, screens.js and icons.js, signed in through a stand-in of oidc-client-ts, with the reefs'
screens of a stand-in GET /v1/screens. The home screen (#740, the instance's status from a stand-in GET /v1/status) and
one destination per reef; a reef with several screens shows them as
primary tabs; a navigation bar at the bottom on a phone, a menu at the side from 600 px, a modal drawer above five
destinations; a screen's nereus-focus hides it all. Set NEREUS_SHOTS to a folder to keep the screenshots (the PR's).
Skips when there is no browser."""
import datetime
import http.server
import importlib.machinery
import importlib.util
import json
import os
import pathlib
import re
import threading
import time

import pytest

HERE = pathlib.Path(__file__).resolve().parent.parent
REPO = HERE.parents[1]


def load(name, path):
  loader = importlib.machinery.SourceFileLoader(name, str(path))
  module = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
  loader.exec_module(module)
  return module


portal = load("portal_navigation", REPO / "controllers" / "nereus-portal" / "portal.py")

# oidc-client-ts stood in: a user signed in, never expired; nothing is redirected.
OIDC = """window.oidc = {
  UserManager: class {
    constructor() { this.events = { addUserLoaded() {}, addAccessTokenExpiring() {} }; }
    getUser() { return Promise.resolve({ access_token: "token", refresh_token: "refresh", id_token: "id", expired: false }); }
  },
  WebStorageStateStore: class {},
  InMemoryWebStorage: class {},
};
"""

# A reef's screen: its element names itself and holds a button that asks for the whole view (nereus-focus, #1761).
MODULE = """customElements.define("%s", class extends HTMLElement {
  connectedCallback() {
    const name = document.createElement("p");
    name.textContent = "%s";
    const focus = document.createElement("button");
    focus.type = "button";
    focus.className = "focus";
    focus.textContent = "Open one";
    focus.addEventListener("click", () => this.dispatchEvent(new CustomEvent("nereus-focus", { detail: { focused: true } })));
    this.replaceChildren(name, focus);
  }
});
"""

PRESENTATIONS = [
  {"reef": "presentations", "tab": "Sessions", "element": "nereus-presentations-drive", "module": "drive.js", "icon": "presentation"},
  {"reef": "presentations", "tab": "Decks", "element": "nereus-presentations-decks", "module": "decks.js", "icon": "folder"},
]
TIDE = {"reef": "ideas", "tab": "Tide", "element": "nereus-tide", "module": "tide.js", "icon": "waves"}
USAGE = {"reef": "usage", "tab": "Usage", "element": "nereus-usage", "module": "usage.js", "icon": "gauge"}
MORE = [{"reef": f"extra-{n}", "tab": f"Extra {n}", "element": f"nereus-extra-{n}", "module": "x.js", "icon": "nowhere"} for n in range(3)]

# GET /v1/status as the API answers it (#739): the core, a reef that needs attention, one that waits, the good ones.
def row(reef, nereid, status="Ready", reason=None, version="1.0.0", created="2026-11-20T00:00:00Z"):
  return {"reef": reef, "nereid": nereid, "version": version, "status": status, "reason": reason, "createdAt": created}


# core's two rows (#2195): the Nereus API and thetis, each a Nereid with its signals and its screen.
CORE_ROW = row("core", "core", version="0.1.0")
THETIS_ROW = row("core", "thetis", version="0.1.0")
INSTALLATION = {"name": "nereus", "alias": "nereus-local", "url": "https://nereus.example.com"}
STATUS = {
  "installation": INSTALLATION,
  "registry": None,
  "items": [
    CORE_ROW,
    row("presentations", "leagore"),
    row("release", "flux", "NotReady", "the HelmRelease podinfo failed: install retries exhausted"),
    row("secrets", "openbao"),
    row("tenancy", "-", "Waiting", version="-"),
    row("usage", "reference-usage"),
  ],
}
EMPTY = {"installation": INSTALLATION, "registry": None, "items": [CORE_ROW, THETIS_ROW]}
GOOD = {"installation": INSTALLATION, "registry": None, "items": [CORE_ROW, row("secrets", "openbao"), row("usage", "reference-usage")]}
DOWN = (503, {"error": {"code": 503, "message": "cannot read the cluster from the Kubernetes API"}})

LISTENER = """
window.__csp = [];
document.addEventListener('securitypolicyviolation', e => window.__csp.push(e.effectiveDirective + ' ' + e.blockedURI), true);
"""


# She does not administer the platform, so her menu has no Users (#3419, test_users_browser.py has who does).
ANA = {"sub": "u1", "name": "Ana Example", "email": "ana@example.com", "identityProvider": "google", "groups": ["nereus-admins", "nereus-users"], "administrator": False}
BRUNO = {"sub": "u2", "name": "Bruno Example", "email": "bruno@example.com", "groups": ["nereus-users"]}


class Stand:
  def __init__(self, items, status=None, person=None, detail=None, missing=(), api=None, slow=0):
    files = portal.files()
    stand = self
    # Every path asked for, and the portal's files answered 404 as if they failed to load (#1815).
    self.served = []
    answers = [status or (200, STATUS)]
    self.answers = answers
    self.asked = []
    self.bodies = []
    # A Nereid's screen (#2176): GET /v1/status/<reef>/<nereid>?range=<range>, by "<reef>/<nereid>"; 404 for any other.
    self.details = dict(detail or {})
    # The Environments (#2304): GET /v1/environment/environments and /v1/environment/workloads, by path; 404 without.
    self.api = dict(api or {})
    # A path of the api answered late, in seconds, by path (the Environments' first read on a slow phone, a test's before).
    self.delays = {}
    self.detail_asked = []
    by_module = {f"/reefs/{item['reef']}/ui/{item['module']}": item for item in items}

    class Handler(http.server.BaseHTTPRequestHandler):
      def log_message(self, *args):
        pass

      def asked_status(self):
        stand.asked.append("status")

      def detail(self, path):
        stand.detail_asked.append(self.path)
        code, body = stand.details.get(path[len("/v1/status/"):], (404, {"error": {"code": 404, "message": "no such Nereid"}}))
        if code == 200:
          body = {**body, "range": self.path.partition("range=")[2]}
        self.secure(code, "application/json", json.dumps(body).encode())

      def secure(self, code, kind, data, more=None):
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(data)))
        for key, value in {**portal.headers("https://auth.example.com"), **(more or {})}.items():
          self.send_header(key, value)
        self.end_headers()
        self.wfile.write(data)

      def do_GET(self):
        path = self.path.split("?")[0]
        stand.served.append(path)
        js = "text/javascript; charset=utf-8"
        if path == "/vendor/oidc-client-ts-3.5.0.min.js":
          self.secure(200, js, OIDC.encode())
        elif path == "/config.json":
          body = {"issuer": "https://auth.example.com/realms/nereus", "clientId": "nereus-portal", "publicUrl": "https://portal.example.com"}
          self.secure(200, "application/json", json.dumps(body).encode())
        elif path == "/v1/me":
          self.secure(200, "application/json", json.dumps(person or ANA).encode())
        elif path == "/v1/status":
          code, body = answers[0]
          self.asked_status()
          self.secure(code, "application/json", json.dumps(body).encode())
        elif path.startswith("/v1/status/"):
          self.detail(path)
        elif self.path in stand.api or path in stand.api:
          stand.asked.append(path)
          time.sleep(stand.delays.get(path, 0))
          # An answer of its own for one query (?mine=true and ?decidable=true, #4851), else the path's.
          found = stand.api[self.path if self.path in stand.api else path]
          if callable(found):
            # A route whose answer follows its query, with headers of its own (the trail's entries, #4854): (code, type, bytes, headers).
            self.secure(*found(self.path))
          else:
            self.secure(found[0], "application/json", json.dumps(found[1]).encode())
        elif path == "/v1/screens":
          # A slow API (#2943): what the page shows while it waits is what a person sees on load.
          time.sleep(slow)
          # An item's "source" is the stand's own: the module it serves for that screen, never part of the API's answer.
          self.secure(200, "application/json", json.dumps({"items": [{key: value for key, value in item.items() if key != "source"} for item in items]}).encode())
        elif path in by_module:
          item = by_module[path]
          self.secure(200, js, (item.get("source") or MODULE % (item["element"], item["tab"])).encode())
        elif path == "/sw.js":
          self.secure(404, "text/plain", b"no worker on the stand\n")
        elif path in files and path not in missing:
          self.secure(200, portal.content_type(files[path]), files[path].read_bytes())
        else:
          self.secure(404, "application/json", b"{}")

      # A write the stand answers (#2952: the profile's Devices and keys removes a device and sends it a test), by "<METHOD> <path>".
      def written(self):
        data = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        path = self.path.split("?")[0]
        key = f"{self.command} {path}"
        stand.asked.append(key)
        # What was sent (#3200: the Environments' PUT), by "<METHOD> <path>".
        stand.bodies.append((key, json.loads(data) if data else None))
        code, body = stand.api.get(key, (404, {}))
        self.secure(code, "application/json", json.dumps(body).encode())

      do_POST = written
      do_PUT = written
      do_DELETE = written

    self.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    self.url = f"http://127.0.0.1:{self.server.server_port}"
    threading.Thread(target=self.server.serve_forever, daemon=True).start()

  def close(self):
    self.server.shutdown()


# Each frame drawn whole (#3277). By default Chrome repaints only the piece of a tile that changed, over what the tile held:
# the edge pixels of a shape near that piece (an avatar at a fraction of a pixel, a card's corner) then depend on which
# changes got a frame of their own, a focus ring on the keyboard's path or a step of the first load, and that follows the
# machine's load. The Project at 1280 px, 40 runs: 23 different pictures, 6 of them past the tolerance; with this, 1.
RASTER = "--disable-partial-raster"


# One browser, the full Chromium of the pinned Playwright in its new headless mode, with no fallback (#3589): the
# headless shell draws a fallback font's glyph (the row's ⋮) 0.25 px wider than Chromium and Chrome do, which moves a
# centred line by a fraction of a pixel, and a fallback to the system's Chrome hid that switch until the baselines failed.
# It needs no display, so it runs the same on a machine without one.
def chromium(playwright):
  try:
    return playwright.chromium.launch(channel="chromium", args=[RASTER])
  except Exception as error:
    pytest.fail("no Chromium: run `uvx playwright==1.66.0 install chromium`\n" + (str(error).splitlines() or [""])[0])


@pytest.fixture
def portal_page():
  """Opens the portal on a stand with the given screens, at a size, a scheme and a language; at the end: no page error,
  no CSP violation, no request to another origin."""
  pytest.importorskip("playwright")
  from playwright import sync_api
  stands, checks = [], []
  with sync_api.sync_playwright() as playwright:
    browser = chromium(playwright)

    def opened(items, width=390, height=844, scheme="dark", locale="en-US", status=None, touch=False, clock=False, person=None, script=None,
               detail=None, start="", missing=(), api=None, slow=0, before=None, failed=False):
      stand = Stand(items, status, person, detail, missing, api, slow)
      stands.append(stand)
      context = browser.new_context(viewport={"width": width, "height": height}, color_scheme=scheme, locale=locale, has_touch=touch)
      page = context.new_page()
      page.stand = stand
      if clock:
        page.clock.install()
      errors, outside = [], []
      page.add_init_script(LISTENER)
      if script:
        page.add_init_script(script)
      page.on("pageerror", lambda error: errors.append(str(error)))
      page.on("request", lambda request: None if request.url.startswith(stand.url) else outside.append(request.url))
      # A test's own preparation before the page loads, such as a route that rewrites a stylesheet (#3046).
      if before:
        before(page)
      # The portal opens on the Home (#4851, test_portal_home_browser.py): these tests start on Status, by its address; "/" is the portal's own.
      page.goto(stand.url + "/" + {"": "#/status", "/": ""}.get(start, start))
      if failed:
        # The full-screen failure (#3333): no shell to wait for.
        page.locator("#failed:not([hidden])").wait_for()
      elif start not in ("", "/"):
        page.locator("#nereid:not([hidden])").wait_for()
      else:
        page.locator("#tabs:not([hidden])").wait_for()
        # A locator's wait polls from Python: the portal's CSP refuses wait_for_function's string, an eval (#2309).
        page.locator("#tabs [data-tab]").nth(2 if items else 1).wait_for(state="attached")
      checks.append((page, errors, outside))
      return page

    yield opened, sync_api.expect
    for page, errors, outside in checks:
      assert page.evaluate("window.__csp") == []
      assert errors == [] and outside == [], (errors, outside)
    browser.close()
  for stand in stands:
    stand.close()


def shot(page, name, full=False):
  folder = os.environ.get("NEREUS_SHOTS")
  if folder:
    pathlib.Path(folder).mkdir(parents=True, exist_ok=True)
    page.wait_for_timeout(300)
    page.screenshot(path=str(pathlib.Path(folder) / f"{name}.png"), full_page=full)


def settled(page, wanted, timeout_ms=3000):
  """Waits for the navigation's box to reach where it goes (the drawer's slide is a transition), polling from Python:
  the portal's CSP refuses wait_for_function's string, an eval."""
  box = None
  for _ in range(timeout_ms // 50):
    box = page.locator("#tabs").bounding_box()
    if box and wanted(box):
      return
    page.wait_for_timeout(50)
  raise AssertionError(f"#tabs never settled: {box}")


def open_menu(page):
  """The menu of areas (#3787) in sight at any width: a phone's drawer behind its button, or from 600 px the pointer on the
  button when the menu is away. A phone's bar is always in sight."""
  if page.locator("#menu").is_visible():
    if page.locator("#tabs[data-open]").count() == 0:
      page.locator("#menu").click()
  elif page.locator('html[data-menu="away"]').count() and page.viewport_size["width"] >= 600:
    page.locator("#menu-pin").hover()


def open_account(page):
  """The menu of the account (#4374), over the menu's foot, open at any width with a menu behind a button or at the side."""
  open_menu(page)
  if page.locator("#menu-account").get_attribute("aria-expanded") == "false":
    page.locator("#menu-account").click()
  page.locator("#account-menu").wait_for()


def through_the_menu(page, tab, kind=None):
  """Opens a destination (its id, or its place among them, Status the first: the Home is no part of the count), or a kind of a Reef, as a person does: the menu, its area, its row.
  From 600 px the pointer then leaves the row, which is over the content, for a place where it hovers nothing."""
  if isinstance(tab, int):
    row = page.locator('#tabs [data-tab]:not([data-tab="home"])').nth(tab)
  else:
    row = page.locator(f'#tabs [data-reef="{tab}"][data-kind="{kind}"]' if kind else f'#tabs [data-tab="{tab}"]')
  row.wait_for(state="attached")
  # The rows are attached before the menu is laid out, and unseen until then (app.js, menuReady): read earlier, a row of a
  # phone's bar, which has no panel, looks like one in a closed panel (#4296).
  page.locator("#tabs[data-ready]").wait_for(state="attached")
  open_menu(page)
  # A phone's bar has no areas. An area that closes shows its rows for a moment more: its own state says it, not its rows.
  area = row.evaluate("(node) => (node.closest('.menu-panel') || { dataset: {} }).dataset.panelOf || null")
  if area and page.locator(f'#tabs button[data-area="{area}"]').get_attribute("aria-expanded") == "false":
    page.locator(f'#tabs button[data-area="{area}"]').click()
  row.click()
  # A row chosen puts away the drawer, or the menu the pointer showed (#4374).
  page.locator("html:not([data-peek]) #tabs:not([data-open])").wait_for(state="attached")
  if page.viewport_size["width"] >= 600:
    if page.locator('html[data-menu="away"]').count():
      page.mouse.move(page.viewport_size["width"] / 2, 2)
      page.wait_for_timeout(350)
    else:
      page.mouse.move(120, page.viewport_size["height"] - 180)


def open_profile(page):
  """Opens the profile page (#2952) and waits for its hub (#4373): from the avatar in the top bar of a phone with its bar, else
  from the account's menu (#4374)."""
  if page.viewport_size["width"] < 600:
    page.locator("#avatar").click()
  else:
    open_account(page)
    page.locator("#menu-profile").click()
  page.locator("#profile-rows .nk-pane-row").first.wait_for()


def section(page, name):
  """Opens a section of the profile's hub (#4373) by its row, back on the hub first on one pane."""
  row = page.locator(f'#profile-rows [data-section="{name}"]')
  if not row.is_visible():
    page.locator("#app-back").click()
  row.click()
  assert at_hash(page) == f"#/profile/{name}"


def choose_language(page, wanted):
  """Signed in, the language is a setting of Settings (#2951; the account sheet's before it, #2024), which leaves the screen
  shown: the corner's switch, hidden while signed in, takes the same click, so the screen under test stays where it is.
  Settings' own control is tested in test_portal_settings_browser.py."""
  page.locator(f'nav.lang [data-language="{wanted}"]').dispatch_event("click")


def labels(page):
  return page.locator("#tabs [data-tab] .label").all_text_contents()


def test_a_destination_opens_when_its_row_comes_before_the_menu_is_laid_out(portal_page):
  """#4296: the Environments' row joins the menu at their answer, and the menu stays unseen until the screens' one, late
  here. The page loads again because opened() itself waits for the menu in sight."""
  opened, expect = portal_page
  page = opened(PRESENTATIONS, api=ENVIRONMENTS, slow=1.5)
  page.reload(wait_until="commit")
  page.locator('#tabs [data-tab="environments"]').wait_for(state="attached")
  expect(page.locator("#tabs")).not_to_have_attribute("data-ready", "")
  through_the_menu(page, "environments")
  expect(page.locator('#tabs [data-tab="environments"]')).to_have_attribute("aria-current", "page")


@pytest.mark.parametrize("scheme", ["dark", "light"])
def test_a_phone_has_a_bar_at_the_bottom_one_destination_per_reef_and_its_screens_as_tabs(portal_page, scheme):
  opened, expect = portal_page
  page = opened([*PRESENTATIONS, TIDE, USAGE], scheme=scheme)
  assert labels(page) == ["Home", "Status", "Presentations", "Tide", "Usage"]
  bar = page.locator("#tabs").bounding_box()
  assert bar["y"] + bar["height"] == pytest.approx(844, abs=1) and bar["width"] == pytest.approx(390, abs=1)
  for button in page.locator("#tabs [data-tab]").all():
    box = button.bounding_box()
    assert box["width"] >= 48 and box["height"] >= 48
  shot(page, f"nav-phone-status-{scheme}")

  through_the_menu(page, "presentations")
  expect(page.locator('#tabs [data-tab="presentations"]')).to_have_attribute("aria-current", "page")
  expect(page.locator("#reef-tabs")).to_be_visible()
  expect(page.locator("#reef-tabs [role=tab]:visible")).to_have_text(["Sessions", "Decks"])
  expect(page.locator("#reef-tabs [aria-selected=true]")).to_have_text("Sessions")
  expect(page.locator("nereus-presentations-drive")).to_be_visible()
  shot(page, f"nav-phone-presentations-{scheme}")

  page.locator("#reef-tabs [role=tab]", has_text="Decks").click()
  expect(page.locator("nereus-presentations-decks")).to_be_visible()
  expect(page.locator("nereus-presentations-drive")).to_be_hidden()

  # Back on the reef, its last screen opens again; a reef of one screen shows no tabs.
  through_the_menu(page, "ideas")
  expect(page.locator("#reef-tabs")).to_be_hidden()
  expect(page.locator("nereus-tide")).to_be_visible()
  through_the_menu(page, "presentations")
  expect(page.locator("nereus-presentations-decks")).to_be_visible()


def test_a_screen_that_asks_for_the_whole_view_hides_the_bar_and_the_tabs(portal_page):
  opened, expect = portal_page
  page = opened([*PRESENTATIONS])
  through_the_menu(page, "presentations")
  page.locator("nereus-presentations-drive .focus").click()
  expect(page.locator("#tabs")).to_be_hidden()
  expect(page.locator("#reef-tabs")).to_be_hidden()


def test_more_than_five_destinations_go_to_a_modal_drawer(portal_page):
  opened, expect = portal_page
  page = opened([*PRESENTATIONS, TIDE, USAGE, *MORE])
  assert page.evaluate("document.documentElement.dataset.nav") == "drawer"
  assert len(labels(page)) == 8
  expect(page.locator("#menu")).to_be_visible()
  # The drawer slides out once the page knows it has more than five destinations: wait for the slide's end, never read
  # its box mid-transition.
  settled(page, lambda box: box["x"] + box["width"] <= 0)
  page.locator("#menu").click()
  expect(page.locator("#tabs")).to_have_attribute("data-open", "")
  settled(page, lambda box: box["x"] == 0)
  shot(page, "nav-phone-drawer-dark")
  page.keyboard.press("Escape")
  expect(page.locator("#scrim")).to_be_hidden()
  through_the_menu(page, "extra-1")
  expect(page.locator("#scrim")).to_be_hidden()
  expect(page.locator("nereus-extra-1")).to_be_visible()


def test_the_menu_opens_from_an_opened_team_and_reaches_another_screen(portal_page):
  """#3512 (NDS NV1): on a phone with the drawer, three levels down (the Teams, a team opened, one of its members), the
  menu button is still on the top row: it opens the menu, and another screen is an area and a row away (#3787)."""
  opened, expect = portal_page
  org, team = "org-4p7k3m9q2x", "team-bbbbbbbbbb"
  owner = {"kind": "Organization", "id": org}
  item = {"metadata": {"name": team}, "spec": {"name": "payments", "owner": owner}}
  members = [{"metadata": {"name": f"{team}.bruno"}, "spec": {"team": team, "user": "bruno", "kind": "person"}}]
  person = {**ANA, "organizations": [{"id": org, "name": "example", "teams": [{"id": team, "name": "payments", "owner": owner}]}]}
  page = opened([*PRESENTATIONS, TIDE, USAGE, *MORE], person=person, api={
    "/v1/tenancy/projects": (200, {"items": []}), "/v1/teams/teams": (200, {"items": [item]}),
    f"/v1/teams/teams/{team}": (200, {"object": item, "members": members}), "/v1/authentication/invitations": (200, {"items": []})})
  expect(page.locator("html")).to_have_attribute("data-nav", "drawer")
  through_the_menu(page, "teams")
  page.locator(f'#teams-rows [data-id="{team}"]').click()
  page.locator('#teams-one [data-role="open"]').click()
  page.locator('#teams-rows [data-id="bruno"]').click()
  expect(page.locator("#teams-split")).to_have_attribute("data-pane", "item")
  expect(page.locator("#app-back")).to_be_visible()
  page.locator("#menu").click(timeout=5000)
  expect(page.locator("#tabs")).to_have_attribute("data-open", "")
  through_the_menu(page, "extra-1")
  expect(page.locator("#scrim")).to_be_hidden()
  expect(page.locator("nereus-extra-1")).to_be_visible()
  expect(page.locator("#app-back")).to_be_hidden()


def in_the_drawer_by_tab(page, presses=40):
  """The ids of the stops Tab reaches inside #tabs, over a number of presses from the page's start."""
  page.evaluate("() => document.activeElement && document.activeElement.blur()")
  found = []
  for _ in range(presses):
    page.keyboard.press("Tab")
    stop = page.evaluate("() => { const e = document.activeElement; return e && e.closest('#tabs') ? (e.id || e.dataset.tab || e.tagName) : null; }")
    if stop and stop not in found:
      found.append(stop)
  return found


def test_the_closed_drawer_is_off_the_keyboard_s_path(portal_page):
  """#3336: closed, the drawer sits off screen and its destinations are off the keyboard's path; the menu button opens
  it and they are back on it; Escape takes them off again and gives the focus back to the menu button."""
  opened, expect = portal_page
  page = opened([*PRESENTATIONS, TIDE, USAGE, *MORE])
  expect(page.locator("html")).to_have_attribute("data-nav", "drawer")
  settled(page, lambda box: box["x"] + box["width"] <= 0)
  expect(page.locator("#tabs")).to_have_attribute("inert", "")
  assert in_the_drawer_by_tab(page) == []
  page.locator("#menu").click()
  expect(page.locator("#tabs")).to_have_attribute("data-open", "")
  expect(page.locator("#tabs")).not_to_have_attribute("inert", "")
  settled(page, lambda box: box["x"] == 0)
  reached = in_the_drawer_by_tab(page)
  assert "menu-account" in reached, reached
  # Closed from inside, the focus goes back to the menu button, never to the page's start.
  page.locator("#menu-account").focus()
  page.keyboard.press("Escape")
  expect(page.locator("#scrim")).to_be_hidden()
  expect(page.locator("#tabs")).to_have_attribute("inert", "")
  expect(page.locator("#menu")).to_be_focused()


@pytest.mark.parametrize("width", [390, 412])
@pytest.mark.parametrize("locale,scheme", [("en-US", "light"), ("pt-BR", "dark")])
def test_the_phone_s_drawer_has_the_account_at_its_foot_and_its_rows_close_it(portal_page, width, locale, scheme):
  """#3040, #4374: as the menu's foot from 600 px, the drawer ends with the account, under the last area; its menu's Settings
  and Your profile each open their page and close the drawer."""
  opened, expect = portal_page
  page = opened([*PRESENTATIONS, TIDE, USAGE, *MORE], width=width, locale=locale, scheme=scheme)
  assert page.evaluate("document.documentElement.dataset.nav") == "drawer"
  settled(page, lambda box: box["x"] + box["width"] <= 0)
  page.locator("#menu").click()
  settled(page, lambda box: box["x"] == 0)
  drawer = page.locator("#tabs").bounding_box()
  last = page.locator("#tabs [data-area]:visible").last.bounding_box()
  settings, account = page.locator("#menu-settings"), page.locator("#menu-account")
  expect(settings).to_be_hidden()
  expect(account).to_be_visible()
  expect(page.locator("#menu-name")).to_be_visible()
  expect(page.locator("#menu-name")).not_to_be_empty()
  box = account.bounding_box()
  assert last["y"] + last["height"] <= box["y"]
  assert drawer["x"] <= box["x"] and box["x"] + box["width"] <= drawer["x"] + drawer["width"] + 0.5
  assert box["y"] + box["height"] <= drawer["y"] + drawer["height"] + 0.5
  shot(page, f"nav-phone-drawer-foot-{width}-{locale}-{scheme}")
  account.click()
  expect(settings.locator(".label")).to_have_text("Configurações" if locale == "pt-BR" else "Settings")
  settings.click()
  expect(page.locator("#scrim")).to_be_hidden()
  expect(page.locator("#profile-title")).to_have_text("Preferências" if locale == "pt-BR" else "Preferences")
  assert at_hash(page) == "#/profile/preferences"
  page.locator("#menu").click()
  settled(page, lambda box: box["x"] == 0)
  expect(settings).to_have_attribute("aria-current", "page")
  account.click()
  page.locator("#menu-profile").click()
  expect(page.locator("#scrim")).to_be_hidden()
  page.locator("#profile-rows .nk-pane-row").first.wait_for()
  assert at_hash(page).startswith("#/profile")


def test_the_reef_s_name_follows_the_language(portal_page):
  opened, expect = portal_page
  page = opened([*PRESENTATIONS, TIDE], locale="pt-BR")
  assert labels(page) == ["Início", "Status", "Apresentações", "Tide"]
  choose_language(page, "en")
  assert labels(page) == ["Home", "Status", "Presentations", "Tide"]
  expect(page.locator("#tabs")).to_have_attribute("aria-label", "Main")


@pytest.mark.parametrize("width,height", [(390, 844), (1280, 800)])
@pytest.mark.parametrize("scheme", ["dark", "light"])
def test_a_reef_s_screen_fills_the_portal_under_a_top_app_bar_with_no_card(portal_page, width, height, scheme):
  """#1846, #2944: the top bar names the destination; the screen has no card around it and fills the width beside the
  menu or above the bar; the sign-in card's mark steps aside."""
  opened, expect = portal_page
  page = opened([*PRESENTATIONS, TIDE, USAGE], width=width, height=height, scheme=scheme)
  expect(page.locator("#app-bar")).to_be_visible()
  # The path starts with the screen: alone on a phone, before the Nereid a desktop's home opens beside its list.
  expect(page.locator("#app-title" if width < 1280 else "#app-subtitle")).to_have_text("Status")
  expect(page.locator("main .mark")).to_be_hidden()
  through_the_menu(page, "presentations")
  expect(page.locator("#app-title")).to_have_text("Presentations")
  card = page.locator("main.card")
  assert card.evaluate("e => getComputedStyle(e).borderTopWidth") == "0px"
  assert card.evaluate("e => getComputedStyle(e).backgroundColor") == "rgba(0, 0, 0, 0)"
  box = page.locator("nereus-presentations-drive").bounding_box()
  # 16 px from the menu (pinned at 1280 px on a first visit: 244 px) or from a phone's edge.
  start = 244 + 16 if width >= 600 else 16
  assert box["x"] == pytest.approx(start, abs=1) and box["x"] + box["width"] == pytest.approx(width - 16, abs=1)
  bar = page.locator("#app-bar").bounding_box()
  # Option G (#3323) with no Organization in /v1/me: a phone keeps the path's 48 px row for the avatar over the title's
  # 56 px row; from 600 px the title's row alone.
  assert bar["y"] == 0 and bar["height"] == pytest.approx(48 + 56 + 1 if width < 600 else 56 + 1, abs=1)
  shot(page, f"app-bar-{'wide' if width >= 600 else 'phone'}-presentations-{scheme}")
  through_the_menu(page, "ideas")
  expect(page.locator("#app-title")).to_have_text("Tide")


def test_the_app_bar_follows_the_language_and_steps_aside_on_focus(portal_page):
  opened, expect = portal_page
  page = opened([*PRESENTATIONS], locale="pt-BR")
  expect(page.locator("#app-title")).to_have_text("Status")
  through_the_menu(page, "presentations")
  expect(page.locator("#app-title")).to_have_text("Apresentações")
  expect(page.locator("#reef-tabs [role=tab]:visible")).to_have_text(["Sessões", "Decks"])
  choose_language(page, "en")
  expect(page.locator("#app-title")).to_have_text("Presentations")
  expect(page.locator("#reef-tabs [role=tab]:visible")).to_have_text(["Sessions", "Decks"])
  page.locator("nereus-presentations-drive .focus").click()
  expect(page.locator("#app-bar")).to_be_hidden()



@pytest.mark.parametrize("width", [340, 360, 390, 412])
@pytest.mark.parametrize("locale", ["pt-BR", "en-US"])
def test_no_label_is_cut_on_a_phone_in_either_language(portal_page, width, locale):
  """docs/agent/decks.md, Screens on a phone: every row of controls measured in both languages at 340 to 412 px: no
  label of the bar, the app bar or the primary tabs cut, nothing past the screen's edge, no horizontal scroll."""
  opened, expect = portal_page
  page = opened([*PRESENTATIONS, TIDE, USAGE], width=width, locale=locale)
  through_the_menu(page, "presentations")
  found = page.evaluate("""() => ({
    scroll: document.documentElement.scrollWidth > innerWidth,
    cut: [...document.querySelectorAll('#tabs .label, #app-title, #reef-tabs [role=tab]:not([hidden])')]
      .filter((e) => e.scrollWidth > e.clientWidth + 1 || e.getBoundingClientRect().right > innerWidth)
      .map((e) => e.textContent),
  })""")
  assert found == {"scroll": False, "cut": []}


# The home screen (#740, Material 3): the instance's status after signing in.
def rgb(hex_colour):
  value = hex_colour.lstrip("#")
  return "rgb({}, {}, {})".format(*(int(value[i:i + 2], 16) for i in (0, 2, 4)))


SUCCESS = {"dark": rgb("#5cc27e"), "light": rgb("#1f7a3a")}
WARNING = {"dark": rgb("#e09a3a"), "light": rgb("#b06a0f")}


def home(page):
  page.locator("#status-rows:not([hidden]), #status-empty:not([hidden]), #status-error:not([hidden])").wait_for()
  return page


@pytest.mark.parametrize("scheme", ["dark", "light"])
def test_the_home_screen_shows_the_worst_state_and_the_rows_that_need_attention_first(portal_page, scheme):
  opened, expect = portal_page
  page = home(opened([*PRESENTATIONS, USAGE], scheme=scheme))
  expect(page.locator('#tabs [data-tab="status"]')).to_have_attribute("aria-current", "page")
  # The top bar says where the person is (#2944); the status line under the content says Live and when it was read.
  expect(page.locator("#app-title")).to_have_text("Status")
  expect(page.locator("#app-subtitle")).to_be_hidden()
  expect(page.locator("#shell-live")).to_have_text("Live")
  expect(page.locator("#avatar-face")).to_have_text("AE")
  expect(page.locator("#summary-title")).to_have_text("1 needs attention")
  # The summary is one line (#2947): how many are ready and when; the reefs and Nereids counted on hover.
  expect(page.locator("#summary-line")).to_contain_text("4 ready · checked")
  expect(page.locator("#summary-line")).to_have_attribute("title", re.compile(r"6 reefs · 5 Nereids$"))
  # One row per Nereid (#2416): the Nereid, its state, a line of the reefs it serves; the reef waiting for one under them.
  expect(page.locator("#attention .nk-pane-row-name")).to_have_text(["flux"])
  expect(page.locator("#attention .nk-pane-row-meta").first).to_have_text("release · the HelmRelease podinfo failed: install retries exhausted")
  expect(page.locator("#attention .nk-item-state")).to_have_text(["NotReady"])
  expect(page.locator("#unserved-title")).to_have_text("Reefs waiting for a Nereid · 1")
  expect(page.locator("#unserved .nk-pane-row-name")).to_have_text(["tenancy"])
  expect(page.locator("#unserved .nk-item-state")).to_have_text(["Waiting"])
  expect(page.locator("#attention .nk-item-state")).to_have_attribute("data-tone", "warn")
  # On the Split no group folds (#2947): every row shows.
  expect(page.locator("#good-title")).to_have_text("All good · 4")
  shot(page, f"home-phone-attention-{scheme}")
  expect(page.locator("#good .nk-pane-row-name")).to_have_text(["core", "leagore", "openbao", "reference-usage"])
  expect(page.locator("#good .nk-pane-row-meta")).to_have_text(["core", "presentations", "secrets", "usage"])
  expect(page.locator("#good .nk-item-state").first).to_have_attribute("data-tone", "ok")
  # One row per Nereid and one per reef waiting for one: here as many as nereus status's rows.
  assert page.locator("#status .nk-pane-row").count() == len(STATUS["items"])
  for button in page.locator("#status .nk-pane-row, #refresh, #avatar").all():
    box = button.bounding_box()
    assert box["height"] >= 36 and box["width"] >= 36


def re_age():
  import re
  return re.compile(r"^\d+[smhd]$")


def test_all_good_shows_every_row_and_no_attention_group(portal_page):
  opened, expect = portal_page
  page = home(opened([], status=(200, GOOD)))
  expect(page.locator("#summary-title")).to_have_text("All good")
  expect(page.locator("#attention-title")).to_be_hidden()
  expect(page.locator("#good .nk-pane-row-name")).to_have_text(["core", "openbao", "reference-usage"])
  expect(page.locator("#summary-dot")).to_have_attribute("data-tone", "ok")


@pytest.mark.parametrize("scheme", ["dark", "light"])
def test_an_instance_with_only_the_core_invites_to_install_the_first_reef(portal_page, scheme):
  opened, expect = portal_page
  page = home(opened([], status=(200, EMPTY), scheme=scheme))
  expect(page.locator("#summary-title")).to_have_text("Instance ready")
  expect(page.locator("#summary-line")).to_have_attribute("title", re.compile(r"only the core · no reef$"))
  expect(page.locator("#status-rows")).to_be_hidden()
  expect(page.locator("#status-empty h2")).to_have_text("Install your first reef")
  expect(page.locator("#status-empty code")).to_have_text("$ nereus reef apply <reef>")
  expect(page.locator("#copy")).to_have_attribute("aria-label", "Copy the command")
  expect(page.locator("#see-reefs")).to_have_attribute("href", "https://docs.getnereus.dev/reference/reefs-and-nereids/")
  shot(page, f"home-phone-empty-{scheme}")


def test_the_copy_button_copies_the_command(portal_page):
  opened, expect = portal_page
  page = home(opened([], status=(200, EMPTY)))
  page.context.grant_permissions(["clipboard-read", "clipboard-write"])
  page.locator("#copy").click()
  expect(page.locator("#copy")).to_have_attribute("aria-label", "Copied")
  assert page.evaluate("navigator.clipboard.readText()") == "nereus reef apply <reef>"


def test_the_api_s_error_shows_with_a_retry(portal_page):
  opened, expect = portal_page
  page = home(opened([], status=DOWN))
  expect(page.locator("#summary-title")).to_have_text("The status did not load")
  expect(page.locator("#status-reason")).to_have_text("cannot read the cluster from the Kubernetes API")
  expect(page.locator("#status-rows")).to_be_hidden()
  shot(page, "home-phone-error-dark")
  page.stand.answers[0] = (200, STATUS)
  page.locator("#status-retry").click()
  expect(page.locator("#status-error")).to_be_hidden()
  expect(page.locator("#attention .nk-pane-row-name")).to_have_text(["flux"])


def test_the_home_screen_follows_the_language(portal_page):
  opened, expect = portal_page
  page = home(opened([], locale="pt-BR"))
  expect(page.locator("#summary-title")).to_have_text("1 precisa de atenção")
  expect(page.locator("#attention-title")).to_have_text("Precisa de atenção · 1")
  expect(page.locator("#search-text")).to_have_attribute("placeholder", "Filtrar Nereids")
  choose_language(page, "en")
  expect(page.locator("#summary-title")).to_have_text("1 needs attention")
  expect(page.locator("#search-text")).to_have_attribute("placeholder", "Filter Nereids")


def test_a_pull_from_the_top_reloads_the_status_and_the_browser_s_own_pull_is_off(portal_page):
  opened, expect = portal_page
  page = home(opened([], touch=True))
  assert page.evaluate("getComputedStyle(document.documentElement).overscrollBehaviorY") == "contain"
  asked = len(page.stand.asked)
  cdp = page.context.new_cdp_session(page)
  cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": 195, "y": 200}]})
  for y in range(220, 420, 20):
    cdp.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [{"x": 195, "y": y}]})
  expect(page.locator("#pull")).to_have_attribute("data-ready", "")
  cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
  expect(page.locator("#pull")).not_to_have_attribute("data-pulling", "")
  for _ in range(40):
    if len(page.stand.asked) > asked:
      break
    page.wait_for_timeout(50)
  assert len(page.stand.asked) == asked + 1
  # A short pull does not reload.
  cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": 195, "y": 200}]})
  cdp.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [{"x": 195, "y": 260}]})
  cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
  page.wait_for_timeout(300)
  assert len(page.stand.asked) == asked + 1


def test_the_status_reloads_every_30_seconds_while_visible(portal_page):
  opened, expect = portal_page
  page = home(opened([], clock=True))
  asked = len(page.stand.asked)
  page.clock.run_for(31000)
  for _ in range(40):
    if len(page.stand.asked) > asked:
      break
    page.wait_for_timeout(50)
  assert len(page.stand.asked) == asked + 1


@pytest.mark.parametrize("width", [340, 390])
@pytest.mark.parametrize("locale", ["pt-BR", "en-US"])
def test_nothing_on_the_home_screen_passes_the_phone_s_edge(portal_page, width, locale):
  opened, expect = portal_page
  page = home(opened([*PRESENTATIONS, USAGE], width=width, locale=locale))
  found = page.evaluate("""() => ({
    scroll: document.documentElement.scrollWidth > innerWidth,
    out: [...document.querySelectorAll('#status *, #app-bar *')].filter((e) => e.getBoundingClientRect().right > innerWidth + 0.5)
      .map((e) => e.id || e.className || e.tagName),
  })""")
  assert found == {"scroll": False, "out": []}


# Your profile (#2952), the page in place of the account sheet: the avatar opens it on a phone, the account at the menu's foot from
# 600 px. Cards in as many columns as fit: You, This session (with the CLI's sign-in command as a terminal), More.
@pytest.mark.parametrize("scheme", ["dark", "light"])
def test_on_a_phone_the_avatar_opens_the_profile_with_the_account(portal_page, scheme):
  opened, expect = portal_page
  page = home(opened([*PRESENTATIONS], scheme=scheme, person={**ANA, "administrator": True}))
  expect(page.locator(".lang")).to_be_hidden()
  expect(page.locator("#avatar-face")).to_have_text("AE")
  face = page.locator("#avatar-face").bounding_box()
  target = page.locator("#avatar").bounding_box()
  assert face["width"] == pytest.approx(32, abs=1) and target["width"] >= 48 and target["height"] >= 48
  expect(page.locator("#avatar")).to_have_accessible_name("AE Your profile")
  open_profile(page)
  assert at_hash(page) == "#/profile"
  expect(page.locator("#profile")).to_be_visible()
  expect(page.locator("#status")).to_be_hidden()
  expect(page.locator("#app-title")).to_have_text("Your profile")
  expect(page.locator("#reef-tabs [data-own]")).to_have_count(0)
  # The hub (#4373): the person, then a row per section. With no Reef placed there, the core's own.
  expect(page.locator("#profile-who .profile-name")).to_have_text("Ana Example")
  expect(page.locator("#profile-who .profile-email")).to_have_text(["ana@example.com", "Administrator · nereus-local"])
  expect(page.locator("#profile-rows .nk-pane-row-name")).to_have_text(["You", "Sign-in and security", "Access", "Devices and keys", "Preferences"])
  expect(page.locator('#profile [role="switch"]')).to_have_count(0)
  shot(page, f"profile-phone-{scheme}")
  section(page, "you")
  # #2045: the instance and the API's host, not the portal's.
  expect(page.locator("#profile-instance .nk-setting-label")).to_have_text("nereus-local")
  expect(page.locator("#profile-instance .nk-setting-line")).to_have_text("nereus.example.com")
  section(page, "access")
  expect(page.locator("#profile-role .nk-setting-label")).to_have_text("Administrator")
  expect(page.locator("#profile-chips .nk-chip")).to_have_text(["nereus-admins", "nereus-users"])
  section(page, "sign-in")
  expect(page.locator("#profile-via .nk-setting-label")).to_have_text("Signed in with Google")
  expect(page.locator("#profile-via .nk-setting-line")).to_have_text("auth.example.com")
  # The line that signs the CLI in, drawn as a terminal.
  assert page.locator("#profile-command").inner_text() == "# sign the CLI in to this instance\n$ nereus login https://nereus.example.com"
  expect(page.locator('#profile-signout [data-action="signout"]')).to_be_visible()


def test_the_profile_s_copy_button_copies_the_nereus_login_line(portal_page):
  """#2045: a person signed in on the portal signs the CLI in with the line the profile copies, as the terminal shows it (#3410)."""
  opened, expect = portal_page
  page = home(opened([]))
  page.context.grant_permissions(["clipboard-read", "clipboard-write"])
  open_profile(page)
  section(page, "sign-in")
  expect(page.locator("#profile-copy")).to_have_attribute("aria-label", "Copy the login command")
  page.locator("#profile-copy").click()
  expect(page.locator("#profile-copy")).to_have_attribute("aria-label", "Copied")
  assert page.evaluate("navigator.clipboard.readText()") == "# sign the CLI in to this instance\nnereus login https://nereus.example.com"


def test_a_long_address_wraps_inside_the_profile_s_terminal_on_a_phone(portal_page, monkeypatch):
  """#3410: the sign-in command is formatCommand's text; a long address wraps like any long word, inside the terminal."""
  monkeypatch.setitem(INSTALLATION, "url", "https://a-very-long-instance-name-for-the-nereus-platform.eu-west-1.clusters.example.com")
  opened, expect = portal_page
  page = home(opened([*PRESENTATIONS]))
  open_profile(page)
  section(page, "sign-in")
  expect(page.locator("#profile-command")).to_contain_text("nereus login https://a-very-long-instance-name")
  found = page.evaluate("""() => {
    const term = document.querySelector('#profile-term').getBoundingClientRect();
    const pre = document.querySelector('#profile-term pre');
    return { out: term.right > innerWidth + 0.5, sideways: pre.scrollWidth > pre.clientWidth + 1 };
  }""")
  assert found == {"out": False, "sideways": False}
  shot(page, "profile-phone-long-address")


def test_an_instance_with_no_address_hides_its_host_and_the_terminal(portal_page):
  """#2045: no Gateway, only port-forward: the Installation has no url, so the profile names the instance only."""
  opened, expect = portal_page
  bare = {**STATUS, "installation": {"name": "nereus", "alias": "nereus-local", "url": None}}
  page = home(opened([], locale="pt-BR", status=(200, bare)))
  open_profile(page)
  section(page, "you")
  expect(page.locator("#profile-instance .nk-setting-label")).to_have_text("nereus-local")
  expect(page.locator("#profile-instance .nk-setting-line")).to_have_count(0)
  section(page, "sign-in")
  expect(page.locator("#profile-via")).to_be_visible()
  expect(page.locator("#profile-term")).to_have_count(0)


def test_the_profile_speaks_portuguese(portal_page):
  opened, expect = portal_page
  page = home(opened([], locale="pt-BR"))
  expect(page.locator("#avatar")).to_have_accessible_name("AE Seu perfil")
  open_profile(page)
  expect(page.locator("#app-title")).to_have_text("Seu perfil")
  section(page, "sign-in")
  expect(page.locator("#profile-title")).to_have_text("Entrada e segurança")
  expect(page.locator("#profile-session .nk-card-title")).to_have_text("Esta sessão")
  expect(page.locator("#profile-command .term-c")).to_have_text("# entre com a CLI nesta instância")
  expect(page.locator("#profile-copy")).to_have_attribute("aria-label", "Copiar o comando de login")
  expect(page.locator('#profile [data-action="signout"]')).to_have_text("Sair")


@pytest.mark.parametrize("width", [700, 1280])
@pytest.mark.parametrize("scheme", ["dark", "light"])
def test_from_600_px_the_account_at_the_menu_s_foot_opens_the_profile(portal_page, width, scheme):
  opened, expect = portal_page
  page = home(opened([*PRESENTATIONS], width=width, height=800, scheme=scheme))
  open_profile(page)
  expect(page.locator("#menu-account")).to_have_attribute("aria-current", "true")
  expect(page.locator("#menu-settings")).not_to_have_attribute("aria-current", "page")
  if width >= 840:
    # The section beside the hub.
    hub, one = rect(page, "#profile-hub"), rect(page, "#profile-one")
    assert hub["y"] == pytest.approx(one["y"], abs=1) and hub["x"] + hub["width"] <= one["x"] + 1
    expect(page.locator("#profile-you")).to_be_visible()
  else:
    expect(page.locator("#profile-one")).to_be_hidden()
  shot(page, f"profile-wide-{width}-{scheme}")
  through_the_menu(page, "status")
  expect(page.locator("#profile")).to_be_hidden()
  expect(page.locator("#menu-account")).not_to_have_attribute("aria-current", "true")
  assert not at_hash(page).startswith("#/profile")


def test_without_nereus_admins_there_is_no_role_and_the_login_names_the_instance_s_issuer(portal_page):
  opened, expect = portal_page
  page = home(opened([], person=BRUNO))
  open_profile(page)
  expect(page.locator("#profile-who")).not_to_contain_text("Administrator")
  section(page, "access")
  # GET /v1/me did not say who administers: the screen says so, and guesses no role.
  expect(page.locator("#profile-role .nk-setting-label")).to_have_text("Your role could not be read")
  expect(page.locator("#profile-chips .nk-chip")).to_have_text(["nereus-users"])
  section(page, "sign-in")
  expect(page.locator("#profile-via .nk-setting-label")).to_have_text("The instance's login")


DISABLED_LINE = (
  "/v1/me: core/users/bruno is disabled, and a disabled User may do nothing. A platform administrator enables it again with:\n"
  "  nereus user enable bruno\n  Nothing was changed."
)
# GET /v1/me of a disabled User (#3333): open, with the refusal every other route answers.
DISABLED = {**BRUNO, "user": "bruno", "refusal": {"code": "UserDisabled", "message": DISABLED_LINE}}


def signing_out(page):
  """oidc-client-ts's stand-in with a sign-out that records its hint."""
  page.route("**/vendor/oidc-client-ts-3.5.0.min.js", lambda route: route.fulfill(content_type="text/javascript", body=OIDC.replace(
    "getUser() {", "signoutRedirect(args) { document.documentElement.dataset.signout = JSON.stringify(args); return new Promise(() => {}); }\n    getUser() {")))


# A call of the session refused UserDisabled (#3333): the User was disabled after the portal opened.
REFUSED = (403, {"error": {"code": "UserDisabled", "message": DISABLED_LINE}})


@pytest.mark.parametrize("when", ["at /v1/me", "mid-session"])
@pytest.mark.parametrize(("locale", "title"), [("en-US", "Your account is disabled"), ("pt-BR", "Sua conta está desativada")])
def test_a_disabled_user_reads_the_api_s_line_full_screen_and_can_sign_out(portal_page, locale, title, when):
  opened, expect = portal_page
  found = {"person": DISABLED} if when == "at /v1/me" else {"person": BRUNO, "status": REFUSED}
  page = opened([], locale=locale, before=signing_out, failed=True, **found)
  expect(page.locator("#failed h1")).to_have_text(title)
  expect(page.locator("#reason")).to_have_text(DISABLED_LINE)
  expect(page.locator("#tabs")).to_be_hidden()
  page.locator('#failed [data-action="signout"]').click()
  expect(page.locator("html")).to_have_attribute("data-signout", json.dumps({"id_token_hint": "id"}, separators=(",", ":")))


def test_the_language_switch_lives_in_settings_and_the_profile_follows_it(portal_page):
  """#2951: the language left the account sheet for Settings, Preferences since #4373; the profile's words follow it (#2952)."""
  opened, expect = portal_page
  page = home(opened([*PRESENTATIONS], locale="pt-BR"))
  open_profile(page)
  section(page, "sign-in")
  expect(page.locator("#profile [data-language]")).to_have_count(0)
  expect(page.locator('#profile [data-action="signout"]')).to_have_text("Sair")
  page.evaluate("location.hash = '#/profile/preferences/language'")
  expect(page.locator('#profile-cards [data-value="pt-BR"]')).to_have_attribute("aria-pressed", "true")
  page.locator('#profile-cards [data-value="en"]').click()
  expect(page.locator("#profile-title")).to_have_text("Preferences")
  page.evaluate("location.hash = '#/profile/sign-in'")
  expect(page.locator('#profile [data-action="signout"]')).to_have_text("Sign out")
  through_the_menu(page, "status")
  expect(page.locator("#summary-title")).to_have_text("1 needs attention")


def test_a_phone_reaches_the_preferences_from_the_profile(portal_page):
  """A phone with the bar at the bottom has no menu foot (the drawer has one, #3040): the hub's Preferences is its way there."""
  opened, expect = portal_page
  page = home(opened([*PRESENTATIONS]))
  open_profile(page)
  page.locator('#profile-rows [data-section="preferences"]').click()
  expect(page.locator("#profile-title")).to_have_text("Preferences")
  assert at_hash(page) == "#/profile/preferences"


@pytest.mark.parametrize("width", [340, 390])
@pytest.mark.parametrize("locale", ["pt-BR", "en-US"])
def test_nothing_in_the_profile_passes_the_phone_s_edge(portal_page, width, locale):
  opened, expect = portal_page
  page = home(opened([], width=width, locale=locale))
  open_profile(page)
  found = page.evaluate("""() => [...document.querySelectorAll('#profile *')]
    .filter((e) => e.offsetParent !== null && e.getBoundingClientRect().right > innerWidth + 0.5)
    .map((e) => e.id || e.className || e.tagName)""")
  assert found == []


# Each Nereid's signals (#744): GET /v1/status's rows with a Nereid carry signals (null without the metrics reef); the
# home shows them in a list or a grid, under filter chips, the view kept in the browser.
def wave(base, points=60):
  return [round(base * (1 + 0.5 * ((n * 7) % 11) / 11), 4) for n in range(points)]


def signals(rate, errors, p95):
  return {"rate": rate, "errorRatio": errors, "p95Seconds": p95, "saturation": 0.05, "stuckSeconds": 0.0, "series": {"rate": wave(rate or 0.01)}}


SIGNALLED = {
  "installation": INSTALLATION,
  "registry": None,
  "items": [
    {**CORE_ROW, "signals": signals(2.4, 0.0, 0.02)},
    {**row("presentations", "leagore"), "signals": signals(0.08, 0.0, 0.12)},
    {**row("release", "flux", "NotReady", "the HelmRelease podinfo failed: install retries exhausted"), "signals": signals(0.31, 0.12, 0.84)},
    {**row("secrets", "openbao"), "signals": signals(1.5, None, 1.25)},
    row("tenancy", "-", "Waiting", version="-"),
    {**row("usage", "reference-usage"), "signals": signals(None, 0.0, None)},
  ],
}
ERROR = {"dark": rgb("#f2b8b5"), "light": rgb("#b3261e")}
BLOCKED = "Object.defineProperty(window, 'localStorage', { get() { throw new DOMException('blocked', 'SecurityError'); } });"


def search(page, text):
  page.locator("#search-text").fill(text)


@pytest.mark.parametrize("scheme", ["dark", "light"])
def test_the_list_shows_each_nereid_s_red_numbers_in_its_line(portal_page, scheme):
  opened, expect = portal_page
  page = home(opened([], scheme=scheme, status=(200, SIGNALLED)))
  expect(page.locator('#status-chips [data-filter="all"]')).to_have_attribute("aria-pressed", "true")
  expect(page.locator("#status-list")).to_be_visible()
  expect(page.locator("#no-metrics")).to_be_hidden()
  # On the Split (#2947) a row's one line holds its reefs and its RED numbers: no sparkline fits beside them.
  release = page.locator("#attention .nk-pane-row").first
  expect(release.locator(".nk-pane-row-meta")).to_have_text("release · the HelmRelease podinfo failed: install retries exhausted · 0.31/s · 12% err · p95 840ms")
  expect(page.locator("#status .nk-spark")).to_have_count(0)
  # The reef waiting for a Nereid, listed under the rows (#2416), keeps its state and shows no numbers.
  tenancy = page.locator("#unserved .nk-pane-row").first
  expect(tenancy.locator(".nk-item-state")).to_have_text("Waiting")
  expect(tenancy.locator(".nk-pane-row-meta")).to_have_text("")
  shot(page, f"signals-list-phone-{scheme}")
  good = page.locator("#good .nk-pane-row-meta")
  # core's row (the Nereus API's, named core since #2437) is a Nereid with its own RED numbers (#2195); a failed query
  # nulls only its field: a dash, never 0.
  expect(good).to_have_text(["core · 2.40/s · 0% err · p95 20ms", "presentations · 4.8/min · 0% err · p95 120ms", "secrets · 1.50/s · – err · p95 1.3s", "usage · – · 0% err · p95 –"])


def test_the_chips_filter_the_rows_and_count_what_they_hold(portal_page):
  opened, expect = portal_page
  page = home(opened([], status=(200, SIGNALLED)))
  expect(page.locator("#status-chips .nk-chip-count")).to_have_text(["6", "2", "4"])
  page.locator('#status-chips [data-filter="attention"]').click()
  expect(page.locator('#status-chips [data-filter="attention"]')).to_have_attribute("aria-pressed", "true")
  expect(page.locator('#status-chips [data-filter="all"]')).to_have_attribute("aria-pressed", "false")
  expect(page.locator("#attention .nk-pane-row-name")).to_have_text(["flux"])
  expect(page.locator("#unserved .nk-pane-row-name")).to_have_text(["tenancy"])
  expect(page.locator("#good-title")).to_be_hidden()
  page.locator('#status-chips [data-filter="ready"]').click()
  expect(page.locator("#attention-title")).to_be_hidden()
  expect(page.locator("#unserved-title")).to_be_hidden()
  expect(page.locator("#good .nk-pane-row-name")).to_have_text(["core", "leagore", "openbao", "reference-usage"])
  expect(page.locator("#status-none")).to_be_hidden()


def test_the_filter_finds_a_nereid_by_its_reef_or_its_name_together_with_the_chips(portal_page):
  opened, expect = portal_page
  page = home(opened([], status=(200, SIGNALLED)))
  expect(page.locator("#search-text")).to_be_visible()
  # By the reef's name, case-insensitive; the chips count what it leaves.
  search(page, "REL")
  expect(page.locator("#attention .nk-pane-row-name")).to_have_text(["flux"])
  expect(page.locator("#good .nk-pane-row")).to_have_count(0)
  expect(page.locator("#status-chips .nk-chip-count")).to_have_text(["1", "1", "0"])
  # By the Nereid's name, the match underlined: openbao's reef is secrets.
  search(page, "bao")
  expect(page.locator("#good .nk-pane-row-name")).to_have_text(["openbao"])
  expect(page.locator("#good .nk-pane-row-name mark")).to_have_text(["bao"])
  expect(page.locator("#good-title")).to_have_text("All good · 1")
  expect(page.locator("#attention-title")).to_be_hidden()
  # Together with the chips.
  search(page, "")
  page.locator('#status-chips [data-filter="attention"]').click()
  search(page, "ten")
  expect(page.locator("#attention .nk-pane-row")).to_have_count(0)
  expect(page.locator("#unserved .nk-pane-row-name")).to_have_text(["tenancy"])
  expect(page.locator("#good .nk-pane-row")).to_have_count(0)


def test_the_filter_with_nothing_found_says_so_and_escape_empties_it(portal_page):
  opened, expect = portal_page
  page = home(opened([], locale="pt-BR", status=(200, SIGNALLED)))
  search(page, "nada")
  expect(page.locator("#status-none")).to_have_text("Nenhuma Nereid corresponde a “nada”.")
  page.locator("#search-text").press("Escape")
  expect(page.locator("#search-text")).to_have_value("")
  expect(page.locator("#status-none")).to_be_hidden()
  expect(page.locator("#attention .nk-pane-row-name")).to_have_text(["flux"])
  # The text is kept nowhere.
  search(page, "flux")
  assert page.evaluate("() => JSON.stringify(localStorage)").find("flux") < 0
  assert "flux" not in page.url


def test_without_the_metrics_reef_the_rows_keep_today_s_form_and_one_line_says_so(portal_page):
  opened, expect = portal_page
  page = home(opened([], locale="pt-BR"))
  expect(page.locator("#no-metrics")).to_have_text("sem métricas: instale o reef de métricas")
  expect(page.locator("#good .nk-pane-row-meta").first).to_have_text("core")
  expect(page.locator("#status-chips [data-filter] [data-text]")).to_have_text(["Todos", "Atenção", "Prontos"])
  expect(page.locator("#search-text")).to_have_attribute("placeholder", "Filtrar Nereids")
  choose_language(page, "en")
  expect(page.locator("#no-metrics")).to_have_text("no metrics: install the metrics reef")


@pytest.mark.parametrize("width", [340, 360, 390, 412])
@pytest.mark.parametrize("locale", ["pt-BR", "en-US"])
def test_neither_the_rows_nor_the_chips_pass_the_phone_s_edge(portal_page, width, locale):
  """docs/agent/decks.md, Screens on a phone: the list's head and rows measured in both languages at 340 to 412 px:
  nothing past the screen's edge, no horizontal scroll, no chip cut."""
  opened, expect = portal_page
  page = home(opened([], width=width, locale=locale, status=(200, SIGNALLED)))
  measure = """() => ({
    scroll: document.documentElement.scrollWidth > innerWidth,
    out: [...document.querySelectorAll('#status *')].filter((e) => e.offsetParent && e.getBoundingClientRect().right > innerWidth + 0.5)
      .map((e) => e.id || e.getAttribute('class') || e.tagName),
    cut: [...document.querySelectorAll('#status .nk-chip')].filter((e) => e.scrollWidth > e.clientWidth + 1).map((e) => e.textContent),
  })"""
  assert page.evaluate(measure) == {"scroll": False, "out": [], "cut": []}
  if width == 390 and locale == "en-US":
    shot(page, "signals-list-390-en")


# A Nereid's own screen (#2176, spec 0013's Detail): a row or a card with a Nereid opens it at
# #/nereids/<reef>/<nereid>/<range>, from GET /v1/status/<reef>/<nereid>?range=<range>.
def series(base, points=120, step=30, gap=None):
  start = 1_795_983_340
  return [[start + n * step, None if gap and gap[0] <= n < gap[1] else round(base * (1 + 0.4 * ((n * 7) % 11) / 11), 4)] for n in range(points)]


DETAIL = {
  "reef": "release", "nereid": "flux", "range": "1h", "step": 30, "at": "2026-11-24T20:29:00Z",
  "signals": {
    "rate": 0.26, "errorRatio": 0.15, "p95Seconds": 0.652, "saturation": 0.31,
    "series": {"rate": series(0.26), "errorRatio": series(0.15, gap=(40, 50)), "p95Seconds": series(0.65), "saturation": series(0.31)},
  },
  "pods": {
    "cpu": {"cores": 0.162, "requestCores": 0.1, "recommendedCores": 0.025, "limitCores": 0.5, "series": series(0.16)},
    "memory": {"bytes": 2.1e8, "requestBytes": 1.28e8, "recommendedBytes": 2.62e8, "limitBytes": 2.7e8, "series": series(2.0e8)},
    "ready": {"ready": 1, "desired": 2},
    "restarts24h": 3,
    "items": [
      {"pod": "nereus-flux-7d9f8c6b59-reference-qdmup", "node": "k3d-nereus-agent-0", "startedAt": "2026-11-24T20:18:00Z", "restarts": 3, "lastReason": "OOMKilled"},
      {"pod": "nereus-flux-7d9f8c6b59-x2k9p", "node": "k3d-nereus-agent-1", "startedAt": "2026-11-24T08:00:00.5Z", "restarts": 0, "lastReason": None},
    ],
  },
  "missing": {"queueDepth": "#1814"},
}
NULLS = {
  **DETAIL,
  "signals": {"rate": None, "errorRatio": 0.0, "p95Seconds": None, "saturation": None, "series": {"rate": None, "errorRatio": series(0.0), "p95Seconds": None, "saturation": None}},
  "pods": {"cpu": {"cores": 0.162, "requestCores": None, "limitCores": None, "series": series(0.16)}, "memory": None, "ready": None, "restarts24h": None, "items": []},
}
FLUX = {"release/flux": (200, DETAIL)}
ROUTE = "#/nereids/release/flux"


def detail(page):
  page.locator("#detail-body:not([hidden]), #detail-no-metrics:not([hidden]), #detail-error:not([hidden])").wait_for()
  return page


def at_hash(page):
  return page.evaluate("location.hash")


def ranges_asked(page):
  return [path.partition("range=")[2] for path in page.stand.detail_asked]


def wait_asked(page, done):
  """done(the detail paths asked so far) holds within 2 s. The screen draws the pressed range, the name and a skeleton
  before its request reaches the stand, so reading the list once after a click or a load is a race (#4207)."""
  for _ in range(40):
    if done(page.stand.detail_asked):
      return
    page.wait_for_timeout(50)
  assert done(page.stand.detail_asked), page.stand.detail_asked


def wait_range_asked(page, wanted):
  wait_asked(page, lambda asked: ranges_asked(page)[-1:] == [wanted])


@pytest.mark.parametrize("scheme", ["dark", "light"])
def test_a_row_with_a_nereid_opens_its_screen_and_back_returns_home(portal_page, scheme):
  opened, expect = portal_page
  page = home(opened([], scheme=scheme, status=(200, SIGNALLED), detail=FLUX))
  # A row with a Nereid is a link; a reef with no Nereid opens nothing.
  expect(page.locator("#attention .nk-pane-row").first).to_have_attribute("href", f"{ROUTE}/1h")
  assert page.locator("#unserved .nk-pane-row").evaluate("e => e.tagName") == "DIV"
  page.locator("#attention .nk-pane-row").first.click()
  detail(page)
  assert at_hash(page) == f"{ROUTE}/1h"
  # The Split's one pane (#2947): the Nereid in place of the list, inside the shell.
  expect(page.locator("#status-list")).to_be_hidden()
  expect(page.locator("#tabs")).to_be_visible()
  expect(page.locator("#detail-name")).to_have_text("flux")
  expect(page.locator("#detail-nereid")).to_have_text("release · Nereid flux")
  expect(page.locator("#detail-chip")).to_have_text("NotReady")
  expect(page.locator("#detail-chip")).to_have_attribute("data-tone", "warn")
  expect(page.locator("#detail-reason")).to_have_text("the HelmRelease podinfo failed: install retries exhausted")
  expect(page.locator('#nereid [data-range="1h"]')).to_have_attribute("aria-pressed", "true")
  cards = page.locator("#detail-plots .detail-card:nth-child(-n+4)")
  expect(cards.locator(".detail-label")).to_have_text(["Rate", "Errors", "Duration", "Saturation"])
  expect(cards.locator(".detail-value")).to_have_text(["0.26/s", "15%", "652ms", "31%"])
  assert cards.nth(1).locator(".detail-value").evaluate("e => getComputedStyle(e).color") == ERROR[scheme]
  expect(page.locator("#detail-plots .detail-card:nth-child(-n+4) .detail-chart")).to_have_count(4)
  # A chart takes the Nereid's state colour, as the home's sparklines; the errors' chart is red above zero.
  assert page.locator('#detail-plots [data-key="rate"] .chart-line').evaluate("e => getComputedStyle(e).stroke") == WARNING[scheme]
  assert page.locator('#detail-plots [data-key="cpu"] .chart-line').evaluate("e => getComputedStyle(e).stroke") == WARNING[scheme]
  assert page.locator('#detail-plots [data-key="errors"] .chart-line').evaluate("e => getComputedStyle(e).stroke") == ERROR[scheme]
  # A null in the series breaks the errors' line in two.
  assert page.locator('#detail-plots [data-key="errors"] .chart-line').get_attribute("d").count("M") == 2
  expect(page.locator("#detail-plots .detail-card:nth-child(n+5) .detail-value")).to_have_text(["162m", "200Mi"])
  # The request and the limit under each value, one line each (#2177).
  # The VPA's recommendation between the request and the limit (#2205).
  expect(page.locator("#detail-plots .detail-card:nth-child(n+5) .detail-note")).to_have_text([
    "request 100m", "recommended 25m", "limit 500m", "request 122Mi", "recommended 250Mi", "limit 257Mi",
  ])
  expect(page.locator("#detail-meters .meter-text")).to_have_text(["162m of 500m limit", "200Mi of 257Mi limit"])
  expect(page.locator("#detail-meters .meter").first).to_have_attribute("aria-valuenow", "32")
  assert page.locator("#detail-meters .meter").nth(1).get_attribute("data-level") == "warning"
  expect(page.locator("#detail-pod-facts dt")).to_have_text(["Restarts · 24h", "Ready", "Queue depth"])
  expect(page.locator("#detail-pod-facts dd")).to_have_text(["3", "1/2", "waits for #1814"])
  # Fewer ready than desired reads as bad.
  assert page.locator("#detail-pod-facts dd").nth(1).get_attribute("class") == "detail-bad"
  pods = page.locator("#detail-pods .pod")
  expect(pods.locator(".pod-name")).to_have_text(["nereus-flux-7d…ference-qdmup", "nereus-flux-7d9f8c6b59-x2k9p"])
  expect(pods.nth(0).locator(".pod-name")).to_have_attribute("title", "nereus-flux-7d9f8c6b59-reference-qdmup")
  expect(pods.nth(0).locator(".pod-meta")).to_contain_text("k3d-nereus-agent-0 · ")
  expect(pods.nth(0).locator(".pod-meta")).to_contain_text("3 restarts · OOMKilled")
  assert pods.nth(0).locator(".pod-reason").evaluate("e => getComputedStyle(e).color") == ERROR[scheme]
  expect(pods.nth(1).locator(".pod-meta")).to_contain_text("0 restarts")
  # Live and the time of the answer in the shell's status bar (#2944).
  expect(page.locator("#shell-live")).to_have_text("Live")
  expect(page.locator("#shell-updated")).to_have_text(re.compile(r"^updated \d\d?:\d\d"))
  assert ranges_asked(page) == ["1h"]
  shot(page, f"detail-phone-{scheme}", full=True)
  page.locator("#app-back").click()
  home(page)
  expect(page.locator("#status-list")).to_be_visible()
  expect(page.locator("#nereid")).to_be_hidden()
  assert at_hash(page) == "#/status"


# The Reefs a Nereid serves and the kinds it looks after in each (#2417): one closed group per Reef under the pods.
BUS_REEFS = ["messaging", "storage"]
BUS_STATUS = {**SIGNALLED, "items": [
  {**CORE_ROW, "signals": signals(2.4, 0.0, 0.02)},
  {**row("messaging", "bus"), "reefs": BUS_REEFS, "signals": signals(0.3, 0.0, 0.1)},
  {**row("storage", "bus"), "reefs": BUS_REEFS, "signals": signals(0.3, 0.0, 0.1)},
]}
BUS = {**DETAIL, "reef": "messaging", "nereid": "bus", "reefs": [
  {"name": "messaging", "kinds": [
    {"kind": "Queue", "plural": "queues", "group": "messaging.example.com", "count": 0},
    {"kind": "Topic", "plural": "topics", "group": "messaging.example.com", "count": 1234},
  ]},
  {"name": "storage", "kinds": [{"kind": "Bucket", "plural": "buckets", "group": "storage.example.com", "count": None}]},
]}


@pytest.mark.parametrize("locale, words", [
  ("en-US", {"title": "Reefs and kinds", "two": "2 kinds", "one": "1 kind", "count": "1,234"}),
  ("pt-BR", {"title": "Reefs e kinds", "two": "2 kinds", "one": "1 kind", "count": "1.234"}),
])
def test_a_nereid_of_several_reefs_lists_each_reef_s_kinds_closed_under_the_pods(portal_page, locale, words):
  opened, expect = portal_page
  page = opened([], locale=locale, status=(200, BUS_STATUS), detail={"messaging/bus": (200, BUS)})
  home(page)
  page.evaluate("location.hash = '#/nereids/messaging/bus/1h'")
  detail(page)
  section = page.locator("#detail-kinds")
  expect(section).to_be_visible()
  expect(section.locator(".nk-card-title")).to_have_text(words["title"])
  # Under the pods' section.
  assert section.bounding_box()["y"] > page.locator("#detail-pods").bounding_box()["y"]
  groups = section.locator(".kind-group")
  expect(groups.locator(".kind-reef")).to_have_text(BUS_REEFS)
  expect(groups.locator(".kind-summary .nk-supporting")).to_have_text([words["two"], words["one"]])
  # Closed by default: no kind shows until a group opens.
  expect(section.locator(".kind").first).to_be_hidden()
  assert groups.evaluate_all("all => all.map(e => e.open)") == [False, False]
  groups.nth(0).locator("summary").click()
  messaging = groups.nth(0).locator(".kind")
  expect(messaging.locator(".kind-name")).to_have_text(["Queue", "Topic"])
  expect(messaging.locator(".kind-resource")).to_have_text(["queues.messaging.example.com", "topics.messaging.example.com"])
  # Zero is a count; it reads 0.
  expect(messaging.locator(".kind-count")).to_have_text(["0", words["count"]])
  groups.nth(1).locator("summary").click()
  # A kind with no count shows no number, never zero.
  bucket = groups.nth(1).locator(".kind")
  expect(bucket.locator(".kind-name")).to_have_text("Bucket")
  expect(bucket.locator(".kind-count")).to_have_count(0)
  # Nothing passes the phone's edge.
  assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
  if locale == "en-US":
    shot(page, "detail-kinds-390-en", full=True)


def test_a_reef_whose_kinds_cannot_be_read_says_so(portal_page):
  opened, expect = portal_page
  answer = {**BUS, "reefs": [{"name": "messaging", "kinds": None}, {"name": "storage", "kinds": []}]}
  page = opened([], status=(200, BUS_STATUS), detail={"messaging/bus": (200, answer)})
  home(page)
  page.evaluate("location.hash = '#/nereids/messaging/bus/1h'")
  detail(page)
  expect(page.locator("#detail-kinds .kind-summary .nk-supporting")).to_have_text(["kinds not available", "no kind"])


def test_cores_two_cards_the_api_and_thetis_open_their_screens(portal_page):
  """#2195: core has two rows, the Nereus API's HTTP RED and thetis' reconcile RED, each a card that opens its screen;
  the API's screen has no queue depth to wait for."""
  opened, expect = portal_page
  core = {**SIGNALLED, "items": [{**CORE_ROW, "signals": signals(2.4, 0.0, 0.02)}, {**THETIS_ROW, "signals": signals(0.03, 0.0, 0.4)}, row("secrets", "openbao")]}
  api = {**DETAIL, "reef": "core", "nereid": "core", "missing": {}}
  thetis = {**DETAIL, "reef": "core", "nereid": "thetis"}
  page = home(opened([], status=(200, core), detail={"core/core": (200, api), "core/thetis": (200, thetis)}))
  rows = page.locator("#status-rows a.nk-pane-row")
  expect(rows).to_have_count(3)
  expect(rows.nth(0)).to_have_attribute("href", "#/nereids/core/core/1h")
  expect(rows.nth(1)).to_have_attribute("href", "#/nereids/core/thetis/1h")
  rows.nth(0).click()
  detail(page)
  expect(page.locator("#detail-name")).to_have_text("core")
  expect(page.locator("#detail-nereid")).to_have_text("core · Nereid core")
  expect(page.locator("#detail-plots .detail-card:nth-child(-n+4) .detail-value")).to_have_text(["0.26/s", "15%", "652ms", "31%"])
  # The API answers requests, not passes; its Ready state colours the charts green.
  expect(page.locator("#detail-plots .detail-card:nth-child(-n+4) .detail-hint")).to_have_text(["requests", "5xx of requests", "p95", "busy"])
  assert page.locator('#detail-plots [data-key="rate"] .chart-line').evaluate("e => getComputedStyle(e).stroke") == SUCCESS["dark"]
  expect(page.locator("#detail-pod-facts dt")).to_have_text(["Restarts · 24h", "Ready"])
  page.go_back()
  home(page)
  page.locator("#status-rows a.nk-pane-row").nth(1).click()
  expect(page.locator("#detail-name")).to_have_text("thetis")
  detail(page)
  expect(page.locator("#detail-nereid")).to_have_text("core · Nereid thetis")
  expect(page.locator("#detail-plots .detail-card:nth-child(-n+4) .detail-hint")).to_have_text(["passes", "of passes", "p95", "busy"])
  expect(page.locator("#detail-pod-facts dt")).to_have_text(["Restarts · 24h", "Ready", "Queue depth"])


def test_the_route_reopens_on_reload_and_the_range_switch_updates_it(portal_page):
  opened, expect = portal_page
  page = detail(opened([], status=(200, SIGNALLED), detail=FLUX, start=f"{ROUTE}/24h"))
  expect(page.locator('#nereid [data-range="24h"]')).to_have_attribute("aria-pressed", "true")
  page.locator('#nereid [data-range="7d"]').click()
  expect(page.locator('#nereid [data-range="7d"]')).to_have_attribute("aria-pressed", "true")
  expect(page.locator('#nereid [data-range="24h"]')).to_have_attribute("aria-pressed", "false")
  assert at_hash(page) == f"{ROUTE}/7d"
  wait_range_asked(page, "7d")
  assert ranges_asked(page) == ["24h", "7d"]
  page.reload()
  detail(page)
  expect(page.locator('#nereid [data-range="7d"]')).to_have_attribute("aria-pressed", "true")
  wait_asked(page, lambda asked: len(asked) == 3)
  assert ranges_asked(page) == ["24h", "7d", "7d"]
  # Opened by a link, not from the home: back puts the home in place of the screen.
  page.locator("#app-back").click()
  home(page)
  assert at_hash(page) == "#/status"
  # A hash of no Nereid opens nothing.
  page.evaluate("location.hash = '#/nereids/tenancy/-/1h'")
  page.wait_for_timeout(200)
  expect(page.locator("#status")).to_be_visible()


def test_without_the_metrics_reef_the_screen_says_so_in_one_line(portal_page):
  opened, expect = portal_page
  page = detail(opened([], locale="pt-BR", status=(200, SIGNALLED), detail={"release/flux": (200, {**DETAIL, "signals": None, "pods": None})}, start=f"{ROUTE}/1h"))
  expect(page.locator("#detail-no-metrics")).to_have_text("sem métricas: instale o reef de métricas")
  expect(page.locator("#detail-body")).to_be_hidden()
  expect(page.locator("#nereid [data-range]")).to_have_text(["5m", "1h", "24h", "7d"])
  expect(page.locator("#app-back")).to_have_attribute("aria-label", "Voltar")


def test_one_limit_keeps_the_bars_card(portal_page):
  # Only the memory has a limit: the card stays, with CPU's "no limit" next to memory's bar (#2225).
  opened, expect = portal_page
  pods = {**DETAIL["pods"], "cpu": {**DETAIL["pods"]["cpu"], "limitCores": None}}
  page = detail(opened([], status=(200, SIGNALLED), detail={"release/flux": (200, {**DETAIL, "pods": pods})}, start=f"{ROUTE}/1h"))
  expect(page.locator("#detail-meters")).to_be_visible()
  expect(page.locator("#detail-meters .meter-text")).to_have_text(["no limit", "200Mi of 257Mi limit"])
  expect(page.locator("#detail-meters .meter")).to_have_count(1)


def test_a_failed_field_says_no_data_never_zero(portal_page):
  opened, expect = portal_page
  page = detail(opened([], status=(200, SIGNALLED), detail={"release/flux": (200, NULLS)}, start=f"{ROUTE}/1h"))
  values = page.locator("#detail-plots .detail-card:nth-child(-n+4) .detail-value")
  expect(values).to_have_text(["no data", "0%", "no data", "no data"])
  expect(page.locator("#detail-plots .detail-card:nth-child(-n+4) .detail-chart")).to_have_count(1)
  assert values.nth(1).get_attribute("data-failing") is None
  expect(page.locator("#detail-plots .detail-card:nth-child(n+5) .detail-value")).to_have_text(["162m", "no data"])
  # With neither limit, the bars card is hidden: it would only repeat "no limit" (#2225).
  expect(page.locator("#detail-meters")).to_be_hidden()
  expect(page.locator("#detail-pod-facts dd").first).to_have_text("no data")
  # No request, no limit and no ready replicas each read as missing (#2177); a missing key with no text of its own
  # reads as words, never as raw camelCase.
  # While neither resource has a recommendation, how long the VPA recommender takes (#2205).
  soon = "recommended after ~24 h of metrics"
  expect(page.locator("#detail-plots .detail-card:nth-child(n+5) .detail-note")).to_have_text(["no request", soon, "no limit", "no request", soon, "no limit"])
  assert page.locator("#detail-plots .detail-card:nth-child(n+5) .detail-note").first.get_attribute("data-missing") == ""
  expect(page.locator("#detail-pod-facts dd").nth(1)).to_have_text("no data")
  expect(page.locator("#detail-pod-facts dt")).to_have_text(["Restarts · 24h", "Ready", "Queue depth"])
  expect(page.locator("#detail-pods")).to_have_text("no pod in this range")


def test_a_missing_key_with_no_text_reads_as_words(portal_page):
  opened, expect = portal_page
  stale = {**DETAIL, "missing": {"queueDepth": "#1814", "requestBytes": "#9999"}}
  page = detail(opened([], status=(200, SIGNALLED), detail={"release/flux": (200, stale)}, start=f"{ROUTE}/1h"))
  expect(page.locator("#detail-pod-facts dt")).to_have_text(["Restarts · 24h", "Ready", "Queue depth", "Request bytes"])


def test_a_nereid_not_installed_says_so_and_an_error_offers_a_retry(portal_page):
  opened, expect = portal_page
  page = detail(opened([], status=(200, SIGNALLED), start="#/nereids/release/argo/1h"))
  expect(page.locator("#detail-error-title")).to_have_text("this Nereid is not installed")
  expect(page.locator("#detail-retry")).to_be_hidden()
  page.stand.details["release/flux"] = DOWN
  page.evaluate(f"location.hash = '{ROUTE}/1h'")
  expect(page.locator("#detail-error-title")).to_have_text("The Nereid's numbers did not load")
  expect(page.locator("#detail-error-reason")).to_have_text("cannot read the cluster from the Kubernetes API")
  page.stand.details["release/flux"] = (200, DETAIL)
  page.locator("#detail-retry").click()
  expect(page.locator("#detail-body")).to_be_visible()
  expect(page.locator("#detail-error")).to_be_hidden()
  # A later read that fails never leaves Live in the status bar: the Nereid's, not the home's under it (#3510).
  expect(page.locator("#shell-live")).to_have_text("Live")
  page.stand.details["release/flux"] = DOWN
  page.locator('#nereid [data-range="24h"]').click()
  expect(page.locator("#detail-error")).to_be_visible()
  expect(page.locator("#shell-live")).to_have_text("Could not update")
  expect(page.locator("#shell-updated")).to_have_text(re.compile(r"^updated \d\d?:\d\d"))


def test_the_screen_asks_again_every_step_while_visible_and_stops_once_left(portal_page):
  opened, expect = portal_page
  page = home(opened([], clock=True, status=(200, SIGNALLED), detail=FLUX))
  page.locator("#attention .nk-pane-row").first.click()
  detail(page)
  wait_asked(page, lambda asked: len(asked) == 1)

  def asks(wanted, milliseconds):
    before = len(page.stand.detail_asked)
    page.clock.run_for(milliseconds)
    wait_asked(page, lambda asked: len(asked) - before >= wanted)
    page.wait_for_timeout(300)  # time for one too many to show
    assert len(page.stand.detail_asked) - before == wanted

  asks(1, 31000)
  page.locator('#nereid [data-range="24h"]').click()
  wait_range_asked(page, "24h")
  asks(0, 31000)
  asks(1, 270000)
  page.locator("#app-back").click()
  home(page)
  asks(0, 901000)


@pytest.mark.parametrize("width", [340, 360, 390, 412])
@pytest.mark.parametrize("locale", ["pt-BR", "en-US"])
def test_nothing_on_the_nereid_s_screen_passes_the_phone_s_edge(portal_page, width, locale):
  """docs/agent/decks.md, Screens on a phone: the screen measured in both languages at 340 to 412 px: nothing past the
  screen's edge, no horizontal scroll, no range or value cut, the four ranges on one row."""
  opened, expect = portal_page
  page = home(opened([], width=width, locale=locale, status=(200, SIGNALLED), detail=FLUX))
  page.locator("#attention .nk-pane-row").first.click()
  detail(page)
  measure = """() => ({
    scroll: document.documentElement.scrollWidth > innerWidth,
    out: [...document.querySelectorAll('#nereid *')].filter((e) => e.offsetParent && e.getBoundingClientRect().right > innerWidth + 0.5)
      .map((e) => e.id || e.getAttribute('class') || e.tagName),
    cut: [...document.querySelectorAll('#nereid [data-range], .detail-value, .detail-label, .detail-hint, .meter-text, #detail-pod-facts dd')]
      .filter((e) => e.scrollWidth > e.clientWidth + 1).map((e) => e.textContent),
    rows: new Set([...document.querySelectorAll('#nereid [data-range]')].map((e) => Math.round(e.getBoundingClientRect().top))).size,
  })"""
  assert page.evaluate(measure) == {"scroll": False, "out": [], "cut": [], "rows": 1}
  if width in (360, 412):
    name = f"detail-{width}-{'pt' if locale == 'pt-BR' else 'en'}"
    shot(page, name)
    shot(page, f"{name}-full", full=True)


# The desktop's charts (#1815, slice 1): from 1280 px the detail's cards draw Apache ECharts charts (the vendored simple
# build, loaded only there as a script of the portal's own origin), in a grid of three columns; a phone keeps the SVG.
ECHARTS = "/vendor/echarts-6.1.0.simple.min.js"
CARDS = ["rate", "errors", "duration", "saturation", "cpu", "memory"]


def poll(page, script, wanted, timeout_ms=5000):
  """Evaluates a script until it gives what is wanted, from Python: the portal's CSP refuses wait_for_function's string."""
  found = None
  for _ in range(timeout_ms // 50):
    found = page.evaluate(script)
    if found == wanted:
      return found
    page.wait_for_timeout(50)
  raise AssertionError(f"{script}: {found!r}, not {wanted!r}")


def option(page, key):
  """The ECharts option of a card's chart: its line's colour and its number of points."""
  return page.evaluate(f"""() => {{
    const chart = echarts.getInstanceByDom(document.querySelector('[data-key="{key}"] .detail-echart'));
    const series = chart.getOption().series[0];
    return {{ colour: series.lineStyle.color, points: series.data.length }};
  }}""")


def echarts_loaded(page):
  return page.evaluate(f"[...document.scripts].some((s) => s.src.includes('{ECHARTS}')) || typeof window.echarts !== 'undefined'")


@pytest.mark.parametrize("scheme", ["dark", "light"])
def test_a_desktop_draws_the_detail_s_charts_with_echarts_in_three_columns(portal_page, scheme):
  opened, expect = portal_page
  # Side by side the first Nereid needing attention is chosen already (#2947).
  page = home(opened([], width=1440, height=900, scheme=scheme, status=(200, SIGNALLED), detail=FLUX))
  detail(page)
  # Each card's chart is a canvas of ECharts, none an SVG chart.
  expect(page.locator(".detail-card .detail-echart canvas")).to_have_count(6)
  expect(page.locator(".detail-chart")).to_have_count(0)
  assert page.locator(".detail-card").evaluate_all("cards => cards.map((c) => c.dataset.key)") == CARDS
  # Three columns: rate, errors, duration on the first row; saturation, CPU, memory under them.
  boxes = [page.locator(f'.detail-card[data-key="{key}"]').bounding_box() for key in CARDS]
  assert len({round(box["y"]) for box in boxes[:3]}) == 1 and len({round(box["y"]) for box in boxes[3:]}) == 1
  assert boxes[3]["y"] > boxes[0]["y"]
  assert [round(box["x"]) for box in boxes[:3]] == [round(box["x"]) for box in boxes[3:]]
  # The Nereid's state colour, as the SVG charts; the errors' chart is red above zero.
  poll(page, f"""getComputedStyle(document.querySelector('[data-key="rate"]')).getPropertyValue('--chart').trim() !== ''""", True)
  for key in ("rate", "duration", "saturation", "cpu", "memory"):
    assert rgb(option(page, key)["colour"]) == WARNING[scheme], key
  assert rgb(option(page, "errors")["colour"]) == ERROR[scheme]
  assert option(page, "rate")["points"] == 120
  # The tooltip: the time and the value under the pointer, in the card's format.
  page.locator('[data-key="rate"] .detail-echart').hover()
  tip = page.locator('[data-key="rate"] .detail-tip')
  expect(tip).to_be_visible()
  expect(tip.locator(".detail-tip-value")).to_have_text(re.compile(r"^\d+(\.\d+)?/(s|min)$"))
  expect(tip.locator(".detail-tip-time")).to_have_text(re.compile(r"\d\d:\d\d"))
  page.mouse.move(5, 5)
  expect(tip).to_be_hidden()
  assert page.evaluate("window.__csp") == []
  shot(page, f"detail-1440-{scheme}")


def test_a_range_change_moves_the_desktop_charts_in_place(portal_page):
  opened, expect = portal_page
  page = detail(opened([], width=1440, height=900, status=(200, SIGNALLED), detail=FLUX, start=f"{ROUTE}/1h"))
  expect(page.locator('[data-key="rate"] canvas')).to_have_count(1)
  page.evaluate("""document.querySelector('[data-key="rate"] canvas').dataset.first = 'yes'""")
  # The next range answers 48 points: the same chart takes them (its update animates), never a new one.
  wider = {**DETAIL, "signals": {**DETAIL["signals"], "series": {key: series(0.3, points=48, step=1800) for key in DETAIL["signals"]["series"]}}}
  page.stand.details["release/flux"] = (200, wider)
  page.locator('#nereid [data-range="24h"]').click()
  poll(page, """echarts.getInstanceByDom(document.querySelector('[data-key="rate"] .detail-echart')).getOption().series[0].data.length""", 48)
  assert page.locator('[data-key="rate"] canvas').get_attribute("data-first") == "yes"
  assert ranges_asked(page) == ["1h", "24h"]


def test_across_1280_px_the_charts_change_kind_both_ways(portal_page):
  opened, expect = portal_page
  page = detail(opened([], width=1440, height=900, status=(200, SIGNALLED), detail=FLUX, start=f"{ROUTE}/1h"))
  expect(page.locator(".detail-echart canvas")).to_have_count(6)
  page.set_viewport_size({"width": 1024, "height": 900})
  expect(page.locator("#detail-plots .detail-card:nth-child(-n+4) .detail-chart")).to_have_count(4)
  expect(page.locator(".detail-echart")).to_have_count(0)
  page.set_viewport_size({"width": 1366, "height": 900})
  expect(page.locator(".detail-echart canvas")).to_have_count(6)
  expect(page.locator(".detail-chart")).to_have_count(0)


def test_a_phone_keeps_the_svg_charts_and_never_loads_echarts(portal_page):
  opened, expect = portal_page
  page = detail(opened([], width=412, height=915, status=(200, SIGNALLED), detail=FLUX, start=f"{ROUTE}/1h"))
  expect(page.locator("#detail-plots .detail-card:nth-child(-n+4) .detail-chart")).to_have_count(4)
  expect(page.locator("#detail-plots .detail-card:nth-child(n+5) .detail-chart")).to_have_count(2)
  expect(page.locator(".detail-echart, .detail-card canvas")).to_have_count(0)
  page.wait_for_timeout(300)
  assert not echarts_loaded(page)
  assert ECHARTS not in " ".join(page.stand.served)
  shot(page, "detail-412")


def test_without_echarts_a_desktop_keeps_the_svg_charts(portal_page):
  opened, expect = portal_page
  page = detail(opened([], width=1440, height=900, status=(200, SIGNALLED), detail=FLUX, start=f"{ROUTE}/1h", missing=[ECHARTS]))
  expect(page.locator("#detail-plots .detail-card:nth-child(-n+4) .detail-chart")).to_have_count(4)
  page.wait_for_timeout(500)
  expect(page.locator(".detail-echart")).to_have_count(0)
  expect(page.locator("#detail-plots .detail-card:nth-child(-n+4) .detail-chart")).to_have_count(4)
  assert ECHARTS in " ".join(page.stand.served)


# Status on the kit's Split (#2947, once #1815's desktop split): the list at the left and the chosen Nereid at the right
# from a window of 840 px; the URL names a chosen Nereid, and with none the first needing attention shows.
# test_portal_status_split_browser.py holds the frame's own behaviour.
OPENBAO = {**DETAIL, "reef": "secrets", "nereid": "openbao"}
BOTH = {**FLUX, "secrets/openbao": (200, OPENBAO)}
OPENBAO_ROUTE = "#/nereids/secrets/openbao"


def split(page, expect, nereid):
  """Side by side: the list and the Nereid, the navigation and the app bar kept."""
  detail(page)
  expect(page.locator("#status-list")).to_be_visible()
  expect(page.locator("#nereid")).to_be_visible()
  expect(page.locator("#tabs")).to_be_visible()
  expect(page.locator("#app-bar")).to_be_visible()
  expect(page.locator("#detail-name")).to_have_text(nereid)
  expect(page.locator("#app-back")).to_be_hidden()
  left, right = page.locator("#status-list").bounding_box(), page.locator("#nereid").bounding_box()
  assert left["width"] == pytest.approx(340, abs=1)
  assert right["x"] >= left["x"] + left["width"] - 1 and left["y"] == pytest.approx(right["y"], abs=1)
  return page


def marked(page):
  return page.locator('#status [aria-current="true"]').evaluate_all("links => links.map((a) => a.getAttribute('href'))")


@pytest.mark.parametrize("scheme", ["dark", "light"])
def test_a_desktop_home_is_a_list_detail_split_showing_the_first_nereid_needing_attention(portal_page, scheme):
  opened, expect = portal_page
  page = home(opened([], width=1440, height=900, scheme=scheme, status=(200, SIGNALLED), detail=BOTH))
  split(page, expect, "flux")
  # The first pick is not in the URL.
  assert at_hash(page) == "#/status"
  assert marked(page) == [f"{ROUTE}/1h"]
  # The charts in their three columns; Live and the time are the shell's status bar's (#2944), and the top bar's path
  # names the Nereid after the screen.
  expect(page.locator(".detail-card .detail-echart canvas")).to_have_count(6)
  boxes = [page.locator(f'.detail-card[data-key="{key}"]').bounding_box() for key in CARDS[:3]]
  assert len({round(box["y"] + box["height"] / 2) for box in boxes}) == 1
  expect(page.locator("#shell-live")).to_have_text("Live")
  expect(page.locator("#shell-updated")).to_have_text(re.compile(r"^updated \d\d?:\d\d"))
  expect(page.locator("#app-subtitle")).to_have_text("Status")
  expect(page.locator("#app-title")).to_have_text("flux")
  assert ranges_asked(page) == ["1h"]


def test_a_row_swaps_the_desktop_detail_names_it_in_the_url_and_back_returns(portal_page):
  opened, expect = portal_page
  page = home(opened([], width=1440, height=900, status=(200, SIGNALLED), detail=BOTH))
  split(page, expect, "flux")
  page.locator(f'#good a.nk-pane-row[href="{OPENBAO_ROUTE}/1h"]').click()
  split(page, expect, "openbao")
  assert at_hash(page) == f"{OPENBAO_ROUTE}/1h"
  assert marked(page) == [f"{OPENBAO_ROUTE}/1h"]
  wait_asked(page, lambda asked: asked[-1:] == ["/v1/status/secrets/openbao?range=1h"])
  page.locator(f'#attention a.nk-pane-row[href="{ROUTE}/1h"]').click()
  split(page, expect, "flux")
  assert at_hash(page) == f"{ROUTE}/1h"
  page.go_back()
  split(page, expect, "openbao")
  assert at_hash(page) == f"{OPENBAO_ROUTE}/1h"
  assert marked(page) == [f"{OPENBAO_ROUTE}/1h"]
  page.go_back()
  split(page, expect, "flux")
  assert at_hash(page) == "#/status"
  # A range change keeps the split and names the range.
  page.locator('#nereid [data-range="24h"]').click()
  split(page, expect, "flux")
  assert at_hash(page) == f"{ROUTE}/24h"


def test_a_shared_link_opens_the_desktop_split_with_its_nereid_selected(portal_page):
  opened, expect = portal_page
  page = opened([], width=1440, height=900, status=(200, SIGNALLED), detail=BOTH, start=f"{OPENBAO_ROUTE}/24h")
  split(home(page), expect, "openbao")
  expect(page.locator('#nereid [data-range="24h"]')).to_have_attribute("aria-pressed", "true")
  assert marked(page) == [f"{OPENBAO_ROUTE}/1h"]
  # The detail asks for its own Nereid only, never the first pick too.
  wait_asked(page, bool)
  assert {path.split("?")[0] for path in page.stand.detail_asked} == {"/v1/status/secrets/openbao"}


def test_across_840_px_the_split_turns_into_one_pane_and_back(portal_page):
  opened, expect = portal_page
  page = opened([], width=1440, height=900, status=(200, SIGNALLED), detail=BOTH, start=f"{OPENBAO_ROUTE}/1h")
  split(home(page), expect, "openbao")
  # A chosen Nereid: its pane alone under 840 px, with the shell's back arrow; the split again above.
  page.set_viewport_size({"width": 700, "height": 900})
  expect(page.locator("#status-list")).to_be_hidden()
  expect(page.locator("#tabs")).to_be_visible()
  expect(page.locator("#app-back")).to_be_visible()
  expect(page.locator("#detail-name")).to_have_text("openbao")
  page.set_viewport_size({"width": 1440, "height": 900})
  split(page, expect, "openbao")
  # The first pick (no route): the list alone under 840 px.
  page.evaluate("history.replaceState(null, '', '#/status'); dispatchEvent(new HashChangeEvent('hashchange'))")
  split(page, expect, "flux")
  page.set_viewport_size({"width": 412, "height": 915})
  expect(page.locator("#status-list")).to_be_visible()
  expect(page.locator("#nereid")).to_be_hidden()
  assert at_hash(page) == "#/status"


def test_a_phone_s_home_asks_for_no_nereid_until_a_row_is_tapped(portal_page):
  opened, expect = portal_page
  page = home(opened([], width=412, height=915, status=(200, SIGNALLED), detail=BOTH))
  page.wait_for_timeout(300)
  expect(page.locator("#nereid")).to_be_hidden()
  assert page.stand.detail_asked == []
  assert marked(page) == []
  if os.environ.get("NEREUS_SHOTS"):
    page.screenshot(path=str(pathlib.Path(os.environ["NEREUS_SHOTS"]) / "home-412.png"))
  page.locator(f'#good a.nk-pane-row[href="{OPENBAO_ROUTE}/1h"]').click()
  detail(page)
  expect(page.locator("#status-list")).to_be_hidden()
  expect(page.locator("#tabs")).to_be_visible()
  expect(page.locator("#app-back")).to_be_visible()
  page.locator("#app-back").click()
  home(page)
  expect(page.locator("#nereid")).to_be_hidden()
  assert at_hash(page) == "#/status"


# The Environments (#2304, spec 0014): a destination once the API answers for the environment reef, on the kit's Split
# frame since #2945: the list, problems first, with the filter and the chips; one Environment with its facts, its health's
# tiles and its Workloads in a table (test_portal_split_browser.py holds the frame's own behaviour).
def environment(name, phase="Ready", owner=("Project", "shop"), **status):
  conditions = [] if phase == "Ready" else [{"type": "Ready", "status": "False", "reason": "Provisioning", "message": status.pop("message", "")}]
  return {"metadata": {"name": name}, "spec": {"owner": {"kind": owner[0], "name": owner[1]}},
          "status": {"phase": phase, "nereid": "vcluster", "conditions": conditions, **status}}


def workload(env, name, phase="Ready", message="", version="1.0.0"):
  return {"environment": env, "name": name, "phase": phase, "attention": phase != "Ready", "reason": "", "message": message,
          "version": version, "namespace": env, "target": env, "owner": {"kind": "Project", "name": "shop"}}


# Read at import, so a margin of hours: a suite that runs past it saw "47h" (remaining() shows whole days from 48 h on).
IN_TWO_DAYS = (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(days=2, hours=12)).strftime("%Y-%m-%dT%H:%M:%SZ")
ENVIRONMENTS = {
  "/v1/environment/environments": (200, {"items": [
    environment("shop-dev"), environment("pr-2291", "Progressing", expiresAt=IN_TWO_DAYS, message="the vcluster starts"),
    environment("staging"), environment("billing-dev", owner=("Organization", "acme")),
  ]}),
  "/v1/environment/workloads": (200, {"items": [
    workload("shop-dev", "checkout", "Failed", "CrashLoopBackOff: 1 of 2 pods ready", "1.4.2"),
    workload("pr-2291", "storefront", "Progressing", "1 of 2 pods ready"),
    workload("shop-dev", "storefront", version="2.0.1"), workload("shop-dev", "cart"), workload("shop-dev", "search-api"),
    workload("staging", "storefront"),
  ]}),
  # The person's tree holds what they serve, so a row says its NAME (#3586).
  "/v1/tenancy/projects": (200, {"items": [{"metadata": {"name": each}, "spec": {"name": each}} for each in ("shop", "gates-trial")]}),
}


def expired_and_rejected(count=0):
  """The ENVIRONMENTS plus two expired ones, a rejected one and, with count, that many more live ones."""
  gone = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=3, minutes=5)).strftime("%Y-%m-%dT%H:%M:%SZ")
  items = ENVIRONMENTS["/v1/environment/environments"][1]["items"] + [
    environment("demo", "Expired", expiresAt=gone), environment("trial-ana", expiresAt=gone, owner=("Project", "gates-trial")),
    environment("denied", "Rejected"), *[environment(f"extra-{n}") for n in range(count)],
  ]
  return {**ENVIRONMENTS, "/v1/environment/environments": (200, {"items": items})}


def environments(page):
  through_the_menu(page, "environments")
  page.locator("#env-rows:not([hidden])").wait_for()
  return page


LAPTOP = "M20 18c1.1 0 1.99-.9 1.99-2L22 6"


def test_an_environment_draws_its_nereid_s_icon_so_k3d_and_vcluster_look_different(portal_page):
  """#3160: a row's tile, and the open Environment's, draw the icon its Nereid's image label names, as GET /v1/status gives
  it; one whose Nereid is unknown keeps workspaces."""
  opened, expect = portal_page
  status = {**STATUS, "items": [*STATUS["items"], {**row("environment", "k3d"), "icon": "laptop"}, {**row("environment", "vcluster"), "icon": "workspaces"}]}
  local = {**environment("shop-dev"), "status": {**environment("shop-dev")["status"], "nereid": "k3d"}}
  unknown = {**environment("billing-dev"), "status": {**environment("billing-dev")["status"], "nereid": ""}}
  api = {**ENVIRONMENTS, "/v1/environment/environments": (200, {"items": [local, environment("staging"), unknown]})}
  page = environments(home(opened([], width=1440, height=900, status=(200, status), api=api)))
  page.locator("#env-rows .nk-pane-row").first.wait_for()

  def drawn(name):
    return page.locator("#env-rows a.nk-pane-row", has_text=name).locator(".nk-pane-row-tile path").get_attribute("d")

  expect(page.locator("#env-rows a.nk-pane-row", has_text="shop-dev")).to_be_visible()
  assert drawn("shop-dev").startswith(LAPTOP)
  assert not drawn("staging").startswith(LAPTOP)
  assert drawn("billing-dev") == drawn("staging")
  # The item's tile follows the Environment open (the first pick is open at this width: open another, then shop-dev).
  page.locator("#env-rows a.nk-pane-row", has_text="staging").click()
  expect(page.locator("#env-name")).to_have_text("staging")
  assert not page.locator("#env-icon path").get_attribute("d").startswith(LAPTOP)
  page.locator("#env-rows a.nk-pane-row", has_text="shop-dev").click()
  expect(page.locator("#env-name")).to_have_text("shop-dev")
  assert page.locator("#env-icon path").get_attribute("d").startswith(LAPTOP)


def test_without_the_environment_reef_there_is_no_environments_destination(portal_page):
  opened, expect = portal_page
  page = home(opened([]))
  expect(page.locator('#tabs [data-tab="environments"]')).to_be_hidden()


@pytest.mark.parametrize("scheme", ["dark", "light"])
def test_the_environments_list_shows_problems_first_and_finds_one_by_name(portal_page, scheme):
  """#2945 (the Split frame; the Nereids skeleton of #2874 before it): the screen's name in the top bar, the summary in one
  line with the refresh, the filter field always there, the chips with counts (Live, Attention, Ready, Expired), two groups,
  each row with its state and one line."""
  opened, expect = portal_page
  page = environments(home(opened([], width=360, scheme=scheme, api=desktop_api(ENVIRONMENTS))))
  expect(page.locator("#app-title")).to_have_text("Environments")
  expect(page.locator("#app-subtitle")).to_be_hidden()
  expect(page.locator("#env-summary")).to_have_class(re.compile(r"\bnk-pane-summary\b"))
  expect(page.locator("#env-summary-title")).to_have_text("2 need attention")
  expect(page.locator("#env-summary-line")).to_have_text("2 ready")
  expect(page.locator(f'{ENV_LINE} .nk-icon-action[data-act="refresh"]')).to_be_visible()
  expect(page.locator("#env-refresh")).to_have_count(0)
  # The four number tiles and the Live / Manual switch on top are gone; so are the summary's card and its count chips.
  expect(page.locator("#env-counts, #env-mode, #env-up, #env-deleting, #env-table, #env-count-chips, #env-summary-checked")).to_have_count(0)
  expect(page.locator("#env-list .nk-pane-head .nk-chips")).to_be_visible()
  expect(page.locator("#env-chips [data-filter]")).to_have_count(4)
  # The first chip counts the live Environments, the expired apart under Expired, so it is named Live, never All (#3254).
  expect(page.locator('#env-chips [data-filter="all"]')).to_contain_text("Live")
  expect(page.locator('#env-chips [data-filter="attention"]')).to_contain_text("Attention")
  expect(page.locator('#env-chips [data-filter="ready"]')).to_contain_text("Ready")
  expect(page.locator('#env-chips [data-filter="expired"]')).to_contain_text("Expired")
  expect(page.locator("#env-chips [data-filter] .nk-chip-count")).to_have_text(["4", "2", "2", "0"])
  expect(page.locator('#env-chips [data-filter="all"]')).to_have_attribute("aria-pressed", "true")
  expect(page.locator("#env-attention-title")).to_have_text("Attention · 2")
  expect(page.locator("#env-good-title")).to_have_text("Ready · 2")
  expect(page.locator("#env-attention-title")).to_have_class(re.compile(r"nk-group-title"))
  expect(page.locator("#env-attention .nk-pane-row")).to_have_count(2)
  expect(page.locator("#env-attention .nk-pane-row-name")).to_have_text(["pr-2291", "shop-dev"])
  # One line a row (#3586): what it serves and when it expires; the Workloads and the health are the detail's.
  expect(page.locator("#env-attention .nk-pane-row-meta")).to_have_text(
    ["project/shop · expires in 2d", "project/shop · never expires"])
  # Going up is Attention, never Failing: only the one with a Workload failing says Failing.
  expect(page.locator("#env-attention .nk-state-chip")).to_have_text(["Going up", "Failing"])
  expect(page.locator("#env-good .nk-pane-row-name")).to_have_text(["billing-dev", "staging"])
  expect(page.locator("#env-good .nk-pane-row-meta")).to_have_text(["organization/acme · never expires", "project/shop · never expires"])
  expect(page.locator("#env-good .nk-state-chip")).to_have_text(["Ready", "Ready"])
  expect(page.locator("#env-rows .nk-spark")).to_have_count(0)
  expect(page.locator("#env-fold")).to_have_count(0)
  expect(page.locator("#env-list .nk-icon-button, #env-list .nk-search")).to_have_count(0)
  # The time of the last read is on the line over the list (#3511); the status bar's chip (#2944) switches Live and Manual.
  expect(page.locator("#shell-live")).to_have_text("Live")
  expect(page.locator(f"{ENV_LINE} .nk-refresh-text")).to_have_text(re.compile(r"^Live, every 30 s · updated \d\d:\d\d"))
  expect(page.locator("#env-live")).to_be_hidden()
  shot(page, f"environments-list-{scheme}")
  # The filter field is always there: no button opens it.
  expect(page.locator("#env-find")).to_be_visible()
  expect(page.locator("#env-find")).to_have_attribute("placeholder", "Filter environments")
  page.locator("#env-find").fill("DEV")
  expect(page.locator("#env-rows .nk-pane-row-name")).to_have_text(["shop-dev", "billing-dev"])
  expect(page.locator("#env-chips [data-filter] .nk-chip-count")).to_have_text(["2", "1", "1", "0"])
  expect(page.locator("#env-attention-title")).to_have_text("Attention · 1")
  expect(page.locator("#env-good-title")).to_have_text("Ready · 1")
  shot(page, f"environments-search-{scheme}")
  page.locator("#env-find").fill("nothing-like-it")
  expect(page.locator("#env-none")).to_have_text("No environments match.")
  expect(page.locator("#env-rows .nk-pane-row")).to_have_count(0)
  page.locator("#env-find").fill("DEV")
  # The text lives in the screen only: the home again empties it.
  through_the_menu(page, "status")
  environments(page)
  expect(page.locator("#env-find")).to_have_value("")
  expect(page.locator("#env-rows .nk-pane-row-name")).to_have_text(["pr-2291", "shop-dev", "billing-dev", "staging"])


def test_with_every_environment_ready_the_summary_says_all_good_and_has_no_attention_group(portal_page):
  opened, expect = portal_page
  items = [each for each in ENVIRONMENTS["/v1/environment/environments"][1]["items"] if each["metadata"]["name"] in ("staging", "billing-dev")]
  page = environments(home(opened([], width=360, api={**ENVIRONMENTS, "/v1/environment/environments": (200, {"items": items})})))
  expect(page.locator("#env-summary-title")).to_have_text("All good")
  expect(page.locator("#env-summary-line")).to_have_text("2 ready")
  expect(page.locator("#env-chips [data-filter] .nk-chip-count")).to_have_text(["2", "0", "2", "0"])
  expect(page.locator("#env-attention-title")).to_be_hidden()
  expect(page.locator("#env-good-title")).to_have_text("Ready · 2")


@pytest.mark.parametrize("phase", ["Progressing", "Provisioning"])
def test_an_environment_coming_up_counts_as_attention_never_as_failing(portal_page, phase):
  """#2874: Provisioning and Progressing are Going up, in the Attention group and its count; nothing is Failing."""
  opened, expect = portal_page
  items = [environment("staging"), environment("pr-9", phase, message="the vcluster starts")]
  page = environments(home(opened([], width=360, api={**ENVIRONMENTS, "/v1/environment/environments": (200, {"items": items}), "/v1/environment/workloads": (200, {"items": []})})))
  expect(page.locator("#env-summary-title")).to_have_text("1 needs attention")
  expect(page.locator("#env-chips [data-filter] .nk-chip-count")).to_have_text(["2", "1", "1", "0"])
  expect(page.locator("#env-attention-title")).to_have_text("Attention · 1")
  expect(page.locator("#env-attention .nk-pane-row-name")).to_have_text(["pr-9"])
  expect(page.locator("#env-attention .nk-state-chip")).to_have_text(["Going up"])
  expect(page.locator("#env-rows").get_by_text("Failing", exact=True)).to_have_count(0)
  page.locator('#env-chips [data-filter="attention"]').click()
  expect(page.locator("#env-rows .nk-pane-row-name")).to_have_text(["pr-9"])


@pytest.mark.parametrize("scheme", ["dark", "light"])
def test_one_environment_shows_its_workloads_in_a_table_the_ones_that_need_attention_first(portal_page, scheme):
  """#2945: one Environment is the Split's item: its header with the name, the state and the owner, and its Workloads in a
  table inside a card (a list or a grid with a search and a toggle before it, #2304). On a phone the shell's back arrow
  returns to the list."""
  opened, expect = portal_page
  page = environments(home(opened([], width=360, scheme=scheme, api=ENVIRONMENTS)))
  page.locator("#env-attention a.nk-pane-row", has_text="shop-dev").click()
  expect(page).to_have_url(re.compile(r"#/environments/shop-dev$"))
  expect(page.locator("#env-one .nk-item-head #env-name")).to_have_text("shop-dev")
  expect(page.locator("#env-owner")).to_have_text("project/shop")
  expect(page.locator("#env-facts dd").nth(1)).to_have_text("vcluster")
  expect(page.locator("#env-one .nk-item-head .nk-state-chip")).to_be_visible()
  expect(page.locator("#wl-title")).to_have_text("Workloads · 4")
  expect(page.locator("#wl-table tbody tr td:first-child a")).to_have_text(["checkout", "storefront", "cart", "search-api"])
  first = page.locator("#wl-table tbody tr").first
  expect(first.locator("td").nth(1)).to_have_text("1.4.2")
  expect(first.locator("td").nth(2)).to_contain_text("CrashLoopBackOff: 1 of 2 pods ready")
  shot(page, f"environment-workloads-{scheme}")
  # The list or grid, its toggle and its search are gone with the table; the home keeps its own view.
  expect(page.locator("#wl-view-toggle, #wl-grid, #wl-toolbar, #env-one .nk-search")).to_have_count(0)
  assert page.evaluate("localStorage.getItem('nereus.view.workloads')") is None
  assert page.evaluate("localStorage.getItem('nereus.view')") is None
  # The NDS's link over the title (#3514, #3586) says the list the arrow returns to.
  expect(page.locator("#env-back")).to_have_text("‹ All Environments")
  page.locator("#app-back").click()
  expect(page).to_have_url(re.compile(r"#/environments$"))
  expect(page.locator("#env-list")).to_be_visible()


def test_an_environment_in_progress_says_why_and_when_it_expires_and_one_unknown_says_so(portal_page):
  opened, expect = portal_page
  page = environments(home(opened([], api=ENVIRONMENTS)))
  page.locator("#env-attention a.nk-pane-row", has_text="pr-2291").click()
  expect(page.locator("#env-reason")).to_have_text("the vcluster starts")
  expect(page.locator("#env-expiry")).to_have_text("Expires in 2d, with its workloads")
  page.evaluate("location.hash = '#/environments/nobody'")
  expect(page.locator("#env-missing")).to_have_text("Environment nobody is not among the ones you see.")
  expect(page.locator("#wl-rows")).to_be_hidden()


def test_an_environment_with_nothing_delivered_says_so(portal_page):
  opened, expect = portal_page
  page = environments(home(opened([], locale="pt-BR", api=ENVIRONMENTS)))
  page.locator("#env-good a.nk-pane-row", has_text="billing-dev").click()
  expect(page.locator("#wl-title")).to_have_text("Workloads · 0")


@pytest.mark.parametrize("width", [340, 360, 390, 412])
@pytest.mark.parametrize("locale", ["pt-BR", "en-US"])
def test_nothing_on_the_environments_passes_the_phone_s_edge(portal_page, width, locale):
  opened, expect = portal_page
  # shop-dev has its health and an expiry: the longest line, what it serves and the time (#3586).
  timed = [{**each, "status": {**each["status"], "expiresAt": IN_TWO_DAYS}} if each["metadata"]["name"] == "shop-dev" else each
           for each in ENVIRONMENTS["/v1/environment/environments"][1]["items"]]
  api = desktop_api({**ENVIRONMENTS, "/v1/environment/environments": (200, {"items": timed})})
  page = environments(home(opened([], width=width, locale=locale, api=api)))
  expires = "expires in 2d" if locale == "en-US" else "expira em 2d"
  expect(page.locator("#env-attention .nk-swipe", has_text="shop-dev").locator(".nk-pane-row-meta")).to_have_text(f"project/shop · {expires}")
  # Since #2945 a row says itself in one line, cut with an ellipsis when it does not fit (the whole of it in its title),
  # as the summary's line is: they are not in the list of what is never cut. The Workloads' table scrolls inside its card.
  edge = """() => ({
    scroll: document.documentElement.scrollWidth > innerWidth,
    out: [...document.querySelectorAll('#environments *, #app-bar *')].filter((e) => !e.closest('[hidden], .nk-table-scroll, .env-wall') && e.getBoundingClientRect().right > innerWidth + 0.5)
      .map((e) => e.id || e.className || e.tagName),
    cut: [...document.querySelectorAll('#environments .nk-chip, #environments .nk-item-state, #environments .nk-state-chip, #environments .nk-pane-summary b, #environments .nk-pane-foot *, #environments .nk-facts dd, #environments .nk-tile-value, #app-title')]
      .filter((e) => !e.closest('[hidden]') && e.scrollWidth > e.clientWidth + 1).map((e) => e.className + ':' + e.textContent),
  })"""
  assert page.evaluate(edge) == {"scroll": False, "out": [], "cut": []}
  expect(page.locator("#env-attention .nk-swipe", has_text="shop-dev").locator(".nk-pane-row-meta")).to_have_attribute("title", f"project/shop · {expires}")
  page.locator("#env-attention a.nk-pane-row", has_text="shop-dev").click()
  expect(page.locator("#env-one")).to_be_visible()
  expect(page.locator("#env-facts dd").nth(2)).to_have_text("1.36.2")
  assert page.evaluate(edge) == {"scroll": False, "out": [], "cut": []}
  shot(page, f"environment-{width}-{locale}")


def test_expired_environments_are_behind_the_expired_chip_and_a_rejected_one_is_no_row(portal_page):
  """#2945: the Expired chip holds the expired ones ("Show 2 expired", a fold at the end of the list, before it, #2709), as
  Expired with how long ago, never expires in 0m; the summary and the other chips count only the live ones; the rejected
  one never shows."""
  opened, expect = portal_page
  page = environments(home(opened([], api=expired_and_rejected())))
  expect(page.locator("#env-summary-title")).to_have_text("2 need attention")
  expect(page.locator(ENV_LINE)).to_be_visible()
  expect(page.locator("#env-rows .nk-pane-row-name")).to_have_text(["pr-2291", "shop-dev", "billing-dev", "staging"])
  expect(page.locator("#env-chips [data-filter] .nk-chip-count")).to_have_text(["4", "2", "2", "2"])
  expect(page.locator("#env-fold")).to_have_count(0)
  expect(page.locator("#env-expired")).to_be_hidden()
  page.locator('#env-chips [data-filter="expired"]').click()
  expect(page.locator('#env-chips [data-filter="expired"]')).to_have_attribute("aria-pressed", "true")
  expect(page.locator("#env-expired-title")).to_have_text("Expired · 2")
  expect(page.locator("#env-rows .nk-pane-row-name")).to_have_text(["demo", "trial-ana"])
  expect(page.locator("#env-expired .nk-state-chip")).to_have_text(["Expired", "Expired"])
  expect(page.locator("#env-expired .nk-pane-row[data-dim]")).to_have_count(2)
  expect(page.locator("#env-expired .nk-pane-row-meta").nth(0)).to_have_text("project/shop · ended 3h ago")
  expect(page.locator("#env-expired .nk-pane-row-meta").nth(1)).to_have_text("project/gates-trial · ended 3h ago")
  expect(page.locator("#env-rows .nk-pane-row-name", has_text="denied")).to_have_count(0)
  page.locator('#env-chips [data-filter="all"]').click()
  expect(page.locator("#env-expired")).to_be_hidden()
  expect(page.locator("#env-rows .nk-pane-row-name")).to_have_text(["pr-2291", "shop-dev", "billing-dev", "staging"])


def deleting_too():
  """The ENVIRONMENTS plus one its Nereid is deleting: the object stays, with its deletionTimestamp, until the cluster is
  gone (#2737)."""
  going = environment("old-pr")
  going["metadata"]["deletionTimestamp"] = "2026-12-05T20:00:00Z"
  items = ENVIRONMENTS["/v1/environment/environments"][1]["items"] + [going]
  return {**ENVIRONMENTS, "/v1/environment/environments": (200, {"items": items})}


def test_the_chips_filter_the_list_and_all_shows_every_row_again(portal_page):
  """#2874: All, Attention and Ready are chips with counts (going up, deleting and failing are all Attention); a tap leaves
  only those rows, in their group; All shows every row again."""
  opened, expect = portal_page
  page = environments(home(opened([], width=360, api=deleting_too())))
  chips = page.locator("#env-chips [data-filter]")
  expect(page.locator("#env-chips [data-filter] .nk-chip-count")).to_have_text(["5", "3", "2", "0"])
  expect(page.locator('#env-chips [data-filter="all"]')).to_have_attribute("aria-pressed", "true")
  expect(page.locator("#env-rows .nk-pane-row-name")).to_have_text(["old-pr", "pr-2291", "shop-dev", "billing-dev", "staging"])
  expect(page.locator("#env-attention-title")).to_have_text("Attention · 3")
  expect(page.locator("#env-good-title")).to_have_text("Ready · 2")
  expect(page.locator("#env-attention .nk-state-chip")).to_have_text(["Deleting", "Going up", "Failing"])
  page.locator('#env-chips [data-filter="attention"]').click()
  expect(page.locator('#env-chips [data-filter="attention"]')).to_have_attribute("aria-pressed", "true")
  expect(page.locator('#env-chips [data-filter="all"]')).to_have_attribute("aria-pressed", "false")
  expect(page.locator("#env-rows .nk-pane-row-name")).to_have_text(["old-pr", "pr-2291", "shop-dev"])
  expect(page.locator("#env-good-title")).to_be_hidden()
  page.locator('#env-chips [data-filter="ready"]').click()
  expect(page.locator("#env-rows .nk-pane-row-name")).to_have_text(["billing-dev", "staging"])
  expect(page.locator("#env-good-title")).to_have_text("Ready · 2")
  expect(page.locator("#env-attention-title")).to_be_hidden()
  page.locator('#env-chips [data-filter="all"]').click()
  expect(page.locator("#env-rows .nk-pane-row-name")).to_have_count(5)
  expect(chips).to_have_count(4)
  shot(page, "environments-counts")


# The shell's refresh over the Environments' list (#3511).
ENV_LINE = "#env-list > .nk-refresh"


def open_env_menu(page, expect):
  """Live or Manual, from the status bar's Live chip (#3153): the kit's menu."""
  page.locator("#shell-live").click()
  expect(page.locator("body > .nk-menu")).to_be_visible()


def test_manual_holds_the_list_and_counts_the_changes_until_a_tap(portal_page):
  """#2737, #2874, #2944, #3153: Manual (in the Live chip's menu, in the status bar) keeps what is on screen; the status bar says Manual;
  the poll counts the rows added, removed or with another state, and the tap on the list's footer applies them; the choice
  is kept on the device."""
  opened, expect = portal_page
  page = environments(home(opened([], width=360, clock=True, api=deleting_too())))
  expect(page.locator("#shell-live")).to_have_text("Live")
  expect(page.locator("#env-live")).to_be_hidden()
  expect(page.locator("#env-pending")).to_be_hidden()
  expect(page.locator("#env-mode")).to_have_count(0)
  # The top bar holds no menu of the screen's; the Live chip opens Live or Manual.
  expect(page.locator("#app-bar [aria-haspopup=menu]")).to_have_count(0)
  expect(page.locator("#shell-live")).to_have_attribute("aria-haspopup", "menu")
  open_env_menu(page, expect)
  expect(page.locator(".nk-menu [data-id='live']")).to_have_attribute("aria-checked", "true")
  expect(page.locator(".nk-menu [data-id='manual']")).to_have_attribute("aria-checked", "false")
  page.locator(".nk-menu [data-id='manual']").click()
  expect(page.locator(".nk-menu")).to_have_count(0)
  expect(page.locator("#shell-live")).to_have_text("Manual")
  expect(page.locator("#shell-updated")).to_be_hidden()
  # Nothing to apply yet: no footer.
  expect(page.locator("#env-live")).to_be_hidden()
  # old-pr is gone and a new one is going up: two changes, the screen still shows the old list.
  items = [each for each in deleting_too()["/v1/environment/environments"][1]["items"] if each["metadata"]["name"] != "old-pr"]
  page.stand.api["/v1/environment/environments"] = (200, {"items": [*items, environment("pr-2300", "Pending")]})
  page.clock.fast_forward(31000)
  expect(page.locator("#env-pending")).to_have_text("2 changes")
  expect(page.locator("#env-rows .nk-pane-row-name")).to_have_text(["old-pr", "pr-2291", "shop-dev", "billing-dev", "staging"])
  page.locator("#env-pending").click()
  expect(page.locator("#env-rows .nk-pane-row-name")).to_have_text(["pr-2291", "pr-2300", "shop-dev", "billing-dev", "staging"])
  expect(page.locator("#env-pending")).to_be_hidden()
  through_the_menu(page, "status")
  environments(page)
  expect(page.locator("#shell-live")).to_have_text("Manual")
  open_env_menu(page, expect)
  expect(page.locator(".nk-menu [data-id='manual']")).to_have_attribute("aria-checked", "true")
  page.locator(".nk-menu [data-id='live']").click()
  expect(page.locator("#shell-live")).to_have_text("Live")
  expect(page.locator(f"{ENV_LINE} .nk-refresh-text")).to_have_text(re.compile(r"^Live, every 30 s · updated \d\d:\d\d"))
  open_env_menu(page, expect)
  page.locator(".nk-menu [data-id='manual']").click()
  shot(page, "environments-manual")


# The Environments wall (#2738, spec 0014's glass wall): a full-screen view for a TV at #/wall/environments, a fixed
# 1600 x 900 canvas scaled to the window, with its tabs, the Overview's six numbers and up to eight tiles.
def wall(page):
  page.locator("#env-wall:not([hidden]) .wall-tile").first.wait_for()
  return page


def fits(page):
  """The canvas inside the window, as large as the window lets it be."""
  box = page.locator("#wall-canvas").bounding_box()
  width, height = page.viewport_size["width"], page.viewport_size["height"]
  scale = min(width / 1600, height / 900)
  assert box["x"] >= 0 and box["y"] >= 0 and box["x"] + box["width"] <= width + 1 and box["y"] + box["height"] <= height + 1
  assert abs(box["width"] - 1600 * scale) < 2 and abs(box["height"] - 900 * scale) < 2


def test_the_wall_opens_from_a_wide_list_with_six_numbers_and_the_tiles_in_order(portal_page):
  """#2738: the list on a wide window has a button to the wall; the wall opens on Overview: environments now, going up,
  Ready, deleting, Workloads failing and a dash for the average time to Ready; the tiles failing first, then going up,
  deleting and Ready, each with its Workloads ready over all; a tap on a tile puts that Environment on Live's main shot (#2740)."""
  opened, expect = portal_page
  page = environments(home(opened([], width=1920, height=1080, api=deleting_too())))
  expect(page.locator("#app-bar #env-wall-open")).to_be_visible()
  page.locator("#app-bar #env-wall-open").click()
  wall(page)
  assert at_hash(page) == "#/wall/environments"
  fits(page)
  expect(page.locator("#wall-tabs [role=tab]")).to_have_text(["Live", "Overview", "History"])
  expect(page.locator("#wall-tabs [role=tab]").nth(1)).to_have_attribute("aria-selected", "true")
  expect(page.locator("#wall-numbers .wall-number b")).to_have_text(["5", "1", "2", "1", "1", "—"])
  expect(page.locator("#wall-numbers .wall-number span")).to_have_text(
    ["environments now", "going up", "ready", "deleting", "Workloads failing", "avg time to Ready · 24h"])
  expect(page.locator("#wall-tiles .wall-tile-name")).to_have_text(["shop-dev", "pr-2291", "old-pr", "staging", "billing-dev"])
  expect(page.locator("#wall-tiles .wall-tile").first).to_have_attribute("data-state", "failing")
  expect(page.locator("#wall-tiles .wall-stats").first).to_contain_text("3/4")
  expect(page.locator("#wall-tiles .wall-stats").first).to_contain_text("1 failing")
  expect(page.locator("#wall-more")).to_be_hidden()
  assert page.locator("#env-wall").bounding_box() == {"x": 0, "y": 0, "width": 1920, "height": 1080}
  shot(page, "environments-wall-1080")
  page.locator("#wall-tiles .wall-tile").first.click()
  expect(page.locator("#wall-tabs [role=tab]").nth(0)).to_have_attribute("aria-selected", "true")
  expect(page.locator("#wall-shot-name")).to_have_text("shop-dev")
  assert at_hash(page) == "#/wall/environments"


def test_the_wall_s_live_shows_the_main_shot_history_says_it_is_coming_and_more_than_eight_say_how_many(portal_page):
  """#2738, #2739: Live shows the main shot (the feed answers none here, so the director picks an Environment and says
  nothing) and History says in one line that it is coming (#2743); past eight Environments the wall shows the first eight
  and "+ N more"."""
  opened, expect = portal_page
  page = home(opened([], width=1280, height=720, api=expired_and_rejected(count=7)))
  page.goto(page.stand.url + "/#/wall/environments")
  wall(page)
  fits(page)
  expect(page.locator("#wall-tiles .wall-tile")).to_have_count(8)
  expect(page.locator("#wall-more")).to_have_text("+ 3 more")
  tabs = page.locator("#wall-tabs [role=tab]")
  tabs.nth(0).click()
  expect(tabs.nth(0)).to_have_attribute("aria-selected", "true")
  expect(page.locator("#wall-shot")).to_be_visible()
  expect(page.locator("#wall-soon")).to_be_hidden()
  expect(page.locator("#wall-overview")).to_be_hidden()
  tabs.nth(2).click()
  expect(page.locator("#wall-soon")).to_contain_text("#2743")
  expect(page.locator("#wall-shot")).to_be_hidden()
  tabs.nth(1).click()
  expect(page.locator("#wall-overview")).to_be_visible()
  shot(page, "environments-wall-720")


def feed_event(subject, verb, seconds_ago, **data):
  """One event of the feed (ADR 0035's attributes), `seconds_ago` before now, as GET /v1/environment/events answers."""
  when = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(seconds=seconds_ago)
  return {"specversion": "1.0", "id": f"{subject}-{verb}-{seconds_ago}", "time": when.strftime("%Y-%m-%dT%H:%M:%SZ"),
          "type": f"dev.getnereus.environment.environment.{verb}.v1", "source": f"//environment.getnereus.dev/environments/{subject}",
          "subject": subject, "sequence": 1, "data": data}


def live_api(feed):
  """The ENVIRONMENTS plus a new one coming up and one failing, and the events feed (newest first)."""
  items = ENVIRONMENTS["/v1/environment/environments"][1]["items"] + [
    environment("env-preview-ana", "Progressing"), environment("env-billing-with-a-rather-long-name-for-a-wall", "Failed")]
  return {**ENVIRONMENTS, "/v1/environment/environments": (200, {"items": items}), "/v1/environment/events": (200, {"items": feed})}


def overflow(page):
  """What of the main shot and the lower third crosses its box: text wider than its element, the lower third out of the shot."""
  return page.evaluate("""() => {
    const out = [];
    for (const e of document.querySelectorAll("#wall-shot-name, #wall-shot-who, #wall-shot-hl, #wall-shot .wall-l3, #wall-shot .wall-l3-msg, #wall-shot .wall-shot-event span")) {
      if (e.scrollWidth > e.clientWidth + 1) out.push("text: " + e.className + e.id + ": " + e.textContent);
    }
    const box = document.getElementById("wall-shot").getBoundingClientRect();
    for (const e of document.querySelectorAll("#wall-shot .wall-l3, #wall-shot .wall-shot-stats, #wall-shot .wall-shot-events")) {
      const b = e.getBoundingClientRect();
      if (b.left < box.left - 1 || b.right > box.right + 1 || b.bottom > box.bottom + 1 || b.top < box.top - 1) out.push("outside: " + e.className);
    }
    const shotEl = document.getElementById("wall-shot");
    if (shotEl.scrollHeight > shotEl.clientHeight + 1) out.push("the shot scrolls");
    const l3 = document.querySelector("#wall-shot .wall-l3"), events = document.querySelector("#wall-shot .wall-shot-events");
    if (l3 && events && l3.getBoundingClientRect().top < document.querySelector("#wall-shot .wall-shot-stats").getBoundingClientRect().bottom) out.push("the lower third covers the stats");
    return out;
  }""")


def live_cuts(page, expect, tags):
  """Opens the wall on Live: a requested Environment takes the main shot with the NEW tag, then a failure of another one
  arriving on the next poll cuts in with FAILING."""
  new, failing = tags
  feed = [feed_event("env-preview-ana", "requested", 3, by="project/nereus")]
  page.stand.api["/v1/environment/events"] = (200, {"items": feed})
  page.goto(page.stand.url + "/#/wall/environments")
  wall(page)
  page.locator("#wall-tabs [role=tab]").nth(0).click()
  expect(page.locator("#wall-shot-name")).to_have_text("env-preview-ana")
  expect(page.locator("#wall-shot .wall-l3-tag")).to_have_text(new)
  expect(page.locator("#wall-shot .wall-l3")).to_have_attribute("data-tone", "info")
  expect(page.locator("#wall-shot")).to_have_attribute("data-state", "up")
  expect(page.locator("#wall-shot-events .wall-shot-event")).to_have_count(1)
  page.wait_for_timeout(800)
  return feed, failing


def test_the_wall_s_live_cuts_to_a_new_environment_and_a_failure_cuts_in_on_the_next_poll(portal_page):
  """#2739: the director's rules on a real wall: a requested Environment takes the main shot (NEW, its name, who, headline and
  numbers), a failed one cuts in (FAILING) on the next poll even though the first is followed until Ready; the lower third
  slides in once (the same element while it only updates)."""
  opened, expect = portal_page
  page = home(opened([], width=1920, height=1080, clock=True, api=live_api([])))
  feed, failing = live_cuts(page, expect, ("NEW", "FAILING"))
  expect(page.locator("#wall-shot .wall-l3-msg")).to_contain_text("requested by project/nereus")
  expect(page.locator("#wall-shot-chip")).to_have_text("Provisioning")
  expect(page.locator("#wall-shot-hl")).to_contain_text("Provisioning")
  expect(page.locator("#wall-shot [data-shot-stat]")).to_have_count(5)
  assert overflow(page) == []
  fits(page)
  shot(page, "environments-wall-live-new")
  # The element that slid in stays the same through a poll that brings nothing new.
  page.evaluate("document.querySelector('#wall-shot .wall-l3').dataset.mark = 'first'")
  page.clock.fast_forward(5000)
  page.wait_for_timeout(300)
  expect(page.locator("#wall-shot .wall-l3")).to_have_attribute("data-mark", "first")
  # A failure of another Environment arrives with the next poll.
  page.stand.api["/v1/environment/events"] = (200, {"items": [feed_event("env-billing-with-a-rather-long-name-for-a-wall", "failed", 1, reason="ReleaseFailed"), *feed]})
  page.clock.fast_forward(5000)
  expect(page.locator("#wall-shot-name")).to_have_text("env-billing-with-a-rather-long-name-for-a-wall")
  expect(page.locator("#wall-shot .wall-l3-tag")).to_have_text(failing)
  expect(page.locator("#wall-shot .wall-l3")).to_have_attribute("data-tone", "error")
  expect(page.locator("#wall-shot .wall-l3-msg")).to_contain_text("failed · ReleaseFailed")
  expect(page.locator("#wall-shot")).to_have_attribute("data-state", "failing")
  expect(page.locator("#wall-shot-chip")).to_have_text("Failing")
  expect(page.locator("#wall-shot-events .wall-shot-event").first).to_have_attribute("data-tone", "error")
  page.wait_for_timeout(800)
  assert overflow(page) == []
  fits(page)
  shot(page, "environments-wall-live-1080")


def column_names(page):
  return page.locator("#wall-column .wall-card").evaluate_all("cards => cards.map((card) => card.dataset.subject)")


def test_the_wall_s_live_column_takes_the_shot_that_leaves_and_has_pins_and_bring_to_main(portal_page):
  """#2740: a cut puts the shot that leaves on top of the right column, as the same card node the column keeps; the pins and
  bring-to-main show only on hover or focus and work by keyboard; a pinned item stays first; bring-to-main swaps the main
  shot with the item, the replaced shot on top."""
  opened, expect = portal_page
  page = home(opened([], width=1920, height=1080, clock=True, api=live_api([])))
  feed, failing = live_cuts(page, expect, ("NEW", "FAILING"))
  expect(page.locator("#wall-column")).to_be_visible()
  expect(page.locator("#wall-column .wall-card")).to_have_count(3)
  assert "env-preview-ana" not in column_names(page)
  failed = "env-billing-with-a-rather-long-name-for-a-wall"
  page.stand.api["/v1/environment/events"] = (200, {"items": [feed_event(failed, "failed", 1, reason="ReleaseFailed"), *feed]})
  page.clock.fast_forward(5000)
  expect(page.locator("#wall-shot-name")).to_have_text(failed)
  expect(page.locator("#wall-column .wall-card").first).to_have_attribute("data-subject", "env-preview-ana")
  expect(page.locator("#wall-column .wall-card").first.locator(".wall-card-tag")).to_contain_text("NEW")
  # A wall nobody touches shows no control.
  page.mouse.move(5, 5)
  pin = page.locator("#wall-column .wall-card").nth(1).locator("[data-pin]")
  assert pin.evaluate("node => getComputedStyle(node).opacity") == "0"
  assert page.locator("#wall-shot [data-pin-main]").evaluate("node => getComputedStyle(node).opacity") == "0"
  pinned = column_names(page)[1]
  page.evaluate("document.querySelector('#wall-column .wall-card[data-subject=\"%s\"]').dataset.mark = 'kept'" % pinned)
  pin.focus()
  assert pin.evaluate("node => getComputedStyle(node).opacity") == "1"
  page.keyboard.press("Enter")
  expect(page.locator("#wall-column .wall-card").first).to_have_attribute("data-subject", pinned)
  expect(page.locator("#wall-column .wall-card").first).to_have_attribute("data-mark", "kept")
  expect(page.locator("#wall-column .wall-card").first.locator("[data-pin]")).to_have_attribute("aria-pressed", "true")
  # Bring to main: the item takes the shot, the failed one goes to the top of the unpinned items.
  page.locator("#wall-column .wall-card[data-subject=env-preview-ana] [data-bring]").focus()
  page.keyboard.press("Enter")
  expect(page.locator("#wall-shot-name")).to_have_text("env-preview-ana")
  expect(page.locator("#wall-column .wall-card")).to_have_count(3)
  names = column_names(page)
  assert names[0] == pinned and names[1] == failed and "env-preview-ana" not in names
  # The pins and the width survive a reload, per device.
  stored = page.evaluate("JSON.parse(localStorage.getItem('nereus.wall.column'))")
  assert stored["pins"] == [pinned]
  page.wait_for_timeout(900)
  shot(page, "environments-wall-live-column-1080")


def column_overflow(page):
  """What of a column card crosses its box: a child whose bottom passes the card's inner bottom (the absolutely placed
  controls left out), or text wider than its element."""
  return page.evaluate("""() => {
    const out = [];
    for (const card of document.querySelectorAll("#wall-column .wall-card")) {
      const box = card.getBoundingClientRect();
      const bottom = box.bottom - parseFloat(getComputedStyle(card).paddingBottom) * (box.height / card.offsetHeight) + 1;
      for (const child of card.children) {
        if (getComputedStyle(child).position === "absolute" || getComputedStyle(child).display === "none") continue;
        if (child.getBoundingClientRect().bottom > bottom) out.push(card.dataset.subject + ": " + child.className + " crosses the bottom");
      }
      for (const text of card.querySelectorAll(".wall-card-name, .wall-card-who, .wall-card-hl, .wall-card-tag span")) {
        if (getComputedStyle(text).display !== "none" && text.scrollWidth > text.clientWidth + 1) out.push(card.dataset.subject + ": " + text.className + " is cut");
      }
    }
    return out;
  }""")


def pressed_signals(reason):
  """The signals route's answer of an Environment under pressure (api/environment_health.py), with its reason."""
  return (200, {"workloads": {}, "kubernetes": None, "health": {
    "state": "pressure", "reason": reason, "nodes": {"ready": 1, "total": 1}, "pending": 2,
    "cpu": {"requested": 3.44, "capacity": 4, "ratio": 0.86, "source": "nodes"}, "memory": {"requested": 3.7e9, "capacity": 1e10, "ratio": 0.37, "source": "nodes"}}})


def read_ended(page, finished, reads):
  """Waits until `reads` reads of the Environments ended, each with every Environment's signals, the last thing a read asks.
  A clock moved while one is on its way drops the 30 s tick, or runs out the list read's 20 s (#4417)."""
  wanted = reads * len(page.stand.api["/v1/environment/environments"][1]["items"])
  for _ in range(200):
    if len(finished) >= wanted:
      return
    page.wait_for_timeout(50)
  raise AssertionError(f"{len(finished)} of {wanted} signals answers after 10 s")


def test_the_wall_tells_a_pressure_from_a_failure_and_a_change_without_an_event_reaches_the_main_shot(portal_page):
  """#2940: an Environment whose health turns pressure, with no event, shows Under pressure and the reason on its card at
  the first reading without taking the main shot, and takes it at the second (a one-reading blip is no news), in the warn tone, never red; a
  phase turned Failed with no event takes the main shot at the next reading, red."""
  opened, expect = portal_page
  signals = []
  answered = lambda request: signals.append(request.url) if "/signals?" in request.url else None
  page = home(opened([], width=1920, height=1080, clock=True, api=live_api([]), before=lambda page: page.on("requestfinished", answered)))
  page.stand.api["/v1/environment/events"] = (200, {"items": [feed_event("billing-dev", "ready", 3, seconds=40)]})
  page.goto(page.stand.url + "/#/wall/environments")
  wall(page)
  # Live's first events answer reads the list again: answered late, so that the clock below never moves over it (#4417).
  page.stand.delays["/v1/environment/environments"] = 0.5
  page.locator("#wall-tabs [role=tab]").nth(0).click()
  expect(page.locator("#wall-shot-name")).to_have_text("billing-dev")
  read_ended(page, signals, 2)
  page.stand.delays.clear()
  # The first reading of the pressure: the card says so, the main shot does not move.
  page.stand.api["/v1/environment/environments/staging/signals"] = pressed_signals("2 pods pending")
  page.clock.fast_forward(30000)
  card = page.locator("#wall-column .wall-card[data-subject=staging]")
  expect(card.locator(".wall-card-hl")).to_have_text("Under pressure")
  expect(card.locator(".wall-card-small")).to_contain_text("2 pods pending")
  expect(page.locator("#wall-shot-name")).not_to_have_text("staging")
  read_ended(page, signals, 3)
  # The second reading in a row: news, which takes the main shot once the shot on air held the hold (rule 6 may have
  # just moved it, as the readings and the rotation both come every 30 s).
  page.clock.fast_forward(30000)
  read_ended(page, signals, 4)
  page.clock.fast_forward(20000)
  expect(page.locator("#wall-shot-name")).to_have_text("staging")
  expect(page.locator("#wall-shot")).to_have_attribute("data-state", "pressure")
  expect(page.locator("#wall-shot-chip")).to_have_text("Under pressure")
  expect(page.locator("#wall-shot-hl")).to_have_text("Under pressure")
  expect(page.locator("#wall-shot-small")).to_contain_text("2 pods pending")
  # The lower third lasts 8 s: the shot's own event line keeps the tone.
  expect(page.locator("#wall-shot-events .wall-shot-event").first).to_have_attribute("data-tone", "warn")
  page.wait_for_timeout(800)
  shot(page, "environments-wall-live-pressure-1080")
  # A phase turned Failed with no event: at the next reading, at once, during the hold.
  items = page.stand.api["/v1/environment/environments"][1]["items"]
  page.stand.api["/v1/environment/environments"] = (200, {"items": [environment("pr-2291", "Failed") if item["metadata"]["name"] == "pr-2291" else item for item in items]})
  page.clock.fast_forward(30000)
  expect(page.locator("#wall-shot-name")).to_have_text("pr-2291")
  expect(page.locator("#wall-shot")).to_have_attribute("data-state", "failing")
  expect(page.locator("#wall-shot-chip")).to_have_text("Failing")
  expect(page.locator("#wall-shot-events .wall-shot-event").first).to_have_attribute("data-tone", "error")


def held_signals(page, count):
  """The next count signals requests of staging, held for the test to answer in the order it wants."""
  held = []
  page.route("**/v1/environment/environments/staging/signals?*", held.append)

  def read():
    before = len(held)
    page.locator(".nk-refresh button:visible").first.click()
    for _ in range(100):
      if len(held) > before:
        break
      page.wait_for_timeout(50)
    assert len(held) == before + 1

  for _ in range(count):
    read()
  return held


def answered(route, answer):
  route.fulfill(status=answer[0], json=answer[1])


@pytest.mark.parametrize("width,height", [(1440, 900), (390, 844)], ids=["all", "one-on-a-phone"])
@pytest.mark.parametrize("order", ["newer-first", "older-first"])
def test_signals_older_than_the_ones_on_screen_are_dropped(portal_page, order, width, height):
  """#4421: two reads overlap, as their signals never hold the next one. The first read's answer, arriving after the
  second's, is dropped; arriving before it, it is drawn while the second is on its way, so an API slower than the poll
  still shows its health."""
  opened, expect = portal_page
  signals = "/v1/environment/environments/staging/signals"
  older, newer = pressed_signals("1 pod pending"), pressed_signals("2 pods pending")
  page = opened([], width=width, height=height, api={**ENVIRONMENTS, signals: (200, {})})
  page.goto(page.stand.url + "/#/environments/staging")
  page.locator("#env-health-state").wait_for(state="attached")
  page.wait_for_load_state("networkidle")
  first, second = held_signals(page, 2)
  reason = page.locator("#env-health")
  if order == "newer-first":
    answered(second, newer)
    expect(reason).to_contain_text("2 pods pending")
    answered(first, older)
  else:
    answered(first, older)
    expect(reason).to_contain_text("1 pod pending")
    answered(second, newer)
  page.wait_for_load_state("networkidle")
  page.wait_for_timeout(300)
  expect(reason).to_contain_text("2 pods pending")


@pytest.mark.parametrize("width", [200, 380, 820])
def test_the_wall_s_live_column_cards_fit_at_any_width(portal_page, width):
  """#2740: six items at the narrowest, a middle and the widest column: each card drops details one at a time until it fits,
  nothing crosses its bottom edge and no text is cut in half; the width sets the level of detail."""
  opened, expect = portal_page
  page = home(opened([], width=1920, height=1080, clock=True, api=live_api([])))
  page.evaluate("width => localStorage.setItem('nereus.wall.column', JSON.stringify({ width, count: 6, pins: [] }))", width)
  feed = [feed_event(name, verb, ago) for name, verb, ago in (("env-preview-ana", "requested", 3), ("env-billing-with-a-rather-long-name-for-a-wall", "failed", 6))]
  page.stand.api["/v1/environment/events"] = (200, {"items": feed})
  page.goto(page.stand.url + "/#/wall/environments")
  wall(page)
  page.locator("#wall-tabs [role=tab]").nth(0).click()
  expect(page.locator("#wall-column .wall-card").first).to_be_visible()
  page.wait_for_timeout(900)
  box = page.locator("#wall-column").bounding_box()
  scale = 1920 / 1600
  assert abs(box["width"] / scale - width) < 2
  level = 3 if width >= 460 else 2 if width >= 320 else 1
  expect(page.locator("#wall-column")).to_have_attribute("data-level", str(level))
  shot(page, f"environments-wall-live-column-{width}")
  assert column_overflow(page) == []
  assert overflow(page) == []


def test_the_wall_s_live_reloads_the_environments_on_a_new_event_so_the_shot_follows_it(portal_page):
  """#2871: the rows reload every 30 s, the events every 5 s. A requested event of an Environment the rows do not have yet
  reloads them at once: it takes the shot as NEW and Provisioning (never Failing); its ready on the next poll turns the chip
  and the headline Ready with the lower third, not 30 s later."""
  opened, expect = portal_page
  page = home(opened([], width=1920, height=1080, clock=True, api=live_api([])))
  page.goto(page.stand.url + "/#/wall/environments")
  wall(page)
  page.locator("#wall-tabs [role=tab]").nth(0).click()
  page.wait_for_timeout(500)
  # The shot on air has held its 20 s when the new Environment's event arrives.
  page.clock.fast_forward(20000)
  items = page.stand.api["/v1/environment/environments"][1]["items"]
  page.stand.api["/v1/environment/environments"] = (200, {"items": [*items, environment("env-new", "Provisioning")]})
  # The page's clock is ahead of the real one by the fast-forward: the events carry the page's time.
  ahead = round(page.evaluate("Date.now()") / 1000 - time.time())
  requested = feed_event("env-new", "requested", 1 - ahead, by="project/nereus")
  page.stand.api["/v1/environment/events"] = (200, {"items": [requested]})
  page.clock.fast_forward(5000)
  expect(page.locator("#wall-shot-name")).to_have_text("env-new")
  expect(page.locator("#wall-shot .wall-l3-tag")).to_have_text("NEW")
  expect(page.locator("#wall-shot")).to_have_attribute("data-state", "up")
  expect(page.locator("#wall-shot-chip")).to_have_text("Provisioning")
  page.stand.api["/v1/environment/environments"] = (200, {"items": [*items, environment("env-new", "Ready")]})
  page.stand.api["/v1/environment/events"] = (200, {"items": [feed_event("env-new", "ready", -5 - ahead, seconds=51), requested]})
  page.clock.fast_forward(5000)
  expect(page.locator("#wall-shot .wall-l3-tag")).to_have_text("READY")
  expect(page.locator("#wall-shot")).to_have_attribute("data-state", "ready")
  expect(page.locator("#wall-shot-chip")).to_have_text("Ready")


def test_the_wall_s_live_reloads_the_environments_when_it_starts_on_events_newer_than_the_rows(portal_page):
  """#2871, seen live on 2026-12-07: the rows were read while the Environment came up, it turned Ready, and Live started
  (the Live tab, inside the rows' 30 s) on a feed that already had its ready: the lower third said READY over a chip and a
  headline still Provisioning, until the rows' next reload. The first answer of the feed reloads the rows too."""
  opened, expect = portal_page
  api = live_api([])
  items = api["/v1/environment/environments"][1]["items"]
  api["/v1/environment/environments"] = (200, {"items": [*items, environment("env-new", "Provisioning")]})
  page = home(opened([], width=1920, height=1080, clock=True, api=api))
  page.goto(page.stand.url + "/#/wall/environments")
  wall(page)
  expect(page.locator("#wall-tiles .wall-tile").first).to_be_visible()
  page.stand.api["/v1/environment/environments"] = (200, {"items": [*items, environment("env-new", "Ready")]})
  page.stand.api["/v1/environment/events"] = (200, {"items": [feed_event("env-new", "ready", 2, seconds=43), feed_event("env-new", "requested", 45, by="project/nereus")]})
  page.locator("#wall-tabs [role=tab]").nth(0).click()
  expect(page.locator("#wall-shot-name")).to_have_text("env-new")
  expect(page.locator("#wall-shot .wall-l3-tag")).to_have_text("READY")
  expect(page.locator("#wall-shot")).to_have_attribute("data-state", "ready")
  expect(page.locator("#wall-shot-chip")).to_have_text("Ready")
  expect(page.locator("#wall-shot-hl")).to_contain_text("Ready")


def test_the_wall_s_live_fits_a_small_tv_and_leaving_stops_the_poll(portal_page):
  """#2739: at 1280x720 the failing shot and its lower third stay inside their boxes; leaving Live stops the poll."""
  opened, expect = portal_page
  failed = feed_event("env-billing-with-a-rather-long-name-for-a-wall", "failed", 1, reason="ReleaseFailed")
  page = home(opened([], width=1280, height=720, api=live_api([failed])))
  page.goto(page.stand.url + "/#/wall/environments")
  wall(page)
  page.locator("#wall-tabs [role=tab]").nth(0).click()
  expect(page.locator("#wall-shot .wall-l3-tag")).to_have_text("FAILING")
  page.wait_for_timeout(800)
  assert overflow(page) == []
  fits(page)
  shot(page, "environments-wall-live-720")
  page.locator("#wall-tabs [role=tab]").nth(1).click()
  expect(page.locator("#wall-shot")).to_be_hidden()
  before = page.stand.served.count("/v1/environment/events")
  page.wait_for_timeout(5600)
  assert page.stand.served.count("/v1/environment/events") == before


def test_the_wall_s_live_speaks_portuguese(portal_page):
  """#2739: in pt-BR the tags are NOVO and FALHA and the lines are written in Portuguese from the structured data."""
  opened, expect = portal_page
  page = home(opened([], width=1280, height=720, locale="pt-BR", clock=True, api=live_api([])))
  feed, failing = live_cuts(page, expect, ("NOVO", "FALHA"))
  expect(page.locator("#wall-shot .wall-l3-msg")).to_contain_text("pedido por project/nereus")
  expect(page.locator("#wall-shot-chip")).to_have_text("Provisionando")
  expect(page.locator("#wall-shot [data-shot-stat] small").first).to_have_text("Workloads prontos")
  page.stand.api["/v1/environment/events"] = (200, {"items": [feed_event("env-billing-with-a-rather-long-name-for-a-wall", "failed", 1, reason="ReleaseFailed"), *feed]})
  page.clock.fast_forward(5000)
  expect(page.locator("#wall-shot .wall-l3-tag")).to_have_text(failing)
  expect(page.locator("#wall-shot .wall-l3-msg")).to_contain_text("falhou · ReleaseFailed")
  page.wait_for_timeout(800)
  assert overflow(page) == []
  fits(page)


def with_tenancy():
  """The ENVIRONMENTS (shop's three and billing-dev, owned by the Organization acme itself) plus gates-dev of the Project
  gates, and the tenancy as its list routes answer it: shop under acme, gates under globex (ids in metadata.name)."""
  items = ENVIRONMENTS["/v1/environment/environments"][1]["items"] + [environment("gates-dev", owner=("Project", "gates"))]
  organizations = [{"kind": "Organization", "metadata": {"name": name}, "spec": {"name": name}} for name in ("acme", "globex")]
  projects = [{"kind": "Project", "metadata": {"name": name}, "spec": {"name": name, "parent": {"kind": "Organization", "id": org}}}
              for name, org in (("shop", "acme"), ("gates", "globex"))]
  return {**ENVIRONMENTS, "/v1/environment/environments": (200, {"items": items}),
          "/v1/tenancy/organizations": (200, {"items": organizations}), "/v1/tenancy/projects": (200, {"items": projects})}


def test_the_wall_s_settings_filter_by_project_reorder_the_ladder_by_keyboard_and_are_kept(portal_page):
  """#2741: Settings opens a side sheet beside the full-screen button; a Project leaves only its Environments and shows
  the chip; the ladder's order changes by keyboard, is kept on this device and comes back with reset; the sheet collapses
  to a rail and Escape closes it, giving the focus back to its button."""
  opened, expect = portal_page
  page = home(opened([], width=1920, height=1080, api=with_tenancy()))
  page.goto(page.stand.url + "/#/wall/environments")
  wall(page)
  expect(page.locator("#wall-filter-chip")).to_be_hidden()
  page.locator("#wall-settings").click()
  expect(page.locator("#wall-sheet")).to_be_visible()
  expect(page.locator("#wall-settings")).to_have_attribute("aria-expanded", "true")
  expect(page.locator("#wall-sheet h3")).to_have_text(["Live: the right column", "What the wall shows", "Tabs", "Live: the main shot"])
  page.locator("#wall-filter-organization").select_option("acme")
  expect(page.locator("#wall-tiles .wall-tile-name")).to_have_text(["shop-dev", "pr-2291", "staging", "billing-dev"])
  page.locator("#wall-filter-project").select_option("shop")
  expect(page.locator("#wall-tiles .wall-tile-name")).to_have_text(["shop-dev", "pr-2291", "staging"])
  expect(page.locator("#wall-filter-chip")).to_have_text("acme · shop")
  shot(page, "environments-wall-settings")
  ladder = page.locator("#wall-ladder [data-kind]")
  expect(ladder).to_have_count(9)
  assert ladder.evaluate_all("(items) => items.map((each) => each.dataset.kind)")[:3] == ["failed", "pressure", "ready"]
  page.locator('#wall-ladder [data-kind="ready"] [data-move="-1"]').focus()
  page.keyboard.press("Enter")
  assert ladder.evaluate_all("(items) => items.map((each) => each.dataset.kind)")[:3] == ["failed", "ready", "pressure"]
  expect(page.locator('#wall-ladder [data-kind="deployment"] [role=switch]')).to_have_attribute("aria-checked", "false")
  page.locator('#wall-ladder [data-kind="deployment"] [role=switch]').click()
  page.reload()
  wall(page)
  expect(page.locator("#wall-filter-chip")).to_have_text("acme · shop")
  page.locator("#wall-settings").click()
  assert ladder.evaluate_all("(items) => items.map((each) => each.dataset.kind)")[:3] == ["failed", "ready", "pressure"]
  expect(page.locator('#wall-ladder [data-kind="deployment"] [role=switch]')).to_have_attribute("aria-checked", "true")
  page.locator("#wall-ladder-reset").click()
  assert ladder.evaluate_all("(items) => items.map((each) => each.dataset.kind)")[:3] == ["failed", "pressure", "ready"]
  expect(page.locator('#wall-ladder [data-kind="deployment"] [role=switch]')).to_have_attribute("aria-checked", "false")
  page.locator("#wall-sheet-collapse").click()
  expect(page.locator("#wall-sheet")).to_have_attribute("data-rail", "true")
  shot(page, "environments-wall-settings-rail")
  page.locator("#wall-sheet-collapse").click()
  expect(page.locator("#wall-sheet")).to_have_attribute("data-rail", "false")
  page.locator("#wall-filter-organization").select_option("")
  expect(page.locator("#wall-filter-chip")).to_be_hidden()
  page.keyboard.press("Escape")
  expect(page.locator("#wall-sheet")).to_be_hidden()
  expect(page.locator("#wall-settings")).to_be_focused()
  fits(page)


def test_the_wall_s_tabs_rotate_when_the_settings_say_so(portal_page):
  """#2741: with "Rotate between tabs" on and 10 s a tab, the wall goes Overview, History, Live, a thin line under the
  active tab showing the time left."""
  opened, expect = portal_page
  page = home(opened([], width=1280, height=720, clock=True, api=live_api([])))
  page.goto(page.stand.url + "/#/wall/environments")
  wall(page)
  page.locator("#wall-settings").click()
  page.locator("#wall-rotate-tabs").click()
  page.locator('#wall-tab-for [data-value="10000"]').click()
  page.keyboard.press("Escape")
  tabs = page.locator("#wall-tabs [role=tab]")
  expect(tabs.nth(1)).to_have_attribute("aria-selected", "true")
  expect(page.locator("#wall-tab-progress")).to_be_visible()
  page.clock.fast_forward(10500)
  expect(tabs.nth(2)).to_have_attribute("aria-selected", "true")
  page.clock.fast_forward(10500)
  expect(tabs.nth(0)).to_have_attribute("aria-selected", "true")


def test_the_wall_goes_full_screen_and_back_and_a_phone_has_no_button_to_it(portal_page):
  """#2738: the full-screen button puts the wall's frame in full screen and says how to leave; a phone's list has no
  button to the wall."""
  opened, expect = portal_page
  page = home(opened([], width=1920, height=1080, api=ENVIRONMENTS))
  page.goto(page.stand.url + "/#/wall/environments")
  wall(page)
  button = page.locator("#wall-full")
  expect(button).to_have_attribute("aria-pressed", "false")
  button.click()
  expect(button).to_have_attribute("aria-pressed", "true")
  assert page.evaluate("document.fullscreenElement && document.fullscreenElement.id") == "env-wall"
  button.click()
  expect(button).to_have_attribute("aria-pressed", "false")
  phone = environments(home(opened([], width=390, api=ENVIRONMENTS)))
  expect(phone.locator("#env-wall-open")).to_be_hidden()


def test_the_wall_s_close_goes_back_to_the_screen_it_was_opened_from(portal_page):
  """#3258: the close control beside the clock goes back to the screen the wall was opened from: the list it was opened
  from, an Environment's route, and the list when the wall was the first screen; it says Close, Fechar in pt-BR."""
  opened, expect = portal_page
  page = environments(home(opened([], width=1920, height=1080, api=ENVIRONMENTS)))
  page.locator("#app-bar #env-wall-open").click()
  wall(page)
  close = page.locator("#wall-close")
  expect(close).to_have_attribute("aria-label", "Close")
  close.click()
  expect(page.locator("#env-wall")).to_be_hidden()
  expect(page.locator("#env-rows")).to_be_visible()
  assert at_hash(page) == "#/environments"
  page.goto(page.stand.url + "/#/environments/shop-dev")
  page.goto(page.stand.url + "/#/wall/environments")
  wall(page)
  close.click()
  expect(page.locator("#env-wall")).to_be_hidden()
  assert at_hash(page) == "#/environments/shop-dev"
  first = home(opened([], width=1920, height=1080, locale="pt-BR", api=ENVIRONMENTS))
  first.goto("about:blank")  # the wall is the first screen, with no Status (#4851) before it
  first.goto(first.stand.url + "/#/wall/environments")
  wall(first)
  expect(first.locator("#wall-close")).to_have_attribute("aria-label", "Fechar")
  first.locator("#wall-close").click()
  expect(first.locator("#env-wall")).to_be_hidden()
  expect(first.locator("#env-rows")).to_be_visible()
  assert at_hash(first) == "#/environments"


def test_closing_the_wall_goes_back_in_the_history_so_back_never_reopens_it(portal_page):
  """#3258: list, wall, Close: the close returns to the list's own entry of the history, so the browser's Back leaves the
  list and never opens the wall again; a wall that was the first screen leaves no entry of its own under the list."""
  opened, expect = portal_page
  page = environments(home(opened([], width=1920, height=1080, api=ENVIRONMENTS)))
  page.goto(page.stand.url + "/#/environments/shop-dev")
  page.locator("#app-bar #env-wall-open").click()
  wall(page)
  page.locator("#wall-close").click()
  expect(page.locator("#env-wall")).to_be_hidden()
  assert at_hash(page) == "#/environments/shop-dev"
  page.go_back()
  expect(page.locator("#env-wall")).to_be_hidden()
  assert at_hash(page) == "#/environments"
  first = home(opened([], width=1920, height=1080, api=ENVIRONMENTS))
  first.goto("about:blank")  # the wall is the first screen, with no Status (#4851) before it
  first.goto(first.stand.url + "/#/wall/environments")
  wall(first)
  first.locator("#wall-close").click()
  expect(first.locator("#env-rows")).to_be_visible()
  assert at_hash(first) == "#/environments"
  first.go_back()
  page.wait_for_timeout(300)
  assert not at_hash(first).startswith("#/wall"), at_hash(first)


def test_escape_closes_the_wall_and_in_full_screen_the_first_one_only_leaves_full_screen(portal_page):
  """#3258: Escape goes back to the Environments; in full screen the first Escape only leaves full screen, the next one
  closes the wall."""
  opened, expect = portal_page
  page = home(opened([], width=1920, height=1080, api=ENVIRONMENTS))
  page.goto("about:blank")  # the wall is the first screen, with no Status (#4851) before it
  page.goto(page.stand.url + "/#/wall/environments")
  wall(page)
  page.keyboard.press("Escape")
  expect(page.locator("#env-wall")).to_be_hidden()
  expect(page.locator("#env-rows")).to_be_visible()
  assert at_hash(page) == "#/environments"
  page.goto(page.stand.url + "/#/wall/environments")
  wall(page)
  page.locator("#wall-full").click()
  expect(page.locator("#wall-full")).to_have_attribute("aria-pressed", "true")
  page.keyboard.press("Escape")
  expect(page.locator("#wall-full")).to_have_attribute("aria-pressed", "false")
  expect(page.locator("#env-wall")).to_be_visible()
  assert at_hash(page) == "#/wall/environments"
  page.keyboard.press("Escape")
  expect(page.locator("#env-wall")).to_be_hidden()
  assert at_hash(page) == "#/environments"


def test_escape_with_the_wall_s_settings_open_closes_only_the_settings(portal_page):
  """#3258: with the settings open, Escape closes them and the wall stays; the next one closes the wall."""
  opened, expect = portal_page
  page = home(opened([], width=1920, height=1080, api=ENVIRONMENTS))
  page.goto("about:blank")  # the wall is the first screen, with no Status (#4851) before it
  page.goto(page.stand.url + "/#/wall/environments")
  wall(page)
  page.locator("#wall-settings").click()
  expect(page.locator("#wall-sheet")).to_be_visible()
  page.keyboard.press("Escape")
  expect(page.locator("#wall-sheet")).to_be_hidden()
  page.wait_for_timeout(300)
  expect(page.locator("#env-wall")).to_be_visible()
  assert at_hash(page) == "#/wall/environments"
  page.keyboard.press("Escape")
  expect(page.locator("#env-wall")).to_be_hidden()
  assert at_hash(page) == "#/environments"


@pytest.mark.parametrize("locale", ["en-US", "pt-BR"])
@pytest.mark.parametrize("size", [(1920, 1080), (1280, 720)])
def test_nothing_on_the_wall_is_cut(portal_page, locale, size):
  """#2738: every label of the numbers and the tiles fits its box, in both languages, at both sizes."""
  opened, expect = portal_page
  page = home(opened([], width=size[0], height=size[1], locale=locale, api=deleting_too()))
  page.goto("about:blank")  # the wall is the first screen, with no Status (#4851) before it
  page.goto(page.stand.url + "/#/wall/environments")
  wall(page)
  fits(page)
  shown = "#env-wall .wall-number span, #env-wall .wall-number b, #env-wall .wall-tile-line, #env-wall .wall-stats, #env-wall .wall-head b, #env-wall [role=tab]"
  cut = page.evaluate("(shown) => [...document.querySelectorAll(shown)].filter((e) => e.scrollWidth > e.clientWidth + 1).map((e) => e.textContent)", shown)
  assert cut == []


# #2815: the wall fills the screen. The tiles' grid follows how many Environments there are, and a bigger tile shows more.
WALL_GRIDS = {1: (1, 1, "xl", 1), 2: (2, 1, "l", 2), 4: (2, 2, "m", 4), 6: (3, 2, "m", 6), 9: (4, 2, "s", 8)}
# Per tile: how many numbers (Workloads ready, nodes, CPU, memory) it shows as stats, and whether it has the one-line meter.
WALL_STATS = {"xl": (4, False), "l": (4, False), "m": (2, False), "s": (1, True)}


def wall_api(count, workloads=True):
  """`count` live Environments, the first with a failing Workload, each with its health (nodes, CPU, memory) from signals."""
  names = [f"env-{n}" for n in range(count)]
  items = [environment(name) for name in names]
  found = [workload(name, "web") for name in names] + ([workload(names[0], "api", "Failed", "CrashLoopBackOff")] if names else [])
  health = {"state": "healthy", "reason": None, "nodes": {"ready": 1, "total": 1}, "pending": 0,
            "cpu": {"requested": 1.64, "capacity": 4, "ratio": 0.41, "source": "nodes"}, "memory": {"requested": 3.7e9, "capacity": 1e10, "ratio": 0.37, "source": "nodes"}}
  signals = {f"/v1/environment/environments/{name}/signals": (200, {"workloads": {}, "health": health, "kubernetes": None}) for name in names}
  return {"/v1/environment/environments": (200, {"items": items}), "/v1/environment/workloads": (200, {"items": found if workloads else []}), **signals}


def wall_at(opened, count, size=(1920, 1080), locale="en-US", workloads=True):
  page = opened([], width=size[0], height=size[1], locale=locale, api=wall_api(count, workloads))
  page.locator("#status-rows:not([hidden]), #status-empty:not([hidden]), #status-error:not([hidden])").wait_for()
  page.goto(page.stand.url + "/#/wall/environments")
  page.locator("#env-wall:not([hidden]) .wall-tile").first.wait_for()
  # The health comes after the rows (a failure leaves them without): wait until each Environment's signals were asked.
  for _ in range(100):
    if sum(1 for path in page.stand.asked if path.endswith("/signals")) >= min(count, 40):
      break
    page.wait_for_timeout(50)
  page.wait_for_timeout(300)
  return page


def boxes(page):
  """The canvas, the numbers, the tiles' list and the tiles, in canvas units (the scaling undone)."""
  return page.evaluate("""() => {
    const canvas = document.getElementById("wall-canvas").getBoundingClientRect();
    const scale = canvas.width / 1600;
    const of = (e) => { const b = e.getBoundingClientRect(); return { x: (b.x - canvas.x) / scale, y: (b.y - canvas.y) / scale, w: b.width / scale, h: b.height / scale }; };
    const more = document.getElementById("wall-more");
    return { numbers: of(document.getElementById("wall-numbers")), list: of(document.getElementById("wall-tiles")),
             tiles: [...document.querySelectorAll("#wall-tiles .wall-tile")].map(of), more: more.hidden ? null : of(more) };
  }""")


@pytest.mark.parametrize("locale", ["en-US", "pt-BR"])
@pytest.mark.parametrize("size", [(1920, 1080), (1280, 720)])
@pytest.mark.parametrize("count", sorted(WALL_GRIDS))
def test_the_wall_s_grid_follows_how_many_environments_and_the_tiles_fill_the_area(portal_page, count, size, locale):
  """#2815: 1 is 1x1, 2 is 2x1, 3-4 is 2x2, 5-6 is 3x2, 7+ is 4x2 and "+ N more"; the tiles fill the area under the numbers
  down to the canvas's bottom, nothing is cut, and there is no empty slot."""
  opened, expect = portal_page
  cols, rows, tile_size, shown = WALL_GRIDS[count]
  page = wall_at(opened, count, size, locale)
  fits(page)
  grid = page.locator("#wall-tiles")
  expect(grid).to_have_attribute("data-cols", str(cols))
  expect(grid).to_have_attribute("data-rows", str(rows))
  expect(grid).to_have_attribute("data-size", tile_size)
  expect(page.locator("#wall-tiles > li")).to_have_count(shown)
  expect(page.locator("#wall-tiles .wall-tile")).to_have_count(shown)
  found = boxes(page)
  assert len(found["tiles"]) == shown
  assert found["list"]["y"] >= found["numbers"]["y"] + found["numbers"]["h"]
  assert found["list"]["y"] - (found["numbers"]["y"] + found["numbers"]["h"]) < 20
  assert found["list"]["y"] + found["list"]["h"] > 900 - 40
  assert found["list"]["x"] < 40 and found["list"]["x"] + found["list"]["w"] > 1600 - 40
  # The tiles cover the list: its first tile at its top left, its last row at its bottom, in `cols` columns and `rows` rows.
  assert len({round(each["x"]) for each in found["tiles"]}) == min(cols, shown)
  assert len({round(each["y"]) for each in found["tiles"]}) == min(rows, -(-shown // cols))
  assert max(each["y"] + each["h"] for each in found["tiles"]) <= found["list"]["y"] + found["list"]["h"] + 1
  if shown == cols * rows:
    assert abs(max(each["y"] + each["h"] for each in found["tiles"]) - (found["list"]["y"] + found["list"]["h"])) < 2
  if count > 8:
    expect(page.locator("#wall-more")).to_have_text("+ 1 more" if locale == "en-US" else "+ 1 outros")
    assert found["more"]["y"] >= found["list"]["y"] + found["list"]["h"] - 1 and found["more"]["y"] + found["more"]["h"] <= 900
  else:
    expect(page.locator("#wall-more")).to_be_hidden()
  cut = page.evaluate("""() => [...document.querySelectorAll("#wall-tiles .wall-tile, #wall-tiles .wall-tile *")]
    .filter((e) => e.scrollWidth > e.clientWidth + 1 || (e.classList.contains("wall-tile") && e.scrollHeight > e.clientHeight + 1)).map((e) => e.className + ": " + e.textContent)""")
  assert cut == []
  # Every tile says its failing Workloads, at every size; the stats a size shows.
  first = page.locator("#wall-tiles .wall-tile").first
  expect(first).to_contain_text("1 failing" if locale == "en-US" else "1 falhando")
  stats, meter = WALL_STATS[tile_size]
  expect(first.locator(".wall-stat")).to_have_count(stats)
  expect(first.locator(".wall-tile-meter")).to_have_count(1 if meter else 0)
  expect(first).to_contain_text("1/2")
  if stats >= 2:
    expect(first).to_contain_text("1/1")
  if stats == 4:
    expect(first).to_contain_text("41%")
    expect(first).to_contain_text("37%")
  if meter:
    expect(first.locator(".wall-tile-meter")).to_have_text("nodes 1/1 · cpu 41% · mem 37%")
  expect(page.locator("#wall-tiles .wall-tile-empty, #wall-tiles [data-empty]")).to_have_count(0)
  if (count, size, locale) in [(1, (1920, 1080), "en-US"), (4, (1920, 1080), "en-US"), (9, (1920, 1080), "en-US")]:
    shot(page, f"environments-wall-fills-{count}")


def test_the_wall_with_one_environment_and_no_workloads_only_says_there_are_none(portal_page):
  """#2815: no command, only "No Workloads yet", in the tile's middle."""
  opened, expect = portal_page
  page = wall_at(opened, 1, workloads=False)
  tile = page.locator("#wall-tiles .wall-tile")
  expect(tile).to_have_count(1)
  expect(tile).to_contain_text("No Workloads yet")
  expect(tile).not_to_contain_text("nereus ")
  expect(tile.locator("code")).to_have_count(0)
  expect(tile.locator(".wall-tile-none")).to_have_text("No Workloads yet")


# #2945 (the kit's Split frame; #2814 and #2874 before it): from a window of 840 px the Environments screen is the list on
# the left, 340 px, and the chosen Environment beside it: no table of Environments. Below it, the list alone, a tap opening
# the item.
def desktop_api(base=None):
  """The Environments (with the one the Nereid of which is unknown) and, for shop-dev and staging, their signals: nodes,
  CPU, memory and the Kubernetes version, with an upgrade for shop-dev."""
  found = base or deleting_too()
  items = [{**each, "status": {**each["status"], "nereid": ""}} if each["metadata"]["name"] == "billing-dev" else each
           for each in found["/v1/environment/environments"][1]["items"]]

  def health(nodes, cpu, memory):
    return {"state": "healthy", "reason": None, "nodes": {"ready": nodes[0], "total": nodes[1]}, "pending": 0,
            "cpu": {"requested": 1, "capacity": 4, "ratio": cpu, "source": "nodes"}, "memory": {"requested": 1, "capacity": 4, "ratio": memory, "source": "nodes"}}

  signals = {
    "/v1/environment/environments/shop-dev/signals": (200, {"workloads": {}, "health": health((2, 3), 0.88, 0.41), "kubernetes": {"version": "1.36.2", "upgrade": "1.37.1", "supportedUntil": None}}),
    "/v1/environment/environments/staging/signals": (200, {"workloads": {}, "health": health((1, 1), 0.2, 0.9), "kubernetes": {"version": "1.37.1", "upgrade": None, "supportedUntil": None}}),
  }
  return {**found, "/v1/environment/environments": (200, {"items": items}), **signals}


def desk(opened, size=(1920, 1080), locale="en-US", api=None, clock=False):
  page = environments(home(opened([], width=size[0], height=size[1], locale=locale, clock=clock, api=api or desktop_api())))
  page.locator("#env-attention .nk-pane-row").first.wait_for()
  return page


def box(page, selector):
  return page.locator(selector).first.bounding_box()


def in_reading_order(boxes, rows):
  """Each box follows the one before it in reading order (to its right on the same row, or on a row below), over at most
  `rows` rows; a row is the boxes whose middles sit within 4 px."""
  middles = [each["y"] + each["height"] / 2 for each in boxes]
  lines = 1
  for before, after, middle_before, middle_after in zip(boxes, boxes[1:], middles, middles[1:]):
    if abs(middle_after - middle_before) < 4:
      if after["x"] <= before["x"]:
        return False
    elif middle_after > middle_before:
      lines += 1
    else:
      return False
  return lines <= rows


def chosen(page):
  return page.locator('#env-rows [aria-current="true"]').evaluate_all("links => links.map((a) => a.getAttribute('href'))")


@pytest.mark.parametrize("locale", ["en-US", "pt-BR"])
@pytest.mark.parametrize("size", [(1920, 1080), (1280, 720)])
def test_the_desktop_has_the_list_and_the_detail_side_by_side_and_nothing_is_cut(portal_page, locale, size):
  opened, expect = portal_page
  page = desk(opened, size, locale)
  expect(page.locator("#env-table")).to_have_count(0)
  expect(page.locator("#env-table-wrap, #env-counts")).to_have_count(0)
  expect(page.locator("#env-list")).to_be_visible()
  expect(page.locator("#env-one")).to_be_visible()
  expect(page.locator("#app-back")).to_be_hidden()
  expect(page.locator("#tabs")).to_be_visible()
  expect(page.locator("#app-bar")).to_be_visible()
  left, right = box(page, "#env-list"), box(page, "#env-one")
  # The Split's list pane is 340 px (420 px before #2945), the item takes the rest.
  assert left["width"] == pytest.approx(340, abs=1)
  assert right["x"] >= left["x"] + left["width"] and left["y"] == pytest.approx(right["y"], abs=1)
  assert right["width"] > left["width"]
  # The first pick, the first Environment needing attention, is open and marked; it is not in the URL.
  expect(page.locator("#env-name")).to_have_text("shop-dev")
  assert chosen(page) == ["#/environments/shop-dev"]
  assert at_hash(page) == "#/environments"
  # A row's line and the summary's line are one line each, cut with an ellipsis (#2945): they are not in this list.
  cut = page.evaluate("""() => [...document.querySelectorAll('#environments .nk-chip, #environments .nk-chip-count, #environments .nk-item-state, #environments .nk-state-chip, #environments .nk-pane-summary b, #environments .nk-pane-foot *, #env-name, #env-owner, #environments .nk-facts dd, #environments .nk-tile-value, #environments .nk-card-title, #app-title')]
    .filter((e) => !e.closest('[hidden]') && e.scrollWidth > e.clientWidth + 1).map((e) => e.className + ':' + e.textContent)""")
  assert cut == []
  assert page.evaluate("document.documentElement.scrollWidth > innerWidth") is False
  shot(page, f"environments-desktop-{size[0]}-{locale}")


def test_the_selected_environment_looks_like_the_selected_nereid_grey_not_teal(portal_page):
  opened, expect = portal_page
  page = desk(opened, (1440, 900))
  selected = page.locator('#env-rows a.nk-pane-row[aria-current="true"]')
  other = page.locator("#env-rows a.nk-pane-row:not([aria-current])").first
  paint = "e => getComputedStyle(e).backgroundColor.match(/[0-9.]+/g).map(Number)"
  red, green, blue = selected.evaluate(paint)[:3]
  assert max(red, green, blue) - min(red, green, blue) <= 16, (red, green, blue)
  assert selected.evaluate(paint) != other.evaluate(paint)


def test_the_desktop_rows_say_what_each_environment_serves_and_its_item_s_facts_the_version(portal_page):
  opened, expect = portal_page
  page = desk(opened)
  expect(page.locator("#env-rows .nk-pane-row-name")).to_have_text(["old-pr", "pr-2291", "shop-dev", "billing-dev", "staging"])
  expect(page.locator("#env-attention-title")).to_have_text("Attention · 3")
  expect(page.locator("#env-good-title")).to_have_text("Ready · 2")
  shop = page.locator("#env-attention .nk-pane-row").nth(2)
  expect(shop.locator(".nk-pane-row-meta")).to_have_text("project/shop · never expires")
  expect(shop.locator(".nk-state-chip")).to_have_text("Failing")
  staging = page.locator("#env-good .nk-pane-row").nth(1)
  expect(staging.locator(".nk-pane-row-meta")).to_have_text("project/shop · never expires")
  # The numbers are the detail's (#3586): the line says what it serves and when it expires.
  billing = page.locator("#env-good .nk-pane-row").nth(0)
  expect(billing.locator(".nk-pane-row-meta")).to_have_text("organization/acme · never expires")
  expect(page.locator("#env-rows .nk-spark")).to_have_count(0)
  # The version is one of the item's facts (a line under its name before #2945) and its upgrade a notice of its header.
  head = page.locator("#env-one .nk-item-head")
  version = head.locator("#env-facts dd").nth(2)
  expect(head.locator("#env-facts dt").nth(2)).to_have_text("Kubernetes")
  expect(version).to_have_text("1.36.2")
  expect(head.locator("#env-upgrade")).to_be_visible()
  expect(head.locator("#env-upgrade")).to_contain_text("1.37.1")
  page.locator("#env-good a.nk-pane-row", has_text="staging").click()
  expect(page.locator("#env-name")).to_have_text("staging")
  expect(version).to_have_text("1.37.1")
  expect(head.locator("#env-upgrade")).to_be_hidden()
  page.locator("#env-good a.nk-pane-row", has_text="billing-dev").click()
  expect(page.locator("#env-name")).to_have_text("billing-dev")
  expect(version).to_have_text("—")
  expect(head.locator("#env-facts dd").nth(1)).to_have_text("—")
  expect(head.locator("#env-upgrade")).to_be_hidden()


def test_the_desktop_row_opens_its_environment_beside_the_list_and_the_url_follows(portal_page):
  opened, expect = portal_page
  page = desk(opened)
  link = page.locator("#env-good a.nk-pane-row", has_text="staging")
  assert link.get_attribute("href") == "#/environments/staging"
  # The whole row is the target, not only the name, up to the two actions the pointer shows over its end (#3586).
  cell = link.bounding_box()
  page.mouse.click(cell["x"] + cell["width"] - 100, cell["y"] + cell["height"] / 2)
  expect(page).to_have_url(re.compile(r"#/environments/staging$"))
  expect(page.locator("#env-name")).to_have_text("staging")
  expect(page.locator("#env-list")).to_be_visible()
  assert chosen(page) == ["#/environments/staging"]
  assert box(page, "#env-one")["x"] >= box(page, "#env-list")["x"] + box(page, "#env-list")["width"]
  expect(page.locator("#wl-title")).to_have_text("Workloads · 1")


def test_the_desktop_top_bar_has_the_wall_and_the_summary_the_refresh(portal_page):
  opened, expect = portal_page
  page = desk(opened)
  # The path (#2944): the screen, then the Environment open beside the list; the account is at the menu's foot.
  expect(page.locator("#app-subtitle")).to_have_text("Environments")
  expect(page.locator("#app-title")).to_have_text("shop-dev")
  expect(page.locator("#avatar")).to_be_hidden()
  # Live or Manual left the bar for the status bar's Live chip (#3153).
  wanted = ["#app-subtitle", "#app-title", "#env-wall-open"]
  boxes = [box(page, "#app-bar " + each) for each in wanted]
  middles = [each["y"] + each["height"] / 2 for each in boxes]
  assert max(middles) - min(middles) < 12, middles
  assert [each["x"] for each in boxes] == sorted(each["x"] for each in boxes)
  expect(page.locator(ENV_LINE)).to_be_visible()
  expect(page.locator("#env-mode-bar, #env-mode")).to_have_count(0)


def test_the_desktop_list_s_head_has_the_summary_the_filter_field_and_the_chips_with_counts(portal_page):
  """#2945: the list's head, top to bottom: the one-line summary, the filter field (always there; a round search at the end
  of the chips' line before it) and the chips, in reading order. The list is 340 px on every desktop, so the chips may wrap
  to a second row (owner, 2026-12-13, #3254: "Live" in place of "All" left them 3 px short of one row; pt-BR wrapped before)."""
  opened, expect = portal_page
  page = desk(opened)
  wanted = ['#env-chips [data-filter="all"]', '#env-chips [data-filter="attention"]', '#env-chips [data-filter="ready"]', '#env-chips [data-filter="expired"]']
  boxes = [box(page, each) for each in wanted]
  assert in_reading_order(boxes, rows=2), boxes
  assert box(page, "#env-summary")["y"] < box(page, "#env-find")["y"] < boxes[0]["y"]
  expect(page.locator("#env-list .nk-icon-button, #env-list .nk-search")).to_have_count(0)
  expect(page.locator("#env-chips [data-filter] .nk-chip-count")).to_have_text(["5", "3", "2", "0"])
  page.locator("#env-find").click()
  expect(page.locator("#env-find")).to_be_focused()
  page.locator("#env-find").fill("DEV")
  expect(page.locator("#env-rows .nk-pane-row-name")).to_have_text(["shop-dev", "billing-dev"])
  # The chips count what the filter leaves, and stay beside it.
  expect(page.locator("#env-chips [data-filter] .nk-chip-count")).to_have_text(["2", "1", "1", "0"])
  expect(page.locator("#env-chips")).to_be_visible()
  # Escape empties the field; the chips filter again.
  page.locator("#env-find").press("Escape")
  expect(page.locator("#env-find")).to_have_value("")
  page.locator('#env-chips [data-filter="attention"]').click()
  expect(page.locator("#env-rows .nk-pane-row-name")).to_have_text(["old-pr", "pr-2291", "shop-dev"])


def test_the_desktop_says_live_in_the_status_bar_and_manual_s_changes_at_the_bottom_of_the_list(portal_page):
  opened, expect = portal_page
  page = desk(opened, clock=True)
  expect(page.locator("#shell-live")).to_have_text("Live")
  expect(page.locator("#env-live")).to_be_hidden()
  open_env_menu(page, expect)
  page.locator(".nk-menu [data-id='manual']").click()
  expect(page.locator("#shell-live")).to_have_text("Manual")
  page.stand.api["/v1/environment/environments"] = (200, {"items": [environment("pr-2300", "Pending")]})
  page.clock.fast_forward(31000)
  expect(page.locator("#env-pending")).to_contain_text("changes")
  expect(page.locator("#env-live #env-pending")).to_have_count(1)
  live, listing = box(page, "#env-live"), box(page, "#env-list")
  assert listing["x"] <= live["x"] and live["x"] + live["width"] <= listing["x"] + listing["width"] + 1
  assert live["y"] >= box(page, "#env-good .nk-swipe:last-child .nk-pane-row")["y"]


def test_the_desktop_keeps_the_expired_ones_behind_their_chip_and_dims_them(portal_page):
  """#2945: the Expired chip, the last of the list's chips, shows the expired ones ("Show 2 expired" under the list before it)."""
  opened, expect = portal_page
  page = desk(opened, api=desktop_api(expired_and_rejected()))
  names = page.locator("#env-rows .nk-pane-row-name")
  expect(names).to_have_text(["pr-2291", "shop-dev", "billing-dev", "staging"])
  expect(page.locator("#env-fold")).to_have_count(0)
  chip = page.locator('#env-chips [data-filter="expired"]')
  expect(chip).to_have_text("Expired2")
  # After Ready in reading order: beside it, or first on the chips' second row (#3254).
  assert in_reading_order([box(page, '#env-chips [data-filter="ready"]'), box(page, '#env-chips [data-filter="expired"]')], rows=2)
  chip.click()
  expect(names).to_have_text(["demo", "trial-ana"])
  expect(page.locator("#env-expired .nk-pane-row[data-dim]")).to_have_count(2)
  expect(page.locator("#env-expired .nk-state-chip")).to_have_text(["Expired", "Expired"])
  # The item chosen stays beside the list while the chip shows other rows.
  expect(page.locator("#env-name")).to_have_text("shop-dev")
  page.locator('#env-chips [data-filter="all"]').click()
  expect(names).to_have_count(4)


@pytest.mark.parametrize("width", [340, 360, 390, 412])
def test_a_phone_has_no_table_and_keeps_its_list_alone(portal_page, width):
  opened, expect = portal_page
  page = environments(home(opened([], width=width, api=desktop_api())))
  expect(page.locator("#env-table")).to_have_count(0)
  expect(page.locator("#env-attention .nk-pane-row-name")).to_have_text(["old-pr", "pr-2291", "shop-dev"])
  expect(page.locator("#env-one")).to_be_hidden()
  expect(page.locator("#env-find")).to_be_visible()
  expect(page.locator("#env-wall-open")).to_be_hidden()
  expect(page.locator("#shell-live")).to_have_text("Live")
  assert page.evaluate("location.hash") == "#/environments"


def test_crossing_840_swaps_the_list_alone_and_the_split(portal_page):
  """#2945: the Split's own width decides (748 px, a window of 840 px), where 1280 px of the window did before; the wall's
  button keeps its 1280 px."""
  opened, expect = portal_page
  page = desk(opened, (1280, 720))
  expect(page.locator("#env-list")).to_be_visible()
  expect(page.locator("#env-one")).to_be_visible()
  expect(page.locator("#env-wall-open")).to_be_visible()
  page.set_viewport_size({"width": 1279, "height": 720})
  expect(page.locator("#env-one")).to_be_visible()
  expect(page.locator("#env-wall-open")).to_be_hidden()
  page.set_viewport_size({"width": 839, "height": 720})
  expect(page.locator("#env-one")).to_be_hidden()
  expect(page.locator("#env-list")).to_be_visible()
  expect(page.locator("#env-attention")).to_be_visible()
  page.set_viewport_size({"width": 840, "height": 720})
  expect(page.locator("#env-one")).to_be_visible()
  expect(page.locator("#env-list")).to_be_visible()
  expect(page.locator("#env-name")).to_have_text("shop-dev")


# The shell (#2944): the menu, pinned or away behind its button (#3787), the thin top bar, the tabs row and the status bar; the
# window is one grid and the content scrolls in its own area. The window's width alone gives the menu's place.
SIX = [*PRESENTATIONS, TIDE, USAGE, *MORE]


def rect(page, selector):
  return page.locator(selector).bounding_box()


def menu_width(page, width, timeout_ms=3000):
  """Waits for the menu to reach a width (pinning is a short transition), polling from Python (the CSP refuses an eval)."""
  settled(page, lambda box: abs(box["width"] - width) < 1, timeout_ms)
  return rect(page, "#tabs")


@pytest.mark.parametrize("width", [600, 900, 999, 1000, 1440])
@pytest.mark.parametrize("items", [[*PRESENTATIONS, TIDE, USAGE], SIX], ids=["four", "seven"])
def test_from_600_px_the_menu_is_pinned_or_away_whatever_the_count_of_destinations(portal_page, width, items):
  """#3787: no rail of icons. Pinned, 244 px beside the content; away, the content has the whole width. What the button does and
  what is kept is test_portal_menu_panels_browser.py's."""
  opened, expect = portal_page
  page = opened(items, width=width, height=900)
  first, other = ("pinned", "away") if width >= 1000 else ("away", "pinned")
  for place in (first, other):
    expect(page.locator("html")).to_have_attribute("data-menu", place)
    menu = menu_width(page, 244)
    assert menu["x"] == 0 and menu["y"] == 0 and menu["height"] == pytest.approx(870, abs=1)
    assert page.evaluate("window.nereusNav.place()") == place
    page.wait_for_timeout(300)
    assert rect(page, "main.card")["x"] == pytest.approx(244 if place == "pinned" else 0, abs=1)
    # Never the drawer nor its button, however many destinations.
    expect(page.locator("#menu")).to_be_hidden()
    expect(page.locator("#tabs button[data-area]:visible")).to_have_count(2 if place == "pinned" else 0)
    shot(page, f"shell-{width}-{place}-{len(items)}")
    page.locator("#menu-pin").click()
    page.mouse.move(width - 40, 700)


def test_a_pinned_menu_has_its_head_its_areas_and_its_foot(portal_page):
  opened, expect = portal_page
  page = opened(SIX, width=1440, height=900)
  menu_width(page, 244)
  expect(page.locator("#tabs .drawer-product")).to_be_visible()
  expect(page.locator("#drawer-instance")).to_have_text("nereus-local")
  expect(page.locator("#menu-name")).to_be_visible()
  expect(page.locator("#menu-email")).to_have_text("ana@example.com")
  # An area is a row: the icon and the name side by side.
  icon, label = rect(page, '#tabs [data-area="platform"] .indicator'), rect(page, '#tabs [data-area="platform"] .label')
  assert label["x"] >= icon["x"] + icon["width"] and abs((label["y"] + label["height"] / 2) - (icon["y"] + icon["height"] / 2)) <= 2
  cut = page.evaluate("[...document.querySelectorAll('#tabs .label')].filter((e) => e.offsetParent && e.scrollWidth > e.clientWidth + 1).map((e) => e.textContent)")
  assert cut == []


@pytest.mark.parametrize("scheme", ["dark", "light"])
def test_at_390_px_the_menu_is_a_64_px_bar_at_the_bottom_under_the_status_line(portal_page, scheme):
  opened, expect = portal_page
  page = opened([*PRESENTATIONS, TIDE, USAGE], scheme=scheme)
  assert page.evaluate("window.nereusNav.place()") == "bar"
  bar, status, top = rect(page, "#tabs"), rect(page, "#status-bar"), rect(page, "#app-bar")
  assert bar["x"] == 0 and bar["width"] == pytest.approx(390, abs=1) and bar["height"] == pytest.approx(64, abs=1) and bar["y"] + bar["height"] == pytest.approx(844, abs=1)
  # The status line sits just above the bottom bar, never at the top centre (the front camera).
  assert status["height"] == pytest.approx(26, abs=1) and status["y"] + status["height"] == pytest.approx(bar["y"], abs=1)
  # Option G (#3323): the path's row (the avatar here, no Organization) over the title's row.
  assert top["y"] == 0 and top["height"] == pytest.approx(48 + 56 + 1, abs=1)
  # The foot of the menu (Settings, the account) and its head are a computer's: on a phone the avatar stays in the top bar.
  expect(page.locator("#menu-foot")).to_be_hidden()
  expect(page.locator("#tabs .drawer-head")).to_be_hidden()
  expect(page.locator("#avatar")).to_be_visible()
  expect(page.locator("#status-bar .status-end")).to_be_hidden()
  shot(page, f"shell-390-{scheme}")


def test_the_top_bar_is_56_px_and_says_the_path_and_the_account_is_at_the_menu_s_foot(portal_page):
  opened, expect = portal_page
  page = opened([*PRESENTATIONS, TIDE, USAGE], width=1440, height=900)
  menu_width(page, 244)
  top = rect(page, "#app-bar")
  # One bar of 56 px with its line (#4691); with no Organization in /v1/me it starts with the path.
  assert top["x"] == pytest.approx(244, abs=1) and top["y"] == 0 and top["height"] == pytest.approx(56, abs=0.5) and top["x"] + top["width"] == pytest.approx(1440, abs=1)
  # The path: the screen and, with an item chosen (a desktop's home shows its first Nereid beside the list), the item after it.
  expect(page.locator("#app-subtitle")).to_have_text("Status")
  expect(page.locator("#app-title")).to_have_text("flux")
  parent, sep, here = rect(page, "#app-subtitle"), rect(page, "#app-bar .app-sep"), rect(page, "#app-title")
  assert parent["x"] < sep["x"] < here["x"] and abs(parent["y"] - here["y"]) <= 1
  through_the_menu(page, "ideas")
  expect(page.locator("#app-title")).to_have_text("Tide")
  expect(page.locator("#app-subtitle")).to_be_hidden()
  expect(page.locator("#app-bar .app-sep")).to_be_hidden()
  # The search (#2953), at the bar's end.
  assert page.locator("#app-search").count() == 1
  # From 600 px the account is the menu's foot (#4374); the avatar leaves the top bar.
  expect(page.locator("#avatar")).to_be_hidden()
  account, menu = rect(page, "#menu-account"), rect(page, "#tabs")
  assert account["y"] + account["height"] == pytest.approx(menu["y"] + menu["height"], abs=1)
  expect(page.locator("#menu-settings .label")).to_have_text("Settings")
  expect(page.locator("#menu-avatar-face")).to_have_text("AE")
  # Its menu's Settings opens the profile's Preferences (#4373), Your profile the hub (#2952).
  open_account(page)
  page.locator("#menu-settings").click()
  expect(page.locator("#profile-title")).to_have_text("Preferences")
  expect(page.locator("#menu-settings")).to_have_attribute("aria-current", "page")
  open_profile(page)
  expect(page.locator("#profile")).to_be_visible()
  expect(page.locator("#menu-profile")).to_have_attribute("aria-current", "page")
  expect(page.locator("#menu-settings")).not_to_have_attribute("aria-current", "page")
  # The hub opens with You beside it (#4373).
  expect(page.locator("#app-title")).to_have_text("You")


def test_a_reef_s_tabs_sit_in_one_42_px_row_under_the_top_bar_at_the_left(portal_page):
  opened, expect = portal_page
  page = opened([*PRESENTATIONS, TIDE, USAGE], width=1440, height=900)
  menu_width(page, 244)
  through_the_menu(page, "presentations")
  row, top = rect(page, "#reef-tabs"), rect(page, "#app-bar")
  assert row["y"] == pytest.approx(top["y"] + top["height"], abs=1) and row["height"] == pytest.approx(42, abs=1)
  assert row["x"] == pytest.approx(244, abs=1) and row["x"] + row["width"] == pytest.approx(1440, abs=1)
  # At the left, each as wide as its name asks: never stretched across the window.
  first, last = rect(page, '#reef-tabs [role=tab] >> nth=0'), rect(page, '#reef-tabs [role=tab] >> nth=1')
  assert first["x"] <= 244 + 24 and last["x"] + last["width"] < 244 + 400
  # Under the row's line.
  assert rect(page, "main.card")["y"] == pytest.approx(row["y"] + row["height"] + 1, abs=1)
  # A reef of one screen has no row, and the content takes its room.
  through_the_menu(page, "ideas")
  expect(page.locator("#reef-tabs")).to_be_hidden()
  assert rect(page, "main.card")["y"] == pytest.approx(56, abs=0.5)


@pytest.mark.parametrize("locale,language", [("en-US", "English"), ("pt-BR", "Português")])
def test_one_status_bar_across_the_window_says_live_the_instance_and_the_language(portal_page, locale, language):
  opened, expect = portal_page
  page = opened([*PRESENTATIONS, TIDE, USAGE], width=1440, height=900, locale=locale)
  bar = rect(page, "#status-bar")
  assert bar["x"] == 0 and bar["width"] == pytest.approx(1440, abs=1) and bar["height"] == pytest.approx(30, abs=1) and bar["y"] + bar["height"] == pytest.approx(900, abs=1)
  # Live and the time of the last update at the left: the home screen reads the status every 30 seconds.
  expect(page.locator("#shell-live")).to_be_visible()
  expect(page.locator("#shell-live")).to_have_text("Live" if locale == "en-US" else "Ao vivo")
  expect(page.locator("#shell-updated")).to_have_text(re.compile(r"^(updated|atualizado às) \d\d:\d\d( [AP]M)?$"))
  assert rect(page, "#shell-live")["x"] < 40
  # The instance and the language at the right: the instance opens the profile (#2952), the language its setting in Preferences
  # (#4373). The theme is in the account's menu alone (#4374).
  expect(page.locator("#shell-instance")).to_have_text("nereus-local")
  expect(page.locator("#shell-language")).to_have_text(language)
  end = rect(page, "#shell-language")
  assert end["x"] + end["width"] <= 1440 and end["x"] + end["width"] >= 1440 - 24
  page.locator("#shell-instance").click()
  expect(page.locator("#profile")).to_be_visible()
  assert at_hash(page) == "#/profile"
  page.locator("#shell-language").click()
  expect(page.locator("#profile-title")).to_have_text("Preferences" if locale == "en-US" else "Preferências")
  assert at_hash(page) == "#/profile/preferences/language"
  # A reef's screen that declares no live state (#2948) leaves the bar's left empty.
  through_the_menu(page, "ideas")
  expect(page.locator("#shell-live")).to_be_hidden()
  expect(page.locator("#shell-updated")).to_be_hidden()
  expect(page.locator("#shell-instance")).to_be_visible()


@pytest.mark.parametrize("width,height", [(390, 844), (900, 800), (1440, 900)])
def test_the_content_scrolls_in_its_own_area_never_the_page(portal_page, width, height):
  opened, expect = portal_page
  many = {**STATUS, "items": [CORE_ROW, *[row(f"reef-{n}", f"nereid-{n}") for n in range(60)]]}
  page = opened([*PRESENTATIONS, TIDE, USAGE], width=width, height=height, status=(200, many))
  page.locator("#good .nk-pane-row").nth(40).wait_for(state="attached")
  found = page.evaluate("""() => {
    // The home is a Split (#2947) whose list scrolls on its own inside the content's area.
    const main = document.getElementById('status-rows');
    main.scrollTop = 400;
    return {
      page: document.documentElement.scrollHeight > innerHeight || document.body.scrollHeight > innerHeight,
      wide: document.documentElement.scrollWidth > innerWidth,
      scrolled: main.scrollTop,
      top: document.getElementById('app-bar').getBoundingClientRect().y,
      foot: document.getElementById('status-bar').getBoundingClientRect().bottom,
      menu: document.getElementById('tabs').getBoundingClientRect().bottom,
    };
  }""")
  bottom = height if width < 600 else height - 30
  assert found == {"page": False, "wide": False, "scrolled": 400, "top": 0, "foot": height if width >= 600 else height - 64, "menu": bottom}


@pytest.mark.parametrize("width", [340, 360, 390, 412])
@pytest.mark.parametrize("locale", ["pt-BR", "en-US"])
@pytest.mark.parametrize("items", [[*PRESENTATIONS, TIDE, USAGE], SIX], ids=["bar", "drawer"])
def test_no_control_of_the_shell_passes_its_bar_s_edge_on_a_phone(portal_page, width, locale, items):
  """docs/agent/decks.md, Screens on a phone: every control of the top bar, the tabs row, the status line and the bottom bar
  measured in both languages at 340 to 412 px, on the Environments' list (the top bar with the most actions) and on a reef
  with tabs; nothing live at the top centre."""
  opened, expect = portal_page
  page = opened(items, width=width, locale=locale, api=ENVIRONMENTS)
  measure = """() => {
    const out = [];
    for (const bar of document.querySelectorAll('#app-bar, #reef-tabs, #status-bar, #tabs')) {
      const edge = bar.getBoundingClientRect();
      if (!bar.offsetParent || edge.right <= 0) continue;
      for (const control of bar.querySelectorAll('button, a, h1, p, span, .label')) {
        const box = control.getBoundingClientRect();
        if (!box.width || !control.offsetParent) continue;
        if (box.left < edge.left - 0.5 || box.right > edge.right + 0.5 || box.top < edge.top - 0.5 || box.bottom > edge.bottom + 0.5) out.push(bar.id + ' ' + (control.id || control.className || control.textContent));
        if ((control.matches('.label, #app-title') || control.closest('#reef-tabs')) && control.scrollWidth > control.clientWidth + 1) out.push('cut ' + control.textContent);
      }
    }
    const status = document.getElementById('status-bar').getBoundingClientRect();
    return { out, scroll: document.documentElement.scrollWidth > innerWidth, statusTop: status.top > innerHeight / 2 };
  }"""
  page.locator('#tabs [data-tab="environments"]').wait_for(state="attached")
  through_the_menu(page, "environments")
  page.locator("#env-rows:not([hidden])").wait_for()
  if len(items) > 5:
    settled(page, lambda box: box["x"] + box["width"] <= 0)
  assert page.evaluate(measure) == {"out": [], "scroll": False, "statusTop": True}
  through_the_menu(page, "presentations")
  if len(items) > 5:
    settled(page, lambda box: box["x"] + box["width"] <= 0)
  expect(page.locator("#reef-tabs")).to_be_visible()
  assert page.evaluate(measure) == {"out": [], "scroll": False, "statusTop": True}


def test_a_window_that_changes_width_moves_the_menu_with_no_reload(portal_page):
  """The four widths are one layout (#2944): a window dragged narrower or wider moves the menu, and its areas follow."""
  opened, expect = portal_page
  page = opened(SIX, width=1440, height=900)
  menu_width(page, 244)
  page.set_viewport_size({"width": 900, "height": 900})
  expect(page.locator("html")).to_have_attribute("data-menu", "away")
  # Under 600 px, seven destinations are the drawer behind the menu button, off screen until it opens, with its areas.
  page.set_viewport_size({"width": 390, "height": 844})
  settled(page, lambda box: box["x"] + box["width"] <= 0)
  expect(page.locator("#menu")).to_be_visible()
  # The account is at the drawer's foot, so the bar's top row keeps its room for the context (#3323).
  expect(page.locator("#avatar")).to_be_hidden()
  page.locator("#menu").click()
  settled(page, lambda box: box["x"] == 0)
  expect(page.locator("#tabs button[data-area]").first).to_be_visible()
  # Wider again with the drawer open: it closes, its scrim goes, and the menu is pinned as the person left it.
  page.set_viewport_size({"width": 1440, "height": 900})
  menu_width(page, 244)
  expect(page.locator("#scrim")).to_be_hidden()
  expect(page.locator("#tabs")).not_to_have_attribute("data-open", "")
  expect(page.locator("#tabs button[data-area]").first).to_be_visible()


# The mockup's primary and its on-primary (pattern-v2.html), the kit's --md-sys-color-primary and on-primary.
PRIMARY = {"dark": (rgb("#4CDADA"), rgb("#003737")), "light": (rgb("#006A6A"), rgb("#FFFFFF"))}


@pytest.mark.parametrize("width,height,scheme,place", [(1440, 900, "dark", "pinned"), (900, 900, "light", "away"), (390, 844, "dark", "bar")])
def test_a_destinations_count_has_the_mockups_colour_and_shape(portal_page, width, height, scheme, place):
  """The owner, 2026-12-08: the count follows the mockup (#2944), primary on both themes, no longer the red of #2666."""
  opened, expect = portal_page
  page = opened([*PRESENTATIONS, TIDE], width=width, height=height, scheme=scheme)
  through_the_menu(page, "ideas")
  page.locator("nereus-tide").wait_for(state="attached")
  page.evaluate("document.querySelector('nereus-tide').dispatchEvent(new CustomEvent('nereus-count', { detail: { count: 3 } }))")
  count = page.locator('#tabs [data-tab="ideas"] .count')
  expect(count).to_have_text("3")
  # The count pops when it changes: measure it once that is over.
  count.evaluate("e => Promise.all(e.getAnimations().map((one) => one.finished))")
  style = count.evaluate("e => { const s = getComputedStyle(e); return [s.backgroundColor, s.color, s.fontSize, s.fontWeight, s.lineHeight, s.borderRadius, s.minWidth]; }")
  assert style == [*PRIMARY[scheme], "10px", "700", "16px", "8px", "16px"]
  if place != "bar":
    # In its area's panel (#3787): it pops once, when first seen, and is still when the panel opens again.
    open_menu(page)
    area = page.locator('#tabs button[data-area="platform"]')
    expect(count).to_be_visible()
    expect(count).not_to_have_class(re.compile("pop"))
    area.click()
    expect(count).to_be_hidden()
    area.click()
    expect(count).to_be_visible()
    playing = count.evaluate("e => e.getAnimations().length")
    assert playing == 0
  mark, icon, row = rect(page, '#tabs [data-tab="ideas"] .count'), rect(page, '#tabs [data-tab="ideas"] .indicator svg'), rect(page, '#tabs [data-tab="ideas"]')
  assert mark["height"] == pytest.approx(16, abs=0.5)
  if place != "bar":
    # At the end of the row, in the row's middle.
    assert mark["x"] + mark["width"] == pytest.approx(row["x"] + row["width"] - 12, abs=2)
    assert mark["y"] + mark["height"] / 2 == pytest.approx(row["y"] + row["height"] / 2, abs=1)
  else:
    # On the icon's top corner: it starts 8 px right of the icon's middle and reaches above its top.
    assert mark["x"] == pytest.approx(icon["x"] + icon["width"] / 2 + 8, abs=1)
    assert mark["y"] < icon["y"] < mark["y"] + mark["height"]


def test_the_open_drawer_and_its_scrim_cover_the_fab(portal_page):
  """#3253, Material 3: a modal drawer and its scrim sit above all content, the shell's FAB included."""
  opened, expect = portal_page
  page = opened([*PRESENTATIONS, TIDE, USAGE, *MORE])
  page.evaluate("document.getElementById('shell-fab-zone').hidden = false")
  settled(page, lambda box: box["x"] + box["width"] <= 0)
  page.locator("#menu").click()
  settled(page, lambda box: box["x"] == 0)
  fab = page.locator("#shell-fab").bounding_box()
  top = page.evaluate("([x, y]) => document.elementFromPoint(x, y).closest('#shell-fab-zone') === null", [fab["x"] + fab["width"] / 2, fab["y"] + fab["height"] / 2])
  assert top, "the FAB draws above the open drawer or its scrim"
