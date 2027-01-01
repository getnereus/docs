"""The edge Reef's Domains and Routes in the real portal (#3740), drawn by static/reef-screen.js from the declaration this
repository ships (reefs/edge/screen.yaml), on a stand-in API: each list with its states, an opened one with its facts, why it is not
Ready and the Nereid that looks after it, and Delete; who may not delete sees
none of it; a read that fails and a delete that is refused say why. What the module does for any Reef is held by
test_reef_screen_browser.py and test_reef_screen_delete_browser.py. At 390 x 844, 412 x 640 and 1440 x 900. NEREUS_UPDATE_BASELINES=1
writes the baselines again (docs/agent/decks.md); NEREUS_SHOTS=<folder> keeps a picture of each step. Skips when there is no browser."""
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
SCREEN = yaml.safe_load((REPO / "reefs" / "edge" / "screen.yaml").read_text().replace("API_GROUP", "core.example.com"))["spec"]["screen"]
SCREEN_AT = "nereus-reef-screen:visible"
GIVEN = ["ada.ns.example.net", "bob.ns.example.net"]
UUID = "6ff42ae2-765d-4adf-8112-31c55c1551ef"
KINDS = {"domains": ("Domain", "cloudflare"), "routes": ("Route", "cloudflare")}


def made(plural, name, created, spec, reason=None, message="", ready=False, **status):
  """An object as its Nereid writes it (controllers/cloudflare/domains.py and tunnel.py): no phase, a
  Ready that is True or False, and only the fields it had by then. No reason: not looked at yet."""
  kind, nereid = KINDS[plural]
  condition = {"type": "Ready", "status": "True" if ready else "False", "reason": reason, "message": message, "lastTransitionTime": created}
  return {"apiVersion": "edge.getnereus.dev/v1alpha1", "kind": kind, "metadata": {"name": name, "uid": f"uid-{name}", "creationTimestamp": created, "generation": 1},
          "spec": spec, "status": {"nereid": nereid, "observedGeneration": 1, "mandate": nereid, **status, "conditions": [condition]} if reason else {}}


REFUSED = "Cloudflare's API: You have exceeded the limit for adding zones (1118), on POST /zones"
POINT = f"Point the registrar of example.org at {', '.join(GIVEN)}; Cloudflare checks the delegation on its own."
NO_TOKEN = ("The Mandate cloudflare has no API token to add the zone: nereus mandate apply cloudflare --reef edge --nereid cloudflare "
            "--param apiTokenSecret=edge/<secret>.")
