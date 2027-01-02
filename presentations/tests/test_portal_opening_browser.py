"""A link to a screen of the portal opens that screen (#4512): while it is not known, the shell is there with the title of the screen
asked and the kit's skeleton in the place of a list's rows, and neither Status nor the Home is drawn, nor the address lost. Every
screen shown, title and address since the page began is kept by WATCH. NEREUS_SHOTS=<folder> keeps a picture of the wait and of the
arrival. Skips when there is no browser."""
import importlib.machinery
import importlib.util
import os
import pathlib
import re

import pytest

HERE = pathlib.Path(__file__).resolve().parent


def load(name, path):
  loader = importlib.machinery.SourceFileLoader(name, str(path))
  module = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
  loader.exec_module(module)
  return module


rooms = load("reef_rooms_screen_browser", HERE / "test_reef_rooms_screen_browser.py")
seen = load("reefs_seen_browser", HERE / "test_reefs_seen_browser.py")
teams = load("teams_browser", HERE / "test_teams_browser.py")
lists_page, still_page, navigation = rooms.lists_page, teams.still_page, rooms.reefs.navigation
PHONE, DESKTOP = (360, 740), rooms.DESKTOP
SIZES = pytest.mark.parametrize("size", [PHONE, DESKTOP], ids=["phone", "desktop"])
SCREENS = rooms.reefs.api(more=(rooms.ENTRY,))["/v1/screens"][1]
DRAWN = f"{rooms.SCREEN_AT} .nk-split:not([data-loading])"
OPENING = '#screen > [data-panel="opening"]'
ROWS = f"{OPENING} .nk-pane-row"
RETRY = f"{OPENING} .status-error button"
NO_PAGE = "This page does not exist."
# What the page showed since it began, each once in a row: the sections of the page, the title's words and the address.
WATCH = """(() => {
  const seen = window.__seen = { screens: [], titles: [], writes: 0, addresses: [location.hash] };
  const note = (list, value) => { if (list[list.length - 1] !== value) { list.push(value); } };
  new MutationObserver((all) => {
    for (const section of document.querySelectorAll("main > section:not([hidden])")) { note(seen.screens, section.id); }
    const title = document.getElementById("app-title");
    if (title && title.textContent) { note(seen.titles, title.textContent); }
    seen.writes += all.filter((each) => each.type === "childList" && each.target === title && each.addedNodes.length).length;
    note(seen.addresses, location.hash);
  }).observe(document, { attributes: true, attributeFilter: ["hidden"], childList: true, subtree: true });
  for (const name of ["pushState", "replaceState"]) {
    const own = history[name];
    history[name] = function (...given) { own.apply(history, given); note(seen.addresses, location.hash); };
  }
})()"""
SIGNED = """window.oidc = {
  UserManager: class {
    constructor() { this.events = { addUserLoaded() {}, addAccessTokenExpiring() {} }; }
    #user() { return Promise.resolve({ access_token: "token", refresh_token: "refresh", id_token: "id", expired: false, state: %s }); }
    getUser() { return this.#user(); }
    signinRedirectCallback() { return this.#user(); }
  },
  WebStorageStateStore: class {},
  InMemoryWebStorage: class {},
};"""


def began(page, address):
  """The portal opened from nothing on an address, as a shortcut does, and watched."""
  page.add_init_script(WATCH)
  page.goto("about:blank")
  page.goto(address)


def at(opened, size, route, scheme="light", held=True, status=200):
  """The portal opened on route, its read of the Reefs held or answered with a status."""
  page, _ = rooms.opened_at(opened, size, scheme=scheme, person=rooms.PERSON)
  url = page.evaluate("location.origin")
  api = seen.Screens(page, SCREENS)
  api.held, api.url = held, url
  api.says(SCREENS, status=status)
  began(page, f"{url}/{route}")
  return page, api


def never_others(page):
  """Neither Status nor the Home was drawn since the page began, in the content or in the title."""
  page.wait_for_function("() => !window.__seen.screens.some((each) => ['status', 'home'].includes(each))", timeout=1000)
  page.wait_for_function("() => !window.__seen.titles.some((each) => ['Status', 'Home'].includes(each))", timeout=1000)


def address_kept(page, route):
  """The address asked, or the same one with the tab its screen opened; a Project's of before its tabs is put right to today's (#4869)."""
  today = route.replace("#/projects/open/", "#/projects/projects/")
  page.wait_for_function("(kept) => window.__seen.addresses.every((each) => kept.some((route) => each === route || each.startsWith(`${route}/`)))", arg=[route, today], timeout=5000)


def titles_are(page, words):
  page.wait_for_function("(words) => JSON.stringify(window.__seen.titles) === JSON.stringify(words)", arg=words, timeout=3000)


def picture(page, name):
  if os.environ.get("NEREUS_SHOTS"):
    page.screenshot(path=str(pathlib.Path(os.environ["NEREUS_SHOTS"]) / f"{name}.png"))


