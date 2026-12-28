"""What Edit team's Save ends in (#4461; the mockup docs/specs/save-feedback/index.html, approved by the owner on 2026-12-26;
the NDS's outcome) in the real portal, on the Teams' stand-in API (test_teams_new_browser.py): green only once the API
answered, closing by itself, at a tap or at a key onto the saved team; red with why, the next step, Try again (the same
write, once) and Back to the form with the text kept; an answer that never came, a title of its own and the team read again;
a write an approval holds, neither; the browser's back, never a lost form; a long reason that scrolls; no motion under prefers-reduced-motion, and with it a circle that grows from the pressed button over the form
alone; focus, announcement and both languages. Screenshot baselines (#2706) of the two at rest. Skips when there is no
browser."""
import importlib.machinery
import importlib.util
import os
import pathlib
import re

import pytest

HERE = pathlib.Path(__file__).resolve().parent
# Where to keep pictures of the motion, for a person to look at; none by default.
SHOTS = os.environ.get("NEREUS_SHOTS")


def load(name, path):
  loader = importlib.machinery.SourceFileLoader(name, str(path))
  module = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
  loader.exec_module(module)
  return module


made = load("teams_new_browser_outcome", HERE / "test_teams_new_browser.py")
teams, baseline = made.teams, made.baseline
still_page = teams.still_page
PHONE, DESK, NOW, PAY, ORG = made.PHONE, made.DESK, made.NOW, made.PAY, made.ORG
WRITE = ("PUT", f"/v1/teams/teams/{teams.PAYMENTS}")
TEXT = "Pays the bills"
SENT = {"spec": {"owner": {"kind": "Project", "id": PAY}, "description": TEXT}, "mustNotExist": False}
# Answered before anything is written (onboard.js, sure): any other 5xx may have been written (#4546).
FAILED = (503, {"error": {"code": "AuditUnavailable", "message": "The API failed to write the team."}})
APPROVAL = "authorization/approvals/hold-payments"


# The green's own end taken away, so only the person closes it; the fill's waits (under 700 ms) stay.
NO_END = "() => { const wait = window.setTimeout.bind(window); window.setTimeout = (run, ms, ...rest) => (ms === 1200 ? 0 : wait(run, ms, ...rest)); }"


def editing(opened, stand, size, scheme="light", moving=False, language=None, sheet="Edit team payments", text=TEXT):
  """The page and the sheet of Edit team payments, with the description typed."""
  page = made.opened_with(opened, stand, size, project=PAY, scheme=scheme)
  if language:
    page.evaluate(f"window.localStorage.setItem('nereus.language', '{language}')")
    page.reload()
    page.locator("#teams:not([hidden]) #teams-split:not([data-loading])").wait_for()
  if moving:
    page.emulate_media(reduced_motion="no-preference")
  page.evaluate(f"() => {{ window.location.hash = '#/teams/teams/{teams.PAYMENTS}'; }}")
  page.locator('#teams-one [data-role="edit"]').click()
  form = page.locator(f'.nk-sheet[aria-label="{sheet}"]')
  form.locator('input[name="description"]').fill(text)
  return page, form


def out(form, kind):
  return form.locator(f'.nk-outcome[data-kind="{kind}"]')


def covered(expect, form, kind):
  """The outcome of the kind, once it covers the form."""
  panel = out(form, kind)
  expect(panel).to_be_visible()
  expect(panel).not_to_have_attribute("data-growing", "")
  return panel


@pytest.mark.parametrize("size", [PHONE, DESK])
def test_a_save_turns_green_after_the_answer_and_closes_onto_the_saved_team(still_page, size):
  opened, expect = still_page
  stand = made.Stand()
  held = stand.hold(*WRITE)
  page, form = editing(opened, stand, size)
  save = form.locator('[data-act="ok"]')
  save.click()
  made.sent_until(page, stand, *WRITE)
  # Sent and not answered: busy, and no green.
  expect(save).to_have_attribute("aria-busy", "true")
  expect(form.locator(".nk-outcome")).to_have_count(0)
  held.set()
  green = covered(expect, form, "saved")
  expect(green).to_have_accessible_name("Team payments saved")
  expect(green).to_be_focused()
  expect(form.locator(".nk-sheet-body")).to_have_attribute("inert", "")
  # By itself, onto the team as saved, said once more to a screen reader; Edit, drawn again, has the focus.
  expect(form).to_have_count(0)
  expect(page.locator(".nk-outcome-said[role=status]")).to_have_text("Team payments saved")
  expect(page.locator(".nk-snack")).to_have_count(0)
  expect(page.locator('#teams-one [data-role="edit"]')).to_be_focused()
  assert stand.sent(*WRITE) == [SENT]
  # The screen read again: the form opened anew holds what was saved.
  page.keyboard.press("Enter")
  expect(form.locator('input[name="description"]')).to_have_value(TEXT)


