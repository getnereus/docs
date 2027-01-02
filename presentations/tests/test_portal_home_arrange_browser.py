"""The person arranges their Home (#4852, home.js and card-groups.js; the approved mockup docs/specs/portal-pattern/home.html), in
the real portal on a stand-in API: a card and a group moved by a drag, by a finger and by the keys, a drag taken back, the menus,
a title, Undo, Reset layout, a reload, another Organization's arrangement, reduced motion, and the ways out of the mode. The
pictures of the mode are here too (NEREUS_UPDATE_BASELINES=1 writes them again, docs/agent/decks.md). Skips when there is no browser."""
import importlib.machinery
import importlib.util
import json
import pathlib
import re

import pytest

HERE = pathlib.Path(__file__).resolve().parent
loader = importlib.machinery.SourceFileLoader("portal_home", str(HERE / "test_portal_home_browser.py"))
home = importlib.util.module_from_spec(importlib.util.spec_from_loader("portal_home", loader))
loader.exec_module(home)
navigation, baseline = home.navigation, home.baseline
portal_page, still_page = home.portal_page, home.still_page

PERSON = {**navigation.ANA, "user": "ana"}
NAMES = {"Attention": "portal/attention", "Approvals": "authorization/approvals", "Your requests": "authorization/requests", "Not ready": "core/not-ready"}


def arranging(opened, size="desktop", state=home.BUSY, **more):
  page = home.opened_home(opened, state, size, **{"person": PERSON, **more})
  page.locator("#home-arrange").click()
  page.locator(".nk-groups").wait_for()
  return page


def shape(page):
  """The groups as drawn in the mode: each its title, then its cards."""
  return page.locator(".nk-groups").evaluate("""(all) => [...all.children].map((group) => [group.querySelector('input').value,
    ...[...group.querySelectorAll('.nk-group-words b')].map((each) => each.textContent)])""")


def drawn(page):
  """The groups as the Home draws them: each its title, then its cards."""
  return page.locator("#home .home-groups").evaluate("""(all) => [...all.children].map((group) => [(group.querySelector('h2') || {}).textContent || '',
    ...[...group.querySelectorAll(':scope > .home-cards > section')].map((each) => each.matches('.home-attention') ? 'Attention' : each.querySelector('.nk-card-name').textContent)])""")


def kept(page):
  """What the browser holds of the arrangement, by its key."""
  found = page.evaluate("Object.fromEntries(Object.entries(localStorage).filter(([key]) => key.startsWith('nereus.home.')))")
  return {key: json.loads(value) for key, value in found.items()}


def handle(page, name):
  """The handle of a card, by its name, or of a group, by its place."""
  item = f"w:{NAMES[name]}" if name in NAMES else None
  return page.locator(f'[data-act="handle"][data-of="{item}"]') if item else page.locator(".nk-group").nth(name).locator("[data-act=handle]").first


def middle(locator):
  # Where it rests, never in the middle of a slide.
  locator.page.wait_for_function("() => [...document.querySelectorAll('.nk-groups [data-item]')].every((each) => !each.getAnimations().length)")
  box = locator.bounding_box()
  return box["x"] + box["width"] / 2, box["y"] + box["height"] / 2


def drag(page, start, to, drop=True):
  page.mouse.move(*start)
  page.mouse.down()
  page.mouse.move(start[0] + 8, start[1] + 8)
  page.locator(".nk-group-ghost").wait_for()
  page.mouse.move(*to, steps=8)
  if drop:
    page.mouse.up()
    settled(page)


def settled(page):
  page.locator(".nk-group-ghost").wait_for(state="detached")


def pick(page, name, entry):
  """An entry of the menu of a card, by its name, or of a group, by its place."""
  row = page.locator(f'.nk-group-card[data-item="w:{NAMES[name]}"]') if name in NAMES else page.locator(".nk-group").nth(name)
  row.locator("[data-act=more]").first.click()
  page.locator(".nk-menu").get_by_text(entry, exact=True).click()


def added(page, name):
  """A card added in the gallery, which Done closes."""
  gallery = page.locator("dialog.home-gallery")
  gallery.get_by_role("button", name=re.compile(f"^Add {name}, ")).click()
  gallery.get_by_role("button", name="Done", exact=True).click()
  gallery.wait_for(state="detached")


