"""Create and Edit of the catalog Reef's types in the real portal (#3733, #3786), from the forms this repository ships
(reefs/catalog/screen.yaml): a workload type and a package type are made from the + and changed by Edit. A Workload and a Package have
neither. The helpers are those of test_reef_release_screen_form_browser.py, and the objects those of test_reef_catalog_screen_browser.py.
In English and in Portuguese, at 390 x 844, 412 x 640 and 1440 x 900. NEREUS_SHOTS=<folder> keeps a picture of each form. Skips when there
is no browser."""
import importlib.machinery
import importlib.util
import pathlib

import pytest

HERE = pathlib.Path(__file__).resolve().parent


def load(name, path):
  loader = importlib.machinery.SourceFileLoader(name, str(path))
  module = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
  loader.exec_module(module)
  return module


shared = load("reef_release_screen_form_browser", HERE / "test_reef_release_screen_form_browser.py")
catalog = load("reef_catalog_screen_browser", HERE / "test_reef_catalog_screen_browser.py")
forms, lists_page = shared.forms, shared.lists_page
PHONE, SHORT, DESKTOP, SIZES, LANGUAGES = shared.PHONE, shared.SHORT, shared.DESKTOP, shared.SIZES, shared.LANGUAGES
SCREEN_AT = shared.SCREEN_AT
STARTS, PLACES = ["event", "request", "schedule"], ["git", "oci", "http", "pypi", "npm", "maven"]
# What GET /v1/screens says of each form, from the CRDs: held by cli/tests/test_reef_screen.py.
JOINED = {
  "workloadtypes": {"runs": {"type": "string", "required": True, "enum": ["always", "once"]}, "trigger": {"type": "array", "items": "string", "required": True, "enum": STARTS}},
  "packagetypes": {"registry": {"type": "array", "items": "string", "required": True, "enum": PLACES}},
}
MORE = {"en": ["One or more."], "pt-BR": ["Um ou mais."]}
CASES = {
  "workloadtypes": {
    "one": {"en": "workload type", "pt-BR": "tipo de workload"}, "labels": {"en": ["Name", "Runs", "Started by"], "pt-BR": ["Nome", "Roda", "Iniciado por"]}, "helps": MORE,
    "create": {"name": "nightly", "pick": {1: "once"}, "press": {2: ["schedule", "event"]}, "spec": {"runs": "once", "trigger": ["schedule", "event"]},
               "command": "nereus catalog workload-type create nightly --runs once --trigger schedule --trigger event"},
    "edit": {"name": "service", "stored": {}, "press": {2: ["event"]}, "spec": {"trigger": ["request", "event"]}, "says": None},
  },
  "packagetypes": {
    "one": {"en": "package type", "pt-BR": "tipo de package"}, "labels": {"en": ["Name", "Published on"], "pt-BR": ["Nome", "Publicado em"]}, "helps": MORE,
    "create": {"name": "site", "press": {1: ["oci", "npm"]}, "spec": {"registries": ["oci", "npm"]}, "command": "nereus catalog package-type create site --registry oci --registry npm"},
    # One more, and one less.
    "edit": {"name": "cli", "stored": {}, "press": {1: ["oci", "npm"]}, "spec": {"registries": ["pypi", "oci"]}, "says": None},
  },
}


def opened_at(opened, size, start, lang="en", **api):
  return shared.opened_on(opened, size, shared.with_forms(catalog.ENTRY, JOINED), catalog.OBJECTS, start, lang, **api)


@pytest.mark.parametrize("lang", LANGUAGES)
@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("plural", sorted(CASES))
def test_each_type_is_created_from_the_plus_and_opens(lists_page, plural, size, lang):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, plural, lang)
  shared.made(page, stand, expect, size, lang, plural, CASES[plural])


@pytest.mark.parametrize("lang", LANGUAGES)
@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("plural", sorted(CASES))
def test_each_type_is_edited_and_keeps_what_the_form_does_not_ask(lists_page, plural, size, lang):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, f"{plural}/{CASES[plural]['edit']['name']}", lang)
  shared.changed(page, stand, expect, size, lang, plural, CASES[plural])


@pytest.mark.parametrize("plural, name, press, words", [
  ("workloadtypes", "job", ["schedule"], "Started by is required."),
  ("packagetypes", "image", ["oci"], "Published on is required."),
])
def test_a_type_keeps_one_answer_at_least(lists_page, plural, name, press, words):
  opened, expect = lists_page
  page, stand = opened_at(opened, SHORT, f"{plural}/{name}")
  sheet = forms.edit(page)
  labels = CASES[plural]["labels"]["en"]
  shared.given(sheet, labels, {"press": {len(labels) - 1: press}})
  forms.save(sheet)
  expect(sheet).to_contain_text(words)
  assert stand.sent == []


@pytest.mark.parametrize("start", ["workloads/hello", "packages/shop-cli"])
def test_a_workload_and_a_package_have_no_create_and_no_edit_whoever_asks(lists_page, start):
  opened, expect = lists_page
  page, stand = opened_at(opened, DESKTOP, start)
  expect(page.locator(".nk-fab:visible")).to_have_count(0)
  expect(page.locator(f'{SCREEN_AT} [data-act="edit"]')).to_have_count(0)
  assert not {"create", "apply"} & {each["verb"] for each in stand.asked}


@pytest.mark.parametrize("may, creates, edits", [((), 0, 0), (("create",), 1, 0), (("apply",), 0, 1), ((503, {}), 0, 0)])
def test_each_right_draws_its_own_and_who_has_none_sees_no_action(lists_page, may, creates, edits):
  opened, expect = lists_page
  page, _ = opened_at(opened, DESKTOP, "workloadtypes/service", may=may)
  expect(page.locator(".nk-fab:visible")).to_have_count(creates)
  expect(page.locator(f'{SCREEN_AT} [data-act="edit"]')).to_have_count(edits)


def test_a_refused_type_says_why_and_keeps_what_was_pressed(lists_page):
  opened, expect = lists_page
  words = "'9lives' is not a valid package-type name: lowercase letters, digits and '-', starting with a letter, at most 63"
  page, stand = opened_at(opened, PHONE, "packagetypes", held=[forms.refusal(400, "Invalid", words)])
  sheet = forms.create(page)
  sheet.locator('[name="name"]').fill("9lives")
  shared.given(sheet, CASES["packagetypes"]["labels"]["en"], {"press": {1: ["oci"]}})
  forms.save(sheet)
  expect(forms.error_of(sheet, "name")).to_have_text(words)
  expect(sheet.locator('.nk-chip[aria-pressed="true"]')).to_have_text(["oci"])
  assert len(stand.sent) == 1
