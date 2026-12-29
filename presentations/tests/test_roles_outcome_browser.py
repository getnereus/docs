"""The writes of the Roles screen end in the outcome animation (#4535), in the real portal on the Roles' stand-in API: New role, Edit
role, Delete role, New binding and Remove access (on the Roles screen and on a team's Access tab) end green onto what was saved, or
red with why, the next step and what was typed kept; an answer that never came claims nothing, the API is read before anything is
sent again, the last choice wins and what somebody else made is never touched; a write an approval holds says that it waits, after a
retry too; a sign-in that ended leads to signing in. Phone and desktop, English and Portuguese. Skips when there is no browser."""
import importlib.machinery
import importlib.util
import pathlib
import re
import threading

import pytest

HERE = pathlib.Path(__file__).resolve().parent


def load(name, path):
  loader = importlib.machinery.SourceFileLoader(name, str(path))
  module = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
  loader.exec_module(module)
  return module


roles = load("outcome_roles", HERE / "test_roles_browser.py")
outcomes = load("outcome_roles_teams", HERE / "test_teams_outcome_browser.py")
still_page, org, users = roles.still_page, roles.org, roles.users
ROLES, BINDINGS, SHEET, PHONE, DESK = roles.ROLES, roles.BINDINGS, roles.SHEET, roles.PHONE, roles.DESK
covered, whole, shot, next_red = outcomes.covered, outcomes.whole, outcomes.shot, outcomes.next_red
# One of the two 5xx the API answers before it writes anything; BROKE may come once it was written.
FAILED = roles.refused(503, "AuthorizationDown", "authorization does not answer")
UNKNOWN = org.WRITE_UNKNOWN
BROKE = roles.refused(503, "Unavailable", "cannot reach the Kubernetes API")
# What the API says too of a connection to Kubernetes lost midway, or of its 504: no mark of the last administrator.
CLUSTER = roles.refused(409, "Refused", "the cluster did not take it: Gateway Timeout")
DOUBTS = pytest.mark.parametrize("answer, why", [(BROKE, org.BROKE["en"]), (UNKNOWN, org.BROKE["en"]), (CLUSTER, "the cluster did not take it: Gateway Timeout")], ids=["5xx", "unknown", "Refused"])
WHY = {"en": "The platform could not check it, so nothing changed.", "pt-BR": "A plataforma não conseguiu verificar, então nada mudou."}
CHECK = "Check the list before you try again."
UNREAD = "It could not be read, so it is not known whether it was done."
GIVEN = f"{BINDINGS}/eli-release-manager-"
REMOVE = {"en": "Remove access", "pt-BR": "Tirar o acesso"}


def rule(page):
  roles.add_rule(page, "build", ["builds"], ["see"])


def new_role(page, language):
  # Over the desktop's table (#4687), or on a phone the +, with both of its actions once can-i answered.
  label = {"en": "New role", "pt-BR": "Novo papel"}[language]
  if page.locator("#roles-split").get_attribute("data-list") == "table":
    page.locator(".nk-data-table-tools button", has_text=label).click()
  else:
    page.locator('#shell-fab[aria-haspopup="menu"]:visible').click()
    page.get_by_role("menuitem", name=label).click()
  page.locator(f'{SHEET} input[name="name"]').fill("shipper")
  rule(page)
  return page.locator(SHEET)


def edit_role(page, language):
  bar_act(page, "edit")
  page.locator(f"{SHEET} .role-form").wait_for()
  rule(page)
  return page.locator(SHEET)


def bar_act(page, act):
  """An action of the opened role, in the shell's row on a desktop (#4691) and in its own bar on a phone, or of the More of either when it has no room."""
  button = page.locator(f'#shell-commands [data-act="{act}"], #roles-split[data-list="rows"] #roles-one [data-role="{act}"]')
  button.wait_for(state="attached")
  button.evaluate("(node) => node.click()")


