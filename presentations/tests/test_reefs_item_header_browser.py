"""The Reefs' screens draw the chosen item's header from the NDS item-header (#3617, nds/components/item-header), handed to
them as element.itemHeader: Approvals, Usage's Days off, the webpush Reef's Notifications and Devices, and the
presentations Reef's Decks, Staff and Sessions, each the Reef's real screen inside the real portal. At 390 x 844 the close
is the link that names the list, over the title; beside a list it is the glyph and Close, last of the command bar's controls
(#3800), which come in the kit's one order, what a ⋮ held among them. A Session on one pane keeps its own bar, so Sessions is held beside its list only. A portal that
hands no item-header leaves each screen the body it had before the frame. Skips when there is no browser."""
import pathlib
import time

import pytest

HERE = pathlib.Path(__file__).resolve().parent


def load(name, path):
  import importlib.machinery
  import importlib.util
  loader = importlib.machinery.SourceFileLoader(name, str(path))
  module = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
  loader.exec_module(module)
  return module


approvals = load("approvals_desktop", HERE / "test_approvals_desktop_browser.py")
usage = load("usage_shell_module", HERE / "test_usage_shell_browser.py")
presentations = load("presentations_split", HERE / "test_presentations_split_browser.py")
profile = load("portal_profile", HERE / "test_portal_profile_browser.py")
settings = load("portal_settings", HERE / "test_portal_settings_browser.py")

# One stand for the two screens of the webpush Reef: the files served beside the module are patched on the fixture's portal.
settings.navigation = profile.navigation

opened = approvals.opened
usage_shell = usage.usage_shell
screen = presentations.screen
portal_page = profile.portal_page

PHONE, DESK = (390, 844), (1440, 900)


def open_approvals(request, size, locale):
  page, _, expect = request.getfixturevalue("opened")(*size, locale=locale)
  return page, expect


def open_usage(request, size, locale):
  opener, expect = request.getfixturevalue("usage_shell")
  page = opener(*size, locale=locale)
  page.locator("#reef-tabs [data-own=off]").click()
  return page, expect


def open_notifications(request, size, locale):
  opener, expect = request.getfixturevalue("portal_page")
  tab = profile.framed(settings.real_notifications(request.getfixturevalue("monkeypatch")))
  return settings.settings(opener, width=size[0], height=size[1], locale=locale, items=(tab, settings.APPROVALS), hash="#/webpush/notifications",
                           api=settings.NOTIFICATIONS_API, ready="nereus-devices .nk-pane-row"), expect


def open_devices(request, size, locale):
  opener, expect = request.getfixturevalue("portal_page")
  item = profile.framed(profile.devices_tab(request.getfixturevalue("monkeypatch")))
  page = opener([item, profile.APPROVALS], width=size[0], height=size[1], locale=locale, api=profile.API)
  page.evaluate("location.hash = '#/webpush/devices'")
  page.locator("nereus-device-list .nk-pane-row").first.wait_for()
  return page, expect


def open_presentations(tab):
  def opening(request, size, locale):
    opener, expect = request.getfixturevalue("screen")
    return opener(tab, width=size[0], height=size[1], locale=locale)[1], expect
  return opening


# The screen: how it opens, its element, the row chosen, the item's own controls its bar draws beside a list at 1440 px, and
# the words of its phone's close in English and in Portuguese (None: a Session on one pane has its own bar).
SCREENS = {
  "approvals": (open_approvals, "nereus-approvals", ".row[data-name=secret-pay-db] .nk-pane-row", ["Approve", "Reject", "Copy link"], ("All Requests", "Todos os Pedidos")),
  "usage": (open_usage, "nereus-usage", ".nk-pane-row[data-key='date:2026-12-25']", ["Save", "Edit", "Delete"], ("All Days off", "Todas as Folgas")),
  "notifications": (open_notifications, "nereus-devices", "[data-pick=ready]", [], ("All Notifications", "Todas as Notificações")),
  "devices": (open_devices, "nereus-device-list", "[data-pick=s-3f9a1c]", ["Send a test", "Remove"], ("All Devices", "Todos os Dispositivos")),
  "decks": (open_presentations(1), "nereus-presentations-decks", "[data-role=deck][data-name=storytelling]", ["Present", "New session", "Download", "Delete"], ("All Decks", "Todos os Decks")),
  "staff": (open_presentations(2), "nereus-presentations-staff", "[data-role=open][data-name=platform-day]", ["Ask to drive"], ("All Sessions", "Todas as Sessões")),
  "sessions": (open_presentations(0), "nereus-presentations-drive", "[data-role=session][data-name=platform-day]", ["Share", "Questions", "End session"], None),
}
ON_A_PHONE = [name for name, each in SCREENS.items() if each[4]]

