"""The secrets Reef's Vaults, Secrets and Bindings (#4584) in the real portal (#3743), drawn by static/reef-screen.js from the declaration this
repository ships (cli/src/nereus/interfaces/secrets/screen.yaml), on a stand-in API: each kind's list with its states, an opened
item with its facts, why it is not Ready, what it points at and what is in it, and Delete, a Secret's by its vault and name; who
may not delete sees none of it; a read that fails and a delete that is refused say why. No list, item or dialog draws an envelope.
What the module does for any Reef is held by test_reef_screen_browser.py and test_reef_screen_delete_browser.py. At 390 x 844,
412 x 640 and 1440 x 900. NEREUS_UPDATE_BASELINES=1 writes the baselines again (docs/agent/decks.md); NEREUS_SHOTS=<folder> keeps
a picture of each step. Skips when there is no browser."""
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
CONTRACT = REPO / "cli" / "src" / "nereus" / "interfaces" / "secrets"
SCREEN = yaml.safe_load((CONTRACT / "screen.yaml").read_text().replace("API_GROUP", "core.example.com"))["spec"]["screen"]
SCREEN_AT = "nereus-reef-screen:visible"
SYSTEM = "nereus-system"
KEY_A, KEY_B = "SHA256:Zm9vYmFyYmF6cXV4c2FtcGxlb25lMTIzNDU2Nzg5MGFi", "SHA256:c2FtcGxldHdvYW5vdGhlcmtleTk4NzY1NDMyMTBhYmNk"
# The messages the openbao Nereid writes (controllers/openbao/openbao.py).
PERSISTENT = "OpenBao keeps its key and values on its volume: a restart changes neither"
WAITS = "Mandate fresh has no public key yet: the openbao Nereid publishes it once its Transit key exists."
MISMATCH = (f"Keys password, username were encrypted with another key than the vault's, {KEY_A}: the file was made for another key, or OpenBao lost its volume and the "
            "values with it. Run 'nereus secrets create ... --dry-run --output yaml' again, then apply the file.")
NO_VAULT = "Vault old does not exist: create it with 'nereus secrets vault create old'."
CLI_WRITES = "A value is written with the CLI, which encrypts it on your machine."


def ready(item, status, state, reason, message):
  """The status with its Ready condition and the generation looked at, as write_status writes it."""
  condition = {"type": "Ready", "status": "True" if state else "False", "reason": reason, "message": message, "lastTransitionTime": item["metadata"]["creationTimestamp"]}
  return {**item, "status": {**status, "conditions": [condition], "observedGeneration": 1}}


def thing(kind, name, created, spec):
  return {"apiVersion": "secrets.getnereus.dev/v1alpha1", "kind": kind, "spec": spec, "status": {},
          "metadata": {"name": name, "namespace": SYSTEM, "uid": f"uid-{kind}-{name}", "creationTimestamp": created, "generation": 1}}


def vault(name, created, holds=None, key=None, version=1, mandate="openbao", allows=(), **more):
  """A Vault as its Nereid writes it, with no phase, and as the API answers it by the Environments it allows (nereus.secrets_service, vaults_in): no
  namespace, and more, what it says of the rest. holds None: not looked at yet."""
  item = thing("Vault", name, created, {"allowedEnvironments": list(allows)})
  del item["metadata"]["namespace"]
  if holds is None:
    return {**item, "status": more}
  status = {"nereid": "openbao", "mandate": mandate, "secrets": holds, **more}
  if not key:
    return ready(item, status, False, "KeyMissing", WAITS)
  return ready(item, {**status, "publicKey": {"fingerprint": key, "version": version}}, True, "KeyPublished", f"Secrets are encrypted with the key of Mandate {mandate} and stored in OpenBao. {PERSISTENT}.")


def secret(of, name, created, keys, version=None, reason="Stored", message="", updated=None):
  """A Secret as the API answers it, without_values (nereus.secrets_service): its keys' names in the place of the envelopes."""
  item = thing("Secret", f"{of}.{name}", created, {"vault": of, "keys": sorted(keys)})
  base = {"nereid": "openbao", "mandate": "openbao", "keys": sorted(keys)}
  if not version:
    return ready(item, {**base, "phase": "Failed"}, False, reason, message)
  path = f"secret/nereus/{of}/{name}"
  stored = f"Stored the {len(keys)} keys as version {version} of {path} in OpenBao."
  return ready(item, {**base, "phase": "Ready", "version": version, "location": f"openbao: {path}", "updatedAt": updated}, True, "Stored", stored)


VAULTS = [
  vault("default", "2026-11-02T10:00:00Z", 2, KEY_A, allowsPlatform=True),
  vault("new", "2026-12-24T11:00:00Z", allowsPlatform=True),
  vault("payments", "2026-12-24T10:00:00Z", 0, mandate="fresh", allows=["dev"]),
  vault("team-a", "2026-12-01T10:00:00Z", 1, KEY_B, version=2, allows=["dev", "staging"], allowsOthers=True),
]
SECRETS = [
  secret("default", "github-app", "2026-11-02T10:14:00Z", ["APP_ID", "private-key"], "1", updated="2026-11-02T10:14:10Z"),
  secret("default", "google-oauth", "2026-11-02T10:20:00Z", ["GOOGLE_CLIENT_ID", "GOOGLE_CLIENT_SECRET"], "3", updated="2026-12-20T16:02:00Z"),
  secret("old", "webhook", "2026-12-18T11:45:00Z", ["signing-key"], reason="VaultMissing", message=NO_VAULT),
  secret("team-a", "smtp", "2026-12-01T09:30:00Z", ["username", "password"], reason="KeyMismatch", message=MISMATCH),
]


