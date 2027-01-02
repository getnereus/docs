"""An opened Role in tabs joined to their panel (#4868, static/roles.js on static/item-tabs.js, nds/patterns/item-tabs, the mockup
docs/specs/portal-pattern/item-screen.html) in the real portal: Rules, Bindings and Details under a header that stays, of a role made here
and of a built-in one, which says why it has no Delete; its Commands, and New binding in the panel or in the +. The pieces themselves are
test_item_tabs_browser.py's, and the rest of the screen test_roles_browser.py's. NEREUS_SHOTS=<folder> keeps a picture of each step.
Skips when there is no browser."""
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


roles = load("roles_browser_tabs", HERE / "test_roles_browser.py")
items = load("item_tabs_browser_role", HERE / "test_item_tabs_browser.py")
still_page, users, baseline, becomes = roles.still_page, roles.users, roles.baseline, items.becomes
SIZES, SMALL, PHONE, DESKTOP = items.SIZES, items.SMALL, items.PHONE, items.DESKTOP
TABS = ["Rules", "Bindings", "Details"]
HEAD, ROW, PANELS, TOP = "#roles .nk-itab-head", "#roles .nk-itab-list", "#roles .nk-itab-panels", "#app-item"


def opened_role(still_page, size, name="release-manager", stand=None, scheme="light", tab="", touch=True):
  opened, expect = still_page
  page = opened(stand or roles.roles_stand(), size, scheme, roles.org.NOW, f"#/roles/{name}{f'?tab={tab}' if tab else ''}", touch=touch)
  page.locator("#roles:not([hidden]) #roles-split:not([data-loading]):not([hidden])").wait_for()
  page.locator("#tabs[data-ready]").wait_for(state="attached")
  return page, expect


def tab(page, name):
  return page.locator(ROW).get_by_role("tab", name=re.compile(rf"^{name}"))


def panel(page, name):
  return page.locator(f'{PANELS} > [data-panel="{name}"]')


def at_rest(page, expect, name):
  """The tab is the chosen one, its panel the one in sight, and it alone is in the way of the keys."""
  expect(tab(page, name.capitalize())).to_have_attribute("aria-selected", "true")
  expect(page.locator(f"{PANELS} > :not([inert])")).to_have_attribute("data-panel", name)
  becomes(page, """([at, name]) => { const box = document.querySelector(at); const own = box.querySelector(`[data-panel="${name}"]`);
    return Math.abs(own.getBoundingClientRect().left - box.getBoundingClientRect().left - box.clientLeft) < 1; }""", True, [PANELS, name])


def sound(page):
  """Nothing passes the right edge, and no target is under a finger's size."""
  becomes(page, "() => document.documentElement.scrollWidth <= innerWidth", True)
  becomes(page, items.OUTSIDE, [], "#roles")
  becomes(page, items.SMALLER, [], "#roles")


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("name, counts, built_in", [("release-manager", ["2", "3", ""], False), ("team-lead", ["1", "0", ""], True)])
def test_a_role_opens_in_tabs_under_a_header_that_stays(still_page, name, counts, built_in, size, scheme):
  page, expect = opened_role(still_page, size, name, scheme=scheme)
  head = page.locator(HEAD)
  expect(head.get_by_role("heading", level=1)).to_have_text(name)
  expect(page.get_by_role("heading", level=1)).to_have_count(1)
  expect(head.locator(".nk-itab-mark")).to_have_text(["Built in"] if built_in else [])
  expect(head.get_by_role("button", name="Edit")).to_be_visible()
  expect(page.locator(f"{ROW} [role=tab] > span:first-child")).to_have_text(TABS)
  expect(page.locator(f"{ROW} .nk-itab-count")).to_have_text(counts)
  # The way back says the kind, and the name is said once.
  expect(page.locator("#app-back")).to_contain_text("Roles")
  expect(page.locator("#app-title")).to_be_hidden()
  expect(page.locator("#shell-commands button:visible")).to_have_count(0)
  for button in ("Refresh", "Commands"):
    expect(page.locator(TOP).get_by_role("button", name=button, exact=True)).to_be_visible()
  for each in TABS:
    tab(page, each).click()
    at_rest(page, expect, each.lower())
    sound(page)
    users.shot(page, f"role-{name}-{each.lower()}-{scheme}", size)
  box = head.bounding_box()
  panel(page, "details").evaluate("(node) => { node.scrollTop = node.scrollHeight; }")
  becomes(page, "(at) => { const { x, y, width, height } = document.querySelector(at).getBoundingClientRect(); return [x, y, width, height]; }",
          [box[each] for each in ("x", "y", "width", "height")], HEAD)


