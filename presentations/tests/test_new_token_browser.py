"""New token (#3746, static/credential-form.js; the form of the mockup docs/specs/portal-pattern/security-reefs.html in the dialog of new-screens.html),
and a Token given to one Workload in the list, opened and deleted. It is given to one Workload in one Environment, never to a namespace; what the
form sends is what its command says; its code reads a file, or a variable that restarts it every hour; who may not sees no action; a refusal is
in the API's words; no text has a token's value. What the three forms share is in test_new_reader_and_writer_browser.py too, and the platform's own
Tokens are in test_reef_authentication_screen_browser.py. The stand-in lists one as the API does (api/test_tokens_by_workload.py): by a name of
its own, with whose it is in status.givenTo. NEREUS_SHOTS=<folder> keeps a picture of each step. Skips when there is no browser."""
import copy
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


forms = load("new_token_forms", HERE / "test_reef_authentication_screen_form_browser.py")
shared = load("new_token_shared", HERE / "test_new_reader_and_writer_browser.py")
tokens, deletes, lists_page = forms.screen, forms.deletes, forms.lists_page
baseline, refusal, thing, choose = shared.baseline, shared.refusal, shared.thing, shared.choose
DIALOG, SIZES, PHONE, DESK, KEPT, READS = shared.DIALOG, shared.SIZES, shared.PHONE, shared.DESK, shared.KEPT, shared.READS
fits, error, create = shared.fits, shared.error, shared.create
SCREEN_AT = tokens.SCREEN_AT
TWO = pytest.mark.parametrize("size", [PHONE, DESK], ids=["phone", "desktop"])
LANGS = pytest.mark.parametrize("lang", ["en", "pt-BR"])
SPEC = {"repository": "example/app", "permissions": {"contents": "read", "packages": "write"}}
NAME, TITLE = "hello.dev.source", "hello@dev/source"
SENT = f"{NAME}?environment=dev"
DRAWN, HIDDEN = "tok-kt1q66bzsb", "tok-0a1b2c3d4e"
UNSEEN = "Given to a Workload you may not see"
COMMAND = "nereus authentication token create source --repository example/app --permission contents=read --permission packages=write"
TO_HELLO = "--workload hello --environment dev"
BOTH = ("authentication/tokens", "secrets/bindings")
ALL = {(verb, each) for verb in ("create", "apply", "delete") for each in BOTH}
# What stands for a minted token's value: no answer has one, so nothing on the screen looks like it.
VALUE = re.compile(r"gh[a-z]_[A-Za-z0-9]{8}")


def given(name=DRAWN, mark=None, spec=None, uid=None, created="2026-12-24T11:00:00Z", reason="Minted", message="the credential of hello@dev/source is there"):
  """A Token given to a Workload, as the list of GET /v1/authentication/tokens has it."""
  mark = mark or {"givenTo": {"workload": "hello", "environment": "dev", "name": "source"}}
  ready = {"type": "Ready", "status": "True" if reason == "Minted" else "False", "reason": reason, "message": message, "lastTransitionTime": created}
  return {"apiVersion": "authentication.getnereus.dev/v1alpha1", "kind": "Token", "metadata": {"name": name, "uid": uid or f"uid-{name}", "creationTimestamp": created, "generation": 1}, "spec": spec or SPEC,
          "status": {"phase": "Ready" if reason == "Minted" else "Failed", "mandate": "github", "observedGeneration": 1, "expiresAt": "2026-12-24T12:42:00Z", "conditions": [ready], **mark}}


