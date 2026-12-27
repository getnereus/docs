"""A Registry made from the + at the place of the bar and edited in the real portal (#3724, #3728), by the form this repository ships
(reefs/registry/screen.yaml), in both languages: how old an unused image gets is asked with the name typed, since images go; a Repository
is made in a Registry of the list and never edited. What a form does for any Reef is held by test_reef_screen_form_browser.py, and the place by
test_reef_rooms_screen_browser.py. At 390 x 844, 412 x 640 and 1440 x 900. NEREUS_SHOTS=<folder> keeps a picture of each form.
Skips when there is no browser."""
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
registry = load("reef_registry_screen_browser", HERE / "test_reef_registry_screen_browser.py")
# The screen's test gives its objects by kind, and this one's stand-in by plural.
registry.ITEMS = {"registries": registry.REGISTRIES, "repositories": registry.REPOSITORIES}
forms, SAID, SCREEN_AT, DIALOG, SHOP = kinds.forms, kinds.SAID, kinds.SCREEN_AT, kinds.DIALOG, kinds.SHOP
lists_page = forms.lists_page
PHONE, SIZES = forms.PHONE, forms.SIZES
# What GET /v1/screens says of the form, from the CRD: held by cli/tests/test_reef_screen.py.
JOINED = {"registries": {"purge-unused": {"type": "string", "required": False}}, "repositories": {"registry": {"type": "string", "required": True}}}
WORDS = {
  "en": {"label": "Unused images go after", "help": "A number and s, m or h; empty keeps them all.", "edit": "Edit main", "ask": "Change main?", "saved": "main saved",
         "confirm": "With a time set, older images no delivery runs are deleted and cannot come back."},
  "pt-BR": {"label": "Imagens sem uso saem após", "help": "Um número e s, m ou h; vazio guarda todas.", "edit": "Editar main", "ask": "Alterar main?", "saved": "main",
            "confirm": "Com um prazo, as imagens mais antigas que nenhuma delivery usa são apagadas e não voltam."},
}
ASKED_AT = "2026-12-20T10:00:00Z"


def opened_at(opened, size, start="registries", **api):
  return kinds.opened_at(opened, size, registry, start, JOINED, **api)


def purged(page, stand):
  """main after a purge asked by hand, which the API notes in its spec."""
  stand.named("registries", "main")["spec"]["purge"]["requestedAt"] = ASKED_AT
  kinds.rooms.read_again(page)


@pytest.mark.parametrize("lang", kinds.LANGS)
@pytest.mark.parametrize("size", SIZES)
def test_a_registry_is_created_at_the_project_of_the_bar(lists_page, size, lang):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, places={SHOP["id"]: True}, project=SHOP, lang=lang)
  sheet, said, words = forms.create(page), SAID[lang], WORDS[lang]
  expect(sheet.locator(".nk-sheet-title")).to_have_text(said["new"].format("registry"))
  expect(sheet.locator(".nk-field-label")).to_have_text([said["name"], said["owner"], words["label"]])
  expect(sheet.locator(".nk-field-help")).to_have_text([said["name-help"], said["owner-help"], words["help"]])
  expect(sheet.locator('[name="owner"]')).to_have_value("project/acme/shop")
  forms.fits(page, expect, sheet)
  sheet.locator('[name="name"]').fill("images")
  sheet.locator('[name="purge-unused"]').fill("168h")
  forms.shot(page, f"create-registry-{lang}-{size[0]}")
  kinds.shows(page, expect, sheet, "nereus registry create images --owner project/acme/shop --purge-unused 168h", "kind: Registry", "unusedAfter: 168h")
  forms.save(sheet)
  expect(sheet).to_have_count(0)
  assert stand.sent == [("registries/images", {"spec": {"owner": SHOP, "purge": {"unusedAfter": "168h"}}, "mustNotExist": True})] and stand.marks == [True]
  expect(page.locator(".nk-outcome-said")).to_contain_text(said["made"].format("images"))
  expect(page).to_have_url(re.compile("#/registry/registries/images$"))


@pytest.mark.parametrize("lang", kinds.LANGS)
@pytest.mark.parametrize("size", SIZES)
def test_another_time_asks_for_the_name_and_keeps_the_rest(lists_page, size, lang):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, "registries/main", lang=lang)
  purged(page, stand)
  before = stand.named("registries", "main")["spec"]
  sheet, words = forms.edit(page), WORDS[lang]
  expect(sheet.locator(".nk-sheet-title")).to_have_text(words["edit"])
  expect(sheet.locator('[name="purge-unused"]')).to_have_value("168h")
  forms.fits(page, expect, sheet)
  sheet.locator('[name="purge-unused"]').fill("24h")
  forms.shot(page, f"edit-registry-{lang}-{size[0]}")
  kinds.shows(page, expect, sheet, "nereus registry apply --from-file main.yaml", "unusedAfter: 24h", "requestedAt:")
  forms.save(sheet)
  asks = page.locator(DIALOG)
  expect(asks.locator(".nk-dialog-title")).to_have_text(words["ask"])
  expect(asks.locator(".nk-dialog-text")).to_have_text([words["confirm"]])
  expect(asks.locator('[data-act="ok"]')).to_be_disabled()
  forms.shot(page, f"confirm-registry-{lang}-{size[0]}")
  assert stand.sent == []
  asks.locator("input").fill("main")
  asks.locator('[data-act="ok"]').click()
  expect(sheet).to_have_count(0)
  assert stand.sent == [("registries/main", {"spec": {**before, "purge": {"unusedAfter": "24h", "requestedAt": ASKED_AT}}, "mustNotExist": False})] and stand.marks == [False]
  expect(page.locator(".nk-outcome-said")).to_contain_text(words["saved"])


