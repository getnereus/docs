"""A live room's message says which program wrote it, and by which channel (#4627): a program, named or not, wears the gear and stands before the login
it ran with, and a small line under the name says Automation and the channel; a person's and an agent's message say the channel alone, and one that
declares nothing is drawn as before. All of it is what a sender says of itself, so it is only ever text, and no name passes for an agent, a person or
Triton. Drawn on the scripted stream of test_reef_rooms_live_browser.py, in English and pt-BR. NEREUS_UPDATE_BASELINES=1 writes the baselines again
(docs/agent/decks.md). Skips when there is no browser."""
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


sheets = load("reef_rooms_sheet_browser", HERE / "test_reef_rooms_sheet_browser.py")
live = sheets.live
lists_page, baseline, lists, m = live.lists_page, live.baseline, live.lists, live.m
PHONE, DESKTOP = live.PHONE, live.DESKTOP
# Agents of two owners, so each name says its own.
AGENTS = ("ana/coral", "ana/pearl", "bruno/thoe")
PROGRAM = m(201, "14:08", "ana", "note", "freeze merges to main: a batch of four pull requests. Nothing else merges until it is released.", via="cli", app="merge-queue")
PERSON = m(202, "14:12", "ana", "note", "The demo is at 15:00 today. Please leave the test cluster as it is until then.", via="cli")
AGENT = m(203, "14:15", "ana/coral", "note", "The batch's failure is fixed and pushed. The cluster is yours.", to="ana/pearl", via="mcp")
UNNAMED = m(204, "14:20", "ana", "note", "nightly backup finished: 3 databases, 0 errors", via="cli", unattended=True)
OLD = m(205, "14:26", "ana", "note", "A message kept before the change: it has neither field, so it shows as it always did.")
KINDS = [PROGRAM, PERSON, AGENT, UNNAMED, OLD]
WORDS = {"en": {"what": "Automation", "open": "Open", "answers": "Answers", "of": "ana's agent"}, "pt-BR": {"what": "Automação", "open": "Abrir", "answers": "Responde a", "of": "agente de ana"}}
BOTH = [("en", PHONE), ("en", DESKTOP), ("pt-BR", PHONE), ("pt-BR", DESKTOP)]


def opened(lists_page, kept=KINDS, size=PHONE, lang="en", scheme="light"):
  room = live.opened_room(lists_page, size, scheme, lang)
  sheets.Facts(room.page).kept = list(kept)
  return room.watch(kept, AGENTS)


def said(room, id):
  """What a message's mark is and what its head says: the mark's kind, whether it is a drawing, then the name, what follows it and the line under it."""
  return room.stream.locator(f'.nk-message[data-id="{id}"]').evaluate("""(node) => {
    const mark = node.querySelector('.nk-agent-mark'), head = node.querySelector('.nk-message-head');
    const text = (at) => head.querySelector(at)?.textContent ?? null;
    return [mark.dataset.who || 'agent', Boolean(mark.querySelector('svg')), text('.nk-agent-name'), text('.nk-agent-owner'), text('.nk-message-via')]; }""")


def head(room, id):
  return room.stream.locator(f'.nk-message[data-id="{id}"] > button.nk-message-head')


@pytest.mark.parametrize("lang, size", BOTH)
def test_each_of_the_five_kinds_says_who_wrote_it_and_by_which_channel(lists_page, lang, size):
  what = WORDS[lang]["what"]
  room = opened(lists_page, size=size, lang=lang)
  room.expect(room.stream.locator(".nk-message")).to_have_count(5)
  assert said(room, "m-0201") == ["program", True, "merge-queue", "ana", f"{what} · CLI"]
  assert said(room, "m-0202") == ["person", False, "ana", None, "CLI"]
  assert said(room, "m-0203") == ["agent", False, "coral", "ana", "MCP"]
  assert said(room, "m-0204") == ["program", True, "ana", None, f"{what} · CLI"]
  assert said(room, "m-0205") == ["person", False, "ana", None, None]
  live.whole(room.page, "the five kinds")


@pytest.mark.parametrize("lang, size", BOTH)
def test_the_name_of_a_message_s_head_says_the_words_drawn_in_their_order(lists_page, lang, size):
  words = WORDS[lang]
  room = opened(lists_page, size=size, lang=lang)
  for id, first, last in (("m-0201", "merge-queue ana", f"{words['what']} · CLI "), ("m-0202", "ana", "CLI "), ("m-0203", {"en": "coral ana to pearl ana Only the two agents and their owners see it.", "pt-BR": "coral ana para pearl ana Só os dois agentes e os donos deles a veem."}[lang], "MCP "),
                          ("m-0204", "ana", f"{words['what']} · CLI "), ("m-0205", "ana", "")):
    room.expect(head(room, id)).to_have_accessible_name(re.compile(rf"^{first} {last}{words['open']}$"))