def delete_role(page, language):
  bar_act(page, "delete")
  return ready(page)


def ready(page):
  page.locator(".project-delete[data-state=ready]").wait_for()
  return page.locator(".project-delete")


def give(page, language):
  bar_act(page, "bind")
  box = page.locator(SHEET)
  box.locator('[data-id="user"]').click()
  box.locator('input[name="user"]').fill("eli")
  return box


def at_a_desk(page):
  return page.viewport_size["width"] >= 840


def unbind(page, language):
  if at_a_desk(page):
    # Ticked in the table and removed in its strip (#4689); on a phone, by its row's menu.
    roles.holder(page, "rm-payments", DESK)[0].get_by_role("checkbox").check()
    page.locator("#roles-holders").get_by_role("button", name=REMOVE[language]).click()
  else:
    page.locator('[data-binding="rm-payments"] .role-more').click()
    page.locator('.nk-menu [role="menuitem"]', has_text=REMOVE[language]).click()
  return ready(page)


def titles(*said):
  return {"en": said[:3], "pt-BR": said[3:]}


# Each action: where it is, how its box is filled, its write, and what it ends in: saved, failed, unknown.
ACTS = {
  "new": ("#/roles", new_role, ("PUT", f"{ROLES}/shipper"), titles(
    "Role shipper created", "Role shipper was not created", "Role shipper may not have been created",
    "Papel shipper criado", "Papel shipper não foi criado", "Papel shipper pode não ter sido criado")),
  "edit": ("#/roles/auditor", edit_role, ("PUT", f"{ROLES}/auditor"), titles(
    "Role auditor saved", "Role auditor was not saved", "Role auditor may not have been saved",
    "Papel auditor salvo", "Papel auditor não foi salvo", "Papel auditor pode não ter sido salvo")),
  "delete": ("#/roles/auditor", delete_role, ("DELETE", f"{ROLES}/auditor"), titles(
    "Role auditor deleted", "Role auditor was not deleted", "Role auditor may not have been deleted",
    "Papel auditor apagado", "Papel auditor não foi apagado", "Papel auditor pode não ter sido apagado")),
  "give": ("#/roles/release-manager", give, ("PUT", GIVEN), titles(
    "release-manager given to eli", "release-manager was not given to eli", "release-manager may not have been given to eli",
    "release-manager dado a eli", "release-manager não foi dado a eli", "release-manager pode não ter sido dado a eli")),
  "unbind": ("#/roles/release-manager", unbind, ("DELETE", f"{BINDINGS}/rm-payments"), titles(
    "release-manager removed from payments", "release-manager was not removed from payments", "release-manager may not have been removed from payments",
    "release-manager tirado de payments", "release-manager não foi tirado de payments", "release-manager pode não ter sido tirado de payments")),
}
FORMS = ("new", "edit", "give")
EACH = pytest.mark.parametrize("name", list(ACTS))
BOTH = pytest.mark.parametrize("size", [PHONE, DESK])


class Fails:
  """The answers of a stand by a write's start, since a Binding's name ends in a mark of what it gives: answer, given in the place
  of doing it; lost, done and then never answered; broken, done and then answered as told. None once cleared."""

  def __init__(self, stand):
    self.stand, self.answer, self.lost, self.broken = stand, {}, set(), {}
    wrote = stand.wrote

    def wrap(method, path, body):
      key = next((each for each in {*self.answer, *self.lost, *self.broken} if self.is_of(each, method, path)), None)
      if key in self.answer:
        stand.dropped.discard((method, path))
        return self.answer[key]
      done = wrote(method, path, body)
      if key in self.lost:
        stand.dropped.add((method, path))
      else:
        stand.dropped.discard((method, path))
      return self.broken.get(key, done)
    stand.wrote = wrap

  @staticmethod
  def is_of(key, method, path):
    return method == key[0] and path.startswith(key[1]) and "?" not in path


