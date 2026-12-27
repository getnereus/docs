"""The writes of a Reef's form and of its document end in the outcome that fills the sheet (#4473, NDS AF5), in the real portal on
a stand-in API: green once the API answered, red when nothing was saved or nobody knows, and what a lost answer left is read before
anything is sent again or said to be done. A third Reef's kinds take the same form, so the cases are of the form, not of a kind.
Skips when there is no browser."""
import copy
import importlib.machinery
import importlib.util
import pathlib
import re

import pytest

HERE = pathlib.Path(__file__).resolve().parent


def load(name, path):
  loader = importlib.machinery.SourceFileLoader(name, str(path))
  module = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
  loader.exec_module(module)
  return module


forms = load("reef_screen_form_browser", HERE / "test_reef_screen_form_browser.py")
products = load("reef_data_screen_form_browser", HERE / "test_reef_data_screen_form_browser.py")
lists_page = forms.lists_page
PHONE, DESKTOP, SOURCE = forms.PHONE, forms.DESKTOP, forms.SOURCE
FAILED = forms.refusal(429, "TooManyRequests", "Too many requests.")
HOLD = {"authorization.getnereus.dev/approval": "create-mirrors-checkout"}
SAID = {
  "en": {"made": "checkout created", "unmade": "checkout was not created", "maybe": "checkout may not have been created", "saved": "billing saved", "unsaved": "billing was not saved",
         "again": "Try again", "form": "Back to the form", "kept": "What you typed is still in the form.", "waits": "checkout waits for an approval: nothing changes before it is given."},
  "pt-BR": {"made": "Item criado: checkout", "unmade": "Item não criado: checkout", "maybe": "Item talvez não criado: checkout", "saved": "Item salvo: billing", "unsaved": "Item não salvo: billing",
            "again": "Tentar de novo", "form": "Voltar ao formulário", "kept": "O que você digitou continua no formulário.", "waits": "checkout espera uma aprovação: nada muda antes dela."},
}
MARKS = pytest.mark.parametrize("size, lang", [(PHONE, "en"), (DESKTOP, "en"), (PHONE, "pt-BR"), (DESKTOP, "pt-BR")])


def spoken(page, lang):
  """The page in lang, its outcome's own buttons too."""
  page.evaluate("(lang) => { document.documentElement.lang = lang; document.querySelectorAll('nereus-reef-screen').forEach((each) => { each.lang = lang; }); }", lang)


def new_mirror(page, **values):
  sheet = forms.create(page)
  for name, value in {"name": "checkout", "from": SOURCE, **values}.items():
    sheet.locator(f'[name="{name}"]').fill(value)
  return sheet


def green(expect, sheet, title):
  expect(sheet.locator('.nk-outcome[data-kind="saved"]')).to_have_accessible_name(title)
  expect(sheet).to_have_count(0)


def again(found):
  found.locator('[data-act="again"]').click()


@MARKS
def test_a_create_fails_is_tried_again_and_ends_green_on_its_item(lists_page, size, lang):
  opened, expect = lists_page
  page, stand = forms.opened_at(opened, size, held=[FAILED])
  spoken(page, lang)
  words = SAID[lang]
  sheet = new_mirror(page)
  forms.save(sheet)
  found = forms.red(expect, sheet, words["unmade"])
  expect(found.locator(".nk-outcome-why p").last).to_have_text(words["kept"])
  expect(found.locator(".nk-button")).to_have_text([words["again"], words["form"]])
  expect(found.locator('[data-act="again"]')).to_be_focused()
  for way in found.locator(".nk-button").all():
    expect(way).to_be_in_viewport(ratio=1)
  again(found)
  green(expect, sheet, words["made"])
  expect(page).to_have_url(re.compile("#/scm/mirrors/checkout$"))
  expect(page.locator(".nk-snack")).to_have_count(0)
  assert len(stand.sent) == 2


