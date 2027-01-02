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
import time

import compared
import page_state
import pytest
import wcag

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
# How long a picture may take to settle and match (#2263), and the gap between two shots while it settles.
SETTLE_SECONDS = 5
SHOT_GAP_MS = 100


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
      navigation.through_the_menu(page, 1)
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
def still_page(request):
  """For a baseline of any screen (#2954): opened(stand, size, scheme, now, start, touch) opens the portal served by a stand (its
  url, its close) at a size and a scheme, in English and UTC, the clock frozen at now and motion reduced; any request to
  another origin is aborted. At the end: no page error, no CSP violation, nothing outside; and when the test failed, what each
  page was at (page_state.py)."""
  pytest.importorskip("playwright")
  from playwright import sync_api
  stands, checks, watches = [], [], []
  with sync_api.sync_playwright() as playwright:
    browser = navigation.chromium(playwright)

    def opened(stand, size, scheme, now, start="", touch=False):
      stands.append(stand)
      context = browser.new_context(viewport={"width": size[0], "height": size[1]}, device_scale_factor=1, color_scheme=scheme, locale="en-US",
                                    timezone_id="UTC", reduced_motion="reduce", has_touch=touch)
      outside = []

      def route(request_route):
        outside.append(request_route.request.url)
        request_route.abort()

      context.route(lambda url: not url.startswith((stand.url, "blob:", "data:")), route)
      page = context.new_page()
      watches.append(page_state.Watch(page))
      page.clock.set_fixed_time(now)
      errors = []
      page.add_init_script(navigation.LISTENER)
      page.on("pageerror", lambda error: errors.append(str(error)))
      page.goto(stand.url + "/" + start)
      checks.append((page, errors, outside))
      return page

    yield opened, sync_api.expect
    if page_state.failed(request.node):
      for watch in watches:
        print(watch.said())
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


# True once the portal's menu is laid out (app.js marks it data-ready, #2943), or when the page shows no menu at all: a
# screen before the sign-in or the onboarding, where the menu is not rendered and never gets the mark.
FRAMED = """() => {
  const menu = document.getElementById("tabs");
  return !menu || menu.hasAttribute("data-ready") || !menu.checkVisibility();
}"""


