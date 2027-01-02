"""New binding in the dialog that fits its content (#4871, static/binding-form.js; the mockup docs/specs/portal-pattern/new-screens.html): the
person is looked up as their handle is typed and the match is confirmed under the field, by the API's own right to list the Users; who has
it not is told the same whatever they type; and what was given is marked where the person is, in the list or in the opened role. What the
dialog itself does is in test_new_dialog_browser.py."""

import importlib.machinery
import importlib.util
import pathlib
import threading

import pytest
import wcag

HERE = pathlib.Path(__file__).resolve().parent


def load(name, path):
  loader = importlib.machinery.SourceFileLoader(name, str(path))
  module = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
  loader.exec_module(module)
  return module


acts = load("new_binding_outcomes", HERE / "test_roles_outcome_browser.py")
roles, org, users = acts.roles, acts.org, acts.users
still_page, baseline = acts.still_page, roles.baseline
DIALOG = "dialog.nk-form-dialog"
SMALL, PHONE, TABLET, DESK = (360, 680), (390, 844), (768, 1024), (1280, 800)
SIZES = [SMALL, PHONE, TABLET, DESK]
GIVE = ("PUT", acts.GIVEN)
MAY_LIST = ("users", None)
LOCKED = "You may not list people here, so no name is suggested. Type the whole handle: it is checked when you give access."
FAILED = "People could not be looked up, so no name is suggested. Type the whole handle, or try again."
NOBODY = "Nobody has this handle."
KEPT = "What you typed is still in the form."
READS = "What you typed is still in the form. Try again checks first whether it was given."


def the_stand(me=users.ADMIN, **can):
  """The Roles' stand with people whose handles hold one another."""
  stand = roles.roles_stand(me=me)
  stand.users += [users.person("ana", displayName="Ana Example"), users.person("adriana"), users.person("ana-lima", displayName="<b>Ana</b> Lima")]
  stand.publish()
  stand.fails = acts.Fails(stand)
  return stand


def a_giver(may_list):
  """Who may give roles, and is not the platform's administrator. may_list: can-i's answer about listing the Users."""
  stand = the_stand(me={**org.BOTH, "administrator": False})
  stand.can.update({("roles", org.ORG): roles.YES, ("bindings", org.PAY): roles.YES, MAY_LIST: may_list})
  return stand


def dialog(still_page, stand, size=DESK, route="#/roles/release-manager", scheme="light"):
  """New binding opened: of the opened role, or of the list, with none chosen."""
  page = roles.opened_on(still_page[0], stand, size, route, scheme)
  if route == "#/roles":
    page.locator(".nk-data-table-tools button[data-role]", has_text="New binding").click()
  else:
    acts.bar_act(page, "bind")
  box = page.locator(DIALOG)
  box.wait_for()
  return page, box


def person(box):
  return box.locator('input[name="user"]')


def options(box):
  return box.locator(".role-person [role=option]:not([aria-disabled])")


def found(box):
  return box.locator(".role-person .nk-search-list-found")


def send(box):
  box.locator('[data-act="ok"]').click()


def given(stand):
  return [body["spec"] for method, path, body in stand.requests if method == "PUT" and path.startswith(roles.BINDINGS)]


def asked_users(stand):
  return [path for method, path, _ in stand.requests if path.startswith(users.USERS)]


def holds(path, answer=None):
  """A stand's next GET of a path waits for the event returned."""
  gate = threading.Event()
  return gate, {("GET", path): [gate, 1]}


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("size", SIZES, ids=lambda size: str(size[0]))
def test_it_fits_its_content_at_every_size(still_page, size, scheme):
  _, expect = still_page
  page, box = dialog(still_page, the_stand(), size, scheme=scheme)
  expect(box).to_have_accessible_name("New Binding")
  expect(box.locator(".nk-form-dialog-title b")).to_have_text("Binding")
  expect(box.locator(".nk-form-dialog-scope")).to_have_text("in Project payments")
  expect(box.locator('input[name="role"]')).to_have_value("release-manager")
  expect(person(box)).to_be_focused()
  person(box).press_sequentially("an")
  expect(options(box).locator("b")).to_have_text(["adriana", "ana", "ana-lima"])
  baseline.assert_no_overflow(page)
  at = box.bounding_box()
  if size[0] < 600:
    assert (at["x"], at["y"], at["width"], at["height"]) == (0, 0, size[0], size[1])
  else:
    assert at["width"] == 560 and at["height"] <= size[1] - 64
  for act in ("close", "cancel", "ok"):
    expect(box.locator(f'[data-act="{act}"]')).to_be_in_viewport(ratio=1)
  users.shot(page, f"new-binding-list-{scheme}", size)
  page.keyboard.press("ArrowDown")
  page.keyboard.press("Enter")
  expect(found(box)).to_have_text("Found ana: Ana Example")
  for kind in ("position", "team", "user"):
    box.locator(f'[data-id="{kind}"]').click()
    baseline.assert_no_overflow(page)
    if size[0] < 840:
      page.wait_for_function(roles.FINGERS, arg=DIALOG, timeout=5000)
    assert not wcag.broken(page, f"new-binding-{kind}-{size[0]}x{size[1]}-{scheme}", "")
    users.shot(page, f"new-binding-{kind}-{scheme}", size)


