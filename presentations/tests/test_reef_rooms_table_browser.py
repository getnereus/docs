"""A Reef's kinds in the NDS's data table (#4694, static/reef-screen.js's TABLE_REEFS, nds/components/data-table) in the real portal: the
rooms Reef's lists on a desktop and a tablet, on the stand-in API of test_reef_rooms_screen_browser.py. A name opens the item on its own
screen, whose name, way back, neighbours and buttons are the shell's; the list comes back as it was left (NDS NV7), a read moves nothing
from under the person, and ticks, Delete and the strip are for who may delete. The scm Reef, still beside its item, is drawn right before
and after it. Under 840 px nothing of it shows. NEREUS_SHOTS=<folder> keeps a picture of each step. Skips when there is no browser."""
import copy
import importlib.machinery
import importlib.util
import pathlib
import re

import pytest

import column_filter

HERE = pathlib.Path(__file__).resolve().parent


def load(name, path):
  loader = importlib.machinery.SourceFileLoader(name, str(path))
  module = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
  loader.exec_module(module)
  return module


rooms = load("reef_rooms_screen_browser", HERE / "test_reef_rooms_screen_browser.py")
live = load("reef_rooms_live_browser", HERE / "test_reef_rooms_live_browser.py")
deletes, lists_page = rooms.deletes, rooms.lists_page
PHONE, DESKTOP, TABLET, UNDER = rooms.PHONE, rooms.DESKTOP, (840, 1100), (839, 1100)
AT, NAMES = rooms.SCREEN_AT, rooms.NAMES
SEVERAL = "dialog.nk-several"


def link(page, name):
  return page.locator(f'{AT} .nk-data-table a[data-id="{name}"]')


def box(page, name):
  return page.locator(f'{AT} .nk-data-table [data-act="tick"][data-id="{name}"]')


def strip(page):
  return page.locator(f"{AT} .nk-data-table-strip")


def heads(page):
  return page.locator(f"{AT} .nk-data-table th [data-act=sort]")


def names_are(page, expect, names):
  expect(page.locator(f"{AT} .nk-data-table a[data-kind]")).to_have_text(names)


def known(page):
  page.locator(f'{AT}[data-can-delete="known"]').wait_for()


def holds(page, js, *args):
  """Waits until js, a function of the screen and of args, is true of the page."""
  page.wait_for_function(f"([screen, ...rest]) => ({js})(screen, ...rest)", arg=[page.locator(AT).element_handle(), *args], timeout=5000)


def many(stand, count=30):
  """Rooms room-1 to room-30, whose limits go the other way round."""
  stand.items["rooms"] = [rooms.opened_room(f"room-{at}", rooms.SHOP, "2026-12-01T10:00:00Z", maxAge=f"{100 - at}d", maxBytes="16M") for at in range(1, count + 1)]


@pytest.mark.parametrize("size", [DESKTOP, TABLET])
def test_the_rooms_are_a_table_of_what_the_kind_declares(lists_page, size):
  opened, expect = lists_page
  page, _ = rooms.opened_at(opened, size)
  names_are(page, expect, NAMES)
  said = ["Name", "Owner", "Messages kept", "Keeps at most", "State"]
  expect(heads(page)).to_have_text(said)
  # What a tablet has no room for goes, never the name or the state.
  expect(page.locator(f"{AT} .nk-data-table th [data-act=sort]:visible")).to_have_text(said if size == DESKTOP else [each for each in said if each != "Keeps at most"])
  expect(page.locator(f"{AT} .nk-data-table .nk-state-chip")).to_have_text(rooms.STATES)
  expect(page.locator(f"{AT} .nk-data-table tbody tr").first.locator("td:visible").nth(2)).to_have_text("project/prj-3c8v5n0w6d")
  # Nothing is open beside it, and a row has no action of its own.
  expect(page.locator(f"{AT} .nk-pane-item")).to_be_hidden()
  expect(page.locator(f"{AT} .nk-data-table tbody button")).to_have_count(0)
  expect(page.locator("#reef-tabs [data-own]")).to_have_text(["Rooms5", "Peers4", "Sessions2"])
  deletes.shot(page, "table", size)


@pytest.mark.parametrize("size", [DESKTOP, (1024, 768), TABLET])
def test_the_state_is_filtered_by_its_words_and_the_owner_by_its_path_or_its_id(lists_page, size):
  """#4767: a Reef's kind says no more than its columns; the last one's box stays in the window."""
  opened, expect = lists_page
  page, _ = rooms.opened_at(opened, size)
  names_are(page, expect, NAMES)
  at = page.locator(f"{AT} .nk-data-table")
  expect(page.locator(f"{AT} .nk-pane-head")).to_be_hidden()
  column_filter.icon(at, "State").click()
  box_of = column_filter.box(at)
  expect(box_of.locator("label")).to_have_text(["Failed", "Opening", "Pending", "Ready"])
  expect(box_of).to_be_in_viewport(ratio=1)
  box_of.get_by_role("checkbox", name="Ready").check()
  ready = [name for name, state in zip(NAMES, rooms.STATES, strict=True) if state == "Ready"]
  names_are(page, expect, ready)
  deletes.shot(page, "table-state-box", size)
  box_of.get_by_role("checkbox", name="Failed").press("Space")
  names_are(page, expect, [name for name, state in zip(NAMES, rooms.STATES, strict=True) if state in ("Ready", "Failed")])
  page.keyboard.press("Enter")
  expect(column_filter.icon(at, "State")).to_be_focused()
  column_filter.kept(at, expect, "State", "Failed, Ready")
  column_filter.typed(at, "Owner", "prj-3c8v5n0w6d")
  expect(strip(page)).to_contain_text(" of 5 rooms")
  expect(at.locator("tbody tr").first.locator("td:visible").nth(2)).to_have_text("project/prj-3c8v5n0w6d")
  strip(page).get_by_role("button", name="Clear filters").click()
  names_are(page, expect, NAMES)