# On a phone, every piece of the screen fits (#3037). OVERFLOW names each visible element, in the page and in its open
# shadow roots, that passes the window's edges or its card's edges, unless a sideways box inside the window holds it, and
# each sideways box inside a card that hides columns but stops inside the card's padding: a cut there reads as a clipped
# table (#3036). A sideways box scrolls (overflow-x auto or scroll) and its height follows its content, as a table's
# .nk-table-scroll or a row of chips does: computed styles cannot tell it from a pane that scrolls down (overflow-x: auto
# makes overflow-y auto too), so the check asks the layout, growing a probe inside the box for a moment. A pane that scrolls
# down holds nothing: a piece wider than the window makes it scroll sideways, the page's sideways scroll in all but name.
# A box that clips (overflow hidden or clip) holds nothing either, but a line of text cut with an ellipsis.
OVERFLOW = """() => {
  const found = [];
  const width = innerWidth;
  const up = (element) => element.parentElement || (element.parentNode && element.parentNode.host) || null;
  const name = (element) => {
    const parts = [];
    for (let at = element; at && parts.length < 4; at = up(at)) {
      const classes = typeof at.className === "string" && at.className.trim() ? "." + at.className.trim().split(/\\s+/).join(".") : "";
      parts.unshift(at.tagName.toLowerCase() + (at.id ? "#" + at.id : "") + classes);
    }
    return parts.join(" > ");
  };
  // Hidden: not drawn, inert, or inside a box of one pixel or less (the visually hidden text of a screen reader).
  const shown = (element) => {
    for (let at = element; at; at = up(at)) {
      const style = getComputedStyle(at);
      if (style.display === "none" || style.visibility === "hidden" || at.hasAttribute("inert")) return false;
      const rect = at.getBoundingClientRect();
      if (rect.width <= 1 && rect.height <= 1) return false;
    }
    const rect = element.getBoundingClientRect();
    return rect.width > 0 && rect.height > 0;
  };
  const grows = new Map();
  const sideways = (element) => {
    if (!["auto", "scroll"].includes(getComputedStyle(element).overflowX)) return false;
    if (!grows.has(element)) {
      const before = element.clientHeight;
      const probe = document.createElement("div");
      probe.style.cssText = "display:block;height:64px;width:1px;margin:0;padding:0;border:0";
      element.appendChild(probe);
      const after = element.clientHeight;
      probe.remove();
      grows.set(element, after > before);
    }
    return grows.get(element);
  };
  const ellipsis = (element) => {
    const style = getComputedStyle(element);
    return ["hidden", "clip"].includes(style.overflowX) && style.textOverflow === "ellipsis";
  };
  const within = (element) => {
    const rect = element.getBoundingClientRect();
    return rect.left >= -0.5 && rect.right <= width + 0.5;
  };
  // The nearest sideways box (or a line cut with an ellipsis) that holds the element; a fixed ancestor ends the search
  // after it is tried, since nothing above it scrolls it.
  const holder = (element) => {
    for (let at = up(element); at; at = up(at)) {
      if (sideways(at) || ellipsis(at)) return within(at) ? at : null;
      if (getComputedStyle(at).position === "fixed") return null;
    }
    return null;
  };
  const cardOf = (element) => {
    for (let at = up(element); at; at = up(at)) if (at.classList && at.classList.contains("nk-card")) return at;
    return null;
  };
  const all = [];
  const walk = (root) => {
    for (const element of root.querySelectorAll("*")) {
      all.push(element);
      if (element.shadowRoot) walk(element.shadowRoot);
    }
  };
  walk(document);
  if (document.documentElement.scrollWidth > width) found.push(`the page scrolls sideways: ${document.documentElement.scrollWidth} px in a ${width} px window`);
  for (const element of all) {
    if (["SCRIPT", "STYLE", "LINK", "TEMPLATE", "HEAD", "META", "TITLE"].includes(element.tagName) || !shown(element)) continue;
    const rect = element.getBoundingClientRect();
    const held = holder(element);
    if ((rect.right > width + 0.5 || rect.left < -0.5) && !held) {
      found.push(`${name(element)} passes the window: ${Math.round(rect.left)} to ${Math.round(rect.right)} in ${width} px`);
      continue;
    }
    const card = cardOf(element);
    if (!card) continue;
    const edge = card.getBoundingClientRect();
    if ((rect.right > edge.right + 0.5 || rect.left < edge.left - 0.5) && !(held && card.contains(held))) {
      found.push(`${name(element)} passes its card: ${Math.round(rect.left)} to ${Math.round(rect.right)} in ${Math.round(edge.left)} to ${Math.round(edge.right)}`);
    }
    if (sideways(element) && element.scrollWidth > element.clientWidth + 1) {
      const style = getComputedStyle(card);
      const left = edge.left + parseFloat(style.borderLeftWidth), right = edge.right - parseFloat(style.borderRightWidth);
      if (Math.abs(rect.left - left) > 1 || Math.abs(rect.right - right) > 1) {
        found.push(`${name(element)} cuts its columns inside its card's padding: ${Math.round(rect.left)} to ${Math.round(rect.right)}, the card's edges ${Math.round(left)} to ${Math.round(right)}`);
      }
    }
  }
  return found;
}"""


