"""The database Reef's Databases in the real portal (#3735), drawn by static/reef-screen.js from the declaration this repository ships
(cli/src/nereus/interfaces/database/screen.yaml), on a stand-in API: the list with its states, an opened Database with its facts, why
it is not Ready and the name of what holds its connection, and Delete; one that Tables live in is not deleted and names them; who may
not delete sees none of it; a read that fails and a delete that is refused say why. What the module does for any Reef is held by
test_reef_screen_browser.py and test_reef_screen_delete_browser.py. At 390 x 844, 412 x 640 and 1440 x 900. NEREUS_UPDATE_BASELINES=1 writes the baselines again
(docs/agent/decks.md); NEREUS_SHOTS=<folder> keeps a picture of each step. Skips when there is no browser."""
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
SCREEN = yaml.safe_load((REPO / "cli" / "src" / "nereus" / "interfaces" / "database" / "screen.yaml").read_text().replace("API_GROUP", "core.example.com"))["spec"]["screen"]
SCREEN_AT = "nereus-reef-screen:visible"
# An owner as the API stores it: its kind and its id.
SHOP, BILLING, CORE = ({"kind": "Project", "id": each} for each in ("prj-7k2m9x4q1b", "prj-3c8v5n0w6d", "prj-9t1h4r7z2e"))
AT_SHOP, AT_BILLING, AT_CORE = (f"project/{each['id']}" for each in (SHOP, BILLING, CORE))
SYSTEM = "nereus-system"
# What the Nereid says of each, in its own words (controllers/cloudnative-pg/cloudnative_pg.py).
READY = "PostgreSQL is running in the CloudNativePG Cluster " + SYSTEM + "/db-{name}; the connection is in the Secret " + SYSTEM + "/{name}-database."
OPERATOR = "Waiting for release/releases/cloudnative-pg (the CloudNativePG operator) to be Ready: see 'nereus release get cloudnative-pg'."
WAITS = f"Waiting for the CloudNativePG Cluster {SYSTEM}/db-reports to be ready: Setting up primary."
TAKEN = (f"The Cluster {SYSTEM}/db-billing exists and is not this Nereid's for this database (labels core.getnereus.dev/reef=database, "
         "core.getnereus.dev/nereid=cloudnative-pg, database.getnereus.dev/database=billing): nothing was written.")
STEPS = [{"name": "secret", "state": "Done", "startedAt": "2026-12-24T09:00:00Z", "message": f"The Secret {SYSTEM}/old-shop-database was deleted."},
         {"name": "cluster", "state": "InProgress", "startedAt": "2026-12-24T09:00:00Z",
          "message": f"Deleting the CloudNativePG Cluster {SYSTEM}/db-old-shop: CloudNativePG removes its pods and volumes."}]


def database(name, owner, created, phase=None, reason=None, message="", role_admin=None, deleted=None, steps=None):
  """A Database as its Nereid writes it: a phase and a reason, the Secret's name only while it is Ready, and the generation it
  looked at. No phase: not looked at yet."""
  ready = {"type": "Ready", "status": "True" if phase == "Ready" else "False", "reason": reason, "message": message, "lastTransitionTime": created}
  status = {"nereid": "cloudnative-pg", "mandate": "cloudnative-pg", "phase": phase, **({"binding": {"secret": f"{name}-database"}} if phase == "Ready" else {}),
            **({"steps": steps} if steps else {}), "conditions": [ready], "observedGeneration": 1}
  return {"apiVersion": "database.getnereus.dev/v1alpha1", "kind": "Database",
          "metadata": {"name": name, "namespace": SYSTEM, "uid": f"uid-{name}", "creationTimestamp": created, "generation": 1, **({"deletionTimestamp": deleted} if deleted else {})},
          "spec": {"owner": owner, "engine": "postgres", **({} if role_admin is None else {"roleAdmin": role_admin})},
          "status": status if phase else {}}