def test_a_read_keeps_the_box_open_with_its_text_its_values_and_the_focus(lists_page):
  """#4767: the Rooms are read again while the person types; what is new passes the filter too, and a new state is offered."""
  opened, expect = lists_page
  page, stand = rooms.opened_at(opened, DESKTOP)
  at = page.locator(f"{AT} .nk-data-table")
  column_filter.icon(at, "Name").click()
  field = column_filter.box(at).get_by_role("textbox")
  page.keyboard.type("op")
  names_are(page, expect, [each for each in NAMES if "op" in each])
  field.evaluate("(node) => node.setSelectionRange(1, 1)")
  # The header's room for the box (#4808): the rows are where they were after the read.
  head, held = at.locator("thead th").first, column_filter.box(at).bounding_box()["height"]
  page.wait_for_function("([head, held]) => head.offsetHeight > held", arg=[head.element_handle(), held])
  tall = head.evaluate("(node) => node.offsetHeight")
  stand.items["rooms"] = [*stand.items["rooms"], rooms.opened_room("shop", rooms.WEB, "2026-11-20T09:30:00Z")]
  rooms.read_again(page)
  names_are(page, expect, sorted([*(each for each in NAMES if "op" in each), "shop"]))
  expect(head).to_have_js_property("offsetHeight", tall)
  expect(field).to_be_focused()
  page.keyboard.type("x")
  expect(field).to_have_value("oxp")
  page.keyboard.press("Escape")
  strip(page).get_by_role("button", name="Clear filters").click()
  # One less state: the checkbox that has the focus keeps it, and what was ticked stays on offer.
  column_filter.icon(at, "State").click()
  ready = column_filter.box(at).get_by_role("checkbox", name="Ready")
  ready.press("Space")
  stand.items["rooms"] = [each for each, state in zip(rooms.ROOMS, rooms.STATES, strict=True) if state != "Failed"]
  rooms.read_again(page)
  expect(column_filter.box(at).locator("label")).to_have_text(["Opening", "Pending", "Ready"])
  expect(ready).to_be_focused()
  expect(ready).to_be_checked()


def test_under_840_px_the_list_is_rows_with_no_tick_and_no_table(lists_page):
  opened, expect = lists_page
  page, _ = rooms.opened_at(opened, UNDER)
  expect(deletes.rows(page)).to_have_text(NAMES)
  expect(page.locator(f"{AT} .nk-data-table, {AT} .nk-data-table-tools")).to_have_count(0)
  # The same screen over that width, and back.
  page.set_viewport_size({"width": 1440, "height": 900})
  names_are(page, expect, NAMES)
  page.set_viewport_size({"width": 839, "height": 1100})
  expect(deletes.rows(page)).to_have_text(NAMES)
  expect(page.locator(f"{AT} .nk-data-table, {AT} .nk-data-table-tools")).to_have_count(0)


def test_each_kind_has_its_own_table_and_one_nobody_deletes_has_no_tick(lists_page):
  opened, expect = lists_page
  page, _ = rooms.opened_at(opened, DESKTOP)
  heads(page).nth(1).click()
  box(page, "ops").check()
  page.locator('#reef-tabs [data-own="peers"]').click()
  names_are(page, expect, rooms.PEER_NAMES)
  expect(heads(page)).to_have_text(["Name", "Works for", "Tool", "Since", "State"])
  # A time sorts by when it was, and one nobody read comes last.
  heads(page).nth(3).click()
  names_are(page, expect, ["bruno.thoe", "ana.doto", "ana.halia", "bruno.speo"])
  page.locator('#reef-tabs [data-own="roomsessions"]').click()
  names_are(page, expect, rooms.SESSION_NAMES)
  # It has no state, and nothing to act on.
  expect(heads(page)).to_have_text(["Name", "Started", "Ended", "Messages"])
  expect(page.locator(f"{AT} .nk-data-table input")).to_have_count(0)
  expect(strip(page)).to_have_count(0)
  page.locator('#reef-tabs [data-own="rooms"]').click()
  expect(page.locator(f'{AT} .nk-data-table th[aria-sort="ascending"]')).to_have_text("Owner")
  expect(box(page, "ops")).to_be_checked()


def test_a_kind_s_tab_pressed_keeps_the_focus_and_tab_goes_on_from_it(lists_page):
  opened, expect = lists_page
  page, _ = rooms.opened_at(opened, DESKTOP)
  for kind, names in (("peers", rooms.PEER_NAMES), ("roomsessions", rooms.SESSION_NAMES)):
    tab = page.locator(f'#reef-tabs [data-own="{kind}"]')
    tab.click()
    names_are(page, expect, names)
    expect(tab).to_be_focused()
    page.keyboard.press("Tab")
    expect(page.locator("#reef-tabs :focus")).to_have_count(0)
    page.keyboard.press("Shift+Tab")
    expect(tab).to_be_focused()