def two_groups(page):
  """A second group with Not ready in it, under the first."""
  pick(page, "Not ready", "Move to a new group")
  page.wait_for_function("() => document.querySelectorAll('.nk-group').length === 2")


said = ".home-arrange + .nk-card-said"
FIRST = ["Needs you", "Attention", "Approvals", "Your requests", "Not ready"]


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("size", home.SIZES)
def test_arrange_shows_the_groups_and_their_cards_and_done_returns(portal_page, size, scheme):
  opened, expect = portal_page
  page = arranging(opened, size, scheme=scheme)
  expect(page.locator("#app-title")).to_have_text("Arrange")
  expect(page.locator("#home-arrange")).to_be_hidden()
  assert shape(page) == [FIRST]
  expect(page.locator('.nk-arrange-bar [data-act="done"]')).to_be_focused()
  expect(page.locator('.nk-arrange-bar [data-act="undo"]')).to_be_disabled()
  # Every card is placed but Shortcuts, which the Home ships once there is one (#4854).
  expect(page.locator('.nk-arrange-bar [data-act="add"]')).to_be_enabled()
  home.fits(page)
  navigation.shot(page, f"home-arrange-{home.SIZES[size][0]}-{scheme}")
  page.get_by_role("button", name="Done", exact=True).click()
  expect(page.locator("#app-title")).to_have_text("Home")
  expect(page.locator("#home-arrange")).to_be_focused()
  assert drawn(page) == [FIRST]
  assert kept(page) == {}, "nothing was changed, so the person has no arrangement of their own"


def test_the_keys_move_a_card_across_groups_and_change_its_size(portal_page):
  opened, expect = portal_page
  page = arranging(opened)
  two_groups(page)
  assert shape(page) == [FIRST[:-1], ["", "Not ready"]]
  handle(page, "Your requests").focus()
  page.keyboard.press("ArrowDown")
  assert shape(page) == [FIRST[:-2], ["", "Your requests", "Not ready"]]
  expect(handle(page, "Your requests")).to_be_focused()
  expect(page.locator(said)).to_have_text("Your requests moved to 1 of 2 in group 2.")
  page.keyboard.press("ArrowRight")
  assert shape(page)[1] == ["", "Not ready", "Your requests"]
  page.keyboard.press("+")
  expect(page.locator('.nk-group-card[data-item="w:authorization/requests"]')).to_have_attribute("data-span", "L")
  page.keyboard.press("+")
  expect(page.locator(said)).to_have_text("Your requests has no larger size.")
  page.keyboard.press("ArrowDown")
  expect(page.locator(said)).to_have_text("Your requests is already last.")
  page.keyboard.press("-")
  expect(page.locator('.nk-group-card[data-item="w:authorization/requests"]')).to_have_attribute("data-span", "M")
  page.keyboard.press("Escape")
  expect(page.locator("#app-title")).to_have_text("Home")
  assert drawn(page) == [["Needs you", "Attention", "Approvals"], ["3 need you", "Not ready", "Your requests"]]


def test_a_group_moves_by_its_handle_and_its_width_follows_the_keys(portal_page):
  opened, expect = portal_page
  page = arranging(opened)
  two_groups(page)
  handle(page, 1).focus()
  page.keyboard.press("-")
  expect(page.locator(".nk-group").nth(1)).to_have_attribute("data-span", "two-thirds")
  page.keyboard.press("-")
  page.keyboard.press("ArrowUp")
  assert shape(page) == [["", "Not ready"], FIRST[:-1]]
  expect(handle(page, 0)).to_be_focused()
  page.keyboard.press("Delete")
  assert len(shape(page)) == 2, "Delete takes off a card, never a group with its cards"
  pick(page, 1, "Two thirds")
  page.keyboard.press("Escape")
  tops = page.locator(".home-group").evaluate_all("(all) => all.map((each) => [each.dataset.span, Math.round(each.getBoundingClientRect().top)])")
  assert [span for span, _ in tops] == ["one-third", "two-thirds"] and tops[0][1] == tops[1][1], tops


