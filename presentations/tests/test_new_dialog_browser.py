"""The large dialog of a New screen (#4870, static/form-dialog.js, nds/components/form-dialog; the mockup docs/specs/portal-pattern/new-screens.html),
on New role, its first user: the header that names the action with the kind in bold, the focus held in it, what the API refused said
over the form with all that was typed kept, the question before something typed is lost, and after the save the new row marked and
focused in the list, with a short notice that leads to it. What New role sends is in test_roles_browser.py."""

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


acts = load("new_dialog_outcomes", HERE / "test_roles_outcome_browser.py")
roles, org, users = acts.roles, acts.org, acts.users
still_page, baseline = acts.still_page, roles.baseline
DIALOG = "dialog.nk-form-dialog"
FAIL = f"{DIALOG} .nk-form-dialog-fail"
SMALL, PHONE, TABLET, DESK = (360, 680), (390, 844), (768, 1024), (1280, 800)
KEYS = (390, 480)
SIZES = [SMALL, PHONE, TABLET, DESK]
NEW = ("PUT", f"{roles.ROLES}/shipper")
GROUNDS = "([one, other, same]) => { const [a, b] = [one, other].map((each) => getComputedStyle(document.querySelector(each)).backgroundColor); return (a === b) === same; }"
KEPT = "What you typed is still in the form."
READS = "What you typed is still in the form. Try again checks first whether it was created."


def filled(opened, stand, size=DESK, language="en"):
  """New role opened and filled: the page and the dialog."""
  return acts.asked(opened, stand, "new", size, language)


def send(box):
  box.locator('[data-act="ok"]').click()


def told(expect, box, title, *lines):
  """What the API refused, over the form: what was not done, why, and what comes next. The form is there, whole."""
  fail = box.locator(".nk-form-dialog-fail")
  expect(fail.locator("b")).to_have_text(title)
  expect(fail.locator("p")).to_have_text(list(lines))
  expect(fail).to_be_focused()
  expect(box.locator('[data-act="ok"]')).to_be_enabled()
  acts.typed(expect, box, "new")
  return fail


def landed(page, expect, name, notice):
  """The dialog gone, the new row marked and with the focus, and the notice that names it."""
  expect(page.locator(DIALOG)).to_have_count(0)
  line = page.locator("#roles-rows [data-fresh]")
  expect(line).to_have_count(1)
  expect(line.locator(".nk-fresh")).to_be_visible()
  expect(roles.row(page, name)).to_be_focused()
  expect(roles.row(page, name)).to_be_in_viewport()
  expect(page.locator(".nk-snack-text")).to_have_text(notice)
  expect(page.locator(".nk-outcome, .nk-outcome-said")).to_have_count(0)


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("size", SIZES, ids=lambda size: str(size[0]))
def test_new_role_opens_in_a_dialog_whose_header_names_it(still_page, size, scheme):
  opened, expect = still_page
  page = roles.opened_on(opened, roles.roles_stand(), size, scheme=scheme)
  roles.new_role(page)
  box = page.locator(DIALOG)
  expect(box).to_have_accessible_name("New Role")
  expect(box.locator(".nk-form-dialog-title b")).to_have_text("Role")
  # A table's header and this one are of one colour, and a line parts it from the form.
  head = box.locator(".nk-form-dialog-head")
  expect(head).to_have_css("border-bottom-width", "1px")
  if size == DESK:
    page.wait_for_function(GROUNDS, arg=[".nk-form-dialog-head", ".nk-data-table thead th", True])
  expect(box.locator('input[name="name"]')).to_be_focused()
  at = box.bounding_box()
  if size[0] < 600:
    assert (at["x"], at["y"], at["width"], at["height"]) == (0, 0, size[0], size[1])
  else:
    assert at["width"] >= size[0] * 0.75 and at["height"] >= size[1] * 0.65
  for act in ("close", "cancel", "ok"):
    expect(box.locator(f'[data-act="{act}"]')).to_be_in_viewport(ratio=1)
  baseline.assert_no_overflow(page)
  if size[0] < 840:
    page.wait_for_function(roles.FINGERS, arg=DIALOG, timeout=5000)
  assert not wcag.broken(page, f"new-dialog-{size[0]}x{size[1]}-{scheme}", "")
  users.shot(page, f"new-dialog-{scheme}", size)
  # Tab goes round inside it, both ways.
  box.locator('[data-act="ok"]').focus()
  page.keyboard.press("Tab")
  expect(box.locator('[data-act="close"]')).to_be_focused()
  page.keyboard.press("Shift+Tab")
  expect(box.locator('[data-act="ok"]')).to_be_focused()


