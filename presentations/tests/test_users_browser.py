"""The Users screen (#3419, spec 0017; the mockup docs/specs/0017-user-onboarding/project-picker-v2.html) in the real portal
(index.html, app.js, users.js, kit.css, app.css) on the Organizations' stand-in API with the Users' routes
(api/user_routes.py): the menu offers it to who administers the platform alone, and anyone else has their own profile and
never learns that another User exists; the list with its filter, chips, groups and order; a User's profile, teams and access;
New user, Edit profile, Edit teams, Disable and Enable, and Delete, each sending what the CLI sends, once however often its
button is pressed; what the API refuses (one's own User, an Organization's last administrator, an e-mail in use) said in one
short sentence; an e-mail on the screen and in a request's body alone (#1679); every value as text; both languages. At
390 x 844, 412 x 640 (the owner's short phone) and 1440 x 900. Screenshot baselines (#2706): users-list and users-item.
NEREUS_UPDATE_BASELINES=1 writes them again (docs/agent/decks.md); NEREUS_SHOTS=<folder> keeps a picture of each form."""
import os
import pathlib
import re

import pytest

HERE = pathlib.Path(__file__).resolve().parent


def load(name, path):
  import importlib.machinery
  import importlib.util
  loader = importlib.machinery.SourceFileLoader(name, str(path))
  module = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
  loader.exec_module(module)
  return module


org = load("organizations_browser", HERE / "test_organizations_browser.py")
baseline = org.baseline
still_page = baseline.still_page
PHONE, SHORT, DESK = org.PHONE, (412, 640), org.DESK
SIZES = [PHONE, SHORT, DESK]
ADMINS, PAYMENTS, ONCALL, CHECKOUT = org.ADMINS, org.PAYMENTS, org.ONCALL, org.CHECKOUT_TEAM
USERS = "/v1/core/users"
MEMBERS = "/v1/teams/members"
BINDINGS = "/v1/authorization/bindings"
ADMIN = {**org.BOTH, "administrator": True}


def person(handle, created="2026-11-20T09:00:00Z", signed=True, **spec):
  identities = [{"issuer": "https://auth.example.com/realms/nereus", "sub": f"sub-{handle}"}] if signed else []
  return {"metadata": {"name": handle, "creationTimestamp": created}, "spec": {"email": f"{handle}@example.com", **({"identities": identities} if identities else {}), **spec}}


def refused(status, code, message="core/users/x: refused, run:\n  nereus user get x"):
  return status, {"error": {"code": code, "message": message}}


def users_stand(me=ADMIN):
  """org_stand with the Users' routes, as api/user_routes.py answers them: dora-lima administers the platform, bruno and carla
  are in the payments' teams, eli never signed in and is in none."""
  stand = org.org_stand(me=me)
  stand.users = [person("dora-lima"), person("bruno", displayName="Bruno Example"), person("carla"), person("eli", signed=False)]
  stand.bindings = [
    {"metadata": {"name": "platform-admin"}, "spec": {"role": "administrator", "user": "dora-lima"}},
    {"metadata": {"name": "payments-developer"}, "spec": {"role": "developer", "team": PAYMENTS, "owner": {"kind": "project", "id": org.PAY}}},
    {"metadata": {"name": "checkout-lead"}, "spec": {"role": "team-lead", "team": CHECKOUT, "position": "tech-lead", "owner": {"kind": "project", "id": org.CHECKOUT}}},
  ]
  organizations = [{"metadata": {"name": org.ORG}, "spec": {"name": "example"}}, {"metadata": {"name": org.OTHER}, "spec": {"name": "other"}}]

  def publish():
    stand.reads[USERS] = (200, {"items": sorted(stand.users, key=lambda each: each["metadata"]["name"])})
    for each in stand.users:
      stand.reads[f"{USERS}/{each['metadata']['name']}"] = (200, {"object": each})
    stand.reads[MEMBERS] = (200, {"items": [each for members in stand.members.values() for each in members]})
    stand.reads[BINDINGS] = (200, {"items": stand.bindings})
    stand.reads["/v1/tenancy/organizations"] = (200, {"items": organizations})

  wrote = stand.wrote

  def answer(method, path, body):
    done = users_wrote(method, path, body) or wrote(method, path, body)
    # A question to can-i changes nothing: the answers a test set stay.
    if path != "/v1/authorization/can-i":
      publish()
    return done

  def users_wrote(method, path, body):
    target, _, query = path.partition("?")
    if target.startswith(f"{MEMBERS}/") and method == "PUT":
      team, _, handle = target.rsplit("/", 1)[1].partition(".")
      stand.members.setdefault(team, []).append(org.member(team, handle))
      return 200, {"result": "created", "existed": False}
    if not target.startswith(f"{USERS}/"):
      return None
    handle = target.rsplit("/", 1)[1]
    found = next((each for each in stand.users if each["metadata"]["name"] == handle), None)
    if method == "PUT":
      if found:
        return refused(409, "AlreadyExists")
      stand.users.append(person(handle, org.NOW, signed=False, **body["spec"]))
      return 200, {"result": "created", "existed": False}
    if found is None:
      return refused(404, "NotFound")
    if method == "PATCH":
      if handle == stand.me["user"] and body["spec"].get("disabled"):
        # As cli/src/nereus/user_service.py says it (checked_not_own): that nothing was changed is in the message alone.
        return refused(409, "Refused", f"core/users/{handle} is your own User: disabled, it could not enable itself again. Another platform administrator disables it with:\n  nereus user disable {handle}\n  Nothing was changed.")
      found["spec"].update(body["spec"])
      return 200, {"result": "configured", "existed": True, "object": found}
    members = [each["metadata"]["name"] for team in stand.members.values() for each in team if each["spec"]["user"] == handle]
    if query == "dryRun=true":
      return 200, {"result": "dryRun", "existed": True, **({"members": members} if members else {})}
    stand.users.remove(found)
    stand.reads.pop(f"{USERS}/{handle}")
    for team in stand.members:
      stand.members[team] = [each for each in stand.members[team] if each["spec"]["user"] != handle]
    return 200, {"result": "deleted", "existed": True}

  stand.wrote = answer
  stand.publish = publish
  handler = stand.server.RequestHandlerClass
  handler.do_PATCH = lambda self: self.write("PATCH")
  publish()
  return stand


