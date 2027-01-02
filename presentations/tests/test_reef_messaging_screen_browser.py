"""The messaging Reef's Topics, Queues, Readers and Writers in the real portal (#3741), drawn by static/reef-screen.js from the declaration this
repository ships (cli/src/nereus/interfaces/messaging/screen.yaml), on a stand-in API: each list with its states, an opened Topic
and Queue with its facts, why it is not Ready and what looks after it, and Delete, which says whether the messages stay; one that
is still used is not deleted and names what uses it; who may not delete sees none of it; a read that fails and a delete that is
refused say why. A Reader and a Writer are listed, opened and deleted by their Environment, and no text says a namespace. What the module does for any Reef is held by test_reef_screen_browser.py and test_reef_screen_delete_browser.py.
At 390 x 844, 412 x 640 and 1440 x 900. NEREUS_UPDATE_BASELINES=1 writes the baselines again (docs/agent/decks.md);
NEREUS_SHOTS=<folder> keeps a picture of each step. Skips when there is no browser."""
import copy
import importlib.machinery
import importlib.util
import pathlib
import re

import column_filter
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
rooms = load("reef_rooms_screen_browser", HERE / "test_reef_rooms_screen_browser.py")
baseline, lists, lists_page = reefs.baseline, reefs.lists, reefs.lists_page
PHONE, SHORT, DESKTOP, SIZES = deletes.PHONE, deletes.SHORT, deletes.DESKTOP, deletes.SIZES
DECLARATION = REPO / "cli" / "src" / "nereus" / "interfaces" / "messaging" / "screen.yaml"
SCREEN = yaml.safe_load(DECLARATION.read_text().replace("API_GROUP", "core.example.com"))["spec"]["screen"]
SCREEN_AT = "nereus-reef-screen:visible"
SHOP, BILLING, CORE, AUDIT = ({"kind": "Project", "id": name} for name in ("shop", "billing", "core", "audit"))
SYSTEM = "nereus-system"
EVENTS, ORDERS, SCRATCH, OLD, NEW = "tpc-2q4xp7k3m9", "tpc-7k3m9q2x4p", "tpc-m9q2x47k3p", "wakeups", "tpc-x4p7k3m9q2"
# What the nats Nereid says of one it does not make (controllers/nats/messaging.py, retention and no_room).
NO_STREAM = ("A Topic with spec.maxAge needs JetStream, and the Mandate nats-plain does not turn it on: "
             "run 'nereus mandate apply nats-plain --reef messaging --nereid nats --param jetstream=true'.")
NO_ROOM = ("The NATS account MESSAGING has no room for its stream, which asks 32M: each stream there reserves its own size. "
           "Give the queue a smaller spec.maxBytes, delete one that nobody uses with deletionPolicy delete, or give the Mandate a larger "
           "--param maxFile and run 'nereus nereid apply nats' again.")
# The API's refusal of the audit's Queue (nereus.audit_hold), which the portal has words of its own for (project-delete.js).
HELD = "queue audit cannot be deleted: the audit of this installation is on for good, and every write is recorded through it. Nothing was changed."


def made(kind, name, owner, created, /, phase=None, reason="Provisioned", message="", mandate="nats", access="shared", policy="retain", **spec):
  """A Topic or a Queue as the API keeps it and the nats Nereid writes its status: its Secret and, with access owner, its own user
  only while it is Ready. No phase: not looked at yet."""
  noun = kind.lower()
  ready = phase == "Ready"
  user = {"account": f"project-{owner['id']}", "user": f"{noun}-{name}"}
  message = message or f"NATS carries it on the stream {noun}-{name} on the subject {noun}s.{name}; where to reach it is in the Secret {SYSTEM}/{name}-{noun}."
  status = {"nereid": "nats", "mandate": mandate, "phase": phase, "observedGeneration": 1,
            **({"binding": {"secret": f"{name}-{noun}"}} if ready else {}), **({"access": user} if ready and access == "owner" else {}),
            "conditions": [{"type": "Ready", "status": "True" if ready else "False", "reason": reason, "message": message, "lastTransitionTime": created}]}
  return {"apiVersion": "messaging.getnereus.dev/v1alpha1", "kind": kind,
          "metadata": {"name": name, "namespace": SYSTEM, "uid": f"uid-{name}", "creationTimestamp": created, "generation": 1},
          "spec": {"owner": owner, "engine": "nats", "mandate": mandate, "access": access, "deletionPolicy": policy, **spec}, "status": status if phase else {}}


# As the API lists them, by NAME; one made before ids has its NAME in metadata.name alone.
TOPICS = [
  made("Topic", EVENTS, CORE, "2026-11-12T10:00:00Z", "Ready", name="events"),
  made("Topic", NEW, SHOP, "2026-12-24T11:00:00Z", name="invoices"),
  made("Topic", ORDERS, SHOP, "2026-11-24T10:00:00Z", "Ready", access="owner", name="orders", maxAge="30d", maxBytes="16M"),
  made("Topic", SCRATCH, BILLING, "2026-12-22T10:00:00Z", "Failed", "ProvisioningFailed", NO_STREAM, mandate="nats-plain", policy="delete", name="scratch", maxAge="12h"),
  made("Topic", OLD, CORE, "2026-11-01T10:00:00Z", "Ready"),
]
QUEUES = [
  made("Queue", "audit", AUDIT, "2026-11-02T10:00:00Z", "Ready", access="owner", discard="new", storage="file", maxAge="5d", maxBytes="32G"),
  made("Queue", "exports", BILLING, "2026-12-09T10:00:00Z", "Ready", access="owner", policy="delete"),
  made("Queue", "jobs", SHOP, "2026-12-01T10:00:00Z", "Ready", access="owner"),
  made("Queue", "mail", SHOP, "2026-12-23T10:00:00Z"),
  made("Queue", "thumbnails", SHOP, "2026-12-23T10:00:00Z", "Failed", "ProvisioningFailed", NO_ROOM, policy="delete"),
]
NO_ENVIRONMENT = "Not in an Environment"
NOT_SERVED = "Its Nereid gives no Secret to environment staging: an administrator allows it."


