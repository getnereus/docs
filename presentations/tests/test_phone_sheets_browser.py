"""The NDS's phone-sheets guideline (#3517, nds/guidelines/phone-sheets), measured in the real portal at 390 x 844 on every
sheet it has, the typed delete confirmation too: what is drawn in a sheet is at most 32 px apart (PS1), its actions and its
field stay in view with the keyboard open (PS3) and nothing passes its edge sideways (PS4); in the Add sheet a search's
matches sit under their field (PS2); on two Teams screens a list and an item end above the FAB raised by a snackbar (PS5).
PS1 and PS4 are the baselines' own check (sheet_offenders), so every phone baseline with a sheet open is measured too; a
fixture sheet with a 200 px gap fails it. With under 300 px in view, or zoomed, the sheet stays as it is.

Headless Chromium opens no keyboard. What stands in for it is what a phone's browser tells the page: a visual viewport 300 px
shorter (and, as Safari does to show the field, moved down) while the layout viewport stays 844 px. It proves the sheet
follows that viewport. It cannot prove that a phone's browser reports it so, how tall its keyboard is, that its animation
looks smooth, nor that the browser's own scroll to the field agrees: those are to be checked on a real phone before the
guideline is Stable. Skips when there is no browser."""
import importlib.machinery
import importlib.util
import os
import pathlib

import pytest

HERE = pathlib.Path(__file__).resolve().parent


def load(name, path):
  loader = importlib.machinery.SourceFileLoader(name, str(path))
  module = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
  loader.exec_module(module)
  return module


new_team = load("teams_new_sheets", HERE / "test_teams_new_browser.py")
creates = load("projects_create_sheets", HERE / "test_projects_create_browser.py")
node_edits = load("node_edit_sheets", HERE / "test_node_edit_browser.py")
org_changes = load("organization_change_sheets", HERE / "test_organization_change_browser.py")
deletes = load("project_delete_sheets", HERE / "test_project_delete_browser.py")
edits = load("environment_edit_sheets", HERE / "test_portal_environment_edit_browser.py")
roles = load("roles_sheets", HERE / "test_roles_browser.py")
wizard = load("environment_create_sheets", HERE / "test_portal_environment_create_browser.py")
teams, org, baseline = new_team.teams, new_team.org, new_team.baseline
still_page = new_team.still_page
PHONE, DESK, PAY = org.PHONE, org.DESK, org.PAY
KEYBOARD = 300
# Where to keep pictures of the sheets, for a person to look at; none by default.
SHOTS = os.environ.get("NEREUS_SHOTS")


def shot(page, name):
  if SHOTS:
    page.screenshot(path=f"{SHOTS}/{name}-{page.viewport_size['width']}.png", animations="disabled")


# ---- Every sheet of the portal, opened as a person opens it. Each answers (page, sheet).

def add(still_page, size=PHONE):
  page = teams.opened_on(still_page[0], teams.Stand(), size, route=f"#/teams/open/{teams.PAYMENTS}")
  page.locator("#shell-fab").click()
  return page, page.locator(".teams-add")


def add_picked(still_page):
  page, sheet = add(still_page)
  sheet.locator('input[name="user"]').fill("an")
  sheet.locator('[data-user="ana"]').click()
  still_page[1](sheet.locator(".teams-picked")).to_be_visible()
  return page, sheet


def invite(still_page):
  page, sheet = add(still_page)
  sheet.locator('input[name="user"]').fill("dana@example.com")
  sheet.locator('[data-act="ok"]').click()
  still_page[1](sheet.locator('input[name="email"]')).to_have_value("dana@example.com")
  return page, sheet


def team_new(still_page, size=PHONE):
  page = new_team.opened_with(still_page[0], new_team.Stand(), size, project=PAY)
  return page, new_team.open_sheet(page, still_page[1])


def team_edit(still_page):
  page = new_team.opened_with(still_page[0], new_team.Stand(), PHONE, project=PAY)
  page.evaluate(f"() => {{ window.location.hash = '#/teams/teams/{teams.PAYMENTS}'; }}")
  page.locator('#teams-one [data-role="edit"]').click()
  return page, new_team.edit_sheet(page)


