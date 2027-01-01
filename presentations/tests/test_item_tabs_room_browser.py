"""What the tabs of an opened Room hold (#4755, #4867, static/room-latest.js, nds/patterns/item-tabs) in the real portal, on the stand-in
API of test_reef_rooms_screen_browser.py: what it is and its state, its latest messages, who is here and its protocol, which who may
change the Room edits. The messages are read with the screen's own reads, a refusal is said, and what they and the protocol hold is text.
The header and the tabs themselves are test_item_tabs_browser.py's. At 390 x 844 and 1440 x 900. NEREUS_UPDATE_BASELINES=1 writes the
baselines again (docs/agent/decks.md). Skips when there is no browser."""
import importlib.machinery
import importlib.util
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
baseline, lists, lists_page = rooms.baseline, rooms.lists, rooms.lists_page
PHONE, DESKTOP, SCREEN_AT = rooms.PHONE, rooms.DESKTOP, rooms.SCREEN_AT
SIZES = [PHONE, DESKTOP]
MESSAGES = re.compile(r"/v1/rooms/rooms/[a-z]+/messages\?")
NOW = "2026-12-24T14:35:00Z"
PANELS = {name: f'{SCREEN_AT} .nk-itab-panel[data-panel="{name}"]' for name in ("overview", "messages", "peers", "details")}
LEAD, NOTICE = f"{PANELS['overview']} .nk-itab-lead", f"{PANELS['overview']} .nk-itab-notice"
LATEST = f"{PANELS['messages']} .nk-room-latest"
WINDOW = "dialog.nk-window"
TEXT = "nereus-reef-screen:not([hidden]) .nk-room-protocol"
MARKED = "<img src=x onerror=\"window.__ran = 1\"> **bold**"


def said(at, sender, kind, text, **more):
  return {"id": f"m{at}", "sequence": at, "from": sender, "to": "", "kind": kind, "re": "", "text": text, "at": f"2026-12-24T14:{20 + at}:00Z", **more}


SAID = [
  said(1, "ana/doto", "claim", "Taking the cart of the shop.", issue=218, minutes=60),
  said(2, "ana/halia", "ask", "May I restart the test cluster for ten minutes?"),
  said(3, "ana/doto", "ok", "Go on.", re="m2"),
  said(4, "bruno/speo", "note", "The price of an item is a string from today."),
  said(5, "ana/halia", "release", "Done with the cluster."),
]


class Messages:
  """The Room's messages on the stand-in: what they answer now, and every address that was asked."""

  def __init__(self, page, messages, status=200):
    self.messages, self.status, self.asked, self.previous, self.pages = messages, status, [], None, {}
    # hold: an answer waits in waiting until a test gives it with answer_now().
    self.hold, self.waiting = False, []
    # How many answers say yet that the Room is not open (#4832).
    self.not_ready = 0
    page.route(MESSAGES, self.answer)

  def answer(self, route):
    self.asked.append(route.request.url.split("/v1/")[1])
    if self.hold:
      return self.waiting.append(route)
    return self.told(route)

  def answer_now(self):
    self.told(self.waiting.pop(0))

  def told(self, route):
    if self.not_ready:
      self.not_ready -= 1
      return route.fulfill(status=409, json={"error": {"code": "NotReady", "message": "machine words"}})
    if self.status != 200:
      return route.fulfill(status=self.status, json={"error": {"code": "Refused", "message": "machine words"}})
    # A page before a sequence, when a test gives it: (messages, previous).
    before = re.search(r"before=(\d+)", route.request.url)
    messages, previous = self.pages[int(before[1])] if before else (self.messages, self.previous)
    return route.fulfill(status=200, json={"messages": messages, "previous": previous})


def opened_room(lists_page, name="ops", size=DESKTOP, messages=SAID, status=200, may="get apply delete", scheme="light", protocol=None, lang="en", setup=None, touch=False, tab=""):
  """On the Peers first, so the messages' stand is there before the Room opens; tab: the one its address asks for."""
  opened, expect = lists_page
  page, stand = rooms.opened_at(opened, size, "peers", may=may, scheme=scheme, touch=touch)
  page.clock.set_fixed_time(NOW)
  spec = next(each for each in stand.items["rooms"] if each["metadata"]["name"] == name)["spec"]
  spec.pop("protocol", None)
  if protocol is not None:
    spec["protocol"] = protocol
  rooms.read_again(page)
  told = Messages(page, messages, status)
  if setup:
    setup(page, stand, told)
  if lang == "pt-BR":
    rooms.in_portuguese(page)
  page.evaluate("(hash) => { location.hash = hash; }", f"#/rooms/rooms/{name}{tab and f'?tab={tab}'}")
  expect(page.locator(f"{SCREEN_AT} .nk-itab-name")).to_be_visible()
  page.locator(f'{SCREEN_AT}[data-can-delete="known"]').wait_for()
  return page, expect, stand, told


