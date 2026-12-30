"""A Project's Edit (#3723) in the real portal (node-edit.js, projects.js, organizations.js) on the Organizations' stand-in
API, which renames and applies as api/tenancy_routes.py does: Edit on the row, its swipe on a phone and the item, only for
who may; the sheet of the name, the locked parent and the repository; the rename sent first, and what a person sees when
one of the two writes is refused, late or overtaken by another person's. At 390 x 844, 412 x 640 (the owner's short phone)
and a desktop. Skips when there is no browser. NEREUS_SHOTS=<folder> keeps a picture of each sheet."""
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


projects = load("projects_browser_edit", HERE / "test_projects_browser.py")
org = projects.org
still_page = projects.still_page
PHONE, SHORT, DESK = org.PHONE, (412, 640), org.DESK
SIZES = [PHONE, SHORT, DESK]
ORG, PAY, CHECKOUT, API, HOOKS, LEDGER = org.ORG, org.PAY, org.CHECKOUT, org.API, org.HOOKS, org.LEDGER
ROUTE = "/v1/tenancy/projects/"
OLD, NEW = "https://git.example.com/example/ledger", "https://git.example.com/example/books"
SHEET = ".nk-sheet"


def edit_stand(may=(ORG,), me=org.ME):
  """org_stand where can-i apply says yes at the nodes of may, and ledger has a repository."""
  stand = org.org_stand(me=me)
  for node in may:
    stand.can[("apply", "projects", node)] = (200, {"allowed": True})
  stand.project(LEDGER)["spec"]["repository"] = OLD
  return stand


def writes(stand):
  return [(method, at, body) for method, at, body in stand.requests if method in ("PUT", "PATCH")]


def known(page, expect, section="projects", mark="data-can-edit"):
  expect(page.locator(f"#{section}")).to_have_attribute(mark, "known")


def tabled(page, screen):
  """Whether the screen is a table whose item is a screen of its own (#4695)."""
  return screen == "projects" and page.viewport_size["width"] >= 840


def name_in_list(page, project, screen="projects"):
  """The Project's name in the list, its row's or its line's in the table, shown or behind the Project's own screen."""
  return page.locator(f'#{screen}-rows :is([data-id="{project}"] .nk-pane-row-name, a[data-id="{project}"])')


def item_press(page, screen, role, words):
  """Presses the item's button of a role, from the bar or, when it left the bar, from its More; of a Project's own screen on a
  desktop (#4695), from the shell's row."""
  if tabled(page, screen):
    page.locator(f'#shell-commands [data-act="{role}"]').click()
    return
  button = page.locator(f'#{screen}-one [data-role="{role}"]')
  button.wait_for(state="attached")
  if button.get_attribute("data-away") is None:
    button.click()
  else:
    page.locator(f'#{screen}-one .nk-item-bar .nk-item-more').click()
    page.locator('.nk-menu [role="menuitem"]', has_text=re.compile(words)).click()


def item_edit(page, expect, screen="projects"):
  item_press(page, screen, "edit", "^Edit|^Editar")
  expect(page.locator(SHEET)).to_be_visible()
  return page.locator(SHEET)


def row_edit(page, project, size, screen="projects"):
  """Presses the row's Edit: pointed at on a desktop, by its menu (Shift+F10, as the long press) on a phone."""
  row = page.locator(f'#{screen}-rows [data-kind="project"][data-id="{project}"]')
  if size == DESK:
    row.hover(position={"x": 30, "y": 20})
    page.locator(f'#{screen}-rows .nk-swipe[data-key="{project}"] .nk-swipe-act[data-id="edit"]').click()
  else:
    row.focus()
    page.keyboard.press("Shift+F10")
    page.locator('.nk-menu [role="menuitem"]', has_text="Edit").click()
  return page.locator(SHEET)


def error_of(sheet, field):
  return sheet.locator(f'.nk-field:has(input[name="{field}"]) .nk-field-error')


def help_of(sheet, field):
  return sheet.locator(f'.nk-field:has(input[name="{field}"]) .nk-field-help')


def holds(node, js):
  """Waits until js, given the element of node, says yes: a measure polled, never read once (#2263)."""
  node.page.wait_for_function(js, arg=node.element_handle())


