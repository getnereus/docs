"""The NDS's guidelines and usage (#3508, nds/README.md): on the site the docs build publishes, nds/nds.js draws a guideline's
rules, one block per rule (data-nds-rule) with its check or its judgement, and a component's usage above its gallery; the
action-feedback page's live block for AF1 sends its write through the kit's busy button; the navigation page's for NV1 keeps
the menu button three levels down (#3512), and those for NV2 to NV6 return, name, close, scroll and leave full
screen as the rule says (#3513, #4484). Skips when there is no browser."""
import functools
import http.server
import importlib.machinery
import importlib.util
import os
import pathlib
import threading

import pytest

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parents[2]
# Where to keep pictures of the page, for a person to look at; none by default.
SHOTS = os.environ.get("NEREUS_SHOTS")


def load(name, path):
  loader = importlib.machinery.SourceFileLoader(name, str(path))
  module = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
  loader.exec_module(module)
  return module


navigation = load("portal_navigation", HERE / "test_portal_navigation_browser.py")


@pytest.fixture
def site(tmp_path):
  load("docs_nds", REPO / "scripts" / "docs" / "nds").publish(REPO, tmp_path)
  handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(tmp_path))
  handler.log_message = lambda *_: None
  server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
  threading.Thread(target=server.serve_forever, daemon=True).start()
  yield f"http://127.0.0.1:{server.server_address[1]}/nds/"
  server.shutdown()


def test_the_guideline_page_draws_its_rules_and_a_component_its_usage(site):
  pytest.importorskip("playwright")
  from playwright import sync_api
  expect = sync_api.expect
  errors = []
  with sync_api.sync_playwright() as playwright:
    browser = navigation.chromium(playwright)
    page = browser.new_page(viewport={"width": 390, "height": 844})
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(f"{site}guidelines/action-feedback/live.html")
    rules = page.locator(".nds-rules [data-nds-rule]")
    expect(rules).to_have_count(6)
    expect(page.locator('.nds-rules [data-nds-rule="AF1"]')).to_contain_text("A control that sends a write goes through the kit's busy button.")
    expect(page.locator('.nds-rules [data-nds-rule="AF1"] .nds-rule-check')).to_have_text("Check: action-ratchet raw-write")
    expect(page.locator(".nds-head")).to_contain_text("0.3.0 · approved by the owner on 2026-12-28")
    page.goto(f"{site}components/serves-deployers/live.html")
    expect(page.locator(".nds-usage h3")).to_have_text(["When", "When not", "States", "Content", "Do", "Don't"])
    expect(page.locator(".nds-usage .nds-follows a").first).to_have_attribute("href", "../../guidelines/action-feedback/")
    expect(page.locator(".nds-usage .nds-follows a")).to_have_text(["action-feedback", "messages"])
    expect(page.locator(".nds-gallery iframe")).to_have_count(4)
    browser.close()
  assert errors == []


def test_af1_s_do_sends_its_write_through_the_busy_button_and_its_dont_sends_twice(site):
  pytest.importorskip("playwright")
  from playwright import sync_api
  expect = sync_api.expect
  errors = []
  with sync_api.sync_playwright() as playwright:
    browser = navigation.chromium(playwright)
    page = browser.new_page(viewport={"width": 390, "height": 844})
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(f"{site}guidelines/action-feedback/live.html?theme=light")
    block = page.locator('.nds-demo [data-nds-rule="AF1"]')
    # Each block's words are the rule's own, read from entry.json, never written again by hand.
    expect(page.locator(".nds-demo [data-nds-rule] h2")).to_have_count(6)
    expect(block.locator("h2")).to_have_text("AF1 · A control that sends a write goes through the kit's busy button.")
    expect(page.locator('.nds-demo [data-nds-rule="AF5"] h2')).to_contain_text("AF5 · The outcome is said where the person looks: a create, an edit or a delete fills its form")
    good, bad = block.locator('[data-nds-side="do"] button'), block.locator('[data-nds-side="dont"] button')
    good.dblclick()
    expect(good).to_have_attribute("aria-busy", "true")
    expect(good).to_be_disabled()
    expect(good).not_to_have_attribute("aria-busy", "true")
    expect(block.locator('[data-nds-side="do"] .nds-sent')).to_have_text("1 write sent")
    bad.dblclick()
    expect(block.locator('[data-nds-side="dont"] .nds-sent')).to_have_text("2 writes sent")
    browser.close()
  assert errors == []