class Stand:
  """The Tokens' routes the portal calls, the lists its form suggests from, and can-i. held: what the next writes answer, (status, body), or "lost":
  taken, and the answer never comes. reads: what a read of one answers. rights: what can-i allows."""

  def __init__(self, page, more=(), lists=None, rights=None):
    self.page, self.lists, self.rights = page, {**shared.LISTS, **(lists or {})}, ALL if rights is None else rights
    self.items, self.sent, self.gone, self.asked, self.held, self.reads, self.kept = [*copy.deepcopy(tokens.TOKENS), *more], [], [], [], [], None, {}
    self.made = "2026-12-24T12:00:00Z"
    page.route(re.compile(r"/v1/(catalog/workloads|delivery/deliveries|environment/environments)(\?.*)?$"), self.listed)
    page.route(re.compile(r"/v1/authentication/tokens"), self.answer)
    page.route(f"**{deletes.CAN_I}", self.can_i)

  def can_i(self, route):
    question = route.request.post_data_json
    self.asked.append(question)
    route.fulfill(status=200, json={"allowed": (question["verb"], f"{question['reef']}/{question['kinds']}") in self.rights})

  def listed(self, route):
    found = self.lists[re.search(r"/v1/(\w+/\w+)", route.request.url)[1]]
    route.fulfill(status=found[0], json=found[1]) if isinstance(found, tuple) else route.fulfill(status=200, json={"items": found})

  def give(self, name, body, since=None):
    uid, since = f"uid-made-{len(self.kept)}", since or self.made
    self.kept[name] = {"object": {"metadata": {"name": name, "uid": uid, "creationTimestamp": since}, "spec": body["spec"], "status": {"environment": name.split(".")[1]}}, "binding": {},
                       "files": [] if body.get("variables") else [f"{name.split('.')[2]}/token"], "variables": sorted(body.get("variables") or {})}
    mark = {"givenTo": dict(zip(("workload", "environment", "name"), name.split(".")))}
    self.items.append(given(f"tok-{len(self.kept)}a2b3c4d5e", mark, body["spec"], uid, since))
    return self.kept[name]

  def answer(self, route):
    address, method = re.search(r"/v1/authentication/tokens(?:/(.*))?$", route.request.url)[1], route.request.method
    if not address:
      assert method == "GET"
      route.fulfill(status=200, json={"items": self.items})
      return
    name = address.split("?")[0]
    if method == "DELETE":
      self.gone.append(address)
      to = [*name.split(".")]
      self.items = [each for each in self.items if each["metadata"]["name"] != name and [*(each.get("status", {}).get("givenTo") or {}).values()] != to]
      route.fulfill(status=200, json={"result": "deleted"})
    elif method == "GET":
      found = self.reads or ((200, self.kept[name]) if name in self.kept else (404, refusal("NotFound", f"token {name} does not exist")))
      route.fulfill(status=found[0], json=found[1])
    else:
      assert address == f"{name}?environment={name.split('.')[1]}"
      body = route.request.post_data_json
      self.sent.append((address, body))
      held = self.held.pop(0) if self.held else None
      if isinstance(held, tuple):
        route.fulfill(status=held[0], json=held[1])
      elif name in self.kept and held == "lost":
        route.abort()
      elif name in self.kept:
        route.fulfill(status=409, json=refusal("AlreadyExists", f"authentication/tokens/{TITLE} already exists: see 'nereus authentication token get source {TO_HELLO}'"))
      else:
        made = self.give(name, body)
        route.abort() if held == "lost" else route.fulfill(status=200, json={"result": "created", **made})


def listed(lists_page, size=DESK, lang="en", scheme="light", mandates=(forms.GITHUB,), name="", **stand):
  """The Tokens' list, or one of them opened."""
  entry = copy.deepcopy(tokens.ENTRY)
  entry["kinds"]["tokens"].update(apiVersion="authentication.getnereus.dev/v1alpha1", mandate=True, mandates=list(mandates), form=forms.FORM)
  page = functools.partial(lists_page[0], touch=size[0] < 840)(size, scheme, api=forms.forms.reefs.api(more=(entry,)))
  page.locator('#tabs [data-tab="authentication"]').wait_for(state="attached")
  api = Stand(page, **stand)
  # Of one the person may not see nothing is asked: the list's answers are waited for first.
  first = "" if name == HIDDEN else name
  page.evaluate("(hash) => { location.hash = hash; }", "#/authentication/tokens" + (f"/{first}" if first else ""))
  page.locator(f"{SCREEN_AT} .nk-split:not([data-loading])").wait_for()
  page.locator(f'{SCREEN_AT}[data-can-delete="known"]').wait_for()
  if name != first:
    page.evaluate("(hash) => { location.hash = hash; }", f"#/authentication/tokens/{name}")
    page.locator(f"{SCREEN_AT} .nk-itab-head").wait_for()
  if lang != "en":
    page.evaluate("(lang) => { for (const each of document.querySelectorAll('nereus-reef-screen')) each.lang = lang; }", lang)
  return page, api


def action(page):
  """What opens the form: a phone's +, and a button over the table on a desktop."""
  return page.locator(forms.forms.PLUS)


def opened(lists_page, size=DESK, **stand):
  page, api = listed(lists_page, size, **stand)
  action(page).click()
  box = page.locator(DIALOG)
  box.wait_for()
  return page, api, box


def filled(box, name="source", workload="hello", permissions="contents=read\npackages=write"):
  box.locator('[name="name"]').fill(name)
  box.locator('[name="repository"]').fill("example/app")
  box.locator('[name="permissions"]').fill(permissions)
  choose(box, "workload", workload)


def tall(page, piece):
  """On touch, what one presses is 44 px tall once it is drawn."""
  page.wait_for_function("(node) => node.getBoundingClientRect().height >= 44", arg=piece.element_handle())


def row(page, text):
  return page.locator(f"{SCREEN_AT} :is(.nk-data-table tbody tr, .nk-pane-row)", has_text=text)


def command(page, box, expect, line):
  box.locator('[data-act="cli"]').click()
  said = page.locator(".nk-cli pre").filter(visible=True)
  expect(said).to_have_text(re.compile(r"^\s*\$ " + r"[\s\\]+".join(re.escape(word) for word in line.split(" ")) + r"\s*$"))
  expect(page.locator(".nk-cli").filter(visible=True)).not_to_contain_text("namespace")
  page.keyboard.press("Escape")


def variable(box):
  box.locator("details.reef-variables summary").click()
  return box.locator('[name="variable"]')


def made_now(page, api):
  now = datetime.datetime.now(datetime.timezone.utc)
  api.made = now.strftime("%Y-%m-%dT%H:%M:%SZ")
  page.evaluate("(now) => { Date.now = () => now; }", now.timestamp() * 1000)


# ---- The form.

