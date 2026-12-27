"""The registry Reef's Registries and Repositories in the real portal (#3728), drawn by static/reef-screen.js from the
declaration this repository ships (reefs/registry/screen.yaml), with the piece it names, Purge (static/purge.js), on a stand-in
API: each kind's list with its states, an opened item with what it points at and what uses it, the card of what a purge
deletes, Purge and Delete with what the API answers, a person who may do neither, and a read that fails. What the module does
for any Reef is held by test_reef_screen_browser.py and test_reef_screen_delete_browser.py. At 390 x 844, 412 x 640 and
1440 x 900. NEREUS_UPDATE_BASELINES=1 writes the baselines again (docs/agent/decks.md); NEREUS_SHOTS=<folder> keeps a picture
of each step. Skips when there is no browser."""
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


builds = load("reef_build_screen_browser", HERE / "test_reef_build_screen_browser.py")
deletes, reefs = builds.deletes, builds.reefs
baseline, lists, lists_page = reefs.baseline, reefs.lists, reefs.lists_page
PHONE, SHORT, DESKTOP, SIZES = deletes.PHONE, deletes.SHORT, deletes.DESKTOP, deletes.SIZES
SCREEN = yaml.safe_load((REPO / "reefs" / "registry" / "screen.yaml").read_text().replace("API_GROUP", "core.example.com"))["spec"]["screen"]
SCREEN_AT, SHOP, BILLING = builds.SCREEN_AT, builds.SHOP, builds.BILLING
NEWEST, BEFORE, OLD, SHOWN = (f"sha256:{part * 10}e07b" for part in ("4f1c9a", "7be310", "c02d44", "19aa7e"))
MAIN = "main.registry.example.com"
PURGE = {
  "checkedAt": "2026-12-22T13:20:00Z", "unusedAfter": "168h", "deletedAt": "2026-12-19T08:40:00Z",
  "waiting": [{"image": f"hello@{OLD}", "created": "2026-12-19T09:14:00Z", "due": "2026-12-26T09:14:00Z"}],
  "kept": [{"image": f"hello@{BEFORE}", "reason": "Delivery hello-dev, previous"}, {"image": f"hello@{NEWEST}", "reason": "Delivery hello-dev; the newest of its Repository"}],
  "deleted": [{"image": f"hello@{SHOWN}", "created": "2026-12-10T08:00:00Z", "tags": ["hello-9012345"]}],
}
NOTE = "Images no delivery runs go once older than 168h."
ASKED = "A purge was asked for and is not done yet."


def made(kind, name, spec, status, reason, created, message=""):
  """An object as the zot Nereid writes it: no phase, the Ready condition alone."""
  ready = {"type": "Ready", "status": "True" if reason == "Serving" else "False", "reason": reason, "message": message, "lastTransitionTime": created}
  return {"apiVersion": "registry.getnereus.dev/v1alpha1", "kind": kind, "metadata": {"name": name, "uid": f"uid-{name}", "creationTimestamp": created, "generation": 1},
          "spec": spec, "status": {"nereid": "zot", "observedGeneration": 1, **status, "conditions": [ready]}}


