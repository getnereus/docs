"""A room's messages live in the real portal (#4481; the mockup docs/specs/portal-pattern/rooms-live.html), drawn by static/reef-live.js on a
scripted stream (GET /v1/rooms/rooms/{name}/events/follow, #4479): the opened Room's Messages card and Watch live, each state of the
conversation at 390 x 844, 412 x 640 and 1440 x 900, light and dark, in English and pt-BR; the reader's place while messages arrive; a cut in the middle of
a burst; a room that grows for hours; what is asked of the API; and what a screen reader hears. How the stream is read is held by
controllers/nereus-portal/test_room_stream.mjs, and what is drawn of it by test_room_log.mjs.
NEREUS_UPDATE_BASELINES=1 writes the baselines again (docs/agent/decks.md); NEREUS_SHOTS=<folder> keeps a picture of each state.
Skips when there is no browser."""
import importlib.machinery
import importlib.util
import json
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


rooms = load("reef_rooms_screen_browser", HERE / "test_reef_rooms_screen_browser.py")
pieces = load("nds_live_pieces_browser", HERE / "test_nds_live_pieces_browser.py")
baseline, lists, lists_page = rooms.baseline, rooms.lists, rooms.lists_page
PHONE, DESKTOP, SIZES = rooms.PHONE, rooms.DESKTOP, rooms.SIZES
DAY = "2026-12-26"
NOW = f"{DAY}T14:35:00Z"
FAILURE = "\x15"

# The stream, fed by the test: window.__room.say(events) gives lines, cut() breaks it; answer says what the next tries get:
# "open", "down" (503), "hang" (no answer) or an answer of the API's, { status, code, message }.
STREAM = """(() => {
  const real = window.fetch.bind(window);
  const room = window.__room = { asked: [], answer: 'open', control: null, closed: 0 };
  // The random share of each wait is none, so a countdown is the same in every run.
  Math.random = () => 0;
  const letters = new TextEncoder();
  window.fetch = (input, options) => {
    const url = String(input && input.url ? input.url : input);
    if (!url.includes('/events/follow')) return real(input, options);
    room.asked.push(url.split('?')[1]);
    const signal = options && options.signal;
    if (signal) signal.addEventListener('abort', () => { room.closed += 1; });
    if (room.answer === 'hang') return new Promise((_, no) => signal && signal.addEventListener('abort', () => no(new DOMException('left', 'AbortError'))));
    const refusal = room.answer === 'down' ? { status: 503, code: 'Unavailable', message: 'The Nereid did not answer.' } : room.answer;
    if (refusal !== 'open') return Promise.resolve(new Response(JSON.stringify({ error: refusal }), { status: refusal.status }));
    return Promise.resolve(new Response(new ReadableStream({ start(control) { room.control = control; } })));
  };
  room.raw = (text) => room.control.enqueue(letters.encode(text));
  room.say = (events) => room.raw(events.map((each) => JSON.stringify(each) + '\\n').join(''));
  room.cut = () => room.control.error(new Error('cut'));
})()"""

LONG = ("#219 (Retry a failed invoice) changes the billing queue's contract: the consumer now answers with the invoice id and the attempt number, and a retry after "
  "the fifth attempt goes to the dead-letter queue instead of looping. Whoever builds on the old answer has to read attempt from the header, not from the body. The "
  "migration is in the PR; the old field stays until Friday. See https://example.com/billing/contract, <b>not</b> the wiki.")


def m(sequence, at, sender, kind, text, **more):
  return {"event": "message", "sequence": sequence, "message": {"id": f"m-{sequence:04d}", "sequence": sequence, "room": "ops", "from": sender, "to": "", "kind": kind, "re": "", "text": text,
    "at": f"{DAY}T{at}:00Z", **more}}


def note(sequence):
  return m(sequence, "14:30", "carla/ione", "note", f"Message {sequence}.")


def p(agent, phase, at="14:22"):
  return {"event": "peer", "agent": agent, "phase": phase, "since": f"{DAY}T{at}:00Z"}


def here(*agents):
  return {"event": "here", "peers": [{"agent": each, "phase": "ready", "since": f"{DAY}T13:40:00Z"} for each in agents]}


