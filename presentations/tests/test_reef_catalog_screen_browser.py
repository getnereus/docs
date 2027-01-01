"""The catalog Reef's Workloads, Packages and their types in the real portal (#3733), drawn by static/reef-screen.js from the
declaration this repository ships (reefs/catalog/screen.yaml), on a stand-in API: each kind's list with its states, an opened
item with its facts, why it is not Ready, what it points at and what uses it, the build and the delivery Reefs' objects
included, and Delete; who may not delete sees none of it; a read that fails and a delete that is refused say why. What the
module does for any Reef is held by test_reef_screen_browser.py and test_reef_screen_delete_browser.py. At 390 x 844,
412 x 640 and 1440 x 900. NEREUS_UPDATE_BASELINES=1 writes the baselines again (docs/agent/decks.md); NEREUS_SHOTS=<folder>
keeps a picture of each step. Skips when there is no browser."""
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


# The Reefs whose objects name a Workload, with what their own screens' tests answer.
builds, deliveries = (load(f"reef_{name}_screen_browser", HERE / f"test_reef_{name}_screen_browser.py") for name in ("build", "delivery"))
teams = load("teams_browser", HERE / "test_teams_browser.py")
still_page = teams.still_page
deletes = builds.deletes
reefs = deletes.reefs
baseline, lists, lists_page = reefs.baseline, reefs.lists, reefs.lists_page
PHONE, SHORT, DESKTOP, SIZES = deletes.PHONE, deletes.SHORT, deletes.DESKTOP, deletes.SIZES
SCREEN = yaml.safe_load((REPO / "reefs" / "catalog" / "screen.yaml").read_text().replace("API_GROUP", "core.example.com"))["spec"]["screen"]
SCREEN_AT = "nereus-reef-screen:visible"
A1, D4 = builds.A1, builds.D4
GIT = "https://git.example.com/example"
# An owner's id as the API makes it (nereus.identity), which is what the screen has to show.
SHOP, BILLING, PLATFORM = ({"kind": "Project", "id": each} for each in ("prj-7k2m9x4q1b", "prj-3c8v5n0w6d", "prj-9t1h4r7z2e"))
NO_RUNTIME = "This workload names no runtime, so the catalog Nereid has nothing to read."


def made(kind, name, spec, created, status=None, reason="", message="", commit=None, resolved=None):
  """An object as the catalog Nereid writes it: no phase, no Nereid and no Mandate in it, the commit under source, the
  generation it looked at in the status, not in the condition. No status: not looked at yet."""
  said = [{"type": "Ready", "status": status, "reason": reason, "message": message, "lastTransitionTime": created}]
  if resolved:
    said.append({"type": "SourceResolved", **dict(zip(("status", "reason", "message"), resolved)), "lastTransitionTime": created})
  found = {"conditions": said, **({"source": {"commit": commit}} if commit else {}), "observedGeneration": 1}
  return {"apiVersion": "catalog.getnereus.dev/v1alpha1", "kind": kind, "metadata": {"name": name, "uid": f"uid-{name}", "creationTimestamp": created, "generation": 1},
          "spec": spec, "status": found if status else {}}


def source(name, branch="main", path=None):
  return {"repository": f"{GIT}/{name}", "ref": {"branch": branch}, **({"path": path} if path else {})}


def at_branch(commit, branch="main"):
  return {"commit": commit, "resolved": ("True", "Resolved", f"refs/heads/{branch} is at {commit}.")}


def typed(kind, name, spec):
  return made(kind, name, spec, "2026-11-02T10:00:00Z", "True", "NotApplicable",
              f"The catalog Nereid does nothing with a {kind}: it only says what the entries may name, and the file is its truth.")


