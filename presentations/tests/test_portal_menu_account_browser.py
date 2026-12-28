"""The account at the foot of the portal's menu (#4374) in headless Chromium, on the navigation tests' stand: the foot is the account
alone, and a press on it opens a small menu over it with Your profile, the theme, the language, Settings and Sign out. The theme and
the language change in place, by the pointer and by the keyboard, and are kept. A setting makes the foot a bar in its place. Skips when there is no browser."""
import importlib.machinery
import importlib.util
import pathlib
import re

import pytest

HERE = pathlib.Path(__file__).resolve().parent


def load(name, path):
  loader = importlib.machinery.SourceFileLoader(name, str(path))
  module = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
  loader.exec_module(module)
  return module


panels = load("menu_panels", HERE / "test_portal_menu_panels_browser.py")
navigation = panels.navigation
portal_page = navigation.portal_page
at, still = panels.at, panels.still
# A phone, a short one, a phone lying down, a tablet and a desktop.
SIZES = [(390, 844), (360, 640), (844, 390), (768, 1024), (1440, 900)]
LONG = {**navigation.ANA, "name": "Maria Aparecida dos Santos Albuquerque de Vasconcelos", "email": "maria.aparecida.dos.santos.albuquerque@example.com"}


def account_menu(page):
  return page.locator("#account-menu")


@pytest.mark.parametrize("locale,scheme", [("en-US", "light"), ("pt-BR", "dark")])
@pytest.mark.parametrize("size", SIZES)
def test_the_account_opens_a_small_menu_whole_over_the_foot(portal_page, size, locale, scheme):
  opened, expect = portal_page
  page = at(opened, size, locale=locale, scheme=scheme, person=LONG)
  english = locale == "en-US"
  navigation.open_menu(page)
  if size[0] < 600:
    navigation.settled(page, lambda box: box["x"] == 0)
  account = page.locator("#menu-account")
  # The foot is the account alone, its name and e-mail cut in one line each, never wider than the menu.
  expect(page.locator("#menu-foot button:visible")).to_have_count(1)
  expect(account).to_have_attribute("aria-expanded", "false")
  menu, foot = page.locator("#tabs").bounding_box(), account.bounding_box()
  assert foot["x"] >= menu["x"] and foot["x"] + foot["width"] <= menu["x"] + menu["width"] and foot["y"] + foot["height"] <= size[1], foot
  expect(page.get_by_role("button", name=LONG["name"])).to_have_count(1)
  account.click()
  expect(account).to_have_attribute("aria-expanded", "true")
  still(page)
  sheet = account_menu(page)
  expect(sheet.locator(".label")).to_have_text(["Your profile", "Theme", "Language", "Settings", "Sign out"] if english else ["Seu perfil", "Tema", "Idioma", "Configurações", "Sair"])
  # Over the foot, whole inside the menu; every target of a finger's size, and nothing cut.
  box = sheet.bounding_box()
  assert box["y"] >= 0 and box["y"] + box["height"] <= foot["y"] + 1 and box["x"] >= menu["x"] and box["x"] + box["width"] <= menu["x"] + menu["width"], box
  least = 44 if size[0] < 600 else 36
  for button in sheet.locator("button").all():
    button.scroll_into_view_if_needed()
    one = button.bounding_box()
    assert one["height"] >= least and one["width"] >= least and one["x"] >= box["x"] and one["x"] + one["width"] <= box["x"] + box["width"], one
  navigation.poll(page, "[...document.querySelectorAll('#account-menu .label')].filter((each) => { const words = document.createRange(); words.selectNodeContents(each); return words.getBoundingClientRect().width > each.getBoundingClientRect().width + 0.05; }).map((each) => each.textContent)", [])
  navigation.shot(page, f"menu-account-{size[0]}x{size[1]}-{locale}-{scheme}")
  # A second press shuts it.
  account.click()
  expect(sheet).to_be_hidden()


