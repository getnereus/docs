"""The card that turns the MCP tools on and off in the real portal (#4705), static/reef-tools.js on the declaration this repository ships
(reefs/installation/screen.yaml), over a stand-in API that keeps the rules, answers PUT /v1/tools/{name} and its dry run as
api/mcp_routes.py does, and hides the tools a person may not call: a rule turned off and on after a question, a rule for a Reef and for a
tool, a refusal before and after the question, a lost answer, and no switch for who may not apply core/tools. In English and in
Portuguese, at 390 x 844 and 1440 x 900. NEREUS_SHOTS=<folder> keeps a picture of each step. Skips when there is no browser."""
import copy
import importlib.machinery
import importlib.util
import json
import pathlib
import re
from urllib.parse import unquote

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
PHONE, DESKTOP = forms.PHONE, forms.DESKTOP
SCREEN_AT, DIALOG, SHEET, SNACK = screen.SCREEN_AT, ".nk-dialog", forms.SHEET, ".nk-snack"
CARD = f"{SCREEN_AT} .reef-tools"
TOOLS_RIGHT = {"verb": "apply", "reef": "core", "kinds": "tools"}
RULES, TOOLS = screen.TOOL_RULES, screen.TOOLS
LINES = {
  "en": ["Every tool of authentication · 2 of 3 on", "It writes", "Every tool of authorization · 0 of 4 on", "No tool of this name is installed now", "It writes"],
  "pt-BR": ["Todas as ferramentas de authentication · 2 de 3 ligadas", "Escreve", "Todas as ferramentas de authorization · 0 de 4 ligadas", "Nenhuma ferramenta com este nome está instalada agora", "Escreve"],
}
SAID = {
  "en": {"title": "MCP tools", "without": "With no rule, a tool that only reads is on, and one that writes is off.", "add": "Choose another tool", "note": "The CLI changes the names given.",
         "ask": "Turn off authentication_*?", "off": ["2 tools turn off: authentication_invitation_create, authentication_invitation_renew.", "No model can use them any more.", "A model connected now is refused at its next call."],
         "button": "Turn off", "cancel": "Cancel", "cli": "Show CLI command", "done": "authentication_* turned off", "line": "Every tool of authentication · 0 of 3 on"},
  "pt-BR": {"title": "Ferramentas MCP", "without": "Sem regra, uma ferramenta que só lê fica ligada, e uma que escreve fica desligada.", "add": "Escolher outra ferramenta", "note": "A CLI altera os nomes dados.",
            "ask": "Desligar authentication_*?", "off": ["2 ferramentas serão desligadas: authentication_invitation_create, authentication_invitation_renew.", "Nenhum modelo poderá mais usar estas ferramentas.", "Um modelo já conectado é recusado na próxima chamada."],
            "button": "Desligar", "cancel": "Cancelar", "cli": "Mostrar o comando da CLI", "done": "Ferramentas authentication_* desligadas", "line": "Todas as ferramentas de authentication · 0 de 3 ligadas"},
}


