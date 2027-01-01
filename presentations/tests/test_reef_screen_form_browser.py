"""Create and Edit on the one screen of every Reef (#3786, ADR 0022) in the real portal: the scm Reef's Connections and
Mirrors, and a made-up Reef for what no Reef declares yet (once, from, confirm, createWith: command, a choice of another kind), on a
stand-in API that answers can-i and the PUT. What a form must never do comes first: drop a field it does not show, write
over another's change, send twice, lose what was typed. At 390 x 844, 412 x 640 and a desktop. Skips when there is no
browser. NEREUS_SHOTS=<folder> keeps a picture of each form."""
import copy
import importlib.machinery
import importlib.util
import os
import pathlib
import re

import pytest

HERE = pathlib.Path(__file__).resolve().parent


def load(name, path):
  loader = importlib.machinery.SourceFileLoader(name, str(path))
  module = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
  loader.exec_module(module)
  return module


reefs = load("reef_screen_browser", HERE / "test_reef_screen_browser.py")
sheets = load("phone_sheets_browser", HERE / "test_phone_sheets_browser.py")
lists_page = reefs.lists_page
PHONE, SHORT, DESKTOP = reefs.PHONE, reefs.SHORT, reefs.DESKTOP
SIZES = [PHONE, SHORT, DESKTOP]
# What makes one: the shell's +, or the table's button over a table (#4694).
PLUS = "#shell-fab:visible, [data-role='new-create']:visible"
SHEET = "dialog.nk-sheet"
SOURCE = "https://git.example.com/acme/checkout"


def text(en, pt=None):
  return {"en": en, **({"pt-BR": pt} if pt else {})}


ZONES = [{"apiVersion": "edge.getnereus.dev/v1alpha1", "kind": "Zone", "metadata": {"name": name}, "spec": {"note": f"<b>{name}</b>"}, "status": {}} for name in ("example-com", "example-org")]
GATES = [{"apiVersion": "gate.getnereus.dev/v1alpha1", "kind": "Gate", "metadata": {"name": "front", "uid": "uid-front", "namespace": "nereus-gates", "creationTimestamp": "2026-11-20T10:00:00Z"},
          "spec": {"engine": "nats", "zone": "example-com", "servers": ["ns1.example.com", "ns2.example.com"], "methods": ["get"], "port": 80, "tuning": {"kept": [1, 2]}, "mandate": "b"}, "status": {"nereid": "vaulted", "mandate": "b"}}]
GATE = {
  "name": "gate", "icon": "web",
  "screen": {"title": text("Gate"), "kinds": [
    {"kind": "gates", "title": text("Gates"), "one": text("gate"), "command": "gate", "empty": text("A gate opens."), "row": [text("{engine}")],
     "fields": [
       {"id": "engine", "path": ".spec.engine", "label": text("Engine", "Motor"), "options": [{"value": "nats", "label": text("NATS"), "line": text("The usual one")}, {"value": "kafka", "label": text("Kafka")}]},
       {"id": "zone", "path": ".spec.zone", "label": text("Zone", "Zona"), "as": "reference", "to": "edge/zones", "line": text("Where it is")},
       {"id": "endpoint", "path": ".spec.endpoint", "label": text("Endpoint")},
       {"id": "servers", "path": ".spec.servers", "label": text("Nameservers"), "as": "list"},
       {"id": "methods", "path": ".spec.methods", "label": text("Methods"), "options": [{"value": "get", "label": text("Get")}, {"value": "put", "label": text("Put")}]},
       {"id": "port", "path": ".spec.port", "label": text("Port", "Porta")}],
     "form": [
       {"field": "engine", "once": True}, {"field": "zone"}, {"field": "endpoint", "from": {"list": "edge/endpoints", "value": ["reef", "endpoint"], "line": ["nereid"]}},
       {"field": "servers", "confirm": text("What it serves may stop answering.", "O que ele serve pode parar de responder.")}, {"field": "methods"}, {"field": "port"}]},
    {"kind": "secrets", "title": text("Secrets"), "one": text("secret"), "command": "gate secret", "empty": text("A secret is kept."), "row": [text("{keys}")],
     "fields": [{"id": "keys", "path": ".spec.keys", "label": text("Keys")}, {"id": "vault", "path": ".spec.vault", "label": text("Vault")}, {"id": "from-env", "path": ".spec.keys", "label": text("Keys")}],
     "createWith": "command", "form": [{"field": "vault", "example": "default"}, {"field": "from-env"}]}]},
  "kinds": {
    "gates": {"kind": "Gate", "owner": False, "served": True, "apiVersion": "gate.getnereus.dev/v1alpha1", "mandate": True,
              "mandates": [{"name": "a", "nereid": "vaulted", "default": True}, {"name": "b", "nereid": "reference-gate", "default": False}],
              "form": {"engine": {"type": "string", "required": True}, "zone": {"type": "string", "required": True}, "endpoint": {"type": "string", "required": False}, "servers": {"type": "array", "items": "string", "required": False},
                       "methods": {"type": "array", "items": "string", "required": False}, "port": {"type": "integer", "required": False}}},
    "secrets": {"kind": "Secret", "owner": False, "served": True, "mandates": []},
  },
}
EDGE = {"name": "edge", "icon": "public", "screen": {"title": text("Edge"), "kinds": [
  {"kind": "zones", "title": text("Zones"), "one": text("zone"), "command": "edge zone", "empty": text("A zone."), "row": [text("{note}")], "fields": [{"id": "note", "path": ".spec.note", "label": text("Note")}]}]},
  "kinds": {"zones": {"kind": "Zone", "owner": False, "served": True, "mandates": []}}}
ENDPOINTS = [{"reef": "catalog", "endpoint": "web", "nereid": "catalog"}, {"reef": "storage", "endpoint": "s3", "nereid": "seaweedfs"}]


