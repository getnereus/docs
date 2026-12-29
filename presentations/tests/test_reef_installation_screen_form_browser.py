"""Edit of the Installation's alias and public address in the real portal (#4075), from the form this repository ships
(reefs/installation/screen.yaml), on a stand-in API that takes the changed fields alone, as PUT /v1/installation/installations/{name}
does: what is sent, the command shown, the name asked for another or a cleared address and never for the alias alone, a refusal with its
reason before the name is asked, and no Edit for who has no right. The stand-in is the forms' own (test_reef_screen_form_browser.py), which
also holds what a form does for any Reef. In English and in Portuguese, at 390 x 844, 412 x 640 and 1440 x 900. NEREUS_SHOTS=<folder> keeps a
picture of each step. Skips when there is no browser."""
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
screen = load("reef_installation_screen_browser", HERE / "test_reef_installation_screen_browser.py")
lists_page = forms.lists_page
PHONE, DESKTOP, SIZES = forms.PHONE, forms.DESKTOP, forms.SIZES
SCREEN_AT, DIALOG = screen.SCREEN_AT, ".nk-dialog"
OLD, NEW = "https://nereus.example.com", "https://platform.example.com"
KEPT = {"naming": {"overrides": {"issuer": {"storage": "exampleissuers01"}}}, "mcp": {"tools": {"enabled": ["teams_*"]}}}
SAID = {
  "en": {"title": "Edit nereus-local", "labels": ["Name", "Alias", "People log in at"], "saved": "nereus-local saved", "ask": "Change nereus-local?", "type": "Type nereus-local to confirm",
         "helps": ["It cannot change.", "The name people see for this platform.", "Empty clears it; the DNS and the entrance do not change here."],
         "another": ["The login line shows platform.example.com from now on.", "A machine that signs in at nereus.example.com may be refused."],
         "cleared": ["The portal shows no login line until the next release.", "A machine that signs in at nereus.example.com may be refused."],
         "note": "The CLI changes the names given and the MCP tools."},
  "pt-BR": {"title": "Editar nereus-local", "labels": ["Nome", "Alias", "As pessoas fazem login em"], "saved": "Item salvo: nereus-local", "ask": "Alterar nereus-local?", "type": "Digite nereus-local para confirmar",
            "helps": ["Este campo não muda.", "O nome que as pessoas veem para esta plataforma.", "Vazio, apaga o endereço; o DNS e a entrada não mudam aqui."],
            "another": ["A linha de login mostra platform.example.com a partir de agora.", "Uma máquina que entra por nereus.example.com pode ser recusada."],
            "cleared": ["O portal fica sem linha de login até o próximo release.", "Uma máquina que entra por nereus.example.com pode ser recusada."],
            "note": "A CLI altera os nomes dados e as ferramentas MCP."},
}
# The API's own line (nereus.installation.checked_public_url).
REASON = "'https://nereus.example.com/portal' is not a public URL: an origin, with no user, path, query or fragment, like https://nereus.example.com"


class Api(forms.Api):
  """The stand-in on /v1/installation/installations: a PUT changes the fields its spec names and says the spec alone, and a dry run writes
  nothing. dry holds what each dry run was asked, and wrong what one answers when it is no yes."""

  def __init__(self, page, may, public=OLD, wrong=None, **api):
    super().__init__(page, may, **api)
    item = copy.deepcopy(screen.INSTALLATION)
    item["spec"].update(KEPT, **({"publicUrl": public, "url": public} if public else {}))
    self.items, self.dry, self.wrong = {"installations": [item]}, [], wrong
    page.route(re.compile(r"/v1/installation/installations(/[^?]+)?(\?dryRun=true)?$"), self.answer)

  @property
  def spec(self):
    return self.items["installations"][0]["spec"]

  def changed(self, asked):
    spec = {**self.spec, **asked}
    if "publicUrl" in asked:
      # As the API writes an origin: with no slash after it, and the url follows it.
      public = spec.pop("publicUrl").rstrip("/")
      spec.pop("url", None)
      spec.update({"publicUrl": public, "url": public} if public else {})
    return spec

  def answer(self, route):
    if "/v1/installation/installations" not in route.request.url:
      super().answer(route)
      return
    if route.request.method == "GET":
      route.fulfill(status=200, json={"items": self.items["installations"]})
      return
    body, dry = route.request.post_data_json, route.request.url.endswith("?dryRun=true")
    (self.dry if dry else self.sent).append(body)
    held = self.wrong if dry else self.held.pop(0) if self.held else None
    if isinstance(held, tuple):
      route.fulfill(status=held[0], json=held[1])
      return
    spec = self.changed(body["spec"])
    if not dry:
      self.items["installations"][0] = {**self.items["installations"][0], "spec": spec}
    if held == "taken":
      route.abort()
      return
    route.fulfill(status=200, json={"result": "dryRun" if dry else "configured", "object": {"apiVersion": "installation.getnereus.dev/v1alpha1", "kind": "Installation",
                                                                                          "metadata": {"name": "nereus-local", "namespace": "nereus-system"}, "spec": spec}})


