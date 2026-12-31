"""An opened Queue in three levels (#4755, static/item-levels.js, nds/patterns/item-levels) in the real portal, on the stand-in API of
test_reef_messaging_screen_browser.py: the sentence of each state it has, with its values; who uses it and the command to copy; the
rest, to the side on a desktop and below on a phone. The other kinds of the Reef keep the item they had. At 390 x 844 and 1440 x 900.
NEREUS_UPDATE_BASELINES=1 writes the baselines again (docs/agent/decks.md); NEREUS_SHOTS=<folder> keeps a picture of each step.
Skips when there is no browser."""
import importlib.machinery
import importlib.util
import pathlib

import pytest

HERE = pathlib.Path(__file__).resolve().parent


def load(name, path):
  loader = importlib.machinery.SourceFileLoader(name, str(path))
  module = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
  loader.exec_module(module)
  return module


messaging = load("reef_messaging_screen_browser", HERE / "test_reef_messaging_screen_browser.py")
baseline, deletes, lists, lists_page = messaging.baseline, messaging.deletes, messaging.lists, messaging.lists_page
PHONE, DESKTOP, SCREEN_AT = messaging.PHONE, messaging.DESKTOP, messaging.SCREEN_AT
opened_at, in_portuguese, read_again = messaging.opened_at, messaging.in_portuguese, messaging.read_again
SIZES = [PHONE, DESKTOP]
EMPTY = "No writer that you can see publishes on it yet. It keeps each message until one worker takes it."
PENDING = "Not ready yet: what was asked of it is still being done."
FAILED = "It may take no messages: what was asked of it could not be done."
FULL = "Keeps messages for 5 days, up to 32 GB on disk. When it is full, it refuses new ones."



def part(page, name):
  return page.locator(f"{SCREEN_AT} .nk-level-{name}")


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("name, said, state, under", [
  ("audit", FULL, "Ready", "Only its owner may use it"),
  ("exports", EMPTY, "Ready", "Only its owner may use it"),
  ("mail", PENDING, "Pending", "Anyone who reaches its engine may use it"),
  ("thumbnails", FAILED, "Failed", "Anyone who reaches its engine may use it"),
])
def test_a_queue_says_its_state_in_a_sentence(lists_page, size, name, said, state, under):
  opened, expect = lists_page
  page, _ = opened_at(opened, size, "queues", name)
  expect(part(page, "sentence")).to_have_text(said)
  expect(part(page, "state").locator(".nk-state-chip")).to_have_text(state)
  expect(part(page, "state")).to_contain_text(under)
  # Said once: neither the header nor a notice says it again.
  expect(page.locator(f"{SCREEN_AT} .nk-item-head .nk-state-chip")).to_have_count(0)
  expect(page.locator(f"{SCREEN_AT} .nk-item-head .nk-notice")).to_be_hidden()
  expect(page.locator(f"{SCREEN_AT} .nk-facts dt")).to_have_count(0)
  page.wait_for_function("() => document.documentElement.scrollWidth <= innerWidth")
  deletes.shot(page, f"levels-{name}", size)


@pytest.mark.parametrize("size", SIZES)
def test_the_side_of_an_item_with_no_card_of_its_own_holds_its_cards_alone(lists_page, size):
  opened, expect = lists_page
  page, _ = opened_at(opened, size, "queues", "audit")
  expect(page.locator(f"{SCREEN_AT} .nk-subjects-side > *").first).to_be_attached()
  expect(page.locator(f"{SCREEN_AT} .nk-subjects-side")).not_to_contain_text("undefined")


def test_the_values_are_the_bold_of_the_sentence(lists_page):
  opened, expect = lists_page
  page, _ = opened_at(opened, DESKTOP, "queues", "audit")
  expect(part(page, "sentence").locator("strong")).to_have_text(["5 days", "32 GB", "on disk", "refuses new ones"])


@pytest.mark.parametrize("size", SIZES)
def test_the_three_levels_are_in_order_and_the_rest_says_only_what_was_not_said(lists_page, size):
  opened, expect = lists_page
  page, _ = opened_at(opened, size, "queues", "audit")
  screen = page.locator(SCREEN_AT)
  expect(screen.locator(".nk-subjects .nk-card-title > span:first-child")).to_have_text(["Who uses it", "Connect to it", "Details"])
  expect(screen.locator(".nk-subjects-lead a.nk-row")).to_have_text(["writer/api-auditPublishes on it"])
  expect(part(page, "rest").locator("dt")).to_have_text(["When deleted", "Engine", "Owner", "Mandate", "Looked after by", "Created"])
  expect(part(page, "rest").locator("dd").nth(0)).to_have_text("The messages it holds are kept")
  expect(part(page, "rest").locator("a")).to_have_attribute("href", "#/nereids/messaging/nats")
  lead, does, rest = (box.bounding_box() for box in (part(page, "lead"), screen.locator(".nk-subjects-lead"), screen.locator(".nk-subjects-side")))
  assert lead["y"] + lead["height"] <= does["y"], (lead, does)
  if size == PHONE:
    assert does["y"] + does["height"] <= rest["y"], (does, rest)
  else:
    assert does["x"] + does["width"] <= rest["x"] and abs(does["y"] - rest["y"]) < 1, (does, rest)
  deletes.shot(page, "levels", size)


