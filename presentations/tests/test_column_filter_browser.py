"""The filters of a data table, one per column (#4767, nds/components/data-table), in the real portal: a small icon beside each header's sort, the box
it opens, by a text or by the values of a column of few words, two columns together, no row left and Clear filters, by the mouse at the
control's place and by the keys alone, on the Projects, an opened Project's lists and the Roles. The Rooms' are in test_reef_rooms_table_browser.py. Skips when there is no browser.
NEREUS_SHOTS=<folder> keeps a picture of each step."""
import importlib.machinery
import importlib.util
import pathlib

import pytest
import wcag

import column_filter

HERE = pathlib.Path(__file__).resolve().parent


def load(name):
  loader = importlib.machinery.SourceFileLoader(name, str(HERE / f"test_{name}.py"))
  module = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
  loader.exec_module(module)
  return module


table, roles = load("projects_table_browser"), load("roles_browser")
projects, deletes, org, shot = table.projects, table.deletes, table.org, table.shot
still_page, baseline = projects.still_page, projects.baseline
PAY, CHECKOUT, API, HOOKS, LEDGER, TREE = table.PAY, table.CHECKOUT, table.API, table.HOOKS, table.LEDGER, table.TREE
DESK, NARROW, TABLET, UNDER = org.DESK, (1024, 768), (840, 1100), (839, 1100)
SIZES = [DESK, NARROW, TABLET]
icon, box, typed, ticked, kept = column_filter.icon, column_filter.box, column_filter.typed, column_filter.ticked, column_filter.kept


def listed(page):
  return page.locator(table.TABLE)


def said(page):
  return page.locator(f"{table.STRIP} [role=status]")


def unfilter(page):
  return page.locator(table.STRIP).get_by_role("button", name="Clear filters")


def pressed(page, locator):
  """The mouse at the middle of what is drawn, whatever is there."""
  at = locator.bounding_box()
  page.mouse.click(at["x"] + at["width"] / 2, at["y"] + at["height"] / 2)


@pytest.mark.parametrize("size", SIZES)
def test_a_column_is_filtered_by_a_text_from_its_header(still_page, size):
  opened, expect = still_page
  page = projects.opened_on(opened, deletes.delete_stand(), size)
  at = listed(page)
  projects.rows_are(expect, page, TREE)
  # No row over the table for a filter: the table starts where the list does.
  expect(page.locator("#projects-filter")).to_be_hidden()
  expect(page.locator("#projects-list .nk-pane-head")).to_be_hidden()
  expect(said(page)).to_have_text("5 Projects · Tick rows to act on them")
  expect(unfilter(page)).to_be_hidden()
  before = at.locator("thead").bounding_box()["y"]
  pressed(page, icon(at, "Name"))
  expect(box(at)).to_have_attribute("role", "dialog")
  expect(box(at)).to_have_accessible_name("Filter by Name")
  expect(icon(at, "Name")).to_have_attribute("aria-expanded", "true")
  field = box(at).get_by_role("textbox", name="Name has…")
  expect(field).to_be_focused()
  expect(box(at)).to_be_in_viewport(ratio=1)
  page.keyboard.type("api")
  projects.rows_are(expect, page, [API, HOOKS])
  expect(field).to_be_focused()
  expect(said(page)).to_have_text("2 of 5 Projects · Tick rows to act on them")
  kept(at, expect, "Name", "api")
  expect(icon(at, "Name")).to_have_attribute("title", "Name: api")
  expect(icon(at, "Teams")).to_have_attribute("title", "Filter by Teams")
  # The header stays where it was.
  page.wait_for_function("([head, top]) => head.getBoundingClientRect().y === top", arg=[at.locator("thead").element_handle(), before])
  shot(page, "text")
  # The picture's still page takes the focus away.
  field.focus()
  baseline.assert_no_overflow(page)
  page.keyboard.press("Enter")
  expect(box(at)).to_have_count(0)
  expect(icon(at, "Name")).to_be_focused()
  expect(icon(at, "Name")).to_have_attribute("aria-expanded", "false")
  # The header's sort was never pressed.
  expect(at.locator('th[aria-sort="ascending"]')).to_have_accessible_name("Name")
  pressed(page, icon(at, "Name"))
  expect(field).to_have_value("api")
  pressed(page, box(at).get_by_role("button", name="Clear"))
  projects.rows_are(expect, page, TREE)
  expect(icon(at, "Name")).to_be_focused()
  kept(at, expect, "Name", None)


