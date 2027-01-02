"""New team (#3417, the design comment on the issue; the mockup docs/specs/0017-user-onboarding/project-picker-v2.html,
fab("newTeam", "New team") and its dialog) in the real portal (index.html, app.js, teams.js, team-form.js, context.js,
actions.js, kit.css, app.css) on the Teams' stand-in API (test_teams_browser.py): the FAB "New team" on the Teams tab only
for who may create a team at the scope (can-i create teams/teams at the active Project, else at the Organization),
hidden on a refusal or a failed can-i (fail closed); the kit's sheet with Name (checked as the CLI checks it), Owner (the
context panel's pick, preselected with the active Project; the Organization only for who may create a team there) and
Access, read-only; Create's two requests as `nereus teams create` and `nereus authorization binding create` send them,
AlreadyExists under the Name, a refused binding keeping the team and saying so with its command; and the Serves card's
"Create team" when a Project cannot deploy because its team does not exist (finding 26), which opens the sheet
filled and binds again after Create. Edit team (owner, 2026-12-19, on #3417): Name and Owner locked, Access read-only with
a link to the team's Access tab, Save writing the description, only for who may update the team. Screenshot baselines
(#2706) at 390 x 844: New team's sheet, light and dark (teams-new-team), and Edit team's (teams-edit-team). Skips when
there is no browser."""
import copy
import json
import pathlib

import pytest

HERE = pathlib.Path(__file__).resolve().parent


def load(name, path):
  import importlib.machinery
  import importlib.util
  loader = importlib.machinery.SourceFileLoader(name, str(path))
  module = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
  loader.exec_module(module)
  return module


teams = load("teams_browser", HERE / "test_teams_browser.py")
org = teams.org
baseline = teams.baseline
still_page = teams.still_page
portal_page = load("portal_navigation_new_team", HERE / "test_portal_navigation_browser.py").portal_page
serves = load("environment_serves_new_team", HERE / "test_portal_environment_serves_browser.py")
NOW, PHONE, DESK = teams.NOW, teams.PHONE, teams.DESK
ORG, PAY, CHECKOUT = org.ORG, org.PAY, org.CHECKOUT
ALLOWED = (200, {"allowed": True})
TEAM_CREATE = "nereus teams create {name} \\\n    --owner project/{path}"
BINDING_CREATE = "nereus authorization binding create {name}-developer \\\n    --role developer \\\n    --team {name} \\\n    --owner project/{path}"


class Stand(teams.Stand):
  """The Teams' stand, with a team created (PUT /v1/teams/teams/<name>, refused 409 AlreadyExists when its owner holds
  that NAME) and a binding created (PUT /v1/authorization/bindings/<name>), as teams_routes and authorization_routes
  answer them."""

  def __init__(self, can_teams=None, can_update=None, **kwargs):
    super().__init__(**kwargs)
    # can-i update teams/teams by owner id (Edit team): allowed at payments unless a test says otherwise.
    self.can_update = can_update if can_update is not None else {PAY: ALLOWED}
    # can-i create teams/teams by owner id: allowed at payments and at the Organization unless a test says otherwise.
    for owner, answer in (can_teams if can_teams is not None else {PAY: ALLOWED, ORG: ALLOWED}).items():
      self.can[("teams", owner)] = answer
    self.made = 0

  def wrote(self, method, path, body):
    if (method, path) == ("POST", "/v1/authorization/can-i") and body.get("verb") == "update":
      return self.can_update.get((body.get("owner") or {}).get("id"), (200, {"allowed": False})) if body.get("kinds") == "teams" else (200, {"allowed": False})
    if method == "PUT" and path.startswith("/v1/teams/teams/"):
      name = path.rsplit("/", 1)[1]
      found = next((each for each in self.teams if each["metadata"]["name"] == name), None)
      if found is not None and not body.get("mustNotExist"):
        found["spec"] = {**body["spec"], "name": found["spec"]["name"]}
        return 200, {"result": "configured", "existed": True, "id": name, "object": found}
      owner = body["spec"]["owner"]
      if any(each["spec"]["name"] == name and each["spec"]["owner"]["id"] == owner["id"] for each in self.teams):
        return 409, {"error": {"code": "AlreadyExists", "message": f"teams/teams/{name} already exists on project/payments"}}
      self.made += 1
      made = f"team-new{self.made:06d}"
      # Made at the page's frozen clock (NOW), as the API stamps creationTimestamp.
      self.teams.append({"metadata": {"name": made, "creationTimestamp": NOW}, "spec": {"name": name, "owner": owner}})
      self.members[made] = []
      return 200, {"result": "created", "existed": False, "id": made, "object": {"metadata": {"name": made}, "spec": {"name": name, "owner": owner}}}
    if method == "PUT" and path.startswith("/v1/authorization/bindings/"):
      name = path.rsplit("/", 1)[1]
      self.reads["/v1/authorization/bindings"][1]["items"].append({"metadata": {"name": name}, "spec": body["spec"]})
      return 200, {"result": "created", "existed": False, "object": {"metadata": {"name": name}, "spec": body["spec"]}}
    return super().wrote(method, path, body)


def opened_with(opened, stand, size, project=None, scheme="light"):
  """The Teams tab, with project the active one (None: All Projects)."""
  page = opened(stand, size, scheme, NOW, "#/teams")
  page.locator("#teams:not([hidden]) #teams-split:not([data-loading])").wait_for()
  if project:
    page.evaluate(f"window.localStorage.setItem('nereus.project', JSON.stringify({{'{ORG}': '{project}'}}))")
    page.reload()
    page.locator("#teams:not([hidden]) #teams-split:not([data-loading])").wait_for()
  page.evaluate(org.STAND_INS, False)
  return page


def until(page, check, tries=50):
  """Polls a check in the page (wait_for_function evaluates a string, which the portal's CSP refuses)."""
  for _ in range(tries):
    if page.evaluate(check):
      return
    page.wait_for_timeout(100)
  pytest.fail(f"never true: {check}")


def sent_until(page, stand, method, path, count=1, tries=50):
  """The bodies sent to path, once count of them arrived (the stand records them as they come)."""
  for _ in range(tries):
    found = stand.sent(method, path)
    if len(found) >= count:
      return found
    page.wait_for_timeout(100)
  pytest.fail(f"never sent {count}: {method} {path}")