def test_the_one_chosen_is_confirmed_and_is_what_is_saved(still_page):
  _, expect = still_page
  stand = the_stand()
  page, box = dialog(still_page, stand)
  person(box).press_sequentially("lim")
  # What the API answers is text, never markup.
  expect(options(box).locator("small")).to_have_text(["<b>Ana</b> Lima", "dora-lima@example.com"])
  options(box).first.click()
  expect(person(box)).to_have_value("ana-lima")
  expect(found(box)).to_have_text("Found ana-lima: <b>Ana</b> Lima")
  expect(found(box).locator("b")).to_have_count(1)
  expect(box.locator(".role-gives")).to_contain_text("ana-lima will have release-manager in Project payments")
  # Typed again it is confirmed no more.
  person(box).press("Backspace")
  expect(found(box)).to_have_text("")
  page.keyboard.type("a")
  page.keyboard.press("Enter")
  expect(found(box)).to_contain_text("Found ana-lima:")
  send(box)
  expect(page.locator(".nk-snack-text")).to_have_text("release-manager given to ana-lima")
  assert [each["user"] for each in given(stand)] == ["ana-lima"]


@pytest.mark.parametrize("leave", ["Tab", "send"])
def test_a_handle_typed_whole_is_that_person_never_another_that_holds_it(still_page, leave):
  _, expect = still_page
  stand = the_stand()
  page, box = dialog(still_page, stand)
  person(box).press_sequentially("ana")
  # Enter would take the one named whole, and not the first of the list.
  expect(options(box).locator("b")).to_have_text(["adriana", "ana", "ana-lima"])
  expect(box.locator('.role-person [aria-selected="true"] b')).to_have_text("ana")
  if leave == "Tab":
    page.keyboard.press("Tab")
    expect(found(box)).to_have_text("Found ana: Ana Example")
  send(box)
  expect(box).to_have_count(0)
  assert [each["user"] for each in given(stand)] == ["ana"]


def test_a_name_typed_and_not_chosen_is_sent_as_it_was_typed_and_the_api_judges_it(still_page):
  _, expect = still_page
  stand = the_stand()
  stand.fails.answer[("PUT", roles.BINDINGS)] = roles.refused(422, "SubjectNotFound", "core/users/an does not exist")
  page, box = dialog(still_page, stand)
  person(box).press_sequentially("an")
  page.keyboard.press("Tab")
  error = box.locator(".role-person .nk-field-error")
  expect(error).to_have_text(NOBODY)
  expect(person(box)).to_have_value("an")
  send(box)
  expect(error).to_have_text(NOBODY)
  expect(person(box)).to_be_focused()
  expect(box.locator(".nk-form-dialog-status")).to_have_text("1 field to fix")
  assert [each["user"] for each in given(stand)] == ["an"]
  # Somebody made since the list was read: it goes, and nothing is changed on the way.
  stand.fails.answer.clear()
  person(box).fill("newcomer")
  send(box)
  expect(box).to_have_count(0)
  assert [each["user"] for each in given(stand)] == ["an", "newcomer"]


