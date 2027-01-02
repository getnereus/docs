"""The Home's cards Notices, Audit and Shortcuts (#4854, home.js, home-audit.js and home-shortcuts.js; the approved mockup
docs/specs/portal-pattern/home.html), in the real portal on a stand-in API: the person's own notices and where each leads, a hostile
address, the last changes of a trail longer than a page, a person who may not read it, a source that failed, the places chosen,
moved, taken off and brought back, and one whose target is gone. Their pictures are here too (NEREUS_UPDATE_BASELINES=1 writes them
again, docs/agent/decks.md). NEREUS_SHOTS=<folder> keeps a picture of each state. Skips when there is no browser."""
import importlib.machinery
import importlib.util
import json
import pathlib
import re
import threading
import urllib.parse

import pytest

HERE = pathlib.Path(__file__).resolve().parent
loader = importlib.machinery.SourceFileLoader("portal_home_arrange", str(HERE / "test_portal_home_arrange_browser.py"))
arrange = importlib.util.module_from_spec(importlib.util.spec_from_loader("portal_home_arrange", loader))
loader.exec_module(arrange)
loader = importlib.machinery.SourceFileLoader("phone_sheets", str(HERE / "test_phone_sheets_browser.py"))
sheets = importlib.util.module_from_spec(importlib.util.spec_from_loader("phone_sheets", loader))
loader.exec_module(sheets)
home, navigation, baseline = arrange.home, arrange.navigation, arrange.baseline
portal_page, still_page = home.portal_page, home.still_page

ACME = "org-acme"
PERSON = {**navigation.ANA, "user": "ana", "organizations": [{"id": ACME, "name": "acme", "teams": []}]}
MEMBER = {**navigation.BRUNO, "user": "bruno", "organizations": PERSON["organizations"]}
NOTICES, TRAIL, USERS, ROOMS, PROJECTS = "/v1/notifications/notifications", "/v1/audit/trails/default/entries", "/v1/core/users", "/v1/rooms/rooms", "/v1/tenancy/projects"
ISSUER = "https://auth.example.com/realms/nereus"
KEY = f"nereus.shortcuts.ana.{ACME}"
DOWN, REFUSED = home.DOWN, (403, {"error": {"code": "Forbidden", "message": "only nereus-admins read the trail"}})
CARD = '.nk-group-card[data-item="w:portal/shortcuts"]'


def notice(name, at, to="ana", **spec):
  return {"metadata": {"name": name, "creationTimestamp": at}, "spec": {"to": f"user/{to}", "text": "", "kind": "note", **spec}}


class Mine:
  """GET /v1/notifications/notifications as an administrator is answered: everybody's, or one User's with ?to=. {here} in a url is
  the portal's own address."""

  def __init__(self, *items):
    self.items, self.here, self.asked = items, "", []

  def __call__(self, path):
    self.asked.append(path)
    to = urllib.parse.parse_qs(urllib.parse.urlsplit(path).query).get("to", [None])[0]
    found = [each for each in self.items if to is None or each["spec"]["to"] == to]
    return 200, "application/json", json.dumps({"items": found}).replace("{here}", self.here).encode()


def change(kind, verb, name, at, subject="u-bea", outcome="written"):
  reef, kind = kind.split("/")
  return {"specversion": "1.0", "id": f"{name}-{verb}", "source": f"//~api.getnereus.dev/{reef}/core-1", "type": f"dev.getnereus.{reef}.{kind}.{verb}.v1", "time": at,
          "actor": f"user:{subject}", "data": {"name": name, "outcome": outcome, "actor": {"type": "person", "issuer": ISSUER, "subject": subject}}}


class Trail:
  """GET /v1/audit/trails/default/entries: the lines after a sequence, the oldest first, at most limit, the last sequence in a header.
  events, by the sequence of the entry that carries it; every other entry is an Environment created."""

  def __init__(self, length, events):
    self.length, self.events, self.asked = length, events, []
    self.broken, self.open = set(), threading.Event()
    self.open.set()

  def line(self, sequence):
    if sequence in self.broken:
      return "{not json"
    event = self.events.get(sequence) or change("environment/environment", "created", f"env-{sequence}", "2026-12-30T12:00:00Z")
    reef, kind = event["type"].split(".")[2:4]
    came = {"source": event["source"], "id": event["id"], "subject": f"queues.audit.~api.{reef}.{kind}"}
    return json.dumps({"sequence": sequence, "type": "dev.getnereus.audit.trail.carried.v1", "time": event["time"], "data": {"outcome": "succeeded", "line": json.dumps(event), "event": came}})

  def __call__(self, path):
    query = {key: int(value[0]) for key, value in urllib.parse.parse_qs(urllib.parse.urlsplit(path).query).items()}
    self.asked.append(query)
    self.open.wait(8)
    lines = [self.line(sequence) for sequence in range(query["after"] + 1, min(self.length, query["after"] + query["limit"]) + 1)]
    return 200, "application/x-ndjson", "".join(f"{line}\n" for line in lines).encode(), {"X-Nereus-Trail-Sequence": str(self.length)}


