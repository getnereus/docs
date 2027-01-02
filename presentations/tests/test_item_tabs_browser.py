"""An opened item in tabs joined to their panel (#4867, static/item-tabs.js, nds/patterns/item-tabs, the mockup
docs/specs/portal-pattern/item-screen.html) in the real portal, with a Room: the header that stays, the tabs by a press, the keys and a
finger, their address, Overview's rows, refresh and Commands at the top right, in a Room's three states and both themes. What a Room's
tabs hold is test_item_tabs_room_browser.py's, and a Queue's test_item_tabs_queue_browser.py's. NEREUS_SHOTS=<folder> keeps a picture of
each step. Skips when there is no browser."""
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


room = load("item_tabs_room_browser", HERE / "test_item_tabs_room_browser.py")
journeys = load("journeys_browser", HERE / "test_journeys_browser.py")
rooms, baseline, lists, lists_page = room.rooms, room.baseline, room.lists, room.lists_page
opened_room, SCREEN_AT, SAID = room.opened_room, room.SCREEN_AT, room.SAID
SMALL, PHONE, TABLET, DESKTOP = (360, 680), (390, 844), (768, 1024), (1280, 800)
SIZES = [SMALL, PHONE, TABLET, DESKTOP]
TABS = ["Overview", "Messages", "Peers", "Details"]
ROW = f"{SCREEN_AT} .nk-itab-list"
PANELS = f"{SCREEN_AT} .nk-itab-panels"
TOP = "#app-item"
# What a person can press and a finger must hit, but the arrows of a mouse; a link inside a sentence is as tall as its line.
SMALLER = """(root) => [...document.querySelectorAll(`${root} :is(.nk-itab-head, .nk-itab-row, .nk-itab-panel:not([inert])) :is(button, a), #app-item button, #app-back, .nk-commands button`)]
  .filter((node) => node.getClientRects().length && !node.closest(".nk-messages")).map((node) => [node.className, node.getBoundingClientRect()])
  .filter(([, box]) => box.height < 43.5 || box.width < 43.5).map(([name, box]) => `${name} ${box.width}x${box.height}`)"""
MESSAGES = 'nereus-reef-screen:not([hidden]) [data-panel="messages"]'
# What an ellipsis cuts is inside the box that cuts it.
OUTSIDE = """(root) => [...document.querySelectorAll(`${root} .nk-itab-head *, ${root} .nk-itab-panel:not([inert]) *, #app-item *, .nk-commands *`)]
  .filter((node) => node.getClientRects().length && node.getBoundingClientRect().right > innerWidth + 0.5)
  .filter((node) => { for (let up = node.parentElement; up && !up.matches(".nk-itab-panel"); up = up.parentElement) if (getComputedStyle(up).overflowX !== "visible" && up.getBoundingClientRect().right <= innerWidth + 0.5) return false; return true; })
  .map((node) => node.className || node.tagName)"""
MANY = [room.said(at, f"ana/{'doto' if at % 2 else 'halia'}", "note", f"Line {at}: the docs build is free again, and what it wrote stays where it was.") for at in range(1, 11)]


def tab(page, name):
  return page.locator(ROW).get_by_role("tab", name=re.compile(rf"^{name}"))


def panel(page, name):
  return page.locator(f'{PANELS} > [data-panel="{name}"]')


def at_rest(page, expect, name):
  """The tab is the chosen one, its panel the one in sight, and it alone is in the way of the keys."""
  expect(tab(page, name.capitalize())).to_have_attribute("aria-selected", "true")
  expect(page.locator(f"{PANELS} > :not([inert])")).to_have_attribute("data-panel", name)
  page.wait_for_function("""([at, name]) => { const box = document.querySelector(at); const own = box.querySelector(`[data-panel="${name}"]`);
    return Math.abs(own.getBoundingClientRect().left - box.getBoundingClientRect().left - box.clientLeft) < 1; }""", arg=["nereus-reef-screen:not([hidden]) .nk-itab-panels", name])