def test_the_outcome_s_page_shows_its_states_and_a_save_that_ends_in_each(site):
  """#4461: the three at rest, then the kit's own sheet: red, tried again, green, closed; AF6's do keeps the form."""
  pytest.importorskip("playwright")
  from playwright import sync_api
  expect = sync_api.expect
  errors = []
  with sync_api.sync_playwright() as playwright:
    browser = navigation.chromium(playwright)
    page = browser.new_page(viewport={"width": 390, "height": 844})
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(f"{site}components/outcome/live.html")
    expect(page.locator(".nds-usage h3")).to_have_text(["When", "When not", "States", "Content", "Do", "Don't"])
    expect(page.locator(".nds-head")).to_contain_text("approved by the owner on 2026-12-28")
    page.goto(f"{site}components/outcome/live.html?theme=dark")
    expect(page.locator('[data-nds-state="saved"] .nk-outcome-title')).to_have_text("Team payments-oncall saved")
    expect(page.locator('[data-nds-state="failed"] .nk-outcome-title')).to_have_text("Team payments-oncall was not saved")
    expect(page.locator('[data-nds-state="unknown"] .nk-outcome-title')).to_have_text("Team payments-oncall may not be saved")
    if SHOTS:
      page.screenshot(path=f"{SHOTS}/nds-outcome-390.png", full_page=True)
    page.locator('[data-act="fails"]').click()
    form = page.locator(".nk-sheet")
    form.locator('[data-act="ok"]').click()
    form.locator('.nk-outcome [data-act="again"]').click()
    expect(form.locator('.nk-outcome[data-kind="saved"]')).to_be_visible()
    expect(form).to_have_count(0)
    # A question's outcome is the whole screen of a phone (#4624), on the guideline's page too.
    whole = """(panel) => { const at = panel.getBoundingClientRect();
      return at.left === 0 && at.top === 0 && at.width === 390 && at.height === 844; }"""
    page.locator('[data-act="refuses"]').click()
    asked = page.locator(".nk-dialog")
    asked.locator('[data-act="ok"]').click()
    red = asked.locator('.nk-outcome[data-kind="failed"]')
    expect(red.locator('[data-act="form"]')).to_have_text("Back")
    page.wait_for_function(whole, arg=red.element_handle())
    page.goto(f"{site}guidelines/action-feedback/live.html?theme=light")
    page.locator('.nds-demo [data-nds-rule="AF5"] [data-act="asks"]').click()
    asked.locator('[data-act="ok"]').click()
    expect(red).to_be_visible()
    page.wait_for_function(whole, arg=red.element_handle())
    red.locator('[data-act="form"]').click()
    asked.locator('[data-act="cancel"]').click()
    expect(asked).to_have_count(0)
    page.locator('.nds-demo [data-nds-rule="AF6"] [data-nds-side="do"] button').click()
    form.locator('[data-act="ok"]').click()
    expect(form.locator(".nk-notice")).to_have_text("Team payments waits for an approval.")
    expect(form.locator(".nk-outcome")).to_have_count(0)
    browser.close()
  assert errors == []


@pytest.mark.parametrize("width", [390, 1280])
def test_nv1_s_do_keeps_the_menu_button_at_every_level_and_its_dont_loses_it(site, width):
  pytest.importorskip("playwright")
  from playwright import sync_api
  expect = sync_api.expect
  errors = []
  with sync_api.sync_playwright() as playwright:
    browser = navigation.chromium(playwright)
    page = browser.new_page(viewport={"width": width, "height": 844})
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(f"{site}guidelines/navigation/live.html?theme=light")
    block = page.locator('.nds-demo [data-nds-rule="NV1"]')
    expect(block.locator("h2")).to_contain_text("NV1 · The main menu is reachable at every depth")
    good, bad = block.locator('[data-nds-side="do"]'), block.locator('[data-nds-side="dont"]')
    expect(good.locator(".app-title")).to_have_text("bruno")
    expect(good.locator(".menu")).to_be_visible()
    expect(bad.locator(".menu")).to_be_hidden()
    good.locator(".app-back").click()
    expect(good.locator(".app-title")).to_have_text("payments")
    good.locator(".menu").click()
    good.get_by_role("button", name="Projects").click()
    expect(good.locator(".app-title")).to_have_text("Projects")
    expect(good.locator(".app-back")).to_be_hidden()
    bad.locator(".app-back").click()
    bad.locator(".app-back").click()
    expect(bad.locator(".menu")).to_be_visible()
    browser.close()
  assert errors == []


