"""A screenshot baseline no test compares fails a whole run of the suite and is named (#4014, compared.py): a picture
nothing compares looks like today's screen to a person who opens the folder. Each case is a small suite of its own, with
the hooks of this one."""
import pathlib
import shutil

import pytest

pytest_plugins = "pytester"

HERE = pathlib.Path(__file__).resolve().parent
SUITE = """
import compared, pytest
@pytest.mark.parametrize("name", ["home", "home-dark"])
def test_home(name):
  compared.note(name)
def test_other():
  pass
"""


@pytest.fixture
def suite(pytester, monkeypatch):
  """A suite with two pictures compared and one, old-home.png, that nothing compares."""
  monkeypatch.delenv("PYTEST_ADDOPTS", raising=False)
  tests = pytester.mkdir("tests")
  monkeypatch.delenv("NEREUS_BROWSER_CASES", raising=False)
  shutil.copy(HERE / "compared.py", tests)
  shutil.copy(HERE / "one_case.py", tests)
  (tests / "conftest.py").write_text(f"from compared import {', '.join(HOOKS)}  # noqa: F401\n")
  (tests / "test_home.py").write_text(SUITE)
  (tests / "test_more.py").write_text("def test_more():\n  pass\n")
  (tests / "baselines").mkdir()
  for name in ("home", "home-dark", "old-home"):
    (tests / "baselines" / f"{name}.png").touch()
  # What a failed comparison leaves beside its baseline is no baseline.
  (tests / "baselines" / "home.actual.png").touch()
  (tests / "baselines" / "home.diff.png").touch()
  return pytester


HOOKS = ("pytest_sessionfinish", "pytest_terminal_summary", "pytest_testnodedown")


def test_this_suite_has_the_hooks():
  assert f"from compared import {', '.join(HOOKS)}" in (HERE / "conftest.py").read_text()


@pytest.mark.parametrize("workers", [(), ("-n", "2")])
@pytest.mark.parametrize("arguments", [("tests",), ()])
def test_a_picture_nothing_compares_fails_a_whole_run_and_is_named(suite, workers, arguments):
  if workers:
    pytest.importorskip("xdist")
  ran = suite.runpytest_subprocess(*workers, *arguments)
  assert ran.ret == pytest.ExitCode.TESTS_FAILED
  assert [line for line in ran.outlines if line.startswith("FAIL:")] == [
    "FAIL: baselines/old-home.png: no test compares it: remove it, or compare it with matches (docs/agent/decks.md)"]


def test_a_whole_run_with_every_picture_compared_passes(suite):
  (suite.path / "tests" / "baselines" / "old-home.png").unlink()
  assert suite.runpytest_subprocess("tests").ret == 0


@pytest.mark.parametrize("arguments", [
  ("tests/test_more.py",), ("tests/test_home.py::test_other",), ("tests", "-k", "home"), ("tests", "-m", "not slow"), ("tests", "--deselect", "tests/test_home.py::test_other"),
  ("tests", "--ignore", "tests/test_more.py"), ("tests", "--last-failed"), ("tests", "--collect-only"),
])
def test_a_partial_run_does_not_judge(suite, arguments):
  ran = suite.runpytest_subprocess(*arguments)
  assert ran.ret == 0 and "FAIL:" not in ran.stdout.str()


def test_a_run_that_failed_or_had_no_browser_does_not_judge(suite):
  home = suite.path / "tests" / "test_home.py"
  # A test that failed before its comparison leaves its picture out: the red is the test's.
  home.write_text(SUITE + "def test_broken():\n  assert False\n")
  assert "FAIL:" not in suite.runpytest_subprocess("tests").stdout.str()
  home.write_text(SUITE.replace("compared.note(name)", "pytest.skip('no browser')"))
  assert suite.runpytest_subprocess("tests").ret == 0


def test_a_run_of_one_case_of_each_function_does_not_judge(suite, monkeypatch):
  monkeypatch.setenv("NEREUS_BROWSER_CASES", "one")
  result = suite.runpytest_subprocess("tests")
  assert result.ret == 0 and "old-home" not in result.stdout.str()
