"""The item header's command bar (#3800, nds/components/item-header; the mockup docs/specs/portal-pattern/ship-reefs.html):
the entry's own page, made of the portal's modules, at 390 x 844, 1024, 1280 and 1440 px, light and dark. One height and one
gap for every control, the groups in order with a rule between them, no More while everything fits and Delete the first to
leave, the bar at the pane's top after a scroll (under the compact header on one pane, #3776), the fold, More and Close by keyboard, and a 44 px area for a finger.
Skips when there is no browser."""
import functools
import http.server
import importlib.machinery
import importlib.util
import pathlib
import threading

import pytest

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parents[2]
SIZES = [(390, 844), (1024, 900), (1280, 900), (1440, 900)]
FULL = ["Edit", "Purge", "Delete", "Show YAML", "Command", "Close"]


def load(name, path):
  loader = importlib.machinery.SourceFileLoader(name, str(path))
  module = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
  loader.exec_module(module)
  return module


navigation = load("portal_navigation", HERE / "test_portal_navigation_browser.py")


@pytest.fixture
def opened():
  """opened(size, theme) gives the entry's page at that size and theme; a script error on it fails the test."""
  pytest.importorskip("playwright")
  from playwright import sync_api
  handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(REPO))
  handler.log_message = lambda *_: None
  server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
  threading.Thread(target=server.serve_forever, daemon=True).start()
  errors = []
  with sync_api.sync_playwright() as playwright:
    browser = navigation.chromium(playwright)

    def at(size, theme="light"):
      page = browser.new_page(viewport={"width": size[0], "height": size[1]})
      page.on("pageerror", lambda error: errors.append(str(error)))
      page.goto(f"http://127.0.0.1:{server.server_address[1]}/nds/components/item-header/index.html?theme={theme}")
      page.wait_for_selector('[data-nds-state="one-pane"][data-panes] .nk-item-bar')
      return page, sync_api.expect

    yield at
    browser.close()
  server.shutdown()
  assert errors == []


# The controls the bar of a state shows, left to right, once it is drawn and nothing in it passes its right edge: each its
# word, its box and its form, and the rules between them; null until then.
BAR = """(state) => {
  const bar = document.querySelector(`[data-nds-state="${state}"] .nk-item-bar`);
  const drawn = [...bar.querySelectorAll("button, .nk-item-rule")].map((node) => {
    const at = node.getBoundingClientRect();
    const style = getComputedStyle(node);
    const touch = node.matches("button") ? parseFloat(getComputedStyle(node, "::before").height) : 0;
    return { rule: node.matches(".nk-item-rule"), fold: node.matches(".nk-item-widen"), word: node.textContent.trim(), left: at.left, right: at.right, middle: at.top + at.height / 2, height: at.height, touch,
      form: [style.display, style.borderTopWidth, style.borderTopColor === style.borderBottomColor, style.backgroundColor, style.fontSize].join(" ") };
  }).filter((each) => each.right > each.left);
  return drawn.length && drawn[drawn.length - 1].right <= bar.getBoundingClientRect().right + 0.5 ? drawn : null;
}"""


def bar_of(page, state):
  return page.locator(f'[data-nds-state="{state}"] .nk-item-bar')


def drawn_in(page, state):
  return page.wait_for_function(BAR, arg=state, timeout=5000).json_value()


def shape(drawn):
  return ["|" if each["rule"] else "fold" if each["fold"] else each["word"] for each in drawn]


@pytest.mark.parametrize("theme", ["light", "dark"])
@pytest.mark.parametrize("size", SIZES, ids=lambda size: str(size[0]))
def test_every_bar_has_one_height_one_gap_and_its_groups_in_order(opened, size, theme):
  page, expect = opened(size, theme)
  page.wait_for_function("(width) => document.documentElement.scrollWidth === width", arg=size[0])
  for state in ("beside-a-list", "does-not-fit", "reader", "one-pane"):
    drawn = drawn_in(page, state)
    buttons = [each for each in drawn if not each["rule"]]
    assert {each["height"] for each in buttons} == {28}, (state, drawn)
    assert {each["touch"] for each in buttons} == {44}, (state, drawn)
    assert max(each["middle"] for each in drawn) - min(each["middle"] for each in drawn) < 1, (state, drawn)
    # One form: a row of an icon and a word in a 1 px box with no fill; the fold is its glyph alone, with no fill either.
    assert {each["form"] for each in buttons if not each["fold"]} == {"flex 1px true rgba(0, 0, 0, 0) 13px"}, (state, drawn)
    assert all("rgba(0, 0, 0, 0)" in each["form"] for each in buttons), (state, drawn)
    gaps = {round(after["left"] - before["right"], 1) for before, after in zip(drawn, drawn[1:], strict=False)}
    assert gaps == {8}, (state, drawn)
    # What left is in the one order.
    shown = shape(drawn)
    one = state == "one-pane" or size[0] < 748
    expect(page.locator(f'[data-nds-state="{state}"]')).to_have_attribute("data-panes", "one" if one else "two")
    assert ("fold" in shown, "Close" in shown) == (not one, not one), (state, shown)
    known = [word for word in shown if word in FULL]
    assert known == [word for word in FULL if word in known], (state, shown)
    left = [word for word in (FULL[3:] if state == "reader" else FULL) if word not in known and not (one and word == "Close")]
    assert ("More" in shown) == bool(left), (state, shown)
    leaves = ["Delete", "Show YAML", "Command", "Purge"]
    assert sorted(left, key=leaves.index) == (leaves[1:] if state == "reader" else leaves)[:len(left)], (state, shown)


