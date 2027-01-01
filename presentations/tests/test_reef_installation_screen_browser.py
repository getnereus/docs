"""The installation Reef's Profile and Installation in the real portal (#3748), drawn by static/reef-screen.js from the declaration this repository
ships (reefs/installation/screen.yaml), on a stand-in API: the one Profile with its state, opened with its Reefs, its gates and what
it leaves out, and why it is not Ready; nobody gets an action on it, whatever they may do; a read that fails or is refused says so. What
the module does for any Reef is held by test_reef_screen_browser.py. At 390 x 844, 412 x 640 and 1440 x 900.
The Installation's Edit is held by test_reef_installation_screen_form_browser.py. NEREUS_UPDATE_BASELINES=1 writes the baselines again (docs/agent/decks.md); NEREUS_SHOTS=<folder> keeps a picture of each step.
Skips when there is no browser."""
import copy
import functools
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
SCREEN = yaml.safe_load((REPO / "reefs" / "installation" / "screen.yaml").read_text().replace("API_GROUP", "core.example.com"))["spec"]["screen"]
SCREEN_AT = "nereus-reef-screen:visible"
ROUTE = "/v1/installation/profiles"
REEFS = ["tenancy", "teams", "secrets", "authentication", "authorization", "messaging", "rooms", "scm", "build", "registry", "delivery", "edge"]
NEREID = {"secrets": "openbao", "authentication": "keycloak", "messaging": "nats", "rooms": "triton", "registry": "zot"}
IMAGE, WANTED = "registry.example.com/zot-controller:0.41.0", "registry.example.com/zot-controller:0.42.0"
# What thetis writes of a step names namespaces (local_nereids.install_triton).
STEPS = [{"name": "reef teams", "state": "Done", "message": "core/reefs/teams created"},
         {"name": "rooms namespace", "state": "Done", "message": "namespaces/nereus-rooms applied"}]
# Each Ready condition as thetis writes it (controllers/thetis/thetis.py, condition and full_pass).
WAITS = "nereid triton: nereid triton requires the messaging reef, whose Nereid nats is Pending"
KEEPS = "1 Nereid keeps another image than the profile's, which thetis does not change: zot"
LACKS = "1 Nereid names an image the registry lacks: zot"
UNKNOWN = "the Profile nereus has no spec.reefs: upgrade the chart nereus, which renders the profile into it"
INSTALLING = "profile internal-developer-platform: installing"
EMPTY = "A profile is what this installation runs: its Reefs and their Nereids."
FIXED = "The chart writes the profile: nothing here changes it."


def profile(status="True", reason="Installed", message="profile internal-developer-platform: 41 steps done", observed=1, more=(), **spec):
  ready = {"type": "Ready", "status": status, "reason": reason, "message": message, "lastTransitionTime": "2026-11-02T10:05:00Z"}
  return {"apiVersion": "installation.getnereus.dev/v1alpha1", "kind": "Profile",
          "metadata": {"name": "nereus", "uid": "uid-nereus", "creationTimestamp": "2026-11-02T10:00:00Z", "generation": 1},
          "spec": {"profile": "internal-developer-platform", "exclude": ["victoriametrics"],
                   "ingress": {"gatewayAPI": {"version": "v1.3.0"}, "istio": {"version": "1.26.2"}},
                   "gates": [{"name": "prod-deploys", "reef": "delivery", "kinds": ["deliveries"], "verbs": ["create"], "expires": "7d"}],
                   "reefs": [{"name": name, **({"nereids": [{"name": NEREID[name]}], "mandates": [{"name": NEREID[name], "nereid": NEREID[name], "default": True}]} if name in NEREID else {})} for name in REEFS],
                   **spec},
          "status": {"observedGeneration": observed, "steps": [*STEPS, *more], "conditions": [ready]}}


READY = profile()
BLOCKED = {"name": "nereid zot", "state": "Blocked", "reason": "ImageApplied", "message": "it keeps its image", "reef": "registry", "image": IMAGE, "wanted": WANTED}
# The API keeps the kind, with no Nereid by design (the annotation on its CRD), so it is served and has no Mandate.
INSTALLATIONS = "/v1/installation/installations"
# As the chart writes it (spec alone, no status); audited comes from the API.
INSTALLATION = {"apiVersion": "installation.getnereus.dev/v1alpha1", "kind": "Installation",
                "metadata": {"name": "nereus-local", "uid": "uid-installation", "creationTimestamp": "2026-11-02T10:00:00Z", "generation": 1},
                "spec": {"id": "7c9e6679-7425-40de-944b-e07fc1f90ae7", "alias": "Acme platform", "url": "https://nereus.example.com", "timeZone": "America/Sao_Paulo", "audited": True}}
