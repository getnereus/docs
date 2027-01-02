"""The Serves card of an Environment (ADR 0041, #3291, the full card of #3297) in the real portal (index.html, app.js,
environments.js, kit.css, app.css) on a stand-in API: the count, the rows grouped by top-level Project ("nereus · 2"),
each its NAME over its parents' path, the first five, "Show all N" in place; Edit opens the edit form on its Projects; a
Project owner with no serves shows that Project; an Organization's with no serves says it serves none, and why. A
Project the person's tree does not hold is named by its id. At each width, in light and in dark, the card stays inside
the window; NEREUS_SERVES_SHOTS=<folder> keeps a picture of each. Skips when there is no browser."""
import os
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
split = load("portal_split", HERE / "test_portal_split_browser.py")
portal_page = navigation.portal_page

ENV = "/v1/environment/environments"
PROJECTS = "/v1/tenancy/projects"
ORGANIZATION = {"kind": "Organization", "id": "org-acme"}


def project(id_, name, parent=None):
  return {"metadata": {"name": id_}, "spec": {"name": name, "parent": {"kind": "Project", "id": parent} if parent else ORGANIZATION}}


TREE = [
  project("prj-nereus", "nereus"), project("prj-cli", "cli", "prj-nereus"), project("prj-reefs", "reefs", "prj-nereus"),
  project("prj-triton", "triton", "prj-reefs"), project("prj-website", "website"), project("prj-docs", "docs", "prj-website"),
  project("shop", "shop"),
]
# shop-dev serves six Projects, one of them outside the person's tree; staging keeps its Project owner; billing-dev is
# the Organization's, with no serves.
SERVED = ["prj-triton", "prj-docs", "prj-cli", "prj-website", "prj-hidden", "prj-reefs"]


def serving(base=None):
  found = navigation.desktop_api(base)
  items = []
  for each in found[ENV][1]["items"]:
    name = each["metadata"]["name"]
    if name == "shop-dev":
      each = {**each, "spec": {"owner": ORGANIZATION, "serves": [{"kind": "Project", "id": id_} for id_ in SERVED]}}
    elif name == "billing-dev":
      each = {**each, "spec": {"owner": ORGANIZATION}}
    items.append(each)
  return {**found, ENV: (200, {"items": items}), PROJECTS: (200, {"items": TREE})}


def opened(open_page, width=1440, height=900, scheme="dark", name="shop-dev"):
  """The Environments at a width and a scheme, with the Environment name open."""
  page = navigation.environments(navigation.home(open_page([], width=width, height=height, scheme=scheme, api=serving())))
  page.locator("#env-attention .nk-pane-row").first.wait_for()
  # A computer opens the list with its first row chosen; a tap on the chosen row would close it.
  if split.row(page, name).get_attribute("aria-current") != "true":
    split.row(page, name).click()
  page.locator("#env-name").filter(has_text=name).wait_for()
  return page


# A notBound row as the API answers it (#3546), by its cause; "" is an API older than the field.
CAUSES = {
  "TeamMissing": lambda name: {"cause": "TeamMissing", "missingTeam": name, "reason": f"the team {name} does not exist", "then": "apply again once it does",
                               "fix": [f"nereus teams create {name} --owner project/{name}"]},
  "ProjectMissing": lambda name: {"cause": "ProjectMissing", "reason": "the Project does not exist", "then": "apply again once it does", "fix": []},
  "RoleChanged": lambda name: {"cause": "RoleChanged", "reason": "role environment-deployer is not the built-in one", "then": "apply again once it is restored",
                               "fix": ["nereus authorization role delete environment-deployer", "nereus reef apply authorization"]},
  "BindingTaken": lambda name: {"cause": "BindingTaken", "reason": f"binding env-{name} exists and was not written for this Environment", "then": "apply again once it is removed",
                                "fix": [f"nereus authorization binding get env-{name}"]},
  "NotWritten": lambda name: {"cause": "NotWritten", "reason": "the binding was not written", "then": "apply again", "fix": []},
  "SomethingNew": lambda name: {"cause": "SomethingNew", "reason": "a reason of a newer API", "then": "read the guide", "fix": []},
  "": lambda name: {"reason": f"the team {name} does not exist", "then": "apply again once it does"},
}


def deployers(*states, cause="NotWritten"):
  """GET /v1/environment/environments/shop-dev as the API answers it (#3300): the object and one row per served Project;
  a state that is a cause's name is a notBound row of that cause."""
  names = {"prj-cli": "cli", "prj-reefs": "reefs", "prj-triton": "triton", "prj-hidden": "hidden", "prj-website": "website", "prj-docs": "docs"}
  rows = []
  for project_id, state in zip(["prj-cli", "prj-reefs", "prj-triton", "prj-hidden", "prj-website", "prj-docs"], states):
    row = {"project": project_id, "name": names[project_id], "state": state}
    if state == "notBound" or state in CAUSES:
      row.update({"state": "notBound", **CAUSES[cause if state == "notBound" else state](names[project_id])})
    elif state == "bound":
      row.update(binding="env-deployer-x", team=names[project_id])
    rows.append(row)
  return rows


def with_deployers(api, rows):
  """The stand's api with the one Environment read, its spec the list's; rows None is an instance without the reefs."""
  object_ = fresh(next(each for each in api[ENV][1]["items"] if each["metadata"]["name"] == "shop-dev"))
  return {**api, f"{ENV}/shop-dev": (200, {"object": object_, "deployers": rows})}


def fresh(item):
  """The Environment as the one read answers it, its spec newer than the list's: one more Project served and a field the
  list has not (an apply from the CLI meanwhile), so a PUT that carries it was built from that read and not the list."""
  spec = item["spec"]
  return {**item, "spec": {**spec, "serves": [*spec["serves"], {"kind": "Project", "id": "prj-fresh"}], "fromCli": "applied meanwhile"}}


