"""The kit's Split frame (#2945, the journey #2942), with Environments as its first screen, in the real portal (index.html,
app.js, split.js, kit.css) on a stand-in API: a list at the left and the chosen item at the right from a frame of 748 px
(a window of 840 px), one pane at a time under it. On a computer the list opens with its first item chosen; a click on the
chosen row or on close leaves nothing chosen, and the item's pane says so with the list's numbers. The item's header has a
button that folds the list away, so the item takes the whole width; the same button or Escape brings the list back with
the item still chosen. On a phone a tap opens the item and the shell's back arrow returns. Skips when there is no browser."""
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


navigation = load("portal_navigation", HERE / "test_portal_navigation_browser.py")
portal_page = navigation.portal_page
LIST = "#/environments"


def split(opened, width, height=900, locale="en-US", api=None):
  """The Environments at a window's width, once the rows are there."""
  page = navigation.environments(navigation.home(opened([], width=width, height=height, locale=locale, api=api or navigation.desktop_api(navigation.ENVIRONMENTS))))
  page.locator("#env-attention .nk-pane-row").first.wait_for()
  # The item settles as it is chosen (#2946, a short fade and a 6 px rise): a test measures it once it is still.
  for _ in range(40):
    if page.locator("#env-one").evaluate("pane => pane.getAnimations({ subtree: true }).filter((each) => each.animationName === 'nk-settle').length") == 0:
      break
    page.wait_for_timeout(50)
  return page


def row(page, name):
  return page.locator(f'#env-rows a.nk-pane-row[href="#/environments/{name}"]')


def chosen(page):
  return page.locator('#env-rows a.nk-pane-row[aria-current="true"]')


def act(page, name):
  """Presses an action of the opened Environment by its id: its button in the command bar (#3800, #3586), or More's entry
  when it did not fit there (a phone)."""
  button = page.locator(f'#env-one .nk-item-own [data-act="{name}"]')
  button.wait_for(state="attached")
  if button.is_visible():
    button.click()
  else:
    page.locator("#env-one .nk-item-more").click()
    page.locator(f'.nk-menu .nk-menu-item[data-id="{name}"]').click()


def width_of(locator):
  return locator.bounding_box()["width"]


def test_a_computer_opens_the_list_with_its_first_item_chosen_and_close_leaves_nothing_chosen(portal_page):
  opened, expect = portal_page
  page = split(opened, 1440)
  frame = page.locator("#env-split")
  expect(frame).to_have_class(re.compile(r"\bnk-split\b"))
  expect(frame).to_have_attribute("data-panes", "two")
  # Side by side: the list's pane is 340 px, the item's takes the rest.
  expect(page.locator("#env-list")).to_be_visible()
  expect(page.locator("#env-one")).to_be_visible()
  assert round(width_of(page.locator("#env-list"))) == 340
  assert round(width_of(page.locator("#env-list")) + width_of(page.locator("#env-one"))) == round(width_of(frame))
  # The first item is chosen, the first needing attention; the route stays the list's.
  expect(page.locator("#env-name")).to_have_text("shop-dev")
  expect(chosen(page)).to_have_count(1)
  expect(chosen(page).locator(".nk-pane-row-name")).to_have_text("shop-dev")
  assert navigation.at_hash(page) == LIST
  expect(page.locator("#app-title")).to_have_text("shop-dev")
  expect(page.locator("#app-subtitle")).to_have_text("Environments")
  expect(page.locator("#env-nothing")).to_be_hidden()
  # A click on another row chooses it, and the route names it.
  row(page, "staging").click()
  expect(page.locator("#env-name")).to_have_text("staging")
  expect(chosen(page).locator(".nk-pane-row-name")).to_have_text("staging")
  assert navigation.at_hash(page) == f"{LIST}/staging"
  # Close: nothing chosen. The item's pane says so, with the list's numbers; the route is the list's.
  page.locator("#env-close").click()
  expect(page.locator("#env-nothing")).to_be_visible()
  # #3200: the pane asks to pick one, and its counts are Ready, Attention, a newer Kubernetes and Expired.
  expect(page.locator("#env-nothing h2")).to_have_text("Pick an environment")
  expect(page.locator("#env-nothing-tiles .nk-tile-label")).to_have_text(["Ready", "Attention", "Newer version", "Expired"])
  expect(page.locator("#env-nothing-tiles .nk-tile-value")).to_have_text(["2", "2", "1", "0"])
  expect(page.locator("#env-head")).to_be_hidden()
  expect(page.locator("#env-body")).to_be_hidden()
  expect(chosen(page)).to_have_count(0)
  assert navigation.at_hash(page) == LIST
  expect(page.locator("#app-title")).to_have_text("Environments")
  expect(page.locator("#app-subtitle")).to_be_hidden()
  expect(page.locator("#env-list")).to_be_visible()
  # A click on a row chooses it again; a click on the chosen row leaves nothing chosen.
  row(page, "staging").click()
  expect(page.locator("#env-name")).to_have_text("staging")
  expect(page.locator("#env-nothing")).to_be_hidden()
  row(page, "staging").click()
  expect(page.locator("#env-nothing")).to_be_visible()
  expect(chosen(page)).to_have_count(0)
  assert navigation.at_hash(page) == LIST
  # The first pick's row (the route does not name it) clears the choice the same way.
  page.locator('#tabs [data-tab="environments"]').click()
  expect(page.locator("#env-name")).to_have_text("shop-dev")
  row(page, "shop-dev").click()
  expect(page.locator("#env-nothing")).to_be_visible()
  expect(chosen(page)).to_have_count(0)


