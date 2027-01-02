"""The Organizations screen (#2892, #3259, #3327; spec 0017 "The PWA, phone and desktop") in the real portal (index.html,
app.js, organizations.js, kit.css, app.css) on a stand-in API: the list of the person's Organizations from /v1/me, each
with the person's role and its counts, and its item (Open first and filled, its command, no link cards); New organization
only to who may create one (can-i at the instance, ADR 0040, failing closed); Open making the Organization's Projects,
Teams, Environments and Admin access the screen's tabs with their counts, the bar's context the Organization alone; the
opened Organization's tree of Projects (folding, Collapse all, the filter that keeps the ancestors dimmed, Sort, the
list's edge and the detail folded away, kept on the device), a Project's and a team's item (the Projects screen's, #3326),
each Open leading to its own screen and back returning to the tab and item it came from, its URL kept by a reload, one
pane under 748 px; and New Project end to end with the body the CLI sends, shown only to who may (failing closed). The
bar's context (#3292) on the Projects screen. Screenshot baselines (#2706) at 390 x 844 and 1440 x 900: the list
(organizations-list, light and dark, a screen on the Split), an opened Organization's Project (organizations-project,
light), its Teams tab (organizations-opened, light) and its Admin access (organizations-admins, light, and its list on a phone, organizations-admins-list, #3294); at 1280 x 800 (#2894), the narrowest desktop, the opened
Organization and the bar's context, with the keyboard's path (light); the bar's context and its panel open, a bottom
sheet on a phone and a popover on a desktop (light and dark). NEREUS_UPDATE_BASELINES=1 writes them again
(docs/agent/decks.md). Skips when there is no browser. test_teams_browser.py and test_projects_browser.py reuse this
stand."""
import copy
import http.server
import json
import pathlib
import threading

import pytest

HERE = pathlib.Path(__file__).resolve().parent


def shows_command(page, expect, item, text):
  """A chosen item draws no terminal block: its CLI command is behind the Command button, last among the command
  bar's own controls (#3535, #3800), and the sheet that opens holds it. item: the item's own section (#org-one, #projects-one)."""
  expect(page.locator(f"{item} .nk-term")).to_have_count(0)
  button = page.locator(f'{item} .nk-item-bar [data-act="cli"]')
  expect(button).to_have_count(1)
  expect(page.locator(f"{item} .projects-actions > *").last).to_have_attribute("data-act", "cli")
  # On a narrow item the button is in the bar's More: pressed there or in the bar, it opens the same sheet.
  button.evaluate("(node) => node.click()")
  expect(page.locator(".nk-cli .nk-term").last).to_contain_text(text)
  page.keyboard.press("Escape")
  expect(page.locator(".nk-cli .nk-term")).to_have_count(0)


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
  {"id": ORG, "name": "example", "teams": [{"id": ADMINS, "name": "administrators", "owner": {"kind": "Organization", "id": ORG}}, {"id": PAYMENTS, "name": "payments", "owner": {"kind": "Project", "id": PAY}}]},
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
  {"metadata": {"name": "inv-1ab2cd", "creationTimestamp": "2026-12-12T09:30:00Z"}, "spec": {"team": PAYMENTS, "position": "developer", "email": "eli@example.com", "expiresAt": "2026-12-19T12:00:00Z", "createdBy": "dora-lima"}},
  {"metadata": {"name": "inv-7qk2m4"}, "spec": {"team": PAYMENTS, "expiresAt": "2026-12-10T12:00:00Z"}},
  {"metadata": {"name": "inv-9xx9xx"}, "spec": {"team": PAYMENTS, "expiresAt": "2026-12-19T12:00:00Z"}, "status": {"acceptedAt": "2026-12-11T09:00:00Z"}},
  {"metadata": {"name": "inv-3oc4ll"}, "spec": {"team": ONCALL, "expiresAt": "2026-12-19T12:00:00Z"}},
]
ADMIN_BINDING = {"allowed": True, "bindings": [{"name": "example-administrators", "role": "administrator"}]}
LAST = (409, {"error": {"code": "Refused", "message": "teams/teams/administrators/members/dora-lima: dora-lima is the last administrator of organization/example, and an Organization keeps at least one. Add another administrator first, then remove this one:\n  nereus teams member create <user> --team administrators --owner organization/example\n  Nothing was changed.", "changed": "Nothing was changed."}})
FORBIDDEN = (403, {"error": {"code": "Forbidden", "message": "teams/members/team-bbbbbbbbbb.bruno: only the tech-lead of the team payments, or who holds the built-in role administrator at project/payments or above, may write the members of it. Nothing was changed."}})


# The API's answer to a write whose connection to Kubernetes was lost (#4546): done or not, it does not know.
WRITE_UNKNOWN = (503, {"error": {"code": "WriteUnknown", "message": "it is not known whether it was written: the connection to the Kubernetes API was lost before it answered. Look at it before you run this again"}})
BROKE = {"en": "The API failed before it said whether it was done.", "pt-BR": "A API falhou antes de dizer se foi feito."}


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
    # waits on, the next ones pass. Writes whose call is dropped after the API applied them,
    # and those answered WRITE_UNKNOWN then. A hook after each write.
    self.reads, self.once, self.dropped, self.unknown, self.after = {}, {}, set(), set(), None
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
        elif path.startswith("/v1/tenancy/projects/"):
          found = stand.project(path.rsplit("/", 1)[1])
          self.json(*((200, {"object": found}) if found else (404, {"error": {"code": "NotFound", "message": f"{path} does not exist"}})))
        elif path == "/v1/teams/teams":
          self.json(200, {"items": stand.teams})
        elif path.startswith("/v1/teams/teams/"):
          team = path.rsplit("/", 1)[1]
          found = next((each for each in stand.teams if each["metadata"]["name"] == team), None)
          self.json(*((200, {"object": found, "members": stand.members.get(team, [])}) if found else (404, {"error": {"code": "NotFound", "message": f"teams/teams/{team} does not exist"}})))
        elif path == "/v1/authentication/invitations":
          self.json(200, {"items": stand.invitations})
        elif path.startswith("/v1/environment/environments/"):
          self.json(404, {"error": {"code": "NotFound", "message": f"environment {path.rsplit('/', 1)[1]} does not exist"}})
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
        self.json(*(WRITE_UNKNOWN if (method, self.path) in stand.unknown else answer))

      def do_POST(self):
        self.write("POST")

      def do_PUT(self):
        self.write("PUT")

      def do_PATCH(self):
        self.write("PATCH")

      def do_DELETE(self):
        self.write("DELETE")

    self.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    self.url = f"http://127.0.0.1:{self.server.server_port}"
    threading.Thread(target=self.server.serve_forever, daemon=True).start()

  def wrote(self, method, path, body):
    """What the API does with a write, as the routes of steps 8 to 10 do it."""
    if (method, path) == ("POST", "/v1/authorization/can-i"):
      owner = (body.get("owner") or {}).get("id")
      # Delete (#3722) and apply (#3723) are rights of their own: a test names them.
      asked = (body["verb"], body.get("kinds"), owner) if body.get("verb") in ("delete", "apply") else (body.get("kinds"), owner)
      return self.can.get(asked, (200, {"allowed": False}))
    if (method, path) == ("POST", "/v1/tenancy/projects"):
      made = "prj-5c5c5c5c5c"
      self.projects.append({"metadata": {"name": made}, "spec": {"name": body["name"], "parent": body["spec"]["parent"]}})
      team = "team-ffffffffff"
      self.teams.append({"metadata": {"name": team}, "spec": {"name": body["name"], "owner": {"kind": "Project", "id": made}}})
      self.members[team] = [member(team, "dora-lima", "tech-lead")]
      return 200, {"result": "created", "id": made, "object": {}, "steps": []}
    if method in ("PATCH", "PUT") and path.startswith("/v1/tenancy/projects/"):
      return self.changed_project(method, path.rsplit("/", 1)[1], body)
    if (method, path) == ("POST", "/v1/tenancy/organizations"):
      made, team = "org-6d6d6d6d6d", "team-gggggggggg"
      self.teams.append({"metadata": {"name": team}, "spec": {"name": "administrators", "owner": {"kind": "Organization", "id": made}}})
      self.members[team] = [member(team, "dora-lima")]
      self.me = {**self.me, "organizations": [*self.me["organizations"], {"id": made, "name": body["name"], "teams": [{"id": team, "name": "administrators", "owner": {"kind": "Organization", "id": made}}]}]}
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

  def project(self, node):
    return next((each for each in self.projects if each["metadata"]["name"] == node), None)

  def changed_project(self, method, node, body):
    """The rename and the apply by the id, as api/tenancy_routes.py answers them (#3723)."""
    found = self.project(node)
    if found is None and method == "PUT" and not node.startswith("prj-"):
      # No id: the apply takes it as a NAME under spec.parent, which nothing has, and makes one (tenancy_service.py put_once).
      made = {"metadata": {"name": "prj-6e6e6e6e6e"}, "spec": {**body["spec"], "name": node}}
      self.projects.append(made)
      return 200, {"result": "created", "existed": False, "id": "prj-6e6e6e6e6e", "object": made}
    if found is None:
      return 404, {"error": {"code": "NotFound", "message": f"project {node} does not exist: see 'nereus project list'"}}
    if method == "PUT":
      assert body["spec"].get("name") in (None, found["spec"].get("name")), "an apply by id never renames (409 Immutable)"
      found["spec"] = {**body["spec"], **({"name": found["spec"]["name"]} if found["spec"].get("name") else {})}
      return 200, {"result": "configured", "existed": True, "id": node, "object": found}
    assert set(body) == {"name"}, "a PATCH takes the name alone"
    if any(each is not found and each["spec"].get("name") == body["name"] and each["spec"]["parent"] == found["spec"]["parent"] for each in self.projects):
      return 409, {"error": {"code": "AlreadyExists", "message": f"tenancy/projects/{body['name']} is taken under its parent: a NAME is unique there. Nothing was changed."}}
    found["spec"] = {**found["spec"], "name": body["name"]}
    return 200, {"result": "renamed", "existed": True, "id": node, "object": found}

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


