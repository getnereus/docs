"""The home with no Organization and the create-an-Organization flow (#2891, spec 0017 "No Organization yet" and "The
PWA, phone and desktop") in the real portal (index.html, app.js, onboard.js, kit.css, app.css) on a stand-in API: with
organizations: [] in /v1/me the home is the empty state can-i decides (create, ask with the User name, unchecked), with
organizations missing it is today's home; the flow sends the Organization and its first Project in one call, invites
into the Project's team, shares or copies each link (its token in the fragment only) and opens the home after it,
/v1/me read again. Screenshot baselines (#2706) at 390 x 844 and 1440 x 900, light: the empty state's two variants and
each step of the flow; at 1280 x 800 (#2894), the narrowest desktop, the home and the form, with the keyboard's path. NEREUS_UPDATE_BASELINES=1 writes them again (docs/agent/decks.md). Skips when there is no browser."""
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
PHONE, DESK = (390, 844), (1440, 900)
# The narrowest desktop (#2894): a window of 1280 px, where the portal's wide layout starts.
NARROW_DESK = (1280, 800)
TOKENS = ["k7Qp3abcdefghijklmnopqrstuvwxyzABCDEFGH_-12", "m2Wx9abcdefghijklmnopqrstuvwxyzABCDEFGH_-34", "p5Rt7abcdefghijklmnopqrstuvwxyzABCDEFGH_-56"]
DORA = {"sub": "u3", "name": "Dora Lima", "email": "dora@example.com", "user": "dora-lima", "groups": ["nereus-users"], "organizations": []}
MEMBER = {**DORA, "organizations": [{"id": "org-4p7k3m9q2x", "name": "example", "teams": [{"id": "team-bbbbbbbbbb", "name": "payments"}]}]}
STEPS = [
  {"what": "node", "kind": "Organization", "plural": "organizations", "name": "example", "id": "org-4p7k3m9q2x", "result": "created"},
  {"what": "team", "name": "administrators", "id": "team-aaaaaaaaaa", "owner": "organization/example", "result": "created"},
  {"what": "member", "user": "dora-lima", "position": "owner", "result": "created"},
  {"what": "node", "kind": "Project", "plural": "projects", "name": "payments", "id": "prj-3n6r9t2v5x", "result": "created"},
  {"what": "team", "name": "payments", "id": "team-bbbbbbbbbb", "owner": "project/payments", "result": "created"},
]
CREATED = (200, {"result": "created", "id": "org-4p7k3m9q2x", "object": {}, "steps": STEPS})
TAKEN = (409, {"error": {"code": "AlreadyExists", "message": "tenancy/organizations/example already exists (id org-4p7k3m9q2x)"}})
CAN_I = "/v1/authorization/can-i"
ORGANIZATIONS = "/v1/tenancy/organizations"
INVITATIONS = "/v1/authentication/invitations"


def invitation(name, team="team-bbbbbbbbbb", by="dora-lima"):
  return {"metadata": {"name": name, "creationTimestamp": NOW}, "spec": {"team": team, "createdBy": by}}