@pytest.mark.parametrize("size", [(390, 844), (1440, 900)])
def test_the_theme_and_the_language_change_in_the_menu_and_are_kept(portal_page, size):
  opened, expect = portal_page
  page = at(opened, size, scheme="light")
  root = page.locator("html")
  navigation.open_account(page)
  theme = page.get_by_role("group", name="Theme")
  expect(theme.get_by_role("button")).to_have_count(3)
  for name in ("Auto", "Light", "Dark"):
    expect(theme.get_by_role("button", name=name)).to_be_visible()
  expect(theme.get_by_role("button", name="Auto")).to_have_attribute("aria-pressed", "true")
  theme.get_by_role("button", name="Dark").click()
  expect(root).to_have_attribute("data-theme-shown", "dark")
  expect(theme.get_by_role("button", name="Dark")).to_have_attribute("aria-pressed", "true")
  expect(theme.get_by_role("button", name="Auto")).to_have_attribute("aria-pressed", "false")
  # The menu stays, so the other choice is one press away.
  page.get_by_role("group", name="Language").get_by_role("button", name="Português").click()
  expect(root).to_have_attribute("lang", "pt-BR")
  expect(account_menu(page).locator("#menu-signout .label")).to_have_text("Sair")
  expect(page.get_by_role("group", name="Idioma").get_by_role("button", name="Português")).to_have_attribute("aria-pressed", "true")
  page.reload()
  expect(root).to_have_attribute("data-theme-shown", "dark")
  expect(root).to_have_attribute("lang", "pt-BR")
  page.locator("#tabs[data-ready]").wait_for(state="attached")
  navigation.open_account(page)
  expect(page.get_by_role("group", name="Tema").get_by_role("button", name="Escuro")).to_have_attribute("aria-pressed", "true")


def test_a_theme_the_menu_does_not_hold_leaves_its_three_choices_unpressed(portal_page):
  opened, expect = portal_page
  themes = load("themes_tests", HERE / "test_themes_browser.py")
  page = at(opened, (1440, 900), before=themes.with_sepia, script="localStorage.setItem('nereus.theme', 'sepia')")
  navigation.open_account(page)
  expect(account_menu(page).locator("[data-theme-choice]")).to_have_count(3)
  expect(account_menu(page).locator('[data-theme-choice][aria-pressed="true"]')).to_have_count(0)


def test_the_menu_is_the_one_place_of_the_theme(portal_page):
  """Once signed in: the corner's theme button (#4583), there before the sign-in (test_portal_corner_theme_browser.py), is gone."""
  opened, expect = portal_page
  page = at(opened, (1440, 900))
  expect(page.locator("#shell-theme")).to_have_count(0)
  expect(page.locator("[data-theme-cycle]")).to_be_hidden()
  expect(page.locator("#status-bar .status-end button")).to_have_text(["nereus-local", "English"])


@pytest.mark.parametrize("size", [(390, 844), (768, 1024), (1440, 900)])
def test_the_account_s_menu_works_by_the_keyboard(portal_page, size):
  opened, expect = portal_page
  page = at(opened, size)
  account = page.locator("#menu-account")
  if size[0] < 600:
    page.locator("#menu").click()
  elif size[0] < 1000:
    page.locator("#menu-pin").click()
  account.focus()
  # Shut, nothing of it is on the keyboard's path.
  page.keyboard.press("Tab")
  expect(account_menu(page).locator(":focus")).to_have_count(0)
  account.focus()
  page.keyboard.press("Enter")
  expect(account).to_be_focused()
  for wanted in ("#menu-profile", '[data-theme-choice="auto"]', '[data-theme-choice="light"]', '[data-theme-choice="dark"]', '[data-language="en"]', '[data-language="pt-BR"]', "#menu-settings", "#menu-signout"):
    page.keyboard.press("Tab")
    expect(account_menu(page).locator(wanted)).to_be_focused()
  # Escape shuts it alone, and the focus is back on the account.
  page.keyboard.press("Escape")
  expect(account_menu(page)).to_be_hidden()
  expect(account).to_be_focused()
  if size[0] < 600:
    expect(page.locator("#tabs")).to_have_attribute("data-open", "")
  # The focus gone past its end shuts it too.
  page.keyboard.press("Enter")
  expect(account_menu(page)).to_be_visible()
  page.locator("#menu-signout").focus()
  # In a phone's drawer it is the page's last stop: the next is the browser's own, then the page's first.
  for _ in range(1 if size[0] >= 600 else 2):
    page.keyboard.press("Tab")
  expect(account_menu(page)).to_be_hidden()
  # Settings from the keyboard: the menu shuts and the focus is on what opened it, never on a hidden row.
  account.focus()
  page.keyboard.press("Enter")
  page.locator("#menu-settings").focus()
  page.keyboard.press("Enter")
  expect(page).to_have_url(re.compile("#/profile/preferences$"))
  expect(account_menu(page)).to_be_hidden()
  navigation.poll(page, "document.activeElement !== document.body && document.activeElement.getClientRects().length > 0 && getComputedStyle(document.activeElement).visibility === 'visible'", True)