def project_new(still_page):
  page = creates.shown(*still_page, creates.stand_with(PAY), PHONE)
  page.locator("#shell-fab").click()
  return page, page.locator(".nk-sheet")


def sub_project_new(still_page):
  page = creates.shown(*still_page, creates.stand_with(PAY), PHONE, route=f"#/projects/open/{PAY}/sub-projects")
  page.locator("#shell-fab").click()
  creates.entries(page).filter(has_text="New sub-project").click()
  return page, page.locator(".nk-sheet")


def organization_new(still_page):
  stand = org.org_stand()
  stand.can[("organizations", None)] = (200, {"allowed": True})
  page = org.opened_on(still_page[0], stand, PHONE, route="#/organizations")
  still_page[1](page.locator("#shell-fab")).to_have_attribute("aria-label", "New organization")
  page.locator("#shell-fab").click()
  return page, page.locator(".nk-sheet")


def environments(still_page):
  page = still_page[0](edits.edit_stand(), PHONE, "light", org.NOW, "#/environments")
  still_page[1](page.locator("#environments .nk-pane-row-name")).to_have_count(3)
  return page


def environment_edit(still_page):
  page = environments(still_page)
  return page, edits.edit_sheet(page, "checkout-dev")


def environment_events(still_page):
  page = environments(still_page)
  page.evaluate("() => { window.location.hash = '#/environments/checkout-dev'; }")
  page.locator("#env-name").filter(has_text="checkout-dev").wait_for()
  edits.split.act(page, "events")
  sheet = page.locator(".nk-sheet")
  still_page[1](sheet.locator(".env-events li")).not_to_have_text("Loading…")
  return page, sheet


def environment_apply(still_page):
  page = environments(still_page)
  page.locator("#shell-fab").click()
  page.locator("#shell-fab-items .nk-fab-menu-item", has_text="Apply a file").click()
  return page, page.locator(".nk-sheet")


def environment_delete(still_page, size=PHONE):
  """The confirmation of a delete that takes Workloads along: the name is typed, so it has a keyboard too."""
  stand = edits.edit_stand()
  stand.reads["/v1/environment/workloads"] = (200, {"items": [{"environment": "checkout-dev", "name": "web", "phase": "Ready"}]})
  page = still_page[0](stand, size, "light", org.NOW, "#/environments/checkout-dev")
  page.locator("#env-name").filter(has_text="checkout-dev").wait_for()
  still_page[1](page.locator("#wl-title")).to_have_text("Workloads · 1")
  edits.split.act(page, "delete")
  dialog = page.locator(".nk-dialog")
  still_page[1](dialog.locator('input[data-act="name"]')).to_be_focused()
  return page, dialog


def project_delete(still_page, size=PHONE):
  page = deletes.projects.opened_on(still_page[0], deletes.delete_stand(), size, route=f"#/projects/projects/{deletes.LEDGER}")
  deletes.known(page, still_page[1])
  deletes.item_delete(page)
  dialog = deletes.dialog_in(page, still_page[1], "ready")
  still_page[1](dialog.locator('input[name="confirm-name"]')).to_be_focused()
  return page, dialog


def environment_new(still_page, size=PHONE):
  page, dialog, _ = wizard.opened_wizard(still_page, size)
  return page, dialog


def environment_name(still_page, size=PHONE):
  page, dialog = environment_new(still_page, size)
  wizard.next_button(dialog).click()
  still_page[1](wizard.next_button(dialog)).to_be_enabled()
  wizard.next_button(dialog).click()
  still_page[1](dialog.locator('input[name="name"]')).to_be_visible()
  dialog.locator('input[name="name"]').focus()
  return page, dialog


def project_edit(still_page):
  page = node_edits.projects.opened_on(still_page[0], node_edits.edit_stand(), PHONE, route=f"#/projects/projects/{node_edits.LEDGER}")
  return page, node_edits.item_edit(page, still_page[1])


def org_edit(still_page):
  page = org_changes.opened_at(*still_page, org_changes.change_stand(), PHONE, org_changes.ORG)
  return page, org_changes.edits.item_edit(page, still_page[1], "org")