# The person's Organization opened (#3327): its Projects tab.
OPENED = f"#/organizations/open/{ORG}"


def opened_on(opened, stand, size, route=OPENED, scheme="light", share=False):
  page = opened(stand, size, scheme, NOW, route)
  page.locator("#organizations:not([hidden]) #org-split:not([data-loading])").wait_for()
  page.locator("#org-rows [data-kind]:not([data-kind=placeholder]), #org-rows .nk-pane-none").first.wait_for(state="attached")
  page.evaluate(STAND_INS, share)
  return page


def context_on(opened, stand, size, scheme="light"):
  """The bar's context (#3292) on the Projects screen (#3326): on the Organizations screen the bar names the Organization
  alone (#3327)."""
  page = opened(stand, size, scheme, NOW, "#/projects")
  page.locator("#projects:not([hidden]) #projects-split:not([data-loading])").wait_for()
  page.locator("#projects-rows [data-kind]:not([data-kind=placeholder]), #projects-rows .nk-pane-none").first.wait_for(state="attached")
  return page


def item_ready(page, name):
  """The item is drawn: its name, then its Open (an Organization's, a Project's or a team's)."""
  page.locator("#org-name", has_text=name).wait_for()
  page.locator('#org-one [data-role^="open"]').first.wait_for()


def name(step, size, scheme="light"):
  return baseline.split_name(f"organizations-{step}", size, scheme)


def still(page):
  page.evaluate("document.activeElement && document.activeElement.blur()")


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("size", [PHONE, DESK])
def test_the_list_names_each_organization_the_person_s_role_and_its_counts_beside_the_chosen_one(still_page, size, scheme):
  """#3327: one tab, Organizations; a row per Organization of /v1/me, the person's role and its counts; the item its counts,
  Open first and filled, its command and one line, no link cards; the bar names the Organization alone."""
  opened, expect = still_page
  stand = org_stand(me=BOTH)
  page = opened_on(opened, stand, size, route="#/organizations", scheme=scheme)
  assert page.url.endswith("#/organizations")
  expect(page.locator('#tabs [data-tab="organizations"]')).to_have_attribute("aria-current", "page")
  expect(page.locator("#reef-tabs [data-own]")).to_have_count(1)
  expect(page.locator('#reef-tabs [data-own="organizations"]')).to_be_visible()
  rows = page.locator("#org-rows [data-kind=organization]")
  expect(rows.locator(".nk-pane-row-name")).to_have_text(["examplecurrent", "other"])
  expect(page.locator(f'#org-rows [data-id="{ORG}"] .nk-pane-row-meta')).to_have_text("you are administrator · 5 Projects · 4 teams · 5 Environments")
  expect(page.locator(f'#org-rows [data-id="{OTHER}"] .nk-pane-row-meta')).to_have_text("you are member · 1 Project · 1 team · 0 Environments")
  # The bar's context is the Organization alone: nothing here depends on the active Project.
  expect(page.locator("#context-crumb .context-part")).to_have_count(1)
  expect(page.locator('#context-crumb [aria-current="true"] .context-part-name')).to_have_text("example")
  # No New organization: can-i at the instance says no (the stand's default), and the screen asked it as the CLI does.
  assert {"verb": "create", "reef": "tenancy", "kinds": "organizations"} in stand.sent("POST", "/v1/authorization/can-i")
  if size == DESK:
    # The first Organization is chosen beside the list: New Project into it, which can-i allows there (#3509).
    expect(page.locator("#shell-fab")).to_have_attribute("aria-label", "New Project")
  else:
    expect(page.locator("#shell-fab-zone")).to_be_hidden()
  if size == DESK:
    item_ready(page, "example")
    expect(page.locator("#org-item-line")).to_have_text("Organization · you are administrator")
    expect(page.locator("#org-facts dt")).to_have_text(["Projects", "Teams", "Environments"])
    expect(page.locator("#org-facts dd")).to_have_text(["5", "4", "5"])
    expect(page.locator("#org-one .projects-actions [data-role]")).to_have_count(1)
    expect(page.locator('#org-one [data-role="open-org"]')).to_have_class("nk-button nk-bar-button")
    expect(page.locator("#org-main .projects-rule")).to_have_text("Open example to see its Projects, its Teams, its Environments and its Admin access, each in a tab.")
    shows_command(page, expect, "#org-one", "nereus organization get example")
    expect(page.locator("#org-main .nk-card")).to_have_count(0)
  else:
    assert page.locator("#org-one").is_hidden() or page.locator("#org-split").get_attribute("data-pane") == "list"
  assert "example.com" not in page.locator("#organizations").inner_text()
  baseline.assert_no_overflow(page)
  still(page)
  baseline.matches(page, name("list", size, scheme))


@pytest.mark.parametrize("size", [PHONE, DESK])
def test_new_organization_shows_only_to_who_may_create_one_and_opens_the_one_made(still_page, size):
  """ADR 0040: can-i create tenancy/organizations at the instance; the body `nereus org create` sends; the new one chosen."""
  opened, expect = still_page
  stand = org_stand()
  stand.can[("organizations", None)] = (200, {"allowed": True})
  page = opened_on(opened, stand, size, route="#/organizations")
  if size == DESK:
    # The first Organization is chosen beside the list: the dial, New Project into it, then New organization (#3509).
    expect(page.locator("#shell-fab")).to_have_attribute("aria-label", "Create")
    page.locator("#shell-fab").click()
    expect(page.locator("#shell-fab-items .nk-fab-menu-item")).to_have_text(["New Project", "New organization"])
    page.locator("#shell-fab-items .nk-fab-menu-item", has_text="New organization").click()
  else:
    expect(page.locator("#shell-fab")).to_have_attribute("aria-label", "New organization")
    page.locator("#shell-fab").click()
  sheet = page.locator(".nk-sheet")
  expect(sheet.locator(".nk-sheet-title")).to_have_text("New organization")
  sheet.locator('input[name="name"]').fill("acme")
  expect(sheet.locator(".nk-term")).to_have_count(0)
  sheet.locator('[data-act="cli"]').click()
  expect(page.locator(".nk-cli .nk-term")).to_contain_text("nereus org create acme")
  page.keyboard.press("Escape")
  expect(page.locator(".nk-cli")).to_have_count(0)
  sheet.locator('[data-act="ok"]').click()
  page.wait_for_function("(want) => window.location.hash === want", arg="#/organizations/organizations/org-6d6d6d6d6d")
  assert stand.sent("POST", "/v1/tenancy/organizations") == [{"name": "acme", "spec": {}}]
  expect(page.locator("#org-rows [data-kind=organization] .nk-pane-row-name")).to_have_text(["examplecurrent", "acme"])
  item_ready(page, "acme")
  # Opened, on an opened Organization's tabs, the FAB is New Project's own, never New organization.
  page.locator('#org-one [data-role="open-org"]').click()
  page.wait_for_function("(want) => window.location.hash === want", arg="#/organizations/open/org-6d6d6d6d6d")
  expect(page.locator("#org-rows .nk-pane-none")).to_have_text("No Project yet.")