def test_new_is_over_the_table_and_the_room_it_makes_is_marked_in_it_and_opens_from_the_notice(lists_page):
  opened, expect = lists_page
  page, _ = rooms.at_place(opened, DESKTOP, {rooms.SHOP["id"]: True}, rooms.SHOP)
  new = page.locator(f'{AT} .nk-data-table-tools [data-role="new-create"]')
  expect(new).to_have_attribute("data-variant", "filled")
  expect(page.locator(".nk-fab:visible")).to_have_count(0)
  new.click()
  box = page.locator("dialog.nk-form-dialog")
  box.locator('[name="name"]').fill("coast")
  rooms.send(box)
  expect(box).to_have_count(0)
  expect(page.locator(f"{AT} [data-fresh]")).to_have_count(1)
  expect(page.locator(f"{AT} [data-fresh]")).to_contain_text("coast")
  page.locator(".nk-snack").get_by_role("button", name="Open").click()
  expect(page).to_have_url(re.compile("#/rooms/rooms/coast$"))
  expect(page.locator("#app-title")).to_have_text("coast")


def test_a_kind_that_is_made_and_never_deleted_says_its_count_and_asks_for_no_tick(lists_page, monkeypatch):
  """No kind of today declares a create and no delete: the rooms' own declaration, without its delete."""
  opened, expect = lists_page
  screen = copy.deepcopy(rooms.ENTRY["screen"])
  next(each for each in screen["kinds"] if each["kind"] == "rooms").pop("delete")
  monkeypatch.setitem(rooms.ENTRY, "screen", screen)
  page, _ = rooms.at_place(opened, DESKTOP, {rooms.SHOP["id"]: True}, rooms.SHOP)
  names_are(page, expect, NAMES)
  expect(page.locator(f"{AT} .nk-data-table input")).to_have_count(0)
  expect(strip(page).locator('[data-role="new-create"]')).to_be_visible()
  expect(strip(page).get_by_role("status")).to_have_text(f"{len(NAMES)} rooms")


def test_an_empty_kind_says_so_and_still_offers_a_new_one(lists_page):
  opened, expect = lists_page
  page, stand = rooms.at_place(opened, DESKTOP, {rooms.SHOP["id"]: True}, rooms.SHOP)
  stand.items["rooms"] = []
  rooms.read_again(page)
  expect(page.locator(f"{AT} .nk-data-table-none")).to_have_text("No rooms yet. A room is where a team's agents claim, ask and leave notes.")
  expect(page.locator(f'{AT} [data-role="new-create"]')).to_be_visible()


def test_a_name_opens_the_room_on_its_own_screen_and_back_finds_it_in_the_table(lists_page):
  opened, expect = lists_page
  page, _ = rooms.opened_at(opened, DESKTOP, may="get apply delete")
  link(page, "payments").click()
  expect(page).to_have_url(re.compile("#/rooms/rooms/payments$"))
  screen = page.locator(AT)
  # The item's own header says its name (#4867): the shell keeps the way back, and says the kind beside it.
  expect(page.locator("#app-title")).to_be_hidden()
  expect(page.get_by_role("heading", level=1)).to_have_text("payments")
  expect(page.locator('#menu-panel-platform [data-kind="rooms"]')).to_have_attribute("aria-current", "page")
  expect(page.locator("#app-back")).to_have_attribute("aria-label", "All Rooms")
  expect(page.locator("#app-back")).to_be_focused()
  expect(screen.locator(".nk-pane-list")).to_be_hidden()
  # The header of an item beside its list is drawn nowhere, and the kinds' tabs are the list's.
  expect(screen.locator(".nk-item-head")).to_be_hidden()
  expect(screen.locator(".nk-item-bar")).to_be_hidden()
  expect(page.locator("#reef-tabs [data-own]:visible")).to_have_count(0)
  known(page)
  expect(page.locator("#shell-commands")).to_be_hidden()
  assert deletes.acts(page) == ["Edit", "Show YAML", "Delete"]
  # Its state is beside its name, why it is not Ready in Overview, and its facts are in Details.
  expect(screen.locator(".nk-itab-head .nk-state-chip")).to_have_text("Opening")
  expect(screen.locator(".nk-itab-notice").first).to_contain_text(rooms.OPENS)
  expect(screen.locator(".nk-itab-pairs dt")).to_have_text(["Messages kept", "Keeps at most", "Once the room is deleted", "Topic", "Owner", "Created"])
  deletes.shot(page, "room", DESKTOP)
  page.locator("#app-back").click()
  expect(page).to_have_url(re.compile("#/rooms/rooms$"))
  expect(link(page, "payments")).to_be_focused()
  expect(page.locator("#shell-commands")).to_be_hidden()
  expect(page.locator("#reef-tabs [data-own]:visible")).to_have_count(3)


def test_the_item_s_buttons_do_what_they_did_beside_the_list(lists_page):
  opened, expect = lists_page
  page, stand = rooms.opened_at(opened, DESKTOP, "rooms/ops", may="get apply delete")
  more = page.locator(deletes.ITEM_MORE)
  more.click()
  page.get_by_role("menuitem", name="Show YAML").click()
  expect(page.get_by_role("dialog").locator("pre")).to_contain_text("kind: Room")
  page.keyboard.press("Escape")
  expect(more).to_be_focused()
  page.locator("#app-item").get_by_role("button", name="Commands").click()
  expect(page.get_by_role("dialog", name="Commands")).to_contain_text("nereus rooms get ops")
  page.keyboard.press("Escape")
  page.locator(f'{AT} .nk-itab-head [data-act="edit"]').click()
  sheet = page.locator("dialog[open]")
  sheet.locator('[name="description"]').fill("Ours")
  rooms.forms.save(sheet)
  expect(page.locator(f"{AT} .nk-itab-lead")).to_contain_text("Ours")
  assert [body["spec"]["description"] for _, body in stand.put] == ["Ours"]
  deletes.press(page)
  deletes.confirm(page, "ops")
  names_are(page, expect, [each for each in NAMES if each != "ops"])
  expect(page).to_have_url(re.compile("#/rooms/rooms$"))
  # The row in its place has the focus.
  expect(link(page, "payments")).to_be_focused()
  assert stand.sent == ["rooms/ops"]


