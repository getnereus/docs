"""The three cards of a room's message in its window (#4781; the mockup docs/specs/portal-pattern/message-cards.html), on the scripted room of
test_reef_rooms_message_browser.py: they fold on a phone and in a narrow window, by the mouse and by the keys, and stay as the person left them; a long text is
cut there and shown whole by its button; from 900 px they stand whole in two aligned columns; one left edge for all that they say; and nothing leaves them,
whatever a message holds. NEREUS_SHOTS=<folder> keeps the pictures. Skips when there is no browser."""
import functools
import importlib.machinery
import importlib.util
import os
import pathlib
import re

import pytest

HERE = pathlib.Path(__file__).resolve().parent
loader = importlib.machinery.SourceFileLoader("reef_rooms_message_browser", str(HERE / "test_reef_rooms_message_browser.py"))
messages = importlib.util.module_from_spec(importlib.util.spec_from_loader("reef_rooms_message_browser", loader))
loader.exec_module(messages)
lists_page, m, at, agent, fact, sheets = messages.lists_page, messages.m, messages.at, messages.agent, messages.fact, messages.sheets

PHONE, FIRST, NARROW, WIDE = (390, 844), (372, 640), (820, 900), (1440, 900)
SHORT = "The export is mine until lunch."
LONG = "\n\n".join(["#214 (Invoices export as CSV): the command, the service and its docs, in this order.",
  "First the command, then the service. The table gets a new column, so a file made before keeps what it says today, and nobody has to change anything on the day of the update.",
  "I need the cluster for about 40 minutes at the end, for the live proof. If you hold it then, answer with a wait that says until when, and I go on with the docs meanwhile.",
  "What I leave out: the screen of the new column. It is an issue of its own, after this one."])
HELD = ["src/commands/export.py", "src/invoices_service.py", "crds/invoice.yaml", "docs/guides/invoices.md"]
# The two messages of each kind, the short one first. A claim that a release gave back would say so: they are of two agents.
KEPT = [
  m(101, "14:20", "ana/doto", "claim", SHORT, resources=HELD, issue="214", minutes=60, via="mcp"),
  m(102, "14:20", "bruno/thoe", "claim", LONG, resources=HELD, issue="214", minutes=60, via="mcp"),
  m(103, "14:21", "carla/ione", "release", SHORT, resources=["registry", "k3d-ops"], issue="207", via="cli"),
  m(104, "14:21", "carla/ione", "release", LONG, resources=["registry", "k3d-ops"], issue="207", via="cli"),
  m(105, "14:22", "carla/ione", "ask", SHORT, to="ana/doto", via="mcp"),
  m(106, "14:22", "carla/ione", "ask", LONG, to="ana/doto", via="mcp"),
  m(107, "14:23", "bruno/thoe", "note", SHORT, via="mcp"),
  m(108, "14:23", "bruno/thoe", "note", LONG, via="mcp"),
]
# One that another names by its id, as Triton writes them.
LED = m(91, "14:20", "carla/ione", "note", SHORT, id="m-20261226-0131")
ASKS = [fact(KEPT[4], "open"), fact(KEPT[5], "open")]
KINDS = {"claim": ("m-0101", "m-0102"), "release": ("m-0103", "m-0104"), "ask": ("m-0105", "m-0106"), "note": ("m-0107", "m-0108")}


class Cards(messages.Window):
  """The window of a message, read card by card."""

  def __init__(self, lists_page, opens, size=PHONE, scheme="light", lang="en", kept=KEPT, asks=ASKS, agents=messages.AGENTS):
    super().__init__(lists_page, opens, size, scheme, lang, agents, kept, asks)

  def card(self, name):
    return self.box.locator(f'.nk-window-card[data-card="{name}"]')

  def folds(self, name):
    return self.key(f"fold {name}")

  def is_open(self, name, on=True):
    self.expect(self.folds(name)).to_have_attribute("aria-expanded", "true" if on else "false")
    self.expect(self.card(name).locator(".nk-card-body")).to_be_visible(visible=on)
    self.expect(self.card(name).locator(".nk-card-summary")).to_be_visible(visible=not on)

  def lines(self):
    """How many lines of the text are in sight."""
    return self.page.evaluate("() => { const said = document.querySelector('.nk-window-said'); return Math.round(said.clientHeight / parseFloat(getComputedStyle(said.firstElementChild).lineHeight)); }")

  def is_cut(self, words="Show more"):
    self.expect(self.key("more")).to_be_visible()
    self.expect(self.key("more")).to_have_text(words)
    self.room.still()
    assert (self.lines() == 7) == (words == "Show more"), self.lines()


