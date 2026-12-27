"""Preferences (#4373), the section of Your profile that Settings (#2951) became, in the real portal (index.html, app.js,
profile.js, settings.js, prefs.js, kit.css) on a stand-in API: the gear at the menu's foot opens it, each setting is a row
with its control, About is the last card, and a Reef's screen placed in Settings is a section of its own. Each setting
changes what it says and survives a reload; each address of Settings opens the section that has it. Skips when there is no
browser."""
import pathlib
import re

import pytest

HERE = pathlib.Path(__file__).resolve().parent


def load(name, path):
  import importlib.machinery
  import importlib.util
  loader = importlib.machinery.SourceFileLoader(name, str(path))
  module = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
  loader.exec_module(module)
  return module


navigation = load("portal_navigation", HERE / "test_portal_navigation_browser.py")
portal_page = navigation.portal_page

# A Reef's screen placed in Settings: its element says its name and nothing of its row in the hub.
NOTIFICATIONS = {"reef": "webpush", "tab": "Notifications", "element": "nereus-notes", "module": "notes.js", "icon": "notifications", "place": "settings",
                 "source": """customElements.define("nereus-notes", class extends HTMLElement {
  connectedCallback() {
    const name = document.createElement("p");
    name.className = "notes";
    name.textContent = "What is pushed";
    this.replaceChildren(name);
  }
});
"""}
APPROVALS = {"reef": "authorization", "tab": "Approvals", "element": "nereus-approvals", "module": "approvals.js", "icon": "shield"}


CARDS = "#profile-cards"


def settings(opened, width=1440, height=900, locale="en-US", items=(NOTIFICATIONS, APPROVALS), hash="#/profile/preferences", api=None, ready=f"{CARDS} [data-item]"):
  page = opened(list(items), width=width, height=height, locale=locale, api=api)
  page.evaluate(f"location.hash = {hash!r}")
  page.locator(ready).first.wait_for()
  return page


def row(page, setting):
  return page.locator(f'{CARDS} [data-item="{setting}"]')


def test_the_gear_opens_preferences_in_the_profile(portal_page):
  opened, expect = portal_page
  page = opened([NOTIFICATIONS, APPROVALS], width=1440, height=900)
  navigation.open_account(page)
  page.locator("#menu-settings").click()
  row(page, "theme").wait_for()
  assert navigation.at_hash(page) == "#/profile/preferences"
  # Settings is the row marked in the account's menu while Preferences shows, Your profile in every other section (#4374).
  expect(page.locator("#menu-settings")).to_have_attribute("aria-current", "page")
  expect(page.locator("#menu-profile")).not_to_have_attribute("aria-current", "page")
  expect(page.locator("#profile-title")).to_have_text("Preferences")
  expect(page.locator("#app-title")).to_have_text("Preferences")
  expect(page.locator("#app-subtitle")).to_have_text("Your profile")
  # Eight settings in three cards, each this device's, then About.
  expect(page.locator(f"{CARDS} .nk-card-title")).to_have_text(["LookThis device", "Language and timeThis device", "Lists and menuThis device", "About"])
  expect(page.locator(f"{CARDS} [data-item]:visible .nk-setting-label")).to_have_text(
    ["Theme", "Density", "Language", "Clock", "Open the first item", "Live updates", "Menu", "Your account in the menu", "Portal 0.1.0"])
  expect(row(page, "density").locator(".nk-setting-line")).to_have_text("How tall each row is")
  expect(row(page, "theme").locator("[data-value]")).to_have_text(["Auto", "Light", "Dark"])
  expect(row(page, "theme").locator('[aria-pressed="true"]')).to_have_text("Auto")
  # No screen named Settings is left, and no tab of it.
  expect(page.locator("#settings, #reef-tabs [data-own]")).to_have_count(0)
  expect(page.locator('#tabs [data-tab="webpush"]')).to_have_count(0)
  page.locator('#profile-rows [data-section="you"]').click()
  expect(page.locator("#menu-profile")).to_have_attribute("aria-current", "page")
  expect(page.locator("#menu-settings")).not_to_have_attribute("aria-current", "page")


