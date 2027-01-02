"""An opened Project in tabs joined to their panel (#4869, static/projects.js on static/item-tabs.js, nds/patterns/item-tabs, the mockup
docs/specs/portal-pattern/item-screen.html) in the real portal: Overview, Environments, Teams, Subprojects and Details under a header that
stays, of a Project whose Environments are ready and of one with a failed one, which its tab and Overview say; what is made in a tab made
in its panel or by the +; its menu and its Commands; its address, the addresses before the tabs, and the table it comes back to. The pieces
themselves are test_item_tabs_browser.py's, and the list's table test_projects_table_browser.py's. NEREUS_SHOTS=<folder> keeps a picture of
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


table = load("projects_table_browser_tabs", HERE / "test_projects_table_browser.py")
items = load("item_tabs_browser_project", HERE / "test_item_tabs_browser.py")
still_page, org, deletes, projects, becomes = table.still_page, table.org, table.deletes, table.projects, items.becomes
ORG, PAY, API, HOOKS, LEDGER, CHECKOUT = org.ORG, org.PAY, org.API, org.HOOKS, org.LEDGER, org.CHECKOUT
SIZES, SMALL, PHONE, TABLET, DESKTOP = items.SIZES, items.SMALL, items.PHONE, items.TABLET, items.DESKTOP
TABS = ["Overview", "Environments", "Teams", "Subprojects", "Details"]
HEAD, ROW, PANELS, TOP = "#projects .nk-itab-head", "#projects .nk-itab-list", "#projects .nk-itab-panels", "#app-item"


def project_stand():
  """The Projects, where the person may edit and delete every one, and make what goes into payments."""
  stand = deletes.delete_stand()
  for asked in (("apply", "projects", ORG), ("projects", PAY), ("teams", PAY)):
    stand.can[asked] = (200, {"allowed": True})
  return stand


def makes_teams(stand):
  """The stand, which creates a team as the API does."""
  wrote = stand.wrote

  def made(method, path, body):
    if method != "PUT" or not path.startswith("/v1/teams/teams/"):
      return wrote(method, path, body)
    team = {"metadata": {"name": "team-newnewnewn"}, "spec": {"name": path.rsplit("/", 1)[1], "owner": body["spec"]["owner"]}}
    stand.teams.append(team)
    return 200, {"result": "created", "existed": False, "id": team["metadata"]["name"], "object": team}

  stand.wrote = made
  return stand


def opened_project(still_page, size, stand=None, project=PAY, scheme="light", tab="", route=None):
  opened, expect = still_page
  route = route or f"#/projects/projects/{project}{f'?tab={tab}' if tab else ''}"
  page = opened(stand or project_stand(), size, scheme, org.NOW, route, touch=size[0] < 840)
  page.locator("#projects:not([hidden]) #projects-split:not([data-loading])").wait_for()
  page.locator("#tabs[data-ready]").wait_for(state="attached")
  page.evaluate(org.STAND_INS, False)
  return page, expect


def tab(page, name):
  return page.locator(ROW).get_by_role("tab", name=re.compile(rf"^{name}"))


def panel(page, name):
  return page.locator(f'{PANELS} > [data-panel="{name}"]')


def name_in(page, tab_id, item):
  """A name in a tab's list: a link of its table, or of its lines on a phone."""
  return panel(page, tab_id).locator(f'a[data-id="{item}"]')


def at_rest(page, expect, name):
  """The tab is the chosen one, its panel the one in sight, and it alone is in the way of the keys."""
  expect(tab(page, name.capitalize())).to_have_attribute("aria-selected", "true")
  expect(page.locator(f"{PANELS} > :not([inert])")).to_have_attribute("data-panel", name)
  becomes(page, """([at, name]) => { const box = document.querySelector(at); const own = box.querySelector(`[data-panel="${name}"]`);
    return Math.abs(own.getBoundingClientRect().left - box.getBoundingClientRect().left - box.clientLeft) < 1; }""", True, [PANELS, name])


