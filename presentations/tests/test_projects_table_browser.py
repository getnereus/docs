"""The Projects on a desktop (#4695, nds/patterns/list-and-item) in the real portal, on the Organizations' stand-in API: a table of the
tree, up to three levels, with the parents quiet before a name; the sort and the filter over all of it; a name that opens the Project's own
screen, its Overview first with the Fields card, then a table per tab, the same buttons on each; the way back to a list as it was left, to
a parent's Sub-projects and from an Environment; and the delete of several, each with what goes with it, for who may delete each one.
Under 840 px the rows of before, whose pictures test_projects_browser.py keeps. Skips when there is no browser. NEREUS_SHOTS=<folder>
keeps a picture of each step."""
import os
import pathlib
import re

import pytest

import table_filter

HERE = pathlib.Path(__file__).resolve().parent


def load(name, path):
  import importlib.machinery
  import importlib.util
  loader = importlib.machinery.SourceFileLoader(name, str(path))
  module = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
  loader.exec_module(module)
  return module


deletes = load("project_delete_browser", HERE / "test_project_delete_browser.py")
projects, org = deletes.projects, deletes.org
still_page, baseline = projects.still_page, projects.baseline
PHONE, DESK, TABLET = org.PHONE, org.DESK, (1024, 768)
ORG, PAY, CHECKOUT, API, HOOKS, LEDGER = org.ORG, org.PAY, org.CHECKOUT, org.API, org.HOOKS, org.LEDGER
TABLE = "#projects-rows .nk-data-table"
STRIP = f"{TABLE} .nk-data-table-strip"
TREE = [CHECKOUT, PAY, LEDGER, API, HOOKS]
ENVIRONMENTS = org.ENVIRONMENTS_AT
MARK = "#projects .nk-itab-alert"
OWN = "#projects .nk-itab-panel:not([inert]) .nk-data-table"
ACTIVE = '#context-crumb .context-part[aria-current="true"]'


def shot(page, step, scheme="light"):
  if os.environ.get("NEREUS_SHOTS"):
    projects.still(page)
    page.screenshot(path=str(pathlib.Path(os.environ["NEREUS_SHOTS"]) / f"{step}-{page.viewport_size['width']}-{scheme}.png"))


def link(page, project):
  return page.locator(f'{TABLE} a[data-id="{project}"]')


def box(page, project):
  return page.locator(f'{TABLE} [data-act="tick"][data-id="{project}"]')


def head(page, name):
  return page.locator(f"{TABLE} thead [data-act=sort]", has_text=re.compile(f"^{name}$"))


def filtered(page, text):
  table_filter.typed(page.locator(TABLE), "Name", text)


def own(page, item):
  """A name in the table of the opened Project's open tab."""
  return page.locator(f'{OWN} a[data-id="{item}"]')


def own_rows(expect, page, wanted):
  projects.attributes_are(expect, page.locator(f"{OWN} a[data-kind]"), "data-id", wanted)


def own_filtered(page, text):
  table_filter.typed(page.locator(OWN), "Name", text)


tab, panel, titled, chosen = projects.tab, projects.panel, projects.titled, projects.chosen


def at(page, expect, stand, route):
  expect(page).to_have_url(f"{stand.url}/{route}")


def many(stand, count=60):
  """Projects p-1 to p-60 right under the Organization, in place of the tree."""
  stand.projects = [{"metadata": {"name": f"prj-many{n:06}"}, "spec": {"name": f"p-{n}", "parent": {"kind": "Organization", "id": ORG}}} for n in range(1, count + 1)]
  return stand


@pytest.mark.parametrize("size", [DESK, TABLET])
def test_the_tree_is_a_table_with_the_parents_quiet_before_a_name(still_page, size):
  opened, expect = still_page
  page = projects.opened_on(opened, deletes.delete_stand(), size)
  projects.rows_are(expect, page, TREE)
  expect(page.locator(f"{TABLE} thead [data-act=sort]")).to_have_text(["Name", "Sub-projects", "Environments", "Teams"])
  expect(link(page, HOOKS)).to_have_text("payments / payments-api / webhooks")
  expect(link(page, HOOKS).locator(".nk-data-table-lead")).to_have_text("payments / payments-api /")
  expect(link(page, PAY).locator(".nk-data-table-lead")).to_have_count(0)
  expect(page.locator(f"{TABLE} tbody tr").nth(1).locator("td:not([data-tick])")).to_have_text(["payments", "3", "2", "2"])
  # Nothing beside it, no action on a row, and what is made is over it.
  expect(page.locator("#projects-one")).to_be_hidden()
  expect(page.locator(f"{TABLE} tbody button")).to_have_count(0)
  expect(page.locator("#projects-list .nk-data-table-tools [data-role]")).to_have_text(["New Project"])
  expect(page.locator("#shell-fab")).to_be_hidden()
  expect(page.locator("#projects-fold-all, #projects-sort")).to_have_count(2)
  for gone in ("#projects-fold-all", "#projects-sort"):
    expect(page.locator(gone)).to_be_hidden()
  baseline.assert_no_overflow(page)


