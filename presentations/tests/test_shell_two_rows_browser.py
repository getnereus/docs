"""The shell's two rows from 840 px (#4691, the mockup docs/specs/portal-pattern/desktop-table.html) in the real portal: the top bar
says where the person is (the context, the way back, the path, the opened item's name and its stepper) with the search at its right,
and the row under it holds the tabs and the item's buttons. With Projects three levels deep and the longest names the parents go
behind the fold, then the path is cut, and the menu button and the item's name stay in sight. Under 840 px nothing of it shows."""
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


contract = load("contract_browser", HERE / "test_portal_screen_contract_browser.py")
roles = load("roles_browser", HERE / "test_roles_browser.py")
projects = load("projects_browser", HERE / "test_projects_browser.py")
org, baseline = roles.org, roles.baseline
reefs = load("reef_screen_browser", HERE / "test_reef_screen_browser.py")
still_page, portal_page, lists_page = roles.still_page, contract.portal_page, reefs.lists_page
DESK = roles.DESK
ITEM = "shop-checkout-incident-escalation-service-level-1"
assert len(ITEM) == 49
DEEP = [(org.PAY, "payments-and-settlements-of-every-region"), (org.API, "payments-partners-integration")]


# Three Projects with long names, each under the one before, the last of any name.
def deep_projects(name):
  found = org.copy.deepcopy([*org.PROJECTS, *org.SUBPROJECTS])
  for project in found:
    project["spec"]["name"] = {**dict(DEEP), org.HOOKS: name}.get(project["metadata"]["name"], project["spec"]["name"])
  return found


def opened_item(opened, size, name=ITEM, active=None, project=ITEM, menu=None):
  """A screen whose item has its name in the top bar and its buttons in the shell's row, as one that is not in tabs has (every opened
  item of the portal's own on a table is in tabs: #4868, #4869). active: the active Project, named project, under two of long names."""
  kept = {"nereus.project": org.json.dumps({org.ORG: active} if active else {}), **({"nereus.menu": menu} if menu else {})}
  person = {**contract.navigation.ANA, "organizations": [{"id": org.ORG, "name": "example", "teams": []}]}
  api = {**contract.navigation.desktop_api(), "/v1/tenancy/organizations": (200, {"items": [{"metadata": {"name": org.ORG}, "spec": {"name": "example"}}]}),
         "/v1/tenancy/projects": (200, {"items": deep_projects(project)})}
  page = opened([contract.fixture(), contract.navigation.TIDE], width=size[0], height=size[1], person=person, api=api,
                script=f"for (const [key, value] of Object.entries({org.json.dumps(kept)})) {{ localStorage.setItem(key, value); }}")
  page.locator("#tabs[data-ready]").wait_for(state="attached")
  # Its boxes are measured: nothing is still on its way.
  page.emulate_media(reduced_motion="reduce")
  if menu:
    # Under 1000 px the menu has a choice of its own: the page's own way sets the one of this width.
    page.evaluate("(menu) => window.nereusNav.pin(menu)", menu)
    page.wait_for_function("(menu) => window.nereusNav.place() === menu && document.documentElement.dataset.menu === menu", arg=menu)
  page.evaluate("() => { window.location.hash = '#/fixture/fixture'; }")
  page.locator("nereus-fixture .declare").wait_for()
  page.evaluate(DECLARES, name)
  return page


def box(page, selector):
  found = page.locator(selector).bounding_box()
  assert found, f"{selector} is not in sight"
  return found


# What of the bar passes its edge, or lies over the piece before it, as a person sees it.
CROWDED = """() => {
  const bar = document.getElementById("app-bar").getBoundingClientRect();
  const shown = [...document.querySelectorAll("#app-bar .context-part, #app-back, #app-subtitle, #app-title, #app-step, #env-wall-open, #jump-open")].filter((each) => each.checkVisibility());
  const boxes = shown.map((each) => [each.id || each.dataset.kind, each.getBoundingClientRect()]).sort((a, b) => a[1].left - b[1].left);
  return boxes.flatMap(([name, at], index) => [
    ...(at.left < bar.left - 1 || at.right > bar.right + 1 ? [`${name} passes the bar`] : []),
    ...(index && at.left < boxes[index - 1][1].right - 6 ? [`${name} over ${boxes[index - 1][0]}`] : []),
  ]);
}"""


