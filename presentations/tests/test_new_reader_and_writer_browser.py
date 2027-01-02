"""New reader, from its Topic, and New writer, from its Queue (#3741, static/credential-form.js; the forms of the mockup
docs/specs/portal-pattern/workload-secrets.html in the dialog of new-screens.html): a credential given to one Workload in one Environment, never
to a namespace. What the form sends is what its command says; the item it came from shows what it made; who may not sees no action; a refusal is
in the API's words; and after a lost answer only what was made since the try is the form's. What the dialog itself does is in
test_new_dialog_browser.py. The stand-in lists one as the API does (api/test_given_by_environment.py): by a name of its own, with whose
it is in status.givenTo and the uid its create answered. NEREUS_SHOTS=<folder> keeps a picture of each step. Skips when there is no browser."""
import datetime
import functools
import importlib.machinery
import importlib.util
import pathlib
import re

import pytest
import wcag

HERE = pathlib.Path(__file__).resolve().parent


def load(name, path):
  loader = importlib.machinery.SourceFileLoader(name, str(path))
  module = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
  loader.exec_module(module)
  return module


messaging = load("new_reader_messaging", HERE / "test_reef_messaging_screen_browser.py")
dialogs = load("new_reader_dialogs", HERE / "test_new_room_browser.py")
baseline, deletes, lists_page = messaging.baseline, messaging.deletes, messaging.lists_page
SCREEN_AT, ORDERS = messaging.SCREEN_AT, messaging.ORDERS
DIALOG, SIZES, PHONE, DESK = dialogs.DIALOG, dialogs.SIZES, dialogs.PHONE, dialogs.DESK
fits, error, create = dialogs.fits, dialogs.error, dialogs.create
KEPT, READS = dialogs.KEPT, dialogs.READS
PLUS = "#shell-fab"


def thing(name, phase=None, **spec):
  return {"metadata": {"name": name, "uid": f"uid-{name}"}, "spec": spec, "status": {"phase": phase} if phase else {}}


LISTS = {
  "catalog/workloads": [thing("checkout"), thing("hello"), thing("ledger")],
  "delivery/deliveries": [thing("hello-dev", workload="hello", environment="dev"), thing("hello-staging", workload="hello", environment="staging"),
                          thing("checkout-dev", workload="checkout", environment="dev"), thing("checkout-production", workload="checkout", environment="production")],
  "environment/environments": [thing("dev", "Ready"), thing("production", "Ready"), thing("staging", "Provisioning")],
}
# Each form, from what: the item it starts from, its button, what the person types beside the name and the Workload, and what is sent.
FORMS = {
  "reader": {"from": ("topics", ORDERS), "called": "orders", "spec": {"topic": ORDERS}, "flags": [f"--topic {ORDERS}"], "label": "New reader", "title": ("New Reader", "Reader"), "scope": "for Topic orders",
             "said": "Reader billing created for hello in dev", "row": "reader/hello@dev/billing"},
  "writer": {"from": ("queues", "jobs"), "called": "jobs", "spec": {"queue": "jobs", "subject": "orders"}, "flags": ["--queue jobs", "--subject orders"], "label": "New writer", "title": ("New Writer", "Writer"), "scope": "for Queue jobs",
             "said": "Writer billing created for hello in dev", "row": "hello@dev/billing"},
}
NAME = "hello.dev.billing"
ALL = {("create", each) for each in ("messaging/readers", "messaging/writers", "secrets/bindings")}