def fits(page, expect, sheet, size):
  """The sheet's buttons in view, nothing past its edges, and on a phone every button 44 px high."""
  for button in sheet.locator(".nk-sheet-actions button").all():
    expect(button).to_be_in_viewport(ratio=1)
  holds(sheet, "(node) => node.scrollWidth <= node.clientWidth + 1")
  if size != DESK:
    for button in sheet.locator("button:visible").all():
      holds(button, "(node) => node.offsetHeight >= 44 && node.offsetWidth >= 44")


def shot(page, name, size):
  folder = os.environ.get("NEREUS_SHOTS")
  if folder:
    page.wait_for_timeout(350)
    page.screenshot(path=str(pathlib.Path(folder) / f"{name}-{size[0]}.png"))


def red_in(expect, sheet, title, why):
  """The red that fills the sheet (#4471): its title, and why nothing, or not all of it, was saved."""
  red = sheet.locator('.nk-outcome[data-kind="failed"]:not([data-growing])')
  expect(red).to_have_accessible_name(title)
  expect(red.locator("p").first).to_have_text(why)
  return red


def back_to_the_form(expect, sheet):
  sheet.locator('.nk-outcome [data-act="form"]').click()
  expect(sheet.locator(".nk-outcome")).to_have_count(0)


def save(sheet):
  sheet.locator('[data-act="ok"]').click()


@pytest.mark.parametrize("size", SIZES)
def test_the_item_s_edit_changes_the_name_and_the_repository_and_every_place_says_the_new_name(still_page, size):
  opened, expect = still_page
  stand = edit_stand()
  page = projects.opened_on(opened, stand, size, route=f"#/projects/projects/{LEDGER}")
  known(page, expect)
  if size == DESK:
    # The bar's context names the active Project.
    page.locator('#shell-commands [data-act="activate"]').click()
    expect(page.locator('#context-crumb .context-part[aria-current="true"]')).to_contain_text("ledger")
  sheet = item_edit(page, expect)
  expect(sheet.locator(".nk-sheet-title")).to_have_text("Edit Project ledger")
  expect(sheet.locator('input[name="name"]')).to_have_value("ledger")
  expect(sheet.locator('input[name="name"]')).to_be_focused()
  expect(sheet.locator('input[name="repository"]')).to_have_value(OLD)
  # Where it is: read, never changed.
  expect(sheet.locator(".team-owner-pick")).to_be_disabled()
  expect(sheet.locator(".team-owner .nk-field-label")).to_have_text("Parent Project")
  expect(sheet.locator(".team-owner-path")).to_have_text("payments")
  fits(page, expect, sheet, size)
  shot(page, "sheet", size)
  sheet.locator('input[name="name"]').fill("books")
  expect(help_of(sheet, "name")).to_have_text("The old name stops working in commands and files.")
  sheet.locator('input[name="repository"]').fill(NEW)
  shot(page, "rename", size)
  save(sheet)
  expect(page.locator(SHEET)).to_have_count(0)
  expect(page.locator(".nk-outcome-said")).to_have_text("Project books saved")
  assert writes(stand) == [
    ("PATCH", f"{ROUTE}{LEDGER}", {"name": "books"}),
    ("PUT", f"{ROUTE}{LEDGER}", {"spec": {"parent": {"kind": "Project", "id": PAY}, "repository": NEW}, "mustNotExist": False}),
  ]
  expect(name_in_list(page, LEDGER)).to_contain_text("books")
  expect(page.locator("#app-title")).to_have_text("books")
  expect(page).to_have_url(re.compile(f"{LEDGER}$"))
  shot(page, "saved", size)
  if size == DESK:
    expect(page.locator('#context-crumb .context-part[aria-current="true"]')).to_contain_text("books")
    expect(page.locator('#shell-commands [data-act="edit"]')).to_be_focused()