def test_an_opened_item_has_two_rows_over_it_and_one_h1(portal_page):
  opened, expect = portal_page
  page = opened_item(opened, DESK, "auditor")
  expect(page.get_by_role("heading", level=1)).to_have_text(["auditor"])
  expect(page.locator("#app-back")).to_have_accessible_name("All requests")
  # One row: the context, the way back, the path, the name, the stepper and the search, from left to right.
  expect(page.locator("#app-step")).to_be_visible()
  pieces = [box(page, f"#{each}") for each in ("context-crumb", "app-back", "app-subtitle", "app-title", "app-step", "jump-open")]
  assert all(one["x"] + one["width"] <= two["x"] + 6 for one, two in zip(pieces, pieces[1:]))
  bar = box(page, "#app-bar")
  assert bar["height"] == pytest.approx(56, abs=1) and all(bar["y"] <= each["y"] and each["y"] + each["height"] <= bar["y"] + bar["height"] for each in pieces)
  # The item's tabs and then its buttons are the row under it.
  expect(page.locator("#shell-commands .nk-bar-button:visible")).to_have_text(["Edit", "Show the logs", "Delete", "Show YAML", "Command"])
  assert box(page, "#shell-row")["y"] == pytest.approx(bar["y"] + bar["height"], abs=1)
  assert box(page, "#reef-tabs")["x"] < box(page, "#shell-commands")["x"]


def test_an_opened_project_has_no_row_under_the_bar_and_says_its_name_once(still_page):
  """Its tabs and its buttons are its own pane's (#4869): of the bar it has the way back, previous and next, refresh and Commands."""
  opened, expect = still_page
  page = projects.opened_on(opened, roles.roles_stand(), DESK)
  expect(page.get_by_role("heading", level=1)).to_have_text(["Projects"])
  page.locator(f'#projects-rows a[data-id="{org.API}"]').click()
  expect(page.get_by_role("heading", level=1)).to_have_text(["payments-api"])
  expect(page.locator("#app-back")).to_have_accessible_name("All Projects")
  expect(page.locator("#app-title")).to_be_hidden()
  expect(page.locator("#app-step")).to_be_visible()
  expect(page.locator("#reef-tabs")).to_be_hidden()
  expect(page.locator("#shell-commands")).to_be_hidden()


# A screen, a list or an opened item, and what the page's one h1 says there: by the fixture that serves it.
CORE = [("#/organizations", "example"), (f"#/organizations/open/{org.ORG}", "example"), ("#/projects", "Projects"), (f"#/projects/projects/{org.PAY}", "payments"),
        ("#/teams", "administrators"), (f"#/teams/teams/{org.PAYMENTS}", "payments"), ("#/users", "bruno"), ("#/users/bruno", "bruno"), ("#/roles", "Roles")]
PORTAL = [("#/status", "flux"), ("#/environments", "shop-dev"), ("#/environments/shop-dev", "shop-dev"), ("#/profile/preferences", "Preferences"),
          ("presentations", "Presentations"), ("ideas", "Tide")]
REEF = [("#/scm/mirrors", None), ("#/scm/connections", None)]
SCREENS = [(kind, *each) for kind, group in (("still_page", CORE), ("portal_page", PORTAL), ("lists_page", REEF)) for each in group]


