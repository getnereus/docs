"""The NDS's refresh (#3510, nds/components/refresh, nds/guidelines/refresh-and-live) in the real portal, on the Teams and
the Projects screens' stand-in API, an opened Organization and the Environments (#3511): the line the shell draws over the list, and over an item alone, says when the data was
read; the control reads it again with the list still readable and tappable (aria-busy on the control, never data-loading on
the frame); a redraw keeps the row swiped open, the item chosen, the scroll and the focus, and waits for a finger that
holds a row; a read that fails keeps the data, says so with Retry and never moves the time; offline says so; and on a
phone a pull from the top calls the same read, never on a swipe, a short pull, a scrolled list or under a sheet. Skips
when there is no browser."""
import pathlib
import re
import threading

import table_filter
import pytest

HERE = pathlib.Path(__file__).resolve().parent


def load(name, path):
  import importlib.machinery
  import importlib.util
  loader = importlib.machinery.SourceFileLoader(name, str(path))
  module = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
  loader.exec_module(module)
  return module


rows = load("list_row_browser", HERE / "test_list_row_browser.py")
teams = rows.teams
projects = load("projects_browser", HERE / "test_projects_browser.py")
still_page = teams.still_page
Stand, PHONE, DESK, ORG, PAYMENTS = teams.Stand, teams.PHONE, teams.DESK, teams.ORG, teams.PAYMENTS
org = teams.org
# org: an opened Organization's Projects (#3511), its elements' ids start with org.
SCREENS = ["teams", "projects", "org"]
OPENED = {"teams": teams.opened_on, "projects": projects.opened_on, "org": org.opened_on}
READ = {"teams": "/v1/teams/teams", "projects": "/v1/tenancy/projects", "org": "/v1/tenancy/projects"}
BROKEN = (503, {"error": {"code": "Unavailable", "message": "try later"}})
LIST = "#{0}-list > .nk-refresh"
ITEM = "#{0}-one > .nk-refresh"
CONTROL = ' [data-act="refresh"]'
MARK = ".nk-refresh-pull"
UPDATED = re.compile(r"^Updated \d\d:\d\d [AP]M$")


def held(stand, path):
  """Holds the next read of path until the event is set."""
  gate = threading.Event()
  stand.once[("GET", path)] = [gate, 1]
  return gate


def reads(stand, path):
  return sum(1 for method, asked, _ in stand.requests if method == "GET" and asked.partition("?")[0] == path)


def reads_are(page, stand, path, wanted):
  for _ in range(100):
    if reads(stand, path) == wanted:
      break
    page.wait_for_timeout(50)
  assert reads(stand, path) == wanted


def more(screen, name):
  """A team or a Project of the Organization the stand did not have."""
  where = {"kind": "Organization", "id": ORG}
  return {"metadata": {"name": f"new-{name}"}, "spec": {"name": name, "owner" if screen == "teams" else "parent": where}}


def later(page, stand, screen, name="zebra"):
  """Another person's change and a clock ten minutes on: what the next read brings."""
  page.clock.set_fixed_time("2026-12-12T12:10:00Z")
  (stand.teams if screen == "teams" else stand.projects).append(more(screen, name))


def finger(page):
  """A finger on the page: (type, x, y)."""
  cdp = page.context.new_cdp_session(page)

  def touch(kind, x=None, y=None):
    cdp.send("Input.dispatchTouchEvent", {"type": kind, "touchPoints": [] if x is None else [{"x": x, "y": y}]})
  return touch


def drag(touch, x, y, dx, dy, release=True):
  touch("touchStart", x, y)
  for step in range(1, 11):
    touch("touchMove", x + dx * step / 10, y + dy * step / 10)
  if release:
    touch("touchEnd")


@pytest.mark.parametrize("size", [PHONE, DESK])
@pytest.mark.parametrize("screen", SCREENS)
def test_the_control_reads_again_while_the_list_stays_readable_and_the_line_moves_its_time(still_page, screen, size):
  opened, expect = still_page
  stand = Stand()
  page = OPENED[screen](opened, stand, size)
  line, frame = page.locator(LIST.format(screen)), page.locator(f"#{screen}-split")
  # On a desktop a list that is a table has no line (#4911): the control is the top bar's and the time the status line's.
  barred = screen == "projects" and size == DESK
  words = page.locator("#shell-updated") if barred else line.locator(".nk-refresh-text")
  updated = re.compile(r"^updated \d\d:\d\d [AP]M$") if barred else UPDATED
  if barred:
    expect(line).to_be_hidden()
  else:
    expect(line).to_have_attribute("data-state", "manual")
  expect(words).to_have_text(updated)
  before = words.text_content()
  # One place: the shell's status bar says nothing beside it, and the item's own line shows only without its list.
  expect(page.locator("#shell-live")).to_be_hidden()
  expect(page.locator(ITEM.format(screen))).to_be_hidden()
  shown = page.locator(f"#{screen}-rows [data-kind]").count()
  later(page, stand, screen)
  gate = held(stand, READ[screen])
  control = page.locator('#app-item [data-act="refresh"]') if barred else line.locator(CONTROL)
  expect(control).to_have_attribute("aria-label", "Refresh")
  control.click()
  expect(control).to_have_attribute("aria-busy", "true")
  if barred:
    expect(control).to_have_attribute("aria-label", "Refreshing")
  else:
    expect(words).to_have_text("Updating…")
  expect(frame).not_to_have_attribute("data-loading", "")
  expect(page.locator(f"#{screen}-rows [data-kind]")).to_have_count(shown)
  # A second press is the read in flight; the filter works meanwhile.
  control.click()
  # On a desktop the Projects are a table, with its filter in its strip (#4887).
  table = page.locator(f"#{screen}-rows .nk-data-table")
  if screen == "projects" and size == DESK:
    field = table_filter.field(table)
  else:
    field = page.locator(f"#{screen}-filter")
  field.fill("zebra")
  expect(page.locator(f"#{screen}-rows .nk-pane-none, #{screen}-rows .nk-data-table-none")).to_be_visible()
  field.fill("")
  asked = reads(stand, READ[screen])
  gate.set()
  expect(page.locator(f"#{screen}-rows [data-kind]")).to_have_count(shown + 1)
  expect(control).to_have_attribute("aria-busy", "false")
  expect(words).to_have_text(updated)
  expect(words).not_to_have_text(before)
  assert reads(stand, READ[screen]) == asked