@MARKS
def test_an_edit_fails_is_back_with_what_was_typed_and_is_saved(lists_page, size, lang):
  opened, expect = lists_page
  page, stand = forms.opened_at(opened, size, "#/scm/mirrors/billing", held=[FAILED])
  spoken(page, lang)
  words = SAID[lang]
  sheet = forms.edit(page)
  sheet.locator('[name="interval"]').fill("1h")
  forms.save(sheet)
  forms.back(expect, forms.red(expect, sheet, words["unsaved"]))
  expect(sheet.locator('[name="interval"]')).to_have_value("1h")
  expect(sheet.locator('[data-act="ok"]')).to_be_focused()
  forms.save(sheet)
  green(expect, sheet, words["saved"])
  assert [each["spec"]["interval"] for _, each in stand.sent] == ["1h", "1h"]


@pytest.mark.parametrize("lang", ["en", "pt-BR"])
def test_an_unanswered_create_that_is_there_is_green_on_the_way_back(lists_page, lang):
  opened, expect = lists_page
  page, stand = forms.opened_at(opened, PHONE, held=["taken"])
  spoken(page, lang)
  sheet = new_mirror(page)
  forms.save(sheet)
  forms.red(expect, sheet, SAID[lang]["maybe"]).locator('[data-act="form"]').click()
  green(expect, sheet, SAID[lang]["made"])
  assert len(stand.sent) == 1


@pytest.mark.parametrize("status, code", [(503, "Unavailable"), (500, "Internal")])
def test_a_failure_of_the_api_with_a_code_may_have_been_taken(lists_page, status, code):
  """The API wrote it and failed after: the red never says that it was not done, and nothing is sent twice."""
  opened, expect = lists_page
  page, stand = forms.opened_at(opened, DESKTOP)
  put = stand.put

  def failing(route, plural, name):
    stand.written(plural, name, route.request.post_data_json["spec"])
    stand.held = [forms.refusal(status, code, "the cluster did not answer")]
    put(route, plural, name)

  stand.put = failing
  sheet = new_mirror(page)
  forms.save(sheet)
  again(forms.red(expect, sheet, SAID["en"]["maybe"]))
  green(expect, sheet, SAID["en"]["made"])
  assert len(stand.sent) == 1


def test_an_unanswered_create_that_is_not_there_says_so_on_the_way_back(lists_page):
  opened, expect = lists_page
  page, stand = forms.opened_at(opened, PHONE, held=["abort"])
  sheet = new_mirror(page)
  forms.save(sheet)
  forms.back(expect, forms.red(expect, sheet, SAID["en"]["maybe"]))
  expect(sheet.locator('[role="alert"]')).to_have_text("checkout does not exist yet.")
  expect(sheet.locator('[name="from"]')).to_have_value(SOURCE)
  assert len(stand.sent) == 1


@pytest.mark.parametrize("later", ["2h", ""], ids=["another value", "emptied"])
def test_a_create_that_landed_with_other_values_is_never_said_to_be_the_one_typed(lists_page, later):
  opened, expect = lists_page
  page, stand = forms.opened_at(opened, DESKTOP, held=["taken"])
  sheet = new_mirror(page, interval="1h")
  page.route("**/v1/scm/mirrors", lambda route: route.abort())
  forms.save(sheet)
  forms.back(expect, forms.red(expect, sheet, SAID["en"]["maybe"]))
  page.unroute("**/v1/scm/mirrors")
  sheet.locator('[name="interval"]').fill(later)
  forms.save(sheet)
  expect(sheet.locator('[role="alert"]')).to_have_text("checkout exists now with other values: close this and edit it.")
  expect(page.locator(".nk-outcome")).to_have_count(0)
  assert len(stand.sent) == 1


