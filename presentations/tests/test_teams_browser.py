"""The Teams screen (#3293, spec 0017; the mockup docs/specs/0017-user-onboarding/project-picker.html) in the real portal
(index.html, app.js, teams.js, kit.css, app.css) on the Organizations' stand-in API (test_organizations_browser.py): the
Teams destination beside the Organizations, the teams the context reaches with the admin team first and its chip, a
team's item (Lead, Members, Project, Open, its command), Open making the team's Members, Invitations and Access the
screen's tabs with their counts, the title and "Team of <node>", back returning to the tab, the item and the filter it
came from with the focus on Open; the people across the teams with Make lead and Remove from team; the invitations with
Resend and Revoke, never an e-mail; the bindings; the one Add, searching the Users or, refused that route (#3381), asking
for a handle, and inviting by e-mail for at most 30 days, each with the body and the command of the CLI; the actions shown
only to who may take them (failing closed); and the Organizations' old team routes landing here. Screenshot baselines
(#2706) at 390 x 844 and 1440 x 900, light and dark: the Teams tab (teams-list) and a team opened on a phone
(teams-opened). NEREUS_UPDATE_BASELINES=1 writes them again (docs/agent/decks.md). Skips when there is no browser."""
import copy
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
NOW, PHONE, DESK = org.NOW, org.PHONE, org.DESK
ORG, PAY = org.ORG, org.PAY
ADMINS, PAYMENTS, ONCALL, CHECKOUT_TEAM = org.ADMINS, org.PAYMENTS, org.ONCALL, org.CHECKOUT_TEAM
BINDINGS = [
  {"metadata": {"name": "example-administrators"}, "spec": {"role": "administrator", "team": ADMINS, "owner": {"kind": "Organization", "id": ORG}}},
  {"metadata": {"name": "payments-developers"}, "spec": {"role": "developer", "team": PAYMENTS, "owner": {"kind": "Project", "id": PAY}}},
  {"metadata": {"name": "payments-leads"}, "spec": {"role": "team-lead", "team": PAYMENTS, "position": "tech-lead", "owner": {"kind": "Project", "id": PAY}}},
]
USERS = [{"metadata": {"name": name}, "spec": {"email": f"{name}@example.com"}} for name in ("ana", "bruno", "carla", "dora-lima", "eli")]
FORBIDDEN_USERS = (403, {"error": {"code": "Forbidden", "message": "only an administrator of the instance may list the Users"}})


class Stand(org.Stand):
  """The Organizations' stand, with the bindings, the Users (an administrator's answer, or a test's refusal) and a PUT of
  a Member, as teams_routes applies it."""

  def __init__(self, users=True, **kwargs):
    super().__init__(**kwargs)
    self.reads["/v1/authorization/bindings"] = (200, {"items": copy.deepcopy(BINDINGS)})
    self.reads["/v1/core/users"] = (200, {"items": copy.deepcopy(USERS)}) if users else FORBIDDEN_USERS

  def wrote(self, method, path, body):
    if method == "PUT" and path.startswith("/v1/teams/members/"):
      name = path.rsplit("/", 1)[1]
      team = name.partition(".")[0]
      kept = [each for each in self.members.get(team, []) if each["metadata"]["name"] != name]
      self.members[team] = [*kept, {"metadata": {"name": name}, "spec": body["spec"]}]
      return 200, {"result": "configured" if len(kept) < len(self.members[team]) - 1 or not body.get("mustNotExist") else "created", "object": {}}
    return super().wrote(method, path, body)


def opened_on(opened, stand, size, route="#/teams", scheme="light"):
  page = opened(stand, size, scheme, NOW, route)
  page.locator("#teams:not([hidden]) #teams-split:not([data-loading])").wait_for()
  page.locator("#teams-rows [data-kind]:not([data-kind=placeholder]), #teams-rows .nk-pane-none").first.wait_for(state="attached")
  page.evaluate(org.STAND_INS, False)
  return page


def attributes_are(expect, locator, attribute, wanted):
  """Each match's attribute, in order, retried until the page gets there (never a one-shot read, #2263)."""
  expect(locator).to_have_count(len(wanted))
  for at, value in enumerate(wanted):
    expect(locator.nth(at)).to_have_attribute(attribute, value)


def ids(page):
  return [row.get_attribute("data-id") for row in page.locator("#teams-rows [data-kind]").all()]


def name(step, size, scheme="light"):
  return baseline.split_name(f"teams-{step}", size, scheme)


def still(page):
  page.evaluate("document.activeElement && document.activeElement.blur()")


def says(expect, box, title, kind="saved"):
  """The outcome that fills the form or the dialog that asked (#4470; test_teams_outcome_browser.py has the rest of it)."""
  panel = box.locator(f'.nk-outcome[data-kind="{kind}"]')
  expect(panel).to_have_accessible_name(title)
  return panel


def menu(page, row, entry):
  row.locator(".teams-more").click()
  page.locator(".nk-menu .nk-menu-item", has_text=entry).click()


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("size", [PHONE, DESK])
def test_the_teams_the_context_reaches_the_admin_team_first_with_its_chip(still_page, size, scheme):
  opened, expect = still_page
  stand = Stand()
  page = opened_on(opened, stand, size, scheme=scheme)
  expect(page.locator('#tabs [data-tab="teams"]')).to_have_attribute("aria-current", "page")
  # The screen's tabs, declared to the shell.
  attributes_are(expect, page.locator("#reef-tabs [data-own]"), "data-own", ["teams", "members", "invitations", "access"])
  # Every team of the Organization (its own and its Projects'), the admin team first, then by name; never another's.
  assert ids(page) == [ADMINS, CHECKOUT_TEAM, PAYMENTS, ONCALL]
  expect(page.locator(f'#teams-rows [data-id="{ADMINS}"] .teams-admin')).to_have_text("admin of example")
  expect(page.locator(f'#teams-rows [data-id="{PAYMENTS}"] .nk-pane-row-meta')).to_have_text("Lead dora-lima · 3 members · Team of payments")
  expect(page.locator(f'#teams-rows [data-id="{PAYMENTS}"] .teams-admin')).to_have_count(0)
  if size == DESK:
    # Side by side, the first team chosen: its facts, Open (the kit's filled button), the admin line and its command.
    expect(page.locator("#teams-name")).to_have_text("administrators")
    expect(page.locator('#teams-one [data-role="open"]')).to_have_class("nk-button nk-bar-button")
    expect(page.locator(".teams-admin-line")).to_have_text("Members of this team are administrators of example. Admin access")
    # The owner's row names its kind (#3403): an Organization's team says Organization, never Project.
    expect(page.locator("#teams-facts dt").nth(2)).to_have_text("Organization")
    expect(page.locator("#teams-facts dd").nth(2)).to_have_text("example")
    # The command behind the item header's terminal glyph (#3295), in the "CLI command" modal; Escape gives the focus back.
    expect(page.locator("#teams-main .nk-term")).to_have_count(0)
    glyph = page.locator('#teams-one [data-act="cli"]')
    expect(glyph).to_have_attribute("aria-label", "Show CLI command")
    glyph.click()
    modal = page.locator(".nk-cli")
    expect(modal.locator(".nk-cli-title")).to_have_text("CLI command")
    expect(modal.locator(".nk-cli-hint")).to_have_text("The portal shows the same as this command.")
    expect(modal.locator(".nk-term pre")).to_have_text(f"$ nereus teams get {ADMINS}")
    page.keyboard.press("Escape")
    expect(modal).to_have_count(0)
    expect(glyph).to_be_focused()
  expect(page.locator("#teams")).not_to_contain_text("@example.com")
  baseline.assert_no_overflow(page)
  still(page)
  baseline.matches(page, name("list", size, scheme))
  if size == DESK:
    # A Project's team says Project, with the Project's name (#3403).
    page.locator(f'#teams-rows [data-id="{PAYMENTS}"]').click()
    expect(page.locator("#teams-name")).to_have_text("payments")
    expect(page.locator("#teams-facts dt").nth(2)).to_have_text("Project")
    expect(page.locator("#teams-facts dd").nth(2)).to_have_text("payments")


def test_group_by_lead_puts_no_lead_last_and_the_admin_team_first_in_its_group(still_page):
  opened, expect = still_page
  stand = Stand()
  stand.members[ADMINS] = [org.member(ADMINS, "dora-lima", "owner")]
  page = opened_on(opened, stand, DESK)
  page.locator("#teams-group").click()
  page.locator(".nk-menu .nk-menu-item", has_text="Lead").click()
  titles = page.locator("#teams-rows .nk-group-title").all_text_contents()
  assert titles == ["bruno · 1", "carla · 1", "dora-lima · 1", "No lead · 1"], titles
  assert ids(page) == [ONCALL, CHECKOUT_TEAM, PAYMENTS, ADMINS]


