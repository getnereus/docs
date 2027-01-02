"""The one filter of a data table (#4887, nds/components/data-table), in the real portal: a field in the table's strip, whose words are found in any
column and marked, column:word for a column alone, which the column's icon writes, and the keys that go between the field and the rows; on the
Roles, the Projects and an opened item's own lists, and over the same lists' rows on a phone. The Rooms' are in
test_reef_rooms_table_browser.py. Skips when there is no browser. NEREUS_SHOTS=<folder> keeps a picture of each step."""
import importlib.machinery
import importlib.util
import pathlib

import pytest
import wcag

import table_filter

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
DESK, NARROW, TABLET = org.DESK, (1024, 768), (840, 1100)
SIZES = [DESK, NARROW, TABLET]
# The issue's own: the first three are rows, until #4888 brings the table to an upright tablet.
ASKED = [(360, 680), (390, 844), (768, 1024), (1280, 800)]
ROLES = "#roles-rows .nk-data-table"
icon, field, typed, kept = table_filter.icon, table_filter.field, table_filter.typed, table_filter.kept


def listed(page):
  return page.locator(table.TABLE)


def said(at):
  return at.locator(".nk-data-table-strip [role=status]")


def counted(page, part):
  """What is said over the rows of a phone: the words in sight, and the ones read aloud."""
  return page.locator(f"{part} .nk-rows-said > span").first, page.locator(f"{part} .nk-rows-said [role=status]")


def names_are(expect, at, names):
  expect(at.locator("tbody a")).to_have_text(names)


def platform_roles(at):
  return at.locator("tbody tr", has_text="The platform")


@pytest.mark.parametrize("size", SIZES)
def test_the_words_typed_are_found_in_any_column_and_marked(still_page, size):
  opened, expect = still_page
  page = roles.opened_on(opened, roles.roles_stand(), size)
  at = page.locator(ROLES)
  every, built_in = at.locator("tbody tr").count(), platform_roles(at).count()
  one = field(at)
  expect(one).to_have_accessible_name("Filter roles, in every column")
  expect(one).to_have_attribute("placeholder", "Filter roles")
  expect(at.locator(".nk-data-table-find")).to_be_in_viewport(ratio=1)
  # It is the only one: the field of the rows is not there, and no header has one.
  expect(page.locator("#roles input:visible:not([type=checkbox])")).to_have_count(1)
  expect(said(at)).to_have_text(f"{every} roles")
  expect(at.get_by_role("button", name="Clear the filter")).to_have_count(0)
  before = at.locator("thead").bounding_box()["y"]
  one.click()
  page.keyboard.type("PLAT")
  expect(at.locator("tbody tr")).to_have_count(built_in)
  expect(said(at)).to_have_text(f"{built_in} of {every} roles")
  expect(at.locator("tbody mark")).to_have_text(["plat"] * built_in)
  expect(one).to_be_focused()
  # Nothing was pushed down.
  page.wait_for_function("([head, top]) => head.getBoundingClientRect().y === top", arg=[at.locator("thead").element_handle(), before])
  # Another word holds too, in another column.
  page.keyboard.type(" admin")
  names_are(expect, at, ["administrator"])
  expect(at.locator("tbody a mark")).to_have_text(["admin"])
  baseline.assert_no_overflow(page)
  shot(page, "words")
  at.get_by_role("button", name="Clear the filter").click()
  expect(at.locator("tbody tr")).to_have_count(every)
  expect(at.locator("mark")).to_have_count(0)
  expect(one).to_be_focused()
  expect(one).to_have_value("")


