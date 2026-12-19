"""A chosen item's head on a phone (#3396, a regression of #3259 and #3293) in the real portal (index.html, app.js, the
screens, kit.css, app.css) on the Organizations' stand-in API (test_organizations_browser.py): the head's actions (Open,
Make active, Resend, Revoke, the command and the close button) go to a line of their own under the name when they do not
fit beside it, so the name keeps the width of its longest word, no action covers a chip, the name or its line, and none
leaves the window. Chosen on the Organizations (one chosen, an opened one's Project and team), an opened Project's
sub-project, the Teams (the admin team with its chip) and an opened team's Invitations, at 390 x 844 and on the desktop.
Skips when there is no browser."""
import copy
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
org = teams.org
still_page = org.still_page
NOW, PHONE, DESK = org.NOW, org.PHONE, org.DESK
ORG, PAY, API, ADMINS, PAYMENTS = org.ORG, org.PAY, org.API, org.ADMINS, org.PAYMENTS
OPENED = org.OPENED


def stand():
  """The Organizations' tree (with the sub-projects and the Environments) and the Teams' bindings and Users."""
  made = teams.Stand()
  made.projects.extend(copy.deepcopy(org.SUBPROJECTS))
  for path in ("/v1/environment/environments", "/v1/environment/workloads", "/v1/tenancy/organizations", "/v1/core/mandates"):
    made.reads[path] = org.org_stand().reads[path]
  return made


# Each chosen item: its route, the screen's prefix (its #<prefix>-split, -head and -name) and the name it shows.
CHOSEN = {
  "organization": (f"#/organizations/organizations/{ORG}", "org", "example"),
  "opened-organization-project": (f"{OPENED}/projects/{PAY}", "org", "payments"),
  "opened-organization-admin-team": (f"{OPENED}/teams/{ADMINS}", "org", "administrators"),
  "opened-project-sub-project": (f"#/projects/open/{PAY}/sub-projects/{API}", "projects", "payments-api"),
  "admin-team": (f"#/teams/teams/{ADMINS}", "teams", "administrators"),
  "opened-team-invitation": (f"#/teams/open/{PAYMENTS}/invitations/inv-1ab2cd", "teams", "eli@example.com"),
}

# What is wrong with a head, as words (none when it draws well): the name narrower than its longest word, an action
# that covers the name, its chips or its line, an action outside the window.
HEAD_FAULTS = """(id) => {
  const find = (root) => {
    const hit = root.querySelector("#" + id);
    if (hit) {
      return hit;
    }
    for (const each of root.querySelectorAll("*")) {
      const inner = each.shadowRoot && find(each.shadowRoot);
      if (inner) {
        return inner;
      }
    }
    return null;
  };
  const head = find(document);
  if (!head) {
    return [`no #${id}`];
  }
  const shown = (el) => {
    const box = el.getBoundingClientRect();
    return box.width > 0 && box.height > 0 && getComputedStyle(el).visibility !== "hidden";
  };
  const faults = [];
  const name = head.querySelector(".nk-item-title > span:first-child");
  const pen = document.createElement("canvas").getContext("2d");
  pen.font = getComputedStyle(name).font;
  const words = name.textContent.split(/\\s+/).filter(Boolean);
  const longest = Math.max(0, ...words.map((word) => pen.measureText(word).width));
  const wide = name.getBoundingClientRect().width;
  if (wide + 1 < longest) {
    faults.push(`the name "${name.textContent}" is ${Math.round(wide)} px wide, its longest word ${Math.round(longest)} px`);
  }
  const text = [name, ...head.querySelectorAll(".nk-item-title > span:not(:first-child) > *"), head.querySelector(".nk-item-line")]
    .filter((el) => el && shown(el));
  const across = document.documentElement.clientWidth;
  for (const action of head.querySelectorAll(".nk-item-actions button, .nk-item-actions a")) {
    if (!shown(action)) {
      continue;
    }
    const box = action.getBoundingClientRect();
    const label = (action.getAttribute("aria-label") || action.textContent || action.className).trim();
    if (box.left < -0.5 || box.right > across + 0.5) {
      faults.push(`the action "${label}" leaves the window (${Math.round(box.left)} to ${Math.round(box.right)} of ${across} px)`);
    }
    for (const piece of text) {
      const other = piece.getBoundingClientRect();
      const x = Math.min(box.right, other.right) - Math.max(box.left, other.left);
      const y = Math.min(box.bottom, other.bottom) - Math.max(box.top, other.top);
      if (x > 1 && y > 1) {
        faults.push(`the action "${label}" covers "${piece.textContent.trim()}"`);
      }
    }
  }
  return faults;
}"""


