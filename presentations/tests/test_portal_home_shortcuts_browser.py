"""The forms of the Home's Shortcuts (#4905, home-shortcuts.js; the approved mockup docs/specs/portal-pattern/home-widgets.html) in a real
Chromium: the columns of each form at each width, what tells two places apart, the name shown over a tile, and the choice in Arrange.
"""
import importlib.machinery
import importlib.util
import pathlib
import re

import pytest

HERE = pathlib.Path(__file__).resolve().parent
loader = importlib.machinery.SourceFileLoader("portal_home_cards", str(HERE / "test_portal_home_cards_browser.py"))
cards = importlib.util.module_from_spec(importlib.util.spec_from_loader("portal_home_cards", loader))
loader.exec_module(cards)
arrange, home, navigation = cards.arrange, cards.home, cards.navigation
portal_page = home.portal_page
WINDOWS = {"360x680": (360, 680), "390x844": (390, 844), "768x1024": (768, 1024), "1280x800": (1280, 800)}
FORMS = ["details", "name", "icon"]
FORM_KEY = f"nereus.shortcuts-form.ana.{cards.ACME}"
PLACES = [
  *({"place": f"screen/{route}", "name": name} for route, name in (("environments", "Environments"), ("status", "Status"), ("settings", "Settings"), ("authorization/approvals", "Approvals"))),
  {"place": "project/prj-shop", "name": "shop"}, {"place": "project/prj-web", "name": "web"}, {"place": "environment/prod-eu", "name": "prod-eu"}, {"place": "environment/staging-eu", "name": "staging-eu"},
  {"place": "room/shop", "name": "shop"}, {"place": "room/platform", "name": "platform"}, {"place": "environment/load-test", "name": "load-test"},
]
LIST = "#home-shortcuts .home-tiles"
MENU = f"{cards.CARD} [data-act='more']"
TIP = "#home .home-tip"


@pytest.fixture(autouse=True)
def windows(monkeypatch):
  for name, size in WINDOWS.items():
    monkeypatch.setitem(home.SIZES, name, size)


def shortcuts(opened, size="390x844", form=None, **more):
  """The Home with its shortcuts in a form the person chose before; none, with None."""
  page = cards.opened_cards(opened, size=size, places=PLACES, **more)
  if form:
    page.evaluate("([key, form]) => localStorage.setItem(key, JSON.stringify(form))", [FORM_KEY, form])
    page.reload()
  page.locator(f"{LIST} .home-tile").nth(len(PLACES) - 1).wait_for()
  # The names come with the lists: nothing is measured before them.
  page.locator(f"{LIST} [data-gone]").wait_for()
  home.still(page)
  return page


def drawn(page):
  return page.locator(f"{LIST} .home-tile").evaluate_all("""(all) => all.map((tile) => {
    const box = tile.getBoundingClientRect(), name = tile.querySelector('b');
    return { left: Math.round(box.left), right: box.right, width: box.width, height: box.height, name: name.textContent, shown: name.getClientRects().length > 0,
      cut: name.scrollWidth > name.clientWidth + 1 || name.scrollHeight > name.clientHeight + 1,
      lines: Math.round(name.getBoundingClientRect().height / parseFloat(getComputedStyle(name).lineHeight)) };
  })""")


