"""A screen takes the whole window by the person's choice (#4484, NDS NV6, nds/guidelines/navigation), in the real portal
(index.html, app.js, app.css, back.js, full.js) with a stand-in room: its own row holds the kit's full-screen button, and its
Live is a step of its own. On a phone and on a desktop: enter, then leave by the button, by the browser's back and by Escape,
each with the bars back and one more back out of the screen; full screen, Live and the room left in this order; another
screen has its bars; a reload; the choice kept; the phone's safe areas; the focus. NEREUS_SHOTS keeps pictures. Skips when
there is no browser."""
import importlib.machinery
import importlib.util
import pathlib

import pytest

HERE = pathlib.Path(__file__).resolve().parent


def load(name, path):
  loader = importlib.machinery.SourceFileLoader(name, str(path))
  module = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
  loader.exec_module(module)
  return module


navigation = load("portal_navigation_browser", HERE / "test_portal_navigation_browser.py")
portal_page = navigation.portal_page
rect = navigation.rect

PHONE, DESK = (390, 844), (1440, 900)
SIZES = pytest.mark.parametrize("size", [PHONE, DESK], ids=["phone", "desktop"])
BARS = ("#app-bar", "#status-bar")
ROOM, TIDE = "#/fixture/room", "#/ideas/tide"

# The stand-in room: a row of its own (Live, a dialog, the full-screen button), its messages, and what the shell told it.
SCREEN = """customElements.define("nereus-room", class extends HTMLElement {
  async connectedCallback() {
    const { fullButton } = await import(this.fullKit);
    const make = (name, className, text = "") => Object.assign(document.createElement(name), { className, textContent: text });
    const say = (detail) => this.dispatchEvent(new CustomEvent("nereus-heading", { bubbles: true, composed: true, detail }));
    const heard = make("output", "heard");
    const row = make("div", "row");
    Object.assign(row.style, { position: "sticky", top: "0", display: "flex", alignItems: "center", gap: "8px", padding: "8px 0", background: "var(--nereus-surface)" });
    const turn = fullButton(document, { lang: this.lang, press: (on) => say({ full: on ? "on" : "off" }) });
    const live = make("button", "nk-button live", "Live");
    live.type = "button";
    let on = false;
    const draw = (next) => {
      on = next;
      live.setAttribute("aria-pressed", String(on));
      say({ step: on ? "live" : null });
    };
    live.addEventListener("click", () => draw(!on));
    const dialog = document.createElement("dialog");
    const inside = make("button", "inside", "A choice");
    dialog.append(inside);
    const opens = make("button", "nk-button opens", "Details");
    opens.addEventListener("click", () => dialog.showModal());
    this.full = (state) => { heard.textContent += `full:${state} `; turn.set(state, this.lang); say({ full: state ? "on" : "off" }); };
    this.step = (id) => { heard.textContent += `step:${id} `; draw(id === "live"); };
    this.tab = () => {};
    const title = make("b", "", "ops");
    title.style.flex = "1";
    row.append(title, live, opens, turn.button);
    const messages = Array.from({ length: 24 }, (_, at) => make("p", "message", `Message ${at + 1}: the tests of the queue passed.`));
    this.replaceChildren(row, ...messages, heard, dialog);
    say({ tabs: [{ id: "room", label: "Room" }, { id: "people", label: "People" }], tab: "room", full: "off" });
  }
});
"""
ITEMS = [{"reef": "fixture", "tab": "Room", "element": "nereus-room", "module": "room.js", "icon": "waves", "source": SCREEN}, navigation.TIDE]


def on_room(opened, size, scheme="light", locale="en-US"):
  page = opened(ITEMS, width=size[0], height=size[1], scheme=scheme, locale=locale)
  # From another screen, by an address of its own: the one a second back gives.
  page.evaluate("(hash) => { window.location.hash = hash; }", TIDE)
  page.locator("nereus-tide").wait_for()
  page.evaluate("(hash) => { window.location.hash = hash; }", ROOM)
  page.locator('nereus-room [data-role="full"]').wait_for()
  return page


def full(page):
  return page.locator('nereus-room [data-role="full"]')


