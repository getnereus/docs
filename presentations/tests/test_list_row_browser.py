"""The NDS's list row (#3406, nds/components/list-row; the mockup docs/specs/0017-user-onboarding/project-picker-v2.html,
items 14, 16 and 17 and gesture B) in the real portal, on the Teams screen's stand-in API (test_teams_browser.py): on a
phone a swipe to the left slides the whole row and uncovers its actions (Resend, then Revoke, the destructive last), one
row open at a time, a tap elsewhere closes it, and an action runs as the item's own; a long press opens the same actions
in the kit's menu; on a desktop a hover shows them; the swipe hint plays on the first row only without reduced motion and
counts on the device; the menu's pin is the panel button; an item's facts fold on a phone and the choice is kept. Also
the NDS's own page (nds/components/list-row/index.html), served as the docs site serves it. Skips when there is no
browser."""
import contextlib
import functools
import http.server
import pathlib
import re
import threading

import pytest

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parents[2]


def load(name, path):
  import importlib.machinery
  import importlib.util
  loader = importlib.machinery.SourceFileLoader(name, str(path))
  module = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
  loader.exec_module(module)
  return module


teams = load("teams_browser", HERE / "test_teams_browser.py")
still_page = teams.still_page
Stand, opened_on, PHONE, DESK, PAYMENTS = teams.Stand, teams.opened_on, teams.PHONE, teams.DESK, teams.PAYMENTS
FIRST = '#teams-rows .nk-swipe[data-key="inv-1ab2cd"]'
SECOND = '#teams-rows .nk-swipe[data-key="inv-3oc4ll"]'


@contextlib.contextmanager
def timers_held(page):
  """The page's timers stand still inside: the long press's (550 ms from the pointer down) never opens the menu between a
  gesture's down and its first move, however slow the machine is (#4502). The page's date stays the one it had."""
  now = page.evaluate("new Date().toISOString()")
  page.clock.set_fixed_time(now)
  page.clock.pause_at(now)
  yield
  page.clock.resume()


def swipe(page, selector, dx):
  box = page.locator(selector).bounding_box()
  y = box["y"] + box["height"] / 2
  x = box["x"] + box["width"] - 40
  page.mouse.move(x, y)
  with timers_held(page):
    page.mouse.down()
    for step in range(1, 9):
      page.mouse.move(x + dx * step / 8, y + 2)
    page.mouse.up()


def test_a_swipe_left_uncovers_the_row_s_actions_one_row_at_a_time_and_a_tap_elsewhere_closes_it(still_page):
  opened, expect = still_page
  stand = Stand()
  page = opened_on(opened, stand, PHONE, route="#/teams/invitations")
  first = page.locator(FIRST)
  expect(first.locator(".nk-swipe-acts button")).to_have_text(["Details", "Copy a new link", "Resend", "Revoke"])
  expect(first.locator(".nk-swipe-acts button").last).to_have_attribute("data-danger", "")
  # The row says its long press (or Shift+F10) opens a menu.
  expect(first.locator(".nk-pane-row")).to_have_attribute("aria-haspopup", "menu")
  swipe(page, FIRST, -160)
  expect(first).to_have_attribute("data-open", "")
  expect(first.locator(".nk-swipe-acts button").first).to_be_visible()
  # The swipe chose nothing: the list stays.
  expect(page.locator("#teams-split")).to_have_attribute("data-pane", "list")
  swipe(page, SECOND, -160)
  expect(page.locator(SECOND)).to_have_attribute("data-open", "")
  expect(first).not_to_have_attribute("data-open", "")
  page.locator("#teams-filter").click()
  expect(page.locator("#teams-rows .nk-swipe[data-open]")).to_have_count(0)
  # An action runs as the item's own: Revoke asks first, with the command.
  swipe(page, FIRST, -160)
  page.locator(f"{FIRST} .nk-swipe-acts button", has_text="Revoke").click()
  page.locator(".nk-dialog").locator('[data-act="cli"]').click()
  expect(page.locator(".nk-cli .nk-term")).to_contain_text("nereus invitation delete inv-1ab2cd")
  page.keyboard.press("Escape")
  expect(page.locator(".nk-cli")).to_have_count(0)
  page.locator('.nk-dialog [data-act="ok"]').click()
  expect(page.locator(FIRST)).to_have_count(0)


def test_a_long_press_opens_the_row_s_actions_in_the_kit_s_menu(still_page):
  opened, expect = still_page
  stand = Stand()
  page = opened_on(opened, stand, PHONE, route="#/teams/invitations")
  box = page.locator(FIRST).bounding_box()
  page.mouse.move(box["x"] + 60, box["y"] + box["height"] / 2)
  page.mouse.down()
  # Held until the menu is there, not for a time (#4502).
  expect(page.locator(".nk-menu .nk-menu-item").first).to_be_visible()
  page.mouse.up()
  expect(page.locator(".nk-menu .nk-menu-item")).to_have_text(["Details", "Copy a new link", "Resend", "Revoke"])
  expect(page.locator("#teams-split")).to_have_attribute("data-pane", "list")
  page.locator(".nk-menu .nk-menu-item", has_text="Resend").click()
  # On the list's pane the item is not shown: the snack says it was sent.
  expect(page.locator(".nk-snack")).to_be_visible()
  assert len(stand.sent("PUT", "/v1/authentication/invitations/inv-1ab2cd")) == 1


def test_a_row_s_details_open_the_invitation_and_its_copy_link_makes_a_new_one_after_a_confirm(still_page):
  """#3383: the row's Details opens the invitation; Copy link, with no link held, asks first, resends and copies."""
  opened, expect = still_page
  stand = Stand()
  page = opened_on(opened, stand, PHONE, route="#/teams/invitations")
  swipe(page, FIRST, -160)
  page.locator(f"{FIRST} .nk-swipe-acts button", has_text="Details").click()
  expect(page.locator("#teams-split")).to_have_attribute("data-pane", "item")
  expect(page.locator("#teams-name")).to_have_text("eli@example.com")
  page.locator("#app-back").click()
  expect(page.locator("#teams-split")).to_have_attribute("data-pane", "list")
  expect(page.locator(FIRST)).to_be_visible()
  swipe(page, FIRST, -160)
  page.locator(f"{FIRST} .nk-swipe-acts button", has_text="Copy a new link").click()
  page.locator(".nk-dialog").locator('[data-act="cli"]').click()
  expect(page.locator(".nk-cli .nk-term")).to_contain_text("nereus invitation apply inv-1ab2cd")
  page.keyboard.press("Escape")
  expect(page.locator(".nk-cli")).to_have_count(0)
  page.locator('.nk-dialog [data-act="ok"]').click()
  teams.until(page, "window.__copied.length === 1")
  assert len(stand.sent("PUT", "/v1/authentication/invitations/inv-1ab2cd")) == 1