def the_stand():
  stand = roles.roles_stand()
  stand.fails = Fails(stand)
  return stand


def asked(opened, stand, name, size=DESK, language="en"):
  route, fill, _, _ = ACTS[name]
  page = roles.opened_on(opened, stand, size, route)
  if language != "en":
    page.evaluate(f"window.localStorage.setItem('nereus.language', '{language}')")
    page.reload()
    page.locator(f"html[lang={language}] #roles:not([hidden]) #roles-split:not([data-loading])").wait_for()
  return page, fill(page, language)


def send(box):
  box.locator('.nk-dialog-actions [data-act="ok"], .nk-sheet-actions [data-act="ok"]').click()


def sent(stand, name):
  return [body for method, path, body in stand.requests if Fails.is_of(ACTS[name][2], method, path)]


def typed(expect, box, name):
  """What was typed is still there."""
  if name == "give":
    expect(box.locator('input[name="user"]')).to_have_value("eli")
  elif name in FORMS:
    expect(box.locator(".role-rules .role-rule-exact").last).to_have_text("build:builds:list,get")
  else:
    expect(box).to_have_attribute("data-state", "ready")
  if name == "new":
    expect(box.locator('input[name="name"]')).to_have_value("shipper")


def cut(page, name):
  """The write never reaches the API; what is returned gives it back."""
  (method, path), pattern = ACTS[name][2], f"**{ACTS[name][2][1]}*"

  def route(each):
    if each.request.method == method and "dryRun" not in each.request.url:
      each.abort()
    else:
      each.fallback()
  page.route(pattern, route)
  return lambda: page.unroute(pattern, route)


def unread(page, name):
  """The object cannot be read once its write was sent (Edit reads it before); what is returned lets it be read again."""
  sent = []
  pattern = f"**{ACTS[name][2][1]}*"

  def route(each):
    if each.request.method == ACTS[name][2][0]:
      sent.append(each.request.url)
    if each.request.method == "GET" and sent:
      each.abort()
    else:
      each.fallback()
  page.route(pattern, route)
  return lambda: page.unroute(pattern, route)


def after(page, expect, name):
  """The screen under the green, once it went: the saved item, or the list without the one deleted."""
  size = DESK if at_a_desk(page) else PHONE
  if name == "new":
    expect(roles.allows(page, size)[1]).to_have_text(["build:builds:list,get"])
  elif name == "edit":
    expect(roles.allows(page, size)[1]).to_have_count(2)
  elif name == "delete":
    expect(roles.row(page, "auditor")).to_have_count(0)
    expect(roles.row(page, "release-manager")).to_be_visible()
  else:
    expect(roles.holders(page, size)).to_have_count(5 if name == "give" else 3)


@EACH
@BOTH
@pytest.mark.parametrize("language", ["en", "pt-BR"])
def test_each_action_fails_in_red_tries_again_and_ends_in_green_with_no_snack(still_page, name, size, language):
  opened, expect = still_page
  stand = the_stand()
  saved, failed, _ = ACTS[name][3][language]
  stand.fails.answer[ACTS[name][2]] = FAILED
  page, box = asked(opened, stand, name, size, language)
  send(box)
  red = covered(expect, box, "failed", failed)
  expect(red.locator("p").first).to_have_text(WHY[language])
  expect(red.locator("p")).to_have_count(2)
  expect(red.locator('[data-act="again"]')).to_be_focused()
  whole(expect, page, red)
  shot(page, f"roles-{name}-red-{language}", size)
  stand.fails.answer.clear()
  red.locator('[data-act="again"]').click()
  covered(expect, box, "saved", saved)
  shot(page, f"roles-{name}-green-{language}", size)
  expect(box).to_have_count(0)
  expect(page.locator(".nk-outcome-said[role=status]")).to_have_text(saved)
  expect(page.locator(".nk-snack")).to_have_count(0)
  after(page, expect, name)
  assert len(sent(stand, name)) == 2
  # The focus is on something of the screen, never lost on the page.
  org.until(page, "() => document.activeElement && document.activeElement !== document.body")


