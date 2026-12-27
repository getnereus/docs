"""The NDS's menu (#4374, nds/components/menu): its page, served from what the docs build copies, is the portal's own markup and module: an
area opens in place, one at a time, the mark follows a press, the foot opens the account's menu, and it says who approved it.
Skips when there is no browser."""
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


navigation = load("portal_navigation_browser", HERE / "test_portal_navigation_browser.py")
docs_nds = load("docs_nds", REPO / "scripts" / "docs" / "nds")


@pytest.fixture
def nds_url(tmp_path):
  docs_nds.publish(REPO, tmp_path)
  handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(tmp_path))
  handler.log_message = lambda *_: None
  server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
  threading.Thread(target=server.serve_forever, daemon=True).start()
  yield f"http://127.0.0.1:{server.server_address[1]}/nds/components/menu/index.html"
  server.shutdown()


@pytest.mark.parametrize("scheme, size", [("light", (390, 844)), ("dark", (390, 844)), ("light", (1280, 900)), ("dark", (1280, 900))])
def test_the_entry_s_page_is_the_live_menu(nds_url, scheme, size):
  pytest.importorskip("playwright")
  from playwright import sync_api
  expect = sync_api.expect
  errors = []
  with sync_api.sync_playwright() as playwright:
    browser = navigation.chromium(playwright)
    page = browser.new_page(viewport={"width": size[0], "height": size[1]}, color_scheme=scheme, reduced_motion="reduce")
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(f"{nds_url}?theme={scheme}")
    tabs = page.locator("#tabs[data-ready]")
    expect(tabs).to_be_visible()
    for state in ("closed", "open", "marked", "pressed"):
      expect(tabs.locator(f'[data-nds-state="{state}"]')).to_be_visible()
    # An area opens in place and shuts the one before.
    tabs.locator('button[data-area="work"]').click()
    expect(tabs.locator('button[data-area][aria-expanded="true"]')).to_have_count(1)
    row = tabs.locator('[data-tab="presentations"], [data-panel-of="work"] .menu-row').first
    row.click()
    expect(row).to_have_attribute("aria-current", "page")
    # The foot: the account's menu, whole inside the menu.
    tabs.locator("#menu-account").click()
    menu = tabs.locator('[data-nds-state="account"]')
    expect(menu).to_be_visible()
    expect(menu.get_by_role("button", name="Your profile")).to_be_visible()
    box = menu.bounding_box()
    assert box["y"] >= 0 and box["y"] + box["height"] <= size[1], box
    navigation.shot(page, f"nds-menu-{scheme}-{size[0]}")
    browser.close()
  assert errors == []


def test_the_page_says_the_entry_waits_for_the_owner(nds_url):
  pytest.importorskip("playwright")
  from playwright import sync_api
  with sync_api.sync_playwright() as playwright:
    browser = navigation.chromium(playwright)
    page = browser.new_page(viewport={"width": 1280, "height": 900})
    page.goto(nds_url.replace("index.html", "live.html"))
    sync_api.expect(page.locator(".nds-proposed")).to_have_count(0)
    sync_api.expect(page.locator(".nds-head")).to_contain_text("approved by the owner on 2026-12-26")
    sync_api.expect(page.locator(".nds-gallery iframe").first).to_be_visible()
    browser.close()
