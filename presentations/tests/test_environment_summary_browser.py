"""An Environment on a Project's and an Organization's Environments tab (#3586, #3530; the approved mockup
docs/specs/0017-user-onboarding/project-picker-v2.html, envSummary), in the real portal on the Organizations' stand-in API
(test_organizations_browser.py): a summary (the state once, when it expires with its Nereid, the Serves card with no Edit,
one line on where the rest is), an expired one in the past, Open in Environments and Back to the same tab and item; the
rows' second line, the expired ones behind the Expired chip, and every count of live ones only; at 390 x 844 and
1440 x 900, in English and pt-BR. Skips when there is no browser."""
import pathlib

import pytest

HERE = pathlib.Path(__file__).resolve().parent


def load(name, path):
  import importlib.machinery
  import importlib.util
  loader = importlib.machinery.SourceFileLoader(name, str(path))
  spec = importlib.util.spec_from_loader(name, loader)
  module = importlib.util.module_from_spec(spec)
  loader.exec_module(module)
  return module


org = load("organizations_browser", HERE / "test_organizations_browser.py")
still_page = org.baseline.still_page
PHONE, DESK, NOW = org.PHONE, org.DESK, org.NOW
MOBILE = "prj-d4d4d4d4d4"
RULE = "Its health and its workloads are on the Environments screen."
PAST = "What it ran is on the Environments screen."


def lasting(env, expires, phase="Ready"):
  env["status"].update(phase=phase, expiresAt=expires)
  return env


def stand():
  """The Organizations' tree and Environments, with pay-dev 3 hours from its end, pay-old ended 2 days ago, pay-late past
  its end while its phase still says Ready, and wide serving six Projects."""
  made = org.org_stand()
  made.projects.append({"metadata": {"name": MOBILE}, "spec": {"name": "mobile", "parent": {"kind": "Organization", "id": org.ORG}}})
  _, found = made.reads["/v1/environment/environments"]
  items = [each for each in found["items"] if each["metadata"]["name"] != "pay-dev"]
  pay = lambda name: org.environment(name, "Project", org.PAY)
  made.reads["/v1/environment/environments"] = (200, {"items": [
    *items, lasting(pay("pay-dev"), "2026-12-12T15:00:00Z"), lasting(pay("pay-old"), "2026-12-10T12:00:00Z", "Expired"),
    lasting(pay("pay-late"), "2026-12-12T11:00:00Z"),
    org.serving("wide", [MOBILE, org.PAY, org.API, org.HOOKS, org.LEDGER, org.CHECKOUT])]})
  return made


# The two screens the tab is on: its route, the ids of its rows, item, name, line, facts and filter, and the live and the
# expired Environments it lists.
PROJECT = {"route": f"#/projects/open/{org.PAY}/environments", "screen": "#projects", "split": "#projects-split", "rows": "#projects-rows", "one": "#projects-one",
           "name": "#projects-name", "line": "#projects-item-line", "facts": "#projects-facts", "filter": "#projects-filter", "chips": "#projects-chips",
           "live": ["pay-dev", "shared-qa", "wide"], "expired": ["pay-late", "pay-old"]}
ORGANIZATION = {"route": f"#/organizations/open/{org.ORG}/environments", "screen": "#organizations", "split": "#org-split", "rows": "#org-rows", "one": "#org-one",
                "name": "#org-name", "line": "#org-item-line", "facts": "#org-facts", "filter": "#org-filter", "chips": "#org-chips",
                "live": ["api-dev", "checkout-dev", "org-wide", "pay-dev", "shared-qa", "wide"], "expired": ["pay-late", "pay-old"]}
SCREENS = pytest.mark.parametrize("at", [PROJECT, ORGANIZATION], ids=["project", "organization"])
# A Project's own list is a table on a desktop (#4695), whose names open the Environment's own screen: its summary is a
# phone's alone (test_projects_table_browser.py has the table).
PLACES = pytest.mark.parametrize("size, at", [(PHONE, PROJECT), (PHONE, ORGANIZATION), (DESK, ORGANIZATION)],
                                 ids=["phone-project", "phone-organization", "desk-organization"])