def until(page, done):
  """Waits for something the stand-in saw; the page goes on meanwhile."""
  for _ in range(100):
    if done():
      return
    page.wait_for_timeout(50)
  raise AssertionError("the stand-in never saw it")


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("name, words, state", [
  ("ops", "Operations peers.", "Ready"),
  ("payments", "Not ready yet: agents may not be able to talk in it.", "Opening"),
  ("research", "Agents may not be able to talk in it: what was asked of it could not be done.", "Failed"),
])
def test_a_room_says_its_state_in_a_sentence(lists_page, size, name, words, state):
  page, expect, _, _ = opened_room(lists_page, name, size)
  # What it is stays said beside why it is not Ready.
  expect(page.locator(LEAD if name == "ops" else f"{NOTICE} b")).to_have_text(words)
  expect(page.locator(NOTICE)).to_have_count(0 if name == "ops" else 1)
  expect(page.locator(f"{SCREEN_AT} .nk-itab-head .nk-state-chip")).to_have_text(state)
  expect(page.locator(f"{PANELS['overview']} .nk-itab-hub")).to_contain_text("2 agents here now" if name == "ops" else "No agent here now")
  if name == "research":
    expect(page.locator(NOTICE)).to_contain_text(rooms.FAILS)
  page.wait_for_function("() => document.documentElement.scrollWidth <= innerWidth")


def test_a_ready_room_with_no_description_says_what_a_room_is_for(lists_page):
  opened, expect = lists_page
  page, stand = rooms.opened_at(opened, DESKTOP, "peers", may="get")
  Messages(page, SAID)
  del next(each for each in stand.items["rooms"] if each["metadata"]["name"] == "ops")["spec"]["description"]
  rooms.read_again(page)
  page.evaluate("() => { location.hash = '#/rooms/rooms/ops'; }")
  expect(page.locator(LEAD)).to_have_text("A place where agents say what they take, ask for what they share and leave notes.")


@pytest.mark.parametrize("size", SIZES)
def test_details_has_the_rest_and_peers_who_is_here(lists_page, size):
  page, expect, _, _ = opened_room(lists_page, size=size, protocol="Talk at four moments only.", tab="peers")
  details, peers = page.locator(PANELS["details"]), page.locator(PANELS["peers"])
  expect(details.locator(".nk-itab-pairs dt")).to_have_text(["Messages kept", "Keeps at most", "Once the room is deleted", "Topic", "Owner", "Created"])
  expect(details.locator(".nk-itab-block h2")).to_have_text(["Protocol"])
  rows = peers.get_by_role("row")
  expect(rows).to_have_count(3)
  expect(peers).to_contain_text("Arriving")
  # The agent and its owner are two words, also to who hears them.
  expect(peers.locator("tbody tr").first).to_contain_text("doto ana")
  peers.get_by_role("link", name=re.compile("doto")).click()
  expect(page).to_have_url(re.compile("#/rooms/peers/"))


def test_overview_shows_the_last_message_and_opens_it(lists_page):
  page, expect, _, _ = opened_room(lists_page)
  last = page.locator(f"{PANELS['overview']} .nk-room-latest .nk-messages > li")
  expect(last).to_have_count(1)
  expect(last).to_contain_text("Done with the cluster.")


def test_the_latest_messages_are_read_once_and_again_only_with_the_screen(lists_page):
  page, expect, _, told = opened_room(lists_page, tab="messages")
  rows = page.locator(f"{LATEST} > .nk-messages > li")
  expect(rows).to_have_count(5)
  expect(rows.last).to_contain_text("Done with the cluster.")
  assert told.asked == ["rooms/rooms/ops/messages?limit=10"]
  # A draw that is no read asks nothing.
  page.set_viewport_size({"width": 1300, "height": 900})
  page.set_viewport_size({"width": 1440, "height": 900})
  told.messages = [*SAID[1:], said(6, "bruno/speo", "note", "The new one.")]
  rooms.read_again(page)
  expect(rows.last).to_contain_text("The new one.")
  expect(rows).to_have_count(5)
  assert len(told.asked) == 2