DOMAINS = [
  made("domains", "example.com", "2026-11-05T10:00:00Z", {}, "Active", f"Cloudflare answers for example.com, at {', '.join(GIVEN)}.", ready=True,
       zoneId="0f1e2d3c4b5a69788796a5b4c3d2e1f0", nameservers=GIVEN),
  made("domains", "example.net", "2026-12-21T10:00:00Z", {}, "ProviderFailed", REFUSED),
  made("domains", "example.org", "2026-12-22T10:00:00Z", {}, "Pending", POINT, zoneId="a9b8c7d6e5f4031221304f5e6d7c8b9a", nameservers=GIVEN),
  made("domains", "new.example", "2026-12-24T10:00:00Z", {}, "WaitingForToken", NO_TOKEN),
]
CARRIED = "The tunnel carries {} to the entrance; {}."
OWN, OUTSIDE = f"its CNAME points at the tunnel ({UUID}.cfargotunnel.com)", "its DNS record is managed outside Nereus (a CNAME to <tunnel UUID>.cfargotunnel.com)"
UNPUBLISHED = "authentication/realm is not published: nereus nereid apply keycloak --reef authentication --publish realm"
TAKEN = "edge/routes/docs holds docs.example.com already: one Route per hostname."
FOREIGN = "A blog.example.com at Cloudflare is not this Route's: Nereus leaves it as it is; delete it there to let the Route take blog.example.com."
ROLLING = "The tunnel is rolling out with wiki.example.com."
ROUTES = [
  made("routes", "auth", "2026-12-20T10:00:00Z", {"hostname": "auth.example.com", "endpoint": "authentication/realm"}, "NotPublished", UNPUBLISHED),
  made("routes", "blog", "2026-12-21T10:00:00Z", {"hostname": "blog.example.com"}, "Conflict", FOREIGN, url="https://blog.example.com", dns="managed"),
  made("routes", "docs", "2026-11-07T10:00:00Z", {"hostname": "docs.example.com"}, "Routed", CARRIED.format("docs.example.com", OWN), ready=True,
       url="https://docs.example.com", dns="managed"),
  made("routes", "docs-again", "2026-12-19T10:00:00Z", {"hostname": "docs.example.com"}, "Taken", TAKEN),
  made("routes", "portal", "2026-12-02T10:00:00Z", {"hostname": "portal.example.org", "endpoint": "portal/web"}, "Routed", CARRIED.format("portal.example.org", OUTSIDE),
       ready=True, endpointNereid="nereus-portal", url="https://portal.example.org", dns="external"),
  made("routes", "rooms", "2026-11-18T10:00:00Z", {"hostname": "rooms.example.com", "endpoint": "rooms/mcp"}, "Routed", CARRIED.format("rooms.example.com", OWN),
       ready=True, endpointNereid="triton", url="https://rooms.example.com", dns="managed"),
  made("routes", "wiki", "2026-12-24T10:00:00Z", {"hostname": "wiki.example.com"}, "Pending", ROLLING, url="https://wiki.example.com", dns="managed"),
]
ITEMS = {"domains": DOMAINS, "routes": ROUTES}
NAMES = {plural: [each["metadata"]["name"] for each in items] for plural, items in ITEMS.items()}
STATES = {"domains": ["Ready", "Failed", "Pending", "Pending"],
          "routes": ["Failed", "Failed", "Ready", "Failed", "Ready", "Ready", "Pending"]}
METAS = {
  "domains": [", ".join(GIVEN), "No nameservers yet", ", ".join(GIVEN), "No nameservers yet"],
  "routes": ["auth.example.com · authentication/realm", "blog.example.com", "docs.example.com", "docs.example.com", "portal.example.org · portal/web", "rooms.example.com · rooms/mcp", "wiki.example.com"],
}
ENTRY = {"name": "edge", "icon": "dns", "screen": SCREEN, "kinds": {
  plural: {"kind": kind, "owner": False, "served": True, "mandates": [{"name": nereid, "nereid": nereid, "default": True}]} for plural, (kind, nereid) in KINDS.items()}}
# A name and what the confirmation says of it, in English and in Portuguese.
FORGOTTEN = ("Nereus stops looking after {}. Nothing is deleted at its DNS provider: no address goes off the internet.",
             "O Nereus deixa de cuidar de {}. Nada é apagado no provedor de DNS: nenhum endereço sai da internet.")
ONLY_ITS_OWN = ("Only a DNS record Nereus made is deleted with it.", "Só o registro DNS criado pelo Nereus é apagado junto.")
OFF = ("After this, {} does not reach the platform. " + ONLY_ITS_OWN[0], "Depois disto, {} não chega à plataforma. " + ONLY_ITS_OWN[1])


class Api(deletes.Api):
  """The edge Reef's own routes on the stand-in of the delete's tests; reads is what a list answers when it is no list."""

  def __init__(self, page, may, held=None, stays=False):
    self.items, self.may, self.held, self.stays, self.reads = copy.deepcopy(ITEMS), may, held, stays, None
    self.asked, self.sent, self.waiting, self.hold = [], [], [], False
    page.route(f"**{deletes.CAN_I}", self.can_i)
    page.route(re.compile(r"/v1/edge/(domains|routes)(/[^/?]+)?(\?create=true)?$"), self.answer)

  def can_i(self, route):
    """may: yes or no to all, or the one kind the person may delete."""
    if not isinstance(self.may, str):
      return super().can_i(route)
    self.asked.append(route.request.post_data_json)
    return route.fulfill(status=200, json={"allowed": self.asked[-1]["verb"] == "delete" and self.asked[-1]["kinds"] == self.may})

  def answer(self, route):
    plural, name = re.search(r"/v1/edge/(\w+)(?:/([^/?]+))?(?:\?create=true)?$", route.request.url).groups()
    if route.request.method == "DELETE":
      self.sent.append(f"{plural}/{name}")
      self.deleted(route, plural, name)
    elif self.reads:
      route.fulfill(status=self.reads[0], json=self.reads[1])
    else:
      route.fulfill(status=200, json={"items": self.items[plural]})


