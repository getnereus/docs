"""A message of a live room in its window (#4753; the mockup docs/specs/portal-pattern/message-cards.html), on the scripted room of
test_reef_rooms_sheet_browser.py: its two sizes and the size of its text, by the mouse at the control's own place and by the keys; the steps from one message to
the next, in which nothing but the words changes; a side's details and the way back; copy; what is known of who read it; and that nothing leaves it, is cut or
is over another at any width, in both themes. NEREUS_SHOTS=<folder> keeps a picture of each. Skips when there is no browser."""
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


sheets = load("reef_rooms_sheet_browser", HERE / "test_reef_rooms_sheet_browser.py")
lists_page, live, m, at, agent, fact = sheets.lists_page, sheets.live, sheets.m, sheets.at, sheets.agent, sheets.fact
WIDE, PHONE = (1536, 864), (390, 844)
REPORT = "\n\n".join(["The whole report on the slow checkout, for whoever takes it next."] + [
  f"Part {part}. The page asks for the shipping prices once for each item in the cart, so thirty items make thirty requests, one after the other. The service already takes a list: "
  "POST /prices with every item answers in 80 ms, against 2.4 s today. It leaves out an item it does not know, with no error, so the cart compares what it asked for with what came back."
  for part in range(1, 8)])
KEPT = [
  m(101, "14:02", "ana/doto", "claim", "#214 (Invoices export as CSV): the tests run on k3d-ops.", resources=["k3d-ops"], issue="214", minutes=60, via="mcp"),
  m(102, "14:20", "carla/ione", "ask", "Do you still hold k3d-ops?", to="ana/doto", via="mcp"),
  m(103, "14:21", "ana/doto", "ok", "Until 14:30, then it is yours.", re="m-0102", to="carla/ione", via="cli"),
  m(104, "14:22", "bruno/thoe", "note", REPORT, via="mcp"),
  m(105, "14:23", "bruno/thoe", "note", "Rebase before you push."),
  m(106, "14:24", "ana", "note", "The registry is free.", to="bruno/thoe", via="mcp", through="connector"),
]
IDS = [each["message"]["id"] for each in KEPT]
AGENTS = [agent("ana/doto", "13:40", "14:34", "ana", read="14:23", looked="14:31"), agent("bruno/thoe", "13:55", "14:35", read="14:22", looked="14:34"),
  agent("carla/ione", "13:21", "14:34", tool="codex", read="14:21", looked="14:20"), agent("nereus/galene", "14:29", "14:28", read="14:24", looked="14:26", phase="away")]