def news():
  return Mine(
    notice("n-1", "2026-12-31T10:31:00Z", title="Environment preview-412 is Ready", text="Project shop", url="{here}/#/environments/prod-eu?action=approve"),
    notice("n-2", "2026-12-31T09:40:00Z", title="Pull request 412 was merged", url="https://git.example.com/acme/shop/pulls/412"),
    notice("n-3", "2026-12-30T12:00:00Z", text="You joined Team checkout"),
    notice("n-4", "2026-12-10T12:00:00Z", text="Too long ago"),
    notice("n-5", "2026-12-31T11:00:00Z", to="bea", text="Another person's"),
  )


def trail(length=5200):
  return Trail(length, {
    3: change("core/mandate", "created", "the-oldest", "2026-10-01T09:00:00Z"), length - 700: change("authorization/role", "deleted", "not-the-last-three", "2026-12-29T09:00:00Z"),
    length - 600: change("environment/environment", "deleted", "legacy-eu", "2026-12-30T12:00:00Z"), length - 40: change("core/mandate", "configured", "nats", "2026-12-31T09:12:00Z", "u-unknown-to-the-users"),
    length - 30: change("authorization/role", "deleted", "refused-one", "2026-12-31T09:30:00Z", outcome="refused"), length - 9: change("authorization/binding", "created", "checkout-admins", "2026-12-31T09:58:00Z"),
  })


USERS_READ = (200, {"items": [{"metadata": {"name": "bea"}, "spec": {"identities": [{"issuer": ISSUER, "sub": "u-bea"}]}}]})
ROOMS_READ = (200, {"items": [{"metadata": {"name": "shop"}, "place": {"organization": "acme"}, "spec": {}}, {"metadata": {"name": "platform"}, "spec": {}}]})
PROJECTS_READ = (200, {"items": [{"metadata": {"name": "prj-shop"}, "spec": {"name": "shop", "parent": {"kind": "Organization", "id": ACME}}},
                                 {"metadata": {"name": "prj-web"}, "spec": {"name": "web", "parent": {"kind": "Project", "id": "prj-shop"}}}]})
ENVIRONMENTS = (200, {"items": [home.environment("prod-eu", "Ready"), home.environment("staging-eu", "Failed")]})
PLACES = [{"place": "environment/prod-eu", "name": "prod-eu"}, {"place": "screen/authorization/approvals", "name": "Approvals"}, {"place": "project/prj-shop", "name": "shop"},
          {"place": "room/shop", "name": "shop"}, {"place": "environment/load-test", "name": "load-test"}]


def full(**more):
  """Everything there is to read; more replaces a route's answer, by its name here."""
  found = {**home.api(home.WAITING, home.ANSWERED), home.ENVIRONMENTS: ENVIRONMENTS, NOTICES: news(), TRAIL: trail(), USERS: USERS_READ, ROOMS: ROOMS_READ, PROJECTS: PROJECTS_READ}
  return {"api": {**found, **more}, "status": home.SICK}


def opened_cards(opened, state=None, size="desktop", places=PLACES, kept=None, **more):
  state = state or full()

  def before(page):
    if isinstance(state["api"].get(NOTICES), Mine):
      state["api"][NOTICES].here = page.stand.url
    # Once: what the person changes is what a reload finds.
    page.add_init_script("""(() => { const kept = %s; if (!localStorage.getItem('test.seeded')) { localStorage.setItem('test.seeded', '1');
      for (const [key, value] of Object.entries(kept)) localStorage.setItem(key, JSON.stringify(value)); } })()""" % json.dumps({**({KEY: places} if places else {}), **(kept or {})}))

  return home.opened_home(opened, state, size, before=before, **{"person": PERSON, **more})


def to_add(page):
  """The names of the cards the gallery offers and the Home does not have (#4853)."""
  page.locator("dialog.home-gallery li").first.wait_for()
  return sorted(page.locator("dialog.home-gallery li", has=page.get_by_role("button", name=re.compile("^Add "))).locator("h4 span").all_text_contents())


def titles(page, card):
  return home.rows(page, card).locator("b")


def tiles(page):
  return page.locator("#home-shortcuts .home-tile")