def test_previous_and_next_follow_the_table_and_add_no_step_to_back(lists_page):
  opened, expect = lists_page
  page, _ = rooms.opened_at(opened, DESKTOP)
  heads(page).first.click()
  names_are(page, expect, NAMES[::-1])
  link(page, "payments").click()
  place = page.locator("#app-step").get_by_role("status")
  expect(place).to_have_text("2 of 5")
  for name, said in (("ops", "3 of 5"), ("new", "4 of 5")):
    page.locator('#app-step [data-step="after"]').click()
    expect(page.locator("#app-title")).to_have_text(name)
    expect(place).to_have_text(said)
  page.go_back()
  expect(page).to_have_url(re.compile("#/rooms/rooms$"))
  names_are(page, expect, NAMES[::-1])
  expect(link(page, "new")).to_be_focused()


@pytest.mark.parametrize("way", ["back", "reload"])
def test_the_table_comes_back_as_it_was_left(lists_page, way):
  opened, expect = lists_page
  page, stand = rooms.opened_at(opened, DESKTOP)
  many(stand)
  page.route("**/v1/rooms/rooms", stand.answer)
  rooms.read_again(page)
  at = page.locator(f"{AT} .nk-data-table")
  column_filter.typed(at, "Name", "room-")
  heads(page).nth(0).click()
  page.locator(f'{AT} [data-act="next"]').click()
  shown = page.locator(f"{AT} .nk-data-table-foot [role=status]")
  expect(shown).to_have_text("Showing 26 to 30 of 30")
  box(page, "room-2").check()
  link(page, "room-3").click()
  expect(page.locator("#app-title")).to_have_text("room-3")
  page.locator("#app-back").click()
  if way == "reload":
    # The stand's own route is the page's, so the reload reads the same Rooms.
    page.reload()
  expect(shown).to_have_text("Showing 26 to 30 of 30")
  column_filter.kept(at, expect, "Name", "room-")
  expect(page.locator(f'{AT} .nk-data-table th[aria-sort="descending"]')).to_have_text("Name")
  expect(box(page, "room-2")).to_be_checked()
  expect(strip(page)).to_contain_text("1 selected")


def test_a_read_keeps_the_sort_the_page_the_ticks_the_order_and_the_focus(lists_page):
  """Rooms change while the table shows: what a read brings is drawn in place, and the person's own refresh sorts again."""
  opened, expect = lists_page
  page, stand = rooms.opened_at(opened, DESKTOP)
  many(stand)
  rooms.read_again(page)
  heads(page).nth(2).click()
  page.locator(f'{AT} [data-act="next"]').click()
  last = ["room-5", "room-4", "room-3", "room-2", "room-1"]
  names_are(page, expect, last)
  box(page, "room-4").check()
  link(page, "room-3").focus()
  # One gets other limits, which would sort it first, and one more Room comes.
  stand.items["rooms"][1]["spec"]["maxAge"] = "1d"
  stand.items["rooms"].append(rooms.opened_room("a-new-one", rooms.SHOP, "2026-12-24T10:00:00Z", maxAge="2d"))
  # Shown again, as coming back to the browser's tab reads.
  page.evaluate("() => document.dispatchEvent(new Event('visibilitychange'))")
  names_are(page, expect, [*last, "a-new-one"])
  expect(page.locator(f"{AT} tbody tr").nth(3)).to_contain_text("1 day")
  expect(link(page, "room-3")).to_be_focused()
  expect(box(page, "room-4")).to_be_checked()
  # The person's own refresh: the order is the sort's again, on the same page.
  rooms.read_again(page)
  names_are(page, expect, ["room-7", "room-6", "room-5", "room-4", "room-3", "room-1"])
  expect(box(page, "room-4")).to_be_checked()
  expect(link(page, "room-3")).to_be_focused()


def pending_room(lists_page):
  """The rooms' table with one of them Pending: the room, the status it had, and its row."""
  opened, expect = lists_page
  page, stand = rooms.opened_at(opened, DESKTOP)
  known(page)
  room = next(each for each in stand.items["rooms"] if each["metadata"]["name"] == "ops")
  room["status"], ready = {"phase": "Pending", "conditions": []}, room["status"]
  rooms.read_again(page)
  row = page.locator(f'{AT} .nk-data-table tbody tr:has(a[data-id="ops"])')
  return expect, room, ready, row


def test_a_pending_room_is_read_again_by_itself_until_it_is_ready(lists_page):
  """#4833: no press, and once none is Pending the screen goes back to its own reads."""
  expect, room, ready, row = pending_room(lists_page)
  expect(row).not_to_contain_text("Ready")
  room["status"] = ready
  expect(row).to_contain_text("Ready", timeout=8_000)


