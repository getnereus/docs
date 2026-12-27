"""What a touch on the portal's menu shows (#4374) in headless Chromium, on the navigation tests' stand: the mark of the open entry
slides from the entry left to the entry touched, a phone's menu closes once the mark landed, a pressed row shows a layer, and reduced
motion turns all of it off. The page writes down what moved as it happened, so no test sleeps. Skips when there is no browser."""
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
at, area = panels.at, panels.area
PHONE, DESK = (390, 844), (1280, 800)
# What the menu did, in order: a slide with where it starts and ends, its landing, and the drawer closed.
WATCH = """() => {
  window.moved = [];
  const tabs = document.getElementById("tabs");
  new MutationObserver((records) => {
    for (const { target, attributeName } of records) {
      if (attributeName === "data-sliding") {
        const mark = target.querySelector(".menu-ink");
        const frames = mark ? mark.getAnimations()[0].effect.getKeyframes().map((each) => each.transform) : [];
        window.moved.push(target.hasAttribute("data-sliding") ? ["slides", ...frames] : ["landed"]);
      } else if (attributeName === "data-open" && target === tabs && !tabs.hasAttribute("data-open")) {
        window.moved.push(["closed"]);
      } else if (attributeName === "data-pressed" && target.hasAttribute("data-pressed")) {
        window.moved.push(["pressed"]);
      }
    }
  }).observe(tabs, { subtree: true, attributes: true, attributeFilter: ["data-sliding", "data-open", "data-pressed"] });
}"""


def moved(page):
  return [each[0] for each in page.evaluate("window.moved") if each[0] != "pressed"]


def top(page, name):
  return page.locator(f'#tabs [data-tab="{name}"]').evaluate("(node) => `translateY(${node.offsetTop}px)`")


def marked(page, expect, row):
  """The end state: the row carries the mark by itself, and nothing of the slide is left."""
  expect(page.locator(".menu-ink")).to_have_count(0)
  expect(page.locator("[data-sliding]")).to_have_count(0)
  expect(row).to_have_attribute("aria-current", "page")
  colour = page.evaluate("(() => { const box = document.createElement('i'); box.style.backgroundColor = 'var(--nereus-secondary-container)'; document.body.append(box); const found = getComputedStyle(box).backgroundColor; box.remove(); return found; })()")
  expect(row).to_have_css("background-color", colour)


@pytest.mark.parametrize("size", [PHONE, DESK])
def test_the_mark_slides_from_the_entry_left_to_the_entry_touched(portal_page, size):
  opened, expect = portal_page
  page = at(opened, size)
  navigation.open_menu(page)
  page.evaluate(WATCH)
  places = top(page, "status"), top(page, "usage")
  assert places[0] != places[1]
  page.locator('#tabs [data-tab="usage"]').click()
  if size == PHONE:
    # The drawer waits for the mark: it closes after it landed.
    expect(page.locator("#tabs")).not_to_have_attribute("data-open", "")
    expect(page.locator("#menu")).to_be_focused()
  marked(page, expect, page.locator('#tabs [data-tab="usage"]'))
  navigation.poll(page, "window.moved.filter((each) => each[0] === 'slides')", [["slides", *places]])
  assert moved(page) == ["slides", "landed", *(["closed"] if size == PHONE else [])]


@pytest.mark.parametrize("size", [PHONE, DESK])
def test_a_kind_touched_carries_the_mark_and_keeps_it(portal_page, size):
  opened, expect = portal_page
  page = at(opened, size)
  navigation.through_the_menu(page, "scm", "connections")
  mirrors, connections = (page.locator(f'#tabs [data-kind="{kind}"][data-reef="scm"]') for kind in ("mirrors", "connections"))
  expect(connections).to_have_attribute("aria-current", "page")
  navigation.open_menu(page)
  # The mark of the choice before has landed.
  expect(page.locator(".menu-ink")).to_have_count(0)
  page.evaluate(WATCH)
  mirrors.click()
  expect(page).to_have_url(re.compile("#/scm/mirrors$"))
  marked(page, expect, mirrors)
  expect(connections).not_to_have_attribute("aria-current", "page")
  assert moved(page)[:2] == ["slides", "landed"]