@pytest.mark.parametrize("size", [PHONE, DESKTOP])
def test_a_built_in_role_says_why_it_has_no_delete_in_its_menu_and_in_details(still_page, size):
  page, expect = opened_role(still_page, size, "team-lead")
  more = page.locator(HEAD).get_by_role("button", name="More actions")
  more.click()
  expect(page.get_by_role("menuitem")).to_have_text(["Show YAML", "No Delete: it is built in"])
  why = page.get_by_role("menuitem", name="No Delete")
  expect(why).to_have_attribute("aria-disabled", "true")
  # A reason is read, so it is never faint; and pressed it does nothing.
  expect(why).to_have_css("opacity", "1")
  why.evaluate("(node) => node.click()")
  expect(page.locator("dialog")).to_have_count(0)
  page.keyboard.press("Escape")
  expect(more).to_be_focused()
  tab(page, "Details").click()
  at_rest(page, expect, "details")
  details = panel(page, "details")
  expect(details.get_by_role("heading", name="Why it has no Delete")).to_be_visible()
  expect(details).to_contain_text("A built-in role is part of every Nereus: what is given with it would stop working.")
  expect(details.locator("dt")).to_have_text(["From", "Can be given", "Rules"])
  expect(details.locator("dd")).to_have_text(["Built inIt comes with Nereus", "Anywhere", "May be edited"])


@pytest.mark.parametrize("size", [PHONE, DESKTOP])
def test_a_role_made_here_has_its_delete_and_no_reason_for_one_missing(still_page, size):
  stand = roles.roles_stand()
  next(each for each in stand.roles if each["metadata"]["name"] == "release-manager")["metadata"]["creationTimestamp"] = "2026-11-03T12:00:00Z"
  stand.publish()
  page, expect = opened_role(still_page, size, stand=stand, tab="details")
  at_rest(page, expect, "details")
  expect(panel(page, "details").locator("dt")).to_have_text(["From", "Can be given", "Created"])
  expect(panel(page, "details").locator("dd")).to_have_text(["Created hereProject payments", "In Project payments and under it", "Nov 3, 2026"])
  expect(panel(page, "details").get_by_role("heading")).to_have_count(0)
  more = page.locator(HEAD).get_by_role("button", name="More actions")
  more.click()
  expect(page.get_by_role("menuitem")).to_have_text(["Show YAML", "Delete"])
  page.get_by_role("menuitem", name="Show YAML").click()
  code = page.get_by_role("dialog", name="release-manager as code")
  expect(code).to_contain_text("kind: Role")
  page.keyboard.press("Escape")
  expect(more).to_be_focused()
  more.click()
  page.get_by_role("menuitem", name="Delete").click()
  expect(page.locator(".project-delete .nk-dialog-title")).to_have_text("release-manager is still in use")


def test_the_administrator_has_no_edit_and_details_says_that_its_rules_never_change(still_page):
  page, expect = opened_role(still_page, DESKTOP, "administrator", tab="details")
  expect(page.locator(HEAD).get_by_role("button")).to_have_count(1)
  expect(panel(page, "details").locator("dd").last).to_have_text("They never change")


