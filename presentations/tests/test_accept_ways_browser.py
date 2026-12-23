"""The ways an invitation takes on its accept screen (#3874, spec 0017) in the real portal on a stand-in API and a stand-in
login (the issuer, on the stand's own address): one button per way the preview answers, Continue with Microsoft through
the API's sign-in route, the way back with a session or without one, another account by a sign-out, and what each refusal
leaves the person with. The screen's other states are in test_accept_browser.py, whose stand and link this one uses."""
import json
import os
import pathlib
import re

import pytest
import test_accept_browser as accept

still_page = accept.still_page
baseline = accept.baseline
CARD, NOW, TOKEN = accept.CARD, accept.NOW, accept.TOKEN
PHONE, DESK = (390, 844), (1280, 800)
SIGN_IN = "/v1/authentication/invitations/sign-in"
PREVIEW = "/v1/authentication/invitations/accept/preview"
GOOGLE = {"provider": "google", "name": "Google", "signUp": False}
MICROSOFT = {"provider": "microsoft", "name": "Microsoft", "signUp": True}
OPEN = {**CARD, "ways": [GOOGLE, MICROSOFT]}
ONE = {**CARD, "ways": [GOOGLE], "verifiedEmail": False}
MAIL = {**CARD, "ways": [GOOGLE], "verifiedEmail": True}
VERIFIED = "This invitation needs a verified e-mail, so it is accepted with Google."
ANA = {"sub": "ana-sub", "name": "Ana Lima", "email": "ana@example.com", "identity_provider": "google"}
ALREADY = "You were already signed in here as Ana Lima. To join as somebody else, use another account."
STILL_IN = "You are still signed in: the sign-out did not go through. Try again."
BIA = {"sub": "bia-sub", "name": "Bia Reis", "identity_provider": "microsoft"}
# A browser that holds a push subscription, whose unsubscribe is noted in the tab.
PUSH = """Object.defineProperty(navigator, "serviceWorker", { value: {
  register: () => Promise.resolve(),
  ready: Promise.resolve({ pushManager: { getSubscription: () => Promise.resolve({ unsubscribe: () => { sessionStorage.setItem("unsubscribed", "yes"); return Promise.resolve(true); } }) } }),
} });"""
LEFT = "You left before the end. Nothing changed: choose how to continue."
NO_START = "The sign-in could not start: check the connection and try again."
# The login library's stand-in: every redirect asked for is noted in the tab, and the way back is what the test put there.
OIDC = """const note = (kind, args) => sessionStorage.setItem("asked", JSON.stringify([...JSON.parse(sessionStorage.getItem("asked") || "[]"), [kind, args]]));
const told = (key) => JSON.parse(sessionStorage.getItem(key) || "null");
window.oidc = {
  UserManager: class {
    constructor() { this.events = { addUserLoaded() {}, addAccessTokenExpiring() {} }; }
    getUser() { return Promise.resolve(null); }
    removeUser() { return Promise.resolve(); }
    signinRedirect(args) { note("signin", args); return told("offline") ? Promise.reject(new Error("the login tool's words")) : new Promise(() => {}); }
    signoutRedirect(args) { note("signout", args); return told("offline") ? Promise.reject(new Error("the login tool's words")) : new Promise(() => {}); }
    signinRedirectCallback() {
      const back = told("back");
      return back.error ? Promise.reject(Object.assign(new Error("the login tool's words"), back))
        : Promise.resolve({ access_token: "access", refresh_token: "refresh", id_token: "id", expired: false, ...back });
    }
  },
  WebStorageStateStore: class {},
  InMemoryWebStorage: class {},
};
"""