def opened_at(opened, size, start="domains", may=True, scheme="light", reads=None, **api):
  """start: a kind, or a kind and a name, domains/example.com."""
  answers = reefs.api(more=(ENTRY,))
  screens = answers["/v1/screens"][1]
  # The stand-in's own edge Reef has no screen: this one takes its place.
  screens["reefs"] = [each for each in screens["reefs"] if each["name"] != "edge" or each is ENTRY]
  page = opened(size, scheme, api={**answers, **{f"/v1/edge/{plural}": (200, {"items": items}) for plural, items in ITEMS.items()}})
  page.locator('#tabs [data-tab="edge"]').wait_for(state="attached")
  stand = Api(page, may, **api)
  stand.reads = reads
  page.evaluate("(hash) => { location.hash = hash; }", f"#/edge/{start}")
  page.locator(f"{SCREEN_AT} .nk-split:not([data-loading])").wait_for()
  if "/" in start:
    page.locator(f'{SCREEN_AT}[data-can-delete="known"]').wait_for(timeout=8000)
  return page, stand


def read_again(page):
  page.evaluate("(at) => document.querySelector(at).refresh()", "nereus-reef-screen:not([hidden])")


def in_portuguese(page):
  page.evaluate("() => { for (const each of document.querySelectorAll('nereus-reef-screen')) each.lang = 'pt-BR'; }")


def colour(chip):
  return chip.evaluate("(node) => getComputedStyle(node).color")


def pairs(screen, at):
  """The labels and the values of a list of facts, once both are there."""
  return list(zip(screen.locator(f"{at} dt").all_inner_texts(), screen.locator(f"{at} dd").all_inner_texts(), strict=True))