def test_a_kind_left_before_its_screen_answers_gives_the_mark_back(portal_page):
  opened, expect = portal_page
  page = at(opened, DESK)
  navigation.through_the_menu(page, "scm", "connections")
  mirrors, connections = (page.locator(f'#tabs [data-kind="{kind}"][data-reef="scm"]') for kind in ("mirrors", "connections"))
  expect(connections).to_have_attribute("aria-current", "page")
  # A slow Reef: its screen never says it shows the mirrors, and the clock that gives the mark up (ASKED_MS) never strikes.
  page.evaluate("""() => {
    window.addEventListener("nereus-heading", (event) => {
      if (event.detail && event.detail.tab === "mirrors") {
        event.stopImmediatePropagation();
      }
    }, true);
    const later = window.setTimeout;
    window.setTimeout = (run, wait, ...more) => (wait === 3000 ? 0 : later(run, wait, ...more));
  }""")
  mirrors.click()
  expect(page).to_have_url(re.compile("#/scm/mirrors$"))
  expect(mirrors).to_have_attribute("aria-current", "page")
  page.go_back()
  expect(page).to_have_url(re.compile("#/scm/connections$"))
  marked(page, expect, connections)
  expect(mirrors).not_to_have_attribute("aria-current", "page")


def test_the_entry_touched_twice_or_another_one_meanwhile_ends_on_the_last(portal_page):
  opened, expect = portal_page
  page = at(opened, PHONE)
  navigation.open_menu(page)
  page.evaluate("""() => { for (const name of ["usage", "ideas", "ideas"]) { document.querySelector(`#tabs [data-tab="${name}"]`).click(); } }""")
  expect(page.locator("#tabs")).not_to_have_attribute("data-open", "")
  marked(page, expect, page.locator('#tabs [data-tab="ideas"]'))


@pytest.mark.parametrize("target", ['[data-area="work"]', '[data-tab="usage"]', "#menu-account"])
def test_a_row_shows_a_layer_while_it_is_pressed(portal_page, target):
  opened, expect = portal_page
  page = at(opened, PHONE)
  navigation.open_menu(page)
  navigation.settled(page, lambda box: box["x"] == 0)
  row = page.locator(f"#tabs {target}")
  row.hover()
  page.mouse.down()
  expect(row).to_have_attribute("data-pressed", "")
  row.evaluate("(node) => Promise.all(node.getAnimations({ subtree: true }).map((each) => each.finished)).then(() => {})")
  navigation.poll(page, f"getComputedStyle(document.querySelector('#tabs {target}'), '::after').opacity", "0.12")
  page.mouse.move(380, 400)
  page.mouse.up()
  expect(row).not_to_have_attribute("data-pressed", "")


@pytest.mark.parametrize("size", [PHONE, DESK])
def test_reduced_motion_turns_all_of_it_off(portal_page, size):
  opened, expect = portal_page
  page = at(opened, size, before=lambda page: page.emulate_media(reduced_motion="reduce"))
  navigation.open_menu(page)
  page.evaluate(WATCH)
  still = page.evaluate("""() => ["#tabs", ".menu-panel", ".menu-panel[data-open]", ".menu-arrow", "#menu-account .menu-arrow", "#account-menu"]
    .filter((at) => getComputedStyle(document.querySelector(`#tabs${at === "#tabs" ? "" : ` ${at}`}`)).transitionDuration.split(", ").some((each) => each !== "0s"))""")
  assert still == []
  page.locator('#tabs [data-tab="usage"]').click()
  marked(page, expect, page.locator('#tabs [data-tab="usage"]'))
  if size == PHONE:
    expect(page.locator("#tabs")).not_to_have_attribute("data-open", "")
  navigation.poll(page, "window.moved.map((each) => each[0])", ["closed"] if size == PHONE else [])