def test_a_drag_moves_a_card_in_its_group_and_to_another(portal_page):
  opened, expect = portal_page
  page = arranging(opened)
  two_groups(page)
  drag(page, middle(handle(page, "Your requests")), middle(page.locator('.nk-group-card[data-item="w:authorization/approvals"] .nk-group-words')))
  assert shape(page)[0] == ["Needs you", "Attention", "Your requests", "Approvals"]
  expect(handle(page, "Your requests")).to_be_focused()
  drag(page, middle(handle(page, "Approvals")), middle(page.locator(".nk-group").nth(1).locator("input")))
  assert shape(page) == [["Needs you", "Attention", "Your requests"], ["", "Not ready", "Approvals"]]
  expect(page.locator(said)).to_have_text("Approvals moved to 2 of 2 in group 2.")
  expect(page.locator("[data-gap], html[data-card-drag]")).to_have_count(0)


def test_a_drag_moves_a_group_whole(portal_page):
  opened, expect = portal_page
  page = arranging(opened)
  two_groups(page)
  drag(page, middle(handle(page, 1)), middle(handle(page, 0)))
  assert shape(page) == [["", "Not ready"], FIRST[:-1]]
  expect(page.locator(said)).to_have_text("Group 1 moved to 1 of 2.")


@pytest.mark.parametrize("how", ["escape", "outside"])
def test_a_drag_taken_back_changes_nothing(portal_page, how):
  opened, expect = portal_page
  page = arranging(opened)
  to = middle(page.locator('.nk-group-card[data-item="w:authorization/approvals"]'))
  drag(page, middle(handle(page, "Not ready")), to if how == "escape" else (100, 700), drop=False)
  if how == "escape":
    page.keyboard.press("Escape")
  page.mouse.up()
  settled(page)
  assert shape(page) == [FIRST]
  expect(page.locator(said)).to_have_text("Not moved. Not ready is back in its place.")
  expect(page.locator('.nk-arrange-bar [data-act="undo"]')).to_be_disabled()
  expect(page.locator("#app-title")).to_have_text("Arrange")
  assert kept(page) == {}


def test_a_finger_drags_a_card_to_another_group(portal_page):
  """Touches sent through the browser's own protocol: the page neither scrolls nor loses the finger when the card changes group."""
  opened, expect = portal_page
  page = arranging(opened, "phone", touch=True)
  two_groups(page)
  client = page.context.new_cdp_session(page)
  touch = lambda kind, points: client.send("Input.dispatchTouchEvent", {"type": kind, "touchPoints": [{"x": x, "y": y} for x, y in points]})
  (x, y), (to_x, to_y) = middle(handle(page, "Approvals")), middle(page.locator('.nk-group-card[data-item="w:core/not-ready"]'))
  touch("touchStart", [(x, y)])
  for at in range(1, 11):
    touch("touchMove", [(x + (to_x - x) * at / 10, y + (to_y - y) * at / 10)])
    page.locator(".nk-group-ghost").wait_for(timeout=2000)
  touch("touchEnd", [])
  settled(page)
  groups = shape(page)
  assert groups[0] == ["Needs you", "Attention", "Your requests"] and sorted(groups[1]) == ["", "Approvals", "Not ready"], groups


def test_a_card_taken_off_comes_back_by_undo_and_by_add_and_attention_still_leads_to_its_screen(portal_page):
  opened, expect = portal_page
  page = arranging(opened)
  handle(page, "Not ready").focus()
  page.keyboard.press("Delete")
  assert shape(page) == [FIRST[:-1]]
  expect(handle(page, "Your requests")).to_be_focused()
  page.keyboard.press("Control+z")
  assert shape(page) == [FIRST]
  pick(page, "Not ready", "Remove")
  assert shape(page) == [FIRST[:-1]]
  page.get_by_role("button", name="Done", exact=True).click()
  expect(page.locator("#home-notready")).to_have_count(0)
  expect(page.locator(".home-said")).to_have_text("5 need your attention")
  expect(page.locator("a.home-part")).to_have_text("2 not ready")
  expect(page.locator("a.home-part")).to_have_attribute("href", "#/status")
  page.locator("#home-arrange").click()
  page.get_by_role("button", name="Add widget").click()
  added(page, "Not ready")
  assert shape(page) == [FIRST]


