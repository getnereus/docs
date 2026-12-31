"""The NDS's pattern of a Reef's screen (#3725, nds/patterns/reef-screen; the mockup docs/specs/portal-pattern/reef-screen.html):
the entry's own page, served as the docs site serves it, on a phone (390 x 844) and on a desktop: the list and its item, a
create, a delete that asks for the name and is refused with what uses the object, what a reader is not shown, the Nereids'
names, and each state's words. Skips when there is no browser."""
import functools
import http.server
import importlib.machinery
import importlib.util
import pathlib
import threading

import pytest

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parents[2]
PHONE, DESKTOP = (390, 844), (1280, 900)


def load(name, path):
  loader = importlib.machinery.SourceFileLoader(name, str(path))
  module = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
  loader.exec_module(module)
  return module


navigation = load("portal_navigation", HERE / "test_portal_navigation_browser.py")


@pytest.fixture
def opened():
  """opened(size) gives the page at that size, in light; a script error on it fails the test."""
  pytest.importorskip("playwright")
  from playwright import sync_api
  handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(REPO))
  handler.log_message = lambda *_: None
  server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
  threading.Thread(target=server.serve_forever, daemon=True).start()
  errors = []
  with sync_api.sync_playwright() as playwright:
    browser = navigation.chromium(playwright)

    def at(size):
      page = browser.new_page(viewport={"width": size[0], "height": size[1]})
      page.on("pageerror", lambda error: errors.append(str(error)))
      page.goto(f"http://127.0.0.1:{server.server_address[1]}/nds/patterns/reef-screen/index.html?theme=light")
      page.wait_for_selector('[data-nds-state="no-screen"] .nk-empty')
      return page, sync_api.expect

    yield at
    browser.close()
  server.shutdown()
  assert errors == []


def stage(page, state):
  return page.locator(f'[data-nds-state="{state}"]')


def test_a_phone_shows_the_list_then_the_item_and_no_piece_passes_the_window(opened):
  page, expect = opened(PHONE)
  ready = stage(page, "ready")
  expect(ready.locator(".nk-split")).to_have_attribute("data-panes", "one")
  page.wait_for_function("(width) => document.documentElement.scrollWidth === width", arg=PHONE[0])
  ready.locator('.nk-pane-row[data-id="example.net"]').click()
  expect(ready.locator(".nk-item-title")).to_contain_text("example.net")
  expect(ready.locator(".nk-notice")).to_contain_text("The registrar holds no domain example.net")
  expect(ready.locator(".nk-fab")).to_be_hidden()
  ready.locator(".nk-item-back").click()
  expect(ready.locator('.nk-pane-row[data-id="example.net"]')).to_be_visible()
  expect(ready.locator(".nk-fab")).to_be_visible()


def test_a_delete_asks_for_the_name_and_a_zone_in_use_is_refused_with_what_uses_it(opened):
  page, expect = opened(DESKTOP)
  ready = stage(page, "ready")
  # Beside its list a kind opens on its first object.
  expect(ready.locator(".nk-item-title")).to_contain_text("example.com")
  ready.locator('[data-own="zones"]').click()
  expect(ready.locator('.nk-pane-row[data-id="example.com"]')).to_have_attribute("aria-current", "true")
  ready.locator('.nk-item-bar [data-act="delete"]').evaluate("(node) => node.click()")
  ok = page.locator('dialog [data-act="ok"]')
  expect(ok).to_be_disabled()
  page.locator('dialog [data-act="name"]').fill("example.com")
  ok.click()
  expect(ready.locator(".nk-item-head .nk-notice, .nk-notice").first).to_have_text("Not deleted: zone/example.com is used by 8 objects. Change or delete them first.")
  expect(ready.locator(".nk-item-body .nk-row")).to_have_count(3)
  ready.locator('[data-act="used-more"]').click()
  expect(ready.locator(".nk-item-body .nk-row")).to_have_count(8)
  expect(ready.locator('.nk-pane-row[data-id="example.com"]')).to_have_count(1)


def delete(page, ready, name):
  ready.locator(f'.nk-pane-row[data-id="{name}"]').click()
  ready.locator('.nk-item-bar [data-act="delete"]').evaluate("(node) => node.click()")
  page.locator('dialog [data-act="name"]').fill(name)
  page.locator('dialog [data-act="ok"]').click()


def test_a_delete_the_api_takes_removes_the_row(opened):
  page, expect = opened(DESKTOP)
  ready = stage(page, "ready")
  delete(page, ready, "example.net")
  expect(ready.locator('.nk-pane-row[data-id="example.net"]')).to_have_count(0)
  expect(ready.locator('[data-own="domains"] .tab-count')).to_have_text("8")
  expect(page.locator(".nk-snack")).to_contain_text("edge/domains/example.net deleted")


def test_a_refusal_that_comes_after_the_person_left_the_tab_keeps_the_zone_and_is_said(opened):
  page, expect = opened(DESKTOP)
  ready = stage(page, "ready")
  ready.locator('[data-own="zones"]').click()
  delete(page, ready, "example.com")
  ready.locator('[data-own="domains"]').click()
  expect(page.locator(".nk-snack")).to_contain_text("Not deleted: zone/example.com is used by 8 objects.")
  expect(ready.locator('[data-own="zones"] .tab-count')).to_have_text("2")


