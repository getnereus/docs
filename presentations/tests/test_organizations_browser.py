"""The Organization and Project screens (#2892, spec 0017 "The PWA, phone and desktop", "Removing and leaving") in the real
portal (index.html, app.js, organizations.js, kit.css, app.css) on a stand-in API: the Organizations destination from
/v1/me with its tabs Projects, Teams and Admin access (#3259), the Organization's tree of Projects (folding, Collapse all,
the filter that keeps the ancestors dimmed, Sort, the list's edge and the detail folded away, kept on the device), a
Project's detail (the Environments that serve it exactly, its sub-projects, New environment with it chosen, its URL kept
by a reload, one pane under 748 px), the Organization's own teams, a Project's teams with each team's members and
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
  stand = org_stand()
  page = opened_on(opened, stand, size, scheme=scheme)
  # The destination opens the person's Organization, from /v1/me.
  assert page.url.endswith(f"#/organizations/{ORG}")
  expect(page.locator('#tabs [data-tab="organizations"]')).to_have_attribute("aria-current", "page")
  expect(page.locator("#org-title")).to_have_text("example")
  names = page.locator("#org-rows .nk-pane-row-name").all_text_contents()
  # The Projects tab (#3259): this Organization's tree of Projects only; its own teams are on the Teams tab.
  assert names == TREE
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
  stand = org_stand()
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
  # The screen's tabs (#3259), the list's head (refresh, the filter), its rows, the edge, then the Project's.
  baseline.keys_in_order(stops, "jump-open", "org-refresh", "org-filter", "button kind=project", "org-edge", "org-hide", "org-close", f"button team={CHECKOUT_TEAM}")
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
  # An Organization's own team, on the Teams tab (#3259): the same panel.
  page.locator('#reef-tabs [data-own="teams"]').click()
  page.locator(f'#org-rows [data-id="{ADMINS}"]').click()
  team_ready(page, ADMINS)
  expect(page.locator("#org-name")).to_have_text("administrators")


def test_on_a_phone_the_back_arrow_gives_the_list_back_while_the_reefs_screens_are_still_being_read(still_page):
  """The arrow is the shell's, wired before the first route: a slow GET /v1/screens (or a failed one) never leaves it dead
  on the portal's own screens."""
  opened, expect = still_page
  stand = Stand()
  release = stand.hold_once("GET", "/v1/screens")
  page = opened_on(opened, stand, PHONE)
  page.locator(f'#org-rows [data-id="{PAY}"]').click()
  expect(page.locator("#org-split")).to_have_attribute("data-pane", "item")
  page.locator("#app-back").click()
  expect(page.locator("#org-split")).to_have_attribute("data-pane", "list")
  release.set()


def test_invite_sends_the_clis_body_and_shows_the_link_once_with_its_qr_code_on_a_desktop(still_page):
  opened, expect = still_page
  stand = Stand()
  page = opened_on(opened, stand, DESK, route=f"#/organizations/{ORG}/projects/{PAY}")
  team_ready(page, PAYMENTS)
  page.locator("#shell-fab").click()
  page.locator('#shell-fab-items [data-id="invite"]').click()
  sheet = page.locator(".nk-sheet")
  # The e-mail first (#3313), typed as one, and sent as spec.email.
  email = sheet.locator("input").first
  expect(email).to_have_attribute("name", "email")
  expect(email).to_have_attribute("type", "email")
  expect(email).to_have_attribute("autocomplete", "off")
  email.fill("dana@example.com")
  sheet.locator('input[name="position"]').fill("developer")
  expect(sheet.locator(".nk-term")).to_contain_text(f"nereus invitation create --team {PAYMENTS} --email dana@example.com --position developer")
  sheet.locator('[data-act="ok"]').click()
  link = f"https://portal.example.com/invitations/accept#{TOKENS[0]}"
  expect(page.locator(".org-link-text")).to_have_text(link)
  assert stand.sent("POST", "/v1/authentication/invitations") == [{"spec": {"team": PAYMENTS, "email": "dana@example.com", "position": "developer"}}]
  # Never shown whole once sent.
  expect(page.locator("#organizations")).not_to_contain_text("dana@example.com")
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
  # On the Teams tab (#3259) Invite is the one action: New Project belongs to the Projects tab.
  expect(page.locator("#shell-fab-label")).to_have_text("Invite")
  page.locator("#shell-fab").click()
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


