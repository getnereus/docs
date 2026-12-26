"""The rows of a Table in the real portal (#3738), drawn by static/reef-rows.js on the stand-in of test_reef_data_screen_browser.py: two
pages and the last one, an empty table, a refusal that leads to asking for an Access, and an Access that ends between two pages, at
its own end. No row is read but at a press. The rows leave the page with the person. In both languages, at 390 x 844, 412 x 640 and
1440 x 900. NEREUS_SHOTS=<folder> keeps a picture of each step. Skips when there is no browser."""
import importlib.machinery
import importlib.util
import pathlib
import re
from urllib.parse import parse_qs, urlsplit

import pytest

HERE = pathlib.Path(__file__).resolve().parent


def load(name, path):
  loader = importlib.machinery.SourceFileLoader(name, str(path))
  module = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
  loader.exec_module(module)
  return module


# This file's own copy of the module, so what is changed in it below is of these tests alone.
data = load("reef_data_screen_rows", HERE / "test_reef_data_screen_browser.py")
deletes, lists_page = data.deletes, data.lists_page
PHONE, DESKTOP, SIZES, SCREEN_AT = data.PHONE, data.DESKTOP, data.SIZES, data.SCREEN_AT
AT, CARD, LANGS = "tables/tables", f"{SCREEN_AT} .nk-rows", ["en", "pt-BR"]
# The browser's clock stands at 2026-11-24T20:30:00Z (test_portal_lists_baseline_browser.py).
LATER, ENDS, SOON = "2026-11-24T20:32:00Z", "2026-11-24T23:30:00Z", "2026-11-24T20:30:03Z"
SAID = {
  "en": {"own": "They open with a granted access of your own.", "read": "Read the rows", "first": "The first {} rows.", "last": "{} rows, down to the last.", "none": "This table has no rows.",
         "more": "Show more", "again": "Read again", "retry": "Try again", "ask": "Ask for access", "cut": "Long values come cut: failure.", "old": "This page is too old: read again from the first.", "ended": "The access that opened them has ended."},
  "pt-BR": {"own": "Elas abrem com um acesso seu, já concedido.", "read": "Ler as linhas", "first": "As primeiras {} linhas.", "last": "{} linhas, até a última.", "none": "Esta tabela não tem linhas.",
            "more": "Mostrar mais", "again": "Ler de novo", "retry": "Tentar de novo", "ask": "Pedir acesso", "cut": "Valores longos vêm cortados: failure.", "old": "Esta página é antiga demais: leia de novo desde a primeira.", "ended": "O acesso que abria as linhas terminou."},
}
# The API's own words (cli/src/nereus/data_queries_service.py, access_required), with the command that ends them.
REFUSED = "reading nereus-checks needs an approved Access."
NO_ACCESS = (403, {"error": {"code": "AccessRequired", "message": f'{REFUSED} Ask for one: nereus data access create <name> --product nereus-checks --reason "<why>"'}})
BAD_CURSOR = (400, {"error": {"code": "BadCursor", "message": "this cursor is not of this table and access, or is too old"}})
MARKUP = '<img src=x onerror="window.pwned=1">'
LONG = "AssertionError: the total of the order is 41.90 and 42.00 was expected, in the third line of the cart " * 2
COLUMNS = [("run_id", "string"), ("started", "timestamp"), ("passed", "integer"), ("ok", "boolean"), ("failure", "string"), *((f"measure_{at}", "number") for at in range(8))]
for each in data.TABLES[:1]:
  each["spec"]["schema"] = [{"name": name, "logicalType": kind, "classification": "internal"} for name, kind in COLUMNS]
ASKED = {"type": "string", "required": True}
data.ENTRIES[0]["kinds"]["accesses"].update(createAt=".spec.product", apiVersion="data.getnereus.dev/v1alpha1", mandate=False, form={"product": ASKED, "reason": ASKED, "expires": {"type": "string", "required": False}})


def row(at):
  return {"run_id": f"run-{at:03d}", "started": f"2026-11-24T10:{at:02d}:00Z", "passed": 1000 + at, "ok": at % 2 == 0, "failure": MARKUP if at == 1 else LONG if at == 2 else None,
          **{f"measure_{n}": at + n / 8 for n in range(8)}}