def becomes(page, script, expected, arg=None):
  """What the page answers to the script is this, at once or within five seconds; what it was instead is in the failure. Asked again from
  here: wait_for_function takes the promise of an async script for a yes, whatever it resolves to."""
  for _ in range(100):
    found = page.evaluate(script, arg)
    if found == expected:
      return
    page.wait_for_timeout(50)
  raise AssertionError(f"{found}, not {expected}")


def sound(page):
  root = "nereus-reef-screen:not([hidden])"
  becomes(page, "() => document.documentElement.scrollWidth <= innerWidth", True)
  becomes(page, OUTSIDE, [], root)
  becomes(page, SMALLER, [], root)


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("name, word", [("ops", "Ready"), ("payments", "Opening"), ("research", "Failed")])
def test_a_room_opens_in_tabs_under_a_header_that_stays(lists_page, size, scheme, name, word):
  page, expect, _, _ = opened_room(lists_page, name, size, scheme=scheme, touch=True)
  head = page.locator(f"{SCREEN_AT} .nk-itab-head")
  expect(head.get_by_role("heading", level=1)).to_have_text(name)
  expect(head.locator(".nk-state-chip")).to_have_text(word)
  expect(head.get_by_role("button", name="Edit")).to_be_visible()
  expect(page.locator(f"{ROW} [role=tab] > span:first-child")).to_have_text(TABS)
  # The way back says the kind, and the name is said once.
  expect(page.locator("#app-back")).to_contain_text("Rooms")
  expect(page.get_by_role("heading", level=1)).to_have_count(1)
  expect(page.locator("#app-title")).to_be_hidden()
  expect(page.locator("#app-titles .app-sep")).to_be_hidden()
  # The kinds of the Reef are the list's tabs: an item has one row, its own.
  expect(page.locator("#reef-tabs")).to_be_hidden()
  for button in ("Refresh", "Commands"):
    expect(page.locator(TOP).get_by_role("button", name=button, exact=True)).to_be_visible()
  expect(page.locator(f"{SCREEN_AT} .nk-pane-item > .nk-refresh")).to_be_hidden()
  # The time of the last read, once: beside the icons on a phone, in the status line on a desktop.
  expect(page.locator(f"{TOP} .app-item-at")).to_be_visible(visible=size[0] < 840)
  expect(page.locator("#shell-updated")).to_be_visible(visible=size[0] >= 840)
  for each in TABS:
    tab(page, each).click()
    at_rest(page, expect, each.lower())
    sound(page)
    rooms.deletes.shot(page, f"{name}-{each.lower()}-{scheme}", size)
  box = head.bounding_box()
  panel(page, "details").evaluate("(node) => { node.scrollTop = node.scrollHeight; }")
  becomes(page, "(at) => { const { x, y, width, height } = document.querySelector(at).getBoundingClientRect(); return [x, y, width, height]; }",
          [box[each] for each in ("x", "y", "width", "height")], "nereus-reef-screen:not([hidden]) .nk-itab-head")


@pytest.mark.parametrize("size", [SMALL, DESKTOP])
def test_what_keeps_a_room_from_ready_is_on_overview_with_a_way_to_details(lists_page, size):
  page, expect, _, _ = opened_room(lists_page, "research", size, touch=True)
  notice = panel(page, "overview").locator(".nk-itab-notice")
  expect(notice).to_contain_text("Agents may not be able to talk in it: what was asked of it could not be done.")
  expect(notice).to_contain_text(rooms.FAILS)
  expect(tab(page, "Details")).to_have_accessible_name(re.compile("needs you"))
  notice.get_by_role("button", name="See Details").click()
  at_rest(page, expect, "details")
  expect(tab(page, "Details")).to_be_focused()
  expect(panel(page, "details").locator(".nk-itab-notice")).to_contain_text(rooms.FAILS)


@pytest.mark.parametrize("size", [PHONE, DESKTOP])
def test_overview_has_a_row_for_each_other_tab_which_opens_it(lists_page, size):
  page, expect, _, _ = opened_room(lists_page, size=size, touch=True)
  rows = panel(page, "overview").locator(".nk-itab-hub-row")
  expect(rows.locator(".nk-itab-hub-name > span:first-child")).to_have_text(TABS[1:])
  expect(rows.nth(0)).to_contain_text(re.compile(r"Last at .*25.*, from halia"))
  expect(rows.nth(1)).to_contain_text("2 agents here now")
  expect(tab(page, "Peers").locator(".nk-itab-count")).to_have_text("2")
  rows.nth(1).click()
  at_rest(page, expect, "peers")
  expect(tab(page, "Peers")).to_be_focused()