FEW = ("ana/doto", "nereus/galene", "bruno/thoe", "carla/ione")
MANY = (*FEW, "ana/halia", "bruno/clio", "carla/nesaea", "dora/speio", "edu/cymo", "edu/eione")
HISTORY = [
  m(101, "14:02", "ana/doto", "claim", "#214 (Invoices export as CSV): the tests run on k3d-ops.", resources=["k3d-ops"], issue="214", minutes=60),
  m(102, "14:05", "bruno/thoe", "note", "#207 (Rename the billing queue) is merged: rebase before you push."),
  m(103, "14:11", "nereus/galene", "ask", "May I restart the gateway on k3d-ops for 5 min?"),
  m(104, "14:11", "ana/doto", "wait", "The tests of #214 (Invoices export as CSV) run until 14:30.", re="m-0103"),
  m(105, "14:13", "triton", "decided", "ask from nereus/galene: wait (ana/doto)", re="m-0103"),
  m(106, "14:20", "carla/ione", "note", LONG),
]
ASK = m(110, "14:24", "ana/halia", "ask", "May I take the registry for 20 min, for #221 (Push the base image)?")
ANSWER = m(111, "14:24", "bruno/thoe", "wait", "I push to the registry until 14:40.", re="m-0110")
DECIDED = m(112, "14:26", "triton", "decided", "ask from ana/halia: wait (bruno/thoe)", re="m-0110")
RELEASE = m(120, "14:31", "ana/doto", "release", "The tests of #214 (Invoices export as CSV) passed.", resources=["k3d-ops"], issue="214")
TAIL = [
  m(130, "14:32", "nereus/galene", "claim", "Restarting the gateway.", resources=["k3d-ops"], minutes=5),
  m(131, "14:33", "carla/ione", "note", "#219 (Retry a failed invoice) is in the queue."),
  m(132, "14:33", "bruno/thoe", "release", "Done with the registry.", resources=["registry"]),
]
BURST = [m(200 + at, "14:35", FEW[at % 4], "note", text) for at, text in enumerate([
  "The base image is pushed.", "#221 (Push the base image): the tag is 1.4.2.", "Rebuilding billing on 1.4.2.", "The gateway takes 1.4.2 too.", "The CSV export builds on it.",
  "Done with the registry.", "billing is green on 1.4.2.", "The export is green too.", "The gateway is green.", "Done with k3d-ops."])]
DIRECT = [m(140, "14:28", "bruno/thoe", "ask", "Do you still hold k3d-ops?", to="ana/doto"), m(141, "14:28", "ana/doto", "ok", "Until 14:30, then it is yours.", re="m-0140", to="bruno/thoe")]
QUIET = [{**each, "message": {**each["message"], "at": each["message"]["at"].replace("T14", "T11")}} for each in HISTORY]
CROWD = [ASK, m(150, "14:27", "dora/speio", "note", "#230 (Dark theme for invoices) is ready for review."),
  m(151, "14:28", "edu/cymo", "claim", "The staging database, for the migration.", resources=["db-staging"], minutes=30), m(152, "14:29", "bruno/clio", "ask", "May I deploy billing to staging now?")]
MACHINE = "rooms/rooms/ops: ana may not apply rooms/peers on the whole installation. To see who may, run:\n  a command of the CLI"
DENIED = {"en": ("You may not read this room's messages.", "Ask an administrator for access."),
  "pt-BR": ("Você não pode ler as mensagens desta sala.", "Peça acesso a um administrador.")}
STATES = ["room", "denied", "live", "reading", "burst", "quiet", "empty", "paused", "ask-open", "ask-answered", "ask-decided", "claim", "direct", "long",
  "long-open", "lost", "retrying", "back", "many"]
# What the room kept, where it is not HISTORY.
KEPT = {"quiet": QUIET, "empty": [], "direct": [*HISTORY, *DIRECT], "many": [*HISTORY, *CROWD], "live": [*HISTORY, ASK, ANSWER, DECIDED], "reading": [*HISTORY, ASK, ANSWER, DECIDED, RELEASE],
  "ask-decided": [*HISTORY, ASK, ANSWER], **{state: [*HISTORY, ASK] for state in ("back", "paused", "lost", "retrying", "ask-answered")}}
# What comes then, where that is all that happens.
COMES = {"burst": BURST, "ask-open": [ASK], "ask-answered": [ANSWER], "ask-decided": [DECIDED], "claim": [RELEASE]}
MESSAGES = re.compile(r"/v1/rooms/rooms/ops/messages\?")


def last(events):
  return max([each["sequence"] for each in events if each["event"] == "message"], default=0)


class Room:
  """The opened Room, its stream, and what the page asked of the API."""

  def __init__(self, page, expect):
    self.page, self.expect, self.sent = page, expect, []
    self.screen = page.locator(rooms.SCREEN_AT)
    self.bar, self.stream, self.pill = self.screen.locator(".nk-room-bar"), self.screen.locator(".nk-room-stream"), self.screen.locator(".nk-stream-pill")
    self.act, self.said = self.bar.locator(".nk-refresh-retry"), self.bar.locator(".nk-refresh-text")
    page.on("request", lambda request: self.sent.append(request.url))

  def watch(self, events=(), agents=FEW):
    rooms.watch(self.page)
    self.page.wait_for_function("() => window.__room.control")
    self.say(here(*agents), *events, {"event": "caught-up", "sequence": last(events)})
    self.is_("live")
    self.expect(self.screen.locator(".nk-room-earlier")).to_have_attribute("aria-busy", "false")
    return self

  def is_(self, state):
    self.expect(self.bar).to_have_attribute("data-state", state)

  def say(self, *events):
    self.page.evaluate("(events) => window.__room.say(events)", list(events))
    self.still()

  def fail(self, code, message):
    """The stream's last line, of one that failed after its first."""
    self.raw(FAILURE + json.dumps({"code": code, "message": message}) + "\n")
    self.still()

  def seen(self, seen):
    """The page in sight, or behind another tab."""
    self.page.evaluate("""(state) => { Object.defineProperty(document, 'visibilityState', { configurable: true, get: () => state });
      document.dispatchEvent(new Event('visibilitychange')); }""", "visible" if seen else "hidden")
    self.still()

  def raw(self, text):
    self.page.evaluate("(text) => window.__room.raw(text)", text)

  def still(self):
    self.page.evaluate("() => new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(() => setTimeout(done, 30))))")

  def answers(self, answer):
    self.page.evaluate("(answer) => { window.__room.answer = answer; }", answer)

  def lose(self, answer="down"):
    self.answers(answer)
    self.page.evaluate("() => window.__room.cut()")
    self.is_("failed")

  def tried(self, times):
    self.page.wait_for_function("(times) => window.__room.asked.length === times", arg=times)

  def asked(self):
    return self.page.evaluate("() => window.__room.asked")

  def ids(self):
    return self.stream.locator(".nk-message").evaluate_all("(all) => all.map((each) => each.dataset.id)")

  def place(self):
    """The first line in sight, and where it is."""
    return self.stream.evaluate("""(box) => { const top = box.getBoundingClientRect().top;
      const row = [...box.querySelectorAll('[data-id]')].find((each) => each.getBoundingClientRect().bottom > top);
      return [row.dataset.id, Math.round(row.getBoundingClientRect().top - top)]; }""")

  def scroll(self, to):
    self.stream.evaluate("(box, to) => { box.scrollTop = to; }", to)
    self.still()

  def at_end(self):
    return self.stream.evaluate("(box) => box.scrollHeight - box.scrollTop - box.clientHeight < 2")

  def focused(self, what):
    return self.page.evaluate("(what) => document.activeElement.dataset[what]", what)