class Stand:
  """The portal's files, a signed-in person, /v1/me (none until the Organization is created, then one), can-i, the create
  and the invitations, each answer fixed; every request kept with its body."""

  def __init__(self, me=DORA, can=(200, {"allowed": True}), created=CREATED):
    self.requests, self.me, self.can, self.created, self.made = [], me, can, created, False
    # The invitations there; what one's create answers in the place of its success (made: whether it was made all the same); the list's failure.
    self.invitations, self.invited, self.unlisted = [], None, None
    # The Organizations there, by name; written: whether a create that fails made its Organization all the same, before the person's
    # Member, so /v1/me does not list it yet (cli/src/nereus/onboarding_service.py, node_steps).
    self.there, self.written = set(), False
    # An import of onboard.js that does not load: the shell itself needs actions.js, so it cannot be left out for the whole page.
    self.lacks = None
    # A path held until its event is set (a hung request); the event of a path nothing holds is already set.
    self.gates = {}
    stand = self
    files = portal.files()

    class Handler(http.server.BaseHTTPRequestHandler):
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
        stand.requests.append(("GET", self.path, None))
        path = self.path.partition("?")[0]
        gate = stand.gates.get(path)
        if gate:
          gate.wait(30)
        if path == "/vendor/oidc-client-ts-3.5.0.min.js":
          self.secure(200, "text/javascript; charset=utf-8", navigation.OIDC.encode())
        elif path == "/config.json":
          self.json(200, {"issuer": "https://auth.example.com/realms/nereus", "clientId": "nereus-portal", "publicUrl": "https://portal.example.com"})
        elif path == "/v1/me":
          self.json(200, MEMBER if stand.made else stand.me)
        elif path == "/v1/status":
          self.json(200, navigation.STATUS)
        elif path == "/v1/screens":
          self.json(200, {"items": []})
        elif path == INVITATIONS:
          self.json(*(stand.unlisted or (200, {"items": stand.invitations})))
        elif path in files and path != "/sw.js":
          data = files[path].read_bytes()
          if path == "/onboard.js" and stand.lacks:
            assert stand.lacks in data
            data = data.replace(stand.lacks, b'import("./gone.js")')
          self.secure(200, portal.content_type(files[path]), data)
        else:
          self.json(404, {})

      def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"null")
        stand.requests.append(("POST", self.path, body))
        gate = stand.gates.get(self.path)
        if gate:
          gate.wait(30)
        if self.path == CAN_I:
          self.json(*stand.can)
        elif self.path == ORGANIZATIONS:
          code, answer = stand.created
          stand.made = stand.made or code == 200
          stand.there |= {body["name"]} if code == 200 or stand.written else set()
          self.json(code, answer)
        elif self.path == INVITATIONS:
          token = TOKENS[len(stand.posted(INVITATIONS)) - 1]
          if stand.invited:
            answer, made = stand.invited
            stand.invitations += [invitation("inv-9lost1")] if made else []
            self.json(*answer)
            return
          self.json(200, {"result": "created", "object": {"metadata": {"name": "inv-1ab2cd"}}, "team": {"id": "team-bbbbbbbbbb", "name": "payments"},
                          "token": token, "acceptPath": "/v1/authentication/invitations/accept"})
        else:
          self.json(404, {})

      def do_PUT(self):
        """A new link for an invitation that is there (api/invitation_routes.py)."""
        body = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"null")
        stand.requests.append(("PUT", self.path, body))
        there = next((each for each in stand.invitations if self.path == f"{INVITATIONS}/{each['metadata']['name']}"), None)
        if there is None:
          self.json(404, {"error": {"code": "NotFound", "message": "no such invitation"}})
        elif there.get("held"):
          self.json(409, {"error": {"code": "Held", "message": "it is held, and takes no new link\n  nereus authorization approval get x\n  Nothing was changed."}})
        else:
          self.json(200, {"result": "configured", "existed": True, "object": there, "token": TOKENS[2], "acceptPath": "/v1/authentication/invitations/accept"})

    self.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    self.url = f"http://127.0.0.1:{self.server.server_port}"
    threading.Thread(target=self.server.serve_forever, daemon=True).start()

  def hold(self, path):
    self.gates[path] = threading.Event()
    return self.gates[path]

  def close(self):
    for gate in self.gates.values():
      gate.set()
    self.server.shutdown()

  def posted(self, path):
    return [body for method, at, body in self.requests if method == "POST" and at == path]

  def got(self, path):
    return [at for method, at, _ in self.requests if method == "GET" and at.partition("?")[0] == path]


# The browser's share sheet and clipboard, stood in for: each records what it was given.
STAND_INS = """(share) => {
  window.__shared = [];
  window.__copied = [];
  Object.defineProperty(navigator, "clipboard", { configurable: true, value: { writeText: async (text) => { window.__copied.push(text); } } });
  Object.defineProperty(navigator, "share", { configurable: true, value: share ? async (data) => { window.__shared.push(data); } : undefined });
}"""


def opened_on(opened, stand, size, share=False):
  page = opened(stand, size, "light", NOW)
  page.locator("#onboard:not([hidden])").wait_for()
  page.evaluate(STAND_INS, share)
  return page


def until(page, check, tries=50):
  """Polls a check in the page (wait_for_function evaluates a string, which the portal's CSP refuses)."""
  for _ in range(tries):
    if page.evaluate(check):
      return
    page.wait_for_timeout(100)
  pytest.fail(f"never true: {check}")


def name(step, size):
  return baseline.split_name(f"onboard-{step}", size, "light")


@pytest.mark.parametrize("size", [PHONE, DESK])
def test_may_create_the_home_offers_to_create_an_organization(still_page, size):
  opened, expect = still_page
  stand = Stand()
  page = opened_on(opened, stand, size)
  expect(page.locator("#onboard-start")).to_have_text("Create an Organization")
  expect(page.locator("#onboard-empty-title")).to_have_text("No Organization yet")
  assert page.locator("#onboard-ask").is_hidden()
  assert page.locator("#app-bar").is_hidden() and page.locator("#status").is_hidden()
  assert stand.posted(CAN_I) == [{"verb": "create", "reef": "tenancy", "kinds": "organizations"}]
  expect(page.locator("#onboard-account-user")).to_have_text("dora-lima")
  if size == DESK:
    empty, account = page.locator("#onboard-empty").bounding_box(), page.locator("#onboard-account").bounding_box()
    assert account["x"] >= empty["x"] + empty["width"] and abs(account["y"] - empty["y"]) <= 1
  baseline.assert_no_overflow(page)
  baseline.matches(page, name("create", size))