def test_the_arrows_change_the_tab_and_stop_at_the_ends(lists_page):
  page, expect, _, _ = opened_room(lists_page, size=DESKTOP)
  tab(page, "Overview").focus()
  for key, name in [("ArrowLeft", "overview"), ("ArrowRight", "messages"), ("ArrowRight", "peers"), ("End", "details"), ("ArrowRight", "details"), ("Home", "overview")]:
    page.keyboard.press(key)
    at_rest(page, expect, name)
    expect(tab(page, name.capitalize())).to_be_focused()
  # One Tab leaves the row for the open panel, and nothing of the others is on the way.
  page.keyboard.press("Tab")
  expect(panel(page, "overview")).to_be_focused()
  page.keyboard.press("Tab")
  expect(panel(page, "overview").locator(".nk-itab-hub-row").first).to_be_focused()


def test_a_tab_has_its_address_and_back_leaves_the_item(lists_page):
  page, expect, _, _ = opened_room(lists_page, size=DESKTOP)
  page.evaluate("() => { location.hash = '#/rooms/rooms'; }")
  page.locator(f'{SCREEN_AT} a[data-id="ops"]').click()
  expect(page).to_have_url(re.compile("#/rooms/rooms/ops$"))
  tab(page, "Messages").click()
  tab(page, "Peers").click()
  expect(page).to_have_url(re.compile(r"#/rooms/rooms/ops\?tab=peers$"))
  tab(page, "Overview").click()
  expect(page).to_have_url(re.compile("#/rooms/rooms/ops$"))
  tab(page, "Peers").click()
  page.go_back()
  expect(page).to_have_url(re.compile("#/rooms/rooms$"))
  expect(page.locator(f"{SCREEN_AT} .nk-pane-item")).to_be_hidden()
  page.go_forward()
  at_rest(page, expect, "peers")
  page.locator("#app-back").click()
  expect(page).to_have_url(re.compile("#/rooms/rooms$"))
  # A link opens it, another Room starts at its first tab, and one that names no tab it has does too.
  page.evaluate("() => { location.hash = '#/rooms/rooms/ops?tab=details'; }")
  at_rest(page, expect, "details")
  page.reload()
  at_rest(page, expect, "details")
  page.evaluate("() => { location.hash = '#/rooms/rooms/new'; }")
  at_rest(page, expect, "overview")
  # The address is put right, so no later read takes the person to a tab that came back.
  page.evaluate("() => { location.hash = '#/rooms/rooms/ops?tab=nothing'; }")
  at_rest(page, expect, "overview")
  expect(page).to_have_url(re.compile("#/rooms/rooms/ops$"))
  # Typed by hand, with a slash or with no Room.
  page.evaluate("() => { location.hash = '#/rooms/rooms/ops/?tab=peers'; }")
  at_rest(page, expect, "peers")
  page.evaluate("() => { location.hash = '#/rooms/rooms?tab=peers'; }")
  expect(page.locator(f"{SCREEN_AT} .nk-pane-item")).to_be_hidden()


@pytest.mark.parametrize("size", [SMALL, PHONE])
def test_a_swipe_that_ends_while_the_panels_are_placed_changes_the_tab(lists_page, size):
  """A pane that changes its width places its panels again: where a swipe left them within that time is the tab all the same."""
  page, expect, _, _ = opened_room(lists_page, size=size, messages=MANY, touch=True)
  at_rest(page, expect, "overview")
  page.locator(PANELS).evaluate("""(box) => { box.style.width = `${box.clientWidth - 10}px`;
    return new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(() => {
      box.scrollTo({ left: box.clientWidth, behavior: "instant" }); done(); }))); }""")
  at_rest(page, expect, "messages")