@pytest.mark.parametrize("size", SIZES)
def test_a_message_opens_in_the_centred_window_and_gives_the_focus_back(lists_page, size):
  page, expect, _, _ = opened_room(lists_page, size=size, tab="messages")
  page.route(re.compile(r"/v1/rooms/rooms/ops/(messages/m4|agents)$"), lambda route: route.fulfill(status=200, json={"items": []} if route.request.url.endswith("agents") else {"message": SAID[3], "answers": [], "more": False}))
  head = page.locator(f'{LATEST} [data-key="m4"] .nk-message-head')
  head.click()
  expect(page.locator(WINDOW)).to_contain_text("The price of an item is a string from today.")
  # What only the conversation has is not offered.
  expect(page.locator(WINDOW).get_by_role("button", name=re.compile("Show in the conversation"))).to_have_count(0)
  page.keyboard.press("Escape")
  expect(page.locator(WINDOW)).to_have_count(0)
  expect(head).to_be_focused()


def test_a_read_leaves_the_focus_on_the_message_that_had_it(lists_page):
  page, expect, stand, told = opened_room(lists_page, tab="messages")
  head = page.locator(f'{LATEST} [data-key="m4"] .nk-message-head')
  head.focus()
  told.messages = [*SAID[1:], said(6, "bruno/speo", "note", "The new one.")]
  next(each for each in stand.items["rooms"] if each["metadata"]["name"] == "ops")["status"]["topic"] = "room-other"
  rooms.read_again(page)
  expect(page.locator(LATEST)).to_contain_text("The new one.")
  expect(page.locator(PANELS["details"])).to_contain_text("room-other")
  expect(head).to_be_focused()


@pytest.mark.parametrize("may, status", [("apply delete", 200), ("get", 403)])
def test_who_may_not_read_the_messages_is_told_and_reads_the_rest(lists_page, may, status):
  page, expect, _, told = opened_room(lists_page, may=may, status=status, protocol="Talk at four moments only.", tab="messages")
  expect(page.locator(LATEST)).to_have_text("You may not read this room's messages. Ask an administrator for access.")
  expect(page.locator(LEAD)).to_have_text("Operations peers.")
  expect(page.locator(f"{SCREEN_AT} .nk-room-protocol")).to_have_text("Talk at four moments only.")
  assert len(told.asked) == (0 if status == 200 else 1)


def test_a_read_that_failed_is_said_and_tried_again(lists_page):
  page, expect, _, told = opened_room(lists_page, status=503, tab="messages")
  latest = page.locator(LATEST)
  expect(latest.get_by_role("button", name="Try again")).to_be_visible()
  expect(latest).not_to_contain_text("machine words")
  expect(page.locator(LEAD)).not_to_contain_text("no message")
  told.status = 200
  latest.get_by_role("button", name="Try again").click()
  expect(latest.locator(".nk-messages > li")).to_have_count(5)
  # One that fails later keeps what was read; one refused later keeps none.
  told.status = 503
  rooms.read_again(page)
  expect(latest.get_by_role("button", name="Try again")).to_be_visible()
  expect(latest.locator(".nk-messages > li")).to_have_count(5)
  told.status = 403
  rooms.read_again(page)
  expect(latest).to_contain_text("You may not read this room's messages.")
  expect(latest.locator(".nk-messages > li")).to_have_count(0)


@pytest.mark.parametrize("lang, words", [("en", "The room is not ready yet."), ("pt-BR", "A sala ainda não está pronta.")])
def test_a_room_not_open_yet_says_so_and_is_read_again_by_itself(lists_page, lang, words):
  """Just made, its Nereid opens it some seconds later (#4832): no failure, no button, no press."""
  def closed(page, stand, told):
    told.not_ready = 2
  page, expect, _, told = opened_room(lists_page, lang=lang, setup=closed, tab="messages")
  expect(page.locator(LATEST)).to_have_text(words)
  expect(page.locator(f"{LATEST} button")).to_have_count(0)
  expect(page.locator(f"{LATEST} [data-key]")).to_have_count(5, timeout=15_000)
  assert len(told.asked) == 3


def test_a_room_that_never_opens_ends_in_a_button(lists_page):
  """#4832: after its 40 tries by itself the card says it as a failure, which a press asks again."""
  def closed(page, stand, told):
    told.not_ready = 1000
    page.clock.install()
  page, expect, _, told = opened_room(lists_page, setup=closed, tab="messages")
  expect(page.locator(LATEST)).to_have_text("The room is not ready yet.")
  for _ in range(45):
    page.clock.run_for(3000)
    page.wait_for_timeout(60)
  again = page.locator(f"{LATEST} button", has_text="Try again")
  expect(again).to_be_visible()
  asked = len(told.asked)
  assert 35 <= asked <= 42
  told.not_ready = 0
  again.click()
  expect(page.locator(f"{LATEST} [data-key]")).to_have_count(5)


