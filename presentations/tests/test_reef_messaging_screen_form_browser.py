"""A Queue made from the + in the real portal (#3724, #3741), at the place of the bar, by the form this repository ships
(interfaces/messaging/screen.yaml), in both languages; Edit changes what a delete of it does. What a form does for any Reef is held by
test_reef_screen_form_browser.py, and the place by test_reef_rooms_screen_browser.py. At 390 x 844, 412 x 640 and 1440 x 900.
NEREUS_SHOTS=<folder> keeps a picture of each form. Skips when there is no browser."""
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
messaging = load("reef_messaging_screen_browser", HERE / "test_reef_messaging_screen_browser.py")
forms, SAID, SCREEN_AT, ORG, SHOP = kinds.forms, kinds.SAID, kinds.SCREEN_AT, kinds.ORG, kinds.SHOP
lists_page = forms.lists_page
PHONE, SHORT, SIZES = forms.PHONE, forms.SHORT, forms.SIZES
# What GET /v1/screens says of the form, from the CRD: held by cli/tests/test_reef_screen.py.
JOINED = {"queues": {
  "engine": {"type": "string", "enum": ["nats"], "required": True}, "access": {"type": "string", "enum": ["shared", "owner"], "default": "shared", "required": False},
  "deletion-policy": {"type": "string", "enum": ["retain", "delete"], "default": "retain", "required": False}}}
WORDS = {
  "en": {"one": "queue", "labels": ["Engine", "Access", "When deleted", "Mandate"], "owner-only": "Owner only", "owner-said": "Only its owner may use it", "deleted": "The messages it holds are deleted",
         "helps": ["The protocol its code speaks.", "Who may use it, which never changes."]},
  "pt-BR": {"one": "fila", "labels": ["Engine", "Acesso", "Ao apagar", "Mandate"], "owner-only": "Só do dono", "owner-said": "Só o dono dela pode usar", "deleted": "As mensagens guardadas são apagadas",
            "helps": ["O protocolo que o código dela fala.", "Quem pode usar, o que nunca muda."]},
}


def opened_at(opened, size, start="queues", places=None, **api):
  return kinds.opened_at(opened, size, messaging, start, JOINED, places=places, gives={"access": "shared", "deletionPolicy": "retain"}, **api)


def pick(sheet, title):
  sheet.get_by_role("radio", name=title, exact=True).click()


@pytest.mark.parametrize("lang", kinds.LANGS)
@pytest.mark.parametrize("size", SIZES)
def test_a_queue_is_created_at_the_project_of_the_bar(lists_page, size, lang):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, places={SHOP["id"]: True}, project=SHOP, lang=lang)
  sheet, said, words = forms.create(page), SAID[lang], WORDS[lang]
  expect(sheet.locator(".nk-sheet-title")).to_have_text(said["new"].format(words["one"]))
  expect(sheet.locator(".nk-field-label")).to_have_text([said["name"], said["owner"], *words["labels"]])
  expect(sheet.locator(".nk-field-help")).to_have_text([said["name-help"], said["owner-help"], *words["helps"]])
  expect(sheet.locator('[name="owner"]')).to_have_value("project/acme/shop")
  expect(sheet).not_to_contain_text(re.compile(rf"namespace|{messaging.SYSTEM}|prj-", re.IGNORECASE), use_inner_text=True)
  forms.fits(page, expect, sheet)
  sheet.locator('[name="name"]').fill("invoices")
  pick(sheet, "nats")
  pick(sheet, words["owner-only"])
  pick(sheet, words["deleted"])
  sheet.locator('[name="name"]').scroll_into_view_if_needed()
  forms.shot(page, f"create-queue-{lang}-{size[0]}")
  kinds.shows(page, expect, sheet, "nereus messaging queue create invoices --owner project/acme/shop --engine nats --access owner --deletion-policy delete --mandate nats",
              "kind: Queue", "name: invoices", "deletionPolicy: delete")
  forms.save(sheet)
  expect(sheet).to_have_count(0)
  spec = {"owner": SHOP, "engine": "nats", "access": "owner", "deletionPolicy": "delete", "mandate": "nats"}
  assert stand.sent == [("queues/invoices", {"spec": spec, "mustNotExist": True})] and stand.marks == [True]
  expect(page.locator(".nk-outcome-said")).to_contain_text(said["made"].format("invoices"))
  expect(page).to_have_url(re.compile("#/messaging/queues/invoices$"))
  rest = page.locator(f"{SCREEN_AT} .nk-itab-pairs dd")
  expect(rest.filter(has_text="project/")).to_have_text("project/acme/shop")
  expect(page.locator(f"{SCREEN_AT} .nk-itab-pairs > div", has=page.get_by_text(words["labels"][2], exact=True)).locator("dd")).to_have_text(words["deleted"])
  expect(page.locator(f"{SCREEN_AT} [data-panel=overview]")).to_contain_text(words["owner-said"])


