"""After an invitation's acceptance the accept screen offers the way to sign in that is not linked yet (#3893, spec 0019),
in the real portal on test_accept_ways_browser.py's stand: when the card comes and when it does not, Add with the link the
API gave, Skip, and what the keyboard and a screen reader get. The profile's side of it, test_portal_sign_ins_browser.py."""
import os
import pathlib
import re
import threading

import pytest
import test_accept_ways_browser as ways

still_page = ways.still_page
baseline, button = ways.baseline, ways.button
PHONE, DESK, TOKEN = ways.PHONE, ways.DESK, ways.TOKEN
SIGN_INS = "/v1/me/sign-ins"
ANSWER = {"parameter": "kc_action_status", "done": "success", "left": "cancelled"}
LINK_GOOGLE = {"parameters": {"kc_action": "idp_link:google", "prompt": "select_account", "kc_idp_hint": "microsoft"}, "answer": ANSWER}
LINK_MICROSOFT = {"parameters": {"kc_action": "idp_link:microsoft", "kc_idp_hint": "google"}, "answer": ANSWER}
WITH_MICROSOFT = [
  {"provider": "google", "name": "Google", "linked": False, "inUse": False, "link": LINK_GOOGLE},
  {"provider": "microsoft", "name": "Microsoft", "linked": True, "account": "bia@example.com", "inUse": True},
]
WITH_GOOGLE = [
  {"provider": "google", "name": "Google", "linked": True, "account": "ana@example.com", "inUse": True},
  {"provider": "microsoft", "name": "Microsoft", "linked": False, "inUse": False, "link": LINK_MICROSOFT},
]
BOTH = [WITH_GOOGLE[0], {**WITH_MICROSOFT[1], "inUse": False}]
WORDS = "the API's and the login tool's words"
IN_TEAM = "You are in team payments"


class Handler(ways.Handler):
  def do_GET(self):
    if self.path != SIGN_INS:
      super().do_GET()
      return
    self.stand.requests.append(("GET", self.path, None, self.headers.get("Authorization")))
    self.stand.held.wait(20)
    try:
      self.json(*self.stand.sign_ins)
    except OSError:
      pass  # the page gave up on the answer


class Stand(ways.Stand):
  """The stand with the person's ways to sign in, whose answer waits while held is clear."""

  def __init__(self, sign_ins=(200, {"items": WITH_MICROSOFT})):
    super().__init__()
    self.server.RequestHandlerClass = type("AddHandler", (Handler,), {"stand": self, "files": ways.accept.portal.files()})
    self.sign_ins, self.held = sign_ins, threading.Event()
    self.held.set()

  def close(self):
    self.held.set()
    super().close()


def accepted(opened, expect, stand, size=PHONE, scheme="light", **answer):
  page = ways.back(opened, stand, size, scheme, **answer)
  button(page, "Accept").click()
  expect(page.locator("#accept-title")).to_have_text(IN_TEAM)
  return page


def project_active(page):
  page.wait_for_function("wanted => localStorage.getItem('nereus.project') === wanted", arg='{"org-x":"prj-x"}')


def test_the_card_names_the_way_not_linked_and_the_team_stays_one_click_away(still_page):
  opened, expect = still_page
  stand = Stand()
  page = accepted(opened, expect, stand)
  card = page.get_by_role("group", name="Add another way to sign in", exact=True)
  expect(card).to_be_visible()
  expect(card).to_contain_text("Add Google too, so you still get in if you lose your Microsoft account. You can also do it later, on your profile.")
  expect(card.get_by_role("button")).to_have_text(["Add Google", "Skip"])
  expect(button(page, "Open the team")).to_be_enabled()
  assert [bearer for _, at, _, bearer in stand.requests if at == SIGN_INS] == ["Bearer access"]
  page.locator('[data-language="pt-BR"]').first.dispatch_event("click")
  expect(page.locator("#accept-add button")).to_have_text(["Adicionar o Google", "Pular"])
  expect(page.locator("#accept-add h2")).to_have_text("Adicione outra forma de entrar")


def test_who_signed_up_with_google_is_offered_microsoft(still_page):
  opened, expect = still_page
  page = accepted(opened, expect, Stand((200, {"items": WITH_GOOGLE})), profile=ways.ANA)
  expect(page.locator("#accept-add button")).to_have_text(["Add Microsoft", "Skip"])
  expect(page.locator("#accept-add")).to_contain_text("if you lose your Google account")


def test_nothing_is_offered_or_asked_before_the_acceptance(still_page):
  opened, expect = still_page
  stand = Stand()
  page = ways.back(opened, stand)
  expect(button(page, "Accept")).to_be_enabled()
  expect(page.locator("#accept-add")).to_be_hidden()
  stand.accepted = (409, {"error": {"code": "NameTaken", "message": WORDS}})
  button(page, "Accept").click()
  expect(page.get_by_role("alert")).to_have_text("That User name is taken: choose another name.")
  expect(page.locator("#accept-add")).to_be_hidden()
  assert SIGN_INS not in stand.logged()