def card(page):
  return page.locator("#env-serves")


# The Projects that cannot deploy, a list of their own before the groups (#3516): each row its sentence and its one button.
STUCK = "#env-serves-stuck-rows"
BIND = f'{STUCK} [data-step="bind"]'


def says_stuck(page, expect, names, whys, steps):
  """The stuck rows, in order: each one's NAME, sentence and button (none: a row with no step)."""
  expect(page.locator(f"{STUCK} .nk-row-title")).to_have_text(names)
  expect(page.locator(f"{STUCK} .env-serves-why")).to_have_text(whys)
  expect(page.locator(f"{STUCK} button")).to_have_text(steps)


def test_the_card_groups_by_top_level_project_and_shows_the_first_five(portal_page):
  open_page, expect = portal_page
  page = opened(open_page)
  expect(page.locator("#env-serves-title")).to_have_text("Serves · 6 Projects")
  # Waits for the Projects' read: the NAMEs, grouped by their top-level Project; the hidden one is its id.
  expect(page.locator("#env-serves .env-serves-group")).to_have_text(["nereus · 3", "prj-hidden · 1", "website · 2"])
  expect(page.locator("#env-serves-rows .nk-row-title")).to_have_text(["cli", "reefs", "triton", "prj-hidden", "website"])
  expect(page.locator("#env-serves-rows .nk-row-line")).to_have_text(["nereus", "nereus", "nereus › reefs", "", "root Project"])
  expect(page.locator("#env-serves-rows .nk-pick-tile")).to_have_text(["CL", "RE", "TR", "PR", "WE"])
  expect(page.locator("#env-serves-fold")).to_have_text("Show all 6")
  expect(page.locator("#env-serves-rule")).to_have_text("Only the Projects it names: a sub-project is served only when it is named too.")
  # The facts say it too (#3297).
  expect(page.locator("#env-facts dd").nth(4)).to_have_text("6 Projects")


def test_show_all_opens_them_in_place_and_show_fewer_folds_them(portal_page):
  open_page, expect = portal_page
  page = opened(open_page)
  fold = page.locator("#env-serves-fold")
  expect(fold).to_have_text("Show all 6")
  fold.click()
  expect(page.locator("#env-serves-rows .nk-row-title")).to_have_text(["cli", "reefs", "triton", "prj-hidden", "website", "docs"])
  expect(page.locator("#env-serves .env-serves-group")).to_have_text(["nereus · 3", "prj-hidden · 1", "website · 2"])
  expect(fold).to_have_text("Show fewer")
  expect(fold).to_have_attribute("aria-expanded", "true")
  fold.click()
  expect(page.locator("#env-serves-rows .nk-row-title")).to_have_count(5)


def test_edit_opens_the_edit_form_on_its_projects(portal_page):
  open_page, expect = portal_page
  page = opened(open_page)
  page.locator("#env-serves-edit").click()
  expect(page.locator(".nk-sheet")).to_be_visible()
  # The sheet's Serves card (#3296), the one New environment shows, on the Projects it serves (its Change, focused when a
  # context panel can choose: test_portal_environment_edit_browser.py).
  expect(page.locator(".nk-sheet .env-srv-title")).to_have_text("6 Projects")


def test_a_long_parents_path_is_cut_in_its_middle(portal_page):
  open_page, expect = portal_page
  deep = [project("prj-a", "platform"), project("prj-b", "engineering-and-operations", "prj-a"), project("prj-c", "observability-pipelines", "prj-b"),
          project("prj-d", "collectors-and-agents", "prj-c"), project("prj-e", "edge", "prj-d")]
  api = serving()
  items = [{**each, "spec": {"owner": ORGANIZATION, "serves": [{"kind": "Project", "id": "prj-e"}]}} if each["metadata"]["name"] == "shop-dev" else each
           for each in api[ENV][1]["items"]]
  page = navigation.environments(navigation.home(open_page([], width=390, height=844, api={**api, ENV: (200, {"items": items}), PROJECTS: (200, {"items": deep})})))
  split.row(page, "shop-dev").click()
  page.locator("#env-serves-card-fold").click()
  line = page.locator("#env-serves-rows .nk-row-line")
  expect(line).to_have_text("platform › … › collectors-and-agents")
  expect(page.locator("#env-serves-rows .nk-row")).to_have_attribute("title", "platform › engineering-and-operations › observability-pipelines › collectors-and-agents › edge")


