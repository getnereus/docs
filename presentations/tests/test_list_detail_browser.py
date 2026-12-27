"""From 840 px the Sessions screen is a list beside the open Session (#1842), on the kit's Split frame since #2949, in headless
Chromium inside the real portal (index.html, app.js, app.css, kit.css, split.js, its menu, under the portal's exact policy),
signed in through the stand-in of oidc-client-ts, with leagore's real drive.js, drive.css and frame.js on the Sessions of
test_drive_browser.py. At 1280x800 the list stays on the left beside the menu, its first Session opens in the item's pane on
the right (its row chosen), and Next and End are pressed there; a resize to 390 px shows the open Session alone, as on a
phone, the portal's menu and bar aside, and back at 1280 the same Session is still open and chosen. The deck engine's
Session opens in the item's pane too, the engine taking the space left. Every control is measured inside the window and
uncut in English and Portuguese at 1280x800 and 1024x768. Set DRIVE_SHOTS to a folder to keep the screenshots (1280x800
and 1024x768, dark and light). Every name is invented. Skips with no browser."""

import pytest
from test_drive_browser import LANGS, MEASURE, SESSION, Stand, chromium, shots
from test_follow_browser import LISTENER, portal
from test_portal_navigation_browser import OIDC, through_the_menu

SCREENS = [
  {"reef": "presentations", "tab": "Sessions", "element": "nereus-presentations-drive", "module": "drive.js", "icon": "presentation"},
  {"reef": "presentations", "tab": "Decks", "element": "nereus-presentations-decks", "module": "decks.js", "icon": "folder"},
]
SIZES = ((1280, 800), (1024, 768))
WIDE = ".nk-pane-row, .nk-item-state, .nk-item-title, .nk-item-line, .share, .full, .bar .end, .stage-ended, .controls button, .pace, .part, .remaining, .upcoming, .progress, .nk-nothing h2, .elapsed, .total"
# The two panes' boxes, the selected row and the colors the detail and the row take from the portal's roles.
PANES = """() => {
  const root = document.querySelector('nereus-presentations-drive').shadowRoot;
  const box = (node) => (node && node.getClientRects().length ? node.getBoundingClientRect().toJSON() : null);
  const detail = root.querySelector('.nk-pane-item');
  const selected = root.querySelector('[data-role=session][aria-current="true"]');
  return {
    list: box(root.querySelector('.nk-pane-list')), detail: box(detail), rail: box(document.getElementById('tabs')),
    selected: selected ? selected.querySelector('.nk-pane-row-name').textContent : null,
    back: box(root.querySelector('[data-role=back]')),
  };
}"""
class Portal(Stand):
  """test_drive_browser.py's stand of the Sessions, served inside the real portal: its pages, the sign-in stand-in, the
  screens' list and leagore's files under /reefs/presentations/ui/."""

  def __init__(self, directory, **options):
    super().__init__(directory, **options)
    self.files.update(portal.files())

  def answer(self, path):
    js = "text/javascript; charset=utf-8"
    if path == "/vendor/oidc-client-ts-3.5.0.min.js":
      return 200, js, OIDC.encode(), False
    if path == "/config.json":
      return self.json({"issuer": "https://auth.example.com/realms/nereus", "clientId": "nereus-portal", "publicUrl": "https://portal.example.com"})
    if path == "/v1/me":
      return self.json({"sub": "u1", "name": "Ana Example", "email": "ana@example.com"})
    if path == "/v1/screens":
      return self.json({"items": SCREENS})
    if path == "/sw.js":
      return 404, "text/plain", b"no worker on the stand\n", False
    if path.startswith("/reefs/presentations/ui/"):
      return super().answer("/" + path.rsplit("/", 1)[1])
    return super().answer(path)


def portal_page(playwright, browser, stand, lang, width, height, scheme="dark"):
  """The portal at a size, a scheme and a language, on the Sessions tab, its list drawn."""
  context = browser.new_context(viewport={"width": width, "height": height}, color_scheme=scheme, reduced_motion="reduce",
                                locale="pt-BR" if lang == "pt" else "en-US")
  page = context.new_page()
  errors, outside = [], []
  page.add_init_script(LISTENER)
  page.on("pageerror", lambda error: errors.append(str(error)))
  page.on("request", lambda request: None if request.url.startswith((stand.url, "data:")) else outside.append(request.url))
  page.goto(stand.url + "/")
  through_the_menu(page, 1)
  page.locator("[data-role=session]").first.wait_for(timeout=5000)
  return page, errors, outside


def measured(page, width):
  """Every control drawn inside the window, none cut, no horizontal scroll; the ones to press at least 48 px high."""
  found = page.evaluate(MEASURE, WIDE)
  assert found["scroll"] <= found["width"], found
  for box in found["boxes"]:
    assert box["left"] >= 0 and box["right"] <= width + 0.5, (width, box)
    assert not box["cut"], (width, box)
    # The item's header holds Share and Presentation at the kit's size beside its close button (#2949).
    if box["role"] in ("session", "prev", "next", "end"):
      assert box["height"] >= 48, box
  return found["boxes"]