@pytest.mark.parametrize("by_hand", [False, True])
def test_an_emptied_time_keeps_every_image_after_a_purge_by_hand_too(lists_page, by_hand):
  """What a purge by hand noted is sent as it was: the API drops it with the time (api/test_screen_forms.py)."""
  opened, expect = lists_page
  page, stand = opened_at(opened, PHONE, "registries/main")
  if by_hand:
    purged(page, stand)
  sheet = forms.edit(page)
  sheet.locator('[name="purge-unused"]').fill("")
  forms.save(sheet)
  page.locator(f"{DIALOG} input").fill("main")
  page.locator(f'{DIALOG} [data-act="ok"]').click()
  expect(sheet).to_have_count(0)
  noted = {"purge": {"requestedAt": ASKED_AT}} if by_hand else {}
  assert stand.sent == [("registries/main", {"spec": {"mandate": "zot", "owner": registry.SHOP, **noted}, "mustNotExist": False})]


REPOSITORY = {
  "en": {"one": "repository", "help": "Where its images stay, for good.", "fixed": "A repository stays in its registry: delete it and create another."},
  "pt-BR": {"one": "repositório", "help": "Onde as imagens dele ficam, para sempre.", "fixed": "Um repositório fica no seu registry: apague e crie outro."},
}


@pytest.mark.parametrize("lang", kinds.LANGS)
@pytest.mark.parametrize("size", SIZES)
def test_a_repository_is_created_in_a_registry_of_the_list_and_never_edited(lists_page, size, lang):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, "repositories", places={SHOP["id"]: True}, project=SHOP, lang=lang, may=("create", "apply", "delete"), mandate=False)
  sheet, said, words = forms.create(page), SAID[lang], REPOSITORY[lang]
  expect(sheet.locator(".nk-sheet-title")).to_have_text(said["new"].format(words["one"]))
  expect(sheet.locator(".nk-field-label")).to_have_text([said["name"], said["owner"], "Registry"])
  expect(sheet.locator(".nk-field-help")).to_have_text([said["name-help"], said["owner-help"], words["help"]])
  expect(sheet.locator('[name="owner"]')).to_have_value("project/acme/shop")
  expect(sheet.locator(".nk-pick-title")).to_have_text(["main", "sandbox", "team-b"])
  forms.fits(page, expect, sheet)
  sheet.locator('[name="name"]').fill("worker")
  forms.save(sheet)
  expect(sheet.locator(".nk-field-error:visible")).to_have_count(1)
  assert stand.sent == []
  sheet.get_by_role("radiogroup", name="Registry").locator('[data-value="main"]').click()
  forms.shot(page, f"create-repository-{lang}-{size[0]}")
  kinds.shows(page, expect, sheet, "nereus registry apply --from-file worker.yaml", "kind: Repository", "name: worker", "registry: main")
  forms.save(sheet)
  expect(sheet).to_have_count(0)
  assert stand.sent == [("repositories/worker", {"spec": {"owner": SHOP, "registry": "main"}, "mustNotExist": True})] and stand.marks == [True]
  expect(page.locator(".nk-outcome-said")).to_contain_text(said["made"].format("worker"))
  expect(page).to_have_url(re.compile("#/registry/repositories/worker$"))
  expect(page.locator(f'{SCREEN_AT} [data-act="delete"]')).to_have_count(1)
  expect(page.locator(f'{SCREEN_AT} [data-act="edit"]')).to_have_count(0)
  expect(page.locator(f"{SCREEN_AT} .nk-card-foot")).to_have_text([words["fixed"]])


def test_a_repository_s_name_that_is_taken_is_said_and_the_sheet_stays(lists_page):
  opened, expect = lists_page
  page, stand = opened_at(opened, PHONE, "repositories", places={SHOP["id"]: True}, project=SHOP, mandate=False)
  stand.held.append(forms.refusal(409, "AlreadyExists", "registry/repositories/hello already exists. To see it, run:"))
  sheet = forms.create(page)
  sheet.locator('[name="name"]').fill("hello")
  sheet.get_by_role("radiogroup", name="Registry").locator('[data-value="main"]').click()
  forms.save(sheet)
  expect(forms.error_of(sheet, "name")).to_have_text("This name is taken: choose another.")
  assert stand.sent == [("repositories/hello", {"spec": {"owner": SHOP, "registry": "main"}, "mustNotExist": True})]


def test_who_may_not_create_a_repository_sees_no_plus(lists_page):
  opened, expect = lists_page
  page, stand = opened_at(opened, PHONE, "repositories", places={}, project=SHOP, may=("delete",), mandate=False)
  expect(page.locator(f"{SCREEN_AT} .nk-pane-row").first).to_be_visible()
  assert {"verb": "create", "reef": "registry", "kinds": "repositories", "owner": SHOP} in stand.asked
  expect(page.locator(".nk-fab:visible")).to_have_count(0)