class Stand:
  """The writes of a Reader and a Writer given to a Workload, over the stand-in of the messaging screen's tests. held: what the next writes
  answer, (status, body), or "lost": taken, and the answer never comes. reads: what a read of one answers. rights: what can-i allows."""

  def __init__(self, page, lists=None, rights=None):
    self.page, self.lists, self.rights = page, {**LISTS, **(lists or {})}, ALL if rights is None else rights
    self.sent, self.asked, self.held, self.reads, self.kept = [], [], [], None, {}
    self.made = "2026-12-24T12:00:00Z"
    page.route(re.compile(r"/v1/(catalog/workloads|delivery/deliveries|environment/environments)$"), self.listed)
    page.route(re.compile(r"/v1/messaging/(readers|writers)/[^/?]*\."), self.answer)

  def over(self, inner):
    """Its can-i over the other stand-in's, which knows of no create."""
    self.stand = inner
    self.page.route(f"**{deletes.CAN_I}", self.can_i)

  def can_i(self, route):
    question = route.request.post_data_json
    self.asked.append(question)
    route.fulfill(status=200, json={"allowed": (question["verb"], f"{question['reef']}/{question['kinds']}") in self.rights and not question.get("owner")})

  def listed(self, route):
    found = self.lists[re.search(r"/v1/(\w+/\w+)$", route.request.url)[1]]
    route.fulfill(status=found[0], json=found[1]) if isinstance(found, tuple) else route.fulfill(status=200, json={"items": found})

  def give(self, plural, name, spec, since=None):
    """One as the API keeps it, and as its list says it."""
    workload, environment, _ = name.split(".")
    uid = f"uid-made-{len(self.kept)}"
    self.kept[(plural, name)] = {"metadata": {"name": name, "uid": uid, "creationTimestamp": since or self.made}, "spec": spec, "status": {"environment": environment}}
    drawn = f"{plural[:3]}-{len(self.kept)}a2b3c4d5e"
    self.stand.items[plural].append({"apiVersion": "messaging.getnereus.dev/v1alpha1", "kind": plural[:-1].title(), "metadata": {"name": drawn, "uid": uid, "creationTimestamp": since or self.made},
                                     "spec": spec, "status": {"owner": messaging.SHOP, "givenTo": dict(zip(("workload", "environment", "name"), name.split(".")))}})
    return self.kept[(plural, name)]

  def answer(self, route):
    plural, name, environment = re.search(r"/v1/messaging/(\w+)/([^/?]+)\?environment=([a-z0-9-]+)$", route.request.url).groups()
    assert name.split(".")[1] == environment
    if route.request.method == "GET":
      found = self.kept.get((plural, name))
      if self.reads:
        route.fulfill(status=self.reads[0], json=self.reads[1])
      else:
        route.fulfill(status=200, json={"object": found}) if found else route.fulfill(status=404, json=refusal("NotFound", f"{plural[:-1]} {name} does not exist"))
      return
    assert route.request.method == "PUT"
    body = route.request.post_data_json
    self.sent.append((f"{plural}/{name}?environment={environment}", body))
    held = self.held.pop(0) if self.held else None
    if isinstance(held, tuple):
      route.fulfill(status=held[0], json=held[1])
    elif (plural, name) in self.kept:
      route.fulfill(status=409, json=refusal("AlreadyExists", f"messaging/{plural}/hello@dev/billing already exists: see 'nereus messaging {plural[:-1]} get billing --workload hello --environment dev'"))
    else:
      made = self.give(plural, name, body["spec"])
      route.abort() if held == "lost" else route.fulfill(status=200, json={"result": "created", "object": made, "binding": {}, "files": ["billing/uri"], "variables": []})


def refusal(code, message):
  return {"error": {"code": code, "message": message}}


def item(lists_page, what, size=DESK, lang="en", scheme="light", **stand):
  """The Topic or the Queue the form starts from, opened by who may (rights: none, all of it)."""
  plural, name = FORMS[what]["from"]
  held = {}
  page, inner = messaging.opened_at(functools.partial(lists_page[0], touch=size[0] < 840), size, plural, scheme=scheme, first=lambda page: held.update(stand=Stand(page, **stand)))
  held["stand"].over(inner)
  page.evaluate("(hash) => { location.hash = hash; }", f"#/messaging/{plural}/{name}")
  page.locator(f'{SCREEN_AT}[data-can-delete="known"]').wait_for(timeout=8000)
  if lang != "en":
    messaging.in_portuguese(page)
  if what == "writer":
    page.locator(f"{SCREEN_AT} .nk-itab-list [role=tab]").nth(1).click()
  return page, held["stand"]


def action(page, what, size):
  """The button that opens it: a phone's +, a Queue's tab or the bar of a Topic."""
  if size[0] < 840:
    return page.locator(PLUS)
  return page.locator(f'{SCREEN_AT} .nk-itab-panel[data-panel="writers"] [data-act="new writer"]' if what == "writer" else '#shell-commands [data-act="new reader"]')


def opened(lists_page, what, size=DESK, **stand):
  page, api = item(lists_page, what, size, **stand)
  pressed(page, what, size)
  box = page.locator(DIALOG)
  box.wait_for()
  return page, api, box


def pressed(page, what, size):
  action(page, what, size).click()


def choose(box, name, value):
  field = box.locator(f'input[name="{name}"]')
  field.fill(value)
  field.press("Enter")


def filled(box, what, name="billing", workload="hello"):
  box.locator('input[name="name"]').fill(name)
  choose(box, "workload", workload)
  if what == "writer":
    box.locator('input[name="subject"]').fill("orders")


