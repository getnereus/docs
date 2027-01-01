"""One screenshot baseline per screen on the Split (#2954, the checks of the redesign #2942): every screen the frame check
(scripts/checks/frame-ratchet) finds in a frame of the kit is named here with its baseline, and each baseline has its four
PNGs in baselines/: 1440 x 900 and 390 x 844, in light and in dark. A new screen on the Split fails here until it gets a
baseline test of its own beside the others (docs/agent/decks.md, Screenshot baselines). These read the files, with no
browser; the last test opens one, for what holds on every Split of the core at any depth (#3512, NDS NV1)."""
import ast
import importlib.machinery
import importlib.util
import pathlib

import pytest

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parents[2]
BASELINES = HERE / "baselines"
PORTAL = "controllers/nereus-portal/static/index.html"

# Each screen on the Split, as the frame check names it: the baselines of its screen (the test file that takes them), or
# the reason it has none of its own.
SCREENS = {
  f"{PORTAL}#home": ["home"],  # test_portal_home_browser.py
  f"{PORTAL}#status": ["nereids-home"],  # test_portal_lists_baseline_browser.py
  f"{PORTAL}#environments": ["environments-list"],  # test_portal_lists_baseline_browser.py
  f"{PORTAL}#profile": ["profile-hub", "profile-sign-in", "profile-access", "profile-devices", "profile-notifications", "profile-preferences"],  # test_profile_baseline_browser.py
  f"{PORTAL}#organizations": ["organizations-list"],  # test_organizations_browser.py
  f"{PORTAL}#projects": ["projects-list"],  # test_projects_browser.py
  f"{PORTAL}#teams": ["teams-list"],  # test_teams_browser.py
  f"{PORTAL}#users": ["users-list"],  # test_users_browser.py
  f"{PORTAL}#roles": ["roles-list"],  # test_roles_browser.py
  f"{PORTAL}#workload": "one workload of an Environment, a single pane with no list of its own: Environments' baseline holds its frame",
  "controllers/openfga/ui/approvals.js": ["approvals-decide"],  # test_approvals_baseline_browser.py, test_approvals_desktop_browser.py
  "controllers/leagore/ui/drive.js": ["presentations-sessions"],  # test_presentations_baseline_browser.py
  "controllers/leagore/ui/decks.js": ["presentations-decks"],  # test_presentations_baseline_browser.py
  "controllers/leagore/ui/staff.js": ["presentations-staff"],  # test_presentations_baseline_browser.py
  "controllers/reference/ui/checks.js": ["checks-live"],  # test_checks_live_browser.py
  "controllers/reference/ui/usage.js": ["usage-dayoffs"],  # test_usage_shell_browser.py
  "controllers/webpush/ui/device-list.js": "the frame an older portal gives it: this one draws its Browsers card in Your profile (#4373), profile-devices",
  "controllers/webpush/ui/devices.js": "Settings' Notifications tab: the deck tests have no stand-in for its preferences routes yet",
}
PHONE = (390, 844)
FORMS = ["desktop-1440x900-light", "desktop-1440x900-dark", "390x844-light", "390x844-dark"]


def load(name, path):
  loader = importlib.machinery.SourceFileLoader(name, str(path))
  module = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
  loader.exec_module(module)
  return module


org = load("organizations_browser", HERE / "test_organizations_browser.py")
still_page = org.baseline.still_page


def frame_check():
  loader = importlib.machinery.SourceFileLoader("frame_ratchet", str(REPO / "scripts" / "checks" / "frame-ratchet"))
  module = importlib.util.module_from_spec(importlib.util.spec_from_loader("frame_ratchet", loader))
  loader.exec_module(module)
  return module


def test_every_screen_on_the_split_is_named_with_its_baseline():
  framed = {screen for screen, in_frame in frame_check().scan(REPO).items() if in_frame}
  assert framed == set(SCREENS), "a screen on the Split gets a baseline test and its line in SCREENS; one that left the Split loses its line"


