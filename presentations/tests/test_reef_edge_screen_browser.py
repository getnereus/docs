"""The edge Reef's Domains, Zones and Routes in the real portal (#3740), drawn by static/reef-screen.js from the declaration this
repository ships (reefs/edge/screen.yaml), on a stand-in API: each list with its states, an opened one with its facts, why it is not
Ready and the Nereid that looks after it, and Delete; a Zone that Domains use is not deleted and names them; who may not delete sees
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
GIVEN, HAND = ["ada.ns.example.net", "bob.ns.example.net"], ["ns1.dns.example", "ns2.dns.example"]
UUID = "6ff42ae2-765d-4adf-8112-31c55c1551ef"
KINDS = {"domains": ("Domain", "godaddy"), "zones": ("Zone", "cloudflare"), "routes": ("Route", "cloudflare")}


def made(plural, name, created, spec, reason=None, message="", ready=False, **status):
  """An object as its Nereid writes it (controllers/godaddy/domains.py, controllers/cloudflare/zones.py and tunnel.py): no phase, a
  Ready that is True or False, and only the fields it had by then. No reason: not looked at yet."""
  kind, nereid = KINDS[plural]
  condition = {"type": "Ready", "status": "True" if ready else "False", "reason": reason, "message": message, "lastTransitionTime": created}
  return {"apiVersion": "edge.getnereus.dev/v1alpha1", "kind": kind, "metadata": {"name": name, "uid": f"uid-{name}", "creationTimestamp": created, "generation": 1},
          "spec": spec, "status": {"nereid": nereid, "observedGeneration": 1, "mandate": nereid, **status, "conditions": [condition]} if reason else {}}


CHANGING = f"GoDaddy took the nameservers {', '.join(GIVEN)} for example.org; it does not show them yet."
NO_ZONE = "The Zone shop.example does not exist: see 'nereus edge zone get shop.example'."
NOT_HELD = ("GoDaddy holds no domain old.example in the Mandate's account: GoDaddy answered HTTP 404 to GET /v1/domains/old.example: "
            "The given domain is not registered, or does not have a zone file.")
DOMAINS = [
  made("domains", "example.com", "2026-11-06T10:00:00Z", {"nameserversFrom": "zone/example.com", "mandate": "godaddy"}, "Delegated",
       f"GoDaddy delegates example.com to {', '.join(GIVEN)}.", ready=True, nameservers=GIVEN, expires="2027-08-30", delegated=True),
  made("domains", "example.net", "2026-11-20T10:00:00Z", {"nameservers": HAND, "mandate": "godaddy"}, "Delegated",
       f"GoDaddy delegates example.net to {', '.join(HAND)}.", ready=True, nameservers=HAND, expires="2027-02-11", delegated=True),
  made("domains", "example.org", "2026-12-22T10:00:00Z", {"nameserversFrom": "zone/example.org", "mandate": "godaddy"}, "Changing", CHANGING,
       nameservers=HAND, expires="2027-05-02", delegated=False),
  made("domains", "old.example", "2026-12-24T10:00:00Z", {"nameservers": HAND, "mandate": "godaddy"}, "NotAtRegistrar", NOT_HELD),
  made("domains", "shop.example", "2026-12-23T10:00:00Z", {"nameserversFrom": "zone/shop.example", "mandate": "godaddy"}, "WaitingForZone", NO_ZONE),
]
REFUSED = "Cloudflare's API: You have exceeded the limit for adding zones (1118), on POST /zones"
POINT = f"Point the registrar of example.org at {', '.join(GIVEN)}; Cloudflare checks the delegation on its own."
NO_TOKEN = ("The Mandate cloudflare has no API token to add the zone: nereus mandate apply cloudflare --reef edge --nereid cloudflare "
            "--param apiTokenSecret=edge/<secret>.")
ZONES = [
  made("zones", "example.com", "2026-11-05T10:00:00Z", {}, "Active", f"Cloudflare answers for example.com, at {', '.join(GIVEN)}.", ready=True,
       zoneId="0f1e2d3c4b5a69788796a5b4c3d2e1f0", nameservers=GIVEN),
  made("zones", "example.net", "2026-12-21T10:00:00Z", {}, "ProviderFailed", REFUSED),
  made("zones", "example.org", "2026-12-22T10:00:00Z", {}, "Pending", POINT, zoneId="a9b8c7d6e5f4031221304f5e6d7c8b9a", nameservers=GIVEN),
  made("zones", "new.example", "2026-12-24T10:00:00Z", {}, "WaitingForToken", NO_TOKEN),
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
ITEMS = {"domains": DOMAINS, "zones": ZONES, "routes": ROUTES}
NAMES = {plural: [each["metadata"]["name"] for each in items] for plural, items in ITEMS.items()}
STATES = {"domains": ["Ready", "Ready", "Changing", "Failed", "Waiting"], "zones": ["Ready", "Failed", "Pending", "Pending"],
          "routes": ["Failed", "Failed", "Ready", "Failed", "Ready", "Ready", "Pending"]}
METAS = {
  "domains": ["zone/example.com · expires 2027-08-30", "expires 2027-02-11", "zone/example.org · expires 2027-05-02", "Written by hand", "zone/shop.example"],
  "zones": [", ".join(GIVEN), "No nameservers yet", ", ".join(GIVEN), "No nameservers yet"],
  "routes": ["auth.example.com · authentication/realm", "blog.example.com", "docs.example.com", "docs.example.com", "portal.example.org · portal/web", "rooms.example.com · rooms/mcp", "wiki.example.com"],
}
ENTRY = {"name": "edge", "icon": "dns", "screen": SCREEN, "kinds": {
  plural: {"kind": kind, "owner": False, "served": True, "mandates": [{"name": nereid, "nereid": nereid, "default": True}]} for plural, (kind, nereid) in KINDS.items()}}
# A name and what the confirmation says of it, in English and in Portuguese.
KEPT = ("Nereus stops looking after example.com. The registrar keeps its nameservers: no address goes off the internet.",
        "O Nereus deixa de cuidar de example.com. O registrador mantém os nameservers: nenhum endereço sai da internet.")
FORGOTTEN = ("Nothing is deleted at its provider: no address goes off the internet. One a domain uses is not deleted.",
             "Nada é apagado no provedor: nenhum endereço sai da internet. Uma em uso por um domain não é apagada.")
ONLY_ITS_OWN = ("Only a DNS record Nereus made is deleted with it.", "Só o registro DNS criado pelo Nereus é apagado junto.")
OFF = ("After this, {} does not reach the platform. " + ONLY_ITS_OWN[0], "Depois disto, {} não chega à plataforma. " + ONLY_ITS_OWN[1])


class Api(deletes.Api):
  """The edge Reef's own routes on the stand-in of the delete's tests; reads is what a list answers when it is no list."""

  def __init__(self, page, may, held=None, stays=False):
    self.items, self.may, self.held, self.stays, self.reads = copy.deepcopy(ITEMS), may, held, stays, None
    self.asked, self.sent, self.waiting, self.hold = [], [], [], False
    page.route(f"**{deletes.CAN_I}", self.can_i)
    page.route(re.compile(r"/v1/edge/(domains|zones|routes)(/[^/?]+)?$"), self.answer)

  def can_i(self, route):
    """may: yes or no to all, or the one kind the person may delete."""
    if not isinstance(self.may, str):
      return super().can_i(route)
    self.asked.append(route.request.post_data_json)
    return route.fulfill(status=200, json={"allowed": self.asked[-1]["verb"] == "delete" and self.asked[-1]["kinds"] == self.may})

  def answer(self, route):
    plural, name = re.search(r"/v1/edge/(\w+)(?:/([^/?]+))?$", route.request.url).groups()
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


def test_the_menu_has_the_three_kinds_in_the_area_network(lists_page):
  opened, expect = lists_page
  page, _ = opened_at(opened, DESKTOP)
  page.evaluate("() => { location.hash = '#/status'; }")
  page.locator('#tabs button[data-area="network"]').click()
  kinds = page.locator("#menu-panel-network .menu-kinds", has=page.get_by_role("heading", name="Edge", exact=True))
  expect(kinds.locator(".menu-row .label")).to_have_text(["Domains", "Zones", "Routes"])
  deletes.shot(page, "menu", DESKTOP)
  kinds.locator(".menu-row", has_text="Zones").click()
  expect(page).to_have_url(re.compile("#/edge/zones"))
  expect(deletes.rows(page)).to_have_text(NAMES["zones"])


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
  ("domains/example.com", [("Delegated", "Yes"), ("Expires", "2027-08-30"), ("Nameservers from", "zone/example.com")],
   [("Nameservers from", "zone/example.com"), ("At the registrar", ", ".join(GIVEN)), ("Delegated", "Yes"), ("Expires", "2027-08-30"), ("Mandate", "godaddy")], "godaddy"),
  ("domains/example.net", [("Delegated", "Yes"), ("Expires", "2027-02-11"), ("Nameservers from", "Written by hand")],
   [("Nameservers from", "Written by hand"), ("Nameservers asked", ", ".join(HAND)), ("At the registrar", ", ".join(HAND)), ("Delegated", "Yes"), ("Expires", "2027-02-11"), ("Mandate", "godaddy")], "godaddy"),
  ("domains/example.org", [("Delegated", "No"), ("Expires", "2027-05-02"), ("Nameservers from", "zone/example.org")],
   [("Nameservers from", "zone/example.org"), ("At the registrar", ", ".join(HAND)), ("Delegated", "No"), ("Expires", "2027-05-02"), ("Mandate", "godaddy")], "godaddy"),
  ("domains/shop.example", [("Delegated", "Not known"), ("Expires", "Not known"), ("Nameservers from", "zone/shop.example")],
   [("Nameservers from", "zone/shop.example"), ("At the registrar", "Not known"), ("Delegated", "Not known"), ("Expires", "Not known"), ("Mandate", "godaddy")], "godaddy"),
  ("zones/example.com", [("Nameservers", ", ".join(GIVEN)), ("Zone id", "0f1e2d3c4b5a69788796a5b4c3d2e1f0"), ("Mandate", "cloudflare")],
   [("Nameservers", ", ".join(GIVEN)), ("Zone id", "0f1e2d3c4b5a69788796a5b4c3d2e1f0"), ("Mandate", "cloudflare")], "cloudflare"),
  ("zones/example.net", [("Nameservers", "No nameservers yet"), ("Zone id", "None yet"), ("Mandate", "cloudflare")],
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
  assert [each for each in about[1:] if each[0] not in ("Created", "State")] == fields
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
  ("domains/example.org", "neutral", f"Changing. {CHANGING}"),
  ("domains/shop.example", "neutral", f"WaitingForZone. {NO_ZONE}"),
  ("domains/old.example", "error", f"NotAtRegistrar. {NOT_HELD}"),
  ("zones/example.org", "neutral", f"Pending. {POINT}"),
  ("zones/new.example", "neutral", f"WaitingForToken. {NO_TOKEN}"),
  ("zones/example.net", "error", f"ProviderFailed. {REFUSED}"),
  ("routes/wiki", "neutral", f"Pending. {ROLLING}"),
  ("routes/auth", "error", f"NotPublished. {UNPUBLISHED}"),
  ("routes/blog", "error", f"Conflict. {FOREIGN}"),
  ("routes/docs-again", "error", f"Taken. {TAKEN}"),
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


# As the Nereids write them (controllers/godaddy/credentials.py, controllers/cloudflare/tunnel.py and tunnels_api.py).
WAITS = [
  ("domains/example.org", "WaitingForCredentials", "Waiting for GoDaddy's key and secret, secrets/secretbindings/godaddy-godaddy (Pending): "
   "see 'nereus secrets binding get godaddy-godaddy --namespace nereus-system-godaddy'."),
  ("domains/example.org", "MandateNotReady", "The Mandate godaddy names no credentialsSecret, the secret with GoDaddy's key and secret: "
   "nereus mandate apply godaddy --reef edge --nereid godaddy --param credentialsSecret=edge/<secret>."),
  ("zones/example.org", "MandateNotReady", "The API token of the Mandate cloudflare sees 2 accounts, so its account is unknown: add --param account=<id> to the Mandate "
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
  expect(notice).to_have_text(f"{reason}. {message}")
  expect(notice).to_have_attribute("data-tone", "neutral")
  expect(page.locator(f"{SCREEN_AT} .nk-item-head .nk-state-chip")).to_have_text("Pending")


def test_a_domain_with_other_nameservers_is_not_ready_until_its_nereid_looks(lists_page):
  opened, expect = lists_page
  page, stand = opened_at(opened, DESKTOP, "domains/example.net")
  chip = page.locator(f"{SCREEN_AT} .nk-item-head .nk-state-chip")
  expect(chip).to_have_text("Ready")
  changed = stand.named("domains", "example.net")
  changed["spec"]["nameservers"], changed["metadata"]["generation"] = GIVEN, 2
  read_again(page)
  expect(chip).to_have_text("Pending")
  changed["status"]["observedGeneration"] = 2
  read_again(page)
  expect(chip).to_have_text("Ready")


def test_who_may_delete_reads_why_a_zone_and_a_route_have_no_edit(lists_page):
  opened, expect = lists_page
  page, _ = opened_at(opened, DESKTOP, "zones/example.com")
  foot = page.locator(f"{SCREEN_AT} .nk-card-foot")
  expect(foot).to_have_text("A zone cannot change: delete it and create another.")
  page.evaluate("() => { location.hash = '#/edge/routes/docs'; }")
  expect(foot).to_have_text("A route cannot change: delete it and create another.")
  # Its nameservers can change: Edit comes with the forms.
  page.evaluate("() => { location.hash = '#/edge/domains/example.com'; }")
  expect(page.locator(f"{SCREEN_AT} .nk-item-title")).to_contain_text("example.com")
  expect(foot).to_have_count(0)


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("start, words", [
  ("domains/example.com", KEPT[0]), ("zones/example.org", FORGOTTEN[0]),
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
  # None of the three has an owner: asked at the instance, as the API asks it.
  assert stand.asked[-1] == {"verb": "delete", "reef": "edge", "kinds": plural}
  deletes.press(page)
  box = deletes.dialog_in(page, expect)
  expect(box.locator("h2")).to_have_text(f"Delete {name}?")
  expect(box.locator(".project-delete-text")).to_have_text(words)
  deletes.fits(page, expect, box)
  deletes.shot(page, f"delete-{plural}-{name}", size)
  deletes.confirm(page, name)
  expect(box).to_have_count(0)
  expect(page.locator(".nk-snack")).to_contain_text(f"{name} deleted")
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


def used_by(*domains, hidden=0):
  """What the API answers for a Zone in use (nereus.in_use, api/test_delete_in_use.py)."""
  status, body = deletes.in_use(*[f"edge/domain/{each}" for each in domains], hidden=hidden)
  body["error"].update(message=f"zone/example.com is used by {len(domains) + hidden} objects", fix="Change or delete them first: nereus edge domain apply <domain> --nameservers <ns1>,<ns2>")
  return status, body


@pytest.mark.parametrize("size", SIZES)
def test_a_zone_in_use_is_not_deleted_and_names_the_domains_which_open(lists_page, size):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, "zones/example.com", held=used_by("example.com", "shop.example.com", hidden=1))
  deletes.press(page)
  deletes.confirm(page, "example.com")
  box = deletes.dialog_in(page, expect, "held")
  expect(box.locator("h2")).to_have_text("example.com cannot be deleted yet")
  expect(box.locator(".project-delete-text")).to_have_text("These still use it: change or delete them first. 1 more is hidden from you.")
  expect(box.locator("li")).to_have_text(["domain/example.comEdge", "domain/shop.example.comEdge"])
  deletes.fits(page, expect, box)
  deletes.shot(page, "zone-in-use", size)
  box.locator("a").first.click()
  expect(box).to_have_count(0)
  expect(page).to_have_url(re.compile("#/edge/domains/example.com$"))
  expect(page.locator(f"{SCREEN_AT} .nk-facts dt").first).to_have_text("Delegated")
  assert stand.sent == ["zones/example.com"] and len(stand.items["zones"]) == len(ZONES)


@pytest.mark.parametrize("size", SIZES)
def test_a_zone_many_domains_use_names_the_first_ones_and_counts_the_others(lists_page, size):
  """The owner's Show more (2026-12-22) waits for the module, which counts what it does not draw."""
  opened, expect = lists_page
  page, _ = opened_at(opened, size, "zones/example.com", held=used_by(*[f"shop-{at:03}.example.com" for at in range(130)]))
  deletes.press(page)
  deletes.confirm(page, "example.com")
  box = deletes.dialog_in(page, expect, "held")
  expect(box.locator("li").first).to_have_text("domain/shop-000.example.comEdge")
  expect(box.locator("li").last).to_have_text("And 30 more.")
  deletes.fits(page, expect, box)
  deletes.shot(page, "zone-in-use-many", size)


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("held, words", [
  ((403, reefs.FORBIDDEN), "You may not delete example.com: ask an administrator."),
  # The API reads the Domains before it deletes a Zone, and refuses when it cannot.
  ((503, {"error": {"code": "Unavailable", "message": "could not read the domains that may use zone/example.com: raw words"}}), "The API could not check it: try again."),
  ("abort", "The API could not be reached: check the connection and try again."),
])
def test_a_delete_that_is_refused_says_why_and_the_zone_stays(lists_page, size, held, words):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, "zones/example.com", held=held)
  deletes.press(page)
  deletes.confirm(page, "example.com")
  box = page.locator(deletes.DIALOG)
  expect(box).to_contain_text(words)
  expect(box).not_to_contain_text("raw words")
  deletes.fits(page, expect, box)
  deletes.shot(page, f"refused-{held if isinstance(held, str) else held[0]}", size)
  box.locator('[data-act="cancel"]').click()
  expect(page.locator(f"{SCREEN_AT} .nk-item-title")).to_contain_text("example.com")
  assert len(stand.items["zones"]) == len(ZONES)


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("start", ["domains/example.com", "zones/example.com", "routes/docs"])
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
  page.evaluate("() => { location.hash = '#/edge/zones/example.com'; }")
  expect(page.locator(f"{SCREEN_AT} .nk-facts dt").first).to_have_text("Nameservers")
  page.wait_for_function("(at) => document.querySelector(at).dataset.canDelete === 'known'", arg="nereus-reef-screen:not([hidden])")
  assert stand.asked[-1]["kinds"] == "zones"
  expect(button).to_have_count(0)