@pytest.mark.parametrize("way", ["tap", "Escape", "Enter"])
def test_a_tap_or_a_key_closes_the_green_before_its_time(still_page, way):
  opened, expect = still_page
  page, form = editing(opened, made.Stand(), PHONE)
  page.evaluate(NO_END)
  form.locator('[data-act="ok"]').click()
  green = covered(expect, form, "saved")
  page.wait_for_timeout(1400)
  expect(green).to_be_visible()
  if way == "tap":
    green.click()
  else:
    page.keyboard.press(way)
  expect(form).to_have_count(0)


@pytest.mark.parametrize("size", [PHONE, DESK])
def test_a_failed_save_says_why_and_try_again_sends_the_same_write_once(still_page, size):
  opened, expect = still_page
  stand = made.Stand()
  stand.answers[WRITE] = FAILED
  page, form = editing(opened, stand, size)
  form.locator('[data-act="ok"]').click()
  red = covered(expect, form, "failed")
  expect(red).to_have_attribute("role", "alertdialog")
  expect(red).to_have_accessible_name("Team payments was not saved")
  expect(red.locator("p")).to_have_text(["The API failed to write the team.", "What you typed is still in the form. Try again in a moment."])
  expect(red.locator("button")).to_have_text(["Try again", "Back to the form"])
  again = red.locator('[data-act="again"]')
  expect(again).to_be_focused()
  # It never closes by itself, and Tab stays on its two ways.
  page.wait_for_timeout(2200)
  expect(red).to_be_visible()
  page.keyboard.press("Tab")
  expect(red.locator('[data-act="form"]')).to_be_focused()
  page.keyboard.press("Tab")
  expect(again).to_be_focused()
  # The same write, once, however often it is pressed.
  del stand.answers[WRITE]
  held = stand.hold(*WRITE)
  again.dblclick()
  made.sent_until(page, stand, *WRITE, count=2)
  expect(again).to_have_attribute("aria-busy", "true")
  expect(red.locator('[data-act="form"]')).to_be_disabled()
  page.keyboard.press("Escape")
  expect(red).to_be_visible()
  held.set()
  covered(expect, form, "saved")
  expect(form).to_have_count(0)
  assert stand.sent(*WRITE) == [SENT, SENT]


def test_a_second_failure_replaces_the_first(still_page):
  opened, expect = still_page
  stand = made.Stand()
  stand.answers[WRITE] = FAILED
  page, form = editing(opened, stand, DESK)
  form.locator('[data-act="ok"]').click()
  covered(expect, form, "failed")
  stand.answers[WRITE] = (503, {"error": {"code": "AuditUnavailable", "message": "The cluster is away."}})
  form.locator('.nk-outcome [data-act="again"]').click()
  expect(form.locator(".nk-outcome")).to_have_count(1)
  expect(form.locator(".nk-outcome-why p").first).to_have_text("The cluster is away.")
  expect(form.locator('.nk-outcome [data-act="again"]')).to_be_focused()


@pytest.mark.parametrize("way", ["button", "Escape"])
@pytest.mark.parametrize("moving", [False, True])
def test_back_to_the_form_keeps_what_was_typed_and_gives_save_the_focus(still_page, way, moving):
  opened, expect = still_page
  stand = made.Stand()
  stand.answers[WRITE] = FAILED
  page, form = editing(opened, stand, PHONE, moving=moving)
  save = form.locator('[data-act="ok"]')
  save.click()
  red = covered(expect, form, "failed")
  if way == "button":
    red.locator('[data-act="form"]').click()
  else:
    page.keyboard.press("Escape")
  expect(form.locator(".nk-outcome")).to_have_count(0)
  expect(form).to_be_visible()
  expect(form.locator('input[name="description"]')).to_have_value(TEXT)
  expect(form.locator("[inert]")).to_have_count(0)
  expect(save).to_be_focused()
  # The form works again: a second Save, and Escape is the sheet's.
  del stand.answers[WRITE]
  save.click()
  expect(form).to_have_count(0)
  assert stand.sent(*WRITE) == [SENT, SENT]