# ---- Who may not list the Users.
def test_who_may_not_list_people_learns_nothing_of_who_exists(still_page):
  """The same page, letter by letter, for one that exists and one that does not: no name, no count, and no request before the save,
  which Enter is, as in any other field."""
  _, expect = still_page
  stand = a_giver((200, {"allowed": False}))
  # Even if the API answered a list it should not.
  page, box = dialog(still_page, stand)
  note = box.locator(".role-lookup")
  expect(note).to_have_text(LOCKED)
  expect(person(box)).to_have_attribute("placeholder", "Type the whole handle")
  expect(person(box)).not_to_have_attribute("role", "combobox")
  seen = {}
  before = len(stand.requests)
  for handle in ("bruno", "zorro"):
    seen[handle] = []
    for end in range(1, 6):
      person(box).fill(handle[:end])
      seen[handle].append(box.evaluate("(node) => node.outerHTML").replace(f">{handle[:end]} will have", ">? will have"))
    page.keyboard.press("Tab")
    seen[handle].append(box.evaluate("(node) => node.outerHTML").replace(f">{handle} will have", ">? will have"))
    person(box).focus()
  assert seen["bruno"] == seen["zorro"]
  assert stand.requests[before:] == [] and asked_users(stand) == []
  expect(box.locator("[role=option]:visible")).to_have_count(0)
  expect(box).not_to_contain_text("carla")
  baseline.assert_no_overflow(page)
  users.shot(page, "new-binding-locked", DESK)
  # A name can still be typed, and saved by Enter: only the save's own answer says whether somebody has it, and no list is read for it.
  stand.fails.answer[("PUT", roles.BINDINGS)] = roles.refused(422, "SubjectNotFound", "core/users/zorro does not exist")
  person(box).fill("zorro")
  page.keyboard.press("Enter")
  expect(box.locator(".role-person .nk-field-error")).to_have_text(NOBODY)
  assert asked_users(stand) == []
  stand.fails.answer.clear()
  person(box).fill("bruno")
  page.keyboard.press("Enter")
  expect(box).to_have_count(0)
  assert [each["user"] for each in given(stand)] == ["zorro", "bruno"]


def test_an_administrator_no_more_since_the_page_opened_is_never_told_that_nobody_matches(still_page):
  _, expect = still_page
  stand = the_stand()
  stand.can[MAY_LIST] = (200, {"allowed": False})
  page, box = dialog(still_page, stand)
  expect(box.locator(".role-lookup")).to_have_text(LOCKED)
  person(box).fill("bruno")
  page.keyboard.press("Tab")
  expect(box).not_to_contain_text("Nobody")
  # The Roles screen's own read as it opened, and none of the dialog's.
  assert asked_users(stand) == [users.USERS]


def test_who_may_list_people_and_is_no_administrator_finds_them(still_page):
  _, expect = still_page
  stand = a_giver(roles.YES)
  _, box = dialog(still_page, stand)
  person(box).press_sequentially("bru")
  expect(options(box).locator("b")).to_have_text(["bruno"])
  expect(box.locator(".role-lookup")).to_have_text("")


@pytest.mark.parametrize("language, more", [("en", "The first 50 are shown. Type more to narrow the list."), ("pt-BR", "Aparecem só 50. Digite mais para reduzir a lista.")])
def test_of_many_people_fifty_are_drawn_and_one_line_says_to_type_more(still_page, language, more):
  _, expect = still_page
  stand = the_stand()
  stand.users += [users.person(f"worker-{index:03}") for index in range(120)]
  stand.publish()
  page = roles.opened_on(still_page[0], stand, PHONE, "#/roles/release-manager")
  if language != "en":
    in_portuguese(page)
  acts.bar_act(page, "bind")
  box = page.locator(DIALOG)
  line = box.locator(".role-person .nk-search-list-more")
  expect(line).to_have_text("")
  person(box).press_sequentially("worker")
  expect(options(box)).to_have_count(50)
  # Said by a screen reader, and no option of the list.
  expect(line).to_have_text(more)
  expect(line).to_have_attribute("role", "status")
  expect(line).to_be_in_viewport(ratio=1)
  expect(box.locator("[role=listbox] .nk-search-list-more")).to_have_count(0)
  baseline.assert_no_overflow(page)
  users.shot(page, f"new-binding-many-{language}", PHONE)
  # The arrows stay among those drawn.
  page.keyboard.press("ArrowUp")
  expect(box.locator('.role-person [aria-selected="true"] b')).to_have_text("worker-049")
  person(box).press_sequentially("-11")
  expect(options(box)).to_have_count(10)
  expect(line).to_have_text("")
  person(box).fill("worker")
  expect(line).to_have_text(more)
  page.keyboard.press("Escape")
  expect(line).to_have_text("")