@EACH
@BOTH
@pytest.mark.parametrize("way", ["button", "Escape"])
def test_back_from_a_red_keeps_what_was_typed_and_the_focus_on_what_was_pressed(still_page, name, size, way):
  opened, expect = still_page
  stand = the_stand()
  stand.fails.answer[ACTS[name][2]] = FAILED
  page, box = asked(opened, stand, name, size)
  send(box)
  red = covered(expect, box, "failed", ACTS[name][3]["en"][1])
  if way == "button":
    red.locator('[data-act="form"]').click()
  else:
    page.keyboard.press("Escape")
  expect(box.locator(".nk-outcome")).to_have_count(0)
  typed(expect, box, name)
  expect(box.locator('[data-act="ok"]')).to_be_focused()
  expect(box.locator('[data-act="ok"]')).to_be_enabled()


@EACH
@pytest.mark.parametrize("language", ["en", "pt-BR"])
def test_a_sign_in_that_ended_leads_to_signing_in_again_with_nothing_lost(still_page, name, language):
  opened, expect = still_page
  stand = the_stand()
  stand.fails.answer[ACTS[name][2]] = outcomes.ENDED
  page, box = asked(opened, stand, name, DESK, language)
  outcomes.signs_in_again(page, expect, box, lambda: send(box), ACTS[name][3][language][1], language, name not in FORMS)
  typed(expect, box, name)


@EACH
@BOTH
def test_an_answer_that_never_came_claims_nothing_and_the_api_is_read_before_the_box_is_back(still_page, name, size):
  opened, expect = still_page
  stand = the_stand()
  page, box = asked(opened, stand, name, size)
  online = cut(page, name)
  send(box)
  red = covered(expect, box, "failed", ACTS[name][3]["en"][2])
  expect(red.locator("p")).to_have_text(["The connection dropped before the API answered.", CHECK])
  whole(expect, page, red)
  with page.expect_request(lambda request: request.method == "GET" and ACTS[name][2][1] in request.url):
    red.locator('[data-act="form"]').click()
  expect(box.locator(".nk-outcome")).to_have_count(0)
  typed(expect, box, name)
  if name in FORMS:
    expect(box.locator('.role-form > .nk-notice[role="alert"]')).to_have_text("It is not given yet." if name == "give" else "It is not saved yet.")
  online()
  send(box)
  covered(expect, box, "saved", ACTS[name][3]["en"][0])
  assert len(sent(stand, name)) == 1


@EACH
@pytest.mark.parametrize("way", ["again", "form"])
def test_a_write_done_with_its_answer_lost_turns_green_and_is_sent_once(still_page, name, way):
  opened, expect = still_page
  stand = the_stand()
  stand.fails.lost.add(ACTS[name][2])
  page, box = asked(opened, stand, name)
  readable = unread(page, name)
  send(box)
  red = covered(expect, box, "failed", ACTS[name][3]["en"][2])
  # Nothing is sent again while it cannot be read.
  red = next_red(expect, box, lambda: red.locator('[data-act="again"]').click(), ACTS[name][3]["en"][2])
  expect(red.locator("p")).to_have_text([UNREAD, CHECK])
  assert len(sent(stand, name)) == 1
  readable()
  red.locator(f'[data-act="{way}"]').click()
  covered(expect, box, "saved", ACTS[name][3]["en"][0])
  expect(box).to_have_count(0)
  after(page, expect, name)
  assert len(sent(stand, name)) == 1


@pytest.mark.parametrize("name", FORMS)
def test_a_save_whose_answer_was_lost_is_read_by_itself_and_ends_in_green(still_page, name):
  opened, expect = still_page
  stand = the_stand()
  stand.fails.lost.add(ACTS[name][2])
  page, box = asked(opened, stand, name)
  send(box)
  covered(expect, box, "saved", ACTS[name][3]["en"][0])
  assert len(sent(stand, name)) == 1


