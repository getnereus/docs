"""A Reef's screen opens from the list of screens of the last visit (#4929), before GET /v1/screens answers, and the answer corrects
it: a Reef that left closes its screen, and one the last visit did not have waits for the answer. The list is one person's, on one
device, gone at sign-out. Skips when there is no browser."""
import importlib.machinery
import importlib.util
import json
import pathlib

import pytest

HERE = pathlib.Path(__file__).resolve().parent


def load(name, path):
  loader = importlib.machinery.SourceFileLoader(name, str(path))
  module = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
  loader.exec_module(module)
  return module


opening = load("portal_opening_browser", HERE / "test_portal_opening_browser.py")
rooms, seen = opening.rooms, opening.seen
lists_page = rooms.lists_page
PHONE, DESKTOP, SIZES = opening.PHONE, opening.DESKTOP, opening.SIZES
SCREENS, DRAWN, OPENING, ROWS = opening.SCREENS, opening.DRAWN, opening.OPENING, opening.ROWS
KEY = "nereus.reefs"
ROOMS = "#/rooms/rooms"
ROOMS_TAB = '#tabs [data-tab="rooms"]'
NOWHERE = '#screen > [data-panel="nowhere"]'
HELD = "() => window.localStorage.getItem('nereus.reefs') !== null"
NO_ROOMS = {**SCREENS, "reefs": [each for each in SCREENS["reefs"] if each["name"] != "rooms"]}
# The stand's sign-in library, with whose token it is and a sign-out that says it ran.
SIGNED = opening.SIGNED.replace("state: %s", 'state: %s, profile: { sub: "%s" }').replace(
  "getUser()", "signinSilent() { return Promise.reject(Object.assign(new Error('ended'), { error: 'invalid_grant' })); }\n    signoutRedirect() { document.body.dataset.signedOut = 'yes'; return new Promise(() => {}); }\n    getUser()", 1)


def signs_in(page, sub, state="undefined"):
  page.unroute("**/vendor/oidc-client-ts-*")
  page.route("**/vendor/oidc-client-ts-*", lambda route: route.fulfill(content_type="text/javascript", body=SIGNED % (state, sub)))


def visited(opened, size, first=SCREENS, sub="ana"):
  """A first visit of a person, its screens read and kept; what comes next is another visit."""
  page, _ = rooms.opened_at(opened, size, person=rooms.PERSON)
  api = seen.Screens(page, first)
  api.url = page.evaluate("location.origin")
  signs_in(page, sub)
  opening.began(page, f"{api.url}/#/status")
  page.wait_for_function(HELD)
  return page, api


def again(page, api, route=ROOMS, held=True):
  """Another visit, its read of the Reefs held."""
  api.held, api.count = held, 0
  page.goto("about:blank")
  page.goto(f"{api.url}/{route}")


@SIZES
def test_on_a_second_visit_the_screen_opens_before_the_api_answers(lists_page, size):
  opened, expect = lists_page
  page, api = visited(opened, size)
  again(page, api)
  expect(page.locator(DRAWN)).to_be_visible()
  expect(page.locator("#app-title")).to_have_text("Rooms")
  api.asked(1)
  page.locator(rooms.SCREEN_AT).evaluate("(node) => { node.dataset.same = 'yes'; }")
  api.release()
  # The same answer: nothing is drawn again.
  page.wait_for_timeout(300)
  expect(page.locator(rooms.SCREEN_AT)).to_have_attribute("data-same", "yes")
  opening.never_others(page)
  opening.address_kept(page, ROOMS)
  opening.titles_are(page, ["Rooms"])


@SIZES
def test_a_reef_that_left_since_closes_its_screen_and_is_not_kept(lists_page, size):
  opened, expect = lists_page
  page, api = visited(opened, size)
  again(page, api)
  expect(page.locator(DRAWN)).to_be_visible()
  api.says(NO_ROOMS)
  api.release()
  expect(page.locator(NOWHERE)).to_have_text(seen.GONE)
  expect(page.locator(ROOMS_TAB)).not_to_be_attached()
  page.wait_for_function("() => !JSON.parse(JSON.parse(localStorage.getItem('nereus.reefs')).text).reefs.some((each) => each.name === 'rooms')")
  again(page, api)
  expect(page.locator(ROWS)).to_have_count(5)
  expect(page.locator(DRAWN)).to_have_count(0)
  api.release()
  expect(page.locator(NOWHERE)).to_have_text(opening.NO_PAGE)