class Stand(data.Api):
  """The rows' route on the stand-in of the two Reefs. holds: how many rows check-runs has; access: whether the person's stands; answers:
  what a read is answered in its place, once each; may: the verbs can-i says yes to; creatable: the
  Products an Access may be asked of (?creates=), all of them with create in may. listed counts those questions. pages holds each query asked."""

  def __init__(self, page, may, holds=45, access=True, until=ENDS, answers=(), creatable=None):
    super().__init__(page, may)
    self.holds, self.access, self.until, self.answers, self.pages, self.held, self.late = holds, access, until, list(answers), [], None, []
    self.wait, self.puts, self.listed = False, [], []
    self.creatable = [each["metadata"]["name"] for each in data.PRODUCTS if "create" in may] if creatable is None else creatable
    page.route(re.compile(r"/v1/data/products\?creates="), self.offers)
    page.route(re.compile(r"/v1/data/products/[^/]+/rows\?"), self.rows)
    page.route(re.compile(r"/v1/data/accesses/[^/?]+\?create=true$"), self.made)

  def can_i(self, route):
    self.asked.append(route.request.post_data_json)
    route.fulfill(status=200, json={"allowed": self.asked[-1]["verb"] in self.may})

  def offers(self, route):
    self.listed.append(route.request.url.split("?creates=")[1])
    route.fulfill(status=200, json={"items": [each for each in data.PRODUCTS if each["metadata"]["name"] in self.creatable]})

  def made(self, route):
    self.puts.append(route.request.post_data_json)
    route.fulfill(status=200, json={"result": "created"})

  def rows(self, route):
    asked = {key: value for key, [value] in parse_qs(urlsplit(route.request.url).query).items()}
    self.pages.append(asked)
    if self.wait:
      self.late.append(route)
      return
    status, body = self.answers.pop(0) if self.answers else self.page_of(asked) if self.access else NO_ACCESS
    route.fulfill(status=status, json=body)

  def page_of(self, asked):
    start = int(asked.get("cursor", "0"), 16)
    end = min(start + int(asked["limit"]), self.holds)
    more = end < self.holds
    return 200, {"product": "nereus-checks", "table": asked["table"], "until": self.until, "more": more, "next": f"{end:048x}" if more else None,
                 "cut": ["failure"] if start <= 2 < end else [], "rows": [row(at) for at in range(start, end)]}


data.Api = Stand


def opened_at(opened, size, lang="en", may=("create", "delete"), **api):
  page, stand = data.opened_at(opened, size, AT, "check-runs", may=may, **api)
  if lang != "en":
    data.in_portuguese(page)
  return page, stand


def press(page, name):
  page.locator(CARD).get_by_role("button", name=name, exact=True).click()


def lines(page):
  return page.locator(f"{CARD} .nk-rows-says p")


def cells(page):
  return page.locator(f"{CARD} tbody tr")


def nothing_left(page, expect):
  """No row is in the page, its attributes included."""
  expect(page.locator("tbody tr")).to_have_count(0)
  page.wait_for_function("() => !document.documentElement.outerHTML.includes('run-0')")


def in_the_window(page):
  page.wait_for_function("() => document.documentElement.scrollWidth <= document.documentElement.clientWidth")
  page.wait_for_function("""() => {
    const card = [...document.querySelectorAll(".nk-rows")].find((each) => each.getClientRects().length), of = card?.getBoundingClientRect();
    return of && of.left >= 0 && of.right <= innerWidth && card.scrollWidth <= card.clientWidth;
  }""")


def shot(page, name, size):
  page.locator(CARD).evaluate("(card) => card.scrollIntoView({ block: 'start' })")
  deletes.shot(page, name, size)


