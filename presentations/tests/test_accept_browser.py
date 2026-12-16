"""The invitation's accept screen (#2890, spec 0017 "The PWA, phone and desktop") in the real portal (index.html, app.js,
accept.js, kit.css, app.css) on a stand-in API: the card read before any sign-in, at 390 x 844 and at 1280 x 800, fits
the window and is centred on the desktop; "Sign in to accept" keeps the token in the tab and asks Keycloak for Google;
back on /callback the account that signed in shows, the User name proposed is editable and Accept sends it; then "Open
the team" opens it with its Project as the active context. The creator of the invitation is told to send the link; an
expired, used or revoked link gets one line (the mockup of #3372). The token never goes in a URL. At 1280 x 800 (#2894) the keyboard's path and a screenshot baseline, light. Skips when there is no
browser."""
import http.server
import json
import pathlib
import threading

import pytest

HERE = pathlib.Path(__file__).resolve().parent


def load(name, path):
  import importlib.machinery
  import importlib.util
  loader = importlib.machinery.SourceFileLoader(name, str(path))
  module = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
  loader.exec_module(module)
  return module


baseline = load("approvals_baseline", HERE / "test_approvals_baseline_browser.py")
navigation = baseline.navigation
portal = navigation.portal
still_page = baseline.still_page
NOW = "2026-12-12T12:00:00Z"
DESK = (1280, 800)
TOKEN = "k7Qp3abcdefghijklmnopqrstuvwxyzABCDEFGH_-12"
CARD = {
  "team": "payments", "position": "backend", "invitedBy": "Rita Root",
  "owners": [{"kind": "Organization", "name": "example"}, {"kind": "Project", "name": "payments"}],
}
ACCEPTED = {
  "result": "accepted", "user": "dora", "team": {"id": "tea-x", "name": "payments"},
  "path": [{"kind": "Organization", "id": "org-x", "name": "example"}, {"kind": "Project", "id": "prj-x", "name": "payments"}],
}
GONE = "It expired, was used or was revoked. Ask whoever invited you for a new one."
CREATOR = (409, {"error": {"code": "Refused", "message": "you created this invitation: send the link to the person it is for"}})
EXPIRED = {"error": {"code": "Expired", "message": "this invitation expired at 2026-12-01T00:00:00Z. Ask whoever invited you for a new invitation. Nothing was changed."}}
# oidc-client-ts's stand-in: no user on a new load; a sign-in records what it was asked; /callback answers a user whose
# state is the one the sign-in kept, and its profile the account's name and e-mail.
OIDC = """window.oidc = {
  UserManager: class {
    constructor() { this.events = { addUserLoaded() {}, addAccessTokenExpiring() {} }; }
    getUser() { return Promise.resolve(null); }
    signinRedirect(args) { window.__signin = args; return new Promise(() => {}); }
    signinRedirectCallback() {
      return Promise.resolve({ access_token: "access", refresh_token: "refresh", id_token: "id", expired: false, state: { invitation: true }, profile: { name: "Dora Lima", email: "dora@example.com" } });
    }
  },
  WebStorageStateStore: class {},
  InMemoryWebStorage: class {},
};
"""


class Handler(http.server.BaseHTTPRequestHandler):
  """The stand's answers: the portal's files, oidc-client-ts's stand-in, the preview and the acceptance."""

  stand = None
  files = {}

  def log_message(self, *args):
    pass

  def secure(self, code, kind, data):
    self.send_response(code)
    self.send_header("Content-Type", kind)
    self.send_header("Content-Length", str(len(data)))
    for key, value in portal.headers("https://auth.example.com").items():
      self.send_header(key, value)
    self.end_headers()
    self.wfile.write(data)

  def json(self, code, body):
    self.secure(code, "application/json", json.dumps(body).encode())

  def do_GET(self):
    self.stand.requests.append(("GET", self.path, None, None))
    path = self.path.partition("?")[0]
    if path == "/vendor/oidc-client-ts-3.5.0.min.js":
      self.secure(200, "text/javascript; charset=utf-8", OIDC.encode())
    elif path == "/config.json":
      self.json(200, {"issuer": "https://auth.example.com/realms/nereus", "clientId": "nereus-portal", "publicUrl": "https://portal.example.com"})
    elif path in self.files and path != "/sw.js":
      self.secure(200, portal.content_type(self.files[path]), self.files[path].read_bytes())
    else:
      self.json(404, {})

  def do_POST(self):
    body = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"null")
    bearer = self.headers.get("Authorization")
    self.stand.requests.append(("POST", self.path, body, bearer))
    if self.path == "/v1/authentication/invitations/accept/preview":
      self.json(*(self.stand.signed if bearer else self.stand.preview))
    elif self.path == "/v1/authentication/invitations/accept":
      self.json(*(self.stand.accepted or (200, {**ACCEPTED, "user": body.get("name") or "dora"})))
    else:
      self.json(404, {})


