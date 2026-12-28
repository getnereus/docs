"""A live room's agents, its messages whole and its filter in the real portal (#4485; the mockups docs/specs/portal-pattern/rooms-live.html and, of its agents, room-agents.html, #4670), drawn by
static/room-sheet.js on the scripted stream of test_reef_rooms_live_browser.py and on the API's facts (GET .../agents, /asks and /messages/{id}, #4482 and #4483):
each state at 390 x 844, 412 x 640 and 1440 x 900, light and dark, in English and pt-BR; the way between a message and an agent; where the focus and the reader's
place go; what is not known, not told and not read; and the phone's back. What the page holds is held by controllers/nereus-portal/test_room_log.mjs.
NEREUS_UPDATE_BASELINES=1 writes the baselines again (docs/agent/decks.md); NEREUS_SHOTS=<folder> keeps a picture of each state.
Skips when there is no browser."""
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


live = load("reef_rooms_live_browser", HERE / "test_reef_rooms_live_browser.py")
lists_page, baseline, lists = live.lists_page, live.baseline, live.lists
PHONE, DESKTOP, SIZES = live.PHONE, live.DESKTOP, live.SIZES
HISTORY, ASK, ANSWER, DECIDED, RELEASE, TAIL, BURST = live.HISTORY, live.ASK, live.ANSWER, live.DECIDED, live.RELEASE, live.TAIL, live.BURST
DAY, m, p, note = live.DAY, live.m, live.p, live.note
UNREAD = m(140, "14:28", "bruno/thoe", "ask", "Do you still hold k3d-ops?", to="ana/doto")


def at(time):
  return f"{DAY}T{time}:00Z" if time else None


def agent(ref, since, heard, started=None, tool="claude", read=None, looked=None, phase="ready", holds=(), **more):
  """One of GET .../agents; started None leaves the field out, as the API does for who may not know it."""
  return {"agent": ref, "owner": ref.split("/")[0], "tool": tool, "phase": phase, "since": at(since), "heard": at(heard), **({} if started is None else {"startedBy": started}),
    "read": {"at": at(read), "looked": at(looked)} if looked else None, "holds": list(holds), **more}


AGENTS = [
  agent("ana/doto", "13:40", "14:34", "ana", read="14:24", looked="14:31"), agent("ana/halia", "14:22", "14:35", "ana", "codex", "14:24", "14:30"),
  agent("bruno/clio", "13:10", "14:34", read="14:24", looked="14:29"), agent("bruno/thoe", "13:55", "14:35", read="14:24", looked="14:34"),
  agent("carla/ione", "13:21", "14:34", tool="codex", read="14:13", looked="14:20"), agent("carla/nesaea", "13:32", "14:33", read="14:20", looked="14:26"),
  agent("dora/speio", "14:00", "14:35", read="14:24", looked="14:27"), agent("dora/thalia", "14:34", "14:35", tool="codex", phase="arriving"),
  agent("edu/cymo", "11:40", "14:34", read="14:24", looked="14:28"), agent("edu/eione", "12:13", "14:33", read="14:13", looked="14:19"),
  agent("nereus/galene", "12:40", "14:34", read="14:20", looked="14:33"), agent("nereus/pherusa", "14:29", "14:28", read="14:11", looked="14:26", phase="away")]
UNKNOWN = [{**each, "heard": None, "startedBy": None, "read": None} if each["agent"] == "nereus/galene" else each for each in AGENTS]


def fact(event, state, **more):
  """One of GET .../asks, of an ask the stream gave."""
  message = event["message"]
  hour, minute = message["at"][11:16].split(":")
  return {**{key: message[key] for key in ("id", "from", "to", "at")}, "deadline": at(f"{hour}:{int(minute) + 2:02}"), "state": state, **more}


OLD = fact(HISTORY[2], "decided", outcome="wait")
FULL = [*HISTORY, p("ana/halia", "ready"), ASK, ANSWER, DECIDED, RELEASE, *TAIL]
# state: what the room kept, what the API says of its asks, and what is opened.
STATES = {
  "agents": (FULL, [OLD, fact(ASK, "decided", outcome="wait")], "agents"),
  "agents-recent": (FULL, [OLD, fact(ASK, "decided", outcome="wait")], "agents"),
  "agents-ticked": (FULL, [OLD, fact(ASK, "decided", outcome="wait")], "agents"),
  "agent": (FULL, [OLD, fact(ASK, "decided", outcome="wait")], "agent:ana/doto"),
  "agent-unknown": (FULL, [OLD, fact(ASK, "decided", outcome="wait")], "agent:nereus/galene"),
  "filter": (FULL, [OLD, fact(ASK, "decided", outcome="wait")], ""),
  "filter-quiet": (FULL, [OLD, fact(ASK, "decided", outcome="wait")], ""),
  "msg-ask": ([*HISTORY, ASK, ANSWER, DECIDED], [OLD, fact(ASK, "decided", outcome="wait")], "m-0110"),
  "msg-ask-none": ([*HISTORY, ASK], [OLD, fact(ASK, "open")], "m-0110"),
  "msg-answer": ([*HISTORY, ASK], [OLD, fact(ASK, "open")], "m-0110"),
  "msg-claim": ([*HISTORY, ASK, ANSWER, RELEASE], [OLD, fact(ASK, "answered")], "m-0101"),
  "msg-direct-read": ([*HISTORY, UNREAD], [OLD, fact(UNREAD, "open", receipt="read")], "m-0140"),
  "msg-direct-unread": ([*HISTORY, UNREAD], [OLD, fact(UNREAD, "open", receipt="unread")], "m-0140"),
  "msg-note": ([*HISTORY, ASK], [OLD, fact(ASK, "open")], "m-0106"),
}