@pytest.mark.parametrize("size", [PHONE, DESK])
def test_open_makes_the_organization_s_tabs_and_back_returns_to_the_list_with_it_chosen(still_page, size):
  """#3327: Projects · 5, Teams · 4, Environments · 5 and Admin access; the title its name with the back arrow and
  "Organization"; back returns to the list, the Organization chosen and its Open focused."""
  opened, expect = still_page
  stand = org_stand(me=BOTH)
  page = opened_on(opened, stand, size, route=f"#/organizations/organizations/{ORG}")
  item_ready(page, "example")
  page.locator('#org-one [data-role="open-org"]').click()
  page.wait_for_function("(want) => window.location.hash === want", arg=OPENED)
  expect(page.locator("#app-title")).to_have_text("example")
  expect(page.locator("#app-subtitle")).to_have_text("Organization")
  expect(page.locator("#app-back")).to_be_visible()
  expect(page.locator("#app-back")).to_be_focused()
  attributes = page.locator("#reef-tabs [data-own]")
  expect(attributes).to_have_count(4)
  for at, (tab, count) in enumerate([("projects", "5"), ("teams", "4"), ("environments", "5"), ("admins", None)]):
    expect(attributes.nth(at)).to_have_attribute("data-own", tab)
    if count:
      expect(attributes.nth(at).locator(".tab-count")).to_have_text(count)
  # The bar names the opened Organization alone, the current one now.
  expect(page.locator("#context-crumb .context-part")).to_have_count(1)
  expect(page.locator("#org-rows [data-kind=project] .nk-pane-row-name")).to_have_text(TREE)
  # The Environments tab: its own and its Projects', never another Organization's.
  page.locator('#reef-tabs [data-own="environments"]').click()
  page.wait_for_function("(want) => window.location.hash === want", arg=f"{OPENED}/environments")
  expect(page.locator("#org-rows [data-kind=environment] .nk-pane-row-name")).to_have_text(["api-dev", "checkout-dev", "org-wide", "pay-dev", "shared-qa"])
  # Admin access (#3294): the stand answers no holders, so one line in the list, never an empty list.
  page.locator('#reef-tabs [data-own="admins"]').click()
  page.wait_for_function("(want) => window.location.hash === want", arg=f"{OPENED}/admin-access")
  expect(page.locator("#org-rows .nk-pane-none")).to_be_visible()
  page.locator("#app-back").click()
  page.wait_for_function("(want) => window.location.hash === want", arg="#/organizations/organizations/" + ORG)
  if size == DESK:
    expect(page.locator('#org-one [data-role="open-org"]')).to_be_focused()
    expect(page.locator("#app-back")).to_be_hidden()


@pytest.mark.parametrize("size", [PHONE, DESK])
def test_a_project_and_a_team_open_on_their_screens_and_back_returns_to_the_tab_and_item(still_page, size):
  """#3327: the opened Organization's rows and items are the Projects screen's: a Project's counts, Open first and
  filled, its command; a team's lead and members, Open. Each Open goes to its own screen; its back arrow returns here."""
  opened, expect = still_page
  stand = org_stand()
  page = opened_on(opened, stand, size, route=f"{OPENED}/projects/{PAY}")
  item_ready(page, "payments")
  expect(page.locator("#org-item-line")).to_have_text("Project of example")
  expect(page.locator("#org-facts dd")).to_have_text(["2", "2", "3"])
  expect(page.locator('#org-one [data-role="open"]')).to_have_class("nk-button nk-bar-button")
  shows_command(page, expect, "#org-one", "nereus project get example/payments")
  expect(page.locator("#org-main .nk-card")).to_have_count(0)
  assert "example.com" not in page.locator("#organizations").inner_text()
  baseline.assert_no_overflow(page)
  still(page)
  baseline.matches(page, name("project", size))
  page.locator('#org-one [data-role="open"]').click()
  page.wait_for_function("(want) => window.location.hash === want", arg=f"#/projects/projects/{PAY}")
  expect(page.locator('#tabs [data-tab="projects"]')).to_have_attribute("aria-current", "page")
  expect(page.locator("#projects .nk-itab-head h1")).to_have_text("payments")
  page.locator("#app-back").click()
  page.wait_for_function("(want) => window.location.hash === want", arg=f"{OPENED}/projects/{PAY}")
  expect(page.locator('#tabs [data-tab="organizations"]')).to_have_attribute("aria-current", "page")
  item_ready(page, "payments")
  # Back here, the item's Open takes the focus again (#3327).
  expect(page.locator(f'#org-one [data-role="open"][data-project="{PAY}"]')).to_be_focused()
  # The Teams tab: every team of the Organization, its own and its Projects', each with where it is, its lead and members.
  page.locator('#reef-tabs [data-own="teams"]').click()
  page.wait_for_function("(want) => window.location.hash === want", arg=f"{OPENED}/teams")
  expect(page.locator("#org-rows [data-kind=team] .nk-pane-row-name")).to_have_text(["administrators", "checkout", "payments", "payments-oncall"])
  expect(page.locator(f'#org-rows [data-id="{PAYMENTS}"] .nk-pane-row-meta')).to_have_text("payments · Lead dora-lima · 3 members")
  expect(page.locator(f'#org-rows [data-id="{ADMINS}"] .nk-pane-row-meta')).to_have_text("example · No lead · 1 member")
  page.locator(f'#org-rows [data-id="{ONCALL}"]').click()
  item_ready(page, "payments-oncall")
  expect(page.locator("#org-item-line")).to_have_text("Team of payments")
  if size == PHONE:
    baseline.assert_no_overflow(page)
    still(page)
    baseline.matches(page, name("opened", size))
  page.locator('#org-one [data-role="open-team"]').click()
  page.wait_for_function("(want) => window.location.hash === want", arg=f"#/teams/open/{ONCALL}")
  expect(page.locator('#tabs [data-tab="teams"]')).to_have_attribute("aria-current", "page")
  page.locator("#app-back").click()
  page.wait_for_function("(want) => window.location.hash === want", arg=f"{OPENED}/teams/{ONCALL}")
  item_ready(page, "payments-oncall")
  expect(page.locator(f'#org-one [data-role="open-team"][data-team="{ONCALL}"]')).to_be_focused()


# An opened Organization's item, its Open, a read of the screen it opens and that screen's frame. The Teams screen alone
# reads the invitations; the Projects screen's reads are the Organizations' own, so a hold is armed with nothing in flight.
LEFT = [("projects", PAY, "open", "/v1/environment/environments", "#projects-split"), ("teams", ONCALL, "open-team", "/v1/authentication/invitations", "#teams-split")]


def left_while_reading(opened, expect, stand, kind, item, role, read, gone=False):
  """The item's Open pressed with a read of its screen held, then the browser's back: the Organization again, the item's
  Open focused, the screen left still reading. With gone, the item is deleted before its screen reads the lists."""
  page = opened_on(opened, stand, DESK, route=f"{OPENED}/{kind}/{item}")
  page.locator(f'#org-one [data-role="{role}"]').wait_for()
  page.wait_for_load_state("networkidle")
  late = stand.hold_once("GET", read)
  if gone:
    rows = stand.projects if kind == "projects" else stand.teams
    rows[:] = [each for each in rows if each["metadata"]["name"] != item]
  page.locator(f'#org-one [data-role="{role}"]').click()
  page.wait_for_function("(want) => window.location.hash === want", arg=f"#/projects/projects/{item}" if kind == "projects" else f"#/{kind}/open/{item}")
  page.go_back()
  page.wait_for_function("(want) => window.location.hash === want", arg=f"{OPENED}/{kind}/{item}")
  again = page.locator(f'#org-one [data-role="{role}"][data-{"project" if kind == "projects" else "team"}="{item}"]')
  expect(again).to_be_focused()
  return page, late, again


@pytest.mark.parametrize("kind, item, role, read, frame", LEFT, ids=["project", "team"])
def test_a_screen_left_while_it_reads_never_takes_the_focus_from_the_item_s_open(still_page, kind, item, role, read, frame):
  """#3471: a Project's and a team's screen give the focus to the shell's back arrow once they have read what they
  show. Left before that (the browser's back), the screen draws its late answer hidden, and the arrow, which the opened
  Organization shows too, never takes the focus the item's Open got back."""
  opened, expect = still_page
  stand = org_stand()
  page, late, again = left_while_reading(opened, expect, stand, kind, item, role, read)
  expect(page.locator(frame)).to_have_attribute("data-loading", "")
  late.set()
  # The screen left ends its loading as it draws what it read.
  expect(page.locator(frame)).not_to_have_attribute("data-loading", "")
  expect(again).to_be_focused()