def test_the_language_pill_redraws_the_teams_screen_in_place(still_page):
  """#3625: the chosen team, the tabs and the filter are drawn again in the new language, with no reload."""
  opened, expect = still_page
  page = opened_on(opened, Stand(), DESK)
  page.locator("#teams-filter").fill("pay")
  expect(page.locator("#teams-name")).to_have_text("payments")
  expect(page.locator("#teams-close")).to_have_text("Close")
  page.locator('[data-language="pt-BR"]').first.dispatch_event("click")
  expect(page.locator("#teams-close")).to_have_text("Fechar")
  expect(page.locator("#reef-tabs [data-own]")).to_contain_text(["Times", "Membros", "Convites", "Acesso"])
  expect(page.locator("#teams-filter")).to_have_attribute("placeholder", "Filtrar times")
  expect(page.locator("#teams-filter")).to_have_value("pay")
  expect(page.locator("#teams-name")).to_have_text("payments")


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("size", [PHONE, DESK])
def test_open_makes_the_team_s_tabs_and_back_returns_to_the_tab_the_item_and_the_filter(still_page, size, scheme):
  opened, expect = still_page
  stand = Stand()
  page = opened_on(opened, stand, size, scheme=scheme)
  page.locator("#teams-filter").fill("pay")
  # Side by side the first row shown is chosen already; on a phone a tap opens it.
  if size == PHONE:
    page.locator(f'#teams-rows [data-id="{PAYMENTS}"]').click()
  expect(page.locator("#teams-name")).to_have_text("payments")
  page.locator('#teams-one [data-role="open"]').click()
  expect(page).to_have_url(f"{stand.url}/#/teams/open/{PAYMENTS}")
  # The team's own tabs, each with its count; the title is the team's with the back arrow and "Team of <node>".
  expect(page.locator('#reef-tabs [data-own="members"] .tab-count')).to_have_text("3")
  expect(page.locator('#reef-tabs [data-own="invitations"] .tab-count')).to_have_text("2")
  expect(page.locator('#reef-tabs [data-own="access"] .tab-count')).to_have_text("2")
  expect(page.locator("#reef-tabs [data-own]")).to_have_count(3)
  expect(page.locator("#app-title")).to_have_text("payments")
  expect(page.locator("#app-subtitle")).to_have_text("Team of payments")
  expect(page.locator("#app-back")).to_be_focused()
  # The lead first, then the others by name.
  assert ids(page) == ["dora-lima", "bruno", "carla"]
  if size == PHONE:
    page.locator('#teams-rows [data-id="bruno"]').click()
    expect(page.locator("#teams-split")).to_have_attribute("data-pane", "item")
    baseline.assert_no_overflow(page)
    still(page)
    baseline.matches(page, name("opened", size, scheme))
    # On a phone the arrow gives the list back first, then leaves the team.
    page.locator("#app-back").click()
    expect(page.locator("#teams-split")).to_have_attribute("data-pane", "list")
  expect(page.locator("#shell-fab")).to_have_attribute("aria-label", "Add")
  page.locator('#reef-tabs [data-own="access"]').click()
  expect(page.locator('#teams-rows [data-kind="binding"]')).to_have_count(2)
  assert sorted(ids(page)) == ["payments-developers", "payments-leads"]
  # Access gives the team no member (#3398): no FAB until New binding exists.
  expect(page.locator("#shell-fab")).to_be_hidden()
  page.locator("#app-back").click()
  expect(page).to_have_url(f"{stand.url}/#/teams/teams/{PAYMENTS}")
  expect(page.locator("#teams-filter")).to_have_value("pay")
  expect(page.locator('#teams-rows [data-kind="team"]')).to_have_count(2)
  assert ids(page) == [PAYMENTS, ONCALL]
  if size == DESK:
    expect(page.locator(f'#teams-one [data-role="open"][data-team="{PAYMENTS}"]')).to_be_focused()


def test_the_members_tab_lists_each_person_once_and_makes_or_removes_the_lead_and_removes_with_a_confirm(still_page):
  opened, expect = still_page
  stand = Stand()
  page = opened_on(opened, stand, DESK, route="#/teams/members/bruno")
  assert ids(page) == ["bruno", "carla", "dora-lima"]
  expect(page.locator("#teams-name")).to_have_text("bruno")
  rows = page.locator("#teams-main [data-member]")
  attributes_are(expect, rows, "data-member", [f"{PAYMENTS}.bruno", f"{ONCALL}.bruno"])
  menu(page, page.locator(f'[data-member="{PAYMENTS}.bruno"]'), "Make lead")
  dialog = page.locator(".nk-dialog")
  expect(dialog.locator("h2")).to_have_text("Make bruno Lead of payments?")
  dialog.locator('[data-act="ok"]').click()
  says(expect, dialog, "bruno is now Lead of payments")
  expect(dialog).to_have_count(0)
  assert stand.sent("PUT", f"/v1/teams/members/{PAYMENTS}.bruno") == [{"spec": {"team": PAYMENTS, "user": "bruno", "kind": "person", "position": "tech-lead"}, "mustNotExist": False}]
  menu(page, page.locator(f'[data-member="{ONCALL}.bruno"]'), "Remove as lead")
  expect(dialog.locator("h2")).to_have_text("Remove bruno as lead of payments-oncall?")
  dialog.locator('[data-act="ok"]').click()
  says(expect, dialog, "bruno is no longer Lead of payments-oncall")
  expect(dialog).to_have_count(0)
  assert stand.sent("PUT", f"/v1/teams/members/{ONCALL}.bruno") == [{"spec": {"team": ONCALL, "user": "bruno", "kind": "person"}, "mustNotExist": False}]
  # Remove asks first, with the command; Cancel sends nothing.
  menu(page, page.locator(f'[data-member="{PAYMENTS}.bruno"]'), "Remove from team")
  page.locator(".nk-dialog").locator('[data-act="cli"]').click()
  expect(page.locator(".nk-cli .nk-term")).to_contain_text(f"nereus teams member delete bruno \\\n    --team {PAYMENTS}")
  page.keyboard.press("Escape")
  expect(page.locator(".nk-cli")).to_have_count(0)
  page.locator('.nk-dialog [data-act="cancel"]').click()
  assert stand.sent("DELETE", f"/v1/teams/members/{PAYMENTS}.bruno") == []
  menu(page, page.locator(f'[data-member="{PAYMENTS}.bruno"]'), "Remove from team")
  page.locator('.nk-dialog [data-act="ok"]').click()
  expect(page.locator(f'[data-member="{PAYMENTS}.bruno"]')).to_have_count(0)
  assert stand.sent("DELETE", f"/v1/teams/members/{PAYMENTS}.bruno") == [None]


def test_add_searches_the_users_and_sends_the_clis_body(still_page):
  opened, expect = still_page
  stand = Stand()
  page = opened_on(opened, stand, DESK, route=f"#/teams/open/{PAYMENTS}")
  expect(page.locator("#shell-fab")).to_have_attribute("aria-label", "Add")
  page.locator("#shell-fab").click()
  dialog = page.locator(".teams-add")
  ok = dialog.locator('[data-act="ok"]')
  expect(ok).to_be_disabled()
  search = dialog.locator('input[name="user"]')
  expect(search).to_be_enabled()
  search.fill("an")
  # Never one in the team already: dora-lima is (and bruno and carla).
  attributes_are(expect, dialog.locator("[data-user]"), "data-user", ["ana"])
  expect(ok).to_be_disabled()
  expect(ok).to_have_attribute("title", "Pick a User in the list")
  dialog.locator('[data-user="ana"]').click()
  dialog.locator('input[name="position"]').fill("backend")
  # The labelled button opens the CLI command over the form (#3295): Copy says Copied and announces it, Escape closes
  # only the modal, and the focus goes back to the button.
  show = dialog.locator('[data-act="cli"]')
  expect(show).to_have_text("Show CLI command")
  show.click()
  modal = page.locator(".nk-cli")
  expect(modal.locator(".nk-term pre")).to_have_text(f"$ nereus teams member create ana \\\n    --team {PAYMENTS} \\\n    --position backend")
  expect(modal.locator(".nk-cli-hint")).to_have_text("The portal runs the same as this command.")
  expect(modal.locator('[data-act="copy"]')).to_be_focused()
  modal.locator('[data-act="copy"]').click()
  expect(modal.locator('[data-act="copy"]')).to_have_text("Copied")
  expect(modal.locator('[role="status"]')).to_have_text("Copied")
  page.wait_for_function("(want) => JSON.stringify(window.__copied) === JSON.stringify(want)", arg=[f"nereus teams member create ana \\\n    --team {PAYMENTS} \\\n    --position backend"])
  page.keyboard.press("Escape")
  expect(modal).to_have_count(0)
  expect(dialog).to_be_visible()
  expect(show).to_be_focused()
  expect(ok).to_be_enabled()
  ok.click()
  says(expect, dialog, "ana added to payments")
  assert stand.sent("PUT", f"/v1/teams/members/{PAYMENTS}.ana") == [{"spec": {"team": PAYMENTS, "user": "ana", "kind": "person", "position": "backend"}, "mustNotExist": True}]
  expect(page.locator('#reef-tabs [data-own="members"] .tab-count')).to_have_text("4")


def test_a_second_escape_while_the_cli_modal_leaves_never_closes_the_sheet_under_it(still_page):
  """The CLI command's 150 ms way out (motion on): the box keeps Escape and Tab until it is gone (#3295)."""
  opened, expect = still_page
  page = opened_on(opened, Stand(), DESK, route=f"#/teams/open/{PAYMENTS}")
  page.emulate_media(reduced_motion="no-preference")
  page.locator("#shell-fab").click()
  dialog = page.locator(".teams-add")
  show = dialog.locator('[data-act="cli"]')
  show.click()
  expect(page.locator('.nk-cli [data-act="copy"]')).to_be_focused()
  page.keyboard.press("Escape")
  page.keyboard.press("Escape")
  page.keyboard.press("Tab")
  expect(page.locator(".nk-cli")).to_have_count(0)
  expect(dialog).to_be_visible()
  expect(show).to_be_focused()


def test_add_without_the_users_route_asks_for_a_handle_and_shows_a_refusal_in_the_api_s_words(still_page):
  opened, expect = still_page
  stand = Stand(users=False)
  stand.answers[("PUT", f"/v1/teams/members/{PAYMENTS}.nobody")] = (404, {"error": {"code": "NotFound", "message": "teams/payments/members/nobody: the user nobody does not exist: see 'nereus user list'"}})
  page = opened_on(opened, stand, DESK, route="#/teams/members")
  page.locator("#shell-fab").click()
  dialog = page.locator(".teams-add")
  handle = dialog.locator('input[name="handle"]')
  expect(handle).to_be_visible()
  expect(dialog.locator('input[name="user"]')).to_be_hidden()
  # From the Members tab the team is chosen among the teams shown.
  dialog.locator(f'[data-team="{PAYMENTS}"]').click()
  ok = dialog.locator('[data-act="ok"]')
  expect(ok).to_be_disabled()
  handle.fill("nobody")
  ok.click()
  red = says(expect, dialog, "nobody was not added to payments", "failed")
  expect(red.locator("p").first).to_contain_text("the user nobody does not exist")
  red.locator('[data-act="form"]').click()
  expect(handle).to_have_value("nobody")
  handle.fill("eli")
  ok.click()
  expect(dialog).to_have_count(0)
  assert stand.sent("PUT", f"/v1/teams/members/{PAYMENTS}.eli") == [{"spec": {"team": PAYMENTS, "user": "eli", "kind": "person"}, "mustNotExist": True}]