@pytest.mark.parametrize("size", [PHONE, DESK], ids=["phone", "desk"])
def test_what_was_saved_is_marked_in_the_list_and_the_notice_opens_it(still_page, size):
  opened, expect = still_page
  stand = acts.the_stand()
  page, box = filled(opened, stand, size)
  send(box)
  landed(page, expect, "shipper", "Role shipper created")
  expect(page).to_have_url(acts.re.compile("#/roles$"))
  baseline.assert_no_overflow(page)
  users.shot(page, "new-dialog-saved", size)
  page.locator(".nk-snack-action").click()
  expect(page).to_have_url(acts.re.compile("#/roles/shipper$"))
  expect(roles.allows(page, size if size == PHONE else roles.DESK)[1]).to_have_text(["build:builds:list,get"])
  # Back in the list it is a row as the others.
  page.go_back()
  expect(roles.row(page, "shipper")).to_be_visible()
  expect(page.locator("#roles-rows [data-fresh]")).to_have_count(0)


def test_a_new_row_is_brought_into_sight_from_another_page_or_under_a_filter(still_page):
  opened, expect = still_page
  stand = roles.many_stand()
  stand.fails = acts.Fails(stand)
  page, box = filled(opened, stand)
  send(box)
  landed(page, expect, "shipper", "Role shipper created")


@pytest.mark.parametrize("language, title, why, kept", [
  ("en", "Role shipper was not created", acts.WHY["en"], KEPT), ("pt-BR", "Papel shipper não foi criado", acts.WHY["pt-BR"], "O que você digitou continua no formulário."),
])
@pytest.mark.parametrize("size", [PHONE, DESK], ids=["phone", "desk"])
def test_a_refused_save_says_why_over_the_form_and_tries_again(still_page, size, language, title, why, kept):
  opened, expect = still_page
  stand = acts.the_stand()
  stand.fails.answer[NEW] = acts.FAILED
  page, box = filled(opened, stand, size, language)
  send(box)
  fail = told(expect, box, title, why, kept)
  expect(fail).to_be_in_viewport(ratio=1)
  expect(page.locator(".nk-outcome")).to_have_count(0)
  baseline.assert_no_overflow(page)
  users.shot(page, f"new-dialog-failed-{language}", size)
  stand.fails.answer.clear()
  fail.locator('[data-act="again"]').click()
  landed(page, expect, "shipper", acts.ACTS["new"][3][language][0])
  assert len(acts.sent(stand, "new")) == 2


def test_while_it_saves_the_form_waits_and_nothing_closes_it(still_page):
  opened, expect = still_page
  stand = acts.the_stand()
  page, box = filled(opened, stand)
  gate = stand.gates[NEW] = threading.Event()
  with page.expect_request(lambda request: request.method == "PUT"):
    send(box)
  expect(box.locator('[data-act="ok"]')).to_have_text("Creating…")
  expect(box.locator('[data-act="ok"]')).to_have_attribute("aria-busy", "true")
  expect(box.locator('[data-act="cancel"]')).to_be_disabled()
  expect(box.locator(".nk-form-dialog-status")).to_have_text("The form is locked until the API answers.")
  expect(box.locator(".nk-form-dialog-body")).to_have_js_property("inert", True)
  page.keyboard.press("Escape")
  expect(box).to_be_visible()
  expect(page.locator(".nk-dialog")).to_have_count(0)
  gate.set()
  landed(page, expect, "shipper", "Role shipper created")
  assert len(acts.sent(stand, "new")) == 1


@pytest.mark.parametrize("way", ["Escape", "cancel", "close"])
def test_leaving_with_something_typed_asks_first(still_page, way):
  opened, expect = still_page
  page = roles.opened_on(opened, roles.roles_stand(), DESK)
  roles.new_role(page)
  box = page.locator(DIALOG)
  name = box.locator('input[name="name"]')
  name.fill("shipper")
  leave = (lambda: page.keyboard.press("Escape")) if way == "Escape" else box.locator(f'[data-act="{way}"]').click
  leave()
  question = page.locator(".nk-dialog")
  expect(question).to_have_accessible_name("Discard what you typed?")
  expect(question.locator('[data-act="cancel"]')).to_be_focused()
  users.shot(page, "new-dialog-leaving", DESK)
  # Escape is the question's alone: the form is back as it was left.
  page.keyboard.press("Escape")
  expect(question).to_have_count(0)
  expect(name).to_have_value("shipper")
  leave()
  question.locator('[data-act="ok"]').click()
  expect(box).to_have_count(0)
  expect(page.locator(".nk-data-table-tools button[data-role]", has_text="New role")).to_be_focused()