def provisioned(name, owner, created, **more):
  return database(name, owner, created, "Ready", "Provisioned", READY.format(name=name), **more)


DATABASES = [
  database("billing", BILLING, "2026-12-22T10:00:00Z", "Failed", "ProvisioningFailed", TAKEN),
  provisioned("checks", CORE, "2026-12-01T10:00:00Z", role_admin=True),
  provisioned("keycloak", CORE, "2026-11-02T10:00:00Z"),
  database("ledger", BILLING, "2026-12-24T09:00:00Z", "Pending", "Provisioning", OPERATOR),
  database("new", SHOP, "2026-12-24T11:00:00Z"),
  database("old-shop", SHOP, "2026-11-10T10:00:00Z", "Deleting", "Provisioning", "Being deleted.", deleted="2026-12-24T09:00:00Z", steps=STEPS),
  database("reports", BILLING, "2026-12-24T10:00:00Z", "Provisioning", "Provisioning", WAITS),
  provisioned("shop", SHOP, "2026-11-24T10:00:00Z", role_admin=False),
]
ITEMS = {"databases": DATABASES}
NAMES = [each["metadata"]["name"] for each in DATABASES]
STATES = ["Failed", "Ready", "Ready", "Provisioning", "Pending", "Deleting", "Provisioning", "Ready"]
ENTRY = {"name": "database", "icon": "storage", "screen": SCREEN, "kinds": {"databases": {
  "kind": "Database", "owner": True, "served": True, "mandates": [{"name": "cloudnative-pg", "nereid": "cloudnative-pg", "default": True}]}}}
# What the API answers, word for word, as its own test holds it (api/test_database_in_use.py).
HELD = (409, {"error": {"code": "InUse", "message": "database/databases/checks is used by 2 objects", "usedBy": ["tables/table/a-steps", "tables/table/runs"],
                        "fix": "Delete them first: nereus tables table delete <table>", "changed": "Nothing was changed."}})


class Api(deletes.Api):
  """The database Reef's own routes on the stand-in of the delete's tests; reads is what the list answers when it is no list."""

  def __init__(self, page, may, held=None, stays=False):
    self.items, self.may, self.held, self.stays, self.reads = copy.deepcopy({"databases": DATABASES}), may, held, stays, None
    self.asked, self.sent, self.waiting, self.hold = [], [], [], False
    page.route(f"**{deletes.CAN_I}", self.can_i)
    page.route(re.compile(r"/v1/database/databases(/[^/?]+)?$"), self.answer)

  def can_i(self, route):
    """may: yes or no to all, or the one verb the person has."""
    if not isinstance(self.may, str):
      return super().can_i(route)
    self.asked.append(route.request.post_data_json)
    return route.fulfill(status=200, json={"allowed": self.asked[-1]["verb"] == self.may})

  def answer(self, route):
    if route.request.method == "DELETE":
      self.sent.append(route.request.url.split("/")[-1])
      self.deleted(route, "databases", self.sent[-1])
    elif self.reads:
      route.fulfill(status=self.reads[0], json=self.reads[1])
    else:
      route.fulfill(status=200, json={"items": self.items["databases"]})


def opened_at(opened, size, name="", may=True, scheme="light", reads=None, **api):
  page = opened(size, scheme, api={**reefs.api(more=(ENTRY,)), "/v1/database/databases": (200, {"items": DATABASES})})
  page.locator('#tabs [data-tab="database"]').wait_for(state="attached")
  stand = Api(page, may, **api)
  stand.reads = reads
  page.evaluate("(hash) => { location.hash = hash; }", f"#/database/databases/{name}" if name else "#/database")
  page.locator(f"{SCREEN_AT} .nk-split:not([data-loading])").wait_for()
  if name and name != "old-shop":
    page.locator(f'{SCREEN_AT}[data-can-delete="known"]').wait_for(timeout=8000)
  return page, stand


def read_again(page):
  page.evaluate("(at) => document.querySelector(at).refresh()", "nereus-reef-screen:not([hidden])")