@pytest.mark.parametrize("kind, item, role, read, frame", LEFT, ids=["project", "team"])
def test_a_screen_left_while_it_reads_an_item_gone_keeps_the_address_and_says_nothing(still_page, kind, item, role, read, frame):
  """#3471: the late answer no longer lists the Project or the team opened. The screen left, hidden, neither replaces
  the address (a reload would land on it) nor shows its snack over the Organization, and takes no focus."""
  opened, expect = still_page
  stand = org_stand()
  page, late, again = left_while_reading(opened, expect, stand, kind, item, role, read, gone=True)
  expect(page.locator(frame)).to_have_attribute("data-loading", "")
  late.set()
  expect(page.locator(frame)).not_to_have_attribute("data-loading", "")
  expect(page).to_have_url(f"{stand.url}/{OPENED}/{kind}/{item}")
  expect(page.locator(".nk-snack")).to_have_count(0)
  expect(again).to_be_focused()


def test_a_step_back_kept_for_one_project_or_team_never_leads_another_back(still_page):
  """#3327: a Project and a team opened from an Organization, left by the browser's back; another opened later by its
  link returns to its own screen's list, never to the Organization's old hash."""
  opened, expect = still_page
  stand = org_stand()
  page = opened_on(opened, stand, DESK, route=f"{OPENED}/projects/{PAY}")
  item_ready(page, "payments")
  page.locator('#org-one [data-role="open"]').click()
  page.wait_for_function("(want) => window.location.hash === want", arg=f"#/projects/projects/{PAY}")
  page.go_back()
  page.wait_for_function("(want) => window.location.hash === want", arg=f"{OPENED}/projects/{PAY}")
  page.evaluate("(hash) => { window.location.hash = hash; }", f"#/projects/projects/{CHECKOUT}")
  expect(page.locator("#projects .nk-itab-head h1")).to_have_text("checkout")
  page.locator("#app-back").click()
  page.wait_for_function("(want) => window.location.hash === want", arg="#/projects")
  page.evaluate("(hash) => { window.location.hash = hash; }", f"{OPENED}/teams/{ONCALL}")
  item_ready(page, "payments-oncall")
  page.locator('#org-one [data-role="open-team"]').click()
  page.wait_for_function("(want) => window.location.hash === want", arg=f"#/teams/open/{ONCALL}")
  page.go_back()
  page.wait_for_function("(want) => window.location.hash === want", arg=f"{OPENED}/teams/{ONCALL}")
  page.evaluate("(hash) => { window.location.hash = hash; }", f"#/teams/open/{PAYMENTS}")
  expect(page.locator("#app-title")).to_have_text("payments")
  page.locator("#app-back").click()
  page.wait_for_function("(want) => window.location.hash === want", arg=f"#/teams/teams/{PAYMENTS}")


def test_with_no_environment_reef_an_organization_opened_on_its_environments_lands_on_its_projects(still_page):
  """#3327: an instance that serves no Environments has no Environments tab to land on."""
  opened, expect = still_page
  stand = org_stand()
  stand.reads["/v1/environment/environments"] = (404, {"error": {"code": "ReefMissing", "message": "no environment Reef"}})
  page = opened(stand, DESK, "light", NOW, f"{OPENED}/environments")
  # The Projects tab is the opened Organization's own address, with no tab in it.
  page.wait_for_function("(want) => window.location.hash === want", arg=OPENED)
  expect(page.locator('#reef-tabs [data-own="projects"]')).to_have_attribute("aria-selected", "true")
  expect(page.locator('#reef-tabs [data-own="environments"]')).to_have_count(0)


@pytest.mark.parametrize("route", [f"#/organizations/open/org-gone000000/teams", "#/organizations/open/constructor"])
def test_an_organization_the_person_is_not_in_shows_a_snack_and_lands_on_the_list(still_page, route):
  opened, expect = still_page
  page = opened_on(opened, Stand(me=BOTH), DESK, route=route)
  page.wait_for_function("() => window.location.hash === '#/organizations'")
  expect(page.locator(".nk-snack")).to_contain_text("No Organization")
  expect(page.locator("#org-rows [data-kind=organization]")).to_have_count(2)


def test_the_routes_of_3259_open_the_organization_on_the_same_tab_and_item(still_page):
  opened, expect = still_page
  page = opened_on(opened, org_stand(), DESK, route=f"#/organizations/{ORG}/projects/{PAY}")
  page.wait_for_function("(want) => window.location.hash === want", arg=f"{OPENED}/projects/{PAY}")
  item_ready(page, "payments")


def in_pane(stop, box):
  return box["x"] <= stop["x"] < box["x"] + box["width"] and box["y"] <= stop["y"] < box["y"] + box["height"]


def test_on_the_narrowest_desktop_the_list_sits_beside_the_project_and_the_keyboard_reads_the_list_first(still_page):
  """#2894: at 1280 px an opened Organization's Projects beside the chosen Project; Tab goes through the bar, then every
  control of the list, then the Project's (its Open first), each focus visible and on screen."""
  opened, expect = still_page
  page = opened_on(opened, Stand(), NARROW_DESK)
  item_ready(page, "checkout")
  expect(page.locator("#org-split")).to_have_attribute("data-panes", "two")
  listed, one = page.locator("#org-list").bounding_box(), page.locator("#org-one").bounding_box()
  assert listed["x"] + listed["width"] <= one["x"] and one["x"] + one["width"] <= NARROW_DESK[0]
  stops = baseline.tabbed(page)
  baseline.assert_focus_shows(stops)
  # The screen's tabs (#3259), the list's head (refresh, the filter), its rows, the edge, then the Project's.
  baseline.keys_in_order(stops, "jump-open", "org-filter", "button kind=project", "org-edge", "button role=open", "org-hide", "org-close")
  # The shell's refresh (#3511), which has no id, is the stop before the filter.
  keys = [stop["key"] for stop in stops]
  assert keys[keys.index("org-filter") - 1] == "button", keys
  # The list's controls, then the Project's: no stop of the list after the first of the item.
  panes = ["list" if in_pane(stop, listed) else "one" for stop in stops if in_pane(stop, listed) or in_pane(stop, one)]
  assert panes == sorted(panes), panes
  baseline.assert_no_overflow(page)
  still(page)
  baseline.matches(page, name("list", NARROW_DESK))


def test_on_a_phone_a_tap_opens_the_project_and_the_back_arrow_the_list(still_page):
  opened, expect = still_page
  stand = Stand()
  page = opened_on(opened, stand, PHONE)
  page.locator(f'#org-rows [data-id="{PAY}"]').click()
  item_ready(page, "payments")
  expect(page.locator("#org-split")).to_have_attribute("data-pane", "item")
  page.locator("#app-back").click()
  expect(page.locator("#org-split")).to_have_attribute("data-pane", "list")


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


def test_new_project_sends_the_clis_body_and_opens_it_once_the_list_is_read_again(still_page):
  opened, expect = still_page
  stand = Stand()
  page = opened_on(opened, stand, DESK)
  item_ready(page, "checkout")
  # One action: the plus, New Project its label, acts at once (#3509) (#3293 moved the team's actions to the Teams screen).
  expect(page.locator("#shell-fab")).to_have_attribute("aria-label", "New Project")
  page.locator("#shell-fab").click()
  sheet = page.locator(".nk-sheet")
  sheet.locator('input[name="name"]').fill("Bad Name")
  sheet.locator('[data-act="ok"]').click()
  expect(sheet.locator(".nk-field-error")).to_contain_text("lowercase letters")
  assert stand.sent("POST", "/v1/tenancy/projects") == []
  sheet.locator('input[name="name"]').fill("ledger")
  expect(sheet.locator(".nk-term")).to_have_count(0)
  sheet.locator('[data-act="cli"]').click()
  expect(page.locator(".nk-cli .nk-term")).to_contain_text(f"nereus proj create ledger \\\n    --parent organization/{ORG}")
  page.keyboard.press("Escape")
  expect(page.locator(".nk-cli")).to_have_count(0)
  sheet.locator('[data-act="ok"]').click()
  expect(page.locator("#org-name")).to_have_text("ledger")
  assert stand.sent("POST", "/v1/tenancy/projects") == [{"name": "ledger", "spec": {"parent": {"kind": "Organization", "id": ORG}}}]
  assert page.url.endswith(f"{OPENED}/projects/prj-5c5c5c5c5c")