EMPTY = {
  "domains": ("The domains could not be read", "Domains", "A domain keeps a registered domain pointed at its nameservers.", "Um domain mantém um domínio registrado apontado para os nameservers dele."),
  "zones": ("The zones could not be read", "Zones", "A zone holds a domain's DNS records at a provider.", "Uma zone guarda os registros DNS de um domínio em um provedor."),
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
  "domains/example.net": (["Pronto", "Pronto", "Mudando", "Falhou", "Aguardando"], ["zone/example.com · vence em 2027-08-30", "vence em 2027-02-11", "zone/example.org · vence em 2027-05-02", "Escritos à mão", "zone/shop.example"],
                          [("Delegado", "Sim"), ("Vence em", "2027-02-11"), ("Origem dos nameservers", "Escritos à mão")],
                          ["Origem dos nameservers", "Nameservers pedidos", "No registrador", "Delegado", "Vence em", "Mandate"], (KEPT[1].replace("example.com", "example.net"))),
  "domains/shop.example": (None, None, [("Delegado", "Não se sabe"), ("Vence em", "Não se sabe"), ("Origem dos nameservers", "zone/shop.example")],
                           ["Origem dos nameservers", "No registrador", "Delegado", "Vence em", "Mandate"], KEPT[1].replace("example.com", "shop.example")),
  "zones/example.net": (["Pronto", "Falhou", "Pendente", "Pendente"], [", ".join(GIVEN), "Ainda sem nameservers", ", ".join(GIVEN), "Ainda sem nameservers"],
                        [("Nameservers", "Ainda sem nameservers"), ("Id da zone", "Ainda não há"), ("Mandate", "cloudflare")], ["Nameservers", "Id da zone", "Mandate"], FORGOTTEN[1]),
  "routes/portal": (["Falhou", "Falhou", "Pronto", "Falhou", "Pronto", "Pronto", "Pendente"], METAS["routes"],
                    [("Endereço", "portal.example.org"), ("Endpoint", "portal/web"), ("Registro DNS", "Mantido fora do Nereus")],
                    ["Hostname", "Endereço", "Endpoint", "Publicado por", "Registro DNS", "Mandate"], OFF[1].format("portal.example.org")),
  "routes/docs": (None, None, [("Endereço", "docs.example.com"), ("Endpoint", "A entrada"), ("Registro DNS", "Mantido pelo Nereus")],
                  ["Hostname", "Endereço", "Endpoint", "Registro DNS", "Mandate"], OFF[1].format("docs.example.com")),
  "routes/docs-again": (None, None, [("Endereço", "Ainda não há"), ("Endpoint", "A entrada"), ("Registro DNS", "Ainda não há")],
                        ["Hostname", "Endereço", "Endpoint", "Registro DNS", "Mandate"], ONLY_ITS_OWN[1]),
}
FIXED = {"zones": "Uma zone não muda: apague e crie outra.", "routes": "Uma route não muda: apague e crie outra."}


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
  assert [label for label, _ in pairs(screen, ".nk-about")[1:] if label not in ("Criação", "Estado")] == fields
  expect(screen.locator(".nk-card-foot")).to_have_text([FIXED[plural]] if plural in FIXED else [])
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
