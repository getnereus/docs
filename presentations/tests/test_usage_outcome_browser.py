"""Usage's Days off end in the outcome (#4473, NDS AF5): the form of a day off or of a work day, a day's sheet and a delete's
dialog. Saved, refused, tried again and back with what was typed kept; after an answer that never came the days off are read
before anything is said or sent again, and somebody else's change is neither written over nor deleted. Skips with no browser."""
import importlib.machinery
import importlib.util
import pathlib

import pytest

HERE = pathlib.Path(__file__).resolve().parent


def load(name, path):
  loader = importlib.machinery.SourceFileLoader(name, str(path))
  module = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
  loader.exec_module(module)
  return module


usage = load("usage_shell_browser", HERE / "test_usage_shell_browser.py")
usage_shell, days_off, add, soon = usage.usage_shell, usage.days_off, usage.add, usage.soon
SIZES = [(390, 844), (1440, 900)]
CHRISTMAS = "/v1/usage/dayoffs/2026-12-25"
REFUSED = (409, {"error": {"code": "Refused", "message": "it is still being deleted: try again in a few seconds"}})
DOWN = usage.DOWN
WORDS = {
  "en-US": {"saved": "Fri 25 Dec saved", "failed": "Fri 25 Dec was not saved", "unknown": "Fri 25 Dec may not have been saved", "deleted": "Fri 25 Dec deleted", "kept": "Fri 25 Dec was not deleted"},
  "pt-BR": {"saved": "Salvo: Sex 25 de dez", "failed": "Não salvo: Sex 25 de dez", "unknown": "Talvez não salvo: Sex 25 de dez", "deleted": "Folga excluída: Sex 25 de dez", "kept": "Folga não excluída: Sex 25 de dez"},
}
SIZED = pytest.mark.parametrize("size", SIZES, ids=["phone", "desktop"])
SPOKEN = pytest.mark.parametrize("locale", list(WORDS))


def titled(screen, expect, kind, title):
  panel = screen.locator(f'.nk-outcome[data-kind="{kind}"]')
  expect(panel.locator(".nk-outcome-title")).to_have_text(title, ignore_case=True)
  if kind == "failed":
    # Until it covers the form a key does nothing.
    expect(panel).not_to_have_attribute("data-growing", "")
    for act in ("again", "form"):
      expect(panel.locator(f'[data-act="{act}"]')).to_be_in_viewport(ratio=1)
  return panel


def press(panel, act):
  panel.locator(f'[data-act="{act}"]').click()


def item(page, reason="Holiday"):
  screen = days_off(page)
  screen.locator(".nk-pane-row[data-key='date:2026-12-25']").click()
  screen.locator("#off-reason").fill(reason)
  return screen


def delete(page):
  """The day off's Delete, from the bar or from its More."""
  bar = page.locator("nereus-usage .nk-item-bar")
  button = bar.locator('[data-act="delete"]')
  button.wait_for(state="attached")
  if button.is_visible():
    button.click()
  else:
    bar.locator(".nk-item-more").click()
    page.locator('.nk-menu [role="menuitem"]').last.click()


def dayoffs(page):
  return page.stand.answers["/v1/usage/dayoffs"]["items"]


@SIZED
@SPOKEN
def test_a_reason_is_refused_kept_and_then_saved(usage_shell, size, locale):
  opened, expect = usage_shell
  page = opened(*size, locale=locale)
  screen = item(page)
  page.stand.refuse = REFUSED
  screen.locator("[data-action=off-save]").click()
  panel = titled(screen, expect, "failed", WORDS[locale]["failed"])
  expect(panel).to_contain_text("it is still being deleted")
  press(panel, "form")
  expect(panel).to_have_count(0)
  expect(screen.locator("#off-reason")).to_have_value("Holiday")
  expect(screen.locator("#item .refused")).to_contain_text("it is still being deleted")
  screen.locator("[data-action=off-save]").click()
  panel = titled(screen, expect, "failed", WORDS[locale]["failed"])
  page.stand.refuse = None
  press(panel, "again")
  titled(screen, expect, "saved", WORDS[locale]["saved"])
  expect(screen.locator(".nk-outcome")).to_have_count(0)
  expect(screen.locator("#off-reason")).to_have_value("Holiday")
  expect(screen.locator(".refused, .nk-snack")).to_have_count(0)
  assert len(page.stand.writes) == 3