def test_a_room_that_stays_pending_is_let_go_of(lists_page):
  """#4833: read again 40 times at most, so one that is stuck does not read for ever."""
  opened, _ = lists_page
  page, stand = rooms.opened_at(opened, DESKTOP)
  known(page)
  page.clock.install()
  asked = []
  page.on("request", lambda request: asked.append(request.url) if request.url.endswith("/v1/rooms/rooms") else None)
  # The stand-in's payments is Pending, and nothing makes it Ready.
  rooms.read_again(page)
  for _ in range(50):
    page.wait_for_timeout(60)
    page.clock.run_for(3000)
  most = len(asked)
  assert 30 <= most <= 42
  for _ in range(5):
    page.wait_for_timeout(60)
    page.clock.run_for(3000)
  assert len(asked) == most
  # Another tab and back is no new start: the person's own reads, and none after them.
  page.locator('#reef-tabs [data-own="peers"]').click()
  rooms.read_again(page)
  page.wait_for_timeout(300)
  page.locator('#reef-tabs [data-own="rooms"]').click()
  rooms.read_again(page)
  page.wait_for_timeout(300)
  most = len(asked)
  for _ in range(5):
    page.wait_for_timeout(60)
    page.clock.run_for(3000)
  assert len(asked) == most


@pytest.mark.parametrize("status", [401, 403])
def test_a_pending_room_is_not_read_again_once_the_read_is_refused(lists_page, status):
  """#4833: a session that ended, or a right that was taken, is said and not asked again."""
  opened, _ = lists_page
  page, stand = rooms.opened_at(opened, DESKTOP)
  known(page)
  stand.reads = (status, {"error": {"code": "Forbidden", "message": "no"}})
  rooms.read_again(page)
  page.wait_for_timeout(500)
  asked = []
  page.on("request", lambda request: asked.append(request.url) if request.url.endswith("/v1/rooms/rooms") else None)
  page.wait_for_timeout(7000)
  assert asked == []


@pytest.mark.parametrize("way", ["the arrow", "the browser"])
def test_back_on_the_table_the_list_is_read_again_at_once(lists_page, way):
  """#4833: once, however the person comes back."""
  opened, expect = lists_page
  page, stand = rooms.opened_at(opened, DESKTOP)
  known(page)
  link(page, "ops").click()
  expect(page).to_have_url(re.compile(r"#/rooms/rooms/ops$"))
  asked = []
  page.on("request", lambda request: asked.append(request.url) if request.url.endswith("/v1/rooms/rooms") else None)
  if way == "the arrow":
    page.locator("#app-back").click()
  else:
    page.go_back()
  expect(link(page, "ops")).to_be_visible()
  page.wait_for_timeout(500)
  assert len(asked) == 1


@pytest.mark.parametrize("may", [False, "get list"])
def test_who_only_reads_gets_no_tick_no_strip_and_no_delete(lists_page, may):
  opened, expect = lists_page
  page, stand = rooms.opened_at(opened, DESKTOP, may=may)
  known(page)
  names_are(page, expect, NAMES)
  expect(page.locator(f"{AT} .nk-data-table input")).to_have_count(0)
  expect(strip(page)).to_have_count(0)
  # Asked once per owner, not per Room.
  assert sorted(each["owner"]["id"] for each in stand.asked if each["verb"] == "delete" and each["reef"] == "rooms") == sorted(each["id"] for each in (rooms.ORG, rooms.SHOP, rooms.BILLING))
  link(page, "ops").click()
  expect(page.locator(f"{AT} .nk-itab-name")).to_have_text("ops")
  assert "Delete" not in deletes.acts(page)


def test_only_a_room_the_person_may_delete_has_a_checkbox(lists_page):
  opened, expect = lists_page
  page, stand = rooms.opened_at(opened, DESKTOP, may=False)
  page.route(f"**{deletes.CAN_I}", lambda route: route.fulfill(status=200, json={
    "allowed": route.request.post_data_json["verb"] == "delete" and (route.request.post_data_json.get("owner") or {}).get("id") == rooms.BILLING["id"]}))
  page.reload()
  known(page)
  names_are(page, expect, NAMES)
  holds(page, """(screen, names) => [...screen.querySelectorAll('.nk-data-table [data-act="tick"]')].map((each) => each.dataset.id).join() === names""", "billing,payments")
  page.get_by_role("checkbox", name="Select the 2 rows of this page").check()
  expect(strip(page)).to_contain_text("2 selected")
  expect(strip(page).get_by_role("button", name="Delete 2 rooms")).to_be_visible()


def test_one_ticked_is_deleted_by_its_name_as_on_its_own_screen(lists_page):
  opened, expect = lists_page
  page, stand = rooms.opened_at(opened, DESKTOP)
  box(page, "ops").check()
  strip(page).get_by_role("button", name="Delete", exact=True).click()
  asks = deletes.dialog_in(page, expect)
  expect(asks.locator(".project-delete-text")).to_have_text("Agents can no longer talk in it, and its sessions are deleted. Its messages are deleted.")
  deletes.confirm(page, "ops")
  names_are(page, expect, [each for each in NAMES if each != "ops"])
  expect(link(page, "payments")).to_be_focused()
  # Gone, it is no longer counted.
  expect(strip(page)).to_contain_text("4 rooms")
  assert stand.sent == ["rooms/ops"]


