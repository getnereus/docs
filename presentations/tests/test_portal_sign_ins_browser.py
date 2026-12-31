"""Ways to sign in (#3797, spec 0019, the mockup docs/specs/portal-pattern/sign-ins.html) in the real portal on a stand-in
API: the profile's card, Unlink with its question, Link's redirect with the parameters the API gave, and the way back."""
import json
import re

import pytest
from test_portal_profile_browser import APPROVALS, navigation

portal_page = navigation.portal_page
PATH = "/v1/me/sign-ins"
LINK = {"parameters": {"kc_action": "idp_link:microsoft", "kc_idp_hint": "google"}, "answer": {"parameter": "kc_action_status", "done": "success", "left": "cancelled"}}
GOOGLE = {"provider": "google", "name": "Google", "linked": True, "account": "ana@example.com", "inUse": True}
MICROSOFT = {"provider": "microsoft", "name": "Microsoft", "linked": True, "account": "ana@work.example.com", "inUse": False}
PASSKEY_LINK = {"parameters": {"kc_action": "webauthn-register-passwordless"}, "answer": LINK["answer"]}
PASSKEY = {"provider": "passkey", "name": "Passkey", "linked": True, "account": "Bitwarden", "standsAlone": False, "inUse": False}
NO_PASSKEY = {"provider": "passkey", "name": "Passkey", "linked": False, "standsAlone": False, "inUse": False, "link": PASSKEY_LINK}
NOT_LINKED = {"provider": "microsoft", "name": "Microsoft", "linked": False, "inUse": False, "link": LINK}
# The login library's stand-in with a redirect that only notes what it was asked, and a way back that brings the state.
OIDC = navigation.OIDC.replace("getUser()", """signinRedirect(asked) { sessionStorage.setItem("asked", JSON.stringify(asked)); return new Promise(() => {}); }
    signinRedirectCallback() { return this.getUser().then((user) => ({ ...user, state: JSON.parse(sessionStorage.getItem("state")) })); }
    getUser()""", 1)


def ways(*items):
  return {PATH: (200, {"items": list(items)})}


@pytest.fixture
def card(portal_page, monkeypatch):
  """card(api, ...): the profile open on a stand that answers api, and its card."""
  opened, expect = portal_page
  monkeypatch.setattr(navigation, "OIDC", OIDC)

  def run(api, width=1280, height=900, locale="en-US", back=None, joined=False, way=MICROSOFT):
    def before(page):
      # The way back from the login: the same page at /callback, with the state the sign-in kept.
      page.route(re.compile(r"/callback"), lambda route: route.fulfill(response=route.fetch(url=route.request.url.split("/callback")[0] + "/")))
    page = opened([APPROVALS], width=width, height=height, locale=locale, api=api, before=before)
    if back:
      state = {"route": "#/profile/sign-in", "signIn": {"provider": way["provider"], "name": way["name"], "answer": LINK["answer"], **({"joined": True} if joined else {})}}
      page.evaluate("state => sessionStorage.setItem('state', state)", json.dumps(state))
      page.goto(f"{page.stand.url}/callback?code=1&state=2&kc_action_status={back}")
    else:
      page.evaluate("location.hash = '#/profile/sign-in'")
    page.locator("#profile-session").wait_for()
    return page, page.locator("#profile-sign-ins"), expect
  return run


def row(box, name):
  return box.locator(".nk-setting").filter(has=box.page.locator(".nk-setting-label", has_text=name))


def test_the_card_opens_sign_in_and_security_and_the_only_way_in_cannot_be_unlinked(card):
  page, box, expect = card(ways(GOOGLE, NOT_LINKED))
  expect(row(box, "Google")).to_contain_text("Your only way in")
  expect(page.locator("#profile-cards > section").nth(0)).to_have_id("profile-sign-ins")
  expect(page.locator("#profile-cards > section").nth(1)).to_have_id("profile-session")
  # Each way has its provider's own mark (#4373).
  expect(box.locator(".nk-setting-lead svg[viewBox='0 0 48 48']")).to_have_count(1)
  expect(box.locator(".nk-setting-lead svg[viewBox='0 0 21 21']")).to_have_count(1)
  expect(row(box, "Google").locator(".nk-state-chip")).to_have_text("In use")
  expect(row(box, "Google").locator("button")).to_have_count(0)
  expect(box.get_by_role("button", name="Link Microsoft", exact=True)).to_have_text("Link")
  navigation.shot(page, "sign-ins-not-linked")


