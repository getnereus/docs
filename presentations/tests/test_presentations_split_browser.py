"""The presentations reef on the kit's Split frame (#2949, the portal's redesign #2942), in headless Chromium inside the real
portal (index.html, app.js, kit.css, split.js, app.css) under its exact policy, signed in through the stand-in of
oidc-client-ts, with leagore's real drive.js, decks.js, staff.js and frame.js on a stand-in API with fixed data. The reef's
three screens stay the shell's tabs row (#2948); each is a list beside its chosen item: Sessions and Staff open with their
first row chosen, Decks with nothing chosen; the close button leaves nothing chosen, the whole-width button folds the list
away, the shell's FAB holds the screen's main action (#3153) (New session, Import deck, none on Staff). On a phone one pane
shows at a time and a Session driven there keeps its full-screen controls. Set NEREUS_SHOTS to a folder to keep the
screenshots. Skips when there is no browser."""
import http.server
import json
import os
import pathlib
import threading

import pytest

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parents[2]
UI = REPO / "controllers" / "leagore" / "ui"


def load(name, path):
  import importlib.machinery
  import importlib.util
  loader = importlib.machinery.SourceFileLoader(name, str(path))
  module = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
  loader.exec_module(module)
  return module


navigation = load("portal_navigation_browser", HERE / "test_portal_navigation_browser.py")
portal = navigation.portal

ITEMS = [
  {"reef": "presentations", "tab": "Sessions", "element": "nereus-presentations-drive", "module": "drive.js", "icon": "presentation"},
  {"reef": "presentations", "tab": "Decks", "element": "nereus-presentations-decks", "module": "decks.js", "icon": "folder"},
  {"reef": "presentations", "tab": "Staff", "element": "nereus-presentations-staff", "module": "staff.js", "icon": "groups"},
]
SLIDES = [{"name": f"slide-{n}", "title": f"Slide {n + 1}", "message": f"Message {n + 1}"} for n in range(4)]
SESSIONS = [
  {"metadata": {"name": "platform-day"}, "spec": {"presentation": "storytelling", "talk": "30m"}, "status": {"code": "VKQR", "step": 1, "slides": 4}},
  {"metadata": {"name": "developer-control-1"}, "spec": {"presentation": "developer-control", "talk": "30m"},
   "status": {"code": "34CW", "step": 3, "slides": 4, "ended": "2026-12-01T10:30:00Z"}},
  {"metadata": {"name": "storytelling-rehearsal"}, "spec": {"presentation": "storytelling", "talk": "5m", "rehearsal": True},
   "status": {"step": 3, "slides": 4, "ended": "2026-11-30T10:00:00Z"}},
]
DECKS = [
  {"metadata": {"name": "developer-control"}, "spec": {"description": "How a developer takes control of the platform"},
   "status": {"revision": "sha256:989c915a0b1c2d3e4f", "slides": 127}},
  {"metadata": {"name": "idp-direction"}, "spec": {}, "status": {"revision": "sha256:f653b7b70b1c2d3e4f", "slides": 15}},
  {"metadata": {"name": "storytelling"}, "spec": {}, "status": {"revision": "sha256:c52658720b1c2d3e4f", "slides": 141}},
]
STAFF = [
  {"metadata": {"name": "platform-day"}, "spec": {"presentation": "storytelling", "talk": "30m"}, "status": {"step": 1, "slides": 4}},
  {"metadata": {"name": "developer-control-1"}, "spec": {"presentation": "developer-control", "talk": "30m"}, "status": {"step": 3, "slides": 4, "ended": "2026-12-01T10:30:00Z"}},
]


def detail(name):
  """A Session's answer for the drive screen: no page for the engine, so the screen keeps its buttons."""
  item = next(each for each in SESSIONS if each["metadata"]["name"] == name)
  status = item["status"]
  state = {"code": status.get("code", ""), "session": name, "presentation": item["spec"]["presentation"], "step": status["step"], "steps": 4,
           "sequence": 0, "slide": SLIDES[status["step"]], **({"ended": status["ended"]} if "ended" in status else {})}
  follow = {"follow": f"/p/{status['code']}"} if "code" in status else {}
  return {"object": item, "state": state, "followers": 3, "live": "ended" not in status, "slides": SLIDES, **follow}


