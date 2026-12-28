"""The writes of the Users screen end in the outcome animation (#4472), in the real portal on the Users' stand-in API: New user,
Edit profile, Edit teams and Delete end green onto what was saved, or red with why, the next step and what was typed kept; an
answer that never came claims nothing, sends nothing again before the API is read, never calls other values saved and never
touches a User somebody else made again; a write an approval holds says that it waits; a sign-in that ended leads to signing in;
one's own access that ends with the write leads to one's own profile. Phone and desktop, English and Portuguese. Skips when
there is no browser."""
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


users = load("outcome_users", HERE / "test_users_browser.py")
teams = load("outcome_users_teams", HERE / "test_teams_outcome_browser.py")
still_page, org = users.still_page, users.org
USERS, MEMBERS, ADMINS, PAYMENTS, CHECKOUT = users.USERS, users.MEMBERS, users.ADMINS, users.PAYMENTS, users.CHECKOUT
PHONE, DESK = users.PHONE, users.DESK
covered, whole, shot, next_red = teams.covered, teams.whole, teams.shot, teams.next_red
# Answered before anything is written (onboard.js, sure): any other 5xx may have been written (#4546).
FAILED = (503, {"error": {"code": "AuditUnavailable", "message": "The API failed to write it."}})
HELD = (200, {"result": "created", "held": {"gate": "users", "approval": "a-1"}})
WHY = {"en": "The API failed: try again.", "pt-BR": "A API falhou: tente de novo."}


def edit_profile(page):
  page.locator('#users-profile [data-role="profile"]').click()
  box = page.locator(".nk-sheet")
  box.locator('input[name="email"]').fill("bruno.lima@example.com")
  return box


def edit_teams(page):
  page.locator('#users-teams [data-role="teams"]').click()
  box = page.locator(".nk-sheet")
  box.locator(f'[data-pick="add"][data-team="{CHECKOUT}"]').click()
  return box


def new_user(page):
  users.new_user(page)
  box = page.locator(".env-wiz")
  box.locator('input[name="handle"]').fill("ana")
  box.locator('input[name="email"]').fill("ana@example.com")
  box.locator('[data-act="next"]').click()
  box.locator('[data-act="next"]').click()
  return box


def delete(page):
  users.item_act(page, "delete")
  box = page.locator(".project-delete")
  box.locator('input[name="confirm-name"]').fill("bruno")
  return box


def titles(name, en, pt):
  return {"en": [each.format(name) for each in en], "pt-BR": [each.format(name) for each in pt]}


SAVED = titles("bruno", ("{} saved", "{} was not saved", "{} may not have been saved"), ("{} salvo", "{} não foi salvo", "{} pode não ter sido salvo"))
ACTS = {
  "edit-profile": ("#/users/bruno", edit_profile, ("PATCH", f"{USERS}/bruno"), SAVED),
  "edit-teams": ("#/users/bruno", edit_teams, ("PUT", f"{MEMBERS}/{CHECKOUT}.bruno"), SAVED),
  "new-user": ("#/users", new_user, ("PUT", f"{USERS}/ana"), titles("ana", ("{} created", "{} was not created", "{} may not have been created"), ("{} criado", "{} não foi criado", "{} pode não ter sido criado"))),
  "delete": ("#/users/bruno", delete, ("DELETE", f"{USERS}/bruno"), titles("bruno", ("{} deleted", "{} was not deleted", "{} may not have been deleted"), ("{} apagado", "{} não foi apagado", "{} pode não ter sido apagado"))),
}
# What each reads to know what became of a write.
READS = {"edit-profile": f"{USERS}/bruno", "edit-teams": MEMBERS, "new-user": f"{USERS}/ana", "delete": f"{USERS}/bruno"}
EACH = pytest.mark.parametrize("name", list(ACTS))
BOTH = pytest.mark.parametrize("size", [PHONE, DESK])


