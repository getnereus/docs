"""A list's commands (#4766, static/data-table.js, nds/components/data-table) in the real portal, on Projects and Roles: with nothing ticked
the strip's right end holds the ones that make something, the main one at the edge; with rows ticked, the ones on the selection. What does not
fit goes into More, used by the mouse and by the keys, and then the strip's sentence shortens, still whole for a reader. The Projects list
offers one command at a time today: the three the portal knows are put there by the test (many). NEREUS_SHOTS=<folder> keeps
the pictures. Skips when there is no browser."""
import importlib.machinery
import importlib.util
import os
import pathlib

import pytest

HERE = pathlib.Path(__file__).resolve().parent


def load(name, path):
  loader = importlib.machinery.SourceFileLoader(name, str(path))
  module = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
  loader.exec_module(module)
  return module


roles = load("roles_browser", HERE / "test_roles_browser.py")
deletes = load("project_delete_browser", HERE / "test_project_delete_browser.py")
projects = deletes.projects
org = projects.org
still_page = roles.still_page
WIDTHS = [1440, 1024, 840]
AT = {"roles": "#roles-rows", "projects": "#projects-rows"}
# What each list makes, the main one last, and two rows that can be deleted.
MAKES = {"roles": ["New binding", "New role"], "projects": ["New Project"]}
ROWS = {"roles": ["auditor", "builder"], "projects": ["checkout", "payments / ledger"]}
DELETES = {"roles": "Delete 2 roles", "projects": "Delete 2 Projects"}
MANY = ["New environment", "New sub-project", "New Project"]
# The three commands the portal has for a list of Projects, in its own words, and what the table was asked to run.
PATCHES = [
  ("const makes = () => (", """const makes = () => (doc.defaultView.__many ? [["environment", "newEnvironment"], ["sub-project", "newSubProject"], ["project", "newProject"]]
      .map(([id, word]) => ({ id, label: t()[word], icon: "add", main: id === "project" })) : """),
  ('act: (id, from, ticked) => (id === "delete" ? removeTicked(ticked, from) : view.act(id, from)),',
   'act: (id, from, ticked) => { doc.defaultView.__ran = [id, from.textContent.trim()]; return id === "delete" ? removeTicked(ticked, from) : view.act(id, from); },'),
]
# Every command is inside the strip, the strip inside its card, and the page inside the window.
INSIDE = """(strip) => {
  const box = strip.getBoundingClientRect(), edge = box.right - parseFloat(getComputedStyle(strip).paddingRight);
  const seen = [...strip.querySelectorAll("button")].filter((each) => each.checkVisibility({ visibilityProperty: true })).map((each) => each.getBoundingClientRect());
  return seen.every((each) => each.left >= box.left && each.right <= edge + 1 && each.height >= 32 && each.top >= box.top && each.bottom <= box.bottom)
    && Math.abs(Math.max(...seen.map((each) => each.right)) - edge) <= 1 && box.height <= 49 && strip.scrollWidth <= strip.clientWidth
    && document.documentElement.scrollWidth <= innerWidth;
}"""


def opened_at(still_page, screen, width, scheme="light"):
  if screen == "roles":
    return roles.opened_on(still_page[0], roles.roles_stand(own=[*roles.OWN, *roles.MINE[1:]]), (width, 900), scheme=scheme)
  stand = deletes.delete_stand()
  stand.can[("projects", org.ORG)] = (200, {"allowed": True})
  return projects.opened_on(still_page[0], stand, (width, 900), scheme=scheme)


def many(still_page, width, scheme="light"):
  """Projects with the three commands a list of them can have."""
  page = opened_at(still_page, "projects", width, scheme)

  def patched(route):
    answer = route.fetch()
    text = answer.text()
    for old, new in PATCHES:
      assert text.count(old) == 1, old
      text = text.replace(old, new)
    route.fulfill(response=answer, body=text)

  page.route("**/projects.js", patched)
  page.add_init_script("window.__many = true")
  page.reload()
  strip(page, "projects").locator('[data-role="new-project"]').wait_for()
  return page


def strip(page, screen):
  return page.locator(f"{AT[screen]} .nk-data-table-strip")


def buttons(page, screen):
  return strip(page, screen).locator("button:visible")


def tick(page, name):
  return page.get_by_role("checkbox", name=f"Select {name}", exact=True)


def inside(page, screen):
  page.wait_for_function(f"(strip) => ({INSIDE})(strip)", arg=strip(page, screen).element_handle(), timeout=5000)


def ran(page, wanted):
  page.wait_for_function("(wanted) => JSON.stringify(window.__ran) === JSON.stringify(wanted)", arg=wanted, timeout=5000)


def shot(page, name):
  if os.environ.get("NEREUS_SHOTS"):
    page.mouse.move(0, 0)
    page.wait_for_timeout(400)
    page.screenshot(path=str(pathlib.Path(os.environ["NEREUS_SHOTS"]) / f"{name}.png"))


