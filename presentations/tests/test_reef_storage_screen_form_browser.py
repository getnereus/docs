"""A Bucket made from the + in the real portal (#3724, #3736), at the place of the bar, by the form this repository ships
(reefs/storage/screen.yaml), in both languages, with an object lock or none; Edit changes its versioning, never its lock. With no
Nereid of storage there is no +, and what the API refuses is said in its sentence. What a form does for any Reef is held by
test_reef_screen_form_browser.py, and the place by test_reef_rooms_screen_browser.py. At 390 x 844, 412 x 640 and 1440 x 900.
NEREUS_SHOTS=<folder> keeps a picture of each form. Skips when there is no browser."""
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
buckets = load("reef_storage_screen_browser", HERE / "test_reef_storage_screen_browser.py")
forms, SAID, SCREEN_AT, ORG, SHOP = kinds.forms, kinds.SAID, kinds.SCREEN_AT, kinds.ORG, kinds.SHOP
lists_page = forms.lists_page
PHONE, SHORT, SIZES = forms.PHONE, forms.SHORT, forms.SIZES
# What GET /v1/screens says of the form, from the CRD: held by cli/tests/test_reef_screen.py.
JOINED = {"buckets": {
  "versioning": {"type": "boolean", "default": False, "required": False}, "object-lock": {"type": "string", "enum": ["compliance", "governance"], "required": False},
  "retention": {"type": "string", "required": False}}}
WORDS = {
  "en": {"one": "bucket", "labels": ["Versioning", "Object lock", "Locked for", "Mandate"], "on": "On", "off": "Off",
         "helps": ["Always on with an object lock.", "Write-once, or none, which never changes.", "Whole days or years, only with an object lock.", "An object lock needs one that enforces it."],
         "lock-lines": ["Write-once: a special right may lift it", "Write-once: nobody lifts it before its time"]},
  "pt-BR": {"one": "bucket", "labels": ["Versionamento", "Bloqueio de objetos", "Bloqueados por", "Mandate"], "on": "Ligado", "off": "Desligado",
            "helps": ["Sempre ligado com um bloqueio de objetos.", "Gravação única, ou nenhum, o que nunca muda.", "Dias ou anos inteiros, só com um bloqueio de objetos.", "Um bloqueio de objetos precisa de um que o garanta."],
            "lock-lines": ["Gravação única: um direito especial pode tirar", "Gravação única: ninguém tira antes do prazo"]},
}


def opened_at(opened, size, start="buckets", places=None, screen=buckets, **api):
  return kinds.opened_at(opened, size, screen, start, JOINED, places=places, gives={"engine": "s3", "versioning": False}, **api)


def at_shop(opened, size, **api):
  return opened_at(opened, size, places={SHOP["id"]: True}, project=SHOP, **api)


def pick(sheet, group, title):
  sheet.get_by_role("radiogroup", name=group).get_by_role("radio", name=re.compile(f"^{title}")).click()


@pytest.mark.parametrize("lang", kinds.LANGS)
@pytest.mark.parametrize("size", SIZES)
def test_a_locked_bucket_is_created_at_the_project_of_the_bar(lists_page, size, lang):
  opened, expect = lists_page
  page, stand = at_shop(opened, size, lang=lang)
  sheet, said, words = forms.create(page), SAID[lang], WORDS[lang]
  expect(sheet.locator(".nk-sheet-title")).to_have_text(said["new"].format(words["one"]))
  expect(sheet.locator(".nk-field-label")).to_have_text([said["name"], said["owner"], *words["labels"]])
  expect(sheet.locator(".nk-field-help")).to_have_text([said["name-help"], said["owner-help"], *words["helps"]])
  expect(sheet.get_by_role("radiogroup", name=words["labels"][1]).locator(".nk-pick-line")).to_have_text(words["lock-lines"])
  # The field's own word, as its help and the opened Bucket say it.
  expect(sheet.get_by_role("radiogroup", name=words["labels"][1]).locator(".nk-pick-title").first).to_have_text({"en": "None", "pt-BR": "Nenhum"}[lang])
  expect(sheet.locator('[name="owner"]')).to_have_value("project/acme/shop")
  expect(sheet).not_to_contain_text(re.compile(rf"namespace|{buckets.SYSTEM}|prj-", re.IGNORECASE), use_inner_text=True)
  forms.fits(page, expect, sheet)
  sheet.locator('[name="name"]').fill("invoices")
  pick(sheet, words["labels"][1], "Governance")
  sheet.locator('[name="retention"]').fill("7d")
  pick(sheet, "Mandate", "versity")
  sheet.locator('[name="name"]').scroll_into_view_if_needed()
  forms.shot(page, f"create-bucket-{lang}-{size[0]}")
  kinds.shows(page, expect, sheet, "nereus storage bucket create invoices --owner project/acme/shop --object-lock governance --retention 7d --mandate versity",
              "kind: Bucket", "name: invoices", "mode: governance", "retention: 7d")
  forms.save(sheet)
  expect(sheet).to_have_count(0)
  spec = {"owner": SHOP, "objectLock": {"mode": "governance", "retention": "7d"}, "mandate": "versity"}
  assert stand.sent == [("buckets/invoices", {"spec": spec, "mustNotExist": True})] and stand.marks == [True]
  expect(page.locator(".nk-outcome-said")).to_contain_text(said["made"].format("invoices"))
  expect(page).to_have_url(re.compile("#/storage/buckets/invoices$"))
  expect(page.locator(f"{SCREEN_AT} .nk-facts dd").last).to_have_text("Governance")


