"""The audit Reef's Trails, Holds and Exports in the real portal (#3745), drawn by static/reef-screen.js from the declaration this
repository ships (reefs/audit/screen.yaml), on a stand-in API: each kind's list with its states, an opened item with its facts and why it
is not Ready, what looks after a Trail, and Delete of a Hold and of an Export; a Trail is only read; who may not delete sees none of it;
a read that fails and a delete that is refused say why. What the module does for any Reef is held by test_reef_screen_browser.py and
test_reef_screen_delete_browser.py. At 390 x 844, 412 x 640 and 1440 x 900. NEREUS_UPDATE_BASELINES=1 writes the baselines again
(docs/agent/decks.md); NEREUS_SHOTS=<folder> keeps a picture of each step. Skips when there is no browser."""
import copy
import hashlib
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
SCREEN = yaml.safe_load((REPO / "reefs" / "audit" / "screen.yaml").read_text().replace("API_GROUP", "core.example.com"))["spec"]["screen"]
SCREEN_AT = "nereus-reef-screen:visible"


def sha(text):
  return f"sha256:{hashlib.sha256(text.encode()).hexdigest()}"


# What each Nereid writes, in its own words: controllers/apseudes (trail.py, periods.py), controllers/nemertes (s3.py, destination.py,
# compare.py) and controllers/reference (reefs/audit.py).
KEPT = "apseudes keeps the trail on its own volume; the CLI's journal was handed over, up to its sequence 14"
AWAITING = ("apseudes keeps the trail on its own volume and waits for the hand-over of the CLI's journal, sent through the Nereus API once a person signs in "
            "with 'nereus login' (#2386)")
HOLD_KEPT = "apseudes deletes nothing from the trail, so the period is kept anyway"
UNREACHABLE = ("nemertes cannot reach the trail's store s3://audit-trail since 2026-12-24T11:47:00Z (no answer): 4120 entries spilled to its volume (12 MiB of 1 GiB), "
               "written to the store in order once it answers; no digest is signed meanwhile")
UNREADABLE = "nemertes could not read path B s3://audit-log (ConnectionError): the last comparison stands; check the store's endpoint and the Secret nemertes-path-b"
NO_DESTINATION = "nemertes keeps nothing: its Mandate's params name no destination; name one with 'nereus mandate apply'"
HEAD, HANDED, PACKAGE, NOTHING = sha("head"), sha("handed over"), sha("package"), sha("")


def not_yet(kind):
  return f"nemertes does not yet keep a {kind} in s3:// (a later step of #2173): only the Trail is kept"


def status(ready, reason, message, at, **fields):
  return {**fields, "conditions": [{"type": "Ready", "status": str(ready), "reason": reason, "message": message, "lastTransitionTime": at}], "observedGeneration": 1}


def thing(kind, name, created, spec, found=None):
  """An object as the cluster gives it, with what its Nereid wrote; none: not looked at yet."""
  return {"apiVersion": "audit.getnereus.dev/v1alpha1", "kind": kind, "metadata": {"name": name, "uid": f"uid-{name}", "creationTimestamp": created, "generation": 1},
          "spec": spec, **({"status": found} if found else {})}


def period(first, last, why):
  return {"from": first, "to": last, "reason": why}


def packaged(name, created, spec, lines, digest):
  message = f"apseudes packaged the {lines} line(s) of the trail from {spec['from']} to {spec['to']}"
  return thing("Export", name, created, spec, status(True, "Packaged", message, created, lines=lines, digest=digest))