def test_a_queue_left_as_it_comes_is_shared_and_keeps_its_messages(lists_page):
  """What nobody touched is not sent: the API's defaults, which the boxes show."""
  opened, expect = lists_page
  page, stand = opened_at(opened, PHONE, places={ORG["id"]: True})
  sheet = forms.create(page)
  expect(sheet.locator('[name="owner"]')).to_have_value("organization/acme")
  expect(sheet.locator('[role="radio"][aria-checked="true"] .nk-pick-title')).to_have_text(["Shared", "The messages it holds are kept", "nats"])
  sheet.locator('[name="name"]').fill("invoices")
  forms.save(sheet)
  expect(sheet).to_contain_text("Engine is required.")
  assert stand.sent == []
  sheet.get_by_role("radiogroup", name="Engine").get_by_role("radio", name="nats").click()
  forms.save(sheet)
  expect(sheet).to_have_count(0)
  assert stand.sent == [("queues/invoices", {"spec": {"owner": ORG, "engine": "nats", "mandate": "nats"}, "mustNotExist": True})]


def test_a_name_the_api_refuses_is_said_at_its_box(lists_page):
  opened, expect = lists_page
  long = "'a.b' is not a valid queue name: lowercase letters, digits and '-', starting with a letter, at most 41"
  page, _ = opened_at(opened, SHORT, places={SHOP["id"]: True}, project=SHOP, held=[forms.refusal(400, "Invalid", long)])
  sheet = forms.create(page)
  sheet.locator('[name="name"]').fill("a.b")
  sheet.get_by_role("radiogroup", name="Engine").get_by_role("radio", name="nats").click()
  forms.save(sheet)
  expect(forms.error_of(sheet, "name")).to_have_text(long)


def test_who_may_not_create_at_the_place_sees_no_plus(lists_page):
  opened, expect = lists_page
  page, stand = opened_at(opened, PHONE, places={SHOP["id"]: True})
  expect(page.locator(".nk-fab:visible")).to_have_count(0)
  assert ORG in [each.get("owner") for each in stand.asked if each["kinds"] == "queues"]
  kinds.rooms.choose(page, SHOP)
  expect(page.locator(".nk-fab:visible")).to_have_count(1)


@pytest.mark.parametrize("lang", kinds.LANGS)
@pytest.mark.parametrize("size", SIZES)
def test_an_edit_changes_what_a_delete_does_and_keeps_what_the_form_does_not_ask(lists_page, size, lang):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, "queues/jobs", lang=lang)
  # As thetis writes the Queue audit.
  stand.named("queues", "jobs")["spec"].update(duplicateWindow="1h", storage="file")
  page.evaluate("(at) => [...document.querySelectorAll(at)].find((each) => each.getClientRects().length).refresh()", "nereus-reef-screen")
  before = copy.deepcopy(stand.named("queues", "jobs")["spec"])
  sheet, said, words = forms.edit(page), SAID[lang], WORDS[lang]
  expect(sheet.locator(".nk-sheet-title")).to_have_text(said["edit"].format("jobs"))
  for field, value in {"name": "jobs", "engine": "nats", "access": words["owner-only"]}.items():
    expect(sheet.locator(f'input[name="{field}"]')).to_have_attribute("readonly", "")
    expect(sheet.locator(f'input[name="{field}"]')).to_have_value(value)
  expect(sheet).not_to_contain_text(re.compile(rf"namespace|{messaging.SYSTEM}", re.IGNORECASE), use_inner_text=True)
  forms.fits(page, expect, sheet)
  pick(sheet, words["deleted"])
  forms.shot(page, f"edit-queue-{lang}-{size[0]}")
  kinds.shows(page, expect, sheet, "nereus messaging queue apply --from-file jobs.yaml", "kind: Queue", "deletionPolicy: delete", "duplicateWindow: 1h")
  forms.save(sheet)
  expect(sheet).to_have_count(0)
  assert stand.sent == [("queues/jobs", {"spec": {**before, "deletionPolicy": "delete"}, "mustNotExist": False})] and stand.marks == [False]
  expect(page.locator(".nk-outcome-said")).to_contain_text(said["saved"].format("jobs"))
  rest = page.locator(f"{SCREEN_AT} .nk-itab-pairs > div", has=page.get_by_text(words["labels"][2], exact=True))
  expect(rest.locator("dd")).to_have_text(words["deleted"])


def test_who_may_not_change_a_queue_sees_no_edit(lists_page):
  opened, expect = lists_page
  page, stand = opened_at(opened, PHONE, "queues/jobs", may=("create", "delete"))
  assert messaging.deletes.acts(page) == ["Show YAML", "Delete"]
  expect(page.locator(f'{SCREEN_AT} [data-act="edit"]')).to_have_count(0)
  assert "apply" in {each["verb"] for each in stand.asked}
