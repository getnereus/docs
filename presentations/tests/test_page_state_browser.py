"""A test of the portal that fails on a wait says what its page was at (#4411, page_state.py): run by a pytest of its own, on
the Teams' stand-in API, a portal held on its way up, one that did not start, and a screen whose list is still read."""
import pathlib
import subprocess
import sys

import pytest

HERE = pathlib.Path(__file__).resolve().parent
# The hook as the suite's own conftest.py gives it: a module of that name cannot import it by name.
CONFTEST = f"""import runpy
import sys

sys.path.insert(0, {str(HERE)!r})
pytest_runtest_makereport = runpy.run_path({str(HERE / "conftest.py")!r})["pytest_runtest_makereport"]
"""
TEST = """import importlib.machinery
import importlib.util
import pathlib

path = {path!r}
loader = importlib.machinery.SourceFileLoader("team_delete_browser", path)
delete = importlib.util.module_from_spec(importlib.util.spec_from_loader("team_delete_browser", loader))
loader.exec_module(delete)
still_page = delete.still_page


def test_the_screen_comes(still_page):
  opened, _ = still_page
  stand = delete.Stand()
  {before}
  page = opened(stand, delete.DESK, "light", delete.teams.NOW, "#/teams")
  page.locator("#teams:not([hidden]) #teams-split:not([data-loading])").wait_for(timeout={wait})
"""


def run(folder, before, wait=3000):
  pytest.importorskip("playwright")
  (folder / "conftest.py").write_text(CONFTEST)
  (folder / "test_it.py").write_text(TEST.format(path=str(HERE / "test_team_delete_browser.py"), before=before, wait=wait))
  return subprocess.run([sys.executable, "-m", "pytest", "-p", "no:cacheprovider", "--rootdir", str(folder), "test_it.py"], cwd=folder, capture_output=True, text=True, timeout=120)


@pytest.mark.parametrize("before, said", [
  # Held on its way up: no screen of its own yet, and the read it waits for.
  ('stand.hold_once("GET", "/v1/me")', ["screens: ['loading']", "requests with no answer: ['GET /v1/me, asked at "]),
  # Did not start: the failure's screen, with its reason.
  ('stand.reads["/config.json"] = (503, {"error": "not ready"})', ["screens: ['failed']", "reason: not ready", "answers of 400 and above: ['503 GET /config.json'"]),
  # On its screen, the list not read yet.
  ('stand.hold_once("GET", "/v1/teams/teams", 9)', ["screens: ['teams']", "'teams-split']", "requests with no answer: ['GET /v1/teams/teams, asked at "]),
])
def test_a_wait_that_ends_says_what_the_page_was_at(tmp_path, before, said):
  done = run(tmp_path, before)
  assert done.returncode == 1, done.stdout + done.stderr
  assert "Captured stdout teardown" in done.stdout
  for line in said:
    assert line in done.stdout, done.stdout


def test_a_test_that_passes_says_nothing(tmp_path):
  done = run(tmp_path, "pass", wait=30000)
  assert done.returncode == 0, done.stdout + done.stderr
  assert "the page at the failure" not in done.stdout