@pytest.mark.parametrize("size", SIZES)
def test_a_column_of_few_words_is_filtered_by_its_values_with_another_column(still_page, size):
  opened, expect = still_page
  page = roles.opened_on(opened, roles.roles_stand(), size)
  at = page.locator("#roles-rows .nk-data-table")
  rows = at.locator("tbody tr")
  every = rows.count()
  pressed(page, icon(at, "From"))
  choices = box(at).get_by_role("checkbox")
  expect(choices).to_have_count(2)
  expect(box(at).get_by_role("textbox")).to_have_count(0)
  expect(choices.first).to_be_focused()
  expect(box(at)).to_be_in_viewport(ratio=1)
  own = box(at).get_by_role("checkbox", name="Created here")
  pressed(page, own)
  expect(own).to_be_checked()
  expect(rows).to_have_count(len(roles.OWN))
  expect(at.locator("tbody td:nth-child(3)")).to_have_text(["Created here"] * len(roles.OWN))
  expect(roles.said(page)).to_contain_text(f"{len(roles.OWN)} of {every} roles")
  page.keyboard.press("Escape")
  expect(icon(at, "From")).to_be_focused()
  kept(at, expect, "From", "Created here")
  # The two together, and either one alone.
  typed(at, "Name", "manager")
  expect(at.locator("tbody a")).to_have_text(["release-manager"])
  ticked(at, "From", "Created here")
  kept(at, expect, "From", None)
  kept(at, expect, "Name", "manager")


@pytest.mark.parametrize("size", SIZES)
def test_with_no_row_left_the_strip_still_clears_the_filters(still_page, size):
  opened, expect = still_page
  page = projects.opened_on(opened, deletes.delete_stand(), size)
  at = listed(page)
  typed(at, "Name", "nothing like it")
  expect(at.locator(".nk-data-table-none")).to_have_text("Nothing matches the filters.")
  typed(at, "Teams", "1")
  expect(said(page)).to_have_text("0 of 5 Projects")
  expect(at.locator("thead")).to_be_visible()
  shot(page, "none-left")
  pressed(page, unfilter(page))
  projects.rows_are(expect, page, TREE)
  expect(unfilter(page)).to_be_hidden()
  expect(icon(at, "Name")).to_be_focused()
  for column in ("Name", "Teams"):
    kept(at, expect, column, None)


@pytest.mark.parametrize("size", SIZES)
def test_the_keyboard_alone_filters_and_clears(still_page, size):
  opened, expect = still_page
  page = projects.opened_on(opened, deletes.delete_stand(), size)
  at, press = listed(page), page.keyboard.press
  at.get_by_role("button", name="Name", exact=True).focus()
  press("Tab")
  expect(icon(at, "Name")).to_be_focused()
  press("Enter")
  page.keyboard.type("ledger")
  projects.rows_are(expect, page, [LEDGER])
  press("Escape")
  expect(icon(at, "Name")).to_be_focused()
  press("Space")
  field = box(at).get_by_role("textbox")
  expect(field).to_have_value("ledger")
  press("Tab")
  expect(box(at).get_by_role("button", name="Clear")).to_be_focused()
  press("Shift+Tab")
  expect(field).to_be_focused()
  # Past its last control the box closes, and the keys go on from its icon.
  press("Tab")
  press("Tab")
  expect(box(at)).to_have_count(0)
  expect(icon(at, "Name")).to_be_focused()
  press("Tab")
  expect(at.get_by_role("button", name="Sub-projects", exact=True)).to_be_focused()
  unfilter(page).focus()
  press("Enter")
  projects.rows_are(expect, page, TREE)
  expect(icon(at, "Name")).to_be_focused()