@pytest.mark.parametrize("size", [PHONE, DESK])
def test_may_not_create_the_home_asks_for_an_invitation_with_the_user_name_never_the_email(still_page, size):
  opened, expect = still_page
  stand = Stand(can=(200, {"allowed": False}))
  page = opened_on(opened, stand, size)
  expect(page.locator("#onboard-ask")).to_be_visible()
  expect(page.locator("#onboard-user")).to_have_text("dora-lima")
  expect(page.locator("#onboard-empty-lead")).to_have_text("Pass your User name to an administrator, who adds you to a team.")
  assert page.locator("#onboard-start").is_hidden() and page.locator("#onboard-unchecked").is_hidden()
  assert "dora@example.com" not in page.locator("#onboard").inner_text()
  page.locator("#onboard-user-copy").click()
  expect(page.locator("#onboard-user-copy")).to_have_text("Copied")
  assert page.evaluate("window.__copied") == ["dora-lima"]
  baseline.assert_no_overflow(page)
  page.evaluate("document.activeElement.blur()")
  expect(page.locator("#onboard-user-copy")).to_have_text("Copy")
  baseline.matches(page, name("ask", size))


@pytest.mark.parametrize("can", [(503, {"error": {"code": "Unavailable", "message": "the authorization reef is down"}}), (200, {})])
def test_a_can_i_that_fails_asks_for_an_invitation_and_says_the_right_was_not_checked(still_page, can):
  opened, expect = still_page
  page = opened_on(opened, Stand(can=can), PHONE)
  expect(page.locator("#onboard-unchecked")).to_have_text("Whether you may create an Organization could not be checked.")
  expect(page.locator("#onboard-user")).to_have_text("dora-lima")
  assert page.locator("#onboard-start").is_hidden()


def test_organizations_missing_keeps_todays_home_and_asks_nothing(still_page):
  opened, expect = still_page
  stand = Stand(me={key: value for key, value in DORA.items() if key != "organizations"})
  page = opened(stand, PHONE, "light", NOW)
  page.locator("#tabs:not([hidden])").wait_for()
  assert page.locator("#onboard").is_hidden()
  assert stand.posted(CAN_I) == []


def test_on_a_phone_each_part_is_a_step_and_the_flow_ends_on_the_home(still_page):
  opened, expect = still_page
  stand = Stand()
  page = opened_on(opened, stand, PHONE, share=True)
  page.locator("#onboard-start").click()
  expect(page.locator("#onboard-organization")).to_be_focused()
  assert page.locator('[data-part="project"]').is_hidden() and page.locator('[data-part="invite"]').is_hidden()
  page.locator("#onboard-organization").fill("Example")
  page.locator('[data-step-action="next"]').click()
  expect(page.locator("#onboard-refused")).to_contain_text("lowercase letters")
  page.locator("#onboard-organization").fill("example")
  page.evaluate("document.activeElement.blur()")
  baseline.matches(page, name("organization", PHONE))
  page.locator('[data-step-action="next"]').click()
  expect(page.locator("#onboard-project")).to_be_focused()
  expect(page.locator("#onboard-project-hint")).to_have_text("Its team takes the same name, and you join it as its lead.")
  page.locator("#onboard-project").fill("payments")
  page.evaluate("document.activeElement.blur()")
  baseline.matches(page, name("project", PHONE))
  assert stand.posted(ORGANIZATIONS) == []
  page.locator('[data-step-action="submit"]').click()
  expect(page.locator("#onboard-ready")).to_have_text("example and its Project payments are ready.")
  assert stand.posted(ORGANIZATIONS) == [{"name": "example", "spec": {}, "firstProject": {"name": "payments", "spec": {}}}]
  expect(page.locator('[data-step-action="skip"]')).to_be_visible()
  page.locator("#onboard-invite").click()
  expect(page.locator(".onboard-link")).to_have_count(1)
  assert stand.posted(INVITATIONS) == [{"spec": {"team": "team-bbbbbbbbbb"}}]
  link = f"https://portal.example.com/invitations/accept#{TOKENS[0]}"
  expect(page.locator(".onboard-link-text")).to_have_text(link)
  page.locator('.onboard-link [data-role="share"]').click()
  until(page, "() => window.__shared.length === 1")
  assert page.evaluate("window.__shared") == [{"title": "Invite teammates", "url": link}]
  assert page.evaluate("window.__copied") == []
  # Several, one after another; the token never in the page's address nor in a request's path.
  page.locator("#onboard-invite").click()
  expect(page.locator(".onboard-link")).to_have_count(2)
  assert "#" not in page.url and all(token not in at for _, at, _ in stand.requests for token in TOKENS)
  page.evaluate("document.activeElement.blur()")
  baseline.matches(page, name("invite", PHONE))
  page.locator('[data-step-action="done"]').click()
  page.locator("#tabs:not([hidden])").wait_for()
  assert page.locator("#onboard").is_hidden() and len(stand.got("/v1/me")) == 2