class Handler(accept.Handler):
  def do_GET(self):
    path = self.path.partition("?")[0]
    if path == "/vendor/oidc-client-ts-3.5.0.min.js":
      self.secure(200, "text/javascript; charset=utf-8", OIDC.encode())
    elif path == "/config.json":
      self.json(200, {"issuer": self.stand.issuer, "clientId": "nereus-portal", "publicUrl": self.stand.url})
    elif path.startswith("/realms/"):
      self.stand.requests.append(("GET", self.path, None, None))
      self.secure(200, "text/html; charset=utf-8", b"<title>the login</title>")
    else:
      super().do_GET()

  def do_DELETE(self):
    self.stand.requests.append(("DELETE", self.path, None, self.headers.get("Authorization")))
    self.json(200, {})

  def do_POST(self):
    if self.path != SIGN_IN:
      super().do_POST()
      return
    body = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)))
    self.stand.requests.append(("POST", self.path, body, self.headers.get("Authorization")))
    self.json(*self.stand.sign_in)


class Stand(accept.Stand):
  """The stand with the sign-in route's answer; its issuer is on its own address, so a browser can go there."""

  def __init__(self, preview=(200, OPEN), signed=None, accepted=None):
    super().__init__(preview, signed or (200, {**OPEN, "proposedName": "bia-reis"}), accepted)
    self.server.RequestHandlerClass = type("WaysHandler", (Handler,), {"stand": self, "files": accept.portal.files()})
    self.issuer = f"{self.url}/realms/nereus"
    self.location = f"{self.issuer}/protocol/openid-connect/auth?client_id=nereus-signup&request_uri=urn%3Aone"
    self.sign_in = (200, {"location": self.location})

  def logged(self):
    """What an access log of the portal, of the API and of the login would hold: every address asked."""
    return [at for _, at, _, _ in self.requests]


def asked(page):
  page.wait_for_function("() => sessionStorage.getItem('asked')")
  return json.loads(page.evaluate("sessionStorage.getItem('asked')"))


def nothing_asked(page):
  """No sign-in started: read once the card has drawn its last state, so nothing is on its way."""
  started = page.evaluate("sessionStorage.getItem('asked')")
  assert started is None, started


def button(page, name):
  return page.get_by_role("button", name=name, exact=True)


def link(opened, stand, size=PHONE, scheme="light"):
  return opened(stand, size, scheme, NOW, f"invitations/accept#{TOKEN}")


def kept(page, key="nereus.invitation"):
  page.evaluate("([key, token]) => sessionStorage.setItem(key, JSON.stringify({ token, at: Date.now() }))", [key, TOKEN])


def back(opened, stand, size=PHONE, scheme="light", pressed="", **answer):
  """The page back on /callback, the token and the way pressed kept in the tab as the sign-in left them."""
  page = opened(stand, size, scheme, NOW, "invitations/accept")
  kept(page)
  if pressed:
    page.evaluate("way => sessionStorage.setItem('nereus.invitation.way', way)", pressed)
  page.evaluate("back => sessionStorage.setItem('back', back)", json.dumps({"state": {"invitation": True}, "profile": BIA, **answer}))
  page.goto(stand.url + "/callback?code=x&state=y")
  return page


def from_the_login(opened, stand, query, size=PHONE, scheme="light"):
  """The page the login's sign-up client goes back to: the accept screen's own address, with a query."""
  page = opened(stand, size, scheme, NOW, "invitations/accept")
  kept(page)
  page.goto(f"{stand.url}/invitations/accept?{query}")
  return page


def shown_ways(page):
  return page.locator("#accept-ways button:visible").all_text_contents()


def test_a_bearer_link_shows_one_button_per_way_in_the_previews_order(still_page):
  opened, expect = still_page
  page = link(opened, Stand())
  expect(button(page, "Continue with Google")).to_be_visible()
  expect(page.locator("#accept-ways button")).to_have_text(["Continue with Google", "Continue with Microsoft"])
  expect(page.locator("#accept-signin")).to_be_hidden()
  expect(page.locator("#accept-only")).to_be_hidden()
  page.locator('[data-language="pt-BR"]').first.dispatch_event("click")
  expect(page.locator("#accept-ways button")).to_have_text(["Continuar com o Google", "Continuar com a Microsoft"])