def credential(kind, name, environment, owner, created, message="", **spec):
  """A Reader or a Writer as the API answers it by its Environment (nereus.messaging_service): status.environment, none in no Environment, where
  can-i is asked in status.owner, no namespace and no status.access."""
  item = made(kind, name, owner, created, "Failed" if message else "Ready", "ProvisioningFailed" if message else "Provisioned", message)
  status = {**item["status"], "owner": owner, **({"environment": environment} if environment else {})}
  metadata = {**{key: value for key, value in item["metadata"].items() if key != "namespace"}, "uid": f"uid-{kind.lower()}-{environment}-{name}"}
  return {**item, "metadata": metadata, "spec": spec, "status": status}


READERS = [
  credential("Reader", "audit-feed", "dev", SHOP, "2026-12-20T10:00:00Z", topic=ORDERS),
  credential("Reader", "audit-feed", "staging", SHOP, "2026-12-21T10:00:00Z", NOT_SERVED, topic=ORDERS),
  credential("Reader", "billing-sync", "", CORE, "2026-12-10T10:00:00Z", topic=EVENTS),
]
WRITERS = [
  credential("Writer", "api-audit", "", AUDIT, "2026-11-02T10:00:00Z", queue="audit", subject="*"),
  credential("Writer", "checkout", "dev", SHOP, "2026-12-20T10:00:00Z", queue="jobs", subject="orders"),
  credential("Writer", "checkout", "staging", SHOP, "2026-12-21T10:00:00Z", queue="jobs", subject="*"),
]
PLACED = {"readers": READERS, "writers": WRITERS}
ITEMS = {"topics": TOPICS, "queues": QUEUES}
NAMES = {plural: [each["metadata"]["name"] for each in items] for plural, items in ITEMS.items()}
# The name the portal shows of each: a Topic's NAME, whose id is its address.
TITLE, CHIPS = rooms.TITLE, rooms.CHIPS
# Over a table the item has no head, and its notice opens its body.
NOTICE = ":is(.nk-item-head, .nk-subjects-body) > .nk-notice"
CALLED = {each["metadata"]["name"]: each["spec"].get("name") or each["metadata"]["name"] for each in [*TOPICS, *QUEUES]}
SHOWN = {plural: [CALLED[name] for name in names] for plural, names in NAMES.items()}
STATES = {"topics": ["Ready", "Pending", "Ready", "Failed", "Ready"], "queues": ["Ready", "Ready", "Ready", "Pending", "Failed"]}
MANDATES = [{"name": "nats", "nereid": "nats", "default": True}, {"name": "nats-plain", "nereid": "nats", "default": False}]
ENTRY = {"name": "messaging", "icon": "hub", "screen": SCREEN, "kinds": {
  plural: {"kind": kind, "owner": True, "served": True, "mandates": MANDATES} for plural, kind in (("topics", "Topic"), ("queues", "Queue"))}}
ENTRY["kinds"] |= {plural: {"kind": kind, "in": "environment", "owner": False, "served": True, "mandates": MANDATES} for plural, kind in (("readers", "Reader"), ("writers", "Writer"))}
ENTRY["kinds"]["topics"]["identified"] = True


class Api(deletes.Api):
  """The messaging Reef's own routes on the stand-in of the delete's tests; reads is what a list answers when it is no list."""

  def __init__(self, page, may, held=None, stays=False):
    self.items, self.may, self.held, self.stays, self.reads = copy.deepcopy({**ITEMS, **PLACED}), may, held, stays, None
    self.asked, self.sent, self.waiting, self.hold = [], [], [], False
    page.route(f"**{deletes.CAN_I}", self.can_i)
    page.route(re.compile(r"/v1/messaging/(topics|queues)(/[^/?]+)?$"), self.answer)
    page.route(re.compile(r"/v1/messaging/(readers|writers)"), self.by_environment)

  def can_i(self, route):
    """may: yes or no to all, or the one verb the person has."""
    if not isinstance(self.may, str):
      return super().can_i(route)
    self.asked.append(route.request.post_data_json)
    return route.fulfill(status=200, json={"allowed": self.asked[-1]["verb"] == self.may})

  def answer(self, route):
    plural, name = re.search(r"/v1/messaging/(\w+)(?:/([^/?]+))?$", route.request.url).groups()
    if route.request.method == "DELETE":
      self.sent.append(f"{plural}/{name}")
      self.deleted(route, plural, name)
    elif self.reads:
      route.fulfill(status=self.reads[0], json=self.reads[1])
    else:
      route.fulfill(status=200, json={"items": self.items[plural]})

  def by_environment(self, route):
    """The Readers and the Writers, asked by their Environment alone: any other address is one the portal never sends."""
    found = re.search(r"/v1/messaging/(readers|writers)(?:/([a-z0-9-]+))?\?environment=([a-z0-9-]+|\*)$", route.request.url.replace("%2A", "*"))
    assert found, route.request.url
    plural, name, environment = found.groups()
    if route.request.method != "DELETE":
      assert (name, environment) == (None, "*"), route.request.url
      route.fulfill(status=self.reads[0], json=self.reads[1]) if self.reads else route.fulfill(status=200, json={"items": self.items[plural]})
      return
    self.sent.append(f"{plural}/{name}?environment={environment}")
    if self.held:
      route.fulfill(status=self.held[0], json=self.held[1])
      return
    self.items[plural] = [each for each in self.items[plural] if (each["metadata"]["name"], each["status"].get("environment")) != (name, environment)]
    route.fulfill(status=200, json={"result": "deleted"})