def in_portuguese(page):
  page.evaluate("() => { for (const each of document.querySelectorAll('nereus-reef-screen')) each.lang = 'pt-BR'; }")


def colour(chip):
  return chip.evaluate("(node) => getComputedStyle(node).color")


def test_the_menu_has_the_databases_in_the_area_data(lists_page):
  opened, expect = lists_page
  page, _ = opened_at(opened, DESKTOP, "shop")
  page.evaluate("() => { location.hash = '#/status'; }")
  expect(page.locator("#status")).to_be_visible()
  # One area at a time (#4374): Status expanded its own (#4851).
  page.locator('#tabs button[data-area="data"]').click()
  expect(page.locator('#tabs button[data-area="data"]')).to_have_attribute("aria-expanded", "true")
  kinds = page.locator("#menu-panel-data .menu-kinds", has=page.get_by_role("heading", name="Database", exact=True))
  expect(kinds.locator(".menu-row .label")).to_have_text(["Databases"])
  deletes.shot(page, "menu", DESKTOP)
  kinds.locator(".menu-row").click()
  expect(page).to_have_url(re.compile("#/database/databases"))
  expect(deletes.rows(page)).to_have_text(NAMES)


@pytest.mark.parametrize("size", SIZES)
def test_the_databases_are_listed_with_their_states_their_owner_and_their_engine(lists_page, size):
  opened, expect = lists_page
  page, _ = opened_at(opened, size)
  screen = page.locator(SCREEN_AT)
  expect(deletes.rows(page)).to_have_text(NAMES)
  chips = screen.locator(".nk-pane-row .nk-state-chip")
  expect(chips).to_have_text(STATES)
  expect(screen.locator(".nk-pane-row-meta")).to_have_text([f"{owner} · postgres" for owner in (AT_BILLING, AT_CORE, AT_CORE, AT_BILLING, AT_SHOP, AT_SHOP, AT_BILLING, AT_SHOP)])
  # What is still being made has the tone of what is on its way, never a failure's.
  failed, ready, _, queued, pending, _, making, _ = [colour(chip) for chip in chips.all()]
  assert len({failed, pending, ready}) == 3 and making == queued == pending
  deletes.shot(page, "databases", size)


@pytest.mark.parametrize("size", SIZES)
def test_a_database_says_its_owner_its_engine_and_what_holds_its_connection(lists_page, size):
  opened, expect = lists_page
  page, _ = opened_at(opened, size, "checks")
  screen = page.locator(SCREEN_AT)
  expect(screen.locator(".nk-item-title")).to_contain_text("checks")
  expect(screen.locator(".nk-facts dt")).to_have_text(["Owner", "Engine", "Role admin"])
  expect(screen.locator(".nk-facts dd")).to_have_text([AT_CORE, "postgres", "Yes"])
  expect(screen.locator(".nk-about dt")).to_have_text(["Name", "Engine", "Role admin", "Secret of its connection", "Owner", "Mandate", "Created"])
  expect(screen.locator(".nk-about dd")).to_have_text(["checks", "postgres", "Yes", "checks-database", AT_CORE, "cloudnative-pg", re.compile("Dec 1, 2026")])
  expect(screen.locator(".nk-subjects-side .nk-row")).to_have_text(["cloudnative-pgThe Nereid that looks after it"])
  expect(screen.locator(".nk-subjects-side a.nk-row")).to_have_attribute("href", "#/nereids/database/cloudnative-pg")
  expect(screen.locator(".nk-item-head .nk-notice")).to_be_hidden()
  # Not the namespace, in what a person sees (the notice of one that is Ready is hidden).
  expect(screen).not_to_contain_text(re.compile(f"namespace|{SYSTEM}", re.IGNORECASE), use_inner_text=True)
  deletes.shot(page, "database", size)
  screen.locator(".nk-subjects-side .nk-row").last.scroll_into_view_if_needed()
  deletes.shot(page, "database-end", size)


