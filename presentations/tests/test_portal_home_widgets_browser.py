"""The widgets a Reef declares on the Home, and the gallery that offers them (#4853, ADR 0050; home-widgets.js and home-gallery.js; the
approved mockup docs/specs/portal-pattern/home.html), in the real portal on a stand-in API: each shape at each size, folded, in each
state and language, a hostile declaration, a read refused after the list offered it, the list not read, the polling, what asks in
Attention's sum, and the gallery by the pointer, the keys and a phone's back. Week and Today are the ones of reefs/usage/widgets.yaml.
Their pictures are here too (NEREUS_UPDATE_BASELINES=1 writes them again, docs/agent/decks.md). NEREUS_SHOTS=<folder> keeps a picture
of each state. Skips when there is no browser."""
import importlib.machinery
import importlib.util
import json
import pathlib
import re
import threading

import pytest
import yaml

HERE = pathlib.Path(__file__).resolve().parent
loader = importlib.machinery.SourceFileLoader("portal_home_cards", str(HERE / "test_portal_home_cards_browser.py"))
cards = importlib.util.module_from_spec(importlib.util.spec_from_loader("portal_home_cards", loader))
loader.exec_module(cards)
arrange, home, navigation, baseline, sheets = cards.arrange, cards.home, cards.navigation, cards.baseline, cards.sheets
portal_page, still_page = home.portal_page, home.still_page

LIST, WEEKLY, ITEMS, ROOMS = "/v1/portal/widgets", "/v1/usage/windows/weekly", "/v1/board/items", "/v1/rooms/rooms"
KEY = f"nereus.home.ana.{cards.ACME}"
DOWN = home.DOWN
USAGE = {"reef": "usage", "tab": "Usage", "element": "nereus-usage", "module": "usage.js", "icon": "gauge"}
WEEK_ANSWER = {"name": "weekly", "ready": True, "week": {"used": 50, "forecast": 88, "pace": "steady"}, "today": {"spent": 13, "goal": 14, "left": 1, "side": "within"}}


def declared(reef):
  """The widgets of a Reef's own contract, as the list names them."""
  found = yaml.safe_load((HERE.parents[2] / "reefs" / reef / "widgets.yaml").read_text())["spec"]["widgets"]
  return [{**each, "name": f"{reef}/{each['name']}", "reef": reef} for each in found]


def phase(value, tone, pt):
  return {"value": value, "tone": tone, "label": {"en": value, "pt-BR": pt}}


STATES = {
  "name": "environment/states", "reef": "environment", "title": {"en": "Environments", "pt-BR": "Ambientes"}, "about": {"en": "The Environments you may read, by state.", "pt-BR": "Os Ambientes que você pode ler, por estado."},
  "sizes": ["S", "M", "L"], "read": "environment/environments", "draw": "states", "by": "phase", "unit": {"en": "Environments", "pt-BR": "Ambientes"}, "empty": {"en": "No Environment yet.", "pt-BR": "Ainda não há Ambientes."},
  "fields": [{"id": "phase", "path": ".status.phase", "options": [phase("Ready", "ok", "Pronto"), phase("Provisioning", "quiet", "Em preparo"), phase("Expired", "attention", "Expirado"), phase("Failed", "failed", "Falhou")]}],
}
HERE_NOW = {
  "name": "rooms/here", "reef": "rooms", "title": {"en": "Rooms", "pt-BR": "Salas"}, "about": {"en": "The Rooms you may read.", "pt-BR": "As Salas que você pode ler."}, "sizes": ["S", "M", "L"], "read": "rooms/rooms", "draw": "list",
  "unit": {"en": "you may read", "pt-BR": "que você pode ler"}, "empty": {"en": "No Room yet.", "pt-BR": "Ainda não há Salas."}, "fields": [{"id": "about", "path": ".spec.about"}], "row": [{"en": "{name}"}, {"en": "{about}"}],
}
ASKS = {
  "name": "board/reviews", "reef": "board", "title": {"en": "Reviews", "pt-BR": "Revisões"}, "about": {"en": "The reviews that wait for you.", "pt-BR": "As revisões que esperam por você."}, "sizes": ["M", "L"], "read": "board/items", "draw": "list", "asks": True,
  "unit": {"en": "wait for you", "pt-BR": "esperam por você"}, "empty": {"en": "No review waits.", "pt-BR": "Nenhuma revisão espera."}, "fields": [{"id": "title", "path": ".spec.title"}], "row": [{"en": "{title}"}],
}
OURS = [{"name": "authorization/approvals", "reef": "authorization", "builtIn": True, "title": {"en": "Approvals"}, "about": {"en": "The approvals that wait for you.", "pt-BR": "As aprovações que esperam por você."}, "sizes": ["M", "L"]}]
ALL = [*declared("usage"), STATES, HERE_NOW, ASKS, *OURS]
MANY_ROOMS = (200, {"items": [{"metadata": {"name": name}, "spec": {"about": f"Agents of {name}"} if at % 2 else {}} for at, name in enumerate(["shop", "platform", "billing", "web", "checkout", "search", "data", "edge", "mail", "docs", "labs", "ops"])]})
PHASES = (200, {"items": [home.environment(f"env-{at}", each) for at, each in enumerate([*["Ready"] * 10, "Provisioning", "Failed"])]})
# None of these is for the card Not ready, which counts a Failed one.
CALM = (200, {"items": [home.environment(f"env-{at}", "Ready" if at else "Provisioning") for at in range(12)]})
REVIEWS = (200, {"items": [{"metadata": {"name": "r-1"}, "spec": {"title": "Change the price of Ana Example"}}, {"metadata": {"name": "r-2"}, "spec": {"title": "A new logo"}}]})