@pytest.mark.parametrize("lang", LANGS)
@pytest.mark.parametrize("size", SIZES)
def test_a_person_reads_two_pages_and_the_last_one(lists_page, size, lang):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, lang)
  words, card = SAID[lang], page.locator(CARD)
  expect(lines(page)).to_have_text([words["own"]])
  # Nothing is read before the person asks: the API notes who read what.
  assert stand.pages == []
  press(page, words["read"])
  expect(cells(page)).to_have_count(20)
  expect(lines(page)).to_have_text([words["first"].format(20), words["cut"]])
  expect(card.locator("thead th")).to_have_text([f"{name}{kind}" for name, kind in COLUMNS])
  in_the_window(page)
  shot(page, f"rows-{lang}", size)
  press(page, words["more"])
  expect(cells(page)).to_have_count(40)
  expect(lines(page)).to_have_text([words["first"].format(40), words["cut"]])
  press(page, words["more"])
  expect(cells(page)).to_have_count(45)
  expect(lines(page)).to_have_text([words["last"].format(45), words["cut"]])
  expect(card.get_by_role("button", name=words["more"])).to_have_count(0)
  expect(card.locator("tbody th")).to_have_text([f"run-{at:03d}" for at in range(45)])
  assert stand.pages == [{"table": "check_runs", "limit": "20"}, {"table": "check_runs", "limit": "20", "cursor": f"{20:048x}"}, {"table": "check_runs", "limit": "20", "cursor": f"{40:048x}"}]
  press(page, words["again"])
  expect(cells(page)).to_have_count(20)
  data.no_namespace(page, expect)


@pytest.mark.parametrize("size", SIZES)
def test_a_wide_table_and_a_long_value_stay_readable_and_every_value_is_text(lists_page, size):
  opened, expect = lists_page
  page, _ = opened_at(opened, size)
  card = page.locator(CARD)
  press(page, "Read the rows")
  second, third = cells(page).nth(1), cells(page).nth(2)
  expect(second.locator("td").nth(3)).to_have_text(MARKUP)
  expect(page.locator(f"{CARD} tbody img")).to_have_count(0)
  page.wait_for_function("() => window.pwned === undefined")
  expect(second.locator("td").nth(1)).to_have_text("1001")
  expect(second.locator("td").nth(2)).to_have_text("false")
  expect(cells(page).first.locator("td").nth(3)).to_have_text("—")
  # The sheet scrolls in its own box, and says whose row each value is.
  scroller = card.locator(".nk-rows-scroll")
  page.wait_for_function("(node) => node.scrollWidth > node.clientWidth && node.scrollHeight > node.clientHeight", arg=scroller.element_handle())
  scroller.evaluate("(node) => { node.scrollLeft = 300; node.scrollTop = 80; }")
  name, head = third.locator("th").bounding_box(), card.locator("thead th").first.bounding_box()
  box = scroller.bounding_box()
  assert abs(name["x"] - box["x"]) <= 1 and abs(head["x"] - box["x"]) <= 1 and abs(head["y"] - box["y"]) <= 1
  in_the_window(page)
  # A long value is cut in its cell and whole under the sheet; so is a time, said short.
  whole = card.locator(".nk-rows-whole")
  expect(whole).to_be_hidden()
  third.locator("td").nth(3).click()
  expect(whole).to_have_text(re.compile(rf"^failure{re.escape(LONG.strip())}\s*$"))
  page.wait_for_function("(node) => node.scrollWidth <= node.clientWidth", arg=whole.element_handle())
  in_the_window(page)
  shot(page, "rows-whole", size)
  third.locator("td").nth(0).click()
  expect(whole).to_have_text("started2026-11-24T10:02:00Z")
  third.locator("td").nth(1).click()
  expect(whole).to_be_hidden()


@pytest.mark.parametrize("lang", LANGS)
@pytest.mark.parametrize("size", SIZES)
def test_an_empty_table_says_so(lists_page, size, lang):
  opened, expect = lists_page
  page, _ = opened_at(opened, size, lang, holds=0)
  press(page, SAID[lang]["read"])
  expect(lines(page)).to_have_text([SAID[lang]["none"]])
  expect(page.locator(f"{CARD} .nk-rows-sheet")).to_be_hidden()
  expect(page.locator(CARD).get_by_role("button", name=SAID[lang]["again"])).to_be_visible()
  shot(page, f"rows-empty-{lang}", size)


