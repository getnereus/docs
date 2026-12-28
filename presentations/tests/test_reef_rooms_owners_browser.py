"""A live room's messages repeat nothing (#4551): an agent's owner shows beside its name only while the room has agents of more than one, to the eye
and to a screen reader alike, and comes in place when a second one does, in the list of agents too (#4670); the details always say it. A direct message wears
the lock and whom it is to, and who sees it is said once, in its details and by the lock. Drawn on the scripted stream of
test_reef_rooms_live_browser.py, at 390 x 844 and 1440 x 900, in English and pt-BR. NEREUS_SHOTS=<folder> keeps a picture of one and of two owners.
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


searches = load("reef_rooms_search_browser", HERE / "test_reef_rooms_search_browser.py")
live, sheets = searches.live, searches.sheets
lists_page, m, p = searches.lists_page, live.m, live.p
PHONE, DESKTOP = live.PHONE, live.DESKTOP
ALONE = ("ana/doto", "ana/halia")
WORDS = {"en": {"only": "Only the two agents and their owners see it.", "direct": "Direct to halia", "open": "Open", "details": "Details of", "of": "ana's agent", "here": "2 agents here", "agent": "Details"},
  "pt-BR": {"only": "Só os dois agentes e os donos deles a veem.", "direct": "Direta para halia", "open": "Abrir", "details": "Detalhes de", "of": "agente de ana", "here": "2 agentes aqui", "agent": "Detalhes"}}
# A room of one owner: an ask with its answer, a person, Triton and a direct one.
SAID = [
  m(101, "14:02", "ana/doto", "claim", "The tests run on k3d-ops.", resources=["k3d-ops"], minutes=60),
  m(102, "14:05", "ana/halia", "ask", "May I take the registry for 20 min?"),
  m(103, "14:06", "ana/doto", "ok", "Yes.", re="m-0102"),
  m(104, "14:07", "triton", "decided", "ask from ana/halia: ok (ana/doto)", re="m-0102"),
  m(105, "14:08", "bruno", "note", "The base image is in the registry."),
  m(106, "14:09", "ana/doto", "note", "Do you still hold the registry?", to="ana/halia"),
]
SECOND = m(140, "14:34", "bruno/doto", "note", "I join from the billing team.")
BOTH = [("en", PHONE), ("en", DESKTOP), ("pt-BR", PHONE), ("pt-BR", DESKTOP)]
# The first text in sight, and where it is.
READ = """(box) => { const top = box.getBoundingClientRect().top;
  const text = [...box.querySelectorAll('.nk-message-text')].find((each) => each.getBoundingClientRect().bottom > top);
  return [text.closest('[data-id]').dataset.id, Math.round(text.getBoundingClientRect().top - top)]; }"""


def shot(room, name):
  if os.environ.get("NEREUS_SHOTS"):
    room.page.screenshot(path=str(pathlib.Path(os.environ["NEREUS_SHOTS"]) / f"{name}.png"))


def facts_of(room, kept):
  found = sheets.Facts(room.page)
  found.kept, found.agents = list(kept), [each for each in sheets.AGENTS if each["agent"] in ALONE]
  return found


def opened(lists_page, kept=SAID, agents=ALONE, size=PHONE, lang="en", scheme="light"):
  room = live.opened_room(lists_page, size, scheme, lang)
  facts_of(room, kept)
  return room.watch(kept, agents)


def owners(room, id=None):
  return room.stream.locator(f'.nk-message[data-id="{id}"] .nk-message-head > .nk-agent-owner' if id else ".nk-agent-owner")


def head(room, id):
  return room.stream.locator(f'.nk-message[data-id="{id}"] > button.nk-message-head')


def face(room, id):
  return room.stream.locator(f'.nk-message[data-id="{id}"] .nk-message-agent')


def reads_on(room, was):
  """The text that was first in sight is where it was."""
  room.page.wait_for_function("""([id, top]) => { const box = document.querySelector('.nk-room-stream');
    const text = box.querySelector(`.nk-message[data-id="${id}"] > .nk-message-text`);
    return Math.abs(text.getBoundingClientRect().top - box.getBoundingClientRect().top - top) <= 1; }""", arg=was)


@pytest.mark.parametrize("lang, size", BOTH)
def test_with_one_owner_no_message_says_it_to_the_eye_or_to_a_screen_reader(lists_page, lang, size):
  words = WORDS[lang]
  room = opened(lists_page, size=size, lang=lang)
  room.expect(room.stream.locator(".nk-message")).to_have_count(6)
  room.expect(owners(room)).to_have_count(0)
  room.expect(head(room, "m-0102")).to_have_accessible_name(re.compile(rf"^halia Ask .+ {words['open']}$"))
  room.expect(face(room, "m-0102")).to_have_accessible_name(f"{words['details']} halia")
  # An answer that comes later is drawn by the same rule.
  room.say(m(120, "14:30", "ana/doto", "note", "It is free again.", re="m-0102"))
  room.expect(head(room, "m-0120")).to_have_accessible_name(re.compile(rf"^doto Note .+ {words['open']}$"))
  room.expect(owners(room)).to_have_count(0)
  live.whole(room.page, "one owner")
  shot(room, f"one-owner-{size[0]}-{lang}")


@pytest.mark.parametrize("lang, size", BOTH)
def test_with_two_owners_each_with_an_agent_of_one_name_every_message_says_it(lists_page, lang, size):
  words = WORDS[lang]
  room = opened(lists_page, [*SAID, SECOND], (*ALONE, "bruno/doto"), size, lang)
  for id, owner in (("m-0101", "ana"), ("m-0102", "ana"), ("m-0103", "ana"), ("m-0106", "ana"), ("m-0140", "bruno")):
    room.expect(owners(room, id)).to_have_text(owner)
    room.expect(head(room, id)).to_have_accessible_name(re.compile(rf"^\w+ {owner} .+ {words['open']}$"))
  # A person and Triton have none; the sixth is of whom the direct one is to.
  room.expect(owners(room)).to_have_count(6)
  live.whole(room.page, "two owners")
  shot(room, f"two-owners-{size[0]}-{lang}")


@pytest.mark.parametrize("lang, size", BOTH)
def test_a_second_owner_that_comes_gives_every_name_its_own_and_the_place_of_reading_stays(lists_page, lang, size):
  words = WORDS[lang]
  # On a phone the kind beside this name goes to a line of its own once the owner stands between them.
  long_name = "ana/" + "a" * 21
  notes = [m(200 + at, "14:20", long_name, "note", f"Message {at}. " + "It has a few lines. " * 8) for at in range(40)]
  room = opened(lists_page, [*SAID, *notes], size=size, lang=lang)
  room.expect(owners(room)).to_have_count(0)
  # In the middle of a message, whose name is over the edge.
  room.scroll(1500)
  room.stream.evaluate("""(box) => { const top = box.getBoundingClientRect().top;
    const text = [...box.querySelectorAll('.nk-message-text')].find((each) => each.getBoundingClientRect().top > top + 60);
    box.scrollTop += text.getBoundingClientRect().top - top + 8; }""")
  room.still()
  was, height = room.stream.evaluate(READ), room.stream.evaluate("(box) => box.scrollHeight")
  head(room, was[0]).evaluate("(node) => node.focus({ preventScroll: true })")
  # Who only comes counts, before a word.
  room.say(p("bruno/doto", "ready"))
  room.expect(owners(room, "m-0102")).to_have_text("ana")
  room.expect(owners(room, was[0])).to_have_text("ana")
  room.expect(head(room, "m-0103")).to_have_accessible_name(re.compile(rf"^doto ana OK .+ {words['open']}$"))
  room.expect(face(room, "m-0102")).to_have_accessible_name(f"{words['details']} halia, ana")
  reads_on(room, was)
  room.page.wait_for_function("(id) => document.activeElement.closest('[data-id]')?.dataset.id === id", arg=was[0])
  if size == PHONE:
    room.page.wait_for_function("(least) => document.querySelector('.nk-room-stream').scrollHeight > least", arg=height)
  room.say(m(300, "14:34", "bruno/doto", "note", "I join from the billing team."))
  room.expect(owners(room, "m-0300")).to_have_text("bruno")
  # It leaves with no word more, and the names keep their owners while the screen is open.
  room.say(p("bruno/doto", "away"))
  room.expect(owners(room, "m-0102")).to_have_text("ana")
  reads_on(room, was)


def test_the_names_keep_their_owners_once_the_second_one_left_without_a_word(lists_page):
  room = opened(lists_page)
  room.say(p("bruno/doto", "ready"))
  room.expect(owners(room, "m-0101")).to_have_text("ana")
  room.say(p("bruno/doto", "away"), m(150, "14:34", "ana/halia", "note", "Alone again."))
  room.expect(owners(room, "m-0150")).to_have_text("ana")
  room.expect(owners(room, "m-0101")).to_have_text("ana")
  # In the other language they are drawn again, by the same rule.
  live.rooms.in_portuguese(room.page)
  room.expect(head(room, "m-0101")).to_have_accessible_name(re.compile("^doto ana .+ Abrir$"))


def test_an_owner_whose_agent_left_counts_while_its_message_is_drawn(lists_page):
  room = opened(lists_page, [*SAID, SECOND], ALONE)
  room.expect(owners(room, "m-0140")).to_have_text("bruno")
  room.expect(owners(room, "m-0101")).to_have_text("ana")


@pytest.mark.parametrize("lang, size", BOTH)
def test_the_details_always_say_the_owner_and_the_list_of_agents_with_several_alone(lists_page, lang, size):
  room = opened(lists_page, size=size, lang=lang)
  box = room.page.locator("dialog.nk-room-sheet")
  if size == DESKTOP:
    room.expect(room.screen.locator(".nk-room-agents .nk-agent-owner")).to_have_text(["ana", "ana"])
  head(room, "m-0102").click()
  room.expect(box.locator(".nk-room-read .nk-room-open-line")).to_have_text(WORDS[lang]["of"])
  # Its answers are messages: with one owner none says it.
  room.expect(box.locator(".nk-room-answers .nk-message")).to_have_count(2)
  room.expect(box.locator(".nk-room-answers .nk-agent-owner")).to_have_count(0)
  room.say(SECOND)
  room.expect(box.locator(".nk-room-answers .nk-agent-owner")).to_have_text(["ana"])
  box.locator('[data-key="close"]').click()
  if size == PHONE:
    room.expect(room.bar.locator(".nk-room-marks")).to_have_accessible_name(WORDS[lang]["here"])
    room.bar.locator(".nk-room-marks").click()
    room.expect(box.locator(".nk-room-list .nk-room-open")).to_have_count(2)
    room.expect(box.locator(".nk-room-list .nk-agent-owner")).to_have_text(["ana", "ana"])
    # What is on the line comes first in its name, then what a tap opens (WCAG 2.5.3).
    room.expect(box.locator(".nk-room-list .nk-room-open").first).to_have_accessible_name(re.compile(rf"^doto ana [^·]+ {WORDS[lang]['agent']}$"))
  else:
    room.screen.locator(".nk-room-agents button").first.click()
    room.expect(box.locator(".nk-sheet-body")).to_contain_text(WORDS[lang]["of"])


def test_with_one_owner_the_list_of_agents_and_the_bar_of_the_filter_say_none(lists_page):
  room = opened(lists_page, size=PHONE)
  box = room.page.locator("dialog.nk-room-sheet")
  room.bar.locator(".nk-room-marks").click()
  room.expect(box.locator(".nk-room-list .nk-agent-name")).to_have_text(["doto", "halia"])
  room.expect(box.locator(".nk-agent-owner")).to_have_count(0)
  box.locator('[data-key="pick ana/doto"]').click()
  room.expect(box.locator(".nk-sheet-actions")).to_have_text("Only dotoShow all")


def test_the_bar_of_the_filter_says_the_owner_when_the_list_does_for_one_that_left(lists_page):
  room = live.opened_room(lists_page, PHONE)
  facts_of(room, SAID).agents.append(sheets.agent("bruno/doto", "14:10", "14:10", phase="away"))
  room.watch(SAID, ALONE)
  box, bar = room.page.locator("dialog.nk-room-sheet"), room.screen.locator(".nk-stream-filter")
  room.bar.locator(".nk-room-marks").click()
  room.expect(box.locator(".nk-room-list .nk-agent-owner")).to_have_text(["ana", "ana"])
  box.locator('[data-key="pick ana/doto"]').click()
  room.expect(box.locator(".nk-sheet-actions")).to_have_text("Only doto (ana)Show all")
  room.expect(bar).to_contain_text("Only doto (ana)")
  # Opened again, the conversation's bar says the same while the agents are read once more.
  box.locator('[data-key="close"]').click()
  room.expect(box).to_have_count(0)
  room.page.route("**/ops/agents", lambda route: None)
  room.bar.locator(".nk-room-marks").click()
  room.expect(box.locator(".nk-room-means")).to_have_text("Reading.")
  room.say(m(150, "14:36", "ana/halia", "note", "One more."))
  room.expect(bar).to_contain_text("1 from others arrived")
  room.expect(bar).to_contain_text("Only doto (ana)")


ADMINS = {"en": "Only the two agents, their owners and the administrators see it.", "pt-BR": "Só os dois agentes, os donos deles e os administradores a veem."}


@pytest.mark.parametrize("sender", ["ana/doto", "nereus/galene"])
@pytest.mark.parametrize("lang, size", BOTH)
def test_a_direct_message_wears_the_lock_and_whom_it_is_to_and_its_details_say_once_who_sees_it(lists_page, lang, size, sender):
  words, several = WORDS[lang], sender.startswith("nereus")
  only = ADMINS[lang] if several else words["only"]
  room = opened(lists_page, [*SAID[:-1], m(106, "14:09", sender, "note", "Do you still hold the registry?", to="ana/halia")], size=size, lang=lang)
  message = room.stream.locator('.nk-message[data-id="m-0106"]')
  room.expect(message.locator(".nk-message-note")).to_have_text(words["direct"] + (" ana" if several else ""))
  lock = message.get_by_role("img", name=only, exact=True)
  room.expect(lock).to_be_visible()
  room.expect(lock).to_have_attribute("title", only)
  room.expect(room.stream).not_to_contain_text(only)
  head(room, "m-0106").click()
  box = room.page.locator("dialog.nk-room-sheet")
  room.expect(box.get_by_text(only, exact=True)).to_have_count(1)
  room.expect(box.get_by_text(only, exact=True)).to_be_visible()
  # The recipient's owner is said there always, as the sender's is.
  room.expect(box.locator(".nk-fact", has_text=only)).to_contain_text(f"halia, {words['of']}, ")
  live.whole(room.page, "a direct message")


@pytest.mark.parametrize("lang, size", BOTH)
def test_the_other_names_say_their_owner_by_the_same_rule_and_in_place(lists_page, lang, size):
  """Whom a message is to, whom it answers, and who came or left."""
  words = WORDS[lang]
  answers, came = {"en": ("Answers", "came"), "pt-BR": ("Responde a", "chegou")}[lang]
  # More answers than one surface holds: the last stands on its own, and says whom it answers.
  many = [m(200 + at, "14:20", "ana/doto", "note", f"Answer {at}.", re="m-0102") for at in range(41)]
  room = opened(lists_page, [*SAID, *many], size=size, lang=lang)
  room.say(p("ana/clio", "ready"))
  quoted = room.stream.locator('.nk-message[data-id="m-0240"] .nk-message-ref')
  direct, event = room.stream.locator('.nk-message[data-id="m-0106"] .nk-message-note'), room.stream.locator(".nk-message-event .nk-message-said").first
  room.expect(quoted).to_have_text(f"{answers} halia: May I take the registry for 20 min?")
  room.expect(direct).to_have_text(words["direct"])
  room.expect(event).to_have_text(f"clio {came}")
  room.say(p("bruno/doto", "ready"))
  room.expect(quoted).to_have_text(f"{answers} halia ana: May I take the registry for 20 min?")
  room.expect(direct).to_have_text(words["direct"] + " ana")
  room.expect(event).to_have_text(f"clio ana {came}")
  room.expect(room.stream.locator(".nk-message-event .nk-message-said").nth(1)).to_have_text(f"doto bruno {came}")
  # Each on one line still.
  room.page.wait_for_function("""() => [...document.querySelectorAll('.nk-message-event, [data-id="m-0106"] .nk-message-note')].every((each) => each.offsetHeight < 40)""")
  live.whole(room.page, "the other names")


@pytest.mark.parametrize("older, shown", [("ana/halia", None), ("bruno/thoe", "ana")])
def test_the_earlier_messages_and_a_result_of_the_search_bring_an_owner_or_none(lists_page, older, shown):
  kept = [m(400 + at, "14:20", "ana/doto", "note", f"Message {at}.") for at in range(30)]
  before = [m(300 + at, "13:20", older if at == 5 else "ana/halia", "note", f"Old {at}{', on harbor' if at == 5 else ''}.") for at in range(40)]
  room = live.opened_room(lists_page)
  facts_of(room, [*before, *kept])
  searches.Kept(room.page, [*before, *kept]).stops = 300
  room.watch(kept, ALONE)
  room.expect(owners(room)).to_have_count(0)
  room.page.locator("#jump-open:visible").click()
  room.screen.locator(".nk-stream-search input").fill("harbor")
  found = room.stream.locator('[aria-current="true"]')
  room.expect(found).to_have_attribute("data-id", "m-0305")
  room.expect(found.locator(".nk-agent-owner")).to_have_text(["bruno"] if shown else [])
  room.expect(owners(room, "m-0304")).to_have_text([shown] if shown else [])


@pytest.mark.parametrize("older, shown", [("ana/halia", None), ("bruno/thoe", "ana")])
def test_the_page_before_brings_its_owner_to_the_names_under_it(lists_page, older, shown):
  kept = [m(400 + at, "14:20", "ana/doto", "note", f"Message {at}.") for at in range(30)]
  before = [m(390 + at, "13:20", older, "note", f"Old {at}.") for at in range(10)]
  room = live.opened_room(lists_page)
  facts_of(room, [*before, *kept])
  searches.Kept(room.page, [*before, *kept]).stops = 390
  room.watch(kept, ALONE)
  room.scroll(0)
  was = room.stream.evaluate(READ)
  room.screen.locator(".nk-room-earlier").click()
  room.expect(room.stream.locator('.nk-message[data-id="m-0390"]')).to_be_attached()
  room.expect(owners(room, "m-0400")).to_have_text([shown] if shown else [])
  reads_on(room, was)
