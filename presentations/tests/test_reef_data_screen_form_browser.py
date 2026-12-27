"""An Access asked for and a Table made from the + in the real portal (#3724, #3737, #3738), by the forms this repository ships
(reefs/data/screen.yaml, reefs/tables/screen.yaml), in both languages: the Product chosen from the list, no Mandate for an Access, which
the API takes from the Product, and no columns for a Table, which it copies from the contract. Neither has an Edit.
A Product is made, edited and deleted by its contract (#3737). What a form does for any Reef is held by test_reef_screen_form_browser.py. At 390 x 844,
412 x 640 and 1440 x 900. NEREUS_SHOTS=<folder> keeps a
picture of each form. Skips when there is no browser."""
import importlib.machinery
import importlib.util
import pathlib
import re
import types

import pytest

HERE = pathlib.Path(__file__).resolve().parent


def load(name, path):
  loader = importlib.machinery.SourceFileLoader(name, str(path))
  module = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
  loader.exec_module(module)
  return module


kinds = load("kind_forms", HERE / "kind_forms.py")
data = load("reef_data_screen_browser", HERE / "test_reef_data_screen_browser.py")
forms, SAID, SCREEN_AT = kinds.forms, kinds.SAID, kinds.SCREEN_AT
lists_page = forms.lists_page
PHONE, SHORT, SIZES, DESKTOP = forms.PHONE, forms.SHORT, forms.SIZES, data.DESKTOP
ENTRIES = {each["name"]: each for each in data.ENTRIES}
# What GET /v1/screens says of each form, from the CRDs: held by cli/tests/test_reef_screen.py.
ASKED, TEXT = {"type": "string", "required": True}, {"type": "string", "required": False}
JOINED = {"data": {"accesses": {"product": ASKED, "reason": ASKED, "expires": TEXT}}, "tables": {"tables": {"product": ASKED, "table": TEXT}}}
WHY = "the monthly report"
WORDS = {
  "en": {"access": "access", "labels": ["Product", "Reason", "Lasts"], "helps": ["What its approvers read.", "With None, as long as the Mandate of its product says."],
         "hours": "4 hours", "times": ["None", "4 hours", "8 hours", "3 days", "For good"], "fixed": "An access does not change: delete it and ask again.",
         "table": "table", "table-labels": ["Product", "Table"], "table-helps": ["Its name in the contract, needed when the product has several."]},
  "pt-BR": {"access": "acesso", "labels": ["Produto", "Motivo", "Duração"], "helps": ["O que quem aprova lê.", "Com Nada, o tempo que o Mandate do produto diz."],
            "hours": "4 horas", "times": ["Nada", "4 horas", "8 horas", "3 dias", "Para sempre"], "fixed": "Um acesso não muda: apague e peça de novo.",
            "table": "tabela", "table-labels": ["Produto", "Tabela"], "table-helps": ["O nome dela no contrato, preciso quando o produto tem várias."]},
}


def opened_at(opened, size, start, **api):
  """The portal at <reef>/<plural>[/<name>]."""
  reef, at = start.split("/", 1)
  other = "tables" if reef == "data" else "data"
  screen = types.SimpleNamespace(ENTRY=ENTRIES[reef], ITEMS={path.split("/")[1]: items for path, items in data.ITEMS.items() if path.startswith(f"{reef}/")})
  lists = {f"/v1/{path}": items for path, items in data.ITEMS.items() if path.startswith(f"{other}/")}
  for plural in JOINED[reef]:
    screen.ENTRY["kinds"][plural]["createAt"] = ".spec.product"
  return kinds.opened_at(opened, size, screen, at, JOINED[reef], mandate=reef != "data", products=data.PRODUCTS, more=(ENTRIES[other],), lists=lists, **api)


def pick(sheet, group, title):
  sheet.get_by_role("radiogroup", name=group).get_by_role("radio", name=re.compile(f"^{re.escape(title)}")).click()