def opened_at(opened, size, plural="topics", name="", may=True, scheme="light", reads=None, first=None, **api):
  """first: what a test routes of its own, over the stand-in and before anything is read."""
  page = opened(size, scheme, api={**reefs.api(more=(ENTRY,)), **{f"/v1/messaging/{each}": (200, {"items": items}) for each, items in {**ITEMS, **PLACED}.items()}})
  page.locator('#tabs [data-tab="messaging"]').wait_for(state="attached")
  stand = Api(page, may, **api)
  stand.reads = reads
  if first:
    first(page)
  page.evaluate("(hash) => { location.hash = hash; }", f"#/messaging/{plural}/{name}" if name else f"#/messaging/{plural}")
  page.locator(f"{SCREEN_AT} .nk-split:not([data-loading])").wait_for()
  if name:
    page.locator(f'{SCREEN_AT}[data-can-delete="known"]').wait_for(timeout=8000)
  return page, stand


def title(page):
  """The opened item's name, which the shell has."""
  return page.locator(TITLE)


def metas(page, expect, size, lines):
  """What each row says under its name; a table has a column for each part, so each row holds the parts, without the verb."""
  if size != DESKTOP:
    return expect(page.locator(f"{SCREEN_AT} .nk-pane-row-meta")).to_have_text(lines)
  rows = page.locator(f"{SCREEN_AT} .nk-data-table tbody tr")
  expect(rows).to_have_count(len(lines))
  for row, line in zip(rows.all(), lines, strict=True):
    for part in line.split(" · "):
      expect(row).to_contain_text(re.sub("^(reads|writes) ", "", part))


def listed(size, names):
  """A table opens sorted by the name; the rows keep the order of the Environments."""
  return sorted(names) if size == DESKTOP else names


def read_again(page):
  page.evaluate("(at) => document.querySelector(at).refresh()", "nereus-reef-screen:not([hidden])")


def in_portuguese(page):
  page.evaluate("() => { for (const each of document.querySelectorAll('nereus-reef-screen')) each.lang = 'pt-BR'; }")


def test_the_menu_has_the_topics_and_the_queues_in_the_area_network(lists_page):
  opened, expect = lists_page
  page, _ = opened_at(opened, DESKTOP, "queues", "jobs")
  page.evaluate("() => { location.hash = '#/status'; }")
  expect(page.locator("#status")).to_be_visible()
  # One area at a time (#4374): Status expanded its own (#4851).
  page.locator('#tabs button[data-area="network"]').click()
  expect(page.locator('#tabs button[data-area="network"]')).to_have_attribute("aria-expanded", "true")
  kinds = page.locator("#menu-panel-network .menu-kinds", has=page.get_by_role("heading", name="Messaging", exact=True))
  expect(kinds.locator(".menu-row .label")).to_have_text(["Topics", "Queues", "Readers", "Writers"])
  deletes.shot(page, "menu", DESKTOP)
  kinds.locator(".menu-row").first.click()
  expect(page).to_have_url(re.compile("#/messaging/topics"))
  expect(deletes.rows(page)).to_have_text(SHOWN["topics"])


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("plural, meta", [
  ("topics", ["project/core · Shared", "project/shop · Shared", "project/shop · Owner only", "project/billing · Shared", "project/core · Shared"]),
  ("queues", ["project/audit · Owner only", "project/billing · Owner only", "project/shop · Owner only", "project/shop · Shared", "project/shop · Shared"]),
])
def test_each_kind_is_listed_with_its_states_and_whose_it_is(lists_page, size, plural, meta):
  opened, expect = lists_page
  page, _ = opened_at(opened, size, plural)
  screen = page.locator(SCREEN_AT)
  expect(deletes.rows(page)).to_have_text(SHOWN[plural])
  chips = screen.locator(CHIPS)
  expect(chips).to_have_text(STATES[plural])
  metas(page, expect, size, meta)
  # What is on its way never has a failure's tone.
  colours = dict(zip(STATES[plural], [chip.evaluate("(node) => getComputedStyle(node).color") for chip in chips.all()], strict=True))
  assert len(set(colours.values())) == 3, colours
  deletes.shot(page, plural, size)