@pytest.mark.parametrize("card, says", [
  (MAIL, VERIFIED),
  (ONE, "This invitation is accepted with Google."),
  ({**CARD, "ways": [GOOGLE]}, "This invitation is accepted with Google."),
], ids=["a verified e-mail", "an open link", "an older API"])
def test_a_link_with_one_way_shows_it_and_says_why(still_page, card, says):
  opened, expect = still_page
  page = link(opened, Stand(preview=(200, card)))
  expect(page.locator("#accept-ways button")).to_have_text(["Continue with Google"])
  expect(page.locator("#accept-only")).to_have_text(says)


def test_an_api_that_answers_no_ways_leaves_the_screen_as_it_was(still_page):
  opened, expect = still_page
  page = link(opened, Stand(preview=(200, CARD)))
  expect(button(page, "Sign in to accept")).to_be_visible()
  expect(page.locator("#accept-ways")).to_be_hidden()
  expect(page.locator("#accept-only")).to_be_hidden()
  button(page, "Sign in to accept").click()
  assert asked(page) == [["signin", {"ui_locales": "en", "state": {"invitation": True}, "extraQueryParams": {"kc_idp_hint": "google"}}]]


def test_continue_with_google_is_the_portals_own_sign_in_while_the_login_signs_nobody_up_with_it(still_page):
  opened, _ = still_page
  stand = Stand()
  page = link(opened, stand)
  button(page, "Continue with Google").click()
  assert asked(page) == [["signin", {"ui_locales": "en", "state": {"invitation": True}, "extraQueryParams": {"kc_idp_hint": "google"}}]]
  assert stand.posted(SIGN_IN) == []


@pytest.mark.parametrize("way", [{**GOOGLE, "signUp": True}, MICROSOFT], ids=["google", "microsoft"])
def test_a_way_that_signs_up_keeps_the_token_in_the_tab_and_goes_to_the_location_answered(still_page, way):
  """#3894: Google too, once the login opens a door to an account in no list."""
  opened, _ = still_page
  stand = Stand((200, {**OPEN, "ways": [{**GOOGLE, "signUp": True}, MICROSOFT]}))
  page = link(opened, stand)
  with page.expect_navigation(url=stand.location):
    button(page, f"Continue with {way['name']}").click()
  assert stand.posted(SIGN_IN) == [({"token": TOKEN, "provider": way["provider"]}, None)]
  page.wait_for_function("token => JSON.parse(sessionStorage.getItem('nereus.invitation') || '{}').token === token", arg=TOKEN)
  assert not [at for at in stand.logged() if TOKEN in at]


def test_the_page_browser_back_shows_again_can_be_used(still_page):
  """The browser may keep the page as it was left, its buttons waiting for an answer that already came."""
  opened, expect = still_page
  stand = Stand()
  page = link(opened, stand)
  with page.expect_navigation(url=stand.location):
    button(page, "Continue with Microsoft").click()
  page.go_back()
  expect(button(page, "Continue with Microsoft")).to_be_enabled()
  expect(button(page, "Continue with Google")).to_be_enabled()


def test_the_buttons_wait_while_the_sign_in_starts_and_the_kept_page_frees_them(still_page):
  opened, expect = still_page
  page = link(opened, Stand())
  expect(button(page, "Continue with Google")).to_be_enabled()
  button(page, "Continue with Google").click()
  expect(button(page, "Continue with Google")).to_be_disabled()
  expect(button(page, "Continue with Microsoft")).to_be_disabled()
  page.evaluate("window.dispatchEvent(new PageTransitionEvent('pageshow', { persisted: true }))")
  expect(button(page, "Continue with Google")).to_be_enabled()
  expect(button(page, "Continue with Google")).to_be_focused()


