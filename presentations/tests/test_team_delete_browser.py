"""A team's Delete (#3697; the mockup docs/specs/0017-user-onboarding/project-picker-v2.html, action:teamDelete) in the real
portal on the Teams' stand-in API (test_teams_new_browser.py) with the API's delete of a team (api/teams_routes.py): on the
team's row and on the chosen team, only for who can-i lets delete the team; the dialog asks the API first and says the
invitations that stop, or what holds the team, and takes the name; the delete is sent once, and the list comes back without
the team; what the API refuses is said there. At 390 x 844, 412 x 640 (the owner's short phone) and 1440 x 900, in both
languages. NEREUS_SHOTS=<folder> keeps a picture of each dialog."""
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


new = load("teams_new_browser", HERE / "test_teams_new_browser.py")
teams = new.teams
org = teams.org
still_page = org.baseline.still_page
PHONE, SHORT, DESK = org.PHONE, (412, 640), org.DESK
SIZES = [PHONE, SHORT, DESK]
TEAM, CHECKOUT, ADMINS = org.ONCALL, org.CHECKOUT_TEAM, org.ADMINS
YES, NO = (200, {"allowed": True}), (200, {"allowed": False})
BOX = ".project-delete"


def path(team, dry=False):
  return f"/v1/teams/teams/{team}{'?dryRun=true' if dry else ''}"


class Stand(new.Stand):
  """The Teams' stand, where can-i delete teams/teams says yes at the nodes of may, and a team is deleted as
  nereus.teams_service.delete_team does it: refused while it has a member or a binding names it."""

  def __init__(self, may=(org.PAY, org.CHECKOUT, org.ORG), empty=(TEAM,), **kwargs):
    super().__init__(**kwargs)
    self.can.update({("delete", "teams", node): YES for node in may})
    for team in empty:
      self.members[team] = []

  def wrote(self, method, at, body):
    found = re.fullmatch(r"/v1/teams/teams/([^/?]+)(\?dryRun=true)?", at)
    if method != "DELETE" or not found:
      return super().wrote(method, at, body)
    team = found[1]
    if not any(each["metadata"]["name"] == team for each in self.teams):
      return 404, {"error": {"code": "NotFound", "message": f"team {team} does not exist: see 'nereus teams list'"}}
    bindings = [each["metadata"]["name"] for each in self.reads["/v1/authorization/bindings"][1]["items"] if each["spec"].get("team") == team]
    if team == ADMINS:
      return 409, {"error": {"code": "Refused", "message": "teams/teams/administrators: an Organization keeps its administrators, so the team stays. Nothing was changed.", "keeps": "administrators"}}
    holds = [{"plural": "members", "id": each["metadata"]["name"], "name": each["spec"]["user"]} for each in self.members[team]]
    holds += [{"plural": "bindings", "id": name, "name": name} for name in bindings]
    if holds:
      return 409, {"error": {"code": "Refused", "message": f"teams/teams/{team} has members: delete them first:\n  nereus teams member delete x\n  Nothing was changed.", "holds": holds}}
    stopped = [each["metadata"]["name"] for each in self.invitations if each["spec"]["team"] == team and not each.get("status")]
    more = {"invitations": stopped} if stopped else {}
    if found[2]:
      return 200, {"result": "dryRun", **more}
    self.teams = [each for each in self.teams if each["metadata"]["name"] != team]
    self.invitations = [each for each in self.invitations if each["metadata"]["name"] not in stopped]
    return 200, {"result": "deleted", **more}


def opened_on(opened, stand, size, item=None):
  page = teams.opened_on(opened, stand, size, f"#/teams/teams/{item}" if item else "#/teams")
  page.locator('#teams-one[data-can-delete="yes"]' if item else "#teams-rows .nk-swipe-act[data-id=delete]").first.wait_for(state="attached")
  return page


def shot(page, name, size):
  folder = os.environ.get("NEREUS_SHOTS")
  if folder:
    page.wait_for_timeout(300)
    page.screenshot(path=str(pathlib.Path(folder) / f"{name}-{size[0]}.png"))


def row_act(page, team, size):
  """Delete on a team's row: pointed at on a desktop, by its menu (Shift+F10, as the long press) on a phone."""
  row = page.locator(f'#teams-rows [data-kind="team"][data-id="{team}"]')
  act = page.locator(f'#teams-rows .nk-swipe[data-key="{team}"] .nk-swipe-act[data-id="delete"]')
  if size == DESK:
    row.hover(position={"x": 30, "y": 20})
    act.click()
  else:
    label = act.get_attribute("title")
    row.focus()
    page.keyboard.press("Shift+F10")
    page.locator('.nk-menu [role="menuitem"]', has_text=re.compile(f"^{label}$")).click()