def opened_room(lists_page, size=PHONE, scheme="light", lang="en"):
  opened, expect = lists_page
  page, _ = rooms.opened_at(opened, size, "rooms/ops", may="get apply delete", scheme=scheme)
  page.clock.set_fixed_time(NOW)
  # The portal keeps the fetch it finds as it loads, so the stand's is there before it.
  page.add_init_script(STREAM)
  # A room that opens short of the window reads the page before its first message (#4560): there is none, unless a test says otherwise.
  page.route(MESSAGES, lambda route: route.fulfill(status=200, json={"messages": [], "previous": None}))
  page.reload()
  page.locator(f'{rooms.SCREEN_AT}[data-can-delete="known"]').wait_for()
  if lang == "pt-BR":
    rooms.in_portuguese(page)
  return Room(page, expect)


def denied_room(lists_page, size, scheme, lang):
  opened, expect = lists_page
  # On the peers first, so no Room is open before its refusal can answer.
  page, _ = rooms.opened_at(opened, size, "peers", may="apply delete", scheme=scheme)
  page.route(MESSAGES, lambda route: route.fulfill(status=403, json={"error": {"code": "Forbidden", "message": MACHINE}}))
  page.evaluate("() => { location.hash = '#/rooms/rooms/ops'; }")
  if lang == "pt-BR":
    rooms.in_portuguese(page)
  expect(page.locator(f'{rooms.SCREEN_AT} [data-panel="messages"]')).to_contain_text(DENIED[lang][0])
  return Room(page, expect)


def cut_off(room, state):
  if state == "back":
    room.lose("open")
    room.act.click()
    room.tried(2)
    room.say(here(*FEW), ANSWER, DECIDED, RELEASE, TAIL[0], {"event": "caught-up", "sequence": 130})
    return
  room.lose()
  # The third wait is the one of 5 s.
  for tries in (2, 3):
    room.act.click()
    room.tried(tries)
    room.is_("failed")
  if state == "retrying":
    room.answers("hang")
    room.act.click()
    room.is_("offline")


def in_state(lists_page, state, size, scheme="light", lang="en"):
  """The opened Room, brought to a state of the mockup as a person and a room would."""
  if state == "denied":
    return denied_room(lists_page, size, scheme, lang)
  room = opened_room(lists_page, size, scheme, lang)
  if state == "room":
    return room
  room.watch(KEPT.get(state, HISTORY), MANY if state == "many" else FEW)
  if state == "live":
    room.say(p("ana/halia", "ready"), RELEASE)
  elif state == "reading":
    room.scroll(230)
    room.say(*TAIL)
  elif state in COMES:
    room.say(*COMES[state])
  elif state == "long-open":
    # On a wide pane the text has fewer than eight lines, and no button.
    for more in room.stream.locator(".nk-message-more:visible").all():
      more.click()
  elif state == "paused":
    room.act.click()
    room.say(ANSWER, DECIDED, RELEASE, TAIL[0])
  elif state in ("lost", "retrying", "back"):
    cut_off(room, state)
  room.still()
  return room


