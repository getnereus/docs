"""The portal renews an expired access token instead of showing "invalid token" (#3255; #1758 and #1910 did it for a
reef's screen): the real portal (index.html, app.js, screens.js) signed in through a stand-in of oidc-client-ts whose
signinSilent hands a new token, with the API's Environments refusing the old one. A 401 renews once and asks again,
with no error shown; a tab that comes back with an expired token renews before it asks; only a renewal that fails
shows an error, whose action is to sign in again, and the status bar keeps its Live line. Once the refresh token is
refused the page asks nothing more of the token endpoint or the API (#3280). Skips when there is no browser."""
import datetime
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


navigation = load("portal_navigation_renew", HERE / "test_portal_navigation_browser.py")
portal_page = navigation.portal_page

# oidc-client-ts stood in: the user signed in holds the token "old", which lives five minutes; signinSilent counts the
# renewals, loads a user with the token "new" (userLoaded, as the library does) or fails when window.__renewFails is set,
# as the library does for the token endpoint's own refusal when it holds that refusal's code ("invalid_grant");
# signinRedirect keeps what it was asked.
OIDC = """window.__renewals = 0;
window.oidc = {
  UserManager: class {
    constructor() {
      const loaded = [];
      this.loaded = loaded;
      this.events = { addUserLoaded(run) { loaded.push(run); }, addAccessTokenExpiring() {} };
    }
    getUser() {
      return Promise.resolve({ access_token: "old", refresh_token: "refresh", id_token: "id", expired: false, expires_at: Date.now() / 1000 + 300 });
    }
    signinSilent() {
      window.__renewals += 1;
      if (window.__renewFails) {
        const code = window.__renewFails;
        return Promise.reject(typeof code === "string"
          ? Object.assign(new Error("Session not active"), { name: "ErrorResponse", error: code })
          : new TypeError("Failed to fetch"));
      }
      const user = { access_token: "new", refresh_token: "refresh-2", id_token: "id", expired: false, expires_at: Date.now() / 1000 + 300 };
      this.loaded.forEach((run) => run(user));
      return Promise.resolve(user);
    }
    signinRedirect(args) {
      window.__redirected = args;
      return Promise.resolve();
    }
  },
  WebStorageStateStore: class {},
  InMemoryWebStorage: class {},
};
"""

ENV = "/v1/environment/environments"
INVALID = '{"error": {"code": 401, "message": "invalid token"}}'


@pytest.fixture(autouse=True)
def renewing_oidc(monkeypatch):
  monkeypatch.setattr(navigation, "OIDC", OIDC)


class Gate:
  """The API's Environments behind a gate: every Authorization asked is kept, and while refusing is set the old token
  gets 401 invalid token; anything else reaches the stand."""

  def __init__(self, refusing=False):
    self.refusing = refusing
    self.seen = []

  def __call__(self, page):
    def answer(route):
      token = route.request.headers.get("authorization", "")
      self.seen.append(token)
      if self.refusing and token == "Bearer old":
        route.fulfill(status=401, content_type="application/json", body=INVALID)
      else:
        route.continue_()
    page.route(f"**{ENV}", answer)