def item_act(page):
  """Delete on the chosen team: in its bar, or in the bar's More when it left it."""
  button = page.locator('#teams-one .nk-item-bar [data-role="delete"]')
  button.wait_for(state="attached")
  if button.get_attribute("data-away") is None:
    button.click()
  else:
    page.locator("#teams-one .nk-item-more").click()
    page.locator('.nk-menu [role="menuitem"]', has_text=re.compile("^(Delete|Apagar)$")).click()


def fits(page, expect, size):
  """The dialog whole in the window, its buttons in view and, on a phone, a finger's size."""
  for button in page.locator(f"{BOX} .nk-dialog-actions button").all():
    expect(button).to_be_in_viewport(ratio=1)
  page.wait_for_function("() => document.scrollingElement.scrollWidth <= innerWidth", timeout=5000)
  if size != DESK:
    page.wait_for_function("""(box) => [...document.querySelectorAll(`${box} :is(button, input)`)].every((each) => {
      const at = each.getBoundingClientRect();
      return !at.width || at.height >= 43.5;
    })""", arg=BOX, timeout=5000)


def deletes(stand):
  return [at for method, at, _ in stand.requests if method == "DELETE"]


@pytest.mark.parametrize("where", ["row", "item"])
@pytest.mark.parametrize("size", SIZES)
def test_a_team_is_deleted_with_its_name_typed_and_the_list_comes_back_without_it(still_page, size, where):
  opened, expect = still_page
  stand = Stand()
  page = opened_on(opened, stand, size, TEAM if where == "item" else None)
  if where == "row":
    # Each owner is asked apart: the first row that offers Delete says nothing of this team's.
    page.locator(f'#teams-rows .nk-swipe[data-key="{TEAM}"] .nk-swipe-act[data-id="delete"]').wait_for(state="attached")
  assert {"verb": "delete", "reef": "teams", "kinds": "teams", "owner": {"kind": "project", "id": org.PAY}} in stand.sent("POST", "/v1/authorization/can-i")
  if where == "item":
    item_act(page)
  else:
    row_act(page, TEAM, size)
  box = page.locator(BOX)
  expect(box).to_have_attribute("data-state", "ready")
  expect(box.locator("h2")).to_have_text("Delete payments-oncall?")
  expect(box.locator(".project-delete-text")).to_have_text("1 pending invitation stops working. This cannot be undone.")
  fits(page, expect, size)
  shot(page, f"team-delete-{where}", size)
  ok = box.locator('[data-act="ok"]')
  expect(ok).to_be_disabled()
  box.locator("input").fill("payments")
  expect(ok).to_be_disabled()
  box.locator('[data-act="cli"]').click()
  expect(page.locator(".nk-term pre")).to_have_text(re.compile(f"nereus teams delete {TEAM}"))
  page.keyboard.press("Escape")
  assert deletes(stand) == [path(TEAM, dry=True)]
  box.locator("input").fill("payments-oncall")
  gate = stand.hold("DELETE", path(TEAM))
  ok.click()
  ok.click(force=True)
  expect(ok).to_have_attribute("aria-busy", "true")
  gate.set()
  expect(box.locator('.nk-outcome[data-kind="saved"]')).to_have_accessible_name("Team payments-oncall deleted")
  expect(box).to_have_count(0)
  expect(page.locator(".nk-snack")).to_have_count(0)
  expect(page.locator(f'#teams-rows [data-id="{TEAM}"]')).to_have_count(0)
  expect(page.locator("#teams-rows [data-kind=team]")).to_have_count(3)
  # The person goes on from the list: a row has the focus, and the team is no more in the address.
  page.wait_for_function("() => document.activeElement.closest('#teams-rows')", timeout=5000)
  expect(page).not_to_have_url(re.compile(TEAM))
  assert deletes(stand) == [path(TEAM, dry=True), path(TEAM)]