def binding(name, environment, secret_, created="2026-12-20T09:00:00Z", version=None, reason="Delivered", message="", **metadata):
  """A SecretBinding as the API answers it by its Environment (nereus.environment_view): status.environment, none in no Environment, and no namespace."""
  item = thing("SecretBinding", name, created, {"secret": secret_})
  item["metadata"] = {**{key: value for key, value in item["metadata"].items() if key != "namespace"}, "uid": f"uid-binding-{environment}-{name}", **metadata}
  placed = {"nereid": "openbao", "mandate": "openbao", **({"environment": environment} if environment else {})}
  if not version:
    return ready(item, {**placed, "phase": "Failed"}, False, reason, message)
  return ready(item, {**placed, "phase": "Ready", "version": version, "lastDeliveredAt": "2026-12-20T16:03:00Z"}, True, "Delivered", f"Delivered version {version}.")


NOT_ALLOWED = "Its vault does not allow environment staging: an administrator allows it."
# As the API gives them: by name, then by Environment.
BINDINGS = [
  binding("app", "dev", "default/google-oauth", version="3"),
  binding("app", "staging", "default/google-oauth", reason="NamespaceNotAllowed", message=NOT_ALLOWED),
  binding("app", "", "default/github-app", version="1"),
  binding("mailer", "dev", "team-a/smtp", reason="SecretMissing", message="Secret team-a/smtp does not exist: create it in vault team-a, or bind another secret."),
]
BINDING_NAMES = ["dev/app", "staging/app", "app", "dev/mailer"]
NO_ENVIRONMENT = "Not in an Environment"
VAULT_NAMES = [each["metadata"]["name"] for each in VAULTS]
SECRET_NAMES = ["default/github-app", "default/google-oauth", "old/webhook", "team-a/smtp"]
SERVED = {"owner": False, "served": True, "mandates": [{"name": "openbao", "nereid": "openbao", "default": True}]}
ENTRY = {"name": "secrets", "icon": "shield", "screen": SCREEN, "kinds": {"vaults": {"kind": "Vault", "environments": ".spec.allowedEnvironments", **SERVED}, "secrets": {"kind": "Secret", **SERVED}, "secretbindings": {"kind": "SecretBinding", "route": "bindings", "in": "environment", **SERVED}}}
# What the API answers of a delete it refuses (nereus.secrets_service, vault_delete and refuse_used).
HOLDS = (409, {"error": {"code": "InUse", "message": "secrets/vaults/default holds secrets github-app, google-oauth. Delete them first:\n  nereus secrets delete default/github-app\n  nereus secrets delete default/google-oauth"}})
USED = (409, {"error": {"code": "InUse", "message": "secrets/vaults/default/secrets/google-oauth is used by 1 binding: identity/keycloak-google. Delete it first:\n  nereus secrets binding delete keycloak-google --namespace identity"}})


class Api(deletes.Api):
  """The secrets Reef's own routes on the stand-in of the delete's tests; reads is what a list answers when it is no list."""

  def __init__(self, page, may, held=None, stays=False):
    self.items, self.may, self.held, self.stays, self.reads = copy.deepcopy({"vaults": VAULTS, "secrets": SECRETS, "bindings": BINDINGS}), may, held, stays, None
    self.asked, self.sent, self.waiting, self.hold = [], [], [], False
    page.route(f"**{deletes.CAN_I}", self.can_i)
    page.route(re.compile(r"/v1/secrets/(vaults|secrets)(/[^/?]+)?(\?.*)?$"), self.answer)
    page.route(re.compile(r"/v1/secrets/bindings"), self.by_environment)

  def can_i(self, route):
    """may: yes or no to all, or the one verb the person has."""
    if not isinstance(self.may, str):
      return super().can_i(route)
    self.asked.append(route.request.post_data_json)
    return route.fulfill(status=200, json={"allowed": self.asked[-1]["verb"] == self.may})

  def answer(self, route):
    plural, name, query = re.search(r"/v1/secrets/(\w+)(?:/([^/?]+))?(\?.*)?$", route.request.url.replace("%2A", "*")).groups()
    # A list of Vaults is asked by the Environments they allow alone.
    assert query == ("?environment=*" if plural == "vaults" and not name else None), route.request.url
    if route.request.method == "DELETE":
      self.sent.append(f"{plural}/{name}")
      self.deleted(route, plural, name)
    elif self.reads:
      route.fulfill(status=self.reads[0], json=self.reads[1])
    else:
      route.fulfill(status=200, json={"items": self.items[plural]})

  def by_environment(self, route):
    """The Bindings, asked by their Environment alone: any other address is one the portal never sends."""
    found = re.search(r"/v1/secrets/bindings(?:/([a-z0-9-]+))?\?environment=([a-z0-9-]+|\*)$", route.request.url.replace("%2A", "*"))
    assert found, route.request.url
    name, environment = found.groups()
    if route.request.method != "DELETE":
      assert (name, environment) == (None, "*"), route.request.url
      route.fulfill(status=self.reads[0], json=self.reads[1]) if self.reads else route.fulfill(status=200, json={"items": self.items["bindings"]})
      return
    self.sent.append(f"bindings/{name}?environment={environment}")
    if self.held:
      route.fulfill(status=self.held[0], json=self.held[1])
      return
    self.items["bindings"] = [each for each in self.items["bindings"] if (each["metadata"]["name"], each["status"].get("environment")) != (name, environment)]
    route.fulfill(status=200, json={"result": "deleted"})