REGISTRIES = [
  made("Registry", "main", {"mandate": "zot", "owner": SHOP, "purge": {"unusedAfter": "168h"}}, {"pullAddress": MAIN, "namespace": "registry-main", "purge": PURGE}, "Serving", "2026-11-20T10:00:00Z",
       f"zot is serving: nodes pull from {MAIN} with the credential in main/pull."),
  made("Registry", "sandbox", {"mandate": "zot", "owner": SHOP}, {"pullAddress": "sandbox.registry.example.com", "namespace": "registry-sandbox"}, "Serving", "2026-12-10T10:00:00Z"),
  made("Registry", "team-b", {"mandate": "zot", "owner": BILLING, "purge": {"unusedAfter": "24h"}}, {"namespace": "registry-team-b"}, "Installing", "2026-12-22T10:00:00Z",
       "Waiting for release/releases/registry-team-b to be Ready: see 'nereus release get registry-team-b'."),
]
REPOSITORIES = [
  made("Repository", "hello", {"registry": "main", "owner": SHOP}, {"pullAddress": MAIN, "image": f"{MAIN}/hello", "inUse": [{"digest": NEWEST, "delivery": "hello-dev", "as": "current"}]}, "Serving", "2026-11-21T10:00:00Z"),
  made("Repository", "lost", {"registry": "gone", "owner": SHOP}, {}, "NoRegistry", "2026-12-21T10:00:00Z", "The Registry gone does not exist: run 'nereus registry create gone'."),
  made("Repository", "new", {"registry": "main", "owner": SHOP}, {}, "WaitingForApproval", "2026-12-22T11:00:00Z", "Registry/main waits for approval."),
  made("Repository", "reports", {"registry": "team-b", "owner": BILLING}, {}, "Installing", "2026-12-22T10:00:00Z", "Waiting for registry/registries/team-b to be Ready: see 'nereus registry get team-b'."),
]
ENTRY = {"name": "registry", "icon": "inventory-2", "screen": SCREEN, "kinds": {
  plural: {"kind": kind, "owner": True, "served": True, "mandates": [{"name": "zot", "nereid": "zot", "default": True}]} for plural, kind in (("registries", "Registry"), ("repositories", "Repository"))}}
APPS = [f"app-{each:02}" for each in range(12)]
# As the API's own test has them (api/test_registry_in_use.py).
HELD = (409, {"error": {"code": "InUse", "message": "registry/registries/main is used by 14 objects, 2 of them you may not see", "usedBy": [f"registry/repository/{each}" for each in APPS],
                        "usedByHidden": 2, "fix": "Delete the ones you may: nereus registry repository delete <repository>", "changed": "Nothing was changed."}})
RUN = (409, {"error": {"code": "InUse", "message": "registry/repositories/hello is used by 1 object", "usedBy": ["delivery/delivery/hello-dev"], "fix": "Delete it first: nereus delivery delete <delivery>",
                       "changed": "Nothing was changed."}})
NOTHING = (409, {"error": {"code": "NothingToPurge", "message": "registry/registries/main purges nothing: it has no spec.purge.unusedAfter. To set it, run:\n  # write it as a file"}})


class Api(deletes.Api):
  """The registry Reef's own routes on the stand-in of the delete's tests. purged holds the purges asked for; refuses is what
  the next ones answer when it is no yes. An ask writes spec.purge.requestedAt, as the API does; done() is the Nereid's check."""

  def __init__(self, page, may, held=None):
    self.items, self.may, self.held, self.stays, self.reads = copy.deepcopy({"registries": REGISTRIES, "repositories": REPOSITORIES}), may, held, False, None
    self.asked, self.sent, self.waiting, self.hold, self.purged, self.refuses = [], [], [], False, [], None
    page.route(f"**{deletes.CAN_I}", self.can_i)
    page.route(re.compile(r"/v1/registry/(registries|repositories)(/[^/?]+)?$"), self.answer)
    page.route(re.compile(r"/v1/registry/registries/[^/?]+/purge$"), self.purge)

  def can_i(self, route):
    """may: yes or no to all, or the verbs it allows."""
    self.asked.append(route.request.post_data_json)
    allowed = self.asked[-1]["verb"] in self.may if isinstance(self.may, tuple) else self.may
    route.fulfill(status=200, json={"allowed": allowed})

  def answer(self, route):
    plural, name = re.search(r"/v1/registry/(\w+)(?:/([^/?]+))?$", route.request.url).groups()
    if route.request.method == "DELETE":
      self.sent.append(f"{plural}/{name}")
      self.deleted(route, plural, name)
    elif self.reads:
      route.fulfill(status=self.reads[0], json=self.reads[1])
    else:
      route.fulfill(status=200, json={"items": self.items[plural]})

  def purge(self, route):
    name = route.request.url.split("/")[-2]
    self.purged.append((route.request.method, name))
    if isinstance(self.refuses, tuple):
      route.fulfill(status=self.refuses[0], json=self.refuses[1])
      return
    found, at = self.named("registries", name), f"2026-12-22T14:00:0{len(self.purged)}Z"
    found["spec"]["purge"]["requestedAt"] = at
    found["metadata"]["generation"] += 1
    if self.refuses == "lost":
      route.abort()
    else:
      route.fulfill(status=200, json={"result": "requested", "unusedAfter": "168h", "requestedAt": at})

  def done(self, name="main"):
    found = self.named("registries", name)
    found["status"]["observedGeneration"] = found["metadata"]["generation"]
    found["status"]["purge"] = {**PURGE, "checkedAt": "2026-12-22T14:00:09Z", "requestedAt": found["spec"]["purge"]["requestedAt"], "deletedAt": "2026-12-22T14:00:09Z", "waiting": [],
                                "deleted": [{"image": f"hello@{OLD}", "tags": ["hello-0718293"]}]}


