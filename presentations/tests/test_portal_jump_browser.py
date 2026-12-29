"""Search or jump to (#2953, the journey #2942), in the real portal (index.html, app.js, jump.js, app.css) on the stand of
the navigation tests: an icon at the end of the top bar's title row at every width (#3323), which opens the field over
that row, as Ctrl K does from anywhere but a text field. Typing lists what the page already holds (the destinations, the
tabs the screens declared, the Environments and the Nereids in memory, the settings, and what a mounted screen offers
through search(text)), a prefix before a substring; the arrows move, Enter opens, Escape closes, and a text nothing has says so. No request goes to the
API for a search. Skips when there is no browser."""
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


navigation = load("portal_navigation_jump", HERE / "test_portal_navigation_browser.py")
portal_page = navigation.portal_page
rect = navigation.rect

# A Reef's screen for the search: it declares its tabs, says every pick the shell told it and every text it was asked,
# and offers its own items: three of its own routes, one of another Reef's and one that leaves the portal.
SCREEN = """customElements.define("nereus-fixture", class extends HTMLElement {
  connectedCallback() {
    const line = (name) => {
      const p = document.createElement("p");
      p.className = name;
      return p;
    };
    const picked = line("picked");
    const asked = line("asked");
    const input = document.createElement("input");
    input.type = "text";
    input.className = "own-text";
    input.setAttribute("aria-label", "A field of the screen");
    const say = (detail) => this.dispatchEvent(new CustomEvent("nereus-heading", { bubbles: true, composed: true, detail }));
    this.tab = (id) => { picked.textContent += "tab:" + id + " "; say({ tab: id }); };
    this.search = (text) => {
      asked.textContent += text + "|";
      const all = [
        { title: "Harbour deck", line: "Deck in Fixture", route: "#/fixture/fixture/harbour" },
        { title: "Harbour tour", line: "Session in Fixture", route: "#/fixture/fixture/tour" },
        { title: "Harbour of another Reef", line: "Elsewhere", route: "#/ideas/tide/harbour" },
        { title: "Harbour outside", line: "Elsewhere", route: "https://example.com/" },
        { title: "Lighthouse", line: "Deck in Fixture", route: "#/fixture/fixture/lighthouse" },
      ];
      return Promise.resolve(all.filter((each) => each.title.toLowerCase().includes(text.toLowerCase())));
    };
    this.attachShadow({ mode: "open" }).append(picked, asked, input);
    say({ tabs: [{ id: "decide", label: "To decide", count: 2 }, { id: "history", label: "History" }], tab: "decide" });
  }
});
"""
FIXTURE = {"reef": "fixture", "tab": "Fixture", "element": "nereus-fixture", "module": "nereus-fixture.js", "icon": "waves", "source": SCREEN}


def portal(opened, items=None, width=1440, height=900, locale="en-US", scheme="dark"):
  """The portal at a window's width, with the Environments and the Nereids read."""
  page = navigation.home(opened(items if items is not None else [navigation.TIDE], width=width, height=height, locale=locale, scheme=scheme,
                                api=navigation.desktop_api(navigation.ENVIRONMENTS)))
  page.locator('#tabs [data-tab="environments"]:not([hidden])').wait_for(state="attached")
  return page


def options(page):
  return page.locator("#jump-list [role=option]")


def names(page):
  return page.locator("#jump-list .jump-option-name").all_inner_texts()


def chosen(page):
  """The result the field points at, by aria-activedescendant: its name."""
  active = page.locator("#jump-text").get_attribute("aria-activedescendant")
  assert active and page.locator(f"#{active}").get_attribute("aria-selected") == "true"
  assert page.locator('#jump-list [aria-selected="true"]').count() == 1
  return page.locator(f"#{active} .jump-option-name").inner_text()