def org_delete(still_page):
  page = org_changes.opened_at(*still_page, org_changes.change_stand(), PHONE, org_changes.EMPTY)
  org_changes.press_delete(page)
  return page, org_changes.dialog_in(page, still_page[1], "ready")


def role_new(still_page):
  page = roles.opened_on(still_page[0], roles.roles_stand(), PHONE)
  roles.new_role(page)
  return page, page.locator("dialog.nk-form-dialog")


def role_rule(still_page):
  """A rule being written in the form, its choices and its button over the dialog's own."""
  page, sheet = role_new(still_page)
  roles.write_rule(page)
  roles.choose_reef(page, "build")
  roles.chip(page, "kinds", "builds").click()
  still_page[1](roles.chip(page, "verbs", "see")).to_be_visible()
  return page, sheet


def role_edit(still_page):
  page = roles.opened_on(still_page[0], roles.roles_stand(), PHONE)
  roles.row_act(page, "release-manager", "edit", PHONE)
  still_page[1](page.locator(".nk-sheet .role-gives")).to_contain_text("It changes at once")
  return page, page.locator(".nk-sheet")


def role_give(still_page):
  page = roles.opened_on(still_page[0], roles.roles_stand(), PHONE)
  roles.bind_from(page, "release-manager", PHONE)
  return page, page.locator("dialog.nk-form-dialog")


def role_give_person(still_page):
  """The role given to a person: the handle is typed, so the keyboard is there."""
  page, sheet = role_give(still_page)
  field = sheet.locator('input[name="user"]')
  field.fill("eli")
  still_page[1](sheet.locator(".role-gives")).to_contain_text("eli will have release-manager")
  still_page[1](field).to_be_focused()
  return page, sheet


def roles_delete_several(still_page):
  """Roles are ticked on a desktop alone (#4688): the question is on a phone's width once its window is made narrow under it."""
  page = roles.opened_on(still_page[0], roles.roles_stand(own=roles.MINE), DESK)
  for name in ("auditor", "builder", "shipper"):
    roles.tick(page, name).check()
  roles.strip(page).get_by_role("button", name="Delete 3 roles").click()
  page.locator(".nk-several").wait_for()
  page.set_viewport_size({"width": PHONE[0], "height": PHONE[1]})
  return page, page.locator(".nk-several")


SHEETS = {
  "roles-delete-several": roles_delete_several,
  "add": add, "add-picked": add_picked, "invite": invite, "new-team": team_new, "edit-team": team_edit,
  "new-project": project_new, "new-sub-project": sub_project_new, "new-organization": organization_new,
  "edit-environment": environment_edit, "events": environment_events, "apply-a-file": environment_apply,
  "delete-environment": environment_delete, "delete-project": project_delete,
  "edit-project": project_edit, "edit-organization": org_edit, "delete-organization": org_delete,
  "new-environment": environment_new, "new-environment-name": environment_name,
  "new-role": role_new, "new-role-rule": role_rule, "edit-role": role_edit, "new-binding": role_give, "new-binding-person": role_give_person,
}


# ---- The measures, polled until they hold; a failure prints what was measured last.

def settled(page, measure, tries=30):
  """Polls measure until it finds nothing wrong, and fails with its last findings."""
  found = measure(page)
  for _ in range(tries):
    if not found:
      return
    page.wait_for_timeout(100)
    found = measure(page)
  pytest.fail("\n".join(found))


# The visual viewport a phone's browser reports with its keyboard open: shorter, and moved down by top.
OPEN = """([keyboard, top]) => {
  const seen = window.visualViewport;
  Object.defineProperty(seen, "height", { configurable: true, get: () => window.innerHeight - keyboard });
  Object.defineProperty(seen, "offsetTop", { configurable: true, get: () => top });
  seen.dispatchEvent(new Event("resize"));
  seen.dispatchEvent(new Event("scroll"));
}"""
SHUT = """() => {
  delete window.visualViewport.height;
  delete window.visualViewport.offsetTop;
  window.visualViewport.dispatchEvent(new Event("resize"));
}"""


