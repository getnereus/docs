"""Inviting into a team that gives no access yet (#3385) in the real portal, on the stand-in APIs of the Teams screen
(test_teams_browser.py) and of the accept screen (test_accept_browser.py): the Invite sheet warns, with the command that
gives the team a role, as soon as it is opened, and never refuses; the link's card says it again; the accept screen's
last state tells the new member whom to ask, and the Teams screen "Open the team" lands on says it in the place of "No
team". A team that gives access changes nothing. Screenshot baselines (#2706) at 390 x 844 and 1440 x 900, light and
dark. Skips when there is no browser."""
import json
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


teams = load("teams_browser", HERE / "test_teams_browser.py")
accept = load("accept_browser", HERE / "test_accept_browser.py")
baseline = teams.baseline
still_page = baseline.still_page
NOW, PHONE, DESK, PAYMENTS = teams.NOW, teams.PHONE, teams.DESK, teams.PAYMENTS
INVITATIONS = "/v1/authentication/invitations"
DRY = ("POST", f"{INVITATIONS}?dryRun=true")
COMMAND = "nereus authorization binding create payments-developer --team payments --role developer --project example/payments"
NONE = {"access": False, "warnings": [f"joining team payments gives no access yet: it shows no Project and no team until a binding gives the team a role\n  {COMMAND}"]}
WARNED = "gives no access yet: it shows no Project and no team until a binding gives the team a role."
ASK = "It gives you no access yet: ask Rita Root, who invited you, for a role."
WINDOWS = [(size, scheme) for size in (PHONE, DESK) for scheme in ("light", "dark")]


class Stand(teams.Stand):
  """The Teams' stand, its create answering what the dry run answers: access, or none."""

  def __init__(self, answer, **kwargs):
    super().__init__(**kwargs)
    self.access = answer
    self.answers[DRY] = (200, {"result": "dryRun", **answer})

  def wrote(self, method, path, body):
    code, answer = super().wrote(method, path, body)
    return code, {**answer, **self.access} if (method, path) == ("POST", INVITATIONS) else answer


def inviting(opened, expect, stand, size=DESK, scheme="light"):
  """The Add sheet of the team payments, on its Invite form."""
  page = teams.opened_on(opened, stand, size, route=f"#/teams/open/{PAYMENTS}", scheme=scheme)
  page.locator("#shell-fab").click()
  dialog = page.locator(".teams-add")
  dialog.locator('input[name="user"]').fill("dana@example.com")
  dialog.locator('[data-act="ok"]').click()
  expect(dialog.locator('input[name="email"]')).to_have_value("dana@example.com")
  return page, dialog


@pytest.mark.parametrize("size, scheme", WINDOWS)
def test_the_invite_sheet_warns_before_the_invitation_is_made_and_the_link_s_card_says_it_again(still_page, size, scheme):
  opened, expect = still_page
  stand = Stand(NONE)
  page, dialog = inviting(opened, expect, stand, size, scheme)
  notice = dialog.locator('[data-role="no-access"]')
  expect(notice).to_contain_text(WARNED)
  expect(notice.locator("code")).to_have_text(COMMAND)
  assert stand.sent(*DRY) == [{"spec": {"team": PAYMENTS}}] and stand.sent("POST", INVITATIONS) == []
  baseline.assert_no_overflow(page)
  teams.still(page)
  baseline.matches(page, teams.name("invite-no-access", size, scheme))
  # A warning, never a refusal.
  dialog.locator('[data-act="ok"]').click()
  expect(page.locator('[data-role="link-card"] [data-role="no-access"]')).to_contain_text(WARNED)
  assert len(stand.sent("POST", INVITATIONS)) == 1


def test_a_team_that_gives_access_shows_no_warning(still_page):
  opened, expect = still_page
  stand = Stand({"access": True})
  page, dialog = inviting(opened, expect, stand)
  dialog.locator('[data-act="ok"]').click()
  expect(page.locator('[data-role="link-card"]')).to_be_visible()
  assert len(stand.sent(*DRY)) == 1
  expect(page.locator('[data-role="no-access"]')).to_have_count(0)


def test_a_position_that_gives_access_takes_the_warning_away(still_page):
  opened, expect = still_page
  stand = Stand(NONE)
  page, dialog = inviting(opened, expect, stand)
  expect(dialog.locator('[data-role="no-access"]')).to_be_visible()
  stand.answers[DRY] = (200, {"result": "dryRun", "access": True})
  dialog.locator('input[name="position"]').fill("tech-lead")
  expect(dialog.locator('[data-role="no-access"]')).to_have_count(0)
  with page.expect_response(lambda answer: answer.url.endswith("?dryRun=true")):
    dialog.locator('input[name="email"]').focus()
  expect(dialog.locator('[data-role="no-access"]')).to_have_count(0)
  assert stand.sent(*DRY)[-1] == {"spec": {"team": PAYMENTS, "position": "tech-lead"}}


