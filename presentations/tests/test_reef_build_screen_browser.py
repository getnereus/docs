"""The build Reef's Builds and Triggers in the real portal (#3727), drawn by static/reef-screen.js from the declaration this
repository ships (reefs/build/screen.yaml), on a stand-in API: each kind's list with its states, an opened item with its
facts, why it is not Ready, what it points at and why it cannot change, and Delete; who may not write sees none of it; a
read that fails and a delete that is refused say why. What the module does for any Reef is held by test_reef_screen_browser.py
and test_reef_screen_delete_browser.py. At 390 x 844, 412 x 640 and 1440 x 900. NEREUS_UPDATE_BASELINES=1 writes the
baselines again (docs/agent/decks.md); NEREUS_SHOTS=<folder> keeps a picture of each step. Skips when there is no browser."""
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
SCREEN = yaml.safe_load((REPO / "reefs" / "build" / "screen.yaml").read_text().replace("API_GROUP", "core.example.com"))["spec"]["screen"]
A1, D4, C3 = "a1b2c3d4e5f60718293a4b5c6d7e8f9012345678", "d4e5f60718293a4b5c6d7e8f9012345678a1b2c3", "0718293a4b5c6d7e8f9012345678a1b2c3d4e5f6"
IMAGE = "main.registry.example.com/hello:hello-a1b2c3d"
DIGEST = f"sha256:{'4f1c9a' * 10}e07b"
SHOP, BILLING = {"kind": "Project", "id": "prj-shop"}, {"kind": "Project", "id": "prj-billing"}
SCREEN_AT = "nereus-reef-screen:visible"
NO_CHANGE = "A build cannot change: create another."
NO_MOVE = "A trigger's Workload cannot change: delete the trigger and create another."


def made(kind, name, spec, status, reason, created, message="", phase=None):
  """An object as its Nereid writes it: a Build has its phase, a Trigger the Ready condition alone."""
  ready = {"type": "Ready", "status": "True" if reason in ("Built", "Ready") else "False", "reason": reason, "message": message, "lastTransitionTime": created}
  return {"apiVersion": "build.getnereus.dev/v1alpha1", "kind": kind, "metadata": {"name": name, "uid": f"uid-{name}", "creationTimestamp": created, "generation": 1},
          "spec": {"mandate": "buildkit", **spec}, "status": {"nereid": "buildkit", **({"phase": phase} if phase else {}), **status, "conditions": [ready]}}


BUILDS = [
  made("Build", "hello-a1b2c3d", {"workload": "hello", "branch": "fix/health", "commit": A1, "owner": SHOP}, {"commit": A1, "image": IMAGE, "digest": DIGEST, "job": "hello-a1b2c3d"}, "Built",
       "2026-12-22T10:00:00Z", f"Built {IMAGE}@{DIGEST}.", "Succeeded"),
  made("Build", "reports-0718293", {"workload": "reports", "commit": C3, "owner": BILLING}, {"commit": C3}, "Failed", "2026-12-21T10:00:00Z",
       "The build ran past its deadline of 1800 seconds and was stopped; it is never retried.", "Failed"),
  made("Build", "shop-d4e5f60", {"workload": "shop", "branch": "main", "commit": D4, "owner": SHOP}, {"commit": D4}, "Building", "2026-12-22T12:00:00Z", "The build runs.", "Running"),
  made("Build", "tools-1", {"workload": "tools", "owner": SHOP}, {}, "NoCommit", "2026-12-22T12:30:00Z", "The Workload tools has no commit yet.", "Pending"),
]
TRIGGERS = [
  made("Trigger", "hello", {"workload": "hello", "owner": SHOP}, {"mirror": "billing", "branch": "main", "commit": A1, "lastBuild": "hello-a1b2c3d"}, "Ready", "2026-12-02T10:00:00Z"),
  made("Trigger", "reports", {"workload": "reports", "owner": BILLING}, {"mirror": "reports", "branch": "main"}, "OtherBranch", "2026-12-20T10:00:00Z",
       "The Workload reports builds the branch next, and the Mirror reports follows main: a Mirror follows its default branch only."),
  made("Trigger", "shop", {"workload": "shop", "owner": SHOP}, {"mirror": "shop", "branch": "main", "commit": D4, "lastBuild": "shop-d4e5f60"}, "Building", "2026-12-04T10:00:00Z",
       "The Build shop-d4e5f60 is not over: the commit d4e5f60 is built once it ends."),
]
# One that never found a Mirror: the Nereid writes nothing beside the reason.
NO_MIRROR = made("Trigger", "tools", {"workload": "tools", "owner": SHOP}, {}, "NoMirror", "2026-12-21T10:00:00Z", "No Mirror copies the repository of the Workload tools.")
ENTRY = {"name": "build", "icon": "construction", "screen": SCREEN, "kinds": {
  plural: {"kind": kind, "owner": True, "served": True, "mandates": [{"name": "buildkit", "nereid": "buildkit", "default": True}]} for plural, kind in (("builds", "Build"), ("triggers", "Trigger"))}}