def test_the_search_is_at_the_end_of_the_top_bar_and_ctrl_k_a_name_and_enter_open_that_environment(portal_page):
  """#3323 (option G): no field in the bar until it is asked for; what looks like one (#4691), or Ctrl K, puts it over the bar's end."""
  opened, expect = portal_page
  page = portal(opened)
  navigation.menu_width(page, 244)
  field = page.locator("#jump-text")
  opener = page.locator("#jump-open")
  expect(field).to_be_hidden()
  expect(opener).to_be_visible()
  expect(opener).to_have_attribute("aria-label", "Search or jump to")
  icon, head = rect(page, "#jump-open"), rect(page, "#app-head")
  assert icon["width"] >= 44 and icon["height"] >= 44 and 1440 - 24 <= icon["x"] + icon["width"] <= 1440
  # It says what it does and its shortcut, in its one name.
  expect(page.locator("#jump-open-word")).to_have_text("Search or jump to…")
  expect(opener.locator(".jump-key")).to_have_attribute("data-key", "Ctrl K")
  assert head["y"] <= icon["y"] and icon["y"] + icon["height"] <= head["y"] + head["height"]
  expect(field).to_have_attribute("placeholder", "Search or jump to…")
  expect(field).to_have_attribute("aria-label", "Search or jump to")
  expect(field).to_have_attribute("role", "combobox")
  expect(field).to_have_attribute("aria-expanded", "false")
  expect(field).to_have_attribute("aria-controls", "jump-list")
  expect(page.locator("#jump-key")).to_have_text("Ctrl K")
  expect(page.locator("#jump-results")).to_be_hidden()
  # Ctrl K from the page puts the keyboard in the field, over the bar's end, with the shortcut's name.
  page.keyboard.press("Control+k")
  expect(field).to_be_focused()
  expect(page.locator("#jump-key")).to_be_visible()
  pill = rect(page, "#jump")
  assert head["x"] <= pill["x"] and pill["x"] + pill["width"] <= head["x"] + head["width"]
  assert head["y"] <= pill["y"] and pill["y"] + pill["height"] <= head["y"] + head["height"]
  top = rect(page, "#app-bar")
  asked_before = len(page.stand.served)
  page.keyboard.type("stag")
  expect(page.locator("#jump-results")).to_be_visible()
  expect(field).to_have_attribute("aria-expanded", "true")
  expect(page.locator("#jump-list")).to_have_attribute("role", "listbox")
  expect(options(page)).to_have_count(1)
  # A result is a row with an icon, a name and where it is.
  expect(options(page).first.locator(".jump-option-name")).to_have_text("staging")
  expect(options(page).first.locator(".jump-option-line")).to_have_text("Environment in project/shop")
  expect(options(page).first.locator(".jump-option-icon svg")).to_have_count(1)
  assert chosen(page) == "staging"
  # The box of results hangs under the field, inside the window.
  box = rect(page, "#jump-results")
  assert box["y"] >= pill["y"] + pill["height"] and box["x"] >= top["x"] and box["x"] + box["width"] <= 1440
  # Enter opens it: the Environment's route, the screen, and the field as it was.
  page.keyboard.press("Enter")
  expect(page.locator("#env-name")).to_have_text("staging")
  assert navigation.at_hash(page) == "#/environments/staging"
  expect(page.locator('#tabs [data-tab="environments"]')).to_have_attribute("aria-current", "page")
  expect(field).to_have_value("")
  expect(field).not_to_be_focused()
  expect(page.locator("#jump-results")).to_be_hidden()
  expect(field).to_have_attribute("aria-expanded", "false")
  # The search asked the API nothing: what it found was in the page.
  assert not [path for path in page.stand.served[asked_before:] if "stag" in path and "/environments/staging" not in path]


def test_a_prefix_comes_before_a_substring_the_arrows_move_and_escape_closes(portal_page):
  opened, expect = portal_page
  page = portal(opened)
  field = page.locator("#jump-text")
  page.keyboard.press("Control+k")
  # "s": Settings and Status are screens whose names start with it, then the items that start with it, then a word's start.
  page.keyboard.type("s")
  expect(options(page).first.locator(".jump-option-line")).to_have_text("Screen")
  found = names(page)
  assert found[:2] == ["Settings", "Status"]
  assert len(found) <= 8
  starts = [name.lower().startswith("s") for name in found]
  assert starts == sorted(starts, reverse=True), found
  assert "staging" in found and "shop-dev" in found
  # "dev": the profile's Devices and keys (#4373) starts with it, then the Environments that hold it at a word's start.
  field.fill("dev")
  assert names(page) == ["Devices and keys", "billing-dev", "shop-dev"]
  assert chosen(page) == "Devices and keys"
  page.keyboard.press("ArrowDown")
  assert chosen(page) == "billing-dev"
  page.keyboard.press("ArrowDown")
  assert chosen(page) == "shop-dev"
  page.keyboard.press("ArrowDown")
  assert chosen(page) == "Devices and keys"
  page.keyboard.press("ArrowUp")
  assert chosen(page) == "shop-dev"
  expect(field).to_be_focused()
  # A text nothing has says so, and Enter opens nothing.
  field.fill("no-such-thing")
  expect(options(page)).to_have_count(0)
  expect(page.locator("#jump-none")).to_be_visible()
  expect(page.locator("#jump-none")).to_have_text("Nothing matches")
  assert field.get_attribute("aria-activedescendant") is None
  before = navigation.at_hash(page)
  page.keyboard.press("Enter")
  assert navigation.at_hash(page) == before
  expect(field).to_be_focused()
  # Escape closes: the field empties and the keyboard leaves it.
  page.keyboard.press("Escape")
  expect(page.locator("#jump-results")).to_be_hidden()
  expect(field).to_have_value("")
  expect(field).not_to_be_focused()
  # A click on a result opens it too.
  page.keyboard.press("Control+k")
  page.keyboard.type("flux")
  expect(options(page).first.locator(".jump-option-line")).to_have_text("Nereid in release")
  options(page).first.click()
  expect(page.locator("#detail-name")).to_have_text("flux")
  assert navigation.at_hash(page) == "#/nereids/release/flux/1h"
  expect(page.locator("#jump-results")).to_be_hidden()