OBJECTS = {
  "workloads": [
    made("Workload", "hello", {"owner": SHOP, "type": "web-app", "audience": ["people", "agents"], "source": source("hello"), "port": 8080}, "2026-11-20T10:00:00Z",
         "True", "NotApplicable", NO_RUNTIME, **at_branch(A1)),
    made("Workload", "keycloak", {"owner": PLATFORM, "type": "controller", "audience": [], "source": source("platform", path="controllers/keycloak/"), "runtime": {"kind": "Nereid", "name": "keycloak"}},
         "2026-11-03T10:00:00Z", "True", "NereidReady", "The Nereid keycloak is Ready.", **at_branch(D4)),
    # It says itself how it runs, and has its own chart; its source is a tag.
    made("Workload", "nightly", {"owner": BILLING, "type": "job", "runs": "once", "trigger": ["schedule", "event"], "audience": ["programs"], "chart": {"package": "job-chart"},
                                 "source": {"repository": f"{GIT}/nightly", "ref": {"tag": "v1.2.0"}}},
         "2026-12-18T10:00:00Z", "True", "NotApplicable", NO_RUNTIME, commit=D4, resolved=("True", "Resolved", f"refs/tags/v1.2.0 is at {D4}.")),
    made("Workload", "notices", {"owner": PLATFORM, "type": "service", "audience": ["people"], "runtime": {"kind": "Deployment", "namespace": "backstage", "name": "notices-api"}},
         "2026-12-10T10:00:00Z", "False", "DeploymentNotReady", "The Deployment backstage/notices-api has 1 of 2 replicas ready."),
    # Ready, and its branch is not there: the commit says it is not known.
    made("Workload", "reports", {"owner": BILLING, "type": "service", "audience": ["programs"], "source": source("reports", "next")}, "2026-12-20T10:00:00Z",
         "True", "NotApplicable", NO_RUNTIME, resolved=("False", "RefNotFound", "The repository has no refs/heads/next.")),
    made("Workload", "search", {"owner": SHOP, "type": "service", "audience": ["people"], "runtime": {"kind": "Nereid", "name": "search"}}, "2026-12-11T10:00:00Z",
         "False", "NereidNotInstalled", "The Nereid search is not installed."),
    made("Workload", "tools", {"owner": SHOP, "type": "service", "audience": ["people"]}, "2026-12-22T10:00:00Z"),
  ],
  "packages": [
    made("Package", "base-image", {"owner": PLATFORM, "type": "image", "registry": "oci", "name": "registry.example.com/base", "audience": ["programs"], "source": source("platform", path="images/base/")},
         "2026-11-12T10:00:00Z", "True", "InRegistry", "registry.example.com/base is on oci.", **at_branch(D4)),
    made("Package", "job-chart", {"owner": BILLING, "type": "chart", "registry": "oci", "name": "registry.example.com/charts/job", "audience": []}, "2026-12-01T10:00:00Z",
         "Unknown", "RegistryUnreachable", "The lookup of registry.example.com/charts/job on oci got no answer: timed out."),
    made("Package", "shop-cli", {"owner": SHOP, "type": "cli", "registry": "pypi", "name": "example-shop", "audience": ["people", "agents"], "source": source("shop", path="cli/")},
         "2026-12-15T10:00:00Z", "False", "NotInRegistry", "example-shop is not on pypi.", **at_branch(D4)),
    made("Package", "shop-client", {"owner": SHOP, "type": "library", "registry": "npm", "name": "@example/shop", "audience": ["programs"], "source": source("shop", path="client/")},
         "2026-12-16T10:00:00Z", "Unknown", "RegistryNotChecked", "The catalog Nereid looks only in pypi and oci, so @example/shop on npm was not checked.", **at_branch(D4)),
  ],
  "workloadtypes": [typed("WorkloadType", name, {"runs": runs, "trigger": trigger}) for name, runs, trigger in (
    ("controller", "always", ["event"]), ("function", "once", ["request", "event"]), ("job", "once", ["schedule"]), ("service", "always", ["request"]), ("web-app", "always", ["request"]))],
  "packagetypes": [typed("PackageType", name, {"registries": registries}) for name, registries in (
    ("chart", ["oci"]), ("cli", ["pypi", "npm"]), ("image", ["oci"]), ("library", ["pypi", "npm", "maven"]))],
}
NAMES = {plural: [each["metadata"]["name"] for each in items] for plural, items in OBJECTS.items()}
ENTRY = {"name": "catalog", "icon": "menu-book", "screen": SCREEN, "kinds": {
  plural: {"kind": kind, "owner": owned, "served": True, "mandates": []}
  for plural, kind, owned in (("workloads", "Workload", True), ("packages", "Package", True), ("workloadtypes", "WorkloadType", False), ("packagetypes", "PackageType", False))}}
OTHERS = {"/v1/build/builds": builds.BUILDS, "/v1/build/triggers": builds.TRIGGERS, "/v1/delivery/deliveries": deliveries.DELIVERIES}
FORBIDDEN = (403, reefs.FORBIDDEN)


class Api(deletes.Api):
  """The catalog Reef's own routes on the stand-in of the delete's tests; reads is what each list answers when it is no list."""

  def __init__(self, page, may, held=None, stays=False):
    self.items, self.may, self.held, self.stays, self.reads = copy.deepcopy(OBJECTS), may, held, stays, None
    self.asked, self.sent, self.waiting, self.hold = [], [], [], False
    page.route(f"**{deletes.CAN_I}", self.can_i)
    page.route(re.compile(r"/v1/catalog/(\w+)(/[^/?]+)?$"), self.answer)

  def can_i(self, route):
    """may: yes or no to all, or the one verb the person has."""
    if not isinstance(self.may, str):
      return super().can_i(route)
    self.asked.append(route.request.post_data_json)
    return route.fulfill(status=200, json={"allowed": self.asked[-1]["verb"] == self.may})

  def answer(self, route):
    plural, name = re.search(r"/v1/catalog/(\w+)(?:/([^/?]+))?$", route.request.url).groups()
    if route.request.method == "DELETE":
      self.sent.append(f"{plural}/{name}")
      self.deleted(route, plural, name)
    elif self.reads:
      route.fulfill(status=self.reads[0], json=self.reads[1])
    else:
      route.fulfill(status=200, json={"items": self.items[plural]})


