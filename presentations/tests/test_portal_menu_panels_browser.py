"""The portal's menu of areas (#3787, docs/specs/portal-pattern/reef-menu.html, menu C) in headless Chromium, on the navigation
tests' stand: a few areas, each opening a panel with its Reefs and their kinds. On a phone the panel takes the menu's place, with a
way back; from 600 px it opens beside the menu, which is pinned, away behind its button, or shown over the screen while the pointer
is on it. A Reef with no screen and a Reef that names no area have their row, every page is reached at every width by the pointer
and by the keyboard, and the menu holds when the read of the Reefs fails. Skips when there is no browser."""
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


reef_screen = load("reef_screen_stand", HERE / "test_reef_screen_browser.py")
navigation = reef_screen.navigation
portal_page = navigation.portal_page
APPROVALS = {"reef": "authorization", "tab": "Approvals", "element": "nereus-approvals", "module": "frame.js", "icon": "verified-user", "source": """
customElements.define("nereus-approvals", class extends HTMLElement {
  connectedCallback() { this.dispatchEvent(new CustomEvent("nereus-count", { detail: { count: 3 } })); }
});"""}
ITEMS = [*navigation.PRESENTATIONS, navigation.TIDE, navigation.USAGE, APPROVALS]
MARKUP = "<img src=x onerror=alert(1)> Vault"
# Two kinds in Data named by their contract alone, one of them with markup in its words; and a Reef with kinds and no area.
KINDS = {"databases": {"kind": "Database", "owner": False, "served": True, "mandates": []}}


def named(name, title, area=None, icon="storage"):
  screen = {"title": title, "kinds": [{"kind": "databases", "title": {"en": "Databases", "pt-BR": "Bancos de dados"}, "one": {"en": "database"},
                                         "empty": {"en": "A database keeps rows."}, "command": f"{name} database", "fields": reef_screen.SCREEN["kinds"][0]["fields"]}]}
  return {"name": name, "icon": icon, "kinds": KINDS, "screen": {**screen, **({"area": area} if area else {})}}


MORE = (named("database", {"en": "Database", "pt-BR": "Banco"}, "data"), named("vault", {"en": MARKUP}, "data"), named("backup", {"en": "Backup"}))
SIZES = [(390, 844), (412, 640), (768, 1024), (1440, 900)]
PHONES = SIZES[:2]


def answers(more=MORE):
  api = reef_screen.api(more=more)
  api["/v1/screens"][1]["items"] = [{key: value for key, value in item.items() if key != "source"} for item in ITEMS]
  return {**api, **{f"/v1/{reef}/databases": (200, {"items": []}) for reef in ("database", "vault", "backup")}}


def at(opened, size, **more):
  page = opened(ITEMS, width=size[0], height=size[1], **{"api": answers(), **more})
  page.locator("#tabs[data-ready]").wait_for(state="attached")
  page.locator('#tabs [data-area="source"]').wait_for(state="attached")
  return page


def area(page, name):
  return page.locator(f'#tabs button[data-area="{name}"]')


def panel(page):
  return page.locator("#tabs .menu-panel:visible")


def width_of(page):
  """The room the shell leaves the menu: where the content starts."""
  page.wait_for_timeout(300)
  return page.locator("main").bounding_box()["x"]


# ---- A phone: the panel takes the menu's place.