@pytest.mark.parametrize("size", SIZES)
def test_a_topic_says_its_name_its_owner_what_it_keeps_and_what_holds_its_key(lists_page, size):
  opened, expect = lists_page
  page, _ = opened_at(opened, size, "topics", ORDERS)
  screen = page.locator(SCREEN_AT)
  expect(title(page)).to_have_text("orders")
  if size != DESKTOP:
    expect(screen.locator(".nk-facts dt")).to_have_text(["Owner", "Access", "Keeps messages for"])
    expect(screen.locator(".nk-facts dd")).to_have_text(["project/shop", "Owner only", "30d"])
  rooms.about(page, expect, size, ["Name", "Id", "Access", "Keeps messages for", "Keeps at most", "When deleted", "Secret", "Owner", "Mandate", "Created"])
  expect(screen.locator(".nk-about dd")).to_have_text([
    *(["Ready"] if size == DESKTOP else []), "orders", ORDERS, "Owner only", "30d", "16M", "Any message it holds is kept", f"{ORDERS}-topic", "project/shop", "nats", re.compile("Nov 24, 2026")])
  expect(screen.locator(".nk-subjects-side .nk-row")).to_have_text(["natsThe Nereid that looks after it"])
  expect(screen.locator(NOTICE)).to_be_hidden()
  # Neither where it sits, nor its user.
  expect(screen).not_to_contain_text(re.compile(rf"namespace|{SYSTEM}|project-shop", re.IGNORECASE), use_inner_text=True)
  deletes.shot(page, "topic", size)
  screen.locator(".nk-subjects-side .nk-row").last.scroll_into_view_if_needed()
  deletes.shot(page, "topic-end", size)


def test_a_topic_says_only_the_limits_it_was_given_and_one_made_before_ids_shows_the_name_it_has(lists_page):
  """With no spec.maxAge a Topic keeps its messages with no limit of time or keeps none, by its Mandate: the screen says neither."""
  opened, expect = lists_page
  page, _ = opened_at(opened, DESKTOP, "topics", OLD)
  screen = page.locator(SCREEN_AT)
  expect(title(page)).to_have_text(OLD)
  rooms.about(page, expect, DESKTOP, ["Name", "Id", "Access", "When deleted", "Secret", "Owner", "Mandate", "Created"])


# An opened Queue says its limits in a sentence (#4755): its tabs are held by test_item_tabs_queue_browser.py.
def test_a_queue_that_drops_and_is_kept_in_memory_says_so(lists_page):
  opened, expect = lists_page
  page, stand = opened_at(opened, DESKTOP, "queues", "jobs")
  sentence = page.locator(f"{SCREEN_AT} .nk-itab-lead")
  stand.items["queues"][2]["spec"].update(discard="old", storage="memory", maxAge="1d", maxBytes="4M")
  read_again(page)
  expect(sentence).to_have_text("Keeps messages for 1 day, up to 4 MB in memory. When it is full, it drops its oldest message.")
  in_portuguese(page)
  expect(sentence).to_have_text("Guarda mensagens por 1 dia, até 4 MB em memória. Quando enche, descarta a mensagem mais antiga.")


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("plural, name, words", [
  ("topics", SCRATCH, NO_STREAM),
  ("queues", "thumbnails", NO_ROOM),
])
def test_one_that_is_not_ready_says_why(lists_page, size, plural, name, words):
  opened, expect = lists_page
  page, _ = opened_at(opened, size, plural, name)
  screen = page.locator(SCREEN_AT)
  if plural == "queues":
    expect(screen.locator(".nk-itab-notice").first).to_contain_text(words)
    expect(screen.locator(".nk-itab-pairs div", has=page.locator("dt", has_text=re.compile("^Secret$"))).locator("dd")).to_have_text("None yet")
    return
  notice = screen.locator(NOTICE)
  expect(notice).to_be_visible()
  expect(notice).to_have_text(words)
  expect(notice).to_have_attribute("data-tone", "error")
  expect(screen.locator(":is(.nk-item-head, .nk-about) .nk-state-chip:visible")).to_have_text(STATES[plural][NAMES[plural].index(name)])
  # Nothing holds a key that was not made.
  expect(screen.locator(".nk-about div", has=page.locator("dt", has_text=re.compile("^Secret$"))).locator("dd")).to_have_text("None yet")
  deletes.shot(page, f"{plural}-{name}", size)