def test_the_sort_and_the_filter_are_over_the_whole_tree(still_page):
  opened, expect = still_page
  page = projects.opened_on(opened, org.org_stand(), DESK)
  head(page, "Sub-projects").click()
  head(page, "Sub-projects").click()
  # The same number keeps the tree's order.
  projects.rows_are(expect, page, [PAY, API, CHECKOUT, LEDGER, HOOKS])
  expect(page.locator(f"{TABLE} th[data-sorted]")).to_have_attribute("aria-sort", "descending")
  filtered(page, "payments-api")
  projects.rows_are(expect, page, [API, HOOKS])
  filtered(page, "nothing")
  expect(page.locator(f"{TABLE} .nk-data-table-none")).to_contain_text("Nothing matches the filter.")


def test_the_active_project_s_table_is_what_is_under_it_and_says_which_it_is(still_page):
  opened, expect = still_page
  stand = org.org_stand()
  page = projects.opened_on(opened, stand, DESK, route=f"#/projects/projects/{API}")
  projects.from_more(page, "Make active")
  expect(page.locator(ACTIVE)).to_contain_text("payments-api")
  expect(panel(page, "overview")).to_contain_text("Inside payments, active")
  page.locator("#app-back").click()
  at(page, expect, stand, "#/projects")
  projects.rows_are(expect, page, [API, HOOKS])
  expect(link(page, API)).to_have_text("payments / payments-api")
  expect(page.locator(f"{TABLE} .projects-active")).to_have_text(["active"])


def test_a_name_opens_the_project_on_its_overview_and_the_header_is_the_same_on_each_tab(still_page):
  opened, expect = still_page
  stand = deletes.delete_stand()
  page = projects.opened_on(opened, stand, DESK)
  link(page, API).click()
  at(page, expect, stand, f"#/projects/projects/{API}")
  titled(page, expect, "payments-api")
  expect(page.locator("#app-back")).to_be_focused()
  expect(page.locator("#app-back")).to_have_attribute("aria-label", "All Projects")
  expect(page.locator("#projects .nk-itab-list [role=tab]")).to_have_text(["Overview", "Environments1", "Teams0", "Subprojects1", "Details"])
  chosen(page, expect, "overview")
  buttons = page.locator(f"{projects.HEAD} button")
  expect(buttons).to_have_count(1)
  for name in ("environments", "teams", "subprojects"):
    tab(page, name).click()
    at(page, expect, stand, f"#/projects/projects/{API}?tab={name}")
    expect(buttons).to_have_count(1)
    titled(page, expect, "payments-api")
    expect(page.locator(OWN)).to_be_visible()
    baseline.assert_no_overflow(page)
  projects.commands_are(page, expect, "nereus project get example/payments/payments-api")


def test_a_project_s_own_lists_are_tables_with_what_goes_into_it_over_them(still_page):
  opened, expect = still_page
  stand = org.org_stand()
  stand.can[("projects", PAY)] = (200, {"allowed": True})
  stand.can[("teams", PAY)] = (200, {"allowed": True})
  page = projects.opened_on(opened, stand, DESK, route=f"#/projects/projects/{PAY}?tab=environments")
  heads, tools = page.locator(f"{OWN} thead [data-act=sort]"), page.locator("#projects .nk-itab-panel:not([inert]) .nk-itab-panel-head button")
  expect(heads).to_have_text(["Name", "State", "Serves", "Expires"])
  own_rows(expect, page, ["pay-dev", "shared-qa"])
  expect(page.locator(f"{OWN} tbody tr").nth(1).locator("td")).to_have_text(["shared-qa", "Ready", "project/payments +1", "never expires"])
  expect(page.locator("#projects-env-chips [data-status]")).to_have_text(["Live2", "Expired0"])
  expect(page.locator("#projects-env-chips [data-status]").first).to_be_visible()
  expect(tools).to_have_text(["New environment"])
  tab(page, "teams").click()
  expect(heads).to_have_text(["Name", "Lead", "Members"])
  expect(page.locator(f"{OWN} tbody tr").first.locator("td")).to_have_text(["payments", "dora-lima", "3"])
  expect(tools).to_have_text(["New team"])
  tab(page, "subprojects").click()
  # Right under it alone, so with no path.
  own_rows(expect, page, [LEDGER, API])
  expect(own(page, API)).to_have_text("payments-api")
  expect(tools).to_have_text(["New sub-project"])


