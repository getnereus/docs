"""The Organization and Project screens (#2892, spec 0017 "The PWA, phone and desktop", "Removing and leaving") in the real
portal (index.html, app.js, organizations.js, kit.css, app.css) on a stand-in API: the Organizations destination from
/v1/me, an Organization's Projects (its own, from the tree) and its teams, a Project's teams with each team's members and
pending invitations, and every action end to end with the body the CLI sends: New Project, Invite, Resend, Revoke,
Remove and Leave, a confirmation cancelled, a refusal shown in the API's words with nothing changed, the last
administrator's, the actions shown only to who may take them (failing closed), and the in-flight guards. Screenshot
baselines (#2706) at 390 x 844 and 1440 x 900: the Organization (light and dark, a screen on the Split), the Project with
members and invitations, a confirmation and a refusal (light); at 1280 x 800 (#2894), the narrowest desktop, the
Organization, the Project and the bar's context, with the keyboard's path (light); the bar's context (#3292) and its panel
open, a bottom sheet on a phone and a popover on a desktop (light and dark). NEREUS_UPDATE_BASELINES=1 writes them again
(docs/agent/decks.md). Skips when there is no browser."""
import copy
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
TOKENS = ["k7Qp3abcdefghijklmnopqrstuvwxyzABCDEFGH_-12", "m2Wx9abcdefghijklmnopqrstuvwxyzABCDEFGH_-34"]
ORG, OTHER = "org-4p7k3m9q2x", "org-9z8y7x6w5v"
PAY, CHECKOUT = "prj-3n6r9t2v5x", "prj-7h2k4m6p8r"
ADMINS, PAYMENTS, ONCALL, CHECKOUT_TEAM = "team-aaaaaaaaaa", "team-bbbbbbbbbb", "team-cccccccccc", "team-dddddddddd"
ME = {"sub": "u3", "name": "Dora Lima", "email": "dora@example.com", "user": "dora-lima", "groups": ["nereus-users"], "organizations": [
  {"id": ORG, "name": "example", "teams": [{"id": ADMINS, "name": "administrators"}, {"id": PAYMENTS, "name": "payments"}]},
]}
PROJECTS = [
  {"metadata": {"name": PAY}, "spec": {"name": "payments", "parent": {"kind": "Organization", "id": ORG}}},
  {"metadata": {"name": CHECKOUT}, "spec": {"name": "checkout", "parent": {"kind": "Organization", "id": ORG}}},
  {"metadata": {"name": "prj-0000000000"}, "spec": {"name": "elsewhere", "parent": {"kind": "Organization", "id": OTHER}}},
]
TEAMS = [
  {"metadata": {"name": ADMINS}, "spec": {"name": "administrators", "owner": {"kind": "Organization", "id": ORG}}},
  {"metadata": {"name": PAYMENTS}, "spec": {"name": "payments", "owner": {"kind": "Project", "id": PAY}}},
  {"metadata": {"name": ONCALL}, "spec": {"name": "payments-oncall", "owner": {"kind": "Project", "id": PAY}}},
  {"metadata": {"name": CHECKOUT_TEAM}, "spec": {"name": "checkout", "owner": {"kind": "Project", "id": CHECKOUT}}},
  {"metadata": {"name": "team-eeeeeeeeee"}, "spec": {"name": "administrators", "owner": {"kind": "Organization", "id": OTHER}}},
]


def member(team, user, position=None, expires=None):
  spec = {"team": team, "user": user, "kind": "person", **({"position": position} if position else {}), **({"expiresAt": expires} if expires else {})}
  return {"metadata": {"name": f"{team}.{user}"}, "spec": spec}


MEMBERS = {
  ADMINS: [member(ADMINS, "dora-lima", "owner")],
  PAYMENTS: [member(PAYMENTS, "dora-lima", "tech-lead"), member(PAYMENTS, "bruno"), member(PAYMENTS, "carla", "developer", "2026-12-01T00:00:00Z")],
  ONCALL: [member(ONCALL, "bruno", "tech-lead")],
  CHECKOUT_TEAM: [member(CHECKOUT_TEAM, "carla", "tech-lead")],
}
INVITATIONS = [
  {"metadata": {"name": "inv-1ab2cd"}, "spec": {"team": PAYMENTS, "position": "developer", "email": "e***@example.com", "expiresAt": "2026-12-19T12:00:00Z"}},
  {"metadata": {"name": "inv-7qk2m4"}, "spec": {"team": PAYMENTS, "expiresAt": "2026-12-10T12:00:00Z"}},
  {"metadata": {"name": "inv-9xx9xx"}, "spec": {"team": PAYMENTS, "expiresAt": "2026-12-19T12:00:00Z"}, "status": {"acceptedAt": "2026-12-11T09:00:00Z"}},
  {"metadata": {"name": "inv-3oc4ll"}, "spec": {"team": ONCALL, "expiresAt": "2026-12-19T12:00:00Z"}},
]
ADMIN_BINDING = {"allowed": True, "bindings": [{"name": "example-administrators", "role": "administrator"}]}
LAST = (409, {"error": {"code": "Refused", "message": "teams/teams/administrators/members/dora-lima: dora-lima is the last administrator of organization/example, and an Organization keeps at least one. Add another administrator first, then remove this one:\n  nereus teams member create <user> --team administrators --owner organization/example\n  Nothing was changed."}})
FORBIDDEN = (403, {"error": {"code": "Forbidden", "message": "teams/members/team-bbbbbbbbbb.bruno: only the tech-lead of the team payments, or who holds the built-in role administrator at project/payments or above, may write the members of it. Nothing was changed."}})


