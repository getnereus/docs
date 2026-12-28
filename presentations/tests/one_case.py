"""One case of each browser test function (#4626): what make test-integration-browser runs, so a merge round is short.

NEREUS_BROWSER_CASES=one keeps, of each parametrized function of a test_*_browser.py, the case its own name picks: the same
commit always runs the same cases, and the functions together still run each width, language and scheme. Without it every
case runs: make test-integration-browser-full, make nightly, and a file run by hand. conftest.py takes the hook from here."""
import hashlib
import os

VARIABLE = "NEREUS_BROWSER_CASES"


def one() -> bool:
  asked = os.environ.get(VARIABLE, "")
  if asked not in ("", "all", "one"):
    raise ValueError(f"{VARIABLE} is one or all, not {asked!r}")
  return asked == "one"


def picked(function: str, cases: int) -> int:
  return int(hashlib.sha256(function.encode()).hexdigest(), 16) % cases


def pytest_collection_modifyitems(config, items) -> None:
  if not one():
    return
  functions: dict[str, list] = {}
  for item in items:
    if item.path.name.endswith("_browser.py"):
      # From the file's name on: the same pick from whatever folder pytest was started in.
      functions.setdefault(f"{item.path.name}::{item.nodeid.partition('::')[2].partition('[')[0]}", []).append(item)
  left = {id(item) for name, cases in functions.items() for item in cases if item is not cases[picked(name, len(cases))]}
  config.hook.pytest_deselected(items=[item for item in items if id(item) in left])
  items[:] = [item for item in items if id(item) not in left]
