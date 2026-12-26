"""The NDS's list head (#4013, nds/components/list-head, static/list-head.js) in the real portal: a button at the right end of
the line over the list folds the filter field and the chips and brings them back. Devices (the webpush Reef's screen, whose
button is in its summary) and Projects (whose button is in the refresh line, since its head has no summary), on a phone and on
a desktop: the list goes up, the choice survives a reload and holds on the other lists, and folded with a filter on the head
says which. The motion of the fold (#4400) is read from the animations themselves, held still, never from the clock. Skips when there is no browser."""
import pathlib
import re

import pytest

HERE = pathlib.Path(__file__).resolve().parent


def load(name, path):
  import importlib.machinery
  import importlib.util
  loader = importlib.machinery.SourceFileLoader(name, str(path))
  module = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
  loader.exec_module(module)
  return module


projects = load("projects_browser", HERE / "test_projects_browser.py")
devices = load("profile_baseline", HERE / "test_profile_baseline_browser.py")
baseline = projects.baseline
still_page = baseline.still_page
SIZES = [(390, 844), (1440, 900)]


def at_projects(opened, monkeypatch, size):
  page = projects.opened_on(opened, projects.org.org_stand(), size)
  return page, page.locator("#projects")


def at_devices(opened, monkeypatch, size):
  profile = devices.profile
  page = opened(profile.navigation.Stand([profile.framed(profile.devices_tab(monkeypatch)), profile.APPROVALS], api=profile.API), size, "light", devices.NOW)
  return page, drawn_devices(page)


def drawn_devices(page):
  page.locator("#tabs:not([hidden])").wait_for()
  page.evaluate("location.hash = '#/webpush/devices'")
  screen = page.locator("#screen nereus-device-list")
  screen.locator(".nk-split:not([data-loading])").wait_for()
  return screen


def top_of(locator):
  return locator.bounding_box()["y"]


SCREENS = {"projects": (at_projects, "pay", "payments"), "devices": (at_devices, "firefox", "Firefox on Linux")}


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("screen", SCREENS)
def test_the_button_folds_the_filter_and_the_chips_and_the_choice_is_kept(still_page, monkeypatch, screen, size):
  opened, expect = still_page
  page, root = SCREENS[screen][0](opened, monkeypatch, size)
  toggle, find, chips = root.locator(".nk-filter-toggle"), root.locator(".nk-pane-head .nk-find"), root.locator(".nk-pane-head .nk-chips")
  row = root.locator(".nk-pane-row").first
  # Unfolded at first at every width; the button is the last thing of the line over the list.
  expect(toggle).to_have_count(1)
  expect(toggle).to_have_attribute("aria-expanded", "true")
  expect(toggle).to_have_accessible_name("Filter")
  expect(find).to_be_visible()
  line = root.locator(".nk-pane-list").bounding_box()
  box = toggle.bounding_box()
  assert 0 <= line["x"] + line["width"] - box["x"] - box["width"] <= 16
  before = top_of(row)
  toggle.click()
  expect(toggle).to_have_attribute("aria-expanded", "false")
  expect(toggle).to_be_focused()
  expect(find).to_be_hidden()
  expect(chips).to_be_hidden()
  expect(root.locator(".nk-filter-on")).to_be_hidden()
  assert before - top_of(row) >= 70
  page.reload()
  if screen == "devices":
    root = drawn_devices(page)
  toggle, find = root.locator(".nk-filter-toggle"), root.locator(".nk-pane-head .nk-find")
  expect(root.locator(".nk-pane-row").first).to_be_visible()
  expect(toggle).to_have_attribute("aria-expanded", "false")
  expect(find).to_be_hidden()
  toggle.press("Enter")
  expect(toggle).to_have_attribute("aria-expanded", "true")
  expect(find).to_be_visible()


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("screen", SCREENS)
def test_folded_with_a_filter_on_the_head_says_which_and_opens_it(still_page, monkeypatch, screen, size):
  opened, expect = still_page
  page, root = SCREENS[screen][0](opened, monkeypatch, size)
  _, typed, found = SCREENS[screen]
  toggle, find, on = root.locator(".nk-filter-toggle"), root.locator(".nk-pane-head .nk-find input"), root.locator(".nk-filter-on")
  find.fill(typed)
  expect(root.locator(".nk-pane-row-name").first).to_have_text(found)
  expect(on).to_be_hidden()
  toggle.click()
  expect(on).to_be_visible()
  expect(on).to_contain_text(f"Filtered: “{typed}”")
  expect(toggle).to_have_accessible_name(f"Filter, Filtered: “{typed}”")
  expect(on).to_have_accessible_name(f"Filtered: “{typed}”. Show the filter")
  # The line is a button that brings the field back, with what it held.
  on.click()
  expect(find).to_be_visible()
  expect(find).to_be_focused()
  expect(find).to_have_value(typed)
  expect(on).to_be_hidden()


