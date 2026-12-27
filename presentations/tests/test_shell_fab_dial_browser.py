"""The shell's FAB from the NDS (#3509, nds/components/fab): closed, always the round plus, 56 x 56 with no label; several
actions open the speed dial (the plus turns into a close, each choice a small labelled button with no icon), which a tap
outside or Escape closes, the tap outside reaching nothing under it; one action acts at the first tap, its name the plus's
aria-label and tooltip; with an item chosen the dial holds what is created inside it, then the list's own (Teams with
a team chosen: Add member, then New team; Organizations with one chosen: New Project in it, then New organization); a
+ whose action sends a write is busy (disabled, aria-busy, a spinner in place of the plus) until
the write ends (NDS AF1). In headless Chromium inside the real portal at 390 x 844: Environments on its stand-in API,
New team on the Teams tab, and leagore's Sessions. Skips when there is no browser."""
import pathlib
import re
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


env = load("environment_actions_fab_dial", HERE / "test_portal_environment_actions_browser.py")
new_team = load("teams_new_fab_dial", HERE / "test_teams_new_browser.py")
split = load("presentations_split_fab_dial", HERE / "test_presentations_split_browser.py")
orgs = load("organizations_fab_dial", HERE / "test_organizations_browser.py")
teams = new_team.teams
portal_page = env.portal_page
still_page = new_team.still_page
screen = split.screen

PHONE = (390, 844)
SESSIONS = "nereus-presentations-drive"


ANY = re.compile(".*")
ALLOWED, REFUSED = (200, {"allowed": True}), (200, {"allowed": False})
PROJECT_IN_ORG = {"verb": "create", "reef": "tenancy", "kinds": "projects", "owner": {"kind": "organization", "id": orgs.ORG}}


def phone_environments(opened, locale="en-US"):
  return env.navigation.environments(env.navigation.home(opened([], width=PHONE[0], height=PHONE[1], locale=locale, api=env.writable())))


def asked(page, stand, question, times=1):
  """Waits until the stand got question times (the stand records a request as it arrives)."""
  for _ in range(100):
    if stand.sent("POST", "/v1/authorization/can-i").count(question) >= times:
      return
    page.wait_for_timeout(100)
  raise AssertionError(f"never asked {times} time(s): {question}")


def sized(expect, locator, width, height):
  """The computed size, which a running animation's transform does not change."""
  if width is not None:
    expect(locator).to_have_css("width", f"{width}px")
  expect(locator).to_have_css("height", f"{height}px")


def test_environments_closed_fab_is_the_round_plus_with_no_label(portal_page):
  opened, expect = portal_page
  page = phone_environments(opened)
  fab = page.locator("#shell-fab")
  expect(page.locator("#shell-fab-zone")).to_be_visible()
  expect(fab).to_have_attribute("aria-label", "Create")
  expect(fab).to_have_attribute("aria-expanded", "false")
  expect(fab).to_have_text("")
  sized(expect, fab, 56, 56)
  expect(fab).to_have_css("border-radius", "50%")
  # Under 600 px the dial sits 16 px over the shell's bottom, as the approved mockup draws it (#3509).
  shell = page.evaluate("() => parseFloat(getComputedStyle(document.body).getPropertyValue('--nereus-shell-bottom')) || 0")
  expect(page.locator("#shell-fab-zone")).to_have_css("bottom", f"{16 + shell:g}px")


def test_environments_tap_opens_the_dial_and_a_tap_outside_closes_it(portal_page):
  opened, expect = portal_page
  page = phone_environments(opened)
  fab = page.locator("#shell-fab")
  choices = page.locator("#shell-fab-items .nk-fab-menu-item")
  expect(choices.first).to_be_hidden()
  fab.click()
  expect(choices).to_have_text(["New environment", "Apply a file"])
  expect(choices.first).to_be_visible()
  expect(fab).to_have_attribute("aria-expanded", "true")
  expect(fab).to_have_attribute("aria-label", "Close")
  sized(expect, fab, 56, 56)
  for each in choices.all():
    sized(expect, each, None, 44)
    expect(each.locator("svg")).to_have_count(0)
  where = page.url
  # Over the list's rows: the scrim takes the tap, which closes the dial and opens no row.
  page.mouse.click(120, 300)
  expect(choices.first).to_be_hidden()
  expect(fab).to_have_attribute("aria-expanded", "false")
  expect(fab).to_have_attribute("aria-label", "Create")
  expect(page).to_have_url(where)
  expect(fab).to_be_focused()


