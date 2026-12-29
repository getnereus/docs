"""Create, Edit and Delete of the platform's Tokens in the real portal (#3746), from the form and the lines this repository ships
(reefs/authentication/screen.yaml), on a stand-in API that writes a Token by its name alone: what is sent, the command shown, the
Mandate and what the form does not ask for kept, a refusal at its box, and no action for who has no right. No text names a namespace, and
none holds a token's value. The stand-in is the forms' own (test_reef_screen_form_browser.py), which also holds what a form does for any
Reef; the objects are those of test_reef_authentication_screen_browser.py. In English and in Portuguese, at 390 x 844, 412 x 640 and
1440 x 900. NEREUS_SHOTS=<folder> keeps a picture of each step. Skips when there is no browser."""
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
screen = load("reef_authentication_screen_browser", HERE / "test_reef_authentication_screen_browser.py")
deletes, lists_page = screen.deletes, forms.lists_page
PHONE, SHORT, DESKTOP, SIZES = forms.PHONE, forms.SHORT, forms.DESKTOP, forms.SIZES
SCREEN_AT = screen.SCREEN_AT
LANGS = ["en", "pt-BR"]
ALL = ("create", "apply", "delete")
# What GET /v1/screens joins, from the CRD: held by cli/tests/test_reef_screen.py.
FORM = {"repository": {"type": "string", "required": True}, "permission": {"type": "object", "items": "string", "enum": ["read", "write", "admin"], "required": True}}
GITHUB = {"name": "github", "nereid": "github", "default": True}
SAID = {
  "en": {"new": "New token", "edit": "Edit catalog", "created": "release-notes created", "saved": "catalog saved", "locked": "It cannot change.", "labels": ["Name", "Repository", "Permissions"],
         "helps": ["The platform's own token, in lowercase letters, digits and '-'.", "One repository, as account/name.", "One per line, each read, write or admin."],
         "ask": "Delete catalog?", "lines": "Its credential is deleted with it. One already copied works until its hour ends.", "deleted": "catalog deleted"},
  "pt-BR": {"new": "Criar token", "edit": "Editar catalog", "created": "Item criado: release-notes", "saved": "Item salvo: catalog", "locked": "Este campo não muda.", "labels": ["Nome", "Repositório", "Permissões"],
            "helps": ["Um token da própria plataforma, em letras minúsculas, dígitos e '-'.", "Um repositório, como conta/nome.", "Uma por linha, cada uma read, write ou admin."],
            "ask": "Apagar catalog?", "lines": "Sua credencial é apagada com ele. Uma já copiada funciona até o fim da sua hora.", "deleted": "Item apagado: catalog"},
}


class Api(forms.Api):
  """The stand-in of the forms' tests on /v1/authentication/tokens, with its delete. refused: what a delete answers when it is no yes."""

  def __init__(self, page, may, refused=None, **api):
    super().__init__(page, may, **api)
    self.items, self.refused, self.gone = {"tokens": copy.deepcopy(screen.TOKENS)}, refused, []
    page.route(re.compile(r"/v1/authentication/tokens(/[^?]+)?(\?create=true)?$"), self.answer)

  def answer(self, route):
    found = re.search(r"/v1/authentication/tokens(?:/([^/?]+))?(?:\?create=true)?$", route.request.url)
    if not found:
      super().answer(route)
    elif route.request.method == "GET":
      route.fulfill(status=200, json={"items": self.items["tokens"]})
    elif route.request.method == "DELETE":
      self.gone.append(found[1])
      if self.refused is None:
        self.items["tokens"].remove(self.named("tokens", found[1]))
      status, body = self.refused or (200, {"result": "deleted"})
      route.fulfill(status=status, json=body)
    else:
      self.sent.append((found[1], route.request.post_data_json))
      self.marks.append((route.request.url.endswith("?create=true"), route.request.post_data_json.get("mustNotExist")))
      self.put(route, "tokens", found[1])


def opened_at(opened, size, name="", lang="en", may=ALL, mandates=(GITHUB,), **api):
  entry = copy.deepcopy(screen.ENTRY)
  entry["kinds"]["tokens"].update(apiVersion="authentication.getnereus.dev/v1alpha1", mandate=True, mandates=list(mandates), form=FORM)
  page = opened(size, "light", api=forms.reefs.api(more=(entry,)))
  page.locator('#tabs [data-tab="authentication"]').wait_for(state="attached")
  stand = Api(page, may, **api)
  page.evaluate("(hash) => { location.hash = hash; }", f"#/authentication/tokens/{name}" if name else "#/authentication/tokens")
  page.locator(f"{SCREEN_AT} .nk-split:not([data-loading])").wait_for()
  page.locator(f'{SCREEN_AT}[data-can-delete="known"]').wait_for()
  if lang != "en":
    page.evaluate("(lang) => { for (const each of document.querySelectorAll('nereus-reef-screen')) each.lang = lang; }", lang)
  return page, stand