class Api:
  """The API as the screen sees it. may: the verbs can-i allows, or a (status, body) for every question. held: what each PUT
  answers, in order, None for a yes, "abort" for no answer, "taken" for one taken with no answer, a dict for a yes that
  keeps these values of the spec whatever was asked. sent holds the PUTs."""

  def __init__(self, page, may, held=()):
    self.items = {"mirrors": copy.deepcopy(reefs.MIRRORS), "connections": copy.deepcopy(reefs.CONNECTIONS), "gates": copy.deepcopy(GATES), "secrets": [], "zones": copy.deepcopy(ZONES)}
    for each in [*self.items["mirrors"], *self.items["connections"]]:
      each["metadata"].setdefault("uid", f"uid-{each['metadata']['name']}")
    self.may, self.held, self.lists = may, list(held), {}
    self.asked, self.sent, self.marks, self.waiting, self.hold = [], [], [], [], False
    page.route("**/v1/authorization/can-i", self.can_i)
    page.route(re.compile(r"/v1/(scm|gate|edge)/(\w+)(/[^/?]+)?(\?create=true)?$"), self.answer)

  def can_i(self, route):
    question = route.request.post_data_json
    self.asked.append(question)
    status, body = self.may if self.may and isinstance(self.may[0], int) else (200, {"allowed": question["verb"] in self.may})
    route.fulfill(status=status, json=body)

  def answer(self, route):
    _, plural, name = re.search(r"/v1/(scm|gate|edge)/(\w+)(?:/([^/?]+))?(?:\?create=true)?$", route.request.url).groups()
    if route.request.method != "PUT":
      status, body = self.lists.get(plural) or (200, {"items": ENDPOINTS if plural == "endpoints" else self.items[plural]})
      route.fulfill(status=status, json=body)
      return
    self.sent.append((f"{plural}/{name}", route.request.post_data_json))
    # A create says so in its body and in its address, and an edit that it is none: a route of the API reads one alone, and one
    # takes a body that says neither for a create.
    self.marks.append((route.request.url.endswith("?create=true"), route.request.post_data_json.get("mustNotExist")))
    if self.hold:
      self.waiting.append((route, plural, name))
    else:
      self.put(route, plural, name)

  def put(self, route, plural, name):
    held = self.held.pop(0) if self.held else None
    if isinstance(held, tuple):
      route.fulfill(status=held[0], json=held[1])
    elif held == "abort":
      route.abort()
    else:
      found = self.written(plural, name, {**route.request.post_data_json["spec"], **(held if isinstance(held, dict) else {})})
      if held == "taken":
        route.abort()
      else:
        route.fulfill(status=200, json={"result": "created", "existed": False, "object": found})

  def written(self, plural, name, spec):
    had = self.named(plural, name)
    found = {**(had or {"apiVersion": "scm.getnereus.dev/v1alpha1", "kind": plural[:-1].capitalize(), "metadata": {"name": name, "uid": f"uid-{name}", "creationTimestamp": "2026-12-24T10:00:00Z"}, "status": {}}), "spec": spec}
    self.items[plural] = [each for each in self.items[plural] if each["metadata"]["name"] != name] + [found]
    return found

  def named(self, plural, name):
    return next((each for each in self.items[plural] if each["metadata"]["name"] == name), None)


def refusal(status, code, message):
  return status, {"error": {"code": code, "message": message}}


def opened_at(opened, size, start="#/scm/mirrors", may=("create", "apply"), screen=None, more=(GATE, EDGE), **api):
  page = opened(size, "light", api=reefs.api(screen=screen or reefs.SCREEN, more=more))
  page.locator('#tabs [data-tab="scm"]').wait_for(state="attached")
  stand = Api(page, may, **api)
  page.evaluate("(hash) => { location.hash = hash; }", start)
  page.locator("nereus-reef-screen:visible .nk-split:not([data-loading])").wait_for()
  page.locator('nereus-reef-screen:visible[data-can-delete="known"]').wait_for()
  return page, stand


def create(page):
  page.locator(PLUS).click()
  return page.locator(SHEET)


def edit(page):
  """Presses the item's Edit, from its bar, the shell's over a table, or from its More. An item in tabs (#4867) has it in its own header."""
  bar = page.locator("nereus-reef-screen:visible .nk-split:not([data-list='table']) .nk-item-bar, #shell-commands:visible")
  own = page.locator("nereus-reef-screen:visible .nk-itab-head")
  bar.or_(own).locator("visible=true").first.wait_for()
  if own.count():
    own.locator('[data-act="edit"]').click()
    return page.locator(SHEET)
  button = bar.locator('[data-act="edit"]')
  button.wait_for(state="attached")
  if button.get_attribute("data-away") is None:
    button.click()
  else:
    bar.locator(".nk-item-more").click()
    page.locator('.nk-menu [role="menuitem"]', has_text=re.compile("^Edit(ar)?$")).click()
  return page.locator(SHEET)


def save(sheet):
  sheet.locator('.nk-sheet-actions [data-act="ok"]').click()


def red(expect, sheet, title, why=None):
  """The outcome that fills the sheet when a write was not done, or nobody knows (#4473)."""
  found = sheet.locator('.nk-outcome[data-kind="failed"]:not([data-growing])')
  expect(found).to_have_accessible_name(title)
  if why:
    expect(found.locator(".nk-outcome-why p").first).to_have_text(why)
  return found


def back(expect, found):
  found.locator('[data-act="form"]').click()
  expect(found).to_have_count(0)


def told(expect, sheet, words):
  """Why the red says that nothing was done, the form back after it."""
  found = sheet.locator('.nk-outcome[data-kind="failed"]:not([data-growing])')
  why = found.locator(".nk-outcome-why p").first
  expect(why).to_contain_text(words, ignore_case=True)
  expect(why).to_be_in_viewport()
  back(expect, found)


def error_of(sheet, name):
  return sheet.locator(".nk-field", has=sheet.page.locator(f'[name="{name}"]')).locator(".nk-field-error")


def shot(page, name):
  if os.environ.get("NEREUS_SHOTS"):
    page.wait_for_timeout(400)
    page.screenshot(path=str(pathlib.Path(os.environ["NEREUS_SHOTS"]) / f"{name}.png"))