def test_no_new_project_when_can_i_says_no(still_page):
  opened, expect = still_page
  stand = Stand(can={("projects", ORG): (200, {"allowed": False})})
  page = opened_on(opened, stand, DESK, route=f"{OPENED}/projects/{PAY}")
  item_ready(page, "payments")
  assert page.locator("#shell-fab-zone").is_hidden()


def test_with_no_organization_in_me_there_is_no_destination(still_page):
  opened, expect = still_page
  stand = Stand(me={key: value for key, value in ME.items() if key != "organizations"})
  page = opened(stand, PHONE, "light", NOW)
  page.locator("#tabs:not([hidden])").wait_for()
  assert page.locator('#tabs [data-tab="organizations"]').count() == 0
  assert stand.got("/v1/tenancy/projects") == []


def test_the_language_pill_redraws_the_screen(still_page):
  opened, expect = still_page
  page = opened_on(opened, Stand(), DESK, route=f"{OPENED}/projects/{PAY}")
  item_ready(page, "payments")
  page.locator('[data-language="pt-BR"]').first.dispatch_event("click")
  expect(page.locator("#org-facts dt")).to_have_text(["Times", "Subprojetos"])
  expect(page.locator('#org-one [data-role="open"]')).to_have_text("Abrir")
  expect(page.locator('#org-one [data-act="cli"]')).to_have_attribute("aria-label", "Mostrar o comando da CLI")
  expect(page.locator('#reef-tabs [data-own="projects"]')).to_contain_text("Projetos")
  expect(page.locator('#tabs [data-tab="organizations"] .label')).to_have_text("Organizações")


def until(page, check, tries=50):
  """Polls a check in the page (wait_for_function evaluates a string, which the portal's CSP refuses)."""
  for _ in range(tries):
    if page.evaluate(check):
      return
    page.wait_for_timeout(100)
  pytest.fail(f"never true: {check}")


def test_new_project_goes_to_the_organization_it_was_opened_for_and_names_it(still_page):
  opened, expect = still_page
  stand = Stand(me={**ME, "organizations": [*ME["organizations"], {"id": OTHER, "name": "other", "teams": []}]})
  page = opened_on(opened, stand, DESK)
  item_ready(page, "checkout")
  # One action: the plus, New Project its label, acts at once (#3509) (#3293 moved the team's actions to the Teams screen).
  expect(page.locator("#shell-fab")).to_have_attribute("aria-label", "New Project")
  page.locator("#shell-fab").click()
  sheet = page.locator(".nk-sheet")
  expect(sheet.locator(".nk-sheet-title")).to_have_text("New Project in example")
  sheet.locator('input[name="name"]').fill("ledger")
  # The route changes to another Organization while the sheet is open.
  other = f"#/organizations/open/{OTHER}"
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


def test_new_project_reads_me_again_so_the_context_follows(still_page):
  """Leave reads /v1/me again too, on the Teams screen (#3293, test_teams_browser.py)."""
  opened, expect = still_page
  stand = Stand()
  page = opened_on(opened, stand, DESK, route=f"{OPENED}/projects/{PAY}")
  item_ready(page, "payments")
  # A new Project reads /v1/me and the tree again, so the context's panel lists it.
  reads = len(stand.got("/v1/me"))
  # One action: the plus, New Project its label, acts at once (#3509) (#3293 moved the team's actions to the Teams screen).
  expect(page.locator("#shell-fab")).to_have_attribute("aria-label", "New Project")
  page.locator("#shell-fab").click()
  page.locator('.nk-sheet input[name="name"]').fill("ledger")
  page.locator('.nk-sheet [data-act="ok"]').click()
  expect(page.locator("#org-name")).to_have_text("ledger")
  assert len(stand.got("/v1/me")) > reads
  panel = open_panel(page)
  expect(panel.locator(".nk-picker-list .nk-pick-title")).to_have_text(["All Projects", "checkout", "ledger", "payments"])


def test_a_project_created_as_the_person_leaves_an_organization_gone_never_brings_them_back(still_page):
  """#3511: the person leaves while the create is sent, and is no longer in the Organization once /v1/me is read again: the
  screen left, hidden, writes no address."""
  opened, expect = still_page
  stand = Stand()
  page = opened_on(opened, stand, DESK, route=f"{OPENED}/projects/{PAY}")
  item_ready(page, "payments")
  page.wait_for_load_state("networkidle")
  sent = stand.hold("POST", "/v1/tenancy/projects")
  page.locator("#shell-fab").click()
  page.locator('.nk-sheet input[name="name"]').fill("ledger")
  page.locator('.nk-sheet [data-act="ok"]').click()
  # The sheet holds while the create runs (#4471): the address is what leaves the screen under it.
  expect(page.locator(".nk-sheet")).to_have_attribute("data-holding", "")
  page.evaluate("() => { window.location.hash = '#/teams'; }")
  expect(page.locator("#teams")).to_be_visible()
  expect(page.locator("#teams-rows [data-kind=team]").first).to_be_visible()
  stand.me = {**ME, "organizations": [{"id": OTHER, "name": "other", "teams": []}]}
  stand.reads["/v1/tenancy/projects"] = (200, {"items": []})
  reads = len(stand.got("/v1/me"))
  sent.set()
  # Read with the lists, then once more for the context.
  for _ in range(100):
    if len(stand.got("/v1/me")) >= reads + 2:
      break
    page.wait_for_timeout(50)
  assert len(stand.got("/v1/me")) >= reads + 2
  page.wait_for_timeout(500)
  expect(page.locator("#teams")).to_be_visible()
  expect(page).to_have_url(f"{stand.url}/#/teams")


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
# sideways scroll. From 840 px the bar is one row (#4691): the screen's name comes after the path, on its line.
CRUMB_FITS = """(width) => {
  const box = (el) => el.getBoundingClientRect();
  const shows = (id) => document.getElementById(id).checkVisibility();
  const path = box(document.getElementById("app-path")), head = box(document.getElementById("app-head"));
  const start = shows("menu") ? box(document.getElementById("menu")).right : path.left;
  const end = shows("avatar") ? box(document.getElementById("avatar")).left : Math.min(width, path.right);
  const parts = [...document.querySelectorAll("#context-crumb .context-part")].filter((el) => el.checkVisibility());
  const names = [...document.querySelectorAll("#context-crumb .context-part-name")].filter((el) => el.checkVisibility());
  const row = width >= 840;
  // An opened Project has its name in its own header (#4869): the bar has the way back there.
  const named = box(document.getElementById("app-title")), title = named.width ? named : box(document.getElementById("app-back")), search = box(document.getElementById("jump-open"));
  // A pixel of room for the sub-pixel widths the flex layout gives.
  return parts.length > 1 && (row ? head.left >= path.right - 1 && Math.abs(head.top - path.top) <= 1 : head.top >= path.bottom - 1)
    && parts.every((el) => { const b = box(el); return b.left >= start - 1 && b.right <= end + 1 && b.top >= path.top - 1 && b.bottom <= path.bottom + 1 && b.width >= 44 && b.height >= 44; })
    && names.every((el) => el.scrollWidth <= el.clientWidth + 1)
    && title.width > 0 && title.top >= head.top - 1 && title.bottom <= head.bottom + 1 && title.right <= search.left + 1
    && (!named.width || parseFloat(getComputedStyle(document.getElementById("app-title")).fontSize) >= (row ? 17 : 20))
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
  page = context_on(opened, stand, size)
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
  # The Projects list's own New Project (#3434), drawn once can-i says yes.
  if size == PHONE:
    expect(page.locator("#shell-fab")).to_have_attribute("aria-label", "New Project")
  else:
    expect(page.locator("#projects-list .nk-data-table-tools [data-role]")).to_have_text(["New Project"])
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
  assert page.url.endswith("#/projects")
  # Picking the other opens it on the Organizations screen (#3327), its own Projects, and keeps it in this browser.
  panel.locator(".nk-picker-org").click()
  orgs_found.nth(1).click()
  expect(panel).to_have_count(0)
  page.locator("#org-title", has_text="other").wait_for()
  assert page.url.endswith(f"#/organizations/open/{OTHER}")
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
  page = context_on(opened, stand, size, scheme=scheme)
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
  expect(crumb.locator(".context-part-name:visible")).to_have_text(["example", "payments", "payments-api"] if size == DESK else ["example", "…", "payments-api"])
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


# Keeps in window.__seen every distinct state the Environments screen held once its skeleton was gone: the bar's current
# part, the names the list shows and whether it says there is none. An observer's turn comes before the next paint, so
# nothing a person could see is missed.
SEEN = """
window.__seen = [];
new MutationObserver(() => {
  const screen = document.getElementById("environments"), split = document.getElementById("env-split");
  if (!screen || !split || screen.hidden || split.hasAttribute("data-loading")) {
    return;
  }
  const crumb = document.querySelector('#context-crumb:not([hidden]) [aria-current="true"] .context-part-name');
  const rows = document.getElementById("env-rows");
  const now = JSON.stringify({
    crumb: crumb ? crumb.textContent : null,
    names: rows.hidden ? [] : [...rows.querySelectorAll(".nk-pane-row-name")].map((each) => each.textContent.trim()),
    none: !document.getElementById("env-empty").hidden,
  });
  if (window.__seen.at(-1) !== now) {
    window.__seen.push(now);
  }
}).observe(document, { subtree: true, childList: true, attributes: true, characterData: true });
"""
TREE_AT, ENVIRONMENTS_AT, WORKLOADS_AT = "/v1/tenancy/projects", "/v1/environment/environments", "/v1/environment/workloads"


def listed(page):
  """Waits for the Environments' first answer on the screen: the skeleton (four rows of its own) is gone."""
  page.locator("#environments:not([hidden]) #env-split:not([data-loading])").wait_for()