def places_kept(page):
  return [each["place"] for each in json.loads(page.evaluate("(key) => localStorage.getItem(key)", KEY) or "[]")]


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("size", home.SIZES)
def test_the_three_cards_stand_on_the_person_s_board(portal_page, size, scheme):
  opened, expect = portal_page
  page = opened_cards(opened, size=size, scheme=scheme)
  expect(page.locator(".home-group-title")).to_have_text(["Needs you", "Your board"])
  board = page.locator(".home-group").nth(1)
  expect(board.locator(".nk-card-name")).to_have_text(["Shortcuts", "Notices", "Audit"])
  expect(titles(page, "notices")).to_have_text(["Environment preview-412 is Ready", "Pull request 412 was merged", "You joined Team checkout"])
  expect(titles(page, "audit")).to_have_text(["Created: Binding checkout-admins", "Changed: Mandate nats", "Deleted: Environment legacy-eu"])
  expect(home.rows(page, "audit").locator(".home-row-line")).to_have_text(["bea · 2h ago", "user:u-unknow · 2h ago", "bea · 1d ago"])
  expect(tiles(page).locator("b")).to_have_text(["prod-eu", "Approvals", "shop", "shop", "load-test"])
  # Attention and its group are of what asks something alone.
  expect(page.locator(".home-part")).to_have_text(["2 approvals", "1 request", "2 not ready"])
  home.fits(page)
  navigation.shot(page, f"home-cards-{home.SIZES[size][0]}-{scheme}", full=True)
  page.locator("#home-page").evaluate("(pane) => { pane.scrollTop = pane.scrollHeight; }")
  navigation.shot(page, f"home-cards-end-{home.SIZES[size][0]}-{scheme}")


def test_a_notice_opens_its_screen_and_returns_and_is_the_person_s_own(portal_page):
  opened, expect = portal_page
  state = full()
  page = opened_cards(opened, state)
  assert state["api"][NOTICES].asked and all(path.endswith("?to=user/ana") for path in state["api"][NOTICES].asked)
  expect(page.locator("#home-notices")).not_to_contain_text("Another person's")
  expect(page.locator("#home-notices")).not_to_contain_text("Too long ago")
  expect(page.locator("#home-notices .home-count")).to_have_text("3")
  expect(page.locator("#home-notices .nk-card-summary")).to_have_text("in the last 7 days")
  # The part of the address that asks for an action stays behind: the Home decides nothing.
  expect(page.locator("#home-notices a.nk-button")).to_have_attribute("href", "#/environments/prod-eu")
  away = page.locator("#home-notices a.nk-outside")
  expect(away).to_have_text(re.compile(r"git\.example\.com.*opens outside the portal"))
  expect(away).to_have_attribute("rel", "noopener noreferrer")
  page.get_by_role("link", name="Open: Environment preview-412 is Ready").click()
  expect(page).to_have_url(re.compile(r"/#/environments/prod-eu$"))
  page.locator("#app-back").click()
  expect(page.locator("#home")).to_be_visible()


def test_a_hostile_notice_is_only_words(portal_page):
  opened, expect = portal_page
  hostile = ["javascript:window.__taken=1", "data:text/html,<script>window.__taken=1</script>", "https://ana@evil.example.com/", "http://evil.example.com/"]
  words = "<img src=x onerror=window.__taken=1>"
  page = opened_cards(opened, full(**{NOTICES: Mine(*(notice(f"n-{at}", "2026-12-31T10:00:00Z", title=words, text=words, url=url) for at, url in enumerate(hostile)))}))
  expect(titles(page, "notices")).to_have_text([words] * 4)
  expect(page.locator("#home-notices :is(a, img)")).to_have_count(0)
  page.wait_for_function("() => window.__taken === undefined")


def test_a_long_trail_is_read_from_its_end_and_then_only_what_came(portal_page):
  opened, expect = portal_page
  read = trail()
  page = opened_cards(opened, full(**{TRAIL: read}))
  expect(titles(page, "audit")).to_have_count(3)
  assert [each["after"] for each in read.asked[1:]] == [4700, 4200], read.asked
  expect(page.locator("#home-audit")).not_to_contain_text("not-the-last-three")
  expect(page.locator("#home-audit .home-cut")).to_have_count(0)
  expect(page.locator("#home-audit .home-foot a")).to_have_attribute("href", "#/audit/trails")
  read.asked.clear()
  read.length += 1
  read.events[read.length] = change("core/mandate", "deleted", "usage", "2026-12-31T11:59:00Z")
  home.read_again(page)
  expect(titles(page, "audit").first).to_have_text("Deleted: Mandate usage")
  assert read.asked == [{"after": 5200, "limit": 500}]


def test_a_trail_read_in_part_says_since_when_and_claims_no_more(portal_page):
  opened, expect = portal_page
  page = opened_cards(opened, full(**{TRAIL: Trail(9000, {3: change("core/mandate", "created", "the-oldest", "2026-10-01T09:00:00Z")})}))
  card = page.locator("#home-audit")
  expect(card.locator(".home-cut")).to_have_text(re.compile(r"^Only the trail's entries since .*\d.* were read\.$"))
  expect(card).not_to_contain_text("the-oldest")
  expect(card.locator(".home-count")).to_have_count(0)