@pytest.mark.parametrize("lang", ["en", "pt-BR"])
@pytest.mark.parametrize("many", [True, False])
def test_the_environments_and_the_teams_of_a_project_say_their_count(still_page, lang, many):
  opened, expect = still_page
  stand = org.org_stand()
  stand.can[("teams", PAY)] = (200, {"allowed": True})
  if not many:
    stand.reads[ENVIRONMENTS] = (200, {"items": [org.environment("pay-dev", "Project", PAY)]})
    stand.teams = [each for each in stand.teams if each["metadata"]["name"] != org.ONCALL]
  page = projects.opened_on(opened, stand, DESK, route=f"#/projects/projects/{PAY}?tab=environments")
  page.locator(f'[data-language="{lang}"]').first.dispatch_event("click")
  said = page.locator(f"{OWN} .nk-data-table-strip [role=status]")
  expect(said).to_have_text("2 Environments" if many else "1 Environment")
  expect(said).to_be_visible()
  tab(page, "teams").click()
  expect(said).to_have_text({"en": ["1 team", "2 teams"], "pt-BR": ["1 time", "2 times"]}[lang][many])


def test_a_filter_on_a_project_s_environments_says_how_many_match(still_page):
  opened, expect = still_page
  page = projects.opened_on(opened, org.org_stand(), DESK, route=f"#/projects/projects/{PAY}?tab=environments")
  said = page.locator(f"{OWN} .nk-data-table-strip [role=status]")
  own_filtered(page, "shared")
  own_rows(expect, page, ["shared-qa"])
  shot(page, "environments-filtered")
  expect(said).to_have_text("1 of 2 Environments")
  own_filtered(page, "nothing")
  expect(said).to_have_text("0 of 2 Environments")
  own_filtered(page, "")
  expect(said).to_have_text("2 Environments")


def test_the_count_is_of_the_chip_s_rows_live_or_expired(still_page):
  opened, expect = still_page
  stand = org.org_stand()
  ended = [org.environment(name, "Project", PAY) for name in ("pay-old", "pay-late")]
  for each in ended:
    each["status"]["phase"] = "Expired"
  stand.reads[ENVIRONMENTS] = (200, {"items": ended})
  page = projects.opened_on(opened, stand, DESK, route=f"#/projects/projects/{PAY}?tab=teams")
  tab(page, "environments").click()
  said = page.locator(f"{OWN} .nk-data-table-strip [role=status]")
  expect(page.locator("#projects-env-chips [data-status]")).to_have_text(["Live0", "Expired2"])
  expect(said).to_have_text("0 Environments")
  page.locator('#projects-env-chips [data-status="expired"]').click()
  own_rows(expect, page, ["pay-late", "pay-old"])
  expect(said).to_have_text("2 Environments")


def test_a_list_that_was_not_read_says_no_count(still_page):
  opened, expect = still_page
  stand = org.org_stand()
  stand.reads[ENVIRONMENTS] = (403, {"error": {"code": "Forbidden", "message": "you may not list environments"}})
  page = projects.opened_on(opened, stand, DESK, route=f"#/projects/projects/{PAY}?tab=teams")
  tab(page, "environments").click()
  expect(panel(page, "environments").locator(".nk-itab-notice")).to_contain_text("you may not list environments")
  expect(page.locator(OWN)).to_have_count(0)
  expect(tab(page, "environments").locator(".nk-itab-count")).to_be_hidden()


@pytest.mark.parametrize("way", ["arrow", "browser", "reload"])
def test_the_table_comes_back_as_it_was_left(still_page, way):
  opened, expect = still_page
  stand = many(deletes.delete_stand())
  page = projects.opened_on(opened, stand, DESK)
  filtered(page, "p-")
  head(page, "Name").click()
  page.locator(f'{TABLE} [data-act="next"]').click()
  first = page.locator(f"{TABLE} tbody a").first
  expect(first).to_have_text("p-35")
  box(page, "prj-many000034").check()
  scroll = page.locator(f"{TABLE} .nk-data-table-scroll")
  scroll.evaluate("(node) => { node.scrollTop = 200; }")
  wanted = scroll.evaluate("(node) => node.scrollTop")
  assert wanted > 0
  page.evaluate("() => new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done)))")
  link(page, "prj-many000025").click()
  titled(page, expect, "p-25")
  tab(page, "teams").click()
  expect(tab(page, "teams")).to_have_attribute("aria-selected", "true")
  if way == "reload":
    page.reload()
    expect(page.locator("#app-step")).to_be_visible()
  # A tab takes the address's place: one step back leaves the Project.
  if way == "browser":
    page.go_back()
  else:
    page.locator("#app-back").click()
  at(page, expect, stand, "#/projects")
  expect(first).to_have_text("p-35")
  table_filter.kept(page.locator(TABLE), expect, "Name", "p-")
  expect(box(page, "prj-many000034")).to_be_checked()
  expect(page.locator(STRIP)).to_contain_text("1 selected")
  expect(link(page, "prj-many000025")).to_be_focused()
  expect(link(page, "prj-many000025")).to_be_in_viewport(ratio=1)
  if way != "reload":
    expect(scroll).to_have_js_property("scrollTop", wanted)