# The word of each control the item's command bar shows (#3800), in the order drawn; the fold, a glyph alone, by its name.
WORDS = """[...head.nextElementSibling.querySelectorAll("button")].filter((el) => el.getBoundingClientRect().width > 0).map((el) =>
  el.matches("[data-split-widen]") ? el.getAttribute("aria-label") : el.querySelector(".nk-bar-word").textContent.trim())"""
# The link's bottom over the title's top, a pixel of rounding allowed.
OVER = """head.querySelector(".nk-item-back").getBoundingClientRect().bottom <= head.querySelector(".nk-item-title").getBoundingClientRect().top + 1"""
# What of the header passes the window at its right.
PAST = """[...head.querySelectorAll("*"), ...head.nextElementSibling.querySelectorAll("*")].filter((el) => el.getBoundingClientRect().right > innerWidth + 1).map((el) => el.className)"""


def becomes(head, expression, wanted, seconds=5):
  """Waits until the expression over the header reads as wanted (a list or a value); a failure says what it read last."""
  end = time.monotonic() + seconds
  while True:
    read = head.evaluate(f"(head) => {expression}")
    if read == wanted or time.monotonic() > end:
      break
    head.page.wait_for_timeout(50)
  assert read == wanted


def choose(request, name, size, locale="en-US"):
  """Opens the screen with its row chosen: side by side it may be the first, chosen already, which a tap would let go."""
  opening, element, row, *_ = SCREENS[name]
  page, expect = opening(request, size, locale)
  host = page.locator(element)
  row = host.locator(row)
  row.wait_for()
  if row.get_attribute("aria-current") != "true":
    row.click()
  head = host.locator(".nk-item-head")
  expect(head).to_be_visible()
  return page, expect, host, head


@pytest.mark.parametrize("name", list(SCREENS))
def test_beside_a_list_the_actions_come_in_the_one_order_and_the_close_says_close(request, name):
  _, expect, host, head = choose(request, name, DESK)
  close = host.locator(".nk-item-bar [data-split-close]")
  expect(close).to_have_text("Close")
  expect(close.locator("svg")).to_have_count(1)
  expect(head.locator(".nk-item-back")).to_be_hidden()
  becomes(head, WORDS, ["Hide the list", *SCREENS[name][3], "Close"])
  # A Reef's own stylesheet for a button never reaches the bar's (#3800).
  becomes(head, """[...new Set([...head.nextElementSibling.querySelectorAll("button")].map((el) => el.getBoundingClientRect().height).filter(Boolean))]""", [28])
  close.click()
  expect(head).to_be_hidden()


@pytest.mark.parametrize("name", ON_A_PHONE)
@pytest.mark.parametrize("locale", ["en-US", "pt-BR"])
def test_on_a_phone_the_close_is_the_link_over_the_title_that_names_the_list(request, name, locale):
  _, expect, host, head = choose(request, name, PHONE, locale)
  words = SCREENS[name][4][locale == "pt-BR"]
  back = head.locator(".nk-item-back")
  expect(back).to_have_text(f"‹ {words}")
  expect(back).to_have_accessible_name(words)
  expect(host.locator(".nk-item-bar :is([data-split-close], [data-split-widen])")).to_have_count(2)
  expect(host.locator(".nk-item-bar :is([data-split-close], [data-split-widen]):visible")).to_have_count(0)
  becomes(head, OVER, True)
  becomes(head, PAST, [])
  back.click()
  expect(host.locator(".nk-split")).to_have_attribute("data-pane", "list")


# An older portal: the same element again, given all but the item-header.
OLDER = """(element) => {
  const older = document.createElement(element.localName);
  for (const key of ["api", "kit", "split", "actionKit", "listRow", "appBar"]) older[key] = element[key];
  older.lang = "en";
  element.replaceWith(older);
}"""


@pytest.mark.parametrize("name", list(SCREENS))
def test_a_portal_that_hands_no_item_header_leaves_the_screen_the_body_it_had_before_the_frame(request, name):
  opening, element, *_ = SCREENS[name]
  page, expect = opening(request, DESK, "en-US")
  host = page.locator(element)
  host.locator(".nk-split").wait_for()
  host.evaluate(OLDER)
  expect(host.locator("button").first).to_be_visible()
  expect(host.locator(".nk-split")).to_have_count(0)
  expect(host).not_to_have_attribute("data-frame", "split")


def test_usage_s_days_off_header_is_the_mockup_s(request):
  """docs/specs/0015-usage-m3/nds-v3.html from 840 px: the day's own tile, its name with no state, when and why, Save."""
  _, expect, host, head = choose(request, "usage", DESK)
  expect(head.locator(".nk-item-tile")).to_have_text("25")
  expect(head.locator(".nk-item-title")).to_have_text("Fri 25 Dec")
  expect(head.locator(".nk-item-state")).to_have_count(0)
  expect(head.locator(".nk-item-line")).to_have_text("25 Dec 2026 · Christmas")
  expect(host.locator(".nk-item-own button").first).to_have_text("Save")
