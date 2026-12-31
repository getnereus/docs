"""New Project and New sub-project on the Projects screen (#3434, spec 0017; the mockup v2's FAB) in the real portal, on the
Organizations' stand-in API (test_organizations_browser.py): the entries of the one FAB (#3509): New Project alone acts at
once, and with a Project chosen, or on an opened Project's Sub-projects tab, the dial holds what goes into it first; the
sheet with its command; the body `nereus proj create` sends (POST /v1/tenancy/projects, the parent an Organization or a
Project); the new one chosen in the list once it is read again; no entry without can-i's yes for that parent; a refusal
said in the sheet, which stays. On a desktop (#4695) each entry is a button over the table it adds to: New Project over the Projects, New
sub-project over an opened Project's own. Phone and desktop, English and pt-BR. Skips when there is no browser."""
import importlib.machinery
import importlib.util
import os
import pathlib

import pytest

import column_filter

HERE = pathlib.Path(__file__).resolve().parent


def load(name, path):
  loader = importlib.machinery.SourceFileLoader(name, str(path))
  module = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
  loader.exec_module(module)
  return module


projects = load("projects_browser", HERE / "test_projects_browser.py")
org = projects.org
still_page = projects.still_page
PHONE, DESK = projects.PHONE, projects.DESK
ORG, PAY, CHECKOUT, API, HOOKS, LEDGER = org.ORG, org.PAY, org.CHECKOUT, org.API, org.HOOKS, org.LEDGER
# The id the stand-in API gives the Project it makes.
MADE = "prj-5c5c5c5c5c"
WRITE = "/v1/tenancy/projects"
YES, NO = (200, {"allowed": True}), (200, {"allowed": False})
# Where to keep pictures of the dial and the sheet, for a person to look at; none by default.
SHOTS = os.environ.get("NEREUS_SHOTS")


def shot(page, name):
  if SHOTS:
    page.screenshot(path=f"{SHOTS}/{name}-{page.viewport_size['width']}.png", animations="disabled")


def stand_with(*parents, organization=True):
  """The tree, with can-i create projects allowed at the Organization (organization) and at each Project of parents."""
  stand = org.org_stand()
  stand.can[("projects", ORG)] = YES if organization else NO
  for parent in parents:
    stand.can[("projects", parent)] = YES
  return stand


def shown(opened, expect, stand, size, route="#/projects", lang="en"):
  page = projects.opened_on(opened, stand, size, route)
  if lang == "pt-BR":
    page.locator('[data-language="pt-BR"]').first.dispatch_event("click")
  # Every can-i asked has answered: an absent entry is a no, never an answer still pending.
  expect(page.locator("#projects")).to_have_attribute("data-rights", "known")
  return page


def entries(page):
  return page.locator("#shell-fab-items .nk-fab-menu-item")


def over(page):
  """The buttons over the table (#4695)."""
  return page.locator("#projects-list .nk-data-table-tools [data-role]")


def pick(page, expect, wanted, label):
  """Opens the dial, which holds wanted in that order, and picks label; on a desktop label's button, the one over the table."""
  if page.viewport_size["width"] >= 840:
    expect(over(page)).to_have_text([label])
    over(page).click()
    return
  page.locator("#shell-fab").click()
  expect(entries(page)).to_have_text(wanted)
  shot(page, "dial")
  entries(page).filter(has_text=label).click()


def rows_of(page):
  return page.locator("#projects-rows [data-kind=project]")