@pytest.mark.parametrize("size", [PHONE, DESK])
@pytest.mark.parametrize("chosen", list(CHOSEN))
def test_a_chosen_item_keeps_its_name_readable_and_its_actions_beside_or_under_it(still_page, size, chosen):
  opened, expect = still_page
  route, prefix, shown = CHOSEN[chosen]
  page = opened(stand(), size, "light", NOW, route)
  page.locator(f"#{prefix}-split:not([data-loading])").wait_for()
  expect(page.locator(f"#{prefix}-name")).to_have_text(shown)
  expect(page.locator(f"#{prefix}-split")).to_have_attribute("data-pane", "item")
  head = f"{prefix}-head"
  try:
    page.wait_for_function(f"(id) => ({HEAD_FAULTS})(id).length === 0", arg=head, timeout=5000)
  except Exception:  # Playwright's TimeoutError: say what is wrong, read once more.
    found = page.evaluate(HEAD_FAULTS, head)
    pytest.fail(f"{chosen} at {size[0]}x{size[1]}:\n  " + "\n  ".join(found))


def test_a_chosen_member_s_detail_ends_with_room_for_the_fab_on_a_phone(still_page):
  """#3524: the item's pane ends with the room the shell keeps for its FAB, so the last thing of a detail scrolls above it."""
  opened, expect = still_page
  page = opened(stand(), PHONE, "light", NOW, "#/teams/members/bruno")
  page.locator("#teams:not([hidden]) #teams-split:not([data-loading])").wait_for()
  expect(page.locator("#teams-name")).to_have_text("bruno")
  expect(page.locator("#teams-split")).to_have_attribute("data-pane", "item")
  fab = page.locator("#shell-fab-zone .nk-fab")
  expect(fab).to_be_visible()
  pane = page.locator("#teams-split .nk-pane-item")
  pane.evaluate("(el) => { el.scrollTop = el.scrollHeight; }")
  last = pane.locator(":scope > *").last
  for _ in range(50):
    pane.evaluate("(el) => { el.scrollTop = el.scrollHeight; }")
    if last.bounding_box()["y"] + last.bounding_box()["height"] <= fab.bounding_box()["y"]:
      return
    page.wait_for_timeout(100)
  pytest.fail(f"the pane's last element ends at {last.bounding_box()}, under the FAB at {fab.bounding_box()}")


def test_a_chosen_invitation_s_command_glyph_and_close_share_the_last_row_on_a_phone(still_page):
  """#3531: Resend, Copy link and Revoke fill a row; the command glyph and the close follow on one row (the last), so the
  head has at most two rows of actions."""
  opened, expect = still_page
  route = CHOSEN["opened-team-invitation"][0]
  page = opened(stand(), PHONE, "light", NOW, route)
  page.locator("#teams-split:not([data-loading])").wait_for()
  expect(page.locator("#teams-name")).to_have_text("eli@example.com")
  expect(page.locator('#teams-head [data-act="cli"]')).to_be_visible()
  teams.until(page, """(() => {
    const top = (el) => el.getBoundingClientRect().top;
    const cli = document.querySelector('#teams-head [data-act="cli"]');
    const close = document.querySelector("#teams-close");
    const tops = new Set([...document.querySelectorAll("#teams-head .nk-item-actions button")]
      .filter((el) => el.getBoundingClientRect().height > 0).map((el) => Math.round(top(el))));
    return Math.abs(top(cli) - top(close)) <= 1 && tops.size <= 2;
  })()""")
