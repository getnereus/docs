"""The overflow check of the phone's baselines (#3037, test_approvals_baseline_browser.OVERFLOW) on pages written here, at
390 x 844: it names a piece wider than the window, a piece out of its card with no sideways box (a card that clips its
table included) and a sideways box in a card that stops inside the card's padding, and passes the pieces meant to be
there: a table's box at the card's edges, a row of chips, text cut with an ellipsis, visually hidden text, a pane not
drawn, an inert sheet off the window and a fixed sheet inside it. Skips when there is no browser."""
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
  body { margin: 0; font: 14px/20px sans-serif; }
  .nk-card { box-sizing: border-box; margin: 16px; padding: 16px; border: 1px solid #888; }
  .scroll { overflow-x: auto; }
  .bleed { margin: 0 -16px; padding: 0 16px; }
  table { border-collapse: collapse; } td { padding: 4px 8px; white-space: nowrap; }
  .chips { display: flex; gap: 8px; overflow-x: auto; } .chips span { flex: none; width: 120px; height: 32px; }
  .pane { height: 300px; overflow-y: auto; }
</style>"""
WIDE = "<table><tr>" + "".join(f"<td>column {n} of a wide table</td>" for n in range(6)) + "</tr></table>"


@pytest.fixture
def offenders():
  """Writes a page at 390 x 844 and answers the check's findings on it."""
  pytest.importorskip("playwright")
  from playwright import sync_api
  with sync_api.sync_playwright() as playwright:
    browser = baseline.navigation.chromium(playwright)
    page = browser.new_page(viewport={"width": 390, "height": 844})

    def found(body):
      page.set_content(f"<!DOCTYPE html><html><head>{STYLE}</head><body>{body}</body></html>")
      return baseline.overflow_offenders(page)

    yield found
    browser.close()


RED = {
  "wider than the window": ('<div id="wide" style="width: 500px; height: 20px"></div>', "div#wide passes the window"),
  "wider than the window in a pane that scrolls down": (f'<div class="pane"><p>short</p>{WIDE}</div>', "passes the window"),
  "out of its card with no sideways box": (f'<section class="nk-card" id="card" style="overflow: visible">{WIDE}</section>', "passes"),
  # Inside the window, past the card (its border box ends at 374 px): the clip cuts it at the card's edge.
  "a card that clips its table": ('<section class="nk-card" style="overflow: hidden"><table id="cut" style="width: 350px"><tr><td>a</td></tr></table></section>', "table#cut passes its card"),
  "a sideways box inside the card's padding": (f'<section class="nk-card"><div class="scroll" id="short">{WIDE}</div></section>', "div#short.scroll cuts its columns inside its card's padding"),
}
GREEN = {
  "a table's box at the card's edges": f'<section class="nk-card"><div class="scroll bleed">{WIDE}</div></section>',
  "a row of chips": '<div class="chips">' + "<span></span>" * 6 + "</div>",
  "a row of chips in a pane that scrolls down": '<div class="pane"><div class="chips">' + "<span></span>" * 6 + "</div></div>",
  "text cut with an ellipsis": '<p style="overflow: hidden; text-overflow: ellipsis; white-space: nowrap"><span>' + "a long line " * 20 + "</span></p>",
  "visually hidden text": '<span style="position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0)"><span style="display: inline-block; width: 800px">hidden</span></span>',
  "a pane not drawn": f'<div style="display: none">{WIDE}</div>',
  "an inert sheet off the window": f'<div inert style="position: fixed; left: 390px; top: 0; width: 300px">{WIDE}</div>',
  "a fixed sheet inside the window": f'<div style="position: fixed; left: 0; right: 0; bottom: 0"><div class="chips">' + "<span></span>" * 6 + "</div></div>",
}


@pytest.mark.parametrize("case", sorted(RED))
def test_the_check_names_a_piece_that_does_not_fit(offenders, case):
  body, named = RED[case]
  found = offenders(body)
  assert any(named in line for line in found), f"{case}: {found}"


@pytest.mark.parametrize("case", sorted(GREEN))
def test_the_check_passes_a_piece_meant_to_be_there(offenders, case):
  assert offenders(GREEN[case]) == []