def test_leaving_an_empty_form_asks_nothing_and_gives_the_focus_back(still_page):
  opened, expect = still_page
  page = roles.opened_on(opened, roles.roles_stand(), DESK)
  roles.new_role(page)
  page.keyboard.press("Escape")
  expect(page.locator("dialog")).to_have_count(0)
  expect(page.locator(".nk-data-table-tools button[data-role]", has_text="New role")).to_be_focused()


def test_its_address_opens_it_once(still_page):
  opened, expect = still_page
  page = roles.opened_on(opened, roles.roles_stand(), DESK, "#/roles?new")
  expect(page.locator(DIALOG)).to_be_visible()
  expect(page).to_have_url(acts.re.compile("#/roles$"))
  page.keyboard.press("Escape")
  expect(page.locator(DIALOG)).to_have_count(0)
  page.reload()
  expect(roles.row(page, "auditor")).to_be_visible()
  expect(page.locator(DIALOG)).to_have_count(0)


def test_its_address_tells_who_may_not_create_one(still_page):
  opened, expect = still_page
  page = roles.opened_on(opened, roles.roles_stand(me=org.BOTH), DESK, "#/roles?new")
  expect(page.locator(".nk-snack[data-refused] .nk-snack-what")).to_have_text("You cannot create a role here")
  expect(page.locator(DIALOG)).to_have_count(0)


def test_its_address_claims_no_missing_right_when_nobody_answered(still_page):
  opened, expect = still_page
  stand = roles.roles_stand(me=org.BOTH)
  for owner in (None, org.ORG, org.PAY):
    stand.can[("roles", owner)] = roles.refused(503, "AuthorizationDown")
  page = roles.opened_on(opened, stand, DESK, "#/roles?new")
  said = page.locator(".nk-snack[data-refused]")
  expect(said.locator(".nk-snack-what")).to_have_text("New role did not open")
  expect(said.locator(".nk-snack-why")).to_have_text("Whether you may create a role here could not be checked.")
  expect(page.locator(DIALOG)).to_have_count(0)
  stand.can.update({("roles", None): (200, {"allowed": False}), ("roles", org.ORG): roles.YES})
  said.get_by_role("button", name="Try again").click()
  expect(page.locator(DIALOG)).to_be_visible()


def test_the_header_says_the_place_the_role_is_made_in(still_page):
  """It starts where the person is, and a wider place is theirs to pick."""
  opened, expect = still_page
  stand = acts.the_stand()
  page, box = filled(opened, stand)
  place, scope = box.locator('[data-pick="owner"]'), box.locator(".nk-form-dialog-scope")
  expect(place).to_contain_text("Organization example")
  expect(scope).to_have_text("in Organization example")
  for name, says in (("The whole installation", "in the whole installation"), ("Organization example", "in Organization example")):
    place.click()
    page.locator('.nk-menu [role="menuitemradio"]', has_text=name).click()
    expect(place).to_contain_text(name)
    expect(scope).to_have_text(says)
  send(box)
  landed(page, expect, "shipper", "Role shipper created")
  assert acts.sent(stand, "new")[0]["spec"]["owner"] == {"kind": "Organization", "id": org.ORG}


def test_the_form_holds_together_over_a_phone_s_keyboard(still_page):
  """With the on-screen keyboard open 390 x 480 is left: the field, and the way to save, stay in sight."""
  opened, expect = still_page
  page = roles.opened_on(opened, roles.roles_stand(), KEYS)
  roles.new_role(page)
  box = page.locator(DIALOG)
  for part in (box.locator('input[name="name"]'), box.locator('[data-act="ok"]'), box.locator('[data-act="close"]')):
    expect(part).to_be_in_viewport(ratio=1)
  baseline.assert_no_overflow(page)