@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("size", SIZES, ids=lambda size: str(size[0]))
def test_it_holds_at_every_size_open_wrong_filled_and_made(lists_page, size, scheme):
  _, expect = lists_page
  page, _ = listed(lists_page, size, scheme=scheme)
  button = action(page)
  expect(button).to_be_visible()
  expect(button).to_have_accessible_name("New token")
  if size[0] < 840:
    tall(page, button)
  baseline.assert_no_overflow(page)
  deletes.shot(page, f"token-list-{scheme}", size)
  button.click()
  box = page.locator(DIALOG)
  expect(box).to_have_accessible_name("New Token")
  expect(box.locator(".nk-form-dialog-title b")).to_have_text("Token")
  expect(box.locator(".nk-form-dialog-scope")).to_have_text("for one Workload")
  expect(box.locator('[name="name"]')).to_be_focused()
  expect(box.locator(".nk-field-label").filter(visible=True)).to_have_text(["Name", "Repository", "Permissions", "Workload", "Environment"])
  fits(page)
  deletes.shot(page, f"token-form-{scheme}", size)
  create(box)
  expect(box.locator(".nk-form-dialog-status")).to_have_text("5 fields to fix")
  for name, why in (("name", "Type a name."), ("repository", "Type a repository."), ("permissions", "Type a permission, such as contents=read."), ("workload", "Choose a Workload."), ("environment", "Choose an Environment.")):
    expect(error(box, name)).to_have_text(why)
  fits(page)
  deletes.shot(page, f"token-wrong-{scheme}", size)
  filled(box)
  expect(box.locator('[name="environment"]')).to_have_value("dev")
  expect(box.locator(".nk-form-dialog-status")).to_have_text("")
  expect(box.locator(".nk-form-dialog-scope")).to_have_text("in Environment dev")
  expect(variable(box)).to_have_value("SOURCE_TOKEN")
  fits(page)
  if size[0] < 840:
    tall(page, box.locator("details.reef-variables summary"))
  baseline.assert_no_overflow(page)
  for act in ("close", "cancel", "ok"):
    expect(box.locator(f'[data-act="{act}"]')).to_be_in_viewport(ratio=1)
  assert not wcag.broken(page, f"new-token-{size[0]}x{size[1]}-{scheme}", "")
  box.locator('[name="variable"]').scroll_into_view_if_needed()
  deletes.shot(page, f"token-filled-{scheme}", size)
  create(box)
  expect(box).to_have_count(0)
  expect(page.locator(f"{SCREEN_AT} [data-fresh]")).to_have_count(1)
  baseline.assert_no_overflow(page)
  deletes.shot(page, f"token-made-{scheme}", size)


@TWO
def test_it_is_given_to_one_workload_and_the_list_shows_it(lists_page, size):
  _, expect = lists_page
  page, api, box = opened(lists_page, size)
  command(page, box, expect, "nereus authentication token create <name> --repository <account>/<name> --permission <permission>=<level> --workload <workload> --environment <environment>")
  filled(box)
  expect(box.locator(".credential-reads > .nk-field-help")).to_have_text("Its code reads the token from a file. The token is renewed every hour: each renewal changes the file in place, and nothing restarts.")
  command(page, box, expect, f"{COMMAND} {TO_HELLO}")
  # No namespace is asked or said, and no file makes one.
  expect(box).not_to_contain_text("namespace")
  expect(box.locator('[data-act="yaml"]')).to_have_count(0)
  create(box)
  expect(box).to_have_count(0)
  assert api.sent == [(SENT, {"spec": SPEC})]
  fresh = page.locator(f"{SCREEN_AT} [data-fresh]")
  expect(fresh).to_have_count(1)
  expect(fresh).to_contain_text(TITLE)
  expect(fresh.locator(".nk-fresh")).to_have_text("New")
  page.wait_for_function("(at) => { const root = document.querySelector(at).shadowRoot || document; return (root.activeElement || document.activeElement).closest('[data-fresh]'); }", arg="nereus-reef-screen:not([hidden])")
  snack = page.locator(".nk-snack")
  expect(snack.locator(".nk-snack-text")).to_have_text("Token source created for hello in dev")
  tokens.read_again(page)
  page.wait_for_timeout(200)
  expect(fresh).to_have_count(1)
  snack.get_by_role("button", name="Open").click()
  page.wait_for_url(re.compile("#/authentication/tokens/tok-1a2b3c4d5e$"))
  expect(page.get_by_text(TITLE, exact=True).filter(visible=True).first).to_be_visible()


def test_in_portuguese(lists_page):
  _, expect = lists_page
  page, _ = listed(lists_page, lang="pt-BR")
  expect(action(page)).to_have_accessible_name("Novo token")
  action(page).click()
  box = page.locator(DIALOG)
  expect(box).to_have_accessible_name("Novo token")
  expect(box.locator(".nk-form-dialog-scope")).to_have_text("para um Workload")
  expect(box.locator(".nk-field-label").filter(visible=True)).to_have_text(["Nome", "Repositório", "Permissões", "Workload", "Ambiente"])
  expect(box.locator(".credential-reads > .nk-field-help")).to_have_text("O código dele lê o token de um arquivo. O token é renovado a cada hora: cada renovação muda o arquivo no lugar, e nada reinicia.")
  filled(box)
  variable(box)
  expect(box.locator(".credential-reads > .nk-field-help")).to_have_text("O código dele lê o token da variável SOURCE_TOKEN. O token é renovado a cada hora, e cada renovação reinicia o Workload.")
  deletes.shot(page, "token-form-pt", DESK)
  create(box)
  expect(page.locator(f"{SCREEN_AT} [data-fresh]")).to_contain_text(TITLE)
  expect(page.locator(".nk-snack-text")).to_have_text("Token source criado para hello em dev")