@pytest.mark.parametrize("size", SIZES)
def test_a_column_s_icon_writes_it_in_the_field_and_its_word_filters_it_alone(still_page, size):
  opened, expect = still_page
  page = roles.opened_on(opened, roles.roles_stand(own=[*roles.OWN, roles.role("platform-watcher", "*:*:list")]), size)
  at = page.locator(ROLES)
  every, built_in = at.locator("tbody tr").count(), platform_roles(at).count()
  from_it = at.locator("thead th", has=page.locator('[data-id="from"]'))
  icon(at, "From").click()
  expect(field(at)).to_be_focused()
  expect(field(at)).to_have_value("from:")
  page.keyboard.type("platform")
  # The role made here whose name says platform is not one of them.
  expect(at.locator("tbody tr")).to_have_count(built_in)
  expect(at.locator('[data-id="platform-watcher"]')).to_have_count(0)
  expect(at.locator("tbody mark")).to_have_text(["platform"] * built_in)
  # It shows with the pointer and the focus elsewhere.
  page.mouse.move(0, 0)
  expect(icon(at, "From")).to_have_accessible_name("Filter by From, a filter is on")
  expect(icon(at, "From")).to_have_css("opacity", "1")
  expect(from_it).to_have_css("font-weight", "700")
  expect(icon(at, "Gives")).to_have_css("opacity", "0")
  shot(page, "column")
  # A second column beside it, and the first one's word selected when its icon is pressed again.
  icon(at, "Name").click()
  page.keyboard.type("admin")
  expect(field(at)).to_have_value("from:platform name:admin")
  names_are(expect, at, ["administrator"])
  icon(at, "From").click()
  page.keyboard.type("here")
  expect(field(at)).to_have_value("from:here name:admin")
  expect(said(at)).to_have_text(f"0 of {every} roles")
  # A name before the : that is no column's is searched as it is.
  field(at).fill("release:releases")
  names_are(expect, at, ["release-manager"])


@pytest.mark.parametrize("size", SIZES)
def test_the_keys_go_between_the_field_and_the_rows(still_page, size):
  opened, expect = still_page
  page = projects.opened_on(opened, deletes.delete_stand(), size)
  at, press = listed(page), page.keyboard.press
  table.link(page, LEDGER).focus()
  press("/")
  expect(field(at)).to_be_focused()
  expect(field(at)).to_have_value("")
  page.keyboard.type("payments")
  projects.rows_are(expect, page, [PAY, LEDGER, API, HOOKS])
  for key in ("ArrowDown", "Enter"):
    press(key)
    expect(table.link(page, PAY)).to_be_focused()
    press("ArrowUp")
    expect(field(at)).to_be_focused()
  press("ArrowDown")
  press("/")
  expect(field(at)).to_be_focused()
  expect(field(at)).to_have_value("payments")
  # Only from the first row: elsewhere the key is the page's.
  table.link(page, LEDGER).focus()
  press("ArrowUp")
  expect(table.link(page, LEDGER)).to_be_focused()
  # A / in the field is a letter of it, and Shift keeps the arrow for the text.
  field(at).fill("payments/led")
  projects.rows_are(expect, page, [LEDGER])
  page.keyboard.type("/")
  expect(field(at)).to_have_value("payments/led/")
  press("Home")
  press("Shift+ArrowDown")
  expect(field(at)).to_be_focused()
  press("Escape")
  expect(field(at)).to_have_value("")
  expect(field(at)).to_be_focused()
  projects.rows_are(expect, page, TREE)
  press("Escape")
  expect(table.link(page, TREE[0])).to_be_focused()


def test_with_no_row_found_the_focus_stays_and_the_filter_is_cleared_there(still_page):
  opened, expect = still_page
  page = projects.opened_on(opened, deletes.delete_stand(), DESK)
  at = listed(page)
  field(at).fill("nothing like it")
  none = at.locator(".nk-data-table-none")
  expect(none).to_contain_text("Nothing matches the filter.")
  expect(said(at)).to_have_text("0 of 5 Projects")
  field(at).press("ArrowDown")
  expect(field(at)).to_be_focused()
  none.get_by_role("button", name="Clear the filter").click()
  projects.rows_are(expect, page, TREE)
  expect(none).to_be_hidden()
  expect(table.link(page, TREE[0])).to_be_focused()


