"""New secret and New value (#3743) in the real portal: each opens the dialog of a New screen (static/form-dialog.js), as tall as what it
holds, with the CLI command that does it (static/reef-value.js), since only the CLI encrypts a value, on the person's machine. The dialog
asks for nothing and sends nothing; who may not create or change a secret sees neither. At 360 x 680, 390 x 844, 768 x 1024 and
1280 x 800, light and dark. NEREUS_SHOTS=<folder> keeps a picture of each."""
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


secrets = load("reef_secrets_screen_browser", HERE / "test_reef_secrets_screen_browser.py")
lists_page, SCREEN_AT = secrets.lists_page, secrets.SCREEN_AT
SIZES = [(360, 680), (390, 844), (768, 1024), (1280, 800)]
DIALOG = "dialog.nk-form-dialog"
ITEM = "secrets/default.google-oauth"
BAR = f"{SCREEN_AT} .nk-item-bar"
VALUE = f'{BAR} [data-act="value"]'
PLUS = ".nk-fab:visible"
CREATE = "nereus secrets create <name> \\\n    --vault default \\\n    --from-env <KEY>"
CHANGE = ("nereus secrets create google-oauth \\\n    --vault default \\\n    --from-env GOOGLE_CLIENT_ID \\\n    --from-env GOOGLE_CLIENT_SECRET \\\n    --dry-run \\\n"
          "    --output yaml > default.google-oauth.secret.yaml && nereus secrets apply --from-file default.google-oauth.secret.yaml")
# What a person must know before running it, by language: the CLI reads exported variables alone, and New value leaves a file.
EXPORTS = {"en": "export it (export NAME), or the command does not see it", "pt": "exporte-a (export NOME), ou o comando não a vê"}
LEAVES = {"en": "leaves default.google-oauth.secret.yaml in the folder where you run it, with the value encrypted",
          "pt": "deixa default.google-oauth.secret.yaml na pasta onde você o roda, com o valor criptografado"}


def warns(expect, box, act, lang):
  expect(box).to_contain_text(EXPORTS[lang])
  if act == "new-value":
    expect(box).to_contain_text(LEAVES[lang])
  else:
    expect(box).not_to_contain_text(".yaml")


# What each one is opened from, its header, where it says it is made, and its command.
ACTS = {
  "new-secret": ("secrets", "New Secret", "in vault default", CREATE),
  "new-value": (ITEM, "New Value", "of default/google-oauth", CHANGE),
}
ALL = ("create", "apply", "delete")
# What is under a finger's size in the dialog, and what passes its right edge or the window's.
SMALL = """() => [...document.querySelectorAll('dialog.nk-form-dialog :is(button, a, input, [tabindex="0"])')].filter((each) => each.getClientRects().length)
  .filter((each) => { const at = each.getBoundingClientRect(); return at.width < 44 || at.height < 44; }).map((each) => each.textContent || each.getAttribute('aria-label'))"""
OUT = """() => { const box = document.querySelector('dialog.nk-form-dialog'); const root = document.documentElement;
  return [...[box, ...box.querySelectorAll('*')].filter((each) => each.getClientRects().length && each.getBoundingClientRect().right > innerWidth + 0.5).map((each) => each.className || each.tagName),
    ...(root.scrollWidth > innerWidth ? ['the page'] : []), ...(box.scrollWidth > box.clientWidth ? ['the dialog'] : [])]; }"""
# The whole screen on a phone; else 560 px wide and as tall as what it holds, which needs no scroll.
SIZED = """() => { const box = document.querySelector('dialog.nk-form-dialog'); const body = box.querySelector('.nk-form-dialog-body'); const at = box.getBoundingClientRect();
  return innerWidth < 600 ? at.width === innerWidth && at.height === innerHeight : at.width === 560 && at.height < innerHeight - 64 && body.scrollHeight <= body.clientHeight; }"""


class Api(secrets.Api):
  """may: the verbs the person has."""

  def can_i(self, route):
    self.asked.append(route.request.post_data_json)
    route.fulfill(status=200, json={"allowed": self.asked[-1]["verb"] in self.may})


secrets.Api = Api


def none(page, find):
  """Waits until find, a function that lists what is wrong, finds nothing, and names what it found when it does."""
  from playwright import sync_api
  try:
    page.wait_for_function(f"() => ({find})().length === 0", timeout=5000)
  except sync_api.TimeoutError:
    pytest.fail(f"found {page.evaluate(find)}")


def opened_at(opened, size, at, scheme="light", may=ALL):
  """The page, its stand-in, and in page.writes every request but a read that it sent from then on, can-i's questions aside."""
  page, stand = secrets.opened_at(lambda *args, **said: opened(*args, touch=True, **said), size, at, scheme=scheme, may=may)
  writes = []
  page.on("request", lambda asked: writes.append(f"{asked.method} {asked.url}") if asked.method != "GET" and "can-i" not in asked.url else None)
  return page, stand, writes