def test_a_wide_screen_drives_a_session_from_the_detail_beside_the_list_and_a_resize_keeps_it(tmp_path):
  pytest.importorskip("playwright")
  from playwright import sync_api
  stand = Portal(tmp_path)
  try:
    with sync_api.sync_playwright() as playwright:
      browser = chromium(playwright)
      for lang in LANGS:
        for width, height in SIZES:
          stand.step, stand.ended, stand.posts = 0, None, []
          page, errors, outside = portal_page(playwright, browser, stand, lang, width, height)
          # The list beside the menu, its first Session open beside it (#2949), no back.
          page.locator("[data-role=controls]").wait_for(timeout=5000)
          panes = page.evaluate(PANES)
          assert panes["rail"] and panes["list"] and panes["detail"], panes
          # Under 1000 px the menu starts away (#3787, #4374), and the list has the window's left edge.
          assert panes["list"]["left"] == (panes["rail"]["right"] if width >= 1000 else 0), panes
          assert panes["list"]["left"] < panes["list"]["right"] <= panes["detail"]["left"], panes
          assert panes["selected"] == SESSION and panes["back"] is None, panes
          assert panes["detail"]["bottom"] <= height + 0.5, panes
          # The portal keeps its menu and its app bar beside the list (nereus-focus says no whole view from 840 px).
          assert page.locator("#tabs").is_visible() and page.locator("#app-bar").is_visible()
          boxes = measured(page, width)
          prev, nxt = (next(box for box in boxes if box["role"] == role) for role in ("prev", "next"))
          assert prev["height"] == nxt["height"] == 72 and abs(nxt["width"] - prev["width"]) < 0.6, (prev, nxt)
          # A step from the detail: the slide moves, the post reaches the API, and the row's chip turns Live.
          page.locator("[data-role=next]").click()
          page.locator("[data-role=progress]").filter(has_text="2").wait_for(timeout=2000)
          page.wait_for_function("() => document.querySelector('nereus-presentations-drive').shadowRoot.querySelector('[data-role=session][aria-current=\"true\"] .nk-item-state[data-tone=\"ok\"]')")
          assert stand.posts == [1], stand.posts
          if lang == "en" and shots():
            for scheme in ("dark", "light"):
              page.emulate_media(color_scheme=scheme)
              page.wait_for_timeout(300)
              page.screenshot(path=str(shots() / f"list-detail-{width}x{height}-{scheme}.png"))
            page.emulate_media(color_scheme="dark")
          # A resize to a phone: the open Session alone, the portal's rail and bar aside, Back on screen.
          page.set_viewport_size({"width": 390, "height": 844})
          page.locator("[data-role=back]").wait_for(timeout=2000)
          sync_api.expect(page.locator("#tabs")).to_be_hidden()
          assert page.locator("[data-role=split-list-pane]").is_hidden()
          assert page.locator("[data-role=progress]").inner_text().startswith("Step 2" if lang == "en" else "Passo 2")
          # Back at the wide size: the same Session, still selected, on the same step.
          page.set_viewport_size({"width": width, "height": height})
          page.locator("[data-role=split-list-pane]").wait_for(timeout=2000)
          sync_api.expect(page.locator("#tabs")).to_be_visible()
          assert page.evaluate(PANES)["selected"] == SESSION
          assert page.locator("[data-role=progress]").inner_text().startswith("Step 2" if lang == "en" else "Passo 2")
          for _ in range(2):
            page.locator("[data-role=next]").click()
          page.locator("[data-role=end]").wait_for(timeout=2000)
          # End takes Next's place, at its size (#4012).
          end = next(box for box in measured(page, width) if box["role"] == "end")
          assert end["height"] == 72 and abs(end["left"] - nxt["left"]) < 0.6 and abs(end["width"] - nxt["width"]) < 0.6, (end, nxt)
          # End takes two presses, 0.8 s or more apart (#4178).
          page.locator("[data-role=end]").click()
          page.locator("[data-role=end]").filter(has_text="Press again to end" if lang == "en" else "Toque de novo para encerrar").wait_for(timeout=2000)
          page.wait_for_timeout(900)
          page.locator("[data-role=end]").click()
          # Beside the list the item's header says the state, not a chip over the cards (#4012).
          page.locator(".nk-item-head .nk-item-state").filter(has_text="Ended" if lang == "en" else "Encerrada").wait_for(timeout=2000)
          assert stand.posts == [1, 2, 3] and stand.ended
          assert page.evaluate("() => window.__csp") == [] and errors == [] and outside == []
          page.context.close()
      browser.close()
  finally:
    stand.close()


def test_a_wide_screen_hosts_the_deck_engine_in_the_detail(tmp_path):
  pytest.importorskip("playwright")
  from playwright import sync_api
  stand = Portal(tmp_path, engine=True)
  try:
    with sync_api.sync_playwright() as playwright:
      browser = chromium(playwright)
      for lang in LANGS:
        for width, height in SIZES:
          page, errors, outside = portal_page(playwright, browser, stand, lang, width, height)
          # The first Session opens beside the list (#2949).
          page.frame_locator("iframe").locator("#joy").wait_for(state="attached", timeout=5000)
          panes = page.evaluate(PANES)
          frame = page.evaluate("() => document.querySelector('nereus-presentations-drive').shadowRoot.querySelector('iframe').getBoundingClientRect().toJSON()")
          assert panes["detail"]["left"] <= frame["left"] and frame["right"] <= panes["detail"]["right"], (panes, frame)
          # The item's command bar is a strip of its own (#3800): the slide has most of what is left under the app bar and it.
          bar = page.locator("nereus-presentations-drive .nk-item-bar").bounding_box()["height"]
          assert 40 <= bar <= 48, bar
          assert frame["bottom"] <= height and frame["height"] > (height - 64 - bar) * 0.6, frame
          measured(page, width)
          if lang == "en" and shots():
            for scheme in ("dark", "light"):
              page.emulate_media(color_scheme=scheme)
              page.wait_for_timeout(400)
              page.screenshot(path=str(shots() / f"list-detail-engine-{width}x{height}-{scheme}.png"))
          assert page.evaluate("() => window.__csp") == [] and errors == [] and outside == []
          page.context.close()
      browser.close()
  finally:
    stand.close()