@pytest.mark.parametrize("size", [SMALL, PHONE])
def test_a_swipe_of_the_panel_changes_the_tab_and_no_other_scroll_does(lists_page, size):
  page, expect, _, _ = opened_room(lists_page, size=size, messages=MANY, touch=True)
  drag = journeys.finger(page)
  box = page.locator(PANELS)
  drag(box, -220, 0)
  at_rest(page, expect, "messages")
  expect(page).to_have_url(re.compile(r"\?tab=messages$"))
  # Down a long list, a little askew: the list goes, the tab stays.
  becomes(page, "(at) => { const node = document.querySelector(at); return node.scrollHeight > node.clientHeight + 40; }", True, MESSAGES)
  drag(box, -30, -240)
  page.wait_for_function("(at) => document.querySelector(at).scrollTop > 40", arg='nereus-reef-screen:not([hidden]) [data-panel="messages"]')
  at_rest(page, expect, "messages")
  # A finger on the tabs moves their row at most.
  drag(page.locator(ROW), -120, 0)
  page.wait_for_timeout(400)
  at_rest(page, expect, "messages")
  drag(box, 220, 0)
  at_rest(page, expect, "overview")
  # There is none before the first: it stays, and the page does not go back.
  drag(box, 220, 0)
  page.wait_for_timeout(400)
  at_rest(page, expect, "overview")
  expect(page).to_have_url(re.compile("#/rooms/rooms/ops$"))


def test_a_read_leaves_the_tab_its_scroll_and_the_focus(lists_page):
  page, expect, stand, told = opened_room(lists_page, size=PHONE, messages=MANY, touch=True)
  tab(page, "Messages").click()
  at_rest(page, expect, "messages")
  panel(page, "messages").evaluate("(node) => { node.scrollTop = 120; }")
  asked = len(told.asked)
  refresh = page.locator(TOP).get_by_role("button", name="Refresh", exact=True)
  refresh.click()
  room.until(page, lambda: len(told.asked) > asked)
  at_rest(page, expect, "messages")
  expect(refresh).to_be_focused()
  becomes(page, "(at) => document.querySelector(at).scrollTop", 120, MESSAGES)
  # Turned or widened, the same tab is in sight.
  page.set_viewport_size({"width": 1280, "height": 800})
  at_rest(page, expect, "messages")
  page.set_viewport_size({"width": 360, "height": 680})
  at_rest(page, expect, "messages")


@pytest.mark.parametrize("size", [PHONE, DESKTOP])
def test_refresh_says_it_reads_and_a_read_that_failed_says_so(lists_page, size):
  page, expect, stand, _ = opened_room(lists_page, size=size, touch=True)
  held = []
  page.route("**/v1/rooms/rooms", lambda route: held.append(route))
  button = page.locator(f"{TOP} [data-act=refresh]")
  button.click()
  expect(button).to_have_attribute("aria-busy", "true")
  expect(button).to_have_accessible_name("Refreshing")
  room.until(page, lambda: held)
  held.pop().fulfill(status=503, json={"error": {"code": "Broken", "message": "machine words"}})
  line = page.locator(f"{SCREEN_AT} .nk-pane-item > .nk-refresh")
  expect(line).to_contain_text("Could not update")
  expect(button).to_have_accessible_name("Refresh")
  page.unroute("**/v1/rooms/rooms")
  line.get_by_role("button", name="Retry").click()
  expect(line).to_be_hidden()


