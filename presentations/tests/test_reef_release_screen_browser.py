"""The release Reef's Releases, Sources, Repositories and Targets in the real portal (#3729), drawn by static/reef-screen.js from the
declaration this repository ships (cli/src/nereus/interfaces/release/screen.yaml), on a stand-in API: each list with its states, an
opened Release that says who made it (#4052: a person, a Nereid, or that it is not known) and whether it is part of the platform, and
Delete, which says so before one of the platform goes. What the module does for any Reef is held by test_reef_screen_browser.py and
test_reef_screen_delete_browser.py. At 390 x 844, 412 x 640 and 1440 x 900. NEREUS_UPDATE_BASELINES=1 writes the baselines again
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
SCREEN = yaml.safe_load((REPO / "cli" / "src" / "nereus" / "interfaces" / "release" / "screen.yaml").read_text().replace("API_GROUP", "core.example.com"))["spec"]["screen"]
SCREEN_AT = "nereus-reef-screen:visible"
SYSTEM = "nereus-system"
MISSING = "source grafana-next does not exist"
INSTALLS = "Running the install action."
NO_KUBECONFIG = "environment staging is Pending, not Ready: it has no kubeconfig to install through yet"
PERSON, UNKNOWN = {"kind": "Person"}, {"kind": "Unknown"}


def made(kind, name, spec, created, status, reason, message="", **fields):
  """An object as the flux Nereid writes it and the API answers it."""
  ready = {"type": "Ready", "status": status, "reason": reason, "message": message, "lastTransitionTime": created}
  return {"apiVersion": "release.getnereus.dev/v1alpha1", "kind": kind,
          "metadata": {"name": name, "namespace": SYSTEM, "uid": f"uid-{kind}-{name}", "creationTimestamp": created, "generation": 1},
          "spec": spec, "status": {"nereid": "flux", "conditions": [ready], "observedGeneration": 1, **fields}}


def release(name, source, target, created, made_by, phase="Ready", reason="Released", message="Helm install succeeded.", version=None):
  status = {"Ready": "True", "Failed": "False"}.get(phase, "Unknown")
  return made("Release", name, {"sourceRef": {"name": source}, "targetRef": {"name": target}}, created, status, reason, message,
              phase=phase, mandate="flux", madeBy=made_by, **({"version": version} if version else {}))


def by(nereid, **more):
  return {"kind": "Nereid", "nereid": nereid, **more}


OBJECTS = {
  "releases": [
    release("grafana", "grafana", "dev-tools", "2026-12-08T10:00:00Z", PERSON, version="8.5.2"),
    release("grafana-next", "grafana-next", "dev-tools", "2026-12-22T10:00:00Z", PERSON, "Failed", "ReferenceMissing", MISSING),
    release("hello-dev", "workload", "hello-dev", "2026-12-05T10:00:00Z", by("kubernetes"), version="0.4.0"),
    release("istiod", "istiod", "istio", "2026-11-02T10:00:00Z", UNKNOWN, version="1.30.0"),
    release("keycloak", "keycloak", "identity", "2026-11-02T10:00:00Z", by("keycloak", platform=True), version="7.0.1"),
    release("shop-dev", "workload", "shop-dev", "2026-12-06T10:00:00Z", by("kubernetes"), "Progressing", "Progressing", INSTALLS, version="0.4.0"),
  ],
  "sources": [
    made("Source", "grafana", {"repositoryRef": {"name": "example-charts"}, "chart": {"name": "grafana", "version": "8.x"}}, "2026-12-08T10:00:00Z", "True", "RepositoryReady", "repository example-charts is ready", ready=True, resolvedVersion="8.x"),
    made("Source", "keycloak", {"repositoryRef": {"name": "identity-charts"}, "chart": {"name": "keycloakx", "version": "7.0.1"}}, "2026-11-02T10:00:00Z", "False", "RepositoryNotReady", "repository identity-charts is not ready", ready=False),
    made("Source", "lost", {"repositoryRef": {"name": "gone"}, "chart": {"name": "lost", "version": "1.0.0"}}, "2026-11-02T10:00:00Z", "False", "RepositoryMissing", "repository gone does not exist", ready=False),
  ],
  "repositories": [
    made("Repository", "example-charts", {"type": "http", "url": "https://charts.example.com"}, "2026-12-08T10:00:00Z", "True", "Indexed", "stored artifact", ready=True),
    made("Repository", "identity-charts", {"type": "http", "url": "https://identity.example.com/charts"}, "2026-11-02T10:00:00Z", "False", "Progressing", "The index is read again.", ready=False),
    made("Repository", "nereus-charts", {"type": "oci", "url": "oci://registry.example.com/charts", "secretRef": {"name": "registry-main-pull"}}, "2026-11-20T10:00:00Z", "True", "Static", "an OCI repository, read when a chart is pulled", ready=True),
  ],
  "targets": [
    made("Target", "dev-tools", {"namespace": "tools-ns", "environmentRef": {"name": "dev"}}, "2026-12-08T10:00:00Z", "True", "EnvironmentResolved", "environment dev", ready=True),
    made("Target", "identity", {"namespace": "identity-ns"}, "2026-11-02T10:00:00Z", "True", "InCluster", "the cluster Nereus runs in", ready=True),
    made("Target", "next", {"namespace": "next-ns", "environmentRef": {"name": "staging"}}, "2026-12-20T10:00:00Z", "False", "EnvironmentNotReady", NO_KUBECONFIG, ready=False),
  ],
}
NAMES = {plural: [each["metadata"]["name"] for each in items] for plural, items in OBJECTS.items()}
ENTRY = {"name": "release", "icon": "rocket-launch", "screen": SCREEN, "kinds": {
  plural: {"kind": items[0]["kind"], "owner": False, "served": True, "mandates": [{"name": "flux", "nereid": "flux", "default": True}]} for plural, items in OBJECTS.items()}}
STOPS, ITS_NEREID = "The chart is uninstalled: what it runs stops.", "The Nereid kubernetes made it and makes it again."
THE_PLATFORM = "It is part of the platform: the Nereid keycloak makes it again."


class Api(deletes.Api):
  """The release Reef's own routes on the stand-in of the delete's tests; reads is what each list answers when it is no list."""

  def __init__(self, page, may, held=None, stays=False):
    self.items, self.may, self.held, self.stays, self.reads = copy.deepcopy(OBJECTS), may, held, stays, None
    self.asked, self.sent, self.waiting, self.hold = [], [], [], False
    page.route(f"**{deletes.CAN_I}", self.can_i)
    page.route(re.compile(r"/v1/release/(\w+)(/[^/?]+)?$"), self.answer)

  def answer(self, route):
    plural, name = re.search(r"/v1/release/(\w+)(?:/([^/?]+))?$", route.request.url).groups()
    if route.request.method == "DELETE":
      self.sent.append(f"{plural}/{name}")
      self.deleted(route, plural, name)
    elif self.reads:
      route.fulfill(status=self.reads[0], json=self.reads[1])
    else:
      route.fulfill(status=200, json={"items": self.items[plural]})


def opened_at(opened, size, place="", may=True, scheme="light", reads=None, **api):
  """place: <plural> or <plural>/<name>."""
  page = opened(size, scheme, api={**reefs.api(more=(ENTRY,)), **{f"/v1/release/{plural}": (200, {"items": items}) for plural, items in OBJECTS.items()}})
  page.locator('#tabs [data-tab="release"]').wait_for(state="attached")
  stand = Api(page, may, **api)
  stand.reads = reads
  page.evaluate("(hash) => { location.hash = hash; }", f"#/release/{place}" if place else "#/release")
  page.locator(f"{SCREEN_AT} .nk-split:not([data-loading])").wait_for()
  if "/" in place:
    page.locator(f'{SCREEN_AT}[data-can-delete="known"]').wait_for(timeout=8000)
  return page, stand


def read_again(page):
  page.evaluate("(at) => document.querySelector(at).refresh()", "nereus-reef-screen:not([hidden])")


def in_portuguese(page):
  page.evaluate("() => { for (const each of document.querySelectorAll('nereus-reef-screen')) each.lang = 'pt-BR'; }")


def colour(chip):
  return chip.evaluate("(node) => getComputedStyle(node).color")


def fields(screen):
  """What the card Fields says, by its label."""
  return dict(zip(screen.locator(".nk-about dt").all_inner_texts(), screen.locator(".nk-about dd").all_inner_texts()))


def test_the_menu_has_the_four_kinds_in_the_area_ship(lists_page):
  opened, expect = lists_page
  page, _ = opened_at(opened, DESKTOP, "releases/grafana")
  page.evaluate("() => { location.hash = '#/status'; }")
  expect(page.locator("#status")).to_be_visible()
  # One area at a time (#4374): Status expanded its own (#4851).
  page.locator('#tabs button[data-area="ship"]').click()
  expect(page.locator('#tabs button[data-area="ship"]')).to_have_attribute("aria-expanded", "true")
  kinds = page.locator("#menu-panel-ship .menu-kinds", has=page.get_by_role("heading", name="Release", exact=True))
  expect(kinds.locator(".menu-row .label")).to_have_text(["Releases", "Sources", "Repositories", "Targets"])


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("plural, states, metas", [
  ("releases", ["Ready", "Failed", "Ready", "Ready", "Ready", "Pending"],
   ["8.5.2 · dev-tools", "dev-tools", "0.4.0 · hello-dev", "1.30.0 · istio", "7.0.1 · identity · part of the platform", "0.4.0 · shop-dev"]),
  ("sources", ["Ready", "Pending", "Failed"], ["grafana 8.x · example-charts", "keycloakx 7.0.1 · identity-charts", "lost 1.0.0 · gone"]),
  ("repositories", ["Ready", "Pending", "Ready"], ["http · charts.example.com", "http · identity.example.com/charts", "oci · oci://registry.example.com/charts"]),
  ("targets", ["Ready", "Ready", "Pending"], ["dev", "This cluster", "staging"]),
])
def test_each_kind_is_listed_with_its_states_and_what_waits_is_no_failure(lists_page, size, plural, states, metas):
  opened, expect = lists_page
  page, _ = opened_at(opened, size, plural)
  screen = page.locator(SCREEN_AT)
  expect(deletes.rows(page)).to_have_text(NAMES[plural])
  chips = screen.locator(".nk-pane-row .nk-state-chip")
  expect(chips).to_have_text(states)
  expect(screen.locator(".nk-pane-row-meta")).to_have_text(metas)
  tones = {word: {colour(chip) for chip, said in zip(chips.all(), states) if said == word} for word in set(states)}
  assert all(len(each) == 1 for each in tones.values()) and len(set.union(*tones.values())) == len(tones)
  deletes.shot(page, plural, size)


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("name, maker, more", [
  ("grafana", "A person", {}),
  ("hello-dev", "A Nereid", {"Nereid that made it": "kubernetes"}),
  ("keycloak", "A Nereid", {"Nereid that made it": "keycloak", "Role": "part of the platform"}),
  ("istiod", "Not known", {}),
])
def test_a_release_says_who_made_it_and_whether_it_is_part_of_the_platform(lists_page, size, name, maker, more):
  opened, expect = lists_page
  page, _ = opened_at(opened, size, f"releases/{name}")
  screen = page.locator(SCREEN_AT)
  expect(screen.locator(".nk-item-title")).to_contain_text(name)
  expect(screen.locator(".nk-facts dt")).to_have_text(["Version", "Target", "Made by"])
  expect(screen.locator(".nk-facts dd").last).to_have_text(maker)
  said = fields(screen)
  assert said["Made by"] == maker
  assert {label: said[label] for label in ("Nereid that made it", "Role") if label in said} == more
  expect(screen.locator(".nk-item-head .nk-notice")).to_be_hidden()
  expect(screen).not_to_contain_text(re.compile(rf"namespace|{SYSTEM}|managed|-ns\b", re.IGNORECASE), use_inner_text=True)
  deletes.shot(page, f"release-{name}", size)


def test_a_release_no_one_said_the_maker_of_is_not_known(lists_page):
  """An API from before #4052 says nothing: never a person by guess."""
  opened, expect = lists_page
  page, stand = opened_at(opened, DESKTOP, "releases/grafana")
  del stand.items["releases"][0]["status"]["madeBy"]
  read_again(page)
  expect(page.locator(f"{SCREEN_AT} .nk-facts dd").last).to_have_text("Not known")