def opened_at(opened, size, at="vaults", may=True, scheme="light", reads=None, **api):
  """at: a kind, or <kind>/<object name>."""
  page = opened(size, scheme, api={**reefs.api(more=(ENTRY,)), "/v1/secrets/vaults?environment=*": (200, {"items": VAULTS}), "/v1/secrets/secrets": (200, {"items": SECRETS}), "/v1/secrets/bindings": (200, {"items": BINDINGS})})
  page.locator('#tabs [data-tab="secrets"]').wait_for(state="attached")
  stand = Api(page, may, **api)
  stand.reads = reads
  page.evaluate("(hash) => { location.hash = hash; }", f"#/secrets/{at}")
  page.locator(f"{SCREEN_AT} .nk-split:not([data-loading])").wait_for()
  if "/" in at:
    page.locator(f'{SCREEN_AT}[data-can-delete="known"]').wait_for(timeout=8000)
  return page, stand


def read_again(page):
  page.evaluate("(at) => document.querySelector(at).refresh()", "nereus-reef-screen:not([hidden])")


def in_portuguese(page):
  page.evaluate("() => { for (const each of document.querySelectorAll('nereus-reef-screen')) each.lang = 'pt-BR'; }")


def colour(chip):
  return chip.evaluate("(node) => getComputedStyle(node).color")


def test_the_menu_has_vaults_and_secrets_and_bindings_in_the_area_security(lists_page):
  opened, expect = lists_page
  page, _ = opened_at(opened, DESKTOP)
  page.evaluate("() => { location.hash = '#/status'; }")
  expect(page.locator("#status")).to_be_visible()
  # One area at a time (#4374): Status expanded its own (#4851).
  page.locator('#tabs button[data-area="security"]').click()
  expect(page.locator('#tabs button[data-area="security"]')).to_have_attribute("aria-expanded", "true")
  kinds = page.locator("#menu-panel-security .menu-kinds", has=page.get_by_role("heading", name="Secrets", exact=True))
  expect(kinds.locator(".menu-row .label")).to_have_text(["Vaults", "Secrets", "Bindings"])
  deletes.shot(page, "menu", DESKTOP)
  kinds.locator(".menu-row").nth(1).click()
  expect(page).to_have_url(re.compile("#/secrets/secrets"))
  expect(deletes.rows(page)).to_have_text(SECRET_NAMES)


@pytest.mark.parametrize("size", SIZES)
def test_the_vaults_are_listed_with_their_states_and_what_they_hold(lists_page, size):
  opened, expect = lists_page
  page, _ = opened_at(opened, size)
  screen = page.locator(SCREEN_AT)
  expect(deletes.rows(page)).to_have_text(VAULT_NAMES)
  chips = screen.locator(".nk-pane-row .nk-state-chip")
  expect(chips).to_have_text(["Ready", "Pending", "Waiting", "Ready"])
  expect(screen.locator(".nk-pane-row-meta")).to_have_text(["secrets: 2 · The platform only", "The platform only", "secrets: 0 · dev", "secrets: 1 · dev, staging, others not shown"])
  # One that waits for its key has the tone of what is on its way.
  done, pending, waits, _ = [colour(chip) for chip in chips.all()]
  assert waits == pending != done
  expect(screen).not_to_contain_text(re.compile(rf"namespace|{SYSTEM}|identity|tools", re.IGNORECASE), use_inner_text=True)
  deletes.shot(page, "vaults", size)


@pytest.mark.parametrize("size", SIZES)
def test_the_secrets_are_listed_by_their_vault_and_name(lists_page, size):
  opened, expect = lists_page
  page, _ = opened_at(opened, size, "secrets")
  screen = page.locator(SCREEN_AT)
  expect(deletes.rows(page)).to_have_text(SECRET_NAMES)
  chips = screen.locator(".nk-pane-row .nk-state-chip")
  expect(chips).to_have_text(["Ready", "Ready", "Failed", "Failed"])
  expect(screen.locator(".nk-pane-row-meta")).to_have_text([
    "version 1 · APP_ID, private-key", "version 3 · GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET", "signing-key", "password, username"])
  assert colour(chips.first) != colour(chips.last)
  deletes.shot(page, "secrets", size)