def test_a_project_owner_shows_its_project_and_an_organization_s_says_it_serves_none(portal_page):
  open_page, expect = portal_page
  page = opened(open_page, name="staging")
  expect(page.locator("#env-serves-title")).to_have_text("Serves · 1 Project")
  expect(page.locator("#env-serves-rows .nk-row-title")).to_have_text(["shop"])
  expect(page.locator("#env-serves-rows .nk-row-line")).to_have_text(["root Project"])
  expect(page.locator("#env-serves-fold")).to_be_hidden()
  split.row(page, "billing-dev").click()
  expect(page.locator("#env-serves-title")).to_have_text("Serves · No Project")
  expect(page.locator("#env-serves-rows")).to_be_hidden()
  expect(page.locator("#env-serves-rule")).to_have_text(
    "Its Organization owns it and it names no Project, so no Workload may deploy here once the reach check is on.")


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("width", [360, 412, 768, 1024, 1440, 1920])
def test_the_card_stays_inside_the_window_at_every_width(portal_page, width, scheme):
  open_page, expect = portal_page
  height = 900 if width >= 1024 else 844
  page = opened(open_page, width=width, height=height, scheme=scheme)
  # One line on one pane until a tap (#3586).
  if page.locator("#env-split").get_attribute("data-panes") == "one":
    page.locator("#env-serves-card-fold").click()
  expect(page.locator("#env-serves .env-serves-group")).to_have_count(3)
  page.locator("#env-serves-fold").click()
  expect(page.locator("#env-serves-rows .nk-row-title")).to_have_count(6)
  card(page).scroll_into_view_if_needed()
  box = card(page).bounding_box()
  assert box["x"] >= 0 and box["x"] + box["width"] <= width, (width, box)
  for each in page.locator("#env-serves .nk-row, #env-serves .env-serves-group, #env-serves-edit, #env-serves-rule").all():
    inner = each.bounding_box()
    assert inner["x"] >= box["x"] - 0.5 and inner["x"] + inner["width"] <= box["x"] + box["width"] + 0.5, (width, inner, box)
  folder = os.environ.get("NEREUS_SERVES_SHOTS")
  if folder:
    pathlib.Path(folder).mkdir(parents=True, exist_ok=True)
    page.screenshot(path=f"{folder}/serves-{width}-{scheme}.png")
    card(page).screenshot(path=f"{folder}/serves-card-{width}-{scheme}.png")


def deploy_stand(open_page, rows, width=1440, height=900, scheme="light"):
  api = with_deployers(serving(), rows)
  page = navigation.environments(navigation.home(open_page([], width=width, height=height, scheme=scheme, api=api)))
  # The item by its route, whatever the width opens first.
  page.evaluate("() => { window.location.hash = '#/environments/shop-dev'; }")
  page.locator("#env-name").filter(has_text="shop-dev").wait_for()
  return page


def test_the_projects_that_cannot_deploy_come_first_each_with_its_cause_and_the_notice_only_counts(portal_page):
  open_page, expect = portal_page
  # Sorted rows: cli, reefs, triton, prj-hidden, website, docs.
  page = deploy_stand(open_page, deployers("bound", "removed", "NotWritten", "bound", "bound", ""))
  notice = page.locator("#env-serves-stuck")
  expect(notice).to_have_text("2 Projects cannot deploy here yet")
  expect(notice).to_have_attribute("role", "status")
  expect(notice.locator("button")).to_have_count(0)
  expect(notice.locator("svg")).to_have_count(1)
  says_stuck(page, expect, ["triton", "docs"], ["The right to deploy was not given yet.", "the team docs does not exist"], ["Bind again", "Bind again"])
  expect(page.locator(f"{STUCK} .nk-row-line")).to_have_text(["nereus › reefs", "website"])
  # The groups hold and count only the others, each with its tag.
  expect(page.locator("#env-serves .env-serves-group")).to_have_text(["nereus · 2", "prj-hidden · 1", "website · 1"])
  expect(page.locator("#env-serves-rows .nk-row-title")).to_have_text(["cli", "reefs", "prj-hidden", "website"])
  expect(page.locator("#env-serves-title")).to_have_text("Serves · 6 Projects")
  tags = page.locator("#env-serves-rows .nk-row .env-deploy")
  expect(tags).to_have_text(["Deploys", "Removed", "Deploys", "Deploys"])
  expect(tags.nth(0)).to_have_attribute("title", "its team may deploy here")
  expect(tags.nth(1)).to_have_attribute("title", "the right to deploy was removed by hand; not given again while it stays served")
  cannot = page.locator(f"{STUCK} .env-deploy")
  expect(cannot).to_have_text(["Can't deploy", "Can't deploy"])
  expect(cannot.nth(0)).to_have_attribute("title", "The right to deploy was not given yet")
  # #3515: a state, so the NDS state chip in its tone, filled and never outlined like a button.
  expect(cannot.nth(0)).to_have_class(re.compile(r"\bnk-state-chip\b"))
  expect(cannot.nth(0)).to_have_attribute("data-tone", "error")
  expect(tags.nth(0)).to_have_attribute("data-tone", "ok")
  expect(tags.nth(1)).to_have_attribute("data-tone", "quiet")
  expect(cannot.nth(0)).to_have_css("border-top-style", "none")
  expect(page.locator("#env-serves-rule")).to_contain_text("Deploys: the Project's team may deploy here, and nothing else")
  # The stuck list is before the groups on the page.
  page.wait_for_function("() => Boolean(document.getElementById('env-serves-stuck-rows').compareDocumentPosition(document.getElementById('env-serves-rows')) & Node.DOCUMENT_POSITION_FOLLOWING)")


def test_the_stuck_rows_never_fold_and_the_first_five_count_only_the_others(portal_page):
  open_page, expect = portal_page
  # All six stuck: every one shows, no group and no fold.
  page = deploy_stand(open_page, deployers(*["NotWritten"] * 6))
  expect(page.locator(f"{STUCK} .nk-row-title")).to_have_text(["cli", "reefs", "triton", "prj-hidden", "website", "docs"])
  expect(page.locator("#env-serves-rows")).to_be_hidden()
  expect(page.locator("#env-serves-fold")).to_be_hidden()
  # One stuck: the five others fit the first five.
  page.stand.api[f"{ENV}/shop-dev"] = with_deployers(serving(), deployers("bound", "bound", "bound", "bound", "bound", "NotWritten"))[f"{ENV}/shop-dev"]
  page.locator('#env-list > .nk-refresh [data-act="refresh"]').dispatch_event("click")
  expect(page.locator("#env-serves-stuck")).to_have_text("1 Project cannot deploy here yet")
  expect(page.locator("#env-serves-rows .nk-row-title")).to_have_text(["cli", "reefs", "triton", "prj-hidden", "website"])
  expect(page.locator("#env-serves-fold")).to_be_hidden()


