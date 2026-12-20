"""The NDS's expiry chips (#3438, nds/components/expiry-chips; the mockup docs/specs/0017-user-onboarding/project-picker-v2.html):
the page served as the docs site serves it shows both lists drawn by expiry.js's one drawer (an Environment's: 1h, 4h, 1d,
7d, Never, Custom; an invitation's: 1h, 4h, 1d, 7d, 30d, Custom), each chip carrying its id in data-expiry, a press sets
aria-pressed, Custom shows the duration field in the Environment's list, and the page says the owner approved it. Skips when there
is no browser."""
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


teams = load("teams_browser", HERE / "test_teams_browser.py")


@pytest.fixture
def nds_url():
  handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(REPO))
  handler.log_message = lambda *_: None
  server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
  threading.Thread(target=server.serve_forever, daemon=True).start()
  yield f"http://127.0.0.1:{server.server_address[1]}/nds/components/expiry-chips/index.html"
  server.shutdown()


def opened(nds_url, scheme, size, errors):
  from playwright import sync_api
  playwright = sync_api.sync_playwright().start()
  browser = teams.org.baseline.navigation.chromium(playwright)
  page = browser.new_page(viewport=size, color_scheme=scheme, reduced_motion="reduce")
  page.on("pageerror", lambda error: errors.append(str(error)))
  page.goto(f"{nds_url}?theme={scheme}")
  return playwright, browser, page