@pytest.mark.parametrize("screen", SCREENS)
def test_a_choice_made_elsewhere_holds_on_every_list_at_once(still_page, monkeypatch, screen):
  """One key for every list: another tab's fold reaches a list that is drawn, with no redraw of the screen."""
  opened, expect = still_page
  page, root = SCREENS[screen][0](opened, monkeypatch, SIZES[0])
  for kept, shown in (("1", "false"), ("0", "true")):
    page.evaluate("""(kept) => {
      localStorage.setItem("nereus.list.filterFolded", kept);
      window.dispatchEvent(new StorageEvent("storage", { key: "nereus.list.filterFolded", newValue: kept }));
    }""", kept)
    expect(root.locator(".nk-filter-toggle")).to_have_attribute("aria-expanded", shown)


def test_a_frame_wired_twice_has_one_button(still_page, monkeypatch):
  """Two observers on one head would wake each other without end: a screen that wires its frame again changes nothing."""
  opened, expect = still_page
  page, root = at_projects(opened, monkeypatch, SIZES[0])
  expect(root.locator(".nk-filter-toggle")).to_have_count(1)
  page.evaluate("""async () => {
    const { filterFold } = await import("/list-head.js");
    for (const field of document.querySelectorAll(".nk-pane-head .nk-find")) filterFold(document, field.closest(".nk-pane-head"));
  }""")
  expect(root.locator(".nk-filter-toggle")).to_have_count(1)


def test_a_folded_list_with_no_refresh_line_keeps_its_button(still_page, monkeypatch):
  """The refresh line holds Projects' button; while it is not drawn a folded head shows its own, so it can be opened."""
  opened, expect = still_page
  page, root = at_projects(opened, monkeypatch, SIZES[0])
  root.locator(".nk-filter-toggle").click()
  head = root.locator(".nk-pane-head")
  expect(head).to_be_hidden()
  # As the head stands before refresh.js takes the button.
  page.evaluate("""() => {
    const head = document.querySelector("#projects .nk-pane-head");
    delete head.dataset.handed;
    head.append(document.querySelector("#projects .nk-filter-toggle"));
  }""")
  expect(head.locator(".nk-filter-toggle")).to_be_visible()
  head.locator(".nk-filter-toggle").click()
  expect(root.locator("#projects-filter")).to_be_visible()


def test_a_chip_that_filters_is_named_and_the_default_one_is_not(still_page, monkeypatch):
  opened, expect = still_page
  _, root = at_devices(opened, monkeypatch, SIZES[0])
  root.locator('[data-chip="stopped"]').click()
  root.locator(".nk-filter-toggle").click()
  expect(root.locator(".nk-filter-on")).to_have_text("Filtered: Stopped")
  root.locator(".nk-filter-on").click()
  root.locator('[data-chip="all"]').click()
  root.locator(".nk-filter-toggle").click()
  expect(root.locator(".nk-filter-on")).to_be_hidden()


def test_an_opened_project_names_its_expired_environments_and_speaks_the_page_s_language(still_page, monkeypatch):
  opened, expect = still_page
  page = projects.opened_on(opened, projects.org.org_stand(), SIZES[1], route=f"#/projects/open/{projects.PAY}/environments")
  root = page.locator("#projects")
  root.locator('.nk-chips [data-status="expired"]').click()
  root.locator(".nk-filter-toggle").click()
  expect(root.locator(".nk-filter-on")).to_have_text("Filtered: Expired")
  page.locator('[data-language="pt-BR"]').first.dispatch_event("click")
  expect(root.locator(".nk-filter-on")).to_have_text("Filtrado: Expirados")
  expect(root.locator(".nk-filter-toggle")).to_have_accessible_name("Filtro, Filtrado: Expirados")