@pytest.mark.parametrize("answer, said", [
  ((409, {"error": {"code": "Held", "message": f"teams/teams/payments is held by {APPROVAL}, and takes no change before it is approved."}}), f"teams/teams/payments is held by {APPROVAL}, and takes no change before it is approved."),
  ((200, {"result": "created", "held": {"approval": APPROVAL, "gate": "teams"}}), "Team payments waits for an approval: nothing changes before it is given."),
])
def test_a_write_an_approval_holds_is_neither_green_nor_red(still_page, answer, said):
  opened, expect = still_page
  stand = made.Stand()
  stand.answers[WRITE] = answer
  page, form = editing(opened, stand, PHONE)
  form.locator('[data-act="ok"]').click()
  notice = form.locator('.nk-notice[role="alert"]')
  expect(notice).to_have_text(said)
  expect(notice).to_have_attribute("data-tone", "warning")
  expect(form.locator(".nk-outcome")).to_have_count(0)
  expect(form.locator('[data-act="ok"]')).to_be_enabled()
  # The same after a failure: the red gives the form back, which says that it waits.
  stand.answers[WRITE] = FAILED
  form.locator('[data-act="ok"]').click()
  covered(expect, form, "failed")
  stand.answers[WRITE] = answer
  form.locator('.nk-outcome [data-act="again"]').click()
  expect(form.locator(".nk-outcome")).to_have_count(0)
  expect(notice).to_have_text(said)


def back(page):
  """The browser's back, from the page itself: go_back waits for a load that a change of the hash never does."""
  page.evaluate("() => window.history.back()")


def under(page, expect):
  """The team's page under the sheet is left for the list, the address the person came from."""
  expect(page).to_have_url(re.compile("#/teams$"))


@pytest.mark.parametrize("answer", [None, FAILED])
def test_back_while_the_save_runs_keeps_the_form_and_its_outcome(still_page, answer):
  opened, expect = still_page
  stand = made.Stand()
  if answer:
    stand.answers[WRITE] = answer
  held = stand.hold(*WRITE)
  page, form = editing(opened, stand, DESK)
  form.locator('[data-act="ok"]').click()
  made.sent_until(page, stand, *WRITE)
  back(page)
  under(page, expect)
  expect(form.locator('[data-act="ok"]')).to_have_attribute("aria-busy", "true")
  held.set()
  covered(expect, form, "failed" if answer else "saved")
  if answer:
    expect(form.locator('input[name="description"]')).to_have_value(TEXT)
  else:
    expect(form).to_have_count(0)


def test_back_on_a_red_is_back_to_the_form(still_page):
  opened, expect = still_page
  stand = made.Stand()
  stand.answers[WRITE] = FAILED
  page, form = editing(opened, stand, DESK)
  form.locator('[data-act="ok"]').click()
  covered(expect, form, "failed")
  back(page)
  under(page, expect)
  expect(form.locator(".nk-outcome")).to_have_count(0)
  expect(form.locator('input[name="description"]')).to_have_value(TEXT)
  expect(form.locator('[data-act="ok"]')).to_be_focused()


def test_back_on_a_green_lets_it_end_as_a_green_does(still_page):
  opened, expect = still_page
  page, form = editing(opened, made.Stand(), DESK)
  page.evaluate(NO_END)
  form.locator('[data-act="ok"]').click()
  green = covered(expect, form, "saved")
  back(page)
  under(page, expect)
  page.wait_for_timeout(600)
  expect(green).to_be_visible()
  green.click()
  expect(form).to_have_count(0)