def keyboard(page, height=KEYBOARD, top=0):
  page.evaluate(OPEN, [height, top])


# PS3: each button of the footer of the box on top, and the field with the focus, whole inside the visual viewport and not
# covered (what is drawn at a button's middle is the button); the title too, except a confirmation's, which scrolls with its text.
IN_VIEW = """() => {
  const box = [...document.querySelectorAll("dialog[open]")].pop();
  if (!box) return ["no sheet is open"];
  const seen = window.visualViewport, top = seen.offsetTop, bottom = seen.offsetTop + seen.height, found = [];
  const inside = (element, named) => {
    const rect = element.getBoundingClientRect();
    if (rect.top < top - 0.5 || rect.bottom > bottom + 0.5) found.push(`PS3: ${named} is at ${Math.round(rect.top)} to ${Math.round(rect.bottom)}, in view is ${top} to ${bottom}`);
    return rect;
  };
  const buttons = [...box.querySelectorAll(".nk-sheet-actions button, .nk-form-dialog-foot button, .env-wiz-foot button, .nk-cli-actions button, .nk-dialog-actions button, .nk-picker-done")].filter((each) => each.getClientRects().length);
  if (!buttons.length) found.push("the sheet has no action");
  for (const button of buttons) {
    const rect = inside(button, `"${button.textContent}"`);
    const at = document.elementFromPoint(rect.left + rect.width / 2, rect.top + rect.height / 2);
    if (rect.bottom <= bottom && !button.contains(at)) found.push(`PS3: "${button.textContent}" is covered by ${at && at.className}`);
  }
  const head = box.querySelector(".nk-sheet-head, .nk-form-dialog-head, .env-wiz-head, .nk-cli-head");
  if (head) inside(head, "the title");
  const active = document.activeElement;
  if (box.contains(active) && active.matches("input")) {
    const rect = inside(active, `the field ${active.name}`);
    const foot = buttons.length ? Math.min(...buttons.map((each) => each.getBoundingClientRect().top)) : bottom;
    if (rect.bottom > foot + 0.5) found.push(`PS3: the field ${active.name} ends at ${Math.round(rect.bottom)}, under the actions at ${Math.round(foot)}`);
  }
  return found;
}"""


# The body scrolled to its end: its last control keeps a little room from the footer's divider.
ROOM = """() => {
  const box = [...document.querySelectorAll("dialog[open]")].pop();
  const body = box.querySelector(".nk-sheet-body, .nk-form-dialog-body"), foot = box.querySelector(".nk-sheet-actions, .nk-form-dialog-foot");
  if (!body || !foot) return [];
  body.scrollTop = 1e6;
  const last = Math.max(...[...body.querySelectorAll("button, input, p, li")].filter((each) => each.getClientRects().length).map((each) => each.getBoundingClientRect().bottom));
  const room = foot.getBoundingClientRect().top - last;
  return room >= 12 ? [] : [`${Math.round(room)} px between the last control and the actions' divider, at least 12`];
}"""


def in_view(page):
  return page.evaluate(IN_VIEW)


@pytest.mark.parametrize("name", list(SHEETS))
def test_a_sheet_holds_together_on_a_phone_and_keeps_its_actions_over_the_keyboard(still_page, name):
  page, sheet = SHEETS[name](still_page)
  still_page[1](sheet).to_be_visible()
  shot(page, name)
  settled(page, baseline.sheet_offenders)
  settled(page, in_view)
  before = sheet.bounding_box()
  keyboard(page)
  settled(page, in_view)
  settled(page, baseline.sheet_offenders)
  shot(page, f"{name}-keyboard")
  settled(page, lambda page: page.evaluate(ROOM))
  # Back from the end of the form to the field being typed in, as the browser goes at the next letter.
  page.evaluate("() => document.activeElement.scrollIntoView({ block: 'nearest' })")
  # Safari moves the visual viewport down to show the field: the sheet goes with it.
  keyboard(page, top=120)
  settled(page, in_view)
  # The keyboard closed, the sheet is as it was.
  page.evaluate(SHUT)
  still_page[1](sheet).not_to_have_attribute("data-keys", "")
  settled(page, lambda _: [] if sheet.bounding_box() == before else [f"the sheet was {before}, is {sheet.bounding_box()}"])