def test_link_goes_to_the_sign_in_with_the_parameters_the_api_gave(card):
  page, box, expect = card(ways(GOOGLE, NOT_LINKED))
  box.get_by_role("button", name="Link Microsoft").click()
  expect(box.get_by_role("button", name="Link Microsoft")).to_be_disabled()
  asked = json.loads(page.wait_for_function("() => sessionStorage.getItem('asked')").json_value())
  assert asked["ui_locales"] == "en" and asked["extraQueryParams"] == LINK["parameters"] and asked["state"]["route"] == "#/profile/sign-in"


def unlinking(page, box, name="Microsoft", then=None):
  """Unlink confirmed; answers its question's dialog, which the outcome fills (#4472). then: the ways the API lists from the
  unlink on, given before it is confirmed, since the card reads them once, as soon as the unlink is answered (#4632)."""
  box.get_by_role("button", name=f"Unlink {name}").click()
  dialog = page.get_by_role("alertdialog", name=f"Unlink {name}?")
  dialog.wait_for()
  dialog = page.locator(".nk-dialog")
  if then:
    page.stand.api.update(then)
  dialog.locator('[data-act="ok"]').click()
  return dialog


def told(dialog, expect, title, lines, buttons):
  red = dialog.locator('.nk-outcome[data-kind="failed"]:not([inert])')
  expect(red).to_have_accessible_name(title)
  expect(red).to_have_accessible_description(" ".join(lines))
  expect(red.locator("p")).to_have_text(lines)
  expect(red.locator("button")).to_have_text(buttons)
  expect(red.locator("button").first).to_be_focused()
  expect(red).not_to_have_attribute("data-growing", "")
  expect(dialog.page.locator(".nk-snack")).to_have_count(0)
  return red


def deletes(page):
  return len([asked for asked in page.stand.asked if asked.startswith("DELETE")])


UNLINK = f"DELETE {PATH}/microsoft"
ENDED = (200, {"name": "microsoft", "result": "deleted", "sessions": "ended"})
LOOK = "Check your ways to sign in before you try again."
MAYBE = "Microsoft may not have been unlinked"


UNKNOWN = (503, {"error": {"code": "WriteUnknown", "message": "it is not known whether it was deleted"}})


def lost(card, answer=(504, {}), **more):
  """An unlink whose answer never came."""
  page, box, expect = card({**ways(GOOGLE, MICROSOFT), UNLINK: answer}, **more)
  dialog = unlinking(page, box)
  return page, box, expect, dialog, told(dialog, expect, MAYBE, ["The API failed before it said whether it was done.", LOOK], ["Try again", "Back"])


@pytest.mark.parametrize("answer", [(504, {}), UNKNOWN], ids=["gateway", "unknown"])
def test_a_lost_unlink_that_was_done_ends_the_other_sessions_on_try_again(card, answer):
  page, box, expect, dialog, red = lost(card, answer)
  page.stand.api.update({**ways(GOOGLE, NOT_LINKED), UNLINK: (404, {"error": {"code": "NotLinked", "message": "..."}})})
  red.locator('[data-act="again"]').click()
  expect(dialog.locator('.nk-outcome[data-kind="saved"]')).to_have_accessible_name("Microsoft unlinked")
  expect(dialog).to_have_count(0)
  expect(box.get_by_role("button", name="Link Microsoft")).to_be_focused()


def test_back_from_a_lost_unlink_that_was_done_says_the_other_sessions_are_not_known(card):
  page, box, expect, dialog, red = lost(card)
  page.stand.api.update({**ways(GOOGLE, NOT_LINKED), UNLINK: ENDED})
  red.locator('[data-act="form"]').click()
  expect(dialog).to_have_count(0)
  expect(box.get_by_role("alert")).to_have_text("Microsoft was unlinked, but it is not known whether your other sessions ended. Try again.")
  assert deletes(page) == 1
  box.get_by_role("button", name="Try again").click()
  expect(page.locator(".nk-snack")).to_contain_text("Your other sessions ended")


def test_an_account_linked_again_after_a_lost_unlink_is_never_unlinked(card):
  page, box, expect, dialog, red = lost(card)
  page.stand.api.update(ways(GOOGLE, {**MICROSOFT, "account": "ana@other.example.com"}))
  red.locator('[data-act="again"]').click()
  told(dialog, expect, "Microsoft was not unlinked", ["Microsoft was linked again meanwhile, so it stays."], ["Try again", "Back"])
  assert deletes(page) == 1


@pytest.mark.parametrize("answer, why, buttons", [
  ((502, {}), ["Your ways to sign in could not be read, so it is not known whether it was done.", LOOK], ["Try again", "Back"]),
  ((401, {}), ["Your sign-in ended", "Sign in again."], ["Sign in again", "Back"]),
])
def test_nothing_is_sent_again_while_the_ways_cannot_be_read(card, answer, why, buttons):
  page, box, expect, dialog, red = lost(card)
  page.stand.api[PATH] = answer
  red.locator('[data-act="again"]').click()
  told(dialog, expect, MAYBE, why, buttons)
  assert deletes(page) == 1


