"""No two of up to 12 agents of a live room wear one colour, and one that looks like a worn one is avoided while a free one does not (#4703): the room gives each of its Peers a hue, the oldest first, and an agent wears it
everywhere in the room: in the conversation, in the pair of a direct message, in the bar, in the list of who is here and in its details. One that arrives changes
nobody's. Drawn on the scripted stream of test_reef_rooms_live_browser.py; how a hue is given is held by controllers/nereus-portal/test_agent_mark.mjs.
NEREUS_SHOTS=<folder> keeps a picture of the room. Skips when there is no browser."""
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
live = sheets.live
lists_page, m, p = sheets.lists_page, live.m, live.p
PHONE, DESKTOP = live.PHONE, live.DESKTOP
# The names of the first two and of the last have one hue, 7, and the third's, 9, looks like it.
OLD, SAME, LIKE, LATE = "ana/cymo", "bruno/eione", "bruno/thoe", "dora/doto"
WORN = {"cy": "7", "ei": "2", "th": "8"}
BY_NAME = {"cy": "7", "ei": "7", "th": "9"}


def peer(ref, created):
  return live.rooms.peer(*ref.split("/"), created, "Ready", created, rooms=("ops",))


PEERS = [peer(LIKE, "2026-12-24T03:00:00Z"), peer(OLD, "2026-12-24T01:00:00Z"), peer(SAME, "2026-12-24T02:00:00Z")]
SAID = [
  m(101, "14:02", OLD, "note", "The base image is in the registry."),
  m(102, "14:05", SAME, "ask", "May I take the registry for 20 min?"),
  m(103, "14:06", LIKE, "ok", "Yes.", re="m-0102"),
  m(104, "14:09", LIKE, "note", "Do you still hold the registry?", to=SAME),
]
# Whether each agent, by the two letters of its marks, wears one hue in every mark under a root, and that is the one expected.
SAME_HUES = """([at, expected]) => { const worn = {};
  for (const mark of document.querySelectorAll(`${at} .nk-agent-mark[data-hue]`)) {
    worn[mark.textContent] = [...new Set([...(worn[mark.textContent] || []), mark.dataset.hue])];
  }
  const said = (all) => JSON.stringify(Object.entries(all).sort());
  return said(worn) === said(Object.fromEntries(Object.entries(expected).map(([who, hue]) => [who, [hue]]))); }"""


class Hues:
  """The live room, with the Peers a test gives, which it may change; `asked` counts the reads of their list."""

  def __init__(self, lists_page, size=PHONE, status=200, scheme="light", here=(OLD, SAME, LIKE), then=None, said=SAID):
    self.peers, self.status, self.asked, self.size = list(PEERS), status, 0, size
    self.room = live.opened_room(lists_page, size, scheme)
    self.page, self.expect = self.room.page, self.room.expect
    facts = sheets.Facts(self.page)
    facts.kept, facts.agents = SAID, [sheets.agent(ref, "13:40", "14:34") for ref in (OLD, SAME, LIKE)]
    self.page.route("**/v1/rooms/peers", self.answer)
    live.rooms.read_again(self.page)
    self.expect(self.room.screen.locator('[data-panel="messages"]')).to_contain_text("Watch live shows each message as it arrives.")
    if status == 200:
      self.expect(self.room.screen.locator('[data-panel="overview"]')).to_contain_text("3 agents here now")
    else:
      # Not read, so nothing is said of who is here: neither some nor none.
      self.expect(self.room.screen.locator('[data-panel="overview"]')).not_to_contain_text(re.compile("agents? here now", re.IGNORECASE))
    if status == 200:
      self.room.watch(said, here)
      return
    # The screen has no list of them, so the room reads it once itself.
    self.status = then or status
    with self.page.expect_response("**/v1/rooms/peers"):
      self.room.watch(said, here)

  def answer(self, route):
    self.asked += 1
    route.fulfill(status=self.status, json={"items": self.peers} if self.status == 200 else {"error": {"code": "Forbidden", "message": "no"}})

  def wears(self, at, expected):
    self.page.wait_for_function(SAME_HUES, arg=[at, expected], timeout=5000)


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("size", [PHONE, DESKTOP])
def test_an_agent_has_one_colour_wherever_the_room_shows_it(lists_page, size, scheme):
  hues = Hues(lists_page, size, scheme=scheme)
  hues.wears(".nk-room-stream", WORN)
  hues.wears('[data-id="m-0104"] .nk-agent-pair', {"th": "8", "ei": "2"})
  hues.wears(".nk-room-marks", WORN)
  hues.wears(".nk-room-agents", WORN)
  if os.environ.get("NEREUS_SHOTS"):
    hues.page.screenshot(path=str(pathlib.Path(os.environ["NEREUS_SHOTS"]) / f"room-hues-{size[0]}-{scheme}.png"))
  # Its details, and from there the list of who is here.
  sheet = hues.page.locator("dialog.nk-room-sheet")
  hues.room.stream.locator('.nk-message[data-id="m-0102"] .nk-message-agent').click()
  hues.wears(".nk-room-sheet .nk-identity", {"ei": "2"})
  sheet.locator('[data-key="back"]').click()
  hues.wears(".nk-room-sheet .nk-room-list", WORN)
  hues.page.keyboard.press("Escape")
  hues.expect(sheet).to_have_count(0)
  # A message whole, its sender and what answers it.
  hues.room.stream.locator('.nk-message[data-id="m-0102"] > .nk-message-head').click()
  hues.wears(".nk-room-sheet", {"ei": "2", "th": "8"})


