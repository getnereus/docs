"""The refusals of the portal's own screens (#3516, the NDS's messages guideline, M1 to M3) in the real portal on a stand-in
API: what did not happen, why, and the next step, on the screen until it is closed or its step is taken; never a method, a
path, a status or the browser's own text; the API's words drawn as text; the focus, the screen reader's announcement and
the phone's sizes. The Serves card's own are test_portal_environment_serves_browser.py's, the Teams' are
test_list_row_browser.py's and test_teams_browser.py's. NEREUS_REFUSAL_SHOTS=<folder> keeps a picture of one at each size.
Skips when there is no browser."""
import os
import pathlib
import re

import pytest

HERE = pathlib.Path(__file__).resolve().parent


def load(name, path):
  import importlib.machinery
  import importlib.util
  loader = importlib.machinery.SourceFileLoader(name, str(path))
  module = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
  loader.exec_module(module)
  return module


actions = load("portal_environment_actions", HERE / "test_portal_environment_actions_browser.py")
navigation = actions.navigation
portal_page = navigation.portal_page

ENV = actions.ENV
ONE = f"{ENV}/shop-dev"
# What no screen says: the call, its status, or a browser's own text.
RAW = re.compile(r"/v1/|\b(GET|PUT|POST|DELETE) |: [45]\d\d\b|Failed to fetch|NetworkError|Load failed")
SIZES = [(390, 844), (412, 640), (1440, 900)]
OFFLINE = "The API could not be reached: check the connection."


def on_shop(open_page, width=1440, height=900, scheme="light", locale="en-US", **more):
  page = navigation.environments(navigation.home(open_page([], width=width, height=height, scheme=scheme, locale=locale, api=actions.writable(), **more)))
  page.evaluate("() => { window.location.hash = '#/environments/shop-dev'; }")
  page.locator("#env-name").filter(has_text="shop-dev").wait_for()
  return page


def act(page, name):
  """Presses an action of the open item, in its command bar or in More (test_portal_split_browser.py's act); answers the
  control pressed."""
  actions.split.act(page, name)
  own = page.locator(f'#env-one .nk-item-own [data-act="{name}"]')
  return own if own.is_visible() else page.locator("#env-one .nk-item-more")


def save(page):
  pressed = act(page, "edit")
  page.locator('.nk-sheet [data-act="ok"]').click()
  return pressed


def delete(page):
  act(page, "delete")
  box = page.locator(".nk-dialog")
  box.wait_for()
  typed = box.locator("input")
  if typed.count():
    typed.fill("shop-dev")
  box.locator('[data-act="ok"]').click()


def refusal(page):
  return page.locator(".nk-snack[data-refused]")


def says(page, expect, lines, step=None):
  expect(refusal(page).locator("p")).to_have_text(lines)
  expect(refusal(page).locator(".nk-snack-action")).to_have_text([step] if step else [])
  expect(refusal(page)).not_to_have_text(RAW)


def cut(page, method):
  """The write never reaches the API: the browser is offline for it."""
  def route(each):
    if each.request.method == method:
      each.abort("internetdisconnected")
    else:
      each.fallback()
  page.route(f"**{ONE}", route)
  return lambda: page.unroute(f"**{ONE}", route)


CASES = [
  ("silent-502", (502, {}), ["shop-dev was not saved", "The API failed."], "Try again"),
  ("words-503", (503, {"error": {"message": "the cluster is away"}}), ["shop-dev was not saved", "the cluster is away"], "Try again"),
  ("silent-403", (403, {}), ["shop-dev was not saved", "You are not allowed to do this.", "Ask an administrator of this Environment."], None),
  ("words-400", (400, {"error": {"message": "expires: 2y is too long"}}), ["shop-dev was not saved", "expires: 2y is too long"], "Edit again"),
  ("silent-422", (422, {}), ["shop-dev was not saved", "The API refused it."], "Edit again"),
]


@pytest.mark.parametrize("answer,lines,step", [each[1:] for each in CASES], ids=[each[0] for each in CASES])
def test_a_refused_save_says_what_why_and_the_next_step(portal_page, answer, lines, step):
  open_page, expect = portal_page
  page = on_shop(open_page)
  page.stand.api[f"PUT {ONE}"] = answer
  save(page)
  expect(refusal(page)).to_have_attribute("role", "alert")
  says(page, expect, lines, step)