@pytest.mark.parametrize("size", ["phone", "desktop"])
@pytest.mark.parametrize("answer", ["refused", "down"])
def test_who_may_not_read_the_trail_finds_no_trace_of_its_card(portal_page, size, answer):
  """Not drawn, not named in Arrange nor Add widget, not even where they had once placed it, and not as a failure."""
  opened, expect = portal_page
  kept = {f"nereus.home.bruno.{ACME}": {"groups": [{"name": "Mine", "width": "whole", "cards": [{"card": "portal/attention", "size": "L"}, {"card": "audit/recent", "size": "M"}, {"card": "core/not-ready", "size": "M"}]}]}}
  state = full(**{TRAIL: REFUSED if answer == "refused" else DOWN, NOTICES: Mine()})
  page = opened_cards(opened, state, size, places=None, kept=kept, person=MEMBER)
  # The menu and its Reefs are not the Home's.
  trace = page.locator("#home").get_by_text(re.compile("audit", re.IGNORECASE))
  expect(page.locator("#home-notready")).to_be_visible()
  expect(trace).to_have_count(0)
  expect(page.locator("#home .nk-state-chip").get_by_text("Not read", exact=True)).to_have_count(0)
  page.locator("#home-arrange").click()
  assert arrange.shape(page) == [["Mine", "Attention", "Not ready"]]
  expect(trace).to_have_count(0)
  page.get_by_role("button", name="Add widget").click()
  expect(trace).to_have_count(0)
  assert to_add(page) == ["Approvals", "Notices", "Shortcuts", "Your requests"]


def test_an_administrator_is_told_that_the_trail_and_the_notices_were_not_read(portal_page):
  opened, expect = portal_page
  state = full(**{TRAIL: DOWN, NOTICES: DOWN})
  # Installed: a Nereid keeps the trail.
  page = opened_cards(opened, {**state, "status": (200, {**home.SICK[1], "items": [*home.SICK[1]["items"], navigation.row("audit", "apseudes")]})}, person={**PERSON, "administrator": True})
  for card in ("audit", "notices"):
    expect(page.locator(f"#home-{card} .nk-state-chip")).to_have_text("Not read")
    expect(page.locator(f"#home-{card} .home-count")).to_have_count(0)
  # They ask nothing, so Attention's sum is whole without them.
  expect(page.locator(".home-said")).to_have_text("5 need your attention")
  page.stand.api[TRAIL] = trail()
  page.locator("#home-audit").get_by_role("button", name="Try again").click()
  expect(titles(page, "audit")).to_have_count(3)
  # What was read stays when a later read fails.
  page.stand.api[TRAIL] = DOWN
  home.read_again(page)
  expect(page.locator("#home-audit .home-lost")).to_contain_text("Last read")
  expect(titles(page, "audit")).to_have_count(3)


def test_with_nothing_to_say_none_of_the_three_is_drawn(portal_page):
  opened, expect = portal_page
  page = opened_cards(opened, full(**{TRAIL: Trail(20, {}), NOTICES: Mine()}), places=None)
  expect(page.locator(".home-group-title")).to_have_text(["Needs you"])
  expect(page.locator("#home .home-card h3 .nk-card-name")).to_have_text(["Approvals", "Your requests", "Not ready"])


def test_each_shortcut_opens_its_place_with_its_state_and_one_that_is_gone_says_why(portal_page):
  opened, expect = portal_page
  page = opened_cards(opened)
  for at, route in enumerate(("#/environments/prod-eu", "#/authorization/approvals", "#/projects/open/prj-shop", "#/rooms/rooms/shop")):
    expect(page.locator("#home-shortcuts a.home-tile").nth(at)).to_have_attribute("href", route)
  # A state is said when it is not Ready (#4905).
  expect(tiles(page).first).to_have_attribute("aria-label", "PE prod-eu, Environment")
  gone = page.locator("#home-shortcuts .home-tile[data-gone]")
  expect(gone).to_have_text(re.compile(r"load-test.*Deleted, or no longer yours$"))
  expect(gone).to_have_attribute("aria-label", "load-test, Environment. Deleted, or no longer yours to see. Arrange removes it.")
  expect(gone.locator("a")).to_have_count(0)
  tiles(page).first.click()
  expect(page).to_have_url(re.compile(r"/#/environments/prod-eu$"))
  page.locator("#app-back").click()
  expect(page.locator("#home")).to_be_visible()


def test_a_list_not_read_is_no_target_gone(portal_page):
  opened, expect = portal_page
  page = opened_cards(opened, full(**{home.ENVIRONMENTS: DOWN, ROOMS: DOWN, PROJECTS: DOWN}))
  expect(page.locator("#home-shortcuts [data-gone]")).to_have_count(0)
  expect(page.locator("#home-shortcuts a.home-tile")).to_have_count(5)
  expect(tiles(page).first).to_contain_text("state not read")
  page.stand.api[ROOMS] = (403, {"error": {"code": "Forbidden", "message": "no"}})
  home.read_again(page)
  expect(page.locator("#home-shortcuts [data-gone]")).to_have_text(re.compile("Not available to you now"))


