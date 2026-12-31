"""A message's id in a text of a live room is a link that leads to that message (#4702): "message here" in place of the id, by a touch or by the keyboard, at 390 x 844 and
1440 x 900, in English and pt-BR; the message in sight, marked, and the mark's colour gone by itself; one the page does not hold, one a filter hides, one the room keeps
no longer; the search and Show more over a text with a link; and the message's sheet. Drawn on the scripted stream of test_reef_rooms_live_browser.py. What is an id
is held by controllers/nereus-portal/test_message.mjs. NEREUS_SHOTS=<folder> keeps a picture of the link and of the message it led to. Skips when there is no browser."""
import importlib.machinery
import importlib.util
import os
import pathlib
import re

import pytest

HERE = pathlib.Path(__file__).resolve().parent


def load(name, path):
  loader = importlib.machinery.SourceFileLoader(name, str(path))
  module = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
  loader.exec_module(module)
  return module


searches = load("reef_rooms_search_browser", HERE / "test_reef_rooms_search_browser.py")
live, sheets, lists_page = searches.live, searches.sheets, searches.lists_page
PHONE, DESKTOP = live.PHONE, live.DESKTOP
BOTH = pytest.mark.parametrize("size", [PHONE, DESKTOP])
GONE = {"en": "The room no longer keeps this message.", "pt-BR": "A sala já não guarda esta mensagem."}


def id_of(sequence):
  return f"m-20261226-{sequence:04}"


def m(sequence, sender, text, at="14:20", kind="note", **more):
  return live.m(sequence, at, sender, kind, text, id=id_of(sequence), **more)


NEAR, OLD, LOST = id_of(205), id_of(40), id_of(9999)
LONG = "\n".join([*[f"Line {at} of what I found on the billing queue." for at in range(1, 10)], f"All of it answers {NEAR}."])
BEFORE = [m(at, "bruno/thoe", f"Message {at}.", "13:10") for at in range(1, 201)]
KEPT = [
  *[m(at, "bruno/thoe" if at == 205 else "carla/ione", f"Message {at}.") for at in range(201, 257)],
  m(257, "carla/ione", LONG, "14:21"),
  m(258, "ana/doto", f"This is what {OLD} asked for.", "14:22"),
  m(259, "ana/doto", f"I read {LOST}, too.", "14:23"),
  m(260, "ana/doto", f"in place of my wait to {NEAR}. I take the registry.", "14:24"),
]
# The message is in sight, whole, wears the colour, and nothing else does.
FOUND = """([id, motion]) => { const box = document.querySelector('.nk-room-stream').getBoundingClientRect();
  const rows = [...document.querySelectorAll('.nk-room-stream .nk-message[data-found]')];
  const now = rows[0] && rows[0].getBoundingClientRect();
  const plays = rows[0] && rows[0].getAnimations().map((each) => each.animationName).filter((name) => name && name.startsWith('nk-message')).sort().join();
  return rows.length === 1 && rows[0].dataset.id === id && now.top >= box.top - 1 && now.bottom <= box.bottom + 1 && (plays === motion || plays === 'nk-message-found'); }"""
# The colour left by itself: no animation, and the message's own surface.
FADED = """(id) => { const row = document.querySelector(`.nk-room-stream .nk-message[data-id="${id}"]`);
  return !document.querySelector('.nk-message[data-found]') && getComputedStyle(row).boxShadow === 'none' && getComputedStyle(row).animationName === 'none'; }"""


class Linked:
  """A live room whose last messages name others by their id."""

  def __init__(self, lists_page, size=PHONE, lang="en", kept=KEPT, scheme="light"):
    self.search = searches.Search(lists_page, kept, before=BEFORE, size=size, lang=lang, scheme=scheme, stops=0)
    self.room, self.page, self.expect, self.size = self.search.room, self.search.page, self.search.expect, size
    self.snack = self.page.locator(".nk-snack")

  def row(self, id):
    return self.room.stream.locator(f'.nk-message[data-id="{id}"]')

  def text(self, sequence):
    return self.row(id_of(sequence)).locator("> .nk-message-text")

  def link(self, sequence):
    return self.text(sequence).locator("a")

  def found(self, id, motion="nk-message-found,nk-message-nudge"):
    self.page.wait_for_function(FOUND, arg=[id, motion], timeout=8000)
    self.expect(self.row(id)).to_be_focused()
    self.expect(self.page.locator("dialog.nk-room-sheet")).to_have_count(0)

  def shot(self, name):
    if os.environ.get("NEREUS_SHOTS"):
      self.page.screenshot(path=str(pathlib.Path(os.environ["NEREUS_SHOTS"]) / f"room-link-{name}-{self.size[0]}.png"))