def test_invite_by_email_refuses_a_link_over_30_days_and_shows_the_link_once(still_page):
  opened, expect = still_page
  stand = Stand()
  page = opened_on(opened, stand, DESK, route=f"#/teams/open/{PAYMENTS}")
  page.locator("#shell-fab").click()
  dialog = page.locator(".teams-add")
  dialog.locator('input[name="user"]').fill("dana@example.com")
  expect(dialog.locator(".teams-miss")).to_contain_text("No User matches")
  ok = dialog.locator('[data-act="ok"]')
  expect(ok).to_have_text("Invite by e-mail")
  # The sheet shows the command of the button offered, with the e-mail typed (#3400).
  dialog.locator('[data-act="cli"]').click()
  expect(page.locator(".nk-cli .nk-term pre")).to_have_text(f"$ nereus invitation create \\\n    --team {PAYMENTS} \\\n    --email dana@example.com \\\n    --invitation-expires 7d")
  page.locator('.nk-cli [data-act="close"]').click()
  expect(page.locator(".nk-cli")).to_have_count(0)
  ok.click()
  expect(dialog.locator('input[name="email"]')).to_have_value("dana@example.com")
  # 7d by default; no Never; a custom span over 30 days is refused.
  expect(dialog.locator('[data-expiry="7d"]')).to_have_attribute("aria-pressed", "true")
  attributes_are(expect, dialog.locator("[data-expiry]"), "data-expiry", ["1h", "4h", "1d", "7d", "30d", "custom"])
  dialog.locator('[data-expiry="custom"]').click()
  custom = dialog.locator(".nk-expiry-custom")
  expect(custom.locator("input")).to_be_visible()
  expect(custom).to_contain_text("Custom span")
  expect(custom.locator("input")).to_have_value("7d")
  custom.locator("input").fill("2d12h")
  expect(dialog.locator(".nk-expiry-said")).to_have_text("")
  expect(ok).to_be_enabled()
  custom.locator("input").fill("31d")
  expect(dialog.locator(".nk-expiry-said")).to_have_text("An invitation lasts 30 days at most.")
  expect(ok).to_be_disabled()
  custom.locator("input").fill("2w")
  expect(dialog.locator(".nk-expiry-said")).to_have_text("Write a span such as 12h or 2d.")
  expect(ok).to_be_disabled()
  custom.locator("input").fill("31d")
  # The invitation's chips are New environment's size (the one rule, .nk-expiry-chips .nk-chip, #3476).
  expect(dialog.locator('.nk-expiry-chips [data-expiry="1h"]')).to_have_css("min-height", "40px")
  expect(dialog.locator('.nk-expiry-chips [data-expiry="1h"]')).to_have_css("min-width", "60px")
  dialog.locator('[data-expiry="30d"]').click()
  dialog.locator('[data-act="cli"]').click()
  expect(page.locator(".nk-cli .nk-term")).to_contain_text(f"nereus invitation create \\\n    --team {PAYMENTS} \\\n    --email dana@example.com \\\n    --invitation-expires 30d")
  page.locator('.nk-cli [data-act="close"]').click()
  expect(page.locator(".nk-cli")).to_have_count(0)
  expect(ok).to_be_enabled()
  ok.click()
  link = f"https://portal.example.com/invitations/accept#{org.TOKENS[0]}"
  expect(page.locator(".teams-link-text")).to_have_text(link)
  assert stand.sent("POST", "/v1/authentication/invitations") == [{"spec": {"team": PAYMENTS, "email": "dana@example.com", "invitationExpires": "30d"}}]
  expect(page).to_have_url(f"{stand.url}/#/teams/open/{PAYMENTS}/invitations/inv-new4")
  assert org.TOKENS[0] not in page.url and all(org.TOKENS[0] not in at for _, at, _ in stand.requests)


def test_the_invitation_s_e_mail_typed_key_by_key_keeps_its_caret_and_its_order(still_page):
  """Item 8 of the phone review on #3405: the e-mail field, checked on every key, is never drawn again under the person
  typing, so the caret stays at the end and the text comes out in order. The Users are held back first: the search takes
  no key until they are read, and press_sequentially, unlike fill, does not wait for that (#3636)."""
  opened, expect = still_page
  page = opened_on(opened, Stand(), DESK, route=f"#/teams/open/{PAYMENTS}")
  held = []
  page.route("**/v1/core/users*", held.append, times=1)
  with page.expect_request("**/v1/core/users*"):
    page.locator("#shell-fab").click()
  dialog = page.locator(".teams-add")
  user = dialog.locator('input[name="user"]')
  expect(user).to_be_disabled()
  held[0].continue_()
  expect(user).to_be_enabled()
  user.press_sequentially("nobody")
  dialog.locator('[data-act="ok"]').click()
  email = dialog.locator('input[name="email"]')
  expect(email).to_be_focused()
  email.press_sequentially("dana@example.com")
  expect(email).to_have_value("dana@example.com")
  expect(user).to_have_value("nobody")


def test_resend_and_revoke_an_invitation_named_by_the_e_mail_the_api_answers(still_page):
  """#3401: a pending invitation names the e-mail it was sent to, as the API answers it (whole, the owner's decision of
  2026-12-17), in its row and first in its details; one that names no e-mail keeps its id."""
  opened, expect = still_page
  stand = Stand()
  page = opened_on(opened, stand, DESK, route="#/teams/invitations/inv-7qk2m4")
  assert ids(page) == ["inv-1ab2cd", "inv-3oc4ll", "inv-7qk2m4"]
  expect(page.locator('#teams-rows [data-id="inv-1ab2cd"] .nk-pane-row-name')).to_have_text("eli@example.com")
  expect(page.locator('#teams-rows [data-id="inv-1ab2cd"] .nk-pane-row-meta')).to_contain_text("inv-1ab2cd")
  expect(page.locator('#teams-rows [data-id="inv-7qk2m4"] .nk-pane-row-name')).to_have_text("inv-7qk2m4")
  expect(page.locator("#teams-note")).to_have_text("An invitation lasts 30 days at most.")
  expect(page.locator("#teams-one .nk-state-chip")).to_have_text("Expired")
  page.locator('#teams-one [data-role="resend"]').click()
  expect(page.locator(".teams-link-text")).to_have_text(f"https://portal.example.com/invitations/accept#{org.TOKENS[0]}")
  assert stand.sent("PUT", "/v1/authentication/invitations/inv-7qk2m4") == [{"spec": {}}]
  page.locator('#teams-one [data-role="revoke"]').click()
  page.locator(".nk-dialog").locator('[data-act="cli"]').click()
  expect(page.locator(".nk-cli .nk-term")).to_contain_text("nereus invitation delete inv-7qk2m4")
  page.keyboard.press("Escape")
  expect(page.locator(".nk-cli")).to_have_count(0)
  page.locator('.nk-dialog [data-act="ok"]').click()
  expect(page.locator('#teams-rows [data-id="inv-7qk2m4"]')).to_have_count(0)
  # On a desktop the row's hover actions cover its middle: click its left end.
  page.locator('#teams-rows [data-id="inv-1ab2cd"]').click()
  expect(page.locator("#teams-name")).to_have_text("eli@example.com")


def test_the_actions_hide_on_any_other_answer_of_can_i_failing_closed(still_page):
  opened, expect = still_page
  stand = Stand(can={})
  page = opened_on(opened, stand, DESK, route=f"#/teams/open/{CHECKOUT_TEAM}")
  expect(page.locator("#teams-name")).to_have_text("carla")
  expect(page.locator("#shell-fab")).to_be_hidden()
  expect(page.locator("#teams-main .teams-more")).to_have_count(0)
  # The tech-lead manages their own team without any role.
  page.goto(f"{stand.url}/#/teams/open/{PAYMENTS}/members/bruno")
  page.locator("#teams-main .teams-more").first.wait_for()
  expect(page.locator("#shell-fab")).to_be_visible()


@pytest.mark.parametrize("route", [f"#/organizations/{ORG}/teams/{ADMINS}", f"#/organizations/{ORG}/projects/{PAY}/{PAYMENTS}"])
def test_the_organizations_old_team_routes_land_on_the_teams_screen_with_the_team_opened(still_page, route):
  opened, expect = still_page
  stand = Stand()
  page = opened(stand, DESK, "light", NOW, route)
  team = route.rsplit("/", 1)[1]
  expect(page).to_have_url(f"{stand.url}/#/teams/open/{team}")
  page.locator("#teams:not([hidden]) #teams-split:not([data-loading])").wait_for()
  expect(page.locator('#tabs [data-tab="teams"]')).to_have_attribute("aria-current", "page")


@pytest.mark.parametrize("refusal", [org.FORBIDDEN, (409, {"error": {"code": "Refused", "message": f"teams/members/{PAYMENTS}.bruno: refused. Nothing was changed."}})])
def test_a_refused_remove_shows_the_api_s_message_and_keeps_the_member(still_page, refusal):
  opened, expect = still_page
  stand = Stand()
  stand.answers[("DELETE", f"/v1/teams/members/{PAYMENTS}.bruno")] = refusal
  page = opened_on(opened, stand, DESK, route=f"#/teams/open/{PAYMENTS}/members/bruno")
  menu(page, page.locator(f'[data-member="{PAYMENTS}.bruno"]'), "Remove from team")
  page.locator('.nk-dialog [data-act="ok"]').click()
  red = says(expect, page.locator(".nk-dialog"), "bruno was not removed from payments", "failed")
  expect(red.locator("p").first).to_have_text(refusal[1]["error"]["message"])
  expect(page.locator(f'[data-member="{PAYMENTS}.bruno"]')).to_have_count(1)