@pytest.mark.parametrize("size, scheme", WINDOWS)
def test_the_accept_screen_says_the_team_gives_no_access_and_whom_to_ask(still_page, size, scheme):
  opened, expect = still_page
  stand = accept.Stand(accepted=(200, {**accept.ACCEPTED, "access": False}))
  page = opened(stand, size, scheme, NOW, "invitations/accept")
  page.evaluate(f"sessionStorage.setItem('nereus.invitation', JSON.stringify({{token: '{accept.TOKEN}', at: Date.now()}}))")
  page.goto(stand.url + "/callback?code=x&state=y")
  page.locator("#accept-go").click()
  expect(page.locator("#accept-title")).to_have_text("You are in team payments")
  expect(page.locator("#accept-say")).to_have_text(ASK)
  assert accept.visible(page) == ["accept-say", "accept-card", "accept-open"]
  kept = json.dumps({"user": "dora", "id": "tea-x", "name": "payments", "org": "org-x", "by": "Rita Root"})
  teams.until(page, f"sessionStorage.getItem('nereus.invitation.joined') === JSON.stringify({kept})")
  baseline.assert_no_overflow(page)
  teams.still(page)
  baseline.matches(page, baseline.split_name("accept-no-access", size, scheme))


def landed(opened, stand, size=DESK, scheme="light", user=None, org=teams.ORG):
  """The Teams screen as "Open the team" opens it, the tab holding what the accept screen kept for user."""
  page = opened(stand, size, scheme, NOW, "#/teams")
  page.locator("#teams:not([hidden]) #teams-split:not([data-loading])").wait_for()
  kept = json.dumps({"user": user or stand.me["user"], "id": "team-joined000", "name": "delta", "org": org, "by": "Rita Root"})
  page.evaluate("kept => { sessionStorage.setItem('nereus.invitation.joined', kept); location.hash = '#/teams/open/team-joined000'; location.reload(); }", kept)
  return page


@pytest.mark.parametrize("size, scheme", WINDOWS)
def test_the_team_s_empty_screen_says_why_in_the_place_of_no_team(still_page, size, scheme):
  opened, expect = still_page
  stand = teams.Stand()
  stand.projects, stand.teams = [], []
  page = landed(opened, stand, size, scheme)
  expect(page.locator("#teams-rows .nk-pane-none")).to_have_text(f"You joined delta. {ASK}")
  expect(page).to_have_url(f"{stand.url}/#/teams")
  expect(page.locator(".nk-snack")).to_have_count(0)
  baseline.assert_no_overflow(page)
  teams.still(page)
  baseline.matches(page, teams.name("joined-no-access", size, scheme))


def test_nobody_else_in_the_tab_reads_it(still_page):
  opened, expect = still_page
  stand = teams.Stand()
  stand.projects, stand.teams = [], []
  page = landed(opened, stand, user="somebody-else")
  expect(page.locator(".nk-snack")).to_contain_text("No team team-joined000 here")
  expect(page.locator("#teams-rows .nk-pane-none")).to_contain_text("No team in")


FAILED = (503, {"error": {"code": "Unavailable", "message": "the cluster does not answer"}})
REFUSED = (403, {"error": {"code": "Forbidden", "message": "no binding gives you list on it"}})


@pytest.mark.parametrize("answer", [FAILED, REFUSED], ids=["failed", "refused"])
@pytest.mark.parametrize("path", ["/v1/teams/teams", "/v1/tenancy/projects"])
def test_a_read_that_did_not_answer_never_says_the_team_gives_nothing(still_page, path, answer):
  opened, expect = still_page
  stand = teams.Stand()
  stand.projects, stand.teams = [], []
  stand.reads[path] = answer
  page = landed(opened, stand)
  expect(page.locator("#teams-list-notice")).to_contain_text(answer[1]["error"]["message"])
  expect(page.locator("#teams-rows .nk-pane-none")).to_be_visible()
  expect(page.locator("#teams")).not_to_contain_text("You joined delta")
  expect(page.locator(".nk-snack")).to_have_count(0)


def test_another_empty_organization_does_not_say_it(still_page):
  opened, expect = still_page
  stand = teams.Stand()
  stand.projects, stand.teams = [], []
  page = landed(opened, stand, org="org-elsewhere")
  expect(page.locator("#teams-rows .nk-pane-none")).to_contain_text("No team in")


def test_once_something_is_readable_a_team_deleted_later_is_said_to_be_gone(still_page):
  opened, expect = still_page
  stand = teams.Stand()
  page = landed(opened, stand)
  expect(page.locator(".nk-snack")).to_contain_text("You joined delta")
  teams.until(page, "sessionStorage.getItem('nereus.invitation.joined') === null")
  page.evaluate("location.hash = '#/teams/open/team-joined000'")
  expect(page.locator(".nk-snack")).to_contain_text("No team team-joined000 here")


def test_a_member_with_other_teams_reads_it_in_the_snack_over_their_list(still_page):
  opened, expect = still_page
  stand = teams.Stand()
  page = landed(opened, stand)
  expect(page.locator(".nk-snack")).to_contain_text(f"You joined delta. {ASK}")
  expect(page.locator(f'#teams-rows [data-id="{PAYMENTS}"]')).to_be_visible()
