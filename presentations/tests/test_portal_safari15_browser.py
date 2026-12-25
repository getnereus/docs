"""The portal on the WebKit of iPadOS 15 (#3046): Safari 15, and Chrome on iPadOS 15, which must use the same engine, have
no container queries (they arrived in Safari 16), so there every @container rule is ignored. The layouts must not hang on
them: Status shows one pane under a frame of 748 px and both from there, and Usage's Week board puts the chart under the
cards under a window of 840 px and beside them from there (#3631). Chromium stands in for Safari 15 with every @container rule and container declaration taken
out of the stylesheets it loads, and CSS.supports saying no to container queries; each case also runs with them present, so
both give the same layout. Skips when there is no browser."""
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
status_split = load("portal_status_split", HERE / "test_portal_status_split_browser.py")
usage = load("usage_shell_browser", HERE / "test_usage_shell_browser.py")
settings = load("portal_settings_browser", HERE / "test_portal_settings_browser.py")
portal_page = navigation.portal_page
usage_shell = usage.usage_shell

# A declaration of a container (container, container-type, container-name), never a custom property ending in -container.
CONTAINER_DECLARATION = re.compile(r"(?<![\w-])container(?:-type|-name)?\s*:[^;{}]*;?")
NO_CONTAINER_QUERIES = """
(() => {
  const supports = CSS.supports.bind(CSS);
  CSS.supports = (...asked) => /container/.test(asked.join(" ")) ? false : supports(...asked);
})();
"""


def without_container_queries(css):
  """The stylesheet as Safari 15 reads it: each @container block dropped whole, each container declaration ignored."""
  out, at = [], 0
  for found in re.finditer(r"@container\b", css):
    if found.start() < at:
      continue
    out.append(css[at:found.start()])
    depth, index = 0, css.index("{", found.end())
    while True:
      if css[index] == "{":
        depth += 1
      elif css[index] == "}":
        depth -= 1
        if depth == 0:
          break
      index += 1
    at = index + 1
  out.append(css[at:])
  return CONTAINER_DECLARATION.sub("", "".join(out))


def safari15(rewritten):
  """A page's preparation: every stylesheet it loads read as Safari 15 reads it; rewritten lists their paths."""

  def prepare(page):
    def route(request_route):
      answer = request_route.fetch()
      rewritten.append(request_route.request.url)
      request_route.fulfill(response=answer, body=without_container_queries(answer.text()))

    page.add_init_script(NO_CONTAINER_QUERIES)
    page.route(re.compile(r"\.css(\?.*)?$"), route)

  return prepare


def test_the_rewrite_drops_container_rules_and_declarations_only():
  css = """.a { container: nk-split / inline-size; color: red; }
.b { --md-sys-color-primary-container: #004f4f; container-type: inline-size; }
@container nk-split (width < 748px) { .c { display: none; } .d { margin: 0; } }
@media (min-width: 840px) { .e { gap: 8px; } }
@container (max-width: 300px) { .f { display: none; } }
.g { display: grid; }"""
  out = without_container_queries(css)
  assert "@container" not in out and ".c" not in out and ".f" not in out
  assert "{ container:" not in out and "container-type" not in out
  assert "--md-sys-color-primary-container: #004f4f;" in out
  assert ".e { gap: 8px; }" in out and ".g { display: grid; }" in out and "color: red;" in out


def status(opened, width, height, absent):
  rewritten = []
  page = navigation.home(opened([], width=width, height=height, status=(200, navigation.SIGNALLED), detail=status_split.DETAILS,
                                before=safari15(rewritten) if absent else None))
  page.locator("#attention .nk-pane-row").first.wait_for()
  if absent:
    assert any(url.endswith("/kit.css") for url in rewritten)
  return status_split.still(page)


@pytest.mark.parametrize("absent", [True, False], ids=["without-container-queries", "with-container-queries"])
def test_a_tablet_upright_shows_the_tapped_nereid_alone(portal_page, absent):
  opened, expect = portal_page
  page = status(opened, 768, 1024, absent)
  expect(page.locator("#status-split")).to_have_attribute("data-panes", "one")
  expect(page.locator("#status-list")).to_be_visible()
  expect(page.locator("#nereid")).to_be_hidden()
  status_split.row(page, "flux").click()
  navigation.detail(page)
  expect(page.locator("#nereid")).to_be_visible()
  expect(page.locator("#status-list")).to_be_hidden()