def test_what_the_api_fills_in_is_no_difference_of_a_create_with_no_answer(lists_page):
  opened, expect = lists_page
  page, stand = forms.opened_at(opened, DESKTOP, held=["taken"])
  written = stand.written
  stand.written = lambda plural, name, spec: written(plural, name, {**spec, "interval": "10m", "mandate": "default"})
  sheet = new_mirror(page)
  forms.save(sheet)
  again(forms.red(expect, sheet, SAID["en"]["maybe"]))
  green(expect, sheet, SAID["en"]["made"])
  assert len(stand.sent) == 1


def test_a_create_that_lands_after_the_list_was_read_is_not_a_name_taken(lists_page):
  opened, expect = lists_page
  page, stand = forms.opened_at(opened, DESKTOP, held=["abort"])
  put = stand.put

  def late(route, plural, name):
    if len(stand.sent) == 2:
      stand.written(plural, name, route.request.post_data_json["spec"])
      route.fulfill(status=409, json=forms.refusal(409, "AlreadyExists", "scm/mirrors/checkout already exists")[1])
      return
    put(route, plural, name)

  stand.put = late
  sheet = new_mirror(page)
  forms.save(sheet)
  again(forms.red(expect, sheet, SAID["en"]["maybe"]))
  green(expect, sheet, SAID["en"]["made"])


@pytest.mark.parametrize("more", [True, False], ids=["with another change", "alone"])
def test_a_value_given_back_after_an_unanswered_edit_is_given_back(lists_page, more):
  """The edit landed, nobody said so, and the person puts back what was there: the last choice wins."""
  opened, expect = lists_page
  page, stand = forms.opened_at(opened, DESKTOP, "#/scm/mirrors/billing", held=["taken"])
  before = copy.deepcopy(stand.named("mirrors", "billing")["spec"])
  sheet = forms.edit(page)
  first = sheet.locator('[name="interval"]').input_value()
  sheet.locator('[name="interval"]').fill("7h")
  forms.save(sheet)
  found = forms.red(expect, sheet, "billing may not have been saved")
  page.route("**/v1/scm/mirrors", lambda route: route.abort())
  forms.back(expect, found)
  expect(sheet.locator('[role="alert"]')).to_have_text("The list could not be read, so it is not known whether it was done.")
  page.unroute("**/v1/scm/mirrors")
  sheet.locator('[name="interval"]').fill(first)
  if more:
    sheet.locator('[name="from"]').fill("https://git.example.com/acme/moved.git")
  forms.save(sheet)
  green(expect, sheet, SAID["en"]["saved"])
  now = stand.named("mirrors", "billing")["spec"]
  assert now.get("interval") == before.get("interval")
  assert now["from"] == ("https://git.example.com/acme/moved.git" if more else before["from"])


def test_another_s_change_beside_an_unanswered_edit_is_never_written_over(lists_page):
  opened, expect = lists_page
  page, stand = forms.opened_at(opened, DESKTOP, "#/scm/mirrors/billing", held=["abort"])
  sheet = forms.edit(page)
  sheet.locator('[name="interval"]').fill("7h")
  forms.save(sheet)
  found = forms.red(expect, sheet, "billing may not have been saved")
  stand.named("mirrors", "billing")["spec"]["from"] = "https://git.example.com/acme/moved.git"
  again(found)
  expect(sheet.locator('[role="alert"]')).to_have_text("It changed meanwhile: check it and save again.")
  expect(sheet.locator('[name="from"]')).to_have_value("https://git.example.com/acme/moved.git")
  expect(sheet.locator('[name="interval"]')).to_have_value("7h")
  assert len(stand.sent) == 1