def test_the_first_row_found_from_a_list_scrolled_down_is_under_the_header(still_page):
  opened, expect = still_page
  page = projects.opened_on(opened, table.many(deletes.delete_stand()), DESK)
  at = listed(page)
  scroll = at.locator(".nk-data-table-scroll")
  scroll.evaluate("(node) => { node.scrollTop = 300; }")
  field(at).press("ArrowDown")
  expect(at.locator("tbody a").first).to_be_focused()
  expect(scroll).to_have_js_property("scrollTop", 0)
  scroll.evaluate("(node) => { node.scrollTop = 300; }")
  field(at).fill("p-")
  expect(scroll).to_have_js_property("scrollTop", 0)


@pytest.mark.parametrize("size", SIZES)
def test_back_from_an_item_finds_the_filter_and_previous_and_next_follow_it(still_page, size):
  opened, expect = still_page
  stand = deletes.delete_stand()
  page = projects.opened_on(opened, stand, size)
  at = listed(page)
  field(at).fill("payments teams:1")
  projects.rows_are(expect, page, [LEDGER, HOOKS])
  step = page.locator("#app-step")
  for way in ("browser", "arrow", "reload"):
    table.link(page, LEDGER).click()
    expect(step.get_by_role("status")).to_have_text("1 of 2")
    if way == "reload":
      page.reload()
      expect(step.get_by_role("status")).to_have_text("1 of 2")
    if way == "browser":
      page.go_back()
    else:
      page.locator("#app-back").click()
    table.at(page, expect, stand, "#/projects")
    projects.rows_are(expect, page, [LEDGER, HOOKS])
    expect(field(at)).to_have_value("payments teams:1")
    expect(said(at)).to_have_text("2 of 5 Projects")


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
  expect(said(at)).to_contain_text("1 selected · 1 hidden by the filter")
  field(at).press("Escape")
  expect(table.box(page, "prj-many000002")).to_be_checked()


def test_the_chips_and_the_filter_apply_together(still_page):
  opened, expect = still_page
  stand = org.org_stand()
  ended = [org.environment(name, "Project", PAY) for name in ("pay-old", "pay-late")]
  for each in ended:
    each["status"]["phase"] = "Expired"
  stand.reads[table.ENVIRONMENTS] = (200, {"items": [org.environment("pay-dev", "Project", PAY), *ended]})
  page = projects.opened_on(opened, stand, DESK, route=f"#/projects/projects/{PAY}?tab=environments")
  at = page.locator(table.OWN)
  expect(page.locator("#projects-env-chips")).to_be_visible()
  expect(page.locator("#projects-filter")).to_be_hidden()
  typed(at, "Name", "pay-")
  table.own_rows(expect, page, ["pay-dev"])
  page.locator('#projects-env-chips [data-status="expired"]').click()
  table.own_rows(expect, page, ["pay-late", "pay-old"])
  # The word of a state's chip is found and marked as any other.
  field(at).fill("old state:expired")
  table.own_rows(expect, page, ["pay-old"])
  expect(at.locator("tbody mark")).to_have_text(["old", "Expired"])
  expect(said(at)).to_have_text("1 of 2 Environments")