@pytest.mark.parametrize("location", ["https://evil.example.com/realms/nereus/auth?client_id=a", "javascript:alert(1)", "{url}/elsewhere", None])
def test_a_location_off_the_issuer_is_never_followed(still_page, location):
  opened, expect = still_page
  stand = Stand()
  stand.sign_in = (200, {"location": location and location.replace("{url}", stand.url)})
  page = link(opened, stand)
  button(page, "Continue with Microsoft").click()
  expect(page.get_by_role("alert")).to_have_text(NO_START)
  expect(page).to_have_url(f"{stand.url}/invitations/accept#{TOKEN}")
  expect(button(page, "Continue with Microsoft")).to_be_focused()


WORDS = "the API's and the login tool's words"


def refusal(code, name):
  return code, {"error": {"code": name, "message": WORDS}}


@pytest.mark.parametrize("answer, says", [
  (refusal(503, "Unavailable"), NO_START),
  (refusal(429, "RateLimited"), "Too many sign-ins started from here. Wait a minute and try again."),
])
def test_a_sign_in_that_cannot_start_says_so_and_can_be_tried_again(still_page, answer, says):
  opened, expect = still_page
  stand = Stand()
  stand.sign_in = answer
  page = link(opened, stand)
  button(page, "Continue with Microsoft").focus()
  page.keyboard.press("Enter")
  expect(page.get_by_role("alert")).to_have_text(says)
  # The keyboard is where it was, on the button that tries again.
  expect(button(page, "Continue with Microsoft")).to_be_focused()
  expect(page.locator("#accept-ways button")).to_have_text(["Continue with Google", "Continue with Microsoft"])
  expect(page.locator("#accept")).not_to_contain_text(WORDS)
  stand.sign_in = (200, {"location": stand.location})
  with page.expect_navigation(url=stand.location):
    page.keyboard.press("Enter")


@pytest.mark.parametrize("answer, says", [
  (refusal(409, "Refused"), VERIFIED),
  (refusal(404, "NotOffered"), "Microsoft cannot be used here right now. Choose another way, or try again later."),
])
def test_a_way_the_invitation_no_longer_takes_goes_away_and_the_others_stay(still_page, answer, says):
  opened, expect = still_page
  stand = Stand()
  stand.sign_in = answer
  page = link(opened, stand)
  expect(button(page, "Continue with Microsoft")).to_be_enabled()
  stand.preview = (200, MAIL)
  button(page, "Continue with Microsoft").click()
  expect(page.get_by_role("alert")).to_have_text(says)
  expect(page.locator("#accept-ways button")).to_have_text(["Continue with Google"])
  expect(page.locator("#accept-only")).to_be_hidden()
  # The button that had the keyboard is gone: the heading takes it, right before what is left.
  expect(page.locator("#accept-title")).to_be_focused()
  expect(button(page, "Continue with Google")).to_be_enabled()


def test_a_way_whose_door_closed_meanwhile_opens_as_the_invitation_now_says(still_page):
  """#3894: the same button, whose way no longer signs up: pressed again, it is the portal's own sign-in."""
  opened, expect = still_page
  stand = Stand((200, {**OPEN, "ways": [{**GOOGLE, "signUp": True}, MICROSOFT]}))
  stand.sign_in = refusal(404, "NotOffered")
  page = link(opened, stand)
  expect(button(page, "Continue with Google")).to_be_enabled()
  stand.preview = (200, OPEN)
  button(page, "Continue with Google").click()
  expect(page.get_by_role("alert")).to_be_visible()
  button(page, "Continue with Google").click()
  assert asked(page)[0][0] == "signin" and len(stand.posted(SIGN_IN)) == 1