@pytest.mark.parametrize("size", ["phone", "desktop"])
def test_places_are_chosen_moved_taken_off_and_brought_back(portal_page, size):
  opened, expect = portal_page
  page = opened_cards(opened, full(**{NOTICES: Mine(), TRAIL: Trail(0, {})}), size, places=None)
  page.locator("#home-arrange").click()
  page.get_by_role("button", name="Add shortcut").click()
  dialog = page.locator("dialog.home-places")
  expect(dialog.get_by_role("searchbox")).to_be_focused()
  expect(dialog.locator("h3")).to_have_text(["Screens", "Projects", "Environments", "Rooms"])
  navigation.shot(page, f"home-places-{home.SIZES[size][0]}-light")
  dialog.get_by_role("searchbox").fill("shop")
  dialog.get_by_role("checkbox", name="shop", exact=True).check()
  # The Project and the Room of that name.
  expect(dialog.get_by_role("checkbox")).to_have_count(2)
  dialog.get_by_role("searchbox").fill("")
  dialog.get_by_role("checkbox", name=re.compile("^prod-eu")).check()
  dialog.get_by_role("checkbox", name=re.compile("^platform")).check()
  dialog.get_by_role("button", name="Done").click()
  # With no arrangement of their own, the card comes on the board the Home ships, and the arrangement stays the Home's.
  expect(page.locator(f"{CARD} .nk-group-inner b")).to_have_count(3)
  expect(page.locator(arrange.said)).to_have_text("Shortcuts: 3 places.")
  expect(page.get_by_role("button", name="Add shortcut")).to_be_focused()
  assert arrange.kept(page) == {}
  first, *_, last = places_kept(page)
  assert last == "room/platform"
  page.get_by_role("button", name="Move platform up").click()
  page.get_by_role("button", name="Move platform up").click()
  assert places_kept(page) == [last, first, "environment/prod-eu"]
  expect(page.get_by_role("button", name="Move platform down")).to_be_focused()
  home.fits(page)
  navigation.shot(page, f"home-arrange-shortcuts-{home.SIZES[size][0]}-light")
  page.get_by_role("button", name="Remove platform").click()
  assert places_kept(page) == [first, "environment/prod-eu"]
  page.get_by_role("button", name="Undo", exact=True).click()
  assert places_kept(page) == [last, first, "environment/prod-eu"]
  page.get_by_role("button", name="Done", exact=True).click()
  expect(tiles(page).locator("b").first).to_have_text("platform")
  page.reload()
  expect(tiles(page)).to_have_count(3)


def test_the_choice_of_places_holds_together_on_a_phone_over_the_keyboard(portal_page):
  """The phone-sheets guideline (#3517), measured as every other sheet of the portal (test_phone_sheets_browser.py)."""
  page = opened_cards(portal_page[0], size="phone")
  page.locator("#home-arrange").click()
  page.get_by_role("button", name="Add shortcut").click()
  page.locator(".home-places input[type=checkbox]").first.wait_for()
  sheets.settled(page, sheets.baseline.sheet_offenders)
  sheets.settled(page, sheets.in_view)
  sheets.keyboard(page)
  sheets.settled(page, sheets.in_view)
  sheets.settled(page, sheets.baseline.sheet_offenders)
  navigation.shot(page, "home-places-keyboard")
  sheets.keyboard(page, top=120)
  sheets.settled(page, sheets.in_view)


def test_a_place_that_is_gone_is_taken_off_in_arrange(portal_page):
  opened, expect = portal_page
  page = opened_cards(opened)
  page.locator("#home-arrange").click()
  expect(page.locator(f"{CARD} [data-dim]")).to_contain_text("Deleted, or no longer yours to see")
  page.get_by_role("button", name="Remove load-test").click()
  expect(page.get_by_role("button", name="Remove shop").last).to_be_focused()
  page.get_by_role("button", name="Done", exact=True).click()
  expect(page.locator("#home-shortcuts [data-gone]")).to_have_count(0)
  expect(tiles(page)).to_have_count(4)


def test_who_arranged_their_home_before_finds_it_as_it_was_and_the_cards_in_add_widget(portal_page):
  opened, expect = portal_page
  kept = {f"nereus.home.ana.{ACME}": {"groups": [{"name": "Mine", "width": "whole", "cards": [{"card": "portal/attention", "size": "L"}, {"card": "core/not-ready", "size": "M"}]}]}}
  page = opened_cards(opened, places=None, kept=kept)
  assert arrange.drawn(page) == [["Mine", "Attention", "Not ready"]]
  page.locator("#home-arrange").click()
  page.get_by_role("button", name="Add widget").click()
  assert to_add(page) == ["Approvals", "Audit", "Notices", "Shortcuts", "Your requests"]
  arrange.added(page, "Audit")
  # The first places bring their card with them.
  page.get_by_role("button", name="Add shortcut").click()
  page.locator("dialog.home-places").get_by_role("checkbox", name=re.compile("^prod-eu")).check()
  page.locator("dialog.home-places").get_by_role("button", name="Done").click()
  expect(page.locator(CARD)).to_have_count(1)
  page.get_by_role("button", name="Done", exact=True).click()
  assert arrange.drawn(page) == [["Mine", "Attention", "Not ready", "Audit", "Shortcuts"]]


def test_the_way_back_closes_the_choice_with_the_mode(portal_page):
  opened, expect = portal_page
  page = opened_cards(opened, size="phone")
  page.locator("#home-arrange").click()
  page.get_by_role("button", name="Add shortcut").click()
  page.locator("dialog.home-places").get_by_role("checkbox", name=re.compile("^staging-eu")).check()
  page.go_back()
  expect(page.locator("dialog.home-places")).to_have_count(0)
  expect(page.locator("#app-title")).to_have_text("Home")
  expect(tiles(page)).to_have_count(5)