@pytest.mark.parametrize("size", SIZES)
def test_the_command_to_connect_is_copied_as_it_is_shown(lists_page, size):
  opened, expect = lists_page
  page, _ = opened_at(opened, size, "queues", "audit")
  page.context.grant_permissions(["clipboard-read", "clipboard-write"])
  expect(part(page, "line")).to_have_text("Your code finds where to reach it in the Secret audit-queue.")
  expect(part(page, "command").locator("code")).to_have_text("nereus messaging queue get audit")
  copy = part(page, "copy")
  page.wait_for_function("() => document.querySelector('.nk-level-copy').getBoundingClientRect().height >= 40")
  copy.click()
  expect(copy).to_have_text("Copied")
  page.wait_for_function("async () => await navigator.clipboard.readText() === 'nereus messaging queue get audit'")


def test_a_failed_queue_says_since_when_and_why_and_offers_nothing_to_reach(lists_page):
  opened, expect = lists_page
  page, _ = opened_at(opened, DESKTOP, "queues", "thumbnails")
  expect(part(page, "why")).to_have_text(messaging.NO_ROOM)
  expect(part(page, "state")).to_contain_text("since Dec 23, 2026")
  expect(part(page, "command")).to_have_count(0)
  # Nobody looked at the other yet: there is nothing to explain.
  page, _ = opened_at(opened, DESKTOP, "queues", "mail")
  expect(part(page, "sentence")).to_have_text(PENDING)
  expect(part(page, "why")).to_have_count(0)


def test_why_and_the_values_are_text_and_never_markup(lists_page):
  opened, expect = lists_page
  page, stand = opened_at(opened, DESKTOP, "queues", "thumbnails")
  wrong = "<img src=x onerror=alert(1)> {max-age}"
  stand.items["queues"][4]["status"]["conditions"][0]["message"] = wrong
  read_again(page)
  expect(part(page, "why")).to_have_text(wrong)
  expect(page.locator(f"{SCREEN_AT} .nk-level-lead img")).to_have_count(0)


def test_a_queue_is_not_said_to_be_unused_when_its_writers_were_not_read(lists_page):
  opened, expect = lists_page
  page, _ = opened_at(opened, DESKTOP, "queues", "exports")
  expect(part(page, "sentence")).to_have_text(EMPTY)
  page, _ = opened_at(opened, DESKTOP, "queues", "exports", first=lambda page: page.route("**/v1/messaging/writers**", lambda route: route.fulfill(status=403, json={})))
  expect(part(page, "sentence")).to_have_text("Keeps each message until one worker takes it.")


def test_an_unused_queue_says_how_long_it_keeps_what_comes(lists_page):
  opened, expect = lists_page
  page, stand = opened_at(opened, DESKTOP, "queues", "exports")
  stand.items["queues"][1]["spec"]["maxAge"] = "5d"
  read_again(page)
  expect(part(page, "sentence")).to_have_text("No writer that you can see publishes on it yet. It keeps messages for 5 days.")


def test_a_read_that_draws_the_item_again_leaves_the_focus_on_copy(lists_page):
  opened, expect = lists_page
  page, stand = opened_at(opened, DESKTOP, "queues", "audit")
  page.context.grant_permissions(["clipboard-read", "clipboard-write"])
  part(page, "copy").click()
  expect(part(page, "copy")).to_have_text("Copied")
  stand.items["queues"][0]["spec"]["maxAge"] = "6d"
  read_again(page)
  expect(part(page, "sentence")).to_contain_text("6 days")
  expect(part(page, "copy")).to_be_focused()


@pytest.mark.parametrize("name, said, state", [
  ("audit", "Guarda mensagens por 5 dias, até 32 GB em disco. Quando enche, recusa as novas.", "Pronto"),
  ("exports", "Nenhum escritor que você pode ver publica nela ainda. Ela guarda cada mensagem até um worker pegar.", "Pronto"),
  ("mail", "Ainda não está pronta: o que foi pedido dela está sendo feito.", "Pendente"),
  ("thumbnails", "Pode não receber mensagens: não foi possível fazer o que foi pedido dela.", "Falhou"),
])
def test_the_sentences_in_portuguese(lists_page, name, said, state):
  opened, expect = lists_page
  page, _ = opened_at(opened, PHONE, "queues", name)
  in_portuguese(page)
  expect(part(page, "sentence")).to_have_text(said)
  expect(part(page, "state").locator(".nk-state-chip")).to_have_text(state)


@pytest.mark.parametrize("plural, name", [("topics", messaging.ORDERS), ("readers", "dev/audit-feed"), ("writers", "dev/checkout")])
def test_a_kind_with_no_sentence_keeps_the_item_it_had(lists_page, plural, name):
  opened, expect = lists_page
  page, _ = opened_at(opened, DESKTOP, plural, name)
  expect(page.locator(f"{SCREEN_AT} .nk-about dt").first).to_have_text("Name")
  expect(page.locator(f"{SCREEN_AT} .nk-item-head .nk-state-chip")).to_have_count(1)
  expect(part(page, "lead")).to_have_count(0)
  # And back, after a Queue in the same frame.
  page.evaluate("() => { location.hash = '#/messaging/queues/audit'; }")
  expect(part(page, "lead")).to_have_count(1)
  page.evaluate("(hash) => { location.hash = hash; }", f"#/messaging/{plural}/{name}")
  expect(part(page, "lead")).to_have_count(0)
  expect(page.locator(f"{SCREEN_AT} .nk-item-head .nk-state-chip")).to_have_count(1)
  expect(page.locator(f"{SCREEN_AT} .nk-facts dt").first).to_be_attached()


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("size", SIZES)
def test_a_failed_queue_matches_its_baseline(lists_page, size, scheme):
  opened, expect = lists_page
  page, _ = opened_at(opened, size, "queues", "thumbnails", scheme=scheme)
  expect(part(page, "sentence")).to_have_text(FAILED)
  baseline.matches(page, lists.name_of("item-levels-failed", size, scheme))