class Api(deletes.Api):
  """The build Reef's own routes on the stand-in of the delete's tests; reads is what a list answers when it is no list."""

  def __init__(self, page, may, held=None):
    self.items, self.may, self.held, self.stays, self.reads = copy.deepcopy({"builds": BUILDS, "triggers": TRIGGERS}), may, held, False, None
    self.asked, self.sent, self.waiting, self.hold = [], [], [], False
    page.route(f"**{deletes.CAN_I}", self.can_i)
    page.route(re.compile(r"/v1/build/(builds|triggers)(/[^/?]+)?$"), self.answer)

  def answer(self, route):
    plural, name = re.search(r"/v1/build/(\w+)(?:/([^/?]+))?$", route.request.url).groups()
    if route.request.method == "DELETE":
      self.sent.append(f"{plural}/{name}")
      self.deleted(route, plural, name)
    elif self.reads:
      route.fulfill(status=self.reads[0], json=self.reads[1])
    else:
      route.fulfill(status=200, json={"items": self.items[plural]})


def opened_at(opened, size, start, may=True, held=None, wait=True, scheme="light", reads=None):
  page = opened(size, scheme, api={**reefs.api(more=(ENTRY,)), "/v1/build/builds": (200, {"items": BUILDS}), "/v1/build/triggers": (200, {"items": TRIGGERS})})
  page.locator('#tabs [data-tab="build"]').wait_for(state="attached")
  stand = Api(page, may, held)
  stand.reads = reads
  page.evaluate("(hash) => { location.hash = hash; }", start)
  page.locator(f"{SCREEN_AT} .nk-split:not([data-loading])").wait_for()
  if wait:
    page.locator(f'{SCREEN_AT}[data-can-delete="known"]').wait_for()
  return page, stand


@pytest.mark.parametrize("size", SIZES)
def test_the_builds_are_listed_with_their_states_and_their_branch_and_commit(lists_page, size):
  opened, expect = lists_page
  page, _ = opened_at(opened, size, "#/build", wait=False)
  screen = page.locator(SCREEN_AT)
  expect(page.locator("#reef-tabs [data-own]")).to_have_text(["Builds4", "Triggers3"])
  expect(screen.locator(".nk-pane-row-name")).to_have_text(["hello-a1b2c3d", "reports-0718293", "shop-d4e5f60", "tools-1"])
  expect(screen.locator(".nk-pane-row .nk-state-chip")).to_have_text(["Succeeded", "Failed", "Running", "Pending"])
  # The branch and the commit; the commit alone when no branch was named.
  expect(screen.locator(".nk-pane-row-meta")).to_have_text(["fix/health · a1b2c3d", "0718293", "main · d4e5f60", ""])
  # Succeeded in the tone of a state that is well, Running in that of one on its way.
  tones = [chip.evaluate("(node) => getComputedStyle(node).color") for chip in screen.locator(".nk-pane-row .nk-state-chip").all()]
  assert len({tones[0], tones[1], tones[2]}) == 3 and tones[2] == tones[3], tones
  deletes.shot(page, "builds", size)


@pytest.mark.parametrize("size", SIZES)
def test_the_triggers_are_listed_with_their_workload_and_their_last_build(lists_page, size):
  opened, expect = lists_page
  page, _ = opened_at(opened, size, "#/build/triggers", wait=False)
  screen = page.locator(SCREEN_AT)
  expect(screen.locator(".nk-pane-row-name")).to_have_text(["hello", "reports", "shop"])
  expect(screen.locator(".nk-pane-row .nk-state-chip")).to_have_text(["Ready", "Failed", "Pending"])
  expect(screen.locator(".nk-pane-row-meta")).to_have_text(["hello · last build hello-a1b2c3d", "reports", "shop · last build shop-d4e5f60"])
  deletes.shot(page, "triggers", size)