def test_the_phone_sheets_page_draws_each_rule_with_the_kit_s_own_sheet(site):
  """#3517: the do of PS3 has its actions over the drawn keyboard and the don't under it; PS5's do ends above its FAB."""
  pytest.importorskip("playwright")
  from playwright import sync_api
  expect = sync_api.expect
  errors = []
  with sync_api.sync_playwright() as playwright:
    browser = navigation.chromium(playwright)
    page = browser.new_page(viewport={"width": 390, "height": 844})
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(f"{site}guidelines/phone-sheets/live.html")
    expect(page.locator(".nds-rules [data-nds-rule]")).to_have_count(5)
    expect(page.locator(".nds-head")).to_contain_text("Proposed: awaiting the owner's approval")
    page.goto(f"{site}guidelines/phone-sheets/live.html?theme=light")
    expect(page.locator(".nds-demo [data-nds-rule] h2")).to_have_count(5)
    expect(page.locator('.nds-demo [data-nds-rule="PS3"] h2')).to_contain_text("PS3 · The sheet's actions and the field being typed in stay in the visual viewport")
    expect(page.locator(".nds-unproven")).to_contain_text("to be checked on a real phone before Stable")

    def ends(rule, name, piece, over):
      """Whether the last piece of a side ends above the top of what may cover it."""
      return page.locator(f'.nds-demo [data-nds-rule="{rule}"] [data-nds-side="{name}"]').evaluate(
        "(side, [piece, over]) => [...side.querySelectorAll(piece)].pop().getBoundingClientRect().bottom <= side.querySelector(over).getBoundingClientRect().top", [piece, over])

    page.wait_for_function("() => [...document.querySelectorAll('.nds-rows')].every((rows) => rows.scrollTop > 0)")
    shown = {(rule, name): ends(rule, name, piece, over) for rule, piece, over in (("PS3", ".nk-sheet-actions button", ".nds-keys"), ("PS5", ".nk-row", ".nk-fab")) for name in ("do", "dont")}
    assert shown == {("PS3", "do"): True, ("PS3", "dont"): False, ("PS5", "do"): True, ("PS5", "dont"): False}
    if SHOTS:
      page.screenshot(path=f"{SHOTS}/nds-390.png", full_page=True)
      page.set_viewport_size({"width": 1280, "height": 844})
      page.emulate_media(color_scheme="dark")
      page.goto(f"{site}guidelines/phone-sheets/live.html?theme=dark")
      expect(page.locator(".nds-demo [data-nds-rule] h2")).to_have_count(5)
      page.screenshot(path=f"{SHOTS}/nds-dark-1280.png", full_page=True)
    browser.close()
  assert errors == []


@pytest.mark.parametrize("width", [390, 1280])
def test_the_messages_page_s_m2_says_what_why_and_the_step_and_gives_the_focus_back(site, width):
  """#3516: the do of M2 is the kit's own refusal: three lines or two and a button, inside the window, and the focus back."""
  pytest.importorskip("playwright")
  from playwright import sync_api
  expect = sync_api.expect
  errors = []
  with sync_api.sync_playwright() as playwright:
    browser = navigation.chromium(playwright)
    page = browser.new_page(viewport={"width": width, "height": 844})
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(f"{site}guidelines/messages/live.html")
    expect(page.locator(".nds-rules [data-nds-rule]")).to_have_count(6)
    expect(page.locator('.nds-rules [data-nds-rule="M2"] .nds-rule-check')).to_have_text("Check: action-ratchet bare-refusal")
    page.goto(f"{site}guidelines/messages/live.html?theme=light")
    expect(page.locator(".nds-demo [data-nds-rule] h2")).to_have_count(6)
    good = page.locator('.nds-demo [data-nds-rule="M2"] [data-nds-side="do"]')
    said = page.locator(".nk-snack[data-refused]")
    # Another person's step: three lines, one under the other, and no button but the close.
    good.get_by_role("button", name="Delete").click()
    expect(said.locator("p")).to_have_text(["shop-dev was not deleted", "You are not allowed to do this.", "Ask an administrator of this Environment."])
    expect(said.locator(".nk-snack-action")).to_have_count(0)
    tops = said.locator("p").evaluate_all("(lines) => lines.map((line) => line.getBoundingClientRect().top)")
    assert tops == sorted(set(tops)), tops
    page.wait_for_function("() => document.querySelector('.nk-snack').getAnimations().every((each) => each.playState !== 'running')")
    box = said.bounding_box()
    assert box["x"] >= 0 and box["x"] + box["width"] <= width and box["y"] + box["height"] <= 844, box
    said.get_by_role("button", name="Dismiss").click()
    expect(said).to_have_count(0)
    expect(good.get_by_role("button", name="Delete")).to_be_focused()
    # The person's own step: the message's button, under the lines, runs it and the focus goes back.
    good.get_by_role("button", name="Save").click()
    expect(said.locator("p")).to_have_text(["shop-dev was not saved", "The API did not answer in time."])
    step = said.get_by_role("button", name="Try again")
    page.wait_for_function("(node) => node.getBoundingClientRect().top >= document.querySelector('.nk-snack-why').getBoundingClientRect().bottom", arg=step.element_handle())
    step.click()
    expect(page.locator(".nk-snack .nk-snack-text")).to_have_text("shop-dev saved")
    expect(said).to_have_count(0)
    expect(good.get_by_role("button", name="Save")).to_be_focused()
    browser.close()
  assert errors == []