def runs(page, expect, form):
  """The command of the form, behind its Show CLI command button: the sheet draws none (#3409)."""
  expect(form.locator("pre")).to_have_count(0)
  form.locator('[data-act="cli"]').click()
  return expect(page.locator(".nk-cli .nk-term pre"))


def shut(page, expect):
  page.keyboard.press("Escape")
  expect(page.locator(".nk-cli")).to_have_count(0)
  # The pointer leaves the button, so a picture taken next shows it at rest.
  page.mouse.move(0, 0)


def sheet(page):
  return page.locator('.nk-sheet[aria-label="New team"]')


def new_team_from_the_fab(page, expect, label="New team", dial="Create"):
  """New team from the FAB (#3509): on a desktop's Teams tab the first team is chosen beside the list, so New team is a
  choice of the dial, after Add member (owner's decision 3); elsewhere the + is New team itself."""
  fab = page.locator("#shell-fab")
  if page.viewport_size["width"] >= 748 and "#/teams" in page.url:
    expect(fab).to_have_attribute("aria-label", dial)
    fab.click()
    page.locator("#shell-fab-items").get_by_role("menuitem", name=label, exact=True).click()
  else:
    expect(fab).to_have_attribute("aria-label", label)
    fab.click()


def open_sheet(page, expect):
  new_team_from_the_fab(page, expect)
  expect(sheet(page)).to_be_visible()
  return sheet(page)


def is_green(expect, form, title):
  """The outcome says it over the form, which then goes (#4470); test_teams_outcome_browser.py has the rest of it."""
  expect(form.locator('.nk-outcome[data-kind="saved"]')).to_have_accessible_name(title)
  expect(form).to_have_count(0)


def is_red(expect, form, title):
  """Not made, or nobody knows, and back to the form."""
  red = form.locator('.nk-outcome[data-kind="failed"]')
  expect(red).to_have_accessible_name(title)
  red.locator('[data-act="form"]').click()
  expect(form.locator(".nk-outcome")).to_have_count(0)


def asked_teams(stand):
  return [each for each in stand.sent("POST", "/v1/authorization/can-i") if each.get("kinds") == "teams"]


# ---- The FAB follows the person's rights.

@pytest.mark.parametrize("size", [PHONE, DESK])
def test_new_team_is_the_teams_tab_s_fab_for_who_may_create_a_team_at_the_active_project(still_page, size):
  opened, expect = still_page
  stand = Stand()
  page = opened_with(opened, stand, size, project=PAY)
  if size == DESK:
    # The first team is chosen beside the list: the dial holds Add member into it, then New team (#3509).
    expect(page.locator("#shell-fab")).to_have_attribute("aria-label", "Create")
    page.locator("#shell-fab").click()
    expect(page.locator("#shell-fab-items .nk-fab-menu-item")).to_have_text(["Add member", "New team"])
    page.keyboard.press("Escape")
  else:
    expect(page.locator("#shell-fab")).to_have_attribute("aria-label", "New team")
  # Asked as `nereus authorization can-i create teams/teams --project payments` asks it.
  assert {"verb": "create", "reef": "teams", "kinds": "teams", "owner": {"kind": "project", "id": PAY}} in asked_teams(stand)
  # The other tabs keep their own FAB: Add member on Members.
  page.locator('#reef-tabs [data-own="members"]').click()
  expect(page.locator("#shell-fab")).to_have_attribute("aria-label", "Add member")


@pytest.mark.parametrize("answer", [(200, {"allowed": False}), (500, {"error": {"code": "Internal", "message": "can-i failed"}}), (200, {"nothing": "here"})])
def test_no_new_team_when_can_i_refuses_or_fails(still_page, answer):
  opened, expect = still_page
  stand = Stand(can_teams={PAY: answer, ORG: answer})
  page = opened_with(opened, stand, DESK, project=PAY)
  expect(page.locator("#teams-rows [data-kind=team]").first).to_be_visible()
  # can-i answered, and drawn: an absence asserted after it is no answer still pending.
  expect(page.locator("#teams")).to_have_attribute("data-can-team", "no")
  # No New team: the first team, chosen beside the list, keeps only Add member into it (#3509).
  expect(page.locator("#shell-fab")).to_have_attribute("aria-label", "Add member")
  page.locator('#reef-tabs [data-own="members"]').click()
  expect(page.locator("#shell-fab")).to_have_attribute("aria-label", "Add member")
  page.locator('#reef-tabs [data-own="teams"]').click()
  expect(page.locator("#shell-fab")).to_have_attribute("aria-label", "Add member")


def test_no_new_team_while_can_i_has_not_answered(still_page):
  opened, expect = still_page
  stand = Stand()
  held = stand.hold("POST", "/v1/authorization/can-i")
  page = opened(stand, DESK, "light", NOW, "#/teams")
  expect(page.locator("#teams:not([hidden])")).to_be_visible()
  expect(page.locator("#shell-fab-zone")).to_be_hidden()
  held.set()
  # The first team chosen beside the list: the dial, New team after Add member (#3509).
  expect(page.locator("#shell-fab")).to_have_attribute("aria-label", "Create")
  page.locator("#shell-fab").click()
  expect(page.locator("#shell-fab-items .nk-fab-menu-item")).to_have_text(["Add member", "New team"])


# ---- The sheet and Create.

@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("size", [PHONE, DESK])
def test_create_sends_the_team_then_its_developer_binding_and_chooses_the_new_team(still_page, size, scheme):
  opened, expect = still_page
  stand = Stand()
  page = opened_with(opened, stand, size, project=PAY, scheme=scheme)
  form = open_sheet(page, expect)
  # Name, empty and required; Owner, the active Project; Access, read-only: the binding the team is created with.
  name = form.locator('input[name="name"]')
  expect(name).to_have_value("")
  expect(name).to_be_focused()
  expect(form.locator("#team-new-owner .team-owner-path")).to_have_text("payments")
  expect(form.locator("#team-new-owner-help")).to_have_text("A Project, the active one")
  expect(form.locator("#team-new-access")).to_have_text("developer · payments")
  runs(page, expect, form).to_have_text("$ " + TEAM_CREATE.format(name="<name>", path="example/payments") + "\n" + BINDING_CREATE.format(name="<name>", path="example/payments"))
  shut(page, expect)
  name.fill("audit")
  runs(page, expect, form).to_have_text("$ " + TEAM_CREATE.format(name="audit", path="example/payments") + "\n" + BINDING_CREATE.format(name="audit", path="example/payments"))
  shut(page, expect)
  if size == PHONE:
    page.evaluate("document.activeElement && document.activeElement.blur()")
    baseline.assert_no_overflow(page)
    baseline.matches(page, baseline.split_name("teams-new-team", size, scheme))
  form.locator('[data-act="ok"]').click()
  is_green(expect, form, "Team audit created")
  # The two requests, as the CLI sends them: the team, made only if it is new, then its developer binding on the Project.
  assert sent_until(page, stand, "PUT", "/v1/teams/teams/audit") == [{"spec": {"owner": {"kind": "Project", "id": PAY}}, "mustNotExist": True}]
  assert sent_until(page, stand, "PUT", "/v1/authorization/bindings/audit-developer") == [
    {"spec": {"role": "developer", "team": "audit", "owner": {"kind": "Project", "id": PAY}}, "mustNotExist": True}]
  # The new team is chosen in the list.
  expect(page.locator("#teams-name")).to_have_text("audit")
  expect(page).to_have_url(f"{stand.url}/#/teams/teams/team-new000001")