@pytest.mark.parametrize("size", SIZES)
def test_a_build_says_its_facts_what_it_points_at_and_that_it_cannot_change(lists_page, size):
  opened, expect = lists_page
  page, _ = opened_at(opened, size, "#/build/builds/hello-a1b2c3d")
  screen = page.locator(SCREEN_AT)
  expect(screen.locator(".nk-item-title")).to_contain_text("hello-a1b2c3d")
  expect(screen.locator(".nk-facts dt")).to_have_text(["Workload", "Branch", "Commit"])
  expect(screen.locator(".nk-facts dd")).to_have_text(["hello", "fix/health", "a1b2c3d"])
  expect(screen.locator(".nk-about dt")).to_have_text(["Name", "Workload", "Branch", "Commit", "Image", "Digest", "Owner", "Mandate", "Created", "State"])
  expect(screen.locator(".nk-about dd")).to_have_text(["hello-a1b2c3d", "hello", "fix/health", A1, IMAGE, DIGEST, "project/prj-shop", "buildkit", re.compile("Dec 22, 2026"), "Built"])
  # On this stand-in the catalog Reef has no screen, so its Workload is named and opens nothing.
  expect(screen.locator(".nk-subjects-side .nk-row")).to_have_text(["catalog/workloads/helloWhat it builds", "buildkitThe Nereid that looks after it"])
  expect(screen.locator(".nk-subjects-side a.nk-row")).to_have_attribute("href", "#/nereids/build/buildkit")
  expect(screen.locator(".nk-card-foot")).to_have_text([NO_CHANGE])
  expect(screen.get_by_role("button", name="Edit")).to_have_count(0)
  expect(page.locator(".nk-fab:visible")).to_have_count(0)
  expect(screen.locator(".nk-item-head .nk-notice")).to_be_hidden()
  deletes.shot(page, "build", size)
  screen.locator(".nk-card-foot").scroll_into_view_if_needed()
  expect(screen.locator(".nk-card-foot")).to_be_in_viewport(ratio=1)
  deletes.shot(page, "build-end", size)


@pytest.mark.parametrize("name, tone, words", [
  ("reports-0718293", "error", "Failed. The build ran past its deadline of 1800 seconds and was stopped; it is never retried."),
  ("shop-d4e5f60", "neutral", "Building. The build runs."), ("tools-1", "neutral", "NoCommit. The Workload tools has no commit yet."),
])
def test_a_build_that_did_not_end_well_or_yet_says_why(lists_page, name, tone, words):
  opened, expect = lists_page
  page, _ = opened_at(opened, PHONE, f"#/build/builds/{name}")
  notice = page.locator(f"{SCREEN_AT} .nk-item-head .nk-notice")
  expect(notice).to_have_text(words)
  expect(notice).to_have_attribute("data-tone", tone)
  # The item's own chip has the tone of its row's, which the list's test holds, and never the one of a Build that is well.
  colour = "(node) => getComputedStyle(node).color"
  row = page.locator(f'{SCREEN_AT} .nk-pane-row[data-id="{name}"] .nk-state-chip').evaluate(colour)
  well = page.locator(f'{SCREEN_AT} .nk-pane-row[data-id="hello-a1b2c3d"] .nk-state-chip').evaluate(colour)
  assert row != well
  expect(page.locator(f"{SCREEN_AT} .nk-item-head .nk-state-chip")).to_have_css("color", row)
  deletes.shot(page, f"build-{name}", PHONE)


