"""A chosen item's head on a phone (#3396, a regression of #3259 and #3293) in the real portal (index.html, app.js, the
screens, kit.css, app.css) on the Organizations' stand-in API (test_organizations_browser.py): the head's actions (Open,
Make active, Resend, Revoke, the command and the close button) go to a line of their own under the name when they do not
fit beside it, so the name keeps the width of its longest word, no action covers a chip, the name or its line, and none
leaves the window. Chosen on the Organizations (one chosen, an opened one's Project and team), an opened Project's
sub-project, the Teams (the admin team with its chip) and an opened team's Invitations, at 390 x 844 and on the desktop.
The header is the kit's item-header (#3514, nds/components/item-header): on every screen that draws one
(Organizations, Projects and a Project's tabs, Teams, Settings) its actions come in one order (primary, secondary, the
command, the menu, then whole width and close), and its close says where it goes: on a phone a link over the title that
names the list it returns to ("‹ All Projects"), beside a list the glyph and the word Close.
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


NARROW_TWO = (860, 900)


def test_a_chosen_invitation_s_command_glyph_ends_its_last_row_on_a_phone(still_page):
  """#3531, with the close of #3514 over the title on a phone: Resend, Copy link and Revoke fill a row, the command
  glyph ends the last one, so the head has at most two rows of actions and its close is the link over the title."""
  opened, expect = still_page
  route = CHOSEN["opened-team-invitation"][0]
  page = opened(stand(), PHONE, "light", NOW, route)
  page.locator("#teams-split:not([data-loading])").wait_for()
  expect(page.locator("#teams-name")).to_have_text("eli@example.com")
  expect(page.locator('#teams-head [data-act="cli"]')).to_be_visible()
  expect(page.locator("#teams-back")).to_be_visible()
  teams.until(page, """(() => {
    const top = (el) => el.getBoundingClientRect().top;
    const shown = [...document.querySelectorAll("#teams-head .nk-item-actions button")].filter((el) => el.getBoundingClientRect().height > 0);
    const cli = document.querySelector('#teams-head [data-act="cli"]');
    const tops = new Set(shown.map((el) => Math.round(top(el))));
    return shown[shown.length - 1] === cli && Math.round(top(cli)) === Math.max(...tops) && tops.size <= 2;
  })()""")


def test_a_chosen_invitation_s_command_glyph_shares_the_close_s_row_in_two_narrow_panes(still_page):
  """#3531 beside a list too narrow for one row (860 px): Resend, Copy link and Revoke fill a row, the command glyph,
  whole width and Close share the last one, so the head has at most two rows of actions."""
  opened, expect = still_page
  route = CHOSEN["opened-team-invitation"][0]
  page = opened(stand(), NARROW_TWO, "light", NOW, route)
  page.locator("#teams-split:not([data-loading])").wait_for()
  expect(page.locator("#teams-split")).to_have_attribute("data-panes", "two")
  expect(page.locator("#teams-name")).to_have_text("eli@example.com")
  expect(page.locator("#teams-close")).to_be_visible()
  teams.until(page, """(() => {
    const top = (el) => Math.round(el.getBoundingClientRect().top);
    const shown = [...document.querySelectorAll("#teams-head .nk-item-actions button")].filter((el) => el.getBoundingClientRect().height > 0);
    const cli = document.querySelector('#teams-head [data-act="cli"]');
    const close = document.querySelector("#teams-close");
    return Math.abs(top(cli) - top(close)) <= 4 && new Set(shown.map(top)).size <= 2;
  })()""")


@pytest.mark.parametrize("chosen", ["opened-team-invitation", "opened-organization-project"])
@pytest.mark.parametrize("width", [860, 940])
def test_the_rule_before_whole_width_never_hangs_at_the_start_of_a_line(still_page, chosen, width):
  """#3514: the rule that separates whole width and close shows only after another action on its line (the mockup drops
  it when the header stacks, .ih.stack .ih-std)."""
  opened, expect = still_page
  route, prefix, shown = CHOSEN[chosen]
  page = opened(stand(), (width, 900), "light", NOW, route)
  page.locator(f"#{prefix}-split:not([data-loading])").wait_for()
  expect(page.locator(f"#{prefix}-name")).to_have_text(shown)
  expect(page.locator(f"#{prefix}-close")).to_be_visible()
  teams.until(page, f"""(() => {{
    const end = document.querySelector("#{prefix}-head .nk-item-end");
    const box = end.getBoundingClientRect();
    const before = [...document.querySelectorAll("#{prefix}-head .nk-item-actions button")]
      .filter((el) => !end.contains(el) && el.getBoundingClientRect().height > 0)
      .some((el) => Math.abs(el.getBoundingClientRect().top - box.top) < box.height && el.getBoundingClientRect().right <= box.left);
    return before || getComputedStyle(end).borderLeftWidth === "0px";
  }})()""")


# Watches the end group of a head: each flip of data-line-start, and each error the page reports (a ResizeObserver loop
# says "ResizeObserver loop completed with undelivered notifications").
WATCH_RULE = """(id) => {
  const end = document.querySelector("#" + id + " .nk-item-end");
  window.__flips = 0;
  window.__errors = [];
  new MutationObserver((changes) => { window.__flips += changes.length; }).observe(end, { attributes: true, attributeFilter: ["data-line-start"] });
  window.addEventListener("error", (event) => window.__errors.push(String(event.message)));
}"""
# What the rule does after a resize settled: its flips since the last read, the page's errors, and whether the attribute
# says what the layout shows (the end at the start of its line).
READ_RULE = """(id) => {
  const head = document.querySelector("#" + id);
  const end = head.querySelector(".nk-item-end");
  const flips = window.__flips;
  window.__flips = 0;
  const starts = end.getBoundingClientRect().left - head.querySelector(".nk-item-actions").getBoundingClientRect().left < 1;
  return { flips, errors: window.__errors.splice(0), said: end.hasAttribute("data-line-start"), starts };
}"""


@pytest.mark.parametrize("chosen,band", [("opened-team-invitation", range(985, 1006)), ("opened-organization-project", range(942, 963))])
def test_the_rule_settles_at_every_width_where_the_end_wraps(still_page, chosen, band):
  """#3514: the rule before whole width never changes the end's width, so dropping it never moves the end back up: across
  the widths where the end wraps, 1 px at a time, the attribute settles (no flip once drawn) and no ResizeObserver loop."""
  opened, expect = still_page
  route, prefix, shown = CHOSEN[chosen]
  errors = []
  page = opened(stand(), (band.stop, 900), "light", NOW, route)
  page.on("console", lambda message: errors.append(message.text) if "ResizeObserver" in message.text else None)
  page.locator(f"#{prefix}-split:not([data-loading])").wait_for()
  expect(page.locator(f"#{prefix}-name")).to_have_text(shown)
  expect(page.locator(f"#{prefix}-close")).to_be_visible()
  page.evaluate(WATCH_RULE, f"{prefix}-head")
  unsettled = []
  for width in reversed(band):
    page.set_viewport_size({"width": width, "height": 900})
    page.wait_for_timeout(150)
    page.evaluate(READ_RULE, f"{prefix}-head")  # the flips of the resize itself
    page.wait_for_timeout(150)
    found = page.evaluate(READ_RULE, f"{prefix}-head")
    if found["flips"] or found["errors"] or found["said"] != found["starts"]:
      unsettled.append((width, found))
  assert unsettled == [] and errors == [], f"{chosen}: {unsettled[:5]} {errors[:3]}"


# Each chosen item of a screen that builds its header from the kit's item-header (#3514): its route, the screen's
# prefix (#<prefix>-split, -head, -name, -back and -close), the name it shows (None: not asserted) and the list its
# phone's close returns to, in English.
HEADERS = {
  "organization": (CHOSEN["organization"][0], "org", "example", "All Organizations"),
  "opened-organization-project": (CHOSEN["opened-organization-project"][0], "org", "payments", "All Projects"),
  "opened-organization-admin-team": (CHOSEN["opened-organization-admin-team"][0], "org", "administrators", "All Teams"),
  "project": (f"#/projects/projects/{PAY}", "projects", "payments", "All Projects"),
  "opened-project-sub-project": (CHOSEN["opened-project-sub-project"][0], "projects", "payments-api", "All Sub-projects"),
  "admin-team": (CHOSEN["admin-team"][0], "teams", "administrators", "All Teams"),
  "opened-team-invitation": (CHOSEN["opened-team-invitation"][0], "teams", "eli@example.com", "All Invitations"),
  "setting": ("#/settings/general/theme", "set", None, "All Settings"),
}

# The kinds of the head's shown actions, in their order on screen: primary (filled), secondary (outlined or an icon of
# the item's own), command (the CLI glyph), menu (the kit's ⋮), then the separated end: pane, widen and close.
ACTION_KINDS = """(id) => {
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
    return null;
  }
  const shown = (el) => {
    const box = el.getBoundingClientRect();
    return box.width > 0 && box.height > 0 && getComputedStyle(el).visibility !== "hidden";
  };
  const kind = (el) => el.closest(".nk-item-end")
    ? (el.matches("[data-split-close]") ? "close" : el.matches("[data-split-widen]") ? "widen" : "pane")
    : el.dataset.act === "cli" ? "command"
    : el.getAttribute("aria-haspopup") === "menu" ? "menu"
    : el.dataset.variant === "filled" ? "primary"
    : "secondary";
  return [...head.querySelectorAll(".nk-item-actions button")].filter(shown).map(kind);
}"""
RANK = {"primary": 0, "secondary": 1, "command": 2, "menu": 3, "pane": 4, "widen": 5, "close": 6}


def open_header(still_page, chosen, size):
  opened, expect = still_page
  route, prefix, shown, _ = HEADERS[chosen]
  page = opened(stand(), size, "light", NOW, route)
  page.locator(f"#{prefix}-split:not([data-loading])").wait_for()
  if shown:
    expect(page.locator(f"#{prefix}-name")).to_have_text(shown)
  expect(page.locator(f"#{prefix}-split")).to_have_attribute("data-pane", "item")
  expect(page.locator(f"#{prefix}-head")).to_be_visible()
  return page, expect, prefix


@pytest.mark.parametrize("size", [PHONE, DESK])
@pytest.mark.parametrize("chosen", list(HEADERS))
def test_a_chosen_item_s_actions_come_in_the_one_order_of_the_item_header(still_page, size, chosen):
  """#3514: primary, secondary, the command, the menu, then (beside a list) whole width and close, the close last."""
  page, _, prefix = open_header(still_page, chosen, size)
  wanted = ["widen", "close"] if size == DESK else []
  check = f"""(id) => {{
    const kinds = ({ACTION_KINDS})(id);
    const rank = {RANK};
    return Boolean(kinds) && kinds.every((each, at) => !at || rank[kinds[at - 1]] <= rank[each])
      && JSON.stringify(kinds.filter((each) => each === "widen" || each === "close")) === JSON.stringify({wanted});
  }}"""
  try:
    page.wait_for_function(check, arg=f"{prefix}-head", timeout=5000)
  except Exception:  # Playwright's TimeoutError: say what is drawn, read once more.
    pytest.fail(f"{chosen} at {size[0]}x{size[1]}: the actions come as {page.evaluate(ACTION_KINDS, f'{prefix}-head')}")