@pytest.mark.parametrize("lang", ["en", "pt-BR"])
@pytest.mark.parametrize("size", [PHONE, DESK])
def test_new_project_from_the_list_creates_it_in_the_organization_and_chooses_it(still_page, size, lang):
  opened, expect = still_page
  stand = stand_with(PAY, CHECKOUT)
  page = shown(opened, expect, stand, size, lang=lang)
  en = lang == "en"
  label = "New Project" if en else "Novo Projeto"
  if size == PHONE:
    # Nothing chosen beside the list: New Project alone, which acts at the first tap.
    expect(page.locator("#shell-fab")).to_have_attribute("aria-label", label)
    page.locator("#shell-fab").click()
  else:
    pick(page, expect, [label], label)
  sheet = page.locator(".nk-sheet")
  expect(sheet.locator(".nk-sheet-title")).to_have_text("New Project in example" if en else "Novo Projeto em example")
  expect(sheet.locator(".nk-field-label").first).to_contain_text("Project name" if en else "Nome do Projeto")
  sheet.locator('input[name="name"]').fill("refunds")
  shot(page, f"new-project-{lang}")
  sheet.locator('[data-act="cli"]').click()
  expect(page.locator(".nk-cli .nk-term")).to_contain_text(f"nereus proj create refunds \\\n    --parent organization/{ORG}")
  page.keyboard.press("Escape")
  expect(page.locator(".nk-cli")).to_have_count(0)
  expect(sheet.locator('[data-act="ok"]')).to_have_text("Create" if en else "Criar")
  sheet.locator('[data-act="ok"]').click()
  expect(sheet).to_have_count(0)
  expect(page).to_have_url(f"{stand.url}/#/projects/projects/{MADE}")
  expect(page.locator("#projects-name" if size == PHONE else "#app-title")).to_have_text("refunds")
  expect(page.locator(".nk-outcome-said")).to_have_text("Project refunds created" if en else "Projeto refunds criado")
  assert stand.sent("POST", WRITE) == [{"name": "refunds", "spec": {"parent": {"kind": "Organization", "id": ORG}}}]
  page.locator("#app-back").click()
  if size == DESK:
    expect(page.locator(f'#projects-rows a[data-id="{MADE}"]')).to_have_text("refunds")
    return
  expect(page.locator(f'#projects-rows [data-id="{MADE}"]')).to_be_visible()
  expect(page.locator(f'#projects-rows [data-node="{MADE}"]')).to_have_attribute("data-depth", "0")


@pytest.mark.parametrize("lang", ["en", "pt-BR"])
@pytest.mark.parametrize("size", [PHONE, DESK])
def test_new_sub_project_on_an_opened_project_creates_it_under_it_and_lists_it(still_page, size, lang):
  opened, expect = still_page
  stand = stand_with(PAY)
  page = shown(opened, expect, stand, size, route=f"#/projects/open/{PAY}/sub-projects", lang=lang)
  en = lang == "en"
  expect(page.locator('#reef-tabs [data-own="sub-projects"] .tab-count')).to_have_text("2")
  mine = ["New sub-project", "New Project"] if en else ["Novo subprojeto", "Novo Projeto"]
  pick(page, expect, mine, mine[0])
  sheet = page.locator(".nk-sheet")
  expect(sheet.locator(".nk-sheet-title")).to_have_text("New sub-project in payments" if en else "Novo subprojeto em payments")
  sheet.locator('input[name="name"]').fill("refunds")
  shot(page, f"new-sub-project-{lang}")
  sheet.locator('[data-act="cli"]').click()
  # The parent by its id: a path of NAMEs starts at the Organization, and a NAME alone may be ambiguous.
  expect(page.locator(".nk-cli .nk-term")).to_contain_text(f"nereus proj create refunds \\\n    --parent project/{PAY}")
  page.keyboard.press("Escape")
  expect(page.locator(".nk-cli")).to_have_count(0)
  sheet.locator('[data-act="ok"]').click()
  expect(sheet).to_have_count(0)
  expect(page).to_have_url(f"{stand.url}/#/projects/open/{PAY}/sub-projects/{MADE}")
  if size == PHONE:
    expect(page.locator("#projects-name")).to_have_text("refunds")
  expect(page.locator(".nk-outcome-said")).to_have_text("Sub-project refunds created" if en else "Subprojeto refunds criado")
  assert stand.sent("POST", WRITE) == [{"name": "refunds", "spec": {"parent": {"kind": "Project", "id": PAY}}}]
  if size == PHONE:
    page.locator("#app-back").click()
  expect(page.locator(f'#projects-rows {"" if size == PHONE else "a"}[data-id="{MADE}"]')).to_be_visible()
  expect(page.locator('#reef-tabs [data-own="sub-projects"] .tab-count')).to_have_text("3")


def test_new_sub_project_of_the_project_chosen_on_the_tree_shows_under_it(still_page):
  """Its parent folded and a filter typed: the new one still shows, chosen."""
  opened, expect = still_page
  stand = stand_with(API)
  page = shown(opened, expect, stand, PHONE)
  page.locator("#projects-fold-all").click()
  expect(rows_of(page)).to_have_count(2)
  page.locator("#projects-filter").fill("payments-api")
  page.locator(f'#projects-rows [data-id="{API}"]').click()
  expect(page.locator("#projects-name")).to_have_text("payments-api")
  expect(page.locator("#projects")).to_have_attribute("data-rights", "known")
  pick(page, expect, ["New environment", "New sub-project", "New Project"], "New sub-project")
  sheet = page.locator(".nk-sheet")
  expect(sheet.locator(".nk-sheet-title")).to_have_text("New sub-project in payments-api")
  sheet.locator('input[name="name"]').fill("refunds")
  sheet.locator('[data-act="ok"]').click()
  expect(page.locator("#projects-name")).to_have_text("refunds")
  expect(page.locator("#projects-item-line")).to_have_text("Project of example · in payments › payments-api")
  page.locator("#app-back").click()
  expect(page.locator(f'#projects-rows [data-id="{MADE}"]')).to_be_visible()
  expect(page.locator(f'#projects-rows [data-node="{MADE}"]')).to_have_attribute("data-depth", "2")
  assert stand.sent("POST", WRITE) == [{"name": "refunds", "spec": {"parent": {"kind": "Project", "id": API}}}]