def test_each_setting_changes_what_it_says_and_survives_a_reload(portal_page):
  opened, expect = portal_page
  page = settings(opened, api=navigation.desktop_api(navigation.ENVIRONMENTS))
  root = page.locator("html")
  choices = [("theme", "dark", "data-theme", "dark"), ("menu", "away", "data-menu", "away"), ("density", "compact", "data-density", "compact"), ("clock", "24", "data-clock", "24"), ("account", "bar", "data-account", "bar")]
  for setting, value, attribute, shown in choices:
    chosen = row(page, setting).locator(f'[data-value="{value}"]')
    chosen.click()
    expect(chosen).to_have_attribute("aria-pressed", "true")
    # The control that changed keeps the focus.
    expect(chosen).to_be_focused()
    expect(root).to_have_attribute(attribute, shown)
  for setting, attribute in [("first", "data-first-item"), ("live", "data-live")]:
    row(page, setting).locator(".nk-switch").click()
    expect(row(page, setting).locator(".nk-switch")).to_have_attribute("aria-checked", "false")
    expect(root).to_have_attribute(attribute, "off")
  # Density reaches the hub's own rows, and its row says the theme chosen.
  expect(page.locator("#profile-split")).to_have_attribute("data-density", "compact")
  says = page.locator('#profile-rows [data-section="preferences"] .nk-pane-row-meta')
  expect(says).to_have_text("Dark theme · English")
  # The language: the portal's words follow at once.
  row(page, "language").locator('[data-value="pt-BR"]').click()
  expect(page.locator("#profile-title")).to_have_text("Preferências")
  expect(says).to_have_text("Tema escuro · Português")
  expect(page.locator(f"{CARDS} .nk-card-title").first).to_have_text("AparênciaEste dispositivo")
  page.reload()
  row(page, "theme").wait_for()
  for attribute, shown in [("data-theme", "dark"), ("data-menu", "away"), ("data-density", "compact"), ("data-clock", "24"), ("data-first-item", "off"), ("data-live", "off"), ("data-account", "bar")]:
    expect(root).to_have_attribute(attribute, shown)
  expect(page.locator("html")).to_have_attribute("lang", "pt-BR")
  expect(row(page, "density").locator('[aria-pressed="true"]')).to_have_text("Compacta")
  # Open the first item off: the Environments open with nothing chosen, in compact rows; live updates off says Manual.
  navigation.through_the_menu(page, "environments")
  page.locator("#env-rows:not([hidden])").wait_for()
  expect(page.locator("#env-nothing")).to_be_visible()
  expect(page.locator("#env-split")).to_have_attribute("data-density", "compact")
  expect(page.locator("#shell-live-text")).to_have_text("Manual")
  # The 24-hour clock: the time of the last read has no AM or PM.
  expect(page.locator("#env-list > .nk-refresh .nk-refresh-text")).to_have_text(re.compile(r"^Atualizado às \d\d:\d\d$"))


def test_a_phone_with_its_bar_of_destinations_has_no_setting_for_the_account_in_the_menu(portal_page):
  opened, expect = portal_page
  page = settings(opened, width=390, height=844)
  expect(page.locator("html")).to_have_attribute("data-nav", "bar")
  expect(row(page, "menu")).to_be_visible()
  expect(row(page, "account")).to_have_count(0)
  # The window made wide has a menu with a foot, and the setting with it; narrow again, neither.
  page.set_viewport_size({"width": 1024, "height": 768})
  expect(row(page, "account")).to_be_visible()
  page.set_viewport_size({"width": 390, "height": 844})
  expect(row(page, "account")).to_have_count(0)


def test_about_names_the_instance_and_folds_each_reef_s_version(portal_page):
  opened, expect = portal_page
  page = settings(opened)
  expect(row(page, "version").locator(".nk-setting-label")).to_have_text("Portal 0.1.0")
  expect(row(page, "version").locator(".nk-setting-line")).to_contain_text("nereus-local")
  details = page.locator("#profile-versions")
  expect(details).to_have_attribute("aria-expanded", "false")
  expect(page.locator("#profile-reef-versions")).to_be_hidden()
  details.click()
  expect(details).to_have_attribute("aria-expanded", "true")
  expect(page.locator("#profile-reef-versions .nk-setting-label")).to_have_text(["Notifications", "Approvals"])
  expect(page.locator("#profile-reef-versions .nk-setting-line").first).to_contain_text("webpush Reef · ")