# From each card's own edge: where everything it says begins, the second column of the fields, where the last glyph of its header ends; and the card's top and bottom.
EDGES = """() => [...document.querySelectorAll('.nk-window-card')].filter((card) => card.offsetParent).map((card) => {
  const box = card.getBoundingClientRect(), seen = (at) => [...card.querySelectorAll(at)].filter((each) => each.getClientRects().length && !each.closest('.nk-message-answers')).map((each) => each.getBoundingClientRect());
  const from = (at) => [...new Set(seen(at).map((each) => Math.round(each.left - box.left - 1)))];
  const glyphs = [...card.querySelectorAll('.nk-card-head svg')].filter((each) => each.getClientRects().length).map((each) => Math.round(box.right - 1 - each.getBoundingClientRect().right));
  return { name: card.dataset.card, left: from('.nk-card-name, .nk-window-card-name, .nk-card-summary, .nk-window-said > *, .nk-window-more, .nk-field:nth-child(1) > :not(.nk-said), .nk-field[data-whole] > :not(.nk-said), .nk-room-answers-title'),
    second: from('.nk-field:nth-child(2):not([data-whole]) > :not(.nk-said)'), end: glyphs.length ? Math.min(...glyphs) : null, top: Math.round(box.top), bottom: Math.round(box.bottom) };
})"""


def is_aligned(window, columns):
  window.room.still()
  edges = window.page.evaluate(EDGES)
  assert {left for each in edges for left in each["left"]} == {16}, edges
  assert {each["end"] for each in edges} <= {16, None}, edges
  assert len({each["second"][0] for each in edges if each["second"] and (columns == 1 or each["name"] != "message")}) <= 1, edges
  if columns == 2:
    text, *side = edges
    assert text["top"] == side[0]["top"], edges
    assert text["bottom"] == side[-1]["bottom"], edges
  else:
    assert all(one["bottom"] < other["top"] for one, other in zip(edges, edges[1:])), edges


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("size", [PHONE, NARROW, WIDE])
@pytest.mark.parametrize("kind", KINDS)
def test_each_kind_short_and_long_folds_on_a_phone_and_stands_in_two_columns_on_a_desktop(lists_page, kind, size, scheme):
  window = Cards(lists_page, KINDS[kind][0], size, scheme)
  own = [] if kind == "note" else ["kind"]
  for long in (False, True):
    if long:
      window.keys("ArrowRight")
      window.expect(window.text).to_have_text(LONG)
    window.expect(window.card("kind")).to_have_count(1)
    window.expect(window.card("kind")).to_be_visible(visible=bool(own))
    if size == WIDE:
      window.expect(window.box.locator(".nk-card-toggle:visible, .nk-window-more:visible, .nk-card-summary:visible")).to_have_count(0)
      window.expect(window.box.locator(".nk-window-card > .nk-card-body:visible")).to_have_count(2 + len(own))
      is_aligned(window, 2)
    else:
      window.is_open("message")
      window.expect(window.key("more")).to_be_visible(visible=long)
      for name in (*own, "delivery"):
        window.is_open(name, False)
      is_aligned(window, 1)
      for name in (*own, "delivery"):
        window.click(f"fold {name}")
        window.is_open(name)
      is_aligned(window, 1)
      for name in (*own, "delivery"):
        window.click(f"fold {name}")
    window.comes(messages.WHOLE, [])