def test_a_read_of_who_can_deploy_that_failed_says_so_and_reads_again(portal_page):
  open_page, expect = portal_page
  api = with_deployers(serving(), deployers(*["bound"] * 6))
  answer = api[f"{ENV}/shop-dev"]
  api[f"{ENV}/shop-dev"] = (502, {})
  page = navigation.environments(navigation.home(open_page([], width=1440, height=900, scheme="light", api=api)))
  page.evaluate("() => { window.location.hash = '#/environments/shop-dev'; }")
  notice = page.locator("#env-serves-stuck")
  expect(notice.locator("span")).to_have_text("Which Projects can deploy here could not be read.")
  expect(notice).to_have_attribute("data-tone", "neutral")
  expect(page.locator("#env-serves .env-deploy")).to_have_count(0)
  expect(page.locator("#env-serves-rows .nk-row")).to_have_count(5)
  again = notice.locator("button")
  expect(again).to_have_text("Try again")
  # Failed again: it says the same and the button comes back.
  again.click()
  expect(again).to_be_enabled()
  page.stand.api[f"{ENV}/shop-dev"] = answer
  again.click()
  expect(notice).to_be_hidden()
  expect(page.locator("#env-serves-rows .env-deploy")).to_have_text(["Deploys"] * 5)
  expect(page.locator("#env-serves-edit")).to_be_focused()


def test_without_deployers_the_card_shows_no_tag_and_no_warning(portal_page):
  open_page, expect = portal_page
  page = deploy_stand(open_page, None)
  expect(page.locator("#env-serves-rows .nk-row")).to_have_count(5)
  expect(page.locator("#env-serves .env-deploy")).to_have_count(0)
  expect(page.locator("#env-serves-stuck")).to_be_hidden()
  expect(page.locator("#env-serves-rule")).to_have_text("Only the Projects it names: a sub-project is served only when it is named too.")


def test_bind_again_applies_the_read_spec_and_turns_cannot_deploy_into_deploys(portal_page):
  open_page, expect = portal_page
  page = deploy_stand(open_page, deployers("bound", "bound", "bound", "bound", "notBound", "bound"))
  expect(page.locator(f"{STUCK} .env-deploy")).to_have_text(["Can't deploy"])
  expect(page.locator("#env-serves-stuck")).to_have_text("1 Project cannot deploy here yet")
  # The team exists now: the apply binds it, and the next read says so.
  page.stand.api[f"PUT {ENV}/shop-dev"] = (200, {"result": "configured"})
  page.stand.api[f"{ENV}/shop-dev"] = with_deployers(serving(), deployers("bound", "bound", "bound", "bound", "bound", "bound"))[f"{ENV}/shop-dev"]
  page.locator(BIND).click()
  expect(page.locator(".nk-snack")).to_have_text("Bound: website's team may deploy into shop-dev")
  expect(page.locator("#env-serves-rows .env-deploy")).to_have_text(["Deploys"] * 5)
  expect(page.locator("#env-serves-stuck")).to_be_hidden()
  # The spec sent is the one just read, never the list's.
  sent = [body for key, body in page.stand.bodies if key == f"PUT {ENV}/shop-dev"]
  assert sent == [{"spec": page.stand.api[f"{ENV}/shop-dev"][1]["object"]["spec"]}], sent
  assert sent[0]["spec"]["fromCli"] == "applied meanwhile"


def test_bind_again_shows_the_api_s_refusal(portal_page):
  open_page, expect = portal_page
  page = deploy_stand(open_page, deployers("bound", "bound", "bound", "bound", "notBound", "bound"))
  page.stand.api[f"PUT {ENV}/shop-dev"] = (403, {"error": {"code": 403, "message": "you may not apply environments/shop-dev"}})
  page.locator(BIND).click()
  said = page.locator(".nk-snack[data-refused]")
  expect(said).to_have_attribute("role", "alert")
  expect(said.locator("p")).to_have_text(["Nothing was bound in shop-dev", "you may not apply environments/shop-dev", "Ask an administrator of this Environment."])
  expect(said.locator(".nk-snack-action")).to_have_count(0)
  # The row says it too, and its step is the same bind again.
  says_stuck(page, expect, ["website"], ["The right to deploy could not be given."], ["Try again"])


def test_edit_saves_the_spec_the_one_read_answers_never_the_list_s(portal_page):
  open_page, expect = portal_page
  page = deploy_stand(open_page, deployers("bound", "bound", "bound", "bound", "bound", "bound"))
  page.stand.api[f"PUT {ENV}/shop-dev"] = (200, {"result": "configured"})
  page.locator("#env-serves-edit").click()
  sheet = page.locator(".nk-sheet")
  expect(sheet).to_be_visible()
  sheet.locator('[data-act="ok"]').click()
  expect(page.locator(".nk-outcome-said")).to_have_text("shop-dev saved")
  sent = [body for key, body in page.stand.bodies if key == f"PUT {ENV}/shop-dev"]
  assert len(sent) == 1 and sent[0]["spec"]["fromCli"] == "applied meanwhile", sent