def group(name, width, *placed):
  return {"name": name, "width": width, "cards": [{"card": card, "size": size} for card, size in placed]}


BOARD = [
  group("Needs you", "whole", ("portal/attention", "L"), ("board/reviews", "M")),
  group("Usage", "two-thirds", ("usage/week", "M"), ("usage/today", "M")), group("Platform", "one-third", ("environment/states", "M")), group("", "whole", ("rooms/here", "L")),
]
SMALL = [group("Small", "whole", ("usage/week", "S"), ("usage/today", "S"), ("environment/states", "S"), ("rooms/here", "S"))]


def state(widgets=None, weekly=(200, WEEK_ANSWER), **more):
  answers = {**home.api(), LIST: (200, {"items": ALL}) if widgets is None else widgets, WEEKLY: weekly, home.ENVIRONMENTS: CALM, ROOMS: MANY_ROOMS, ITEMS: REVIEWS}
  return {"api": {**answers, **more}, "status": home.WELL}


def board(opened, groups=BOARD, answers=None, size="desktop", **more):
  """The Home of a person who arranged theirs so; none, with groups None."""
  return cards.opened_cards(opened, answers or state(), size, places=None, kept={KEY: {"groups": groups}} if groups else None, **more)


def card(page, name):
  return page.locator(f"#home-{name.replace('/', '_')}")


def chip(page, name):
  return card(page, name).locator(".nk-state-chip")


def asked(page, path):
  return page.stand.asked.count(path)


def round_of(page, expect):
  """One round of the Home's reads, drawn."""
  page.clock.run_for(31_000)
  expect(page.locator("#home-split:not([data-loading])")).to_be_visible()
  page.wait_for_timeout(300)


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("size", home.SIZES)
def test_each_shape_is_drawn_from_its_declaration(portal_page, size, scheme):
  opened, expect = portal_page
  page = board(opened, answers=state(**{home.ENVIRONMENTS: PHASES}), size=size, scheme=scheme)
  expect(page.locator("#home .home-card h3 .nk-card-name")).to_have_text(["Reviews", "Week", "Today", "Environments", "Rooms"])
  week, today, states, rooms = (card(page, name) for name in ("usage/week", "usage/today", "environment/states", "rooms/here"))
  expect(week.locator(".home-figure")).to_have_text("50% used")
  expect(chip(page, "usage/week")).to_have_text("Steady")
  expect(chip(page, "usage/week")).to_have_attribute("data-tone", "ok")
  expect(week).to_contain_text("Forecast 88%")
  expect(today.locator(".home-figure")).to_have_text("+13 of +14")
  expect(today).to_contain_text("1 left for today")
  track, fill = (today.locator(at).bounding_box()["width"] for at in (".nk-meter", ".nk-meter-fill"))
  assert abs(fill / track - 13 / 14) < 0.02
  expect(states.locator(".home-figure")).to_have_text("12 Environments")
  expect(chip(page, "environment/states")).to_have_text("1 Failed")
  expect(states.locator(".home-legend li")).to_have_text(["Ready 10", "Provisioning 1", "Failed 1"])
  expect(states.locator(".home-states span")).to_have_count(3)
  expect(rooms.locator(".home-count")).to_have_text("12")
  expect(rooms.locator(".home-row")).to_have_count(10)
  expect(rooms.locator(".home-row").nth(1)).to_have_text("platformAgents of platform")
  expect(rooms.locator(".home-row").first).to_have_text("shop")
  expect(rooms.locator(".home-foot")).to_contain_text("and 2 more")
  home.fits(page)
  navigation.shot(page, f"widgets-{home.SIZES[size][0]}-{scheme}")