@pytest.mark.parametrize("size", SIZES)
def test_new_binding_is_in_the_bindings_panel_and_in_the_plus_on_a_phone(still_page, size):
  page, expect = opened_role(still_page, size)
  plus, button = page.locator("#shell-fab"), panel(page, "bindings").get_by_role("button", name="New binding")
  wide = size[0] >= 840
  for name in TABS:
    tab(page, name).click()
    at_rest(page, expect, name.lower())
    expect(plus).to_be_visible(visible=name == "Bindings" and not wide)
  tab(page, "Bindings").click()
  expect(button).to_have_count(1 if wide else 0)
  (button if wide else plus).click()
  page.locator(f"{roles.SHEET} .role-form").wait_for()
  page.locator(f'{roles.SHEET} [data-id="user"]').click()
  page.locator(f'{roles.SHEET} input[name="user"]').fill("eli")
  page.locator(f'{roles.SHEET} [data-act="ok"]').click()
  expect(page.locator(".nk-snack-text")).to_have_text("release-manager given to eli")
  at_rest(page, expect, "bindings")
  expect(page.locator("#roles-holders [data-fresh]")).to_have_count(1)
  expect(tab(page, "Bindings").locator(".nk-itab-count")).to_have_text("4")


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("size", SIZES)
def test_the_commands_of_a_role_open_from_the_top_right(still_page, size, scheme):
  page, expect = opened_role(still_page, size, scheme=scheme)
  button = page.locator(TOP).get_by_role("button", name="Commands")
  button.click()
  box = page.get_by_role("dialog", name="Commands")
  expect(box.get_by_role("heading", level=3)).to_have_text(["See it", "Give it to a team", "List who has it"])
  expect(box.locator("pre")).to_have_text([
    "# The role and what it allows\n$ nereus authorization role get release-manager",
    f"# A Binding gives the role to a team\n$ nereus authorization binding create <name> \\\n    --role release-manager \\\n    --team <team> \\\n    --owner project/{roles.org.PAY}",
    "# Every Binding of the role\n$ nereus authorization binding list \\\n    --role release-manager"], use_inner_text=True)
  sound(page)
  page.keyboard.press("Escape")
  expect(box).to_have_count(0)
  expect(button).to_be_focused()


@pytest.mark.parametrize("way", ["arrow", "browser"])
def test_a_tab_has_its_address_and_back_gives_the_table_as_it_was_left(still_page, way):
  opened, expect = still_page
  page = roles.opened_on(opened, roles.many_stand(), DESKTOP)
  status = page.locator("#roles-rows .nk-data-table-foot [role=status]")
  page.get_by_role("button", name="Next page").click()
  expect(status).to_have_text("Showing 26 to 50 of 64")
  roles.row(page, "role-30").click()
  at_rest(page, expect, "rules")
  expect(page).to_have_url(re.compile("#/roles/role-30$"))
  tab(page, "Details").click()
  tab(page, "Bindings").click()
  expect(page).to_have_url(re.compile(r"#/roles/role-30\?tab=bindings$"))
  page.reload()
  at_rest(page, expect, "bindings")
  if way == "arrow":
    page.locator("#app-back").click()
  else:
    page.go_back()
  expect(page).to_have_url(re.compile("#/roles$"))
  expect(status).to_have_text("Showing 26 to 50 of 64")
  expect(roles.row(page, "role-30")).to_be_focused()
  # Another Role starts at its first tab, and an address that names no tab is put right.
  roles.row(page, "role-31").click()
  at_rest(page, expect, "rules")
  page.evaluate("() => { location.hash = '#/roles/role-32?tab=nothing'; }")
  at_rest(page, expect, "rules")
  expect(page).to_have_url(re.compile("#/roles/role-32$"))


@pytest.mark.parametrize("size", [SMALL, PHONE])
def test_a_swipe_changes_the_tab_and_a_scroll_down_does_not(still_page, size):
  stand = roles.roles_stand()
  stand.bindings = [roles.binding(f"b-{at:02}", "release-manager", user=f"person-{at:02}") for at in range(15)]
  stand.publish()
  page, expect = opened_role(still_page, size, stand=stand)
  drag = items.journeys.finger(page)
  box = page.locator(PANELS)
  drag(box, -220, 0)
  at_rest(page, expect, "bindings")
  expect(page).to_have_url(re.compile(r"\?tab=bindings$"))
  drag(box, -30, -240)
  page.wait_for_function("(at) => document.querySelector(at).scrollTop > 40", arg='#roles [data-panel="bindings"]')
  at_rest(page, expect, "bindings")
  drag(box, 220, 0)
  at_rest(page, expect, "rules")


