"""A Reader and a Writer given to a Workload, in the lists and opened (#3741): by whose they are, as the API says it in status.givenTo
(api/test_given_by_environment.py), in their Environment, and deleted as `nereus messaging reader delete --workload --environment` does. To
who may not see the Workload or its Environment the API says status.given alone: the words say so, and nothing deletes it. Nothing here
was just created: this is what a reload shows. NEREUS_SHOTS=<folder> keeps a picture of each. Skips when there is no browser."""
import functools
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


messaging = load("given_messaging", HERE / "test_reef_messaging_screen_browser.py")
baseline, deletes, lists_page = messaging.baseline, messaging.deletes, messaging.lists_page
SCREEN_AT, ORDERS, SHOP = messaging.SCREEN_AT, messaging.ORDERS, messaging.SHOP
SIZES = pytest.mark.parametrize("size", [(390, 844), (1280, 800)], ids=["phone", "desktop"])
TITLE, HIDDEN = "hello@dev/billing", "Given to a Workload you may not see"
SPECS = {"readers": {"topic": ORDERS}, "writers": {"queue": "jobs", "subject": "orders"}}
DRAWN = {"readers": ("rea-kt1q66bzsb", "rea-0a1b2c3d4e"), "writers": ("wri-z210gxrkvs", "wri-0a1b2c3d4e")}
each_kind = pytest.mark.parametrize("plural", SPECS)


def credentials(plural):
  """One whose Workload the person may see, and one whose they may not, each by the name the API drew."""
  for name, mark in zip(DRAWN[plural], ({"givenTo": {"workload": "hello", "environment": "dev", "name": "billing"}}, {"given": True})):
    made = messaging.credential(plural[:-1].title(), name, "", SHOP, "2026-12-22T10:00:00Z", **SPECS[plural])
    yield {**made, "metadata": {**made["metadata"], "uid": f"uid-{name}"}, "status": {**made["status"], **mark}}


def shown(lists_page, size, plural, name="", rights=None, lang="en", of=None):
  """The screen read for the first time with both there. rights: (verb, kind) the person holds on the whole installation, all when None. of: whose
  two there are, plural's unless said."""
  of = of or plural
  sent, asked, items = [], [], {}

  def first(page):
    def can_i(route):
      question = route.request.post_data_json
      asked.append(question)
      holds = rights is None or (question["verb"], f"{question['reef']}/{question['kinds']}") in rights
      # Its own right at the Topic's or the Queue's owner is not what deletes one given to a Workload.
      route.fulfill(status=200, json={"allowed": holds if question["verb"] == "delete" and "owner" not in question else question["verb"] == "delete"})

    def credential(route):
      found = re.search(r"/v1/messaging/(\w+)/([^/?]+)\?environment=(.*)$", route.request.url).groups()
      if route.request.method == "DELETE":
        sent.append("{}/{}?environment={}".format(*found))
        items["stand"].items[of] = [each for each in items["stand"].items[of] if each["metadata"]["name"] != DRAWN[of][0]]
        route.fulfill(status=200, json={"result": "deleted"})
      else:
        route.fulfill(status=404, json={"error": {"code": "NotFound", "message": "it does not exist"}})
    page.route(f"**{deletes.CAN_I}", can_i)
    page.route(re.compile(r"/v1/messaging/(readers|writers)/[^/?]*\."), credential)

  opened = functools.partial(lists_page[0], touch=size[0] < 840)
  page, stand = messaging.opened_at(opened, size, "topics", first=first)
  items["stand"] = stand
  stand.items[of] += credentials(of)
  messaging.read_again(page)
  if lang != "en":
    messaging.in_portuguese(page)
  page.evaluate("(hash) => { location.hash = hash; }", f"#/messaging/{plural}" + (f"/{name}" if name else ""))
  page.locator(f"{SCREEN_AT} .nk-split:not([data-loading])").wait_for()
  return page, sent, asked


def row(page, text):
  return page.locator(f"{SCREEN_AT} :is(.nk-data-table tbody tr, .nk-pane-row)", has_text=text)


@SIZES
@each_kind
def test_the_list_names_it_by_its_workload_in_its_environment(lists_page, size, plural):
  _, expect = lists_page
  page, _, _ = shown(lists_page, size, plural)
  seen, hidden = DRAWN[plural]
  expect(row(page, TITLE)).to_have_count(1)
  expect(row(page, TITLE)).to_contain_text("dev")
  expect(deletes.rows(page).filter(has_text=seen)).to_have_count(0)
  expect(row(page, hidden)).to_contain_text(HIDDEN)
  expect(row(page, hidden)).not_to_contain_text("Not in an Environment")
  baseline.assert_no_overflow(page)
  deletes.shot(page, f"given-{plural}", size)
  if size[0] < 840:
    chips = page.locator(f'{SCREEN_AT} .nk-chip[data-id^="environment-"]:visible')
    expect(chips).to_have_text(["All", "dev", "staging", HIDDEN, "Not in an Environment"])
    chips.nth(1).click()
    expect(row(page, TITLE)).to_have_count(1)
    expect(row(page, hidden)).to_have_count(0)
    chips.nth(3).click()
    expect(deletes.rows(page)).to_have_text([hidden])
  else:
    table = page.locator(f"{SCREEN_AT} .nk-data-table")
    messaging.column_filter.typed(table, "Environment", "dev")
    expect(row(page, TITLE)).to_have_count(1)
    expect(row(page, hidden)).to_have_count(0)