@pytest.mark.parametrize("size", SIZES)
def test_a_vault_says_its_key_and_opens_its_secrets(lists_page, size):
  opened, expect = lists_page
  page, _ = opened_at(opened, size, "vaults/default")
  screen = page.locator(SCREEN_AT)
  expect(screen.locator(".nk-item-title")).to_contain_text("default")
  expect(screen.locator(".nk-facts dt")).to_have_text(["Secrets", "Environments", "Key version"])
  expect(screen.locator(".nk-facts dd")).to_have_text(["2", "The platform only", "1"])
  expect(screen.locator(".nk-about dt")).to_have_text(["Name", "Secrets", "Environments", "Key version", "Key fingerprint", "Mandate", "Created"])
  expect(screen.locator(".nk-about dd")).to_have_text(["default", "2", "The platform only", "1", KEY_A, "openbao", re.compile("Nov 2, 2026")])
  expect(screen.locator(".nk-item-head .nk-notice")).to_be_hidden()
  held = screen.locator("a.nk-row", has_text="Lives in this vault")
  expect(held).to_have_text(["secret/default/github-appLives in this vault", "secret/default/google-oauthLives in this vault"])
  expect(screen.locator("a.nk-row", has_text="The Nereid that looks after it")).to_have_attribute("href", "#/nereids/secrets/openbao")
  deletes.shot(page, "vault", size)
  held.last.click()
  expect(page).to_have_url(re.compile(r"#/secrets/secrets/default\.google-oauth$"))
  expect(screen.locator(".nk-item-title")).to_contain_text("default/google-oauth")


@pytest.mark.parametrize("size", SIZES)
def test_a_vault_says_the_environments_it_allows_and_that_there_are_others(lists_page, size):
  opened, expect = lists_page
  page, _ = opened_at(opened, size, "vaults/team-a")
  screen = page.locator(SCREEN_AT)
  expect(screen.locator(".nk-facts dd").nth(1)).to_have_text("dev, staging, others not shown")
  expect(screen.locator(".nk-row", has_text="Its secrets may be given there")).to_have_count(2)
  in_portuguese(page)
  expect(screen.locator(".nk-facts dd").nth(1)).to_have_text("dev, staging, outros não mostrados")
  expect(screen).not_to_contain_text(re.compile("namespace", re.IGNORECASE), use_inner_text=True)
  deletes.shot(page, "vault-others", size)


@pytest.mark.parametrize("size", SIZES)
def test_a_vault_that_waits_for_its_key_says_so_and_is_no_failure(lists_page, size):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, "vaults/payments")
  screen = page.locator(SCREEN_AT)
  chip, notice = screen.locator(".nk-item-head .nk-state-chip"), screen.locator(".nk-item-head .nk-notice")
  expect(chip).to_have_text("Waiting")
  expect(notice).to_have_text(f"Waiting. {WAITS}")
  expect(notice).to_have_attribute("data-tone", "neutral")
  expect(screen.locator(".nk-facts dd")).to_have_text(["0", "dev", "None yet"])
  deletes.shot(page, "vault-waits", size)
  # Then its Nereid publishes the key.
  stand.items["vaults"][2]["status"] = copy.deepcopy(VAULTS[0]["status"])
  read_again(page)
  expect(chip).to_have_text("Ready")
  expect(notice).to_be_hidden()


@pytest.mark.parametrize("size", SIZES)
def test_a_secret_says_its_vault_its_version_and_the_names_of_its_keys(lists_page, size):
  opened, expect = lists_page
  page, _ = opened_at(opened, size, "secrets/default.google-oauth")
  screen = page.locator(SCREEN_AT)
  expect(screen.locator(".nk-item-title")).to_contain_text("default/google-oauth")
  expect(screen.locator(".nk-facts dt")).to_have_text(["Vault", "Version"])
  expect(screen.locator(".nk-facts dd")).to_have_text(["default", "3"])
  expect(screen.locator(".nk-about dt")).to_have_text(["Name", "Vault", "Version", "Stored at", "Updated", "Mandate", "Created"])
  expect(screen.locator(".nk-about dd")).to_have_text([
    "default/google-oauth", "default", "3", "openbao: secret/nereus/default/google-oauth", re.compile("Dec 20, 2026"), "openbao", re.compile("Nov 2, 2026")])
  expect(screen.locator(".nk-element-name")).to_have_text(["GOOGLE_CLIENT_ID", "GOOGLE_CLIENT_SECRET"])
  expect(screen.locator(".nk-element-value")).to_have_count(0)
  expect(screen.locator(".nk-card-foot")).to_have_text([CLI_WRITES])
  expect(screen.locator(".nk-subjects-side .nk-row")).to_have_text(["vault/defaultWhere it lives", "openbaoThe Nereid that looks after it"])
  expect(screen.locator(".nk-item-head .nk-notice")).to_be_hidden()
  expect(screen).not_to_contain_text(re.compile(rf"namespace|{SYSTEM}", re.IGNORECASE), use_inner_text=True)
  deletes.shot(page, "secret", size)
  screen.locator(".nk-subjects-side .nk-row").last.scroll_into_view_if_needed()
  deletes.shot(page, "secret-end", size)
  screen.locator("a.nk-row", has_text="Where it lives").click()
  expect(page).to_have_url(re.compile("#/secrets/vaults/default$"))


@pytest.mark.parametrize("name, words", [("old.webhook", NO_VAULT), ("team-a.smtp", MISMATCH)])
@pytest.mark.parametrize("size", SIZES)
def test_a_secret_that_is_not_stored_says_why(lists_page, size, name, words):
  opened, expect = lists_page
  page, _ = opened_at(opened, size, f"secrets/{name}")
  screen = page.locator(SCREEN_AT)
  notice = screen.locator(".nk-item-head .nk-notice")
  expect(notice).to_have_text(words)
  expect(notice).to_have_attribute("data-tone", "error")
  expect(screen.locator(".nk-item-head .nk-state-chip")).to_have_text("Failed")
  expect(screen.locator(".nk-facts dd")).to_have_text([name.split(".")[0], "None yet"])
  # Nothing is stored, so no place and no time of it.
  expect(screen.locator(".nk-about dt", has_text=re.compile("Stored at|Updated"))).to_have_count(0)
  deletes.shot(page, f"secret-{name}", size)