def the_stand():
  """The Users' stand, each User with a uid, and a missing one answered as the API does."""
  stand = users.users_stand()
  for each in stand.users:
    each["metadata"]["uid"] = f"uid-{each['metadata']['name']}"
  stand.reads[f"{USERS}/ana"] = (404, {"error": {"code": "NotFound", "message": "core/users/ana does not exist"}})
  publish, wrote = stand.publish, stand.wrote

  def answer(method, path, body):
    done = wrote(method, path, body)
    if method == "DELETE" and path == f"{USERS}/bruno":
      stand.reads[path] = (404, {"error": {"code": "NotFound", "message": "core/users/bruno does not exist"}})
    return done

  stand.wrote = answer
  publish()
  return stand


def asked(opened, stand, name, size=DESK, language="en"):
  route, fill, _, _ = ACTS[name]
  page = users.opened_on(opened, stand, size, route=route)
  if language != "en":
    page.evaluate(f"window.localStorage.setItem('nereus.language', '{language}')")
    page.reload()
    page.locator(f"html[lang={language}]").wait_for(state="attached")
    page.locator("#users-split:not([data-loading])").wait_for()
    page.locator("#users-rows [data-kind=user]").first.wait_for(state="attached")
  return page, fill(page)


def send(box):
  box.locator('.nk-dialog-actions [data-act="ok"], .nk-sheet-actions [data-act="ok"], .env-wiz-foot [data-act="next"]').click()


def sent(stand, name):
  return stand.sent(*ACTS[name][2])


def typed(expect, box, name):
  """What was typed is still there."""
  if name == "edit-profile":
    expect(box.locator('input[name="email"]')).to_have_value("bruno.lima@example.com")
  elif name == "edit-teams":
    expect(box.locator(f'[data-pick="drop"][data-team="{CHECKOUT}"]')).to_be_visible()
  elif name == "delete":
    expect(box.locator('input[name="confirm-name"]')).to_have_value("bruno")
  else:
    expect(box.locator(".env-rv-cards")).to_contain_text("ana@example.com")


def cut(page, write):
  """The write never reaches the API; what is returned gives it back."""
  method, path = write

  def route(each):
    if each.request.method == method:
      each.abort()
    else:
      each.fallback()
  page.route(f"**{path}", route)
  return lambda: page.unroute(f"**{path}", route)


@EACH
@BOTH
@pytest.mark.parametrize("language", ["en", "pt-BR"])
def test_each_action_fails_in_red_tries_again_and_ends_in_green_with_no_snack(still_page, name, size, language):
  opened, expect = still_page
  stand = the_stand()
  saved, failed, _ = ACTS[name][3][language]
  stand.answers[ACTS[name][2]] = FAILED
  page, box = asked(opened, stand, name, size, language)
  send(box)
  red = covered(expect, box, "failed", failed)
  expect(red.locator("p").first).to_have_text(("checkout: " if name == "edit-teams" else "") + WHY[language])
  expect(red.locator('[data-act="again"]')).to_be_focused()
  whole(expect, page, red)
  shot(page, f"users-{name}-red-{language}", size)
  del stand.answers[ACTS[name][2]]
  red.locator('[data-act="again"]').click()
  covered(expect, box, "saved", saved)
  shot(page, f"users-{name}-green-{language}", size)
  expect(box).to_have_count(0)
  expect(page.locator(".nk-outcome-said[role=status]")).to_have_text(saved)
  expect(page.locator(".nk-snack")).to_have_count(0)
  assert len(sent(stand, name)) == 2
  # The focus is on something of the screen, never lost on the page.
  org.until(page, "() => document.activeElement && document.activeElement !== document.body")
  if name == "new-user":
    expect(page.locator("#users-name")).to_have_text("ana")
  if name == "delete":
    expect(page.locator('#users-rows [data-id="bruno"].nk-pane-row')).to_have_count(0)


