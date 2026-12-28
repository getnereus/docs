"""The Environments list as the owner approved it (#3586, the mockup docs/specs/0017-user-onboarding/project-picker-v2.html,
envsScreen and swipeRow) in the real portal (index.html, app.js, environments.js, listrow.js, app.css) on a stand-in API:
on a phone rows of 48 px whose second line says only what the Environment serves and when it expires, eight of them on one
screen; each row's Edit and Delete behind a swipe, a long press or, from 600 px, a hover, an expired one's Delete alone;
the search and the filters gone while an item takes the phone's screen; and a poll that never redraws a row under a finger
nor loses an open swipe or menu. Skips when there is no browser."""
import datetime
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

ENV = "/v1/environment/environments"
PHONE = (390, 844)
TABLET = (768, 1024)
DESK = (1440, 900)
ROWS = "#env-rows .nk-swipe"


def ago(**time):
  return (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(**time)).strftime("%Y-%m-%dT%H:%M:%SZ")


def eight_live():
  """Eight live Environments and an expired one: one serves two Projects, the first not in the person's tree, one is its Organization's, one expires."""
  found = navigation.ENVIRONMENTS
  live = [*found[ENV][1]["items"], *[navigation.environment(f"extra-{at}") for at in range(4)]]
  live = [{**each, "spec": {"owner": {"kind": "Organization", "name": "acme"}, "serves": [{"kind": "Project", "id": "prj-hidden"}, {"kind": "Project", "id": "shop"}]}}
          if each["metadata"]["name"] == "staging" else each for each in live]
  items = [*live, navigation.environment("demo", "Expired", expiresAt=ago(hours=3, minutes=5))]
  api = navigation.desktop_api({**found, ENV: (200, {"items": items})})
  names = [each["metadata"]["name"] for each in items]
  return {**api, **{f"{ENV}/{each['metadata']['name']}": (200, {"object": each, "deployers": None}) for each in items},
          **{f"DELETE {ENV}/{name}": (200, {"result": "deleted"}) for name in names}}


def listed(opened, size=PHONE, **more):
  page = navigation.environments(navigation.home(opened([], width=size[0], height=size[1], api=eight_live(), **more)))
  page.locator("#env-attention .nk-pane-row").first.wait_for()
  return page


def box_of(name):
  return f'{ROWS}[data-key="{name}"]'


def acts(page, name):
  return page.locator(f"{box_of(name)} .nk-swipe-act")


def press(page, name, right=60):
  box = page.locator(box_of(name)).bounding_box()
  x, y = box["x"] + box["width"] - right, box["y"] + box["height"] / 2
  page.mouse.move(x, y)
  page.mouse.down()
  return x, y


def swipe(page, name):
  x, y = press(page, name)
  for step in range(1, 9):
    page.mouse.move(x - 160 * step / 8, y + 2)
  page.mouse.up()


def long_press(page, name):
  press(page, name, right=200)
  page.locator(".nk-menu").wait_for()
  page.mouse.up()


def poll(page, *names):
  """The next poll, 31 s on, whose answer holds only these names when given; back once its read is drawn or held."""
  if names:
    code, body = page.stand.api[ENV]
    page.stand.api[ENV] = (code, {"items": [each for each in body["items"] if each["metadata"]["name"] in names]})
  with page.expect_response(lambda answer: answer.url.endswith(ENV)):
    page.clock.fast_forward(31000)
  page.wait_for_timeout(300)


def meta(page, name):
  return page.locator(f"{box_of(name)} .nk-pane-row-meta")


def test_eight_live_environments_fit_a_phone_s_screen_in_rows_of_48_px(portal_page):
  opened, expect = portal_page
  page = listed(opened)
  rows = page.locator("#env-rows .nk-pane-row")
  expect(rows).to_have_count(8)
  # Each whole inside the list, unscrolled; what is left to scroll is the round +'s room under the last one (#3237).
  for at in range(8):
    expect(rows.nth(at)).to_have_css("height", "48px")
    expect(rows.nth(at)).to_be_in_viewport(ratio=1)
  navigation.shot(page, "environments-list-phone")