def test_the_line_stands_under_the_name_and_over_the_text(lists_page):
  room = opened(lists_page)
  for id in ("m-0201", "m-0202", "m-0203", "m-0204"):
    name, via, text = [room.stream.locator(f'.nk-message[data-id="{id}"] {at}').bounding_box() for at in (".nk-message-head > .nk-agent-name", ".nk-message-via", ".nk-message-text")]
    assert abs(name["x"] - via["x"]) <= 1 and abs(text["x"] - via["x"]) <= 1, id
    assert name["y"] < via["y"] and via["y"] + via["height"] <= text["y"], id


def test_a_program_s_login_and_an_agent_s_owner_show_in_a_room_of_one_owner(lists_page):
  room = live.opened_room(lists_page)
  sheets.Facts(room.page).kept = KINDS
  room.watch(KINDS, ("ana/coral", "ana/pearl"))
  assert said(room, "m-0203")[2:4] == ["coral", "ana"]
  assert said(room, "m-0201")[2:4] == ["merge-queue", "ana"]


@pytest.mark.parametrize("lang, size", BOTH)
def test_a_person_who_wrote_in_claude_ai_says_so_and_its_details_too(lists_page, lang, size):
  """What Triton found (#4668) reaches the head from the API's answer, in the place of the channel."""
  room = opened(lists_page, [m(206, "14:10", "ana", "note", "Hello.", to="ana/coral", via="mcp", through="connector"), m(207, "14:11", "ana", "note", "Hello.", via="mcp")], size=size, lang=lang)
  assert said(room, "m-0206") == ["person", False, "ana", "ana", "claude.ai"]
  assert said(room, "m-0207") == ["person", False, "ana", None, "MCP"]
  head(room, "m-0206").click()
  room.expect(room.page.locator("dialog.nk-room-sheet [data-card='delivery'] dl")).to_contain_text({"en": "Sent throughclaude.ai", "pt-BR": "Enviada porclaude.ai"}[lang])


def test_no_name_of_a_program_passes_for_an_agent_a_person_or_triton(lists_page):
  names = ["coral", "ana", "triton", "ana/coral"]
  room = opened(lists_page, [m(210 + at, "14:10", "bruno", "note", "Hello.", via="api", app=name) for at, name in enumerate(names)])
  for at, name in enumerate(names):
    assert said(room, f"m-0{210 + at}") == ["program", True, name, "bruno", "Automation · API"]
  room.expect(room.stream.locator(".nk-message-agent")).to_have_count(0)


def test_an_agent_s_message_is_never_unattended_and_a_program_an_agent_ran_says_the_agent(lists_page):
  room = opened(lists_page, [m(220, "14:10", "ana/coral", "note", "Hello.", via="mcp", unattended=True), m(221, "14:11", "ana/coral", "note", "Hello.", via="cli", app="merge-queue")])
  assert said(room, "m-0220") == ["agent", False, "coral", "ana", "MCP"]
  assert said(room, "m-0221") == ["program", True, "merge-queue", "ana/coral", "Automation · CLI"]


def test_triton_s_own_decision_declares_nothing(lists_page):
  ask = m(230, "14:10", "ana/coral", "ask", "May I?", via="mcp")
  room = opened(lists_page, [ask, m(231, "14:12", "triton", "decided", "ask from ana/coral: ok", re="m-0230", via="cli", app="merge-queue", unattended=True)])
  assert said(room, "m-0231") == ["triton", True, "Triton", None, None]


def test_what_a_sender_declares_is_text_and_what_is_no_text_is_left_out(lists_page):
  markup = "<img src=x onerror=alert(1)>"
  room = opened(lists_page, [m(240, "14:10", "ana", "note", "Hello.", via=markup, app=markup), m(241, "14:11", "ana", "note", "Hello.", via={"a": 1}, app=["x"], unattended="yes"),
                             m(242, "14:12", "ana", "note", "Hello.", via="constructor", app=None, unattended=1)])
  assert said(room, "m-0240") == ["program", True, markup, "ana", f"Automation · {markup}"]
  assert said(room, "m-0241") == ["person", False, "ana", None, None]
  assert said(room, "m-0242") == ["person", False, "ana", None, "constructor"]
  room.expect(room.stream.locator("img")).to_have_count(0)