@pytest.mark.parametrize("served, route, title", SCREENS, ids=[route for _, route, _ in SCREENS])
def test_every_screen_has_one_h1(request, served, route, title):
  opened, expect = request.getfixturevalue(served)
  if served == "still_page":
    page = opened(roles.roles_stand() if route == "#/roles" else roles.users.users_stand(), DESK, "light", org.NOW, route)
  elif served == "portal_page":
    page = opened([*contract.navigation.PRESENTATIONS, contract.navigation.TIDE], width=DESK[0], height=DESK[1], api=contract.navigation.desktop_api())
    page.locator("#tabs[data-ready]").wait_for(state="attached")
    if route.startswith("#"):
      page.evaluate("(route) => { window.location.hash = route; }", route)
    else:
      contract.navigation.through_the_menu(page, route)
  else:
    page = reefs.at(opened, DESK, route)
  bar = page.locator("#app-title")
  if title:
    expect(bar).to_have_text(title)
  # Past what the first paint shows: the screen's own content is drawn.
  page.locator(".nk-split:visible:not([data-loading]), nereus-presentations-drive:visible, nereus-tide:visible").first.wait_for()
  expect(page.get_by_role("heading", level=1)).to_have_count(1)
  # An item in tabs says its name in its own header, and the top bar's is hidden while it is open (#4869).
  expect(page.get_by_role("heading", level=1).and_(bar)).to_have_count(0 if route.startswith("#/projects/projects/") else 1)


def test_no_module_of_a_screen_draws_an_h1():
  """The screens the test above does not open, by their source: the page's one h1 is the top bar's. One piece has its own: an item
  in tabs says its name in its header, and the top bar's is hidden while it is open (#4867, test_item_tabs_browser.py counts one)."""
  root = HERE.parents[2] / "controllers"
  modules = [*root.glob("*/ui/**/*.js"), *(root / "nereus-portal" / "static").glob("*.js")]
  assert len(modules) > 50
  assert [str(each.relative_to(root)) for each in modules if re.search(r"""<h1\b|["'`]h1["'`]\s*,""", each.read_text())] == [
    "nereus-portal/static/item-tabs.js"]


def test_a_read_that_takes_the_focused_button_leaves_the_focus_in_the_row(portal_page):
  """What the screen declares next has no Edit: the focus is on the row's first button, never on nothing."""
  opened, expect = portal_page
  page = contract.on_fixture(opened)
  page.evaluate(DECLARES, "trial-env-1702")
  commands = page.locator("#shell-commands")
  commands.get_by_role("button", name="Edit").focus()
  page.evaluate("""document.querySelector("nereus-fixture").dispatchEvent(new CustomEvent("nereus-heading", { bubbles: true, detail: {
    title: "trial-env-1702", back: "All requests", list: "table", commands: [{ id: "delete", label: "Delete", icon: "delete", danger: true }, { id: "command", label: "Command", icon: "terminal" }] } }))""")
  expect(commands.get_by_role("button", name="Edit")).to_have_count(0)
  expect(commands.locator("[data-act]:visible").first).to_be_focused()


def test_with_no_button_left_the_focus_is_on_the_way_back(portal_page):
  opened, expect = portal_page
  page = contract.on_fixture(opened)
  page.evaluate(DECLARES, "trial-env-1702")
  page.locator("#shell-commands [data-act=logs]").focus()
  page.evaluate("document.querySelector('nereus-fixture').dispatchEvent(new CustomEvent('nereus-heading', { bubbles: true, detail: { back: 'All fixtures', commands: null } }))")
  expect(page.locator("#shell-commands")).to_be_hidden()
  expect(page.locator("#app-back")).to_be_focused()