def opened_on(opened, stand, size, route="#/users", scheme="light"):
  page = opened(stand, size, scheme, org.NOW, route)
  page.locator("#users:not([hidden]) #users-split:not([data-loading])").wait_for()
  page.locator("#users-rows [data-kind=user], #users-rows .nk-pane-none").first.wait_for(state="attached")
  page.locator("#tabs[data-ready]").wait_for(state="attached")
  return page


def shot(page, name, size):
  folder = os.environ.get("NEREUS_SHOTS")
  if folder:
    page.wait_for_timeout(300)
    page.screenshot(path=str(pathlib.Path(folder) / f"{name}-{size[0]}.png"))


def green(page, expect, title):
  """The write ended in the outcome that filled its form or its question (#4472), said once more to a screen reader, never by a snack."""
  expect(page.locator(".nk-outcome-said[role=status]")).to_have_text(title)
  expect(page.locator(".nk-outcome")).to_have_count(0)
  expect(page.locator(".nk-snack")).to_have_count(0)


def red(expect, box, title, why):
  """The red that fills the box: its title, its reason, both read by a screen reader, and the focus on its first way out."""
  panel = box.locator('.nk-outcome[data-kind="failed"]:not([inert])')
  expect(panel).to_have_accessible_name(title)
  expect(panel).to_have_accessible_description(re.compile(re.escape(why)))
  expect(panel.locator("p").first).to_have_text(why)
  expect(panel.locator("button").first).to_be_focused()
  expect(panel).not_to_have_attribute("data-growing", "")
  return panel


def ids_are(page, expect, wanted):
  rows = page.locator("#users-rows [data-kind=user]")
  expect(rows).to_have_count(len(wanted))
  for at, value in enumerate(wanted):
    expect(rows.nth(at)).to_have_attribute("data-id", value)


def item_act(page, role):
  """Presses an action of the item's bar, or of its More when it left the bar."""
  button = page.locator(f'#users-one .nk-item-bar [data-role="{role}"]')
  button.wait_for(state="attached")
  if button.get_attribute("data-away") is None:
    button.click()
  else:
    label = button.inner_text() or button.text_content()
    page.locator("#users-one .nk-item-more").click()
    page.locator('.nk-menu [role="menuitem"]', has_text=re.compile(f"^{label.strip()}$")).click()


def row_act(page, user, act, size):
  """Presses a row's action: pointed at on a desktop, by its menu (Shift+F10, as the long press) on a phone."""
  row = page.locator(f'#users-rows [data-kind="user"][data-id="{user}"]')
  if size == DESK:
    row.hover(position={"x": 30, "y": 20})
    page.locator(f'#users-rows .nk-swipe[data-key="{user}"] .nk-swipe-act[data-id="{act}"]').click()
  else:
    label = page.locator(f'#users-rows .nk-swipe[data-key="{user}"] .nk-swipe-act[data-id="{act}"]').get_attribute("title")
    row.focus()
    page.keyboard.press("Shift+F10")
    page.locator('.nk-menu [role="menuitem"]', has_text=re.compile(f"^{label}$")).click()


def new_user(page):
  page.locator("#shell-fab").click()
  page.locator(".env-wiz").wait_for()


def writes(stand, method=None):
  return [(at_method, at, body) for at_method, at, body in stand.requests if at_method in ("PUT", "PATCH", "DELETE") and method in (None, at_method)]


# True once every control of a piece is a finger's size, 44 px.
FINGERS = """(selector) => [...document.querySelectorAll(`${selector} :is(button, input, a)`)].every((each) => {
  const box = each.getBoundingClientRect();
  return !box.width || !box.height || (box.height >= 43.5 && (each.tagName !== "BUTTON" || box.width >= 43.5));
})"""
# True once no e-mail is in the page's own address and title or in this device's storage.
PRIVATE = "() => ![location.href, document.title, ...Object.values(localStorage), ...Object.values(sessionStorage)].some((each) => each.includes('@example.com'))"
# True once a text has at most 20 words.
BRIEF = "(selector) => { const text = document.querySelector(selector).textContent.trim(); return text && text.split(/\\s+/).length <= 20; }"


def targets_fit(page, selector):
  page.wait_for_function(FINGERS, arg=selector, timeout=5000)


def actions_in_view(page, expect, box, actions):
  """The dialog's buttons in the window, with nothing of it past the window's side."""
  for button in box.locator(actions).all():
    expect(button).to_be_in_viewport(ratio=1)
  page.wait_for_function("() => document.scrollingElement.scrollWidth <= innerWidth", timeout=5000)


def no_email_outside(page, stand):
  """No e-mail in an address asked, the page's own address and title, or this device's storage, this tab's included."""
  assert not [at for _, at, _ in stand.requests if "@" in at or "%40" in at]
  page.wait_for_function(PRIVATE, timeout=5000)


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("size", [PHONE, DESK])
def test_the_list_of_the_users_and_one_s_profile_teams_and_access(still_page, size, scheme):
  opened, expect = still_page
  stand = users_stand()
  page = opened_on(opened, stand, size, scheme=scheme)
  # In the Platform area of the menu (#3787), open with the screen: the entry carries the mark, never the area too (#4374).
  expect(page.locator('#tabs [data-area="platform"]')).to_have_attribute("aria-expanded", "true")
  tab = page.locator('#tabs [data-tab="users"]')
  expect(tab).to_have_attribute("aria-current", "page")
  ids_are(page, expect, ["bruno", "carla", "dora-lima", "eli"])
  expect(page.locator('#users-rows [data-id="bruno"].nk-pane-row .nk-pane-row-meta')).to_have_text("developer · 2 teams · example")
  expect(page.locator('#users-rows [data-id="eli"].nk-pane-row .nk-pane-row-meta')).to_have_text("No access · 0 teams · No Organization · Never signed in")
  expect(page.locator('#users-rows [data-id="dora-lima"].nk-pane-row')).to_contain_text("platform admin")
  baseline.assert_no_overflow(page)
  if size == PHONE:
    page.evaluate("document.activeElement && document.activeElement.blur()")
    baseline.matches(page, baseline.split_name("users-list", size, scheme))
  page.locator('#users-rows [data-id="bruno"].nk-pane-row').click() if size == PHONE else None
  if size == DESK:
    # Side by side the first User is chosen, and the address names nobody.
    expect(page).to_have_url(f"{stand.url}/#/users")
  else:
    expect(page).to_have_url(f"{stand.url}/#/users/bruno")
  expect(page.locator("#users-name")).to_have_text("bruno")
  expect(page.locator("#users-profile")).to_contain_text("bruno@example.com")
  expect(page.locator("#users-profile")).to_contain_text("Bruno Example")
  expect(page.locator("#users-teams .nk-row-title")).to_have_text(["payments", "payments-oncall"])
  expect(page.locator("#users-teams .nk-row-line")).to_have_text(["team of example › payments", "lead · team of example › payments"])
  expect(page.locator("#users-access .nk-row-title")).to_have_text(["developer"])
  expect(page.locator("#users-access .nk-row-line")).to_have_text(["at example › payments · via payments"])
  baseline.assert_no_overflow(page)
  page.evaluate("document.activeElement && document.activeElement.blur()")
  baseline.matches(page, baseline.split_name("users-list" if size == DESK else "users-item", size, scheme))
  no_email_outside(page, stand)