@pytest.mark.parametrize("width", [390, 1280])
def test_a_sign_in_that_ended_leads_to_signing_in_again(card, width):
  page, box, expect = card({**ways(GOOGLE, MICROSOFT), UNLINK: (401, {})}, width=width)
  red = told(unlinking(page, box), expect, "Microsoft was not unlinked", ["Your sign-in ended", "Sign in again."], ["Sign in again", "Back"])
  red.locator("button").first.click()
  page.wait_for_function("() => (JSON.parse(sessionStorage.getItem('asked')) || { state: {} }).state.route === '#/profile/sign-in'")


def test_a_way_unlinked_in_another_tab_is_said_so(card):
  page, box, expect = card({**ways(GOOGLE, MICROSOFT), UNLINK: (404, {"error": {"code": "NotLinked", "message": "..."}})})
  dialog = unlinking(page, box)
  expect(dialog.locator('.nk-outcome[data-kind="saved"]')).to_have_accessible_name("Microsoft was already unlinked")


def test_unlink_asks_first_and_cancel_changes_nothing(card):
  page, box, expect = card(ways(GOOGLE, MICROSOFT))
  box.get_by_role("button", name="Unlink Microsoft").click()
  dialog = page.get_by_role("alertdialog")
  expect(dialog).to_contain_text("ana@work.example.com will no longer sign you in. Google keeps working")
  expect(dialog).to_contain_text("You will be signed out everywhere else, the CLI included; you stay signed in here.")
  navigation.shot(page, "sign-ins-ask")
  dialog.get_by_role("button", name="Cancel").click()
  expect(dialog).to_have_count(0)
  assert not [asked for asked in page.stand.asked if asked.startswith("DELETE")]


def test_an_unlinked_way_is_offered_again_and_the_focus_stays_on_its_row(card):
  page, box, expect = card({**ways(GOOGLE, MICROSOFT), f"DELETE {PATH}/microsoft": (200, {"name": "microsoft", "result": "deleted", "sessions": "ended"})})
  box.get_by_role("button", name="Unlink Microsoft").click()
  page.stand.api.update(ways(GOOGLE, NOT_LINKED))
  page.get_by_role("alertdialog").get_by_role("button", name="Unlink").click()
  expect(page.locator(".nk-outcome-said[role=status]")).to_have_text("Microsoft unlinked")
  expect(page.locator(".nk-snack")).to_have_count(0)
  expect(box.get_by_role("button", name="Link Microsoft")).to_be_focused()


def test_the_question_before_an_unlink_says_in_portuguese_that_the_other_sessions_end(card):
  page, box, expect = card(ways(GOOGLE, MICROSOFT), width=390, height=844, locale="pt-BR")
  box.get_by_role("button", name="Desvincular Google").click()
  dialog = page.get_by_role("alertdialog")
  expect(dialog).to_contain_text("Você será desconectado em todos os outros lugares, inclusive na CLI; aqui você continua conectado.")
  navigation.shot(page, "sign-ins-ask-pt-phone")


def test_sessions_that_could_not_be_ended_are_told_and_try_again_ends_them(card):
  """#3806: the unlink stands, so the notice never says nothing changed, and trying again asks no second question."""
  page, box, expect = card({**ways(GOOGLE, MICROSOFT), f"DELETE {PATH}/microsoft": (200, {"name": "microsoft", "result": "deleted", "sessions": "left"})})
  box.get_by_role("button", name="Unlink Microsoft").click()
  page.stand.api.update(ways(GOOGLE, NOT_LINKED))
  page.get_by_role("alertdialog").get_by_role("button", name="Unlink").click()
  notice = box.get_by_role("alert")
  expect(notice).to_have_text("Microsoft was unlinked, but your other sessions could not be ended. Try again.")
  expect(box.get_by_role("button", name="Link Microsoft")).to_be_visible()
  navigation.shot(page, "sign-ins-sessions-left")
  page.stand.api.update({f"DELETE {PATH}/microsoft": (503, {"error": {"code": "Unavailable", "message": "..."}})})
  # The list read after the refusal: until then the first try is in flight, and would meet the answer set for the second.
  refused = []
  page.on("response", lambda answer: refused.append(answer.status) if answer.request.method == "DELETE" else None)
  with page.expect_response(lambda answer: answer.request.method == "GET" and answer.url.endswith(PATH) and refused == [503]):
    box.get_by_role("button", name="Try again").click()
  expect(notice).to_have_text("Microsoft was unlinked, but your other sessions could not be ended. Try again.")
  expect(box.get_by_role("button", name="Try again")).to_be_enabled()
  page.stand.api.update({f"DELETE {PATH}/microsoft": (404, {"error": {"code": "NotLinked", "message": "..."}})})
  box.get_by_role("button", name="Try again").click()
  expect(page.locator(".nk-snack")).to_contain_text("Your other sessions ended")
  expect(notice).to_have_count(0)
  expect(box.get_by_role("button", name="Link Microsoft")).to_be_focused()