ITEMS = {
  "trails": [thing("Trail", "default", "2026-11-28T10:00:00Z", {}, status(
    True, "Kept", KEPT, "2026-11-28T10:05:00Z", nereid="apseudes", sequence=1342, head=HEAD, handedOver={"sequence": 14, "hash": HANDED}))],
  "holds": [
    thing("Hold", "case-0001", "2026-12-02T10:00:00Z", period("2026-01-01", "2026-03-31", "case 0001, kept until it closes"), status(True, "Kept", HOLD_KEPT, "2026-12-02T10:00:05Z")),
    thing("Hold", "incident-1218", "2026-12-19T10:00:00Z", period("2026-12-17", "2026-12-19", "the review of the incident of 18 December")),
  ],
  "exports": [
    packaged("november-review", "2026-12-01T10:00:00Z", period("2026-11-01", "2026-11-30", "the monthly review of the administrators' writes"), 0, NOTHING),
    packaged("q4-2026", "2026-12-23T10:00:00Z", period("2026-10-01", "2026-12-31", "the year's audit, for the external auditor"), 1204, PACKAGE),
    thing("Export", "year-2026", "2026-12-24T10:00:00Z", period("2026-01-01", "2026-12-31", "the year, for the auditor")),
  ],
}
SPILLING = status(
  False, "Spilling", UNREACHABLE, "2026-12-24T11:47:00Z", nereid="nemertes", sequence=1342, head=HEAD, handedOver={"sequence": 14, "hash": HANDED},
  spill={"entries": 4120, "bytes": 12582912, "capacity": 1073741824, "since": "2026-12-24T11:47:00.120Z", "storeAnswers": False, "full": False},
  compared={"at": "2026-12-24T11:30:00Z", "since": "2026-12-23T11:15:00Z", "until": "2026-12-24T11:15:00Z", "writes": 86, "matched": 84, "gaps": 2, "trailOnly": 0, "outside": 3, "nereids": 41})
NAMES = {plural: [each["metadata"]["name"] for each in items] for plural, items in ITEMS.items()}
MANDATES = [{"name": "apseudes", "nereid": "apseudes", "default": True}]
ENTRY = {"name": "audit", "icon": "fingerprint", "screen": SCREEN, "kinds": {
  plural: {"kind": kind, "owner": False, "served": True, "mandates": MANDATES} for plural, kind in (("trails", "Trail"), ("holds", "Hold"), ("exports", "Export"))}}


class Api(deletes.Api):
  """The audit Reef's own routes on the stand-in of the delete's tests; reads is what a list answers when it is no list."""

  def __init__(self, page, may, held=None, stays=False):
    self.items, self.may, self.held, self.stays, self.reads = copy.deepcopy(ITEMS), may, held, stays, None
    self.asked, self.sent, self.waiting, self.hold = [], [], [], False
    page.route(f"**{deletes.CAN_I}", self.can_i)
    page.route(re.compile(r"/v1/audit/(trails|holds|exports)(/[^/?]+)?$"), self.answer)

  def can_i(self, route):
    """may: yes or no to all, or the one verb the person has."""
    if not isinstance(self.may, str):
      return super().can_i(route)
    self.asked.append(route.request.post_data_json)
    return route.fulfill(status=200, json={"allowed": self.asked[-1]["verb"] == self.may})

  def answer(self, route):
    plural, name = re.search(r"/v1/audit/(\w+)(?:/([^/?]+))?$", route.request.url).groups()
    if route.request.method == "DELETE":
      self.sent.append(f"{plural}/{name}")
      self.deleted(route, plural, name)
    elif self.reads:
      route.fulfill(status=self.reads[0], json=self.reads[1])
    else:
      route.fulfill(status=200, json={"items": self.items[plural]})


def opened_at(opened, size, where="trails", may=True, scheme="light", reads=None, change=None, **api):
  """where: a kind's plural, or <plural>/<name>. change(items) makes of the stand-in's objects what a test needs, before a read."""
  page = opened(size, scheme, api={**reefs.api(more=(ENTRY,)), **{f"/v1/audit/{plural}": (200, {"items": items}) for plural, items in ITEMS.items()}})
  page.locator('#tabs [data-tab="audit"]').wait_for(state="attached")
  stand = Api(page, may, **api)
  stand.reads = reads
  if change:
    change(stand.items)
  page.evaluate("(hash) => { location.hash = hash; }", f"#/audit/{where}")
  page.locator(f"{SCREEN_AT} .nk-split:not([data-loading])").wait_for()
  if "/" in where and not where.startswith("trails"):
    page.locator(f'{SCREEN_AT}[data-can-delete="known"]').wait_for(timeout=8000)
  return page, stand


def read_again(page):
  page.evaluate("(at) => document.querySelector(at).refresh()", "nereus-reef-screen:not([hidden])")


def in_portuguese(page):
  page.evaluate("() => { for (const each of document.querySelectorAll('nereus-reef-screen')) each.lang = 'pt-BR'; }")


