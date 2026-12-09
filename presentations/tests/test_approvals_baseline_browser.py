"""A screenshot baseline of the Approvals screen (#2706, step 3 of #2703): the authorization reef's real screen
(controllers/openfga/ui/) inside the real portal (index.html, app.js, kit.css, app.css), signed in through the stand-in of
oidc-client-ts, on a stand-in API with fixed data, at 390 x 844 in light and in dark, with the clock frozen, animations off
and the caret hidden. Each image is compared with the PNG committed in baselines/: a change of a colour or a spacing fails
with the actual image and a diff image written next to the baseline (git ignores them). Set NEREUS_UPDATE_BASELINES=1 to
write the baselines again (docs/agent/decks.md, Screenshot baselines). Skips when there is no browser."""
import http.server
import json
import os
import pathlib
import threading

import pytest

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parents[2]
UI = REPO / "controllers" / "openfga" / "ui"
BASELINES = HERE / "baselines"


def load(name, path):
  import importlib.machinery
  import importlib.util
  loader = importlib.machinery.SourceFileLoader(name, str(path))
  module = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
  loader.exec_module(module)
  return module


navigation = load("portal_navigation_browser", HERE / "test_portal_navigation_browser.py")
portal = navigation.portal

ITEMS = [{"reef": "authorization", "tab": "Approvals", "element": "nereus-approvals", "module": "approvals.js", "icon": "verified-user"}]
# The frozen clock: ten minutes after the newest request below.
NOW = "2026-11-24T14:10:00Z"
# A pixel counts as changed when one of its channels moves more than CHANNEL out of 255; the image fails past PIXELS of them.
# In the shell (#2944) the content is its own scrolling area, and one load in five or so Chromium leaves one faint pixel of
# the home, shown first, just left of the screen opened after it (the same pixel; any repaint clears it): a few pixels pass,
# as in the portal's lists.
CHANNEL = 8
PIXELS = 4


def approval(name, created, target, by, phase, decisions=None):
  spec = {"target": {"reef": "environment", "kind": "environments", "name": target}, "verb": "create", "requestedBy": by}
  if decisions:
    spec["decisions"] = decisions
  return {"metadata": {"name": name, "namespace": "nereus-system", "creationTimestamp": created}, "spec": spec, "status": {"phase": phase}}


DECIDE = [
  approval("staging-create-7f3a", "2026-11-24T14:00:00Z", "staging", "bruno", "Pending"),
  approval("qa-create-91c2", "2026-11-24T13:20:00Z", "qa", "carla", "Pending"),
]
HISTORY = [
  approval("demo-create-0001", "2026-11-24T13:55:00Z", "demo", "bruno", "Approved", [{"by": "ana", "decision": "approved", "at": "2026-11-24T14:01:00Z"}]),
  approval("perf-create-0002", "2026-11-24T12:30:00Z", "perf", "carla", "Rejected", [{"by": "ana", "decision": "rejected", "reason": "Wrong project", "at": "2026-11-24T13:00:00Z"}]),
  approval("load-create-0003", "2026-11-24T11:00:00Z", "load", "bruno", "Expired"),
]
LISTS = {"decidable=true": DECIDE, "mine=true": [], "decided=true": HISTORY}


class Stand:
  """The portal's files, the authorization reef's screen and the approvals routes, every answer fixed."""

  def __init__(self):
    files = portal.files()
    self.unknown = []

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
        path, _, query = self.path.partition("?")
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
        elif path.startswith("/reefs/authorization/ui/") and (UI / path.rsplit("/", 1)[1]).is_file():
          name = path.rsplit("/", 1)[1]
          self.secure(200, js if name.endswith(".js") else "text/css; charset=utf-8", (UI / name).read_bytes())
        elif path == "/v1/authorization/approvals" and query in LISTS:
          self.json(200, {"items": LISTS[query]})
        elif path == "/sw.js":
          self.secure(404, "text/plain", b"no worker on the stand\n")
        elif path in files:
          self.secure(200, portal.content_type(files[path]), files[path].read_bytes())
        else:
          stand.unknown.append(self.path)
          self.json(404, {})

    stand = self
    self.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    self.url = f"http://127.0.0.1:{self.server.server_port}"
    threading.Thread(target=self.server.serve_forever, daemon=True).start()

  def close(self):
    self.server.shutdown()