class Api:
  """may: the questions can-i allows, as (verb, reef, kinds). held: what each write answers, in order: None for a yes, (status, body), "abort"
  for one lost before it was written, "wait" for one still on its way (waiting) and "taken" for one written whose answer was lost. dry: what every dry run answers, when it is no yes.
  meanwhile: the rules
  somebody else wrote between the dry run and the write. hidden: the names the person may not call. sent and asked hold the writes and the dry runs."""

  def __init__(self, page, may=(("apply", "core", "tools"),), rules=RULES, tools=TOOLS, held=(), dry=None, hidden=()):
    self.page, self.may, self.rules, self.tools, self.held, self.dry, self.hidden = page, may, copy.deepcopy(rules), tools, list(held), dry, hidden
    self.sent, self.asked, self.reads, self.waiting, self.down, self.meanwhile = [], [], 0, None, False, None
    page.route("**/v1/authorization/can-i", self.can_i)
    page.route(re.compile(r"/v1/tools$"), self.listed)
    page.route(re.compile(r"/v1/tools/[^/]+$"), self.put)
    page.route(re.compile(r"/v1/installation/installations(/[^/?]+)?$"), self.installation)

  def can_i(self, route):
    question = route.request.post_data_json
    route.fulfill(status=200, json={"allowed": (question["verb"], question["reef"], question["kinds"]) in self.may})

  def state(self, tool, rules):
    return screen.tool_state(tool, rules)

  def listed(self, route):
    self.reads += 1
    items = [{**each, "state": self.state(each, self.rules), "description": "x", "inputSchema": {}} for each in self.tools if each["name"] not in self.hidden]
    route.fulfill(status=200, json={"items": items, "hidden": len(self.tools) - len(items)})

  def item(self):
    return {**screen.INSTALLATION, "spec": {**screen.INSTALLATION["spec"], "mcp": {"tools": self.rules}}}

  def installation(self, route):
    if self.down:
      route.abort()
      return
    one = route.request.url.endswith("/nereus-local")
    route.fulfill(status=200, json={"object": self.item()} if one else {"items": [self.item()]})

  def put(self, route):
    rule, dry = unquote(route.request.url.rsplit("/", 1)[1].split("?")[0]), route.request.url.endswith("?dryRun=true")
    on = route.request.post_data_json["state"] == "on"
    assert route.request.method == "PUT" and set(route.request.post_data_json) == {"state"}
    (self.asked if dry else self.sent).append((rule, on))
    held = self.dry if dry else self.held.pop(0) if self.held else None
    if isinstance(held, tuple):
      route.fulfill(status=held[0], json=held[1])
      return
    if held == "wait":
      self.waiting = route
      return
    if held == "abort":
      route.abort()
      return
    if not dry and self.meanwhile:
      self.rules, self.meanwhile = self.meanwhile, None
    had = self.rules
    keep, drop = ("enabled", "disabled") if on else ("disabled", "enabled")
    now = {keep: [*[each for each in had[keep] if each != rule], rule], drop: [each for each in had[drop] if each != rule]}
    if not dry:
      self.rules = now
    if held == "taken":
      route.abort()
      return
    tools = [{"reef": each["reef"], "name": each["name"], "state": self.state(each, now), "was": self.state(each, had), "writes": each["route"]["method"] != "GET", "why": None}
             for each in self.tools if screen.reached(rule, each["name"])]
    route.fulfill(status=200, json={"result": "dryRun" if dry else "configured", "rule": rule, "state": "on" if on else "off", "tools": tools})


def opened_at(opened, size, lang="en", **api):
  page = opened(size, "light", api={**forms.reefs.api(more=(screen.ENTRY,)), screen.ROUTE: (200, {"items": [screen.READY]})})
  page.locator('#tabs [data-tab="installation"]').wait_for(state="attached")
  stand = Api(page, **api)
  page.evaluate("() => { location.hash = '#/installation/installations/nereus-local'; }")
  page.locator(f"{SCREEN_AT} .nk-item-title", has_text="nereus-local").wait_for()
  page.locator(f'{SCREEN_AT}[data-can-delete="known"]').wait_for()
  if lang != "en":
    screen.in_portuguese(page)
  return page, stand


def row(page, rule):
  return page.locator(f'{CARD} .nk-setting[data-key="{rule}"]')


def switch(page, rule):
  return row(page, rule).get_by_role("switch")


def is_on(expect, page, rule, on):
  expect(switch(page, rule)).to_have_attribute("aria-checked", "true" if on else "false")


def asked(page, expect, title, lines=None):
  dialog = page.locator(DIALOG)
  expect(dialog.locator(".nk-dialog-title")).to_have_text(title)
  if lines is not None:
    expect(dialog.locator(".nk-dialog-text")).to_have_text(lines)
  # No name to type: the owner's answer on the mockup.
  expect(dialog.locator("input")).to_have_count(0)
  expect(dialog.locator('[data-act="cancel"]')).to_be_focused()
  return dialog


def yes(dialog):
  dialog.locator('[data-act="ok"]').click()


def choice(sheet, value):
  return sheet.locator(f'[role="radio"][data-value="{value}"]')