def fields_of(screen):
  """The card Fields, as {label: value}."""
  return dict(zip(screen.locator(".nk-about dt").all_inner_texts(), screen.locator(".nk-about dd").all_inner_texts()))


def test_the_menu_has_the_three_kinds_in_the_area_security(lists_page):
  opened, expect = lists_page
  page, _ = opened_at(opened, DESKTOP)
  page.evaluate("() => { location.hash = '#/status'; }")
  expect(page.locator("#status")).to_be_visible()
  # One area at a time (#4374): Status expanded its own (#4851).
  page.locator('#tabs button[data-area="security"]').click()
  expect(page.locator('#tabs button[data-area="security"]')).to_have_attribute("aria-expanded", "true")
  kinds = page.locator("#menu-panel-security .menu-kinds", has=page.get_by_role("heading", name="Audit", exact=True))
  expect(kinds.locator(".menu-row .label")).to_have_text(["Trails", "Holds", "Exports"])
  deletes.shot(page, "menu", DESKTOP)
  kinds.locator(".menu-row").nth(1).click()
  expect(page).to_have_url(re.compile("#/audit/holds"))
  expect(deletes.rows(page)).to_have_text(NAMES["holds"])


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("plural, states, metas", [
  ("trails", ["Ready"], ["1342 entries"]),
  ("holds", ["Ready", "Pending"], ["2026-01-01 to 2026-03-31", "2026-12-17 to 2026-12-19"]),
  ("exports", ["Ready", "Ready", "Pending"], ["2026-11-01 to 2026-11-30 · 0 lines", "2026-10-01 to 2026-12-31 · 1204 lines", "2026-01-01 to 2026-12-31"]),
])
def test_each_kind_is_listed_with_its_states(lists_page, size, plural, states, metas):
  opened, expect = lists_page
  page, _ = opened_at(opened, size, plural)
  screen = page.locator(SCREEN_AT)
  expect(deletes.rows(page)).to_have_text(NAMES[plural])
  expect(screen.locator(".nk-pane-row .nk-state-chip")).to_have_text(states)
  expect(screen.locator(".nk-pane-row-meta")).to_have_text(metas)
  deletes.shot(page, plural, size)


@pytest.mark.parametrize("size", SIZES)
def test_a_trail_says_how_far_it_goes_and_is_only_read(lists_page, size):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, "trails/default")
  screen = page.locator(SCREEN_AT)
  expect(screen.locator(".nk-item-title")).to_contain_text("default")
  expect(screen.locator(".nk-facts dt")).to_have_text(["Entries", "Retention asked", "Nereid"])
  expect(screen.locator(".nk-facts dd")).to_have_text(["1342", "None", "apseudes"])
  expect(screen.locator(".nk-about dt")).to_have_text([
    "Name", "Entries", "Retention asked", "Last entry's hash", "Taken over from the CLI up to", "Hash of the last one taken over", "Created"])
  expect(screen.locator(".nk-about dd")).to_have_text(["default", "1342", "None", HEAD, "14", HANDED, re.compile("Nov 28, 2026")])
  expect(screen.locator(".nk-subjects-side .nk-row")).to_have_text(["apseudesThe Nereid that looks after it"])
  expect(screen.locator(".nk-item-head .nk-notice")).to_be_hidden()
  expect(screen).to_contain_text("A trail is made with the Reef, and nothing here changes it.")
  # A record: no action, for whoever may do everything, and no right is even asked.
  expect(screen.locator('[data-act="delete"]')).to_have_count(0)
  for name in ("Create", "Edit"):
    expect(screen.get_by_role("button", name=name)).to_have_count(0)
  expect(page.locator(".nk-fab:visible")).to_have_count(0)
  assert not [each for each in stand.asked if each["kinds"] == "trails"]
  deletes.shot(page, "trail", size)


