"""A Workload and a Package made from the + and edited in the real portal (#3733), at the place of the bar, by the forms this repository
ships (reefs/catalog/screen.yaml): who uses one is never said by a box left alone, Nobody is an answer of its own, and an Edit keeps what
the form does not ask for. The types' forms are in test_reef_catalog_screen_form_browser.py, what a form does for any Reef in
test_reef_screen_form_browser.py, and the place in test_reef_rooms_screen_browser.py. In both languages, at 390 x 844, 412 x 640 and
1440 x 900. NEREUS_SHOTS=<folder> keeps a picture of each form. Skips when there is no browser."""
import copy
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
catalog = load("reef_catalog_screen_browser", HERE / "test_reef_catalog_screen_browser.py")
forms, SAID, SCREEN_AT, ORG, SHOP = kinds.forms, kinds.SAID, kinds.SCREEN_AT, kinds.ORG, kinds.SHOP
lists_page = forms.lists_page
PHONE, SHORT, DESKTOP, SIZES = forms.PHONE, forms.SHORT, forms.DESKTOP, forms.SIZES
SCREEN = types.SimpleNamespace(ENTRY=catalog.ENTRY, ITEMS=catalog.OBJECTS)
NAMED, SOURCE = {"type": "string", "required": True}, {each: {"type": "string", "required": False} for each in ("repository", "branch", "path")}
AUDIENCE = {"type": "array", "items": "string", "required": True, "enum": ["programs", "people", "agents"]}
# What GET /v1/screens says of each form, from the CRDs: held by cli/tests/test_reef_screen.py.
JOINED = {
  "workloads": {"type": NAMED, "audience": AUDIENCE, **SOURCE},
  "packages": {"type": NAMED, "registry": {**NAMED, "enum": ["git", "oci", "http", "pypi", "npm", "maven"]}, "published": NAMED, "audience": AUDIENCE, **SOURCE},
}
WORDS = {
  "en": {"type": "Type", "audience": "Audience", "nobody": "Nobody", "missing": "Audience is required.", "source": ["Repository", "Branch", "Folder"], "registry": ["Published on", "Published as"],
         "who": {"workloads": "Who talks to it; press Nobody when no one does.", "packages": "Who uses it; press Nobody when no one does."},
         "helps": ["Where its source is, starting with https://.", "Used only when it has no tag, version range, reference or commit.", "Empty is the whole repository."], "registry-helps": ["One its type takes.", "Its name in the registry."]},
  "pt-BR": {"type": "Tipo", "audience": "Público", "nobody": "Ninguém", "missing": "Falta preencher: Público.", "source": ["Repositório", "Branch", "Pasta"], "registry": ["Publicado em", "Publicado como"],
            "who": {"workloads": "Quem fala com ele; se não for ninguém, marque Ninguém.", "packages": "Quem usa; se não for ninguém, marque Ninguém."},
            "helps": ["Onde está o código dele, começando com https://.", "Só vale quando não há tag, faixa de versões, referência ou commit.", "Vazio é o repositório inteiro."], "registry-helps": ["Um dos que o tipo dele aceita.", "O nome dele no registry."]},
}
GIT = catalog.GIT
# Beside the command of a new one, which writes over one of the same name; and beside an edit's.
REPLACES = {"en": ("This command replaces one of the same name.", "The file the command takes: it replaces one of the same name."),
            "pt-BR": ("Este comando substitui um item de mesmo nome.", "O arquivo que o comando recebe: ele substitui um item de mesmo nome.")}
CHANGES = {"en": ("The portal runs the same as this command.", "The file the command takes."), "pt-BR": ("O portal faz o mesmo que este comando.", "O arquivo que o comando recebe.")}
UNPUBLISHED = {"en": "What is published may not come from the new source.", "pt-BR": "O que está publicado pode não vir do código novo."}
MIXED = {"en": "A build under way may mix the old source and the new.", "pt-BR": "Um build em andamento pode misturar o código antigo e o novo."}


def opened_at(opened, size, start="workloads", places=None, **api):
  return kinds.opened_at(opened, size, SCREEN, start, JOINED, places=places, mandate=False, **api)


def pick(sheet, value):
  sheet.locator(f'[role="radio"][data-value="{value}"]').click()


def chip(sheet, value):
  """A chip of the audience by its value; Nobody's is empty."""
  return sheet.locator(f'.nk-chip[data-value="{value}"]')


def pressed(sheet):
  return sheet.locator('.nk-chip[aria-pressed="true"]')


def hinted(page, expect, sheet, words):
  """What is said beside the command, and beside its file."""
  for act, line in zip(("cli", "yaml"), words):
    sheet.locator(f'[data-act="{act}"]').click()
    expect(page.locator(".nk-cli-hint")).to_have_text(line)
    page.keyboard.press("Escape")
    expect(page.locator(".nk-cli")).to_have_count(0)