@pytest.mark.parametrize("chosen", list(HEADERS))
def test_on_a_phone_the_close_is_a_link_over_the_title_that_names_the_list_it_returns_to(still_page, chosen):
  """#3514 (owner, 2026-12-19): "‹ All Projects", never the bare ✕; a tap returns to the list."""
  page, expect, prefix = open_header(still_page, chosen, PHONE)
  back = page.locator(f"#{prefix}-back")
  expect(back).to_be_visible()
  expect(back).to_have_text(f"‹ {HEADERS[chosen][3]}")
  # The ‹ is drawn, never read: the link's accessible name is the list's alone.
  expect(back).to_have_accessible_name(HEADERS[chosen][3])
  expect(page.locator(f"#{prefix}-close")).to_be_hidden()
  # Over the title: the link's bottom above the name's top.
  name = page.locator(f"#{prefix}-head .nk-item-title")
  expect(name).to_be_visible()
  teams.until(page, f"""(() => {{
    const all = (root) => [root, ...[...root.querySelectorAll("*")].filter((el) => el.shadowRoot).flatMap((el) => all(el.shadowRoot))];
    const pick = (selector) => all(document).map((root) => root.querySelector(selector)).find(Boolean);
    return pick("#{prefix}-back").getBoundingClientRect().bottom <= pick("#{prefix}-head .nk-item-title").getBoundingClientRect().top + 1;
  }})()""")
  back.click()
  expect(page.locator(f"#{prefix}-split")).to_have_attribute("data-pane", "list")