def opened_at(opened, size, start="#/catalog", may=True, wait=True, scheme="light", reads=None, others=None, **api):
  """others: what a list of another Reef answers in the place of its own objects."""
  answers = {path: (200, {"items": items}) for path, items in OTHERS.items()} | {f"/v1/catalog/{plural}": (200, {"items": items}) for plural, items in OBJECTS.items()} | (others or {})
  page = opened(size, scheme, api={**reefs.api(more=(ENTRY, builds.ENTRY, deliveries.ENTRY)), **answers})
  page.locator('#tabs [data-tab="catalog"]').wait_for(state="attached")
  stand = Api(page, may, **api)
  stand.reads = reads
  go(page, start)
  page.locator(f"{SCREEN_AT} .nk-split:not([data-loading])").wait_for()
  if wait:
    page.locator(f'{SCREEN_AT}[data-can-delete="known"]').wait_for()
  return page, stand


def go(page, to):
  page.evaluate("(hash) => { location.hash = hash; }", to)


def read_again(page):
  page.evaluate("(at) => document.querySelector(at).refresh()", "nereus-reef-screen:not([hidden])")


def fields(page):
  """The card Fields as [(label, value)]."""
  about = page.locator(f"{SCREEN_AT} .nk-about")
  return list(zip(about.locator("dt").all_inner_texts(), about.locator("dd").all_inner_texts()))


def test_the_menu_has_the_four_kinds_in_the_area_source(lists_page):
  opened, expect = lists_page
  page, _ = opened_at(opened, DESKTOP)
  go(page, "#/status")
  expect(page.locator("#status")).to_be_visible()
  # One area at a time (#4374): Status expanded its own (#4851).
  page.locator('#tabs button[data-area="source"]').click()
  expect(page.locator('#tabs button[data-area="source"]')).to_have_attribute("aria-expanded", "true")
  kinds = page.locator("#menu-panel-source .menu-kinds", has=page.get_by_role("heading", name="Catalog", exact=True))
  expect(kinds.locator(".menu-row .label")).to_have_text(["Workloads", "Packages", "Workload types", "Package types"])
  deletes.shot(page, "menu", DESKTOP)
  kinds.locator(".menu-row", has_text="Package types").click()
  expect(page).to_have_url(re.compile("#/catalog/packagetypes"))
  expect(deletes.rows(page)).to_have_text(NAMES["packagetypes"])


LISTS = [
  ("workloads", ["Ready", "Ready", "Ready", "Not ready", "Ready", "Failed", "Pending"],
   ["web-app · project/prj-7k2m9x4q1b", "controller · project/prj-9t1h4r7z2e", "job · project/prj-3c8v5n0w6d", "service · project/prj-9t1h4r7z2e", "service · project/prj-3c8v5n0w6d", "service · project/prj-7k2m9x4q1b", "service · project/prj-7k2m9x4q1b"]),
  ("packages", ["Ready", "Pending", "Failed", "Not checked"], ["registry.example.com/base · oci", "registry.example.com/charts/job · oci", "example-shop · pypi", "@example/shop · npm"]),
  ("workloadtypes", ["Ready"] * 5, ["Always · event", "Once · request, event", "Once · schedule", "Always · request", "Always · request"]),
  ("packagetypes", ["Ready"] * 4, ["On oci", "On pypi, npm", "On oci", "On pypi, npm, maven"]),
]


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("plural, states, lines", LISTS)
def test_each_kind_is_listed_with_its_states_and_what_it_is(lists_page, size, plural, states, lines):
  opened, expect = lists_page
  page, _ = opened_at(opened, size, f"#/catalog/{plural}", wait=False)
  screen = page.locator(SCREEN_AT)
  expect(page.locator("#reef-tabs [data-own]")).to_have_text(["Workloads7", "Packages4", "Workload types5", "Package types4"])
  expect(deletes.rows(page)).to_have_text(NAMES[plural])
  expect(screen.locator(".nk-pane-row .nk-state-chip")).to_have_text(states)
  expect(screen.locator(".nk-pane-row-meta")).to_have_text(lines)
  # What is still coming up and what was not checked have the tone of what is on its way, never of a failure or of a success.
  tones = dict(zip(states, (chip.evaluate("(node) => getComputedStyle(node).color") for chip in screen.locator(".nk-pane-row .nk-state-chip").all())))
  assert len(set(tones.values())) == (3 if "Failed" in states else 1), tones
  assert {tones[each] for each in ("Not ready", "Not checked", "Pending") if each in tones} <= {tones.get("Pending")}, tones
  deletes.shot(page, plural, size)