def test_a_refusal_stays_until_a_read_succeeds(lists_page):
  """can-i said yes and the messages' own route no: each refresh asks again, and the card never goes back to Reading meanwhile."""
  page, expect, _, told = opened_room(lists_page, status=403, tab="messages")
  latest = page.locator(LATEST)
  expect(latest).to_contain_text("You may not read this room's messages.")
  page.evaluate(f"""() => {{
    window.__said = [];
    const node = document.querySelector('nereus-reef-screen:not([hidden]) [data-panel="messages"] .nk-room-latest');
    new MutationObserver(() => window.__said.push(node.textContent)).observe(node, {{ childList: true, subtree: true, characterData: true }});
  }}""")
  for count in (2, 3):
    rooms.read_again(page)
    page.wait_for_function("() => true")
    expect(latest).to_contain_text("You may not read this room's messages.")
    until(page, lambda count=count: len(told.asked) == count)
  # The notice stays inside its panel.
  card, notice = page.locator(PANELS["messages"]).bounding_box(), latest.locator(".nk-notice").bounding_box()
  assert card["x"] < notice["x"] and notice["x"] + notice["width"] < card["x"] + card["width"]
  told.status = 200
  rooms.read_again(page)
  expect(latest.locator(".nk-messages > li")).to_have_count(5)
  page.wait_for_function("() => window.__said.length > 0 && !window.__said.some((each) => each.includes('Reading'))")


def test_a_right_that_was_not_answered_is_said_and_asked_again(lists_page):
  """can-i did not answer for the messages: nothing is being read, so nothing says it is."""
  state = {"fails": True}

  def answer(route):
    if state["fails"] and route.request.post_data_json.get("kinds") == "messages":
      return route.fulfill(status=503, json={"error": {"code": "Unavailable", "message": "machine words"}})
    return route.fallback()

  page, expect, _, told = opened_room(lists_page, setup=lambda page, *_: page.route("**/v1/authorization/can-i", answer), tab="messages")
  latest = page.locator(LATEST)
  expect(latest.get_by_role("button", name="Try again")).to_be_visible()
  expect(latest).not_to_contain_text("Reading the messages.")
  expect(latest).not_to_contain_text("machine words")
  assert told.asked == []
  state["fails"] = False
  latest.get_by_role("button", name="Try again").click()
  expect(latest.locator(".nk-messages > li")).to_have_count(5)


def test_a_slow_read_is_shown_though_the_screen_was_read_again_meanwhile(lists_page):
  """One at a time: the reads of the screen that come meanwhile ask for one more, at the end."""
  page, expect, _, told = opened_room(lists_page, setup=lambda _, __, told: setattr(told, "hold", True))
  until(page, lambda: len(told.waiting) == 1)
  for _ in range(3):
    rooms.read_again(page)
  assert len(told.asked) == 1
  told.answer_now()
  expect(page.locator(f"{LATEST} .nk-messages > li")).to_have_count(5)
  until(page, lambda: len(told.waiting) == 1)
  told.messages = SAID[:2]
  told.answer_now()
  expect(page.locator(f"{LATEST} .nk-messages > li")).to_have_count(2)
  assert (len(told.asked), told.waiting) == (2, [])


def test_another_room_is_read_at_once_and_the_one_left_asks_no_more_pages(lists_page):
  def setup(_, __, told):
    told.hold, told.messages, told.previous, told.pages = True, [], 90, {90: (SAID, None)}

  page, expect, _, told = opened_room(lists_page, setup=setup)
  until(page, lambda: len(told.waiting) == 1)
  page.evaluate("() => { location.hash = '#/rooms/rooms/billing'; }")
  until(page, lambda: len(told.waiting) == 2)
  told.answer_now()
  told.messages, told.previous = SAID[:1], None
  told.answer_now()
  expect(page.locator(f"{LATEST} .nk-messages > li")).to_have_count(1)
  assert told.asked == ["rooms/rooms/ops/messages?limit=10", "rooms/rooms/billing/messages?limit=10"]


def test_a_page_with_none_to_see_leads_to_the_one_before(lists_page):
  """What passed between others is left out of a page, which may then be empty and still have one before it."""
  def setup(_, __, told):
    told.messages, told.previous, told.pages = [], 90, {90: ([], 40), 40: (SAID[:2], None)}

  page, expect, _, told = opened_room(lists_page, setup=setup)
  expect(page.locator(f"{LATEST} .nk-messages > li")).to_have_count(2)
  expect(page.locator(LEAD)).to_have_text("Operations peers.")
  assert told.asked == [f"rooms/rooms/ops/messages?limit=10{more}" for more in ("", "&before=90", "&before=40")]