def test_the_account_opened_while_the_mark_still_slides_stays_open(portal_page):
  opened, expect = portal_page
  page = at(opened, DESK)
  # Both in one go, before the mark lands; the pinned menu has nothing to close.
  page.evaluate("""() => { document.querySelector('#tabs [data-tab="usage"]').click(); document.getElementById("menu-account").click(); }""")
  marked(page, expect, page.locator('#tabs [data-tab="usage"]'))
  page.evaluate("() => new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done)))")
  expect(page.locator("#menu-account")).to_have_attribute("aria-expanded", "true")


# An animation that does not run to its end, by what the page makes of the one the menu asked for.
BROKEN = {
  "held": "found.pause();",
  "cancelled": "queueMicrotask(() => found.cancel());",
  "never finishing": "Object.defineProperty(found, 'finished', { value: new Promise(() => {}) });",
}


@pytest.mark.parametrize("how", BROKEN)
def test_the_drawer_closes_whatever_becomes_of_the_animation(portal_page, how):
  opened, expect = portal_page
  page = at(opened, PHONE)
  page.evaluate("""() => {
    const animate = Element.prototype.animate;
    Element.prototype.animate = function (...given) {
      const found = animate.apply(this, given);
      if (this.classList.contains("menu-ink")) { %s }
      return found;
    };
  }""" % BROKEN[how])
  navigation.open_menu(page)
  page.locator('#tabs [data-tab="usage"]').click()
  expect(page.locator("#tabs")).not_to_have_attribute("data-open", "")
  marked(page, expect, page.locator('#tabs [data-tab="usage"]'))


def test_a_touch_in_another_area_leaves_no_mark_behind_in_the_first(portal_page):
  opened, expect = portal_page
  page = at(opened, DESK)
  # Two entries of two areas in one go, before the first mark lands.
  page.evaluate("""() => {
    document.querySelector('#tabs [data-tab="usage"]').click();
    document.querySelector('#tabs button[data-area="work"]').click();
    document.querySelector('#tabs [data-tab="presentations"]').click();
  }""")
  marked(page, expect, page.locator('#tabs [data-tab="presentations"]'))


@pytest.mark.parametrize("size", [PHONE, DESK])
def test_a_screen_opened_from_the_menu_by_keyboard_has_its_tabs_walked_and_the_menu_never_takes_the_focus_back(portal_page, size):
  """The menu's keys and the tabs' (#4495) in one walk: the drawer closes over a focus that already went to the tabs."""
  opened, expect = portal_page
  page = at(opened, size)
  page.evaluate(WATCH)
  if size == PHONE:
    page.locator("#menu").focus()
    page.keyboard.press("Enter")
    expect(page.locator("#tabs")).to_have_attribute("data-open", "")
  row = page.locator('#tabs [data-tab="presentations"]')
  if not row.is_visible():
    holder = row.evaluate("(node) => node.closest('.menu-panel').dataset.panelOf")
    area(page, holder).focus()
    page.keyboard.press("Enter")
    expect(area(page, holder)).to_have_attribute("aria-expanded", "true")
  row.focus()
  page.keyboard.press("Enter")
  tabs = page.locator("#reef-tabs [data-screen]:visible")
  expect(tabs).to_have_count(2)
  tabs.nth(0).focus()
  page.keyboard.press("ArrowRight")
  expect(tabs.nth(1)).to_be_focused()
  # Once the mark landed and the drawer closed, the focus is still the tab's, and Escape, a key of the menu's, leaves it there.
  marked(page, expect, row)
  expect(page.locator("#tabs")).not_to_have_attribute("data-open", "")
  if size == PHONE:
    navigation.poll(page, "window.moved.filter((each) => each[0] === 'closed').length", 1)
  page.keyboard.press("Escape")
  expect(tabs.nth(1)).to_be_focused()
  expect(tabs.nth(0)).to_have_attribute("aria-selected", "true")
  page.keyboard.press("Enter")
  expect(tabs.nth(1)).to_have_attribute("aria-selected", "true")
  expect(tabs.nth(1)).to_be_focused()
