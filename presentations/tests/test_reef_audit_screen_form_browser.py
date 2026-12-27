"""A Hold and an Export made from the + and changed by Edit in the real portal (#3724, #3745), by the forms this repository ships
(reefs/audit/screen.yaml), in both languages; another day asks for the name first. What a form does for any Reef is held by
test_reef_screen_form_browser.py. At 390 x 844, 412 x 640 and 1440 x 900. NEREUS_SHOTS=<folder> keeps a picture of each form. Skips
when there is no browser."""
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
audit = load("reef_audit_screen_browser", HERE / "test_reef_audit_screen_browser.py")
forms, SAID, SCREEN_AT = kinds.forms, kinds.SAID, kinds.SCREEN_AT
lists_page = forms.lists_page
PHONE, SHORT, SIZES = forms.PHONE, forms.SHORT, forms.SIZES
# What GET /v1/screens says of each form, from the CRDs: held by cli/tests/test_reef_screen.py.
PERIOD = {each: {"type": "string", "required": True} for each in ("from", "to", "reason")}
JOINED = {"holds": PERIOD, "exports": PERIOD}
WHY = "case 0002, kept until it closes"
VALUES = {"name": "case-0002", "from": "2026-04-01", "to": "2026-06-30", "reason": WHY}
SPEC = {"from": "2026-04-01", "to": "2026-06-30", "reason": WHY}
LABELS = {"en": ["From", "To", "Why"], "pt-BR": ["De", "Até", "Motivo"]}
HELPS = {
  ("holds", "en"): ["Its first day, in UTC.", "Its last day, included.", "A case or a request, never a person's name."],
  ("holds", "pt-BR"): ["O primeiro dia, em UTC.", "O último dia, incluído.", "Um caso ou um pedido, nunca o nome de uma pessoa."],
  ("exports", "en"): ["Its first day, in UTC.", "Its last day, included.", "An audit or a request, never a person's name."],
  ("exports", "pt-BR"): ["O primeiro dia, em UTC.", "O último dia, incluído.", "Uma auditoria ou um pedido, nunca o nome de uma pessoa."],
}
CONFIRMS = {
  ("holds", "en"): "A day left out goes back to the trail's retention.", ("holds", "pt-BR"): "Um dia que ficar de fora volta à retenção do trail.",
  ("exports", "en"): "It is packaged again, and a digest already given no longer matches.",
  ("exports", "pt-BR"): "Ele é empacotado de novo, e um digest já entregue não confere mais.",
}


def opened_at(opened, size, start, **api):
  return kinds.opened_at(opened, size, audit, start, JOINED, **api)


def fill(sheet, values):
  for name, value in values.items():
    sheet.locator(f'[name="{name}"]').fill(value)


@pytest.mark.parametrize("lang", kinds.LANGS)
@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("plural", ["holds", "exports"])
def test_each_is_created_from_the_plus_and_opens(lists_page, size, plural, lang):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, plural, lang=lang)
  sheet, said, one = forms.create(page), SAID[lang], plural[:-1]
  expect(sheet.locator(".nk-sheet-title")).to_have_text(said["new"].format(one))
  expect(sheet.locator(".nk-field-label")).to_have_text([said["name"], *LABELS[lang]])
  expect(sheet.locator(".nk-field-help")).to_have_text([said["name-help"], *HELPS[(plural, lang)]])
  forms.fits(page, expect, sheet)
  fill(sheet, VALUES)
  forms.shot(page, f"create-{plural}-{lang}-{size[0]}")
  # In the file a day is in quotes, or a YAML reader takes it for a date.
  kinds.shows(page, expect, sheet, f"nereus audit {one} create case-0002 --from 2026-04-01 --to 2026-06-30 --reason '{WHY}'",
              f"kind: {one.capitalize()}", "name: case-0002", 'from: "2026-04-01"', 'to: "2026-06-30"')
  forms.save(sheet)
  expect(sheet).to_have_count(0)
  assert stand.sent == [(f"{plural}/case-0002", {"spec": SPEC, "mustNotExist": True})] and stand.marks == [True]
  assert {"verb": "create", "reef": "audit", "kinds": plural} in stand.asked
  expect(page.locator(".nk-outcome-said")).to_contain_text(said["made"].format("case-0002"))
  expect(page).to_have_url(re.compile(f"#/audit/{plural}/case-0002$"))