def opened_on(opened, size, at, item="", made=None):
  page = opened(made or stand(), size, "light", NOW, at["route"] + (f"/{item}" if item else ""))
  page.locator(f"{at['split']}:not([data-loading])").wait_for()
  page.locator(f"{at['rows']} [data-kind=environment]").first.wait_for(state="attached")
  return page


def names(page, at):
  return page.locator(f"{at['rows']} [data-kind=environment] .nk-pane-row-name")


def chip(page, at, status):
  return page.locator(f"{at['chips']} [data-status={status}]")


@PLACES
def test_a_live_environment_is_a_summary_with_the_rest_on_its_own_screen(still_page, size, at):
  opened, expect = still_page
  page = opened_on(opened, size, at, "pay-dev")
  one = page.locator(at["one"])
  expect(page.locator(at["name"])).to_have_text("pay-dev")
  # The state once, as the chip; when it expires and its Nereid in the line; no second set of facts.
  expect(one.locator(".nk-state-chip")).to_have_text(["Ready"])
  expect(page.locator(at["line"])).to_have_text("Expires in 3h · vcluster")
  expect(page.locator(f"{at['facts']} > *")).to_have_count(0)
  # The Serves card is open, with no Edit and nothing to unfold.
  expect(one.locator(".projects-serves .nk-card-title")).to_have_text("Serves · 1 Project")
  expect(one.locator(".projects-serves .nk-row-title")).to_have_text(["payments"])
  expect(one.locator(".projects-serves .nk-row-title")).to_be_visible()
  expect(one.locator(".projects-serves .nk-row-line")).to_have_text(["root Project"])
  expect(one.locator(".projects-serves button")).to_have_count(0)
  expect(one.locator(".projects-env-rest")).to_have_text(RULE)
  shown = one.locator('.nk-item-bar [data-role="env-screen"]')
  expect(shown).to_have_text("Open in Environments")
  # The first action of the command bar (#3800, newer than the mockup's filled button, which the NDS item header refuses).
  expect(shown).to_be_visible()
  expect(one.locator(".projects-actions > *").first).to_have_attribute("data-role", "env-screen")
  org.baseline.assert_no_overflow(page)


@PLACES
@pytest.mark.parametrize("item, line", [("pay-old", "Ended 2 days ago · vcluster"), ("pay-late", "Ended 1 hour ago · vcluster")])
def test_an_expired_environment_speaks_of_the_past(still_page, size, at, item, line):
  opened, expect = still_page
  page = opened_on(opened, size, at, item)
  one = page.locator(at["one"])
  expect(page.locator(at["name"])).to_have_text(item)
  expect(one.locator(".nk-state-chip")).to_have_text(["Expired"])
  expect(page.locator(at["line"])).to_have_text(line)
  expect(one.locator(".projects-serves .nk-card-title")).to_have_text("Served · 1 Project")
  expect(one.locator(".projects-serves-rule")).to_have_count(0)
  expect(one.locator(".projects-env-rest")).to_have_text(PAST)
  # A link to an expired one shows the list that holds it.
  expect(chip(page, at, "expired")).to_have_attribute("aria-pressed", "true")
  expect(names(page, at)).to_have_text(at["expired"])


@PLACES
@pytest.mark.parametrize("item", ["pay-dev", "pay-old"])
def test_open_in_environments_and_back_returns_to_the_tab_with_the_same_item(still_page, size, at, item):
  opened, expect = still_page
  page = opened_on(opened, size, at, item)
  page.locator(f'{at["one"]} [data-role="env-screen"]').click()
  org.until(page, f"() => location.hash === '#/environments/{item}'")
  expect(page.locator("#env-name")).to_have_text(item)
  page.go_back()
  org.until(page, f"() => location.hash === '{at['route']}/{item}'")
  expect(page.locator(at["screen"])).to_be_visible()
  expect(page.locator(at["name"])).to_have_text(item)
  expect(page.locator(f'{at["one"]} [data-role="env-screen"]')).to_be_focused()


