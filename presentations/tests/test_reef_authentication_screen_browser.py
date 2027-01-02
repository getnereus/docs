"""The authentication Reef's Tokens in the real portal (#3746), drawn by static/reef-screen.js from the declaration this repository ships
(reefs/authentication/screen.yaml), on a stand-in API: the list with its states, a table from a tablet on; an opened Token in tabs, with its
sentence, its facts, the name of the Secret that holds it and why it is not Ready; who has no right to change one only reads it, and no value of
a token is there to show; a read that fails says why. Edit and Delete are in test_reef_authentication_screen_form_browser.py, New token and the
ones given to a Workload in test_new_token_browser.py, and what the module does for any Reef in test_reef_screen_browser.py. At 390 x 844, 412 x 640 and 1440 x 900.
NEREUS_UPDATE_BASELINES=1 writes the baselines again (docs/agent/decks.md); NEREUS_SHOTS=<folder> keeps a picture of each step. Skips
when there is no browser."""
import copy
import importlib.machinery
import importlib.util
import pathlib
import re

import pytest
import yaml

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parents[2]


def load(name, path):
  loader = importlib.machinery.SourceFileLoader(name, str(path))
  module = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
  loader.exec_module(module)
  return module


deletes = load("reef_screen_delete_browser", HERE / "test_reef_screen_delete_browser.py")
reefs = deletes.reefs
baseline, lists, lists_page = reefs.baseline, reefs.lists, reefs.lists_page
PHONE, SHORT, DESKTOP, SIZES = deletes.PHONE, deletes.SHORT, deletes.DESKTOP, deletes.SIZES
SCREEN = yaml.safe_load((REPO / "reefs" / "authentication" / "screen.yaml").read_text().replace("API_GROUP", "core.example.com"))["spec"]["screen"]
SCREEN_AT = "nereus-reef-screen:visible"
SYSTEM = "nereus-system"
# What the github Nereid writes, in its own words (controllers/github/tokens.py, allow.py, github.py).
NOT_INSTALLED = "no installation of app example-app reaches the account example-labs: install the App there, or name another --mandate"
NOT_GRANTED = "app example-app was not granted packages=write: it holds contents=read, metadata=read"
NOT_READY = "mandate github is not Ready (NotRegistered): see 'nereus mandate get github'"
UNREACHABLE = "GitHub did not answer at https://api.github.com; the Nereid tries again"


def token(name, created, repository, permissions, reason=None, message="", expires=None):
  """A Token as its Nereid writes it: no status before it looks, the Secret and the time once it minted one."""
  minted = {"secretRef": {"namespace": SYSTEM, "name": f"token-{name}"}, "expiresAt": expires} if expires else {}
  ready = {"type": "Ready", "status": "True" if reason == "Minted" else "False", "reason": reason, "message": message, "lastTransitionTime": created}
  return {"apiVersion": "authentication.getnereus.dev/v1alpha1", "kind": "Token",
          "metadata": {"name": name, "namespace": SYSTEM, "uid": f"uid-{name}", "creationTimestamp": created, "generation": 1},
          "spec": {"repository": repository, "permissions": permissions},
          **({"status": {"observedGeneration": 1, "mandate": "github", **minted, "conditions": [ready]}} if reason else {})}


def minted(name, created, repository, permissions, expires):
  said = ", ".join(f"{key}={level}" for key, level in sorted(permissions.items()))
  return token(name, created, repository, permissions, "Minted", f"a token for {repository} ({said}) is in Secret token-{name} until {expires}", expires)