@pytest.mark.parametrize("width, menu, name", [(1440, "pinned", "auditor"), (1440, "away", "auditor"), (1024, "pinned", ITEM), (900, "pinned", "auditor"), (840, "pinned", "auditor"), (840, "pinned", ITEM)])
def test_the_search_opens_at_the_bar_s_right_and_covers_nothing(portal_page, width, menu, name):
  """The field takes the place of its button; its results are as wide as it is and hang from it; the menu button and the name stay in sight."""
  opened, expect = portal_page
  page = opened_item(opened, (width, 900), name, active=org.HOOKS, project=name, menu=menu)
  expect(page.locator("#app-title")).to_have_text(name)
  page.keyboard.press("Control+k")
  page.keyboard.type("sta")
  expect(page.locator("#jump-results")).to_be_visible()
  expect(page.locator("#jump-open")).to_be_hidden()
  bar, field, results, title = (box(page, each) for each in ("#app-bar", "#jump", "#jump-results", "#app-title"))
  # A list on a desktop has its refresh at the bar's right end (#4911): the field ends before it.
  end = box(page, "#app-item")["x"] - 8 if page.locator("#app-item").is_visible() else bar["x"] + bar["width"] - 16
  assert field["x"] + field["width"] == pytest.approx(end, abs=1)
  assert field["width"] >= (320 if width == 1440 else 160)
  assert results["x"] == pytest.approx(field["x"], abs=1) and results["width"] == pytest.approx(field["width"], abs=1)
  assert results["y"] >= bar["y"] + bar["height"] - 1
  assert title["width"] >= 40 and title["x"] + title["width"] <= field["x"], "the name is before the field"
  page.wait_for_function(f"() => ({CROWDED})().length === 0")
  if menu == "away":
    button = box(page, "#tabs .menu-pin")
    assert button["x"] + button["width"] <= box(page, "#context-crumb")["x"] + 6
  page.keyboard.press("Escape")
  expect(page.locator("#jump-open")).to_be_visible()
  expect(page.locator("#jump")).to_be_hidden()


@pytest.mark.parametrize("pressed", ["#app-back", "#app-step [data-step=after]"], ids=["back", "next"])
def test_a_press_beside_the_open_search_lands_where_it_was_aimed(portal_page, pressed):
  """The bar is laid out again when the pointer is let go, not under it: a slow press on the way back or on the next item still clicks."""
  opened, expect = portal_page
  page = opened_item(opened, DESK, DEEP[1][1])
  expect(page.locator("#app-title")).to_have_text(DEEP[1][1])
  page.keyboard.press("Control+k")
  expect(page.locator("#jump-text")).to_be_focused()
  at = box(page, pressed)
  page.mouse.move(at["x"] + at["width"] / 2, at["y"] + at["height"] / 2)
  page.mouse.down()
  page.wait_for_timeout(80)
  assert box(page, pressed) == at, "it stays under the pointer"
  page.mouse.up()
  if pressed == "#app-back":
    expect(page.locator("nereus-fixture .picked")).to_contain_text("back")
  else:
    page.wait_for_function("() => window.location.hash === '#/fixture/three'")
  expect(page.locator("#jump")).to_be_hidden()
  # A press that the browser takes for itself (a scroll, a drag) closes the field too.
  page.keyboard.press("Control+k")
  expect(page.locator("#jump-text")).to_be_focused()
  page.mouse.move(700, 500)
  page.mouse.down()
  expect(page.locator("#jump")).to_be_visible()
  page.evaluate("() => document.dispatchEvent(new PointerEvent('pointercancel', { bubbles: true }))")
  expect(page.locator("#jump")).to_be_hidden()
  page.mouse.up()


def test_a_project_s_buttons_open_and_get_the_focus_back(still_page):
  opened, expect = still_page
  stand = roles.roles_stand()
  stand.can.update({(verb, "projects", org.ORG): roles.YES for verb in ("apply", "delete")})
  page = projects.opened_on(opened, stand, DESK, f"#/projects/projects/{org.LEDGER}")
  top = page.locator("#app-item")
  commands = top.get_by_role("button", name="Commands")
  commands.focus()
  page.keyboard.press("Enter")
  box = page.get_by_role("dialog", name="Commands")
  expect(box).to_contain_text("nereus project get example/payments/ledger")
  page.keyboard.press("Escape")
  expect(commands).to_be_focused()
  edit = page.locator(projects.HEAD).get_by_role("button", name="Edit")
  edit.focus()
  # A read draws the Project again and leaves the buttons as they are.
  top.get_by_role("button", name="Refresh", exact=True).evaluate("(node) => node.click()")
  expect(top.get_by_role("button", name="Refresh", exact=True)).to_be_visible()
  expect(edit).to_be_focused()
  page.keyboard.press("Enter")
  expect(page.locator(".nk-sheet")).to_contain_text("ledger")
  page.keyboard.press("Escape")
  expect(edit).to_be_focused()
  # Back takes the Project's header and the arrow, and the focus goes to its name in the table.
  page.locator("#app-back").focus()
  page.keyboard.press("Enter")
  expect(page.locator(f'#projects-rows a[data-id="{org.LEDGER}"]')).to_be_focused()