@EACH
@BOTH
@pytest.mark.parametrize("way", ["button", "Escape", "address"])
def test_back_from_a_red_keeps_what_was_typed(still_page, name, size, way):
  opened, expect = still_page
  stand = the_stand()
  stand.answers[ACTS[name][2]] = FAILED
  page, box = asked(opened, stand, name, size)
  send(box)
  red = covered(expect, box, "failed", ACTS[name][3]["en"][1])
  if way == "button":
    red.locator('[data-act="form"]').click()
  elif way == "Escape":
    page.keyboard.press("Escape")
  else:
    page.evaluate("() => { window.location.hash = '#/teams'; }")
  expect(box.locator(".nk-outcome")).to_have_count(0)
  if way == "address" and name == "delete":
    return
  typed(expect, box, name)
  org.until(page, "() => document.activeElement.closest('dialog')")


@EACH
@pytest.mark.parametrize("language", ["en", "pt-BR"])
def test_a_sign_in_that_ended_leads_to_signing_in_again_with_nothing_lost(still_page, name, language):
  opened, expect = still_page
  stand = the_stand()
  stand.answers[ACTS[name][2]] = teams.ENDED
  page, box = asked(opened, stand, name, DESK, language)
  teams.signs_in_again(page, expect, box, lambda: send(box), ACTS[name][3][language][1], language, name == "delete")
  typed(expect, box, name)


@EACH
@BOTH
def test_an_answer_that_never_came_claims_nothing_and_the_api_is_read_before_the_box_is_back(still_page, name, size):
  opened, expect = still_page
  stand = the_stand()
  page, box = asked(opened, stand, name, size)
  online = cut(page, ACTS[name][2])
  send(box)
  red = covered(expect, box, "failed", ACTS[name][3]["en"][2])
  expect(red.locator("p").last).to_have_text("Check the list before you delete again." if name == "remove" else "Check the list before you try again.")
  with page.expect_request(lambda request: request.method in ("GET", "DELETE") and READS[name] in request.url):
    red.locator('[data-act="form"]').click()
  expect(box.locator(".nk-outcome")).to_have_count(0)
  typed(expect, box, name)
  if name != "delete":
    expect(box.locator('.nk-notice[role="alert"]:not([hidden]), .env-wiz-error:not(:empty)')).to_have_text("ana does not exist yet." if name == "new-user" else "It is not saved yet.")
  online()
  send(box)
  covered(expect, box, "saved", ACTS[name][3]["en"][0])
  assert len(sent(stand, name)) == 1


@EACH
@pytest.mark.parametrize("how", ["dropped", "unknown"])
@pytest.mark.parametrize("way", ["again", "form"])
def test_a_write_done_with_its_answer_lost_turns_green_and_is_sent_once(still_page, name, way, how):
  opened, expect = still_page
  stand = the_stand()
  getattr(stand, how).add(ACTS[name][2])
  page, box = asked(opened, stand, name)
  # New user reads by itself what became of its create: not while the API cannot be read.
  gate = f"**{READS[name]}"
  # An edit reads before it writes too (#4545): that read goes through.
  page.route(gate, lambda route: route.abort() if route.request.method == "GET" and (name != "edit-profile" or sent(stand, name)) else route.fallback())
  send(box)
  red = covered(expect, box, "failed", ACTS[name][3]["en"][2])
  # Nothing is sent again while it cannot be read.
  red = next_red(expect, box, lambda: red.locator('[data-act="again"]').click(), ACTS[name][3]["en"][2])
  assert len(sent(stand, name)) == 1
  page.unroute(gate)
  red.locator(f'[data-act="{way}"]').click()
  covered(expect, box, "saved", ACTS[name][3]["en"][0])
  expect(box).to_have_count(0)
  assert len(sent(stand, name)) == 1