@TWO
def test_a_variable_says_that_each_hour_restarts_the_workload_before_it_is_sent(lists_page, size):
  _, expect = lists_page
  page, api, box = opened(lists_page, size)
  filled(box)
  reads = box.locator(".credential-reads > .nk-field-help")
  held = variable(box)
  expect(reads).to_have_text("Its code reads the token from the variable SOURCE_TOKEN. The token is renewed every hour, and each renewal restarts the Workload.")
  # It follows the name until the person types one.
  box.locator('[name="name"]').fill("mirror")
  expect(held).to_have_value("MIRROR_TOKEN")
  held.fill("GITHUB_TOKEN")
  box.locator('[name="name"]').fill("source")
  expect(held).to_have_value("GITHUB_TOKEN")
  for name, why in (("1X", "Use letters, digits and '_', no digit first, 128 at most."), ("NEREUS_X", "The platform keeps this name: choose another.")):
    held.fill(name)
    create(box)
    expect(error(box, "variable")).to_have_text(why)
  assert api.sent == []
  held.fill("GITHUB_TOKEN")
  command(page, box, expect, f"{COMMAND} {TO_HELLO} --variable GITHUB_TOKEN=token")
  # Emptied, or closed, its code reads the file, and the form says that.
  held.fill("")
  expect(reads).to_contain_text("from a file")
  held.fill("GITHUB_TOKEN")
  box.locator("details.reef-variables summary").click()
  expect(reads).to_contain_text("from a file")
  command(page, box, expect, f"{COMMAND} {TO_HELLO}")
  box.locator("details.reef-variables summary").click()
  expect(held).to_have_value("GITHUB_TOKEN")
  create(box)
  expect(box).to_have_count(0)
  assert api.sent == [(SENT, {"spec": SPEC, "variables": {"GITHUB_TOKEN": "token"}})]


def test_what_is_wrong_is_said_under_its_field_and_nothing_is_sent(lists_page):
  _, expect = lists_page
  page, api, box = opened(lists_page)
  filled(box, name="Source Code")
  for repository in ("app", "example/app/more", "-x/app", "https://example.com/app"):
    box.locator('[name="repository"]').fill(repository)
    create(box)
    expect(error(box, "repository")).to_have_text("A repository is account/name, such as example/app.")
  expect(error(box, "name")).to_have_text("A name takes lowercase letters, digits and '-', at most 63.")
  for permissions, why in (("contents", '"contents" is no permission: write contents=read, with read, write or admin.'), ("contents=read\npackages=owner", '"packages=owner" is no permission: write contents=read, with read, write or admin.'),
                           ("contents=read\ncontents=write", "contents is there twice: keep one.")):
    box.locator('[name="permissions"]').fill(permissions)
    create(box)
    expect(error(box, "permissions")).to_have_text(why)
  assert api.sent == []


@TWO
@pytest.mark.parametrize("missing", BOTH)
def test_who_lacks_one_of_the_two_rights_to_create_sees_no_action(lists_page, size, missing):
  _, expect = lists_page
  page, api = listed(lists_page, size, rights={("create", each) for each in BOTH if each != missing})
  expect(deletes.rows(page)).to_have_count(len(tokens.NAMES))
  expect(action(page)).to_have_count(0)
  asked = [each for each in api.asked if each["verb"] == "create"]
  assert {f"{each['reef']}/{each['kinds']}" for each in asked} == set(BOTH) and not any("owner" in each for each in asked)


def test_a_mandate_that_is_no_default_is_shown_and_goes_with_it(lists_page):
  """The default Mandate of the Reef may be the sign-in's, which mints no Token."""
  _, expect = lists_page
  page, api, box = opened(lists_page, mandates=[{**forms.GITHUB, "default": False}])
  expect(box.locator('[name="mandate"]')).to_have_value("github")
  expect(box.locator('[name="mandate"]')).to_have_attribute("readonly", "")
  # It is no work of the person's: leaving asks nothing.
  page.keyboard.press("Escape")
  expect(box).to_have_count(0)
  action(page).click()
  filled(box)
  command(page, box, expect, f"{COMMAND} --mandate github {TO_HELLO}")
  create(box)
  expect(box).to_have_count(0)
  assert api.sent == [(SENT, {"spec": {**SPEC, "mandate": "github"}})]