@pytest.mark.parametrize("width", [1440, 900])
def test_the_item_takes_the_whole_width_and_the_button_or_escape_brings_the_list_back(portal_page, width):
  opened, expect = portal_page
  page = split(opened, width)
  frame = page.locator("#env-split")
  widen = page.locator("#env-widen")
  row(page, "staging").click()
  expect(page.locator("#env-name")).to_have_text("staging")
  expect(widen).to_be_visible()
  # The command bar's fold (#3800): it says whether the list shows, first in the bar where Close is last.
  expect(widen).to_have_attribute("aria-expanded", "true")
  expect(widen).to_have_attribute("aria-label", "Hide the list")
  assert page.locator("#env-close").bounding_box()["x"] > widen.bounding_box()["x"]
  # The button folds the list away: the item takes its place too, still chosen, the path still saying where it is.
  widen.click()
  expect(page.locator("#env-list")).to_be_hidden()
  expect(widen).to_have_attribute("aria-expanded", "false")
  expect(widen).to_have_attribute("aria-label", "Show the list")
  assert round(width_of(page.locator("#env-one"))) == round(width_of(frame))
  expect(page.locator("#app-title")).to_have_text("staging")
  expect(page.locator("#app-subtitle")).to_have_text("Environments")
  assert navigation.at_hash(page) == f"{LIST}/staging"
  # The same button brings the list back, the item still chosen.
  widen.click()
  expect(page.locator("#env-list")).to_be_visible()
  expect(widen).to_have_attribute("aria-expanded", "true")
  expect(page.locator("#env-name")).to_have_text("staging")
  expect(chosen(page).locator(".nk-pane-row-name")).to_have_text("staging")
  # So does Escape.
  widen.click()
  expect(page.locator("#env-list")).to_be_hidden()
  page.keyboard.press("Escape")
  expect(page.locator("#env-list")).to_be_visible()
  expect(page.locator("#env-name")).to_have_text("staging")
  assert navigation.at_hash(page) == f"{LIST}/staging"
  # Close brings the list back with nothing chosen.
  widen.click()
  expect(page.locator("#env-list")).to_be_hidden()
  page.locator("#env-close").click()
  expect(page.locator("#env-list")).to_be_visible()
  expect(page.locator("#env-nothing")).to_be_visible()
  expect(chosen(page)).to_have_count(0)
  assert navigation.at_hash(page) == LIST
  # It is not kept: the next item chosen shows beside the list.
  row(page, "shop-dev").click()
  expect(page.locator("#env-name")).to_have_text("shop-dev")
  expect(page.locator("#env-list")).to_be_visible()
  expect(widen).to_have_attribute("aria-expanded", "true")