@EACH
@pytest.mark.parametrize("answer", [HELD, (409, {"error": {"code": "Held", "message": "it waits"}})], ids=["held", "waits already"])
def test_a_write_an_approval_holds_is_neither_green_nor_red(still_page, name, answer):
  opened, expect = still_page
  stand = the_stand()
  stand.answers[ACTS[name][2]] = answer
  page, box = asked(opened, stand, name)
  send(box)
  expect(page.locator('.nk-snack, .nk-notice[role="alert"]:not([hidden]), .env-wiz-error:not(:empty), .project-delete .nk-notice:not([hidden])').filter(visible=True).first).to_contain_text(
    "waits for an approval: nothing changes before it is given.")
  expect(page.locator(".nk-outcome")).to_have_count(0)


def test_an_e_mail_saved_with_its_answer_lost_is_no_green_for_the_one_typed_since(still_page):
  opened, expect = still_page
  stand = the_stand()
  stand.dropped.add(ACTS["edit-profile"][2])
  page, box = asked(opened, stand, "edit-profile")
  # The read before the write goes through (#4545), none after it.
  page.route(f"**{USERS}/bruno", lambda route: route.abort() if route.request.method == "GET" and sent(stand, "edit-profile") else route.fallback())
  send(box)
  red = covered(expect, box, "failed", "bruno may not have been saved")
  # The API holds the first e-mail: Back reads it and turns green; another one typed is another Save.
  red.locator('[data-act="form"]').click()
  expect(box.get_by_role("alert").first).to_have_text("It could not be read, so it is not known whether it was done.")
  page.unroute(f"**{USERS}/bruno")
  # The opening e-mail typed back is a change now.
  box.locator('input[name="email"]').fill("bruno@example.com")
  stand.dropped.clear()
  send(box)
  covered(expect, box, "saved", "bruno saved")
  assert [body["spec"]["email"] for body in sent(stand, "edit-profile")] == ["bruno.lima@example.com", "bruno@example.com"]


def test_a_user_made_with_another_e_mail_is_never_said_to_be_the_one_typed_now(still_page):
  opened, expect = still_page
  stand = the_stand()
  page, box = asked(opened, stand, "new-user")
  online = cut(page, ACTS["new-user"][2])
  send(box)
  red = covered(expect, box, "failed", "ana may not have been created")
  stand.users.append(users.person("ana", email="somebody@example.com"))
  stand.publish()
  online()
  red.locator('[data-act="again"]').click()
  expect(box.locator(".nk-outcome")).to_have_count(0)
  expect(box).to_contain_text("ana is taken: a handle names one User.")
  assert sent(stand, "new-user") == []


@pytest.mark.parametrize("name", ["edit-profile", "delete"])
@pytest.mark.parametrize("way", ["again", "form"])
def test_a_user_somebody_made_again_under_the_handle_is_never_touched_by_a_retry(still_page, name, way):
  opened, expect = still_page
  stand = the_stand()
  page, box = asked(opened, stand, name)
  online = cut(page, ACTS[name][2])
  send(box)
  red = covered(expect, box, "failed", ACTS[name][3]["en"][2])
  other = users.person("bruno", created=org.NOW)
  other["metadata"]["uid"] = "uid-another"
  stand.users = [other if each["metadata"]["name"] == "bruno" else each for each in stand.users]
  stand.reads[f"{USERS}/bruno"] = (200, {"object": other})
  online()
  red.locator(f'[data-act="{way}"]').click()
  if name == "delete":
    covered(expect, box, "saved", "bruno deleted")
  elif way == "again":
    red = box.locator('.nk-outcome[data-kind="failed"]:not([inert])')
    expect(red).to_have_accessible_name("bruno was not saved")
    expect(red.locator("p")).to_have_text(["It no longer exists: refresh the list."])
  else:
    expect(box.get_by_role("alert").first).to_have_text("It no longer exists: refresh the list.")
  assert sent(stand, name) == []