def test_with_no_share_sheet_a_phone_copies_the_link(still_page):
  opened, expect = still_page
  stand = Stand()
  page = opened_on(opened, stand, PHONE, share=False)
  page.locator("#onboard-start").click()
  page.locator("#onboard-organization").fill("example")
  page.locator("#onboard-organization").press("Enter")
  page.locator("#onboard-project").fill("payments")
  page.locator("#onboard-project").press("Enter")
  page.locator("#onboard-invite").click()
  button = page.locator('.onboard-link [data-role="copy"]')
  expect(button).to_have_text("Copy")
  button.click()
  expect(button).to_have_text("Copied")
  assert page.evaluate("window.__copied") == [f"https://portal.example.com/invitations/accept#{TOKENS[0]}"]


def test_on_a_desktop_one_form_holds_the_three_parts_side_by_side_and_each_link_has_its_qr_code(still_page):
  opened, expect = still_page
  stand = Stand()
  page = opened_on(opened, stand, DESK, share=True)
  page.locator("#onboard-start").click()
  boxes = [page.locator(f'[data-part="{part}"]').bounding_box() for part in ("organization", "project", "invite")]
  assert boxes[0]["x"] + boxes[0]["width"] <= boxes[1]["x"] and boxes[1]["x"] + boxes[1]["width"] <= boxes[2]["x"]
  assert all(abs(box["y"] - boxes[0]["y"]) <= 1 for box in boxes)
  assert page.locator('[data-step-action="next"]').is_hidden() and page.locator("#onboard-account").is_hidden()
  expect(page.locator("#onboard-invite-lead")).to_have_text("Create the Organization first.")
  page.locator("#onboard-organization").fill("example")
  page.locator("#onboard-project").fill("payments")
  page.evaluate("document.activeElement.blur()")
  baseline.matches(page, name("form", DESK))
  page.locator('[data-step-action="submit"]').click()
  expect(page.locator("#onboard-organization")).to_be_disabled()
  page.locator("#onboard-invite").click()
  qr = page.locator(".onboard-link .onboard-qr")
  expect(qr).to_be_visible()
  assert qr.get_attribute("src").startswith("data:image/svg+xml,")
  button = page.locator('.onboard-link [data-role="copy"]')
  button.click()
  expect(button).to_have_text("Copied")
  assert page.evaluate("window.__copied") == [f"https://portal.example.com/invitations/accept#{TOKENS[0]}"]
  assert page.evaluate("window.__shared") == []
  expect(button).to_have_text("Copy")
  page.evaluate("document.activeElement.blur()")
  baseline.matches(page, name("invite", DESK))


def test_on_the_narrowest_desktop_the_home_sits_beside_the_account_and_the_keyboard_reads_it_in_order(still_page):
  """#2894: at 1280 px the empty state beside the account sheet, level; Tab goes through the corner, then Create an
  Organization, then the account's Sign out, each focus visible, nothing of the hidden form on the way."""
  opened, expect = still_page
  page = opened_on(opened, Stand(), NARROW_DESK)
  expect(page.locator("#onboard-start")).to_be_visible()
  empty, account = page.locator("#onboard-empty").bounding_box(), page.locator("#onboard-account").bounding_box()
  assert account["x"] >= empty["x"] + empty["width"] and abs(account["y"] - empty["y"]) <= 1
  assert account["x"] + account["width"] <= NARROW_DESK[0]
  stops = baseline.tabbed(page)
  baseline.assert_focus_shows(stops)
  assert [stop["key"] for stop in stops if stop["key"].startswith("onboard")] == ["onboard-start", "onboard-signout"]
  baseline.assert_no_overflow(page)
  page.evaluate("document.activeElement.blur()")
  baseline.matches(page, name("create", NARROW_DESK))


def test_on_the_narrowest_desktop_the_form_s_parts_sit_side_by_side_and_the_keyboard_goes_left_to_right(still_page):
  """#2894: at 1280 px the three parts in one row; Tab goes from the Organization's name to the Project's, then to the
  form's actions; once created, from each link's Copy down to Create an invitation link, then to Done, as they read."""
  opened, expect = still_page
  stand = Stand()
  page = opened_on(opened, stand, NARROW_DESK)
  page.locator("#onboard-start").click()
  boxes = [page.locator(f'[data-part="{part}"]').bounding_box() for part in ("organization", "project", "invite")]
  assert boxes[0]["x"] + boxes[0]["width"] <= boxes[1]["x"] and boxes[1]["x"] + boxes[1]["width"] <= boxes[2]["x"]
  assert all(abs(box["y"] - boxes[0]["y"]) <= 1 for box in boxes) and boxes[2]["x"] + boxes[2]["width"] <= NARROW_DESK[0]
  stops = baseline.tabbed(page)
  baseline.assert_focus_shows(stops)
  assert [stop["key"] for stop in stops if stop["key"].startswith(("onboard", "button stepAction", "button role"))] == [
    "onboard-organization", "onboard-project", "button stepAction=cancel", "button stepAction=submit"]
  page.locator("#onboard-organization").fill("example")
  page.locator("#onboard-project").fill("payments")
  page.evaluate("document.activeElement.blur()")
  baseline.assert_no_overflow(page)
  baseline.matches(page, name("form", NARROW_DESK))
  page.locator('[data-step-action="submit"]').click()
  expect(page.locator("#onboard-ready")).to_be_visible()
  page.locator("#onboard-invite").click()
  expect(page.locator(".onboard-link")).to_have_count(1)
  # The link's QR code arrives after the link and redraws its row: the keyboard's path is read on the settled screen.
  expect(page.locator(".onboard-link .onboard-qr")).to_be_visible()
  stops = baseline.tabbed(page)
  baseline.assert_focus_shows(stops)
  shown = [stop for stop in stops if stop["key"].startswith(("onboard", "button stepAction", "button role"))]
  assert [stop["key"] for stop in shown] == ["button role=copy", "onboard-invite", "button stepAction=done"]
  assert [stop["y"] for stop in shown] == sorted(stop["y"] for stop in shown)