def test_small_is_the_figure_and_the_state_alone(portal_page):
  opened, expect = portal_page
  page = board(opened, SMALL)
  expect(card(page, "usage/week").locator(".nk-card-body")).to_have_text("50% used")
  expect(chip(page, "usage/week")).to_have_text("Steady")
  expect(card(page, "usage/today").locator(".nk-card-body")).to_have_text("+13 of +14")
  expect(page.locator("#home .nk-meter, #home .home-legend, #home .home-row, #home .home-foot")).to_have_count(0)
  expect(card(page, "environment/states").locator(".nk-card-body")).to_have_text("12 Environments")
  expect(card(page, "rooms/here").locator(".home-count")).to_have_text("12")
  home.fits(page)
  navigation.shot(page, "widgets-small")


def test_medium_lists_three_rows_and_a_size_no_longer_offered_takes_the_next_smaller(portal_page):
  opened, expect = portal_page
  page = board(opened, [group("", "whole", ("rooms/here", "M"), ("usage/today", "L"))])
  expect(card(page, "rooms/here").locator(".home-row")).to_have_count(3)
  expect(card(page, "rooms/here").locator(".home-foot")).to_contain_text("and 9 more")
  expect(card(page, "usage/today")).to_have_attribute("data-span", "M")


def test_folded_a_card_says_its_figure_and_state_or_its_first_item_and_stays_folded(portal_page):
  opened, expect = portal_page
  page = board(opened)
  for name in ("usage/week", "rooms/here"):
    card(page, name).locator(".nk-card-toggle").click()
  for again in (False, True):
    if again:
      page.reload()
    expect(card(page, "usage/week").locator(".nk-card-body")).to_be_hidden()
    expect(card(page, "usage/week").locator(".nk-card-summary:not(.home-from)")).to_have_text("50% used")
    expect(chip(page, "usage/week")).to_have_text("Steady")
    expect(card(page, "rooms/here").locator(".nk-card-toggle")).to_contain_text("12")
    expect(card(page, "rooms/here").locator(".nk-card-summary:not(.home-from)")).to_have_text("shop")
  navigation.shot(page, "widgets-folded")


def test_the_widgets_and_the_gallery_speak_portuguese(portal_page):
  opened, expect = portal_page
  page = board(opened, locale="pt-BR")
  expect(card(page, "usage/week").locator(".nk-card-name")).to_have_text("Semana")
  expect(card(page, "usage/week").locator(".home-figure")).to_have_text("50% usados")
  expect(card(page, "usage/week")).to_contain_text("Previsão de 88%")
  expect(chip(page, "usage/today")).to_have_text("Dentro do limite")
  expect(card(page, "environment/states").locator(".home-legend li")).to_have_text(["Pronto 11", "Em preparo 1"])
  expect(page.locator(".home-part")).to_have_text(["Board · Revisões: 2"])
  page.locator("#home-arrange").click()
  page.get_by_role("button", name="Adicionar widget").click()
  gallery = page.get_by_role("dialog", name="Adicionar widget")
  expect(gallery.locator("li", has_text="Semana").first).to_contain_text("Quanto da semana foi usado e o ritmo.")
  expect(gallery.locator("li", has_text="Aprovações").first).to_contain_text("As aprovações que esperam por você.")
  expect(gallery.get_by_role("button", name="Remover Semana, Usage")).to_be_visible()
  home.fits(page)
  navigation.shot(page, "gallery-pt")


@pytest.mark.parametrize("answer", ["null", "not found"])
def test_with_nothing_to_show_yet_a_card_says_its_own_sentence(portal_page, answer):
  opened, expect = portal_page
  found = (200, {**WEEK_ANSWER, "week": None, "today": None}) if answer == "null" else (404, {"error": {"code": "NotFound", "message": "no window"}})
  page = board(opened, answers=state(weekly=found, **{home.ENVIRONMENTS: (200, {"items": []}), ITEMS: (200, {"items": []})}))
  expect(card(page, "usage/week").locator(".nk-card-body")).to_contain_text("No reading of this week yet.")
  expect(chip(page, "usage/week")).to_have_count(0)
  expect(card(page, "environment/states")).to_contain_text("No Environment yet.")
  # What asks, with nothing waiting, is no card, and Attention may say so.
  expect(card(page, "board/reviews")).to_have_count(0)
  expect(page.locator(".home-said")).to_have_text("Nothing needs you")


def test_not_read_says_so_with_no_old_figure_and_its_time_and_try_again_reads_it(portal_page):
  opened, expect = portal_page
  page = board(opened, clock=True)
  expect(card(page, "usage/week").locator(".home-figure")).to_have_text("50% used")
  page.stand.api[WEEKLY] = DOWN
  round_of(page, expect)
  week = card(page, "usage/week")
  expect(chip(page, "usage/week")).to_have_text("Not read")
  expect(week).to_contain_text("The usage Reef did not answer.")
  expect(week).to_contain_text(re.compile("Last read .+"))
  expect(week).not_to_contain_text("50%")
  # The others are as they were, and the line of the Home is not this card's.
  expect(card(page, "environment/states").locator(".home-figure")).to_have_text("12 Environments")
  navigation.shot(page, "widgets-not-read")
  week.locator(".nk-card-toggle").click()
  expect(week.locator(".nk-card-body")).to_be_hidden()
  expect(chip(page, "usage/week")).to_have_text("Not read")
  week.locator(".nk-card-toggle").click()
  page.stand.api[WEEKLY] = (200, {"object": WEEK_ANSWER})
  week.get_by_role("button", name="Try again").click()
  expect(week.locator(".home-figure")).to_have_text("50% used")