def test_with_every_card_off_the_home_says_how_to_bring_one_back(portal_page):
  opened, expect = portal_page
  page = arranging(opened)
  for name in NAMES:
    pick(page, name, "Remove")
  expect(page.locator(".nk-group-hint")).to_be_visible()
  page.get_by_role("button", name="Done", exact=True).click()
  expect(page.locator(".home-empty")).to_have_text("Your Home has no card. Arrange adds one.")


def test_a_title_is_written_in_place_and_is_one_step_of_undo(portal_page):
  opened, expect = portal_page
  page = arranging(opened)
  title = page.locator(".nk-group-name")
  title.fill("  My morning ")
  title.press("Enter")
  expect(handle(page, 0)).to_be_focused()
  expect(title).to_have_value("My morning")
  expect(page.locator("#app-title")).to_have_text("Arrange")
  page.keyboard.press("Control+z")
  expect(title).to_have_value("Needs you")
  # A title still being written when the mode ends is kept.
  title.fill("Mine")
  page.go_back()
  expect(page.locator("#app-title")).to_have_text("Home")
  expect(page.locator(".home-group-title")).to_have_text("Mine")
  page.locator("#home-arrange").click()
  title.fill("")
  page.get_by_role("button", name="Done", exact=True).click()
  expect(page.locator(".home-group-title")).to_be_hidden()
  expect(page.locator(".home-group")).to_have_attribute("aria-label", "Group 1")


def test_groups_are_made_merged_and_reset_and_undo_walks_back(portal_page):
  opened, expect = portal_page
  page = arranging(opened)
  page.get_by_role("button", name="New group").click()
  expect(page.locator(".nk-group-name").first).to_be_focused()
  assert shape(page) == [[""], FIRST]
  pick(page, 1, "Merge into the group above")
  assert shape(page) == [["", *FIRST[1:]]]
  page.get_by_role("button", name="Reset layout").click()
  assert shape(page) == [FIRST] and kept(page) == {}
  undo = page.get_by_role("button", name="Undo", exact=True)
  undo.click()
  assert shape(page) == [["", *FIRST[1:]]] and len(kept(page)) == 1
  undo.click()
  undo.click()
  assert shape(page) == [FIRST] and kept(page) == {}
  expect(undo).to_be_disabled()


def test_starting_from_the_column_puts_what_needs_the_person_at_the_left(portal_page):
  opened, expect = portal_page
  page = arranging(opened)
  page.get_by_role("button", name="Start from").click()
  page.locator(".nk-menu").get_by_text("Needs you as a column", exact=True).click()
  assert shape(page) == [FIRST, ["Your board"]]
  page.get_by_role("button", name="Done", exact=True).click()
  assert drawn(page) == [FIRST]
  expect(page.locator(".home-group")).to_have_attribute("data-span", "one-third")


def test_the_arrangement_stays_after_a_reload_and_is_kept_by_person_and_organization(portal_page):
  opened, expect = portal_page
  page = arranging(opened)
  handle(page, "Not ready").focus()
  page.keyboard.press("ArrowUp")
  page.get_by_role("button", name="Done", exact=True).click()
  wanted = [["Needs you", "Attention", "Approvals", "Not ready", "Your requests"]]
  assert drawn(page) == wanted
  page.reload()
  page.locator("#home-split:not([data-loading])").wait_for()
  assert drawn(page) == wanted
  (key, value), = kept(page).items()
  assert key == "nereus.home.ana.-", key
  assert value["groups"][0]["cards"][0] == {"card": "portal/attention", "size": "L"}
  # Another person's, or another Organization's, is not this one's.
  page.evaluate("(key) => { localStorage.setItem(`${key}x`, localStorage.getItem(key)); localStorage.removeItem(key); }", key)
  page.reload()
  page.locator("#home-split:not([data-loading])").wait_for()
  assert drawn(page) == [FIRST]


