"""Screenshot baselines of your profile (#2954, the hub of #4373): the hub, and its sections as they stand on a stand-in API with fixed
data (the webpush Reef's real screens among them), inside the real portal at 1440 x 900 and 390 x 844, in light and in dark, with
the clock frozen, motion reduced and the caret hidden. NEREUS_UPDATE_BASELINES=1 writes them again (docs/agent/decks.md,
Screenshot baselines). Skips when there is no browser."""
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


# Each baseline: the address it opens, and what is there once it is drawn.
SECTIONS = {
  "profile-hub": ("#/profile", "#profile-rows .nk-pane-row"),
  "profile-sign-in": ("#/profile/sign-in", "#profile-sign-ins [data-sign-in]"),
  "profile-access": ("#/profile/access", "#profile-places .nk-setting"),
  "profile-devices": ("#/profile/devices", "#profile nereus-device-list [data-action=remove]"),
  "profile-notifications": ("#/profile/notifications", "#profile nereus-devices [data-kind=ready]"),
  "profile-preferences": ("#/profile/preferences", "#profile-cards [data-item=menu]"),
}


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("name", SECTIONS)
def test_the_profile_matches_its_baseline(still_page, monkeypatch, name, size, scheme):
  """matches() also refuses, on a phone, a piece that passes the window or its card (#3037)."""
  opened, expect = still_page
  items = [profile.notifications_tab(monkeypatch), profile.devices_tab(monkeypatch), profile.APPROVALS]
  page = opened(profile.navigation.Stand(items, api=profile.ALL, person=profile.PERSON), size, scheme, NOW)
  page.locator("#tabs:not([hidden])").wait_for()
  address, drawn = SECTIONS[name]
  page.evaluate(f"location.hash = '{address}'")
  if size[0] >= 840 or name == "profile-hub":
    expect(profile.says(page, "devices")).to_have_text("2 browsers · 1 machine")
    expect(profile.says(page, "sign-in")).to_have_text("1 of 2 ways to sign in linked")
  page.locator(drawn).first.wait_for()
  expect(page.locator("#profile-split")).to_have_attribute("data-panes", "two" if size[0] >= 840 else "one")
  baseline.matches(page, baseline.split_name(name, size, scheme))