TOKENS = [
  minted("catalog", "2026-12-20T10:00:00Z", "example/app", {"contents": "read"}, "2026-12-24T12:42:00Z"),
  minted("mirror-docs", "2026-12-22T10:00:00Z", "example/docs", {"contents": "read", "metadata": "read"}, "2026-12-24T12:17:00Z"),
  token("new", "2026-12-24T11:59:00Z", "example/app", {"contents": "read"}),
  token("publish", "2026-12-24T10:00:00Z", "example/app", {"contents": "read", "packages": "write"}, "NotPermitted", NOT_GRANTED),
  token("tools", "2026-12-23T10:00:00Z", "example-labs/tools", {"contents": "read"}, "NotInstalled", NOT_INSTALLED),
]
NAMES = [each["metadata"]["name"] for each in TOKENS]
STATES = ["Ready", "Ready", "Pending", "Failed", "Failed"]
ENTRY = {"name": "authentication", "icon": "fingerprint", "screen": SCREEN, "kinds": {
  "tokens": {"kind": "Token", "owner": False, "served": True, "mandates": [{"name": "github", "nereid": "github", "default": True}]}}}


class Api:
  """GET /v1/authentication/tokens, for a person who may only read; reads is what it answers when it is no list. sent holds every
  request that is no read."""

  def __init__(self, page, reads=None):
    self.items, self.reads, self.asked, self.sent = copy.deepcopy(TOKENS), reads, [], []
    page.route(f"**{deletes.CAN_I}", self.can_i)
    page.route(re.compile(r"/v1/authentication/tokens"), self.answer)

  def can_i(self, route):
    self.asked.append(route.request.post_data_json)
    route.fulfill(status=200, json={"allowed": False})

  def answer(self, route):
    if route.request.method != "GET":
      self.sent.append(route.request.url)
    status, body = self.reads or (200, {"items": self.items})
    route.fulfill(status=status, json=body)

  def named(self, name):
    return next(each for each in self.items if each["metadata"]["name"] == name)


def opened_at(opened, size, name="", scheme="light", reads=None):
  page = opened(size, scheme, api={**reefs.api(more=(ENTRY,)), "/v1/authentication/tokens": (200, {"items": TOKENS})})
  page.locator('#tabs [data-tab="authentication"]').wait_for(state="attached")
  stand = Api(page, reads)
  page.evaluate("(hash) => { location.hash = hash; }", f"#/authentication/tokens/{name}" if name else "#/authentication")
  page.locator(f"{SCREEN_AT} .nk-split:not([data-loading])").wait_for()
  return page, stand


def panel(page, name):
  """One of an opened Token's tabs, pressed when it is not the one that shows."""
  if name != "overview":
    page.locator(f"{SCREEN_AT} .nk-itab-list [role=tab]").last.click()
  found = page.locator(f'{SCREEN_AT} .nk-itab-panel[data-panel="{name}"]:not([inert])')
  found.wait_for()
  return found


def pair(box, label):
  return box.locator(".nk-itab-pairs div", has=box.page.locator("dt", has_text=re.compile(f"^{label}$"))).locator("dd")


def read_again(page):
  page.evaluate("(at) => document.querySelector(at).refresh()", "nereus-reef-screen:not([hidden])")


def test_the_menu_has_the_tokens_in_the_area_security(lists_page):
  opened, expect = lists_page
  page, _ = opened_at(opened, DESKTOP)
  page.evaluate("() => { location.hash = '#/status'; }")
  expect(page.locator("#status")).to_be_visible()
  # One area at a time (#4374): Status expanded its own (#4851).
  page.locator('#tabs button[data-area="security"]').click()
  expect(page.locator('#tabs button[data-area="security"]')).to_have_attribute("aria-expanded", "true")
  kinds = page.locator("#menu-panel-security .menu-kinds", has=page.get_by_role("heading", name="Authentication", exact=True))
  # The Reef's Invitations are in Teams.
  expect(kinds.locator(".menu-row .label")).to_have_text(["Tokens"])
  deletes.shot(page, "tokens-menu", DESKTOP)
  kinds.locator(".menu-row").click()
  expect(page).to_have_url(re.compile("#/authentication/tokens"))
  expect(deletes.rows(page)).to_have_text(NAMES)


