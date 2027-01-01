"""The data Reef's Products and Accesses in the real portal (#3737), drawn by static/reef-screen.js from the declaration this
repository ships (reefs/data/screen.yaml), on a stand-in API: each list with its states, an opened Product with its tables and what
uses it, an opened Access with what it reads, when it ends, why it is not granted and the name of what holds its login, and Delete of
an Access; who may not delete sees none of it; a read that fails and a delete that is refused say why. What the module does for any
Reef is held by test_reef_screen_browser.py and test_reef_screen_delete_browser.py. At 390 x 844, 412 x 640 and 1440 x 900.
NEREUS_UPDATE_BASELINES=1 writes the baselines again (docs/agent/decks.md); NEREUS_SHOTS=<folder> keeps a picture of each step.
Skips when there is no browser. test_reef_tables_screen_browser.py uses its stand-in."""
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
SCREEN_AT = "nereus-reef-screen:visible"
SYSTEM = "nereus-system"
# Ids of the API's shape: an owner is shown by its id until #4210 (a Reef's screen shows an owner by its path).
CORE, SHOP = {"kind": "Project", "id": "prj-7k2m9x4q1b"}, {"kind": "Project", "id": "prj-3d8n5w0c6h"}
PLATFORM, SALES = "tea-4j9t2v7r5s", "tea-8b1f6y3k0m"
FORBIDDEN = (403, {"error": {"code": "Forbidden", "message": "no"}})


def screen_of(reef):
  return yaml.safe_load((REPO / "reefs" / reef / "screen.yaml").read_text().replace("API_GROUP", "core.example.com"))["spec"]["screen"]


def served(kind, nereid):
  return {"kind": kind, "owner": True, "served": True, "mandates": [{"name": nereid, "nereid": nereid, "default": True}]}


def ready_of(status, reason, message, at):
  return {"type": "Ready", "status": status, "reason": reason, "message": message, "lastTransitionTime": at}


def thing(reef, kind, name, created, spec, status, **metadata):
  return {"apiVersion": f"{reef}.getnereus.dev/v1alpha1", "kind": kind,
          "metadata": {"name": name, "namespace": SYSTEM, "uid": f"uid-{name}", "creationTimestamp": created, "generation": 1, **metadata}, "spec": spec, "status": status}


# As the reference Nereid of the data Reef writes them (controllers/reference/reefs/data.py), and the gate one on what is held (lib/nereid gate.py).
NEREID = {"nereid": "reference-data", "mandate": "reference-data", "observedGeneration": 1}
RUN_COLUMNS = [
  {"name": "run_id", "logicalType": "string", "classification": "internal", "primaryKey": True, "required": True, "description": "The run's own id."},
  {"name": "actor", "logicalType": "string", "classification": "personal", "writtenBy": "actor"},
  {"name": "duration_seconds", "logicalType": "number", "classification": "internal"},
]


def product(name, team, version, created, tables, status="active", looked=True):
  contract = {"apiVersion": "v3.2.0", "id": name, "version": version, **({"status": status} if status else {})}
  accepted = {"phase": "Ready", **NEREID, "conditions": [ready_of("True", "Accepted", "the reference Nereid records the contract; no data is stored", created)]}
  return thing("data", "Product", name, created, {"owner": {"kind": "Team", "id": team}, "contract": contract, "schema": tables}, accepted if looked else {})


PRODUCTS = [
  product("lake-runs", PLATFORM, "1.0.0", "2026-12-24T10:00:00Z", [{"name": "runs", "properties": RUN_COLUMNS}], status=None, looked=False),
  product("nereus-checks", PLATFORM, "2.0.0", "2026-12-01T10:00:00Z", [
    {"name": "check_runs", "physicalType": "table", "description": "One row per run.", "properties": RUN_COLUMNS}, {"name": "check_steps", "properties": RUN_COLUMNS}]),
  product("shop-orders", SALES, "2.1.0", "2026-12-10T10:00:00Z", [{"name": "orders", "properties": RUN_COLUMNS}]),
]


