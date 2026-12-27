"""A Database made from the + in the real portal (#3724, #3735), at the place of the bar, by the form this repository ships
(interfaces/database/screen.yaml), in both languages; Edit changes whether its user manages roles, and nothing else. What a form does
for any Reef is held by test_reef_screen_form_browser.py, and the place by test_reef_rooms_screen_browser.py. At 390 x 844, 412 x 640
and 1440 x 900. NEREUS_SHOTS=<folder> keeps a picture of each form. Skips when there is no browser."""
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


kinds = load("kind_forms", HERE / "kind_forms.py")
databases = load("reef_database_screen_browser", HERE / "test_reef_database_screen_browser.py")
forms, SAID, SCREEN_AT, ORG, SHOP = kinds.forms, kinds.SAID, kinds.SCREEN_AT, kinds.ORG, kinds.SHOP
lists_page = forms.lists_page
PHONE, SHORT, SIZES = forms.PHONE, forms.SHORT, forms.SIZES
# What GET /v1/screens says of the form, from the CRD: held by cli/tests/test_reef_screen.py.
JOINED = {"databases": {"engine": {"type": "string", "enum": ["postgres"], "required": True}, "role-admin": {"type": "boolean", "required": False}}}
WORDS = {
  "en": {"one": "database", "yes": "Yes", "no": "No", "help": "The protocol its code speaks.", "lines": ["Its user creates and drops roles of its own", "Its user manages no role"],
         "stops": "With No, code that creates roles with its user fails, and every Access to it loses its credential."},
  "pt-BR": {"one": "database", "yes": "Sim", "no": "Não", "help": "O protocolo que o código dela fala.", "lines": ["O usuário dela cria e apaga os próprios roles", "O usuário dela não gerencia roles"],
            "stops": "Com Não, o código que cria roles com o usuário dela falha, e todo Access a ela perde a credencial."},
}


def opened_at(opened, size, start="databases", places=None, **api):
  return kinds.opened_at(opened, size, databases, start, JOINED, places=places, **api)


def pick(sheet, group, title):
  sheet.get_by_role("radiogroup", name=group).get_by_role("radio", name=re.compile(f"^{title}")).click()


@pytest.mark.parametrize("lang", kinds.LANGS)
@pytest.mark.parametrize("size", SIZES)
def test_a_database_is_created_at_the_project_of_the_bar(lists_page, size, lang):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, places={SHOP["id"]: True}, project=SHOP, lang=lang)
  sheet, said, words = forms.create(page), SAID[lang], WORDS[lang]
  expect(sheet.locator(".nk-sheet-title")).to_have_text(said["new"].format(words["one"]))
  expect(sheet.locator(".nk-field-label")).to_have_text([said["name"], said["owner"], "Engine", "Role admin"])
  expect(sheet.locator(".nk-field-help")).to_have_text([said["name-help"], said["owner-help"], words["help"]])
  expect(sheet.get_by_role("radiogroup", name="Role admin").locator(".nk-pick-line")).to_have_text(words["lines"])
  expect(sheet.locator('[name="owner"]')).to_have_value("project/acme/shop")
  expect(sheet).not_to_contain_text(re.compile(rf"namespace|{databases.SYSTEM}|prj-", re.IGNORECASE), use_inner_text=True)
  forms.fits(page, expect, sheet)
  sheet.locator('[name="name"]').fill("orders")
  pick(sheet, "Engine", "postgres")
  pick(sheet, "Role admin", words["yes"])
  sheet.locator('[name="name"]').scroll_into_view_if_needed()
  forms.shot(page, f"create-database-{lang}-{size[0]}")
  kinds.shows(page, expect, sheet, "nereus database create orders --owner project/acme/shop --engine postgres --role-admin", "kind: Database", "name: orders", "roleAdmin: true")
  forms.save(sheet)
  expect(sheet).to_have_count(0)
  assert stand.sent == [("databases/orders", {"spec": {"owner": SHOP, "engine": "postgres", "roleAdmin": True}, "mustNotExist": True})] and stand.marks == [True]
  expect(page.locator(".nk-outcome-said")).to_contain_text(said["made"].format("orders"))
  expect(page).to_have_url(re.compile("#/database/databases/orders$"))
  expect(page.locator(f"{SCREEN_AT} .nk-facts dd")).to_have_text(["project/acme/shop", "postgres", words["yes"]])


def test_a_database_left_as_it_comes_manages_no_role(lists_page):
  opened, expect = lists_page
  page, stand = opened_at(opened, PHONE, places={ORG["id"]: True})
  sheet = forms.create(page)
  expect(sheet.locator('[name="owner"]')).to_have_value("organization/acme")
  expect(sheet.locator('[role="radio"][aria-checked="true"] .nk-pick-title')).to_have_text(["No"])
  sheet.locator('[name="name"]').fill("orders")
  forms.save(sheet)
  expect(sheet).to_contain_text("Engine is required.")
  assert stand.sent == []
  pick(sheet, "Engine", "postgres")
  forms.save(sheet)
  expect(sheet).to_have_count(0)
  assert stand.sent == [("databases/orders", {"spec": {"owner": ORG, "engine": "postgres"}, "mustNotExist": True})]