def test_what_each_card_says_folded_and_open(lists_page):
  window = Cards(lists_page, "m-0101")
  under = lambda name: window.card(name).locator(".nk-card-summary")
  window.expect(under("kind")).to_have_text(re.compile(r"^Holds 4 until 0?3:20.PM$"))
  window.expect(under("delivery")).to_have_text("Read by all agents, everyone sees it")
  window.click("fold message")
  window.expect(under("message")).to_have_text(SHORT)
  # Copy stays on the folded card, and the size of a text that is not seen leaves.
  window.expect(window.key("copy")).to_be_visible()
  window.expect(window.key("text 1")).to_be_hidden()
  is_aligned(window, 1)
  window.click("fold message")
  window.expect(window.key("text 1")).to_be_visible()
  window.click("fold kind")
  # Holds is said once, over one line for each.
  window.expect(window.card("kind").locator("dt")).to_have_text(["Issue", "Until", "Holds 4", "State", "Lasts"])
  window.expect(window.value("Holds 4")).to_have_text(HELD)
  window.keys("ArrowRight", "ArrowRight")
  window.expect(window.card("kind").locator(".nk-card-name")).to_have_text("Release")
  window.expect(under("kind")).to_have_text("Gives back 2")
  window.expect(window.value("Gives back 2")).to_have_text(["registry", "k3d-ops"])
  window.keys("ArrowRight", "ArrowRight")
  window.expect(window.card("kind").locator(".nk-card-name")).to_have_text("Ask")
  window.expect(under("kind")).to_have_text("Waits for an answer")
  window.expect(window.value("Who sees it")).to_have_text("Only both sides")


@pytest.mark.parametrize("lang, says, back", [("en", "Waits for 2", "Given back"), ("pt-BR", "Espera por 2", "Devolvido")])
def test_a_claim_that_waits_its_turn_is_not_said_to_hold(lists_page, lang, says, back):
  waiting = [m(101, "14:20", "ana/doto", "claim", SHORT, resources=["registry", "k3d-ops"], issue="207", minutes=60, waits=60)]
  window = Cards(lists_page, "m-0101", lang=lang, kept=waiting)
  under = window.card("kind").locator(".nk-card-summary")
  window.expect(under).to_have_text(says)
  window.click("fold kind")
  window.expect(window.card("kind").locator("dt")).to_have_text(["Issue", says])
  window.expect(window.value(says)).to_have_text(["registry", "k3d-ops"])
  # Withdrawn before its turn came.
  window = Cards(lists_page, "m-0101", lang=lang, kept=[*waiting, m(102, "14:30", "ana/doto", "release", SHORT, resources=["registry", "k3d-ops"], issue="207")])
  window.expect(window.card("kind").locator(".nk-card-summary")).to_contain_text(back)


def test_the_words_are_in_portuguese(lists_page):
  window = Cards(lists_page, "m-0102", lang="pt-BR")
  window.expect(window.box.locator(".nk-card-name:visible")).to_have_text(["Mensagem", "Claim", "Entrega"])
  window.expect(window.box.locator(".nk-card-summary:visible")).to_have_text([re.compile(r"^Segura 4 até 15:20$"), "Lida por todos os agentes, todos veem"])
  window.expect(window.key("more")).to_have_text("Mostrar mais")
  window.click("more")
  window.expect(window.key("more")).to_have_text("Mostrar menos")


def test_a_card_folds_by_the_keys_and_the_focus_stays_on_it(lists_page):
  window = Cards(lists_page, "m-0101")
  for name in ("message", "kind", "delivery"):
    for _ in range(20):
      if window.focused() == f"fold {name}":
        break
      window.keys("Tab")
    assert window.focused() == f"fold {name}"
    was = name == "message"
    window.keys("Enter")
    window.is_open(name, not was)
    window.keys("Space")
    window.is_open(name, was)
    assert window.focused() == f"fold {name}"
  # The steps keep the focus on a card that the next message has too, and in the window when it has none.
  window.keys("Shift+Tab")
  assert window.focused() == "fold kind"
  window.keys("ArrowRight")
  assert window.focused() == "fold kind"
  window.keys(*["ArrowRight"] * 5)
  window.expect(window.card("kind")).to_be_hidden()
  window.comes("() => document.activeElement.className", "nk-window-body")
  window.keys("ArrowLeft")
  window.expect(window.card("kind")).to_be_visible()