@pytest.mark.parametrize("screen", SCREENS)
def test_a_read_that_fails_keeps_the_list_and_the_old_time_says_so_and_retry_reads_again(still_page, screen):
  opened, expect = still_page
  stand = Stand()
  page = OPENED[screen](opened, stand, PHONE)
  line = page.locator(LIST.format(screen))
  words = line.locator(".nk-refresh-text")
  expect(words).to_have_text(UPDATED)
  time = words.text_content().removeprefix("Updated ")
  shown = page.locator(f"#{screen}-rows [data-kind]").count()
  later(page, stand, screen)
  stand.reads[READ[screen]] = BROKEN
  line.locator(CONTROL).click()
  expect(line).to_have_attribute("data-state", "failed")
  expect(words).to_have_text(f"Could not update · last read {time}")
  expect(page.locator(f"#{screen}-rows [data-kind]")).to_have_count(shown)
  expect(page.locator(f"#{screen}-list-notice")).to_be_hidden()
  stand.reads.pop(READ[screen])
  retry = line.locator('[data-act="retry"]')
  expect(retry).to_have_text("Retry")
  retry.focus()
  page.keyboard.press("Enter")
  expect(words).to_have_text(UPDATED)
  expect(page.locator(f"#{screen}-rows [data-kind]")).to_have_count(shown + 1)
  expect(retry).to_be_hidden()
  # Retry gave the focus to the control when it went.
  expect(line.locator(CONTROL)).to_be_focused()


REFUSED = (403, {"error": {"code": "Forbidden", "message": "you may not list these"}})
OTHER = {"teams": "/v1/tenancy/projects", "projects": "/v1/teams/teams", "org": "/v1/teams/teams"}


# Each sentence the line says from now on, in data-was; one recorder at a time.
RECORD = """(node) => {
  node.recorder?.disconnect();
  node.dataset.was = '';
  node.recorder = new MutationObserver(() => { node.dataset.was += node.textContent + '|'; });
  node.recorder.observe(node, { childList: true });
}"""


def read_again(expect, line, act, state):
  """Presses a button of the line and waits for its read to end."""
  text = line.locator(".nk-refresh-text")
  text.evaluate(RECORD)
  line.locator(f'[data-act="{act}"]').click()
  # The portal draws the line again every 10 s: a clock the test moved on may say "Updated 12:00 PM" before the press.
  expect(text).to_have_attribute("data-was", re.compile(r"(^|\|)Updating…\|.+\|$"))
  expect(line).to_have_attribute("data-state", state)


@pytest.mark.parametrize("screen", SCREENS)
@pytest.mark.parametrize("which", [READ, OTHER])
def test_a_first_read_that_fails_twice_still_says_why_the_list_is_empty(still_page, screen, which):
  """Either of the two reads the list needs: Retry that fails too never turns the failure into "there are none"."""
  opened, expect = still_page
  stand = Stand()
  stand.reads[which[screen]] = BROKEN
  page = OPENED[screen](opened, stand, PHONE)
  line, notice = page.locator(LIST.format(screen)), page.locator(f"#{screen}-list-notice")
  expect(line).to_have_attribute("data-state", "failed")
  expect(line.locator(".nk-refresh-text")).to_have_text("Could not read")
  expect(notice).to_have_text(re.compile("try later"))
  read_again(expect, line, "retry", "failed")
  expect(notice).to_be_visible()
  expect(notice).to_have_text(re.compile("try later"))
  stand.reads.pop(which[screen])
  read_again(expect, line, "retry", "manual")
  expect(notice).to_be_hidden()
  expect(page.locator(f"#{screen}-rows [data-kind]").first).to_be_visible()


@pytest.mark.parametrize("screen", SCREENS)
def test_a_refusal_is_an_answer_with_its_time_and_a_lost_read_after_it_keeps_it(still_page, screen):
  opened, expect = still_page
  stand = Stand()
  stand.reads[READ[screen]] = REFUSED
  page = OPENED[screen](opened, stand, PHONE)
  line, notice = page.locator(LIST.format(screen)), page.locator(f"#{screen}-list-notice")
  words = line.locator(".nk-refresh-text")
  expect(line).to_have_attribute("data-state", "manual")
  expect(words).to_have_text("Updated 12:00 PM")
  expect(line.locator('[data-act="retry"]')).to_be_hidden()
  expect(notice).to_have_text(re.compile("you may not list these"))
  page.clock.set_fixed_time("2026-12-12T12:10:00Z")
  read_again(expect, line, "refresh", "manual")
  expect(words).to_have_text("Updated 12:10 PM")
  stand.reads[READ[screen]] = BROKEN
  read_again(expect, line, "refresh", "failed")
  expect(words).to_have_text("Could not update · last read 12:10 PM")
  expect(notice).to_be_visible()
  expect(notice).to_have_text(re.compile("you may not list these"))


@pytest.mark.parametrize("screen", SCREENS)
def test_an_answer_that_is_not_the_api_s_is_a_failed_read_and_keeps_the_list(still_page, screen):
  """A 200 with no object in it, as a proxy's page: the list stays, and so does its time."""
  opened, expect = still_page
  stand = Stand()
  page = OPENED[screen](opened, stand, PHONE)
  line = page.locator(LIST.format(screen))
  expect(line).to_have_attribute("data-state", "manual")
  shown = page.locator(f"#{screen}-rows [data-kind]").count()
  stand.reads["/v1/tenancy/projects"] = (200, None)
  read_again(expect, line, "refresh", "failed")
  expect(page.locator(f"#{screen}-rows [data-kind]")).to_have_count(shown)
  stand.reads.pop("/v1/tenancy/projects")
  read_again(expect, line, "retry", "manual")
  expect(page.locator(f"#{screen}-rows [data-kind]")).to_have_count(shown)