@pytest.mark.parametrize("scheme", ["light", "dark"])
@SIZES
def test_a_shortcut_waits_on_the_shell_and_the_skeleton_then_opens_its_screen(lists_page, size, scheme):
  opened, expect = lists_page
  page, api = at(opened, size, "#/rooms/rooms", scheme)
  expect(page.locator(ROWS)).to_have_count(5)
  expect(page.locator(f"{OPENING} [data-loading]")).to_be_visible()
  expect(page.locator(f"{OPENING} [data-loading]")).to_have_attribute("aria-busy", "true")
  expect(page.locator("#app-title")).to_have_text("Rooms")
  expect(page.locator("#app-bar")).to_be_visible()
  if size == DESKTOP:
    expect(page.locator("#status-bar")).to_be_visible()
  # Nothing of it is wider than the window.
  page.wait_for_function("() => document.documentElement.scrollWidth <= window.innerWidth")
  picture(page, f"wait-{size[0]}-{scheme}")
  api.release()
  expect(page.locator(DRAWN)).to_be_visible()
  expect(page.locator(OPENING)).to_have_count(0)
  picture(page, f"arrival-{size[0]}-{scheme}")
  never_others(page)
  address_kept(page, "#/rooms/rooms")
  # A screen reader hears the title once: it was written once.
  titles_are(page, ["Rooms"])
  page.wait_for_function("() => window.__seen.writes === 1", timeout=1000)


@SIZES
def test_an_address_nobody_has_waits_without_a_title_and_then_says_so(lists_page, size):
  opened, expect = lists_page
  page, api = at(opened, size, "#/nothing/here")
  expect(page.locator(ROWS)).to_have_count(5)
  expect(page.locator("#app-title")).to_have_text("")
  api.release()
  expect(page.locator('#screen > [data-panel="nowhere"]')).to_have_text(NO_PAGE)
  expect(page.locator(OPENING)).to_have_count(0)
  never_others(page)
  address_kept(page, "#/nothing/here")


@SIZES
@pytest.mark.parametrize("route, title", [("#/organizations", "Organizations"), ("#/teams", "Teams"), ("#/projects", "Projects"), ("#/roles", "Roles"),
  ("#/environments", "Environments"), ("#/profile", "Your profile")])
def test_the_shells_own_screens_open_while_the_reefs_are_read(lists_page, size, route, title):
  opened, expect = lists_page
  page, _ = at(opened, size, route)
  expect(page.locator(route.replace("/", ""))).to_be_visible()
  # On a desktop these two open on an item, which gives the title.
  item = {"#/organizations": "acme", "#/profile": "You"}.get(route, title) if size == DESKTOP else title
  expect(page.locator("#app-title")).to_have_text(item)
  expect(page.locator(OPENING)).to_have_count(0)
  never_others(page)
  address_kept(page, route)
  page.wait_for_function("(own) => window.__seen.titles.every((each) => own.includes(each))", arg=[title, item], timeout=1000)


@SIZES
def test_a_failed_read_offers_try_again_in_the_screens_place(lists_page, size):
  opened, expect = lists_page
  page, api = at(opened, size, "#/rooms/rooms", held=False, status=500)
  button = page.locator(RETRY)
  expect(button).to_have_text("Try again")
  expect(button).to_be_visible()
  expect(page.locator(ROWS).first).to_be_hidden()
  expect(page.locator("#app-title")).to_have_text("Rooms")
  picture(page, f"failed-{size[0]}")
  # It fails again: the same words, and the focus back on the button.
  button.click()
  expect(button).to_be_focused()
  api.says(SCREENS)
  api.held = True
  button.click()
  expect(page.locator(ROWS).first).to_be_visible()
  expect(button).to_be_hidden()
  api.release()
  expect(page.locator(DRAWN)).to_be_visible()
  never_others(page)
  address_kept(page, "#/rooms/rooms")
  titles_are(page, ["Rooms"])


def test_a_read_refused_for_the_sign_in_asks_to_sign_in_again(lists_page):
  opened, expect = lists_page
  page, _ = at(opened, PHONE, "#/rooms/rooms", held=False, status=401)
  expect(page.locator(RETRY)).to_have_text("Sign in again")


@pytest.mark.parametrize("route, section", [("", "home"), ("#/home", "home"), ("#/status", "status"), ("#/nereids/release/flux", "status")])
def test_the_home_and_status_open_as_before(lists_page, route, section):
  opened, expect = lists_page
  page, api = at(opened, DESKTOP, route)
  expect(page.locator(f"#{section}")).to_be_visible()
  page.wait_for_function("() => !window.__seen.screens.includes('screen')")
  api.release()
  expect(page.locator('#tabs [data-tab="rooms"]')).to_be_attached()
  expect(page.locator(f"#{section}")).to_be_visible()