# ---- A lookup that is slow, or fails.
def test_a_slow_lookup_says_so_and_never_chooses_for_the_person(still_page):
  _, expect = still_page
  stand = a_giver(roles.YES)
  gate, stand.once = holds(users.USERS)
  page, box = dialog(still_page, stand)
  person(box).press_sequentially("ana")
  expect(box.locator(".role-person .nk-search-list-none")).to_have_text("Looking people up…")
  gate.set()
  expect(options(box).locator("b")).to_have_text(["adriana", "ana", "ana-lima"])
  # What arrives under the person's hand leads to nobody: an Enter on its way takes none.
  expect(box.locator('.role-person [aria-selected="true"]')).to_have_count(0)
  page.keyboard.press("Enter")
  expect(found(box)).to_have_text("")
  expect(person(box)).to_have_value("ana")


def test_a_lookup_that_ends_after_the_field_was_left_confirms_only_what_is_there_now(still_page):
  _, expect = still_page
  stand = a_giver(roles.YES)
  gate, stand.once = holds(users.USERS)
  page, box = dialog(still_page, stand)
  person(box).fill("ana")
  person(box).fill("adriana")
  page.keyboard.press("Tab")
  # Nobody knows yet: nothing is said of who was typed.
  expect(box.locator(".role-person .nk-field-error")).to_be_hidden()
  expect(found(box)).to_have_text("")
  gate.set()
  expect(found(box)).to_have_text("Found adriana: adriana@example.com")


@pytest.mark.parametrize("part", ["right", "list"])
def test_a_lookup_that_failed_is_not_nobody_and_is_tried_again(still_page, part):
  _, expect = still_page
  down = roles.refused(503, "Down")
  stand = a_giver(down if part == "right" else roles.YES)
  listed = stand.reads[users.USERS]
  if part == "list":
    stand.reads[users.USERS] = down
  page, box = dialog(still_page, stand)
  note = box.locator(".role-lookup")
  expect(note.locator("span")).to_have_text(FAILED)
  person(box).fill("bruno")
  page.keyboard.press("Tab")
  expect(box.locator(".role-person .nk-field-error")).to_be_hidden()
  expect(box).not_to_contain_text("Nobody")
  baseline.assert_no_overflow(page)
  users.shot(page, "new-binding-failed-lookup", DESK)
  stand.can[MAY_LIST] = roles.YES
  stand.reads[users.USERS] = listed
  note.get_by_role("button", name="Try again").click()
  expect(note).to_have_text("")
  expect(options(box).locator("b")).to_have_text(["bruno"])
  page.keyboard.press("Tab")
  expect(found(box)).to_have_text("Found bruno: Bruno Example")


# ---- The form.
def test_what_is_missing_is_said_at_its_field(still_page):
  _, expect = still_page
  stand = the_stand()
  page, box = dialog(still_page, stand, route="#/roles")
  role = box.locator('input[name="role"]')
  expect(role).to_be_focused()
  page.keyboard.press("Escape")
  send(box)
  expect(box.locator(".nk-field-error:visible")).to_have_text(["Choose a role.", "Person is required."])
  expect(box.locator(".nk-form-dialog-status")).to_have_text("2 fields to fix")
  expect(role).to_be_focused()
  role.fill("nothing like it")
  expect(box.locator(".nk-search-list-none")).to_have_text('No role matches "nothing like it".')
  box.locator('[data-id="position"]').click()
  box.locator('input[name="position"]').fill("Tech Lead")
  send(box)
  expect(box.locator(".nk-field-error:visible")).to_have_text(["Choose a role from the list.", "Choose a team.", "A position takes lowercase letters, digits and '-'."])
  role.fill("release-man")
  page.keyboard.press("Enter")
  expect(box.locator(".nk-search-list-found").first).to_contain_text("release-manager:")
  expect(box.locator('[data-pick="where"]')).to_contain_text("Project payments")
  box.locator('[data-pick="team"]').click()
  page.locator('.nk-menu [role="menuitemradio"]', has_text="checkout").first.click()
  box.locator('input[name="position"]').fill("tech-lead")
  expect(box.locator(".role-gives")).to_contain_text("Whoever is tech-lead in checkout will have release-manager in Project payments")
  send(box)
  expect(box).to_have_count(0)
  assert given(stand) == [{"role": "release-manager", "team": users.CHECKOUT, "position": "tech-lead", "owner": {"kind": "Project", "id": org.PAY}}]


@pytest.mark.parametrize("typed, user", [("", "<handle>"), ("eli@example.com", "<handle>"), ("eli", "eli")])
def test_what_is_no_handle_is_in_no_command_and_no_yaml(still_page, typed, user):
  _, expect = still_page
  page, box = dialog(still_page, the_stand())
  person(box).fill(typed)
  page.keyboard.press("Tab")
  for act, said in (("cli", f"--user {user} "), ("yaml", "user: " + (user if user == typed else f'"{user}"'))):
    box.locator(f'[data-act="{act}"]').click()
    told = page.locator(".nk-cli .nk-term").last
    expect(told).to_contain_text(said)
    # Neither whole, nor in the name made of it.
    expect(told).not_to_contain_text("example")
    page.keyboard.press("Escape")
    expect(page.locator(".nk-cli")).to_have_count(0)