def fits(page, expect, sheet):
  """In the window with its buttons in view, nothing wider than it, every field 44 px tall and on a phone every button too, and its last piece reached."""
  for button in sheet.locator(".nk-sheet-actions button").all():
    expect(button).to_be_in_viewport(ratio=1)
  wrong = sheet.evaluate("""(box) => {
    const body = box.querySelector(".nk-sheet-body"), found = [];
    if (body.scrollWidth > body.clientWidth + 1) found.push(`wide ${body.scrollWidth} > ${body.clientWidth}`);
    for (const each of box.querySelectorAll("input, textarea, [role=radio]")) if (each.getClientRects().length && each.getBoundingClientRect().height < 44) found.push(each.outerHTML.slice(0, 80));
    for (const each of box.querySelectorAll("button")) {
      const tall = each.getBoundingClientRect().height;
      if (innerWidth < 600 && each.getClientRects().length && tall < 44) found.push(`${tall} ${each.outerHTML.slice(0, 80)}`);
    }
    return found;
  }""")
  assert wrong == []
  last = sheet.locator('.nk-sheet-body [data-act="cli"]')
  last.scroll_into_view_if_needed()
  expect(last).to_be_in_viewport(ratio=1)


@pytest.mark.parametrize("size", SIZES)
def test_a_mirror_is_created_from_the_plus_and_opens(lists_page, size):
  opened, expect = lists_page
  page, stand = opened_at(opened, size)
  expect(page.locator("#shell-fab")).to_have_attribute("aria-label", "New mirror")
  sheet = create(page)
  expect(sheet.locator(".nk-sheet-title")).to_have_text("New mirror")
  expect(sheet.locator(".nk-field-label")).to_have_text(["Name", "Source", "Pulled every"])
  expect(sheet.locator('[name="name"]')).to_be_focused()
  fits(page, expect, sheet)
  sheet.locator('[name="name"]').fill("checkout")
  sheet.locator('[name="from"]').fill(f"  {SOURCE} ")
  shot(page, f"create-{size[0]}x{size[1]}")
  save(sheet)
  expect(sheet).to_have_count(0)
  assert stand.sent == [("mirrors/checkout", {"spec": {"from": SOURCE}, "mustNotExist": True})]
  assert stand.marks == [(True, True)]
  expect(page.locator(".nk-outcome-said")).to_contain_text("checkout created")
  expect(page.locator("nereus-reef-screen .nk-item-title")).to_contain_text("checkout")
  expect(page).to_have_url(re.compile("#/scm/mirrors/checkout$"))
  assert {"verb": "create", "reef": "scm", "kinds": "mirrors"} in stand.asked


@pytest.mark.parametrize("size", SIZES)
def test_an_edit_sends_the_spec_with_what_the_form_does_not_show(lists_page, size):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, "#/scm/mirrors/billing")
  stand.named("mirrors", "billing")["spec"].update({"mandate": "forgejo", "later": {"depth": [1, 2]}})
  page.evaluate("document.querySelector('nereus-reef-screen').refresh()")
  sheet = edit(page)
  expect(sheet.locator(".nk-sheet-title")).to_have_text("Edit billing")
  expect(sheet.locator('[name="name"]')).to_have_attribute("readonly", "")
  expect(sheet.locator('[name="interval"]')).to_have_value("15m")
  fits(page, expect, sheet)
  sheet.locator('[name="interval"]').fill("1h")
  shot(page, f"edit-{size[0]}x{size[1]}")
  save(sheet)
  expect(sheet).to_have_count(0)
  assert stand.sent == [("mirrors/billing", {"spec": {"from": "https://git.example.com/acme/billing.git", "interval": "1h", "mandate": "forgejo", "later": {"depth": [1, 2]}}, "mustNotExist": False})]
  assert stand.marks == [(False, False)]
  expect(page.locator(".nk-outcome-said")).to_contain_text("billing saved")
  expect(page.locator("nereus-reef-screen .nk-about dd").nth(2)).to_have_text("1h")


def holds_together(page):
  """The phone-sheets guideline (#3517), measured as every other sheet of the portal (test_phone_sheets_browser.py)."""
  sheets.settled(page, sheets.baseline.sheet_offenders)
  sheets.settled(page, sheets.in_view)
  sheets.keyboard(page)
  sheets.settled(page, sheets.in_view)
  sheets.settled(page, sheets.baseline.sheet_offenders)
  sheets.settled(page, lambda each: each.evaluate(sheets.ROOM))


@pytest.mark.parametrize("start, opener", [("#/scm/mirrors", create), ("#/scm/mirrors/billing", edit), ("#/gate/gates", create), ("#/gate/gates/front", edit)])
def test_a_form_holds_together_on_a_phone_and_keeps_its_actions_over_the_keyboard(lists_page, start, opener):
  opened, expect = lists_page
  page, _ = opened_at(opened, PHONE, start)
  sheet = opener(page)
  expect(sheet).to_be_visible()
  holds_together(page)


def test_an_emptied_box_leaves_its_field_out_and_an_unchanged_form_sends_nothing(lists_page):
  opened, expect = lists_page
  page, stand = opened_at(opened, DESKTOP, "#/scm/mirrors/billing")
  sheet = edit(page)
  save(sheet)
  expect(sheet).to_have_count(0)
  expect(page.locator(".nk-snack")).to_contain_text("Nothing changed")
  assert stand.sent == []
  expect(page.locator('nereus-reef-screen [data-act="edit"]')).to_be_focused()
  sheet = edit(page)
  sheet.locator('[name="interval"]').fill("")
  save(sheet)
  expect(sheet).to_have_count(0)
  assert stand.sent == [("mirrors/billing", {"spec": {"from": "https://git.example.com/acme/billing.git"}, "mustNotExist": False})]