def test_offline_a_save_says_so_in_words_and_try_again_sends_it(portal_page):
  open_page, expect = portal_page
  page = on_shop(open_page)
  back = cut(page, "PUT")
  save(page)
  says(page, expect, ["shop-dev may not have been saved", OFFLINE], "Try again")
  # Still offline: the same refusal again, one on the screen.
  refusal(page).locator(".nk-snack-action").click()
  says(page, expect, ["shop-dev may not have been saved", OFFLINE], "Try again")
  expect(page.locator(".nk-snack")).to_have_count(1)
  back()
  refusal(page).locator(".nk-snack-action").click()
  expect(page.locator(".nk-snack")).to_have_text("shop-dev saved")
  assert len([key for key, _ in page.stand.bodies if key == f"PUT {ONE}"]) == 1


def test_an_api_that_does_not_answer_in_time_says_so(portal_page):
  open_page, expect = portal_page
  page = on_shop(open_page, clock=True)
  held = []
  page.route(f"**{ONE}", lambda route: held.append(route) if route.request.method == "PUT" else route.fallback())
  with page.expect_request(lambda request: request.method == "PUT"):
    save(page)
  page.clock.run_for(21000)
  says(page, expect, ["shop-dev may not have been saved", "The API did not answer in time."], "Try again")
  for each in held:
    each.abort()


def test_a_sign_in_that_ended_offers_to_sign_in_again(portal_page):
  open_page, expect = portal_page
  page = on_shop(open_page, script="window.__signins = 0;")
  page.evaluate("() => { window.oidc.UserManager.prototype.signinRedirect = () => { window.__signins += 1; return Promise.resolve(); }; }")
  page.stand.api[f"PUT {ONE}"] = (401, {"error": {"message": "invalid token"}})
  save(page)
  says(page, expect, ["shop-dev was not saved", "Your sign-in ended"], "Sign in again")
  refusal(page).locator(".nk-snack-action").click()
  page.wait_for_function("() => window.__signins === 1")


def test_a_save_that_never_left_says_it_was_not_saved(portal_page):
  """The read before the write is what failed: nothing was sent, so the words say it."""
  open_page, expect = portal_page
  page = on_shop(open_page)
  act(page, "edit")
  page.locator(".nk-sheet").wait_for()
  cut(page, "GET")
  page.locator('.nk-sheet [data-act="ok"]').click()
  says(page, expect, ["shop-dev was not saved", OFFLINE], "Try again")
  assert not [key for key, _ in page.stand.bodies if key == f"PUT {ONE}"]


def test_a_save_of_an_environment_that_is_gone_offers_the_list_again(portal_page):
  """Its form would open on what the list still holds and be refused again."""
  open_page, expect = portal_page
  page = on_shop(open_page)
  page.stand.api[f"PUT {ONE}"] = (404, {"error": {"message": "environments/shop-dev not found"}})
  save(page)
  says(page, expect, ["shop-dev was not saved", "environments/shop-dev not found"], "Refresh the list")
  with page.expect_request(f"**{ENV}"):
    refusal(page).locator(".nk-snack-action").click()


def test_an_open_refusal_closes_when_the_person_goes_to_another_screen(portal_page):
  open_page, expect = portal_page
  page = on_shop(open_page)
  page.stand.api[f"PUT {ONE}"] = (400, {"error": {"message": "expires: too long"}})
  save(page)
  says(page, expect, ["shop-dev was not saved", "expires: too long"], "Edit again")
  # Another Environment is the same screen: it stays.
  page.evaluate("() => { window.location.hash = '#/environments/staging'; }")
  page.locator("#env-name").filter(has_text="staging").wait_for()
  expect(refusal(page)).to_be_visible()
  page.locator('#tabs [data-tab="status"]').click()
  expect(page.locator("#status")).to_be_visible()
  expect(refusal(page)).to_have_count(0)


@pytest.mark.parametrize("answer", [(403, {}), (502, {})])
def test_an_open_refusal_closes_when_the_language_changes(portal_page, answer):
  open_page, expect = portal_page
  page = on_shop(open_page)
  page.stand.api[f"PUT {ONE}"] = answer
  save(page)
  expect(refusal(page).locator(".nk-snack-what")).to_have_text("shop-dev was not saved")
  page.locator('[data-language="pt-BR"]').first.dispatch_event("click")
  expect(page.locator("html")).to_have_attribute("lang", "pt-BR")
  expect(refusal(page)).to_have_count(0)