def test_a_question_cancelled_keeps_the_notice_of_the_sessions_still_open(card):
  apple = {**MICROSOFT, "provider": "apple", "name": "Apple", "account": "ana@third.example.com"}
  page, box, expect = card({**ways(GOOGLE, MICROSOFT, apple), UNLINK: (200, {"name": "microsoft", "result": "deleted", "sessions": "left"})})
  unlinking(page, box, then=ways(GOOGLE, NOT_LINKED, apple))
  notice = box.get_by_role("alert")
  expect(notice).to_have_text("Microsoft was unlinked, but your other sessions could not be ended. Try again.")
  box.get_by_role("button", name="Unlink Apple").click()
  page.locator(".nk-dialog").get_by_role("button", name="Cancel").click()
  expect(page.locator(".nk-dialog")).to_have_count(0)
  # The card drawn again, here by another language, still says it.
  page.locator('[data-language="pt-BR"]').first.dispatch_event("click")
  expect(page.locator("html")).to_have_attribute("lang", "pt-BR")
  expect(notice).to_contain_text("Microsoft")
  page.stand.api[UNLINK] = (404, {"error": {"code": "NotLinked", "message": "..."}})
  box.locator('[data-sign-in="retry"]').click()
  expect(page.locator(".nk-snack")).to_be_visible()
  expect(notice).to_have_count(0)


def test_an_unlink_that_fails_keeps_the_notice_of_the_sessions_still_open(card):
  apple = {**MICROSOFT, "provider": "apple", "name": "Apple", "account": "ana@third.example.com"}
  page, box, expect = card({**ways(GOOGLE, MICROSOFT, apple), UNLINK: (200, {"name": "microsoft", "result": "deleted", "sessions": "left"}),
                            f"DELETE {PATH}/apple": (500, {"error": {"code": "Internal", "message": "..."}})})
  unlinking(page, box, then=ways(GOOGLE, NOT_LINKED, apple))
  notice = box.get_by_role("alert")
  expect(notice).to_contain_text("Microsoft was unlinked")
  box.get_by_role("button", name="Unlink Apple").click()
  dialog = page.locator(".nk-dialog")
  dialog.locator('.nk-dialog-actions [data-act="ok"]').click()
  dialog.locator('.nk-outcome[data-kind="failed"] [data-act="form"]').click()
  dialog.get_by_role("button", name="Cancel").click()
  expect(dialog).to_have_count(0)
  expect(notice).to_contain_text("Microsoft was unlinked")
  expect(box.locator('[data-sign-in="retry"]')).to_be_visible()


def test_try_again_never_unlinks_a_way_linked_again_meanwhile(card):
  page, box, expect = card({**ways(GOOGLE, MICROSOFT), f"DELETE {PATH}/microsoft": (200, {"name": "microsoft", "result": "deleted", "sessions": "left"})})
  box.get_by_role("button", name="Unlink Microsoft").click()
  page.stand.api.update(ways(GOOGLE, NOT_LINKED))
  page.get_by_role("alertdialog").get_by_role("button", name="Unlink").click()
  expect(box.get_by_role("button", name="Try again")).to_be_visible()
  page.stand.api.update(ways(GOOGLE, MICROSOFT))
  box.get_by_role("button", name="Try again").click()
  expect(box.get_by_role("button", name="Unlink Microsoft")).to_be_visible()
  expect(box.get_by_role("button", name="Try again")).to_have_count(0)
  assert len([asked for asked in page.stand.asked if asked.startswith("DELETE")]) == 1


def test_an_unlink_refused_as_the_last_way_says_so_and_reads_the_list_again(card):
  refused = (409, {"error": {"code": "LastSignIn", "message": "it is your only way to sign in"}})
  page, box, expect = card({**ways(GOOGLE, MICROSOFT), f"DELETE {PATH}/google": refused})
  dialog = unlinking(page, box, "Google", then=ways(GOOGLE, NOT_LINKED))
  red = told(dialog, expect, "Google was not unlinked", ["Google is now your only way in, so it stays linked."], ["Try again", "Back"])
  red.locator('[data-act="form"]').click()
  dialog.get_by_role("button", name="Cancel").click()
  expect(row(box, "Google").locator("button")).to_have_count(0)