def test_a_reload_of_the_list_keeps_its_filter_and_its_page(still_page):
  opened, expect = still_page
  page = projects.opened_on(opened, many(deletes.delete_stand()), DESK)
  filtered(page, "p-")
  page.locator(f'{TABLE} [data-act="next"]').click()
  first = page.locator(f"{TABLE} tbody a").first
  expect(first).to_have_text("p-26")
  page.reload()
  expect(first).to_have_text("p-26")
  table_filter.kept(page.locator(TABLE), expect, "Name", "p-")


def test_a_ticked_project_outside_the_active_one_is_not_said_gone(still_page):
  opened, expect = still_page
  stand = deletes.delete_stand()
  page = projects.opened_on(opened, stand, DESK)
  box(page, CHECKOUT).check()
  link(page, PAY).click()
  projects.from_more(page, "Make active")
  expect(page.locator(ACTIVE)).to_contain_text("payments")
  page.locator("#app-back").click()
  projects.rows_are(expect, page, [PAY, LEDGER, API, HOOKS])
  strip = page.locator(STRIP)
  expect(strip).to_contain_text("1 selected · 1 not in this list")
  expect(strip).not_to_contain_text("exist")
  expect(strip.locator("[data-act=ticked-delete]")).to_have_count(0)
  # One that is really gone is said so, beside it.
  box(page, HOOKS).check()
  stand.projects = [each for each in stand.projects if each["metadata"]["name"] != HOOKS]
  deletes.refresh(page, stand)
  projects.rows_are(expect, page, [PAY, LEDGER, API])
  expect(strip).to_contain_text("2 selected · 1 not in this list · 1 no longer exists")


def test_a_read_keeps_the_ticks_the_scroll_and_the_focus(still_page):
  opened, expect = still_page
  stand = deletes.delete_stand()
  for number in range(30):
    stand.projects.append({"metadata": {"name": f"prj-many{number:02}"}, "spec": {"name": f"many-{number:02}", "parent": {"kind": "Organization", "id": ORG}}})
  page = projects.opened_on(opened, stand, DESK)
  deletes.known(page, expect)
  scrolls = page.locator(f"{TABLE} .nk-data-table-scroll")
  box(page, CHECKOUT).check()
  link(page, "prj-many20").focus()
  scrolled = scrolls.evaluate("(node) => node.scrollTop")
  assert scrolled > 0
  stand.projects.append({"metadata": {"name": "prj-late"}, "spec": {"name": "zebra", "parent": {"kind": "Organization", "id": ORG}}})
  # Pressed by script: the person's focus stays on the name.
  page.locator('#projects-list > .nk-refresh [data-act="refresh"]').evaluate("(node) => node.click()")
  expect(page.locator(f"{TABLE} .nk-data-table-foot")).to_contain_text("of 36")
  expect(box(page, CHECKOUT)).to_be_checked()
  expect(link(page, "prj-many20")).to_be_focused()
  expect(scrolls).to_have_js_property("scrollTop", scrolled)


def test_previous_and_next_follow_the_table_and_keep_the_tab(still_page):
  opened, expect = still_page
  stand = org.org_stand()
  page = projects.opened_on(opened, stand, DESK)
  link(page, PAY).click()
  expect(page.locator("#app-step")).to_contain_text("2 of 5")
  tab(page, "teams").click()
  page.locator('#app-step [data-step="after"]').click()
  at(page, expect, stand, f"#/projects/projects/{LEDGER}?tab=teams")
  expect(page.locator("#app-step")).to_contain_text("3 of 5")
  page.locator("#app-back").click()
  at(page, expect, stand, "#/projects")
  expect(link(page, LEDGER)).to_be_focused()


