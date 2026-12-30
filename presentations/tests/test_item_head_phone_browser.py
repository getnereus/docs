"""A chosen item's head on a phone (#3396, a regression of #3259 and #3293) in the real portal (index.html, app.js, the
screens, kit.css, app.css) on the Organizations' stand-in API (test_organizations_browser.py): the controls (Open,
Make active, Resend, Revoke, the command and the close) are a command bar of their own under the header (#3800), so the
name keeps the width of its longest word, no control covers a chip, the name or its line, and none leaves the window. Chosen on the Organizations (one chosen, an opened one's Project and team), an opened Project's
sub-project, the Teams (the admin team with its chip) and an opened team's Invitations, at 390 x 844 and on the desktop.
The header is the kit's item-header (#3514, nds/components/item-header): on every screen that draws one (Organizations,
Projects and a Project's tabs, Teams, Settings) its bar's controls come in one order, and its close says where it goes: on
a phone a link over the title that names the list it returns to ("‹ All Projects"), beside a list the glyph and Close.
On a phone the facts fold, each screen remembering its own, and a compact header stays while an item scrolls whose name the top bar does not hold (#3776).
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
users = load("users_browser", HERE / "test_users_browser.py")
buckets = load("reef_storage_screen_form_browser", HERE / "test_reef_storage_screen_form_browser.py")
lists_page = buckets.lists_page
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



def places(chosen):
  """Each on a phone, and on a desktop where its list is beside it: the Projects are a table there, with no such header (#4695)."""
  return pytest.mark.parametrize("chosen, size", [(name, size) for name in chosen for size in (PHONE, DESK) if size == PHONE or chosen[name][1] != "projects"])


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
  for (const action of head.nextElementSibling.querySelectorAll("button")) {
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


@places(CHOSEN)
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
}

# The kinds of the command bar's shown controls (#3800), in their order on screen: the list's fold, the item's own actions,
# the destructive ones, the command, More, a pane button (Organizations' Hide details), the close.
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
  const kind = (el) => el.matches("[data-split-widen]") ? "fold" : el.matches("[data-split-close]") ? "close" : el.matches(".nk-item-more") ? "more"
    : el.closest(".nk-item-end") ? "pane" : el.dataset.act === "cli" ? "command" : el.hasAttribute("data-danger") ? "danger" : "action";
  return [...head.nextElementSibling.querySelectorAll("button")].filter(shown).map(kind);
}"""
RANK = {"fold": 0, "action": 1, "danger": 2, "command": 3, "more": 4, "pane": 5, "close": 6}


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


@places(HEADERS)
def test_a_chosen_item_s_actions_come_in_the_one_order_of_the_item_header(still_page, size, chosen):
  """#3800: the fold (beside a list), the item's actions, the destructive ones, the command, More, the close (beside a list)."""
  page, _, prefix = open_header(still_page, chosen, size)
  wanted = ["fold", "close"] if size == DESK else []
  check = f"""(id) => {{
    const kinds = ({ACTION_KINDS})(id);
    const rank = {RANK};
    return Boolean(kinds) && kinds.every((each, at) => !at || rank[kinds[at - 1]] <= rank[each])
      && JSON.stringify(kinds.filter((each) => each === "fold" || each === "close")) === JSON.stringify({wanted});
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


@pytest.mark.parametrize("chosen", [name for name in HEADERS if HEADERS[name][1] != "projects"])
def test_beside_a_list_the_close_is_the_glyph_and_the_word_close(still_page, chosen):
  """#3514: on a desktop the close says Close beside its glyph, last of the bar's controls; a click chooses nothing."""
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
}


def in_portuguese(page):
  """Chooses Portuguese: every screen draws again in place."""
  page.locator('[data-language="pt-BR"]').first.dispatch_event("click")


@pytest.mark.parametrize("chosen", list(PT))
def test_the_close_speaks_portuguese_in_the_screen_s_words(still_page, chosen):
  page, expect, prefix = open_header(still_page, chosen, PHONE)
  in_portuguese(page)
  expect(page.locator(f"#{prefix}-back")).to_have_text(PT[chosen])