# Presses the button and holds every motion that starts at a share of its own time; gives what moves, how long, and where the
# boxes stand: the panel's height, the bottom of what folds and the top of the rows.
HELD = """(toggle, share) => {
  const root = toggle.getRootNode();
  const pane = toggle.closest(".nk-pane-list");
  toggle.click();
  const motions = root.getAnimations().filter((each) => each.effect.target.matches(".nk-filter-fold, .nk-filter-toggle, rect"));
  for (const each of motions) {
    each.pause();
    each.currentTime = each.effect.getComputedTiming().endTime * share;
  }
  const box = (selector) => pane.querySelector(selector).getBoundingClientRect();
  return {
    motions: motions.map((each) => [each.effect.target.tagName, each.transitionProperty, each.effect.getComputedTiming().endTime]),
    panel: box(".nk-filter-fold").height, head: box(".nk-pane-head").bottom, find: box(".nk-find").height, rows: box(".nk-pane-rows").top,
  };
}"""
LET_GO = "(toggle) => toggle.getRootNode().getAnimations().forEach((each) => each.finish())"
STANDS = """(toggle) => {
  const box = (selector) => toggle.closest(".nk-pane-list").querySelector(selector).getBoundingClientRect();
  return { panel: box(".nk-filter-fold").height, find: box(".nk-find").height, rows: box(".nk-pane-rows").top };
}"""


def comes_to(target, script, wanted, tries=50):
  """Reads the page until the script gives what is wanted: a read done once fails on a busy machine (#2263)."""
  for _ in range(tries):
    got = target.evaluate(script)
    if got == wanted:
      return
    target.page.wait_for_timeout(100)
  pytest.fail(f"never {wanted}, last {got}: {script}")


def moving(page):
  page.emulate_media(reduced_motion="no-preference")


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("screen", SCREENS)
def test_the_panel_and_the_icon_move_and_the_list_goes_with_them(still_page, monkeypatch, screen, size):
  opened, expect = still_page
  page, root = SCREENS[screen][0](opened, monkeypatch, size)
  toggle, find = root.locator(".nk-filter-toggle"), root.locator(".nk-pane-head .nk-find")
  expect(root.locator(".nk-pane-row").first).to_be_visible()
  moving(page)
  whole = toggle.evaluate(STANDS)
  closing = toggle.evaluate(HELD, 0.5)
  assert ["DIV", "grid-template-rows", 200] in closing["motions"]
  assert closing["motions"].count(["rect", "transform", 200]) == 3
  assert 0 < closing["panel"] < whole["panel"]
  # The list moves with the head, and the field is cut, never squeezed.
  assert closing["rows"] == closing["head"] < whole["rows"]
  assert closing["find"] == whole["find"]
  toggle.evaluate(LET_GO)
  expect(find).to_be_hidden()
  folded = toggle.evaluate(STANDS)
  assert folded["panel"] == 0
  opening = toggle.evaluate(HELD, 0.5)
  assert ["DIV", "grid-template-rows", 250] in opening["motions"]
  assert 0 < opening["panel"] < whole["panel"] and folded["rows"] < opening["rows"] < whole["rows"]
  toggle.evaluate(LET_GO)
  expect(find).to_be_visible()
  comes_to(toggle, STANDS, whole)


@pytest.mark.parametrize("screen", SCREENS)
def test_the_line_that_names_the_filter_folds_the_other_way_with_its_words(still_page, monkeypatch, screen):
  opened, expect = still_page
  page, root = SCREENS[screen][0](opened, monkeypatch, SIZES[0])
  _, typed, found = SCREENS[screen]
  toggle, on = root.locator(".nk-filter-toggle"), root.locator(".nk-filter-on")
  root.locator(".nk-pane-head .nk-find input").fill(typed)
  expect(root.locator(".nk-pane-row-name").first).to_have_text(found)
  toggle.click()
  expect(on).to_be_visible()
  moving(page)
  toggle.evaluate(HELD, 0.5)
  expect(on).to_be_visible()
  expect(on).to_have_text(f"Filtered: “{typed}”")
  toggle.evaluate(LET_GO)
  expect(on).to_be_hidden()


@pytest.mark.parametrize("screen", SCREENS)
def test_pressed_fast_and_drawn_again_in_mid_motion_it_ends_where_the_button_says(still_page, monkeypatch, screen):
  opened, expect = still_page
  page, root = SCREENS[screen][0](opened, monkeypatch, SIZES[0])
  toggle, find = root.locator(".nk-filter-toggle"), root.locator(".nk-pane-head .nk-find")
  expect(root.locator(".nk-pane-row").first).to_be_visible()
  moving(page)
  whole = toggle.evaluate(STANDS)
  # Each press lands halfway through the motion of the one before, and the chips are drawn again there.
  again = """(toggle) => {
    const chips = toggle.closest(".nk-pane-list").querySelector(".nk-pane-head .nk-chips");
    chips.replaceChildren(...chips.children);
  }"""
  for presses, shown in ((3, "false"), (2, "false"), (1, "true")):
    for _ in range(presses):
      toggle.evaluate(HELD, 0.5)
      toggle.evaluate(again)
    toggle.evaluate(LET_GO)
    expect(toggle).to_have_attribute("aria-expanded", shown)
    if shown == "true":
      expect(find).to_be_visible()
      comes_to(toggle, STANDS, whole)
    else:
      expect(find).to_be_hidden()
      comes_to(toggle, f"(toggle) => ({STANDS})(toggle).panel", 0)