def waited(page, check, timeout_ms=5000):
  """Polls from Python: the portal's CSP refuses wait_for_function's string, an eval."""
  for _ in range(timeout_ms // 50):
    if check():
      return
    page.wait_for_timeout(50)
  raise AssertionError("never happened")


def test_a_401_renews_the_token_once_and_the_list_loads_with_no_error(portal_page):
  opened, expect = portal_page
  gate = Gate(refusing=True)
  page = navigation.environments(navigation.home(opened([], api=navigation.ENVIRONMENTS, before=gate)))
  expect(page.locator("#env-error")).to_be_hidden()
  expect(page.locator("#env-rows")).to_be_visible()
  assert gate.seen[:2] == ["Bearer old", "Bearer new"]
  assert page.evaluate("window.__renewals") == 1


def test_a_tab_back_with_an_expired_token_renews_before_it_asks(portal_page):
  opened, expect = portal_page
  gate = Gate()
  page = navigation.environments(navigation.home(opened([], api=navigation.ENVIRONMENTS, before=gate, clock=True)))
  expect(page.locator("#env-rows")).to_be_visible()
  assert page.evaluate("window.__renewals") == 0
  # The phone's tab sat in the background for half an hour: its timers did not run, the token expired.
  now = page.evaluate("Date.now()")
  page.clock.set_system_time(datetime.datetime.fromtimestamp((now + 31 * 60 * 1000) / 1000, tz=datetime.timezone.utc))
  gate.refusing = True
  asked = len(gate.seen)
  page.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
  waited(page, lambda: len(gate.seen) > asked)
  expect(page.locator("#env-error")).to_be_hidden()
  expect(page.locator("#env-rows")).to_be_visible()
  # Renewed first: the old token never went out again.
  assert gate.seen[asked:] == ["Bearer new"] * len(gate.seen[asked:])
  assert page.evaluate("window.__renewals") == 1


def test_a_renewal_that_fails_asks_to_sign_in_again_and_keeps_the_list(portal_page):
  opened, expect = portal_page
  gate = Gate()
  page = navigation.environments(navigation.home(opened([], api=navigation.ENVIRONMENTS, before=gate)))
  expect(page.locator("#env-rows")).to_be_visible()
  line = page.locator("#env-list > .nk-refresh")
  words = line.locator(".nk-refresh-text")
  expect(words).to_contain_text("Live, every 30 s · updated ")
  time = words.text_content().partition("updated ")[2]
  page.evaluate("window.__renewFails = true")
  gate.refusing = True
  line.locator('[data-act="refresh"]').click()
  # The list stays with the time of the last answer, the line says why (#3511), and the status bar's chip never says Live.
  expect(words).to_have_text(f"Your sign-in ended · last read {time}")
  expect(page.locator("#env-rows")).to_be_visible()
  expect(page.locator("#env-error")).to_be_hidden()
  expect(page.locator("#shell-live")).to_have_text("Could not update")
  retry = line.locator('[data-act="retry"]')
  expect(retry).to_have_text("Sign in again")
  retry.click()
  waited(page, lambda: page.evaluate("Boolean(window.__redirected)"))
  assert page.evaluate("window.__redirected.state.route").startswith("#/environments")


def returned(page):
  page.evaluate("document.dispatchEvent(new Event('visibilitychange'))")


def test_after_the_sign_in_ended_the_page_asks_nothing_until_the_person_signs_in(portal_page):
  opened, expect = portal_page
  gate = Gate()
  page = navigation.environments(navigation.home(opened([], api=navigation.ENVIRONMENTS, before=gate, clock=True)))
  expect(page.locator("#env-rows")).to_be_visible()
  page.evaluate("window.__renewFails = 'invalid_grant'")
  gate.refusing = True
  line = page.locator("#env-list > .nk-refresh")
  line.locator('[data-act="refresh"]').click()
  expect(line.locator(".nk-refresh-text")).to_contain_text("Your sign-in ended")
  sent = []
  page.on("request", lambda request: sent.append(request.url) if "/v1/" in request.url else None)
  # Two rounds of the pollers, and a tab back after each.
  for _ in range(2):
    page.clock.run_for(31000)
    returned(page)
    page.wait_for_timeout(200)
  assert sent == []
  waited(page, lambda: page.evaluate("window.__renewals") == 1)
  expect(line.locator(".nk-refresh-text")).to_contain_text("Your sign-in ended")
  expect(line.locator('[data-act="retry"]')).to_have_text("Sign in again")
  line.locator('[data-act="retry"]').click()
  waited(page, lambda: page.evaluate("Boolean(window.__redirected)"))


def test_a_renewal_the_network_lost_is_tried_again(portal_page):
  opened, expect = portal_page
  gate = Gate()
  page = navigation.environments(navigation.home(opened([], api=navigation.ENVIRONMENTS, before=gate, clock=True)))
  expect(page.locator("#env-rows")).to_be_visible()
  page.evaluate("window.__renewFails = true")
  gate.refusing = True
  line = page.locator("#env-list > .nk-refresh")
  line.locator('[data-act="refresh"]').click()
  expect(line.locator(".nk-refresh-text")).to_contain_text("Your sign-in ended")
  page.evaluate("window.__renewFails = false")
  page.clock.run_for(31000)
  waited(page, lambda: gate.seen[-1] == "Bearer new")
  expect(line.locator(".nk-refresh-text")).to_contain_text("Live, every 30 s")


def test_a_reef_s_screen_starts_the_sign_in_once_with_what_it_asked_to_get_back(portal_page):
  """The screen's own event bubbles through the whole page (Leagore's, the reference's): nothing else of the portal signs in for it."""
  opened, expect = portal_page
  page = navigation.home(opened([navigation.TIDE], script="window.__asked = [];"))
  page.evaluate("() => { window.oidc.UserManager.prototype.signinRedirect = (asked) => { window.__asked.push(asked.state); return Promise.resolve(); }; }")
  navigation.through_the_menu(page, "ideas")
  screen = page.locator("nereus-tide")
  expect(screen).to_be_visible()
  resume = {"session": "platform-day", "step": 2}
  screen.evaluate("(node, resume) => node.dispatchEvent(new CustomEvent('nereus-signin', { detail: { resume }, bubbles: true, composed: true }))", resume)
  asked = page.evaluate("() => window.__asked")
  assert [each.get("resume") for each in asked] == [resume], asked
  assert "route" not in asked[0], asked