def test_a_press_folds_a_card_anywhere_on_its_header(lists_page):
  window = Cards(lists_page, "m-0102")
  for name, open_ in (("kind", False), ("delivery", False), ("message", True)):
    head = window.card(name).locator(".nk-card-head").bounding_box()
    for x in (head["x"] + 6, head["x"] + head["width"] - 20):
      window.page.mouse.click(x, head["y"] + head["height"] / 2)
      open_ = not open_
      window.is_open(name, open_)


def test_a_finger_folds_a_card_and_shows_the_rest_of_a_text(lists_page):
  opened, expect = lists_page
  window = Cards((functools.partial(opened, touch=True), expect), "m-0102")
  for name, on in (("kind", False), ("message", True)):
    window.folds(name).tap()
    window.is_open(name, not on)
    window.folds(name).tap()
    window.is_open(name, on)
  window.key("more").tap()
  window.is_cut("Show less")


# What a frame would paint right after a press: whether the text is cut and Show more is there, read in the same turn.
AT_ONCE = """(key) => { document.querySelector(`dialog.nk-window [data-key="${key}"]`).click();
  return [document.querySelector('.nk-window-said').hasAttribute('data-cut'), !document.querySelector('.nk-window-more').hidden]; }"""


def at_once(window, key):
  return window.page.evaluate(AT_ONCE, key)


def test_the_cut_is_right_in_the_same_turn_as_a_fold_and_a_size(lists_page):
  window = Cards(lists_page, "m-0101")
  window.click("fold message")
  window.keys("ArrowRight")
  assert at_once(window, "fold message") == [True, True]
  nearly = "The export is mine until lunch. " * 9
  window = Cards(lists_page, "m-0090", kept=[m(90, "14:20", "ana/doto", "note", nearly.strip()), *KEPT])
  assert [at_once(window, "text 1") for _ in range(3)][-1] == [True, True]


def test_the_keys_of_the_text_s_size_do_nothing_while_the_message_is_folded(lists_page):
  window = Cards(lists_page, "m-0102")
  window.click("fold message")
  window.keys("+", "+")
  window.click("fold message")
  window.is_sized(100, 16)
  window.keys("+")
  window.is_sized(113, 18.1)


@pytest.mark.parametrize("way", ["the sender", "a message"])
def test_back_comes_to_the_place_in_a_long_text_shown_whole(lists_page, way):
  answer = m(109, "14:24", "ana/doto", "ok", "It is yours.", re="m-0106", to="carla/ione", via="cli")
  window = Cards(lists_page, "m-0106", FIRST, kept=[*KEPT, answer], asks=[ASKS[0], fact(KEPT[5], "answered")])
  window.click("fold kind")
  window.click("more")
  window.is_cut("Show less")
  key = window.key("from agent:carla/ione" if way == "the sender" else "answer m-0109")
  window.box.locator(".nk-window-body").evaluate("(node) => { node.scrollTop = 200; }")
  # A message is opened from where it stands, under the text.
  key.scroll_into_view_if_needed()
  window.room.still()
  place = window.page.evaluate("() => document.querySelector('.nk-window-body').scrollTop")
  assert place >= 200
  window.press(key)
  window.expect(window.key("back")).to_be_visible()
  window.click("back")
  window.is_cut("Show less")
  window.scrolled(place)
  # A step starts cut, also back to this one.
  window.keys("ArrowRight", "ArrowLeft")
  window.is_cut()


def test_a_folded_card_says_that_there_are_answers(lists_page):
  answers = [m(at, "14:24", "carla/ione", "note", "Noted.", re=f"m-{of:04}") for at, of in ((109, 101), (110, 103), (111, 107), (112, 109))]
  window = Cards(lists_page, "m-0101", kept=[*KEPT, *answers])
  under = window.card("kind").locator(".nk-card-summary")
  window.expect(under).to_have_text(re.compile(r"^Holds 4 until 0?3:20.PM, Answers · 1$"))
  window.keys("ArrowRight", "ArrowRight")
  window.expect(under).to_have_text("Gives back 2, Answers · 1")
  window.keys(*["ArrowRight"] * 4)
  window.expect(under).to_have_text("Answers · 1")
  window.keys(*["ArrowRight"] * 2)
  window.expect(under).to_have_text(f"Answers · 1, Answers doto: {SHORT}")