@pytest.mark.parametrize("size", SIZES)
def test_back_from_an_item_finds_the_filters(still_page, size):
  opened, expect = still_page
  stand = deletes.delete_stand()
  page = projects.opened_on(opened, stand, size)
  at = listed(page)
  typed(at, "Name", "payments")
  typed(at, "Teams", "1")
  projects.rows_are(expect, page, [LEDGER, HOOKS])
  for way in ("browser", "arrow", "reload"):
    table.link(page, LEDGER).click()
    expect(page.locator("#app-step").get_by_role("status")).to_have_text("1 of 2")
    if way == "reload":
      page.reload()
      expect(page.locator("#app-step").get_by_role("status")).to_have_text("1 of 2")
    if way == "browser":
      page.go_back()
    else:
      page.locator("#app-back").click()
    table.at(page, expect, stand, "#/projects")
    projects.rows_are(expect, page, [LEDGER, HOOKS])
    kept(at, expect, "Name", "payments")
    kept(at, expect, "Teams", "1")


def test_a_press_outside_closes_the_box_and_a_press_in_the_header_does_what_it_says(still_page):
  opened, expect = still_page
  page = projects.opened_on(opened, deletes.delete_stand(), DESK)
  at = listed(page)
  pressed(page, icon(at, "Name"))
  pressed(page, said(page))
  expect(box(at)).to_have_count(0)
  expect(icon(at, "Name")).to_be_focused()
  # Another icon: its box in place of the first.
  pressed(page, icon(at, "Name"))
  pressed(page, icon(at, "Teams"))
  expect(box(at)).to_have_count(1)
  expect(box(at)).to_have_accessible_name("Filter by Teams")
  expect(box(at)).to_be_in_viewport(ratio=1)
  # Its own icon closes it.
  pressed(page, icon(at, "Teams"))
  expect(box(at)).to_have_count(0)
  # The sort goes on with a filter on, and takes the focus.
  typed(at, "Name", "payments")
  pressed(page, icon(at, "Name"))
  pressed(page, at.get_by_role("button", name="Name", exact=True))
  expect(box(at)).to_have_count(0)
  expect(at.get_by_role("button", name="Name", exact=True)).to_be_focused()
  projects.rows_are(expect, page, [HOOKS, API, LEDGER, PAY])


def test_the_press_that_closes_the_box_does_its_own_work(still_page):
  """A row's checkbox, the page's and a name's link, each pressed once with a box open."""
  opened, expect = still_page
  stand = deletes.delete_stand()
  page = projects.opened_on(opened, stand, DESK)
  deletes.known(page, expect)
  at = listed(page)
  row, whole = table.box(page, PAY), at.locator('[data-act="tick-page"]')
  for control, count in ((row, 1), (whole, 5)):
    pressed(page, icon(at, "Teams"))
    expect(box(at)).to_have_count(1)
    pressed(page, control)
    expect(box(at)).to_have_count(0)
    expect(control).to_be_checked()
    expect(control).to_be_focused()
    expect(said(page)).to_contain_text(f"{count} selected")
  pressed(page, icon(at, "Teams"))
  expect(box(at)).to_have_count(1)
  pressed(page, table.link(page, PAY))
  expect(box(at)).to_have_count(0)
  table.at(page, expect, stand, f"#/projects/projects/{PAY}")


@pytest.mark.parametrize("key", ["Escape", "Enter"])
def test_the_keys_still_close_the_box_after_a_press_on_its_blank_area(still_page, key):
  opened, expect = still_page
  page = projects.opened_on(opened, deletes.delete_stand(), DESK)
  at = listed(page)
  pressed(page, icon(at, "Name"))
  place = box(at).bounding_box()
  page.mouse.click(place["x"] + 5, place["y"] + place["height"] - 5)
  expect(box(at)).to_have_count(1)
  page.keyboard.press(key)
  expect(box(at)).to_have_count(0)
  expect(icon(at, "Name")).to_be_focused()