# What GET /v1/core/users answers to who may not list the Users: with the authorization Reef a list with what they may not read
# left out (api/authorization.py's listed), so empty or their own User alone; without it, the 403 of api/user_routes.py.
NO_RIGHT = {"empty": lambda: (200, {"items": []}), "own": lambda: (200, {"items": [person("dora-lima")]}), "403": lambda: refused(403, "Forbidden")}


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("route", ["#/users", "#/users/bruno"])
@pytest.mark.parametrize("answer", sorted(NO_RIGHT))
def test_who_may_not_list_the_users_has_their_own_profile_and_never_learns_of_another(still_page, size, route, answer):
  opened, expect = still_page
  stand = users_stand(me={**org.BOTH, "administrator": False})
  stand.reads[USERS] = NO_RIGHT[answer]()
  page = opened(stand, size, "light", org.NOW, route)
  page.locator("#profile:not([hidden]) #profile-who").wait_for()
  expect(page).to_have_url(f"{stand.url}/#/profile")
  expect(page.locator("#profile-who")).to_contain_text("dora@example.com")
  page.locator("#tabs[data-ready]").wait_for(state="attached")
  expect(page.locator('#tabs [data-tab="users"]')).to_have_count(0)
  expect(page.locator("body")).not_to_contain_text("bruno")
  # Only the list and the person's own machines (#4373) were asked, never the User named nor what the others are in.
  asked = [at for method, at, _ in stand.requests if at.startswith("/v1/core/") or at.startswith(MEMBERS)]
  assert [at for at in asked if at != "/v1/core/machines?mine=true"] == [USERS]


def test_with_no_word_on_who_administers_the_menu_offers_no_users(still_page):
  opened, expect = still_page
  stand = users_stand(me=org.BOTH)
  page = opened(stand, DESK, "light", org.NOW, "#/projects")
  page.locator("#tabs[data-ready]").wait_for(state="attached")
  expect(page.locator('#tabs [data-tab="users"]')).to_have_count(0)
  assert stand.got(USERS) == []


@pytest.mark.parametrize("answer", sorted(NO_RIGHT))
def test_the_right_lost_meanwhile_takes_the_users_off_the_screen(still_page, answer):
  opened, expect = still_page
  stand = users_stand()
  page = opened_on(opened, stand, DESK)
  stand.reads[USERS] = NO_RIGHT[answer]()
  stand.me = {**ADMIN, "administrator": False}
  page.locator('[data-act="refresh"]:visible').first.click()
  page.locator("#profile:not([hidden])").wait_for()
  expect(page.locator('#tabs [data-tab="users"]')).to_have_count(0)
  expect(page.locator("#users")).not_to_contain_text("bruno")
  expect(page.locator("#users")).not_to_contain_text("@example.com")
  # The profile they are led to no longer says that they administer the platform.
  expect(page.locator("#profile-who")).not_to_contain_text("Administrator")


def test_the_menu_is_laid_out_again_once_the_users_leave_it(still_page):
  """A phone's menu is a drawer of areas with six destinations and a bar with five (#3787): the Users and the Roles
  (#3418), both the administrator's, were the sixth and the seventh."""
  opened, expect = still_page
  stand = users_stand()
  # No environment Reef: with the Home (#4851) the others are five.
  stand.reads["/v1/environment/environments"] = (404, {"error": {"code": "ReefMissing", "message": "the environment Reef is not installed"}})
  page = opened_on(opened, stand, PHONE)
  expect(page.locator("html")).to_have_attribute("data-nav", "drawer")
  stand.reads[USERS] = NO_RIGHT["403"]()
  stand.me = {**ADMIN, "administrator": False}
  page.locator('[data-act="refresh"]:visible').first.click()
  page.locator("#profile:not([hidden])").wait_for()
  expect(page.locator("html")).to_have_attribute("data-nav", "bar")
  expect(page.locator("#tabs [data-tab]:visible")).to_have_count(5)
  expect(page.locator('#tabs [data-tab="roles"]')).to_have_count(0)
  expect(page.locator("#tabs [data-area]")).to_have_count(0)


def test_a_question_nobody_answered_keeps_the_roles_in_the_menu(still_page):
  """#3418: the entry leaves on a no of can-i, never on an answer that did not come."""
  opened, expect = still_page
  stand = users_stand()
  page = opened_on(opened, stand, DESK)
  expect(page.locator('#tabs [data-tab="roles"]')).to_have_count(1)
  for owner in (None, org.ORG, org.OTHER):
    stand.can[("roles", owner)] = refused(503, "AuthorizationDown")
  stand.reads[USERS] = NO_RIGHT["403"]()
  stand.me = {**org.BOTH, "administrator": False}
  with page.expect_response(lambda answer: answer.url.endswith("/can-i") and '"roles"' in (answer.request.post_data or "") and org.OTHER in answer.request.post_data):
    page.locator('[data-act="refresh"]:visible').first.click()
  page.locator("#profile:not([hidden])").wait_for()
  expect(page.locator('#tabs [data-tab="users"]')).to_have_count(0)
  # One more trip to the server: what the last answer changes in the menu is drawn by then.
  page.evaluate("fetch('/config.json').then((answer) => answer.text())")
  expect(page.locator('#tabs [data-tab="roles"]')).to_have_count(1)