def test_the_second_line_says_what_it_serves_and_when_it_expires_and_nothing_else(portal_page):
  opened, expect = portal_page
  page = listed(opened)
  expect(meta(page, "shop-dev")).to_have_text("project/shop · never expires")
  expect(meta(page, "pr-2291")).to_have_text("project/shop · expires in 2d")
  expect(meta(page, "staging")).to_have_text("project/shop +1 · never expires")
  expect(meta(page, "billing-dev")).to_have_text("organization/acme · never expires")
  expect(meta(page, "staging")).to_have_attribute("title", "project/shop +1 · never expires")
  page.locator('#env-chips [data-filter="expired"]').click()
  expect(meta(page, "demo")).to_have_text("project/shop · ended 3h ago")


def test_the_second_line_and_the_actions_in_portuguese(portal_page):
  opened, expect = portal_page
  page = listed(opened, locale="pt-BR")
  expect(meta(page, "shop-dev")).to_have_text("project/shop · nunca expira")
  expect(meta(page, "pr-2291")).to_have_text("project/shop · expira em 2d")
  expect(acts(page, "shop-dev")).to_have_text(["Editar", "Apagar"])
  page.locator('#env-chips [data-filter="expired"]').click()
  expect(meta(page, "demo")).to_have_text("project/shop · terminou há 3h")


def test_the_expired_ones_show_and_count_only_behind_their_chip(portal_page):
  opened, expect = portal_page
  page = listed(opened)
  expect(page.locator("#env-chips [data-filter] .nk-chip-count")).to_have_text(["8", "2", "6", "1"])
  expect(page.locator(box_of("demo"))).to_have_count(0)
  page.locator('#env-chips [data-filter="expired"]').click()
  expect(page.locator(ROWS)).to_have_count(1)
  expect(page.locator(box_of("demo"))).to_be_visible()


def test_a_swipe_shows_edit_and_delete_and_an_expired_one_only_delete(portal_page):
  opened, expect = portal_page
  page = listed(opened)
  expect(page.locator("#env-rows .nk-pane-row-more")).to_have_count(0)
  swipe(page, "staging")
  expect(page.locator(box_of("staging"))).to_have_attribute("data-open", "")
  expect(acts(page, "staging")).to_have_text(["Edit", "Delete"])
  expect(acts(page, "staging").last).to_have_attribute("data-danger", "")
  # The swipe's own release opens nothing, and one row is open at a time.
  expect(page.locator("#env-one")).to_be_hidden()
  swipe(page, "shop-dev")
  expect(page.locator(f"{ROWS}[data-open]")).to_have_count(1)
  page.locator('#env-chips [data-filter="expired"]').click()
  swipe(page, "demo")
  expect(acts(page, "demo")).to_have_text(["Delete"])


def test_a_long_press_opens_the_same_actions_in_the_menu(portal_page):
  opened, expect = portal_page
  page = listed(opened)
  long_press(page, "staging")
  expect(page.locator(".nk-menu .nk-menu-item")).to_have_text(["Edit", "Delete"])
  expect(page.locator("#env-one")).to_be_hidden()
  page.locator(".nk-menu .nk-menu-item", has_text="Edit").click()
  expect(page.locator(".nk-sheet .nk-sheet-title")).to_have_text("Edit staging")


