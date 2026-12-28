"""An Organization's Edit and Delete (#3750) in the real portal (organizations.js, node-edit.js, project-delete.js) on the
Organizations' stand-in API, which answers as the API does (cli/src/nereus/tenancy_delete.py, tenancy_rename.py): both on
the row and on the item, each only for who may; the name edited, taken or locked; what the delete takes, what holds the
Organization and what comes after, the last one of a person too. At 390 x 844, 412 x 640 (the owner's short phone) and a
desktop. Skips when there is no browser. NEREUS_SHOTS=<folder> keeps a picture of each dialog."""
import copy
import re

import pytest

import importlib.machinery
import importlib.util
import pathlib

HERE = pathlib.Path(__file__).resolve().parent


def load(name, path):
  loader = importlib.machinery.SourceFileLoader(name, str(path))
  module = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
  loader.exec_module(module)
  return module


edits = load("node_edit_browser", HERE / "test_node_edit_browser.py")
org, still_page = edits.org, edits.still_page
PHONE, SHORT, DESK, SIZES = edits.PHONE, edits.SHORT, edits.DESK, edits.SIZES
ORG, OTHER, EMPTY = org.ORG, org.OTHER, "org-1e2m3p4t5y"
ROUTE = "/v1/tenancy/organizations/"
DIALOG = ".project-delete"


def shape(plural, singular, object_id, name, under, **more):
  return {"reef": "teams" if plural == "teams" else "tenancy", "kind": singular.capitalize(), "plural": plural, "singular": singular, "id": object_id, "name": name, "under": under, **more}


def change_stand(may=(ORG, EMPTY), name="sandbox", others=True):
  """org_stand of a person in example, which holds Projects, and in an empty one, name: its administrators team alone.
  can-i apply and delete say yes at the Organizations of may."""
  me = copy.deepcopy(org.ME)
  empty = {"id": EMPTY, "name": name, "teams": [{"id": "team-sandbox000", "name": "administrators", "owner": {"kind": "Organization", "id": EMPTY}}]}
  me["organizations"] = [*(me["organizations"] if others else []), empty]
  stand = org.org_stand(me=me)
  for node in may:
    for verb in ("apply", "delete"):
      stand.can[(verb, "organizations", node)] = (200, {"allowed": True})
  stand.teams.append({"metadata": {"name": "team-sandbox000"}, "spec": {"name": "administrators", "owner": {"kind": "Organization", "id": EMPTY}}})
  wrote = stand.wrote

  def readable():
    """Each Organization by its id, as the API answers it: an edit reads it before it writes (#4545)."""
    for each in stand.me["organizations"]:
      stand.reads[f"{ROUTE}{each['id']}"] = (200, {"object": {"metadata": {"name": each["id"]}, "spec": {"name": each["name"]}}})

  readable()

  def answer(method, path, body):
    if not path.startswith(ROUTE):
      return wrote(method, path, body)
    target, _, query = path[len(ROUTE):].partition("?")
    held = stand.me["organizations"]
    found = next((each for each in held if each["id"] == target), None)
    if found is None:
      return 404, {"error": {"code": "NotFound", "message": f"organization {target} does not exist"}}
    if method == "PATCH":
      if any(each is not found and each["name"] == body["name"] for each in held):
        return 409, {"error": {"code": "AlreadyExists", "message": "taken under its parent"}}
      stand.me = {**stand.me, "organizations": [{**each, "name": body["name"]} if each is found else each for each in held]}
      readable()
      return 200, {"result": "renamed", "existed": True, "id": target, "object": {"metadata": {"name": target}, "spec": {"name": body["name"]}}}
    said = f"organization {found['name']}"
    holds = [shape("projects", "project", each["metadata"]["name"], each["spec"]["name"], f"project {each['spec']['name']}") for each in stand.projects if each["spec"]["parent"]["id"] == target]
    if holds:
      return 409, {"error": {"code": "InUse", "message": f"{said} holds {len(holds)} projects", "holds": [*holds, shape("teams", "team", "team-ops", "ops", said)]}}
    gone = [shape("teams", "team", "team-sandbox000", "administrators", said, members=1), shape("organizations", "organization", target, found["name"], said)]
    if query == "dryRun=true":
      return 200, {"result": "dryRun", "existed": True, "gone": gone}
    stand.me = {**stand.me, "organizations": [each for each in held if each["id"] != target]}
    stand.reads[f"{ROUTE}{target}"] = (404, {"error": {"code": "NotFound", "message": f"organization {target} does not exist"}})
    stand.teams = [each for each in stand.teams if each["spec"]["owner"]["id"] != target]
    return 200, {"result": "deleted", "existed": True, "gone": gone}

  stand.wrote = answer
  return stand