@SPOKEN
def test_a_card_s_red_is_whole_on_a_short_phone_with_nothing_over_it(usage_shell, locale):
  opened, expect = usage_shell
  page = opened(412, 640, locale=locale)
  screen = item(page)
  page.stand.refuse = DOWN
  screen.locator("[data-action=off-save]").click()
  panel = titled(screen, expect, "failed", WORDS[locale]["unknown"])
  for part in (".nk-outcome-title", ".nk-outcome-why p >> nth=1"):
    expect(panel.locator(part)).to_be_in_viewport(ratio=1)
  expect(page.locator("#shell-fab")).to_be_hidden()
  press(panel, "form")
  expect(panel).to_have_count(0)
  expect(page.locator("#shell-fab")).to_be_visible()


@SIZED
def test_a_new_day_off_ends_on_the_saved_one(usage_shell, size):
  opened, expect = usage_shell
  page = opened(*size)
  screen = days_off(page)
  add(page, "add-off")
  screen.locator("#off-date").fill("2026-12-23")
  screen.locator("#off-reason").fill("Trip")
  screen.locator("[data-action=off-mark]").click()
  titled(screen, expect, "saved", "Wed 23 Dec saved")
  expect(screen.locator(".nk-outcome")).to_have_count(0)
  expect(screen.locator("#off-reason")).to_have_value("Trip")
  expect(screen.locator(".nk-pane-row[data-key='date:2026-12-23']")).to_have_attribute("aria-current", "true")


@SIZED
@SPOKEN
@pytest.mark.parametrize("landed", [True, False])
def test_a_save_with_no_answer_is_read_before_it_is_sent_again(usage_shell, size, locale, landed):
  opened, expect = usage_shell
  page = opened(*size, locale=locale)
  screen = item(page)
  page.stand.refuse = DOWN
  screen.locator("[data-action=off-save]").click()
  panel = titled(screen, expect, "failed", WORDS[locale]["unknown"])
  page.stand.refuse = None
  if landed:
    page.stand.kept("PUT", CHRISTMAS, {"reason": "Holiday", "account": "aaa111"})
  press(panel, "again")
  titled(screen, expect, "saved", WORDS[locale]["saved"])
  assert len(page.stand.writes) == (1 if landed else 2)


@pytest.mark.parametrize("act", ["again", "form"])
def test_somebody_else_s_reason_after_a_lost_answer_is_not_written_over(usage_shell, act):
  opened, expect = usage_shell
  page = opened()
  screen = item(page)
  page.stand.refuse = DOWN
  screen.locator("[data-action=off-save]").click()
  panel = titled(screen, expect, "failed", WORDS["en-US"]["unknown"])
  page.stand.refuse = None
  page.stand.kept("PUT", CHRISTMAS, {"reason": "Moved", "account": "aaa111"})
  press(panel, act)
  expect(panel).to_have_count(0)
  expect(screen.locator("#item .refused")).to_contain_text("Somebody else changed it")
  expect(screen.locator("#off-reason")).to_have_value("Holiday")
  assert len(page.stand.writes) == 1


def test_a_rule_tried_again_is_built_on_the_week_as_it_is_now(usage_shell):
  """The work week is written whole: somebody else's day in it stays."""
  opened, expect = usage_shell
  page = opened()
  screen = days_off(page)
  screen.locator("#off-reason").fill("Rest")
  page.stand.refuse = REFUSED
  screen.locator("[data-action=off-save]").click()
  panel = screen.locator('.nk-outcome[data-kind="failed"]')
  expect(panel).to_be_visible()
  page.stand.refuse = None
  page.stand.answers["/v1/usage/workweek"]["off"].insert(0, {"weekday": "fri", "reason": "Study"})
  press(panel, "again")
  expect(screen.locator('.nk-outcome[data-kind="saved"]')).to_be_visible()
  assert page.stand.writes[-1][2]["off"] == [{"weekday": "fri", "reason": "Study"}, {"weekday": "sat", "reason": "Rest"}, {"weekday": "sun", "reason": "Weekend"}]