def staff_view(name):
  """A Session's staff view: ten minutes into a 30-minute talk, on its second slide."""
  item = next(each for each in STAFF if each["metadata"]["name"] == name)
  ended = item["status"].get("ended")
  return {
    "session": name, "presentation": item["spec"]["presentation"], "now": "2026-12-01T14:10:00.000Z", "slides": SLIDES,
    "state": {"step": item["status"]["step"], "steps": 4, "slide": SLIDES[item["status"]["step"]], "talk": 1800, "questions": 600,
              "started": "2026-12-01T14:00:00Z", "moved": "2026-12-01T14:09:50Z", "ended": ended, "rehearsal": False, "questions_open": None, "times": []},
    "pace": None, "thermometer": {"on": False}, "questions": [], "warning": {"waiting": 0, "tooMany": False},
  }


class Stand:
  """The portal's files, leagore's screens and the presentations routes they read. `hold` keeps every list's answer until
  it is set, so the loading state stays on screen."""

  def __init__(self, hold=False):
    files = portal.files()
    self.calls = []
    # A DELETE's answer by path, (status, body), for a refusal (#3228).
    self.refusals = {}
    self.release = threading.Event()
    if not hold:
      self.release.set()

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
        path = self.path.split("?")[0]
        js = "text/javascript; charset=utf-8"
        stand.calls.append(path)
        lists = {"/v1/presentations/sessions": SESSIONS, "/v1/presentations/presentations": DECKS, "/v1/presentations/staff": STAFF}
        sessions = {f"/v1/presentations/sessions/{each['metadata']['name']}": each["metadata"]["name"] for each in SESSIONS}
        followed = {f"/v1/presentations/sessions/{each['metadata']['name']}/staff": each["metadata"]["name"] for each in STAFF}
        if path == "/vendor/oidc-client-ts-3.5.0.min.js":
          self.secure(200, js, navigation.OIDC.encode())
        elif path == "/config.json":
          self.json(200, {"issuer": "https://auth.example.com/realms/nereus", "clientId": "nereus-portal", "publicUrl": "https://portal.example.com"})
        elif path == "/v1/me":
          self.json(200, {"sub": "u1", "user": "ana", "name": "Ana Example", "email": "ana@example.com"})
        elif path == "/v1/screens":
          self.json(200, {"items": ITEMS})
        elif path.startswith("/reefs/presentations/ui/") and (UI / path.rsplit("/", 1)[1]).is_file():
          name = path.rsplit("/", 1)[1]
          self.secure(200, js if name.endswith(".js") else "text/css; charset=utf-8", (UI / name).read_bytes())
        elif path in lists:
          stand.release.wait(30)
          self.json(200, {"items": lists[path]})
        elif path in sessions:
          self.json(200, detail(sessions[path]))
        elif path in followed:
          self.json(200, staff_view(followed[path]))
        elif path == "/v1/presentations/handovers":
          self.json(200, {"items": []})
        elif path == "/sw.js":
          self.secure(404, "text/plain", b"no worker on the stand\n")
        elif path in files:
          self.secure(200, portal.content_type(files[path]), files[path].read_bytes())
        else:
          self.json(404, {})

      def do_POST(self):
        stand.calls.append(("POST", self.path))
        self.json(405, {})

      def do_DELETE(self):
        # A deck's Delete and a Session's End session (#3228): recorded, answered as `refusals` says, else deleted.
        stand.calls.append(("DELETE", self.path))
        code, body = stand.refusals.get(self.path, (200, {"result": "deleted"}))
        self.json(code, body)

    stand = self
    self.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    self.server.daemon_threads = True
    self.url = f"http://127.0.0.1:{self.server.server_port}"
    threading.Thread(target=self.server.serve_forever, daemon=True).start()

  def close(self):
    self.release.set()
    self.server.shutdown()