def test_a_red_taken_away_while_it_grows_leaves_the_keys_alone(still_page):
  opened, expect = still_page
  stand = made.Stand()
  stand.answers[WRITE] = FAILED
  page, form = editing(opened, stand, DESK)
  # A redraw takes the sheet away the moment its red appears.
  page.evaluate("""() => new MutationObserver((_, watch) => {
    const red = document.querySelector(".nk-outcome[data-growing]");
    if (red) { watch.disconnect(); red.closest("dialog").remove(); }
  }).observe(document.body, { childList: true, subtree: true })""")
  form.locator('[data-act="ok"]').click()
  made.sent_until(page, stand, *WRITE)
  expect(form).to_have_count(0)
  page.wait_for_timeout(900)
  page.evaluate("() => { window.kept = []; window.addEventListener('keydown', (event) => window.kept.push(event.defaultPrevented)); document.activeElement.blur(); }")
  page.keyboard.press("Shift")
  made.until(page, "() => window.kept.length === 1")
  page.evaluate("() => { window.kept = []; document.body.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true, cancelable: true })); }")
  made.until(page, "() => window.kept.length === 1 && window.kept[0] === false")


LATE = "The API did not answer in time."
LOST = "The connection dropped before the API answered."
BROKE = "The API failed before it said whether it was done."
# The page's 20 s limit for a write, brought to 300 ms.
SOON = "() => { const wait = window.setTimeout.bind(window); window.setTimeout = (run, ms, ...rest) => wait(run, ms === 20000 ? 300 : ms, ...rest); }"


def unanswered(stand, page, how):
  """The write reaches the team and its answer never comes: too late, cut, a gateway's page in its place, or the API's own that it does not know."""
  if how == "cut":
    stand.dropped.add(WRITE)
  else:
    found = next(each for each in stand.teams if each["metadata"]["name"] == teams.PAYMENTS)
    found["spec"] = {**found["spec"], "description": TEXT}
    if how in ("gateway", "unknown"):
      stand.answers[WRITE] = (502, {}) if how == "gateway" else made.org.WRITE_UNKNOWN
    else:
      page.evaluate(SOON)
      stand.hold(*WRITE)


def answering(stand, how):
  if how == "cut":
    stand.dropped.clear()
  elif how in ("gateway", "unknown"):
    del stand.answers[WRITE]
  else:
    stand.gates.pop(WRITE).set()


@pytest.mark.parametrize("how, why", [("late", LATE), ("cut", LOST), ("gateway", BROKE), ("unknown", BROKE)])
def test_an_answer_that_never_came_says_it_may_not_be_saved_and_the_team_is_read_again(still_page, how, why):
  opened, expect = still_page
  stand = made.Stand()
  page, form = editing(opened, stand, DESK)
  unanswered(stand, page, how)
  form.locator('[data-act="ok"]').click()
  red = covered(expect, form, "failed")
  expect(red).to_have_accessible_name("Team payments may not be saved")
  expect(red.locator("p")).to_have_text([why, "Check the team before you save again."])
  expect(red.locator("button")).to_have_text(["Try again", "Back to the form"])
  if SHOTS:
    page.screenshot(path=f"{SHOTS}/unknown-{how}.png")
  answering(stand, how)
  red.locator('[data-act="form"]').click()
  expect(form.locator(".nk-outcome")).to_have_count(0)
  description = form.locator('input[name="description"]')
  expect(description).to_have_value(TEXT)
  form.locator('[data-act="cancel"]').click()
  expect(form).to_have_count(0)
  edit = page.locator('#teams-one [data-role="edit"]')
  expect(edit).to_be_focused()
  # Edit shows what the API holds, and the text it had before is a change that Save writes.
  edit.click()
  expect(description).to_have_value(TEXT)
  description.fill("")
  before = len(stand.sent(*WRITE))
  form.locator('[data-act="ok"]').click()
  covered(expect, form, "saved")
  assert made.sent_until(page, stand, *WRITE, count=before + 1)[-1] == {"spec": {"owner": SENT["spec"]["owner"]}, "mustNotExist": False}


def test_after_an_answer_that_never_came_the_form_compares_with_what_was_read(still_page):
  opened, expect = still_page
  stand = made.Stand()
  page, form = editing(opened, stand, PHONE)
  unanswered(stand, page, "gateway")
  form.locator('[data-act="ok"]').click()
  covered(expect, form, "failed").locator('[data-act="form"]').click()
  expect(form.locator(".nk-outcome")).to_have_count(0)
  answering(stand, "gateway")
  # The text the team had before the lost write: another one than it holds now, so it is written.
  form.locator('input[name="description"]').fill("")
  form.locator('[data-act="ok"]').click()
  covered(expect, form, "saved")
  assert made.sent_until(page, stand, *WRITE, count=2)[-1] == {"spec": {"owner": SENT["spec"]["owner"]}, "mustNotExist": False}