def no_namespace(expect, piece):
  expect(piece).not_to_contain_text(re.compile(rf"namespace|{screen.SYSTEM}", re.IGNORECASE), use_inner_text=True)


def fill(sheet, **boxes):
  for name, value in boxes.items():
    sheet.locator(f'[name="{name}"]').fill(value)


def command(page, sheet, expect, line):
  """The command of the form, which goes on in the next line after a backslash. The CLI's parser takes it: cli/tests/test_reef_screen.py."""
  sheet.locator('[data-act="cli"]').click()
  shown = page.locator(".nk-cli pre")
  expect(shown).to_have_text(re.compile(r"^\s*\$ " + r"[\s\\]+".join(re.escape(word) for word in line.split(" ")) + r"\s*$"))
  page.keyboard.press("Escape")


@pytest.mark.parametrize("lang", LANGS)
@pytest.mark.parametrize("size", SIZES)
def test_a_token_is_created_by_its_name_and_opens(lists_page, size, lang):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, lang=lang)
  words = SAID[lang]
  sheet = forms.create(page)
  expect(sheet.locator(".nk-sheet-title")).to_have_text(words["new"])
  expect(sheet.locator(".nk-field-label")).to_have_text(words["labels"])
  expect(sheet.locator(".nk-field-help")).to_have_text(words["helps"])
  expect(sheet.locator('[name="repository"]')).to_have_attribute("placeholder", "example/app")
  expect(sheet.locator('[name="permission"]')).to_have_attribute("placeholder", "contents=read")
  no_namespace(expect, sheet)
  forms.fits(page, expect, sheet)
  fill(sheet, name="release-notes", repository="example/app", permission="contents=read\npackages=write")
  sheet.locator('[name="name"]').scroll_into_view_if_needed()
  forms.shot(page, f"token-create-{lang}-{size[0]}")
  command(page, sheet, expect, "nereus authentication token create release-notes --repository example/app --permission contents=read --permission packages=write")
  sheet.locator('[data-act="yaml"]').click()
  expect(page.locator(".nk-cli pre")).to_contain_text("name: release-notes")
  no_namespace(expect, page.locator(".nk-cli pre"))
  page.keyboard.press("Escape")
  forms.save(sheet)
  expect(sheet).to_have_count(0)
  assert stand.sent == [("release-notes", {"spec": {"repository": "example/app", "permissions": {"contents": "read", "packages": "write"}}, "mustNotExist": True})]
  assert stand.marks == [(True, True)]
  # On the instance, wherever the bar is: a Token has no owner.
  assert {"verb": "create", "reef": "authentication", "kinds": "tokens"} in stand.asked
  expect(page.locator(".nk-outcome-said")).to_contain_text(words["created"])
  expect(page).to_have_url(re.compile("#/authentication/tokens/release-notes$"))


@pytest.mark.parametrize("lang", LANGS)
@pytest.mark.parametrize("size", SIZES)
def test_an_edit_changes_what_it_reaches_and_keeps_the_rest(lists_page, size, lang):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, "catalog", lang)
  words = SAID[lang]
  stand.named("tokens", "catalog")["spec"].update(mandate="github", later={"kept": [1, 2]})
  screen.read_again(page)
  sheet = forms.edit(page)
  expect(sheet.locator(".nk-sheet-title")).to_have_text(words["edit"])
  expect(sheet.locator(".nk-field-help")).to_have_text([words["locked"], *words["helps"][1:]])
  expect(sheet.locator('[name="name"]')).to_have_attribute("readonly", "")
  expect(sheet.locator('[name="permission"]')).to_have_value("contents=read")
  no_namespace(expect, sheet)
  forms.fits(page, expect, sheet)
  fill(sheet, repository="example/docs", permission="metadata=read")
  forms.shot(page, f"token-edit-{lang}-{size[0]}")
  command(page, sheet, expect, "nereus authentication token apply --from-file catalog.yaml")
  forms.save(sheet)
  expect(sheet).to_have_count(0)
  assert stand.sent == [("catalog", {"spec": {"repository": "example/docs", "permissions": {"metadata": "read"}, "mandate": "github", "later": {"kept": [1, 2]}}, "mustNotExist": False})]
  assert stand.marks == [(False, False)]
  expect(page.locator(".nk-outcome-said")).to_contain_text(words["saved"])