def sent(stand, method):
  return [(at, body) if method == "PATCH" else at for each, at, body in stand.requests if each == method]


def opened_at(opened, expect, stand, size, node=None):
  page = org.opened_on(opened, stand, size, route=f"#/organizations/organizations/{node}" if node else "#/organizations")
  for mark in ("data-can-edit-organization", "data-can-delete-organization"):
    edits.known(page, expect, "organizations", mark)
  return page


def rows_are(expect, page, wanted):
  edits.projects.attributes_are(expect, page.locator("#org-rows [data-kind=organization]"), "data-id", wanted)


def dialog_in(page, expect, state):
  box = page.locator(DIALOG)
  expect(box).to_have_attribute("data-state", state)
  return box


def fits(page, expect, box, size):
  """The dialog in the window with no scroll of its own, its buttons in view, 44 px on a phone, its text two sentences at most."""
  for button in box.locator(".nk-dialog-actions button").all():
    expect(button).to_be_in_viewport(ratio=1)
    if size != DESK:
      edits.holds(button, "(node) => node.offsetHeight >= 44")
  edits.holds(box, "(node) => node.scrollHeight <= node.clientHeight + 1 && node.scrollWidth <= node.clientWidth + 1")
  # Never a third sentence.
  expect(box.locator(".project-delete-text")).to_have_text(re.compile(r"^[^.!?]*[.!?:]?([^.!?]*[.!?])?$"))


def press_delete(page):
  edits.item_press(page, "org", "delete", "^Delete|^Apagar")


@pytest.mark.parametrize("size", SIZES)
def test_an_organization_s_name_is_edited_from_its_item_and_the_list_the_title_and_the_bar_follow(still_page, size):
  opened, expect = still_page
  stand = change_stand()
  page = opened_at(opened, expect, stand, size, ORG)
  sheet = edits.item_edit(page, expect, "org")
  expect(sheet.locator(".nk-sheet-title")).to_have_text("Edit Organization example")
  # Its name alone: no parent, no repository.
  expect(sheet.locator(".nk-field")).to_have_count(1)
  edits.fits(page, expect, sheet, size)
  edits.shot(page, "org-edit", size)
  sheet.locator('input[name="name"]').fill("sandbox")
  edits.save(sheet)
  expect(edits.error_of(sheet, "name")).to_have_text("Another Organization has this name: choose another.")
  sheet.locator('input[name="name"]').fill("acme")
  sheet.locator('[data-act="cli"]').click()
  expect(page.locator(".nk-cli .nk-term")).to_contain_text("nereus organization rename example acme")
  page.keyboard.press("Escape")
  edits.save(sheet)
  expect(page.locator(".nk-outcome-said")).to_have_text("Organization acme saved")
  assert sent(stand, "PATCH") == [(f"{ROUTE}{ORG}", {"name": "sandbox"}), (f"{ROUTE}{ORG}", {"name": "acme"})]
  expect(page.locator(f'#org-rows [data-id="{ORG}"] .nk-pane-row-name')).to_contain_text("acme")
  expect(page.locator("#org-name")).to_have_text("acme")
  expect(page.locator("#app-title")).to_have_text("acme")
  if size == DESK:
    expect(page.locator('#context-crumb [aria-current="true"] .context-part-name')).to_have_text("acme")
    expect(page.locator('#org-one [data-role="edit"]')).to_be_focused()