@pytest.mark.parametrize("screen", SCREENS)
def test_a_read_that_throws_never_leaves_the_line_on_updating(still_page, screen):
  """What was read cannot be drawn: the line says it failed with the old time, and Retry reads."""
  opened, expect = still_page
  stand = Stand()
  page = OPENED[screen](opened, stand, PHONE)
  line = page.locator(LIST.format(screen))
  expect(line).to_have_attribute("data-state", "manual")
  page.clock.set_fixed_time("2026-12-12T12:10:00Z")
  page.evaluate("""() => {
    // The screen throws it on, to the console: expected here, so it is no error of the page.
    window.addEventListener("unhandledrejection", (event) => event.reason.message === "stand-in" && event.preventDefault());
    const real = String.prototype.localeCompare;
    window.__mend = () => { String.prototype.localeCompare = real; };
    String.prototype.localeCompare = () => { throw new Error("stand-in"); };
  }""")
  line.locator(CONTROL).click()
  expect(line).to_have_attribute("data-state", "failed")
  expect(line.locator(".nk-refresh-text")).to_have_text("Could not update · last read 12:00 PM")
  page.evaluate("window.__mend()")
  if screen == "org":
    # A tab opened after it reads its own part, and the line settles once it answers.
    gate = held(stand, org.HOLDERS)
    page.locator('#reef-tabs [data-own="admins"]').click()
    expect(line.locator(".nk-refresh-text")).to_have_text("Updating…")
    gate.set()
    expect(line.locator(".nk-refresh-text")).to_have_text("Updated 12:00 PM")
    line.locator(CONTROL).click()
  else:
    line.locator('[data-act="retry"]').click()
  expect(line.locator(".nk-refresh-text")).to_have_text("Updated 12:10 PM")


def test_a_team_s_members_that_do_not_answer_keep_what_was_read(still_page):
  opened, expect = still_page
  stand = Stand()
  page = teams.opened_on(opened, stand, PHONE)
  row = page.locator(f'#teams-rows [data-id="{PAYMENTS}"] .nk-pane-row-meta')
  expect(row).to_have_text("Lead dora-lima · 3 members · Team of payments")
  stand.reads[f"/v1/teams/teams/{PAYMENTS}"] = BROKEN
  page.locator(LIST.format("teams") + CONTROL).click()
  expect(page.locator(LIST.format("teams"))).to_have_attribute("data-state", "failed")
  expect(row).to_have_text("Lead dora-lima · 3 members · Team of payments")


def test_offline_is_said_at_once_and_back_online_the_line_is_the_read_s_again(still_page):
  opened, expect = still_page
  page = teams.opened_on(opened, Stand(), PHONE)
  words = page.locator(LIST.format("teams") + " .nk-refresh-text")
  expect(words).to_have_text(UPDATED)
  time = words.text_content().removeprefix("Updated ")
  page.context.set_offline(True)
  expect(words).to_have_text(f"Offline · last read {time}")
  page.context.set_offline(False)
  expect(words).to_have_text(f"Updated {time}")
  # The status bar of a screen that polls never says Live while offline.
  projects.org.navigation.through_the_menu(page, "status")
  chip = page.locator("#shell-live-text")
  expect(chip).to_have_text("Live")
  page.context.set_offline(True)
  expect(chip).to_have_text("Offline")
  page.context.set_offline(False)
  expect(chip).to_have_text("Live")


def test_the_status_bar_s_chip_stops_saying_live_once_two_beats_passed_with_no_answer(still_page):
  """A device that slept: the home reads every 30 seconds, and its chip tells the truth before the next answer."""
  opened, expect = still_page
  stand = Stand()
  page = teams.opened_on(opened, stand, PHONE)
  projects.org.navigation.through_the_menu(page, "status")
  chip = page.locator("#shell-live-text")
  expect(chip).to_have_text("Live")
  gate = held(stand, "/v1/status")
  page.clock.set_fixed_time("2026-12-12T12:10:00Z")
  page.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
  expect(chip).to_have_text("Not updating")
  expect(page.locator("#shell-updated")).to_have_text("updated 12:00 PM")
  gate.set()
  expect(chip).to_have_text("Live")
  expect(page.locator("#shell-updated")).to_have_text("updated 12:10 PM")


@pytest.mark.parametrize("route, key, actions", [(f"#/teams/open/{PAYMENTS}/members", "bruno", 2), ("#/teams", PAYMENTS, 1)])
def test_a_redraw_keeps_the_row_swiped_open_through_the_whole_refresh(still_page, route, key, actions):
  """The members' actions come with the read; a team's Edit is asked of can-i once its row is drawn again."""
  opened, expect = still_page
  stand = Stand(can=rows.CAN)
  page = teams.opened_on(opened, stand, PHONE, route=route)
  row = rows.row_of("teams", key)
  expect(page.locator(f"{row} .nk-swipe-acts button")).to_have_count(actions)
  rows.swipe(page, row, -160)
  expect(page.locator(row)).to_have_attribute("data-open", "")
  page.evaluate("(at) => { document.querySelector(at).dataset.old = ''; }", row)
  asked = reads(stand, READ["teams"])
  # By the pull, since a tap elsewhere closes the row, as it always did.
  drag(finger(page), 195, 640, 0, 160)
  reads_are(page, stand, READ["teams"], asked + 1)
  expect(page.locator(f"{row}:not([data-old])")).to_have_attribute("data-open", "")
  expect(page.locator(LIST.format("teams"))).to_have_attribute("data-state", "manual")
  page.wait_for_timeout(300)
  expect(page.locator(row)).to_have_attribute("data-open", "")


def test_a_read_that_ends_under_a_finger_waits_for_the_row_to_be_let_go(still_page):
  opened, expect = still_page
  stand = Stand(can=rows.CAN)
  page = teams.opened_on(opened, stand, PHONE, route=f"#/teams/open/{PAYMENTS}/members")
  bruno = rows.row_of("teams", "bruno")
  expect(page.locator(f"{bruno} .nk-swipe-acts button")).to_have_count(2)
  gate = held(stand, READ["teams"])
  page.locator(LIST.format("teams") + CONTROL).click()
  page.evaluate("(at) => { document.querySelector(at).dataset.old = ''; }", bruno)
  box = page.locator(bruno).bounding_box()
  x, y = box["x"] + box["width"] - 40, box["y"] + box["height"] / 2
  page.mouse.move(x, y)
  page.mouse.down()
  page.mouse.move(x - 60, y)
  page.mouse.move(x - 160, y)
  gate.set()
  page.wait_for_timeout(500)
  expect(page.locator(bruno)).to_have_attribute("data-old", "")
  expect(page.locator(bruno)).to_have_attribute("data-drag", "")
  page.mouse.up()
  expect(page.locator(bruno)).not_to_have_attribute("data-old", "")
  expect(page.locator(bruno)).to_have_attribute("data-open", "")