def crumb_says(page, name):
  """Waits for the bar's current part to read name, for as long as a page takes to load."""
  page.locator('#context-crumb [aria-current="true"] .context-part-name', has_text=name).wait_for()


def test_the_active_project_holds_across_reloads_and_the_environments_list_only_its_own(still_page):
  """#3292: the Environments whose spec.owner is exactly the active Project (ADR 0041, never a sub-project's); All
  Projects lists them all; the choice holds across a reload, and a kept id the tree no longer lists reads as All Projects."""
  opened, expect = still_page
  stand = tree_stand()
  page = opened(stand, DESK, "light", NOW, "#/environments")
  names = page.locator("#environments .nk-pane-row-name")
  listed(page)
  expect(names).to_have_count(3)
  panel = open_panel(page)
  panel.locator(f'.nk-pick-choose[data-id="{PAY}"]').click()
  expect(names).to_have_text(["pay-dev"])
  page.reload()
  crumb_says(page, "payments")
  listed(page)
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
  crumb_says(page, "All Projects")
  listed(page)
  expect(page.locator('#context-crumb [aria-current="true"] .context-part-name')).to_have_text("All Projects")
  expect(names).to_have_count(3)


@pytest.mark.parametrize("held", [TREE_AT, ENVIRONMENTS_AT, WORKLOADS_AT])
@pytest.mark.parametrize("kept", [PAY, "prj-gone000000"])
def test_a_reload_never_lists_another_projects_environments_whichever_answer_comes_last(still_page, kept, held):
  """#4351: after a reload, with each answer of the load held in turn until the others are drawn, the list never holds
  an Environment outside the Project the bar names."""
  opened, expect = still_page
  stand = tree_stand()
  page = opened(stand, DESK, "light", NOW, "#/environments")
  listed(page)
  page.evaluate(f"window.localStorage.setItem('nereus.project', JSON.stringify({{'{ORG}': '{kept}'}}))")
  page.add_init_script(SEEN)
  # The first page reads the tree a second time once its rows are drawn: held by mistake, that one would let the reload's go.
  for _ in range(600):
    if len(stand.got(TREE_AT)) >= 2:
      break
    page.wait_for_timeout(50)
  assert len(stand.got(TREE_AT)) >= 2
  asked = len(stand.got(held))
  gate = stand.hold_once("GET", held)
  page.reload()
  name = "payments" if kept == PAY else "All Projects"
  # The held read was asked, and what the others brought is on the screen.
  for _ in range(600):
    if len(stand.got(held)) > asked:
      break
    page.wait_for_timeout(50)
  assert len(stand.got(held)) > asked
  if held == TREE_AT:
    listed(page)
  else:
    crumb_says(page, name)
    # What a slow answer leaves on the screen meanwhile is the skeleton, four rows of its own (the 4 of #4351).
    expect(page.locator("#env-split[data-loading] .nk-pane-row-name")).to_have_count(4)
  gate.set()
  crumb_says(page, name)
  listed(page)
  seen = [json.loads(each) for each in page.evaluate("window.__seen")]
  every = ["api-dev", "checkout-dev", "pay-dev"]
  # Before the tree answers the bar says "…" for the kept Project and the list holds its Environments alone: none for an
  # id no Project has.
  allowed = {name: ["pay-dev"] if kept == PAY else every, "…": ["pay-dev"] if kept == PAY else []}
  assert seen and all(each["crumb"] in allowed and sorted(each["names"]) == allowed[each["crumb"]] for each in seen), seen
  assert seen[-1]["crumb"] == name, seen
  if held == TREE_AT:
    assert seen[0]["crumb"] == "…", seen


def test_an_environment_outside_the_active_project_still_opens_and_the_search_reaches_it(still_page):
  """#3292: a link, a bookmark or Back to an Environment of another Project opens it beside the list, which stays the
  active Project's; the bar's search finds every Environment."""
  opened, expect = still_page
  stand = tree_stand()
  page = opened(stand, DESK, "light", NOW, "#/environments")
  names = page.locator("#environments .nk-pane-row-name")
  listed(page)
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
  crumb_says(page, "All Projects")
  listed(page)
  expect(page.locator('#context-crumb [aria-current="true"] .context-part-name')).to_have_text("All Projects")
  expect(page.locator("#environments .nk-pane-row-name")).to_have_count(3)
  stored(page, "nereus.project", {ORG: PAY})


@pytest.mark.parametrize("width", [768, 1024])
def test_a_deep_path_folds_on_a_narrow_desktop_when_it_does_not_fit(still_page, width):
  """#3292: from 600 px the whole path shows when it fits; when its parts do not fit, it folds as on a phone."""
  opened, expect = still_page
  stand = tree_stand()
  page = context_on(opened, stand, (width, 900))
  panel = open_panel(page)
  page.locator("#context-find").fill("webhooks")
  panel.locator(f'.nk-pick-choose[data-id="{HOOKS}"]').click()
  expect(page.locator('#context-crumb [aria-current="true"] .context-part-name')).to_have_text("webhooks")
  crumb_fits(page, (width, 900))


@pytest.mark.parametrize("lang", ["en", "pt-BR"])
@pytest.mark.parametrize("case", ["all", "project", "deep"])
@pytest.mark.parametrize("width", [600, 768, 900])
def test_the_context_is_whole_on_a_tablet_with_all_projects_a_project_open_and_a_deep_path(still_page, width, case, lang):
  """#3312: from 600 to 900 px every part of the context is whole inside its box and the window, whatever the Project
  (All Projects, one open on its detail, a three-level path) and the language; the search never takes its room."""
  opened, expect = still_page
  size = (width, 900)
  route = {"all": "#/projects", "project": f"#/projects/projects/{PAY}", "deep": f"#/projects/projects/{HOOKS}"}[case]
  page = opened(tree_stand(), size, "light", NOW, route)
  page.locator("#projects:not([hidden]) #projects-split:not([data-loading])").wait_for()
  if lang == "pt-BR":
    page.locator('[data-language="pt-BR"]').first.dispatch_event("click")
  crumb = page.locator("#context-crumb")
  expect(crumb).to_be_visible()
  if case != "all":
    # The route alone never makes the Project active: pick it from the panel.
    panel = open_panel(page)
    page.locator("#context-find").fill("webhooks" if case == "deep" else "payments")
    panel.locator(f'.nk-pick-choose[data-id="{HOOKS if case == "deep" else PAY}"]').click()
    page.locator(".nk-snack-close").click()
  crumb_fits(page, size)
  parts = crumb.locator(".context-part:visible")
  # The Organization, the parents (or their fold) and the Project: a deep path never loses a part. From 840 px it shares one row
  # with the screen's name and the search, so its parents fold first (#4691).
  expect(parts).to_have_count({"all": 2, "project": 2, "deep": 4 if width < 840 else 3}[case])
  want = {"all": {"en": "All Projects", "pt-BR": "Todos os Projects"}, "project": {"en": "payments", "pt-BR": "payments"}, "deep": {"en": "webhooks", "pt-BR": "webhooks"}}[case][lang]
  expect(crumb.locator('[aria-current="true"] .context-part-name')).to_have_text(want)
  if width == 768:
    still(page)
    # The Projects list's own New Project (#3434), drawn once can-i says yes.
    if case == "all":
      expect(page.locator("#shell-fab")).to_have_attribute("aria-label", "New Project" if lang == "en" else "Novo Projeto")
    baseline.matches(page, name(f"context-tablet-{case}-{lang}", size))


