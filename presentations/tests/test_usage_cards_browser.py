"""The NDS card on Usage (#3631, the approved mockup docs/specs/0015-usage-m3/cards.html): in the real portal, on the stand-in
API of test_usage_shell_browser.py, a card collapses to its header, the cards reorder by Move up, by the handle's arrows and by a
drag, the layout is kept in this browser per tab, and Reset layout brings back the screen's own. On a phone (390 x 844) and
beside the chart (1440 x 900)."""
import importlib.machinery
import importlib.util
import json
import pathlib

import pytest

HERE = pathlib.Path(__file__).resolve().parent
_loader = importlib.machinery.SourceFileLoader("usage_shell_browser", str(HERE / "test_usage_shell_browser.py"))
shell = importlib.util.module_from_spec(importlib.util.spec_from_loader("usage_shell_browser", _loader))
_loader.exec_module(shell)
usage_shell = shell.usage_shell

PHONE, DESKTOP = (390, 844), (1440, 900)
READY = "nereus-usage #board:not([data-loading]) [data-card=week]"


def card(page, name):
  return page.locator(f"nereus-usage [data-card={name}]")


def in_order(page, expect, *names):
  cards = page.locator("nereus-usage [data-card]")
  expect(cards).to_have_count(len(names))
  for at, name in enumerate(names):
    expect(cards.nth(at)).to_have_attribute("data-card", name)


def reloaded(page):
  page.reload()
  shell.navigation.through_the_menu(page, 1)
  page.locator(READY).wait_for()


def arrange(page):
  page.locator("#reef-arrange [data-arrange=start]").click()


def focused(page, expect, name, control):
  expect(card(page, name).locator(f"[data-card-control={control}]")).to_be_focused()


@pytest.mark.parametrize("size", [PHONE, DESKTOP])
def test_a_card_collapses_to_its_header_and_a_reload_keeps_it(usage_shell, size):
  opened, expect = usage_shell
  page = opened(*size)
  toggle = card(page, "today").get_by_role("button", name="Today, Thu 26")
  expect(toggle).to_have_attribute("aria-expanded", "true")
  expect(card(page, "today").locator(".nk-card-figure")).to_be_hidden()
  toggle.click()
  expect(toggle).to_have_attribute("aria-expanded", "false")
  expect(toggle).to_be_focused()
  expect(card(page, "today").locator(f"#{toggle.get_attribute('aria-controls')}")).to_be_hidden()
  # The header keeps the title, the key figure and the state chip.
  expect(card(page, "today").locator(".nk-card-figure")).to_have_text("+20 of +26")
  expect(card(page, "today").locator(".nk-state-chip")).to_have_text("Under limit")
  expect(page.locator("nereus-usage .nk-card-said")).to_have_text("Today collapsed")
  card(page, "pace").locator("[data-card-control=toggle]").click()
  expect(card(page, "pace").locator(".nk-card-figure")).to_have_text("heading for 92%")
  reloaded(page)
  expect(card(page, "today").locator("[data-card-control=toggle]")).to_have_attribute("aria-expanded", "false")
  expect(card(page, "week").locator("[data-card-control=toggle]")).to_have_attribute("aria-expanded", "true")
  # Expanded again, the chart is drawn at its size.
  card(page, "pace").locator("[data-card-control=toggle]").click()
  expect(card(page, "pace").locator(".corridor svg")).to_be_visible()