@pytest.mark.parametrize("lang", LANGS)
@pytest.mark.parametrize("size", SIZES)
def test_with_no_access_the_api_s_sentence_leads_to_asking_for_one(lists_page, size, lang):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, lang, access=False)
  press(page, SAID[lang]["read"])
  expect(lines(page)).to_have_text([REFUSED])
  ask = page.locator(CARD).get_by_role("button", name=SAID[lang]["ask"])
  expect(ask).to_be_visible()
  nothing_left(page, expect)
  in_the_window(page)
  shot(page, f"rows-refused-{lang}", size)
  assert stand.listed == ["data/accesses"]
  ask.click()
  expect(page).to_have_url(re.compile("#/data/accesses$"))
  # The form of a new Access, with the Product chosen.
  sheet = page.locator("dialog.nk-sheet")
  expect(sheet.locator('[aria-checked="true"][data-value="nereus-checks"]')).to_have_count(1)
  sheet.locator('[name="name"]').fill("my-runs")
  sheet.locator('[name="reason"]').fill("the weekly look")
  deletes.shot(page, f"rows-ask-{lang}", size)
  sheet.locator('[data-act="ok"]').click()
  expect(sheet).to_have_count(0)
  assert stand.puts == [{"spec": {"product": "nereus-checks", "reason": "the weekly look"}, "mustNotExist": True}]


def test_a_form_led_to_and_closed_does_not_open_again(lists_page):
  opened, expect = lists_page
  page, _ = opened_at(opened, DESKTOP, access=False)
  press(page, "Read the rows")
  press(page, "Ask for access")
  sheet = page.locator("dialog.nk-sheet")
  expect(sheet).to_be_visible()
  sheet.locator('[data-act="cancel"]').click()
  expect(sheet).to_have_count(0)
  data.read_again(page)
  page.evaluate("() => { location.hash = '#/data/products'; }")
  page.evaluate("() => { location.hash = '#/data/accesses'; }")
  expect(deletes.rows(page)).to_have_text(data.NAMES)
  expect(sheet).to_have_count(0)


@pytest.mark.parametrize("creatable", [[], ["shop-orders"]])
def test_who_may_not_ask_for_an_access_to_this_product_is_offered_none(lists_page, creatable):
  opened, expect = lists_page
  page, stand = opened_at(opened, PHONE, access=False, may=("delete",), creatable=creatable)
  press(page, "Read the rows")
  expect(lines(page)).to_have_text([REFUSED])
  page.wait_for_function("(at) => document.querySelector(at)?.dataset.canDelete === 'known'", arg="nereus-reef-screen:not([hidden] *)")
  assert stand.listed == ["data/accesses"]
  expect(page.locator(CARD).get_by_role("button", name="Ask for access")).to_have_count(0)


@pytest.mark.parametrize("lang", LANGS)
@pytest.mark.parametrize("size", SIZES)
def test_an_access_that_ends_between_two_pages_takes_the_rows_with_it(lists_page, size, lang):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, lang)
  press(page, SAID[lang]["read"])
  expect(cells(page)).to_have_count(20)
  stand.access = False
  press(page, SAID[lang]["more"])
  expect(lines(page)).to_have_text([REFUSED])
  nothing_left(page, expect)
  expect(page.locator(CARD).get_by_role("button", name=SAID[lang]["ask"])).to_be_visible()
  shot(page, f"rows-ended-{lang}", size)


@pytest.mark.parametrize("lang", LANGS)
def test_the_rows_go_within_a_minute_of_an_access_ended_early_with_nothing_pressed(lists_page, lang):
  opened, expect = lists_page
  page, stand = opened_at(opened, PHONE, lang)
  press(page, SAID[lang]["read"])
  expect(cells(page)).to_have_count(20)
  # Looked at each minute, with no row read; a look that fails is no end.
  for answers in ([], [(503, {"error": {"code": "Unavailable", "message": "x"}})]):
    stand.answers = answers
    with page.expect_response(re.compile("/rows.*limit=0")):
      page.clock.fast_forward(61000)
    expect(cells(page)).to_have_count(20)
  stand.access = False
  with page.expect_response(re.compile("/rows.*limit=0")):
    page.clock.fast_forward(61000)
  expect(lines(page)).to_have_text([SAID[lang]["ended"]])
  nothing_left(page, expect)
  expect(page.locator(CARD).get_by_role("button", name=SAID[lang]["ask"])).to_be_visible()
  shot(page, f"rows-ended-early-{lang}", PHONE)
  assert [each["limit"] for each in stand.pages] == ["20", "0", "0", "0"]
  # With no row on screen nothing is looked at.
  page.clock.fast_forward(181000)
  assert len(stand.pages) == 4