@pytest.mark.parametrize("lang", kinds.LANGS)
@pytest.mark.parametrize("size", SIZES)
def test_an_access_is_asked_for_from_the_plus_with_no_mandate(lists_page, size, lang):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, "data/accesses", lang=lang)
  sheet, said, words = forms.create(page), SAID[lang], WORDS[lang]
  expect(sheet.locator(".nk-sheet-title")).to_have_text(said["new"].format(words["access"]))
  expect(sheet.locator(".nk-field-label")).to_have_text([said["name"], *words["labels"]])
  expect(sheet.locator(".nk-field-help")).to_have_text([said["name-help"], *words["helps"]])
  products, _, lasts = words["labels"]
  expect(sheet.get_by_role("radiogroup", name=products).locator(".nk-pick-title")).to_have_text(["lake-runs", "nereus-checks", "shop-orders"])
  expect(sheet.get_by_role("radiogroup", name=lasts).locator(".nk-pick-title")).to_have_text(words["times"])
  expect(sheet).not_to_contain_text(re.compile(rf"namespace|{data.SYSTEM}", re.IGNORECASE), use_inner_text=True)
  forms.fits(page, expect, sheet)
  sheet.locator('[name="name"]').fill("sales-report")
  pick(sheet, products, "shop-orders")
  sheet.locator('[name="reason"]').fill(WHY)
  pick(sheet, lasts, words["hours"])
  sheet.locator('[name="name"]').scroll_into_view_if_needed()
  forms.shot(page, f"create-access-{lang}-{size[0]}")
  kinds.shows(page, expect, sheet, f"nereus data access create sales-report --product shop-orders --reason '{WHY}' --expires 4h", "kind: Access", "name: sales-report", "expires: 4h")
  forms.save(sheet)
  expect(sheet).to_have_count(0)
  assert stand.sent == [("accesses/sales-report", {"spec": {"product": "shop-orders", "reason": WHY, "expires": "4h"}, "mustNotExist": True})] and stand.marks == [True]
  assert "data/accesses" in stand.listed and "create" not in {each["verb"] for each in stand.asked}
  expect(page.locator(".nk-outcome-said")).to_contain_text(said["made"].format("sales-report"))
  expect(page).to_have_url(re.compile("#/data/accesses/sales-report$"))


def test_an_access_with_no_time_leaves_it_to_the_api_and_one_with_no_reason_is_not_sent(lists_page):
  opened, expect = lists_page
  page, stand = opened_at(opened, PHONE, "data/accesses")
  sheet = forms.create(page)
  sheet.locator('[name="name"]').fill("sales-report")
  forms.save(sheet)
  expect(forms.error_of(sheet, "reason")).to_have_text("Reason is required.")
  expect(sheet).to_contain_text("Product is required.")
  assert stand.sent == []
  pick(sheet, "Product", "shop-orders")
  sheet.locator('[name="reason"]').fill(WHY)
  forms.save(sheet)
  expect(sheet).to_have_count(0)
  assert stand.sent == [("accesses/sales-report", {"spec": {"product": "shop-orders", "reason": WHY}, "mustNotExist": True})]


@pytest.mark.parametrize("lang", kinds.LANGS)
def test_an_access_has_no_edit_and_says_so(lists_page, lang):
  opened, expect = lists_page
  page, stand = opened_at(opened, PHONE, "data/accesses/live-view-checks", lang=lang, may=("create", "apply", "delete"))
  expect(page.locator(f"{SCREEN_AT} .nk-card-foot")).to_have_text([WORDS[lang]["fixed"]])
  expect(page.locator(f'{SCREEN_AT} [data-act="edit"]')).to_have_count(0)
  assert "apply" not in {each["verb"] for each in stand.asked}