@pytest.mark.parametrize("by", ["arrow", "browser"])
def test_a_sub_project_goes_back_to_its_parent_s_tab_and_then_to_the_table(still_page, by):
  opened, expect = still_page
  stand = org.org_stand()
  page = projects.opened_on(opened, stand, DESK)
  back = page.locator("#app-back").click if by == "arrow" else page.go_back
  link(page, PAY).click()
  titled(page, expect, "payments")
  tab(page, "subprojects").click()
  own(page, API).click()
  at(page, expect, stand, f"#/projects/projects/{API}")
  # Opened from another list than the tree's: no place in it, and the way back is no "All Projects".
  expect(page.locator("#app-step")).to_be_hidden()
  expect(page.locator("#app-back")).to_have_attribute("aria-label", "Back")
  if by == "arrow":
    tab(page, "teams").click()
    expect(tab(page, "teams")).to_have_attribute("aria-selected", "true")
  back()
  at(page, expect, stand, f"#/projects/projects/{PAY}?tab=subprojects")
  expect(own(page, API)).to_be_focused()
  if by == "arrow":
    back()
    at(page, expect, stand, "#/projects")
    expect(link(page, PAY)).to_be_focused()


def failing(stand, *names, **status):
  """The Environments named are Failed, or what status says."""
  for item in stand.reads[ENVIRONMENTS][1]["items"]:
    if item["metadata"]["name"] in names:
      item["status"].update(status or {"phase": "Failed"})
  return stand


def tabs_at(page):
  return page.locator("#projects .nk-itab-list [role=tab]").evaluate_all("(all) => all.map((each) => { const { x, y, width, height } = each.getBoundingClientRect(); return [x, y, width, height]; })")


@pytest.mark.parametrize("size", [DESK, TABLET])
def test_a_failed_environment_marks_its_tab_on_every_tab_until_it_recovers(still_page, size):
  opened, expect = still_page
  stand = org.org_stand()
  before = [dict(item["status"]) for item in stand.reads[ENVIRONMENTS][1]["items"]]
  page = projects.opened_on(opened, stand, size, route=f"#/projects/projects/{PAY}")
  expect(tab(page, "environments")).to_be_visible()
  expect(page.locator(MARK)).to_have_count(0)
  failing(stand, "shared-qa")
  deletes.refresh(page, stand)
  expect(page.locator(MARK)).to_have_count(1)
  for name in ("teams", "subprojects", "environments", "overview"):
    tab(page, name).click()
    chosen(page, expect, name)
    expect(page.locator(MARK)).to_have_count(1)
    expect(tab(page, "environments").locator(".nk-itab-alert")).to_be_in_viewport(ratio=1)
    expect(tab(page, "environments")).to_have_accessible_name(re.compile("1 Environment failed"))
  tab(page, "teams").click()
  chosen(page, expect, "teams")
  tab(page, "teams").focus()
  for item, status in zip(stand.reads[ENVIRONMENTS][1]["items"], before):
    item["status"] = status
  page.evaluate("""() => document.querySelectorAll('[data-act="refresh"]').forEach((each) => each.click())""")
  expect(page.locator(MARK)).to_have_count(0)
  expect(tab(page, "teams")).to_be_focused()


def test_the_mark_says_how_many_failed_in_the_person_s_language_and_the_overview_says_the_same(still_page):
  opened, expect = still_page
  stand = org.org_stand()
  names = [item["metadata"]["name"] for item in stand.reads[ENVIRONMENTS][1]["items"]]
  failing(stand, *names)
  page = projects.opened_on(opened, stand, DESK, route=f"#/projects/projects/{PAY}")
  said = panel(page, "overview").locator(".nk-itab-notice b")
  expect(said).to_have_text("2 Environments failed.")
  expect(page.locator(MARK)).to_have_text("2 Environments failed")
  page.locator('[data-language="pt-BR"]').first.dispatch_event("click")
  expect(said).to_have_text("2 Environments falharam.")
  expect(page.locator(MARK)).to_have_text("2 Environments falharam")
  failing(stand, *names, phase="Ready")
  failing(stand, "shared-qa")
  deletes.refresh(page, stand)
  expect(page.locator(MARK)).to_have_text("1 Environment falhou")


@pytest.mark.parametrize("case", ["expired", "refused"])
def test_an_expired_environment_or_a_refused_read_is_no_mark(still_page, case):
  opened, expect = still_page
  stand = failing(org.org_stand(), "shared-qa")
  page = projects.opened_on(opened, stand, DESK, route=f"#/projects/projects/{PAY}?tab=teams")
  expect(page.locator(MARK)).to_have_count(1)
  if case == "expired":
    failing(stand, "shared-qa", expiresAt="2020-01-01T00:00:00Z")
  else:
    stand.reads[ENVIRONMENTS] = (403, {"error": {"code": "Forbidden", "message": "no", "details": {}}})
  deletes.refresh(page, stand)
  expect(page.locator(MARK)).to_have_count(0)
  expect(tab(page, "environments")).not_to_have_accessible_name(re.compile("failed"))