@pytest.mark.parametrize("name", sorted(name for names in SCREENS.values() if isinstance(names, list) for name in names))
def test_a_screen_s_baseline_has_both_sizes_in_both_schemes(name):
  missing = [f"{name}-{form}.png" for form in FORMS if not (BASELINES / f"{name}-{form}.png").is_file()]
  assert not missing, f"no baseline {missing} in {BASELINES}: its test writes them with NEREUS_UPDATE_BASELINES=1 (docs/agent/decks.md)"



# Where each screen on the Split opens an item on a phone and checks that every piece fits (#3037), as <file>::<test>, or
# why it has none. Keyed like SCREENS, so a new screen on the Split names its test here too.
ITEMS_ON_A_PHONE = {
  f"{PORTAL}#home": "cards with no item of their own: each opens its own screen, and the baseline checks that every piece fits",
  f"{PORTAL}#status": "test_portal_lists_baseline_browser.py::test_a_nereid_s_screen_matches_its_baseline",
  f"{PORTAL}#environments": "test_portal_lists_baseline_browser.py::test_a_phone_s_environment_passes_neither_the_window_nor_its_cards",
  f"{PORTAL}#profile": "test_profile_baseline_browser.py::test_the_profile_matches_its_baseline",
  f"{PORTAL}#organizations": "test_organizations_browser.py::test_a_project_and_a_team_open_on_their_screens_and_back_returns_to_the_tab_and_item",
  f"{PORTAL}#projects": "test_projects_browser.py::test_open_makes_the_project_s_tabs_a_sub_project_opens_over_it_and_back_returns",
  f"{PORTAL}#teams": "test_teams_browser.py::test_open_makes_the_team_s_tabs_and_back_returns_to_the_tab_the_item_and_the_filter",
  f"{PORTAL}#users": "test_users_browser.py::test_the_list_of_the_users_and_one_s_profile_teams_and_access",
  f"{PORTAL}#roles": "test_roles_browser.py::test_the_list_of_the_roles_and_one_with_its_rules_and_who_has_it",
  f"{PORTAL}#workload": "one workload of an Environment, a single pane with no list of its own and no baseline",
  "controllers/openfga/ui/approvals.js": "test_approvals_baseline_browser.py::test_a_phone_s_request_passes_neither_the_window_nor_its_cards",
  "controllers/leagore/ui/drive.js": "test_presentations_baseline_browser.py::test_a_phone_s_item_passes_neither_the_window_nor_its_cards",
  "controllers/leagore/ui/decks.js": "test_presentations_baseline_browser.py::test_a_phone_s_item_passes_neither_the_window_nor_its_cards",
  "controllers/leagore/ui/staff.js": "test_presentations_baseline_browser.py::test_a_phone_s_item_passes_neither_the_window_nor_its_cards",
  "controllers/reference/ui/checks.js": "test_checks_live_browser.py::test_a_phone_s_run_passes_neither_the_window_nor_its_cards",
  "controllers/reference/ui/usage.js": "test_usage_shell_browser.py::test_a_phone_s_day_off_passes_neither_the_window_nor_its_cards",
  "controllers/webpush/ui/device-list.js": "the frame an older portal gives it: this one draws its Browsers card in Your profile (#4373)",
  "controllers/webpush/ui/devices.js": "Settings' Notifications tab: the deck tests have no stand-in for its preferences routes yet",
}
CHECKS = {"assert_no_overflow", "matches"}


def called(function):
  """The names a function calls, as name() or module.name()."""
  return {node.func.attr if isinstance(node.func, ast.Attribute) else getattr(node.func, "id", None)
          for node in ast.walk(function) if isinstance(node, ast.Call)}


def function_of(test_file, name):
  tree = ast.parse((HERE / test_file).read_text())
  return next((node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == name), None)


