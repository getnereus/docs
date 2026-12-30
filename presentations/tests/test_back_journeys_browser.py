"""Back returns where the person came from (#3513, NDS NV2 and NV3, nds/guidelines/navigation) in the real portal (index.html,
app.js, back.js, the screens) on the Organizations' stand-in API (test_organizations_browser.py): each journey of the
guideline's entry.yaml, on a phone and on a desktop, by the shell's arrow and by the browser's own back; the control that
leaves says where it goes; after the arrow nothing of what was left is behind; a reload keeps the step; an Environment
chosen on its own screen has no arrow side by side; an item's close goes to its list. NEREUS_SHOTS keeps pictures.
Skips when there is no browser."""
import importlib.machinery
import importlib.util
import os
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


roles = load("roles_browser", HERE / "test_roles_browser.py")
org = roles.org
still_page = org.baseline.still_page
NOW, PHONE, DESK = org.NOW, org.PHONE, org.DESK
IDS = {"organization": org.ORG, "payments": org.PAY, "oncall": org.ONCALL, "administrators": org.ADMINS}
EVERY = yaml.safe_load((REPO / "nds/guidelines/navigation/entry.yaml").read_text())["journeys"]
JOURNEYS = [journey for journey in EVERY if "leave" not in journey]
# From a table to its item and back (#4689, NDS NV7): on a desktop alone, by the item's own way back, on many roles.
TABLES = [journey for journey in EVERY if "leave" in journey]
WIDTHS = {"phone": PHONE, "desktop": DESK}
SIZES = pytest.mark.parametrize("size", [PHONE, DESK], ids=["phone", "desktop"])


def at_its_sizes(journeys):
  """Each journey on a phone and on a desktop, or at the one size it names: a Project's lists are tables on a desktop (#4695)."""
  return pytest.mark.parametrize("journey, size", [pytest.param(each, size, id=f"{each['name']}-{at}") for each in journeys
                                                   for at, size in WIDTHS.items() if each.get("size", at) == at])


def opened_from_a_project(kind, size):
  """The journey of a team or an Environment opened from a Project, at this size."""
  return next(each for each in JOURNEYS if each["name"].startswith(f"{kind} opened from a Project") and WIDTHS[each["size"]] == size)


SHOTS = os.environ.get("NEREUS_SHOTS")


def named(text):
  """A journey's route or selector with the stand-in's ids in place of {names}."""
  return re.sub(r"\{(\w+)\}", lambda match: IDS[match.group(1)], text)


def shot(page, name):
  if SHOTS:
    page.screenshot(path=str(pathlib.Path(SHOTS) / f"{name}-{page.viewport_size['width']}.png"))


def walked(opened, expect, journey, size):
  """The portal at the journey's start, then each click; the page, at the route the last one opens."""
  stand = org.org_stand()
  page = opened(stand, size, "light", NOW, named(journey["start"]))
  page.stand_url = stand.url
  # The first screen is read, its skeleton gone: the portal's start is no part of an assertion's time.
  screen = journey["start"].split("/")[1]
  page.locator(f'#{screen}:not([hidden]) [id$="-split"]:not([data-loading])').first.wait_for()
  for at, click in enumerate(journey["clicks"], start=1):
    control = page.locator(named(click)).first
    if at == len(journey["clicks"]):
      # NV3: the control's words, or its title, say where it goes.
      expect(control).to_be_visible()
      said = f"{control.inner_text()} {control.get_attribute('title') or ''}"
      assert journey["says"] in said, said
    control.click()
  is_at(page, expect, journey["opens"])
  expect(page.locator("#app-back")).to_be_visible()
  return page


def is_at(page, expect, route):
  expect(page).to_have_url(f"{page.stand_url}/{named(route)}")


@at_its_sizes(JOURNEYS)
def test_a_journey_s_back_reaches_where_it_came_from(still_page, journey, size):
  opened, expect = still_page
  page = walked(opened, expect, journey, size)
  shot(page, "opened-" + journey["name"].replace(" ", "-"))
  for route in journey["back"]:
    page.locator("#app-back").click()
    is_at(page, expect, route)
  shot(page, "back-" + journey["name"].replace(" ", "-"))
  if journey["clicks"]:
    # The browser's own forward finds what was left still ahead, never behind: its back leaves nothing to bounce to.
    page.go_forward()
    is_at(page, expect, journey["opens"])
    page.go_back()
    is_at(page, expect, journey["back"][-1])


@at_its_sizes([each for each in JOURNEYS if each["clicks"]])
def test_the_browser_s_own_back_reaches_the_same_place_and_a_reload_keeps_it(still_page, journey, size):
  opened, expect = still_page
  page = walked(opened, expect, journey, size)
  page.go_back()
  is_at(page, expect, journey["back"][0])
  page.go_forward()
  is_at(page, expect, journey["opens"])
  # A live reload crosses the sign-in's redirect and comes back on an entry with no state: the step is in the tab's storage.
  page.evaluate('() => window.history.replaceState(null, "", window.location.href)')
  page.reload()
  expect(page.locator("#app-back")).to_be_visible()
  is_at(page, expect, journey["opens"])
  page.locator("#app-back").click()
  is_at(page, expect, journey["back"][0])