# The Projects are a table on a desktop (#4695): test_projects_table_browser.py has its redraw.
@pytest.mark.parametrize("screen", [each for each in SCREENS if each != "projects"])
def test_a_redraw_keeps_the_item_the_scroll_and_the_focus(still_page, screen):
  opened, expect = still_page
  stand = Stand()
  for at in range(30):
    (stand.teams if screen == "teams" else stand.projects).append(more(screen, f"many-{at:02}"))
  page = OPENED[screen](opened, stand, DESK)
  pane = page.locator(f"#{screen}-rows")
  target = page.locator(f"#{screen}-rows [data-kind]").nth(20)
  key = target.get_attribute("data-id")
  target.click()
  row = page.locator(f'#{screen}-rows .nk-pane-row[data-id="{key}"]')
  expect(row).to_have_attribute("aria-current", "true")
  row.focus()
  scrolled = pane.evaluate("(node) => node.scrollTop")
  assert scrolled > 0
  row.evaluate("(node) => { node.dataset.old = ''; }")
  # Pressed by script: the person's focus stays on the row.
  page.locator(LIST.format(screen) + CONTROL).evaluate("(node) => node.click()")
  expect(row).not_to_have_attribute("data-old", "")
  expect(page.locator(LIST.format(screen))).to_have_attribute("data-state", "manual")
  expect(row).to_have_attribute("aria-current", "true")
  expect(row).to_be_focused()
  expect(pane).to_have_js_property("scrollTop", scrolled)


def test_the_first_item_the_list_chose_stays_chosen_when_a_read_puts_another_first(still_page):
  opened, expect = still_page
  stand = Stand()
  # An Organization's Projects still stand beside their item; the Projects screen is a table (#4695).
  page = OPENED["org"](opened, stand, DESK)
  first = page.locator("#org-name").text_content()
  shown = page.locator("#org-rows [data-kind]").count()
  later(page, stand, "org", "aaa")
  page.locator(LIST.format("org") + CONTROL).click()
  expect(page.locator("#org-rows [data-kind]")).to_have_count(shown + 1)
  expect(page.locator("#org-rows .nk-pane-row-name").first).to_have_text("aaa")
  expect(page.locator("#org-name")).to_have_text(first)


@pytest.mark.parametrize("screen", SCREENS)
def test_on_a_phone_a_pull_from_the_top_calls_the_same_read_and_nothing_else_does(still_page, screen):
  opened, expect = still_page
  stand = Stand()
  page = OPENED[screen](opened, stand, PHONE)
  line = page.locator(LIST.format(screen))
  expect(line).to_have_attribute("data-state", "manual")
  expect(page.locator("html")).to_have_css("overscroll-behavior-y", "contain")
  touch = finger(page)
  asked = reads(stand, READ[screen])
  mark = page.locator(MARK)
  # A short pull, and one to the side, read nothing.
  drag(touch, 195, 300, 0, 60)
  drag(touch, 300, 300, -160, 20)
  page.mouse.click(5, 700)
  # Long enough: the mark says so, and the release reads once.
  drag(touch, 195, 300, 0, 160, release=False)
  expect(mark).to_have_attribute("data-ready", "")
  gate = held(stand, READ[screen])
  touch("touchEnd")
  expect(mark).not_to_have_attribute("data-on", "")
  expect(line).to_have_attribute("data-state", "updating")
  reads_are(page, stand, READ[screen], asked + 1)
  gate.set()
  expect(line).to_have_attribute("data-state", "manual")
  # From the top bar too; a cancelled touch reads nothing.
  bar = page.locator("#app-bar").bounding_box()
  drag(touch, 195, bar["y"] + bar["height"] - 12, 0, 160, release=False)
  touch("touchCancel")
  drag(touch, 195, bar["y"] + bar["height"] - 12, 0, 160)
  reads_are(page, stand, READ[screen], asked + 2)
  expect(line).to_have_attribute("data-state", "manual")
  # A chosen item alone has the line and the pull; a Project, an item in tabs, has the top bar's refresh in the line's place (#4869).
  page.locator(f"#{screen}-rows .nk-pane-row").first.click()
  item = page.locator(ITEM.format(screen))
  if screen == "projects":
    expect(page.locator("#projects .nk-itab-head")).to_be_visible()
    expect(page.locator('#app-item [data-act="refresh"]')).to_be_visible()
    expect(item).to_be_hidden()
  else:
    expect(item).to_be_visible()
    expect(item.locator(".nk-refresh-text")).to_have_text(UPDATED)
  drag(touch, 195, 400, 0, 160)
  reads_are(page, stand, READ[screen], asked + 3)