def test_the_comparison_checks_on_a_phone_that_every_piece_fits():
  """#3037: matches(), the comparison every baseline goes through, calls assert_no_overflow, which runs OVERFLOW."""
  assert "assert_no_overflow" in called(function_of("test_approvals_baseline_browser.py", "matches"))
  assert "overflow_offenders" in called(function_of("test_approvals_baseline_browser.py", "assert_no_overflow"))


def test_the_comparison_checks_that_no_time_is_drawn_raw():
  """#3516, NDS M4: matches() calls assert_no_raw_time at every size, never only on a phone."""
  matches = function_of("test_approvals_baseline_browser.py", "matches")
  # A statement of matches' own body, so no condition leaves a size out.
  own = {node.value.func.id for node in matches.body if isinstance(node, ast.Expr) and isinstance(node.value, ast.Call) and isinstance(node.value.func, ast.Name)}
  assert "assert_no_raw_time" in own


def test_every_screen_on_the_split_opens_an_item_on_a_phone_and_checks_it():
  assert set(ITEMS_ON_A_PHONE) == set(SCREENS), "a screen on the Split names the test that opens its item on a phone, or why it has none"
  for screen, test in ITEMS_ON_A_PHONE.items():
    if "::" not in test:
      continue
    test_file, name = test.split("::")
    function = function_of(test_file, name)
    assert function is not None, f"{screen}: no {name} in {test_file}"
    assert called(function) & CHECKS, f"{screen}: {name} checks nothing with assert_no_overflow"


def test_the_browser_of_the_baselines_draws_each_frame_whole():
  """#3277: the browser every baseline is taken in starts with RASTER. Without it Chrome paints only the piece of a tile
  that changed over what the tile held, so the edge pixels of a shape near that piece depend on which focus rings got a
  frame of their own on the keyboard's path, and that is the machine's load. #3589: it is the full Chromium alone, never
  the headless shell nor the system's Chrome, which draw a fallback font's glyph at another width."""
  loader = importlib.machinery.SourceFileLoader("portal_navigation", str(HERE / "test_portal_navigation_browser.py"))
  navigation = importlib.util.module_from_spec(importlib.util.spec_from_loader("portal_navigation", loader))
  loader.exec_module(navigation)
  launches = []

  class Chromium:
    def launch(self, **options):
      launches.append(options)
      return "browser"

  class Playwright:
    chromium = Chromium()

  assert navigation.chromium(Playwright()) == "browser"
  assert [launch.get("channel") for launch in launches] == ["chromium"]
  assert all(navigation.RASTER in launch.get("args", []) for launch in launches)
  assert navigation.RASTER == "--disable-partial-raster"


@pytest.mark.parametrize("message", ["Executable doesn't exist", ""])
def test_with_no_chromium_the_baselines_fail_and_never_fall_back(message):
  """#3589: a missing Chromium never opens another browser. #3591: it fails with the command that installs it, never
  skips: a skip left `make test-integration-browser` green with every baseline unchecked."""
  loader = importlib.machinery.SourceFileLoader("portal_navigation", str(HERE / "test_portal_navigation_browser.py"))
  navigation = importlib.util.module_from_spec(importlib.util.spec_from_loader("portal_navigation", loader))
  loader.exec_module(navigation)
  launches = []

  class Chromium:
    def launch(self, **options):
      launches.append(options)
      raise RuntimeError(message)

  class Playwright:
    chromium = Chromium()

  # Caught as BaseException: pytest.skip's exception is no subclass of pytest.fail's, so a skip would leave this test
  # skipped (green) instead of red.
  with pytest.raises(BaseException) as raised:
    navigation.chromium(Playwright())
  assert raised.type is pytest.fail.Exception, f"a missing Chromium must fail, not {raised.type.__name__}"
  assert "`uvx playwright==1.66.0 install chromium`" in str(raised.value)
  assert [launch.get("channel") for launch in launches] == ["chromium"]