def sound(page):
  """Nothing passes the right edge, and no target is under a finger's size where there is a finger."""
  becomes(page, "() => document.documentElement.scrollWidth <= innerWidth", True)
  becomes(page, items.OUTSIDE, [], "#projects")
  if page.viewport_size["width"] < 840:
    becomes(page, items.SMALLER, [], "#projects")


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("state", ["Ready", "Failed"])
def test_a_project_opens_in_tabs_under_a_header_that_stays(still_page, state, size, scheme):
  stand = project_stand()
  if state == "Failed":
    table.failing(stand, "shared-qa")
  page, expect = opened_project(still_page, size, stand, scheme=scheme)
  head = page.locator(HEAD)
  expect(head.get_by_role("heading", level=1)).to_have_text("payments")
  expect(page.get_by_role("heading", level=1)).to_have_count(1)
  expect(head.locator(".nk-state-chip")).to_have_text(state)
  expect(head.get_by_role("button", name="Edit")).to_be_visible()
  expect(head.get_by_role("button", name="More actions")).to_be_visible()
  expect(page.locator(f"{ROW} [role=tab] > span:first-child")).to_have_text(TABS)
  expect(page.locator(f"{ROW} .nk-itab-count")).to_have_text(["", "2", "2", "2", ""])
  # The way back says the kind, and the name is said once.
  expect(page.locator("#app-back")).to_contain_text("Projects")
  expect(page.locator("#app-title")).to_be_hidden()
  expect(page.locator("#shell-commands button:visible")).to_have_count(0)
  for button in ("Refresh", "Commands"):
    expect(page.locator(TOP).get_by_role("button", name=button, exact=True)).to_be_visible()
  for each in TABS:
    tab(page, each).click()
    at_rest(page, expect, each.lower())
    sound(page)
    table.shot(page, f"project-{state}-{each.lower()}", scheme)
  box = head.bounding_box()
  panel(page, "details").evaluate("(node) => { node.scrollTop = node.scrollHeight; }")
  becomes(page, "(at) => { const { x, y, width, height } = document.querySelector(at).getBoundingClientRect(); return [x, y, width, height]; }",
          [box[each] for each in ("x", "y", "width", "height")], HEAD)


@pytest.mark.parametrize("size", [PHONE, DESKTOP])
def test_overview_says_what_is_in_each_tab_and_opens_it(still_page, size):
  page, expect = opened_project(still_page, size)
  overview = panel(page, "overview")
  rows = overview.get_by_role("button")
  expect(rows).to_have_count(4)
  for at, words in enumerate(["All ready", "payments, payments-oncall", "ledger, payments-api · 3 with the ones under them", "Inside example, not active"]):
    expect(rows.nth(at)).to_contain_text(words)
  expect(overview.get_by_role("heading", name="What it is")).to_be_visible()
  expect(overview).to_contain_text("Project of example")
  rows.nth(2).click()
  at_rest(page, expect, "subprojects")
  expect(tab(page, "Subprojects")).to_be_focused()


@pytest.mark.parametrize("size", SIZES)
def test_a_failed_environment_is_on_its_tab_and_on_overview_whose_button_opens_the_tab(still_page, size):
  stand = table.failing(project_stand(), "shared-qa")
  page, expect = opened_project(still_page, size, stand)
  notice = panel(page, "overview").locator(".nk-itab-notice")
  expect(notice).to_contain_text("1 Environment failed.")
  expect(notice).to_contain_text("shared-qa")
  expect(page.locator(f"{ROW} .nk-itab-alert")).to_have_count(1)
  expect(tab(page, "Environments").locator(".nk-itab-alert")).to_be_visible()
  # Behind Expired the failed one would not be there: the button gives the live ones.
  tab(page, "Environments").click()
  page.locator('#projects-env-chips [data-status="expired"]').click()
  expect(name_in(page, "environments", "shared-qa")).to_have_count(0)
  tab(page, "Overview").click()
  at_rest(page, expect, "overview")
  notice.get_by_role("button", name="See Environments").click()
  at_rest(page, expect, "environments")
  expect(tab(page, "Environments")).to_be_focused()
  expect(name_in(page, "environments", "shared-qa")).to_be_visible()
  expect(panel(page, "environments").locator('.nk-state-chip[data-state="failed"]')).to_be_visible()
  # Once it is well again, nothing says it failed.
  table.failing(stand, "shared-qa", phase="Ready")
  page.locator(TOP).get_by_role("button", name="Refresh", exact=True).click()
  expect(page.locator(f"{ROW} .nk-itab-alert")).to_have_count(0)
  expect(notice).to_have_count(0)
  expect(page.locator(HEAD).locator(".nk-state-chip")).to_have_text("Ready")