def test_a_read_that_fails_after_a_good_one_keeps_the_mark_as_the_overview_does(still_page):
  opened, expect = still_page
  stand = failing(org.org_stand(), "shared-qa")
  page = projects.opened_on(opened, stand, DESK, route=f"#/projects/projects/{PAY}?tab=teams")
  expect(page.locator(MARK)).to_have_count(1)
  stand.reads[ENVIRONMENTS] = (503, {"error": {"code": "Unavailable", "message": "no", "details": {}}})
  deletes.refresh(page, stand)
  expect(page.locator(MARK)).to_have_text("1 Environment failed")
  tab(page, "overview").click()
  expect(panel(page, "overview").locator(".nk-itab-notice b")).to_have_text("1 Environment failed.")


def test_the_mark_is_the_opened_project_s_alone(still_page):
  opened, expect = still_page
  page = projects.opened_on(opened, failing(org.org_stand(), "shared-qa"), DESK, route=f"#/projects/projects/{PAY}?tab=teams")
  for project, name, marks in ((PAY, "payments", 1), (API, "payments-api", 0), (PAY, "payments", 1)):
    page.evaluate("(hash) => { window.location.hash = hash; }", f"#/projects/projects/{project}?tab=teams")
    titled(page, expect, name)
    expect(page.locator(MARK)).to_have_count(marks)


@pytest.mark.parametrize("way", ["arrow", "browser"])
def test_back_from_an_item_on_a_phone_gives_the_focus_to_its_name(still_page, way):
  opened, expect = still_page
  page = projects.opened_on(opened, org.org_stand(), PHONE)
  row = page.locator(f'#projects-rows [data-id="{PAY}"]')
  row.focus()
  page.keyboard.press("Enter")
  expect(page.locator("#projects-split")).to_have_attribute("data-pane", "item")
  if way == "arrow":
    page.locator("#app-back").focus()
    page.keyboard.press("Enter")
  else:
    page.go_back()
  expect(page.locator("#projects-split")).to_have_attribute("data-pane", "list")
  expect(row).to_be_focused()
  expect(row).to_be_in_viewport(ratio=1)


def test_back_on_a_phone_leaves_the_focus_on_a_control_the_person_moved_to(still_page):
  opened, expect = still_page
  page = projects.opened_on(opened, org.org_stand(), PHONE)
  page.locator(f'#projects-rows [data-id="{PAY}"]').click()
  expect(page.locator("#projects-split")).to_have_attribute("data-pane", "item")
  moved = page.locator("#jump-open:visible, #avatar:visible").first
  moved.focus()
  page.go_back()
  expect(page.locator("#projects-split")).to_have_attribute("data-pane", "list")
  expect(moved).to_be_focused()


def test_a_project_is_ticked_only_by_who_may_delete_that_one(still_page):
  opened, expect = still_page
  page = projects.opened_on(opened, deletes.delete_stand(may=(API,)), DESK)
  deletes.known(page, expect)
  # At payments-api and what is under it: the right is the object's, never the kind's.
  projects.attributes_are(expect, page.locator(f'{TABLE} [data-act="tick"]'), "data-id", [API, HOOKS])
  link(page, API).click()
  more = page.locator(projects.HEAD).get_by_role("button", name="More actions")
  more.click()
  expect(page.get_by_role("menuitem", name="Delete")).to_be_visible()
  page.keyboard.press("Escape")
  page.locator("#app-back").click()
  link(page, LEDGER).click()
  titled(page, expect, "ledger")
  more.click()
  expect(page.get_by_role("menuitem", name="Show YAML")).to_be_visible()
  expect(page.get_by_role("menuitem", name="Delete")).to_have_count(0)


def test_who_may_delete_none_gets_no_checkbox_and_a_strip_of_commands_alone(still_page):
  opened, expect = still_page
  page = projects.opened_on(opened, deletes.delete_stand(may=()), DESK)
  deletes.known(page, expect)
  expect(page.locator(f'{TABLE} [data-act="tick"], {TABLE} [data-act="tick-page"]')).to_have_count(0)
  expect(page.locator(f"{STRIP} button:visible")).to_have_text(["New Project"])
  projects.rows_are(expect, page, TREE)


def test_the_item_s_delete_comes_back_to_the_table_without_it(still_page):
  opened, expect = still_page
  stand = deletes.delete_stand()
  page = projects.opened_on(opened, stand, DESK)
  link(page, LEDGER).click()
  projects.from_more(page, "Delete")
  dialog = deletes.dialog_in(page, expect, "ready")
  expect(dialog).to_contain_text("Its team ledger goes too, with 3 members.")
  deletes.confirm(page, "ledger")
  at(page, expect, stand, "#/projects")
  projects.rows_are(expect, page, [CHECKOUT, PAY, API, HOOKS])
  expect(link(page, API)).to_be_focused()