def test_a_refused_copy_from_the_row_opens_the_invitation_with_its_card_focused(still_page):
  """#3383: the browser refuses the clipboard after the new link is made: the screen opens the invitation, whose card the
  snack names, and focuses it."""
  opened, expect = still_page
  stand = Stand()
  page = opened_on(opened, stand, PHONE, route="#/teams/invitations")
  page.evaluate("Object.defineProperty(navigator, 'clipboard', { configurable: true, value: { writeText: async () => { throw new Error('refused'); } } })")
  swipe(page, FIRST, -160)
  expect(page.locator(f"{FIRST} .nk-swipe-acts button", has_text="Copy a new link")).to_have_count(1)
  page.locator(f"{FIRST} .nk-swipe-acts button", has_text="Copy a new link").click()
  page.locator('.nk-dialog [data-act="ok"]').click()
  expect(page.locator(".nk-snack")).to_contain_text("The link was not copied")
  expect(page.locator("#teams-split")).to_have_attribute("data-pane", "item")
  card = page.locator("#teams-one .teams-links")
  expect(card).to_be_visible()
  expect(card).to_be_focused()


def test_on_a_desktop_a_hover_shows_the_row_s_actions(still_page):
  opened, expect = still_page
  page = opened_on(opened, Stand(), DESK, route="#/teams/invitations")
  acts = page.locator(f"{FIRST} .nk-swipe-acts")
  expect(acts).to_be_hidden()
  page.locator(FIRST).hover()
  expect(acts).to_be_visible()
  # Details stays for the phone and the keyboard; the hover hides it, the row's click opens the details.
  expect(acts.locator("button")).to_have_count(4)
  expect(acts.locator("button:visible")).to_have_count(3)
  expect(acts.locator("button:visible").first).to_have_attribute("title", "Copy a new link")
  # Hover away: hidden again.
  page.locator("#teams-filter").hover()
  expect(acts).to_be_hidden()
  # In the Tab order on a desktop; narrowed to a phone with no new draw, out of it, and back in when widened again.
  attributes = lambda value: [teams.attributes_are(expect, page.locator(f"{FIRST} .nk-swipe-act"), "tabindex", [value] * 4)]
  attributes("0")
  page.set_viewport_size({"width": 590, "height": 844})
  attributes("-1")
  page.set_viewport_size({"width": 700, "height": 844})
  attributes("0")


def test_the_hint_plays_on_the_first_row_only_without_reduced_motion_and_counts_on_the_device(still_page):
  opened, expect = still_page
  page = opened_on(opened, Stand(), PHONE, route="#/teams/invitations")
  # Reduced motion (the fixture's): no hint, nothing counted.
  expect(page.locator("#teams-rows .nk-swipe[data-hint]")).to_have_count(0)
  page.wait_for_function("() => localStorage.getItem('nereus.listRow.hint') === null")
  page.emulate_media(reduced_motion="no-preference")
  page.evaluate("location.hash = '#/teams/teams'")
  page.locator('#teams-rows [data-kind="team"]').first.wait_for()
  page.evaluate("location.hash = '#/teams/invitations'")
  page.wait_for_function("() => localStorage.getItem('nereus.listRow.hint') === '1'")
  # A swipe ends the hints on this device.
  swipe(page, FIRST, -160)
  page.wait_for_function("() => localStorage.getItem('nereus.listRow.hint') === '3'")


def test_the_menu_s_pin_is_the_panel_button_on_the_left(still_page):
  opened, expect = still_page
  page = opened_on(opened, Stand(), DESK)
  pin = page.locator("#menu-pin")
  expect(pin).to_have_class("menu-pin nk-panel-button")
  expect(pin).to_have_attribute("data-side", "left")
  expect(pin.locator("svg .nk-panel-strip")).to_have_count(1)
  expect(pin).to_have_attribute("aria-expanded", "true")
  pin.click()
  expect(pin).to_have_attribute("aria-expanded", "false")


def test_an_item_s_facts_fold_on_a_phone_open_on_a_desktop_and_the_choice_is_kept(still_page):
  opened, expect = still_page
  stand = Stand()
  page = opened_on(opened, stand, PHONE, route=f"#/teams/teams/{PAYMENTS}")
  toggle = page.locator("#teams-one .nk-facts-toggle")
  expect(toggle).to_have_attribute("aria-expanded", "false")
  expect(page.locator("#teams-facts")).to_be_hidden()
  toggle.click()
  expect(page.locator("#teams-facts")).to_be_visible()
  page.reload()
  page.locator("#teams-facts").wait_for()
  expect(page.locator("#teams-one .nk-facts-toggle")).to_have_attribute("aria-expanded", "true")
  desk = opened_on(opened, Stand(), DESK, route=f"#/teams/teams/{PAYMENTS}")
  expect(desk.locator("#teams-one .nk-facts-toggle")).to_be_hidden()
  expect(desk.locator("#teams-facts")).to_be_visible()


@pytest.fixture
def nds_url():
  handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(REPO))
  handler.log_message = lambda *_: None
  server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
  threading.Thread(target=server.serve_forever, daemon=True).start()
  yield f"http://127.0.0.1:{server.server_address[1]}/nds/components/list-row/index.html"
  server.shutdown()


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_the_nds_page_shows_the_row_closed_and_chosen_and_swipes_on_a_phone(nds_url, scheme):
  pytest.importorskip("playwright")
  from playwright import sync_api
  with sync_api.sync_playwright() as playwright:
    browser = teams.org.baseline.navigation.chromium(playwright)
    page = browser.new_page(viewport={"width": 390, "height": 844}, color_scheme=scheme, reduced_motion="reduce")
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(f"{nds_url}?theme={scheme}")
    expect = sync_api.expect
    expect(page.locator("html")).to_have_attribute("data-theme", scheme)
    expect(page.locator(".nk-swipe .nk-pane-row[aria-current=true]")).to_have_count(2)
    # The tree's form (#4011): the parent's chevron folds what is under it.
    tree = page.locator('[data-nds-state="tree"] .nk-tree-row')
    expect(tree).to_have_count(4)
    page.locator("button.nk-tree-fold").first.click()
    expect(page.locator("button.nk-tree-fold").first).to_have_attribute("aria-expanded", "false")
    expect(tree).to_have_count(2)
    expect(page.locator('[data-nds-state="tree-flat"] .nk-tree-fold')).to_have_count(0)
    swipe(page, ".nk-swipe >> nth=0", -160)
    expect(page.locator(".nk-swipe").first).to_have_attribute("data-open", "")
    gallery = browser.new_page(viewport={"width": 1440, "height": 900})
    gallery.on("pageerror", lambda error: errors.append(str(error)))
    gallery.goto(nds_url)
    expect(gallery.locator("iframe")).to_have_count(4)
    browser.close()
    assert errors == []


