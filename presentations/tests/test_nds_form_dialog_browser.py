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


@pytest.mark.parametrize("theme", ["light", "dark"])
@pytest.mark.parametrize("size", [(1280, 800), (390, 844)], ids=["desk", "phone"])
def test_the_one_found_is_confirmed_and_who_may_not_list_is_suggested_nobody(opened, size, theme):
  page = opened("form-dialog", *size, theme=theme)
  page.locator('[data-nds-state="found"]').click()
  page.wait_for_function("() => document.querySelector('.nk-search-list[data-found] .nk-search-list-found').textContent === 'Found ana: Ana Example'")
  page.keyboard.press("Escape")
  page.locator('[data-nds-state="many"]').click()
  page.locator('input[name="user"]').fill("worker")
  page.wait_for_function("() => document.querySelectorAll('[role=option]').length === 50 && document.querySelector('.nk-search-list-more').textContent.includes('Type more')")
  for _ in range(2):
    page.keyboard.press("Escape")
  page.locator('[data-nds-state="looking"]').click()
  page.locator('input[name="user"]').fill("ana")
  page.wait_for_function("() => document.querySelector('.nk-search-list-none').textContent === 'Looking people up…'")
  for _ in range(2):
    page.keyboard.press("Escape")
  page.locator('[data-nds-state="locked"]').click()
  page.locator('input[name="user"]').fill("ana")
  page.wait_for_function("() => { const field = document.querySelector('input[name=user]'); return field.value === 'ana' && !field.hasAttribute('role') && !document.querySelector('[role=option]'); }")


@pytest.mark.parametrize("state, selector, says", [
  ("refused", ".nk-form-dialog-status", "1 field to fix"), ("saving", ".nk-form-dialog-status", "The form is locked until the API answers."),
  ("failed", ".nk-form-dialog-fail b", "Role deploy-reader was not created"), ("leaving", ".nk-dialog-title", "Discard what you typed?"),
])
def test_each_state_says_what_it_is(opened, state, selector, says):
  page = opened("form-dialog", 1280, 800, theme="light")
  page.locator(f'[data-nds-state="{state}"]').click()
  page.wait_for_function("([selector, says]) => document.querySelector(selector)?.textContent === says", arg=[selector, says])


@pytest.mark.parametrize("theme", ["light", "dark"])
@pytest.mark.parametrize("size", [(1280, 800), (390, 844)], ids=["desk", "phone"])
def test_a_choice_shows_what_it_needs_and_a_text_says_its_length(opened, size, theme):
  page = opened("form-dialog", *size, theme=theme)
  page.locator('[data-nds-state="choices"]').click()
  page.wait_for_function("() => document.querySelector('.nk-choice-inner').hidden")
  page.locator('input[value="set"]').check()
  page.locator('[data-amount="7d"]').click()
  page.wait_for_function("() => document.querySelector('.nk-amount-number').value === '7' && document.querySelector('[data-amount=\"7d\"]').ariaPressed === 'true'")
  page.keyboard.press("Escape")
  page.wait_for_function("() => !document.querySelector('dialog')")
  page.locator('[data-nds-state="text"]').click()
  page.locator("textarea").fill("x" * 41)
  page.wait_for_function("() => document.querySelector('.nk-count[data-over]').textContent === '41 / 40'")