OTHERS = "<b>On call</b> of somebody else"


@pytest.mark.parametrize("now, tone, said", [
  (TEXT, "neutral", "It was saved: the team has this description."),
  (OTHERS, "warning", f"The team does not have your description. It has now: {OTHERS}"),
  ("", "warning", "The team does not have your description. It has none now."),
  (None, "warning", "The team could not be read, so it is not known whether it was saved."),
])
def test_the_form_back_from_an_unknown_outcome_says_what_the_team_holds_now(still_page, now, tone, said):
  opened, expect = still_page
  stand = made.Stand()
  page, form = editing(opened, stand, PHONE)
  unanswered(stand, page, "gateway")
  form.locator('[data-act="ok"]').click()
  red = covered(expect, form, "failed")
  if now is None:
    page.route(f"**/v1/teams/teams/{teams.PAYMENTS}", lambda route: route.fulfill(status=503) if route.request.method == "GET" else route.fallback())
  else:
    next(each for each in stand.teams if each["metadata"]["name"] == teams.PAYMENTS)["spec"]["description"] = now
  # What a screen reader is told: the alert's words, only where it can hear them.
  page.evaluate("""() => {
    window.heard = [];
    const alert = document.querySelector('.nk-sheet .nk-notice[role="alert"]');
    new MutationObserver(() => window.heard.push([alert.textContent, Boolean(alert.closest("[inert]"))])).observe(alert, { childList: true });
  }""")
  red.locator('[data-act="form"]').click()
  notice = form.locator('.nk-notice[role="alert"]')
  expect(notice).to_have_text(said)
  expect(notice).to_have_attribute("data-tone", tone)
  expect(notice).to_be_in_viewport()
  expect(notice.locator("b")).to_have_count(0)
  made.until(page, "() => window.heard.length === 1 && window.heard[0][1] === false")
  expect(form.locator('input[name="description"]')).to_have_value(TEXT)
  if SHOTS:
    page.screenshot(path=f"{SHOTS}/notice-{len(said)}.png")
  answering(stand, "gateway")
  held = stand.hold(*WRITE)
  form.locator('[data-act="ok"]').click()
  if now == TEXT:
    # Nothing to write.
    expect(form).to_have_count(0)
    assert stand.sent(*WRITE) == [SENT]
    return
  made.sent_until(page, stand, *WRITE, count=2)
  expect(notice).to_be_hidden()
  held.set()
  covered(expect, form, "saved")


@pytest.mark.parametrize("size", [PHONE, DESK])
@pytest.mark.parametrize("away", [False, True])
def test_a_green_after_back_leaves_the_focus_on_the_page_never_on_its_body(still_page, size, away):
  opened, expect = still_page
  stand = made.Stand()
  held = stand.hold(*WRITE)
  page, form = editing(opened, stand, size)
  form.locator('[data-act="ok"]').click()
  made.sent_until(page, stand, *WRITE)
  if away:
    page.evaluate("() => { window.location.hash = '#/projects'; }")
    expect(page.locator("#projects")).to_be_visible()
  else:
    back(page)
    under(page, expect)
  held.set()
  expect(form).to_have_count(0)
  if away:
    expect(page.locator("h1:focus")).to_be_visible()
  elif size == PHONE:
    expect(page.locator(f'#teams-rows [data-id="{teams.PAYMENTS}"]:focus')).to_be_visible()
  else:
    expect(page.locator(":focus")).to_be_visible()


def test_a_team_that_could_not_be_read_again_is_written_even_with_the_text_it_had(still_page):
  opened, expect = still_page
  stand = made.Stand()
  page, form = editing(opened, stand, PHONE)
  unanswered(stand, page, "gateway")
  form.locator('[data-act="ok"]').click()
  red = covered(expect, form, "failed")
  page.route(f"**/v1/teams/teams/{teams.PAYMENTS}", lambda route: route.fulfill(status=503) if route.request.method == "GET" else route.fallback())
  red.locator('[data-act="form"]').click()
  expect(form.locator(".nk-outcome")).to_have_count(0)
  answering(stand, "gateway")
  form.locator('input[name="description"]').fill("")
  form.locator('[data-act="ok"]').click()
  covered(expect, form, "saved")
  assert len(made.sent_until(page, stand, *WRITE, count=2)) == 2