@pytest.mark.parametrize("why", sorted(accept.GONE_ANSWERS))
def test_a_link_gone_meanwhile_gets_the_screens_one_line(still_page, why):
  opened, expect = still_page
  stand = Stand()
  stand.sign_in = accept.GONE_ANSWERS[why]
  page = link(opened, stand)
  expect(button(page, "Continue with Microsoft")).to_be_enabled()
  stand.preview = accept.GONE_ANSWERS[why]
  button(page, "Continue with Microsoft").click()
  expect(page.get_by_role("alert")).to_have_text(accept.GONE)
  expect(page.locator("#accept-title")).to_have_text("This link cannot be used")
  expect(page.locator("#accept-title")).to_be_focused()
  expect(page.locator("#accept-ways")).to_be_hidden()
  expect(page).to_have_url(f"{stand.url}/invitations/accept")


def test_back_from_the_sign_up_the_screen_signs_in_silently_with_no_token_in_any_address(still_page):
  opened, expect = still_page
  stand = Stand()
  page = from_the_login(opened, stand, "code=secret&iss=x&session_state=y&state=z")
  assert asked(page) == [["signin", {"ui_locales": "en", "prompt": "none", "redirectMethod": "replace", "state": {"invitation": True, "back": True}}]]
  expect(page).to_have_url(f"{stand.url}/invitations/accept")
  page.wait_for_function("token => JSON.parse(sessionStorage.getItem('nereus.invitation') || '{}').token === token", arg=TOKEN)
  assert not [at for at in stand.logged() if TOKEN in at]


def test_back_with_an_error_says_the_person_left_and_shows_both_ways(still_page):
  opened, expect = still_page
  stand = Stand()
  page = from_the_login(opened, stand, "error=access_denied&error_description=the+login+tool%27s+words")
  expect(page.locator("#accept-refused")).to_have_text(LEFT)
  expect(page.locator("#accept-refused")).to_have_attribute("role", "status")
  expect(page.locator("#accept-refused")).to_have_attribute("data-tone", "neutral")
  expect(page.locator("#accept-ways button")).to_have_text(["Continue with Google", "Continue with Microsoft"])
  expect(page).to_have_url(f"{stand.url}/invitations/accept#{TOKEN}")
  expect(page.locator("body")).not_to_contain_text("the login tool's words")


@pytest.mark.parametrize("state, says", [({"invitation": True}, LEFT), ({"invitation": True, "back": True}, "That did not go through: try again.")])
def test_a_sign_in_that_brings_nobody_back_keeps_the_invitation(still_page, state, says):
  """The login answers with an error, to the portal's own sign-in or to the silent one after a sign-up: the invitation
  shows again, never the login's words and never a second silent sign-in."""
  opened, expect = still_page
  stand = Stand()
  page = back(opened, stand, error="login_required" if "back" in state else "access_denied", state=state)
  expect(page.locator("#accept-refused")).to_have_text(says)
  expect(button(page, "Continue with Microsoft")).to_be_enabled()
  expect(page.locator("body")).not_to_contain_text("the login tool's words")
  expect(page).to_have_url(f"{stand.url}/invitations/accept#{TOKEN}")
  nothing_asked(page)


def test_a_link_with_a_query_of_somebody_elses_starts_no_sign_in(still_page):
  """An address made to look like the way back carries its own link: the invitation shows, and nothing starts."""
  opened, expect = still_page
  stand = Stand()
  page = opened(stand, PHONE, "light", NOW, f"invitations/accept?code=x#{TOKEN}")
  expect(button(page, "Continue with Microsoft")).to_be_enabled()
  expect(page).to_have_url(f"{stand.url}/invitations/accept#{TOKEN}")
  nothing_asked(page)