@SIZES
def test_another_person_on_the_device_gets_nothing_of_the_first(lists_page, size):
  opened, expect = lists_page
  page, api = visited(opened, size)
  # What the page's menu and screens ever had, from its first moment.
  page.add_init_script("""(() => { window.__rooms = 0; new MutationObserver(() => {
    window.__rooms += document.querySelectorAll('[data-tab="rooms"], [data-panel^="rooms/"]').length; }).observe(document, { childList: true, subtree: true }); })()""")
  signs_in(page, "bia")
  api.says(NO_ROOMS)
  again(page, api)
  expect(page.locator(ROWS)).to_have_count(5)
  api.asked(1)
  page.wait_for_function("() => localStorage.getItem('nereus.reefs') === null", timeout=1000)
  api.release()
  expect(page.locator(NOWHERE)).to_have_text(opening.NO_PAGE)
  page.wait_for_function("() => window.__rooms === 0", timeout=1000)
  page.wait_for_function("() => JSON.parse(localStorage.getItem('nereus.reefs')).person === 'bia'")


@SIZES
@pytest.mark.parametrize("installed", [True, False], ids=["installed", "unknown"])
def test_a_screen_the_last_visit_did_not_have_waits_for_the_answer(lists_page, size, installed):
  """A Reef installed since then is never said not to exist."""
  opened, expect = lists_page
  page, api = visited(opened, size, first=NO_ROOMS)
  again(page, api)
  expect(page.locator('#tabs [data-tab="scm"]')).to_be_attached()
  expect(page.locator(ROWS)).to_have_count(5)
  expect(page.locator(NOWHERE)).to_be_hidden()
  api.says(SCREENS if installed else NO_ROOMS)
  api.release()
  if installed:
    expect(page.locator(DRAWN)).to_be_visible()
    opening.titles_are(page, ["Rooms"])
  else:
    expect(page.locator(NOWHERE)).to_have_text(opening.NO_PAGE)
  expect(page.locator(OPENING)).to_have_count(0)
  opening.never_others(page)
  opening.address_kept(page, ROOMS)


def served(*items):
  """The screens with those a Reef's own Nereid serves."""
  return {**SCREENS, "items": list(items)}


@SIZES
@pytest.mark.parametrize("has", [True, False], ids=["new", "unknown"])
def test_a_tab_a_reefs_nereid_serves_since_then_waits_for_the_answer(lists_page, size, has):
  """The Reef is in the last visit's list, without the tab asked for: Status is not shown while the API has not said."""
  opened, expect = lists_page
  sessions, decks = rooms.reefs.navigation.PRESENTATIONS
  page, api = visited(opened, size, first=served(decks))
  page.route("**/reefs/presentations/ui/drive.js", lambda route: route.fulfill(content_type="text/javascript", body=rooms.reefs.navigation.MODULE % (sessions["element"], "Sessions")))
  again(page, api, route="#/presentations/sessions")
  expect(page.locator('#tabs [data-tab="presentations"]')).to_be_attached()
  expect(page.locator(ROWS)).to_have_count(5)
  opening.never_others(page)
  api.says(served(sessions, decks) if has else served(decks))
  api.release()
  if has:
    expect(page.locator(sessions["element"])).to_be_visible()
    opening.never_others(page)
  else:
    # As on a first visit.
    expect(page.locator("#status")).to_be_visible()
  expect(page.locator(OPENING)).to_have_count(0)


@pytest.mark.parametrize("first", ["refused", "answered"])
def test_a_screen_whose_module_has_another_name_now_opens_from_it(lists_page, first):
  """The last visit's module is gone: refused before the API answers, or only after it."""
  opened, expect = lists_page
  usage = rooms.reefs.navigation.USAGE
  page, api = visited(opened, PHONE, first=served(usage))
  old = []
  page.route("**/reefs/usage/ui/usage.js", lambda route: old.append(route))
  page.route("**/reefs/usage/ui/usage-2.js", lambda route: route.fulfill(content_type="text/javascript", body=rooms.reefs.navigation.MODULE % (usage["element"], "Usage")))
  api.says(served({**usage, "module": "usage-2.js"}))
  with page.expect_request("**/reefs/usage/ui/usage.js"):
    again(page, api, route="#/usage/usage")
  # The request is announced before its route holds it.
  for _ in range(100):
    if old:
      break
    page.wait_for_timeout(20)
  panel = page.locator('#screen > [data-panel="usage/nereus-usage"]')
  if first == "answered":
    api.release()
    page.wait_for_function("() => localStorage.getItem('nereus.reefs').includes('usage-2.js')")
  old[0].fulfill(status=404, body="")
  if first == "refused":
    expect(panel.locator("dl")).to_be_visible()
    api.release()
  expect(panel.locator(usage["element"])).to_be_visible()
  expect(panel.locator("dl")).to_have_count(0)