class Stand:
  """The portal's files, the preview and the acceptance, each answer fixed; every request's path and body kept."""

  def __init__(self, preview=(200, CARD), signed=(200, {**CARD, "proposedName": "dora-lima"}), accepted=None):
    self.requests, self.preview, self.signed, self.accepted = [], preview, signed, accepted
    handler = type("StandHandler", (Handler,), {"stand": self, "files": portal.files()})
    self.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    self.url = f"http://127.0.0.1:{self.server.server_port}"
    threading.Thread(target=self.server.serve_forever, daemon=True).start()

  def close(self):
    self.server.shutdown()

  def posted(self, path):
    return [(body, bearer) for method, at, body, bearer in self.requests if method == "POST" and at == path]


def rows(page):
  return page.locator("#accept-facts").evaluate("dl => [...dl.querySelectorAll('dt')].map(dt => [dt.textContent, dt.nextElementSibling.textContent])")


def visible(page):
  """The screen's parts that show, by id: what each state of the mockup draws."""
  parts = ["accept-say", "accept-card", "accept-facts", "accept-refused", "accept-who", "accept-form", "accept-name-field", "accept-signin", "accept-open", "accept-other"]
  return [part for part in parts if page.locator(f"#{part}").is_visible()]


@pytest.mark.parametrize("size", [(390, 844), (1280, 800)])
def test_the_card_shows_before_any_sign_in_and_fits_the_window(still_page, size):
  opened, expect = still_page
  stand = Stand()
  page = opened(stand, size, "light", NOW, f"invitations/accept#{TOKEN}")
  expect(page.locator("#accept-signin")).to_be_visible()
  expect(page.locator("#accept-signin")).to_have_text("Sign in to accept")
  expect(page.locator("#accept-title")).to_have_text("You are invited")
  expect(page.locator("#accept-team")).to_have_text("payments")
  expect(page.locator("#accept-path")).to_have_text("Team in example / payments")
  assert rows(page) == [["Position", "backend"], ["Invited by", "Rita Root"]]
  expect(page.locator("#accept-card")).not_to_have_attribute("data-loading", "")
  assert visible(page) == ["accept-card", "accept-facts", "accept-signin"]
  assert page.locator("#app-bar").is_hidden() and page.locator("#tabs").is_hidden()
  baseline.assert_no_overflow(page)
  card = page.locator("main.card").bounding_box()
  assert abs(card["x"] + card["width"] / 2 - size[0] / 2) <= 1
  assert stand.posted("/v1/authentication/invitations/accept/preview") == [({"token": TOKEN}, None)]
  assert all(TOKEN not in at for _, at, _, _ in stand.requests)


def test_on_a_desktop_the_card_is_centred_and_the_keyboard_reaches_the_sign_in_after_the_corner(still_page):
  """#2894: from a 1280 px window the same card, centred both ways; Tab goes through the corner's language and theme, then
  Sign in to accept, each focus visible."""
  opened, expect = still_page
  page = opened(Stand(), DESK, "light", NOW, f"invitations/accept#{TOKEN}")
  expect(page.locator("#accept-signin")).to_be_visible()
  card = page.locator("main.card").bounding_box()
  assert card["width"] <= 400
  assert abs(card["x"] + card["width"] / 2 - DESK[0] / 2) <= 1 and abs(card["y"] + card["height"] / 2 - DESK[1] / 2) <= 1
  stops = baseline.tabbed(page)
  baseline.assert_focus_shows(stops)
  assert stops[-1]["key"] == "accept-signin"
  assert all(stop["y"] < card["y"] for stop in stops[:-1])
  baseline.assert_no_overflow(page)
  page.evaluate("document.activeElement.blur()")
  baseline.matches(page, baseline.split_name("accept-card", DESK, "light"))