@SIZES
def test_back_and_a_reload_after_such_a_start(lists_page, size):
  opened, expect = lists_page
  page, api = at(opened, size, "#/rooms/rooms")
  expect(page.locator(ROWS)).to_have_count(5)
  api.release()
  expect(page.locator(DRAWN)).to_be_visible()
  page.evaluate("() => { location.hash = '#/status'; }")
  expect(page.locator("#status")).to_be_visible()
  page.go_back()
  expect(page.locator(DRAWN)).to_be_visible()
  expect(page).to_have_url(re.compile(r"/#/rooms/rooms$"))
  page.reload()
  expect(page.locator(DRAWN)).to_be_visible()
  never_others(page)
  # The start left no entry of its own: before it is what was there before the portal.
  page.go_back()
  expect(page).to_have_url("about:blank")


def test_another_screen_chosen_while_it_waits_is_the_one_kept(lists_page):
  opened, expect = lists_page
  page, api = at(opened, DESKTOP, "#/rooms/rooms")
  expect(page.locator(ROWS)).to_have_count(5)
  page.evaluate("() => { location.hash = '#/status'; }")
  expect(page.locator("#status")).to_be_visible()
  expect(page.locator(OPENING)).to_have_count(0)
  api.release()
  expect(page.locator('#tabs [data-tab="rooms"]')).to_be_attached()
  expect(page.locator("#status")).to_be_visible()
  expect(page.locator("#screen")).to_be_hidden()


@pytest.mark.parametrize("state, address", [('{ route: "#/rooms/rooms" }', "/callback?code=x"), ('{ screen: "rooms/nereus-reef-screen" }', "/")], ids=["route", "screen"])
def test_back_from_signing_in_again_opens_where_the_person_was(lists_page, state, address):
  opened, expect = lists_page
  page, api = at(opened, PHONE, "#/status")
  page.route("**/vendor/oidc-client-ts-*", lambda route: route.fulfill(content_type="text/javascript", body=SIGNED % state))
  page.goto("about:blank")
  page.goto(api.url + address)
  expect(page.locator(ROWS)).to_have_count(5)
  expect(page.locator("#app-title")).to_have_text("Rooms")
  api.release()
  expect(page.locator(DRAWN)).to_be_visible()
  never_others(page)


def test_the_skeleton_shimmers_and_stands_still_with_reduced_motion(lists_page):
  opened, expect = lists_page
  page, _ = at(opened, PHONE, "#/rooms/rooms")
  name = page.locator(f"{OPENING} .nk-pane-row-name").first
  expect(name).to_have_css("animation-name", "none")
  page.emulate_media(reduced_motion="no-preference")
  expect(name).to_have_css("animation-name", "nk-shimmer")


def test_the_skeleton_stays_until_the_screens_own_module_is_read(lists_page):
  """A Reef whose Nereid serves the screen (Usage): its module is asked for once the screens are known."""
  opened, expect = lists_page
  page, _ = rooms.opened_at(opened, PHONE, person=rooms.PERSON)
  url = page.evaluate("location.origin")
  seen.Screens(page, {**SCREENS, "items": [navigation.USAGE]})
  held = []
  page.route("**/reefs/usage/ui/usage.js", lambda route: held.append(route))
  began(page, f"{url}/#/usage/usage")
  panel = page.locator('#screen > [data-panel="usage/nereus-usage"]')
  expect(panel.locator(".nk-pane-row")).to_have_count(5)
  expect(page.locator("#app-title")).to_have_text("Usage")
  held[0].fulfill(content_type="text/javascript", body=navigation.MODULE % ("nereus-usage", "Usage"))
  expect(panel.locator("nereus-usage")).to_be_visible()
  expect(panel.locator(".nk-pane-row")).to_have_count(0)
  never_others(page)
  titles_are(page, ["Usage"])


@pytest.mark.parametrize("route, title", [(f"#/teams/open/{teams.PAYMENTS}", "payments"), (f"#/projects/open/{teams.PAY}", "payments"), ("#/journeys/journeys", "")])
def test_on_a_slow_machine_a_link_keeps_its_address_and_passes_by_no_other_screen(still_page, route, title):
  """The machine slowed six times, as the issue measured it. The stand has no journeys: its link ends on the page that says so."""
  opened, expect = still_page
  stand = teams.Stand()
  page = opened(stand, teams.DESK, "light", teams.NOW, "")
  page.context.new_cdp_session(page).send("Emulation.setCPUThrottlingRate", {"rate": 6})
  began(page, f"{stand.url}/{route}")
  if title:
    expect(page.locator("#app-title")).to_have_text(title, timeout=60000)
  else:
    expect(page.locator('#screen > [data-panel="nowhere"]')).to_have_text(NO_PAGE, timeout=60000)
  address_kept(page, route)
  never_others(page)