# What iOS needs to raise no "Select | Select All" callout on a long press (#3437): nothing under the finger is
# selectable, the text children included; while the press is held the page around it is not either (iOS offers the
# page's own selection when the element under the finger has none); the selection a press would start, its context
# menu and the touchend after the press opened the menu all have their default prevented, so no callout and no click.
GUARD = """([x, y]) => {
  const at = document.elementFromPoint(x, y);
  const unselectable = (each) => {
    const style = getComputedStyle(each);
    return style.userSelect === "none" && style.webkitUserSelect === "none";
  };
  const cancelled = (type) => {
    const event = new Event(type, { bubbles: true, cancelable: true });
    at.dispatchEvent(event);
    return event.defaultPrevented;
  };
  return {
    at: at.className,
    text: [at, ...at.querySelectorAll("*")].every(unselectable),
    row: [...at.closest(".nk-swipe").querySelectorAll("*")].every(unselectable),
    page: unselectable(document.documentElement) && unselectable(document.body),
    selectstart: cancelled("selectstart"),
  };
}"""


def long_press_guards(page, expect, selector, name):
  text = page.locator(f"{selector} {name}")
  box = text.bounding_box()
  point = [box["x"] + 4, box["y"] + box["height"] / 2]
  # Before the press the page keeps its own selection; the element the press lands on is the row's text.
  before = page.evaluate(GUARD, point)
  assert before["at"] == name.lstrip(".")
  assert before["text"] and before["row"]
  assert not before["page"]
  page.mouse.move(*point)
  page.mouse.down()
  held = page.evaluate(GUARD, point)
  assert held == {"at": name.lstrip("."), "text": True, "row": True, "page": True, "selectstart": True}
  expect(page.locator(".nk-menu .nk-menu-item").first).to_be_visible()
  # The touchend (and the context menu iOS may send) after the press opened the menu are cancelled.
  cancelled = page.evaluate("""([x, y]) => ["touchend", "contextmenu"].map((type) => {
    const event = new Event(type, { bubbles: true, cancelable: true });
    document.elementFromPoint(x, y).closest(".nk-swipe, body").dispatchEvent(event);
    return event.defaultPrevented;
  })""", point)
  page.mouse.up()
  assert cancelled == [True, True]
  # Let go, the page's text is selectable again.
  page.wait_for_function("() => getComputedStyle(document.body).userSelect !== 'none'")


def test_a_long_press_raises_no_selection_or_callout_in_the_teams_list(still_page):
  opened, expect = still_page
  page = opened_on(opened, Stand(), PHONE, route="#/teams/invitations")
  long_press_guards(page, expect, FIRST, ".nk-pane-row-name")


def test_a_long_press_raises_no_selection_or_callout_on_the_nds_page(nds_url):
  pytest.importorskip("playwright")
  from playwright import sync_api
  with sync_api.sync_playwright() as playwright:
    browser = teams.org.baseline.navigation.chromium(playwright)
    page = browser.new_page(viewport={"width": 390, "height": 844}, reduced_motion="reduce")
    page.goto(f"{nds_url}?theme=light")
    long_press_guards(page, sync_api.expect, '.nk-swipe[data-key="checkout"]', ".nk-pane-row-name")
    browser.close()


def middle(page, selector):
  box = page.locator(selector).bounding_box()
  return [box["x"] + 60, box["y"] + box["height"] / 2]


def fire(page, selector, script):
  return page.evaluate(f"(at) => {{ const target = document.querySelector(at); {script} }}", selector)


def test_a_cancelled_press_the_scroll_s_path_leaves_the_page_selectable_again(still_page):
  opened, expect = still_page
  page = opened_on(opened, Stand(), PHONE, route="#/teams/invitations")
  html = page.locator("html")
  for cancel in [
    "target.dispatchEvent(new PointerEvent('pointercancel', { pointerId: 1, bubbles: true }));",
    "target.dispatchEvent(new Event('touchcancel', { bubbles: true }));",
  ]:
    page.mouse.move(*middle(page, FIRST))
    page.mouse.down()
    expect(html).to_have_attribute("data-nk-press", "")
    fire(page, FIRST, cancel)
    expect(html).not_to_have_attribute("data-nk-press", "")
    page.wait_for_function("() => getComputedStyle(document.body).userSelect !== 'none'")
    page.mouse.up()
    # The press was cancelled, so its release is a tap that opens the item: back to the list.
    page.evaluate("location.hash = '#/teams/invitations'")
    expect(page.locator("#teams-split")).to_have_attribute("data-pane", "list")


def test_a_second_finger_s_release_keeps_the_mark_and_a_stray_mark_heals_on_the_next_release(still_page):
  opened, expect = still_page
  page = opened_on(opened, Stand(), PHONE, route="#/teams/invitations")
  html = page.locator("html")
  page.mouse.move(*middle(page, FIRST))
  page.mouse.down()
  fire(page, FIRST, "target.dispatchEvent(new PointerEvent('pointerup', { pointerId: 99, isPrimary: false, bubbles: true }));")
  expect(html).to_have_attribute("data-nk-press", "")
  page.mouse.up()
  expect(html).not_to_have_attribute("data-nk-press", "")
  # A mark left with no press (its release lost) goes at the next release anywhere.
  page.evaluate("() => document.documentElement.setAttribute('data-nk-press', '')")
  fire(page, "#teams-filter", "target.dispatchEvent(new PointerEvent('pointerup', { pointerId: 7, bubbles: true }));")
  expect(html).not_to_have_attribute("data-nk-press", "")


def test_a_long_press_released_long_after_the_menu_opened_does_not_open_the_row_3458(still_page):
  opened, expect = still_page
  page = opened_on(opened, Stand(), PHONE, route="#/teams/invitations")
  text = page.locator(f"{FIRST} .nk-pane-row-name")
  box = text.bounding_box()
  page.mouse.move(box["x"] + 4, box["y"] + box["height"] / 2)
  page.mouse.down()
  expect(page.locator(".nk-menu .nk-menu-item").first).to_be_visible()
  # The hold itself: the release comes well past the 400 ms the click used to be swallowed for (#3458).
  page.wait_for_timeout(700)
  page.mouse.up()
  expect(page.locator(".nk-menu .nk-menu-item").first).to_be_visible()
  expect(page).to_have_url(re.compile(r"#/teams/invitations$"))


def test_after_a_long_press_a_tap_on_a_menu_item_runs_it_and_the_next_presses_guard_the_same(still_page):
  opened, expect = still_page
  stand = Stand()
  page = opened_on(opened, stand, PHONE, route="#/teams/invitations")
  long_press_guards(page, expect, FIRST, ".nk-pane-row-name")
  # The press's own touchend was cancelled above; the tap on an item is not.
  item = '.nk-menu .nk-menu-item[data-id="resend"]'
  assert not fire(page, item, "const event = new Event('touchend', { bubbles: true, cancelable: true }); target.dispatchEvent(event); return event.defaultPrevented;")
  page.locator(item).click()
  expect(page.locator(".nk-snack")).to_be_visible()
  assert len(stand.sent("PUT", "/v1/authentication/invitations/inv-1ab2cd")) == 1
  # A second row, then the first again after its press was let go: the same guards.
  long_press_guards(page, expect, SECOND, ".nk-pane-row-name")
  page.keyboard.press("Escape")
  expect(page.locator(".nk-menu")).to_have_count(0)
  long_press_guards(page, expect, FIRST, ".nk-pane-row-name")