class Stand:
  """The portal's files, a signed-in person, /v1/me with one Organization, the tree, the teams with their members, the
  invitations and can-i (each answer set per test), and every write: kept with its method, path and body."""

  def __init__(self, me=ME, can=None):
    self.requests, self.me = [], me
    self.projects, self.teams, self.members, self.invitations = copy.deepcopy(PROJECTS), copy.deepcopy(TEAMS), copy.deepcopy(MEMBERS), copy.deepcopy(INVITATIONS)
    # can-i by (kinds, owner id): its answer; anything not named answers allowed: false.
    self.can = can if can is not None else {("projects", ORG): (200, {"allowed": True}), ("members", ORG): (200, ADMIN_BINDING), ("members", PAY): (200, ADMIN_BINDING), ("members", CHECKOUT): (200, ADMIN_BINDING)}
    # A write's answer set by a test: (method, path) -> (code, body); by default each succeeds and changes the lists.
    self.answers = {}
    self.gates = {}
    # A read's answer set by a test: path -> (code, body). A read held once: (method, path) -> an Event the first call
    # waits on, the next ones pass. Writes whose call is dropped after the API applied them. A hook after each write.
    self.reads, self.once, self.dropped, self.after = {}, {}, set(), None
    self.tokens = iter(TOKENS)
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
        gate = stand.once.get(("GET", path))
        if gate:
          gate[1] -= 1
          if gate[1] <= 0:
            stand.once.pop(("GET", path))
          gate[0].wait(30)
        if path in stand.reads:
          self.json(*stand.reads[path])
        elif path == "/vendor/oidc-client-ts-3.5.0.min.js":
          self.secure(200, "text/javascript; charset=utf-8", navigation.OIDC.encode())
        elif path == "/config.json":
          self.json(200, {"issuer": "https://auth.example.com/realms/nereus", "clientId": "nereus-portal", "publicUrl": "https://portal.example.com"})
        elif path == "/v1/me":
          self.json(200, stand.me)
        elif path == "/v1/status":
          self.json(200, navigation.STATUS)
        elif path == "/v1/screens":
          self.json(200, {"items": []})
        elif path == "/v1/tenancy/projects":
          self.json(200, {"items": stand.projects})
        elif path == "/v1/teams/teams":
          self.json(200, {"items": stand.teams})
        elif path.startswith("/v1/teams/teams/"):
          team = path.rsplit("/", 1)[1]
          found = next((each for each in stand.teams if each["metadata"]["name"] == team), None)
          self.json(*((200, {"object": found, "members": stand.members.get(team, [])}) if found else (404, {"error": {"code": "NotFound", "message": f"teams/teams/{team} does not exist"}})))
        elif path == "/v1/authentication/invitations":
          self.json(200, {"items": stand.invitations})
        elif path in files and path != "/sw.js":
          self.secure(200, portal.content_type(files[path]), files[path].read_bytes())
        else:
          self.json(404, {})

      def body(self):
        return json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"null")

      def write(self, method):
        body = self.body()
        stand.requests.append((method, self.path, body))
        gate = stand.gates.get((method, self.path))
        if gate:
          gate.wait(30)
        if (method, self.path) in stand.answers:
          self.json(*stand.answers[(method, self.path)])
          return
        answer = stand.wrote(method, self.path, body)
        if stand.after:
          stand.after(method, self.path)
        if (method, self.path) in stand.dropped:
          # Applied, and the call never answers: the connection is cut.
          self.close_connection = True
          self.connection.close()
          return
        self.json(*answer)

      def do_POST(self):
        self.write("POST")

      def do_PUT(self):
        self.write("PUT")

      def do_DELETE(self):
        self.write("DELETE")

    self.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    self.url = f"http://127.0.0.1:{self.server.server_port}"
    threading.Thread(target=self.server.serve_forever, daemon=True).start()

  def wrote(self, method, path, body):
    """What the API does with a write, as the routes of steps 8 to 10 do it."""
    if (method, path) == ("POST", "/v1/authorization/can-i"):
      owner = (body.get("owner") or {}).get("id")
      return self.can.get((body.get("kinds"), owner), (200, {"allowed": False}))
    if (method, path) == ("POST", "/v1/tenancy/projects"):
      made = "prj-5c5c5c5c5c"
      self.projects.append({"metadata": {"name": made}, "spec": {"name": body["name"], "parent": body["spec"]["parent"]}})
      team = "team-ffffffffff"
      self.teams.append({"metadata": {"name": team}, "spec": {"name": body["name"], "owner": {"kind": "Project", "id": made}}})
      self.members[team] = [member(team, "dora-lima", "tech-lead")]
      return 200, {"result": "created", "id": made, "object": {}, "steps": []}
    if (method, path) == ("POST", "/v1/authentication/invitations"):
      name = f"inv-new{len(self.invitations)}"
      self.invitations.append({"metadata": {"name": name}, "spec": {**body["spec"], "expiresAt": "2026-12-19T12:00:00Z"}})
      return 200, {"result": "created", "object": {"metadata": {"name": name}}, "team": {"id": body["spec"]["team"]}, "token": next(self.tokens), "acceptPath": "/v1/authentication/invitations/accept"}
    if path.startswith("/v1/authentication/invitations/"):
      name = path.rsplit("/", 1)[1]
      found = next((each for each in self.invitations if each["metadata"]["name"] == name), None)
      if method == "PUT":
        found["spec"]["expiresAt"] = "2026-12-19T12:00:00Z"
        return 200, {"result": "configured", "object": found, "team": {"id": found["spec"]["team"]}, "token": next(self.tokens), "acceptPath": "/v1/authentication/invitations/accept"}
      self.invitations.remove(found)
      return 200, {"result": "deleted", "object": found}
    if method == "DELETE" and path.startswith("/v1/teams/members/"):
      name = path.rsplit("/", 1)[1]
      team = name.partition(".")[0]
      self.members[team] = [each for each in self.members[team] if each["metadata"]["name"] != name]
      return 200, {"result": "deleted"}
    if method == "DELETE" and path.endswith("/membership"):
      team = path.split("/")[-2]
      gone = [each["metadata"]["name"] for each in self.members[team] if each["spec"]["user"] == "dora-lima"]
      self.members[team] = [each for each in self.members[team] if each["spec"]["user"] != "dora-lima"]
      return 200, {"result": "deleted", "members": gone}
    return 404, {}

  def hold(self, method, path):
    self.gates[(method, path)] = threading.Event()
    return self.gates[(method, path)]

  def hold_once(self, method, path, times=1):
    """The first `times` calls of a read wait on the Event returned; the next ones pass."""
    event = threading.Event()
    self.once[(method, path)] = [event, times]
    return event

  def close(self):
    for gate in [*self.gates.values(), *(each[0] for each in self.once.values())]:
      gate.set()
    self.server.shutdown()

  def sent(self, method, path):
    return [body for at_method, at, body in self.requests if at_method == method and at == path]

  def got(self, path):
    return [at for method, at, _ in self.requests if method == "GET" and at.partition("?")[0] == path]


STAND_INS = """(share) => {
  window.__shared = [];
  window.__copied = [];
  Object.defineProperty(navigator, "clipboard", { configurable: true, value: { writeText: async (text) => { window.__copied.push(text); } } });
  Object.defineProperty(navigator, "share", { configurable: true, value: share ? async (data) => { window.__shared.push(data); } : undefined });
}"""


def opened_on(opened, stand, size, route="#/organizations", scheme="light", share=False):
  page = opened(stand, size, scheme, NOW, route)
  page.locator("#organizations:not([hidden]) #org-split:not([data-loading])").wait_for()
  page.locator("#org-rows [data-kind]:not([data-kind=placeholder])").first.wait_for(state="attached")
  page.evaluate(STAND_INS, share)
  return page


def team_ready(page, team):
  page.locator(f'.org-team[data-team="{team}"]').wait_for()


def name(step, size, scheme="light"):
  return baseline.split_name(f"organizations-{step}", size, scheme)


def row_menu(page, row, entry):
  row.locator(".org-more").click()
  page.locator(".nk-menu .nk-menu-item", has_text=entry).click()


def still(page):
  page.evaluate("document.activeElement && document.activeElement.blur()")


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("size", [PHONE, DESK])
def test_the_organization_lists_its_own_projects_and_teams_beside_the_chosen_project(still_page, size, scheme):
  opened, expect = still_page
  stand = Stand()
  page = opened_on(opened, stand, size, scheme=scheme)
  # The destination opens the person's Organization, from /v1/me.
  assert page.url.endswith(f"#/organizations/{ORG}")
  expect(page.locator('#tabs [data-tab="organizations"]')).to_have_attribute("aria-current", "page")
  expect(page.locator("#org-title")).to_have_text("example")
  names = page.locator("#org-rows .nk-pane-row-name").all_text_contents()
  # This Organization's Projects only, then its own teams, administrators first.
  assert names == ["checkout", "payments", "administrators"]
  assert {"verb": "create", "reef": "tenancy", "kinds": "projects", "owner": {"kind": "organization", "id": ORG}} in stand.sent("POST", "/v1/authorization/can-i")
  if size == DESK:
    # Side by side, the first Project chosen: its teams beside the chosen team's members and invitations.
    team_ready(page, CHECKOUT_TEAM)
    expect(page.locator("#org-name")).to_have_text("checkout")
    pick, panel = page.locator(".org-team-pick").bounding_box(), page.locator(".org-team").bounding_box()
    assert pick["x"] + pick["width"] <= panel["x"]
  else:
    assert page.locator("#org-one").is_hidden() or page.locator("#org-split").get_attribute("data-pane") == "list"
  baseline.assert_no_overflow(page)
  still(page)
  baseline.matches(page, name("list", size, scheme))


@pytest.mark.parametrize("size", [PHONE, DESK])
def test_a_project_shows_its_teams_their_members_and_pending_invitations_never_an_email(still_page, size):
  opened, expect = still_page
  stand = Stand()
  page = opened_on(opened, stand, size, route=f"#/organizations/{ORG}/projects/{PAY}")
  team_ready(page, PAYMENTS)
  expect(page.locator("#org-name")).to_have_text("payments")
  expect(page.locator(".org-team-pick [data-team]")).to_have_count(2)
  # Members by User name and position, the person marked; an ended access marked Expired.
  members = page.locator(".org-members [data-member]")
  expect(members).to_have_count(3)
  assert [row.locator(".nk-row-title").inner_text() for row in members.all()] == ["bruno", "carla", "dora-lima"]
  expect(page.locator(f'[data-member="{PAYMENTS}.dora-lima"] .nk-row-line')).to_have_text("tech-lead · you")
  expect(page.locator(f'[data-member="{PAYMENTS}.carla"] .nk-state')).to_have_text("Expired")
  # This team's invitations not accepted: pending and expired; the accepted one and the other team's are not here.
  rows = page.locator(".org-invitations [data-invitation]")
  assert [row.get_attribute("data-invitation") for row in rows.all()] == ["inv-1ab2cd", "inv-7qk2m4"]
  expect(page.locator('[data-invitation="inv-7qk2m4"] .nk-state')).to_have_text("Expired")
  assert "example.com" not in page.locator("#organizations").inner_text()
  # Only the team's own reads: never the instance's Members nor its Users.
  assert not any(at.startswith(("/v1/teams/members", "/v1/core/users")) for method, at, _ in stand.requests if method == "GET")
  # Another team of the Project: its own members and invitations.
  page.locator(f'.org-team-pick [data-team="{ONCALL}"]').click()
  team_ready(page, ONCALL)
  assert [row.get_attribute("data-invitation") for row in page.locator(".org-invitations [data-invitation]").all()] == ["inv-3oc4ll"]
  page.locator(f'.org-team-pick [data-team="{PAYMENTS}"]').click()
  team_ready(page, PAYMENTS)
  baseline.assert_no_overflow(page)
  still(page)
  baseline.matches(page, name("project", size))