@pytest.mark.parametrize("tab, path", [("projects", "/v1/tenancy/projects"), ("teams", "/v1/teams/teams"), ("environments", "/v1/environment/environments")])
def test_a_pull_on_each_tab_of_an_opened_organization_reads_a_long_list_again_from_its_top(still_page, tab, path):
  """The rows are what scrolls there, never the page: a pull reads at their top, and lower down it only scrolls them."""
  opened, expect = still_page
  stand = org.org_stand()
  for at in range(30):
    stand.projects.append(more("projects", f"many-{at:02}"))
    stand.teams.append(more("teams", f"many-{at:02}"))
  stand.reads["/v1/environment/environments"] = (200, {"items": [an_environment(f"many-{at:02}") for at in range(30)]})
  page = org.opened_on(opened, stand, PHONE, route=org.OPENED if tab == "projects" else f"{org.OPENED}/{tab}")
  line, pane = page.locator(LIST.format("org")), page.locator("#org-rows")
  expect(line).to_have_attribute("data-state", "manual")
  assert page.viewport_size == {"width": 390, "height": 844}
  page.wait_for_function("() => { const pane = document.getElementById('org-rows'); return pane.matches('.nk-pane-rows') && pane.scrollHeight > pane.clientHeight + 200; }")
  # The shell's own reads of the start are over (the menu counts the Environments).
  page.wait_for_load_state("networkidle")
  touch, asked = finger(page), reads(stand, path)
  drag(touch, 195, 400, 0, 160)
  reads_are(page, stand, path, asked + 1)
  expect(line).to_have_attribute("data-state", "manual")
  # Scrolled by the finger, a drag down is a scroll; back at the top, a pull again.
  drag(touch, 195, 600, 0, -300)
  page.wait_for_function("() => document.getElementById('org-rows').scrollTop > 100")
  drag(touch, 195, 400, 0, 90)
  page.wait_for_timeout(300)
  assert reads(stand, path) == asked + 1
  pane.evaluate("(node) => node.scrollTo(0, 0)")
  expect(pane).to_have_js_property("scrollTop", 0)
  drag(touch, 195, 400, 0, 160)
  reads_are(page, stand, path, asked + 2)


def test_a_pull_starts_inside_a_reef_s_shadow_root_and_not_under_its_sheet(still_page):
  opened, expect = still_page
  page = teams.opened_on(opened, Stand(), PHONE)
  projects.org.navigation.through_the_menu(page, "status")
  page.evaluate("""async () => {
    const { pullToRefresh } = await import("/refresh.js");
    const host = document.createElement("div");
    host.id = "reef-host";
    host.style.cssText = "position: fixed; inset: 0; z-index: 50; background: white";
    document.body.append(host);
    const root = host.attachShadow({ mode: "open" });
    root.innerHTML = '<div class="nk-split" data-panes="one"><div class="nk-pane-rows"><p>rows</p></div></div><dialog></dialog>';
    root.querySelector("p").style.height = "600px";
    window.__pulls = 0;
    host.dataset.pulls = "0";
    pullToRefresh(document, { shown: () => ({ frame: root.querySelector(".nk-split"), refresh: () => { host.dataset.pulls = String(++window.__pulls); } }) });
  }""")
  host = page.locator("#reef-host")
  touch = finger(page)
  drag(touch, 195, 300, 0, 160)
  expect(host).to_have_attribute("data-pulls", "1")
  host.evaluate("(node) => node.shadowRoot.querySelector('dialog').showModal()")
  drag(touch, 195, 300, 0, 160)
  page.wait_for_timeout(200)
  expect(host).to_have_attribute("data-pulls", "1")


def holding(page, selector):
  """How many touchmove listeners of the element make the browser wait for the page before it scrolls."""
  cdp = page.context.new_cdp_session(page)
  found = cdp.send("Runtime.evaluate", {"expression": f"document.querySelector('{selector}') || document"})["result"]["objectId"]
  listeners = cdp.send("DOMDebugger.getEventListeners", {"objectId": found})["listeners"]
  return sum(1 for each in listeners if each["type"] == "touchmove" and not each["passive"])


def holding_is(page, selector, wanted):
  for _ in range(60):
    if holding(page, selector) == wanted:
      break
    page.wait_for_timeout(50)
  assert holding(page, selector) == wanted


def test_a_touch_waits_for_the_page_only_where_a_pull_can_start(still_page):
  """The listener Safari needs is on the frame and the bars while the list is at its top, never on the document."""
  opened, expect = still_page
  stand = Stand()
  for at in range(30):
    stand.teams.append(more("teams", f"many-{at:02}"))
  page = teams.opened_on(opened, stand, PHONE)
  expect(page.locator(LIST.format("teams"))).to_have_attribute("data-state", "manual")
  holding_is(page, "#teams-split", 1)
  holding_is(page, "#app-bar", 1)
  assert holding(page, "no-such-element") == 0
  page.locator("#teams-rows").evaluate("(node) => { node.scrollTop = 200; }")
  holding_is(page, "#teams-split", 0)
  page.locator("#teams-rows").evaluate("(node) => { node.scrollTop = 0; }")
  holding_is(page, "#teams-split", 1)
  projects.org.navigation.through_the_menu(page, "status")
  expect(page.locator("#teams")).to_be_hidden()
  holding_is(page, "#teams-split", 0)
  holding_is(page, "#app-bar", 0)


def test_a_pull_under_an_open_sheet_reads_nothing(still_page):
  opened, expect = still_page
  stand = Stand(can=rows.CAN)
  page = teams.opened_on(opened, stand, PHONE, route=f"#/teams/open/{PAYMENTS}/members")
  asked = reads(stand, READ["teams"])
  page.locator("#shell-fab").click()
  sheet = page.locator("dialog[open]")
  expect(sheet).to_be_visible()
  touch = finger(page)
  drag(touch, 195, 60, 0, 200)
  drag(touch, 195, 500, 0, 200)
  expect(page.locator(MARK)).to_have_count(0)
  expect(sheet).to_be_visible()
  assert reads(stand, READ["teams"]) == asked


def test_the_line_in_portuguese(still_page):
  opened, expect = still_page
  page = teams.opened_on(opened, Stand(), PHONE)
  page.evaluate("localStorage.setItem('nereus.language', 'pt-BR')")
  page.reload()
  line = page.locator(LIST.format("teams"))
  expect(line.locator(".nk-refresh-text")).to_have_text(re.compile(r"^Atualizado às \d\d:\d\d$"))
  expect(line.locator(CONTROL)).to_have_attribute("aria-label", "Atualizar")


@pytest.mark.parametrize("size", [PHONE, DESK])
def test_the_longest_line_is_whole_and_no_taller_in_the_narrow_list_beside_an_item(still_page, size):
  """Portuguese, a read of another day that then fails, in the 340 px list of a desktop: the time is never cut."""
  opened, expect = still_page
  stand = Stand()
  page = teams.opened_on(opened, stand, size)
  page.evaluate("localStorage.setItem('nereus.language', 'pt-BR')")
  page.reload()
  line = page.locator(LIST.format("teams"))
  expect(line).to_have_attribute("data-state", "manual")
  tall = line.evaluate("(node) => node.offsetHeight")
  page.clock.set_fixed_time("2026-12-13T12:00:00Z")
  stand.reads[READ["teams"]] = BROKEN
  line.locator(CONTROL).click()
  words = line.locator(".nk-refresh-text")
  expect(words).to_have_text("Não atualizou · lido em 12 de dez., 12:00")
  teams.org.until(page, "(() => { const node = document.querySelector('#teams-list .nk-refresh-text'); return node.scrollWidth <= node.clientWidth; })()")
  expect(line).to_have_js_property("offsetHeight", tall)