@pytest.mark.parametrize("size, length", [(PHONE, 900), ((320, 568), 380)])
def test_a_long_reason_scrolls_and_the_two_buttons_stay_in_view(still_page, size, length):
  opened, expect = still_page
  stand = made.Stand()
  stand.answers[WRITE] = (503, {"error": {"code": "AuditUnavailable", "message": ("The API failed to write it. " * 40)[:length].strip()}})
  page, form = editing(opened, stand, size)
  form.locator('[data-act="ok"]').click()
  red = covered(expect, form, "failed")
  for act in ("again", "form"):
    expect(red.locator(f'[data-act="{act}"]')).to_be_in_viewport(ratio=1)
  # The reason alone scrolls, with the keys too, from its top to its end.
  core = red.locator(".nk-outcome-core")
  expect(red.locator(".nk-outcome-mark")).to_be_in_viewport(ratio=1)
  if SHOTS:
    page.screenshot(path=f"{SHOTS}/long-{size[0]}.png")
  page.keyboard.press("Shift+Tab")
  expect(core).to_be_focused()
  page.keyboard.press("End")
  expect(red.locator("p").last).to_be_in_viewport(ratio=1)
  made.until(page, "() => [...document.querySelectorAll('.nk-outcome-fill, .nk-outcome-core')].every((each) => each.scrollWidth <= each.clientWidth)")


@pytest.mark.parametrize("name", ["am", "saved"])
def test_a_team_named_as_a_piece_of_the_title_keeps_its_title_whole(still_page, name):
  opened, expect = still_page
  stand = made.Stand()
  next(each for each in stand.teams if each["metadata"]["name"] == teams.PAYMENTS)["spec"]["name"] = name
  _, form = editing(opened, stand, PHONE, sheet=f"Edit team {name}")
  form.locator('[data-act="ok"]').click()
  green = covered(expect, form, "saved")
  expect(green.locator("h2")).to_have_text(f"Team {name} saved")
  expect(green.locator(".nk-outcome-name")).to_have_text(name)
  made.until(form.page, "() => document.querySelector('.nk-outcome-title').firstChild.data === 'Team '")


def test_the_words_of_an_outcome_are_text_never_markup(still_page):
  opened, expect = still_page
  stand = made.Stand()
  stand.answers[WRITE] = (403, {"error": {"code": "Forbidden", "message": "<img src=x onerror=alert(1)> you may not update teams"}})
  _, form = editing(opened, stand, PHONE)
  form.locator('[data-act="ok"]').click()
  red = covered(expect, form, "failed")
  expect(red.locator("p")).to_have_text(["<img src=x onerror=alert(1)> you may not update teams", "What you typed is still in the form. Ask a tech-lead of the team, or an administrator."])
  expect(red.locator("img")).to_have_count(0)


def test_the_outcome_speaks_portuguese(still_page):
  opened, expect = still_page
  stand = made.Stand()
  stand.answers[WRITE] = (500, {})
  _, form = editing(opened, stand, PHONE, language="pt-BR", sheet="Editar time payments")
  form.locator('[data-act="ok"]').click()
  red = covered(expect, form, "failed")
  expect(red.locator("h2")).to_have_text("Time payments talvez não esteja salvo")
  expect(red.locator("p")).to_have_text(["A API falhou antes de dizer se foi feito.", "Confira o time antes de salvar de novo."])
  expect(red.locator("button")).to_have_text(["Tentar de novo", "Voltar ao formulário"])
  stand.answers[WRITE] = (503, {"error": {"code": "AuditUnavailable"}})
  red.locator('[data-act="again"]').click()
  expect(form.locator(".nk-outcome-title").last).to_have_text("Time payments não foi salvo")
  expect(form.locator(".nk-outcome")).to_have_count(1)
  expect(red.locator("p")).to_have_text(["A API falhou.", "O que você digitou continua no formulário. Tente de novo daqui a pouco."])
  del stand.answers[WRITE]
  red.locator('[data-act="again"]').click()
  expect(out(form, "saved").locator("h2")).to_have_text("Time payments salvo")