@pytest.fixture
def screen():
  """Opens the portal on one of the reef's screens (its tab's index) at a size, a scheme and a language; at the end: no page
  error, no CSP violation, no request to another origin."""
  pytest.importorskip("playwright")
  from playwright import sync_api
  stands, checks = [], []
  with sync_api.sync_playwright() as playwright:
    browser = navigation.chromium(playwright)

    def opened(tab=0, width=1440, height=900, scheme="light", locale="en-US", prefs=None, **stand_options):
      stand = Stand(**stand_options)
      stands.append(stand)
      page = browser.new_context(viewport={"width": width, "height": height}, color_scheme=scheme, locale=locale, reduced_motion="reduce").new_page()
      errors, outside = [], []
      page.add_init_script(navigation.LISTENER)
      # Settings kept on this device (#2951): Density and Open the first item.
      if prefs:
        page.add_init_script(f"for (const [key, value] of Object.entries({json.dumps(prefs)})) localStorage.setItem(key, value);")
      page.on("pageerror", lambda error: errors.append(str(error)))
      page.on("request", lambda request: None if request.url.startswith((stand.url, "blob:")) else outside.append(request.url))
      page.goto(stand.url + "/")
      destination = page.locator('#tabs [data-tab="presentations"]')
      destination.wait_for(state="attached")
      navigation.through_the_menu(page, "presentations")
      if tab:
        page.locator("#reef-tabs [role=tab]").nth(tab).click()
      checks.append((page, errors, outside))
      return stand, page

    yield opened, sync_api.expect
    for page, errors, outside in checks:
      assert page.evaluate("window.__csp") == []
      assert errors == [] and outside == []
    browser.close()
  for stand in stands:
    stand.close()


def shot(page, name):
  folder = os.environ.get("NEREUS_SHOTS")
  if folder:
    pathlib.Path(folder).mkdir(parents=True, exist_ok=True)
    page.wait_for_timeout(400)
    page.screenshot(path=str(pathlib.Path(folder) / f"{name}.png"))


def host(page, element):
  return page.locator(element)


def test_the_reef_s_screens_stay_the_tabs_row_and_each_is_a_split_frame(screen):
  opened, expect = screen
  _, page = opened(0)
  expect(page.locator("#reef-tabs [role=tab]")).to_have_text(["Sessions", "Decks", "Staff"])
  for index, element in enumerate(["nereus-presentations-drive", "nereus-presentations-decks", "nereus-presentations-staff"]):
    page.locator("#reef-tabs [role=tab]").nth(index).click()
    expect(page.locator(element)).to_have_attribute("data-frame", "split")
    expect(page.locator(f"{element} .nk-split")).to_be_visible()
    expect(page.locator(f"{element} .nk-split")).to_have_attribute("data-panes", "two")


def test_sessions_opens_its_first_session_beside_the_list_with_its_facts_and_new_session_as_the_main_action(screen):
  opened, expect = screen
  _, page = opened(0)
  drive = "nereus-presentations-drive"
  expect(page.locator(f"{drive} [data-role=session][aria-current=true]")).to_contain_text("platform-day")
  expect(page.locator(f"{drive} .nk-pane-summary")).to_contain_text("1 live")
  expect(page.locator(f"{drive} .nk-chip")).to_have_text(["All3", "Live1", "Ended2"])
  expect(page.locator(f"{drive} .nk-item-head .nk-item-title")).to_contain_text("platform-day")
  expect(page.locator(f"{drive} .nk-facts dt")).to_have_text(["Deck", "Planned", "Code", "Slides"])
  expect(page.locator(f"{drive} .nk-facts dd")).to_have_text(["storytelling", "30 min", "VKQR", "4"])
  expect(page.locator(f"{drive} [data-role=back]")).to_be_hidden()
  expect(page.locator(f"{drive} [data-role=next]")).to_be_visible()
  expect(page.locator("#app-title")).to_have_text("platform-day")
  expect(page.locator("#app-back")).to_be_hidden()
  expect(page.locator("#shell-fab")).to_have_attribute("aria-label", "New session")
  shot(page, "sessions-chosen-1440")
  page.locator("#shell-fab").click()
  expect(page.locator(f"{drive} dialog.sheet[open]")).to_be_visible()