@pytest.mark.parametrize("size", SIZES)
def test_what_is_made_in_a_tab_is_in_its_panel_and_in_the_plus_on_a_phone(still_page, size):
  page, expect = opened_project(still_page, size)
  wide = size[0] >= 840
  makes = {"Environments": "New environment", "Teams": "New team", "Subprojects": "New sub-project"}
  plus = page.locator("#shell-fab")
  for each in TABS:
    tab(page, each).click()
    at_rest(page, expect, each.lower())
    expect(plus).to_be_visible(visible=each in makes and not wide)
    expect(panel(page, each.lower()).locator(".nk-itab-panel-head").get_by_role("button")).to_have_text([makes[each]] if each in makes and wide else [])
    if each in makes and not wide:
      expect(plus).to_have_attribute("aria-label", makes[each])
  tab(page, "Subprojects").click()
  (panel(page, "subprojects").get_by_role("button", name="New sub-project") if wide else plus).click()
  page.locator('.nk-sheet input[name="name"]').fill("refunds")
  page.locator('.nk-sheet [data-act="ok"]').click()
  at_rest(page, expect, "subprojects")
  expect(tab(page, "Subprojects").locator(".nk-itab-count")).to_have_text("3")
  expect(panel(page, "subprojects").locator("[data-fresh]")).to_contain_text("refunds")


@pytest.mark.parametrize("size", [PHONE, DESKTOP])
def test_edit_and_the_menu_beside_the_name_act_on_the_project(still_page, size):
  page, expect = opened_project(still_page, size)
  more = page.locator(HEAD).get_by_role("button", name="More actions")
  more.click()
  expect(page.get_by_role("menuitem")).to_have_text(["Make active", "Show YAML", "Delete"])
  page.get_by_role("menuitem", name="Show YAML").click()
  code = page.get_by_role("dialog", name="payments as code")
  expect(code).to_contain_text("kind: Project")
  page.keyboard.press("Escape")
  expect(more).to_be_focused()
  more.click()
  page.get_by_role("menuitem", name="Delete").click()
  expect(page.locator(".project-delete .nk-dialog-title")).to_contain_text("payments")
  page.keyboard.press("Escape")
  expect(more).to_be_focused()
  page.locator(HEAD).get_by_role("button", name="Edit").click()
  expect(page.locator("dialog[open] input").first).to_have_value("payments")
  page.keyboard.press("Escape")
  more.click()
  page.get_by_role("menuitem", name="Make active").click()
  expect(page.locator('#context-crumb .context-part[aria-current="true"]')).to_contain_text("payments")
  tab(page, "Details").click()
  at_rest(page, expect, "details")
  expect(panel(page, "details")).to_contain_text("New items go here")
  more.click()
  expect(page.get_by_role("menuitem")).to_have_text(["Show YAML", "Delete"])


def test_who_may_neither_edit_nor_delete_has_only_the_menu_s_other_lines(still_page):
  page, expect = opened_project(still_page, DESKTOP, org.org_stand())
  expect(page.locator(HEAD).get_by_role("button")).to_have_count(1)
  page.locator(HEAD).get_by_role("button", name="More actions").click()
  expect(page.get_by_role("menuitem")).to_have_text(["Make active", "Show YAML"])


@pytest.mark.parametrize("size", [PHONE, DESKTOP])
def test_details_says_where_it_is_and_whether_it_is_active(still_page, size):
  stand = project_stand()
  api = next(each for each in stand.projects if each["metadata"]["name"] == API)
  api["metadata"]["creationTimestamp"] = "2026-11-03T12:00:00Z"
  api["spec"]["repository"] = "https://git.example.com/payments-api"
  page, expect = opened_project(still_page, size, stand, project=API, tab="details")
  at_rest(page, expect, "details")
  details = panel(page, "details")
  expect(details.locator("dt")).to_have_text(["Inside", "Active", "Path", "Repository", "Created"])
  expect(details.locator("dd")).to_have_text(["payments2 levels down", "No", "example › payments › payments-api", "https://git.example.com/payments-api", "Nov 3, 2026"])


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("size", SIZES)
def test_the_commands_of_a_project_open_from_the_top_right(still_page, size, scheme):
  page, expect = opened_project(still_page, size, project=API, scheme=scheme)
  button = page.locator(TOP).get_by_role("button", name="Commands")
  button.click()
  box = page.get_by_role("dialog", name="Commands")
  expect(box.get_by_role("heading", level=3)).to_have_text(["See it", "List its Environments", "List its Teams"])
  path = "example/payments/payments-api"
  for at, command in enumerate([f"nereus project get {path} --output yaml", f"nereus environment list --project {path}", f"nereus teams list --project {path}"]):
    words = command.split(" --")
    for word in [words[0], *(f"--{each}" for each in words[1:])]:
      expect(box.locator("pre").nth(at)).to_contain_text(word)
  sound(page)
  page.keyboard.press("Escape")
  expect(box).to_have_count(0)
  expect(button).to_be_focused()