def made_now(page, api):
  now = datetime.datetime.now(datetime.timezone.utc)
  api.made = now.strftime("%Y-%m-%dT%H:%M:%SZ")
  page.evaluate("(now) => { Date.now = () => now; }", now.timestamp() * 1000)


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("size", SIZES, ids=lambda size: str(size[0]))
@pytest.mark.parametrize("what", FORMS)
def test_it_holds_at_every_size_open_filled_and_wrong(lists_page, what, size, scheme):
  _, expect = lists_page
  page, _ = item(lists_page, what, size, scheme=scheme)
  button = action(page, what, size)
  expect(button).to_be_visible()
  if size[0] < 840:
    page.wait_for_function("() => { const at = document.querySelector('#shell-fab').getBoundingClientRect(); return at.width >= 44 && at.height >= 44; }")
  baseline.assert_no_overflow(page)
  deletes.shot(page, f"{what}-from-{scheme}", size)
  pressed(page, what, size)
  box = page.locator(DIALOG)
  said = FORMS[what]
  expect(box).to_have_accessible_name(said["title"][0])
  expect(box.locator(".nk-form-dialog-title b")).to_have_text(said["title"][1])
  expect(box.locator(".nk-form-dialog-scope")).to_have_text(said["scope"])
  expect(box.locator('input[name="name"]')).to_be_focused()
  fits(page)
  # Its options open in the form, and the way to save stays in sight.
  box.locator('input[name="workload"]').click()
  expect(box.get_by_role("option")).to_have_count(3)
  fits(page)
  deletes.shot(page, f"{what}-list-{scheme}", size)
  page.keyboard.press("Escape")
  create(box)
  expect(box.locator(".nk-form-dialog-status")).to_have_text("4 fields to fix" if what == "writer" else "3 fields to fix")
  fits(page)
  deletes.shot(page, f"{what}-wrong-{scheme}", size)
  filled(box, what)
  # The Environment the form filled in itself is not wrong any more.
  expect(box.locator('input[name="environment"]')).to_have_value("dev")
  expect(error(box, "environment")).to_be_hidden()
  expect(box.locator(".nk-form-dialog-status")).to_have_text("")
  expect(box.locator(".nk-form-dialog-scope")).to_have_text("in Environment dev")
  fits(page)
  baseline.assert_no_overflow(page)
  for act in ("close", "cancel", "ok"):
    expect(box.locator(f'[data-act="{act}"]')).to_be_in_viewport(ratio=1)
  assert not wcag.broken(page, f"new-{what}-{size[0]}x{size[1]}-{scheme}", "")
  deletes.shot(page, f"{what}-filled-{scheme}", size)
  create(box)
  expect(box).to_have_count(0)
  expect(page.locator(f"{SCREEN_AT} [data-fresh]")).to_have_count(1)
  baseline.assert_no_overflow(page)
  deletes.shot(page, f"{what}-made-{scheme}", size)


@pytest.mark.parametrize("size", [PHONE, DESK], ids=lambda size: str(size[0]))
@pytest.mark.parametrize("what", FORMS)
def test_it_is_given_to_one_workload_and_the_item_shows_it(lists_page, what, size):
  _, expect = lists_page
  page, api, box = opened(lists_page, what, size)
  said = FORMS[what]
  expect(box.locator('input[name="source"]')).to_have_value(said["called"])
  expect(box.locator('input[name="source"]')).to_have_attribute("readonly", "")
  box.locator('[data-act="cli"]').click()
  command = page.locator(".nk-cli pre")
  hole = ["--subject <subject>"] if what == "writer" else []
  expect(command).to_have_text(f"$ nereus messaging {what} create <name> \\ " + " \\ ".join([said["flags"][0], *hole, "--workload <workload>", "--environment <environment>"]))
  page.keyboard.press("Escape")
  filled(box, what)
  box.locator('[data-act="cli"]').click()
  expect(command).to_have_text(f"$ nereus messaging {what} create billing \\ " + " \\ ".join([*said["flags"], "--workload hello", "--environment dev"]))
  # No file makes one, no namespace is asked, and none is said.
  expect(page.locator(".nk-cli")).not_to_contain_text("namespace")
  page.keyboard.press("Escape")
  expect(box.locator('[data-act="yaml"]')).to_have_count(0)
  expect(box).not_to_contain_text("namespace")
  create(box)
  expect(box).to_have_count(0)
  assert api.sent == [(f"{what}s/{NAME}?environment=dev", {"spec": said["spec"]})]
  fresh = page.locator(f"{SCREEN_AT} [data-fresh]")
  expect(fresh).to_have_count(1)
  expect(fresh).to_contain_text(said["row"])
  expect(fresh.locator(".nk-fresh")).to_have_text("New")
  page.wait_for_function("() => document.activeElement.closest('[data-fresh]')")
  snack = page.locator(".nk-snack")
  expect(snack.locator(".nk-snack-text")).to_have_text(said["said"])
  # Still marked once the lists are read again.
  messaging.read_again(page)
  page.wait_for_timeout(200)
  expect(fresh).to_have_count(1)
  snack.get_by_role("button", name="Open").click()
  page.wait_for_url(re.compile(rf"#/messaging/{what}s/dev/{what}s-1a2b3c4d5e$".replace(f"{what}s-", f"{what[:3]}-")))