def access(name, of, owner, by, lasts, created, status, reason="the monthly sales report", **metadata):
  spec = {"product": of, "reason": reason, "expires": lasts, "owner": owner, "team": PLATFORM if owner is CORE else SALES, "productUid": f"uid-{of}", "requestedBy": by}
  return thing("data", "Access", name, created, spec, status, **metadata)


def granted(at, lasting, ends=None, **panope):
  message = f"the reference Nereid grants the access {lasting}, and makes no credential itself"
  return {"phase": "Granted", **NEREID, "grantedAt": at, **({"expiresAt": ends} if ends else {}), "conditions": [ready_of("True", "Granted", message, at)], "nereids": {"panope": panope}}


def over(phase, reason, message, at, ends=None):
  return {"phase": phase, **NEREID, "grantedAt": at, **({"expiresAt": ends} if ends else {}), "conditions": [ready_of("False", reason, message, at)], "nereids": {"panope": {}}}


def held(phase, reason, message, at):
  return {"phase": phase, "nereid": "openfga", "conditions": [ready_of("False", reason, message, at)]}


GONE = "product lake-trial does not exist any more: the access is revoked; to read a product again, a new access is asked"
ENDED = (f"the access ended at 2026-12-20T02:00:00Z, its --expires after it was granted; to ask again, whoever may delete data/accesses at project/{CORE['id']} "
         "deletes it, then a new one is created")
WAITS = "waiting for authorization/approvals/orders-audit-create-4c1e: approval by team/sales"
REFUSED = "rejected in authorization/approvals/orders-report-create-9b02: ask for one month; nothing was provisioned"
MOVED = f"product shop-orders is owned by team/{PLATFORM} now, not team/{SALES}, whose approver granted it: the access is revoked; a new access is asked of the new owner"
ACCESSES = [
  access("lake-sample", "lake-trial", CORE, "bruno@example.com", "3d", "2026-12-15T10:00:00Z", over("Revoked", "ProductNotFound", GONE, "2026-12-15T10:05:00Z", "2026-12-18T10:05:00Z")),
  access("live-view-checks", "nereus-checks", CORE, "ana@example.com", "8h", "2026-12-24T09:00:00Z",
         granted("2026-12-24T10:00:00Z", "for 8h", "2026-12-24T18:00:00Z", database="checks", secret="live-view-checks-access"), reason="the live view of the check runs"),
  access("nightly-export", "lake-runs", CORE, "bruno@example.com", "never", "2026-12-12T09:00:00Z",
         granted("2026-12-12T09:30:00Z", "with no expiry", message="waiting for a Table of product lake-runs: see 'nereus tables table list'")),
  access("old-dashboard", "nereus-checks", CORE, "carla@example.com", "8h", "2026-12-19T17:00:00Z", over("AccessExpired", "AccessExpired", ENDED, "2026-12-19T18:00:00Z", "2026-12-20T02:00:00Z")),
  access("orders-audit", "shop-orders", SHOP, "ana@example.com", "3d", "2026-12-24T10:00:00Z", held("Pending", "WaitingApproval", WAITS, "2026-12-24T10:00:00Z")),
  access("orders-report", "shop-orders", SHOP, "carla@example.com", "never", "2026-12-23T10:00:00Z", held("Rejected", "Rejected", REFUSED, "2026-12-23T11:00:00Z")),
]
NAMES = [each["metadata"]["name"] for each in ACCESSES]
STATES = ["Revoked", "Granted", "Granted", "Expired", "Pending", "Rejected"]

# As panope writes them (controllers/panope/reconcile.py): the database in the status only once the table is there, noted before under its own name.
TABLE_COLUMNS = [{key: value for key, value in each.items() if key != "required"} for each in RUN_COLUMNS]


