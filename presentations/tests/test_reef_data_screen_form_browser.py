"""An Access asked for and a Table made from the + in the real portal (#3724, #3737, #3738), by the forms this repository ships
(reefs/data/screen.yaml, reefs/tables/screen.yaml), in both languages: the Product chosen from the list, no Mandate for an Access, which
the API takes from the Product, and no columns for a Table, which it copies from the contract. Neither has an Edit. What a form does for any Reef is held by test_reef_screen_form_browser.py. At 390 x 844, 412 x 640 and 1440 x 900. NEREUS_SHOTS=<folder> keeps a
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
PHONE, SHORT, SIZES = forms.PHONE, forms.SHORT, forms.SIZES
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
  expect(page.locator(".nk-snack")).to_contain_text(said["made"].format("sales-report"))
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
  expect(page.locator(".nk-snack")).to_contain_text(said["made"].format("steps"))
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


def test_a_product_has_no_plus(lists_page):
  opened, expect = lists_page
  page, _ = opened_at(opened, PHONE, "data/accesses")
  expect(page.locator(".nk-fab:visible")).to_have_count(1)
  page.evaluate("() => { location.hash = '#/data/products'; }")
  expect(data.deletes.rows(page)).to_have_text(["lake-runs", "nereus-checks", "shop-orders"])
  expect(page.locator(".nk-fab:visible")).to_have_count(0)
