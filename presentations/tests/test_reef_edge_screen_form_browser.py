"""Create and Edit of the edge Reef's kinds in the real portal (#3740, #3786), from the forms this repository ships
(reefs/edge/screen.yaml): a Domain, a Zone and a Route are made from the +, a Domain's nameservers change once its name is typed, and
a Zone and a Route never change. The stand-in API is the forms' own (test_reef_screen_form_browser.py), which also holds what a form
does for any Reef; the objects are those of test_reef_edge_screen_browser.py. At 390 x 844, 412 x 640 and 1440 x 900.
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


forms = load("reef_screen_form_browser", HERE / "test_reef_screen_form_browser.py")
edge = load("reef_edge_screen_browser", HERE / "test_reef_edge_screen_browser.py")
lists_page = forms.lists_page
PHONE, SHORT, DESKTOP, SIZES = forms.PHONE, forms.SHORT, forms.DESKTOP, forms.SIZES
SCREEN_AT, DIALOG = edge.SCREEN_AT, "dialog.nk-dialog"
# What GET /v1/screens says of each form, from the CRDs: held by cli/tests/test_reef_screen.py.
JOINED = {
  "domains": {"nameservers-from": {"type": "string", "required": False}, "nameservers": {"type": "array", "items": "string", "required": False}},
  "zones": {},
  "routes": {"hostname": {"type": "string", "required": True}, "endpoint": {"type": "string", "required": False}},
}
ENDPOINTS = [{"reef": "authentication", "endpoint": "realm", "nereid": "keycloak"}, {"reef": "portal", "endpoint": "web", "nereid": "nereus-portal"}]
ONE_SOURCE = "a domain takes --nameservers or --nameservers-from, exactly one"
MAY_GO = "Every address under this domain may go off the internet."
MAY_STOP = "What this domain serves may stop answering."


def opened_at(opened, size, start, may=("create", "apply"), default=True, **api):
  """start: a kind, or a kind and a name. default: whether each kind's one Mandate is the Reef's default."""
  entry = copy.deepcopy(edge.ENTRY)
  for plural, kind in entry["kinds"].items():
    kind.update(apiVersion="edge.getnereus.dev/v1alpha1", mandate=True, form=JOINED[plural])
    kind["mandates"][0]["default"] = default
  answers = forms.reefs.api(more=(entry,))
  screens = answers["/v1/screens"][1]
  # The stand-in's own edge Reef has no screen: this one takes its place.
  screens["reefs"] = [each for each in screens["reefs"] if each["name"] != "edge" or each is entry]
  page = opened(size, "light", api=answers)
  page.locator('#tabs [data-tab="edge"]').wait_for(state="attached")
  stand = forms.Api(page, may, **api)
  stand.items.update(copy.deepcopy(edge.ITEMS))
  stand.lists["endpoints"] = (200, {"items": ENDPOINTS})
  page.evaluate("(hash) => { location.hash = hash; }", f"#/edge/{start}")
  page.locator(f"{SCREEN_AT} .nk-split:not([data-loading])").wait_for()
  page.locator(f'{SCREEN_AT}[data-can-delete="known"]').wait_for()
  return page, stand


def fill(sheet, **values):
  for name, value in values.items():
    sheet.locator(f'[name="{name.replace("_", "-")}"]').fill(value)


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("plural, labels, values, choice, spec", [
  ("domains", ["Name", "Nameservers from", "Nameservers asked"], {"name": "new.example", "nameservers_from": "zone/new.example"}, None, {"nameserversFrom": "zone/new.example"}),
  ("domains", ["Name", "Nameservers from", "Nameservers asked"], {"name": "new.example", "nameservers": "ns1.dns.example\nns2.dns.example\n"}, None, {"nameservers": edge.HAND}),
  ("zones", ["Name"], {"name": "fresh.example"}, None, {}),
  ("routes", ["Name", "Hostname", "Endpoint"], {"name": "home", "hostname": "home.example.com"}, None, {"hostname": "home.example.com"}),
  ("routes", ["Name", "Hostname", "Endpoint"], {"name": "home", "hostname": "home.example.com"}, "portal/web", {"hostname": "home.example.com", "endpoint": "portal/web"}),
], ids=["domain-of-a-zone", "domain-by-hand", "zone", "route", "route-to-an-endpoint"])
def test_each_kind_is_created_from_the_plus_and_opens(lists_page, size, plural, labels, values, choice, spec):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, plural)
  sheet = forms.create(page)
  expect(sheet.locator(".nk-sheet-title")).to_have_text(f"New {plural[:-1]}")
  expect(sheet.locator(".nk-field-label")).to_have_text(labels)
  forms.fits(page, expect, sheet)
  fill(sheet, **values)
  if choice:
    expect(sheet.get_by_role("radio")).to_have_text(["None", "authentication/realmkeycloak", "portal/webnereus-portal"])
    sheet.get_by_role("radio", name=choice).click()
  forms.shot(page, f"create-{plural}-{'choice' if choice else next(iter(spec), 'name')}-{size[0]}")
  forms.save(sheet)
  expect(sheet).to_have_count(0)
  name = values["name"]
  assert stand.sent == [(f"{plural}/{name}", {"spec": spec, "mustNotExist": True})]
  assert {"verb": "create", "reef": "edge", "kinds": plural} in stand.asked
  expect(page.locator(".nk-outcome-said")).to_contain_text(f"{name} created")
  expect(page).to_have_url(re.compile(f"#/edge/{plural}/{re.escape(name)}$"))


def test_a_new_zone_shows_whole_on_a_short_phone(lists_page):
  opened, expect = lists_page
  page, _ = opened_at(opened, SHORT, "zones")
  sheet = forms.create(page)
  expect(sheet.locator(".nk-field-help")).to_have_text("The domain itself.")
  for each in [sheet.locator('[name="name"]'), *sheet.locator(".nk-sheet-actions button").all()]:
    expect(each).to_be_in_viewport(ratio=1)
  page.wait_for_function("(at) => { const body = document.querySelector(at); return body.scrollHeight <= body.clientHeight + 1; }", arg=f"{forms.SHEET} .nk-sheet-body")


def test_a_mandate_that_is_no_default_is_shown_and_written(lists_page):
  """The registrar's Mandate stands beside the edge Reef's default, which looks after Zones and Routes."""
  opened, expect = lists_page
  page, stand = opened_at(opened, PHONE, "domains", default=False)
  sheet = forms.create(page)
  expect(sheet.locator('input[name="mandate"]')).to_have_value("godaddy")
  fill(sheet, name="new.example", nameservers_from="zone/new.example")
  forms.save(sheet)
  expect(sheet).to_have_count(0)
  assert stand.sent[0][1]["spec"] == {"nameserversFrom": "zone/new.example", "mandate": "godaddy"}


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("name, values, says, spec", [
  ("example.net", {"nameservers": "ns7.dns.example\nns8.dns.example"}, [MAY_GO], {"nameservers": ["ns7.dns.example", "ns8.dns.example"]}),
  # From a Zone to nameservers written by hand: one box emptied, the other filled.
  ("example.com", {"nameservers_from": "", "nameservers": "\n".join(edge.HAND)}, [MAY_STOP, MAY_GO], {"nameservers": edge.HAND}),
], ids=["other-nameservers", "from-a-zone-to-by-hand"])
def test_other_nameservers_ask_for_the_domain_s_name_and_keep_the_rest(lists_page, size, name, values, says, spec):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, f"domains/{name}")
  stand.named("domains", name)["spec"]["later"] = {"kept": [1, 2]}
  edge.read_again(page)
  sheet = forms.edit(page)
  expect(sheet.locator('[name="name"]')).to_have_attribute("readonly", "")
  expect(sheet.locator('[name="nameservers-from"]')).to_have_value("zone/example.com" if name == "example.com" else "")
  forms.fits(page, expect, sheet)
  forms.shot(page, f"edit-{name}-{size[0]}")
  fill(sheet, **values)
  forms.save(sheet)
  asks = page.locator(DIALOG)
  expect(asks.locator(".nk-dialog-title")).to_have_text(f"Change {name}?")
  expect(asks.locator(".nk-dialog-text")).to_have_text(says)
  expect(asks.locator('[data-act="ok"]')).to_be_disabled()
  for button in asks.locator(".nk-dialog-actions button").all():
    expect(button).to_be_in_viewport(ratio=1)
  forms.shot(page, f"confirm-{name}-{size[0]}")
  assert stand.sent == []
  asks.locator("input").fill(name)
  asks.locator('[data-act="ok"]').click()
  expect(sheet).to_have_count(0)
  assert stand.sent == [(f"domains/{name}", {"spec": {**spec, "mandate": "godaddy", "later": {"kept": [1, 2]}}, "mustNotExist": False})]


@pytest.mark.parametrize("start", ["zones/example.com", "routes/docs"])
def test_a_zone_and_a_route_have_no_edit_whoever_asks(lists_page, start):
  opened, expect = lists_page
  page, stand = opened_at(opened, DESKTOP, start)
  expect(page.locator("#shell-fab")).to_be_visible()
  expect(page.locator(f'{SCREEN_AT} [data-act="edit"]')).to_have_count(0)
  assert "apply" not in {each["verb"] for each in stand.asked}


@pytest.mark.parametrize("may, creates, edits", [((), 0, 0), (("create",), 1, 0), (("apply",), 0, 1), ((503, {}), 0, 0)])
def test_each_right_draws_its_own_and_who_has_none_sees_no_action(lists_page, may, creates, edits):
  opened, expect = lists_page
  page, _ = opened_at(opened, DESKTOP, "domains/example.com", may=may)
  expect(page.locator(".nk-fab:visible")).to_have_count(creates)
  expect(page.locator(f'{SCREEN_AT} [data-act="edit"]')).to_have_count(edits)


@pytest.mark.parametrize("plural, values, message, field, words", [
  ("domains", {"name": "new.example", "nameservers": "ns1.dns.example"}, "--nameservers takes 2 to 13 hostnames, comma-separated, lowercase, at least two labels each: ns1.example.com,ns2.example.com",
   "nameservers", "Nameservers asked takes 2 to 13 hostnames, comma-separated, lowercase, at least two labels each: ns1.example.com,ns2.example.com"),
  ("domains", {"name": "new.example", "nameservers_from": "new.example"}, "--nameservers-from takes zone/<domain>, a Zone whose status publishes the nameservers: zone/example.com",
   "nameservers-from", "Nameservers from takes zone/<domain>, a Zone whose status publishes the nameservers: zone/example.com"),
  ("routes", {"name": "home", "hostname": "home"}, "--hostname takes the public name, lowercase, with at least two labels and no wildcard: app.example.com",
   "hostname", "Hostname takes the public name, lowercase, with at least two labels and no wildcard: app.example.com"),
  # No box is at fault alone: over the form. Neither given and both given are the API's to refuse.
  ("domains", {"name": "new.example"}, ONE_SOURCE, None, "A domain takes --nameservers or --nameservers-from, exactly one"),
  ("domains", {"name": "new.example", "nameservers_from": "zone/new.example", "nameservers": "ns1.dns.example\nns2.dns.example"}, ONE_SOURCE, None, "A domain takes --nameservers or --nameservers-from, exactly one"),
  ("zones", {"name": "fresh"}, "'fresh' is not a domain: a zone is named by its domain, lowercase labels of letters, digits and '-', at least two, separated by dots: example.com", None,
   "'fresh' is not a domain: a zone is named by its domain, lowercase labels of letters, digits and '-', at least two, separated by dots: example.com"),
])
def test_a_refusal_is_said_as_the_api_says_it_and_keeps_what_was_typed(lists_page, plural, values, message, field, words):
  opened, expect = lists_page
  page, stand = opened_at(opened, SHORT, plural, held=[forms.refusal(400, "Invalid", message)])
  sheet = forms.create(page)
  fill(sheet, **values)
  forms.save(sheet)
  if field:
    expect(forms.error_of(sheet, field)).to_contain_text(words, ignore_case=True)
    expect(forms.error_of(sheet, field)).to_be_in_viewport()
  else:
    forms.told(expect, sheet, words)
  forms.shot(page, f"refused-{plural}-{field or 'form'}")
  for name, value in values.items():
    expect(sheet.locator(f'[name="{name.replace("_", "-")}"]')).to_have_value(value)
  assert len(stand.sent) == 1


def test_an_edit_with_both_boxes_filled_is_refused_and_nothing_is_written(lists_page):
  opened, expect = lists_page
  page, stand = opened_at(opened, SHORT, "domains/example.com", held=[forms.refusal(400, "Invalid", ONE_SOURCE)])
  before = copy.deepcopy(stand.named("domains", "example.com"))
  sheet = forms.edit(page)
  fill(sheet, nameservers="\n".join(edge.HAND))
  forms.save(sheet)
  asks = page.locator(DIALOG)
  asks.locator("input").fill("example.com")
  asks.locator('[data-act="ok"]').click()
  forms.told(expect, sheet, ONE_SOURCE)
  # What says how to change it is on the form too.
  expect(sheet.locator('[role="alert"]')).to_contain_text(ONE_SOURCE, ignore_case=True)
  expect(sheet.locator('[name="nameservers-from"]')).to_have_value("zone/example.com")
  expect(sheet.locator('[name="nameservers"]')).to_have_value("\n".join(edge.HAND))
  expect(page.locator(".nk-snack")).to_have_count(0)
  # The one request is the one refused, as the person wrote it.
  assert stand.sent == [("domains/example.com", {"spec": {"nameserversFrom": "zone/example.com", "nameservers": edge.HAND, "mandate": "godaddy"}, "mustNotExist": False})]
  assert stand.named("domains", "example.com") == before


def test_a_route_is_made_with_no_endpoint_when_the_list_is_refused(lists_page):
  opened, expect = lists_page
  page, stand = opened_at(opened, PHONE, "routes")
  stand.lists["endpoints"] = forms.refusal(403, "Forbidden", "no")
  sheet = forms.create(page)
  expect(sheet).to_contain_text("You may not see this list: ask an administrator.")
  fill(sheet, name="home", hostname="home.example.com")
  forms.save(sheet)
  expect(sheet).to_have_count(0)
  assert stand.sent[0][1]["spec"] == {"hostname": "home.example.com"}


@pytest.mark.parametrize("plural, values, command", [
  ("domains", {"name": "new.example", "nameservers": "ns1.dns.example\nns2.dns.example"}, "nereus edge apply --from-file new.example.yaml"),
  ("zones", {"name": "fresh.example"}, "nereus edge zone create fresh.example"),
  ("routes", {"name": "home", "hostname": "home.example.com"}, "nereus edge route create home --hostname home.example.com"),
])
def test_the_command_does_what_the_sheet_does(lists_page, plural, values, command):
  opened, expect = lists_page
  page, _ = opened_at(opened, DESKTOP, plural)
  sheet = forms.create(page)
  fill(sheet, **values)
  sheet.locator('[data-act="cli"]').click()
  shown = page.locator(".nk-cli pre")
  # A long command goes on in the next line, after a backslash.
  expect(shown).to_have_text(re.compile(r"^\s*\$ " + r"[\s\\]+".join(re.escape(word) for word in command.split(" ")) + r"\s*$"))
  # Only the one that writes over a name in use says so: a create refuses it, as the sheet does.
  hint, over = page.locator(".nk-cli-hint"), plural == "domains"
  expect(hint).to_have_text("This command replaces one of the same name." if over else "The portal runs the same as this command.")
  page.keyboard.press("Escape")
  sheet.locator('[data-act="yaml"]').click()
  expect(hint).to_have_text("The file the command takes: it replaces one of the same name." if over else "The file the command takes.")
  expect(shown).to_contain_text(f"name: {values['name']}")
  if plural == "domains":
    expect(shown).to_contain_text("kind: Domain")
    expect(shown).to_contain_text("ns1.dns.example")
    expect(shown).to_contain_text("ns2.dns.example")


@pytest.mark.parametrize("start, says", [
  ("domains", ["O próprio domínio, cujo registrador recebe os nameservers abaixo.", "zone/ e o domínio da zone, quando uma zone os dá.", "Dois ou mais, um por linha, quando nenhuma zone os dá."]),
  ("zones", ["O próprio domínio."]),
  ("routes", ["Letras minúsculas, dígitos e '-'.", "Uma route por hostname.", "Só um endpoint publicado responde, e ele não muda depois."]),
])
def test_the_forms_speak_portuguese(lists_page, start, says):
  opened, expect = lists_page
  page, _ = opened_at(opened, PHONE, start)
  edge.in_portuguese(page)
  sheet = forms.create(page)
  expect(sheet.locator(".nk-sheet-title")).to_have_text(f"Criar {start[:-1]}")
  expect(sheet.locator(".nk-field-help")).to_have_text(says)
  forms.shot(page, f"pt-{start}")


def test_the_confirmation_speaks_portuguese(lists_page):
  opened, expect = lists_page
  page, _ = opened_at(opened, PHONE, "domains/example.com")
  edge.in_portuguese(page)
  sheet = forms.edit(page)
  fill(sheet, nameservers_from="", nameservers="\n".join(edge.HAND))
  forms.save(sheet)
  expect(page.locator(f"{DIALOG} .nk-dialog-text")).to_have_text(["O que este domínio serve pode parar de responder.", "Todo endereço deste domínio pode sair da internet."])