@pytest.mark.parametrize("size", PHONES)
def test_on_a_phone_an_area_s_panel_takes_the_menu_s_place_and_a_kind_is_reached(portal_page, size):
  opened, expect = portal_page
  page = at(opened, size)
  page.locator("#menu").click()
  expect(page.locator("#tabs button[data-area]:visible .label")).to_have_text(["Platform", "Work", "Source", "Data"])
  expect(page.locator("#tabs [data-tab]:visible")).to_have_count(0)
  area(page, "source").click()
  expect(page.locator("#tabs button[data-area]:visible")).to_have_count(0)
  expect(panel(page).locator(".menu-reef")).to_have_text(["SCM"])
  expect(panel(page).locator("[data-kind]")).to_have_text(["Connections", "Mirrors"])
  # A kind has its Reef's icon.
  icon = page.evaluate("import('/icons.js').then((icons) => icons.icon(document, 'account-tree').querySelector('path').getAttribute('d'))")
  expect(panel(page).locator('[data-kind="mirrors"] svg path').first).to_have_attribute("d", icon)
  panel(page).locator('[data-kind="mirrors"]').click()
  expect(page).to_have_url(re.compile("#/scm/mirrors$"))
  expect(page.locator("#tabs")).not_to_have_attribute("data-open", "")
  expect(page.locator("nereus-reef-screen .nk-pane-row")).to_have_count(4)
  # Opened again: the areas, the one the person is in marked; its panel marks the kind.
  page.locator("#menu").click()
  expect(area(page, "source")).to_have_attribute("aria-current", "true")
  area(page, "source").click()
  expect(panel(page).locator('[aria-current="page"]:visible')).to_have_text(["Mirrors"])


@pytest.mark.parametrize("size", PHONES)
def test_on_a_phone_the_way_back_escape_and_the_scrim_keep_the_focus_and_the_page_s_scroll(portal_page, size):
  opened, expect = portal_page
  page = at(opened, size)
  # What scrolls on a phone's Status: its list.
  main = page.locator("#status-rows")
  main.wait_for()
  main.evaluate("(node) => { const more = document.createElement('div'); more.style.height = '2000px'; more.style.flex = 'none'; node.append(more); node.scrollTop = 120; }")
  expect(main).to_have_js_property("scrollTop", 120)
  page.locator("#menu").click()
  area(page, "platform").click()
  expect(page.locator(".menu-back:visible")).to_be_focused()
  expect(page.locator(".menu-back:visible")).to_have_attribute("aria-label", "Back from Platform")
  page.locator(".menu-back:visible").click()
  expect(panel(page)).to_have_count(0)
  expect(area(page, "platform")).to_be_focused()
  area(page, "work").click()
  # Escape goes one step at a time: the panel, then the menu.
  page.keyboard.press("Escape")
  expect(area(page, "work")).to_be_focused()
  expect(page.locator("#tabs")).to_have_attribute("data-open", "")
  page.keyboard.press("Escape")
  expect(page.locator("#tabs")).not_to_have_attribute("data-open", "")
  expect(page.locator("#menu")).to_be_focused()
  # Closed from the scrim with a panel open, the menu opens at its areas again.
  page.locator("#menu").click()
  area(page, "data").click()
  page.locator("#scrim").click(position={"x": size[0] - 8, "y": 300})
  expect(page.locator("#menu")).to_be_focused()
  page.locator("#menu").click()
  expect(page.locator("#tabs button[data-area]:visible")).to_have_count(4)
  expect(main).to_have_js_property("scrollTop", 120)


def test_on_a_phone_the_browser_s_back_leaves_no_menu_open_over_the_page_it_returns_to(portal_page):
  opened, expect = portal_page
  page = at(opened, PHONES[0])
  navigation.through_the_menu(page, "scm", "connections")
  navigation.through_the_menu(page, "scm", "mirrors")
  page.locator("#menu").click()
  area(page, "source").click()
  page.go_back()
  expect(page).to_have_url(re.compile("#/scm/connections$"))
  expect(page.locator("#tabs")).not_to_have_attribute("data-open", "")


# Chrome on Android gives its Back to the page's open CloseWatcher; a stand-in, since a computer's browser has no such button.
WATCHER = """window.watchers = [];
window.CloseWatcher = class extends EventTarget {
  constructor() { super(); this.live = true; window.watchers.push(this); }
  destroy() { this.live = false; }
};
window.deviceBack = () => { const own = window.watchers.filter((each) => each.live).pop(); if (!own) return false; own.live = false; own.dispatchEvent(new Event("close")); return true; };"""


def test_the_device_s_back_closes_the_panel_then_the_menu(portal_page):
  opened, expect = portal_page
  page = at(opened, PHONES[0], script=WATCHER)
  back = lambda: page.evaluate("window.deviceBack()")
  assert back() is False
  page.locator("#menu").click()
  area(page, "data").click()
  assert back() is True
  expect(area(page, "data")).to_be_focused()
  expect(page.locator("#tabs")).to_have_attribute("data-open", "")
  assert back() is True
  expect(page.locator("#tabs")).not_to_have_attribute("data-open", "")
  assert back() is False