def test_environments_escape_closes_the_dial_and_gives_the_plus_the_focus(portal_page):
  opened, expect = portal_page
  page = phone_environments(opened)
  fab = page.locator("#shell-fab")
  fab.click()
  expect(page.locator("#shell-fab-items .nk-fab-menu-item").first).to_be_focused()
  page.keyboard.press("Escape")
  expect(page.locator("#shell-fab-items .nk-fab-menu-item").first).to_be_hidden()
  expect(fab).to_be_focused()


def test_environments_arrows_from_the_plus_move_into_the_open_dial(portal_page):
  opened, expect = portal_page
  page = phone_environments(opened)
  fab = page.locator("#shell-fab")
  choices = page.locator("#shell-fab-items .nk-fab-menu-item")
  fab.click()
  fab.focus()
  page.keyboard.press("ArrowUp")
  expect(choices.last).to_be_focused()
  fab.focus()
  page.keyboard.press("ArrowDown")
  expect(choices.first).to_be_focused()


def test_environments_open_close_says_fechar_in_portuguese(portal_page):
  opened, expect = portal_page
  page = phone_environments(opened, locale="pt-BR")
  fab = page.locator("#shell-fab")
  expect(fab).to_have_attribute("aria-label", "Criar")
  fab.click()
  expect(fab).to_have_attribute("aria-label", "Fechar")
  expect(fab).to_have_attribute("title", "Fechar")


def test_one_action_acts_at_the_first_tap_its_name_the_plus_s_label_and_tooltip(still_page):
  opened, expect = still_page
  page = new_team.opened_with(opened, new_team.Stand(), PHONE, project=new_team.PAY)
  fab = page.locator("#shell-fab")
  expect(fab).to_have_attribute("aria-label", "New team")
  expect(fab).to_have_attribute("title", "New team")
  expect(fab).to_have_text("")
  expect(fab).not_to_have_attribute("aria-haspopup", "menu")
  # No dial, so nothing to expand.
  expect(fab).not_to_have_attribute("aria-expanded", ANY)
  sized(expect, fab, 56, 56)
  fab.click()
  expect(new_team.sheet(page)).to_be_visible()
  expect(page.locator("#shell-fab-zone")).not_to_have_attribute("data-open", "")


def test_with_a_team_chosen_the_dial_holds_add_member_then_new_team(still_page):
  """Owner's decision 3 (#3509): the action that creates inside the chosen team, then the list's own, in that order."""
  opened, expect = still_page
  page = teams.opened_on(opened, new_team.Stand(), PHONE, route=f"#/teams/teams/{teams.PAYMENTS}")
  fab = page.locator("#shell-fab")
  expect(fab).to_have_attribute("aria-label", "Create")
  expect(fab).to_have_attribute("aria-haspopup", "menu")
  fab.click()
  choices = page.locator("#shell-fab-items .nk-fab-menu-item")
  expect(choices).to_have_text(["Add member", "New team"])
  # Add member adds to the chosen team.
  choices.first.click()
  expect(page.locator(".teams-add")).to_be_visible()


def test_an_open_dial_closes_when_its_actions_change(still_page):
  opened, expect = still_page
  page = teams.opened_on(opened, new_team.Stand(), PHONE, route=f"#/teams/teams/{teams.PAYMENTS}")
  fab = page.locator("#shell-fab")
  fab.click()
  choices = page.locator("#shell-fab-items .nk-fab-menu-item")
  expect(choices).to_have_text(["Add member", "New team"])
  page.evaluate("() => { window.location.hash = '#/teams/members'; }")
  expect(fab).to_have_attribute("aria-label", "Add member")
  expect(page.locator("#shell-fab-zone")).not_to_have_attribute("data-open", "")
  expect(choices.first).to_be_hidden()


@pytest.mark.parametrize("may_create", [False, True])
def test_a_chosen_team_the_person_does_not_manage_offers_only_new_team(still_page, may_create):
  """No Add member into a team the person does not manage (can-i at its owner refused); New team only when can-i allows."""
  opened, expect = still_page
  answer = ALLOWED if may_create else REFUSED
  stand = new_team.Stand(can={}, can_teams={new_team.PAY: answer, new_team.ORG: answer})
  page = teams.opened_on(opened, stand, PHONE, route=f"#/teams/teams/{teams.CHECKOUT_TEAM}")
  expect(page.locator("#teams")).to_have_attribute("data-can-team", "yes" if may_create else "no")
  # Drawn once whether the person manages the chosen team is known: the absence below is no answer still pending.
  expect(page.locator("#teams")).to_have_attribute("data-manage-chosen", "no")
  if may_create:
    expect(page.locator("#shell-fab")).to_have_attribute("aria-label", "New team")
    expect(page.locator("#shell-fab")).not_to_have_attribute("aria-haspopup", "menu")
  else:
    expect(page.locator("#shell-fab-zone")).to_be_hidden()