# NDS PS1, PS4 (#3517, nds/guidelines/phone-sheets): the sheet on top (the kit's .nk-sheet or .nk-dialog, New environment's .env-wiz), its
# head and its body measured by what is drawn in them: the lines of text, the controls, the pictures and a card's top and
# bottom lines (its lines alone: a hole inside a card is still a hole). Two of them that
# follow each other down the sheet are at most 32 px apart, and nothing passes the sheet's edge, a field the body's own
# padding included. The footer is no neighbour: on a phone the sheet is the whole window and its actions sit at its end.
# An outcome that covers the window, or what a keyboard leaves of it, is the sheet on top (#4624): it is measured in the place of the
# dialog under it, the window its edge and its ways out its footer. Its boxes that scroll go up and down, so a piece past their side is found.
SHEET_GAP = 32
SHEET = """(most) => {
  const open = [];
  const walk = (root) => {
    for (const element of root.querySelectorAll("*")) {
      if (element.matches("dialog.nk-sheet[open], dialog.env-wiz[open], dialog.nk-dialog[open]")) open.push(element);
      if (element.shadowRoot) walk(element.shadowRoot);
    }
  };
  walk(document);
  const sheet = open.pop();
  if (!sheet) return [];
  const found = [];
  const near = (one, other) => Math.abs(one - other) <= 1;
  const seen = window.visualViewport;
  const covers = ({ left, right, top, bottom }) => near(left, 0) && near(right, innerWidth) &&
    (near(top, 0) && near(bottom, innerHeight) || near(top, seen.offsetTop) && near(bottom, seen.offsetTop + seen.height));
  const outcome = [...sheet.querySelectorAll(":scope > .nk-outcome")].pop();
  const over = outcome && covers(outcome.getBoundingClientRect()) ? outcome : null;
  const edge = over ? new DOMRect(0, 0, innerWidth, innerHeight) : sheet.getBoundingClientRect();
  const sideways = (box) => getComputedStyle(box).overflowX !== "visible" && !(over && box.matches(".nk-outcome-fill, .nk-outcome-core"));
  const parts = over ? [over] : sheet.matches(".nk-dialog") ? [sheet] : [".nk-sheet-head, .env-wiz-top", ".nk-sheet-body, .env-wiz-pane"].map((each) => sheet.querySelector(each)).filter(Boolean);
  const shown = (element) => element.checkVisibility({ visibilityProperty: true }) && element.getBoundingClientRect().width > 1 && element.getBoundingClientRect().height > 1;
  const words = (text) => text.trim().replace(/\\s+/g, " ").slice(0, 40);
  const drawn = [];
  for (const part of parts) {
    const inner = getComputedStyle(part);
    const right = part.getBoundingClientRect().left + part.clientLeft + part.clientWidth - parseFloat(inner.paddingRight);
    for (const element of part.querySelectorAll("*")) {
      if (!shown(element) || element.closest("svg") && element.tagName !== "svg") continue;
      const rect = element.getBoundingClientRect();
      const named = `${element.tagName.toLowerCase()}${element.getAttribute("name") ? `[name=${element.getAttribute("name")}]` : ""}${element.classList.length ? `.${[...element.classList].join(".")}` : ""}`;
      const field = element.matches("input, select, textarea");
      let scrolled = false;
      for (let at = element.parentElement; at && at !== part; at = at.parentElement) scrolled = scrolled || sideways(at);
      if (!scrolled && (rect.left < edge.left - 0.5 || rect.right > (field ? right : edge.right) + 0.5)) {
        found.push(`PS4: ${named} passes the sheet's edge: ${Math.round(rect.left)} to ${Math.round(rect.right)}, the ${field ? "body ends" : "sheet ends"} at ${Math.round(field ? right : edge.right)}`);
      }
      if (over && element.closest(".nk-outcome-ways")) continue;
      if (field || element.matches("button, svg, img, canvas")) drawn.push([rect.top, rect.bottom, named]);
      const style = getComputedStyle(element);
      for (const [edge, top] of [["Top", rect.top], ["Bottom", rect.bottom - parseFloat(style.borderBottomWidth)]]) {
        const thick = parseFloat(style[`border${edge}Width`]);
        if (thick > 0 && !/, 0\\)$/.test(style[`border${edge}Color`])) drawn.push([top, top + thick, `the edge of ${named}`]);
      }
      for (const node of element.childNodes) {
        if (node.nodeType !== 3 || !node.data.trim()) continue;
        const range = document.createRange();
        range.selectNodeContents(node);
        for (const line of range.getClientRects()) drawn.push([line.top, line.bottom, `"${words(node.data)}"`]);
      }
    }
  }
  drawn.sort((one, other) => one[0] - other[0]);
  let last = drawn[0];
  for (const next of drawn.slice(1)) {
    if (next[0] - last[1] > most) found.push(`PS1: ${Math.round(next[0] - last[1])} px of nothing between ${last[2]} and ${next[2]}, at most ${most}`);
    if (next[1] > last[1]) last = next;
  }
  return found;
}"""


def sheet_offenders(page):
  """What breaks NDS PS1 or PS4 in the sheet open on top, named and measured (SHEET); none when no sheet is open."""
  return page.evaluate(SHEET, SHEET_GAP)


def overflow_offenders(page):
  """Each piece of the screen that passes the window or its card, named (OVERFLOW)."""
  return page.evaluate(OVERFLOW)


def assert_no_overflow(page):
  """Fails, naming each piece, when a piece of the screen passes the window or its card, or the open sheet comes apart
  (NDS PS1, PS4)."""
  found = overflow_offenders(page) + sheet_offenders(page)
  assert not found, "at {}x{} a piece does not fit:\n  ".format(page.viewport_size["width"], page.viewport_size["height"]) + "\n  ".join(found)