# The Organizations (#3511): the list is GET /v1/me's, and an opened one's tabs read what is theirs.
ME = "/v1/me"


def test_the_organizations_list_reads_me_again_and_says_when_that_read_failed(still_page):
  opened, expect = still_page
  stand = Stand()
  page = org.opened_on(opened, stand, PHONE, route="#/organizations")
  line = page.locator(LIST.format("org"))
  expect(line).to_have_attribute("data-state", "manual")
  expect(page.locator("#org-refresh")).to_have_count(0)
  expect(page.locator("#org-rows [data-kind]")).to_have_count(1)
  page.clock.set_fixed_time("2026-12-12T12:10:00Z")
  stand.reads[ME] = BROKEN
  read_again(expect, line, "refresh", "failed")
  expect(line.locator(".nk-refresh-text")).to_have_text("Could not update · last read 12:00 PM")
  expect(page.locator("#org-rows [data-kind]")).to_have_count(1)
  stand.reads.pop(ME)
  stand.me = org.BOTH
  read_again(expect, line, "retry", "manual")
  expect(line.locator(".nk-refresh-text")).to_have_text("Updated 12:10 PM")
  expect(page.locator("#org-rows [data-kind]")).to_have_count(2)


@pytest.mark.parametrize("tab, path", [("teams", f"/v1/teams/teams/{PAYMENTS}"), ("admin-access", org.HOLDERS)])
def test_an_opened_organization_s_tab_that_does_not_answer_keeps_what_it_read_and_says_so(still_page, tab, path):
  opened, expect = still_page
  stand = org.org_stand()
  stand.reads[org.HOLDERS] = (200, org.HELD)
  page = org.opened_on(opened, stand, PHONE, route=f"{org.OPENED}/{tab}")
  line = page.locator(LIST.format("org"))
  expect(line).to_have_attribute("data-state", "manual")
  rows_shown = page.locator("#org-rows .nk-pane-row-meta")
  expect(rows_shown.first).to_be_visible()
  shown = rows_shown.all_text_contents()
  kept = stand.reads.get(path)
  stand.reads[path] = BROKEN
  read_again(expect, line, "refresh", "failed")
  expect(rows_shown).to_have_text(shown)
  if kept:
    stand.reads[path] = kept
  else:
    stand.reads.pop(path)
  read_again(expect, line, "retry", "manual")
  expect(rows_shown).to_have_text(shown)


def test_a_tab_opened_later_never_moves_the_time_of_the_lists(still_page):
  opened, expect = still_page
  stand = org.org_stand()
  page = org.opened_on(opened, stand, PHONE)
  words = page.locator(LIST.format("org") + " .nk-refresh-text")
  expect(words).to_have_text("Updated 12:00 PM")
  page.clock.set_fixed_time("2026-12-12T12:10:00Z")
  gate = held(stand, f"/v1/teams/teams/{PAYMENTS}")
  page.locator('#reef-tabs [data-own="teams"]').click()
  expect(words).to_have_text("Updating…")
  gate.set()
  expect(words).to_have_text("Updated 12:00 PM")


def test_a_read_that_ends_after_the_person_left_never_brings_them_back(still_page):
  """The opened Organization is gone by the answer: the screen left, hidden, writes no address."""
  opened, expect = still_page
  stand = Stand()
  page = org.opened_on(opened, stand, DESK)
  line = page.locator(LIST.format("org"))
  expect(line).to_have_attribute("data-state", "manual")
  stand.me = {**org.ME, "organizations": [{"id": org.OTHER, "name": "other", "teams": []}]}
  gate = held(stand, READ["org"])
  line.locator(CONTROL).click()
  expect(line).to_have_attribute("data-state", "updating")
  projects.org.navigation.through_the_menu(page, "teams")
  expect(page.locator("#teams")).to_be_visible()
  with page.expect_response(f"**{READ['org']}*"):
    gate.set()
  page.wait_for_timeout(500)
  expect(page.locator("#teams")).to_be_visible()
  expect(page).to_have_url(re.compile("#/teams"))


# The Environments (#3511): they poll every 30 seconds, so their line says Live and the rhythm, and the status bar's chip
# stays as the switch of Live and Manual.
ENVS = "/v1/environment/environments"
LIVE = "Live, every 30 s · updated 12:00 PM"
LIVE_LATER = "Live, every 30 s · updated 12:10 PM"


def environments_on(opened, size, envs=("alpha", "beta"), stand=None, scheme="light"):
  stand = stand or Stand()
  stand.reads.setdefault(ENVS, (200, {"items": [an_environment(name) for name in envs]}))
  stand.reads.setdefault("/v1/environment/workloads", (200, {"items": []}))
  page = opened(stand, size, scheme, org.NOW, "#/environments")
  page.locator("#environments:not([hidden]) #env-split").wait_for()
  return stand, page, page.locator(LIST.format("env"))


def an_environment(name):
  return org.environment(name, "Organization", ORG)


def back_after(page, time):
  """The person comes back to the tab at that time: the poll's read, due by then."""
  page.clock.set_fixed_time(f"2026-12-12T{time}:00Z")
  page.evaluate("document.dispatchEvent(new Event('visibilitychange'))")