def test_a_destination_a_reef_s_screen_and_a_tab_a_screen_declared_are_found_by_name(portal_page):
  opened, expect = portal_page
  page = portal(opened, [FIXTURE, *navigation.PRESENTATIONS, navigation.TIDE])
  field = page.locator("#jump-text")
  # A destination.
  page.keyboard.press("Control+k")
  page.keyboard.type("tid")
  assert names(page) == ["Tide"]
  expect(options(page).first.locator(".jump-option-line")).to_have_text("Screen")
  page.keyboard.press("Enter")
  expect(page.locator('#tabs [data-tab="ideas"]')).to_have_attribute("aria-current", "page")
  expect(page.locator("#app-title")).to_have_text("Tide")
  # One of a Reef's several screens, the tabs of its row.
  page.keyboard.press("Control+k")
  page.keyboard.type("decks")
  assert names(page) == ["Decks"]
  expect(options(page).first.locator(".jump-option-line")).to_have_text("Tab in Presentations")
  page.keyboard.press("Enter")
  expect(page.locator('#tabs [data-tab="presentations"]')).to_have_attribute("aria-current", "page")
  expect(page.locator('#reef-tabs [data-screen="presentations/nereus-presentations-decks"]')).to_have_attribute("aria-selected", "true")
  # A tab a screen declares is unknown until the screen is loaded.
  page.keyboard.press("Control+k")
  page.keyboard.type("hist")
  expect(page.locator("#jump-none")).to_be_visible()
  page.keyboard.press("Escape")
  navigation.through_the_menu(page, "fixture")
  expect(page.locator("#reef-tabs [data-own]")).to_have_count(2)
  navigation.through_the_menu(page, "status")
  page.keyboard.press("Control+k")
  page.keyboard.type("hist")
  assert names(page) == ["History"]
  expect(options(page).first.locator(".jump-option-line")).to_have_text("Tab in Fixture")
  page.keyboard.press("Enter")
  expect(page.locator('#tabs [data-tab="fixture"]')).to_have_attribute("aria-current", "page")
  expect(page.locator("nereus-fixture .picked")).to_have_text("tab:history ")
  expect(page.locator('#reef-tabs [data-own="history"]')).to_have_attribute("aria-selected", "true")
  expect(field).to_have_value("")


def test_a_mounted_screen_offers_its_own_items_through_search_and_only_its_own_routes_count(portal_page):
  opened, expect = portal_page
  page = portal(opened, [FIXTURE, navigation.TIDE])
  page.keyboard.press("Control+k")
  page.keyboard.type("harb")
  # Not mounted yet: nobody to ask.
  expect(page.locator("#jump-none")).to_be_visible()
  page.keyboard.press("Escape")
  navigation.through_the_menu(page, "fixture")
  page.locator("nereus-fixture .asked").wait_for(state="attached")
  navigation.through_the_menu(page, "status")
  page.keyboard.press("Control+k")
  page.keyboard.type("harb")
  # Its own two; the route of another Reef's screen and the one that leaves the portal are dropped.
  expect(options(page)).to_have_count(2)
  assert names(page) == ["Harbour deck", "Harbour tour"]
  expect(options(page).first.locator(".jump-option-line")).to_have_text("Deck in Fixture")
  # It was asked once, after the last key: the short wait holds the keys before it.
  expect(page.locator("nereus-fixture .asked")).to_have_text("harb|")
  page.keyboard.press("ArrowDown")
  page.keyboard.press("Enter")
  assert navigation.at_hash(page) == "#/fixture/fixture/tour"
  expect(page.locator('#tabs [data-tab="fixture"]')).to_have_attribute("aria-current", "page")