def test_a_trail_that_asks_a_retention_and_holds_nothing_says_so(lists_page):
  """As the reference Nereid answers it: no head and nothing handed over."""
  opened, expect = lists_page

  def change(items):
    items["trails"][0].update(spec={"retention": "7y"}, status=status(True, "Reference", "the reference Nereid keeps no trail", "2026-11-28T10:05:00Z", nereid="reference-audit", sequence=0))
  page, _ = opened_at(opened, DESKTOP, "trails/default", change=change)
  screen = page.locator(SCREEN_AT)
  expect(screen.locator(".nk-facts dd")).to_have_text(["0", "7y", "reference-audit"])
  expect(screen.locator(".nk-about dt")).to_have_text(["Name", "Entries", "Retention asked", "Last entry's hash", "Created"])
  assert fields_of(screen)["Last entry's hash"] == "None yet"


@pytest.mark.parametrize("size", SIZES)
def test_a_trail_whose_store_does_not_answer_is_on_its_way_and_says_what_waits(lists_page, size):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, "trails/default", change=lambda items: items["trails"][0].update(status=copy.deepcopy(SPILLING)))
  screen = page.locator(SCREEN_AT)
  expect(screen.locator(".nk-item-head .nk-state-chip")).to_have_text("Spilling")
  notice = screen.locator(".nk-item-head .nk-notice")
  expect(notice).to_have_text(f"Spilling. {UNREACHABLE}")
  expect(notice).to_have_attribute("data-tone", "neutral")
  found = fields_of(screen)
  assert {label: found.get(label) for label in ("Entries waiting to be stored", "Writes compared", "Found in the trail", "Gaps", "Only in the trail", "Outside the API", "By Nereids")} == {
    "Entries waiting to be stored": "4120", "Writes compared": "86", "Found in the trail": "84", "Gaps": "2", "Only in the trail": "0", "Outside the API": "3", "By Nereids": "41"}
  assert "Dec 24, 2026" in found["Compared with the cluster"] and "About the comparison" not in found
  deletes.shot(page, "trail-spilling", size)
  # The next comparison cannot be made: the last counts stay, and it says why.
  stand.items["trails"][0]["status"]["compared"]["message"] = UNREADABLE
  read_again(page)
  expect(screen.locator(".nk-about dt", has_text="About the comparison")).to_have_count(1)
  found = fields_of(screen)
  assert (found["About the comparison"], found["Gaps"]) == (UNREADABLE, "2")


def test_a_trail_that_waits_for_the_cli_is_on_its_way_and_one_with_no_destination_failed(lists_page):
  opened, expect = lists_page
  waiting = status(False, "AwaitingHandOver", AWAITING, "2026-11-28T10:00:00Z", nereid="apseudes", sequence=0)
  page, stand = opened_at(opened, PHONE, "trails/default", change=lambda items: items["trails"][0].update(status=waiting))
  screen = page.locator(SCREEN_AT)
  chip, notice = screen.locator(".nk-item-head .nk-state-chip"), screen.locator(".nk-item-head .nk-notice")
  expect(chip).to_have_text("Waiting")
  expect(notice).to_have_text(f"Waiting. {AWAITING}")
  expect(notice).to_have_attribute("data-tone", "neutral")
  stand.items["trails"][0]["status"] = status(False, "NoDestination", NO_DESTINATION, "2026-11-28T10:00:00Z", nereid="nemertes", sequence=0)
  read_again(page)
  expect(chip).to_have_text("Failed")
  expect(notice).to_have_text(NO_DESTINATION)
  expect(notice).to_have_attribute("data-tone", "error")


@pytest.mark.parametrize("size", SIZES)
def test_a_hold_says_its_period_and_why(lists_page, size):
  opened, expect = lists_page
  page, _ = opened_at(opened, size, "holds/case-0001")
  screen = page.locator(SCREEN_AT)
  expect(screen.locator(".nk-facts dt")).to_have_text(["From", "To"])
  expect(screen.locator(".nk-facts dd")).to_have_text(["2026-01-01", "2026-03-31"])
  expect(screen.locator(".nk-about dt")).to_have_text(["Name", "From", "To", "Why", "Created"])
  expect(screen.locator(".nk-about dd")).to_have_text(["case-0001", "2026-01-01", "2026-03-31", "case 0001, kept until it closes", re.compile("Dec 2, 2026")])
  expect(screen.locator(".nk-item-head .nk-notice")).to_be_hidden()
  deletes.shot(page, "hold", size)