@pytest.mark.parametrize("way", ["arrow", "browser"])
def test_a_tab_has_its_address_and_back_gives_the_table_as_it_was_left(still_page, way):
  opened, expect = still_page
  page = projects.opened_on(opened, table.many(project_stand()), DESKTOP)
  status = page.locator("#projects-rows .nk-data-table-foot [role=status]")
  table.filtered(page, "p-")
  page.get_by_role("button", name="Next page").click()
  expect(status).to_contain_text("26 to 50 of 60")
  scroller = page.locator("#projects-rows .nk-data-table-scroll")
  scroller.evaluate("(node) => { node.scrollTop = 90; node.dispatchEvent(new Event('scroll')); }")
  top = scroller.evaluate("(node) => node.scrollTop")
  link = page.locator("#projects-rows .nk-data-table a[data-id]").nth(8)
  project = link.get_attribute("data-id")
  link.click()
  at_rest(page, expect, "overview")
  expect(page).to_have_url(re.compile(f"#/projects/projects/{project}$"))
  tab(page, "Details").click()
  tab(page, "Teams").click()
  expect(page).to_have_url(re.compile(rf"#/projects/projects/{project}\?tab=teams$"))
  if way == "arrow":
    page.locator("#app-back").click()
  else:
    page.go_back()
  expect(page).to_have_url(re.compile("#/projects$"))
  expect(status).to_contain_text("26 to 50 of 60")
  expect(table.link(page, project)).to_be_focused()
  becomes(page, "() => document.querySelector('#projects-rows .nk-data-table-scroll').scrollTop", top)
  # Another Project starts at its first tab, and an address that names no tab is put right.
  page.locator("#projects-rows .nk-data-table a[data-id]").nth(9).click()
  at_rest(page, expect, "overview")
  page.evaluate("(project) => { location.hash = `#/projects/projects/${project}?tab=nothing`; }", project)
  at_rest(page, expect, "overview")
  expect(page).to_have_url(re.compile(f"#/projects/projects/{project}$"))


@pytest.mark.parametrize("route, name", [("", "overview"), ("/environments", "environments"), ("/teams", "teams"), ("/sub-projects", "subprojects"), ("/environments/shared-qa", "environments")])
def test_an_address_of_before_the_tabs_opens_the_same_project(still_page, route, name):
  page, expect = opened_project(still_page, DESKTOP, route=f"#/projects/open/{PAY}{route}")
  expect(page.locator(HEAD).get_by_role("heading", level=1)).to_have_text("payments")
  at_rest(page, expect, name)
  # The address is today's at once, and the one of before is no step of the browser's back.
  expect(page).to_have_url(re.compile(re.escape(f"#/projects/projects/{PAY}{'' if name == 'overview' else f'?tab={name}'}") + "$"))
  becomes(page, "() => history.length", 2)


@pytest.mark.parametrize("size", [PHONE, DESKTOP])
def test_a_reload_keeps_the_tab_and_an_unknown_query_opens_the_first(still_page, size):
  page, expect = opened_project(still_page, size, tab="teams")
  at_rest(page, expect, "teams")
  page.reload()
  at_rest(page, expect, "teams")
  page.evaluate("(project) => { location.hash = `#/projects/projects/${project}?x=1`; }", API)
  expect(page.locator(HEAD).get_by_role("heading", level=1)).to_have_text("payments-api")
  at_rest(page, expect, "overview")


@pytest.mark.parametrize("size", [PHONE, DESKTOP])
@pytest.mark.parametrize("name, item, route", [("environments", "shared-qa", "#/environments/shared-qa"), ("teams", org.ONCALL, f"#/teams/open/{org.ONCALL}"), ("subprojects", API, f"#/projects/projects/{API}")])
def test_a_name_in_a_tab_opens_its_own_screen_and_back_returns_to_the_name(still_page, size, name, item, route):
  page, expect = opened_project(still_page, size, tab=name)
  at_rest(page, expect, name)
  name_in(page, name, item).click()
  expect(page).to_have_url(re.compile(re.escape(route)))
  page.locator("#app-back:visible").click()
  expect(page).to_have_url(re.compile(rf"#/projects/projects/{PAY}\?tab={name}$"))
  at_rest(page, expect, name)
  expect(name_in(page, name, item)).to_be_focused()