def test_the_menu_has_the_two_kinds_in_the_area_network(lists_page):
  opened, expect = lists_page
  page, _ = opened_at(opened, DESKTOP)
  page.evaluate("() => { location.hash = '#/status'; }")
  expect(page.locator("#status")).to_be_visible()
  # One area at a time (#4374): Status expanded its own (#4851).
  page.locator('#tabs button[data-area="network"]').click()
  expect(page.locator('#tabs button[data-area="network"]')).to_have_attribute("aria-expanded", "true")
  kinds = page.locator("#menu-panel-network .menu-kinds", has=page.get_by_role("heading", name="Edge", exact=True))
  expect(kinds.locator(".menu-row .label")).to_have_text(["Domains", "Routes"])
  deletes.shot(page, "menu", DESKTOP)
  kinds.locator(".menu-row", has_text="Domains").click()
  expect(page).to_have_url(re.compile("#/edge/domains"))
  expect(deletes.rows(page)).to_have_text(NAMES["domains"])


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("plural", list(ITEMS))
def test_each_kind_is_listed_with_its_states_and_what_tells_one_from_another(lists_page, size, plural):
  opened, expect = lists_page
  page, _ = opened_at(opened, size, plural)
  screen = page.locator(SCREEN_AT)
  expect(deletes.rows(page)).to_have_text(NAMES[plural])
  chips = screen.locator(".nk-pane-row .nk-state-chip")
  expect(chips).to_have_text(STATES[plural])
  expect(screen.locator(".nk-pane-row-meta")).to_have_text(METAS[plural])
  # What waits has the tone of what is on its way, never a failure's.
  tones = dict(zip(STATES[plural], (colour(chip) for chip in chips.all()), strict=True))
  waits = {tones[word] for word in tones if word not in ("Ready", "Failed")}
  assert len({tones["Ready"], tones["Failed"], *waits}) == 3 and len(waits) == 1
  deletes.shot(page, plural, size)


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("start, facts, fields, nereid", [
  ("domains/example.com", [("Nameservers", ", ".join(GIVEN)), ("Zone id", "0f1e2d3c4b5a69788796a5b4c3d2e1f0"), ("Mandate", "cloudflare")],
   [("Nameservers", ", ".join(GIVEN)), ("Zone id", "0f1e2d3c4b5a69788796a5b4c3d2e1f0"), ("Mandate", "cloudflare")], "cloudflare"),
  ("domains/example.net", [("Nameservers", "No nameservers yet"), ("Zone id", "None yet"), ("Mandate", "cloudflare")],
   [("Nameservers", "No nameservers yet"), ("Zone id", "None yet"), ("Mandate", "cloudflare")], "cloudflare"),
  ("routes/docs", [("Address", "docs.example.com"), ("Endpoint", "The entrance"), ("DNS record", "Kept by Nereus")],
   [("Hostname", "docs.example.com"), ("Address", "https://docs.example.com"), ("Endpoint", "The entrance"), ("DNS record", "Kept by Nereus"), ("Mandate", "cloudflare")], "cloudflare"),
  ("routes/portal", [("Address", "portal.example.org"), ("Endpoint", "portal/web"), ("DNS record", "Kept outside Nereus")],
   [("Hostname", "portal.example.org"), ("Address", "https://portal.example.org"), ("Endpoint", "portal/web"), ("Published by", "nereus-portal"), ("DNS record", "Kept outside Nereus"), ("Mandate", "cloudflare")], "cloudflare"),
  ("routes/docs-again", [("Address", "None yet"), ("Endpoint", "The entrance"), ("DNS record", "None yet")],
   [("Hostname", "docs.example.com"), ("Address", "None yet"), ("Endpoint", "The entrance"), ("DNS record", "None yet"), ("Mandate", "cloudflare")], "cloudflare"),
])
def test_an_opened_one_says_its_facts_and_the_nereid_that_looks_after_it(lists_page, size, start, facts, fields, nereid):
  opened, expect = lists_page
  page, _ = opened_at(opened, size, start)
  screen, name = page.locator(SCREEN_AT), start.split("/")[1]
  expect(screen.locator(".nk-item-title")).to_contain_text(name)
  assert pairs(screen, ".nk-facts") == facts
  about = pairs(screen, ".nk-about")
  assert about[0] == ("Name", name)
  assert [each for each in about[1:] if each[0] != "Created"] == fields
  expect(screen.locator(".nk-subjects-side .nk-row")).to_have_text([f"{nereid}The Nereid that looks after it"])
  expect(screen.locator(".nk-subjects-side a.nk-row")).to_have_attribute("href", f"#/nereids/edge/{nereid}")
  deletes.shot(page, start.replace("/", "-"), size)
  screen.locator(".nk-subjects-side .nk-row").last.scroll_into_view_if_needed()
  deletes.shot(page, f"{start.replace('/', '-')}-end", size)


def test_the_address_of_a_route_opens_it_and_nothing_else_does(lists_page):
  opened, expect = lists_page
  page, _ = opened_at(opened, DESKTOP, "routes/docs")
  link = page.locator(f"{SCREEN_AT} .nk-about a")
  expect(link).to_have_count(1)
  expect(link).to_have_attribute("href", "https://docs.example.com/")


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("start, tone, words", [
  ("domains/example.org", "neutral", POINT),
  ("domains/new.example", "neutral", NO_TOKEN),
  ("domains/example.net", "error", REFUSED),
  ("routes/wiki", "neutral", ROLLING),
  ("routes/auth", "error", UNPUBLISHED),
  ("routes/blog", "error", FOREIGN),
  ("routes/docs-again", "error", TAKEN),
])
def test_one_that_is_not_ready_says_why(lists_page, size, start, tone, words):
  opened, expect = lists_page
  page, _ = opened_at(opened, size, start)
  plural, name = start.split("/")
  notice = page.locator(f"{SCREEN_AT} .nk-item-head .nk-notice")
  expect(notice).to_be_visible()
  expect(notice).to_have_text(words)
  expect(notice).to_have_attribute("data-tone", tone)
  expect(page.locator(f"{SCREEN_AT} .nk-item-head .nk-state-chip")).to_have_text(STATES[plural][NAMES[plural].index(name)])
  deletes.shot(page, f"why-{plural}-{name}", size)