@pytest.mark.parametrize("menu", ["pinned", "away"])
@pytest.mark.parametrize("width", [1280, 1024])
def test_with_three_long_projects_and_a_long_name_the_menu_button_and_the_item_s_name_stay_in_sight(portal_page, width, menu):
  opened, expect = portal_page
  page = opened_item(opened, (width, 800), active=org.HOOKS, menu=menu)
  button = box(page, "#tabs .menu-pin")
  title = page.locator("#app-title")
  expect(title).to_have_text(ITEM)
  expect(title).to_have_attribute("title", ITEM)
  # The parents are behind the fold, which names them, before anything of the path or the name is cut.
  expect(page.locator('#context-crumb [data-kind="fold"]')).to_be_visible()
  expect(page.locator('#context-crumb [data-kind="parent"]:visible')).to_have_count(0)
  expect(page.locator('#context-crumb [data-kind="fold"]')).to_have_attribute("title", f"{DEEP[0][1]} / {DEEP[1][1]}")
  page.wait_for_function(f"() => ({CROWDED})().length === 0")
  # Enough of the name to tell it; a Project's path leaves it less beside a pinned menu at 1024 px.
  page.wait_for_function("(room) => document.getElementById('app-title').getBoundingClientRect().width >= room", arg=96 if (width, menu) == (1024, "pinned") else 160)
  cut = title.evaluate("(node) => node.scrollWidth > node.clientWidth")
  if cut:
    # The path went before the name.
    page.wait_for_function("() => document.getElementById('app-bar').dataset.short.split(' ').includes('path')")
  if width == 1280 and menu == "away":
    assert not cut
  assert box(page, "#tabs .menu-pin") == button, "the menu button never moves (NDS NV1)"
  # Its fold opens the context, where a parent is.
  page.locator('#context-crumb [data-kind="fold"]').click()
  expect(page.locator("#context-panel")).to_be_visible()


def test_the_bar_says_all_of_it_again_when_there_is_room(still_page):
  """The parents are a click each where the row has room for them, and the fold is only for a short one."""
  opened, expect = still_page
  stand = org.tree_stand()
  page = org.context_on(opened, stand, (1440, 900))
  page.evaluate("([org, project]) => localStorage.setItem('nereus.project', JSON.stringify({ [org]: project }))", [org.ORG, org.HOOKS])
  page.reload()
  parents = page.locator('#context-crumb [data-kind="parent"]:visible')
  expect(parents).to_have_text(["payments", "payments-api"])
  page.set_viewport_size({"width": 850, "height": 900})
  page.evaluate("window.nereusNav.pin('pinned')")
  expect(parents).to_have_count(0)
  expect(page.locator('#context-crumb [data-kind="fold"]')).to_be_visible()
  page.set_viewport_size({"width": 1440, "height": 900})
  expect(parents).to_have_count(2)
  parents.first.click()
  expect(page.locator('#context-crumb [aria-current="true"]')).to_have_text("payments")


def test_the_keyboard_s_path_follows_the_two_rows(still_page):
  opened, expect = still_page
  page = projects.opened_on(opened, roles.roles_stand(), DESK, f"#/projects/projects/{org.API}")
  expect(page.locator("#menu-account")).to_be_visible()
  expect(page.locator("#app-step")).to_be_visible()
  stops = baseline.tabbed(page)
  baseline.assert_focus_shows(stops)
  over = [stop for stop in stops if stop["x"] > 244 and stop["y"] < 100]
  assert [(stop["y"] >= 56, stop["x"]) for stop in over] == sorted((stop["y"] >= 56, stop["x"]) for stop in over), over
  baseline.keys_in_order(stops, "button kind=org", "app-back", "jump-open", "menu-account")
  assert len(over) >= 7, over