@PLACES
def test_the_rows_say_what_each_serves_and_when_it_expires_and_the_expired_are_behind_their_chip(still_page, size, at):
  opened, expect = still_page
  page = opened_on(opened, size, at)
  row = lambda name: page.locator(f"{at['rows']} [data-id={name}] .nk-pane-row-meta")
  expect(names(page, at)).to_have_text(at["live"])
  expect(row("pay-dev")).to_have_text("project/payments · expires in 3h")
  expect(row("shared-qa")).to_have_text("project/payments +1 · never expires" if at is PROJECT else "project/checkout +1 · never expires")
  # The line is whole beside its chip: the expiry is never cut.
  org.until(page, "() => [...document.querySelectorAll('%s .nk-pane-row-meta')].every((node) => node.scrollWidth <= node.clientWidth)" % at["rows"])
  if at is ORGANIZATION:
    expect(row("api-dev")).to_have_text("project/payments-api · never expires")
    expect(row("org-wide")).to_have_text("no Project · never expires")
  expect(chip(page, at, "live")).to_have_attribute("aria-pressed", "true")
  expect(chip(page, at, "live").locator(".nk-chip-count")).to_have_text(str(len(at["live"])))
  expect(chip(page, at, "expired").locator(".nk-chip-count")).to_have_text("2")
  # The tab's label counts the live ones.
  expect(page.locator('#reef-tabs [data-own="environments"] .tab-count')).to_have_text(str(len(at["live"])))
  chip(page, at, "expired").click()
  expect(names(page, at)).to_have_text(at["expired"])
  expect(row("pay-old")).to_have_text("project/payments · ended 2 days ago")
  # One opened and closed again leaves the list it was opened from.
  page.locator(f"{at['rows']} [data-id=pay-old]").click()
  expect(page.locator(at["name"])).to_have_text("pay-old")
  if size == PHONE:
    page.locator("#app-back").click()
    expect(page.locator(at["split"])).to_have_attribute("data-pane", "list")
  expect(names(page, at)).to_have_text(at["expired"])
  # Live again, with the expired one still chosen beside the list: the live ones, and the item is one of them.
  chip(page, at, "live").click()
  expect(names(page, at)).to_have_text(at["live"])
  if size == DESK:
    expect(page.locator(at["name"])).to_have_text(at["live"][0])
  org.baseline.assert_no_overflow(page)


@SCREENS
def test_a_list_with_only_expired_ones_says_no_live_one_is_there(still_page, at):
  opened, expect = still_page
  made = stand()
  status, found = made.reads["/v1/environment/environments"]
  made.reads["/v1/environment/environments"] = (status, {"items": [each for each in found["items"] if each["metadata"]["name"] == "pay-old"]})
  page = opened(made, PHONE, "light", NOW, at["route"])
  page.locator(f"{at['split']}:not([data-loading])").wait_for()
  expect(page.locator(f"{at['rows']} .nk-pane-none")).to_have_text("No live Environment here: the expired ones are behind Expired.")
  # The shell draws no count of 0.
  expect(page.locator('#reef-tabs [data-own="environments"]')).to_have_text("Environments")


def test_the_projects_and_the_organization_count_live_environments_only(still_page):
  opened, expect = still_page
  page = opened(stand(), DESK, "light", NOW, f"#/projects/projects/{org.PAY}")
  expect(page.locator("#projects-fields dl > div").filter(has_text="Environments").locator("dd")).to_have_text("3")
  expect(page.locator('#reef-tabs [data-own="environments"] .tab-count')).to_have_text("3")
  page.evaluate(f"() => {{ location.hash = '#/organizations/organizations/{org.ORG}'; }}")
  expect(page.locator(f'#org-rows [data-id="{org.ORG}"] .nk-pane-row-meta')).to_contain_text("6 Environments")
  expect(page.locator("#org-facts dd").nth(2)).to_have_text("6")