def opened_at(opened, size, start, may=True, held=None, wait=True, scheme="light", reads=None, more=(ENTRY,)):
  page = opened(size, scheme, api={**reefs.api(more=more), "/v1/registry/registries": (200, {"items": REGISTRIES}), "/v1/registry/repositories": (200, {"items": REPOSITORIES}),
                                   "/v1/build/builds": (200, {"items": builds.BUILDS}), "/v1/build/triggers": (200, {"items": builds.TRIGGERS})})
  page.locator('#tabs [data-tab="registry"]').wait_for(state="attached")
  stand = Api(page, may, held)
  stand.reads = reads
  page.evaluate("(hash) => { location.hash = hash; }", start)
  page.locator(f"{SCREEN_AT} .nk-split:not([data-loading])").wait_for()
  if wait:
    page.locator(f'{SCREEN_AT}[data-can-delete="known"]').wait_for()
  return page, stand


def test_the_menu_has_both_kinds_in_the_area_ship(lists_page):
  opened, expect = lists_page
  page, _ = opened_at(opened, DESKTOP, "#/registry/registries/main")
  # The Reef's own area is expanded already (#4374).
  expect(page.locator('#tabs button[data-area="ship"]')).to_have_attribute("aria-expanded", "true")
  panel = page.locator("#menu-panel-ship")
  kinds = panel.locator(".menu-kinds", has=page.get_by_role("heading", name="Registry", exact=True))
  expect(kinds.locator(".menu-row .label")).to_have_text(["Registries", "Repositories"])
  deletes.shot(page, "menu", DESKTOP)
  kinds.locator(".menu-row", has_text="Repositories").click()
  expect(page).to_have_url(re.compile("#/registry/repositories"))


def refresh(page):
  page.evaluate("() => document.querySelector('nereus-reef-screen:not([hidden])').refresh()")


def press_purge(page):
  """Presses the item's Purge, from the bar or, when it left the bar, from its More."""
  bar = page.locator(f"{SCREEN_AT} .nk-item-bar")
  button = bar.locator('[data-act="purge"]')
  button.wait_for(state="attached")
  if button.get_attribute("data-away") is None:
    button.click()
  else:
    bar.locator(".nk-item-more").click()
    page.locator('.nk-menu [role="menuitem"]', has_text=re.compile("^Purge$|^Fazer purge$")).click()


def card(page):
  return page.locator(f"{SCREEN_AT} .nk-card", has=page.locator(".nk-card-title", has_text=re.compile("^What a purge deletes$|^O que um purge apaga$")))


@pytest.mark.parametrize("size", SIZES)
def test_the_registries_are_listed_with_their_states_and_their_address(lists_page, size):
  opened, expect = lists_page
  page, _ = opened_at(opened, size, "#/registry", wait=False)
  screen = page.locator(SCREEN_AT)
  expect(page.locator("#reef-tabs [data-own]")).to_have_text(["Registries3", "Repositories4"])
  expect(screen.locator(".nk-pane-row-name")).to_have_text(["main", "sandbox", "team-b"])
  expect(screen.locator(".nk-pane-row .nk-state-chip")).to_have_text(["Ready", "Ready", "Pending"])
  expect(screen.locator(".nk-pane-row-meta")).to_have_text([MAIN, "sandbox.registry.example.com", "No address yet"])
  deletes.shot(page, "registries", size)