def test_a_read_refused_after_the_list_offered_it_takes_the_card_off_and_out_of_the_gallery(portal_page):
  opened, expect = portal_page
  page = board(opened, clock=True)
  expect(card(page, "usage/week")).to_be_visible()
  page.stand.api[WEEKLY] = home.REFUSED
  page.stand.api[ITEMS] = home.REFUSED
  round_of(page, expect)
  for name in ("usage/week", "usage/today", "board/reviews"):
    expect(card(page, name)).to_have_count(0)
  expect(page.locator(".home-said")).to_have_text("Nothing needs you")
  expect(page.locator(".home-group-title:not([hidden])")).to_have_text(["Needs you", "Platform"])
  page.locator("#home-arrange").click()
  page.get_by_role("button", name="Add widget").click()
  gallery = page.locator("dialog.home-gallery")
  expect(gallery.locator("h4", has_text="Environments")).to_be_visible()
  expect(gallery.get_by_text(re.compile("Week|Usage|Reviews"))).to_have_count(0)
  # It is still the person's: it comes back with the right to read it.
  page.keyboard.press("Escape")
  page.get_by_role("button", name="Done", exact=True).click()
  page.stand.api[WEEKLY] = (200, WEEK_ANSWER)
  home.read_again(page)
  expect(card(page, "usage/week").locator(".home-figure")).to_have_text("50% used")


@pytest.mark.parametrize("answer", ["down", "no such route", "no list"])
def test_with_the_list_not_read_the_portal_s_cards_are_as_ever_and_a_placed_widget_keeps_its_place(portal_page, answer):
  opened, expect = portal_page
  found = {"down": DOWN, "no such route": (404, {}), "no list": (200, {})}[answer]
  answers = state(found, **{home.DECIDABLE: (200, {"items": home.WAITING})})
  groups = [group("Mine", "whole", ("portal/attention", "L"), ("usage/week", "L"), ("authorization/approvals", "M"))]
  page = board(opened, groups, answers)
  expect(page.locator(".home-said")).to_have_text("2 need your attention")
  expect(home.rows(page, "approvals")).to_have_count(2)
  week = card(page, "usage/week")
  expect(week.locator(".nk-card-name")).to_have_text("Week")
  expect(week.locator(".home-from")).to_have_text("Usage")
  expect(week.locator(".nk-state-chip")).to_have_text("Not read")
  expect(week).to_contain_text("The list of widgets was not read.")
  navigation.shot(page, "widgets-list-not-read")
  # Arrange names it, never as one that is gone, and what the person changes keeps it and its size.
  page.locator("#home-arrange").click()
  assert arrange.shape(page) == [["Mine", "Attention", "Week", "Approvals"]]
  expect(page.locator(".nk-group-card", has_text="Week")).to_contain_text("Usage · Not read")
  expect(page.locator(".nk-groups")).not_to_contain_text("Not available")
  arrange.handle(page, "Approvals").focus()
  page.keyboard.press("ArrowUp")
  assert arrange.kept(page)[KEY]["groups"][0]["cards"][2] == {"card": "usage/week", "size": "L"}
  # Opening the gallery reads an unread list by itself: the answer changes only once that read is over.
  with page.expect_response(lambda response: response.url.endswith(LIST)):
    page.get_by_role("button", name="Add widget").click()
  gallery = page.locator("dialog.home-gallery")
  expect(gallery.locator("h4", has_text="Approvals")).to_be_visible()
  expect(gallery).to_contain_text("What the Reefs offer was not read.")
  page.stand.api[LIST] = (200, {"items": ALL})
  gallery.get_by_role("button", name="Try again").click()
  expect(gallery.get_by_role("button", name="Remove Week, Usage")).to_be_visible()
  expect(gallery.get_by_role("button", name="Done", exact=True)).to_be_focused()
  gallery.get_by_role("button", name="Done", exact=True).click()
  page.get_by_role("button", name="Done", exact=True).click()
  expect(week.locator(".home-figure")).to_have_text("50% used")