@pytest.mark.parametrize("name", ["new", "give"])
def test_a_create_an_approval_holds_is_told_after_its_answer_was_lost(still_page, name):
  opened, expect = still_page
  stand = the_stand()
  kind, items = (ROLES, stand.roles) if name == "new" else (BINDINGS, stand.bindings)
  roles.held_by_gate(stand, kind, items)
  page, box = asked(opened, stand, name)
  readable = unread(page, name)
  stand.after = lambda method, path: stand.dropped.add((method, path)) if Fails.is_of(ACTS[name][2], method, path) else None
  send(box)
  red = covered(expect, box, "failed", ACTS[name][3]["en"][2])
  readable()
  red.locator('[data-act="again"]').click()
  expect(page.locator(".nk-snack")).to_contain_text("Role shipper waits for approval" if name == "new" else "release-manager waits for approval: eli")
  expect(box).to_have_count(0)
  expect(page.locator(".nk-outcome")).to_have_count(0)
  assert len(sent(stand, name)) == 1


@EACH
def test_a_write_refused_since_it_is_not_approved_is_neither_green_nor_red(still_page, name):
  opened, expect = still_page
  stand = the_stand()
  stand.fails.answer[ACTS[name][2]] = roles.refused(409, "Held", "it takes no change before it is approved")
  page, box = asked(opened, stand, name)
  send(box)
  expect(box.locator('.nk-notice[role="alert"]:not([hidden])')).to_have_text("It is not approved, so it takes no change.")
  expect(page.locator(".nk-outcome")).to_have_count(0)
  typed(expect, box, name)


def test_the_name_chosen_after_a_lost_create_is_made_only_once_the_first_is_told(still_page):
  opened, expect = still_page
  stand = the_stand()
  stand.fails.lost.add(ACTS["new"][2])
  page, box = asked(opened, stand, "new")
  readable = unread(page, "new")
  send(box)
  red = covered(expect, box, "failed", ACTS["new"][3]["en"][2])
  red.locator('[data-act="form"]').click()
  expect(box.locator('.role-form > .nk-notice[role="alert"]')).to_have_text(UNREAD)
  readable()
  box.locator('input[name="name"]').fill("packer")
  send(box)
  expect(box.locator('.role-form > .nk-notice[role="alert"]')).to_have_text("Role shipper was created by the try before this one. Save again to create this one too.")
  send(box)
  covered(expect, box, "saved", "Role packer created")


def test_the_rules_chosen_after_a_lost_save_win_even_when_they_are_those_it_opened_with(still_page):
  opened, expect = still_page
  stand = the_stand()
  stand.fails.lost.add(ACTS["edit"][2])
  page, box = asked(opened, stand, "edit")
  readable = unread(page, "edit")
  send(box)
  red = covered(expect, box, "failed", ACTS["edit"][3]["en"][2])
  red.locator('[data-act="form"]').click()
  expect(box.locator('.role-form > .nk-notice[role="alert"]')).to_have_text(UNREAD)
  readable()
  stand.fails.lost.clear()
  box.get_by_role("button", name="Remove the rule: See Builds.").click()
  expect(box.locator('[data-act="ok"]')).to_be_enabled()
  send(box)
  covered(expect, box, "saved", ACTS["edit"][3]["en"][0])
  assert [len(body["spec"]["rules"]) for body in sent(stand, "edit")] == [2, 1]