@pytest.mark.parametrize("status, kept", [(401, True), (403, False)])
def test_a_refused_person_loses_the_kept_screens_and_one_whose_sign_in_ended_does_not(lists_page, status, kept):
  """403: the person may not read the screens, so the next visit starts with none. 401: only the sign-in ended, the same person returns."""
  opened, expect = lists_page
  page, api = visited(opened, PHONE)
  api.says({"error": {"code": status, "message": "refused"}}, status=status)
  with page.expect_console_message(lambda each: "the reefs' screens were not read again" in each.text):
    again(page, api, held=False)
  page.wait_for_function("(kept) => (localStorage.getItem('nereus.reefs') !== null) === kept", arg=kept, timeout=2000)
  expect(page.locator(rooms.SCREEN_AT)).to_be_visible()


def test_a_failed_read_leaves_the_open_screen_and_offers_try_again_where_one_waits(lists_page):
  opened, expect = lists_page
  page, api = visited(opened, PHONE, first=NO_ROOMS)
  api.says(NO_ROOMS, status=500)
  again(page, api, held=False)
  button = page.locator(opening.RETRY)
  expect(button).to_have_text("Try again")
  page.evaluate("() => { location.hash = '#/scm/mirrors'; }")
  expect(page.locator("nereus-reef-screen:visible .nk-split")).to_be_visible()
  page.evaluate("(at) => { location.hash = at; }", ROOMS)
  expect(button).to_be_visible()
  api.says(SCREENS)
  button.click()
  expect(page.locator(DRAWN)).to_be_visible()


def test_back_from_signing_in_again_opens_the_screen_that_asked_from_the_last_visit(lists_page):
  opened, expect = lists_page
  page, api = visited(opened, PHONE)
  signs_in(page, "ana", '{ screen: "rooms/nereus-reef-screen" }')
  again(page, api, route="")
  expect(page.locator(DRAWN)).to_be_visible()
  opening.never_others(page)


@pytest.mark.parametrize("value", ["{", "x" * 2000001, "old"], ids=["broken", "oversized", "old"])
def test_a_kept_value_that_is_none_starts_as_a_first_visit(lists_page, value):
  opened, expect = lists_page
  page, api = visited(opened, PHONE)
  page.evaluate("([key, value]) => localStorage.setItem(key, value)", [KEY, json.dumps(SCREENS) if value == "old" else value])
  again(page, api)
  expect(page.locator(ROWS)).to_have_count(5)
  api.release()
  expect(page.locator(DRAWN)).to_be_visible()


def test_a_kept_name_goes_into_the_page_as_text(lists_page):
  opened, expect = lists_page
  page, api = visited(opened, DESKTOP)
  page.evaluate("""() => {
    const kept = JSON.parse(localStorage.getItem('nereus.reefs'));
    const answer = JSON.parse(kept.text);
    answer.reefs.find((each) => each.name === 'rooms').screen.title.en = '<img src=x onerror="window.__ran=1">Rooms';
    localStorage.setItem('nereus.reefs', JSON.stringify({ ...kept, text: JSON.stringify(answer) }));
  }""")
  again(page, api)
  expect(page.locator(ROOMS_TAB)).to_contain_text("<img src=x")
  expect(page.locator("img[src=x]")).to_have_count(0)
  api.release()
  expect(page.locator(ROOMS_TAB)).not_to_contain_text("<img")
  page.wait_for_function("() => window.__ran === undefined", timeout=1000)


def test_a_browser_that_refuses_its_storage_starts_as_a_first_visit(lists_page):
  opened, expect = lists_page
  page, api = visited(opened, PHONE)
  page.add_init_script("""for (const name of ['getItem', 'setItem', 'removeItem']) {
    const own = Storage.prototype[name];
    Storage.prototype[name] = function (key, ...more) { if (key === 'nereus.reefs') { throw new Error('refused'); } return own.call(this, key, ...more); };
  }""")
  again(page, api)
  expect(page.locator(ROWS)).to_have_count(5)
  api.release()
  expect(page.locator(DRAWN)).to_be_visible()


def test_sign_out_takes_the_kept_screens_away(lists_page):
  opened, expect = lists_page
  page, api = visited(opened, DESKTOP)
  again(page, api, route="#/profile/sign-in", held=False)
  page.locator('#profile-signout [data-action="signout"]').click()
  expect(page.locator("body")).to_have_attribute("data-signed-out", "yes")
  page.wait_for_function("() => window.localStorage.getItem('nereus.reefs') === null")