@pytest.mark.parametrize("size", SIZES)
def test_the_repositories_are_listed_with_their_states_and_their_image(lists_page, size):
  opened, expect = lists_page
  page, _ = opened_at(opened, size, "#/registry/repositories", wait=False)
  screen = page.locator(SCREEN_AT)
  expect(screen.locator(".nk-pane-row-name")).to_have_text(["hello", "lost", "new", "reports"])
  expect(screen.locator(".nk-pane-row .nk-state-chip")).to_have_text(["Ready", "Failed", "Pending", "Pending"])
  expect(screen.locator(".nk-pane-row-meta")).to_have_text([f"{MAIN}/hello", *["No address yet"] * 3])
  deletes.shot(page, "repositories", size)


@pytest.mark.parametrize("size", SIZES)
def test_a_registry_says_what_it_holds_and_what_a_purge_deletes(lists_page, size):
  opened, expect = lists_page
  page, _ = opened_at(opened, size, "#/registry/registries/main")
  screen = page.locator(SCREEN_AT)
  expect(screen.locator(".nk-item-title")).to_contain_text("main")
  expect(screen.locator(".nk-facts dt")).to_have_text(["Address", "Unused images go after", "Mandate"])
  expect(screen.locator(".nk-facts dd")).to_have_text([MAIN, "168h", "zot"])
  expect(screen.locator(".nk-about dt")).to_have_text(["Name", "Address", "Unused images go after", "Owner", "Mandate", "Created"])
  expect(screen.locator("a.nk-row", has_text="Keeps its images here").locator(".nk-row-title")).to_have_text(["repository/hello", "repository/new"])
  box = card(page)
  expect(box.locator(".nk-card-foot")).to_have_text([NOTE, re.compile(r"^Last checked on Dec 22, 2026, .+\.$")])
  expect(box.locator(".nk-card-part")).to_have_text(["Waiting · 1", "Kept · 2", "Deleted last · 1"])
  expect(box.locator(".nk-row-title")).to_have_text(["hello@sha256:c02d44…e07b", "hello@sha256:7be310…e07b", "hello@sha256:4f1c9a…e07b", "hello:hello-9012345"])
  expect(box.locator(".nk-row-line")).to_have_text([re.compile("^Goes on Dec 26, 2026"), "hello-dev ran it just before", "hello-dev runs it · The newest of its repository", re.compile("^Deleted on Dec 19, 2026")])
  expect(screen).not_to_contain_text("registry-main")
  page.wait_for_function("() => document.documentElement.scrollWidth <= innerWidth")
  deletes.shot(page, "registry", size)
  box.locator(".nk-row").last.scroll_into_view_if_needed()
  expect(box.locator(".nk-row").last).to_be_in_viewport(ratio=1)
  deletes.shot(page, "registry-card", size)
  screen.locator(".nk-about dd").last.scroll_into_view_if_needed()
  deletes.shot(page, "registry-end", size)


def test_one_that_deletes_no_image_or_does_not_serve_yet_has_no_purge(lists_page):
  opened, expect = lists_page
  page, _ = opened_at(opened, DESKTOP, "#/registry/registries/sandbox")
  screen = page.locator(SCREEN_AT)
  expect(screen.locator(".nk-facts dd")).to_have_text(["sandbox.registry.example.com", "Never", "zot"])
  expect(screen.locator('[data-act="delete"]')).to_have_count(1)
  expect(screen.locator('[data-act="purge"]')).to_have_count(0)
  expect(card(page)).to_have_count(0)
  screen.locator('.nk-pane-row[data-id="team-b"]').click()
  expect(screen.locator(".nk-item-head .nk-notice")).to_contain_text("Waiting for release/releases/registry-team-b to be Ready")
  expect(screen.locator(".nk-item-head .nk-notice")).to_have_attribute("data-tone", "neutral")
  expect(card(page).locator(".nk-card-foot")).to_have_text(["Images no delivery runs go once older than 24h.", "Not checked yet."])
  page.locator(f'{SCREEN_AT}[data-can-delete="known"]').wait_for()
  expect(screen.locator('[data-act="delete"]')).to_have_count(1)
  expect(screen.locator('[data-act="purge"]')).to_have_count(0)