@pytest.mark.parametrize("size", [(390, 844), (1440, 900)])
def test_a_press_elsewhere_shuts_it_and_its_rows_open_the_profile_and_the_settings(portal_page, size):
  opened, expect = portal_page
  page = at(opened, size)
  account = page.locator("#menu-account")
  navigation.open_account(page)
  page.locator("#tabs .drawer-product").click()
  expect(account_menu(page)).to_be_hidden()
  account.click()
  page.locator("#menu-profile").click()
  expect(page).to_have_url(re.compile("#/profile$"))
  expect(account_menu(page)).to_be_hidden()
  # On the profile the account carries the mark, and its menu says which row; opened again, it starts shut.
  navigation.open_menu(page)
  expect(account).to_have_attribute("aria-current", "true")
  expect(account_menu(page)).to_be_hidden()
  account.click()
  expect(page.locator("#menu-profile")).to_have_attribute("aria-current", "page")
  page.locator("#menu-settings").click()
  expect(page).to_have_url(re.compile("#/profile/preferences$"))
  navigation.open_account(page)
  expect(page.locator("#menu-settings")).to_have_attribute("aria-current", "page")
  expect(page.locator("#menu-profile")).not_to_have_attribute("aria-current", "page")


def test_the_device_s_back_shuts_the_account_s_menu_then_the_menu(portal_page):
  opened, expect = portal_page
  page = at(opened, (390, 844), script=panels.WATCHER)
  back = lambda: page.evaluate("window.deviceBack()")
  navigation.open_account(page)
  assert back() is True
  expect(account_menu(page)).to_be_hidden()
  expect(page.locator("#menu-account")).to_be_focused()
  expect(page.locator("#tabs")).to_have_attribute("data-open", "")
  assert back() is True
  expect(page.locator("#tabs")).not_to_have_attribute("data-open", "")
  assert back() is False


@pytest.mark.parametrize("size", [(360, 640), (768, 1024), (1440, 900)])
def test_sign_out_in_the_menu_ends_the_session(portal_page, size):
  opened, expect = portal_page
  page = at(opened, size)
  # The stand's sign-in library has no sign-out: give it one that says it ran.
  page.evaluate("() => { window.oidc.UserManager.prototype.signoutRedirect = function () { document.body.dataset.signedOut = 'yes'; return Promise.resolve(); }; }")
  navigation.open_account(page)
  expect(page.locator("body")).not_to_have_attribute("data-signed-out", "yes")
  page.locator("#menu-signout").click()
  expect(page.locator("body")).to_have_attribute("data-signed-out", "yes")


def test_shut_the_account_s_menu_is_off_the_keyboard_s_path_at_once(portal_page):
  opened, expect = portal_page
  page = at(opened, (1440, 900))
  navigation.open_account(page)
  # In the same turn as Escape, while it still fades: no row of it takes the focus.
  taken = page.evaluate("""() => {
    document.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape", bubbles: true }));
    document.getElementById("menu-settings").focus();
    return document.activeElement.id;
  }""")
  assert taken != "menu-settings"
  navigation.open_account(page)
  page.locator("#menu-settings").focus()
  expect(page.locator("#menu-settings")).to_be_focused()


# ---- As a bar: the setting Your account in the menu, kept per device.

BAR = "try { localStorage.setItem('nereus.account', 'bar'); } catch (error) {}"