def test_the_three_cards_speak_portuguese(portal_page):
  opened, expect = portal_page
  page = opened_cards(opened, size="phone", locale="pt-BR")
  expect(page.locator(".home-group").nth(1).locator(".nk-card-name")).to_have_text(["Atalhos", "Avisos", "Auditoria"])
  expect(titles(page, "audit").first).to_have_text("Criação: Binding checkout-admins")
  expect(page.locator("#home-shortcuts [data-gone]")).to_contain_text("Excluído, ou você não pode mais ver")
  home.fits(page)


BETA = "org-beta"
TWO = {**PERSON, "organizations": [*PERSON["organizations"], {"id": BETA, "name": "beta", "teams": []}]}
OF_BETA = {f"nereus.home.ana.{BETA}": {"groups": [{"name": "Of beta", "width": "whole", "cards": [{"card": "portal/attention", "size": "L"}]}]}, f"nereus.shortcuts.ana.{BETA}": [{"place": "environment/staging-eu", "name": "staging-eu"}]}
AS_IT_WAS = "(all) => Object.entries(all).every(([key, value]) => JSON.stringify(JSON.parse(localStorage.getItem(key))) === JSON.stringify(value))"
CHOSEN = "(org) => localStorage.setItem('nereus.organization', org)"


@pytest.mark.parametrize("polls", [True, False])
def test_what_is_arranged_is_kept_for_the_organization_it_was_begun_in(portal_page, polls):
  """Another tab chose another Organization meanwhile: its arrangement and its places stay as they were."""
  opened, expect = portal_page
  page = opened_cards(opened, person=TWO, kept=OF_BETA, clock=True)
  page.locator("#home-arrange").click()
  page.evaluate(CHOSEN, BETA)
  if polls:
    page.clock.run_for(31_000)
  arrange.handle(page, "Not ready").focus()
  page.keyboard.press("ArrowUp")
  page.get_by_role("button", name="Remove load-test").click()
  expect(page.locator(f"{CARD} .nk-group-inner b")).to_have_count(4)
  page.wait_for_function(AS_IT_WAS, arg=OF_BETA, timeout=3000)
  assert "environment/load-test" not in places_kept(page) and len(places_kept(page)) == 4
  # Done, the Home is the one of the Organization chosen.
  page.get_by_role("button", name="Done", exact=True).click()
  expect(page.locator(".home-group-title").first).to_contain_text("Of beta")


def test_a_project_of_the_organization_chosen_elsewhere_is_not_gone(portal_page):
  opened, expect = portal_page
  page = opened_cards(opened, person=TWO, kept={f"nereus.shortcuts.ana.{BETA}": [{"place": "project/prj-beta", "name": "beta-web"}]}, clock=True)
  page.evaluate(CHOSEN, BETA)
  page.clock.run_for(31_000)
  expect(tiles(page).locator("b")).to_have_text(["beta-web"])
  expect(page.locator("#home-shortcuts [data-gone]")).to_have_count(0)
  page.locator("#home-arrange").click()
  page.get_by_role("button", name="Add shortcut").click()
  projects = page.locator("dialog.home-places section").filter(has=page.get_by_role("heading", name="Projects"))
  expect(projects.get_by_role("checkbox")).to_have_count(0)
  expect(projects).to_contain_text("Not read")


def test_the_home_shows_without_the_trail_and_its_card_comes_with_the_focus_where_it_was(portal_page):
  opened, expect = portal_page
  read = trail()
  read.open.clear()
  page = opened_cards(opened, full(**{TRAIL: read}))
  expect(page.locator("#home-approvals")).to_be_visible()
  expect(titles(page, "notices")).to_have_count(3)
  expect(page.locator("#home-audit")).to_have_count(0)
  link = page.get_by_role("link", name="All approvals")
  link.focus()
  read.open.set()
  expect(titles(page, "audit")).to_have_count(3)
  expect(link).to_be_focused()


def test_the_changes_show_before_the_names_of_who_made_them(portal_page):
  opened, expect = portal_page
  go = threading.Event()

  def users(path):
    go.wait(8)
    return 200, "application/json", json.dumps(USERS_READ[1]).encode()

  page = opened_cards(opened, full(**{USERS: users}))
  expect(home.rows(page, "audit").locator(".home-row-line").first).to_have_text(re.compile("^user:u-bea"))
  go.set()
  expect(home.rows(page, "audit").locator(".home-row-line").first).to_have_text(re.compile("^bea"))