def test_a_name_the_cli_would_refuse_is_said_under_the_name_and_sends_nothing(still_page):
  opened, expect = still_page
  stand = Stand()
  page = opened_with(opened, stand, DESK, project=PAY)
  form = open_sheet(page, expect)
  form.locator('[data-act="ok"]').click()
  expect(form.locator(".nk-field-error").first).to_have_text("Name is required.")
  form.locator('input[name="name"]').fill("Audit_1")
  form.locator('[data-act="ok"]').click()
  expect(form.locator(".nk-field-error").first).to_have_text(
    "lowercase letters, digits and '-', starting with a letter, ending in a letter or digit, at most 63")
  expect(form.locator('input[name="name"]')).to_have_attribute("aria-invalid", "true")
  expect(form).to_be_visible()
  assert [each for each in stand.requests if each[0] == "PUT"] == []


def test_already_exists_stays_in_the_sheet_under_the_name_and_sends_no_binding(still_page):
  opened, expect = still_page
  stand = Stand()
  page = opened_with(opened, stand, DESK, project=PAY)
  form = open_sheet(page, expect)
  form.locator('input[name="name"]').fill("payments")
  form.locator('[data-act="ok"]').click()
  expect(form.locator(".nk-field-error").first).to_have_text("teams/teams/payments already exists on project/payments")
  expect(form).to_be_visible()
  expect(form.locator('[data-act="ok"]')).to_be_enabled()
  assert len(sent_until(page, stand, "PUT", "/v1/teams/teams/payments")) == 1
  assert stand.sent("PUT", "/v1/authorization/bindings/payments-developer") == []
  # Another name, and Create goes through.
  form.locator('input[name="name"]').fill("audit")
  form.locator('[data-act="ok"]').click()
  is_green(expect, form, "Team audit created")


def test_a_refused_binding_keeps_the_team_and_says_so_with_the_command_that_gives_it(still_page):
  opened, expect = still_page
  stand = Stand()
  stand.answers[("PUT", "/v1/authorization/bindings/audit-developer")] = (403, {"error": {"code": "Forbidden", "message": "you may not create bindings on project/payments"}})
  page = opened_with(opened, stand, DESK, project=PAY)
  form = open_sheet(page, expect)
  form.locator('input[name="name"]').fill("audit")
  form.locator('[data-act="ok"]').click()
  expect(form).to_have_count(0)
  snack = page.locator(".nk-snack")
  expect(snack.locator("p")).to_have_text(["Team audit created, without its developer binding", "you may not create bindings on project/payments"])
  # The team stays, chosen in the list; the command that gives the binding, from the snack.
  expect(page.locator("#teams-name")).to_have_text("audit")
  snack.locator(".nk-snack-action").click()
  expect(page.locator(".nk-cli .nk-term pre")).to_have_text("$ " + BINDING_CREATE.format(name="audit", path="example/payments"))
  assert stand.sent("DELETE", "/v1/teams/teams/audit") == []


@pytest.mark.parametrize("named", [True, False])
def test_new_team_in_a_sub_project_names_its_owner_as_the_cli_finds_it(still_page, named):
  """#3693: two levels down, both commands and the refused binding's take the path of NAMEs from the Organization; the
  Project's id alone while the Organization's NAME is not known. The Owner on screen stays the path without it."""
  opened, expect = still_page
  me = org.ME if named else {**org.ME, "organizations": [{**each, "name": ""} for each in org.ME["organizations"]]}
  stand = Stand(can_teams={org.HOOKS: ALLOWED}, me=me)
  stand.projects.extend(copy.deepcopy(org.SUBPROJECTS))
  stand.answers[("PUT", "/v1/authorization/bindings/audit-developer")] = (403, {"error": {"code": "Forbidden", "message": "you may not create bindings there"}})
  page = opened_with(opened, stand, DESK, project=org.HOOKS)
  path = "example/payments/payments-api/webhooks" if named else org.HOOKS
  # No team there yet, so nothing is chosen and the + is New team itself.
  expect(page.locator("#shell-fab")).to_have_attribute("aria-label", "New team")
  page.locator("#shell-fab").click()
  form = sheet(page)
  expect(form.locator("#team-new-owner .team-owner-path")).to_have_text("payments › payments-api › webhooks")
  form.locator('input[name="name"]').fill("audit")
  runs(page, expect, form).to_have_text("$ " + TEAM_CREATE.format(name="audit", path=path) + "\n" + BINDING_CREATE.format(name="audit", path=path))
  shut(page, expect)
  form.locator('[data-act="ok"]').click()
  page.locator(".nk-snack .nk-snack-action").click()
  expect(page.locator(".nk-cli .nk-term pre")).to_have_text("$ " + BINDING_CREATE.format(name="audit", path=path))