@pytest.mark.parametrize("locale,scheme", [("en-US", "light"), ("pt-BR", "dark")])
@pytest.mark.parametrize("size", PHONES)
def test_on_a_phone_every_target_is_44_px_and_whole_inside_the_menu(portal_page, size, locale, scheme):
  opened, expect = portal_page
  page = at(opened, size, locale=locale, scheme=scheme)
  page.locator("#menu").click()
  navigation.settled(page, lambda box: box["x"] == 0)
  for name in [None, "platform", "work", "source", "data"]:
    if name:
      area(page, name).click()
    seen = page.locator("#tabs button:visible")
    for index in range(seen.count()):
      seen.nth(index).scroll_into_view_if_needed()
      box = seen.nth(index).bounding_box()
      assert box["height"] >= 44 and box["width"] >= 44, box
      assert box["x"] >= 0 and box["x"] + box["width"] <= size[0] and box["y"] >= 0 and box["y"] + box["height"] <= size[1], box
    wide = page.locator("#tabs").evaluate("(node) => node.scrollWidth - node.clientWidth")
    assert wide <= 0
    if name:
      navigation.shot(page, f"menu-panel-{name}-{size[0]}x{size[1]}-{locale}-{scheme}")
      page.locator(".menu-back:visible").click()


# ---- From 600 px: pinned, away, or over the screen while the pointer is on it.

def test_on_a_desktop_the_button_pins_the_menu_and_puts_it_away_and_the_choice_is_kept(portal_page):
  opened, expect = portal_page
  page = at(opened, (1440, 900))
  pin = page.locator("#menu-pin")
  assert width_of(page) == 244
  place = pin.bounding_box()
  area(page, "platform").click()
  navigation.shot(page, "menu-pinned-1440x900-dark")
  area(page, "platform").click()
  expect(pin).to_have_attribute("aria-label", "Hide the menu")
  pin.click()
  assert width_of(page) == 0
  # Away, only the button is left, where it was.
  expect(page.locator("#tabs button:visible")).to_have_count(1)
  now = pin.bounding_box()
  assert now == place
  expect(pin).to_have_attribute("aria-expanded", "false")
  page.reload()
  page.locator('#tabs [data-area="source"]').wait_for(state="attached")
  assert width_of(page) == 0
  page.locator("#menu-pin").click()
  assert width_of(page) == 244
  page.reload()
  page.locator('#tabs [data-area="source"]').wait_for(state="attached")
  assert width_of(page) == 244


def test_with_the_pointer_on_the_button_the_menu_shows_over_the_screen_until_the_pointer_leaves(portal_page):
  opened, expect = portal_page
  page = at(opened, (768, 1024))
  assert width_of(page) == 0
  page.locator("#menu-pin").hover()
  expect(area(page, "source")).to_be_visible()
  # Over the screen: it takes no room.
  assert width_of(page) == 0
  area(page, "source").click()
  navigation.shot(page, "menu-over-768x1024-dark")
  panel(page).locator('[data-kind="mirrors"]').hover()
  page.wait_for_timeout(400)
  expect(panel(page)).to_have_count(1)
  page.mouse.move(700, 700)
  expect(area(page, "source")).to_be_hidden()
  expect(panel(page)).to_have_count(0)
  # A kind is reached from it, and the menu goes once the pointer left.
  page.locator("#menu-pin").hover()
  area(page, "source").click()
  panel(page).locator('[data-kind="mirrors"]').click()
  expect(page.locator("nereus-reef-screen .nk-pane-row").first).to_be_visible()
  page.mouse.move(700, 700)
  expect(area(page, "source")).to_be_hidden()
  # A click while it shows keeps it open.
  page.locator("#menu-pin").hover()
  page.locator("#menu-pin").click()
  page.mouse.move(700, 700)
  page.wait_for_timeout(400)
  expect(area(page, "source")).to_be_visible()
  assert width_of(page) == 244