def table(name, of, called, owner, created, phase=None, reason="", message="", database=None, noted=None, **metadata):
  spec = {"owner": owner, "engine": "postgres", "product": of, "productUid": f"uid-{of}", "table": called, "contract": {"version": "2.0.0"}, "schema": TABLE_COLUMNS, "mandate": "panope"}
  home = noted or database
  status = {"phase": phase, "nereid": "panope", "mandate": "panope", **({"database": database} if database else {}), **({"nereids": {"panope": {"database": home}}} if home else {}),
            "observedGeneration": 1, "conditions": [ready_of("True" if phase == "Ready" else "False", reason, message, created)]}
  return thing("tables", "Table", name, created, spec, status if phase else {}, **metadata)


HOLDS = "the table holds rows, which go only when its name is given: nereus tables table delete old-runs --confirm old-runs"
MAKING = "making its table in the Database shop"
TAKEN = "tables/tables/check-runs already is this table of product nereus-checks: delete this one"
TABLES = [
  table("check-runs", "nereus-checks", "check_runs", CORE, "2026-12-01T10:00:00Z", "Ready", "Provisioned", "its rows are in the table nereus_checks.check_runs of the Database checks", database="checks"),
  table("check-runs-2", "nereus-checks", "check_runs", CORE, "2026-12-22T10:00:00Z", "Failed", "ProvisioningFailed", TAKEN),
  table("check-steps", "nereus-checks", "check_steps", CORE, "2026-12-18T10:00:00Z", "Ready", "Provisioned", "its rows are in the table nereus_checks.check_steps of the Database checks", database="checks"),
  table("new", "lake-runs", "runs", CORE, "2026-12-24T11:00:00Z"),
  table("old-runs", "lake-trial", "runs", CORE, "2026-12-02T10:00:00Z", "Deleting", "TableNotEmpty", HOLDS, database="checks", deletionTimestamp="2026-12-24T09:00:00Z"),
  table("orders", "shop-orders", "orders", SHOP, "2026-12-24T10:00:00Z", "Provisioning", "Provisioning", MAKING, noted="shop"),
]
ITEMS = {"data/products": PRODUCTS, "data/accesses": ACCESSES, "tables/tables": TABLES}
ENTRIES = (
  {"name": "data", "icon": "lightbulb", "screen": screen_of("data"), "kinds": {"products": served("Product", "reference-data"), "accesses": served("Access", "reference-data")}},
  {"name": "tables", "icon": "grid", "screen": screen_of("tables"), "kinds": {"tables": served("Table", "panope")}},
)


class Api(deletes.Api):
  """The two Reefs' own routes on the stand-in of the delete's tests; reads is what a list answers, by its place, when it is no list."""

  def __init__(self, page, may, held=None, stays=False, reads=None):
    self.items, self.may, self.held, self.stays, self.reads = copy.deepcopy(ITEMS), may, held, stays, reads or {}
    self.asked, self.sent, self.waiting, self.hold = [], [], [], False
    page.route(f"**{deletes.CAN_I}", self.can_i)
    page.route(re.compile(r"/v1/(data/(products|accesses)|tables/tables)(/[^/?]+)?$"), self.answer)

  def can_i(self, route):
    """may: yes or no to all, or the one verb the person has."""
    if not isinstance(self.may, str):
      return super().can_i(route)
    self.asked.append(route.request.post_data_json)
    return route.fulfill(status=200, json={"allowed": self.asked[-1]["verb"] == self.may})

  def answer(self, route):
    place, name = re.search(r"/v1/(\w+/\w+)(?:/([^/?]+))?$", route.request.url).groups()
    if route.request.method == "DELETE":
      self.sent.append(f"{place}/{name}")
      self.deleted(route, place, name)
    elif place in self.reads:
      route.fulfill(status=self.reads[place][0], json=self.reads[place][1])
    else:
      route.fulfill(status=200, json={"items": self.items[place]})

  def one(self, place, name):
    return self.named(place, name)


