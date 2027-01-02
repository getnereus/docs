"""The Home (#4851, home.js; the approved mockup docs/specs/portal-pattern/home.html), in the real portal on a stand-in API: the
portal opens on it, busy, quiet and with a source not read, for who administers and for a person with fewer rights, on a phone,
a tablet and a desktop; Review opens the approval, and nothing is decided or written there. Its baselines, busy, are here too
(NEREUS_UPDATE_BASELINES=1 writes them again, docs/agent/decks.md). NEREUS_SHOTS=<folder> keeps a picture of each state. Skips
when there is no browser."""
import pathlib
import re

import pytest

HERE = pathlib.Path(__file__).resolve().parent


def load(name, path):
  import importlib.machinery
  import importlib.util
  loader = importlib.machinery.SourceFileLoader(name, str(path))
  module = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
  loader.exec_module(module)
  return module


baseline = load("approvals_baseline", HERE / "test_approvals_baseline_browser.py")
navigation = load("portal_navigation", HERE / "test_portal_navigation_browser.py")
portal_page = navigation.portal_page
still_page = baseline.still_page
# The faint pixels the shell leaves from one load to the next, as Approvals and the profile allow (#2994).
baseline.PIXELS = 12

NOW = "2026-12-31T12:00:00Z"
SIZES = {"phone": (390, 844), "tablet": (820, 1180), "desktop": (1440, 900)}
DECIDABLE, MINE = "/v1/authorization/approvals?decidable=true", "/v1/authorization/approvals?mine=true"
ENVIRONMENTS, WORKLOADS = "/v1/environment/environments", "/v1/environment/workloads"
APPROVALS = {"reef": "authorization", "tab": "Approvals", "element": "nereus-approvals", "module": "approvals.js", "icon": "verified-user"}
DOWN = (503, {"error": {"code": 503, "message": "the cluster did not answer"}})
REFUSED = (403, {"error": {"code": "Forbidden", "message": "you may not list approvals"}})


def approval(name, verb, target, created, by="bruno", project="shop", decisions=()):
  return {"metadata": {"name": name, "creationTimestamp": created}, "place": {"organization": "acme", "project": project},
          "spec": {"verb": verb, "requestedBy": by, "target": {"reef": "environment", "kind": "environments", "name": target}, "decisions": list(decisions)}}


def environment(name, phase):
  return {"metadata": {"name": name}, "spec": {"owner": {"kind": "Project", "name": "shop"}},
          "status": {"phase": phase, "conditions": [{"type": "Ready", "status": "False", "lastTransitionTime": "2026-12-31T09:20:00Z"}]}}


WAITING = [approval("staging-delete-1", "delete", "staging-eu", "2026-12-31T10:00:00Z"), approval("load-create-2", "create", "load-test", "2026-12-31T11:20:00Z", project="billing")]
ANSWERED = [approval("preview-create-3", "create", "preview-412", "2026-12-31T09:00:00Z", by="ana", decisions=[{"by": "carla", "decision": "rejected", "at": "2026-12-31T11:00:00Z"}])]
SICK = (200, {**navigation.STATUS, "items": [navigation.CORE_ROW, navigation.row("environment", "vcluster", "NotReady", "the vcluster chart did not install"), navigation.row("usage", "reference-usage")]})
WELL = (200, navigation.GOOD)


def api(waiting=(), mine=(), environments=("Ready",), **more):
  found = {DECIDABLE: (200, {"items": list(waiting)}), MINE: (200, {"items": list(mine)}),
           ENVIRONMENTS: (200, {"items": [environment(f"env-{at}" if phase == "Ready" else "staging-eu", phase) for at, phase in enumerate(environments)]}), WORKLOADS: (200, {"items": []}), "/v1/portal/widgets": (200, {"items": []})}
  return {**found, **{{"decidable": DECIDABLE, "mine": MINE, "envs": ENVIRONMENTS}[key]: answer for key, answer in more.items()}}


BUSY = {"api": api(WAITING, ANSWERED, ("Ready", "Failed", "Provisioning")), "status": SICK}
QUIET = {"api": api(), "status": WELL}
UNREAD = {"api": api(decidable=DOWN), "status": WELL}


def opened_home(opened, state, size="desktop", scheme="light", locale="en-US", person=None, start="/", **more):
  width, height = SIZES[size]
  page = opened([APPROVALS], width=width, height=height, scheme=scheme, locale=locale, person=person, start=start, script=FROZEN, **state, **more)
  page.locator("#home-split:not([data-loading])").wait_for()
  return page


# The time of the API's answers above: the ages drawn stay the same whatever the day.
FROZEN = """(() => {
  const real = Date, start = real.now(), at = real.parse('%s');
  globalThis.Date = class extends real {
    constructor(...given) { if (given.length) super(...given); else super(real.now() - start + at); }
    static now() { return real.now() - start + at; }
  };
})()""" % NOW


