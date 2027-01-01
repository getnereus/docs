"""Screenshot baselines of the portal's own list screens (#2874, #2706): the Nereids home, a Nereid's screen and the
Environments list, in the real portal (index.html, app.js, kit.css, app.css) on a stand-in API with fixed data, at 390 x 844
and on a desktop at 1280 x 720 and 1920 x 1080, in light and in dark, with the clock frozen, motion reduced and the caret
hidden. #2874 moves both screens onto the kit's pieces: the Nereids images were written before the move, and again with why each Nereid has its name (#1730);
the Environments images were written from the new screen, and again from the kit's Split frame (#2945). NEREUS_UPDATE_BASELINES=1 writes them again (docs/agent/decks.md,
Screenshot baselines). Skips when there is no browser."""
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
navigation = baseline.navigation
# At 1920 px one glyph's edge comes out a shade apart now and then (one pixel, the same one): this file's own copy of the
# comparison lets a few pixels pass, as the Approvals baselines do since the shell (#2944).
baseline.PIXELS = 4
# The frozen clock: a minute after the Nereid's screen was read (navigation.DETAIL's "at").
NOW = "2026-11-24T20:30:00Z"
# Why two of the Nereids have their names (#1730): the meaning in a row, the origin and its link in the one opened.
NAMES = {
  "leagore": {"nameOrigin": "Leagore, the Nereid who gathers the people (Hesiod, Theogony)", "nameMeaning": "gathers the people", "nameLink": "https://www.example.com/leagore"},
  "flux": {"nameOrigin": "The tool it drives, Flux", "nameLink": "https://www.example.com/flux"},
}
STATUS = {**navigation.SIGNALLED, "items": [{**item, **NAMES.get(item["nereid"], {})} for item in navigation.SIGNALLED["items"]]}
# 1440 x 900 is the size every screen on the Split has a baseline at, beside the phone's (#2954, test_split_baselines.py).
SIZES = [(390, 844), (1280, 720), (1440, 900), (1920, 1080)]


def name_of(screen, size, scheme):
  width, height = size
  form = f"{width}x{height}" if width < 600 else f"desktop-{width}x{height}"
  return f"{screen}-{form}-{scheme}"


@pytest.fixture
def lists_page():
  """Opens the portal at a size and a scheme on navigation.Stand, the clock frozen at NOW and motion reduced; any request to
  another origin is aborted. At the end: no page error, no CSP violation, nothing outside."""
  pytest.importorskip("playwright")
  from playwright import sync_api
  stands, checks = [], []
  with sync_api.sync_playwright() as playwright:
    browser = navigation.chromium(playwright)

    def opened(size, scheme, status=None, detail=None, api=None, start="#/status", person=None, touch=False):
      stand = navigation.Stand([], status, person, detail, (), api)
      stands.append(stand)
      context = browser.new_context(viewport={"width": size[0], "height": size[1]}, device_scale_factor=1, color_scheme=scheme,
                                    locale="en-US", timezone_id="UTC", reduced_motion="reduce", has_touch=touch)
      outside = []

      def route(request_route):
        outside.append(request_route.request.url)
        request_route.abort()

      context.route(lambda url: not url.startswith((stand.url, "blob:", "data:")), route)
      page = context.new_page()
      page.clock.set_fixed_time(NOW)
      errors = []
      page.add_init_script(navigation.LISTENER)
      page.on("pageerror", lambda error: errors.append(str(error)))
      page.goto(stand.url + "/" + start)
      checks.append((page, errors, outside))
      return page

    yield opened, sync_api.expect
    for page, errors, outside in checks:
      assert page.evaluate("window.__csp") == []
      assert errors == [] and outside == [], f"the page threw {errors} and asked {outside}"
    browser.close()
  for stand in stands:
    stand.close()


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("size", SIZES)
def test_the_nereids_home_matches_its_baseline(lists_page, size, scheme):
  opened, expect = lists_page
  page = navigation.home(opened(size, scheme, status=(200, STATUS), detail=navigation.FLUX))
  expect(page.locator("#status-list")).to_be_visible()
  expect(page.locator("#attention-title")).to_be_visible()
  if size[0] >= 840:
    # Side by side (#2947) the first Nereid needing attention is chosen: its numbers, before the picture.
    expect(page.locator("#detail-body")).to_be_visible()
    expect(page.locator("#nereid")).not_to_have_attribute("data-loading", "")
  if size[0] >= 1280:
    # The desktop's charts are drawn by a library that loads after the numbers: the picture waits for all six canvases.
    expect(page.locator(".detail-card .detail-echart canvas")).to_have_count(6)
  baseline.matches(page, name_of("nereids-home", size, scheme))


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("size", SIZES)
def test_a_nereid_s_screen_matches_its_baseline(lists_page, size, scheme):
  opened, expect = lists_page
  page = navigation.detail(opened(size, scheme, status=(200, STATUS), detail=navigation.FLUX, start=navigation.ROUTE))
  expect(page.locator("#detail-body")).to_be_visible()
  # Live and the time: the shell's status bar (#2944), on a phone too (#2947).
  expect(page.locator("#shell-live")).to_be_visible()
  expect(page.locator("#nereid")).not_to_have_attribute("data-loading", "")
  if size[0] >= 1280:
    expect(page.locator(".detail-card .detail-echart canvas")).to_have_count(6)
  baseline.matches(page, name_of("nereids-detail", size, scheme))