@pytest.mark.parametrize("size", SIZES)
def test_a_trigger_opens_its_mirror_and_its_last_build_and_says_its_workload_does_not_change(lists_page, size):
  opened, expect = lists_page
  page, _ = opened_at(opened, size, "#/build/triggers/hello")
  screen = page.locator(SCREEN_AT)
  expect(screen.locator(".nk-facts dd")).to_have_text(["hello", "a1b2c3d", "hello-a1b2c3d"])
  expect(screen.locator(".nk-about dt")).to_have_text(["Name", "Workload", "Mirror", "Branch", "Commit seen", "Last build", "Owner", "Mandate", "Created"])
  expect(screen.locator(".nk-subjects-side .nk-row-title")).to_have_text(["catalog/workloads/hello", "mirror/billing", "build/hello-a1b2c3d", "buildkit"])
  expect(screen.locator(".nk-card-foot")).to_have_text([NO_MOVE])
  expect(screen.get_by_role("button", name="Edit")).to_have_count(0)
  deletes.shot(page, "trigger", size)
  # Its Mirror is another Reef's, which says in turn what builds its commits.
  screen.locator("a.nk-row", has_text="mirror/billing").click()
  expect(page).to_have_url(re.compile("#/scm/mirrors/billing$"))
  used = page.locator(f"{SCREEN_AT} .nk-row", has_text="Builds its new commits")
  expect(used.locator(".nk-row-title")).to_have_text("trigger/hello")
  deletes.shot(page, "mirror-used", size)
  used.click()
  expect(page).to_have_url(re.compile("#/build/triggers/hello$"))
  page.locator(f"{SCREEN_AT} a.nk-row", has_text="build/hello-a1b2c3d").click()
  expect(page).to_have_url(re.compile("#/build/builds/hello-a1b2c3d$"))
  expect(page.locator(f"{SCREEN_AT} .nk-item-title")).to_contain_text("hello-a1b2c3d")


def test_a_trigger_that_builds_nothing_says_why(lists_page):
  opened, expect = lists_page
  page, stand = opened_at(opened, DESKTOP, "#/build/triggers/reports")
  screen = page.locator(SCREEN_AT)
  expect(screen.locator(".nk-item-head .nk-notice")).to_have_text(re.compile("^OtherBranch. The Workload reports builds the branch next"))
  expect(screen.locator(".nk-facts dd")).to_have_text(["reports", "None yet", "None yet"])
  expect(screen.locator(".nk-about dd").nth(2)).to_have_text("reports")
  screen.locator('.nk-pane-row[data-id="shop"]').click()
  expect(screen.locator(".nk-item-head .nk-notice")).to_have_attribute("data-tone", "neutral")
  stand.items["triggers"].append(NO_MIRROR)
  page.evaluate("(at) => document.querySelector(at).refresh()", "nereus-reef-screen:not([hidden])")
  screen.locator('.nk-pane-row[data-id="tools"]').click()
  expect(screen.locator(".nk-item-head .nk-notice")).to_contain_text("NoMirror.")
  expect(screen.locator(".nk-about dd").nth(2)).to_have_text("Not found")


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("plural, name, words, left", [
  ("builds", "hello-a1b2c3d", f"Its repository keeps the image {IMAGE}.", ["reports-0718293", "shop-d4e5f60", "tools-1"]),
  # One with no image names none.
  ("builds", "reports-0718293", "This cannot be undone.", ["hello-a1b2c3d", "shop-d4e5f60", "tools-1"]),
  ("triggers", "hello", "New commits of hello make no build. The builds it made stay.", ["reports", "shop"]),
])
def test_delete_says_what_stays_and_the_list_comes_back_without_it(lists_page, size, plural, name, words, left):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, f"#/build/{plural}/{name}")
  owner = BILLING if name.startswith("reports") else SHOP
  assert stand.asked[-1] == {"verb": "delete", "reef": "build", "kinds": plural, "owner": owner}
  deletes.press(page)
  box = deletes.dialog_in(page, expect)
  expect(box.locator("h2")).to_have_text(f"Delete {name}?")
  expect(box.locator(".project-delete-text")).to_have_text(words)
  deletes.fits(page, expect, box)
  deletes.shot(page, f"delete-{name}", size)
  deletes.confirm(page, name)
  expect(box).to_have_count(0)
  expect(page.locator(".nk-snack")).to_contain_text(f"{name} deleted")
  expect(deletes.rows(page)).to_have_text(left)
  assert stand.sent == [f"{plural}/{name}"]