def test_a_filter_starts_at_the_first_page_and_keeps_the_ticks(still_page):
  opened, expect = still_page
  page = projects.opened_on(opened, table.many(deletes.delete_stand()), DESK)
  at = listed(page)
  table.box(page, "prj-many000002").check()
  at.locator('[data-act="next"]').click()
  expect(at.locator("tbody a").first).to_have_text("p-26")
  typed(at, "Name", "p-5")
  expect(at.locator("tbody a").first).to_have_text("p-5")
  expect(at.locator(".nk-data-table-foot [role=status]")).to_have_text("Showing 1 to 11 of 11 (60 in all)")
  expect(said(page)).to_contain_text("1 selected · 1 hidden by the filter")
  unfilter(page).click()
  expect(table.box(page, "prj-many000002")).to_be_checked()


def test_the_chips_and_the_filters_apply_together(still_page):
  opened, expect = still_page
  stand = org.org_stand()
  ended = [org.environment(name, "Project", PAY) for name in ("pay-old", "pay-late")]
  for each in ended:
    each["status"]["phase"] = "Expired"
  stand.reads[table.ENVIRONMENTS] = (200, {"items": [org.environment("pay-dev", "Project", PAY), *ended]})
  page = projects.opened_on(opened, stand, DESK, route=f"#/projects/open/{PAY}")
  at = listed(page)
  expect(page.locator("#projects-chips")).to_be_visible()
  expect(page.locator("#projects-filter")).to_be_hidden()
  typed(at, "Name", "pay-")
  projects.rows_are(expect, page, ["pay-dev"])
  page.locator('#projects-chips [data-status="expired"]').click()
  projects.rows_are(expect, page, ["pay-late", "pay-old"])
  typed(at, "Name", "old")
  projects.rows_are(expect, page, ["pay-old"])
  expect(said(page)).to_have_text("1 of 2 Environments")
  pressed(page, icon(at, "State"))
  expect(box(at).locator("label")).to_have_text(["Expired"])


def test_a_list_with_no_command_has_a_strip_only_while_a_filter_is_on(still_page):
  opened, expect = still_page
  stand = org.org_stand()
  stand.can[("teams", PAY)] = (200, {"allowed": False})
  page = projects.opened_on(opened, stand, DESK, route=f"#/projects/open/{PAY}/teams")
  at = listed(page)
  expect(at.locator("tbody tr")).to_have_count(2)
  expect(page.locator(table.STRIP)).to_have_count(0)
  # What the status says as the strip comes: a reader says the words that are written in one already there.
  page.evaluate("""(at) => {
    window.came = [];
    new MutationObserver((all) => { for (const each of all) for (const node of each.addedNodes) if (node.matches?.(".nk-data-table-strip")) {
      const status = node.querySelector("[role=status]"); window.came.push([status.textContent, status.hidden]); } }).observe(document.querySelector(at), { childList: true });
  }""", table.TABLE)
  pressed(page, icon(at, "Name"))
  page.keyboard.type("nothing like it")
  expect(said(page)).to_have_text("0 of 2 teams")
  page.wait_for_function("() => JSON.stringify(window.came) === JSON.stringify([['', false]])", timeout=5000)
  # The strip came over the header: the box went down with it.
  page.wait_for_function("""([box, icon]) => { const [one, other] = [box, icon].map((each) => each.getBoundingClientRect()); return one.top > other.bottom && one.top < other.bottom + 12; }""",
                         arg=[box(at).element_handle(), icon(at, "Name").element_handle()])
  page.keyboard.press("Escape")
  pressed(page, unfilter(page))
  expect(page.locator(table.STRIP)).to_have_count(0)
  expect(icon(at, "Name")).to_be_focused()