@pytest.mark.parametrize("width", [390, 1280])
def test_nv2_to_nv7_s_do_and_dont_each_show_their_rule(site, width):
  pytest.importorskip("playwright")
  from playwright import sync_api
  expect = sync_api.expect
  errors = []
  with sync_api.sync_playwright() as playwright:
    browser = navigation.chromium(playwright)
    page = browser.new_page(viewport={"width": width, "height": 844})
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(f"{site}guidelines/navigation/live.html?theme=light")
    expect(page.locator(".nds-demo [data-nds-rule]")).to_have_count(7)
    side = lambda rule, name: page.locator(f'.nds-demo [data-nds-rule="{rule}"] [data-nds-side="{name}"]')
    # NV2: Back returns to the Project, never to the Teams screen's list.
    for name, lands in (("do", "payments"), ("dont", "Teams")):
      side("NV2", name).get_by_role("button", name="Open on the Teams screen").click()
      expect(side("NV2", name).locator(".app-title")).to_have_text("payments-oncall")
      side("NV2", name).locator(".app-back").click()
      expect(side("NV2", name).locator(".app-title")).to_have_text(lands)
    # NV3: the control names the screen, and Back returns; the don't has no way back.
    side("NV3", "do").get_by_role("button", name="Open in Environments").click()
    side("NV3", "do").locator(".app-back").click()
    expect(side("NV3", "do").locator(".app-title")).to_have_text("payments")
    side("NV3", "dont").get_by_role("button", name="Show", exact=True).click()
    expect(side("NV3", "dont").locator(".app-title")).to_have_text("shared-qa")
    expect(side("NV3", "dont").locator(".app-back")).to_be_hidden()
    # NV4: the close names the list.
    expect(side("NV4", "do").locator(".nk-item-back")).to_have_text("‹ All Projects")
    expect(side("NV4", "dont").locator(".nk-item-back")).to_have_text("‹ Back")
    # NV5: a dispatched click scrolls nothing by itself; only the do brings the tab whole into its row.
    for name in ("do", "dont"):
      side("NV5", name).get_by_role("tab", name="Sub-projects").dispatch_event("click")
      expect(side("NV5", name).get_by_role("tab", name="Sub-projects")).to_have_attribute("aria-selected", "true")
    for name in ("do", "dont"):
      side("NV5", name).locator(".nds-row").scroll_into_view_if_needed()
      last = expect(side("NV5", name).get_by_role("tab", name="Sub-projects"))
      if name == "do":
        last.to_be_in_viewport(ratio=1)
      else:
        last.not_to_be_in_viewport(ratio=1)
    # NV6: full screen takes the bar away; Back gives it again and keeps the room, or leaves both at once.
    for name, lands in (("do", "ops"), ("dont", "All rooms")):
      side("NV6", name).get_by_role("button", name="Full screen", exact=True).click()
      expect(side("NV6", name).locator(".app-bar")).to_be_hidden()
      side("NV6", name).get_by_role("button", name="Back", exact=True).click()
      expect(side("NV6", name).locator(".app-bar")).to_be_visible()
      expect(side("NV6", name).locator(".nds-whole b")).to_have_text(lands)
    if SHOTS:
      page.screenshot(path=str(pathlib.Path(SHOTS) / f"nds-navigation-{width}.png"), full_page=True)
    browser.close()
  assert errors == []