def opened_at(opened, size, lang="en", may=("apply",), **api):
  page = opened(size, "light", api={**forms.reefs.api(more=(screen.ENTRY,)), screen.ROUTE: (200, {"items": [screen.READY]})})
  page.locator('#tabs [data-tab="installation"]').wait_for(state="attached")
  stand = Api(page, may, **api)
  page.evaluate("() => { location.hash = '#/installation/installations/nereus-local'; }")
  page.locator(f"{SCREEN_AT} .nk-item-title", has_text="nereus-local").wait_for()
  page.locator(f'{SCREEN_AT}[data-can-delete="known"]').wait_for()
  if lang != "en":
    screen.in_portuguese(page)
  return page, stand


def about(page, label):
  return page.locator(f"{SCREEN_AT} .nk-about dt", has_text=re.compile(f"^{label}$")).locator("xpath=following-sibling::dd[1]")


def confirmed(page, expect, lines, words, name="nereus-local"):
  """The dialog with its lines; the name typed, its button wakes."""
  dialog = page.locator(DIALOG)
  expect(dialog.locator(".nk-dialog-title")).to_have_text(words["ask"])
  expect(dialog.locator(".nk-dialog-text")).to_have_text(lines)
  expect(dialog.locator(".nk-field-label")).to_have_text(words["type"])
  ok = dialog.locator('[data-act="ok"]')
  expect(ok).to_be_disabled()
  expect(ok).to_be_in_viewport(ratio=1)
  dialog.locator('[data-act="name"]').fill(name)
  return dialog, ok


@pytest.mark.parametrize("lang", ["en", "pt-BR"])
@pytest.mark.parametrize("size", SIZES)
def test_both_fields_are_edited_and_another_address_asks_for_the_name(lists_page, size, lang):
  opened, expect = lists_page
  words = SAID[lang]
  page, stand = opened_at(opened, size, lang)
  expect(page.locator(f"{SCREEN_AT} .nk-card-foot").last).to_have_text(words["note"])
  sheet = forms.edit(page)
  expect(sheet.locator(".nk-sheet-title")).to_have_text(words["title"])
  expect(sheet.locator(".nk-field-label")).to_have_text(words["labels"])
  expect(sheet.locator(".nk-field-help")).to_have_text(words["helps"])
  expect(sheet.locator('[name="alias"]')).to_have_value("Acme platform")
  expect(sheet.locator('[name="public-url"]')).to_have_value(OLD)
  expect(sheet.locator('[name="public-url"]')).to_have_attribute("placeholder", OLD)
  forms.fits(page, expect, sheet)
  forms.shot(page, f"installation-edit-{lang}-{size[0]}")
  sheet.locator('[name="alias"]').fill("Example Platform")
  sheet.locator('[name="public-url"]').fill(f"{NEW}/")
  forms.save(sheet)
  dialog, ok = confirmed(page, expect, words["another"], words)
  forms.shot(page, f"installation-confirm-{lang}-{size[0]}")
  assert stand.sent == []
  ok.click()
  expect(sheet).to_have_count(0)
  # The changed fields alone, with no mark of a create: naming, the id and the tools are not the form's to send. The address goes as
  # the dry run gave it.
  assert stand.dry == [{"spec": {"alias": "Example Platform", "publicUrl": f"{NEW}/"}}]
  assert stand.sent == [{"spec": {"alias": "Example Platform", "publicUrl": NEW}}]
  assert {key: stand.spec[key] for key in KEPT} == KEPT and stand.spec["audited"] is True
  expect(page.locator(".nk-outcome-said")).to_contain_text(words["saved"])
  expect(page.locator(f"{SCREEN_AT} .nk-facts dd").first).to_have_text("Example Platform")
  expect(about(page, words["labels"][2])).to_have_text(NEW)
  assert {"verb": "apply", "reef": "installation", "kinds": "installations"} in stand.asked