def test_with_an_organization_chosen_the_dial_holds_new_project_in_it_then_new_organization(still_page):
  """Owner's decision 3 (#3509): New Project into the Organization chosen on the list, then the list's New organization,
  which keeps its own gate (can-i create tenancy/organizations)."""
  opened, expect = still_page
  stand = orgs.org_stand()
  stand.can[("organizations", None)] = (200, {"allowed": True})
  page = orgs.opened_on(opened, stand, PHONE, route=f"#/organizations/organizations/{orgs.ORG}")
  fab = page.locator("#shell-fab")
  expect(fab).to_have_attribute("aria-label", "Create")
  fab.click()
  choices = page.locator("#shell-fab-items .nk-fab-menu-item")
  expect(choices).to_have_text(["New Project", "New organization"])
  choices.first.click()
  sheet = page.locator(".nk-sheet")
  expect(sheet.locator(".nk-sheet-title")).to_have_text("New Project in example")
  sheet.locator('input[name="name"]').fill("ledger")
  sheet.locator('[data-act="ok"]').click()
  expect(page.locator(".nk-outcome-said")).to_have_text("Project ledger created")
  # The Project made opens, as from an opened Organization.
  expect(page).to_have_url(re.compile(re.escape(f"{orgs.OPENED}/projects/prj-5c5c5c5c5c") + "$"))
  assert stand.sent("POST", "/v1/tenancy/projects") == [{"name": "ledger", "spec": {"parent": {"kind": "Organization", "id": orgs.ORG}}}]


def test_a_reload_keeps_the_chosen_organization_s_dial_while_its_can_i_is_asked_again(still_page):
  """The answer for the chosen Organization outlives a reload: no New organization alone while it is asked again."""
  opened, expect = still_page
  stand = orgs.org_stand()
  stand.can[("organizations", None)] = ALLOWED
  held = threading.Event()
  held.set()
  wrote = stand.wrote

  def holding(method, path, body):
    if body == PROJECT_IN_ORG:
      held.wait(20)
    return wrote(method, path, body)

  stand.wrote = holding
  page = orgs.opened_on(opened, stand, orgs.DESK, route=f"#/organizations/organizations/{orgs.ORG}")
  fab = page.locator("#shell-fab")
  expect(fab).to_have_attribute("aria-label", "Create")
  held.clear()
  try:
    page.locator('#org-list > .nk-refresh [data-act="refresh"]').click()
    asked(page, stand, PROJECT_IN_ORG, times=2)
    # Asked again and still held: the earlier answer keeps the dial.
    expect(fab).to_have_attribute("aria-label", "Create")
    fab.click()
    expect(page.locator("#shell-fab-items .nk-fab-menu-item")).to_have_text(["New Project", "New organization"])
  finally:
    held.set()


def test_a_revoked_right_turns_the_dial_back_to_new_organization_on_a_reload(still_page):
  opened, expect = still_page
  stand = orgs.org_stand()
  stand.can[("organizations", None)] = ALLOWED
  page = orgs.opened_on(opened, stand, orgs.DESK, route=f"#/organizations/organizations/{orgs.ORG}")
  expect(page.locator("#organizations")).to_have_attribute("data-project-in", "yes")
  expect(page.locator("#shell-fab")).to_have_attribute("aria-label", "Create")
  stand.can[("projects", orgs.ORG)] = REFUSED
  page.locator('#org-list > .nk-refresh [data-act="refresh"]').click()
  expect(page.locator("#organizations")).to_have_attribute("data-project-in", "no")
  expect(page.locator("#shell-fab")).to_have_attribute("aria-label", "New organization")


def test_an_organization_chosen_with_no_right_to_new_project_keeps_new_organization_alone(still_page):
  opened, expect = still_page
  stand = orgs.org_stand()
  stand.can[("organizations", None)] = (200, {"allowed": True})
  stand.can[("projects", orgs.ORG)] = (200, {"allowed": False})
  page = orgs.opened_on(opened, stand, PHONE, route=f"#/organizations/organizations/{orgs.ORG}")
  # Drawn once can-i answered for the chosen Organization: the absence below is no answer still pending.
  expect(page.locator("#organizations")).to_have_attribute("data-project-in", "no")
  expect(page.locator("#shell-fab")).to_have_attribute("aria-label", "New organization")
  expect(page.locator("#shell-fab")).not_to_have_attribute("aria-haspopup", "menu")