# Where the dialog stands, and whether a command scrolls sideways.
PLACED = """(box) => { const at = box.getBoundingClientRect();
  return { left: at.left, right: innerWidth - at.right, top: at.top, bottom: innerHeight - at.bottom, width: at.width, focus: box.contains(box.getRootNode().activeElement),
    wide: [...box.querySelectorAll("pre")].filter((pre) => pre.scrollWidth > pre.clientWidth).length }; }"""


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("size", [TABLET, DESKTOP, (1920, 1080)])
def test_the_commands_are_a_large_dialog_in_the_middle_which_names_the_item(lists_page, size, scheme):
  page, expect, _, _ = opened_room(lists_page, size=size, scheme=scheme)
  button = page.locator(TOP).get_by_role("button", name="Commands")
  button.click()
  box = page.get_by_role("dialog", name="Commands")
  expect(box.locator(".nk-form-dialog-head")).to_contain_text("ops")
  box.evaluate("(node) => Promise.all(node.getAnimations().map((each) => each.finished))")
  at = box.evaluate(PLACED)
  assert abs(at["left"] - at["right"]) <= 1 and abs(at["top"] - at["bottom"]) <= 1, at
  assert abs(at["width"] - min(1040, size[0] - 64)) <= 1, at
  assert at["focus"], at
  # Close is at the left of the header, before the title.
  becomes(page, """() => { const box = document.querySelector(".nk-commands");
    return box.querySelector("[data-act=close]").getBoundingClientRect().right <= box.querySelector("h2").getBoundingClientRect().left; }""", True)
  if size[0] >= 1280:
    assert at["wide"] == 0, at
  page.mouse.move(8, size[1] / 2)
  page.mouse.wheel(0, 600)
  becomes(page, "() => [scrollX, scrollY, document.documentElement.scrollHeight - innerHeight]", [0, 0, 0])
  page.keyboard.press("Escape")
  expect(box).to_have_count(0)
  expect(button).to_be_focused()


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("size", SIZES)
def test_the_commands_open_from_the_top_right_an_option_a_line(lists_page, size, scheme):
  page, expect, _, _ = opened_room(lists_page, size=size, scheme=scheme, touch=True)
  page.context.grant_permissions(["clipboard-read", "clipboard-write"])
  button = page.locator(TOP).get_by_role("button", name="Commands")
  button.click()
  box = page.get_by_role("dialog", name="Commands")
  expect(box.get_by_role("heading", level=3)).to_have_text(["Join it from a session", "See it in your terminal", "See who is here now"])
  expect(box.locator("pre")).to_have_text([
    "# An agent of yours joins the room\n$ nereus rooms join ops", "# The room, as YAML\n$ nereus rooms get ops \\\n    --output yaml",
    "# The peers, the rooms of each and its phase\n$ nereus rooms peer list"], use_inner_text=True)
  sound(page)
  rooms.deletes.shot(page, f"commands-{scheme}", size)
  copy = box.get_by_role("button", name="Copy: See it in your terminal")
  copy.click()
  expect(copy).to_contain_text("Copied")
  becomes(page, "() => navigator.clipboard.readText()", "nereus rooms get ops \\\n    --output yaml")
  # With no clipboard, and by hand, the comment stays out of what is selected.
  page.evaluate("() => Object.defineProperty(navigator, 'clipboard', { configurable: true, value: undefined })")
  box.get_by_role("button", name="Copy: Join it from a session").click()
  becomes(page, "() => getSelection().toString().trim()", "nereus rooms join ops")
  page.evaluate("() => getSelection().selectAllChildren(document.querySelector('.nk-commands pre'))")
  becomes(page, "() => getSelection().toString().trim()", "nereus rooms join ops")
  page.keyboard.press("Escape")
  expect(box).to_have_count(0)
  expect(button).to_be_focused()


@pytest.mark.parametrize("size", [PHONE, DESKTOP])
def test_the_more_menu_has_the_yaml_and_then_delete(lists_page, size):
  page, expect, _, _ = opened_room(lists_page, size=size, touch=True)
  more = page.locator(f"{SCREEN_AT} .nk-itab-head").get_by_role("button", name="More actions")
  more.click()
  expect(page.get_by_role("menuitem")).to_have_text(["Show YAML", "Delete"])
  page.get_by_role("menuitem", name="Show YAML").click()
  expect(page.get_by_role("dialog", name="ops as code")).to_be_visible()
  page.keyboard.press("Escape")
  expect(more).to_be_focused()


def test_the_tabs_in_portuguese(lists_page):
  page, expect, _, _ = opened_room(lists_page, size=SMALL, lang="pt-BR", touch=True)
  expect(page.locator(f"{ROW} [role=tab] > span:first-child")).to_have_text(["Visão geral", "Mensagens", "Peers", "Detalhes"])
  sound(page)