def test_a_release_opens_its_source_and_its_target_and_each_says_who_uses_it(lists_page):
  opened, expect = lists_page
  page, _ = opened_at(opened, DESKTOP, "releases/grafana")
  links = page.locator(f"{SCREEN_AT} .nk-subjects a.nk-row")
  expect(links.filter(has_text="Where it runs")).to_have_attribute("href", "#/release/targets/dev-tools")
  links.filter(has_text="The chart it runs").click()
  expect(page).to_have_url(re.compile("#/release/sources/grafana$"))
  expect(links.filter(has_text="Runs its chart")).to_have_attribute("href", "#/release/releases/grafana")
  links.filter(has_text="Where the chart comes from").click()
  expect(page).to_have_url(re.compile("#/release/repositories/example-charts$"))
  expect(links.filter(has_text="Takes its chart here")).to_have_attribute("href", "#/release/sources/grafana")


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("place, facts, values", [
  ("sources/grafana", ["Chart", "Version", "Repository"], ["grafana", "8.x", "example-charts"]),
  ("repositories/example-charts", ["Address", "Type", "Secret"], ["charts.example.com", "http", "None"]),
  ("repositories/nereus-charts", ["Address", "Type", "Secret"], ["oci://registry.example.com/charts", "oci", "registry-main-pull"]),
  ("targets/dev-tools", ["Environment", "Created"], ["dev", re.compile("Dec 8, 2026")]),
  ("targets/identity", ["Environment", "Created"], ["This cluster", re.compile("Nov 2, 2026")]),
])
def test_the_other_kinds_say_their_facts_and_no_namespace(lists_page, size, place, facts, values):
  opened, expect = lists_page
  page, _ = opened_at(opened, size, place)
  screen = page.locator(SCREEN_AT)
  expect(screen.locator(".nk-facts dt")).to_have_text(facts)
  expect(screen.locator(".nk-facts dd")).to_have_text(values)
  expect(screen).not_to_contain_text(re.compile(rf"namespace|{SYSTEM}|-ns\b", re.IGNORECASE), use_inner_text=True)
  deletes.shot(page, place.replace("/", "-"), size)


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("place, tone, words", [
  ("releases/grafana-next", "error", MISSING),
  ("releases/shop-dev", "neutral", INSTALLS),
  ("targets/next", "neutral", NO_KUBECONFIG),
])
def test_one_that_is_not_ready_says_why(lists_page, size, place, tone, words):
  opened, expect = lists_page
  page, _ = opened_at(opened, size, place)
  notice = page.locator(f"{SCREEN_AT} .nk-item-head .nk-notice")
  expect(notice).to_be_visible()
  expect(notice).to_contain_text(words)
  expect(notice).to_have_attribute("data-tone", tone)
  deletes.shot(page, place.replace("/", "-"), size)


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("place, words", [
  ("releases/grafana", STOPS),
  ("releases/hello-dev", f"{STOPS} {ITS_NEREID}"),
  ("releases/istiod", STOPS),
  ("releases/keycloak", f"{THE_PLATFORM} {STOPS}"),
  ("sources/lost", "Nereus forgets the chart. It stays in its repository."),
  ("repositories/nereus-charts", "Nereus forgets the address. The charts stay where they are."),
  ("targets/next", "Nothing can be released there through it any more."),
])
def test_delete_says_what_stops_and_which_nereid_makes_it_again(lists_page, size, place, words):
  opened, expect = lists_page
  plural, name = place.split("/")
  page, stand = opened_at(opened, size, place)
  assert stand.asked[-1] == {"verb": "delete", "reef": "release", "kinds": plural}
  deletes.press(page)
  box = deletes.dialog_in(page, expect)
  expect(box.locator("h2")).to_have_text(f"Delete {name}?")
  expect(box.locator(".project-delete-text")).to_have_text(words)
  deletes.fits(page, expect, box)
  deletes.shot(page, f"delete-{plural}-{name}", size)
  deletes.confirm(page, name)
  expect(box).to_have_count(0)
  expect(page.locator(".nk-outcome-said")).to_have_text(f"{name} deleted")
  assert stand.sent == [place]


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("held, words", [
  ((403, reefs.FORBIDDEN), "You may not delete grafana: ask an administrator."),
  # The API's own refusal (release_service.delete): it names who uses it, as it says it.
  ((409, {"error": {"code": "InUse", "message": "source grafana is used by release grafana.\n  Delete it first: nereus release delete grafana"}}), "source grafana is used by release grafana."),
  ("abort", "The connection dropped before the API answered."),
])
def test_a_delete_that_is_refused_says_why_and_the_source_stays(lists_page, size, held, words):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, "sources/grafana", held=held)
  deletes.press(page)
  deletes.confirm(page, "grafana")
  if held == "abort" or held[0] == 403:
    deletes.refusal(page, expect, "grafana", held, words)
  else:
    # What uses it is the dialog's own page, with no red over it.
    box = page.locator(deletes.DIALOG)
    expect(box).to_contain_text(words)
    deletes.fits(page, expect, box)
  deletes.shot(page, f"refused-{held if isinstance(held, str) else held[0]}", size)
  assert len(stand.items["sources"]) == len(NAMES["sources"])