def in_pane(stop, box):
  return box["x"] <= stop["x"] < box["x"] + box["width"] and box["y"] <= stop["y"] < box["y"] + box["height"]


def test_on_the_narrowest_desktop_the_list_sits_beside_the_project_and_the_keyboard_reads_the_list_first(still_page):
  """#2894: at 1280 px the Organization's Projects and teams beside the chosen Project; Tab goes through the bar, then every
  control of the list, then the Project's, each focus visible and on screen."""
  opened, expect = still_page
  page = opened_on(opened, Stand(), NARROW_DESK)
  team_ready(page, CHECKOUT_TEAM)
  expect(page.locator("#org-split")).to_have_attribute("data-panes", "two")
  listed, one = page.locator("#org-list").bounding_box(), page.locator("#org-one").bounding_box()
  assert listed["x"] + listed["width"] <= one["x"] and one["x"] + one["width"] <= NARROW_DESK[0]
  stops = baseline.tabbed(page)
  baseline.assert_focus_shows(stops)
  baseline.keys_in_order(stops, "jump-text", "org-refresh", "button kind=project", "button kind=team", "org-close", f"button team={CHECKOUT_TEAM}")
  # The list's controls, then the Project's: no stop of the list after the first of the item.
  panes = ["list" if in_pane(stop, listed) else "one" for stop in stops if in_pane(stop, listed) or in_pane(stop, one)]
  assert panes == sorted(panes), panes
  baseline.assert_no_overflow(page)
  still(page)
  baseline.matches(page, name("list", NARROW_DESK))


def test_on_the_narrowest_desktop_a_project_s_teams_sit_beside_members_and_invitations_and_the_keyboard_reads_them_in_order(still_page):
  """#2894: at 1280 px the Project's teams beside the chosen team's members and pending invitations; Tab goes through the
  teams, then the members' menus, then the invitations', each focus visible."""
  opened, expect = still_page
  page = opened_on(opened, Stand(), NARROW_DESK, route=f"#/organizations/{ORG}/projects/{PAY}")
  team_ready(page, PAYMENTS)
  pick, members, invitations = (page.locator(selector).bounding_box() for selector in (".org-team-pick", ".org-members", ".org-invitations"))
  assert pick["x"] + pick["width"] <= members["x"] and pick["x"] + pick["width"] <= invitations["x"]
  assert members["x"] + members["width"] <= NARROW_DESK[0]
  stops = baseline.tabbed(page)
  baseline.assert_focus_shows(stops)
  baseline.keys_in_order(stops, f"button team={PAYMENTS}", f"button team={ONCALL}")
  chips = [index for index, stop in enumerate(stops) if stop["key"].startswith("button team=")]
  inside = lambda box: [index for index, stop in enumerate(stops) if in_pane(stop, box)]
  assert inside(members) and inside(invitations)
  assert max(chips) < min(inside(members)) and max(inside(members)) < min(inside(invitations))
  baseline.assert_no_overflow(page)
  still(page)
  baseline.matches(page, name("project", NARROW_DESK))


def test_on_a_phone_a_tap_opens_the_project_and_the_back_arrow_the_list(still_page):
  opened, expect = still_page
  stand = Stand()
  page = opened_on(opened, stand, PHONE)
  page.locator(f'#org-rows [data-id="{PAY}"]').click()
  team_ready(page, PAYMENTS)
  expect(page.locator("#org-split")).to_have_attribute("data-pane", "item")
  page.locator("#app-back").click()
  expect(page.locator("#org-split")).to_have_attribute("data-pane", "list")
  # An Organization's own team: the same panel.
  page.locator(f'#org-rows [data-id="{ADMINS}"]').click()
  team_ready(page, ADMINS)
  expect(page.locator("#org-name")).to_have_text("administrators")


def test_invite_sends_the_clis_body_and_shows_the_link_once_with_its_qr_code_on_a_desktop(still_page):
  opened, expect = still_page
  stand = Stand()
  page = opened_on(opened, stand, DESK, route=f"#/organizations/{ORG}/projects/{PAY}")
  team_ready(page, PAYMENTS)
  page.locator("#shell-fab").click()
  page.locator('#shell-fab-items [data-id="invite"]').click()
  sheet = page.locator(".nk-sheet")
  sheet.locator('input[name="position"]').fill("developer")
  expect(sheet.locator(".nk-term")).to_contain_text(f"nereus invitation create --team {PAYMENTS} --position developer")
  sheet.locator('[data-act="ok"]').click()
  link = f"https://portal.example.com/invitations/accept#{TOKENS[0]}"
  expect(page.locator(".org-link-text")).to_have_text(link)
  assert stand.sent("POST", "/v1/authentication/invitations") == [{"spec": {"team": PAYMENTS, "position": "developer"}}]
  # The lists read again: the new one is pending.
  expect(page.locator(".org-invitations [data-invitation]")).to_have_count(3)
  qr = page.locator(".org-link .org-qr")
  expect(qr).to_be_visible()
  assert qr.get_attribute("src").startswith("data:image/svg+xml,")
  page.locator('.org-link [data-role="copy"]').click()
  until(page, "() => window.__copied.length === 1")
  assert page.evaluate("window.__copied") == [link]
  # The token only in the link's fragment: never in the page's address nor in a request's path.
  assert TOKENS[0] not in page.url and all(TOKENS[0] not in at for _, at, _ in stand.requests)


def test_an_administrators_invite_refused_for_its_open_link_shows_the_apis_message(still_page):
  opened, expect = still_page
  stand = Stand()
  message = "an invitation into the administrators team of an Organization needs --domain or --access-expires: an open link there would make anyone who opens it an administrator. Add one, such as --domain example.com"
  stand.answers[("POST", "/v1/authentication/invitations")] = (400, {"error": {"code": "Invalid", "message": message}})
  page = opened_on(opened, stand, DESK, route=f"#/organizations/{ORG}/teams/{ADMINS}")
  team_ready(page, ADMINS)
  page.locator("#shell-fab").click()
  page.locator('#shell-fab-items [data-id="invite"]').click()
  sheet = page.locator(".nk-sheet")
  expect(sheet.locator(".nk-notice")).to_have_text("An administrators team needs a domain or an access that expires.")
  sheet.locator('input[name="position"]').fill("developer")
  sheet.locator('[data-act="ok"]').click()
  # A 400 keeps the sheet's place: it opens again with what was typed and the API's message in it, none in the panel.
  expect(page.locator(".nk-sheet .org-refusal")).to_have_text(message)
  expect(page.locator('.nk-sheet input[name="position"]')).to_have_value("developer")
  assert page.locator(".org-notice").count() == 0 and page.locator(".org-link").count() == 0
  # With a domain, it goes.
  del stand.answers[("POST", "/v1/authentication/invitations")]
  page.locator('.nk-sheet input[name="domain"]').fill("example.com")
  page.locator('.nk-sheet [data-act="ok"]').click()
  expect(page.locator(".org-link")).to_have_count(1)
  assert stand.sent("POST", "/v1/authentication/invitations")[-1] == {"spec": {"team": ADMINS, "position": "developer", "domain": "example.com"}}
  assert page.locator(".org-notice").count() == 0 and page.locator(".nk-sheet").count() == 0
  # A link is dismissed from the screen: gone from the page and from its memory.
  page.locator('.org-link [data-role="dismiss"]').click()
  expect(page.locator(".org-link")).to_have_count(0)
  expect(page.locator(".org-links")).to_have_count(0)


def test_resend_makes_a_new_link_for_an_expired_invitation(still_page):
  opened, expect = still_page
  stand = Stand()
  page = opened_on(opened, stand, PHONE, route=f"#/organizations/{ORG}/projects/{PAY}", share=True)
  team_ready(page, PAYMENTS)
  row_menu(page, page.locator('[data-invitation="inv-7qk2m4"]'), "Resend")
  link = f"https://portal.example.com/invitations/accept#{TOKENS[0]}"
  expect(page.locator(".org-link-text")).to_have_text(link)
  assert stand.sent("PUT", "/v1/authentication/invitations/inv-7qk2m4") == [{"spec": {}}]
  expect(page.locator('[data-invitation="inv-7qk2m4"] .nk-state')).to_have_text("Pending")
  expect(page.locator(".nk-snack-text")).to_have_text("New link made: the old one no longer works")
  page.locator(".nk-snack-close").click()
  page.locator('.org-link [data-role="share"]').click()
  until(page, "() => window.__shared.length === 1")
  assert page.evaluate("window.__shared")[0]["url"] == link