def test_the_arrange_mode_on_a_phone_moves_by_the_buttons_and_resets(usage_shell):
  opened, expect = usage_shell
  page = opened(*PHONE)
  card(page, "today").locator("[data-card-control=toggle]").click()
  expect(card(page, "week").locator("[data-card-control=handle]")).to_be_hidden()
  arrange(page)
  bar = page.get_by_role("toolbar", name="Arrange cards")
  expect(bar.get_by_role("button", name="Done")).to_be_focused()
  expect(page.locator("#reef-tabs [data-own=week]")).to_be_hidden()
  expect(page.locator("#shell-fab-zone")).to_be_hidden()
  # Every card is its header alone: the handle, the title, Move up and Move down.
  expect(page.locator("nereus-usage .nk-card-body:visible")).to_have_count(0)
  expect(page.locator("nereus-usage [data-card-control=toggle]")).to_have_count(0)
  expect(card(page, "week").get_by_role("button", name="Move Week up")).to_be_disabled()
  expect(card(page, "pace").get_by_role("button", name="Move Pace this week down")).to_be_disabled()
  card(page, "pace").get_by_role("button", name="Move Pace this week up").click()
  in_order(page, expect, "week", "pace", "today")
  focused(page, expect, "pace", "up")
  expect(page.locator("nereus-usage .nk-card-said")).to_have_text("Pace this week moved to position 2 of 3")
  # At the top Move up is disabled: the focus goes to the card's handle.
  page.keyboard.press("Enter")
  in_order(page, expect, "pace", "week", "today")
  focused(page, expect, "pace", "handle")
  bar.get_by_role("button", name="Done").click()
  # Done leaves each card as it was.
  expect(page.locator("#reef-arrange [data-arrange=start]")).to_be_focused()
  expect(page.locator("#shell-fab-zone")).to_be_visible()
  expect(card(page, "today").locator("[data-card-control=toggle]")).to_have_attribute("aria-expanded", "false")
  expect(card(page, "pace").locator(".nk-card-body")).to_be_visible()
  reloaded(page)
  in_order(page, expect, "pace", "week", "today")
  arrange(page)
  bar.get_by_role("button", name="Reset layout").click()
  in_order(page, expect, "week", "today", "pace")
  expect(bar.get_by_role("button", name="Reset layout")).to_be_focused()
  bar.get_by_role("button", name="Done").click()
  expect(page.locator("nereus-usage [data-card-control=toggle][aria-expanded=true]")).to_have_count(3)
  reloaded(page)
  in_order(page, expect, "week", "today", "pace")
  expect(page.locator("nereus-usage [data-card-control=toggle][aria-expanded=true]")).to_have_count(3)


def test_the_handle_s_arrows_move_the_card_and_keep_the_focus(usage_shell):
  opened, expect = usage_shell
  page = opened(*PHONE)
  arrange(page)
  card(page, "today").locator("[data-card-control=handle]").focus()
  page.keyboard.press("ArrowUp")
  in_order(page, expect, "today", "week", "pace")
  focused(page, expect, "today", "handle")
  expect(page.locator("nereus-usage .nk-card-said")).to_have_text("Today moved to position 1 of 3")
  expect(card(page, "today").locator("[data-card-control=handle]")).to_have_attribute("aria-label", "Move Today, position 1 of 3. Drag it, or press the Up and Down arrows")
  page.keyboard.press("ArrowUp")
  in_order(page, expect, "today", "week", "pace")
  page.keyboard.press("ArrowDown")
  page.keyboard.press("ArrowDown")
  in_order(page, expect, "week", "pace", "today")
  reloaded(page)
  in_order(page, expect, "week", "pace", "today")


def test_beside_the_chart_a_card_moves_within_its_own_column_by_the_keyboard(usage_shell):
  """C3 and C4: outside the mode the handle takes the focus on a desktop; the chart, alone in its column, goes nowhere."""
  opened, expect = usage_shell
  page = opened(*DESKTOP)
  side = page.locator("nereus-usage .nk-card-column").first
  handle = card(page, "today").locator("[data-card-control=handle]")
  expect(handle).to_have_css("opacity", "0")
  card(page, "today").hover()
  expect(handle).to_have_css("opacity", "1")
  handle.focus()
  page.keyboard.press("ArrowUp")
  expect(side.locator("[data-card]").first).to_have_attribute("data-card", "today")
  expect(side.locator("[data-card]")).to_have_count(2)
  focused(page, expect, "today", "handle")
  expect(page.locator("nereus-usage .nk-card-said")).to_have_text("Today moved to position 1 of 2")
  card(page, "pace").locator("[data-card-control=handle]").focus()
  page.keyboard.press("ArrowUp")
  in_order(page, expect, "today", "week", "pace")
  # A window made narrow folds the columns into the one order, and back.
  page.set_viewport_size({"width": 700, "height": 900})
  expect(side.locator("[data-card]")).to_have_count(3)
  page.set_viewport_size({"width": 1440, "height": 900})
  expect(side.locator("[data-card]")).to_have_count(2)