def test_a_list_with_no_command_and_an_item_s_own_lists_have_the_field_too(still_page):
  opened, expect = still_page
  stand = org.org_stand()
  stand.can[("teams", PAY)] = (200, {"allowed": False})
  page = projects.opened_on(opened, stand, DESK, route=f"#/projects/projects/{PAY}?tab=teams")
  at = page.locator(table.OWN)
  expect(at.locator("tbody tr")).to_have_count(2)
  expect(field(at)).to_have_accessible_name("Filter teams, in every column")
  expect(said(at)).to_have_text("2 teams")
  page = roles.opened_on(opened, roles.roles_stand(), DESK, route="#/roles/release-manager")
  rules = page.locator("#roles-allows .nk-data-table")
  every = rules.locator("tbody tr").count()
  field(rules).fill("rule:delivery")
  expect(rules.locator("tbody tr")).to_have_count(1)
  expect(rules.locator("tbody code mark")).to_have_text(["delivery"])
  expect(said(rules)).to_have_text(f"1 of {every} rules")
  # Its rows have no link and no checkbox: nothing there takes the focus.
  field(rules).press("ArrowDown")
  expect(field(rules)).to_be_focused()
  # The Bindings, in the next tab, are another list, with a filter of its own; each row's checkbox takes the focus.
  roles.to_tab(page, "bindings")
  holders = page.locator("#roles-holders .nk-data-table")
  expect(field(holders)).to_have_value("")
  field(holders).press("ArrowDown")
  expect(holders.locator("tbody input").first).to_be_focused()


def test_a_column_a_narrow_frame_leaves_out_stays_while_it_filters(still_page):
  """A list is never filtered by a column that is not in sight."""
  opened, expect = still_page
  page = projects.opened_on(opened, org.org_stand(), DESK, route=f"#/projects/projects/{PAY}?tab=environments")
  at = page.locator(table.OWN)
  typed(at, "Serves", "payments")
  page.set_viewport_size({"width": 840, "height": 1100})
  kept(at, expect, "Serves", "payments")
  expect(icon(at, "Serves")).to_be_visible()
  field(at).press("Escape")
  expect(at.locator('[data-act="filter"][data-id="serves"]')).to_be_hidden()
  expect(field(at)).to_be_focused()


@pytest.mark.parametrize("size", [(360, 680), (768, 1024)])
def test_the_rows_of_a_phone_are_filtered_the_same_way(still_page, size):
  opened, expect = still_page
  page = roles.opened_on(opened, roles.roles_stand(own=[*roles.OWN, roles.role("platform-watcher", "*:*:list")]), size)
  rows = page.locator("#roles-rows [data-kind=role]")
  every = rows.count()
  one, (count, aloud) = field(page.locator("#roles-list")), counted(page, "#roles-list")
  expect(one).to_have_attribute("placeholder", "Filter roles")
  expect(count).to_have_text("")
  one.fill("from:platform")
  expect(rows).to_have_count(len(roles.PLATFORM))
  expect(page.locator('#roles-rows [data-id="platform-watcher"]')).to_have_count(0)
  expect(count).to_have_text(f"{len(roles.PLATFORM)} of {every} roles")
  expect(aloud).to_have_text(f"{len(roles.PLATFORM)} of {every} roles")
  one.fill("from:here watch")
  expect(rows).to_have_count(1)
  expect(rows.locator("mark")).to_have_text(["watch"])
  baseline.assert_no_overflow(page)
  shot(page, "rows")
  page = projects.opened_on(opened, deletes.delete_stand(), size)
  page.locator("#projects-filter").fill("name:ledger teams:1")
  # The tree keeps what is over the one found, and does not count it.
  projects.rows_are(expect, page, [PAY, LEDGER])
  expect(counted(page, "#projects-list")[0]).to_have_text("1 of 5 Projects")