@SCREENS
def test_more_than_five_served_projects_fold_and_the_button_keeps_the_focus(still_page, at):
  opened, expect = still_page
  page = opened_on(opened, PHONE, at, "wide")
  rows = page.locator(f"{at['one']} .projects-serves .nk-row-title")
  more = page.locator(f'{at["one"]} .projects-serves [data-role="serves-all"]')
  expect(rows).to_have_text(["checkout", "mobile", "payments", "ledger", "payments-api"])
  expect(more).to_have_text("Show all 6")
  more.click()
  expect(rows).to_have_text(["checkout", "mobile", "payments", "ledger", "payments-api", "webhooks"])
  expect(page.locator(f"{at['one']} .projects-serves .nk-row-line").last).to_have_text("payments › payments-api")
  expect(more).to_have_text("Show fewer")
  expect(more).to_be_focused()
  more.click()
  expect(rows).to_have_count(5)


def ends_soon():
  """The stand with pay-dev two minutes from its end."""
  made = stand()
  for each in made.reads["/v1/environment/environments"][1]["items"]:
    if each["metadata"]["name"] == "pay-dev":
      each["status"]["expiresAt"] = "2026-12-12T12:02:00Z"
  return made


def read_after_its_end(page, expect, at, pane):
  """The clock passes pay-dev's end and the screen reads again, by the refresh control of the pane shown."""
  page.clock.set_fixed_time("2026-12-12T12:03:00Z")
  page.locator(f"{at['split']} {pane} .nk-refresh [data-act=refresh]").click()
  expect(page.locator(at["line"])).to_have_text("Ended 1 minute ago · vcluster")
  expect(page.locator(at["name"])).to_have_text("pay-dev")
  expect(page.locator(f"{at['one']} .nk-state-chip")).to_have_text(["Expired"])


@SCREENS
def test_one_that_ends_while_open_on_a_phone_stays_and_its_list_is_the_live_one(still_page, at):
  opened, expect = still_page
  page = opened_on(opened, PHONE, at, "pay-dev", ends_soon())
  read_after_its_end(page, expect, at, ".nk-pane-item")
  page.locator(f"{at['one']} .nk-item-back").click()
  expect(page.locator(at["split"])).to_have_attribute("data-pane", "list")
  expect(chip(page, at, "live")).to_have_attribute("aria-pressed", "true")
  expect(names(page, at)).to_have_text([each for each in at["live"] if each != "pay-dev"])
  # Opened again from its own list, it is on that list.
  chip(page, at, "expired").click()
  page.locator(f"{at['rows']} [data-id=pay-dev]").click()
  expect(page.locator(at["name"])).to_have_text("pay-dev")
  expect(chip(page, at, "expired")).to_have_attribute("aria-pressed", "true")


@pytest.mark.parametrize("item", ["", "pay-dev"], ids=["chosen-in-the-list", "in-the-address"])
def test_one_that_ends_while_open_beside_the_list_stays_until_a_chip_is_tapped(still_page, item):
  opened, expect = still_page
  at = ORGANIZATION
  page = opened_on(opened, DESK, at, item, ends_soon())
  if not item:
    page.locator(f"{at['rows']} [data-id=pay-dev]").click()
  expect(page.locator(at["name"])).to_have_text("pay-dev")
  read_after_its_end(page, expect, at, ".nk-pane-list")
  expect(chip(page, at, "live")).to_have_attribute("aria-pressed", "true")
  expect(names(page, at)).to_have_text([each for each in ORGANIZATION["live"] if each != "pay-dev"])
  # A second read leaves it there too.
  page.clock.set_fixed_time("2026-12-12T12:04:00Z")
  page.locator(f"{at['split']} .nk-pane-list .nk-refresh [data-act=refresh]").click()
  expect(page.locator(at["line"])).to_have_text("Ended 2 minutes ago · vcluster")
  expect(page.locator(at["name"])).to_have_text("pay-dev")
  chip(page, at, "live").click()
  expect(page.locator(at["name"])).to_have_text(ORGANIZATION["live"][0])