def test_of_two_mandates_the_person_chooses_and_the_default_goes_unsaid(lists_page):
  _, expect = lists_page
  page, api, box = opened(lists_page, mandates=[forms.GITHUB, {"name": "other-app", "nereid": "github", "default": False}])
  expect(box.locator('[name="mandate"]')).to_have_value("github")
  filled(box)
  command(page, box, expect, f"{COMMAND} {TO_HELLO}")
  box.locator('[name="mandate"]').fill("nobody")
  create(box)
  expect(error(box, "mandate")).to_have_text("Choose a Mandate.")
  choose(box, "mandate", "other-app")
  create(box)
  expect(box).to_have_count(0)
  assert api.sent == [(SENT, {"spec": {**SPEC, "mandate": "other-app"}})]


def test_of_several_mandates_with_no_default_none_is_chosen_for_the_person(lists_page):
  _, expect = lists_page
  page, api, box = opened(lists_page, mandates=[{**forms.GITHUB, "default": False}, {"name": "other-app", "nereid": "github", "default": False}])
  expect(box.locator('[name="mandate"]')).to_have_value("")
  filled(box)
  command(page, box, expect, f"{COMMAND} {TO_HELLO}")
  create(box)
  expect(error(box, "mandate")).to_have_text("Choose a Mandate.")
  assert api.sent == []
  choose(box, "mandate", "github")
  create(box)
  expect(box).to_have_count(0)
  assert api.sent == [(SENT, {"spec": {**SPEC, "mandate": "github"}})]


@TWO
@LANGS
def test_an_environment_the_person_chose_is_never_replaced(lists_page, size, lang):
  _, expect = lists_page
  page, api = listed(lists_page, size, lang=lang)
  action(page).click()
  box = page.locator(DIALOG)
  choose(box, "environment", "production")
  # hello runs in dev and staging, and only dev is open.
  filled(box)
  expect(box.locator('[name="environment"]')).to_have_value("production")
  expect(box.get_by_text({"en": "hello is not delivered to production yet: the credential arrives with its first delivery there.",
                          "pt-BR": "hello ainda não está entregue em production: a credencial chega com a primeira entrega ali."}[lang])).to_be_visible()
  create(box)
  expect(box).to_have_count(0)
  assert [path for path, _ in api.sent] == ["hello.production.source?environment=production"]


ADMIN = {"en": "Ask an administrator.", "pt-BR": "Peça a um administrador."}


@LANGS
@pytest.mark.parametrize("status, code, message, why, admin", [
  (422, "NoDefaultMandate", "reef authentication has no default Mandate. To name one or make one, run:\n  # through a Mandate that exists\n  nereus authentication token create <name>", "Reef authentication has no default Mandate.", True),
  (503, "ChartOutdated", "the Nereus API may not give nereid github its right in namespace nereus-system: the chart nereus is older than the API. Upgrade the chart, then run this again. No Token was written.",
   "The Nereus API may not give nereid github its right: the chart nereus is older than the API.", True),
  (409, "VariableTaken", f"hello@dev already reads GITHUB_TOKEN from the token hello@dev/other: name another variable, or delete that token first.\n  nereus authentication token delete other {TO_HELLO}",
   "hello@dev already reads GITHUB_TOKEN from the token hello@dev/other: name another variable, or delete that token first.", False),
  (403, "Forbidden", "ana may not create a token for a Workload: it takes create on authentication/tokens at the whole installation. To see what you may do, run:\n  nereus can-i create authentication/tokens",
   "Ana may not create a token for a Workload: it takes create on authentication/tokens at the whole installation.", False),
  (404, "NotFound", "workload hello does not exist: see 'nereus workload list'", "Workload hello does not exist.", False),
], ids=["mandate", "chart", "variable", "forbidden", "workload"])
def test_a_refusal_is_said_over_the_form_in_the_api_s_words_and_keeps_what_was_typed(lists_page, lang, status, code, message, why, admin):
  _, expect = lists_page
  page, api = listed(lists_page, lang=lang)
  action(page).click()
  box = page.locator(DIALOG)
  api.held = [(status, refusal(code, message))]
  filled(box)
  create(box)
  fail = box.locator(".nk-form-dialog-fail")
  expect(fail.locator("b")).to_have_text({"en": "Token source was not created", "pt-BR": "O token source não foi criado"}[lang])
  expect(fail.locator("p")).to_have_text([why, ADMIN[lang] if admin else {"en": KEPT, "pt-BR": "O que você digitou continua no formulário."}[lang]])
  expect(box.locator('[name="repository"]')).to_have_value("example/app")
  fail.locator('[data-act="again"]').click()
  expect(box).to_have_count(0)
  assert len(api.sent) == 2


@pytest.mark.parametrize("message, ends", [
  ("authentication/tokens/hello@dev/source is half made, and no code can read its credential: run the same command again to finish it", "Create again to finish it."),
  ("authentication/tokens/hello@dev/source was left half made by another create, with another repository, permissions or Mandate: run that command again", "Use another name, or delete the half-made one."),
], ids=["this", "another"])
def test_one_left_half_made_says_what_finishes_it(lists_page, message, ends):
  _, expect = lists_page
  page, api, box = opened(lists_page)
  made_now(page, api)
  api.held = [(503 if "is half" in message else 409, refusal("Unfinished", f"{message}, or take it back:\n  nereus authentication token delete source {TO_HELLO}"))]
  api.reads = (200, {"object": {"metadata": {"name": NAME, "creationTimestamp": api.made}, "spec": SPEC, "status": {"phase": "Unfinished"}}, "files": ["source/token"], "variables": []})
  filled(box)
  create(box)
  expect(box.locator(".nk-form-dialog-fail p")).to_have_text([message[len("authentication/tokens/"):].partition(":")[0] + ".", ends])
  box.locator('.nk-form-dialog-fail [data-act="again"]').click()
  expect(box).to_have_count(0)
  assert len(api.sent) == 2