@SIZED
def test_a_sheet_s_red_stays_under_a_live_read_and_escape_goes_back_to_what_was_typed(usage_shell, size):
  opened, expect = usage_shell
  page = opened(*size)
  screen = page.locator("nereus-usage")
  screen.locator(".week thead button[data-date='2026-11-27']").click()
  screen.locator(".sheet #reason").fill("Trip")
  page.stand.refuse = REFUSED
  screen.locator(".sheet [data-action=mark]").click()
  panel = titled(screen, expect, "failed", "Fri 27 Nov was not saved")
  page.evaluate(usage.READ_AGAIN)
  expect(panel).to_be_visible()
  page.keyboard.press("Escape")
  expect(panel).to_have_count(0)
  expect(screen.locator(".sheet #reason")).to_have_value("Trip")
  page.stand.refuse = None
  screen.locator(".sheet [data-action=mark]").click()
  titled(screen, expect, "saved", "Fri 27 Nov saved")
  expect(screen.locator(".sheet")).to_have_count(0)
  expect(screen.locator(".nk-snack")).to_have_count(0)


@SIZED
@SPOKEN
def test_a_delete_is_refused_in_its_dialog_and_tried_again(usage_shell, size, locale):
  opened, expect = usage_shell
  page = opened(*size, locale=locale)
  screen = item(page, "Christmas")
  delete(page)
  page.stand.refuse = REFUSED
  screen.locator('.nk-dialog [data-act="ok"]').click()
  panel = titled(screen, expect, "failed", WORDS[locale]["kept"])
  page.stand.refuse = None
  press(panel, "again")
  titled(screen, expect, "saved", WORDS[locale]["deleted"])
  expect(screen.locator(".nk-dialog, .nk-snack")).to_have_count(0)
  expect(screen.locator(".nk-pane-row[data-key='date:2026-12-25']")).to_have_count(0)


@pytest.mark.parametrize("found", ["gone", "same", "another"])
def test_a_delete_with_no_answer_is_read_before_another_is_sent(usage_shell, found):
  opened, expect = usage_shell
  page = opened()
  screen = item(page, "Christmas")
  delete(page)
  page.stand.refuse = DOWN
  screen.locator('.nk-dialog [data-act="ok"]').click()
  panel = titled(screen, expect, "failed", "Fri 25 Dec may not have been deleted")
  page.stand.refuse = None
  if found == "gone":
    page.stand.kept("DELETE", CHRISTMAS, {})
  if found == "another":
    page.stand.kept("PUT", CHRISTMAS, {"reason": "On call", "account": "aaa111"})
  press(panel, "again")
  if found == "another":
    # Asked again, in a new dialog, and nothing sent.
    expect(screen.locator(".nk-dialog .nk-outcome")).to_have_count(0)
    expect(screen.locator('.nk-dialog [data-act="ok"]')).to_be_visible()
    assert len(page.stand.writes) == 1 and any(each["reason"] == "On call" for each in dayoffs(page))
    return
  titled(screen, expect, "saved", "Fri 25 Dec deleted")
  assert len(page.stand.writes) == (1 if found == "gone" else 2)


def test_an_approval_holds_a_day_off_and_an_ended_sign_in_asks_for_it(usage_shell):
  opened, expect = usage_shell
  page = opened()
  screen = item(page)
  page.stand.refuse = (401, {"error": {"code": "Unauthenticated", "message": "no token"}})
  screen.locator("[data-action=off-save]").click()
  panel = screen.locator('.nk-outcome[data-kind="failed"]')
  expect(panel.locator('[data-act="signin"]')).to_be_visible()
  press(panel, "form")
  expect(panel).to_have_count(0)
  page.stand.refuse = (409, {"error": {"code": "Held", "message": "it waits"}})
  screen.locator("[data-action=off-save]").click()
  expect(screen.locator(".nk-snack")).to_contain_text("waits for an approval")
  expect(screen.locator(".nk-outcome")).to_have_count(0)