@pytest.mark.parametrize("size", [each for each in SIZES if each != DESK])
def test_the_row_s_edit_comes_first_and_sends_only_what_changed(still_page, size):
  opened, expect = still_page
  stand = edit_stand()
  stand.can[("delete", "projects", ORG)] = (200, {"allowed": True})
  page = projects.opened_on(opened, stand, size)
  known(page, expect)
  known(page, expect, mark="data-can-delete")
  acts = page.locator(f'#projects-rows .nk-swipe[data-key="{LEDGER}"] .nk-swipe-act')
  expect(acts.first).to_have_attribute("data-id", "edit")
  expect(acts.last).to_have_attribute("data-id", "delete")
  sheet = row_edit(page, LEDGER, size)
  # Emptied, it has none.
  sheet.locator('input[name="repository"]').fill("")
  save(sheet)
  expect(page.locator(".nk-outcome-said")).to_have_text("Project ledger saved")
  assert writes(stand) == [("PUT", f"{ROUTE}{LEDGER}", {"spec": {"parent": {"kind": "Project", "id": PAY}}, "mustNotExist": False})]
  # Nothing changed: Save closes it and sends nothing.
  sheet = row_edit(page, LEDGER, size)
  expect(sheet.locator('input[name="repository"]')).to_have_value("")
  save(sheet)
  expect(page.locator(SHEET)).to_have_count(0)
  assert len(writes(stand)) == 1
  expect(page.locator(f'#projects-rows [data-kind="project"][data-id="{LEDGER}"]')).to_be_attached()


@pytest.mark.parametrize("size", [PHONE, DESK])
def test_only_who_may_change_a_project_sees_edit_which_sits_before_delete(still_page, size):
  opened, expect = still_page
  # A right on payments-api alone: on it and on what is under it.
  stand = edit_stand(may=(API,))
  stand.can[("delete", "projects", ORG)] = (200, {"allowed": True})
  page = projects.opened_on(opened, stand, size, route=f"#/projects/projects/{LEDGER}")
  known(page, expect)
  known(page, expect, mark="data-can-delete")
  if size == DESK:
    acts = page.locator("#shell-commands [data-act]:visible")
    expect(acts).to_have_text(["Make active", "Delete", "Command"])
    page.evaluate(f"window.location.hash = '#/projects/projects/{HOOKS}'")
    expect(acts).to_have_text(["Make active", "Edit", "Delete", "Command"])
    return
  expect(page.locator('#projects-one [data-role="edit"]')).to_have_count(0)
  expect(page.locator("#projects-rows .nk-swipe-act[data-id=edit]")).to_have_count(2)
  assert {"verb": "apply", "reef": "tenancy", "kinds": "projects", "owner": {"kind": "project", "id": API}} in stand.sent("POST", "/v1/authorization/can-i")
  page.evaluate(f"window.location.hash = '#/projects/projects/{HOOKS}'")
  expect(page.locator('#projects-one [data-role="edit"]')).to_have_count(1)
  roles = page.locator("#projects-one .nk-item-bar [data-role]")
  expect(roles.last).to_have_attribute("data-role", "delete")
  expect(page.locator('#projects-one .nk-item-bar [data-role="edit"] + [data-role="delete"]')).to_have_count(1)


@pytest.mark.parametrize("size", SIZES)
def test_a_name_taken_or_wrong_is_said_under_it_in_place_of_its_help(still_page, size):
  opened, expect = still_page
  stand = edit_stand()
  page = projects.opened_on(opened, stand, size, route=f"#/projects/projects/{LEDGER}")
  known(page, expect)
  sheet = item_edit(page, expect)
  name = sheet.locator('input[name="name"]')
  for typed, said in (("", "Name is required."), ("Books", "A name takes lowercase letters, digits and '-', starting with a letter, at most 63.")):
    name.fill(typed)
    save(sheet)
    expect(error_of(sheet, "name")).to_have_text(said)
    expect(help_of(sheet, "name")).to_be_hidden()
  sheet.locator('input[name="repository"]').fill("git@example.com:books")
  name.fill("webhooks-api")
  save(sheet)
  expect(error_of(sheet, "repository")).to_have_text("A repository's address starts with https://.")
  assert writes(stand) == []
  sheet.locator('input[name="repository"]').fill(OLD)
  name.fill("payments-api")
  save(sheet)
  expect(error_of(sheet, "name")).to_have_text("payments already has a Project with this name: choose another.")
  expect(help_of(sheet, "name")).to_be_hidden()
  expect(name).to_be_focused()
  expect(name).to_have_attribute("aria-describedby", error_of(sheet, "name").get_attribute("id"))
  fits(page, expect, sheet, size)
  shot(page, "taken", size)
  name.fill("books")
  expect(help_of(sheet, "name")).to_be_visible()
  save(sheet)
  expect(page.locator(".nk-outcome-said")).to_have_text("Project books saved")