class Facts:
  """The API's facts of the room: the agents, how each ask stands, and one message with what answers it, of all the stream said. A test changes them;
  `fails` answers a part with a status instead, and `hold` keeps the reads of one waiting until `let` answers them, as things stood when each was asked."""

  def __init__(self, page):
    self.agents, self.asks, self.fails, self.kept, self.asked, self.more, self.held = AGENTS, [], {}, [], [], False, {}
    page.route(re.compile(r"/v1/rooms/rooms/ops/(agents|asks|messages/[^/?]+)$"), self.answer)

  def answer(self, route):
    what = route.request.url.split("/ops/")[1]
    self.asked.append(what)
    if what in self.held:
      self.held[what].append((route, self.agents))
      return
    status = self.fails.get(what.split("/")[0])
    if status:
      route.fulfill(status=status, json={"error": {"code": {403: "Forbidden", 404: "NoMessage"}.get(status, "Unavailable"), "message": live.MACHINE}})
    elif "/" not in what:
      route.fulfill(status=200, json={"items": self.agents if what == "agents" else self.asks})
    else:
      self.one(route, what.split("/")[1])

  def hold(self, what):
    self.held[what] = []

  def let(self, what):
    for route, agents in self.held.pop(what):
      if what == "agents":
        route.fulfill(status=200, json={"items": agents})
      else:
        self.one(route, what.split("/")[1])

  def one(self, route, id):
    all_ = {each["message"]["id"]: each["message"] for each in self.kept if each["event"] == "message"}
    if id not in all_:
      route.fulfill(status=404, json={"error": {"code": "NoMessage", "message": live.MACHINE}})
      return
    answers = [each for each in all_.values() if each["re"] == id]
    route.fulfill(status=200, json={"message": all_[id], "answers": answers, "answered": all_.get(all_[id]["re"]), **({"more": True} if self.more else {})})


class Sheet:
  """A live room, its facts and the sheet over it."""

  def __init__(self, lists_page, kept=FULL, asks=(), size=PHONE, scheme="light", lang="en", agents=AGENTS):
    self.room = live.opened_room(lists_page, size, scheme, lang)
    self.page, self.expect, self.screen = self.room.page, self.room.expect, self.room.screen
    self.facts = Facts(self.page)
    self.facts.agents, self.facts.asks, self.facts.kept = agents, list(asks), [each for each in kept]
    self.box = self.page.locator("dialog.nk-room-sheet")
    self.head, self.body, self.foot = self.box.locator(".nk-sheet-title"), self.box.locator(".nk-sheet-body"), self.box.locator(".nk-sheet-actions .nk-button")
    self.filter = self.screen.locator(".nk-stream-filter")
    with self.page.expect_response(re.compile(r"/ops/asks$")):
      self.room.watch([each for each in kept], [each["agent"] for each in agents if each["phase"] != "away"] if len(agents) > 4 else live.FEW)
    self.room.still()

  def say(self, *events):
    self.facts.kept += [each for each in events if each["event"] == "message"]
    self.room.say(*events)

  def open(self, what):
    if what == "agents":
      self.screen.locator(".nk-room-marks:visible").click()
    elif what.startswith("agent:"):
      self.screen.locator(f'.nk-message[data-kind]:has(> .nk-message-head [class="nk-agent-name"]:text-is("{what.split("/")[1]}")) > .nk-message-face .nk-message-agent').last.click()
    else:
      self.screen.locator(f'.nk-room-stream .nk-message[data-id="{what}"] > .nk-message-head').click()
    self.expect(self.box).to_be_visible()
    self.read()
    return self

  def read(self):
    self.expect(self.body).not_to_contain_text(re.compile(r"Reading\.|Lendo\."))
    self.room.still()

  def key(self, key):
    return self.box.locator(f'[data-key="{key}"]')

  def value(self, label):
    return self.body.locator(f'.nk-fact:has(.nk-fact-label:text-is("{label}")) .nk-fact-value')

  def line(self, label):
    return self.body.locator(f'.nk-fact:has(.nk-fact-label:text-is("{label}")) .nk-fact-line')

  def focused(self):
    return self.page.evaluate("() => document.activeElement.dataset.key || document.activeElement.className")

  def closed(self):
    self.expect(self.box).to_have_count(0)


def in_state(lists_page, state, size, scheme="light", lang="en"):
  kept, asks, opens = STATES[state]
  sheet = Sheet(lists_page, kept, asks, size, scheme, lang, UNKNOWN if state == "agent-unknown" else AGENTS)
  if opens == "agents" and size == DESKTOP:
    # Where the pane has room for who is here, the way to all of them is from one.
    sheet.screen.locator(".nk-room-agents button").first.click()
    sheet.key("back").click()
    sheet.read()
  elif opens:
    sheet.open(opens)
  if state in ("agents-recent", "agents-ticked"):
    sheet.key("list recent").click()
  if state == "agents-ticked":
    # One that left is ticked, and stays listed, in its own group, on the other list.
    sheet.key("pick nereus/pherusa").click()
    sheet.key("pick ana/doto").click()
    sheet.key("list here").click()
  if state == "msg-answer":
    sheet.facts.asks = [OLD, fact(ASK, "answered")]
    with sheet.page.expect_response(re.compile(r"/ops/asks$")):
      sheet.say(ANSWER)
    sheet.room.still()
  if state.startswith("filter"):
    choose(sheet, size, "ana/doto", "ana/halia")
    if state == "filter-quiet":
      sheet.say(*[note(300 + at_) for at_ in range(3)])
  return sheet