def test_sessions_close_leaves_nothing_chosen_and_a_row_chooses_again(screen):
  opened, expect = screen
  _, page = opened(0)
  drive = "nereus-presentations-drive"
  expect(page.locator(f"{drive} .nk-item-head")).to_be_visible()
  page.locator(f"{drive} .nk-item-close").click()
  expect(page.locator(f"{drive} .nk-nothing")).to_be_visible()
  expect(page.locator(f"{drive} .nk-nothing h2")).to_have_text("No Session chosen")
  expect(page.locator(f"{drive} .nk-nothing .nk-tile-value")).to_have_text(["3", "1", "2"])
  expect(page.locator(f"{drive} [data-role=session][aria-current=true]")).to_have_count(0)
  shot(page, "sessions-none-1440")
  page.locator(f"{drive} [data-role=session]").filter(has_text="developer-control-1").click()
  expect(page.locator(f"{drive} .nk-item-head .nk-item-title")).to_contain_text("developer-control-1")
  expect(page.locator(f"{drive} .nk-item-head .nk-item-state")).to_have_text("Ended")
  # A click on the chosen row leaves nothing chosen again.
  page.locator(f"{drive} [data-role=session]").filter(has_text="developer-control-1").click()
  expect(page.locator(f"{drive} .nk-nothing")).to_be_visible()


def test_sessions_filter_and_chips_narrow_the_list(screen):
  opened, expect = screen
  _, page = opened(0)
  drive = "nereus-presentations-drive"
  page.locator(f"{drive} .nk-chip").filter(has_text="Ended").click()
  expect(page.locator(f"{drive} [data-role=session]")).to_have_count(2)
  page.locator(f"{drive} [data-role=split-find]").fill("rehearsal")
  expect(page.locator(f"{drive} [data-role=session]")).to_have_count(1)
  page.locator(f"{drive} [data-role=split-find]").fill("nothing-like-this")
  expect(page.locator(f"{drive} .nk-pane-none")).to_have_text("No Session matches")


def test_the_whole_width_folds_the_list_away_and_escape_brings_it_back(screen):
  opened, expect = screen
  _, page = opened(0, width=1440)
  drive = "nereus-presentations-drive"
  expect(page.locator(f"{drive} .nk-item-head")).to_be_visible()
  page.locator(f"{drive} [data-split-widen]").click()
  expect(page.locator(f"{drive} .nk-split")).to_have_attribute("data-wide", "")
  expect(page.locator(f"{drive} .nk-pane-list")).to_be_hidden()
  shot(page, "sessions-wide-1440")
  page.keyboard.press("Escape")
  expect(page.locator(f"{drive} .nk-pane-list")).to_be_visible()


def test_escape_closes_the_sheet_over_a_whole_width_item_and_leaves_the_width_alone(screen):
  """#4484 (the review): the Split took the key of the native dialog over it, which stayed open."""
  opened, expect = screen
  _, page = opened(0, width=1440)
  drive = "nereus-presentations-drive"
  page.locator(f"{drive} [data-split-widen]").click()
  expect(page.locator(f"{drive} .nk-split")).to_have_attribute("data-wide", "")
  page.locator("#shell-fab").click()
  sheet = page.locator(f"{drive} dialog.sheet[open]")
  expect(sheet).to_be_visible()
  page.keyboard.press("Escape")
  expect(sheet).to_have_count(0)
  expect(page.locator(f"{drive} .nk-split")).to_have_attribute("data-wide", "")
  page.keyboard.press("Escape")
  expect(page.locator(f"{drive} .nk-pane-list")).to_be_visible()