# The other lists of the portal that swipe to their actions (#3430): each row's are what the mockup v2 draws on it and the
# item's own header or menu already does, so the same right gives them and the same request runs them.
org, projects = teams.org, load("projects_browser", HERE / "test_projects_browser.py")
CAN = {("members", teams.PAY): (200, org.ADMIN_BINDING), ("teams", teams.PAY): (200, {"allowed": True})}


def row_of(screen, key):
  return f'#{screen}-rows .nk-swipe[data-key="{key}"]'


# Per list: its stand, its screen, how it opens, a row, and the row's actions in English and in pt-BR.
LISTS = {
  "members": (lambda: Stand(can=CAN), "teams", teams.opened_on, f"#/teams/open/{PAYMENTS}/members", "bruno",
    ["Make lead", "Remove from team"], ["Tornar lead", "Remover do time"]),
  "teams": (lambda: Stand(can=CAN), "teams", teams.opened_on, "#/teams", PAYMENTS, ["Edit"], ["Editar"]),
  "projects": (org.org_stand, "projects", projects.opened_on, "#/projects", org.API,
    ["New environment", "Make active"], ["Novo environment", "Tornar ativo"]),
  "sub-projects": (org.org_stand, "projects", projects.opened_on, f"#/projects/open/{org.PAY}/sub-projects", org.API,
    ["New environment", "Make active"], ["Novo environment", "Tornar ativo"]),
  "organizations": (org.org_stand, "org", org.opened_on, "#/organizations", org.ORG, ["Open"], ["Abrir"]),
  "organization-projects": (org.org_stand, "org", org.opened_on, org.OPENED, org.API,
    ["New environment", "Make active"], ["Novo environment", "Tornar ativo"]),
}


def press_long(page, selector):
  page.mouse.move(*middle(page, selector))
  page.mouse.down()
  page.locator(".nk-menu .nk-menu-item").first.wait_for()
  page.mouse.up()


@pytest.mark.parametrize("lang", ["en", "pt-BR"])
@pytest.mark.parametrize("kind", LISTS)
def test_every_list_s_row_swipes_to_its_actions_and_a_long_press_opens_the_same_menu_3430(still_page, kind, lang):
  opened, expect = still_page
  make, screen, open_on, route, key, english, portuguese = LISTS[kind]
  words = english if lang == "en" else portuguese
  page = open_on(opened, make(), PHONE, route=route)
  if lang != "en":
    page.evaluate("window.localStorage.setItem('nereus.language', 'pt-BR')")
    page.reload()
  row, split = row_of(screen, key), page.locator(f"#{screen}-split")
  acts = page.locator(f"{row} .nk-swipe-acts button")
  expect(acts).to_have_text(words)
  expect(page.locator(f"{row} > .nk-pane-row")).to_have_attribute("aria-haspopup", "menu")
  # Out of the Tab order while the row is closed; the swipe opens them, whole, and chooses nothing.
  expect(acts.first).to_have_attribute("tabindex", "-1")
  swipe(page, row, -200)
  expect(page.locator(row)).to_have_attribute("data-open", "")
  expect(acts.first).to_have_attribute("tabindex", "0")
  expect(split).to_have_attribute("data-pane", "list")
  # No label is cut inside its action.
  page.wait_for_function("(at) => [...document.querySelectorAll(at)].every((each) => each.scrollWidth <= each.clientWidth && each.scrollHeight <= each.clientHeight)", arg=f"{row} .nk-swipe-act")
  # A tap on the open row closes it and chooses nothing.
  page.locator(f"{row} > .nk-pane-row").click(position={"x": 100 if len(words) == 1 else 180, "y": 20})
  expect(page.locator(row)).not_to_have_attribute("data-open", "")
  expect(split).to_have_attribute("data-pane", "list")
  # The page's own scroll up or down opens nothing and stays the browser's.
  expect(page.locator(row)).to_have_css("touch-action", "pan-y")
  x, y = middle(page, row)
  page.mouse.move(x, y)
  with timers_held(page):
    page.mouse.down()
    page.mouse.move(x - 12, y + 60, steps=6)
    page.mouse.up()
  expect(page.locator(row)).not_to_have_attribute("data-open", "")
  press_long(page, row)
  expect(page.locator(".nk-menu .nk-menu-item")).to_have_text(words)
  page.keyboard.press("Escape")
  expect(page.locator(".nk-menu")).to_have_count(0)
  # A tap still chooses the row.
  page.locator(f"{row} > .nk-pane-row").click()
  expect(split).to_have_attribute("data-pane", "item")


def tap(page, row, label):
  page.locator(f"{row} .nk-swipe-acts button", has_text=label).wait_for(state="attached")
  swipe(page, row, -200)
  page.locator(f"{row} .nk-swipe-acts button", has_text=label).click()


def test_a_member_s_row_makes_the_lead_and_removes_or_leaves_with_the_item_s_confirm_3430(still_page):
  opened, expect = still_page
  stand = Stand(can=CAN)
  page = opened_on(opened, stand, PHONE, route=f"#/teams/open/{PAYMENTS}/members")
  bruno, me = row_of("teams", "bruno"), row_of("teams", "dora-lima")
  release = stand.hold("PUT", f"/v1/teams/members/{PAYMENTS}.bruno")
  tap(page, bruno, "Make lead")
  ok(page)
  expect(page.locator('.nk-dialog [data-act="ok"]')).to_have_attribute("aria-busy", "true")
  release.set()
  expect(ends(page, "saved")).to_have_accessible_name("bruno is now Lead of payments")
  expect(page.locator(".nk-dialog")).to_have_count(0)
  assert stand.sent("PUT", f"/v1/teams/members/{PAYMENTS}.bruno") == [{"spec": {"team": PAYMENTS, "user": "bruno", "kind": "person", "position": "tech-lead"}, "mustNotExist": False}]
  tap(page, bruno, "Remove from team")
  page.locator('.nk-dialog [data-act="cancel"]').click()
  expect(page.locator(".nk-dialog")).to_have_count(0)
  assert stand.sent("DELETE", f"/v1/teams/members/{PAYMENTS}.bruno") == []
  tap(page, bruno, "Remove from team")
  page.locator('.nk-dialog [data-act="ok"]').click()
  expect(ends(page, "saved")).to_have_accessible_name("bruno removed from payments")
  expect(page.locator(".nk-dialog")).to_have_count(0)
  expect(page.locator(bruno)).to_have_count(0)
  assert stand.sent("DELETE", f"/v1/teams/members/{PAYMENTS}.bruno") == [None]
  # One's own row leaves.
  expect(page.locator(f"{me} .nk-swipe-acts button")).to_have_text(["Remove as lead", "Leave team"])
  tap(page, me, "Leave team")
  expect(page.locator(".nk-dialog")).to_be_visible()
  page.locator('.nk-dialog [data-act="ok"]').click()
  expect(ends(page, "saved")).to_have_accessible_name("You left payments")
  assert len(stand.sent("DELETE", f"/v1/teams/teams/{PAYMENTS}/membership")) == 1