@pytest.mark.parametrize("plural", ["holds", "exports"])
@pytest.mark.parametrize("message, field, words", [
  ("audit/{}/case-0002: spec.from takes a day, YYYY-MM-DD; not 'April'", "from", "spec.from takes a day, YYYY-MM-DD"),
  ("audit/{}/case-0002: spec.from (2026-07-01) comes after spec.to (2026-06-30)", "from", "comes after spec.to"),
  ("audit/{}/case-0002: spec.reason takes why the period is kept, in at most 500 characters", "reason", "at most 500 characters"),
])
def test_a_refusal_sits_at_its_box_and_what_was_typed_stays(lists_page, plural, message, field, words):
  opened, expect = lists_page
  page, stand = opened_at(opened, SHORT, plural, held=[forms.refusal(400, "Invalid", message.format(plural))])
  sheet = forms.create(page)
  fill(sheet, VALUES)
  forms.save(sheet)
  expect(forms.error_of(sheet, field)).to_contain_text(words)
  expect(forms.error_of(sheet, field)).to_be_in_viewport()
  for name, value in VALUES.items():
    expect(sheet.locator(f'[name="{name}"]')).to_have_value(value)
  assert len(stand.sent) == 1


def test_a_hold_with_no_period_and_no_reason_is_not_sent(lists_page):
  opened, expect = lists_page
  page, stand = opened_at(opened, PHONE, "holds")
  sheet = forms.create(page)
  forms.save(sheet)
  for field, label in (("name", "Name"), ("from", "From"), ("to", "To"), ("reason", "Why")):
    expect(forms.error_of(sheet, field)).to_have_text(f"{label} is required.")
  assert stand.sent == []


@pytest.mark.parametrize("lang", kinds.LANGS)
@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("plural, name", [("holds", "case-0001"), ("exports", "q4-2026")])
def test_another_period_asks_for_the_name_and_says_what_goes(lists_page, plural, name, size, lang):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, f"{plural}/{name}", lang=lang)
  before = stand.named(plural, name)["spec"]
  sheet, said = forms.edit(page), SAID[lang]
  expect(sheet.locator(".nk-sheet-title")).to_have_text(said["edit"].format(name))
  expect(sheet.locator('[name="name"]')).to_have_attribute("readonly", "")
  for field in ("from", "to", "reason"):
    expect(sheet.locator(f'[name="{field}"]')).to_have_value(before[field])
  forms.fits(page, expect, sheet)
  # Both days: the same sentence is said once.
  fill(sheet, {"from": "2026-10-02", "to": "2026-11-30"})
  forms.shot(page, f"edit-{plural}-{lang}-{size[0]}")
  kinds.shows(page, expect, sheet, f"nereus audit {plural[:-1]} apply --from-file {name}.yaml", f"name: {name}", 'from: "2026-10-02"', 'to: "2026-11-30"')
  kinds.confirmed(page, expect, sheet, lang, name, CONFIRMS[(plural, lang)], f"confirm-{plural}-{lang}-{size[0]}")
  assert stand.sent == [(f"{plural}/{name}", {"spec": {**before, "from": "2026-10-02", "to": "2026-11-30"}, "mustNotExist": False})] and stand.marks == [False]
  expect(page.locator(".nk-outcome-said")).to_contain_text(said["saved"].format(name))
  expect(page.locator(f"{SCREEN_AT} .nk-facts dd").first).to_have_text("2026-10-02")


@pytest.mark.parametrize("plural, name", [("holds", "case-0001"), ("exports", "q4-2026")])
def test_a_cancelled_period_sends_nothing_and_another_reason_asks_for_no_name(lists_page, plural, name):
  opened, expect = lists_page
  page, stand = opened_at(opened, SHORT, f"{plural}/{name}")
  before = stand.named(plural, name)["spec"]
  sheet = forms.edit(page)
  fill(sheet, {"to": "2026-12-30"})
  forms.save(sheet)
  asks = page.locator(kinds.DIALOG)
  expect(asks).to_have_count(1)
  page.keyboard.press("Escape")
  expect(asks).to_have_count(0)
  expect(sheet.locator('[name="to"]')).to_have_value("2026-12-30")
  assert stand.sent == []
  fill(sheet, {"to": before["to"], "reason": WHY})
  forms.save(sheet)
  expect(sheet).to_have_count(0)
  assert stand.sent == [(f"{plural}/{name}", {"spec": {**before, "reason": WHY}, "mustNotExist": False})]


@pytest.mark.parametrize("start", ["holds/case-0001", "exports/q4-2026"])
def test_who_may_not_change_one_sees_no_edit(lists_page, start):
  opened, expect = lists_page
  page, stand = opened_at(opened, PHONE, start, may=("create", "delete"))
  expect(page.locator(f'{SCREEN_AT} [data-act="delete"]')).to_have_count(1)
  expect(page.locator(f'{SCREEN_AT} [data-act="edit"]')).to_have_count(0)
  assert "apply" in {each["verb"] for each in stand.asked}


def test_a_trail_has_no_plus(lists_page):
  opened, expect = lists_page
  page, _ = opened_at(opened, PHONE, "holds")
  expect(page.locator(".nk-fab:visible")).to_have_count(1)
  page.evaluate("() => { location.hash = '#/audit/trails'; }")
  expect(page.locator(f"{SCREEN_AT} .nk-item-title, {SCREEN_AT} .nk-row")).not_to_have_count(0)
  expect(page.locator(".nk-fab:visible")).to_have_count(0)
