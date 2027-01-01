"""An opened Queue in tabs (#4867, static/item-tabs.js, nds/patterns/item-tabs, the mockup docs/specs/portal-pattern/item-screen.html) in the
real portal, on the stand-in API of test_reef_messaging_screen_browser.py: what it is and its state in Overview, its Writers, its Details
and its commands. The other kinds of the Reef keep the item they had. The header and the tabs themselves are test_item_tabs_browser.py's.
At 360 x 680, 390 x 844, 768 x 1024, 1280 x 800 and 1440 x 900. NEREUS_UPDATE_BASELINES=1 writes the baselines again
(docs/agent/decks.md); NEREUS_SHOTS=<folder> keeps a picture of each step. Skips when there is no browser."""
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


messaging = load("reef_messaging_screen_browser", HERE / "test_reef_messaging_screen_browser.py")
baseline, deletes, lists, lists_page = messaging.baseline, messaging.deletes, messaging.lists, messaging.lists_page
PHONE, DESKTOP, SCREEN_AT = messaging.PHONE, messaging.DESKTOP, messaging.SCREEN_AT
opened_at, in_portuguese, read_again = messaging.opened_at, messaging.in_portuguese, messaging.read_again
SIZES = [PHONE, DESKTOP]
EMPTY = "No writer that you can see publishes on it yet. It keeps each message until one worker takes it."
PENDING = "Not ready yet: what was asked of it is still being done."
FAILED = "It may take no messages: what was asked of it could not be done."
FULL = "Keeps messages for 5 days, up to 32 GB on disk. When it is full, it refuses new ones."
PANELS = {name: f'{SCREEN_AT} .nk-itab-panel[data-panel="{name}"]' for name in ("overview", "writers", "details")}
LEAD, NOTICE = f"{PANELS['overview']} .nk-itab-lead", f"{PANELS['overview']} .nk-itab-notice"


def tab(page, name):
  return page.locator(f"{SCREEN_AT} .nk-itab-list").get_by_role("tab", name=re.compile(f"^{name}"))


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("size", [(360, 680), PHONE, (768, 1024), (1280, 800)])
@pytest.mark.parametrize("name, said, what, state, under", [
  ("audit", None, FULL, "Ready", "Only its owner may use it"),
  ("exports", None, EMPTY, "Ready", "Only its owner may use it"),
  ("mail", PENDING, None, "Pending", "Anyone who reaches its engine may use it"),
  ("thumbnails", FAILED, None, "Failed", "Anyone who reaches its engine may use it"),
])
def test_a_queue_opens_in_tabs_with_its_state_and_what_it_is(lists_page, size, scheme, name, said, what, state, under):
  opened, expect = lists_page
  page, _ = opened_at(opened, size, "queues", name, scheme=scheme)
  expect(page.locator(f"{SCREEN_AT} .nk-itab-list [role=tab] > span:first-child")).to_have_text(["Overview", "Writers", "Details"])
  expect(page.locator(f"{SCREEN_AT} .nk-itab-head").get_by_role("heading", level=1)).to_have_text(name)
  expect(page.get_by_role("heading", level=1)).to_have_count(1)
  expect(page.locator(f"{SCREEN_AT} .nk-itab-head .nk-state-chip")).to_have_text(state)
  expect(page.locator("#app-back")).to_contain_text("Queues")
  if what:
    expect(page.locator(LEAD)).to_have_text(what)
  expect(page.locator(PANELS["overview"])).to_contain_text(under)
  expect(page.locator(NOTICE)).to_have_count(1 if said else 0)
  if said:
    expect(page.locator(f"{NOTICE} b")).to_have_text(said)
  for each in ("Writers", "Details", "Overview"):
    tab(page, each).click()
    expect(page.locator(f"{SCREEN_AT} .nk-itab-panels > :not([inert])")).to_have_attribute("data-panel", each.lower())
    page.wait_for_function("() => document.documentElement.scrollWidth <= innerWidth")
    deletes.shot(page, f"queue-{name}-{each.lower()}-{scheme}", size)


@pytest.mark.parametrize("size", SIZES)
def test_the_writers_are_a_row_each_which_opens_it_and_details_has_the_rest(lists_page, size):
  opened, expect = lists_page
  page, _ = opened_at(opened, size, "queues", "audit")
  expect(tab(page, "Writers").locator(".nk-itab-count")).to_have_text("1")
  details = page.locator(PANELS["details"])
  expect(details.locator(".nk-itab-pairs dt")).to_contain_text(["When deleted", "Engine", "Owner", "Mandate", "Looked after by", "Created"])
  expect(details.locator(".nk-itab-pairs")).to_contain_text("The messages it holds are kept")
  expect(details.locator(".nk-itab-pairs a")).to_have_attribute("href", "#/nereids/messaging/nats")
  tab(page, "Writers").click()
  writers = page.locator(PANELS["writers"])
  expect(writers.locator("tbody tr")).to_have_count(1)
  writers.get_by_role("link", name="api-audit").click()
  expect(page).to_have_url(re.compile("#/messaging/writers/.*api-audit$"))