# What the bar says in each state, in English, where it is not Live alone, and how many asks wait.
SAID = {"paused": "Paused 4 messages wait.", "lost": "Reconnecting Trying again in 5 s.", "retrying": "Reconnecting Trying now.", "back": "Live Back. 4 messages filled in."}
WAITS = {"paused": 1, "ask-open": 1, "lost": 1, "retrying": 1, "many": 2}
# The text of the view made larger, as a person's own setting does.
GROW = pieces.GROW.replace(".nds-demo, .nds-demo *", ".nk-room-live, .nk-room-live *, .nk-room-card *")
# Whatever is cut or passes its place, one line each.
FAULTS = """() => {
  const faults = [], said = (node) => `${node.className} "${node.textContent.trim().slice(0, 40)}"`;
  const pane = document.querySelector('nereus-reef-screen:not([hidden]) .nk-pane-item').getBoundingClientRect();
  if (document.documentElement.scrollWidth > innerWidth) faults.push('the page scrolls sideways');
  for (const node of document.querySelectorAll('.nk-room-live *, .nk-room-card *')) {
    const box = node.getBoundingClientRect();
    // In the whole window (#4485) a phone hides the word Live from the eye alone: the dot says it.
    if (!box.width || node.closest('svg, .nk-stream-news') || (node.closest('.nk-refresh-text') && node.closest('.nk-refresh-text').offsetWidth < 2)) continue;
    if (box.right > pane.right + 1 || box.left < pane.left - 1) faults.push(`passes the pane: ${said(node)}`);
    // The mark's own button (#4485) reaches past its box on purpose, for a finger.
    if (node.matches('button:not(.nk-message-agent), .nk-refresh-text, .nk-message-kind, .nk-message-time, .nk-state-chip, .nk-agent-name, .nk-room-agent, .nk-stream-words')
      && getComputedStyle(node).display !== 'inline' && node.scrollWidth > node.clientWidth + 1) faults.push(`cut: ${said(node)}`);
    if (node.matches('.nk-room-bar button, .nk-stream-wait, .nk-stream-pill') && (box.height < 43.5 || box.width < 43.5)) faults.push(`a small target: ${said(node)}`);
  }
  return faults;
}"""


def whole(page, where, wait=5000):
  """Nothing is cut, once the pieces measured themselves again; what is, by name, when it stays so."""
  try:
    page.wait_for_function(f"() => ({FAULTS})().length === 0", timeout=wait)
  except Exception as late:
    raise AssertionError(f"{where}: {page.evaluate(FAULTS)}") from late


@pytest.mark.parametrize("lang", ["en", "pt-BR"])
@pytest.mark.parametrize("size", [(360, 740), *SIZES])
@pytest.mark.parametrize("state", STATES)
def test_each_state_of_the_mockup_is_drawn_whole(lists_page, state, size, lang):
  room = in_state(lists_page, state, size, lang=lang)
  page, expect = room.page, room.expect
  card = room.screen.locator('[data-panel="messages"]')
  if state in ("room", "denied"):
    # The panels beside the open one are out of sight, so what the tab says is measured in it.
    room.screen.locator(".nk-itab-list").get_by_role("tab", name=re.compile("^(Messages|Mensagens)")).click()
    expect(card).not_to_have_attribute("inert", "")
  if state == "denied":
    expect(card).to_have_text(" ".join(DENIED[lang]))
    expect(room.page.locator(rooms.WATCH)).to_have_count(0)
  elif lang == "en" and state == "room":
    expect(card).to_contain_text("Watch live shows each message as it arrives.")
    expect(room.screen.locator('[data-panel="overview"]')).to_contain_text("2 agents here now")
  elif lang == "en":
    expect(room.said).to_have_text(SAID.get(state, "Live"))
    waits = room.screen.locator(".nk-stream-wait:visible")
    expect(waits).to_have_text([re.compile(rf"^{WAITS[state]} asks? waits? for an answer")] if state in WAITS else [])
    if state == "reading":
      expect(room.pill).to_have_text("3 new messages")
    if state == "empty":
      expect(room.stream.locator(".nk-empty-title")).to_have_text("No message yet")
  for scale in (1, 1.3):
    if scale != 1:
      page.evaluate(GROW, scale)
    # Lost, the bar tries again after 5 s and drops its button for a moment: a wait as long as that would pass on a cut word.
    whole(page, f"{state} at {scale}", 1500 if state == "lost" else 5000)
  if os.environ.get("NEREUS_SHOTS"):
    page.screenshot(path=str(pathlib.Path(os.environ["NEREUS_SHOTS"]) / f"live-{state}-{size[0]}-{lang}.png"))


@pytest.mark.parametrize("lang", ["en", "pt-BR"])
@pytest.mark.parametrize("size", [(360, 740), PHONE])
@pytest.mark.parametrize("state", ["live", "paused", "lost", "retrying", "back", "many"])
def test_the_bar_is_whole_in_a_wider_font_and_larger_letters(lists_page, state, size, lang):
  """Room to spare, with letters 0.11em apart. Measured at 16.9 px: "Reconectando" is 119.8 px in Noto Sans, 134.8 in DejaVu Sans
  and 142.1 in Noto Sans spaced so; "Tentar agora" is 108.2, 121.3 and 130.5."""
  page = in_state(lists_page, state, size, lang=lang).page
  page.evaluate(GROW, 1.3)
  page.evaluate("() => { for (const node of document.querySelectorAll('.nk-room-bar, .nk-room-bar *')) node.style.letterSpacing = '0.11em'; }")
  # What the bar redraws, its countdown, takes the letters from its parent.
  whole(page, f"{state} in a wider font", 1500)


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("size", [PHONE, DESKTOP])
@pytest.mark.parametrize("state", STATES)
def test_each_state_matches_its_baseline(lists_page, state, size, scheme):
  room = in_state(lists_page, state, size, scheme)
  # The picture is of the room at rest: what is new shows it for a moment. Those three say something for a few seconds only.
  room.page.mouse.move(0, 0)
  room.page.evaluate("() => document.activeElement.blur()")
  if state not in ("lost", "retrying", "back"):
    room.page.wait_for_timeout(1800)
  baseline.matches(room.page, lists.name_of(f"reef-rooms-live-{state}", size, scheme))