def opened_at(opened, size, place, name="", may=True, scheme="light", **api):
  page = opened(size, scheme, api={**reefs.api(more=ENTRIES), **{f"/v1/{each}": (200, {"items": items}) for each, items in ITEMS.items()}})
  page.locator('#tabs [data-tab="data"]').wait_for(state="attached")
  stand = Api(page, may, **api)
  page.evaluate("(hash) => { location.hash = hash; }", f"#/{place}/{name}" if name else f"#/{place}")
  page.locator(f"{SCREEN_AT} .nk-split:not([data-loading])").wait_for()
  if name and "deletionTimestamp" not in stand.one(place, name)["metadata"]:
    page.locator(f'{SCREEN_AT}[data-can-delete="known"]').wait_for(timeout=8000)
  return page, stand


def read_again(page):
  page.evaluate("(at) => [...document.querySelectorAll(at)].find((each) => each.getClientRects().length).refresh()", "nereus-reef-screen")


def in_portuguese(page):
  page.evaluate("() => { for (const each of document.querySelectorAll('nereus-reef-screen')) each.lang = 'pt-BR'; }")


def no_namespace(page, expect):
  expect(page.locator(SCREEN_AT)).not_to_contain_text(re.compile(rf"namespace|{SYSTEM}|\.svc", re.IGNORECASE), use_inner_text=True)


def colour(chip):
  return chip.evaluate("(node) => getComputedStyle(node).color")


def test_the_menu_has_both_reefs_in_the_area_data(lists_page):
  opened, expect = lists_page
  page, _ = opened_at(opened, DESKTOP, "data/products")
  page.evaluate("() => { location.hash = '#/status'; }")
  expect(page.locator("#status")).to_be_visible()
  # One area at a time (#4374): Status expanded its own (#4851).
  page.locator('#tabs button[data-area="data"]').click()
  expect(page.locator('#tabs button[data-area="data"]')).to_have_attribute("aria-expanded", "true")
  for title, kinds in {"Data products": ["Products", "Accesses"], "Tables": ["Tables"]}.items():
    block = page.locator("#menu-panel-data .menu-kinds", has=page.get_by_role("heading", name=title, exact=True))
    expect(block.locator(".menu-row .label")).to_have_text(kinds)
  deletes.shot(page, "menu", DESKTOP)
  page.locator("#menu-panel-data .menu-row", has_text="Accesses").click()
  expect(page).to_have_url(re.compile("#/data/accesses"))
  expect(deletes.rows(page)).to_have_text(NAMES)


@pytest.mark.parametrize("size", SIZES)
def test_the_products_are_listed_with_their_owner_and_their_version(lists_page, size):
  opened, expect = lists_page
  page, _ = opened_at(opened, size, "data/products")
  screen = page.locator(SCREEN_AT)
  expect(deletes.rows(page)).to_have_text(["lake-runs", "nereus-checks", "shop-orders"])
  expect(screen.locator(".nk-pane-row .nk-state-chip")).to_have_text(["Pending", "Ready", "Ready"])
  expect(screen.locator(".nk-pane-row-meta")).to_have_text([f"team/{PLATFORM} · 1.0.0", f"team/{PLATFORM} · 2.0.0", f"team/{SALES} · 2.1.0"])
  deletes.shot(page, "products", size)