def test_a_phone_shows_one_pane_and_a_session_keeps_its_full_screen_controls(screen):
  opened, expect = screen
  _, page = opened(0, width=390, height=844)
  drive = "nereus-presentations-drive"
  expect(page.locator(f"{drive} .nk-split")).to_have_attribute("data-panes", "one")
  expect(page.locator(f"{drive} [data-role=session]")).to_have_count(3)
  expect(page.locator(f"{drive} .nk-item-head")).to_be_hidden()
  expect(page.locator(f"{drive} [data-split-widen]")).to_be_hidden()
  shot(page, "sessions-list-390")
  page.locator(f"{drive} [data-role=session]").first.click()
  expect(page.locator(f"{drive} [data-role=next]")).to_be_visible()
  expect(page.locator(f"{drive} [data-role=back]")).to_be_visible()
  expect(page.locator(f"{drive} .nk-pane-list")).to_be_hidden()
  expect(page.locator(f"{drive} .nk-item-head")).to_be_hidden()
  shot(page, "sessions-item-390")
  page.locator(f"{drive} [data-role=back]").click()
  expect(page.locator(f"{drive} [data-role=session]")).to_have_count(3)
  expect(page.locator(f"{drive} .nk-pane-list")).to_be_visible()


# An open Session's cards and buttons, as drawn: each one's box and the look the NDS gives it (#4012).
PIECES = """() => {
  const root = document.querySelector("nereus-presentations-drive").shadowRoot;
  const found = {};
  for (const role of ["slide", "time", "prev", "next", "end", "talk-progress", "step-progress", "elapsed"]) {
    const node = root.querySelector(`[data-role=${role}]`);
    const box = node.getBoundingClientRect(), look = getComputedStyle(node);
    found[role] = { left: box.left, top: box.top, right: box.right, bottom: box.bottom, width: box.width, height: box.height,
      look: [look.backgroundColor, look.borderTopWidth, look.borderTopStyle, look.borderTopColor, look.borderTopLeftRadius].join(" "),
      background: look.backgroundColor, font: look.fontSize };
  }
  return found;
}"""


def near(one, other):
  return abs(one - other) < 0.6


@pytest.mark.parametrize("locale", ["en-US", "pt-BR"])
@pytest.mark.parametrize("size", [(1440, 900), (768, 900), (390, 844)])
def test_an_open_session_draws_two_aligned_cards_and_two_buttons_of_one_size(screen, size, locale):
  """#4012: the slide's card and the clock's are one card (surface, border, radius) and share their top and bottom edges side
  by side, their left and right ones stacked; Previous and Next have the same size, on the cards' own columns side by side."""
  opened, expect = screen
  _, page = opened(0, width=size[0], height=size[1], locale=locale)
  drive = "nereus-presentations-drive"
  if size[0] < 840:
    page.locator(f"{drive} [data-role=session]").first.click()
  expect(page.locator(f"{drive} [data-role=next]")).to_be_visible()
  page.wait_for_timeout(300)
  found = page.evaluate(PIECES)
  slide, time, prev, nxt = (found[role] for role in ("slide", "time", "prev", "next"))
  assert slide["look"] == time["look"] and " 1px solid " in slide["look"], (slide["look"], time["look"])
  if size[0] > 390:
    assert near(slide["top"], time["top"]) and near(slide["bottom"], time["bottom"]), (slide, time)
    assert near(slide["width"], time["width"]) and slide["right"] < time["left"], (slide, time)
    assert near(prev["left"], slide["left"]) and near(prev["right"], slide["right"]), (prev, slide)
    assert near(nxt["left"], time["left"]) and near(nxt["right"], time["right"]), (nxt, time)
    # The clock's foot sits on the slide's: meter beside meter.
    assert near(found["talk-progress"]["top"], found["step-progress"]["top"]), found
  else:
    assert near(slide["left"], time["left"]) and near(slide["right"], time["right"]), (slide, time)
  assert near(prev["width"], nxt["width"]) and near(prev["top"], nxt["top"]), (prev, nxt)
  assert prev["height"] == nxt["height"] == (72 if size[0] >= 840 else 96), (prev, nxt)
  assert prev["background"] != nxt["background"]
  assert found["elapsed"]["font"] == ("36px" if size[0] == 390 else "56px")
  assert nxt["bottom"] <= size[1]
  # The chip of the state and the code: said by the item's header beside the list, by the chip on one pane.
  chip = page.locator(f"{drive} [data-role=status]")
  expect(chip).to_be_hidden() if size[0] >= 840 else expect(chip).to_be_visible()
  page.wait_for_function("(width) => document.documentElement.scrollWidth <= width", arg=size[0], timeout=2000)