def test_twenty_messages_arrive_while_the_reader_is_up_and_the_first_line_in_sight_does_not_move(lists_page):
  room = opened_room(lists_page).watch([*HISTORY, ASK, ANSWER, DECIDED])
  room.scroll(200)
  was = room.place()
  for at in range(20):
    room.say(m(300 + at, "14:35", "bruno/thoe", "note", f"Message {at}. " + "It has a few lines. " * (at % 5)))
    assert room.place() == was
  room.expect(room.pill).to_have_text("20 new messages")
  # An answer under the very ask that is read.
  room.say(m(330, "14:35", "carla/ione", "ok", "Fine by me.", re="m-0103"), m(331, "14:35", "carla/ione", "note", "The last one."))
  assert room.place() == was
  room.pill.click()
  room.still()
  assert room.at_end()
  room.expect(room.pill).to_be_hidden()
  room.say(m(340, "14:35", "bruno/thoe", "note", "It follows again."))
  assert room.at_end()


def test_what_grows_over_the_reader_moves_no_line_in_sight(lists_page):
  """The answers of an ask that was scrolled past stand on it, over the first line in sight."""
  room = opened_room(lists_page).watch([ASK, *[note(150 + at) for at in range(30)]])
  room.scroll(700)
  was, height = room.place(), room.stream.evaluate("(box) => box.scrollHeight")
  assert was[0] != "m-0110"
  for at in range(5):
    room.say(m(300 + at, "14:35", "bruno/thoe", "note", f"Answer {at}. " + "It has a few lines. " * 6, re="m-0110"))
    assert abs(room.place()[1] - was[1]) <= 1 and room.place()[0] == was[0]
  room.page.wait_for_function("(least) => document.querySelector('.nk-room-stream').scrollHeight > least", arg=height + 200)


def test_a_text_opened_whole_at_the_end_is_read_in_place_when_the_next_message_comes(lists_page):
  room = opened_room(lists_page).watch([*HISTORY[:-1], m(106, "14:20", "carla/ione", "note", LONG * 3)])
  assert room.at_end()
  room.stream.locator(".nk-message-more:visible").click()
  room.still()
  assert not room.at_end()
  was = room.place()
  room.say(note(130))
  room.expect(room.pill).to_have_text("1 new message")
  assert room.place() == was


def test_who_comes_is_told_by_when_it_was_heard_and_makes_no_day(lists_page):
  room = opened_room(lists_page, DESKTOP).watch(HISTORY)
  days = room.stream.locator("[data-day]")
  room.expect(days).to_have_count(1)
  room.say({"event": "peer", "agent": "ana/halia", "phase": "ready", "since": "2026-12-20T09:07:00Z"}, note(130))
  line = room.stream.locator('time[datetime^="2026-12-26T14:35"]')
  room.expect(line).to_have_count(1)
  room.expect(days).to_have_count(1)
  room.expect(room.screen.locator(".nk-room-agents > li")).to_have_count(5)
  # Who left is here no more, so it is in no list of who is.
  room.say(p("ana/halia", "away"), p("bruno/thoe", "away"))
  room.expect(room.screen.locator(".nk-room-agents > li")).to_have_count(3)


def test_a_line_and_the_heading_after_it_stand_apart(lists_page):
  room = opened_room(lists_page, DESKTOP).watch(HISTORY[:2])
  none = room.screen.locator(".nk-room-none")
  room.expect(none).to_be_visible()
  room.page.wait_for_function("""() => { const line = document.querySelector('.nk-room-none');
    return line.nextElementSibling.getBoundingClientRect().top - line.getBoundingClientRect().bottom >= 16; }""")


def test_a_room_whose_log_was_made_anew_starts_again_and_says_the_gap(lists_page):
  room = opened_room(lists_page).watch([note(at) for at in range(480, 501)])
  room.lose("open")
  room.tried(2)
  assert room.asked()[-1] == "after=500"
  room.say(here(*FEW), *[note(at) for at in range(1, 5)], {"event": "caught-up", "sequence": 4, "gap": True})
  assert room.ids() == ["m-0001", "m-0002", "m-0003", "m-0004"]
  room.expect(room.stream.locator(".nk-room-gap")).to_be_visible()
  room.say(note(5))
  assert room.ids()[-1] == "m-0005"


def test_at_the_end_it_follows_and_an_answer_further_up_says_above(lists_page):
  room = opened_room(lists_page).watch([ASK, *[note(150 + at) for at in range(20)]])
  assert room.at_end()
  room.say(m(180, "14:34", "bruno/thoe", "wait", "I push until 14:40.", re="m-0110"))
  room.expect(room.pill).to_have_text("1 new answer above")
  assert room.at_end()
  room.pill.click()
  assert room.focused("id") == "m-0180"
  # Seen, it is no longer new.
  room.expect(room.pill).to_be_hidden()


