"""Settings (#2951, the journey #2942) in the real portal (index.html, app.js, settings.js, prefs.js, split.js, kit.css) on a
stand-in API: the gear at the menu's foot opens it on the Split, one setting a row with its value now, found by name in
the filter, with chips for where it applies; the item shows its control. Its tabs are General and About from the core, and
a tab per Reef's screen placed in Settings, which is never a destination. Each setting changes what it says and survives
a reload. Skips when there is no browser."""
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

# A Reef's screen placed in Settings: its element says its name and asks for the whole area, as a frame does.
NOTIFICATIONS = {"reef": "webpush", "tab": "Notifications", "element": "nereus-notes", "module": "notes.js", "icon": "notifications", "place": "settings",
                 "source": """customElements.define("nereus-notes", class extends HTMLElement {
  connectedCallback() {
    this.setAttribute("data-frame", "split");
    const name = document.createElement("p");
    name.className = "notes";
    name.textContent = "What is pushed";
    this.replaceChildren(name);
  }
});
"""}
APPROVALS = {"reef": "authorization", "tab": "Approvals", "element": "nereus-approvals", "module": "approvals.js", "icon": "shield"}


def settings(opened, width=1440, height=900, locale="en-US", items=(NOTIFICATIONS, APPROVALS), hash="#/settings", api=None, ready="#set-rows .nk-pane-row"):
  page = opened(list(items), width=width, height=height, locale=locale, api=api)
  page.evaluate(f"location.hash = {hash!r}")
  page.locator(ready).first.wait_for()
  return page


def row(page, setting):
  return page.locator(f'#set-rows [data-setting="{setting}"]')


def pick(page, setting):
  """Chooses a setting by its route: a click on the row already chosen would leave nothing chosen."""
  page.evaluate(f"location.hash = '#/settings/general/{setting}'")
  page.locator(f'#set-rows [data-setting="{setting}"][aria-current="true"]').wait_for()


def tabs(page):
  return page.locator("#reef-tabs [data-own]")


def test_the_gear_opens_settings_on_the_split_with_its_first_setting_chosen(portal_page):
  opened, expect = portal_page
  page = opened([NOTIFICATIONS, APPROVALS], width=1440, height=900)
  page.locator("#menu-settings").click()
  page.locator("#set-rows .nk-pane-row").first.wait_for()
  assert navigation.at_hash(page) == "#/settings/general"
  expect(page.locator("#menu-settings")).to_have_attribute("aria-current", "page")
  expect(page.locator("#settings")).to_be_visible()
  expect(page.locator("#set-split")).to_have_attribute("data-panes", "two")
  # The tabs: General and About from the core, the Reef's Notifications between them.
  expect(tabs(page)).to_have_text(["General", "Notifications", "About"])
  expect(page.locator('#reef-tabs [data-own="general"]')).to_have_attribute("aria-selected", "true")
  # Seven settings in three groups, each with its value now and what it does.
  expect(page.locator("#set-rows .nk-group-title")).to_have_text(["Appearance · 3", "Lists · 2", "Time · 2"])
  expect(page.locator("#set-rows .nk-pane-row-name")).to_have_text(["Theme", "Language", "Menu", "Density", "Open the first item", "Clock", "Live updates"])
  expect(row(page, "density").locator(".nk-item-state")).to_have_text("Comfortable")
  expect(row(page, "density").locator(".nk-pane-row-meta")).to_have_text("How tall each row is")
  expect(page.locator("#set-summary b")).to_have_text("7 settings")
  expect(page.locator("#set-summary .nk-pane-summary-line")).to_have_text("all at their defaults")
  # Side by side, the first setting is chosen; the path names it.
  expect(row(page, "theme")).to_have_attribute("aria-current", "true")
  expect(page.locator("#set-name")).to_have_text("Theme")
  expect(page.locator("#app-title")).to_have_text("Theme")
  expect(page.locator("#app-subtitle")).to_have_text("Settings")
  expect(page.locator("#set-facts dt")).to_have_text(["Now", "Applies to"])
  expect(page.locator("#set-facts dd")).to_have_text(["Auto", "This device"])
  expect(page.locator("#set-control [data-value]")).to_have_text(["Auto", "Light", "Dark"])
  # Devices and notifications is no destination any more, and the menu has no You group.
  expect(page.locator('#tabs [data-tab="webpush"]')).to_have_count(0)
  expect(page.locator('#tabs [data-text="drawerYou"]')).to_have_count(0)


def test_the_filter_finds_a_setting_by_name_and_the_chips_say_where_it_applies(portal_page):
  opened, expect = portal_page
  page = settings(opened)
  expect(page.locator("#set-chips .nk-chip")).to_have_text([re.compile("^All\\s*7$"), re.compile("^This device\\s*7$"), re.compile("^Your account\\s*0$")])
  page.locator("#set-find").fill("CLO")
  expect(page.locator("#set-rows .nk-pane-row-name")).to_have_text(["Clock"])
  page.locator("#set-find").press("Escape")
  expect(page.locator("#set-rows .nk-pane-row")).to_have_count(7)
  page.locator('#set-chips [data-filter="account"]').click()
  expect(page.locator("#set-rows .nk-pane-row")).to_have_count(0)
  expect(page.locator("#set-rows .nk-pane-none")).to_have_text("No setting has that name.")