def held(page, plural, name, stand, **more):
  """The stored spec with more in it, read again by the screen."""
  spec = stand.named(plural, name)["spec"]
  spec.update(more)
  page.evaluate("(at) => [...document.querySelectorAll(at)].find((each) => each.getClientRects().length).refresh()", "nereus-reef-screen")
  return copy.deepcopy(spec)


@pytest.mark.parametrize("lang", kinds.LANGS)
@pytest.mark.parametrize("size", SIZES)
def test_a_workload_is_created_at_the_project_of_the_bar(lists_page, size, lang):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, places={SHOP["id"]: True}, project=SHOP, lang=lang)
  sheet, said, words = forms.create(page), SAID[lang], WORDS[lang]
  expect(sheet.locator(".nk-sheet-title")).to_have_text(said["new"].format("workload"))
  expect(sheet.locator(".nk-field-label")).to_have_text([said["name"], said["owner"], words["type"], words["audience"], *words["source"]])
  expect(sheet.locator(".nk-field-help")).to_have_text([said["name-help"], said["owner-help"], words["who"]["workloads"], *words["helps"]])
  expect(sheet.locator('[name="owner"]')).to_have_value("project/acme/shop")
  expect(sheet.locator(".nk-chip")).to_have_text(["programs", "people", "agents", words["nobody"]])
  expect(pressed(sheet)).to_have_count(0)
  expect(sheet).not_to_contain_text(re.compile(r"namespace|prj-", re.IGNORECASE), use_inner_text=True)
  forms.fits(page, expect, sheet)
  sheet.locator('[name="name"]').fill("orders")
  pick(sheet, "service")
  chip(sheet, "programs").click()
  chip(sheet, "people").click()
  for name, value in {"repository": f"{GIT}/orders", "branch": "main", "path": "api/"}.items():
    sheet.locator(f'[name="{name}"]').fill(value)
  chip(sheet, "programs").scroll_into_view_if_needed()
  forms.shot(page, f"create-workload-{lang}-{size[0]}")
  kinds.shows(page, expect, sheet, "nereus catalog apply --from-file orders.yaml", "kind: Workload", "name: orders", "- people", "branch: main")
  hinted(page, expect, sheet, REPLACES[lang])
  forms.save(sheet)
  expect(sheet).to_have_count(0)
  spec = {"owner": SHOP, "type": "service", "audience": ["programs", "people"], "source": {"repository": f"{GIT}/orders", "ref": {"branch": "main"}, "path": "api/"}}
  assert stand.sent == [("workloads/orders", {"spec": spec, "mustNotExist": True})] and stand.marks == [True]
  expect(page.locator(".nk-outcome-said")).to_contain_text(said["made"].format("orders"))
  expect(page).to_have_url(re.compile("#/catalog/workloads/orders$"))


@pytest.mark.parametrize("lang", kinds.LANGS)
def test_every_answer_is_whole_in_sight_on_a_phone(lists_page, lang):
  """The chips of a form wrap: one behind a scroll is an answer nobody sees."""
  opened, expect = lists_page
  page, _ = opened_at(opened, PHONE, places={ORG["id"]: True}, lang=lang)
  sheet = forms.create(page)
  expect(sheet.locator(".nk-chip")).to_have_count(4)
  page.wait_for_function("""() => {
    const group = document.querySelector("dialog[open] .reef-form-chips"), edge = group.parentElement.getBoundingClientRect();
    return edge.width > 0 && [...group.children].every((each) => each.getBoundingClientRect().right <= edge.right + 0.5);
  }""")


@pytest.mark.parametrize("lang", kinds.LANGS)
def test_an_audience_left_alone_is_asked_for_and_nobody_is_an_answer(lists_page, lang):
  opened, expect = lists_page
  page, stand = opened_at(opened, PHONE, places={ORG["id"]: True}, lang=lang)
  sheet, words = forms.create(page), WORDS[lang]
  sheet.locator('[name="name"]').fill("quiet")
  pick(sheet, "job")
  forms.save(sheet)
  expect(sheet).to_contain_text(words["missing"])
  forms.shot(page, f"missing-audience-{lang}")
  assert stand.sent == []
  chip(sheet, "").click()
  expect(sheet).not_to_contain_text(words["missing"])
  expect(pressed(sheet)).to_have_text([words["nobody"]])
  kinds.shows(page, expect, sheet, "nereus catalog apply --from-file quiet.yaml", "audience: []")
  forms.save(sheet)
  expect(sheet).to_have_count(0)
  assert stand.sent == [("workloads/quiet", {"spec": {"owner": ORG, "type": "job", "audience": []}, "mustNotExist": True})]
  expect(page.locator(f"{SCREEN_AT} .nk-facts dd")).to_have_text(["job", "organization/acme", words["nobody"]])


