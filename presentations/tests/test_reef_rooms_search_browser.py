"""A live room's search, its earlier messages and its whole window in the real portal (#4485; the mockup docs/specs/portal-pattern/rooms-live.html), drawn by
static/reef-live.js on the scripted stream of test_reef_rooms_live_browser.py and a stand-in of GET .../messages?before=, ?after= and ?q= (#4483): each state at
390 x 844, 412 x 640 and 1440 x 900, light and dark, in English and pt-BR; a result far above what is held; two reads that cross and one that fails; a log made anew; the
page's clock ahead; the reader's place; and the phone's back, one step for the sheet, full screen and Live. What the page holds is held by
controllers/nereus-portal/test_room_log.mjs, and when the API is asked by test_room_search.mjs.
NEREUS_UPDATE_BASELINES=1 writes the baselines again (docs/agent/decks.md); NEREUS_SHOTS=<folder> keeps a picture of each state.
Skips when there is no browser."""
import importlib.machinery
import importlib.util
import os
import pathlib
import re
import urllib.parse

import pytest

HERE = pathlib.Path(__file__).resolve().parent


def load(name, path):
  loader = importlib.machinery.SourceFileLoader(name, str(path))
  module = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
  loader.exec_module(module)
  return module


sheets = load("reef_rooms_sheet_browser", HERE / "test_reef_rooms_sheet_browser.py")
live = sheets.live
lists_page, baseline, lists, rooms = live.lists_page, live.baseline, live.lists, live.rooms
PHONE, DESKTOP, SIZES, FULL, BURST = live.PHONE, live.DESKTOP, live.SIZES, sheets.FULL, live.BURST
m, note, ASK, HISTORY = live.m, live.note, live.ASK, live.HISTORY
EARLIER = [
  m(90, "13:15", "carla/ione", "claim", "#219 (Retry a failed invoice): the billing queue.", resources=["queue-billing"], issue="219", minutes=90),
  m(91, "13:23", "bruno/thoe", "note", "The registry was slow this morning: retry a push that times out."),
  m(92, "13:31", "nereus/galene", "note", "The gateway's certificate renews tonight."),
]
BACK = m(133, "14:34", "nereus/galene", "release", "The gateway is back.", resources=["k3d-ops"])
TEXTS = {"search-none": "kafka", "search-cut": "dead-letter"}
CHOSEN = {"search-hidden": ["carla/ione"], "search-filter": ["ana/doto", "ana/halia"]}
# state: what the bar of the search says, and the message it stands on.
SEARCHES = {"search": ("3 of 3", "m-0132"), "search-cut": ("1 of 1", "m-0106"), "search-none": ("No result", None), "search-hidden": ("No result", None), "search-filter": ("2 of 2", "m-0111"),
  "search-new": ("3 of 3", "m-0132")}
WHOLES = ("full", "full-reading", "full-search", "full-paused", "full-lost", "full-retrying")
STATES = [*SEARCHES, *WHOLES]


class Kept:
  """What the room keeps, as GET .../messages gives it: a page before or after a sequence, and a search, which reads no further back than `stops` in its first call.
  `fails` answers with a status; with `holds` on, each read waits until let() answers it, as things stood when it was asked."""

  def __init__(self, page, events):
    self.all, self.stops, self.fails, self.asked, self.waits, self.holds = [], 0, None, [], [], False
    self.keep(*events)
    page.route(live.MESSAGES, self.answer)

  def keep(self, *events):
    self.all += [each["message"] for each in events if each["event"] == "message"]
    self.all.sort(key=lambda each: each["sequence"])

  def answer(self, route):
    query = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(route.request.url).query))
    # The card of the opened Room reads its latest five (#4755), which are not what the conversation asks for.
    if query == {"limit": "5"}:
      return route.fulfill(status=200, json={"messages": [], "previous": None})
    self.asked.append(query)
    said = self.said(query)
    if self.holds:
      self.waits.append((route, said))
    else:
      route.fulfill(**said)

  def let(self, at=0):
    route, said = self.waits.pop(at)
    route.fulfill(**said)

  def said(self, query):
    if self.fails:
      return {"status": self.fails, "json": {"error": {"code": {403: "Forbidden", 429: "TooManySearches"}.get(self.fails, "Unavailable"), "message": live.MACHINE}}}
    if "after" in query:
      found = [each for each in self.all if each["sequence"] > int(query["after"])][:200]
      return {"status": 200, "json": {"messages": found, "next": found[-1]["sequence"] if found else int(query["after"])}}
    limit, before = int(query["limit"]), int(query["before"])
    over = [each for each in self.all if each["sequence"] < before]
    if "q" in query:
      stops = self.stops if before > self.stops else 0
      read = [each for each in over if each["sequence"] >= stops]
      found = [each for each in read if all(word in "\n".join((each["text"], each["from"], *each.get("resources", []))).lower() for word in query["q"].lower().split())]
      return {"status": 200, "json": {"messages": found[-limit:], "previous": stops if len(read) < len(over) else None, "searchedSince": read[0]["at"] if read else None}}
    return {"status": 200, "json": {"messages": over[-limit:], "previous": over[-limit]["sequence"] if len(over) > limit else None}}