def test_beside_a_list_the_close_says_fechar_in_portuguese(still_page):
  page, expect, prefix = open_header(still_page, "organization", DESK)
  in_portuguese(page)
  expect(page.locator(f"#{prefix}-close")).to_have_text("Fechar")


# #3776: an item gives its room to the content on a phone.
SMALL = (412, 640)
FOLDED = {"project": "Environments · Teams · Sub-projects", "organization": "Projects · Teams · Environments"}


@pytest.mark.parametrize("size", [PHONE, SMALL], ids=lambda size: str(size[0]))
@pytest.mark.parametrize("chosen", list(FOLDED))
def test_on_a_phone_the_facts_fold_and_each_screen_remembers_its_own(still_page, chosen, size):
  page, expect, prefix = open_header(still_page, chosen, size)
  toggle, facts = page.locator(f"#{prefix}-head .nk-facts-toggle"), page.locator(f"#{prefix}-facts")
  expect(toggle).to_have_text(f"Details{FOLDED[chosen]}")
  expect(toggle).to_have_attribute("aria-expanded", "false")
  expect(facts).to_be_hidden()
  toggle.click()
  expect(facts).to_be_visible()
  page.reload()
  expect(facts).to_be_visible()
  # Another screen keeps its own choice: still folded there.
  other = "organization" if chosen == "project" else "project"
  route, own, *_ = HEADERS[other]
  page.evaluate("(route) => { location.hash = route; }", route)
  expect(page.locator(f"#{own}-head .nk-facts-toggle")).to_have_attribute("aria-expanded", "false")
  # Folded again, it stays folded.
  page.evaluate("(route) => { location.hash = route; }", HEADERS[chosen][0])
  toggle.click()
  page.reload()
  expect(toggle).to_have_attribute("aria-expanded", "false")
  expect(facts).to_be_hidden()


def test_beside_a_list_the_facts_show_with_no_toggle(still_page):
  page, expect, prefix = open_header(still_page, "organization", DESK)
  expect(page.locator(f"#{prefix}-facts")).to_be_visible()
  expect(page.locator(f"#{prefix}-head .nk-facts-toggle")).to_be_hidden()


def test_an_item_with_no_facts_has_no_toggle(still_page):
  opened, expect = still_page
  page = opened(stand(), PHONE, "light", NOW, f"#/projects/open/{PAY}/environments")
  page.locator("#projects-rows [data-id]").first.click()
  expect(page.locator("#projects-head")).to_be_visible()
  expect(page.locator("#projects-facts > *")).to_have_count(0)
  expect(page.locator("#projects-head .nk-facts-toggle")).to_be_hidden()
  # The line under the name never touches the bar.
  teams.until(page, """document.querySelector("#projects-split .nk-item-bar").getBoundingClientRect().top
    - document.querySelector("#projects-item-line").getBoundingClientRect().bottom >= 12""")


# The compact header at the pane's top with the bar right under it, its arrow and name in sight, nothing past its edge.
COMPACT = """((prefix) => {
  const pane = document.querySelector(`#${prefix}-split .nk-pane-item`);
  const strip = pane.querySelector(".nk-item-compact > div");
  if (!strip) {
    return false;
  }
  const top = pane.getBoundingClientRect().top;
  const at = strip.getBoundingClientRect();
  const seen = (node) => { const box = node.getBoundingClientRect(); return strip.contains(document.elementFromPoint(box.left + box.width / 2, box.top + box.height / 2)); };
  const under = pane.querySelector(".nk-item-bar").getBoundingClientRect().top - at.bottom;
  return Math.abs(at.top - top) < 1 && Math.abs(under) < 1 && strip.scrollWidth <= strip.clientWidth && seen(strip.querySelector("button")) && seen(strip.querySelector("b"));
})("%s")"""


# An item opened inside another, whose name the top bar gives to the outer one, and its way back in Portuguese.
NESTED = {
  "opened-project-sub-project": "Todos os Subprojetos", "opened-organization-project": "Todos os Projetos",
  "opened-organization-admin-team": "Todos os Times", "opened-team-invitation": "Todos os Convites",
}