def test_with_room_for_all_there_is_no_more_and_the_rules_split_the_groups(opened):
  page, expect = opened((1440, 900))
  expect(bar_of(page, "beside-a-list").locator(".nk-item-more")).to_be_hidden()
  assert shape(drawn_in(page, "beside-a-list")) == ["fold", "|", "Edit", "Purge", "Delete", "|", "Show YAML", "Command", "Close"]
  assert shape(drawn_in(page, "reader")) == ["fold", "|", "Show YAML", "Command", "Close"]


def test_what_left_is_in_more_the_destructive_last_and_comes_back_with_the_room(opened):
  page, expect = opened((1440, 900))
  frame = page.locator('[data-nds-state="does-not-fit"]')
  more = frame.locator(".nk-item-more")
  more.focus()
  page.keyboard.press("Enter")
  items = page.locator(".nk-menu .nk-menu-item")
  expect(items.last).to_have_text("Delete")
  expect(items.last).to_have_attribute("data-danger", "")
  page.keyboard.press("Escape")
  expect(more).to_be_focused()
  # The list folded away gives the bar its room back.
  fold = frame.locator("[data-split-widen]")
  expect(fold).to_have_attribute("aria-label", "Hide the list")
  expect(fold).to_have_attribute("aria-expanded", "true")
  fold.focus()
  page.keyboard.press("Enter")
  expect(frame.locator(".nk-pane-list")).to_be_hidden()
  expect(fold).to_have_attribute("aria-label", "Show the list")
  expect(more).to_be_hidden()
  expect(frame.locator('[data-act="delete"]')).to_be_visible()
  page.keyboard.press("Enter")
  expect(frame.locator(".nk-pane-list")).to_be_visible()
  expect(more).to_be_visible()


def test_a_modal_opened_from_more_gives_the_focus_back_to_more(opened):
  page, expect = opened((390, 844))
  more = page.locator('[data-nds-state="one-pane"] .nk-item-more')
  more.click()
  page.locator('.nk-menu .nk-menu-item[data-id="yaml"]').click()
  expect(page.get_by_role("dialog")).to_contain_text("kind: Registry")
  page.keyboard.press("Escape")
  expect(page.get_by_role("dialog")).to_have_count(0)
  expect(more).to_be_focused()


@pytest.mark.parametrize("size", SIZES, ids=lambda size: str(size[0]))
def test_the_bar_stays_at_the_panes_top_while_the_header_scrolls_away(opened, size):
  page, _ = opened(size)
  for state in ("beside-a-list", "one-pane"):
    pane = page.locator(f'[data-nds-state="{state}"] .nk-pane-item')
    pane.evaluate("(node) => { node.scrollTop = node.scrollHeight; }")
    page.wait_for_function("""(state) => {
      const pane = document.querySelector(`[data-nds-state="${state}"] .nk-pane-item`);
      const one = pane.parentElement.dataset.panes === "one";
      const compact = pane.querySelector(".nk-item-compact > div");
      if (Boolean(compact) !== one || (one && Math.abs(compact.getBoundingClientRect().top - pane.getBoundingClientRect().top) >= 1)) {
        return false;
      }
      const top = (one ? compact.getBoundingClientRect().bottom : pane.getBoundingClientRect().top);
      return pane.scrollTop > 0 && Math.abs(pane.querySelector(".nk-item-bar").getBoundingClientRect().top - top) < 1 && pane.querySelector(".nk-item-title").getBoundingClientRect().bottom <= top;
    }""", arg=state)