def test_week_and_today_cost_one_request_a_round_and_none_in_the_background(portal_page):
  opened, expect = portal_page
  page = board(opened, clock=True)
  expect(card(page, "usage/today").locator(".home-figure")).to_be_visible()
  assert (asked(page, WEEKLY), asked(page, LIST)) == (1, 1)
  for at in range(2, 5):
    round_of(page, expect)
    assert (asked(page, WEEKLY), asked(page, LIST)) == (at, 1)
  page.evaluate("() => Object.defineProperty(document, 'visibilityState', { configurable: true, get: () => 'hidden' })")
  round_of(page, expect)
  round_of(page, expect)
  assert asked(page, WEEKLY) == 4


def test_a_widget_nobody_placed_is_not_read_and_a_new_person_gains_none(portal_page):
  opened, expect = portal_page
  page = board(opened, None, state([200, {"items": [*declared("usage"), STATES]}]))
  expect(page.locator(".home-said")).to_have_text("Nothing needs you")
  page.wait_for_timeout(300)
  assert arrange.drawn(page) == [["Needs you", "Attention"]]
  assert asked(page, WEEKLY) == 0


def test_a_slow_widget_delays_no_other_card(portal_page):
  opened, expect = portal_page
  held = threading.Event()

  def slow(_path):
    held.wait(8)
    return 200, "application/json", json.dumps(WEEK_ANSWER).encode()

  page = board(opened, answers=state(**{WEEKLY: slow, home.DECIDABLE: (200, {"items": home.WAITING})}))
  expect(page.locator(".home-said")).to_have_text("4 need your attention")
  expect(card(page, "environment/states").locator(".home-figure")).to_have_text("12 Environments")
  expect(card(page, "usage/week").locator("[data-loading]")).to_be_visible()
  held.set()
  expect(card(page, "usage/week").locator(".home-figure")).to_have_text("50% used")


def test_what_asks_is_in_attention_s_sum_and_leads_to_its_card(portal_page):
  opened, expect = portal_page
  page = board(opened, answers=state(**{home.DECIDABLE: (200, {"items": home.WAITING})}))
  expect(page.locator(".home-said")).to_have_text("4 need your attention")
  expect(page.locator(".home-part")).to_have_text(["2 approvals", "Board · Reviews: 2"])
  page.locator("button.home-part").click()
  expect(card(page, "board/reviews")).to_be_focused()
  page.stand.api[ITEMS] = DOWN
  home.read_again(page)
  # A Reef that does not answer is named, and never hides what the portal counted.
  expect(page.locator(".home-said")).to_have_text("2 need your attention")
  expect(page.locator(".home-parts")).to_contain_text("Board · Reviews not read")
  # Taken off, it is in the sum all the same.
  page.stand.api[ITEMS] = REVIEWS
  home.read_again(page)
  page.locator("#home-arrange").click()
  page.locator('[data-of="w:board/reviews"][data-act="handle"]').focus()
  page.keyboard.press("Delete")
  page.get_by_role("button", name="Done", exact=True).click()
  expect(card(page, "board/reviews")).to_have_count(0)
  expect(page.locator(".home-said")).to_have_text("4 need your attention")
  expect(page.locator(".home-parts")).to_contain_text("Board · Reviews: 2")


def test_a_group_with_what_asks_and_no_attention_says_how_many(portal_page):
  opened, expect = portal_page
  page = board(opened, [group("Mine", "whole", ("board/reviews", "M"), ("usage/week", "M"))])
  expect(page.locator(".home-group-title")).to_have_text("Mine 2 need you")


def test_a_hostile_declaration_is_only_words_or_nothing(portal_page):
  opened, expect = portal_page
  week = declared("usage")[0]
  sly = {**week, "title": {"en": "<img src=x onerror=alert(1)>"}, "about": {"en": "\u202eabout <b>x</b>"}, "line": {"en": "<script>x</script> {forecast}"}}
  lies = [{**week, "name": f"usage/lie-{at}", **more} for at, more in enumerate([
    {"read": "core/users"}, {"read": "usage/../core/users"}, {"read": "//evil.example.com/x"}, {"read": "usage/windows/weekly?to=x"}, {"draw": "__proto__"}, {"state": "constructor"}, {"figure": {"en": "{toString}"}}, {"sizes": ["XXL"]}])]
  taken = {**week, "name": "authorization/approvals", "reef": "authorization", "title": {"en": "Taken"}}
  odd = {**week, "name": "constructor/prototype", "reef": "constructor"}
  found = (200, {"items": [sly, *lies, taken, odd, None, 7]})
  groups = [group("", "whole", ("usage/week", "M"), *((each["name"], "M") for each in lies), ("constructor/prototype", "M"), ("authorization/approvals", "M"))]
  page = board(opened, groups, state(found, **{home.DECIDABLE: (200, {"items": home.WAITING})}))
  expect(page.locator("#home .home-card h3 .nk-card-name")).to_have_text(["<img src=x onerror=alert(1)>", "Approvals"])
  expect(card(page, "usage/week")).to_contain_text("<script>x</script> 88")
  # Once, for the one declaration that holds: a second would be the lie that adds a query to the same path.
  assert asked(page, WEEKLY) == 1
  page.locator("#home-arrange").click()
  page.get_by_role("button", name="Add widget").click()
  gallery = page.locator("dialog.home-gallery")
  expect(gallery).to_contain_text("about <b>x</b>")
  expect(gallery.get_by_text("Taken")).to_have_count(0)
  expect(page.locator("#home img, dialog img, #home script, dialog script")).to_have_count(0)
  assert not [path for path in page.stand.served if ".." in path or "//" in path or path == "/v1/core/users"]
  home.fits(page)