def test_an_unlink_that_failed_says_nothing_changed(card):
  page, box, expect = card({**ways(GOOGLE, MICROSOFT), f"DELETE {PATH}/google": (503, {"error": {"code": "AuditUnavailable", "message": "..."}})})
  dialog = unlinking(page, box, "Google")
  red = told(dialog, expect, "Google was not unlinked", ["The API failed.", "Nothing changed: try again in a moment."], ["Try again", "Back"])
  red.locator('[data-act="form"]').click()
  dialog.get_by_role("button", name="Cancel").click()
  expect(box.get_by_role("button", name="Unlink Google")).to_be_enabled()


@pytest.mark.parametrize("back, items, seen, text", [
  ("success", (GOOGLE, MICROSOFT), ".nk-snack", "Conta Microsoft vinculada"),
  ("cancelled", (GOOGLE, NOT_LINKED), "#profile-sign-ins .nk-notice", "A conta Microsoft não foi vinculada: você saiu antes do fim."),
  ("error", (GOOGLE, NOT_LINKED), "#profile-sign-ins .nk-notice", "A conta Microsoft não foi vinculada: a Microsoft não respondeu. Nada mudou."),
])
def test_the_way_back_is_the_same_screen_with_its_message(card, back, items, seen, text):
  page, box, expect = card(ways(*items), width=390, height=844, locale="pt-BR", back=back)
  expect(page.locator(seen)).to_contain_text(text)
  expect(page).to_have_url(re.compile(r"^http://[^/]+/#/profile/sign-in$"))
  navigation.shot(page, f"sign-ins-back-{back}")


@pytest.mark.parametrize("back, items, seen, text", [
  ("success", (GOOGLE, MICROSOFT), ".nk-snack", "Microsoft linked"),
  ("cancelled", (GOOGLE, NOT_LINKED), "#profile-sign-ins .nk-notice", "Microsoft was not linked: you left before the end. You are in the team already."),
])
def test_a_link_started_after_an_acceptance_ends_here_and_says_the_person_is_in_the_team(card, back, items, seen, text):
  """#3893: the accept screen's Add is this card's Link, so its way back is this card's too."""
  page, box, expect = card(ways(*items), back=back, joined=True)
  expect(page.locator(seen)).to_contain_text(text)
  expect(page).to_have_url(re.compile(r"^http://[^/]+/#/profile/sign-in$"))
  expect(box.locator("[data-sign-in='microsoft']")).to_have_text("Unlink" if back == "success" else "Link")


def test_a_list_that_cannot_be_read_fails_its_card_alone_and_try_again_reads_it(card):
  page, box, expect = card({PATH: (503, {"error": {"code": "Unavailable", "message": "..."}})})
  expect(box.get_by_role("alert")).to_have_text("Your ways to sign in could not be read.")
  expect(page.locator("#profile-session")).to_be_visible()
  page.stand.api.update(ways(GOOGLE, NOT_LINKED))
  box.get_by_role("button", name="Try again").click()
  expect(row(box, "Google")).to_contain_text("ana@example.com")


def test_a_login_with_nothing_to_manage_shows_no_card(card):
  page, box, expect = card({PATH: (404, {"error": {"code": "NoSignIns", "message": "..."}})})
  expect(box).to_have_count(0)
  expect(page.locator("#profile-session")).to_be_visible()


# A passkey (#284, spec 0021): one more row, created on a page of the login and removed here.

def test_create_goes_to_the_login_with_the_parameters_the_api_gave(card):
  page, box, expect = card(ways(GOOGLE, NOT_LINKED, NO_PASSKEY))
  expect(row(box, "Passkey")).to_contain_text("None created")
  navigation.shot(page, "sign-ins-passkey-none")
  create = box.locator("[data-sign-in='passkey']")
  expect(create).to_have_text("Create")
  create.click()
  asked = json.loads(page.wait_for_function("() => sessionStorage.getItem('asked')").json_value())
  assert asked["extraQueryParams"] == PASSKEY_LINK["parameters"] and asked["state"]["signIn"]["provider"] == "passkey"


def test_the_last_account_stays_linked_beside_a_passkey_and_says_why(card):
  page, box, expect = card(ways(GOOGLE, NOT_LINKED, PASSKEY))
  expect(row(box, "Google")).to_contain_text("it brings you back if you lose the passkey")
  expect(row(box, "Google").locator("button")).to_have_count(0)
  expect(row(box, "Passkey")).to_contain_text("Bitwarden")