@pytest.mark.parametrize("lang", ["en", "pt-BR"])
@pytest.mark.parametrize("size", [PHONE, DESKTOP])
def test_each_rule_says_what_it_reaches_and_turns_off_after_a_question(lists_page, size, lang):
  opened, expect = lists_page
  words = SAID[lang]
  page, stand = opened_at(opened, size, lang)
  card = page.locator(CARD)
  expect(card.locator(".nk-card-title span").first).to_have_text(words["title"])
  expect(card.locator(".nk-card-count")).to_have_text("5")
  expect(card.locator(".nk-setting-label")).to_have_text(["authentication_*", "authentication_invitation_revoke", "authorization_*", "rooms_*", "tenancy_project_create"])
  expect(card.locator(".nk-setting-line")).to_have_text(LINES[lang])
  for rule, on in (("authentication_*", True), ("authentication_invitation_revoke", False), ("authorization_*", False), ("rooms_*", True), ("tenancy_project_create", True)):
    is_on(expect, page, rule, on)
  expect(card.locator(".nk-card-foot")).to_have_text(words["without"])
  expect(card.locator('[data-act="tool-add"]')).to_have_text(words["add"])
  turn = switch(page, "authentication_*")
  expect(turn).to_have_accessible_name("authentication_*")
  expect(turn).to_have_accessible_description(LINES[lang][0])
  card.scroll_into_view_if_needed()
  forms.shot(page, f"tools-list-{lang}-{size[0]}")
  turn.click()
  dialog = asked(page, expect, words["ask"], words["off"])
  expect(dialog.locator('[data-act="ok"]')).to_have_text(words["button"])
  expect(dialog.locator('[data-act="cancel"]')).to_have_text(words["cancel"])
  forms.shot(page, f"tools-ask-{lang}-{size[0]}")
  assert (stand.asked, stand.sent) == ([("authentication_*", False)], [])
  dialog.get_by_role("button", name=words["cli"]).click()
  expect(page.locator("dialog[open] pre").last).to_contain_text("nereus mcp tool disable 'authentication_*'")
  page.keyboard.press("Escape")
  # Cancel writes nothing, and the switch has the focus again.
  dialog.locator('[data-act="cancel"]').click()
  expect(dialog).to_have_count(0)
  expect(turn).to_be_focused()
  is_on(expect, page, "authentication_*", True)
  assert stand.sent == []
  turn.click()
  yes(asked(page, expect, words["ask"]))
  expect(page.locator(SNACK)).to_contain_text(words["done"])
  is_on(expect, page, "authentication_*", False)
  expect(row(page, "authentication_*").locator(".nk-setting-line")).to_have_text(words["line"])
  expect(turn).to_be_focused()
  forms.shot(page, f"tools-outcome-{lang}-{size[0]}")
  assert stand.sent == [("authentication_*", False)]
  assert "authentication_*" in stand.rules["disabled"] and "authentication_*" not in stand.rules["enabled"]


@pytest.mark.parametrize("size", [PHONE, DESKTOP])
def test_a_reef_turned_on_says_a_model_may_change_the_platform_and_names_the_tool_that_keeps_its_rule(lists_page, size):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, rules={"enabled": [], "disabled": ["authentication_*", "authentication_invitation_revoke"]})
  switch(page, "authentication_*").click()
  yes(asked(page, expect, "Turn on authentication_*?", [
    "2 tools turn on: authentication_invitation_create, authentication_invitation_renew.", "A model may then change the platform with them.",
    "A tool that comes later under this name is on too, also one that writes.",
    "It acts as the person who connected it, with that person's rights.", "A model connected now sees them when it connects again."]))
  expect(page.locator(SNACK)).to_contain_text("authentication_* turned on. authentication_invitation_revoke stays off, by its own rule")
  is_on(expect, page, "authentication_*", True)
  is_on(expect, page, "authentication_invitation_revoke", False)
  expect(row(page, "authentication_*").locator(".nk-setting-line")).to_have_text("Every tool of authentication · 2 of 3 on")


def test_a_tool_that_only_reads_is_asked_about_in_both_directions_and_any_tool_may_go(lists_page):
  """The core's own status too, as the API allows."""
  opened, expect = lists_page
  page, stand = opened_at(opened, PHONE, rules={"enabled": ["status"], "disabled": []})
  expect(row(page, "status").locator(".nk-setting-line")).to_have_text("It only reads")
  switch(page, "status").click()
  yes(asked(page, expect, "Turn off status?", ["No model can use it any more.", "A model connected now is refused at its next call."]))
  is_on(expect, page, "status", False)
  switch(page, "status").click()
  yes(asked(page, expect, "Turn on status?", ["A model can then read with it: it changes nothing.", "It acts as the person who connected it, with that person's rights.", "A model connected now sees it when it connects again."]))
  is_on(expect, page, "status", True)
  assert stand.sent == [("status", False), ("status", True)]