@pytest.mark.parametrize("size", [PHONE, DESKTOP])
def test_the_alias_alone_is_saved_with_no_question(lists_page, size):
  opened, expect = lists_page
  page, stand = opened_at(opened, size)
  sheet = forms.edit(page)
  sheet.locator('[name="alias"]').fill("Example Platform")
  forms.save(sheet)
  expect(sheet).to_have_count(0)
  expect(page.locator(DIALOG)).to_have_count(0)
  assert (stand.dry, stand.sent) == ([], [{"spec": {"alias": "Example Platform"}}])
  expect(page.locator(f"{SCREEN_AT} .nk-facts dd").first).to_have_text("Example Platform")
  expect(about(page, "Created")).to_contain_text("Nov 2, 2026")


@pytest.mark.parametrize("lang", ["en", "pt-BR"])
@pytest.mark.parametrize("size", [PHONE, DESKTOP])
def test_a_cleared_address_says_what_shows_until_the_next_release(lists_page, size, lang):
  opened, expect = lists_page
  words = SAID[lang]
  page, stand = opened_at(opened, size, lang)
  sheet = forms.edit(page)
  sheet.locator('[name="public-url"]').fill("")
  forms.save(sheet)
  dialog, ok = confirmed(page, expect, words["cleared"], words)
  forms.shot(page, f"installation-clear-{lang}-{size[0]}")
  ok.click()
  expect(sheet).to_have_count(0)
  assert stand.sent == [{"spec": {"publicUrl": ""}}]
  assert not {"publicUrl", "url"} & set(stand.spec)
  expect(about(page, words["labels"][2])).to_have_text("None" if lang == "en" else "Nenhum")


def test_a_first_address_names_no_machine(lists_page):
  """With none before, nobody signs in at one."""
  opened, expect = lists_page
  page, _ = opened_at(opened, PHONE, public="")
  expect(about(page, "People log in at")).to_have_text("None")
  sheet = forms.edit(page)
  sheet.locator('[name="public-url"]').fill(NEW)
  forms.save(sheet)
  confirmed(page, expect, SAID["en"]["another"][:1], SAID["en"])


@pytest.mark.parametrize("size", [PHONE, DESKTOP])
def test_a_confirmation_left_or_with_another_name_writes_nothing(lists_page, size):
  opened, expect = lists_page
  page, stand = opened_at(opened, size)
  sheet = forms.edit(page)
  sheet.locator('[name="public-url"]').fill(NEW)
  forms.save(sheet)
  dialog, ok = confirmed(page, expect, SAID["en"]["another"], SAID["en"], name="nereus")
  expect(ok).to_be_disabled()
  dialog.locator('[data-act="cancel"]').click()
  expect(dialog).to_have_count(0)
  expect(sheet.locator('[name="public-url"]')).to_have_value(NEW)
  expect(sheet.locator('[name="public-url"]')).to_be_focused()
  assert stand.sent == []


@pytest.mark.parametrize("size", [PHONE, DESKTOP])
def test_an_address_the_api_refuses_shows_its_reason_before_the_name_is_asked(lists_page, size):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, wrong=forms.refusal(400, "Invalid", REASON))
  sheet = forms.edit(page)
  sheet.locator('[name="public-url"]').fill(f"{OLD}/portal")
  forms.save(sheet)
  found = forms.red(expect, sheet, "nereus-local was not saved")
  expect(found.locator(".nk-outcome-why p").first).to_contain_text("is not a public URL: an origin")
  forms.shot(page, f"installation-refused-{size[0]}")
  expect(page.locator(DIALOG)).to_have_count(0)
  forms.back(expect, found)
  expect(sheet.locator(".reef-form-refusal")).to_contain_text("is not a public URL: an origin")
  expect(sheet.locator('[name="public-url"]')).to_have_value(f"{OLD}/portal")
  assert stand.sent == []
  # Another one is asked about again, and saved.
  stand.wrong = None
  sheet.locator('[name="public-url"]').fill(NEW)
  forms.save(sheet)
  _, ok = confirmed(page, expect, SAID["en"]["another"], SAID["en"])
  ok.click()
  expect(sheet).to_have_count(0)
  assert stand.sent == [{"spec": {"publicUrl": NEW}}]