@pytest.mark.parametrize("size", SIZES)
def test_the_longest_image_leaves_the_buttons_in_view(lists_page, size):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, "#/build/builds/hello-a1b2c3d", wait=False)
  long = f"registry-of-a-long-name.platform.example.com/{'w' * 63}:{'b' * 63}"
  stand.items["builds"][0]["status"]["image"] = long
  page.evaluate("(at) => document.querySelector(at).refresh()", "nereus-reef-screen:not([hidden])")
  expect(page.locator(f"{SCREEN_AT} .nk-about dd", has_text=long)).to_be_visible()
  page.locator(f'{SCREEN_AT}[data-can-delete="known"]').wait_for()
  deletes.press(page)
  box = deletes.dialog_in(page, expect)
  expect(box.locator(".project-delete-text")).to_have_text(re.compile("^Its repository keeps the image registry-of-a-long-name.*…$"))
  deletes.fits(page, expect, box)
  deletes.shot(page, "delete-long", size)


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("start", ["#/build/builds/hello-a1b2c3d", "#/build/triggers/hello"])
def test_who_may_not_write_reads_it_all_and_sees_no_action(lists_page, size, start):
  opened, expect = lists_page
  page, _ = opened_at(opened, size, start, may=False)
  screen = page.locator(SCREEN_AT)
  expect(screen.locator(".nk-about dt").first).to_have_text("Name")
  expect(screen.locator('[data-act="delete"]')).to_have_count(0)
  expect(screen.locator(".nk-card-foot")).to_have_count(0)
  expect(page.locator(".nk-fab:visible")).to_have_count(0)
  deletes.shot(page, f"reader-{start.split('/')[2]}", size)


@pytest.mark.parametrize("size", SIZES)
def test_a_failed_read_says_so_and_who_may_not_list_is_told(lists_page, size):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, "#/build/builds", wait=False, reads=(503, {"error": {"code": "ReefMissing", "message": "no"}}))
  screen = page.locator(SCREEN_AT)
  expect(screen.locator(".nk-pane-rows .nk-empty-title")).to_have_text("The builds could not be read")
  deletes.shot(page, "failed", size)
  stand.reads = (403, reefs.FORBIDDEN)
  screen.locator(".nk-pane-rows").get_by_role("button", name="Retry").click()
  expect(screen.locator(".nk-pane-rows .nk-empty-title")).to_have_text("You have no access to Builds here.")
  stand.reads = None
  page.evaluate("(at) => document.querySelector(at).refresh()", "nereus-reef-screen:not([hidden])")
  expect(deletes.rows(page)).to_have_count(4)


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("held, words", [
  ((403, reefs.FORBIDDEN), "You may not delete hello: ask an administrator."),
  ((503, {"error": {"code": "ReefMissing", "message": "raw words"}}), "The API failed: try again."),
  ("abort", "The API could not be reached: check the connection and try again."),
])
def test_a_delete_that_is_refused_says_why_and_the_trigger_stays(lists_page, size, held, words):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, "#/build/triggers/hello", held=held)
  deletes.press(page)
  deletes.confirm(page, "hello")
  box = page.locator(deletes.DIALOG)
  expect(box).to_contain_text(words)
  expect(box).not_to_contain_text("raw words")
  deletes.fits(page, expect, box)
  deletes.shot(page, f"refused-{held if isinstance(held, str) else held[0]}", size)
  box.locator('[data-act="cancel"]').click()
  expect(page.locator(f"{SCREEN_AT} .nk-item-title")).to_contain_text("hello")
  assert len(stand.items["triggers"]) == 3


@pytest.mark.parametrize("size", [PHONE, SHORT])
def test_the_screen_in_portuguese(lists_page, size):
  opened, expect = lists_page
  page, _ = opened_at(opened, size, "#/build/triggers/hello")
  page.evaluate("() => { for (const each of document.querySelectorAll('nereus-reef-screen')) each.lang = 'pt-BR'; }")
  screen = page.locator(SCREEN_AT)
  expect(screen.locator(".nk-facts dt")).to_have_text(["Workload", "Commit visto", "Último build"])
  expect(screen.locator(".nk-card-foot")).to_have_text(["O Workload de um trigger não muda: apague o trigger e crie outro."])
  expect(screen.locator(".nk-pane-row .nk-state-chip")).to_have_text(["Pronto", "Falhou", "Pendente"])
  deletes.press(page)
  box = deletes.dialog_in(page, expect)
  expect(box.locator(".project-delete-text")).to_have_text("Novos commits de hello não geram build. Os builds já feitos continuam.")
  deletes.fits(page, expect, box)
  deletes.shot(page, "delete-pt", size)


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("size", [PHONE, DESKTOP])
@pytest.mark.parametrize("name, start", [("reef-build", "#/build/builds"), ("reef-build-trigger", "#/build/triggers/hello")])
def test_the_screen_matches_its_baseline(lists_page, name, start, size, scheme):
  opened, _ = lists_page
  page, _ = opened_at(opened, size, start, wait=size == DESKTOP or name == "reef-build-trigger", scheme=scheme)
  baseline.matches(page, lists.name_of(name, size, scheme))