@pytest.mark.parametrize("size", SIZES)
def test_the_command_to_connect_is_in_commands_and_copied_without_its_comment(lists_page, size):
  opened, expect = lists_page
  page, _ = opened_at(opened, size, "queues", "audit")
  page.context.grant_permissions(["clipboard-read", "clipboard-write"])
  page.locator("#app-item").get_by_role("button", name="Commands").click()
  box = page.get_by_role("dialog", name="Commands")
  expect(box).to_contain_text("Your code finds where to reach it in the Secret audit-queue.")
  expect(box.locator("pre").first).to_contain_text("nereus messaging queue get audit")
  box.get_by_role("button", name="Copy: Connect to it").click()
  page.wait_for_function("async () => (await navigator.clipboard.readText()).startsWith('nereus messaging queue get audit')")


def test_a_failed_queue_says_since_when_and_why_and_offers_nothing_to_reach(lists_page):
  opened, expect = lists_page
  page, _ = opened_at(opened, DESKTOP, "queues", "thumbnails")
  expect(page.locator(NOTICE)).to_contain_text(messaging.NO_ROOM)
  expect(page.locator(f"{PANELS['details']} .nk-itab-notice")).to_contain_text("since Dec 23, 2026")
  page.locator("#app-item").get_by_role("button", name="Commands").click()
  expect(page.get_by_role("dialog", name="Commands")).not_to_contain_text("Connect to it")


def test_why_and_the_values_are_text_and_never_markup(lists_page):
  opened, expect = lists_page
  page, stand = opened_at(opened, DESKTOP, "queues", "thumbnails")
  wrong = "<img src=x onerror=alert(1)> {max-age}"
  stand.items["queues"][4]["status"]["conditions"][0]["message"] = wrong
  read_again(page)
  expect(page.locator(NOTICE)).to_contain_text(wrong)
  expect(page.locator(f"{SCREEN_AT} .nk-itab-panels img")).to_have_count(0)


def test_a_queue_is_not_said_to_be_unused_when_its_writers_were_not_read(lists_page):
  opened, expect = lists_page
  page, _ = opened_at(opened, DESKTOP, "queues", "exports")
  expect(page.locator(LEAD)).to_have_text(EMPTY)
  page, _ = opened_at(opened, DESKTOP, "queues", "exports", first=lambda page: page.route("**/v1/messaging/writers**", lambda route: route.fulfill(status=403, json={})))
  expect(page.locator(LEAD)).to_have_text("Keeps each message until one worker takes it.")


def test_an_unused_queue_says_how_long_it_keeps_what_comes(lists_page):
  opened, expect = lists_page
  page, stand = opened_at(opened, DESKTOP, "queues", "exports")
  stand.items["queues"][1]["spec"]["maxAge"] = "5d"
  read_again(page)
  expect(page.locator(LEAD)).to_have_text("No writer that you can see publishes on it yet. It keeps messages for 5 days.")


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
  expect(page.locator(LEAD if state == "Pronto" else f"{NOTICE} b")).to_have_text(said)
  expect(page.locator(f"{SCREEN_AT} .nk-itab-head .nk-state-chip")).to_have_text(state)


@pytest.mark.parametrize("plural, name", [("topics", messaging.ORDERS), ("readers", "dev/audit-feed"), ("writers", "dev/checkout")])
def test_a_kind_with_no_sentence_keeps_the_item_it_had(lists_page, plural, name):
  opened, expect = lists_page
  page, _ = opened_at(opened, DESKTOP, plural, name)
  # Over a table its state is the first of its fields, since the item has no head.
  expect(page.locator(f"{SCREEN_AT} .nk-about dt").first).to_have_text("State")
  expect(page.locator("#app-title")).to_be_visible()
  expect(page.locator(f"{SCREEN_AT} .nk-itab-head")).to_have_count(0)
  # And back, after a Queue in the same frame.
  page.evaluate("() => { location.hash = '#/messaging/queues/audit'; }")
  expect(page.locator(f"{SCREEN_AT} .nk-itab-head")).to_have_count(1)
  page.evaluate("(hash) => { location.hash = hash; }", f"#/messaging/{plural}/{name}")
  expect(page.locator(f"{SCREEN_AT} .nk-itab-head")).to_have_count(0)
  # Over a table its state is the first of its fields, since the item has no head.
  expect(page.locator(f"{SCREEN_AT} .nk-about dt").first).to_have_text("State")
  expect(page.locator("#app-title")).to_be_visible()


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("size", SIZES)
def test_a_failed_queue_matches_its_baseline(lists_page, size, scheme):
  opened, expect = lists_page
  page, _ = opened_at(opened, size, "queues", "thumbnails", scheme=scheme)
  expect(page.locator(f"{NOTICE} b")).to_have_text(FAILED)
  baseline.matches(page, lists.name_of("item-tabs-failed", size, scheme))