@pytest.mark.parametrize("size", SIZES)
def test_who_may_not_delete_reads_it_all_and_sees_no_action(lists_page, size):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, "releases/keycloak", may=False)
  screen = page.locator(SCREEN_AT)
  expect(screen.locator(".nk-facts dd")).to_have_text(["7.0.1", "identity", "A Nereid"])
  expect(screen.locator('[data-act="delete"]')).to_have_count(0)
  assert stand.asked and stand.sent == []


def test_nobody_sees_create_or_edit_when_the_api_says_no_type_of_the_forms(lists_page):
  """As this stand-in, an API older than the forms: test_reef_release_screen_form_browser.py has them."""
  opened, expect = lists_page
  page, _ = opened_at(opened, DESKTOP, "releases/grafana")
  for name in ("Create", "Edit"):
    expect(page.locator(SCREEN_AT).get_by_role("button", name=name)).to_have_count(0)
  expect(page.locator(".nk-fab:visible")).to_have_count(0)


@pytest.mark.parametrize("size", SIZES)
def test_a_failed_read_says_so_and_an_empty_list_says_what_a_release_is(lists_page, size):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, reads=(503, {"error": {"code": "ReefMissing", "message": "no"}}))
  rows = page.locator(f"{SCREEN_AT} .nk-pane-rows")
  expect(rows.locator(".nk-empty-title")).to_have_text("The releases could not be read")
  stand.reads = (403, reefs.FORBIDDEN)
  rows.get_by_role("button", name="Retry").click()
  expect(rows.locator(".nk-empty-title")).to_have_text("You have no access to Releases here.")
  stand.reads = (200, {"items": []})
  read_again(page)
  expect(rows).to_contain_text("A release is a chart running in a target.")
  deletes.shot(page, "empty", size)