@pytest.mark.parametrize("lang", kinds.LANGS)
@pytest.mark.parametrize("size", SIZES)
def test_a_table_is_made_of_a_product_from_the_plus(lists_page, size, lang):
  opened, expect = lists_page
  columns = {"owner": data.CORE, "engine": "postgres", "table": "check_steps", "schema": data.TABLE_COLUMNS, "mandate": "panope"}
  page, stand = opened_at(opened, size, "tables/tables", lang=lang, gives=columns)
  sheet, said, words = forms.create(page), SAID[lang], WORDS[lang]
  expect(sheet.locator(".nk-sheet-title")).to_have_text(said["new"].format(words["table"]))
  expect(sheet.locator(".nk-field-label")).to_have_text([said["name"], *words["table-labels"]])
  expect(sheet.locator(".nk-field-help")).to_have_text([said["name-help"], *words["table-helps"]])
  expect(sheet).not_to_contain_text(re.compile(rf"namespace|{data.SYSTEM}", re.IGNORECASE), use_inner_text=True)
  forms.fits(page, expect, sheet)
  sheet.locator('[name="name"]').fill("steps")
  pick(sheet, words["table-labels"][0], "nereus-checks")
  sheet.locator('[name="table"]').fill("check_steps")
  sheet.locator('[name="name"]').scroll_into_view_if_needed()
  forms.shot(page, f"create-table-{lang}-{size[0]}")
  kinds.shows(page, expect, sheet, "nereus tables table create steps --product nereus-checks --table check_steps", "kind: Table", "name: steps", "table: check_steps")
  forms.save(sheet)
  expect(sheet).to_have_count(0)
  assert stand.sent == [("tables/steps", {"spec": {"product": "nereus-checks", "table": "check_steps"}, "mustNotExist": True})] and stand.marks == [True]
  expect(page.locator(".nk-outcome-said")).to_contain_text(said["made"].format("steps"))
  expect(page).to_have_url(re.compile("#/tables/tables/steps$"))
  expect(page.locator(f'{SCREEN_AT} [data-act="edit"]')).to_have_count(0)


@pytest.mark.parametrize("size", [PHONE, SHORT])
def test_a_table_the_product_has_already_is_said_in_the_api_s_words_and_never_as_a_name_taken(lists_page, size):
  opened, expect = lists_page
  words = "tables/tables/steps refused: table check_steps of product nereus-checks already is tables/tables/check-steps."
  held = [forms.refusal(409, "TableTaken", f"{words} Nothing was changed."), forms.refusal(409, "AlreadyExists", "tables/tables/steps already exists.")]
  page, stand = opened_at(opened, size, "tables/tables", held=held)
  sheet = forms.create(page)
  sheet.locator('[name="name"]').fill("steps")
  pick(sheet, "Product", "nereus-checks")
  sheet.locator('[name="table"]').fill("check_steps")
  forms.save(sheet)
  forms.told(expect, sheet, words)
  refusal = sheet.locator(".reef-form-refusal")
  expect(refusal).to_have_text(words)
  expect(refusal).to_be_in_viewport()
  expect(sheet).not_to_contain_text("This name is taken")
  forms.shot(page, f"table-taken-{size[0]}")
  forms.save(sheet)
  expect(forms.error_of(sheet, "name")).to_have_text("This name is taken: choose another.")
  expect(sheet.locator('[name="table"]')).to_have_value("check_steps")
  assert len(stand.sent) == 2


@pytest.mark.parametrize("start", ["data/accesses", "tables/tables"])
def test_who_may_not_create_one_sees_no_plus(lists_page, start):
  opened, expect = lists_page
  page, stand = opened_at(opened, PHONE, start, may=("apply", "delete"))
  expect(page.locator(".nk-fab:visible")).to_have_count(0)
  assert stand.listed == [start]


@pytest.mark.parametrize("lang", kinds.LANGS)
@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("start", ["data/accesses", "tables/tables"])
def test_who_may_at_one_product_alone_is_offered_that_one_alone(lists_page, start, size, lang):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, start, lang=lang, may=(), creatable=["shop-orders"])
  # One question for the whole list, and none on a refresh.
  data.read_again(page)
  assert stand.listed == [start]
  sheet = forms.create(page)
  products = sheet.get_by_role("radiogroup", name=WORDS[lang]["labels"][0])
  expect(products.locator(".nk-pick-title")).to_have_text(["shop-orders"])
  forms.fits(page, expect, sheet)
  forms.shot(page, f"one-product-{start.split('/')[1]}-{lang}-{size[0]}")
  assert stand.listed == [start, start]


# A Product, by its contract (#3737). The API reads the text: the stand-in gives what the real one answers (api/test_data_routes.py).