@pytest.mark.parametrize("size", [PHONE, DESK])
def test_revoke_asks_first_a_cancel_changes_nothing_and_a_yes_deletes_it(still_page, size):
  opened, expect = still_page
  stand = Stand()
  page = opened_on(opened, stand, size, route=f"#/organizations/{ORG}/projects/{PAY}")
  team_ready(page, PAYMENTS)
  row_menu(page, page.locator('[data-invitation="inv-1ab2cd"]'), "Revoke")
  dialog = page.locator(".nk-dialog")
  expect(dialog.locator(".nk-dialog-title")).to_have_text("Revoke inv-1ab2cd?")
  expect(dialog.locator(".nk-term")).to_contain_text("nereus invitation delete inv-1ab2cd")
  still(page)
  baseline.matches(page, name("confirm", size))
  dialog.locator('[data-act="cancel"]').click()
  expect(dialog).to_have_count(0)
  assert stand.sent("DELETE", "/v1/authentication/invitations/inv-1ab2cd") == []
  reads = len(stand.got("/v1/authentication/invitations"))
  row_menu(page, page.locator('[data-invitation="inv-1ab2cd"]'), "Revoke")
  page.locator('.nk-dialog [data-act="ok"]').click()
  expect(page.locator('[data-invitation="inv-1ab2cd"]')).to_have_count(0)
  assert len(stand.sent("DELETE", "/v1/authentication/invitations/inv-1ab2cd")) == 1
  assert len(stand.got("/v1/authentication/invitations")) > reads


@pytest.mark.parametrize("refusal", [FORBIDDEN, (409, {"error": {"code": "Refused", "message": "teams/members/team-bbbbbbbbbb.bruno: refused. Nothing was changed."}})])
def test_a_refused_remove_shows_the_apis_message_and_keeps_the_member(still_page, refusal):
  opened, expect = still_page
  stand = Stand()
  stand.answers[("DELETE", f"/v1/teams/members/{PAYMENTS}.bruno")] = refusal
  page = opened_on(opened, stand, DESK, route=f"#/organizations/{ORG}/projects/{PAY}")
  team_ready(page, PAYMENTS)
  row_menu(page, page.locator(f'[data-member="{PAYMENTS}.bruno"]'), "Remove")
  expect(page.locator(".nk-dialog-title")).to_have_text("Remove bruno?")
  expect(page.locator(".nk-dialog .nk-term")).to_contain_text(f"nereus teams member delete bruno --team {PAYMENTS}")
  page.locator('.nk-dialog [data-act="ok"]').click()
  expect(page.locator(".org-notice")).to_have_text(refusal[1]["error"]["message"])
  expect(page.locator(f'[data-member="{PAYMENTS}.bruno"]')).to_have_count(1)
  # Then the API allows it: the member goes once the lists are read again.
  del stand.answers[("DELETE", f"/v1/teams/members/{PAYMENTS}.bruno")]
  row_menu(page, page.locator(f'[data-member="{PAYMENTS}.bruno"]'), "Remove")
  page.locator('.nk-dialog [data-act="ok"]').click()
  expect(page.locator(f'[data-member="{PAYMENTS}.bruno"]')).to_have_count(0)
  assert page.locator(".org-notice").count() == 0
  assert len(stand.sent("DELETE", f"/v1/teams/members/{PAYMENTS}.bruno")) == 2


@pytest.mark.parametrize("size", [PHONE, DESK])
def test_the_last_administrator_who_leaves_is_refused_in_the_apis_words(still_page, size):
  opened, expect = still_page
  stand = Stand()
  stand.answers[("DELETE", f"/v1/teams/teams/{ADMINS}/membership")] = LAST
  page = opened_on(opened, stand, size, route=f"#/organizations/{ORG}/teams/{ADMINS}")
  team_ready(page, ADMINS)
  row_menu(page, page.locator(f'[data-member="{ADMINS}.dora-lima"]'), "Leave")
  expect(page.locator(".nk-dialog .nk-term")).to_contain_text(f"nereus teams leave {ADMINS}")
  page.locator('.nk-dialog [data-act="ok"]').click()
  expect(page.locator(".org-notice")).to_contain_text("dora-lima is the last administrator of organization/example")
  expect(page.locator(f'[data-member="{ADMINS}.dora-lima"]')).to_have_count(1)
  assert stand.sent("DELETE", f"/v1/teams/teams/{ADMINS}/membership") == [None]
  baseline.assert_no_overflow(page)
  still(page)
  baseline.matches(page, name("refusal", size))


def test_leave_from_a_team_one_does_not_lead_needs_no_can_i_and_reads_the_lists_again(still_page):
  opened, expect = still_page
  stand = Stand(can={})
  stand.members[ONCALL].append(member(ONCALL, "dora-lima"))
  page = opened_on(opened, stand, DESK, route=f"#/organizations/{ORG}/projects/{PAY}/{ONCALL}")
  team_ready(page, ONCALL)
  # Not its lead, no administrator: no action on anyone else, no Invite; Leave on the person's own Member.
  assert page.locator(f'[data-member="{ONCALL}.bruno"] .org-more').count() == 0
  assert page.locator('[data-invitation="inv-3oc4ll"] .org-more').count() == 0
  assert page.locator("#shell-fab-zone").is_hidden()
  row_menu(page, page.locator(f'[data-member="{ONCALL}.dora-lima"]'), "Leave")
  page.locator('.nk-dialog [data-act="ok"]').click()
  expect(page.locator(f'[data-member="{ONCALL}.dora-lima"]')).to_have_count(0)
  assert stand.sent("DELETE", f"/v1/teams/teams/{ONCALL}/membership") == [None]


@pytest.mark.parametrize("can", [
  (200, {"allowed": True, "bindings": [{"name": "payments-team-lead", "role": "team-lead"}]}),
  (200, {"allowed": True}),
  (503, {"error": {"code": "Unavailable", "message": "the authorization reef is down"}}),
])
def test_the_actions_hide_on_any_other_answer_of_can_i_failing_closed(still_page, can):
  opened, expect = still_page
  stand = Stand(can={("members", PAY): can, ("projects", ORG): can})
  page = opened_on(opened, stand, DESK, route=f"#/organizations/{ORG}/projects/{PAY}/{ONCALL}")
  team_ready(page, ONCALL)
  assert page.locator(".org-team .org-more").count() == 0
  # Neither Invite nor New Project (that one needs allowed: true alone, which a refusal or a 503 is not).
  if can[0] != 200:
    assert page.locator("#shell-fab-zone").is_hidden()
  else:
    expect(page.locator("#shell-fab-label")).to_have_text("New Project")


def test_the_tech_lead_manages_the_team_without_any_role(still_page):
  opened, expect = still_page
  stand = Stand(can={})
  page = opened_on(opened, stand, DESK, route=f"#/organizations/{ORG}/projects/{PAY}")
  team_ready(page, PAYMENTS)
  expect(page.locator(f'[data-member="{PAYMENTS}.bruno"] .org-more')).to_have_count(1)
  expect(page.locator('[data-invitation="inv-1ab2cd"] .org-more')).to_have_count(1)
  expect(page.locator("#shell-fab-label")).to_have_text("Invite")


def test_new_project_sends_the_clis_body_and_opens_it_once_the_list_is_read_again(still_page):
  opened, expect = still_page
  stand = Stand()
  page = opened_on(opened, stand, DESK)
  team_ready(page, CHECKOUT_TEAM)
  page.locator("#shell-fab").click()
  page.locator('#shell-fab-items [data-id="project"]').click()
  sheet = page.locator(".nk-sheet")
  sheet.locator('input[name="name"]').fill("Bad Name")
  sheet.locator('[data-act="ok"]').click()
  expect(sheet.locator(".nk-field-error")).to_contain_text("lowercase letters")
  assert stand.sent("POST", "/v1/tenancy/projects") == []
  sheet.locator('input[name="name"]').fill("ledger")
  expect(sheet.locator(".nk-term")).to_contain_text(f"nereus proj create ledger --parent organization/{ORG}")
  sheet.locator('[data-act="ok"]').click()
  expect(page.locator("#org-name")).to_have_text("ledger")
  assert stand.sent("POST", "/v1/tenancy/projects") == [{"name": "ledger", "spec": {"parent": {"kind": "Organization", "id": ORG}}}]
  assert page.url.endswith(f"#/organizations/{ORG}/projects/prj-5c5c5c5c5c")


def test_no_new_project_when_can_i_says_no(still_page):
  opened, expect = still_page
  stand = Stand(can={("projects", ORG): (200, {"allowed": False})})
  page = opened_on(opened, stand, DESK, route=f"#/organizations/{ORG}/teams/{ADMINS}")
  team_ready(page, ADMINS)
  assert page.locator("#shell-fab-zone").is_hidden()