@pytest.mark.parametrize("kind", ["touch", "pen"])
def test_a_touch_or_a_pen_on_the_button_never_opens_a_menu_that_only_a_pointer_could_leave(portal_page, kind):
  opened, expect = portal_page
  page = at(opened, (768, 1024), touch=True)
  pin = page.locator("#menu-pin")
  pin.dispatch_event("pointerenter", {"pointerType": kind})
  expect(area(page, "source")).to_be_hidden()
  if kind == "touch":
    pin.tap()
  else:
    pin.click()
  expect(area(page, "source")).to_be_visible()
  # The finger left: the menu and its panel stay.
  area(page, "source").dispatch_event("click")
  page.locator("#tabs").dispatch_event("pointerleave", {"pointerType": kind})
  page.wait_for_timeout(400)
  expect(panel(page)).to_have_count(1)
  # A tap outside closes the panel, and one on the button puts the menu away.
  page.touchscreen.tap(700, 800)
  expect(panel(page)).to_have_count(0)
  page.touchscreen.tap(pin.bounding_box()["x"] + 16, pin.bounding_box()["y"] + 16)
  expect(area(page, "source")).to_be_hidden()


def test_a_touch_outside_ends_a_menu_the_mouse_opened(portal_page):
  opened, expect = portal_page
  page = at(opened, (768, 1024), touch=True)
  page.locator("#menu-pin").hover()
  expect(area(page, "source")).to_be_visible()
  page.locator("main").dispatch_event("pointerdown", {"pointerType": "touch"})
  expect(area(page, "source")).to_be_hidden()


def test_the_menu_works_by_the_keyboard_from_600_px(portal_page):
  opened, expect = portal_page
  page = at(opened, (768, 1024))
  page.locator("#menu-pin").focus()
  # Away, nothing of the menu but its button is on the keyboard's path.
  page.keyboard.press("Tab")
  expect(page.locator("#tabs :focus")).to_have_count(0)
  page.locator("#menu-pin").focus()
  page.keyboard.press("Enter")
  for expected in ("platform", "work", "source"):
    page.keyboard.press("Tab")
    expect(area(page, expected)).to_be_focused()
  expect(area(page, "source")).to_have_attribute("aria-expanded", "false")
  page.keyboard.press("Enter")
  expect(area(page, "source")).to_have_attribute("aria-expanded", "true")
  expect(panel(page).locator('[data-kind="connections"]')).to_be_focused()
  page.keyboard.press("Escape")
  expect(panel(page)).to_have_count(0)
  expect(area(page, "source")).to_be_focused()
  page.keyboard.press("Enter")
  page.keyboard.press("Tab")
  page.keyboard.press("Enter")
  expect(page).to_have_url(re.compile("#/scm/mirrors$"))
  # Chosen: the panel is gone and the focus is where it opened, never lost.
  expect(panel(page)).to_have_count(0)
  expect(area(page, "source")).to_be_focused()
  # Out of the panel, past its end, it closes behind the focus.
  page.keyboard.press("Enter")
  page.locator("#menu-account").focus()
  page.keyboard.press("Tab")
  expect(panel(page)).to_have_count(0)


@pytest.mark.parametrize("size", [(600, 800), (768, 1024), (1440, 900)])
def test_away_the_button_covers_nothing_of_the_top_bar(portal_page, size):
  opened, expect = portal_page
  page = at(opened, size, script="try { localStorage.setItem('nereus.menu', 'away'); } catch (error) {}")
  pin = page.locator("#menu-pin").bounding_box()
  covered = page.evaluate("""(pin) => [...document.querySelectorAll("#app-bar *")].filter((node) => {
    const box = node.getBoundingClientRect();
    return node.children.length === 0 && box.width > 0 && box.height > 0 && getComputedStyle(node).visibility !== "hidden"
      && box.left < pin.x + pin.width && box.right > pin.x && box.top < pin.y + pin.height && box.bottom > pin.y;
  }).map((node) => node.outerHTML.slice(0, 120))""", pin)
  assert covered == []