def test_another_s_later_change_of_the_same_field_is_never_written_over(lists_page):
  """The edit landed, nobody said so, and somebody else changed the same field since."""
  opened, expect = lists_page
  page, stand = forms.opened_at(opened, DESKTOP, "#/scm/mirrors/billing", held=["taken"])
  sheet = forms.edit(page)
  sheet.locator('[name="interval"]').fill("7h")
  forms.save(sheet)
  found = forms.red(expect, sheet, "billing may not have been saved")
  stand.named("mirrors", "billing")["spec"]["interval"] = "9h"
  again(found)
  expect(sheet.locator('[role="alert"]')).to_have_text("It changed meanwhile: check it and save again.")
  expect(sheet.locator('[name="interval"]')).to_have_value("7h")
  assert len(stand.sent) == 1 and stand.named("mirrors", "billing")["spec"]["interval"] == "9h"


def test_a_mirror_made_again_under_its_name_is_not_the_one_edited(lists_page):
  opened, expect = lists_page
  page, stand = forms.opened_at(opened, DESKTOP, "#/scm/mirrors/billing", held=["taken"])
  sheet = forms.edit(page)
  sheet.locator('[name="interval"]').fill("7h")
  forms.save(sheet)
  found = forms.red(expect, sheet, "billing may not have been saved")
  stand.named("mirrors", "billing")["metadata"]["uid"] = "uid-other"
  again(found)
  expect(sheet.locator(".nk-outcome-why p").filter(visible=True).first).to_have_text("billing was deleted meanwhile.")
  assert len(stand.sent) == 1


@pytest.mark.parametrize("lang", ["en", "pt-BR"])
def test_a_create_an_approval_holds_is_neither_green_nor_red(lists_page, lang):
  opened, expect = lists_page
  page, stand = forms.opened_at(opened, PHONE)
  spoken(page, lang)
  written = stand.written
  stand.written = lambda plural, name, spec: {**(found := written(plural, name, spec)), "metadata": found["metadata"].update(annotations=HOLD) or found["metadata"]}
  sheet = new_mirror(page)
  forms.save(sheet)
  expect(page.locator(".nk-snack .nk-snack-text")).to_have_text(SAID[lang]["waits"])
  expect(sheet).to_have_count(0)
  expect(page.locator(".nk-outcome-said")).to_have_count(0)
  expect(page).to_have_url(re.compile("#/scm/mirrors/checkout$"))
  assert len(stand.sent) == 1


def test_an_ended_sign_in_is_signed_in_again_once_where_the_person_was(lists_page):
  opened, expect = lists_page
  page, stand = forms.opened_at(opened, PHONE, "#/scm/mirrors/billing", held=[(401, {}), (401, {}), (401, {})])
  page.evaluate("""() => { window.asks = []; for (const name of ['nereus-outcome-signin', 'nereus-signin']) window.addEventListener(name, (event) => { window.asks.push(name); event.stopImmediatePropagation(); }, true); }""")
  sheet = forms.edit(page)
  sheet.locator('[name="interval"]').fill("1h")
  forms.save(sheet)
  found = forms.red(expect, sheet, "billing was not saved", "Your sign-in ended")
  expect(found.locator(".nk-outcome-why p").last).to_have_text("What you typed is still in the form: copy it, then sign in again.")
  expect(found.locator(".nk-button").first).to_have_text("Sign in again")
  expect(page).to_have_url(re.compile("#/scm/mirrors/billing$"))
  found.locator('[data-act="signin"]').click()
  page.wait_for_function("() => window.asks.length === 1 && window.asks[0] === 'nereus-outcome-signin'")


@pytest.mark.parametrize("way", ["Escape", "back"])
def test_leaving_while_a_write_runs_waits_for_its_answer(lists_page, way):
  opened, expect = lists_page
  page, stand = forms.opened_at(opened, PHONE, "#/scm/mirrors/billing")
  stand.hold = True
  sheet = forms.edit(page)
  sheet.locator('[name="interval"]').fill("1h")
  with page.expect_request(lambda request: request.method == "PUT"):
    forms.save(sheet)
  expect(sheet.locator('[data-act="ok"]')).to_have_attribute("aria-busy", "true")
  if way == "Escape":
    page.keyboard.press("Escape")
  else:
    page.evaluate("() => history.back()")
  expect(sheet).to_have_count(1)
  stand.hold = False
  route, plural, name = stand.waiting.pop()
  stand.put(route, plural, name)
  green(expect, sheet, SAID["en"]["saved"])