def test_a_remove_in_flight_makes_one_call_and_its_menu_waits(still_page):
  opened, expect = still_page
  stand = Stand()
  release = stand.hold("DELETE", f"/v1/teams/members/{PAYMENTS}.bruno")
  page = opened_on(opened, stand, DESK, route=f"#/organizations/{ORG}/projects/{PAY}")
  team_ready(page, PAYMENTS)
  row_menu(page, page.locator(f'[data-member="{PAYMENTS}.bruno"]'), "Remove")
  page.locator('.nk-dialog [data-act="ok"]').click()
  expect(page.locator(f'[data-member="{PAYMENTS}.bruno"] .org-more')).to_be_disabled()
  page.locator(f'[data-member="{PAYMENTS}.bruno"] .org-more').click(force=True)
  page.wait_for_timeout(300)
  assert page.locator(".nk-menu").count() == 0
  assert len(stand.sent("DELETE", f"/v1/teams/members/{PAYMENTS}.bruno")) == 1
  release.set()
  expect(page.locator(f'[data-member="{PAYMENTS}.bruno"]')).to_have_count(0)


def test_with_no_organization_in_me_there_is_no_destination(still_page):
  opened, expect = still_page
  stand = Stand(me={key: value for key, value in ME.items() if key != "organizations"})
  page = opened(stand, PHONE, "light", NOW)
  page.locator("#tabs:not([hidden])").wait_for()
  assert page.locator('#tabs [data-tab="organizations"]').count() == 0
  assert stand.got("/v1/tenancy/projects") == []


def test_the_language_pill_redraws_the_screen(still_page):
  opened, expect = still_page
  page = opened_on(opened, Stand(), DESK, route=f"#/organizations/{ORG}/projects/{PAY}")
  team_ready(page, PAYMENTS)
  page.locator('[data-language="pt-BR"]').first.dispatch_event("click")
  expect(page.locator(".org-invitations .nk-card-title")).to_have_text("Convites pendentes · 2")
  expect(page.locator('#tabs [data-tab="organizations"] .label')).to_have_text("Organizações")


def until(page, check, tries=50):
  """Polls a check in the page (wait_for_function evaluates a string, which the portal's CSP refuses)."""
  for _ in range(tries):
    if page.evaluate(check):
      return
    page.wait_for_timeout(100)
  pytest.fail(f"never true: {check}")


def test_a_load_a_newer_one_overtook_never_puts_old_lists_back(still_page):
  opened, expect = still_page
  stand = Stand()
  page = opened_on(opened, stand, DESK, route=f"#/organizations/{ORG}/projects/{PAY}")
  team_ready(page, PAYMENTS)
  reads = len(stand.got(f"/v1/teams/teams/{PAYMENTS}"))
  # A read of the lists is under way, held on its team's members, when an invitation is revoked and the lists are read again.
  release = stand.hold_once("GET", f"/v1/teams/teams/{PAYMENTS}")
  page.locator("#org-refresh").click()
  until(page, "() => true")
  for _ in range(50):
    if len(stand.got(f"/v1/teams/teams/{PAYMENTS}")) > reads:
      break
    page.wait_for_timeout(100)
  row_menu(page, page.locator('[data-invitation="inv-1ab2cd"]'), "Revoke")
  page.locator('.nk-dialog [data-act="ok"]').click()
  expect(page.locator('[data-invitation="inv-1ab2cd"]')).to_have_count(0)
  release.set()
  page.wait_for_timeout(500)
  # Drawn again (another team and back): the revoked invitation is not listed.
  page.locator(f'.org-team-pick [data-team="{ONCALL}"]').click()
  team_ready(page, ONCALL)
  page.locator(f'.org-team-pick [data-team="{PAYMENTS}"]').click()
  team_ready(page, PAYMENTS)
  assert [row.get_attribute("data-invitation") for row in page.locator(".org-invitations [data-invitation]").all()] == ["inv-7qk2m4"]


def test_a_failed_read_of_the_invitations_says_so_instead_of_none_pending(still_page):
  opened, expect = still_page
  stand = Stand()
  message = "authentication/invitations: the authentication reef is not installed."
  stand.reads["/v1/authentication/invitations"] = (503, {"error": {"code": "ReefMissing", "message": message}})
  page = opened_on(opened, stand, DESK, route=f"#/organizations/{ORG}/projects/{PAY}")
  team_ready(page, PAYMENTS)
  expect(page.locator(".org-invitations-refusal")).to_have_text(message)
  assert "No pending invitation" not in page.locator(".org-invitations").inner_text()


def test_a_write_with_no_answer_reads_the_lists_again_and_says_so(still_page):
  opened, expect = still_page
  stand = Stand()
  path = f"/v1/teams/members/{PAYMENTS}.bruno"
  stand.dropped.add(("DELETE", path))
  page = opened_on(opened, stand, DESK, route=f"#/organizations/{ORG}/projects/{PAY}")
  team_ready(page, PAYMENTS)
  row_menu(page, page.locator(f'[data-member="{PAYMENTS}.bruno"]'), "Remove")
  page.locator('.nk-dialog [data-act="ok"]').click()
  # The API applied it though the call never came back: the member is gone from the read again, and the notice stays.
  expect(page.locator(f'[data-member="{PAYMENTS}.bruno"]')).to_have_count(0)
  expect(page.locator(".org-notice")).to_contain_text("could not be reached")


def test_a_row_stays_busy_until_the_lists_are_read_again(still_page):
  opened, expect = still_page
  stand = Stand()
  page = opened_on(opened, stand, DESK, route=f"#/organizations/{ORG}/projects/{PAY}")
  team_ready(page, PAYMENTS)
  read = stand.hold_once("GET", f"/v1/teams/teams/{PAYMENTS}")
  row_menu(page, page.locator(f'[data-member="{PAYMENTS}.bruno"]'), "Remove")
  page.locator('.nk-dialog [data-act="ok"]').click()
  for _ in range(50):
    if len(stand.sent("DELETE", f"/v1/teams/members/{PAYMENTS}.bruno")) == 1 and not stand.once:
      break
    page.wait_for_timeout(100)
  # The write is done and the re-read is held: the removed row is still listed, and not clickable.
  expect(page.locator(f'[data-member="{PAYMENTS}.bruno"] .org-more')).to_be_disabled()
  read.set()
  expect(page.locator(f'[data-member="{PAYMENTS}.bruno"]')).to_have_count(0)


def test_a_read_that_comes_whole_clears_the_old_notice(still_page):
  opened, expect = still_page
  stand = Stand()
  stand.answers[("DELETE", f"/v1/teams/members/{PAYMENTS}.bruno")] = FORBIDDEN
  page = opened_on(opened, stand, DESK, route=f"#/organizations/{ORG}/projects/{PAY}")
  team_ready(page, PAYMENTS)
  row_menu(page, page.locator(f'[data-member="{PAYMENTS}.bruno"]'), "Remove")
  page.locator('.nk-dialog [data-act="ok"]').click()
  expect(page.locator(".org-notice")).to_have_count(1)
  page.locator("#org-refresh").click()
  expect(page.locator(".org-notice")).to_have_count(0)


def test_new_project_goes_to_the_organization_it_was_opened_for_and_names_it(still_page):
  opened, expect = still_page
  stand = Stand(me={**ME, "organizations": [*ME["organizations"], {"id": OTHER, "name": "other", "teams": []}]})
  page = opened_on(opened, stand, DESK)
  team_ready(page, CHECKOUT_TEAM)
  page.locator("#shell-fab").click()
  page.locator('#shell-fab-items [data-id="project"]').click()
  sheet = page.locator(".nk-sheet")
  expect(sheet.locator(".nk-sheet-title")).to_have_text("New Project in example")
  sheet.locator('input[name="name"]').fill("ledger")
  # The route changes to another Organization while the sheet is open.
  other = f"#/organizations/{OTHER}"
  page.evaluate(f"() => {{ window.location.hash = '{other}'; }}")
  page.wait_for_timeout(300)
  sheet.locator('[data-act="ok"]').click()
  until(page, "() => true")
  for _ in range(50):
    if stand.sent("POST", "/v1/tenancy/projects"):
      break
    page.wait_for_timeout(100)
  assert stand.sent("POST", "/v1/tenancy/projects") == [{"name": "ledger", "spec": {"parent": {"kind": "Organization", "id": ORG}}}]
  page.wait_for_timeout(500)
  assert page.url.endswith(other)