@pytest.mark.parametrize("width, height", [(390, 844), (1280, 900)], ids=["phone", "computer"])
def test_a_passkey_created_fills_the_whole_window_with_the_green_and_leaves_the_focus_on_its_row(card, width, height):
  page, box, expect = card(ways(GOOGLE, PASSKEY), width=width, height=height, locale="pt-BR", back="success", way=PASSKEY)
  green = page.locator('.nk-dialog .nk-outcome[data-kind="saved"]')
  expect(green).to_have_accessible_name("Passkey criada")
  # The dialog's own entrance would draw the green smaller than the window at first.
  expect(page.locator(".nk-dialog")).to_have_css("animation-name", "none")
  page.wait_for_function("""([width, height]) => {
    const box = document.querySelector('.nk-dialog .nk-outcome[data-kind="saved"]')?.getBoundingClientRect();
    return box && box.x === 0 && box.y === 0 && box.width === width && box.height === height;
  }""", arg=[width, height])
  navigation.shot(page, f"sign-ins-passkey-created-{width}")
  expect(page.locator(".nk-dialog")).to_have_count(0)
  expect(page.locator(".nk-snack")).to_have_count(0)
  expect(box.locator("[data-sign-in='passkey']")).to_be_focused()
  expect(page).to_have_url(re.compile(r"^http://[^/]+/#/profile/sign-in$"))


def test_another_place_opened_during_the_green_is_not_covered_by_it(card):
  page, box, expect = card(ways(GOOGLE, PASSKEY), back="success", way=PASSKEY)
  page.locator('.nk-dialog .nk-outcome[data-kind="saved"]').wait_for()
  # Noted by the page itself, since the green goes by itself too, a little later.
  page.evaluate("""() => {
    addEventListener("hashchange", () => setTimeout(() => { document.body.dataset.covered = String(Boolean(document.querySelector("dialog[open]"))); }, 50), { once: true });
    location.hash = "#/";
  }""")
  expect(page.locator("body")).to_have_attribute("data-covered", "false")


def test_a_passkey_given_up_says_so_with_no_green(card):
  page, box, expect = card(ways(GOOGLE, NO_PASSKEY), back="cancelled", way=PASSKEY)
  expect(box.locator(".nk-notice")).to_contain_text("No passkey was created: you left before the end.")
  expect(page.locator(".nk-outcome")).to_have_count(0)


def test_remove_asks_first_and_takes_the_passkey_away(card):
  page, box, expect = card({**ways(GOOGLE, PASSKEY), f"DELETE {PATH}/passkey": (200, {"name": "passkey", "result": "deleted", "sessions": "ended"})})
  box.locator("[data-sign-in='passkey']").click()
  expect(page.get_by_role("alertdialog", name="Remove your passkey?")).to_contain_text("Google keeps working")
  navigation.shot(page, "sign-ins-passkey-remove")
  assert deletes(page) == 0
  page.stand.api.update(ways(GOOGLE, NO_PASSKEY))
  dialog = page.locator(".nk-dialog")
  dialog.locator('[data-act="ok"]').click()
  expect(dialog.locator('.nk-outcome[data-kind="saved"]')).to_have_accessible_name("Passkey removed")
  expect(dialog).to_have_count(0)
  assert deletes(page) == 1
  expect(row(box, "Passkey")).to_contain_text("None created")


# The account used to sign in (#4455), in the menu and in This session.
WORK = {**navigation.ANA, "identityProvider": "microsoft"}
SECOND = ways({**GOOGLE, "inUse": False}, {**MICROSOFT, "inUse": True})
DOWN = (503, {"error": {"code": "Unavailable", "message": "..."}})
LOCALES = {"en-US": "Signed in with Microsoft", "pt-BR": "Entrou com Microsoft"}


def menu_line(opened, api, width=1440, person=WORK, locale="en-US", before=None):
  """The portal with its menu in sight, and the line under the name at its foot."""
  page = opened(navigation.SIX, width=width, height=900 if width > 600 else 844, locale=locale, api=api, person=person, before=before)
  if width < 600:
    page.locator("#menu").click()
    navigation.settled(page, lambda box: box["x"] == 0)
  return page, page.locator("#menu-email")


def reads(page):
  return page.stand.asked.count(PATH)