@pytest.mark.parametrize("size", SIZES)
def test_the_tokens_are_listed_with_their_states_their_repository_and_what_they_may(lists_page, size):
  opened, expect = lists_page
  page, _ = opened_at(opened, size)
  screen = page.locator(SCREEN_AT)
  expect(deletes.rows(page)).to_have_text(NAMES)
  expect(screen.locator(":is(.nk-pane-row, .nk-data-table tbody) .nk-state-chip")).to_have_text(STATES)
  if size == DESKTOP:
    expect(screen.locator(".nk-data-table tbody tr").nth(1)).to_contain_text(re.compile("mirror-docs.*Platform.*example/docs.*contents=read, metadata=read", re.DOTALL))
  else:
    expect(screen.locator(".nk-pane-row-meta")).to_have_text([
      "example/app · contents=read", "example/docs · contents=read, metadata=read", "example/app · contents=read", "example/app · contents=read, packages=write",
      "example-labs/tools · contents=read"])
  deletes.shot(page, "tokens", size)


@pytest.mark.parametrize("size", SIZES)
def test_a_token_says_what_it_reaches_until_when_and_what_holds_it(lists_page, size):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, "mirror-docs")
  screen = page.locator(SCREEN_AT)
  expect(page.get_by_role("heading", name="mirror-docs").filter(visible=True).first).to_be_visible()
  expect(screen.locator(".nk-itab-list [role=tab]")).to_have_text(["Overview", "Details"])
  overview = panel(page, "overview")
  expect(overview.locator(".nk-itab-lead")).to_have_text(re.compile("^It is for example/docs, with contents=read, metadata=read. Each one works for one hour: this one until Dec 24, 2026"))
  expect(overview.locator(".nk-itab-notice")).to_have_count(0)
  deletes.shot(page, "token", size)
  details = panel(page, "details")
  for label, value in (("Repository", "example/docs"), ("Permissions", "contents=read, metadata=read"), ("Expires", re.compile("Dec 24, 2026")), ("Secret that holds it", "token-mirror-docs"), ("Mandate", "github"), ("Created", re.compile("Dec 22, 2026"))):
    expect(pair(details, label)).to_have_text(value)
  expect(screen).not_to_contain_text(re.compile(rf"namespace|{SYSTEM}", re.IGNORECASE), use_inner_text=True)
  # No action for who has no right to one.
  expect(screen.locator('[data-act="delete"]')).to_have_count(0)
  for word in ("Create", "Edit"):
    expect(screen.get_by_role("button", name=word)).to_have_count(0)
  expect(page.locator(".nk-fab:visible")).to_have_count(0)
  assert {"verb": "delete", "reef": "authentication", "kinds": "tokens"} in stand.asked and stand.sent == []
  deletes.shot(page, "token-details", size)


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("name, reason, message", [("publish", "NotPermitted", NOT_GRANTED), ("tools", "NotInstalled", NOT_INSTALLED)])
def test_a_token_that_was_not_minted_says_why(lists_page, size, name, reason, message):
  opened, expect = lists_page
  page, _ = opened_at(opened, size, name)
  screen = page.locator(SCREEN_AT)
  expect(screen.locator(".nk-itab-head .nk-state-chip")).to_have_text("Failed")
  overview = panel(page, "overview")
  # What it is claims no time of one that has none; the notice says what is wrong.
  expect(overview.locator(".nk-itab-lead")).to_have_text(re.compile("^It is for example.* Each one works for one hour.$"))
  notice = overview.locator(".nk-itab-notice")
  expect(notice).to_contain_text("It could not be made: it has no credential to give.")
  expect(notice).to_contain_text(message)
  expect(notice).to_have_attribute("data-tone", "error")
  deletes.shot(page, f"token-{name}", size)
  details = panel(page, "details")
  expect(pair(details, "Expires")).to_have_text("Not minted")
  # Nothing holds one that was not minted.
  expect(details.locator("dt", has_text="Secret that holds it")).to_have_count(0)