@pytest.mark.parametrize("scheme,size", [("light", {"width": 390, "height": 844}), ("dark", {"width": 390, "height": 844}), ("light", {"width": 1280, "height": 900}), ("dark", {"width": 1280, "height": 900})])
def test_the_nds_page_shows_both_lists_their_chips_and_labels_and_a_press_sets_aria_pressed(nds_url, scheme, size):
  pytest.importorskip("playwright")
  from playwright import sync_api
  expect = sync_api.expect
  errors = []
  playwright, browser, page = opened(nds_url, scheme, size, errors)
  try:
    expect(page.locator("html")).to_have_attribute("data-theme", scheme)
    environment = page.locator("#nds-environment")
    invitation = page.locator("#nds-invitation")
    expect(environment.locator("[data-expiry]")).to_have_text(["1h", "4h", "1d", "7d", "Never", "Custom"])
    expect(invitation.locator("[data-expiry]")).to_have_text(["1h", "4h", "1d", "7d", "30d", "Custom"])
    expect(environment.locator("[data-expiry]")).to_have_count(6)
    for chip, expected in [(environment, ["1h", "4h", "1d", "7d", "never", "custom"]), (invitation, ["1h", "4h", "1d", "7d", "30d", "custom"])]:
      for at, id in enumerate(expected):
        expect(chip.locator("[data-expiry]").nth(at)).to_have_attribute("data-expiry", id)
    expect(environment.locator('[role="group"]')).to_have_attribute("aria-label", "Expiry")
    expect(invitation.locator('[role="group"]')).to_have_attribute("aria-label", "Invitation expiry")
    # A press sets aria-pressed on that chip only.
    expect(invitation.locator('[data-expiry="7d"]')).to_have_attribute("aria-pressed", "true")
    invitation.locator('[data-expiry="30d"]').click()
    expect(invitation.locator('[data-expiry="30d"]')).to_have_attribute("aria-pressed", "true")
    expect(invitation.locator('[data-expiry="7d"]')).to_have_attribute("aria-pressed", "false")
    expect(environment.locator('[data-expiry="4h"]')).to_have_attribute("aria-pressed", "true")
    environment.locator('[data-expiry="never"]').click()
    expect(environment.locator('[data-expiry="never"]')).to_have_attribute("aria-pressed", "true")
    expect(environment.locator('[data-expiry="4h"]')).to_have_attribute("aria-pressed", "false")
    # Custom shows the duration field in the Environment's list, and only then.
    expect(environment.locator(".nk-expiry-custom")).to_be_hidden()
    environment.locator('[data-expiry="custom"]').click()
    expect(environment.locator('[data-expiry="custom"]')).to_have_attribute("aria-pressed", "true")
    expect(environment.locator(".nk-expiry-custom input")).to_be_visible()
    # After Never, Custom opens empty with no error; typing then erasing shows it (#3466).
    environment.locator('[data-expiry="never"]').click()
    environment.locator('[data-expiry="custom"]').click()
    field = environment.locator(".nk-expiry-custom")
    expect(field.locator("input")).to_have_value("")
    expect(environment.locator(".nk-expiry-said")).to_have_text("")
    expect(field).not_to_have_attribute("data-invalid", "")
    field.locator("input").press_sequentially("3")
    field.locator("input").press("Backspace")
    expect(environment.locator(".nk-expiry-said")).to_have_text("A duration is needed.")
    expect(field).to_have_attribute("data-invalid", "")
    # The invitation's Custom shows its field as in the portal, with its check and its 30-day limit (#3476).
    custom = invitation.locator(".nk-expiry-custom")
    expect(custom).to_be_hidden()
    invitation.locator('[data-expiry="custom"]').click()
    expect(custom.locator("input")).to_be_visible()
    expect(custom.locator("input")).to_have_attribute("placeholder", "12h")
    expect(custom).to_contain_text("Custom span")
    custom.locator("input").fill("2d12h")
    expect(invitation.locator(".nk-expiry-said")).to_have_text("")
    custom.locator("input").fill("31d")
    expect(invitation.locator(".nk-expiry-said")).to_have_text("An invitation lasts 30 days at most.")
    expect(custom).to_have_attribute("data-invalid", "")
    custom.locator("input").fill("2w")
    expect(invitation.locator(".nk-expiry-said")).to_have_text("Write a span such as 12h or 2d.")
    # The invitation's chips are the Environment's size.
    page.wait_for_function("([a, b]) => { const x = a.getBoundingClientRect(), y = b.getBoundingClientRect(); return x.height === y.height && x.height >= 40; }", arg=[invitation.locator('[data-expiry="1h"]').element_handle(), environment.locator('[data-expiry="1h"]').element_handle()])
    # Both lists wrap flush as in the portal (#3438): no kit padding, wrapping on more than one line.
    for list_ in (environment, invitation):
      page.wait_for_function("(row) => { const style = getComputedStyle(row); return style.paddingLeft === '0px' && style.flexWrap === 'wrap'; }", arg=list_.locator(".nk-chips").element_handle())
    # The page says the owner approved it (2026-12-18), with no proposal banner.
    expect(page.locator(".nds-head p")).to_have_text("Component · Beta · 0.1.1 · approved by the owner on 2026-12-18")
    expect(page.locator("#nds-proposed")).to_have_count(0)
  finally:
    browser.close()
    playwright.stop()
  assert errors == []


def test_the_nds_gallery_shows_the_page_four_times_and_says_it_is_approved(nds_url):
  pytest.importorskip("playwright")
  from playwright import sync_api
  expect = sync_api.expect
  errors = []
  with sync_api.sync_playwright() as playwright:
    browser = teams.org.baseline.navigation.chromium(playwright)
    gallery = browser.new_page(viewport={"width": 1440, "height": 900})
    gallery.on("pageerror", lambda error: errors.append(str(error)))
    gallery.goto(nds_url)
    expect(gallery.locator("iframe")).to_have_count(4)
    expect(gallery.locator(".nds-head p")).to_have_text("Component · Beta · 0.1.1 · approved by the owner on 2026-12-18")
    expect(gallery.locator("#nds-proposed")).to_have_count(0)
    frame = gallery.frame_locator("iframe").first
    expect(frame.locator("#nds-invitation [data-expiry]")).to_have_count(6)
    browser.close()
  assert errors == []