# A 412 px phone with the browser's bars: the card with the name's field is taller than the window.
PHONE = (412, 640)


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_on_a_phone_the_corner_switch_sits_above_the_card_and_never_over_it(still_page, scheme):
  """#3315: at 412 px, back from the sign-in (the tallest card, with the name's field), PT | EN and the theme sit above the
  card, outside it, at the top and scrolled to the bottom, in both themes; the field reads "Your username"."""
  opened, expect = still_page
  stand = Stand()
  page = opened(stand, PHONE, scheme, NOW, "invitations/accept")
  page.evaluate(f"sessionStorage.setItem('nereus.invitation', JSON.stringify({{token: '{TOKEN}', at: Date.now()}}))")
  page.goto(stand.url + "/callback?code=x&state=y")
  expect(page.locator("#accept-name")).to_have_value("dora-lima")
  expect(page.locator("#accept-name-label")).to_have_text("Your username")
  baseline.assert_no_overflow(page)
  for where in ("0", "document.documentElement.scrollHeight"):
    page.evaluate(f"window.scrollTo(0, {where})")
    corner = page.locator("nav.lang").bounding_box()
    card = page.locator("main.card").bounding_box()
    assert corner["y"] + corner["height"] <= card["y"], (where, corner, card)
  page.evaluate("window.scrollTo(0, 0)")
  page.evaluate("document.activeElement.blur()")
  baseline.matches(page, baseline.split_name("accept-name", PHONE, scheme))


def test_sign_in_keeps_the_token_in_the_tab_and_asks_for_google(still_page):
  opened, expect = still_page
  page = opened(Stand(), (390, 844), "light", NOW, f"invitations/accept#{TOKEN}")
  page.locator("#accept-signin").click()
  page.wait_for_function("window.__signin !== undefined")
  asked = page.evaluate("window.__signin")
  assert asked["state"] == {"invitation": True} and asked["extraQueryParams"] == {"kc_idp_hint": "google"}
  assert TOKEN not in json.dumps(asked)
  assert json.loads(page.evaluate("sessionStorage.getItem('nereus.invitation')"))["token"] == TOKEN
  assert page.evaluate("localStorage.getItem('nereus.invitation')") is None


@pytest.mark.parametrize("size", [(390, 844), (1280, 800)])
def test_back_from_the_sign_in_the_proposed_name_is_editable_and_accept_sends_it(still_page, size):
  opened, expect = still_page
  stand = Stand()
  page = opened(stand, size, "light", NOW, "invitations/accept")
  page.evaluate(f"sessionStorage.setItem('nereus.invitation', JSON.stringify({{token: '{TOKEN}', at: Date.now()}}))")
  page.goto(stand.url + "/callback?code=x&state=y")
  expect(page.locator("#accept-name")).to_have_value("dora-lima")
  # The link's own address again, the token in its fragment only: a reload keeps the invitation (it never goes in a query).
  assert page.url == f"{stand.url}/invitations/accept#{TOKEN}" and "?" not in page.url
  assert page.evaluate("sessionStorage.getItem('nereus.invitation')") is None
  baseline.assert_no_overflow(page)
  expect(page.locator("#accept-who-name")).to_have_text("Dora Lima")
  expect(page.locator("#accept-who-mail")).to_have_text("dora@example.com")
  expect(page.locator("#accept-avatar")).to_have_text("DL")
  assert visible(page) == ["accept-card", "accept-facts", "accept-who", "accept-form", "accept-name-field", "accept-other"]
  page.locator("#accept-name").fill("dora")
  page.locator("#accept-go").click()
  expect(page.locator("#accept-title")).to_have_text("You are in team payments")
  assert stand.posted("/v1/authentication/invitations/accept") == [({"token": TOKEN, "name": "dora"}, "Bearer access")]
  assert stand.posted("/v1/authentication/invitations/accept/preview")[-1] == ({"token": TOKEN}, "Bearer access")