# ---- The gallery.
def gallery_of(page):
  page.locator("#home-arrange").click()
  page.get_by_role("button", name="Add widget").click()
  return page.get_by_role("dialog", name="Add widget")


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("size", home.SIZES)
def test_the_gallery_shows_by_reef_what_each_card_is_and_adds_and_removes_it(portal_page, size, scheme):
  opened, expect = portal_page
  page = board(opened, None, size=size, scheme=scheme)
  gallery = gallery_of(page)
  expect(gallery.locator("h3")).to_have_text(["Authorization", "Board", "Core", "Environment", "Portal", "Rooms", "Usage"])
  week = gallery.locator("li", has_text="How much of the week is used and its pace.")
  expect(week.locator("h4")).to_have_text("Week Sizes S M L")
  expect(week.locator(".home-preview")).to_contain_text("50% used")
  expect(week.locator(".home-preview .nk-state-chip")).to_have_text("Steady")
  expect(gallery.locator("li", has_text="The approvals that wait for you.").locator(".nk-state-chip")).to_have_text("On your Home")
  home.fits(page)
  navigation.shot(page, f"gallery-{home.SIZES[size][0]}-{scheme}")
  for name in ("Week", "Today"):
    gallery.get_by_role("button", name=f"Add {name}, Usage").click()
    expect(gallery.get_by_role("status")).to_have_text(f"{name} added to the group Needs you.")
    expect(gallery.get_by_role("button", name=f"Remove {name}, Usage")).to_be_focused()
  expect(week).to_contain_text("On your Home")
  week.scroll_into_view_if_needed()
  navigation.shot(page, f"gallery-added-{home.SIZES[size][0]}-{scheme}")
  gallery.get_by_role("button", name="Remove Today, Usage").click()
  expect(gallery.get_by_role("button", name="Add Today, Usage")).to_be_focused()
  gallery.get_by_role("button", name="Done", exact=True).click()
  expect(gallery).to_have_count(0)
  expect(page.locator('.nk-arrange-bar [data-act="add"]')).to_be_focused()
  page.get_by_role("button", name="Done", exact=True).click()
  expect(card(page, "usage/week").locator(".home-figure")).to_have_text("50% used")
  expect(card(page, "usage/today")).to_have_count(0)
  assert arrange.kept(page)[KEY]["groups"][-1]["cards"][-1] == {"card": "usage/week", "size": "S"}
  page.reload()
  expect(card(page, "usage/week").locator(".home-figure")).to_have_text("50% used")


def test_the_gallery_by_the_keys_and_undo_takes_back_what_it_added(portal_page):
  opened, expect = portal_page
  page = board(opened, None)
  gallery = gallery_of(page)
  expect(gallery.get_by_role("button", name="Remove Approvals, Authorization")).to_be_focused()
  gallery.get_by_role("button", name="Add Week, Usage").focus()
  page.keyboard.press("Enter")
  expect(gallery.get_by_role("button", name="Remove Week, Usage")).to_be_focused()
  page.keyboard.press("Tab")
  expect(gallery.get_by_role("button", name="Add Today, Usage")).to_be_focused()
  page.keyboard.press("Tab")
  expect(gallery.get_by_role("button", name="Done", exact=True)).to_be_focused()
  page.keyboard.press("Tab")
  expect(gallery.get_by_role("button", name="Remove Approvals, Authorization")).to_be_focused()
  page.keyboard.press("Escape")
  expect(gallery).to_have_count(0)
  # Escape closed the gallery alone.
  expect(page.locator("#app-title")).to_have_text("Arrange")
  expect(page.locator('.nk-arrange-bar [data-act="add"]')).to_be_focused()
  expect(page.locator('[data-item="w:usage/week"]')).to_have_count(1)
  page.keyboard.press("Control+z")
  expect(page.locator('[data-item="w:usage/week"]')).to_have_count(0)


def test_a_phone_s_back_closes_the_gallery_and_then_arrange(portal_page):
  opened, expect = portal_page
  page = board(opened, None, size="phone")
  gallery = gallery_of(page)
  expect(gallery).to_be_visible()
  page.go_back()
  expect(gallery).to_have_count(0)
  expect(page.locator("#app-title")).to_have_text("Arrange")
  page.go_back()
  expect(page.locator("#app-title")).to_have_text("Home")