# ---- What the menu holds.

@pytest.mark.parametrize("size", SIZES)
def test_every_page_of_today_is_reached_at_every_width(portal_page, size):
  opened, expect = portal_page
  page = at(opened, size)
  for tab in ("usage", "ideas", "presentations", "authorization", "status"):
    navigation.through_the_menu(page, tab)
    expect(page.locator(f'#tabs [data-tab="{tab}"]')).to_have_attribute("aria-current", "page")
  for tab, kind in (("scm", "mirrors"), ("scm", "connections"), ("database", "databases"), ("backup", "databases")):
    navigation.through_the_menu(page, tab, kind)
    expect(page).to_have_url(re.compile(f"#/{tab}/{kind}$"))
    expect(page.locator(f'#tabs [data-reef="{tab}"][data-kind="{kind}"]')).to_have_attribute("aria-current", "page")
  navigation.open_menu(page)
  page.locator("#menu-settings").click()
  expect(page).to_have_url(re.compile("#/profile/preferences$"))
  expect(page.locator('#tabs [data-area][aria-current], #tabs [data-tab][aria-current="page"], #tabs [data-kind][aria-current]')).to_have_count(0)


@pytest.mark.parametrize("size", SIZES)
def test_a_reef_with_no_screen_has_a_row_and_one_with_no_area_sits_under_other_reefs(portal_page, size):
  opened, expect = portal_page
  page = at(opened, size)
  navigation.open_menu(page)
  area(page, "platform").click()
  own = panel(page)
  expect(own.locator(".menu-reef")).to_have_text(["Other Reefs", "Backup"])
  expect(own.locator("button:visible:not(.menu-back) .label")).to_have_text(["Status", "Usage", "Tide", "Edge", "Databases"])
  own.locator('[data-tab="edge"]').click()
  expect(page).to_have_url(re.compile("#/edge$"))
  expect(page.locator("nereus-reef-bare")).to_contain_text("This Reef has no screen yet: use it with the CLI.")
  expect(page.locator("nereus-reef-bare")).to_contain_text("Show CLI command")
  expect(page.locator('#tabs [data-tab="edge"]')).to_have_attribute("aria-current", "page")


def test_a_reef_s_words_are_text_and_follow_the_language(portal_page):
  opened, expect = portal_page
  page = at(opened, (1440, 900))
  area(page, "data").click()
  expect(panel(page).locator(".menu-reef")).to_have_text(["Database", MARKUP])
  expect(panel(page).locator("img")).to_have_count(0)
  navigation.choose_language(page, "pt-BR")
  expect(page.locator("#tabs button[data-area] .label")).to_have_text(["Plataforma", "Trabalho", "Código", "Dados"])
  expect(panel(page).locator(".menu-reef")).to_have_text(["Banco", MARKUP])
  expect(panel(page).locator("[data-kind]")).to_have_text(["Bancos de dados", "Bancos de dados"])
  expect(page.locator("#menu-pin")).to_have_attribute("aria-label", "Esconder o menu")


def test_an_area_says_how_much_waits_in_it(portal_page):
  opened, expect = portal_page
  page = at(opened, (1440, 900))
  expect(area(page, "work").locator(".count")).to_have_text("3")
  expect(area(page, "platform").locator(".count:visible")).to_have_count(0)
  area(page, "work").click()
  expect(page.locator('#tabs [data-tab="authorization"] .count')).to_have_text("3")


def test_the_panel_says_its_state_to_a_screen_reader(portal_page):
  opened, expect = portal_page
  page = at(opened, (1440, 900))
  button = area(page, "source")
  own = page.locator(f"#{button.get_attribute('aria-controls')}")
  expect(own).to_be_hidden()
  button.click()
  expect(own).to_be_visible()
  expect(page.get_by_role("group", name="Source")).to_be_visible()
  expect(page.get_by_role("group", name="SCM").get_by_role("button", name="Mirrors")).to_be_visible()
  # A second press closes it.
  button.click()
  expect(own).to_be_hidden()


# ---- When the read of the installed Reefs fails; before they are known is test_portal_menu_first_paint_browser.py's.