def choose(sheet, size, *refs):
  if size == DESKTOP:
    sheet.screen.locator(".nk-room-agents button").first.click()
    sheet.key("back").click()
  else:
    sheet.open("agents")
  for ref in refs:
    sheet.key(f"pick {ref}").click()
  sheet.key("close").click()
  sheet.closed()


GROW = live.pieces.GROW.replace(".nds-demo, .nds-demo *", ".nk-room-sheet, .nk-room-sheet *, .nk-stream-filter, .nk-stream-filter *")
FAULTS = """() => {
  const faults = [], said = (node) => `${node.className} "${node.textContent.trim().slice(0, 40)}"`;
  for (const root of document.querySelectorAll('dialog.nk-room-sheet, .nk-stream-filter')) {
    const pane = root.getBoundingClientRect();
    for (const node of root.querySelectorAll('*')) {
      const box = node.getBoundingClientRect();
      if (!box.width || node.closest('svg')) continue;
      if (box.right > pane.right + 1 || box.left < pane.left - 1) faults.push(`passes: ${said(node)}`);
      if (node.matches('button:not(.nk-message-agent), .nk-sheet-title > span, .nk-sheet-title, .nk-fact-label, .nk-fact-value, .nk-fact-line, .nk-agent-name, .nk-room-open-line,'
        + '.nk-stream-words, .nk-identity-name')
        && getComputedStyle(node).display !== 'inline' && node.scrollWidth > node.clientWidth + 1) faults.push(`cut: ${said(node)}`);
      if (node.matches('button:not(.nk-message-head, .nk-message-agent, .nk-message-more)') && (box.height < 43.5 || box.width < 43.5)) faults.push(`sm: ${said(node)} ${box.width} x ${box.height}`);
    }
  }
  const foot = document.querySelector('dialog.nk-room-sheet .nk-sheet-actions');
  if (foot && foot.getBoundingClientRect().bottom > innerHeight) faults.push('the actions are out of sight');
  return faults;
}"""


def whole(page, where):
  try:
    page.wait_for_function(f"() => ({FAULTS})().length === 0", timeout=5000)
  except Exception as late:
    raise AssertionError(f"{where}: {page.evaluate(FAULTS)}") from late


@pytest.mark.parametrize("lang", ["en", "pt-BR"])
@pytest.mark.parametrize("size", [(360, 740), *SIZES])
@pytest.mark.parametrize("state", STATES)
def test_each_state_of_the_sheet_is_drawn_whole(lists_page, state, size, lang):
  sheet = in_state(lists_page, state, size, lang=lang)
  if os.environ.get("NEREUS_SHOTS"):
    sheet.page.screenshot(path=str(pathlib.Path(os.environ["NEREUS_SHOTS"]) / f"live-{state}-{size[0]}-{lang}.png"))
  for scale in (1, 1.3):
    if scale != 1:
      sheet.page.evaluate(GROW, scale)
    whole(sheet.page, f"{state} at {scale}")


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("size", [PHONE, DESKTOP])
@pytest.mark.parametrize("state", STATES)
def test_each_state_of_the_sheet_matches_its_baseline(lists_page, state, size, scheme):
  sheet = in_state(lists_page, state, size, scheme)
  sheet.page.mouse.move(0, 0)
  sheet.page.evaluate("() => document.activeElement.blur()")
  sheet.page.wait_for_timeout(1800)
  baseline.matches(sheet.page, lists.name_of(f"reef-rooms-live-{state}", size, scheme))


HERE = ["clio bruno", "cymo edu", "doto ana", "eione edu", "galene nereus", "halia ana", "ione carla", "nesaea carla", "speio dora", "thalia dora", "thoe bruno"]


def test_the_agents_say_who_each_is_and_since_when(lists_page):
  sheet = in_state(lists_page, "agents", PHONE)
  sheet.expect(sheet.head).to_have_text("Agents")
  lines = sheet.body.locator(".nk-room-open")
  sheet.expect(lines).to_have_count(11)
  # The number of the marks with no room is drawn alone: the count in the name holds them all.
  marks = sheet.screen.locator(".nk-room-marks")
  sheet.expect(marks.locator(".nk-room-rest")).to_have_text(re.compile(r"^\+\d+$"))
  sheet.expect(marks).to_have_accessible_name("11 agents here")
  # By name, each with its owner, for the room has agents of more than one.
  rows_are(sheet, *HERE)
  sheet.expect(lines.nth(2).locator(".nk-room-open-line")).to_have_text(re.compile("^here since "))
  sheet.expect(lines.nth(9).locator(".nk-room-open-line")).to_have_text(re.compile("^arriving since "))


def rows(sheet):
  """The names on the rows, from the top."""
  return sheet.body.locator(".nk-room-list .nk-room-open-text > :first-child")


def rows_are(sheet, *names):
  sheet.expect(rows(sheet)).to_have_text(list(names))


def groups(sheet, *titles):
  sheet.expect(sheet.body.locator(".nk-group-title")).to_have_text(list(titles))