@pytest.mark.parametrize("lang", ["en", "pt-BR"])
@pytest.mark.parametrize("size", [PHONE, DESKTOP])
def test_a_reef_with_no_rule_gets_one(lists_page, size, lang):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, lang)
  page.locator(f'{CARD} [data-act="tool-add"]').click()
  sheet = page.locator(SHEET)
  expect(sheet.locator(".nk-sheet-title")).to_have_text(SAID[lang]["add"])
  expect(choice(sheet, "tenancy_*").locator(".nk-pick-title")).to_have_text("Every tool of tenancy" if lang == "en" else "Todas as ferramentas de tenancy")
  # The ones with a rule have their row; the core's take no pattern.
  for value, there in (("authentication_*", 0), ("tenancy_project_create", 0), ("core_*", 0), ("status", 1), ("authorization_approval_list", 1)):
    expect(choice(sheet, value)).to_have_count(there)
  expect(choice(sheet, "status").locator(".nk-pick-line")).to_have_text("It only reads · On now" if lang == "en" else "Só lê · Ligada agora")
  expect(choice(sheet, "on")).to_have_attribute("aria-checked", "true")
  forms.fits(page, expect, sheet)
  forms.shot(page, f"tools-choose-{lang}-{size[0]}")
  # With none chosen it says so and asks the API nothing.
  forms.save(sheet)
  expect(sheet.locator(".nk-field-error:visible")).to_have_text("Choose a tool first." if lang == "en" else "Escolha uma ferramenta primeiro.")
  assert stand.asked == []
  choice(sheet, "tenancy_*").click()
  forms.save(sheet)
  dialog = asked(page, expect, "Turn on tenancy_*?" if lang == "en" else "Ligar tenancy_*?")
  expect(dialog.locator(".nk-dialog-text").first).to_contain_text("tenancy_organization_create")
  yes(dialog)
  expect(sheet).to_have_count(0)
  expect(page.locator(SNACK)).to_contain_text("tenancy_* turned on" if lang == "en" else "Ferramentas tenancy_* ligadas")
  is_on(expect, page, "tenancy_*", True)
  expect(page.locator(f"{CARD} .nk-card-count")).to_have_text("6")
  assert stand.sent == [("tenancy_*", True)]


@pytest.mark.parametrize("size", [PHONE, DESKTOP])
def test_a_tool_gets_a_rule_with_the_keyboard_alone(lists_page, size):
  opened, expect = lists_page
  page, stand = opened_at(opened, size)
  page.locator(f'{CARD} [data-act="tool-add"]').focus()
  page.keyboard.press("Enter")
  sheet = page.locator(SHEET)
  expect(choice(sheet, "status")).to_be_visible()
  choice(sheet, "on").focus()
  page.keyboard.press("ArrowDown")
  expect(choice(sheet, "off")).to_have_attribute("aria-checked", "true")
  choice(sheet, "nereus_get").focus()
  page.keyboard.press("Space")
  expect(choice(sheet, "nereus_get")).to_have_attribute("aria-checked", "true")
  sheet.get_by_role("button", name="Show CLI command").click()
  expect(page.locator("dialog[open] pre").last).to_contain_text("nereus mcp tool disable nereus_get")
  page.keyboard.press("Escape")
  sheet.locator('.nk-sheet-actions [data-act="ok"]').focus()
  page.keyboard.press("Enter")
  asked(page, expect, "Turn off nereus_get?")
  # The question left goes back to the form, with what was chosen.
  page.keyboard.press("Enter")
  expect(page.locator(DIALOG)).to_have_count(0)
  expect(choice(sheet, "nereus_get")).to_have_attribute("aria-checked", "true")
  assert stand.sent == []
  sheet.locator('.nk-sheet-actions [data-act="ok"]').focus()
  page.keyboard.press("Enter")
  asked(page, expect, "Turn off nereus_get?")
  page.keyboard.press("Tab")
  page.keyboard.press("Enter")
  expect(sheet).to_have_count(0)
  is_on(expect, page, "nereus_get", False)
  # And its row turns with Space.
  switch(page, "nereus_get").focus()
  page.keyboard.press("Space")
  asked(page, expect, "Turn on nereus_get?")
  page.keyboard.press("Escape")
  expect(page.locator(DIALOG)).to_have_count(0)
  expect(switch(page, "nereus_get")).to_be_focused()
  assert stand.sent == [("nereus_get", False)]