def test_a_reef_s_screen_placed_in_settings_is_a_section_of_its_own(portal_page):
  opened, expect = portal_page
  page = settings(opened)
  page.locator('#profile-rows [data-section="notifications"]').click()
  assert navigation.at_hash(page) == "#/profile/notifications"
  expect(page.locator("#profile nereus-notes .notes")).to_have_text("What is pushed")
  expect(page.locator("#profile-title")).to_have_text("Notifications")
  expect(page.locator(CARDS)).to_be_hidden()
  # The Reef says nothing of its row, and the row says nothing for it.
  expect(page.locator('#profile-rows [data-section="notifications"] .nk-pane-row-meta')).to_have_text("")
  page.locator('#profile-rows [data-section="preferences"]').click()
  expect(page.locator("#profile nereus-notes")).to_be_hidden()


@pytest.mark.parametrize("width", [390, 1440])
@pytest.mark.parametrize("old,address,title", [
  ("#/settings", "#/profile/preferences", "Preferences"),
  ("#/settings/general", "#/profile/preferences", "Preferences"),
  ("#/settings/general/clock", "#/profile/preferences/clock", "Preferences"),
  ("#/settings/about", "#/profile/preferences/about", "Preferences"),
  ("#/settings/about/reef-webpush", "#/profile/preferences/reef-webpush", "Preferences"),
  ("#/settings/notifications", "#/profile/notifications", "Notifications"),
])
def test_an_address_of_settings_opens_the_section_that_has_it(portal_page, width, old, address, title):
  opened, expect = portal_page
  page = opened([NOTIFICATIONS, APPROVALS], width=width, height=844)
  page.evaluate("location.hash = '#/authorization/approvals'")
  page.locator("#screen:not([hidden]) nereus-approvals").wait_for(state="attached")
  page.evaluate(f"location.hash = {old!r}")
  expect(page.locator("#profile-title")).to_have_text(title)
  assert navigation.at_hash(page) == address
  if address.count("/") == 3:
    named = page.locator("#profile-about") if old.endswith("about") else row(page, old.rsplit("/", 1)[1])
    expect(named).to_be_in_viewport()
  # The old address is no step of the history: the browser's Back leaves the profile.
  page.go_back()
  expect(page.locator("#profile")).to_be_hidden()
  assert navigation.at_hash(page) == "#/authorization/approvals"


def test_the_status_bar_s_language_opens_its_setting(portal_page):
  opened, expect = portal_page
  page = opened([NOTIFICATIONS, APPROVALS], width=1440, height=900)
  page.locator("#shell-language").click()
  assert navigation.at_hash(page) == "#/profile/preferences/language"
  expect(row(page, "language").locator('[aria-pressed="true"]')).to_be_focused()


def test_a_phone_opens_preferences_in_the_hub_s_place_and_the_back_arrow_returns(portal_page):
  opened, expect = portal_page
  page = settings(opened, width=390, height=844)
  expect(page.locator("#profile-hub")).to_be_hidden()
  expect(page.locator("#app-back")).to_be_visible()
  page.locator("#app-back").click()
  expect(page.locator("#profile-hub")).to_be_visible()
  assert navigation.at_hash(page) == "#/profile"


WEBPUSH = HERE.parents[2] / "controllers" / "webpush" / "ui"
NOTIFICATIONS_API = {
  "/v1/notifications/subscriptions": (200, {"items": []}),
  "/v1/notifications/preferences": (200, {"items": [{"spec": {"waiting": True, "decided": False}}]}),
}


def real_notifications(monkeypatch):
  """The webpush Reef's real screen: its module as the stand's source, the files it imports served beside it."""
  files = navigation.portal.files()
  monkeypatch.setattr(navigation.portal, "files", lambda: {**files, **{f"/reefs/webpush/ui/{path.name}": path for path in WEBPUSH.iterdir() if path.suffix in (".js", ".css")}})
  return {**NOTIFICATIONS, "element": "nereus-devices", "module": "devices.js", "source": (WEBPUSH / "devices.js").read_text()}


def test_notifications_is_the_webpush_screen_in_cards(portal_page, monkeypatch):
  opened, expect = portal_page
  page = settings(opened, items=(real_notifications(monkeypatch), APPROVALS), hash="#/profile/notifications", api=NOTIFICATIONS_API,
                  ready="#profile nereus-devices .nk-setting-label:not(.nk-skeleton)")
  screen = page.locator("#profile nereus-devices")
  # The portal answers this device; with no push key on the stand it cannot be switched, and still has its row.
  expect(screen.locator(".nk-setting-label")).to_have_text(["Receive notifications", "Count on the app's icon", "A request waits for my decision", "My request is decided", "What I asked for is ready"])
  expect(screen.locator(".nk-card-title")).to_have_text([re.compile("^On this device"), re.compile("^What is sent")])
  expect(screen).not_to_have_attribute("data-frame", "split")
  expect(screen.locator(".nk-pane-row")).to_have_count(0)
  expect(screen.get_by_role("switch", name="What I asked for is ready")).to_have_attribute("aria-checked", "false")
  expect(screen.get_by_role("switch", name="A request waits for my decision")).to_have_attribute("aria-checked", "true")
  expect(page.locator('#profile-rows [data-section="notifications"] .nk-pane-row-meta')).to_have_text("Not available on this device · 1 of 3 kinds")
  expect(page.locator("#app-title")).to_have_text("Notifications")