@pytest.mark.parametrize("name", ["keycloak", "shop"])
def test_a_database_whose_user_manages_no_role_says_so(lists_page, name):
  """The one that never asked for it, and the one that says false."""
  opened, expect = lists_page
  page, _ = opened_at(opened, DESKTOP, name)
  expect(page.locator(f"{SCREEN_AT} .nk-facts dd").last).to_have_text("No")
  in_portuguese(page)
  expect(page.locator(f"{SCREEN_AT} .nk-facts dd").last).to_have_text("Não")


@pytest.mark.parametrize("name, tone, words", [
  ("billing", "error", TAKEN),
  ("ledger", "neutral", f"Provisioning. {OPERATOR}"),
  ("reports", "neutral", f"Provisioning. {WAITS}"),
  ("old-shop", "neutral", "Being deleted."),
])
@pytest.mark.parametrize("size", SIZES)
def test_a_database_that_is_not_ready_says_why(lists_page, size, name, tone, words):
  opened, expect = lists_page
  page, _ = opened_at(opened, size, name)
  screen = page.locator(SCREEN_AT)
  notice = screen.locator(".nk-item-head .nk-notice")
  expect(notice).to_be_visible()
  expect(notice).to_have_text(words)
  expect(notice).to_have_attribute("data-tone", tone)
  # Its Nereid names the Secret only while the Database is Ready.
  expect(screen.locator(".nk-about dt")).to_have_text(["Name", "Engine", "Role admin", "Owner", "Mandate", "Created"])
  expect(screen.locator(".nk-item-head .nk-state-chip")).to_have_text(STATES[NAMES.index(name)])
  deletes.shot(page, f"database-{name}", size)


def test_a_changed_database_is_not_ready_until_its_nereid_looks(lists_page):
  opened, expect = lists_page
  page, stand = opened_at(opened, DESKTOP, "keycloak")
  chip = page.locator(f"{SCREEN_AT} .nk-item-head .nk-state-chip")
  expect(chip).to_have_text("Ready")
  changed = stand.items["databases"][NAMES.index("keycloak")]
  changed["spec"]["roleAdmin"], changed["metadata"]["generation"] = True, 2
  read_again(page)
  expect(chip).to_have_text("Pending")
  changed["status"]["observedGeneration"] = 2
  read_again(page)
  expect(chip).to_have_text("Ready")
  expect(page.locator(f"{SCREEN_AT} .nk-facts dd").last).to_have_text("Yes")


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("name", ["shop", "billing"])
def test_delete_says_that_every_row_is_lost_and_asks_the_name(lists_page, size, name):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, name)
  # Asked at the Database's owner, as the API asks it.
  assert stand.asked[-1] == {"verb": "delete", "reef": "database", "kinds": "databases", "owner": SHOP if name == "shop" else BILLING}
  deletes.press(page)
  box = deletes.dialog_in(page, expect)
  expect(box.locator("h2")).to_have_text(f"Delete {name}?")
  expect(box.locator(".project-delete-text")).to_have_text("Every row in it is lost. There is no backup.")
  deletes.fits(page, expect, box)
  deletes.shot(page, f"delete-{name}", size)
  # Only its own name lets it go.
  box.locator('input[name="confirm-name"]').fill("keycloak")
  expect(box.locator('[data-act="ok"]')).to_be_disabled()
  deletes.confirm(page, name)
  expect(box).to_have_count(0)
  expect(page.locator(".nk-outcome-said")).to_have_text(f"{name} deleted")
  expect(deletes.rows(page)).to_have_text([each for each in NAMES if each != name])
  assert stand.sent == [name]