@pytest.mark.parametrize("size", [PHONE, DESKTOP])
def test_the_handle_drags_the_card_and_a_line_shows_where_it_lands(usage_shell, size):
  opened, expect = usage_shell
  page = opened(*size)
  if size == PHONE:
    arrange(page)
  card(page, "today").hover()
  handle, week = card(page, "today").locator("[data-card-control=handle]").bounding_box(), card(page, "week").bounding_box()
  page.mouse.move(handle["x"] + handle["width"] / 2, handle["y"] + handle["height"] / 2)
  page.mouse.down()
  page.mouse.move(handle["x"] + 5, week["y"] + 4, steps=6)
  expect(card(page, "week")).to_have_attribute("data-drop", "before")
  page.mouse.up()
  in_order(page, expect, "today", "week", "pace")
  expect(page.locator("nereus-usage [data-drop], nereus-usage [data-dragging]")).to_have_count(0)
  expect(card(page, "today")).to_have_css("transform", "none")


def test_the_layout_is_kept_per_tab(usage_shell):
  opened, expect = usage_shell
  page = opened(*PHONE)
  card(page, "week").locator("[data-card-control=toggle]").click()
  page.locator("#reef-tabs [data-own=days]").click()
  in_order(page, expect, "week", "today", "each")
  expect(card(page, "week").locator("[data-card-control=toggle]")).to_have_attribute("aria-expanded", "true")
  page.locator("#reef-tabs [data-own=off]").click()
  expect(page.locator("#reef-arrange")).to_be_hidden()
  page.locator("#reef-tabs [data-own=week]").click()
  expect(card(page, "week").locator("[data-card-control=toggle]")).to_have_attribute("aria-expanded", "false")


@pytest.mark.parametrize("kept", ["not json", json.dumps({"order": ["gone", "pace"], "collapsed": 7})])
def test_a_layout_that_is_no_layout_leaves_the_screen_working(usage_shell, kept):
  opened, expect = usage_shell
  page = opened(*PHONE, prefs={"nereus.cards.usage-week": kept})
  in_order(page, expect, *(("week", "today", "pace") if kept == "not json" else ("pace", "week", "today")))
  expect(page.locator("nereus-usage [data-card-control=toggle][aria-expanded=true]")).to_have_count(3)


def test_a_storage_that_throws_leaves_the_screen_working(usage_shell):
  opened, expect = usage_shell
  refuse = """for (const name of ["getItem", "setItem", "removeItem"]) {
    const own = Storage.prototype[name];
    Storage.prototype[name] = function (key, ...rest) { if (String(key).startsWith("nereus.cards.")) throw new Error("refused"); return own.call(this, key, ...rest); };
  }"""
  page = opened(*PHONE, before=lambda fresh: fresh.add_init_script(refuse))
  in_order(page, expect, "week", "today", "pace")
  card(page, "week").locator("[data-card-control=toggle]").click()
  expect(card(page, "week").locator("[data-card-control=toggle]")).to_have_attribute("aria-expanded", "false")


def test_a_read_keeps_the_focus_on_the_card_s_control(usage_shell):
  """The screen reads again every 30 seconds and draws the board anew: the control used keeps the focus."""
  opened, expect = usage_shell
  page = opened(*PHONE)
  arrange(page)
  card(page, "today").locator("[data-card-control=handle]").focus()
  page.locator("nereus-usage").evaluate("(node) => node.load()")
  focused(page, expect, "today", "handle")
  expect(page.locator("nereus-usage .nk-card-body:visible")).to_have_count(0)