# ---- What an answer does not say for sure: nothing is claimed, and nothing is made twice.
def test_an_answer_that_never_came_claims_nothing_and_is_read_before_it_is_sent_again(still_page):
  opened, expect = still_page
  stand = acts.the_stand()
  page, box = filled(opened, stand)
  online = acts.cut(page, "new")
  send(box)
  fail = told(expect, box, "Role shipper may not have been created", "The connection dropped before the API answered.", READS)
  online()
  with page.expect_request(lambda request: request.method == "GET" and "shipper" in request.url):
    fail.locator('[data-act="again"]').click()
  landed(page, expect, "shipper", "Role shipper created")
  assert len(acts.sent(stand, "new")) == 1


def test_a_create_done_with_its_answer_lost_is_sent_once(still_page):
  opened, expect = still_page
  stand = acts.the_stand()
  stand.fails.lost.add(NEW)
  page, box = filled(opened, stand)
  readable = acts.unread(page, "new")
  send(box)
  fail = told(expect, box, "Role shipper may not have been created", "The connection dropped before the API answered.", READS)
  fail.locator('[data-act="again"]').click()
  fail = told(expect, box, "Role shipper may not have been created", acts.UNREAD, READS)
  assert len(acts.sent(stand, "new")) == 1
  readable()
  fail.locator('[data-act="again"]').click()
  landed(page, expect, "shipper", "Role shipper created")
  assert len(acts.sent(stand, "new")) == 1


@acts.DOUBTS
@pytest.mark.parametrize("done", [True, False], ids=["done", "never done"])
def test_a_failure_that_says_nothing_sure_is_read_before_it_is_sent_again(still_page, answer, why, done):
  opened, expect = still_page
  stand = acts.the_stand()
  (stand.fails.broken if done else stand.fails.answer)[NEW] = answer
  page, box = filled(opened, stand)
  readable = acts.unread(page, "new") if done else lambda: None
  send(box)
  fail = told(expect, box, "Role shipper may not have been created", why, READS)
  readable()
  stand.fails.answer.clear()
  fail.locator('[data-act="again"]').click()
  landed(page, expect, "shipper", "Role shipper created")
  assert len(acts.sent(stand, "new")) == (1 if done else 2)


def test_a_sign_in_that_ended_offers_to_sign_in_with_nothing_lost(still_page):
  opened, expect = still_page
  stand = acts.the_stand()
  stand.fails.answer[NEW] = acts.outcomes.ENDED
  page, box = filled(opened, stand)
  page.evaluate("() => { window.oidc.UserManager.prototype.signinRedirect = (asked) => { window.__signin = asked; return Promise.resolve(); }; }")
  send(box)
  fail = told(expect, box, "Role shipper was not created", "Your session ended: sign in again.", roles.COPY)
  expect(fail.locator("button")).to_have_text(["Sign in again"])
  fail.locator('[data-act="signin"]').click()
  page.wait_for_function("() => window.__signin && window.__signin.state.route === window.location.hash")
  acts.typed(expect, box, "new")


def test_the_name_chosen_after_a_lost_create_is_made_only_once_the_first_is_told(still_page):
  opened, expect = still_page
  stand = acts.the_stand()
  stand.fails.lost.add(NEW)
  page, box = filled(opened, stand)
  readable = acts.unread(page, "new")
  send(box)
  told(expect, box, "Role shipper may not have been created", "The connection dropped before the API answered.", READS)
  readable()
  box.locator('input[name="name"]').fill("packer")
  send(box)
  expect(box.locator('.role-form > .nk-notice[role="alert"]')).to_have_text("Role shipper was created by the try before this one. Save again to create this one too.")
  expect(box.locator(".nk-form-dialog-fail")).to_be_hidden()
  send(box)
  landed(page, expect, "packer", "Role packer created")


def test_a_change_refused_over_the_role_a_lost_create_made_never_says_it_was_not_created(still_page):
  opened, expect = still_page
  stand = acts.the_stand()
  stand.fails.lost.add(NEW)
  page, box = filled(opened, stand)
  readable = acts.unread(page, "new")
  send(box)
  told(expect, box, "Role shipper may not have been created", "The connection dropped before the API answered.", READS)
  readable()
  stand.fails.answer[NEW] = roles.refused(403, "Forbidden", roles.MORE)
  roles.add_rule(page, "release", ["releases"], ["create"])
  send(box)
  expect(box.locator(".nk-form-dialog-fail b")).to_have_text("Role shipper was created, without the last change")