def test_messages_flown_past_are_seen_and_only_an_answer_that_came_above_says_above(lists_page):
  room = opened_room(lists_page).watch([ASK, *[note(150 + at) for at in range(30)]])
  room.scroll(900)
  room.say(*[note(200 + at) for at in range(60)])
  room.expect(room.pill).to_have_text("60 new messages")
  room.say(m(300, "14:34", "bruno/thoe", "wait", "I push until 14:40.", re="m-0110"))
  room.expect(room.pill).to_have_text("61 new messages")
  room.scroll(10 ** 6)
  room.expect(room.pill).to_have_text("1 new answer above")
  room.pill.click()
  assert room.focused("id") == "m-0300"


def test_a_cut_in_the_middle_of_a_burst_loses_none_and_repeats_none(lists_page):
  room = opened_room(lists_page).watch(HISTORY)
  room.say(*BURST[:4])
  room.raw('{"event": "message", "sequence": 204, "mess')
  room.lose("open")
  room.expect(room.screen.locator(".nk-stream-news")).to_have_text("Connection lost. Reconnecting.")
  room.tried(2)
  assert room.asked() == ["since=30m", "after=203"]
  # One it gave already comes again, as no API should.
  room.say(here(*FEW), *BURST[3:], {"event": "caught-up", "sequence": 209})
  room.expect(room.said).to_have_text("Live Back. 6 messages filled in.")
  room.expect(room.stream.locator(".nk-stream-divider").last).to_have_text("Came while it was away")
  assert room.ids() == [each["message"]["id"] for each in [*HISTORY, *BURST]]


def test_messages_the_room_no_longer_keeps_are_said_to_be_missing(lists_page):
  room = opened_room(lists_page).watch(HISTORY)
  room.lose("open")
  room.tried(2)
  room.say(here(*FEW), *BURST[:2], {"event": "caught-up", "sequence": 201, "gap": True})
  room.expect(room.stream.locator(".nk-room-gap")).to_have_text("Some messages are missing here: the room no longer keeps them.")
  around = room.stream.locator(".nk-messages > [data-id], .nk-messages > li:has([data-id])").evaluate_all("(all) => all.map((each) => each.dataset.id || each.querySelector('[data-id]').dataset.id)")
  assert around[-2:] == ["m-0200", "m-0201"] and around[-4] == "m-0106"


def test_nothing_is_asked_but_the_stream_while_nothing_happens_and_while_messages_arrive(lists_page):
  room = opened_room(lists_page)
  # How the asks stand is read once with what the room kept (#4485), and again only after a message that may change one.
  with room.page.expect_request(re.compile(r"/rooms/ops/asks$")):
    room.watch(HISTORY)
  room.sent.clear()
  room.say(*BURST)
  room.say({"event": "beat"})
  room.page.wait_for_timeout(4000)
  assert room.sent == [] and room.asked() == ["since=30m"]


@pytest.mark.parametrize("lang", ["en", "pt-BR"])
def test_a_right_taken_away_is_said_in_a_person_s_words_shows_no_message_and_is_not_tried_again(lists_page, lang):
  room = opened_room(lists_page, lang=lang).watch(HISTORY)
  room.fail("Forbidden", MACHINE)
  empty = room.stream.locator(".nk-empty")
  room.expect(empty.locator(".nk-empty-title")).to_have_text(DENIED[lang][0])
  room.expect(empty.locator(".nk-empty-text")).to_have_text(DENIED[lang][1])
  room.expect(room.said).to_have_text({"en": "Stopped", "pt-BR": "Parou"}[lang])
  room.expect(room.act).to_be_hidden()
  assert room.ids() == []
  room.page.wait_for_timeout(1500)
  assert len(room.asked()) == 1


def test_a_room_that_is_no_more_stops_and_is_not_tried_again(lists_page):
  room = opened_room(lists_page).watch(HISTORY)
  room.fail("NotFound", "rooms/rooms/ops: no such room.")
  room.expect(room.said).to_have_text("Stopped")
  room.expect(room.stream.locator(".nk-empty-text")).not_to_contain_text("rooms/rooms")
  room.page.wait_for_timeout(1500)
  assert room.ids() == [] and len(room.asked()) == 1


def test_a_right_taken_away_while_the_page_was_out_of_sight_draws_none_of_what_it_held(lists_page):
  room = opened_room(lists_page).watch(HISTORY)
  room.seen(False)
  room.say(*BURST)
  room.fail("Forbidden", MACHINE)
  room.seen(True)
  room.expect(room.stream.locator(".nk-empty-title")).to_have_text(DENIED["en"][0])
  assert room.ids() == []


def test_a_sign_in_that_ended_offers_another_and_keeps_what_was_read(lists_page):
  room = opened_room(lists_page).watch(HISTORY)
  room.page.evaluate("() => { window.__signin = 0; document.addEventListener('nereus-signin', (event) => { event.stopImmediatePropagation(); window.__signin += 1; }, true); }")
  room.lose({"status": 401, "code": "Unauthorized", "message": "invalid token"})
  room.expect(room.said).to_have_text("Stopped Your sign-in ended.")
  assert len(room.ids()) == len(HISTORY)
  room.expect(room.act).to_have_text("Sign in again")
  room.act.click()
  room.page.wait_for_function("() => window.__signin === 1")