def test_leave_and_new_project_read_me_again_so_the_context_follows(still_page):
  opened, expect = still_page
  both = {**ME, "organizations": [*ME["organizations"], {"id": OTHER, "name": "other", "teams": []}]}
  stand = Stand(me=both)
  page = opened_on(opened, stand, DESK, route=f"#/organizations/{ORG}/projects/{PAY}")
  team_ready(page, PAYMENTS)
  org_part = page.locator('#context-crumb [data-kind="org"]')
  expect(org_part.locator(".context-part-arrow")).to_have_count(1)
  stand.after = lambda method, path: setattr(stand, "me", ME) if method == "DELETE" else None
  reads = len(stand.got("/v1/me"))
  row_menu(page, page.locator(f'[data-member="{PAYMENTS}.dora-lima"]'), "Leave")
  page.locator('.nk-dialog [data-act="ok"]').click()
  # One Organization left: nothing to change, so its part loses its arrow.
  expect(org_part.locator(".context-part-arrow")).to_have_count(0)
  assert len(stand.got("/v1/me")) > reads
  # A new Project reads /v1/me and the tree again, so the context's panel lists it.
  reads = len(stand.got("/v1/me"))
  page.locator("#shell-fab").click()
  page.locator('#shell-fab-items [data-id="project"]').click()
  page.locator('.nk-sheet input[name="name"]').fill("ledger")
  page.locator('.nk-sheet [data-act="ok"]').click()
  expect(page.locator("#org-name")).to_have_text("ledger")
  assert len(stand.got("/v1/me")) > reads
  panel = open_panel(page)
  expect(panel.locator(".nk-picker-list .nk-pick-title")).to_have_text(["All Projects", "checkout", "ledger", "payments"])


BOTH = {**ME, "organizations": [*ME["organizations"], {"id": OTHER, "name": "other", "teams": []}]}
# Sub-projects under payments, for the drill: payments-api (with webhooks under it) and ledger.
API, HOOKS, LEDGER = "prj-a1a1a1a1a1", "prj-b2b2b2b2b2", "prj-c3c3c3c3c3"
SUBPROJECTS = [
  {"metadata": {"name": API}, "spec": {"name": "payments-api", "parent": {"kind": "Project", "id": PAY}}},
  {"metadata": {"name": LEDGER}, "spec": {"name": "ledger", "parent": {"kind": "Project", "id": PAY}}},
  {"metadata": {"name": HOOKS}, "spec": {"name": "webhooks", "parent": {"kind": "Project", "id": API}}},
]


def environment(env, kind, owner):
  return {"metadata": {"name": env}, "spec": {"owner": {"kind": kind, "id": owner}}, "status": {"phase": "Ready", "nereid": "vcluster"}}


def tree_stand(me=BOTH):
  """The stand with sub-projects under payments and an Environment for payments, one for checkout, one for payments-api."""
  stand = Stand(me=me)
  stand.projects.extend(copy.deepcopy(SUBPROJECTS))
  stand.reads["/v1/environment/environments"] = (200, {"items": [environment("pay-dev", "Project", PAY), environment("checkout-dev", "Project", CHECKOUT), environment("api-dev", "Project", API)]})
  stand.reads["/v1/environment/workloads"] = (200, {"items": []})
  return stand


# True once the bar's breadcrumb fits: the path's title, then every part of the breadcrumb, each after the title, before
# the avatar when it shows and inside the window, each a 44 px target, and no sideways scroll. On a phone (#3306) the
# breadcrumb is one button after the menu and before the search, its two lines whole (no ellipsis), the title out of the bar.
CRUMB_FITS = """(width) => {
  const crumb = document.getElementById("context-crumb");
  if (crumb.hasAttribute("data-stack")) {
    const [button, ...more] = crumb.querySelectorAll(".context-part");
    const box = button.getBoundingClientRect();
    // What sits before it: the menu (a drawer's) or the back arrow, whichever shows, else the bar's own start.
    const lead = ["menu", "app-back"].map((id) => document.getElementById(id)).find((el) => el.checkVisibility());
    const start = lead ? lead.getBoundingClientRect().right : document.getElementById("app-bar").getBoundingClientRect().left;
    const search = document.getElementById("jump-open").getBoundingClientRect();
    const avatar = document.getElementById("avatar").getBoundingClientRect();
    const whole = [...button.querySelectorAll(".context-part-above, .context-part-name")].every((el) => el.scrollWidth <= el.clientWidth);
    return !more.length && whole && box.left >= start - 1 && box.right <= search.left + 1 && search.right <= avatar.left + 1
      && avatar.right <= width && box.width >= 44 && box.height >= 44 && document.getElementById("app-title").getBoundingClientRect().width <= 1
      && document.scrollingElement.scrollWidth <= width;
  }
  const nav = crumb.getBoundingClientRect();
  const title = document.getElementById("app-title").getBoundingClientRect();
  const avatar = document.getElementById("avatar");
  const end = avatar.checkVisibility() ? Math.min(width, avatar.getBoundingClientRect().left) : width;
  const parts = [...document.querySelectorAll("#context-crumb .context-part")].map((el) => el.getBoundingClientRect());
  // A pixel of room for the sub-pixel widths the flex layout gives.
  return parts.length > 1 && title.width > 0 && title.right <= nav.left + 1 && document.scrollingElement.scrollWidth <= width
    && parts.every((box) => box.left >= nav.left - 1 && box.right <= end + 1 && box.width >= 44 && box.height >= 44);
}"""

# True once every button of the panel is a 44 px target and nothing scrolls sideways.
PANEL_FITS = """(width) => document.scrollingElement.scrollWidth <= width
  && [...document.querySelectorAll("#context-panel button")].filter((el) => el.getClientRects().length)
    .every((el) => el.getBoundingClientRect().width >= 44 && el.getBoundingClientRect().height >= 44)"""


def crumb_fits(page, size):
  page.wait_for_function(CRUMB_FITS, arg=size[0])


def targets_fit(page):
  page.wait_for_function(PANEL_FITS, arg=page.viewport_size["width"])


def stored(page, key, value):
  """Waits until localStorage holds the value under the key (JSON compared for an object)."""
  page.wait_for_function("([key, want]) => { const v = window.localStorage.getItem(key); try { return JSON.stringify(JSON.parse(v)) === JSON.stringify(want); } catch { return v === want; } }", arg=[key, value])


def open_panel(page):
  page.locator('#context-crumb .context-part[aria-current="true"]').click()
  page.locator("#context-panel").wait_for()
  return page.locator("#context-panel")