def test_the_last_administrator_who_leaves_is_refused_in_the_api_s_words(still_page):
  opened, expect = still_page
  stand = Stand()
  stand.answers[("DELETE", f"/v1/teams/teams/{ADMINS}/membership")] = org.LAST
  page = opened_on(opened, stand, DESK, route="#/teams/members/dora-lima")
  menu(page, page.locator(f'[data-member="{ADMINS}.dora-lima"]'), "Leave team")
  page.locator(".nk-dialog").locator('[data-act="cli"]').click()
  expect(page.locator(".nk-cli .nk-term")).to_contain_text(f"nereus teams leave {ADMINS}")
  page.keyboard.press("Escape")
  expect(page.locator(".nk-cli")).to_have_count(0)
  page.locator('.nk-dialog [data-act="ok"]').click()
  red = says(expect, page.locator(".nk-dialog"), "You did not leave administrators", "failed")
  expect(red.locator("p").first).to_contain_text("dora-lima is the last administrator of organization/example")
  assert stand.sent("DELETE", f"/v1/teams/teams/{ADMINS}/membership") == [None]


@pytest.mark.parametrize("act", ["leave", "remove"])
@pytest.mark.parametrize("language, why", [("en", "The other administrators never signed in: one of them has to sign in first."), ("pt-BR", "As outras pessoas que administram nunca entraram: uma delas precisa entrar antes.")])
def test_the_last_administrator_who_has_signed_in_is_told_so_in_the_person_s_language(still_page, act, language, why):
  opened, expect = still_page
  stand = Stand()
  refusal = (409, {"error": {**org.LAST[1]["error"], "lastAdministrator": "neverSignedIn"}})
  route, member, write, label = {
    "leave": ("#/teams/members/dora-lima", f"{ADMINS}.dora-lima", ("DELETE", f"/v1/teams/teams/{ADMINS}/membership"), {"en": "Leave team", "pt-BR": "Sair do time"}),
    "remove": (f"#/teams/open/{PAYMENTS}/members/bruno", f"{PAYMENTS}.bruno", ("DELETE", f"/v1/teams/members/{PAYMENTS}.bruno"), {"en": "Remove from team", "pt-BR": "Remover do time"}),
  }[act]
  stand.answers[write] = refusal
  page = opened_on(opened, stand, DESK, route=route)
  if language != "en":
    page.evaluate(f"window.localStorage.setItem('nereus.language', '{language}')")
    page.reload()
    page.locator(f"html[lang={language}] #teams:not([hidden]) #teams-split:not([data-loading])").wait_for()
  menu(page, page.locator(f'#teams-main [data-member="{member}"]'), label[language])
  page.locator('.nk-dialog [data-act="ok"]').click()
  red = page.locator('.nk-dialog .nk-outcome[data-kind="failed"]')
  expect(red.locator("p").first).to_have_text(why)


def test_leave_reads_me_again_so_the_context_follows(still_page):
  opened, expect = still_page
  stand = Stand(me=org.BOTH)
  page = opened_on(opened, stand, DESK, route="#/teams/members/dora-lima")
  org_part = page.locator('#context-crumb [data-kind="org"]')
  expect(org_part.locator(".context-part-arrow")).to_have_count(1)
  stand.after = lambda method, path: setattr(stand, "me", org.ME) if method == "DELETE" else None
  reads = len(stand.got("/v1/me"))
  menu(page, page.locator(f'[data-member="{PAYMENTS}.dora-lima"]'), "Leave team")
  page.locator('.nk-dialog [data-act="ok"]').click()
  # One Organization left: nothing to change, so its part loses its arrow.
  expect(org_part.locator(".context-part-arrow")).to_have_count(0)
  assert len(stand.got("/v1/me")) > reads


def test_a_failed_read_of_the_invitations_or_the_bindings_says_so_instead_of_none(still_page):
  opened, expect = still_page
  stand = Stand()
  stand.reads["/v1/authentication/invitations"] = (503, {"error": {"code": "ReefMissing", "message": "the authentication reef is not installed"}})
  stand.reads["/v1/authorization/bindings"] = (403, {"error": {"code": "Forbidden", "message": "only an administrator may list the bindings"}})
  page = opened_on(opened, stand, DESK, route="#/teams/invitations")
  expect(page.locator("#teams-list-notice")).to_have_text("the authentication reef is not installed")
  page.locator('#reef-tabs [data-own="access"]').click()
  expect(page.locator("#teams-list-notice")).to_have_text("only an administrator may list the bindings")


def test_a_lead_change_in_flight_makes_one_call_and_its_dialog_waits(still_page):
  opened, expect = still_page
  stand = Stand()
  release = stand.hold("PUT", f"/v1/teams/members/{PAYMENTS}.bruno")
  page = opened_on(opened, stand, DESK, route=f"#/teams/open/{PAYMENTS}/members/bruno")
  menu(page, page.locator(f'[data-member="{PAYMENTS}.bruno"]'), "Make lead")
  dialog = page.locator(".nk-dialog")
  ok = dialog.locator('[data-act="ok"]')
  ok.dblclick()
  expect(ok).to_have_attribute("aria-busy", "true")
  expect(dialog.locator(".cancel")).to_be_disabled()
  page.keyboard.press("Escape")
  expect(dialog).to_be_visible()
  release.set()
  says(expect, dialog, "bruno is now Lead of payments")
  expect(dialog).to_have_count(0)
  # The menu it was asked from, drawn again, has the focus and works.
  expect(page.locator(f'[data-member="{PAYMENTS}.bruno"] .teams-more')).to_be_focused()
  assert len(stand.sent("PUT", f"/v1/teams/members/{PAYMENTS}.bruno")) == 1


def test_resend_in_flight_is_busy_a_second_click_sends_nothing_and_it_comes_back(still_page):
  """#3397: a double click on Resend against a slow route sends one request; the button is busy (disabled, aria-busy)
  while it runs, also when the screen draws it again, and comes back after the answer."""
  opened, expect = still_page
  stand = Stand()
  path = "/v1/authentication/invitations/inv-7qk2m4"
  release = stand.hold("PUT", path)
  page = opened_on(opened, stand, DESK, route="#/teams/invitations/inv-7qk2m4")
  resend = page.locator('#teams-one [data-role="resend"]')
  resend.dblclick()
  expect(resend).to_have_attribute("aria-busy", "true")
  expect(resend).to_be_disabled()
  resend.click(force=True)
  release.set()
  expect(page.locator(".nk-snack")).to_contain_text("New link made")
  expect(resend).not_to_have_attribute("aria-busy", "true")
  expect(resend).to_be_enabled()
  assert len(stand.sent("PUT", path)) == 1


def test_a_cancelled_revoke_or_remove_gives_the_focus_back_to_its_button_never_busy(still_page):
  """#3397, the Fable review: the button turns busy once the person confirms, never while the confirmation is only open,
  so Cancel gives the focus back to an enabled button."""
  opened, expect = still_page
  stand = Stand()
  page = opened_on(opened, stand, DESK, route="#/teams/invitations/inv-7qk2m4")
  revoke = page.locator('#teams-one [data-role="revoke"]')
  revoke.click()
  expect(revoke).not_to_have_attribute("aria-busy", "true")
  page.locator('.nk-dialog [data-act="cancel"]').click()
  expect(page.locator(".nk-dialog")).to_have_count(0)
  expect(revoke).to_be_focused()
  expect(revoke).to_be_enabled()
  expect(revoke).not_to_have_attribute("aria-busy", "true")
  page = opened_on(opened, stand, DESK, route=f"#/teams/open/{PAYMENTS}/members/bruno")
  more = page.locator(f'[data-member="{PAYMENTS}.bruno"] .teams-more')
  menu(page, page.locator(f'[data-member="{PAYMENTS}.bruno"]'), "Remove from team")
  page.locator('.nk-dialog [data-act="cancel"]').click()
  expect(page.locator(".nk-dialog")).to_have_count(0)
  expect(more).to_be_focused()
  expect(more).to_be_enabled()
  expect(more).not_to_have_attribute("aria-busy", "true")
  assert stand.sent("DELETE", "/v1/authentication/invitations/inv-7qk2m4") == []


def test_a_refused_revoke_in_flight_is_busy_sends_one_request_and_comes_back(still_page):
  """#3397: Revoke, confirmed, stays busy in its dialog while its slow call runs, a second click sends nothing, and after a
  refusal the dialog, then the button that opened it, are enabled again."""
  opened, expect = still_page
  stand = Stand()
  path = "/v1/authentication/invitations/inv-7qk2m4"
  stand.answers[("DELETE", path)] = org.FORBIDDEN
  release = stand.hold("DELETE", path)
  page = opened_on(opened, stand, DESK, route="#/teams/invitations/inv-7qk2m4")
  revoke = page.locator('#teams-one [data-role="revoke"]')
  revoke.click()
  dialog = page.locator(".nk-dialog")
  ok = dialog.locator('[data-act="ok"]')
  ok.click()
  expect(ok).to_have_attribute("aria-busy", "true")
  expect(ok).to_be_disabled()
  ok.click(force=True)
  release.set()
  red = says(expect, dialog, "The invitation of inv-7qk2m4 was not revoked", "failed")
  expect(red.locator("p").first).to_have_text(org.FORBIDDEN[1]["error"]["message"])
  red.locator('[data-act="form"]').click()
  expect(ok).to_be_enabled()
  dialog.locator(".cancel").click()
  expect(dialog).to_have_count(0)
  expect(revoke).to_be_focused()
  expect(revoke).to_be_enabled()
  assert len(stand.sent("DELETE", path)) == 1