@pytest.mark.parametrize("width,locale", [(390, "en-US"), (390, "pt-BR"), (320, "pt-BR")])
def test_arrange_keeps_its_place_at_the_end_of_the_tabs_line(usage_shell, width, locale):
  """Whole where the line has room, its icon alone where it has none; the name is always said, and no tab goes under it."""
  opened, expect = usage_shell
  page = opened(width, 844, locale=locale)
  button = page.locator("#reef-arrange [data-arrange=start]")
  expect(button).to_have_attribute("aria-label", "Arrange cards" if locale == "en-US" else "Organizar cartões")
  if width == 320:
    expect(button.locator("span")).to_be_hidden()
  else:
    expect(button.locator("span")).to_be_visible()
  page.wait_for_function("""() => { const last = [...document.querySelectorAll('#reef-tabs [data-own]')].pop().getBoundingClientRect(), tools = document.querySelector('#reef-arrange').getBoundingClientRect();
    return last.right <= tools.left + 1 && tools.right <= innerWidth; }""")


# What a card cuts at its edge: a word of a table's cell or of a header wider than its box, and a mark of the chart that its
# svg clips (a text, a circle or a bar past the svg's box, which hides what passes unless its overflow is visible).
CUT = """() => {
  const board = document.querySelector("nereus-usage").shadowRoot.querySelector("#board"), found = [];
  // The words said to a screen reader alone are drawn nowhere, so they are cut nowhere; they take no room either.
  const unseen = board.querySelectorAll(".sr");
  unseen.forEach((each) => each.style.setProperty("display", "none"));
  for (const cell of board.querySelectorAll("th, td, th *, .nk-card-name, .nk-card-toggle, .fig, .facts dd")) {
    if (cell.clientWidth && cell.scrollWidth > cell.clientWidth + 1) found.push(`${cell.className || cell.tagName} "${cell.textContent.trim()}": ${cell.scrollWidth} in ${cell.clientWidth}`);
  }
  for (const table of board.querySelectorAll("table")) {
    const cells = [...table.rows].flatMap((row) => [...row.cells]);
    for (const cell of cells) {
      const range = document.createRange();
      range.selectNodeContents(cell);
      const words = range.getBoundingClientRect(), own = cell.getBoundingClientRect();
      if (words.width > own.width + 1) found.push(`cell "${cell.textContent.trim()}": ${words.width} in ${own.width}`);
    }
  }
  unseen.forEach((each) => each.style.removeProperty("display"));
  const svg = board.querySelector(".corridor svg"), box = svg.getBoundingClientRect(), card = svg.closest(".nk-card").getBoundingClientRect();
  const edge = getComputedStyle(svg).overflow === "visible" ? card : box;
  for (const mark of svg.querySelectorAll("text, circle, rect:not(defs *)")) {
    const at = mark.getBoundingClientRect();
    if (at.left < edge.left - 0.5 || at.right > edge.right + 0.5) found.push(`${mark.tagName}.${mark.getAttribute("class")} "${mark.textContent}": ${at.left} to ${at.right} in ${edge.left} to ${edge.right}`);
  }
  return found.join("; ");
}"""