ENTRY = {"name": "installation", "icon": None, "screen": SCREEN, "kinds": {
  plural: {"kind": kind, "owner": False, "served": True, "mandates": []} for plural, kind in (("profiles", "Profile"), ("installations", "Installation"))}}
# What GET /v1/screens joins for the form, from the CRD and the API's routes: held by cli/tests/test_reef_screen.py.
ENTRY["kinds"]["installations"].update(apiVersion="installation.getnereus.dev/v1alpha1", mandate=False, changes=True,
                                       form={"alias": {"type": "string", "required": True}, "public-url": {"type": "string", "required": False}})


# What GET /v1/tools lists of the tools, and the Installation's rules, as the approved mockup draws them (#4705).
TOOLS = [{"reef": reef, "name": name, "route": {"method": method, "path": f"/v1/{reef}/x"}} for reef, name, method in (
  ("core", "nereus_get", "GET"), ("core", "nereus_kinds", "GET"), ("core", "nereus_list", "GET"), ("core", "status", "GET"),
  ("authentication", "authentication_invitation_create", "POST"), ("authentication", "authentication_invitation_renew", "POST"), ("authentication", "authentication_invitation_revoke", "POST"),
  ("authorization", "authorization_approval_approve", "POST"), ("authorization", "authorization_approval_list", "GET"), ("authorization", "authorization_approval_reject", "POST"),
  ("authorization", "authorization_binding_list_by_user", "GET"), ("tenancy", "tenancy_organization_create", "POST"), ("tenancy", "tenancy_project_create", "POST"))]
TOOL_RULES = {"enabled": ["authentication_*", "rooms_*", "tenancy_project_create"], "disabled": ["authentication_invitation_revoke", "authorization_*"]}


def reached(rule, name):
  return rule == name or (rule.endswith("_*") and name.startswith(rule[:-1]))


def tool_state(tool, rules):
  """As the API reads the rules (nereus.tools.state)."""
  for exact in (True, False):
    for key, state in (("disabled", "off"), ("enabled", "on")):
      if any((rule == tool["name"]) == exact and reached(rule, tool["name"]) for rule in rules[key]):
        return state
  return "on" if tool["route"]["method"] == "GET" else "off"


INSTALLATION["spec"]["mcp"] = {"tools": TOOL_RULES}


def opened_at(opened, size, name="", item=READY, scheme="light", answer=None, may=True):
  """The portal on the Profile; the person may do everything, unless told: who may, still gets no action on it."""
  asked = []
  page = opened(size, scheme, api={**reefs.api(more=(ENTRY,)), ROUTE: answer or (200, {"items": [item]}), INSTALLATIONS: (200, {"items": [INSTALLATION]}),
                                       "/v1/tools": (200, {"items": [{**each, "state": tool_state(each, TOOL_RULES)} for each in TOOLS], "hidden": 0})})
  page.on("request", lambda request: asked.append((request.method, request.url)) if "/v1/installation/" in request.url else None)
  page.route(f"**{deletes.CAN_I}", lambda route: route.fulfill(status=200, json={"allowed": may}))
  page.locator('#tabs [data-tab="installation"]').wait_for(state="attached")
  page.evaluate("(hash) => { location.hash = hash; }", f"#/installation/profiles/{name}" if name else "#/installation")
  page.locator(f"{SCREEN_AT} .nk-split:not([data-loading])").wait_for()
  return page, asked


def answers(page, code, body):
  page.route(f"**{ROUTE}", lambda route: route.fulfill(status=code, json=body))
  page.evaluate("(at) => document.querySelector(at).refresh()", "nereus-reef-screen:not([hidden])")


def in_portuguese(page):
  page.evaluate("() => { for (const each of document.querySelectorAll('nereus-reef-screen')) each.lang = 'pt-BR'; }")