@pytest.mark.parametrize("width", [340, 360, 390, 412, 600, 768, 1024, 1440])
def test_the_bar_is_option_g_at_every_width(still_page, width):
  """#3323 (option G of the journey's mockup): the context's path on the bar's top row, whole while it fits and folded to
  `org / … / project` when it does not; under it the screen's name large, with the search as an icon that opens the field
  over that row (Esc or its close button closes it); nothing cut, 44 px targets and no sideways scroll at 340 to 1440 px,
  in both languages; the panel's Project details opens the active Project's detail."""
  opened, expect = still_page
  stand = tree_stand()
  size = (width, 844)
  page = context_on(opened, stand, size)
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
  names = crumb.locator(".context-part-name:visible").all_inner_texts()
  assert names in (["example", "payments", "payments-api", "webhooks"], ["example", "…", "webhooks"]), names
  if names[1] == "…":
    expect(crumb.locator('[data-kind="fold"]:visible')).to_have_attribute("aria-label", "Context: payments / payments-api")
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
  # The panel's targets, and its Project details: the active Project's detail on the Projects screen (#3326).
  panel = open_panel(page)
  targets_fit(page)
  details = panel.locator('[data-act="details"]')
  expect(details.locator("b")).to_have_text("payments › payments-api › webhooks")
  expect(details).to_have_attribute("href", f"#/projects/projects/{HOOKS}")
  details.click()
  expect(panel).to_have_count(0)
  page.wait_for_function("(want) => window.location.hash === want", arg=f"#/projects/projects/{HOOKS}")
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


def test_on_a_phone_with_the_drawer_an_item_keeps_the_menu_button_and_the_keyboard_follows_the_bar(still_page):
  """#3512 (NDS NV1): on a phone with the drawer, an item's bar keeps the menu button on its top row, and the account
  stays at the drawer's foot; Tab walks the menu button and the context, then the back arrow and the search."""
  opened, expect = still_page
  page = context_on(opened, Stand(me=BOTH), PHONE)
  # Once the count chose the menu's mode, or a later choice of the count turns the drawer back into the bar.
  page.locator("#tabs[data-ready]").wait_for(state="attached")
  # Through the portal's own switch, so the drawer's state follows the mode (#3336).
  page.evaluate("() => { window.nereusNav.choose('drawer'); document.getElementById('menu').hidden = false; }")
  expect(page.locator("#menu")).to_be_visible()
  expect(page.locator("#avatar")).to_be_hidden()
  page.locator(f'#projects-rows [data-id="{PAY}"]').click()
  page.locator("#projects .nk-itab-head h1", has_text="payments").wait_for()
  page.locator("#app-bar[data-back]").wait_for()
  expect(page.locator("#app-back")).to_be_visible()
  expect(page.locator("#menu")).to_be_visible()
  expect(page.locator("#avatar")).to_be_hidden()
  still(page)
  # The closed drawer's destinations, off screen, are off the keyboard's path (#3336).
  expect(page.locator("html")).to_have_attribute("data-nav", "drawer")
  expect(page.locator("#tabs")).to_have_attribute("inert", "")
  stops = baseline.tabbed(page)
  baseline.assert_focus_shows(stops)
  baseline.keys_in_order(stops, "menu", "button kind=org", "app-back", "jump-open")


def test_on_the_narrowest_desktop_the_context_is_in_the_bar_and_the_keyboard_reaches_it_before_the_account(still_page):
  """#2894, #3323: at 1280 px the bar's top row is the context, the path whole; Tab reaches it first, then the search's
  icon, the account at the menu's foot (the avatar is the phone's) and the screen (#3250: the menu before the content)."""
  opened, expect = still_page
  page = context_on(opened, Stand(me=BOTH), NARROW_DESK)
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
  baseline.keys_in_order(stops, "button kind=org", "button kind=all", "jump-open", "menu-account", "button role=new-project")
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
  # The Projects list's own New Project (#3434), drawn once can-i says yes.
  expect(page.locator("#projects-list .nk-data-table-tools [data-role]")).to_have_text(["New Project"])
  baseline.matches(page, name("context", NARROW_DESK))


def test_the_current_organization_follows_the_route_and_holds_on_other_screens(still_page):
  opened, expect = still_page
  stand = Stand(me=BOTH)
  # A link to an opened Organization makes it current.
  page = opened_on(opened, stand, DESK, route=f"#/organizations/open/{OTHER}")
  org_name = page.locator('#context-crumb [data-kind="org"] .context-part-name')
  expect(org_name).to_have_text("other")
  # Elsewhere it stays the last one chosen.
  page.evaluate("() => { window.location.hash = '#/profile/profile'; }")
  page.locator("#profile:not([hidden])").wait_for()
  expect(org_name).to_have_text("other")
  # The list marks the current one, and opens none (#3327).
  page.evaluate("() => { window.location.hash = '#/organizations'; }")
  page.locator(f'#org-rows [data-id="{OTHER}"] .projects-active').wait_for()
  expect(page.locator("#org-rows .projects-active")).to_have_count(1)
  assert page.url.endswith("#/organizations")
  expect(org_name).to_have_text("other")
  # A pick from another screen opens the Organization on the Organizations screen.
  page.evaluate("() => { window.location.hash = '#/profile/profile'; }")
  page.locator("#profile:not([hidden])").wait_for()
  panel = open_panel(page)
  panel.locator(".nk-picker-org").click()
  panel.locator(".nk-picker-orgs .nk-pick-choose", has_text="example").click()
  page.locator("#org-title", has_text="example").wait_for()
  assert page.url.endswith(f"#/organizations/open/{ORG}")


def test_a_kept_organization_the_person_left_gives_way_to_the_first(still_page):
  opened, expect = still_page
  stand = Stand(me=BOTH)
  page = opened(stand, DESK, "light", NOW, "#/profile/profile")
  page.locator("#profile:not([hidden])").wait_for()
  page.evaluate("() => { window.localStorage.setItem('nereus.organization', 'org-gone000000'); window.location.hash = '#/organizations'; }")
  page.locator(f'#org-rows [data-id="{ORG}"] .projects-active').wait_for()
  assert page.url.endswith("#/organizations")
  expect(page.locator('#context-crumb [data-kind="org"] .context-part-name')).to_have_text("example")
  stored(page, "nereus.organization", ORG)


def test_a_person_in_one_organization_has_nothing_to_change(still_page):
  opened, expect = still_page
  page = context_on(opened, Stand(), PHONE)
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


def test_an_opened_organization_s_tabs_each_have_their_url_and_a_reload_keeps_it(still_page):
  opened, expect = still_page
  page = opened_on(opened, org_stand(), DESK)
  tabs = page.locator("#reef-tabs [data-own]")
  expect(tabs).to_have_count(4)
  expect(page.locator('#reef-tabs [data-own="projects"]')).to_have_attribute("aria-selected", "true")
  # Admin access (#3294): a list as the other tabs, its line while the stand answers no holders.
  page.locator('#reef-tabs [data-own="admins"]').click()
  page.wait_for_url(f"**{OPENED}/admin-access")
  expect(page.locator("#org-rows .nk-pane-none")).to_be_visible()
  # A reload keeps the tab.
  page.reload()
  page.locator("#org-rows .nk-pane-none").wait_for()
  expect(page.locator('#reef-tabs [data-own="admins"]')).to_have_attribute("aria-selected", "true")
  page.locator('#reef-tabs [data-own="projects"]').click()
  page.wait_for_url(f"**{OPENED}")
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
  twisty = page.locator(f'#org-rows [data-node="{PAY}"] .nk-tree-fold')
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


def test_an_environment_s_item_names_the_projects_it_serves_and_opens_on_the_environments_screen(still_page):
  """#3327: an opened Organization's Environments tab, the Projects screen's item: when it expires, the Serves card, and a way to
  the Environments screen, where its whole detail is."""
  opened, expect = still_page
  page = opened_on(opened, org_stand(), DESK, route=f"{OPENED}/environments/shared-qa")
  page.locator("#org-name", has_text="shared-qa").wait_for()
  expect(page.locator("#org-item-line")).to_have_text("Never expires · vcluster")
  expect(page.locator(".projects-serves .nk-row-title")).to_have_text(["checkout", "payments"])
  page.locator('#org-one [data-role="env-screen"]').click()
  page.wait_for_url("**#/environments/shared-qa")