@pytest.mark.parametrize("size", SIZES)
def test_a_repository_not_saved_keeps_the_sheet_the_name_and_sends_the_repository_alone_again(still_page, size):
  opened, expect = still_page
  stand = edit_stand()
  at = f"{ROUTE}{LEDGER}"
  stand.answers[("PUT", at)] = (503, {"error": {"code": "AuditUnavailable", "message": "nereus project list"}})
  page = projects.opened_on(opened, stand, size, route=f"#/projects/projects/{LEDGER}")
  known(page, expect)
  sheet = item_edit(page, expect)
  sheet.locator('input[name="name"]').fill("books")
  sheet.locator('input[name="repository"]').fill(NEW)
  save(sheet)
  red_in(expect, sheet, "Project books was only partly saved", "The API failed: try again.")
  back_to_the_form(expect, sheet)
  expect(help_of(sheet, "name")).to_have_text("The name was saved.")
  expect(sheet.locator(".nk-sheet-title")).to_have_text("Edit Project books")
  expect(sheet.locator('input[name="repository"]')).to_have_value(NEW)
  # The list behind has the name already.
  expect(name_in_list(page, LEDGER)).to_contain_text("books")
  fits(page, expect, sheet, size)
  shot(page, "partial", size)
  stand.answers.clear()
  save(sheet)
  expect(page.locator(".nk-outcome-said")).to_have_text("Project books saved")
  assert [method for method, _, _ in writes(stand)] == ["PATCH", "PUT", "PUT"]
  assert stand.project(LEDGER)["spec"]["repository"] == NEW


@pytest.mark.parametrize("size", SIZES)
def test_a_name_changed_by_someone_else_keeps_what_was_typed_and_says_the_one_it_has(still_page, size):
  opened, expect = still_page
  stand = edit_stand()
  at = f"{ROUTE}{LEDGER}"
  page = projects.opened_on(opened, stand, size, route=f"#/projects/projects/{LEDGER}")
  known(page, expect)
  sheet = item_edit(page, expect)
  stand.project(LEDGER)["spec"]["name"] = "accounts"
  stand.answers[("PATCH", at)] = (409, {"error": {"code": "Conflict", "message": "tenancy/projects/accounts was renamed from ledger. Run it again."}})
  sheet.locator('input[name="name"]').fill("books")
  save(sheet)
  notice = sheet.locator(".nk-notice")
  expect(notice).to_have_text("It changed meanwhile: check it and save again.")
  expect(notice).to_have_attribute("data-tone", "error")
  expect(help_of(sheet, "name")).to_have_text("Now: accounts")
  expect(sheet.locator('input[name="name"]')).to_have_value("books")
  expect(sheet.locator(".nk-sheet-title")).to_have_text("Edit Project accounts")
  fits(page, expect, sheet, size)
  shot(page, "conflict", size)
  stand.answers.clear()
  save(sheet)
  expect(page.locator(".nk-outcome-said")).to_have_text("Project books saved")
  expect(page.locator(SHEET)).to_have_count(0)


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("why", ["old", "platform"])
def test_a_name_that_cannot_change_is_locked_with_its_reason_and_the_repository_still_changes(still_page, size, why):
  opened, expect = still_page
  stand = edit_stand()
  node = stand.project(LEDGER)
  if why == "old":
    del node["spec"]["name"]
  else:
    node["metadata"]["labels"] = {"getnereus.dev/platform": "true"}
  page = projects.opened_on(opened, stand, size, route=f"#/projects/projects/{LEDGER}")
  known(page, expect)
  sheet = item_edit(page, expect)
  expect(sheet.locator('input[name="name"]')).to_have_js_property("readOnly", True)
  expect(help_of(sheet, "name")).to_have_text("Created before names could change: this one stays." if why == "old" else "The platform's own Project keeps its name.")
  expect(sheet.locator('input[name="repository"]')).to_be_focused()
  fits(page, expect, sheet, size)
  shot(page, f"locked-{why}", size)
  sheet.locator('input[name="repository"]').fill(NEW)
  save(sheet)
  expect(page.locator(".nk-outcome-said")).to_contain_text("saved")
  assert [method for method, _, _ in writes(stand)] == ["PUT"]