@pytest.mark.parametrize("size", [PHONE, DESKTOP])
def test_an_alias_the_api_refuses_shows_its_reason(lists_page, size):
  opened, expect = lists_page
  reason = "an alias is free text of at most 63 characters, not blank, with no control characters and no space at either end"
  page, stand = opened_at(opened, size, held=[forms.refusal(400, "Invalid", reason)])
  sheet = forms.edit(page)
  sheet.locator('[name="alias"]').fill("")
  forms.save(sheet)
  expect(forms.error_of(sheet, "alias")).to_have_text("Alias is required.")
  sheet.locator('[name="alias"]').fill("x" * 64)
  forms.save(sheet)
  forms.told(expect, sheet, reason)
  expect(sheet.locator(".reef-form-refusal")).to_contain_text(reason, ignore_case=True)
  assert stand.spec["alias"] == "Acme platform"


def test_a_check_that_fails_says_so_and_nothing_is_sent(lists_page):
  opened, expect = lists_page
  page, stand = opened_at(opened, PHONE, wrong=forms.refusal(503, "Unavailable", "no"))
  sheet = forms.edit(page)
  sheet.locator('[name="public-url"]').fill(NEW)
  forms.save(sheet)
  forms.red(expect, sheet, "nereus-local was not saved", "The API could not check it: try again.")
  assert stand.sent == []


def test_the_same_address_with_a_slash_is_no_change(lists_page):
  opened, expect = lists_page
  page, stand = opened_at(opened, PHONE)
  sheet = forms.edit(page)
  sheet.locator('[name="public-url"]').fill(f"{OLD}/")
  forms.save(sheet)
  expect(sheet).to_have_count(0)
  expect(page.locator(DIALOG)).to_have_count(0)
  assert stand.sent == []


@pytest.mark.parametrize("size", [PHONE, DESKTOP])
@pytest.mark.parametrize("typed", [NEW, f"{NEW}/"])
def test_a_write_whose_answer_was_lost_is_known_as_the_person_s_own(lists_page, size, typed):
  """However the address was typed: the API keeps it its own way, which the dry run told."""
  opened, expect = lists_page
  page, stand = opened_at(opened, size, held=["taken"])
  sheet = forms.edit(page)
  sheet.locator('[name="public-url"]').fill(typed)
  forms.save(sheet)
  _, ok = confirmed(page, expect, SAID["en"]["another"], SAID["en"])
  ok.click()
  found = forms.red(expect, sheet, "nereus-local may not have been saved")
  found.locator('[data-act="again"]').click()
  expect(sheet).to_have_count(0)
  expect(page.locator(".nk-outcome-said")).to_contain_text("nereus-local saved")
  expect(about(page, "People log in at")).to_have_text(NEW)
  assert stand.sent == [{"spec": {"publicUrl": NEW}}]


@pytest.mark.parametrize("size", [PHONE, DESKTOP])
def test_another_s_change_of_what_the_form_does_not_ask_survives(lists_page, size):
  opened, expect = lists_page
  page, stand = opened_at(opened, size)
  sheet = forms.edit(page)
  sheet.locator('[name="alias"]').fill("Example Platform")
  others = {"overrides": {"issuer": {"storage": "othersissuers02"}}}
  stand.spec["naming"] = others
  forms.save(sheet)
  expect(sheet.locator(".reef-form-refusal")).to_contain_text("changed meanwhile")
  assert stand.sent == []
  forms.save(sheet)
  expect(sheet).to_have_count(0)
  assert stand.sent == [{"spec": {"alias": "Example Platform"}}]
  assert (stand.spec["naming"], stand.spec["alias"]) == (others, "Example Platform")


