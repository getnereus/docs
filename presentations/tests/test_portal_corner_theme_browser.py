"""The theme button beside PT | EN on the portal's screens before the sign-in (#4583), in headless Chromium on the accept screen's
stand: in the corner of the start, the signed-out, the invitation and the failure screens, on a phone, a narrow one and a
desktop, in both languages; each press goes through automatic, light and dark, and the choice is kept. The signed-in shell has
none (test_portal_menu_account_browser.py). Set NEREUS_SHOTS to a folder to keep the screenshots. Skips when there is no browser."""
import importlib.machinery
import importlib.util
import pathlib

import pytest

HERE = pathlib.Path(__file__).resolve().parent


def load(name, path):
  loader = importlib.machinery.SourceFileLoader(name, str(path))
  module = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
  loader.exec_module(module)
  return module


accept = load("accept_screen", HERE / "test_accept_browser.py")
baseline = accept.baseline
navigation = baseline.navigation
still_page = baseline.still_page

PHONE, NARROW, DESK = (390, 844), (320, 568), (1280, 800)
# The accept stand's stand-in, with the removeUser the signed-out address calls, and a sign-in the page shows was asked (the
# portal's CSP refuses wait_for_function's string).
OIDC = (accept.OIDC.replace("getUser()", "removeUser() { return Promise.resolve(); }\n    getUser()")
        .replace("window.__signin = args;", "window.__signin = args; document.documentElement.dataset.asked = 'yes';"))
NAMES = {"en": {"auto": "Theme: automatic", "light": "Theme: light", "dark": "Theme: dark"},
         "pt-BR": {"auto": "Tema: automático", "light": "Tema: claro", "dark": "Tema: escuro"}}
MARKS = {"auto": "◐", "light": "☼", "dark": "☾"}


def on_screen(opened, expect, screen, size):
  """The portal before any sign-in, at one of its screens; the device is dark."""
  stand = accept.Stand()
  start = {"signed-out": "signed-out", "accept": f"invitations/accept#{accept.TOKEN}"}.get(screen, "")

  def opened_with_stub():
    page = opened(stand, size, "dark", accept.NOW)
    page.route("**/vendor/oidc-client-ts-3.5.0.min.js", lambda route: route.fulfill(content_type="text/javascript", body=OIDC))
    if screen == "failed":
      page.route("**/config.json", lambda route: route.fulfill(status=500, body=""))
    return page

  page = opened_with_stub()
  if screen == "start":
    # The first load of a tab asks the login server without a screen (#1256); the next one shows the start.
    page.goto(stand.url + "/")
    expect(page.locator("html")).to_have_attribute("data-asked", "yes")
  page.goto(stand.url + "/" + start)
  expect(page.locator(f"#{screen}")).to_be_visible()
  return page


def assert_corner(page, expect, size):
  """One pill at the top right: PT, EN, then the theme, a thumb's target like theirs; over nothing, inside the window."""
  button = page.locator("nav.lang [data-theme-cycle]")
  expect(button).to_be_visible()
  pill, own = page.locator("nav.lang").bounding_box(), button.bounding_box()
  pt, en = (page.locator(f'nav.lang [data-language="{code}"]').bounding_box() for code in ("pt-BR", "en"))
  assert en["x"] + en["width"] <= own["x"] and own["x"] + own["width"] <= pill["x"] + pill["width"] + 0.5, (en, own, pill)
  assert own["height"] >= en["height"] and own["width"] >= min(pt["width"], en["width"]), (own, pt, en)
  assert abs((own["y"] + own["height"] / 2) - (en["y"] + en["height"] / 2)) <= 1, (own, en)
  assert pill["x"] >= 0 and pill["x"] + pill["width"] <= size[0] and pill["y"] >= 0, pill
  card = page.locator("main.card").bounding_box()
  assert pill["y"] + pill["height"] <= card["y"] or pill["x"] >= card["x"] + card["width"], (pill, card)
  baseline.assert_no_overflow(page)


def assert_theme(page, expect, language, choice):
  shown = "dark" if choice == "auto" else choice
  button = page.locator("nav.lang [data-theme-cycle]")
  expect(page.locator("html")).to_have_attribute("data-theme-shown", shown)
  expect(button).to_have_accessible_name(NAMES[language][choice])
  expect(button.locator('[aria-hidden="true"]')).to_have_text(MARKS[choice])


@pytest.mark.parametrize("size", [PHONE, NARROW, DESK])
@pytest.mark.parametrize("screen", ["start", "signed-out", "accept", "failed"])
def test_the_theme_button_is_beside_the_language_before_the_sign_in(still_page, screen, size):
  opened, expect = still_page
  page = on_screen(opened, expect, screen, size)
  for language, press in (("en", "EN"), ("pt-BR", "PT")):
    page.locator("nav.lang").get_by_role("button", name=press).click()
    expect(page.locator("html")).to_have_attribute("lang", language)
    assert_theme(page, expect, language, "auto")
    assert_corner(page, expect, size)
    if screen == "start":
      page.evaluate("document.activeElement.blur()")
      navigation.shot(page, f"theme-{size[0]}x{size[1]}-{language}")


@pytest.mark.parametrize("language", ["en", "pt-BR"])
@pytest.mark.parametrize("size", [PHONE, DESK])
def test_each_press_changes_the_theme_and_its_name_and_a_reload_keeps_it(still_page, size, language):
  opened, expect = still_page
  page = on_screen(opened, expect, "signed-out", size)
  page.locator(f'nav.lang [data-language="{language}"]').click()
  button = page.locator("nav.lang [data-theme-cycle]")
  assert_theme(page, expect, language, "auto")
  for choice in ("light", "dark", "auto", "light"):
    button.click()
    assert_theme(page, expect, language, choice)
    if size == PHONE and language == "en" and choice == "light":
      page.evaluate("document.activeElement.blur()")
      navigation.shot(page, "theme-phone-light")
  page.reload()
  assert_theme(page, expect, language, "light")


def test_the_keyboard_reaches_the_theme_button_and_presses_it(still_page):
  opened, expect = still_page
  page = on_screen(opened, expect, "signed-out", DESK)
  expect(page.locator("nav.lang [data-theme-cycle]")).to_be_visible()
  stops = baseline.tabbed(page)
  baseline.assert_focus_shows(stops)
  page.locator('nav.lang [data-language="en"]').focus()
  page.keyboard.press("Tab")
  expect(page.locator("nav.lang [data-theme-cycle]")).to_be_focused()
  page.keyboard.press("Enter")
  assert_theme(page, expect, "en", "light")
  page.keyboard.press("Space")
  assert_theme(page, expect, "en", "dark")