def test_back_signed_in_the_card_says_who_joins_and_how_they_signed_in(still_page):
  opened, expect = still_page
  page = back(opened, Stand())
  expect(page.locator("#accept-who-name")).to_have_text("You join as Bia Reis")
  expect(page.locator("#accept-who-way")).to_have_text("Signed in with Microsoft")
  expect(page.locator("#accept-who-mail")).to_be_hidden()
  expect(page.locator("#accept-name")).to_have_value("bia-reis")
  expect(button(page, "Accept")).to_be_enabled()
  expect(button(page, "Use another account")).to_be_enabled()
  expect(page.locator("#accept-ways")).to_be_hidden()
  accepts, others = button(page, "Accept").bounding_box(), button(page, "Use another account").bounding_box()
  assert others["y"] - (accepts["y"] + accepts["height"]) >= 8, (accepts, others)


def test_an_account_with_no_name_is_shown_by_its_way_and_never_by_the_logins_own_name(still_page):
  opened, expect = still_page
  page = back(opened, Stand(), profile={"preferred_username": "ms-Ab_c", "identity_provider": "microsoft"})
  expect(page.locator("#accept-who-name")).to_have_text("Signed in with Microsoft")
  expect(page.locator("#accept-who-way")).to_be_hidden()
  expect(page.locator("#accept")).not_to_contain_text("ms-Ab_c")


def test_a_browser_signed_in_as_somebody_else_shows_them_and_another_account_signs_them_out(still_page):
  """The login skips the provider's question while a session lives, so the person back is that session's. The card names
  them, and another account ends that session first: the login refuses a second person over a living one."""
  opened, expect = still_page
  somebody = {"name": "Ana Lima", "email": "ana@example.com", "identity_provider": "google"}
  stand = Stand(signed=(200, {**OPEN, "user": "ana"}))
  page = back(opened, stand, profile=somebody)
  expect(page.locator("#accept-who-name")).to_have_text("You join as ana")
  expect(page.locator("#accept-who-mail")).to_have_text("ana@example.com")
  expect(page.locator("#accept-who-way")).to_have_text("Signed in with Google")
  button(page, "Use another account").click()
  assert asked(page) == [["signout", {"id_token_hint": "id"}]]
  assert TOKEN not in json.dumps(asked(page))
  # Signed out, the login comes back on /signed-out: the invitation again, with every way.
  page.goto(stand.url + "/signed-out")
  expect(page.locator("#accept-ways button")).to_have_text(["Continue with Google", "Continue with Microsoft"])
  expect(page.locator("#accept-who")).to_be_hidden()
  expect(page).to_have_url(f"{stand.url}/invitations/accept#{TOKEN}")
  # The sign-out is said, once and as no error, and the name stays nowhere in the tab.
  expect(page.locator("#accept").get_by_role("status").filter(has_text="You signed out of ana.")).to_be_visible()
  page.wait_for_function("() => !Object.values(sessionStorage).includes('ana')")
  # Google keeps its own session, so it is told to ask which account, also after a reload.
  page.reload()
  expect(button(page, "Continue with Google")).to_be_enabled()
  expect(page.locator("#accept")).not_to_contain_text("You signed out")
  button(page, "Continue with Google").click()
  page.wait_for_function("() => JSON.parse(sessionStorage.getItem('asked')).length === 2")
  assert asked(page)[1][1]["prompt"] == "select_account"
  assert not [at for at in stand.logged() if TOKEN in at]


def test_another_account_turns_off_the_first_ones_notifications_as_sign_out_does(still_page):
  opened, expect = still_page
  stand = Stand()
  page = back(opened, stand)
  # The first load has taken the token out of the tab: the one kept below is the second load's.
  expect(button(page, "Use another account")).to_be_enabled()
  page.add_init_script(PUSH)
  page.evaluate("localStorage.setItem('nereus-push-subscription', JSON.stringify({ name: 'phone-one', sub: 'bia-sub' }))")
  kept(page)
  page.goto(stand.url + "/callback?code=x&state=y")
  button(page, "Use another account").click()
  assert asked(page) == [["signout", {"id_token_hint": "id"}]]
  page.wait_for_function("() => sessionStorage.getItem('unsubscribed') === 'yes' && localStorage.getItem('nereus-push-subscription') === null")
  assert [(at, bearer) for method, at, _, bearer in stand.requests if method == "DELETE"] == [("/v1/notifications/subscriptions/phone-one", "Bearer access")]