def test_the_portal_has_no_sheet_this_file_does_not_open():
  """A module that opens a sheet (the kit's sheet, or a dialog of its own through modal) is one whose sheets SHEETS opens; those of a
  Reef's form are opened and measured the same way in test_reef_screen_form_browser.py, a document's in test_reef_data_screen_form_browser.py, a Delivery's deploy in test_reef_delivery_deploy_browser.py, the logs' in test_logs_browser.py, the Home's shortcuts in
  test_portal_home_cards_browser.py, its gallery in test_portal_home_widgets_browser.py, the Users' in test_users_browser.py, a secret's given to a Workload in
  test_workload_secrets_browser.py, the MCP tools' in test_reef_installation_screen_tools_browser.py."""
  static = HERE.parents[2] / "controllers" / "nereus-portal" / "static"
  opens = {path.name for path in static.glob("*.js") if any(call in path.read_text() for call in ("kit.sheet(", "await sheet(", "modal(anchor", "kit.modal("))}
  assert opens == {"actions.js", "app.js", "context.js", "delete-several.js", "env-create.js", "form-dialog.js", "home-gallery.js", "home-shortcuts.js", "logs.js", "node-edit.js", "project-delete.js", "project-form.js", "reef-deploy.js", "reef-document.js", "reef-form.js", "reef-secrets.js", "reef-tools.js", "role-form.js", "team-form.js", "teams.js", "users.js"}


def test_the_matches_of_a_search_sit_right_under_its_field(still_page):
  """NDS PS2, with the keyboard open: the first match is in view, at most 24 px under the field and its hint."""
  page, sheet = add(still_page)
  sheet.locator('input[name="user"]').fill("an")
  still_page[1](sheet.locator('[data-user="ana"]')).to_be_visible()
  keyboard(page)

  def under(page):
    gap, bottom, foot = page.evaluate("""() => {
      const sheet = document.querySelector(".teams-add"), rect = (at) => sheet.querySelector(at).getBoundingClientRect();
      const field = sheet.querySelector('input[name="user"]').closest(".nk-field").getBoundingClientRect();
      return [rect(".teams-found").top - field.bottom, rect('[data-user="ana"]').bottom, rect(".nk-sheet-actions").top];
    }""")
    return ([] if 0 <= gap <= 24 else [f"PS2: the matches are {gap} px under the field"]) + ([] if bottom <= foot else [f"PS2: the first match ends at {bottom}, under the actions at {foot}"])

  settled(page, under)


def test_a_sheet_with_a_gap_of_200_px_or_a_field_past_its_edge_fails_the_check(still_page):
  """The measure itself: on a sheet of the kit's own, whole, then with its rows stretched, then with a field too wide."""
  page, _ = team_new(still_page)
  assert baseline.sheet_offenders(page) == []
  page.evaluate("""() => { document.querySelector('.nk-sheet input[name="name"]').closest(".nk-field").style.marginBottom = "200px"; }""")
  found = baseline.sheet_offenders(page)
  assert len(found) == 1 and found[0].startswith("PS1: 2") and "of nothing between" in found[0], found
  with pytest.raises(AssertionError, match="PS1"):
    baseline.assert_no_overflow(page)
  # A card around the hole hides nothing: its two lines are drawn, what is between them is measured (its border also keeps
  # the last row's margin inside it, a second finding).
  page.evaluate("""() => { document.querySelector('.nk-sheet input[name="name"]').closest(".nk-field").parentElement.style.border = "1px solid red"; }""")
  found = baseline.sheet_offenders(page)
  assert any(each.startswith("PS1: 2") and each.endswith("at most 32") for each in found), found
  page.evaluate("""() => {
    const input = document.querySelector('.nk-sheet input[name="name"]');
    input.closest(".nk-field").style.marginBottom = "";
    input.closest(".nk-field").parentElement.style.border = "";
    input.style.width = "366px";
  }""")
  found = baseline.sheet_offenders(page)
  assert len(found) == 1 and found[0].startswith("PS4: input[name=name]"), found