def test_a_confirmed_name_is_asked_once_and_not_again_by_try_again(lists_page):
  opened, expect = lists_page
  page, stand = forms.opened_at(opened, DESKTOP, "#/gate/gates/front", held=[FAILED])
  sheet = forms.edit(page)
  sheet.locator('[name="servers"]').fill("ns1.example.com")
  forms.save(sheet)
  asks = page.locator("dialog.nk-dialog")
  asks.locator("input").fill("front")
  asks.locator('[data-act="ok"]').click()
  again(forms.red(expect, sheet, "front was not saved"))
  green(expect, sheet, "front saved")
  expect(asks).to_have_count(0)
  assert len(stand.sent) == 2


# ---- A document: a data Product's contract, whose name the API alone reads.

class Contracts(products.Contracts):
  """As the API keeps a contract: a create of a name that exists is refused, and a dry run says the object it would write. lands: whether
  a write with no answer was taken. text is what the person sees, and its version is what the object holds."""
  lands = True
  result_now = "configured"

  def __init__(self, *args, **more):
    # dries: what the next dry runs answer, each a (status, body).
    self.dries = []
    super().__init__(*args, **more)

  def spec_of(self, text):
    return {"owner": products.OWNER, "version": re.search(r"version: (\S+)", text)[1], **({"note": "kept"} if "note" in text else {})}

  def answer(self, route):
    request = route.request
    name, contract, dry = re.search(r"/products(?:/([^/?]+))?(/contract)?(\?dryRun=true)?$", request.url).groups()
    if contract or request.method not in ("POST", "PUT"):
      super().answer(route)
      return
    text = request.post_data_json["contract"]
    called = re.search(r"^id: (\S+)", text, re.M)[1]
    items = self.stand.items["products"]
    there = next((each for each in items if each["metadata"]["name"] == called), None)
    if name and name != called:
      route.fulfill(status=400, json={"error": {"code": "Invalid", "message": "its id is not its name"}})
    elif dry and self.dries:
      status, body = self.dries.pop(0)
      route.fulfill(status=status, json=body)
    elif dry and (name or not there):
      # An apply that names no Mandate keeps the one the Product has.
      kept = {"mandate": there["spec"]["mandate"]} if there and there["spec"].get("mandate") else {}
      route.fulfill(status=200, json={"result": "dryRun", "existed": bool(there), "object": {"metadata": {"name": called}, "spec": {**self.spec_of(text), **kept}}})
    elif not name and there:
      if not dry:
        self.sent.append((request.method, name, request.post_data_json))
      route.fulfill(status=409, json={"error": {"code": "AlreadyExists", "message": f"data/products/{called} already exists."}})
    else:
      self.sent.append((request.method, name, request.post_data_json))
      lost = self.answers.pop(0) if self.answers else None
      if not lost or self.lands:
        had = there or products.data.product(called, products.data.PLATFORM, "1.0.0", "2026-12-24T11:59:30Z", [])
        # The API fills in the Mandate of a new one; an apply keeps the one there is.
        mandate = there["spec"].get("mandate") if there else "default"
        made = {**had, "spec": {**self.spec_of(text), **({"mandate": mandate} if mandate else {})}}
        self.text = text
        self.stand.items["products"] = [each for each in items if each["metadata"]["name"] != called] + [made]
      if isinstance(lost, tuple):
        route.fulfill(status=lost[0], json=lost[1])
        return
      route.abort() if lost else route.fulfill(status=200, json={"result": self.result_now if name else "created", "object": made})


CONTRACT = "apiVersion: v3.2.0\nkind: DataContract\nid: orders\nversion: 1.0.0\nnote: x\n"