def test_a_new_sub_project_shows_in_a_table_that_was_filtered(still_page):
  """The column's filter would hide it (#4767): the table shows every one again, and the strip says so."""
  opened, expect = still_page
  page = shown(opened, expect, stand_with(PAY), DESK, route=f"#/projects/open/{PAY}/sub-projects")
  table = page.locator("#projects-rows .nk-data-table")
  column_filter.typed(table, "Name", "ledger")
  expect(rows_of(page)).to_have_count(1)
  over(page).click()
  sheet = page.locator(".nk-sheet")
  sheet.locator('input[name="name"]').fill("refunds")
  sheet.locator('[data-act="ok"]').click()
  expect(page.locator(f'#projects-rows [data-id="{MADE}"]')).to_be_visible()
  expect(rows_of(page)).to_have_count(3)
  column_filter.kept(table, expect, "Name", None)


def test_new_project_with_an_active_project_leaves_the_list_and_says_where_it_is(still_page):
  """The tree holds what is under the active Project alone: a Project of the Organization is not in it."""
  opened, expect = still_page
  stand = stand_with(PAY)
  page = shown(opened, expect, stand, PHONE, route=f"#/projects/projects/{PAY}")
  page.locator("#projects-one .nk-item-bar .nk-item-more").click()
  page.locator('.nk-menu [role="menuitem"]', has_text="Make active").click()
  expect(rows_of(page)).to_have_count(4)
  pick(page, expect, ["New environment", "New sub-project", "New Project"], "New Project")
  sheet = page.locator(".nk-sheet")
  sheet.locator('input[name="name"]').fill("refunds")
  sheet.locator('[data-act="ok"]').click()
  expect(sheet).to_have_count(0)
  expect(page.locator(".nk-outcome-said")).to_have_text("Project refunds created")
  expect(page).to_have_url(f"{stand.url}/#/projects/projects/{PAY}")
  expect(rows_of(page)).to_have_count(4)


@pytest.mark.parametrize("size", [PHONE, DESK])
def test_without_the_right_there_is_no_entry(still_page, size):
  opened, expect = still_page
  stand = stand_with(organization=False)
  page = shown(opened, expect, stand, size, route=f"#/projects/open/{PAY}/sub-projects")
  expect(page.locator("#shell-fab-zone")).to_be_hidden()
  if size == DESK:
    expect(page.locator("#projects-rows .nk-data-table")).to_be_visible()
    expect(over(page)).to_have_count(0)
  # Asked as the CLI asks it, at the opened Project and at the Organization.
  asked = stand.sent("POST", "/v1/authorization/can-i")
  assert {"verb": "create", "reef": "tenancy", "kinds": "projects", "owner": {"kind": "project", "id": PAY}} in asked
  assert {"verb": "create", "reef": "tenancy", "kinds": "projects", "owner": {"kind": "organization", "id": ORG}} in asked


def test_a_can_i_that_fails_is_a_no(still_page):
  opened, expect = still_page
  stand = stand_with()
  stand.can[("projects", ORG)] = stand.can[("projects", PAY)] = (500, {"error": {"code": "Internal", "message": "not now"}})
  page = shown(opened, expect, stand, PHONE, route=f"#/projects/open/{PAY}/sub-projects")
  expect(page.locator("#shell-fab-zone")).to_be_hidden()


@pytest.mark.parametrize("parent, wanted", [(True, ["New environment", "New sub-project"]), (False, ["New environment", "New Project"])])
def test_each_entry_follows_the_right_at_its_own_parent(still_page, parent, wanted):
  opened, expect = still_page
  stand = stand_with(*([PAY] if parent else []), organization=not parent)
  page = shown(opened, expect, stand, PHONE, route=f"#/projects/projects/{PAY}")
  page.locator("#shell-fab").click()
  expect(entries(page)).to_have_text(wanted)


