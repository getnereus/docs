"""Screenshot baselines of the profile's Devices tab (#2954, the checks of the redesign #2942; the screen is #2952): the
webpush Reef's real device-list.js on the kit's Split inside the real portal's profile page, on a stand-in API with fixed
data, at 1440 x 900 and 390 x 844, in light and in dark, with the clock frozen, motion reduced and the caret hidden. Side by
side this device is chosen; a phone shows the list. The Profile tab is cards, a layout of its own
(scripts/checks/frame-allowlist). NEREUS_UPDATE_BASELINES=1 writes them again (docs/agent/decks.md, Screenshot baselines).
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
profile = load("portal_profile", HERE / "test_portal_profile_browser.py")
still_page = baseline.still_page
# This copy of the comparison only: the faint pixels the shell leaves from one load to the next, as Approvals allows (#2994),
# and the ring of the account at the menu's foot, chosen on this page, which lands on one of two antialiased edges (six
# pixels at its left, one load in four or so), the noise Usage allows for the top bar's action (#3029).
baseline.PIXELS = 12
# The frozen clock: half an hour after the newest push of the stand's devices.
NOW = "2026-12-02T10:30:00Z"
SIZES = [(1440, 900), (390, 844)]


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("size", SIZES)
def test_devices_matches_its_baseline(still_page, monkeypatch, size, scheme):
  opened, expect = still_page
  item = profile.devices_tab(monkeypatch)
  page = opened(profile.navigation.Stand([item, profile.APPROVALS], api=profile.API), size, scheme, NOW)
  page.locator("#tabs:not([hidden])").wait_for()
  page.evaluate("location.hash = '#/profile/devices'")
  screen = profile.screen(page)
  expect(screen.locator(".nk-pane-row")).to_have_count(4)
  expect(page.locator('#reef-tabs [data-own="devices"]')).to_have_attribute("aria-selected", "true")
  frame = screen.locator(".nk-split")
  expect(frame).not_to_have_attribute("data-loading", "")
  expect(frame).to_have_attribute("data-panes", "two" if size[0] >= 840 else "one")
  if size[0] >= 840:
    expect(screen.locator(".nk-item-head .nk-item-title")).to_be_visible()
  baseline.matches(page, baseline.split_name("profile-devices", size, scheme))


def test_a_phone_s_device_passes_neither_the_window_nor_its_cards(still_page, monkeypatch):
  """#3037: on a phone one device, opened from the profile's Devices, fits the window and its cards."""
  opened, expect = still_page
  item = profile.devices_tab(monkeypatch)
  page = opened(profile.navigation.Stand([item, profile.APPROVALS], api=profile.API), (390, 844), "light", NOW)
  page.locator("#tabs:not([hidden])").wait_for()
  page.evaluate("location.hash = '#/profile/devices'")
  screen = profile.screen(page)
  screen.locator(".nk-pane-row").first.click()
  expect(screen.locator(".nk-item-head .nk-item-title")).to_be_visible()
  expect(screen.locator(".nk-pane-list")).to_be_hidden()
  baseline.assert_no_overflow(page)