def test_edit_again_opens_the_form_as_it_was_typed(portal_page):
  open_page, expect = portal_page
  page = on_shop(open_page)
  page.stand.api[f"PUT {ONE}"] = (400, {"error": {"message": "expires: too long"}})
  act(page, "edit")
  field = page.locator('.nk-sheet input[name="expires"]')
  field.fill("9d")
  page.locator('.nk-sheet [data-act="ok"]').click()
  says(page, expect, ["shop-dev was not saved", "expires: too long"], "Edit again")
  refusal(page).locator(".nk-snack-action").click()
  expect(field).to_have_value("9d")
  page.stand.api[f"PUT {ONE}"] = (200, {"result": "configured"})
  page.locator('.nk-sheet [data-act="ok"]').click()
  expect(page.locator(".nk-snack")).to_have_text("shop-dev saved")
  sent = [body["spec"]["expires"] for key, body in page.stand.bodies if key == f"PUT {ONE}"]
  assert len(sent) == 2 and sent[0] == sent[1], sent


def test_edit_again_of_an_environment_the_list_no_longer_has_says_so(portal_page):
  open_page, expect = portal_page
  page = on_shop(open_page)
  page.stand.api[f"PUT {ONE}"] = (400, {"error": {"message": "expires: too long"}})
  save(page)
  says(page, expect, ["shop-dev was not saved", "expires: too long"], "Edit again")
  code, found = page.stand.api[ENV]
  page.stand.api[ENV] = (code, {"items": [each for each in found["items"] if each["metadata"]["name"] != "shop-dev"]})
  page.locator('#env-list > .nk-refresh [data-act="refresh"]').click()
  expect(page.locator("#environments .nk-pane-row-name").filter(has_text="shop-dev")).to_have_count(0)
  refusal(page).locator(".nk-snack-action").click()
  says(page, expect, ["shop-dev cannot be edited", "Environment shop-dev is not among the ones you see."], "Refresh the list")
  expect(page.locator(".nk-sheet")).to_have_count(0)
  with page.expect_request(f"**{ENV}"):
    refusal(page).locator(".nk-snack-action").click()


def test_a_delete_that_was_lost_and_is_gone_the_next_time_says_deleted(portal_page):
  open_page, expect = portal_page
  page = on_shop(open_page)
  back = cut(page, "DELETE")
  delete(page)
  says(page, expect, ["shop-dev may not have been deleted", OFFLINE], "Try again")
  back()
  page.stand.api[f"DELETE {ONE}"] = (404, {"error": {"message": "environments/shop-dev not found"}})
  refusal(page).locator(".nk-snack-action").click()
  expect(page.locator(".nk-snack")).to_have_text("shop-dev deleted")
  expect(refusal(page)).to_have_count(0)


def test_a_refused_delete_offers_the_list_again_when_asking_again_cannot_help(portal_page):
  open_page, expect = portal_page
  page = on_shop(open_page)
  page.stand.api[f"DELETE {ONE}"] = (404, {"error": {"message": "environments/shop-dev not found"}})
  delete(page)
  says(page, expect, ["shop-dev was not deleted", "environments/shop-dev not found"], "Refresh the list")


def test_the_api_s_words_are_text_never_markup(portal_page):
  open_page, expect = portal_page
  page = on_shop(open_page)
  words = '<img src=x onerror="window.hit=1"> <b>no</b> <a href="https://example.com">here</a>'
  page.stand.api[f"PUT {ONE}"] = (400, {"error": {"message": words}})
  save(page)
  says(page, expect, ["shop-dev was not saved", words], "Edit again")
  expect(refusal(page).locator("img, b, a")).to_have_count(0)
  page.wait_for_function("() => window.hit === undefined")


def test_a_second_refusal_takes_the_place_of_the_first(portal_page):
  open_page, expect = portal_page
  page = on_shop(open_page)
  page.stand.api[f"PUT {ONE}"] = (502, {})
  save(page)
  says(page, expect, ["shop-dev was not saved", "The API failed."], "Try again")
  page.stand.api[f"DELETE {ONE}"] = (403, {"error": {"message": "not yours to delete"}})
  delete(page)
  says(page, expect, ["shop-dev was not deleted", "not yours to delete", "Ask an administrator of this Environment."])
  expect(page.locator(".nk-snack")).to_have_count(1)
  # The first one's step went with it: nothing was saved again.
  assert len([key for key, _ in page.stand.bodies if key == f"PUT {ONE}"]) == 1


