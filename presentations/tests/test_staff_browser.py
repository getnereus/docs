"""The staff screen (#1728) inside the real portal, in headless Chromium under the portal's exact policy: the portal's
index.html, app.js and app.css, leagore's real staff.js, staff.css and drive.js (its clock and pace), signed in through the
stand-in of oidc-client-ts, on a stand-in API that answers like the presentations routes: a staff member sees the pace
against the rehearsal, the thermometer and the queue of questions, with the warning when the questions outnumber the time
left; a person outside the staff gets the API's 403 as the error line. Every control is measured inside the screen at 340,
360, 390 and 412 px in English and in Portuguese (docs/agent/decks.md, Screens on a phone). Set NEREUS_SHOTS to a folder to
keep the screenshots (the PR's). Skips when there is no browser."""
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
  {"reef": "presentations", "tab": "Staff", "element": "nereus-presentations-staff", "module": "staff.js", "icon": "groups"},
]
SLIDES = [{"name": f"slide-{n}", "title": f"Slide {n}", "message": f"Message {n}"} for n in range(3)]
REFUSAL = {"error": {"code": "Forbidden", "message": "presentations/sessions/platform-day: dora is not on the staff of platform-day and does not drive it, so it is not hers to follow from the staff screen.", "fix": "nereus presentations session get platform-day"}}


def view(waiting, left=600):
  """The staff view at 14:10, ten minutes into a 30-minute talk, 10 s on its second slide, 30 s behind the rehearsal."""
  return {
    "session": "platform-day", "presentation": "storytelling", "now": "2026-12-01T14:10:00.000Z", "slides": SLIDES,
    "state": {
      "step": 1, "steps": 3, "slide": {"title": "Slide 1", "message": "Message 1"}, "talk": 1800, "questions": 600, "started": "2026-12-01T14:00:00Z",
      "moved": "2026-12-01T14:09:50Z", "ended": None, "rehearsal": False, "questions_open": None, "times": [{"name": "slide-0", "seconds": 90}],
    },
    "pace": {"session": "rehearsal-1", "ended": "2026-11-30T10:00:00Z", "times": [{"name": "slide-0", "seconds": 60}, {"name": "slide-1", "seconds": 120}, {"name": "slide-2", "seconds": 30}]},
    "thermometer": {"on": True, "slow": 3, "fast": 1},
    "questions": [{"device": "a1b2c3", "text": f"A question about the platform and its cost, number {n}", "at": "2026-12-01T14:05:00Z"} for n in range(waiting)],
    "warning": {"waiting": waiting, "perQuestion": 120, "secondsLeft": left, "secondsNeeded": waiting * 120, "tooMany": waiting * 120 > left},
  }


class Stand:
  """The portal's files, leagore's staff screen and an API of the staff routes: `refused` answers every staff route with the
  API's 403, `waiting` is how many questions are in the queue."""

  def __init__(self, waiting=2, refused=False):
    files = portal.files()
    self.calls = []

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
        if path == "/vendor/oidc-client-ts-3.5.0.min.js":
          self.secure(200, js, navigation.OIDC.encode())
        elif path == "/config.json":
          self.json(200, {"issuer": "https://auth.example.com/realms/nereus", "clientId": "nereus-portal", "publicUrl": "https://portal.example.com"})
        elif path == "/v1/me":
          self.json(200, {"sub": "u1", "name": "Ana Example", "email": "ana@example.com"})
        elif path == "/v1/screens":
          self.json(200, {"items": ITEMS})
        elif path.startswith("/reefs/presentations/ui/") and (UI / path.rsplit("/", 1)[1]).is_file():
          name = path.rsplit("/", 1)[1]
          self.secure(200, js if name.endswith(".js") else "text/css; charset=utf-8", (UI / name).read_bytes())
        elif path == "/v1/presentations/sessions":
          self.json(200, {"items": []})
        elif path in ("/v1/presentations/staff", "/v1/presentations/sessions/platform-day/staff") and refused:
          self.json(403, REFUSAL)
        elif path == "/v1/presentations/staff":
          self.json(200, {"items": [{"metadata": {"name": "platform-day"}, "spec": {"presentation": "storytelling", "talk": "30m"}, "status": {"step": 1, "slides": 3}}]})
        elif path == "/v1/presentations/sessions/platform-day/staff":
          self.json(200, view(waiting))
        elif path == "/sw.js":
          self.secure(404, "text/plain", b"no worker on the stand\n")
        elif path in files:
          self.secure(200, portal.content_type(files[path]), files[path].read_bytes())
        else:
          self.json(404, {})

      def do_POST(self):
        stand.calls.append(("POST", self.path))
        self.json(405, {})

    stand = self
    self.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    self.url = f"http://127.0.0.1:{self.server.server_port}"
    threading.Thread(target=self.server.serve_forever, daemon=True).start()

  def close(self):
    self.server.shutdown()


@pytest.fixture
def staff_page():
  """Opens the portal's Staff tab at a size, a scheme and a language; at the end: no page error, no CSP violation, no
  request to another origin."""
  pytest.importorskip("playwright")
  from playwright import sync_api
  stands, checks = [], []
  with sync_api.sync_playwright() as playwright:
    browser = navigation.chromium(playwright)

    def opened(width=390, height=844, scheme="dark", locale="en-US", **stand_options):
      stand = Stand(**stand_options)
      stands.append(stand)
      page = browser.new_context(viewport={"width": width, "height": height}, color_scheme=scheme, locale=locale).new_page()
      errors, outside = [], []
      page.add_init_script(navigation.LISTENER)
      page.on("pageerror", lambda error: errors.append(str(error)))
      page.on("request", lambda request: None if request.url.startswith((stand.url, "blob:")) else outside.append(request.url))
      page.goto(stand.url + "/")
      page.locator("#tabs [data-tab]").nth(1).click()
      page.locator("#reef-tabs [role=tab]").nth(1).click()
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
    page.wait_for_timeout(300)
    page.screenshot(path=str(pathlib.Path(folder) / f"{name}.png"))