def rows(page, card):
  return page.locator(f"#home-{card} .home-row")


def fits(page):
  """No piece wider than the page's own pane, at any size."""
  page.wait_for_function("() => { const pane = document.getElementById('home-page'); return pane.scrollWidth <= pane.clientWidth; }")


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("size", SIZES)
def test_busy_the_portal_opens_on_the_home_with_what_needs_the_person(portal_page, size, scheme):
  opened, expect = portal_page
  page = opened_home(opened, BUSY, size, scheme)
  expect(page).to_have_url(re.compile(r"/#/home$"))
  expect(page.locator("#app-title")).to_have_text("Home")
  expect(page.locator('#tabs [data-tab="home"]')).to_have_attribute("aria-current", "page")
  expect(page.locator(".home-group-title")).to_have_text("Needs you")
  expect(page.locator(".home-said")).to_have_text("5 need your attention")
  expect(page.locator(".home-part")).to_have_text(["2 approvals", "1 request", "2 not ready"])
  expect(page.locator("#home .home-card h3 .nk-card-name")).to_have_text(["Approvals", "Your requests", "Not ready"])
  expect(rows(page, "approvals").locator("b")).to_have_text(["Delete Environment staging-eu", "New Environment load-test"])
  expect(rows(page, "approvals").locator(".home-row-line")).to_have_text(["bruno · Project shop · waiting 2h", "bruno · Project billing · waiting 40m"])
  expect(rows(page, "requests")).to_contain_text(["Rejected: New Environment preview-412"])
  expect(rows(page, "notready").locator("b")).to_have_text(["Nereid vcluster", "Environment staging-eu"])
  expect(rows(page, "notready").locator(".nk-state-chip")).to_have_text(["NotReady", "Failed"])
  fits(page)
  navigation.shot(page, f"home-busy-{SIZES[size][0]}-{scheme}")


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("size", SIZES)
def test_quiet_draws_no_card_and_says_nothing_needs_the_person(portal_page, size, scheme):
  opened, expect = portal_page
  page = opened_home(opened, QUIET, size, scheme)
  expect(page.locator(".home-said")).to_have_text("Nothing needs you")
  expect(page.locator("#home .home-card")).to_have_count(0)
  expect(page.locator(".home-parts")).to_be_hidden()
  fits(page)
  navigation.shot(page, f"home-quiet-{SIZES[size][0]}-{scheme}")


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("size", SIZES)
def test_a_source_not_read_is_named_claims_nothing_and_try_again_reads_it(portal_page, size, scheme):
  opened, expect = portal_page
  page = opened_home(opened, UNREAD, size, scheme)
  expect(page.locator(".home-said")).to_have_text("Approvals not read")
  expect(page.locator(".home-parts")).to_have_text("Nothing needs you in what was read.")
  expect(page.locator("#home .home-card")).to_have_count(1)
  card = page.locator("#home-approvals")
  expect(card.locator(".nk-state-chip")).to_have_text("Not read")
  expect(card.locator(".home-count")).to_have_count(0)
  expect(card).not_to_contain_text("wait for you")
  fits(page)
  navigation.shot(page, f"home-unread-{SIZES[size][0]}-{scheme}")
  page.stand.api[DECIDABLE] = (200, {"items": WAITING})
  card.get_by_role("button", name="Try again").click()
  expect(page.locator(".home-said")).to_have_text("2 need your attention")
  expect(rows(page, "approvals")).to_have_count(2)


def test_a_read_that_fails_later_keeps_what_was_read_with_its_time(portal_page):
  opened, expect = portal_page
  page = opened_home(opened, BUSY)
  page.stand.api = {**page.stand.api, DECIDABLE: DOWN}
  page.locator('#app-item [data-act="refresh"]').click()
  expect(page.locator(".home-said")).to_have_text("Approvals not read")
  expect(page.locator(".home-parts")).to_contain_text("In what was read:")
  expect(page.locator(".home-part")).to_have_text(["1 request", "2 not ready"])
  expect(page.locator("#home-approvals .home-lost")).to_contain_text(re.compile(r"Last read .*\d"))
  expect(rows(page, "approvals")).to_have_count(2)


@pytest.mark.parametrize("size", SIZES)
def test_a_person_with_fewer_rights_sees_no_card_they_may_not_read_and_no_word_of_it(portal_page, size):
  opened, expect = portal_page
  state = {"api": api((), ANSWERED, envs=REFUSED, decidable=REFUSED), "status": WELL}
  page = opened_home(opened, state, size, person=navigation.BRUNO)
  expect(page.locator(".home-said")).to_have_text("1 needs your attention")
  expect(page.locator("#home .home-card h3 .nk-card-name")).to_have_text(["Your requests"])
  expect(page.locator("#home")).not_to_contain_text("not read")
  expect(page.locator("#home")).not_to_contain_text("Approvals not")


