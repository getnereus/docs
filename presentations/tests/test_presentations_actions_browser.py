"""The presentations Reef takes the portal's actions (#3228, the rule of #3153), in headless Chromium inside the real portal
under its exact policy, with leagore's real decks.js, drive.js and frame.js and the portal's real actions.js on the stand-in
API of test_presentations_split_browser.py: a deck's ⋮ on its row is the same kit's menu as the one in its header; Delete
asks with the kit's confirmation, then deletes, and says the API's refusal while a Session shows the deck; an open
Session's End session asks, then deletes it; neither screen draws a FAB of its own. Skips when there is no browser."""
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


split = load("presentations_split_actions", HERE / "test_presentations_split_browser.py")
screen = split.screen

DECKS = "nereus-presentations-decks"
SESSIONS = "nereus-presentations-drive"
DECK_MENU = ["New session", "Download", "Delete"]


def labels(page, element):
  items = page.locator(f"{element} .nk-menu .nk-menu-item")
  items.first.wait_for()
  return [text.strip() for text in items.all_inner_texts()]


def decks(screen, **options):
  opened, expect = screen
  stand, page = opened(tab=1, **options)
  expect(page.locator(f"{DECKS} .nk-pane-row").first).to_be_visible()
  return stand, page, expect


def test_a_deck_s_row_menu_is_in_its_item_s_bar_and_neither_screen_draws_a_fab_of_its_own(screen):
  stand, page, expect = decks(screen)
  row = page.locator(f'{DECKS} .nk-pane-row-wrap:has([data-name="idp-direction"])')
  row.locator("[data-role=row-more]").click()
  from_row = labels(page, DECKS)
  assert from_row == DECK_MENU
  page.keyboard.press("Escape")
  expect(page.locator(f"{DECKS} .nk-menu")).to_have_count(0)
  row.locator(".nk-pane-row").click()
  expect(page.locator(f"{DECKS} .nk-item-head .nk-item-title")).to_contain_text("idp-direction")
  # The item offers the same in its command bar (#3800), after Present; what does not fit is in its More.
  expect(page.locator(f"{DECKS} .nk-item-own .nk-bar-word")).to_have_text(["Present", *from_row])
  assert page.locator(f"{DECKS} .nk-fab").count() == 0
  page.locator("#reef-tabs [role=tab]").nth(0).click()
  expect(page.locator(f"{SESSIONS} .nk-pane-row").first).to_be_visible()
  assert page.locator(f"{SESSIONS} .nk-fab").count() == 0
  expect(page.locator("#shell-fab")).to_have_attribute("aria-label", "New session")


def test_delete_asks_then_deletes_and_says_so(screen):
  stand, page, expect = decks(screen)
  page.locator(f'{DECKS} .nk-pane-row-wrap:has([data-name="idp-direction"]) [data-role=row-more]').click()
  page.locator(f"{DECKS} .nk-menu .nk-menu-item", has_text="Delete").click()
  dialog = page.locator(f"{DECKS} .nk-dialog")
  expect(dialog.locator(".nk-dialog-title")).to_have_text("Delete idp-direction?")
  dialog.locator('[data-act="cli"]').click()
  expect(page.locator(".nk-cli .nk-term")).to_contain_text("nereus presentations presentation delete idp-direction")
  page.keyboard.press("Escape")
  expect(page.locator(".nk-cli")).to_have_count(0)
  assert ("DELETE", "/v1/presentations/presentations/idp-direction") not in stand.calls
  dialog.locator("[data-act=ok]").click()
  expect(page.locator(f"{DECKS} .nk-outcome-said")).to_have_text("idp-direction deleted")
  expect(dialog).to_have_count(0)
  expect(page.locator(f"{DECKS} .nk-snack")).to_have_count(0)
  assert ("DELETE", "/v1/presentations/presentations/idp-direction") in stand.calls