def test_the_list_opens_on_who_is_here_and_the_other_choice_adds_who_left_the_latest_first(lists_page):
  agents = [*AGENTS, agent("ana/ligea", "14:05", "14:05", phase="away"), agent("bruno/ligea", "14:31", "14:31", phase="away")]
  sheet = Sheet(lists_page, agents=agents).open("agents")
  here, recent = sheet.key("list here"), sheet.key("list recent")
  sheet.expect(here).to_have_text("Here now · 11")
  sheet.expect(recent).to_have_text("Last 24 hours · 14")
  sheet.expect(here).to_have_attribute("aria-pressed", "true")
  sheet.expect(sheet.box.get_by_role("group", name="Which agents are listed")).to_have_count(1)
  rows_are(sheet, *HERE)
  groups(sheet)
  recent.click()
  sheet.expect(recent).to_have_attribute("aria-pressed", "true")
  assert sheet.focused() == "list recent"
  groups(sheet, "Here now", "Left")
  rows_are(sheet, *HERE, "ligea bruno", "pherusa nereus", "ligea ana")
  sheet.expect(sheet.body.locator('li[data-phase="away"] .nk-room-open-line')).to_have_text([re.compile("^left at ")] * 3)
  sheet.expect(sheet.body.locator(".nk-room-means").last).to_have_text("An agent that left stays on this list for 24 hours.")
  # Its details and back: the same list, on the row that was touched.
  sheet.key("open agent:ana/ligea").click()
  sheet.key("back").click()
  assert sheet.focused() == "open agent:ana/ligea"
  groups(sheet, "Here now", "Left")


@pytest.mark.parametrize("lang, few, none", [
  ("en", "No agent is here now. One left in the last 24 hours.", "No agent was here in the last 24 hours. An agent shows here when it joins the room."),
  ("pt-BR", "Nenhum agente está aqui agora. Um saiu nas últimas 24 horas.", "Nenhum agente esteve aqui nas últimas 24 horas. Um agente aparece aqui quando entra na sala.")])
def test_with_nobody_here_the_list_says_so_and_who_left(lists_page, lang, few, none):
  sheet = Sheet(lists_page, HISTORY, [OLD], lang=lang).open("agents")
  for agents, said in (([AGENTS[-1]], few), ([], none)):
    sheet.key("close").click()
    sheet.closed()
    sheet.facts.agents = agents
    sheet.open("agents")
    sheet.expect(sheet.body.locator(".nk-room-means")).to_have_text(said)
    sheet.expect(sheet.body.locator(".nk-room-open")).to_have_count(0)


def test_a_ticked_agent_that_left_or_that_is_gone_stays_listed_and_keeps_its_place_when_unticked(lists_page):
  sheet = in_state(lists_page, "agents-ticked", PHONE)
  groups(sheet, "Ticked, not here now")
  rows_are(sheet, *HERE, "pherusa nereus")
  sheet.expect(sheet.box.locator(".nk-sheet-actions")).to_have_text("Only pherusa (nereus), doto (ana)Show all")
  sheet.expect(sheet.filter.first).to_contain_text("Only pherusa (nereus), doto (ana)")
  sheet.key("pick nereus/pherusa").click()
  rows_are(sheet, *HERE, "pherusa nereus")
  assert sheet.focused() == "pick nereus/pherusa"
  sheet.key("pick nereus/pherusa").click()
  # Triton deleted it meanwhile: it is no agent of the last 24 hours, and is still where its tick is.
  sheet.key("close").click()
  sheet.closed()
  sheet.facts.agents = AGENTS[:-1]
  sheet.open("agents")
  sheet.key("list recent").click()
  sheet.expect(sheet.key("list recent")).to_have_text("Last 24 hours · 11")
  groups(sheet, "Here now", "Ticked, not here now")
  sheet.expect(sheet.key("open agent:nereus/pherusa").locator(".nk-room-open-line")).to_have_text("not here")


def test_who_comes_or_leaves_moves_no_row_while_the_list_is_looked_at(lists_page):
  sheet = in_state(lists_page, "agents-recent", PHONE)
  rows_are(sheet, *HERE, "pherusa nereus")
  sheet.key("open agent:edu/cymo").focus()
  tops = "() => [...document.querySelectorAll('dialog .nk-room-list > li')].slice(0, 12).map((each) => Math.round(each.getBoundingClientRect().top))"
  was = sheet.page.evaluate(tops)
  sheet.facts.agents = [agent("ana/ampelos", "14:36", "14:36"), {**AGENTS[0], "phase": "away", "since": at("14:36")}, *AGENTS[1:]]
  sheet.say(p("ana/doto", "away"), p("ana/ampelos", "ready"))
  sheet.expect(sheet.key("open agent:ana/doto").locator(".nk-room-open-line")).to_have_text(re.compile("^left at "))
  rows_are(sheet, *HERE, "pherusa nereus", "ampelos ana")
  groups(sheet, "Here now", "Left", "Came while this list was open")
  sheet.page.wait_for_function(f"(was) => JSON.stringify(({tops})()) === JSON.stringify(was)", arg=was)
  assert sheet.focused() == "open agent:edu/cymo"
  sheet.expect(sheet.key("list here")).to_have_text("Here now · 11")
  # One that came and left meanwhile keeps its place too, under words that are still true of it.
  sheet.facts.agents = [{**sheet.facts.agents[0], "phase": "away", "since": at("14:37")}, *sheet.facts.agents[1:]]
  sheet.say(p("ana/ampelos", "away", "14:37"))
  sheet.expect(sheet.key("open agent:ana/ampelos").locator(".nk-room-open-line")).to_have_text(re.compile("^left at "))
  rows_are(sheet, *HERE, "pherusa nereus", "ampelos ana")
  groups(sheet, "Here now", "Left", "Came while this list was open")
  # Chosen again, the list is taken anew.
  sheet.key("list recent").click()
  rows_are(sheet, *[name for name in HERE if name != "doto ana"], "ampelos ana", "doto ana", "pherusa nereus")
  groups(sheet, "Here now", "Left")