def test_a_create_an_approval_holds_is_told_after_its_answer_was_lost(still_page):
  opened, expect = still_page
  stand = acts.the_stand()
  roles.held_by_gate(stand, roles.ROLES, stand.roles)
  page, box = filled(opened, stand)
  readable = acts.unread(page, "new")
  stand.after = lambda method, path: stand.dropped.add((method, path)) if acts.Fails.is_of(NEW, method, path) else None
  send(box)
  fail = told(expect, box, "Role shipper may not have been created", "The connection dropped before the API answered.", READS)
  readable()
  fail.locator('[data-act="again"]').click()
  expect(page.locator(".nk-snack")).to_contain_text("Role shipper waits for approval")
  expect(box).to_have_count(0)
  assert len(acts.sent(stand, "new")) == 1


def test_a_held_create_whose_answer_was_lost_is_told_as_waiting_once_another_is_chosen(still_page):
  opened, expect = still_page
  stand = acts.the_stand()
  roles.held_by_gate(stand, roles.ROLES, stand.roles)
  page, box = filled(opened, stand)
  readable = acts.unread(page, "new")
  stand.after = lambda method, path: stand.dropped.add((method, path)) if acts.Fails.is_of(NEW, method, path) else None
  send(box)
  told(expect, box, "Role shipper may not have been created", "The connection dropped before the API answered.", READS)
  readable()
  box.locator('input[name="name"]').fill("ana")
  send(box)
  expect(box.locator('.role-form > .nk-notice[role="alert"]')).to_have_text("Role shipper was asked for by the try before this one, and waits for approval. Save again to create this one too.")
  assert len(acts.sent(stand, "new")) == 1


def test_a_role_refused_since_it_is_not_approved_says_so_in_the_form(still_page):
  opened, expect = still_page
  stand = acts.the_stand()
  stand.fails.answer[NEW] = roles.refused(409, "Held", "it takes no change before it is approved")
  page, box = filled(opened, stand)
  send(box)
  expect(box.locator('.nk-notice[role="alert"]:not([hidden])')).to_have_text("It is not approved, so it takes no change.")
  expect(box.locator(".nk-form-dialog-fail")).to_be_hidden()
  acts.typed(expect, box, "new")


def test_who_left_the_screen_while_it_saved_is_not_brought_back(still_page):
  opened, expect = still_page
  stand = acts.the_stand()
  page, box = filled(opened, stand)
  gate = stand.gates[NEW] = threading.Event()
  with page.expect_request(lambda request: request.method == "PUT"):
    send(box)
  page.evaluate("() => { window.location.hash = '#/teams'; }")
  expect(page.locator("#teams")).to_be_visible()
  gate.set()
  expect(box).to_have_count(0)
  expect(page.locator(".nk-snack-text")).to_have_text("Role shipper created")
  page.wait_for_load_state("networkidle")
  expect(page).to_have_url(acts.re.compile("#/teams"))


# ---- The rules of a role.
def form_of(still_page, stand=None, size=DESK, scheme="light"):
  page = roles.opened_on(still_page[0], stand or roles.roles_stand(), size, scheme=scheme)
  roles.new_role(page)
  roles.write_rule(page)
  box = page.locator(DIALOG)
  return page, box, box.locator('input[name="reef"]'), box.locator(".nk-search-list-options li")


def test_the_reefs_are_searched_by_their_name_and_their_kinds(still_page):
  expect = still_page[1]
  page, box, reef, options = form_of(still_page)
  reef.click()
  expect(options).to_have_count(5)
  expect(options.first.locator("b")).to_have_text("Every Reef")
  expect(options.nth(4)).to_contain_text("2 kinds: Members, Teams")
  # What takes them all is never what typing leads to, though its own words say "installed" and its name "Reef".
  for typed in ("re", "every", "inst"):
    reef.fill(typed)
    expect(box.locator('.nk-search-list-options [data-id="*"][aria-selected="true"]')).to_have_count(0)
    page.keyboard.press("Enter")
    expect(reef).to_have_value({"re": "release"}.get(typed, typed))
  reef.fill("every")
  page.keyboard.press("ArrowDown")
  page.keyboard.press("Enter")
  expect(reef).to_have_value("Every Reef")
  reef.fill("")
  reef.press_sequentially("memb")
  expect(options).to_have_count(1)
  page.keyboard.press("Enter")
  expect(reef).to_have_value("teams")
  expect(options).to_have_count(1)
  expect(options.first).to_be_hidden()
  # Enter chose a Reef, and sent nothing.
  expect(box.locator(".nk-form-dialog-status")).to_have_text("")
  expect(box.locator('[data-chips="kinds"] .role-tick')).to_have_text(["Members", "Teams"])
  reef.fill("zzz")
  expect(options).to_have_text(['No Reef matches "zzz".'])
  # Escape closes the list, and not the form.
  page.keyboard.press("Escape")
  expect(options.first).to_be_hidden()
  expect(box).to_be_visible()
  expect(page.locator(".nk-dialog")).to_have_count(0)
  reef.fill("")
  page.keyboard.press("ArrowDown")
  page.keyboard.press("ArrowDown")
  expect(options.nth(1)).to_have_attribute("aria-selected", "true")
  page.keyboard.press("Enter")
  expect(reef).to_have_value("build")