def test_deleting_several_names_each_with_its_consequence_and_says_what_became_of_it(lists_page):
  opened, expect = lists_page
  page, stand = rooms.opened_at(opened, DESKTOP)
  names = ["billing", "ops", "research"]
  taken = stand.deleted

  def refused(route, plural, name):
    if name == "ops":
      route.fulfill(status=409, json={"error": {"code": "InUse", "message": "rooms/rooms/ops is used by some objects", "usedBy": ["rooms/peer/ana.doto"]}})
    else:
      taken(route, plural, name)

  stand.deleted = refused
  for name in names:
    box(page, name).check()
  expect(strip(page)).to_contain_text("3 selected")
  deletes.shot(page, "ticked", DESKTOP)
  strip(page).get_by_role("button", name="Delete 3 rooms").click()
  asks = page.locator(SEVERAL)
  expect(asks.get_by_role("heading")).to_have_text("Delete 3 rooms?")
  expect(asks.locator(".project-delete-name")).to_have_text(names)
  gone = "Agents can no longer talk in it, and its sessions are deleted. Its messages are"
  expect(asks.locator(".project-delete-line")).to_have_text([f"{gone} kept.", f"{gone} deleted.", f"{gone} kept."])
  assert stand.sent == []
  deletes.shot(page, "delete-several", DESKTOP)
  asks.locator('[data-act="ok"]').click()
  expect(asks.get_by_role("heading")).to_have_text("2 of 3 rooms deleted")
  expect(asks.locator(".project-delete-line")).to_have_text(["Deleted", "These still use it: change or delete them first. peer/ana.doto", "Deleted"])
  assert stand.sent == [f"rooms/{name}" for name in names]
  asks.locator('[data-act="close"]').click()
  expect(asks).to_have_count(0)
  names_are(page, expect, ["new", "ops", "payments"])
  # The one that stayed is still ticked, with why.
  expect(box(page, "ops")).to_be_checked()
  expect(box(page, "ops")).to_be_focused()
  expect(strip(page)).to_contain_text("Not deleted: These still use it: change or delete them first. peer/ana.doto")


def test_several_that_go_slowly_are_being_deleted_until_a_read_no_longer_has_them(lists_page):
  opened, expect = lists_page
  page, stand = rooms.opened_at(opened, DESKTOP)
  stand.stays = True
  for name in ("new", "ops"):
    box(page, name).check()
  strip(page).get_by_role("button", name="Delete 2 rooms").click()
  page.locator(f'{SEVERAL} [data-act="ok"]').click()
  expect(page.locator(".nk-outcome-said")).to_have_text("Deleting new, ops")
  expect(page.locator(SEVERAL)).to_have_count(0)
  expect(page.locator(f"{AT} .nk-data-table .nk-state-chip")).to_have_text(["Ready", "Deleting", "Deleting", "Opening", "Failed"])
  # Nothing more is asked of one that goes.
  expect(box(page, "ops")).to_have_count(0)
  stand.items["rooms"] = [each for each in stand.items["rooms"] if "deletionTimestamp" not in each["metadata"]]
  names_are(page, expect, ["billing", "payments", "research"])


def test_a_room_made_again_since_it_was_ticked_is_not_deleted(lists_page):
  opened, expect = lists_page
  page, stand = rooms.opened_at(opened, DESKTOP)
  for name in ("new", "ops"):
    box(page, name).check()
  strip(page).get_by_role("button", name="Delete 2 rooms").click()
  stand.named("rooms", "ops")["metadata"]["uid"] = "uid-ops-again"
  asks = page.locator(SEVERAL)
  asks.locator('[data-act="ok"]').click()
  expect(asks.locator(".project-delete-line")).to_have_text(["Deleted", "It changed meanwhile."])
  assert stand.sent == ["rooms/new"]


def test_a_reef_beside_its_item_and_one_on_the_table_are_each_drawn_right_with_no_reload(lists_page):
  """One module draws both: from Rooms to the scm Reef's Mirrors, and back."""
  opened, expect = lists_page
  page, _ = rooms.opened_at(opened, DESKTOP, may="get apply delete")
  page.evaluate("() => { window.__same = true; }")
  scm = page.locator("nereus-reef-screen:visible")
  for _ in range(2):
    names_are(page, expect, NAMES)
    expect(page.locator(f"{AT} > .nk-split")).to_have_attribute("data-list", "table")
    expect(page.locator(f"{AT} .nk-pane-item")).to_be_hidden()
    link(page, "ops").click()
    expect(page.locator(f'{AT} .nk-itab-head [data-act="edit"]')).to_be_visible()
    page.evaluate("() => { location.hash = '#/scm/mirrors'; }")
    expect(scm.locator(".nk-pane-row-name")).to_have_text(["billing", "legacy", "reports", "storefront"])
    expect(scm.locator("> .nk-split")).to_have_attribute("data-panes", "two")
    expect(scm.locator("> .nk-split")).not_to_have_attribute("data-list", re.compile("."))
    expect(scm.locator(".nk-data-table")).to_have_count(0)
    # Its first item is open beside the list, with its own head and buttons, and the shell has none of them.
    expect(scm.locator(".nk-item-title")).to_be_visible()
    expect(scm.locator(".nk-item-title")).to_contain_text("billing")
    expect(scm.locator(".nk-item-bar")).to_be_visible()
    expect(page.locator("#shell-commands")).to_be_hidden()
    expect(page.locator("#app-step")).to_be_hidden()
    expect(page.locator("#app-back")).to_be_hidden()
    expect(page.locator("#reef-tabs [data-own]:visible")).to_have_count(2)
    page.evaluate("() => { location.hash = '#/rooms/rooms'; }")
  names_are(page, expect, NAMES)
  page.wait_for_function("() => window.__same === true", timeout=5000)


def test_a_room_opened_cold_comes_back_to_the_table(lists_page):
  opened, expect = lists_page
  page, _ = rooms.opened_at(opened, DESKTOP, "rooms/ops")
  page.reload()
  expect(page.locator("#app-title")).to_have_text("ops")
  expect(page.locator("#app-step").get_by_role("status")).to_have_text("3 of 5")
  page.locator("#app-back").click()
  names_are(page, expect, NAMES)
  expect(link(page, "ops")).to_be_focused()