def test_bind_again_is_disabled_while_it_runs_and_the_focus_comes_back_to_it(portal_page):
  open_page, expect = portal_page
  stuck = deployers("bound", "bound", "bound", "bound", "notBound", "bound")
  page = deploy_stand(open_page, stuck)
  # The PUT answers late, so the button is seen while the bind runs; the apply leaves it still not bound.
  page.stand.api[f"PUT {ENV}/shop-dev"] = (200, {"result": "unchanged"})
  button = page.locator(BIND)
  held = []
  page.route(f"**{ENV}/shop-dev", lambda route: held.append(route) if route.request.method == "PUT" else route.fallback())
  button.click()
  expect(button).to_be_disabled()
  expect(button).to_have_attribute("aria-busy", "true")
  # A draw meanwhile (the list read again) keeps the very button, disabled, and sends no second PUT.
  with page.expect_response(lambda response: response.url.endswith("/v1/environment/workloads")):
    page.locator('#env-list > .nk-refresh [data-act="refresh"]').dispatch_event("click")
  expect(page.locator(BIND)).to_be_disabled()
  assert [key for key, _ in page.stand.bodies if key.startswith("PUT")] == []
  expect(button).to_be_disabled()
  # The PUT is on its way once the bind's first read is answered: wait for it, then let it through.
  for _ in range(100):
    if held:
      break
    page.wait_for_timeout(50)
  assert len(held) == 1, "the PUT never left the portal"
  # With the focus on the body (what a click on the disabled button leaves), it returns to the button.
  page.locator("body").evaluate("() => document.activeElement && document.activeElement.blur()")
  held[0].fallback()
  said = page.locator(".nk-snack[data-refused]")
  expect(said.locator("p")).to_have_text(["Nothing was bound in shop-dev", "website: the right to deploy could not be given."])
  expect(said.locator(".nk-snack-action")).to_have_text("Try again")
  expect(button).to_have_text("Try again")
  expect(button).not_to_have_attribute("aria-busy", "true")
  expect(button).to_be_enabled()
  expect(button).to_be_focused()
  assert len([key for key, _ in page.stand.bodies if key.startswith("PUT")]) == 1


# ---- NDS M3 (#3516): a control is offered only when it can work; when it cannot, the step that fixes it takes its place.

CAN_I = "POST /v1/authorization/can-i"


def stuck_on(open_page, cause, can=None, width=1440, height=900, language="en-US"):
  """shop-dev with website stuck by one cause; can: can-i's answer (None: nothing answers it)."""
  api = with_deployers(serving(), deployers("bound", "bound", "bound", "bound", cause, "bound"))
  if can is not None:
    api[CAN_I] = can
  page = navigation.environments(navigation.home(open_page([], width=width, height=height, scheme="light", api=api, locale=language)))
  page.evaluate("() => { window.location.hash = '#/environments/shop-dev'; }")
  page.locator("#env-name").filter(has_text="shop-dev").wait_for()
  page.locator(f"{STUCK} .env-serves-why").wait_for()
  return page


STEPS = [
  ("ProjectMissing", "This Project does not exist: take it out of the list.", "Edit what it serves"),
  ("RoleChanged", "The role environment-deployer is not the built-in one.", "Show CLI command"),
  ("BindingTaken", "Its binding exists and was not made for shop-dev.", "Show CLI command"),
  ("NotWritten", "The right to deploy was not given yet.", "Bind again"),
  ("SomethingNew", "a reason of a newer API", "Bind again"),
  ("", "the team website does not exist", "Bind again"),
]


@pytest.mark.parametrize("cause,why,step", STEPS, ids=[each[0] or "no-cause" for each in STEPS])
def test_m3_each_cause_offers_the_step_that_fixes_it_and_bind_again_only_when_a_retry_can_help(portal_page, cause, why, step):
  open_page, expect = portal_page
  page = stuck_on(open_page, cause)
  says_stuck(page, expect, ["website"], [why], [step])
  # No path in the button's words; its name for a screen reader says which Project.
  expect(page.locator(f"{STUCK} button")).to_have_attribute("aria-label", f"{step}: website")
  expect(page.locator(BIND)).to_have_count(1 if step == "Bind again" else 0)


@pytest.mark.parametrize("size", [(390, 844), (412, 640), (1440, 900)])
@pytest.mark.parametrize("can", [(200, {"allowed": False}), (500, {"error": {"code": "Internal", "message": "can-i failed"}})])
def test_m3_who_may_not_create_the_missing_team_is_told_to_ask_with_the_link_to_its_teams(portal_page, can, size):
  open_page, expect = portal_page
  page = stuck_on(open_page, "TeamMissing", can=can, width=size[0], height=size[1])
  expect(page.locator("#env-serves-stuck")).to_have_attribute("data-can-team", "no")
  says_stuck(page, expect, ["website"], ["The team website does not exist yet.Ask someone who may create teams in website."], ["Open teams"])
  expect(page.locator(f"{STUCK} .env-serves-why small")).to_have_text("Ask someone who may create teams in website.")
  expect(page.locator(BIND)).to_have_count(0)
  link = page.locator(f"{STUCK} button")
  link.scroll_into_view_if_needed()
  box = link.bounding_box()
  assert box["x"] >= 0 and box["x"] + box["width"] <= size[0] and box["height"] >= (44 if size[0] < 600 else 36), box
  link.click()
  page.wait_for_function("() => window.location.hash === '#/projects/projects/prj-website?tab=teams'")


def test_m3_nothing_is_offered_while_can_i_is_asked(portal_page):
  open_page, expect = portal_page
  held = []
  api = with_deployers(serving(), deployers("bound", "bound", "bound", "bound", "TeamMissing", "bound"))
  page = navigation.environments(navigation.home(open_page([], width=1440, height=900, scheme="light", api=api,
    before=lambda page: page.route("**/v1/authorization/can-i", lambda route: held.append(route)))))
  page.evaluate("() => { window.location.hash = '#/environments/shop-dev'; }")
  says_stuck(page, expect, ["website"], ["The team website does not exist yet."], [])
  expect(page.locator("#env-serves-stuck")).to_have_attribute("data-can-team", "")
  for each in held:
    each.fulfill(status=200, json={"allowed": True})
  expect(page.locator(f"{STUCK} button")).to_have_text(["Create team"])