@SIZES
def test_a_team_s_tabs_keep_the_step_and_one_back_leaves_the_team_then_the_project(still_page, size):
  """Item 21: from the opened team's other tab the arrow returns to the Project's Teams tab, the team chosen, then out of
  the Project, never through the Teams screen's list."""
  opened, expect = still_page
  page = walked(opened, expect, opened_from_a_project("a team", size), size)
  page.locator('#reef-tabs [data-own="access"]').click()
  is_at(page, expect, "#/teams/open/{oncall}/access")
  page.locator("#app-back").click()
  is_at(page, expect, "#/projects/open/{payments}/teams/{oncall}")
  # What opened it takes the focus again.
  expect(page.locator('#projects-one [data-role="open-team"]' if size == PHONE else named('#projects-rows a[data-id="{oncall}"]'))).to_be_focused()
  page.locator("#app-back").click()
  if size == DESK:
    is_at(page, expect, "#/projects")
    return
  # On a phone the item gives its list back first.
  is_at(page, expect, "#/projects/open/{payments}/teams")
  page.locator("#app-back").click()
  is_at(page, expect, "#/projects/projects/{payments}")


@SIZES
def test_an_environment_chosen_on_its_own_screen_has_no_step_and_gives_its_list_back(still_page, size):
  opened, expect = still_page
  page = walked(opened, expect, opened_from_a_project("an Environment", size), size)
  # Another Environment, chosen here (never the first, which side by side is chosen already): it came from nowhere else.
  page.evaluate("() => { window.location.hash = '#/environments'; }")
  is_at(page, expect, "#/environments")
  expect(page.locator("#app-back")).to_be_hidden()
  page.locator('#env-rows a[href="#/environments/shared-qa"]').first.click()
  is_at(page, expect, "#/environments/shared-qa")
  if size == DESK:
    expect(page.locator("#env-name")).to_have_text("shared-qa")
    expect(page.locator("#app-back")).to_be_hidden()
    return
  page.locator("#app-back").click()
  is_at(page, expect, "#/environments")


def test_an_item_s_close_goes_to_its_list_and_the_arrow_after_it_still_leaves_the_project(still_page):
  """NV4: "‹ Teams" over an opened Project's team is not Back: it gives the list, and Back from there leaves the Project."""
  opened, expect = still_page
  team = opened_from_a_project("a team", PHONE)
  journey = {**team, "clicks": team["clicks"][:4], "says": "payments-oncall", "opens": "#/projects/open/{payments}/teams/{oncall}"}
  page = walked(opened, expect, journey, PHONE)
  page.locator("#projects-one .nk-item-back").click()
  is_at(page, expect, "#/projects/open/{payments}/teams")
  expect(page.locator("#projects-split")).to_have_attribute("data-pane", "list")
  page.locator("#app-back").click()
  is_at(page, expect, "#/projects/projects/{payments}")


def test_the_menu_leaves_with_no_step_and_a_later_open_of_the_same_team_is_not_led_back(still_page):
  opened, expect = still_page
  page = walked(opened, expect, opened_from_a_project("a team", DESK), DESK)
  org.navigation.through_the_menu(page, "teams")
  is_at(page, expect, "#/teams")
  # The Teams list is drawn, so its entry was read before the next address comes.
  expect(page.locator("#app-back")).to_be_hidden()
  page.evaluate("(hash) => { window.location.hash = hash; }", named("#/teams/open/{oncall}"))
  is_at(page, expect, "#/teams/open/{oncall}")
  page.locator("#app-back").click()
  is_at(page, expect, "#/teams/teams/{oncall}")


@pytest.mark.parametrize("by", ["link", "browser"])
@pytest.mark.parametrize("journey", TABLES, ids=[journey["name"] for journey in TABLES])
def test_an_item_s_table_comes_back_as_it_was_left_in_one_step(still_page, journey, by):
  """NV7: one way back, the item's own or the browser's, gives the table on its page, with the focus on the item last seen; a reload
  before it changes nothing."""
  assert journey["size"] == "desktop"
  opened, expect = still_page
  stand = roles.many_stand()
  page = roles.opened_on(opened, stand, DESK, journey["start"])
  page.stand_url = stand.url
  for at, click in enumerate(journey["clicks"], start=1):
    control = page.locator(click)
    expect(control).to_be_visible()
    if at == len(journey["clicks"]):
      said = f"{control.inner_text()} {control.get_attribute('title') or ''}"
      assert journey["says"] in said, said
    control.click()
  is_at(page, expect, journey["opens"])
  expect(page.locator("#roles-name")).to_have_text(journey["opens"].rsplit("/", 1)[1])
  # The way back is the top bar's, one alone (#4691).
  expect(page.locator("#app-back")).to_be_visible()
  expect(page.locator("#roles-back")).to_be_hidden()
  page.reload()
  expect(page.locator("#app-step")).to_be_visible()
  if by == "link" or not journey["clicks"]:
    page.locator(journey["leave"]).click()
  else:
    page.go_back()
  is_at(page, expect, journey["back"][0])
  expect(page.locator(".nk-data-table-foot").first).to_contain_text(journey["shows"])
  expect(roles.row(page, journey["opens"].rsplit("/", 1)[1])).to_be_in_viewport(ratio=1)