def test_what_a_person_folds_holds_for_the_next_message_and_the_next_visit(lists_page):
  window = Cards(lists_page, "m-0102")
  window.click("fold kind")
  window.click("more")
  window.is_cut("Show less")
  window.keys("ArrowRight")
  window.is_open("kind")
  window.keys("ArrowRight")
  window.expect(window.text).to_have_text(LONG)
  # Show more is of one message alone.
  window.is_cut()
  window.click("fold message")
  window.click("close")
  window.closed()
  window.open("m-0101").rests()
  for name, on in (("message", False), ("kind", True), ("delivery", False)):
    window.is_open(name, on)


@pytest.mark.parametrize("size", [PHONE, NARROW])
def test_a_long_text_is_cut_at_seven_lines_until_it_is_asked_for_whole(lists_page, size):
  window = Cards(lists_page, "m-0102", size)
  window.is_cut()
  # Whole to a reader all the same.
  window.expect(window.text).to_have_text(LONG)
  window.click("more")
  window.is_cut("Show less")
  window.expect(window.key("more")).to_be_in_viewport()
  window.click("more")
  window.is_cut()
  assert window.focused() == "more"
  window.keys("Enter")
  window.is_cut("Show less")
  window.keys("ArrowLeft")
  window.expect(window.key("more")).to_be_hidden()


def test_copy_takes_the_whole_of_a_cut_text(lists_page):
  window = Cards(lists_page, "m-0102")
  window.page.evaluate("() => { Object.defineProperty(navigator, 'clipboard', { configurable: true, value: { writeText: async (said) => { window.__copied = said; } } }); }")
  window.click("copy")
  window.comes("() => window.__copied", LONG)
  window.is_open("message")


def test_a_text_made_larger_is_cut_once_it_passes_the_lines_and_the_percentage_is_only_heard(lists_page):
  text = "The export is mine until lunch. " * 9
  window = Cards(lists_page, "m-0090", kept=[m(90, "14:20", "ana/doto", "note", text.strip()), *KEPT])
  window.expect(window.key("more")).to_be_hidden()
  window.click("text 1")
  window.click("text 1")
  window.click("text 1")
  window.is_cut()
  heard = window.box.locator(".nk-text-size output")
  window.expect(heard).to_have_text("150%")
  window.comes("() => document.querySelector('.nk-text-size output').getBoundingClientRect().width <= 1", True)
  # The rest of the window keeps its size.
  window.comes("() => getComputedStyle(document.querySelector('.nk-window-card-name')).fontSize", "15px")
  window.keys("-", "-", "-")
  window.expect(window.key("more")).to_be_hidden()


def test_a_link_past_the_cut_shows_the_rest_when_the_focus_comes_to_it(lists_page):
  window = Cards(lists_page, "m-0090", kept=[m(90, "14:20", "ana/doto", "note", f"{LONG}\n\nSee m-20261226-0131."), LED, *KEPT])
  window.is_cut()
  for _ in range(20):
    if window.focused().startswith("lead"):
      break
    window.keys("Tab")
  assert window.focused() == "lead 0"
  window.is_cut("Show less")
  window.expect(window.key("lead 0")).to_be_in_viewport()
  window.keys("Enter")
  window.expect(window.text).to_have_text(SHORT)
  window.click("back")
  window.expect(window.text).to_contain_text("See ")


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_the_three_cards_of_a_long_message_fit_a_phone_s_first_screen(lists_page, scheme):
  window = Cards(lists_page, "m-0102", FIRST, scheme)
  window.is_cut()
  window.comes("() => { const all = document.querySelector('.nk-window-body'); return all.scrollHeight - all.clientHeight; }", 0)
  for name in ("message", "kind", "delivery"):
    window.expect(window.card(name)).to_be_in_viewport(ratio=1)
  # One row on top, one at the foot.
  tops = window.page.evaluate("() => [...document.querySelectorAll('.nk-window-head .nk-party, .nk-window-head [data-key=\"close\"]')].map((each) => { const box = each.getBoundingClientRect(); return Math.round(box.top + box.height / 2); })")
  assert max(tops) - min(tops) <= 2, tops
  window.comes("() => document.querySelector('.nk-window-foot').getBoundingClientRect().height <= 56", True)


