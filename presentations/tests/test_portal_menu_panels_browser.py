"""The portal's menu of areas (#3787, #4374, docs/specs/portal-pattern/your-profile.html) in headless Chromium, on the navigation
tests' stand: a few areas, each opening its Reefs and their kinds in place, one at a time (#4374), in a phone's drawer and, from
600 px, in the menu at the side, which is pinned, away behind its button, or shown over the screen while the pointer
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


def still(page):
  """Waits for what moves in the menu to land."""
  page.locator("#tabs").evaluate("(node) => Promise.all(node.getAnimations({ subtree: true }).map((each) => each.finished.catch(() => {}))).then(() => {})")


def width_of(page):
  """The room the shell leaves the menu: where the content starts."""
  page.wait_for_timeout(300)
  return page.locator("main").bounding_box()["x"]


# ---- A phone: an area opens downwards, in place, one at a time (#4374).

@pytest.mark.parametrize("size", PHONES)
def test_on_a_phone_an_area_opens_in_place_and_closes_the_one_open(portal_page, size):
  opened, expect = portal_page
  page = at(opened, size)
  page.locator("#menu").click()
  areas = page.locator("#tabs button[data-area]:visible .label")
  # The drawer opens with the area of the open screen expanded, its entry marked and focused.
  expect(areas).to_have_text(["Platform", "Work", "Source", "Data"])
  expect(panel(page)).to_have_count(1)
  expect(area(page, "platform")).to_have_attribute("aria-expanded", "true")
  expect(page.locator('#tabs [data-tab="status"]')).to_have_attribute("aria-current", "page")
  expect(page.locator('#tabs [data-tab="status"]')).to_be_focused()
  area(page, "source").click()
  # Every area stays in sight, one open, its entries right under its row and over the next area.
  expect(areas).to_have_text(["Platform", "Work", "Source", "Data"])
  expect(area(page, "source")).to_have_attribute("aria-expanded", "true")
  expect(area(page, "source")).to_be_focused()
  expect(area(page, "platform")).to_have_attribute("aria-expanded", "false")
  # The area closed holds the open screen: its own row carries the mark.
  expect(area(page, "platform")).to_have_attribute("aria-current", "true")
  expect(panel(page)).to_have_count(1)
  expect(panel(page).locator(".menu-reef")).to_have_text(["SCM"])
  expect(panel(page).locator("[data-kind]")).to_have_text(["Connections", "Mirrors"])
  still(page)
  head, inside, after = area(page, "source").bounding_box(), panel(page).bounding_box(), area(page, "data").bounding_box()
  assert head["y"] + head["height"] <= inside["y"] + 1 and inside["y"] + inside["height"] <= after["y"] + 1, (head, inside, after)
  # Lower rows inside: 48 px against an area's 56.
  expect(area(page, "source")).to_have_css("height", "56px")
  expect(panel(page).locator("[data-kind]").first).to_have_css("height", "48px")
  # A kind has its Reef's icon.
  icon = page.evaluate("import('/icons.js').then((icons) => icons.icon(document, 'account-tree').querySelector('path').getAttribute('d'))")
  expect(panel(page).locator('[data-kind="mirrors"] svg path').first).to_have_attribute("d", icon)
  panel(page).locator('[data-kind="mirrors"]').click()
  expect(page).to_have_url(re.compile("#/scm/mirrors$"))
  expect(page.locator("#tabs")).not_to_have_attribute("data-open", "")
  expect(page.locator("nereus-reef-screen .nk-pane-row")).to_have_count(4)
  # Opened again: the area the person is in, its entry marked and not its row; closed by hand, its row carries the mark.
  page.locator("#menu").click()
  expect(area(page, "source")).to_have_attribute("aria-expanded", "true")
  expect(area(page, "source")).not_to_have_attribute("aria-current", "true")
  expect(panel(page).locator('[aria-current="page"]:visible')).to_have_text(["Mirrors"])
  area(page, "source").click()
  expect(panel(page)).to_have_count(0)
  expect(area(page, "source")).to_have_attribute("aria-current", "true")


@pytest.mark.parametrize("size", PHONES)
def test_on_a_phone_escape_and_the_scrim_close_the_menu_and_keep_the_focus_and_the_page_s_scroll(portal_page, size):
  opened, expect = portal_page
  page = at(opened, size)
  # What scrolls on a phone's Status: its list.
  main = page.locator("#status-rows")
  main.wait_for()
  main.evaluate("(node) => { const more = document.createElement('div'); more.style.height = '2000px'; more.style.flex = 'none'; node.append(more); node.scrollTop = 120; }")
  expect(main).to_have_js_property("scrollTop", 120)
  page.locator("#menu").click()
  area(page, "work").click()
  expect(area(page, "work")).to_be_focused()
  # An open area is no step of its own: Escape closes the menu.
  page.keyboard.press("Escape")
  expect(page.locator("#tabs")).not_to_have_attribute("data-open", "")
  expect(page.locator("#menu")).to_be_focused()
  # Closed from the scrim with another area open, the menu opens at the open screen's again.
  page.locator("#menu").click()
  area(page, "data").click()
  page.locator("#scrim").click(position={"x": size[0] - 8, "y": 300})
  expect(page.locator("#menu")).to_be_focused()
  page.locator("#menu").click()
  expect(page.locator("#tabs button[data-area]:visible")).to_have_count(4)
  expect(area(page, "platform")).to_have_attribute("aria-expanded", "true")
  expect(main).to_have_js_property("scrollTop", 120)


@pytest.mark.parametrize("size", PHONES)
def test_the_drawer_s_head_and_foot_stay_in_sight_while_its_areas_scroll(portal_page, size):
  opened, expect = portal_page
  page = at(opened, size)
  page.locator("#menu").click()
  navigation.settled(page, lambda box: box["x"] == 0)
  still(page)
  for top in (0, 4000):
    page.locator("#tabs").evaluate("(node, top) => { node.scrollTop = top; }", top)
    head, foot = page.locator("#tabs .drawer-head").bounding_box(), page.locator("#menu-foot").bounding_box()
    assert abs(head["y"]) <= 1 and abs(foot["y"] + foot["height"] - size[1]) <= 1, (head, foot)
  # The last area, opened at the end of the menu, shows its entries over the foot.
  area(page, "data").click()
  still(page)
  first = panel(page).locator("button:visible").first.bounding_box()
  assert first["y"] + first["height"] <= foot["y"], first


def test_a_row_reached_while_its_area_opens_stays_where_it_is_in_the_area(portal_page):
  opened, _ = portal_page
  page = at(opened, (412, 640))
  navigation.through_the_menu(page, "database", "databases")
  navigation.open_menu(page)
  still(page)
  # The focus brings a row into view: the area's own box must not scroll for it, or its rows slide back as it grows, under a finger.
  places = page.evaluate("""async () => {
    const row = document.querySelector('#tabs [data-reef="backup"][data-kind]');
    const panel = row.closest(".menu-panel");
    const place = () => Math.round(row.getBoundingClientRect().top - panel.getBoundingClientRect().top);
    document.querySelector('#tabs button[data-area="platform"]').click();
    const places = [place()];
    row.focus();
    places.push(place());
    await Promise.all(panel.getAnimations().map((each) => each.finished));
    return [...places, place()];
  }""")
  assert len(set(places)) == 1, places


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


def test_the_device_s_back_closes_the_menu(portal_page):
  opened, expect = portal_page
  page = at(opened, PHONES[0], script=WATCHER)
  back = lambda: page.evaluate("window.deviceBack()")
  assert back() is False
  page.locator("#menu").click()
  area(page, "data").click()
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
    if name and area(page, name).get_attribute("aria-expanded") == "false":
      area(page, name).click()
    still(page)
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


# ---- From 600 px: pinned (from 1000 px on a first visit), away, or over the screen while the pointer is on it.

def test_on_a_desktop_the_button_pins_the_menu_and_puts_it_away_and_the_choice_is_kept(portal_page):
  opened, expect = portal_page
  page = at(opened, (1440, 900))
  pin = page.locator("#menu-pin")
  assert width_of(page) == 244
  place = pin.bounding_box()
  navigation.shot(page, "menu-pinned-1440x900-dark")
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
  # Over the screen: it takes no room. The open screen's area is expanded.
  assert width_of(page) == 0
  expect(area(page, "platform")).to_have_attribute("aria-expanded", "true")
  area(page, "source").click()
  navigation.shot(page, "menu-over-768x1024-dark")
  panel(page).locator('[data-kind="mirrors"]').hover()
  page.wait_for_timeout(400)
  expect(panel(page)).to_have_count(1)
  page.mouse.move(700, 700)
  expect(area(page, "source")).to_be_hidden()
  expect(panel(page)).to_have_count(0)
  # A kind is reached from it, and the menu goes with the pointer still on it: it would cover the screen.
  page.locator("#menu-pin").hover()
  if area(page, "source").get_attribute("aria-expanded") == "false":
    area(page, "source").click()
  panel(page).locator('[data-kind="mirrors"]').click()
  expect(page.locator("nereus-reef-screen .nk-pane-row").first).to_be_visible()
  expect(area(page, "source")).to_be_hidden()
  page.mouse.move(700, 700)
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
  # The finger left: the menu and its area stay.
  area(page, "source").dispatch_event("click")
  page.locator("#tabs").dispatch_event("pointerleave", {"pointerType": kind})
  page.wait_for_timeout(400)
  expect(panel(page)).to_have_count(1)
  # A tap outside changes nothing of a pinned menu, and one on the button puts it away.
  page.touchscreen.tap(700, 800)
  expect(area(page, "source")).to_have_attribute("aria-expanded", "true")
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
  # The Home's row, over the areas (#4851).
  page.keyboard.press("Tab")
  expect(page.locator('#tabs [data-tab="home"]')).to_be_focused()
  # The open screen's area is expanded, so its entries are on the path; closed, none is.
  page.keyboard.press("Tab")
  expect(area(page, "platform")).to_be_focused()
  page.keyboard.press("Tab")
  expect(page.locator('#tabs [data-tab="status"]')).to_be_focused()
  area(page, "platform").focus()
  page.keyboard.press("Enter")
  expect(area(page, "platform")).to_have_attribute("aria-expanded", "false")
  for expected in ("work", "source"):
    page.keyboard.press("Tab")
    expect(area(page, expected)).to_be_focused()
  page.keyboard.press("Enter")
  expect(area(page, "source")).to_have_attribute("aria-expanded", "true")
  expect(area(page, "source")).to_be_focused()
  # An open area covers nothing, so Escape and the focus gone elsewhere leave it open.
  page.keyboard.press("Escape")
  expect(area(page, "source")).to_have_attribute("aria-expanded", "true")
  page.keyboard.press("Tab")
  expect(panel(page).locator('[data-kind="connections"]')).to_be_focused()
  page.keyboard.press("Tab")
  page.keyboard.press("Enter")
  expect(page).to_have_url(re.compile("#/scm/mirrors$"))
  # Chosen: the entry carries the mark and the focus goes to the screen's content (#3250).
  expect(panel(page).locator('[data-kind="mirrors"]')).to_have_attribute("aria-current", "page")
  expect(page.locator("main.card")).to_be_focused()


@pytest.mark.parametrize("width", [1000, 1100, 1280])
def test_from_1000_px_the_menu_is_pinned_and_a_list_and_its_item_fit_beside_it(portal_page, width):
  opened, expect = portal_page
  page = at(opened, (width, 800))
  expect(page.locator("html")).to_have_attribute("data-menu", "pinned")
  assert width_of(page) == 244
  expect(page.locator("#status-split")).to_have_attribute("data-panes", "two")
  wide = page.evaluate("[document.documentElement.scrollWidth, document.querySelector('main').scrollWidth - document.querySelector('main').clientWidth]")
  assert wide == [width, 0], wide
  expect(page.locator("#menu")).to_be_hidden()
  navigation.shot(page, f"menu-pinned-{width}")


def test_the_pinned_menu_opens_its_areas_in_place_in_lower_rows(portal_page):
  opened, expect = portal_page
  page = at(opened, (1280, 800))
  # The open screen's area is expanded from the start, its entry marked.
  expect(area(page, "platform")).to_have_attribute("aria-expanded", "true")
  expect(page.locator('#tabs [data-tab="status"]')).to_be_visible()
  area(page, "source").click()
  expect(panel(page)).to_have_count(1)
  expect(area(page, "platform")).to_have_attribute("aria-current", "true")
  still(page)
  head, inside, after = area(page, "source").bounding_box(), panel(page).bounding_box(), area(page, "data").bounding_box()
  assert head["y"] + head["height"] <= inside["y"] + 1 and inside["y"] + inside["height"] <= after["y"] + 1, (head, inside, after)
  expect(area(page, "source")).to_have_css("height", "40px")
  expect(panel(page).locator("[data-kind]").first).to_have_css("height", "36px")
  # Inside the menu, never over the screen.
  assert inside["x"] >= 0 and inside["x"] + inside["width"] <= 244, inside
  navigation.shot(page, "menu-pinned-source-1280x800")
  # A screen of another area reached from elsewhere: the menu follows it. One closed by hand stays closed in its own area.
  page.evaluate("location.hash = '#/database/databases'")
  expect(area(page, "data")).to_have_attribute("aria-expanded", "true")
  expect(panel(page).locator('[aria-current="page"]:visible')).to_have_text(["Databases"])
  area(page, "data").click()
  page.evaluate("location.hash = '#/vault/databases'")
  expect(area(page, "data")).to_have_attribute("aria-current", "true")
  expect(area(page, "data")).to_have_attribute("aria-expanded", "false")


@pytest.mark.parametrize("size", [(844, 390), (1280, 420)])
def test_on_a_low_window_the_button_and_the_account_stay_in_sight_while_the_areas_scroll(portal_page, size):
  opened, expect = portal_page
  page = at(opened, size, script="try { localStorage.setItem('nereus.menu.narrow', 'pinned'); } catch (error) {}")
  still(page)
  for top in (0, 4000):
    page.locator("#tabs").evaluate("(node, top) => { node.scrollTop = top; }", top)
    pin, account = page.locator("#menu-pin").bounding_box(), page.locator("#menu-account").bounding_box()
    assert pin["y"] >= 0 and pin["y"] + pin["height"] <= 48 and account["y"] + account["height"] <= size[1] - 29, (pin, account)
  navigation.poll(page, "document.getElementById('tabs').scrollTop > 0", True)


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
  navigation.open_account(page)
  page.locator("#menu-settings").click()
  expect(page).to_have_url(re.compile("#/profile/preferences$"))
  expect(page.locator('#tabs [data-area][aria-current], #tabs [data-tab][aria-current="page"], #tabs [data-kind][aria-current]')).to_have_count(0)


@pytest.mark.parametrize("size", SIZES)
def test_a_reef_with_no_screen_has_a_row_and_one_with_no_area_sits_under_other_reefs(portal_page, size):
  opened, expect = portal_page
  page = at(opened, size)
  navigation.open_menu(page)
  if area(page, "platform").get_attribute("aria-expanded") == "false":
    area(page, "platform").click()
  own = panel(page)
  expect(own.locator(".menu-reef")).to_have_text(["Other Reefs", "Backup"])
  expect(own.locator("button:visible .label")).to_have_text(["Status", "Usage", "Tide", "Edge", "Databases"])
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
  expect(page.locator('#tabs [data-tab="authorization"] .count')).to_be_visible()
  expect(page.locator('#tabs [data-tab="authorization"] .count')).to_have_text("3")
  # Open, its entry says it, once.
  expect(area(page, "work").locator(".count:visible")).to_have_count(0)


def test_an_open_area_keeps_the_count_of_a_reef_that_shows_its_kinds(portal_page):
  opened, expect = portal_page
  page = at(opened, (1440, 900))
  # The Reef's screen reports it; its own row is not drawn, its kinds are, and they carry no count.
  page.evaluate("location.hash = '#/scm/mirrors'")
  page.locator("nereus-reef-screen").evaluate("(node) => node.dispatchEvent(new CustomEvent('nereus-count', { detail: { count: 2 } }))")
  expect(area(page, "source")).to_have_attribute("aria-expanded", "true")
  expect(area(page, "source").locator(".count")).to_have_text("2")
  expect(area(page, "source").locator(".count")).to_be_visible()


def test_an_area_the_browser_s_back_closes_gives_its_focus_to_its_own_row(portal_page):
  opened, expect = portal_page
  page = at(opened, (1440, 900))
  # Two screens with an address of their own, in two areas.
  page.locator('#tabs [data-tab="edge"]').click()
  expect(page).to_have_url(re.compile("#/edge$"))
  area(page, "source").click()
  mirrors = page.locator('#tabs [data-reef="scm"][data-kind="mirrors"]')
  mirrors.click()
  expect(page).to_have_url(re.compile("#/scm/mirrors$"))
  expect(mirrors).to_have_attribute("aria-current", "page")
  mirrors.focus()
  page.go_back()
  expect(area(page, "platform")).to_have_attribute("aria-expanded", "true")
  expect(area(page, "source")).to_be_focused()


def test_a_kind_whose_screen_is_slow_to_answer_keeps_the_mark_while_its_address_is_open(portal_page):
  opened, expect = portal_page
  page = at(opened, (1440, 900), clock=True)
  area(page, "source").click()
  connections, mirrors = (page.locator(f'#tabs [data-reef="scm"][data-kind="{kind}"]') for kind in ("connections", "mirrors"))
  connections.click()
  expect(connections).to_have_attribute("aria-current", "page")
  page.wait_for_timeout(300)
  # From here the screen says nothing of where it is: as one that is slow does.
  page.evaluate("() => window.addEventListener('nereus-heading', (event) => event.stopImmediatePropagation(), true)")
  mirrors.click()
  expect(page).to_have_url(re.compile("#/scm/mirrors$"))
  expect(mirrors).to_have_attribute("aria-current", "page")
  page.clock.fast_forward(4000)
  expect(mirrors).to_have_attribute("aria-current", "page")
  expect(connections).not_to_have_attribute("aria-current", "page")
  # Once the address is another one, the touch is let go when the time is out.
  panel(page).locator('[data-kind="mirrors"]').click()
  page.evaluate("() => history.replaceState(history.state, '', '#/scm/connections')")
  page.clock.fast_forward(4000)
  expect(connections).to_have_attribute("aria-current", "page")
  expect(mirrors).not_to_have_attribute("aria-current", "page")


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