def test_the_swiped_actions_run_the_item_s_own_flows_and_cancel_gives_the_focus_back_to_the_row(portal_page):
  opened, expect = portal_page
  page = listed(opened)
  swipe(page, "staging")
  acts(page, "staging").first.click()
  expect(page.locator(".nk-sheet .nk-sheet-title")).to_have_text("Edit staging")
  page.locator('.nk-sheet [data-act="cancel"]').click()
  expect(page.locator(f"{box_of('staging')} > .nk-pane-row")).to_be_focused()
  swipe(page, "billing-dev")
  acts(page, "billing-dev").last.click()
  dialog = page.locator(".nk-dialog")
  expect(dialog.locator(".nk-dialog-title")).to_have_text("Delete billing-dev?")
  dialog.locator('[data-act="cancel"]').click()
  expect(page.locator(f"{box_of('billing-dev')} > .nk-pane-row")).to_be_focused()
  assert not [each for each in page.stand.asked if each.startswith("DELETE")]
  swipe(page, "billing-dev")
  acts(page, "billing-dev").last.click()
  dialog.locator('[data-act="ok"]').click()
  # The delete ends in the outcome that fills its dialog (#4471), said once more to a screen reader.
  expect(dialog.locator('.nk-outcome[data-kind="saved"]')).to_have_accessible_name("billing-dev deleted")
  expect(page.locator(".nk-outcome-said[role=status]")).to_have_text("billing-dev deleted")
  assert f"DELETE {ENV}/billing-dev" in page.stand.asked


@pytest.mark.parametrize("size", [TABLET, DESK])
def test_from_600_px_a_hover_or_the_focus_shows_the_actions(portal_page, size):
  opened, expect = portal_page
  page = listed(opened, size)
  act = acts(page, "staging").first
  page.mouse.move(1, 1)
  expect(act).not_to_be_in_viewport()
  page.locator(box_of("staging")).hover()
  expect(act).to_be_in_viewport(ratio=1)
  navigation.shot(page, f"environments-list-{size[0]}")
  page.mouse.move(1, 1)
  expect(act).not_to_be_in_viewport()
  page.locator(f"{box_of('staging')} > .nk-pane-row").focus()
  expect(act).to_be_in_viewport(ratio=1)
  page.keyboard.press("Tab")
  expect(act).to_be_focused()
  page.keyboard.press("Enter")
  expect(page.locator(".nk-sheet .nk-sheet-title")).to_have_text("Edit staging")


def test_the_wide_list_keeps_its_columns_over_its_cells(portal_page):
  opened, expect = portal_page
  page = listed(opened, TABLET)
  expect(page.locator("#env-cols [role=columnheader]")).to_have_text(["Name", "Serves", "Expires", "Status"])
  left = "nodes => nodes.map((node) => Math.round(node.getBoundingClientRect().left))"
  heads = page.locator("#env-cols [role=columnheader]").evaluate_all(left)
  cells = page.locator(f"{box_of('staging')} > .nk-pane-row > :not(.nk-pane-row-tile)").evaluate_all(left)
  assert heads == cells
  page.locator('#env-chips [data-filter="expired"]').click()
  expect(page.locator(f"{box_of('demo')} .env-cell").nth(1)).to_have_text("3h ago")


def test_a_phone_draws_no_search_nor_filters_while_an_item_takes_the_screen(portal_page):
  opened, expect = portal_page
  page = listed(opened)
  tools = page.locator("#environments").locator('input[type="search"], .nk-chip, [aria-label*="filter" i]').locator("visible=true")
  expect(tools.first).to_be_visible()
  page.locator(f"{box_of('staging')} > .nk-pane-row").click()
  expect(page.locator("#env-head")).to_be_visible()
  expect(tools).to_have_count(0)
  expect(page.locator("#app-bar").locator('[aria-label*="filter" i]').locator("visible=true")).to_have_count(0)


def test_a_poll_waits_for_the_row_under_a_finger(portal_page):
  opened, expect = portal_page
  page = listed(opened, clock=True)
  row = page.locator(box_of("staging"))
  x, y = press(page, "staging")
  page.mouse.move(x - 60, y)
  page.mouse.move(x - 150, y)
  row.evaluate("node => { node.dataset.old = ''; }")
  # pr-2291, over it, is gone from the answer: drawn now, the row would move up.
  poll(page, "shop-dev", "staging", "billing-dev")
  expect(row).to_have_attribute("data-old", "")
  expect(page.locator(ROWS)).to_have_count(8)
  page.mouse.up()
  expect(page.locator(ROWS)).to_have_count(3)
  expect(row).to_have_attribute("data-open", "")


