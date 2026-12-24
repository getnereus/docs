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


def deployers(*states):
  """GET /v1/environment/environments/shop-dev as the API answers it (#3300): the object and one row per served Project."""
  names = {"prj-cli": "cli", "prj-reefs": "reefs", "prj-triton": "triton", "prj-hidden": "hidden", "prj-website": "website", "prj-docs": "docs"}
  rows = []
  for project_id, state in zip(["prj-cli", "prj-reefs", "prj-triton", "prj-hidden", "prj-website", "prj-docs"], states):
    row = {"project": project_id, "name": names[project_id], "state": state}
    if state == "notBound":
      row.update(reason=f"the team {names[project_id]} does not exist", then="apply again once it does")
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


def test_each_served_row_ends_with_whether_its_team_may_deploy_and_the_warning_names_who_cannot(portal_page):
  open_page, expect = portal_page
  # Sorted rows: cli, reefs, triton, prj-hidden, website (the first five), docs.
  page = deploy_stand(open_page, deployers("bound", "removed", "bound", "bound", "notBound", "notBound"))
  tags = page.locator("#env-serves-rows .nk-row .env-deploy")
  expect(tags).to_have_text(["Deploys", "Removed", "Deploys", "Deploys", "Can't deploy"])
  expect(tags.nth(0)).to_have_attribute("title", "its team may deploy here")
  expect(tags.nth(1)).to_have_attribute("title", "the right to deploy was removed by hand; not given again while it stays served")
  expect(tags.nth(4)).to_have_attribute("title", "the team website does not exist")
  # #3515: a state, so the NDS state chip in its tone, filled and never outlined like a button.
  expect(tags.nth(4)).to_have_class(re.compile(r"\bnk-state-chip\b"))
  expect(tags.nth(4)).to_have_attribute("data-tone", "error")
  expect(tags.nth(0)).to_have_attribute("data-tone", "ok")
  expect(tags.nth(1)).to_have_attribute("data-tone", "quiet")
  expect(tags.nth(4)).to_have_css("border-top-style", "none")
  expect(page.locator("#env-serves-stuck .env-serves-stuck-title")).to_have_text("2 Projects served cannot deploy here yet:")
  expect(page.locator("#env-serves-stuck .env-serves-stuck-line")).to_have_text(["website: the team website does not exist", "website/docs: the team docs does not exist"])
  expect(page.locator("#env-serves-bind")).to_have_text("Bind again")
  expect(page.locator("#env-serves-rule")).to_contain_text("Deploys: the Project's team may deploy here, and nothing else")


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
  expect(page.locator("#env-serves-rows .env-deploy").last).to_have_text("Can't deploy")
  expect(page.locator("#env-serves-stuck .env-serves-stuck-title")).to_have_text("1 Project served cannot deploy here yet:")
  # The team exists now: the apply binds it, and the next read says so.
  page.stand.api[f"PUT {ENV}/shop-dev"] = (200, {"result": "configured"})
  page.stand.api[f"{ENV}/shop-dev"] = with_deployers(serving(), deployers("bound", "bound", "bound", "bound", "bound", "bound"))[f"{ENV}/shop-dev"]
  page.locator("#env-serves-bind").click()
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
  page.locator("#env-serves-bind").click()
  expect(page.locator(".nk-snack")).to_contain_text("you may not apply")
  expect(page.locator("#env-serves-rows .env-deploy").last).to_have_text("Can't deploy")


def test_edit_saves_the_spec_the_one_read_answers_never_the_list_s(portal_page):
  open_page, expect = portal_page
  page = deploy_stand(open_page, deployers("bound", "bound", "bound", "bound", "bound", "bound"))
  page.stand.api[f"PUT {ENV}/shop-dev"] = (200, {"result": "configured"})
  page.locator("#env-serves-edit").click()
  sheet = page.locator(".nk-sheet")
  expect(sheet).to_be_visible()
  sheet.locator('[data-act="ok"]').click()
  expect(page.locator(".nk-snack")).to_contain_text("environments/shop-dev configured")
  sent = [body for key, body in page.stand.bodies if key == f"PUT {ENV}/shop-dev"]
  assert len(sent) == 1 and sent[0]["spec"]["fromCli"] == "applied meanwhile", sent


def test_bind_again_is_disabled_while_it_runs_and_the_focus_comes_back_to_it(portal_page):
  open_page, expect = portal_page
  stuck = deployers("bound", "bound", "bound", "bound", "notBound", "bound")
  page = deploy_stand(open_page, stuck)
  # The PUT answers late, so the button is seen while the bind runs; the apply leaves it still not bound.
  page.stand.api[f"PUT {ENV}/shop-dev"] = (200, {"result": "unchanged"})
  button = page.locator("#env-serves-bind")
  held = []
  page.route(f"**{ENV}/shop-dev", lambda route: held.append(route) if route.request.method == "PUT" else route.fallback())
  button.click()
  expect(button).to_be_disabled()
  # A draw meanwhile (the list's poll, the fold) keeps the very button, disabled, and sends no second PUT.
  page.locator("#env-serves-fold").click()
  expect(page.locator("#env-serves-rows .nk-row-title")).to_have_count(6)
  expect(page.locator("#env-serves-bind")).to_be_disabled()
  assert [key for key, _ in page.stand.bodies if key.startswith("PUT")] == []
  expect(button).to_be_disabled()
  # The PUT is on its way once the bind's first read is answered: wait for it, then let it through.
  for _ in range(100):
    if held:
      break
    page.wait_for_timeout(50)
  assert len(held) == 1, "the PUT never left the portal"
  # The fold took the focus; with it on the body again (what a click on the disabled button leaves), it returns to the button.
  page.locator("body").evaluate("() => document.activeElement && document.activeElement.blur()")
  held[0].fallback()
  expect(page.locator(".nk-snack")).to_contain_text("Nothing bound yet: 1 still cannot deploy into shop-dev")
  expect(button).to_be_enabled()
  expect(button).to_be_focused()
  assert len([key for key, _ in page.stand.bodies if key.startswith("PUT")]) == 1
