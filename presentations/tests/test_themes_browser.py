"""The themes are one list (#3467, controllers/nereus-portal/static/theme.js): a third theme added to the list as a fixture (the
page's own theme.js answered with one more line in THEMES, and its stylesheet from a route) is a choice in Settings, a step of
the header's cycle with the glyph of its base, and, in the NDS, a frame on a phone and on a desktop in every entry's gallery
and a button of its picker that shows it alone. Skips when there is no browser."""
import functools
import http.server
import pathlib
import threading

import pytest

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parents[2]


def load(name, path):
  import importlib.machinery
  import importlib.util
  loader = importlib.machinery.SourceFileLoader(name, str(path))
  module = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
  loader.exec_module(module)
  return module


navigation = load("portal_navigation", HERE / "test_portal_navigation_browser.py")
settings_tests = load("portal_settings", HERE / "test_portal_settings_browser.py")
portal_page = navigation.portal_page

# The fixture: a light-based theme after the two of the list, with a page colour of its own (rgb 244, 236, 216).
SEPIA_LINE = '\n    { id: "sepia", name: "Sepia", base: "light", bar: "#f4ecd8", sheet: "themes/sepia.css" },'
SEPIA_CSS = ':root[data-theme-shown="sepia"] { --page: #f4ecd8; --card: #fbf6e9; --line: #e0d6bd; --text: #3b3222; --muted: #6b5f48; --primary-bg: #3b3222; --primary-text: #f4ecd8; }\n'
ANCHOR = 'sheet: "themes/dark.css" },'


def with_sepia(page):
  """Serves theme.js with one more theme in its list and the theme's stylesheet, for this page (and its frames) only."""
  def script(route):
    response = route.fetch()
    body = response.text()
    assert ANCHOR in body
    route.fulfill(response=response, body=body.replace(ANCHOR, ANCHOR + SEPIA_LINE))

  page.route("**/theme.js*", script)
  page.route("**/themes/sepia.css*", lambda route: route.fulfill(status=200, content_type="text/css", body=SEPIA_CSS))


def test_a_third_theme_is_a_choice_in_settings_and_a_step_of_the_header_cycle(portal_page):
  opened, expect = portal_page
  page = settings_tests.settings(lambda items, **kwargs: opened(items, before=with_sepia, scheme="dark", **kwargs))
  settings_tests.pick(page, "theme")
  options = page.locator("#set-control [data-value]")
  expect(options).to_have_text(["Auto", "Light", "Dark", "Sepia"])
  for at, value in enumerate(["auto", "light", "dark", "sepia"]):
    expect(options.nth(at)).to_have_attribute("data-value", value)
  page.locator('#set-control [data-value="sepia"]').click()
  expect(page.locator("html")).to_have_attribute("data-theme-shown", "sepia")
  expect(page.locator("html")).to_have_attribute("data-theme", "sepia")
  expect(page.locator("body")).to_have_css("background-color", "rgb(244, 236, 216)")
  # The setting says it, and it is kept for the next visit.
  expect(settings_tests.row(page, "theme").locator(".nk-item-state")).to_have_text("Sepia")
  page.reload()
  page.locator("#set-rows .nk-pane-row").first.wait_for()
  expect(page.locator("html")).to_have_attribute("data-theme-shown", "sepia")
  # The header's button cycles the list, and a theme with no glyph of its own wears its base's (light's).
  cycle = page.locator("[data-theme-cycle]")
  glyph = cycle.locator('[data-theme-glyph="light"]')
  expect(glyph).to_have_js_property("hidden", False)
  expect(cycle.locator('[data-theme-glyph="auto"]')).to_have_js_property("hidden", True)
  page.evaluate("document.querySelector('[data-theme-cycle]').click()")
  expect(page.locator("html")).not_to_have_attribute("data-theme", "sepia")
  expect(cycle.locator('[data-theme-glyph="auto"]')).to_have_js_property("hidden", False)


def test_a_kept_theme_that_left_the_list_is_automatic(portal_page):
  opened, expect = portal_page
  page = opened([], scheme="light", script="localStorage.setItem('nereus.theme', 'sepia')")
  expect(page.locator("html")).to_have_attribute("data-theme-shown", "light")
  expect(page.locator("html")).not_to_have_attribute("data-theme", "sepia")


@pytest.fixture
def nds_site():
  handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(REPO))
  handler.log_message = lambda *_: None
  server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
  threading.Thread(target=server.serve_forever, daemon=True).start()
  yield f"http://127.0.0.1:{server.server_address[1]}/nds/components/"
  server.shutdown()


ENTRIES = ["list-row", "expiry-chips", "serves-deployers", "fab", "state-chip"]


@pytest.mark.parametrize("entry", ENTRIES)
def test_every_nds_entry_draws_a_frame_per_theme_on_a_phone_and_a_desktop_and_a_picker_shows_one_alone(nds_site, entry):
  pytest.importorskip("playwright")
  from playwright import sync_api
  expect = sync_api.expect
  errors = []
  with sync_api.sync_playwright() as playwright:
    browser = navigation.chromium(playwright)
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    page.on("pageerror", lambda error: errors.append(str(error)))
    # Light and dark alone, as the list is today.
    page.goto(f"{nds_site}{entry}/index.html")
    expect(page.locator(".nds-picker button")).to_have_text(["All themes", "Light", "Dark"])
    expect(page.locator(".nds-gallery iframe")).to_have_count(4)
    # The same page with the third theme added to the list.
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    page.on("pageerror", lambda error: errors.append(str(error)))
    with_sepia(page)
    page.goto(f"{nds_site}{entry}/index.html")
    expect(page.locator(".nds-picker button")).to_have_text(["All themes", "Light", "Dark", "Sepia"])
    expect(page.locator(".nds-gallery iframe")).to_have_count(6)
    titles = [f"{name}, {size}" for size in ("390 px", "desktop") for name in ("Light", "Dark", "Sepia")]
    for title in titles:
      expect(page.locator(f'iframe[title="{title}"]')).to_have_count(1)
    # Each frame shows its own theme.
    for theme in ("light", "dark", "sepia"):
      name = theme.capitalize()
      frame = page.frame_locator(f'iframe[title="{name}, 390 px"]')
      expect(frame.locator("html")).to_have_attribute("data-theme-shown", theme)
    expect(page.frame_locator('iframe[title="Sepia, desktop"]').locator("body")).to_have_css("background-color", "rgb(244, 236, 216)")
    # The picker shows one theme alone, and all again.
    page.locator('.nds-picker [data-nds-pick="sepia"]').click()
    expect(page.locator('.nds-picker [data-nds-pick="sepia"]')).to_have_attribute("aria-pressed", "true")
    expect(page.locator(".nds-gallery figure:not([hidden])")).to_have_count(2)
    expect(page.locator(".nds-gallery figure:not([hidden]) iframe")).to_have_count(2)
    expect(page.locator('.nds-gallery figure[data-nds-theme="sepia"]')).to_have_count(2)
    expect(page.locator('.nds-gallery figure[data-nds-theme="light"]').first).to_be_hidden()
    page.locator('.nds-picker [data-nds-pick="all"]').click()
    expect(page.locator(".nds-gallery figure:not([hidden])")).to_have_count(6)
    browser.close()
  assert errors == []