@pytest.mark.parametrize("size", SIZES)
def test_an_export_says_its_period_and_its_package(lists_page, size):
  opened, expect = lists_page
  page, _ = opened_at(opened, size, "exports/q4-2026")
  screen = page.locator(SCREEN_AT)
  expect(screen.locator(".nk-facts dt")).to_have_text(["From", "To", "Lines"])
  expect(screen.locator(".nk-facts dd")).to_have_text(["2026-10-01", "2026-12-31", "1204"])
  expect(screen.locator(".nk-about dt")).to_have_text(["Name", "From", "To", "Why", "Lines", "Digest", "Created"])
  expect(screen.locator(".nk-about dd")).to_have_text([
    "q4-2026", "2026-10-01", "2026-12-31", "the year's audit, for the external auditor", "1204", PACKAGE, re.compile("Dec 23, 2026")])
  deletes.shot(page, "export", size)
  # One nobody packaged yet has none of it, and no word for what is missing.
  page.evaluate("() => { location.hash = '#/audit/exports/year-2026'; }")
  expect(screen.locator(".nk-facts dt")).to_have_text(["From", "To"])
  expect(screen.locator(".nk-about dt")).to_have_text(["Name", "From", "To", "Why", "Created"])


@pytest.mark.parametrize("plural, name, kind", [("holds", "case-0001", "Hold"), ("exports", "q4-2026", "Export")])
@pytest.mark.parametrize("size", SIZES)
def test_a_request_its_nereid_does_not_keep_is_a_failure_and_says_why(lists_page, size, plural, name, kind):
  opened, expect = lists_page

  def change(items):
    next(each for each in items[plural] if each["metadata"]["name"] == name)["status"] = status(False, "NotApplicable", not_yet(kind), "2026-12-24T10:00:00Z")
  page, _ = opened_at(opened, size, f"{plural}/{name}", change=change)
  screen = page.locator(SCREEN_AT)
  expect(screen.locator(".nk-item-head .nk-state-chip")).to_have_text("Failed")
  notice = screen.locator(".nk-item-head .nk-notice")
  expect(notice).to_have_text(not_yet(kind))
  expect(notice).to_have_attribute("data-tone", "error")
  deletes.shot(page, f"{plural}-not-kept", size)


def test_a_changed_export_is_not_ready_until_its_nereid_looks(lists_page):
  opened, expect = lists_page
  page, stand = opened_at(opened, DESKTOP, "exports/q4-2026")
  chip = page.locator(f"{SCREEN_AT} .nk-item-head .nk-state-chip")
  expect(chip).to_have_text("Ready")
  changed = stand.items["exports"][1]
  changed["spec"]["from"], changed["metadata"]["generation"] = "2026-07-01", 2
  read_again(page)
  expect(chip).to_have_text("Pending")
  changed["status"]["observedGeneration"] = 2
  read_again(page)
  expect(chip).to_have_text("Ready")


SAYS = {"holds": "The period goes back to the trail's retention. This deletes no entry.", "exports": "Only the request goes. This deletes no entry."}


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("plural, name", [("holds", "case-0001"), ("exports", "q4-2026")])
def test_delete_says_that_no_entry_goes(lists_page, size, plural, name):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, f"{plural}/{name}")
  # It has no owner, so it is asked on the instance, as the API asks it.
  assert stand.asked[-1] == {"verb": "delete", "reef": "audit", "kinds": plural}
  deletes.press(page)
  box = deletes.dialog_in(page, expect)
  expect(box.locator("h2")).to_have_text(f"Delete {name}?")
  expect(box.locator(".project-delete-text")).to_have_text(SAYS[plural])
  deletes.fits(page, expect, box)
  deletes.shot(page, f"delete-{plural}", size)
  deletes.confirm(page, name)
  expect(box).to_have_count(0)
  expect(page.locator(".nk-outcome-said")).to_have_text(f"{name} deleted")
  expect(deletes.rows(page)).to_have_text([each for each in NAMES[plural] if each != name])
  assert stand.sent == [f"{plural}/{name}"]


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("may", [False, "apply"])
@pytest.mark.parametrize("plural, name, first", [("holds", "case-0001", "2026-01-01"), ("exports", "q4-2026", "2026-10-01")])
def test_who_may_not_delete_reads_it_all_and_sees_no_action(lists_page, size, may, plural, name, first):
  """Create and Edit come with the forms, so nobody sees them."""
  opened, expect = lists_page
  page, stand = opened_at(opened, size, f"{plural}/{name}", may=may)
  screen = page.locator(SCREEN_AT)
  expect(screen.locator(".nk-facts dd").first).to_have_text(first)
  expect(screen.locator('[data-act="delete"]')).to_have_count(0)
  for word in ("Create", "Edit"):
    expect(screen.get_by_role("button", name=word)).to_have_count(0)
  expect(page.locator(".nk-fab:visible")).to_have_count(0)
  assert stand.asked and stand.sent == []