def test_a_refusal_that_arrives_after_the_person_left_names_its_environment_and_pulls_nobody_back(portal_page):
  open_page, expect = portal_page
  page = on_shop(open_page)
  held = []
  page.route(f"**{ONE}", lambda route: held.append(route) if route.request.method == "PUT" else route.fallback())
  with page.expect_request(lambda request: request.method == "PUT"):
    save(page)
  page.locator('#tabs [data-tab="status"]').click()
  expect(page.locator("#status")).to_be_visible()
  there = page.locator('#tabs [data-tab="status"]')
  there.focus()
  held[0].fulfill(status=502, json={})
  says(page, expect, ["shop-dev was not saved", "The API failed."], "Try again")
  expect(page.locator("#status")).to_be_visible()
  expect(there).to_be_focused()
  # Closed there, the focus is on something of the screen shown, never lost on the page.
  refusal(page).locator(".nk-snack-close").focus()
  page.keyboard.press("Enter")
  expect(refusal(page)).to_have_count(0)
  expect(page.locator("body :focus")).to_be_visible()


@pytest.mark.parametrize("how", ["close", "escape"])
def test_it_stays_until_closed_and_the_focus_goes_back_to_the_control_pressed(portal_page, how):
  open_page, expect = portal_page
  page = on_shop(open_page, clock=True)
  page.stand.api[f"PUT {ONE}"] = (502, {})
  pressed = save(page)
  says(page, expect, ["shop-dev was not saved", "The API failed."], "Try again")
  page.clock.run_for(60000)
  expect(refusal(page)).to_be_visible()
  # It announces itself and takes no focus.
  expect(refusal(page).locator(":focus")).to_have_count(0)
  refusal(page).locator(".nk-snack-close").focus()
  page.keyboard.press("Enter" if how == "close" else "Escape")
  expect(refusal(page)).to_have_count(0)
  expect(pressed).to_be_focused()


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("size", SIZES, ids=[f"{w}x{h}" for w, h in SIZES])
def test_every_part_of_it_is_in_reach_at_every_size(portal_page, size, scheme):
  open_page, expect = portal_page
  page = on_shop(open_page, width=size[0], height=size[1], scheme=scheme)
  why = "the Nereid of this Environment refused the spec: the Project payments/checkout/api is not one it may serve, and its expiry passes the 30 days its Mandate allows"
  page.stand.api[f"PUT {ONE}"] = (400, {"error": {"message": why}})
  save(page)
  says(page, expect, ["shop-dev was not saved", why], "Edit again")
  expect(page.locator(".nk-sheet")).to_have_count(0)
  bar = refusal(page).bounding_box()
  assert bar["x"] >= 0 and bar["y"] >= 0 and bar["x"] + bar["width"] <= size[0] and bar["y"] + bar["height"] <= size[1], bar
  for part in (".nk-snack-what", ".nk-snack-why", ".nk-snack-action", ".nk-snack-close"):
    each = refusal(page).locator(part)
    # What is under its middle is the part itself: nothing covers it.
    page.wait_for_function("(node) => { const box = node.getBoundingClientRect(); return node.contains(document.elementFromPoint(box.left + box.width / 2, box.top + box.height / 2)); }", arg=each.element_handle())
  for part in (".nk-snack-action", ".nk-snack-close"):
    # The laid out height: its arrival scales it for a moment.
    page.wait_for_function("(node) => node.offsetHeight >= 36", arg=refusal(page).locator(part).element_handle())
  page.wait_for_function("() => document.documentElement.scrollWidth <= window.innerWidth")
  folder = os.environ.get("NEREUS_REFUSAL_SHOTS")
  if folder:
    pathlib.Path(folder).mkdir(parents=True, exist_ok=True)
    page.screenshot(path=f"{folder}/refusal-{size[0]}x{size[1]}-{scheme}.png")