def test_a_refused_remove_from_a_phone_s_row_says_why_on_the_list_3430(still_page):
  opened, expect = still_page
  stand = Stand(can=CAN)
  stand.answers[("DELETE", f"/v1/teams/members/{PAYMENTS}.bruno")] = org.FORBIDDEN
  page = opened_on(opened, stand, PHONE, route=f"#/teams/open/{PAYMENTS}/members")
  bruno = row_of("teams", "bruno")
  tap(page, bruno, "Remove from team")
  page.locator('.nk-dialog [data-act="ok"]').click()
  # A refusal (#3516, NDS M2): what, why and, since it is another person's right, who to ask.
  said = ends(page, "failed").locator("h2, p")
  expect(said).to_have_text(["bruno was not removed from payments", re.compile("only the tech-lead of the team payments"), "Ask a tech-lead of payments, or an administrator."])
  expect(page.locator("#teams-split")).to_have_attribute("data-pane", "list")
  ends(page, "failed").locator('[data-act="form"]').click()
  page.locator(".nk-dialog .cancel").click()
  expect(page.locator(f"{bruno} .nk-swipe-acts button").last).to_be_enabled()


def test_on_a_desktop_a_refusal_from_another_row_names_it_never_in_the_chosen_item_3430(still_page):
  opened, expect = still_page
  stand = Stand(can=CAN)
  stand.answers[("DELETE", f"/v1/teams/members/{PAYMENTS}.bruno")] = org.FORBIDDEN
  stand.answers[("DELETE", "/v1/authentication/invitations/inv-7qk2m4")] = (403, {"error": {"code": "Forbidden", "message": "not yours to revoke"}})

  def refused(row, label, said):
    page.locator(row).hover()
    page.locator(f"{row} .nk-swipe-act", has_text=label).click()
    page.locator('.nk-dialog [data-act="ok"]').click()
    expect(ends(page, "failed")).to_have_accessible_name(said[0])
    expect(ends(page, "failed").locator("p").first).to_have_text(re.compile(said[1]))
    expect(page.locator("#teams-main .teams-notice[data-tone=error]")).to_have_count(0)

  page = opened_on(opened, stand, DESK, route=f"#/teams/open/{PAYMENTS}/members")
  # The first row is chosen by itself; the refused one is another.
  expect(page.locator("#teams-name")).to_have_text("dora-lima")
  refused(row_of("teams", "bruno"), "Remove from team", ("bruno was not removed from payments", "only the tech-lead of the team payments"))
  page = opened_on(opened, stand, DESK, route="#/teams/invitations/inv-1ab2cd")
  expect(page.locator("#teams-name")).to_have_text("eli@example.com")
  refused(row_of("teams", "inv-7qk2m4"), "Revoke", ("The invitation of inv-7qk2m4 was not revoked", "^not yours to revoke$"))
  # From the chosen item's own row the dialog says it too, and nothing else does.
  page = opened_on(opened, stand, DESK, route=f"#/teams/open/{PAYMENTS}/members/bruno")
  expect(page.locator("#teams-name")).to_have_text("bruno")
  refused(row_of("teams", "bruno"), "Remove from team", ("bruno was not removed from payments", "only the tech-lead of the team payments"))
  expect(page.locator(".nk-snack")).to_have_count(0)


def test_the_teams_projects_and_organizations_rows_run_their_items_own_actions_3430(still_page):
  opened, expect = still_page
  page = opened_on(opened, Stand(can=CAN), PHONE)
  tap(page, row_of("teams", PAYMENTS), "Edit")
  expect(page.locator('.nk-sheet[aria-label="Edit team payments"]')).to_be_visible()
  page = projects.opened_on(opened, org.org_stand(), PHONE)
  api = row_of("projects", org.API)
  tap(page, api, "New environment")
  expect(page.locator(f'.env-wiz .env-srv-row[data-project="{org.API}"]')).to_have_count(1)
  page.keyboard.press("Escape")
  expect(page.locator(".env-wiz")).to_have_count(0)
  tap(page, api, "Make active")
  expect(page.locator(".nk-snack")).to_contain_text("payments-api")
  # Active now: the row keeps New environment alone.
  expect(page.locator(f"{api} .nk-swipe-acts button")).to_have_text(["New environment"])
  stand = org.org_stand()
  page = org.opened_on(opened, stand, PHONE, route="#/organizations")
  tap(page, row_of("org", org.ORG), "Open")
  expect(page).to_have_url(re.compile(re.escape(org.OPENED)))
  # The same Project's row in the Organization opened.
  page = org.opened_on(opened, org.org_stand(), PHONE)
  tap(page, row_of("org", org.API), "New environment")
  expect(page.locator(f'.env-wiz .env-srv-row[data-project="{org.API}"]')).to_have_count(1)


def test_a_row_offers_only_what_the_person_may_do_3430(still_page):
  opened, expect = still_page
  # Neither lead nor administrator of the team, no can-i: no action on a Member, nor on a team.
  page = opened_on(opened, Stand(can={}), PHONE, route=f"#/teams/open/{org.CHECKOUT_TEAM}/members")
  expect(page.locator('#teams-rows [data-id="carla"]')).to_be_visible()
  expect(page.locator("#teams-rows .nk-swipe")).to_have_count(0)
  page = opened_on(opened, Stand(can={}), PHONE, route=f"#/teams/teams/{PAYMENTS}")
  expect(page.locator("#teams-one")).to_have_attribute("data-can-edit", "no")
  expect(page.locator("#teams-rows .nk-swipe")).to_have_count(0)
  # A person of several teams has no one team to act on, and a Binding has no action of the portal's yet (#3418).
  for tab, kind in (("members", "person"), ("access", "binding")):
    page = opened_on(opened, Stand(), PHONE, route=f"#/teams/{tab}")
    expect(page.locator(f'#teams-rows [data-kind="{kind}"]').first).to_be_visible()
    expect(page.locator("#teams-rows .nk-swipe")).to_have_count(0)
  # An instance with no environment Reef offers no New environment.
  stand = org.org_stand()
  stand.reads["/v1/environment/environments"] = (404, {"error": {"code": "ReefMissing", "message": "no environment Reef"}})
  page = projects.opened_on(opened, stand, PHONE)
  expect(page.locator(f"{row_of('projects', org.API)} .nk-swipe-acts button")).to_have_text(["Make active"])