# The Environments' data in this file's frozen time: the times are written against NOW, never the wall clock, so the picture
# does not move with the day it is taken. pr-2291 expires two days and a half after NOW.
EXPIRES = "2026-11-27T08:30:00Z"


def environments_api():
  # shop-dev serves three Projects (#3444): one whose team may deploy, one whose team does not exist yet, one removed by hand.
  org = {"kind": "Organization", "id": "org-acme"}
  served = {**navigation.environment("shop-dev"), "spec": {"owner": org, "serves": [{"kind": "Project", "id": f"prj-{each}"} for each in ("shop", "cart", "web")]}}
  tree = [{"metadata": {"name": f"prj-{each}"}, "spec": {"name": each, "parent": org}} for each in ("shop", "cart", "web")]
  deployers = [{"project": "prj-shop", "name": "shop", "state": "bound", "binding": "b1", "team": "shop"},
               {"project": "prj-cart", "name": "cart", "state": "notBound", "cause": "TeamMissing", "missingTeam": "cart",
                "reason": "the team cart does not exist", "then": "apply again once it does", "fix": ["nereus teams create cart --owner project/cart"]},
               {"project": "prj-web", "name": "web", "state": "removed"}]
  items = [
    served,
    navigation.environment("pr-2291", "Progressing", owner=("Project", "prj-shop"), expiresAt=EXPIRES, message="the vcluster starts"),
    navigation.environment("staging", owner=("Project", "prj-shop")),
    navigation.environment("billing-dev", owner=("Organization", "acme")),
  ]
  return navigation.desktop_api({**navigation.ENVIRONMENTS, "/v1/environment/environments": (200, {"items": items}),
                                 "/v1/environment/environments/shop-dev": (200, {"object": served, "deployers": deployers}),
                                 "/v1/tenancy/projects": (200, {"items": tree})})


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("size", SIZES)
def test_the_environments_list_matches_its_baseline(lists_page, size, scheme):
  opened, expect = lists_page
  page = navigation.environments(navigation.home(opened(size, scheme, api=environments_api())))
  expect(page.locator("#env-attention-title")).to_have_text("Attention · 2")
  # The second line says what each serves and when it expires (#3586); the NAME comes with the Projects, read last.
  expect(page.locator("#env-attention .nk-swipe", has_text="shop-dev").locator(".nk-pane-row-meta")).to_have_text("project/shop +2 · never expires")
  if size[0] >= 1280:
    # The Split (#2945): the first row's Environment opens beside the list, with its Kubernetes version among its facts.
    expect(page.locator("#env-facts dd").nth(2)).to_have_text("1.36.2")
    expect(page.locator("#env-health-memory .nk-tile-value")).to_have_text("41%")
    expect(page.locator("#wl-title")).to_be_visible()
    expect(page.locator("#env-serves .env-deploy")).to_have_text(["Can't deploy", "Deploys", "Removed"])
  baseline.matches(page, name_of("environments-list", size, scheme))


def test_a_phone_s_environment_passes_neither_the_window_nor_its_cards(lists_page):
  """#3037: on a phone the Environment's item, its Workloads' table included (#3036), fits the window and its cards."""
  opened, expect = lists_page
  page = navigation.environments(navigation.home(opened((390, 844), "light", api=environments_api())))
  page.locator("#env-attention a.nk-pane-row", has_text="shop-dev").click()
  expect(page.locator("#wl-table tbody tr")).to_have_count(4)
  expect(page.locator("#env-one")).not_to_have_attribute("data-loading", "")
  baseline.assert_no_overflow(page)
  # Its table is there once the card's one line is opened (#3586).
  page.locator("#wl-fold").click()
  expect(page.locator("#wl-table")).to_be_visible()
  baseline.assert_no_overflow(page)


# New environment (#3201; five steps since #3296): the dialog at each step, on the Split's size and the phone's. A person
# in acme, so the context holds its Projects; Change ticks shop and web in the context panel's multi mode.
CREATE_SIZES = [(390, 844), (1440, 900)]


def create_module():
  return load("portal_environment_create", HERE / "test_portal_environment_create_browser.py")