def test_save_pressed_many_times_sends_one_request(lists_page):
  opened, expect = lists_page
  page, stand = opened_at(opened, DESKTOP)
  sheet = create(page)
  stand.hold = True
  sheet.locator('[name="name"]').fill("checkout")
  sheet.locator('[name="from"]').fill(SOURCE)
  sheet.evaluate("(box) => { const ok = box.querySelector('[data-act=ok]'); ok.click(); ok.click(); ok.click(); }")
  expect(sheet.locator('[data-act="ok"]')).to_have_attribute("aria-busy", "true")
  page.keyboard.press("Escape")
  expect(sheet).to_be_visible()
  page.wait_for_timeout(200)
  assert len(stand.sent) == len(stand.waiting) == 1
  stand.hold = False
  stand.put(*stand.waiting[0])
  expect(sheet).to_have_count(0)
  assert len(stand.sent) == 1


@pytest.mark.parametrize("size", [PHONE, DESKTOP])
def test_what_is_missing_or_wrong_is_said_at_its_field_and_nothing_is_sent(lists_page, size):
  opened, expect = lists_page
  page, stand = opened_at(opened, size)
  sheet = create(page)
  save(sheet)
  expect(error_of(sheet, "name")).to_have_text("Name is required.")
  expect(error_of(sheet, "from")).to_have_text("Source is required.")
  expect(sheet.locator('[name="name"]')).to_be_focused()
  for name in ("../me", "Checkout", "a/b", "a b", "-a"):
    sheet.locator('[name="name"]').fill(name)
    save(sheet)
    expect(error_of(sheet, "name")).to_have_text("A name takes lowercase letters, digits and '-'.")
  assert stand.sent == []


@pytest.mark.parametrize("answer, field, words", [
  (refusal(400, "Invalid", "--from takes the address Git clones the repository from: http(s)://<host>/<owner>/<repository>, with no user, query or path beyond it"), "from",
   "Source takes the address Git clones the repository from: http(s)://<host>/<owner>/<repository>, with no user, query or path beyond it"),
  (refusal(400, "Invalid", "--interval takes minutes or hours, 1m at least (10m, 1h), not '3'"), "interval", "Pulled every takes minutes or hours, 1m at least (10m, 1h), not '3'"),
  (refusal(422, "Invalid", 'Mirror "checkout" is invalid: spec.interval: no'), "interval", 'Mirror "checkout" is invalid: spec.interval: no'),
  (refusal(400, "Invalid", "'check.out' is not a valid mirror name: lowercase letters, digits and '-'"), "name", "'check.out' is not a valid mirror name: lowercase letters, digits and '-'"),
  (refusal(409, "AlreadyExists", "scm/mirrors/checkout already exists: see 'nereus scm mirror get checkout', or delete it first"), "name", "This name is taken: choose another."),
])
def test_a_refusal_sits_at_the_field_it_names_and_keeps_what_was_typed(lists_page, answer, field, words):
  opened, expect = lists_page
  page, stand = opened_at(opened, PHONE, held=[answer])
  sheet = create(page)
  for name, value in {"name": "checkout", "from": SOURCE, "interval": "3"}.items():
    sheet.locator(f'[name="{name}"]').fill(value)
  save(sheet)
  expect(error_of(sheet, field)).to_have_text(words)
  expect(sheet.locator(f'[name="{field}"]')).to_be_focused()
  expect(sheet.locator(".nk-field[data-invalid]")).to_have_count(1)
  expect(sheet.locator('[role="alert"]')).to_be_hidden()
  shot(page, f"refusal-{field}")
  for name, value in {"name": "checkout", "from": SOURCE, "interval": "3"}.items():
    expect(sheet.locator(f'[name="{name}"]')).to_have_value(value)
  save(sheet)
  expect(sheet).to_have_count(0)
  assert len(stand.sent) == 2


@pytest.mark.parametrize("answer, words", [
  (refusal(409, "DefaultExists", "scm/connections/example is the reef's default already: one in the reef. Nothing was changed."), "scm/connections/example is the reef's default already: one in the reef."),
  (refusal(403, "Forbidden", "user ana may not create scm/connections"), "You may not do this: ask an administrator."),
  (refusal(422, "Odd", "The namespace nereus-scm refused it."), "The API refused it."),
  (refusal(503, "Unavailable", "the cluster did not answer"), "The API failed."),
])
def test_a_refusal_that_names_no_field_is_the_red_of_the_form(lists_page, answer, words):
  opened, expect = lists_page
  page, stand = opened_at(opened, SHORT, "#/scm/connections", held=[answer])
  sheet = create(page)
  sheet.locator('[name="name"]').fill("labs-two")
  sheet.locator('[name="org"]').fill("example-labs")
  sheet.get_by_role("radio", name="Yes").click()
  save(sheet)
  # A failure of the API's own may have been taken.
  found = red(expect, sheet, "labs-two may not have been created" if answer[0] == 503 else "labs-two was not created", words)
  shot(page, "refusal")
  back(expect, found)
  expect(sheet.locator('[name="org"]')).to_have_value("example-labs")
  expect(sheet.get_by_role("radio", name="Yes")).to_have_attribute("aria-checked", "true")
  assert stand.sent == [("connections/labs-two", {"spec": {"org": "example-labs", "default": True}, "mustNotExist": True})]