@pytest.mark.parametrize("size", SIZES)
def test_a_product_says_its_tables_and_what_uses_it(lists_page, size):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, "data/products", "nereus-checks")
  screen = page.locator(SCREEN_AT)
  expect(screen.locator(".nk-facts dt")).to_have_text(["Owner", "Version", "Tables"])
  expect(screen.locator(".nk-facts dd")).to_have_text([f"team/{PLATFORM}", "2.0.0", "check_runs, check_steps"])
  expect(screen.locator(".nk-about dt")).to_have_text(["Name", "Version", "Status", "ODCS version", "Owner", "Mandate", "Created"])
  expect(screen.locator(".nk-about dd")).to_have_text(["nereus-checks", "2.0.0", "active", "v3.2.0", f"team/{PLATFORM}", "reference-data", re.compile("Dec 1, 2026")])
  expect(screen.locator(".nk-card", has_text="check_steps").locator("li")).to_have_text(["check_runstable · One row per run.", "check_steps"])
  used = screen.locator(".nk-card", has_text="Used by").locator(".nk-row")
  expect(used).to_have_text(["access/live-view-checksAn access to it", "access/old-dashboardAn access to it", "table/check-runsOne of its tables", "table/check-runs-2One of its tables", "table/check-stepsOne of its tables"])
  expect(screen.locator(".nk-subjects-side .nk-row")).to_have_text(["reference-dataThe Nereid that looks after it"])
  expect(screen.locator(".nk-item-head .nk-notice")).to_be_hidden()
  no_namespace(page, expect)
  deletes.shot(page, "product", size)
  # Asked at its Team, as the list gives its owner: the API answers for where that Team sits.
  expect(screen.locator('[data-act="delete"]')).to_have_count(1)
  assert stand.asked == [{"verb": "delete", "reef": "data", "kinds": "products", "owner": {"kind": "Team", "id": PLATFORM}}]
  used.nth(2).click()
  expect(page).to_have_url(re.compile("#/tables/tables/check-runs$"))


def test_a_product_not_looked_at_yet_is_pending_and_its_missing_status_is_said(lists_page):
  opened, expect = lists_page
  page, _ = opened_at(opened, DESKTOP, "data/products", "lake-runs")
  screen = page.locator(SCREEN_AT)
  expect(screen.locator(".nk-item-head .nk-state-chip")).to_have_text("Pending")
  expect(screen.locator(".nk-about div", has_text="Status")).to_have_text("StatusNot said")
  expect(screen.locator(".nk-item-head .nk-notice")).to_be_hidden()


@pytest.mark.parametrize("size", SIZES)
def test_the_accesses_are_listed_with_their_states_their_product_and_who_asked(lists_page, size):
  opened, expect = lists_page
  page, _ = opened_at(opened, size, "data/accesses")
  screen = page.locator(SCREEN_AT)
  expect(deletes.rows(page)).to_have_text(NAMES)
  chips = screen.locator(".nk-pane-row .nk-state-chip")
  expect(chips).to_have_text(STATES)
  # The Nereid of what is held is the gate's, so two of them look after this list and each row says which.
  expect(screen.locator(".nk-pane-row-meta")).to_have_text([
    "reference-data · lake-trial · bruno@example.com", "reference-data · nereus-checks · ana@example.com", "reference-data · lake-runs · bruno@example.com",
    "reference-data · nereus-checks · carla@example.com", "openfga · shop-orders · ana@example.com", "openfga · shop-orders · carla@example.com"])
  revoked, given, _, ended, waits, rejected = [colour(chip) for chip in chips.all()]
  assert revoked == ended == rejected and len({revoked, given, waits}) == 3
  deletes.shot(page, "accesses", size)


@pytest.mark.parametrize("size", SIZES)
def test_a_granted_access_says_what_it_reads_when_it_ends_and_what_holds_its_login(lists_page, size):
  opened, expect = lists_page
  page, _ = opened_at(opened, size, "data/accesses", "live-view-checks")
  screen = page.locator(SCREEN_AT)
  expect(screen.locator(".nk-facts dt")).to_have_text(["Product", "Asked by", "Lasts"])
  expect(screen.locator(".nk-facts dd")).to_have_text(["nereus-checks", "ana@example.com", "8 hours"])
  expect(screen.locator(".nk-about dt")).to_have_text(["Name", "Product", "Reason", "Asked by", "Lasts", "Granted", "Ends", "Secret of its login", "Owner", "Mandate", "Created"])
  expect(screen.locator(".nk-about dd")).to_have_text([
    "live-view-checks", "nereus-checks", "the live view of the check runs", "ana@example.com", "8 hours", re.compile("Dec 24, 2026"), re.compile("Dec 24, 2026"), "live-view-checks-access",
    f"project/{CORE['id']}", "reference-data", re.compile("Dec 24, 2026")])
  points = screen.locator(".nk-card", has_text="Points at").locator(".nk-row")
  expect(points).to_have_text(["product/nereus-checksWhat it reads", "reference-dataThe Nereid that looks after it"])
  expect(screen.locator(".nk-item-head .nk-notice")).to_be_hidden()
  expect(screen.locator(".nk-card-foot")).to_have_text(["An access does not change: delete it and ask again."])
  no_namespace(page, expect)
  deletes.shot(page, "access", size)
  points.first.click()
  expect(page).to_have_url(re.compile("#/data/products/nereus-checks$"))