def test_a_copy_the_browser_refused_shows_the_command(portal_page):
  open_page, expect = portal_page
  page = on_shop(open_page)
  page.evaluate("() => Object.defineProperty(navigator, 'clipboard', { configurable: true, value: { writeText: async () => { throw new Error('denied'); } } })")
  act(page, "kubeconfig")
  says(page, expect, ["The command was not copied", "The browser refused it."], "Show CLI command")
  refusal(page).locator(".nk-snack-action").click()
  expect(page.locator(".nk-cli .nk-term pre")).to_contain_text("nereus environment credentials shop-dev")


def test_the_refusals_speak_portuguese(portal_page):
  open_page, expect = portal_page
  page = on_shop(open_page, locale="pt-BR")
  back = cut(page, "PUT")
  save(page)
  says(page, expect, ["shop-dev pode não ter sido salvo", "Não foi possível falar com a API: confira a conexão."], "Tentar de novo")
  back()
  page.stand.api[f"PUT {ONE}"] = (403, {})
  refusal(page).locator(".nk-snack-action").click()
  says(page, expect, ["shop-dev não foi salvo", "Você não pode fazer isto.", "Peça a um administrador deste ambiente."])
  page.stand.api[f"PUT {ONE}"] = (200, {"result": "configured"})
  save(page)
  expect(page.locator(".nk-snack")).to_have_text("shop-dev salvo")


# ---- The screens' own error states and the full screen: the same words.

def test_the_status_that_cannot_be_read_says_why_in_words(portal_page):
  open_page, expect = portal_page
  page = navigation.home(open_page([], width=1440, height=900, status=(502, {})))
  expect(page.locator("#status-reason")).to_have_text("The API failed.")
  page = navigation.home(open_page([], width=1440, height=900, before=lambda page: page.route("**/v1/status", lambda route: route.abort())))
  expect(page.locator("#status-reason")).to_have_text("The API could not be reached: check the connection and try again.")


@pytest.mark.parametrize("path", ["config.json", "v1/me", "onboard.js"])
def test_the_full_screen_failure_never_shows_the_browser_s_text(portal_page, path):
  open_page, expect = portal_page
  page = open_page([], failed=True, before=lambda page: page.route(f"**/{path}", lambda route: route.abort()))
  expect(page.locator("#reason")).to_have_text("The API could not be reached: check the connection and try again.")


@pytest.mark.parametrize("path", ["config.json", "v1/me"])
def test_the_full_screen_failure_never_shows_a_path_and_a_status(portal_page, path):
  open_page, expect = portal_page
  page = open_page([], failed=True, before=lambda page: page.route(f"**/{path}", lambda route: route.fulfill(status=502, body="")))
  expect(page.locator("#reason")).to_have_text("The API failed.")


# A TypeError of the portal's own code is no lost connection: its sentence is not a browser's.
BUGS = ["Cannot read properties of undefined (reading 'payload')", "x.reload is not a function", "Cannot read properties of null (reading 'loading')"]


@pytest.mark.parametrize("bug", BUGS)
def test_the_full_screen_failure_blames_the_connection_only_for_the_browser_s_own_sentences(portal_page, bug):
  open_page, expect = portal_page
  script = "Object.defineProperty(window, 'oidc', { configurable: true, get() { throw new TypeError(%r); }, set() {} });" % bug
  page = open_page([], failed=True, script=script)
  expect(page.locator("#reason")).to_have_text(bug)


LOST = ["Failed to fetch", "Load failed", "NetworkError when attempting to fetch resource.", "Importing a module script failed.",
        "error loading dynamically imported module: https://portal.example.com/x.js", "The network connection was lost."]


@pytest.mark.parametrize("words", LOST)
def test_the_full_screen_failure_knows_each_browser_s_words_for_a_lost_connection(portal_page, words):
  open_page, expect = portal_page
  script = "Object.defineProperty(window, 'oidc', { configurable: true, get() { throw new TypeError(%r); }, set() {} });" % words
  page = open_page([], failed=True, script=script)
  expect(page.locator("#reason")).to_have_text("The API could not be reached: check the connection and try again.")


def test_a_nereid_s_screen_that_cannot_be_read_says_why_in_words(portal_page):
  open_page, expect = portal_page
  page = open_page([], width=1440, height=900, start="#/nereids/core/core", detail={"core/core": (502, {})})
  expect(page.locator("#detail-error-reason")).to_have_text("The API failed.")