# #3316, #3330: each name outside the owner-name rule (user_service.OWNER_NAME) from a fresh page, so a refusal left by an
# earlier name never stands in for this one: upper case, too short, reserved, nereus- and a digit first.
@pytest.mark.parametrize("refused", ["Dora", "al", "admin", "nereus", "nereus-x", "1dora"])
def test_a_name_outside_the_owner_rule_is_refused_on_the_screen_and_never_sent(still_page, refused):
  opened, expect = still_page
  stand = Stand()
  page = opened(stand, (390, 844), "light", NOW, "invitations/accept")
  page.evaluate(f"sessionStorage.setItem('nereus.invitation', JSON.stringify({{token: '{TOKEN}', at: Date.now()}}))")
  page.goto(stand.url + "/callback?code=x&state=y")
  expect(page.locator("#accept-name")).to_have_value("dora-lima")
  expect(page.locator("#accept-name-hint")).to_have_text("3 to 63 lowercase letters, digits and dashes, starting with a letter.")
  page.locator("#accept-name").fill(refused)
  page.locator("#accept-go").click()
  expect(page.locator("#accept-name-hint")).to_contain_text("That username cannot be used: 3 to 63")
  expect(page.locator("#accept-name-field")).to_have_attribute("data-invalid", "")
  expect(page.locator("#accept-name")).to_have_attribute("aria-invalid", "true")
  expect(page.locator("#accept-refused")).to_be_hidden()
  expect(page.locator("#accept-go")).to_be_enabled()
  assert stand.posted("/v1/authentication/invitations/accept") == []


GONE_ANSWERS = {
  "expired": (409, EXPIRED),
  "used": (409, {"error": {"code": "Used", "message": "this invitation was used. Nothing was changed."}}),
  "revoked": (404, {"error": {"code": "NotFound", "message": "this invitation is not valid. Nothing was changed."}}),
}


@pytest.mark.parametrize("why", sorted(GONE_ANSWERS))
def test_an_expired_used_or_revoked_link_says_so_in_one_line_and_offers_no_sign_in(still_page, why):
  opened, expect = still_page
  stand = Stand(preview=GONE_ANSWERS[why])
  page = opened(stand, (390, 844), "light", NOW, f"invitations/accept#{TOKEN}")
  expect(page.locator("#accept-refused")).to_have_text(GONE)
  expect(page.locator("#accept-title")).to_have_text("This link cannot be used")
  # The spent link leaves the address bar and the history: the screen's own address stays.
  expect(page).to_have_url(f"{stand.url}/invitations/accept")
  assert visible(page) == ["accept-refused"]
  baseline.assert_no_overflow(page)
  if why == "expired":
    page.evaluate("document.activeElement.blur()")
    baseline.matches(page, baseline.split_name("accept-refused", (390, 844), "light"))


def test_a_link_with_no_token_in_its_shape_asks_for_the_whole_link_and_sends_nothing(still_page):
  opened, expect = still_page
  stand = Stand()
  page = opened(stand, (390, 844), "light", NOW, "invitations/accept#abc")
  expect(page.locator("#accept-refused")).to_contain_text("open the whole link you were sent")
  assert stand.posted("/v1/authentication/invitations/accept/preview") == []


def back_from_sign_in(opened, stand):
  """The page after the sign-in's return, the token kept in the tab as the sign-in left it."""
  page = opened(stand, (390, 844), "light", NOW, "invitations/accept")
  page.evaluate(f"sessionStorage.setItem('nereus.invitation', JSON.stringify({{token: '{TOKEN}', at: Date.now()}}))")
  page.goto(stand.url + "/callback?code=x&state=y")
  return page