def test_an_access_for_good_has_no_end_and_one_with_no_login_names_none(lists_page):
  opened, expect = lists_page
  page, _ = opened_at(opened, DESKTOP, "data/accesses", "nightly-export")
  screen = page.locator(SCREEN_AT)
  expect(screen.locator(".nk-facts dd")).to_have_text(["lake-runs", "bruno@example.com", "For good"])
  expect(screen.locator(".nk-about dt")).to_have_text(["Name", "Product", "Reason", "Asked by", "Lasts", "Granted", "Owner", "Mandate", "Created"])


# The module gives a notice the tone of a failure for Failed alone: the chip of one that was rejected has it, its notice not.
@pytest.mark.parametrize("name, state, tone, words", [
  ("lake-sample", "Revoked", "error", f"Revoked. {GONE}"),
  ("old-dashboard", "Expired", "error", f"Expired. {ENDED}"),
  ("orders-audit", "Pending", "neutral", WAITS),
  ("orders-report", "Rejected", "neutral", REFUSED),
])
@pytest.mark.parametrize("size", SIZES)
def test_an_access_that_opens_nothing_says_why(lists_page, size, name, state, tone, words):
  opened, expect = lists_page
  page, _ = opened_at(opened, size, "data/accesses", name)
  screen = page.locator(SCREEN_AT)
  notice = screen.locator(".nk-item-head .nk-notice")
  expect(notice).to_be_visible()
  expect(notice).to_have_text(words)
  expect(notice).to_have_attribute("data-tone", tone)
  expect(screen.locator(".nk-item-head .nk-state-chip")).to_have_text(state)
  expect(screen.locator(".nk-about dt", has_text="Secret")).to_have_count(0)
  if name.startswith("orders"):
    expect(screen.locator(".nk-about div", has_text=re.compile("^Granted"))).to_have_text("GrantedNot granted")
  no_namespace(page, expect)
  deletes.shot(page, f"access-{name}", size)


def test_an_access_whose_product_changed_owner_is_revoked(lists_page):
  opened, expect = lists_page
  page, stand = opened_at(opened, DESKTOP, "data/accesses", "live-view-checks")
  stand.one("data/accesses", "live-view-checks")["status"] = over("Revoked", "OwnerChanged", MOVED, "2026-12-24T10:00:00Z")
  read_again(page)
  expect(page.locator(f"{SCREEN_AT} .nk-item-head .nk-state-chip")).to_have_text("Revoked")
  expect(page.locator(f"{SCREEN_AT} .nk-item-head .nk-notice")).to_have_text(f"Revoked. {MOVED}")


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("name, of, owner", [("live-view-checks", "nereus-checks", CORE), ("orders-audit", "shop-orders", SHOP)])
def test_delete_says_that_the_access_opens_nothing_more_and_the_data_stays(lists_page, size, name, of, owner):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, "data/accesses", name)
  # Asked at the Access's owner, as the API asks it.
  assert stand.asked[-1] == {"verb": "delete", "reef": "data", "kinds": "accesses", "owner": owner}
  deletes.press(page)
  box = deletes.dialog_in(page, expect)
  expect(box.locator("h2")).to_have_text(f"Delete {name}?")
  expect(box.locator(".project-delete-text")).to_have_text(f"It opens {of} no more, and a waiting request is withdrawn. The data stays.")
  deletes.fits(page, expect, box)
  deletes.shot(page, f"delete-{name}", size)
  deletes.confirm(page, name)
  expect(box).to_have_count(0)
  expect(page.locator(".nk-outcome-said")).to_have_text(f"{name} deleted")
  expect(deletes.rows(page)).to_have_text([each for each in NAMES if each != name])
  assert stand.sent == [f"data/accesses/{name}"]


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("may", [False, "create"])
def test_who_may_not_delete_an_access_reads_it_all_and_sees_no_action(lists_page, size, may):
  """Create comes with the forms, so who may only ask sees none either."""
  opened, expect = lists_page
  page, stand = opened_at(opened, size, "data/accesses", "live-view-checks", may=may)
  screen = page.locator(SCREEN_AT)
  expect(screen.locator(".nk-facts dd")).to_have_text(["nereus-checks", "ana@example.com", "8 hours"])
  expect(screen.locator('[data-act="delete"]')).to_have_count(0)
  for name in ("Create", "Edit"):
    expect(screen.get_by_role("button", name=name)).to_have_count(0)
  expect(page.locator(".nk-fab:visible")).to_have_count(0)
  # The sentence tells to delete it, so only who may reads it.
  expect(screen.locator(".nk-card-foot")).to_have_count(0)
  assert stand.asked and stand.sent == []