PASTED = """apiVersion: v3.2.0
kind: DataContract
id: billing-invoices
version: 1.0.0
team:
  name: billing
schema:
  - name: invoices
    properties:
      - name: invoice_id
        classification: internal
        description: <img src=x onerror="document.body.dataset.ran = 1"> a very long line that would push the page sideways if the box did not wrap it on a phone
"""
STORED = "apiVersion: v3.2.0\nkind: DataContract\nid: nereus-checks\nversion: 2.0.0\nteam:\n  name: platform\n"
PRODUCT = {
  "en": {"one": "product", "label": "Contract", "help": "Paste the product's ODCS v3.2.0 file: its id is the product's name.", "required": "Contract is required.", "same": "Nothing changed",
         "kept": "Comments and what Nereus does not keep are not here.",
         "confirm": "A new Team revokes every access, and the rows of a table taken out are shown no more.", "gone": "Its accesses are revoked. Its tables and their rows stay."},
  "pt-BR": {"one": "produto", "label": "Contrato", "help": "Cole o arquivo ODCS v3.2.0 do produto: o id dele é o nome do produto.", "required": "Falta preencher: Contrato.", "same": "Nada mudou",
            "kept": "Comentários e o que o Nereus não guarda não estão aqui.",
            "confirm": "Um novo Team revoga todos os acessos, e as linhas de uma tabela retirada não aparecem mais.",
            "gone": "Os acessos a ele são revogados. As tabelas dele e as linhas delas ficam."},
}
TEAMS = [{"metadata": {"name": "tea-1"}, "spec": {"name": "billing", "owner": data.CORE}}]
OWNER = {"kind": "Team", "id": data.PLATFORM}


class Contracts:
  """The API's routes of a Product and its contract. answers: what each write gives, in order: None for a yes, a (status, body), or "abort"
  for no answer. takes: whether the dry run says that the change takes something away. text: what an Edit starts from, a (status, body) for a refusal."""

  def __init__(self, page, stand, teams=TEAMS, answers=(), takes=False, text=STORED, result="configured"):
    self.stand, self.teams, self.answers, self.takes, self.text, self.result = stand, teams, list(answers), takes, text, result
    self.sent, self.dry, self.asked = [], [], 0
    page.route(re.compile(r"/v1/teams/teams\?creates="), self.offers)
    page.route(re.compile(r"/v1/data/products(/[^/?]+)?(/contract)?(\?dryRun=true)?$"), self.answer)

  def offers(self, route):
    assert route.request.url.endswith("?creates=data/products")
    self.asked += 1
    route.fulfill(status=200, json={"items": self.teams})

  def answer(self, route):
    request = route.request
    name, contract, dry = re.search(r"/products(?:/([^/?]+))?(/contract)?(\?dryRun=true)?$", request.url).groups()
    if contract:
      status, body = self.text if isinstance(self.text, tuple) else (200, {"text": self.text})
      route.fulfill(status=status, json=body)
    elif request.method == "GET":
      route.fallback()
    elif request.method == "DELETE":
      self.sent.append(("DELETE", name))
      self.stand.items["products"] = [each for each in self.stand.items["products"] if each["metadata"]["name"] != name]
      route.fulfill(status=200, json={"result": "deleted"})
    elif dry:
      self.dry.append(request.post_data_json)
      route.fulfill(status=200, json={"result": "dryRun", "existed": True, **({"takesAway": True} if self.takes else {})})
    else:
      self.sent.append((request.method, name, request.post_data_json))
      answer = self.answers.pop(0) if self.answers else None
      if answer == "abort":
        route.abort()
      elif answer:
        route.fulfill(status=answer[0], json=answer[1])
      else:
        made = data.product(name or "billing-invoices", data.PLATFORM, "3.0.0", "2026-12-24T11:59:30Z", [{"name": "invoices", "properties": data.RUN_COLUMNS}])
        self.stand.items["products"] = [each for each in self.stand.items["products"] if each["metadata"]["name"] != made["metadata"]["name"]] + [made]
        route.fulfill(status=200, json={"result": self.result if name else "created", "existed": bool(name), "object": made})