ITEMS = {
  "workloads/hello": (
    [["Type", "web-app"], ["Owner", "project/prj-7k2m9x4q1b"], ["Audience", "people, agents"]],
    [("Name", "hello"), ("Type", "web-app"), ("Audience", "people, agents"), ("Repository", f"{GIT}/hello"), ("Branch", "main"), ("Commit", A1), ("Port", "8080"), ("Owner", "project/prj-7k2m9x4q1b")],
    ["workload type/web-appIts type"], ["build/hello-a1b2c3dBuilds it", "delivery/hello-devTakes it to an environment", "trigger/helloBuilds its new commits"]),
  "workloads/keycloak": (
    [["Type", "controller"], ["Owner", "project/prj-9t1h4r7z2e"], ["Audience", "Nobody"]],
    [("Name", "keycloak"), ("Type", "controller"), ("Audience", "Nobody"), ("Repository", f"{GIT}/platform"), ("Branch", "main"), ("Folder", "controllers/keycloak/"), ("Commit", D4),
     ("Runs as", "Nereid"), ("Runs under the name", "keycloak"), ("Owner", "project/prj-9t1h4r7z2e")],
    ["workload type/controllerIts type"], []),
  "workloads/nightly": (
    [["Type", "job"], ["Owner", "project/prj-3c8v5n0w6d"], ["Audience", "programs"]],
    [("Name", "nightly"), ("Type", "job"), ("Runs", "Once"), ("Started by", "schedule, event"), ("Audience", "programs"), ("Repository", f"{GIT}/nightly"), ("Tag", "v1.2.0"), ("Commit", D4),
     ("Chart", "job-chart"), ("Owner", "project/prj-3c8v5n0w6d")],
    ["workload type/jobIts type", "package/job-chartIts own chart"], []),
  "workloads/reports": (
    [["Type", "service"], ["Owner", "project/prj-3c8v5n0w6d"], ["Audience", "programs"]],
    [("Name", "reports"), ("Type", "service"), ("Audience", "programs"), ("Repository", f"{GIT}/reports"), ("Branch", "next"), ("Commit", "Not known"), ("Owner", "project/prj-3c8v5n0w6d")],
    ["workload type/serviceIts type"], ["build/reports-0718293Builds it", "delivery/reports-devTakes it to an environment", "trigger/reportsBuilds its new commits"]),
  "packages/base-image": (
    [["Type", "image"], ["Published on", "oci"], ["Owner", "project/prj-9t1h4r7z2e"]],
    [("Name", "base-image"), ("Type", "image"), ("Published on", "oci"), ("Published as", "registry.example.com/base"), ("Audience", "programs"), ("Repository", f"{GIT}/platform"), ("Branch", "main"),
     ("Folder", "images/base/"), ("Commit", D4), ("Owner", "project/prj-9t1h4r7z2e")],
    ["package type/imageIts type"], []),
  "workloadtypes/service": (
    [["Runs", "Always"], ["Started by", "request"]], [("Name", "service"), ("Runs", "Always"), ("Started by", "request")],
    [], ["workload/noticesHas this type", "workload/reportsHas this type", "workload/searchHas this type", "workload/toolsHas this type"]),
  "packagetypes/cli": ([["Published on", "pypi, npm"]], [("Name", "cli"), ("Published on", "pypi, npm")], [], ["package/shop-cliHas this type"]),
}


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("name", ITEMS)
def test_an_item_says_its_facts_what_it_points_at_and_what_uses_it(lists_page, size, name):
  opened, expect = lists_page
  facts, about, points, used = ITEMS[name]
  page, _ = opened_at(opened, size, f"#/catalog/{name}")
  screen = page.locator(SCREEN_AT)
  expect(screen.locator(".nk-item-title")).to_contain_text(name.split("/")[1])
  expect(screen.locator(".nk-facts dt")).to_have_text([label for label, _ in facts])
  expect(screen.locator(".nk-facts dd")).to_have_text([value for _, value in facts])
  expect(screen.locator(".nk-row")).to_have_text([*used, *points])
  # Each is there and opens.
  expect(screen.locator("a.nk-row")).to_have_count(len(points) + len(used))
  found = fields(page)
  assert found[:-1] == about and found[-1][0] == "Created", found
  expect(screen.locator(".nk-item-head .nk-notice")).to_be_hidden()
  # No Create and no Edit where the API says no type of a form, as this stand-in, and nothing says why (test_reef_catalog_screen_form_browser.py has them).
  expect(screen.get_by_role("button", name="Edit")).to_have_count(0)
  expect(page.locator(".nk-fab:visible")).to_have_count(0)
  expect(screen.locator(".nk-card-foot")).to_have_count(0)
  deletes.shot(page, name.replace("/", "-"), size)
  if points or used:
    screen.locator(".nk-row").last.scroll_into_view_if_needed()
    deletes.shot(page, f"{name.replace('/', '-')}-end", size)


