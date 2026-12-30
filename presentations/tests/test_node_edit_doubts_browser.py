"""What a Project's Edit (#3723) and an Organization's (#3750) do when what they hold may be old, in the real portal
(node-edit.js) on the Organizations' stand-in API: an answer that never came, somebody else's change or delete, a refresh
already on its way; the repository's rules, and the words of the YAML in Portuguese. Skips when there is no browser."""
import copy
import importlib.machinery
import importlib.util
import pathlib

import pytest

HERE = pathlib.Path(__file__).resolve().parent


def load(name, path):
  loader = importlib.machinery.SourceFileLoader(name, str(path))
  module = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
  loader.exec_module(module)
  return module


orgs = load("organization_change_doubts", HERE / "test_organization_change_browser.py")
edits = orgs.edits
org, projects, still_page = edits.org, edits.projects, edits.still_page
SHORT, DESK = edits.SHORT, edits.DESK
ORG, PAY, LEDGER, NEW = edits.ORG, edits.PAY, edits.LEDGER, edits.NEW
AT = f"{edits.ROUTE}{LEDGER}"
LIST = "/v1/tenancy/projects"
UNREAD = "It could not be read, so it is not known whether it was saved."


def sheet_of(page, expect):
  edits.known(page, expect)
  return edits.item_edit(page, expect)


def opened_sheet(opened, expect, stand, node=LEDGER, size=DESK):
  page = projects.opened_on(opened, stand, size, route=f"#/projects/projects/{node}")
  return page, sheet_of(page, expect)


def typed(sheet, field, value):
  sheet.locator(f'input[name="{field}"]').fill(value)


def saved(page, expect, words):
  expect(page.locator(".nk-outcome-said")).to_have_text(words)
  expect(page.locator(edits.SHEET)).to_have_count(0)


def put(repository):
  return ("PUT", AT, {"spec": {"parent": {"kind": "Project", "id": PAY}, "repository": repository}, "mustNotExist": False})


@pytest.mark.parametrize("size", [SHORT, DESK])
def test_a_repository_with_a_user_s_name_is_refused_under_the_field(still_page, size):
  opened, expect = still_page
  stand = edits.edit_stand()
  page, sheet = opened_sheet(opened, expect, stand, size=size)
  typed(sheet, "repository", "https://ana:example@git.example.com/example/books")
  edits.save(sheet)
  expect(edits.error_of(sheet, "repository")).to_have_text("A repository's address takes no user name or password.")
  expect(sheet.locator('input[name="repository"]')).to_be_focused()
  edits.fits(page, expect, sheet, size)
  assert edits.writes(stand) == []
  typed(sheet, "repository", NEW)
  edits.save(sheet)
  saved(page, expect, "Project ledger saved")


def test_a_rename_with_no_answer_that_was_saved_is_said_saved(still_page):
  opened, expect = still_page
  stand = edits.edit_stand()
  stand.dropped.add(("PATCH", AT))
  page, sheet = opened_sheet(opened, expect, stand)
  typed(sheet, "name", "books")
  edits.save(sheet)
  saved(page, expect, "Project books saved")
  assert edits.writes(stand) == [("PATCH", AT, {"name": "books"})]


def asked(page):
  """The PATCHes the page itself asks for, as they come: over a dropped connection the stand-in may receive one of them twice (#4716)."""
  found = []
  page.on("request", lambda request: found.append(request.post_data_json) if request.method == "PATCH" and request.url.endswith(AT) else None)
  return found


def failing(route):
  route.fulfill(status=503, json={"error": {"code": "Unavailable", "message": "nereus project list"}})