def test_a_team_opened_outside_the_teams_read_reads_its_members_and_its_actions(still_page):
  """Review of #3293: with checkout the active Project, payments opened by a link (a Project's chip, a bookmark, an old
  route) is read before it shows: its members, its counts and its Add, never an empty team with no actions."""
  opened, expect = still_page
  stand = Stand()
  page = opened(stand, DESK, "light", NOW, "#/profile/profile")
  page.locator("#profile:not([hidden])").wait_for()
  page.evaluate(f"window.localStorage.setItem('nereus.project', JSON.stringify({{'{ORG}': '{org.CHECKOUT}'}}))")
  page.reload()
  page.evaluate("() => { window.location.hash = '#/teams'; }")
  expect(page.locator("#teams-rows [data-kind=team]")).to_have_count(1)
  expect(page.locator(f'#teams-rows [data-id="{CHECKOUT_TEAM}"]')).to_have_count(1)
  page.evaluate(f"() => {{ window.location.hash = '#/teams/open/{PAYMENTS}/members/bruno'; }}")
  expect(page.locator("#app-title")).to_have_text("payments")
  expect(page.locator('#reef-tabs [data-own="members"] .tab-count')).to_have_text("3")
  expect(page.locator("#shell-fab")).to_have_attribute("aria-label", "Add")
  expect(page.locator(f'[data-member="{PAYMENTS}.bruno"] .teams-more')).to_have_count(1)


def test_a_team_that_does_not_exist_lands_on_the_teams_tab_and_says_so(still_page):
  """Review of #3293: an unknown team in the URL is no dead end: the Teams tab, the URL replaced, a snack naming it."""
  opened, expect = still_page
  stand = Stand()
  page = opened(stand, DESK, "light", NOW, "#/teams/open/team-zzzzzzzzzz")
  expect(page).to_have_url(f"{stand.url}/#/teams")
  expect(page.locator(".nk-snack")).to_contain_text("No team team-zzzzzzzzzz here")
  attributes_are(expect, page.locator("#reef-tabs [data-own]"), "data-own", ["teams", "members", "invitations", "access"])
  expect(page.locator("#app-back")).to_be_hidden()


def test_the_menu_s_teams_leaves_an_opened_team_for_the_teams_tab(still_page):
  opened, expect = still_page
  stand = Stand()
  page = opened_on(opened, stand, DESK, route=f"#/teams/open/{PAYMENTS}/invitations")
  expect(page.locator("#app-title")).to_have_text("payments")
  org.navigation.through_the_menu(page, "teams")
  expect(page).to_have_url(f"{stand.url}/#/teams")
  attributes_are(expect, page.locator("#reef-tabs [data-own]"), "data-own", ["teams", "members", "invitations", "access"])
  expect(page.locator("#app-back")).to_be_hidden()


@pytest.mark.parametrize("route", [f"#/organizations/{ORG}/teams/", f"#/organizations/{ORG}/teams/{PAYMENTS}/invitations"])
def test_an_old_route_with_a_trailing_slash_or_a_tab_lands_on_the_teams_screen(still_page, route):
  opened, expect = still_page
  stand = Stand()
  page = opened(stand, DESK, "light", NOW, route)
  expect(page).to_have_url(f"{stand.url}/" + ("#/teams" if route.endswith("/") else f"#/teams/open/{PAYMENTS}/invitations"))


def test_an_old_route_of_an_organization_me_does_not_list_switches_to_none(still_page):
  opened, expect = still_page
  stand = Stand()
  page = opened(stand, DESK, "light", NOW, f"#/organizations/org-zzzzzzzzzz/teams/{PAYMENTS}")
  # The end of the start, however slow the machine: the address is changed before the Teams are shown (#4512).
  page.locator("#teams:not([hidden])").wait_for(timeout=120000)
  expect(page).to_have_url(f"{stand.url}/#/teams/open/{PAYMENTS}")
  expect(page.locator("#app-title")).to_have_text("payments")
  # The Organization /v1/me does not list is never kept as the current one.
  stored = page.evaluate("window.localStorage.getItem('nereus.organization')")
  assert stored != "org-zzzzzzzzzz"


def test_add_shows_a_member_already_in_the_team_disabled_and_never_offers_an_invitation_for_them(still_page):
  opened, expect = still_page
  stand = Stand()
  page = opened_on(opened, stand, DESK, route=f"#/teams/open/{PAYMENTS}")
  page.locator("#shell-fab").click()
  dialog = page.locator(".teams-add")
  dialog.locator('input[name="user"]').fill("bruno")
  row = dialog.locator('[data-user="bruno"]')
  expect(row).to_be_disabled()
  expect(row).to_contain_text("Already in payments")
  expect(dialog.locator(".teams-miss")).to_be_hidden()
  ok = dialog.locator('[data-act="ok"]')
  expect(ok).to_have_text("Add")
  expect(ok).to_be_disabled()


def test_add_in_flight_holds_the_dialog_still_and_the_outcome_names_the_user_sent(still_page):
  opened, expect = still_page
  stand = Stand()
  release = stand.hold("PUT", f"/v1/teams/members/{PAYMENTS}.ana")
  page = opened_on(opened, stand, DESK, route=f"#/teams/open/{PAYMENTS}")
  page.locator("#shell-fab").click()
  dialog = page.locator(".teams-add")
  dialog.locator('input[name="user"]').fill("ana")
  dialog.locator('[data-user="ana"]').click()
  dialog.locator('[data-act="ok"]').click()
  for each in ('[data-act="cancel"]', '[data-act="close"]', 'input[name="position"]', '.teams-picked button'):
    expect(dialog.locator(each)).to_be_disabled()
  expect(dialog.locator('[data-act="ok"]')).to_be_disabled()
  expect(dialog.locator('[data-act="ok"]')).to_have_attribute("aria-busy", "true")
  release.set()
  says(expect, dialog, "ana added to payments")
  assert len(stand.sent("PUT", f"/v1/teams/members/{PAYMENTS}.ana")) == 1


def test_the_teams_tab_names_its_chips_group_for_what_it_does(still_page):
  opened, expect = still_page
  page = opened_on(opened, Stand(), DESK)
  expect(page.locator("#teams-chips")).to_have_attribute("aria-label", "Group by and sort")


INVITE_TAB_NOTE = "An invitation lasts 30 days at most."
BIND_TAB_NOTE = "Each row is a Binding: it gives one role to a team, at a node and everything under it."


@pytest.mark.parametrize("kind", ["invitation", "binding"])
def test_a_row_keeps_its_two_lines_when_chosen_and_the_chosen_item_heads_with_the_same_two_and_the_tab_s_note_stays(still_page, kind):
  """#3412, #3415: an invitation's row and a Binding's row read the same closed and chosen (the item's header says what
  the row said), and the list's note does not change on choosing one. A Binding is titled by its name, then the role it
  gives, to whom and where."""
  opened, expect = still_page
  route, row_id, title, line, note = {
    "invitation": ("#/teams/invitations", "inv-1ab2cd", "eli@example.com", "inv-1ab2cd · team payments · expires 2026-12-19", INVITE_TAB_NOTE),
    "binding": ("#/teams/access", "payments-leads", "payments-leads", "gives team-lead to team payments, tech-lead only, at payments", BIND_TAB_NOTE),
  }[kind]
  page = opened_on(opened, Stand(), PHONE, route=route)
  row = page.locator(f'#teams-rows [data-id="{row_id}"]')
  expect(row.locator(".nk-pane-row-name")).to_have_text(title)
  expect(row.locator(".nk-pane-row-meta")).to_have_text(line)
  expect(page.locator("#teams-note")).to_have_text(note)
  row.click()
  expect(page.locator("#teams-split")).to_have_attribute("data-pane", "item")
  expect(page.locator("#teams-name")).to_have_text(title)
  expect(page.locator("#teams-item-line")).to_have_text(line)
  expect(row.locator(".nk-pane-row-name")).to_have_text(title)
  expect(row.locator(".nk-pane-row-meta")).to_have_text(line)
  expect(page.locator("#teams-note")).to_have_text(note)
  expect(page.locator("#teams-note")).to_be_hidden()  # the list is behind the item on a phone, its note unchanged


@pytest.mark.parametrize("lang", ["en", "pt-BR"])
def test_a_binding_s_row_wraps_its_line_so_where_is_never_cut_on_a_phone(still_page, lang):
  """#3415: the row of the Binding with a position shows its whole second line (nothing cut in width or in height), in
  English and in Portuguese, whose line is longer."""
  opened, expect = still_page
  page = opened_on(opened, Stand(), PHONE, route="#/teams/access")
  if lang == "pt-BR":
    page.evaluate("window.localStorage.setItem('nereus.language', 'pt-BR')")
    page.reload()
  meta = page.locator('#teams-rows [data-id="payments-leads"] .nk-pane-row-meta')
  expect(meta).to_have_text("gives team-lead to team payments, tech-lead only, at payments" if lang == "en" else "dá team-lead ao time payments, só tech-lead, em payments")
  page.wait_for_function("""() => {
    const meta = document.querySelector('#teams-rows [data-id="payments-leads"] .nk-pane-row-meta');
    const box = meta.getBoundingClientRect(), row = meta.closest('.nk-pane-row').getBoundingClientRect();
    return box.height > 0 && meta.scrollWidth <= meta.clientWidth && meta.scrollHeight <= meta.clientHeight && box.bottom <= row.bottom;
  }""")


def test_a_binding_s_list_says_each_row_is_a_binding_and_a_chosen_one_names_its_role(still_page):
  """#3415: the Access tab's note, the title of a Binding's row (never the role's name) and the chosen Binding's Role fact."""
  opened, expect = still_page
  page = opened_on(opened, Stand(), DESK, route="#/teams/access/payments-developers")
  expect(page.locator("#teams-note")).to_have_text(BIND_TAB_NOTE)
  expect(page.locator("#teams-rows [data-kind=binding] .nk-pane-row-name")).to_have_text(["example-administrators", "payments-developers", "payments-leads"])
  expect(page.locator('#teams-rows [data-id="payments-developers"] .nk-pane-row-meta')).to_have_text("gives developer to team payments at payments")
  expect(page.locator("#teams-name")).to_have_text("payments-developers")
  expect(page.locator("#teams-item-line")).to_have_text("gives developer to team payments at payments")
  expect(page.locator("#teams-facts dt").first).to_have_text("Role")
  expect(page.locator("#teams-facts dd").first).to_have_text("developer")