@pytest.mark.parametrize("lang", LANGS)
@pytest.mark.parametrize("size", SIZES)
def test_a_delete_says_what_goes_and_what_still_works(lists_page, size, lang):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, "catalog", lang)
  deletes.press(page)
  box = deletes.dialog_in(page, expect)
  expect(box.locator("h2")).to_have_text(SAID[lang]["ask"])
  expect(box.locator(".project-delete-text")).to_have_text(SAID[lang]["lines"])
  no_namespace(expect, box)
  deletes.fits(page, expect, box)
  forms.shot(page, f"token-delete-{lang}-{size[0]}")
  assert stand.gone == []
  deletes.confirm(page, "catalog")
  deletes.told(page, expect, SAID[lang]["deleted"])
  assert stand.gone == ["catalog"]
  expect(deletes.rows(page)).to_have_text([each for each in screen.NAMES if each != "catalog"])


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("held, field, words", [
  (forms.refusal(400, "Invalid", "--repository takes one repository as <account>/<name>, not 'app'"), "repository", "Repository takes one repository as <account>/<name>, not 'app'"),
  (forms.refusal(400, "Invalid", "--permission takes name=level, the level read, write or admin, not 'contents=owner'"), "permission", "Permissions takes name=level, the level read, write or admin, not 'contents=owner'"),
  (forms.refusal(409, "AlreadyExists", "authentication/tokens/release-notes already exists in namespace nereus-system: see 'nereus authentication token get release-notes'"), "name", "This name is taken: choose another."),
  # No box is at fault alone: over the form.
  (forms.refusal(422, "NoDefaultMandate", "reef authentication has no default Mandate. To name one or make one, run:\n  nereus mandate create"), None, "reef authentication has no default Mandate"),
])
def test_a_refusal_is_said_where_it_belongs_and_keeps_what_was_typed(lists_page, size, held, field, words):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, held=[held])
  sheet = forms.create(page)
  asked = {"name": "release-notes", "repository": "app", "permission": "contents=owner"}
  fill(sheet, **asked)
  forms.save(sheet)
  if field:
    expect(forms.error_of(sheet, field)).to_contain_text(words)
    expect(forms.error_of(sheet, field)).to_be_in_viewport()
  else:
    forms.told(expect, sheet, words)
  no_namespace(expect, sheet)
  for name, value in asked.items():
    expect(sheet.locator(f'[name="{name}"]')).to_have_value(value)
  if field:
    forms.shot(page, f"token-refused-{field}-{size[0]}")
  assert len(stand.sent) == 1


def test_a_permission_with_no_level_is_never_sent(lists_page):
  opened, expect = lists_page
  page, stand = opened_at(opened, PHONE)
  sheet = forms.create(page)
  fill(sheet, name="release-notes", repository="example/app")
  forms.save(sheet)
  expect(forms.error_of(sheet, "permission")).to_have_text("Permissions is required.")
  fill(sheet, permission="contents")
  forms.save(sheet)
  expect(forms.error_of(sheet, "permission")).not_to_have_text("Permissions is required.")
  expect(forms.error_of(sheet, "permission")).to_be_visible()
  assert stand.sent == []


def test_a_mandate_that_is_no_default_goes_with_a_new_token(lists_page):
  """The default Mandate of the Reef may be the sign-in's, which mints no Token."""
  opened, expect = lists_page
  page, stand = opened_at(opened, PHONE, mandates=[{**GITHUB, "default": False}])
  sheet = forms.create(page)
  fill(sheet, name="release-notes", repository="example/app", permission="contents=read")
  command(page, sheet, expect, "nereus authentication token create release-notes --repository example/app --permission contents=read --mandate github")
  forms.save(sheet)
  expect(sheet).to_have_count(0)
  assert stand.sent[0][1]["spec"] == {"repository": "example/app", "permissions": {"contents": "read"}, "mandate": "github"}


@pytest.mark.parametrize("size", SIZES)
def test_a_delete_that_is_refused_says_why_and_the_token_stays(lists_page, size):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, "catalog", refused=(403, forms.reefs.FORBIDDEN))
  deletes.press(page)
  deletes.confirm(page, "catalog")
  deletes.red(page, expect, "catalog was not deleted", "You may not delete catalog: ask an administrator.")
  assert stand.gone == ["catalog"] and stand.named("tokens", "catalog")


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("may", [(), ("create",), ("apply",), ("delete",), (503, {})])
def test_each_right_draws_its_own_and_who_has_none_sees_no_action(lists_page, size, may):
  opened, expect = lists_page
  page, _ = opened_at(opened, size, may=may)
  expect(page.locator(".nk-fab:visible")).to_have_count(int("create" in may))
  page.evaluate("() => { location.hash = '#/authentication/tokens/catalog'; }")
  expect(page.locator(f"{SCREEN_AT} .nk-item-title")).to_contain_text("catalog")
  for verb, act in (("apply", "edit"), ("delete", "delete")):
    expect(page.locator(f'{SCREEN_AT} [data-act="{act}"]')).to_have_count(int(verb in may))