@pytest.mark.parametrize("name, word, tone, words", [
  # The Nereid's message may name the Deployment's namespace today (#4190): the screen's part is the rest.
  ("workloads/notices", "Not ready", "neutral", re.compile(r"^Not ready\. The Deployment \S*notices-api has 1 of 2 replicas ready\.$")),
  ("workloads/search", "Failed", "error", "The Nereid search is not installed."),
  ("packages/shop-cli", "Failed", "error", "example-shop is not on pypi."),
  ("packages/shop-client", "Not checked", "neutral", "Not checked. The catalog Nereid looks only in pypi and oci, so @example/shop on npm was not checked."),
  ("packages/job-chart", "Pending", "neutral", "The lookup of registry.example.com/charts/job on oci got no answer: timed out."),
])
@pytest.mark.parametrize("size", [PHONE, DESKTOP])
def test_an_item_that_is_not_ready_says_why(lists_page, size, name, word, tone, words):
  opened, expect = lists_page
  page, _ = opened_at(opened, size, f"#/catalog/{name}")
  screen = page.locator(SCREEN_AT)
  notice = screen.locator(".nk-item-head .nk-notice")
  expect(notice).to_have_text(words)
  expect(notice).to_have_attribute("data-tone", tone)
  expect(screen.locator(".nk-item-head .nk-state-chip")).to_have_text(word)
  deletes.shot(page, f"why-{name.split('/')[1]}", size)


def test_the_fields_name_what_runs_a_workload_without_its_namespace(lists_page):
  opened, expect = lists_page
  page, _ = opened_at(opened, DESKTOP, "#/catalog/workloads/notices")
  expect(page.locator(f"{SCREEN_AT} .nk-item-title")).to_contain_text("notices")
  found = dict(fields(page))
  assert (found["Runs as"], found["Runs under the name"], found["Repository"], found["Commit"]) == ("Deployment", "notices-api", "Not said", "Not known")
  expect(page.locator(f"{SCREEN_AT} .nk-about")).not_to_contain_text("backstage")


def test_a_type_and_its_workloads_open_each_other_and_a_package_says_whose_chart_it_is(lists_page):
  opened, expect = lists_page
  page, _ = opened_at(opened, PHONE, "#/catalog/workloads/nightly")
  row = page.locator(f"{SCREEN_AT} a.nk-row")
  row.filter(has_text="Its own chart").click()
  expect(page).to_have_url(re.compile("#/catalog/packages/job-chart$"))
  expect(row).to_have_text(["workload/nightlyNames it as its chart", "package type/chartIts type"])
  row.first.click()
  expect(page).to_have_url(re.compile("#/catalog/workloads/nightly$"))
  row.filter(has_text="Its type").click()
  expect(page).to_have_url(re.compile("#/catalog/workloadtypes/job$"))
  expect(row).to_have_text(["workload/nightlyHas this type"])


@pytest.mark.parametrize("start, line, reef", [("#/delivery/deliveries/hello-dev", "What it runs", "delivery"), ("#/build/builds/hello-a1b2c3d", "What it builds", "build"), ("#/build/triggers/hello", "What it builds", "build")])
def test_what_names_a_workload_opens_it_and_is_opened_from_it(lists_page, start, line, reef):
  """Now that the catalog Reef has a screen: a Delivery's, a Build's and a Trigger's Workload opens."""
  opened, expect = lists_page
  page, _ = opened_at(opened, DESKTOP, start, wait=False)
  row = page.locator(f"{SCREEN_AT} a.nk-row", has_text=line)
  expect(row.locator(".nk-row-title")).to_have_text("workload/hello")
  deletes.shot(page, f"from-{reef}", DESKTOP)
  row.click()
  expect(page).to_have_url(re.compile("#/catalog/workloads/hello$"))
  expect(page.locator(f"{SCREEN_AT} .nk-item-title")).to_contain_text("hello")
  page.locator(f'{SCREEN_AT} a.nk-row[href="{start}"]').click()
  expect(page).to_have_url(re.compile(f"{re.escape(start)}$"))


def test_a_workload_that_is_gone_or_not_the_person_s_is_named_and_opens_nothing(lists_page):
  opened, expect = lists_page
  page, _ = opened_at(opened, DESKTOP, "#/build/builds/shop-d4e5f60", wait=False)
  row = page.locator(f"{SCREEN_AT} .nk-row", has_text="What it builds")
  expect(row.locator(".nk-row-title")).to_have_text("workload/shop")
  expect(page.locator(f"{SCREEN_AT} a.nk-row", has_text="What it builds")).to_have_count(0)


def test_the_tabs_of_teams_keep_their_row_after_a_reef_s_screen_was_opened(still_page):
  """Its four tabs are not the ones of a Reef's screen, which stays in the page once it was opened."""
  opened, expect = still_page
  stand = teams.Stand()
  stand.reads.update({**reefs.api(more=(ENTRY,)), **{f"/v1/catalog/{plural}": (200, {"items": items}) for plural, items in OBJECTS.items()}})
  page = teams.opened_on(opened, stand, PHONE)
  expect(page.locator("#reef-tabs")).to_have_css("height", "42px")
  go(page, "#/catalog")
  page.locator('#reef-tabs [data-own="packagetypes"]').wait_for(state="attached")
  go(page, "#/teams")
  page.locator('#reef-tabs [data-own="access"]').wait_for(state="attached")
  expect(page.locator("#reef-tabs")).to_have_css("height", "42px")


