"""A table inside a card never clips on a phone (#3036): at 390 x 844 its columns scroll sideways inside the card, and the
page itself never scrolls sideways. Checked on the two screens where a table was cut at its right edge: Decks' "Sessions of
this deck" (leagore's decks.js, #2949) and the Environment's Workloads (the portal's app.js, #2945). Skips when there is no
browser."""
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


navigation = load("portal_navigation_browser", HERE / "test_portal_navigation_browser.py")
split = load("presentations_split", HERE / "test_presentations_split_browser.py")
portal_page = navigation.portal_page
screen = split.screen

# Where the table's card, its scroll box and its last header cell lie against the window, and whether the page or the box
# scrolls sideways. Run on the table's card.
MEASURE = """(card) => {
  const rect = (element) => element.getBoundingClientRect();
  const box = card.querySelector('.nk-table-scroll');
  const heads = card.querySelectorAll('.nk-table th');
  const border = getComputedStyle(card);
  return {
    window: innerWidth,
    page: document.documentElement.scrollWidth,
    pad: parseFloat(border.paddingRight),
    cardLeft: Math.round(rect(card).left + parseFloat(border.borderLeftWidth)),
    cardRight: Math.round(rect(card).right - parseFloat(border.borderRightWidth)),
    boxLeft: Math.round(rect(box).left),
    boxRight: Math.round(rect(box).right),
    boxTop: Math.round(rect(box).top),
    boxBottom: Math.round(rect(box).bottom),
    boxScrolls: getComputedStyle(box).overflowX,
    boxWidth: box.scrollWidth,
    boxShows: box.clientWidth,
    lastHead: heads[heads.length - 1].textContent,
    region: [box.tabIndex, box.getAttribute('role'), box.getAttribute('aria-label') || box.getAttribute('aria-labelledby') || ''],
  };
}"""
# Scrolls the card's table box to its end, and says where its last header cell ends then.
TO_THE_END = """(card) => {
  const box = card.querySelector('.nk-table-scroll');
  const heads = card.querySelectorAll('.nk-table th');
  box.scrollLeft = box.scrollWidth;
  return Math.round(heads[heads.length - 1].getBoundingClientRect().right);
}"""


def colour(page, x, top, bottom):
  """The most common colour of the one-pixel column at x between top and bottom, as the screen paints it."""
  import io

  from PIL import Image
  data = page.screenshot(clip={"x": x, "y": top, "width": 1, "height": bottom - top}, animations="disabled", scale="css")
  counts = Image.open(io.BytesIO(data)).convert("RGB").getcolors(4096)
  return max(counts)[1]


def apart(one, other):
  return max(abs(a - b) for a, b in zip(one, other))


def darker(one, other):
  """How much darker one colour is than the other, summed over its channels: a dark theme's card leaves little room."""
  return sum(other) - sum(one)


def assert_scrolls_within_its_card(page, card, last_head):
  found = card.evaluate(MEASURE)
  assert found["page"] <= found["window"], f"the page scrolls sideways: {found}"
  assert found["cardRight"] <= found["window"], f"the card passes the window's edge: {found}"
  assert found["boxScrolls"] in ("auto", "scroll"), f"the table's box does not scroll: {found}"
  assert found["boxWidth"] > found["boxShows"], f"the table fits at 390 px, so this test proves nothing: {found}"
  # The columns are cut at the card's own edge, never inside its padding, where a cut reads as a clipped table.
  assert (found["boxLeft"], found["boxRight"]) == (found["cardLeft"], found["cardRight"]), f"the table's box stops inside its card's padding: {found}"
  assert found["lastHead"] == last_head
  # A keyboard reaches the hidden columns: the box is a named region in the tab order.
  assert found["region"][0] == 0 and found["region"][1] == "region" and found["region"][2], f"the table's box is no named region a keyboard reaches: {found}"
  # The shade, as painted: the text made transparent, a column of pixels just inside each edge of the box is the card's
  # colour where nothing is hidden and darker where columns are hidden, before and after scrolling to the end.
  card.evaluate("(card) => { card.querySelector('.nk-table').style.color = 'transparent'; }")
  top, bottom = found["boxTop"] + 2, found["boxBottom"] - 2
  plain = colour(page, found["cardLeft"] + 4, top, bottom)
  left, right = found["boxLeft"] + 2, found["boxRight"] - 2
  assert apart(colour(page, left, top, bottom), plain) <= 2, "a shade at the left edge, where nothing is hidden"
  assert darker(colour(page, right, top, bottom), plain) >= 6, "no shade at the right edge, where columns are hidden"
  end = card.evaluate(TO_THE_END)
  page.wait_for_timeout(50)
  assert darker(colour(page, left, top, bottom), plain) >= 6, "no shade at the left edge once the first columns are hidden"
  assert apart(colour(page, right, top, bottom), plain) <= 2, "a shade at the right edge, which is reached"
  # At its end the last column stops one card padding before the card's edge, as the first one starts after it.
  assert abs(found["boxRight"] - end - found["pad"]) <= 1, f"the last column ends {found['boxRight'] - end} px before the card's edge, not {found['pad']}"


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_decks_sessions_of_this_deck_scrolls_within_its_card_on_a_phone(screen, scheme):
  opened, expect = screen
  _, page = opened(1, width=390, height=844, scheme=scheme)
  decks = "nereus-presentations-decks"
  page.locator(f"{decks} [data-role=deck]").filter(has_text="storytelling").click()
  card = page.locator(f"{decks} .nk-card").filter(has=page.locator(".nk-table"))
  expect(card.locator(".nk-table tbody tr")).to_have_count(2)
  split.shot(page, f"decks-sessions-390-{scheme}")
  assert_scrolls_within_its_card(page, card, "State")


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_an_environment_s_workloads_scroll_within_their_card_on_a_phone(portal_page, scheme):
  opened, expect = portal_page
  page = navigation.environments(navigation.home(opened([], width=390, height=844, scheme=scheme, api=navigation.ENVIRONMENTS)))
  page.locator("#env-attention a.nk-pane-row", has_text="shop-dev").click()
  # One line on one pane until a tap (#3586).
  page.locator("#wl-fold").click()
  expect(page.locator("#wl-table tbody tr")).to_have_count(4)
  card = page.locator(".nk-card").filter(has=page.locator("#wl-table"))
  split.shot(page, f"environment-workloads-390-{scheme}")
  assert_scrolls_within_its_card(page, card, page.locator("#wl-table th").last.text_content())