@pytest.mark.parametrize("lang, words", [("en", "None of its latest messages is one you can read."), ("pt-BR", "Nenhuma das últimas mensagens dela é uma que você possa ler.")])
@pytest.mark.parametrize("hidden", ["between others", "of a newer API"])
def test_a_room_whose_latest_cannot_be_shown_is_not_called_empty(lists_page, lang, words, hidden):
  def setup(_, __, told):
    if hidden == "between others":
      told.messages, told.previous, told.pages = [], 90, {at: ([], at - 10) for at in (90, 80, 70, 60)}
    else:
      told.messages = [{"id": "m1", "body": "another shape"}]

  page, expect, _, told = opened_room(lists_page, lang=lang, setup=setup, tab="messages")
  expect(page.locator(LATEST)).to_contain_text(words)
  expect(page.locator(LEAD)).to_have_text("Operations peers.")
  # A few pages and no more.
  assert len(told.asked) == (3 if hidden == "between others" else 1)


def test_all_the_agents_from_a_message_are_listed_with_nothing_to_filter(lists_page):
  page, expect, _, _ = opened_room(lists_page, tab="messages")
  agents = [{"agent": ref, "phase": "ready", "since": NOW, "heard": NOW, "owner": ref.split("/")[0], "tool": "claude", "holds": []} for ref in ("ana/doto", "bruno/speo")]
  page.route(re.compile(r"/v1/rooms/rooms/ops/agents$"), lambda route: route.fulfill(status=200, json={"items": agents}))
  page.locator(f'{LATEST} [data-key="m4"]').get_by_role("button", name=re.compile("Details of speo")).click()
  sheet = page.locator("dialog.nk-room-sheet")
  sheet.get_by_role("button", name="All agents").click()
  expect(sheet.locator(".nk-room-list > li")).to_have_count(2)
  expect(sheet.get_by_role("checkbox")).to_have_count(0)
  expect(sheet).not_to_contain_text("Tick agents")
  sheet.locator(".nk-room-open").first.click()
  expect(sheet.get_by_role("button", name=re.compile("^Show only"))).to_have_count(0)


@pytest.mark.parametrize("lang, words", [("en", "Operations peers. It has no message you can read."), ("pt-BR", "Operations peers. Ela não tem mensagem que você possa ler.")])
def test_a_room_with_no_message_says_so_once_they_were_read(lists_page, lang, words):
  page, expect, _, _ = opened_room(lists_page, messages=[], lang=lang)
  expect(page.locator(LEAD)).to_have_text(words)


def test_what_the_messages_and_the_protocol_hold_is_text(lists_page):
  page, expect, _, _ = opened_room(lists_page, messages=[said(1, "ana/doto", "note", MARKED)], protocol=f"{MARKED}\n\n- one\n- two")
  expect(page.locator(LATEST)).to_contain_text("<img src=x")
  protocol = page.locator(f"{SCREEN_AT} .nk-room-protocol")
  expect(protocol).to_have_text(f"{MARKED} - one - two")
  expect(protocol.locator("*")).to_have_count(0)
  expect(page.locator(f"{LATEST} img")).to_have_count(0)
  page.wait_for_function("() => window.__ran === undefined")


def test_a_long_protocol_is_folded_and_stays_open_across_a_read(lists_page):
  page, expect, stand, _ = opened_room(lists_page, protocol="\n".join(f"- rule {at}" for at in range(40)), tab="details")
  protocol, fold = page.locator(f"{SCREEN_AT} .nk-room-protocol"), page.locator(f'{SCREEN_AT} [data-id="fold protocol"]')
  expect(fold).to_have_text("Show all")
  page.wait_for_function(f"() => {{ const node = document.querySelector('{TEXT}'); return node.scrollHeight > node.clientHeight; }}")
  fold.click()
  expect(fold).to_have_attribute("aria-expanded", "true")
  next(each for each in stand.items["rooms"] if each["metadata"]["name"] == "ops")["status"]["topic"] = "room-other"
  rooms.read_again(page)
  expect(page.locator(PANELS["details"])).to_contain_text("room-other")
  expect(fold).to_have_text("Show less")
  expect(fold).to_be_focused()
  page.wait_for_function(f"() => {{ const node = document.querySelector('{TEXT}'); return node.scrollHeight <= node.clientHeight; }}")
  expect(protocol).to_contain_text("rule 39")


def test_a_room_with_no_protocol_of_its_own_says_whose_its_agents_get(lists_page):
  page, expect, _, _ = opened_room(lists_page, tab="details")
  card = page.locator(f"{SCREEN_AT} .nk-itab-block", has=page.get_by_role("heading", name="Protocol"))
  expect(card).to_contain_text("It has none of its own: an agent that joins gets the installation's.")
  # Nothing to unfold: the way to write one alone.
  expect(card.get_by_role("button")).to_have_text(["Edit protocol"])


