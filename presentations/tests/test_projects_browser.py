"""The Projects screen (#3326, spec 0017; the mockup docs/specs/0017-user-onboarding/project-picker.html) in the real portal
(index.html, app.js, projects.js, kit.css, app.css) on the Organizations' stand-in API (test_organizations_browser.py): the
menu's Work group with Organizations, Projects and Teams in that order; the tree the context reaches (the whole
Organization with no active Project, the active one and what is under it with one); a Project opened in tabs joined to their
panel (#4869), its command, a sub-project opened over it, and back returning to the tab it came from; opening never changing the
bar's context; and a link to a Project the tree does not hold. On a desktop the list is a
table (#4695): what is a phone's alone here is walked there by test_projects_table_browser.py, and the tabs themselves by
test_item_tabs_project_browser.py. Screenshot baselines
(#2706) at 390 x 844 and 1440 x 900, light and dark: the Projects tab (projects-list) and a Project opened on a phone
(projects-opened). NEREUS_UPDATE_BASELINES=1 writes them again (docs/agent/decks.md). Skips when there is no browser."""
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


org = load("organizations_browser", HERE / "test_organizations_browser.py")
baseline = org.baseline
still_page = baseline.still_page
NOW, PHONE, DESK = org.NOW, org.PHONE, org.DESK
ORG, PAY, CHECKOUT = org.ORG, org.PAY, org.CHECKOUT
API, HOOKS, LEDGER = org.API, org.HOOKS, org.LEDGER
PAYMENTS, ONCALL = org.PAYMENTS, org.ONCALL


def opened_on(opened, stand, size, route="#/projects", scheme="light"):
  page = opened(stand, size, scheme, NOW, route)
  page.locator("#projects:not([hidden]) #projects-split:not([data-loading])").wait_for()
  page.locator("#projects-rows [data-kind]:not([data-kind=placeholder]), #projects-rows .nk-pane-none").first.wait_for(state="attached")
  page.evaluate(org.STAND_INS, False)
  return page


def attributes_are(expect, locator, attribute, wanted):
  """Each match's attribute, in order, retried until the page gets there (never a one-shot read, #2263)."""
  expect(locator).to_have_count(len(wanted))
  for at, value in enumerate(wanted):
    expect(locator.nth(at)).to_have_attribute(attribute, value)


# The opened Project (#4869): its header, its tabs and the panel of each.
HEAD = "#projects .nk-itab-head"


def titled(page, expect, name):
  expect(page.locator(HEAD).get_by_role("heading", level=1)).to_have_text(name)


def tab(page, name):
  return page.locator(f"#projects-item-tab-{name}")


def panel(page, name):
  return page.locator(f"#projects-item-panel-{name}")


def chosen(page, expect, name):
  expect(tab(page, name)).to_have_attribute("aria-selected", "true")


def from_more(page, name):
  """An entry of the more menu beside the Project's name."""
  page.locator(HEAD).get_by_role("button", name=re.compile("^(More actions|Mais ações)$")).click()
  page.get_by_role("menuitem", name=name).click()


def commands_are(page, expect, first):
  """The first of the top bar's Commands, and the dialog closed again."""
  page.locator("#app-item").get_by_role("button", name="Commands").click()
  box = page.get_by_role("dialog", name="Commands")
  expect(box.locator("pre").first).to_contain_text(first)
  page.keyboard.press("Escape")
  expect(box).to_have_count(0)


def rows_are(expect, page, wanted):
  attributes_are(expect, page.locator("#projects-rows [data-kind]"), "data-id", wanted)


def name(step, size, scheme="light"):
  return baseline.split_name(f"projects-{step}", size, scheme)


def still(page):
  page.evaluate("document.activeElement && document.activeElement.blur()")


def until(page, check, tries=50):
  """Polls a check in the page (wait_for_function evaluates a string, which the portal's CSP refuses)."""
  org.until(page, check, tries)


# The twisty's box and its row button's box, as the page lays them out.
TWISTY_APART = """() => {
  const node = document.querySelector('#projects-rows [data-node="%s"]');
  const twisty = node.querySelector(".nk-tree-fold").getBoundingClientRect();
  const row = node.querySelector(".nk-pane-row").getBoundingClientRect();
  return twisty.width >= 44 && twisty.height >= 44 && twisty.right <= row.left;
}"""