@pytest.mark.parametrize("screen", ["projects", "org"])
def test_a_tree_s_rows_swipe_and_still_fold_and_keep_their_indent_3430(still_page, screen):
  opened, expect = still_page
  open_on, route = (projects.opened_on, "#/projects") if screen == "projects" else (org.opened_on, org.OPENED)
  page = open_on(opened, org.org_stand(), PHONE, route=route)
  parent, child = row_of(screen, org.PAY), row_of(screen, org.LEDGER)
  node = f'#{screen}-rows [data-node="{org.PAY}"]'
  # A child's row starts 18 px to the right of its parent's and both end at the same edge.
  page.wait_for_function("""([a, b]) => {
    const [one, two] = [a, b].map((at) => document.querySelector(at).getBoundingClientRect());
    return Math.abs(two.left - one.left - 18) < 1 && Math.abs(two.right - one.right) < 1;
  }""", arg=[parent, child])
  swipe(page, parent, -200)
  expect(page.locator(parent)).to_have_attribute("data-open", "")
  # The fold is a control of its own beside the row: with the row open its tap only folds.
  twisty = page.locator(f"{node} .nk-tree-fold")
  twisty.click()
  expect(twisty).to_have_attribute("aria-expanded", "false")
  expect(page.locator(child)).to_have_count(0)
  twisty.click()
  expect(page.locator(child)).to_have_count(1)
  expect(page.locator(f"#{screen}-split")).to_have_attribute("data-pane", "list")


# A row's geometry in the window: where it starts, and the space between its left edge and its avatar.
ROW_AT = """(at) => {
  const row = document.querySelector(at).getBoundingClientRect();
  const tile = document.querySelector(at + " .nk-pane-row-tile").getBoundingClientRect();
  return { left: row.left, inside: tile.left - row.left, width: row.width };
}"""
ROW_IS = """([at, left, inside]) => {
  const row = document.querySelector(at).getBoundingClientRect();
  const tile = document.querySelector(at + " .nk-pane-row-tile").getBoundingClientRect();
  return row.width > 0 && (left === null || Math.abs(row.left - left) < 1) && Math.abs(tile.left - row.left - inside) < 1;
}"""


# Where each tree is still rows: the Projects are a table on a desktop (#4695), so theirs are a phone's.
WIDEST = {"projects": PHONE, "org": DESK}
TREES = pytest.mark.parametrize("screen, size", [("projects", PHONE), ("org", PHONE), ("org", DESK)])


def tree_of(screen, opened, size, scheme="light", flat=False):
  """The tree on Projects or on an opened Organization; flat, with no sub-project."""
  stand = org.org_stand()
  if flat:
    under = {each["metadata"]["name"] for each in org.SUBPROJECTS}
    stand.projects[:] = [each for each in stand.projects if each["metadata"]["name"] not in under]
  open_on, route = (projects.opened_on, "#/projects") if screen == "projects" else (org.opened_on, org.OPENED)
  return open_on(opened, stand, size, route=route, scheme=scheme)


def a_team_s_row(opened, size):
  """Where a Team's row starts and its inner space; on a desktop, the chosen Team's."""
  page = opened_on(opened, Stand(), size, route="#/teams")
  if size == DESK:
    page.locator(f'#teams-rows [data-id="{PAYMENTS}"]').click()
    page.locator(f'#teams-rows [data-id="{PAYMENTS}"][aria-current="true"]').wait_for()
  return page.evaluate(ROW_AT, f'#teams-rows [data-id="{PAYMENTS}"]')


@TREES
def test_a_tree_where_no_row_folds_starts_its_rows_where_the_teams_do_4011(still_page, screen, size):
  opened, expect = still_page
  team = a_team_s_row(opened, size)
  page = tree_of(screen, opened, size, flat=True)
  expect(page.locator(f"#{screen}-rows [data-node]")).to_have_count(2)
  expect(page.locator(f"#{screen}-rows .nk-tree-fold")).to_have_count(0)
  for key in (org.PAY, org.CHECKOUT):
    page.wait_for_function(ROW_IS, arg=[f'#{screen}-rows [data-id="{key}"]', team["left"], team["inside"]])


@TREES
def test_a_tree_with_a_row_that_folds_keeps_one_column_no_wider_than_its_chevron_4011(still_page, screen, size):
  opened, expect = still_page
  team = a_team_s_row(opened, size)
  page = tree_of(screen, opened, size)
  chevron = page.locator(f'#{screen}-rows [data-node="{org.PAY}"] button.nk-tree-fold')
  expect(chevron).to_have_count(1)
  # The chevron is a target of 44 px that starts at the list's edge, and the row starts where it ends.
  page.wait_for_function("""([screen, node]) => {
    const list = document.querySelector(`#${screen}-rows`).getBoundingClientRect();
    const fold = document.querySelector(`#${screen}-rows [data-node="${node}"] .nk-tree-fold`).getBoundingClientRect();
    const row = document.querySelector(`#${screen}-rows [data-id="${node}"]`).getBoundingClientRect();
    return fold.width >= 44 && fold.height >= 44 && Math.abs(fold.left - list.left) < 1 && Math.abs(row.left - fold.right) < 1;
  }""", arg=[screen, org.PAY])
  # The Projects of a level start at one x, with or without a chevron, 18 px a level.
  start = page.evaluate(ROW_AT, f'#{screen}-rows [data-id="{org.PAY}"]')["left"]
  for key, depth in ((org.CHECKOUT, 0), (org.PAY, 0), (org.LEDGER, 1), (org.API, 1), (org.HOOKS, 2)):
    page.wait_for_function(ROW_IS, arg=[f'#{screen}-rows [data-id="{key}"]', start + 18 * depth, team["inside"]])


@pytest.mark.parametrize("screen", ["org"])
def test_the_chosen_row_keeps_a_chosen_team_s_space_before_its_avatar_at_every_level_4011(still_page, screen):
  opened, expect = still_page
  team = a_team_s_row(opened, DESK)
  page = tree_of(screen, opened, DESK)
  for key in (org.PAY, org.LEDGER, org.HOOKS):
    row = f'#{screen}-rows [data-id="{key}"]'
    page.locator(row).click()
    expect(page.locator(row)).to_have_attribute("aria-current", "true")
    page.wait_for_function(ROW_IS, arg=[row, None, team["inside"]])


@pytest.mark.parametrize("screen", ["projects", "org"])
def test_a_fold_keeps_the_keyboard_s_focus_on_its_chevron_4011(still_page, screen):
  opened, expect = still_page
  page = tree_of(screen, opened, WIDEST[screen])
  chevron = page.locator(f'#{screen}-rows [data-node="{org.API}"] button.nk-tree-fold')
  chevron.focus()
  for shown in ("false", "true"):
    page.keyboard.press("Enter")
    expect(chevron).to_have_attribute("aria-expanded", shown)
    expect(chevron).to_be_focused()