def test_each_setting_changes_what_it_says_and_survives_a_reload(portal_page):
  opened, expect = portal_page
  page = settings(opened, api=navigation.desktop_api(navigation.ENVIRONMENTS))
  root = page.locator("html")
  choices = [("theme", "dark", "data-theme", "dark"), ("menu", "rail", "data-menu", "rail"), ("density", "compact", "data-density", "compact"), ("clock", "24", "data-clock", "24")]
  for setting, value, attribute, shown in choices:
    pick(page, setting)
    page.locator(f'#set-control [data-value="{value}"]').click()
    expect(root).to_have_attribute(attribute, shown)
  for setting, attribute in [("first", "data-first-item"), ("live", "data-live")]:
    pick(page, setting)
    page.locator("#set-control .nk-switch").click()
    expect(page.locator("#set-control .nk-switch")).to_have_attribute("aria-checked", "false")
    expect(root).to_have_attribute(attribute, "off")
  # Density reaches the Split itself, the one attribute its rows follow.
  expect(page.locator("#set-split")).to_have_attribute("data-density", "compact")
  expect(page.locator("#set-summary .nk-pane-summary-line")).to_have_text("6 changed")
  # The language: the portal's words follow at once.
  pick(page, "language")
  page.locator('#set-control [data-value="pt-BR"]').click()
  expect(tabs(page)).to_have_text(["Geral", "Notificações", "Sobre"])
  expect(page.locator("#set-name")).to_have_text("Idioma")
  page.reload()
  page.locator("#set-rows .nk-pane-row").first.wait_for()
  for attribute, shown in [("data-theme", "dark"), ("data-menu", "rail"), ("data-density", "compact"), ("data-clock", "24"), ("data-first-item", "off"), ("data-live", "off")]:
    expect(root).to_have_attribute(attribute, shown)
  expect(page.locator("html")).to_have_attribute("lang", "pt-BR")
  expect(row(page, "density").locator(".nk-item-state")).to_have_text("Compacta")
  # Open the first item off: the Environments open with nothing chosen, in compact rows; live updates off says Manual.
  page.locator('#tabs [data-tab="environments"]').click()
  page.locator("#env-rows:not([hidden])").wait_for()
  expect(page.locator("#env-nothing")).to_be_visible()
  expect(page.locator("#env-split")).to_have_attribute("data-density", "compact")
  expect(page.locator("#shell-live-text")).to_have_text("Manual")
  # The 24-hour clock: the time of the last read has no AM or PM.
  expect(page.locator("#env-list > .nk-refresh .nk-refresh-text")).to_have_text(re.compile(r"^Atualizado às \d\d:\d\d$"))


def test_a_reef_s_screen_placed_in_settings_is_its_tab_and_about_names_the_instance(portal_page):
  opened, expect = portal_page
  page = settings(opened)
  page.locator('#reef-tabs [data-own="notifications"]').click()
  assert navigation.at_hash(page) == "#/settings/notifications"
  expect(page.locator("#settings nereus-notes .notes")).to_have_text("What is pushed")
  expect(page.locator("#set-split")).to_be_hidden()
  expect(page.locator('#reef-tabs [data-own="notifications"]')).to_have_attribute("aria-selected", "true")
  page.locator('#reef-tabs [data-own="about"]').click()
  page.locator('#set-rows [data-setting="instance"]').wait_for()
  expect(page.locator("#settings nereus-notes")).to_be_hidden()
  expect(page.locator("#set-rows .nk-pane-row-name")).to_have_text(["Instance", "Portal version", "Notifications", "Approvals"])
  expect(page.locator("#set-summary b")).to_have_text("This instance")
  expect(page.locator("#set-summary .nk-pane-summary-line")).to_have_text("nereus-local")
  expect(page.locator("#set-chips .nk-chip")).to_have_text([re.compile("^All\\s*4$"), re.compile("^Portal\\s*2$"), re.compile("^Reefs\\s*2$")])
  expect(page.locator("#set-name")).to_have_text("Instance")
  expect(page.locator("#set-value")).to_have_text("nereus-local")
  expect(row(page, "version").locator(".nk-item-state")).to_have_text("0.1.0")


def test_the_status_bar_s_language_and_theme_open_their_setting(portal_page):
  opened, expect = portal_page
  page = opened([NOTIFICATIONS, APPROVALS], width=1440, height=900)
  page.locator("#shell-theme").click()
  page.locator("#set-name").wait_for()
  assert navigation.at_hash(page) == "#/settings/general/theme"
  expect(page.locator("#set-name")).to_have_text("Theme")
  page.locator("#shell-language").click()
  expect(page.locator("#set-name")).to_have_text("Language")
  expect(page.locator("#profile")).to_be_hidden()