def test_the_menu_has_the_profiles_and_the_installations_in_platform(lists_page):
  opened, expect = lists_page
  page, _ = opened_at(opened, DESKTOP)
  page.evaluate("() => { location.hash = '#/status'; }")
  # Status is in the Reef's own area, expanded with it (#4374).
  expect(page.locator('#tabs button[data-area="platform"]')).to_have_attribute("aria-expanded", "true")
  kinds = page.locator("#menu-panel-platform .menu-kinds", has=page.get_by_role("heading", name="Installation", exact=True))
  expect(kinds.locator(".menu-row .label")).to_have_text(["Profiles", "Installations"])
  deletes.shot(page, "menu", DESKTOP)
  kinds.locator(".menu-row").first.click()
  expect(page).to_have_url(re.compile("#/installation/profiles"))
  expect(deletes.rows(page)).to_have_text(["nereus"])


@pytest.mark.parametrize("size", SIZES)
def test_the_profile_is_listed_with_its_state(lists_page, size):
  opened, expect = lists_page
  page, _ = opened_at(opened, size)
  screen = page.locator(SCREEN_AT)
  expect(deletes.rows(page)).to_have_text(["nereus"])
  expect(screen.locator(".nk-pane-row .nk-state-chip")).to_have_text(["Ready"])
  expect(screen.locator(".nk-pane-row-meta")).to_have_text(["internal-developer-platform"])
  # It needs no Nereid, so nothing says that nobody looks after it.
  expect(screen.locator(".nk-reef-unserved")).to_be_hidden()
  deletes.shot(page, "list", size)


@pytest.mark.parametrize("size", SIZES)
def test_an_opened_profile_says_what_it_installs_and_what_it_leaves_out(lists_page, size):
  opened, expect = lists_page
  page, _ = opened_at(opened, size, "nereus")
  screen = page.locator(SCREEN_AT)
  expect(screen.locator(".nk-item-title")).to_contain_text("nereus")
  expect(screen.locator(".nk-facts dt")).to_have_text(["Profile", "Left out"])
  expect(screen.locator(".nk-facts dd")).to_have_text(["internal-developer-platform", "victoriametrics"])
  expect(screen.locator(".nk-about dt")).to_have_text(["Name", "Profile", "Left out", "Gateway API", "Istio", "Created"])
  expect(screen.locator(".nk-about dd")).to_have_text(["nereus", "internal-developer-platform", "victoriametrics", "v1.3.0", "1.26.2", re.compile("Nov 2, 2026")])
  elements = screen.locator(".nk-elements")
  expect(elements.nth(0).locator(".nk-element-name")).to_have_text(REEFS)
  expect(elements.nth(1).locator("li")).to_have_text(["prod-deploysdelivery · 7d"])
  expect(screen.locator(".nk-item-head .nk-notice")).to_be_hidden()
  expect(screen.locator(".nk-card-foot")).to_have_text([FIXED])
  # A step's message names a namespace, so no step shows.
  expect(screen).not_to_contain_text(re.compile("namespace|nereus-rooms", re.IGNORECASE), use_inner_text=True)
  deletes.shot(page, "profile", size)
  screen.locator(".nk-card-foot").scroll_into_view_if_needed()
  expect(screen.locator(".nk-card-foot")).to_be_in_viewport(ratio=1)
  deletes.shot(page, "profile-end", size)


def test_a_profile_that_leaves_nothing_out_and_has_no_gate_says_so(lists_page):
  opened, expect = lists_page
  page, _ = opened_at(opened, PHONE, "nereus", profile(profile="core", exclude=[], gates=[], reefs=[], ingress=None))
  screen = page.locator(SCREEN_AT)
  expect(screen.locator(".nk-facts dd")).to_have_text(["core", "Nothing"])
  expect(screen.locator(".nk-about dt")).to_have_text(["Name", "Profile", "Left out", "Created"])
  expect(screen.locator(".nk-card-foot")).to_have_text(["It installs no Reef.", "It installs no gate.", FIXED])
  in_portuguese(page)
  expect(screen.locator(".nk-facts dd")).to_have_text(["core", "Nada"])
  expect(screen.locator(".nk-card-foot")).to_have_text(["Não instala nenhum Reef.", "Não instala nenhum gate.", "O chart escreve o profile: nada aqui o altera."])


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("reason, message, word, palavra, tone", [
  ("Waiting", WAITS, "Waiting", "Esperando", "neutral"),
  ("Installing", INSTALLING, "Installing", "Instalando", "neutral"),
  ("ImageApplied", KEEPS, "Blocked", "Bloqueado", "error"),
  ("ImageMissing", LACKS, "Blocked", "Bloqueado", "error"),
  ("UnknownProfile", UNKNOWN, "Failed", "Falhou", "error"),
])
def test_a_profile_that_is_not_ready_says_why(lists_page, size, reason, message, word, palavra, tone):
  opened, expect = lists_page
  page, _ = opened_at(opened, size, "nereus", profile("False", reason, message, more=[BLOCKED] if reason == "ImageApplied" else []))
  screen = page.locator(SCREEN_AT)
  chip, notice = screen.locator(".nk-item-head .nk-state-chip"), screen.locator(".nk-item-head .nk-notice")
  expect(chip).to_have_text(word)
  expect(notice).to_be_visible()
  expect(notice).to_contain_text(message)
  expect(notice).to_have_attribute("data-tone", tone)
  deletes.shot(page, f"profile-{reason}", size)
  in_portuguese(page)
  expect(chip).to_have_text(palavra)


