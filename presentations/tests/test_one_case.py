"""A merge round runs one case of each browser test function, and every case runs without the variable (#4626, one_case.py)."""
import pathlib
import shutil

import one_case
import pytest

pytest_plugins = "pytester"

HERE = pathlib.Path(__file__).resolve().parent
SUITE = """
import pytest
@pytest.mark.parametrize("width", [340, 390, 1280])
@pytest.mark.parametrize("scheme", ["dark", "light"])
def test_{name}(width, scheme):
  pass
def test_alone():
  pass
"""


@pytest.fixture
def suite(pytester, monkeypatch):
  monkeypatch.delenv("PYTEST_ADDOPTS", raising=False)
  monkeypatch.delenv(one_case.VARIABLE, raising=False)
  shutil.copy(HERE / "one_case.py", pytester.path)
  pytester.makeconftest("from one_case import pytest_collection_modifyitems  # noqa: F401\n")
  pytester.path.joinpath("test_home_browser.py").write_text(SUITE.format(name="home"))
  pytester.path.joinpath("test_render.py").write_text(SUITE.format(name="render"))
  return pytester


def test_this_suite_has_the_hook():
  assert "from one_case import pytest_collection_modifyitems" in (HERE / "conftest.py").read_text()


def test_every_case_runs_without_the_variable(suite):
  suite.runpytest_subprocess().assert_outcomes(passed=14)


@pytest.mark.parametrize("workers", [(), ("-n", "2")])
def test_one_case_of_each_browser_function_runs_and_every_case_of_the_others(suite, monkeypatch, workers):
  if workers:
    pytest.importorskip("xdist")
  monkeypatch.setenv(one_case.VARIABLE, "one")
  result = suite.runpytest_subprocess("-v", *workers)
  assert result.parseoutcomes()["passed"] == 2 + 7
  assert sum("test_home[" in line and "PASSED" in line for line in result.outlines) == 1


def test_a_function_always_picks_the_same_case_and_the_functions_together_pick_them_all():
  # Written down: a pick that changed with the machine or the Python would make two runs of a commit differ.
  assert one_case.picked("test_home_browser.py::test_home", 1) == 0
  assert {one_case.picked(f"test_{number}_browser.py::test_it", 4) for number in range(60)} == {0, 1, 2, 3}


def test_another_word_is_refused(monkeypatch):
  monkeypatch.setenv(one_case.VARIABLE, "some")
  with pytest.raises(ValueError, match="is one or all, not 'some'"):
    one_case.one()