@pytest.mark.parametrize("error, asks", [("access_denied", "select_account"), ("", None)], ids=["left halfway", "came back"])
def test_the_account_is_asked_for_until_a_sign_in_comes_back(still_page, error, asks):
  opened, expect = still_page
  stand = Stand()
  page = opened(stand, PHONE, "light", NOW, "invitations/accept")
  kept(page, "nereus.invitation.other")
  page.goto(stand.url + "/signed-out")
  expect(button(page, "Continue with Google")).to_be_enabled()
  kept(page)
  answer = {"state": {"invitation": True}, "profile": ANA, **({"error": error} if error else {})}
  page.evaluate("back => sessionStorage.setItem('back', back)", json.dumps(answer))
  page.goto(stand.url + "/callback?code=x&state=y")
  expect(button(page, "Continue with Google" if error else "Accept")).to_be_enabled()
  if not error:
    page.reload()
  button(page, "Continue with Google").click()
  assert asked(page)[0][1].get("prompt") == asks


def test_the_way_pressed_is_remembered_for_the_way_back(still_page):
  opened, _ = still_page
  stand = Stand()
  page = link(opened, stand)
  with page.expect_navigation(url=stand.location):
    button(page, "Continue with Microsoft").click()
  page.wait_for_function("() => sessionStorage.getItem('nereus.invitation.way') === 'microsoft'")


def test_coming_back_another_way_than_the_one_pressed_says_who_was_already_signed_in(still_page):
  opened, expect = still_page
  page = back(opened, Stand(signed=(200, {**OPEN, "proposedName": "ana-lima"})), pressed="microsoft", profile=ANA)
  notice = page.locator("#accept-refused")
  expect(notice).to_have_text(ALREADY)
  expect(notice).to_have_attribute("role", "status")
  expect(notice).to_have_attribute("data-tone", "neutral")
  expect(page.locator("#accept-who-name")).to_have_text("You join as Ana Lima")
  baseline.assert_no_overflow(page)
  folder = os.environ.get("NEREUS_SHOTS")
  for language, words in (("en", ALREADY), ("pt-BR", "Você já estava conectado aqui como Ana Lima. Para entrar como outra pessoa, use outra conta.")):
    page.locator(f'[data-language="{language}"]').first.dispatch_event("click")
    expect(notice).to_have_text(words)
    if folder:
      page.screenshot(path=str(pathlib.Path(folder) / f"already-phone-light{'-pt' if language == 'pt-BR' else ''}.png"))


def test_a_refusal_after_that_line_is_a_refusal(still_page):
  opened, expect = still_page
  taken = (409, {"error": {"code": "NameTaken", "message": WORDS}})
  page = back(opened, Stand(accepted=taken), pressed="microsoft", profile=ANA)
  expect(page.locator("#accept-refused")).to_have_text(ALREADY)
  button(page, "Accept").click()
  expect(page.get_by_role("alert")).to_have_text("That User name is taken: choose another name.")
  expect(page.locator("#accept-refused")).to_have_attribute("data-tone", "error")


def test_coming_back_the_way_pressed_says_nothing_more(still_page):
  opened, expect = still_page
  page = back(opened, Stand(), pressed="microsoft")
  expect(page.locator("#accept-who-way")).to_have_text("Signed in with Microsoft")
  expect(page.locator("#accept-refused")).to_be_hidden()


def test_a_plain_sign_out_stays_a_sign_out(still_page):
  opened, expect = still_page
  stand = Stand()
  page = opened(stand, PHONE, "light", NOW, "invitations/accept")
  kept(page)
  page.goto(stand.url + "/signed-out")
  expect(page.locator("#signed-out")).to_be_visible()
  expect(page.locator("#accept")).to_be_hidden()