class Window(sheets.Sheet):
  """The window of one of the room's messages."""

  def __init__(self, lists_page, opens, size=WIDE, scheme="light", lang="en", agents=AGENTS, kept=KEPT, asks=()):
    super().__init__(lists_page, kept, asks, size, scheme, lang, agents)
    self.open(opens)
    self.text, self.steps = self.box.locator(".nk-room-whole"), self.box.locator(".nk-steps-place")
    self.rests()

  def rests(self):
    """Past its way in."""
    self.page.wait_for_function("() => document.querySelector('dialog.nk-window').getAnimations({ subtree: true }).every((each) => each.playState !== 'running')")

  def click(self, key):
    """The mouse, at the middle of the control: what is there takes it."""
    self.press(self.key(key))

  def press(self, control):
    control.scroll_into_view_if_needed()
    box = control.bounding_box()
    self.page.mouse.click(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
    self.room.still()

  def keys(self, *keys):
    for key in keys:
      self.page.keyboard.press(key)
    self.room.still()

  def comes(self, js, value):
    """What a function of the page answers, once the page got there (#2263)."""
    try:
      self.page.wait_for_function(f"(value) => JSON.stringify(({js})()) === JSON.stringify(value)", arg=value, timeout=5000)
    except Exception as late:
      raise AssertionError(f"{js[:80]}: {self.page.evaluate(js)}, not {value}") from late

  def is_wide(self, width):
    self.comes("() => Math.round(document.querySelector('dialog.nk-window').getBoundingClientRect().width)", width)

  def is_sized(self, percent, tall):
    self.expect(self.box.locator(".nk-text-size output")).to_have_text(f"{percent}%")
    self.comes("() => Math.round(parseFloat(getComputedStyle(document.querySelector('.nk-room-whole')).fontSize) * 10) / 10", tall)

  def scrolled(self, top):
    self.comes("() => document.querySelector('.nk-window-body').scrollTop", top)

  def shows(self, id):
    self.expect(self.text).to_have_text(next(each["message"]["text"] for each in KEPT if each["message"]["id"] == id))
    self.expect(self.steps).to_have_text(f"Message {IDS.index(id) + 1} of {len(IDS)}")

  def delivers(self, *values):
    self.expect(self.box.locator('[data-card="delivery"] dd:not(.nk-said)')).to_have_text(list(values))

  def where(self):
    return self.page.evaluate("""() => Object.fromEntries(['dialog.nk-window', '.nk-window-body', '.nk-steps', '[data-key="copy"]', '[data-key="size"]', '[data-key="close"]', '[data-key="move -1"]', '[data-key="move 1"]']
      .map((at) => { const box = document.querySelector('dialog.nk-window').parentNode.querySelector(at).getBoundingClientRect(); return [at, [box.x, box.y, box.width, box.height].map(Math.round)]; }))""")


def test_the_mouse_reaches_each_control_of_the_window(lists_page):
  window = Window(lists_page, "m-0102")
  expect = window.expect
  window.shows("m-0102")
  window.is_wide(1120)
  window.click("size")
  window.is_wide(1200)
  window.click("size")
  window.is_wide(1120)
  window.click("move 1")
  window.shows("m-0103")
  window.click("move -1")
  window.shows("m-0102")
  # Each side opens its agent, in the same window, and comes back to the message.
  for side, name in (("from", "carla/ione"), ("to", "ana/doto")):
    window.click(f"{side} agent:{name}")
    expect(window.box.locator(".nk-identity")).to_contain_text(name.split("/")[1])
    window.is_wide(1120)
    window.click("back")
    window.shows("m-0102")
    assert window.focused() == f"{side} agent:{name}"
  window.page.evaluate("() => { Object.defineProperty(navigator, 'clipboard', { configurable: true, value: { writeText: async (said) => { window.__copied = said; } } }); }")
  window.click("copy")
  expect(window.key("copy")).to_have_accessible_name("Copied")
  window.comes("() => window.__copied", "Do you still hold k3d-ops?")
  expect(window.key("copy")).to_have_accessible_name("Copy the message")
  window.click("show")
  window.closed()
  expect(window.room.stream.locator('[data-id="m-0102"]')).to_have_attribute("aria-current", "true")
  window.open("m-0104").rests()
  window.click("close")
  window.closed()
  window.page.wait_for_function("() => document.activeElement.closest('[data-id]')?.dataset.id === 'm-0104'")
  # The scrim closes it too.
  window.open("m-0105").rests()
  window.page.mouse.click(20, 400)
  window.closed()


def test_the_keys_do_the_same_and_leave_the_browser_its_own(lists_page):
  window = Window(lists_page, "m-0102")
  window.keys("ArrowRight")
  window.shows("m-0103")
  window.keys("ArrowLeft", "ArrowLeft")
  window.shows("m-0101")
  # There is none before the first.
  window.keys("ArrowLeft")
  window.shows("m-0101")
  window.keys("f")
  window.is_wide(1200)
  window.keys("Shift+F")
  window.is_wide(1120)
  window.keys("Control+f", "Alt+ArrowRight")
  window.is_wide(1120)
  window.shows("m-0101")
  # A field in the window, as another screen may have, keeps what is typed.
  window.page.evaluate("() => { const field = document.createElement('input'); field.id = 'typed'; document.querySelector('.nk-window-tools').append(field); field.focus(); }")
  window.keys("f", "ArrowRight", "+")
  window.expect(window.page.locator("#typed")).to_have_value("f+")
  window.shows("m-0101")
  window.is_wide(1120)
  window.keys("Escape")
  window.closed()
  window.page.wait_for_function("() => document.activeElement.closest('[data-id]')?.dataset.id === 'm-0102'")


def test_the_keys_still_work_after_a_click_on_the_ground_and_on_the_last_step(lists_page):
  window = Window(lists_page, "m-0105")
  window.click("move 1")
  window.shows("m-0106")
  window.expect(window.key("move 1")).to_be_disabled()
  window.keys("ArrowLeft")
  window.shows("m-0105")
  box = window.box.locator(".nk-window-body").bounding_box()
  window.page.mouse.click(box["x"] + 4, box["y"] + 4)
  window.keys("ArrowLeft")
  window.shows("m-0104")
  # Tab goes round inside it.
  for _ in range(20):
    window.keys("Tab")
    window.comes("() => Boolean(document.activeElement.closest('dialog.nk-window'))", True)


def test_a_long_message_opens_large_and_the_size_is_the_person_s_while_stepping(lists_page):
  window = Window(lists_page, "m-0104")
  window.is_wide(1200)
  window.keys("ArrowRight")
  window.shows("m-0105")
  window.is_wide(1200)
  window.keys("f", "ArrowLeft")
  window.shows("m-0104")
  window.is_wide(1120)


@pytest.mark.parametrize("large", [False, True])
def test_from_one_message_to_the_next_only_the_words_change(lists_page, large):
  window = Window(lists_page, "m-0101")
  if large:
    window.click("size")
  window.page.mouse.move(2, 2)
  window.page.evaluate("""() => { const root = document.querySelector('dialog.nk-window');
    window.__same = [root, ...['.nk-window-body', '.nk-window-card', '.nk-window-said', '.nk-window-side', '.nk-steps', '.nk-window-foot'].map((at) => root.querySelector(at))]; window.__moved = [];
    const look = () => { root.getAnimations({ subtree: true }).forEach((each) => window.__moved.push(each.animationName || each.transitionProperty)); requestAnimationFrame(look); }; look(); }""")
  was = window.where()
  for id in (*IDS[1:], *reversed(IDS[:-1])):
    window.keys("ArrowRight" if window.steps.inner_text() != "Message 6 of 6" and id > window.page.evaluate("() => document.querySelector('.nk-window-when').title.slice(-6)") else "ArrowLeft")
    window.read()
    window.shows(id)
    assert window.where() == was, id
  window.comes("() => window.__same.every((each) => each.isConnected)", True)
  window.comes("() => window.__moved", [])


def test_a_message_that_comes_leaves_the_one_being_read_in_place_and_the_count_grows(lists_page):
  window = Window(lists_page, "m-0106")
  was = window.where()
  window.expect(window.key("move 1")).to_be_disabled()
  window.say(m(107, "14:35", "carla/ione", "note", "Here I am."))
  window.expect(window.steps).to_have_text("Message 6 of 7")
  window.expect(window.text).to_have_text("The registry is free.")
  assert window.where() == was
  window.click("move 1")
  window.expect(window.text).to_have_text("Here I am.")
  window.keys("ArrowLeft", "ArrowLeft", "ArrowLeft")
  window.box.locator(".nk-window-body").evaluate("(node) => { node.scrollTop = 60; }")
  window.scrolled(60)
  window.say(m(108, "14:35", "carla/ione", "note", "Again."))
  window.expect(window.steps).to_have_text("Message 4 of 8")
  window.scrolled(60)


OLD = m(20, "13:20", "edu/cymo", "ask", REPORT, to="ana/doto")


@pytest.mark.parametrize("turns, wide", [(0, 1200), (1, 1200), (2, 1120)], ids=["left", "larger", "larger-and-back"])
def test_a_long_ask_whose_text_comes_after_its_window_opens_large_unless_the_person_set_the_size(lists_page, turns, wide):
  sheet = sheets.Sheet(lists_page, KEPT, [fact(OLD, "open", receipt="unread")], WIDE, agents=AGENTS)
  sheet.facts.kept.append(OLD)
  sheet.facts.hold("messages/m-0020")
  sheet.screen.locator(".nk-stream-wait:visible").click()
  sheet.expect(sheet.box).to_contain_text("Reading.")
  for _ in range(turns):
    sheet.key("size").click()
  sheet.facts.let("messages/m-0020")
  sheet.expect(sheet.box.locator(".nk-room-whole")).to_have_text(REPORT)
  sheet.page.wait_for_function("(wide) => Math.round(document.querySelector('dialog.nk-window').getBoundingClientRect().width) === wide", arg=wide)


def test_a_phone_leaves_out_today_and_keeps_the_day_of_an_older_message(lists_page):
  older = m(90, "14:20", "ana/doto", "note", "The base image is pushed.")
  older["message"]["at"] = older["message"]["at"].replace(sheets.DAY, "2026-12-24")
  window = Window(lists_page, "m-0090", size=PHONE, kept=[older, *KEPT])
  when = window.box.locator(".nk-window-when")
  window.expect(when).to_have_text(re.compile(r"Dec 24, 0?2:20.PM"), use_inner_text=True)
  window.comes(WHOLE, [])
  window.click("move 1")
  window.expect(when).to_have_text(re.compile(r"^0?2:02.PM$"), use_inner_text=True)


def test_the_size_of_the_text_is_changed_by_the_mouse_and_the_keys_and_kept_in_this_browser(lists_page):
  window = Window(lists_page, "m-0102")
  window.is_sized(100, 16)
  was = window.where()
  window.click("text 1")
  window.is_sized(113, 18.1)
  window.click("text -1")
  window.click("text -1")
  window.is_sized(88, 14.1)
  window.expect(window.key("text -1")).to_be_disabled()
  # The keys go on from a button that is over: + (typed with and without Shift) and -.
  window.keys("+", "=", "+", "+", "+", "+")
  window.is_sized(175, 28)
  window.expect(window.key("text 1")).to_be_disabled()
  # The browser's own zoom is not ours.
  window.keys("Control+-")
  window.is_sized(175, 28)
  window.keys("-", "ArrowRight")
  window.is_sized(150, 24)
  assert window.where() == was
  window.keys("Escape")
  window.closed()
  window.open("m-0104")
  window.is_sized(150, 24)
  window.comes("() => localStorage.getItem('nereus.text-size')", "150")


FACTS = {"en": {"by": "Read by", "read": "doto", "unread": "Nobody yet", "unknown": "Not known", "sees": "Who sees it", "both": "Only both sides"},
  "pt-BR": {"by": "Lida por", "read": "doto", "unread": "Ninguém ainda", "unknown": "Não se sabe", "sees": "Quem vê", "both": "Só os dois lados"}}


@pytest.mark.parametrize("lang", ["en", "pt-BR"])
@pytest.mark.parametrize("state, read", [("read", "14:20"), ("unread", "14:19"), ("unknown", None)])
def test_a_direct_message_says_whether_it_was_read_and_that_both_sides_see_it(lists_page, state, read, lang):
  window = Window(lists_page, "m-0102", lang=lang, agents=doto(read))
  window.expect(window.value(FACTS[lang]["by"])).to_have_text(FACTS[lang][state])
  window.expect(window.value(FACTS[lang]["by"])).to_be_visible()
  window.expect(window.value(FACTS[lang]["sees"])).to_have_text(FACTS[lang]["both"])
  if lang == "en":
    # Whole on hover, and to a screen reader.
    window.expect(window.box.locator('.nk-field:has(dt:text-is("Who sees it"))')).to_have_attribute("title", "Only the two agents and their owners see it.")
    window.expect(window.value("Sent through")).to_have_text("MCP")


def test_a_message_to_the_room_says_how_many_read_it_and_who(lists_page):
  window = Window(lists_page, "m-0101")
  # Those here now without its sender: galene left.
  window.delivers("MCP", "All agents", "Everyone in the room")
  window.keys("ArrowRight", "ArrowRight", "ArrowRight")
  window.delivers("MCP", "1 of 2", "Everyone in the room")
  window.expect(window.box.locator('.nk-field:has(dt:text-is("Read by"))')).to_have_attribute("title", "Read: doto (ana). Not yet: ione (carla).")
  # Its sender declared nothing.
  window.keys("ArrowRight")
  window.delivers("1 of 2", "Everyone in the room")


def test_after_a_restart_nobody_knows_who_read_it_and_a_reading_shows_once_it_is_told(lists_page):
  forgot = [{**each, "read": None} for each in AGENTS]
  window = Window(lists_page, "m-0104", agents=forgot)
  window.expect(window.value("Read by")).to_have_text("Not known")
  window.facts.agents = AGENTS
  window.say(sheets.p("ana/halia", "arriving"))
  window.expect(window.value("Read by")).to_have_text("1 of 2")


def test_who_read_it_is_not_known_when_the_agents_are_not_read(lists_page):
  window = Window(lists_page, "m-0104")
  window.click("close")
  window.closed()
  window.facts.fails = {"agents": 503}
  window.open("m-0104")
  window.expect(window.value("Read by")).to_have_text("Not known")
  window.expect(window.value("Read by")).to_be_visible()


AGENTS_READ = re.compile(r"/ops/agents$")
EVERY = 15_000


def beats(window):
  """The page's own clock goes on by one turn, in which the agents are read again."""
  with window.page.expect_response(AGENTS_READ):
    window.page.clock.run_for(EVERY)
  window.room.still()


def is_quiet(window):
  """Four turns go by and the agents are not read."""
  window.room.still()
  was = window.facts.asked.count("agents")
  window.page.clock.run_for(4 * EVERY)
  window.room.still()
  assert window.facts.asked.count("agents") == was


def doto(read):
  return [{**AGENTS[0], "read": {"at": at(read), "looked": at("14:31")} if read else None}, *AGENTS[1:]]


@pytest.mark.parametrize("receipt, read, said", [("unread", "14:20", "read"), ("unread", "14:19", "unread"), ("unread", None, "unknown"), ("read", None, "read"), ("no-receipt", None, "unknown")])
def test_a_direct_ask_says_whether_it_was_read_and_its_receipt_never_that_it_was_not(lists_page, receipt, read, said):
  window = Window(lists_page, "m-0102", agents=doto(read), asks=[fact(KEPT[1], "open", receipt=receipt)])
  window.expect(window.value("Read by")).to_have_text(FACTS["en"][said])
  window.expect(window.value("Read by")).to_be_visible()


def test_nothing_says_not_read_before_the_agents_are_read(lists_page):
  window = Window(lists_page, "m-0101", agents=doto("14:19"), asks=[fact(KEPT[1], "open", receipt="unread")])
  window.click("close")
  window.closed()
  window.facts.hold("agents")
  window.open("m-0102")
  window.expect(window.value("Read by")).to_have_text("Not known")
  window.expect(window.value("Read by")).to_be_hidden()
  window.facts.let("agents")
  window.expect(window.value("Read by")).to_have_text("Nobody yet")
  window.expect(window.value("Read by")).to_be_visible()


def test_the_agents_are_read_again_while_a_message_is_open_and_no_more_once_it_closes(lists_page):
  window = Window(lists_page, "m-0102", agents=doto("14:19"))
  window.expect(window.value("Read by")).to_have_text("Nobody yet")
  window.facts.agents = doto("14:20")
  beats(window)
  window.expect(window.value("Read by")).to_have_text("doto")
  beats(window)
  window.click("close")
  window.closed()
  is_quiet(window)


def test_the_agents_are_read_no_more_once_the_screen_is_left(lists_page):
  window = Window(lists_page, "m-0102")
  beats(window)
  window.page.evaluate("() => { location.hash = '#/status'; }")
  window.closed()
  is_quiet(window)


def test_a_read_that_fails_with_the_window_open_takes_back_not_read_yet_and_keeps_what_was_read(lists_page):
  window = Window(lists_page, "m-0102", agents=doto("14:19"))
  window.expect(window.value("Read by")).to_have_text("Nobody yet")
  window.facts.fails = {"agents": 503}
  beats(window)
  window.expect(window.value("Read by")).to_have_text("Not known")
  # It is asked again, and what is read then stays read when the next fails.
  window.facts.fails, window.facts.agents = {}, doto("14:20")
  beats(window)
  window.expect(window.value("Read by")).to_have_text("doto")
  window.facts.fails = {"agents": 503}
  beats(window)
  window.expect(window.value("Read by")).to_have_text("doto")


@pytest.mark.parametrize("told", ["the agents", "the stream"])
def test_a_session_that_ended_reads_the_agents_no_more_and_takes_back_not_read_yet(lists_page, told):
  window = Window(lists_page, "m-0102", agents=doto("14:19"))
  window.expect(window.value("Read by")).to_have_text("Nobody yet")
  if told == "the agents":
    window.facts.fails = {"agents": 401}
    beats(window)
  else:
    window.room.lose({"status": 401, "code": "Unauthorized", "message": "invalid token"})
  window.expect(window.value("Read by")).to_have_text("Not known")
  window.expect(window.text).to_have_text("Do you still hold k3d-ops?")
  is_quiet(window)


WHOLE = """() => {
  const faults = [], root = document.querySelector('dialog.nk-window'), said = (node) => `${node.className} "${node.textContent.trim().slice(0, 30)}"`;
  const at = (node) => node.getBoundingClientRect(), pane = at(root);
  if (pane.left < 0 || pane.top < 0 || pane.right > innerWidth + 0.5 || pane.bottom > innerHeight + 0.5) faults.push('the window leaves the screen');
  const text = root.querySelector('.nk-window-body');
  for (const node of root.querySelectorAll('*')) {
    const box = at(node);
    if (!box.width || node.closest('svg, .nk-said, .nk-message-face')) continue;
    if (box.right > pane.right + 1 || box.left < pane.left - 1 || (!text.contains(node) && (box.bottom > pane.bottom + 1 || box.top < pane.top - 1))) faults.push(`leaves: ${said(node)}`);
    if (node.matches('button, span:not(.nk-card-summary)') && node.scrollWidth > node.clientWidth + 1 && getComputedStyle(node).display !== 'inline') faults.push(`cut: ${said(node)}`);
  }
  if (text.scrollWidth > text.clientWidth + 1) faults.push('the text scrolls sideways');
  if (text.clientHeight < 120) faults.push(`the text has ${text.clientHeight} px`);
  const pieces = [...root.querySelectorAll('.nk-party, .nk-party-to, .nk-window-text-tools, .nk-window-head > .nk-icon-action, .nk-window-line > *, .nk-window-said, .nk-window-more, .nk-field, .nk-steps, .nk-room-answers')].filter((each) => at(each).width);
  pieces.forEach((one, which) => pieces.slice(which + 1).forEach((other) => {
    // What scrolls goes under the foot, never over it.
    if (text.contains(one) !== text.contains(other)) return;
    const [a, b] = [at(one), at(other)];
    if (a.left < b.right - 1 && b.left < a.right - 1 && a.top < b.bottom - 1 && b.top < a.bottom - 1) faults.push(`over: ${said(one)} and ${said(other)}`);
  }));
  return faults;
}"""


@pytest.mark.parametrize("lang", ["en", "pt-BR"])
@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_nothing_leaves_the_window_is_cut_or_over_another_at_any_width(lists_page, scheme, lang):
  window = Window(lists_page, "m-0101", scheme=scheme, lang=lang)
  for id in IDS:
    for width in (1536, 1280, 1024, 768, 700, 390, 1536):
      window.page.set_viewport_size({"width": width, "height": 844 if width == 390 else 800})
      window.room.still()
      if width > 699:
        for _ in range(2):
          window.click("size")
          window.comes(WHOLE, [])
      else:
        window.comes("() => { const box = document.querySelector('dialog.nk-window').getBoundingClientRect(); return [box.x, box.y, box.width, box.height]; }", [0, 0, 390, 844])
        window.expect(window.key("size")).to_be_hidden()
        window.comes(WHOLE, [])
    window.keys("ArrowRight")


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("name, id, size, large", [("direct", "m-0102", WIDE, False), ("room", "m-0105", WIDE, False), ("room-large", "m-0105", WIDE, True), ("direct-large", "m-0102", WIDE, True), ("long", "m-0104", WIDE, True),
  ("long-normal", "m-0104", WIDE, False), ("long-phone", "m-0104", PHONE, None), ("direct-phone", "m-0102", PHONE, None)])
def test_a_picture_of_each_for_a_person_to_look_at(lists_page, name, id, size, large, scheme):
  if not os.environ.get("NEREUS_SHOTS"):
    pytest.skip("NEREUS_SHOTS names no folder")
  window = Window(lists_page, id, size, scheme)
  if large is not None and window.box.evaluate("(box) => box.hasAttribute('data-large')") != large:
    window.keys("f")
  window.page.mouse.move(2, 2)
  window.page.screenshot(path=str(pathlib.Path(os.environ["NEREUS_SHOTS"]) / f"{name}-{scheme}.png"))