# The open Session redraws its whole body every second (staff.js, tick), so a node found in one call is gone by the
# next, even between the query and the function of a locator's evaluate_all: the matches are found and measured in one
# page.evaluate, one turn of the page's event loop that no redraw can split (#3225). The query enters open shadow roots
# as Playwright's CSS does; visible as Playwright says it: a box of some size and no visibility: hidden.
BOXES = """selector => {
  const roots = [document];
  for (let index = 0; index < roots.length; index++) {
    for (const node of roots[index].querySelectorAll("*")) {
      if (node.shadowRoot) {
        roots.push(node.shadowRoot);
      }
    }
  }
  return roots.flatMap(root => [...root.querySelectorAll(selector)]).map(node => {
    const box = node.getBoundingClientRect();
    return {
      visible: box.width > 0 && box.height > 0 && getComputedStyle(node).visibility !== "hidden",
      x: box.x, y: box.y, width: box.width, height: box.height,
      whole: node.scrollWidth <= node.clientWidth + 1,
    };
  });
}"""


def boxes(page, selector):
  """The visible matches of the selector, each with its box and whether its text fits, read at one instant."""
  return [box for box in page.evaluate(BOXES, selector) if box["visible"]]


def inside(page, selector, width):
  """Every match of the selector is drawn whole inside the screen's width, and its text is not cut."""
  for edges in boxes(page, selector):
    assert edges["x"] >= 0 and edges["x"] + edges["width"] <= width + 0.5, f"{selector} past the edge at {width}: {edges}"
    assert edges["whole"], f"{selector} cuts its text at {width}"


def one_line(page, selector):
  """The matches sit side by side: the same vertical center, within two pixels."""
  centers = [box["y"] + box["height"] / 2 for box in boxes(page, selector)]
  assert max(centers) - min(centers) <= 2, f"{selector} wraps onto more than one line: {centers}"


@pytest.mark.parametrize("scheme", ["dark", "light"])
def test_a_staff_member_sees_the_pace_the_thermometer_and_the_queue(staff_page, scheme):
  opened, expect = staff_page
  stand, page = opened(scheme=scheme)
  expect(page.locator("[data-role=split-name]")).to_have_text(["platform-day"])
  page.locator("[data-role=open]").click()
  # The Session's name and the back arrow are the portal's top app bar's (#2730), not the screen's.
  expect(page.locator("#app-title")).to_have_text("platform-day")
  expect(page.locator("#app-back")).to_be_visible()
  expect(page.locator("[data-role=pace-text]")).to_have_text("+0:30 behind")
  expect(page.locator("[data-role=slow-count]")).to_have_text("3")
  expect(page.locator("[data-role=fast-count]")).to_have_text("1")
  expect(page.locator("[data-role=count]")).to_have_text("Questions: 2")
  expect(page.locator("[data-role=warning]")).to_have_count(0)
  shot(page, f"staff-390x844-{scheme}")
  assert not [call for call in stand.calls if isinstance(call, tuple)], "the staff screen never posts"
  # The bar's back arrow returns to the list and gives the bar back to the portal.
  page.locator("#app-back").click()
  expect(page.locator("[data-role=split-name]")).to_have_text(["platform-day"])
  expect(page.locator("#app-back")).to_be_hidden()
  expect(page.locator("#app-title")).not_to_have_text("platform-day")


def test_the_warning_shows_when_the_questions_outnumber_the_time_left(staff_page):
  opened, expect = staff_page
  _, page = opened(waiting=7)
  page.locator("[data-role=open]").click()
  expect(page.locator("[data-role=warning]")).to_have_text("Too many questions: 7 waiting, about 14 min needed, 10 min left. Tell the speaker.")
  shot(page, "staff-warning-390x844")


def test_a_person_outside_the_staff_sees_the_refusal_as_the_error_line(staff_page):
  opened, expect = staff_page
  _, page = opened(refused=True)
  # The list's failure goes to the portal as nereus-error, which shows the API's error line over the screen.
  expect(page.locator("body")).to_contain_text("dora is not on the staff of platform-day")
  expect(page.locator("body")).to_contain_text("nereus presentations session get platform-day")


@pytest.mark.parametrize("width", [340, 360, 390, 412])
@pytest.mark.parametrize("locale", ["en-US", "pt-BR"])
def test_no_control_runs_past_the_screen_in_either_language(staff_page, width, locale):
  opened, expect = staff_page
  _, page = opened(width=width, locale=locale, waiting=7)
  inside(page, "[data-role=open]", width)
  page.locator("[data-role=open]").click()
  expect(page.locator("[data-role=warning]")).to_be_visible()
  for selector in ("#app-back", "#app-title", "[data-role=gauge] > *", "[data-role=warning]", "[data-role=clock]", "[data-role=pace-text]", ".question"):
    inside(page, selector, width)
  # The title sits over the destination's name (#2730): the arrow centres on the two, as one block.
  one_line(page, "#app-back, #app-bar .app-titles")
  one_line(page, "[data-role=gauge] > *")
  assert page.evaluate("document.scrollingElement.scrollWidth") <= width