def test_a_plus_whose_action_sends_a_write_is_busy_until_it_ends(screen):
  opened, expect = screen
  stand, page = opened(width=PHONE[0], height=PHONE[1])
  fab = page.locator("#shell-fab")
  expect(fab).to_have_attribute("aria-label", "New session")
  # A screen's act(id) that returns its write's promise: held until the test lets it end.
  page.evaluate(f"""() => {{
    const element = document.querySelector("{SESSIONS}");
    element.act = () => new Promise((done) => {{ window.letItEnd = done; }});
  }}""")
  fab.click()
  expect(fab).to_have_attribute("aria-busy", "true")
  expect(fab).to_be_disabled()
  expect(fab.locator("svg")).to_be_hidden()
  page.evaluate("() => window.letItEnd()")
  expect(fab).not_to_have_attribute("aria-busy", "true")
  expect(fab).to_be_enabled()
  expect(fab.locator("svg")).to_be_visible()


def holding_act(page, element=SESSIONS):
  """The screen's act(id) returns a write held until window.letItEnd(); body[data-acts] counts the writes sent."""
  page.evaluate(f"""() => {{
    const element = document.querySelector("{element}");
    element.act = () => {{
      document.body.dataset.acts = String(Number(document.body.dataset.acts || 0) + 1);
      return new Promise((done) => {{ window.letItEnd = done; }});
    }};
  }}""")


def test_a_double_tap_sends_one_write(screen):
  opened, expect = screen
  stand, page = opened(width=PHONE[0], height=PHONE[1])
  expect(page.locator("#shell-fab")).to_have_attribute("aria-label", "New session")
  holding_act(page)
  page.evaluate("() => { const fab = document.getElementById('shell-fab'); fab.click(); fab.click(); }")
  expect(page.locator("#shell-fab")).to_have_attribute("aria-busy", "true")
  expect(page.locator("body")).to_have_attribute("data-acts", "1")
  page.evaluate("() => window.letItEnd()")
  expect(page.locator("#shell-fab")).to_be_enabled()


def test_the_same_screen_s_actions_changing_keep_the_plus_busy(screen):
  """A can-i answer that changes the actions while the write runs: still the same screen, still busy."""
  opened, expect = screen
  stand, page = opened(width=PHONE[0], height=PHONE[1])
  fab = page.locator("#shell-fab")
  expect(fab).to_have_attribute("aria-label", "New session")
  holding_act(page)
  fab.click()
  expect(fab).to_have_attribute("aria-busy", "true")
  page.evaluate(f"""() => document.querySelector("{SESSIONS}").dispatchEvent(new CustomEvent("nereus-heading",
    {{ detail: {{ actions: [{{ id: "new", label: "New session now", icon: "add" }}] }} }}))""")
  expect(fab).to_have_attribute("aria-label", "New session now")
  expect(fab).to_have_attribute("aria-busy", "true")
  expect(fab).to_be_disabled()
  page.evaluate("() => window.letItEnd()")
  expect(fab).not_to_have_attribute("aria-busy", "true")
  expect(fab).to_be_enabled()


def test_a_write_that_fails_gives_the_plus_back(screen):
  opened, expect = screen
  stand, page = opened(width=PHONE[0], height=PHONE[1])
  fab = page.locator("#shell-fab")
  expect(fab).to_have_attribute("aria-label", "New session")
  page.evaluate(f"""() => {{
    const element = document.querySelector("{SESSIONS}");
    element.act = () => new Promise((done, fail) => {{ window.failIt = () => fail(new Error("refused")); }});
  }}""")
  fab.click()
  expect(fab).to_have_attribute("aria-busy", "true")
  page.evaluate("() => window.failIt()")
  expect(fab).not_to_have_attribute("aria-busy", "true")
  expect(fab).to_be_enabled()


def test_another_screen_s_plus_is_not_left_busy(screen):
  opened, expect = screen
  stand, page = opened(width=PHONE[0], height=PHONE[1])
  fab = page.locator("#shell-fab")
  expect(fab).to_have_attribute("aria-label", "New session")
  page.evaluate(f"""() => {{
    const element = document.querySelector("{SESSIONS}");
    element.act = () => new Promise((done) => {{ window.letItEnd = done; }});
  }}""")
  fab.click()
  expect(fab).to_have_attribute("aria-busy", "true")
  # Decks: its own +, Import deck, never the Sessions' write.
  page.locator("#reef-tabs [role=tab]").nth(1).click()
  expect(fab).to_have_attribute("aria-label", "Import deck")
  expect(fab).not_to_have_attribute("aria-busy", "true")
  expect(fab).to_be_enabled()
  sessions_write = page.evaluate_handle("() => window.letItEnd")
  # Decks' own write, while the Sessions' still runs: busy, and the Sessions' end leaves it busy.
  holding_act(page, "nereus-presentations-decks")
  fab.click()
  expect(fab).to_have_attribute("aria-busy", "true")
  sessions_write.evaluate("(end) => end()")
  expect(fab).to_have_attribute("aria-busy", "true")
  page.evaluate("() => window.letItEnd()")
  expect(fab).to_be_enabled()