# A time drawn raw (NDS M4, #3516): an ISO time, or "0m", a time with no minute left said as a number. Each element's own
# text is read, shadow roots included; what is not drawn is left out, and so are the command and the YAML views (the kit's
# terminal, .nk-term), where an ISO time is what the object holds.
RAW_TIMES = """() => {
  const RAW = /\\d{4}-\\d\\d-\\d\\dT\\d\\d:|\\b0m\\b/;
  const found = [];
  const walk = (root) => {
    for (const el of root.querySelectorAll("*")) {
      if (el.closest(".nk-term") || ["SCRIPT", "STYLE", "TEMPLATE"].includes(el.tagName)) {
        continue;
      }
      if (el.shadowRoot) {
        walk(el.shadowRoot);
      }
      const own = [...el.childNodes].filter((node) => node.nodeType === 3).map((node) => node.textContent).join("").trim();
      if (RAW.test(own) && el.checkVisibility({ visibilityProperty: true })) {
        found.push(`${el.tagName.toLowerCase()}: "${own.slice(0, 80)}"`);
      }
    }
  };
  walk(document);
  return found;
}"""


def raw_times(page):
  """Each element that draws a raw time, named with its words (RAW_TIMES)."""
  return page.evaluate(RAW_TIMES)


def assert_no_raw_time(page):
  """Fails, naming each element, when the screen draws a raw time (NDS M4)."""
  found = raw_times(page)
  assert not found, "a time is drawn raw (NDS M4):\n  " + "\n  ".join(found)


def split_name(screen, size, scheme):
  """A baseline's name: <screen>-390x844-<scheme> on a phone, <screen>-desktop-<width>x<height>-<scheme> from 600 px."""
  width, height = size
  return f"{screen}-{f'{width}x{height}' if width < 600 else f'desktop-{width}x{height}'}-{scheme}"


# The element that holds the keyboard's focus, through open shadow roots: its key (its id, else its tag and the data-* that name
# it), whether it is on screen, and whether its focus is visible: :focus-visible, and a ring that focusing it draws. The ring is
# measured against the same element blurred (it is blurred for the reading and focused again): an outline or a shadow that shows
# focused and not blurred, on the element or on one of its two nearest ancestors whose own style changes with the focus
# (:focus-within, as the search box rings its field). A shadow that is always there (a sheet's, a menu's) is no ring, and nor is a
# transparent outline.
FOCUSED = """() => {
  let el = document.activeElement;
  while (el && el.shadowRoot && el.shadowRoot.activeElement) {
    el = el.shadowRoot.activeElement;
  }
  if (!el || el === document.body) {
    return null;
  }
  const data = Object.entries(el.dataset).filter(([key]) => ["kind", "team", "part", "stepAction", "action", "role", "member", "invitation", "open"].includes(key));
  const key = el.id || [el.tagName.toLowerCase(), ...data.map(([name, value]) => `${name}=${value}`)].join(" ");
  const box = el.getBoundingClientRect();
  const nodes = [];
  for (let node = el, up = 0; node && node.nodeType === 1 && up < 3; node = node.parentElement, up += 1) {
    nodes.push(node);
  }
  const drawn = (style) => {
    const outline = style.outlineStyle !== "none" && parseFloat(style.outlineWidth) > 0 && !(style.outlineColor.startsWith("rgba(") && style.outlineColor.endsWith(", 0)"));
    return { outline, shadow: style.boxShadow !== "none", sig: [style.outlineStyle, style.outlineWidth, style.outlineColor, style.boxShadow].join("|") };
  };
  // A transition holds the style it came from for a while: each reading finishes the ones running (no style element: the portal's
  // CSP refuses it, and the checks count that).
  const read = () => {
    nodes.forEach((node) => getComputedStyle(node).boxShadow);
    document.getAnimations().forEach((animation) => animation.finish());
    return nodes.map((node) => drawn(getComputedStyle(node)));
  };
  const focusedStyles = read();
  const visibleNow = el.matches(":focus-visible");
  el.blur();
  const blurredStyles = read();
  el.focus({ preventScroll: true });
  const ring = focusedStyles.some((now, index) => now.sig !== blurredStyles[index].sig && (now.outline || now.shadow));
  const shown = box.width > 0 && box.height > 0 && el.checkVisibility({ visibilityProperty: true, opacityProperty: true })
    && box.right > 0 && box.bottom > 0 && box.left < innerWidth && box.top < innerHeight;
  return { key, x: Math.round(box.x), y: Math.round(box.y), shown, visible: visibleNow && ring };
}"""