def columns(tiles):
  return len({tile["left"] for tile in tiles})


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("size", WINDOWS)
@pytest.mark.parametrize("form", FORMS)
def test_each_form_has_its_columns_and_cuts_no_name(portal_page, form, size, scheme):
  opened, expect = portal_page
  page = shortcuts(opened, size, form, scheme=scheme)
  expect(page.locator(LIST)).to_have_attribute("data-form", form)
  tiles = drawn(page)
  inside = page.locator(LIST).bounding_box()
  phone = WINDOWS[size][0] < 600
  if phone:
    assert columns(tiles) == {"details": 2, "name": 4, "icon": int((inside["width"] + 8) // 56)}[form], tiles
  else:
    assert columns(tiles) >= {"details": 2, "name": 5, "icon": 8}[form], tiles
  assert all(tile["width"] >= 44 and tile["height"] >= 44 for tile in tiles), tiles
  assert all(tile["right"] <= inside["x"] + inside["width"] + 1 for tile in tiles), tiles
  assert [tile["name"] for tile in tiles if tile["cut"]] == []
  # A name that is one word stays in one piece.
  assert [tile["name"] for tile in tiles if tile["shown"] and "-" not in tile["name"] and tile["lines"] > 1] == []
  assert all(tile["shown"] == (form != "icon") for tile in tiles)
  home.fits(page)
  page.locator("#home-shortcuts").scroll_into_view_if_needed()
  navigation.shot(page, f"shortcuts-{form}-{size}-{scheme}")


@pytest.mark.parametrize("size, form", [("360x680", "name"), ("390x844", "name"), ("768x1024", "details"), ("1280x800", "details")])
def test_with_none_chosen_a_phone_shows_icon_and_name_and_a_wider_window_details(portal_page, size, form):
  opened, expect = portal_page
  page = shortcuts(opened, size)
  expect(page.locator(LIST)).to_have_attribute("data-form", form)
  # The window changes under it, as a tablet that turns.
  width, height = WINDOWS["360x680" if form == "details" else "1280x800"]
  page.set_viewport_size({"width": width, "height": height})
  expect(page.locator(LIST)).to_have_attribute("data-form", "name" if form == "details" else "details")
  page.wait_for_function("(key) => localStorage.getItem(key) === null", arg=FORM_KEY, timeout=3000)


@pytest.mark.parametrize("size", ["360x680", "1280x800"])
def test_the_form_is_chosen_in_the_cards_menu_undone_and_kept(portal_page, size):
  opened, expect = portal_page
  page = shortcuts(opened, size)
  now = "Icon and name" if size == "360x680" else "Details"
  line = page.locator(f"{cards.CARD} > .nk-group-row .nk-group-line")
  page.locator("#home-arrange").click()
  expect(line).to_have_text(re.compile(rf"^Portal · \w+ · {now}$"))
  page.locator(MENU).click()
  menu = page.get_by_role("menu")
  expect(menu).to_contain_text("Show its places as")
  for name in ("Details", "Icon and name", "Icon alone"):
    expect(menu.get_by_role("menuitemradio", name=name)).to_have_attribute("aria-checked", str(name == now).lower())
    expect(menu.get_by_role("menuitemradio", name=name).locator("svg")).to_have_count(1)
  page.wait_for_function("() => { const all = [...document.querySelectorAll('[role=menuitemradio]')]; return all.length > 0 && all.every((each) => each.getBoundingClientRect().height >= 44); }", timeout=3000)
  navigation.shot(page, f"shortcuts-menu-{size}-light")
  menu.get_by_role("menuitemradio", name="Icon alone").click()
  expect(line).to_have_text(re.compile(r"Icon alone$"))
  expect(page.locator(MENU)).to_be_focused()
  expect(page.locator(arrange.said)).to_have_text("Shortcuts shown as icon alone.")
  page.get_by_role("button", name="Undo", exact=True).click()
  expect(line).to_have_text(re.compile(rf"{now}$"))
  page.wait_for_function("(key) => localStorage.getItem(key) === null", arg=FORM_KEY, timeout=3000)
  page.locator(MENU).click()
  menu.get_by_role("menuitemradio", name="Icon alone").click()
  page.get_by_role("button", name="Done", exact=True).click()
  expect(page.locator(LIST)).to_have_attribute("data-form", "icon")
  page.reload()
  expect(page.locator(LIST)).to_have_attribute("data-form", "icon")
  # The choice is the form's alone: the cards are still the Home's own.
  assert arrange.kept(page) == {}


def test_the_form_already_shown_is_kept_when_the_person_picks_it(portal_page):
  opened, expect = portal_page
  page = shortcuts(opened, "360x680")
  kept = lambda form: page.wait_for_function("([key, form]) => localStorage.getItem(key) === form", arg=[FORM_KEY, form], timeout=3000)

  def pick():
    page.locator(MENU).click()
    page.get_by_role("menu").get_by_role("menuitemradio", name="Icon and name").click()
    expect(page.get_by_role("menu")).to_have_count(0)

  page.locator("#home-arrange").click()
  pick()
  kept('"name"')
  # Picked again, it changes nothing: no row is drawn again, and one Undo takes the choice back.
  page.evaluate("(row) => { document.keptRow = document.querySelector(row); }", cards.CARD)
  pick()
  page.wait_for_function("(row) => document.keptRow === document.querySelector(row)", arg=cards.CARD, timeout=3000)
  page.get_by_role("button", name="Undo", exact=True).click()
  kept(None)
  pick()
  page.get_by_role("button", name="Done", exact=True).click()
  width, height = WINDOWS["1280x800"]
  page.set_viewport_size({"width": width, "height": height})
  expect(page.locator("#home-split")).to_have_attribute("data-width", re.compile("600"))
  expect(page.locator(LIST)).to_have_attribute("data-form", "name")
  page.reload()
  expect(page.locator(LIST)).to_have_attribute("data-form", "name")


def test_the_icon_alone_tells_two_of_a_kind_apart_and_keeps_the_mark_of_a_state(portal_page):
  opened, expect = portal_page
  page = shortcuts(opened, "360x680", "icon")
  tile = lambda place: page.locator(f'{LIST} [data-key="{place}"]')
  letters = [tile(f"project/{name}").locator(".home-tile-mark").inner_text() for name in ("prj-shop", "prj-web")]
  assert letters == ["SH", "WE"], letters
  # The Room of the same name as the Project.
  expect(tile("room/shop").locator(".home-tile-mark")).to_have_text("SO")
  expect(tile("environment/staging-eu").locator(".home-tile-dot")).to_be_visible()
  expect(page.locator(f"{LIST} .home-tile-dot")).to_have_count(1)
  expect(page.get_by_role("link", name="SE staging-eu, Environment, Failed", exact=True)).to_be_visible()
  expect(page.get_by_role("link", name="Status, Screen", exact=True)).to_be_visible()
  expect(page.get_by_role("img", name=re.compile(r"^load-test, Environment\. Deleted, or no longer yours to see\. Arrange removes it\.$"))).to_be_visible()


def test_a_name_shows_on_hover_and_on_focus_and_escape_takes_it_away(portal_page):
  opened, expect = portal_page
  page = shortcuts(opened, "1280x800", "icon")
  tip = page.locator(TIP)
  staging = page.locator(f'{LIST} [data-key="environment/staging-eu"]')
  staging.hover()
  expect(tip).to_have_text("staging-euEnvironment, Failed")
  box, over = tip.bounding_box(), staging.bounding_box()
  assert box["y"] + box["height"] <= over["y"], (box, over)
  navigation.shot(page, "shortcuts-tip-1280x800-light")
  page.mouse.move(2, 2)
  expect(tip).to_have_count(0)
  page.locator(f"{LIST} .home-tile").first.focus()
  page.keyboard.press("Tab")
  expect(tip).to_contain_text("Status")
  # A read that ends draws the tiles again, and the name stays over the one that has the focus.
  home.read_again(page)
  page.wait_for_timeout(300)
  expect(tip).to_contain_text("Status")
  page.keyboard.press("Escape")
  expect(tip).to_have_count(0)
  # The one that is gone opens nothing, and the keys reach why.
  page.locator(f"{LIST} [data-gone]").focus()
  expect(tip).to_contain_text("Arrange removes it.")


def test_a_long_press_shows_the_name_and_opens_nothing_and_a_tap_opens(portal_page):
  opened, expect = portal_page
  page = shortcuts(opened, "360x680", "icon", touch=True)
  client = page.context.new_cdp_session(page)
  touch = lambda kind, points: client.send("Input.dispatchTouchEvent", {"type": kind, "touchPoints": [{"x": x, "y": y} for x, y in points]})
  staging = page.locator(f'{LIST} [data-key="environment/staging-eu"]')
  staging.scroll_into_view_if_needed()
  at = arrange.middle(staging)
  touch("touchStart", [at])
  expect(page.locator(TIP)).to_have_text("staging-euEnvironment, Failed")
  box = page.locator(TIP).bounding_box()
  assert box["x"] >= 0 and box["x"] + box["width"] <= 360, box
  navigation.shot(page, "shortcuts-tip-360x680-light")
  touch("touchEnd", [])
  page.wait_for_timeout(300)
  expect(page).to_have_url(re.compile(r"#/home$"))
  expect(page.locator(TIP)).to_have_count(0)
  staging.tap()
  expect(page).to_have_url(re.compile(r"#/environments/staging-eu$"))


def test_a_long_press_on_one_that_is_gone_names_it_where_a_read_drew_it_again(portal_page):
  opened, expect = portal_page
  page = shortcuts(opened, "360x680", "icon", touch=True)
  client = page.context.new_cdp_session(page)
  touch = lambda kind, points: client.send("Input.dispatchTouchEvent", {"type": kind, "touchPoints": [{"x": x, "y": y} for x, y in points]})
  gone = page.locator(f"{LIST} [data-gone]")
  gone.scroll_into_view_if_needed()
  at = arrange.middle(gone)
  # The draw comes inside the press, whatever the machine's pace: on the touch itself, before the name's time.
  page.evaluate("""(list) => {
    const home = document.getElementById('home'), was = document.querySelector(list);
    home.addEventListener('pointerdown', () => { document.querySelector('#home .nk-refresh [data-act="refresh"]').click(); }, { once: true });
    new MutationObserver(() => { document.drawnAgain = document.querySelector(list) !== was; }).observe(home, { childList: true, subtree: true });
  }""", LIST)
  touch("touchStart", [at])
  expect(page.locator(TIP)).to_contain_text("Arrange removes it.")
  page.wait_for_function("() => document.drawnAgain === true", timeout=3000)
  page.wait_for_function("""([tip, tile]) => {
    const name = document.querySelector(tip).getBoundingClientRect(), box = document.querySelector(tile).getBoundingClientRect();
    return Math.abs(name.bottom + 6 - box.top) <= 1 && name.left < box.right && name.right > box.left;
  }""", arg=[TIP, f"{LIST} [data-gone]"], timeout=3000)
  touch("touchEnd", [])
  expect(page.locator(TIP)).to_have_count(0)


def test_a_finger_that_scrolls_shows_no_name(portal_page):
  opened, expect = portal_page
  page = shortcuts(opened, "360x680", "details", touch=True)
  client = page.context.new_cdp_session(page)
  touch = lambda kind, points: client.send("Input.dispatchTouchEvent", {"type": kind, "touchPoints": [{"x": x, "y": y} for x, y in points]})
  tile = page.locator(f"{LIST} .home-tile").nth(4)
  tile.scroll_into_view_if_needed()
  x, y = arrange.middle(tile)
  touch("touchStart", [(x, y)])
  for step in range(1, 5):
    touch("touchMove", [(x, y - 12 * step)])
  page.wait_for_timeout(700)
  expect(page.locator(TIP)).to_have_count(0)
  touch("touchEnd", [])
  expect(page).to_have_url(re.compile(r"#/home$"))


def test_the_forms_speak_portuguese(portal_page):
  opened, expect = portal_page
  page = shortcuts(opened, "360x680", "details", locale="pt-BR")
  assert [tile["name"] for tile in drawn(page) if tile["cut"]] == []
  page.locator("#home-arrange").click()
  page.locator(MENU).click()
  expect(page.get_by_role("menu")).to_contain_text("Mostrar os lugares como")
  page.get_by_role("menuitemradio", name="Só o ícone").click()
  expect(page.locator(arrange.said)).to_have_text("Atalhos mostrados como só o ícone.")