def test_delete_says_the_refusal_while_a_session_shows_the_deck(screen):
  stand, page, expect = decks(screen)
  path = "/v1/presentations/presentations/storytelling"
  stand.refusals[path] = (409, {"error": {"code": "Refused", "message": "presentations/presentations/storytelling: a Session shows it", "fix": "delete the Session first"}})
  page.locator(f'{DECKS} .nk-pane-row-wrap:has([data-name="storytelling"]) [data-role=row-more]').click()
  page.locator(f"{DECKS} .nk-menu .nk-menu-item", has_text="Delete").click()
  dialog = page.locator(f"{DECKS} .nk-dialog")
  expect(dialog).to_contain_text("Sessions show it (platform-day, storytelling-rehearsal): the API refuses until they are deleted.")
  dialog.locator("[data-act=ok]").click()
  red = dialog.locator('.nk-outcome[data-kind="failed"]')
  expect(red.locator(".nk-outcome-title")).to_have_text("storytelling was not deleted")
  expect(red.locator(".nk-outcome-why")).to_contain_text("a Session shows it")
  expect(red.locator(".nk-outcome-why")).to_contain_text("delete the Session first")
  assert ("DELETE", path) in stand.calls
  expect(page.locator(f"{DECKS} .nk-snack")).to_have_count(0)


@pytest.mark.parametrize("gone", [True, False])
def test_a_delete_with_no_answer_is_read_before_it_is_sent_again(screen, gone):
  stand, page, expect = decks(screen)
  path = "/v1/presentations/presentations/idp-direction"
  stand.refusals[path] = (503, {"error": {"code": "Unavailable", "message": "try again"}})
  page.locator(f'{DECKS} .nk-pane-row-wrap:has([data-name="idp-direction"]) [data-role=row-more]').click()
  page.locator(f"{DECKS} .nk-menu .nk-menu-item", has_text="Delete").click()
  dialog = page.locator(f"{DECKS} .nk-dialog")
  dialog.locator("[data-act=ok]").click()
  red = dialog.locator('.nk-outcome[data-kind="failed"]')
  expect(red.locator(".nk-outcome-title")).to_have_text("idp-direction may not have been deleted")
  del stand.refusals[path]
  if gone:
    page.route("**/v1/presentations/presentations", lambda route: route.fulfill(status=200, json={"items": []}))
  red.locator('[data-act="again"]').click()
  expect(page.locator(f"{DECKS} .nk-outcome-said")).to_have_text("idp-direction deleted")
  assert stand.calls.count(("DELETE", path)) == (1 if gone else 2)


def test_end_session_asks_then_deletes_the_session(screen):
  opened, expect = screen
  stand, page = opened()
  expect(page.locator(f"{SESSIONS} .nk-item-head .nk-item-title")).to_contain_text("platform-day")
  # Beside the list the Session's actions are in its command bar (#3800), Questions a button of its own.
  expect(page.locator(f"{SESSIONS} .nk-item-own .nk-bar-word:visible")).to_have_text(["Share", "Questions", "End session"])
  page.locator(f"{SESSIONS} .nk-item-bar [data-act=end-session]").click()
  dialog = page.locator(f"{SESSIONS} .nk-dialog")
  expect(dialog.locator(".nk-dialog-title")).to_have_text("End platform-day?")
  dialog.locator('[data-act="cli"]').click()
  expect(page.locator(".nk-cli .nk-term")).to_contain_text("nereus presentations session delete platform-day")
  page.keyboard.press("Escape")
  expect(page.locator(".nk-cli")).to_have_count(0)
  dialog.locator(".cancel").click()
  assert ("DELETE", "/v1/presentations/sessions/platform-day") not in stand.calls
  page.locator(f"{SESSIONS} .nk-item-bar [data-act=end-session]").click()
  page.locator(f"{SESSIONS} .nk-dialog [data-act=ok]").click()
  expect(page.locator(f"{SESSIONS} .nk-snack .nk-snack-text")).to_have_text("platform-day ended.")
  assert ("DELETE", "/v1/presentations/sessions/platform-day") in stand.calls