def test_a_link_s_redraw_keeps_the_keyboard_on_its_button(still_page):
  """A link's row is drawn again when its QR code arrives (a module the page fetches, late on a busy machine) and when
  Copied shows and leaves: the focus stays on the link's button, so Tab goes on to Create an invitation link instead
  of starting the row again."""
  opened, expect = still_page
  stand = Stand()
  page = opened_on(opened, stand, NARROW_DESK)
  page.locator("#onboard-start").click()
  page.locator("#onboard-organization").fill("example")
  page.locator("#onboard-project").fill("payments")
  page.locator('[data-step-action="submit"]').click()
  expect(page.locator("#onboard-ready")).to_be_visible()
  late = stand.hold("/follow-qr.js")
  page.locator("#onboard-invite").click()
  button = page.locator('.onboard-link [data-role="copy"]')
  expect(button).to_have_count(1)
  # A click on the text above the links: Tab starts from there, as a person's keyboard would.
  page.locator("#onboard-invite-lead").click()
  page.keyboard.press("Tab")
  expect(button).to_be_focused()
  late.set()
  expect(page.locator(".onboard-link .onboard-qr")).to_be_visible()
  expect(button).to_be_focused()
  page.keyboard.press("Enter")
  expect(button).to_have_text("Copied")
  expect(button).to_be_focused()
  expect(button).to_have_text("Copy")
  expect(button).to_be_focused()
  page.keyboard.press("Tab")
  expect(page.locator("#onboard-invite")).to_be_focused()


def on_the_invitations(opened, expect, stand, language="en"):
  """The first Organization made, on its invitations."""
  page = filled(opened, stand, language)
  page.locator('[data-step-action="submit"]').click()
  expect(page.locator("#onboard-ready")).to_be_visible()
  return page


def filled(opened, stand, language="en"):
  page = opened_on(opened, stand, DESK)
  if language != "en":
    page.locator(f'[data-language="{language}"]').first.dispatch_event("click")
  page.locator("#onboard-start").click()
  page.locator("#onboard-organization").fill("example")
  page.locator("#onboard-project").fill("payments")
  return page


UNKNOWN = (503, {"error": {"code": "WriteUnknown", "message": "it is not known whether it was written\n  Check: nereus invitation list"}})


@pytest.mark.parametrize("language, why", [
  ("en", "The API failed before it said whether it was done. The invitation may have been created: press again, and it is looked for first."),
  ("pt-BR", "A API falhou antes de dizer se foi feito. O convite pode ter sido criado: aperte de novo, e ele é procurado antes."),
])
@pytest.mark.parametrize("made", [True, False])
def test_an_invitation_that_ended_unknown_is_looked_for_before_another_is_made(still_page, language, why, made):
  opened, expect = still_page
  stand = Stand()
  # Another person's into the same team, and this person's into another team: never touched.
  stand.invitations = [invitation("inv-0ther1", by="carla"), invitation("inv-0ther2", team="team-cccccccccc")]
  page = on_the_invitations(opened, expect, stand, language)
  stand.invited = (UNKNOWN, made)
  page.locator("#onboard-invite").click()
  expect(page.locator("#onboard-invite-refused")).to_have_text(why)
  stand.invited = None
  page.locator("#onboard-invite").click()
  expect(page.locator(".onboard-link")).to_have_count(1)
  expect(page.locator("#onboard-invite-refused")).to_be_hidden()
  # The one that was made gets a new link, since its own was answered to nobody; one that was not is made now.
  assert len(stand.posted(INVITATIONS)) == (1 if made else 2)
  assert [path for method, path, _ in stand.requests if method == "PUT"] == ([f"{INVITATIONS}/inv-9lost1"] if made else [])
  # The next one is a new one.
  page.locator("#onboard-invite").click()
  expect(page.locator(".onboard-link")).to_have_count(2)
  assert len(stand.posted(INVITATIONS)) == (2 if made else 3)