@pytest.mark.parametrize("size", SIZES)
def test_the_menu_s_platform_area_and_the_palette_open_the_users(still_page, size):
  opened, expect = still_page
  stand = users_stand()
  page = opened(stand, size, "light", org.NOW, "#/projects")
  page.locator("#tabs[data-ready]").wait_for(state="attached")
  if size != DESK:
    page.locator("#menu").click()
  page.locator('#tabs [data-area="platform"]').click()
  page.locator('#menu-panel-platform [data-tab="users"]').click()
  ids_are(page, expect, ["bruno", "carla", "dora-lima", "eli"])
  page.evaluate("location.hash = '#/projects'")
  page.locator("#projects:not([hidden])").wait_for()
  page.keyboard.press("Control+k")
  page.keyboard.type("users")
  page.locator('[role="option"]', has_text="Users").first.click()
  page.locator("#users:not([hidden])").wait_for()
  expect(page).to_have_url(f"{stand.url}/#/users")


@pytest.mark.parametrize("size", SIZES)
def test_the_filter_folds_and_the_head_says_every_chip_that_filters(still_page, size):
  """The NDS's list head (#4013): folded, a filtered list is never taken for the whole one, the first chip and the
  Organization's menu included."""
  opened, expect = still_page
  stand = users_stand()
  page = opened_on(opened, stand, size)
  root = page.locator("#users-list")
  page.locator("#users-admins").click()
  ids_are(page, expect, ["dora-lima"])
  root.locator(".nk-filter-toggle").click()
  expect(page.locator("#users-filter")).to_be_hidden()
  expect(page.locator("#users-chips")).to_be_hidden()
  expect(root.locator(".nk-filter-on")).to_have_text("Filtered: Administrators")
  root.locator(".nk-filter-on").click()
  page.locator("#users-admins").click()
  page.locator("#users-organization").click()
  page.locator('.nk-menu [role="menuitemradio"]', has_text="No Organization").click()
  ids_are(page, expect, ["eli"])
  root.locator(".nk-filter-toggle").click()
  expect(root.locator(".nk-filter-on")).to_have_text("Filtered: No Organization")
  baseline.assert_no_overflow(page)


def test_a_wrong_handle_or_e_mail_is_said_in_the_place_of_the_help(still_page):
  opened, expect = still_page
  page = opened_on(opened, users_stand(), SHORT)
  new_user(page)
  for name, wrong, right in (("handle", "Ana Lima", "ana"), ("email", "ana", "ana@example.com")):
    field = page.locator(f'.env-wiz .nk-field:has(input[name="{name}"])')
    expect(field.locator(".nk-field-help")).to_be_visible()
    field.locator("input").fill(wrong)
    field.locator("input").blur()
    expect(field.locator(".nk-field-error")).to_be_visible()
    expect(field.locator(".nk-field-help")).to_be_hidden()
    field.locator("input").fill(right)
    field.locator("input").blur()
    expect(field.locator(".nk-field-error")).to_be_hidden()
    expect(field.locator(".nk-field-help")).to_be_visible()


def test_the_only_user_of_the_platform_who_administers_it_keeps_the_screen(still_page):
  opened, expect = still_page
  stand = users_stand()
  stand.users = stand.users[:1]
  stand.publish()
  page = opened_on(opened, stand, DESK)
  ids_are(page, expect, ["dora-lima"])
  expect(page).to_have_url(f"{stand.url}/#/users")


def test_the_list_is_live_and_reads_again_every_30_seconds_while_it_shows(still_page):
  opened, expect = still_page
  stand = users_stand()
  page = opened_on(opened, stand, DESK)
  expect(page.locator("#users-list .nk-refresh")).to_contain_text("Live, every 30 s")
  stand.users.append(person("fabio"))
  stand.publish()
  page.clock.run_for(31_000)
  ids_are(page, expect, ["bruno", "carla", "dora-lima", "eli", "fabio"])
  page.evaluate("location.hash = '#/projects'")
  page.locator("#projects:not([hidden])").wait_for()
  # The Projects' rows first: a jump of the clock past READ_FOR (20 s) cuts a read still in flight, and they never come (#4351).
  page.locator("#projects-rows [data-kind]:not([data-kind=placeholder])").first.wait_for()
  before = len(stand.got(USERS))
  page.clock.run_for(61_000)
  page.locator("#projects-rows [data-kind]").first.wait_for()
  assert len(stand.got(USERS)) == before


def test_the_list_filters_groups_and_orders(still_page):
  opened, expect = still_page
  stand = users_stand()
  page = opened_on(opened, stand, DESK)
  page.locator("#users-filter").fill("carla@exam")
  ids_are(page, expect, ["carla"])
  page.locator("#users-filter").fill("payments")
  ids_are(page, expect, ["bruno", "carla", "dora-lima"])
  page.locator("#users-filter").fill("nobody")
  expect(page.locator("#users-rows .nk-pane-none")).to_have_text("No User matches these filters.")
  page.locator("#users-filter").fill("")
  page.locator("#users-never").click()
  ids_are(page, expect, ["eli"])
  page.locator("#users-never").click()
  page.locator("#users-group").click()
  page.locator('.nk-menu [role="menuitemradio"]', has_text="Sign-in").click()
  expect(page.locator("#users-rows .nk-group-title")).to_have_text(["Active · 3", "Never signed in · 1"])
  page.locator("#users-organization").click()
  page.locator('.nk-menu [role="menuitemradio"]', has_text="No Organization").click()
  ids_are(page, expect, ["eli"])
  no_email_outside(page, stand)


def wizard_to_review(page, handle="ana", email="ana@example.com", teams=()):
  page.locator('.env-wiz input[name="handle"]').fill(handle)
  page.locator('.env-wiz input[name="email"]').fill(email)
  page.locator('.env-wiz [data-act="next"]').click()
  for team in teams:
    page.locator(f'.env-wiz [data-pick="add"][data-team="{team}"]').click()
  page.locator('.env-wiz [data-act="next"]').click()