@pytest.mark.parametrize("size", [PHONE, DESK])
def test_a_refused_create_keeps_the_sheet_and_says_why(still_page, size):
  opened, expect = still_page
  stand = stand_with(PAY)
  page = shown(opened, expect, stand, size, route=f"#/projects/open/{PAY}/sub-projects")
  pick(page, expect, ["New sub-project", "New Project"], "New sub-project")
  sheet = page.locator(".nk-sheet")
  name, create, error = sheet.locator('input[name="name"]'), sheet.locator('[data-act="ok"]'), sheet.locator(".nk-field-error")
  create.click()
  expect(error).to_have_text("Project name is required.")
  name.fill("Bad Name; rm x")
  create.click()
  expect(error).to_contain_text("lowercase letters")
  # What is typed is one word of the command, whatever it holds.
  sheet.locator('[data-act="cli"]').click()
  expect(page.locator(".nk-cli .nk-term")).to_contain_text("nereus proj create 'Bad Name; rm x'")
  page.keyboard.press("Escape")
  assert stand.sent("POST", WRITE) == []
  # Taken: said under the name.
  stand.answers[("POST", WRITE)] = (409, {"error": {"code": "AlreadyExists", "message": "tenancy/projects/ledger already exists (id prj-1)"}})
  name.fill("ledger")
  create.click()
  expect(error).to_have_text("tenancy/projects/ledger already exists (id prj-1)")
  # Any other refusal: the red that fills the sheet (#4471).
  stand.answers[("POST", WRITE)] = (403, {"error": {"code": "Forbidden", "message": "you may not create projects here"}})
  name.fill("refunds")
  create.click()
  red = sheet.locator('.nk-outcome[data-kind="failed"]')
  expect(red).to_have_accessible_name("Sub-project refunds was not created")
  expect(red.locator("p")).to_have_text(["you may not create projects here", "What you typed is still in the form. Ask an administrator."])
  shot(page, "refused")
  red.locator('[data-act="form"]').click()
  expect(red).to_have_count(0)
  # Allowed again: the same sheet creates it, its button busy while the write runs, one write for two presses.
  del stand.answers[("POST", WRITE)]
  before = len(stand.sent("POST", WRITE))
  gate = stand.hold("POST", WRITE)
  create.click()
  expect(create).to_have_attribute("aria-busy", "true")
  expect(create).to_be_disabled()
  expect(sheet.locator('[role="alert"]')).to_be_hidden()
  create.dispatch_event("click")
  gate.set()
  expect(sheet).to_have_count(0)
  expect(page.locator("#projects-name" if size == PHONE else f'#projects-rows a[data-id="{MADE}"]')).to_have_text("refunds")
  assert len(stand.sent("POST", WRITE)) == before + 1


def test_a_create_whose_answer_is_lost_says_so_and_the_list_shows_what_was_made(still_page):
  opened, expect = still_page
  stand = stand_with(PAY)
  stand.dropped.add(("POST", WRITE))
  page = shown(opened, expect, stand, PHONE)
  page.locator("#shell-fab").click()
  sheet = page.locator(".nk-sheet")
  sheet.locator('input[name="name"]').fill("refunds")
  sheet.locator('[data-act="ok"]').click()
  red = sheet.locator('.nk-outcome[data-kind="failed"]')
  expect(red).to_have_accessible_name("Project refunds may not have been created")
  expect(red).to_contain_text("The connection dropped before the API answered.")
  red.locator('[data-act="form"]').click()
  expect(page.locator(".nk-outcome-said")).to_have_text("Project refunds created")
  page.locator("#app-back").click()
  expect(page.locator(f'#projects-rows [data-id="{MADE}"]')).to_be_visible()


# What a person, or the browser for them, does to leave a sheet: a press beside it, Android's back (the dialog's cancel) and
# the close the browser makes on its own when a second back skips the cancel.
LEAVES = {
  "scrim": lambda page: page.mouse.click(200, 400),
  "escape": lambda page: page.keyboard.press("Escape"),
  "cancel": lambda page: page.evaluate("() => { document.querySelector('.nk-sheet').dispatchEvent(new Event('cancel', { cancelable: true })); }"),
  "closed": lambda page: page.evaluate("() => { document.querySelector('.nk-sheet').close(); }"),
}