@pytest.mark.parametrize("lang, words", [("en", "The API kept its own value of Default."), ("pt-BR", "A API manteve o valor dela em Padrão.")])
def test_a_value_the_api_kept_is_said_and_never_saved(lists_page, lang, words):
  """The only default of the scm Reef stays the default (scm_service.default_of): the answer is a yes that holds another value."""
  opened, expect = lists_page
  page, stand = opened_at(opened, PHONE, "#/scm/connections/example", held=[{"default": True}])
  page.evaluate("(lang) => document.querySelectorAll('nereus-reef-screen').forEach((each) => { each.lang = lang; })", lang)
  yes, no = ("Sim", "Não") if lang == "pt-BR" else ("Yes", "No")
  sheet = edit(page)
  sheet.locator('[name="org"]').fill("example-labs")
  sheet.get_by_role("radio", name=re.compile(f"^{no}")).click()
  save(sheet)
  expect(sheet.locator('[role="alert"]')).to_have_text(words)
  expect(sheet.locator('[role="alert"]')).to_be_in_viewport()
  shot(page, f"kept-{lang}")
  # The form shows the object as it is now, so what is seen is true.
  expect(sheet.get_by_role("radio", name=re.compile(f"^{yes}"))).to_have_attribute("aria-checked", "true")
  expect(sheet.locator('[name="org"]')).to_have_value("example-labs")
  expect(page.locator(".nk-snack")).to_have_count(0)
  assert len(stand.sent) == 1
  # Nothing more to change: it closes, with nothing sent and nothing called saved; the item shows what was written.
  save(sheet)
  expect(sheet).to_have_count(0)
  expect(page.locator("nereus-reef-screen .nk-about dd").filter(has_text="example-labs")).to_have_count(1)
  expect(page.locator(".nk-snack")).to_have_count(0)
  assert len(stand.sent) == 1


def test_a_form_goes_on_after_the_api_kept_a_value(lists_page):
  opened, expect = lists_page
  page, stand = opened_at(opened, DESKTOP, "#/scm/connections/example", held=[{"default": True}])
  sheet = edit(page)
  sheet.get_by_role("radio", name=re.compile("^No")).click()
  save(sheet)
  expect(sheet.locator('[role="alert"]')).to_have_text("The API kept its own value of Default.")
  sheet.locator('[name="org"]').fill("example-labs")
  save(sheet)
  expect(sheet).to_have_count(0)
  expect(page.locator(".nk-outcome-said")).to_contain_text("example saved")
  assert [each["spec"]["org"] for _, each in stand.sent] == [stand.sent[0][1]["spec"]["org"], "example-labs"]


@pytest.mark.parametrize("out", ["ok", "close"])
def test_a_create_whose_answer_holds_another_value_says_so_and_is_made_once(lists_page, out):
  opened, expect = lists_page
  page, stand = opened_at(opened, PHONE, held=[{"interval": "5m"}])
  sheet = create(page)
  for name, value in {"name": "checkout", "from": SOURCE, "interval": "1h"}.items():
    sheet.locator(f'[name="{name}"]').fill(value)
  save(sheet)
  expect(sheet.locator('[role="alert"]')).to_have_text("The API created it with its own value of Pulled every.")
  shot(page, "kept-create")
  # It is made: what it holds is read here, and changed from its own Edit.
  for name, value in {"name": "checkout", "from": SOURCE, "interval": "5m"}.items():
    expect(sheet.locator(f'[name="{name}"]')).to_have_value(value)
    expect(sheet.locator(f'[name="{name}"]')).to_have_attribute("readonly", "")
  expect(sheet.locator(".nk-sheet-actions button:visible")).to_have_text(["Close"])
  fits(page, expect, sheet)
  sheet.locator(f'[data-act="{out}"]').click()
  expect(sheet).to_have_count(0)
  expect(page).to_have_url(re.compile("#/scm/mirrors/checkout$"))
  expect(page.locator(".nk-snack")).to_have_count(0)
  assert len(stand.sent) == 1


def test_after_a_lost_answer_an_object_the_list_had_is_not_taken_for_the_one_sent(lists_page):
  """billing was there when the form opened, and holds all that was typed: the API says that the name is taken."""
  opened, expect = lists_page
  page, stand = opened_at(opened, DESKTOP, held=("abort", refusal(409, "AlreadyExists", "scm/mirrors/billing already exists")))
  sheet = create(page)
  sheet.locator('[name="name"]').fill("billing")
  sheet.locator('[name="from"]').fill(stand.named("mirrors", "billing")["spec"]["from"])
  save(sheet)
  red(expect, sheet, "billing may not have been created").locator('[data-act="again"]').click()
  expect(error_of(sheet, "name")).to_have_text("This name is taken: choose another.")
  assert len(stand.sent) == 2


@pytest.mark.parametrize("held, sent", [("taken", 1), ("abort", 2)])
def test_a_create_with_no_answer_is_never_made_twice(lists_page, held, sent):
  opened, expect = lists_page
  page, stand = opened_at(opened, DESKTOP, held=[held])
  sheet = create(page)
  sheet.locator('[name="name"]').fill("checkout")
  sheet.locator('[name="from"]').fill(SOURCE)
  save(sheet)
  found = red(expect, sheet, "checkout may not have been created", "The API could not be reached: check the connection.")
  expect(sheet.locator('[name="from"]')).to_have_value(SOURCE)
  found.locator('[data-act="again"]').click()
  expect(sheet).to_have_count(0)
  expect(page.locator(".nk-outcome-said")).to_contain_text("checkout created")
  assert len(stand.sent) == sent


def test_a_change_made_meanwhile_is_said_and_never_written_over(lists_page):
  opened, expect = lists_page
  page, stand = opened_at(opened, DESKTOP, "#/scm/mirrors/billing")
  sheet = edit(page)
  sheet.locator('[name="interval"]').fill("1h")
  stand.named("mirrors", "billing")["spec"] = {"from": "https://git.example.com/acme/moved.git", "interval": "30m", "later": True}
  save(sheet)
  expect(sheet.locator('[role="alert"]')).to_have_text("It changed meanwhile: check it and save again.")
  assert stand.sent == []
  # What the person did not touch shows the change; what they typed stays.
  expect(sheet.locator('[name="from"]')).to_have_value("https://git.example.com/acme/moved.git")
  expect(sheet.locator('[name="interval"]')).to_have_value("1h")
  save(sheet)
  expect(sheet).to_have_count(0)
  assert stand.sent == [("mirrors/billing", {"spec": {"from": "https://git.example.com/acme/moved.git", "interval": "1h", "later": True}, "mustNotExist": False})]