# A point 2 px inside the twisty's right edge, at its vertical centre, is the twisty's: the row never paints over it.
TWISTY_HIT = """() => {
  const node = document.querySelector('#projects-rows [data-node="%s"]');
  const twisty = node.querySelector(".nk-tree-fold");
  const box = twisty.getBoundingClientRect();
  return document.elementFromPoint(box.right - 2, box.top + box.height / 2).closest(".nk-tree-fold") === twisty;
}"""


def test_a_parent_project_s_row_opens_it_and_its_chevron_folds_on_a_phone(still_page):
  """#3536: the row of a Project with children reads as a Project that opens (a › at its end, as every row that opens),
  its chevron as a separate target of at least 44 px that folds and never opens."""
  opened, expect = still_page
  stand = org.org_stand()
  page = opened_on(opened, stand, PHONE)
  parent = page.locator(f'#projects-rows [data-node="{PAY}"]')
  twisty = parent.locator(".nk-tree-fold")
  expect(parent.locator(".nk-pane-row .projects-row-go")).to_have_count(1)
  expect(page.locator(f'#projects-rows [data-node="{CHECKOUT}"] .nk-pane-row .projects-row-go')).to_have_count(1)
  until(page, TWISTY_APART % PAY)
  until(page, TWISTY_HIT % PAY)
  # The chevron folds: the children go, the URL stays.
  expect(page.locator(f'#projects-rows [data-id="{LEDGER}"]')).to_have_count(1)
  twisty.click()
  expect(twisty).to_have_attribute("aria-expanded", "false")
  expect(page.locator(f'#projects-rows [data-id="{LEDGER}"]')).to_have_count(0)
  expect(page).to_have_url(f"{stand.url}/#/projects")
  twisty.click()
  expect(page.locator(f'#projects-rows [data-id="{LEDGER}"]')).to_have_count(1)
  # The row opens the Project.
  parent.locator(".nk-pane-row").click()
  expect(page).to_have_url(re.compile(r"#/projects/projects/"))


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("size", [PHONE, DESK])
def test_the_projects_tree_the_context_reaches_and_a_project_s_item(still_page, size, scheme):
  opened, expect = still_page
  stand = org.org_stand()
  page = opened_on(opened, stand, size, scheme=scheme)
  expect(page.locator('#tabs [data-tab="projects"]')).to_have_attribute("aria-current", "page")
  # The menu's Work group (#3326): Organizations, Projects, Teams, in that order.
  attributes_are(expect, page.locator('#tabs [data-tab="organizations"], #tabs [data-tab="projects"], #tabs [data-tab="teams"]'), "data-tab", ["organizations", "projects", "teams"])
  # One tab, Projects, declared to the shell.
  attributes_are(expect, page.locator("#reef-tabs [data-own]"), "data-own", ["projects"])
  # The whole Organization with no active Project: the tree by name, children under their parent.
  rows_are(expect, page, [CHECKOUT, PAY, LEDGER, API, HOOKS])
  if size == DESK:
    # The table (#4695), with the list's own New Project over it, drawn once can-i says yes.
    expect(page.locator("#projects-list .nk-data-table-tools [data-role]")).to_have_text(["New Project"])
    baseline.assert_no_overflow(page)
    still(page)
    baseline.matches(page, name("list", size, scheme))
    return
  expect(page.locator(f'#projects-rows [data-id="{PAY}"] .nk-pane-row-meta')).to_have_text("3 sub-projects · 2 Environments · 2 teams")
  expect(page.locator("#projects-fold-all")).to_have_text("Collapse all")
  expect(page.locator("#projects-sort")).to_contain_text("Sort: Name")
  page.locator(f'#projects-rows [data-id="{PAY}"]').click()
  expect(page.locator("#projects-split")).to_have_attribute("data-pane", "item")
  expect(page).to_have_url(f"{stand.url}/#/projects/projects/{PAY}")
  titled(page, expect, "payments")
  chosen(page, expect, "overview")
  commands_are(page, expect, "nereus project get example/payments")
  baseline.assert_no_overflow(page)
  # The list is the phone's baseline: the arrow gives it back.
  page.locator("#app-back").click()
  expect(page.locator("#projects-split")).to_have_attribute("data-pane", "list")
  # The list's own New Project (#3434), drawn once can-i says yes.
  expect(page.locator("#shell-fab")).to_have_attribute("aria-label", "New Project")
  still(page)
  baseline.matches(page, name("list", size, scheme))