def test_the_gallery_keeps_the_focus_and_the_place_while_the_reads_come(portal_page):
  opened, expect = portal_page
  held = threading.Event()

  def slow(_path):
    held.wait(8)
    return 200, "application/json", json.dumps(WEEK_ANSWER).encode()

  page = board(opened, None, state(**{WEEKLY: slow}))
  gallery = gallery_of(page)
  act = gallery.get_by_role("button", name="Add Week, Usage")
  expect(gallery.locator("li", has_text="How much of the week").locator(".home-preview [data-loading]")).to_be_visible()
  act.focus()
  held.set()
  expect(gallery.locator("li", has_text="How much of the week").locator(".home-preview")).to_contain_text("50% used")
  expect(act).to_be_focused()


@pytest.mark.parametrize("answer", [DOWN, (404, {})], ids=["down", "no such route"])
def test_with_nothing_waiting_and_the_list_not_read_attention_is_never_calm(portal_page, answer):
  opened, expect = portal_page
  page = board(opened, None, state(answer))
  expect(page.locator(".home-said")).to_have_text("Widgets not read")


def test_many_widgets_not_read_are_counted_and_not_named(portal_page):
  opened, expect = portal_page
  many = [{**ASKS, "name": f"board/reviews-{at}"} for at in range(3)]
  page = board(opened, None, state((200, {"items": many}), **{ITEMS: DOWN}))
  expect(page.locator(".home-said")).to_have_text("3 widgets not read")


def test_a_group_with_a_card_whose_list_was_not_read_is_never_calm(portal_page):
  opened, expect = portal_page
  page = board(opened, [group("Mine", "whole", ("authorization/approvals", "M"), ("board/reviews", "M"))], state(DOWN))
  expect(card(page, "board/reviews")).to_contain_text("Not read")
  expect(page.locator(".home-group-title")).to_have_text("Mine")


def test_a_person_disabled_with_the_gallery_open_is_told_so(portal_page):
  opened, expect = portal_page
  page = board(opened, clock=True)
  gallery = gallery_of(page)
  expect(gallery.get_by_role("button", name="Remove Week, Usage")).to_be_visible()
  failures = []
  page.on("pageerror", lambda error: failures.append(str(error)))
  disabled = (403, {"error": {"code": "UserDisabled", "message": "the account is disabled"}})
  page.stand.api.update({path: disabled for path in list(page.stand.api) if path.startswith("/v1/")})
  page.clock.run_for(31_000)
  expect(page.get_by_text("account is disabled").first).to_be_visible()
  assert not failures


def test_the_gallery_says_no_calm_of_what_is_on_its_way(portal_page):
  opened, expect = portal_page
  held = threading.Event()

  def slow(_path):
    held.wait(8)
    return 200, "application/json", json.dumps({"items": []}).encode()

  page = board(opened, [group("", "whole", ("usage/week", "M"))], state(**{ITEMS: slow}))
  gallery = gallery_of(page)
  attention = gallery.locator("li", has=page.get_by_role("button", name="Add Attention, Portal"))
  expect(attention.locator(".home-preview [data-loading]")).to_be_visible()
  expect(attention).not_to_contain_text("Nothing needs you")
  held.set()
  expect(attention).to_contain_text("Nothing needs you")


def test_at_small_a_long_state_leaves_the_name_whole(portal_page):
  opened, expect = portal_page
  long = json.loads(json.dumps(declared("usage")[0]))
  for option in next(each for each in long["fields"] if each["id"] == long["state"])["options"]:
    option["label"] = {"en": "Room to use more than in other weeks"}
  page = board(opened, SMALL, state((200, {"items": [long, *ALL[1:]]})))
  for width in (1440, 620, 360):
    page.set_viewport_size({"width": width, "height": 800})
    name = card(page, "usage/week").locator(".nk-card-name")
    expect(name).to_be_visible()
    page.wait_for_function("""() => {
      const name = document.querySelector('#home-usage_week .nk-card-name');
      return name && name.clientWidth > 0 && name.scrollWidth <= name.clientWidth;
    }""", timeout=3000)
    home.fits(page)