def tabbed(page, most=80):
  """The keyboard's whole path (#2894), each stop's FOCUSED: Tab is pressed until the focus leaves the page's end (back on the
  body), wherever it was, then once more from the page's start to its end again."""
  for _ in range(most):
    page.keyboard.press("Tab")
    if page.evaluate(FOCUSED) is None:
      break
  stops = []
  for _ in range(most):
    page.keyboard.press("Tab")
    stop = page.evaluate(FOCUSED)
    if stop is None:
      return stops
    stops.append(stop)
  pytest.fail(f"the keyboard's path never ends: {[stop['key'] for stop in stops]}")


def assert_focus_shows(stops):
  """Every stop on the keyboard's path is on screen, and its focus is visible."""
  hidden = [stop["key"] for stop in stops if not stop["shown"]]
  unringed = [stop["key"] for stop in stops if not stop["visible"]]
  assert hidden == [] and unringed == [], f"focused but hidden: {hidden}; no visible focus: {unringed}"


def keys_in_order(stops, *keys):
  """The keys, each the first stop whose key starts with it, in this order on the keyboard's path."""
  found = [stop["key"] for stop in stops]
  at = []
  for key in keys:
    hits = [index for index, each in enumerate(found) if each.startswith(key)]
    assert hits, f"{key} not on the keyboard's path: {found}"
    at.append(hits[0])
  assert at == sorted(at), f"out of order: {list(zip(keys, at))} in {found}"
  return at


def settled_shot(page, deadline):
  """The screen's picture once two shots in a row are the same, and how many it took; past the deadline, the last shot
  and None."""
  previous, shots = None, 0
  while True:
    data = page.screenshot(animations="disabled", caret="hide", scale="css")
    shots += 1
    if data == previous:
      return data, shots
    if time.monotonic() >= deadline:
      return data, None
    previous = data
    page.wait_for_timeout(SHOT_GAP_MS)


def changed_pixels(expected, actual):
  """How many pixels move past CHANNEL on one of their channels, and the mask of them."""
  from PIL import ImageChops

  # The largest change of the three channels, per pixel; a pixel past CHANNEL is a changed one.
  channels = ImageChops.difference(expected, actual).split()
  largest = ImageChops.lighter(ImageChops.lighter(channels[0], channels[1]), channels[2])
  changed = largest.point(lambda value: 255 if value > CHANNEL else 0)
  return sum(changed.histogram()[255:]), changed


# Whether each list on screen with a filter field, a Reef's in its shadow root too, shows one button that folds it (#4013). Over
# a table (split.js's data-list, #4687) the filter never folds, and there is none.
FOLDS = """() => {
  const roots = [document];
  for (const root of roots) {
    roots.push(...[...root.querySelectorAll("*")].filter((node) => node.shadowRoot).map((node) => node.shadowRoot));
  }
  const seen = (node) => node.getClientRects().length > 0;
  return roots.flatMap((root) => [...root.querySelectorAll(".nk-pane-list")])
    .filter((list) => seen(list) && [...list.querySelectorAll(".nk-pane-head")].some((head) => seen(head) && head.querySelector(".nk-find")))
    .every((list) => [...list.querySelectorAll(".nk-filter-toggle")].filter(seen).length === (list.closest('[data-list="table"]') ? 0 : 1));
}"""


def matches(page, name):
  """The screen of baselines/<name>.png, once it settled: its picture (pictured) and WCAG 2.2 AA (wcag.py, #4596). A change
  that breaks both says both, since a text that loses its contrast changes the picture too."""
  # Settle: every stylesheet a screen links in its shadow root (a picture taken before one loads shows the bare markup,
  # #2954), the web fonts (none today, system-ui), then two frames so the last render is painted.
  page.evaluate(SHEETS)
  # The portal's own frame (#3277): its menu and its FAB come with the reefs' screens, a request of their own that a busy
  # machine answers after the screen under test is drawn; app.js marks the menu once both are laid out.
  page.wait_for_function(FRAMED)
  # A list with a filter field that never gets its button stops here.
  page.wait_for_function(FOLDS)
  page.evaluate("document.fonts.ready.then(() => new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done))))")
  # A phone's picture is also checked for a piece wider than the window or its card (#3037).
  if page.viewport_size["width"] < 600:
    assert_no_overflow(page)
  assert_no_raw_time(page)
  compared.note(name)
  said = [each for each in (pictured(page, name), wcag.broken(page, name)) if each]
  if said:
    pytest.fail("\n".join(said))