def settles(page, read, wanted, timeout_ms=3000):
  """Waits until read() gives what is wanted (the menu put away slides the content), polling from Python: the CSP refuses an eval."""
  got = None
  for _ in range(timeout_ms // 50):
    got = read()
    if got == wanted:
      return
    page.wait_for_timeout(50)
  raise AssertionError(f"{got} never became {wanted}")


def steps_are(page, wanted):
  settles(page, lambda: page.evaluate("history.length"), wanted)


def content_is(page, x, y, width, height):
  settles(page, lambda: rect(page, "main.card"), {"x": x, "y": y, "width": width, "height": height})


def bars_there(page, expect):
  expect(page.locator("html[data-full]")).to_have_count(0)
  for bar in (*BARS, "#reef-tabs"):
    expect(page.locator(bar)).to_be_visible()
  if page.viewport_size["width"] < 600:
    expect(page.locator("#tabs")).to_be_visible()


def whole(page, expect):
  expect(page.locator("html[data-full]")).to_have_count(1)
  for bar in (*BARS, "#reef-tabs"):
    expect(page.locator(bar)).to_be_hidden()
  width, height = page.viewport_size["width"], page.viewport_size["height"]
  if width < 600:
    expect(page.locator("#tabs")).to_be_hidden()
    content_is(page, 0, 0, width, height)
  else:
    content_is(page, 244, 0, width - 244, height)
  expect(page.locator("body")).to_have_css("--nereus-shell-bottom", "0px")


def one_back_leaves_the_screen(page, expect):
  page.go_back()
  expect(page.locator("nereus-tide")).to_be_visible()
  expect(page.locator("#app-bar")).to_be_visible()
  assert page.url.endswith(TIDE)


WAYS = {
  "button": lambda page: full(page).click(),
  "back": lambda page: page.go_back(),
  "escape": lambda page: page.keyboard.press("Escape"),
}


@SIZES
@pytest.mark.parametrize("way", WAYS)
def test_a_screen_enters_full_screen_and_each_way_out_gives_the_bars_back_and_leaves_no_step(portal_page, size, way):
  opened, expect = portal_page
  page = on_room(opened, size)
  bars_there(page, expect)
  before = page.evaluate("history.length")
  expect(full(page)).to_have_attribute("aria-label", "Full screen")
  # The focus stays on the button pressed, which has its new name.
  full(page).focus()
  page.keyboard.press("Enter")
  whole(page, expect)
  expect(full(page)).to_be_focused()
  expect(full(page)).to_have_attribute("aria-label", "Leave full screen")
  steps_are(page, before + 1)
  WAYS[way](page)
  bars_there(page, expect)
  expect(full(page)).to_be_focused()
  expect(full(page)).to_have_attribute("aria-label", "Full screen")
  assert page.url.endswith(ROOM)
  one_back_leaves_the_screen(page, expect)


@SIZES
def test_back_leaves_full_screen_then_the_screen_s_own_step_then_the_screen(portal_page, size):
  opened, expect = portal_page
  page = on_room(opened, size)
  live = page.locator("nereus-room .live")
  live.click()
  full(page).click()
  whole(page, expect)
  page.go_back()
  bars_there(page, expect)
  expect(live).to_have_attribute("aria-pressed", "true")
  page.go_back()
  expect(live).to_have_attribute("aria-pressed", "false")
  expect(page.locator("nereus-room .heard")).to_contain_text("full:false step:")
  one_back_leaves_the_screen(page, expect)


@SIZES
def test_another_screen_has_its_bars_and_the_way_back_is_full_again(portal_page, size):
  opened, expect = portal_page
  page = on_room(opened, size)
  full(page).click()
  whole(page, expect)
  if size == DESK:
    # The pinned menu stays: its row leads out of full screen, which the choice opens again on the way back.
    navigation.through_the_menu(page, "ideas")
  else:
    page.evaluate("(hash) => { window.location.hash = hash; }", TIDE)
  expect(page.locator("nereus-tide")).to_be_visible()
  expect(page.locator("html[data-full]")).to_have_count(0)
  expect(page.locator("#app-bar")).to_be_visible()
  if size == PHONE:
    page.go_back()
  else:
    navigation.through_the_menu(page, "fixture")
  whole(page, expect)


@SIZES
def test_a_reload_in_live_and_full_screen_opens_both_again_with_the_same_steps(portal_page, size):
  opened, expect = portal_page
  page = on_room(opened, size)
  page.locator("nereus-room .live").click()
  full(page).click()
  before = page.evaluate("history.length")
  page.reload()
  full(page).wait_for()
  whole(page, expect)
  expect(full(page)).to_have_attribute("aria-label", "Leave full screen")
  expect(page.locator("nereus-room .live")).to_have_attribute("aria-pressed", "true")
  steps_are(page, before)
  page.go_back()
  bars_there(page, expect)
  page.go_back()
  expect(page.locator("nereus-room .live")).to_have_attribute("aria-pressed", "false")
  one_back_leaves_the_screen(page, expect)


def test_escape_closes_what_is_over_the_screen_first(portal_page):
  opened, expect = portal_page
  page = on_room(opened, DESK)
  full(page).click()
  page.locator("nereus-room .opens").click()
  expect(page.locator("nereus-room .inside")).to_be_focused()
  page.keyboard.press("Escape")
  expect(page.locator("nereus-room .inside")).to_be_hidden()
  whole(page, expect)
  page.keyboard.press("Escape")
  bars_there(page, expect)


def test_ctrl_k_leaves_full_screen_and_opens_the_search(portal_page):
  opened, expect = portal_page
  page = on_room(opened, DESK)
  full(page).click()
  whole(page, expect)
  page.keyboard.press("Control+k")
  bars_there(page, expect)
  expect(page.locator("#jump-text")).to_be_focused()
  page.keyboard.press("Escape")
  one_back_leaves_the_screen(page, expect)


def test_the_phone_s_safe_areas_are_the_shell_s(portal_page):
  opened, expect = portal_page
  page = on_room(opened, PHONE)
  page.context.new_cdp_session(page).send("Emulation.setSafeAreaInsetsOverride", {"insets": {"top": 47, "bottom": 34, "left": 10, "right": 12}})
  full(page).click()
  expect(page.locator("html[data-full]")).to_have_count(1)
  content_is(page, 10, 47, 390 - 22, 844 - 81)


def test_a_menu_put_away_goes_with_its_button_and_the_words_are_in_portuguese(portal_page):
  opened, expect = portal_page
  page = on_room(opened, DESK, locale="pt-BR")
  expect(full(page)).to_have_attribute("aria-label", "Tela cheia")
  page.locator("#menu-pin").click()
  expect(page.locator('html[data-menu="away"]')).to_have_count(1)
  page.mouse.move(700, 500)
  full(page).click()
  expect(full(page)).to_have_attribute("aria-label", "Sair da tela cheia")
  expect(page.locator("#tabs")).to_be_hidden()
  content_is(page, 0, 0, 1440, 900)


@SIZES
@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_the_pictures(portal_page, size, scheme):
  opened, expect = portal_page
  page = on_room(opened, size, scheme)
  navigation.shot(page, f"full-{size[0]}-{scheme}-before")
  full(page).click()
  whole(page, expect)
  navigation.shot(page, f"full-{size[0]}-{scheme}-full")