@pytest.fixture
def approvals_page():
  """Opens the portal's Approvals tab at 390 x 844 in a scheme, the clock frozen at NOW and motion reduced; any request to
  another origin is aborted (no network font, no CDN). At the end: no page error, no CSP violation, nothing outside."""
  pytest.importorskip("playwright")
  from playwright import sync_api
  stands, checks = [], []
  with sync_api.sync_playwright() as playwright:
    browser = navigation.chromium(playwright)

    def opened(scheme):
      stand = Stand()
      stands.append(stand)
      context = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=1, color_scheme=scheme, locale="en-US",
                                    timezone_id="UTC", reduced_motion="reduce")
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
      checks.append((page, errors, outside, stand))
      return page

    yield opened, sync_api.expect
    for page, errors, outside, stand in checks:
      assert page.evaluate("window.__csp") == []
      assert errors == [] and outside == []
    browser.close()
  for stand in stands:
    stand.close()


@pytest.fixture
def still_page():
  """For a baseline of any screen (#2954): opened(stand, size, scheme, now, start) opens the portal served by a stand (its
  url, its close) at a size and a scheme, in English and UTC, the clock frozen at now and motion reduced; any request to
  another origin is aborted. At the end: no page error, no CSP violation, nothing outside."""
  pytest.importorskip("playwright")
  from playwright import sync_api
  stands, checks = [], []
  with sync_api.sync_playwright() as playwright:
    browser = navigation.chromium(playwright)

    def opened(stand, size, scheme, now, start=""):
      stands.append(stand)
      context = browser.new_context(viewport={"width": size[0], "height": size[1]}, device_scale_factor=1, color_scheme=scheme, locale="en-US",
                                    timezone_id="UTC", reduced_motion="reduce")
      outside = []

      def route(request_route):
        outside.append(request_route.request.url)
        request_route.abort()

      context.route(lambda url: not url.startswith((stand.url, "blob:", "data:")), route)
      page = context.new_page()
      page.clock.set_fixed_time(now)
      errors = []
      page.add_init_script(navigation.LISTENER)
      page.on("pageerror", lambda error: errors.append(str(error)))
      page.goto(stand.url + "/" + start)
      checks.append((page, errors, outside))
      return page

    yield opened, sync_api.expect
    for page, errors, outside in checks:
      assert page.evaluate("window.__csp") == []
      assert errors == [] and outside == []
    browser.close()
  for stand in stands:
    stand.close()


# Resolves once every <link rel="stylesheet"> of the page and of its open shadow roots has loaded, or failed.
SHEETS = """() => {
  const links = [];
  const walk = (root) => {
    for (const element of root.querySelectorAll("*")) {
      if (element.matches('link[rel="stylesheet"]')) links.push(element);
      if (element.shadowRoot) walk(element.shadowRoot);
    }
  };
  walk(document);
  return Promise.all(links.filter((link) => !link.sheet).map((link) => new Promise((done) => {
    link.addEventListener("load", done, { once: true });
    link.addEventListener("error", done, { once: true });
  }))).then(() => links.length);
}"""


def split_name(screen, size, scheme):
  """A baseline's name: <screen>-390x844-<scheme> on a phone, <screen>-desktop-<width>x<height>-<scheme> from 600 px."""
  width, height = size
  return f"{screen}-{f'{width}x{height}' if width < 600 else f'desktop-{width}x{height}'}-{scheme}"