@pytest.mark.parametrize("name", ["Continue with Google", "Use another account"])
def test_a_login_that_does_not_answer_keeps_the_screen_and_its_own_words(still_page, name):
  opened, expect = still_page
  stand = Stand()
  page = link(opened, stand) if name.startswith("Continue") else back(opened, stand)
  expect(button(page, name)).to_be_enabled()
  page.evaluate("sessionStorage.setItem('offline', 'true')")
  button(page, name).click()
  expect(page.get_by_role("alert")).to_have_text(NO_START if name.startswith("Continue") else STILL_IN)
  expect(button(page, name)).to_be_focused()
  # A sign-out that failed leaves nothing for a later one to open.
  page.wait_for_function("() => sessionStorage.getItem('nereus.invitation.other') === null")
  expect(page.locator("body")).not_to_contain_text("the login tool's words")


def test_a_refused_acceptance_moves_the_keyboard_to_what_the_screen_says(still_page):
  opened, expect = still_page
  page = back(opened, Stand(accepted=accept.WRONG))
  button(page, "Accept").focus()
  page.keyboard.press("Enter")
  expect(page.get_by_role("alert")).to_have_text(accept.WRONG[1]["error"]["message"])
  expect(page.locator("#accept-title")).to_be_focused()


def test_the_keyboard_reaches_each_way_and_each_shows_its_focus(still_page):
  opened, expect = still_page
  page = link(opened, Stand(), DESK)
  expect(button(page, "Continue with Google")).to_be_enabled()
  stops = baseline.tabbed(page)
  baseline.assert_focus_shows(stops)
  assert ["google" in stops[-2]["key"], "microsoft" in stops[-1]["key"]] == [True, True], stops[-2:]


STATES = {
  "ways": lambda opened, size, scheme: link(opened, Stand(), size, scheme),
  "email": lambda opened, size, scheme: link(opened, Stand(preview=(200, MAIL)), size, scheme),
  "joining": lambda opened, size, scheme: back(opened, Stand(), size, scheme),
  "left": lambda opened, size, scheme: from_the_login(opened, Stand(), "error=access_denied", size, scheme),
}
READY = {"joining": "#accept-name"}
BUTTONS_FIT = """() => {
  const shown = [...document.querySelectorAll("#accept button")].filter((node) => node.checkVisibility());
  return shown.length > 0 && shown.every((node) => node.scrollWidth <= node.clientWidth && node.getBoundingClientRect().height >= 40);
}"""


@pytest.mark.parametrize("language", ["en", "pt-BR"])
@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("size", [(320, 568), PHONE, (768, 1024), DESK])
@pytest.mark.parametrize("state", STATES)
def test_every_state_fits_the_window_in_both_schemes_and_languages(still_page, state, size, scheme, language):
  opened, expect = still_page
  page = STATES[state](opened, size, scheme)
  expect(page.locator(READY.get(state, "#accept-ways button >> nth=0"))).to_be_visible()
  if language == "pt-BR":
    page.locator('[data-language="pt-BR"]').first.dispatch_event("click")
    expect(page.locator("#accept-title")).to_have_text("Você foi convidado")
  baseline.assert_no_overflow(page)
  # No button cuts its words, and each is at least a finger tall.
  page.wait_for_function(BUTTONS_FIT)
  folder = os.environ.get("NEREUS_SHOTS")
  if folder and size in (PHONE, DESK) and (language == "en" or scheme == "light"):
    pathlib.Path(folder).mkdir(parents=True, exist_ok=True)
    page.evaluate("document.activeElement.blur()")
    name = f"{state}-{'phone' if size == PHONE else 'desktop'}-{scheme}{'-pt' if language == 'pt-BR' else ''}"
    page.screenshot(path=str(pathlib.Path(folder) / f"{re.sub('[^a-z-]', '', name)}.png"))
