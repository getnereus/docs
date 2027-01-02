"""Two small widgets of the Home share a row on a phone (#4987, home.css) in a real Chromium: which ones pair, by what is seen and never
by what is arranged, and that nothing of a card is cut in half a phone.
"""
import copy
import importlib.machinery
import importlib.util
import pathlib

import pytest

HERE = pathlib.Path(__file__).resolve().parent
loader = importlib.machinery.SourceFileLoader("portal_home_widgets", str(HERE / "test_portal_home_widgets_browser.py"))
widgets = importlib.util.module_from_spec(importlib.util.spec_from_loader("portal_home_widgets", loader))
loader.exec_module(widgets)
cards, home, navigation = widgets.cards, widgets.home, widgets.navigation
portal_page = home.portal_page
PHONES = {"360x680": (360, 680), "390x844": (390, 844)}
WEEK, TODAY, STATES, ROOMS = ("usage/week", "S"), ("usage/today", "S"), ("environment/states", "S"), ("rooms/here", "S")
NOTICES = ("notifications/notices", "M")
PLACES = [*({"place": f"screen/{route}", "name": name} for route, name in (("usage/usage", "Usage"), ("rooms/rooms", "Rooms"), ("environments", "Environments"), ("status", "Status"))), {"place": "project/prj-shop", "name": "shop"}]
# The owner's own arrangement: Notices, with nothing to say, stands between Attention and the two small ones.
THEIRS = [
  widgets.group("Your board", "whole", ("portal/attention", "L"), NOTICES, WEEK, TODAY), widgets.group("", "whole", ("portal/shortcuts", "L")),
  widgets.group("Needs you", "whole", ("authorization/approvals", "M"), ("authorization/requests", "M"), ("core/not-ready", "M"), ("audit/recent", "M")),
]


@pytest.fixture(autouse=True)
def windows(monkeypatch):
  for name, size in PHONES.items():
    monkeypatch.setitem(home.SIZES, name, size)


def rows_of(page, at=0):
  """The cards of a group by the row they stand on, each with its name, its left, its width and its height."""
  found = page.locator(".home-group").nth(at).locator(".home-cards > *").evaluate_all("""(all) => all.map((card) => {
    const box = card.getBoundingClientRect(), name = card.querySelector('.nk-card-name');
    return { name: name ? name.textContent : 'Attention', top: Math.round(box.top), left: box.left, right: box.right, width: box.width, height: box.height };
  })""")
  rows = {}
  for card in found:
    rows.setdefault(card["top"], []).append(card)
  return [rows[top] for top in sorted(rows)]


def names(page, at=0):
  return [[card["name"] for card in row] for row in rows_of(page, at)]


def shares_well(page, at=0):
  """Every row fills its group to one right edge, its cards of one width and one height."""
  box = page.locator(".home-group").nth(at).locator(".home-cards").bounding_box()
  for row in rows_of(page, at):
    assert abs(row[0]["left"] - box["x"]) <= 1 and abs(row[-1]["right"] - box["x"] - box["width"]) <= 1, row
    for key in ("width", "height"):
      assert max(card[key] for card in row) - min(card[key] for card in row) <= 1, row
  home.fits(page)


# What a card cuts or lets out: a text wider than its box, or a piece past the inside of its card. What holds the card's toggle is wider by
# design: the kit's touch area passes its text by 8 px on each side (.nk-card-toggle). The toggle itself is measured as any other.
SPILLS = """(card) => { const edge = card.getBoundingClientRect(); return [...card.querySelectorAll('*')].filter((each) => {
  if (each.closest('svg') || !each.getClientRects().length) return false;
  const box = each.getBoundingClientRect();
  return box.right > edge.right - 8 || box.left < edge.left || box.bottom > edge.bottom + 1 || !each.querySelector('.nk-card-toggle') && each.scrollWidth > each.clientWidth + 1 && getComputedStyle(each).display !== 'inline';
}).map((each) => `${each.className}: ${each.textContent}`); }"""


def cuts_nothing(card):
  try:
    # By its id: a read may draw the card again.
    card.page.wait_for_function(f"(id) => {{ const card = document.getElementById(id); return Boolean(card) && ({SPILLS})(card).length === 0; }}", arg=card.get_attribute("id"), timeout=3000)
  except Exception:  # Playwright's TimeoutError: say what is wrong, read once more.
    pytest.fail(f"cut, or out of its card: {card.evaluate(SPILLS)}")


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("size", PHONES)
def test_the_two_small_ones_share_a_row_and_one_with_nothing_to_say_counts_for_none(portal_page, size, scheme):
  opened, expect = portal_page
  page = cards.opened_cards(opened, widgets.state(), size, places=PLACES, kept={widgets.KEY: {"groups": THEIRS}}, scheme=scheme)
  expect(widgets.chip(page, "usage/today")).to_have_text("Within limit")
  expect(page.locator("#home-notices")).to_have_count(0)
  home.still(page)
  assert names(page) == [["Attention"], ["Week", "Today"]]
  shares_well(page)
  for name in ("usage/week", "usage/today"):
    cuts_nothing(widgets.card(page, name))
    toggle = widgets.card(page, name).locator('[data-act="fold"]').bounding_box()
    assert toggle["width"] >= 44 and toggle["height"] >= 44, toggle
  navigation.shot(page, f"side-by-side-{size}-{scheme}")