def test_a_list_of_users_that_fails_is_said_and_one_the_person_may_not_read_names_nothing(lists_page):
  opened, expect = lists_page
  page, _ = opened_at(opened, DESKTOP, "#/catalog/workloads/hello", others={"/v1/build/builds": (503, {}), "/v1/delivery/deliveries": FORBIDDEN})
  screen = page.locator(SCREEN_AT)
  expect(screen.locator(".nk-row")).to_contain_text(["trigger/hello", "workload type/web-app"])
  expect(screen).not_to_contain_text("hello-dev")
  expect(screen.locator(".nk-subjects")).to_contain_text(re.compile("could not be read", re.IGNORECASE))


ENTRY_GOES = "Its entry leaves the catalog."
DELETES = {
  "workloads/nightly": (f"{ENTRY_GOES} Only one with no delivery, trigger, unfinished build, reader, writer or token is deleted here.", BILLING),
  "packages/shop-cli": (f"{ENTRY_GOES} This deletes nothing on pypi.", SHOP),
  "workloadtypes/function": ("A type goes only when no workload has it.", None),
  "packagetypes/library": ("A type goes only when no package has it.", None),
}


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("name", DELETES)
def test_delete_says_what_goes_and_the_list_comes_back_without_it(lists_page, size, name):
  opened, expect = lists_page
  text, owner = DELETES[name]
  plural, own = name.split("/")
  page, stand = opened_at(opened, size, f"#/catalog/{name}")
  # An entry is asked at its owner, a type on the instance, as the API asks them (api/catalog_routes.py).
  assert stand.asked[-1] == {"verb": "delete", "reef": "catalog", "kinds": plural, **({"owner": owner} if owner else {})}
  deletes.press(page)
  box = deletes.dialog_in(page, expect)
  expect(box.locator("h2")).to_have_text(f"Delete {own}?")
  expect(box.locator(".project-delete-text")).to_have_text(text)
  deletes.fits(page, expect, box)
  deletes.shot(page, f"delete-{plural}", size)
  deletes.confirm(page, own)
  expect(box).to_have_count(0)
  expect(page.locator(".nk-outcome-said")).to_have_text(f"{own} deleted")
  expect(deletes.rows(page)).to_have_text([each for each in NAMES[plural] if each != own])
  assert stand.sent == [name]


def test_an_entry_still_going_is_shown_as_being_deleted(lists_page):
  """What the catalog Nereid does: its finalizer keeps the entry until its next pass."""
  opened, expect = lists_page
  page, stand = opened_at(opened, DESKTOP, "#/catalog/workloads/nightly", stays=True)
  deletes.press(page)
  deletes.confirm(page, "nightly")
  expect(page.locator(deletes.DIALOG)).to_have_count(0)
  expect(page.locator(f'{SCREEN_AT} .nk-pane-row[data-id="nightly"] .nk-state-chip')).to_have_text("Deleting")
  expect(page.locator(f'{SCREEN_AT} [data-act="delete"]')).to_have_count(0)
  assert stand.sent == ["workloads/nightly"]


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("name, used_by, hidden, rows, opens", [
  ("workloads/hello", ["build/trigger/hello", "delivery/delivery/hello-dev"], 0, ["trigger/helloBuild", "delivery/hello-devDelivery"], "#/delivery/deliveries/hello-dev"),
  ("workloadtypes/service", ["catalog/workload/notices", "catalog/workload/reports", "catalog/workload/search"], 1, ["workload/noticesCatalog", "workload/reportsCatalog", "workload/searchCatalog"], "#/catalog/workloads/search"),
  ("packagetypes/cli", ["catalog/package/shop-cli"], 0, ["package/shop-cliCatalog"], "#/catalog/packages/shop-cli"),
])
def test_a_delete_of_what_is_in_use_lists_what_uses_it_and_each_opens(lists_page, size, name, used_by, hidden, rows, opens):
  opened, expect = lists_page
  own = name.split("/")[1]
  page, stand = opened_at(opened, size, f"#/catalog/{name}", held=deletes.in_use(*used_by, hidden=hidden))
  deletes.press(page)
  deletes.confirm(page, own)
  box = deletes.dialog_in(page, expect, "held")
  expect(box.locator("h2")).to_have_text(f"{own} cannot be deleted yet")
  expect(box.locator("li")).to_have_text(rows)
  expect(box.locator("li a")).to_have_count(len(rows))
  if hidden:
    expect(box.locator(".project-delete-text")).to_contain_text("1 more is hidden from you.")
  deletes.fits(page, expect, box)
  deletes.shot(page, f"in-use-{name.split('/')[0]}", size)
  box.locator("li a").last.click()
  expect(box).to_have_count(0)
  expect(page).to_have_url(re.compile(f"{re.escape(opens)}$"))
  assert stand.sent == [name] and own in [each["metadata"]["name"] for each in stand.items[name.split("/")[0]]]


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("held, words", [
  (FORBIDDEN, "You may not delete nightly: ask an administrator."), ((503, {"error": {"code": "ReefMissing", "message": "raw words"}}), "The API failed: try again."),
  ("abort", "The connection dropped before the API answered."),
])
def test_a_delete_that_fails_says_why_and_the_entry_stays(lists_page, size, held, words):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, "#/catalog/workloads/nightly", held=held)
  deletes.press(page)
  deletes.confirm(page, "nightly")
  box = page.locator(deletes.DIALOG)
  panel = deletes.refusal(page, expect, "nightly", held, words)
  deletes.shot(page, f"refused-{held if isinstance(held, str) else held[0]}", size)
  deletes.go_back(expect, panel)
  box.locator('[data-act="cancel"]').click()
  expect(page.locator(f"{SCREEN_AT} .nk-item-title")).to_contain_text("nightly")
  assert len(stand.items["workloads"]) == 7


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("name", DELETES)
@pytest.mark.parametrize("may", [False, "apply"])
def test_who_may_not_delete_reads_it_all_and_sees_no_action(lists_page, size, name, may):
  opened, expect = lists_page
  page, _ = opened_at(opened, size, f"#/catalog/{name}", may=may)
  screen = page.locator(SCREEN_AT)
  expect(screen.locator(".nk-item-title")).to_contain_text(name.split("/")[1])
  assert len(fields(page)) >= 3
  expect(screen.locator('[data-act="delete"]')).to_have_count(0)
  expect(page.locator(".nk-fab:visible")).to_have_count(0)
  deletes.shot(page, f"reader-{name.split('/')[0]}", size)