def test_a_text_with_markup_is_text(lists_page):
  room = opened_room(lists_page).watch([m(1, "14:30", "ana/<i>doto", "note", "<img src=x onerror=alert(1)> <b>bold</b>", to="<u>x</u>")])
  room.expect(room.stream.locator(".nk-message-text")).to_have_text("<img src=x onerror=alert(1)> <b>bold</b>")
  room.expect(room.stream.locator("img, .nk-message-text b, i, u")).to_have_count(0)


def test_a_screen_reader_hears_a_count_never_the_messages(lists_page):
  room = opened_room(lists_page).watch(HISTORY)
  heard = room.screen.locator(".nk-stream-news")
  room.expect(heard).to_have_text("")
  room.say(ASK, *BURST[:2])
  room.expect(heard).to_have_text("3 new messages in ops. 1 of them asks for an answer.")
  # The search has a count of its own, out of the page while it is closed.
  room.expect(room.screen.locator(".nk-room-live :is([aria-live], [role=status], [role=log], [role=feed]):visible")).to_have_count(1)


def test_what_waits_leads_to_the_ask(lists_page):
  room = opened_room(lists_page).watch([ASK, *[note(150 + at) for at in range(30)]])
  room.screen.locator(".nk-stream-wait:visible").click()
  assert room.focused("id") == "m-0110" and room.place()[0] == "m-0110"


def test_a_room_that_grew_for_hours_draws_two_hundred_and_gives_the_older_ones_back(lists_page):
  """200 drawn at most, whatever the reader does; up to the first one, those let go are asked of the API again, page by page."""
  room = opened_room(lists_page)
  asked = answers_older(room, 3000)
  room.watch([note(at) for at in range(1001, 1101)])
  for start in range(1101, 3001, 300):
    room.say(*[note(at) for at in range(start, min(start + 300, 3001))])
  assert room.at_end() and len(room.ids()) == 200 and room.ids()[-1] == "m-3000"
  seen = set(room.ids())
  for _ in range(100):
    first = room.ids()[0]
    if "m-1001" in seen:
      break
    room.scroll(100)
    room.page.wait_for_function("(first) => document.querySelector('.nk-room-stream .nk-message').dataset.id !== first", arg=first)
    assert len(room.ids()) <= 200
    seen.update(room.ids())
  assert {f"m-{at}" for at in range(1001, 3001)} <= seen
  assert asked and min(asked) > 1001
  # What was sent before the page was opened waits for a touch.
  room.expect(room.screen.locator(".nk-room-earlier")).to_be_visible()
  was = room.place()
  room.say(note(3001))
  assert room.place() == was
  room.pill.click()
  room.still()
  assert room.ids()[-1] == "m-3001" and room.at_end() and len(room.ids()) == 200


def answers_older(room, last, kept=1):
  """The API's page of messages, after a sequence or before one, of a room that keeps those from kept to last."""
  asked = []

  def page_of(route):
    before = re.search(r"before=(\d+)&limit=(\d+)", route.request.url)
    if before:
      end, limit = map(int, before.groups())
      asked.append(end)
      start = max(kept, min(end, last + 1) - limit)
      route.fulfill(status=200, json={"messages": [note(at)["message"] for at in range(start, min(end, last + 1))], "previous": start if start > kept else None})
      return
    after = int(re.search(r"after=(\d+)", route.request.url).group(1))
    asked.append(after)
    start = max(after + 1, kept)
    route.fulfill(status=200, json={"messages": [note(at)["message"] for at in range(start, min(start + 200, last + 1))], "next": min(start + 199, last)})
  room.page.route(MESSAGES, page_of)
  return asked


def test_a_reader_who_stays_up_for_hours_comes_down_through_every_message(lists_page):
  """What waits under the reader has a bound; what passed it is asked of the API again on the way down, in order and none twice."""
  room = opened_room(lists_page)
  asked = answers_older(room, 2500)
  room.watch([note(at) for at in range(1, 31)])
  room.scroll(300)
  was = room.place()
  for start in range(31, 2501, 494):
    room.say(*[note(at) for at in range(start, start + 494)])
  assert room.place() == was and asked == []
  room.expect(room.pill).to_have_text("2470 new messages")
  seen = set(room.ids())
  for _ in range(100):
    ids = room.ids()
    assert len(ids) <= 200 and ids == sorted(ids) and len(set(ids)) == len(ids)
    if ids[-1] == "m-2500":
      break
    room.scroll(10 ** 6)
    room.page.wait_for_function("(last) => [...document.querySelectorAll('.nk-room-stream .nk-message')].at(-1).dataset.id !== last", arg=ids[-1])
    seen.update(room.ids())
  assert len(seen) == 2500 and asked