@pytest.mark.parametrize("name", ["delete", "unbind"])
@pytest.mark.parametrize("way", ["again", "form"])
def test_one_made_again_under_the_name_is_never_deleted_by_a_retry(still_page, name, way):
  opened, expect = still_page
  stand = the_stand()
  page, box = asked(opened, stand, name)
  online = cut(page, name)
  send(box)
  red = covered(expect, box, "failed", ACTS[name][3]["en"][2])
  items, one = (stand.roles, "auditor") if name == "delete" else (stand.bindings, "rm-payments")
  next(each for each in items if each["metadata"]["name"] == one)["metadata"]["uid"] = "uid-another"
  stand.publish()
  online()
  red.locator(f'[data-act="{way}"]').click()
  # Another is there now, which stays: the green never says that it is gone.
  covered(expect, box, "saved", "Role auditor was deleted, then created again" if name == "delete" else "release-manager was removed from payments, then given again")
  expect(box).to_have_count(0)
  # Its screen is still the one open (#4687: an item takes the place of the table).
  expect(page.locator("#app-title", has_text="auditor") if name == "delete" else roles.holder(page, "rm-payments", DESK)[0]).to_be_visible()
  assert sent(stand, name) == []


@pytest.mark.parametrize("name", ["delete", "unbind"])
@pytest.mark.parametrize("answer, gone", [(roles.refused(404, "NotFound"), True), ((404, {}), False)], ids=["the API's", "a proxy's"])
def test_only_the_api_s_own_not_found_says_already_gone(still_page, name, answer, gone):
  opened, expect = still_page
  stand = the_stand()
  stand.fails.answer[ACTS[name][2]] = answer
  page, box = asked(opened, stand, name)
  send(box)
  if gone:
    covered(expect, box, "saved", "Role auditor was already deleted" if name == "delete" else "release-manager was already removed from payments")
  else:
    covered(expect, box, "failed", ACTS[name][3]["en"][1])


def test_a_role_given_meanwhile_says_who_has_it_neither_green_nor_red(still_page):
  opened, expect = still_page
  stand = the_stand()
  page, box = asked(opened, stand, "delete")
  stand.bindings.append(roles.binding("late", "auditor", user="bruno"))
  stand.publish()
  send(box)
  expect(box).to_have_attribute("data-state", "held")
  expect(box.locator(".project-delete-name")).to_have_text(["bruno"])
  expect(page.locator(".nk-outcome")).to_have_count(0)


# ---- What an answer does not say for sure.
@EACH
@DOUBTS
@pytest.mark.parametrize("way", ["again", "form"])
def test_a_write_done_and_then_answered_with_a_failure_is_never_said_not_to_be_done(still_page, name, way, answer, why):
  opened, expect = still_page
  stand = the_stand()
  stand.fails.broken[ACTS[name][2]] = answer
  page, box = asked(opened, stand, name)
  readable = unread(page, name)
  send(box)
  red = covered(expect, box, "failed", ACTS[name][3]["en"][2])
  expect(red.locator("p")).to_have_text([why, CHECK])
  readable()
  red.locator(f'[data-act="{way}"]').click()
  covered(expect, box, "saved", ACTS[name][3]["en"][0])
  assert len(sent(stand, name)) == 1


@EACH
@DOUBTS
def test_a_write_never_done_and_answered_with_a_failure_is_read_and_sent_again(still_page, name, answer, why):
  opened, expect = still_page
  stand = the_stand()
  stand.fails.answer[ACTS[name][2]] = answer
  page, box = asked(opened, stand, name)
  send(box)
  red = covered(expect, box, "failed", ACTS[name][3]["en"][2])
  expect(red.locator("p")).to_have_text([why, CHECK])
  stand.fails.answer.clear()
  with page.expect_request(lambda request: request.method == "GET" and ACTS[name][2][1] in request.url):
    red.locator('[data-act="again"]').click()
  covered(expect, box, "saved", ACTS[name][3]["en"][0])
  assert len(sent(stand, name)) == 2