def test_nobody_and_the_others_put_each_other_out(lists_page):
  opened, expect = lists_page
  page, _ = opened_at(opened, PHONE, places={ORG["id"]: True})
  sheet = forms.create(page)
  chip(sheet, "programs").click()
  chip(sheet, "agents").click()
  expect(pressed(sheet)).to_have_text(["programs", "agents"])
  chip(sheet, "").click()
  expect(pressed(sheet)).to_have_text(["Nobody"])
  expect(chip(sheet, "")).to_be_focused()
  chip(sheet, "people").click()
  expect(pressed(sheet)).to_have_text(["people"])
  chip(sheet, "people").click()
  expect(pressed(sheet)).to_have_count(0)


@pytest.mark.parametrize("lang", kinds.LANGS)
@pytest.mark.parametrize("size", SIZES)
def test_an_edit_of_a_workload_keeps_what_the_form_does_not_ask(lists_page, size, lang):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, "workloads/notices", lang=lang)
  before = held(page, "workloads", "notices", stand, port=8080, runs="always", chart={"package": "job-chart"}, later={"kept": [1, 2]},
                source={"repository": f"{GIT}/notices", "ref": {"tag": "v1.2.0"}, "contexts": {"library": "lib/library"}, "args": {"TITLE": "notices"}})
  sheet, said, words = forms.edit(page), SAID[lang], WORDS[lang]
  expect(sheet.locator(".nk-sheet-title")).to_have_text(said["edit"].format("notices"))
  expect(sheet.locator(".nk-field-label")).to_have_text([said["name"], said["owner"], words["type"], words["audience"], *words["source"]])
  expect(pressed(sheet)).to_have_text(["people"])
  for name in ("name", "owner"):
    expect(sheet.locator(f'input[name="{name}"]')).to_have_attribute("readonly", "")
  expect(sheet).not_to_contain_text(re.compile("namespace|backstage", re.IGNORECASE), use_inner_text=True)
  forms.fits(page, expect, sheet)
  chip(sheet, "").click()
  sheet.locator('[name="path"]').fill("api/")
  forms.shot(page, f"edit-workload-{lang}-{size[0]}")
  hinted(page, expect, sheet, CHANGES[lang])
  kinds.confirmed(page, expect, sheet, lang, "notices", MIXED[lang], f"confirm-workload-{lang}-{size[0]}")
  assert stand.sent == [("workloads/notices", {"spec": {**before, "audience": [], "source": {**before["source"], "path": "api/"}}, "mustNotExist": False})] and stand.marks == [False]
  expect(page.locator(".nk-outcome-said")).to_contain_text(said["saved"].format("notices"))


@pytest.mark.parametrize("at, warned", [("workloads/hello", MIXED), ("packages/shop-cli", UNPUBLISHED)])
@pytest.mark.parametrize("field, value", [("repository", "https://git.example.com/example/other"), ("branch", "next"), ("path", "web/")])
def test_another_source_asks_for_the_name_and_a_no_writes_nothing(lists_page, field, value, at, warned):
  opened, expect = lists_page
  page, stand = opened_at(opened, SHORT, at)
  sheet = forms.edit(page)
  sheet.locator(f'[name="{field}"]').fill(value)
  forms.save(sheet)
  asks = page.locator(kinds.DIALOG)
  expect(asks.locator(".nk-dialog-text")).to_have_text([warned["en"]])
  asks.locator('[data-act="cancel"]').click()
  expect(asks).to_have_count(0)
  expect(sheet.locator(f'[name="{field}"]')).to_have_value(value)
  assert stand.sent == []


def test_an_edit_opens_with_nobody_pressed_and_never_turns_no_answer_into_one(lists_page):
  opened, expect = lists_page
  page, stand = opened_at(opened, PHONE, "workloads/keycloak")
  sheet = forms.edit(page)
  expect(pressed(sheet)).to_have_text(["Nobody"])
  # Saved as it is, nothing is written.
  forms.save(sheet)
  expect(sheet).to_have_count(0)
  assert stand.sent == []
  sheet = forms.edit(page)
  chip(sheet, "").click()
  forms.save(sheet)
  expect(sheet).to_contain_text("Audience is required.")
  assert stand.sent == []