def pictured(page, name):
  """What differs, "" for nothing. Compares the screen with baselines/<name>.png: the same size, and no pixel past CHANNEL on
  any channel (more than PIXELS of them fails). On a failure, <name>.actual.png and <name>.diff.png (the changed pixels in red over the baseline,
  faded) are written next to it. NEREUS_UPDATE_BASELINES=1 writes the baseline instead."""
  import io

  from PIL import Image

  baseline = BASELINES / f"{name}.png"
  actual_path, diff_path = BASELINES / f"{name}.actual.png", BASELINES / f"{name}.diff.png"
  deadline = time.monotonic() + SETTLE_SECONDS
  if os.environ.get("NEREUS_UPDATE_BASELINES") == "1":
    data, shots = settled_shot(page, deadline)
    if not shots:
      pytest.fail(f"{name}: the screen never settled in {SETTLE_SECONDS}s, so no baseline is written from it")
    BASELINES.mkdir(exist_ok=True)
    Image.open(io.BytesIO(data)).convert("RGB").save(baseline, optimize=True)
    actual_path.unlink(missing_ok=True)
    diff_path.unlink(missing_ok=True)
    return ""
  assert baseline.is_file(), f"no baseline {baseline}: run with NEREUS_UPDATE_BASELINES=1 to write it (docs/agent/decks.md)"
  expected = Image.open(baseline).convert("RGB")
  # Two frames are enough on an idle machine, not beside an end-to-end test (#2263): a bottom bar drawn late, a pill laid out a pixel
  # later. The picture is the screen once two shots in a row are the same, and a settled picture that differs from the
  # baseline is taken again until SETTLE_SECONDS pass: a screen still on its way gets there, a real change still fails.
  while True:
    data, shots = settled_shot(page, deadline)
    actual = Image.open(io.BytesIO(data)).convert("RGB")
    if expected.size != actual.size:
      count, changed = None, None
    else:
      count, changed = changed_pixels(expected, actual)
      if count <= PIXELS:
        actual_path.unlink(missing_ok=True)
        diff_path.unlink(missing_ok=True)
        return ""
    if time.monotonic() >= deadline:
      break
  settled = f"settled after {shots} shots" if shots else f"never settled in {SETTLE_SECONDS}s"
  if count is None:
    actual.save(actual_path)
    return f"{name}: the screen is {actual.size}, the baseline {expected.size} ({settled}); actual: {actual_path}"
  actual.save(actual_path)
  faded = Image.blend(expected, Image.new("RGB", expected.size, "white"), 0.7)
  faded.paste(Image.new("RGB", expected.size, (255, 0, 0)), mask=changed)
  faded.save(diff_path)
  box = changed.getbbox()
  return (f"{name}: {count} pixels differ from the baseline (more than {CHANNEL}/255 on a channel), within {box}, "
          f"{settled}.\n"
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


def test_a_phone_s_request_passes_neither_the_window_nor_its_cards(approvals_page):
  """#3037: on a phone one request, opened from the list, fits the window and its cards."""
  opened, expect = approvals_page
  page = opened("light")
  screen = page.locator("nereus-approvals")
  screen.locator(".row[data-name=qa-create-91c2]").click()
  expect(screen.locator(".nk-item-head")).to_be_visible()
  expect(screen.locator(".nk-pane-list")).to_be_hidden()
  assert_no_overflow(page)


def test_a_raw_time_drawn_anywhere_fails_and_a_command_or_yaml_view_keeps_its_own(approvals_page):
  """#3516, NDS M4: an ISO time and "0m", in the page or in a shadow root, hidden text and the terminal's left out."""
  opened, expect = approvals_page
  page = opened("light")
  expect(page.locator("nereus-approvals .row").first).to_be_visible()
  assert raw_times(page) == []
  page.evaluate("""() => {
    const add = (into, tag, text, cls = "") => {
      const node = document.createElement(tag);
      node.textContent = text;
      node.className = cls;
      into.append(node);
      return node;
    };
    const root = document.querySelector("nereus-approvals").shadowRoot;
    add(document.body, "p", "expires in 0m");
    add(root, "p", "since 2026-12-24T10:00:00Z");
    add(document.body, "p", "in 10m, 20m ago");
    add(add(root, "div", "", "nk-term"), "span", "createdAt: 2026-12-24T10:00:00Z");
    add(document.body, "p", "2026-12-24T11:00:00Z").hidden = true;
  }""")
  assert sorted(raw_times(page)) == ['p: "expires in 0m"', 'p: "since 2026-12-24T10:00:00Z"']
  with pytest.raises(AssertionError, match="a time is drawn raw"):
    assert_no_raw_time(page)