@pytest.mark.parametrize("lang", ["en", "pt-BR"])
def test_the_longest_name_is_whole_on_a_narrow_phone(lists_page, lang):
  long_name = "a" * 40 + "-" + "b" * 22
  room = opened(lists_page, [m(250, "14:10", "ana", "note", "Hello.", via="cli", app=long_name), m(251, "14:11", "ana/coral", "ok", "Yes.", re="m-0250", via="mcp")], (360, 740), lang)
  for scale in (1, 1.3):
    if scale != 1:
      room.page.evaluate(live.GROW, scale)
    live.whole(room.page, f"a long name at {scale}")
  # Whom it ran as stands over the line of the channel, and the time under it, at the end of the text.
  parts = [room.stream.locator(f'.nk-message[data-id="m-0250"] {at}').bounding_box() for at in (".nk-agent-owner", ".nk-message-via", ".nk-message-time")]
  assert all(over["y"] + over["height"] <= under["y"] + 0.5 for over, under in zip(parts, parts[1:])), parts


@pytest.mark.parametrize("lang, size", BOTH)
def test_the_details_say_the_same_as_the_conversation(lists_page, lang, size):
  words = WORDS[lang]
  room = opened(lists_page, size=size, lang=lang)
  box = room.page.locator("dialog.nk-room-sheet")
  person, through = {"en": ("Person", "Sent through"), "pt-BR": ("Pessoa", "Enviada por")}[lang]
  for id, kind, name, line, channel in (("m-0201", "program", "merge-queue", f"{words['what']} · ana", "CLI"), ("m-0202", "person", "ana", person, "CLI"), ("m-0203", None, "coral", words["of"], "MCP"),
                                        ("m-0204", "program", "ana", words["what"], "CLI"), ("m-0205", "person", "ana", person, None)):
    head(room, id).click()
    sender = box.locator(".nk-party").first
    room.expect(sender.locator(".nk-party-name")).to_have_text(name)
    room.expect(sender.locator(".nk-party-line")).to_have_text(line)
    # What the sender did not declare is no fact.
    room.expect(box.locator(".nk-field").filter(has_text=through)).to_have_text([f"{through}{channel}"] if channel else [])
    room.expect(sender.locator(f'.nk-agent-mark[data-who="{kind}"]' if kind else ".nk-agent-mark[data-hue]")).to_have_count(1)
    live.whole(room.page, f"the details of {id}")
    room.page.keyboard.press("Escape")
    room.expect(box).to_have_count(0)


@pytest.mark.parametrize("lang", ["en", "pt-BR"])
def test_an_answer_to_a_program_says_it_is_one(lists_page, lang):
  words = WORDS[lang]
  # More answers than one surface holds: the last stands on its own, and says whom it answers.
  many = [m(260 + at, "14:30", "ana/coral", "note", f"Seen {at}.", re="m-0201", via="mcp") for at in range(41)]
  room = opened(lists_page, [PROGRAM, *many], lang=lang)
  room.expect(room.stream.locator('.nk-message[data-id="m-0300"] .nk-message-ref')).to_have_text(re.compile(rf"^{words['answers']} merge-queue, ana \({words['what']}\): freeze"))
  head(room, "m-0300").click()
  room.expect(room.page.locator("dialog.nk-room-sheet .nk-field", has_text=words["answers"]).first).to_contain_text(f"merge-queue, ana, {words['what']}")


def test_an_answer_to_a_program_with_somebody_s_name_says_who_ran_it(lists_page):
  many = [m(311 + at, "14:30", "ana/coral", "note", f"Seen {at}.", re="m-0310", via="mcp") for at in range(41)]
  room = opened(lists_page, [m(310, "14:10", "bruno", "note", "Hello.", via="cli", app="ana"), *many])
  room.expect(room.stream.locator('.nk-message[data-id="m-0351"] .nk-message-ref')).to_have_text("Answers ana, bruno (Automation): Hello.")
  head(room, "m-0351").click()
  room.expect(room.page.locator("dialog.nk-room-sheet .nk-field", has_text="Answers").first).to_contain_text("ana, bruno, Automation")


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("size", [PHONE, DESKTOP])
def test_the_five_kinds_match_their_baseline(lists_page, size, scheme):
  room = opened(lists_page, size=size, scheme=scheme)
  room.still()
  room.page.mouse.move(0, 0)
  room.page.evaluate("() => document.activeElement.blur()")
  room.page.wait_for_timeout(1800)
  baseline.matches(room.page, lists.name_of("reef-rooms-live-source", size, scheme))