@BOTH
@pytest.mark.parametrize("lang, said, name", [("en", "message here", "here, the message of thoe, "), ("pt-BR", "mensagem aqui", "aqui, a mensagem de thoe, ")])
def test_an_id_is_a_link_that_leads_to_its_message_whose_colour_then_fades(lists_page, size, lang, said, name):
  linked = Linked(lists_page, size, lang)
  linked.expect(linked.text(260)).to_have_text(f"in place of my wait to {said}. I take the registry.")
  linked.expect(linked.link(260)).to_have_text(said.split()[1])
  linked.expect(linked.link(260)).to_have_accessible_name(re.compile(f"^{name}"))
  linked.expect(linked.room.stream).not_to_contain_text(NEAR)
  linked.expect(linked.row(NEAR)).not_to_be_in_viewport()
  # The link's own room under the line makes no short text look cut.
  linked.expect(linked.row(id_of(260)).locator(".nk-message-more")).to_be_hidden()
  linked.shot(f"text-{lang}")
  linked.link(260).click()
  linked.found(NEAR)
  linked.shot(f"found-{lang}")
  linked.page.wait_for_function(FADED, arg=NEAR, timeout=5000)
  linked.expect(linked.row(NEAR)).to_be_in_viewport()


@BOTH
def test_it_leads_to_a_message_older_than_the_page_s_first(lists_page, size):
  linked = Linked(lists_page, size)
  linked.expect(linked.link(258)).to_have_accessible_name("here, another message")
  linked.expect(linked.row(OLD)).to_have_count(0)
  linked.link(258).click()
  linked.found(OLD)
  assert linked.search.facts.asked.count(f"messages/{OLD}") == 1
  linked.page.wait_for_function(FADED, arg=OLD, timeout=5000)


@BOTH
def test_it_leads_to_a_message_a_filter_hides_and_the_filter_leaves(lists_page, size):
  linked = Linked(lists_page, size)
  sheets.choose(searches.Choosing(linked.search), size, "ana/doto")
  linked.expect(linked.row(NEAR)).to_have_count(0)
  linked.link(260).click()
  linked.found(NEAR)
  linked.expect(linked.room.screen.locator(".nk-stream-filter")).to_be_hidden()


@BOTH
@pytest.mark.parametrize("lang", ["en", "pt-BR"])
def test_a_message_that_is_gone_is_said_so_and_the_reader_and_the_filter_stay(lists_page, size, lang):
  linked = Linked(lists_page, size, lang)
  if lang == "en":
    sheets.choose(searches.Choosing(linked.search), size, "ana/doto")
  linked.room.still()
  place = linked.room.place()
  linked.link(259).click()
  linked.expect(linked.snack).to_contain_text(GONE[lang])
  linked.shot(f"gone-{lang}")
  linked.room.still()
  assert linked.room.place() == place
  linked.expect(linked.link(259)).to_have_count(1)
  linked.expect(linked.page.locator(".nk-message[data-found]")).to_have_count(0)
  linked.expect(linked.room.screen.locator(".nk-stream-filter")).to_be_visible(visible=lang == "en")


def test_one_that_was_not_read_says_why_and_is_tried_again(lists_page):
  linked = Linked(lists_page)
  linked.search.facts.fails["messages"] = 503
  linked.link(258).click()
  linked.expect(linked.search.trouble).to_be_visible()
  linked.search.facts.fails.clear()
  linked.search.trouble.get_by_role("button", name="Try again").click()
  linked.found(OLD)
  linked.expect(linked.search.trouble).to_be_hidden()


def test_the_keyboard_reaches_the_link_and_the_focus_goes_to_the_message(lists_page):
  linked = Linked(lists_page, DESKTOP)
  linked.link(260).focus()
  linked.page.keyboard.press("Enter")
  linked.found(NEAR)


def test_with_reduced_motion_the_message_changes_colour_and_nothing_moves(lists_page):
  linked = Linked(lists_page)
  linked.page.emulate_media(reduced_motion="reduce")
  linked.link(260).click()
  linked.found(NEAR, "nk-message-found")
  linked.page.wait_for_function(FADED, arg=NEAR, timeout=5000)