def test_a_bucket_left_as_it_comes_has_no_lock_and_no_versions(lists_page):
  """What nobody touched is not sent: the API's defaults, which the boxes show."""
  opened, expect = lists_page
  page, stand = opened_at(opened, PHONE, places={ORG["id"]: True})
  sheet = forms.create(page)
  expect(sheet.locator('[role="radio"][aria-checked="true"] .nk-pick-title')).to_have_text(["Off", "None", "seaweedfs"])
  sheet.locator('[name="name"]').fill("invoices")
  forms.save(sheet)
  expect(sheet).to_have_count(0)
  assert stand.sent == [("buckets/invoices", {"spec": {"owner": ORG, "mandate": "seaweedfs"}, "mustNotExist": True})]


def test_a_locked_bucket_the_default_mandate_cannot_hold_is_made_with_the_one_the_refusal_names(lists_page):
  """The form sends the default it shows: the API refuses it by name, nothing is lost, and the one it names is chosen (#3735)."""
  opened, expect = lists_page
  page, stand = at_shop(opened, PHONE, held=[forms.refusal(422, "CapabilityMissing", UNABLE + " It goes to Nereid seaweedfs.")])
  sheet = forms.create(page)
  sheet.locator('[name="name"]').fill("invoices")
  pick(sheet, "Object lock", "Compliance")
  sheet.locator('[name="retention"]').fill("7d")
  forms.save(sheet)
  forms.told(expect, sheet, UNABLE)
  expect(sheet.locator(".reef-form-refusal")).to_have_text(UNABLE)
  pick(sheet, "Mandate", "versity")
  forms.save(sheet)
  expect(sheet).to_have_count(0)
  lock = {"owner": SHOP, "objectLock": {"mode": "compliance", "retention": "7d"}}
  assert [body["spec"] for _, body in stand.sent] == [{**lock, "mandate": "seaweedfs"}, {**lock, "mandate": "versity"}]


UNABLE = "storage/buckets/invoices: mandate seaweedfs does not enforce Object Lock: choose versity."
SEVERAL = "storage/buckets/invoices: several Mandates enforce Object Lock: choose versity or versity-b."
NONE = "storage/buckets/invoices: no Mandate enforces Object Lock: ask an administrator."
NO_TIME = "storage/buckets/invoices: spec.objectLock takes a mode, compliance or governance, and a retention."


@pytest.mark.parametrize("status, code, message, at, words", [
  (422, "CapabilityMissing", UNABLE + " It goes to Nereid seaweedfs, which does not publish storage.getnereus.dev/object-lock. Nothing would enforce its Object Lock. Name one whose Nereid does, or leave --mandate out to have one picked:\n  --mandate versity\n  Nothing was changed.", None, UNABLE),
  (409, "Ambiguous", SEVERAL + " Each of versity, versity-b goes to a Nereid that publishes storage.getnereus.dev/object-lock, and none is picked by the default or by a match: name one with --mandate. Nothing was changed.", None, SEVERAL),
  (422, "CapabilityMissing", NONE + " None of reef storage goes to a Nereid that publishes storage.getnereus.dev/object-lock. Nothing would enforce its Object Lock.", None, NONE),
  (400, "Invalid", NO_TIME + " The retention is whole days or years, as 7d or 1y, at most 3650d or 10y. Nothing else goes in it.", None, NO_TIME),
  (400, "Invalid", "--retention takes whole days or years, as 7d or 1y, at most 3650d or 10y, not 'soon'", "retention", "Locked for takes whole days or years, as 7d or 1y, at most 3650d or 10y, not 'soon'"),
  (422, "Missing", "reef storage has no default Mandate. To name one or make one, run:\n  # through a Mandate that exists", None, "reef storage has no default Mandate."),
])
def test_what_the_api_refuses_is_said_in_its_sentence_and_nothing_is_lost(lists_page, status, code, message, at, words):
  opened, expect = lists_page
  page, stand = at_shop(opened, SHORT, held=[forms.refusal(status, code, message)])
  sheet = forms.create(page)
  sheet.locator('[name="name"]').fill("invoices")
  pick(sheet, "Object lock", "Compliance")
  sheet.locator('[name="retention"]').fill("soon")
  forms.save(sheet)
  if not at:
    forms.told(expect, sheet, words)
  expect(forms.error_of(sheet, at) if at else sheet.locator(".reef-form-refusal")).to_have_text(words)
  expect(sheet.locator('[name="name"]')).to_have_value("invoices")
  assert len(stand.items["buckets"]) == len(buckets.NAMES)


