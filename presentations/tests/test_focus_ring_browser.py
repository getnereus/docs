"""The keyboard path's focus check (#2894, test_approvals_baseline_browser.FOCUSED) on pages written here: a control passes only
when focusing it changes how it, or an ancestor whose style changes with the focus (:focus-within), is drawn. A permanent shadow
on a sheet or a menu, a transparent outline and a ring removed all fail. Skips when there is no browser."""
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

STYLE = """<style>
  body { margin: 20px; font: 14px/20px sans-serif; }
  .sheet { box-shadow: 0 2px 8px rgba(0, 0, 0, .5); padding: 8px; }
  .field { padding: 4px; border: 1px solid #888; }
  .field:focus-within { box-shadow: 0 0 0 2px #06c; }
  button.ring:focus-visible { outline: 2px solid #06c; }
  button.bare:focus-visible { outline: none; box-shadow: none; }
  button.clear:focus-visible { outline: 2px solid transparent; }
</style>"""

RED = {
  "no ring inside a sheet with a permanent shadow": '<div class="sheet"><button id="b" class="bare">a</button></div>',
  "a transparent outline": '<button id="b" class="clear">a</button>',
  "a ring removed by !important": '<div class="sheet"><button id="b" class="ring" style="outline: none !important; box-shadow: none !important">a</button></div>',
  "a permanent shadow on the control itself": '<button id="b" class="bare" style="box-shadow: 0 0 4px #000">a</button>',
}
GREEN = {
  "an outline on the control": '<button id="b" class="ring">a</button>',
  "an outline on the control inside a sheet": '<div class="sheet"><button id="b" class="ring">a</button></div>',
  "an ancestor that rings with :focus-within": '<div class="field"><input id="b"></div>',
}


@pytest.fixture
def visible():
  """Tabs to the control with the id b on a page written here and answers FOCUSED's `visible` for it."""
  pytest.importorskip("playwright")
  from playwright import sync_api
  with sync_api.sync_playwright() as playwright:
    browser = baseline.navigation.chromium(playwright)
    page = browser.new_page(viewport={"width": 390, "height": 400})

    def found(body):
      page.set_content(f"<!DOCTYPE html><html><head>{STYLE}</head><body>{body}</body></html>")
      page.keyboard.press("Tab")
      stop = page.evaluate(baseline.FOCUSED)
      assert stop and stop["key"] == "b", stop
      return stop["visible"]

    yield found
    browser.close()


@pytest.mark.parametrize("name", list(RED))
def test_a_focus_with_no_ring_of_its_own_is_not_visible(visible, name):
  assert visible(RED[name]) is False


@pytest.mark.parametrize("name", list(GREEN))
def test_a_focus_that_changes_how_the_control_or_its_field_is_drawn_is_visible(visible, name):
  assert visible(GREEN[name]) is True
