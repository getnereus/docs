"""A Vault made from the + in the real portal (#3724, #3743), by the form this repository ships (interfaces/secrets/screen.yaml), in
both languages: its name alone is asked, and nothing edits it; a Secret has no form, since its values are written by the CLI, which
encrypts them. What a form does for any Reef is held by test_reef_screen_form_browser.py. At 390 x 844, 412 x 640 and 1440 x 900.
NEREUS_SHOTS=<folder> keeps a picture of each form. Skips when there is no browser."""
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
secrets = load("reef_secrets_screen_browser", HERE / "test_reef_secrets_screen_browser.py")
# The screen's test names its objects by kind, and this one's stand-in by plural.
secrets.ITEMS = {"vaults": secrets.VAULTS, "secrets": secrets.SECRETS}
forms, SAID, SCREEN_AT = kinds.forms, kinds.SAID, kinds.SCREEN_AT
lists_page = forms.lists_page
PHONE, SIZES = forms.PHONE, forms.SIZES
# What GET /v1/screens says of the form, from the CRD: held by cli/tests/test_reef_screen.py.
JOINED = {"vaults": {}}
FIXED = {"en": "Where a vault delivers is set with the CLI.", "pt-BR": "Onde um vault entrega é definido com a CLI."}


def opened_at(opened, size, start="vaults", **api):
  return kinds.opened_at(opened, size, secrets, start, JOINED, **api)


@pytest.mark.parametrize("lang", kinds.LANGS)
@pytest.mark.parametrize("size", SIZES)
def test_a_vault_is_created_by_its_name_and_never_edited(lists_page, size, lang):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, lang=lang, may=("create", "apply", "delete"))
  sheet, said = forms.create(page), SAID[lang]
  expect(sheet.locator(".nk-sheet-title")).to_have_text(said["new"].format("vault"))
  expect(sheet.locator(".nk-field-label")).to_have_text([said["name"]])
  expect(sheet.locator(".nk-field-help")).to_have_text([said["name-help"]])
  expect(sheet).not_to_contain_text(re.compile(rf"namespace|{secrets.SYSTEM}", re.IGNORECASE), use_inner_text=True)
  forms.fits(page, expect, sheet)
  sheet.locator('[name="name"]').fill("team-b")
  forms.shot(page, f"create-vault-{lang}-{size[0]}")
  kinds.shows(page, expect, sheet, "nereus secrets vault create team-b", "kind: Vault", "name: team-b")
  forms.save(sheet)
  expect(sheet).to_have_count(0)
  assert stand.sent == [("vaults/team-b", {"spec": {}, "mustNotExist": True})] and stand.marks == [True]
  expect(page.locator(".nk-outcome-said")).to_contain_text(said["made"].format("team-b"))
  expect(page).to_have_url(re.compile("#/secrets/vaults/team-b$"))
  expect(page.locator(f'{SCREEN_AT} [data-act="edit"]')).to_have_count(0)
  expect(page.locator(f"{SCREEN_AT} .nk-card-foot")).to_have_text([FIXED[lang]])


def test_a_name_that_is_taken_is_said_and_the_sheet_stays(lists_page):
  opened, expect = lists_page
  page, stand = opened_at(opened, PHONE)
  stand.held.append(forms.refusal(409, "AlreadyExists", "secrets/vaults/default already exists. To change it, write it as a file, then apply the file:"))
  sheet = forms.create(page)
  sheet.locator('[name="name"]').fill("default")
  forms.save(sheet)
  expect(forms.error_of(sheet, "name")).to_have_text("This name is taken: choose another.")
  assert stand.sent == [("vaults/default", {"spec": {}, "mustNotExist": True})]


def test_who_may_not_create_sees_no_plus_and_a_secret_never_has_one(lists_page):
  opened, expect = lists_page
  page, stand = opened_at(opened, PHONE, may=("delete",))
  assert {"verb": "create", "reef": "secrets", "kinds": "vaults"} in stand.asked
  expect(page.locator(".nk-fab:visible")).to_have_count(0)


def test_a_secret_has_no_plus_and_no_edit(lists_page):
  opened, expect = lists_page
  page, _ = opened_at(opened, PHONE, "vaults", may=("create", "apply", "delete"))
  expect(page.locator(".nk-fab:visible")).to_have_count(1)
  page.evaluate("() => { location.hash = '#/secrets/secrets/default.google-oauth'; }")
  expect(page.locator(f"{SCREEN_AT} .nk-item-title")).to_contain_text("google-oauth")
  expect(page.locator(f'{SCREEN_AT} [data-act="delete"]')).to_have_count(1)
  expect(page.locator(".nk-fab:visible")).to_have_count(0)
  expect(page.locator(f'{SCREEN_AT} [data-act="edit"]')).to_have_count(0)