@pytest.mark.parametrize("absent", [True, False], ids=["without-container-queries", "with-container-queries"])
def test_a_tablet_on_its_side_shows_the_list_beside_the_tapped_nereid(portal_page, absent):
  opened, expect = portal_page
  page = status(opened, 1024, 768, absent)
  expect(page.locator("#status-split")).to_have_attribute("data-panes", "two")
  status_split.row(page, "openbao").click()
  expect(page.locator("#detail-name")).to_have_text("openbao")
  expect(page.locator("#status-list")).to_be_visible()
  expect(page.locator("#nereid")).to_be_visible()
  assert round(status_split.width_of(page.locator("#status-list"))) == 340
  # The whole-width button is there only side by side.
  expect(page.locator("#detail-widen")).to_be_visible()


@pytest.mark.parametrize("absent", [True, False], ids=["without-container-queries", "with-container-queries"])
def test_usage_s_week_on_an_upright_tablet_puts_the_chart_under_the_cards_at_the_board_s_width(usage_shell, absent):
  opened, _ = usage_shell
  rewritten = []
  page = opened(820, 1180, before=safari15(rewritten) if absent else None)
  if absent:
    assert any(url.endswith("/usage.css") for url in rewritten)
  screen = page.locator("nereus-usage")
  board, week, chart = (usage.box(screen.locator(selector)) for selector in ("#board .board", ".week-card", ".chart-card"))
  assert chart["y"] > week["y"] + week["height"] and abs(chart["x"] - week["x"]) < 1
  assert abs(chart["width"] - board["width"]) < 1


@pytest.mark.parametrize("absent", [True, False], ids=["without-container-queries", "with-container-queries"])
@pytest.mark.parametrize("size", [(1024, 768), (1440, 900)], ids=["tablet-on-its-side", "computer"])
def test_usage_s_week_from_a_window_of_840_px_keeps_the_cards_beside_the_chart(usage_shell, size, absent):
  opened, _ = usage_shell
  page = opened(*size, before=safari15([]) if absent else None)
  screen = page.locator("nereus-usage")
  week, chart = usage.box(screen.locator(".week-card")), usage.box(screen.locator(".chart-card"))
  assert abs(week["width"] - 340) < 1 and chart["x"] > week["x"] + week["width"] and abs(chart["y"] - week["y"]) < 1


def test_the_filter_field_shows_the_kit_s_magnifying_glass_alone(portal_page):
  """Safari 15 keeps a search field's native look, its own magnifying glass included, under a border and a background:
  the kit takes the look away by name, so only the kit's glass shows."""
  opened, expect = portal_page
  page = status(opened, 1024, 768, absent=True)
  expect(page.locator(".nk-find .nk-find-icon svg").first).to_be_visible()
  assert page.locator("#search-text").evaluate("input => getComputedStyle(input).appearance") == "none"


def test_a_phone_s_drawer_and_settings_rows_hold_without_container_queries(portal_page):
  """#3040's blocks (the drawer's foot from a media query, a setting's choice under its label from a flex wrap) hold on
  Safari 15 too: Settings and the account at the drawer's foot, every General row whole."""
  opened, expect = portal_page
  rewritten = []
  page = opened([*navigation.PRESENTATIONS, navigation.TIDE, navigation.USAGE, *navigation.MORE], width=390, scheme="light", locale="pt-BR",
                before=safari15(rewritten))
  assert any(url.endswith("/kit.css") for url in rewritten) and any(url.endswith("/app.css") for url in rewritten)
  assert page.evaluate("document.documentElement.dataset.nav") == "drawer"
  navigation.settled(page, lambda box: box["x"] + box["width"] <= 0)
  page.locator("#menu").click()
  navigation.settled(page, lambda box: box["x"] == 0)
  drawer, last = page.locator("#tabs").bounding_box(), page.locator("#tabs [data-area]:visible").last.bounding_box()
  foot = page.locator("#menu-settings").bounding_box(), page.locator("#menu-account").bounding_box()
  assert last["y"] + last["height"] <= foot[0]["y"] <= foot[1]["y"]
  assert all(box["y"] + box["height"] <= drawer["y"] + drawer["height"] + 0.5 for box in foot)
  navigation.shot(page, "safari15-drawer-390")
  page.locator("#menu-settings").click()
  for setting in ("theme", "language", "menu", "density"):
    page.evaluate(f"location.hash = '#/settings/general/{setting}'")
    expect(page.locator("#set-one")).to_be_visible()
    settings.rows_fit(page, "#set-control")