def test_a_phone_shows_one_pane_a_tap_opens_the_item_and_the_back_arrow_returns(portal_page):
  opened, expect = portal_page
  page = split(opened, 390, height=844)
  expect(page.locator("#env-split")).to_have_attribute("data-panes", "one")
  # The list alone, with nothing chosen: no back arrow, the screen's name in the top bar.
  expect(page.locator("#env-list")).to_be_visible()
  expect(page.locator("#env-one")).to_be_hidden()
  expect(chosen(page)).to_have_count(0)
  expect(page.locator("#app-back")).to_be_hidden()
  expect(page.locator("#app-title")).to_have_text("Environments")
  assert round(width_of(page.locator("#env-list"))) == 390
  # A tap opens the item in the list's place.
  row(page, "shop-dev").click()
  expect(page.locator("#env-one")).to_be_visible()
  expect(page.locator("#env-list")).to_be_hidden()
  expect(page.locator("#env-name")).to_have_text("shop-dev")
  assert navigation.at_hash(page) == f"{LIST}/shop-dev"
  assert round(width_of(page.locator("#env-one"))) == 390
  # One pane at a time: there is no button for the whole width.
  expect(page.locator("#env-widen")).to_be_hidden()
  # The shell's back arrow returns to the list.
  expect(page.locator("#app-back")).to_be_visible()
  page.locator("#app-back").click()
  expect(page.locator("#env-list")).to_be_visible()
  expect(page.locator("#env-one")).to_be_hidden()
  expect(page.locator("#app-back")).to_be_hidden()
  assert navigation.at_hash(page) == LIST
  # So does the link over the item's title, a phone's close (#3514).
  row(page, "staging").click()
  expect(page.locator("#env-name")).to_have_text("staging")
  page.locator("#env-back").click()
  expect(page.locator("#env-list")).to_be_visible()
  expect(page.locator("#env-one")).to_be_hidden()
  assert navigation.at_hash(page) == LIST


@pytest.mark.parametrize("width, panes", [(839, "one"), (840, "two")])
def test_the_frame_sits_side_by_side_from_a_window_of_840_px(portal_page, width, panes):
  opened, expect = portal_page
  page = split(opened, width)
  expect(page.locator("#env-split")).to_have_attribute("data-panes", panes)
  expect(page.locator("#env-list")).to_be_visible()
  if panes == "two":
    expect(page.locator("#env-one")).to_be_visible()
    expect(page.locator("#env-name")).to_have_text("shop-dev")
  else:
    expect(page.locator("#env-one")).to_be_hidden()


def test_crossing_840_px_keeps_the_route_s_item_and_drops_the_first_pick(portal_page):
  opened, expect = portal_page
  page = split(opened, 1440)
  expect(page.locator("#env-name")).to_have_text("shop-dev")
  # The first pick is not in the route: a narrower window shows the list.
  page.set_viewport_size({"width": 700, "height": 900})
  expect(page.locator("#env-split")).to_have_attribute("data-panes", "one")
  expect(page.locator("#env-list")).to_be_visible()
  expect(page.locator("#env-one")).to_be_hidden()
  expect(page.locator("#app-title")).to_have_text("Environments")
  # An item the route names stays when the window narrows, alone, with the back arrow; and widens back beside the list.
  page.set_viewport_size({"width": 1440, "height": 900})
  row(page, "staging").click()
  page.locator("#env-widen").click()
  page.set_viewport_size({"width": 700, "height": 900})
  expect(page.locator("#env-one")).to_be_visible()
  expect(page.locator("#env-list")).to_be_hidden()
  expect(page.locator("#env-name")).to_have_text("staging")
  expect(page.locator("#app-back")).to_be_visible()
  expect(page.locator("#env-widen")).to_be_hidden()