def test_a_team_given_back_after_a_lost_change_is_not_taken_out_again(still_page):
  opened, expect = still_page
  stand = the_stand()
  page = users.opened_on(opened, stand, DESK, route="#/users/bruno")
  page.locator('#users-teams [data-role="teams"]').click()
  box = page.locator(".nk-sheet")
  box.locator(f'[data-pick="drop"][data-team="{PAYMENTS}"]').click()
  online = cut(page, ("DELETE", f"{MEMBERS}/{PAYMENTS}.bruno"))
  send(box)
  red = covered(expect, box, "failed", "bruno may not have been saved")
  # Removed, and given back by somebody else; and put in another team meanwhile.
  stand.members[PAYMENTS] = [*[each for each in stand.members[PAYMENTS] if each["spec"]["user"] != "bruno"],
                             {**org.member(PAYMENTS, "bruno"), "metadata": {"name": f"{PAYMENTS}.bruno", "uid": "another"}}]
  stand.members.setdefault(CHECKOUT, []).append(org.member(CHECKOUT, "bruno"))
  stand.publish()
  online()
  red.locator('[data-act="again"]').click()
  covered(expect, box, "saved", "bruno saved")
  assert not [at for method, at, _ in users.writes(stand) if method == "DELETE"]


def teams_sheet(opened, stand):
  page = users.opened_on(opened, stand, DESK, route="#/users/bruno")
  page.locator('#users-teams [data-role="teams"]').click()
  return page, page.locator(".nk-sheet")


def pick(box, kind, team):
  box.locator(f'[data-pick="{kind}"][data-team="{team}"]').click()


def teams_of(stand, user):
  return {team for team, members in stand.members.items() if any(each["spec"]["user"] == user for each in members)}


def lost_and_unread(page, expect, stand, box, write):
  """The change lands, its answer is lost, and the teams cannot be read on the way back to the form."""
  stand.dropped.add(write)
  page.route(f"**{MEMBERS}", lambda route: route.abort())
  send(box)
  covered(expect, box, "failed", "bruno may not have been saved").locator('[data-act="form"]').click()
  expect(box.locator(".nk-outcome")).to_have_count(0)
  page.unroute(f"**{MEMBERS}")
  stand.dropped.clear()


@pytest.mark.parametrize("more", [True, False], ids=["with another change", "alone"])
def test_a_team_added_with_its_answer_lost_and_then_removed_is_left(still_page, more):
  opened, expect = still_page
  stand = the_stand()
  page, box = teams_sheet(opened, stand)
  before = teams_of(stand, "bruno")
  pick(box, "add", CHECKOUT)
  lost_and_unread(page, expect, stand, box, ("PUT", f"{MEMBERS}/{CHECKOUT}.bruno"))
  pick(box, "drop", CHECKOUT)
  if more:
    pick(box, "add", ADMINS)
  expect(box.locator('[data-act="ok"]')).to_be_enabled()
  send(box)
  covered(expect, box, "saved", "bruno saved")
  assert teams_of(stand, "bruno") == (before | {ADMINS} if more else before)


@pytest.mark.parametrize("more", [True, False], ids=["with another change", "alone"])
def test_a_team_removed_with_its_answer_lost_and_then_kept_is_joined_again(still_page, more):
  opened, expect = still_page
  stand = the_stand()
  page, box = teams_sheet(opened, stand)
  before = teams_of(stand, "bruno")
  pick(box, "drop", PAYMENTS)
  lost_and_unread(page, expect, stand, box, ("DELETE", f"{MEMBERS}/{PAYMENTS}.bruno"))
  pick(box, "keep", PAYMENTS)
  if more:
    pick(box, "add", ADMINS)
  expect(box.locator('[data-act="ok"]')).to_be_enabled()
  send(box)
  covered(expect, box, "saved", "bruno saved")
  assert teams_of(stand, "bruno") == (before | {ADMINS} if more else before)