def test_ctrl_k_leaves_a_text_field_alone_even_inside_a_screen(portal_page):
  opened, expect = portal_page
  page = portal(opened, [FIXTURE, navigation.TIDE])
  field = page.locator("#jump-text")
  # The list's own filter keeps the keyboard.
  page.locator("#search-text").click()
  page.keyboard.press("Control+k")
  expect(page.locator("#search-text")).to_be_focused()
  expect(field).not_to_be_focused()
  # So does a field inside a Reef's screen, in its shadow root.
  navigation.through_the_menu(page, "fixture")
  page.locator("nereus-fixture .own-text").click()
  page.keyboard.press("Control+k")
  expect(page.locator("nereus-fixture .own-text")).to_be_focused()
  # From a button, the shortcut works; and again from the field itself.
  page.locator("#menu-account").focus()
  page.keyboard.press("Control+k")
  expect(field).to_be_focused()
  page.keyboard.press("Control+k")
  expect(field).to_be_focused()
  # Cmd K, a Mac's.
  page.keyboard.press("Escape")
  page.keyboard.press("Meta+k")
  expect(field).to_be_focused()


@pytest.mark.parametrize("locale,typed,name,line,section", [("en-US", "them", "Theme", "Setting in Preferences", "Preferences"), ("pt-BR", "tema", "Tema", "Configuração em Preferências", "Preferências")])
def test_a_setting_s_name_opens_it_in_preferences(portal_page, locale, typed, name, line, section):
  opened, expect = portal_page
  page = portal(opened, locale=locale)
  page.keyboard.press("Control+k")
  page.keyboard.type(typed)
  assert names(page) == [name]
  expect(options(page).first.locator(".jump-option-line")).to_have_text(line)
  page.keyboard.press("Enter")
  # The profile's Preferences (#4373) opens on that setting.
  assert navigation.at_hash(page) == "#/profile/preferences/theme"
  expect(page.locator("#app-title")).to_have_text(section)
  expect(page.locator('#profile-cards [data-item="theme"] [aria-pressed="true"]')).to_be_focused()
  expect(page.locator("#jump-results")).to_be_hidden()


def test_settings_your_profile_and_its_sections_are_found_from_what_they_declare(portal_page):
  opened, expect = portal_page
  page = portal(opened)
  field = page.locator("#jump-text")
  # The two screens that are no destination of the menu's list.
  page.keyboard.press("Control+k")
  page.keyboard.type("setti")
  assert names(page) == ["Settings"]
  expect(options(page).first.locator(".jump-option-line")).to_have_text("Screen")
  # About, a card of Preferences.
  field.fill("abou")
  assert names(page) == ["About"]
  expect(options(page).first.locator(".jump-option-line")).to_have_text("Setting in Preferences")
  page.keyboard.press("Enter")
  assert navigation.at_hash(page) == "#/profile/preferences/about"
  expect(page.locator("#profile-about")).to_be_in_viewport()
  # About's facts are no settings: a version has nothing to change, and a Reef is found once, as its screen.
  page.keyboard.press("Control+k")
  page.keyboard.type("portal ver")
  expect(page.locator("#jump-none")).to_be_visible()
  field.fill("tide")
  assert names(page) == ["Tide"]
  # A section of Your profile.
  field.fill("security")
  assert names(page) == ["Sign-in and security"]
  expect(options(page).first.locator(".jump-option-line")).to_have_text("Tab in Your profile")
  # The screen comes before the setting whose name starts with the same word.
  field.fill("your")
  assert names(page) == ["Your profile", "Your account in the menu"]
  page.keyboard.press("Enter")
  assert navigation.at_hash(page) == "#/profile"
  expect(page.locator("#profile")).to_be_visible()


def test_the_field_follows_the_language(portal_page):
  opened, expect = portal_page
  page = portal(opened, locale="pt-BR")
  field = page.locator("#jump-text")
  expect(field).to_have_attribute("placeholder", "Buscar ou ir para…")
  expect(field).to_have_attribute("aria-label", "Buscar ou ir para")
  page.keyboard.press("Control+k")
  page.keyboard.type("stag")
  expect(options(page).first.locator(".jump-option-line")).to_have_text("Ambiente em project/shop")
  field.fill("ambi")
  assert names(page) == ["Ambientes"]
  expect(options(page).first.locator(".jump-option-line")).to_have_text("Tela")
  field.fill("nada-com-esse-nome")
  expect(page.locator("#jump-none")).to_have_text("Nada encontrado")