def test_a_database_with_the_mandate_untouched_is_made_with_the_default_it_shows(lists_page, monkeypatch):
  """The API stores no pick of its own: one that named none would lose its Nereid when the Reef's default moves."""
  opened, expect = lists_page
  other = {"name": "another", "nereid": "another", "default": False}
  screen = copy.deepcopy(databases.ENTRY)
  screen["kinds"]["databases"]["mandates"].append(other)
  monkeypatch.setattr(databases, "ENTRY", screen)
  page, stand = opened_at(opened, PHONE, places={ORG["id"]: True})
  sheet = forms.create(page)
  expect(sheet.get_by_role("radiogroup", name="Mandate").locator('[aria-checked="true"] .nk-pick-title')).to_have_text("cloudnative-pg")
  sheet.locator('[name="name"]').fill("orders")
  pick(sheet, "Engine", "postgres")
  forms.save(sheet)
  expect(sheet).to_have_count(0)
  assert stand.sent == [("databases/orders", {"spec": {"owner": ORG, "engine": "postgres", "mandate": "cloudnative-pg"}, "mustNotExist": True})]


@pytest.mark.parametrize("held, words", [
  (forms.refusal(409, "AlreadyExists", "database/databases/shop already exists."), "This name is taken: choose another."),
  (forms.refusal(400, "Invalid", "'a.b' is not a valid database name: lowercase letters, digits and '-', starting with a letter, at most 41"),
   "'a.b' is not a valid database name: lowercase letters, digits and '-', starting with a letter, at most 41"),
])
def test_a_name_the_api_refuses_is_said_at_its_box(lists_page, held, words):
  opened, expect = lists_page
  page, stand = opened_at(opened, SHORT, places={SHOP["id"]: True}, project=SHOP, held=[held])
  sheet = forms.create(page)
  sheet.locator('[name="name"]').fill("a.b")
  pick(sheet, "Engine", "postgres")
  forms.save(sheet)
  expect(forms.error_of(sheet, "name")).to_have_text(words)
  assert len(stand.items["databases"]) == len(databases.NAMES)


def test_who_may_not_create_at_the_place_sees_no_plus(lists_page):
  opened, expect = lists_page
  page, stand = opened_at(opened, PHONE, places={SHOP["id"]: True})
  expect(page.locator(".nk-fab:visible")).to_have_count(0)
  assert ORG in [each.get("owner") for each in stand.asked if each["kinds"] == "databases"]
  kinds.rooms.choose(page, SHOP)
  expect(page.locator(".nk-fab:visible")).to_have_count(1)


@pytest.mark.parametrize("lang", kinds.LANGS)
@pytest.mark.parametrize("size", SIZES)
def test_an_edit_takes_the_right_to_manage_roles_back_and_keeps_the_rest(lists_page, size, lang):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, "databases/checks", lang=lang)
  before = copy.deepcopy(stand.named("databases", "checks")["spec"])
  sheet, said, words = forms.edit(page), SAID[lang], WORDS[lang]
  expect(sheet.locator(".nk-sheet-title")).to_have_text(said["edit"].format("checks"))
  for field, value in {"name": "checks", "engine": "postgres"}.items():
    expect(sheet.locator(f'input[name="{field}"]')).to_have_attribute("readonly", "")
    expect(sheet.locator(f'input[name="{field}"]')).to_have_value(value)
  expect(sheet).not_to_contain_text(re.compile(rf"namespace|{databases.SYSTEM}", re.IGNORECASE), use_inner_text=True)
  forms.fits(page, expect, sheet)
  pick(sheet, "Role admin", words["no"])
  forms.shot(page, f"edit-database-{lang}-{size[0]}")
  kinds.shows(page, expect, sheet, "nereus database apply --from-file checks.yaml", "kind: Database", "roleAdmin: false")
  kinds.confirmed(page, expect, sheet, lang, "checks", words["stops"], f"confirm-database-{lang}-{size[0]}")
  assert stand.sent == [("databases/checks", {"spec": {**before, "roleAdmin": False}, "mustNotExist": False})] and stand.marks == [False]
  expect(page.locator(".nk-outcome-said")).to_contain_text(said["saved"].format("checks"))
  expect(page.locator(f"{SCREEN_AT} .nk-facts dd").last).to_have_text(words["no"])


def test_an_edit_that_is_not_confirmed_sends_nothing(lists_page):
  opened, expect = lists_page
  page, stand = opened_at(opened, PHONE, "databases/checks")
  sheet = forms.edit(page)
  pick(sheet, "Role admin", "No")
  forms.save(sheet)
  asks = page.locator(kinds.DIALOG)
  asks.locator('[data-act="cancel"]').click()
  expect(asks).to_have_count(0)
  expect(sheet).to_be_visible()
  assert stand.sent == [] and stand.named("databases", "checks")["spec"]["roleAdmin"] is True


def test_who_may_not_change_a_database_sees_no_edit(lists_page):
  opened, expect = lists_page
  page, stand = opened_at(opened, PHONE, "databases/checks", may=("create", "delete"))
  expect(page.locator(f'{SCREEN_AT} [data-act="delete"]')).to_have_count(1)
  expect(page.locator(f'{SCREEN_AT} [data-act="edit"]')).to_have_count(0)
  assert "apply" in {each["verb"] for each in stand.asked}