@pytest.mark.parametrize("answer", [
  (404, {"error": {"code": "NoSignIns", "message": WORDS}}),
  (503, {"error": {"code": "Unavailable", "message": WORDS}}),
  (200, {"items": "none"}),
  (200, {"items": BOTH}),
], ids=["no route", "an error", "no list", "both linked"])
def test_with_nothing_to_add_there_is_no_card_and_no_word_of_it(still_page, answer):
  opened, expect = still_page
  page = ways.back(opened, Stand(answer))
  with page.expect_event("requestfinished", lambda request: request.url.endswith(SIGN_INS)):
    button(page, "Accept").click()
  expect(button(page, "Open the team")).to_be_focused()
  # Two frames after the answer: the card would have been drawn.
  page.evaluate("() => new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done)))")
  expect(page.locator("#accept-add")).to_be_hidden()
  expect(page.locator("#accept-refused")).to_be_hidden()
  expect(page.locator("#accept")).not_to_contain_text(WORDS)


def test_open_the_team_never_waits_for_the_answer(still_page):
  opened, expect = still_page
  stand = Stand()
  stand.held.clear()
  page = accepted(opened, expect, stand)
  expect(button(page, "Open the team")).to_be_focused()
  with page.expect_navigation(url=f"{stand.url}/#/teams/open/tea-x"):
    page.keyboard.press("Enter")


def test_an_answer_that_comes_too_late_draws_nothing_under_the_persons_finger(still_page):
  opened, expect = still_page
  stand = Stand()
  stand.held.clear()
  page = ways.back(opened, stand)
  with page.expect_event("requestfailed", lambda request: request.url.endswith(SIGN_INS)):
    button(page, "Accept").click()
  stand.held.set()
  expect(button(page, "Open the team")).to_be_focused()
  expect(page.locator("#accept-add")).to_be_hidden()


def test_the_card_leaves_the_keyboard_where_it_was_and_is_all_a_screen_reader_hears(still_page):
  opened, expect = still_page
  stand = Stand()
  stand.held.clear()
  page = accepted(opened, expect, stand)
  expect(button(page, "Open the team")).to_be_focused()
  expect(page.locator("#accept")).to_have_attribute("aria-live", "polite")
  page.evaluate("""() => {
    window.changed = [];
    new MutationObserver((all) => all.forEach(({ target }) => window.changed.push(Boolean((target.closest ? target : target.parentElement).closest("#accept-add")))))
      .observe(document.getElementById("accept"), { subtree: true, childList: true, characterData: true, attributes: true });
  }""")
  stand.held.set()
  expect(page.locator("#accept-add")).to_be_visible()
  expect(button(page, "Open the team")).to_be_focused()
  heard = page.evaluate("window.changed")
  assert heard and all(heard), heard


@pytest.mark.parametrize("size", [(320, 568), PHONE, DESK])
def test_the_card_comes_below_open_the_team_and_moves_nothing_above_it(still_page, size):
  """A finger about to press Open the team finds it where it was, though the page centres what it shows; and from that
  button, which has the keyboard, Tab goes on to Add and to Skip."""
  opened, expect = still_page
  stand = Stand()
  stand.held.clear()
  page = accepted(opened, expect, stand, size)
  expect(button(page, "Open the team")).to_be_focused()
  above = ["#accept-title", "#accept-card", "#accept-open"]
  before = [page.locator(one).bounding_box() for one in above]
  stand.held.set()
  expect(page.locator("#accept-add")).to_be_visible()
  after = [page.locator(one).bounding_box() for one in above]
  assert all(abs(old[side] - new[side]) < 0.1 for old, new in zip(before, after) for side in old), (before, after)
  card, team = page.locator("#accept-add").bounding_box(), after[-1]
  assert card["y"] - (team["y"] + team["height"]) >= 8, (team, card)
  page.keyboard.press("Tab")
  expect(button(page, "Add Google")).to_be_focused()
  page.keyboard.press("Tab")
  expect(button(page, "Skip")).to_be_focused()


def test_add_starts_the_link_the_api_gave_with_nothing_of_the_invitation_in_the_tab(still_page):
  opened, expect = still_page
  stand = Stand()
  page = accepted(opened, expect, stand)
  button(page, "Add Google").click()
  # The profile's own link: no prompt or age of the portal's, so the login alone decides whether the sign-in is too old.
  assert ways.asked(page) == [["signin", {
    "ui_locales": "en", "extraQueryParams": LINK_GOOGLE["parameters"],
    "state": {"route": "#/profile/sign-in", "signIn": {"provider": "google", "name": "Google", "answer": ANSWER, "joined": True}},
  }]]
  # One way out at a time: the others wait too.
  for name in ("Add Google", "Skip", "Open the team"):
    expect(button(page, name)).to_be_disabled()
  left = page.evaluate("[JSON.stringify({ ...sessionStorage }), JSON.stringify({ ...localStorage }), location.href].join()")
  assert TOKEN not in left and "nereus.invitation" not in left, left
  # The home a refusal goes back to has the team's Project active, as Open the team makes it.
  project_active(page)
  assert not [at for at in stand.logged() if TOKEN in at]