def test_what_a_reef_publishes_is_text(still_page):
  expect = still_page[1]
  stand = roles.roles_stand()
  evil = "<img src=x onerror=window.pwned=1>"
  stand.reads[roles.KINDS] = (200, {"items": [*roles.OFFERED, {"reef": evil, "kind": evil, "plural": evil}]})
  page, box, reef, options = form_of(still_page, stand)
  reef.click()
  options.filter(has_text="onerror").click()
  expect(box.locator('[data-chips="kinds"] .role-tick')).to_have_count(1)
  box.locator('[data-chips="kinds"] .role-tick input').click()
  box.locator('[data-chips="verbs"] [data-id="see"]').click()
  box.locator('[data-act="rule-add"]').click()
  expect(box.locator(".role-rule-item")).to_have_count(1)
  expect(box.locator("img")).to_have_count(0)
  page.wait_for_function("() => window.pwned === undefined")


@pytest.mark.parametrize("size", [PHONE, DESK], ids=["phone", "desk"])
def test_add_rule_points_at_the_field_that_is_missing(still_page, size):
  expect = still_page[1]
  page, box, reef, _ = form_of(still_page, size=size)
  add, errors = box.locator('[data-act="rule-add"]'), box.locator(".role-editor .nk-field-error:not([hidden])")
  add.click()
  expect(reef).to_be_focused()
  expect(reef).to_have_attribute("aria-invalid", "true")
  expect(errors).to_have_text(["Choose the Reef this rule is about.", "Choose what it may do: one action at least, or Everything."])
  roles.choose_reef(page, "build")
  expect(errors).to_have_text(["Choose what it may do: one action at least, or Everything."])
  roles.chip(page, "verbs", "see").click()
  expect(errors).to_have_count(0)
  add.click()
  expect(errors).to_have_text(["Choose what: one kind at least, or All of them."])
  expect(roles.chip(page, "kinds", "*")).to_be_focused()
  expect(box.locator('fieldset[data-chips="kinds"]')).to_have_attribute("data-invalid", "")
  users.shot(page, "new-dialog-missing", size)
  roles.chip(page, "kinds", "builds").click()
  add.click()
  expect(box.locator(".role-rule-item")).to_have_count(1)
  expect(box.locator('[data-act="add-rule"]')).to_be_focused()


def test_all_of_them_stands_apart_and_gives_back_what_it_covered(still_page):
  expect = still_page[1]
  page, box, _, _ = form_of(still_page)
  roles.choose_reef(page, "teams")
  whole, members = roles.chip(page, "kinds", "*"), roles.chip(page, "kinds", "members")
  members.click()
  expect(whole).to_have_role("switch")
  page.wait_for_function(GROUNDS, arg=[".role-all", ".role-tick", False])
  whole.click()
  for kind in ("members", "teams"):
    expect(roles.chip(page, "kinds", kind)).to_be_checked()
    expect(roles.chip(page, "kinds", kind)).to_be_disabled()
  whole.click()
  expect(members).to_be_checked()
  expect(members).to_be_enabled()
  expect(roles.chip(page, "kinds", "teams")).not_to_be_checked()
  roles.choose_reef(page, "*")
  expect(whole).to_be_checked()
  expect(whole).to_be_disabled()