def test_a_changed_profile_is_not_ready_until_its_nereid_looks(lists_page):
  opened, expect = lists_page
  page, _ = opened_at(opened, DESKTOP, "nereus")
  chip = page.locator(f"{SCREEN_AT} .nk-item-head .nk-state-chip")
  expect(chip).to_have_text("Ready")
  changed = copy.deepcopy(READY)
  changed["metadata"]["generation"] = 2
  answers(page, 200, {"items": [changed]})
  expect(chip).to_have_text("Pending")


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("may", [True, False])
def test_nobody_gets_an_action(lists_page, size, may):
  """The chart alone writes a Profile: the API has no write for it."""
  opened, expect = lists_page
  page, asked = opened_at(opened, size, "nereus", may=may)
  screen = page.locator(SCREEN_AT)
  expect(screen.locator(".nk-facts dd").first).to_have_text("internal-developer-platform")
  expect(screen.locator('[data-act="delete"]')).to_have_count(0)
  for name in ("Create", "Edit", "Delete"):
    expect(screen.get_by_role("button", name=name)).to_have_count(0)
  expect(page.locator(".nk-fab:visible")).to_have_count(0)
  assert asked and {method for method, _ in asked} == {"GET"}


def test_the_command_is_the_one_that_reads_the_profile(lists_page):
  opened, expect = lists_page
  page, _ = opened_at(opened, DESKTOP, "nereus")
  page.locator(f'{SCREEN_AT} [data-act="cli"]').click()
  expect(page.locator("dialog[open] pre")).to_contain_text("nereus installation profile get nereus")


@pytest.mark.parametrize("size", SIZES)
def test_a_failed_read_says_so_and_who_is_no_administrator_is_told(lists_page, size):
  opened, expect = lists_page
  page, _ = opened_at(opened, size, answer=(503, {"error": {"code": "ReefMissing", "message": "no"}}))
  rows = page.locator(f"{SCREEN_AT} .nk-pane-rows")
  expect(rows.locator(".nk-empty-title")).to_have_text("The profiles could not be read")
  deletes.shot(page, "failed", size)
  page.route(f"**{ROUTE}", lambda route: route.fulfill(status=403, json=reefs.FORBIDDEN))
  rows.get_by_role("button", name="Retry").click()
  expect(rows.locator(".nk-empty-title")).to_have_text("You have no access to Profiles here.")
  deletes.shot(page, "refused", size)
  answers(page, 200, {"items": []})
  expect(rows).to_contain_text(EMPTY)
  answers(page, 200, {"items": [READY]})
  expect(deletes.rows(page)).to_have_text(["nereus"])


@pytest.mark.parametrize("size", [PHONE, SHORT])
def test_the_screen_in_portuguese(lists_page, size):
  opened, expect = lists_page
  page, _ = opened_at(opened, size, "nereus")
  in_portuguese(page)
  screen = page.locator(SCREEN_AT)
  expect(screen.locator(".nk-facts dt")).to_have_text(["Profile", "De fora"])
  expect(screen.locator(".nk-about dt")).to_have_text(["Nome", "Profile", "De fora", "Gateway API", "Istio", "Criação"])
  expect(screen.locator(".nk-item-head .nk-state-chip")).to_have_text("Pronto")
  deletes.shot(page, "profile-pt", size)
  answers(page, 200, {"items": []})
  expect(screen.locator(".nk-pane-rows")).to_contain_text("Um profile é o que esta instalação roda: os seus Reefs e as Nereids deles.")


def at_the_installation(opened, size, scheme="light", may=True):
  page, asked = opened_at(opened, size, scheme=scheme, may=may)
  page.evaluate("() => { location.hash = '#/installation/installations/nereus-local'; }")
  page.locator(f"{SCREEN_AT} .nk-item-title", has_text="nereus-local").wait_for()
  if may:
    # The tools' own list comes after the item.
    page.locator(f"{SCREEN_AT} .reef-tools .nk-setting-line", has_text="2 of 3 on").wait_for()
  return page, asked