def create_api():
  return {**environments_api(), **create_module().stand()}


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("size", CREATE_SIZES)
def test_the_new_environment_dialog_matches_its_baselines(lists_page, size, scheme):
  opened, expect = lists_page
  page = navigation.environments(navigation.home(opened(size, scheme, api=create_api(), person=create_module().PERSON)))
  if size[0] >= 1280:
    # The item opens beside the list: its tags are read before the dialog's pictures.
    expect(page.locator("#env-serves .env-deploy")).to_have_text(["Can't deploy", "Deploys", "Removed"])
  page.locator("#shell-fab").click()
  page.locator("#shell-fab-items .nk-fab-menu-item", has_text="New environment").click()
  dialog = page.locator("dialog.env-wiz")
  expect(dialog.locator(".env-srv-foot [data-act='change']")).to_be_enabled()
  page.locator("body").evaluate("() => document.activeElement && document.activeElement.blur()")
  baseline.matches(page, name_of("environments-create-projects", size, scheme))
  dialog.locator(".env-srv-foot [data-act='change']").click()
  panel = page.locator('#context-panel[data-for="many"]')
  for project in ("p-shop", "p-web"):
    panel.locator(f'.nk-pick-choose[data-id="{project}"]').click()
  panel.locator(".nk-picker-done").click()
  expect(dialog.locator(".env-srv-row")).to_have_count(2)
  page.locator("body").evaluate("() => document.activeElement && document.activeElement.blur()")
  baseline.matches(page, name_of("environments-create-projects-chosen", size, scheme))
  for step in ("mandate", "name", "expiry", "review"):
    dialog.locator('[data-act="next"]').click()
    page.locator("body").evaluate("() => document.activeElement && document.activeElement.blur()")
    baseline.matches(page, name_of(f"environments-create-{step}", size, scheme))


# The rest of #3154's states (#3218): nothing chosen on the Split's size (on a phone, nothing chosen is the list:
# environments-list-390x844), no Environments on the Split's size and the phone's, and the item open on the phone (the
# desktop's is environments-list, the Split opening the first row).
@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_environments_with_nothing_chosen_match_their_baselines(lists_page, scheme):
  opened, expect = lists_page
  page = navigation.environments(navigation.home(opened((1440, 900), scheme, api=environments_api())))
  # The Projects and the signals (the newer Kubernetes of the tiles) are in.
  expect(page.locator("#env-attention .nk-swipe", has_text="shop-dev").locator(".nk-pane-row-meta")).to_have_text("project/shop +2 · never expires")
  expect(page.locator("#env-health-memory .nk-tile-value")).to_have_text("41%")
  page.locator("#env-close").click()
  expect(page.locator("#env-nothing h2")).to_be_visible()
  expect(page.locator("#env-nothing h2")).to_have_text("Pick an environment")
  expect(page.locator("#env-nothing-tiles .nk-tile-label")).to_have_count(4)
  baseline.matches(page, name_of("environments-none-chosen", (1440, 900), scheme))


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("size", CREATE_SIZES)
def test_environments_with_none_match_their_baselines(lists_page, size, scheme):
  opened, expect = lists_page
  api = {**environments_api(), "/v1/environment/environments": (200, {"items": []}), "/v1/environment/workloads": (200, {"items": []})}
  page = navigation.home(opened(size, scheme, api=api))
  navigation.through_the_menu(page, "environments")
  expect(page.locator("#env-empty h2")).to_be_visible()
  expect(page.locator("#env-empty h2")).to_have_text("No environments yet")
  baseline.matches(page, name_of("environments-empty", size, scheme))


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_a_phone_s_environment_item_matches_its_baseline(lists_page, scheme):
  opened, expect = lists_page
  page = navigation.environments(navigation.home(opened((390, 844), scheme, api=environments_api())))
  page.locator("#env-attention a.nk-pane-row", has_text="shop-dev").click()
  expect(page.locator("#wl-table tbody tr")).to_have_count(4)
  expect(page.locator("#env-serves .env-deploy")).to_have_text(["Can't deploy", "Deploys", "Removed"])
  expect(page.locator("#env-one")).not_to_have_attribute("data-loading", "")
  page.locator("body").evaluate("() => document.activeElement && document.activeElement.blur()")
  baseline.matches(page, name_of("environments-item", (390, 844), scheme))


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("size", [(390, 844), (1440, 900)])
def test_the_serves_card_with_its_deployers_matches_its_baseline(lists_page, size, scheme):
  """#3444: the card below the fold, scrolled into the window, with a tag on each row and the warning above them."""
  opened, expect = lists_page
  page = navigation.environments(navigation.home(opened(size, scheme, api=environments_api())))
  if size[0] < 600:
    page.locator("#env-attention a.nk-pane-row", has_text="shop-dev").click()
  expect(page.locator("#env-serves .env-deploy")).to_have_text(["Can't deploy", "Deploys", "Removed"])
  # The person may not create the team (nothing answers can-i): who to ask and the link, never Bind again (#3516, NDS M3).
  expect(page.locator("#env-serves-stuck-rows button")).to_have_text(["Open teams"])
  expect(page.locator("#env-one")).not_to_have_attribute("data-loading", "")
  page.locator("#env-serves").scroll_into_view_if_needed()
  page.locator("body").evaluate("() => document.activeElement && document.activeElement.blur()")
  baseline.matches(page, name_of("environments-serves", size, scheme))