@pytest.mark.parametrize("size", [PHONE, DESK])
def test_who_may_not_delete_a_team_sees_no_delete(still_page, size):
  """can-i says yes at checkout alone; the row and the item of payments' team have no Delete. A failed can-i is a no."""
  opened, expect = still_page
  stand = Stand(may=[org.CHECKOUT])
  stand.can[("delete", "teams", org.ORG)] = (500, {"error": {"code": "Internal", "message": "can-i failed"}})
  page = opened_on(opened, stand, size)
  expect(page.locator(f'#teams-rows .nk-swipe[data-key="{CHECKOUT}"] [data-id="delete"]')).to_have_count(1)
  for team in (org.PAYMENTS, ADMINS):
    page.evaluate(f"() => {{ window.location.hash = '#/teams/teams/{team}'; }}")
    expect(page.locator(f'#teams-one [data-role="open"][data-team="{team}"]')).to_be_attached()
    expect(page.locator("#teams-one")).to_have_attribute("data-can-delete", "no")
    expect(page.locator('#teams-one [data-role="delete"]')).to_have_count(0)
    expect(page.locator(f'#teams-rows .nk-swipe[data-key="{team}"] [data-id="delete"]')).to_have_count(0)
  assert deletes(stand) == []


@pytest.mark.parametrize("size", SIZES)
def test_a_team_the_api_keeps_says_what_holds_it_and_opens_it_there(still_page, size):
  opened, expect = still_page
  stand = Stand()
  page = opened_on(opened, stand, size)
  row_act(page, org.PAYMENTS, size)
  box = page.locator(BOX)
  expect(box).to_have_attribute("data-state", "held")
  expect(box.locator("h2")).to_have_text("payments cannot be deleted yet")
  expect(box.locator(".project-delete-text")).to_have_text("It still has these: remove them first.")
  expect(box.locator("li")).to_have_text(["dora-limaMember", "brunoMember", "carlaMember", "payments-developersdeveloper in payments", "payments-leadsteam-lead in payments"])
  expect(box.locator("input")).to_have_count(0)
  fits(page, expect, size)
  shot(page, "team-held", size)
  box.locator('[data-act="cli"]').click()
  expect(page.locator(".nk-term pre")).to_contain_text("nereus authorization binding delete payments-leads")
  page.keyboard.press("Escape")
  box.locator('[data-act="open"]').click()
  expect(page.locator("#app-title")).to_have_text("payments")
  expect(page).to_have_url(re.compile(f"#/teams/open/{org.PAYMENTS}"))
  assert deletes(stand) == [path(org.PAYMENTS, dry=True)]


def test_a_member_added_meanwhile_refuses_the_delete_and_the_dialog_says_so(still_page):
  opened, expect = still_page
  stand = Stand()
  page = opened_on(opened, stand, PHONE)
  row_act(page, TEAM, PHONE)
  box = page.locator(BOX)
  box.locator("input").fill("payments-oncall")
  stand.members[TEAM] = [org.member(TEAM, "bruno")]
  box.locator('[data-act="ok"]').click()
  expect(box).to_have_attribute("data-state", "held")
  expect(box.locator("li")).to_have_text(["brunoMember"])
  box.locator(".cancel").click()
  expect(page.locator(f'#teams-rows [data-kind="team"][data-id="{TEAM}"]')).to_be_visible()


@pytest.mark.parametrize("size", [PHONE, DESK])
def test_a_right_lost_meanwhile_is_said_and_the_delete_goes_away(still_page, size):
  opened, expect = still_page
  stand = Stand()
  page = opened_on(opened, stand, size, TEAM)
  stand.answers[("DELETE", path(TEAM))] = (403, {"error": {"code": "Forbidden", "message": "teams/teams/x: dora-lima may not delete it"}})
  item_act(page)
  box = page.locator(BOX)
  box.locator("input").fill("payments-oncall")
  stand.can[("delete", "teams", org.PAY)] = NO
  box.locator('[data-act="ok"]').click()
  red = box.locator('.nk-outcome[data-kind="failed"]')
  expect(red).to_have_accessible_name("Team payments-oncall was not deleted")
  expect(red.locator("p")).to_have_text(["You may not delete payments-oncall.", "Ask an administrator."])
  red.locator('[data-act="form"]').click()
  box.locator(".cancel").click()
  expect(page.locator("#teams-one")).to_have_attribute("data-can-delete", "no")
  expect(page.locator('#teams-one [data-role="delete"]')).to_have_count(0)
  # The button that opened it is gone: the focus is still on the screen, never lost to the page.
  page.wait_for_function("() => document.activeElement.closest('#teams-split')", timeout=5000)
  assert any(each["metadata"]["name"] == TEAM for each in stand.teams)