def products_at(opened, size, name="", lang="en", may=("apply", "delete"), **api):
  screen = types.SimpleNamespace(ENTRY=ENTRIES["data"], ITEMS={path.split("/")[1]: items for path, items in data.ITEMS.items() if path.startswith("data/")})
  screen.ENTRY["kinds"]["products"]["createOf"] = "teams/teams"
  # The routes are there before the screen asks: the first tab opened is another's.
  page, stand = kinds.opened_at(opened, size, screen, "accesses", {**JOINED["data"], "products": {"contract": {"type": "document", "required": True}}}, mandate=False, may=may, products=data.PRODUCTS,
                                more=(ENTRIES["tables"],), lists={"/v1/tables/tables": data.TABLES}, lang=lang)
  contracts = Contracts(page, stand, **api)
  page.evaluate("(hash) => { location.hash = hash; }", f"#/data/products{'/' + name if name else ''}")
  page.locator(f"{SCREEN_AT} .nk-split:not([data-loading])").wait_for()
  page.locator(f'{SCREEN_AT}[data-can-delete="known"]').wait_for()
  return page, contracts


def box_of(sheet):
  return sheet.locator('textarea[name="contract"]')


@pytest.mark.parametrize("lang", kinds.LANGS)
@pytest.mark.parametrize("size", SIZES)
def test_a_product_is_made_by_pasting_its_contract(lists_page, size, lang):
  opened, expect = lists_page
  page, contracts = products_at(opened, size, lang=lang)
  sheet, said, words = forms.create(page), SAID[lang], PRODUCT[lang]
  expect(sheet.locator(".nk-sheet-title")).to_have_text(said["new"].format(words["one"]))
  expect(sheet.locator(".nk-field-label")).to_have_text([words["label"]])
  expect(sheet.locator(".nk-field-help")).to_have_text([words["help"]])
  expect(box_of(sheet)).to_be_focused()
  forms.save(sheet)
  expect(forms.error_of(sheet, "contract")).to_have_text(words["required"])
  box_of(sheet).fill(PASTED)
  page.wait_for_function("() => { const box = document.querySelector('textarea[name=contract]'); return box.value && box.scrollWidth <= box.clientWidth; }")
  forms.fits(page, expect, sheet)
  box_of(sheet).scroll_into_view_if_needed()
  forms.shot(page, f"create-product-{lang}-{size[0]}")
  kinds.shows(page, expect, sheet, "nereus data product apply --from-file product.yaml", "kind: DataContract", "id: billing-invoices", "<img src=x")
  forms.save(sheet)
  expect(sheet).to_have_count(0)
  assert contracts.sent == [("POST", None, {"contract": PASTED})] and contracts.dry == [] and contracts.asked == 1
  expect(page.locator(".nk-outcome-said")).to_contain_text(said["made"].format("billing-invoices"))
  expect(page).to_have_url(re.compile("#/data/products/billing-invoices$"))
  expect(page.locator("body[data-ran]")).to_have_count(0)


@pytest.mark.parametrize("name", ["", "nereus-checks"])
def test_the_form_of_a_contract_holds_together_on_a_phone_and_keeps_its_actions_over_the_keyboard(lists_page, name):
  opened, expect = lists_page
  page, _ = products_at(opened, PHONE, name)
  sheet = forms.edit(page) if name else forms.create(page)
  expect(box_of(sheet)).to_be_focused()
  if not name:
    box_of(sheet).fill(PASTED)
  forms.holds_together(page)


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("answer, words", [
  (forms.refusal(422, "Refused", "data/products/billing-invoices refused: column invoices.invoice_id has no classification. Add classification (as internal) to every column"),
   "data/products/billing-invoices refused: column invoices.invoice_id has no classification."),
  (forms.refusal(409, "AlreadyExists", "data/products/billing-invoices already exists. To change it, apply its contract:\n  nereus"), "data/products/billing-invoices already exists."),
  (forms.refusal(413, "TooLarge", "the contract is larger than 1 MiB: no contract needs that much. Nothing was changed."), "the contract is larger than 1 MiB: no contract needs that much."),
  ((413, {}), "The text is too long."),
  (forms.refusal(400, "Invalid", f"the contract is not read: <b>{'x' * 300}</b>"), f"the contract is not read: <b>{'x' * 300}</b>"),
])
def test_a_refused_contract_says_why_under_the_box_and_keeps_the_text(lists_page, size, answer, words):
  opened, expect = lists_page
  page, contracts = products_at(opened, size, answers=[answer])
  sheet = forms.create(page)
  box_of(sheet).fill(PASTED)
  forms.save(sheet)
  error = forms.error_of(sheet, "contract")
  expect(error).to_have_text(words)
  expect(error).to_be_in_viewport()
  expect(box_of(sheet)).to_have_value(PASTED)
  forms.fits(page, expect, sheet)
  box_of(sheet).scroll_into_view_if_needed()
  forms.shot(page, f"product-refused-{answer[0]}-{size[0]}")
  forms.save(sheet)
  expect(sheet).to_have_count(0)
  assert len(contracts.sent) == 2