@pytest.mark.parametrize("size", SIZES)
def test_new_user_is_made_with_its_teams_in_one_go(still_page, size):
  opened, expect = still_page
  stand = users_stand()
  page = opened_on(opened, stand, size)
  new_user(page)
  box, go = page.locator(".env-wiz"), page.locator('.env-wiz [data-act="next"]')
  expect(go).to_be_disabled()
  box.locator('input[name="handle"]').fill("bruno")
  expect(box).to_contain_text("bruno is taken: a handle names one User.")
  box.locator('input[name="handle"]').fill("Ana")
  expect(box).to_contain_text("Lowercase letters, digits and hyphens, starting with a letter.")
  box.locator('input[name="handle"]').fill("ana")
  box.locator('input[name="email"]').fill("ana")
  expect(go).to_be_disabled()
  box.locator('input[name="email"]').fill("ana@example.com")
  shot(page, "new-user", size)
  if size != DESK:
    targets_fit(page, ".env-wiz")
  actions_in_view(page, expect, box, ".env-wiz-foot button:visible")
  go.click()
  box.locator(f'[data-pick="add"][data-team="{CHECKOUT}"]').click()
  shot(page, "new-user-teams", size)
  if size != DESK:
    targets_fit(page, ".env-wiz")
  go.click()
  expect(box).to_contain_text("ana@example.com")
  expect(go).to_have_text("Create")
  # The command stands for the e-mail with a placeholder (#1679).
  box.locator('[data-act="cli"]').click()
  expect(page.locator(".nk-cli")).to_contain_text(re.compile(r"nereus user create ana[\\\s]+--email <e-mail>"))
  expect(page.locator(".nk-cli")).not_to_contain_text("@example.com")
  page.keyboard.press("Escape")
  shot(page, "new-user-review", size)
  gate = stand.hold("PUT", f"{USERS}/ana")
  go.click()
  expect(go).to_have_attribute("aria-busy", "true")
  go.click(force=True)
  page.keyboard.press("Escape")
  expect(box).to_be_visible()
  gate.set()
  expect(box).to_have_count(0)
  green(page, expect, "ana created")
  expect(page).to_have_url(f"{stand.url}/#/users/ana")
  expect(page.locator("#users-name")).to_have_text("ana")
  expect(page.locator("#users-teams .nk-row-title")).to_have_text(["checkout"])
  assert writes(stand) == [
    ("PUT", f"{USERS}/ana", {"spec": {"email": "ana@example.com"}, "mustNotExist": True}),
    ("PUT", f"{MEMBERS}/{CHECKOUT}.ana", {"spec": {"team": CHECKOUT, "user": "ana", "kind": "person"}, "mustNotExist": True}),
  ]
  no_email_outside(page, stand)


def test_new_user_refused_says_why_and_a_team_refused_is_named(still_page):
  opened, expect = still_page
  stand = users_stand()
  page = opened_on(opened, stand, PHONE)
  stand.answers[("PUT", f"{USERS}/ana")] = refused(409, "EmailTaken", "the e-mail ana@example.com is core/users/bruno's already")
  new_user(page)
  wizard_to_review(page, teams=[CHECKOUT, ADMINS])
  page.locator('.env-wiz [data-act="next"]').click()
  box = page.locator(".env-wiz")
  panel = red(expect, box, "ana was not created", "This e-mail is already in use here.")
  assert len(writes(stand)) == 1
  # Mended, the User is made; the team that refuses it is named, the other joined.
  stand.answers.clear()
  stand.answers[("PUT", f"{MEMBERS}/{ADMINS}.ana")] = refused(403, "Forbidden")
  panel.locator('[data-act="again"]').click()
  panel = red(expect, box, "ana was created, but did not join administrators", "administrators: You may not do this.")
  # What is left in the form is its teams: the User is never made twice, and leaving shows it.
  panel.locator('[data-act="form"]').click()
  expect(box.locator(".env-wiz-error")).to_have_text("ana was created. Not joined: administrators.")
  expect(box.locator(".env-track-c")).to_contain_text("Step 2 of 3")
  box.locator('[data-act="close"]').click()
  expect(page.locator("#users-name")).to_have_text("ana")
  assert [at for _, at, _ in writes(stand)] == [f"{USERS}/ana", f"{USERS}/ana", f"{MEMBERS}/{CHECKOUT}.ana", f"{MEMBERS}/{ADMINS}.ana"]
  expect(page.locator("#users-teams .nk-row-title")).to_have_text(["checkout"])


def test_new_user_made_with_its_answer_lost_is_told_as_made(still_page):
  opened, expect = still_page
  stand = users_stand()
  page = opened_on(opened, stand, DESK)
  stand.dropped.add(("PUT", f"{USERS}/ana"))
  new_user(page)
  wizard_to_review(page)
  page.locator('.env-wiz [data-act="next"]').click()
  green(page, expect, "ana created")
  assert len(writes(stand)) == 1


@pytest.mark.parametrize("size", SIZES)
def test_edit_profile_changes_the_e_mail_once_and_says_a_refusal(still_page, size):
  opened, expect = still_page
  stand = users_stand()
  page = opened_on(opened, stand, size, route="#/users/bruno")
  page.locator('#users-profile [data-role="profile"]').click()
  sheet = page.locator(".nk-sheet")
  ok, email = sheet.locator('[data-act="ok"]'), sheet.locator('input[name="email"]')
  expect(ok).to_be_disabled()
  expect(sheet.locator('input[name="handle"]')).to_have_attribute("readonly", "")
  email.fill("bruno.lima")
  expect(ok).to_be_disabled()
  email.fill("carla@example.com")
  shot(page, "edit-profile", size)
  if size != DESK:
    targets_fit(page, ".nk-sheet")
  actions_in_view(page, expect, sheet, ".nk-sheet-actions button")
  stand.answers[("PATCH", f"{USERS}/bruno")] = refused(409, "EmailTaken", "the e-mail carla@example.com is core/users/carla's already")
  ok.click()
  red(expect, sheet, "bruno was not saved", "This e-mail is already in use here.").locator('[data-act="form"]').click()
  expect(email).to_have_value("carla@example.com")
  stand.answers.clear()
  email.fill("bruno.lima@example.com")
  gate = stand.hold("PATCH", f"{USERS}/bruno")
  ok.click()
  expect(ok).to_have_attribute("aria-busy", "true")
  ok.click(force=True)
  gate.set()
  expect(sheet).to_have_count(0)
  green(page, expect, "bruno saved")
  expect(page.locator("#users-profile")).to_contain_text("bruno.lima@example.com")
  assert [body for _, _, body in writes(stand)] == [{"spec": {"email": "carla@example.com"}}, {"spec": {"email": "bruno.lima@example.com"}}]
  no_email_outside(page, stand)