def test_a_kept_card_the_person_may_not_have_now_is_named_in_arrange_and_drawn_nowhere(portal_page):
  opened, expect = portal_page
  # The list of widgets was read, and holds none the person may have (#4853).
  page = arranging(opened, state={**home.BUSY, "api": {**home.BUSY["api"], "/v1/portal/widgets": (200, {"items": []})}})
  handle(page, "Not ready").focus()
  page.keyboard.press("ArrowUp")
  (key, value), = kept(page).items()
  value["groups"][0]["cards"].append({"card": "usage/week", "size": "M"})
  page.evaluate("([key, value]) => localStorage.setItem(key, value)", [key, json.dumps(value)])
  page.stand.api[home.DECIDABLE] = home.REFUSED
  page.reload()
  page.locator("#home-split:not([data-loading])").wait_for()
  assert drawn(page) == [["Needs you", "Attention", "Not ready", "Your requests"]]
  page.locator("#home-arrange").click()
  gone = page.locator(".nk-group-card", has_text="Not available to you now")
  expect(gone.locator("b")).to_have_text(["authorization/approvals", "usage/week"])
  pick_gone = gone.nth(1)
  pick_gone.locator("[data-act=more]").click()
  page.locator(".nk-menu").get_by_text("Remove", exact=True).click()
  expect(gone).to_have_count(1)


def test_a_group_with_no_attention_says_what_its_cards_ask_and_never_calm_over_what_was_not_read(portal_page):
  opened, expect = portal_page
  page = arranging(opened, state=home.UNREAD)
  pick(page, "Attention", "Move to a new group")
  page.get_by_role("button", name="Done", exact=True).click()
  state = page.locator(".home-group-title").first
  expect(state).to_contain_text("Not read")
  expect(state).not_to_contain_text("Nothing needs you")
  page.stand.api[home.DECIDABLE] = (200, {"items": []})
  home.read_again(page)
  expect(state).to_contain_text("Nothing needs you")


@pytest.mark.parametrize("size", ["phone", "desktop"])
def test_the_browser_s_back_the_arrow_and_the_menu_end_the_mode(portal_page, size):
  opened, expect = portal_page
  page = arranging(opened, size)
  title, groups = page.locator("#app-title"), page.locator(".nk-groups")
  page.go_back()
  expect(title).to_have_text("Home")
  expect(groups).to_have_count(0)
  expect(page).to_have_url(re.compile(r"/#/home$"))
  page.locator("#home-arrange").click()
  page.locator("#app-back").click()
  expect(title).to_have_text("Home")
  page.locator("#home-arrange").click()
  page.evaluate("location.hash = '#/status'")
  expect(page.locator("#status")).to_be_visible()
  expect(page.locator("#home-arrange")).to_be_hidden()
  page.evaluate("location.hash = '#/home'")
  expect(title).to_have_text("Home")
  expect(groups).to_have_count(0)
  page.locator("#home-arrange").click()
  expect(groups).to_be_visible()


def test_a_read_that_ends_meanwhile_changes_nothing_under_the_hand_and_shows_after(portal_page):
  opened, expect = portal_page
  page = arranging(opened, state=home.QUIET, clock=True)
  drag(page, middle(handle(page, "Not ready")), middle(handle(page, "Approvals")), drop=False)
  page.stand.api[home.DECIDABLE] = (200, {"items": home.WAITING})
  page.clock.run_for(31000)
  expect(page.locator(".nk-group-ghost")).to_be_visible()
  page.mouse.up()
  page.clock.run_for(1000)
  settled(page)
  page.get_by_role("button", name="Done", exact=True).click()
  expect(page.locator(".home-said")).to_have_text("2 need your attention")


@pytest.mark.parametrize("size", ["phone", "desktop"])
def test_a_reef_opened_from_the_menu_ends_the_mode_and_its_keys(portal_page, size):
  """A Reef's screen has no address, so no entry of the history says that the Home was left."""
  opened, expect = portal_page
  page = arranging(opened, size)
  handle(page, "Not ready").focus()
  page.keyboard.press("ArrowUp")
  before = kept(page)
  page.evaluate("document.querySelector('#tabs [data-tab=\"authorization\"]').click()")
  expect(page.locator("#home")).to_be_hidden()
  expect(page.locator(".nk-groups")).to_have_count(0)
  page.evaluate("document.activeElement.blur()")
  page.keyboard.press("Control+z")
  assert kept(page) == before
  page.evaluate("document.querySelector('#tabs [data-tab=\"home\"]').click()")
  expect(page.locator("#app-title")).to_have_text("Home")
  page.locator("#home-arrange").click()
  expect(page.locator(".nk-groups")).to_be_visible()