@pytest.mark.parametrize("size", [PHONE, DESK])
def test_a_person_in_two_organizations_switches_from_the_context_panel(still_page, size):
  opened, expect = still_page
  stand = Stand(me=BOTH)
  page = opened_on(opened, stand, size)
  crumb = page.locator("#context-crumb")
  # The bar names the current Organization, the first of /v1/me, and All Projects, before the avatar; no chips on the screen.
  expect(crumb).to_be_visible()
  # A desktop's breadcrumb has a part for the Organization; a phone's one button names it above All Projects (#3306).
  org_part = crumb.locator('[data-kind="org"]' if size == DESK else '[data-kind="all"]')
  org_name = org_part.locator(".context-part-name" if size == DESK else ".context-part-above")
  expect(org_name).to_have_text("example")
  expect(org_part).to_have_attribute("aria-label", "Organization: example" if size == DESK else "Context: example / All Projects")
  expect(org_part).to_have_attribute("aria-haspopup", "dialog")
  expect(crumb.locator('[aria-current="true"] .context-part-name')).to_have_text("All Projects")
  expect(page.locator("#org-list [data-org]")).to_have_count(0)
  crumb_fits(page, size)
  still(page)
  baseline.matches(page, name("context", size))
  # The panel: the Organization's line has Change, which lists every Organization in /v1/me's order, the current checked.
  org_part.click()
  panel = page.locator("#context-panel")
  expect(panel).to_be_visible()
  expect(org_part).to_have_attribute("aria-expanded", "true")
  expect(panel.locator(".nk-picker-org-trail")).to_have_text("Change")
  panel.locator(".nk-picker-org").click()
  orgs_found = panel.locator(".nk-picker-orgs .nk-pick-choose")
  expect(orgs_found).to_have_count(2)
  expect(orgs_found.locator(".nk-pick-title")).to_have_text(["example", "other"])
  expect(orgs_found.nth(0)).to_have_attribute("aria-checked", "true")
  expect(orgs_found.nth(1)).to_have_attribute("aria-checked", "false")
  targets_fit(page)
  # Picking the current one only folds the list.
  orgs_found.nth(0).click()
  expect(orgs_found).to_have_count(0)
  expect(panel).to_be_visible()
  assert page.url.endswith(f"#/organizations/{ORG}")
  # Picking the other opens its screen, its own Projects, and keeps it in this browser.
  panel.locator(".nk-picker-org").click()
  orgs_found.nth(1).click()
  expect(panel).to_have_count(0)
  page.locator("#org-title", has_text="other").wait_for()
  assert page.url.endswith(f"#/organizations/{OTHER}")
  page.locator("#org-rows .nk-pane-row-name", has_text="elsewhere").wait_for()
  expect(page.locator("#org-rows .nk-pane-row-name")).to_have_text(["elsewhere", "administrators"])
  expect(org_name).to_have_text("other")
  stored(page, "nereus.organization", OTHER)


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("size", [PHONE, DESK])
def test_the_context_panel_drills_into_a_project_and_keeps_the_one_picked(still_page, size, scheme):
  """#3292: the panel from the breadcrumb, a bottom sheet on a phone and a popover under the breadcrumb on a desktop: the
  Organization, the search, the recent Projects and the tree; the opened Project first, "this Project · N sub-projects",
  a line under it. Its baseline (the bar with the panel open) at 390 x 844 and 1440 x 900, light and dark."""
  opened, expect = still_page
  stand = tree_stand()
  page = opened_on(opened, stand, size, scheme=scheme)
  panel = open_panel(page)
  # At the roots: All Projects, checked, then the Organization's Projects; payments opens, checkout has none under it.
  rows = panel.locator(".nk-picker-list .nk-pick-choose")
  expect(rows.locator(".nk-pick-title")).to_have_text(["All Projects", "checkout", "payments"])
  expect(rows.nth(0)).to_have_attribute("aria-checked", "true")
  expect(panel.locator(".nk-pick-drill")).to_have_count(1)
  expect(panel.locator(".nk-picker-recent")).to_have_count(0)
  # Drill into payments: it is the first row, named after it, a line under it, its radio in its children's column.
  panel.locator(f'.nk-pick-drill[data-id="{PAY}"]').click()
  expect(panel.locator(".nk-picker-title")).to_have_text("payments")
  this = panel.locator(".nk-pick[data-self]")
  expect(this.locator(".nk-pick-title")).to_have_text("payments")
  expect(this.locator(".nk-pick-line")).to_have_text("this Project · 3 sub-projects")
  expect(rows.locator(".nk-pick-title")).to_have_text(["payments", "ledger", "payments-api"])
  page.wait_for_function("() => new Set([...document.querySelectorAll('#context-panel .nk-picker-list .nk-pick-radio')].map((el) => el.getBoundingClientRect().left)).size === 1")
  expect(panel.locator(f'.nk-pick-drill[data-id="{API}"]')).to_be_visible()
  expect(panel.locator(f'.nk-pick-choose[data-id="{API}"] .nk-pick-line')).to_have_text("1 sub-project")
  # A Project's tile: its two letters in a rounded square, the same for every Project.
  expect(panel.locator(f'.nk-pick-choose[data-id="{LEDGER}"] .nk-pick-tile')).to_have_text("LE")
  expect(panel.locator(".nk-pick-tile").first).to_have_css("border-radius", "8px")
  # Picking makes it the active Project: the panel closes and the breadcrumb ends with it.
  panel.locator(f'.nk-pick-choose[data-id="{API}"]').click()
  expect(panel).to_have_count(0)
  crumb = page.locator("#context-crumb")
  expect(crumb.locator('[aria-current="true"] .context-part-name')).to_have_text("payments-api")
  # A desktop shows the whole path; a phone's one button the Organization and the parent above the Project (#3306).
  if size == DESK:
    expect(crumb.locator(".context-part-name")).to_have_text(["example", "payments", "payments-api"])
  else:
    expect(crumb.locator(".context-part-above")).to_have_text("example › payments")
  stored(page, "nereus.project", {ORG: API})
  page.locator(".nk-snack-close").click()
  crumb_fits(page, size)
  # Opened again, it shows the active Project among its siblings, and the recent one as a chip, pressed.
  panel = open_panel(page)
  expect(panel.locator(".nk-picker-title")).to_have_text("payments")
  expect(panel.locator(f'.nk-pick-choose[data-id="{API}"]')).to_have_attribute("aria-checked", "true")
  expect(panel.locator(".nk-picker-recent .nk-chip")).to_have_text(["payments-api"])
  expect(panel.locator(".nk-picker-recent .nk-chip")).to_have_attribute("aria-pressed", "true")
  targets_fit(page)
  if size == DESK:
    # A popover under the breadcrumb, over no scrim.
    page.wait_for_function("() => { const box = document.getElementById('context-panel').getBoundingClientRect(); return box.top >= document.getElementById('context-crumb').getBoundingClientRect().bottom && box.width === 400; }")
  else:
    # A bottom sheet at the window's foot, the whole width.
    page.wait_for_function("(width) => { const box = document.getElementById('context-panel').getBoundingClientRect(); return box.left === 0 && box.width === width && Math.abs(box.bottom - innerHeight) <= 1; }", arg=size[0])
  page.locator("#context-find").blur()
  baseline.matches(page, name("context-panel", size, scheme))
  # The search finds by name, each with its path.
  page.locator("#context-find").fill("hook")
  expect(panel.locator(".nk-picker-title")).to_have_text("Found · 1")
  expect(panel.locator(f'.nk-pick-choose[data-id="{HOOKS}"] .nk-pick-line')).to_have_text("payments › payments-api › webhooks")
  page.keyboard.press("Escape")
  expect(panel).to_have_count(0)


def test_the_active_project_holds_across_reloads_and_the_environments_list_only_its_own(still_page):
  """#3292: the Environments whose spec.owner is exactly the active Project (ADR 0041, never a sub-project's); All
  Projects lists them all; the choice holds across a reload, and a kept id the tree no longer lists reads as All Projects."""
  opened, expect = still_page
  stand = tree_stand()
  page = opened(stand, DESK, "light", NOW, "#/environments")
  names = page.locator("#environments .nk-pane-row-name")
  expect(names).to_have_count(3)
  panel = open_panel(page)
  panel.locator(f'.nk-pick-choose[data-id="{PAY}"]').click()
  expect(names).to_have_text(["pay-dev"])
  page.reload()
  expect(page.locator('#context-crumb [aria-current="true"] .context-part-name')).to_have_text("payments")
  expect(names).to_have_text(["pay-dev"])
  # A parent in the breadcrumb makes it the active Project.
  panel = open_panel(page)
  panel.locator(f'.nk-pick-drill[data-id="{PAY}"]').click()
  panel.locator(f'.nk-pick-choose[data-id="{API}"]').click()
  expect(names).to_have_text(["api-dev"])
  page.locator(f'#context-crumb .context-part[data-kind="parent"][data-id="{PAY}"]').click()
  expect(names).to_have_text(["pay-dev"])
  # All Projects: every Environment again.
  panel = open_panel(page)
  panel.locator('.nk-pick-choose[data-id=""]').click()
  expect(names).to_have_count(3)
  stored(page, "nereus.project", {})
  # A kept id the tree no longer lists reads as All Projects.
  page.evaluate(f"window.localStorage.setItem('nereus.project', JSON.stringify({{'{ORG}': 'prj-gone000000'}}))")
  page.reload()
  expect(page.locator('#context-crumb [aria-current="true"] .context-part-name')).to_have_text("All Projects")
  expect(names).to_have_count(3)


def test_an_environment_outside_the_active_project_still_opens_and_the_search_reaches_it(still_page):
  """#3292: a link, a bookmark or Back to an Environment of another Project opens it beside the list, which stays the
  active Project's; the bar's search finds every Environment."""
  opened, expect = still_page
  stand = tree_stand()
  page = opened(stand, DESK, "light", NOW, "#/environments")
  names = page.locator("#environments .nk-pane-row-name")
  expect(names).to_have_count(3)
  panel = open_panel(page)
  panel.locator(f'.nk-pick-choose[data-id="{PAY}"]').click()
  expect(names).to_have_text(["pay-dev"])
  page.evaluate("() => { window.location.hash = '#/environments/checkout-dev'; }")
  expect(page.locator("#env-name")).to_have_text("checkout-dev")
  expect(page.locator("#env-missing")).to_be_hidden()
  expect(names).to_have_text(["pay-dev"])
  page.locator("#jump-text").fill("checkout-dev")
  expect(page.locator("#jump-list .jump-option-name", has_text="checkout-dev")).to_have_count(1)


def test_a_failed_read_of_the_tree_reads_as_all_projects_and_keeps_the_choice(still_page):
  """#3292: with GET /v1/tenancy/projects failing, the Environments are all listed and the breadcrumb says All Projects;
  the Project kept stays kept for the next read."""
  opened, expect = still_page
  stand = tree_stand()
  stand.reads["/v1/tenancy/projects"] = (500, {"error": {"code": "Internal", "message": "the tree is not readable now"}})
  page = opened(stand, DESK, "light", NOW, "#/profile/profile")
  page.locator("#profile:not([hidden])").wait_for()
  page.evaluate(f"window.localStorage.setItem('nereus.project', JSON.stringify({{'{ORG}': '{PAY}'}}))")
  page.reload()
  page.evaluate("() => { window.location.hash = '#/environments'; }")
  expect(page.locator('#context-crumb [aria-current="true"] .context-part-name')).to_have_text("All Projects")
  expect(page.locator("#environments .nk-pane-row-name")).to_have_count(3)
  stored(page, "nereus.project", {ORG: PAY})