def test_no_list_item_or_dialog_draws_an_envelope(lists_page):
  """The API leaves the values and their envelopes out of every answer, which its own test holds (api/test_secrets_routes.py,
  test_a_secret_is_stored_as_it_came_and_answered_without_its_values): Show YAML shows that answer, with the keys' names. The list, the
  item and the delete's dialog read no field of an envelope, so one put in the answer here is in none of them."""
  opened, expect = lists_page
  page, stand = opened_at(opened, DESKTOP, "secrets/default.google-oauth")
  screen = page.locator(SCREEN_AT)
  screen.get_by_role("button", name="Show YAML").click()
  code = page.locator(".nk-dialog, [role=dialog]").last
  expect(code).to_contain_text("GOOGLE_CLIENT_SECRET")
  expect(code).not_to_contain_text(re.compile("ciphertext|wrappedKey|nonce"))
  page.keyboard.press("Escape")
  sealed = {"fingerprint": "SHA256:sealed-fingerprint", "wrappedKey": "sealed-wrapped-key", "nonce": "sealed-nonce", "ciphertext": "sealed-ciphertext"}
  held = stand.items["secrets"][1]
  held["spec"]["data"] = {"GOOGLE_CLIENT_ID": sealed, "GOOGLE_CLIENT_SECRET": sealed}
  held["status"]["version"] = "4"
  read_again(page)
  expect(screen.locator(".nk-facts dd")).to_have_text(["default", "4"])
  expect(page.locator("body")).not_to_contain_text("sealed")
  in_portuguese(page)
  expect(screen.locator(".nk-facts dt")).to_have_text(["Vault", "Versão"])
  expect(page.locator("body")).not_to_contain_text("sealed")
  deletes.press(page)
  deletes.dialog_in(page, expect)
  expect(page.locator("body")).not_to_contain_text("sealed")


def test_a_changed_secret_is_not_ready_until_its_nereid_looks(lists_page):
  opened, expect = lists_page
  page, stand = opened_at(opened, DESKTOP, "secrets/default.google-oauth")
  chip = page.locator(f"{SCREEN_AT} .nk-item-head .nk-state-chip")
  expect(chip).to_have_text("Ready")
  stand.items["secrets"][1]["metadata"]["generation"] = 2
  read_again(page)
  expect(chip).to_have_text("Pending")
  stand.items["secrets"][1]["status"]["observedGeneration"] = 2
  read_again(page)
  expect(chip).to_have_text("Ready")


@pytest.mark.parametrize("size", SIZES)
def test_delete_a_secret_asks_for_its_vault_and_name(lists_page, size):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, "secrets/default.google-oauth")
  assert stand.asked[-1] == {"verb": "delete", "reef": "secrets", "kinds": "secrets"}
  deletes.press(page)
  box = deletes.dialog_in(page, expect)
  expect(box.locator("h2")).to_have_text("Delete default/google-oauth?")
  expect(box.locator(".project-delete-text")).to_have_text("Every version of its value is destroyed. This cannot be undone.")
  for wrong in ("google-oauth", "default.google-oauth", "default/github-app"):
    box.locator("input").fill(wrong)
    expect(box.locator('[data-act="ok"]')).to_be_disabled()
  deletes.fits(page, expect, box)
  deletes.shot(page, "delete-secret", size)
  deletes.confirm(page, "default/google-oauth")
  expect(box).to_have_count(0)
  expect(page.locator(".nk-outcome-said")).to_have_text("default/google-oauth deleted")
  expect(deletes.rows(page)).to_have_text([each for each in SECRET_NAMES if each != "default/google-oauth"])
  assert stand.sent == ["secrets/default.google-oauth"]


@pytest.mark.parametrize("size", SIZES)
def test_delete_an_empty_vault(lists_page, size):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, "vaults/payments")
  assert stand.asked[-1] == {"verb": "delete", "reef": "secrets", "kinds": "vaults"}
  deletes.press(page)
  box = deletes.dialog_in(page, expect)
  expect(box.locator("h2")).to_have_text("Delete payments?")
  expect(box.locator(".project-delete-text")).to_have_text("Only an empty vault is deleted. Nothing else goes with it.")
  deletes.fits(page, expect, box)
  deletes.shot(page, "delete-vault", size)
  deletes.confirm(page, "payments")
  expect(page.locator(".nk-outcome-said")).to_have_text("payments deleted")
  expect(deletes.rows(page)).to_have_text(["default", "new", "team-a"])
  assert stand.sent == ["vaults/payments"]


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("at, name, held, words", [
  ("vaults/default", "default", HOLDS, "secrets/vaults/default holds secrets github-app, google-oauth."),
  # Any or no namespace before the binding: how the API names it is its own (#3774).
  ("secrets/default.google-oauth", "default/google-oauth", USED, re.compile(r"google-oauth is used by 1 binding: \S*keycloak-google\.$")),
])
def test_a_delete_of_what_is_in_use_names_what_uses_it(lists_page, size, at, name, held, words):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, at, held=held)
  deletes.press(page)
  deletes.confirm(page, name)
  box = deletes.dialog_in(page, expect, "held")
  expect(box.locator("h2")).to_have_text(f"{name} cannot be deleted yet")
  expect(box.locator(".project-delete-text")).to_have_text(words)
  deletes.fits(page, expect, box)
  deletes.shot(page, f"held-{at.split('/')[0]}", size)
  box.locator('[data-act="cancel"]').click()
  expect(page.locator(f"{SCREEN_AT} .nk-item-title")).to_contain_text(name)
  assert (len(stand.items["vaults"]), len(stand.items["secrets"])) == (len(VAULTS), len(SECRETS))


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("held, words", [
  ((403, reefs.FORBIDDEN), "You may not delete default/github-app: ask an administrator."),
  ((503, {"error": {"code": "ReefMissing", "message": "raw words"}}), "The API failed: try again."),
  ("abort", "The connection dropped before the API answered."),
])
def test_a_delete_that_fails_says_why_and_the_secret_stays(lists_page, size, held, words):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, "secrets/default.github-app", held=held)
  deletes.press(page)
  deletes.confirm(page, "default/github-app")
  box = page.locator(deletes.DIALOG)
  panel = deletes.refusal(page, expect, "default/github-app", held, words)
  deletes.go_back(expect, panel)
  box.locator('[data-act="cancel"]').click()
  expect(page.locator(f"{SCREEN_AT} .nk-item-title")).to_contain_text("default/github-app")
  assert len(stand.items["secrets"]) == len(SECRETS)