@pytest.mark.parametrize("size", [PHONE, DESK])
def test_the_environments_say_live_with_the_rhythm_and_the_control_brings_the_new_one(still_page, size):
  opened, expect = still_page
  stand, page, line = environments_on(opened, size)
  words, control, names = line.locator(".nk-refresh-text"), line.locator(CONTROL), page.locator("#env-rows .nk-pane-row-name")
  expect(words).to_have_text(LIVE)
  expect(page.locator("#env-refresh")).to_have_count(0)
  expect(page.locator("#shell-live")).to_have_text("Live")
  # The time once, on the line.
  expect(page.locator("#shell-updated")).to_be_hidden()
  expect(names).to_have_text(["alpha", "beta"])
  page.clock.set_fixed_time("2026-12-12T12:10:00Z")
  stand.reads[ENVS] = (200, {"items": [an_environment(name) for name in ("aaa", "alpha", "beta")]})
  row = page.locator("#env-rows a.nk-pane-row", has_text="beta")
  row.focus()
  gate = held(stand, ENVS)
  # Pressed by script: the person's focus stays on the row.
  control.evaluate("(node) => node.click()")
  expect(control).to_have_attribute("aria-busy", "true")
  expect(words).to_have_text("Updating…")
  expect(page.locator("#env-split")).not_to_have_attribute("data-loading", "")
  expect(names).to_have_text(["alpha", "beta"])
  expect(row).to_be_focused()
  gate.set()
  expect(names).to_have_text(["aaa", "alpha", "beta"])
  expect(words).to_have_text(LIVE_LATER)
  expect(row).to_be_focused()


def test_an_environments_read_that_fails_twice_keeps_the_list_and_neither_the_line_nor_the_chip_says_live(still_page):
  opened, expect = still_page
  stand, page, line = environments_on(opened, PHONE)
  words, chip, names = line.locator(".nk-refresh-text"), page.locator("#shell-live"), page.locator("#env-rows .nk-pane-row-name")
  expect(words).to_have_text(LIVE)
  good = stand.reads[ENVS]
  page.clock.set_fixed_time("2026-12-12T12:10:00Z")
  # No answer of the API's, then a 200 with no list in it, then a sign-in that ended.
  for broken, act, said in ((BROKEN, "refresh", "Could not update"), ((200, {}), "retry", "Could not update"), ((401, {}), "retry", "Your sign-in ended")):
    stand.reads[ENVS] = broken
    read_again(expect, line, act, "failed")
    expect(words).to_have_text(f"{said} · last read 12:00 PM")
    expect(chip).to_have_text("Could not update")
    expect(names).to_have_text(["alpha", "beta"])
    expect(page.locator("#env-error")).to_be_hidden()
    expect(page.locator("#env-empty")).to_be_hidden()
  expect(line.locator('[data-act="retry"]')).to_have_text("Sign in again")
  stand.reads[ENVS] = good
  read_again(expect, line, "refresh", "live")
  expect(words).to_have_text(LIVE_LATER)
  expect(chip).to_have_text("Live")


def test_the_environments_first_read_that_fails_twice_says_why_and_never_that_there_are_none(still_page):
  opened, expect = still_page
  stand = Stand()
  stand.reads[ENVS] = BROKEN
  _, page, line = environments_on(opened, PHONE, stand=stand)
  expect(line.locator(".nk-refresh-text")).to_have_text("Could not read")
  expect(page.locator("#env-error-reason")).to_have_text("try later")
  read_again(expect, line, "retry", "failed")
  expect(page.locator("#env-error-reason")).to_have_text("try later")
  expect(page.locator("#env-empty")).to_be_hidden()
  stand.reads[ENVS] = (200, {"items": [an_environment("alpha")]})
  read_again(expect, line, "retry", "live")
  expect(page.locator("#env-error")).to_be_hidden()
  expect(page.locator("#env-rows .nk-pane-row-name")).to_have_text(["alpha"])


def test_the_environments_refused_are_an_answer_and_a_lost_read_after_it_keeps_it(still_page):
  opened, expect = still_page
  stand, page, line = environments_on(opened, PHONE)
  words, reason = line.locator(".nk-refresh-text"), page.locator("#env-error-reason")
  expect(words).to_have_text(LIVE)
  page.clock.set_fixed_time("2026-12-12T12:10:00Z")
  stand.reads[ENVS] = REFUSED
  read_again(expect, line, "refresh", "live")
  expect(words).to_have_text(LIVE_LATER)
  expect(reason).to_have_text("you may not list these")
  expect(page.locator("#env-rows")).to_be_hidden()
  stand.reads[ENVS] = BROKEN
  read_again(expect, line, "refresh", "failed")
  expect(words).to_have_text("Could not update · last read 12:10 PM")
  expect(reason).to_have_text("you may not list these")


def test_an_environments_read_that_throws_never_leaves_the_line_on_updating(still_page):
  opened, expect = still_page
  _, page, line = environments_on(opened, PHONE)
  words = line.locator(".nk-refresh-text")
  expect(words).to_have_text(LIVE)
  page.clock.set_fixed_time("2026-12-12T12:10:00Z")
  page.evaluate("""() => {
    window.addEventListener("unhandledrejection", (event) => event.reason.message === "stand-in" && event.preventDefault());
    // The Sort chip, which every draw of the list writes: the rows are written only when they change (#3586).
    const rows = document.getElementById("env-sort");
    window.__mend = () => { delete rows.replaceChildren; };
    rows.replaceChildren = () => { throw new Error("stand-in"); };
  }""")
  line.locator(CONTROL).click()
  expect(words).to_have_text("Could not update · last read 12:00 PM")
  page.evaluate("window.__mend()")
  line.locator('[data-act="retry"]').click()
  expect(words).to_have_text(LIVE_LATER)


def test_a_draw_that_throws_after_the_list_was_read_keeps_the_list_and_its_time(still_page):
  """#3825: the health comes after the rows, and drawing it threw: the screen went back to before its first read, with no
  row and Could not read, and the test above failed one time in ten."""
  opened, expect = still_page
  stand = Stand()
  gate = held(stand, SIGNALS)
  _, page, line = environments_on(opened, PHONE, stand=stand)
  words = line.locator(".nk-refresh-text")
  expect(words).to_have_text(LIVE)
  page.evaluate("""() => {
    window.addEventListener("unhandledrejection", (event) => event.reason.message === "stand-in" && event.preventDefault());
    // The Sort chip, which every draw of the list writes: the rows are written only when they change (#3586).
    const rows = document.getElementById("env-sort");
    window.__mend = () => { delete rows.replaceChildren; };
    rows.replaceChildren = () => { throw new Error("stand-in"); };
  }""")
  gate.set()
  expect(words).to_have_text("Could not update · last read 12:00 PM")
  page.evaluate("window.__mend()")
  page.clock.set_fixed_time("2026-12-12T12:10:00Z")
  line.locator('[data-act="retry"]').click()
  expect(words).to_have_text(LIVE_LATER)