@pytest.mark.parametrize("what, label, title, scope, row, notice", [
  ("reader", "Novo leitor", "Novo leitor", "para o tópico orders", "leitor/hello@dev/billing", "Leitor billing criado para hello em dev"),
  ("writer", "Novo escritor", "Novo escritor", "para a fila jobs", "hello@dev/billing", "Escritor billing criado para hello em dev"),
])
def test_in_portuguese(lists_page, what, label, title, scope, row, notice):
  _, expect = lists_page
  page, _ = item(lists_page, what, lang="pt-BR")
  expect(action(page, what, DESK)).to_have_accessible_name(label)
  pressed(page, what, DESK)
  box = page.locator(DIALOG)
  expect(box).to_have_accessible_name(title)
  expect(box.locator(".nk-form-dialog-scope")).to_have_text(scope)
  filled(box, what)
  expect(box.locator(".nk-form-dialog-scope")).to_have_text("no ambiente dev")
  create(box)
  expect(page.locator(f"{SCREEN_AT} [data-fresh]")).to_contain_text(row)
  expect(page.locator(".nk-snack-text")).to_have_text(notice)


@pytest.mark.parametrize("size", [PHONE, DESK], ids=lambda size: str(size[0]))
@pytest.mark.parametrize("what", FORMS)
@pytest.mark.parametrize("missing", ["it", "secrets/bindings"])
def test_who_may_not_sees_no_action(lists_page, what, size, missing):
  """The API asks for both rights on the whole installation: one alone draws nothing."""
  _, expect = lists_page
  both = {("create", f"messaging/{what}s"), ("create", "secrets/bindings")}
  page, api = item(lists_page, what, size, rights=both)
  expect(action(page, what, size)).to_be_visible()
  asked = [each for each in api.asked if each["verb"] == "create" and each["kinds"] in (f"{what}s", "bindings")]
  assert len(asked) == 2 and not any("owner" in each for each in asked)
  page, _ = item(lists_page, what, size, rights={each for each in both if each[1] != (f"messaging/{what}s" if missing == "it" else missing)})
  page.locator(f'{SCREEN_AT}[data-can-delete="known"]').wait_for()
  expect(action(page, what, size)).to_be_hidden()


def test_a_phone_s_plus_is_the_open_tab_s(lists_page):
  _, expect = lists_page
  page, _ = item(lists_page, "writer", PHONE)
  expect(page.locator(PLUS)).to_have_accessible_name("New writer")
  expect(page.locator(f'{SCREEN_AT} .nk-itab-panel [data-act="new writer"]')).to_have_count(0)
  tabs = page.locator(f"{SCREEN_AT} .nk-itab-list [role=tab]")
  for at in (0, 2):
    tabs.nth(at).click()
    expect(page.locator(PLUS)).to_be_hidden()
  tabs.nth(1).click()
  expect(page.locator(PLUS)).to_be_visible()


def test_the_environments_are_the_workload_s_and_one_delivered_nowhere_says_so(lists_page):
  _, expect = lists_page
  page, api, box = opened(lists_page, "reader")
  environment = box.locator('input[name="environment"]')
  # Two places: the person picks.
  choose(box, "workload", "checkout")
  expect(environment).to_have_value("")
  environment.click()
  expect(box.get_by_role("option")).to_have_text([re.compile("^dev"), re.compile("^production")])
  choose(box, "environment", "production")
  # Another Workload does not run there, and the one chosen stays. Of its two places one is still being made, and says so.
  choose(box, "workload", "hello")
  expect(environment).to_have_value("production")
  environment.click()
  expect(box.get_by_role("option").nth(1)).to_contain_text("Still being made")
  page.keyboard.press("Escape")
  choose(box, "workload", "ledger")
  expect(environment).to_have_value("production")
  expect(box.get_by_text("ledger is not delivered to an Environment yet: the credential arrives with its first delivery.")).to_be_visible()
  box.locator('input[name="name"]').fill("billing")
  create(box)
  expect(box).to_have_count(0)
  assert [path for path, _ in api.sent] == ["readers/ledger.production.billing?environment=production"]