@pytest.mark.parametrize("size", [PHONE, SHORT])
def test_the_screen_in_portuguese(lists_page, size):
  opened, expect = lists_page
  page, _ = opened_at(opened, size, "releases/keycloak")
  in_portuguese(page)
  screen = page.locator(SCREEN_AT)
  expect(screen.locator(".nk-facts dt")).to_have_text(["Versão", "Target", "Feito por"])
  expect(screen.locator(".nk-facts dd")).to_have_text(["7.0.1", "identity", "Uma Nereid"])
  said = fields(screen)
  assert (said["Nereid que o criou"], said["Papel"]) == ("keycloak", "parte da plataforma")
  deletes.shot(page, "release-pt", size)
  deletes.press(page)
  box = deletes.dialog_in(page, expect)
  expect(box.locator(".project-delete-text")).to_have_text("Ele é parte da plataforma: a Nereid keycloak o recria. O chart é desinstalado: o que ele roda para.")
  deletes.fits(page, expect, box)
  deletes.shot(page, "delete-pt", size)


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("size", [PHONE, DESKTOP])
@pytest.mark.parametrize("place", ["", "releases/keycloak"])
def test_the_screen_matches_its_baseline(lists_page, place, size, scheme):
  opened, _ = lists_page
  page, _ = opened_at(opened, size, place, scheme=scheme)
  baseline.matches(page, lists.name_of("reef-release-item" if place else "reef-release", size, scheme))