# Each visible settings row under a root: its text's box, its label's height and line height, and the boxes of the controls
# after its text (#3040).
ROWS = """(root) => [...document.querySelectorAll(root)].flatMap((each) => [each, ...each.querySelectorAll(".nk-setting")]).filter((row) => row.matches(".nk-setting")).filter((row) => row.getClientRects().length).map((row) => {
  const text = row.querySelector(":scope > .nk-setting-text");
  const box = (element) => { const r = element.getBoundingClientRect(); return { x: r.x, y: r.y, w: r.width, h: r.height }; };
  const label = text.querySelector(".nk-setting-label");
  const controls = [];
  for (let next = text.nextElementSibling; next; next = next.nextElementSibling) {
    if (next.getClientRects().length) controls.push(box(next));
  }
  return { label: label.textContent, text: box(text), row: box(row), labelHeight: label.getBoundingClientRect().height,
           lineHeight: parseFloat(getComputedStyle(label).lineHeight), controls };
})"""


def rows_fit(page, root):
  """#3040: on a phone a row's control never squeezes its label: side by side the text keeps room for a few words, or the
  control goes under it; the label stays on one line and nothing passes the row's edge."""
  rows = page.evaluate(ROWS, root)
  assert rows
  for row in rows:
    text = row["text"]
    assert row["labelHeight"] <= row["lineHeight"] * 1.5, row
    assert text["x"] + text["w"] <= row["row"]["x"] + row["row"]["w"] + 0.5, row
    for control in row["controls"]:
      assert control["x"] + control["w"] <= row["row"]["x"] + row["row"]["w"] + 0.5, row
      if control["y"] < text["y"] + text["h"] - 0.5:
        assert control["x"] >= text["x"] + text["w"] - 0.5 and text["w"] >= 150, row
      else:
        assert control["y"] >= text["y"] + text["h"] - 0.5, row
  return rows


@pytest.mark.parametrize("width", [390, 412])
@pytest.mark.parametrize("locale,scheme", [("en-US", "light"), ("pt-BR", "dark")])
def test_on_a_phone_a_setting_s_choice_goes_under_its_label(portal_page, width, locale, scheme):
  opened, expect = portal_page
  page = opened([NOTIFICATIONS, APPROVALS], width=width, height=844, locale=locale, scheme=scheme)
  page.evaluate("location.hash = '#/profile/preferences'")
  row(page, "theme").wait_for()
  rows = rows_fit(page, CARDS)
  assert len(rows) == 8
  if width == 390:
    # The theme's three words leave its label no room there.
    choice = rows[0]["controls"][0]
    assert choice["y"] >= rows[0]["text"]["y"] + rows[0]["text"]["h"] - 0.5
  navigation.shot(page, f"preferences-{width}-{locale}-{scheme}")


@pytest.mark.parametrize("width", [390, 412])
@pytest.mark.parametrize("locale,scheme", [("en-US", "light"), ("pt-BR", "dark")])
def test_on_a_phone_notifications_rows_keep_their_labels_whole(portal_page, monkeypatch, width, locale, scheme):
  opened, expect = portal_page
  page = opened([real_notifications(monkeypatch), APPROVALS], width=width, height=844, locale=locale, scheme=scheme, api=NOTIFICATIONS_API)
  page.evaluate("location.hash = '#/profile/notifications'")
  page.locator("#profile nereus-devices .nk-setting-label:not(.nk-skeleton)").first.wait_for()
  # The screen's rows are in its shadow root: the page's own query does not reach them, Playwright's does.
  labels = page.locator("#profile nereus-devices .nk-setting-label").evaluate_all(
    "(all) => all.map((each) => [each.getBoundingClientRect().height, parseFloat(getComputedStyle(each).lineHeight)])")
  assert len(labels) == 5 and all(height <= line * 1.5 for height, line in labels)
  navigation.shot(page, f"notifications-{width}-{locale}-{scheme}")