@pytest.mark.parametrize("width", WIDTHS)
@pytest.mark.parametrize("screen", list(AT))
def test_the_strip_holds_what_makes_something_or_what_acts_on_the_ticked_rows(still_page, screen, width):
  from playwright.sync_api import expect
  page = opened_at(still_page, screen, width)
  expect(buttons(page, screen)).to_have_text(MAKES[screen])
  expect(buttons(page, screen).last).to_have_attribute("data-variant", "filled")
  # In one place: nothing is left beside the filter.
  expect(page.locator(f"{AT[screen]}").locator("xpath=..").locator(".nk-pane-head button[data-role]")).to_have_count(0)
  inside(page, screen)
  shot(page, f"{screen}-{width}")
  row = page.locator(f"{AT[screen]} tbody tr").first.element_handle()
  top = row.bounding_box()["y"]
  for name in ROWS[screen]:
    tick(page, name).check()
    page.wait_for_function("([row, top]) => row.isConnected && row.getBoundingClientRect().top === top", arg=[row, top], timeout=5000)
  expect(buttons(page, screen)).to_have_text(["Clear selection", DELETES[screen]])
  inside(page, screen)
  shot(page, f"{screen}-{width}-ticked")
  strip(page, screen).get_by_role("button", name="Clear selection").click()
  expect(buttons(page, screen)).to_have_text(MAKES[screen])
  # The rows are drawn again, in the same place.
  page.wait_for_function("([rows, top]) => document.querySelector(rows).getBoundingClientRect().top === top", arg=[f"{AT[screen]} tbody tr", top], timeout=5000)


@pytest.mark.parametrize("width", WIDTHS)
def test_no_command_is_lost_what_does_not_fit_is_in_more(still_page, width):
  from playwright.sync_api import expect
  page = many(still_page, width)
  inside(page, "projects")
  # At 840 px the menu is closed, so the table is wider than at 1024.
  if width != 1024:
    expect(buttons(page, "projects")).to_have_text(MANY)
    return
  more = strip(page, "projects").get_by_role("button", name="More", exact=True)
  expect(more).to_be_visible()
  expect(buttons(page, "projects").last).to_have_text("New Project")
  inside(page, "projects")
  hidden = strip(page, "projects").locator("[data-away]")
  expect(hidden.first).to_have_text("New environment")
  more.click()
  expect(more).to_have_attribute("aria-expanded", "true")
  items = page.get_by_role("menuitem")
  expect(items.first).to_be_focused()
  # What is in sight and what is under More are the three.
  page.wait_for_function("""(wanted) => {
    const strip = document.querySelector("#projects-rows .nk-data-table-tools");
    const words = [...document.querySelectorAll(".nk-menu [role=menuitem]"), ...strip.querySelectorAll("[data-role]:not([data-away])")].map((each) => each.textContent.trim());
    return JSON.stringify(words) === JSON.stringify(wanted);
  }""", arg=MANY, timeout=5000)
  shot(page, f"projects-{width}-more")
  items.first.click()
  ran(page, ["environment", "More"])
  expect(more).to_have_attribute("aria-expanded", "false")


def test_more_is_used_by_the_keys_alone(still_page):
  from playwright.sync_api import expect
  page = many(still_page, 1024)
  more = strip(page, "projects").get_by_role("button", name="More", exact=True)
  # The tab over the table is the control before the strip (#4911: no line between them).
  page.locator('#reef-tabs [data-own="projects"]').focus()
  page.keyboard.press("Tab")
  expect(strip(page, "projects").get_by_role("textbox")).to_be_focused()
  page.keyboard.press("Tab")
  expect(more).to_be_focused()
  page.keyboard.press("Enter")
  expect(page.get_by_role("menuitem").first).to_be_focused()
  page.keyboard.press("Escape")
  expect(page.get_by_role("menuitem")).to_have_count(0)
  expect(more).to_be_focused()
  page.keyboard.press("Enter")
  expect(page.get_by_role("menuitem").first).to_be_focused()
  page.keyboard.press("Enter")
  ran(page, ["environment", "More"])


def test_the_focus_follows_a_command_that_goes_into_more_and_back(still_page):
  from playwright.sync_api import expect
  page = many(still_page, 1440)
  strip(page, "projects").get_by_role("button", name="New environment").focus()
  page.set_viewport_size({"width": 1024, "height": 900})
  expect(strip(page, "projects").get_by_role("button", name="More", exact=True)).to_be_focused()
  page.set_viewport_size({"width": 1440, "height": 900})
  expect(buttons(page, "projects")).to_have_text(MANY)
  expect(strip(page, "projects").get_by_role("button", name="New Project")).to_be_focused()


def test_a_list_of_an_opened_project_has_its_command_over_it_and_no_checkbox(still_page):
  """An opened Project's Environments (#4869): New environment is in its tab's panel, once, and the table's strip has the filter alone."""
  from playwright.sync_api import expect
  page = projects.opened_on(still_page[0], deletes.delete_stand(), (1024, 900), f"#/projects/projects/{org.PAY}?tab=environments")
  panel = projects.panel(page, "environments")
  expect(panel.get_by_role("button", name="New environment")).to_have_count(1)
  expect(panel.locator("input[type=checkbox]")).to_have_count(0)
  expect(panel.locator(".nk-data-table-strip button:visible", has_text="New")).to_have_count(0)