def test_who_may_delete_and_no_more_sees_delete(lists_page):
  opened, expect = lists_page
  page, _ = opened_at(opened, DESKTOP, "data/accesses", "live-view-checks", may="delete")
  expect(page.locator(f'{SCREEN_AT} .nk-item-bar [data-act="delete"]')).to_have_count(1)


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("held, words", [
  (FORBIDDEN, "You may not delete live-view-checks: ask an administrator."),
  ((503, {"error": {"code": "ReefMissing", "message": "raw words"}}), "The API failed: try again."),
  ("abort", "The connection dropped before the API answered."),
])
def test_a_delete_that_is_refused_says_why_and_the_access_stays(lists_page, size, held, words):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, "data/accesses", "live-view-checks", held=held)
  deletes.press(page)
  deletes.confirm(page, "live-view-checks")
  box = page.locator(deletes.DIALOG)
  panel = deletes.refusal(page, expect, "live-view-checks", held, words)
  deletes.shot(page, f"refused-{held if isinstance(held, str) else held[0]}", size)
  deletes.go_back(expect, panel)
  box.locator('[data-act="cancel"]').click()
  expect(page.locator(f"{SCREEN_AT} .nk-item-title")).to_contain_text("live-view-checks")
  assert len(stand.items["data/accesses"]) == len(NAMES)


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("place, many, title, empty", [
  ("data/products", "products", "Products", "A data product is the contract of its tables, owned by a Team."),
  ("data/accesses", "accesses", "Accesses", "An access is one person's request to read a data product."),
])
def test_a_failed_read_says_so_and_who_may_not_list_is_told(lists_page, size, place, many, title, empty):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, place, reads={place: (503, {"error": {"code": "ReefMissing", "message": "no"}})})
  screen = page.locator(SCREEN_AT)
  expect(screen.locator(".nk-pane-rows .nk-empty-title")).to_have_text(f"The {many} could not be read")
  deletes.shot(page, f"failed-{many}", size)
  stand.reads[place] = FORBIDDEN
  screen.locator(".nk-pane-rows").get_by_role("button", name="Retry").click()
  expect(screen.locator(".nk-pane-rows .nk-empty-title")).to_have_text(f"You have no access to {title} here.")
  stand.reads[place] = (200, {"items": []})
  read_again(page)
  expect(screen.locator(".nk-pane-rows")).to_contain_text(empty)
  deletes.shot(page, f"empty-{many}", size)
  del stand.reads[place]
  read_again(page)
  expect(deletes.rows(page)).to_have_count(len(ITEMS[place]))