@pytest.mark.parametrize("size", [SMALL, PHONE])
def test_a_swipe_changes_the_tab(still_page, size):
  page, expect = opened_project(still_page, size)
  drag = items.journeys.finger(page)
  box = page.locator(PANELS)
  drag(box, -220, 0)
  at_rest(page, expect, "environments")
  expect(page).to_have_url(re.compile(r"\?tab=environments$"))
  # It starts on the chips of the Environments, which take no swipe for themselves.
  drag(box, 220, 0)
  at_rest(page, expect, "overview")


@pytest.mark.parametrize("size", [PHONE, DESKTOP])
def test_a_read_leaves_the_tab_its_scroll_and_the_focus(still_page, size):
  stand = project_stand()
  stand.projects.extend({"metadata": {"name": f"prj-kid{n:07}"}, "spec": {"name": f"kid-{n:02}", "parent": {"kind": "Project", "id": PAY}}} for n in range(24))
  page, expect = opened_project(still_page, size, stand, tab="subprojects")
  at_rest(page, expect, "subprojects")
  scroller = f'#projects [data-panel="subprojects"]{" .nk-data-table-scroll" if size == DESKTOP else ""}'
  scroller = scroller if page.evaluate("(at) => { const node = document.querySelector(at); return node.scrollHeight > node.clientHeight + 1; }", scroller) else '#projects [data-panel="subprojects"]'
  page.evaluate("(at) => { document.querySelector(at).scrollTop = 120; }", scroller)
  stand.projects.append({"metadata": {"name": "prj-kidlast000"}, "spec": {"name": "kid-99", "parent": {"kind": "Project", "id": PAY}}})
  refresh = page.locator(TOP).get_by_role("button", name="Refresh", exact=True)
  refresh.click()
  expect(tab(page, "Subprojects").locator(".nk-itab-count")).to_have_text("27")
  at_rest(page, expect, "subprojects")
  expect(refresh).to_be_focused()
  becomes(page, "(at) => document.querySelector(at).scrollTop", 120, scroller)


@pytest.mark.parametrize("size", [PHONE, DESKTOP])
def test_with_no_environment_reef_there_is_no_such_tab(still_page, size):
  stand = project_stand()
  stand.reads["/v1/environment/environments"] = (404, {"error": {"code": "ReefMissing", "message": "no environment Reef"}})
  page, expect = opened_project(still_page, size, stand)
  expect(page.locator(f"{ROW} [role=tab] > span:first-child")).to_have_text(["Overview", "Teams", "Subprojects", "Details"])
  expect(page.locator(HEAD).locator(".nk-state-chip")).to_have_count(0)
  at_rest(page, expect, "overview")


def test_environments_that_could_not_be_read_are_said_and_have_no_count(still_page):
  stand = project_stand()
  stand.reads["/v1/environment/environments"] = (403, {"error": {"code": "Forbidden", "message": "no list of environments"}})
  page, expect = opened_project(still_page, DESKTOP, stand)
  expect(page.locator(f"{ROW} .nk-itab-count")).to_have_text(["", "", "2", "2", ""])
  expect(panel(page, "overview").get_by_role("button").first).to_contain_text("no list of environments")
  tab(page, "Environments").click()
  at_rest(page, expect, "environments")
  expect(panel(page, "environments").locator(".nk-itab-notice")).to_contain_text("no list of environments")


def test_the_tabs_of_a_project_in_portuguese(still_page):
  page, expect = opened_project(still_page, SMALL, table.failing(project_stand(), "shared-qa"))
  page.locator('[data-language="pt-BR"]').first.dispatch_event("click")
  expect(page.locator(f"{ROW} [role=tab] > span:first-child")).to_have_text(["Visão geral", "Environments", "Times", "Subprojetos", "Detalhes"])
  expect(panel(page, "overview").locator(".nk-itab-notice").get_by_role("button")).to_have_text("Ver os Environments")
  sound(page)