def test_a_team_that_lands_after_it_was_read_as_missing_is_still_left(still_page):
  opened, expect = still_page
  stand = the_stand()
  write = ("PUT", f"{MEMBERS}/{CHECKOUT}.bruno")
  stand.answers[write] = (502, {})
  page, box = teams_sheet(opened, stand)
  before = teams_of(stand, "bruno")
  pick(box, "add", CHECKOUT)
  send(box)
  covered(expect, box, "failed", "bruno may not have been saved").locator('[data-act="form"]').click()
  expect(box.locator(".nk-outcome")).to_have_count(0)
  # The read of the way back did not have it; it lands only now.
  stand.members[CHECKOUT].append(org.member(CHECKOUT, "bruno"))
  stand.publish()
  pick(box, "drop", CHECKOUT)
  send(box)
  covered(expect, box, "saved", "bruno saved")
  assert teams_of(stand, "bruno") == before


def test_a_new_users_team_that_lands_after_it_was_read_as_missing_is_still_left(still_page):
  opened, expect = still_page
  stand = the_stand()
  stand.answers[("PUT", f"{MEMBERS}/{CHECKOUT}.ana")] = (502, {})
  page = users.opened_on(opened, stand, DESK)
  users.new_user(page)
  users.wizard_to_review(page, teams=[CHECKOUT])
  box = page.locator(".env-wiz")
  send(box)
  covered(expect, box, "failed", "ana was created, but may not have joined checkout").locator('[data-act="form"]').click()
  expect(box.locator(".nk-outcome")).to_have_count(0)
  stand.members[CHECKOUT].append(org.member(CHECKOUT, "ana"))
  stand.publish()
  pick(box, "drop", CHECKOUT)
  send(box)
  send(box)
  covered(expect, box, "saved", "ana created")
  assert teams_of(stand, "ana") == set()


@pytest.mark.parametrize("fails", [True, False], ids=["the other fails first", "the other is done at once"])
def test_a_team_that_waits_is_said_after_the_green_of_the_others(still_page, fails):
  opened, expect = still_page
  stand = the_stand()
  other = ("PUT", f"{MEMBERS}/{ADMINS}.bruno")
  stand.answers[("PUT", f"{MEMBERS}/{CHECKOUT}.bruno")] = HELD
  if fails:
    stand.answers[other] = FAILED
  page, box = teams_sheet(opened, stand)
  pick(box, "add", CHECKOUT)
  pick(box, "add", ADMINS)
  send(box)
  if fails:
    # What waits is not done: nothing was saved yet.
    red = covered(expect, box, "failed", "bruno was not saved")
    del stand.answers[other]
    red.locator('[data-act="again"]').click()
  covered(expect, box, "saved", "bruno saved")
  expect(box).to_have_count(0)
  expect(page.locator(".nk-snack .nk-snack-text")).to_have_text("bruno joins checkout once it is approved.")
  assert len(stand.sent("PUT", f"{MEMBERS}/{CHECKOUT}.bruno")) == 1


def test_a_team_that_waits_is_said_when_the_form_is_left_after_another_failed(still_page):
  opened, expect = still_page
  stand = the_stand()
  stand.answers[("DELETE", f"{MEMBERS}/{PAYMENTS}.bruno")] = HELD
  stand.answers[("PUT", f"{MEMBERS}/{CHECKOUT}.bruno")] = FAILED
  page, box = teams_sheet(opened, stand)
  pick(box, "drop", PAYMENTS)
  pick(box, "add", CHECKOUT)
  send(box)
  covered(expect, box, "failed", "bruno was not saved").locator('[data-act="form"]').click()
  box.locator('[data-act="cancel"]').click()
  expect(page.locator(".nk-snack .nk-snack-text")).to_have_text("bruno leaves payments once it is approved.")