@pytest.mark.parametrize("size", [PHONE, DESKTOP])
def test_another_s_address_meanwhile_asks_again_with_the_one_that_goes_now(lists_page, size):
  opened, expect = lists_page
  page, stand = opened_at(opened, size)
  sheet = forms.edit(page)
  sheet.locator('[name="public-url"]').fill(NEW)
  forms.save(sheet)
  _, ok = confirmed(page, expect, SAID["en"]["another"], SAID["en"])
  stand.spec.update(publicUrl="https://other.example.com", url="https://other.example.com")
  ok.click()
  expect(sheet.locator(".reef-form-refusal")).to_contain_text("changed meanwhile")
  expect(sheet.locator('[name="public-url"]')).to_have_value(NEW)
  assert stand.sent == []
  forms.save(sheet)
  _, ok = confirmed(page, expect, [SAID["en"]["another"][0], "A machine that signs in at other.example.com may be refused."], SAID["en"])
  ok.click()
  expect(sheet).to_have_count(0)
  assert stand.sent == [{"spec": {"publicUrl": NEW}}]


def test_a_save_with_nothing_left_shows_what_was_read_last(lists_page):
  """Another's change was said, the person takes theirs back and saves: the item shows the other's, not what the form opened with."""
  opened, expect = lists_page
  page, stand = opened_at(opened, DESKTOP)
  sheet = forms.edit(page)
  sheet.locator('[name="alias"]').fill("Example Platform")
  stand.spec.update(publicUrl="https://other.example.com", url="https://other.example.com")
  forms.save(sheet)
  expect(sheet.locator(".reef-form-refusal")).to_contain_text("changed meanwhile")
  sheet.locator('[name="alias"]').fill("Acme platform")
  forms.save(sheet)
  expect(sheet).to_have_count(0)
  assert stand.sent == []
  expect(about(page, "People log in at")).to_have_text("https://other.example.com")


def test_another_scheme_alone_shows_both_addresses_whole(lists_page):
  opened, expect = lists_page
  page, _ = opened_at(opened, PHONE)
  sheet = forms.edit(page)
  sheet.locator('[name="public-url"]').fill("http://nereus.example.com")
  forms.save(sheet)
  confirmed(page, expect, ["The login line shows http://nereus.example.com from now on.", "A machine that signs in at https://nereus.example.com may be refused."], SAID["en"])


def test_the_command_and_the_file_of_the_form(lists_page):
  """The CLI's parser takes the command: cli/tests/test_reef_screen.py."""
  opened, expect = lists_page
  page, _ = opened_at(opened, DESKTOP)
  sheet = forms.edit(page)
  sheet.locator('[name="alias"]').fill("Example Platform")
  sheet.locator('[name="public-url"]').fill("")
  sheet.locator('[data-act="cli"]').click()
  shown = page.locator(".nk-cli pre")
  expect(shown).to_have_text(re.compile(r"^\s*\$ nereus config installation set[\s\\]+--alias 'Example Platform'[\s\\]+--public-url ''\s*$"))
  page.keyboard.press("Escape")
  sheet.locator('[data-act="yaml"]').click()
  expect(shown).to_contain_text('alias: "Example Platform"')
  expect(shown).not_to_contain_text(re.compile("naming|7c9e6679|audited"))
  expect(page.locator(".nk-cli")).to_contain_text("What this form writes: the rest stays as it is.")


@pytest.mark.parametrize("size", [PHONE, DESKTOP])
def test_who_may_not_change_it_sees_no_edit_and_nobody_a_create(lists_page, size):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, may=())
  shown = page.locator(SCREEN_AT)
  expect(shown.locator(".nk-facts dd").first).to_have_text("Acme platform")
  assert {"verb": "apply", "reef": "installation", "kinds": "installations"} in stand.asked
  expect(shown.locator('.nk-item-bar [data-act="edit"]')).to_have_count(0)
  # What the CLI changes is said to who may edit.
  expect(shown.locator(".nk-card-foot")).to_have_count(0)
  expect(page.locator(".nk-fab:visible")).to_have_count(0)
  assert "create" not in {question["verb"] for question in stand.asked if question.get("reef") == "installation"}