@pytest.mark.parametrize("size", PHONES)
@pytest.mark.parametrize("placed, rows", [
  ((WEEK, TODAY, STATES), [["Week", "Today"], ["Environments"]]),
  ((WEEK, TODAY, STATES, ROOMS), [["Week", "Today"], ["Environments", "Rooms"]]),
  ((WEEK, ("usage/today", "M"), STATES), [["Week"], ["Today"], ["Environments"]]),
  (((WEEK[0], "M"), TODAY, STATES), [["Week"], ["Today", "Environments"]]),
  ((("portal/attention", "S"), WEEK, TODAY), [["Attention"], ["Week", "Today"]]),
  # Hidden, with nothing to say: between the two, and before them.
  ((WEEK, NOTICES, TODAY), [["Week", "Today"]]),
  ((WEEK, NOTICES, ("usage/today", "M")), [["Week"], ["Today"]]),
])
def test_which_cards_share_a_row(portal_page, size, placed, rows):
  page = widgets.board(portal_page[0], [widgets.group("", "whole", *placed)], size=size)
  widgets.chip(page, "usage/today").wait_for()
  home.still(page)
  assert names(page) == rows
  shares_well(page)


def test_one_of_a_pair_that_goes_leaves_the_row_to_the_other_and_comes_back(portal_page):
  opened, expect = portal_page
  page = widgets.board(opened, [widgets.group("", "whole", WEEK, ROOMS, STATES)], size="360x680", clock=True)
  expect(widgets.card(page, "rooms/here")).to_be_visible()
  assert names(page) == [["Week", "Rooms"], ["Environments"]]
  # A read refused takes the card off: its neighbour pairs with the next one.
  page.stand.api[widgets.ROOMS] = (403, {"error": {"code": "Forbidden", "message": "no"}})
  widgets.round_of(page, expect)
  expect(widgets.card(page, "rooms/here")).to_have_count(0)
  assert names(page) == [["Week", "Environments"]]
  shares_well(page)
  page.stand.api[home.ENVIRONMENTS] = (403, {"error": {"code": "Forbidden", "message": "no"}})
  widgets.round_of(page, expect)
  expect(widgets.card(page, "environment/states")).to_have_count(0)
  assert names(page) == [["Week"]]
  shares_well(page)


def test_folding_one_of_the_two_keeps_the_row(portal_page):
  opened, expect = portal_page
  page = widgets.board(opened, [widgets.group("", "whole", WEEK, TODAY)], size="360x680")
  expect(widgets.chip(page, "usage/week")).to_have_text("Steady")
  home.still(page)
  widgets.card(page, "usage/week").locator('[data-act="fold"]').click()
  expect(widgets.card(page, "usage/week").locator(".nk-card-body")).to_be_hidden()
  assert names(page) == [["Week", "Today"]]
  shares_well(page)
  for name in ("usage/week", "usage/today"):
    cuts_nothing(widgets.card(page, name))
  navigation.shot(page, "side-by-side-folded-360x680-light")


def longest():
  """The Usage widgets' own options, in each language the ones with the most letters."""
  found = {}
  for widget in widgets.declared("usage"):
    for field in widget["fields"]:
      for lang in ("en", "pt-BR") if field.get("options") else ():
        option = max(field["options"], key=lambda each: len(each["label"][lang]))
        found.setdefault(lang, {})[field["path"]] = option["value"]
  return found


@pytest.mark.parametrize("locale, lang", [("en-US", "en"), ("pt-BR", "pt-BR")])
def test_the_longest_words_of_a_state_wrap_in_half_a_phone(portal_page, locale, lang):
  opened, _ = portal_page
  answer = copy.deepcopy(widgets.WEEK_ANSWER)
  for path, value in longest()[lang].items():
    at, key = path.strip(".").split(".")
    answer[at][key] = value
  page = widgets.board(opened, [widgets.group("", "whole", WEEK, TODAY)], widgets.state(weekly=(200, answer)), "360x680", locale=locale)
  widgets.chip(page, "usage/week").wait_for()
  home.still(page)
  assert [len(row) for row in rows_of(page)] == [2]
  shares_well(page)
  for name in ("usage/week", "usage/today"):
    cuts_nothing(widgets.card(page, name))
  navigation.shot(page, f"side-by-side-long-360x680-{lang}")


def test_one_not_read_says_so_whole_in_half_a_phone(portal_page):
  opened, expect = portal_page
  page = widgets.board(opened, [widgets.group("", "whole", WEEK, STATES)], widgets.state(weekly=widgets.DOWN), "360x680")
  retry = widgets.card(page, "usage/week").locator('[data-act="retry"]')
  expect(retry).to_be_visible()
  home.still(page)
  assert [len(row) for row in rows_of(page)] == [2]
  shares_well(page)
  cuts_nothing(widgets.card(page, "usage/week"))