@pytest.mark.parametrize("lang", ["en", "pt-BR"])
@pytest.mark.parametrize("size", [PHONE, DESKTOP])
def test_a_right_that_is_gone_is_said_before_the_question_and_the_switch_stays(lists_page, size, lang):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, lang, dry=forms.refusal(403, "Forbidden", "/v1/tools/x: core/users/ana may not apply core/tools"))
  switch(page, "tenancy_project_create").click()
  notice = page.locator(f"{CARD} .nk-notice")
  expect(notice).to_have_text("tenancy_project_create is still on. You may no longer change the MCP tools. Ask an administrator for that right." if lang == "en"
                              else "A regra tenancy_project_create continua ligada. Você não pode mais alterar as ferramentas MCP. Peça esse direito a um administrador.")
  expect(notice).to_have_attribute("role", "alert")
  expect(notice).to_be_in_viewport()
  is_on(expect, page, "tenancy_project_create", True)
  expect(switch(page, "tenancy_project_create")).to_be_focused()
  expect(page.locator(DIALOG)).to_have_count(0)
  expect(page.locator(SNACK)).to_have_count(0)
  forms.shot(page, f"tools-refused-{lang}-{size[0]}")
  assert stand.sent == []
  # Another language keeps it, in its own words.
  page.evaluate("(lang) => { for (const each of document.querySelectorAll('nereus-reef-screen')) each.lang = lang; }", "pt-BR" if lang == "en" else "en")
  expect(notice).to_contain_text("continua ligada" if lang == "en" else "is still on")
  page.evaluate("(lang) => { for (const each of document.querySelectorAll('nereus-reef-screen')) each.lang = lang; }", lang)
  expect(notice).to_contain_text("is still on" if lang == "en" else "continua ligada")
  # The next try takes the line away.
  stand.dry = None
  switch(page, "tenancy_project_create").click()
  asked(page, expect, "Turn off tenancy_project_create?" if lang == "en" else "Desligar tenancy_project_create?")
  expect(notice).to_have_count(0)


@pytest.mark.parametrize("size", [PHONE, DESKTOP])
def test_a_refusal_of_the_write_shows_the_api_s_reason(lists_page, size):
  opened, expect = lists_page
  why = "installations/lab kept changing while it was written: run it again"
  page, stand = opened_at(opened, size, held=[forms.refusal(409, "Conflict", why), forms.refusal(409, "Conflict", why)])
  switch(page, "rooms_*").click()
  yes(asked(page, expect, "Turn off rooms_*?", ["No tool of this name is installed now: the rule waits for one."]))
  expect(page.locator(f"{CARD} .nk-notice")).to_contain_text("rooms_* is still on. Installations/lab kept changing while it was written")
  is_on(expect, page, "rooms_*", True)
  expect(page.locator(SNACK)).to_have_count(0)
  # In the form it stays open with it.
  page.locator(f'{CARD} [data-act="tool-add"]').click()
  sheet = page.locator(SHEET)
  choice(sheet, "tenancy_*").click()
  forms.save(sheet)
  yes(asked(page, expect, "Turn on tenancy_*?"))
  expect(sheet.locator(".reef-form-refusal")).to_contain_text("Nothing changed. Installations/lab kept changing")
  expect(choice(sheet, "tenancy_*")).to_have_attribute("aria-checked", "true")
  expect(row(page, "tenancy_*")).to_have_count(0)


@pytest.mark.parametrize("size", [PHONE, DESKTOP])
def test_a_lost_answer_never_says_that_it_changed_before_a_read_does(lists_page, size):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, held=["abort", "taken"])
  notice = page.locator(f"{CARD} .nk-notice")
  switch(page, "tenancy_project_create").click()
  yes(asked(page, expect, "Turn off tenancy_project_create?"))
  expect(notice).to_contain_text("It is not known whether tenancy_project_create turned off: no sure answer came. It was still on when read again.")
  is_on(expect, page, "tenancy_project_create", True)
  expect(page.locator(SNACK)).to_have_count(0)
  forms.shot(page, f"tools-unknown-{size[0]}")
  # It lands late: the next look says so.
  stand.rules = {"enabled": ["authentication_*", "rooms_*"], "disabled": ["authentication_invitation_revoke", "authorization_*", "tenancy_project_create"]}
  notice.get_by_role("button", name="Check again").click()
  expect(notice).to_have_text("tenancy_project_create is off now.")
  expect(notice).to_have_attribute("data-tone", "neutral")
  is_on(expect, page, "tenancy_project_create", False)
  # One that was written with no answer is read at once.
  switch(page, "authentication_*").click()
  yes(asked(page, expect, "Turn off authentication_*?"))
  expect(notice).to_have_text("authentication_* is off now.")
  is_on(expect, page, "authentication_*", False)
  expect(page.locator(SNACK)).to_have_count(0)