def test_a_reload_after_the_sign_in_finds_the_invitation_again(still_page):
  opened, expect = still_page
  stand = Stand()
  page = back_from_sign_in(opened, stand)
  expect(page.locator("#accept-name")).to_have_value("dora-lima")
  page.reload()
  expect(page.locator("#accept-signin")).to_be_visible()
  assert [bearer for _, bearer in stand.posted("/v1/authentication/invitations/accept/preview")][-1] is None
  assert page.evaluate("localStorage.getItem('nereus.invitation')") is None
  assert all(TOKEN not in at for _, at, _, _ in stand.requests)


def test_signed_in_with_a_user_the_card_says_who_joins_and_asks_for_no_name(still_page):
  opened, expect = still_page
  stand = Stand(signed=(200, {**CARD, "user": "dora"}))
  page = back_from_sign_in(opened, stand)
  expect(page.locator("#accept-who-name")).to_have_text("You join as dora")
  expect(page.locator("#accept-who-name b")).to_have_text("dora")
  expect(page.locator("#accept-who-mail")).to_have_text("dora@example.com")
  assert visible(page) == ["accept-card", "accept-facts", "accept-who", "accept-form", "accept-other"]
  baseline.assert_no_overflow(page)
  page.evaluate("document.activeElement.blur()")
  baseline.matches(page, baseline.split_name("accept-user", (390, 844), "light"))
  page.locator("#accept-go").click()
  expect(page.locator("#accept-title")).to_have_text("You are in team payments")
  assert stand.posted("/v1/authentication/invitations/accept") == [({"token": TOKEN}, "Bearer access")]


WRONG = (403, {"error": {"code": "Refused", "message": "this invitation is not for the account you signed in with: sign in with another account. Nothing was changed."}})


@pytest.mark.parametrize("where", ["preview", "accept"])
def test_the_wrong_account_can_sign_in_with_another_one_and_the_token_is_kept(still_page, where):
  opened, expect = still_page
  stand = Stand(signed=WRONG) if where == "preview" else Stand(accepted=WRONG)
  page = back_from_sign_in(opened, stand)
  if where == "accept":
    page.locator("#accept-go").click()
  expect(page.locator("#accept-refused")).to_have_text(WRONG[1]["error"]["message"])
  expect(page.locator("#accept-other")).to_have_text("Use another account")
  expect(page).to_have_url(f"{stand.url}/invitations/accept")
  assert page.locator("#accept-form").is_hidden() and page.locator("#accept-signin").is_hidden()
  page.locator("#accept-other").click()
  page.wait_for_function("window.__signin !== undefined")
  asked = page.evaluate("window.__signin")
  assert asked["prompt"] == "login" and asked["state"] == {"invitation": True} and TOKEN not in json.dumps(asked)
  assert json.loads(page.evaluate("sessionStorage.getItem('nereus.invitation')"))["token"] == TOKEN


@pytest.mark.parametrize("where", ["preview", "accept"])
def test_a_refusal_after_the_sign_in_that_is_not_the_account_offers_no_other_sign_in(still_page, where):
  opened, expect = still_page
  stand = Stand(signed=(409, EXPIRED)) if where == "preview" else Stand(accepted=(409, EXPIRED))
  page = back_from_sign_in(opened, stand)
  if where == "accept":
    page.locator("#accept-go").click()
  expect(page.locator("#accept-refused")).to_have_text(GONE)
  expect(page.locator("#accept-title")).to_have_text("This link cannot be used")
  expect(page).to_have_url(f"{stand.url}/invitations/accept")
  assert visible(page) == ["accept-refused"]


def test_a_name_taken_says_so_in_the_portals_words_and_keeps_the_form(still_page):
  opened, expect = still_page
  taken = (409, {"error": {"code": "NameTaken", "message": "the User name dora-lima is taken: choose another with --name. Nothing was changed."}})
  stand = Stand(accepted=taken)
  page = back_from_sign_in(opened, stand)
  page.locator("#accept-go").click()
  expect(page.locator("#accept-refused")).to_have_text("That User name is taken: choose another name.")
  assert "--" not in page.locator("#accept-refused").text_content()
  expect(page.locator("#accept-name")).to_be_visible()
  expect(page.locator("#accept-go")).to_be_enabled()