@pytest.mark.parametrize("width", [390, 1440])
@pytest.mark.parametrize("locale", list(LOCALES))
def test_the_menu_and_this_session_say_the_account_used_to_sign_in(portal_page, width, locale):
  opened, expect = portal_page
  page, line = menu_line(opened, SECOND, width, locale=locale)
  expect(line).to_be_visible()
  expect(line).to_have_text("ana@work.example.com")
  navigation.shot(page, f"account-menu-{width}-{locale}")
  navigation.open_account(page)
  # The button opens the account's menu (#4374), so its name is the name and the account it shows, not Your profile.
  expect(page.locator("#menu-account")).to_have_accessible_name(re.compile(r"^Ana Example\s+ana@work\.example\.com$"))
  page.locator("#menu-profile").click()
  page.locator("#profile-rows .nk-pane-row").first.wait_for()
  page.evaluate("location.hash = '#/profile/you'")
  expect(page.locator("#profile-you-email")).to_contain_text("ana@example.com")
  page.evaluate("location.hash = '#/profile/sign-in'")
  expect(page.locator("#profile-via .nk-setting-label")).to_have_text(LOCALES[locale])
  expect(page.locator("#profile-via .nk-setting-line")).to_have_text(["ana@work.example.com", "auth.example.com"])
  navigation.shot(page, f"account-session-{width}-{locale}")
  # A language chosen draws the menu again, with the same account.
  page.evaluate("location.hash = '#/profile/preferences'")
  page.locator("#profile-cards").get_by_text("English" if locale == "pt-BR" else "Português").first.click()
  expect(page.locator("html")).to_have_attribute("lang", "en" if locale == "pt-BR" else "pt-BR")
  expect(line).to_have_text("ana@work.example.com")


@pytest.mark.parametrize("width", [390, 1440])
def test_the_account_as_a_bar_says_the_account_and_the_profile_it_opens(portal_page, width):
  opened, expect = portal_page
  page, line = menu_line(opened, SECOND, width)
  button = page.locator("#menu-account")
  expect(line).to_have_text("ana@work.example.com")
  expect(button).not_to_have_attribute("aria-label", re.compile("."))
  page.evaluate("location.hash = '#/profile/preferences'")
  cards = page.locator("#profile-cards")
  cards.locator('[data-item="account"] [data-value="bar"]').click()
  expect(button).to_have_attribute("aria-label", "Your profile: ana@work.example.com")
  expect(line).to_have_text("ana@work.example.com")
  cards.get_by_text("Português").first.click()
  expect(button).to_have_attribute("aria-label", "Seu perfil: ana@work.example.com")
  cards.locator('[data-item="account"] [data-value="menu"]').click()
  expect(button).not_to_have_attribute("aria-label", re.compile("."))


@pytest.mark.parametrize("api", [ways({**GOOGLE, "inUse": False}, MICROSOFT), {PATH: DOWN}, {PATH: (404, {"error": {"code": "NoSignIns", "message": "..."}})}, {PATH: (200, {"items": "x"})}],
                         ids=["none in use", "down", "no ways", "not a list"])
def test_with_no_account_in_use_the_menu_keeps_the_users_e_mail(portal_page, api):
  opened, expect = portal_page
  with_answer = []
  page, line = menu_line(opened, api, before=lambda page: page.on("requestfinished", lambda request: with_answer.append(1) if request.url.endswith(PATH) else None))
  for _ in range(100):
    if with_answer:
      break
    page.wait_for_timeout(50)
  assert with_answer
  page.wait_for_timeout(200)
  expect(line).to_have_text("ana@example.com")
  page.evaluate("location.hash = '#/profile/sign-in'")
  expect(page.locator("#profile-via .nk-setting-label")).to_have_text("Signed in with Microsoft")
  expect(page.locator("#profile-via .nk-setting-line")).to_have_text(["auth.example.com"])


def test_a_login_that_names_no_way_asks_for_none(portal_page):
  opened, expect = portal_page
  page, line = menu_line(opened, SECOND, person={key: value for key, value in navigation.ANA.items() if key != "identityProvider"})
  expect(line).to_have_text("ana@example.com")
  page.wait_for_timeout(300)
  assert reads(page) == 0


@pytest.mark.parametrize("width", [390, 1440])
def test_the_menu_opens_before_the_read_and_the_line_keeps_its_place(portal_page, width):
  opened, expect = portal_page
  page, line = menu_line(opened, SECOND, width, before=lambda page: page.stand.delays.update({PATH: 3}))
  expect(line).to_have_text("ana@example.com")
  account = page.locator("#menu-account")
  top, height = account.evaluate("node => [node.offsetTop, node.offsetHeight]")
  expect(line).to_have_text("ana@work.example.com", timeout=8000)
  expect(account).to_have_js_property("offsetTop", top)
  expect(account).to_have_js_property("offsetHeight", height)
  assert reads(page) == 1


def test_a_long_account_is_cut_and_its_markup_is_text(portal_page):
  opened, expect = portal_page
  account = "<b>ana</b>" + "a" * 200 + "@work.example.com"
  page, line = menu_line(opened, ways({**MICROSOFT, "account": account, "inUse": True}))
  expect(line).to_have_text(account)
  expect(line).to_have_js_property("childElementCount", 0)
  expect(line).to_have_css("text-overflow", "ellipsis")
  expect(line).not_to_have_js_property("scrollWidth", line.evaluate("node => node.clientWidth"))
  navigation.menu_width(page, 244)