# As the Nereids write them (controllers/cloudflare/tunnel.py and tunnels_api.py).
WAITS = [
  ("domains/example.org", "MandateNotReady", "The API token of the Mandate cloudflare sees 2 accounts, so its account is unknown: add --param account=<id> to the Mandate "
   "(nereus mandate apply cloudflare ...), or give the token Account Settings:Read."),
  ("routes/wiki", "WaitingForToken", "Waiting for the API token, secrets/secretbindings/cloudflared-cloudflare (Pending): "
   "see 'nereus secrets binding get cloudflared-cloudflare --namespace nereus-system-cloudflare'."),
  ("routes/wiki", "MandateNotReady", "Waiting for the tunnel's credentials, secrets/secretbindings/cloudflared-cloudflare (Pending): "
   "see 'nereus secrets binding get cloudflared-cloudflare --namespace nereus-system'."),
]


@pytest.mark.parametrize("start, reason, message", WAITS)
def test_one_that_waits_for_its_mandate_is_no_failure(lists_page, start, reason, message):
  opened, expect = lists_page
  page, stand = opened_at(opened, DESKTOP, start)
  plural, name = start.split("/")
  stand.named(plural, name)["status"]["conditions"][0].update(reason=reason, message=message)
  read_again(page)
  notice = page.locator(f"{SCREEN_AT} .nk-item-head .nk-notice")
  expect(notice).to_have_text(message)
  expect(notice).to_have_attribute("data-tone", "neutral")
  expect(page.locator(f"{SCREEN_AT} .nk-item-head .nk-state-chip")).to_have_text("Pending")


def test_who_may_delete_reads_why_a_domain_and_a_route_have_no_edit(lists_page):
  opened, expect = lists_page
  page, _ = opened_at(opened, DESKTOP, "domains/example.com")
  foot = page.locator(f"{SCREEN_AT} .nk-card-foot")
  expect(foot).to_have_text("A domain cannot change: delete it and create another.")
  page.evaluate("() => { location.hash = '#/edge/routes/docs'; }")
  expect(foot).to_have_text("A route cannot change: delete it and create another.")


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("start, words", [
  ("domains/example.org", FORGOTTEN[0].format("example.org")),
  ("routes/docs", OFF[0].format("docs.example.com")), ("routes/portal", OFF[0].format("portal.example.org")),
  # It never answered: its hostname is another record's at the provider.
  ("routes/blog", OFF[0].format("blog.example.com")),
  # Its hostname is another Route's, which goes on: it names no address.
  ("routes/docs-again", ONLY_ITS_OWN[0]),
])
def test_delete_says_what_goes_and_what_stays(lists_page, size, start, words):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, start)
  plural, name = start.split("/")
  # Neither has an owner: asked at the instance, as the API asks it.
  assert stand.asked[-1] == {"verb": "delete", "reef": "edge", "kinds": plural}
  deletes.press(page)
  box = deletes.dialog_in(page, expect)
  expect(box.locator("h2")).to_have_text(f"Delete {name}?")
  expect(box.locator(".project-delete-text")).to_have_text(words)
  deletes.fits(page, expect, box)
  deletes.shot(page, f"delete-{plural}-{name}", size)
  deletes.confirm(page, name)
  expect(box).to_have_count(0)
  expect(page.locator(".nk-outcome-said")).to_have_text(f"{name} deleted")
  expect(deletes.rows(page)).to_have_text([each for each in NAMES[plural] if each != name])
  assert stand.sent == [start]


@pytest.mark.parametrize("size", [PHONE, SHORT])
def test_the_delete_of_a_long_address_keeps_its_buttons_in_view(lists_page, size):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, "routes/docs")
  hostname = "a-very-long-label-of-a-team.another-long-label-of-a-department.example.com"
  route = stand.named("routes", "docs")
  route["spec"]["hostname"], route["status"]["url"] = hostname, f"https://{hostname}"
  read_again(page)
  expect(page.locator(f"{SCREEN_AT} .nk-facts dd").first).to_have_text(hostname)
  deletes.press(page)
  box = deletes.dialog_in(page, expect)
  expect(box).to_contain_text(hostname)
  deletes.fits(page, expect, box)
  deletes.shot(page, "delete-long", size)