def test_a_delete_whose_answer_is_lost_reads_the_list_again(still_page):
  opened, expect = still_page
  stand = Stand()
  stand.dropped.add(("DELETE", path(TEAM)))
  page = opened_on(opened, stand, DESK, TEAM)
  item_act(page)
  box = page.locator(BOX)
  box.locator("input").fill("payments-oncall")
  box.locator('[data-act="ok"]').click()
  red = box.locator('.nk-outcome[data-kind="failed"]')
  expect(red).to_have_accessible_name("Team payments-oncall may not have been deleted")
  expect(page.locator(f'#teams-rows [data-id="{TEAM}"]')).to_have_count(0)
  # Tried again, the team is gone already: by the delete whose answer was lost, never a failure.
  stand.dropped.clear()
  red.locator('[data-act="again"]').click()
  expect(box.locator('.nk-outcome[data-kind="saved"]')).to_have_accessible_name("Team payments-oncall deleted")
  expect(box).to_have_count(0)


def test_a_team_somebody_else_deleted_meanwhile_was_already_deleted(still_page):
  opened, expect = still_page
  stand = Stand()
  page = opened_on(opened, stand, PHONE)
  row_act(page, TEAM, PHONE)
  box = page.locator(BOX)
  box.locator("input").fill("payments-oncall")
  stand.teams = [each for each in stand.teams if each["metadata"]["name"] != TEAM]
  box.locator('[data-act="ok"]').click()
  expect(box.locator('.nk-outcome[data-kind="saved"]')).to_have_accessible_name("Team payments-oncall was already deleted")
  expect(box).to_have_count(0)


def test_cancel_gives_the_focus_back_and_sends_no_delete(still_page):
  opened, expect = still_page
  stand = Stand()
  page = opened_on(opened, stand, DESK, TEAM)
  item_act(page)
  expect(page.locator(BOX)).to_have_attribute("data-state", "ready")
  page.locator(f"{BOX} .cancel").click()
  expect(page.locator('#teams-one [data-role="delete"]')).to_be_focused()
  assert deletes(stand) == [path(TEAM, dry=True)]


@pytest.mark.parametrize("size", SIZES)
def test_the_dialog_speaks_portuguese(still_page, size):
  opened, expect = still_page
  stand = Stand()
  page = opened_on(opened, stand, size)
  page.evaluate("() => window.localStorage.setItem('nereus.language', 'pt-BR')")
  page.reload()
  page.locator("html[lang=pt-BR] #teams-rows .nk-swipe-act[data-id=delete]").first.wait_for(state="attached")
  row_act(page, TEAM, size)
  box = page.locator(BOX)
  expect(box.locator("h2")).to_have_text("Apagar payments-oncall?")
  expect(box.locator(".project-delete-text")).to_have_text("1 convite pendente deixa de valer. Não dá para desfazer.")
  fits(page, expect, size)
  box.locator(".cancel").click()
  row_act(page, org.PAYMENTS, size)
  expect(box.locator(".project-delete-text")).to_have_text("Ele ainda tem estes: remova antes.")
  expect(box.locator("li").first).to_have_text("dora-limaMembro")
  fits(page, expect, size)
  shot(page, "team-held-pt", size)


@pytest.mark.parametrize("size", SIZES)
def test_an_organization_s_administrators_are_kept_and_no_command_takes_them_out(still_page, size):
  opened, expect = still_page
  stand = Stand()
  page = opened_on(opened, stand, size)
  row_act(page, ADMINS, size)
  box = page.locator(BOX)
  expect(box).to_have_attribute("data-state", "held")
  expect(box.locator("h2")).to_have_text("administrators cannot be deleted")
  expect(box.locator(".project-delete-text")).to_have_text("An Organization keeps its administrators.")
  expect(box.locator("li")).to_have_count(0)
  fits(page, expect, size)
  shot(page, "team-kept", size)
  box.locator('[data-act="cli"]').click()
  expect(page.locator(".nk-term pre")).to_have_text(re.compile(rf"^\$ nereus teams delete {ADMINS}[\s\\]+--dry-run$"))


def test_an_invitation_left_behind_is_said(still_page):
  opened, expect = still_page
  stand = Stand()
  stand.answers[("DELETE", path(TEAM))] = (200, {"result": "deleted", "invitationsLeft": ["inv-3oc4ll"]})
  page = opened_on(opened, stand, PHONE)
  row_act(page, TEAM, PHONE)
  page.locator(f"{BOX} input").fill("payments-oncall")
  page.locator(f'{BOX} [data-act="ok"]').click()
  expect(page.locator(".nk-snack .nk-snack-text")).to_have_text("Team payments-oncall deleted, but 1 invitation is still there: ask an administrator.")