def test_an_access_extended_while_its_rows_are_shown_keeps_them(lists_page):
  opened, expect = lists_page
  page, stand = opened_at(opened, PHONE, until=LATER)
  press(page, "Read the rows")
  expect(cells(page)).to_have_count(20)
  stand.until = ENDS
  # Past the end the page said, two minutes on.
  for _ in range(3):
    with page.expect_response(re.compile("/rows.*limit=0")):
      page.clock.fast_forward(61000)
    # What was answered is taken before the clock goes on.
    page.evaluate("() => new Promise((done) => { const channel = new MessageChannel(); channel.port1.onmessage = done; channel.port2.postMessage(0); })")
    expect(cells(page)).to_have_count(20)
  assert [each["limit"] for each in stand.pages] == ["20", "0", "0", "0"]


@pytest.mark.parametrize("lang, says", [("en", "This table is gone, or is not ready now."), ("pt-BR", "Esta tabela não existe mais, ou não está pronta agora.")])
def test_a_table_that_gives_no_rows_any_more_takes_them_from_the_page(lists_page, lang, says):
  opened, expect = lists_page
  page, stand = opened_at(opened, PHONE, lang)
  press(page, SAID[lang]["read"])
  expect(cells(page)).to_have_count(20)
  stand.answers = [(409, {"error": {"code": "NotReady", "message": "tables/tables/check-runs is not Ready, so it answers no query now."}})]
  with page.expect_response(re.compile("/rows.*limit=0")):
    page.clock.fast_forward(61000)
  expect(lines(page)).to_have_text([says])
  nothing_left(page, expect)
  in_the_window(page)
  expect(page.locator(CARD).get_by_role("button", name=SAID[lang]["ask"])).to_have_count(0)
  expect(page.locator(CARD).get_by_role("button", name=SAID[lang]["retry"])).to_be_visible()


@pytest.mark.parametrize("lang", LANGS)
def test_the_rows_go_at_the_end_of_the_access_with_nothing_pressed_and_nothing_read(lists_page, lang):
  opened, expect = lists_page
  page, stand = opened_at(opened, PHONE, lang, until=SOON)
  press(page, SAID[lang]["read"])
  expect(cells(page)).to_have_count(20)
  expect(lines(page)).to_have_text([SAID[lang]["ended"]], timeout=8000)
  nothing_left(page, expect)
  shot(page, f"rows-until-{lang}", PHONE)
  assert len(stand.pages) == 1
  # Another Access may stand: the API says so, once the person asks.
  stand.until = ENDS
  press(page, SAID[lang]["retry"])
  expect(cells(page)).to_have_count(20)


def test_a_read_of_the_screen_never_reads_rows(lists_page):
  """The API keeps who read what: a refresh nobody asked rows of is no read, however long after the last page."""
  opened, expect = lists_page
  page, stand = opened_at(opened, DESKTOP)
  press(page, "Read the rows")
  expect(cells(page)).to_have_count(20)
  page.clock.set_fixed_time(LATER)
  stand.one(AT, "check-runs")["status"]["database"] = "checks-2"
  data.read_again(page)
  expect(page.locator(f"{SCREEN_AT} .nk-facts dd").nth(1)).to_have_text("checks-2")
  expect(cells(page)).to_have_count(20)
  assert len(stand.pages) == 1


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("to", ["#/tables/tables/check-steps", "#/tables/tables", "#/data/products", "status"])
def test_the_rows_leave_the_page_with_the_person(lists_page, size, to):
  opened, expect = lists_page
  page, _ = opened_at(opened, size)
  press(page, "Read the rows")
  expect(cells(page)).to_have_count(20)
  if to == "#/tables/tables" and size == DESKTOP:
    pytest.skip("beside its list, the first Table is the one open")
  if to == "status":
    # Chosen in the menu, whose core screens change no address of a Reef's.
    page.locator('#tabs [data-tab="status"]').evaluate("(tab) => tab.click()")
    expect(page.locator("#status")).to_be_visible()
  else:
    page.evaluate("(hash) => { location.hash = hash; }", to)
  nothing_left(page, expect)
  page.evaluate("() => { location.hash = '#/tables/tables/check-steps'; }")
  page.evaluate("() => { location.hash = '#/tables/tables/check-runs'; }")
  expect(lines(page)).to_have_text([SAID["en"]["own"]])
  nothing_left(page, expect)