@pytest.mark.parametrize("size", SIZES)
def test_a_repository_opens_its_registry_and_a_build_opens_its_repository(lists_page, size):
  opened, expect = lists_page
  page, _ = opened_at(opened, size, "#/registry/repositories/hello", more=(ENTRY, builds.ENTRY))
  screen = page.locator(SCREEN_AT)
  expect(screen.locator(".nk-facts dd")).to_have_text([f"{MAIN}/hello", "main", "project/prj-shop"])
  expect(screen.locator(".nk-subjects-side .nk-row")).to_have_text(["registry/mainHolds its images", "zotThe Nereid that looks after it"])
  expect(screen.locator('[data-act="purge"]')).to_have_count(0)
  deletes.shot(page, "repository", size)
  screen.locator("a.nk-row", has_text="registry/main").click()
  expect(page).to_have_url(re.compile("#/registry/registries/main$"))
  # The Build's row on its Repository, which the build Reef declares and this screen makes a link.
  page.evaluate("() => { location.hash = '#/build/builds/hello-a1b2c3d'; }")
  row = page.locator(f"{SCREEN_AT} a.nk-row", has_text="repository/hello")
  expect(row).to_have_text("repository/helloWhere its image goes")
  deletes.shot(page, "build-repository", size)
  row.click()
  expect(page).to_have_url(re.compile("#/registry/repositories/hello$"))
  expect(page.locator(f"{SCREEN_AT} .nk-item-title")).to_contain_text("hello")


@pytest.mark.parametrize("size", SIZES)
def test_purge_asks_for_the_name_and_the_card_follows_until_it_is_done(lists_page, size):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, "#/registry/registries/main")
  assert {"verb": "delete", "reef": "registry", "kinds": "registries", "owner": SHOP} in stand.asked
  # Pressed twice, one dialog; confirmed twice, one ask.
  press_purge(page)
  page.evaluate("""() => document.querySelector('nereus-reef-screen:not([hidden]) [data-act="purge"]').click()""")
  box = deletes.dialog_in(page, expect)
  expect(box).to_have_count(1)
  expect(box.locator("h2")).to_have_text("Purge main?")
  expect(box.locator(".project-delete-text")).to_have_text("Images no delivery runs, older than 168h, are deleted for good. The newest of each repository stays.")
  expect(box.locator('[data-act="ok"]')).to_have_text("Purge")
  deletes.fits(page, expect, box)
  # The broom, never the bin (NDS item-header).
  page.wait_for_function("""() => {
    const drawn = (at) => document.querySelector(at).querySelector("path").getAttribute("d");
    const [mark, purge, bin] = [".project-delete .nk-dialog-icon", ...["purge", "delete"].map((act) => `nereus-reef-screen:not([hidden]) [data-act="${act}"]`)].map(drawn);
    return mark === purge && mark !== bin;
  }""")
  typed, ok = box.locator('input[name="confirm-name"]'), box.locator('[data-act="ok"]')
  for wrong in ("", "mai", "main "):
    typed.fill(wrong)
    expect(ok).to_be_disabled()
  assert stand.purged == []
  typed.fill("main")
  deletes.shot(page, "purge", size)
  page.evaluate("""() => { const ok = document.querySelector('.project-delete [data-act="ok"]'); ok.click(); ok.click(); }""")
  expect(box).to_have_count(0)
  expect(page.locator(".nk-snack")).to_contain_text("Purge of main requested")
  expect(card(page).locator(".nk-card-foot")).to_have_text([NOTE, ASKED])
  # The button stays, with the focus, or its More's.
  expect(page.locator(f'{SCREEN_AT} [data-act="purge"]')).to_have_count(1)
  page.wait_for_function("() => Boolean(document.activeElement.closest('.nk-item-bar'))")
  # The ask is a new spec: Pending until its Nereid looks, and the button stays by its own rule.
  chip = page.locator(f"{SCREEN_AT} .nk-item-head .nk-state-chip")
  expect(chip).to_have_text("Pending")
  assert stand.purged == [("POST", "main")] and stand.sent == []
  deletes.shot(page, "purge-asked", size)
  # Nobody refreshes: the screen reads again by itself.
  stand.done()
  expect(card(page).locator(".nk-card-part")).to_have_text(["Kept · 2", "Deleted last · 1"], timeout=10000)
  expect(chip).to_have_text("Ready")
  expect(card(page).locator(".nk-row-title").last).to_have_text("hello:hello-0718293")
  expect(card(page).locator(".nk-card-foot").nth(1)).to_have_text(re.compile("^Last checked on"))


