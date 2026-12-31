"""The NDS's dialog (nds/components/dialog, #4753) on the site the docs build publishes: it opens on what it shows, with the focus in it, in both sizes and
themes and on a phone, the mouse reaches its controls, and closing gives the focus back. Skips when there is no browser."""
import importlib.machinery
import importlib.util
import pathlib

import pytest

HERE = pathlib.Path(__file__).resolve().parent
loader = importlib.machinery.SourceFileLoader("nds_live_pieces", str(HERE / "test_nds_live_pieces_browser.py"))
pieces = importlib.util.module_from_spec(importlib.util.spec_from_loader("nds_live_pieces", loader))
loader.exec_module(pieces)
opened = pieces.opened


@pytest.mark.parametrize("theme", ["light", "dark"])
@pytest.mark.parametrize("state, size, wide", [("normal", (1280, 800), 1120), ("large", (1536, 860), 1200), ("large", (390, 844), 390)])
def test_the_dialog_opens_steps_and_gives_the_focus_back(opened, state, size, wide, theme):
  page = opened("dialog", *size, theme=theme)
  button = page.locator(f'[data-nds-state="{state}"]')
  button.click()
  box = page.locator("dialog.nk-window")
  box.wait_for()
  page.wait_for_function("() => document.getAnimations().every((each) => each.playState !== 'running')")
  page.wait_for_function("(wide) => Math.round(document.querySelector('dialog').getBoundingClientRect().width) === wide", arg=wide)
  page.wait_for_function("() => document.activeElement.className === 'nk-window-body'")
  for key, says in (("move 1", "Message 2 of 3"), ("move 1", "Message 3 of 3"), ("move -1", "Message 2 of 3")):
    at = box.locator(f'[data-key="{key}"]').bounding_box()
    page.mouse.click(at["x"] + at["width"] / 2, at["y"] + at["height"] / 2)
    page.wait_for_function("(says) => document.querySelector('.nk-steps-place').textContent === says", arg=says)
  page.keyboard.press("Escape")
  page.wait_for_function("() => !document.querySelector('dialog')")
  page.wait_for_function("(state) => document.activeElement.dataset.ndsState === state", arg=state)