def test_the_language_pill_redraws_the_open_card(still_page):
  opened, expect = still_page
  page = opened(Stand(), (390, 844), "light", NOW, f"invitations/accept#{TOKEN}")
  expect(page.locator("#accept-signin")).to_have_text("Sign in to accept")
  page.locator('[data-language="pt-BR"]').first.dispatch_event("click")
  expect(page.locator("#accept-signin")).to_have_text("Entrar para aceitar")
  expect(page.locator("#accept-title")).to_have_text("Você foi convidado")
  expect(page.locator("#accept-path")).to_have_text("Time em example / payments")
  assert rows(page)[0] == ["Posição", "backend"]


def test_a_failed_callback_forgets_the_kept_token(still_page):
  opened, expect = still_page
  stand = Stand()
  page = opened(stand, (390, 844), "light", NOW, "invitations/accept")
  page.evaluate(f"sessionStorage.setItem('nereus.invitation', JSON.stringify({{token: '{TOKEN}', at: Date.now()}}))")
  page.route("**/vendor/oidc-client-ts-3.5.0.min.js", lambda route: route.fulfill(
    content_type="text/javascript", body=OIDC.replace("signinRedirectCallback() {", "signinRedirectCallback() { return Promise.reject(new Error('state mismatch'));")))
  page.goto(stand.url + "/callback?code=x&state=y")
  expect(page.locator("#failed")).to_be_visible()
  assert page.evaluate("sessionStorage.getItem('nereus.invitation')") is None


def test_signed_in_another_account_is_one_click_away_and_asks_for_the_login_again(still_page):
  """State 2 of the mockup: "Use another account" keeps the token and asks Keycloak for its login again."""
  opened, expect = still_page
  page = back_from_sign_in(opened, Stand())
  expect(page.locator("#accept-other")).to_have_text("Use another account")
  page.locator("#accept-other").click()
  page.wait_for_function("window.__signin !== undefined")
  asked = page.evaluate("window.__signin")
  assert asked["prompt"] == "login" and asked["state"] == {"invitation": True} and TOKEN not in json.dumps(asked)
  assert json.loads(page.evaluate("sessionStorage.getItem('nereus.invitation')"))["token"] == TOKEN


@pytest.mark.parametrize("where", ["preview", "accept"])
def test_the_creator_is_told_to_send_the_link_and_can_only_use_another_account(still_page, where):
  """State 4 of the mockup: the API refuses the invitation's creator (409 Refused); the card shows the team without its
  rows, read again from the open preview, then who signed in and only "Use another account"."""
  opened, expect = still_page
  stand = Stand(signed=CREATOR) if where == "preview" else Stand(accepted=CREATOR)
  page = back_from_sign_in(opened, stand)
  if where == "accept":
    page.locator("#accept-go").click()
  expect(page.locator("#accept-title")).to_have_text("You created this invitation")
  expect(page.locator("#accept-say")).to_have_text("Send the link to the person it is for.")
  expect(page.locator("#accept-team")).to_have_text("payments")
  expect(page.locator("#accept-path")).to_have_text("Team in example / payments")
  expect(page.locator("#accept-who-name")).to_have_text("Dora Lima")
  expect(page.locator("#accept-who-mail")).to_have_text("dora@example.com")
  expect(page).to_have_url(f"{stand.url}/invitations/accept")
  assert visible(page) == ["accept-say", "accept-card", "accept-who", "accept-other"]
  assert all(TOKEN not in at for _, at, _, _ in stand.requests)
  if where == "preview":
    assert [bearer for _, bearer in stand.posted("/v1/authentication/invitations/accept/preview")] == ["Bearer access", None]
    baseline.assert_no_overflow(page)
    page.evaluate("document.activeElement.blur()")
    baseline.matches(page, baseline.split_name("accept-creator", (390, 844), "light"))