def test_a_room_deleted_elsewhere_gives_its_place_to_the_table(lists_page):
  opened, expect = lists_page
  page, stand = rooms.opened_at(opened, DESKTOP, "rooms/ops")
  stand.items["rooms"] = [each for each in stand.items["rooms"] if each["metadata"]["name"] != "ops"]
  rooms.read_again(page)
  names_are(page, expect, [each for each in NAMES if each != "ops"])
  expect(page.locator(".nk-snack")).to_contain_text("There is no room ops")
  expect(heads(page).first).to_be_focused()


def test_watch_live_takes_the_room_s_screen_and_gives_it_back(lists_page):
  room = live.opened_room(lists_page, DESKTOP)
  page, expect = room.page, room.expect
  rooms.watch(page)
  view = page.locator(f"{AT} .nk-room-live")
  expect(view).to_be_visible()
  # It has the whole pane: the room's cards, its buttons, its neighbours and the kinds' tabs step aside.
  expect(page.locator(f"{AT} .nk-item-body")).to_be_hidden()
  for shell in ("#shell-commands", "#app-step", "#reef-tabs"):
    expect(page.locator(shell)).to_be_hidden()
  expect(page.locator("#app-title")).to_have_text("ops")
  expect(page.locator("#app-back")).to_have_attribute("aria-label", "Back to ops")
  view.locator('[data-role="full"]').click()
  expect(page.locator("html")).to_have_attribute("data-full", "")
  # A reload opens the same view, whole; each step of Back leaves one thing.
  page.reload()
  expect(page.locator("html")).to_have_attribute("data-full", "")
  expect(view).to_be_visible()
  page.go_back()
  expect(page.locator("html")).not_to_have_attribute("data-full", "")
  expect(view).to_be_visible()
  page.go_back()
  expect(view).to_have_count(0)
  expect(page.locator(rooms.WATCH)).to_be_visible()
  expect(page).to_have_url(re.compile(r"#/rooms/rooms/ops\?tab=messages$"))


def test_the_table_speaks_portuguese(lists_page):
  opened, expect = lists_page
  page, _ = rooms.opened_at(opened, DESKTOP)
  rooms.in_portuguese(page)
  expect(heads(page)).to_have_text(["Nome", "Dono", "Mensagens guardadas", "Guarda no máximo", "Estado"])
  for name in ("new", "ops"):
    box(page, name).check()
  expect(strip(page).get_by_role("button", name="Apagar: 2 salas")).to_be_visible()
  strip(page).get_by_role("button", name="Apagar: 2 salas").click()
  expect(page.locator(SEVERAL).get_by_role("heading")).to_have_text("Apagar 2 salas?")


def test_a_link_to_another_kind_and_back_finds_the_list_as_it_was_left(lists_page):
  """NV7: the entry of each kind keeps its own table, the filter too."""
  opened, expect = lists_page
  page, _ = rooms.opened_at(opened, DESKTOP, "roomsessions")
  ops = next(each for each in rooms.SESSION_NAMES if each.startswith("ops"))
  heads(page).first.click()
  names_are(page, expect, sorted(rooms.SESSION_NAMES, reverse=True))
  at = page.locator(f"{AT} .nk-data-table")
  column_filter.typed(at, "Name", "ops")
  names_are(page, expect, [ops])
  link(page, ops).click()
  page.locator(f"{AT} a.nk-row", has_text="room/ops").click()
  expect(page).to_have_url(re.compile("#/rooms/rooms/ops$"))
  expect(page.locator("#app-title")).to_have_text("ops")
  page.go_back()
  expect(page.locator("#app-title")).to_have_text(ops)
  expect(page.locator("#app-step")).to_contain_text("1 of 1")
  page.go_back()
  names_are(page, expect, [ops])
  column_filter.kept(at, expect, "Name", "ops")
  expect(page.locator(f"{AT} .nk-data-table th[aria-sort='descending']")).to_have_text("Name")
  # Each kind has its own filters.
  page.locator("#reef-tabs [data-own]", has_text="Rooms").click()
  names_are(page, expect, NAMES)
  column_filter.kept(at, expect, "Name", None)


def test_a_contract_that_changes_leaves_one_new_and_one_display_options(lists_page):
  opened, expect = lists_page
  page, _ = rooms.at_place(opened, DESKTOP, {rooms.SHOP["id"]: True}, rooms.SHOP)
  made = page.locator(f'{AT} [data-role="new-create"]')
  expect(made).to_have_count(1)
  heads(page).first.click()
  page.locator(AT).evaluate("(el) => el.revise({ ...el.reef, kinds: el.reef.kinds.map((kind) => ({ ...kind, facts: kind.facts.slice(0, 1) })) })")
  expect(heads(page)).to_have_text(["Name", "Owner", "State"])
  expect(made).to_have_count(1)
  expect(page.locator(f'{AT} [data-act="display"]')).to_have_count(1)
  # The sort goes on.
  names_are(page, expect, NAMES[::-1])