@pytest.mark.parametrize("name", DELETES)
def test_who_may_delete_and_no_more_sees_delete(lists_page, name):
  opened, expect = lists_page
  page, _ = opened_at(opened, DESKTOP, f"#/catalog/{name}", may="delete")
  expect(page.locator(f'{SCREEN_AT} .nk-item-bar [data-act="delete"]')).to_have_count(1)


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("plural, many, title, empty", [
  ("workloads", "workloads", "Workloads", "A workload says what runs: who owns it, its type and its source."),
  ("packages", "packages", "Packages", "A package says what is published, and where."),
  ("workloadtypes", "workload types", "Workload types", "A workload type says how its workloads run, and what starts them."),
  ("packagetypes", "package types", "Package types", "A package type says where its packages may be published."),
])
def test_a_failed_read_says_so_and_who_may_not_list_is_told(lists_page, size, plural, many, title, empty):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, f"#/catalog/{plural}", wait=False, reads=(503, {"error": {"code": "ReefMissing", "message": "no"}}))
  pane = page.locator(f"{SCREEN_AT} .nk-pane-rows")
  expect(pane.locator(".nk-empty-title")).to_have_text(f"The {many} could not be read")
  deletes.shot(page, f"failed-{plural}", size)
  stand.reads = FORBIDDEN
  pane.get_by_role("button", name="Retry").click()
  expect(pane.locator(".nk-empty-title")).to_have_text(f"You have no access to {title} here.")
  stand.reads = (200, {"items": []})
  read_again(page)
  expect(pane).to_contain_text(empty)
  deletes.shot(page, f"empty-{plural}", size)
  stand.reads = None
  read_again(page)
  expect(deletes.rows(page)).to_have_text(NAMES[plural])


PORTUGUESE = [
  ("workloads/nightly", ["Tipo", "Dono", "Público"], [("Roda", "Uma vez"), ("Iniciado por", "schedule, event"), ("Repositório", f"{GIT}/nightly"), ("Tag", "v1.2.0")],
   ["tipo de workload/jobO tipo dele", "package/job-chartO chart dele"], "A entrada sai do catálogo. Só um sem delivery, trigger, build em andamento, leitor, escritor ou token é apagado aqui."),
  ("packages/job-chart", ["Tipo", "Publicado em", "Dono"], [("Publicado como", "registry.example.com/charts/job"), ("Público", "Ninguém"), ("Repositório", "Não informado"), ("Commit", "Desconhecido")],
   ["workload/nightlyIndica como o chart dele", "tipo de package/chartO tipo dele"], "A entrada dele sai do catálogo. Isso não apaga nada em oci."),
  ("workloadtypes/job", ["Roda", "Iniciado por"], [("Roda", "Uma vez")], ["workload/nightlyTem este tipo"], "Um tipo só sai quando nenhum workload é dele."),
  ("packagetypes/cli", ["Publicado em"], [("Publicado em", "pypi, npm")], ["package/shop-cliTem este tipo"], "Um tipo só sai quando nenhum package é dele."),
]