def test_a_tap_held_across_a_poll_still_opens_its_row(portal_page):
  opened, expect = portal_page
  page = listed(opened, clock=True)
  held = []
  page.route(f"**{ENV}", held.append)
  with page.expect_request(lambda request: request.url.endswith(ENV)):
    page.clock.fast_forward(31000)
  code, body = page.stand.api[ENV]
  page.stand.api[ENV] = (code, {"items": [each for each in body["items"] if each["metadata"]["name"] != "pr-2291"]})
  for _ in range(40):
    if held:
      break
    page.wait_for_timeout(25)
  press(page, "staging", right=200)
  held[0].continue_()
  page.wait_for_timeout(250)
  page.mouse.up()
  expect(page.locator("#env-name")).to_have_text("staging")
  expect(page.locator(".nk-menu")).to_have_count(0)


def test_a_poll_keeps_an_open_swipe_and_a_poll_with_no_change_touches_no_row(portal_page):
  opened, expect = portal_page
  page = listed(opened, clock=True)
  swipe(page, "staging")
  row = page.locator(box_of("staging"))
  row.evaluate("node => { node.dataset.old = ''; }")
  poll(page)
  expect(row).to_have_attribute("data-old", "")
  expect(row).to_have_attribute("data-open", "")
  poll(page, "staging", "billing-dev")
  expect(page.locator(ROWS)).to_have_count(2)
  expect(row).to_have_attribute("data-open", "")
  expect(acts(page, "staging").first).to_be_in_viewport(ratio=1)


def test_a_poll_keeps_an_open_menu_whose_pick_still_gives_the_focus_back(portal_page):
  opened, expect = portal_page
  page = listed(opened, clock=True)
  page.locator(f"{box_of('staging')} > .nk-pane-row").focus()
  page.locator(box_of("staging")).click(button="right")
  expect(page.locator(".nk-menu")).to_be_visible()
  poll(page, "staging", "billing-dev")
  expect(page.locator(ROWS)).to_have_count(2)
  expect(page.locator(".nk-menu .nk-menu-item")).to_have_text(["Edit", "Delete"])
  page.locator(".nk-menu .nk-menu-item", has_text="Delete").click()
  expect(page.locator(".nk-dialog-title")).to_have_text(re.compile("staging"))
  page.locator('.nk-dialog [data-act="cancel"]').click()
  expect(page.locator(f"{box_of('staging')} > .nk-pane-row")).to_be_focused()


@pytest.mark.parametrize("act, box", [("Edit", ".nk-sheet"), ("Delete", ".nk-dialog")])
def test_a_poll_under_an_open_dialog_still_gives_the_focus_back_to_the_row(portal_page, act, box):
  opened, expect = portal_page
  page = listed(opened, clock=True)
  swipe(page, "staging")
  acts(page, "staging").filter(has_text=act).click()
  expect(page.locator(box)).to_be_visible()
  poll(page, "staging", "billing-dev")
  expect(page.locator(ROWS)).to_have_count(2)
  page.locator(f'{box} [data-act="cancel"]').click()
  expect(page.locator(f"{box_of('staging')} > .nk-pane-row")).to_be_focused()


def test_a_poll_keeps_the_focus_on_the_row(portal_page):
  opened, expect = portal_page
  page = listed(opened, DESK, clock=True)
  row = page.locator(f"{box_of('staging')} > .nk-pane-row")
  row.focus()
  poll(page, "shop-dev", "staging")
  expect(page.locator(ROWS)).to_have_count(2)
  expect(row).to_be_focused()