def test_a_new_status_is_no_change_of_the_object(lists_page):
  opened, expect = lists_page
  page, stand = opened_at(opened, DESKTOP, "#/scm/mirrors/billing")
  sheet = edit(page)
  sheet.locator('[name="interval"]').fill("1h")
  stand.named("mirrors", "billing")["metadata"]["resourceVersion"] = "99"
  stand.named("mirrors", "billing")["status"]["lastSync"] = "2026-12-24T20:21:00Z"
  save(sheet)
  expect(sheet).to_have_count(0)
  assert len(stand.sent) == 1


@pytest.mark.parametrize("how", ["deleted", "made-again", "going", "unread"])
def test_an_object_gone_meanwhile_is_not_made_by_an_edit(lists_page, how):
  opened, expect = lists_page
  page, stand = opened_at(opened, DESKTOP, "#/scm/mirrors/billing")
  sheet = edit(page)
  sheet.locator('[name="interval"]').fill("1h")
  found = stand.named("mirrors", "billing")
  if how == "deleted":
    stand.items["mirrors"].remove(found)
  elif how == "made-again":
    found["metadata"]["uid"] = "uid-other"
  elif how == "going":
    found["metadata"]["deletionTimestamp"] = "2026-12-24T10:00:00Z"
  else:
    stand.lists["mirrors"] = refusal(503, "Unavailable", "no")
  save(sheet)
  back(expect, red(expect, sheet, "billing was not saved", "The API could not check it: try again." if how == "unread" else "billing was deleted meanwhile."))
  expect(sheet.locator('[name="interval"]')).to_have_value("1h")
  assert stand.sent == []


@pytest.mark.parametrize("may", [(), (404, {}), (503, {})])
def test_who_may_not_write_gets_no_create_and_no_edit(lists_page, may):
  opened, expect = lists_page
  page, stand = opened_at(opened, DESKTOP, "#/scm/mirrors/billing", may=may)
  assert {each["verb"] for each in stand.asked} == {"create", "apply", "delete"}
  expect(page.locator(".nk-fab:visible")).to_have_count(0)
  expect(page.locator('nereus-reef-screen [data-act="edit"]')).to_have_count(0)


def test_each_right_draws_its_own(lists_page):
  opened, expect = lists_page
  page, _ = opened_at(opened, DESKTOP, "#/scm/mirrors/billing", may=("apply",))
  expect(page.locator('nereus-reef-screen [data-act="edit"]')).to_be_visible()
  expect(page.locator(".nk-fab:visible")).to_have_count(0)


def test_edit_sits_before_delete_in_the_item_s_bar(lists_page):
  opened, expect = lists_page
  page, _ = opened_at(opened, DESKTOP, "#/scm/mirrors/billing", may=("apply", "delete"))
  expect(page.locator("nereus-reef-screen .nk-item-bar .nk-bar-button:visible")).to_have_text(["Edit", "Delete", "Show YAML", "Command", "Close"])


@pytest.mark.parametrize("named", [False, True])
def test_a_kind_whose_owner_the_api_writes_is_created_and_one_a_person_gives_waits_for_a_place(lists_page, named):
  """Its form names no owner: no line of it, none sent, and can-i is asked at the installation. named: the bar has no
  Organization here, so there is no place to make one and nothing is asked (test_reef_rooms_screen_browser.py has one)."""
  gate = copy.deepcopy(GATE)
  gate["kinds"]["gates"]["owner"] = True
  if named:
    gate["screen"]["kinds"][0]["form"].insert(0, {"field": "owner"})
  opened, expect = lists_page
  page, stand = opened_at(opened, DESKTOP, "#/gate/gates/front", more=(gate, EDGE))
  expect(page.locator('nereus-reef-screen [data-act="edit"]')).to_be_visible()
  if named:
    expect(page.locator(".nk-fab:visible")).to_have_count(0)
    assert not [each for each in stand.asked if each["verb"] == "create" and each["reef"] == "gate"]
    return
  assert {"verb": "create", "reef": "gate", "kinds": "gates"} in stand.asked
  sheet = create(page)
  expect(sheet.locator('[name="owner"]')).to_have_count(0)
  sheet.locator('[name="name"]').fill("back")
  sheet.locator('[role=radio][data-value="kafka"]').click()
  sheet.locator('[role=radio][data-value="example-org"]').click()
  save(sheet)
  expect(sheet).to_have_count(0)
  [(at, body)] = stand.sent
  assert at == "gates/back" and "owner" not in body["spec"] and stand.marks == [(True, True)]


def test_an_older_contract_with_no_form_is_as_it_was(lists_page):
  opened, expect = lists_page
  screen = copy.deepcopy(reefs.SCREEN)
  for kind in screen["kinds"]:
    del kind["form"]
  page, stand = opened_at(opened, DESKTOP, "#/scm/mirrors/billing", screen=screen)
  expect(page.locator(".nk-fab:visible")).to_have_count(0)
  expect(page.locator('nereus-reef-screen [data-act="edit"]')).to_have_count(0)
  assert {each["verb"] for each in stand.asked} == {"delete"}


def test_the_file_and_the_command_say_what_the_form_does(lists_page):
  opened, expect = lists_page
  page, _ = opened_at(opened, DESKTOP, "#/scm/mirrors/billing")
  sheet = create(page)
  sheet.locator('[name="name"]').fill("checkout")
  sheet.locator('[name="from"]').fill(f"{SOURCE}'; id")
  sheet.locator('[data-act="cli"]').click()
  expect(page.locator(".nk-cli pre")).to_contain_text("nereus scm mirror create checkout")
  expect(page.locator(".nk-cli pre")).to_contain_text(f"--from '{SOURCE}'\\''; id'")
  page.keyboard.press("Escape")
  expect(sheet).to_be_visible()
  sheet.locator('[data-act="yaml"]').click()
  expect(page.locator(".nk-cli pre")).to_contain_text("kind: Mirror")
  page.keyboard.press("Escape")
  page.keyboard.press("Escape")
  expect(sheet).to_have_count(0)
  sheet = edit(page)
  sheet.locator('[data-act="cli"]').click()
  expect(page.locator(".nk-cli pre")).to_have_text(re.compile(r"nereus scm apply \\\s+--from-file billing\.yaml"))


