"""The Serves card of an Environment (ADR 0041, #3291) in the real portal (index.html, app.js, environments.js, kit.css,
app.css) on a stand-in API: the count and the top-level Projects grouped, the first three Projects, "Show all" in place up
to ten; a Project owner with no serves shows that Project; an Organization's with no serves says it serves none, and why.
Read-only: no Change yet (#3297). A Project the person's tree does not hold is named by its id. At each width, in light
and in dark, the card stays inside the window; NEREUS_SERVES_SHOTS=<folder> keeps a picture of each. Skips when there is
no browser."""
import os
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
# shop-dev serves five Projects, one of them outside the person's tree; staging keeps its Project owner; billing-dev is
# the Organization's, with no serves.
SERVED = ["prj-triton", "prj-docs", "prj-cli", "prj-website", "prj-hidden"]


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


def card(page):
  return page.locator("#env-serves")


def test_the_card_counts_groups_and_shows_the_first_three(portal_page):
  open_page, expect = portal_page
  page = opened(open_page)
  expect(page.locator("#env-serves-title")).to_have_text("Serves · 5 Projects")
  # Waits for the Projects' read: the NAMEs, grouped by their top-level Project; the hidden one is its id.
  expect(page.locator("#env-serves-groups")).to_have_text("nereus (2), prj-hidden, website (2)")
  expect(page.locator("#env-serves-rows .nk-row-title")).to_have_text(["cli", "triton", "prj-hidden"])
  expect(page.locator("#env-serves-rows .nk-row-line")).to_have_text(["nereus", "nereus › reefs"])
  expect(page.locator("#env-serves-rows .nk-pick-tile")).to_have_text(["CL", "TR", "PR"])
  expect(page.locator("#env-serves-fold")).to_have_text("Show all 5")
  expect(page.locator("#env-serves-rule")).to_have_text("Only the Projects it names: a sub-project is served only when it is named too.")
  # Read-only: nothing in the card changes what it serves (#3297).
  expect(card(page).get_by_role("button", name="Change")).to_have_count(0)


def test_show_all_opens_them_in_place_and_show_fewer_folds_them(portal_page):
  open_page, expect = portal_page
  page = opened(open_page)
  fold = page.locator("#env-serves-fold")
  expect(fold).to_have_text("Show all 5")
  fold.click()
  expect(page.locator("#env-serves-rows .nk-row-title")).to_have_text(["cli", "triton", "prj-hidden", "website", "docs"])
  expect(fold).to_have_text("Show fewer")
  expect(fold).to_have_attribute("aria-expanded", "true")
  fold.click()
  expect(page.locator("#env-serves-rows .nk-row-title")).to_have_count(3)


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
  expect(page.locator("#env-serves-groups")).to_have_text("nereus (2), prj-hidden, website (2)")
  page.locator("#env-serves-fold").click()
  expect(page.locator("#env-serves-rows .nk-row-title")).to_have_count(5)
  card(page).scroll_into_view_if_needed()
  box = card(page).bounding_box()
  assert box["x"] >= 0 and box["x"] + box["width"] <= width, (width, box)
  for each in page.locator("#env-serves .nk-row, #env-serves-groups, #env-serves-rule").all():
    inner = each.bounding_box()
    assert inner["x"] >= box["x"] - 0.5 and inner["x"] + inner["width"] <= box["x"] + box["width"] + 0.5, (width, inner, box)
  folder = os.environ.get("NEREUS_SERVES_SHOTS")
  if folder:
    pathlib.Path(folder).mkdir(parents=True, exist_ok=True)
    page.screenshot(path=f"{folder}/serves-{width}-{scheme}.png")
    card(page).screenshot(path=f"{folder}/serves-card-{width}-{scheme}.png")