@pytest.mark.parametrize("named", [True, False])
def test_a_sub_project_s_command_names_it_as_the_cli_finds_it(still_page, named):
  """#3693: two levels down, the path of NAMEs from the Organization; its id alone while the Organization's NAME is not
  known, since the CLI finds no path that starts at an id."""
  opened, expect = still_page
  me = org.ME if named else {**org.ME, "organizations": [{**each, "name": ""} for each in org.ME["organizations"]]}
  page = opened_on(opened, org.org_stand(me=me), DESK, route=f"#/projects/projects/{HOOKS}")
  titled(page, expect, "webhooks")
  commands_are(page, expect, "$ nereus project get " + ("example/payments/payments-api/webhooks" if named else HOOKS))


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("size", [PHONE])
def test_a_project_opens_in_tabs_a_sub_project_opens_over_it_and_back_returns(still_page, size, scheme):
  opened, expect = still_page
  stand = org.org_stand()
  page = opened_on(opened, stand, size, scheme=scheme)
  page.locator(f'#projects-rows [data-id="{PAY}"]').click()
  titled(page, expect, "payments")
  expect(page.locator("#app-back")).to_be_focused()
  # Environments: those that name it exactly (its own and one that serves it with another), never one under it.
  tab(page, "environments").click()
  expect(page).to_have_url(f"{stand.url}/#/projects/projects/{PAY}?tab=environments")
  attributes_are(expect, panel(page, "environments").locator("a[data-kind]"), "data-id", ["pay-dev", "shared-qa"])
  # #3515: the state is the NDS state chip, never a word of its line.
  row = panel(page, "environments").locator("tr", has=page.locator('a[data-id="shared-qa"]'))
  expect(row.locator(".nk-state-chip")).to_have_text("Ready")
  expect(row).to_contain_text("project/payments +1")
  expect(row).to_contain_text("never expires")
  baseline.assert_no_overflow(page)
  still(page)
  baseline.matches(page, name("opened", size, scheme))
  # Teams: its own, with their lead and members.
  tab(page, "teams").click()
  attributes_are(expect, panel(page, "teams").locator("a[data-kind]"), "data-id", [PAYMENTS, ONCALL])
  lead = panel(page, "teams").locator("tr", has=page.locator(f'a[data-id="{PAYMENTS}"]'))
  expect(lead).to_contain_text("Lead dora-lima")
  expect(lead).to_contain_text("3 members")
  # Subprojects: its children; a name opens one over it.
  tab(page, "subprojects").click()
  attributes_are(expect, panel(page, "subprojects").locator("a[data-kind]"), "data-id", [LEDGER, API])
  panel(page, "subprojects").locator(f'a[data-id="{API}"]').click()
  expect(page).to_have_url(f"{stand.url}/#/projects/projects/{API}")
  titled(page, expect, "payments-api")
  chosen(page, expect, "overview")
  expect(panel(page, "overview")).to_contain_text("Project of example · in payments")
  # Back: to the tab it came from, its name focused, then to the list.
  page.locator("#app-back").click()
  expect(page).to_have_url(f"{stand.url}/#/projects/projects/{PAY}?tab=subprojects")
  titled(page, expect, "payments")
  expect(panel(page, "subprojects").locator(f'a[data-id="{API}"]')).to_be_focused()
  page.locator("#app-back").click()
  expect(page).to_have_url(f"{stand.url}/#/projects")
  attributes_are(expect, page.locator("#reef-tabs [data-own]"), "data-own", ["projects"])
  # Opening changed nothing in the bar's context: no active Project.
  expect(page.locator('#context-crumb .context-part[aria-current="true"]')).to_contain_text("All Projects")