def test_a_lost_answer_is_settled_by_a_read_and_it_is_made_once(lists_page):
  _, expect = lists_page
  page, api, box = opened(lists_page)
  made_now(page, api)
  api.held, api.reads = ["lost"], (503, refusal("Unavailable", "raw words"))
  filled(box)
  create(box)
  fail = box.locator(".nk-form-dialog-fail")
  expect(fail.locator("b")).to_have_text("Token source may not have been created")
  expect(fail.locator("p").last).to_have_text(READS)
  api.reads = None
  fail.locator('[data-act="again"]').click()
  expect(box).to_have_count(0)
  expect(page.locator(f"{SCREEN_AT} [data-fresh]")).to_contain_text(TITLE)
  assert len(api.sent) == 1


def test_an_older_one_of_the_same_spec_is_never_taken_for_what_a_lost_answer_made(lists_page):
  """Somebody else's, made before the try: the form does not say that it created it."""
  _, expect = lists_page
  page, api, box = opened(lists_page)
  made_now(page, api)
  api.give(NAME, {"spec": SPEC}, since="2026-12-24T10:00:00Z")
  api.held = ["lost"]
  filled(box)
  create(box)
  fail = box.locator(".nk-form-dialog-fail")
  expect(fail.locator("b")).to_have_text(re.compile("^Token source (may not have been|was not) created$"))
  fail.locator('[data-act="again"]').click()
  expect(fail.locator("b")).to_have_text("Token source was not created")
  expect(fail.locator("p").first).to_have_text(f"{TITLE} already exists.")
  expect(page.locator(".nk-snack")).to_have_count(0)
  expect(page.locator(f"{SCREEN_AT} [data-fresh]")).to_have_count(0)


def test_one_made_as_a_file_by_a_lost_try_is_not_the_variable_asked_for_next(lists_page):
  _, expect = lists_page
  page, api, box = opened(lists_page)
  made_now(page, api)
  api.held, api.reads = ["lost"], (503, refusal("Unavailable", "raw words"))
  filled(box)
  create(box)
  expect(box.locator(".nk-form-dialog-fail")).to_be_visible()
  api.reads = None
  variable(box)
  create(box)
  expect(box.locator(".role-form > .nk-notice")).to_have_text("source was created by the try before this one, and never changes. Give this one another name.")
  assert len(api.sent) == 1


def test_create_pressed_twice_sends_one_request(lists_page):
  _, expect = lists_page
  page, api, box = opened(lists_page)
  filled(box)
  box.locator('[data-act="ok"]').evaluate("(button) => { button.click(); button.click(); }")
  expect(box).to_have_count(0)
  expect(page.locator(f"{SCREEN_AT} [data-fresh]")).to_have_count(1)
  page.wait_for_timeout(300)
  assert len(api.sent) == 1


def test_a_double_press_opens_one_form_and_leaving_asks_only_once_something_was_typed(lists_page):
  _, expect = lists_page
  page, api = listed(lists_page)
  action(page).evaluate("(button) => { button.click(); button.click(); }")
  box = page.locator(DIALOG)
  expect(box.first).to_be_visible()
  page.wait_for_timeout(300)
  expect(box).to_have_count(1)
  page.keyboard.press("Escape")
  expect(box).to_have_count(0)
  expect(action(page)).to_be_focused()
  action(page).click()
  box.locator('[name="permissions"]').fill("contents=read")
  box.locator('[data-act="cancel"]').click()
  asks = page.locator("dialog.nk-dialog")
  expect(asks).to_contain_text("The token is not created.")
  asks.locator('[data-act="ok"]').click()
  expect(box).to_have_count(0)
  assert api.sent == []


