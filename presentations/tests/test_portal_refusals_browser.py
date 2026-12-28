"""The refusals of the portal's own screens (#3516, the NDS's messages guideline, M1 to M3) in the real portal on a stand-in
API: what did not happen, why, and the next step, on the screen until it is closed or its step is taken, in the outcome that
fills the form for an edit or a delete (#4471) and in a snack for a small action; never a method, a path, a status or the browser's own text; the API's words drawn as text; the focus, the screen reader's announcement and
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
# Another screen, with an address of its own.
ELSEWHERE = {"core/core": (502, {})}
OFFLINE = "The API could not be reached: check the connection."


def on_shop(open_page, width=1440, height=900, scheme="light", locale="en-US", **more):
  api = actions.writable()
  # One Environment as the API answers it: what an edit reads before it writes, and after an answer that never came.
  api[ONE] = (200, {"object": api[ONE][1]})
  page = navigation.environments(navigation.home(open_page([], width=width, height=height, scheme=scheme, locale=locale, api=api, **more)))
  page.evaluate("() => { window.location.hash = '#/environments/shop-dev'; }")
  page.locator("#env-name").filter(has_text="shop-dev").wait_for()
  return page


def act(page, name):
  """Presses an action of the open item, in its command bar or in More (test_portal_split_browser.py's act); answers the
  control pressed."""
  actions.split.act(page, name)
  own = page.locator(f'#env-one .nk-item-own [data-act="{name}"]')
  return own if own.is_visible() else page.locator("#env-one .nk-item-more")


def expires(page):
  return page.locator('.nk-sheet input[name="expires"]')


def press(page):
  page.locator('.nk-sheet [data-act="ok"]').click()


def save(page):
  """Edit, another expiry typed, Save; answers the control pressed."""
  pressed = act(page, "edit")
  expires(page).fill("9d")
  press(page)
  return pressed


def delete(page):
  act(page, "delete")
  box = page.locator(".nk-dialog")
  box.wait_for()
  typed = box.locator("input")
  if typed.count():
    typed.fill("shop-dev")
  box.locator('[data-act="ok"]').click()


def puts(page):
  return [body for key, body in page.stand.bodies if key == f"PUT {ONE}"]


def refusal(page):
  """A refusal of a small action, which keeps its snack."""
  return page.locator(".nk-snack[data-refused]")


def says(page, expect, lines, step=None):
  expect(refusal(page).locator("p")).to_have_text(lines)
  expect(refusal(page).locator(".nk-snack-action")).to_have_text([step] if step else [])
  expect(refusal(page)).not_to_have_text(RAW)


def red(page):
  """The refusal of a write: the outcome that fills its sheet or its dialog (#4471)."""
  # One it takes the place of is inert until the new one covers it.
  return page.locator('.nk-outcome[data-kind="failed"]:not([inert])')


def told(page, expect, title, lines, first="Try again", back="Back to the form"):
  """The red says what, why and the next step, its two ways out, and a screen reader hears all of it: the focus moves into an
  alertdialog whose name is the title and whose description is the rest."""
  expect(red(page)).to_have_count(1)
  expect(red(page)).to_have_accessible_name(title)
  expect(red(page)).to_have_role("alertdialog")
  expect(red(page)).to_have_accessible_description(" ".join(lines))
  expect(red(page).locator("h2")).to_have_text(title)
  expect(red(page).locator("p")).to_have_text(lines)
  expect(red(page).locator("button")).to_have_text([first, back])
  expect(red(page).locator("button").first).to_be_focused()
  expect(red(page)).not_to_have_attribute("data-growing", "")
  expect(red(page)).not_to_have_text(RAW)
  expect(page.locator(".nk-outcome")).to_have_count(1)
  expect(page.locator(".nk-snack")).to_have_count(0)


def again(page):
  red(page).locator('[data-act="again"]').click()


def back(page, expect):
  """Back to the form, as it was typed."""
  red(page).locator('[data-act="form"]').click()
  expect(red(page)).to_have_count(0)


def saved(page, expect, title="shop-dev saved"):
  expect(page.locator('.nk-outcome[data-kind="saved"]')).to_have_accessible_name(title)
  expect(page.locator(".nk-sheet, .nk-dialog")).to_have_count(0)


def cut(page, method):
  """The write never reaches the API: the browser is offline for it."""
  def route(each):
    if each.request.method == method:
      each.abort("internetdisconnected")
    else:
      each.fallback()
  page.route(f"**{ONE}", route)
  return lambda: page.unroute(f"**{ONE}", route)


NOT_FOUND = (404, {"error": {"code": "NotFound", "message": "environments/shop-dev not found"}})
NOT, MAYBE = "shop-dev was not saved", "shop-dev may not have been saved"
CHECK, KEPT = "Check the list before you try again.", "What you typed is still in the form."
BROKE = "The API failed before it said whether it was done."
UNTAKEN = (503, {"error": {"code": "AuditUnavailable", "message": "the audit is away"}})
CASES = [
  # A gateway's answer: nobody knows what became of the write.
  ("silent-502", (502, {}), MAYBE, [BROKE, CHECK]),
  ("silent-500", (500, {}), MAYBE, [BROKE, CHECK]),
  ("words-503", (503, {"error": {"message": "the cluster is away"}}), MAYBE, [BROKE, CHECK]),
  ("unknown-503", (503, {"error": {"code": "WriteUnknown", "message": "it is not known whether shop-dev was written"}}), MAYBE, [BROKE, CHECK]),
  # The audit did not take it, so nothing was written.
  ("before-503", UNTAKEN, NOT, ["the audit is away", "Try again in a moment."]),
  ("silent-403", (403, {}), NOT, ["You are not allowed to do this.", "Ask an administrator of this Environment."]),
  ("words-400", (400, {"error": {"message": "expires: 2y is too long"}}), NOT, ["expires: 2y is too long", KEPT]),
  ("silent-422", (422, {}), NOT, ["The API refused it.", KEPT]),
]


@pytest.mark.parametrize("answer,title,lines", [each[1:] for each in CASES], ids=[each[0] for each in CASES])
def test_a_refused_save_says_what_why_and_the_next_step(portal_page, answer, title, lines):
  open_page, expect = portal_page
  page = on_shop(open_page)
  page.stand.api[f"PUT {ONE}"] = answer
  save(page)
  told(page, expect, title, lines)
  back(page, expect)
  expect(expires(page)).to_have_value("9d")


def test_offline_a_save_says_so_in_words_and_try_again_sends_it(portal_page):
  open_page, expect = portal_page
  page = on_shop(open_page)
  online = cut(page, "PUT")
  save(page)
  told(page, expect, MAYBE, [OFFLINE, CHECK])
  # Still offline: the same refusal again, one on the screen.
  with page.expect_event("requestfailed", lambda request: request.method == "PUT"):
    again(page)
  told(page, expect, MAYBE, [OFFLINE, CHECK])
  online()
  again(page)
  saved(page, expect)
  assert len(puts(page)) == 1


def test_an_api_that_does_not_answer_in_time_says_so(portal_page):
  open_page, expect = portal_page
  page = on_shop(open_page, clock=True)
  held = []
  page.route(f"**{ONE}", lambda route: held.append(route) if route.request.method == "PUT" else route.fallback())
  with page.expect_request(lambda request: request.method == "PUT"):
    save(page)
  page.clock.run_for(21000)
  told(page, expect, MAYBE, ["The API did not answer in time.", CHECK])
  for each in held:
    each.abort()


@pytest.mark.parametrize("locale,title,lines,ways", [
  ("en-US", NOT, ["Your sign-in ended", "What you typed is still in the form: copy it, then sign in again."], ("Sign in again", "Back to the form")),
  ("pt-BR", "shop-dev não foi salvo", ["Seu login acabou", "O que você digitou continua no formulário: copie e entre de novo."], ("Entrar de novo", "Voltar ao formulário")),
])
def test_a_sign_in_that_ended_offers_to_sign_in_again(portal_page, locale, title, lines, ways):
  """What was typed is there to copy before the page leaves for the sign-in, which comes back to this Environment."""
  open_page, expect = portal_page
  page = on_shop(open_page, locale=locale)
  page.evaluate("() => { window.oidc.UserManager.prototype.signinRedirect = (asked) => { window.__signin = asked; return Promise.resolve(); }; }")
  page.stand.api[f"PUT {ONE}"] = (401, {"error": {"message": "invalid token"}})
  save(page)
  told(page, expect, title, lines, *ways)
  back(page, expect)
  expect(expires(page)).to_have_value("9d")
  press(page)
  told(page, expect, title, lines, *ways)
  sent = len(puts(page))
  red(page).locator("button").first.click()
  page.wait_for_function("() => window.__signin && window.__signin.state.route === '#/environments/shop-dev'")
  assert len(puts(page)) == sent


def test_a_save_that_never_left_says_it_was_not_saved(portal_page):
  """The read before the write is what failed: nothing was sent, so the words say it."""
  open_page, expect = portal_page
  page = on_shop(open_page)
  act(page, "edit")
  page.locator(".nk-sheet").wait_for()
  cut(page, "GET")
  press(page)
  told(page, expect, NOT, [OFFLINE, "Try again in a moment."])
  assert not puts(page)


def test_a_save_of_an_environment_that_is_gone_reads_the_list_again(portal_page):
  open_page, expect = portal_page
  page = on_shop(open_page)
  page.stand.api[f"PUT {ONE}"] = NOT_FOUND
  act(page, "edit")
  expires(page).fill("9d")
  with page.expect_request(f"**{ENV}"):
    press(page)
  told(page, expect, NOT, ["environments/shop-dev not found", KEPT])


def test_an_open_refusal_gives_the_form_back_when_the_person_goes_to_another_screen(portal_page):
  """Another address over a red, as the browser's own back: it says nothing any more of the screen left, and what was typed is not lost."""
  open_page, expect = portal_page
  page = on_shop(open_page, detail=ELSEWHERE)
  page.stand.api[f"PUT {ONE}"] = (400, {"error": {"message": "expires: too long"}})
  save(page)
  told(page, expect, NOT, ["expires: too long", KEPT])
  page.evaluate("() => { window.location.hash = '#/nereids/core/core'; }")
  expect(red(page)).to_have_count(0)
  expect(expires(page)).to_have_value("9d")
  page.locator('.nk-sheet [data-act="cancel"]').click()
  expect(page.locator("#detail-error-reason")).to_be_visible()
  expect(page.locator(".nk-sheet, .nk-snack")).to_have_count(0)


@pytest.mark.parametrize("answer,why", [((403, {}), ["Você não pode fazer isto.", "Peça a um administrador deste ambiente."]),
                                        ((503, {"error": {"code": "AuditUnavailable"}}), ["A API falhou.", "Tente de novo daqui a pouco."])])
def test_no_refusal_outlives_a_change_of_language(portal_page, answer, why):
  """The menu's languages are out of reach under a red; past it, the next one speaks the new language."""
  open_page, expect = portal_page
  page = on_shop(open_page)
  page.stand.api[f"PUT {ONE}"] = answer
  save(page)
  expect(red(page)).to_have_accessible_name(NOT)
  page.locator("#menu-account").evaluate("(menu) => menu.focus()")
  expect(page.locator("#menu-account")).not_to_be_focused()
  back(page, expect)
  page.locator('.nk-sheet [data-act="cancel"]').click()
  page.locator('[data-language="pt-BR"]').first.dispatch_event("click")
  expect(page.locator("html")).to_have_attribute("lang", "pt-BR")
  expect(page.locator(".nk-outcome, .nk-snack")).to_have_count(0)
  save(page)
  told(page, expect, "shop-dev não foi salvo", why, "Tentar de novo", "Voltar ao formulário")


def test_back_to_the_form_has_it_as_it_was_typed(portal_page):
  open_page, expect = portal_page
  page = on_shop(open_page)
  page.stand.api[f"PUT {ONE}"] = (400, {"error": {"message": "expires: too long"}})
  save(page)
  told(page, expect, NOT, ["expires: too long", KEPT])
  back(page, expect)
  expect(expires(page)).to_have_value("9d")
  page.stand.api[f"PUT {ONE}"] = (200, {"result": "configured"})
  press(page)
  saved(page, expect)
  sent = [body["spec"]["expires"] for body in puts(page)]
  assert len(sent) == 2 and sent[0] == sent[1], sent


def test_an_edit_of_an_environment_the_list_no_longer_has_says_so(portal_page):
  """It went out of the list between the press on Edit and its form."""
  open_page, expect = portal_page
  held = []
  page = on_shop(open_page, before=lambda page: page.route("**/serves.js", lambda route: held.append(route)))
  with page.expect_request("**/serves.js"):
    act(page, "edit")
  code, found = page.stand.api[ENV]
  page.stand.api[ENV] = (code, {"items": [each for each in found["items"] if each["metadata"]["name"] != "shop-dev"]})
  page.locator('#env-list > .nk-refresh [data-act="refresh"]').click()
  expect(page.locator("#environments .nk-pane-row-name").filter(has_text="shop-dev")).to_have_count(0)
  held[0].fallback()
  says(page, expect, ["shop-dev cannot be edited", "Environment shop-dev is not among the ones you see."], "Refresh the list")
  expect(refusal(page)).to_have_attribute("role", "alert")
  expect(page.locator(".nk-sheet")).to_have_count(0)
  with page.expect_request(f"**{ENV}"):
    refusal(page).locator(".nk-snack-action").click()


def test_a_delete_that_was_lost_and_is_gone_the_next_time_says_deleted(portal_page):
  open_page, expect = portal_page
  page = on_shop(open_page)
  online = cut(page, "DELETE")
  delete(page)
  told(page, expect, "shop-dev may not have been deleted", [OFFLINE, CHECK], back="Back")
  online()
  for method in ("DELETE ", ""):
    page.stand.api[f"{method}{ONE}"] = NOT_FOUND
  again(page)
  saved(page, expect, "shop-dev deleted")
  expect(page.locator(".nk-snack")).to_have_count(0)


def test_a_delete_of_one_already_gone_says_so_and_reads_the_list_again(portal_page):
  open_page, expect = portal_page
  page = on_shop(open_page)
  page.stand.api[f"DELETE {ONE}"] = NOT_FOUND
  with page.expect_request(f"**{ENV}"):
    delete(page)
  saved(page, expect, "shop-dev was already deleted")


@pytest.mark.parametrize("answer,why", [((404, {}), "The API refused it."), ((404, {"error": {"code": "ReefMissing", "message": "the reef environment is not installed"}}), "the reef environment is not installed")], ids=["proxy", "reef"])
def test_a_404_that_does_not_name_the_environment_is_no_delete(portal_page, answer, why):
  """A proxy's 404, or another one of the API's: nothing says that shop-dev is gone, so it is not green and stays in the list."""
  open_page, expect = portal_page
  page = on_shop(open_page)
  page.stand.api[f"DELETE {ONE}"] = answer
  delete(page)
  told(page, expect, "shop-dev was not deleted", [why], back="Back")
  back(page, expect)
  page.locator('.nk-dialog [data-act="cancel"]').click()
  expect(page.locator("#environments .nk-pane-row-name").filter(has_text="shop-dev")).to_have_count(1)


def test_a_lost_delete_followed_by_a_proxy_s_404_claims_nothing(portal_page):
  open_page, expect = portal_page
  page = on_shop(open_page)
  online = cut(page, "DELETE")
  delete(page)
  told(page, expect, "shop-dev may not have been deleted", [OFFLINE, CHECK], back="Back")
  online()
  page.stand.api[ONE] = (404, {})
  again(page)
  expect(red(page).locator("p").first).not_to_have_text(OFFLINE)
  expect(red(page)).to_have_accessible_name("shop-dev may not have been deleted")
  assert not [key for key in page.stand.asked if key == f"DELETE {ONE}"]


@pytest.mark.parametrize("answer,title,lines,first", [
  ((403, {}), "shop-dev was not deleted", ["You are not allowed to do this.", "Ask an administrator of this Environment."], "Try again"),
  ((401, {}), "shop-dev was not deleted", ["Your sign-in ended", "Sign in again."], "Sign in again"),
  (UNTAKEN, "shop-dev was not deleted", ["the audit is away", "Try again in a moment."], "Try again"),
  ((500, {}), "shop-dev may not have been deleted", [BROKE, CHECK], "Try again"),
  ((502, {}), "shop-dev may not have been deleted", [BROKE, CHECK], "Try again"),
], ids=["403", "401", "audit", "500", "502"])
def test_a_refused_delete_says_what_why_and_the_next_step(portal_page, answer, title, lines, first):
  open_page, expect = portal_page
  page = on_shop(open_page)
  page.stand.api[f"DELETE {ONE}"] = answer
  delete(page)
  told(page, expect, title, lines, first, "Back")


def test_the_api_s_words_are_text_never_markup(portal_page):
  open_page, expect = portal_page
  page = on_shop(open_page)
  words = '<img src=x onerror="window.hit=1"> <b>no</b> <a href="https://example.com">here</a>'
  page.stand.api[f"PUT {ONE}"] = (400, {"error": {"message": words}})
  save(page)
  told(page, expect, NOT, [words, KEPT])
  expect(red(page).locator("img, b, a")).to_have_count(0)
  page.wait_for_function("() => window.hit === undefined")


def test_a_second_refusal_takes_the_place_of_the_first(portal_page):
  open_page, expect = portal_page
  page = on_shop(open_page)
  page.stand.api[f"PUT {ONE}"] = UNTAKEN
  save(page)
  told(page, expect, NOT, ["the audit is away", "Try again in a moment."])
  page.stand.api[f"PUT {ONE}"] = (403, {"error": {"message": "not yours to edit"}})
  again(page)
  told(page, expect, NOT, ["not yours to edit", "Ask an administrator of this Environment."])
  back(page, expect)
  page.locator('.nk-sheet [data-act="cancel"]').click()
  page.stand.api[f"DELETE {ONE}"] = (403, {"error": {"message": "not yours to delete"}})
  delete(page)
  told(page, expect, "shop-dev was not deleted", ["not yours to delete", "Ask an administrator of this Environment."], back="Back")
  # The first one's step went with it: nothing was saved again.
  assert len(puts(page)) == 2


def test_a_refusal_that_arrives_after_the_person_left_names_its_environment_and_pulls_nobody_back(portal_page):
  open_page, expect = portal_page
  page = on_shop(open_page, detail=ELSEWHERE)
  held = []
  page.route(f"**{ONE}", lambda route: held.append(route) if route.request.method == "PUT" else route.fallback())
  with page.expect_request(lambda request: request.method == "PUT"):
    save(page)
  # Another address (the browser's back too) while the write runs: the sheet stays over the other screen, to say how it ended.
  page.evaluate("() => { window.location.hash = '#/nereids/core/core'; }")
  expect(page.locator("#detail-error-reason")).to_be_visible()
  held[0].fulfill(status=502, json={})
  told(page, expect, MAYBE, [BROKE, CHECK])
  expect(page.locator("#detail-error-reason")).to_be_visible()
  # Closed there, the focus is on something of the screen shown, never lost on the page.
  back(page, expect)
  page.locator('.nk-sheet [data-act="cancel"]').click()
  expect(page.locator(".nk-sheet")).to_have_count(0)
  expect(page.locator("#detail-error-reason")).to_be_visible()
  expect(page.locator("body :focus")).to_be_visible()


@pytest.mark.parametrize("how", ["button", "escape"])
def test_it_stays_until_closed_and_the_focus_goes_back_to_the_form_and_then_to_the_control_pressed(portal_page, how):
  open_page, expect = portal_page
  page = on_shop(open_page, clock=True)
  page.stand.api[f"PUT {ONE}"] = UNTAKEN
  pressed = save(page)
  told(page, expect, NOT, ["the audit is away", "Try again in a moment."])
  page.clock.run_for(60000)
  expect(red(page)).to_be_visible()
  if how == "button":
    back(page, expect)
  else:
    page.keyboard.press("Escape")
    expect(red(page)).to_have_count(0)
  # One Escape does one thing: the form is still there, with the focus in it.
  expect(page.locator('.nk-sheet [data-act="ok"]')).to_be_focused()
  page.keyboard.press("Escape")
  expect(page.locator(".nk-sheet")).to_have_count(0)
  expect(pressed).to_be_focused()


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("size", SIZES, ids=[f"{w}x{h}" for w, h in SIZES])
def test_every_part_of_it_is_in_reach_at_every_size(portal_page, size, scheme):
  open_page, expect = portal_page
  page = on_shop(open_page, width=size[0], height=size[1], scheme=scheme)
  why = "the Nereid of this Environment refused the spec: the Project payments/checkout/api is not one it may serve, and its expiry passes the 30 days its Mandate allows"
  page.stand.api[f"PUT {ONE}"] = (400, {"error": {"message": why}})
  save(page)
  told(page, expect, NOT, [why, KEPT])
  bar = red(page).bounding_box()
  assert bar["x"] >= 0 and bar["y"] >= 0 and bar["x"] + bar["width"] <= size[0] and bar["y"] + bar["height"] <= size[1], bar
  for part in ("h2", "p >> nth=0", "p >> nth=1", "button >> nth=0", "button >> nth=1"):
    each = red(page).locator(part)
    expect(each).to_be_in_viewport(ratio=1)
    # What is under its middle is the part itself: nothing covers it.
    page.wait_for_function("(node) => { const box = node.getBoundingClientRect(); return node.contains(document.elementFromPoint(box.left + box.width / 2, box.top + box.height / 2)); }", arg=each.element_handle())
  for each in red(page).locator("button").all():
    page.wait_for_function("(node) => node.offsetHeight >= 36", arg=each.element_handle())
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
  ways = ("Tentar de novo", "Voltar ao formulário")
  online = cut(page, "PUT")
  save(page)
  told(page, expect, "shop-dev pode não ter sido salvo", ["Não foi possível falar com a API: confira a conexão.", "Confira a lista antes de tentar de novo."], *ways)
  online()
  page.stand.api[f"PUT {ONE}"] = (403, {})
  again(page)
  told(page, expect, "shop-dev não foi salvo", ["Você não pode fazer isto.", "Peça a um administrador deste ambiente."], *ways)
  page.stand.api[f"PUT {ONE}"] = (200, {"result": "configured"})
  again(page)
  saved(page, expect, "shop-dev salvo")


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