@pytest.mark.parametrize("sunday", ["Family", None])
def test_save_after_back_from_a_lost_answer_keeps_the_week_as_somebody_else_left_it(usage_shell, sunday):
  opened, expect = usage_shell
  page = opened()
  screen = days_off(page)
  screen.locator("#off-reason").fill("Rest")
  page.stand.refuse = DOWN
  screen.locator("[data-action=off-save]").click()
  panel = titled(screen, expect, "failed", "Saturday may not have been saved")
  expect(panel).to_contain_text("The API failed: it may have done it.")
  page.stand.refuse = None
  week = page.stand.answers["/v1/usage/workweek"]
  week["off"] = [{"weekday": "sat", "reason": "Theirs"}, *([{"weekday": "sun", "reason": sunday}] if sunday else [])]
  press(panel, "form")
  expect(panel).to_have_count(0)
  expect(screen.locator("#item .refused")).to_contain_text("Somebody else changed it")
  # What they left is on the screen, to be checked; then Save is the person's word.
  expect(screen.locator(".nk-pane-row[data-key='weekly:sat'] .nk-pane-row-meta")).to_contain_text("Theirs")
  expect(screen.locator(".nk-pane-row[data-key='weekly:sun']")).to_have_count(1 if sunday else 0)
  screen.locator("[data-action=off-save]").click()
  expect(screen.locator('.nk-outcome[data-kind="saved"]')).to_be_visible()
  assert page.stand.writes[-1][2]["off"] == [{"weekday": "sat", "reason": "Rest"}, *([{"weekday": "sun", "reason": sunday}] if sunday else [])]


def test_a_change_after_back_is_not_written_over_and_the_person_s_own_lost_save_is_no_stranger(usage_shell):
  opened, expect = usage_shell
  page = opened()
  screen = item(page)
  for theirs, says in (("Theirs", "Somebody else changed it"), ("Holiday", "")):
    page.stand.refuse = DOWN
    screen.locator("#off-reason").fill("Holiday")
    screen.locator("[data-action=off-save]").click()
    panel = titled(screen, expect, "failed", WORDS["en-US"]["unknown"])
    page.stand.refuse = None
    press(panel, "form")
    expect(screen.locator("#item .refused")).to_have_text("It was not done yet.")
    # Later: another person's reason, or the lost one landing at last; the screen reads it by itself.
    page.stand.kept("PUT", CHRISTMAS, {"reason": theirs, "account": "aaa111"})
    page.evaluate(usage.READ_AGAIN)
    screen.locator("#off-reason").fill("Trip")
    screen.locator("[data-action=off-save]").click()
    if says:
      expect(screen.locator("#item .refused")).to_contain_text(says)
      expect(screen.locator("#off-reason")).to_have_value("Trip")
      assert [each["reason"] for each in dayoffs(page) if each["date"] == "2026-12-25"] == [theirs]
  titled(screen, expect, "saved", WORDS["en-US"]["saved"])
  assert [each["reason"] for each in dayoffs(page) if each["date"] == "2026-12-25"] == ["Trip"]


def test_a_404_of_the_list_after_a_lost_delete_is_no_deleted_day_off(usage_shell):
  opened, expect = usage_shell
  page = opened()
  screen = item(page, "Christmas")
  delete(page)
  page.stand.refuse = DOWN
  screen.locator('.nk-dialog [data-act="ok"]').click()
  panel = titled(screen, expect, "failed", "Fri 25 Dec may not have been deleted")
  page.stand.failing = {"/v1/usage/dayoffs": (404, {})}
  press(panel, "again")
  # The second red grows over the first, which then goes.
  expect(panel.last).to_contain_text("The days off could not be read")
  assert len(page.stand.writes) == 1