@pytest.mark.parametrize("status, said", [
  (403, "You may not list them all here. Type the whole name: it is checked when you create."),
  (503, "They could not all be read. Type the whole name, or try again."),
])
def test_lists_that_are_not_read_are_said_and_a_whole_name_is_sent_as_typed(lists_page, status, said):
  _, expect = lists_page
  answer = (status, refusal("Forbidden", "raw words"))
  page, api, box = opened(lists_page, "writer", lists=dict.fromkeys(LISTS, answer))
  expect(box.locator(".role-lookup")).to_contain_text(said)
  again = box.locator('[data-act="look-again"]')
  expect(again).to_have_count(1 if status == 503 else 0)
  filled(box, "writer")
  box.locator('input[name="environment"]').fill("dev")
  if status == 503:
    api.lists = LISTS
    again.click()
    expect(box.locator(".role-lookup")).to_be_empty()
    expect(box.locator('input[name="workload"]')).to_have_value("hello")
  create(box)
  expect(box).to_have_count(0)
  assert [path for path, _ in api.sent] == [f"writers/{NAME}?environment=dev"]


def test_what_is_wrong_is_said_under_its_field_and_nothing_is_sent(lists_page):
  _, expect = lists_page
  page, api, box = opened(lists_page, "writer")
  create(box)
  for name, why in (("name", "Type a name."), ("workload", "Choose a Workload."), ("environment", "Choose an Environment."), ("subject", "Type a subject.")):
    expect(error(box, name)).to_have_text(why)
  expect(box.locator('input[name="name"]')).to_be_focused()
  filled(box, "writer", name="Billing Team")
  box.locator('input[name="subject"]').fill("orders.eu")
  create(box)
  expect(error(box, "name")).to_have_text("A name takes lowercase letters, digits and '-', at most 63.")
  expect(error(box, "subject")).to_have_text("A subject is one word of letters, digits, '-' and '_'.")
  assert api.sent == []
  box.locator('input[name="name"]').fill("billing")
  # The API keeps it for the platform's own writer.
  box.locator('input[name="subject"]').fill("*")
  create(box)
  expect(error(box, "subject")).to_be_visible()
  assert api.sent == []
  box.locator('input[name="subject"]').fill("orders-eu")
  create(box)
  expect(box).to_have_count(0)
  assert api.sent[0][1] == {"spec": {"queue": "jobs", "subject": "orders-eu"}}


@pytest.mark.parametrize("what, status, code, message, why", [
  ("reader", 422, "TopicShared", f"messaging/readers/hello@dev/billing: topic {ORDERS} is shared, so anyone reaching NATS reads it already; a reader reads a topic with access owner. Nothing was changed.",
   "Topic orders is shared, so anyone reaching NATS reads it already; a reader reads a topic with access owner."),
  ("writer", 409, "EnvironmentNotReady", "environment dev is not Ready yet: nothing was changed.", "Environment dev is not Ready yet: nothing was changed."),
  ("writer", 404, "NotFound", "workload hello does not exist: see 'nereus workload list'", "Workload hello does not exist."),
  ("writer", 503, "ReefMissing", "messaging/writers/hello@dev/billing: the secrets reef is not installed, and a Workload gets a writer's credential through it: run 'nereus reef apply secrets', then "
   "'nereus nereid apply <nereid> --reef secrets'. A writer with --namespace needs no secrets reef. Nothing was changed.",
   "The secrets reef is not installed, and a Workload gets a writer's credential through it."),
  ("writer", 403, "Forbidden", "ana may not create a writer for a Workload: it takes create on messaging/writers at the whole installation. To see what you may do, run:\n  nereus can-i create messaging/writers",
   "Ana may not create a writer for a Workload: it takes create on messaging/writers at the whole installation."),
])
def test_a_refusal_is_said_over_the_form_in_the_api_s_words_and_keeps_what_was_typed(lists_page, what, status, code, message, why):
  _, expect = lists_page
  page, api, box = opened(lists_page, what)
  api.held = [(status, refusal(code, message))]
  filled(box, what)
  create(box)
  fail = box.locator(".nk-form-dialog-fail")
  expect(fail.locator("b")).to_have_text(f"{what.title()} billing was not created")
  expect(fail.locator("p")).to_have_text([why, "Ask an administrator." if code == "ReefMissing" else KEPT])
  expect(box.locator('input[name="workload"]')).to_have_value("hello")
  fail.locator('[data-act="again"]').click()
  expect(box).to_have_count(0)
  assert len(api.sent) == 2


def test_one_that_is_there_already_is_never_taken_for_this_form_s(lists_page):
  _, expect = lists_page
  page, api, box = opened(lists_page, "writer")
  made_now(page, api)
  api.give("writers", NAME, {"queue": "jobs", "subject": "orders"}, "2026-12-01T10:00:00Z")
  # The first answer never comes, and nothing was made by it: what is there is somebody else's, though it is the same.
  api.held = [(503, refusal("Unavailable", "raw words"))]
  filled(box, "writer")
  create(box)
  expect(box.locator(".nk-form-dialog-fail b")).to_have_text("Writer billing may not have been created")
  box.locator('.nk-form-dialog-fail [data-act="again"]').click()
  expect(box.locator(".nk-form-dialog-fail b")).to_have_text("Writer billing was not created")
  expect(box.locator(".nk-form-dialog-fail p").first).to_have_text("hello@dev/billing already exists.")
  expect(page.locator(".nk-snack")).to_have_count(0)