def test_the_window_s_own_width_decides_between_one_column_and_two(lists_page):
  window = Cards(lists_page, "m-0102", WIDE)
  window.page.mouse.move(2, 2)
  for width, columns in ((1440, 2), (996, 2), (990, 1), (1440, 2)):
    window.page.set_viewport_size({"width": width, "height": 900})
    is_aligned(window, columns)
    window.expect(window.folds("kind")).to_be_visible(visible=columns == 1)
  # Large, it is the same two columns.
  window.keys("f")
  window.is_wide(1200)
  is_aligned(window, 2)


def test_a_window_that_grows_keeps_the_keys_when_what_had_the_focus_leaves(lists_page):
  window = Cards(lists_page, "m-0101", NARROW)
  window.click("fold kind")
  window.page.set_viewport_size({"width": 1440, "height": 900})
  window.comes("() => Boolean(document.activeElement.closest('dialog.nk-window'))", True)
  window.keys("ArrowRight")
  window.expect(window.text).to_have_text(LONG)


FILES = [f"controllers/part-{at:02}/reconcile.py" for at in range(20)]
ODD = {
  "issue": (m(90, "14:20", "ana/doto", "claim", SHORT, resources=[], issue="214"), ["Issue", "Until", "State", "Lasts"], "Holds the issue #214 until "),
  "twenty": (m(90, "14:20", "ana/doto", "claim", SHORT, resources=FILES), ["Until", "Holds 20", "State", "Lasts"], "Holds 20 until "),
  "endless": (m(90, "14:20", "ana/doto", "claim", "w" * 300, resources=["r" * 200], issue="214"), ["Issue", "Until", "Holds 1", "State", "Lasts"], "Holds 1 until "),
  "markup": (m(90, "14:20", "ana/doto", "claim", "<b id='bad'>b</b>", resources=["<i id='bad'>i</i>"], issue="<u id='bad'>1</u>"), ["Issue", "Until", "Holds 1", "State", "Lasts"], "Holds 1 until "),
  "nothing": (m(90, "14:20", "ana/doto", "claim", SHORT, resources=[], issue=""), None, ""),
}


@pytest.mark.parametrize("size", [(320, 640), PHONE, NARROW, WIDE])
@pytest.mark.parametrize("name", ODD)
def test_whatever_a_claim_holds_stays_in_its_card(lists_page, name, size):
  odd, labels, summary = ODD[name]
  window = Cards(lists_page, "m-0090", size, kept=[odd, *KEPT])
  if labels:
    window.expect(window.card("kind").locator(".nk-card-summary")).to_contain_text(summary)
    if size != WIDE:
      window.click("fold kind")
      window.click("fold delivery")
    window.expect(window.card("kind").locator("dt")).to_have_text(labels)
  else:
    window.expect(window.card("kind")).to_be_hidden()
  is_aligned(window, 2 if size == WIDE else 1)
  window.comes(messages.WHOLE, [])
  window.expect(window.page.locator("#bad")).to_have_count(0)


@pytest.mark.parametrize("size", [PHONE, WIDE])
def test_the_answers_stand_in_the_card_of_the_ask_and_what_it_answers_in_the_answer_s(lists_page, size):
  answer = m(109, "14:24", "ana/doto", "ok", "It is yours.", re="m-0105", to="carla/ione", via="cli")
  window = Cards(lists_page, "m-0105", size, kept=[*KEPT, answer], asks=[fact(KEPT[4], "answered"), ASKS[1]])
  if size == PHONE:
    window.expect(window.card("kind").locator(".nk-card-summary")).to_have_text("Answered, not decided")
    window.click("fold kind")
  window.expect(window.card("kind").locator(".nk-room-answers .nk-message")).to_have_count(1)
  window.expect(window.box.locator(".nk-window-card:visible")).to_have_count(3)
  is_aligned(window, 2 if size == WIDE else 1)
  window.comes(messages.WHOLE, [])
  window.press(window.card("kind").locator(".nk-room-answers .nk-message-head"))
  window.expect(window.card("kind").locator("h3 .nk-card-name")).to_have_text("OK")
  window.expect(window.line("Answers")).to_have_text(SHORT)
  window.press(window.link("Answers"))
  window.expect(window.text).to_have_text(SHORT)
  window.click("back")
  assert window.focused() == "open Answers message:m-0105"