def test_what_is_drawn_under_the_reader_on_the_way_down_moves_no_line_in_sight(lists_page):
  """The oldest drawn leave over the reader as more is drawn under: held first, then asked of the API again."""
  room = opened_room(lists_page)
  asked = answers_older(room, 2500)
  room.watch([note(at) for at in range(1, 31)])
  room.scroll(300)
  for start in range(31, 2501, 494):
    room.say(*[note(at) for at in range(start, start + 494)])
  for _ in range(8):
    last = room.ids()[-1]
    # Where the reader is before the page hears of the scroll.
    was = room.stream.evaluate("""(box) => { box.scrollTop = box.scrollHeight - box.clientHeight - 300; const top = box.getBoundingClientRect().top;
      const row = [...box.querySelectorAll('[data-id]')].find((each) => each.getBoundingClientRect().bottom > top);
      return [row.dataset.id, Math.round(row.getBoundingClientRect().top - top)]; }""")
    room.page.wait_for_function("(last) => [...document.querySelectorAll('.nk-room-stream .nk-message')].at(-1).dataset.id !== last", arg=last)
    now = room.place()
    assert now[0] == was[0] and abs(now[1] - was[1]) <= 1
  assert asked


def test_messages_kept_no_longer_when_the_reader_comes_down_are_said_to_be_missing(lists_page):
  room = opened_room(lists_page)
  answers_older(room, 5000, kept=3951)
  room.watch([note(at) for at in range(1, 31)])
  room.scroll(300)
  for start in range(31, 5001, 497):
    room.say(*[note(at) for at in range(start, min(start + 497, 5001))])
  room.expect(room.pill).to_have_text("4970 new messages")
  gap = room.stream.locator(".nk-room-gap")
  for _ in range(20):
    room.scroll(10 ** 6)
    if gap.count() and room.ids()[-1] > "m-3951":
      break
  room.expect(gap).to_have_count(1)
  ids = room.ids()
  assert ids[ids.index("m-3951") - 1] == "m-0200"
  for _ in range(60):
    if room.ids()[-1] == "m-5000":
      break
    room.scroll(10 ** 6)
  assert room.ids()[-1] == "m-5000"
  room.scroll(10 ** 6)
  # What is missing waits for nobody, and what was flown past is seen.
  room.scroll(10 ** 6)
  room.expect(room.pill).to_be_hidden()


def test_leaving_while_the_way_to_an_ask_is_read_breaks_nothing(lists_page):
  room = opened_room(lists_page)
  broke, waits = [], []
  room.page.on("pageerror", lambda error: broke.append(str(error)))
  room.watch([ASK])
  room.page.route(MESSAGES, lambda route: waits.append(route))
  for start in range(1001, 2501, 500):
    room.say(*[note(at) for at in range(start, start + 500)])
  room.screen.locator(".nk-stream-wait:visible").click()
  room.page.wait_for_timeout(300)
  assert len(waits) == 1
  room.page.locator("#app-back").click()
  room.expect(room.screen.locator(".nk-room-live")).to_have_count(0)
  waits[0].fulfill(status=200, json={"messages": [], "next": 0})
  room.page.wait_for_timeout(300)
  assert broke == []


def test_older_messages_that_were_not_read_wait_for_a_touch(lists_page):
  room = opened_room(lists_page)
  room.page.route(MESSAGES, lambda route: route.fulfill(status=503, json={"error": {"code": "Unavailable", "message": "no"}}))
  room.watch([note(at) for at in range(1, 101)])
  for start in range(101, 1601, 500):
    room.say(*[note(at) for at in range(start, start + 500)])

  def tries():
    return len([each for each in room.sent if "/messages?" in each])
  for _ in range(25):
    room.scroll(1)
    room.scroll(0)
  assert tries() == 1
  earlier = room.screen.locator(".nk-room-earlier")
  room.expect(earlier).to_have_text("Earlier messages")
  earlier.click()
  room.page.wait_for_timeout(300)
  assert tries() == 2
  room.expect(room.screen.locator(".nk-room-unread")).to_have_text("The earlier messages were not read.")


@pytest.mark.parametrize("size", [PHONE, DESKTOP])
def test_leaving_live_gives_the_room_back_and_closes_the_stream(lists_page, size):
  room = opened_room(lists_page, size).watch(HISTORY)
  page, expect = room.page, room.expect
  expect(room.screen.locator(".nk-itab-pairs")).to_be_hidden()
  if size == PHONE:
    expect(page.locator("#reef-tabs")).to_be_hidden()
    page.locator("#app-back").click()
  else:
    room.bar.get_by_role("button", name="Leave Live").click()
  expect(room.screen.locator(".nk-itab-pairs")).to_be_visible()
  expect(room.screen.locator(".nk-room-live")).to_have_count(0)
  assert room.focused("act") == "live"
  page.wait_for_timeout(1500)
  assert len(room.asked()) == 1
  page.wait_for_function("() => window.__room.closed === 1")
  # Another screen ends it too.
  rooms.watch(room.page)
  expect(room.screen.locator(".nk-room-live")).to_have_count(1)
  page.evaluate("() => { location.hash = '#/status'; }")
  expect(page.locator(".nk-room-live")).to_have_count(0)
  page.wait_for_function("() => window.__room.closed === 2")


def test_the_words_change_with_the_language_and_the_place_stays(lists_page):
  room = opened_room(lists_page).watch([*HISTORY, ASK, ANSWER, DECIDED])
  room.scroll(200)
  was = room.place()
  rooms.in_portuguese(room.page)
  room.expect(room.said).to_have_text("Ao vivo")
  now = room.place()
  assert now[0] == was[0] and abs(now[1] - was[1]) <= 1
  assert len(room.asked()) == 1