@pytest.mark.parametrize("size", SIZES)
def test_a_purge_with_no_answer_says_so_and_the_card_says_whether_it_was_asked(lists_page, size):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, "#/registry/registries/main")
  stand.refuses = "lost"
  press_purge(page)
  deletes.confirm(page, "main")
  box = page.locator(deletes.DIALOG)
  expect(box.locator('[role="alert"]')).to_have_text("The API could not be reached: check the connection and try again.")
  deletes.fits(page, expect, box)
  deletes.shot(page, "purge-lost", size)
  box.locator('[data-act="cancel"]').click()
  expect(box).to_have_count(0)
  expect(card(page).locator(".nk-card-foot")).to_have_text([NOTE, ASKED])
  stand.done()
  expect(card(page).locator(".nk-card-foot").nth(1)).to_have_text(re.compile("^Last checked on"), timeout=10000)
  assert stand.purged == [("POST", "main")]


@pytest.mark.parametrize("refuses, words", [
  ((403, reefs.FORBIDDEN), "You may not purge main: ask an administrator."),
  (NOTHING, "registry/registries/main purges nothing: it has no spec.purge.unusedAfter."),
  ((503, {"error": {"code": "ReefMissing", "message": "raw words"}}), "The API failed: try again."),
])
@pytest.mark.parametrize("size", SIZES)
def test_a_purge_that_is_refused_says_why(lists_page, size, refuses, words):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, "#/registry/registries/main")
  stand.refuses = refuses
  press_purge(page)
  deletes.confirm(page, "main")
  box = page.locator(deletes.DIALOG)
  expect(box.locator('[role="alert"]')).to_have_text(words)
  deletes.fits(page, expect, box)
  deletes.shot(page, f"purge-refused-{refuses[0]}", size)


def test_a_registry_that_changed_meanwhile_is_not_purged(lists_page):
  """The dialog said 168h; the Registry says 1h by now: nothing is asked, and the person agrees again to the new age."""
  opened, expect = lists_page
  page, stand = opened_at(opened, SHORT, "#/registry/registries/main")
  press_purge(page)
  stand.named("registries", "main")["spec"]["purge"]["unusedAfter"] = "1h"
  deletes.confirm(page, "main")
  expect(page.locator(deletes.DIALOG)).to_have_count(0)
  said = page.locator(".nk-snack")
  expect(said).to_contain_text("main was not purged")
  assert stand.purged == []
  said.get_by_role("button", name="Purge again").click()
  expect(page.locator(f"{deletes.DIALOG} .project-delete-text")).to_contain_text("older than 1h")
  deletes.confirm(page, "main")
  expect(page.locator(".nk-snack")).to_contain_text("Purge of main requested")
  assert stand.purged == [("POST", "main")]


@pytest.mark.parametrize("change", ["installing", "off"])
def test_purge_again_is_not_offered_where_the_button_is_not(lists_page, change):
  """What changed meanwhile took the button away: the refusal says so, with no way around the button's own rule."""
  opened, expect = lists_page
  page, stand = opened_at(opened, DESKTOP, "#/registry/registries/main")
  press_purge(page)
  found = stand.named("registries", "main")
  if change == "off":
    del found["spec"]["purge"]
  else:
    found["spec"]["purge"]["unusedAfter"] = "1h"
    found["status"]["conditions"][0].update(status="False", reason="Installing", message="Waiting for its Release.")
  deletes.confirm(page, "main")
  said = page.locator(".nk-snack")
  expect(said).to_contain_text("main was not purged")
  expect(said).to_contain_text("It changed meanwhile.")
  expect(said).to_contain_text("There is nothing to do now.")
  expect(said.get_by_role("button", name="Purge again")).to_have_count(0)
  expect(page.locator(f'{SCREEN_AT} [data-act="purge"]')).to_have_count(0)
  assert stand.purged == []