@pytest.mark.parametrize("answer, words", [
  ("abort", "The API could not be reached: check the connection."), (forms.refusal(403, "Forbidden", "raw words"), "You may not do this: ask an administrator."),
])
def test_a_contract_with_no_answer_or_no_right_is_said_over_the_form(lists_page, answer, words):
  opened, expect = lists_page
  page, _ = products_at(opened, PHONE, answers=[answer])
  sheet = forms.create(page)
  box_of(sheet).fill(PASTED)
  forms.save(sheet)
  forms.told(expect, sheet, words)
  expect(box_of(sheet)).to_have_value(PASTED)


def test_who_may_make_a_product_for_no_team_sees_no_plus(lists_page):
  opened, expect = lists_page
  page, contracts = products_at(opened, PHONE, teams=[], may=("create", "apply", "delete"))
  expect(data.deletes.rows(page)).to_have_text(["lake-runs", "nereus-checks", "shop-orders"])
  expect(page.locator(".nk-fab:visible")).to_have_count(0)
  assert contracts.asked == 1


@pytest.mark.parametrize("lang", kinds.LANGS)
@pytest.mark.parametrize("size", SIZES)
def test_an_edit_starts_from_the_stored_contract_and_sends_the_whole_text(lists_page, size, lang):
  opened, expect = lists_page
  page, contracts = products_at(opened, size, "nereus-checks", lang=lang)
  assert {"verb": "apply", "reef": "data", "kinds": "products", "owner": OWNER} in contracts.stand.asked
  sheet = forms.edit(page)
  expect(sheet.locator(".nk-sheet-title")).to_have_text(SAID[lang]["edit"].format("nereus-checks"))
  expect(box_of(sheet)).to_have_value(STORED)
  expect(sheet.locator(".nk-field-help")).to_have_text(PRODUCT[lang]["kept"])
  forms.fits(page, expect, sheet)
  kinds.shows(page, expect, sheet, "nereus data product apply --from-file nereus-checks.yaml", "version: 2.0.0")
  text = STORED.replace("2.0.0", "3.0.0")
  box_of(sheet).fill(text)
  box_of(sheet).scroll_into_view_if_needed()
  forms.shot(page, f"edit-product-{lang}-{size[0]}")
  forms.save(sheet)
  expect(sheet).to_have_count(0)
  body = {"contract": text, "mustNotExist": False}
  assert contracts.dry == [body] and contracts.sent == [("PUT", "nereus-checks", body)]
  expect(page.locator(".nk-outcome-said")).to_contain_text(SAID[lang]["saved"].format("nereus-checks"))


def test_an_edit_that_changes_nothing_sends_nothing_and_one_the_api_calls_unchanged_says_so(lists_page):
  opened, expect = lists_page
  page, contracts = products_at(opened, DESKTOP, "nereus-checks", result="unchanged")
  sheet = forms.edit(page)
  expect(box_of(sheet)).to_have_value(STORED)
  forms.save(sheet)
  expect(sheet).to_have_count(0)
  expect(page.locator(".nk-snack")).to_contain_text(PRODUCT["en"]["same"])
  assert contracts.sent == [] and contracts.dry == []
  page.locator(".nk-snack-close").click()
  sheet = forms.edit(page)
  box_of(sheet).fill(STORED + "# a comment")
  forms.save(sheet)
  expect(sheet).to_have_count(0)
  expect(page.locator(".nk-snack")).to_contain_text(PRODUCT["en"]["same"])
  assert len(contracts.sent) == 1