def test_the_owner_is_the_context_panel_s_pick_and_the_active_project_stays(still_page):
  opened, expect = still_page
  stand = Stand(can_teams={PAY: ALLOWED, ORG: (200, {"allowed": False})})
  page = opened_with(opened, stand, DESK, project=PAY)
  form = open_sheet(page, expect)
  form.locator("#team-new-owner").click()
  panel = page.locator('#context-panel[data-for="one"]')
  expect(panel.locator(".nk-sheet-title")).to_have_text("Owner of this team")
  expect(panel.locator(".nk-picker-scope")).to_have_text("Only for this form: the active Project stays payments.")
  # Only who may create a team at the Organization gets it as an owner.
  expect(panel.locator('.nk-pick-choose[data-id=""]')).to_have_count(0)
  panel.locator(f'.nk-pick-choose[data-id="{CHECKOUT}"]').click()
  expect(panel).to_have_count(0)
  expect(form.locator("#team-new-owner .team-owner-path")).to_have_text("checkout")
  expect(form.locator("#team-new-owner-help")).to_have_text("A Project")
  expect(form.locator("#team-new-access")).to_have_text("developer · checkout")
  form.locator('input[name="name"]').fill("audit")
  runs(page, expect, form).to_contain_text("--owner project/example/checkout")
  shut(page, expect)
  # The bar's context did not move.
  until(page, f"JSON.parse(window.localStorage.getItem('nereus.project'))['{ORG}'] === '{PAY}'")
  form.locator('[data-act="ok"]').click()
  expect(form).to_have_count(0)
  assert sent_until(page, stand, "PUT", "/v1/teams/teams/audit") == [{"spec": {"owner": {"kind": "Project", "id": CHECKOUT}}, "mustNotExist": True}]


def test_an_organization_administrator_may_make_a_team_of_the_organization_with_no_binding(still_page):
  opened, expect = still_page
  stand = Stand()
  page = opened_with(opened, stand, DESK)
  form = open_sheet(page, expect)
  # With All Projects, the scope is the Organization: preselected, and no Access.
  expect(form.locator("#team-new-owner .team-owner-path")).to_have_text("example")
  expect(form.locator("#team-new-owner-help")).to_have_text("The Organization")
  expect(form.locator("#team-new-access")).to_be_hidden()
  form.locator('input[name="name"]').fill("oncall")
  runs(page, expect, form).to_have_text("$ nereus teams create oncall \\\n    --owner organization/example")
  shut(page, expect)
  form.locator("#team-new-owner").click()
  panel = page.locator('#context-panel[data-for="one"]')
  expect(panel.locator('.nk-pick-choose[data-id=""]')).to_have_attribute("aria-checked", "true")
  page.keyboard.press("Escape")
  expect(panel).to_have_count(0)
  form.locator('[data-act="ok"]').click()
  is_green(expect, form, "Team oncall created")
  assert sent_until(page, stand, "PUT", "/v1/teams/teams/oncall") == [{"spec": {"owner": {"kind": "Organization", "id": ORG}}, "mustNotExist": True}]
  assert [each for each in stand.requests if each[0] == "PUT" and "/bindings/" in each[1]] == []


def test_new_team_on_an_opened_project_s_teams_tab_is_owned_by_that_project(still_page):
  opened, expect = still_page
  stand = Stand(can_teams={CHECKOUT: ALLOWED})
  page = opened(stand, DESK, "light", NOW, f"#/projects/projects/{CHECKOUT}?tab=teams")
  page.locator("#projects:not([hidden]) #projects-split:not([data-loading])").wait_for()
  # The tab's own button makes what goes into it (#4869).
  tools = page.locator("#projects-item-panel-teams .nk-itab-panel-head button")
  expect(tools).to_have_text(["New team"])
  tools.click()
  form = sheet(page)
  expect(form.locator("#team-new-owner .team-owner-path")).to_have_text("checkout")
  expect(form.locator("#team-new-access")).to_have_text("developer · checkout")
  form.locator('input[name="name"]').fill("audit")
  form.locator('[data-act="ok"]').click()
  is_green(expect, form, "Team audit created")
  assert sent_until(page, stand, "PUT", "/v1/teams/teams/audit") == [{"spec": {"owner": {"kind": "Project", "id": CHECKOUT}}, "mustNotExist": True}]
  # The Project's Teams tab lists it.
  expect(page.locator("#projects-item-panel-teams [data-kind=team]", has_text="audit")).to_have_count(1)
  # Only on its Teams tab.
  page.locator("#projects-item-tab-subprojects").click()
  expect(page.locator("#projects-item-tab-subprojects")).to_have_attribute("aria-selected", "true")
  expect(page.locator("#projects-item-panel-subprojects").get_by_role("button", name="New team")).to_have_count(0)


# ---- Edit team (owner, 2026-12-19, on #3417): read-only Name and Owner, Access read-only, Save writes the description.

EDIT_COMMAND = "$ nereus teams get payments \\\n    --output yaml > payments.yaml\nnereus teams apply \\\n    --from-file payments.yaml"


def edit_sheet(page):
  return page.locator('.nk-sheet[aria-label="Edit team payments"]')


@pytest.mark.parametrize("size", [PHONE, DESK])
def test_edit_team_locks_name_and_owner_shows_access_and_saves_the_description(still_page, size):
  opened, expect = still_page
  stand = Stand()
  page = opened_with(opened, stand, size, project=PAY)
  page.evaluate(f"() => {{ window.location.hash = '#/teams/teams/{teams.PAYMENTS}'; }}")
  expect(page.locator("#teams-name")).to_have_text("payments")
  edit = page.locator('#teams-one [data-role="edit"]')
  expect(edit).to_have_text("Edit")
  # Asked as `nereus authorization can-i update teams/teams --project payments` asks it.
  assert {"verb": "update", "reef": "teams", "kinds": "teams", "owner": {"kind": "project", "id": PAY}} in stand.sent("POST", "/v1/authorization/can-i")
  edit.click()
  form = edit_sheet(page)
  expect(form).to_be_visible()
  name = form.locator('input[name="name"]')
  expect(name).to_have_value("payments")
  expect(name).to_have_attribute("readonly", "")
  expect(form.locator("#team-edit-owner .team-owner-path")).to_have_text("payments")
  expect(form.locator("#team-edit-owner")).to_be_disabled()
  expect(form.locator("#team-edit-owner-help")).to_have_text("A team does not move to another Project: create it there")
  expect(form.locator(".team-lock")).to_have_count(2)
  expect(form.locator("#team-edit-access .team-access-row")).to_have_text(["developer · payments", "team-lead · payments · tech-lead only"])
  expect(form.locator("#team-edit-access a")).to_have_attribute("href", f"#/teams/open/{teams.PAYMENTS}/access")
  runs(page, expect, form).to_have_text(EDIT_COMMAND)
  shut(page, expect)
  if size == PHONE:
    page.evaluate("document.activeElement && document.activeElement.blur()")
    baseline.assert_no_overflow(page)
    baseline.matches(page, baseline.split_name("teams-edit-team", size, "light"))
  form.locator('input[name="description"]').fill("Pays the bills")
  form.locator('[data-act="ok"]').click()
  # Its end, green or red, is test_save_outcome_browser.py's (#4461).
  expect(form.locator('.nk-outcome[data-kind="saved"]')).to_be_visible()
  expect(form).to_have_count(0)
  # The owner it has, never another: only the description changes.
  assert sent_until(page, stand, "PUT", f"/v1/teams/teams/{teams.PAYMENTS}") == [
    {"spec": {"owner": {"kind": "Project", "id": PAY}, "description": "Pays the bills"}, "mustNotExist": False}]