# What of the row just made, a table's or a list's, is cut, covered, outside it or too small for a finger.
COVERED = """(touch) => {
  const root = document.querySelector('nereus-reef-screen:not([hidden])').shadowRoot || document;
  const row = root.querySelector('[data-fresh]'), wrong = [], place = row.getBoundingClientRect();
  const words = (node) => { const all = document.createRange(); all.selectNodeContents(node); return [...all.getClientRects()].filter((each) => each.width); };
  const meets = (a, b) => a.left < b.right - 0.5 && b.left < a.right - 0.5 && a.top < b.bottom - 0.5 && b.top < a.bottom - 0.5;
  const name = row.querySelector('.nk-pane-row-name, a[data-kind]');
  // In a list's row the word New is inside the name.
  const parts = { name: [...name.childNodes].filter((each) => !(each.matches && each.matches('.nk-fresh'))).flatMap(words) };
  for (const at of ['.nk-fresh', '.nk-state-chip', '.nk-pane-row-meta']) { parts[at] = [...row.querySelectorAll(at)].flatMap((node) => (at === '.nk-pane-row-meta' ? words(node) : [node.getBoundingClientRect()])); }
  const all = Object.entries(parts);
  all.forEach(([one, boxes], at) => all.slice(at + 1).forEach(([other, others]) => boxes.some((a) => others.some((b) => meets(a, b))) && wrong.push(`${one} meets ${other}`)));
  all.forEach(([one, boxes]) => boxes.some((each) => each.left < place.left - 0.5 || each.right > Math.min(place.right, innerWidth) + 0.5 || each.top < place.top - 0.5 || each.bottom > place.bottom + 0.5) && wrong.push(`${one} leaves its row`));
  for (const node of [name, ...name.querySelectorAll('*')]) { if (getComputedStyle(node).overflowX !== 'visible' && node.scrollWidth > node.clientWidth + 1) { wrong.push('the name is cut'); } }
  if (touch && place.height < 44) { wrong.push('the row is under 44'); }
  return wrong;
}"""
LONG = {"real": ("orders-writer-main", "checkout-service-api", "production-europe"), "limit": ("n" * 63, "w" * 63, "e" * 63)}


@pytest.mark.parametrize("length", LONG)
@pytest.mark.parametrize("size", SIZES, ids=lambda size: str(size[0]))
def test_a_long_name_wraps_with_nothing_cut_or_covered(lists_page, size, length):
  _, expect = lists_page
  name, workload, environment = LONG[length]
  lists = {"catalog/workloads": [thing(workload)], "environment/environments": [thing(environment, "Ready")], "delivery/deliveries": [thing("one", workload=workload, environment=environment)]}
  page, _, box = opened(lists_page, size, lists=lists)
  filled(box, name, workload)
  create(box)
  expect(box).to_have_count(0)
  expect(page.locator(f"{SCREEN_AT} [data-fresh]")).to_contain_text(f"{workload}@{environment}/{name}")
  deletes.shot(page, f"token-long-{length}", size)
  page.wait_for_function(f"(touch) => {{ const found = ({COVERED})(touch); document.body.dataset.covered = found.join(' | '); return !found.length; }}", arg=size[0] < 840)
  baseline.assert_no_overflow(page)


# ---- One given to a Workload, in the list and opened. Nothing here was just created: this is what a reload shows.

BESIDE = (given(), given(HIDDEN, {"given": True}))


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("size", SIZES, ids=lambda size: str(size[0]))
def test_the_list_says_whose_each_is(lists_page, size, scheme):
  _, expect = lists_page
  page, _ = listed(lists_page, size, scheme=scheme, more=BESIDE)
  expect(row(page, TITLE)).to_have_count(1)
  expect(deletes.rows(page).filter(has_text=DRAWN)).to_have_count(0)
  expect(row(page, HIDDEN)).to_contain_text(UNSEEN)
  expect(row(page, "catalog")).not_to_contain_text(UNSEEN)
  if size == DESK:
    expect(row(page, TITLE)).to_contain_text("dev")
    expect(row(page, "catalog")).to_contain_text("Platform")
  baseline.assert_no_overflow(page)
  assert not wcag.broken(page, f"tokens-given-{size[0]}x{size[1]}-{scheme}", "")
  deletes.shot(page, f"tokens-given-{scheme}", size)


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("size", SIZES, ids=lambda size: str(size[0]))
def test_opened_it_is_the_workload_s_with_no_edit_no_namespace_and_no_value(lists_page, size, scheme):
  _, expect = lists_page
  page, _ = listed(lists_page, size, scheme=scheme, more=BESIDE)
  row(page, TITLE).get_by_text(TITLE, exact=True).click()
  expect(page).to_have_url(re.compile(f"#/authentication/tokens/{DRAWN}$"))
  screen = page.locator(SCREEN_AT)
  expect(screen.locator(".nk-itab-head")).to_contain_text(TITLE)
  expect(screen.locator(".nk-itab-lead")).to_have_text(re.compile("^It is for example/app, with contents=read, packages=write. Each one works for one hour: this one until Dec 24, 2026"))
  expect(screen.locator('[data-act="edit"]')).to_have_count(0)
  baseline.assert_no_overflow(page)
  deletes.shot(page, f"token-opened-{scheme}", size)
  screen.locator(".nk-itab-list [role=tab]").last.click()
  details = screen.locator('.nk-itab-panel[data-panel="details"]')
  expect(details).to_contain_text("Environment")
  expect(details.locator(".nk-row", has_text="Where it runs")).to_contain_text("environment/environments/dev")
  expect(details).to_contain_text("One given to a Workload never changes: delete it and create another.")
  expect(details).not_to_contain_text("Secret")
  baseline.assert_no_overflow(page)
  assert not wcag.broken(page, f"token-given-{size[0]}x{size[1]}-{scheme}", "")
  deletes.shot(page, f"token-opened-details-{scheme}", size)
  page.locator(deletes.ITEM_MORE).click()
  page.get_by_role("menuitem", name="Show YAML").click()
  yaml = page.locator(".nk-cli pre").filter(visible=True).first
  expect(yaml).to_contain_text("repository: example/app")
  for shown in (page.locator(".nk-cli").filter(visible=True).first, screen):
    expect(shown).not_to_contain_text(re.compile(rf"namespace|{tokens.SYSTEM}", re.IGNORECASE), use_inner_text=True)
    expect(shown).not_to_contain_text(VALUE)