def test_the_browser_s_back_closes_an_open_menu_with_the_mode(portal_page):
  opened, expect = portal_page
  page = arranging(opened, "phone")
  page.locator('[data-act="more"]').nth(1).click()
  expect(page.locator(".nk-menu")).to_be_visible()
  page.go_back()
  expect(page.locator("#app-title")).to_have_text("Home")
  expect(page.locator(".nk-menu")).to_have_count(0)
  expect(page.locator("#home-arrange")).to_be_focused()


def test_what_another_tab_arranged_is_what_this_one_arranges(portal_page):
  opened, expect = portal_page
  page = arranging(opened)
  handle(page, "Not ready").focus()
  page.keyboard.press("ArrowUp")
  page.get_by_role("button", name="Done", exact=True).click()
  (key, value), = kept(page).items()
  value["groups"][0]["name"] = "From the other tab"
  page.evaluate("([key, value]) => localStorage.setItem(key, value)", [key, json.dumps(value)])
  page.locator("#home-arrange").click()
  assert shape(page)[0][0] == "From the other tab"


def test_a_card_refused_when_the_person_arranged_comes_once_it_is_theirs(portal_page):
  opened, expect = portal_page
  page = arranging(opened, state={**home.BUSY, "api": {**home.BUSY["api"], home.DECIDABLE: home.REFUSED}})
  assert shape(page) == [["Needs you", "Attention", "Your requests", "Not ready"]], "what they may not have is not named to them"
  handle(page, "Not ready").focus()
  page.keyboard.press("ArrowUp")
  page.stand.api[home.DECIDABLE] = (200, {"items": home.WAITING})
  page.reload()
  page.locator("#home-split:not([data-loading])").wait_for()
  assert drawn(page) == [["Needs you", "Attention", "Not ready", "Your requests", "Approvals"]]
  # Taken off now that it is theirs, it stays off.
  page.locator("#home-arrange").click()
  pick(page, "Approvals", "Remove")
  page.reload()
  page.locator("#home-split:not([data-loading])").wait_for()
  assert drawn(page) == [["Needs you", "Attention", "Not ready", "Your requests"]]


def test_the_controls_of_a_group_follow_its_title(portal_page):
  opened, expect = portal_page
  page = arranging(opened)
  page.locator(".nk-group-name").fill("Morning")
  page.locator(".nk-group-name").press("Enter")
  expect(handle(page, 0)).to_have_attribute("aria-label", "Move the group Morning")
  expect(page.locator(".nk-group [data-act=more]").first).to_have_attribute("aria-label", "More for the group Morning")


@pytest.mark.parametrize("size", home.SIZES)
def test_the_gear_stands_in_the_line_of_the_whole_home_beside_the_refresh(portal_page, size):
  """It arranges every group, so it is beside no group's title (#4852): with the refresh, before it in the line over the Home, and on a
  desktop after it in the top bar (#4911)."""
  opened, expect = portal_page
  page = home.opened_home(opened, home.BUSY, size, person=PERSON)
  top = size == "desktop"
  gear = page.locator("#app-item > #home-arrange" if top else "#home .nk-refresh > #home-arrange")
  expect(gear).to_be_visible()
  expect(gear).to_have_attribute("aria-label", gear.get_attribute("title"))
  expect(page.locator(".home-group #home-arrange")).to_have_count(0)
  at = gear.bounding_box()
  if top:
    expect(page.locator("#home .nk-refresh:visible")).to_have_count(0)
    again = page.locator('#app-item [data-act="refresh"]').bounding_box()
    assert abs(at["y"] - again["y"]) < 1 and again["x"] + again["width"] <= at["x"] + 1, (at, again)
  else:
    expect(page.locator("#app-bar #home-arrange")).to_have_count(0)
    expect(page.locator("#home-arrange + [data-act=refresh]:last-child")).to_be_visible()
    again, line = (page.locator(each).bounding_box() for each in ("#home-arrange + [data-act=refresh]", "#home .nk-refresh:visible"))
    assert abs(at["y"] - again["y"]) < 1 and at["x"] + at["width"] <= again["x"] + 1 and at["y"] >= line["y"] - 1 and at["y"] + at["height"] <= line["y"] + line["height"] + 1, (at, again, line)
  # The mode hides it, and gives it the focus back.
  gear.click()
  expect(gear).to_be_hidden()
  page.get_by_role("button", name="Done", exact=True).click()
  expect(gear).to_be_focused()