@pytest.mark.parametrize("what", FORMS)
def test_a_lost_answer_is_settled_by_a_read_and_it_is_made_once(lists_page, what):
  _, expect = lists_page
  page, api, box = opened(lists_page, what)
  made_now(page, api)
  api.held, api.reads = ["lost"], (503, refusal("Unavailable", "raw words"))
  filled(box, what)
  create(box)
  fail = box.locator(".nk-form-dialog-fail")
  expect(fail.locator("b")).to_have_text(f"{what.title()} billing may not have been created")
  expect(fail.locator("p").last).to_have_text(READS)
  api.reads = None
  fail.locator('[data-act="again"]').click()
  expect(box).to_have_count(0)
  expect(page.locator(".nk-snack-text")).to_have_text(FORMS[what]["said"])
  expect(page.locator(f"{SCREEN_AT} [data-fresh]")).to_contain_text(FORMS[what]["row"])
  assert len(api.sent) == 1


def test_what_was_changed_after_a_lost_answer_says_that_one_was_made_and_never_changes(lists_page):
  _, expect = lists_page
  page, api, box = opened(lists_page, "writer")
  made_now(page, api)
  api.held, api.reads = ["lost"], (503, refusal("Unavailable", "raw words"))
  filled(box, "writer")
  create(box)
  expect(box.locator(".nk-form-dialog-fail")).to_be_visible()
  api.reads = None
  box.locator('input[name="subject"]').fill("returns")
  create(box)
  expect(box.locator(".role-form > .nk-notice")).to_have_text("billing was created by the try before this one, and never changes. Give this one another name.")
  assert len(api.sent) == 1
  # Another name is another one: the first is said before it goes.
  box.locator('input[name="name"]').fill("returns")
  create(box)
  expect(box.locator(".role-form > .nk-notice")).to_have_text("billing was created for hello in dev by the try before this one. Create again to make this one too.")
  create(box)
  expect(box).to_have_count(0)
  assert [path for path, _ in api.sent] == [f"writers/{NAME}?environment=dev", "writers/hello.dev.returns?environment=dev"]


def test_one_left_half_made_says_so_and_the_same_create_ends_it(lists_page):
  _, expect = lists_page
  page, api, box = opened(lists_page, "writer")
  made_now(page, api)
  api.held = [(503, refusal("Unfinished", "messaging/writers/hello@dev/billing is half made, and no code can read its credential: run the same command again to finish it, or take it back:\n  nereus messaging writer delete billing"))]
  api.reads = (200, {"object": {"metadata": {"name": NAME, "creationTimestamp": api.made}, "spec": {"queue": "jobs", "subject": "orders"}, "status": {"phase": "Unfinished"}}})
  filled(box, "writer")
  create(box)
  fail = box.locator(".nk-form-dialog-fail")
  expect(fail.locator("p").last).to_have_text("Create again to finish it.")
  expect(fail.locator("p").first).to_have_text("hello@dev/billing is half made, and no code can read its credential.")
  fail.locator('[data-act="again"]').click()
  expect(box).to_have_count(0)
  assert len(api.sent) == 2


DELETE = "\n  nereus messaging writer delete billing --workload hello --environment dev"
ELSE, SENT_AGAIN = {"en": "Use another name, or delete the half-made one.", "pt-BR": "Use outro nome, ou apague o que ficou pela metade."}, {"en": "Create again once it is gone.", "pt-BR": "Crie de novo quando ele sumir."}