# An item the top bar names, on each screen that draws a header: its route, the screen's prefix, the name and its stand.
NAMED = {
  **{key: (*HEADERS[key][:3], stand) for key in ("project", "organization", "admin-team")},
  "user": ("#/users/dora-lima", "users", "dora-lima", users.users_stand),
  "environment": ("#/environments/shared-qa", "env", "shared-qa", stand),
}


def scrolled(page, prefix, to):
  page.locator(f"#{prefix}-split .nk-pane-item").evaluate("(pane, to) => { pane.scrollTop = to === 'end' ? pane.scrollHeight : 0; }", to)


@pytest.mark.parametrize("language", ["en", "pt"])
@pytest.mark.parametrize("size", [PHONE, SMALL], ids=lambda size: str(size[0]))
@pytest.mark.parametrize("chosen", list(NESTED))
def test_on_a_phone_a_scrolled_item_keeps_the_way_back_and_its_name(still_page, chosen, size, language):
  page, expect, prefix = open_header(still_page, chosen, size)
  back = HEADERS[chosen][3]
  if language == "pt":
    in_portuguese(page)
    back = NESTED[chosen]
  expect(page.locator(f"#{prefix}-back")).to_have_text(f"‹ {back}")
  compact = page.locator(f"#{prefix}-split .nk-item-compact")
  expect(compact).to_have_count(0)
  # Room to scroll whatever the stand's item holds.
  page.locator(f"#{prefix}-main").evaluate("(node) => { node.style.minHeight = '1200px'; }")
  scrolled(page, prefix, "end")
  expect(compact.locator("b")).to_have_text(HEADERS[chosen][2])
  expect(compact.get_by_role("button")).to_have_accessible_name(back)
  teams.until(page, COMPACT % prefix)
  # One way back at a time for the keyboard and a reader: the link scrolled away is out until the top.
  expect(page.locator(f"#{prefix}-back")).to_have_attribute("tabindex", "-1")
  expect(page.locator(f"#{prefix}-back")).to_have_attribute("aria-hidden", "true")
  # At the top the whole header is back, and the focus of the arrow goes to the link it stands for.
  compact.get_by_role("button").focus()
  scrolled(page, prefix, "top")
  expect(compact).to_have_count(0)
  expect(page.locator(f"#{prefix}-back")).to_be_focused()
  expect(page.locator(f"#{prefix}-back")).not_to_have_attribute("aria-hidden", "true")
  expect(page.locator(f"#{prefix}-back")).to_have_js_property("tabIndex", 0)
  expect(page.locator(f"#{prefix}-name")).to_be_in_viewport()
  # The link held the focus as it scrolled away: the arrow takes it, and Tab goes on from there, never to the hidden link.
  scrolled(page, prefix, "end")
  expect(compact.get_by_role("button")).to_be_focused()
  page.keyboard.press("Tab")
  # What takes it may scroll the pane back, and then the compact header is gone.
  expect(page.locator(f"#{prefix}-split .nk-pane-item :focus:not(.nk-item-compact *, #{prefix}-back)")).to_be_in_viewport()
  # The arrow returns to the list.
  scrolled(page, prefix, "end")
  compact.get_by_role("button").click()
  expect(page.locator(f"#{prefix}-split")).to_have_attribute("data-pane", "list")


@pytest.mark.parametrize("size, focused", [((1280, 800), "close"), ((844, 390), "close"), ((390, 2400), "back")], ids=["widened", "turned", "taller"])
def test_a_window_that_grows_keeps_the_focus_of_the_compact_header_s_arrow(still_page, size, focused):
  """Beside a list the link over the title is not drawn, so the bar's Close takes the focus, never the page's body."""
  page, expect, prefix = open_header(still_page, "opened-organization-project", PHONE)
  page.locator(f"#{prefix}-main").evaluate("(node) => { node.style.minHeight = '1200px'; }")
  page.locator(f"#{prefix}-back").focus()
  scrolled(page, prefix, "end")
  compact = page.locator(f"#{prefix}-split .nk-item-compact")
  expect(compact.get_by_role("button")).to_be_focused()
  page.set_viewport_size({"width": size[0], "height": size[1]})
  expect(compact).to_have_count(0)
  expect(page.locator(f"#{prefix}-{focused}")).to_be_focused()