@pytest.mark.parametrize("lang,level", [("en", "level"), ("pt-BR", "nível")])
@pytest.mark.parametrize("screen", ["projects", "org"])
def test_a_tree_s_row_says_its_level_to_a_screen_reader_4146(still_page, screen, lang, level):
  opened, expect = still_page
  page = tree_of(screen, opened, WIDEST[screen])
  if lang != "en":
    page.evaluate("window.localStorage.setItem('nereus.language', 'pt-BR')")
    page.reload()
  for key, number in ((org.CHECKOUT, 1), (org.PAY, 1), (org.LEDGER, 2), (org.API, 2), (org.HOOKS, 3)):
    expect(page.locator(f'#{screen}-rows [data-id="{key}"]')).to_have_accessible_description(f"{level} {number}")
  # A redraw, here by a fold, keeps the levels and leaves no words of the rows it replaced.
  page.locator(f'#{screen}-rows [data-node="{org.API}"] button.nk-tree-fold').click()
  expect(page.locator(f'#{screen}-rows [data-id="{org.HOOKS}"]')).to_have_count(0)
  expect(page.locator(f'#{screen}-rows [data-id="{org.LEDGER}"]')).to_have_accessible_description(f"{level} 2")
  expect(page.locator('[id^="nk-level-"]')).to_have_count(4)
  # The level is the description alone: the row's name stays the Project's own.
  expect(page.locator(f'#{screen}-rows [data-id="{org.LEDGER}"]')).not_to_have_accessible_name(re.compile(level))


@pytest.mark.parametrize("screen", ["projects", "org"])
def test_a_tree_where_nothing_is_nested_says_no_level_4146(still_page, screen):
  opened, expect = still_page
  page = tree_of(screen, opened, WIDEST[screen], flat=True)
  expect(page.locator(f"#{screen}-rows [data-node]")).to_have_count(2)
  for key in (org.PAY, org.CHECKOUT):
    expect(page.locator(f'#{screen}-rows [data-id="{key}"]')).to_have_accessible_description("")


@pytest.mark.parametrize("screen", ["projects", "org"])
def test_a_tree_s_column_stays_while_the_filter_shows_only_rows_with_nothing_to_fold_4011(still_page, screen):
  opened, expect = still_page
  page = tree_of(screen, opened, WIDEST[screen])
  row = f'#{screen}-rows [data-id="{org.CHECKOUT}"]'
  before = page.evaluate(ROW_AT, row)
  page.locator(f"#{screen}-filter").fill("checkout")
  expect(page.locator(f"#{screen}-rows [data-node]")).to_have_count(1)
  page.wait_for_function(ROW_IS, arg=[row, before["left"], before["inside"]])


@pytest.mark.parametrize("screen", ["projects", "org"])
def test_a_tree_s_placeholder_has_no_column_until_the_last_tree_had_one_4011(still_page, screen):
  opened, expect = still_page
  team = a_team_s_row(opened, WIDEST[screen])
  stand = org.org_stand()
  gate = stand.hold_once("GET", "/v1/tenancy/projects", times=50)
  page = opened(stand, WIDEST[screen], "light", org.NOW, "#/projects" if screen == "projects" else org.OPENED)
  first = f'#{screen}-rows [data-id="payments"][data-kind="placeholder"]'
  page.locator(first).wait_for()
  page.wait_for_function(ROW_IS, arg=[first, team["left"], team["inside"]])
  gate.set()
  row = f'#{screen}-rows [data-id="{org.PAY}"]'
  page.locator(row).wait_for()
  there = page.evaluate(ROW_AT, row)
  gate.clear()
  page.reload()
  page.locator(first).wait_for()
  page.wait_for_function(ROW_IS, arg=[first, there["left"], there["inside"]])
  gate.set()
  page.locator(row).wait_for()


@pytest.mark.parametrize("screen", ["org"])
def test_on_the_compact_density_the_chevron_keeps_44_px_and_never_makes_a_row_taller_4011(still_page, screen):
  opened, _ = still_page
  page = tree_of(screen, opened, DESK)
  page.evaluate("(at) => { document.querySelector(at).dataset.density = 'compact'; }", f"#{screen}-split")
  page.wait_for_function("""([at, node]) => {
    const high = (each) => document.querySelector(`${at} [data-node="${node}"]${each}`).getBoundingClientRect().height;
    return getComputedStyle(document.querySelector(`${at} .nk-pane-row`)).paddingTop === "4px" && high(" .nk-tree-fold") >= 44 && high("") === high(" .nk-pane-row");
  }""", arg=[f"#{screen}-rows", org.PAY])


def test_a_row_swiped_open_stays_open_when_the_same_list_is_drawn_again_3430(still_page):
  opened, expect = still_page
  page = projects.opened_on(opened, org.org_stand(), PHONE)
  api = row_of("projects", org.API)
  swipe(page, api, -200)
  expect(page.locator(api)).to_have_attribute("data-open", "")
  # The filter's input draws the list again, as a read that ends late does; the fresh row is a new element.
  page.evaluate("(at) => { document.querySelector(at).dataset.old = ''; document.querySelector('#projects-filter').dispatchEvent(new Event('input')); }", api)
  expect(page.locator(api)).not_to_have_attribute("data-old", "")
  expect(page.locator(api)).to_have_attribute("data-open", "")
  expect(page.locator(f"{api} .nk-swipe-act").first).to_have_attribute("tabindex", "0")
  page.locator("#projects-filter").click()
  expect(page.locator(api)).not_to_have_attribute("data-open", "")


def test_on_a_desktop_the_keyboard_reaches_a_row_s_actions_and_cancel_gives_the_focus_back_to_the_row_3430(still_page):
  opened, expect = still_page
  page = opened_on(opened, Stand(can=CAN), DESK, route=f"#/teams/open/{PAYMENTS}/members")
  bruno = row_of("teams", "bruno")
  acts = page.locator(f"{bruno} .nk-swipe-acts button")
  expect(acts).to_have_count(2)
  shown = page.locator(f"{bruno} .nk-swipe-acts")
  expect(shown).to_be_hidden()
  row = page.locator(f"{bruno} > .nk-pane-row")
  row.focus()
  expect(shown).to_be_visible()
  page.keyboard.press("Tab")
  page.keyboard.press("Tab")
  expect(acts.last).to_be_focused()
  page.keyboard.press("Enter")
  page.locator('.nk-dialog [data-act="cancel"]').click()
  expect(page.locator(".nk-dialog")).to_have_count(0)
  expect(row).to_be_focused()
  # Shift+F10, the context menu's key, opens the same actions.
  row.dispatch_event("contextmenu")
  expect(page.locator(".nk-menu .nk-menu-item")).to_have_text(["Make lead", "Remove from team"])


# ---- What the Teams' writes end in from a row (#4470, NDS AF5; #3516): in the dialog that asked, and a write with no answer is
# read again before it is told.

def ends(page, kind):
  return page.locator(f'.nk-dialog .nk-outcome[data-kind="{kind}"]')


def ok(page):
  page.locator('.nk-dialog [data-act="ok"]').click()