# With the last width of the side menu put away and the first ones of the pinned menu.
@pytest.mark.parametrize("size", [*SIZES, (999, 800), (1000, 800), (1280, 800)])
def test_as_a_bar_the_foot_holds_the_account_the_theme_and_settings(portal_page, size):
  opened, expect = portal_page
  page = at(opened, size, scheme="light", person=LONG, script=BAR)
  navigation.open_menu(page)
  if size[0] < 600:
    navigation.settled(page, lambda box: box["x"] == 0)
  foot = page.locator("#menu-foot")
  expect(foot.locator("button:visible")).to_have_count(3)
  menu, boxes = page.locator("#tabs").bounding_box(), [each.bounding_box() for each in foot.locator("button:visible").all()]
  # In one row, each of a finger's size, whole inside the menu, a long name cut.
  assert all(box["width"] >= 44 and box["height"] >= 44 for box in boxes), boxes
  assert boxes[0]["x"] >= menu["x"] and boxes[-1]["x"] + boxes[-1]["width"] <= menu["x"] + menu["width"], boxes
  assert all(before["x"] + before["width"] <= after["x"] + 1 for before, after in zip(boxes, boxes[1:])), boxes
  assert boxes[-1]["y"] + boxes[-1]["height"] <= size[1]
  # No menu, and no language: it is in Preferences.
  expect(account_menu(page)).to_be_hidden()
  expect(page.locator("#menu-account")).not_to_have_attribute("aria-expanded", re.compile("."))
  expect(foot.locator("[data-language]:visible")).to_have_count(0)
  navigation.shot(page, f"menu-bar-{size[0]}x{size[1]}")
  # The theme opens its choices in the account's place; one chosen, they go and the focus is back on the theme.
  opener = page.locator("#foot-theme")
  opener.click()
  expect(opener).to_have_attribute("aria-expanded", "true")
  expect(page.locator("#menu-account")).to_be_hidden()
  choices = page.get_by_role("group", name="Theme").get_by_role("button")
  expect(choices).to_have_count(3)
  first, last = choices.first.bounding_box(), page.locator("#foot-settings").bounding_box()
  assert first["x"] >= menu["x"] + 4 and last["x"] + last["width"] <= menu["x"] + menu["width"], (first, last)
  navigation.shot(page, f"menu-bar-themes-{size[0]}x{size[1]}")
  page.get_by_role("group", name="Theme").get_by_role("button", name="Dark").click()
  expect(page.locator("html")).to_have_attribute("data-theme-shown", "dark")
  expect(opener).to_have_attribute("aria-expanded", "false")
  expect(opener).to_be_focused()
  expect(page.locator("#menu-account")).to_be_visible()
  # From the keyboard the focus goes to the choice in force, since the three come before their button in the page.
  page.keyboard.press("Enter")
  expect(page.get_by_role("group", name="Theme").get_by_role("button", name="Dark")).to_be_focused()
  page.keyboard.press("Shift+Tab")
  expect(page.get_by_role("group", name="Theme").get_by_role("button", name="Light")).to_be_focused()
  # Escape shuts them too, and nothing else.
  page.keyboard.press("Escape")
  expect(opener).to_have_attribute("aria-expanded", "false")
  expect(opener).to_be_focused()
  if size[0] < 600:
    expect(page.locator("#tabs")).to_have_attribute("data-open", "")


def test_a_phone_with_its_bar_of_destinations_keeps_its_avatar_and_has_no_foot(portal_page):
  opened, expect = portal_page
  page = opened([*navigation.PRESENTATIONS, navigation.TIDE, navigation.USAGE], script=BAR)
  page.locator("#tabs[data-ready]").wait_for(state="attached")
  expect(page.locator("html")).to_have_attribute("data-account", "bar")
  expect(page.locator("html")).to_have_attribute("data-nav", "bar")
  expect(page.locator("#menu-foot")).to_be_hidden()
  page.locator("#avatar").click()
  expect(page).to_have_url(re.compile("#/profile$"))


@pytest.mark.parametrize("size", [(390, 844), (1440, 900)])
def test_the_setting_switches_the_foot_both_ways_and_survives_a_reload(portal_page, size):
  opened, expect = portal_page
  page = at(opened, size)
  setting = page.locator('#profile-cards [data-item="account"]')
  page.evaluate("location.hash = '#/profile/preferences/account'")
  expect(setting.locator(".nk-setting-label")).to_have_text("Your account in the menu")
  expect(setting.locator('[aria-pressed="true"]')).to_have_text("Menu")
  setting.locator('[data-value="bar"]').click()
  navigation.open_menu(page)
  # Settings is the button marked, the account is not; the account opens the profile.
  expect(page.locator("#foot-settings")).to_have_attribute("aria-current", "page")
  expect(page.locator("#menu-account")).not_to_have_attribute("aria-current", re.compile("."))
  page.reload()
  page.locator("#tabs[data-ready]").wait_for(state="attached")
  expect(page.locator("html")).to_have_attribute("data-account", "bar")
  navigation.open_menu(page)
  page.locator("#menu-account").click()
  expect(page).to_have_url(re.compile("#/profile$"))
  expect(page.locator("#menu-account")).to_have_attribute("aria-current", "page")
  navigation.open_menu(page)
  page.locator("#foot-settings").click()
  expect(page).to_have_url(re.compile("#/profile/preferences$"))
  setting.locator('[data-value="menu"]').click()
  navigation.open_account(page)
  expect(page.locator("#foot-theme, #foot-settings").first).to_be_hidden()
  expect(page.locator("#menu-settings")).to_have_attribute("aria-current", "page")