@pytest.mark.parametrize("size", [(360, 680), (768, 1024)])
def test_a_column_s_word_is_marked_in_its_own_piece_of_a_phone_s_line(still_page, size):
  opened, expect = still_page
  page = projects.opened_on(opened, deletes.delete_stand(), size)
  one, rows = page.locator("#projects-filter"), page.locator("#projects-rows")
  line = lambda node: rows.locator(f'[data-id="{node}"] .nk-pane-row-meta')  # noqa: E731
  # With nothing to mark a line is one text: a node for each piece would move its letters.
  whole = """(rows) => {
    const lines = [...document.querySelectorAll(`${rows} .nk-pane-row-meta`)];
    return lines.length > 0 && lines.every(({ childNodes: [first, ...rest] }) => first?.nodeType === Node.TEXT_NODE && !rest.length);
  }"""
  page.wait_for_function(whole, arg="#projects-rows")
  one.fill("teams:1")
  for node in (CHECKOUT, LEDGER, HOOKS):
    expect(line(node).locator("mark")).to_have_text(["1"])
    page.wait_for_function("(id) => document.querySelector(`#projects-rows [data-id='${id}'] .nk-pane-row-meta mark`)?.nextSibling?.data.startsWith(' team')", arg=node)
  # Over the ones found, for the tree alone: 1 sub-project, 1 Environment and no team.
  expect(line(API)).to_have_text("1 sub-project · 1 Environment · 0 teams")
  expect(line(API).locator("mark")).to_have_count(0)
  # A word of no column is marked wherever it is, and a column the line does not say nowhere in it.
  one.fill("2")
  expect(line(PAY).locator("mark")).to_have_text(["2", "2"])
  one.fill("")
  expect(rows.locator("mark")).to_have_count(0)
  page.wait_for_function(whole, arg="#projects-rows")
  page = roles.opened_on(opened, roles.roles_stand(), size)
  page.wait_for_function(whole, arg="#roles-rows")
  field(page.locator("#roles-list")).fill("place:anywhere gives:rule")
  expect(page.locator("#roles-rows .nk-pane-row-meta mark").first).to_have_text("rule")
  # What a role gives is the line's first piece, and no mark is past its dot.
  page.wait_for_function("""() => [...document.querySelectorAll("#roles-rows .nk-pane-row-meta mark")].every((mark) => {
    for (let before = mark.previousSibling; before; before = before.previousSibling) {
      if (before.textContent.includes(" · ")) {
        return false;
      }
    }
    return true;
  })""")


@pytest.mark.parametrize("size", [(360, 680), (768, 1024)])
def test_the_button_that_clears_is_under_the_sentence_with_the_kit_s_gap(still_page, size):
  opened, expect = still_page
  page = projects.opened_on(opened, deletes.delete_stand(), size)
  page.locator("#projects-filter").fill("nothing like it")
  none = page.locator("#projects-rows .nk-pane-none")
  button = none.get_by_role("button", name="Clear the filter")
  expect(button).to_be_visible()
  gap = none.evaluate('''(node) => {
    const words = document.createRange();
    words.selectNode(node.firstChild);
    return node.querySelector("button").getBoundingClientRect().top - words.getBoundingClientRect().bottom;
  }''')
  assert 12 <= gap <= 16, gap
  box, whole = button.bounding_box(), none.bounding_box()
  assert abs(box["x"] + box["width"] / 2 - whole["x"] - whole["width"] / 2) < 1


@pytest.mark.parametrize("size", [(360, 680), (768, 1024)])
def test_the_field_of_a_phone_is_the_table_s_own_with_its_keys_and_its_buttons(still_page, size):
  opened, expect = still_page
  page = roles.opened_on(opened, roles.roles_stand(), size)
  part, rows, press = page.locator("#roles-list"), page.locator("#roles-rows [data-kind=role]"), page.keyboard.press
  every, one = rows.count(), field(part)
  cross = part.get_by_role("button", name="Clear the filter")
  expect(cross).to_have_count(0)
  one.fill("platform")
  expect(cross).to_have_js_property("offsetWidth", 44)
  expect(cross).to_have_js_property("offsetHeight", 44)
  expect(part.locator("kbd")).to_be_hidden()
  for key in ("ArrowDown", "Enter"):
    press(key)
    expect(rows.first).to_be_focused()
    press("ArrowUp")
    expect(one).to_be_focused()
  press("ArrowDown")
  press("/")
  expect(one).to_be_focused()
  expect(one).to_have_value("platform")
  cross.click()
  expect(rows).to_have_count(every)
  expect(one).to_be_focused()
  one.fill("nothing like it")
  expect(counted(page, "#roles-list")[0]).to_have_text(f"0 of {every} roles")
  again = page.locator("#roles-rows .nk-pane-none").get_by_role("button", name="Clear the filter")
  expect(again).to_have_js_property("offsetHeight", 44)
  baseline.assert_no_overflow(page)
  shot(page, "rows-none")
  again.click()
  expect(rows).to_have_count(every)
  expect(rows.first).to_be_focused()
  # Escape on a row clears it, and the focus stays on that row.
  one.fill("platform")
  row = rows.nth(1)
  name = row.get_attribute("data-id")
  row.focus()
  press("Escape")
  expect(one).to_have_value("")
  expect(rows).to_have_count(every)
  expect(page.locator(f'#roles-rows [data-id="{name}"]')).to_be_focused()