def test_the_list_folded_away_comes_back_with_escape_and_an_edit_is_drawn(opened):
  page, expect = opened(DESKTOP)
  ready = stage(page, "ready")
  ready.locator("[data-split-widen]").click()
  expect(ready.locator(".nk-pane-list")).to_be_hidden()
  page.keyboard.press("Escape")
  expect(ready.locator(".nk-pane-list")).to_be_visible()
  expect(ready.locator("[data-split-widen]")).to_have_attribute("aria-expanded", "true")
  ready.locator(".nk-item-own").get_by_role("button", name="Edit", exact=True).click()
  dialog = page.locator("dialog[open]")
  dialog.locator('input[name="zone"]').fill("example.org")
  dialog.get_by_role("button", name="Save", exact=True).click()
  expect(ready.locator('.nk-pane-row[data-id="example.com"] .nk-pane-row-meta')).to_have_text("Nameservers from zone example.org")


def test_a_create_opens_the_new_object_and_a_name_taken_stays_in_the_sheet(opened):
  page, expect = opened(DESKTOP)
  ready = stage(page, "ready")
  ready.locator('[data-own="zones"]').click()
  ready.locator(".nk-fab").click()
  dialog = page.locator("dialog[open]")
  dialog.locator('input[name="name"]').fill("example.com")
  dialog.get_by_role("button", name="Create", exact=True).click()
  expect(dialog.get_by_role("alert")).to_contain_text("edge/zones/example.com already exists")
  dialog.locator('input[name="name"]').fill("example.edu")
  dialog.get_by_role("button", name="Create", exact=True).click()
  expect(ready.locator(".nk-item-title")).to_contain_text("example.edu")
  expect(ready.locator('[data-own="zones"] .tab-count')).to_have_text("3")


def test_a_reader_is_shown_nothing_that_writes(opened):
  page, expect = opened(DESKTOP)
  reader = stage(page, "reader")
  expect(reader.locator(".nk-item-title")).to_contain_text("example.org")
  expect(reader.locator(".nk-fab")).to_be_hidden()
  expect(reader.locator(".nk-swipe")).to_have_count(0)
  expect(reader.locator(".nk-subjects-lead .nk-row")).to_have_text(["domain/example.netTakes its nameservers"])
  reader.locator(".nk-subjects-lead .nk-row").click()
  expect(reader.locator(".nk-item-title")).to_contain_text("example.net")
  expect(reader.locator(".nk-subjects-side .nk-row")).to_have_text(["zone/example.orgGives its nameservers", "godaddyThe Nereid that looks after it"])
  expect(reader.locator(".nk-subjects-side a.nk-row")).to_have_count(1)
  expect(reader.locator(".nk-item-bar .nk-bar-button:visible")).to_have_text(["Show YAML", "Command", "Close"])


def test_the_nereid_is_named_and_filters_only_when_there_is_a_choice(opened):
  page, expect = opened(DESKTOP)
  two = stage(page, "nereids")
  two.locator('[data-id="nereid-reference-edge"]').click()
  expect(two.locator(".nk-pane-row")).to_have_count(3)
  expect(two.locator(".nk-pane-row-meta").first).to_contain_text("reference-edge")
  for one in ("ready", "reader"):
    expect(stage(page, one).locator('[data-id^="nereid-"]:visible')).to_have_count(0)


def test_each_state_says_its_words(opened):
  page, expect = opened(PHONE)
  expect(stage(page, "loading").locator(".nk-split")).to_have_attribute("data-loading", "")
  expect(stage(page, "loading").locator(".nk-pane-list .nk-refresh")).to_contain_text("Updating")
  expect(stage(page, "refused").locator(".nk-notice")).to_contain_text("is used by 8 objects")
  for state, words in (("empty", "No domains yet"), ("failed", "The domains could not be read"), ("no-access", "You have no access to Domains here."),
                       ("no-screen", "This Reef has no screen yet: use it with the CLI.")):
    expect(stage(page, state).locator(".nk-empty-title")).to_have_text(words)
  expect(stage(page, "no-screen").locator(".reef-tabs")).to_have_count(0)
  # A Reef that is not installed has no state of its own (owner, 2026-12-24).
  expect(stage(page, "not-installed")).to_have_count(0)
  expect(stage(page, "unserved").locator(".nk-reef-unserved span").first).to_have_text("Nothing looks after Domains here yet.")
  expect(stage(page, "unserved").locator(".nk-pane-row")).to_have_count(9)
  failed = stage(page, "failed")
  failed.locator(".nk-empty .nk-button").click()
  expect(failed.locator(".nk-pane-row")).to_have_count(9)


def test_a_kind_with_no_state_draws_no_chip_no_notice_and_no_sort_by_it(opened):
  page, expect = opened(DESKTOP)
  sessions = stage(page, "stateless")
  # The rooms Reef's kinds are on the table (#4694); this page has no shell, so the item keeps its own head and its way back.
  names = sessions.locator(".nk-data-table a[data-kind]")
  expect(names).to_have_text(["billing-20261224-0912", "ops-20261223-0930"])
  expect(sessions.locator(".nk-data-table th [data-act=sort]")).to_have_text(["Name", "Messages", "Created"])
  names.last.click()
  expect(sessions.locator(".nk-item-title")).to_be_visible()
  expect(sessions.locator(".nk-item-title")).to_contain_text("ops-20261223-0930")
  expect(sessions.locator(".nk-state-chip")).to_have_count(0)
  expect(sessions.locator(".nk-item-head .nk-notice")).to_be_hidden()
  sessions.get_by_text("All Sessions").click()
  expect(names).to_have_count(2)
  expect(names.first).to_be_visible()