@pytest.mark.parametrize("lang", ["en", "pt-BR"])
@pytest.mark.parametrize("status, message, why, ends", [
  (409, f"messaging/writers/hello@dev/billing was left half made more than once: wait for the creates that run now, or take it back:{DELETE}",
   "hello@dev/billing was left half made more than once.", {"en": "Wait a moment, then create again.", "pt-BR": "Espere um momento e crie de novo."}),
  # Each as nereus.workload_credentials says it (test_credential_form.mjs holds the words to it).
  (409, f"messaging/writers/hello@dev/billing was left half made by another create, with another queue or subject: run that command again, or take it back:{DELETE}",
   "hello@dev/billing was left half made by another create, with another queue or subject.", ELSE),
  (409, f"messaging/writers/hello@dev/billing was left half made, and its queue was made again or given another owner since. Take it back, then create it again:{DELETE}",
   "hello@dev/billing was left half made, and its queue was made again or given another owner since.", ELSE),
  (409, "messaging/writers/hello@dev/billing was left half made, and is being deleted: run the command again once it is gone. Nothing was changed.",
   "hello@dev/billing was left half made, and is being deleted.", SENT_AGAIN),
  (503, "messaging/writers/hello@dev/billing: another request took the name, and the writer made here could not be deleted: it is left, and no code can read its credential. "
        f"To remove it, and what has the name now if that is a writer:{DELETE}",
   "Another request took the name, and the writer made here could not be deleted: it is left, and no code can read its credential.", ELSE),
], ids=["twice", "another-spec", "another-queue", "going", "taken"])
def test_one_half_made_that_this_create_cannot_end_says_what_does(lists_page, lang, status, message, why, ends):
  _, expect = lists_page
  page, api = item(lists_page, "writer", lang=lang)
  pressed(page, "writer", DESK)
  box = page.locator(DIALOG)
  api.held = [(status, refusal("Unfinished", message))]
  filled(box, "writer")
  create(box)
  expect(box.locator(".nk-form-dialog-fail p")).to_have_text([why, ends[lang]])


LONG = {"real": ("orders-writer-main", "checkout-service-api", "production-europe"), "limit": ("n" * 63, "w" * 63, "e" * 63)}
# What is cut, covered or too small in the row just made and the others of its list, by the boxes of its words.
COVERED = """() => {
  const row = document.querySelector('[data-fresh]');
  const words = (node) => { const all = document.createRange(); all.selectNodeContents(node); return [...all.getClientRects()].filter((each) => each.width); };
  const meets = (a, b) => a.left < b.right - 0.5 && b.left < a.right - 0.5 && a.top < b.bottom - 0.5 && b.top < a.bottom - 0.5;
  const wrong = [];
  const link = row.matches('a') ? row : row.querySelector('a');
  const name = row.matches('a') ? [...row.querySelector('.nk-row-title').childNodes].find((each) => each.nodeType === 3) : link;
  const parts = { name: words(name), ...Object.fromEntries(['.nk-fresh', '.nk-state, .nk-state-chip, [data-state]', 'td:last-child', '.nk-row-line'].map((each) => [each, [...row.querySelectorAll(each)].flatMap(each.startsWith('td') || each === '.nk-row-line' ? words : (node) => [node.getBoundingClientRect()])])) };
  const all = Object.entries(parts);
  all.forEach(([one, boxes], at) => all.slice(at + 1).forEach(([other, others]) => boxes.some((a) => others.some((b) => meets(a, b))) && wrong.push(`${one} meets ${other}`)));
  const place = row.getBoundingClientRect();
  all.forEach(([one, boxes]) => boxes.some((each) => each.left < -0.5 || each.right > innerWidth + 0.5 || each.top < place.top - 0.5 || each.bottom > place.bottom + 0.5) && wrong.push(`${one} leaves its row`));
  for (const node of [row, ...row.querySelectorAll('*')]) {
    if (getComputedStyle(node).overflowX !== 'visible' && node.scrollWidth > node.clientWidth + 1) { wrong.push(`${node.className} is cut`); }
  }
  if (link.getBoundingClientRect().height < 44) { wrong.push('the link is under 44'); }
  return wrong;
}"""


@pytest.mark.parametrize("length", LONG)
@pytest.mark.parametrize("size", SIZES, ids=lambda size: str(size[0]))
@pytest.mark.parametrize("what", FORMS)
def test_a_long_name_wraps_with_nothing_cut_or_covered(lists_page, what, size, length):
  _, expect = lists_page
  name, workload, environment = LONG[length]
  lists = {"catalog/workloads": [thing(workload)], "environment/environments": [thing(environment, "Ready")], "delivery/deliveries": [thing("one", workload=workload, environment=environment)]}
  page, _, box = opened(lists_page, what, size, lists=lists)
  filled(box, what, name, workload)
  create(box)
  expect(box).to_have_count(0)
  expect(page.locator(f"{SCREEN_AT} [data-fresh]")).to_contain_text(f"{workload}@{environment}/{name}")
  deletes.shot(page, f"{what}-long-{length}", size)
  wrong = page.evaluate(COVERED)
  assert wrong == []
  baseline.assert_no_overflow(page)


@pytest.mark.parametrize("deliveries", [[], (403, refusal("Forbidden", "raw words"))], ids=["nowhere", "unlisted"])
def test_an_environment_chosen_first_stays_when_nothing_says_the_workload_runs_elsewhere(lists_page, deliveries):
  _, expect = lists_page
  page, api, box = opened(lists_page, "reader", lists={"delivery/deliveries": deliveries})
  choose(box, "environment", "production")
  filled(box, "reader", workload="ledger")
  expect(box.locator('input[name="environment"]')).to_have_value("production")
  create(box)
  expect(box).to_have_count(0)
  assert [path for path, _ in api.sent] == ["readers/ledger.production.billing?environment=production"]