@pytest.mark.parametrize("size", [PHONE, SHORT])
@pytest.mark.parametrize("name, facts, about, rows, text", PORTUGUESE)
def test_each_kind_in_portuguese(lists_page, size, name, facts, about, rows, text):
  opened, expect = lists_page
  page, _ = opened_at(opened, size, f"#/catalog/{name}")
  page.evaluate("() => { for (const each of document.querySelectorAll('nereus-reef-screen')) each.lang = 'pt-BR'; }")
  screen = page.locator(SCREEN_AT)
  expect(screen.locator(".nk-facts dt")).to_have_text(facts)
  expect(screen.locator(".nk-row")).to_have_text(rows)
  assert set(about) <= set(fields(page))
  deletes.press(page)
  box = deletes.dialog_in(page, expect)
  expect(box.locator(".project-delete-text")).to_have_text(text)
  deletes.fits(page, expect, box)
  deletes.shot(page, f"delete-pt-{name.split('/')[0]}", size)


def test_the_other_words_in_portuguese(lists_page):
  opened, expect = lists_page
  page, stand = opened_at(opened, PHONE, wait=False)
  page.evaluate("() => { for (const each of document.querySelectorAll('nereus-reef-screen')) each.lang = 'pt-BR'; }")
  screen = page.locator(SCREEN_AT)
  states = screen.locator(".nk-pane-row .nk-state-chip")
  expect(states).to_have_text(["Pronto", "Pronto", "Pronto", "Ainda não pronto", "Pronto", "Falhou", "Pendente"])
  for name, more in (("hello", {"Porta": "8080"}), ("keycloak", {"Público": "Ninguém", "Pasta": "controllers/keycloak/", "Roda como": "Nereid", "Roda com o nome": "keycloak"})):
    go(page, f"#/catalog/workloads/{name}")
    expect(screen.locator(".nk-item-title")).to_contain_text(name)
    assert more.items() <= dict(fields(page)).items()
  # A range of versions and any other reference of a source, which no other object here has.
  ref = stand.named("workloads", "keycloak")["spec"]["source"]
  ref["ref"] = {"semver": ">=1.0.0", "name": "refs/pull/7/head"}
  read_again(page)
  expect(screen.locator(".nk-about")).to_contain_text("Faixa de versões")
  assert {"Faixa de versões": ">=1.0.0", "Referência": "refs/pull/7/head"}.items() <= dict(fields(page)).items()
  go(page, "#/catalog/packages")
  expect(states).to_have_text(["Pronto", "Pendente", "Falhou", "Não verificado"])
  go(page, "#/catalog/packagetypes")
  expect(screen.locator(".nk-pane-row-meta").first).to_have_text("Em oci")
  go(page, "#/catalog/workloadtypes")
  expect(screen.locator(".nk-pane-row-meta").first).to_have_text("Sempre · event")
  stand.reads = (200, {"items": []})
  read_again(page)
  for plural, empty in (("workloads", "Um workload diz o que roda: de quem é, o tipo e o código dele."), ("packages", "Um package diz o que é publicado, e onde."),
                        ("workloadtypes", "Um tipo de workload diz como os workloads dele rodam, e o que os inicia."), ("packagetypes", "Um tipo de package diz onde os packages dele podem ser publicados.")):
    go(page, f"#/catalog/{plural}")
    expect(screen.locator(".nk-pane-rows")).to_contain_text(empty)


def test_a_workload_changed_is_not_ready_until_its_nereid_looks(lists_page):
  opened, expect = lists_page
  page, stand = opened_at(opened, DESKTOP, "#/catalog/workloads/hello")
  chip = page.locator(f"{SCREEN_AT} .nk-item-head .nk-state-chip")
  expect(chip).to_have_text("Ready")
  hello = stand.named("workloads", "hello")
  hello["metadata"]["generation"] = 2
  read_again(page)
  expect(chip).to_have_text("Pending")
  hello["status"]["observedGeneration"] = 2
  read_again(page)
  expect(chip).to_have_text("Ready")


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("size", [PHONE, DESKTOP])
@pytest.mark.parametrize("name", ["", "workloads/notices", "packages", "workloadtypes/service"])
def test_the_screen_matches_its_baseline(lists_page, name, size, scheme):
  """The Workloads, which on a desktop open their first, one that is not ready with its notice, the Packages, and a type with what has it."""
  opened, _ = lists_page
  item = "/" in name or size == DESKTOP
  page, _ = opened_at(opened, size, f"#/catalog/{name}" if name else "#/catalog", wait=item, scheme=scheme)
  baseline.matches(page, lists.name_of({"": "reef-catalog", "workloads/notices": "reef-catalog-item", "packages": "reef-catalog-packages", "workloadtypes/service": "reef-catalog-type"}[name], size, scheme))