def test_the_room_in_portuguese(lists_page):
  page, expect, _, _ = opened_room(lists_page, size=PHONE, lang="pt-BR", protocol="Talk.")
  hub = page.locator(f"{PANELS['overview']} .nk-itab-hub")
  expect(hub.locator(".nk-itab-hub-name > span:first-child")).to_have_text(["Mensagens", "Peers", "Detalhes"])
  expect(hub).to_contain_text("2 agentes aqui agora")
  expect(page.locator(f"{PANELS['details']} .nk-itab-block h2")).to_have_text(["Protocolo"])


EDITS = f'{SCREEN_AT} [data-act="edit protocol"]'
DIFF = ".reef-form-diff-lines"
HELD = "Talk at four moments only.\n\n- Claim: the issue you take."


def protocol_form(lists_page, protocol=HELD, **given):
  page, expect, stand, _ = opened_room(lists_page, protocol=protocol, tab="details", **given)
  page.locator(EDITS).click()
  sheet = page.locator(".nk-sheet").last
  expect(sheet.locator("textarea")).to_be_visible()
  return page, expect, stand, sheet


@pytest.mark.parametrize("lang, title, label", [("en", "Edit the protocol of ops", "Protocol"), ("pt-BR", "Editar o protocolo de ops", "Protocolo")])
@pytest.mark.parametrize("size", SIZES)
def test_the_protocol_is_edited_and_the_rest_of_the_room_stays(lists_page, size, lang, title, label):
  page, expect, stand, sheet = protocol_form(lists_page, size=size, lang=lang)
  before = dict(next(each for each in stand.items["rooms"] if each["metadata"]["name"] == "ops")["spec"])
  expect(sheet.locator(".nk-sheet-title")).to_have_text(title)
  area = sheet.get_by_label(label)
  expect(area).to_have_value(HELD)
  rooms.forms.fits(page, expect, sheet)
  rooms.deletes.shot(page, f"protocol-{lang}", size)
  # As text: what looks like markup is sent, and shown, as it was typed.
  area.fill(f"{MARKED}\n\n  - two spaces first\n- last")
  rooms.forms.save(sheet)
  expect(sheet).to_have_count(0)
  [(where, body)] = stand.put
  assert (where, body) == ("rooms/rooms/ops", {"spec": {**before, "protocol": f"{MARKED}\n\n  - two spaces first\n- last"}, "mustNotExist": False})
  text = page.locator(TEXT)
  expect(text).to_contain_text("two spaces first")
  expect(text.locator("*")).to_have_count(0)


def test_an_emptied_protocol_is_sent_empty_so_the_installations_is_used(lists_page):
  """The API keeps the Room's own when a write says nothing of it."""
  page, expect, stand, sheet = protocol_form(lists_page)
  sheet.locator("textarea").fill("")
  # Said before the save.
  expect(sheet.get_by_role("status").filter(has_text="installation")).to_have_text("Emptied: once saved, the agents of this room get the installation's protocol.")
  expect(sheet.locator(f"{DIFF} > del")).to_have_count(3)
  rooms.forms.save(sheet)
  expect(sheet).to_have_count(0)
  assert stand.put[0][1]["spec"]["protocol"] == ""
  expect(page.locator(SCREEN_AT)).to_contain_text("It has none of its own")


@pytest.mark.parametrize("lang, nothing", [("en", "Nothing yet."), ("pt-BR", "Nada ainda.")])
@pytest.mark.parametrize("size", SIZES)
def test_what_changes_is_shown_as_text_and_save_waits_for_a_change(lists_page, size, lang, nothing):
  page, expect, stand, sheet = protocol_form(lists_page, size=size, lang=lang)
  save, lines = sheet.locator('.nk-sheet-actions [data-act="ok"]'), sheet.locator(DIFF)
  expect(sheet.locator(".reef-form-diff-said")).to_have_text(nothing)
  expect(lines).to_be_hidden()
  expect(save).to_be_disabled()
  sheet.locator("textarea").fill(HELD.replace("four moments only.", f"two moments. {MARKED}"))
  expect(save).to_be_enabled()
  expect(lines.locator("> del")).to_have_text(["\u2212 Talk at four moments only."])
  expect(lines.locator("> ins")).to_have_text([f"+ Talk at two moments. {MARKED}"])
  expect(lines.locator("> p")).to_have_count(2)
  expect(lines.locator("> * > *")).to_have_count(0)
  rooms.forms.fits(page, expect, sheet)
  # Taken back by hand, a line's end more or less: no change again.
  sheet.locator("textarea").fill(f"{HELD}\n")
  expect(sheet.locator(".reef-form-diff-said")).to_have_text(nothing)
  expect(save).to_be_disabled()
  assert stand.put == []