def test_arranged_before_the_trail_answered_the_audit_card_keeps_its_place_and_is_not_named(portal_page):
  opened, expect = portal_page
  read = trail()
  read.open.clear()
  kept = {f"nereus.home.ana.{ACME}": {"groups": [{"name": "Mine", "width": "whole", "cards": [{"card": "portal/attention", "size": "L"}]},
                                                 {"name": "Seen", "width": "whole", "cards": [{"card": "audit/recent", "size": "L"}, {"card": "core/not-ready", "size": "M"}, {"card": "notifications/notices", "size": "M"}]}]}}
  page = opened_cards(opened, full(**{TRAIL: read}), places=None, kept=kept)
  page.locator("#home-arrange").click()
  assert arrange.shape(page) == [["Mine", "Attention"], ["Seen", "Not ready", "Notices"]]
  page.locator('[data-act="handle"][data-of="w:notifications/notices"]').focus()
  page.keyboard.press("ArrowUp")
  page.get_by_role("button", name="Done", exact=True).click()
  read.open.set()
  expect(page.locator("#home-audit")).to_be_visible()
  assert arrange.drawn(page) == [["Mine", "Attention"], ["Seen 2 need you", "Audit", "Notices", "Not ready"]]


def answered_while_arranging(page, read):
  """The trail answers in the mode: Add widget then offers Audit."""
  read.open.set()
  page.locator(".nk-arrange-bar [data-act=add]:not([disabled])").click()
  page.locator("dialog.home-gallery h4", has_text="Audit").wait_for()
  page.keyboard.press("Escape")


@pytest.mark.parametrize("earlier", [True, False])
def test_audit_that_came_while_the_person_arranged_the_homes_own_cards_is_not_lost(portal_page, earlier):
  opened, expect = portal_page
  read = trail()
  read.open.clear()
  page = opened_cards(opened, full(**{TRAIL: read}), places=None)
  expect(titles(page, "notices")).to_have_count(3)
  page.locator("#home-arrange").click()
  if earlier:
    arrange.handle(page, "Not ready").focus()
    page.keyboard.press("ArrowUp")
  answered_while_arranging(page, read)
  arrange.handle(page, "Your requests").focus()
  page.keyboard.press("ArrowUp")
  page.get_by_role("button", name="Done", exact=True).click()
  expect(page.locator("#home-audit")).to_be_visible()
  page.reload()
  expect(page.locator("#home-audit")).to_be_visible()


def test_audit_added_and_taken_off_in_one_go_stays_off_and_undo_brings_it_back(portal_page):
  opened, expect = portal_page
  read = trail()
  read.open.clear()
  kept = {f"nereus.home.ana.{ACME}": {"groups": [{"name": "Mine", "width": "whole", "cards": [{"card": "portal/attention", "size": "L"}, {"card": "audit/recent", "size": "M"}, {"card": "core/not-ready", "size": "M"}]}]}}
  page = opened_cards(opened, full(**{TRAIL: read}), places=None, kept=kept)
  page.locator("#home-arrange").click()
  answered_while_arranging(page, read)
  page.get_by_role("button", name="Add widget").click()
  arrange.added(page, "Audit")
  page.locator('[data-act="handle"][data-of="w:audit/recent"]').focus()
  page.keyboard.press("Delete")
  page.wait_for_function("(key) => !localStorage.getItem(key).includes('audit/recent')", arg=f"nereus.home.ana.{ACME}", timeout=3000)
  for _ in range(2):
    page.get_by_role("button", name="Undo", exact=True).click()
  page.get_by_role("button", name="Done", exact=True).click()
  expect(page.locator("#home-audit")).to_be_visible()


@pytest.mark.parametrize("cards", [["audit/recent"], []])
def test_a_home_with_nothing_yet_says_that_it_reads_and_the_same_whatever_was_placed(portal_page, cards):
  opened, expect = portal_page
  read = trail()
  read.open.clear()
  kept = {f"nereus.home.ana.{ACME}": {"groups": [{"name": "Mine", "width": "whole", "cards": [{"card": card, "size": "M"} for card in cards]}]}}
  page = opened_cards(opened, full(**{TRAIL: read}), places=None, kept=kept)
  expect(page.locator("#home .home-groups")).to_have_text("Reading what needs you")
  read.open.set()
  expect(page.locator("#home .home-groups")).to_contain_text("Mandate nats" if cards else "Your Home has no card")


def test_a_trail_that_failed_once_for_a_reader_who_is_no_administrator_is_asked_again_in_its_time(portal_page):
  opened, expect = portal_page
  page = opened_cards(opened, full(**{TRAIL: DOWN}), places=None, clock=True)
  expect(page.locator("#home-approvals")).to_be_visible()
  read = page.stand.api[TRAIL] = trail()
  for _ in range(8):
    page.clock.run_for(31_000)
    expect(page.locator("#home-audit")).to_have_count(0)
  assert not read.asked
  # A beat at a time, so the clock does not run past the wait of the read it starts.
  for _ in range(20):
    if not read.asked:
      page.clock.run_for(8_000)
      page.wait_for_timeout(200)
  expect(titles(page, "audit")).to_have_count(3)