def test_on_a_phone_an_icon_opens_the_field_over_the_title_row(portal_page):
  opened, expect = portal_page
  page = portal(opened, width=390, height=844)
  field = page.locator("#jump-text")
  opener = page.locator("#jump-open")
  # In the bar: an icon of 44 px or more to tap, at the right, and no field.
  expect(opener).to_be_visible()
  expect(opener).to_have_attribute("aria-label", "Search or jump to")
  expect(field).to_be_hidden()
  icon, top = rect(page, "#jump-open"), rect(page, "#app-head")
  assert icon["width"] >= 44 and icon["height"] >= 44 and icon["x"] > 195 and icon["x"] + icon["width"] <= 390
  expect(page.locator("#app-title")).to_be_visible()
  opener.click()
  # The field takes the title's row, from side to side, with a button that closes it.
  expect(field).to_be_visible()
  expect(field).to_be_focused()
  pill = rect(page, "#jump")
  assert pill["x"] <= 8 and pill["x"] + pill["width"] >= 390 - 8
  assert pill["y"] >= top["y"] and pill["y"] + pill["height"] <= top["y"] + top["height"] + 1
  expect(page.locator("#jump-close")).to_be_visible()
  expect(page.locator("#jump-key")).to_be_hidden()
  page.keyboard.type("stag")
  expect(options(page)).to_have_count(1)
  box = rect(page, "#jump-results")
  assert box["x"] >= 0 and box["x"] + box["width"] <= 390 and box["width"] >= 390 - 16
  options(page).first.click()
  expect(page.locator("#env-name")).to_have_text("staging")
  assert navigation.at_hash(page) == "#/environments/staging"
  # Opened, the bar is the bar again.
  expect(field).to_be_hidden()
  expect(opener).to_be_visible()
  # The close button gives the bar back with nothing opened.
  opener.click()
  page.keyboard.type("sta")
  page.locator("#jump-close").click()
  expect(field).to_be_hidden()
  expect(page.locator("#jump-results")).to_be_hidden()
  assert navigation.at_hash(page) == "#/environments/staging"


@pytest.mark.parametrize("width", [600, 900, 1199])
def test_between_a_phone_and_a_wide_window_the_icon_opens_the_field_over_the_title_row_without_its_key(portal_page, width):
  opened, expect = portal_page
  page = portal(opened, width=width, height=800)
  expect(page.locator("#jump-text")).to_be_hidden()
  expect(page.locator("#jump-open")).to_be_visible()
  page.locator("#jump-open").click()
  expect(page.locator("#jump-text")).to_be_focused()
  expect(page.locator("#jump-key")).to_be_hidden()
  pill, head = rect(page, "#jump"), rect(page, "#app-head")
  assert pill["x"] >= head["x"] and pill["x"] + pill["width"] <= min(width, head["x"] + head["width"])
  assert pill["y"] >= head["y"] and pill["y"] + pill["height"] <= head["y"] + head["height"]
  assert pill["width"] >= 160
  # Escape gives the row back, the keyboard on the icon.
  page.keyboard.press("Escape")
  expect(page.locator("#jump-text")).to_be_hidden()
  expect(page.locator("#jump-open")).to_be_focused()
  page.keyboard.press("Control+k")
  page.keyboard.type("stag")
  box = rect(page, "#jump-results")
  assert box["x"] >= 0 and box["x"] + box["width"] <= width and box["width"] >= 280


@pytest.mark.parametrize("width", [390, 1440])
def test_closed_the_field_gives_the_keyboard_back_where_it_came_from_and_the_covered_icon_is_off_the_path(portal_page, width):
  """#3323 (the review): Ctrl K from a menu's area, then Escape or ✕, puts the keyboard back on that area,
  not on the search's icon; while the field is open, the icon it covers is off the keyboard's path (Shift+Tab skips it)."""
  opened, expect = portal_page
  page = portal(opened, width=width, height=844)
  # A phone's bar has its destinations, no area (#3787).
  start = page.locator('#tabs [data-area="platform"]' if width >= 600 else '#tabs [data-tab="status"]')
  opener = page.locator("#jump-open")
  for close in ("Escape", "button"):
    start.focus()
    page.keyboard.press("Control+k")
    expect(page.locator("#jump-text")).to_be_focused()
    expect(opener).to_have_attribute("tabindex", "-1")
    if close == "Escape":
      page.keyboard.press("Escape")
    else:
      page.locator("#jump-close").click()
    expect(page.locator("#jump-text")).to_be_hidden()
    expect(start).to_be_focused()
    expect(opener).not_to_have_attribute("tabindex", "-1")
  # Opened from its icon, the field still gives the keyboard back to the icon.
  opener.click()
  page.keyboard.press("Escape")
  expect(opener).to_be_focused()
  # The icon under the open field is not a stop: Shift+Tab from the field goes past it.
  page.keyboard.press("Control+k")
  page.keyboard.press("Shift+Tab")
  expect(opener).not_to_be_focused()