def test_m3_a_project_out_of_the_person_s_tree_has_the_words_and_no_link(portal_page):
  open_page, expect = portal_page
  api = with_deployers(serving(), deployers("bound", "bound", "bound", "TeamMissing", "bound", "bound"))
  page = navigation.environments(navigation.home(open_page([], width=1440, height=900, scheme="light", api={**api, CAN_I: (200, {"allowed": False})})))
  page.evaluate("() => { window.location.hash = '#/environments/shop-dev'; }")
  says_stuck(page, expect, ["prj-hidden"], ["The team hidden does not exist yet.Ask someone who may create teams in prj-hidden."], [])


def test_m3_the_steps_open_the_edit_form_and_the_commands(portal_page):
  open_page, expect = portal_page
  api = with_deployers(serving(), deployers("bound", "bound", "bound", "ProjectMissing", "RoleChanged", "BindingTaken"))
  page = navigation.environments(navigation.home(open_page([], width=1440, height=900, scheme="light", api=api)))
  page.evaluate("() => { window.location.hash = '#/environments/shop-dev'; }")
  steps = page.locator(f"{STUCK} button")
  expect(steps).to_have_text(["Edit what it serves", "Show CLI command", "Show CLI command"])
  # Two buttons with the same words: each one's name adds its Project's path.
  expect(steps.nth(1)).to_have_attribute("aria-label", "Show CLI command: website")
  expect(steps.nth(2)).to_have_attribute("aria-label", "Show CLI command: website/docs")
  for at, commands in ((1, ["nereus authorization role delete environment-deployer", "nereus reef apply authorization"]), (2, ["nereus authorization binding get env-docs"])):
    steps.nth(at).click()
    for command in commands:
      expect(page.locator(".nk-cli .nk-term pre")).to_contain_text(command)
    # The person's own step: never that the portal runs, or shows, the same.
    expect(page.locator(".nk-cli .nk-cli-hint")).to_have_text("Run it where you are signed in to Nereus.")
    page.keyboard.press("Escape")
    expect(page.locator(".nk-cli")).to_have_count(0)
  steps.first.click()
  expect(page.locator(".nk-sheet .env-srv-title")).to_be_visible()


PORTUGUESE = [
  ("TeamMissing", (200, {"allowed": True}), "O time website ainda não existe.", "Criar time"),
  ("TeamMissing", (200, {"allowed": False}), "O time website ainda não existe.Peça a quem pode criar times em website.", "Abrir os times"),
  ("ProjectMissing", None, "Este Project não existe: tire-o da lista.", "Editar o que ele atende"),
  ("RoleChanged", None, "O papel environment-deployer não é o original.", "Mostrar o comando da CLI"),
  ("BindingTaken", None, "O binding dele existe e não foi criado para shop-dev.", "Mostrar o comando da CLI"),
  ("NotWritten", None, "O direito de implantar ainda não foi dado.", "Vincular de novo"),
]


@pytest.mark.parametrize("cause,can,why,step", PORTUGUESE, ids=["team", "teams", "project", "role", "taken", "bind"])
def test_the_card_speaks_portuguese(portal_page, cause, can, why, step):
  open_page, expect = portal_page
  page = stuck_on(open_page, cause, can=can, language="pt-BR")
  expect(page.locator("#env-serves-stuck")).to_have_text("1 Project ainda não pode implantar aqui")
  says_stuck(page, expect, ["website"], [why], [step])
  expect(page.locator(f"{STUCK} button")).to_have_attribute("aria-label", f"{step}: website")


def test_a_reason_of_the_api_is_text_never_markup(portal_page):
  open_page, expect = portal_page
  rows = deployers("bound", "bound", "bound", "bound", "", "bound")
  rows[4]["reason"] = "<img src=x onerror=window.hit=1> <b>no</b>"
  page = deploy_stand(open_page, rows)
  expect(page.locator(f"{STUCK} .env-serves-why")).to_have_text(["<img src=x onerror=window.hit=1> <b>no</b>"])
  expect(page.locator(f"{STUCK} img, {STUCK} b")).to_have_count(0)
  page.wait_for_function("() => window.hit === undefined")


def test_a_write_that_failed_says_the_api_s_reason(portal_page):
  open_page, expect = portal_page
  page = deploy_stand(open_page, deployers("bound", "bound", "bound", "bound", "NotWritten", "bound"))
  failed = {"project": "prj-website", "cause": "WriteFailed", "reason": "the binding could not be written (ApiException: conflict)", "then": "apply again", "fix": []}
  page.stand.api[f"PUT {ENV}/shop-dev"] = (200, {"result": "unchanged", "deployers": {"bound": [], "notBound": [failed]}})
  page.locator(BIND).click()
  said = page.locator(".nk-snack[data-refused]")
  expect(said.locator("p")).to_have_text(["Nothing was bound in shop-dev", "website: the binding could not be written (ApiException: conflict)"])
  # The row says it failed, with the same step.
  says_stuck(page, expect, ["website"], ["The right to deploy could not be given."], ["Try again"])
  # Try again binds again, and this time it is bound.
  page.stand.api[f"{ENV}/shop-dev"] = with_deployers(serving(), deployers(*["bound"] * 6))[f"{ENV}/shop-dev"]
  said.locator(".nk-snack-action").click()
  expect(page.locator(".nk-snack")).to_have_text("Bound: website's team may deploy into shop-dev")
  assert [key for key, _ in page.stand.bodies if key.startswith("PUT")] == [f"PUT {ENV}/shop-dev"] * 2