@pytest.mark.parametrize("leave", list(LEAVES))
def test_a_sheet_whose_create_runs_stays_until_it_answers(still_page, leave):
  opened, expect = still_page
  stand = stand_with(PAY)
  page = shown(opened, expect, stand, DESK, route=f"#/projects/open/{PAY}/sub-projects")
  pick(page, expect, ["New environment", "New sub-project", "New Project"], "New sub-project")
  sheet = page.locator(".nk-sheet")
  sheet.locator('input[name="name"]').fill("refunds")
  gate = stand.hold("POST", WRITE)
  sheet.locator('[data-act="ok"]').click()
  expect(sheet).to_have_attribute("data-holding", "")
  LEAVES[leave](page)
  # Time for a sheet that lets go to be gone; one that holds is still there, open.
  page.wait_for_timeout(300)
  expect(sheet).to_be_visible()
  gate.set()
  expect(sheet).to_have_count(0)
  expect(page.locator(".nk-outcome-said")).to_have_text("Sub-project refunds created")
  expect(page.locator(f'#projects-rows a[data-id="{MADE}"]')).to_have_text("refunds")
  assert len(stand.sent("POST", WRITE)) == 1


@pytest.mark.parametrize("leave", list(LEAVES))
def test_a_sheet_with_nothing_running_closes_and_creates_nothing(still_page, leave):
  opened, expect = still_page
  stand = stand_with(PAY)
  page = shown(opened, expect, stand, DESK)
  pick(page, expect, ["New environment", "New Project"], "New Project")
  sheet = page.locator(".nk-sheet")
  expect(sheet).to_be_visible()
  LEAVES[leave](page)
  expect(sheet).to_have_count(0)
  assert stand.sent("POST", WRITE) == []


def test_new_project_from_an_opened_project_stays_there_and_says_where_it_is(still_page):
  opened, expect = still_page
  stand = stand_with(PAY)
  route = f"#/projects/open/{PAY}/sub-projects"
  page = shown(opened, expect, stand, PHONE, route=route)
  page.locator("#shell-fab").click()
  entries(page).filter(has_text="New Project").click()
  sheet = page.locator(".nk-sheet")
  sheet.locator('input[name="name"]').fill("refunds")
  sheet.locator('[data-act="ok"]').click()
  expect(page.locator(".nk-outcome-said")).to_have_text("Project refunds created")
  expect(page).to_have_url(f"{stand.url}/{route}")
  expect(page.locator("#app-title")).to_have_text("payments")
  assert stand.sent("POST", WRITE) == [{"name": "refunds", "spec": {"parent": {"kind": "Organization", "id": ORG}}}]


def test_a_gateway_s_error_after_the_write_landed_reads_the_list_again(still_page):
  opened, expect = still_page
  stand = stand_with()
  wrote = stand.wrote

  def cut(method, path, body):
    answer = wrote(method, path, body)
    return (502, {"error": {"code": "BadGateway", "message": "the gateway gave up"}}) if (method, path) == ("POST", WRITE) else answer

  stand.wrote = cut
  page = shown(opened, expect, stand, PHONE)
  page.locator("#shell-fab").click()
  sheet = page.locator(".nk-sheet")
  sheet.locator('input[name="name"]').fill("refunds")
  sheet.locator('[data-act="ok"]').click()
  red = sheet.locator('.nk-outcome[data-kind="failed"]')
  expect(red).to_have_accessible_name("Project refunds may not have been created")
  red.locator('[data-act="again"]').click()
  expect(page.locator(".nk-outcome-said")).to_have_text("Project refunds created")
  assert len(stand.sent("POST", WRITE)) == 1
  page.locator("#app-back").click()
  expect(page.locator(f'#projects-rows [data-id="{MADE}"]')).to_be_visible()


def test_the_address_changing_under_the_sheet_never_moves_the_parent(still_page):
  opened, expect = still_page
  stand = stand_with(PAY, CHECKOUT)
  page = shown(opened, expect, stand, DESK, route=f"#/projects/open/{PAY}/sub-projects")
  pick(page, expect, ["New environment", "New sub-project", "New Project"], "New sub-project")
  sheet = page.locator(".nk-sheet")
  sheet.locator('input[name="name"]').fill("refunds")
  other = f"#/projects/open/{CHECKOUT}/sub-projects"
  page.evaluate("(hash) => { window.location.hash = hash; }", other)
  expect(page.locator("#app-title")).to_have_text("checkout")
  expect(sheet.locator(".nk-sheet-title")).to_have_text("New sub-project in payments")
  sheet.locator('[data-act="ok"]').click()
  expect(page.locator(".nk-outcome-said")).to_have_text("Sub-project refunds created")
  assert stand.sent("POST", WRITE) == [{"name": "refunds", "spec": {"parent": {"kind": "Project", "id": PAY}}}]
  expect(page).to_have_url(f"{stand.url}/{other}")
