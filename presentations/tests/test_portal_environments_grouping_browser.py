"""The Environments list's Group by and Sort (#3297, the mockup docs/specs/0017-user-onboarding/project-picker.html) in
the real portal (index.html, app.js, environments.js, listview.js, kit.css, app.css) on a stand-in API: Status and Name
ascending by default; grouped by Project each Environment shows once, one that serves two Projects under "Several
Projects", last; Mandate and Expiry; None restores the flat list; the choice survives a reload; on a tablet the list's
column titles sort on click, with an arrow and aria-sort, on the same state as the Sort chip. Skips when there is no
browser."""
import pathlib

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


def grouping_api():
  """The four Environments of the navigation tests; shop-dev serves two Projects, billing-dev is the Organization's."""
  base = navigation.ENVIRONMENTS
  items = []
  for each in base[ENV][1]["items"]:
    if each["metadata"]["name"] == "shop-dev":
      each = {**each, "spec": {"owner": {"kind": "Organization", "name": "acme"}, "serves": [{"kind": "Project", "id": "shop"}, {"kind": "Project", "id": "docs"}]}}
    items.append(each)
  return {**base, ENV: (200, {"items": items})}


def listed(open_page, width=390, height=844):
  return navigation.environments(navigation.home(open_page([], width=width, height=height, api=grouping_api())))


def titles(page):
  return page.locator("#env-groups .nk-group-title")


def names(page):
  return page.locator("#env-rows .nk-pane-row-name")


def pick(page, chip, choice):
  page.locator(chip).click()
  page.locator(f".nk-menu [data-id='{choice}']").click()


def test_status_and_name_by_default(portal_page):
  open_page, expect = portal_page
  page = listed(open_page)
  expect(page.locator("#env-group")).to_have_text("Group: Status")
  expect(page.locator("#env-group")).to_have_attribute("aria-pressed", "true")
  expect(page.locator("#env-sort")).to_have_text("Sort: Name")
  expect(page.locator("#env-sort")).to_have_attribute("aria-label", "Sort: Name, ascending")
  expect(titles(page)).to_have_text(["Attention · 2", "Ready · 2"])
  expect(names(page)).to_have_text(["pr-2291", "shop-dev", "billing-dev", "staging"])
  # The state chips still filter, and keep their four.
  expect(page.locator("#env-chips [data-filter]")).to_have_count(4)


def test_by_project_each_environment_shows_once_and_several_projects_goes_last(portal_page):
  open_page, expect = portal_page
  page = listed(open_page)
  pick(page, "#env-group", "project")
  expect(page.locator("#env-group")).to_have_text("Group: Project")
  expect(titles(page)).to_have_text(["shop · 2", "Several Projects · 1", "No Project · 1"])
  expect(names(page)).to_have_text(["pr-2291", "staging", "shop-dev", "billing-dev"])
  expect(names(page).filter(has_text="shop-dev")).to_have_count(1)


def test_by_mandate_and_by_expiry(portal_page):
  open_page, expect = portal_page
  page = listed(open_page)
  pick(page, "#env-group", "mandate")
  expect(titles(page)).to_have_text(["vcluster · 4"])
  pick(page, "#env-group", "expiry")
  expect(titles(page)).to_have_text(["A day or more · 1", "Never · 3"])
  expect(names(page)).to_have_text(["pr-2291", "billing-dev", "shop-dev", "staging"])


def test_none_restores_the_flat_list_and_the_choice_survives_a_reload(portal_page):
  open_page, expect = portal_page
  page = listed(open_page)
  pick(page, "#env-group", "none")
  expect(page.locator("#env-group")).to_have_text("Group by")
  expect(page.locator("#env-group")).to_have_attribute("aria-pressed", "false")
  expect(titles(page)).to_have_count(0)
  expect(names(page)).to_have_text(["billing-dev", "pr-2291", "shop-dev", "staging"])
  pick(page, "#env-sort", "serves")
  expect(page.locator("#env-sort")).to_have_text("Sort: Serves")
  expect(names(page)).to_have_text(["billing-dev", "pr-2291", "staging", "shop-dev"])
  pick(page, "#env-sort", "desc")
  expect(page.locator("#env-sort")).to_have_attribute("aria-label", "Sort: Serves, descending")
  expect(names(page)).to_have_text(["shop-dev", "pr-2291", "staging", "billing-dev"])
  page.reload()
  page.locator("#env-rows:not([hidden]) .nk-pane-row").first.wait_for()
  expect(page.locator("#env-group")).to_have_text("Group by")
  expect(page.locator("#env-sort")).to_have_attribute("aria-label", "Sort: Serves, descending")
  expect(names(page)).to_have_text(["shop-dev", "pr-2291", "staging", "billing-dev"])


def test_a_phone_and_a_computer_show_no_column_titles(portal_page):
  open_page, expect = portal_page
  expect(listed(open_page).locator("#env-cols")).to_be_hidden()
  expect(listed(open_page, width=1440, height=900).locator("#env-cols")).to_be_hidden()


def test_on_a_tablet_the_column_titles_sort_on_click_as_the_chip_does(portal_page):
  open_page, expect = portal_page
  page = listed(open_page, width=768, height=1024)
  cols = page.locator("#env-cols")
  expect(cols).to_be_visible()
  expect(cols.locator("[role=columnheader]")).to_have_text(["Name", "Serves", "Expires", "Status"])
  expect(cols.locator("[aria-sort]")).to_have_count(1)
  expect(cols.locator("[aria-sort]")).to_have_attribute("aria-sort", "ascending")
  # Each row's cells under the titles: its Serves and its Expires.
  shop = page.locator("#env-rows .nk-pane-row", has_text="shop-dev")
  expect(shop.locator(".env-cell")).to_have_text(["2 Projects", "Never"])
  expect(page.locator("#env-rows .nk-pane-row", has_text="pr-2291").locator(".env-cell")).to_have_text(["shop", "in 2d"])
  cols.locator("[data-sort=name]").click()
  expect(cols.locator("[aria-sort]")).to_have_attribute("aria-sort", "descending")
  expect(page.locator("#env-sort")).to_have_attribute("aria-label", "Sort: Name, descending")
  expect(cols.locator("[data-sort=name]")).to_be_focused()
  cols.locator("[data-sort=expires]").click()
  expect(page.locator("#env-sort")).to_have_text("Sort: Expires")
  expect(cols.locator("[role=columnheader]").nth(2)).to_have_attribute("aria-sort", "ascending")
  expect(titles(page)).to_have_text(["Attention · 2", "Ready · 2"])
  expect(names(page)).to_have_text(["pr-2291", "shop-dev", "billing-dev", "staging"])