def test_leaving_asks_only_once_something_was_typed(still_page):
  _, expect = still_page
  page, box = dialog(still_page, the_stand())
  page.keyboard.press("Escape")
  expect(box).to_have_count(0)
  acts.bar_act(page, "bind")
  person(box).fill("bru")
  # The list closes alone first.
  page.keyboard.press("Escape")
  expect(box.locator("[role=option]:visible")).to_have_count(0)
  page.keyboard.press("Escape")
  question = page.locator(".nk-dialog")
  expect(question).to_have_accessible_name("Discard what you typed?")
  expect(question).to_contain_text("Nobody is given the role.")
  question.locator('[data-act="ok"]').click()
  expect(box).to_have_count(0)


# ---- What was given is told where the person is.
def test_from_the_list_the_role_s_row_is_marked_and_the_notice_opens_it(still_page):
  _, expect = still_page
  page, box = dialog(still_page, the_stand(), route="#/roles")
  box.locator('input[name="role"]').fill("auditor")
  page.keyboard.press("Enter")
  person(box).fill("ana")
  send(box)
  expect(page.locator("#roles-rows [data-fresh] .nk-fresh")).to_have_text("1 more Binding")
  expect(roles.row(page, "auditor")).to_be_focused()
  expect(page.locator(".nk-snack-text")).to_have_text("auditor given to ana")
  users.shot(page, "new-binding-saved", DESK)
  page.locator(".nk-snack-action").click()
  # In the tab that has it.
  expect(page).to_have_url(acts.re.compile(r"#/roles/auditor\?tab=bindings$"))
  expect(roles.holders(page, roles.DESK)).to_have_count(1)


@pytest.mark.parametrize("size", [PHONE, DESK], ids=["phone", "desk"])
def test_in_an_opened_role_the_binding_s_own_row_is_marked(still_page, size):
  _, expect = still_page
  page, box = dialog(still_page, the_stand(), size)
  person(box).fill("ana")
  send(box)
  expect(box).to_have_count(0)
  expect(roles.holders(page, size if size == PHONE else roles.DESK)).to_have_count(5)
  line = page.locator("#roles-holders [data-fresh]")
  expect(line).to_have_count(1)
  expect(line).to_contain_text("ana")
  expect(line.locator(".nk-fresh")).to_have_text("new")
  expect(line.locator(":focus")).to_have_count(1)
  expect(page.locator(".nk-snack-text")).to_have_text("release-manager given to ana")
  expect(page.locator(".nk-snack-action")).to_have_count(0)
  expect(page).to_have_url(acts.re.compile(r"#/roles/release-manager\?tab=bindings$"))
  baseline.assert_no_overflow(page)
  users.shot(page, "new-binding-given", size)


@pytest.mark.parametrize("lost", [False, True], ids=["answered", "its answer lost"])
def test_one_that_waits_for_an_approval_is_never_said_to_be_given(still_page, lost):
  _, expect = still_page
  stand = the_stand()
  roles.held_by_gate(stand, roles.BINDINGS, stand.bindings)
  page, box = dialog(still_page, stand)
  person(box).fill("eli")
  if lost:
    readable = acts.unread(page, "give")
    stand.after = lambda method, path: stand.dropped.add((method, path)) if acts.Fails.is_of(GIVE, method, path) else None
  send(box)
  if lost:
    expect(box.locator(".nk-form-dialog-fail b")).to_have_text("release-manager may not have been given to eli")
    readable()
    box.locator('[data-act="again"]').click()
  expect(page.locator(".nk-snack")).to_contain_text("release-manager waits for approval: eli")
  expect(box).to_have_count(0)
  expect(roles.holders(page, roles.DESK)).to_have_count(5)
  expect(page.locator("#roles [data-fresh], .nk-fresh")).to_have_count(0)
  assert len(given(stand)) == 1