def test_the_item_shows_its_facts_its_notice_the_health_tiles_and_the_workloads_table(portal_page):
  opened, expect = portal_page
  page = split(opened, 1440)
  expect(page.locator("#env-facts dd").nth(2)).to_have_text("1.36.2")
  # The header: the tile, the name with its state, the owner, then the facts and the upgrade's notice.
  expect(page.locator("#env-head")).to_have_class(re.compile(r"\bnk-item-head\b"))
  expect(page.locator("#env-chip")).to_have_text("Failing")
  expect(page.locator("#env-chip")).to_have_attribute("data-tone", "error")
  expect(page.locator("#env-owner")).to_have_text("project/shop")
  expect(page.locator("#env-facts dt")).to_have_text(["Expires", "Nereid", "Kubernetes", "Supported until", "Serves"])
  expect(page.locator("#env-facts dd")).to_have_text(["Never", "vcluster", "1.36.2", "—", "1 Project"])
  expect(page.locator("#env-upgrade")).to_have_class(re.compile(r"\bnk-notice\b"))
  expect(page.locator("#env-upgrade")).to_contain_text("Kubernetes 1.37.1 available")
  # The body: the health's card with four tiles, two of them with a meter.
  expect(page.locator("#env-health")).to_have_class(re.compile(r"\bnk-card\b"))
  expect(page.locator("#env-health .nk-tile-label")).to_have_text(["Nodes ready", "Pods pending", "CPU requested", "Memory requested"])
  expect(page.locator("#env-health .nk-tile-value")).to_have_text(["2/3", "0", "88%", "41%"])
  expect(page.locator("#env-health .nk-meter")).to_have_count(2)
  # The Workloads, a table in a card: the ones that need attention first, each a link to its screen.
  expect(page.locator("#wl-title")).to_have_text("Workloads · 4")
  expect(page.locator("#wl-table")).to_have_class(re.compile(r"\bnk-table\b"))
  expect(page.locator("#wl-table thead th")).to_have_text(["Workload", "Release", "State", "Requests", "Last hour"])
  expect(page.locator("#wl-table tbody tr")).to_have_count(4)
  first = page.locator("#wl-table tbody tr").first
  expect(first.locator("td").nth(0).locator("a")).to_have_text("checkout")
  expect(first.locator("td").nth(0).locator("a")).to_have_attribute("href", "#/environments/shop-dev/workloads/checkout/1h")
  expect(first.locator("td").nth(1)).to_have_text("1.4.2")
  expect(first.locator("td").nth(2)).to_contain_text("Failed")
  expect(first.locator("td").nth(2)).to_contain_text("CrashLoopBackOff: 1 of 2 pods ready")
  # No Details card repeats the header's facts (#3586); the side column is what it serves.
  expect(page.locator("#env-details")).to_have_count(0)
  expect(page.locator("#env-body .nk-side .nk-card")).to_have_count(1)
  # An Environment with nothing delivered says so in the table's place.
  row(page, "billing-dev").click()
  expect(page.locator("#wl-title")).to_have_text("Workloads · 0")
  expect(page.locator("#wl-empty")).to_be_visible()
  expect(page.locator("#wl-table")).to_be_hidden()


@pytest.mark.parametrize("width, beside", [(1440, False), (1920, True)])
def test_what_it_serves_sits_in_a_side_column_on_a_very_wide_frame_and_under_the_body_on_a_narrower_one(portal_page, width, beside):
  opened, expect = portal_page
  page = split(opened, width, height=1080)
  expect(page.locator("#env-facts dd").nth(2)).to_have_text("1.36.2")
  main = page.locator("#env-body .nk-item-main").bounding_box()
  side = page.locator("#env-body .nk-side").bounding_box()
  if beside:
    assert round(side["width"]) == 320 and side["x"] >= main["x"] + main["width"]
    assert abs(side["y"] - main["y"]) <= 1
  else:
    assert side["x"] == main["x"] and side["y"] >= main["y"] + main["height"]


def test_the_item_s_command_bar_stays_while_its_header_and_body_scroll(portal_page):
  opened, expect = portal_page
  page = split(opened, 1440, height=600)
  expect(page.locator("#env-facts dd").nth(2)).to_have_text("1.36.2")
  # #3800: the header scrolls away and the bar holds at the pane's top.
  page.locator("#env-one").evaluate("pane => pane.scrollTo(0, 400)")
  assert page.locator("#env-one").evaluate("pane => pane.scrollTop") > 0
  page.wait_for_function("""() => {
    const top = (selector) => document.querySelector(selector).getBoundingClientRect().top;
    return Math.abs(top("#env-one .nk-item-bar") - top("#env-one")) <= 1 && top("#env-name") < top("#env-one");
  }""")
  # The list keeps its own scroll: the page itself never scrolls.
  assert page.evaluate("document.scrollingElement.scrollTop") == 0


def test_the_split_speaks_portuguese(portal_page):
  opened, expect = portal_page
  page = split(opened, 1440, locale="pt-BR")
  expect(page.locator("#env-widen")).to_have_attribute("aria-label", "Esconder a lista")
  expect(page.locator("#env-close")).to_have_text("Fechar")
  expect(page.locator("#env-find")).to_have_attribute("placeholder", "Filtrar ambientes")
  expect(page.locator("#env-facts dt")).to_have_text(["Expira", "Nereid", "Kubernetes", "Suporte até", "Atende"])
  page.locator("#env-close").click()
  expect(page.locator("#env-nothing h2")).to_have_text("Escolha um ambiente")
  expect(page.locator("#env-nothing-tiles .nk-tile-label")).to_have_text(["Prontos", "Atenção", "Versão mais nova", "Expirados"])