def test_an_agent_that_arrives_changes_no_other_s_colour_and_one_that_leaves_neither(lists_page):
  hues = Hues(lists_page)
  before = hues.asked
  hues.peers.append(peer(LATE, "2026-12-26T14:34:00Z"))
  hues.room.say(p(LATE, "ready", "14:34"), m(110, "14:35", LATE, "note", "I join from the billing team."))
  hues.wears(".nk-room-stream", {**WORN, "do": "1"})
  # Its Peer is read once, not at each message.
  hues.room.say(m(111, "14:35", LATE, "note", "The export is green."), p(OLD, "arriving", "14:35"), p(OLD, "ready", "14:35"))
  hues.wears(".nk-room-stream", {**WORN, "do": "1"})
  assert hues.asked == before + 1
  # The oldest is gone, its Peer too, and the next that arrives has the Peers read again.
  del hues.peers[1]
  hues.peers.append(peer("edu/speio", "2026-12-26T14:35:00Z"))
  hues.room.say(p(OLD, "away", "14:35"), p("edu/speio", "ready", "14:35"))
  hues.wears(".nk-room-agents", {"ei": "2", "th": "8", "do": "1", "sp": "7"})
  hues.wears('.nk-room-stream [data-id="m-0101"]', {"cy": "7"})


def test_who_may_not_read_the_peers_sees_each_agent_in_its_name_s_hue_and_they_are_asked_no_more(lists_page):
  hues = Hues(lists_page, status=403)
  hues.wears(".nk-room-stream", BY_NAME)
  before = hues.asked
  hues.room.say(p(LATE, "ready", "14:34"), m(110, "14:35", LATE, "note", "I join from the billing team."))
  hues.wears(".nk-room-stream", {**BY_NAME, "do": "7"})
  assert hues.asked == before


def test_the_writers_get_the_room_s_hues_when_the_peers_were_not_read_and_nobody_is_here(lists_page):
  gone = m(105, "14:10", "edu/speio", "note", "My Peer is gone.")
  hues = Hues(lists_page, status=403, then=200, here=(), said=[*SAID, gone])
  hues.wears(".nk-room-stream", {**WORN, "sp": "7"})
  before = hues.asked
  # One with no Peer has them read once, not at each message.
  hues.room.say(m(110, "14:35", "edu/speio", "note", "I left yesterday."), m(111, "14:35", OLD, "note", "The export is green."))
  hues.expect(hues.room.stream.locator('[data-id="m-0111"]')).to_have_count(1)
  assert hues.asked == before