def press(page, act):
  """The plus, or New value in the item's bar or in its More."""
  if act == "new-secret":
    page.locator(PLUS).click()
    return page.locator(DIALOG)
  button = page.locator(VALUE)
  button.wait_for(state="attached")
  if button.get_attribute("data-away") is None:
    button.click()
  else:
    page.locator(f"{BAR} .nk-item-more").click()
    page.locator('.nk-menu [role="menuitem"]', has_text=re.compile("^New value$|^Novo valor$")).click()
  return page.locator(DIALOG)


def shot(page, name, size, scheme):
  if os.environ.get("NEREUS_SHOTS"):
    page.screenshot(path=str(pathlib.Path(os.environ["NEREUS_SHOTS"]) / f"{name}-{size[0]}-{scheme}.png"))


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("act", ACTS)
def test_the_action_opens_its_command_and_sends_nothing(lists_page, act, size, scheme):
  opened, expect = lists_page
  at, title, scope, command = ACTS[act]
  page, _, writes = opened_at(opened, size, at, scheme)
  address = page.url
  box = press(page, act)
  expect(box).to_be_visible()
  expect(box.locator(".nk-form-dialog-title")).to_have_text(title)
  expect(box.locator(".nk-form-dialog-title b")).to_have_text(title.split()[-1])
  expect(box.locator(".nk-form-dialog-scope")).to_have_text(scope)
  expect(box.locator(".nk-term pre")).to_have_text(f"$ {command}")
  expect(box).to_contain_text("on your machine")
  warns(expect, box, act, "en")
  # Nothing to type in, so no value can be given here.
  expect(box.locator("input, textarea, select, [contenteditable]")).to_have_count(0)
  expect(box.get_by_role("button")).to_have_text(["", "Close", "Copy"])
  shot(page, act, size, scheme)
  none(page, SMALL)
  none(page, OUT)
  page.wait_for_function(SIZED)
  page.keyboard.press("Escape")
  expect(page.locator(DIALOG)).to_have_count(0)
  expect(page.locator(".nk-snack")).to_have_count(0)
  expect(page).to_have_url(address)
  assert writes == []


@pytest.mark.parametrize("act", ACTS)
def test_copy_gives_the_command_and_says_so(lists_page, act):
  opened, expect = lists_page
  page, _, writes = opened_at(opened, SIZES[1], ACTS[act][0])
  page.context.grant_permissions(["clipboard-read", "clipboard-write"])
  box = press(page, act)
  box.get_by_role("button", name="Copy").click()
  expect(box.get_by_role("status").filter(has_text="Copied")).to_be_visible()
  page.wait_for_function("async (said) => await navigator.clipboard.readText() === said", arg=ACTS[act][3])
  # It stays, for the person to read.
  box.get_by_role("button", name="Close").last.click()
  expect(page.locator(DIALOG)).to_have_count(0)
  assert writes == []


def test_a_clipboard_that_refuses_leaves_the_command_selected(lists_page):
  opened, expect = lists_page
  page, _, _ = opened_at(opened, SIZES[3], "secrets")
  page.evaluate("() => Object.defineProperty(navigator, 'clipboard', { configurable: true, value: { writeText: () => Promise.reject(new Error('no')) } })")
  box = press(page, "new-secret")
  box.get_by_role("button", name="Copy").click()
  expect(box.get_by_role("status").filter(has_text="Selected")).to_be_visible()
  expect(box).not_to_contain_text("Copied")
  page.wait_for_function("(said) => getSelection().toString().trim() === said", arg=CREATE)


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("may, plus, value", [((), 0, 0), (("delete",), 0, 0), (("create",), 1, 0), (("apply",), 0, 1)])
def test_who_may_not_sees_no_action(lists_page, size, may, plus, value):
  """Each action by its own right: the plus by create, New value by apply."""
  opened, expect = lists_page
  page, stand, writes = opened_at(opened, size, ITEM, may=may)
  expect(page.locator(VALUE)).to_have_count(value)
  page.evaluate("() => { location.hash = '#/secrets/secrets'; }")
  page.locator(f"{SCREEN_AT} .nk-pane-row-name").first.wait_for()
  expect(page.locator(PLUS)).to_have_count(plus)
  asked = {each["verb"] for each in stand.asked if each["kinds"] == "secrets"}
  assert {"create", "apply"} <= asked and writes == []


@pytest.mark.parametrize("act, title, scope", [("new-secret", "Novo secret", "no vault default"), ("new-value", "Novo valor", "de default/google-oauth")])
def test_in_portuguese(lists_page, act, title, scope):
  opened, expect = lists_page
  page, _, _ = opened_at(opened, SIZES[1], ACTS[act][0])
  secrets.in_portuguese(page)
  box = press(page, act)
  expect(box.locator(".nk-form-dialog-title")).to_have_text(title)
  expect(box.locator(".nk-form-dialog-scope")).to_have_text(scope)
  expect(box).to_contain_text("na sua máquina")
  warns(expect, box, act, "pt")
  expect(box.get_by_role("button")).to_have_text(["", "Fechar", "Copiar"])
  shot(page, f"{act}-pt", SIZES[1], "light")