def test_an_invitation_is_not_sent_again_while_the_list_cannot_be_read(still_page):
  opened, expect = still_page
  stand = Stand()
  page = on_the_invitations(opened, expect, stand)
  stand.invited, stand.unlisted = (UNKNOWN, True), (503, {"error": {"code": "Unavailable", "message": "down"}})
  page.locator("#onboard-invite").click()
  expect(page.locator("#onboard-invite-refused")).to_be_visible()
  page.locator("#onboard-invite").click()
  expect(page.locator("#onboard-invite-refused")).to_have_text("The invitations could not be read, so no other was made: try again in a moment.")
  assert len(stand.posted(INVITATIONS)) == 1


def test_an_invitation_that_was_made_and_waits_for_approval_says_that_its_link_was_lost(still_page):
  opened, expect = still_page
  stand = Stand()
  page = on_the_invitations(opened, expect, stand)
  stand.invited = (UNKNOWN, True)
  page.locator("#onboard-invite").click()
  expect(page.locator("#onboard-invite-refused")).to_be_visible()
  stand.invitations[-1]["held"] = True
  page.locator("#onboard-invite").click()
  expect(page.locator("#onboard-invite-refused")).to_have_text("The invitation was created, but its link was lost: revoke it in Teams. Press again for another.")
  assert len(stand.posted(INVITATIONS)) == 1


def test_a_refused_invitation_says_why_and_is_sent_again_with_no_read(still_page):
  opened, expect = still_page
  stand = Stand()
  page = on_the_invitations(opened, expect, stand)
  stand.invited = ((403, {"error": {"code": "Forbidden", "message": "no role of yours creates it"}}), False)
  page.locator("#onboard-invite").click()
  expect(page.locator("#onboard-invite-refused")).to_have_text("no role of yours creates it")
  stand.invited = None
  page.locator("#onboard-invite").click()
  expect(page.locator(".onboard-link")).to_have_count(1)
  assert stand.got(INVITATIONS) == []


@pytest.mark.parametrize("language, why", [
  ("en", "The API failed before it said whether it was done. example may have been created, so its names stay: press Create again, and what was made is kept. If this goes on, try later or ask an administrator."),
  ("pt-BR", "A API falhou antes de dizer se foi feito. example pode ter sido criada, então os nomes ficam: aperte Criar de novo, e o que já foi feito é mantido. Se continuar, tente mais tarde ou fale com quem administra."),
])
def test_an_organization_that_ended_unknown_is_sent_again_with_the_same_names(still_page, language, why):
  opened, expect = still_page
  stand = Stand(created=UNKNOWN)
  page = filled(opened, stand, language)
  page.locator('[data-step-action="submit"]').click()
  expect(page.locator("#onboard-refused")).to_have_text(why)
  stand.created = CREATED
  page.locator('[data-step-action="submit"]').click()
  expect(page.locator("#onboard-ready")).to_be_visible()
  assert [body["name"] for body in stand.posted(ORGANIZATIONS)] == ["example"] * 2


STAY = "example may have been created, so its names stay: press Create again, and what was made is kept. If this goes on, try later or ask an administrator."
AUDIT = (503, {"error": {"code": "AuditUnavailable", "message": "the audit is down"}})


@pytest.mark.parametrize("answer", [
  UNKNOWN,
  # Its team's id, drawn after the Organization was written: "Nothing was changed." is not true of it.
  (503, {"error": {"code": "IdTaken", "message": "teams/teams/administrators: 5 ids drawn were taken or the NAME was busy: run the command again. Nothing was changed."}}),
  (409, {"error": {"code": "Conflict", "message": "teams/teams/administrators kept changing while it was written. Nothing was changed. Run it again."}}),
], ids=["unknown", "id-taken", "conflict"])
def test_after_an_unknown_end_the_names_stay_so_no_second_organization_is_made(still_page, answer):
  """The Organization is there and /v1/me does not list it: its creator's Member comes last."""
  opened, expect = still_page
  stand = Stand(created=answer)
  stand.written = True
  page = filled(opened, stand)
  page.locator('[data-step-action="submit"]').click()
  expect(page.locator("#onboard-refused")).to_contain_text(STAY)
  expect(page.locator("#onboard-refused")).not_to_contain_text("Nothing was changed")
  for field in ("#onboard-organization", "#onboard-project"):
    expect(page.locator(field)).to_be_disabled()
  # Left and opened again, it still says why.
  page.locator('[data-step-action="cancel"]').click()
  page.locator("#onboard-start").click()
  expect(page.locator("#onboard-refused")).to_have_text(STAY)
  expect(page.locator("#onboard-organization")).to_be_disabled()
  # A retry stopped before it wrote says nothing of the first try.
  stand.created = AUDIT
  page.locator('[data-step-action="submit"]').click()
  expect(page.locator("#onboard-refused")).to_have_text(f"the audit is down. {STAY}")
  expect(page.locator("#onboard-organization")).to_be_disabled()
  stand.created = CREATED
  page.locator('[data-step-action="submit"]').click()
  expect(page.locator("#onboard-ready")).to_be_visible()
  assert stand.there == {"example"}
  assert [(body["name"], body["firstProject"]["name"]) for body in stand.posted(ORGANIZATIONS)] == [("example", "payments")] * 3