@pytest.mark.parametrize("answer", [(200, {"allowed": False}), (500, {"error": {"code": "Internal", "message": "can-i failed"}}), (200, {"nothing": "here"})])
def test_no_edit_team_when_can_i_refuses_or_fails(still_page, answer):
  opened, expect = still_page
  stand = Stand(can_update={PAY: answer})
  page = opened_with(opened, stand, DESK, project=PAY)
  page.evaluate(f"() => {{ window.location.hash = '#/teams/teams/{teams.PAYMENTS}'; }}")
  expect(page.locator("#teams-name")).to_have_text("payments")
  expect(page.locator('#teams-one [data-role="open"]')).to_be_visible()
  expect(page.locator("#teams-one")).to_have_attribute("data-can-edit", "no")
  expect(page.locator('#teams-one [data-role="edit"]')).to_have_count(0)


def test_a_refused_save_says_so_over_the_edit_sheet_in_the_api_s_words(still_page):
  opened, expect = still_page
  stand = Stand()
  stand.answers[("PUT", f"/v1/teams/teams/{teams.PAYMENTS}")] = (403, {"error": {"code": "Forbidden", "message": "you may not update teams on project/payments"}})
  page = opened_with(opened, stand, DESK, project=PAY)
  page.evaluate(f"() => {{ window.location.hash = '#/teams/teams/{teams.PAYMENTS}'; }}")
  page.locator('#teams-one [data-role="edit"]').click()
  form = edit_sheet(page)
  form.locator('input[name="description"]').fill("Pays the bills")
  form.locator('[data-act="ok"]').click()
  expect(form.locator(".nk-outcome-why p").first).to_have_text("you may not update teams on project/payments")
  expect(form).to_be_visible()


# ---- The Serves card (finding 26): Create team in place of Bind again.

ENV = serves.ENV
CAN_I = "POST /v1/authorization/can-i"


def team_stand(open_page, rows, can=ALLOWED, width=1440, height=900, scheme="light"):
  api = serves.with_deployers(serves.serving(), rows)
  api[CAN_I] = can
  page = serves.navigation.environments(serves.navigation.home(open_page([], width=width, height=height, scheme=scheme, api=api)))
  page.evaluate("() => { window.location.hash = '#/environments/shop-dev'; }")
  page.locator("#env-name").filter(has_text="shop-dev").wait_for()
  return page


@pytest.mark.parametrize("size", [(390, 844), (1440, 900)])
def test_the_serves_card_offers_new_team_for_a_project_whose_team_does_not_exist_and_binds_again_after_create(portal_page, size):
  open_page, expect = portal_page
  page = team_stand(open_page, serves.deployers("bound", "bound", "bound", "bound", "TeamMissing", "bound"), width=size[0], height=size[1])
  new = page.locator('#env-serves-stuck-rows [data-step="team"]')
  expect(new).to_have_text(["Create team"])
  # Binding again cannot help until the team exists: it is not offered.
  expect(page.locator('#env-serves-stuck-rows [data-step="bind"]')).to_have_count(0)
  # Asked at the Project the team would sit on.
  asked = [body for key, body in page.stand.bodies if key == CAN_I and body.get("kinds") == "teams"]
  assert {"verb": "create", "reef": "teams", "kinds": "teams", "owner": {"kind": "project", "id": "prj-website"}} in asked, asked
  new.click()
  form = sheet(page)
  expect(form).to_be_visible()
  expect(form.locator('input[name="name"]')).to_have_value("website")
  # The team the Project misses, no other: Name and Owner locked, as Edit draws them.
  expect(form.locator('input[name="name"]')).to_have_attribute("readonly", "")
  expect(form.locator("#team-new-owner")).to_be_disabled()
  expect(form.locator("#team-new-owner .team-owner-path")).to_have_text("website")
  expect(form.locator("#team-new-access")).to_have_text("developer · website")
  # The team exists after Create: the next read says the Project deploys.
  page.stand.api["PUT /v1/teams/teams/website"] = (200, {"result": "created", "id": "team-website01", "object": {"metadata": {"name": "team-website01"}}})
  page.stand.api["PUT /v1/authorization/bindings/website-developer"] = (200, {"result": "created", "object": {}})
  page.stand.api[f"PUT {ENV}/shop-dev"] = (200, {"result": "configured"})
  page.stand.api[f"{ENV}/shop-dev"] = serves.with_deployers(serves.serving(), serves.deployers("bound", "bound", "bound", "bound", "bound", "bound"))[f"{ENV}/shop-dev"]
  form.locator('[data-act="ok"]').click()
  expect(form).to_have_count(0)
  expect(page.locator(".nk-snack .nk-snack-text")).to_have_text("Bound: website's team may deploy into shop-dev")
  expect(page.locator("#env-serves-stuck")).to_be_hidden()
  keys = [key for key, _ in page.stand.bodies if key.startswith("PUT ")]
  assert keys == ["PUT /v1/teams/teams/website", "PUT /v1/authorization/bindings/website-developer", f"PUT {ENV}/shop-dev"], keys
  bodies = dict(page.stand.bodies)
  assert bodies["PUT /v1/teams/teams/website"] == {"spec": {"owner": {"kind": "Project", "id": "prj-website"}}, "mustNotExist": True}
  assert bodies["PUT /v1/authorization/bindings/website-developer"] == {"spec": {"role": "developer", "team": "website", "owner": {"kind": "Project", "id": "prj-website"}}, "mustNotExist": True}