# True once the bar is option G of the mockup (#3323) and fits: the context's path on the top row, after the drawer's menu
# when it shows and before the avatar when it shows, each part a 44 px target, no name cut; under it the screen's name,
# large and visible, then the search as a 44 px icon at the row's end, the field closed; nothing past the window and no
# sideways scroll.
CRUMB_FITS = """(width) => {
  const box = (el) => el.getBoundingClientRect();
  const shows = (id) => document.getElementById(id).checkVisibility();
  const path = box(document.getElementById("app-path")), head = box(document.getElementById("app-head"));
  const start = shows("menu") ? box(document.getElementById("menu")).right : path.left;
  const end = shows("avatar") ? box(document.getElementById("avatar")).left : Math.min(width, path.right);
  const parts = [...document.querySelectorAll("#context-crumb .context-part")];
  const names = [...document.querySelectorAll("#context-crumb .context-part-name")];
  const title = box(document.getElementById("app-title")), search = box(document.getElementById("jump-open"));
  // A pixel of room for the sub-pixel widths the flex layout gives.
  return parts.length > 1 && head.top >= path.bottom - 1
    && parts.every((el) => { const b = box(el); return b.left >= start - 1 && b.right <= end + 1 && b.top >= path.top - 1 && b.bottom <= path.bottom + 1 && b.width >= 44 && b.height >= 44; })
    && names.every((el) => el.scrollWidth <= el.clientWidth + 1)
    && title.width > 0 && title.top >= head.top - 1 && title.bottom <= head.bottom + 1 && title.right <= search.left + 1
    && parseFloat(getComputedStyle(document.getElementById("app-title")).fontSize) >= 20
    && search.width >= 44 && search.height >= 44 && search.right <= width && search.top >= head.top - 1 && search.bottom <= head.bottom + 1
    && !shows("jump") && document.scrollingElement.scrollWidth <= width;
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
  # The bar names the current Organization, the first of /v1/me, and All Projects, on its top row; no chips on the screen.
  expect(crumb).to_be_visible()
  org_part = crumb.locator('[data-kind="org"]')
  org_name = org_part.locator(".context-part-name")
  expect(org_name).to_have_text("example")
  expect(org_part).to_have_attribute("aria-label", "Organization: example")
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
  expect(page.locator("#org-rows .nk-pane-row-name")).to_have_text(["elsewhere"])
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
  # The whole path while it fits its row; on a phone it folds to `org / … / project` (#3323).
  expect(crumb.locator(".context-part-name")).to_have_text(["example", "payments", "payments-api"] if size == DESK else ["example", "…", "payments-api"])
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
  page.locator("#jump-open").click()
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


@pytest.mark.parametrize("width", [340, 360, 390, 412, 600, 768, 1024, 1440])
def test_the_bar_is_option_g_at_every_width(still_page, width):
  """#3323 (option G of the journey's mockup): the context's path on the bar's top row, whole while it fits and folded to
  `org / … / project` when it does not; under it the screen's name large, with the search as an icon that opens the field
  over that row (Esc or its close button closes it); nothing cut, 44 px targets and no sideways scroll at 340 to 1440 px,
  in both languages; the panel's Project details opens the active Project's detail."""
  opened, expect = still_page
  stand = tree_stand()
  size = (width, 844)
  page = opened_on(opened, stand, size)
  crumb = page.locator("#context-crumb")
  expect(crumb.locator('[data-kind="org"] .context-part-name')).to_have_text("example")
  expect(crumb.locator('[aria-current="true"] .context-part-name')).to_have_text("All Projects")
  expect(page.locator("#jump-text")).to_be_hidden()
  crumb_fits(page, size)
  page.locator('[data-language="pt-BR"]').first.dispatch_event("click")
  expect(crumb.locator('[aria-current="true"] .context-part-name')).to_have_text("Todos os Projects")
  crumb_fits(page, size)
  page.locator('[data-language="en"]').first.dispatch_event("click")
  # A deep path: whole where it fits, `org / … / project` where it does not; the fold names the parents it hides.
  panel = open_panel(page)
  page.locator("#context-find").fill("webhooks")
  panel.locator(f'.nk-pick-choose[data-id="{HOOKS}"]').click()
  current = crumb.locator('[aria-current="true"]')
  expect(current.locator(".context-part-name")).to_have_text("webhooks")
  page.locator(".nk-snack-close").click()
  crumb_fits(page, size)
  names = crumb.locator(".context-part-name").all_inner_texts()
  assert names in (["example", "payments", "payments-api", "webhooks"], ["example", "…", "webhooks"]), names
  if names[1] == "…":
    expect(crumb.locator('[data-kind="fold"]')).to_have_attribute("aria-label", "Context: payments / payments-api")
  if width <= 412:
    assert names[1] == "…"
  if width == 1440:
    assert names == ["example", "payments", "payments-api", "webhooks"], names
  # The search: an icon that opens the field over the title's row, with a 44 px close; Esc closes it, and so does ✕.
  page.locator("#jump-open").click()
  field = page.locator("#jump-text")
  expect(field).to_be_focused()
  page.wait_for_function("""(width) => {
    const box = (id) => document.getElementById(id).getBoundingClientRect();
    const head = box("app-head"), pill = box("jump"), close = box("jump-close");
    return pill.left >= head.left && pill.right <= Math.min(width, head.right) && pill.top >= head.top && pill.bottom <= head.bottom
      && close.width >= 44 && close.height >= 44 && close.right <= width && document.scrollingElement.scrollWidth <= width;
  }""", arg=width)
  page.keyboard.press("Escape")
  expect(field).to_be_hidden()
  page.locator("#jump-open").click()
  page.keyboard.type("sta")
  page.locator("#jump-close").click()
  expect(field).to_be_hidden()
  crumb_fits(page, size)
  # The panel's targets, and its Project details: the active Project's detail on the Organizations screen.
  panel = open_panel(page)
  targets_fit(page)
  details = panel.locator('[data-act="details"]')
  expect(details.locator("b")).to_have_text("payments › payments-api › webhooks")
  expect(details).to_have_attribute("href", f"#/organizations/{ORG}/projects/{HOOKS}")
  details.click()
  expect(panel).to_have_count(0)
  page.wait_for_function("(want) => window.location.hash === want", arg=f"#/organizations/{ORG}/projects/{HOOKS}")
  # The fullest bar: the Environments (their actions), on a phone with the drawer's menu button, in Portuguese.
  page.evaluate("() => { window.location.hash = '#/environments'; }")
  page.locator("#environments:not([hidden])").wait_for()
  if width < 600:
    page.evaluate("() => { document.documentElement.dataset.nav = 'drawer'; document.getElementById('menu').hidden = false; }")
    expect(page.locator("#menu")).to_be_visible()
    # The account is at the drawer's foot then, as from 600 px.
    expect(page.locator("#avatar")).to_be_hidden()
  page.locator('[data-language="pt-BR"]').first.dispatch_event("click")
  expect(current.locator(".context-part-name")).to_have_text("webhooks")
  crumb_fits(page, size)


def test_on_a_phone_with_the_drawer_an_item_keeps_the_account_and_the_keyboard_follows_the_bar(still_page):
  """#3323 (the review): on a phone with the drawer, an item's bar trades the menu button for the back arrow, so the
  account stays on the bar's top row; Tab walks the context's row, the account, then the back arrow and the search."""
  opened, expect = still_page
  page = opened_on(opened, Stand(me=BOTH), PHONE)
  # Once the count chose the menu's mode, or a later choice of the count turns the drawer back into the bar.
  page.locator("#tabs[data-ready]").wait_for(state="attached")
  # Through the portal's own switch, so the drawer's state follows the mode (#3336).
  page.evaluate("() => { window.nereusNav.choose('drawer'); document.getElementById('menu').hidden = false; }")
  expect(page.locator("#menu")).to_be_visible()
  expect(page.locator("#avatar")).to_be_hidden()
  page.locator(f'#org-rows [data-id="{PAY}"]').click()
  team_ready(page, PAYMENTS)
  page.locator("#app-bar[data-back]").wait_for()
  expect(page.locator("#app-back")).to_be_visible()
  expect(page.locator("#menu")).to_be_hidden()
  expect(page.locator("#avatar")).to_be_visible()
  still(page)
  # The closed drawer's destinations, off screen, are off the keyboard's path (#3336).
  expect(page.locator("html")).to_have_attribute("data-nav", "drawer")
  expect(page.locator("#tabs")).to_have_attribute("inert", "")
  stops = baseline.tabbed(page)
  baseline.assert_focus_shows(stops)
  baseline.keys_in_order(stops, "button kind=org", "avatar", "app-back", "jump-open")


def test_on_the_narrowest_desktop_the_context_is_in_the_bar_and_the_keyboard_reaches_it_before_the_account(still_page):
  """#2894, #3323: at 1280 px the bar's top row is the context, the path whole; Tab reaches it first, then the search's
  icon, the screen and the account at the menu's foot (the avatar is the phone's)."""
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
  baseline.keys_in_order(stops, "button kind=org", "button kind=all", "jump-open", "org-refresh", "menu-account")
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


# ---- The Organizations screen (#3259): the tabs Projects, Teams and Admin access, the Projects tree and a Project's detail.

def serving(env, ids):
  """An Environment that serves several Projects (ADR 0041, #3291): spec.serves by id, its owner their nearest common node."""
  return {"metadata": {"name": env}, "spec": {"owner": {"kind": "Organization", "id": ORG}, "serves": [{"kind": "Project", "id": each} for each in ids]},
          "status": {"phase": "Ready", "nereid": "vcluster"}}


def org_stand(me=ME):
  """The tree under payments (ledger, payments-api and webhooks under it) and the Environments: one per Project that owns
  it, shared-qa serving payments and checkout, and org-wide owned by the Organization itself, which serves no Project."""
  stand = Stand(me=me)
  stand.projects.extend(copy.deepcopy(SUBPROJECTS))
  stand.reads["/v1/environment/environments"] = (200, {"items": [
    environment("pay-dev", "Project", PAY), environment("checkout-dev", "Project", CHECKOUT), environment("api-dev", "Project", API),
    serving("shared-qa", [CHECKOUT, PAY]), environment("org-wide", "Organization", ORG)]})
  stand.reads["/v1/environment/workloads"] = (200, {"items": []})
  stand.reads["/v1/tenancy/organizations"] = (200, {"items": [{"metadata": {"name": ORG}, "spec": {"name": "example"}}]})
  stand.reads["/v1/core/mandates"] = (200, {"items": [{"metadata": {"name": "vcluster"}, "spec": {"reef": "environment", "nereid": "vcluster", "default": True}}]})
  return stand


TREE = ["checkout", "payments", "ledger", "payments-api", "webhooks"]


def screen_fits(page):
  """No piece of the screen passes the window or its card. The bar's breadcrumb is the context's (#3306), checked by its
  own tests above."""
  found = [each for each in baseline.overflow_offenders(page) if "#app-bar" not in each]
  assert not found, "at {}x{} a piece does not fit:\n  ".format(page.viewport_size["width"], page.viewport_size["height"]) + "\n  ".join(found)


def test_the_screen_has_the_tabs_projects_teams_and_admin_access_each_with_its_url(still_page):
  opened, expect = still_page
  page = opened_on(opened, org_stand(), DESK)
  tabs = page.locator("#reef-tabs [data-own]")
  expect(tabs).to_have_text(["Projects", "Teams", "Admin access"])
  expect(page.locator('#reef-tabs [data-own="projects"]')).to_have_attribute("aria-selected", "true")
  # Teams: the Organization's own teams, with their members and invitations, until #3293 lists every team.
  page.locator('#reef-tabs [data-own="teams"]').click()
  page.wait_for_url(f"**#/organizations/{ORG}/teams")
  expect(page.locator("#org-rows .nk-pane-row-name")).to_have_text(["administrators"])
  team_ready(page, ADMINS)
  # Admin access: an empty state until #3294, the whole width, no list.
  page.locator('#reef-tabs [data-own="admins"]').click()
  page.wait_for_url(f"**#/organizations/{ORG}/admin-access")
  expect(page.locator("#org-admins")).to_be_visible()
  expect(page.locator("#org-list")).to_be_hidden()
  # A reload keeps the tab.
  page.reload()
  page.locator("#org-admins").wait_for()
  expect(page.locator('#reef-tabs [data-own="admins"]')).to_have_attribute("aria-selected", "true")
  page.locator('#reef-tabs [data-own="projects"]').click()
  page.wait_for_url(f"**#/organizations/{ORG}")
  expect(page.locator("#org-rows .nk-pane-row-name")).to_have_text(TREE)


def test_projects_is_the_organization_s_tree_each_node_folds_and_collapse_all_folds_every_one(still_page):
  opened, expect = still_page
  page = opened_on(opened, org_stand(), DESK)
  # The whole tree, each Project's children under it by NAME, never another Organization's.
  expect(page.locator("#org-rows .nk-pane-row-name")).to_have_text(TREE)
  expect(page.locator(f'#org-rows [data-node="{HOOKS}"]')).to_have_attribute("data-depth", "2")
  # Each row counts its sub-projects, the Environments that serve it exactly and its teams.
  expect(page.locator(f'#org-rows [data-id="{PAY}"] .nk-pane-row-meta')).to_have_text("3 sub-projects · 2 Environments · 2 teams")
  expect(page.locator(f'#org-rows [data-id="{LEDGER}"] .nk-pane-row-meta')).to_have_text("0 Environments · 0 teams")
  twisty = page.locator(f'#org-rows [data-node="{PAY}"] .org-twisty')
  expect(twisty).to_have_attribute("aria-expanded", "true")
  twisty.click()
  expect(page.locator("#org-rows .nk-pane-row-name")).to_have_text(["checkout", "payments"])
  expect(twisty).to_have_attribute("aria-expanded", "false")
  twisty.click()
  expect(page.locator("#org-rows .nk-pane-row-name")).to_have_text(TREE)
  fold = page.locator("#org-fold-all")
  expect(fold).to_have_text("Collapse all")
  fold.click()
  expect(page.locator("#org-rows .nk-pane-row-name")).to_have_text(["checkout", "payments"])
  expect(fold).to_have_text("Expand all")
  fold.click()
  expect(page.locator("#org-rows .nk-pane-row-name")).to_have_text(TREE)


def test_the_filter_keeps_each_match_s_ancestors_dimmed_and_unfolded(still_page):
  opened, expect = still_page
  page = opened_on(opened, org_stand(), DESK)
  page.locator("#org-fold-all").click()
  page.locator("#org-filter").fill("hook")
  expect(page.locator("#org-rows .nk-pane-row-name")).to_have_text(["payments", "payments-api", "webhooks"])
  for dim in (PAY, API):
    expect(page.locator(f'#org-rows [data-id="{dim}"]')).to_have_attribute("data-dim", "")
  expect(page.locator(f'#org-rows [data-id="{HOOKS}"]')).not_to_have_attribute("data-dim", "")
  page.locator("#org-filter").fill("nothing-here")
  expect(page.locator("#org-rows .nk-pane-none")).to_have_text("No Project matches “nothing-here”")
  page.locator("#org-filter").fill("")
  expect(page.locator("#org-rows .nk-pane-row-name")).to_have_text(["checkout", "payments"])


def test_a_project_s_detail_lists_the_environments_that_serve_it_exactly_its_teams_and_its_sub_projects(still_page):
  opened, expect = still_page
  page = opened_on(opened, org_stand(), DESK, route=f"#/organizations/{ORG}/projects/{PAY}")
  team_ready(page, PAYMENTS)
  expect(page.locator("#org-name")).to_have_text("payments")
  # Its own and shared-qa, which serves it by spec.serves; never the sub-project's api-dev nor the Organization's org-wide.
  expect(page.locator(".org-envs [data-env] .nk-row-title")).to_have_text(["pay-dev", "shared-qa"])
  expect(page.locator('.org-envs [data-env="shared-qa"] .org-more-projects')).to_have_text("+1 Project")
  expect(page.locator('.org-envs [data-env="pay-dev"] .org-more-projects')).to_have_count(0)
  expect(page.locator(".org-team-pick [data-team]")).to_have_count(2)
  expect(page.locator(".org-subs [data-sub] .nk-row-title")).to_have_text(["ledger", "payments-api"])
  # A sub-project opens its own detail, in the URL.
  page.locator(f'.org-subs [data-sub="{LEDGER}"]').click()
  page.wait_for_url(f"**#/organizations/{ORG}/projects/{LEDGER}")
  expect(page.locator("#org-name")).to_have_text("ledger")
  page.go_back()
  page.locator('.org-envs [data-env="pay-dev"]').click()
  # An Environment opens on the Environments screen.
  page.wait_for_url("**#/environments/pay-dev")


def test_a_project_no_environment_serves_offers_new_environment_with_the_project_chosen(still_page):
  opened, expect = still_page
  page = opened_on(opened, org_stand(), DESK, route=f"#/organizations/{ORG}/projects/{LEDGER}")
  empty = page.locator(".org-envs .org-envs-none")
  expect(empty).to_contain_text("No Environment serves this Project")
  expect(page.locator(".org-envs [data-env]")).to_have_count(0)
  empty.locator('[data-role="new-env"]').click()
  dialog = page.locator(".env-wiz")
  expect(dialog.locator(f'[data-project="{LEDGER}"]')).to_have_attribute("aria-selected", "true")
  expect(dialog.locator(f'[data-org="{ORG}"]')).to_have_attribute("aria-selected", "true")


def test_the_url_carries_the_project_and_a_reload_keeps_it(still_page):
  opened, expect = still_page
  page = opened_on(opened, org_stand(), DESK)
  page.locator(f'#org-rows [data-id="{API}"]').click()
  page.wait_for_url(f"**#/organizations/{ORG}/projects/{API}")
  expect(page.locator("#org-name")).to_have_text("payments-api")
  expect(page.locator(f'#org-rows [data-id="{API}"]')).to_have_attribute("aria-current", "true")
  page.reload()
  page.locator("#org-name", has_text="payments-api").wait_for()
  expect(page.locator(f'#org-rows [data-id="{API}"]')).to_have_attribute("aria-current", "true")


@pytest.mark.parametrize("width", [360, 412, 768])
def test_under_748_px_of_content_one_pane_shows_and_the_back_arrow_gives_the_list_back(still_page, width):
  opened, expect = still_page
  page = opened_on(opened, org_stand(), (width, 844))
  expect(page.locator("#org-split")).to_have_attribute("data-panes", "one")
  expect(page.locator("#org-split")).to_have_attribute("data-pane", "list")
  expect(page.locator("#org-edge")).to_be_hidden()
  page.locator(f'#org-rows [data-id="{API}"]').click()
  expect(page.locator("#org-split")).to_have_attribute("data-pane", "item")
  expect(page.locator("#org-name")).to_have_text("payments-api")
  screen_fits(page)
  page.locator("#app-back").click()
  expect(page.locator("#org-split")).to_have_attribute("data-pane", "list")
  screen_fits(page)


def test_the_edge_resizes_the_list_from_280_px_to_half_the_split_kept_on_the_device(still_page):
  opened, expect = still_page
  page = opened_on(opened, org_stand(), DESK)
  edge = page.locator("#org-edge")
  expect(edge).to_have_attribute("role", "separator")
  page.wait_for_function("() => Math.round(document.getElementById('org-list').getBoundingClientRect().width) === 340")
  edge.focus()
  page.keyboard.press("ArrowRight")
  page.keyboard.press("ArrowRight")
  page.wait_for_function("() => Math.round(document.getElementById('org-list').getBoundingClientRect().width) === 372")
  page.keyboard.press("Home")
  page.wait_for_function("() => Math.round(document.getElementById('org-list').getBoundingClientRect().width) === 280")
  page.keyboard.press("End")
  half = page.evaluate("() => Math.floor(document.getElementById('org-split').clientWidth / 2)")
  page.wait_for_function(f"() => Math.round(document.getElementById('org-list').getBoundingClientRect().width) === {half}")
  expect(edge).to_have_attribute("aria-valuenow", str(half))
  # Kept on the device: a reload opens at the same width.
  page.reload()
  page.locator("#org-split:not([data-loading])").wait_for()
  page.wait_for_function(f"() => Math.round(document.getElementById('org-list').getBoundingClientRect().width) === {half}")
  # A drag, then a double-click gives the default back.
  box = edge.bounding_box()
  page.mouse.move(box["x"] + box["width"] / 2, box["y"] + 200)
  page.mouse.down()
  page.mouse.move(box["x"] + box["width"] / 2 - 200, box["y"] + 200, steps=4)
  page.mouse.up()
  page.wait_for_function(f"() => Math.round(document.getElementById('org-list').getBoundingClientRect().width) === {half - 200}")
  edge.dblclick()
  page.wait_for_function("() => Math.round(document.getElementById('org-list').getBoundingClientRect().width) === 340")


def test_the_detail_folds_away_and_a_row_chosen_meanwhile_marks_show_details(still_page):
  opened, expect = still_page
  page = opened_on(opened, org_stand(), DESK)
  team_ready(page, CHECKOUT_TEAM)
  page.locator("#org-hide").click()
  expect(page.locator("#org-one")).to_be_hidden()
  show = page.locator("#org-show")
  expect(show).to_be_visible()
  expect(show).to_have_attribute("aria-expanded", "false")
  expect(show).to_have_attribute("aria-label", "Show details")
  # A row chosen while it is away keeps it away, and a dot says there is something new.
  page.locator(f'#org-rows [data-id="{PAY}"]').click()
  page.wait_for_url(f"**#/organizations/{ORG}/projects/{PAY}")
  expect(page.locator("#org-one")).to_be_hidden()
  expect(show).to_have_attribute("data-dot", "")
  # Kept on the device.
  page.reload()
  page.locator("#org-split:not([data-loading])").wait_for()
  expect(page.locator("#org-show")).to_be_visible()
  page.locator("#org-show").click()
  expect(page.locator("#org-one")).to_be_visible()
  expect(page.locator("#org-name")).to_have_text("payments")
  expect(page.locator("#org-hide")).to_have_attribute("aria-expanded", "true")
  page.reload()
  page.locator("#org-split:not([data-loading])").wait_for()
  expect(page.locator("#org-one")).to_be_visible()


def test_sort_orders_each_project_s_children_and_is_kept_on_the_device(still_page):
  opened, expect = still_page
  page = opened_on(opened, org_stand(), DESK)
  chip = page.locator("#org-sort")
  expect(chip).to_have_attribute("aria-label", "Sort: Name, ascending")
  chip.click()
  page.locator('.nk-menu .nk-menu-item[data-id="subs"]').click()
  chip.click()
  page.locator('.nk-menu .nk-menu-item[data-id="desc"]').click()
  # The hierarchy stays: each Project's children sorted among themselves.
  expect(page.locator("#org-rows .nk-pane-row-name")).to_have_text(["payments", "payments-api", "webhooks", "ledger", "checkout"])
  expect(chip).to_have_attribute("aria-label", "Sort: Sub-projects, descending")
  page.reload()
  page.locator("#org-split:not([data-loading])").wait_for()
  expect(page.locator("#org-rows .nk-pane-row-name")).to_have_text(["payments", "payments-api", "webhooks", "ledger", "checkout"])


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("width", [360, 412, 768, 1024, 1440, 1920])
def test_the_tree_and_a_project_fit_every_width_in_both_schemes(still_page, width, scheme):
  """Every width the portal supports (#3259): the tree and a Project's detail pass neither the window nor a card; the page
  itself never scrolls, the list's rows and the detail scroll each on their own."""
  opened, expect = still_page
  page = opened_on(opened, org_stand(), (width, 900), route=f"#/organizations/{ORG}/projects/{PAY}", scheme=scheme)
  team_ready(page, PAYMENTS)
  screen_fits(page)
  page.wait_for_function("() => document.scrollingElement.scrollHeight <= window.innerHeight + 1")
  for scroller in ("#org-rows", "#org-one"):
    expect(page.locator(scroller)).to_have_css("overflow-y", "auto")


def test_an_environment_created_from_a_project_shows_in_its_detail_on_coming_back(still_page):
  """Review of #3259: New environment from a Project's detail reads the lists again, so the Project names it at once."""
  opened, expect = still_page
  stand = org_stand()
  made = []
  wrote = stand.wrote

  def creating(method, path, body):
    if method == "PUT" and path.startswith("/v1/environment/environments/"):
      name = path.rsplit("/", 1)[1]
      made.append(name)
      stand.reads["/v1/environment/environments"][1]["items"].append(environment(name, "Project", LEDGER))
      return 200, {"result": "created"}
    return wrote(method, path, body)

  stand.wrote = creating
  page = opened_on(opened, stand, DESK, route=f"#/organizations/{ORG}/projects/{LEDGER}")
  page.locator('.org-envs [data-role="new-env"]').click()
  dialog = page.locator(".env-wiz")
  expect(dialog.locator(f'[data-project="{LEDGER}"]')).to_have_attribute("aria-selected", "true")
  for _ in range(4):
    dialog.locator('[data-act="next"]').click()
  page.wait_for_url("**#/environments/*")
  page.evaluate(f"() => {{ location.hash = '#/organizations/{ORG}/projects/{LEDGER}'; }}")
  expect(page.locator(".org-envs [data-env] .nk-row-title")).to_have_text(made)


def test_a_project_chosen_by_the_width_or_the_filter_reads_its_teams(still_page):
  """Review of #3259: with no Project in the URL, the first row chosen when the window widens or the filter changes the
  list has its teams read: their counts, the members and the Invite action."""
  opened, expect = still_page
  page = opened_on(opened, org_stand(), (412, 900))
  page.set_viewport_size({"width": 1440, "height": 900})
  expect(page.locator("#org-name")).to_have_text("checkout")
  expect(page.locator(".org-members .nk-card-title")).to_have_text("Members · 1")
  expect(page.locator(f'.org-team-pick [data-team="{CHECKOUT_TEAM}"] .nk-chip-count')).to_have_text("1")
  page.locator("#org-filter").fill("pay")
  expect(page.locator("#org-name")).to_have_text("payments")
  expect(page.locator(".org-members .nk-card-title")).to_have_text("Members · 3")
  expect(page.locator(f'#org-rows [data-id="{PAY}"]')).to_have_attribute("aria-current", "true")


def test_new_project_opens_the_project_made_never_a_sub_project_of_the_same_name(still_page):
  """Review of #3259: a new root Project named as a sub-project (ledger, under payments) opens by the id the API answered."""
  opened, expect = still_page
  stand = org_stand()
  page = opened_on(opened, stand, DESK)
  page.locator("#shell-fab").click()
  page.locator('#shell-fab-items [data-id="project"]').click()
  sheet = page.locator(".nk-sheet")
  sheet.locator('input[name="name"]').fill("ledger")
  sheet.locator('[data-act="ok"]').click()
  page.wait_for_url(f"**#/organizations/{ORG}/projects/prj-5c5c5c5c5c")
  expect(page.locator(f'#org-rows [data-id="prj-5c5c5c5c5c"]')).to_have_attribute("aria-current", "true")