def test_a_column_a_narrow_frame_leaves_out_stays_while_it_filters(still_page):
  """A list is never filtered by a column that is not in sight."""
  opened, expect = still_page
  page = projects.opened_on(opened, org.org_stand(), DESK, route=f"#/projects/open/{PAY}")
  at = listed(page)
  typed(at, "Serves", "payments")
  page.set_viewport_size({"width": 840, "height": 1100})
  kept(at, expect, "Serves", "payments")
  expect(icon(at, "Serves")).to_be_visible()
  pressed(page, icon(at, "Serves"))
  expect(box(at)).to_be_in_viewport(ratio=1)
  box(at).get_by_role("button", name="Clear").click()
  expect(icon(at, "Serves")).to_be_hidden()
  expect(at.get_by_role("button", name="Name", exact=True)).to_be_focused()


def test_each_side_of_840_px_shows_the_filter_that_applies_there(still_page):
  opened, expect = still_page
  page = projects.opened_on(opened, deletes.delete_stand(), DESK)
  at = listed(page)
  typed(at, "Name", "ledger")
  pressed(page, icon(at, "Name"))
  page.set_viewport_size({"width": UNDER[0], "height": UNDER[1]})
  # The rows have a field of their own, empty, and every Project; the box is gone with its table.
  expect(page.locator(column_filter.BOX)).to_have_count(0)
  field = page.locator("#projects-filter")
  expect(field).to_be_visible()
  expect(field).to_have_value("")
  expect(page.locator("#projects-rows [data-kind]")).to_have_count(5)
  field.fill("checkout")
  expect(page.locator("#projects-rows [data-kind]")).to_have_count(1)
  page.set_viewport_size({"width": DESK[0], "height": DESK[1]})
  projects.rows_are(expect, page, [LEDGER])
  kept(at, expect, "Name", "ledger")
  expect(said(page)).to_contain_text("1 of 5 Projects")
  expect(field).to_be_hidden()


def test_what_a_person_typed_or_named_is_text(still_page):
  opened, expect = still_page
  page = projects.opened_on(opened, deletes.delete_stand(), DESK)
  at, evil = listed(page), "<img src=x onerror=alert(1)>"
  typed(at, "Name", evil)
  kept(at, expect, "Name", evil)
  expect(icon(at, "Name")).to_have_attribute("title", f"Name: {evil}")
  expect(page.locator("#projects img[src=x]")).to_have_count(0)


def test_the_filters_speak_portuguese_and_a_value_ticked_in_english_still_filters(still_page):
  opened, expect = still_page
  page = roles.opened_on(opened, roles.roles_stand(), DESK)
  at = page.locator("#roles-rows .nk-data-table")
  ticked(at, "From", "Created here")
  page.locator('[data-language="pt-BR"]').first.dispatch_event("click")
  expect(at.locator("tbody tr")).to_have_count(len(roles.OWN))
  expect(icon(at, "Origem")).to_have_accessible_name("Filtrar por Origem, agora Criado aqui")
  expect(roles.strip(page).get_by_role("button", name="Limpar filtros")).to_be_visible()
  expect(roles.said(page)).to_contain_text(f"{len(roles.OWN)} de ")
  pressed(page, icon(at, "Nome"))
  expect(box(at).get_by_role("textbox", name="Nome contém…")).to_be_focused()
  expect(box(at).get_by_role("button", name="Limpar")).to_be_visible()


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_a_box_open_follows_the_rules_of_accessibility(still_page, scheme):
  opened, expect = still_page
  page = projects.opened_on(opened, deletes.delete_stand(), DESK, scheme=scheme)
  at = listed(page)
  typed(at, "Teams", "1")
  pressed(page, icon(at, "Name"))
  page.keyboard.type("pay")
  expect(at.locator("tbody tr")).to_have_count(2)
  shot(page, "box-text", scheme)
  assert wcag.broken(page, f"column-filter-text-{scheme}") == ""
  page = roles.opened_on(opened, roles.roles_stand(), DESK, scheme=scheme)
  at = page.locator("#roles-rows .nk-data-table")
  pressed(page, icon(at, "From"))
  box(at).get_by_role("checkbox", name="Created here").check()
  shot(page, "box-values", scheme)
  assert wcag.broken(page, f"column-filter-values-{scheme}") == ""
