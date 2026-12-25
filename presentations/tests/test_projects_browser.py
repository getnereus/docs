"""The Projects screen (#3326, spec 0017; the mockup docs/specs/0017-user-onboarding/project-picker.html) in the real portal
(index.html, app.js, projects.js, kit.css, app.css) on the Organizations' stand-in API (test_organizations_browser.py): the
menu's Work group with Organizations, Projects and Teams in that order; the tree the context reaches (the whole
Organization with no active Project, the active one and what is under it with one); a Project's item (its counts, Open
first and filled, Make active when it is not the active one, its command); Open making the Project's Environments, Teams
and Sub-projects the screen's tabs with their counts, the title and "Project of <organization> · in <path>"; a sub-project
opened over it, and back returning to the tab and the item it came from, with the focus on Open; Open never changing the
bar's context; an Environment's and a team's item; and a link to a Project the tree does not hold. Screenshot baselines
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


def shows_command(page, expect, item, text):
  org.shows_command(page, expect, item, text)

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
  expect(page.locator(f'#projects-rows [data-id="{PAY}"] .nk-pane-row-meta')).to_have_text("3 sub-projects · 2 Environments · 2 teams")
  expect(page.locator("#projects-fold-all")).to_have_text("Collapse all")
  expect(page.locator("#projects-sort")).to_contain_text("Sort: Name")
  page.locator(f'#projects-rows [data-id="{PAY}"]').click()
  if size == PHONE:
    expect(page.locator("#projects-split")).to_have_attribute("data-pane", "item")
  expect(page).to_have_url(f"{stand.url}/#/projects/projects/{PAY}")
  expect(page.locator("#projects-name")).to_have_text("payments")
  expect(page.locator("#projects-item-line")).to_have_text("Project of example")
  # Open first and filled, then Make active (not the active one), then New environment; the facts and one line.
  attributes_are(expect, page.locator("#projects-one .projects-actions > [data-role]"), "data-role", ["open", "activate", "new-env"])
  expect(page.locator('#projects-one [data-role="open"]')).to_have_class("nk-button nk-bar-button")
  expect(page.locator("#projects-facts dt")).to_have_text(["Environments", "Teams", "Sub-projects"])
  expect(page.locator("#projects-facts dd")).to_have_text(["2", "2", "3"])
  expect(page.locator(".projects-rule")).to_have_text("Open payments to see its Environments, its Teams and its Sub-projects, each in a tab.")
  shows_command(page, expect, "#projects-one", "nereus project get example/payments")
  # No link cards on a Project's item.
  expect(page.locator("#projects-main .nk-card")).to_have_count(0)
  baseline.assert_no_overflow(page)
  if size == DESK:
    still(page)
    baseline.matches(page, name("list", size, scheme))
  else:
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
  expect(page.locator("#projects-name")).to_have_text("webhooks")
  page.locator('#projects-one .nk-item-bar [data-act="cli"]').evaluate("(node) => node.click()")
  expect(page.locator(".nk-cli .nk-term pre")).to_have_text("$ nereus project get " + ("example/payments/payments-api/webhooks" if named else HOOKS))


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("size", [PHONE, DESK])
def test_open_makes_the_project_s_tabs_a_sub_project_opens_over_it_and_back_returns(still_page, size, scheme):
  opened, expect = still_page
  stand = org.org_stand()
  page = opened_on(opened, stand, size, route=f"#/projects/projects/{PAY}", scheme=scheme)
  page.locator('#projects-one [data-role="open"]').click()
  expect(page).to_have_url(f"{stand.url}/#/projects/open/{PAY}")
  # The Project's own tabs, each with its count; the title is the Project's with the back arrow and its line.
  attributes_are(expect, page.locator("#reef-tabs [data-own]"), "data-own", ["environments", "teams", "sub-projects"])
  expect(page.locator('#reef-tabs [data-own="environments"] .tab-count')).to_have_text("2")
  expect(page.locator('#reef-tabs [data-own="teams"] .tab-count')).to_have_text("2")
  expect(page.locator('#reef-tabs [data-own="sub-projects"] .tab-count')).to_have_text("2")
  expect(page.locator("#app-title")).to_have_text("payments")
  expect(page.locator("#app-subtitle")).to_have_text("Project of example")
  expect(page.locator("#app-back")).to_be_focused()
  # Environments: those that name it exactly (its own and one that serves it with another), never one under it.
  rows_are(expect, page, ["pay-dev", "shared-qa"])
  # #3515: the state is the NDS state chip at the row's end, never a word of its line.
  expect(page.locator('#projects-rows [data-id="shared-qa"] .nk-pane-row-meta')).to_have_text("project/payments +1 · never expires")
  expect(page.locator('#projects-rows [data-id="shared-qa"] .nk-state-chip')).to_have_text("Ready")
  if size == PHONE:
    page.locator('#projects-rows [data-id="shared-qa"]').click()
    expect(page.locator("#projects-split")).to_have_attribute("data-pane", "item")
    baseline.assert_no_overflow(page)
    still(page)
    baseline.matches(page, name("opened", size, scheme))
    # On a phone the arrow gives the list back first, then leaves the Project.
    page.locator("#app-back").click()
    expect(page.locator("#projects-split")).to_have_attribute("data-pane", "list")
  # Teams: its own, with their lead and members.
  page.locator('#reef-tabs [data-own="teams"]').click()
  expect(page).to_have_url(f"{stand.url}/#/projects/open/{PAY}/teams")
  rows_are(expect, page, [PAYMENTS, ONCALL])
  expect(page.locator(f'#projects-rows [data-id="{PAYMENTS}"] .nk-pane-row-meta')).to_have_text("Lead dora-lima · 3 members")
  # Sub-projects: its children, each with Open; one opens over it.
  page.locator('#reef-tabs [data-own="sub-projects"]').click()
  rows_are(expect, page, [LEDGER, API])
  # Side by side the first is chosen: a tap on another chooses it; on a phone a tap opens it on its own pane.
  page.locator(f'#projects-rows [data-id="{API}"]').click()
  expect(page.locator("#projects-name")).to_have_text("payments-api")
  page.locator(f'#projects-one [data-role="open"][data-project="{API}"]').click()
  expect(page).to_have_url(f"{stand.url}/#/projects/open/{API}")
  expect(page.locator("#app-title")).to_have_text("payments-api")
  expect(page.locator("#app-subtitle")).to_have_text("Project of example · in payments")
  rows_are(expect, page, ["api-dev"])
  expect(page.locator('#reef-tabs [data-own="sub-projects"] .tab-count')).to_have_text("1")
  # Back: to the tab and the item it came from, then to the Projects tab with the Project chosen, Open focused.
  page.locator("#app-back").click()
  expect(page).to_have_url(f"{stand.url}/#/projects/open/{PAY}/sub-projects/{API}")
  expect(page.locator("#app-title")).to_have_text("payments")
  if size == DESK:
    expect(page.locator(f'#projects-one [data-role="open"][data-project="{API}"]')).to_be_focused()
  else:
    page.locator("#app-back").click()
  page.locator("#app-back").click()
  expect(page).to_have_url(f"{stand.url}/#/projects/projects/{PAY}")
  attributes_are(expect, page.locator("#reef-tabs [data-own]"), "data-own", ["projects"])
  if size == DESK:
    expect(page.locator(f'#projects-one [data-role="open"][data-project="{PAY}"]')).to_be_focused()
  # Open changed nothing in the bar's context: no active Project.
  expect(page.locator('#context-crumb .context-part[aria-current="true"]')).to_contain_text("All Projects")


# The three tabs fit 390 px with these counts; 280 px makes the row overflow as the phone's did with "Sub-projects 7".
NARROW = (280, 844)


def test_a_tapped_tab_scrolls_whole_into_view_in_the_tabs_row(still_page):
  opened, expect = still_page
  stand = org.org_stand()
  page = opened_on(opened, stand, NARROW, route=f"#/projects/open/{PAY}")
  tab = page.locator('#reef-tabs [data-own="sub-projects"]')
  expect(tab).to_be_attached()
  # A dispatched click does not scroll the button into view as Playwright's own click does: only the portal can.
  tab.dispatch_event("click")
  expect(page).to_have_url(f"{stand.url}/#/projects/open/{PAY}/sub-projects")
  expect(tab).to_have_attribute("aria-selected", "true")
  expect(tab).to_be_in_viewport(ratio=1)


def test_a_route_that_lands_on_a_later_tab_shows_it_whole_on_load(still_page):
  opened, expect = still_page
  stand = org.org_stand()
  # A fresh page load already at the later tab, at the narrow width.
  page = opened_on(opened, stand, NARROW, route=f"#/projects/open/{PAY}/sub-projects")
  tab = page.locator('#reef-tabs [data-own="sub-projects"]')
  expect(tab).to_have_attribute("aria-selected", "true")
  expect(tab).to_be_in_viewport(ratio=1)


def test_make_active_scopes_the_tree_under_the_project_and_open_does_not(still_page):
  opened, expect = still_page
  stand = org.org_stand()
  page = opened_on(opened, stand, DESK, route=f"#/projects/projects/{API}")
  page.locator('#projects-one [data-role="activate"]').click()
  expect(page.locator(".nk-snack")).to_contain_text("payments-api")
  # The bar names it, the tree is the active one and what is under it, its tag says so and Make active is gone.
  expect(page.locator('#context-crumb .context-part[aria-current="true"]')).to_contain_text("payments-api")
  rows_are(expect, page, [API, HOOKS])
  expect(page.locator(f'#projects-rows [data-id="{API}"] .projects-active')).to_have_text("active")
  expect(page.locator('#projects-one [data-role="activate"]')).to_have_count(0)
  expect(page.locator("#projects-head .projects-active")).to_have_text("active")
  # Open another: the context stays.
  page.locator(f'#projects-rows [data-id="{HOOKS}"]').click()
  page.locator(f'#projects-one [data-role="open"][data-project="{HOOKS}"]').click()
  expect(page).to_have_url(f"{stand.url}/#/projects/open/{HOOKS}")
  expect(page.locator('#context-crumb .context-part[aria-current="true"]')).to_contain_text("payments-api")


def test_an_environment_s_and_a_team_s_item_in_an_opened_project(still_page):
  opened, expect = still_page
  stand = org.org_stand()
  page = opened_on(opened, stand, DESK, route=f"#/projects/open/{PAY}/environments/shared-qa")
  expect(page.locator("#projects-name")).to_have_text("shared-qa")
  # #3521, #3586: the state is the chip beside the name, and the header holds no second set of facts.
  expect(page.locator("#projects-item-line")).to_have_text("Never expires · vcluster")
  expect(page.locator("#projects-facts dd")).to_have_count(0)
  expect(page.locator("#projects-one .nk-item-title")).to_contain_text("Ready")
  expect(page.locator(".projects-serves .nk-row-title")).to_have_text(["checkout", "payments"])
  shows_command(page, expect, "#projects-one", "nereus environment get shared-qa")
  shown = page.locator('#projects-one .nk-item-bar [data-role="env-screen"]')
  expect(shown).to_have_text("Open in Environments")
  shown.click()
  expect(page).to_have_url(f"{stand.url}/#/environments/shared-qa")
  page.go_back()
  expect(page).to_have_url(f"{stand.url}/#/projects/open/{PAY}/environments/shared-qa")
  expect(page.locator("#projects")).to_be_visible()
  expect(page.locator("#projects-name")).to_have_text("shared-qa")
  page.locator('#reef-tabs [data-own="teams"]').click()
  # Side by side the first team is chosen already (a tap on it would leave nothing chosen).
  expect(page.locator("#projects-name")).to_have_text("payments")
  expect(page.locator("#projects-facts dd")).to_have_text(["dora-lima", "3", "payments"])
  shows_command(page, expect, "#projects-one", f"nereus teams get {PAYMENTS}")
  # Open on a team opens it on the Teams screen (#3293).
  page.locator('#projects-one [data-role="open-team"]').click()
  expect(page).to_have_url(f"{stand.url}/#/teams/open/{PAYMENTS}")
  expect(page.locator('#tabs [data-tab="teams"]')).to_have_attribute("aria-current", "page")


def test_a_link_to_a_project_the_tree_does_not_hold_lands_on_the_projects_tab(still_page):
  opened, expect = still_page
  stand = org.org_stand()
  page = opened(stand, DESK, "light", NOW, "#/projects/open/constructor")
  expect(page.locator(".nk-snack")).to_contain_text("No Project constructor here")
  expect(page).to_have_url(f"{stand.url}/#/projects")
  rows_are(expect, page, [CHECKOUT, PAY, LEDGER, API, HOOKS])


def test_with_no_environment_reef_an_opened_project_lands_on_its_teams(still_page):
  """#3326: Open lands on the Environments tab; an instance that serves none has no such tab, so the teams."""
  opened, expect = still_page
  stand = org.org_stand()
  stand.reads["/v1/environment/environments"] = (404, {"error": {"code": "ReefMissing", "message": "no environment Reef"}})
  page = opened(stand, DESK, "light", NOW, f"#/projects/open/{PAY}")
  page.wait_for_function("(want) => window.location.hash === want", arg=f"#/projects/open/{PAY}/teams")
  expect(page.locator('#reef-tabs [data-own="teams"]')).to_have_attribute("aria-selected", "true")
  expect(page.locator('#reef-tabs [data-own="environments"]')).to_have_count(0)


def test_the_language_pill_redraws_the_projects_screen_in_place(still_page):
  """#3625: the chosen Project, its tab and the filter are drawn again in the new language, with no reload."""
  opened, expect = still_page
  page = opened_on(opened, org.org_stand(), DESK, route=f"#/projects/projects/{PAY}")
  page.locator("#projects-filter").fill("pay")
  expect(page.locator("#projects-name")).to_have_text("payments")
  expect(page.locator('#projects-one [data-role="open"]')).to_have_text("Open")
  page.locator('[data-language="pt-BR"]').first.dispatch_event("click")
  expect(page.locator("#projects-facts dt")).to_have_text(["Environments", "Times", "Subprojetos"])
  expect(page.locator('#projects-one [data-role="open"]')).to_have_text("Abrir")
  expect(page.locator("#projects-close")).to_have_text("Fechar")
  expect(page.locator('#reef-tabs [data-own="projects"]')).to_contain_text("Projetos")
  expect(page.locator("#projects-filter")).to_have_attribute("placeholder", "Filtrar Projetos")
  expect(page.locator("#projects-filter")).to_have_value("pay")