def test_accepted_the_team_opens_under_its_project_made_active_and_the_link_leaves_the_history(still_page):
  """State 6 of the mockup: "You are in team payments", a check on the card, and "Open the team", which opens the team
  under its Project (the Organizations screen's route of a Project's team) with that Project as the active context. The
  spent link leaves the address bar as soon as the acceptance answers, and no entry of the history holds it."""
  opened, expect = still_page
  stand = Stand(signed=(200, {**CARD, "user": "dora"}))
  page = back_from_sign_in(opened, stand)
  page.locator("#accept-go").click()
  expect(page.locator("#accept-title")).to_have_text("You are in team payments")
  expect(page).to_have_url(f"{stand.url}/invitations/accept")
  expect(page.locator("#accept-path")).to_have_text("Team in example / payments")
  expect(page.locator("#accept-open")).to_have_text("Open the team")
  expect(page.locator("#accept-card")).to_have_attribute("data-done", "")
  assert visible(page) == ["accept-card", "accept-open"]
  baseline.assert_no_overflow(page)
  page.evaluate("document.activeElement.blur()")
  baseline.matches(page, baseline.split_name("accept-done", (390, 844), "light"))
  with page.expect_navigation(url=f"{stand.url}/#/organizations/org-x/projects/prj-x/tea-x"):
    page.locator("#accept-open").click()
  assert json.loads(page.evaluate("localStorage.getItem('nereus.project')")) == {"org-x": "prj-x"}
  assert all(TOKEN not in at for _, at, _, _ in stand.requests)
  # Back walks the history the link went through (the accept screen, the page before the sign-in): none holds the token.
  for _ in range(2):
    page.go_back()
    went = page.url
    assert went.startswith(stand.url) and TOKEN not in went, went


def test_a_normal_login_after_an_abandoned_invitation_sign_in_forgets_the_kept_token(still_page):
  """A sign-in left on its way and finished through the portal's own login: /callback drops the kept token anyway."""
  opened, expect = still_page
  stand = Stand()
  page = opened(stand, (390, 844), "light", NOW, "invitations/accept")
  page.evaluate(f"sessionStorage.setItem('nereus.invitation', JSON.stringify({{token: '{TOKEN}', at: Date.now()}}))")
  page.route("**/vendor/oidc-client-ts-3.5.0.min.js", lambda route: route.fulfill(
    content_type="text/javascript", body=OIDC.replace("state: { invitation: true }", "state: {}")))
  page.goto(stand.url + "/callback?code=x&state=y")
  # Polled from the test: a string predicate of wait_for_function is refused here by the portal's CSP (no eval).
  kept = "kept"
  for _ in range(50):
    kept = page.evaluate("sessionStorage.getItem('nereus.invitation')")
    if kept is None:
      break
    page.wait_for_timeout(100)
  assert kept is None, kept
  expect(page.locator("#accept")).to_be_hidden()


# Records, in the page, any moment the card shows with its placeholder words and no skeleton over them.
RAW_PLACEHOLDER = """new MutationObserver(() => {
  const card = document.getElementById("accept-card");
  const team = document.getElementById("accept-team");
  if (card && team && !card.hidden && !card.hasAttribute("data-loading") && team.textContent === "loading") {
    window.__raw = true;
  }
}).observe(document, { subtree: true, childList: true, attributes: true, characterData: true });"""


def test_the_creators_card_keeps_its_skeleton_until_the_open_preview_answers(still_page):
  opened, expect = still_page
  stand = Stand(signed=CREATOR)
  page = opened(stand, (390, 844), "light", NOW, "invitations/accept")
  page.evaluate(f"sessionStorage.setItem('nereus.invitation', JSON.stringify({{token: '{TOKEN}', at: Date.now()}}))")
  page.add_init_script(RAW_PLACEHOLDER)
  page.goto(stand.url + "/callback?code=x&state=y")
  expect(page.locator("#accept-title")).to_have_text("You created this invitation")
  expect(page.locator("#accept-team")).to_have_text("payments")
  raw = page.evaluate("window.__raw === true")
  assert not raw, "the card showed its placeholder words with no skeleton over them"