@pytest.mark.parametrize("size", SIZES)
def test_edit_teams_joins_and_leaves_and_undo_keeps_a_team(still_page, size):
  opened, expect = still_page
  stand = users_stand()
  page = opened_on(opened, stand, size, route="#/users/bruno")
  page.locator('#users-teams [data-role="teams"]').click()
  sheet = page.locator(".nk-sheet")
  ok = sheet.locator('[data-act="ok"]')
  expect(ok).to_be_disabled()
  sheet.locator(f'[data-pick="drop"][data-team="{PAYMENTS}"]').click()
  expect(sheet.locator(f'[data-pick="keep"][data-team="{PAYMENTS}"]')).to_be_focused()
  expect(ok).to_be_enabled()
  sheet.locator(f'[data-pick="keep"][data-team="{PAYMENTS}"]').click()
  expect(ok).to_be_disabled()
  sheet.locator(f'[data-pick="drop"][data-team="{PAYMENTS}"]').click()
  sheet.locator('input[name="team"]').fill("checko")
  expect(sheet.locator('[data-pick="add"]')).to_have_count(1)
  sheet.locator(f'[data-pick="add"][data-team="{CHECKOUT}"]').click()
  shot(page, "edit-teams", size)
  baseline.assert_no_overflow(page)
  if size != DESK:
    targets_fit(page, ".nk-sheet")
  actions_in_view(page, expect, sheet, ".nk-sheet-actions button")
  ok.click()
  expect(sheet).to_have_count(0)
  green(page, expect, "bruno saved")
  expect(page.locator("#users-teams .nk-row-title")).to_have_text(["checkout", "payments-oncall"])
  assert [(method, at) for method, at, _ in writes(stand)] == [("PUT", f"{MEMBERS}/{CHECKOUT}.bruno"), ("DELETE", f"{MEMBERS}/{PAYMENTS}.bruno")]


def test_the_last_administrator_who_leaves_the_team_is_refused_and_the_next_save_sends_only_what_is_left(still_page):
  opened, expect = still_page
  stand = users_stand()
  page = opened_on(opened, stand, SHORT, route="#/users/dora-lima")
  stand.answers[("DELETE", f"{MEMBERS}/{ADMINS}.dora-lima")] = org.LAST
  page.locator('#users-teams [data-role="teams"]').click()
  sheet = page.locator(".nk-sheet")
  sheet.locator(f'[data-pick="drop"][data-team="{ADMINS}"]').click()
  sheet.locator(f'[data-pick="add"][data-team="{CHECKOUT}"]').click()
  sheet.locator('[data-act="ok"]').click()
  why = "administrators: dora-lima is the last administrator of its Organization: add another first."
  red(expect, sheet, "dora-lima was saved in part", why).locator('[data-act="form"]').click()
  expect(sheet.locator(".nk-outcome")).to_have_count(0)
  sheet.locator('[data-act="ok"]').click()
  red(expect, sheet, "dora-lima was saved in part", why).locator('[data-act="form"]').click()
  expect(sheet.locator(".nk-outcome")).to_have_count(0)
  assert [(method, at) for method, at, _ in writes(stand)] == [("PUT", f"{MEMBERS}/{CHECKOUT}.dora-lima"), *[("DELETE", f"{MEMBERS}/{ADMINS}.dora-lima")] * 2]
  sheet.locator('[data-act="cancel"]').click()
  expect(page.locator("#users-teams .nk-row-title")).to_contain_text(["administrators", "checkout"])


@pytest.mark.parametrize("size", SIZES)
def test_one_s_own_platform_role_is_not_removed_by_edit_teams(still_page, size):
  opened, expect = still_page
  stand = users_stand()
  stand.bindings.append({"metadata": {"name": "platform-team"}, "spec": {"role": "administrator", "team": ADMINS}})
  stand.members[CHECKOUT] = [*stand.members.get(CHECKOUT, []), org.member(CHECKOUT, "dora-lima")]
  stand.members[ADMINS] = [*stand.members[ADMINS], org.member(ADMINS, "bruno")]
  stand.publish()
  page = opened_on(opened, stand, size, route="#/users/dora-lima")
  page.locator('#users-teams [data-role="teams"]').click()
  sheet = page.locator(".nk-sheet")
  row = sheet.locator(f'.nk-row[data-team="{ADMINS}"]')
  expect(row).to_contain_text("It makes you a platform administrator: another one can remove you.")
  expect(row.locator("button")).to_have_count(0)
  expect(sheet.locator(f'[data-pick="drop"][data-team="{CHECKOUT}"]')).to_be_visible()
  shot(page, "own-teams", size)
  baseline.assert_no_overflow(page)
  sheet.locator('[data-act="cancel"]').click()
  # Another administrator's place in the same team is theirs to remove.
  page.evaluate("location.hash = '#/users/bruno'")
  expect(page.locator("#users-name")).to_have_text("bruno")
  page.locator('#users-teams [data-role="teams"]').click()
  expect(sheet.locator(f'[data-pick="drop"][data-team="{ADMINS}"]')).to_be_visible()


def test_a_team_somebody_else_already_changed_counts_as_done(still_page):
  opened, expect = still_page
  stand = users_stand()
  page = opened_on(opened, stand, DESK, route="#/users/bruno")
  stand.answers[("DELETE", f"{MEMBERS}/{PAYMENTS}.bruno")] = refused(404, "NotFound")
  stand.answers[("PUT", f"{MEMBERS}/{CHECKOUT}.bruno")] = refused(409, "AlreadyExists")
  page.locator('#users-teams [data-role="teams"]').click()
  sheet = page.locator(".nk-sheet")
  sheet.locator(f'[data-pick="drop"][data-team="{PAYMENTS}"]').click()
  sheet.locator(f'[data-pick="add"][data-team="{CHECKOUT}"]').click()
  sheet.locator('[data-act="ok"]').click()
  expect(sheet).to_have_count(0)
  green(page, expect, "bruno saved")
  assert len(writes(stand)) == 2


def test_a_session_that_ended_offers_to_sign_in_again_never_the_same_request(still_page):
  opened, expect = still_page
  stand = users_stand()
  page = opened_on(opened, stand, DESK, route="#/users/bruno")
  stand.answers[("PATCH", f"{USERS}/bruno")] = refused(401, "Unauthenticated")
  item_act(page, "state")
  snack = page.locator(".nk-snack")
  expect(snack).to_contain_text("Your session ended: sign in again.")
  expect(snack.get_by_role("button", name="Sign in again")).to_be_visible()
  expect(snack.get_by_role("button", name="Try again")).to_have_count(0)
  page.locator('#users-profile [data-role="profile"]').click()
  sheet = page.locator(".nk-sheet")
  sheet.locator('input[name="email"]').fill("bruno.lima@example.com")
  sheet.locator('[data-act="ok"]').click()
  panel = red(expect, sheet, "bruno was not saved", "Your session ended: sign in again.")
  expect(panel.locator("button")).to_have_text(["Sign in again", "Back to the form"])