def test_a_rename_whose_outcome_cannot_be_read_is_read_before_the_next_save(still_page):
  opened, expect = still_page
  stand = edits.edit_stand()
  stand.dropped.add(("PATCH", AT))
  page, sheet = opened_sheet(opened, expect, stand)
  patches = asked(page)
  # The read before the write goes through; the API fails from the write on.
  page.route(f"**{AT}", lambda route: failing(route) if route.request.method == "GET" and edits.writes(stand) else route.fallback())
  typed(sheet, "name", "books")
  edits.save(sheet)
  edits.red_in(expect, sheet, "Project ledger may not have been saved", "The connection dropped before the API answered.")
  edits.back_to_the_form(expect, sheet)
  expect(sheet.locator(".nk-notice")).to_have_text(UNREAD)
  expect(sheet.locator('[data-act="ok"]')).to_be_enabled()
  stand.dropped.clear()
  # Given up: with the API still failing nothing is taken as saved, then the old name is sent back.
  typed(sheet, "name", "ledger")
  edits.save(sheet)
  red = edits.red_in(expect, sheet, "Project ledger may not have been saved", UNREAD)
  assert patches == [{"name": "books"}]
  page.unroute(f"**{AT}")
  red.locator('[data-act="again"]').click()
  saved(page, expect, "Project ledger saved")
  assert patches == [{"name": "books"}, {"name": "ledger"}]


def test_a_repository_with_no_answer_that_was_saved_is_said_saved(still_page):
  opened, expect = still_page
  stand = edits.edit_stand()
  stand.dropped.add(("PUT", AT))
  page, sheet = opened_sheet(opened, expect, stand)
  typed(sheet, "repository", NEW)
  edits.save(sheet)
  saved(page, expect, "Project ledger saved")
  assert edits.writes(stand) == [put(NEW)]


def test_a_repository_saved_on_a_project_somebody_renamed_says_its_name_now(still_page):
  opened, expect = still_page
  stand = edits.edit_stand()
  page, sheet = opened_sheet(opened, expect, stand)
  stand.project(LEDGER)["spec"]["name"] = "accounts"
  typed(sheet, "repository", NEW)
  edits.save(sheet)
  saved(page, expect, "Project accounts saved")
  # Its name was not touched, so none was sent.
  assert edits.writes(stand) == [put(NEW)]


def test_a_name_not_touched_follows_somebody_s_rename_after_a_repository_with_no_answer(still_page):
  opened, expect = still_page
  stand = edits.edit_stand()
  page, sheet = opened_sheet(opened, expect, stand)
  stand.project(LEDGER)["spec"]["name"] = "accounts"
  stand.answers[("PUT", AT)] = (503, {"error": {"code": "Unavailable", "message": "nereus project list"}})
  typed(sheet, "repository", NEW)
  edits.save(sheet)
  edits.red_in(expect, sheet, "Project accounts may not have been saved", edits.org.BROKE["en"])
  edits.back_to_the_form(expect, sheet)
  expect(sheet.locator('input[name="name"]')).to_have_value("accounts")
  stand.answers.clear()
  edits.save(sheet)
  saved(page, expect, "Project accounts saved")
  assert edits.writes(stand) == [put(NEW), put(NEW)]


@pytest.mark.parametrize("why", ["old", "platform"])
def test_a_project_named_by_its_name_deleted_meanwhile_is_never_made_again(still_page, why):
  opened, expect = still_page
  stand = edits.edit_stand()
  node = stand.project(LEDGER)
  node["metadata"]["name"] = "ledger"
  if why == "old":
    del node["spec"]["name"]
  else:
    node["metadata"]["labels"] = {"getnereus.dev/platform": "true"}
  page, sheet = opened_sheet(opened, expect, stand, "ledger")
  stand.projects.remove(node)
  typed(sheet, "repository", NEW)
  edits.save(sheet)
  edits.red_in(expect, sheet, "Project ledger was not saved", "ledger was deleted meanwhile.")
  assert edits.writes(stand) == []
  assert not [each for each in stand.projects if each["spec"].get("name") == "ledger"]