@pytest.mark.parametrize("size", [(390, 844), (1440, 900)])
def test_a_read_of_the_reefs_that_fails_keeps_the_portal_s_own_screens_and_reads_again(portal_page, size):
  opened, expect = portal_page
  script = "try { localStorage.setItem('nereus.nav', 'drawer'); } catch (error) {}"
  page = opened([], width=size[0], height=size[1], script=script, api={**answers(), "/v1/screens": (503, {"error": {"code": 503, "message": "cannot read"}})})
  page.locator("#tabs[data-ready]").wait_for(state="attached")
  navigation.open_menu(page)
  expect(page.locator("#tabs button[data-area] .label")).to_have_text(["Platform"])
  expect(page.locator("#menu-failed")).to_contain_text("The Reefs did not load.")
  page.stand.api.update(answers())
  page.locator("#menu-failed button").click()
  expect(page.locator("#tabs button[data-area] .label")).to_have_text(["Platform", "Work", "Source", "Data"])
  expect(page.locator("#menu-failed")).to_have_count(0)
  expect(page.locator("#tabs :focus")).to_have_count(1)


def unread(opened, size, script=None):
  """The portal once the read of the Reefs failed; script=None is a first visit, with no mode kept."""
  api = {**answers(), "/v1/screens": (503, {"error": {"code": 503, "message": "cannot read"}})}
  page = opened([], width=size[0], height=size[1], api=api, **({"script": script} if script else {}))
  page.locator("#tabs[data-ready]").wait_for(state="attached")
  return page


@pytest.mark.parametrize("size", PHONES)
def test_in_a_phone_s_bar_a_failed_read_is_one_line_over_the_bar_and_the_buttons_keep_their_room(portal_page, size):
  opened, expect = portal_page
  page = unread(opened, size)
  line = page.locator("#menu-failed")
  expect(line).to_contain_text("The Reefs did not load.")
  # One line of text, a target for a finger, and the bar as high as with no failure.
  expect(line.locator("p")).to_have_css("height", "18px")
  expect(line.locator("button")).to_have_css("height", "44px")
  expect(page.locator("#tabs")).to_have_css("height", "64px")
  bar, box = page.locator("#tabs").bounding_box(), line.bounding_box()
  assert (bar["height"], bar["x"], bar["width"]) == (64, 0, size[0]), bar
  assert box["x"] == 0 and box["width"] == size[0] and box["height"] <= 48, box
  assert abs(box["y"] + box["height"] - bar["y"]) <= 1, (box, bar)
  buttons = [each.bounding_box() for each in page.locator("#tabs [data-tab]:visible").all()]
  assert abs(sum(each["width"] for each in buttons) - size[0]) < 40, buttons
  navigation.shot(page, f"menu-failed-bar-{size[0]}")
  page.stand.api.update(answers())
  line.locator("button").click()
  expect(line).to_have_count(0)


@pytest.mark.parametrize("size", [(390, 844), (1440, 900)])
def test_try_again_pressed_twice_draws_each_reef_once(portal_page, size):
  opened, expect = portal_page
  page = unread(opened, size, "try { localStorage.setItem('nereus.nav', 'drawer'); } catch (error) {}")
  navigation.open_menu(page)
  page.stand.api.update(answers())
  # Both presses before any answer.
  page.locator("#menu-failed button").evaluate("(button) => { button.click(); button.click(); }")
  expect(page.locator("#menu-failed")).to_have_count(0)
  page.wait_for_timeout(500)
  for tab in ("scm", "edge", "database"):
    expect(page.locator(f'#tabs [data-tab="{tab}"]')).to_have_count(1)


@pytest.mark.parametrize("size", [(390, 844), (1440, 900)])
def test_a_reef_whose_screens_are_the_portal_s_own_has_no_row_that_says_it_has_none(portal_page, size):
  opened, expect = portal_page
  page = at(opened, size)
  expect(page.locator('#tabs [data-tab="edge"]')).to_have_count(1)
  expect(page.locator('#tabs [data-tab="tenancy"]')).to_have_count(0)