@pytest.mark.parametrize("language, theirs", [
  ("en", "example may be yours already, from the try before: ask an administrator before you choose another name."),
  ("pt-BR", "example pode já ser sua, da tentativa anterior: fale com quem administra antes de escolher outro nome."),
])
def test_a_retry_with_a_sure_answer_gives_the_names_back(still_page, language, theirs):
  """AlreadyExists after an unknown end: the first try may have made it, up to the person's Member, or still be running."""
  opened, expect = still_page
  stand = Stand(created=UNKNOWN)
  page = filled(opened, stand, language)
  page.locator('[data-step-action="submit"]').click()
  expect(page.locator("#onboard-refused")).to_be_visible()
  expect(page.locator("#onboard-organization")).to_be_disabled()
  stand.created = TAKEN
  page.locator('[data-step-action="submit"]').click()
  expect(page.locator("#onboard-refused")).to_have_text(theirs)
  expect(page.locator("#onboard-project")).to_be_enabled()
  stand.created = CREATED
  page.locator("#onboard-organization").fill("other")
  page.locator('[data-step-action="submit"]').click()
  expect(page.locator("#onboard-ready")).to_be_visible()
  assert stand.there == {"other"}


def test_the_kit_that_does_not_load_ends_in_a_red_and_the_buttons_come_back(still_page):
  opened, expect = still_page
  stand = Stand()
  stand.lacks = b'import("./actions.js")'
  page = on_the_invitations(opened, expect, stand)
  stand.invited = (UNKNOWN, True)
  page.locator("#onboard-invite").click()
  expect(page.locator("#onboard-invite-refused")).to_be_visible()
  stand.invited = None
  page.locator("#onboard-invite").click()
  expect(page.locator("#onboard-invite-refused")).to_have_text("The API could not be reached: check the connection. The invitation may have been created: press again, and it is looked for first.")
  expect(page.locator("#onboard-invite")).to_be_enabled()
  expect(page.locator('[data-step-action="skip"]')).to_be_enabled()
  assert len(stand.posted(INVITATIONS)) == 1 and not [each for each in stand.requests if each[0] == "PUT"]


def test_more_than_one_invitation_that_may_be_the_lost_one_is_left_alone(still_page):
  opened, expect = still_page
  stand = Stand()
  page = on_the_invitations(opened, expect, stand)
  stand.invited = (UNKNOWN, True)
  page.locator("#onboard-invite").click()
  expect(page.locator("#onboard-invite-refused")).to_be_visible()
  stand.invited = None
  stand.invitations.append(invitation("inv-9tabs2"))
  page.locator("#onboard-invite").click()
  expect(page.locator("#onboard-invite-refused")).to_have_text("The invitation may have been created: resend it in Teams to get its link. Press again for another.")
  assert len(stand.posted(INVITATIONS)) == 1 and not [each for each in stand.requests if each[0] == "PUT"]
  page.locator("#onboard-invite").click()
  expect(page.locator(".onboard-link")).to_have_count(1)
  assert len(stand.posted(INVITATIONS)) == 2


@pytest.mark.parametrize("refusal", [
  TAKEN,
  (403, {"error": {"code": "Forbidden", "message": "no role of yours creates tenancy/organizations at the instance. Nothing was changed."}}),
])
def test_a_refused_create_shows_the_apis_message_and_keeps_the_form(still_page, refusal):
  opened, expect = still_page
  stand = Stand(created=refusal)
  page = opened_on(opened, stand, PHONE)
  page.locator("#onboard-start").click()
  page.locator("#onboard-organization").fill("example")
  page.locator('[data-step-action="next"]').click()
  page.locator("#onboard-project").fill("payments")
  page.locator('[data-step-action="submit"]').click()
  expect(page.locator("#onboard-refused")).to_have_text(refusal[1]["error"]["message"])
  expect(page.locator("#onboard-project")).to_be_enabled()
  expect(page.locator('[data-step-action="submit"]')).to_be_enabled()
  assert stand.posted(INVITATIONS) == []
  # A retry of the same names goes again: the API converges.
  stand.created = CREATED
  page.locator('[data-step-action="submit"]').click()
  expect(page.locator("#onboard-ready")).to_be_visible()
  assert len(stand.posted(ORGANIZATIONS)) == 2


def test_the_language_pill_redraws_the_empty_state(still_page):
  opened, expect = still_page
  page = opened_on(opened, Stand(), PHONE)
  page.locator('[data-language="pt-BR"]').first.dispatch_event("click")
  expect(page.locator("#onboard-start")).to_have_text("Criar uma Organização")