@pytest.mark.parametrize("plural, name", [("topics", NEW), ("queues", "mail")])
def test_one_nobody_looked_at_yet_is_pending_with_nothing_to_explain(lists_page, plural, name):
  opened, expect = lists_page
  page, _ = opened_at(opened, PHONE, plural, name)
  expect(page.locator(f"{SCREEN_AT} .nk-pane-item .nk-state-chip")).to_have_text("Pending")
  expect(page.locator(f"{SCREEN_AT} .nk-item-head .nk-notice")).to_be_hidden()
  expect(page.locator(f"{SCREEN_AT} .nk-pane-item dd", has_text="None yet")).to_have_count(1)


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("plural, name, owner, messages", [
  # Whose a Topic is, since another owner may have one of that NAME.
  ("topics", EVENTS, CORE, "It belongs to project/core: code that uses it may stop. Any message it holds is kept."),
  ("topics", SCRATCH, BILLING, "It belongs to project/billing: code that uses it may stop. Any message it holds is deleted."),
  ("queues", "jobs", SHOP, "Code that uses it may stop. The messages it holds are kept."), ("queues", "exports", BILLING, "Code that uses it may stop. The messages it holds are deleted."),
])
def test_delete_says_whether_the_messages_stay(lists_page, size, plural, name, owner, messages):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, plural, name)
  # Asked at its owner, as the API asks it.
  assert stand.asked[-1] == {"verb": "delete", "reef": "messaging", "kinds": plural, "owner": owner}
  deletes.press(page)
  box = deletes.dialog_in(page, expect)
  expect(box.locator("h2")).to_have_text(f"Delete {CALLED[name]}?")
  expect(box.locator(".project-delete-text")).to_have_text(messages)
  deletes.fits(page, expect, box)
  deletes.shot(page, f"delete-{plural}-{name}", size)
  deletes.confirm(page, CALLED[name])
  expect(box).to_have_count(0)
  expect(page.locator(".nk-outcome-said")).to_have_text(f"{CALLED[name]} deleted")
  expect(deletes.rows(page)).to_have_text([each for each in SHOWN[plural] if each != CALLED[name]])
  assert stand.sent == [f"{plural}/{name}"]


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("plural, name, users, shown", [
  ("topics", ORDERS, ["messaging/reader/apps/audit-feed", "messaging/reader/billing/billing-sync"], ["reader/audit-feedMessaging", "reader/billing-syncMessaging"]),
  ("queues", "jobs", ["messaging/writer/apps/orders"], ["writer/ordersMessaging"]),
])
def test_one_that_is_still_used_is_not_deleted_and_names_what_uses_it(lists_page, size, plural, name, users, shown):
  """The owner's decision on #3739, by the API's refusal (#4061)."""
  opened, expect = lists_page
  page, stand = opened_at(opened, size, plural, name, held=deletes.in_use(*users, hidden=1))
  deletes.press(page)
  deletes.confirm(page, CALLED[name])
  box = deletes.dialog_in(page, expect, "held")
  expect(box.locator("h2")).to_have_text(f"{CALLED[name]} cannot be deleted yet")
  expect(box.locator(".project-delete-text")).to_have_text("These still use it: change or delete them first. 1 more is hidden from you.")
  expect(box.locator("li")).to_have_text(shown)
  expect(box).not_to_contain_text("apps")
  deletes.fits(page, expect, box)
  deletes.shot(page, f"used-{plural}", size)
  box.locator('[data-act="cancel"]').click()
  expect(title(page)).to_have_text(CALLED[name])
  assert len(stand.items[plural]) == len(NAMES[plural])


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("held, words", [
  ((409, {"error": {"code": "AuditHeld", "message": HELD}}), "The audit of this instance rests on it, so it stays."),
  ((403, reefs.FORBIDDEN), "You may not delete audit: ask an administrator."),
  # The Writers could not be read, so the API does not know what uses it.
  ((503, {"error": {"code": "Unavailable", "message": "raw words"}}), "The API failed before it confirmed."),
  ("abort", "The connection dropped before the API answered."),
])
def test_a_delete_that_is_refused_says_why_and_the_queue_stays(lists_page, size, held, words):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, "queues", "audit", held=held)
  deletes.press(page)
  deletes.confirm(page, "audit")
  box = page.locator(deletes.DIALOG)
  panel = deletes.refusal(page, expect, "audit", held, words)
  deletes.shot(page, f"refused-{held if isinstance(held, str) else held[0]}", size)
  deletes.go_back(expect, panel)
  box.locator('[data-act="cancel"]').click()
  expect(title(page)).to_have_text("audit")
  assert len(stand.items["queues"]) == len(QUEUES)


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("may", [False, "apply"])
@pytest.mark.parametrize("plural, name", [("topics", ORDERS), ("queues", "jobs")])
def test_who_may_not_delete_reads_it_all_and_sees_no_action(lists_page, size, may, plural, name):
  """Nor Create or Edit: ENTRY joins no form, as an API older than the forms (test_reef_messaging_topics_form_browser.py has them)."""
  opened, expect = lists_page
  page, stand = opened_at(opened, size, plural, name, may=may)
  screen = page.locator(SCREEN_AT)
  expect(screen.locator(".nk-facts dd" if plural == "topics" else ".nk-itab-pairs dd", has_text="project/")).to_have_text("project/shop")
  expect(screen.locator('[data-act="delete"]')).to_have_count(0)
  for action in ("Create", "Edit"):
    expect(screen.get_by_role("button", name=action)).to_have_count(0)
  expect(page.locator(".nk-fab:visible")).to_have_count(0)
  assert stand.asked and stand.sent == []