def test_a_secret_whose_values_could_not_be_destroyed_stays_deleting_and_says_why(lists_page):
  opened, expect = lists_page
  page, stand = opened_at(opened, DESKTOP, "secrets/default.google-oauth", stays=True)
  deletes.press(page)
  deletes.confirm(page, "default/google-oauth")
  chip = page.locator(f"{SCREEN_AT} .nk-item-head .nk-state-chip")
  expect(chip).to_have_text("Deleting")
  expect(page.locator(f'{SCREEN_AT} [data-act="delete"]')).to_have_count(0)
  why = "Could not destroy the versions of secret/nereus/default/google-oauth (503): they are left, and the secret keeps its finalizer secrets.getnereus.dev/cleanup."
  stand.items["secrets"][1]["status"]["conditions"][0].update(status="False", reason="CleanupFailed", message=why)
  read_again(page)
  expect(page.locator(f"{SCREEN_AT} .nk-item-head .nk-notice:visible")).to_have_text(why)
  expect(chip).to_have_text("Deleting")


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("may", [False, "apply"])
@pytest.mark.parametrize("at", ["vaults/default", "secrets/default.google-oauth"])
def test_who_may_not_delete_reads_it_all_and_sees_no_action(lists_page, size, may, at):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, at, may=may)
  screen = page.locator(SCREEN_AT)
  expect(screen.locator(".nk-facts dd").first).to_have_text("2" if at.startswith("vaults") else "default")
  expect(screen.locator('[data-act="delete"]')).to_have_count(0)
  # What to do in the place of an edit is said to who may do it.
  expect(screen.locator(".nk-card-foot")).to_have_count(0)
  for name in ("Create", "Edit"):
    expect(screen.get_by_role("button", name=name)).to_have_count(0)
  expect(page.locator(".nk-fab:visible")).to_have_count(0)
  assert stand.asked and stand.sent == []


@pytest.mark.parametrize("at", ["vaults/default", "secrets/default.google-oauth"])
def test_who_may_delete_and_no_more_sees_delete(lists_page, at):
  opened, expect = lists_page
  page, _ = opened_at(opened, DESKTOP, at, may="delete")
  expect(page.locator(f'{SCREEN_AT} .nk-item-bar [data-act="delete"]')).to_have_count(1)


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("plural, title, empty", [
  ("vaults", "Vaults", "A vault holds a team's secrets, encrypted."),
  ("secrets", "Secrets", "A secret is a set of keys whose values only its vault's Nereid opens."),
])
def test_a_failed_read_says_so_and_who_may_not_list_is_told(lists_page, size, plural, title, empty):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, plural, reads=(503, {"error": {"code": "ReefMissing", "message": "no"}}))
  blank = page.locator(f"{SCREEN_AT} .nk-pane-rows")
  expect(blank.locator(".nk-empty-title")).to_have_text(f"The {plural} could not be read")
  deletes.shot(page, f"failed-{plural}", size)
  stand.reads = (403, reefs.FORBIDDEN)
  blank.get_by_role("button", name="Retry").click()
  expect(blank.locator(".nk-empty-title")).to_have_text(f"You have no access to {title} here.")
  stand.reads = (200, {"items": []})
  read_again(page)
  expect(blank).to_contain_text(empty)
  deletes.shot(page, f"empty-{plural}", size)
  stand.reads = None
  read_again(page)
  expect(deletes.rows(page)).to_have_count(4)


