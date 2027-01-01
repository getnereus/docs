"""The storage Reef's Buckets in the real portal (#3736), drawn by static/reef-screen.js from the declaration this repository ships
(reefs/storage/screen.yaml), on a stand-in API: the list with its states and its two Nereids, an opened Bucket with its facts, why
it is not Ready and what looks after it, and Delete; one that is being deleted and still holds objects says so; who may not delete
sees none of it; a read that fails and a delete that is refused say why. What the module does for any Reef is held by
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
SCREEN = yaml.safe_load((REPO / "reefs" / "storage" / "screen.yaml").read_text().replace("API_GROUP", "core.example.com"))["spec"]["screen"]
SCREEN_AT = "nereus-reef-screen:visible"
SHOP, BILLING, CORE = ({"kind": "Project", "id": name} for name in ("shop", "billing", "core"))
# Where each Nereid serves S3 and the Secret's place, as they write them (controllers/seaweedfs, controllers/versity).
SEAWEEDFS, VERSITY, SYSTEM = "http://seaweedfs-all-in-one.seaweedfs.svc:8333", "http://versitygw.versitygw.svc:7070", "nereus-system"
READY = "The bucket {name} is in {tool} at {endpoint}; its credential is in the Secret " + SYSTEM + "/{name}-bucket."
LOCK = {"mode": "compliance", "retention": "7d"}
UNABLE = ("The Bucket asks for Object Lock (spec.objectLock), and the Nereid seaweedfs does not enforce it (it publishes no storage.getnereus.dev/object-lock): "
          "nothing is made. Put in spec.mandate a Mandate whose Nereid publishes storage.getnereus.dev/object-lock and apply the Bucket again, "
          "or delete it and create it with --object-lock and no --mandate, which picks one.")
HOLDS = (f"The bucket reports-archive still holds objects, versions or delete markers: Nereus never empties a bucket. Empty it first, with the credential of the Secret "
         f"{SYSTEM}/reports-archive-bucket; the delete goes on by itself once it is empty.")
TAKEN = ("The name shop-exports is already taken in SeaweedFS by a bucket this Bucket did not make: it is left as it is, and nothing was written. "
         "Give the Bucket another name, or remove that bucket from SeaweedFS first.")
WAITS = f"Waiting for SeaweedFS's S3 API at {SEAWEEDFS} to answer: it is tried again on each pass."


# The steps of a teardown as the seaweedfs Nereid writes them, the first one stopped.
STEPS = [{"name": "bucket", "state": "Failed", "startedAt": "2026-12-24T09:00:00Z", "message": HOLDS},
         {"name": "secret", "state": "Pending", "message": f"The Secret {SYSTEM}/reports-archive-bucket waits."},
         {"name": "user", "state": "Pending", "message": "The SeaweedFS user bucket-reports-archive and its access key waits."}]


def bucket(name, owner, created, phase=None, reason=None, message="", nereid="seaweedfs", lock=None, versioning=False, made=False, deleted=None, steps=None):
  """A Bucket as its Nereid writes it: a phase and a reason, the endpoint and the Secret's name once it is made, and the generation
  it looked at. No phase: not looked at yet."""
  endpoint = {"seaweedfs": SEAWEEDFS, "versity": VERSITY}[nereid]
  ready = {"type": "Ready", "status": "True" if phase == "Ready" else "False", "reason": reason, "message": message, "lastTransitionTime": created}
  status = {"phase": phase, "nereid": nereid, "mandate": nereid, **({"endpoint": endpoint, "binding": {"secret": f"{name}-bucket"}} if made else {}), **({"steps": steps} if steps else {}), "conditions": [ready], "observedGeneration": 1}
  return {"apiVersion": "storage.getnereus.dev/v1alpha1", "kind": "Bucket",
          "metadata": {"name": name, "namespace": SYSTEM, "uid": f"uid-{name}", "creationTimestamp": created, "generation": 1, **({"deletionTimestamp": deleted} if deleted else {})},
          "spec": {"owner": owner, "engine": "s3", "versioning": versioning, **({"mandate": nereid} if nereid == "versity" else {}), **({"objectLock": lock} if lock else {})},
          "status": status if phase else {}}


def provisioned(name, owner, created, nereid="seaweedfs", **more):
  tool, endpoint = {"seaweedfs": ("SeaweedFS", SEAWEEDFS), "versity": ("Versity Gateway", VERSITY)}[nereid]
  return bucket(name, owner, created, "Ready", "Provisioned", READY.format(name=name, tool=tool, endpoint=endpoint), nereid=nereid, made=True, **more)


BUCKETS = [
  bucket("ledger", BILLING, "2026-12-20T10:00:00Z", "Failed", "CapabilityMissing", UNABLE, lock=LOCK, versioning=True),
  provisioned("nereus-backups", CORE, "2026-11-05T10:00:00Z"),
  bucket("new", SHOP, "2026-12-24T11:00:00Z"),
  bucket("reports", BILLING, "2026-12-24T10:00:00Z", "Provisioning", "Provisioning", WAITS),
  bucket("reports-archive", BILLING, "2026-11-30T10:00:00Z", "Deleting", "BucketNotEmpty", HOLDS, versioning=True, deleted="2026-12-24T09:00:00Z", steps=STEPS),
  bucket("shop-exports", SHOP, "2026-12-23T10:00:00Z", "Failed", "ProvisioningFailed", TAKEN),
  provisioned("trail", CORE, "2026-12-12T10:00:00Z", nereid="versity", lock=LOCK, versioning=True),
]
ITEMS = {"buckets": BUCKETS}
NAMES = [each["metadata"]["name"] for each in BUCKETS]
STATES = ["Failed", "Ready", "Pending", "Provisioning", "Deleting", "Failed", "Ready"]
ENTRY = {"name": "storage", "icon": "inventory-2", "screen": SCREEN, "kinds": {"buckets": {
  "kind": "Bucket", "owner": True, "served": True, "mandates": [{"name": "seaweedfs", "nereid": "seaweedfs", "default": True}, {"name": "versity", "nereid": "versity", "default": False}]}}}


class Api(deletes.Api):
  """The storage Reef's own routes on the stand-in of the delete's tests; reads is what the list answers when it is no list."""

  def __init__(self, page, may, held=None, stays=False):
    self.items, self.may, self.held, self.stays, self.reads = copy.deepcopy({"buckets": BUCKETS}), may, held, stays, None
    self.asked, self.sent, self.waiting, self.hold = [], [], [], False
    page.route(f"**{deletes.CAN_I}", self.can_i)
    page.route(re.compile(r"/v1/storage/buckets(/[^/?]+)?$"), self.answer)

  def can_i(self, route):
    """may: yes or no to all, or the one verb the person has."""
    if not isinstance(self.may, str):
      return super().can_i(route)
    self.asked.append(route.request.post_data_json)
    return route.fulfill(status=200, json={"allowed": self.asked[-1]["verb"] == self.may})

  def answer(self, route):
    if route.request.method == "DELETE":
      self.sent.append(route.request.url.split("/")[-1])
      self.deleted(route, "buckets", self.sent[-1])
    elif self.reads:
      route.fulfill(status=self.reads[0], json=self.reads[1])
    else:
      route.fulfill(status=200, json={"items": self.items["buckets"]})


def opened_at(opened, size, name="", may=True, scheme="light", reads=None, **api):
  page = opened(size, scheme, api={**reefs.api(more=(ENTRY,)), "/v1/storage/buckets": (200, {"items": BUCKETS})})
  page.locator('#tabs [data-tab="storage"]').wait_for(state="attached")
  stand = Api(page, may, **api)
  stand.reads = reads
  page.evaluate("(hash) => { location.hash = hash; }", f"#/storage/buckets/{name}" if name else "#/storage")
  page.locator(f"{SCREEN_AT} .nk-split:not([data-loading])").wait_for()
  if name and name != "reports-archive":
    page.locator(f'{SCREEN_AT}[data-can-delete="known"]').wait_for(timeout=8000)
  return page, stand


def read_again(page):
  page.evaluate("(at) => document.querySelector(at).refresh()", "nereus-reef-screen:not([hidden])")


def colour(chip):
  return chip.evaluate("(node) => getComputedStyle(node).color")


def test_the_menu_has_the_buckets_in_the_area_data(lists_page):
  opened, expect = lists_page
  page, _ = opened_at(opened, DESKTOP, "trail")
  page.evaluate("() => { location.hash = '#/status'; }")
  expect(page.locator("#status")).to_be_visible()
  # One area at a time (#4374): Status expanded its own (#4851).
  page.locator('#tabs button[data-area="data"]').click()
  expect(page.locator('#tabs button[data-area="data"]')).to_have_attribute("aria-expanded", "true")
  kinds = page.locator("#menu-panel-data .menu-kinds", has=page.get_by_role("heading", name="Storage", exact=True))
  expect(kinds.locator(".menu-row .label")).to_have_text(["Buckets"])
  deletes.shot(page, "menu", DESKTOP)
  kinds.locator(".menu-row").click()
  expect(page).to_have_url(re.compile("#/storage/buckets"))
  expect(deletes.rows(page)).to_have_text(NAMES)


@pytest.mark.parametrize("size", SIZES)
def test_the_buckets_are_listed_with_their_states_their_nereid_and_their_owner(lists_page, size):
  opened, expect = lists_page
  page, _ = opened_at(opened, size)
  screen = page.locator(SCREEN_AT)
  expect(deletes.rows(page)).to_have_text(NAMES)
  chips = screen.locator(".nk-pane-row .nk-state-chip")
  expect(chips).to_have_text(STATES)
  expect(screen.locator(".nk-pane-row-meta")).to_have_text([
    "seaweedfs · project/billing · locked 7d", "seaweedfs · project/core", "project/shop", "seaweedfs · project/billing", "seaweedfs · project/billing", "seaweedfs · project/shop",
    "versity · project/core · locked 7d"])
  # What is still being made has the tone of what is on its way, never a failure's.
  failed, ready, pending, making, *_ = [colour(chip) for chip in chips.all()]
  assert len({failed, pending, ready}) == 3 and making == pending
  deletes.shot(page, "buckets", size)


def test_the_chips_keep_the_buckets_of_one_nereid(lists_page):
  opened, expect = lists_page
  page, _ = opened_at(opened, PHONE)
  page.locator(SCREEN_AT).get_by_role("button", name="versity", exact=True).click()
  expect(deletes.rows(page)).to_have_text(["trail"])


@pytest.mark.parametrize("size", SIZES)
def test_a_bucket_says_its_owner_its_lock_and_what_holds_its_key(lists_page, size):
  opened, expect = lists_page
  page, _ = opened_at(opened, size, "trail")
  screen = page.locator(SCREEN_AT)
  expect(screen.locator(".nk-item-title")).to_contain_text("trail")
  expect(screen.locator(".nk-facts dt")).to_have_text(["Owner", "Versioning", "Object lock"])
  expect(screen.locator(".nk-facts dd")).to_have_text(["project/core", "On", "Compliance"])
  expect(screen.locator(".nk-about dt")).to_have_text(["Name", "Engine", "Versioning", "Object lock", "Locked for", "Secret of its key", "Owner", "Mandate", "Created"])
  expect(screen.locator(".nk-about dd")).to_have_text(["trail", "s3", "On", "Compliance", "7d", "trail-bucket", "project/core", "versity", re.compile("Dec 12, 2026")])
  expect(screen.locator(".nk-subjects-side .nk-row")).to_have_text(["versityThe Nereid that looks after it"])
  expect(screen.locator(".nk-subjects-side a.nk-row")).to_have_attribute("href", "#/nereids/storage/versity")
  expect(screen.locator(".nk-item-head .nk-notice")).to_be_hidden()
  # Neither the namespace nor the address that names one, in what a person sees (the notice of one that is Ready is hidden).
  expect(screen).not_to_contain_text(re.compile(rf"namespace|{SYSTEM}|\.svc", re.IGNORECASE), use_inner_text=True)
  deletes.shot(page, "bucket", size)
  screen.locator(".nk-subjects-side .nk-row").last.scroll_into_view_if_needed()
  deletes.shot(page, "bucket-end", size)


def test_a_bucket_with_no_lock_says_so_and_has_no_time_of_one(lists_page):
  opened, expect = lists_page
  page, stand = opened_at(opened, DESKTOP, "nereus-backups")
  screen = page.locator(SCREEN_AT)
  expect(screen.locator(".nk-facts dd")).to_have_text(["project/core", "Off", "None"])
  expect(screen.locator(".nk-about dt")).to_have_text(["Name", "Engine", "Versioning", "Object lock", "Secret of its key", "Owner", "Mandate", "Created"])
  stand.items["buckets"][1]["spec"].update(objectLock={"mode": "governance", "retention": "1y"}, versioning=True)
  read_again(page)
  expect(screen.locator(".nk-facts dd")).to_have_text(["project/core", "On", "Governance"])


@pytest.mark.parametrize("name, tone, words", [
  ("ledger", "error", UNABLE),
  ("shop-exports", "error", TAKEN),
  ("reports", "neutral", f"Provisioning. {WAITS}"),
  ("reports-archive", "neutral", HOLDS),
])
@pytest.mark.parametrize("size", SIZES)
def test_a_bucket_that_is_not_ready_says_why(lists_page, size, name, tone, words):
  opened, expect = lists_page
  page, _ = opened_at(opened, size, name)
  screen = page.locator(SCREEN_AT)
  notice = screen.locator(".nk-item-head .nk-notice")
  expect(notice).to_be_visible()
  expect(notice).to_have_text(words)
  expect(notice).to_have_attribute("data-tone", tone)
  # Nothing holds a key that was not made.
  expect(screen.locator(".nk-about dt", has_text="Secret of its key")).to_have_count(0)
  expect(screen.locator(".nk-item-head .nk-state-chip")).to_have_text(STATES[NAMES.index(name)])
  deletes.shot(page, f"bucket-{name}", size)


def test_a_bucket_that_moved_and_waits_to_be_emptied_is_on_its_way(lists_page):
  """Its Mandate names another Nereid, so the one that made it releases it as it deletes one, with nothing being deleted."""
  opened, expect = lists_page
  page, stand = opened_at(opened, DESKTOP, "reports-archive")
  del stand.items["buckets"][4]["metadata"]["deletionTimestamp"]
  read_again(page)
  expect(page.locator(f"{SCREEN_AT} .nk-item-head .nk-state-chip")).to_have_text("Pending")
  expect(page.locator(f"{SCREEN_AT} .nk-item-head .nk-notice:visible")).to_have_attribute("data-tone", "neutral")


@pytest.mark.parametrize("reason, word", [("CleanupFailed", "Pending"), ("Provisioning", "Provisioning")])
def test_a_bucket_that_moved_and_is_taken_down_again_is_no_failure(lists_page, reason, word):
  opened, expect = lists_page
  page, stand = opened_at(opened, DESKTOP, "reports-archive")
  moved = stand.items["buckets"][4]
  del moved["metadata"]["deletionTimestamp"]
  moved["status"]["conditions"][0].update(reason=reason, message="It is tried again on each pass.")
  read_again(page)
  expect(page.locator(f"{SCREEN_AT} .nk-item-head .nk-state-chip")).to_have_text(word)
  expect(page.locator(f"{SCREEN_AT} .nk-item-head .nk-notice:visible")).to_have_attribute("data-tone", "neutral")


def test_a_bucket_with_a_key_that_only_reads_names_its_secret(lists_page):
  opened, expect = lists_page
  page, stand = opened_at(opened, PHONE, "nereus-backups")
  labels = page.locator(f"{SCREEN_AT} .nk-about dt")
  expect(labels.filter(has_text="Secret of its key")).to_have_count(1)
  expect(labels.filter(has_text="Secret of its read key")).to_have_count(0)
  asks = stand.items["buckets"][1]
  asks["spec"]["readKey"] = True
  asks["status"]["readBinding"] = {"secret": "nereus-backups-bucket-read"}
  read_again(page)
  expect(labels.nth(5)).to_have_text("Secret of its read key")
  expect(page.locator(f"{SCREEN_AT} .nk-about dd").nth(5)).to_have_text("nereus-backups-bucket-read")
  page.evaluate("() => { for (const each of document.querySelectorAll('nereus-reef-screen')) each.lang = 'pt-BR'; }")
  expect(labels.nth(5)).to_have_text("Secret da chave de leitura")


def test_a_changed_bucket_is_not_ready_until_its_nereid_looks(lists_page):
  opened, expect = lists_page
  page, stand = opened_at(opened, DESKTOP, "nereus-backups")
  chip = page.locator(f"{SCREEN_AT} .nk-item-head .nk-state-chip")
  expect(chip).to_have_text("Ready")
  changed = stand.items["buckets"][1]
  changed["spec"]["versioning"], changed["metadata"]["generation"] = True, 2
  read_again(page)
  expect(chip).to_have_text("Pending")
  expect(page.locator(f"{SCREEN_AT} .nk-item-head .nk-notice")).to_be_hidden()
  changed["status"]["observedGeneration"] = 2
  read_again(page)
  expect(chip).to_have_text("Ready")


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("name", ["nereus-backups", "ledger"])
def test_delete_says_that_only_an_empty_bucket_goes(lists_page, size, name):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, name)
  # Asked at the Bucket's owner, as the API asks it.
  assert stand.asked[-1] == {"verb": "delete", "reef": "storage", "kinds": "buckets", "owner": CORE if name == "nereus-backups" else BILLING}
  deletes.press(page)
  box = deletes.dialog_in(page, expect)
  expect(box.locator("h2")).to_have_text(f"Delete {name}?")
  expect(box.locator(".project-delete-text")).to_have_text("Only an empty bucket is deleted: one with objects waits until they are gone. This cannot be undone.")
  deletes.fits(page, expect, box)
  deletes.shot(page, f"delete-{name}", size)
  deletes.confirm(page, name)
  expect(box).to_have_count(0)
  expect(page.locator(".nk-outcome-said")).to_have_text(f"{name} deleted")
  expect(deletes.rows(page)).to_have_text([each for each in NAMES if each != name])
  assert stand.sent == [name]


@pytest.mark.parametrize("size", SIZES)
def test_a_deleted_bucket_that_holds_objects_stays_and_says_what_it_waits_for(lists_page, size):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, "nereus-backups", stays=True)
  deletes.press(page)
  deletes.confirm(page, "nereus-backups")
  expect(page.locator(deletes.DIALOG)).to_have_count(0)
  chip = page.locator(f"{SCREEN_AT} .nk-item-head .nk-state-chip")
  expect(chip).to_have_text("Deleting")
  expect(page.locator(f'{SCREEN_AT} [data-act="delete"]')).to_have_count(0)
  # Then its Nereid looks, and finds objects.
  stand.items["buckets"][1]["status"] = {**copy.deepcopy(stand.items["buckets"][4]["status"])}
  read_again(page)
  expect(page.locator(f"{SCREEN_AT} .nk-item-head .nk-notice:visible")).to_have_text(HOLDS)
  expect(chip).to_have_text("Deleting")
  assert stand.sent == ["nereus-backups"]


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("may", [False, "apply"])
def test_who_may_not_delete_reads_it_all_and_sees_no_action(lists_page, size, may):
  """Create and Edit are held by test_reef_storage_screen_form_browser.py: the types of the form are not in this ENTRY, so none is drawn."""
  opened, expect = lists_page
  page, stand = opened_at(opened, size, "trail", may=may)
  screen = page.locator(SCREEN_AT)
  expect(screen.locator(".nk-facts dd")).to_have_text(["project/core", "On", "Compliance"])
  expect(screen.locator('[data-act="delete"]')).to_have_count(0)
  for name in ("Create", "Edit"):
    expect(screen.get_by_role("button", name=name)).to_have_count(0)
  expect(page.locator(".nk-fab:visible")).to_have_count(0)
  expect(screen.locator(".nk-card-foot")).to_have_count(0)
  assert stand.asked and stand.sent == []


def test_who_may_delete_and_no_more_sees_delete(lists_page):
  opened, expect = lists_page
  page, _ = opened_at(opened, DESKTOP, "trail", may="delete")
  expect(page.locator(f'{SCREEN_AT} .nk-item-bar [data-act="delete"]')).to_have_count(1)


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("held, words", [
  ((403, reefs.FORBIDDEN), "You may not delete trail: ask an administrator."),
  # The API has no rule of its own that refuses one, so a 409 is the cluster's no, in its words (api/server.py).
  ((409, {"error": {"code": "Refused", "message": "admission refused the bucket"}}), "admission refused the bucket"),
  ((503, {"error": {"code": "ReefMissing", "message": "raw words"}}), "The API failed: try again."),
  ("abort", "The connection dropped before the API answered."),
])
def test_a_delete_that_is_refused_says_why_and_the_bucket_stays(lists_page, size, held, words):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, "trail", held=held)
  deletes.press(page)
  deletes.confirm(page, "trail")
  box = page.locator(deletes.DIALOG)
  panel = deletes.refusal(page, expect, "trail", held, words)
  deletes.shot(page, f"refused-{held if isinstance(held, str) else held[0]}", size)
  deletes.go_back(expect, panel)
  box.locator('[data-act="cancel"]').click()
  expect(page.locator(f"{SCREEN_AT} .nk-item-title")).to_contain_text("trail")
  assert len(stand.items["buckets"]) == len(NAMES)


@pytest.mark.parametrize("size", SIZES)
def test_a_failed_read_says_so_and_who_may_not_list_is_told(lists_page, size):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, reads=(503, {"error": {"code": "ReefMissing", "message": "no"}}))
  screen = page.locator(SCREEN_AT)
  expect(screen.locator(".nk-pane-rows .nk-empty-title")).to_have_text("The buckets could not be read")
  deletes.shot(page, "failed", size)
  stand.reads = (403, reefs.FORBIDDEN)
  screen.locator(".nk-pane-rows").get_by_role("button", name="Retry").click()
  expect(screen.locator(".nk-pane-rows .nk-empty-title")).to_have_text("You have no access to Buckets here.")
  stand.reads = (200, {"items": []})
  read_again(page)
  expect(screen.locator(".nk-pane-rows")).to_contain_text("A bucket keeps objects over S3, with a key that reaches it alone.")
  deletes.shot(page, "empty", size)
  stand.reads = None
  read_again(page)
  expect(deletes.rows(page)).to_have_count(len(NAMES))


@pytest.mark.parametrize("size", [PHONE, SHORT])
def test_the_screen_in_portuguese(lists_page, size):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, "trail")
  page.evaluate("() => { for (const each of document.querySelectorAll('nereus-reef-screen')) each.lang = 'pt-BR'; }")
  screen = page.locator(SCREEN_AT)
  expect(screen.locator(".nk-facts dt")).to_have_text(["Dono", "Versionamento", "Bloqueio de objetos"])
  expect(screen.locator(".nk-facts dd")).to_have_text(["project/core", "Ligado", "Compliance"])
  expect(screen.locator(".nk-about dt")).to_have_text(["Nome", "Engine", "Versionamento", "Bloqueio de objetos", "Bloqueados por", "Secret da chave", "Dono", "Mandate", "Criação"])
  expect(screen.locator(".nk-pane-row .nk-state-chip")).to_have_text(["Falhou", "Pronto", "Pendente", "Em preparo", "Apagando", "Falhou", "Pronto"])
  expect(screen.locator(".nk-pane-row-meta").last).to_have_text("versity · project/core · bloqueio de 7d")
  deletes.shot(page, "bucket-pt", size)
  deletes.press(page)
  box = deletes.dialog_in(page, expect)
  expect(box.locator(".project-delete-text")).to_have_text("Só um bucket vazio é apagado: um com objetos espera até ficar vazio. Isso não pode ser desfeito.")
  deletes.fits(page, expect, box)
  deletes.shot(page, "delete-pt", size)
  box.locator('[data-act="cancel"]').click()
  page.evaluate("() => { location.hash = '#/storage/buckets/nereus-backups'; }")
  expect(screen.locator(".nk-facts dd")).to_have_text(["project/core", "Desligado", "Nenhum"])
  stand.reads = (200, {"items": []})
  read_again(page)
  expect(screen.locator(".nk-pane-rows")).to_contain_text("Um bucket guarda objetos pelo S3, com uma chave só dele.")


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("size", [PHONE, DESKTOP])
@pytest.mark.parametrize("name", ["", "trail"])
def test_the_screen_matches_its_baseline(lists_page, name, size, scheme):
  """The list, which on a desktop opens its first, one that is not Ready with its notice, and a write-once Bucket."""
  opened, _ = lists_page
  page, _ = opened_at(opened, size, name, scheme=scheme)
  baseline.matches(page, lists.name_of("reef-storage-item" if name else "reef-storage", size, scheme))
