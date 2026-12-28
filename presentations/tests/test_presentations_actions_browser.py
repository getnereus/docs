"""The presentations Reef takes the portal's actions (#3228, the rule of #3153), in headless Chromium inside the real portal
under its exact policy, with leagore's real decks.js, drive.js and frame.js and the portal's real actions.js on the stand-in
API of test_presentations_split_browser.py: a deck's ⋮ on its row is the same kit's menu as the one in its header; Delete
asks with the kit's confirmation, then deletes, and says the API's refusal while a Session shows the deck; an open
Session's End session asks, then deletes it; neither screen draws a FAB of its own. Skips when there is no browser."""
import pathlib
import re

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


# The kit's dialog is centred by the browser's own margin: auto, which a screen's rule for its sheets must leave (#4623).
SIZES = [(390, 844), (1440, 900)]
MIDDLE = "node => { const box = node.closest('dialog').getBoundingClientRect(); return [box.x + box.width / 2 - innerWidth / 2, box.y + box.height / 2 - innerHeight / 2]; }"
SHOWN_BY = ["platform-day", "storytelling-rehearsal", "storytelling-talk"]


def assert_in_the_middle(locator):
  locator.page.wait_for_function(f"node => ({MIDDLE})(node).every((off) => Math.abs(off) <= 1.5)", arg=locator.element_handle(), timeout=5000)


def asked_to_delete(page, name):
  page.locator(f'{DECKS} .nk-pane-row-wrap:has([data-name="{name}"]) [data-role=row-more]').click()
  page.locator(f"{DECKS} .nk-menu .nk-menu-item", has_text="Delete").click()
  return page.locator(f"{DECKS} .nk-dialog")


@pytest.mark.parametrize("width, height", SIZES)
def test_the_delete_s_question_and_its_red_are_in_the_middle_of_the_window(screen, width, height):
  stand, page, expect = decks(screen, width=width, height=height)
  commands = [f"  nereus presentations session delete {name}" for name in SHOWN_BY]
  stand.refusals["/v1/presentations/presentations/storytelling"] = (409, {"error": {
    "code": "InUse", "message": "presentations/presentations/storytelling is used by 3 objects",
    "usedBy": [f"presentations/session/{name}" for name in SHOWN_BY],
    "fix": "\n".join(["Delete them first:", *commands]), "changed": "Nothing was changed.",
  }})
  dialog = asked_to_delete(page, "storytelling")
  expect(dialog.locator(".nk-dialog-title")).to_be_visible()
  assert_in_the_middle(dialog)
  dialog.locator("[data-act=ok]").click()
  red = dialog.locator('.nk-outcome[data-kind="failed"]')
  expect(red.locator(".nk-outcome-title")).to_have_text("storytelling was not deleted")
  lines = red.locator(".nk-outcome-why p")
  expect(lines.nth(0)).to_have_text("presentations/presentations/storytelling is used by 3 objects. Nothing was changed.")
  # Each command on a line of its own, as the API wrote it.
  apart = r"\s*\n\s*".join(re.escape(each.strip()) for each in ["Delete them first:", *commands])
  expect(lines.nth(1)).to_have_text(re.compile(rf"^\s*{apart}\s*$"), use_inner_text=True)
  assert_in_the_middle(dialog)


@pytest.mark.parametrize("width, height", SIZES)
def test_the_delete_s_green_is_in_the_middle_of_the_window(screen, width, height):
  stand, page, expect = decks(screen, width=width, height=height)
  dialog = asked_to_delete(page, "idp-direction")
  dialog.locator("[data-act=ok]").click()
  assert_in_the_middle(dialog.locator('.nk-outcome[data-kind="saved"]'))


@pytest.mark.parametrize("width, height", SIZES)
def test_the_import_s_sheet_stays_at_the_bottom_of_the_window(screen, width, height):
  stand, page, expect = decks(screen, width=width, height=height)
  page.locator(DECKS).evaluate("element => element.act('import')")
  sheet = page.locator(f"{DECKS} [data-role=sheet]")
  expect(sheet).to_be_visible()
  page.wait_for_function("node => Math.abs(innerHeight - node.getBoundingClientRect().bottom) <= 1", arg=sheet.element_handle(), timeout=5000)
  found = sheet.evaluate("node => { const box = node.getBoundingClientRect(); const style = getComputedStyle(node);"
                         " return { left: box.x, width: box.width, below: innerHeight - box.bottom, sides: [style.paddingLeft, style.borderTopWidth] }; }")
  wide = min(640, width)
  assert found["width"] == pytest.approx(wide, abs=1) and found["left"] == pytest.approx((width - wide) / 2, abs=1)
  assert found["below"] == pytest.approx(0, abs=1) and found["sides"] == ["24px", "0px"]  # as before #4623


@pytest.mark.parametrize("width, height", SIZES)
def test_end_session_s_question_is_in_the_middle_of_the_window(screen, width, height):
  opened, expect = screen
  stand, page = opened(width=width, height=height)
  if width < 600:
    # A phone shows the list first, and the open Session's actions are behind its own ⋮.
    page.locator(f'{SESSIONS} [data-role=session][data-name="platform-day"]').click()
    page.locator(f"{SESSIONS} [data-role=session-more]").click()
    page.locator(f"{SESSIONS} .nk-menu .nk-menu-item", has_text="End session").click()
  else:
    page.locator(f"{SESSIONS} .nk-item-bar [data-act=end-session]").click()
  dialog = page.locator(f"{SESSIONS} .nk-dialog")
  expect(dialog.locator(".nk-dialog-title")).to_have_text("End platform-day?")
  assert_in_the_middle(dialog)
