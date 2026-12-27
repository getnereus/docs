"""How the end-to-end tests of the presentations reef go through the portal's menu (#3787), on the portal's stand: test/lib/portal_menu.py
alone, and the steps of test/e2e/presentations-final that use it. A change of the menu that breaks them fails here, not in a cluster.
Skips when there is no browser."""
import pathlib
import sys

import pytest
import test_portal_navigation_browser as navigation

portal_page = navigation.portal_page
REPO = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "test" / "lib"))
import portal_menu  # noqa: E402

final = navigation.load("presentations_final", REPO / "test" / "e2e" / "presentations-final")
FEW = navigation.PRESENTATIONS
MANY = [*navigation.PRESENTATIONS, navigation.TIDE, navigation.USAGE, *navigation.MORE]
# The menu in each of its forms: a phone's bar and its drawer (the size of the end-to-end tests' phone), away and pinned.
FORMS = [
  pytest.param(FEW, (390, 664), "bar", id="bar"), pytest.param(MANY, (390, 664), "drawer", id="drawer"),
  pytest.param(MANY, (820, 1180), "away", id="away"), pytest.param(MANY, (1920, 1080), "pinned", id="pinned"),
]


def at(opened, expect, items, size, form):
  page = opened(items, width=size[0], height=size[1], touch=size[0] < 600)
  page.locator("#tabs[data-ready]").wait_for(state="attached")
  # On a phone the count of entries chooses, from 600 px the width (nav.js).
  expect(page.locator("html")).to_have_attribute("data-nav" if size[0] < 600 else "data-menu", form)
  return page


def shown(page, expect, name):
  expect(page.locator(f'#tabs [data-tab="{name}"]')).to_have_attribute("aria-current", "page")


@pytest.mark.parametrize("items, size, form", FORMS)
def test_the_end_to_end_steps_reach_a_tab_leave_it_and_come_back(portal_page, items, size, form):
  opened, expect = portal_page
  page = at(opened, expect, items, size, form)
  for tab in ("Sessions", "Decks"):
    final.destination_tab(page, tab)
    shown(page, expect, "presentations")
    expect(page.get_by_role("tab", name=tab)).to_have_attribute("aria-selected", "true")
    final.leave_destination(page)
    shown(page, expect, "status")


@pytest.mark.parametrize("items, size, form", FORMS[1:])
def test_a_panel_open_already_its_own_or_another_area_s_is_no_obstacle(portal_page, items, size, form):
  opened, expect = portal_page
  page = at(opened, expect, items, size, form)
  for area, name in (("work", "presentations"), ("work", "status"), ("work", "presentations")):
    navigation.open_menu(page)
    button = page.locator(f'#tabs button[data-area="{area}"]')
    # A phone's drawer opens with the area of the open screen expanded already (#4374).
    if button.get_attribute("aria-expanded") == "false":
      button.click()
    expect(page.locator(f'#tabs [data-panel-of="{area}"]')).to_be_visible()
    portal_menu.open_destination(page, name)
    shown(page, expect, name)