def test_a_bind_whose_result_was_not_read_never_says_that_nothing_was_bound(portal_page):
  open_page, expect = portal_page
  page = deploy_stand(open_page, deployers("bound", "bound", "bound", "bound", "NotWritten", "bound"))
  page.stand.api[f"PUT {ENV}/shop-dev"] = (200, {"result": "configured"})
  sent = []

  def one(route):
    if route.request.method == "PUT":
      sent.append(1)
      route.fallback()
    elif sent:
      route.abort()
    else:
      route.fallback()
  page.route(f"**{ENV}/shop-dev", one)
  page.locator(BIND).click()
  said = page.locator(".nk-snack[data-refused]")
  expect(said.locator("p")).to_have_text(["Bound again in shop-dev, but the result was not read", "The API could not be reached: check the connection."])
  page.unroute(f"**{ENV}/shop-dev", one)
  page.stand.api[f"{ENV}/shop-dev"] = with_deployers(serving(), deployers(*["bound"] * 6))[f"{ENV}/shop-dev"]
  said.locator(".nk-snack-action").click()
  expect(page.locator("#env-serves-stuck")).to_be_hidden()
  # Only read again: no second write.
  assert len([key for key, _ in page.stand.bodies if key.startswith("PUT")]) == 1


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("size", [(390, 844), (412, 640), (1440, 900)], ids=["390x844", "412x640", "1440x900"])
def test_m3_every_step_is_in_reach_at_every_size(portal_page, size, scheme):
  open_page, expect = portal_page
  api = with_deployers(serving(), deployers("ProjectMissing", "BindingTaken", "TeamMissing", "bound", "NotWritten", "RoleChanged"))
  page = navigation.environments(navigation.home(open_page([], width=size[0], height=size[1], scheme=scheme, api={**api, CAN_I: (200, {"allowed": False})})))
  page.evaluate("() => { window.location.hash = '#/environments/shop-dev'; }")
  steps = page.locator(f"{STUCK} button")
  expect(steps).to_have_text(["Edit what it serves", "Show CLI command", "Open teams", "Bind again", "Show CLI command"])
  phone = size[0] < 600
  for each in steps.all():
    each.scroll_into_view_if_needed()
    box, around = each.bounding_box(), page.locator(STUCK).bounding_box()
    assert box["x"] >= around["x"] and box["x"] + box["width"] <= around["x"] + around["width"], (box, around)
    page.wait_for_function("([node, least]) => node.offsetHeight >= least", arg=[each.element_handle(), 44 if phone else 36])
    page.wait_for_function("(node) => { const box = node.getBoundingClientRect(); return node.contains(document.elementFromPoint(box.left + box.width / 2, box.top + box.height / 2)); }", arg=each.element_handle())
  # The sentence and its button: one line on the desktop, stacked on a phone.
  why, button = page.locator(f"{STUCK} li").first.locator(".env-serves-why").bounding_box(), steps.first.bounding_box()
  assert (button["y"] >= why["y"] + why["height"]) if phone else (button["x"] >= why["x"] + why["width"] and button["y"] < why["y"] + why["height"]), (why, button)
  folder = os.environ.get("NEREUS_SERVES_SHOTS")
  if folder:
    pathlib.Path(folder).mkdir(parents=True, exist_ok=True)
    page.locator("#env-serves-stuck").scroll_into_view_if_needed()
    page.screenshot(path=f"{folder}/serves-stuck-{size[0]}x{size[1]}-{scheme}.png")


def test_m3_a_refresh_keeps_the_step_and_the_focus_on_it_while_can_i_is_asked_again(portal_page):
  open_page, expect = portal_page
  page = stuck_on(open_page, "TeamMissing", can=(200, {"allowed": False}))
  link = page.locator(f"{STUCK} button")
  expect(link).to_have_text(["Open teams"])
  link.focus()
  held = []
  page.route("**/v1/authorization/can-i", lambda route: held.append(route))
  with page.expect_request("**/v1/authorization/can-i"):
    page.locator('#env-list > .nk-refresh [data-act="refresh"]').dispatch_event("click")
  expect(link).to_have_text(["Open teams"])
  expect(link).to_be_focused()
  for each in held:
    each.fulfill(status=200, json={"allowed": True})
  expect(link).to_have_text(["Create team"])
  expect(link).to_be_focused()


# ---- A bind sent (#3516): one at a time for every row, and what it did read again before anything is said.

def test_one_bind_runs_at_a_time_its_button_busy_and_the_other_writes_waiting(portal_page):
  open_page, expect = portal_page
  api = with_deployers(serving(), deployers("bound", "TeamMissing", "NotWritten", "bound", "NotWritten", "ProjectMissing"))
  api[CAN_I] = (200, {"allowed": True})
  api[f"PUT {ENV}/shop-dev"] = (200, {"result": "configured"})
  page = navigation.environments(navigation.home(open_page([], width=1440, height=900, scheme="light", api=api)))
  page.evaluate("() => { window.location.hash = '#/environments/shop-dev'; }")
  steps = page.locator(f"{STUCK} button")
  expect(steps).to_have_text(["Create team", "Bind again", "Bind again", "Edit what it serves"])
  held = []
  page.route(f"**{ENV}/shop-dev", lambda route: held.append(route) if route.request.method == "PUT" else route.fallback())
  with page.expect_request(lambda request: request.method == "PUT"):
    steps.nth(2).click()
  busy = page.locator(f'{STUCK} button[aria-busy="true"]')
  expect(busy).to_have_count(1)
  expect(busy).to_have_attribute("aria-label", "Bind again: website")
  for at in (0, 1, 2):
    expect(steps.nth(at)).to_be_disabled()
  expect(steps.nth(3)).to_be_enabled()
  # It turned website and docs' neighbour stays: the snack names what was bound, the other row says its bind failed.
  page.stand.api[f"{ENV}/shop-dev"] = with_deployers(serving(), deployers("bound", "TeamMissing", "NotWritten", "bound", "bound", "ProjectMissing"))[f"{ENV}/shop-dev"]
  held[0].fallback()
  expect(page.locator(".nk-snack")).to_have_text("Bound: website's team may deploy into shop-dev")
  expect(steps).to_have_text(["Create team", "Try again", "Edit what it serves"])
  expect(busy).to_have_count(0)
  for each in steps.all():
    expect(each).to_be_enabled()