@pytest.mark.parametrize("lang, said", [
  ("en", "hello is not delivered to production yet: the credential arrives with its first delivery there."),
  ("pt-BR", "hello ainda não está entregue em production: a credencial chega com a primeira entrega ali."),
])
@pytest.mark.parametrize("size", [PHONE, DESK], ids=lambda size: str(size[0]))
def test_an_environment_the_person_chose_is_never_replaced(lists_page, size, lang, said):
  """The API takes one where the Workload is not delivered yet, and the credential waits (workload_credentials.put reads no Delivery)."""
  _, expect = lists_page
  page, api = item(lists_page, "reader", size, lang=lang)
  pressed(page, "reader", size)
  box = page.locator(DIALOG)
  environment = box.locator('input[name="environment"]')
  choose(box, "environment", "production")
  # hello runs in dev and staging, and only dev is open.
  choose(box, "workload", "hello")
  expect(environment).to_have_value("production")
  expect(box.get_by_text(said)).to_be_visible()
  fits(page)
  deletes.shot(page, f"not-there-{lang}", size)
  # checkout runs there, and there is nothing to say.
  choose(box, "workload", "checkout")
  expect(environment).to_have_value("production")
  expect(box.get_by_text(re.compile("first delivery|primeira entrega"))).to_have_count(0)
  choose(box, "workload", "hello")
  box.locator('input[name="name"]').fill("billing")
  create(box)
  expect(box).to_have_count(0)
  assert [path for path, _ in api.sent] == ["readers/hello.production.billing?environment=production"]


def test_an_environment_the_form_filled_in_follows_the_workload_until_the_person_chooses_it(lists_page):
  _, expect = lists_page
  _, _, box = opened(lists_page, "reader", lists={"delivery/deliveries": [thing("a", workload="hello", environment="dev"), thing("b", workload="checkout", environment="production")]})
  environment = box.locator('input[name="environment"]')
  for workload, place in (("hello", "dev"), ("checkout", "production"), ("ledger", ""), ("hello", "dev")):
    choose(box, "workload", workload)
    expect(environment).to_have_value(place)
  choose(box, "environment", "dev")
  choose(box, "workload", "checkout")
  expect(environment).to_have_value("dev")


@pytest.mark.parametrize("what", FORMS)
def test_create_pressed_twice_sends_one_request(lists_page, what):
  _, expect = lists_page
  page, api, box = opened(lists_page, what)
  filled(box, what)
  box.locator('[data-act="ok"]').evaluate("(button) => { button.click(); button.click(); }")
  expect(box).to_have_count(0)
  expect(page.locator(f"{SCREEN_AT} [data-fresh]")).to_have_count(1)
  page.wait_for_timeout(300)
  assert len(api.sent) == 1


@pytest.mark.parametrize("what", FORMS)
def test_a_double_press_opens_one_form(lists_page, what):
  _, expect = lists_page
  page, _ = item(lists_page, what)
  action(page, what, DESK).evaluate("(button) => { button.click(); button.click(); }")
  expect(page.locator(DIALOG).first).to_be_visible()
  page.wait_for_timeout(300)
  expect(page.locator(DIALOG)).to_have_count(1)
  page.keyboard.press("Escape")
  expect(page.locator(DIALOG)).to_have_count(0)


def test_leaving_asks_only_once_something_was_typed_and_gives_the_focus_back(lists_page):
  _, expect = lists_page
  page, api, box = opened(lists_page, "reader")
  page.keyboard.press("Escape")
  expect(box).to_have_count(0)
  expect(action(page, "reader", DESK)).to_be_focused()
  pressed(page, "reader", DESK)
  box.locator('input[name="name"]').fill("billing")
  box.locator('[data-act="cancel"]').click()
  asks = page.locator("dialog.nk-dialog")
  expect(asks).to_contain_text("The reader is not created.")
  asks.locator('[data-act="ok"]').click()
  expect(box).to_have_count(0)
  assert api.sent == []


def test_what_a_list_says_is_text(lists_page):
  _, expect = lists_page
  page, _, box = opened(lists_page, "reader", lists={"environment/environments": [thing("dev", "Ready"), thing("<img src=x onerror=alert(1)>", "Ready")]})
  choose(box, "workload", "ledger")
  box.locator('input[name="environment"]').click()
  expect(box.get_by_role("option")).to_have_count(2)
  expect(box.locator("img")).to_have_count(0)