def test_the_environments_after_the_device_slept_say_no_live_until_the_poll_answers(still_page):
  opened, expect = still_page
  stand, page, line = environments_on(opened, PHONE)
  words, chip = line.locator(".nk-refresh-text"), page.locator("#shell-live")
  expect(words).to_have_text(LIVE)
  # Awake, before any read: two beats passed with no answer.
  page.clock.set_fixed_time("2026-12-12T12:10:00Z")
  page.evaluate("window.dispatchEvent(new Event('online'))")
  expect(words).to_have_text("Updated 12:00 PM")
  expect(chip).to_have_text("Not updating")
  gate = held(stand, ENVS)
  back_after(page, "12:10")
  expect(words).to_have_text("Updating…")
  gate.set()
  expect(words).to_have_text(LIVE_LATER)
  expect(chip).to_have_text("Live")


def test_manual_dates_the_list_it_holds_and_the_refresh_draws_what_it_brings(still_page):
  """The poll only counts the changes; the person's own refresh applies them, as on every screen."""
  opened, expect = still_page
  stand, page, line = environments_on(opened, PHONE)
  words, names, pending = line.locator(".nk-refresh-text"), page.locator("#env-rows .nk-pane-row-name"), page.locator("#env-pending")
  expect(words).to_have_text(LIVE)
  page.locator("#shell-live").click()
  page.locator(".nk-menu [data-id='manual']").click()
  expect(page.locator("#shell-live")).to_have_text("Manual")
  expect(words).to_have_text("Updated 12:00 PM")
  expect(pending).to_be_hidden()
  stand.reads[ENVS] = (200, {"items": [an_environment(name) for name in ("alpha", "beta", "gamma")]})
  back_after(page, "12:10")
  expect(pending).to_have_text("1 change")
  expect(names).to_have_text(["alpha", "beta"])
  expect(words).to_have_text("Updated 12:00 PM")
  page.clock.set_fixed_time("2026-12-12T12:20:00Z")
  line.locator(CONTROL).click()
  expect(names).to_have_text(["alpha", "beta", "gamma"])
  expect(words).to_have_text("Updated 12:20 PM")
  expect(pending).to_be_hidden()
  # What the poll found, applied by the tap, has the poll's time.
  stand.reads[ENVS] = (200, {"items": [an_environment("alpha")]})
  back_after(page, "12:30")
  expect(pending).to_have_text("2 changes")
  page.clock.set_fixed_time("2026-12-12T12:31:00Z")
  pending.click()
  expect(names).to_have_text(["alpha"])
  expect(words).to_have_text("Updated 12:30 PM")


SIGNALS = f"{ENVS}/alpha/signals"


def test_a_signals_read_that_does_not_answer_never_holds_the_line_on_updating(still_page):
  opened, expect = still_page
  stand, page, line = environments_on(opened, PHONE)
  words = line.locator(".nk-refresh-text")
  expect(words).to_have_text(LIVE)
  page.clock.set_fixed_time("2026-12-12T12:10:00Z")
  gate = held(stand, SIGNALS)
  line.locator(CONTROL).click()
  expect(words).to_have_text(LIVE_LATER)
  # The control reads again meanwhile.
  asked = reads(stand, ENVS)
  line.locator(CONTROL).click()
  reads_are(page, stand, ENVS, asked + 1)
  gate.set()
  expect(words).to_have_text(LIVE_LATER)


def test_a_refresh_in_manual_applies_its_own_answer_and_never_the_next_poll_s(still_page):
  opened, expect = still_page
  stand, page, line = environments_on(opened, PHONE)
  names, pending = page.locator("#env-rows .nk-pane-row-name"), page.locator("#env-pending")
  expect(line.locator(".nk-refresh-text")).to_have_text(LIVE)
  page.locator("#shell-live").click()
  page.locator(".nk-menu [data-id='manual']").click()
  expect(page.locator("#shell-live")).to_have_text("Manual")
  stand.reads[ENVS] = (200, {"items": [an_environment(name) for name in ("alpha", "beta", "gamma")]})
  # Its signals are still on their way when the poll reads.
  gate = held(stand, SIGNALS)
  line.locator(CONTROL).click()
  expect(names).to_have_text(["alpha", "beta", "gamma"])
  stand.reads[ENVS] = (200, {"items": [an_environment("alpha")]})
  back_after(page, "12:30")
  expect(pending).to_have_text("2 changes")
  expect(names).to_have_text(["alpha", "beta", "gamma"])
  gate.set()


def test_on_a_phone_a_pull_reads_the_environments_and_the_chosen_one_has_its_line(still_page):
  opened, expect = still_page
  stand, page, line = environments_on(opened, PHONE)
  expect(line.locator(".nk-refresh-text")).to_have_text(LIVE)
  expect(page.locator("html")).to_have_css("overscroll-behavior-y", "contain")
  touch, asked = finger(page), reads(stand, ENVS)
  drag(touch, 195, 400, 0, 160)
  reads_are(page, stand, ENVS, asked + 1)
  expect(line).to_have_attribute("data-state", "live")
  page.locator("#env-rows a.nk-pane-row").first.click()
  item = page.locator(ITEM.format("env"))
  expect(item).to_be_visible()
  expect(item.locator(".nk-refresh-text")).to_have_text(LIVE)
  asked = reads(stand, ENVS)
  drag(touch, 195, 400, 0, 160)
  reads_are(page, stand, ENVS, asked + 1)


def test_the_sort_chip_of_teams_draws_its_arrow_as_projects_does(still_page):
  opened, expect = still_page
  page = teams.opened_on(opened, Stand(), PHONE)
  arrow = page.locator("#teams-sort svg")
  expect(arrow).to_have_css("width", "16px")
  expect(arrow).to_have_css("height", "16px")
  expect(arrow).to_have_css("fill", page.locator("#teams-sort").evaluate("(node) => getComputedStyle(node).color"))