@TWO
def test_the_list_has_the_one_search_field_and_finds_whose_each_is(lists_page, size):
  """The table's own (#4887), on a desktop and a phone: a word of any column, and a column by its name."""
  _, expect = lists_page
  page, _ = listed(lists_page, size, more=BESIDE)
  field = page.locator(f"{SCREEN_AT} input:visible")
  field = field.and_(page.get_by_placeholder("Filter tokens"))
  expect(field).to_have_count(1)
  for typed, found in (("hello", [TITLE]), ("environment:dev", [TITLE]), ("environment:platform", tokens.NAMES), ("may not see", [HIDDEN])):
    field.fill(typed)
    expect(deletes.rows(page)).to_have_text(found)
  baseline.assert_no_overflow(page)
  deletes.shot(page, "tokens-filtered", size)


@TWO
def test_its_commands_name_its_workload(lists_page, size):
  _, expect = lists_page
  page, _ = listed(lists_page, size, more=BESIDE, name=DRAWN)
  page.locator('[data-act="commands"]:visible').first.click()
  box = page.get_by_role("dialog", name=re.compile("^Commands"))
  expect(box.locator("pre").first).to_contain_text(re.compile(r"nereus authentication token get source[\s\\]+--workload hello[\s\\]+--environment dev"))
  expect(box).not_to_contain_text("namespace")
  baseline.assert_no_overflow(page)
  deletes.shot(page, "token-commands", size)


@TWO
def test_its_delete_is_the_cli_s_by_its_address_and_both_rights(lists_page, size):
  _, expect = lists_page
  page, api = listed(lists_page, size, more=BESIDE, name=DRAWN)
  deletes.press(page)
  box = deletes.dialog_in(page, expect)
  expect(box.locator("h2")).to_have_text(f"Delete {TITLE}?")
  expect(box.locator(".project-delete-text")).to_have_text("Its credential is deleted with it. One already copied works until its hour ends.")
  deletes.shot(page, "token-given-delete", size)
  box.locator('[data-act="cli"]').click()
  expect(page.locator(".nk-cli pre").filter(visible=True)).to_contain_text(re.compile(r"nereus authentication token delete source[\s\\]+--workload hello[\s\\]+--environment dev"))
  page.keyboard.press("Escape")
  deletes.confirm(page, TITLE)
  expect(page.locator(".nk-outcome-said")).to_have_text(f"{TITLE} deleted")
  expect(row(page, TITLE)).to_have_count(0)
  assert api.gone == [SENT]
  for reef, kinds in (each.split("/") for each in BOTH):
    assert {"verb": "delete", "reef": reef, "kinds": kinds} in api.asked


@TWO
@pytest.mark.parametrize("missing", BOTH)
def test_who_lacks_one_of_the_two_rights_to_delete_sees_no_delete(lists_page, size, missing):
  _, expect = lists_page
  page, _ = listed(lists_page, size, more=BESIDE, name=DRAWN, rights={each for each in ALL if each != ("delete", missing)})
  expect(page.get_by_text(TITLE, exact=True).filter(visible=True).first).to_be_visible()
  page.locator(deletes.ITEM_MORE).click()
  expect(page.get_by_role("menuitem")).to_have_text(["Show YAML"])


@TWO
@LANGS
def test_who_may_not_see_the_workload_is_told_so_and_changes_nothing(lists_page, size, lang):
  _, expect = lists_page
  page, api = listed(lists_page, size, lang=lang, more=BESIDE, name=HIDDEN)
  screen = page.locator(SCREEN_AT)
  screen.locator(".nk-itab-list [role=tab]").last.click()
  details = screen.locator('.nk-itab-panel[data-panel="details"]')
  expect(details).to_contain_text({"en": UNSEEN, "pt-BR": "Dado a um Workload que você não pode ver"}[lang])
  expect(details.locator(".nk-card-foot").first).to_have_text({"en": "It is given to a Workload you may not see.", "pt-BR": "Ele foi dado a um Workload que você não pode ver."}[lang])
  expect(screen.locator('[data-act="edit"]')).to_have_count(0)
  page.locator(deletes.ITEM_MORE).click()
  expect(page.get_by_role("menuitem")).to_have_count(1)
  assert api.sent == [] and api.gone == []


def test_several_are_deleted_each_by_its_own_address(lists_page):
  """From the table: the platform's own by its name, and one given to a Workload as the CLI does."""
  _, expect = lists_page
  page, api = listed(lists_page, DESK, more=BESIDE)
  for name in ("catalog", TITLE):
    row(page, name).locator('input[type="checkbox"]').check()
  page.locator(f"{SCREEN_AT} .nk-data-table-strip").get_by_role("button", name="Delete 2 tokens").click()
  box = page.locator("dialog[open]")
  expect(box).to_contain_text(TITLE)
  box.locator('[data-act="ok"]').click()
  expect(row(page, TITLE)).to_have_count(0)
  assert sorted(api.gone) == ["catalog", SENT]