def test_a_deleted_route_is_deleting_until_its_nereid_let_it_go(lists_page):
  opened, expect = lists_page
  page, stand = opened_at(opened, DESKTOP, "routes/docs", stays=True)
  deletes.press(page)
  deletes.confirm(page, "docs")
  expect(page.locator(deletes.DIALOG)).to_have_count(0)
  expect(page.locator(f"{SCREEN_AT} .nk-item-head .nk-state-chip")).to_have_text("Deleting")
  expect(page.locator(f'{SCREEN_AT} [data-act="delete"]')).to_have_count(0)
  assert stand.sent == ["routes/docs"]


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("held, words", [
  ((403, reefs.FORBIDDEN), "You may not delete example.com: ask an administrator."),
  ((503, {"error": {"code": "Unavailable", "message": "could not delete domain/example.com: raw words"}}), "The API failed before it confirmed."),
  ("abort", "The connection dropped before the API answered."),
])
def test_a_delete_that_is_refused_says_why_and_the_domain_stays(lists_page, size, held, words):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, "domains/example.com", held=held)
  deletes.press(page)
  deletes.confirm(page, "example.com")
  box = page.locator(deletes.DIALOG)
  panel = deletes.refusal(page, expect, "example.com", held, words)
  deletes.shot(page, f"refused-{held if isinstance(held, str) else held[0]}", size)
  deletes.go_back(expect, panel)
  box.locator('[data-act="cancel"]').click()
  expect(page.locator(f"{SCREEN_AT} .nk-item-title")).to_contain_text("example.com")
  assert len(stand.items["domains"]) == len(DOMAINS)


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("start", ["domains/example.com", "routes/docs"])
def test_who_may_not_delete_reads_it_all_and_sees_no_action(lists_page, size, start):
  """Create and Edit come with the forms, so nobody sees them."""
  opened, expect = lists_page
  page, stand = opened_at(opened, size, start, may=False)
  screen = page.locator(SCREEN_AT)
  expect(screen.locator(".nk-facts dd")).to_have_count(3)
  expect(screen.locator('[data-act="delete"]')).to_have_count(0)
  for name in ("Create", "Edit"):
    expect(screen.get_by_role("button", name=name)).to_have_count(0)
  expect(page.locator(".nk-fab:visible")).to_have_count(0)
  expect(screen.locator(".nk-card-foot")).to_have_count(0)
  assert stand.asked and stand.sent == []


def test_the_right_on_one_kind_gives_delete_on_that_kind_alone(lists_page):
  opened, expect = lists_page
  page, stand = opened_at(opened, DESKTOP, "routes/docs", may="routes")
  button = page.locator(f'{SCREEN_AT} .nk-item-bar [data-act="delete"]')
  expect(button).to_have_count(1)
  page.evaluate("() => { location.hash = '#/edge/domains/example.com'; }")
  expect(page.locator(f"{SCREEN_AT} .nk-facts dt").first).to_have_text("Nameservers")
  page.wait_for_function("(at) => document.querySelector(at).dataset.canDelete === 'known'", arg="nereus-reef-screen:not([hidden])")
  assert stand.asked[-1]["kinds"] == "domains"
  expect(button).to_have_count(0)


EMPTY = {
  "domains": ("The domains could not be read", "Domains", "A domain here is managed by a DNS provider for the platform.", "Um domínio aqui é administrado por um provedor de DNS para a plataforma."),
  "routes": ("The routes could not be read", "Routes", "A route gives the platform one public address.", "Uma route dá à plataforma um endereço público."),
}


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("plural", list(EMPTY))
def test_a_failed_read_says_so_and_who_may_not_list_is_told(lists_page, size, plural):
  opened, expect = lists_page
  failed, title, empty, vazio = EMPTY[plural]
  page, stand = opened_at(opened, size, plural, reads=(503, {"error": {"code": "ReefMissing", "message": "no"}}))
  rows = page.locator(f"{SCREEN_AT} .nk-pane-rows")
  expect(rows.locator(".nk-empty-title")).to_have_text(failed)
  deletes.shot(page, f"failed-{plural}", size)
  stand.reads = (403, reefs.FORBIDDEN)
  rows.get_by_role("button", name="Retry").click()
  expect(rows.locator(".nk-empty-title")).to_have_text(f"You have no access to {title} here.")
  stand.reads = (200, {"items": []})
  read_again(page)
  expect(rows).to_contain_text(empty)
  deletes.shot(page, f"empty-{plural}", size)
  in_portuguese(page)
  expect(rows).to_contain_text(vazio)
  stand.reads = None
  read_again(page)
  expect(deletes.rows(page)).to_have_count(len(NAMES[plural]))