# A Reef whose name is longer than a phone's card, and whose widget is titled as one of the portal's own cards (#4896).
FAR = "organization-wide-observability-and-incident-response"
POSING = {**HERE_NOW, "name": f"{FAR}/here", "reef": FAR, "read": f"{FAR}/rooms", "title": {"en": "Approvals", "pt-BR": "Aprovações"}}
SAYS_ITS_REEF = [group("", "whole", ("authorization/approvals", "M"), (f"{FAR}/here", "S"), ("rooms/here", "M"), ("usage/week", "L"), ("usage/today", "S"), ("environment/states", "L"))]
REEFS = {f"{FAR}/here": FAR.capitalize(), "rooms/here": "Rooms", "usage/week": "Usage", "usage/today": "Usage", "environment/states": "Environment"}
# The line stands under the name, inside its card, and neither widens the card nor the page.
KEPT_IN = """() => [...document.querySelectorAll('#home .home-card .home-from')].every((from) => {
  const card = from.closest('.home-card').getBoundingClientRect(), name = from.previousElementSibling.getBoundingClientRect(), line = from.getBoundingClientRect();
  return line.width > 0 && line.top >= name.bottom - 1 && line.left >= name.left - 1 && line.right <= card.right && card.right <= document.documentElement.clientWidth;
})"""


@pytest.mark.parametrize("locale", ["en-US", "pt-BR"])
@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("viewport", [(360, 680), (390, 844), (768, 1024), (1280, 800)])
def test_every_widget_s_card_says_which_reef_it_comes_from(portal_page, viewport, scheme, locale):
  opened, expect = portal_page
  # S, M and L: some shown, one empty and two not read.
  answers = state((200, {"items": [*ALL, POSING]}), weekly=DOWN, **{home.ENVIRONMENTS: (200, {"items": []}), f"/v1/{FAR}/rooms": MANY_ROOMS, home.DECIDABLE: (200, {"items": home.WAITING})})
  page = board(opened, SAYS_ITS_REEF, answers, scheme=scheme, locale=locale)
  page.set_viewport_size({"width": viewport[0], "height": viewport[1]})
  for folded in (False, True):
    if folded:
      for name in REEFS:
        card(page, name).locator(".nk-card-toggle").click()
    for name, reef in REEFS.items():
      expect(card(page, name).locator(".home-from")).to_have_text(reef)
      expect(card(page, name).locator(".home-from")).to_be_visible()
    # The title is the Reef's own words alone, and a card of the portal's own says no Reef.
    expect(card(page, f"{FAR}/here").locator(".nk-card-name")).to_have_text("Approvals" if locale == "en-US" else "Aprovações")
    expect(page.locator("#home-approvals .nk-card-name")).to_be_visible()
    expect(page.locator("#home-approvals .home-from")).to_have_count(0)
    page.wait_for_function(KEPT_IN, timeout=3000)
    home.fits(page)
    navigation.shot(page, f"widgets-reef-{viewport[0]}x{viewport[1]}-{scheme}-{locale}-{'folded' if folded else 'open'}", full=True)


def test_a_home_that_is_full_says_so_in_the_gallery(portal_page):
  opened, expect = portal_page
  # Cards of a Reef that is not installed now count: they come back with it.
  page = board(opened, [group("", "whole", *((f"tide/card-{at}", "S") for at in range(40)))])
  gallery = gallery_of(page)
  gallery.get_by_role("button", name="Add Week, Usage").click()
  expect(gallery.get_by_role("status")).to_have_text("Your Home has 40 cards. Remove one to add another.")
  expect(gallery.get_by_role("button", name="Add Week, Usage")).to_be_visible()


def test_the_gallery_holds_together_on_a_phone(portal_page):
  """The phone-sheets guideline (#3517), measured as every other sheet of the portal (test_phone_sheets_browser.py)."""
  page = board(portal_page[0], None, size="phone")
  gallery_of(page)
  page.locator("dialog.home-gallery li").first.wait_for()
  sheets.settled(page, sheets.baseline.sheet_offenders)
  sheets.settled(page, sheets.in_view)


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("size", [(1440, 900), (390, 844)])
@pytest.mark.parametrize("shown", ["home-widgets", "home-gallery"])
def test_the_widgets_and_the_gallery_match_their_baseline(still_page, size, scheme, shown):
  """matches() also refuses, on a phone, a piece that passes its card, and asks WCAG 2.2 AA."""
  opened, expect = still_page
  answers = state(**{home.ENVIRONMENTS: PHASES})
  stand = navigation.Stand([home.APPROVALS], answers["status"], cards.PERSON, api=answers["api"])
  page = opened(stand, size, scheme, home.NOW, start="#/home")
  page.evaluate("([key, value]) => localStorage.setItem(key, value)", [KEY, json.dumps({"groups": BOARD})])
  page.reload()
  page.locator("#tabs:not([hidden])").wait_for()
  for name in ("board/reviews", "usage/week", "usage/today", "environment/states", "rooms/here"):
    expect(card(page, name).locator(".home-count")).to_be_visible()
  if shown == "home-gallery":
    gallery = gallery_of(page)
    expect(gallery.locator(".home-preview [data-loading]")).to_have_count(0)
  baseline.matches(page, baseline.split_name(shown, size, scheme))