@pytest.mark.parametrize("can", [(200, {"allowed": False}), (500, {"error": {"code": "Internal", "message": "can-i failed"}}), (200, {"nothing": "here"})])
def test_the_serves_card_gives_the_teams_link_in_place_of_bind_again_for_who_may_not_create_the_team(portal_page, can):
  open_page, expect = portal_page
  page = team_stand(open_page, serves.deployers("bound", "bound", "bound", "bound", "TeamMissing", "bound"), can=can)
  expect(page.locator("#env-serves-stuck")).to_have_attribute("data-can-team", "no")
  # Bind again cannot help (NDS M3, the owner, 2026-12-24): test_portal_environment_serves_browser.py holds the words.
  expect(page.locator('#env-serves-stuck-rows [data-step="bind"]')).to_have_count(0)
  expect(page.locator("#env-serves-stuck-rows button")).to_have_text(["Open teams"])
  expect(page.locator('#env-serves-stuck-rows [data-step="team"]')).to_have_count(0)


def test_the_serves_card_keeps_bind_again_beside_new_team_when_another_project_is_stuck_for_another_reason(portal_page):
  open_page, expect = portal_page
  rows = serves.deployers("bound", "bound", "bound", "bound", "TeamMissing", "NotWritten")
  page = team_stand(open_page, rows)
  expect(page.locator('#env-serves-stuck-rows [data-step="team"]')).to_have_text(["Create team"])
  expect(page.locator('#env-serves-stuck-rows [data-step="bind"]')).to_have_text("Bind again")


def test_the_new_team_words_have_both_languages():
  """Every word of the sheet and of the Serves card's button, in English and in Portuguese (the word tables)."""
  import re
  import shutil
  import subprocess
  if not shutil.which("node"):
    pytest.skip("no node")
  portal = HERE.parents[2] / "controllers" / "nereus-portal" / "static"
  script = (
    "const m = await import(process.argv[1]);"
    "const en = m.textOf('en'), pt = m.textOf('pt-BR');"
    "console.log(JSON.stringify({ en: Object.keys(en).sort(), pt: Object.keys(pt).sort(), same: Object.keys(en).filter((k) => typeof en[k] === 'string' && en[k] === pt[k]) }));"
  )
  found = subprocess.run(["node", "--input-type=module", "-e", script, str(portal / "team-form.js")], capture_output=True, text=True, check=False)
  assert found.returncode == 0, found.stderr
  answer = json.loads(found.stdout)
  assert answer["en"] and answer["en"] == answer["pt"], answer
  # Only the words that read the same in both languages (Name, Owner...) may match: none here but the kit's.
  assert answer["same"] == [], answer["same"]
  # The Serves card's button, in both of app.js's tables.
  app = (portal / "app.js").read_text()
  assert len(re.findall(r"^\s+deployNewTeam: ", app, re.MULTILINE)) == 2


# ---- Review of 9baf18a3.

def test_a_rejected_can_i_fetch_shows_no_new_team(still_page):
  """The can-i fetch itself fails (the connection refused): no New team, fail closed."""
  opened, expect = still_page
  stand = Stand()
  page = opened(stand, DESK, "light", NOW, "#/profile/profile")
  page.locator("#profile:not([hidden])").wait_for()
  page.route("**/v1/authorization/can-i", lambda route: route.abort() if json.loads(route.request.post_data or "{}").get("kinds") == "teams" else route.continue_())
  page.evaluate("() => { window.location.hash = '#/teams'; }")
  expect(page.locator("#teams-rows [data-kind=team]").first).to_be_visible()
  expect(page.locator("#teams")).to_have_attribute("data-can-team", "no")
  # No New team: the chosen team keeps only Add member into it (#3509).
  expect(page.locator("#shell-fab")).to_have_attribute("aria-label", "Add member")


def test_a_slow_create_keeps_the_sheet_busy_a_double_click_sends_one_and_escape_waits(still_page):
  opened, expect = still_page
  stand = Stand()
  held = stand.hold("PUT", "/v1/authorization/bindings/audit-developer")
  page = opened_with(opened, stand, DESK, project=PAY)
  form = open_sheet(page, expect)
  form.locator('input[name="name"]').fill("audit")
  form.locator('[data-act="ok"]').dblclick()
  # The team is sent, then its binding, inside the save: the sheet stays, busy, and Escape does not close it.
  sent_until(page, stand, "PUT", "/v1/authorization/bindings/audit-developer")
  expect(form.locator('[data-act="ok"]')).to_have_attribute("aria-busy", "true")
  expect(form.locator('[data-act="cancel"]')).to_be_disabled()
  # No modal opens over a sheet about to go away (#3409).
  expect(form.locator('[data-act="cli"]')).to_be_disabled()
  page.keyboard.press("Escape")
  expect(form).to_be_visible()
  held.set()
  is_green(expect, form, "Team audit created")
  assert len(stand.sent("PUT", "/v1/teams/teams/audit")) == 1
  assert len(stand.sent("PUT", "/v1/authorization/bindings/audit-developer")) == 1


def test_a_refused_create_gives_the_show_button_back(still_page):
  """#3409: while the save runs the Show button waits with the sheet's others; refused, the sheet stays and it opens again."""
  opened, expect = still_page
  stand = Stand()
  stand.answers[("PUT", "/v1/teams/teams/audit")] = (403, {"error": {"code": "Forbidden", "message": "you may not create teams on project/payments"}})
  held = stand.hold("PUT", "/v1/teams/teams/audit")
  page = opened_with(opened, stand, DESK, project=PAY)
  form = open_sheet(page, expect)
  form.locator('input[name="name"]').fill("audit")
  form.locator('[data-act="ok"]').click()
  expect(form.locator('[data-act="ok"]')).to_have_attribute("aria-busy", "true")
  expect(form.locator('[data-act="cli"]')).to_be_disabled()
  held.set()
  is_red(expect, form, "Team audit was not created")
  expect(form.locator('[data-act="cli"]')).to_be_enabled()
  runs(page, expect, form).to_contain_text("nereus teams create audit")
  shut(page, expect)
  expect(form.locator('[data-act="cli"]')).to_be_focused()


def test_a_create_whose_answer_was_lost_goes_on_to_the_binding_on_the_next_try(still_page):
  """The API applied the team and the answer never came: the next Create's AlreadyExists for that name and owner is the
  team made, and the binding is written."""
  opened, expect = still_page
  stand = Stand()
  stand.dropped.add(("PUT", "/v1/teams/teams/audit"))
  page = opened_with(opened, stand, DESK, project=PAY)
  form = open_sheet(page, expect)
  form.locator('input[name="name"]').fill("audit")
  form.locator('[data-act="ok"]').click()
  is_red(expect, form, "Team audit may not have been created")
  stand.dropped.clear()
  form.locator('[data-act="ok"]').click()
  is_green(expect, form, "Team audit created")
  assert sent_until(page, stand, "PUT", "/v1/authorization/bindings/audit-developer") == [
    {"spec": {"role": "developer", "team": "audit", "owner": {"kind": "Project", "id": PAY}}, "mustNotExist": True}]
  # Its id read by its NAME: the new team is chosen in the list.
  expect(page.locator("#teams-name")).to_have_text("audit")