@pytest.mark.parametrize("plural, name", [("holds", "case-0001"), ("exports", "q4-2026")])
def test_who_may_delete_and_no_more_sees_delete(lists_page, plural, name):
  opened, expect = lists_page
  page, _ = opened_at(opened, DESKTOP, f"{plural}/{name}", may="delete")
  expect(page.locator(f'{SCREEN_AT} .nk-item-bar [data-act="delete"]')).to_have_count(1)


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("held, words", [
  ((403, reefs.FORBIDDEN), "You may not delete case-0001: ask an administrator."),
  # The API has no rule of its own that refuses one, so a 409 is the cluster's no, in its words (api/server.py).
  ((409, {"error": {"code": "Refused", "message": "admission refused the hold"}}), "admission refused the hold"),
  ((503, {"error": {"code": "ReefMissing", "message": "raw words"}}), "The API failed: try again."),
  ("abort", "The connection dropped before the API answered."),
])
def test_a_delete_that_is_refused_says_why_and_the_hold_stays(lists_page, size, held, words):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, "holds/case-0001", held=held)
  deletes.press(page)
  deletes.confirm(page, "case-0001")
  box = page.locator(deletes.DIALOG)
  panel = deletes.refusal(page, expect, "case-0001", held, words)
  deletes.shot(page, f"refused-{held if isinstance(held, str) else held[0]}", size)
  deletes.go_back(expect, panel)
  box.locator('[data-act="cancel"]').click()
  expect(page.locator(f"{SCREEN_AT} .nk-item-title")).to_contain_text("case-0001")
  assert len(stand.items["holds"]) == len(NAMES["holds"])


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("plural, title, empty", [
  ("trails", "Trails", "A trail is the record of every write, kept so it cannot be changed."),
  ("holds", "Holds", "A hold keeps a period of the trail beyond its retention."),
  ("exports", "Exports", "An export is a period of the trail, packaged for an auditor."),
])
def test_a_failed_read_says_so_and_who_may_not_list_is_told(lists_page, size, plural, title, empty):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, plural, reads=(503, {"error": {"code": "ReefMissing", "message": "no"}}))
  screen = page.locator(SCREEN_AT)
  expect(screen.locator(".nk-pane-rows .nk-empty-title")).to_have_text(f"The {plural} could not be read")
  deletes.shot(page, f"failed-{plural}", size)
  stand.reads = (403, reefs.FORBIDDEN)
  screen.locator(".nk-pane-rows").get_by_role("button", name="Retry").click()
  expect(screen.locator(".nk-pane-rows .nk-empty-title")).to_have_text(f"You have no access to {title} here.")
  stand.reads = (200, {"items": []})
  read_again(page)
  expect(screen.locator(".nk-pane-rows")).to_contain_text(empty)
  stand.reads = None
  read_again(page)
  expect(deletes.rows(page)).to_have_count(len(NAMES[plural]))