# Every animation of the page from now on, by its element and its frames, as Element.animate is asked for it.
RECORD = """() => {
  window.played = [];
  const animate = Element.prototype.animate;
  Element.prototype.animate = function (frames, options) {
    window.played.push({ of: this.className, at: this.getBoundingClientRect().toJSON(), frames: JSON.parse(JSON.stringify(frames)) });
    return animate.call(this, frames, options);
  };
}"""


@pytest.mark.parametrize("size", [PHONE, DESK])
def test_the_fill_grows_from_the_pressed_button_over_the_form_alone(still_page, size):
  opened, expect = still_page
  page, form = editing(opened, made.Stand(), size, moving=True)
  page.evaluate(RECORD)
  # The form at rest, after it slid in.
  page.wait_for_function("() => document.querySelector('.nk-sheet').getAnimations().length === 0")
  area = form.bounding_box()
  button = form.locator('[data-act="ok"]').bounding_box()
  form.locator('[data-act="ok"]').click()
  out(form, "saved").wait_for()
  fill = page.evaluate("() => window.played.find((each) => each.of === 'nk-outcome-fill')")
  x, y = (float(part) for part in re.search(r"^circle\(0px at ([\d.]+)px ([\d.]+)px\)$", fill["frames"][0]["clipPath"]).groups())
  assert abs(area["x"] + x - button["x"] - button["width"] / 2) <= 1.5
  assert abs(area["y"] + y - button["y"] - button["height"] / 2) <= 1.5
  # The whole screen on a phone; on a desktop the form's 400 px at the right, never the window.
  width = PHONE[0] if size == PHONE else 400
  assert abs(fill["at"]["width"] - width) <= 1 and fill["at"]["height"] == size[1] and fill["at"]["right"] == size[0]
  expect(form).to_have_count(0)


def test_reduced_motion_plays_nothing(still_page):
  opened, expect = still_page
  stand = made.Stand()
  stand.answers[WRITE] = FAILED
  page, form = editing(opened, stand, PHONE)
  page.evaluate(RECORD)
  form.locator('[data-act="ok"]').click()
  covered(expect, form, "failed")
  del stand.answers[WRITE]
  form.locator('.nk-outcome [data-act="again"]').click()
  covered(expect, form, "saved")
  expect(form).to_have_count(0)
  page.wait_for_function("() => window.played.filter((each) => String(each.of).startsWith('nk-')).length === 0")


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("size", [PHONE, DESK])
@pytest.mark.parametrize("kind", ["saved", "failed"])
def test_the_outcome_looks_as_the_mockup(still_page, kind, size, scheme):
  opened, expect = still_page
  stand = made.Stand()
  if kind == "failed":
    stand.answers[WRITE] = FAILED
  page, form = editing(opened, stand, size, scheme=scheme)
  # The green stays while the picture is taken.
  page.evaluate(NO_END)
  form.locator('[data-act="ok"]').click()
  covered(expect, form, kind)
  page.mouse.move(0, 0)
  baseline.assert_no_overflow(page)
  baseline.matches(page, baseline.split_name(f"teams-edit-{kind}", size, scheme))


@pytest.mark.skipif(not SHOTS, reason="pictures of the motion are for a person to look at: set NEREUS_SHOTS")
@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("size", [PHONE, DESK])
@pytest.mark.parametrize("kind", ["saved", "failed"])
def test_pictures_of_the_motion(still_page, kind, size, scheme):
  opened, _ = still_page
  stand = made.Stand()
  if kind == "failed":
    stand.answers[WRITE] = FAILED
  page, form = editing(opened, stand, size, scheme=scheme, moving=True)
  # Every animation of the outcome held at one moment of its way.
  page.evaluate("""() => {
    const animate = Element.prototype.animate;
    window.all = [];
    Element.prototype.animate = function (...given) { const made = animate.apply(this, given); made.pause(); window.all.push(made); return made; };
  }""")
  form.locator('[data-act="ok"]').click()
  out(form, kind).wait_for()
  for at in (120, 240, 380, 520, 700, 1000):
    page.evaluate("(at) => window.all.forEach((each) => { each.currentTime = at; })", at)
    page.screenshot(path=f"{SHOTS}/{kind}-{size[0]}-{scheme}-{at:04d}.png")