def test_the_list_s_last_row_ends_above_the_fab_at_the_end_of_a_long_list_on_a_phone(still_page):
  """#3412: at the end of the Invitations list of an opened team the last row (or note) is not under the FAB, measured by
  rectangles, not by a CSS value."""
  opened, expect = still_page
  stand = Stand()
  stand.invitations.extend({"metadata": {"name": f"inv-more{at:02d}"}, "spec": {"team": PAYMENTS, "expiresAt": "2026-12-19T12:00:00Z"}} for at in range(12))
  page = opened_on(opened, stand, PHONE, route=f"#/teams/open/{PAYMENTS}/invitations")
  expect(page.locator("#shell-fab")).to_be_visible()
  expect(page.locator('#teams-rows [data-kind="invitation"]')).to_have_count(14)
  page.evaluate("document.querySelector('#teams-rows').scrollTop = 1e6")
  page.wait_for_function("""() => {
    const rows = document.querySelector('#teams-rows'), last = rows.lastElementChild.getBoundingClientRect();
    const fab = document.querySelector('#shell-fab').getBoundingClientRect();
    return rows.scrollTop + rows.clientHeight >= rows.scrollHeight - 1 && last.bottom <= fab.top;
  }""")


def test_the_administrators_team_s_admin_access_is_a_link_on_one_line_that_leads_to_the_organization_s_admin_access(still_page):
  """#3414: "Admin access" in the admin team's line is a link (an anchor with the link's colour and underline, reachable by
  the keyboard), on one line on a phone; followed, it shows the Organization's Admin access tab with its rows, and going
  back returns to the team."""
  opened, expect = still_page
  stand = Stand()
  stand.reads[org.HOLDERS] = (200, org.HELD)
  page = opened_on(opened, stand, PHONE, route=f"#/teams/teams/{ADMINS}")
  link = page.locator(".teams-admin-line a")
  expect(link).to_have_text("Admin access")
  expect(link).to_have_attribute("href", f"#/organizations/open/{ORG}/admin-access")
  expect(link).to_have_css("text-decoration-line", "underline")
  page.wait_for_function("""() => {
    const a = document.querySelector('.teams-admin-line a'), box = a.getBoundingClientRect();
    return box.height > 0 && box.height < 1.5 * parseFloat(getComputedStyle(a).lineHeight);
  }""")
  link.focus()
  page.keyboard.press("Enter")
  expect(page).to_have_url(f"{stand.url}/#/organizations/open/{ORG}/admin-access")
  expect(page.locator('#reef-tabs [data-own="admins"]')).to_have_attribute("aria-selected", "true")
  rows = page.locator("#org-rows [data-kind=admin]")
  expect(rows).to_have_count(3)
  expect(rows.first).to_be_visible()
  page.go_back()
  expect(page).to_have_url(f"{stand.url}/#/teams/teams/{ADMINS}")
  expect(page.locator("#teams-name")).to_have_text("administrators")


NAME_LINES = """(() => {
  const name = document.querySelector('#teams-name'), range = document.createRange();
  range.selectNodeContents(name);
  const rects = [...range.getClientRects()];
  const top = name.closest('.nk-item-top'), pane = top.getBoundingClientRect();
  const tile = top.querySelector('.nk-item-tile').getBoundingClientRect(), titles = top.querySelector('.nk-item-titles').getBoundingClientRect();
  const text = name.firstChild, words = [];
  let at = 0;
  for (const word of text.textContent.split('-')) {
    range.setStart(text, at);
    range.setEnd(text, at + word.length);
    words.push(new Set([...range.getClientRects()].map(box => Math.round(box.top))).size);
    at += word.length + 1;
  }
  return {lines: new Set(rects.map(box => Math.round(box.top))).size, right: Math.max(...rects.map(box => box.right)), paneRight: pane.right,
    beside: titles.top < tile.bottom, brokenWords: words.filter(each => each > 1).length,
    wide: document.documentElement.scrollWidth - document.documentElement.clientWidth};
})()"""


def measured(page, done):
  """The name's measures once `done` holds of them, or the last ones read after 3 s (so a failure shows the values)."""
  seen = None
  for _ in range(30):
    seen = page.evaluate(f"() => {NAME_LINES}")
    if done(seen):
      break
    page.wait_for_timeout(100)
  return seen


def a_team_named(opened, name_of):
  stand = Stand()
  stand.teams.append({"metadata": {"name": "team-ffffffffff"}, "spec": {"name": name_of, "owner": {"kind": "Organization", "id": ORG}}})
  page = opened_on(opened, stand, PHONE, route="#/teams/teams/team-ffffffffff")
  return page


def test_a_chosen_team_s_name_is_never_broken_in_a_word_it_can_fit_the_actions_take_their_own_line_instead(still_page):
  """#3683: on a phone the header of the team "administrators" draws its name on one line, with the page not scrolling
  sideways (the actions go under it before the word breaks); a name of one word wider than the pane less the tile still
  wraps inside it, the last resort, and its title stays beside the tile; a hyphenated name breaks only at its hyphens."""
  opened, expect = still_page
  page = opened_on(opened, Stand(), PHONE, route=f"#/teams/teams/{ADMINS}")
  expect(page.locator("#teams-name")).to_have_text("administrators")
  seen = measured(page, lambda each: each["lines"] == 1)
  assert seen["lines"] == 1 and seen["wide"] <= 0 and seen["beside"], seen
  baseline.assert_no_overflow(page)
  still(page)
  baseline.matches(page, name("title-one-line", PHONE))
  # One word wider than the pane less the tile (32 letters, 70 letters): it wraps inside the pane, beside the tile.
  for long in ("platformengineeringobservability", "internationalizationlocalizationandaccessibilityplatformengineeringteam"):
    page = a_team_named(opened, long)
    expect(page.locator("#teams-name")).to_have_text(long)
    seen = measured(page, lambda each: each["lines"] > 1 and each["beside"])
    assert seen["lines"] > 1 and seen["beside"] and seen["right"] <= seen["paneRight"] + 1 and seen["wide"] <= 0, seen
    baseline.assert_no_overflow(page)
  # A hyphenated name wider than its line breaks at its hyphens, never inside one of its words.
  hyphenated = "platform-engineering-observability-team"
  page = a_team_named(opened, hyphenated)
  expect(page.locator("#teams-name")).to_have_text(hyphenated)
  seen = measured(page, lambda each: each["lines"] > 1)
  assert seen["lines"] > 1 and seen["brokenWords"] == 0 and seen["beside"] and seen["wide"] <= 0, seen
  baseline.assert_no_overflow(page)


def test_an_invitation_s_details_name_who_made_it_when_and_its_state(still_page):
  """#3383: the chosen invitation's facts carry what the API reads of it: the e-mail, the id, the team, who created it,
  when, its state and when it expires."""
  opened, expect = still_page
  page = opened_on(opened, Stand(), DESK, route="#/teams/invitations/inv-1ab2cd")
  facts = page.locator("#teams-one dl")
  expect(facts).to_contain_text("Created by")
  expect(facts).to_contain_text("dora-lima")
  expect(facts).to_contain_text("Created")
  expect(facts).to_contain_text("2026-12-12")
  expect(facts).not_to_contain_text("State")  # #3521: the state is the chip beside the name, not repeated as a fact
  # A pending invitation has no chip (the approved mockup, owner 2026-12-20, #3515): when it expires says it.
  expect(page.locator("#teams-one .teams-tags .nk-state-chip")).to_have_count(0)
  expect(page.locator("#teams-item-line")).to_contain_text("expires 2026-12-19")
  expect(facts).to_contain_text("eli@example.com")


def until(page, check, tries=50):
  """Polls a check in the page (wait_for_function evaluates a string, which the portal's CSP refuses)."""
  for _ in range(tries):
    if page.evaluate(check):
      return
    page.wait_for_timeout(100)
  pytest.fail(f"never true: {check}")


def test_copy_link_copies_the_link_held_else_a_new_one_after_a_confirm_that_says_the_old_one_stops(still_page):
  """#3383: with no link in this screen's memory the button reads "Copy a new link", asks first (showing the command),
  makes a new link by Resend and copies it; once held it reads "Copy link" and copies it, sending nothing."""
  opened, expect = still_page
  stand = Stand()
  path = "/v1/authentication/invitations/inv-1ab2cd"
  page = opened_on(opened, stand, DESK, route="#/teams/invitations/inv-1ab2cd")
  button = page.locator('#teams-one [data-role="copylink"]')
  expect(button).to_have_text("Copy a new link")
  expect(page.locator("#teams-one .teams-notice").first).to_contain_text("previous link stops working")
  expect(page.locator("#teams-one .teams-notice").first).to_have_attribute("data-tone", "warning")
  button.click()
  page.locator(".nk-dialog").locator('[data-act="cli"]').click()
  expect(page.locator(".nk-cli .nk-term")).to_contain_text("nereus invitation apply inv-1ab2cd")
  page.keyboard.press("Escape")
  expect(page.locator(".nk-cli")).to_have_count(0)
  expect(page.locator(".nk-dialog")).to_contain_text("The previous link stops working at once")
  # #3527: it replaces a link, it deletes nothing: no red button.
  expect(page.locator('.nk-dialog [data-act="ok"]')).not_to_have_attribute("data-tone", "error")
  # ... and no red icon: its fill is the primary colour, not the error one.
  until(page, """(() => {
    const dialog = document.querySelector(".nk-dialog");
    const colour = (token) => {
      const probe = dialog.ownerDocument.createElement("span");
      probe.style.color = `var(${token})`;
      dialog.append(probe);
      const got = getComputedStyle(probe).color;
      probe.remove();
      return got;
    };
    const fill = getComputedStyle(dialog.querySelector(".nk-dialog-icon svg")).fill;
    return fill === colour("--nk-primary") && fill !== colour("--nk-error");
  })()""")
  page.locator('.nk-dialog [data-act="cancel"]').click()
  assert stand.sent("PUT", path) == []
  button.click()
  page.locator('.nk-dialog [data-act="ok"]').click()
  link = f"https://portal.example.com/invitations/accept#{org.TOKENS[0]}"
  expect(page.locator(".teams-link-text")).to_have_text(link)
  expect(button).to_have_text("Copy link")
  assert stand.sent("PUT", path) == [{"spec": {}}]
  until(page, "window.__copied.length === 1")
  until(page, f"JSON.stringify(window.__copied) === JSON.stringify([{link!r}])")
  button.click()
  expect(page.locator('#teams-one [data-role="copy"]')).to_have_text("Copied")
  until(page, "window.__copied.length === 2")
  until(page, f"JSON.stringify(window.__copied) === JSON.stringify([{link!r}, {link!r}])")
  assert stand.sent("PUT", path) == [{"spec": {}}]
  assert org.TOKENS[0] not in page.url
  until(page, f"!JSON.stringify([localStorage, sessionStorage]).includes({org.TOKENS[0]!r})")
  # Copy in the card after the reveal is done never throws the focus to the card again.
  page.locator('#teams-one [data-role="copy"]').focus()
  page.locator('#teams-one [data-role="copy"]').click()
  expect(page.locator("#teams-one .teams-links")).not_to_be_focused()