def test_a_project_s_team_name_leaves_room_for_its_binding_s_name(still_page):
  opened, expect = still_page
  stand = Stand()
  page = opened_with(opened, stand, DESK, project=PAY)
  form = open_sheet(page, expect)
  form.locator('input[name="name"]').fill("a" * 54)
  form.locator('[data-act="ok"]').click()
  expect(form.locator(".nk-field-error").first).to_have_text("at most 53 characters in a Project: its binding adds -developer, and a name has at most 63")
  form.locator('input[name="name"]').fill("a" * 53)
  form.locator('[data-act="ok"]').click()
  expect(form).to_have_count(0)
  assert stand.sent("PUT", f"/v1/teams/teams/{'a' * 54}") == []
  assert len(sent_until(page, stand, "PUT", f"/v1/authorization/bindings/{'a' * 53}-developer")) == 1


def test_the_edit_sheet_s_access_link_waits_while_it_saves(still_page):
  opened, expect = still_page
  stand = Stand()
  held = stand.hold("PUT", f"/v1/teams/teams/{teams.PAYMENTS}")
  page = opened_with(opened, stand, DESK, project=PAY)
  page.evaluate(f"() => {{ window.location.hash = '#/teams/teams/{teams.PAYMENTS}'; }}")
  page.locator('#teams-one [data-role="edit"]').click()
  form = edit_sheet(page)
  form.locator('input[name="description"]').fill("Pays the bills")
  form.locator('[data-act="ok"]').click()
  sent_until(page, stand, "PUT", f"/v1/teams/teams/{teams.PAYMENTS}")
  form.locator("#team-edit-access a").click()
  expect(form).to_be_visible()
  expect(page).to_have_url(f"{stand.url}/#/teams/teams/{teams.PAYMENTS}")
  held.set()
  expect(form).to_have_count(0)


def test_the_sheet_speaks_portuguese(still_page):
  opened, expect = still_page
  stand = Stand()
  page = opened(stand, DESK, "light", NOW, "#/teams")
  page.locator("#teams:not([hidden])").wait_for()
  page.evaluate(f"window.localStorage.setItem('nereus.language', 'pt-BR'); window.localStorage.setItem('nereus.project', JSON.stringify({{'{ORG}': '{PAY}'}}))")
  page.reload()
  new_team_from_the_fab(page, expect, label="Novo time", dial="Criar")
  form = page.locator('.nk-sheet[aria-label="Novo time"]')
  expect(form.locator(".nk-sheet-title")).to_have_text("Novo time")
  expect(form.locator(".nk-field-label").first).to_have_text("Nome")
  expect(form.locator("#team-new-owner-help")).to_have_text("Um Project, o ativo")
  expect(form.locator('[data-act="ok"]')).to_have_text("Criar")
  form.locator('[data-act="ok"]').click()
  expect(form.locator(".nk-field-error").first).to_have_text("Nome é obrigatório.")


def test_a_refused_binding_from_the_serves_card_says_so_and_still_binds_again(portal_page):
  open_page, expect = portal_page
  page = team_stand(open_page, serves.deployers("bound", "bound", "bound", "bound", "TeamMissing", "bound"))
  page.locator('#env-serves-stuck-rows [data-step="team"]').click()
  form = sheet(page)
  page.stand.api["PUT /v1/teams/teams/website"] = (200, {"result": "created", "id": "team-website01", "object": {"metadata": {"name": "team-website01"}}})
  page.stand.api["PUT /v1/authorization/bindings/website-developer"] = (403, {"error": {"code": "Forbidden", "message": "you may not create bindings on project/website"}})
  page.stand.api[f"PUT {ENV}/shop-dev"] = (200, {"result": "configured"})
  page.stand.api[f"{ENV}/shop-dev"] = serves.with_deployers(serves.serving(), serves.deployers("bound", "bound", "bound", "bound", "bound", "bound"))[f"{ENV}/shop-dev"]
  form.locator('[data-act="ok"]').click()
  expect(form).to_have_count(0)
  snack = page.locator(".nk-snack")
  expect(snack.locator("p")).to_have_text([
    "Team website created, without its developer binding", "you may not create bindings on project/website"])
  # What the bind did is on the card, never in the why of what is missing.
  expect(page.locator("#env-serves-stuck")).to_be_hidden()
  snack.locator(".nk-snack-action").click()
  # This person's context lists no Organization with the Project: its id, not a path the CLI would not find (#3693).
  expect(page.locator(".nk-cli .nk-term pre")).to_have_text("$ " + BINDING_CREATE.format(name="website", path="prj-website"))


@pytest.mark.parametrize("other", ["owner", "members", "older"])
def test_after_a_lost_answer_a_team_that_is_not_this_one_gets_no_binding(still_page, other):
  """Hardening: after a lost answer, AlreadyExists goes on to the binding only for a team of that name on the same owner
  with no member but this person; another one (another owner, or members of its own) keeps the error under the Name and
  no binding is written."""
  opened, expect = still_page
  stand = Stand()
  stand.dropped.add(("PUT", "/v1/teams/teams/audit"))
  page = opened_with(opened, stand, DESK, project=PAY)
  form = open_sheet(page, expect)
  form.locator('input[name="name"]').fill("audit")
  form.locator('[data-act="ok"]').click()
  is_red(expect, form, "Team audit may not have been created")
  stand.dropped.clear()
  made = next(each for each in stand.teams if each["spec"]["name"] == "audit")
  if other == "owner":
    # The lost Create made nothing; an "audit" of another Project is all there is, and the API says AlreadyExists.
    made["spec"]["owner"] = {"kind": "Project", "id": CHECKOUT}
    stand.answers[("PUT", "/v1/teams/teams/audit")] = (409, {"error": {"code": "AlreadyExists", "message": "teams/teams/audit already exists on project/payments"}})
  elif other == "members":
    stand.members[made["metadata"]["name"]] = [org.member(made["metadata"]["name"], "bruno", "tech-lead")]
  else:
    # Made before the lost Create was sent: another's.
    made["metadata"]["creationTimestamp"] = "2026-12-01T00:00:00Z"
  form.locator('[data-act="ok"]').click()
  expect(form.locator(".nk-field-error").first).to_contain_text("already exists")
  expect(form).to_be_visible()
  assert stand.sent("PUT", "/v1/authorization/bindings/audit-developer") == []