@pytest.mark.parametrize("size", [PHONE, DESKTOP])
def test_a_tool_that_turned_and_was_not_asked_about_is_named(lists_page, size):
  """Another rule went while the question was open, so the write turned on one more, which writes."""
  opened, expect = lists_page
  page, stand = opened_at(opened, size, rules={"enabled": [], "disabled": ["authentication_*", "authentication_invitation_revoke"]})
  switch(page, "authentication_*").click()
  dialog = asked(page, expect, "Turn on authentication_*?")
  expect(dialog.locator(".nk-dialog-text").first).not_to_contain_text("revoke")
  stand.meanwhile = {"enabled": [], "disabled": ["authentication_*"]}
  yes(dialog)
  notice = page.locator(f"{CARD} .nk-notice")
  expect(notice).to_have_text("authentication_invitation_revoke turned on too: something changed while you were asked.")
  expect(notice).to_have_attribute("role", "alert")
  expect(notice).to_have_attribute("data-tone", "warning")
  # It stays once the rules are read again.
  expect(row(page, "authentication_invitation_revoke")).to_have_count(0)
  expect(page.locator(SNACK)).to_contain_text("authentication_* turned on")
  expect(notice).to_be_visible()
  forms.shot(page, f"tools-late-{size[0]}")


def test_a_tool_that_only_reads_and_was_not_asked_about_is_named_in_the_snackbar(lists_page):
  opened, expect = lists_page
  page, stand = opened_at(opened, PHONE, rules={"enabled": [], "disabled": ["authorization_*", "authorization_approval_list"]})
  switch(page, "authorization_*").click()
  dialog = asked(page, expect, "Turn on authorization_*?")
  stand.meanwhile = {"enabled": [], "disabled": ["authorization_*"]}
  yes(dialog)
  expect(page.locator(SNACK)).to_contain_text("authorization_approval_list turned on too: something changed while you were asked.")
  expect(page.locator(f"{CARD} .nk-notice")).to_have_count(0)


def test_another_switch_leaves_what_is_not_known_of_the_first(lists_page):
  opened, expect = lists_page
  page, stand = opened_at(opened, PHONE, held=["abort", "abort"])
  notices = page.locator(f"{CARD} .nk-notice")
  switch(page, "tenancy_project_create").click()
  yes(asked(page, expect, "Turn off tenancy_project_create?"))
  expect(notices).to_contain_text(["It was still on when read again."])
  switch(page, "rooms_*").click()
  dialog = asked(page, expect, "Turn off rooms_*?")
  expect(notices).to_contain_text(["whether tenancy_project_create turned off"])
  yes(dialog)
  expect(notices).to_contain_text([re.compile("tenancy_project_create.*still on when"), re.compile(r"rooms_\*.*still on when")])
  # Each is looked at on its own.
  stand.rules = {**RULES, "enabled": ["authentication_*", "tenancy_project_create"], "disabled": [*RULES["disabled"], "rooms_*"]}
  notices.nth(1).get_by_role("button", name="Check again").click()
  expect(notices).to_contain_text(["whether tenancy_project_create turned off", "rooms_* is off now."])


def test_a_double_tap_asks_once_and_the_form_waits(lists_page):
  opened, expect = lists_page
  page, stand = opened_at(opened, PHONE, dry="wait")
  turn = switch(page, "rooms_*")
  turn.dblclick()
  expect(turn).to_have_attribute("aria-busy", "true")
  switch(page, "authentication_*").click()
  page.locator(f'{CARD} [data-act="tool-add"]').click()
  expect(page.locator(SHEET)).to_have_count(0)
  stand.waiting.fulfill(status=200, json={"result": "dryRun", "rule": "rooms_*", "state": "off", "tools": []})
  dialog = asked(page, expect, "Turn off rooms_*?")
  assert stand.asked == [("rooms_*", False)]
  dialog.locator('[data-act="cancel"]').click()
  expect(turn).not_to_have_attribute("aria-busy", "true")
  page.locator(f'{CARD} [data-act="tool-add"]').click()
  expect(page.locator(SHEET)).to_have_count(1)


def test_a_right_that_goes_during_the_question_still_shows_the_refusal(lists_page):
  opened, expect = lists_page
  page, stand = opened_at(opened, PHONE, held=[forms.refusal(403, "Forbidden", "no")])
  switch(page, "rooms_*").click()
  dialog = asked(page, expect, "Turn off rooms_*?")
  stand.may = ()
  page.evaluate("""(at) => document.querySelector(at).dispatchEvent(new CustomEvent("nereus-screen-shown"))""", "nereus-reef-screen:not([hidden])")
  expect(page.locator(CARD).get_by_role("switch", include_hidden=True)).to_have_count(0)
  yes(dialog)
  expect(page.locator(f"{CARD} .nk-notice")).to_contain_text("rooms_* is still on. You may no longer change the MCP tools.")
  expect(page.locator(f"{CARD} .nk-element-name")).to_have_count(5)