def test_the_rows_and_the_table_have_one_filter(still_page):
  """Across the width that turns the rows into a table, either way, and on the browser's entry."""
  opened, expect = still_page
  under, over = (839, 1100), (840, 1100)
  page = roles.opened_on(opened, roles.roles_stand(), under)
  rows, at = page.locator("#roles-rows [data-kind=role]"), page.locator(ROLES)
  field(page.locator("#roles-list .nk-pane-head")).fill("from:platform")
  expect(rows).to_have_count(len(roles.PLATFORM))
  page.set_viewport_size({"width": over[0], "height": over[1]})
  kept(at, expect, "From", "platform")
  expect(at.locator("tbody tr")).to_have_count(len(roles.PLATFORM))
  field(at).fill("from:here")
  page.set_viewport_size({"width": under[0], "height": under[1]})
  expect(field(page.locator("#roles-list .nk-pane-head"))).to_have_value("from:here")
  expect(rows).to_have_count(len(roles.OWN))
  page = projects.opened_on(opened, deletes.delete_stand(), over)
  field(listed(page)).fill("name:ledger")
  projects.rows_are(expect, page, [LEDGER])
  page.set_viewport_size({"width": under[0], "height": under[1]})
  expect(page.locator("#projects-filter")).to_have_value("name:ledger")
  projects.rows_are(expect, page, [PAY, LEDGER])


@pytest.mark.parametrize("size", [(360, 680), DESK])
def test_another_language_names_the_columns_of_a_filter_already_on(still_page, size):
  opened, expect = still_page
  page = roles.opened_on(opened, roles.roles_stand(), size)
  one = field(page.locator("#roles-list"))
  found = page.locator("#roles-rows [data-kind=role]")
  one.fill("from:platform name:a")
  before = found.count()
  # What a cell says is another word in another language: the name of the column alone is rewritten.
  page.locator('[data-language="pt-BR"]').first.dispatch_event("click")
  expect(one).to_have_value("origem:platform nome:a")
  one.fill("origem:plataforma nome:a")
  expect(found).to_have_count(before)
  page.locator('[data-language="en"]').first.dispatch_event("click")
  expect(one).to_have_value("from:plataforma name:a")