def test_a_read_that_fails_after_another_keeps_the_list_and_says_so_under_it(lists_page):
  sheet = in_state(lists_page, "agents", PHONE)
  sheet.facts.fails = {"agents": 503}
  sheet.say(p("ana/doto", "away"))
  sheet.expect(sheet.key("again")).to_have_count(1)
  rows_are(sheet, *HERE)
  sheet.expect(sheet.body.locator("> :last-child")).to_have_class("nk-notice")
  sheet.facts.fails = {}
  sheet.key("again").click()
  sheet.expect(sheet.key("again")).to_have_count(0)


def test_an_agent_s_details_are_the_api_s_fields(lists_page):
  holds = [{"resource": "k3d-ops", "issue": "214", "until": at("15:02")}, {"resource": "", "issue": "221", "until": at("15:04")}]
  agents = [{**AGENTS[0], "holds": holds}, *AGENTS[1:]]
  sheet = Sheet(lists_page, [*HISTORY, ASK, ANSWER], [OLD], agents=agents).open("agent:ana/doto")
  sheet.expect(sheet.body.locator(".nk-identity")).to_have_text(re.compile("dotoana's agentHere now"))
  sheet.expect(sheet.value("Started by")).to_have_text("ana")
  sheet.expect(sheet.value("Runs on")).to_have_text("claude")
  sheet.expect(sheet.value("Holds")).to_have_text(["k3d-ops", "the issue #221"])
  sheet.expect(sheet.value("Messages sent")).to_have_text(re.compile("^2 since "))
  # What it holds leads to its claim, and what it read to the message; back returns to the agent, on what was touched.
  sheet.body.locator('button.nk-fact:has(.nk-fact-value:text-is("k3d-ops"))').click()
  sheet.expect(sheet.head).to_have_text(re.compile("^Claim"))
  sheet.key("back").click()
  sheet.expect(sheet.head).to_have_text("Agent")
  assert sheet.focused() == "open Holds message:m-0101"
  sheet.body.locator('button.nk-fact:has(.nk-fact-label:text-is("Read up to"))').click()
  sheet.expect(sheet.body.locator(".nk-room-whole")).to_have_text(ANSWER["message"]["text"])


def test_what_triton_does_not_know_says_so_and_who_started_it_has_no_row_when_it_is_not_told(lists_page):
  sheet = in_state(lists_page, "agent-unknown", PHONE)
  for label in ("Last heard", "Read up to", "Looked at the room", "Started by"):
    sheet.expect(sheet.value(label)).to_have_text("Not known")
  sheet.key("close").click()
  sheet.open("agent:carla/ione")
  sheet.expect(sheet.value("Runs on")).to_have_text("codex")
  sheet.expect(sheet.box).not_to_contain_text(re.compile("started", re.IGNORECASE))


def test_an_agent_that_is_gone_is_told_as_away_and_may_be_the_filter(lists_page):
  sheet = Sheet(lists_page, HISTORY, [OLD], agents=[AGENTS[1]]).open("agent:carla/ione")
  sheet.expect(sheet.body.locator(".nk-item-state")).to_have_text("Away")
  sheet.expect(sheet.value("Left at")).to_have_text("Not known")
  sheet.foot.click()
  sheet.closed()
  sheet.expect(sheet.filter).to_contain_text("Only ione (carla)")
  assert sheet.room.ids() == ["m-0106"]


def test_the_filter_hides_the_others_says_what_came_and_one_touch_shows_all(lists_page):
  sheet = in_state(lists_page, "filter", PHONE)
  room, expect = sheet.room, sheet.expect
  expect(sheet.filter).to_have_text("Only doto (ana), halia (ana)Show all")
  # An ask reads with its answers, whoever gave them.
  assert room.ids() == ["m-0101", "m-0103", "m-0104", "m-0105", "m-0110", "m-0111", "m-0112", "m-0120"]
  assert room.at_end()
  room.scroll(100)
  was = room.place()
  sheet.facts.asks = [OLD, fact(m(400, "14:35", "carla/ione", "ask", ""), "open")]
  sheet.say(note(300), note(301), m(400, "14:35", "carla/ione", "ask", "May I?"))
  expect(sheet.filter).to_contain_text("3 from others arrived")
  expect(room.pill).to_be_hidden()
  assert room.place() == was
  waits = sheet.screen.locator(".nk-stream-wait:visible")
  expect(waits).to_have_text("1 ask waits for an answer · 1 outside the filter")
  # An answer of one of them brings the thread it joins.
  sheet.say(m(401, "14:35", "ana/doto", "note", "I saw it.", re="m-0106"))
  expect(room.stream.locator('[data-id="m-0106"]')).to_have_count(1)
  assert room.place() == was
  # A screen reader hears of those that show alone.
  expect(sheet.screen.locator(".nk-stream-news")).to_have_text("1 new message in ops.")
  # What waits outside it takes the filter away, and is reached.
  waits.click()
  expect(sheet.filter).to_be_hidden()
  assert room.focused("id") == "m-0400"
  assert len(room.ids()) == 17