@pytest.mark.parametrize("size", [PHONE, DESKTOP])
def test_a_read_leaves_the_tab_its_scroll_and_the_focus(still_page, size):
  stand = roles.roles_stand()
  stand.bindings = [roles.binding(f"b-{at:02}", "release-manager", user=f"person-{at:02}") for at in range(20)]
  stand.publish()
  page, expect = opened_role(still_page, size, stand=stand, tab="bindings")
  at_rest(page, expect, "bindings")
  panel(page, "bindings").evaluate("(node) => { node.scrollTop = 120; }")
  stand.bindings.append(roles.binding("b-99", "release-manager", user="person-99"))
  stand.publish()
  refresh = page.locator(TOP).get_by_role("button", name="Refresh", exact=True)
  refresh.click()
  expect(tab(page, "Bindings").locator(".nk-itab-count")).to_have_text("21")
  at_rest(page, expect, "bindings")
  expect(refresh).to_be_focused()
  becomes(page, "(at) => document.querySelector(at).scrollTop", 120, '#roles [data-panel="bindings"]')


@pytest.mark.parametrize("size", [PHONE, DESKTOP])
def test_a_read_that_takes_edit_leaves_the_focus_in_the_header(still_page, size):
  """The next read says that the role waits for approval, so Edit goes: the focus is on the button that stays, never on nothing."""
  stand = roles.roles_stand()
  page, expect = opened_role(still_page, size, "auditor", stand=stand)
  head = page.locator(HEAD)
  head.get_by_role("button", name="Edit").focus()
  auditor = next(each for each in stand.roles if each["metadata"]["name"] == "auditor")
  auditor["metadata"].setdefault("annotations", {})[f"{roles.ANNOTATIONS}/approval"] = "apr-2"
  stand.publish()
  page.locator(TOP).get_by_role("button", name="Refresh", exact=True).evaluate("(node) => node.click()")
  expect(head.get_by_role("button", name="Edit")).to_have_count(0)
  expect(head.get_by_role("button", name="More actions")).to_be_focused()


@pytest.mark.parametrize("size", [PHONE, items.TABLET])
def test_at_the_end_of_the_bindings_the_plus_covers_no_button(still_page, size):
  stand = roles.roles_stand()
  stand.bindings = [roles.binding(f"b-{at:02}", "release-manager", user=f"person-{at:02}") for at in range(19)]
  stand.publish()
  page, expect = opened_role(still_page, size, stand=stand, tab="bindings")
  at_rest(page, expect, "bindings")
  expect(page.locator("#shell-fab")).to_be_visible()
  expect(page.locator("#roles-holders .role-more")).to_have_count(19)
  panel(page, "bindings").evaluate("(node) => { node.scrollTop = node.scrollHeight; }")
  becomes(page, "() => { const last = [...document.querySelectorAll('#roles-holders .role-more')].at(-1).getBoundingClientRect(); return last.bottom <= document.getElementById('shell-fab').getBoundingClientRect().top; }", True)


def test_an_address_with_a_query_it_does_not_know_opens_the_role_on_its_rules(still_page):
  page, expect = opened_role(still_page, DESKTOP, "auditor?x=1")
  expect(page.locator(HEAD).get_by_role("heading", level=1)).to_have_text("auditor")
  at_rest(page, expect, "rules")


def test_the_tabs_of_a_role_in_portuguese(still_page):
  page, expect = opened_role(still_page, SMALL, "team-lead", tab="details")
  page.locator('[data-language="pt-BR"]').first.dispatch_event("click")
  expect(page.locator(f"{ROW} [role=tab] > span:first-child")).to_have_text(["Regras", "Bindings", "Detalhes"])
  expect(panel(page, "details").get_by_role("heading")).to_have_text("Por que não tem Apagar")
  sound(page)