def test_who_may_delete_and_no_more_sees_delete(lists_page):
  opened, expect = lists_page
  page, _ = opened_at(opened, DESKTOP, "queues", "jobs", may="delete")
  assert deletes.acts(page) == ["Show YAML", "Delete"]


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("plural, title, empty", [
  ("topics", "Topics", "A topic carries each message to everyone listening."), ("queues", "Queues", "A queue holds each message until one worker takes it."),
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
@pytest.mark.parametrize("plural, name, facts, labels, values, meta, messages, empty", [
  ("topics", ORDERS, ["Dono", "Acesso", "Guarda mensagens por"],
   ["Nome", "Id", "Acesso", "Guarda mensagens por", "Guarda no máximo", "Ao apagar", "Secret", "Dono", "Mandate", "Criação"],
   ["project/shop", "Só do dono", "30d"], "project/shop · Só do dono", "É de project/shop: o código que o usa pode parar. Se guarda mensagens, elas ficam.", "Um tópico leva cada mensagem a todos que escutam."),
  ("queues", "audit", [], ["Acesso", "Quando cheia", "Guarda mensagens por", "Guarda no máximo", "Guardada em", "Ao apagar", "Engine", "Secret", "Dono", "Mandate", "Quem cuida", "Criação"], [], "project/audit · Só do dono", "O código que usa este item pode parar. As mensagens guardadas ficam.", "Uma fila guarda cada mensagem até um worker pegar."),
])
def test_the_screen_in_portuguese(lists_page, size, plural, name, facts, labels, values, meta, messages, empty):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, plural, name)
  in_portuguese(page)
  screen = page.locator(SCREEN_AT)
  expect(screen.locator(".nk-facts dt")).to_have_text(facts)
  expect(screen.locator(".nk-facts dd")).to_have_text(values)
  about = screen.locator(".nk-about" if plural == "topics" else ".nk-itab-pairs")
  expect(about.locator("dt")).to_have_text(labels)
  expect(screen.locator(".nk-pane-row-meta").nth(NAMES[plural].index(name))).to_have_text(meta)
  if plural == "queues":
    expect(screen.locator("[data-panel=overview]")).to_contain_text("Só o dono dela pode usar")
    expect(screen.locator(".nk-pane-row .nk-state-chip")).to_have_text(["Pronto", "Pronto", "Pronto", "Pendente", "Falhou"])
  deletes.shot(page, f"{plural}-pt", size)
  deletes.press(page)
  box = deletes.dialog_in(page, expect)
  expect(box.locator(".project-delete-text")).to_have_text(messages)
  deletes.fits(page, expect, box)
  deletes.shot(page, f"delete-{plural}-pt", size)
  box.locator('[data-act="cancel"]').click()
  stand.items[plural][NAMES[plural].index(name)]["spec"].update(deletionPolicy="delete", access="shared")
  stand.items[plural][NAMES[plural].index(name)]["status"]["binding"] = None
  read_again(page)
  value = lambda label: about.locator("div", has=page.locator("dt", has_text=re.compile(f"^{label}$"))).locator("dd")
  expect(value("Ao apagar")).to_have_text("Se guarda mensagens, elas são apagadas" if plural == "topics" else "As mensagens guardadas são apagadas")
  if plural == "topics":
    expect(value("Acesso")).to_have_text("Compartilhado")
  else:
    expect(screen.locator("[data-panel=overview]")).to_contain_text("Quem alcança o engine dela pode usar")
  expect(value("Secret")).to_have_text("Nenhum ainda")
  stand.reads = (200, {"items": []})
  read_again(page)
  expect(screen.locator(".nk-pane-rows")).to_contain_text(empty)


def test_the_tabs_in_portuguese(lists_page):
  opened, expect = lists_page
  page, _ = opened_at(opened, DESKTOP, "queues")
  expect(page.locator("#reef-tabs [data-own]")).to_have_text(["Topics5", "Queues5", "Readers3", "Writers3"])
  in_portuguese(page)
  expect(page.locator("#reef-tabs [data-own]")).to_have_text(["Tópicos5", "Filas5", "Leitores3", "Escritores3"])


# ---- The Readers and the Writers, each by its Environment.

PLACED_NAMES = {"readers": ["dev/audit-feed", "staging/audit-feed", "billing-sync"], "writers": ["api-audit", "dev/checkout", "staging/checkout"]}


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("plural, states, meta, here", [
  # By the Topic's NAME, never the id it is kept by.
  ("readers", ["Ready", "Failed", "Ready"], ["dev · reads orders", "staging · reads orders", f"{NO_ENVIRONMENT} · reads events"], "dev/audit-feed"),
  ("writers", ["Ready", "Ready", "Ready"], [f"{NO_ENVIRONMENT} · writes audit · All of it", "dev · writes jobs · orders", "staging · writes jobs · All of it"], "dev/checkout"),
])
def test_the_readers_and_the_writers_are_listed_by_their_environment_and_filtered_by_it(lists_page, size, plural, states, meta, here):
  opened, expect = lists_page
  page, _ = opened_at(opened, size, plural)
  screen = page.locator(SCREEN_AT)
  names = listed(size, PLACED_NAMES[plural])
  places = [PLACED_NAMES[plural].index(name) for name in names]
  expect(deletes.rows(page)).to_have_text(names)
  expect(screen.locator(CHIPS)).to_have_text([states[at] for at in places])
  metas(page, expect, size, [meta[at] for at in places])
  nowhere = next(name for name in names if "/" not in name)
  deletes.shot(page, plural, size)
  if size == DESKTOP:
    # A table is narrowed by its Environment column, those in none by the words the column says.
    table = screen.locator(".nk-data-table")
    for said, kept in (("dev", [here]), (NO_ENVIRONMENT, [nowhere]), ("", names)):
      column_filter.typed(table, "Environment", said)
      expect(deletes.rows(page)).to_have_text(kept)
      column_filter.kept(table, expect, "Environment", said)
  else:
    chips = screen.locator('.nk-chip[data-id^="environment-"]:visible')
    expect(chips).to_have_text(["All", "dev", "staging", NO_ENVIRONMENT])
    for said, kept in (("dev", [here]), (NO_ENVIRONMENT, [nowhere]), ("All", names)):
      chips.get_by_text(said, exact=True).click()
      expect(deletes.rows(page)).to_have_text(kept)
  # The CLI creates one.
  expect(page.locator(".nk-fab:visible")).to_have_count(0)
  expect(screen.get_by_role("button", name="Create")).to_have_count(0)


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("plural, name, facts, fields, points, fixed", [
  ("readers", "dev/audit-feed", [("Topic", "orders"), ("Environment", "dev"), ("Secret", "audit-feed-reader")],
   [("Name", "dev/audit-feed"), ("Environment", "dev"), ("Topic", "orders"), ("Secret", "audit-feed-reader"), ("Mandate", "nats"), ("Created", re.compile("Dec 20, 2026"))],
   ("topic/orders", "The topic it reads", f"#/messaging/topics/{ORDERS}"), "A reader is created from its topic, and never changes."),
  ("writers", "staging/checkout", [("Queue", "jobs"), ("Its subject", "All of it"), ("Environment", "staging")],
   [("Name", "staging/checkout"), ("Environment", "staging"), ("Queue", "jobs"), ("Its subject", "All of it"), ("Secret", "checkout-writer"), ("Mandate", "nats"), ("Created", re.compile("Dec 21, 2026"))],
   ("queue/jobs", "The queue it publishes on", "#/messaging/queues/jobs"), "A writer is created from its queue, and never changes."),
])
def test_one_opens_with_what_it_uses_and_the_name_of_its_secret(lists_page, size, plural, name, facts, fields, points, fixed):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, plural, name)
  screen = page.locator(SCREEN_AT)
  wide = size == DESKTOP
  for at, pairs in ((".nk-about", [*([("State", "Ready")] if wide else []), *fields]), *([] if wide else [(".nk-facts", facts)])):
    expect(screen.locator(f"{at} dt")).to_have_text([label for label, _ in pairs])
    expect(screen.locator(f"{at} dd")).to_have_text([value for _, value in pairs])
  title, line, address = points
  row = screen.locator("a.nk-row", has_text=line)
  expect(row).to_contain_text(title)
  expect(row).to_have_attribute("href", address)
  expect(screen.locator(".nk-row", has_text="Where it runs")).to_have_count(1)
  expect(screen.locator(".nk-card-foot")).to_have_text(fixed)
  expect(screen.locator('[data-act="edit"]')).to_have_count(0)
  expect(screen).not_to_contain_text(re.compile(rf"namespace|{SYSTEM}|project-shop", re.IGNORECASE), use_inner_text=True)
  # Asked at the owner of its Topic or its Queue, as the API asks it.
  assert {"verb": "delete", "reef": "messaging", "kinds": plural, "owner": SHOP} in stand.asked
  deletes.shot(page, f"{plural}-item", size)
  row.scroll_into_view_if_needed()
  deletes.shot(page, f"{plural}-item-end", size)