def test_the_serves_card_makes_a_missing_team_of_a_long_name_and_says_its_binding_cannot_be_written(portal_page):
  """Locked, the Name is the team the Project misses: made whatever its length; a binding name past 63 is not sent, and
  the snack says so with its command."""
  open_page, expect = portal_page
  long = "w" * 58
  rows = serves.deployers("bound", "bound", "bound", "bound", "TeamMissing", "bound")
  rows[4] = {**rows[4], "missingTeam": long, "reason": f"the team {long} does not exist"}
  page = team_stand(open_page, rows)
  page.locator('#env-serves-stuck-rows [data-step="team"]').click()
  form = sheet(page)
  expect(form.locator('input[name="name"]')).to_have_value(long)
  page.stand.api[f"PUT /v1/teams/teams/{long}"] = (200, {"result": "created", "id": "team-long000001", "object": {"metadata": {"name": "team-long000001"}}})
  page.stand.api[f"PUT {ENV}/shop-dev"] = (200, {"result": "configured"})
  page.stand.api[f"{ENV}/shop-dev"] = serves.with_deployers(serves.serving(), serves.deployers(*["bound"] * 6))[f"{ENV}/shop-dev"]
  form.locator('[data-act="ok"]').click()
  expect(form).to_have_count(0)
  expect(page.locator(".nk-snack[data-refused] p")).to_have_text([
    f"Team {long} created, without its developer binding", f"its binding {long}-developer passes 63 characters: pick a shorter binding name in its command"])
  # The command it offers names no binding the API would refuse: a placeholder to fill.
  page.locator(".nk-snack .nk-snack-action").click()
  expect(page.locator(".nk-cli .nk-term pre")).to_have_text(f"$ nereus authorization binding create <binding> \\\n    --role developer \\\n    --team {long} \\\n    --owner project/prj-website")
  keys = [key for key, _ in page.stand.bodies if key.startswith("PUT ")]
  assert f"PUT /v1/teams/teams/{long}" in keys and not [key for key in keys if "/bindings/" in key], keys


def test_a_new_team_whose_bind_was_refused_says_both(portal_page):
  """#3516: the team was made and nothing was bound: one message says both, why, and offers the bind again."""
  open_page, expect = portal_page
  page = team_stand(open_page, serves.deployers("bound", "bound", "bound", "bound", "TeamMissing", "bound"))
  page.locator('#env-serves-stuck-rows [data-step="team"]').click()
  form = sheet(page)
  page.stand.api["PUT /v1/teams/teams/website"] = (200, {"result": "created", "id": "team-website01", "object": {"metadata": {"name": "team-website01"}}})
  page.stand.api["PUT /v1/authorization/bindings/website-developer"] = (200, {"result": "created", "object": {}})
  page.stand.api[f"PUT {ENV}/shop-dev"] = (502, {})
  # The team exists from its PUT on, so the read after the bind says what is missing now, never TeamMissing (#4546).
  page.stand.api[f"{ENV}/shop-dev"] = serves.with_deployers(serves.serving(), serves.deployers("bound", "bound", "bound", "bound", "NotWritten", "bound"))[f"{ENV}/shop-dev"]
  form.locator('[data-act="ok"]').click()
  said = page.locator(".nk-snack[data-refused]")
  expect(said.locator("p")).to_have_text(["Team website created, but nothing was bound in shop-dev", "The API failed before it said whether it was done."])
  page.stand.api[f"PUT {ENV}/shop-dev"] = (200, {"result": "configured"})
  page.stand.api[f"{ENV}/shop-dev"] = serves.with_deployers(serves.serving(), serves.deployers(*["bound"] * 6))[f"{ENV}/shop-dev"]
  said.locator(".nk-snack-action").click()
  expect(page.locator(".nk-snack .nk-snack-text")).to_have_text("Bound: website's team may deploy into shop-dev")


@pytest.mark.parametrize("language,what,why,step", [
  ("en-US", "Team website created, without its developer binding; nothing was bound in shop-dev", "The API failed before it said whether it was done.", "Try again"),
  ("pt-BR", "Time website criado, sem o binding de developer; nada foi vinculado em shop-dev", "A API falhou antes de dizer se foi feito.", "Tentar de novo"),
])
def test_a_new_team_with_neither_its_binding_nor_the_bind_says_why_the_bind_failed_with_its_step(portal_page, language, what, why, step):
  """#3516: the developer binding is named in what is missing; the why and the step are the bind's own."""
  open_page, expect = portal_page
  api = serves.with_deployers(serves.serving(), serves.deployers("bound", "bound", "bound", "bound", "TeamMissing", "bound"))
  api[CAN_I] = ALLOWED
  page = serves.navigation.environments(serves.navigation.home(open_page([], width=1440, height=900, scheme="light", api=api, locale=language)))
  page.evaluate("() => { window.location.hash = '#/environments/shop-dev'; }")
  page.locator('#env-serves-stuck-rows [data-step="team"]').click()
  page.stand.api["PUT /v1/teams/teams/website"] = (200, {"result": "created", "id": "team-website01", "object": {"metadata": {"name": "team-website01"}}})
  page.stand.api["PUT /v1/authorization/bindings/website-developer"] = (403, {"error": {"code": "Forbidden", "message": "you may not create bindings on project/website"}})
  page.stand.api[f"PUT {ENV}/shop-dev"] = (502, {"error": {"message": "the cluster is away"}})
  # The team exists from its PUT on, so the read after the bind says what is missing now, never TeamMissing (#4546).
  page.stand.api[f"{ENV}/shop-dev"] = serves.with_deployers(serves.serving(), serves.deployers("bound", "bound", "bound", "bound", "NotWritten", "bound"))[f"{ENV}/shop-dev"]
  page.locator('.nk-sheet [data-act="ok"]').click()
  said = page.locator(".nk-snack[data-refused]")
  expect(said.locator("p")).to_have_text([what, why])
  expect(said.locator(".nk-snack-action")).to_have_text(step)