def test_a_chip_tapped_beside_an_item_in_the_address_shows_that_list_and_its_first(still_page):
  opened, expect = still_page
  at = ORGANIZATION
  page = opened_on(opened, DESK, at, "shared-qa")
  chip(page, at, "expired").click()
  # The address drops the item (a Project's own drops its first tab too).
  org.until(page, "() => !location.hash.includes('shared-qa')")
  expect(chip(page, at, "expired")).to_have_attribute("aria-pressed", "true")
  expect(names(page, at)).to_have_text(at["expired"])
  expect(page.locator(at["name"])).to_have_text("pay-late")
  # Back to the address with the item: its own list again.
  page.go_back()
  expect(page.locator(at["name"])).to_have_text("shared-qa")
  expect(chip(page, at, "live")).to_have_attribute("aria-pressed", "true")


@SCREENS
def test_the_filter_finds_a_project_served_and_never_the_owner(still_page, at):
  opened, expect = still_page
  page = opened_on(opened, PHONE, at)
  page.locator(at["filter"]).fill("checkout")
  expect(names(page, at)).to_have_text(["shared-qa", "wide"] if at is PROJECT else ["checkout-dev", "shared-qa", "wide"])
  page.locator(at["filter"]).fill("organization")
  expect(names(page, at)).to_have_count(0)


def test_an_environment_that_names_no_project_says_so(still_page):
  opened, expect = still_page
  page = opened_on(opened, PHONE, ORGANIZATION, "org-wide")
  expect(page.locator("#org-one .projects-serves .nk-card-title")).to_have_text("Serves · no Project")
  expect(page.locator("#org-one .projects-serves .nk-row")).to_have_count(0)
  expect(page.locator("#org-one .projects-serves-rule")).to_contain_text("It names no Project")


@SCREENS
def test_the_refresh_line_is_over_the_summary_when_the_list_is_not_beside_it(still_page, at):
  opened, expect = still_page
  page = opened_on(opened, PHONE, at, "pay-dev")
  line = page.locator(f"{at['one']} .nk-refresh")
  expect(line).to_be_visible()
  expect(line.locator(".nk-refresh-text")).to_contain_text("Updated")
  if at is PROJECT:
    return
  page.set_viewport_size({"width": DESK[0], "height": DESK[1]})
  expect(line).to_be_hidden()
  expect(page.locator(f"{at['split']} .nk-pane-list .nk-refresh")).to_be_visible()


def test_the_summary_and_the_rows_in_pt_br(still_page):
  opened, expect = still_page
  at = ORGANIZATION
  page = opened_on(opened, DESK, at, "shared-qa")
  page.locator('[data-language="pt-BR"]').first.dispatch_event("click")
  page.locator(f"{at['rows']} [data-id=pay-dev]").click()
  one = page.locator(at["one"])
  expect(page.locator(at["line"])).to_have_text("Expira em 3h · vcluster")
  expect(one.locator(".projects-serves .nk-card-title")).to_have_text("Serve · 1 Projeto")
  expect(one.locator(".projects-env-rest")).to_have_text("A saúde e os workloads dele estão na tela Environments.")
  expect(chip(page, at, "live")).to_contain_text("Ativos")
  chip(page, at, "expired").click()
  expect(page.locator(f"{at['rows']} [data-id=pay-old] .nk-pane-row-meta")).to_have_text("project/payments · terminou há 2 dias")
  page.locator(f"{at['rows']} [data-id=pay-old]").click()
  expect(page.locator(at["line"])).to_have_text("Terminou há 2 dias · vcluster")
  expect(one.locator(".projects-serves .nk-card-title")).to_have_text("Serviu · 1 Projeto")
  expect(one.locator(".projects-env-rest")).to_have_text("O que ele rodou está na tela Environments.")
