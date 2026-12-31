"""The box of a column's text filter covers no row (#4808, nds/components/data-table), in the real portal: the header grows to hold it, so the row it
found is whole and one press opens it, also with the header stuck over a list scrolled down; the rows never move while the person types, and ArrowDown
goes to the first name. A box of values, and one drawn over its icon, leave the header as it is. Skips when there is no browser."""
import importlib.machinery
import importlib.util
import pathlib

import pytest

import column_filter

HERE = pathlib.Path(__file__).resolve().parent


def load(name):
  loader = importlib.machinery.SourceFileLoader(name, str(HERE / f"test_{name}.py"))
  module = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
  loader.exec_module(module)
  return module


table, roles = load("projects_table_browser"), load("roles_browser")
projects, deletes = table.projects, table.deletes
still_page = projects.still_page
LEDGER = table.LEDGER
DESK = table.org.DESK
SIZES = [DESK, (1024, 768), (840, 1100)]
icon, box = column_filter.icon, column_filter.box

# The box, the header and the first row's name, once two frames passed: a box finds its place in the one after a draw.
PLACES = """(at) => new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(() => {
  const of = (node) => { const { top, bottom, left, right, height } = node.getBoundingClientRect(); return { top, bottom, left, right, height }; };
  const box = at.getRootNode().querySelector(".nk-data-table-box"), name = at.querySelector("tbody a"), scroll = at.querySelector(".nk-data-table-scroll");
  done({ box: box && of(box), head: of(at.querySelector("thead th")), icon: of(at.querySelector('[data-act="filter"]')), name: name && of(name),
    top: scroll.getBoundingClientRect().top, scrolled: scroll.scrollTop });
})))"""


def places(at):
  return at.evaluate(PLACES)


def meet(one, other):
  return one["left"] < other["right"] and other["left"] < one["right"] and one["top"] < other["bottom"] and other["top"] < one["bottom"]


def pressed(page, locator):
  """The mouse at the middle of what is drawn, whatever is there."""
  at = locator.bounding_box()
  page.mouse.click(at["x"] + at["width"] / 2, at["y"] + at["height"] / 2)


def start(still_page, size, many=False):
  opened, expect = still_page
  stand = deletes.delete_stand()
  page = projects.opened_on(opened, table.many(stand) if many else stand, size)
  at = page.locator(table.TABLE)
  expect(at.locator("tbody a").first).to_be_visible()
  return page, expect, at, stand


def scrolled(at, by=300):
  at.locator(".nk-data-table-scroll").evaluate("(node, by) => { node.scrollTop = by; }", by)


@pytest.mark.parametrize("size", SIZES)
def test_the_row_found_is_whole_under_the_box_and_one_press_opens_it(still_page, size):
  page, expect, at, stand = start(still_page, size)
  closed = places(at)
  pressed(page, icon(at, "Name"))
  before = places(at)
  # The header holds the box: the rows went down once, and the icon stayed.
  assert before["head"]["bottom"] >= before["box"]["bottom"], before
  assert before["icon"] == closed["icon"]
  page.keyboard.type("ledger")
  projects.rows_are(expect, page, [LEDGER])
  now = places(at)
  assert not meet(now["box"], now["name"]), now
  assert now["name"]["top"] == before["name"]["top"]
  assert now["head"] == before["head"]
  pressed(page, table.link(page, LEDGER))
  table.at(page, expect, stand, f"#/projects/projects/{LEDGER}")
  page.go_back()
  projects.rows_are(expect, page, [LEDGER])
  assert places(at)["head"]["height"] == closed["head"]["height"]


@pytest.mark.parametrize("size", SIZES)
def test_the_row_found_from_a_list_scrolled_down_is_whole_too(still_page, size):
  page, expect, at, stand = start(still_page, size, many=True)
  # Down by less than a page of 25 rows, whatever is left of it under a tall window.
  scrolled(at, 80)
  down = places(at)
  assert down["scrolled"] > 0 and down["head"]["top"] == down["top"], down
  pressed(page, icon(at, "Name"))
  stuck = places(at)
  assert stuck["head"]["top"] == down["head"]["top"] and stuck["head"]["bottom"] >= stuck["box"]["bottom"], stuck
  # Several left first, enough to scroll: they are read from the first one.
  page.keyboard.type("p-")
  expect(at.locator(".nk-data-table-foot [role=status]")).to_contain_text("1 to 25 of 60")
  many = places(at)
  assert many["scrolled"] == 0 and not meet(many["box"], many["name"]), many
  page.keyboard.type("57")
  expect(at.locator("tbody a")).to_have_text(["p-57"])
  now = places(at)
  assert not meet(now["box"], now["name"]), now
  assert now["name"]["top"] == many["name"]["top"]
  pressed(page, at.locator("tbody a"))
  table.at(page, expect, stand, "#/projects/projects/prj-many000057")


@pytest.mark.parametrize("size", SIZES)
def test_arrow_down_goes_to_the_first_name_found_and_enter_opens_it(still_page, size):
  page, expect, at, stand = start(still_page, size)
  head = places(at)["head"]
  pressed(page, icon(at, "Name"))
  page.keyboard.type("ledger")
  projects.rows_are(expect, page, [LEDGER])
  page.keyboard.press("ArrowDown")
  expect(box(at)).to_have_count(0)
  expect(table.link(page, LEDGER)).to_be_focused()
  assert places(at)["head"] == head
  page.keyboard.press("Enter")
  table.at(page, expect, stand, f"#/projects/projects/{LEDGER}")