@pytest.mark.parametrize("size", [PHONE, DESK])
def test_the_row_offers_edit_first_and_delete_last_only_to_who_may(still_page, size):
  opened, expect = still_page
  stand = change_stand(may=(EMPTY,))
  page = opened_at(opened, expect, stand, size)
  rows_are(expect, page, [ORG, EMPTY])
  edits.projects.attributes_are(expect, page.locator(f'#org-rows .nk-swipe[data-key="{EMPTY}"] .nk-swipe-act'), "data-id", ["edit", "open-org", "delete"])
  expect(page.locator(f'#org-rows .nk-swipe[data-key="{ORG}"] .nk-swipe-act')).to_have_count(1)
  assert {"verb": "apply", "reef": "tenancy", "kinds": "organizations", "owner": {"kind": "organization", "id": ORG}} in stand.sent("POST", "/v1/authorization/can-i")
  page.evaluate(f"window.location.hash = '#/organizations/organizations/{ORG}'")
  org.item_ready(page, "example")
  expect(page.locator('#org-one [data-role="edit"], #org-one [data-role="delete"]')).to_have_count(0)


@pytest.mark.parametrize("size", SIZES)
def test_an_empty_organization_is_deleted_by_its_name_and_the_next_row_takes_the_focus(still_page, size):
  opened, expect = still_page
  stand = change_stand()
  page = opened_at(opened, expect, stand, size, EMPTY)
  press_delete(page)
  box = dialog_in(page, expect, "ready")
  expect(box.locator("h2")).to_have_text("Delete sandbox?")
  expect(box.locator(".project-delete-text")).to_have_text("Its team administrators goes too, with 1 member. This cannot be undone.")
  expect(box.locator('[data-act="ok"]')).to_be_disabled()
  fits(page, expect, box, size)
  edits.shot(page, "org-delete", size)
  box.locator("input").fill("sandbox")
  page.evaluate("""() => { const ok = document.querySelector('.project-delete [data-act="ok"]'); ok.click(); ok.click(); }""")
  expect(page.locator(".nk-outcome-said")).to_have_text("Organization sandbox deleted")
  assert sent(stand, "DELETE") == [f"{ROUTE}{EMPTY}?dryRun=true", f"{ROUTE}{EMPTY}"]
  rows_are(expect, page, [ORG])
  expect(page.locator(f'#org-rows [data-id="{ORG}"]')).to_be_focused()
  expect(page).to_have_url(f"{stand.url}/#/organizations")


@pytest.mark.parametrize("size", SIZES)
def test_an_organization_that_holds_something_lists_it_and_opens_there(still_page, size):
  opened, expect = still_page
  stand = change_stand()
  page = opened_at(opened, expect, stand, size, ORG)
  press_delete(page)
  box = dialog_in(page, expect, "held")
  expect(box.locator("h2")).to_have_text("example cannot be deleted yet")
  expect(box.locator(".project-delete-text")).to_have_text("It still holds these: delete or move them first.")
  expect(box.locator("li")).to_have_text(["paymentsProject", "checkoutProject", "opsTeam"])
  fits(page, expect, box, size)
  edits.shot(page, "org-held", size)
  box.locator('[data-act="cli"]').click()
  expect(page.locator(".nk-cli .nk-term")).to_contain_text(re.compile(r"nereus organization delete example \\\s+--cascade \\\s+--dry-run"))
  page.keyboard.press("Escape")
  box.locator('[data-act="open"]').click()
  expect(page).to_have_url(f"{stand.url}/{org.OPENED}")
  expect(page.locator("#org-rows [data-kind=project]").first).to_be_visible()
  assert sent(stand, "DELETE") == [f"{ROUTE}{ORG}?dryRun=true"]


def test_the_organization_the_bar_is_on_deleted_leaves_it_on_another(still_page):
  opened, expect = still_page
  stand = change_stand()
  page = opened_at(opened, expect, stand, DESK, EMPTY)
  # Opened once, it is the bar's current one.
  page.locator('#org-one [data-role="open-org"]').click()
  current = page.locator('#context-crumb [aria-current="true"] .context-part-name')
  expect(current).to_have_text("sandbox")
  page.locator("#app-back").click()
  org.item_ready(page, "sandbox")
  press_delete(page)
  box = dialog_in(page, expect, "ready")
  box.locator("input").fill("sandbox")
  box.locator('[data-act="ok"]').click()
  expect(page.locator(".nk-outcome-said")).to_have_text("Organization sandbox deleted")
  expect(current).to_have_text("example")
  rows_are(expect, page, [ORG])