def test_the_list_says_what_is_chosen_and_all_clears_it(lists_page):
  sheet = in_state(lists_page, "filter", PHONE)
  sheet.open("agents")
  picked = sheet.box.locator('[role="checkbox"][aria-checked="true"]')
  sheet.expect(picked).to_have_count(2)
  sheet.expect(sheet.key("all")).to_have_text("Show all")
  sheet.key("pick ana/doto").click()
  sheet.expect(picked).to_have_count(1)
  assert sheet.focused() == "pick ana/doto"
  sheet.key("all").click()
  sheet.expect(picked).to_have_count(0)
  sheet.expect(sheet.key("all")).to_have_count(0)
  assert sheet.focused() == "close"
  sheet.expect(sheet.filter).to_be_hidden()


def test_with_nothing_of_them_the_filter_says_so(lists_page):
  sheet = Sheet(lists_page, HISTORY[:2], [], agents=AGENTS)
  choose(sheet, PHONE, "edu/cymo")
  sheet.expect(sheet.room.stream.locator(".nk-empty-title")).to_have_text("No message from them yet")
  sheet.say(m(300, "14:35", "edu/cymo", "note", "Here I am."))
  assert sheet.room.ids() == ["m-0300"]


def test_an_ask_is_told_by_its_fields_and_changes_while_it_is_read(lists_page):
  sheet = in_state(lists_page, "msg-ask-none", PHONE)
  expect = sheet.expect
  expect(sheet.value("State")).to_have_text("Waits for an answer")
  # Its own deadline, in no words of a time Triton is known to take.
  expect(sheet.line("State")).to_have_text(re.compile(r"^Triton decides it by \d\d:26( [AP]M)?\.$"))
  expect(sheet.body.locator(".nk-room-answers")).to_have_text("Answers · 0No message answers it yet.")
  sheet.facts.asks = [OLD, fact(ASK, "answered")]
  sheet.say(ANSWER)
  expect(sheet.body.locator(".nk-room-answers .nk-card-title")).to_have_text("Answers · 1")
  expect(sheet.value("State")).to_have_text("Answered, not decided")
  sheet.facts.asks = [OLD, fact(ASK, "decided-open", outcome="no-receipt", closes=at("14:50"))]
  sheet.say(m(112, "14:26", "triton", "decided", "ask from ana/halia: no receipt", re="m-0110", open=True, outcome="no-receipt"))
  expect(sheet.value("State")).to_have_text(re.compile("^Decided at .*, still open$"))
  expect(sheet.line("State")).to_have_text(re.compile(r"^Whether it was read is not known\. It closes at .*50"))


def test_an_ask_older_than_the_page_waits_too_and_opens_whole(lists_page):
  old = m(20, "13:20", "edu/cymo", "ask", "May I take the staging database?", to="ana/doto")
  sheet = Sheet(lists_page, HISTORY, [fact(old, "open", receipt="unread"), OLD])
  sheet.facts.kept.append(old)
  waits = sheet.screen.locator(".nk-stream-wait:visible")
  sheet.expect(waits).to_have_text("1 ask waits for an answer")
  waits.click()
  sheet.expect(sheet.body.locator(".nk-room-whole")).to_have_text("May I take the staging database?")
  sheet.expect(sheet.value("Reached doto's session")).to_have_text("Not yet")
  # Its place in the conversation is asked for with a touch, however old (#4485).
  sheet.expect(sheet.key("show")).to_have_text("Show in the conversation")


@pytest.mark.parametrize("receipt, said", [("read", "Yes"), ("unread", "Not yet"), ("no-receipt", "Not known")])
def test_whether_a_direct_ask_reached_its_session_is_the_api_s_field(lists_page, receipt, said):
  sheet = Sheet(lists_page, [*HISTORY, UNREAD], [OLD, fact(UNREAD, "open", receipt=receipt)]).open("m-0140")
  sheet.expect(sheet.value("Reached doto's session")).to_have_text(said)
  sheet.expect(sheet.value("To")).to_have_text("doto, ana's agent, direct")


def test_a_claim_leads_to_what_gave_it_back_and_the_release_to_its_claim(lists_page):
  sheet = in_state(lists_page, "msg-claim", PHONE)
  sheet.expect(sheet.value("Lasts")).to_have_text("60 min")
  sheet.expect(sheet.line("Holds")).to_have_text("For #214")
  sheet.body.locator('button.nk-fact:has(.nk-fact-label:text-is("Given back"))').click()
  sheet.expect(sheet.head).to_have_text(re.compile("^Release"))
  sheet.body.locator('button.nk-fact:has(.nk-fact-label:text-is("Its claim"))').click()
  sheet.expect(sheet.head).to_have_text(re.compile("^Claim"))
  for title in ("Release", "Claim"):
    sheet.key("back").click()
    sheet.expect(sheet.head).to_have_text(re.compile(f"^{title}"))
  sheet.expect(sheet.key("back")).to_have_count(0)


def test_the_messages_go_one_by_one_and_show_in_the_conversation_lands_on_one(lists_page):
  sheet = in_state(lists_page, "msg-ask-none", PHONE)
  sheet.expect(sheet.key("move 1")).to_be_disabled()
  sheet.key("move -1").click()
  sheet.expect(sheet.body.locator(".nk-room-whole")).to_have_text(live.LONG)
  assert sheet.focused() == "move -1"
  for _ in range(3):
    sheet.key("move -1").click()
  sheet.expect(sheet.body.locator(".nk-room-whole")).to_have_text(HISTORY[2]["message"]["text"])
  sheet.foot.click()
  sheet.closed()
  row = sheet.room.stream.locator('[data-id="m-0103"]')
  sheet.expect(row).to_have_attribute("aria-current", "true")
  sheet.expect(row).to_be_in_viewport()
  assert sheet.room.focused("id") == "m-0103"
  # What comes then moves nothing.
  was = sheet.room.place()
  sheet.say(*BURST)
  assert sheet.room.place() == was