@pytest.mark.parametrize("size", [PHONE, DESKTOP])
def test_a_topic_says_who_uses_it(lists_page, size):
  """A Queue's writers are in its tab: test_item_tabs_queue_browser.py."""
  opened, expect = lists_page
  page, _ = opened_at(opened, size, "topics", ORDERS)
  rows = page.locator(f"{SCREEN_AT} .nk-subjects-lead a.nk-row")
  expect(rows).to_have_text(["reader/dev/audit-feedReads it", "reader/staging/audit-feedReads it"])
  expect(page.locator(TITLE)).to_have_text("orders")
  rows.first.scroll_into_view_if_needed()
  deletes.shot(page, "topics-used-by", size)
  rows.first.click()
  expect(page).to_have_url(re.compile("#/messaging/readers/dev/audit-feed$"))


@pytest.mark.parametrize("size", [PHONE, SHORT])
def test_a_reader_that_gets_no_secret_says_why(lists_page, size):
  opened, expect = lists_page
  page, _ = opened_at(opened, size, "readers", "staging/audit-feed")
  screen = page.locator(SCREEN_AT)
  expect(screen.locator(".nk-item-head .nk-notice")).to_have_text(NOT_SERVED)
  expect(screen.locator(".nk-facts dd")).to_have_text(["orders", "staging", "None yet"])
  deletes.shot(page, "readers-failed", size)


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("plural, name, words", [
  ("readers", "dev/audit-feed", "Code that reads through it stops. The topic orders keeps its messages."),
  ("writers", "dev/checkout", "Code that publishes through it stops. The queue jobs keeps its messages."),
])
def test_delete_asks_for_the_environment_and_the_name_and_touches_no_other(lists_page, size, plural, name, words):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, plural, name)
  deletes.press(page)
  box = deletes.dialog_in(page, expect)
  expect(box.locator("h2")).to_have_text(f"Delete {name}?")
  expect(box.locator(".project-delete-text")).to_have_text(words)
  # The CLI has no command that names an Environment, so the dialog shows none.
  expect(box.locator('[data-act="cli"]')).to_have_count(0)
  bare = name.split("/")[1]
  for wrong in (bare, f"staging/{bare}"):
    box.locator("input").fill(wrong)
    expect(box.locator('[data-act="ok"]')).to_be_disabled()
  deletes.fits(page, expect, box)
  deletes.shot(page, f"delete-{plural}", size)
  deletes.confirm(page, name)
  expect(box).to_have_count(0)
  expect(page.locator(".nk-outcome-said")).to_have_text(f"{name} deleted")
  expect(deletes.rows(page)).to_have_text([each for each in listed(size, PLACED_NAMES[plural]) if each != name])
  assert stand.sent == [f"{plural}/{bare}?environment=dev"]