def test_a_lost_answer_that_no_read_settles_stays_unknown(lists_page):
  opened, expect = lists_page
  page, stand = opened_at(opened, PHONE, held=["taken"])
  page.locator(f'{CARD} [data-act="tool-add"]').click()
  sheet = page.locator(SHEET)
  choice(sheet, "tenancy_*").click()
  forms.save(sheet)
  dialog = asked(page, expect, "Turn on tenancy_*?")
  stand.down = True
  yes(dialog)
  expect(sheet).to_have_count(0)
  notice = page.locator(f"{CARD} .nk-notice")
  expect(notice.locator("span")).to_have_text("It is not known whether tenancy_* turned on: no sure answer came.")
  expect(row(page, "tenancy_*")).to_have_count(0)
  expect(page.locator(SNACK)).to_have_count(0)
  stand.down = False
  notice.get_by_role("button", name="Check again").click()
  expect(notice).to_have_text("tenancy_* is on now.")
  is_on(expect, page, "tenancy_*", True)


@pytest.mark.parametrize("answer, said", [
  ((409, {"error": {"code": "Conflict", "message": "The Installation kept changing."}}), "rooms_* is still on. The Installation kept changing."), (None, "It is not known whether rooms_* turned off: no sure answer came.")])
def test_who_left_the_item_meanwhile_is_told_what_became_of_it(lists_page, answer, said):
  opened, expect = lists_page
  page, stand = opened_at(opened, DESKTOP, held=["wait"])
  switch(page, "rooms_*").click()
  yes(asked(page, expect, "Turn off rooms_*?"))
  expect(switch(page, "rooms_*")).to_have_attribute("aria-busy", "true")
  page.evaluate("() => { location.hash = '#/installation/profiles/nereus'; }")
  expect(page.locator(CARD)).to_have_count(0)
  if answer:
    stand.waiting.fulfill(status=answer[0], json=answer[1])
  else:
    stand.waiting.abort()
  expect(page.locator(SNACK)).to_contain_text(said)


@pytest.mark.parametrize("lang", ["en", "pt-BR"])
@pytest.mark.parametrize("size", [PHONE, DESKTOP])
def test_who_may_only_read_sees_the_state_and_no_switch(lists_page, size, lang):
  """The right on the Installation is another: its Edit is there, and no switch."""
  opened, expect = lists_page
  page, stand = opened_at(opened, size, lang, may=(("apply", "installation", "installations"),))
  card = page.locator(CARD)
  on, off = ("On", "Off") if lang == "en" else ("Ligada", "Desligada")
  expect(card.locator(".nk-element-name")).to_have_text(["authentication_*", "authentication_invitation_revoke", "authorization_*", "rooms_*", "tenancy_project_create"])
  expect(card.locator(".nk-element-value")).to_have_text([on, off, off, on, on])
  expect(card.locator(".nk-card-foot")).to_have_text(SAID[lang]["without"])
  expect(card.locator("button")).to_have_count(0)
  expect(page.locator(f'{SCREEN_AT} [data-act="edit"]')).to_have_count(1)
  assert stand.reads == 0
  card.scroll_into_view_if_needed()
  forms.shot(page, f"tools-reader-{lang}-{size[0]}")


def test_who_may_apply_the_tools_alone_gets_the_switches_and_no_edit(lists_page):
  opened, expect = lists_page
  page, _ = opened_at(opened, DESKTOP)
  expect(page.locator(CARD).get_by_role("switch")).to_have_count(5)
  expect(page.locator(f'{SCREEN_AT} [data-act="edit"]')).to_have_count(0)


def test_with_no_rule_the_card_says_the_default_and_offers_one(lists_page):
  opened, expect = lists_page
  page, _ = opened_at(opened, PHONE, rules={"enabled": [], "disabled": []})
  card = page.locator(CARD)
  expect(card.get_by_role("switch")).to_have_count(0)
  expect(card.locator(".nk-card-count")).to_have_text("")
  expect(card.locator(".nk-card-foot")).to_have_text(SAID["en"]["without"])
  expect(card.locator('[data-act="tool-add"]')).to_be_visible()