@pytest.mark.parametrize("size", SIZES)
def test_the_installation_says_who_it_is_and_has_no_state(lists_page, size):
  """Spec alone: it would read Pending for good (ADR 0022, stateless)."""
  opened, expect = lists_page
  page, asked = at_the_installation(opened, size)
  screen = page.locator(SCREEN_AT)
  expect(screen.locator(".nk-facts dt")).to_have_text(["Alias", "Time zone", "Audit"])
  expect(screen.locator(".nk-facts dd")).to_have_text(["Acme platform", "America/Sao_Paulo", "On"])
  expect(screen.locator(".nk-about dt")).to_have_text(["Name", "Alias", "Id", "Address of the API", "People log in at", "Time zone", "Audit", "Created"])
  # publicUrl is not set.
  expect(screen.locator(".nk-about dd").nth(4)).to_have_text("None")
  expect(screen.locator(".nk-about a")).to_have_attribute("href", re.compile("^https://nereus.example.com/?$"))
  expect(screen.locator(".nk-state-chip")).to_have_count(0)
  expect(screen.locator(".nk-item-head .nk-notice")).to_be_hidden()
  expect(screen.locator(".nk-reef-unserved")).to_be_hidden()
  expect(screen.locator(".nk-card-foot")).to_have_text(["With no rule, a tool that only reads is on, and one that writes is off.", "The CLI changes the names given."])
  for name in ("Create", "Delete"):
    expect(screen.get_by_role("button", name=name)).to_have_count(0)
  assert {method for method, _ in asked} == {"GET"}
  deletes.shot(page, "installation", size)
  screen.locator('[data-act="cli"]:visible').first.click()
  expect(page.locator("dialog[open] pre")).to_contain_text("nereus installation get nereus-local")
  page.keyboard.press("Escape")
  in_portuguese(page)
  expect(screen.locator(".nk-facts dt")).to_have_text(["Alias", "Fuso horário", "Auditoria"])
  expect(screen.locator(".nk-facts dd").last).to_have_text("Ligada")


def test_an_installation_that_holds_a_state_shows_it(lists_page):
  """The kind has no state, but a gate's hold on the object or a delete under way is never hidden (ADR 0022)."""
  opened, expect = lists_page
  page, _ = at_the_installation(opened, DESKTOP)
  screen = page.locator(SCREEN_AT)
  expect(screen.locator(".nk-state-chip")).to_have_count(0)
  waits = "Waiting for one approval of gate change-installation."
  held = {"phase": "Pending", "conditions": [{"type": "Ready", "status": "False", "reason": "AwaitingApproval", "message": waits}]}
  for more, word in (({"status": held}, "Pending"), ({"metadata": {**INSTALLATION["metadata"], "deletionTimestamp": "2026-12-24T10:00:00Z"}, "status": held}, "Deleting")):
    page.unroute(f"**{INSTALLATIONS}")
    answer = {"items": [{**INSTALLATION, **more}]}
    page.route(f"**{INSTALLATIONS}", functools.partial(lambda answer, route: route.fulfill(status=200, json=answer), answer))
    page.evaluate("(at) => document.querySelector(at).refresh()", "nereus-reef-screen:not([hidden])")
    # In the list and in the item's header.
    expect(screen.locator(".nk-state-chip")).to_have_text([word, word])
    expect(screen.locator(".nk-item-head .nk-notice")).to_have_text(waits)


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("size", [PHONE, DESKTOP])
def test_the_installation_matches_its_baseline(lists_page, size, scheme):
  opened, _ = lists_page
  page, _ = at_the_installation(opened, size, scheme)
  baseline.matches(page, lists.name_of("reef-installation-identity", size, scheme))


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("size", [PHONE, DESKTOP])
@pytest.mark.parametrize("name", ["", "nereus"])
def test_the_screen_matches_its_baseline(lists_page, name, size, scheme):
  """The list with one that waits, which a desktop opens with its notice, and a Ready one opened."""
  opened, _ = lists_page
  page, _ = opened_at(opened, size, name, READY if name else profile("False", "Waiting", WAITS), scheme=scheme)
  baseline.matches(page, lists.name_of("reef-installation-item" if name else "reef-installation", size, scheme))