@pytest.mark.parametrize("size", [PHONE, DESKTOP])
@pytest.mark.parametrize("plural, name", [("readers", "dev/audit-feed"), ("writers", "dev/checkout")])
def test_a_delete_that_is_refused_says_why_and_it_stays(lists_page, size, plural, name):
  opened, expect = lists_page
  why = "environment dev is being deleted, and what it holds goes with it: nothing was changed."
  page, stand = opened_at(opened, size, plural, name, held=(409, {"error": {"code": "EnvironmentNotReady", "message": why}}))
  deletes.press(page)
  deletes.confirm(page, name)
  expect(deletes.dialog_in(page, expect)).to_contain_text("nvironment dev is being deleted, and what it holds goes with it")
  deletes.shot(page, f"{plural}-refused", size)
  expect(deletes.rows(page)).to_have_text(listed(size, PLACED_NAMES[plural]))
  assert len(stand.sent) == 1


@pytest.mark.parametrize("size", [PHONE, DESKTOP])
@pytest.mark.parametrize("plural, name", [("readers", "dev/audit-feed"), ("writers", "dev/checkout")])
def test_who_may_not_delete_a_reader_or_a_writer_sees_no_action(lists_page, size, plural, name):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, plural, name, may=False)
  screen = page.locator(SCREEN_AT)
  expect(screen.locator(".nk-item-title")).to_contain_text(name)
  for act in ("delete", "edit"):
    expect(screen.locator(f'[data-act="{act}"]')).to_have_count(0)
  # What to do in the place of an edit is not said to who only reads.
  expect(screen.locator(".nk-card-foot")).to_have_count(0)
  assert stand.asked and stand.sent == []


@pytest.mark.parametrize("size", [PHONE, DESKTOP])
@pytest.mark.parametrize("plural, row, uid, noun", [("readers", 2, "uid-reader--billing-sync", "reader"), ("writers", 0, "uid-writer--api-audit", "writer")])
def test_one_in_no_environment_opens_with_no_action_and_names_the_command(lists_page, size, plural, row, uid, noun):
  """The platform's own Writers are such: none is deleted here."""
  opened, expect = lists_page
  page, stand = opened_at(opened, size, plural)
  screen = page.locator(SCREEN_AT)
  deletes.rows(page).get_by_text(PLACED_NAMES[plural][row], exact=True).click()
  expect(page).to_have_url(re.compile(f"#/messaging/{plural}/{uid}$"))
  expect(screen.locator(f"{'.nk-about' if size == DESKTOP else '.nk-facts'} dd", has_text=NO_ENVIRONMENT)).to_have_count(1)
  expect(screen.locator('[data-act="delete"]')).to_have_count(0)
  expect(screen.locator(".nk-card-foot")).to_have_text(f"The CLI looks after it: nereus messaging {noun} list.")
  deletes.shot(page, f"{plural}-nowhere", size)
  assert stand.sent == []


@pytest.mark.parametrize("size", [PHONE, SHORT, DESKTOP])
@pytest.mark.parametrize("plural, name, meta, facts, values, fixed, words, empty", [
  ("readers", "dev/audit-feed", "dev · lê orders", ["Tópico", "Ambiente", "Secret"], ["orders", "dev", "audit-feed-reader"], "Um leitor é criado a partir do seu tópico, e nunca muda.",
   "O código que lê por ele para. O tópico orders guarda as suas mensagens.", "Um leitor deixa o código de um Ambiente ler um tópico."),
  ("writers", "staging/checkout", "staging · escreve em jobs · Todos", ["Fila", "O subject dele", "Ambiente"], ["jobs", "Todos", "staging"], "Um escritor é criado a partir da sua fila, e nunca muda.",
   "O código que publica por ele para. A fila jobs guarda as suas mensagens.", "Um escritor deixa o código de um Ambiente publicar em uma fila."),
])
def test_the_readers_and_the_writers_in_portuguese(lists_page, size, plural, name, meta, facts, values, fixed, words, empty):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, plural, name)
  in_portuguese(page)
  screen = page.locator(SCREEN_AT)
  if size != DESKTOP:
    expect(screen.locator(".nk-pane-row-meta").nth(PLACED_NAMES[plural].index(name))).to_have_text(meta)
    expect(screen.locator(".nk-facts dt")).to_have_text(facts)
    expect(screen.locator(".nk-facts dd")).to_have_text(values)
  expect(screen.locator(".nk-card-foot")).to_have_text(fixed)
  deletes.shot(page, f"{plural}-pt", size)
  deletes.press(page)
  box = deletes.dialog_in(page, expect)
  expect(box.locator(".project-delete-text")).to_have_text(words)
  deletes.fits(page, expect, box)
  deletes.shot(page, f"delete-{plural}-pt", size)
  box.locator('[data-act="cancel"]').click()
  stand.reads = (200, {"items": []})
  read_again(page)
  expect(screen.locator(".nk-pane-rows")).to_contain_text(empty)


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("size", [PHONE, DESKTOP])
@pytest.mark.parametrize("what, plural, name", [("reef-messaging", "topics", ""), ("reef-messaging-item", "queues", "audit"),
                                                ("reef-messaging-readers", "readers", ""), ("reef-messaging-reader", "readers", "dev/audit-feed"), ("reef-messaging-writer", "writers", "dev/checkout")])
def test_the_screen_matches_its_baseline(lists_page, what, plural, name, size, scheme):
  """The Topics, which on a desktop open the first, and a Queue with its limits."""
  opened, _ = lists_page
  page, _ = opened_at(opened, size, plural, name, scheme=scheme)
  baseline.matches(page, lists.name_of(what, size, scheme))