@pytest.mark.parametrize("chosen", list(HEADERS))
def test_beside_a_list_the_close_is_the_glyph_and_the_word_close(still_page, chosen):
  """#3514: on a desktop the close says Close beside its glyph, last of the head's actions; a click chooses nothing."""
  page, expect, prefix = open_header(still_page, chosen, DESK)
  close = page.locator(f"#{prefix}-close")
  expect(close).to_be_visible()
  expect(close).to_have_text("Close")
  expect(close.locator("svg")).to_have_count(1)
  expect(page.locator(f"#{prefix}-back")).to_be_hidden()
  close.click()
  expect(page.locator(f"#{prefix}-head")).to_be_hidden()


# The same in Portuguese, in each screen's own words.
PT = {
  "organization": "‹ Todas as Organizações",
  "project": "‹ Todos os Projetos",
  "admin-team": "‹ Todos os Times",
  "setting": "‹ Todas as Configurações",
}


def in_portuguese(page, prefix):
  """Chooses Portuguese and loads the page again: the language is kept, and every screen draws in it from the start
  (Projects and Teams draw again on a new language only at their next draw)."""
  page.locator('[data-language="pt-BR"]').first.dispatch_event("click")
  page.reload()
  page.locator(f"#{prefix}-split:not([data-loading])").wait_for()