@pytest.mark.parametrize("screen", SCREENS)
def test_with_reduced_motion_the_state_changes_at_once(still_page, monkeypatch, screen):
  opened, expect = still_page
  _, root = SCREENS[screen][0](opened, monkeypatch, SIZES[0])
  toggle = root.locator(".nk-filter-toggle")
  expect(root.locator(".nk-pane-row").first).to_be_visible()
  folded = toggle.evaluate(HELD, 0.5)
  assert folded["motions"] == [] and folded["panel"] == 0
  unfolded = toggle.evaluate(HELD, 0.5)
  assert unfolded["motions"] == [] and unfolded["panel"] > 70


def test_the_first_drawing_shows_the_kept_state_with_no_motion(still_page, monkeypatch):
  opened, expect = still_page
  page, root = at_projects(opened, monkeypatch, SIZES[0])
  root.locator(".nk-filter-toggle").click()
  moving(page)
  page.add_init_script("""window.moved = [];
    document.addEventListener("transitionrun", (event) => window.moved.push(event.target.className.baseVal ?? event.target.className), true);""")
  page.reload()
  toggle = root.locator(".nk-filter-toggle")
  expect(root.locator(".nk-pane-row").first).to_be_visible()
  expect(toggle).to_have_attribute("aria-expanded", "false")
  expect(root.locator(".nk-pane-head")).to_be_hidden()
  # A motion says it runs in the frame after it starts: two frames on, one of the first drawing would be known.
  page.evaluate("() => new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done)))")
  projects.until(page, "() => !window.moved.some((name) => name.includes('nk-filter-fold'))")
  # The listener does hear one: the press moves.
  toggle.click()
  expect(root.locator(".nk-pane-head .nk-find")).to_be_visible()
  projects.until(page, "() => window.moved.includes('nk-filter-fold')")


@pytest.mark.parametrize("screen", SCREENS)
def test_folded_the_keyboard_skips_the_filter_and_open_nothing_is_cut(still_page, monkeypatch, screen):
  opened, expect = still_page
  page, root = SCREENS[screen][0](opened, monkeypatch, SIZES[0])
  toggle, panel = root.locator(".nk-filter-toggle"), root.locator(".nk-filter-fold").first
  expect(root.locator(".nk-pane-row").first).to_be_visible()
  moving(page)
  inside = "(panel) => panel.contains(panel.getRootNode().activeElement)"
  toggle.press("Enter")
  expect(root.locator(".nk-pane-head .nk-find")).to_be_hidden()
  expect(toggle).to_be_focused()
  page.keyboard.press("Tab")
  comes_to(panel, inside, False)
  toggle.press("Enter")
  # A focus ring and a menu pass the panel's box once it stands open.
  expect(panel).to_have_css("clip-path", re.compile(r"inset\(-"))
  toggle.focus()
  page.keyboard.press("Tab")
  if screen == "projects":
    page.keyboard.press("Tab")
  comes_to(panel, inside, True)


def test_the_list_keeps_its_scroll(still_page, monkeypatch):
  opened, expect = still_page
  page, root = at_projects(opened, monkeypatch, (390, 420))
  toggle, rows = root.locator(".nk-filter-toggle"), root.locator("#projects-rows")
  expect(root.locator(".nk-pane-row").first).to_be_visible()
  moving(page)
  comes_to(rows, "(rows) => { rows.scrollTop = 20; return rows.scrollTop; }", 20)
  for _ in range(2):
    toggle.evaluate(HELD, 0.5)
    toggle.evaluate(LET_GO)
    comes_to(rows, "(rows) => rows.scrollTop", 20)


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("size", SIZES)
def test_a_folded_head_with_a_filter_on_matches_its_baseline(still_page, monkeypatch, size, scheme):
  opened, expect = still_page
  page = projects.opened_on(opened, projects.org.org_stand(), size, scheme=scheme)
  root = page.locator("#projects")
  root.locator("#projects-filter").fill("pay")
  root.locator(".nk-filter-toggle").click()
  expect(root.locator(".nk-filter-on")).to_be_visible()
  projects.still(page)
  page.mouse.move(0, 0)
  baseline.matches(page, projects.name("filter-folded", size, scheme))