def test_with_no_nereid_of_storage_there_is_no_plus(lists_page):
  opened, expect = lists_page
  entry = copy.deepcopy(buckets.ENTRY)
  entry["kinds"]["buckets"].update(served=False, mandates=[])
  page, stand = at_shop(opened, PHONE, start="buckets/nereus-backups", screen=types.SimpleNamespace(ENTRY=entry, ITEMS=buckets.ITEMS))
  page.evaluate("() => { location.hash = '#/storage/buckets'; }")
  expect(page.locator(f"{SCREEN_AT} .nk-pane-row-name")).to_have_text(buckets.NAMES)
  expect(page.locator(".nk-fab:visible")).to_have_count(0)
  forms.shot(page, "buckets-no-nereid")
  assert "create" not in {each["verb"] for each in stand.asked if each["kinds"] == "buckets"}


def test_who_may_not_create_at_the_place_sees_no_plus(lists_page):
  opened, expect = lists_page
  page, stand = opened_at(opened, PHONE, places={SHOP["id"]: True})
  expect(page.locator(".nk-fab:visible")).to_have_count(0)
  assert ORG in [each.get("owner") for each in stand.asked if each["kinds"] == "buckets"]
  kinds.rooms.choose(page, SHOP)
  expect(page.locator(".nk-fab:visible")).to_have_count(1)


@pytest.mark.parametrize("lang", kinds.LANGS)
@pytest.mark.parametrize("size", SIZES)
def test_an_edit_keeps_every_version_and_what_the_form_does_not_ask(lists_page, size, lang):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, "buckets/nereus-backups", lang=lang)
  # Asked with a file: the form has no box for it.
  stand.named("buckets", "nereus-backups")["spec"]["readKey"] = True
  page.evaluate("(at) => [...document.querySelectorAll(at)].find((each) => each.getClientRects().length).refresh()", "nereus-reef-screen")
  before = copy.deepcopy(stand.named("buckets", "nereus-backups")["spec"])
  sheet, said, words = forms.edit(page), SAID[lang], WORDS[lang]
  expect(sheet.locator(".nk-sheet-title")).to_have_text(said["edit"].format("nereus-backups"))
  for field in ("name", "object-lock", "retention", "mandate"):
    expect(sheet.locator(f'input[name="{field}"]')).to_have_attribute("readonly", "")
  expect(sheet).not_to_contain_text(re.compile(rf"namespace|{buckets.SYSTEM}", re.IGNORECASE), use_inner_text=True)
  forms.fits(page, expect, sheet)
  pick(sheet, words["labels"][0], words["on"])
  forms.shot(page, f"edit-bucket-{lang}-{size[0]}")
  kinds.shows(page, expect, sheet, "nereus storage bucket apply --from-file nereus-backups.yaml", "kind: Bucket", "versioning: true", "readKey: true")
  forms.save(sheet)
  expect(sheet).to_have_count(0)
  assert stand.sent == [("buckets/nereus-backups", {"spec": {**before, "versioning": True}, "mustNotExist": False})] and stand.marks == [False]
  expect(page.locator(".nk-outcome-said")).to_contain_text(said["saved"].format("nereus-backups"))
  expect(page.locator(f"{SCREEN_AT} .nk-facts dd").nth(1)).to_have_text(words["on"])


def test_a_locked_bucket_keeps_its_versions_and_the_form_says_why(lists_page):
  opened, expect = lists_page
  why = "storage/buckets/trail: a locked bucket keeps every version, so versioning stays on."
  page, stand = opened_at(opened, PHONE, "buckets/trail", held=[forms.refusal(400, "Invalid", why)])
  sheet = forms.edit(page)
  expect(sheet.locator('input[name="object-lock"]')).to_have_value("Compliance")
  expect(sheet.locator('input[name="retention"]')).to_have_value("7d")
  pick(sheet, "Versioning", "Off")
  forms.save(sheet)
  forms.told(expect, sheet, why)
  assert stand.named("buckets", "trail")["spec"]["versioning"] is True


def test_who_may_not_change_a_bucket_sees_no_edit(lists_page):
  opened, expect = lists_page
  page, stand = opened_at(opened, PHONE, "buckets/trail", may=("create", "delete"))
  expect(page.locator(f'{SCREEN_AT} [data-act="delete"]')).to_have_count(1)
  expect(page.locator(f'{SCREEN_AT} [data-act="edit"]')).to_have_count(0)
  assert "apply" in {each["verb"] for each in stand.asked}