def test_a_saved_rule_is_an_item_edited_and_deleted_in_its_place(still_page):
  expect = still_page[1]
  stand = acts.the_stand()
  page, box, reef, _ = form_of(still_page, stand)
  items = box.locator(".role-rule-item")
  roles.add_rule(page, "build", ["builds"], ["see"])
  roles.add_rule(page, "teams", ["teams"], ["*"])
  expect(items.locator("b")).to_have_text(["build", "teams"])
  expect(box.locator(".role-rules-count")).to_have_text("2 of 64")
  expect(box.locator(".role-sum li")).to_have_text(["build: See Builds.", "teams: Do everything with Teams."])
  users.shot(page, "new-dialog-rules", DESK)
  page.get_by_role("button", name="Edit the rule: See Builds.").click()
  expect(reef).to_be_focused()
  expect(reef).to_have_value("build")
  # In the place of the first, with the second after it.
  expect(box.locator(".role-rule-items > li").first).to_have_class("role-editor")
  roles.chip(page, "verbs", "create").click()
  box.locator('[data-act="rule-add"]').click()
  expect(items.locator(".role-rule-exact")).to_have_text(["build:builds:list,get,create", "teams:teams:*"])
  # The same rule twice is said, and not added.
  roles.add_rule(page, "teams", ["teams"], ["*"])
  expect(box.locator(".role-editor .nk-field-error:not([hidden])")).to_have_text("The role has this rule already.")
  box.locator('[data-act="rule-cancel"]').click()
  page.get_by_role("button", name="Delete the rule: See and create Builds.").click()
  expect(items).to_have_count(1)
  expect(box.locator('[data-act="rule-undo"]')).to_be_focused()
  page.keyboard.press("Enter")
  expect(items.locator("b")).to_have_text(["build", "teams"])
  box.locator('input[name="name"]').fill("shipper")
  send(box)
  landed(page, expect, "shipper", "Role shipper created")
  assert acts.sent(stand, "new")[0]["spec"]["rules"] == roles.rules("build:builds:list,get,create", "teams:teams:*")


def test_undo_waits_while_a_rule_is_written(still_page):
  """What is being written is never lost to it."""
  expect = still_page[1]
  page, box, reef, _ = form_of(still_page)
  items, undo = box.locator(".role-rule-item"), box.locator('[data-act="rule-undo"]')
  roles.add_rule(page, "build", ["builds"], ["see"])
  # The only one deleted: nothing is open over its Undo.
  box.locator('[data-act="rule-remove"]').click()
  expect(box.locator(".role-editor")).to_have_count(0)
  undo.click()
  expect(items).to_have_count(1)
  roles.add_rule(page, "teams", ["teams"], ["*"])
  box.locator('[data-act="rule-remove"]').first.click()
  expect(undo).to_be_enabled()
  box.locator('[data-act="rule-edit"]').click()
  expect(undo).to_be_disabled()
  box.locator('[data-act="rule-cancel"]').click()
  undo.click()
  expect(items.locator("b")).to_have_text(["build", "teams"])


def test_over_a_phone_s_keyboard_the_field_its_list_and_the_save_stay_in_sight(still_page):
  expect = still_page[1]
  page, box, reef, options = form_of(still_page, size=KEYS)
  reef.click()
  for part in (reef, options.first, options.nth(1), box.locator('[data-act="ok"]')):
    expect(part).to_be_in_viewport(ratio=1)
  held = page.evaluate("""() => {
    const at = (node) => document.querySelector(node).getBoundingClientRect();
    return at('.nk-search-list-options').bottom <= at('.nk-form-dialog-foot').top + 1 && at('.role-editor input[name="reef"]').top >= at('.nk-form-dialog-head').bottom;
  }""")
  assert held, "the field or its list is under the header or the foot"
  page.wait_for_function(roles.FINGERS, arg=DIALOG, timeout=5000)
  baseline.assert_no_overflow(page)
  users.shot(page, "new-dialog-keys", KEYS)


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("size", SIZES, ids=lambda size: str(size[0]))
def test_the_whole_form_fits_at_every_size(still_page, size, scheme):
  expect = still_page[1]
  page, box, _, _ = form_of(still_page, size=size, scheme=scheme)
  roles.add_rule(page, "environment", ["environments"], ["see", "connect"])
  roles.write_rule(page)
  roles.choose_reef(page, "teams")
  expect(box.locator(".role-rule-item")).to_have_count(1)
  baseline.assert_no_overflow(page)
  if size[0] < 840:
    page.wait_for_function(roles.FINGERS, arg=DIALOG, timeout=5000)
  box.locator('input[name="reef"]').click()
  assert not wcag.broken(page, f"new-dialog-form-{size[0]}x{size[1]}-{scheme}", "")
  users.shot(page, f"new-dialog-form-{scheme}", size)