def test_arrow_down_brings_the_first_name_out_from_under_the_header(still_page):
  page, expect, at, _stand = start(still_page, DESK, many=True)
  scrolled(at)
  pressed(page, icon(at, "Name"))
  page.keyboard.press("ArrowDown")
  expect(at.locator("tbody a").first).to_be_focused()
  now = places(at)
  assert now["name"]["top"] >= now["head"]["bottom"], now


def test_arrow_down_with_no_row_found_keeps_the_focus_in_the_field(still_page):
  page, expect, at, _stand = start(still_page, DESK)
  pressed(page, icon(at, "Name"))
  page.keyboard.type("nothing like it")
  expect(at.locator("tbody tr")).to_have_count(0)
  page.keyboard.press("ArrowDown")
  expect(box(at).get_by_role("textbox")).to_be_focused()


def test_arrow_down_with_shift_selects_the_text_and_leaves_the_box_open(still_page):
  page, expect, at, _stand = start(still_page, DESK)
  pressed(page, icon(at, "Name"))
  page.keyboard.type("ledger")
  projects.rows_are(expect, page, [LEDGER])
  page.keyboard.press("Home")
  page.keyboard.press("Shift+ArrowDown")
  expect(box(at)).to_have_count(1)
  field = box(at).get_by_role("textbox")
  expect(field).to_be_focused()
  expect(field).to_have_js_property("selectionStart", 0)
  expect(field).to_have_js_property("selectionEnd", 6)


@pytest.mark.parametrize("size", SIZES)
def test_a_box_of_values_leaves_the_header_as_it_is(still_page, size):
  opened, _expect = still_page
  page = roles.opened_on(opened, roles.roles_stand(), size)
  at = page.locator("#roles-rows .nk-data-table")
  before = places(at)
  pressed(page, icon(at, "From"))
  now = places(at)
  assert now["box"] and (now["head"]["height"], now["name"]["top"]) == (before["head"]["height"], before["name"]["top"])
  # From one box to the other: the room comes and goes with the text's.
  pressed(page, icon(at, "Name"))
  assert places(at)["head"]["height"] > before["head"]["height"]
  pressed(page, icon(at, "From"))
  assert places(at)["head"]["height"] == before["head"]["height"]


def test_a_resize_keeps_the_room_of_an_open_box(still_page):
  page, _expect, at, _stand = start(still_page, DESK)
  pressed(page, icon(at, "Name"))
  page.keyboard.type("p")
  before = places(at)
  page.set_viewport_size({"width": 1024, "height": 768})
  now = places(at)
  assert now["head"]["bottom"] >= now["box"]["bottom"] and now["head"]["height"] == before["head"]["height"], now


@pytest.mark.parametrize("lang", ["en", "pt-BR"])
def test_the_foot_of_many_rows_filtered_is_one_line_at_1024_px(still_page, lang):
  page, expect, at, _stand = start(still_page, (1024, 768), many=True)
  column_filter.typed(at, "Name", "p-5")
  page.locator(f'[data-language="{lang}"]').first.dispatch_event("click")
  foot = at.locator(".nk-data-table-foot")
  expect(foot.get_by_role("status")).to_have_text({"en": "Showing 1 to 11 of 11 (60 in all)", "pt-BR": "Mostrando 1 a 11 de 11 (60 no total)"}[lang])
  expect(foot).to_have_js_property("offsetHeight", 45)


def test_a_box_over_its_icon_takes_no_room(still_page):
  """A window too short for the box under the header, with more room over it."""
  page, _expect, at, _stand = start(still_page, DESK)
  page.set_viewport_size({"width": 1024, "height": round(places(at)["icon"]["bottom"]) + 110})
  short = places(at)
  pressed(page, icon(at, "Name"))
  now = places(at)
  assert now["box"]["bottom"] <= now["icon"]["top"], now
  assert now["head"] == short["head"]


def test_a_window_just_tall_enough_for_the_box_and_a_row_keeps_the_room_with_no_match(still_page):
  """The sentence of no match is taller than a row: typing never takes the header's room, nor gives it back."""
  page, expect, at, _stand = start(still_page, (1024, 768), many=True)
  # The list's own height, 230 px: the header with the box takes some 149, a row 41 and the sentence more than 100.
  tall = at.locator(".nk-data-table-scroll").evaluate("(node) => node.clientHeight")
  page.set_viewport_size({"width": 1024, "height": 768 - tall + 230})
  pressed(page, icon(at, "Name"))
  before = places(at)
  assert before["head"]["bottom"] >= before["box"]["bottom"], before
  page.keyboard.type("zz")
  expect(at.locator("tbody tr")).to_have_count(0)
  assert places(at)["head"] == before["head"]
  page.keyboard.press("Backspace")
  page.keyboard.press("Backspace")
  expect(at.locator("tbody tr")).to_have_count(25)
  now = places(at)
  assert (now["head"], now["name"]["top"]) == (before["head"], before["name"]["top"])


def test_a_window_with_no_room_for_the_box_and_a_row_keeps_its_rows(still_page):
  """The header never takes the whole list: the box is over the rows, which still scroll."""
  page, _expect, at, _stand = start(still_page, DESK)
  page.set_viewport_size({"width": 1024, "height": 360})
  before = places(at)
  pressed(page, icon(at, "Name"))
  now = places(at)
  assert now["box"]["top"] > now["icon"]["bottom"], now
  assert now["head"] == before["head"], now