def test_unlinking_the_way_in_use_gives_the_menu_the_users_e_mail_again(portal_page):
  opened, expect = portal_page
  page, line = menu_line(opened, {**SECOND, f"DELETE {PATH}/microsoft": (200, {"name": "microsoft", "result": "deleted", "sessions": "ended"})})
  expect(line).to_have_text("ana@work.example.com")
  page.evaluate("location.hash = '#/profile/sign-in'")
  page.locator("#profile-sign-ins").get_by_role("button", name="Unlink Microsoft").click()
  page.stand.api.update(ways({**GOOGLE, "inUse": False}, NOT_LINKED))
  page.get_by_role("alertdialog").get_by_role("button", name="Unlink").click()
  expect(line).to_have_text("ana@example.com")
  expect(page.locator("#profile-via-account")).to_have_count(0)


def test_the_profile_opened_again_reads_the_ways_behind_the_list_it_shows(card):
  """A way linked elsewhere shows on coming back, with no skeleton between; a read that fails there leaves the menu its account."""
  page, box, expect = card(ways(GOOGLE, NOT_LINKED))
  expect(row(box, "Google")).to_contain_text("Your only way in")
  navigation.through_the_menu(page, "status")
  expect(page.locator("#profile")).to_be_hidden()
  page.stand.delays[PATH] = 2
  page.stand.api.update(ways({**GOOGLE, "account": "ana@new.example.com"}, MICROSOFT))
  page.evaluate("location.hash = '#/profile/sign-in'")
  expect(row(box, "Google")).to_contain_text("Your only way in")
  expect(box).not_to_have_attribute("data-loading", "")
  expect(box.get_by_role("button", name="Unlink Microsoft")).to_be_visible(timeout=8000)
  expect(page.locator("#menu-email")).to_have_text("ana@new.example.com")
  page.stand.delays[PATH] = 0
  page.stand.api.update({PATH: DOWN})
  navigation.through_the_menu(page, "status")
  expect(page.locator("#profile")).to_be_hidden()
  page.evaluate("location.hash = '#/profile/sign-in'")
  expect(box.get_by_role("alert")).to_have_text("Your ways to sign in could not be read.")
  expect(page.locator("#menu-email")).to_have_text("ana@new.example.com")


def wait_reads(page, count):
  for _ in range(100):
    if reads(page) >= count:
      break
    page.wait_for_timeout(50)
  assert reads(page) == count


@pytest.mark.parametrize("how", ["later", "back in view"])
def test_a_first_read_that_failed_is_tried_once_more_for_the_menu(portal_page, how):
  opened, expect = portal_page
  page = opened(navigation.SIX, width=1440, height=900, api={PATH: DOWN}, person=WORK, clock=True)
  line = page.locator("#menu-email")

  def again():
    if how == "later":
      page.clock.fast_forward(31000)
    else:
      page.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
  wait_reads(page, 1)
  expect(line).to_have_text("ana@example.com")
  page.wait_for_timeout(300)
  page.stand.api.update(SECOND)
  again()
  expect(line).to_have_text("ana@work.example.com")
  assert reads(page) == 2


def test_a_read_that_fails_twice_is_not_tried_for_ever(portal_page):
  opened, expect = portal_page
  page = opened(navigation.SIX, width=1440, height=900, api={PATH: DOWN}, person=WORK, clock=True)
  wait_reads(page, 1)
  page.wait_for_timeout(300)
  page.clock.fast_forward(31000)
  wait_reads(page, 2)
  page.wait_for_timeout(300)
  page.clock.fast_forward(120000)
  page.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
  page.wait_for_timeout(500)
  assert reads(page) == 2
  expect(page.locator("#menu-email")).to_have_text("ana@example.com")


def test_the_next_person_on_the_browser_never_sees_the_former_ones_account(portal_page):
  """The account is kept in the page alone: the next page, its read slow, says its own person's e-mail."""
  opened, expect = portal_page
  person = dict(WORK)
  page, line = menu_line(opened, SECOND, person=person)
  expect(line).to_have_text("ana@work.example.com")
  kept = page.evaluate("JSON.stringify([{...localStorage}, {...sessionStorage}])")
  assert "ana@work.example.com" not in kept
  person.update(sub="u2", name="Bruno Example", email="bruno@example.com")
  page.stand.delays[PATH] = 3
  page.stand.api.update(ways({**MICROSOFT, "account": "bruno@work.example.com", "inUse": True}))
  page.reload()
  expect(page.locator("#menu-name")).to_have_text("Bruno Example")
  expect(line).to_have_text("bruno@example.com")
  expect(line).to_have_text("bruno@work.example.com", timeout=8000)