def test_the_new_of_a_panel_has_the_focus_again_once_its_thing_is_made(still_page):
  """The button the sheet was opened from is still the one on the screen, though the lists were read again behind it."""
  page, expect = opened_project(still_page, DESKTOP, makes_teams(project_stand()))
  for name, makes, label in (("subprojects", "New sub-project", "Subprojects"), ("teams", "New team", "Teams")):
    tab(page, label).click()
    at_rest(page, expect, name)
    button = panel(page, name).get_by_role("button", name=makes)
    button.click()
    sheet = page.locator(".nk-sheet")
    sheet.locator('input[name="name"]').fill("refunds")
    sheet.locator('[data-act="ok"]').click()
    expect(tab(page, label).locator(".nk-itab-count")).to_have_text("3")
    expect(sheet).to_have_count(0)
    expect(button).to_be_focused()


@pytest.mark.parametrize("size", [PHONE, DESKTOP])
def test_a_team_whose_members_were_not_read_says_so_and_never_none(still_page, size):
  """While they are read, and once the read is refused, whose reason is over the list: no lead and no number is a guess."""
  stand = project_stand()
  lead = org.PAYMENTS
  held = stand.hold_once("GET", f"/v1/teams/teams/{lead}")
  stand.reads[f"/v1/teams/teams/{org.ONCALL}"] = (403, {"error": {"code": "Forbidden", "message": "no members of payments-oncall"}})
  page, expect = opened_project(still_page, size, stand, tab="teams")
  at_rest(page, expect, "teams")
  teams = panel(page, "teams")
  row = lambda team: teams.locator("tr").filter(has=page.locator(f'a[data-id="{team}"]'))
  expect(row(lead)).to_contain_text("Reading…")
  expect(teams).not_to_contain_text("No lead")
  expect(teams).not_to_contain_text("0 members")
  held.set()
  expect(row(lead)).not_to_contain_text("Reading…")
  expect(row(lead)).to_contain_text("dora-lima")
  notice = teams.locator(".nk-itab-notice")
  expect(notice).to_contain_text("Members not read: payments-oncall")
  expect(notice).to_contain_text("no members of payments-oncall")
  expect(row(org.ONCALL)).not_to_contain_text("No lead")
  if size == DESKTOP:
    expect(row(org.ONCALL).locator("td").filter(has_text="–")).to_have_count(2)
  else:
    expect(row(org.ONCALL)).to_contain_text("Members not read")
    expect(row(org.ONCALL)).not_to_contain_text("0")


def test_previous_onto_the_parent_leaves_the_focus_on_previous(still_page):
  opened, expect = still_page
  page = projects.opened_on(opened, project_stand(), DESKTOP)
  table.link(page, LEDGER).click()
  tab(page, "Subprojects").click()
  at_rest(page, expect, "subprojects")
  before = page.locator('#app-step [data-step="before"]')
  before.focus()
  page.keyboard.press("Enter")
  expect(page).to_have_url(re.compile(rf"#/projects/projects/{PAY}\?tab=subprojects$"))
  expect(name_in(page, "subprojects", LEDGER)).to_be_visible()
  expect(before).to_be_focused()


@pytest.mark.parametrize("size", [PHONE, DESKTOP])
def test_teams_that_could_not_be_read_are_no_number_beside_a_sub_project(still_page, size):
  stand = project_stand()
  stand.reads["/v1/teams/teams"] = (403, {"error": {"code": "Forbidden", "message": "no list of teams"}})
  page, expect = opened_project(still_page, size, stand, tab="subprojects")
  at_rest(page, expect, "subprojects")
  row = panel(page, "subprojects").locator("tr").filter(has=page.locator(f'a[data-id="{API}"]'))
  expect(row).to_contain_text("payments-api")
  if size == DESKTOP:
    expect(row.locator("td").last).to_have_text("–")
  else:
    expect(row).not_to_contain_text("team")


@pytest.mark.parametrize("size", [PHONE, DESKTOP])
def test_a_sub_project_says_its_state_as_its_own_screen_does(still_page, size):
  page, expect = opened_project(still_page, size, table.failing(project_stand(), "api-dev"), tab="subprojects")
  at_rest(page, expect, "subprojects")
  rows = panel(page, "subprojects").locator("tr")
  expect(rows.filter(has=page.locator(f'a[data-id="{API}"]')).locator(".nk-state-chip")).to_have_text("Failed")
  # One with no Environment has no state to say.
  expect(rows.filter(has=page.locator(f'a[data-id="{LEDGER}"]')).locator(".nk-state-chip")).to_have_count(0)
