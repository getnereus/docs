"""The NDS's guidelines and usage (#3508, nds/README.md): on the site the docs build publishes, nds/nds.js draws a guideline's
rules, one block per rule (data-nds-rule) with its check or its judgement, and a component's usage above its gallery; the
action-feedback page's live block for AF1 sends its write through the kit's busy button; the navigation page's for NV1 keeps
the menu button three levels down (#3512). Skips when there is no browser."""
import functools
import http.server
import importlib.machinery
import importlib.util
import pathlib
import threading

import pytest

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parents[2]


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
    page.goto(f"{site}guidelines/action-feedback/index.html")
    rules = page.locator(".nds-rules [data-nds-rule]")
    expect(rules).to_have_count(5)
    expect(page.locator('.nds-rules [data-nds-rule="AF1"]')).to_contain_text("A control that sends a write goes through the kit's busy button.")
    expect(page.locator('.nds-rules [data-nds-rule="AF1"] .nds-rule-check')).to_have_text("Check: action-ratchet raw-write")
    expect(page.locator(".nds-head")).to_contain_text("Proposed: awaiting the owner's approval")
    page.goto(f"{site}components/serves-deployers/index.html")
    expect(page.locator(".nds-usage h3")).to_have_text(["When", "When not", "States", "Content", "Do", "Don't"])
    expect(page.locator(".nds-usage .nds-follows a")).to_have_attribute("href", "../../guidelines/action-feedback/")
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
    page.goto(f"{site}guidelines/action-feedback/index.html?theme=light")
    block = page.locator('.nds-demo [data-nds-rule="AF1"]')
    # Each block's words are the rule's own, read from entry.json, never written again by hand.
    expect(page.locator(".nds-demo [data-nds-rule] h2")).to_have_count(5)
    expect(block.locator("h2")).to_have_text("AF1 · A control that sends a write goes through the kit's busy button.")
    expect(page.locator('.nds-demo [data-nds-rule="AF5"] h2')).to_have_text("AF5 · The outcome is said where the person looks, a snack on success and the refusal's words on failure.")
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
    page.goto(f"{site}guidelines/navigation/index.html?theme=light")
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