def in_portuguese(page):
  page.evaluate("window.localStorage.setItem('nereus.language', 'pt-BR')")
  page.reload()
  page.locator("#teams:not([hidden]) #teams-split:not([data-loading])").wait_for()


BRUNO = f"/v1/teams/members/{PAYMENTS}.bruno"
MEMBERS = f"#/teams/open/{PAYMENTS}/members"
MEMBERSHIP = f"/v1/teams/teams/{PAYMENTS}/membership"
INVITATION = "/v1/authentication/invitations/inv-7qk2m4"
# (the write, the route, the row, its action, what is said once done)
WRITES = {
  "remove": (("DELETE", BRUNO), MEMBERS, "bruno", "Remove from team", "bruno removed from payments"),
  "lead": (("PUT", BRUNO), MEMBERS, "bruno", "Make lead", "bruno is now Lead of payments"),
  "leave": (("DELETE", MEMBERSHIP), MEMBERS, "dora-lima", "Leave team", "You left payments"),
  "revoke": (("DELETE", INVITATION), "#/teams/invitations", "inv-7qk2m4", "Revoke", "The invitation of inv-7qk2m4 was revoked"),
}


@pytest.mark.parametrize("write", WRITES)
def test_a_write_applied_whose_answer_was_lost_is_told_as_done(still_page, write):
  opened, expect = still_page
  sent, route, row, label, done = WRITES[write]
  stand = Stand(can=CAN)
  stand.dropped.add(sent)
  page = opened_on(opened, stand, PHONE, route=route)
  tap(page, row_of("teams", row), label)
  ok(page)
  expect(ends(page, "saved")).to_have_accessible_name(done)
  expect(page.locator(".nk-dialog")).to_have_count(0)
  assert len(stand.sent(*sent)) == 1


UNSURE = {
  "remove": ("bruno may not have been removed from payments", "bruno talvez não tenha sido removido de payments"),
  "lead": ("bruno may not have been made Lead of payments", "bruno talvez não tenha virado Lead de payments"),
  "leave": ("You may not have left payments", "Você talvez não tenha saído de payments"),
  "revoke": ("The invitation of inv-7qk2m4 may not have been revoked", "O convite de inv-7qk2m4 talvez não tenha sido revogado"),
}
IN_PORTUGUESE = {"Remove from team": "Remover do time", "Make lead": "Tornar lead", "Leave team": "Sair do time", "Revoke": "Revogar"}


@pytest.mark.parametrize("language", ["en", "pt-BR"])
@pytest.mark.parametrize("write", UNSURE)
def test_a_write_with_no_answer_whose_row_did_not_change_never_says_it_did_not_happen(still_page, write, language):
  opened, expect = still_page
  sent, route, row, label, done = WRITES[write]
  stand = Stand(can=CAN)
  page = opened_on(opened, stand, PHONE, route=route)
  if language != "en":
    in_portuguese(page)
    label = IN_PORTUGUESE[label]

  def cut(route):
    if route.request.method == sent[0]:
      route.abort()
    else:
      route.fallback()
  page.route(f"**{sent[1]}", cut)
  tap(page, row_of("teams", row), label)
  ok(page)
  red = ends(page, "failed")
  expect(red).to_have_accessible_name(UNSURE[write][0 if language == "en" else 1])
  expect(red.locator("p")).to_have_text(["The connection dropped before the API answered.", "Check the list before you try again."] if language == "en"
                                        else ["A conexão caiu antes de a API responder.", "Confira a lista antes de tentar de novo."])
  if language == "en":
    page.unroute(f"**{sent[1]}", cut)
    red.locator('[data-act="again"]').click()
    expect(ends(page, "saved")).to_have_accessible_name(done)
    expect(page.locator(".nk-dialog")).to_have_count(0)
    assert len(stand.sent(*sent)) == 1


def test_a_remove_lost_with_the_lists_unread_and_gone_the_next_time_is_told_as_done(still_page):
  """The write was applied, its answer and the read after it were lost: nothing is claimed, and the next try's 404 says
  it is done."""
  opened, expect = still_page
  stand = Stand(can=CAN)
  stand.dropped.add(("DELETE", BRUNO))
  page = opened_on(opened, stand, PHONE, route=MEMBERS)
  gone = []

  def reads(route):
    if gone and route.request.method == "GET":
      route.abort()
    else:
      route.fallback()

  stand.after = lambda method, path: gone.append(1) if method == "DELETE" else None
  page.route("**/v1/teams/**", reads)
  tap(page, row_of("teams", "bruno"), "Remove from team")
  ok(page)
  red = ends(page, "failed")
  expect(red).to_have_accessible_name("bruno may not have been removed from payments")
  page.unroute("**/v1/teams/**", reads)
  stand.dropped.clear()
  stand.answers[("DELETE", BRUNO)] = (404, {"error": {"code": "NotFound", "message": "teams/members not found"}})
  red.locator('[data-act="again"]').click()
  expect(ends(page, "saved")).to_have_accessible_name("bruno removed from payments")


STEPS = [
  ((503, {"error": {"code": "AuditUnavailable", "message": "The API failed to write it."}}), "The API failed to write it.", "Try again in a moment."),
  ((409, {"error": {"code": "Refused", "message": "the last one stays\n  Nothing was changed.", "changed": "Nothing was changed."}}), "the last one stays Nothing was changed.", "Check the list: it may have changed."),
  ((401, {"error": {"message": "invalid token"}}), "Your sign-in ended", "Sign in again, then come back to it."),
]


@pytest.mark.parametrize("answer,why,step", STEPS, ids=["503", "409", "401"])
def test_a_refused_remove_says_the_step_that_can_help(still_page, answer, why, step):
  opened, expect = still_page
  stand = Stand(can=CAN)
  stand.answers[("DELETE", BRUNO)] = answer
  page = opened_on(opened, stand, PHONE, route=MEMBERS)
  tap(page, row_of("teams", "bruno"), "Remove from team")
  ok(page)
  red = ends(page, "failed")
  expect(red).to_have_accessible_name("bruno was not removed from payments")
  expect(red.locator("p")).to_have_text([why, step])
  if answer[0] == 409:
    # The lists are read again on the way back.
    with page.expect_request("**/v1/teams/teams"):
      red.locator('[data-act="form"]').click()
    expect(red).to_have_count(0)


def test_the_teams_refusal_speaks_portuguese(still_page):
  opened, expect = still_page
  stand = Stand(can=CAN)
  stand.answers[("DELETE", BRUNO)] = (403, {})
  page = opened_on(opened, stand, DESK, route=MEMBERS)
  in_portuguese(page)
  page.locator(row_of("teams", "bruno")).hover()
  page.locator(f"{row_of('teams', 'bruno')} .nk-swipe-act", has_text="Remover do time").click()
  ok(page)
  red = ends(page, "failed")
  expect(red).to_have_accessible_name("bruno não foi removido de payments")
  expect(red.locator("p")).to_have_text(["Você não pode fazer isto.", "Peça a um tech-lead de payments, ou a um administrador."])