def test_the_destructive_ones_take_the_error_colour_and_no_control_is_filled(opened):
  page, expect = opened((1440, 900))
  bar = bar_of(page, "beside-a-list")
  error = page.evaluate("""() => { const node = document.createElement("i"); node.style.color = "var(--nk-error)"; document.querySelector(".nk-item-bar").append(node); const color = getComputedStyle(node).color; node.remove(); return color; }""")
  for role in ('[data-role="purge"]', '[data-act="delete"]'):
    expect(bar.locator(role)).to_have_css("color", error)
  for word in ("Edit", "Close"):
    expect(bar.get_by_role("button", name=word)).to_have_css("background-color", "rgba(0, 0, 0, 0)")


def test_a_disabled_action_is_faint_in_more_and_is_not_picked(opened):
  page, expect = opened((1440, 900))
  frame = page.locator('[data-nds-state="does-not-fit"]')
  frame.locator('[data-act="delete"]').evaluate("(node) => { node.disabled = true; }")
  frame.locator(".nk-item-more").click()
  entry = page.locator('.nk-menu .nk-menu-item[data-id="delete"]')
  expect(entry).to_have_attribute("aria-disabled", "true")
  entry.dispatch_event("click")
  expect(page.locator(".nk-menu")).to_be_visible()


# A bar of its own beside the page's, too narrow for all it holds: probe.draw(name, item) opens an item in it, and probe.ran
# holds each action that ran, with the item it ran on.
PROBE = """async () => {
  const { itemHeader } = await import("/controllers/nereus-portal/static/item-header.js");
  const pane = document.createElement("section");
  pane.id = "probe";
  pane.style.width = "260px";
  document.body.prepend(pane);
  const header = itemHeader(document);
  pane.append(header.head, header.bar);
  const ran = [];
  const draw = (name, item) => {
    header.say({ close: "Close", back: "All" });
    header.name.textContent = name;
    const edit = document.createElement("button");
    edit.dataset.role = "edit";
    edit.dataset.icon = "edit";
    edit.textContent = "Edit";
    header.act({ item, primary: [edit], others: [{ id: "delete", label: "Delete", icon: "delete", danger: true, run: () => ran.push(item || name) }] });
  };
  // Once the menu closed, what was picked has run or never will: its click follows in the same turn.
  const settle = () => setTimeout(() => { pane.dataset.ran = ran.join(" "); });
  window.probe = { header, draw, ran, settle };
}"""


@pytest.mark.parametrize("before, after, ran", [
  ('"alpha"', '"alpha"', "alpha"),
  ('"alpha"', '"beta"', ""),
  ('"laptop", "id-1"', '"laptop", "id-1"', "id-1"),
  ('"laptop", "id-1"', '"laptop", "id-2"', ""),
], ids=["same", "another", "same id", "same name, another id"])
def test_an_action_picked_in_more_never_runs_on_another_item(opened, before, after, ran):
  """A redraw while More is open may show another item: the first of the list, when the one opened is gone."""
  page, expect = opened((1280, 900))
  page.evaluate(PROBE)
  page.evaluate(f"probe.draw({before})")
  page.locator("#probe .nk-item-more").click()
  page.evaluate(f"probe.draw({after})")
  page.locator('.nk-menu .nk-menu-item[data-id="delete"]').click()
  expect(page.locator(".nk-menu")).to_have_count(0)
  page.evaluate("probe.settle()")
  expect(page.locator("#probe")).to_have_attribute("data-ran", ran)


def test_an_action_picked_in_more_of_an_item_that_closed_does_not_run(opened):
  page, expect = opened((1280, 900))
  page.evaluate(PROBE)
  page.evaluate('probe.draw("alpha")')
  page.locator("#probe .nk-item-more").click()
  page.evaluate("probe.header.head.hidden = true")
  page.locator('.nk-menu .nk-menu-item[data-id="delete"]').click()
  expect(page.locator(".nk-menu")).to_have_count(0)
  page.evaluate("probe.settle()")
  expect(page.locator("#probe")).to_have_attribute("data-ran", "")


def test_the_bar_is_named_after_the_item_shown_whatever_the_order_a_screen_writes_it(opened):
  page, expect = opened((1280, 900))
  page.evaluate(PROBE)
  page.evaluate('probe.draw("gamma")')
  # Once the first measure of the bar's size ran: a name of the same size makes no other.
  page.evaluate("new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done)))")
  page.evaluate('probe.header.name.textContent = "delta"')
  expect(page.locator("#probe .nk-item-bar")).to_have_attribute("aria-label", "Commands of delta")