@pytest.mark.parametrize("size", [PHONE, SHORT])
def test_a_secret_in_portuguese(lists_page, size):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, "secrets/default.google-oauth")
  in_portuguese(page)
  screen = page.locator(SCREEN_AT)
  expect(screen.locator(".nk-facts dt")).to_have_text(["Vault", "Versão"])
  expect(screen.locator(".nk-about dt")).to_have_text(["Nome", "Vault", "Versão", "Guardado em", "Atualização", "Mandate", "Criação"])
  expect(screen.locator(".nk-card-foot")).to_have_text(["Um valor é escrito com a CLI, que o criptografa na sua máquina."])
  expect(screen.locator(".nk-subjects-side .nk-row").first).to_have_text("vault/defaultOnde fica")
  expect(screen.get_by_role("heading", name=re.compile("^Chaves"))).to_have_count(1)
  expect(screen.locator(".nk-pane-row-meta").first).to_have_text("versão 1 · APP_ID, private-key")
  deletes.shot(page, "secret-pt", size)
  deletes.press(page)
  box = deletes.dialog_in(page, expect)
  expect(box.locator(".project-delete-text")).to_have_text("Toda versão do valor é destruída. Isso não pode ser desfeito.")
  deletes.fits(page, expect, box)
  box.locator('[data-act="cancel"]').click()
  page.evaluate("() => { location.hash = '#/secrets/secrets/team-a.smtp'; }")
  expect(screen.locator(".nk-facts dd")).to_have_text(["team-a", "Nenhuma ainda"])
  # One its Nereid did not look at yet has no keys to name.
  stand.items["secrets"][3]["status"] = {}
  read_again(page)
  expect(screen.locator(".nk-card-foot").first).to_have_text("Nenhuma ainda")
  stand.reads = (200, {"items": []})
  read_again(page)
  expect(screen.locator(".nk-pane-rows")).to_contain_text("Um secret é um conjunto de chaves cujos valores só a Nereid do vault abre.")


@pytest.mark.parametrize("size", [PHONE, SHORT])
def test_a_vault_in_portuguese(lists_page, size):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, "vaults/default")
  in_portuguese(page)
  screen = page.locator(SCREEN_AT)
  expect(screen.locator(".nk-facts dt")).to_have_text(["Secrets", "Ambientes", "Versão da chave"])
  expect(screen.locator(".nk-about dt")).to_have_text(["Nome", "Secrets", "Ambientes", "Versão da chave", "Fingerprint da chave", "Mandate", "Criação"])
  expect(screen.locator("a.nk-row", has_text="Fica neste vault")).to_have_count(2)
  expect(screen.locator(".nk-pane-row .nk-state-chip")).to_have_text(["Pronto", "Pendente", "Aguardando", "Pronto"])
  expect(screen.locator(".nk-pane-row-meta").first).to_have_text("secrets: 2 · Só a plataforma")
  deletes.press(page)
  box = deletes.dialog_in(page, expect)
  expect(box.locator(".project-delete-text")).to_have_text("Só um vault vazio é apagado. Nada mais é apagado junto.")
  deletes.fits(page, expect, box)
  box.locator('[data-act="cancel"]').click()
  page.evaluate("() => { location.hash = '#/secrets/vaults/payments'; }")
  expect(screen.locator(".nk-facts dd")).to_have_text(["0", "dev", "Nenhuma ainda"])
  stand.reads = (200, {"items": []})
  read_again(page)
  expect(screen.locator(".nk-pane-rows")).to_contain_text("Um vault guarda os secrets de um time, criptografados.")


# ---- The Bindings, each by its Environment (#4584).

@pytest.mark.parametrize("size", SIZES)
def test_the_bindings_are_listed_by_their_environment_and_filtered_by_it(lists_page, size):
  opened, expect = lists_page
  page, _ = opened_at(opened, size, "bindings")
  screen = page.locator(SCREEN_AT)
  expect(deletes.rows(page)).to_have_text(BINDING_NAMES)
  expect(screen.locator(".nk-pane-row .nk-state-chip")).to_have_text(["Ready", "Not allowed", "Ready", "No secret"])
  expect(screen.locator(".nk-pane-row-meta")).to_have_text([
    "dev · default/google-oauth", "staging · default/google-oauth", f"{NO_ENVIRONMENT} · default/github-app", "dev · team-a/smtp"])
  chips = screen.locator('.nk-chip[data-id^="environment-"]:visible')
  expect(chips).to_have_text(["All", "dev", "staging", NO_ENVIRONMENT])
  deletes.shot(page, "bindings", size)
  for chip, names in (("dev", ["dev/app", "dev/mailer"]), (NO_ENVIRONMENT, ["app"]), ("All", BINDING_NAMES)):
    chips.get_by_text(chip, exact=True).click()
    expect(screen.locator('.nk-chip[aria-pressed="true"]')).to_have_text(chip)
    expect(deletes.rows(page)).to_have_text(names)
  # Who may only delete makes none (#4599, test_workload_secrets_browser.py).
  expect(page.locator(".nk-fab:visible")).to_have_count(0)


@pytest.mark.parametrize("size", SIZES)
def test_a_binding_opens_with_its_environment_and_its_secret(lists_page, size):
  opened, expect = lists_page
  page, _ = opened_at(opened, size, "bindings")
  screen = page.locator(SCREEN_AT)
  deletes.rows(page).nth(1).click()
  expect(page).to_have_url(re.compile("#/secrets/bindings/staging/app$"))
  expect(screen.locator(".nk-facts dt")).to_have_text(["Environment", "Version"])
  expect(screen.locator(".nk-facts dd")).to_have_text(["staging", "None yet"])
  expect(screen.get_by_text(NOT_ALLOWED)).to_be_visible()
  expect(screen.locator("a.nk-row", has_text="What it gives")).to_have_attribute("href", "#/secrets/secrets/default.google-oauth")
  expect(screen.locator(".nk-row", has_text="Where it runs")).to_contain_text("staging")
  deletes.shot(page, "binding", size)
  page.evaluate("() => { location.hash = '#/secrets/bindings/dev/app'; }")
  expect(screen.locator(".nk-facts dd")).to_have_text(["dev", "3"])
  # The portal has no form for one of a namespace, and says so to who may change it.
  expect(screen.locator('[data-act="edit"], [data-act="give"]')).to_have_count(0)