@pytest.mark.parametrize("away", ["#/scm/mirrors", "#/rooms/peers", "#/rooms/rooms/ops", None])
def test_the_question_of_several_opens_only_over_the_table_it_was_asked_from(lists_page, away):
  """The owners' paths are read first, once for all of them."""
  opened, expect = lists_page
  page, _ = rooms.opened_at(opened, DESKTOP)
  for name in NAMES[:3]:
    box(page, name).check()
  page.locator(AT).evaluate("(el) => { window.__trees = []; el.ownersNow = () => new Promise((done) => window.__trees.push(() => done({}))); }")
  strip(page).get_by_role("button", name="Delete 3 rooms").click()
  page.wait_for_function("() => window.__trees.length > 0", timeout=5000)
  if away:
    page.evaluate("(hash) => { location.hash = hash; }", away)
    expect(page.locator("nereus-reef-screen:visible .nk-split:not([data-loading])")).to_be_visible()
  page.evaluate("() => window.__trees[0]()")
  if away:
    # Past the moment the read is given too.
    page.wait_for_timeout(1300)
  expect(page.locator(SEVERAL)).to_have_count(0 if away else 1)
  page.wait_for_function("() => window.__trees.length === 1", timeout=5000)


@pytest.mark.parametrize("may", [True, False])
def test_no_checkbox_and_no_strip_show_before_can_i_answers(lists_page, may):
  opened, expect = lists_page
  page, _ = rooms.opened_at(opened, DESKTOP)
  held = []

  def ask(route):
    if route.request.post_data_json["verb"] == "delete":
      held.append(route)
    else:
      route.fulfill(status=200, json={"allowed": False})

  page.route(f"**{deletes.CAN_I}", ask)
  page.reload()
  names_are(page, expect, NAMES)
  shown = page.locator(f"{AT} .nk-data-table").locator(".nk-data-table-tick:visible, .nk-data-table-strip:visible")
  expect(shown).to_have_count(0)
  top = link(page, "ops").bounding_box()
  page.wait_for_timeout(300)
  assert len(held) == 3
  expect(shown).to_have_count(0)
  for route in held:
    route.fulfill(status=200, json={"allowed": may})
  known(page)
  # The page's checkbox, a row's each, and the strip; for who may, no row moved.
  expect(shown).to_have_count(len(NAMES) + 2 if may else 0)
  if may:
    holds(page, """(screen, top) => screen.querySelector('.nk-data-table a[data-id="ops"]').getBoundingClientRect().top === top""", top["y"])


@pytest.mark.parametrize("size", [PHONE, DESKTOP])
def test_who_may_not_list_is_offered_no_new_at_any_width(lists_page, size):
  """A kind the person may not see offers none (#mayCreate), on a phone as on a desktop: the table hides nothing they had."""
  opened, expect = lists_page
  page, stand = rooms.at_place(opened, size, {rooms.SHOP["id"]: True}, rooms.SHOP, reads=(403, rooms.reefs.FORBIDDEN))
  expect(page.locator(f"{AT} .nk-empty-title")).to_have_text("You have no access to Rooms here.")
  page.wait_for_timeout(500)
  expect(page.locator(rooms.PLUS)).to_have_count(0)
  stand.reads = None
  rooms.read_again(page)
  expect(page.locator(rooms.PLUS)).to_have_count(1)


# Whether every cell of the table shows whole, but for the one whose title is given.
WHOLE = """(screen, but) => [...screen.querySelectorAll(".nk-data-table tbody td:not([data-tick])")]
  .every((each) => each.title === but || !each.offsetWidth || each.scrollWidth <= each.clientWidth)"""


@pytest.mark.parametrize("size", [TABLET, DESKTOP])
def test_a_column_is_as_wide_as_what_it_holds_and_a_long_name_gives_way(lists_page, size):
  opened, expect = lists_page
  page, stand = rooms.at_place(opened, size, {}, rooms.SHOP)
  names_are(page, expect, NAMES)
  cells = page.locator(f"{AT} .nk-data-table tbody td:not([data-tick])")
  expect(cells.filter(has_text="project/acme/billing").first).to_be_visible()
  holds(page, WHOLE, "")
  holds(page, "(screen) => screen.querySelector('.nk-data-table th[data-tick]').offsetWidth <= 50")
  # One long name takes its share alone: it is cut, whole in its title, and the owners still show.
  long = "a-room-" + "with-a-very-long-name-" * 9
  stand.items["rooms"][0]["metadata"]["name"] = long
  rooms.read_again(page)
  name = link(page, long)
  expect(name).to_be_visible()
  expect(name).to_have_css("text-overflow", "ellipsis")
  holds(page, "(screen, long) => { const name = screen.querySelector(`.nk-data-table a[data-id=\"${long}\"]`); return name.scrollWidth > name.clientWidth; }", long)
  expect(cells.first).to_have_attribute("title", long)
  holds(page, WHOLE, long)
  holds(page, """(screen) => [screen.querySelector(".nk-data-table-scroll"), document.documentElement].every((each) => each.scrollWidth <= each.clientWidth)""")


def test_a_table_brought_back_with_a_tick_has_the_order_its_header_says(lists_page):
  """The rows keep their order while one is ticked: the order of the table as it was left, not of what it showed since."""
  opened, expect = lists_page
  page, _ = rooms.opened_at(opened, DESKTOP)
  box(page, "ops").check()
  names_are(page, expect, NAMES)
  page.locator('#reef-tabs [data-own="peers"]').click()
  names_are(page, expect, rooms.PEER_NAMES)
  page.locator('#reef-tabs [data-own="rooms"]').click()
  heads(page).filter(has_text="State").click()
  expect(page.locator(f"{AT} .nk-data-table a[data-kind]")).not_to_have_text(NAMES)
  page.go_back()
  names_are(page, expect, rooms.PEER_NAMES)
  page.go_back()
  expect(page.locator(f"{AT} .nk-data-table th[aria-sort='ascending']")).to_have_text("Name")
  names_are(page, expect, NAMES)
  expect(box(page, "ops")).to_be_checked()