@pytest.mark.parametrize("width", [768, 1024])
def test_a_deep_path_folds_on_a_narrow_desktop_when_it_does_not_fit(still_page, width):
  """#3292: from 600 px the whole path shows when it fits; when its parts do not fit, it folds as on a phone."""
  opened, expect = still_page
  stand = tree_stand()
  page = opened_on(opened, stand, (width, 900))
  panel = open_panel(page)
  page.locator("#context-find").fill("webhooks")
  panel.locator(f'.nk-pick-choose[data-id="{HOOKS}"]').click()
  expect(page.locator('#context-crumb [aria-current="true"] .context-part-name')).to_have_text("webhooks")
  crumb_fits(page, (width, 900))


@pytest.mark.parametrize("width", [340, 360, 390, 412])
def test_on_a_phone_the_context_is_one_button_in_two_lines_that_fits(still_page, width):
  """#3306: after the menu and before the search, the Organization small above, the active Project bold below, nothing
  cut at 340 to 412 px in both languages; a deep path shows its nearest parent after `…`; a tap opens the panel."""
  opened, expect = still_page
  stand = tree_stand()
  page = opened_on(opened, stand, (width, 844))
  crumb = page.locator("#context-crumb")
  button = crumb.locator(".context-part")
  expect(button).to_have_count(1)
  expect(button.locator(".context-part-above")).to_have_text("example")
  expect(button.locator(".context-part-name")).to_have_text("All Projects")
  crumb_fits(page, (width, 844))
  page.locator('[data-language="pt-BR"]').first.dispatch_event("click")
  expect(button.locator(".context-part-name")).to_have_text("Todos os Projects")
  crumb_fits(page, (width, 844))
  page.locator('[data-language="en"]').first.dispatch_event("click")
  panel = open_panel(page)
  page.locator("#context-find").fill("webhooks")
  panel.locator(f'.nk-pick-choose[data-id="{HOOKS}"]').click()
  expect(button.locator(".context-part-above")).to_have_text("example › … › payments-api")
  expect(button.locator(".context-part-name")).to_have_text("webhooks")
  expect(button).to_have_attribute("title", "example / payments / payments-api / webhooks")
  expect(button).to_have_attribute("aria-label", "Context: example / payments / payments-api / webhooks")
  page.locator(".nk-snack-close").click()
  crumb_fits(page, (width, 844))
  panel = open_panel(page)
  targets_fit(page)
  page.keyboard.press("Escape")
  # The keyboard follows what is seen: the context, then the search, then the avatar.
  page.wait_for_function("() => [...document.getElementById('app-bar').children].map((el) => el.id).filter((id) => ['context-crumb', 'app-search', 'avatar'].includes(id)).join() === 'context-crumb,app-search,avatar'")
  # The fullest bar: the Environments (their actions) with the drawer's menu button, in Portuguese, All Projects again.
  panel = open_panel(page)
  # Up to the roots, where All Projects is the first row.
  while panel.locator(".nk-picker-up").count():
    panel.locator(".nk-picker-up").click()
  panel.locator('.nk-pick-choose[data-id=""]').click()
  page.locator(".nk-snack-close").click()
  page.evaluate("() => { window.location.hash = '#/environments'; document.documentElement.dataset.nav = 'drawer'; document.getElementById('menu').hidden = false; }")
  page.locator("#environments:not([hidden])").wait_for()
  page.locator('[data-language="pt-BR"]').first.dispatch_event("click")
  expect(button.locator(".context-part-name")).to_have_text("Todos os Projects")
  expect(page.locator("#menu")).to_be_visible()
  crumb_fits(page, (width, 844))


def test_on_the_narrowest_desktop_the_context_is_in_the_bar_and_the_keyboard_reaches_it_before_the_account(still_page):
  """#2894: at 1280 px the bar keeps the context at its end, the path whole; Tab reaches it after the search and before
  the screen and the account at the menu's foot (the avatar is the phone's)."""
  opened, expect = still_page
  page = opened_on(opened, Stand(me=BOTH), NARROW_DESK)
  crumb = page.locator("#context-crumb")
  expect(crumb).to_be_visible()
  crumb_fits(page, NARROW_DESK)
  expect(page.locator("#avatar")).to_be_hidden()
  # The account at the menu's foot is drawn once the person is read: walk the keyboard's path only after it shows and
  # the screen has settled, or a loaded run (deck-test's workers) walks it before the foot is there.
  expect(page.locator("#menu-account")).to_be_visible()
  still(page)
  stops = baseline.tabbed(page)
  baseline.assert_focus_shows(stops)
  baseline.keys_in_order(stops, "jump-text", "button kind=org", "button kind=all", "org-refresh", "menu-account")
  crumb.locator('[data-kind="org"]').focus()
  page.keyboard.press("Enter")
  expect(page.locator("#context-panel")).to_be_visible()
  page.keyboard.press("Escape")
  expect(page.locator("#context-panel")).to_have_count(0)
  # The focus goes back to the part that opened the panel, though the breadcrumb was drawn again.
  expect(crumb.locator('[data-kind="org"]')).to_be_focused()
  crumb.locator('[data-kind="all"]').focus()
  page.keyboard.press("Enter")
  page.keyboard.press("Escape")
  expect(crumb.locator('[data-kind="all"]')).to_be_focused()
  still(page)
  baseline.matches(page, name("context", NARROW_DESK))


def test_the_current_organization_follows_the_route_and_holds_on_other_screens(still_page):
  opened, expect = still_page
  stand = Stand(me=BOTH)
  # A link to an Organization makes it current.
  page = opened_on(opened, stand, DESK, route=f"#/organizations/{OTHER}")
  org_name = page.locator('#context-crumb [data-kind="org"] .context-part-name')
  expect(org_name).to_have_text("other")
  # Elsewhere it stays the last one chosen.
  page.evaluate("() => { window.location.hash = '#/profile/profile'; }")
  page.locator("#profile:not([hidden])").wait_for()
  expect(org_name).to_have_text("other")
  # The destination with no Organization opens the current one, not the first.
  page.evaluate("() => { window.location.hash = '#/organizations'; }")
  page.locator("#org-title", has_text="other").wait_for()
  assert page.url.endswith(f"#/organizations/{OTHER}")
  # A pick from another screen opens the Organization's screen.
  page.evaluate("() => { window.location.hash = '#/profile/profile'; }")
  page.locator("#profile:not([hidden])").wait_for()
  panel = open_panel(page)
  panel.locator(".nk-picker-org").click()
  panel.locator(".nk-picker-orgs .nk-pick-choose", has_text="example").click()
  page.locator("#org-title", has_text="example").wait_for()
  assert page.url.endswith(f"#/organizations/{ORG}")


def test_a_kept_organization_the_person_left_gives_way_to_the_first(still_page):
  opened, expect = still_page
  stand = Stand(me=BOTH)
  page = opened(stand, DESK, "light", NOW, "#/profile/profile")
  page.locator("#profile:not([hidden])").wait_for()
  page.evaluate("() => { window.localStorage.setItem('nereus.organization', 'org-gone000000'); window.location.hash = '#/organizations'; }")
  page.locator("#org-title", has_text="example").wait_for()
  assert page.url.endswith(f"#/organizations/{ORG}")
  expect(page.locator('#context-crumb [data-kind="org"] .context-part-name')).to_have_text("example")
  stored(page, "nereus.organization", ORG)


def test_a_person_in_one_organization_has_nothing_to_change(still_page):
  opened, expect = still_page
  page = opened_on(opened, Stand(), PHONE)
  crumb = page.locator("#context-crumb")
  expect(crumb).to_be_visible()
  expect(crumb.locator(".context-part-arrow")).to_have_count(1)
  panel = open_panel(page)
  # The Organization's line is no button: there is no other to pick.
  expect(panel.locator("div.nk-picker-org")).to_have_count(1)
  expect(panel.locator(".nk-picker-org-trail")).to_have_count(0)
  page.keyboard.press("Escape")
  page.locator('[data-language="pt-BR"]').first.dispatch_event("click")
  expect(crumb.locator('[aria-current="true"] .context-part-name')).to_have_text("Todos os Projects")


def test_a_link_to_an_organization_the_person_is_not_in_opens_the_current_one(still_page):
  opened, expect = still_page
  page = opened_on(opened, Stand(me=BOTH), DESK, route="#/organizations/org-gone000000")
  # The screen shows the Organization the bar names, and picking the other one works.
  page.locator("#org-title", has_text="example").wait_for()
  assert page.url.endswith(f"#/organizations/{ORG}")
  expect(page.locator('#context-crumb [data-kind="org"] .context-part-name')).to_have_text("example")
  panel = open_panel(page)
  panel.locator(".nk-picker-org").click()
  panel.locator(".nk-picker-orgs .nk-pick-choose", has_text="other").click()
  page.locator("#org-title", has_text="other").wait_for()
  assert page.url.endswith(f"#/organizations/{OTHER}")