@pytest.mark.parametrize("size", [PHONE, SHORT])
def test_the_products_in_portuguese(lists_page, size):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, "data/products", "lake-runs")
  in_portuguese(page)
  screen = page.locator(SCREEN_AT)
  expect(screen.locator(".nk-facts dt")).to_have_text(["Dono", "Versão", "Tabelas"])
  expect(screen.locator(".nk-about dt")).to_have_text(["Nome", "Versão", "Situação", "Versão do ODCS", "Dono", "Criação"])
  expect(screen.locator(".nk-about dd").nth(2)).to_have_text("Não informada")
  expect(screen.locator(".nk-card", has_text="Usado por").locator(".nk-row")).to_have_text(["acesso/nightly-exportUm acesso a ele", "tabela/newUma das tabelas dele"])
  # The kind's title, in the list's own filter: the tabs are the shell's, in the portal's language.
  expect(screen.get_by_placeholder("Filtrar Produtos", exact=True)).to_have_count(1)
  stand.reads["data/products"] = (200, {"items": []})
  read_again(page)
  expect(screen.locator(".nk-pane-rows")).to_contain_text("Um produto de dados é o contrato das suas tabelas, e o dono é um Team.")


@pytest.mark.parametrize("size", [PHONE, SHORT])
def test_the_accesses_in_portuguese(lists_page, size):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, "data/accesses", "live-view-checks")
  in_portuguese(page)
  screen = page.locator(SCREEN_AT)
  expect(screen.locator(".nk-facts dt")).to_have_text(["Produto", "Pedido por", "Duração"])
  expect(screen.get_by_placeholder("Filtrar Acessos", exact=True)).to_have_count(1)
  expect(screen.locator(".nk-about dt")).to_have_text(["Nome", "Produto", "Motivo", "Pedido por", "Duração", "Concedido em", "Termina em", "Secret do login", "Dono", "Mandate", "Criação"])
  expect(screen.locator(".nk-pane-row .nk-state-chip")).to_have_text(["Revogado", "Concedido", "Concedido", "Expirado", "Pendente", "Rejeitado"])
  expect(screen.locator(".nk-subjects-side .nk-row").first).to_have_text("produto/nereus-checksO que ele lê")
  expect(screen.locator(".nk-card-foot")).to_have_text(["Um acesso não muda: apague e peça de novo."])
  deletes.shot(page, "access-pt", size)
  deletes.press(page)
  box = deletes.dialog_in(page, expect)
  expect(box.locator(".project-delete-text")).to_have_text("Ele não abre mais nereus-checks, e um pedido em espera é retirado. Os dados ficam.")
  deletes.fits(page, expect, box)
  deletes.shot(page, "delete-pt", size)
  box.locator('[data-act="cancel"]').click()
  page.evaluate("() => { location.hash = '#/data/accesses/orders-report'; }")
  expect(screen.locator(".nk-facts dd")).to_have_text(["shop-orders", "carla@example.com", "Para sempre"])
  expect(screen.locator(".nk-about dd").nth(5)).to_have_text("Não concedido")
  # One that changed owner is revoked by another reason, with the same word.
  stand.one("data/accesses", "live-view-checks")["status"] = over("Revoked", "OwnerChanged", MOVED, "2026-12-24T10:00:00Z")
  read_again(page)
  expect(screen.locator(".nk-pane-row .nk-state-chip").nth(1)).to_have_text("Revogado")
  stand.reads["data/accesses"] = (200, {"items": []})
  read_again(page)
  expect(screen.locator(".nk-pane-rows")).to_contain_text("Um acesso é o pedido de uma pessoa para ler um produto de dados.")


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("size", [PHONE, DESKTOP])
@pytest.mark.parametrize("picture, place, name", [("reef-data-product", "data/products", "nereus-checks"), ("reef-data-accesses", "data/accesses", ""), ("reef-data-access", "data/accesses", "live-view-checks")])
def test_the_screen_matches_its_baseline(lists_page, picture, place, name, size, scheme):
  opened, _ = lists_page
  page, _ = opened_at(opened, size, place, name, scheme=scheme)
  baseline.matches(page, lists.name_of(picture, size, scheme))