def test_a_dialog_over_a_sheet_and_the_projects_to_pick_stay_over_the_keyboard_too(still_page):
  """The CLI command over a sheet, and the bottom sheet of the Projects an Environment serves, which has a search."""
  expect = still_page[1]
  page, sheet = team_new(still_page)
  sheet.locator('[data-act="cli"]').click()
  expect(page.locator(".nk-cli[data-in]")).to_be_visible()
  keyboard(page)
  settled(page, in_view)
  page, dialog = environment_new(still_page)
  dialog.locator(".env-srv-foot [data-act='change']").click()
  expect(wizard.many_panel(page)).to_be_visible()
  keyboard(page)
  settled(page, in_view)
  shot(page, "pick-projects-keyboard")


def test_the_wizard_s_shadow_says_there_is_more_under_the_keyboard(still_page):
  """The keyboard changes no window's size: the pane's own size tells New environment to draw its shadows again."""
  page, dialog = environment_new(still_page)
  expect = still_page[1]
  expect(dialog).not_to_have_attribute("data-lift-end", "")
  keyboard(page, 500)
  expect(dialog).to_have_attribute("data-lift-end", "")
  page.evaluate(SHUT)
  expect(dialog).not_to_have_attribute("data-lift-end", "")


def test_on_a_tablet_the_wizard_stays_as_tall_as_its_content_over_the_keyboard(still_page):
  page, dialog, _ = wizard.opened_wizard(still_page, (820, 1180))
  before = dialog.bounding_box()
  keyboard(page, 400)
  settled(page, in_view)
  settled(page, lambda _: [] if dialog.bounding_box()["height"] <= before["height"] else [f"was {before}, is {dialog.bounding_box()}"])


def as_it_was(page, sheet, before):
  """The sheet is where it was before the keyboard, and the modal wrote nothing on it."""
  now, keys = sheet.bounding_box(), sheet.get_attribute("data-keys")
  return [] if now == before and keys is None else [f"the sheet was {before}, is {now}, data-keys {keys!r}"]


@pytest.mark.parametrize("opener", [team_new, environment_name, environment_delete], ids=["new-team", "new-environment-name", "delete-environment"])
def test_with_too_little_in_view_the_sheet_keeps_its_height_and_the_browser_s_panning_reaches_it_all(still_page, opener):
  """A phone on its side, 844 x 390 with 190 px left: a sheet that short would hide its own field and actions. It stays as
  tall as the window, and the visual viewport moved over it, as the browser does by itself, reaches its field and its actions."""
  page, sheet = opener(still_page, (844, 390))
  still_page[1](sheet).to_be_visible()
  before = sheet.bounding_box()
  keyboard(page, 200)
  settled(page, lambda page: as_it_was(page, sheet, before))
  shot(page, f"{sheet.get_attribute('class')}-short")

  def reached(page):
    return page.evaluate("""() => {
      const box = [...document.querySelectorAll("dialog[open]")].pop(), seen = window.visualViewport.height, found = [];
      const parts = [...box.querySelectorAll('input[name="name"], input[data-act="name"], .nk-sheet-actions button, .env-wiz-foot button, .nk-dialog-actions button')].filter((each) => each.getClientRects().length);
      for (const part of parts) {
        part.scrollIntoView({ block: "nearest" });
        const rect = part.getBoundingClientRect(), at = document.elementFromPoint(rect.left + rect.width / 2, rect.top + rect.height / 2);
        if (rect.top < 0 || rect.bottom > window.innerHeight || rect.height > seen || !part.contains(at)) found.push(`${part.textContent || "the field"} is at ${Math.round(rect.top)} to ${Math.round(rect.bottom)} of ${window.innerHeight}`);
      }
      return parts.length < 3 ? ["fewer than a field and two actions"] : found;
    }""")

  settled(page, reached)