class Search:
  """A live room, what it keeps, and the search over it."""

  def __init__(self, lists_page, kept=(*FULL, BACK), before=EARLIER, size=PHONE, scheme="light", lang="en", stops=101):
    self.room = live.opened_room(lists_page, size, scheme, lang)
    self.page, self.expect, self.screen = self.room.page, self.room.expect, self.room.screen
    self.kept = Kept(self.page, [*before, *kept])
    self.kept.stops = stops
    self.facts = sheets.Facts(self.page)
    self.facts.kept, self.facts.asks = [*before, *kept], [sheets.OLD, sheets.fact(ASK, "decided", outcome="wait")]
    self.bar, self.trouble = self.screen.locator(".nk-stream-search"), self.screen.locator(".nk-room-trouble")
    self.field, self.count, self.scope = self.bar.locator("input"), self.bar.locator(".nk-stream-count"), self.bar.locator(".nk-stream-scope")
    self.earlier, self.turn = self.screen.locator(".nk-room-earlier"), self.screen.locator('[data-role="full"]')
    with self.page.expect_response(re.compile(r"/ops/asks$")):
      self.room.watch(list(kept), [each["agent"] for each in sheets.AGENTS if each["phase"] != "away"])
    self.room.still()

  def say(self, *events):
    self.kept.keep(*events)
    self.room.say(*events)

  def find(self, text):
    if self.bar.is_hidden():
      # The shell's, or in the whole window the room's own.
      self.page.locator("#jump-open:visible, .nk-room-bar button[aria-expanded]:visible").click()
    self.field.fill(text)
    return self

  def says(self, count):
    self.expect(self.count).to_have_text(count)

  def on(self, id):
    self.expect(self.screen.locator('.nk-room-stream [aria-current="true"]')).to_have_count(1 if id else 0)
    if id:
      self.expect(self.screen.locator(f'.nk-room-stream [data-id="{id}"]')).to_have_attribute("aria-current", "true")
      self.expect(self.screen.locator(f'.nk-room-stream [data-id="{id}"]')).to_be_in_viewport()

  def step(self, name):
    self.bar.get_by_role("button", name=name).click()

  def full(self, on):
    self.expect(self.page.locator("html")).to_have_attribute("data-full", "") if on else self.expect(self.page.locator("html[data-full]")).to_have_count(0)

  def layers(self, count):
    self.page.wait_for_function("(count) => ((history.state || {}).nereusLayers || []).length === count", arg=count)

  def back(self):
    self.page.evaluate("() => history.back()")


def in_state(lists_page, state, size, scheme="light", lang="en"):
  kept = [*HISTORY, ASK] if state in ("full-paused", "full-lost", "full-retrying") else [*FULL, BACK]
  search = Search(lists_page, kept, size=size, scheme=scheme, lang=lang)
  if state in CHOSEN:
    sheets.choose(Choosing(search), size, *CHOSEN[state])
  if state in WHOLES:
    search.turn.click()
    search.full(True)
  if state.startswith("search") or state == "full-search":
    search.find(TEXTS.get(state, "registry"))
    if lang == "en":
      search.says(SEARCHES.get(state, SEARCHES["search"])[0])
    else:
      search.expect(search.count).not_to_have_text("")
    search.room.still()
  if state == "search-new":
    search.say(*BURST[:3])
  if state == "full-reading":
    search.room.scroll(230)
    search.say(*BURST[:3])
  if state == "full-paused":
    search.room.act.click()
    search.say(live.ANSWER, live.DECIDED, live.RELEASE, live.TAIL[0])
  if state in ("full-lost", "full-retrying"):
    live.cut_off(search.room, state[5:])
  search.room.still()
  return search


class Choosing:
  """What sheets.choose() needs of the room's sheet, over a Search."""

  def __init__(self, search):
    self.screen, self.page, self.expect, self.room = search.screen, search.page, search.expect, search.room
    self.box = search.page.locator("dialog.nk-room-sheet")
    self.body = self.box.locator(".nk-sheet-body, .nk-window-body")

  open, read, key, closed = sheets.Sheet.open, sheets.Sheet.read, sheets.Sheet.key, sheets.Sheet.closed