def test_more_is_said_in_portuguese(still_page):
  from playwright.sync_api import expect
  page = many(still_page, 1024)
  page.locator('[data-language="pt-BR"]').first.dispatch_event("click")
  more = strip(page, "projects").get_by_role("button", name="Mais", exact=True)
  expect(more).to_be_visible()
  expect(buttons(page, "projects").last).to_have_text("Novo Projeto")
  inside(page, "projects")


# A table alone, in a box as wide as the test says, with two commands on its ticked rows.
ALONE = """async (width) => {
  const { dataTable } = await import("/data-table.js");
  const box = document.createElement("div");
  box.id = "alone";
  box.style.cssText = `position: fixed; inset: 60px auto auto 300px; width: ${width}px; z-index: 99;`;
  const table = dataTable(document, {
    kind: "room", lang: () => "en", idOf: (each) => each, columns: [{ id: "name", label: () => "Name", value: (each) => each }],
    act: (id, from, items) => { window.__ran = [id, from.textContent.trim(), ...items]; },
    things: (n) => `${n} rooms`, select: { acts: (found) => ({ note: `${found.length} of ${found.length} can be deleted`,
      actions: [{ id: "delete", label: `Delete ${found.length} rooms`, icon: "delete", danger: true, main: true }, { id: "close", label: "Close them", icon: "close" }] }) },
  });
  box.append(table.node);
  document.body.append(box);
  const what = { items: ["billing", "ops", "payments"], label: "Rooms", empty: "", noMatch: "" };
  table.draw(what);
  for (const each of ["billing", "ops"]) {
    table.node.querySelector(`[data-act="tick"][data-id="${each}"]`).click();
  }
  window.failed = () => { table.ended("ops", { done: false, why: "peer ana.doto still uses it" }); table.draw(what); };
}"""


def test_the_selection_s_sentence_shortens_last_and_is_still_read_whole(still_page):
  from playwright.sync_api import expect
  page = opened_at(still_page, "roles", 1440)
  page.evaluate(ALONE, 862)
  box = page.locator("#alone")
  said = box.locator(".nk-data-table-said")
  whole = "2 selected · 2 of 2 can be deleted"
  short = box.locator(".nk-data-table-strip[data-short]")
  expect(box.locator(".nk-data-table-strip button:visible")).to_have_text(["Clear selection", "Close them", "Delete 2 rooms"])
  expect(short).to_have_count(0)
  # First the other commands leave, then the words.
  box.evaluate("(node) => { node.style.width = '802px'; }")
  expect(box.locator(".nk-data-table-strip button:visible")).to_have_text(["Clear selection", "More", "Delete 2 rooms"])
  expect(short).to_have_count(0)
  box.evaluate("(node) => { node.style.width = '662px'; }")
  expect(short).to_have_count(1)
  expect(said).to_have_text(whole)
  expect(box.locator(".nk-data-table-strip [role=status]")).to_have_text(whole)
  expect(said).to_have_attribute("title", whole)
  expect(said.locator("span").nth(1)).to_have_css("clip-path", "inset(50%)")
  page.wait_for_function(f"(strip) => ({INSIDE})(strip)", arg=box.locator(".nk-data-table-strip").element_handle(), timeout=5000)
  box.get_by_role("button", name="More", exact=True).click()
  # By the keys: the test's box is over the menu.
  expect(page.get_by_role("menuitem", name="Close them")).to_be_focused()
  page.keyboard.press("Enter")
  ran(page, ["close", "More", "billing", "ops"])
  # Why one was not deleted is never hidden: that sentence takes the lines it needs.
  page.evaluate("() => window.failed()")
  expect(said).to_contain_text("Not deleted: peer ana.doto still uses it")
  expect(short).to_have_count(0)
  box.evaluate("(node) => { node.style.width = '1200px'; }")
  expect(box.locator(".nk-data-table-strip button:visible")).to_have_text(["Clear selection", "Close them", "Delete 2 rooms"])


@pytest.mark.parametrize("screen", list(AT))
def test_under_840_px_the_list_is_rows_with_the_floating_button(still_page, screen):
  from playwright.sync_api import expect
  page = opened_at(still_page, screen, 839)
  expect(page.locator("#shell-fab")).to_be_visible()
  expect(page.locator(".nk-data-table-strip, .nk-data-table-tools")).to_have_count(0)


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_the_pictures_of_the_strip(still_page, scheme):
  """For a person to look at, beside the approved mockup; the baselines of the screens hold the rest."""
  if not os.environ.get("NEREUS_SHOTS"):
    pytest.skip("NEREUS_SHOTS names no folder")
  shot(opened_at(still_page, "roles", 1440, scheme), f"roles-{scheme}")