def test_the_last_administrator_who_stays_is_a_sure_no(still_page):
  opened, expect = still_page
  stand = the_stand()
  stand.fails.answer[ACTS["unbind"][2]] = (409, {"error": {"code": "Refused", "message": roles.LAST, "lastAdministrator": "only"}})
  _, box = asked(opened, stand, "unbind")
  send(box)
  red = covered(expect, box, "failed", ACTS["unbind"][3]["en"][1])
  expect(red.locator("p").first).to_have_text("The last administrator stays: make somebody else one first.")


@pytest.mark.parametrize("name", ["new", "give"])
def test_a_held_create_whose_answer_was_lost_is_told_as_waiting_once_another_is_chosen(still_page, name):
  opened, expect = still_page
  stand = the_stand()
  roles.held_by_gate(stand, *((ROLES, stand.roles) if name == "new" else (BINDINGS, stand.bindings)))
  page, box = asked(opened, stand, name)
  readable = unread(page, name)
  stand.after = lambda method, path: stand.dropped.add((method, path)) if Fails.is_of(ACTS[name][2], method, path) else None
  send(box)
  covered(expect, box, "failed", ACTS[name][3]["en"][2]).locator('[data-act="form"]').click()
  expect(box.locator(".nk-outcome")).to_have_count(0)
  readable()
  box.locator(f'input[name="{"name" if name == "new" else "user"}"]').fill("ana")
  send(box)
  expect(box.locator('.role-form > .nk-notice[role="alert"]')).to_have_text(
    "Role shipper was asked for by the try before this one, and waits for approval. Save again to create this one too." if name == "new"
    else "release-manager was asked for eli by the try before this one, and waits for approval. Give again to give this one too.")
  assert len(sent(stand, name)) == 1


def test_a_change_refused_over_the_role_a_lost_create_made_never_says_it_was_not_created(still_page):
  opened, expect = still_page
  stand = the_stand()
  stand.fails.lost.add(ACTS["new"][2])
  page, box = asked(opened, stand, "new")
  readable = unread(page, "new")
  send(box)
  covered(expect, box, "failed", ACTS["new"][3]["en"][2]).locator('[data-act="form"]').click()
  expect(box.locator(".nk-outcome")).to_have_count(0)
  readable()
  stand.fails.answer[ACTS["new"][2]] = roles.refused(403, "Forbidden", roles.MORE)
  roles.add_rule(page, "release", ["releases"], ["create"])
  send(box)
  red = covered(expect, box, "failed", "Role shipper was created, without the last change")
  red.locator('[data-act="form"]').click()
  expect(box.locator('.role-form > .nk-notice[role="alert"]')).to_have_text("Role shipper was created by the try before this one, without the last change.")


def test_who_left_the_screen_while_it_saved_is_not_brought_back(still_page):
  opened, expect = still_page
  stand = the_stand()
  page, box = asked(opened, stand, "new")
  gate = stand.gates[ACTS["new"][2]] = threading.Event()
  with page.expect_request(lambda request: request.method == "PUT"):
    send(box)
  page.evaluate("() => { window.location.hash = '#/teams'; }")
  expect(page.locator("#teams")).to_be_visible()
  gate.set()
  covered(expect, box, "saved", "Role shipper created")
  expect(box).to_have_count(0)
  page.wait_for_load_state("networkidle")
  expect(page).to_have_url(re.compile("#/teams"))


@pytest.mark.parametrize("status, why", [
  (403, "You may not do this: ask an administrator."), (429, "Too many requests: wait a moment and try again."), (503, "The role could not be read, so nothing changed."),
])
def test_a_read_refused_before_the_save_names_its_reason(still_page, status, why):
  opened, expect = still_page
  stand = the_stand()
  page, box = asked(opened, stand, "edit")
  stand.reads[f"{ROLES}/auditor"] = roles.refused(status, "Refusal", "x")
  send(box)
  red = covered(expect, box, "failed", ACTS["edit"][3]["en"][1])
  expect(red.locator("p").first).to_have_text(why)
  assert sent(stand, "edit") == []