def test_browser_back_from_the_provider_opens_the_profile_and_never_the_spent_link(still_page):
  opened, expect = still_page
  stand = Stand()
  page = accepted(opened, expect, stand)
  button(page, "Add Google").click()
  ways.asked(page)
  expect(page).to_have_url(f"{stand.url}/#/profile/sign-in")
  page.goto(f"{stand.issuer}/the-provider")
  page.go_back()
  page.wait_for_function("() => JSON.parse(sessionStorage.getItem('asked')).length === 2")
  assert ways.asked(page)[1] == ["signin", {"prompt": "none", "ui_locales": "en", "state": {"route": "#/profile/sign-in"}}]


def test_a_link_that_cannot_start_says_so_beside_the_team_and_can_be_tried_again(still_page):
  opened, expect = still_page
  stand = Stand()
  page = accepted(opened, expect, stand)
  page.evaluate("sessionStorage.setItem('offline', 'true')")
  button(page, "Add Google").focus()
  page.keyboard.press("Enter")
  expect(page.get_by_role("alert")).to_have_text("Google was not linked: the sign-in could not start. Check the connection and try again.")
  for name in ("Add Google", "Skip", "Open the team"):
    expect(button(page, name)).to_be_enabled()
  expect(page.locator("#accept-title")).to_have_text(IN_TEAM)
  expect(button(page, "Add Google")).to_be_focused()
  expect(page).to_have_url(f"{stand.url}/invitations/accept")
  expect(page.locator("body")).not_to_contain_text("the login tool's words")
  page.locator('[data-language="pt-BR"]').first.dispatch_event("click")
  expect(page.get_by_role("alert")).to_have_text("A conta Google não foi vinculada: não foi possível iniciar a entrada. Confira a conexão e tente de novo.")


def test_skip_opens_the_team(still_page):
  opened, expect = still_page
  stand = Stand()
  page = accepted(opened, expect, stand)
  with page.expect_navigation(url=f"{stand.url}/#/teams/open/tea-x"):
    button(page, "Skip").click()
  project_active(page)


def test_a_reload_after_the_acceptance_offers_neither_the_invitation_nor_the_card(still_page):
  opened, expect = still_page
  stand = Stand()
  page = accepted(opened, expect, stand)
  expect(button(page, "Add Google")).to_be_visible()
  asked = len(stand.requests)
  page.reload()
  expect(page.locator("#accept-title")).to_be_visible()
  expect(page.locator("#accept button:visible")).to_have_count(0)
  assert not [at for at in stand.logged()[asked:] if at.startswith("/v1/")]


def test_the_keyboard_reaches_the_team_add_and_skip_and_each_shows_its_focus(still_page):
  opened, expect = still_page
  page = accepted(opened, expect, Stand(), DESK)
  expect(button(page, "Add Google")).to_be_visible()
  page.evaluate("document.activeElement.blur()")
  stops = baseline.tabbed(page)
  baseline.assert_focus_shows(stops)
  assert [stop["key"] for stop in stops[-3:]] == ["accept-open", "accept-add-go", "accept-add-skip"]


@pytest.mark.parametrize("language", ["en", "pt-BR"])
@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("size", [(320, 568), PHONE, (768, 1024), DESK])
def test_the_card_fits_the_window_in_both_schemes_and_languages(still_page, size, scheme, language):
  opened, expect = still_page
  page = accepted(opened, expect, Stand(), size, scheme)
  expect(page.locator("#accept-add")).to_be_visible()
  if language == "pt-BR":
    page.locator('[data-language="pt-BR"]').first.dispatch_event("click")
    expect(page.locator("#accept-title")).to_have_text("Você está no time payments")
  baseline.assert_no_overflow(page)
  for one in page.locator("#accept button:visible").all():
    box = one.evaluate("node => [node.scrollWidth <= node.clientWidth, node.getBoundingClientRect().height]")
    assert box[0] and box[1] >= 40, (one.text_content(), box)
  folder = os.environ.get("NEREUS_SHOTS")
  if folder and size in (PHONE, DESK) and (language == "en" or scheme == "light"):
    pathlib.Path(folder).mkdir(parents=True, exist_ok=True)
    page.evaluate("document.activeElement.blur()")
    name = f"added-{'phone' if size == PHONE else 'desktop'}-{scheme}{'-pt' if language == 'pt-BR' else ''}"
    page.screenshot(path=str(pathlib.Path(folder) / f"{re.sub('[^a-z-]', '', name)}.png"))
