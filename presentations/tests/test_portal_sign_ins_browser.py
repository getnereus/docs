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

  def run(api, width=1280, height=900, locale="en-US", back=None, joined=False):
    def before(page):
      # The way back from the login: the same page at /callback, with the state the sign-in kept.
      page.route(re.compile(r"/callback"), lambda route: route.fulfill(response=route.fetch(url=route.request.url.split("/callback")[0] + "/")))
    page = opened([APPROVALS], width=width, height=height, locale=locale, api=api, before=before)
    if back:
      state = {"route": "#/profile/sign-in", "signIn": {"provider": "microsoft", "name": "Microsoft", "answer": LINK["answer"], **({"joined": True} if joined else {})}}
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
  asked = json.loads(page.wait_for_function("sessionStorage.getItem('asked')").json_value())
  assert asked["ui_locales"] == "en" and asked["extraQueryParams"] == LINK["parameters"] and asked["state"]["route"] == "#/profile/sign-in"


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
  expect(page.locator(".nk-snack")).to_contain_text("Microsoft unlinked")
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
  box.get_by_role("button", name="Unlink Google").click()
  page.stand.api.update(ways(GOOGLE, NOT_LINKED))
  page.get_by_role("alertdialog").get_by_role("button", name="Unlink").click()
  expect(box.locator(".nk-notice")).to_have_text("Google is now your only way in, so it stays linked.")
  expect(row(box, "Google").locator("button")).to_have_count(0)


def test_an_unlink_that_failed_says_nothing_changed(card):
  page, box, expect = card({**ways(GOOGLE, MICROSOFT), f"DELETE {PATH}/google": (503, {"error": {"code": "Unavailable", "message": "..."}})})
  box.get_by_role("button", name="Unlink Google").click()
  page.get_by_role("alertdialog").get_by_role("button", name="Unlink").click()
  expect(box.get_by_role("alert")).to_have_text("Google was not unlinked. Nothing changed: try again.")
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