# ---- What no Reef declares yet.

@pytest.mark.parametrize("size", SIZES)
def test_a_choice_of_another_kind_or_list_is_exact_and_the_mandate_is_asked_when_there_are_two(lists_page, size):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, "#/gate/gates")
  sheet = create(page)
  expect(sheet.get_by_role("radiogroup", name="Zone").get_by_role("radio")).to_have_text(["example-com<b>example-com</b>", "example-org<b>example-org</b>"])
  expect(sheet.get_by_role("radiogroup", name="Endpoint").get_by_role("radio")).to_have_text(["None", "catalog/webcatalog", "storage/s3seaweedfs"])
  expect(sheet.get_by_role("radiogroup", name="Mandate").get_by_role("radio")).to_have_text(["aLooked after by vaulted, the default", "bLooked after by reference-gate"])
  fits(page, expect, sheet)
  sheet.locator('[name="name"]').fill("back")
  save(sheet)
  expect(sheet.locator(".nk-field-error:visible")).to_have_text(["Engine is required.", "Zone is required."])
  assert stand.sent == []
  sheet.get_by_role("radio", name="Kafka").click()
  sheet.get_by_role("radio", name="example-org").click()
  sheet.get_by_role("radio", name="storage/s3").click()
  sheet.locator('[name="servers"]').fill("ns1.example.com\n\n ns2.example.com ")
  sheet.get_by_role("button", name="Put").click()
  sheet.locator('[name="port"]').fill("8080")
  save(sheet)
  expect(sheet).to_have_count(0)
  assert stand.sent == [("gates/back", {"spec": {"engine": "kafka", "zone": "example-org", "endpoint": "storage/s3", "servers": ["ns1.example.com", "ns2.example.com"], "methods": ["put"], "port": 8080, "mandate": "a"}, "mustNotExist": True})]


def test_the_one_mandate_there_is_when_no_default_is_shown_and_written(lists_page):
  opened, expect = lists_page
  gate = copy.deepcopy(GATE)
  gate["kinds"]["gates"]["mandates"] = [{"name": "b", "nereid": "reference-gate", "default": False}]
  page, stand = opened_at(opened, PHONE, "#/gate/gates", more=(gate, EDGE), held=[refusal(422, "NotServed", "--mandate takes a Mandate that serves gates")])
  sheet = create(page)
  expect(sheet.locator('input[name="mandate"]')).to_have_value("b")
  expect(sheet.locator('input[name="mandate"]')).to_have_attribute("readonly", "")
  fits(page, expect, sheet)
  sheet.locator('[name="name"]').fill("back")
  sheet.get_by_role("radio", name="Kafka").click()
  sheet.get_by_role("radio", name="example-org").click()
  save(sheet)
  expect(error_of(sheet, "mandate")).to_have_text("Mandate takes a Mandate that serves gates")
  save(sheet)
  expect(sheet).to_have_count(0)
  assert [each["spec"]["mandate"] for _, each in stand.sent] == ["b", "b"]


@pytest.mark.parametrize("size", SIZES)
def test_an_edit_locks_what_is_written_once_and_asks_the_name_for_what_it_confirms(lists_page, size):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, "#/gate/gates/front")
  sheet = edit(page)
  for name, value in {"name": "front", "engine": "NATS", "mandate": "b"}.items():
    expect(sheet.locator(f'input[name="{name}"]')).to_have_attribute("readonly", "")
    expect(sheet.locator(f'input[name="{name}"]')).to_have_value(value)
  expect(sheet.get_by_role("radio", name="example-com")).to_have_attribute("aria-checked", "true")
  expect(sheet).not_to_contain_text("nereus-gates")
  sheet.locator('[name="servers"]').fill("ns9.example.com")
  save(sheet)
  asks = page.locator("dialog.nk-dialog")
  expect(asks.locator(".nk-dialog-title")).to_have_text("Change front?")
  expect(asks.locator(".nk-dialog-text")).to_have_text("What it serves may stop answering.")
  expect(asks.locator('[data-act="ok"]')).to_be_disabled()
  for button in asks.locator(".nk-dialog-actions button").all():
    expect(button).to_be_in_viewport(ratio=1)
  shot(page, f"confirm-{size[0]}x{size[1]}")
  page.keyboard.press("Escape")
  expect(asks).to_have_count(0)
  expect(sheet.locator('[name="servers"]')).to_have_value("ns9.example.com")
  assert stand.sent == []
  save(sheet)
  asks.locator("input").fill("front")
  asks.locator('[data-act="ok"]').click()
  expect(sheet).to_have_count(0)
  assert stand.sent == [("gates/front", {"spec": {**GATES[0]["spec"], "servers": ["ns9.example.com"]}, "mustNotExist": False})]


def test_a_change_of_another_field_asks_for_no_name(lists_page):
  opened, expect = lists_page
  page, stand = opened_at(opened, DESKTOP, "#/gate/gates/front")
  sheet = edit(page)
  sheet.locator('[name="port"]').fill("81")
  save(sheet)
  expect(sheet).to_have_count(0)
  assert stand.sent[0][1]["spec"] == {**GATES[0]["spec"], "port": 81}


@pytest.mark.parametrize("status, words", [(503, "The list could not be read."), (403, "You may not see this list: ask an administrator.")])
def test_a_list_not_read_is_said_and_the_value_there_is_stays(lists_page, status, words):
  opened, expect = lists_page
  page, stand = opened_at(opened, PHONE, "#/gate/gates/front")
  stand.lists["zones"] = refusal(status, "X", "no")
  sheet = edit(page)
  zone = sheet.locator(".nk-field", has=page.get_by_role("radiogroup", name="Zone"))
  expect(zone.get_by_role("status")).to_contain_text(words)
  expect(zone.get_by_role("radio")).to_have_text(["example-comThe one it has now"])
  expect(zone.get_by_role("radio")).to_have_attribute("aria-checked", "true")
  expect(zone.get_by_role("button", name="Try again")).to_have_count(1 if status == 503 else 0)
  if status == 503:
    del stand.lists["zones"]
    zone.get_by_role("button", name="Try again").click()
    expect(zone.get_by_role("radio")).to_have_count(2)
  sheet.locator('[name="port"]').fill("81")
  save(sheet)
  expect(sheet).to_have_count(0)
  assert stand.sent[0][1]["spec"]["zone"] == "example-com"


