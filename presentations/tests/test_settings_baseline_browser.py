"""Screenshot baselines of Settings (#2954, the checks of the redesign #2942; the screen is #2951): the core's Settings on
the kit's Split in the real portal (index.html, app.js, settings.js, kit.css, app.css) on a stand-in API, at 1440 x 900 and
390 x 844, in light and in dark, with the clock frozen, motion reduced and the caret hidden. Side by side its first setting
is chosen; a phone shows the list. NEREUS_UPDATE_BASELINES=1 writes them again (docs/agent/decks.md, Screenshot baselines).
Skips when there is no browser."""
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
navigation = baseline.navigation
still_page = baseline.still_page
# This copy of the comparison only: the faint pixels the shell leaves from one load to the next, as Approvals allows (#2994).
baseline.PIXELS = 4
NOW = "2026-11-24T20:30:00Z"
SIZES = [(1440, 900), (390, 844)]


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("size", SIZES)
def test_general_matches_its_baseline(still_page, size, scheme):
  opened, expect = still_page
  page = opened(navigation.Stand([]), size, scheme, NOW)
  page.locator("#tabs:not([hidden])").wait_for()
  page.evaluate("location.hash = '#/settings'")
  expect(page.locator("#set-rows .nk-pane-row")).to_have_count(7)
  expect(page.locator('#reef-tabs [data-own="general"]')).to_have_attribute("aria-selected", "true")
  if size[0] >= 840:
    # Side by side the first setting is chosen, with its control.
    expect(page.locator("#set-name")).to_have_text("Theme")
    expect(page.locator("#set-control [data-value]")).to_have_count(3)
  else:
    expect(page.locator("#set-split")).to_have_attribute("data-pane", "list")
  baseline.matches(page, baseline.split_name("settings-general", size, scheme))


def test_a_phone_s_setting_passes_neither_the_window_nor_its_cards(still_page):
  """#3037: on a phone one setting, opened from the list, fits the window and its cards."""
  opened, expect = still_page
  page = opened(navigation.Stand([]), (390, 844), "light", NOW)
  page.locator("#tabs:not([hidden])").wait_for()
  page.evaluate("location.hash = '#/settings'")
  page.locator("#set-rows .nk-pane-row").first.click()
  expect(page.locator("#set-name")).to_have_text("Theme")
  expect(page.locator("#set-split")).to_have_attribute("data-pane", "item")
  baseline.assert_no_overflow(page)