def test_a_project_offers_new_environment_with_the_project_chosen(still_page):
  opened, expect = still_page
  page = opened_on(opened, org_stand(), DESK, route=f"{OPENED}/projects/{LEDGER}")
  item_ready(page, "ledger")
  page.locator('#org-one [data-role="new-env"]').click()
  dialog = page.locator(".env-wiz")
  # The Serves card starts on the Project (#3296): the Organization comes from it.
  expect(dialog.locator(".env-srv-row")).to_have_count(1)
  expect(dialog.locator(f'.env-srv-row[data-project="{LEDGER}"]')).to_contain_text("payments/ledger")


def test_the_url_carries_the_project_and_a_reload_keeps_it(still_page):
  opened, expect = still_page
  page = opened_on(opened, org_stand(), DESK)
  page.locator(f'#org-rows [data-id="{API}"]').click()
  page.wait_for_url(f"**{OPENED}/projects/{API}")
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
  item_ready(page, "checkout")
  page.locator("#org-hide").click()
  expect(page.locator("#org-one")).to_be_hidden()
  show = page.locator("#org-show")
  expect(show).to_be_visible()
  expect(show).to_have_attribute("aria-expanded", "false")
  expect(show).to_have_attribute("aria-label", "Show details")
  # A row chosen while it is away keeps it away, and a dot says there is something new.
  page.locator(f'#org-rows [data-id="{PAY}"]').click()
  page.wait_for_url(f"**{OPENED}/projects/{PAY}")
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
  page = opened_on(opened, org_stand(), (width, 900), route=f"{OPENED}/projects/{PAY}", scheme=scheme)
  item_ready(page, "payments")
  screen_fits(page)
  page.wait_for_function("() => document.scrollingElement.scrollHeight <= window.innerHeight + 1")
  for scroller in ("#org-rows", "#org-one"):
    expect(page.locator(scroller)).to_have_css("overflow-y", "auto")


def test_an_environment_created_from_a_project_shows_in_its_detail_on_coming_back(still_page):
  """Review of #3259: New environment from a Project's item reads the lists again, so the Project counts it at once."""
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
  page = opened_on(opened, stand, DESK, route=f"{OPENED}/projects/{LEDGER}")
  item_ready(page, "ledger")
  expect(page.locator(f'#org-rows [data-id="{LEDGER}"] .nk-pane-row-meta')).to_have_text("0 Environments · 0 teams")
  page.locator('#org-one [data-role="new-env"]').click()
  dialog = page.locator(".env-wiz")
  expect(dialog.locator(f'.env-srv-row[data-project="{LEDGER}"]')).to_be_visible()
  # Four steps to Review, then Create (#3296: five steps).
  for _ in range(5):
    dialog.locator('[data-act="next"]').click()
  page.wait_for_url("**#/environments/*")
  page.evaluate(f"() => {{ location.hash = '{OPENED}/projects/{LEDGER}'; }}")
  expect(page.locator(f'#org-rows [data-id="{LEDGER}"] .nk-pane-row-meta')).to_have_text("1 Environment · 0 teams")
  page.evaluate(f"() => {{ location.hash = '{OPENED}/environments'; }}")
  expect(page.locator(f'#org-rows [data-id="{made[0]}"]')).to_have_count(1)


def test_new_project_opens_the_project_made_never_a_sub_project_of_the_same_name(still_page):
  """Review of #3259: a new root Project named as a sub-project (ledger, under payments) opens by the id the API answered."""
  opened, expect = still_page
  stand = org_stand()
  page = opened_on(opened, stand, DESK)
  # One action: the plus, New Project its label, acts at once (#3509) (#3293 moved the team's actions to the Teams screen).
  expect(page.locator("#shell-fab")).to_have_attribute("aria-label", "New Project")
  page.locator("#shell-fab").click()
  sheet = page.locator(".nk-sheet")
  sheet.locator('input[name="name"]').fill("ledger")
  sheet.locator('[data-act="ok"]').click()
  page.wait_for_url(f"**{OPENED}/projects/prj-5c5c5c5c5c")
  expect(page.locator(f'#org-rows [data-id="prj-5c5c5c5c5c"]')).to_have_attribute("aria-current", "true")


HOLDERS = "/v1/authorization/holders"
HELD = {
  "role": "administrator", "owner": {"kind": "Organization", "id": ORG, "name": "example"},
  "items": [
    {"user": "ana", "you": False, "sources": [{"binding": "example-administrators", "at": "node", "team": {"id": ADMINS, "name": "administrators"}, "position": None}]},
    {"user": "carla", "you": False, "sources": [{"at": "installation"}]},
    {"user": "dora-lima", "you": True, "sources": [{"binding": "dora-admin", "at": "node", "team": None, "position": None}]},
  ],
  "teams": [{"id": ADMINS, "name": "administrators"}],
}


@pytest.mark.parametrize("size", [PHONE, DESK])
def test_admin_access_lists_who_holds_administrator_and_what_gives_it_read_only(still_page, size):
  """#3294: one row per person from GET /v1/authorization/holders with a round avatar, "you" on the person's own row,
  via what; the count; the note linking the teams that give administrator (the Organization's own into its Teams tab)
  and the line about nereus-admins; no write anywhere."""
  opened, expect = still_page
  stand = org_stand()
  stand.reads[HOLDERS] = (200, HELD)
  page = opened_on(opened, stand, size, route=f"{OPENED}/admin-access")
  rows = page.locator("#org-rows [data-kind=admin]")
  expect(rows).to_have_count(3)
  for at, user in enumerate(["ana", "carla", "dora-lima"]):
    expect(rows.nth(at)).to_have_attribute("data-id", user)
  expect(rows.nth(2).locator(".projects-active")).to_have_text("you")
  expect(rows.locator(".projects-active")).to_have_count(1)
  expect(rows.nth(0).locator(".nk-pane-row-meta")).to_have_text("via team administrators")
  expect(rows.nth(1).locator(".nk-pane-row-meta")).to_have_text("the whole installation")
  expect(rows.nth(0).locator(".nk-pane-row-tile")).to_have_css("border-top-left-radius", "50%")
  expect(page.locator("#org-line")).to_have_text("3 people · through 1 team")
  note = page.locator("#org-rows .org-admins-note").first
  expect(note).to_contain_text("To add an administrator, add them to a team that has administrator on example:")
  expect(note.locator("a")).to_have_attribute("href", f"{OPENED}/teams/{ADMINS}")
  expect(page.locator("#org-rows .org-admins-note").nth(1)).to_contain_text("(nereus-admins)")
  assert any(path.startswith(f"{HOLDERS}?role=administrator&owner=organization%2F{ORG}") for method, path, _ in stand.requests if method == "GET")
  assert not [each for each in stand.requests if each[0] != "GET" and "/v1/" in each[1] and "can-i" not in each[1]]
  screen_fits(page)
  if size == PHONE:
    still(page)
    baseline.matches(page, name("admins-list", size))


@pytest.mark.parametrize("size", [PHONE, DESK])
def test_admin_access_opens_a_person_s_detail_listing_each_source_a_team_linking_to_it(still_page, size):
  opened, expect = still_page
  stand = org_stand()
  stand.reads[HOLDERS] = (200, HELD)
  page = opened_on(opened, stand, size, route=f"{OPENED}/admin-access")
  # On a desktop the first person, ana, is chosen already (a click on the chosen row would close it); on a phone, a tap.
  if size == PHONE:
    page.locator('#org-rows [data-kind=admin][data-id="ana"]').click()
    page.wait_for_function("(want) => window.location.hash === want", arg=f"{OPENED}/admin-access/ana")
  expect(page.locator("#org-name")).to_have_text("ana")
  expect(page.locator("#org-item-line")).to_have_text("Administrator of example · via team administrators")
  source = page.locator("#org-main .nk-list a.nk-row")
  expect(source.locator(".nk-row-title")).to_have_text("administrators")
  expect(source.locator(".nk-row-line")).to_have_text("binding example-administrators")
  expect(source).to_have_attribute("href", f"{OPENED}/teams/{ADMINS}")
  shows_command(page, expect, "#org-one", "nereus authorization binding list \\\n    --role administrator \\\n    --organization example \\\n    --by-user")
  screen_fits(page)
  still(page)
  baseline.matches(page, name("admins", size))


def test_admin_access_refused_says_who_sees_it_never_an_empty_list(still_page):
  opened, expect = still_page
  stand = org_stand()
  stand.reads[HOLDERS] = (403, {"error": {"code": "Forbidden", "message": "authorization/holders: dora-lima may not list authorization/bindings"}})
  page = opened_on(opened, stand, DESK, route=f"{OPENED}/admin-access")
  expect(page.locator("#org-rows .nk-pane-none")).to_have_text("Only who may list the Organization's bindings and members sees its Admin access.")
  expect(page.locator("#org-rows [data-kind=admin]")).to_have_count(0)