def test_from_a_message_to_its_sender_to_a_filter_and_the_focus_goes_back_to_what_opened_it(lists_page):
  sheet = Sheet(lists_page, [*HISTORY, ASK, ANSWER, DECIDED], [OLD, fact(ASK, "decided", outcome="wait")])
  sheet.room.scroll(200)
  was = sheet.room.place()
  sheet.open("m-0103")
  was = sheet.room.place()
  sheet.key("open agent:nereus/galene").click()
  sheet.expect(sheet.head).to_have_text("Agent")
  assert sheet.focused() == "back"
  sheet.page.keyboard.press("Enter")
  sheet.expect(sheet.head).to_have_text(re.compile("^Ask"))
  assert sheet.focused() == "open agent:nereus/galene"
  sheet.say(note(300))
  sheet.page.keyboard.press("Escape")
  sheet.closed()
  sheet.page.wait_for_function("() => document.activeElement.closest('[data-id]')?.dataset.id === 'm-0103'")
  assert sheet.room.place() == was
  sheet.open("agents").page.keyboard.press("Escape")
  sheet.closed()
  sheet.expect(sheet.screen.locator(".nk-room-marks")).to_be_focused()


def test_the_phone_s_back_closes_the_sheet_and_leaves_the_conversation(lists_page):
  sheet = in_state(lists_page, "msg-ask", PHONE)
  where = sheet.page.evaluate("() => location.hash")
  sheet.page.evaluate("() => history.back()")
  sheet.closed()
  sheet.expect(sheet.screen.locator(".nk-room-live")).to_have_count(1)
  # Closed by its own button it leaves no step behind: open and closed again, the history is as it was.
  sheet.open("m-0106")
  sheet.key("close").click()
  sheet.closed()
  sheet.page.wait_for_function("() => !history.state || !history.state.nereusLayer")
  sheet.page.wait_for_function("(where) => location.hash === where", arg=where)


def test_a_message_is_drawn_from_the_page_while_its_answers_are_not_read_and_try_again_reads_them(lists_page):
  sheet = Sheet(lists_page, [*HISTORY, ASK], [OLD, fact(ASK, "open")])
  sheet.facts.fails = {"messages": 503, "agents": 503}
  sheet.open("m-0110")
  sheet.expect(sheet.body.locator(".nk-room-whole")).to_have_text(ASK["message"]["text"])
  # None is claimed while nobody read them.
  sheet.expect(sheet.body).not_to_contain_text("No message answers it yet.")
  sheet.facts.fails = {}
  sheet.facts.kept.append(ANSWER)
  sheet.key("again").click()
  sheet.expect(sheet.body.locator(".nk-room-answers .nk-message")).to_have_count(1)
  sheet.key("close").click()
  sheet.closed()
  sheet.facts.fails = {"agents": 503}
  sheet.open("agents")
  # The stream told who is here.
  sheet.expect(sheet.body.locator(".nk-room-open")).to_have_count(11)
  sheet.key("list recent").click()
  sheet.expect(sheet.key("list recent")).to_have_text("Last 24 hours")
  sheet.expect(sheet.body).to_contain_text("Who left shows when the agents are read.")
  sheet.expect(sheet.body).not_to_contain_text("rooms/rooms")
  sheet.facts.fails = {}
  sheet.key("again").click()
  sheet.expect(sheet.body.locator(".nk-room-open")).to_have_count(12)


def holding(*holds):
  return [{**AGENTS[0], "holds": list(holds)}, *AGENTS[1:]]


CLUSTER = {"resource": "k3d-ops", "issue": "", "until": at("15:02")}


def test_who_leaves_while_the_agents_are_read_has_them_read_once_more(lists_page):
  sheet = Sheet(lists_page, [*HISTORY, ASK], [OLD], agents=holding()).open("agent:ana/doto")
  sheet.expect(sheet.value("Holds")).to_have_text("Nothing")
  reads = sheet.facts.asked.count("agents")
  sheet.facts.hold("agents")
  sheet.say(p("bruno/thoe", "away"))
  sheet.facts.agents = holding(CLUSTER)
  sheet.say(p("bruno/clio", "away"), p("carla/ione", "away"))
  assert sheet.facts.asked.count("agents") == reads + 1
  sheet.facts.let("agents")
  sheet.expect(sheet.value("Holds")).to_have_text("k3d-ops")
  sheet.room.still()
  assert sheet.facts.asked.count("agents") == reads + 2


def test_what_an_open_agent_holds_follows_its_claims_and_releases(lists_page):
  sheet = Sheet(lists_page, [*HISTORY, ASK], [OLD], agents=holding()).open("agent:ana/doto")
  sheet.expect(sheet.value("Holds")).to_have_text("Nothing")
  sheet.facts.agents = holding(CLUSTER)
  sheet.say(m(300, "14:35", "ana/doto", "claim", "I take the cluster.", resources=["k3d-ops"]))
  sheet.expect(sheet.value("Holds")).to_have_text("k3d-ops")
  sheet.facts.agents = holding()
  sheet.say(m(301, "14:36", "ana/doto", "release", "It is free.", resources=["k3d-ops"]))
  sheet.expect(sheet.value("Holds")).to_have_text("Nothing")
  # Another's claim, and a message that holds nothing, ask for nothing.
  reads = sheet.facts.asked.count("agents")
  sheet.say(m(302, "14:36", "carla/ione", "claim", "Mine.", resources=["registry"]), m(303, "14:36", "ana/doto", "note", "Done."))
  assert sheet.facts.asked.count("agents") == reads