@SIZES
@each_kind
def test_opened_it_is_the_workload_s_with_the_command_that_reads_it(lists_page, size, plural):
  _, expect = lists_page
  page, _, _ = shown(lists_page, size, plural)
  row(page, TITLE).get_by_text(TITLE, exact=True).click()
  expect(page).to_have_url(re.compile(rf"#/messaging/{plural}/dev/{DRAWN[plural][0]}$"))
  screen = page.locator(SCREEN_AT)
  expect(page.get_by_text(TITLE, exact=True).filter(visible=True).first).to_be_visible()
  expect(screen.locator("dd").filter(has_text=re.compile("^dev$")).filter(visible=True).first).to_be_visible()
  expect(screen.get_by_text("Not in an Environment").filter(visible=True)).to_have_count(0)
  expect(screen.locator(".nk-row", has_text="Where it runs")).to_contain_text("environment/environments/dev")
  page.locator('[data-act="cli"]:visible, #shell-commands [data-act="command"]:visible').first.click()
  expect(page.locator(".nk-cli pre, .nk-command pre").filter(visible=True).first).to_contain_text(re.compile(rf"nereus messaging {plural[:-1]} get billing[\s\\]+--workload hello[\s\\]+--environment dev"))
  deletes.shot(page, f"given-{plural}-opened", size)


@SIZES
@each_kind
def test_its_delete_is_the_cli_s_by_its_address_and_both_rights(lists_page, size, plural):
  _, expect = lists_page
  seen = DRAWN[plural][0]
  page, sent, asked = shown(lists_page, size, plural, f"dev/{seen}")
  page.locator(f'{SCREEN_AT}[data-can-delete="known"]').wait_for()
  deletes.press(page)
  box = deletes.dialog_in(page, expect)
  expect(box.locator("h2")).to_have_text(f"Delete {TITLE}?")
  deletes.shot(page, f"given-{plural}-delete", size)
  box.locator('[data-act="cli"]').click()
  expect(page.locator(".nk-cli pre").filter(visible=True)).to_contain_text(re.compile(rf"nereus messaging {plural[:-1]} delete billing[\s\\]+--workload hello[\s\\]+--environment dev"))
  page.keyboard.press("Escape")
  deletes.confirm(page, TITLE)
  expect(page.locator(".nk-outcome-said")).to_have_text(f"{TITLE} deleted")
  expect(row(page, TITLE)).to_have_count(0)
  assert sent == [f"{plural}/hello.dev.billing?environment=dev"]
  for reef, kinds in (("messaging", plural), ("secrets", "bindings")):
    assert {"verb": "delete", "reef": reef, "kinds": kinds} in asked


@SIZES
@each_kind
@pytest.mark.parametrize("missing", ["it", "secrets/bindings"])
def test_who_lacks_one_of_the_two_rights_sees_no_delete(lists_page, size, plural, missing):
  _, expect = lists_page
  gone = f"messaging/{plural}" if missing == "it" else missing
  page, _, _ = shown(lists_page, size, plural, f"dev/{DRAWN[plural][0]}", rights={("delete", each) for each in (f"messaging/{plural}", "secrets/bindings") if each != gone})
  page.locator(f'{SCREEN_AT}[data-can-delete="known"]').wait_for()
  expect(page.get_by_text(TITLE, exact=True).filter(visible=True).first).to_be_visible()
  expect(page.locator('[data-act="delete"]:visible')).to_have_count(0)


@SIZES
@each_kind
def test_who_may_not_see_the_workload_is_told_so_and_deletes_nothing(lists_page, size, plural):
  _, expect = lists_page
  hidden = DRAWN[plural][1]
  page, sent, _ = shown(lists_page, size, plural, f"uid-{hidden}")
  screen = page.locator(SCREEN_AT)
  expect(screen.locator("dd", has_text=HIDDEN).first).to_be_attached()
  expect(screen.locator(".nk-card-foot")).to_have_text("It is given to a Workload you may not see.")
  expect(screen.get_by_text("Not in an Environment").filter(visible=True)).to_have_count(0)
  expect(page.locator('[data-act="delete"]:visible')).to_have_count(0)
  deletes.shot(page, f"given-{plural}-hidden", size)
  assert sent == []


@SIZES
def test_the_topic_and_the_queue_it_is_on_name_it_the_same(lists_page, size):
  _, expect = lists_page
  page, _, _ = shown(lists_page, size, "topics", ORDERS, of="readers")
  used = page.locator(f"{SCREEN_AT} .nk-row")
  expect(used.filter(has_text=f"reader/{TITLE}")).to_have_count(1)
  expect(used.filter(has_text=DRAWN["readers"][1])).to_contain_text(HIDDEN)


@SIZES
def test_the_writers_of_a_queue_name_it_the_same(lists_page, size):
  _, expect = lists_page
  page, _, _ = shown(lists_page, size, "queues", "jobs", of="writers")
  page.locator(f"{SCREEN_AT} .nk-itab-list [role=tab]").nth(1).click()
  rows = page.locator(f'{SCREEN_AT} .nk-itab-panel[data-panel="writers"] tbody tr')
  expect(rows.filter(has_text=TITLE)).to_contain_text("dev")
  expect(rows.filter(has_text=DRAWN["writers"][1])).to_contain_text(HIDDEN)
  baseline.assert_no_overflow(page)


def test_in_portuguese(lists_page):
  _, expect = lists_page
  page, _, _ = shown(lists_page, (1280, 800), "readers", lang="pt-BR")
  expect(row(page, TITLE)).to_have_count(1)
  expect(row(page, DRAWN["readers"][1])).to_contain_text("Dado a um Workload que você não pode ver")
  row(page, DRAWN["readers"][1]).get_by_text(DRAWN["readers"][1], exact=True).click()
  expect(page.locator(f"{SCREEN_AT} .nk-card-foot")).to_have_text("Ele foi dado a um Workload que você não pode ver.")