def test_a_person_disabled_meanwhile_reads_the_full_screen_never_a_home_with_nothing_in_it(portal_page):
  """Every read is refused to a disabled person (#3333): it is no Home with fewer rights."""
  opened, expect = portal_page
  page = opened_home(opened, BUSY)
  page.stand.api = {**page.stand.api, **dict.fromkeys((DECIDABLE, MINE, ENVIRONMENTS), navigation.REFUSED)}
  page.stand.status = navigation.REFUSED
  page.locator('#app-item [data-act="refresh"]').click()
  expect(page.locator("#failed h1")).to_have_text("Your account is disabled")
  expect(page.locator("#home")).to_be_hidden()
  # Nor does the hidden page keep what was read.
  expect(page.locator("#home .home-row")).to_have_count(0)
  expect(page.locator("#home")).not_to_contain_text("staging-eu")


def test_a_list_the_api_cut_never_reads_as_nothing_needs_you(portal_page):
  """None of the oldest 50 is the person's to decide, and more wait: nothing is claimed of those, nor how many they are."""
  opened, expect = portal_page
  page = opened_home(opened, {"api": api(decidable=(200, {"items": [], "cut": {"checked": 50, "pending": 80}})), "status": WELL})
  expect(page.locator(".home-said")).to_have_text("Nothing needs you in what was read.")
  expect(page.locator('.home-said .home-glyph[data-tone="ok"]')).to_have_count(0)
  card = page.locator("#home-approvals")
  expect(card.locator(".home-cut")).to_have_text("Only the oldest 50 waiting requests were checked.")
  expect(card.locator(".home-count")).to_have_count(0)
  expect(card).not_to_contain_text("wait for you")
  expect(page.locator("#home")).not_to_contain_text("80")


