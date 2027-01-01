"""A Vault made from the + in the real portal (#3724, #3743), by the form this repository ships (interfaces/secrets/screen.yaml), in
both languages, and changed by its Edit: its name and the Environments it allows, ticked from the ones the person sees, and what it allows
beside them is said and stays; a refusal is said as the API says it; a Secret has no form, since its values are written by the CLI, which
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
# What GET /v1/screens says of the form, from the CRD and the API's view of it: held by cli/tests/test_reef_screen.py.
JOINED = {"vaults": {"allow-environment": {"type": "array", "items": "string", "required": False}}}
ENVIRONMENTS = [{"metadata": {"name": name, "uid": f"uid-{name}"}, "spec": {}, "status": {"phase": "Ready"}} for name in ("dev", "production", "staging")]
LABEL = {"en": "Environments it allows", "pt-BR": "Ambientes que ele permite"}
HELP = {"en": "Its secrets reach Workloads there only.", "pt-BR": "Seus segredos só chegam a Workloads ali."}
KEEPS = {"en": "It also allows others not shown: that stays.", "pt-BR": "Ele também permite outros não mostrados: isso continua."}


def opened_at(opened, size, start="vaults", **api):
  return kinds.opened_at(opened, size, secrets, start, JOINED, lists={"/v1/environment/environments": ENVIRONMENTS, "/v1/secrets/bindings?environment=*": []}, **api)


def ticks(sheet):
  """The Environments to tick, and those ticked."""
  boxes = sheet.get_by_role("checkbox")
  boxes.first.wait_for()
  return boxes.locator(".nk-pick-title").all_inner_texts(), sheet.locator('[role="checkbox"][aria-checked="true"] .nk-pick-title').all_inner_texts()


def tick(sheet, name):
  sheet.get_by_role("checkbox", name=name, exact=False).click()


@pytest.mark.parametrize("lang", kinds.LANGS)
@pytest.mark.parametrize("size", SIZES)
def test_a_vault_is_created_with_the_environments_it_allows(lists_page, size, lang):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, lang=lang, may=("create", "apply", "delete"))
  sheet, said = forms.create(page), SAID[lang]
  expect(sheet.locator(".nk-sheet-title")).to_have_text(said["new"].format("vault"))
  assert ticks(sheet) == (["dev", "production", "staging"], [])
  expect(sheet.locator(".nk-field-label")).to_have_text([said["name"], LABEL[lang]])
  expect(sheet.locator(".nk-field-help")).to_have_text([said["name-help"], HELP[lang]])
  expect(sheet.get_by_role("group", name=LABEL[lang])).to_have_count(1)
  expect(sheet).not_to_contain_text(re.compile(rf"namespace|{secrets.SYSTEM}", re.IGNORECASE), use_inner_text=True)
  sheet.locator('[name="name"]').fill("team-b")
  for name in ("staging", "production", "dev", "production"):
    tick(sheet, name)
  assert ticks(sheet)[1] == ["dev", "staging"]
  forms.fits(page, expect, sheet)
  forms.shot(page, f"create-vault-{lang}-{size[0]}")
  kinds.shows(page, expect, sheet, "nereus secrets vault create team-b --allow-environment dev --allow-environment staging", "kind: Vault", "name: team-b", "allowedEnvironments:")
  forms.save(sheet)
  expect(sheet).to_have_count(0)
  assert stand.sent == [("vaults/team-b", {"spec": {"allowedEnvironments": ["dev", "staging"]}, "mustNotExist": True})] and stand.marks == [True]
  expect(page.locator(".nk-outcome-said")).to_contain_text(said["made"].format("team-b"))
  expect(page).to_have_url(re.compile("#/secrets/vaults/team-b$"))
  expect(page.locator(f"{SCREEN_AT} .nk-facts dd").first).to_have_text("dev, staging")


@pytest.mark.parametrize("lang", kinds.LANGS)
@pytest.mark.parametrize("size", SIZES)
def test_a_vault_s_environments_are_changed_and_what_is_not_shown_is_said_to_stay(lists_page, size, lang):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, "vaults/team-a", lang=lang, may=("create", "apply", "delete"))
  sheet, said = forms.edit(page), SAID[lang]
  expect(sheet.locator(".nk-sheet-title")).to_have_text(said["edit"].format("team-a"))
  assert ticks(sheet) == (["dev", "production", "staging"], ["dev", "staging"])
  expect(sheet.locator(".nk-field", has_text=LABEL[lang]).locator(".nk-field-help")).to_have_text(f"{HELP[lang]} {KEEPS[lang]}")
  tick(sheet, "staging")
  tick(sheet, "production")
  forms.fits(page, expect, sheet)
  forms.shot(page, f"edit-vault-{lang}-{size[0]}")
  kinds.shows(page, expect, sheet, "nereus secrets vault apply --from-file team-a.yaml", "kind: Vault", "allowedEnvironments:")
  forms.save(sheet)
  expect(sheet).to_have_count(0)
  assert stand.sent == [("vaults/team-a", {"spec": {"allowedEnvironments": ["dev", "production"]}, "mustNotExist": False, "readEnvironments": ["dev", "staging"]})] and stand.marks == [False]
  expect(page.locator(f"{SCREEN_AT} .nk-facts dd").nth(1)).to_have_text(re.compile("^dev, production, "))


@pytest.mark.parametrize("size", SIZES)
def test_the_last_one_unticked_is_refused_as_the_api_says_beside_the_boxes(lists_page, size):
  """api/test_vaults_by_environment.py holds the sentence: one with none would allow the place Nereus runs in."""
  opened, expect = lists_page
  page, stand = opened_at(opened, size, "vaults/payments", may=("create", "apply", "delete"))
  said = "name one at least: with none, secrets/vaults/payments would allow the place Nereus itself runs in. Nothing was changed."
  stand.held.append(forms.refusal(422, "Refused", f"--allow-environment: {said}"))
  sheet = forms.edit(page)
  assert ticks(sheet)[1] == ["dev"]
  tick(sheet, "dev")
  forms.save(sheet)
  expect(sheet.locator(".nk-field", has_text=LABEL["en"]).locator(".nk-field-error")).to_have_text("N" + said[1:].removesuffix(" Nothing was changed."))
  assert stand.sent == [("vaults/payments", {"spec": {"allowedEnvironments": []}, "mustNotExist": False, "readEnvironments": ["dev"]})]
  forms.shot(page, f"refused-vault-{size[0]}")
  tick(sheet, "staging")
  expect(sheet.locator(".nk-field", has_text=LABEL["en"]).locator(".nk-field-error")).to_be_hidden()
  forms.save(sheet)
  expect(sheet).to_have_count(0)
  assert stand.sent[1:] == [("vaults/payments", {"spec": {"allowedEnvironments": ["staging"]}, "mustNotExist": False, "readEnvironments": ["dev"]})]


@pytest.mark.parametrize("size", SIZES)
def test_what_somebody_took_away_meanwhile_does_not_come_back_with_a_save(lists_page, size):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, "vaults/team-a", may=("create", "apply"))
  sheet = forms.edit(page)
  assert ticks(sheet)[1] == ["dev", "staging"]
  tick(sheet, "production")
  stand.named("vaults", "team-a")["spec"] = {"allowedEnvironments": ["dev"]}
  forms.save(sheet)
  expect(sheet.locator('[role="alert"]')).to_have_text("It changed meanwhile: check it and save again.")
  assert stand.sent == [] and ticks(sheet)[1] == ["dev", "production"]
  # And between the form's last read and its write, the API tells it: the list it was made from goes with it.
  stand.held.append(forms.refusal(409, "Conflict", "secrets/vaults/team-a changed since it was read: nothing was changed. Read it again."))
  forms.save(sheet)
  expect(sheet.locator('.nk-outcome[data-kind="failed"]')).to_contain_text("changed since it was read")
  assert stand.sent == [("vaults/team-a", {"spec": {"allowedEnvironments": ["dev", "production"]}, "mustNotExist": False, "readEnvironments": ["dev"]})]


def test_an_environment_that_is_gone_is_said_and_what_was_ticked_stays(lists_page):
  opened, expect = lists_page
  page, stand = opened_at(opened, PHONE, may=("create", "apply"))
  stand.held.append(forms.refusal(404, "NotFound", "environment dev does not exist: see 'nereus environment list'"))
  sheet = forms.create(page)
  sheet.locator('[name="name"]').fill("team-b")
  tick(sheet, "dev")
  forms.save(sheet)
  expect(sheet.locator('.nk-outcome[data-kind="failed"]')).to_contain_text("dev does not exist")
  expect(page.locator(f'{SCREEN_AT} .nk-pane-row', has_text="team-b")).to_have_count(0)


def test_the_environments_that_cannot_be_read_are_said_and_the_ones_it_has_stay(lists_page):
  opened, expect = lists_page
  page, _ = opened_at(opened, PHONE, "vaults/team-a", may=("create", "apply"))
  page.route("**/v1/environment/environments", lambda route: route.fulfill(status=403, json={"error": {"code": "Forbidden", "message": "no"}}))
  sheet = forms.edit(page)
  assert ticks(sheet) == (["dev", "staging"], ["dev", "staging"])
  expect(sheet).to_contain_text("You may not see this list: ask an administrator.")


def test_a_name_that_is_taken_is_said_and_the_sheet_stays(lists_page):
  opened, expect = lists_page
  page, stand = opened_at(opened, PHONE)
  stand.held.append(forms.refusal(409, "AlreadyExists", "secrets/vaults/default already exists. To change it, write it as a file, then apply the file:"))
  sheet = forms.create(page)
  sheet.locator('[name="name"]').fill("default")
  forms.save(sheet)
  expect(forms.error_of(sheet, "name")).to_have_text("This name is taken: choose another.")
  assert stand.sent == [("vaults/default", {"spec": {}, "mustNotExist": True})]


@pytest.mark.parametrize("size", SIZES)
def test_who_may_not_create_nor_change_sees_neither(lists_page, size):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, "vaults/team-a", may=("delete",))
  assert {"verb": "create", "reef": "secrets", "kinds": "vaults"} in stand.asked and {"verb": "apply", "reef": "secrets", "kinds": "vaults"} in stand.asked
  expect(page.locator(f'{SCREEN_AT} [data-act="delete"]')).to_have_count(1)
  expect(page.locator(f'{SCREEN_AT} [data-act="edit"]')).to_have_count(0)
  expect(page.locator(".nk-fab:visible")).to_have_count(0)


def test_a_secret_has_no_form_and_no_edit(lists_page):
  """Its plus opens the command (test_reef_secrets_command_browser.py), with nothing to fill in."""
  opened, expect = lists_page
  page, _ = opened_at(opened, PHONE, "vaults", may=("create", "apply", "delete"))
  expect(page.locator(".nk-fab:visible")).to_have_count(1)
  page.evaluate("() => { location.hash = '#/secrets/secrets/default.google-oauth'; }")
  expect(page.locator(f"{SCREEN_AT} .nk-item-title")).to_contain_text("google-oauth")
  expect(page.locator(f'{SCREEN_AT} [data-act="delete"]')).to_have_count(1)
  expect(page.locator(f'{SCREEN_AT} [data-act="edit"]')).to_have_count(0)
  page.locator(".nk-fab:visible").click()
  expect(page.locator("dialog.nk-form-dialog .nk-command")).to_be_visible()
  expect(page.locator("dialog :is(input, textarea, select)")).to_have_count(0)