def test_the_account_card_never_shows_the_username_or_the_email(still_page):
  opened, expect = still_page
  person = {key: value for key, value in DORA.items() if key != "name"}
  page = opened_on(opened, Stand(me={**person, "username": "dora@example.com", "email": "dora@example.com"}), PHONE)
  expect(page.locator("#onboard-account-name")).to_have_text("dora-lima")
  assert "dora@example.com" not in page.locator("#onboard").inner_text()


def test_the_home_stays_on_the_loading_page_until_can_i_answers(still_page):
  opened, expect = still_page
  stand = Stand()
  release = stand.hold(CAN_I)
  page = opened(stand, PHONE, "light", NOW)
  page.wait_for_timeout(1000)
  assert page.locator("#loading").is_visible() and page.locator("#onboard").is_hidden()
  release.set()
  expect(page.locator("#onboard-start")).to_have_text("Create an Organization")
  expect(page.locator("#onboard-empty-title")).to_have_text("No Organization yet")
  assert page.locator("#loading").is_hidden()


def test_a_can_i_that_never_answers_keeps_loading_then_asks_and_says_unchecked_and_retries(still_page):
  opened, expect = still_page
  stand = Stand()
  release = stand.hold(CAN_I)
  page = opened(stand, PHONE, "light", NOW)
  page.wait_for_timeout(1000)
  assert page.locator("#loading").is_visible() and page.locator("#onboard").is_hidden()
  # The home gives up at its deadline (10 s) and asks for an invitation, naming the User.
  expect(page.locator("#onboard-unchecked")).to_be_visible(timeout=20000)
  expect(page.locator("#onboard-user")).to_have_text("dora-lima")
  assert page.locator("#loading").is_hidden() and page.locator("#onboard-start").is_hidden()
  # Try again asks can-i again; this time it answers.
  release.set()
  stand.gates.clear()
  page.locator("#onboard-retry").click()
  expect(page.locator("#onboard-start")).to_be_visible()
  assert page.locator("#onboard-unchecked").is_hidden()
  assert len(stand.posted(CAN_I)) == 2


def test_a_double_enter_makes_one_create_and_the_controls_wait_for_it(still_page):
  opened, expect = still_page
  stand = Stand()
  release = stand.hold(ORGANIZATIONS)
  page = opened_on(opened, stand, DESK)
  page.locator("#onboard-start").click()
  page.locator("#onboard-organization").fill("example")
  page.locator("#onboard-project").fill("payments")
  page.evaluate("() => { const form = document.getElementById('onboard-form'); form.requestSubmit(); form.requestSubmit(); }")
  expect(page.locator('[data-step-action="submit"]')).to_be_disabled()
  expect(page.locator('[data-step-action="submit"]')).to_have_text("Creating…")
  expect(page.locator('[data-step-action="cancel"]')).to_be_disabled()
  expect(page.locator("#onboard-organization")).to_be_disabled()
  expect(page.locator("#onboard-project")).to_be_disabled()
  page.wait_for_timeout(300)
  assert len(stand.posted(ORGANIZATIONS)) == 1
  release.set()
  expect(page.locator("#onboard-ready")).to_be_visible()
  assert len(stand.posted(ORGANIZATIONS)) == 1


def test_skip_and_the_invite_button_wait_while_an_invitation_is_in_flight(still_page):
  opened, expect = still_page
  stand = Stand()
  page = opened_on(opened, stand, DESK)
  page.locator("#onboard-start").click()
  page.locator("#onboard-organization").fill("example")
  page.locator("#onboard-project").fill("payments")
  page.locator('[data-step-action="submit"]').click()
  expect(page.locator("#onboard-ready")).to_be_visible()
  release = stand.hold(INVITATIONS)
  page.locator("#onboard-invite").click()
  expect(page.locator("#onboard-invite")).to_be_disabled()
  expect(page.locator("#onboard-invite")).to_have_text("Creating…")
  expect(page.locator('[data-step-action="skip"]')).to_be_disabled()
  page.locator('[data-step-action="skip"]').click(force=True)
  page.wait_for_timeout(300)
  assert page.locator("#onboard").is_visible() and len(stand.got("/v1/me")) == 1
  release.set()
  expect(page.locator(".onboard-link")).to_have_count(1)
  expect(page.locator('[data-step-action="done"]')).to_be_enabled()
  assert len(stand.posted(INVITATIONS)) == 1


def test_a_link_made_on_a_phone_gets_its_qr_code_when_the_window_grows_to_a_desktop(still_page):
  opened, expect = still_page
  stand = Stand()
  page = opened_on(opened, stand, PHONE)
  page.locator("#onboard-start").click()
  page.locator("#onboard-organization").fill("example")
  page.locator("#onboard-organization").press("Enter")
  page.locator("#onboard-project").fill("payments")
  page.locator("#onboard-project").press("Enter")
  page.locator("#onboard-invite").click()
  expect(page.locator(".onboard-link")).to_have_count(1)
  assert page.locator(".onboard-qr").count() == 0
  page.set_viewport_size({"width": DESK[0], "height": DESK[1]})
  expect(page.locator(".onboard-link .onboard-qr")).to_be_visible()
