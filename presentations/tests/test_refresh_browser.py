"""The NDS's refresh (#3510, nds/components/refresh, nds/guidelines/refresh-and-live) in the real portal, on the Teams and
the Projects screens' stand-in API: the line the shell draws over the list, and over an item alone, says when the data was
read; the control reads it again with the list still readable and tappable (aria-busy on the control, never data-loading on
the frame); a redraw keeps the row swiped open, the item chosen, the scroll and the focus, and waits for a finger that
holds a row; a read that fails keeps the data, says so with Retry and never moves the time; offline says so; and on a
phone a pull from the top calls the same read, never on a swipe, a short pull, a scrolled list or under a sheet. Skips
when there is no browser."""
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


rows = load("list_row_browser", HERE / "test_list_row_browser.py")
teams = rows.teams
projects = load("projects_browser", HERE / "test_projects_browser.py")
still_page = teams.still_page
Stand, PHONE, DESK, ORG, PAYMENTS = teams.Stand, teams.PHONE, teams.DESK, teams.ORG, teams.PAYMENTS
OPENED = {"teams": teams.opened_on, "projects": projects.opened_on}
READ = {"teams": "/v1/teams/teams", "projects": "/v1/tenancy/projects"}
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
@pytest.mark.parametrize("screen", ["teams", "projects"])
def test_the_control_reads_again_while_the_list_stays_readable_and_the_line_moves_its_time(still_page, screen, size):
  opened, expect = still_page
  stand = Stand()
  page = OPENED[screen](opened, stand, size)
  line, frame = page.locator(LIST.format(screen)), page.locator(f"#{screen}-split")
  expect(line).to_have_attribute("data-state", "manual")
  expect(line.locator(".nk-refresh-text")).to_have_text(UPDATED)
  before = line.locator(".nk-refresh-text").text_content()
  # One place: the shell's status bar says nothing beside it, and the item's own line shows only without its list.
  expect(page.locator("#shell-live")).to_be_hidden()
  expect(page.locator(ITEM.format(screen))).to_be_hidden()
  shown = page.locator(f"#{screen}-rows [data-kind]").count()
  later(page, stand, screen)
  gate = held(stand, READ[screen])
  control = line.locator(CONTROL)
  expect(control).to_have_attribute("aria-label", "Refresh")
  control.click()
  expect(control).to_have_attribute("aria-busy", "true")
  expect(line.locator(".nk-refresh-text")).to_have_text("Updating…")
  expect(frame).not_to_have_attribute("data-loading", "")
  expect(page.locator(f"#{screen}-rows [data-kind]")).to_have_count(shown)
  # A second press is the read in flight; the filter works meanwhile.
  control.click()
  page.locator(f"#{screen}-filter").fill("zebra")
  expect(page.locator(f"#{screen}-rows .nk-pane-none")).to_be_visible()
  page.locator(f"#{screen}-filter").fill("")
  asked = reads(stand, READ[screen])
  gate.set()
  expect(page.locator(f"#{screen}-rows [data-kind]")).to_have_count(shown + 1)
  expect(control).to_have_attribute("aria-busy", "false")
  expect(line.locator(".nk-refresh-text")).to_have_text(UPDATED)
  expect(line.locator(".nk-refresh-text")).not_to_have_text(before)
  assert reads(stand, READ[screen]) == asked


@pytest.mark.parametrize("screen", ["teams", "projects"])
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
OTHER = {"teams": "/v1/tenancy/projects", "projects": "/v1/teams/teams"}


def read_again(expect, line, act, state):
  """Presses a button of the line and waits for its read to end."""
  text = line.locator(".nk-refresh-text")
  text.evaluate("(node) => { node.dataset.was = ''; new MutationObserver(() => node.dataset.was += node.textContent + '|').observe(node, { childList: true }); }")
  line.locator(f'[data-act="{act}"]').click()
  expect(text).to_have_attribute("data-was", re.compile(r"^Updating…\|.+\|$"))
  expect(line).to_have_attribute("data-state", state)


@pytest.mark.parametrize("screen", ["teams", "projects"])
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


@pytest.mark.parametrize("screen", ["teams", "projects"])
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


@pytest.mark.parametrize("screen", ["teams", "projects"])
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


@pytest.mark.parametrize("screen", ["teams", "projects"])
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
  page.locator('#tabs [data-tab="status"]').click()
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
  page.locator('#tabs [data-tab="status"]').click()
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


@pytest.mark.parametrize("screen", ["teams", "projects"])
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
  page = projects.opened_on(opened, stand, DESK)
  first = page.locator("#projects-name").text_content()
  shown = page.locator("#projects-rows [data-kind]").count()
  later(page, stand, "projects", "aaa")
  page.locator(LIST.format("projects") + CONTROL).click()
  expect(page.locator("#projects-rows [data-kind]")).to_have_count(shown + 1)
  expect(page.locator("#projects-rows .nk-pane-row-name").first).to_have_text("aaa")
  expect(page.locator("#projects-name")).to_have_text(first)


@pytest.mark.parametrize("screen", ["teams", "projects"])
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
  # A chosen item alone has the line and the pull.
  page.locator(f"#{screen}-rows .nk-pane-row").first.click()
  item = page.locator(ITEM.format(screen))
  expect(item).to_be_visible()
  expect(item.locator(".nk-refresh-text")).to_have_text(UPDATED)
  drag(touch, 195, 400, 0, 160)
  reads_are(page, stand, READ[screen], asked + 3)


def test_a_pull_starts_inside_a_reef_s_shadow_root_and_not_under_its_sheet(still_page):
  opened, expect = still_page
  page = teams.opened_on(opened, Stand(), PHONE)
  page.locator('#tabs [data-tab="status"]').click()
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
  page.locator('#tabs [data-tab="status"]').click()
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
