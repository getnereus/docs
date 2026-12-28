"""The allowlist of the check of WCAG 2.2 AA (#4596, wcag.py), read with no browser: a line is a rule and a kind of element
narrow enough to hide no other failure, a line nothing fails is said by a whole run alone, and the lines a recording run
prints are the ones the check reads."""
import json
import pathlib
import shutil
import types

import pytest
import wcag

pytest_plugins = "pytester"

HERE = pathlib.Path(__file__).resolve().parent
# A suite of its own, with the check's hooks: a picture whose avatar fails, and a list with one line more.
SUITE = """
import pathlib, compared, wcag
wcag.HERE = pathlib.Path(__file__).parent
compared.HERE = wcag.HERE
wcag.allowed = lambda: frozenset({"button-name/button#avatar", "button-name/button.gone"})
def test_home():
  wcag.SEEN["home"] = {"failed": {"button-name/button#avatar": 1}, "unsure": {}, "seconds": 0}
def test_other():
  pass
"""
AVATAR, MARK = "button-name/button#avatar", "color-contrast/span.mark(#cccccc-on-#ffffff)"


@pytest.fixture
def seen(monkeypatch):
  """What a run asked: two pictures, and the avatar fails on one."""
  monkeypatch.setattr(wcag, "SEEN", {"home": {"failed": {AVATAR: 1}, "unsure": {}, "seconds": 0}, "teams": {"failed": {}, "unsure": {}, "seconds": 0}})


def test_the_repository_s_list_is_read_and_holds_nothing(monkeypatch, tmp_path):
  """Empty since #4597: what fails is fixed, never listed. A line put in the file is read, so the empty one is no file missed."""
  assert wcag.allowed.__wrapped__() == frozenset()
  listed = tmp_path / wcag.ALLOWLIST
  listed.parent.mkdir(parents=True)
  listed.write_text(f"# a comment\n{AVATAR} #1\n")
  monkeypatch.setattr(wcag, "REPO", tmp_path)
  assert wcag.allowed.__wrapped__() == frozenset({AVATAR})


@pytest.mark.parametrize("line", ["button-name/button #1", "button-name/#1", "button-name #1", "button-name/button#avatar", "button-name/button#avatar later",
                                  "button-name/div.row>button:nth-child(2) #1", "color-contrast/p(#cccccc-on-#ffffff) #1"])
def test_a_line_of_a_bare_tag_a_position_or_no_issue_is_refused(line):
  with pytest.raises(ValueError, match="line 2"):
    wcag.read(f"# a comment\n{line}\n")


def test_a_line_written_twice_is_refused():
  with pytest.raises(ValueError, match="twice"):
    wcag.read(f"{AVATAR} #1\n{AVATAR} #1\n")


def test_a_line_nothing_fails_is_named_once_every_picture_was_asked(seen):
  assert wcag.unfailed({"home", "teams"}, frozenset({AVATAR, MARK})) == [MARK]


@pytest.mark.parametrize("pictures", [set(), {"home", "teams", "users"}])
def test_a_run_that_did_not_ask_every_picture_says_nothing_of_it(seen, pictures):
  assert wcag.unfailed(pictures, frozenset({AVATAR, MARK})) == []


def test_a_picture_asked_twice_keeps_what_failed_each_time(monkeypatch):
  """By one worker or by two: the second answer hides no failure of the first."""
  monkeypatch.setattr(wcag, "SEEN", {})
  wcag.note("home", {"failed": {AVATAR: 1}, "unsure": {"color-contrast": 2}, "seconds": 1})
  wcag.note("home", {"failed": {MARK: 3}, "unsure": {"color-contrast": 1}, "seconds": 2})
  wcag.pytest_testnodedown(types.SimpleNamespace(workeroutput={"wcag": {"home": {"failed": {AVATAR: 2}, "unsure": {}, "seconds": 3}}}))
  assert wcag.SEEN == {"home": {"failed": {AVATAR: 2, MARK: 3}, "unsure": {"color-contrast": 2}, "seconds": 6}}
  assert wcag.unfailed({"home"}, frozenset({AVATAR, MARK})) == []


@pytest.mark.parametrize(("asked", "refused"), [(["tests"], True), (["tests/test_home.py"], False), (["tests", "-k", "home"], False)])
def test_only_a_whole_run_refuses_a_line_nothing_fails(pytester, monkeypatch, asked, refused):
  monkeypatch.delenv("PYTEST_ADDOPTS", raising=False)
  monkeypatch.delenv(wcag.RECORD, raising=False)
  # The short browser run exports it, and a run of one case never refuses a line.
  monkeypatch.delenv("NEREUS_BROWSER_CASES", raising=False)
  tests = pytester.mkdir("tests")
  for name in ("compared.py", "one_case.py", "wcag.py"):
    shutil.copy(HERE / name, tests)
  (tests / "conftest.py").write_text("import wcag\ndef pytest_configure(config):\n  config.pluginmanager.register(wcag, 'wcag')\n")
  (tests / "test_home.py").write_text(SUITE)
  (tests / "baselines").mkdir()
  (tests / "baselines" / "home.png").touch()
  result = pytester.runpytest_subprocess(*asked)
  said = [line for line in result.outlines if line.startswith("FAIL:")]
  assert (result.ret, said) == ((1, ["FAIL: scripts/checks/wcag-allowlist: button-name/button.gone: nothing fails it any more: take its line out"]) if refused else (0, []))


def test_a_recording_run_s_lines_are_what_the_check_reads(tmp_path, capsys):
  (tmp_path / "b.json").write_text(json.dumps({"name": "home-dark", "failed": {MARK: 3, AVATAR: 1}, "unsure": {}}))
  (tmp_path / "a.json").write_text(json.dumps({"name": "home", "failed": {AVATAR: 1}, "unsure": {"color-contrast": 4}}))
  wcag.main([str(tmp_path)])
  out, err = capsys.readouterr()
  assert wcag.read(out) == {AVATAR, MARK}
  assert "2 pictures" in err and "color-contrast: 3 elements on 1 pictures" in err and "button-name: 2 elements on 2 pictures" in err