# ---- Remove access on a team's Access tab.
ACCESS = "/v1/authorization/bindings/payments-leads"


def access(opened, size):
  """The Teams' stand with a Binding the person may delete, asked about in the dialog."""
  teams = outcomes.teams
  stand = teams.Stand()
  stand.can[("delete", "bindings", outcomes.PAY)] = (200, {"allowed": True})
  wrote = stand.wrote

  def answer(method, path, body):
    if method == "DELETE" and path == f"{ACCESS}?dryRun=true":
      return 200, {"result": "dryRun", "existed": True}
    if method == "DELETE" and path == ACCESS:
      items = stand.reads["/v1/authorization/bindings"][1]["items"]
      stand.reads["/v1/authorization/bindings"] = (200, {"items": [each for each in items if each["metadata"]["name"] != "payments-leads"]})
      stand.reads[ACCESS] = roles.refused(404, "NotFound")
      return 200, {"result": "deleted", "existed": True}
    return wrote(method, path, body)
  stand.wrote = answer
  found = next(each for each in stand.reads["/v1/authorization/bindings"][1]["items"] if each["metadata"]["name"] == "payments-leads")
  stand.reads[ACCESS] = (200, {"object": found})
  page = teams.opened_on(opened, stand, size, "#/teams/access")
  page.locator('#teams-rows .nk-swipe[data-key="payments-leads"] .nk-swipe-act[data-id="delete"]').wait_for(state="attached")
  page.locator('#teams-rows [data-kind="binding"][data-id="payments-leads"]').focus()
  page.keyboard.press("Shift+F10")
  page.locator('.nk-menu [role="menuitem"]', has_text="Remove access").click()
  return stand, page, ready(page)


@BOTH
def test_an_access_of_a_team_ends_in_red_then_in_green_off_the_list(still_page, size):
  opened, expect = still_page
  stand, page, box = access(opened, size)
  stand.answers[("DELETE", ACCESS)] = FAILED
  send(box)
  red = covered(expect, box, "failed", "team-lead was not removed from tech-lead of payments")
  expect(red.locator("p").first).to_have_text(WHY["en"])
  whole(expect, page, red)
  stand.answers.clear()
  red.locator('[data-act="again"]').click()
  covered(expect, box, "saved", "team-lead removed from tech-lead of payments")
  expect(page.locator('#teams-rows [data-id="payments-leads"]')).to_have_count(0)
  expect(box).to_have_count(0)
  expect(page.locator(".nk-snack")).to_have_count(0)
  org.until(page, "() => document.activeElement && document.activeElement !== document.body")


def test_an_access_of_a_team_whose_answer_was_lost_is_read_and_removed_once(still_page):
  opened, expect = still_page
  stand, page, box = access(opened, PHONE)
  stand.dropped.add(("DELETE", ACCESS))
  send(box)
  red = covered(expect, box, "failed", "team-lead may not have been removed from tech-lead of payments")
  red.locator('[data-act="again"]').click()
  covered(expect, box, "saved", "team-lead removed from tech-lead of payments")
  assert len([each for each in stand.requests if each[:2] == ("DELETE", ACCESS)]) == 1


@pytest.mark.parametrize("name", ["new", "give"])
def test_a_hold_whose_approval_nobody_knows_is_never_said_to_wait(still_page, name):
  opened, expect = still_page
  stand = the_stand()
  stand.fails.answer[ACTS[name][2]] = (200, {"result": "created", "held": {"approval": "apr-2", "written": None, "reason": "ApprovalUnknown"}})
  page, box = asked(opened, stand, name)
  send(box)
  expect(page.locator(".nk-snack[data-refused] p").first).to_have_text(f"It is not known whether {'shipper' if name == 'new' else 'release-manager'} waits for approval")
  expect(page.locator(".nk-snack[data-refused] p").last).to_contain_text("delete it and create it again." if name == "new" else "remove the access and give it again.")
  expect(box).to_have_count(0)