# Narrower than any phone of today: the row of the tabs has more than it shows.
NARROW = (280, 844)


def test_a_tapped_tab_scrolls_whole_into_view_in_the_tabs_row(still_page):
  opened, expect = still_page
  stand = org.org_stand()
  page = opened_on(opened, stand, NARROW, route=f"#/projects/projects/{PAY}")
  expect(tab(page, "subprojects")).to_be_attached()
  # A dispatched click does not scroll the button into view as Playwright's own click does: only the portal can.
  tab(page, "subprojects").dispatch_event("click")
  expect(page).to_have_url(f"{stand.url}/#/projects/projects/{PAY}?tab=subprojects")
  chosen(page, expect, "subprojects")
  expect(tab(page, "subprojects")).to_be_in_viewport(ratio=1)


def test_a_route_that_lands_on_a_later_tab_shows_it_whole_on_load(still_page):
  opened, expect = still_page
  # A fresh page load already at the later tab, at the narrow width.
  page = opened_on(opened, org.org_stand(), NARROW, route=f"#/projects/projects/{PAY}?tab=subprojects")
  chosen(page, expect, "subprojects")
  expect(tab(page, "subprojects")).to_be_in_viewport(ratio=1)


def test_make_active_scopes_the_tree_under_the_project_and_open_does_not(still_page):
  opened, expect = still_page
  stand = org.org_stand()
  page = opened_on(opened, stand, PHONE, route=f"#/projects/projects/{API}")
  from_more(page, "Make active")
  expect(page.locator(".nk-snack")).to_contain_text("payments-api")
  # The bar names it, the tree is the active one and what is under it, its tag says so and Make active is gone.
  expect(page.locator('#context-crumb .context-part[aria-current="true"]')).to_contain_text("payments-api")
  rows_are(expect, page, [API, HOOKS])
  expect(page.locator(f'#projects-rows [data-id="{API}"] .projects-active')).to_have_text("active")
  page.locator(HEAD).get_by_role("button", name="More actions").click()
  expect(page.get_by_role("menuitem", name="Make active")).to_have_count(0)
  page.keyboard.press("Escape")
  # Open another: the context stays.
  page.locator("#app-back").click()
  page.locator(f'#projects-rows [data-id="{HOOKS}"]').click()
  expect(page).to_have_url(f"{stand.url}/#/projects/projects/{HOOKS}")
  titled(page, expect, "webhooks")
  expect(page.locator('#context-crumb .context-part[aria-current="true"]')).to_contain_text("payments-api")


def test_a_link_to_a_project_the_tree_does_not_hold_lands_on_the_projects_tab(still_page):
  opened, expect = still_page
  stand = org.org_stand()
  page = opened(stand, DESK, "light", NOW, "#/projects/open/constructor")
  expect(page.locator(".nk-snack")).to_contain_text("No Project constructor here")
  expect(page).to_have_url(f"{stand.url}/#/projects")
  rows_are(expect, page, [CHECKOUT, PAY, LEDGER, API, HOOKS])


def test_the_language_pill_redraws_the_projects_screen_in_place(still_page):
  """#3625: the opened Project, its tab and the filter are drawn again in the new language, with no reload."""
  opened, expect = still_page
  page = opened_on(opened, org.org_stand(), PHONE, route=f"#/projects/projects/{PAY}")
  page.locator("#projects-filter").evaluate("(node) => { node.value = 'pay'; node.dispatchEvent(new Event('input')); }")
  tab(page, "teams").click()
  titled(page, expect, "payments")
  page.locator('[data-language="pt-BR"]').first.dispatch_event("click")
  expect(tab(page, "teams")).to_contain_text("Times")
  chosen(page, expect, "teams")
  expect(page.locator(HEAD).get_by_role("button", name="Mais ações")).to_be_visible()
  page.locator("#app-back").click()
  expect(page.locator('#reef-tabs [data-own="projects"]')).to_contain_text("Projetos")
  expect(page.locator("#projects-filter")).to_have_attribute("placeholder", "Filtrar Projetos")
  expect(page.locator("#projects-filter")).to_have_value("pay")