@pytest.fixture
def contracts(lists_page, monkeypatch):
  opened, expect = lists_page
  monkeypatch.setattr(products, "Contracts", Contracts)
  return lambda name="", **api: (*products.products_at(opened, DESKTOP, name, may=("create", "apply"), **api), expect)


@pytest.mark.parametrize("lands, writes", [(True, 1), (False, 2)], ids=["landed", "lost"])
def test_an_unanswered_contract_is_read_before_it_is_sent_again(contracts, lands, writes):
  page, stand, expect = contracts(answers=["abort"])
  stand.lands = lands
  sheet = forms.create(page)
  products.box_of(sheet).fill(CONTRACT)
  forms.save(sheet)
  again(forms.red(expect, sheet, "product may not have been created"))
  green(expect, sheet, "orders created")
  expect(page).to_have_url(re.compile("#/data/products/orders$"))
  assert len(stand.sent) == writes


@pytest.mark.parametrize("later", [CONTRACT.replace("1.0.0", "2.0.0"), CONTRACT.replace("note: x\n", "")], ids=["another version", "a line taken out"])
def test_a_contract_changed_after_a_lost_answer_is_not_said_to_be_the_one_there(contracts, later):
  page, stand, expect = contracts(answers=["abort"])
  sheet = forms.create(page)
  products.box_of(sheet).fill(CONTRACT)
  stand.lands = False
  forms.save(sheet)
  forms.back(expect, forms.red(expect, sheet, "product may not have been created"))
  expect(sheet.locator('[role="alert"]')).to_have_text("It is not saved yet.")
  # It lands only now.
  made = products.data.product("orders", products.data.PLATFORM, "1.0.0", "2026-12-24T11:59:30Z", [])
  stand.stand.items["products"].append({**made, "spec": {**stand.spec_of(CONTRACT), "mandate": "default"}})
  products.box_of(sheet).fill(later)
  forms.save(sheet)
  expect(sheet.locator('[role="alert"]')).to_have_text("orders exists now with other values: close this and edit it.")
  assert len(stand.sent) == 1


def test_the_last_text_wins_over_an_unanswered_edit_of_a_contract(contracts):
  stored = CONTRACT.replace("orders", "nereus-checks")
  page, stand, expect = contracts("nereus-checks", answers=["abort"], text=stored)
  sheet = forms.edit(page)
  products.box_of(sheet).fill(stored.replace("1.0.0", "2.0.0"))
  page.route("**/products/nereus-checks/contract", lambda route: route.abort())
  forms.save(sheet)
  expect(sheet.locator(".nk-outcome")).to_have_accessible_name("nereus-checks was not saved")
  forms.back(expect, sheet.locator(".nk-outcome"))
  page.unroute("**/products/nereus-checks/contract")
  assert stand.sent == []
  forms.save(sheet)
  forms.red(expect, sheet, "nereus-checks may not have been saved")
  page.route("**/products/nereus-checks/contract", lambda route: route.abort())
  forms.back(expect, sheet.locator(".nk-outcome"))
  page.unroute("**/products/nereus-checks/contract")
  products.box_of(sheet).fill(stored)
  forms.save(sheet)
  green(expect, sheet, "nereus-checks saved")
  assert stand.text == stored
  assert len(stand.sent) == 2


def unanswered_edit(page, stand, expect, stored):
  """An edit of nereus-checks to 2.0.0 whose answer never came: its red."""
  sheet = forms.edit(page)
  products.box_of(sheet).fill(stored.replace("1.0.0", "2.0.0"))
  forms.save(sheet)
  return sheet, forms.red(expect, sheet, "nereus-checks may not have been saved")


CHECKS = CONTRACT.replace("orders", "nereus-checks")