@pytest.mark.parametrize("size", [PHONE, DESK])
def test_the_last_organization_of_a_person_deleted_leaves_an_empty_list(still_page, size):
  opened, expect = still_page
  stand = change_stand(others=False)
  stand.projects = []
  page = opened_at(opened, expect, stand, size, EMPTY)
  press_delete(page)
  box = dialog_in(page, expect, "ready")
  box.locator("input").fill("sandbox")
  box.locator('[data-act="ok"]').click()
  expect(page.locator(".nk-outcome-said")).to_have_text("Organization sandbox deleted")
  expect(page.locator("#org-rows .nk-pane-none")).to_have_text("No Organization yet.")
  edits.shot(page, "org-none", size)


@pytest.mark.parametrize("size", [SHORT, DESK])
def test_an_organization_whose_name_cannot_change_says_so_and_a_portuguese_sheet_says_ela(still_page, size):
  opened, expect = still_page
  stand = change_stand(name=EMPTY)
  page = opened_at(opened, expect, stand, size, EMPTY)
  sheet = edits.item_edit(page, expect, "org")
  expect(sheet.locator('input[name="name"]')).to_have_js_property("readOnly", True)
  expect(edits.help_of(sheet, "name")).to_have_text("It is the platform's, or older than the rename: its name stays.")
  edits.fits(page, expect, sheet, size)
  edits.save(sheet)
  expect(page.locator(edits.SHEET)).to_have_count(0)
  assert sent(stand, "PATCH") == []
  page.evaluate("() => { localStorage.setItem('nereus.language', 'pt-BR'); }")
  page.evaluate(f"window.location.hash = '#/organizations/organizations/{ORG}'")
  page.reload()
  edits.known(page, expect, "organizations", "data-can-delete-organization")
  press_delete(page)
  box = dialog_in(page, expect, "held")
  expect(box.locator("h2")).to_have_text("example ainda não pode ser apagada")
  expect(box.locator(".project-delete-text")).to_have_text("Ela ainda tem estes: apague ou mova antes.")
  expect(box.locator("li").first).to_have_text("paymentsProjeto")
  fits(page, expect, box, size)


@pytest.mark.parametrize("when", ["before the read", "between the read and the write"])
def test_a_name_changed_by_someone_else_is_said_and_the_list_takes_it(still_page, when):
  opened, expect = still_page
  stand = change_stand()
  theirs = (200, {"object": {"metadata": {"name": ORG}, "spec": {"name": "example-labs"}}})
  wrote = stand.wrote

  def conflict(method, path, body):
    if (method, path) != ("PATCH", f"{ROUTE}{ORG}"):
      return wrote(method, path, body)
    stand.reads[f"{ROUTE}{ORG}"] = theirs
    return 409, {"error": {"code": "Conflict", "message": "renamed since"}}

  if when == "before the read":
    stand.reads[f"{ROUTE}{ORG}"] = theirs
  else:
    stand.wrote = conflict
  page = opened_at(opened, expect, stand, DESK, ORG)
  sheet = edits.item_edit(page, expect, "org")
  sheet.locator('input[name="name"]').fill("acme")
  edits.save(sheet)
  expect(sheet.locator(".nk-notice")).to_have_text("It changed meanwhile: check it and save again.")
  expect(edits.help_of(sheet, "name")).to_have_text("Now: example-labs")
  expect(sheet.locator('input[name="name"]')).to_have_value("acme")
  expect(page.locator(f'#org-rows [data-id="{ORG}"] .nk-pane-row-name')).to_contain_text("example-labs")
  assert sent(stand, "PUT") == [] and len(sent(stand, "PATCH")) == (0 if when == "before the read" else 1)