@pytest.mark.parametrize("size", [(360, 680), DESK])
def test_a_reader_hears_the_count_once_when_the_typing_rests(still_page, size):
  opened, expect = still_page
  page = roles.opened_on(opened, roles.roles_stand(), size)
  every = page.locator("#roles-rows [data-kind=role]").count()
  # The count of a table that has just opened is said first, on its own. From there on the page's timers stand still and only the test moves
  # them: a machine that is slow between two keys is no rest.
  if size == DESK:
    expect(said(page.locator("#roles-list"))).to_have_text(f"{every} roles")
  now = page.evaluate("new Date().toISOString()")
  page.clock.set_fixed_time(now)
  page.clock.pause_at(now)
  # Every sentence of a live part of the list, in the order it is said, with none said before.
  page.evaluate("""() => {
    window.heard = [];
    const live = (node) => node.parentElement?.closest("[role=status]:not([aria-live=off]), [role=alert]") || (node.matches?.("[role=status]:not([aria-live=off])") ? node : null);
    new MutationObserver((records) => {
      for (const at of new Set(records.map(({ target }) => live(target)).filter(Boolean))) {
        if (at.textContent) {
          window.heard.push(at.textContent);
        }
      }
    }).observe(document.querySelector("#roles-list"), { subtree: true, childList: true, characterData: true });
  }""")
  field(page.locator("#roles-list")).click()
  for key in "platform":
    page.clock.run_for(400)
    page.keyboard.type(key)
  count = page.locator("#roles-rows [data-kind=role]").count()
  assert 0 < count < every
  # What is heard only grows, and each wait comes after the clock has moved: a sentence said too early, or twice, stays there and the wait fails.
  def heard(sentences):
    page.wait_for_function("(want) => JSON.stringify(window.heard) === JSON.stringify(want)", arg=sentences, timeout=5000)

  # Eight keys with no rest of 500 ms between them, and 499 ms after the last one: nothing yet.
  page.clock.run_for(499)
  heard([])
  page.clock.run_for(1)
  heard([f"{count} of {every} roles"])
  page.clock.run_for(5000)
  heard([f"{count} of {every} roles"])


@pytest.mark.parametrize("size", SIZES)
def test_escape_on_a_row_or_a_header_clears_the_filter_and_slash_on_a_header_writes_its_column(still_page, size):
  opened, expect = still_page
  page = projects.opened_on(opened, deletes.delete_stand(), size)
  at, press = listed(page), page.keyboard.press
  header = at.get_by_role("button", name="Teams", exact=True)
  header.focus()
  press("/")
  expect(field(at)).to_be_focused()
  expect(field(at)).to_have_value("teams:")
  page.keyboard.type("1")
  projects.rows_are(expect, page, [CHECKOUT, LEDGER, HOOKS])
  # Its word is selected when the column is already there.
  icon(at, "Teams").focus()
  press("/")
  page.keyboard.type("1")
  expect(field(at)).to_have_value("teams:1")
  for held in (header, table.link(page, HOOKS)):
    field(at).fill("teams:1")
    projects.rows_are(expect, page, [CHECKOUT, LEDGER, HOOKS])
    held.focus()
    press("Escape")
    expect(field(at)).to_have_value("")
    projects.rows_are(expect, page, TREE)
    expect(held).to_be_focused()


def test_a_more_specific_escape_goes_before_the_filter_s(still_page):
  opened, expect = still_page
  page = projects.opened_on(opened, deletes.delete_stand(), DESK)
  at, press = listed(page), page.keyboard.press
  field(at).fill("payments")
  # The ticks first, with the focus where it was, then the filter.
  box = table.box(page, LEDGER)
  box.check()
  press("Escape")
  expect(box).not_to_be_checked()
  expect(box).to_be_focused()
  expect(field(at)).to_have_value("payments")
  press("Escape")
  expect(field(at)).to_have_value("")
  expect(box).to_be_focused()
  # A dialog over the list.
  field(at).fill("payments")
  box.check()
  at.locator('.nk-data-table-acts [data-act="ticked-delete"]').click()
  expect(page.locator("dialog[open]")).to_be_visible()
  press("Escape")
  expect(page.locator("dialog[open]")).to_have_count(0)
  expect(field(at)).to_have_value("payments")
  expect(box).to_be_checked()

def test_what_a_person_typed_or_named_is_text(still_page):
  opened, expect = still_page
  stand, evil = deletes.delete_stand(), "<img src=x onerror=alert(1)>"
  next(each for each in stand.projects if each["metadata"]["name"] == LEDGER)["spec"]["name"] = evil
  page = projects.opened_on(opened, stand, DESK)
  at = listed(page)
  field(at).fill("<img ONERROR")
  expect(at.locator("tbody a")).to_have_text([f"payments / {evil}"])
  expect(at.locator("tbody a mark")).to_have_text(["<img", "onerror"])
  field(at).fill(f"{evil} $& .* (")
  expect(at.locator("tbody tr")).to_have_count(0)
  expect(page.locator("#projects img[src=x]")).to_have_count(0)