def still(page, quiet_ms=400, timeout_ms=10000):
  """Waits until no read draws the cards again: a node found before a draw is off the page after it, and measures nothing."""
  first = "[...document.querySelectorAll('#home .home-group .home-cards')].map((cards) => cards.lastElementChild)"
  for _ in range(timeout_ms // quiet_ms):
    page.evaluate(f"() => {{ document.homeDrawn = {first}; }}")
    page.wait_for_timeout(quiet_ms)
    if page.evaluate(f"() => {{ const now = {first}; return now.length > 0 && now.length === document.homeDrawn.length && now.every((card, at) => card === document.homeDrawn[at]); }}"):
      return
  raise AssertionError("the Home never stopped drawing")


def read_again(page):
  """A read that ends with no press of the person's, as the 30 s one does."""
  with page.expect_response(lambda found: "decidable=true" in found.url):
    page.evaluate("document.querySelector('#home .nk-refresh [data-act=\"refresh\"]').click()")


def test_a_read_that_ends_under_a_pressed_control_never_takes_its_click(portal_page):
  opened, expect = portal_page
  page = opened_home(opened, BUSY)
  page.get_by_role("link", name="Review: Delete Environment staging-eu").hover()
  page.mouse.down()
  page.stand.api[DECIDABLE] = (200, {"items": WAITING[:1]})
  read_again(page)
  page.wait_for_timeout(300)
  # Drawn only once the control is let go.
  expect(rows(page, "approvals")).to_have_count(2)
  page.mouse.up()
  expect(page).to_have_url(re.compile(r"/#/authorization/approvals/staging-delete-1$"))


def test_a_card_that_comes_leaves_the_focus_on_the_link_that_had_it(portal_page):
  opened, expect = portal_page
  page = opened_home(opened, {"api": api(), "status": SICK})
  link = page.locator("#home-notready .home-foot a")
  link.focus()
  page.stand.api[DECIDABLE] = (200, {"items": WAITING})
  read_again(page)
  expect(rows(page, "approvals")).to_have_count(2)
  expect(link).to_be_focused()


@pytest.mark.parametrize("size", SIZES)
def test_review_opens_the_approval_and_the_browser_s_back_returns(portal_page, size):
  opened, expect = portal_page
  page = opened_home(opened, BUSY, size)
  page.get_by_role("link", name="Review: Delete Environment staging-eu").click()
  expect(page).to_have_url(re.compile(r"/#/authorization/approvals/staging-delete-1$"))
  expect(page.locator("#screen")).to_be_visible()
  page.go_back()
  expect(page.locator("#home")).to_be_visible()
  expect(rows(page, "approvals")).to_have_count(2)
  # Nothing was written: the Home only opens.
  assert not [each for each in page.stand.asked if each.split(" ")[0] in ("POST", "PUT", "PATCH", "DELETE")]


def test_what_is_not_ready_opens_on_its_own_screen(portal_page):
  opened, expect = portal_page
  page = opened_home(opened, BUSY)
  page.get_by_role("link", name="Open: Environment staging-eu").click()
  expect(page).to_have_url(re.compile(r"/#/environments/staging-eu$"))
  # The arrow returns where the person came from (NDS NV2).
  page.locator("#app-back").click()
  expect(page.locator("#home")).to_be_visible()
  page.get_by_role("link", name="Open: Nereid vcluster").click()
  expect(page.locator("#nereid")).to_be_visible()
  expect(page.locator("#detail-name")).to_have_text("vcluster")


def test_the_arrow_on_a_nereid_opened_from_the_home_returns_to_it_after_another_range_too(portal_page):
  opened, expect = portal_page
  page = opened_home(opened, BUSY, "phone")
  page.get_by_role("link", name="Open: Nereid vcluster").click()
  expect(page.locator("#detail-name")).to_have_text("vcluster")
  page.evaluate("document.querySelector('#nereid [data-range=\"24h\"]').click()")
  expect(page).to_have_url(re.compile(r"/24h$"))
  page.locator("#app-back").click()
  expect(page).to_have_url(re.compile(r"/#/home$"))
  expect(page.locator("#home")).to_be_visible()


def test_the_browser_s_back_walks_a_reef_opened_from_the_menu_and_the_home(portal_page):
  opened, expect = portal_page
  page = opened_home(opened, BUSY)
  reef = page.locator("#screen > [data-panel]:not([hidden])")
  navigation.through_the_menu(page, "authorization")
  expect(reef).to_be_visible()
  navigation.through_the_menu(page, "environments")
  expect(page.locator("#environments")).to_be_visible()
  page.go_back()
  expect(reef).to_be_visible()
  expect(page.locator("#environments")).to_be_hidden()
  page.go_back()
  expect(page).to_have_url(re.compile(r"/#/home$"))
  expect(page.locator("#home")).to_be_visible()


def test_attention_leads_to_a_card_and_a_card_folds_and_stays_folded(portal_page):
  opened, expect = portal_page
  page = opened_home(opened, BUSY, "phone")
  page.locator(".home-part", has_text="2 not ready").click()
  expect(page.locator("#home-notready")).to_be_focused()
  expect(page).to_have_url(re.compile(r"/#/home$"))
  toggle = page.locator("#home-approvals .nk-card-toggle")
  toggle.focus()
  page.keyboard.press("Enter")
  expect(toggle).to_be_focused()
  expect(toggle).to_have_attribute("aria-expanded", "false")
  expect(rows(page, "approvals").first).to_be_hidden()
  expect(toggle).to_contain_text("Delete Environment staging-eu")
  page.reload()
  expect(page.locator("#home-approvals .nk-card-toggle")).to_have_attribute("aria-expanded", "false")


def test_status_stays_in_the_menu_and_each_address_opens_its_screen(portal_page):
  opened, expect = portal_page
  page = opened_home(opened, BUSY)
  expect(page.locator("#tabs [data-tab]").first).to_have_attribute("data-tab", "home")
  navigation.through_the_menu(page, "status")
  expect(page).to_have_url(re.compile(r"/#/status$"))
  expect(page.locator("#status")).to_be_visible()
  page.reload()
  expect(page.locator("#status")).to_be_visible()
  expect(page.locator("#home")).to_be_hidden()
  page.evaluate("location.hash = '#/environments'")
  expect(page.locator("#environments")).to_be_visible()
  page.reload()
  expect(page.locator("#environments")).to_be_visible()
  navigation.through_the_menu(page, "home")
  expect(page.locator(".home-said")).to_have_text("5 need your attention")


def test_the_home_speaks_portuguese(portal_page):
  opened, expect = portal_page
  page = opened_home(opened, BUSY, "phone", locale="pt-BR")
  expect(page.locator("#app-title")).to_have_text("Início")
  expect(page.locator(".home-said")).to_have_text("5 precisam da sua atenção")
  expect(page.locator(".home-part")).to_have_text(["2 aprovações", "1 pedido", "2 não prontos"])
  expect(rows(page, "approvals").locator("a")).to_have_text(["Revisar", "Revisar"])
  navigation.choose_language(page, "en")
  expect(page.locator(".home-said")).to_have_text("5 need your attention")
  fits(page)


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("size", [(1440, 900), (390, 844)])
def test_the_home_matches_its_baseline(still_page, size, scheme):
  """matches() also refuses, on a phone, a piece that passes the window or its card (#3037), and asks WCAG 2.2 AA (#4596)."""
  opened, expect = still_page
  page = opened(baseline.navigation.Stand([APPROVALS], BUSY["status"], api=BUSY["api"]), size, scheme, NOW, start="#/home")
  page.locator("#tabs:not([hidden])").wait_for()
  expect(rows(page, "approvals")).to_have_count(2)
  baseline.matches(page, baseline.split_name("home", size, scheme))