def test_one_ticked_is_deleted_by_its_name(still_page):
  opened, expect = still_page
  page = projects.opened_on(opened, deletes.delete_stand(), DESK)
  box(page, HOOKS).check()
  page.locator(f"{STRIP} [data-act=ticked-delete]").click()
  deletes.dialog_in(page, expect, "ready")
  deletes.confirm(page, "webhooks")
  projects.rows_are(expect, page, [CHECKOUT, PAY, LEDGER, API])
  expect(page.locator(STRIP)).to_contain_text("4 Projects")


def test_several_are_deleted_each_with_what_goes_with_it_and_one_that_holds_something_stays(still_page):
  opened, expect = still_page
  stand = deletes.delete_stand()
  page = projects.opened_on(opened, stand, DESK)
  for project in (LEDGER, HOOKS, CHECKOUT):
    box(page, project).check()
  expect(page.locator(STRIP)).to_contain_text("3 selected")
  page.locator(f"{STRIP} [data-act=ticked-delete]").click()
  dialog = page.locator(".nk-several")
  expect(dialog.locator(".nk-dialog-title")).to_have_text("Delete 2 of 3 Projects?")
  expect(dialog.locator(".project-delete-name")).to_have_text(["webhooks", "ledger", "checkout"])
  lines = dialog.locator(".project-delete-line")
  expect(lines.nth(0)).to_have_text("Its team webhooks goes too, with 1 member.")
  expect(lines.nth(1)).to_have_text("Its team ledger goes too, with 3 members.")
  expect(lines.nth(2)).to_have_text(re.compile("^It stays: it still holds .*checkout-dev"))
  assert deletes.deletes(stand, dry=False) == []
  shot(page, "several-confirm")
  dialog.locator('[data-act="ok"]').click()
  expect(dialog.locator(".nk-dialog-title")).to_have_text("2 of 3 Projects deleted")
  expect(lines.nth(2)).to_have_text(re.compile("^It stays: it still holds "))
  # The one that stays was never sent.
  assert deletes.deletes(stand, dry=False) == [f"{deletes.ROUTE}{HOOKS}", f"{deletes.ROUTE}{LEDGER}"]
  dialog.locator('[data-act="close"]').click()
  projects.rows_are(expect, page, [CHECKOUT, PAY, API])
  expect(box(page, CHECKOUT)).to_be_checked()
  expect(box(page, CHECKOUT)).to_be_focused()
  expect(page.locator(f"{TABLE} .nk-state-chip")).to_have_text(["Not deleted"])


def test_a_project_goes_after_the_ones_ticked_under_it(still_page):
  opened, expect = still_page
  stand = deletes.delete_stand()
  stand.reads["/v1/environment/environments"] = (200, {"items": []})
  page = projects.opened_on(opened, stand, DESK)
  for project in (API, HOOKS):
    box(page, project).check()
  page.locator(f"{STRIP} [data-act=ticked-delete]").click()
  dialog = page.locator(".nk-several")
  expect(dialog.locator(".project-delete-line").nth(1)).to_have_text("Goes after webhooks, with its own team if it has one.")
  dialog.locator('[data-act="ok"]').click()
  expect(page.locator(".nk-outcome-said")).to_have_text("Projects webhooks, payments-api deleted")
  projects.rows_are(expect, page, [CHECKOUT, PAY, LEDGER])


def test_when_none_of_the_ticked_can_go_the_dialog_only_says_why(still_page):
  opened, expect = still_page
  stand = deletes.delete_stand()
  page = projects.opened_on(opened, stand, DESK)
  for project in (PAY, CHECKOUT):
    box(page, project).check()
  page.locator(f"{STRIP} [data-act=ticked-delete]").click()
  dialog = page.locator(".nk-several")
  expect(dialog.locator(".nk-dialog-title")).to_have_text("None of them can be deleted yet")
  expect(dialog.locator("button")).to_have_text(["Close"])
  dialog.locator("button").click()
  expect(dialog).to_have_count(0)
  assert deletes.deletes(stand, dry=False) == []
  expect(box(page, PAY)).to_be_checked()