def test_save_pressed_again_sends_one_request_and_nothing_closes_the_sheet_meanwhile(still_page):
  opened, expect = still_page
  stand = edit_stand()
  gate = stand.hold("PATCH", f"{ROUTE}{LEDGER}")
  page = projects.opened_on(opened, stand, PHONE, route="#/projects")
  known(page, expect)
  page.locator(f'#projects-rows [data-id="{LEDGER}"]').click()
  sheet = item_edit(page, expect)
  sheet.locator('input[name="name"]').fill("books")
  page.evaluate("""() => { const ok = document.querySelector('.nk-sheet [data-act="ok"]'); ok.click(); ok.click(); ok.click(); }""")
  expect(sheet.locator('[data-act="ok"]')).to_have_attribute("aria-busy", "true")
  page.keyboard.press("Escape")
  page.evaluate("window.history.back()")
  expect(page).to_have_url(re.compile(r"#/projects$"))
  expect(sheet).to_be_visible()
  gate.set()
  expect(page.locator(".nk-outcome-said")).to_have_text("Project books saved")
  assert writes(stand) == [("PATCH", f"{ROUTE}{LEDGER}", {"name": "books"})]


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("by", ["item", "row"])
def test_escape_leaves_the_project_as_it_was_and_gives_the_focus_back(still_page, size, by):
  if by == "row" and size == DESK:
    pytest.skip("a line of the table has no action of its own (#4695)")
  opened, expect = still_page
  stand = edit_stand()
  page = projects.opened_on(opened, stand, size, route=f"#/projects/projects/{LEDGER}" if by == "item" else "#/projects")
  known(page, expect)
  sheet = item_edit(page, expect) if by == "item" else row_edit(page, LEDGER, size)
  sheet.locator('input[name="name"]').fill("books")
  page.keyboard.press("Escape")
  expect(page.locator(SHEET)).to_have_count(0)
  if size == DESK:
    expect(page.locator('#shell-commands [data-act="edit"]')).to_be_focused()
  elif by == "row":
    expect(page.locator(f'#projects-rows [data-kind="project"][data-id="{LEDGER}"]')).to_be_focused()
  elif page.locator('#projects-one [data-role="edit"]').get_attribute("data-away") is None:
    expect(page.locator('#projects-one [data-role="edit"]')).to_be_focused()
  else:
    expect(page.locator("#projects-one .nk-item-bar .nk-item-more")).to_be_focused()
  assert writes(stand) == []


def test_the_browser_s_back_closes_the_sheet_with_the_screen(still_page):
  opened, expect = still_page
  stand = edit_stand()
  page = projects.opened_on(opened, stand, PHONE, route="#/projects")
  known(page, expect)
  page.locator(f'#projects-rows [data-id="{LEDGER}"]').click()
  item_edit(page, expect)
  page.go_back()
  expect(page.locator(SHEET)).to_have_count(0)
  expect(page).to_have_url(re.compile(r"#/projects$"))
  assert writes(stand) == []


@pytest.mark.parametrize("status, code, words", [
  (403, "Forbidden", "You may not edit ledger."),
  (404, "NotFound", "ledger was deleted meanwhile."),
  (503, "AuditUnavailable", "The API failed: try again."),
  (429, "TooManyRequests", "Too many requests: wait a moment and try again."),
])
def test_a_rename_refused_says_why_in_one_sentence_and_save_can_be_pressed_again(still_page, status, code, words):
  opened, expect = still_page
  stand = edit_stand()
  stand.answers[("PATCH", f"{ROUTE}{LEDGER}")] = (status, {"error": {"code": code, "message": "nereus project list"}})
  page = projects.opened_on(opened, stand, SHORT, route=f"#/projects/projects/{LEDGER}")
  known(page, expect)
  sheet = item_edit(page, expect)
  sheet.locator('input[name="name"]').fill("books")
  sheet.locator('input[name="repository"]').fill(NEW)
  save(sheet)
  red_in(expect, sheet, "Project ledger was not saved", words)
  back_to_the_form(expect, sheet)
  expect(sheet.locator('[data-act="ok"]')).to_be_focused()
  # The name was not saved, so the repository was not sent.
  assert [method for method, _, _ in writes(stand)] == ["PATCH"]
  stand.answers.clear()
  save(sheet)
  expect(page.locator(".nk-outcome-said")).to_have_text("Project books saved")