def test_a_protocol_kept_with_a_break_at_its_end_is_not_changed_by_a_space(lists_page):
  page, expect, _, sheet = protocol_form(lists_page, protocol=f"{HELD}\n")
  sheet.locator("textarea").press("Control+End")
  sheet.locator("textarea").press_sequentially(" ")
  expect(sheet.locator("textarea")).to_have_value(f"{HELD}\n ")
  expect(sheet.locator(".reef-form-diff-said")).to_have_text("Nothing yet.")
  expect(sheet.locator('.nk-sheet-actions [data-act="ok"]')).to_be_disabled()


ASKS = {"en": ["Discard what you changed?", "What you typed is not saved.", "Keep editing", "Discard"],
        "pt-BR": ["Descartar o que você mudou?", "O que você digitou não foi salvo.", "Continuar editando", "Descartar"]}


@pytest.mark.parametrize("lang", sorted(ASKS))
@pytest.mark.parametrize("way", ["Escape", "Cancel", "close"])
def test_leaving_a_changed_protocol_asks_once_and_going_on_keeps_the_text(lists_page, lang, way):
  page, expect, stand, sheet = protocol_form(lists_page, lang=lang)
  sheet = page.locator(".nk-sheet")
  sheet.locator("textarea").fill("Mine.")
  title, line, stay, leave = ASKS[lang]
  asks = page.locator("dialog.nk-dialog")

  def go():
    if way == "Escape":
      page.keyboard.press("Escape")
    else:
      sheet.locator(f'[data-act="{way.lower()}"]').click()

  go()
  expect(asks).to_have_count(1)
  expect(asks.locator(".nk-dialog-title")).to_have_text(title)
  expect(asks.locator(".nk-dialog-text")).to_have_text(line)
  expect(asks.locator("button.cancel")).to_have_text(stay)
  expect(asks.locator("button.cancel")).to_be_focused()
  rooms.deletes.shot(page, f"leave-{lang}", DESKTOP)
  # Escape answers the question alone: the text is still there, with the focus.
  page.keyboard.press("Escape")
  expect(asks).to_have_count(0)
  expect(sheet.locator("textarea")).to_have_value("Mine.")
  expect(sheet.locator("textarea")).to_be_focused()
  go()
  expect(asks.locator('[data-act="ok"]')).to_have_text(leave)
  asks.locator('[data-act="ok"]').click()
  expect(sheet).to_have_count(0)
  expect(page.locator(EDITS)).to_be_focused()
  assert stand.put == []


def test_a_click_outside_a_changed_protocol_does_nothing_and_one_with_no_change_closes(lists_page):
  page, expect, _, sheet = protocol_form(lists_page)
  sheet = page.locator(".nk-sheet")
  sheet.locator("textarea").fill("Mine.")
  page.mouse.click(60, 500)
  # Taken back, the same click closes it, asking nothing: so the one before was taken and did nothing.
  expect(sheet.locator("textarea")).to_have_value("Mine.")
  expect(page.locator("dialog.nk-dialog")).to_have_count(0)
  sheet.locator("textarea").fill(HELD)
  page.mouse.click(60, 500)
  expect(sheet).to_have_count(0)
  expect(page.locator("dialog.nk-dialog")).to_have_count(0)


def test_the_comparison_of_a_long_text_is_bounded(lists_page):
  page, expect, _, sheet = protocol_form(lists_page)
  # Given at once: fill() types it through the browser's editor, about 27 s for this many lines.
  sheet.locator("textarea").evaluate("(node, text) => { node.value = text; node.dispatchEvent(new Event('input', { bubbles: true })); }", "\n".join(f"line {at}" for at in range(3000)))
  expect(sheet.locator(f"{DIFF} > *")).to_have_count(501)
  expect(sheet.locator(DIFF)).to_contain_text("more lines.")
  expect(sheet.locator(DIFF)).to_have_css("max-height", "320px")


def test_a_room_with_no_protocol_gets_one(lists_page):
  page, expect, stand, sheet = protocol_form(lists_page, protocol=None)
  expect(sheet.locator("textarea")).to_have_value("")
  sheet.locator("textarea").fill("Ours.")
  rooms.forms.save(sheet)
  expect(page.locator(TEXT)).to_have_text("Ours.")
  assert stand.put[0][1]["spec"]["protocol"] == "Ours."