def test_a_message_that_was_not_read_says_so_though_another_is_read_after_it(lists_page):
  sheet = Sheet(lists_page, [*HISTORY, ASK, ANSWER], [OLD, fact(ASK, "answered")])
  sheet.facts.hold("messages/m-0110")
  sheet.screen.locator('.nk-room-stream .nk-message[data-id="m-0110"] > .nk-message-head').click()
  sheet.expect(sheet.body).to_contain_text("Reading.")
  sheet.facts.fails = {"messages": 503}
  sheet.key("move 1").click()
  sheet.expect(sheet.key("again")).to_be_visible()
  with sheet.page.expect_response(re.compile("/messages/m-0110$")):
    sheet.facts.let("messages/m-0110")
  sheet.room.still()
  sheet.expect(sheet.key("again")).to_be_visible()
  sheet.expect(sheet.body).not_to_contain_text("Reading.")


def test_an_older_ask_opens_whole_and_leaves_the_filter_as_it_is(lists_page):
  old = m(20, "13:20", "edu/cymo", "ask", "May I take the staging database?")
  sheet = Sheet(lists_page, HISTORY, [fact(old, "open"), OLD])
  sheet.facts.kept.append(old)
  choose(sheet, PHONE, "ana/doto")
  sheet.screen.locator(".nk-stream-wait:visible").click()
  sheet.expect(sheet.body.locator(".nk-room-whole")).to_have_text("May I take the staging database?")
  sheet.key("close").click()
  sheet.closed()
  sheet.expect(sheet.filter).to_have_text("Only doto (ana)Show all")


def test_how_the_asks_stand_is_read_again_after_a_cut_after_a_pause_and_when_a_message_is_opened(lists_page):
  sheet = Sheet(lists_page, [*HISTORY, ASK], [OLD, fact(ASK, "open")])
  asks = re.compile(r"/ops/asks$")
  # What was missed may have changed one, though what came is a note.
  sheet.room.lose("open")
  sheet.room.tried(2)
  with sheet.page.expect_request(asks):
    sheet.say(live.here(*live.FEW), note(300), {"event": "caught-up", "sequence": 300})
  sheet.room.act.click()
  sheet.room.is_("paused")
  sheet.say(note(301))
  with sheet.page.expect_request(asks):
    sheet.room.act.click()
  with sheet.page.expect_request(asks):
    sheet.open("m-0110")


def test_answers_past_what_was_read_are_said(lists_page):
  sheet = Sheet(lists_page, [*HISTORY, ASK, ANSWER], [OLD, fact(ASK, "answered")])
  sheet.facts.more = True
  sheet.open("m-0110")
  sheet.expect(sheet.body.locator(".nk-room-answers .nk-card-title")).to_have_text("Answers · 1+")
  sheet.expect(sheet.body).to_contain_text("There may be later answers that are not shown here.")


def test_copy_gives_the_id_and_an_answer_opens_too(lists_page):
  sheet = in_state(lists_page, "msg-ask", PHONE)
  sheet.page.evaluate("() => { Object.defineProperty(navigator, 'clipboard', { configurable: true, value: { writeText: async (said) => { window.__copied = said; } } }); }")
  sheet.key("copy").click()
  sheet.expect(sheet.key("copy")).to_have_text("Copied")
  sheet.page.wait_for_function("() => window.__copied === 'm-0110'")
  sheet.expect(sheet.key("copy")).to_have_text("Copy")
  sheet.key("answer m-0111").click()
  sheet.expect(sheet.value("Answers")).to_have_text("halia, ana's agent")
  sheet.key("back").click()
  assert sheet.focused() == "answer m-0111"


def test_a_right_taken_away_closes_the_sheet_with_the_messages(lists_page):
  sheet = in_state(lists_page, "msg-ask", PHONE)
  sheet.room.fail("Forbidden", live.MACHINE)
  sheet.closed()
  assert sheet.room.ids() == []


def test_a_log_made_anew_closes_a_message_whose_id_may_name_another(lists_page):
  sheet = in_state(lists_page, "msg-ask", PHONE)
  sheet.room.lose("open")
  sheet.room.tried(2)
  sheet.say(live.here(*live.FEW), note(1), {"event": "caught-up", "sequence": 1, "gap": True})
  sheet.closed()
  assert sheet.room.ids() == ["m-0001"]


def test_what_a_message_says_is_text_and_leaving_the_screen_takes_the_sheet(lists_page):
  odd = m(300, "14:30", "ana/<i>doto", "claim", "<img src=x onerror=alert(1)> <b>bold</b>", resources=["<u>x</u>"], to="")
  sheet = Sheet(lists_page, [odd], []).open("m-0300")
  sheet.expect(sheet.body.locator(".nk-room-whole")).to_have_text("<img src=x onerror=alert(1)> <b>bold</b>")
  sheet.expect(sheet.box.locator("img, b:not(.nk-identity-name), u")).to_have_count(0)
  sheet.page.evaluate("() => { location.hash = '#/status'; }")
  sheet.closed()