@pytest.mark.parametrize("lang", kinds.LANGS)
@pytest.mark.parametrize("size", SIZES)
def test_a_package_is_created_at_the_project_of_the_bar(lists_page, size, lang):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, "packages", places={SHOP["id"]: True}, project=SHOP, lang=lang)
  sheet, said, words = forms.create(page), SAID[lang], WORDS[lang]
  expect(sheet.locator(".nk-field-label")).to_have_text([said["name"], said["owner"], words["type"], *words["registry"], words["audience"], *words["source"]])
  expect(sheet.locator(".nk-field-help")).to_have_text([said["name-help"], said["owner-help"], *words["registry-helps"], words["who"]["packages"], *words["helps"]])
  forms.fits(page, expect, sheet)
  sheet.locator('[name="name"]').fill("base")
  pick(sheet, "image")
  pick(sheet, "oci")
  sheet.locator('[name="published"]').fill("registry.example.com/shop")
  chip(sheet, "programs").click()
  forms.shot(page, f"create-package-{lang}-{size[0]}")
  forms.save(sheet)
  expect(sheet).to_have_count(0)
  spec = {"owner": SHOP, "type": "image", "registry": "oci", "name": "registry.example.com/shop", "audience": ["programs"]}
  assert stand.sent == [("packages/base", {"spec": spec, "mustNotExist": True})] and stand.marks == [True]
  expect(page).to_have_url(re.compile("#/catalog/packages/base$"))


def test_an_edit_of_a_package_changes_what_was_asked_alone(lists_page):
  opened, expect = lists_page
  page, stand = opened_at(opened, PHONE, "packages/shop-cli")
  before = held(page, "packages", "shop-cli", stand, later={"kept": [1, 2]})
  sheet = forms.edit(page)
  expect(pressed(sheet)).to_have_text(["people", "agents"])
  chip(sheet, "agents").click()
  forms.save(sheet)
  expect(sheet).to_have_count(0)
  assert stand.sent == [("packages/shop-cli", {"spec": {**before, "audience": ["people"]}, "mustNotExist": False})]


@pytest.mark.parametrize("answer, field, words", [
  (forms.refusal(409, "AlreadyExists", "catalog/workloads/orders already exists"), "name", "This name is taken: choose another."),
  (forms.refusal(404, "NotFound", "workload orders does not exist: see 'nereus catalog workload list'"), "name", "This name cannot be used: choose another."),
  (forms.refusal(422, "OwnerNotFound", "owner project/prj-1 is not one node you can see"), "owner", "This place is gone, or you may not see it"),
  (forms.refusal(422, "Invalid", 'Workload "orders" is invalid: spec.source.repository: Invalid value: "http://x": should match the pattern'), "repository", "spec.source.repository: Invalid value"),
  (forms.refusal(422, "Contradiction", "catalog/workloads/orders: type service does not exist: see 'nereus catalog workload-type list'\n  Nothing was changed."), None, "type service does not exist"),
])
def test_a_refusal_is_said_where_it_belongs_and_keeps_what_was_pressed(lists_page, answer, field, words):
  opened, expect = lists_page
  page, stand = opened_at(opened, SHORT, places={SHOP["id"]: True}, project=SHOP, held=[answer])
  sheet = forms.create(page)
  sheet.locator('[name="name"]').fill("orders")
  pick(sheet, "service")
  chip(sheet, "").click()
  forms.save(sheet)
  if field:
    expect(forms.error_of(sheet, field)).to_contain_text(words)
    expect(forms.error_of(sheet, field)).to_be_in_viewport()
  else:
    forms.told(expect, sheet, words)
  expect(pressed(sheet)).to_have_text(["Nobody"])
  assert len(stand.sent) == 1


@pytest.mark.parametrize("plural", ["workloads", "packages"])
def test_who_may_not_create_at_the_place_sees_no_plus(lists_page, plural):
  opened, expect = lists_page
  page, stand = opened_at(opened, PHONE, plural, places={SHOP["id"]: True})
  expect(page.locator(".nk-fab:visible")).to_have_count(0)
  assert ORG in [each.get("owner") for each in stand.asked if each["kinds"] == plural]
  kinds.rooms.choose(page, SHOP)
  expect(page.locator(".nk-fab:visible")).to_have_count(1)


@pytest.mark.parametrize("start", ["workloads/hello", "packages/shop-cli"])
@pytest.mark.parametrize("may, edits", [((), 0), (("create",), 0), (("apply",), 1), ((503, {}), 0)])
def test_who_may_not_change_one_sees_no_edit_and_is_asked_at_its_owner(lists_page, start, may, edits):
  opened, expect = lists_page
  page, stand = opened_at(opened, DESKTOP, start, may=may)
  expect(page.locator(f'{SCREEN_AT} [data-act="edit"]')).to_have_count(edits)
  plural = start.split("/")[0]
  assert {"verb": "apply", "reef": "catalog", "kinds": plural, "owner": SHOP} in stand.asked