def test_the_focus_goes_back_to_edit_when_the_list_was_read_behind_the_sheet(still_page):
  opened, expect = still_page
  stand = users_stand()
  page = opened_on(opened, stand, DESK, route="#/users/bruno")
  for role in ("profile", "teams"):
    page.locator(f'#users-{role} [data-role="{role}"]').click()
    page.locator(".nk-sheet").wait_for()
    page.locator(f'#users-{role} [data-role="{role}"]').evaluate("(node) => { window.__was = node; }")
    page.locator('#users-list [data-act="refresh"]').dispatch_event("click")
    page.wait_for_function("() => !window.__was.isConnected", timeout=5000)
    page.keyboard.press("Escape")
    expect(page.locator(".nk-sheet")).to_have_count(0)
    expect(page.locator(f'#users-{role} [data-role="{role}"]')).to_be_focused()


def test_an_e_mail_never_turns_the_words_around_it(still_page):
  opened, expect = still_page
  stand = users_stand()
  turned = "a\u202emoc.elpmaxe@x.example.com"
  stand.users[1]["spec"]["email"] = turned
  stand.publish()
  page = opened_on(opened, stand, DESK, route="#/users/bruno")
  expect(page.locator("#users-line bdi")).to_have_text(turned)
  expect(page.locator("#users-line")).to_have_text(f"{turned} · User of the platform")


@pytest.mark.parametrize("size", SIZES)
def test_the_forms_look_as_the_mockup_draws_them(still_page, size):
  """The profile's pairs a line each, label beside value; Edit with its pencil; the command before the list of teams; the
  review's notice inside its column, with its icon."""
  opened, expect = still_page
  stand = users_stand()
  page = opened_on(opened, stand, size, route="#/users/bruno")
  expect(page.locator("#users-profile dl.nk-pairs dt").first).to_have_text("E-mail")
  page.wait_for_function("""() => [...document.querySelectorAll("#users-profile dt")].every((dt) => {
    const label = dt.getBoundingClientRect(), value = dt.nextElementSibling.getBoundingClientRect();
    return Math.abs(label.top - value.top) < 1 && Math.abs(value.left - label.right) < 1 && getComputedStyle(dt.nextElementSibling).textAlign === "left";
  })""", timeout=5000)
  expect(page.locator("#users-main .users-edit svg")).to_have_count(2)
  page.locator('#users-teams [data-role="teams"]').click()
  page.wait_for_function("""() => {
    const command = document.querySelector('.nk-sheet [data-act="cli"]'), list = document.querySelector(".nk-sheet .users-teams-found");
    return command && list && command.getBoundingClientRect().bottom <= list.getBoundingClientRect().top;
  }""", timeout=5000)
  expect(page.locator('.nk-sheet [data-act="cli"]')).to_have_count(1)
  page.locator('.nk-sheet [data-act="cancel"]').click()
  if size != DESK:
    page.locator("#app-back").click()
  new_user(page)
  wizard_to_review(page)
  expect(page.locator(".env-wiz .nk-notice svg")).to_have_count(1)
  page.wait_for_function("""() => {
    const note = document.querySelector(".env-wiz .nk-notice").getBoundingClientRect(), cards = document.querySelector(".env-wiz .env-rv-cards").getBoundingClientRect();
    return note.left >= cards.left - 1 && note.right <= cards.right + 1;
  }""", timeout=5000)
  shot(page, "new-user-no-team", size)


@pytest.mark.parametrize("size", SIZES)
def test_disable_and_enable_from_the_row_and_the_item(still_page, size):
  opened, expect = still_page
  stand = users_stand()
  page = opened_on(opened, stand, size)
  gate = stand.hold("PATCH", f"{USERS}/carla")
  row_act(page, "carla", "state", size)
  act = page.locator('#users-rows .nk-swipe[data-key="carla"] .nk-swipe-act[data-id="state"]')
  if size == DESK:
    expect(act).to_be_disabled()
  act.dispatch_event("click")
  gate.set()
  expect(page.locator(".nk-snack")).to_contain_text("carla disabled: cannot sign in")
  expect(page.locator('#users-rows [data-id="carla"].nk-pane-row .nk-state-chip')).to_have_text("Disabled")
  assert writes(stand) == [("PATCH", f"{USERS}/carla", {"spec": {"disabled": True}})]
  page.locator('#users-rows [data-id="carla"].nk-pane-row').click()
  expect(page.locator("#users-profile")).to_contain_text("Cannot sign in; teams and access are kept")
  item_act(page, "state")
  expect(page.locator(".nk-snack")).to_contain_text("carla enabled")
  assert writes(stand)[-1] == ("PATCH", f"{USERS}/carla", {"spec": {"disabled": False}})


@pytest.mark.parametrize("size", SIZES)
def test_one_s_own_user_is_not_disabled_and_is_not_offered_delete(still_page, size):
  opened, expect = still_page
  stand = users_stand()
  page = opened_on(opened, stand, size, route="#/users/dora-lima")
  expect(page.locator('#users-one .nk-item-bar [data-role="delete"]')).to_have_count(0)
  item_act(page, "state")
  expect(page.locator(".nk-snack")).to_contain_text("dora-lima was not disabled")
  expect(page.locator(".nk-snack")).to_contain_text("You cannot disable your own User: another administrator can.")
  baseline.assert_no_overflow(page)