# A screen that declares its tabs and its item's buttons, and tells what the shell asks of it.
DECLARES = """(title) => {
  const screen = document.querySelector("nereus-fixture");
  screen.act = (id, from) => { screen.querySelector(".picked").textContent += `${id} from ${from.textContent} `; };
  screen.dispatchEvent(new CustomEvent("nereus-heading", { bubbles: true, detail: {
    title, line: "payments", back: "All requests", list: "table", tabs: [{ id: "decide", label: "To decide", count: 2 }, { id: "history", label: "History" }], tab: "decide",
    stepper: { at: 2, of: 3, before: { hash: "#/fixture/one", name: "one" }, after: { hash: "#/fixture/three", name: "three" } },
    commands: [{ id: "delete", label: "Delete", icon: "delete", danger: true }, { id: "command", label: "Command", icon: "terminal" }, { id: "edit", label: "Edit", icon: "edit" },
      { id: "logs", label: "Show the logs", icon: "code" }, { id: "yaml", label: "Show YAML", icon: "code" }] } }));
}"""


def test_a_screen_s_buttons_come_after_its_tabs_and_a_line_on_every_tab(portal_page):
  opened, expect = portal_page
  page = contract.on_fixture(opened)
  page.evaluate(DECLARES, "trial-env-1702")
  row = page.locator("#shell-commands .nk-bar-button:visible")
  expect(row).to_have_text(["Edit", "Show the logs", "Delete", "Show YAML", "Command"])
  tabs, line = box(page, "#reef-tabs"), box(page, "#shell-commands")
  assert tabs["y"] == pytest.approx(line["y"], abs=1) and tabs["x"] + tabs["width"] <= line["x"] + 1
  page.wait_for_function("() => getComputedStyle(document.getElementById('shell-commands'), '::before').width === '1px'")
  page.locator("#reef-tabs [data-own=history]").click()
  expect(row).to_have_count(5)
  row.first.click()
  expect(page.locator("nereus-fixture .picked")).to_contain_text("edit from Edit")
  # What does not fit goes whole under More, which gives the button pressed: itself.
  page.set_viewport_size({"width": 860, "height": 800})
  page.evaluate("window.nereusNav.pin('pinned')")
  expect(page.locator("#shell-commands .nk-item-more")).to_be_visible()
  page.locator("#shell-commands .nk-item-more").click()
  page.get_by_role("menuitem", name="Delete").click()
  expect(page.locator("nereus-fixture .picked")).to_contain_text("delete from More")
  # With nothing declared the row keeps its tabs alone, and with no tabs it goes.
  page.evaluate("document.querySelector('nereus-fixture').dispatchEvent(new CustomEvent('nereus-heading', { bubbles: true, detail: { commands: null } }))")
  expect(page.locator("#shell-commands")).to_be_hidden()
  expect(page.locator("#reef-tabs")).to_be_visible()


def test_under_840_px_the_shell_is_as_it_was(still_page):
  opened, expect = still_page
  page = projects.opened_on(opened, roles.roles_stand(), (839, 900), f"#/projects/projects/{org.API}")
  path, head = box(page, "#app-path"), box(page, "#app-head")
  assert path["height"] == pytest.approx(48, abs=1) and head["y"] == pytest.approx(path["y"] + 48, abs=1) and head["height"] == pytest.approx(56, abs=1)
  expect(page.locator("#shell-commands")).to_be_hidden()
  # Nothing is shortened there: the attribute itself is not on the bar.
  expect(page.locator("#app-bar")).to_have_count(1)
  expect(page.locator("#app-bar[data-short]")).to_have_count(0)
  # One pixel more, and it is the desktop's: the same Project under one row.
  page.set_viewport_size({"width": 840, "height": 900})
  page.evaluate("window.nereusNav.pin('away')")
  expect(page.locator("#app-bar[data-short]")).to_have_count(1)
  projects.titled(page, expect, "payments-api")
  assert box(page, "#app-bar")["height"] == pytest.approx(56, abs=1)