@pytest.mark.parametrize("reason, message", [("MandateNotReady", NOT_READY), ("Unreachable", UNREACHABLE)])
def test_a_token_its_nereid_tries_again_is_on_its_way_and_keeps_the_one_it_has(lists_page, reason, message):
  """The one minted before works until its time, so its Secret and its time stay."""
  opened, expect = lists_page
  page, stand = opened_at(opened, PHONE, "catalog")
  stand.named("catalog")["status"]["conditions"][0].update(status="False", reason=reason, message=message)
  read_again(page)
  screen = page.locator(SCREEN_AT)
  expect(screen.locator(".nk-itab-head .nk-state-chip")).to_have_text("Pending")
  overview = panel(page, "overview")
  notice = overview.locator(".nk-itab-notice")
  expect(notice).to_contain_text("Not renewed yet: the one it has works until Dec 24, 2026")
  expect(notice).to_contain_text(message)
  expect(notice).not_to_have_attribute("data-tone", "error")
  details = panel(page, "details")
  expect(pair(details, "Expires")).to_have_text(re.compile("Dec 24, 2026"))
  expect(pair(details, "Secret that holds it")).to_have_text("token-catalog")


@pytest.mark.parametrize("size", SIZES)
def test_a_failed_read_says_so_and_who_may_not_list_is_told(lists_page, size):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, reads=(503, {"error": {"code": "ReefMissing", "message": "no"}}))
  screen = page.locator(SCREEN_AT)
  expect(screen.locator(".nk-pane-rows .nk-empty-title")).to_have_text("The tokens could not be read")
  deletes.shot(page, "tokens-failed", size)
  stand.reads = (403, reefs.FORBIDDEN)
  screen.locator(".nk-pane-rows").get_by_role("button", name="Retry").click()
  expect(screen.locator(".nk-pane-rows .nk-empty-title")).to_have_text("You have no access to Tokens here.")
  stand.reads = (200, {"items": []})
  read_again(page)
  expect(screen.locator(".nk-pane-rows")).to_contain_text("A token is a credential of one hour for one repository, renewed by itself.")
  stand.reads = None
  read_again(page)
  expect(deletes.rows(page)).to_have_count(len(NAMES))


@pytest.mark.parametrize("size", [PHONE, SHORT])
def test_the_screen_in_portuguese(lists_page, size):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, "catalog")
  page.evaluate("() => { for (const each of document.querySelectorAll('nereus-reef-screen')) each.lang = 'pt-BR'; }")
  screen = page.locator(SCREEN_AT)
  expect(panel(page, "overview").locator(".nk-itab-lead")).to_have_text(re.compile("^É para example/app, com contents=read. Cada um funciona por uma hora: este até "))
  deletes.shot(page, "token-pt", size)
  details = panel(page, "details")
  for label in ("Repositório", "Permissões", "Expira", "Secret que o guarda", "Mandate"):
    expect(pair(details, label)).to_have_count(1)
  page.evaluate("() => { location.hash = '#/authentication/tokens/tools'; }")
  expect(panel(page, "overview").locator(".nk-itab-notice")).to_contain_text("Não foi possível emitir: não tem credencial para dar.")
  stand.reads = (200, {"items": []})
  read_again(page)
  expect(screen.locator(".nk-pane-rows")).to_contain_text("Um token é uma credencial de uma hora para um repositório, renovada sozinha.")


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("size", [PHONE, DESKTOP])
@pytest.mark.parametrize("name", ["", "tools"])
def test_the_screen_matches_its_baseline(lists_page, name, size, scheme):
  """The list, a table on a desktop, and one that was not minted with its notice."""
  opened, _ = lists_page
  page, _ = opened_at(opened, size, name, scheme=scheme)
  baseline.matches(page, lists.name_of("reef-authentication-item" if name else "reef-authentication", size, scheme))