def test_who_may_not_change_the_room_reads_its_protocol_and_sees_no_button(lists_page):
  page, expect, stand, _ = opened_room(lists_page, may="get delete", protocol=HELD, tab="details")
  expect(page.locator(TEXT)).to_be_visible()
  # Asked and answered no, so the absence is the answer's.
  assert any(each["verb"] == "apply" for each in stand.asked)
  expect(page.locator(EDITS)).to_have_count(0)


def test_a_protocol_too_long_is_refused_where_it_was_typed(lists_page):
  page, expect, stand, sheet = protocol_form(lists_page)
  sheet.locator("textarea").fill("a" * 2001)
  rooms.forms.save(sheet)
  expect(sheet.locator(".nk-field-error:visible")).to_have_text("It takes 2000 characters at most, and has 2001.")
  assert stand.put == []
  expect(sheet.locator("textarea")).to_have_value("a" * 2001)


@pytest.mark.parametrize("held, words", [
  ((403, {"error": {"code": "Forbidden", "message": "machine words"}}), "You may not do this: ask an administrator."),
  ((409, {"error": {"code": "Conflict", "message": "the room changed since it was read"}}), "the room changed since it was read"),
  ((503, {"error": {"code": "Unavailable", "message": "machine words"}}), "The API failed"),
])
def test_a_protocol_that_was_not_saved_says_why_and_keeps_the_text(lists_page, held, words):
  page, expect, stand, sheet = protocol_form(lists_page)
  stand.held = held
  sheet.locator("textarea").fill("Mine.\n- a rule")
  rooms.forms.save(sheet)
  rooms.forms.told(expect, sheet, words)
  expect(sheet.locator("textarea")).to_have_value("Mine.\n- a rule")
  assert next(each for each in stand.items["rooms"] if each["metadata"]["name"] == "ops")["spec"]["protocol"] == HELD


@pytest.mark.parametrize("lang, words", [("en", "It changed meanwhile: check it and save again."), ("pt-BR", "Houve uma mudança nesse meio-tempo: confira e salve de novo.")])
def test_a_protocol_changed_meanwhile_is_never_written_over_without_a_word(lists_page, lang, words):
  page, expect, stand, sheet = protocol_form(lists_page, lang=lang)
  sheet.locator("textarea").fill("Mine.")
  held = next(each for each in stand.items["rooms"] if each["metadata"]["name"] == "ops")
  held["spec"] = {**held["spec"], "protocol": f"Theirs. {MARKED}", "maxBytes": "128M"}
  rooms.forms.save(sheet)
  expect(sheet.locator('[role="alert"]')).to_have_text(words)
  assert stand.put == []
  expect(sheet.locator("textarea")).to_have_value("Mine.")
  # Compared with theirs from here, or a second Save would write over what nobody saw.
  expect(sheet.locator(f"{DIFF} > del")).to_have_text([f"\u2212 Theirs. {MARKED}"])
  expect(sheet.locator(f"{DIFF} > ins")).to_have_text(["+ Mine."])
  expect(sheet.locator(f"{DIFF} > * > *")).to_have_count(0)
  rooms.forms.save(sheet)
  expect(sheet).to_have_count(0)
  assert (stand.put[0][1]["spec"]["protocol"], stand.put[0][1]["spec"]["maxBytes"]) == ("Mine.", "128M")


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("size", SIZES)
def test_a_room_matches_its_baseline(lists_page, size, scheme):
  page, expect, _, _ = opened_room(lists_page, size=size, scheme=scheme, protocol="Talk at four moments only.\n\n- Claim: the issue you take and the files you will touch.\n- Ask: before a shared resource, with how long you need it.")
  expect(page.locator(f"{LATEST} .nk-messages > li")).to_have_count(5)
  baseline.matches(page, lists.name_of("item-tabs-room", size, scheme))


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("size", SIZES)
def test_the_edit_of_a_protocol_matches_its_baseline(lists_page, size, scheme):
  page, expect, _, sheet = protocol_form(lists_page, size=size, scheme=scheme)
  sheet.locator("textarea").fill(HELD.replace("four", "two") + "\n- Ask: before a shared resource, with how long you need it.")
  expect(sheet.locator(f"{DIFF} > ins")).to_have_count(2)
  sheet.locator(DIFF).scroll_into_view_if_needed()
  sheet.locator("textarea").evaluate("(node) => node.blur()")
  # The Room behind is at its top: where the press left it follows how far its messages were drawn by then.
  expect(page.locator(f"{LATEST} .nk-messages > li")).to_have_count(5)
  page.locator(TEXT).evaluate("(node) => { for (let each = node; each; each = each.parentElement) each.scrollTop = 0; }")
  baseline.matches(page, lists.name_of("item-tabs-protocol", size, scheme))