def sent_until(page, stand, method, path, count, tries=50):
  """Polls the stand's own count of a write (the route handler appends each call), never a value read once. It waits
  through the page, so Playwright keeps serving the page's requests meanwhile."""
  for _ in range(tries):
    if len(stand.sent(method, path)) == count:
      return
    page.wait_for_timeout(100)
  pytest.fail(f"{method} {path} sent {len(stand.sent(method, path))} times, wanted {count}")


def leaving_dialog(page):
  """A dialog still on its way out, held: the confirmation has no leave time today, so the screen's wait for the dialog
  to go (up to a second) is held open by a stand-in, as a leave animation would. Returns its remover."""
  page.evaluate("""() => {
    const box = document.createElement("div");
    box.className = "nk-dialog";
    box.dataset.standIn = "leaving";
    box.hidden = true;
    document.body.append(box);
  }""")
  return lambda: page.evaluate("() => document.querySelectorAll('[data-stand-in=leaving]').forEach((each) => each.remove())")


def copy_link_in_more(page):
  """On a phone Resend keeps the invitation's bar and its link button is in More (#3800): opened there, as a person does."""
  page.locator("#teams-one .nk-item-more").click()
  page.locator('.nk-menu .nk-menu-item[data-id="copylink"]').click()


def test_copy_a_new_link_on_a_phone_shows_the_new_link_s_card_to_share_and_a_second_tap_sends_nothing(still_page):
  """#3537: on a phone the share after the confirmation and the wait has no gesture left (the browser refuses it), so the
  new link's card is shown, in view and focused, with its own Share; the button is busy from the confirmation's OK, a
  second tap while the dialog leaves opens no second confirmation and sends nothing, and no "Could not copy" comes. The
  card's Share, a fresh gesture, shares it."""
  opened, expect = still_page
  stand = Stand()
  path = "/v1/authentication/invitations/inv-1ab2cd"
  release = stand.hold("PUT", path)
  page = opened_on(opened, stand, PHONE, route="#/teams/invitations/inv-1ab2cd")
  page.evaluate(org.STAND_INS, True)
  button = page.locator('#teams-one [data-role="copylink"]')
  copy_link_in_more(page)
  expect(page.locator(".nk-dialog")).to_contain_text("The previous link stops working at once; the new one is shown to share.")
  gone = leaving_dialog(page)
  page.locator('dialog.nk-dialog [data-act="ok"]').click()
  # The second tap while a dialog is still on its way out (a pointer would hit its modal box).
  button.dispatch_event("click")
  gone()
  expect(page.locator(".nk-dialog")).to_have_count(0)
  expect(button).to_have_attribute("aria-busy", "true")
  # What runs is out of sight, so More shows it (NDS AF1).
  expect(page.locator("#teams-one .nk-item-more")).to_have_attribute("aria-busy", "true")
  sent_until(page, stand, "PUT", path, 1)
  release.set()
  card = page.locator('#teams-one [data-role="link-card"]')
  expect(card).to_be_in_viewport()
  expect(card).to_be_focused()
  expect(button).not_to_have_attribute("aria-busy", "true")
  card.locator('[data-role="share"]').click()
  shared = f"https://portal.example.com/invitations/accept#{org.TOKENS[0]}"
  until(page, f"JSON.stringify(window.__shared.map((each) => each.url)) === JSON.stringify([{shared!r}])")
  sent_until(page, stand, "PUT", path, 1)
  # After the card's Share and the last count: still one share (none automatic) and no refused copy, late or not.
  until(page, "window.__shared.length === 1")
  expect(page.locator(".nk-snack")).not_to_contain_text("not copied")
  expect(page.locator(".nk-dialog")).to_have_count(0)


def test_copy_a_new_link_from_a_phone_s_row_shows_the_card_and_a_second_tap_sends_nothing(still_page):
  """#3537: from the list's row (swipe, then Share a new link) a second tap while the confirmation leaves opens no
  second one and sends nothing; the invitation opens with the new link's card in view and focused, nothing shared yet."""
  opened, expect = still_page
  stand = Stand()
  path = "/v1/authentication/invitations/inv-1ab2cd"
  release = stand.hold("PUT", path)
  # Opened on the invitation, never on the Teams tab: that tab asks can-i for each team's Edit, and every late answer draws
  # the rows again, whichever tab shows by then, under the finger below.
  page = opened_on(opened, stand, PHONE, route="#/teams/invitations/inv-1ab2cd")
  page.evaluate(org.STAND_INS, True)
  # The rows drawn again with the Web Share API in place: their action reads Share, and no other draw is on its way.
  page.evaluate("location.hash = '#/teams/invitations'")
  row = '#teams-rows .nk-swipe[data-key="inv-1ab2cd"]'
  expect(page.locator(f"{row} .nk-swipe-acts button", has_text="Share a new link")).to_be_attached()
  expect(page.locator(row)).to_be_visible()
  box = page.locator(row).bounding_box()
  y = box["y"] + box["height"] / 2
  x = box["x"] + box["width"] - 40
  page.mouse.move(x, y)
  page.mouse.down()
  for step in range(1, 9):
    page.mouse.move(x - 160 * step / 8, y + 2)
  page.mouse.up()
  act = page.locator(f"{row} .nk-swipe-acts button", has_text="Share a new link")
  act.click()
  expect(page.locator(".nk-dialog")).to_contain_text("the new one is shown to share")
  gone = leaving_dialog(page)
  page.locator('dialog.nk-dialog [data-act="ok"]').click()
  act.dispatch_event("click")
  gone()
  expect(page.locator(".nk-dialog")).to_have_count(0)
  sent_until(page, stand, "PUT", path, 1)
  release.set()
  expect(page.locator("#teams-split")).to_have_attribute("data-pane", "item")
  card = page.locator('#teams-one [data-role="link-card"]')
  expect(card).to_be_in_viewport()
  expect(card).to_be_focused()
  card.locator('[data-role="share"]').click()
  shared = f"https://portal.example.com/invitations/accept#{org.TOKENS[0]}"
  until(page, f"JSON.stringify(window.__shared.map((each) => each.url)) === JSON.stringify([{shared!r}])")
  sent_until(page, stand, "PUT", path, 1)
  # After the card's Share and the last count: still one share (none automatic) and no refused copy, late or not.
  until(page, "window.__shared.length === 1")
  expect(page.locator(".nk-snack")).not_to_contain_text("not copied")
  expect(page.locator(".nk-dialog")).to_have_count(0)


def test_a_refused_copy_says_so_and_points_to_the_card(still_page):
  """#3383: the browser refuses the clipboard after the awaits: the screen says to tap the card's button and focuses it."""
  opened, expect = still_page
  stand = Stand()
  page = opened_on(opened, stand, DESK, route="#/teams/invitations/inv-1ab2cd")
  page.evaluate("Object.defineProperty(navigator, 'clipboard', { configurable: true, value: { writeText: async () => { throw new Error('refused'); } } })")
  page.locator('#teams-one [data-role="copylink"]').click()
  page.locator('.nk-dialog [data-act="ok"]').click()
  said = page.locator(".nk-snack[data-refused]")
  expect(said.locator("p")).to_have_text(["The link was not copied", "The browser refused it."])
  card = page.locator("#teams-one .teams-links")
  expect(card).to_be_visible()
  expect(card).to_be_focused()
  # Try again is a fresh gesture, which the browser takes (#3516, NDS M2).
  page.evaluate("window.__copied = []; Object.defineProperty(navigator, 'clipboard', { configurable: true, value: { writeText: async (text) => { window.__copied.push(text); } } })")
  expect(said.locator(".nk-snack-action")).to_have_text("Try again")
  said.locator(".nk-snack-action").click()
  until(page, "window.__copied.length === 1")
  expect(page.locator(".nk-snack")).to_have_count(0)


def test_the_new_link_is_in_view_on_a_phone_after_invite_and_after_resend(still_page):
  """#3383: on a narrow frame the link card is on screen, without scrolling, after Invite and after Resend, and has the focus."""
  opened, expect = still_page
  stand = Stand()
  page = opened_on(opened, stand, PHONE, route=f"#/teams/open/{PAYMENTS}")
  page.locator("#shell-fab").click()
  dialog = page.locator(".teams-add")
  dialog.locator('input[name="user"]').fill("dana@example.com")
  dialog.locator('[data-act="ok"]').click()
  dialog.locator('[data-act="ok"]').click()
  card = page.locator("#teams-one .teams-links")
  expect(card).to_be_visible()
  expect(card).to_be_in_viewport(ratio=1)
  expect(card).to_be_focused()
  # #3526: "shown once" stands out as a caution, above the link.
  caution = card.locator('.nk-notice[data-tone="warning"]')
  expect(caution).to_have_text("The link is shown once: share or copy it now.")
  expect(caution).to_have_attribute("role", "note")
  expect(card.locator('.nk-notice[data-tone="warning"] + .teams-link-row')).to_have_count(1)
  baseline.assert_no_overflow(page)
  still(page)
  baseline.matches(page, name("invite-link", PHONE))
  page.goto(f"{stand.url}/#/teams/invitations/inv-7qk2m4")
  page.locator('#teams-one [data-role="resend"]').click()
  expect(page.locator("#teams-one .teams-links")).to_be_in_viewport(ratio=1)
  expect(page.locator("#teams-one .teams-links")).to_be_focused()