def test_messages_that_come_on_the_way_do_not_stop_it(lists_page):
  linked = Linked(lists_page)
  linked.link(260).click()
  for at in range(3):
    linked.search.say(m(270 + at, "carla/ione", f"Message {270 + at}.", "14:34"))
  linked.found(NEAR)


def test_the_last_touch_wins_over_one_still_on_its_way(lists_page):
  linked = Linked(lists_page)
  kept = linked.search.kept
  kept.holds = True
  linked.link(258).click()
  # The message is found, and the ones around it are being read.
  linked.expect(linked.room.screen.locator(".nk-room-earlier")).to_have_attribute("aria-busy", "true")
  linked.room.still()
  place = linked.room.place()
  linked.link(259).click()
  linked.expect(linked.snack).to_contain_text(GONE["en"])
  linked.expect(linked.room.screen.locator(".nk-room-earlier")).to_have_attribute("aria-busy", "false")
  kept.holds = False
  with linked.page.expect_response(re.compile(r"/ops/messages\?")):
    kept.let()
  linked.room.still()
  linked.expect(linked.row(OLD)).to_have_count(0)
  assert linked.room.place() == place
  # And it still leads there when it is touched again.
  linked.link(258).click()
  linked.found(OLD)


def test_a_touch_on_a_link_of_the_last_line_in_sight_of_a_cut_text_leads_and_opens_nothing(lists_page):
  text = "\n".join([*[f"Line {at}." for at in range(1, 7)], f"It answers {NEAR}.", "Line 8.", "Line 9."])
  linked = Linked(lists_page, kept=[*KEPT, m(261, "ana/doto", text, "14:25")])
  linked.expect(linked.text(261)).to_have_attribute("data-cut", "")
  linked.link(261).click()
  linked.found(NEAR)
  linked.expect(linked.text(261)).to_have_attribute("data-cut", "")


def test_show_more_and_the_keyboard_open_a_text_whose_link_is_in_the_lines_it_hides(lists_page):
  linked = Linked(lists_page)
  text = linked.text(257)
  linked.expect(text).to_have_attribute("data-cut", "")
  more = linked.row(id_of(257)).locator(".nk-message-more")
  more.click()
  linked.expect(text).not_to_have_attribute("data-cut", "")
  linked.expect(text).to_contain_text("All of it answers message here.")
  more.click()
  linked.expect(text).to_have_attribute("data-cut", "")
  linked.link(257).focus()
  linked.expect(text).not_to_have_attribute("data-cut", "")
  linked.expect(linked.link(257)).to_be_in_viewport()
  linked.link(257).click()
  linked.found(NEAR)


def test_the_search_marks_the_words_around_a_link_and_the_link_of_an_id_and_the_link_still_leads(lists_page):
  linked = Linked(lists_page)
  hits = linked.text(260).locator("mark")
  linked.search.find("registry")
  linked.search.says("1 of 1")
  linked.expect(hits).to_have_text(["registry"])
  linked.expect(linked.link(260)).to_have_count(1)
  # The search is of what was sent: an id is found by its link, and the words written in its place are nobody's.
  linked.search.find(NEAR)
  linked.search.says("2 of 2")
  linked.expect(hits).to_have_text(["message here"])
  # A result in the lines a text hides opens it.
  linked.expect(linked.text(257)).not_to_have_attribute("data-cut", "")
  linked.search.find("here")
  linked.search.says("No result")
  linked.expect(hits).to_have_count(0)
  linked.link(260).click()
  linked.found(NEAR)


def test_in_the_sheet_of_a_message_the_link_opens_the_other_and_back_comes_to_it(lists_page):
  linked = Linked(lists_page)
  box = linked.page.locator("dialog.nk-room-sheet")
  linked.row(id_of(259)).locator("> .nk-message-head").click()
  link = box.locator(".nk-room-whole a")
  linked.expect(box.locator(".nk-room-whole")).to_have_text("I read message here, too.")
  link.click()
  linked.expect(box.locator(".nk-window-body .nk-window-said")).to_have_text(GONE["en"])
  box.locator('[data-key="back"]').click()
  linked.expect(link).to_be_focused()
  linked.page.keyboard.press("Escape")
  linked.row(id_of(258)).locator("> .nk-message-head").click()
  link.click()
  linked.expect(box.locator(".nk-room-whole")).to_have_text("Message 40.")