@pytest.mark.parametrize("chosen, size", [pytest.param(name, size, id=f"{name}-{size[0]}") for name in NAMED for size in (PHONE, SMALL, DESK)
                                          if size != DESK or name != "project"])
def test_an_item_the_top_bar_names_has_no_compact_header(still_page, chosen, size):
  opened, expect = still_page
  route, prefix, shown, made = NAMED[chosen]
  page = opened(made(), size, "light", NOW, route)
  page.locator(f"#{prefix}-split:not([data-loading])").wait_for()
  expect(page.locator(f"#{prefix}-name")).to_have_text(shown)
  expect(page.locator("#app-title")).to_have_text(shown)
  # Room to scroll whatever the stand's item holds.
  page.locator(f"#{prefix}-split .nk-pane-item").evaluate("(pane) => { pane.append(document.createElement('div')); pane.lastChild.style.height = '1600px'; }")
  scrolled(page, prefix, "end")
  teams.until(page, f"""(() => {{
    const pane = document.querySelector("#{prefix}-split .nk-pane-item");
    const [top, bar] = [pane.getBoundingClientRect().top, pane.querySelector(".nk-item-bar")];
    // An item with no action (a setting) draws no bar on a phone.
    return pane.querySelector(".nk-item-title").getBoundingClientRect().bottom <= top && (bar.hasAttribute("data-empty") || Math.abs(bar.getBoundingClientRect().top - top) < 1);
  }})()""")
  expect(page.locator(f"#{prefix}-split .nk-item-compact")).to_have_count(0)


def test_a_reef_s_item_has_no_compact_header(lists_page):
  """A Reef's screen, whose header is in a shadow root: the top bar names its item too."""
  opened, expect = lists_page
  page, _ = buckets.opened_at(opened, PHONE, "buckets/trail")
  pane = page.locator(f"{buckets.SCREEN_AT} .nk-pane-item")
  expect(page.locator("#app-title")).to_have_text("trail")
  expect(pane.locator(".nk-item-title > span").first).to_have_text("trail")
  pane.locator(":scope > *").last.evaluate("(node) => { node.style.minHeight = '1600px'; }")
  pane.evaluate("(node) => { node.scrollTop = node.scrollHeight; }")
  # The bar comes to the pane's top, so the header's title is out of sight.
  expect(pane.locator(".nk-item-title")).not_to_be_in_viewport()
  expect(pane.locator(".nk-item-compact")).to_have_count(0)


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
  """#3514: the item-header entry's page draws the link "‹ All Registries" on one pane and Close beside a list, whose
  controls are test_item_bar_browser.py's; the command-button entry's page draws the compact glyph and the labelled button."""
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
    expect(phone.locator(".nk-item-back")).to_have_text("‹ All Registries")
    expect(phone.locator(".nk-item-close")).to_be_hidden()
    desk = page.locator('[data-nds-state="beside-a-list"]')
    expect(desk.locator(".nk-item-back")).to_be_hidden()
    expect(desk.locator(".nk-item-close")).to_have_text("Close")
    page.goto(f"{nds_url}/command-button/index.html?theme=light")
    expect(page.locator('[data-nds-state="compact"]')).to_have_attribute("aria-label", "Show CLI command")
    expect(page.locator('[data-nds-state="labelled"]')).to_have_text("Show CLI command")
    # With a YAML (#3409): both buttons, and the modal's two views.
    expect(page.locator('[data-nds-state="with-yaml"] button')).to_have_text(["Show YAML", "Show CLI command"])
    page.locator('[data-nds-state="with-yaml"] [data-act="yaml"]').click()
    expect(page.locator(".nk-cli .nk-cli-title")).to_have_text("staging as code")
    browser.close()
  assert errors == []