def bind_cut(page, applied):
  """The bind's PUT reaches the API, which applies it (applied) or not, and its answer never comes."""
  if applied:
    page.stand.api[f"{ENV}/shop-dev"] = with_deployers(serving(), deployers(*["bound"] * 6))[f"{ENV}/shop-dev"]


def test_a_bind_whose_answer_was_lost_and_was_done_is_told_as_done(portal_page):
  open_page, expect = portal_page
  page = deploy_stand(open_page, deployers("bound", "bound", "bound", "bound", "NotWritten", "bound"))

  def lost(route):
    if route.request.method == "PUT":
      bind_cut(page, True)
      route.abort()
    else:
      route.fallback()
  page.route(f"**{ENV}/shop-dev", lost)
  page.locator(BIND).click()
  expect(page.locator(".nk-snack")).to_have_text("Bound: website's team may deploy into shop-dev")
  expect(page.locator(".nk-snack[data-refused]")).to_have_count(0)
  expect(page.locator("#env-serves-stuck")).to_be_hidden()


@pytest.mark.parametrize("language,lines,step", [
  ("en-US", ["Nothing was bound in shop-dev", "The API could not be reached: check the connection."], "Try again"),
  ("pt-BR", ["Nada foi vinculado em shop-dev", "Não foi possível falar com a API: confira a conexão."], "Tentar de novo"),
])
def test_a_bind_whose_answer_was_lost_and_was_not_done_says_why(portal_page, language, lines, step):
  open_page, expect = portal_page
  page = stuck_on(open_page, "NotWritten", language=language)
  page.route(f"**{ENV}/shop-dev", lambda route: route.abort() if route.request.method == "PUT" else route.fallback())
  page.locator(BIND).click()
  said = page.locator(".nk-snack[data-refused]")
  expect(said.locator("p")).to_have_text(lines)
  expect(said.locator(".nk-snack-action")).to_have_text(step)
  expect(page.locator(BIND)).to_have_text(step)


def test_a_bind_that_ended_unknown_never_shows_the_cli_s_words(portal_page):
  open_page, expect = portal_page
  page = stuck_on(open_page, "NotWritten")
  page.stand.api[f"PUT {ENV}/shop-dev"] = (503, {"error": {"code": "WriteUnknown", "message": "it is not known whether it was written\n  Check: nereus environment get shop-dev"}})
  page.locator(BIND).click()
  expect(page.locator(".nk-snack[data-refused] p")).to_have_text(["Nothing was bound in shop-dev", "The API failed before it said whether it was done."])


@pytest.mark.parametrize("language,what", [("en-US", "It is not known what was bound in shop-dev"), ("pt-BR", "Não se sabe o que foi vinculado em shop-dev")])
def test_a_bind_whose_answer_and_result_were_both_lost_claims_neither(portal_page, language, what):
  open_page, expect = portal_page
  page = stuck_on(open_page, "NotWritten", language=language)
  sent = []

  def cut(route):
    if route.request.method == "PUT":
      sent.append(1)
    if sent:
      route.abort()
    else:
      route.fallback()
  page.route(f"**{ENV}/shop-dev", cut)
  page.locator(BIND).click()
  said = page.locator(".nk-snack[data-refused]")
  expect(said.locator("p").first).to_have_text(what)
  # Its step only reads: the bind is not sent twice.
  page.unroute(f"**{ENV}/shop-dev", cut)
  bind_cut(page, True)
  said.locator(".nk-snack-action").click()
  expect(page.locator("#env-serves-stuck")).to_be_hidden()
  assert len(sent) == 1 and not [key for key, _ in page.stand.bodies if key.startswith("PUT")]


def test_a_bind_with_the_sign_in_ended_or_no_answer_in_time_says_its_step(portal_page):
  open_page, expect = portal_page
  page = deploy_stand(open_page, deployers("bound", "bound", "bound", "bound", "NotWritten", "bound"))
  page.stand.api[f"PUT {ENV}/shop-dev"] = (401, {"error": {"message": "invalid token"}})
  page.locator(BIND).click()
  said = page.locator(".nk-snack[data-refused]")
  expect(said.locator("p")).to_have_text(["Nothing was bound in shop-dev", "Your sign-in ended"])
  expect(said.locator(".nk-snack-action")).to_have_text("Sign in again")
  api = with_deployers(serving(), deployers("bound", "bound", "bound", "bound", "NotWritten", "bound"))
  page = navigation.environments(navigation.home(open_page([], width=1440, height=900, scheme="light", api=api, clock=True)))
  page.evaluate("() => { window.location.hash = '#/environments/shop-dev'; }")
  held = []
  page.route(f"**{ENV}/shop-dev", lambda route: held.append(route) if route.request.method == "PUT" else route.fallback())
  with page.expect_request(lambda request: request.method == "PUT"):
    page.locator(BIND).click()
  page.clock.run_for(21000)
  expect(page.locator(".nk-snack[data-refused] p")).to_have_text(["Nothing was bound in shop-dev", "The API did not answer in time."])
  for each in held:
    each.abort()