def test_a_message_the_room_no_longer_keeps_has_no_other_card(lists_page):
  window = Cards(lists_page, "m-0090", WIDE, kept=[m(90, "14:20", "ana/doto", "note", "See m-20261226-0132."), *KEPT])
  window.press(window.key("lead 0"))
  window.expect(window.card("message")).to_contain_text("The room no longer keeps this message.")
  window.expect(window.box.locator(".nk-window-card:visible")).to_have_count(1)
  window.expect(window.key("copy")).to_be_hidden()
  window.expect(window.key("text 1")).to_be_hidden()
  window.click("back")
  window.expect(window.text).to_contain_text("See ")


def holding(*holds):
  return [{**messages.AGENTS[0], "holds": [{"resource": name, "issue": issue, "until": at(until)} for name, issue, until in holds]}, *messages.AGENTS[1:]]


@pytest.mark.parametrize("size", [PHONE, WIDE])
def test_an_agent_s_card_says_holds_once_for_each_time_its_claims_end(lists_page, size):
  other = m(109, "14:24", "ana/doto", "claim", "And the queue.", resources=["queue"], minutes=56)
  agents = holding(*[(name, "214", "15:20") for name in HELD], ("queue", "", "15:20"), ("registry", "", "15:40"), ("", "221", "15:40"))
  window = Cards(lists_page, "m-0101", size, kept=[*KEPT, other], agents=agents)
  window.click("from agent:ana/doto")
  labels = window.body.locator(".nk-fact-label", has_text="Holds")
  window.expect(labels).to_have_text(["Holds 5", "Holds 2"])
  window.expect(window.value("Holds 5")).to_have_text(HELD)
  window.expect(window.value("Holds 2")).to_have_text(["registry", "the issue #221"])
  # The time they end is said once too, and each claim is a way to itself.
  window.expect(window.body.locator(".nk-fact-line", has_text="Until")).to_have_count(2)
  # To a reader each row is whole by itself.
  window.expect(window.key("open Holds message:m-0101")).to_have_accessible_name(re.compile(r"^Holds src/commands/export\.py, .*invoices\.md\. Until 0?3:20.PM$"))
  window.expect(window.key("open Holds message:m-0109")).to_have_accessible_name(re.compile(r"^Holds queue\. Until 0?3:20.PM$"))
  window.press(window.key("open Holds message:m-0109"))
  window.expect(window.text).to_have_text("And the queue.")
  window.click("back")
  assert window.focused() == "open Holds message:m-0109"
  sheets.whole(window.page, "the agent")


SHOTS = [("claim-long-390", "m-0102", PHONE), ("claim-short-390", "m-0101", PHONE), ("claim-long-820", "m-0102", NARROW), ("claim-short-820", "m-0101", NARROW), ("claim-long-1440", "m-0102", WIDE), ("claim-short-1440", "m-0101", WIDE),
  ("ask-1440", "m-0106", WIDE), ("agent-390", "agent", PHONE)]


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("name, opens, size", SHOTS)
def test_a_picture_of_each_for_a_person_to_look_at(lists_page, name, opens, size, scheme):
  if not os.environ.get("NEREUS_SHOTS"):
    pytest.skip("NEREUS_SHOTS names no folder")
  answer = m(109, "14:24", "ana/doto", "ok", "It is yours.", re="m-0106", to="carla/ione", via="cli")
  window = Cards(lists_page, "m-0101" if opens == "agent" else opens, size, scheme, kept=[*KEPT, answer], asks=[ASKS[0], fact(KEPT[5], "answered")], agents=holding(*[(each, "214", "15:20") for each in HELD], ("registry", "", "15:40")))
  if opens == "agent":
    window.click("from agent:ana/doto")
    window.body.evaluate("(body) => { body.scrollTop = body.scrollHeight; }")
  window.page.mouse.move(2, 2)
  window.page.screenshot(path=str(pathlib.Path(os.environ["NEREUS_SHOTS"]) / f"{name}-{scheme}.png"))