def test_purge_again_asks_the_button_s_rule_when_it_is_pressed(lists_page):
  """It was offered, and the Registry stopped serving while the message stayed."""
  opened, expect = lists_page
  page, stand = opened_at(opened, DESKTOP, "#/registry/registries/main")
  press_purge(page)
  found = stand.named("registries", "main")
  found["spec"]["purge"]["unusedAfter"] = "1h"
  deletes.confirm(page, "main")
  again = page.locator(".nk-snack").get_by_role("button", name="Purge again")
  expect(again).to_be_visible()
  found["status"]["conditions"][0].update(status="False", reason="Installing", message="Waiting for its Release.")
  refresh(page)
  expect(page.locator(f'{SCREEN_AT} [data-act="purge"]')).to_have_count(0)
  again.click()
  expect(page.locator(".nk-snack")).to_have_count(0)
  expect(page.locator(deletes.DIALOG)).to_have_count(0)
  assert stand.purged == []


@pytest.mark.parametrize("verbs, drawn", [(("delete",), 1), (("get", "list", "create", "apply"), 0)])
def test_purge_is_for_who_may_delete_and_for_nobody_else(lists_page, verbs, drawn):
  opened, expect = lists_page
  page, _ = opened_at(opened, DESKTOP, "#/registry/registries/main", may=verbs)
  expect(page.locator(f'{SCREEN_AT} [data-act="purge"]')).to_have_count(drawn)
  expect(page.locator(f'{SCREEN_AT} [data-act="delete"]')).to_have_count(drawn)


def test_a_registry_gone_meanwhile_is_not_purged(lists_page):
  opened, expect = lists_page
  page, stand = opened_at(opened, DESKTOP, "#/registry/registries/main")
  press_purge(page)
  stand.items["registries"].pop(0)
  deletes.confirm(page, "main")
  expect(page.locator(".nk-snack").first).to_contain_text(re.compile("main does not exist any more|There is no registry main"))
  expect(deletes.rows(page)).to_have_text(["sandbox", "team-b"])
  assert stand.purged == []


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("plural, name, words, left", [
  ("registries", "sandbox", "Every image in it is deleted too.", ["main", "team-b"]),
  ("repositories", "reports", "Nobody can push to it any more. Its images stay until the registry is deleted.", ["hello", "lost", "new"]),
])
def test_delete_says_what_happens_to_the_images_and_the_list_comes_back_without_it(lists_page, size, plural, name, words, left):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, f"#/registry/{plural}/{name}")
  assert stand.asked[-1] == {"verb": "delete", "reef": "registry", "kinds": plural, "owner": SHOP if name == "sandbox" else BILLING}
  deletes.press(page)
  box = deletes.dialog_in(page, expect)
  expect(box.locator("h2")).to_have_text(f"Delete {name}?")
  expect(box.locator(".project-delete-text")).to_have_text(words)
  deletes.fits(page, expect, box)
  deletes.shot(page, f"delete-{name}", size)
  deletes.confirm(page, name)
  expect(page.locator(".nk-outcome-said")).to_have_text(f"{name} deleted")
  expect(deletes.rows(page)).to_have_text(left)
  assert stand.sent == [f"{plural}/{name}"] and stand.purged == []


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("plural, name, held, words, rows", [
  ("registries", "main", HELD, "These still use it: change or delete them first. 2 more are hidden from you.", [f"repository/{each}Registry" for each in APPS]),
  ("repositories", "hello", RUN, "These still use it: change or delete them first.", ["delivery/hello-devDelivery"]),
])
def test_a_refused_delete_lists_what_uses_it(lists_page, size, plural, name, held, words, rows):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, f"#/registry/{plural}/{name}", held=held)
  deletes.press(page)
  deletes.confirm(page, name)
  box = deletes.dialog_in(page, expect, "held")
  expect(box.locator("h2")).to_have_text(f"{name} cannot be deleted yet")
  expect(box.locator(".project-delete-text")).to_have_text(words)
  expect(box.locator(".project-delete-list li")).to_have_text(rows)
  # A Repository opens; the delivery Reef declares no screen yet.
  expect(box.locator(".project-delete-list a")).to_have_count(len(rows) if plural == "registries" else 0)
  deletes.fits(page, expect, box)
  deletes.shot(page, f"held-{plural}", size)
  box.locator('[data-act="cancel"]').click()
  expect(page.locator(f"{SCREEN_AT} .nk-item-title")).to_contain_text(name)
  assert name in [each["metadata"]["name"] for each in stand.items[plural]]