@pytest.mark.parametrize("size", SIZES)
def test_delete_says_what_goes_and_the_list_comes_back_without_it(still_page, size):
  opened, expect = still_page
  stand = users_stand()
  page = opened_on(opened, stand, size)
  row_act(page, "bruno", "delete", size)
  box = page.locator(".project-delete")
  expect(box).to_have_attribute("data-state", "ready")
  expect(box.locator("h2")).to_have_text("Delete bruno?")
  text = box.locator(".project-delete-text")
  expect(text).to_have_text("bruno can no longer sign in and leaves 2 teams. This cannot be undone.")
  page.wait_for_function(BRIEF, arg=".project-delete-text", timeout=5000)
  expect(box.locator("li")).to_have_text(["paymentsTeam", "payments-oncallLoses its lead"])
  shot(page, "delete", size)
  ok = box.locator('[data-act="ok"]')
  expect(ok).to_be_disabled()
  actions_in_view(page, expect, box, ".nk-dialog-actions button")
  org.until(page, """() => { const node = document.querySelector(".project-delete"); return node.scrollHeight <= node.clientHeight + 1; }""")
  if size != DESK:
    targets_fit(page, ".project-delete")
  box.locator("input").fill("bruno")
  gate = stand.hold("DELETE", f"{USERS}/bruno")
  ok.click()
  ok.click(force=True)
  gate.set()
  expect(box).to_have_count(0)
  green(page, expect, "bruno deleted")
  ids_are(page, expect, ["carla", "dora-lima", "eli"])
  expect(page.locator('#users-rows [data-id="carla"].nk-pane-row')).to_be_focused()
  assert [at for _, at, _ in writes(stand)] == [f"{USERS}/bruno?dryRun=true", f"{USERS}/bruno"]


def test_a_user_the_api_keeps_is_said_with_the_bindings_that_name_it(still_page):
  opened, expect = still_page
  stand = users_stand()
  stand.bindings.append({"metadata": {"name": "carla-viewer"}, "spec": {"role": "viewer", "user": "carla", "owner": {"kind": "project", "id": org.PAY}}})
  stand.publish()
  for handle in ("carla", "bruno"):
    stand.answers[("DELETE", f"{USERS}/{handle}?dryRun=true")] = refused(409, "Refused")
  page = opened_on(opened, stand, SHORT)
  row_act(page, "carla", "delete", SHORT)
  box = page.locator(".project-delete")
  expect(box).to_have_attribute("data-state", "held")
  expect(box.locator("h2")).to_have_text("carla cannot be deleted yet")
  expect(box.locator("li")).to_have_text(["carla-viewerBinding"])
  box.locator(".cancel").click()
  row_act(page, "bruno", "delete", SHORT)
  expect(box.locator(".project-delete-text")).to_have_text("bruno has a machine or a binding, or is the last administrator of an Organization.")
  actions_in_view(page, expect, box, ".nk-dialog-actions button")
  assert [at for _, at, _ in writes(stand)] == [f"{USERS}/carla?dryRun=true", f"{USERS}/bruno?dryRun=true"]


def test_a_value_of_the_api_is_text_never_markup(still_page):
  opened, expect = still_page
  stand = users_stand()
  mark = '<img src=x onerror="window.__hit=1">'
  stand.users[1]["spec"].update(displayName=mark, email=f"{mark}@example.com")
  stand.bindings[1]["spec"]["role"] = mark
  next(each for each in stand.teams if each["metadata"]["name"] == PAYMENTS)["spec"]["name"] = mark
  stand.publish()
  page = opened_on(opened, stand, DESK, route="#/users/bruno")
  expect(page.locator("#users-profile")).to_contain_text(mark)
  expect(page.locator("#users-access")).to_contain_text(mark)
  page.locator('#users-teams [data-role="teams"]').click()
  expect(page.locator(".nk-sheet")).to_contain_text(mark)
  expect(page.locator("#users img, .nk-sheet img")).to_have_count(0)
  page.wait_for_function("() => window.__hit === undefined", timeout=5000)


def test_a_list_that_fails_keeps_the_screen_and_a_part_unread_is_said(still_page):
  opened, expect = still_page
  stand = users_stand()
  stand.reads[BINDINGS] = refused(503, "ReefMissing")
  page = opened_on(opened, stand, DESK, route="#/users/bruno")
  expect(page.locator("#users-access")).to_contain_text("The access could not be read.")
  # Unknown is never said as none: no count of administrators, and no "No Organization" of who has no team.
  expect(page.locator("#users-admins")).to_have_text("Administrators")
  expect(page.locator("#users-noteam")).to_have_text("No team · 1")
  expect(page.locator('#users-rows [data-id="eli"].nk-pane-row .nk-pane-row-meta')).to_have_text("0 teams · Never signed in")
  expect(page.locator("#users-teams .nk-row-title")).to_have_text(["payments", "payments-oncall"])
  stand.reads[USERS] = refused(503, "Unavailable")
  before = len(stand.got(USERS))
  page.locator('[data-act="refresh"]:visible').first.click()
  org.until(page, "() => !document.querySelector('#users-split [aria-busy=true]')")
  assert len(stand.got(USERS)) > before
  ids_are(page, expect, ["bruno", "carla", "dora-lima", "eli"])


@pytest.mark.parametrize("size", SIZES)
def test_the_screen_and_its_forms_in_portuguese(still_page, size):
  opened, expect = still_page
  stand = users_stand()
  page = opened_on(opened, stand, size, route="#/users/bruno")
  page.locator('[data-language="pt-BR"]').first.dispatch_event("click")
  expect(page.locator("#users-profile h3")).to_have_text("Perfil")
  expect(page.locator('#tabs [data-tab="users"] .label')).to_have_text("Usuários")
  if size != DESK:
    targets_fit(page, "#users-main")
  baseline.assert_no_overflow(page)
  page.locator('#users-teams [data-role="teams"]').click()
  expect(page.locator(".nk-sheet-actions button")).to_have_text(["Cancelar", "Salvar"])
  expect(page.locator('.nk-sheet [data-act="close"]')).to_have_attribute("aria-label", "Fechar")
  page.locator('.nk-sheet [data-act="cancel"]').click()
  item_act(page, "delete")
  box = page.locator(".project-delete")
  expect(box.locator("h2")).to_have_text("Apagar bruno?")
  page.wait_for_function(BRIEF, arg=".project-delete-text", timeout=5000)
  actions_in_view(page, expect, box, ".nk-dialog-actions button")


def test_on_a_phone_the_back_arrow_gives_the_list_back(still_page):
  opened, expect = still_page
  stand = users_stand()
  page = opened_on(opened, stand, PHONE)
  page.locator('#users-rows [data-id="carla"].nk-pane-row').click()
  expect(page.locator("#users-split")).to_have_attribute("data-pane", "item")
  page.locator("#app-back").click()
  expect(page.locator("#users-split")).to_have_attribute("data-pane", "list")
  expect(page).to_have_url(f"{stand.url}/#/users")


def test_a_user_that_does_not_exist_leaves_nothing_chosen(still_page):
  opened, expect = still_page
  stand = users_stand()
  page = opened_on(opened, stand, DESK, route="#/users/nobody")
  expect(page.locator("#users-nothing")).to_be_visible()