def test_a_user_made_with_its_teams_unanswered_is_said_made_and_the_teams_are_read_before_they_are_sent_again(still_page):
  opened, expect = still_page
  stand = the_stand()
  stand.dropped.add(("PUT", f"{MEMBERS}/{CHECKOUT}.ana"))
  page = users.opened_on(opened, stand, DESK)
  users.new_user(page)
  users.wizard_to_review(page, teams=[CHECKOUT])
  box = page.locator(".env-wiz")
  send(box)
  red = covered(expect, box, "failed", "ana was created, but may not have joined checkout")
  red.locator('[data-act="again"]').click()
  covered(expect, box, "saved", "ana created")
  assert len(stand.sent("PUT", f"{MEMBERS}/{CHECKOUT}.ana")) == 1 and len(sent(stand, "new-user")) == 1


def test_a_user_whose_team_waits_for_an_approval_is_green_and_then_says_what_waits(still_page):
  opened, expect = still_page
  stand = the_stand()
  stand.answers[("PUT", f"{MEMBERS}/{CHECKOUT}.ana")] = HELD
  page = users.opened_on(opened, stand, DESK)
  users.new_user(page)
  users.wizard_to_review(page, teams=[CHECKOUT])
  box = page.locator(".env-wiz")
  send(box)
  covered(expect, box, "saved", "ana created")
  expect(box).to_have_count(0)
  expect(page.locator(".nk-snack")).to_contain_text("ana joins checkout once it is approved.")


def test_a_team_somebody_else_gave_a_new_user_meanwhile_is_kept(still_page):
  opened, expect = still_page
  stand = the_stand()
  write = ("PUT", f"{MEMBERS}/{CHECKOUT}.ana")
  stand.dropped.add(write)
  stand.after = lambda method, path: (stand.members[PAYMENTS].append(org.member(PAYMENTS, "ana")), stand.publish()) if (method, path) == write else None
  page = users.opened_on(opened, stand, DESK)
  users.new_user(page)
  users.wizard_to_review(page, teams=[CHECKOUT])
  box = page.locator(".env-wiz")
  send(box)
  covered(expect, box, "failed", "ana was created, but may not have joined checkout").locator('[data-act="again"]').click()
  covered(expect, box, "saved", "ana created")
  assert teams_of(stand, "ana") == {CHECKOUT, PAYMENTS}


@pytest.mark.parametrize("way", ["close", "Escape"])
def test_a_user_made_without_its_team_is_mended_or_left_and_never_made_twice(still_page, way):
  opened, expect = still_page
  stand = the_stand()
  stand.answers[("PUT", f"{MEMBERS}/{CHECKOUT}.ana")] = users.refused(403, "Forbidden")
  page = users.opened_on(opened, stand, DESK)
  users.new_user(page)
  users.wizard_to_review(page, teams=[CHECKOUT])
  box = page.locator(".env-wiz")
  send(box)
  covered(expect, box, "failed", "ana was created, but did not join checkout").locator('[data-act="form"]').click()
  expect(box.locator(".env-wiz-error")).to_have_text("ana was created. Not joined: checkout.")
  if way == "close":
    box.locator('[data-act="close"]').click()
  else:
    page.keyboard.press("Escape")
  expect(box).to_have_count(0)
  expect(page.locator("#users-name")).to_have_text("ana")
  assert len(sent(stand, "new-user")) == 1


def test_one_s_own_access_that_ends_with_the_save_leads_to_one_s_own_profile(still_page):
  opened, expect = still_page
  stand = the_stand()
  stand.members[CHECKOUT] = [*stand.members.get(CHECKOUT, []), org.member(CHECKOUT, "dora-lima")]
  stand.publish()
  page = users.opened_on(opened, stand, DESK, route="#/users/dora-lima")
  page.locator('#users-teams [data-role="teams"]').click()
  box = page.locator(".nk-sheet")
  box.locator(f'[data-pick="drop"][data-team="{CHECKOUT}"]').click()

  def ended(method, path):
    stand.reads[USERS] = (403, {"error": {"code": "Forbidden", "message": "no"}})
    stand.me = {**stand.me, "administrator": False}
  stand.after = ended
  send(box)
  covered(expect, box, "saved", "dora-lima saved")
  expect(box).to_have_count(0)
  expect(page.locator("#profile")).to_be_visible()
  expect(page.locator("#users")).to_be_hidden()
  expect(page.locator(".nk-snack")).to_have_count(0)