def test_the_profile_keeps_no_theme_and_no_language(portal_page):
  opened, expect = portal_page
  page = opened([NOTIFICATIONS, APPROVALS], width=1440, height=900)
  navigation.open_profile(page)
  expect(page.locator("#profile [data-theme-choice]")).to_have_count(0)
  expect(page.locator("#profile [data-language]")).to_have_count(0)


def test_a_phone_shows_one_pane_a_tap_opens_the_setting_and_the_back_arrow_returns(portal_page):
  opened, expect = portal_page
  page = settings(opened, width=390, height=844)
  expect(page.locator("#set-split")).to_have_attribute("data-panes", "one")
  expect(page.locator("#set-list")).to_be_visible()
  expect(page.locator("#set-one")).to_be_hidden()
  expect(page.locator("#set-rows [aria-current]")).to_have_count(0)
  row(page, "clock").click()
  expect(page.locator("#set-one")).to_be_visible()
  expect(page.locator("#set-name")).to_have_text("Clock")
  expect(page.locator("#app-back")).to_be_visible()
  page.locator("#app-back").click()
  expect(page.locator("#set-list")).to_be_visible()
  assert navigation.at_hash(page) == "#/settings/general"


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


def test_the_notifications_tab_is_the_webpush_screen_on_the_split(portal_page, monkeypatch):
  opened, expect = portal_page
  page = settings(opened, items=(real_notifications(monkeypatch), APPROVALS), hash="#/settings/notifications", api=NOTIFICATIONS_API,
                  ready="#settings nereus-devices .nk-pane-row")
  screen = page.locator("#settings nereus-devices")
  rows = screen.locator(".nk-pane-row-name")
  # The portal answers this device; with no push key on the stand it cannot be switched, and still has its row.
  expect(rows).to_have_text(["Receive notifications", "Count on the app's icon", "A request waits for my decision", "My request is decided", "What I asked for is ready"])
  expect(screen).to_have_attribute("data-frame", "split")
  expect(screen.locator(".nk-group-title")).to_have_text(["This device · 2", "What is pushed · 3"])
  expect(screen.locator(".nk-pane-row .nk-item-state")).to_have_text(["Off", "On", "On", "Off", "Off"])
  expect(screen.locator("#chips .nk-chip")).to_have_text([re.compile("^All\\s*5$"), re.compile("^This device\\s*2$"), re.compile("^Your account\\s*3$")])
  # Side by side the first is chosen; the shell's path names it, and its tabs stay Settings'.
  expect(screen.locator('.nk-pane-row[aria-current="true"] .nk-pane-row-name')).to_have_text("Receive notifications")
  expect(page.locator("#app-title")).to_have_text("Receive notifications")
  expect(tabs(page)).to_have_text(["General", "Notifications", "About"])
  expect(page.locator('#reef-tabs [data-own="notifications"]')).to_have_attribute("aria-selected", "true")
  screen.locator('[data-pick="ready"]').click()
  expect(screen.locator("#name")).to_have_text("What I asked for is ready")
  expect(screen.locator('#body .nk-switch[data-kind="ready"]')).to_have_attribute("aria-checked", "false")
  expect(screen.locator("#facts dd")).to_have_text(["Off", "Your account"])
  screen.locator("#find").fill("decided")
  expect(rows).to_have_text(["My request is decided"])
  expect(page.locator('#tabs [data-tab="webpush"]')).to_have_count(0)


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
  for setting in ("theme", "language", "menu", "density", "first", "clock", "live"):
    page.evaluate(f"location.hash = '#/settings/general/{setting}'")
    expect(page.locator("#set-one")).to_be_visible()
    expect(page.locator("#set-control .nk-setting-label")).to_have_text(re.compile("."))
    rows = rows_fit(page, "#set-control")
    if setting == "theme":
      choice = rows[0]["controls"][0]
      assert choice["y"] >= rows[0]["text"]["y"] + rows[0]["text"]["h"] - 0.5
      navigation.shot(page, f"settings-theme-{width}-{locale}-{scheme}")


@pytest.mark.parametrize("width", [390, 412])
@pytest.mark.parametrize("locale,scheme", [("en-US", "light"), ("pt-BR", "dark")])
def test_on_a_phone_notifications_rows_keep_their_labels_whole(portal_page, monkeypatch, width, locale, scheme):
  opened, expect = portal_page
  page = opened([real_notifications(monkeypatch), APPROVALS], width=width, height=844, locale=locale, scheme=scheme, api=NOTIFICATIONS_API)
  page.evaluate("location.hash = '#/settings/notifications'")
  screen = page.locator("#settings nereus-devices")
  screen.locator(".nk-pane-row").first.wait_for()
  for pick in [element.get_attribute("data-pick") for element in screen.locator(".nk-pane-row[data-pick]").all()]:
    screen.locator(f'.nk-pane-row[data-pick="{pick}"]').click()
    expect(screen.locator("#name")).to_be_visible()
    rows = page.evaluate(ROWS, "#settings nereus-devices")
    if rows:
      rows_fit(page, "#settings nereus-devices")
    page.locator("#app-back").click()
    expect(screen.locator(".nk-pane-row").first).to_be_visible()