@pytest.mark.parametrize("size", SIZES)
def test_a_deleted_database_stays_as_deleting_while_its_nereid_takes_it_down(lists_page, size):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, "shop", stays=True)
  deletes.press(page)
  deletes.confirm(page, "shop")
  expect(page.locator(deletes.DIALOG)).to_have_count(0)
  chip = page.locator(f"{SCREEN_AT} .nk-item-head .nk-state-chip")
  expect(chip).to_have_text("Deleting")
  expect(page.locator(f'{SCREEN_AT} [data-act="delete"]')).to_have_count(0)
  stand.items["databases"][NAMES.index("shop")]["status"] = copy.deepcopy(stand.items["databases"][NAMES.index("old-shop")]["status"])
  read_again(page)
  expect(page.locator(f"{SCREEN_AT} .nk-item-head .nk-notice:visible")).to_contain_text("Being deleted.")
  expect(chip).to_have_text("Deleting")
  assert stand.sent == ["shop"]


@pytest.mark.parametrize("size", SIZES)
def test_a_database_that_tables_live_in_is_not_deleted_and_names_them(lists_page, size):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, "checks", held=HELD)
  deletes.press(page)
  deletes.confirm(page, "checks")
  box = deletes.dialog_in(page, expect, "held")
  expect(box.locator("h2")).to_have_text("checks cannot be deleted yet")
  expect(box.locator("li")).to_have_text(["table/a-stepsTables", "table/runsTables"])
  # The tables Reef has no screen yet, so a Table opens nothing.
  expect(box.locator("a")).to_have_count(0)
  deletes.fits(page, expect, box)
  deletes.shot(page, "in-use", size)
  box.locator('[data-act="cancel"]').click()
  expect(page.locator(f"{SCREEN_AT} .nk-item-title")).to_contain_text("checks")
  assert stand.sent == ["checks"] and len(stand.items["databases"]) == len(NAMES)


@pytest.mark.parametrize("size", SIZES)
def test_tables_the_person_may_not_see_are_counted_and_never_named(lists_page, size):
  opened, expect = lists_page
  page, _ = opened_at(opened, size, "checks", held=(409, {"error": {"code": "InUse", "message": "database/databases/checks is used by 2 objects you may not see",
                                                                   "usedBy": [], "usedByHidden": 2, "fix": "Ask an administrator to delete them first.", "changed": "Nothing was changed."}}))
  deletes.press(page)
  deletes.confirm(page, "checks")
  box = deletes.dialog_in(page, expect, "held")
  expect(box.locator(".project-delete-text")).to_have_text("2 objects you may not see still use it: ask an administrator.")
  expect(box.locator("li")).to_have_count(0)
  deletes.fits(page, expect, box)


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("may", [False, "apply"])
def test_who_may_not_delete_reads_it_all_and_sees_no_action(lists_page, size, may):
  """Create and Edit are held by test_reef_database_screen_form_browser.py: the types of the form are not in this ENTRY, so none is drawn."""
  opened, expect = lists_page
  page, stand = opened_at(opened, size, "checks", may=may)
  screen = page.locator(SCREEN_AT)
  expect(screen.locator(".nk-facts dd")).to_have_text([AT_CORE, "postgres", "Yes"])
  expect(screen.locator('[data-act="delete"]')).to_have_count(0)
  for name in ("Create", "Edit"):
    expect(screen.get_by_role("button", name=name)).to_have_count(0)
  expect(page.locator(".nk-fab:visible")).to_have_count(0)
  assert stand.asked and stand.sent == []


def test_who_may_delete_and_no_more_sees_delete(lists_page):
  opened, expect = lists_page
  page, _ = opened_at(opened, DESKTOP, "checks", may="delete")
  expect(page.locator(f'{SCREEN_AT} .nk-item-bar [data-act="delete"]')).to_have_count(1)


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("held, words", [
  ((403, reefs.FORBIDDEN), "You may not delete checks: ask an administrator."),
  # The Tables could not be read, so the API does not know what the delete would take (nereus/in_use.py).
  ((503, {"error": {"code": "Unavailable", "message": "could not read the tables that may use database/databases/checks: raw words"}}), "The API failed before it confirmed."),
  ("abort", "The connection dropped before the API answered."),
])
def test_a_delete_that_fails_says_why_and_the_database_stays(lists_page, size, held, words):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, "checks", held=held)
  deletes.press(page)
  deletes.confirm(page, "checks")
  box = page.locator(deletes.DIALOG)
  panel = deletes.refusal(page, expect, "checks", held, words)
  deletes.shot(page, f"refused-{held if isinstance(held, str) else held[0]}", size)
  deletes.go_back(expect, panel)
  box.locator('[data-act="cancel"]').click()
  expect(page.locator(f"{SCREEN_AT} .nk-item-title")).to_contain_text("checks")
  assert len(stand.items["databases"]) == len(NAMES)