@pytest.mark.parametrize("width", [768, 839])
def test_a_session_open_on_an_upright_tablet_is_alone_with_one_header_and_no_plus_over_next(screen, width):
  """#4012: hiding the portal's menu gives the frame the whole window; it stays on one pane, as the screen is drawn for."""
  opened, expect = screen
  _, page = opened(0, width=width, height=900)
  drive = "nereus-presentations-drive"
  expect(page.locator(f"{drive} .nk-split")).to_have_attribute("data-panes", "one")
  page.locator(f"{drive} [data-role=session]").first.click()
  expect(page.locator(f"{drive} [data-role=next]")).to_be_visible()
  page.wait_for_timeout(300)
  expect(page.locator(f"{drive} .nk-split")).to_have_attribute("data-panes", "one")
  expect(page.locator(f"{drive} .nk-pane-list")).to_be_hidden()
  expect(page.locator(f"{drive} .nk-item-head")).to_be_hidden()
  expect(page.locator(f"{drive} [data-role=back]")).to_be_visible()
  expect(page.locator("#shell-fab")).to_be_hidden()


@pytest.mark.parametrize("size", [(840, 900), (840, 640), (1024, 768), (1440, 900)])
def test_the_plus_never_covers_next_beside_the_list(screen, size):
  """#4012: with cards taller than the pane, Previous and Next stay at its foot, over the FAB's room."""
  opened, expect = screen
  _, page = opened(0, width=size[0], height=size[1])
  expect(page.locator("nereus-presentations-drive [data-role=next]")).to_be_visible()
  expect(page.locator("#shell-fab")).to_be_visible()
  page.wait_for_timeout(300)
  fab, nxt = page.locator("#shell-fab").bounding_box(), page.evaluate(PIECES)["next"]
  assert nxt["bottom"] <= fab["y"] and nxt["top"] >= 0, (nxt, fab)


def test_a_rehearsal_s_header_says_so_beside_the_list(screen):
  """#4012: with no chip over the cards, the item's header is where an open rehearsal says it has no audience."""
  opened, expect = screen
  _, page = opened(0)
  drive = "nereus-presentations-drive"
  page.locator(f"{drive} [data-role=session]").filter(has_text="storytelling-rehearsal").click()
  expect(page.locator(f"{drive} .nk-item-head .nk-item-title")).to_contain_text("storytelling-rehearsal")
  expect(page.locator(f"{drive} .nk-item-head .nk-item-line")).to_contain_text("Rehearsal")


def test_decks_opens_with_nothing_chosen_and_a_deck_shows_its_sessions_with_present_in_the_head(screen):
  opened, expect = screen
  _, page = opened(1)
  decks = "nereus-presentations-decks"
  expect(page.locator(f"{decks} .nk-nothing h2")).to_have_text("No deck chosen")
  expect(page.locator(f"{decks} .nk-chip")).to_have_text(["All3", "Presented2", "Never presented1"])
  expect(page.locator(f"{decks} .nk-pane-summary")).to_contain_text("3 decks")
  expect(page.locator(f"{decks} .nk-pane-summary")).to_contain_text("283 slides in all")
  expect(page.locator("#shell-fab")).to_have_attribute("aria-label", "Import deck")
  shot(page, "decks-none-1440")
  page.locator(f"{decks} [data-role=deck]").filter(has_text="storytelling").click()
  expect(page.locator(f"{decks} .nk-item-head .nk-item-title")).to_contain_text("storytelling")
  expect(page.locator(f"{decks} .nk-facts dt")).to_have_text(["Digest", "Slides", "Sessions"])
  expect(page.locator(f"{decks} .nk-facts dd")).to_have_text(["sha256:c5265872", "141", "2"])
  expect(page.locator(f"{decks} .nk-card-title").first).to_have_text("Sessions of this deck · 2")
  expect(page.locator(f"{decks} .nk-table tbody tr")).to_have_count(2)
  expect(page.locator("#app-title")).to_have_text("storytelling")
  shot(page, "decks-chosen-1440")
  page.locator(f"{decks} .nk-item-bar [data-role=start]").click()
  page.wait_for_function("() => location.hash === '#/presentations/sessions/new/storytelling'")
  expect(page.locator("nereus-presentations-drive dialog.sheet[open]")).to_be_visible()


