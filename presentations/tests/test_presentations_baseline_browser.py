"""Screenshot baselines of the presentations Reef's three screens (#2954, the checks of the redesign #2942; the screens are
#2949): Sessions, Decks and Staff on the kit's Split, leagore's real drive.js, decks.js, staff.js and frame.js inside the
real portal on a stand-in API with fixed data, at 1440 x 900 and 390 x 844, in light and in dark, with the clock frozen,
motion reduced and the caret hidden. Side by side Sessions and Staff open their first row and Decks has nothing chosen; a
phone shows the list. A deck's ⋮ and the open Session's ⋮, the kit's menus (#3228), open at both sizes. NEREUS_UPDATE_BASELINES=1 writes them again (docs/agent/decks.md, Screenshot baselines). Skips when
there is no browser."""
import pathlib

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
split = load("presentations_split", HERE / "test_presentations_split_browser.py")
still_page = baseline.still_page
# This copy of the comparison only: the faint pixels the shell leaves from one load to the next, as Approvals allows (#2994),
# and the shell's FAB (#3153), which lands on one of two antialiased edges, as Usage allows (#3029).
baseline.PIXELS = 12
# The frozen clock: a day after the newest Session of the stand ended.
NOW = "2026-12-02T10:30:00Z"
SIZES = [(1440, 900), (390, 844)]
SCREENS = {"sessions": (0, "nereus-presentations-drive"), "decks": (1, "nereus-presentations-decks"), "staff": (2, "nereus-presentations-staff")}


def shown(still_page, screen, size, scheme):
  """The Reef's screen of that name, its list drawn; side by side, its item's pane too."""
  opened, expect = still_page
  tab, element = SCREENS[screen]
  page = opened(split.Stand(), size, scheme, NOW)
  destination = page.locator('#tabs [data-tab="presentations"]')
  destination.wait_for(state="attached")
  page.locator("#tabs").wait_for(state="visible")
  split.navigation.through_the_menu(page, "presentations")
  if tab:
    page.locator("#reef-tabs [role=tab]").nth(tab).click()
  expect(page.locator("#reef-tabs [role=tab]").nth(tab)).to_have_attribute("aria-selected", "true")
  frame = page.locator(f"{element} .nk-split")
  expect(frame).not_to_have_attribute("data-loading", "")
  expect(frame.locator(".nk-pane-row").first).to_be_visible()
  expect(frame).to_have_attribute("data-panes", "two" if size[0] >= 840 else "one")
  return page, expect, element


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("size", SIZES)
def test_sessions_matches_its_baseline(still_page, size, scheme):
  page, expect, element = shown(still_page, "sessions", size, scheme)
  if size[0] >= 840:
    expect(page.locator(f"{element} .nk-item-head .nk-item-title")).to_contain_text("platform-day")
    expect(page.locator("#shell-fab")).to_have_attribute("aria-label", "New session")
  page.wait_for_timeout(500)
  baseline.matches(page, baseline.split_name("presentations-sessions", size, scheme))


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("size", SIZES)
def test_decks_matches_its_baseline(still_page, size, scheme):
  page, expect, element = shown(still_page, "decks", size, scheme)
  if size[0] >= 840:
    expect(page.locator(f"{element} .nk-nothing h2")).to_have_text("No deck chosen")
    expect(page.locator("#shell-fab")).to_have_attribute("aria-label", "Import deck")
  page.wait_for_timeout(500)
  baseline.matches(page, baseline.split_name("presentations-decks", size, scheme))


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("size", SIZES)
def test_staff_matches_its_baseline(still_page, size, scheme):
  page, expect, element = shown(still_page, "staff", size, scheme)
  if size[0] >= 840:
    expect(page.locator(f"{element} .nk-item-head .nk-item-title")).to_contain_text("platform-day")
  page.wait_for_timeout(500)
  baseline.matches(page, baseline.split_name("presentations-staff", size, scheme))


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("size", SIZES)
def test_a_deck_s_menu_matches_its_baseline(still_page, size, scheme):
  """A deck's ⋮ on its row open (#3228): the kit's menu over the list."""
  page, expect, element = shown(still_page, "decks", size, scheme)
  page.locator(f'{element} .nk-pane-row-wrap:has([data-name="storytelling"]) [data-role=row-more]').click()
  expect(page.locator(f"{element} .nk-menu .nk-menu-item")).to_have_count(3)
  page.wait_for_timeout(500)
  baseline.matches(page, baseline.split_name("presentations-decks-menu", size, scheme))


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_a_session_s_menu_matches_its_baseline_on_a_phone(still_page, scheme):
  """The open Session's ⋮ open (#3228), in the Session's own bar; beside the list its actions are the command bar's (#3800)."""
  size = SIZES[1]
  page, expect, element = shown(still_page, "sessions", size, scheme)
  page.locator(f"{element} [data-role=session]").filter(has_text="platform-day").first.click()
  page.locator(f"{element} [data-role=session-more]").click()
  expect(page.locator(f"{element} .nk-menu .nk-menu-item")).to_have_count(2)
  page.wait_for_timeout(500)
  baseline.matches(page, baseline.split_name("presentations-sessions-menu", size, scheme))


# A phone opens one item of each screen (#3037): every piece fits the window and its card, the tables included (#3036).
ROWS = {"sessions": ("[data-role=session]", "platform-day"), "decks": ("[data-role=deck]", "storytelling"), "staff": ("[data-role=open]", "platform-day")}


@pytest.mark.parametrize("screen", sorted(SCREENS))
def test_a_phone_s_item_passes_neither_the_window_nor_its_cards(still_page, screen):
  page, expect, element = shown(still_page, screen, (390, 844), "light")
  row, name = ROWS[screen]
  page.locator(f"{element} {row}").filter(has_text=name).first.click()
  expect(page.locator(f"{element} .nk-pane-item")).to_be_visible()
  expect(page.locator(f"{element} .nk-pane-list")).to_be_hidden()
  expect(page.locator(f"{element} .nk-split")).not_to_have_attribute("data-loading", "")
  baseline.assert_no_overflow(page)