@pytest.mark.parametrize("size", SIZES)
def test_who_may_not_write_reads_it_all_and_sees_no_action(lists_page, size):
  opened, expect = lists_page
  page, _ = opened_at(opened, size, "#/registry/registries/main", may=False)
  screen = page.locator(SCREEN_AT)
  expect(card(page).locator(".nk-card-part")).to_have_count(3)
  expect(screen.locator('[data-act="purge"], [data-act="delete"]')).to_have_count(0)
  expect(page.locator(".nk-fab:visible")).to_have_count(0)
  deletes.shot(page, "reader", size)


@pytest.mark.parametrize("size", SIZES)
def test_a_failed_read_says_so_and_who_may_not_list_is_told(lists_page, size):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, "#/registry/registries", wait=False, reads=(503, {"error": {"code": "ReefMissing", "message": "no"}}))
  screen = page.locator(SCREEN_AT)
  expect(screen.locator(".nk-pane-rows .nk-empty-title")).to_have_text("The registries could not be read")
  deletes.shot(page, "failed", size)
  stand.reads = (403, reefs.FORBIDDEN)
  screen.locator(".nk-pane-rows").get_by_role("button", name="Retry").click()
  expect(screen.locator(".nk-pane-rows .nk-empty-title")).to_have_text("You have no access to Registries here.")
  stand.reads = None
  refresh(page)
  expect(deletes.rows(page)).to_have_count(3)


@pytest.mark.parametrize("size", [PHONE, SHORT])
def test_the_screen_in_portuguese(lists_page, size):
  opened, expect = lists_page
  page, _ = opened_at(opened, size, "#/registry/registries/main")
  page.evaluate("() => { for (const each of document.querySelectorAll('nereus-reef-screen')) each.lang = 'pt-BR'; }")
  screen = page.locator(SCREEN_AT)
  expect(screen.locator(".nk-facts dt")).to_have_text(["Endereço", "Imagens sem uso saem após", "Mandate"])
  expect(card(page).locator(".nk-card-foot").first).to_have_text("Imagens que nenhuma Delivery usa saem com mais de 168h.")
  expect(card(page).locator(".nk-card-part")).to_have_text(["Aguardando · 1", "Mantidas · 2", "Apagadas por último · 1"])
  deletes.shot(page, "registry-pt", size)
  press_purge(page)
  box = deletes.dialog_in(page, expect)
  expect(box.locator("h2")).to_have_text("Fazer o purge de main?")
  expect(box.locator(".project-delete-text")).to_have_text("Imagens que nenhuma Delivery usa, com mais de 168h, são apagadas de vez. A mais nova de cada repositório fica.")
  deletes.fits(page, expect, box)
  deletes.shot(page, "purge-pt", size)
  deletes.confirm(page, "main")
  expect(page.locator(".nk-snack")).to_contain_text("Purge pedido: main")


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("size", [PHONE, DESKTOP])
@pytest.mark.parametrize("name, start", [("reef-registry", "#/registry/repositories"), ("reef-registry-purge", "#/registry/registries/main")])
def test_the_screen_matches_its_baseline(lists_page, name, start, size, scheme):
  opened, _ = lists_page
  page, _ = opened_at(opened, size, start, wait=size == DESKTOP or name == "reef-registry-purge", scheme=scheme)
  baseline.matches(page, lists.name_of(name, size, scheme))
