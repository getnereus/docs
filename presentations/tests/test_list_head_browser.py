"""The NDS's list head (#4013, nds/components/list-head, static/list-head.js) in the real portal: a button at the right end of
the line over the list folds the filter field and the chips and brings them back. Devices (the webpush Reef's screen, whose
button is in its summary) and Projects (whose button is in the refresh line, since its head has no summary), on a phone and on
a desktop: the list goes up, the choice survives a reload and holds on the other lists, and folded with a filter on the head
says which. Skips when there is no browser."""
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
  page = opened(profile.navigation.Stand([profile.devices_tab(monkeypatch), profile.APPROVALS], api=profile.API), size, "light", devices.NOW)
  return page, drawn_devices(page)


def drawn_devices(page):
  page.locator("#tabs:not([hidden])").wait_for()
  page.evaluate("location.hash = '#/profile/devices'")
  screen = devices.profile.screen(page)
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
