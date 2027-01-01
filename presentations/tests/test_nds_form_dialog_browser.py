"""The NDS's form dialog (nds/components/form-dialog, #4870) on the site the docs build publishes: each of its states opens from its button, in both
themes and on a phone, and closing gives the focus back. Skips when there is no browser."""
import importlib.machinery
import importlib.util
import pathlib

import pytest

HERE = pathlib.Path(__file__).resolve().parent
loader = importlib.machinery.SourceFileLoader("nds_form_dialog_pieces", str(HERE / "test_nds_live_pieces_browser.py"))
pieces = importlib.util.module_from_spec(importlib.util.spec_from_loader("nds_form_dialog_pieces", loader))
loader.exec_module(pieces)
opened = pieces.opened
WIDTH = "(wide) => Math.round(document.querySelector('dialog').getBoundingClientRect().width) === wide"


@pytest.mark.parametrize("theme", ["light", "dark"])
@pytest.mark.parametrize("state, size, wide", [("large", (1280, 800), 1040), ("fit", (1280, 800), 560), ("large", (390, 844), 390), ("fit", (390, 844), 390)])
def test_it_opens_in_both_widths_and_gives_the_focus_back(opened, state, size, wide, theme):
  page = opened("form-dialog", *size, theme=theme)
  page.locator(f'[data-nds-state="{state}"]').click()
  page.wait_for_function(WIDTH, arg=wide)
  page.wait_for_function("() => document.activeElement.name === 'name'")
  tall = page.locator("dialog").bounding_box()["height"]
  assert tall == size[1] if size[0] < 600 else (tall < 500) == (state == "fit")
  page.keyboard.press("Escape")
  page.wait_for_function("() => !document.querySelector('dialog')")
  page.wait_for_function("(state) => document.activeElement.dataset.ndsState === state", arg=state)


@pytest.mark.parametrize("state, selector, says", [
  ("refused", ".nk-form-dialog-status", "1 field to fix"), ("saving", ".nk-form-dialog-status", "The form is locked until the API answers."),
  ("failed", ".nk-form-dialog-fail b", "Role deploy-reader was not created"), ("leaving", ".nk-dialog-title", "Discard what you typed?"),
])
def test_each_state_says_what_it_is(opened, state, selector, says):
  page = opened("form-dialog", 1280, 800, theme="light")
  page.locator(f'[data-nds-state="{state}"]').click()
  page.wait_for_function("([selector, says]) => document.querySelector(selector)?.textContent === says", arg=[selector, says])