@pytest.mark.parametrize("lang", kinds.LANGS)
@pytest.mark.parametrize("size", SIZES)
def test_an_edit_that_takes_something_away_asks_for_the_name_first(lists_page, size, lang):
  opened, expect = lists_page
  page, contracts = products_at(opened, size, "nereus-checks", lang=lang, takes=True)
  sheet = forms.edit(page)
  box_of(sheet).fill(STORED.replace("platform", "sales"))
  forms.save(sheet)
  asks = page.locator(kinds.DIALOG)
  asks.locator('[data-act="cancel"]').click()
  expect(asks).to_have_count(0)
  expect(box_of(sheet)).to_have_value(STORED.replace("platform", "sales"))
  assert contracts.sent == []
  kinds.confirmed(page, expect, sheet, lang, "nereus-checks", PRODUCT[lang]["confirm"], f"product-takes-{lang}-{size[0]}")
  assert len(contracts.sent) == 1


def test_an_edit_is_never_written_over_another_s(lists_page):
  opened, expect = lists_page
  page, contracts = products_at(opened, PHONE, "nereus-checks")
  sheet = forms.edit(page)
  box_of(sheet).fill(STORED + "status: draft")
  contracts.text = STORED.replace("2.0.0", "2.1.0")
  for _ in range(2):
    forms.save(sheet)
    expect(sheet.locator(".reef-form-refusal")).to_have_text("It changed meanwhile: copy your text, close this and edit it again.")
  contracts.text = forms.refusal(404, "NotFound", "raw words")
  forms.save(sheet)
  forms.told(expect, sheet, "nereus-checks was deleted meanwhile.")
  expect(box_of(sheet)).to_have_value(STORED + "status: draft")
  assert contracts.sent == [] and contracts.dry == []


def test_an_edit_is_not_written_over_a_change_made_while_the_name_was_asked(lists_page):
  opened, expect = lists_page
  page, contracts = products_at(opened, PHONE, "nereus-checks", takes=True)
  sheet = forms.edit(page)
  mine = STORED.replace("platform", "sales")
  box_of(sheet).fill(mine)
  forms.save(sheet)
  asks = page.locator(kinds.DIALOG)
  asks.locator("input").fill("nereus-checks")
  contracts.text = STORED.replace("2.0.0", "2.1.0")
  asks.locator('[data-act="ok"]').click()
  expect(sheet.locator(".reef-form-refusal")).to_have_text("It changed meanwhile: copy your text, close this and edit it again.")
  expect(box_of(sheet)).to_have_value(mine)
  assert len(contracts.dry) == 1 and contracts.sent == []


def test_a_contract_that_is_not_read_opens_no_form(lists_page):
  opened, expect = lists_page
  page, _ = products_at(opened, PHONE, "nereus-checks", text=(503, {}))
  forms.edit(page)
  expect(page.locator(".nk-snack[data-refused]")).to_contain_text("nereus-checks was not opened.")
  expect(page.locator("dialog.nk-sheet")).to_have_count(0)


@pytest.mark.parametrize("lang", kinds.LANGS)
@pytest.mark.parametrize("size", SIZES)
def test_a_product_is_deleted_by_its_name_and_says_what_goes(lists_page, size, lang):
  opened, expect = lists_page
  page, contracts = products_at(opened, size, "nereus-checks", lang=lang)
  assert {"verb": "delete", "reef": "data", "kinds": "products", "owner": OWNER} in contracts.stand.asked
  data.deletes.press(page)
  box = page.locator(data.deletes.DIALOG)
  expect(box.locator(".project-delete-text")).to_have_text(PRODUCT[lang]["gone"])
  data.deletes.fits(page, expect, box)
  forms.shot(page, f"delete-product-{lang}-{size[0]}")
  data.deletes.confirm(page, "nereus-checks")
  expect(box).to_have_count(0)
  expect(data.deletes.rows(page)).to_have_text(["lake-runs", "shop-orders"])
  assert contracts.sent == [("DELETE", "nereus-checks")]


def test_who_only_reads_a_product_gets_no_edit_and_no_delete(lists_page):
  opened, expect = lists_page
  page, _ = products_at(opened, DESKTOP, "nereus-checks", may=(), teams=[])
  expect(page.locator(f"{SCREEN_AT} .nk-item-title")).to_contain_text("nereus-checks")
  for act in ("edit", "delete"):
    expect(page.locator(f'{SCREEN_AT} [data-act="{act}"]')).to_have_count(0)
