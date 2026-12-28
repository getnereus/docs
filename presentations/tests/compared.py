"""The screenshot baselines a run compared, and the check of the ones none did (#4014): a whole run that passes fails when
baselines/ holds a picture no test compared, and names it. conftest.py takes the hooks from here.

Only a whole run judges: this folder, every case (one_case.py), no filter, every test passed. In a run of one file, with -k or with a red test,
a picture left out says nothing; nor does it in a run that compared none, on a machine with no browser. Under pytest-xdist
each worker hands its names to the controller, which judges."""
import pathlib

import one_case
import pytest

HERE = pathlib.Path(__file__).resolve().parent
NAMES: set[str] = set()
UNUSED = pytest.StashKey[list[str]]()
# The options that leave tests out, and their value when they do not. One a plugin does not add is not there.
FILTERS = {"keyword": "", "markexpr": "", "deselect": None, "ignore": None, "ignore_glob": None, "lf": False, "stepwise": False, "collectonly": False}


def note(name: str) -> None:
  """A test compares baselines/<name>.png, or writes it again."""
  NAMES.add(name)


def whole(config: pytest.Config) -> bool:
  """Whether the run is of this whole folder, by its arguments and options."""
  if one_case.one() or any(getattr(config.option, option, off) not in (off, [], "") for option, off in FILTERS.items()):
    return False
  asked = [(config.invocation_params.dir / argument).resolve() for argument in config.args if "::" not in argument]
  return any(HERE.is_relative_to(path) for path in asked)


@pytest.hookimpl(optionalhook=True)
def pytest_testnodedown(node) -> None:
  NAMES.update(getattr(node, "workeroutput", {}).get("compared", []))


def pytest_sessionfinish(session: pytest.Session, exitstatus: int) -> None:
  output = getattr(session.config, "workeroutput", None)
  if output is not None:
    output["compared"] = sorted(NAMES)
    return
  if exitstatus != pytest.ExitCode.OK or not NAMES or not whole(session.config):
    return
  pictures = {path.name for path in (HERE / "baselines").glob("*.png") if not path.name.endswith((".actual.png", ".diff.png"))}
  unused = sorted(pictures - {f"{name}.png" for name in NAMES})
  if unused:
    session.config.stash[UNUSED] = unused
    session.exitstatus = pytest.ExitCode.TESTS_FAILED


def pytest_terminal_summary(terminalreporter) -> None:
  # `FAIL:` is the line scripts/checks/checks counts and keeps as the first failure.
  for name in terminalreporter.config.stash.get(UNUSED, []):
    terminalreporter.write_line(f"FAIL: baselines/{name}: no test compares it: remove it, or compare it with matches (docs/agent/decks.md)")