@pytest.mark.parametrize("name", ["edit-profile", "new-user"])
def test_a_save_that_lands_after_the_browser_s_back_leaves_the_person_where_they_are(still_page, name):
  opened, expect = still_page
  stand = the_stand()
  page, box = asked(opened, stand, name)
  gate = stand.hold(*ACTS[name][2])
  send(box)
  page.evaluate("() => { window.location.hash = '#/teams'; }")
  expect(page.locator("#teams")).to_be_visible()
  expect(box).to_be_visible()
  gate.set()
  covered(expect, box, "saved", ACTS[name][3]["en"][0])
  expect(box).to_have_count(0)
  expect(page).to_have_url(f"{stand.url}/#/teams")
  org.until(page, "() => document.activeElement && document.activeElement !== document.body && document.activeElement.getClientRects().length")


@pytest.mark.parametrize("answer, said", [((502, {}), "carla may not have been disabled"), (org.WRITE_UNKNOWN, "carla may not have been disabled"), (HELD, "carla waits for an approval"), (FAILED, "carla was not disabled")], ids=["lost", "unknown", "held", "failed"])
def test_disable_a_switch_keeps_its_snack_and_claims_nothing_it_does_not_know(still_page, answer, said):
  opened, expect = still_page
  stand = the_stand()
  page = users.opened_on(opened, stand, DESK, route="#/users/carla")
  stand.answers[("PATCH", f"{USERS}/carla")] = answer
  users.item_act(page, "state")
  expect(page.locator(".nk-snack")).to_contain_text(said)
  expect(page.locator(".nk-outcome")).to_have_count(0)
  if said.endswith("may not have been disabled"):
    # It was done after all: Try again reads it and sends nothing.
    next(each for each in stand.users if each["metadata"]["name"] == "carla")["spec"]["disabled"] = True
    stand.publish()
    page.locator('.nk-snack [data-act="run"], .nk-snack-action').first.click()
    expect(page.locator(".nk-snack")).to_contain_text("carla disabled: cannot sign in")
    assert len(stand.sent("PATCH", f"{USERS}/carla")) == 1


@EACH
def test_a_write_that_ended_unknown_and_was_never_done_is_sent_again_once_it_was_read(still_page, name):
  opened, expect = still_page
  stand = the_stand()
  stand.answers[ACTS[name][2]] = org.WRITE_UNKNOWN
  page, box = asked(opened, stand, name)
  send(box)
  red = covered(expect, box, "failed", ACTS[name][3]["en"][2])
  expect(red.locator("p").first).to_have_text(("checkout: " if name == "edit-teams" else "") + org.BROKE["en"])
  del stand.answers[ACTS[name][2]]
  with page.expect_request(lambda request: request.method == "GET" and READS[name] in request.url):
    red.locator('[data-act="again"]').click()
  covered(expect, box, "saved", ACTS[name][3]["en"][0])
  assert len(sent(stand, name)) == 2


@pytest.mark.parametrize("name", ["new-user", "edit-teams"])
def test_a_hold_whose_approval_nobody_knows_is_never_said_to_wait(still_page, name):
  opened, expect = still_page
  stand = the_stand()
  stand.answers[ACTS[name][2]] = (200, {"result": "created", "held": {"approval": "hold-1", "written": None, "reason": "ApprovalUnknown"}})
  page, box = asked(opened, stand, name)
  send(box)
  who = "ana" if name == "new-user" else "bruno (checkout)"
  expect(page.locator(".nk-snack[data-refused] p").first).to_have_text(f"It is not known whether {who} waits for approval")
  undo = "delete it and create it again." if name == "new-user" else "remove the person from the team and add them again."
  expect(page.locator(".nk-snack[data-refused] p").last).to_contain_text(undo)
  expect(box).to_have_count(0)