def matches(page, name):
  """Compares the screen with baselines/<name>.png: the same size, and no pixel past CHANNEL on any channel (more than
  PIXELS of them fails). On a failure, <name>.actual.png and <name>.diff.png (the changed pixels in red over the baseline,
  faded) are written next to it. NEREUS_UPDATE_BASELINES=1 writes the baseline instead."""
  import io

  from PIL import Image, ImageChops

  # Settle: every stylesheet a screen links in its shadow root (a picture taken before one loads shows the bare markup,
  # #2954), the web fonts (none today, system-ui), then two frames so the last render is painted.
  page.evaluate(SHEETS)
  page.evaluate("document.fonts.ready.then(() => new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done))))")
  data = page.screenshot(animations="disabled", caret="hide", scale="css")
  baseline = BASELINES / f"{name}.png"
  actual_path, diff_path = BASELINES / f"{name}.actual.png", BASELINES / f"{name}.diff.png"
  actual = Image.open(io.BytesIO(data)).convert("RGB")
  if os.environ.get("NEREUS_UPDATE_BASELINES") == "1":
    BASELINES.mkdir(exist_ok=True)
    actual.save(baseline, optimize=True)
    actual_path.unlink(missing_ok=True)
    diff_path.unlink(missing_ok=True)
    return
  assert baseline.is_file(), f"no baseline {baseline}: run with NEREUS_UPDATE_BASELINES=1 to write it (docs/agent/decks.md)"
  expected = Image.open(baseline).convert("RGB")
  if expected.size != actual.size:
    actual.save(actual_path)
    pytest.fail(f"{name}: the screen is {actual.size}, the baseline {expected.size}; actual: {actual_path}")
  # The largest change of the three channels, per pixel; a pixel past CHANNEL is a changed one.
  difference = ImageChops.difference(expected, actual)
  channels = difference.split()
  largest = ImageChops.lighter(ImageChops.lighter(channels[0], channels[1]), channels[2])
  changed = largest.point(lambda value: 255 if value > CHANNEL else 0)
  count = sum(changed.histogram()[255:])
  if count <= PIXELS:
    actual_path.unlink(missing_ok=True)
    diff_path.unlink(missing_ok=True)
    return
  actual.save(actual_path)
  faded = Image.blend(expected, Image.new("RGB", expected.size, "white"), 0.7)
  faded.paste(Image.new("RGB", expected.size, (255, 0, 0)), mask=changed)
  faded.save(diff_path)
  box = changed.getbbox()
  pytest.fail(f"{name}: {count} pixels differ from the baseline (more than {CHANNEL}/255 on a channel), within {box}.\n"
              f"  baseline: {baseline}\n  actual:   {actual_path}\n  diff:     {diff_path}\n"
              "An intended change: NEREUS_UPDATE_BASELINES=1 make deck-test, and say so in the PR (docs/agent/decks.md).")


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_to_decide_matches_its_baseline(approvals_page, scheme):
  opened, expect = approvals_page
  page = opened(scheme)
  screen = page.locator("nereus-approvals")
  # The Split frame (#2948): one pane on a phone, the list; the tabs and To decide's count are the shell's.
  expect(screen.locator(".row[data-name=qa-create-91c2]")).to_be_visible()
  expect(page.locator("#reef-tabs [data-own=decide] .tab-count")).to_have_text("2")
  matches(page, f"approvals-decide-390x844-{scheme}")


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_history_matches_its_baseline(approvals_page, scheme):
  opened, expect = approvals_page
  page = opened(scheme)
  screen = page.locator("nereus-approvals")
  page.locator("#reef-tabs [data-own=history]").click()
  expect(page.locator("#reef-tabs [data-own=history]")).to_have_attribute("aria-selected", "true")
  expect(screen.locator(".row[data-name=load-create-0003]")).to_be_visible()
  expect(screen.locator(".nk-chip .nk-chip-count")).to_have_count(4)
  matches(page, f"approvals-history-390x844-{scheme}")