@pytest.mark.parametrize("screen", ["projects", "org"])
def test_a_refresh_on_its_way_before_the_rename_never_puts_the_old_name_back(still_page, screen):
  opened, expect = still_page
  stand = edits.edit_stand()
  # Refused, never in doubt: nothing but the rename itself reads the lists again.
  stand.answers[("PUT", AT)] = (429, {"error": {"code": "TooManyRequests", "message": "nereus project list"}})
  if screen == "projects":
    page = projects.opened_on(opened, stand, DESK, route=f"#/projects/projects/{LEDGER}")
    edits.known(page, expect)
  else:
    page = org.opened_on(opened, stand, DESK, route=f"{org.OPENED}/projects/{LEDGER}")
    edits.known(page, expect, "organizations")
  sheet = edits.item_edit(page, expect, screen)
  typed(sheet, "name", "books")
  typed(sheet, "repository", NEW)
  before = copy.deepcopy({"items": stand.projects})
  refresh = page.locator(f'#{screen}-list > .nk-refresh [data-act="refresh"]')
  expect(refresh).to_have_attribute("aria-busy", "false")
  held = []
  page.route(f"**{LIST}", held.append, times=1)
  # The live refresh, which no sheet stops.
  with page.expect_request(lambda request: request.url.endswith(LIST)):
    refresh.evaluate("(node) => node.click()")
  edits.save(sheet)
  edits.red_in(expect, sheet, "Project books was only partly saved", "Too many requests: wait a moment and try again.")
  edits.back_to_the_form(expect, sheet)
  # The held read answers what was true before the rename.
  with page.expect_response(lambda answer: answer.request == held[0].request):
    held[0].fulfill(json=before)
  expect(refresh).to_have_attribute("aria-busy", "false")
  page.wait_for_timeout(300)
  expect(edits.name_in_list(page, LEDGER, screen)).to_contain_text("books")
  expect(edits.help_of(sheet, "name")).to_have_text("The name was saved.")


def in_portuguese(page, sheet, expect, name):
  expect(sheet.locator('[data-act="yaml"]')).to_have_text("Mostrar o YAML")
  sheet.locator('[data-act="yaml"]').click()
  modal = page.locator(".nk-cli")
  expect(modal.locator(".nk-cli-title")).to_have_text(f"{name} como código")
  expect(page.locator(".nk-cli-hint")).to_have_text("O arquivo: o que Salvar aplica, como a CLI o recebe.")
  expect(modal.locator(".nk-cli-views")).to_have_attribute("aria-label", "O que mostrar")
  expect(modal.locator("pre")).to_have_attribute("aria-label", "O YAML")


@pytest.mark.parametrize("size", [SHORT, DESK])
def test_show_yaml_and_its_modal_are_in_portuguese_on_both_screens(still_page, size):
  opened, expect = still_page
  stand = orgs.change_stand()
  stand.can[("apply", "projects", ORG)] = (200, {"allowed": True})
  page = projects.opened_on(opened, stand, size, route=f"#/projects/projects/{LEDGER}")
  edits.known(page, expect)
  page.evaluate("() => { localStorage.setItem('nereus.language', 'pt-BR'); }")
  page.reload()
  edits.known(page, expect)
  sheet = edits.item_edit(page, expect)
  in_portuguese(page, sheet, expect, "ledger")
  page.keyboard.press("Escape")
  expect(page.locator(".nk-cli")).to_have_count(0)
  page.keyboard.press("Escape")
  expect(page.locator(edits.SHEET)).to_have_count(0)
  page.evaluate(f"window.location.hash = '#/organizations/organizations/{ORG}'")
  edits.known(page, expect, "organizations", "data-can-edit-organization")
  in_portuguese(page, edits.item_edit(page, expect, "org"), expect, "example")


@pytest.mark.parametrize("done", [True, False])
def test_a_rename_that_ended_unknown_is_read_before_it_is_told_or_sent_again(still_page, done):
  opened, expect = still_page
  stand = edits.edit_stand()
  page, sheet = opened_sheet(opened, expect, stand)
  if done:
    stand.unknown.add(("PATCH", AT))
  else:
    stand.answers[("PATCH", AT)] = edits.org.WRITE_UNKNOWN
  typed(sheet, "name", "books")
  edits.save(sheet)
  if not done:
    edits.red_in(expect, sheet, "Project ledger may not have been saved", edits.org.BROKE["en"])
    stand.answers.clear()
    sheet.locator('.nk-outcome [data-act="again"]').click()
  saved(page, expect, "Project books saved")
  assert [method for method, _, _ in edits.writes(stand)] == ["PATCH"] * (1 if done else 2)