def test_a_read_that_ends_under_a_pressed_arrange_never_takes_its_click(portal_page):
  opened, expect = portal_page
  page = home.opened_home(opened, home.BUSY)
  page.mouse.move(*button_middle(page.locator("#home-arrange")))
  page.mouse.down()
  with page.expect_response(lambda answer: "decidable=true" in answer.url):
    page.evaluate("document.querySelector('.nk-refresh [data-act=\"refresh\"]').click()")
  page.wait_for_timeout(300)
  page.mouse.up()
  expect(page.locator(".nk-groups")).to_be_visible()


def button_middle(locator):
  box = locator.bounding_box()
  return box["x"] + box["width"] / 2, box["y"] + box["height"] / 2


def test_a_key_while_the_handle_is_held_leaves_the_layout_whole(portal_page):
  opened, expect = portal_page
  page = arranging(opened)
  x, y = middle(handle(page, "Not ready"))
  page.mouse.move(x, y)
  page.mouse.down()
  page.keyboard.press("ArrowUp")
  page.mouse.move(x - 300, y - 40, steps=4)
  page.mouse.up()
  expect(page.locator(".nk-group-ghost")).to_have_count(0)
  assert shape(page) == [["Needs you", "Attention", "Approvals", "Not ready", "Your requests"]]


def test_with_no_user_known_nothing_is_kept(portal_page):
  opened, expect = portal_page
  page = arranging(opened, person={**navigation.BRUNO, "user": None})
  handle(page, "Not ready").focus()
  page.keyboard.press("ArrowUp")
  page.get_by_role("button", name="Done", exact=True).click()
  assert drawn(page)[0][-1] != "Not ready"
  assert kept(page) == {}


@pytest.mark.parametrize("motion", ["no-preference", "reduce"])
def test_a_move_slides_and_not_under_reduced_motion(portal_page, motion):
  opened, expect = portal_page
  page = arranging(opened)
  page.emulate_media(reduced_motion=motion)
  handle(page, "Not ready").focus()
  running = handle(page, "Not ready").evaluate("""(node) => { node.dispatchEvent(new KeyboardEvent('keydown', { key: 'ArrowUp', bubbles: true, cancelable: true }));
    return [...document.querySelectorAll('.nk-groups [data-item]')].flatMap((each) => each.getAnimations()).length; }""")
  assert shape(page)[0][-1] == "Your requests"
  assert (running > 0) == (motion == "no-preference"), running


@pytest.mark.parametrize("size", ["phone", "desktop"])
def test_arrange_speaks_portuguese(portal_page, size):
  opened, expect = portal_page
  page = arranging(opened, size, locale="pt-BR")
  expect(page.locator("#app-title")).to_have_text("Organizar")
  for name in ("Adicionar widget", "Novo grupo", "Começar de", "Desfazer", "Restaurar", "Concluir"):
    expect(page.locator(".nk-arrange-bar").get_by_role("button", name=name, exact=True)).to_be_visible()
  expect(page.locator(".nk-group-name")).to_have_value("Precisa de você")
  home.fits(page)


def test_on_the_widest_window_the_home_takes_the_whole_width(portal_page):
  opened, expect = portal_page
  page = home.opened_home(opened, home.BUSY)
  page.set_viewport_size({"width": 1920, "height": 1080})
  page.wait_for_function("""() => { const at = document.querySelector('.home-group').getBoundingClientRect(), all = document.getElementById('home-page').getBoundingClientRect();
    return all.right - at.right < 40 && document.querySelector('#home-split').dataset.width.includes('1256'); }""")


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("size", [(1440, 900), (390, 844)])
def test_arrange_matches_its_baseline(still_page, size, scheme):
  opened, expect = still_page
  page = opened(navigation.Stand([home.APPROVALS], home.BUSY["status"], api=home.BUSY["api"]), size, scheme, home.NOW, start="#/home")
  page.locator("#home-arrange").click()
  expect(page.locator(".nk-group-card")).to_have_count(4)
  baseline.matches(page, baseline.split_name("home-arrange", size, scheme))