@pytest.mark.parametrize("size", [PHONE, SHORT])
def test_a_trail_in_portuguese(lists_page, size):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, "trails/default", change=lambda items: items["trails"][0].update(status=copy.deepcopy(SPILLING)))
  stand.items["trails"][0]["status"]["compared"]["message"] = UNREADABLE
  read_again(page)
  in_portuguese(page)
  screen = page.locator(SCREEN_AT)
  expect(screen.locator(".nk-facts dt")).to_have_text(["Registros", "Retenção pedida", "Nereid"])
  expect(screen.locator(".nk-facts dd")).to_have_text(["1342", "Nenhuma", "nemertes"])
  expect(screen.locator(".nk-about dt")).to_have_text([
    "Nome", "Registros", "Retenção pedida", "Hash do último registro", "Recebidos da CLI até o", "Hash do último recebido", "Registros à espera de gravação",
    "Comparado com o cluster", "Escritas comparadas", "Encontradas no trail", "Lacunas", "Só no trail", "Fora da API", "Por Nereids", "Sobre a comparação", "Criação"])
  expect(screen.locator(".nk-item-head .nk-state-chip")).to_have_text("Gravação pendente")
  expect(screen.locator(".nk-pane-row-meta")).to_have_text("nemertes · 1342 registros")
  expect(screen).to_contain_text("Um trail é feito com o Reef, e nada aqui o altera.")
  deletes.shot(page, "trail-pt", size)
  stand.items["trails"][0]["status"] = status(False, "AwaitingHandOver", AWAITING, "2026-11-28T10:00:00Z", nereid="apseudes", sequence=0)
  read_again(page)
  expect(screen.locator(".nk-item-head .nk-state-chip")).to_have_text("Em espera")
  assert fields_of(screen)["Hash do último registro"] == "Ainda não há"
  del stand.items["trails"][0]["status"]
  read_again(page)
  expect(screen.locator(".nk-facts dd").first).to_have_text("Desconhecidos")
  stand.reads = (200, {"items": []})
  read_again(page)
  expect(screen.locator(".nk-pane-rows")).to_contain_text("Um trail é o registro de cada escrita, guardado para não ser alterado.")


@pytest.mark.parametrize("size", [PHONE, SHORT])
@pytest.mark.parametrize("plural, name, labels, meta, says, empty", [
  ("holds", "case-0001", ["Nome", "De", "Até", "Motivo", "Criação"], "2026-01-01 a 2026-03-31",
   "O período volta à retenção do trail. Isso não apaga nenhum registro.", "Um hold guarda um período do trail além da retenção."),
  ("exports", "q4-2026", ["Nome", "De", "Até", "Motivo", "Linhas", "Digest", "Criação"], "2026-10-01 a 2026-12-31 · 1204 linhas",
   "Só o pedido é apagado. Isso não apaga nenhum registro.", "Um export é um período do trail, empacotado para um auditor."),
])
def test_a_request_in_portuguese(lists_page, size, plural, name, labels, meta, says, empty):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, f"{plural}/{name}")
  in_portuguese(page)
  screen = page.locator(SCREEN_AT)
  expect(screen.locator(".nk-about dt")).to_have_text(labels)
  expect(screen.locator(".nk-pane-row-meta").nth(NAMES[plural].index(name))).to_have_text(meta)
  deletes.press(page)
  box = deletes.dialog_in(page, expect)
  expect(box.locator(".project-delete-text")).to_have_text(says)
  deletes.fits(page, expect, box)
  deletes.shot(page, f"delete-{plural}-pt", size)
  box.locator('[data-act="cancel"]').click()
  stand.reads = (200, {"items": []})
  read_again(page)
  expect(screen.locator(".nk-pane-rows")).to_contain_text(empty)


def test_an_export_a_nereid_keeps_somewhere_says_where(lists_page):
  """No Nereid writes the address yet; the contract gives it to the one that will keep the package (reefs/audit/exports.yaml)."""
  opened, expect = lists_page
  page, stand = opened_at(opened, PHONE, "exports/q4-2026")
  stand.items["exports"][1]["status"]["address"] = "s3://audit-exports/q4-2026.tar.gz"
  read_again(page)
  screen = page.locator(SCREEN_AT)
  expect(screen.locator(".nk-about dt", has_text="Address")).to_have_count(1)
  assert fields_of(screen)["Address"] == "s3://audit-exports/q4-2026.tar.gz"
  in_portuguese(page)
  expect(screen.locator(".nk-about dt", has_text="Endereço")).to_have_count(1)


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("size", [PHONE, DESKTOP])
@pytest.mark.parametrize("where", ["exports", "trails/default"])
def test_the_screen_matches_its_baseline(lists_page, where, size, scheme):
  """The list of Exports, which on a desktop opens its first, and the Trail."""
  opened, _ = lists_page
  page, _ = opened_at(opened, size, where, scheme=scheme)
  baseline.matches(page, lists.name_of("reef-audit-item" if "/" in where else "reef-audit", size, scheme))