@pytest.mark.parametrize("opener", [add, team_new, environment_name, environment_delete], ids=["add", "new-team", "new-environment-name", "delete-environment"])
def test_on_a_small_phone_with_a_tall_keyboard_the_actions_are_in_view(still_page, opener):
  """375 x 667 with a keyboard of 336 px: 331 px left, enough for the sheet to follow."""
  page, sheet = opener(still_page, (375, 667))
  keyboard(page, 336)
  still_page[1](sheet).to_have_attribute("data-keys", "")
  settled(page, in_view)
  shot(page, f"{sheet.get_attribute('class')}-small")


def test_on_a_desktop_the_sheet_never_moves(still_page):
  """A window whose visual viewport is the whole window sets nothing."""
  page, sheet = team_new(still_page, DESK)
  still_page[1](sheet).not_to_have_attribute("data-keys", "")
  box = sheet.bounding_box()
  assert (box["y"], box["height"]) == (0, 900), box
  shot(page, "new-team")


ZOOMED = """([height, top]) => {
  const seen = window.visualViewport;
  for (const [key, value] of [["scale", 2], ["height", height], ["offsetTop", top]]) Object.defineProperty(seen, key, { configurable: true, get: () => value });
  seen.dispatchEvent(new Event("resize"));
}"""


@pytest.mark.parametrize("height", [422, 272], ids=["no-keyboard", "keyboard"])
def test_a_zoomed_page_leaves_the_sheet_alone_with_the_keyboard_open_or_not(still_page, height):
  """Zoomed twice the visual viewport is half the window, less with the keyboard open, somewhere over it: a sheet moved to
  the window's top would be out of the person's view."""
  page, sheet = team_new(still_page)
  before = sheet.bounding_box()
  page.evaluate(ZOOMED, [height, 200])
  settled(page, lambda page: as_it_was(page, sheet, before))


# PS5: scrolled to its end with a snackbar shown, the last line of a list or an item is above the FAB.
LAST = """([scroller, last]) => {
  const box = document.querySelector(scroller), fab = document.querySelector("#shell-fab").getBoundingClientRect();
  const bar = document.querySelector(".nk-snack");
  if (!bar) return ["no snackbar is shown"];
  box.scrollTop = 1e6;
  const end = [...box.querySelectorAll(last)].pop().getBoundingClientRect(), snack = bar.getBoundingClientRect();
  const found = [];
  if (fab.bottom > snack.top) found.push(`PS5: the FAB ends at ${fab.bottom}, the snackbar starts at ${snack.top}`);
  if (end.bottom > fab.top) found.push(`PS5: the last line ends at ${end.bottom}, the FAB starts at ${fab.top}`);
  return found;
}"""


def snacked(page):
  page.evaluate("""() => import("/actions.js").then((kit) => { kit.snack(document.querySelector("#shell-fab"), "Saved", { timeout: 60000 }); })""")
  page.locator(".nk-snack").wait_for()


def test_a_list_ends_above_the_fab_raised_by_a_snackbar(still_page):
  opened, expect = still_page
  stand = teams.Stand()
  stand.invitations.extend({"metadata": {"name": f"inv-more{at:02d}"}, "spec": {"team": teams.PAYMENTS, "expiresAt": "2026-12-19T12:00:00Z"}} for at in range(12))
  page = teams.opened_on(opened, stand, PHONE, route=f"#/teams/open/{teams.PAYMENTS}/invitations")
  expect(page.locator('#teams-rows [data-kind="invitation"]')).to_have_count(14)
  snacked(page)
  settled(page, lambda page: page.evaluate(LAST, ["#teams-rows", ":scope > *"]))
  shot(page, "list-end-snack")


def test_an_item_ends_above_the_fab_raised_by_a_snackbar(still_page):
  opened, expect = still_page
  page = opened(teams.Stand(), PHONE, "light", org.NOW, "#/teams/members/bruno")
  page.locator("#teams:not([hidden]) #teams-split:not([data-loading])").wait_for()
  expect(page.locator("#teams-name")).to_have_text("bruno")
  expect(page.locator("#shell-fab")).to_be_visible()
  snacked(page)
  settled(page, lambda page: page.evaluate(LAST, ["#teams-split .nk-pane-item", ":scope > *"]))
  shot(page, "item-end-snack")