@pytest.mark.parametrize("view", ["week", "days"])
@pytest.mark.parametrize("size,columns", [((839, 1000), 1), ((840, 1000), 2), ((820, 1180), 1), ((1180, 820), 2)])
def test_two_columns_start_at_a_window_of_840_px_and_nothing_is_cut(usage_shell, size, columns, view):
  """C4 (owner, 2026-12-24): from a window of 840 px, a tablet in landscape, the cards sit in two columns and each moves within
  its own; under it, a tablet in portrait, in one. The narrower columns cut nothing, the chart above all."""
  opened, expect = usage_shell
  page = opened(*size)
  chart = "pace" if view == "week" else "each"
  page.locator(f"#reef-tabs [data-own={view}]").click()
  in_order(page, expect, "week", "today", chart)
  side, wide = page.locator("nereus-usage .nk-card-column").nth(0), page.locator("nereus-usage .nk-card-column").nth(1)
  expect(side.locator("[data-card]")).to_have_count(3 if columns == 1 else 2)
  expect(wide.locator("[data-card]")).to_have_count(0 if columns == 1 else 1)
  expect(card(page, chart).locator(".corridor svg")).to_be_visible()
  shell.settled(page)
  expect(card(page, chart)).to_be_visible()
  shell.baseline.assert_no_overflow(page)
  cut = page.evaluate(CUT)
  assert cut == "", cut
  arrange(page)
  card(page, "week").locator("[data-card-control=down]").click()
  in_order(page, expect, "today", "week", chart)
  down = card(page, "week").locator("[data-card-control=down]")
  if columns == 2:
    # Last of its column: the chart, alone in the other one, has nowhere to go.
    expect(down).to_be_disabled()
    expect(card(page, chart).locator("[data-card-control=up]")).to_be_disabled()
    expect(card(page, chart).locator("[data-card-control=down]")).to_be_disabled()
    expect(wide.locator("[data-card]")).to_have_attribute("data-card", chart)
  else:
    down.click()
    in_order(page, expect, "today", chart, "week")


def redraw(page, change):
  """The screen draws another reading: change is JavaScript on `found`, what the last read gave."""
  page.locator("nereus-usage").evaluate(f"(node) => {{ const found = structuredClone(node.found); {change}; node.found = found; node.render(); }}")


FOCUS = "() => document.activeElement !== document.body && (document.activeElement.shadowRoot ? document.activeElement.shadowRoot.activeElement !== null : true)"


@pytest.mark.parametrize("back", ["menu", "browser"])
def test_leaving_the_screen_ends_the_arrange_mode(usage_shell, back):
  opened, expect = usage_shell
  page = opened(*PHONE)
  if back == "browser":
    # The menu keeps no history of its own: the screen's address and another's do.
    page.evaluate("location.hash = '#/usage/usage'")
    arrange(page)
    page.evaluate("location.hash = '#/profile/preferences'")
  else:
    arrange(page)
    shell.navigation.through_the_menu(page, 0)
  expect(page.locator("#reef-arrange")).to_be_hidden()
  if back == "browser":
    page.go_back()
  else:
    shell.navigation.through_the_menu(page, 1)
  expect(page.locator("#reef-arrange [data-arrange=start]")).to_be_visible()
  expect(page.locator("#reef-tabs [data-own=week]")).to_be_visible()
  expect(page.locator("#shell-fab-zone")).to_be_visible()
  expect(page.locator("nereus-usage [data-card-control=toggle][aria-expanded=true]")).to_have_count(3)


def test_the_fab_hides_only_when_the_bar_is_drawn(usage_shell):
  """A screen that says "on" but answers no arrange() has neither: no bar, and its FAB stays."""
  opened, expect = usage_shell
  page = opened(*PHONE)
  page.locator("nereus-usage").evaluate("""(node) => {
    node.arrange = null;
    node.dispatchEvent(new CustomEvent("nereus-heading", { bubbles: true, composed: true, detail: { arrange: "on" } }));
  }""")
  expect(page.locator("#reef-arrange")).to_be_hidden()
  expect(page.locator("#shell-fab-zone")).to_be_visible()
  expect(page.locator("#reef-tabs [data-own=week]")).to_be_visible()