@pytest.mark.parametrize("size", SIZES)
def test_a_failed_read_says_so_and_who_may_not_list_is_told(lists_page, size):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, reads=(503, {"error": {"code": "ReefMissing", "message": "no"}}))
  screen = page.locator(SCREEN_AT)
  expect(screen.locator(".nk-pane-rows .nk-empty-title")).to_have_text("The databases could not be read")
  deletes.shot(page, "failed", size)
  stand.reads = (403, reefs.FORBIDDEN)
  screen.locator(".nk-pane-rows").get_by_role("button", name="Retry").click()
  expect(screen.locator(".nk-pane-rows .nk-empty-title")).to_have_text("You have no access to Databases here.")
  stand.reads = (200, {"items": []})
  read_again(page)
  expect(screen.locator(".nk-pane-rows")).to_contain_text("A database is a PostgreSQL of its own, with its connection in a Secret.")
  deletes.shot(page, "empty", size)
  stand.reads = None
  read_again(page)
  expect(deletes.rows(page)).to_have_count(len(NAMES))


@pytest.mark.parametrize("size", [PHONE, SHORT])
def test_the_screen_in_portuguese(lists_page, size):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, "checks", held=HELD)
  in_portuguese(page)
  screen = page.locator(SCREEN_AT)
  expect(screen.locator(".nk-facts dt")).to_have_text(["Dono", "Engine", "Role admin"])
  expect(screen.locator(".nk-facts dd")).to_have_text([AT_CORE, "postgres", "Sim"])
  expect(screen.locator(".nk-about dt")).to_have_text(["Nome", "Engine", "Role admin", "Secret da conexão", "Dono", "Mandate", "Criação"])
  expect(screen.locator(".nk-pane-row .nk-state-chip")).to_have_text(["Falhou", "Pronto", "Pronto", "Em preparo", "Pendente", "Apagando", "Em preparo", "Pronto"])
  deletes.shot(page, "database-pt", size)
  deletes.press(page)
  box = deletes.dialog_in(page, expect)
  expect(box.locator(".project-delete-text")).to_have_text("Todas as linhas dela são perdidas. Não há backup.")
  deletes.fits(page, expect, box)
  deletes.shot(page, "delete-pt", size)
  deletes.confirm(page, "checks")
  box = deletes.dialog_in(page, expect, "held")
  expect(box.locator("li")).to_have_text(["table/a-stepsTables", "table/runsTables"])
  deletes.fits(page, expect, box)
  deletes.shot(page, "in-use-pt", size)
  box.locator('[data-act="cancel"]').click()
  stand.reads = (200, {"items": []})
  read_again(page)
  expect(screen.locator(".nk-pane-rows")).to_contain_text("Uma database é um PostgreSQL só dela, com a conexão num Secret.")


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("size", [PHONE, DESKTOP])
@pytest.mark.parametrize("name", ["", "checks"])
def test_the_screen_matches_its_baseline(lists_page, name, size, scheme):
  """The list, which on a desktop opens its first, one that is not Ready with its notice, and a Database that is Ready."""
  opened, _ = lists_page
  page, _ = opened_at(opened, size, name, scheme=scheme)
  baseline.matches(page, lists.name_of("reef-database-item" if name else "reef-database", size, scheme))