PORTUGUESE = {
  "domains/example.net": (["Pronto", "Falhou", "Pendente", "Pendente"], [", ".join(GIVEN), "Ainda sem nameservers", ", ".join(GIVEN), "Ainda sem nameservers"],
                        [("Nameservers", "Ainda sem nameservers"), ("Id da zone", "Ainda não há"), ("Mandate", "cloudflare")], ["Nameservers", "Id da zone", "Mandate"], FORGOTTEN[1].format("example.net")),
  "routes/portal": (["Falhou", "Falhou", "Pronto", "Falhou", "Pronto", "Pronto", "Pendente"], METAS["routes"],
                    [("Endereço", "portal.example.org"), ("Endpoint", "portal/web"), ("Registro DNS", "Mantido fora do Nereus")],
                    ["Hostname", "Endereço", "Endpoint", "Publicado por", "Registro DNS", "Mandate"], OFF[1].format("portal.example.org")),
  "routes/docs": (None, None, [("Endereço", "docs.example.com"), ("Endpoint", "A entrada"), ("Registro DNS", "Mantido pelo Nereus")],
                  ["Hostname", "Endereço", "Endpoint", "Registro DNS", "Mandate"], OFF[1].format("docs.example.com")),
  "routes/docs-again": (None, None, [("Endereço", "Ainda não há"), ("Endpoint", "A entrada"), ("Registro DNS", "Ainda não há")],
                        ["Hostname", "Endereço", "Endpoint", "Registro DNS", "Mandate"], ONLY_ITS_OWN[1]),
}
FIXED = {"domains": "Um domínio não muda: apague e crie outro.", "routes": "Uma route não muda: apague e crie outra."}


@pytest.mark.parametrize("size", [PHONE, SHORT])
@pytest.mark.parametrize("start", list(PORTUGUESE))
def test_the_screen_in_portuguese(lists_page, size, start):
  opened, expect = lists_page
  page, _ = opened_at(opened, size, start)
  in_portuguese(page)
  states, metas, facts, fields, words = PORTUGUESE[start]
  screen, (plural, name) = page.locator(SCREEN_AT), start.split("/")
  expect(screen.locator(".nk-about dt").first).to_have_text("Nome")
  if states:
    expect(screen.locator(".nk-pane-row .nk-state-chip")).to_have_text(states)
    expect(screen.locator(".nk-pane-row-meta")).to_have_text(metas)
  assert pairs(screen, ".nk-facts") == facts
  assert [label for label, _ in pairs(screen, ".nk-about")[1:] if label != "Criação"] == fields
  expect(screen.locator(".nk-card-foot")).to_have_text(FIXED[plural])
  deletes.shot(page, f"pt-{plural}-{name}", size)
  deletes.press(page)
  box = deletes.dialog_in(page, expect)
  expect(box.locator(".project-delete-text")).to_have_text(words)
  deletes.fits(page, expect, box)
  deletes.shot(page, f"pt-delete-{plural}-{name}", size)


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("size", [PHONE, DESKTOP])
@pytest.mark.parametrize("start", ["domains", "routes/portal"])
def test_the_screen_matches_its_baseline(lists_page, start, size, scheme):
  """The Domains, which on a desktop open their first, and a Route with every field it can have."""
  opened, _ = lists_page
  page, _ = opened_at(opened, size, start, scheme=scheme)
  baseline.matches(page, lists.name_of("reef-edge-item" if "/" in start else "reef-edge", size, scheme))