def test_the_tools_the_person_may_not_call_are_not_guessed(lists_page):
  opened, expect = lists_page
  page, stand = opened_at(opened, PHONE, hidden=("authentication_invitation_renew", "tenancy_project_create", "tenancy_organization_create"))
  expect(row(page, "authentication_*").locator(".nk-setting-line")).to_have_text("Every tool of authentication · 1 on, of the 2 you may call")
  expect(row(page, "tenancy_project_create").locator(".nk-setting-line")).to_have_text("You may call no tool of this name")
  page.locator(f'{CARD} [data-act="tool-add"]').click()
  sheet = page.locator(SHEET)
  expect(sheet.get_by_text("A tool you may not call is not listed here: the CLI takes its name.")).to_be_visible()
  expect(choice(sheet, "tenancy_*")).to_have_count(0)
  sheet.locator('[data-act="cancel"]').click()
  # The dry run names every tool the rule reaches, to who may change it.
  switch(page, "authentication_*").click()
  asked(page, expect, "Turn off authentication_*?", SAID["en"]["off"])


def test_a_change_somebody_else_makes_shows_with_the_next_read(lists_page):
  opened, expect = lists_page
  page, stand = opened_at(opened, DESKTOP)
  switch(page, "rooms_*").focus()
  stand.rules = {"enabled": ["authentication_*"], "disabled": ["rooms_*", "tenancy_*"]}
  page.evaluate("(at) => document.querySelector(at).refresh()", "nereus-reef-screen:not([hidden])")
  expect(page.locator(f"{CARD} .nk-setting-label")).to_have_text(["authentication_*", "rooms_*", "tenancy_*"])
  is_on(expect, page, "rooms_*", False)
  expect(row(page, "authentication_*").locator(".nk-setting-line")).to_have_text("Every tool of authentication · 3 of 3 on")
  expect(switch(page, "rooms_*")).to_be_focused()


def test_tools_that_were_not_read_say_so_and_the_switches_still_work(lists_page):
  opened, expect = lists_page
  page, stand = opened_at(opened, PHONE)
  page.route(re.compile(r"/v1/tools$"), lambda route: route.fulfill(status=503, json={"error": {"code": "Unavailable", "message": "no"}}))
  page.evaluate("(at) => document.querySelector(at).refresh()", "nereus-reef-screen:not([hidden])")
  expect(row(page, "rooms_*").locator(".nk-setting-line")).to_have_text("What it reaches could not be read")
  page.locator(f'{CARD} [data-act="tool-add"]').click()
  expect(page.locator(SHEET).get_by_role("button", name="Try again")).to_be_visible()
  page.locator(SHEET).locator('[data-act="cancel"]').click()
  switch(page, "rooms_*").click()
  yes(asked(page, expect, "Turn off rooms_*?"))
  is_on(expect, page, "rooms_*", False)


@pytest.mark.parametrize("size", [PHONE, DESKTOP])
def test_a_reef_of_many_tools_is_asked_about_whole_with_its_buttons_reached(lists_page, size):
  opened, expect = lists_page
  names = [f"authentication_invitation_number_{at}_create" for at in range(40)]
  page, _ = opened_at(opened, size, rules={"enabled": ["authentication_*"], "disabled": []}, tools=[{"reef": "authentication", "name": name, "route": {"method": "POST", "path": "/v1/x"}} for name in names])
  switch(page, "authentication_*").click()
  dialog = asked(page, expect, "Turn off authentication_*?")
  for name in (names[0], names[-1]):
    expect(dialog).to_contain_text(name)
  ok = dialog.locator('[data-act="ok"]')
  ok.scroll_into_view_if_needed()
  expect(ok).to_be_in_viewport(ratio=1)
  page.wait_for_function("() => { const box = document.querySelector('.nk-dialog'); return box.scrollWidth <= box.clientWidth; }")


def test_what_the_api_sends_is_text(lists_page):
  opened, expect = lists_page
  bad = "<img src=x onerror='window.hit = 1'>"
  tools = [{"reef": bad, "name": "odd_one", "route": {"method": "GET", "path": "/v1/x"}}, {"reef": "odd", "name": bad, "route": {"method": "GET", "path": "/v1/x"}}]
  page, stand = opened_at(opened, PHONE, rules={"enabled": ["odd_*", bad], "disabled": []}, tools=tools, dry=forms.refusal(409, "Conflict", f"{bad} is not a rule."))
  expect(page.locator(f"{CARD} .nk-setting-label")).to_have_text(["odd_*"])
  switch(page, "odd_*").click()
  expect(page.locator(f"{CARD} .nk-notice")).to_contain_text("<img src=x")
  page.locator(f'{CARD} [data-act="tool-add"]').click()
  expect(choice(page.locator(SHEET), "odd_one")).to_have_count(1)
  expect(page.locator(f"{CARD} img, {SHEET} img")).to_have_count(0)
  page.wait_for_function("() => window.hit === undefined")
  assert json.dumps(stand.sent) == "[]"