def test_a_link_card_that_starts_off_screen_is_scrolled_into_view_after_resend(still_page):
  """#3383: on a short window the card, drawn below the facts, is below the fold; Resend scrolls it into view."""
  opened, expect = still_page
  stand = Stand()
  page = opened_on(opened, stand, PHONE, route="#/teams/invitations/inv-7qk2m4")
  page.set_viewport_size({"width": 390, "height": 540})
  page.locator('#teams-one [data-role="resend"]').scroll_into_view_if_needed()
  page.locator('#teams-one [data-role="resend"]').click()
  card = page.locator("#teams-one .teams-links")
  expect(card).to_be_visible()
  expect(card).to_be_in_viewport(ratio=1)
  expect(card).to_be_focused()


def test_a_fact_whose_value_is_a_link_sits_on_the_line_of_the_other_values(still_page):
  """#3523: the Lead value is a button (a link to the person); its text keeps the top of the neighbouring Members value."""
  opened, expect = still_page
  page = opened_on(opened, Stand(), PHONE)
  page.locator(f'#teams-rows [data-id="{PAYMENTS}"]').click()
  page.locator("#teams-one .nk-facts-toggle").click()
  expect(page.locator("#teams-facts dd button.teams-link")).to_have_text("dora-lima")
  until(page, """(() => {
    const text = (name) => {
      const dd = [...document.querySelectorAll("#teams-facts > div")].find((each) => each.querySelector("dt").textContent === name).querySelector("dd");
      const range = document.createRange();
      range.selectNodeContents(dd.firstElementChild || dd);
      return range.getBoundingClientRect().top;
    };
    return Math.abs(text("Lead") - text("Members")) <= 1;
  })()""")


def test_an_invitation_s_link_button_says_share_where_it_opens_the_share_sheet_and_copy_elsewhere(still_page):
  """#3525: on a phone with the Web Share API Copy link shares (#3383), and says so (button, notes, confirmation, swipe
  action, also once the link is held); on a desk, even with the Web Share API, it copies."""
  opened, expect = still_page
  phone = opened_on(opened, Stand(), PHONE, route="#/teams/invitations")
  phone.evaluate(org.STAND_INS, True)
  phone.evaluate("location.hash = '#/teams/invitations/inv-1ab2cd'")
  button = phone.locator('#teams-one [data-role="copylink"]')
  expect(button).to_have_text("Share a new link")
  expect(phone.locator("#teams-one .teams-notice").first).to_contain_text("Share a new link makes one")
  copy_link_in_more(phone)
  expect(phone.locator(".nk-dialog")).to_contain_text("the new one is shown to share")
  phone.locator('.nk-dialog [data-act="ok"]').click()
  expect(button).to_have_text("Share link")
  phone.evaluate("location.hash = '#/teams/invitations'")
  swipe = phone.locator('#teams-rows .nk-swipe[data-key="inv-1ab2cd"] .nk-swipe-acts button', has_text="Share link")
  expect(swipe).to_have_count(1)
  expect(swipe.locator("svg path")).to_have_attribute("d", re.compile(r"^M18 16\.08"))
  desk = opened_on(opened, Stand(), DESK, route="#/teams/invitations")
  desk.evaluate(org.STAND_INS, True)
  desk.evaluate("location.hash = '#/teams/invitations/inv-1ab2cd'")
  expect(desk.locator('#teams-one [data-role="copylink"]')).to_have_text("Copy a new link")


def test_the_add_sheet_packs_its_rows_at_the_top_and_keeps_every_field_inside_the_phone(still_page):
  """#3529: the sheet's form is as tall as the sheet; its rows stay together under the field (matches, the chosen User,
  the CLI button) and no field passes the sheet's padding."""
  opened, expect = still_page
  page = opened_on(opened, Stand(), PHONE, route=f"#/teams/open/{PAYMENTS}")
  page.locator("#shell-fab").click()
  dialog = page.locator(".teams-add")
  dialog.locator('input[name="user"]').fill("an")
  expect(dialog.locator('[data-user="ana"]')).to_be_visible()
  until(page, """(() => {
    const form = document.querySelector(".teams-add .teams-form");
    const found = form.querySelector(".teams-found");
    const search = form.querySelector('input[name="user"]').closest(".nk-field");
    return found.getBoundingClientRect().top - search.getBoundingClientRect().bottom <= 24;
  })()""")
  until(page, """(() => {
    const body = document.querySelector(".teams-add .teams-form").closest(".nk-sheet-body");
    const box = body.getBoundingClientRect();
    const edge = box.right - parseFloat(getComputedStyle(body).paddingRight);
    return [...body.querySelectorAll(".teams-form input")].every((each) => each.getBoundingClientRect().right <= edge + 0.5);
  })()""")
  dialog.locator('[data-user="ana"]').click()
  expect(dialog.locator(".teams-picked")).to_be_visible()
  until(page, """(() => {
    const kids = [...document.querySelector(".teams-add .teams-form").children].filter((each) => each.getBoundingClientRect().height > 0);
    return kids.slice(1).every((each, at) => each.getBoundingClientRect().top - kids[at].getBoundingClientRect().bottom <= 32);
  })()""")


@pytest.mark.parametrize("size", [PHONE, DESK])
def test_a_member_s_teams_card_starts_each_team_s_name_and_its_line_at_the_same_left_edge_and_cuts_neither(still_page, size):
  """#3698: the team's name is a link button; it keeps the left edge of the line under it and shows its whole text."""
  opened, expect = still_page
  page = opened_on(opened, Stand(), size, route="#/teams/members/bruno")
  page.locator("#teams-main .nk-row-title .teams-link").first.wait_for()
  measured = page.evaluate("""(() => [...document.querySelectorAll("#teams-main .nk-row")].filter((row) => row.querySelector(".nk-row-title .teams-link")).map((row) => {
    const text = (node) => { const range = document.createRange(); range.selectNodeContents(node); return range.getBoundingClientRect(); };
    const link = row.querySelector(".nk-row-title .teams-link");
    const line = row.querySelector(".nk-row-line");
    const box = row.querySelector(".nk-row-text").getBoundingClientRect();
    return { name: link.textContent, nameLeft: text(link).left, lineLeft: text(line).left, nameRight: text(link).right, boxLeft: box.left, boxRight: box.right, scroll: link.scrollWidth - link.clientWidth };
  }))()""")
  assert measured, measured
  for each in measured:
    assert abs(each["nameLeft"] - each["lineLeft"]) <= 1, each
    assert each["nameLeft"] >= each["boxLeft"] - 1 and each["nameRight"] <= each["boxRight"] + 1, each
    assert each["scroll"] <= 0, each


@pytest.mark.parametrize("size", [PHONE, (412, 640), DESK])
def test_a_row_of_the_access_tab_removes_the_access_for_who_may(still_page, size):
  """#3418: a Binding's row takes the swipe of the other rows, with Remove access for who may delete Bindings at its node; the
  dialog says who loses what and where, and one that can-i refuses shows no action."""
  opened, expect = still_page
  stand = Stand()
  stand.can[("delete", "bindings", PAY)] = (200, {"allowed": True})
  wrote = stand.wrote

  def answer(method, path, body):
    target, _, query = path.partition("?")
    if method == "DELETE" and target.startswith("/v1/authorization/bindings/"):
      if query:
        return 200, {"result": "dryRun", "existed": True}
      kept = [each for each in stand.reads["/v1/authorization/bindings"][1]["items"] if each["metadata"]["name"] != target.rsplit("/", 1)[1]]
      stand.reads["/v1/authorization/bindings"] = (200, {"items": kept})
      return 200, {"result": "deleted", "existed": True}
    return wrote(method, path, body)
  stand.wrote = answer
  page = opened_on(opened, stand, size, route="#/teams/access")
  act = page.locator('#teams-rows .nk-swipe[data-key="payments-leads"] .nk-swipe-act[data-id="delete"]')
  expect(act).to_have_count(1)
  expect(page.locator('#teams-rows .nk-swipe[data-key="example-administrators"] .nk-swipe-act')).to_have_count(0)
  row = page.locator('#teams-rows [data-kind="binding"][data-id="payments-leads"]')
  if size == DESK:
    row.hover(position={"x": 30, "y": 20})
    act.click()
  else:
    row.focus()
    page.keyboard.press("Shift+F10")
    page.locator('.nk-menu [role="menuitem"]', has_text="Remove access").click()
  dialog = page.locator(".project-delete[data-state=ready]")
  expect(dialog.locator(".nk-dialog-title")).to_have_text("Remove team-lead from tech-lead of payments?")
  expect(dialog.locator(".nk-dialog-text")).to_have_text("Whoever holds the position loses this role in Project payments and everything under it.")
  for button in dialog.locator("button").all():
    expect(button).to_be_in_viewport(ratio=1)
  page.wait_for_function("() => document.scrollingElement.scrollWidth <= innerWidth")
  dialog.locator('[data-act="ok"]').click()
  # The outcome told it (#4535; test_roles_outcome_browser.py has the rest).
  expect(page.locator(".nk-outcome-said[role=status]")).to_have_text("team-lead removed from tech-lead of payments")
  expect(page.locator(".nk-snack")).to_have_count(0)
  attributes_are(expect, page.locator("#teams-rows [data-kind=binding]"), "data-id", ["example-administrators", "payments-developers"])