@pytest.mark.parametrize("size", SIZES)
def test_delete_a_binding_asks_for_its_environment_and_name_and_touches_no_other(lists_page, size):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, "bindings/dev/app")
  assert {"verb": "delete", "reef": "secrets", "kinds": "bindings"} in stand.asked
  deletes.press(page)
  box = deletes.dialog_in(page, expect)
  expect(box.locator("h2")).to_have_text("Delete dev/app?")
  # The CLI has no command that names an Environment, so the dialog shows none.
  expect(box.locator('[data-act="cli"]')).to_have_count(0)
  for wrong in ("app", "staging/app"):
    box.locator("input").fill(wrong)
    expect(box.locator('[data-act="ok"]')).to_be_disabled()
  deletes.fits(page, expect, box)
  deletes.shot(page, "delete-binding", size)
  deletes.confirm(page, "dev/app")
  expect(box).to_have_count(0)
  expect(page.locator(".nk-outcome-said")).to_have_text("dev/app deleted")
  expect(deletes.rows(page)).to_have_text([each for each in BINDING_NAMES if each != "dev/app"])
  assert stand.sent == ["bindings/app?environment=dev"]


@pytest.mark.parametrize("size", [PHONE, DESKTOP])
def test_a_delete_of_a_binding_that_is_refused_says_why(lists_page, size):
  opened, expect = lists_page
  why = "environment dev is being deleted, and what it holds goes with it: nothing was changed."
  page, stand = opened_at(opened, size, "bindings/dev/app", held=(409, {"error": {"code": "EnvironmentNotReady", "message": why}}))
  deletes.press(page)
  deletes.confirm(page, "dev/app")
  expect(deletes.dialog_in(page, expect)).to_contain_text("nvironment dev is being deleted, and what it holds goes with it")
  deletes.shot(page, "binding-refused", size)
  expect(deletes.rows(page)).to_have_text(BINDING_NAMES)
  assert stand.sent == ["bindings/app?environment=dev"]


@pytest.mark.parametrize("size", [PHONE, DESKTOP])
def test_who_may_not_delete_a_binding_sees_no_action(lists_page, size):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, "bindings/dev/app", may=False)
  screen = page.locator(SCREEN_AT)
  expect(screen.locator(".nk-facts dd").first).to_have_text("dev")
  for act in ("delete", "edit"):
    expect(screen.locator(f'[data-act="{act}"]')).to_have_count(0)
  expect(page.locator(".nk-fab:visible")).to_have_count(0)
  assert stand.asked and stand.sent == []


@pytest.mark.parametrize("size", [PHONE, DESKTOP])
def test_a_binding_in_no_environment_opens_with_no_action_and_names_the_command(lists_page, size):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, "bindings")
  screen = page.locator(SCREEN_AT)
  deletes.rows(page).nth(2).click()
  expect(page).to_have_url(re.compile("#/secrets/bindings/uid-binding--app$"))
  expect(screen.locator(".nk-facts dd").first).to_have_text(NO_ENVIRONMENT)
  expect(screen.locator('[data-act="delete"]')).to_have_count(0)
  expect(screen.locator(".nk-card-foot")).to_have_text("The CLI looks after it: nereus secrets binding list.")
  deletes.shot(page, "binding-nowhere", size)
  # Nobody is asked whether the person may delete it: the portal has no address to delete it at.
  assert stand.sent == []


@pytest.mark.parametrize("size", [PHONE, SHORT])
def test_the_bindings_in_portuguese(lists_page, size):
  opened, expect = lists_page
  page, _ = opened_at(opened, size, "bindings/dev/app")
  in_portuguese(page)
  screen = page.locator(SCREEN_AT)
  expect(screen.locator(".nk-facts dt")).to_have_text(["Ambiente", "Versão"])
  expect(screen.locator(".nk-row", has_text="Onde ele roda")).to_have_count(1)
  expect(screen.locator('.nk-chip[data-id^="environment-"]')).to_have_text(["Todas", "dev", "staging", "Fora de um Ambiente"])
  deletes.press(page)
  box = deletes.dialog_in(page, expect)
  expect(box.locator(".project-delete-text")).to_have_text("O segredo continua no seu vault. O que ele entregou no Ambiente é apagado junto.")
  deletes.fits(page, expect, box)


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("size", [PHONE, DESKTOP])
@pytest.mark.parametrize("at, name", [("vaults", "reef-secrets"), ("vaults/default", "reef-secrets-vault"), ("secrets/default.google-oauth", "reef-secrets-item"), ("secrets/old.webhook", "reef-secrets-failed"),
                                      ("bindings", "reef-secrets-bindings"), ("bindings/dev/app", "reef-secrets-binding")])
def test_the_screen_matches_its_baseline(lists_page, at, name, size, scheme):
  opened, _ = lists_page
  page, _ = opened_at(opened, size, at, scheme=scheme)
  baseline.matches(page, lists.name_of(name, size, scheme))