def test_a_card_with_no_title_or_no_name_is_called_by_its_data(usage_shell):
  opened, _ = usage_shell
  page = opened(*PHONE)
  said = page.evaluate("""async () => {
    const { cardBoard } = await import("/card.js");
    const box = document.createElement("div");
    document.body.append(box);
    const board = cardBoard(box, { storage: () => null });
    board.draw(() => {
      const column = document.createElement("div"), bare = document.createElement("section"), plain = document.createElement("section"), title = document.createElement("h3");
      column.className = "nk-card-column";
      Object.assign(bare.dataset, { card: "bare", cardName: "Bare" });
      Object.assign(plain.dataset, { card: "plain", cardName: "Plain" });
      title.className = "nk-card-title";
      title.textContent = "A plain title";
      plain.append(title);
      column.append(bare, plain);
      box.replaceChildren(column);
    }, { screen: "s", own: ["bare", "plain"], lang: "en" });
    const shown = [box.textContent];
    board.arrange("start");
    shown.push(box.textContent);
    box.remove();
    return shown;
  }""")
  assert said == ["BareA plain title", "BarePlain"]


def test_the_focus_stays_when_what_held_it_goes(usage_shell):
  """Between two reads: the focused card goes, its toggle goes (today becomes a day off), the board goes (a failed read), and
  Done goes with it."""
  opened, expect = usage_shell
  page = opened(*PHONE)
  card(page, "today").locator("[data-card-control=toggle]").focus()
  redraw(page, "found.window.todayOff = 'Sick'")
  expect(card(page, "today").locator("[data-card-control=toggle]")).to_have_count(0)
  page.wait_for_function(FOCUS)
  redraw(page, "found.window.todayOff = null")
  card(page, "today").locator("[data-card-control=toggle]").focus()
  redraw(page, "found.window.todayGoal = null")
  expect(card(page, "today")).to_have_count(0)
  page.wait_for_function(FOCUS)
  card(page, "week").locator("[data-card-control=toggle]").focus()
  page.locator("nereus-usage").evaluate("(node) => { node.good = node.found; node.found = { problem: { message: 'no' } }; node.render(); }")
  expect(page.locator("nereus-usage [data-card]")).to_have_count(0)
  page.wait_for_function(FOCUS)
  page.locator("nereus-usage").evaluate("(node) => { node.found = node.good; node.render(); }")
  arrange(page)
  expect(page.locator("#reef-arrange [data-arrange=done]")).to_be_focused()
  page.locator("nereus-usage").evaluate("(node) => { node.found = { problem: { message: 'no' } }; node.render(); }")
  expect(page.locator("#reef-arrange")).to_be_hidden()
  expect(page.locator("#reef-tabs [data-own=week]")).to_be_focused()


def test_a_second_reset_is_said_again(usage_shell):
  opened, expect = usage_shell
  page = opened(*PHONE)
  arrange(page)
  reset, said = page.locator("#reef-arrange [data-arrange=reset]"), page.locator("nereus-usage .nk-card-said")
  reset.click()
  expect(said).to_have_text("Layout reset: the screen's own order, every card expanded")
  before = said.evaluate("(node) => node.textContent")
  reset.click()
  # A live region speaks when its words change.
  page.wait_for_function("(before) => document.querySelector('nereus-usage').shadowRoot.querySelector('.nk-card-said').textContent !== before", arg=before)
  expect(said).to_have_text("Layout reset: the screen's own order, every card expanded")


@pytest.mark.parametrize("how", ["mouse", "space"])
@pytest.mark.parametrize("control", ["up", "toggle"])
def test_a_press_that_straddles_a_read_is_not_lost(usage_shell, control, how):
  """The read's redraw waits for the press to end, as the lists' do (listrow.js's released), then draws what it brought."""
  opened, expect = usage_shell
  page = opened(*PHONE)
  if control == "up":
    arrange(page)
  button = card(page, "today").locator(f"[data-card-control={control}]")
  if how == "mouse":
    button.hover()
    page.mouse.down()
  else:
    button.focus()
    page.keyboard.down("Space")
  redraw(page, "found.window.used = 61.2")
  if how == "mouse":
    page.mouse.up()
  else:
    page.keyboard.up("Space")
  if control == "up":
    in_order(page, expect, "today", "week", "pace")
  else:
    expect(button).to_have_attribute("aria-expanded", "false")
  expect(card(page, "week").locator(".big")).to_have_text("62%")