def test_an_answer_that_comes_after_the_person_left_is_not_drawn(lists_page):
  opened, expect = lists_page
  page, stand = opened_at(opened, DESKTOP)
  stand.wait = True
  press(page, "Read the rows")
  expect(page.locator(f'{CARD} [data-act="rows-read"]')).to_have_attribute("aria-busy", "true")
  # The Table stays the one open, out of sight: nothing but the card itself drops what comes.
  page.evaluate("() => { location.hash = '#/data/products'; }")
  expect(deletes.rows(page)).to_have_text(["lake-runs", "nereus-checks", "shop-orders"])
  expect(page.locator('nereus-reef-screen [data-act="rows-read"]:not([aria-busy])')).to_have_count(1)
  [route] = stand.late
  with page.expect_response(re.compile("/rows")):
    status, body = stand.page_of(stand.pages[0])
    route.fulfill(status=status, json=body)
  page.wait_for_timeout(300)
  nothing_left(page, expect)
  page.evaluate("() => { location.hash = '#/tables/tables/check-runs'; }")
  expect(lines(page)).to_have_text([SAID["en"]["own"]])
  nothing_left(page, expect)


@pytest.mark.parametrize("lang", LANGS)
def test_a_page_that_fails_keeps_the_rows_read_and_says_why(lists_page, lang):
  opened, expect = lists_page
  page, stand = opened_at(opened, PHONE, lang)
  words = SAID[lang]
  press(page, words["read"])
  expect(cells(page)).to_have_count(20)
  stand.answers = [(503, {"error": {"code": "Unavailable", "message": "tables/tables/check-runs did not give its rows."}}), BAD_CURSOR]
  press(page, words["more"])
  expect(lines(page)).to_have_count(3)
  expect(cells(page)).to_have_count(20)
  press(page, words["retry"])
  expect(lines(page)).to_have_text([words["first"].format(20), words["cut"], words["old"]])
  expect(cells(page)).to_have_count(20)
  expect(page.locator(CARD).get_by_role("button", name=words["more"])).to_have_count(0)
  shot(page, f"rows-old-{lang}", PHONE)
  press(page, words["again"])
  expect(lines(page)).to_have_text([words["first"].format(20), words["cut"]])


def test_the_command_shown_is_the_cli_s_read(lists_page):
  opened, expect = lists_page
  page, _ = opened_at(opened, PHONE)
  page.locator(f'{CARD} [data-act="cli"]').click()
  expect(page.locator(".nk-cli pre")).to_have_text(re.compile(r"nereus[\s\\]+data[\s\\]+read[\s\\]+nereus-checks[\s\\]+--table[\s\\]+check_runs[\s\\]+--limit[\s\\]+20\s*$"))


def test_a_read_of_the_screen_leaves_the_sheet_where_it_was(lists_page):
  opened, expect = lists_page
  page, stand = opened_at(opened, DESKTOP)
  press(page, "Read the rows")
  expect(cells(page)).to_have_count(20)
  scroller = page.locator(f"{CARD} .nk-rows-scroll")
  scroller.evaluate("(node) => { node.scrollLeft = 200; node.scrollTop = 120; }")
  # What uses it or its state changes, so the cards are drawn again.
  stand.one(AT, "check-runs")["status"]["database"] = "checks-2"
  data.read_again(page)
  expect(page.locator(f"{SCREEN_AT} .nk-facts dd").nth(1)).to_have_text("checks-2")
  expect(cells(page)).to_have_count(20)
  page.wait_for_function("(node) => node.isConnected && node.scrollLeft === 200 && node.scrollTop === 120", arg=scroller.element_handle())