def test_a_long_list_has_a_filter_and_the_arrows_choose(lists_page):
  opened, expect = lists_page
  page, stand = opened_at(opened, DESKTOP, "#/gate/gates")
  stand.items["zones"] = [{"metadata": {"name": f"zone-{index:03}"}, "spec": {}} for index in range(130)]
  sheet = create(page)
  zone = sheet.locator(".nk-field", has=page.get_by_role("radiogroup", name="Zone"))
  expect(zone.get_by_role("radio")).to_have_count(100)
  expect(zone.get_by_role("status")).to_have_text("And 30 more: filter them.")
  zone.get_by_role("searchbox", name="Filter Zone").fill("zone-12")
  expect(zone.get_by_role("radio")).to_have_count(10)
  zone.get_by_role("radio").first.focus()
  page.keyboard.press("ArrowDown")
  expect(zone.get_by_role("radio", name="zone-121")).to_be_focused()
  expect(zone.get_by_role("radio", name="zone-121")).to_have_attribute("aria-checked", "true")


def test_the_value_an_object_has_is_drawn_in_a_list_too_long_to_draw(lists_page):
  opened, expect = lists_page
  page, stand = opened_at(opened, DESKTOP, "#/gate/gates/front")
  stand.items["zones"] = [{"metadata": {"name": f"zone-{index:03}"}, "spec": {"note": "far"}} for index in range(160)]
  stand.named("gates", "front")["spec"]["zone"] = "zone-150"
  page.evaluate("document.querySelector('nereus-reef-screen').refresh()")
  expect(page.locator("nereus-reef-screen .nk-about")).to_contain_text("zone-150")
  sheet = edit(page)
  zone = sheet.locator(".nk-field", has=page.get_by_role("radiogroup", name="Zone"))
  # Listed, so it says its own line and not that it is out of the list.
  expect(zone.locator('[aria-checked="true"]')).to_have_text("zone-150far")
  expect(zone.locator('[tabindex="0"]')).to_have_text("zone-150far")
  expect(zone.get_by_role("status")).to_have_text("And 59 more: filter them.")
  zone.locator('[tabindex="0"]').focus()
  page.keyboard.press("ArrowDown")
  expect(zone.locator('[aria-checked="true"]')).to_have_text("zone-000far")
  page.keyboard.press("ArrowUp")
  expect(zone.locator('[aria-checked="true"]')).to_have_text("zone-150far")


@pytest.mark.parametrize("size", [PHONE, DESKTOP])
def test_a_kind_made_by_a_command_shows_it_and_asks_for_nothing(lists_page, size):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, "#/gate/secrets")
  page.locator("#shell-fab").click()
  modal = page.locator("dialog.nk-cli")
  expect(modal.locator("pre")).to_contain_text("nereus gate secret create <name>")
  expect(modal.locator("pre")).to_contain_text("--from-env <from-env>")
  expect(modal).to_contain_text("Run it in your terminal: the portal never asks for the value.")
  expect(page.locator(SHEET)).to_have_count(0)
  expect(modal.locator("input")).to_have_count(0)
  assert stand.sent == []


def test_the_forms_speak_portuguese(lists_page):
  opened, expect = lists_page
  page, _ = opened_at(opened, PHONE, "#/gate/gates/front")
  page.evaluate("document.querySelectorAll('nereus-reef-screen').forEach((each) => { each.lang = 'pt-BR'; })")
  sheet = edit(page)
  expect(sheet.locator(".nk-sheet-title")).to_have_text("Editar front")
  expect(sheet.locator(".nk-sheet-actions button")).to_have_text(["Cancelar", "Salvar"])
  expect(sheet.locator(".nk-field-legend")).to_have_text("* obrigatório")
  sheet.locator('[name="servers"]').fill("ns9.example.com")
  save(sheet)
  asks = page.locator("dialog.nk-dialog")
  expect(asks.locator(".nk-dialog-title")).to_have_text("Alterar front?")
  expect(asks).to_contain_text("O que ele serve pode parar de responder.")
  expect(asks.locator(".nk-field-label")).to_have_text("Digite front para confirmar")
  words = f"{sheet.inner_text()} {asks.inner_text()}"
  assert not re.search(r"\b(Save|Cancel|Close|required|Looked|Name)\b", words), words


def test_the_api_s_line_stays_whole_in_portuguese(lists_page):
  opened, expect = lists_page
  page, _ = opened_at(opened, PHONE, "#/scm/connections", held=[refusal(400, "Invalid", "--org takes an organisation's login: letters, digits and '-', at most 39, not 'a b'")])
  page.evaluate("document.querySelectorAll('nereus-reef-screen').forEach((each) => { each.lang = 'pt-BR'; })")
  sheet = create(page)
  sheet.locator('[name="name"]').fill("labs")
  sheet.locator('[name="org"]').fill("a b")
  save(sheet)
  expect(error_of(sheet, "org")).to_have_text("--org takes an organisation's login: letters, digits and '-', at most 39, not 'a b'")


def test_a_form_left_open_and_a_cancelled_one_change_nothing(lists_page):
  opened, expect = lists_page
  page, stand = opened_at(opened, DESKTOP, "#/scm/mirrors/billing")
  sheet = create(page)
  sheet.locator('[name="name"]').fill("checkout")
  page.evaluate("document.querySelector('nereus-reef-screen').refresh()")
  expect(sheet.locator('[name="name"]')).to_have_value("checkout")
  sheet.locator('[data-act="cancel"]').click()
  expect(sheet).to_have_count(0)
  expect(page.locator("#shell-fab")).to_be_focused()
  assert stand.sent == []