# ---- What the API refused, or never answered.
@pytest.mark.parametrize("status, code, message, why", [
  (403, "Forbidden", roles.MORE, "It allows more than you have in Project payments: choose another role, or ask an administrator."),
  (409, "AlreadyExists", "it exists", "They have this role there already."),
  (403, "Forbidden", "only an administrator may", "You may not do this: ask an administrator."),
  (409, "Conflict", "another change of who may do what is being written: run it again. Nothing was changed.", "Another change was being written: try again."),
])
def test_a_refusal_is_said_over_the_form_which_keeps_what_was_typed(still_page, status, code, message, why):
  _, expect = still_page
  stand = the_stand()
  stand.fails.answer[GIVE] = roles.refused(status, code, message)
  _, box = dialog(still_page, stand)
  person(box).fill("eli")
  send(box)
  fail = box.locator(".nk-form-dialog-fail")
  expect(fail.locator("b")).to_have_text("release-manager was not given to eli")
  expect(fail.locator("p")).to_have_text([why, KEPT])
  expect(person(box)).to_have_value("eli")
  stand.fails.answer.clear()
  fail.locator('[data-act="again"]').click()
  expect(box).to_have_count(0)
  assert len(given(stand)) == 2


def test_an_answer_that_never_came_claims_nothing_and_it_is_given_once(still_page):
  _, expect = still_page
  stand = the_stand()
  stand.fails.lost.add(GIVE)
  page, box = dialog(still_page, stand)
  readable = acts.unread(page, "give")
  person(box).fill("eli")
  send(box)
  fail = box.locator(".nk-form-dialog-fail")
  expect(fail.locator("b")).to_have_text("release-manager may not have been given to eli")
  expect(fail.locator("p")).to_have_text(["The connection dropped before the API answered.", READS])
  readable()
  fail.locator('[data-act="again"]').click()
  expect(box).to_have_count(0)
  expect(page.locator(".nk-snack-text")).to_have_text("release-manager given to eli")
  assert len(given(stand)) == 1


@pytest.mark.parametrize("held, told", [
  (False, "release-manager was given to eli by the try before this one. Give again to give this one too."),
  (True, "release-manager was asked for eli by the try before this one, and waits for approval. Give again to give this one too."),
], ids=["given", "held"])
def test_another_person_chosen_after_a_lost_answer_waits_until_the_first_is_told(still_page, held, told):
  _, expect = still_page
  stand = the_stand()
  if held:
    roles.held_by_gate(stand, roles.BINDINGS, stand.bindings)
  stand.fails.lost.add(GIVE)
  page, box = dialog(still_page, stand)
  readable = acts.unread(page, "give")
  person(box).fill("eli")
  send(box)
  expect(box.locator(".nk-form-dialog-fail")).to_be_visible()
  readable()
  person(box).fill("ana")
  send(box)
  expect(box.locator('.role-form > .nk-notice[role="alert"]')).to_have_text(told)
  assert [each["user"] for each in given(stand)] == ["eli"]
  send(box)
  expect(box).to_have_count(0)
  assert [each["user"] for each in given(stand)] == ["eli", "ana"]


def test_a_sign_in_that_ended_offers_to_sign_in_with_nothing_lost(still_page):
  _, expect = still_page
  stand = the_stand()
  stand.fails.answer[GIVE] = acts.outcomes.ENDED
  page, box = dialog(still_page, stand)
  page.evaluate("() => { window.oidc.UserManager.prototype.signinRedirect = (asked) => { window.__signin = asked; return Promise.resolve(); }; }")
  person(box).fill("eli")
  send(box)
  expect(box.locator(".nk-form-dialog-fail p")).to_have_text(["Your session ended: sign in again.", roles.COPY])
  box.locator('.nk-form-dialog-fail [data-act="signin"]').click()
  page.wait_for_function("() => window.__signin && window.__signin.state.route === window.location.hash")
  expect(person(box)).to_have_value("eli")


def in_portuguese(page):
  page.evaluate("window.localStorage.setItem('nereus.language', 'pt-BR')")
  page.reload()
  page.locator("html[lang=pt-BR] #roles:not([hidden]) #roles-split:not([data-loading])").wait_for()


def test_it_speaks_portuguese(still_page):
  _, expect = still_page
  stand = a_giver((200, {"allowed": False}))
  page = roles.opened_on(still_page[0], stand, DESK, "#/roles/release-manager")
  in_portuguese(page)
  acts.bar_act(page, "bind")
  box = page.locator(DIALOG)
  expect(box).to_have_accessible_name("Novo binding")
  expect(box.locator(".role-lookup")).to_have_text("Você não pode listar pessoas aqui, então nenhum nome é sugerido. Digite o handle inteiro: ele é verificado quando você der o acesso.")
  baseline.assert_no_overflow(page)