def test_the_filter_speaks_portuguese_and_a_column_is_named_by_its_id_in_any_language(still_page):
  opened, expect = still_page
  page = roles.opened_on(opened, roles.roles_stand(), DESK)
  at = page.locator(ROLES)
  every = at.locator("tbody tr").count()
  typed(at, "From", "a")
  page.locator('[data-language="pt-BR"]').first.dispatch_event("click")
  expect(icon(at, "Origem")).to_have_accessible_name("Filtrar por Origem, há um filtro")
  expect(field(at)).to_have_accessible_name("Filtrar papéis, em todas as colunas")
  expect(at.get_by_role("button", name="Limpar o filtro")).to_be_visible()
  field(at).fill("")
  icon(at, "Origem").click()
  expect(field(at)).to_have_value("origem:")
  page.keyboard.type("criado")
  expect(said(at)).to_have_text(f"{len(roles.OWN)} de {every} papéis")


@pytest.mark.parametrize("lang", ["en", "pt-BR"])
def test_the_strip_and_the_foot_of_many_rows_filtered_are_one_line_at_1024_px(still_page, lang):
  opened, expect = still_page
  page = projects.opened_on(opened, table.many(deletes.delete_stand()), NARROW)
  at = listed(page)
  field(at).fill("p-5")
  page.locator(f'[data-language="{lang}"]').first.dispatch_event("click")
  foot = at.locator(".nk-data-table-foot")
  expect(foot.get_by_role("status")).to_have_text({"en": "Showing 1 to 11 of 11 (60 in all)", "pt-BR": "Mostrando 1 a 11 de 11 (60 no total)"}[lang])
  expect(foot).to_have_js_property("offsetHeight", 45)
  expect(at.locator(".nk-data-table-strip")).to_have_js_property("offsetHeight", 48)


# What a finger presses of the list, each with its size and how far right it goes; a name's own width is its text's.
SMALL = """(list) => [...list.querySelectorAll(".nk-find, .nk-find button, .nk-data-table button, .nk-data-table select, .nk-data-table td a, label.nk-data-table-tick, .nk-pane-row")]
  .filter((each) => each.getClientRects().length).map((each) => [each.className || each.dataset.act || each.tagName, each.tagName, each.getBoundingClientRect()])
  .filter(([, tag, at]) => at.height < 44 || (tag !== "A" && at.width < 44) || at.right > innerWidth || at.left < 0).map(([name, , at]) => `${name} ${at.width}x${at.height} to ${at.right}`)"""


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("size", ASKED)
def test_a_finger_has_room_and_nothing_passes_the_edge(still_page, size, scheme):
  opened, expect = still_page
  page = opened(roles.roles_stand(), size, scheme, org.NOW, "#/roles", touch=True)
  page.locator("#roles-split:not([data-loading])").wait_for()
  tabled = size[0] >= 840
  one = field(page.locator("#roles-list"))
  one.fill("from:platform adminis")
  expect(page.locator("#roles-rows [data-kind=role]")).to_have_attribute("data-id", "administrator")
  expect(page.locator("#roles-rows mark").first).to_be_visible()
  page.wait_for_function(f"(list) => ({SMALL})(list).length === 0", arg=page.locator("#roles-list").element_handle(), timeout=5000)
  baseline.assert_no_overflow(page)
  if tabled:
    # With no pointer to bring them, the icons are always there.
    expect(icon(page.locator(ROLES), "Gives")).to_have_css("opacity", "1")
  shot(page, "touch", scheme)
  assert wcag.broken(page, f"table-filter-{size[0]}-{scheme}") == ""
