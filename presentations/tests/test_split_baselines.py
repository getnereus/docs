"""One screenshot baseline per screen on the Split (#2954, the checks of the redesign #2942): every screen the frame check
(scripts/checks/frame-ratchet) finds in a frame of the kit is named here with its baseline, and each baseline has its four
PNGs in baselines/: 1440 x 900 and 390 x 844, in light and in dark. A new screen on the Split fails here until it gets a
baseline test of its own beside the others (docs/agent/decks.md, Screenshot baselines). No browser: it reads the files."""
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
  f"{PORTAL}#status": ["nereids-home"],  # test_portal_lists_baseline_browser.py
  f"{PORTAL}#environments": ["environments-list"],  # test_portal_lists_baseline_browser.py
  f"{PORTAL}#settings": ["settings-general"],  # test_settings_baseline_browser.py
  f"{PORTAL}#workload": "one workload of an Environment, a single pane with no list of its own: Environments' baseline holds its frame",
  "controllers/openfga/ui/approvals.js": ["approvals-decide"],  # test_approvals_baseline_browser.py, test_approvals_desktop_browser.py
  "controllers/leagore/ui/drive.js": ["presentations-sessions"],  # test_presentations_baseline_browser.py
  "controllers/leagore/ui/decks.js": ["presentations-decks"],  # test_presentations_baseline_browser.py
  "controllers/leagore/ui/staff.js": ["presentations-staff"],  # test_presentations_baseline_browser.py
  "controllers/reference/ui/usage.js": ["usage-dayoffs"],  # test_usage_shell_browser.py
  "controllers/webpush/ui/device-list.js": ["profile-devices"],  # test_profile_baseline_browser.py
  "controllers/webpush/ui/devices.js": "Settings' Notifications tab: the deck tests have no stand-in for its preferences routes yet",
}
FORMS = ["desktop-1440x900-light", "desktop-1440x900-dark", "390x844-light", "390x844-dark"]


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