def test_an_answer_that_never_came_is_read_and_a_rename_that_went_through_is_said_saved(still_page):
  opened, expect = still_page
  stand = edit_stand()
  stand.dropped.add(("PATCH", f"{ROUTE}{LEDGER}"))
  page = projects.opened_on(opened, stand, DESK, route=f"#/projects/projects/{LEDGER}")
  known(page, expect)
  sheet = item_edit(page, expect)
  sheet.locator('input[name="name"]').fill("books")
  save(sheet)
  expect(page.locator(".nk-outcome-said")).to_have_text("Project books saved")
  expect(page.locator(SHEET)).to_have_count(0)
  expect(name_in_list(page, LEDGER)).to_contain_text("books")
  # The focus goes to the Edit drawn again.
  expect(page.locator('#shell-commands [data-act="edit"]')).to_be_focused()
  expect(page.locator("#app-title")).to_have_text("books")


@pytest.mark.parametrize("size", [SHORT, DESK])
def test_the_sheet_shows_the_command_and_the_file_the_cli_takes(still_page, size):
  opened, expect = still_page
  stand = edit_stand()
  page = projects.opened_on(opened, stand, size, route=f"#/projects/projects/{LEDGER}")
  known(page, expect)
  sheet = item_edit(page, expect)
  sheet.locator('input[name="name"]').fill("books")
  sheet.locator('input[name="repository"]').fill(NEW)
  sheet.locator('[data-act="cli"]').click()
  term = page.locator(".nk-cli .nk-term")
  expect(term).to_contain_text("nereus project rename example/payments/ledger books")
  expect(term).to_contain_text(re.compile(r"nereus tenancy apply \\\s+--from-file books\.yaml"))
  page.keyboard.press("Escape")
  sheet.locator('[data-act="yaml"]').click()
  expect(term).to_contain_text("id: example/payments")
  expect(term).to_contain_text("name: books")
  expect(term).not_to_contain_text(LEDGER)
  expect(page.locator(".nk-cli-hint")).to_have_text("Run the rename first: without it, this file creates another one.")
  page.keyboard.press("Escape")
  expect(page.locator(".nk-cli")).to_have_count(0)
  expect(sheet).to_be_visible()


@pytest.mark.parametrize("size", [SHORT, DESK])
def test_the_sheet_in_portuguese_and_every_name_as_text(still_page, size):
  opened, expect = still_page
  markup = "<img src=x onerror=alert(1)>"
  stand = edit_stand(me={**org.ME, "organizations": [{**org.ME["organizations"][0], "name": markup}]})
  page = projects.opened_on(opened, stand, size, route=f"#/projects/projects/{CHECKOUT}")
  known(page, expect)
  page.evaluate("() => { localStorage.setItem('nereus.language', 'pt-BR'); }")
  page.reload()
  known(page, expect)
  sheet = item_edit(page, expect)
  expect(sheet.locator(".nk-sheet-title")).to_have_text("Editar Projeto checkout")
  expect(sheet.locator(".team-owner .nk-field-label")).to_have_text("Organização")
  expect(sheet.locator(".team-owner-path")).to_have_text(markup)
  expect(sheet.locator("img")).to_have_count(0)
  expect(sheet.locator(".nk-sheet-actions button")).to_have_text(["Cancelar", "Salvar"])
  expect(sheet.locator('[data-act="close"]')).to_have_attribute("aria-label", "Fechar")
  fits(page, expect, sheet, size)
  shot(page, "portuguese", size)


@pytest.mark.parametrize("size", [PHONE, DESK])
def test_an_opened_organization_s_projects_tab_edits_one_too(still_page, size):
  opened, expect = still_page
  stand = edit_stand()
  page = org.opened_on(opened, stand, size, route=f"{org.OPENED}/projects/{LEDGER}")
  known(page, expect, "organizations")
  sheet = item_edit(page, expect, "org")
  sheet.locator('input[name="name"]').fill("books")
  save(sheet)
  expect(page.locator(".nk-outcome-said")).to_have_text("Project books saved")
  expect(page.locator(f'#org-rows [data-id="{LEDGER}"] .nk-pane-row-name')).to_contain_text("books")
  expect(page.locator("#org-name")).to_have_text("books")