@pytest.mark.parametrize("status, code, line", [
  (503, "Unavailable", "What it holds could not be read: try again."), (403, "Forbidden", "You may not delete {}."),
])
def test_when_no_dry_run_answers_the_dialog_advises_nothing_about_what_they_hold(still_page, status, code, line):
  opened, expect = still_page
  stand = deletes.delete_stand()
  page = projects.opened_on(opened, stand, DESK)
  page.route("**/v1/tenancy/projects/*dryRun=true", lambda route: route.fulfill(status=status, json={"error": {"code": code, "message": "no"}}))
  for project in (LEDGER, HOOKS):
    box(page, project).check()
  page.locator(f"{STRIP} [data-act=ticked-delete]").click()
  dialog = page.locator(".nk-several")
  expect(dialog.locator(".nk-dialog-title")).to_have_text("None of them can be deleted yet")
  for name in ("ledger", "webhooks"):
    expect(dialog).to_contain_text(line.format(name))
  expect(dialog).to_contain_text("Nothing was deleted.")
  expect(dialog).not_to_contain_text("Delete or move")
  assert deletes.deletes(stand, dry=False) == []


def test_under_840_px_the_projects_are_rows_with_no_table(still_page):
  opened, expect = still_page
  stand = org.org_stand()
  page = projects.opened_on(opened, stand, DESK, route=f"#/projects/projects/{PAY}?tab=teams")
  expect(page.locator(OWN)).to_be_visible()
  page.set_viewport_size({"width": 839, "height": 1100})
  expect(page.locator("#projects .nk-data-table, #projects .nk-data-table-tools")).to_have_count(0)
  # The same tab, its teams in lines.
  chosen(page, expect, "teams")
  projects.attributes_are(expect, panel(page, "teams").locator("a[data-kind]"), "data-id", [org.PAYMENTS, org.ONCALL])
  page.set_viewport_size({"width": DESK[0], "height": DESK[1]})
  expect(page.locator(OWN)).to_be_visible()
  chosen(page, expect, "teams")


def test_a_window_that_grows_onto_the_table_keeps_the_focus_on_the_screen(still_page):
  """A name with the focus in a phone's lines is another node in the table: the focus goes to it, never to the page's body."""
  opened, expect = still_page
  page = projects.opened_on(opened, org.org_stand(), PHONE, route=f"#/projects/projects/{PAY}?tab=subprojects")
  panel(page, "subprojects").locator(f'a[data-id="{API}"]').focus()
  page.set_viewport_size({"width": DESK[0], "height": DESK[1]})
  expect(own(page, API)).to_be_focused()


def test_a_project_s_screen_speaks_portuguese(still_page):
  opened, expect = still_page
  page = projects.opened_on(opened, deletes.delete_stand(), DESK, route=f"#/projects/projects/{API}?tab=details")
  page.locator('[data-language="pt-BR"]').first.dispatch_event("click")
  expect(tab(page, "overview")).to_have_text("Visão geral")
  expect(panel(page, "details").locator("dt")).to_have_text(["Dentro de", "Ativo", "Caminho"])
  page.locator(projects.HEAD).get_by_role("button", name="Mais ações").click()
  expect(page.get_by_role("menuitem")).to_have_text(["Tornar ativo", "Mostrar o YAML", "Apagar"])


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_pictures_of_the_table_and_of_a_project_s_screen(still_page, scheme):
  """The baselines of a Project's own screen on a desktop, and, with NEREUS_SHOTS, one picture of each step for who reviews."""
  opened, expect = still_page
  stand = deletes.delete_stand()
  stand.can[("create", "projects", ORG)] = (200, {"allowed": True})
  page = projects.opened_on(opened, stand, DESK, scheme=scheme)
  deletes.known(page, expect)
  expect(page.locator("#projects-list .nk-data-table-tools [data-role]")).to_have_count(1)
  shot(page, "list", scheme)
  box(page, LEDGER).check()
  box(page, HOOKS).check()
  shot(page, "list-two-ticked", scheme)
  page.locator(f"{STRIP} [data-act=ticked-delete]").click()
  expect(page.locator(".nk-several .project-delete-line")).to_have_count(2)
  shot(page, "delete-several", scheme)
  page.locator(".nk-several .cancel").click()
  link(page, API).click()
  expect(panel(page, "overview").get_by_role("button")).to_have_count(4)
  # The mouse stays where the name was, now a line of Overview.
  page.mouse.move(0, 0)
  projects.still(page)
  shot(page, "nested-overview", scheme)
  baseline.matches(page, projects.name("overview", DESK, scheme))
  tab(page, "environments").click()
  expect(own(page, "api-dev")).to_be_visible()
  projects.still(page)
  shot(page, "nested-environments", scheme)
  baseline.matches(page, projects.name("environments", DESK, scheme))
  if os.environ.get("NEREUS_SHOTS"):
    # The phone's rows, whose baseline test_projects_browser.py keeps.
    shot(projects.opened_on(opened, org.org_stand(), PHONE, scheme=scheme), "list", scheme)