def test_import_deck_is_the_main_action(screen):
  opened, expect = screen
  _, page = opened(1)
  page.locator("#shell-fab").click()
  expect(page.locator("nereus-presentations-decks dialog[data-role=sheet][open]")).to_be_visible()


def test_staff_opens_its_first_session_with_ask_to_drive_in_the_head_and_no_main_action(screen):
  opened, expect = screen
  _, page = opened(2)
  staff = "nereus-presentations-staff"
  expect(page.locator(f"{staff} [data-role=open][aria-current=true]")).to_contain_text("platform-day")
  expect(page.locator(f"{staff} .nk-pane-summary")).to_contain_text("You follow 2 Sessions")
  expect(page.locator(f"{staff} .nk-facts dt")).to_have_text(["Deck", "Planned", "Slides", "Your part"])
  expect(page.locator(f"{staff} .nk-item-bar [data-role=ask]")).to_be_visible()
  expect(page.locator(f"{staff} .nk-item-body [data-role=pace]")).to_be_visible()
  expect(page.locator(f"{staff} .nk-side")).to_contain_text("As staff")
  expect(page.locator("#shell-fab")).to_be_hidden()
  shot(page, "staff-chosen-1440")
  page.locator(f"{staff} .nk-item-close").click()
  expect(page.locator(f"{staff} .nk-nothing h2")).to_have_text("No Session chosen")


def test_staff_on_a_phone_opens_a_session_and_the_shell_s_arrow_returns(screen):
  opened, expect = screen
  _, page = opened(2, width=390, height=844)
  staff = "nereus-presentations-staff"
  expect(page.locator(f"{staff} .nk-item-head")).to_be_hidden()
  page.locator(f"{staff} [data-role=open]").first.click()
  expect(page.locator(f"{staff} .nk-item-head")).to_be_visible()
  expect(page.locator("#app-back")).to_be_visible()
  shot(page, "staff-item-390")
  page.locator("#app-back").click()
  expect(page.locator(f"{staff} [data-role=open]")).to_have_count(2)
  expect(page.locator(f"{staff} .nk-item-head")).to_be_hidden()


def test_the_list_holds_its_place_while_it_is_read(screen):
  opened, expect = screen
  stand, page = opened(0, hold=True)
  drive = "nereus-presentations-drive"
  expect(page.locator(f"{drive} .nk-pane-list")).to_have_attribute("data-loading", "")
  expect(page.locator(f"{drive} .nk-pane-row")).to_have_count(4)
  shot(page, "sessions-loading-1440")
  stand.release.set()
  expect(page.locator(f"{drive} .nk-pane-list")).not_to_have_attribute("data-loading", "")
  expect(page.locator(f"{drive} [data-role=session]")).to_have_count(3)


def test_the_three_splits_follow_open_the_first_item_and_density_from_settings(screen):
  """#2951's settings reach the reef's Splits through split.js: with Open the first item off, Sessions and Staff open with
  nothing chosen; Density compact marks each frame."""
  opened, expect = screen
  _, page = opened(0, prefs={"nereus.first-item": "off", "nereus.density": "compact"})
  for index, element in enumerate(["nereus-presentations-drive", "nereus-presentations-decks", "nereus-presentations-staff"]):
    page.locator("#reef-tabs [role=tab]").nth(index).click()
    expect(page.locator(f"{element} .nk-pane-row").first).to_be_visible()
    expect(page.locator(f"{element} .nk-split")).to_have_attribute("data-density", "compact")
    expect(page.locator(f"{element} .nk-nothing")).to_be_visible()
    expect(page.locator(f"{element} .nk-pane-row[aria-current=true]")).to_have_count(0)