@pytest.mark.parametrize("answer", [DOWN, (401, {"error": {"code": "Unauthorized", "message": "no"}})])
def test_who_administers_no_more_loses_the_changes_read_as_one(portal_page, answer):
  opened, expect = portal_page
  state, who = full(), {**PERSON, "administrator": True}
  state["status"] = (200, {**home.SICK[1], "items": [*home.SICK[1]["items"], navigation.row("audit", "apseudes")]})
  page = opened_cards(opened, state, places=None, person=who)
  expect(titles(page, "audit")).to_have_count(3)
  who["administrator"] = False
  page.stand.api[TRAIL] = answer
  # The Organizations read the person again.
  with page.expect_response("**/v1/me"):
    page.evaluate("() => { location.hash = '#/organizations'; }")
    page.locator("#organizations").get_by_role("button", name="Refresh").click()
  expect(page.locator("#home-audit")).to_have_count(0)
  page.evaluate("() => { location.hash = '#/home'; }")
  expect(page.locator("#home-approvals")).to_be_visible()
  page.wait_for_timeout(1000)
  expect(page.locator("#home-audit")).to_have_count(0)


def test_the_trail_is_read_every_five_minutes_and_says_its_own_time_when_older(portal_page):
  opened, expect = portal_page
  read = trail()
  page = opened_cards(opened, full(**{TRAIL: read}), clock=True)
  expect(titles(page, "audit")).to_have_count(3)
  first = len(read.asked)
  for _ in range(4):
    page.clock.run_for(31_000)
    expect(page.locator("#home-approvals")).to_be_visible()
  expect(page.locator("#home-audit .home-cut")).to_have_text(re.compile("^Last read"))
  assert len(read.asked) == first
  home.read_again(page)
  expect(page.locator("#home-audit .home-cut")).to_have_count(0)
  assert len(read.asked) == first + 1
  for _ in range(11):
    page.clock.run_for(31_000)
    expect(page.locator("#home-approvals")).to_be_visible()
  page.wait_for_timeout(300)
  assert len(read.asked) == first + 2


def test_a_trail_refused_is_asked_again_only_when_the_person_asks(portal_page):
  opened, expect = portal_page
  asked = []

  def refused(path):
    asked.append(path)
    return 403, "application/json", json.dumps(REFUSED[1]).encode()

  page = opened_cards(opened, full(**{TRAIL: refused}), clock=True)
  for _ in range(12):
    page.clock.run_for(31_000)
    expect(page.locator("#home-approvals")).to_be_visible()
  page.wait_for_timeout(300)
  assert len(asked) == 1
  page.stand.api[TRAIL] = trail()
  home.read_again(page)
  expect(titles(page, "audit")).to_have_count(3)


def test_an_entry_nobody_can_read_is_told_and_the_rest_shown(portal_page):
  opened, expect = portal_page
  read = trail()
  read.broken = {read.length - 2, read.length - 100}
  page = opened_cards(opened, full(**{TRAIL: read}))
  expect(titles(page, "audit")).to_have_count(3)
  expect(page.locator("#home-audit .home-cut")).to_have_text("An entry of the trail could not be read.")
  expect(page.locator("#home-audit").get_by_text("Not read", exact=True)).to_have_count(0)


def test_a_screen_of_the_core_the_person_has_no_entry_for_is_dimmed(portal_page):
  opened, expect = portal_page
  places = [{"place": "screen/users", "name": "Users"}, {"place": "screen/status", "name": "Status"}, {"place": "screen/settings", "name": "Settings"}, {"place": "screen/environments", "name": "Environments"}]
  page = opened_cards(opened, full(**{TRAIL: REFUSED}), places=None, kept={f"nereus.shortcuts.bruno.{ACME}": places}, person=MEMBER)
  expect(tiles(page)).to_have_count(4)
  expect(page.locator("#home-shortcuts .home-tile[data-gone] b")).to_have_text(["Users"])
  expect(page.locator("#home-shortcuts a.home-tile b")).to_have_text(["Status", "Settings", "Environments"])


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("size", [(1440, 900), (390, 844)])
def test_the_cards_match_their_baseline(still_page, size, scheme):
  """Scrolled to the board; matches() also refuses, on a phone, a piece that passes its card, and asks WCAG 2.2 AA."""
  opened, expect = still_page
  state = full()
  stand = navigation.Stand([home.APPROVALS], state["status"], PERSON, api=state["api"])
  state["api"][NOTICES].here = stand.url
  page = opened(stand, size, scheme, home.NOW, start="#/home")
  page.evaluate("([key, value]) => localStorage.setItem(key, value)", [KEY, json.dumps(PLACES)])
  page.reload()
  page.locator("#tabs:not([hidden])").wait_for()
  expect(tiles(page)).to_have_count(5)
  # Who made the changes is named once the Users are read.
  expect(home.rows(page, "audit").locator(".home-row-line")).to_have_text([re.compile("^bea"), re.compile("^user:"), re.compile("^bea")])
  expect(page.locator("#home-shortcuts [data-gone]")).to_have_count(1)
  page.locator("#home-page").evaluate("(pane) => { pane.scrollTop = pane.scrollHeight; }")
  baseline.matches(page, baseline.split_name("home-cards", size, scheme))