def test_what_somebody_added_after_an_unanswered_edit_of_a_contract_is_never_erased(contracts):
  page, stand, expect = contracts("nereus-checks", answers=["abort"], text=CHECKS)
  sheet, found = unanswered_edit(page, stand, expect, CHECKS)
  page.route("**/products/nereus-checks/contract", lambda route: route.abort())
  forms.back(expect, found)
  page.unroute("**/products/nereus-checks/contract")
  one = next(each for each in stand.stand.items["products"] if each["metadata"]["name"] == "nereus-checks")
  one["spec"]["description"] = "theirs"
  stand.text += "description: theirs\n"
  products.box_of(sheet).fill(CHECKS.replace("1.0.0", "3.0.0"))
  forms.save(sheet)
  expect(sheet.locator('[role="alert"]')).to_have_text("It changed meanwhile: copy your text, close this and edit it again.")
  assert len(stand.sent) == 1


@pytest.mark.parametrize("lost", [True, False], ids=["after a lost answer", "at once"])
def test_a_product_made_again_under_its_name_is_not_the_one_edited(contracts, lost):
  page, stand, expect = contracts("nereus-checks", answers=["abort"] if lost else [], text=CHECKS)
  if lost:
    sheet, found = unanswered_edit(page, stand, expect, CHECKS)
  else:
    sheet = forms.edit(page)
    products.box_of(sheet).fill(CHECKS.replace("1.0.0", "2.0.0"))
  next(each for each in stand.stand.items["products"] if each["metadata"]["name"] == "nereus-checks")["metadata"]["uid"] = "uid-other"
  again(found) if lost else forms.save(sheet)
  expect(sheet.locator(".nk-outcome-why p").filter(visible=True).first).to_have_text("nereus-checks was deleted meanwhile.")
  assert len(stand.sent) == int(lost)


@pytest.mark.parametrize("answer", [(502, {}), forms.refusal(403, "Forbidden", "no"), (401, {})], ids=["none", "403", "401"])
@pytest.mark.parametrize("act", ["edit", "create"])
def test_a_question_refused_after_a_lost_write_never_says_that_nothing_was_done(contracts, act, answer):
  page, stand, expect = contracts("nereus-checks" if act == "edit" else "", answers=["abort"], text=CHECKS)
  stand.lands = False
  if act == "edit":
    sheet, found = unanswered_edit(page, stand, expect, CHECKS)
    title = "nereus-checks may not have been saved"
  else:
    sheet = forms.create(page)
    products.box_of(sheet).fill(CONTRACT)
    forms.save(sheet)
    title = "product may not have been created"
    found = forms.red(expect, sheet, title)
  stand.dries = [answer] * 3
  with page.expect_response(lambda response: "dryRun" in response.url):
    again(found)
  expect(sheet.locator(".nk-outcome")).to_have_count(1)
  expect(sheet.locator('.nk-outcome [data-act="again"], .nk-outcome [data-act="signin"]')).to_be_enabled()
  forms.red(expect, sheet, title)
  assert len(stand.sent) == 1


def test_a_contract_answered_with_a_failure_and_a_code_may_have_been_taken(contracts):
  page, stand, expect = contracts(answers=[forms.refusal(503, "Unavailable", "the cluster did not answer")])
  sheet = forms.create(page)
  products.box_of(sheet).fill(CONTRACT)
  forms.save(sheet)
  again(forms.red(expect, sheet, "product may not have been created"))
  green(expect, sheet, "orders created")
  assert len(stand.sent) == 1


def test_an_unanswered_edit_that_lands_before_it_is_sent_again_is_saved_and_not_nothing_changed(contracts):
  page, stand, expect = contracts("nereus-checks", answers=["abort"], text=CHECKS)
  stand.lands = False
  sheet, found = unanswered_edit(page, stand, expect, CHECKS)
  stand.lands, stand.result_now = True, "unchanged"
  again(found)
  green(expect, sheet, "nereus-checks saved")
  expect(page.locator(".nk-snack")).to_have_count(0)