GROW = live.GROW
FAULTS = """() => {
  const faults = [], said = (node) => `${node.className} "${node.textContent.trim().slice(0, 40)}"`;
  if (document.documentElement.scrollWidth > innerWidth) faults.push('the page scrolls sideways');
  for (const root of document.querySelectorAll('.nk-stream-search, .nk-room-bar, .nk-room-trouble')) {
    const pane = root.getBoundingClientRect();
    for (const node of root.querySelectorAll('*')) {
      const box = node.getBoundingClientRect();
      if (!box.width || node.closest('svg') || getComputedStyle(node.closest('.nk-refresh-text') || node).position === 'absolute' || getComputedStyle(node).position === 'absolute') continue;
      if (box.right > pane.right + 1 || box.left < pane.left - 1) faults.push(`passes: ${said(node)}`);
      if (node.matches('button, .nk-refresh-text, .nk-stream-count, .nk-stream-scope span')
        && getComputedStyle(node).display !== 'inline' && node.scrollWidth > node.clientWidth + 1) faults.push(`cut: ${said(node)}`);
      if (node.matches('button') && (box.height < 43.5 || box.width < 43.5)) faults.push(`a small target: ${said(node)} ${box.width} x ${box.height}`);
      if (node.matches('input') && box.width < 40) faults.push(`a narrow field: ${box.width}`);
    }
  }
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
def test_each_state_is_drawn_whole(lists_page, state, size, lang):
  search = in_state(lists_page, state, size, lang=lang)
  if state in SEARCHES:
    search.on(SEARCHES[state][1])
  if lang == "en" and state in ("search", "search-none", "search-cut"):
    search.expect(search.scope).to_have_text("Searched since 02:02 PM.Search earlier messages")
  if lang == "en" and state in CHOSEN:
    search.expect(search.scope).to_have_text(re.compile(r"^\d in agents the filter hides\.Show them$"))
  if state == "search-new" and lang == "en":
    search.expect(search.room.pill).to_have_text("3 new messages")
  if os.environ.get("NEREUS_SHOTS"):
    search.page.screenshot(path=str(pathlib.Path(os.environ["NEREUS_SHOTS"]) / f"live-{state}-{size[0]}-{lang}.png"))
  for scale in (1, 1.3):
    if scale != 1:
      search.page.evaluate(GROW, scale)
    whole(search.page, f"{state} at {scale}")
    live.whole(search.page, f"{state} at {scale}")


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("size", [PHONE, DESKTOP])
@pytest.mark.parametrize("state", STATES)
def test_each_state_matches_its_baseline(lists_page, state, size, scheme):
  search = in_state(lists_page, state, size, scheme)
  search.page.mouse.move(0, 0)
  search.page.evaluate("() => document.activeElement.blur()")
  if state not in ("full-lost", "full-retrying"):
    search.page.wait_for_timeout(1800)
  baseline.matches(search.page, lists.name_of(f"reef-rooms-live-{state}", size, scheme))


# ---- The search.
def test_the_words_are_marked_and_each_result_is_reached_in_its_place(lists_page):
  search = Search(lists_page).find("registry")
  search.says("3 of 3")
  search.on("m-0132")
  search.expect(search.screen.locator("mark.nk-message-hit")).to_have_text(["registry"] * 3)
  search.step("Earlier result")
  search.says("2 of 3")
  search.on("m-0111")
  # The letters go on where they were typed: no step takes the focus from the field.
  search.field.press("Enter")
  search.says("1 of 3")
  search.on("m-0110")
  search.expect(search.field).to_be_focused()
  search.step("Later result")
  search.says("2 of 3")
  search.step("Close search")
  search.on(None)
  search.expect(search.bar).to_be_hidden()
  search.expect(search.screen.locator("mark")).to_have_count(0)
  search.expect(search.page.locator("#jump-open")).to_be_focused()
  search.expect(search.page.locator("#jump-open")).to_have_attribute("aria-label", "Search this room")


def test_words_are_found_with_no_accent_and_each_on_its_own(lists_page):
  kept = [*HISTORY, m(120, "14:21", "ana/doto", "note", "A migração do <b>registry</b> está pronta.")]
  search = Search(lists_page, kept)
  # The API's rule, which the stand-in does not have.
  search.kept.said = lambda query: {"status": 200, "json": {"messages": [kept[-1]["message"]] if "q" in query else [], "previous": None, "searchedSince": f"{live.DAY}T14:02:00Z"}}
  search.find("registry MIGRACAO")
  search.on("m-0120")
  search.expect(search.screen.locator("mark")).to_have_text(["migração", "registry"])
  search.expect(search.screen.locator('[data-id="m-0120"] .nk-message-text')).to_have_text("A migração do <b>registry</b> está pronta.")


def test_a_result_far_above_is_reached_with_those_around_it_and_what_comes_meanwhile_moves_nothing(lists_page):
  far = m(1000, "14:00", "bruno/thoe", "note", "The registry was slow.")
  old = [note(at) for at in range(1, 3001) if at != 1000]
  search = Search(lists_page, [note(at) for at in range(3001, 3101)], [*old, far], stops=0)
  search.find("registry was")
  search.says("1 of 1")
  search.on("m-1000")
  ids = search.room.ids()
  assert ids == [f"m-{at:04d}" for at in range(int(ids[0][2:]), int(ids[-1][2:]) + 1)] and "m-0980" in ids and "m-1020" in ids
  assert len([each for each in search.kept.asked if "q" not in each]) == 1
  was = search.room.place()
  search.say(*[note(at) for at in range(3101, 3121)])
  assert search.room.place() == was
  search.expect(search.room.pill).to_have_text("20 new messages")
  # From there the reader comes down through each one, and the end is one touch away.
  search.room.scroll(10 ** 6)
  search.page.wait_for_function("(last) => [...document.querySelectorAll('.nk-room-stream .nk-message')].at(-1).dataset.id > last", arg=ids[-1])
  down = search.room.ids()
  assert down == [f"m-{at:04d}" for at in range(int(down[0][2:]), int(down[-1][2:]) + 1)]
  search.room.pill.click()
  search.expect(search.bar).to_be_hidden()
  search.expect(search.screen.locator('.nk-room-stream [data-id="m-3120"]')).to_be_in_viewport()


def test_on_the_last_message_nothing_that_comes_moves_the_reader_until_the_search_closes(lists_page):
  search = Search(lists_page)
  search.find("gateway is back")
  search.on("m-0133")
  # Scrolled a little and back to the end by hand, as a reader does.
  search.room.scroll(0)
  search.room.scroll(10 ** 6)
  was = search.room.place()
  search.say(*BURST)
  assert search.room.place() == was
  search.expect(search.room.pill).to_have_text("10 new messages")
  search.room.pill.click()
  search.expect(search.bar).to_be_hidden()
  search.say(note(300))
  search.expect(search.screen.locator('.nk-room-stream [data-id="m-0300"]')).to_be_in_viewport()


def test_a_search_that_stopped_says_since_when_and_goes_on_by_a_touch(lists_page):
  search = Search(lists_page).find("slow this morning")
  search.says("No result")
  search.expect(search.scope).to_have_text("Searched since 02:02 PM.Search earlier messages")
  search.scope.get_by_role("button").click()
  search.says("1 of 1")
  search.on("m-0091")
  search.expect(search.scope.locator("span")).to_have_text("Searched since 01:15 PM.")
  search.expect(search.scope.get_by_role("button")).to_have_count(0)
  assert [each["before"] for each in search.kept.asked if "q" in each] == ["134", "101"]


def test_with_the_page_s_clock_a_day_ahead_the_day_is_said_and_the_same_is_found(lists_page):
  search = Search(lists_page)
  search.page.clock.set_fixed_time("2026-12-27T18:00:00Z")
  search.find("registry")
  search.says("3 of 3")
  search.expect(search.scope).to_have_text(re.compile(r"Searched since Dec 26, 02:02 PM\."))
  assert search.kept.asked[-1]["before"] == "134"


def test_too_many_searches_are_said_in_a_person_s_words_and_tried_again_by_a_touch_alone(lists_page):
  search = Search(lists_page)
  search.kept.fails = 429
  search.find("registry")
  search.expect(search.trouble).to_have_text("Too many searches at once. Try again in a moment.Try again")
  search.says("")
  search.page.wait_for_timeout(1500)
  assert len(search.kept.asked) == 1
  search.kept.fails = None
  search.trouble.get_by_role("button").click()
  search.says("3 of 3")
  search.expect(search.trouble).to_be_hidden()


def test_new_words_wait_for_the_answer_to_the_last_ones_which_shows_nothing(lists_page):
  search = Search(lists_page)
  search.kept.holds = True
  search.find("registry")
  search.page.wait_for_timeout(500)
  search.find("gateway is")
  search.page.wait_for_timeout(500)
  assert [each["q"] for each in search.kept.asked] == ["registry"]
  search.kept.let()
  search.page.wait_for_timeout(300)
  search.says("")
  search.on(None)
  assert [each["q"] for each in search.kept.asked] == ["registry", "gateway is"]
  search.kept.let()
  search.says("1 of 1")
  search.on("m-0133")


def far_results():
  hits = {500: "The first registry.", 2000: "The second registry."}
  return [note(at) if at not in hits else m(at, "14:00", "bruno/thoe", "note", hits[at]) for at in range(1, 4001)]


def test_two_results_asked_one_after_the_other_the_last_one_wins_whichever_answers_first(lists_page):
  search = Search(lists_page, [note(at) for at in range(4001, 4051)], far_results(), stops=0)
  search.kept.holds = True
  search.find("registry")
  search.page.wait_for_timeout(500)
  search.kept.let()
  search.says("2 of 2")
  search.step("Earlier result")
  search.says("1 of 2")
  search.page.wait_for_timeout(200)
  assert len(search.kept.waits) == 2
  search.kept.let(1)
  search.on("m-0500")
  search.kept.let(0)
  search.page.wait_for_timeout(300)
  search.on("m-0500")
  assert "m-2000" not in search.room.ids()


def test_a_page_of_older_messages_that_lands_after_the_reader_went_elsewhere_draws_nothing(lists_page):
  search = Search(lists_page, [note(at) for at in range(4001, 4051)], far_results(), stops=0)
  search.kept.holds = True
  search.room.scroll(0)
  search.earlier.click()
  search.find("registry")
  search.page.wait_for_timeout(500)
  search.kept.let(1)
  search.page.wait_for_timeout(200)
  search.kept.let(1)
  search.on("m-2000")
  was, ids = search.room.place(), search.room.ids()
  search.kept.let(0)
  search.page.wait_for_timeout(300)
  assert (search.room.place(), search.room.ids()) == (was, ids)


def test_a_result_that_was_not_read_says_so_and_one_kept_no_longer_too(lists_page):
  search = Search(lists_page, [note(at) for at in range(4001, 4051)], far_results(), stops=0)
  search.kept.holds = True
  search.find("registry")
  search.page.wait_for_timeout(500)
  search.kept.fails = 503
  search.kept.let()
  search.page.wait_for_timeout(200)
  search.kept.let()
  search.expect(search.trouble.get_by_role("button")).to_have_text("Try again")
  was = search.room.ids()
  search.kept.fails, search.kept.holds = None, False
  search.trouble.get_by_role("button").click()
  search.on("m-2000")
  search.expect(search.trouble).to_be_hidden()
  assert search.room.ids() != was
  # The room let go of its oldest meanwhile.
  search.kept.all = [each for each in search.kept.all if each["sequence"] > 1500]
  ids = search.room.ids()
  search.step("Earlier result")
  search.expect(search.trouble).to_have_text("The room no longer keeps this message.")
  assert search.room.ids() == ids


def test_a_log_made_anew_is_searched_again_and_no_result_of_the_old_one_stays(lists_page):
  search = Search(lists_page).find("registry")
  search.says("3 of 3")
  # A read of the old log is on its way as the new one starts.
  search.kept.holds = True
  search.scope.get_by_role("button").click()
  search.page.wait_for_timeout(200)
  search.room.lose("open")
  fresh = [m(1, "14:33", "ana/doto", "note", "A new log."), m(2, "14:34", "bruno/thoe", "note", "The registry again.")]
  search.kept.all = [each["message"] for each in fresh]
  search.room.act.click()
  search.room.tried(2)
  search.room.say(live.here(*live.FEW), *fresh, {"event": "caught-up", "sequence": 2, "gap": True})
  search.room.is_("live")
  search.says("")
  search.kept.let()
  search.page.wait_for_timeout(300)
  search.says("")
  search.kept.let()
  search.says("1 of 1")
  search.on("m-0002")
  assert search.room.ids() == ["m-0001", "m-0002"]


def test_a_page_of_the_old_log_that_lands_in_the_new_one_draws_nothing(lists_page):
  search = Search(lists_page, [note(at) for at in range(501, 551)], [note(at) for at in range(1, 501)])
  search.kept.holds = True
  search.room.scroll(0)
  search.earlier.click()
  search.page.wait_for_timeout(200)
  search.room.lose("open")
  search.room.act.click()
  search.room.tried(2)
  search.room.say(live.here(*live.FEW), m(1, "14:34", "ana/doto", "note", "A new log."), {"event": "caught-up", "sequence": 1, "gap": True})
  search.kept.let()
  search.page.wait_for_timeout(300)
  assert search.room.ids() == ["m-0001"]


def test_results_the_filter_hides_are_told_and_one_touch_shows_them(lists_page):
  search = in_state(lists_page, "search-hidden", PHONE)
  search.expect(search.scope).to_have_text("3 in agents the filter hides.Show them")
  search.scope.get_by_role("button").click()
  search.says("3 of 3")
  search.on("m-0132")
  search.expect(search.screen.locator(".nk-stream-filter")).to_be_hidden()


def test_a_filter_chosen_over_a_search_keeps_the_result_that_still_shows(lists_page):
  search = Search(lists_page).find("registry")
  search.says("3 of 3")
  search.step("Earlier result")
  sheets.choose(Choosing(search), PHONE, "ana/doto", "ana/halia")
  search.says("2 of 2")
  search.on("m-0111")


def sparse(lists_page, *at):
  """A long room where one agent spoke seldom, the reader on the result far above, with that agent alone shown."""
  own = {100: "The registry.", **dict.fromkeys(at, "Mine.")}
  search = Search(lists_page, [note(each) for each in range(3001, 3051)], [m(each, "14:00", "ana/doto", "note", own[each]) if each in own else note(each) for each in range(1, 3001)], stops=0)
  sheets.choose(Choosing(search), PHONE, "ana/doto")
  search.find("registry")
  search.on("m-0100")
  return search


def afters(search):
  return [int(each["after"]) for each in search.kept.asked if "after" in each]


def test_under_a_result_with_a_filter_the_next_one_comes_by_itself_when_it_is_near(lists_page):
  search = sparse(lists_page, 350, 380)
  search.expect(search.screen.locator('.nk-room-stream [data-id="m-0350"], .nk-room-stream [data-id="m-0380"]')).to_have_count(2)
  search.on("m-0100")


def test_under_a_result_with_a_filter_a_touch_reads_on_when_the_next_one_is_far(lists_page):
  search = sparse(lists_page, 1300)
  later = search.screen.locator(".nk-room-later")
  search.expect(later).to_be_visible()
  search.expect(later).to_have_text("Later messages")
  assert len(afters(search)) == 5
  # Nothing more is read without a touch.
  search.room.scroll(0)
  search.room.scroll(10 ** 6)
  search.page.wait_for_timeout(300)
  assert len(afters(search)) == 5
  if os.environ.get("NEREUS_SHOTS"):
    search.page.screenshot(path=str(pathlib.Path(os.environ["NEREUS_SHOTS"]) / "live-later-390-en.png"))
  later.click()
  search.page.wait_for_function("() => document.querySelector('.nk-room-later').getAttribute('aria-busy') === 'false'")
  search.expect(search.screen.locator('[data-id="m-1300"]')).to_have_count(0)
  later.click()
  search.page.wait_for_function("() => document.querySelector('.nk-room-later').getAttribute('aria-busy') === 'false'")
  later.click()
  search.expect(search.screen.locator('.nk-room-stream [data-id="m-1300"]')).to_have_count(1)
  # The end takes it away.
  search.room.pill.click()
  search.expect(later).to_be_hidden()


def test_later_messages_that_were_not_read_are_asked_again_by_a_touch(lists_page):
  search = Search(lists_page, [note(at) for at in range(4001, 4051)], far_results(), stops=0)
  search.find("registry")
  search.on("m-2000")
  search.kept.fails = 503
  search.room.scroll(10 ** 6)
  later, said = search.screen.locator(".nk-room-later"), search.screen.locator(".nk-room-unread-later:visible")
  search.expect(later).to_be_visible()
  # Said at the end it belongs to, over the button, in both languages.
  search.expect(said).to_have_text("The later messages were not read.")
  search.expect(search.screen.locator(".nk-stream-news")).to_have_text("The later messages were not read.")
  search.page.wait_for_function("() => document.querySelector('.nk-room-unread-later').nextElementSibling.matches('.nk-room-later')")
  rooms.in_portuguese(search.page)
  search.expect(said).to_have_text("As mensagens seguintes não foram lidas.")
  search.expect(later).to_have_text("Mensagens seguintes")
  search.kept.fails = None
  later.click()
  search.expect(later).to_be_hidden()
  search.expect(said).to_have_count(0)
  search.expect(search.screen.locator('.nk-room-stream [data-id="m-2060"]')).to_have_count(1)


LAST = "() => [...document.querySelectorAll('.nk-room-stream .nk-message')].at(-1).dataset.id"


def test_those_held_are_drawn_again_with_no_touch_while_the_later_ones_wait_for_one(lists_page):
  search = Search(lists_page, [note(at) for at in range(4001, 4051)], far_results(), stops=0)
  search.find("registry")
  search.on("m-2000")
  for _ in range(60):
    if search.page.evaluate(f"({LAST})() > 'm-2400'"):
      break
    search.room.scroll(10 ** 6)
    search.page.wait_for_timeout(50)
  search.kept.fails = 503
  later = search.screen.locator(".nk-room-later")
  for _ in range(30):
    if later.is_visible():
      break
    search.room.scroll(10 ** 6)
    search.page.wait_for_timeout(50)
  search.expect(later).to_be_visible()
  last, asked = search.page.evaluate(LAST), len(search.kept.asked)
  for _ in range(12):
    search.room.scroll(0)
  search.page.wait_for_function(f"(last) => ({LAST})() !== last", arg=last)
  for _ in range(20):
    search.room.scroll(10 ** 6)
  search.page.wait_for_function(f"(last) => ({LAST})() === last", arg=last)
  search.expect(later).to_be_visible()
  assert len(search.kept.asked) == asked


def test_a_text_the_person_cut_stays_cut_until_the_words_change_or_they_are_led_to_it(lists_page):
  search = Search(lists_page).find("failed invoice")
  search.says("2 of 2")
  search.step("Earlier result")
  search.on("m-0106")
  text, more = [search.screen.locator(f'[data-id="m-0106"] .nk-message-{each}').first for each in ("text", "more")]
  search.expect(more).to_have_text("Show less")
  more.click()
  search.say(m(200, "14:35", "bruno/thoe", "note", "Another one."))
  search.expect(search.room.pill).to_be_visible()
  search.expect(more).to_have_text("Show more")
  search.expect(text).to_have_attribute("data-cut", "")
  # Led to it again.
  search.step("Later result")
  search.says("2 of 2")
  search.step("Earlier result")
  search.expect(more).to_have_text("Show less")
  more.click()
  search.find("dead-letter")
  search.expect(more).to_have_text("Show less")


def test_a_space_typed_while_a_result_is_read_leads_there_all_the_same(lists_page):
  search = Search(lists_page, [note(at) for at in range(4001, 4051)], far_results(), stops=0)
  search.kept.holds = True
  search.find("registry")
  search.page.wait_for_timeout(500)
  search.kept.let()
  search.says("2 of 2")
  search.page.wait_for_timeout(200)
  search.field.press("Space")
  search.kept.let()
  search.on("m-2000")


def test_a_result_that_comes_while_the_search_is_open_joins_it(lists_page):
  search = Search(lists_page).find("registry")
  search.says("3 of 3")
  search.step("Earlier result")
  search.say(m(200, "14:35", "ana/doto", "note", "The Registry is up."))
  search.says("2 of 4")
  search.on("m-0111")
  search.expect(search.screen.locator('[data-id="m-0200"] mark')).to_have_text("Registry")


def test_while_paused_a_search_finds_only_what_was_shown_and_the_rest_still_counts_after(lists_page):
  """A message found before its event came would never be counted among the asks."""
  search = Search(lists_page)
  search.room.act.click()
  search.say(m(200, "14:35", "ana/doto", "ask", "May I take the registry?"))
  search.find("registry")
  search.says("3 of 3")
  search.room.act.click()
  search.says("3 of 4")
  search.expect(search.screen.locator(".nk-stream-wait:visible")).to_have_text(re.compile("^1 ask waits"))


# ---- The earlier messages.
def test_earlier_messages_come_by_a_touch_page_by_page_to_where_the_room_begins(lists_page):
  search = Search(lists_page, [note(at) for at in range(251, 301)], [note(at) for at in range(1, 251)])
  search.room.scroll(0)
  search.room.scroll(1)
  search.page.wait_for_timeout(300)
  assert search.kept.asked == []
  top = "() => document.querySelector('.nk-room-stream [data-id=\"m-0251\"]').getBoundingClientRect().top"
  was = search.page.evaluate(top)
  search.earlier.click()
  search.expect(search.screen.locator('[data-id="m-0201"]')).to_have_count(1)
  search.page.wait_for_function(f"(was) => Math.abs(({top})() - was) <= 1", arg=was)
  assert search.kept.asked == [{"before": "251", "limit": "100"}]
  for _ in range(30):
    if search.earlier.is_hidden():
      break
    search.room.scroll(0)
    if search.room.ids()[0] in ("m-0151", "m-0051"):
      search.earlier.click()
      search.page.wait_for_timeout(200)
  search.expect(search.earlier).to_be_hidden()
  search.room.scroll(0)
  assert search.room.ids()[0] == "m-0001" and [each["before"] for each in search.kept.asked] == ["251", "151", "51"]


def test_earlier_messages_that_were_not_read_say_so_and_the_next_touch_reads_them(lists_page):
  search = Search(lists_page)
  search.kept.fails = 503
  search.room.scroll(0)
  search.earlier.click()
  said = search.screen.locator(".nk-room-unread")
  search.expect(said).to_have_text("The earlier messages were not read.")
  search.kept.fails = None
  search.earlier.click()
  search.expect(said).to_be_hidden()
  search.expect(search.screen.locator('[data-id="m-0090"]')).to_have_count(1)
  # What stood before the page was opened: a claim nobody gave back is held still.
  search.expect(search.screen.locator('[data-id="m-0090"] .nk-state-chip')).to_be_visible()


def test_a_room_that_was_quiet_for_long_shows_its_last_messages(lists_page):
  opened = live.opened_room(lists_page)
  kept = Kept(opened.page, [note(at) for at in range(1, 41)])
  opened.page.locator(rooms.WATCH).click()
  opened.page.wait_for_function("() => window.__room.control")
  opened.say(live.here(*live.FEW), {"event": "caught-up", "sequence": 40})
  opened.expect(opened.stream.locator('[data-id="m-0040"]')).to_be_in_viewport()
  opened.expect(opened.stream.locator(".nk-empty")).to_be_hidden()
  opened.say(note(41))
  opened.expect(opened.stream.locator('[data-id="m-0041"]')).to_be_in_viewport()
  assert kept.asked == [{"before": "41", "limit": "100"}]


def test_with_none_of_the_filter_in_a_page_one_touch_reads_on_a_few_pages(lists_page):
  search = Search(lists_page, [note(at) for at in range(2001, 2031)], [m(1700, "13:00", "ana/doto", "note", "Mine."), *[note(at) for at in range(1, 2001) if at != 1700]])
  sheets.choose(Choosing(search), PHONE, "ana/doto")
  search.expect(search.screen.locator(".nk-empty-title")).to_have_text("No message from them yet")
  search.earlier.click()
  search.expect(search.screen.locator('[data-id="m-1700"]')).to_have_count(1)
  assert len(search.kept.asked) == 4


def test_under_a_filter_that_leaves_few_of_many_no_page_is_read_twice_and_those_that_show_stay(lists_page):
  """More than the page holds came, and ten show (#4572): the reads go up to the start, one page after the other, with the ten drawn all along."""
  mine = [m(at, "14:40", "ana/doto", "note", f"Mine {at}.") for at in range(1291, 1301)]
  search = Search(lists_page, [note(at) for at in range(1, 301)], [])
  for start in range(301, 1291, 330):
    search.say(*[note(at) for at in range(start, start + 330)])
  search.say(*mine)
  sheets.choose(Choosing(search), PHONE, "ana/doto")
  shown = search.screen.locator(".nk-room-stream .nk-message")
  search.expect(shown).to_have_count(10)
  search.page.evaluate("""() => {
    window.fewest = 10;
    const list = document.querySelector('.nk-room-stream');
    new MutationObserver(() => { window.fewest = Math.min(window.fewest, list.querySelectorAll('.nk-message').length); }).observe(list, { childList: true, subtree: true });
  }""")
  # Each touch reads on, until nothing is before; five seconds end one that never would.
  search.page.evaluate("() => { window.began = Date.now(); }")
  search.page.wait_for_function("""() => {
    const earlier = document.querySelector('.nk-room-earlier');
    if (!earlier.hidden && earlier.getAttribute('aria-busy') !== 'true') earlier.click();
    return earlier.hidden || Date.now() - window.began > 5000;
  }""")
  assert [int(each["before"]) for each in search.kept.asked][:4] == [301, 201, 101]
  search.expect(shown).to_have_count(10)
  search.page.wait_for_function("() => window.fewest === 10")


def test_an_answer_to_an_ask_the_filter_let_go_of_offers_the_earlier_messages_and_a_touch_brings_it(lists_page):
  """The ask was hidden, and left the page; one of the filter's agents answers it (#4572)."""
  ask = m(1, "14:20", "carla/ione", "ask", "May I drain the node?")
  search = Search(lists_page, [ask, *[note(at) for at in range(2, 301)]], [])
  sheets.choose(Choosing(search), PHONE, "ana/doto")
  for start in range(301, 1291, 330):
    search.say(*[note(at) for at in range(start, start + 330)])
  search.expect(search.screen.locator(".nk-empty-title")).to_have_text("No message from them yet")
  search.expect(search.earlier).to_be_hidden()
  search.say(m(1291, "14:45", "ana/doto", "ok", "Go on.", re="m-0001"))
  search.expect(search.screen.locator('.nk-room-stream [data-id="m-1291"]')).to_have_count(1)
  search.expect(search.earlier).to_be_visible()
  search.earlier.click()
  search.expect(search.screen.locator('.nk-room-stream [data-id="m-0001"]')).to_have_count(1)
  search.expect(search.screen.locator('.nk-room-stream [data-id="m-1291"]')).to_have_count(1)
  search.expect(search.earlier).to_be_hidden()


def test_an_older_message_opened_from_an_answer_shows_in_its_place(lists_page):
  old = m(20, "13:00", "ana/doto", "ask", "May I drain the node?")
  answer = m(3010, "14:30", "bruno/thoe", "ok", "Go on.", re="m-0020")
  search = Search(lists_page, [*[note(at) for at in range(3001, 3010)], answer], [old, *[note(at) for at in range(1, 3001) if at != 20]])
  search.facts.kept = [old, answer]
  box = Choosing(search)
  box.open("m-3010")
  box.box.locator('[data-key="fold kind"]').click()
  box.box.locator('[data-key$="message:m-0020"]').click()
  box.read()
  box.key("show").click()
  search.on("m-0020")
  assert "m-0021" in search.room.ids()


# ---- The whole window.
@pytest.mark.parametrize("size", [PHONE, DESKTOP])
def test_back_closes_the_sheet_then_full_screen_then_live_one_step_each(lists_page, size):
  search = Search(lists_page, size=size)
  where = search.page.evaluate("() => location.hash")
  search.layers(1)
  search.turn.click()
  search.full(True)
  search.expect(search.turn).to_be_focused()
  search.layers(2)
  box = Choosing(search)
  box.open("m-0132")
  search.layers(3)
  search.back()
  box.closed()
  search.full(True)
  search.back()
  search.full(False)
  search.expect(search.screen.locator(".nk-room-live")).to_have_count(1)
  search.back()
  search.expect(search.screen.locator(".nk-room-live")).to_have_count(0)
  search.expect(search.screen.locator(".nk-level-rest")).to_be_visible()
  search.page.wait_for_function("(where) => location.hash === where", arg=where)


@pytest.mark.parametrize("what", ["full", "leave"])
def test_a_sheet_that_closes_with_the_tap_that_enters_or_leaves_ends_in_one_place(lists_page, what):
  """The sheet's step and the other's are asked in the same moment."""
  search = Search(lists_page)
  search.turn.click()
  search.layers(2)
  Choosing(search).open("m-0132")
  search.layers(3)
  search.page.evaluate("""(what) => { document.querySelector('.nk-room-sheet [data-key="close"]').click();
    document.querySelector(what === 'full' ? '.nk-room-bar [data-role="full"]' : '.nk-room-bar > button').click(); }""", what)
  search.full(False)
  search.expect(search.screen.locator(".nk-room-live")).to_have_count(1 if what == "full" else 0)
  search.layers(1 if what == "full" else 0)
  search.expect(search.screen.locator(".nk-room-live")).to_have_count(1 if what == "full" else 0)
  if what == "full":
    # And in again, the sheet closing with the same tap.
    Choosing(search).open("m-0132")
    search.layers(2)
    search.page.evaluate("""() => { document.querySelector('.nk-room-sheet [data-key="close"]').click(); document.querySelector('.nk-room-bar [data-role="full"]').click(); }""")
    search.full(True)
    search.layers(2)
    search.back()
    search.full(False)
    search.expect(search.screen.locator(".nk-room-live")).to_have_count(1)


def test_a_scroll_told_after_the_room_was_left_does_nothing(lists_page):
  """The browser tells of a scroll a frame later, when back may have left the room already (#4568): the fixture finds the error."""
  search = Search(lists_page)
  stream = search.screen.locator(".nk-room-live .nk-room-stream").element_handle()
  search.back()
  search.expect(search.screen.locator(".nk-room-live")).to_have_count(0)
  stream.dispatch_event("scroll")


def test_a_reload_in_full_screen_and_live_opens_both_again_and_back_leaves_each(lists_page):
  search = Search(lists_page)
  search.turn.click()
  search.layers(2)
  search.page.reload()
  search.page.wait_for_function("() => window.__room && window.__room.control")
  search.room.say(live.here(*live.FEW), *HISTORY, {"event": "caught-up", "sequence": 106})
  search.room.is_("live")
  search.full(True)
  search.expect(search.turn).to_have_attribute("aria-label", "Leave full screen")
  search.layers(2)
  search.back()
  search.full(False)
  search.expect(search.screen.locator(".nk-room-live")).to_have_count(1)
  search.back()
  search.expect(search.screen.locator(".nk-room-live")).to_have_count(0)
  search.expect(search.screen.locator(".nk-level-rest")).to_be_visible()


def test_live_opens_again_in_its_own_room_alone_when_another_was_chosen_meanwhile(lists_page):
  search = Search(lists_page, size=DESKTOP)
  search.turn.click()
  search.layers(2)
  waits = []
  search.page.route("**/v1/authorization/can-i", lambda route: waits.append(route))
  search.page.reload()
  search.expect(search.page.locator("#app-title")).to_have_text("ops")
  search.page.evaluate("() => { location.hash = '#/rooms/rooms/payments'; }")
  search.page.unroute("**/v1/authorization/can-i")
  search.page.route("**/v1/authorization/can-i", lambda route: route.fulfill(status=200, json={"allowed": True}))
  for route in waits:
    route.fulfill(status=200, json={"allowed": True})
  search.expect(search.page.locator(rooms.WATCH)).to_be_visible()
  search.page.wait_for_timeout(500)
  search.expect(search.screen.locator(".nk-room-live")).to_have_count(0)
  search.full(False)


def test_a_reload_after_the_right_was_taken_away_gives_the_room_and_leaves_no_step(lists_page):
  search = Search(lists_page)
  search.turn.click()
  search.layers(2)
  search.page.route("**/v1/authorization/can-i", lambda route: route.fulfill(status=200, json={"allowed": False}))
  search.page.reload()
  search.expect(search.screen.locator(".nk-room-card")).to_be_visible()
  search.full(False)
  search.expect(search.screen.locator(".nk-room-live")).to_have_count(0)


@pytest.mark.parametrize("size", [PHONE, DESKTOP])
def test_the_whole_window_holds_the_search_the_way_back_and_the_reader_s_place(lists_page, size):
  search = Search(lists_page, size=size)
  search.room.scroll(200)
  was = search.room.place()
  search.turn.click()
  search.full(True)
  search.room.still()
  assert search.room.place() == was
  search.expect(search.page.locator("#app-bar")).to_be_hidden()
  search.expect(search.room.said).to_have_text("ops Live")
  lens = search.room.bar.get_by_role("button", name="Search this room")
  lens.click()
  search.expect(search.field).to_be_focused()
  search.find("registry")
  search.says("3 of 3")
  # Escape is the search's first, then full screen's.
  search.field.press("Escape")
  search.expect(search.bar).to_be_hidden()
  search.full(True)
  search.expect(lens).to_be_focused()
  search.page.keyboard.press("Escape")
  search.full(False)
  search.expect(search.screen.locator(".nk-room-live")).to_have_count(1)
  # The choice is this device's: Live opens whole the next time.
  search.turn.click()
  search.room.bar.get_by_role("button", name="Leave Live").click()
  search.full(False)
  search.expect(search.page.locator("#jump-open")).to_have_attribute("aria-label", "Search or jump to")
  search.page.locator(rooms.WATCH).click()
  search.full(True)


def test_the_portal_s_own_search_is_there_by_its_keys_and_once_live_is_left(lists_page):
  search = Search(lists_page, size=DESKTOP)
  search.page.keyboard.press("Control+k")
  search.expect(search.page.locator("#jump-text")).to_be_focused()
  search.page.keyboard.press("Escape")
  search.room.bar.get_by_role("button", name="Leave Live").click()
  search.page.locator("#jump-open").click()
  search.expect(search.page.locator("#jump-text")).to_be_focused()


def test_leaving_while_a_search_is_read_breaks_nothing(lists_page):
  search = Search(lists_page)
  broke = []
  search.page.on("pageerror", lambda error: broke.append(str(error)))
  search.kept.holds = True
  search.find("registry")
  search.page.wait_for_timeout(500)
  search.page.locator("#app-back").click()
  search.expect(search.screen.locator(".nk-room-live")).to_have_count(0)
  search.kept.let()
  search.page.wait_for_timeout(300)
  assert broke == []


def test_the_words_of_the_search_change_with_the_language(lists_page):
  search = Search(lists_page).find("registry")
  search.says("3 of 3")
  rooms.in_portuguese(search.page)
  search.says("3 de 3")
  search.expect(search.field).to_have_value("registry")
  search.expect(search.screen.locator("mark")).to_have_count(3)