@pytest.mark.parametrize("chosen", list(PT))
def test_the_close_speaks_portuguese_in_the_screen_s_words(still_page, chosen):
  page, expect, prefix = open_header(still_page, chosen, PHONE)
  in_portuguese(page, prefix)
  expect(page.locator(f"#{prefix}-back")).to_have_text(PT[chosen])


def test_beside_a_list_the_close_says_fechar_in_portuguese(still_page):
  page, expect, prefix = open_header(still_page, "project", DESK)
  in_portuguese(page, prefix)
  expect(page.locator(f"#{prefix}-close")).to_have_text("Fechar")


@pytest.fixture
def nds_url():
  import functools
  import http.server
  import threading
  handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(HERE.parents[2]))
  handler.log_message = lambda *_: None
  server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
  threading.Thread(target=server.serve_forever, daemon=True).start()
  yield f"http://127.0.0.1:{server.server_address[1]}/nds/components"
  server.shutdown()


def test_the_nds_pages_draw_the_header_on_one_pane_and_beside_a_list_and_both_command_buttons(nds_url):
  """#3514: the item-header entry's page draws the link "‹ All Environments" on one pane and Close beside a list, the
  actions in the one order; the command-button entry's page draws the compact glyph and the labelled button."""
  pytest.importorskip("playwright")
  from playwright import sync_api
  expect = sync_api.expect
  errors = []
  with sync_api.sync_playwright() as playwright:
    browser = org.navigation.chromium(playwright)
    page = browser.new_page(viewport={"width": DESK[0], "height": DESK[1]})
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(f"{nds_url}/item-header/index.html?theme=light")
    phone = page.locator('[data-nds-state="one-pane"]')
    expect(phone.locator(".nk-item-back")).to_have_text("‹ All Environments")
    expect(phone.locator(".nk-item-close")).to_be_hidden()
    desk = page.locator('[data-nds-state="beside-a-list"]')
    expect(desk.locator(".nk-item-back")).to_be_hidden()
    expect(desk.locator(".nk-item-close")).to_have_text("Close")
    expect(desk.locator(".nk-item-actions button:visible")).to_have_count(5)
    expect(desk.locator(".nk-item-actions button:visible").last).to_have_text("Close")
    expect(desk.locator(".nk-item-own > *")).to_have_count(3)
    expect(desk.locator(".nk-item-own > *").nth(2)).to_have_attribute("data-act", "cli")
    page.goto(f"{nds_url}/command-button/index.html?theme=light")
    expect(page.locator('[data-nds-state="compact"]')).to_have_attribute("aria-label", "Show CLI command")
    expect(page.locator('[data-nds-state="labelled"]')).to_have_text("Show CLI command")
    # With a YAML (#3409): both buttons, and the modal's two views.
    expect(page.locator('[data-nds-state="with-yaml"] button')).to_have_text(["Show YAML", "Show CLI command"])
    page.locator('[data-nds-state="with-yaml"] [data-act="yaml"]').click()
    expect(page.locator(".nk-cli .nk-cli-title")).to_have_text("staging as code")
    browser.close()
  assert errors == []
