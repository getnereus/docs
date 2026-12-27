"""The pages the docs build writes for the Nereus Design System (#3672, scripts/docs/nds_pages.py) in a browser: one kind and one
state show at a time by the address alone, with no script; with it, a frame shows the state's own part; and on a phone no
column is cut on any page."""
import pathlib
import re
import shutil

import pytest
import yaml

from test_nds_guideline_browser import navigation, site  # noqa: F401 (site is a fixture)

NDS = pathlib.Path(__file__).resolve().parents[3] / "nds"
MOCKUP = "specs/board-journeys/journeys.html"
FOLDERS = [path.parent.relative_to(NDS).as_posix() for path in sorted(NDS.glob("*/*/entry.yaml"))]
# Nothing is wider than the window: neither the page itself, nor an element drawn in it past an edge.
WHOLE = """() => document.documentElement.scrollWidth <= innerWidth && [...document.querySelectorAll("main *")].every((each) => {
  const box = each.getBoundingClientRect();
  return !each.checkVisibility() || each.closest(".nds-pic") || (box.right <= innerWidth + 0.5 && box.left >= -0.5);
})"""


@pytest.fixture
def browser(site, tmp_path):  # noqa: F811
  sync_api = pytest.importorskip("playwright.sync_api")
  # The Journeys page frames its mockup, which the docs build has beside the NDS.
  (tmp_path / MOCKUP).parent.mkdir(parents=True)
  shutil.copyfile(NDS.parent / "docs" / MOCKUP, tmp_path / MOCKUP)
  with sync_api.sync_playwright() as playwright:
    opened = navigation.chromium(playwright)
    yield opened
    opened.close()


def test_with_no_script_one_kind_and_one_state_show_at_a_time_each_by_its_address(browser, site):  # noqa: F811
  from playwright.sync_api import expect
  page = browser.new_page(viewport={"width": 390, "height": 844}, java_script_enabled=False)
  for address, kind in (("", "components"), ("#patterns", "patterns"), ("#screens", "screens"), ("#guidelines", "guidelines")):
    page.goto("about:blank")
    page.goto(f"{site}{address}")
    expect(page.locator(".nds-kind:visible")).to_have_count(1)
    expect(page.locator(f'[data-nds-kind="{kind}"]')).to_be_visible()
  page.goto(f"{site}components/card/")
  shown = page.locator(".nds-shot:visible")
  expect(shown).to_have_count(1)
  states = [state.split(": ")[0] for state in yaml.safe_load((NDS / "components/card/entry.yaml").read_text())["usage"]["states"]]
  expect(page.locator(".nds-parts a")).to_have_count(len(states))
  for state in states:
    page.locator(f'.nds-parts a[href="#state-{state}"]').click()
    expect(shown).to_have_count(1)
    expect(shown).to_have_attribute("data-nds-state", state)
  page.locator(".nds-tabs a", has_text="Do and don").click()
  expect(shown).to_have_count(0)
  expect(page.get_by_role("heading", name="Do", exact=True)).to_be_visible()


@pytest.mark.parametrize("scheme, ground", [("light", "rgb(250, 250, 250)"), ("dark", "rgb(0, 0, 0)")])
def test_with_no_script_the_colours_follow_the_device_and_the_chosen_state_is_marked_and_keeps_the_focus(browser, site, scheme, ground):  # noqa: F811
  from playwright.sync_api import expect
  page = browser.new_page(viewport={"width": 390, "height": 844}, java_script_enabled=False, color_scheme=scheme)
  page.goto(f"{site}components/card/")
  expect(page.locator("body")).to_have_css("background-color", ground)
  news, reset = (page.locator(f'.nds-parts a[href="#state-{state}"]') for state in ("news", "reset"))
  news.focus()
  page.keyboard.press("Enter")
  expect(news.locator("span")).not_to_have_css("background-color", "rgba(0, 0, 0, 0)")
  expect(reset.locator("span")).to_have_css("background-color", "rgba(0, 0, 0, 0)")
  expect(page.locator("#state-news")).to_be_focused()
  expect(news.locator("span")).to_have_css("outline-style", "solid")
  page.keyboard.press("Tab")
  expect(reset).to_be_focused()


def test_the_frame_shows_the_part_of_its_state_alone_and_is_as_tall_as_it(browser, site):  # noqa: F811
  from playwright.sync_api import expect
  page = browser.new_page(viewport={"width": 1280, "height": 900}, color_scheme="light")
  page.goto(f"{site}components/card/#state-pair")
  frames = page.locator('.nds-shot[data-nds-state="pair"] iframe')
  expect(frames).to_have_count(2)
  for at in range(2):
    inside = frames.nth(at).content_frame
    expect(inside.locator('[data-nds-state="pair"]')).to_be_visible()
    expect(inside.locator(".nds-demo > *:visible")).to_have_count(1)
    expect(inside.locator(".nds-head")).to_be_hidden()
  page.wait_for_function("""() => [...document.querySelectorAll('.nds-shot[data-nds-state="pair"] iframe')].every((frame) =>
    frame.contentDocument.documentElement.scrollHeight <= frame.clientHeight)""")
  expect(page.locator('.nds-parts [aria-current="true"]')).to_have_text("Pair")
  # An address of before the pages were redesigned opens the live entry.
  page.goto(f"{site}components/card/?theme=dark")
  page.wait_for_url(re.compile(r"/components/card/live\.html\?theme=dark$"))
  # The index has no live page: it opens as it is.
  page.goto(f"{site}?theme=dark")
  expect(page.locator(".nds-mode")).to_be_visible()
  expect(page).to_have_url(f"{site}?theme=dark")


@pytest.mark.parametrize("folder", FOLDERS)
def test_every_state_and_rule_of_an_entry_shows_alone_in_its_frame(browser, site, tmp_path, folder):  # noqa: F811
  from playwright.sync_api import expect
  frames = re.findall(r'src="(live\.html\?theme=light&amp;show=([\w-]+))"', (tmp_path / "nds" / folder / "index.html").read_text())
  assert frames
  page = browser.new_page(viewport={"width": 460, "height": 900})
  for address, name in frames:
    page.goto(f"{site}{folder}/{address.replace('&amp;', '&')}", wait_until="domcontentloaded")
    expect(page.locator("[data-nds-shown]"), name).to_have_count(1)
    named = f':is([data-nds-state="{name}"], [data-nds-rule="{name}"])'
    expect(page.locator(f"[data-nds-shown]{named}, [data-nds-shown] {named}").first, name).to_be_attached()
    expect(page.locator(".nds-demo > *:visible"), name).to_have_count(1)


@pytest.mark.parametrize("theme", ["light", "dark"])
def test_no_column_is_cut_on_a_phone_on_the_index_and_on_every_entry_page(browser, site, theme):  # noqa: F811
  from playwright import sync_api
  page, errors = browser.new_page(viewport={"width": 390, "height": 844}, color_scheme=theme), []
  page.on("pageerror", lambda error: errors.append(str(error)))
  for address in ["", "#screens", "#guidelines", *(f"{folder}/{tab}" for folder in FOLDERS for tab in ("", "#when", "#do", "#about"))]:
    page.goto(f"{site}{address}", wait_until="domcontentloaded")
    try:
      page.wait_for_function(WHOLE, timeout=5000)
    except sync_api.TimeoutError:
      pytest.fail(f"cut at 390 px: {address or 'the index'}")
  assert errors == []