def test_the_comparison_waits_for_the_portal_s_menu():
  """#3277: matches() waits for the mark app.js puts on the menu once the reefs' screens are in, so no picture is taken
  of a portal with no menu and no FAB yet."""
  text = (HERE / "test_approvals_baseline_browser.py").read_text()
  assert "page.wait_for_function(FRAMED)" in ast.get_source_segment(text, function_of("test_approvals_baseline_browser.py", "matches"))
  assert 'menu.hasAttribute("data-ready")' in text
  assert 'setAttribute("data-ready", "")' in (REPO / "controllers/nereus-portal/static/app.js").read_text()


# The core's screens a person goes down in: the route, the row to choose, its Open and the rows of what it opens.
DEPTHS = {
  "organizations": ("#/organizations", f'#org-rows [data-id="{org.ORG}"]', '#org-one [data-role="open-org"]', "#org-rows [data-id]"),
  "projects": ("#/projects", f'#projects-rows [data-id="{org.PAY}"]', '#projects-one [data-role="open"]', "#projects-rows [data-id]"),
  "teams": ("#/teams", f'#teams-rows [data-id="{org.PAYMENTS}"]', '#teams-one [data-role="open"]', "#teams-rows [data-id]"),
}
REEFS = [{"reef": f"extra-{n}", "tab": f"Extra {n}", "element": f"nereus-extra-{n}", "module": "x.js", "icon": "nowhere"} for n in range(2)]


@pytest.mark.parametrize("language", ["en", "pt-BR"])
@pytest.mark.parametrize("mode", ["drawer", "bar"])
@pytest.mark.parametrize("screen", sorted(DEPTHS))
def test_on_a_phone_the_menu_is_in_the_window_at_every_depth(still_page, screen, mode, language):
  """#3512 (NDS NV1): the list, an item chosen, the item opened and one of its own chosen. With more than five destinations
  the menu button is on the top row, left of the context and above the back arrow; with five or fewer the bar at the bottom
  is the menu, and there is no button: never two menus on one screen."""
  opened, expect = still_page
  stand = org.org_stand()
  if mode == "drawer":
    stand.reads["/v1/screens"] = (200, {"items": REEFS})
  else:
    # With the Home (#4851) the portal's own are six where the environment Reef is installed: five without it, a bar.
    stand.reads["/v1/environment/environments"] = (404, {"error": {"code": "ReefMissing", "message": "the environment Reef is not installed"}})
  route, row, open_button, inner = DEPTHS[screen]
  page = opened(stand, PHONE, "light", org.NOW, route)
  expect(page.locator("html")).to_have_attribute("data-nav", mode)
  page.locator("#tabs[data-ready]").wait_for(state="attached")
  page.locator(f'[data-language="{language}"]').first.dispatch_event("click")
  expect(page.locator("html")).to_have_attribute("lang", language)

  def menu_shows(deep):
    expect(page.locator("#app-back")).to_be_visible(visible=deep)
    if mode == "bar":
      expect(page.locator("#tabs")).to_be_in_viewport(ratio=1)
      expect(page.locator("#menu")).to_be_hidden()
      return
    expect(page.locator("#menu")).to_be_in_viewport(ratio=1)
    expect(page.locator("#avatar")).to_be_hidden()
    page.wait_for_function("""(deep) => {
      const box = (id) => document.getElementById(id).getBoundingClientRect();
      const menu = box("menu"), crumb = box("context-crumb"), back = box("app-back");
      return menu.width >= 44 && menu.height >= 44 && menu.right <= crumb.left && (!deep || menu.bottom <= back.top);
    }""", arg=deep)

  page.locator(row).first.wait_for()
  menu_shows(False)
  page.locator(row).first.click()
  page.locator(open_button).first.wait_for()
  menu_shows(True)
  page.locator(open_button).first.click()
  page.locator("#reef-tabs [data-own]").first.wait_for()
  menu_shows(True)
  page.locator(inner).first.click()
  expect(page.locator(".nk-split:visible")).to_have_attribute("data-pane", "item")
  menu_shows(True)
