"""The data table's rows that stay (#4754, static/data-table.js, nds/components/data-table) on the screens that use it, Roles, Rooms and
Projects, in the real portal: the strip on top and the foot are one tone, the header row and a zebra row each another, already while the
table loads; the strip with ticked rows is on a ground of its own; and the sliders at the right end of the foot open Display options, by
the mouse at their place and by the keys, over the foot and inside the window, and the choice is kept. The long
list of an opened item has them too. NEREUS_SHOTS=<folder> keeps the pictures. Skips when there is no browser."""
import importlib.machinery
import importlib.util
import os
import pathlib
import re

import pytest

HERE = pathlib.Path(__file__).resolve().parent


def load(name, path):
  loader = importlib.machinery.SourceFileLoader(name, str(path))
  module = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
  loader.exec_module(module)
  return module


roles = load("roles_browser", HERE / "test_roles_browser.py")
rooms = load("reef_rooms_screen_browser", HERE / "test_reef_rooms_screen_browser.py")
deletes = load("project_delete_browser", HERE / "test_project_delete_browser.py")
projects = deletes.projects
still_page, lists_page = roles.still_page, rooms.lists_page
DESK = (1440, 900)
# What the owner chose (#4754): the strip and the foot, the header row, a zebra row, and the line under the header and over the foot.
TONES = {
  "light": {"edge": "rgb(240, 244, 244)", "head": "rgb(226, 234, 234)", "stripe": "rgb(248, 248, 248)", "rule": "rgb(169, 188, 187)"},
  "dark": {"edge": "rgb(26, 31, 31)", "head": "rgb(38, 46, 46)", "stripe": "rgb(19, 19, 19)", "rule": "rgb(69, 80, 79)"},
}
# Each screen: where its table is, and what its first read asks.
AT = {"roles": "#roles-rows", "rooms": rooms.SCREEN_AT, "projects": "#projects-rows"}
READS = {"roles": "**/v1/authorization/roles*", "rooms": "**/v1/rooms/rooms*", "projects": "**/v1/tenancy/projects*"}
SCREENS = list(AT)

# The tones drawn in a table. While nobody answered who may tick (Rooms), the strip's room is drawn by its ::before.
DRAWN = """(table) => {
  const of = (node, part) => getComputedStyle(node, part);
  const strip = table.querySelector(".nk-data-table-strip"), foot = table.querySelector(".nk-data-table-foot");
  const seen = of(strip).visibility === "visible" ? of(strip) : of(strip, "::before");
  const rows = [...table.querySelectorAll("tbody tr")];
  const heads = [...table.querySelectorAll("thead th")].filter((each) => each.offsetWidth);
  const one = (values) => [...new Set(values)].join(" and ");
  return { strip: seen.visibility === "visible" && strip.offsetHeight >= 48 ? seen.backgroundColor : "not seen",
    foot: foot.offsetHeight >= 44 ? of(foot).backgroundColor : "not seen", head: one(heads.map((each) => of(each).backgroundColor)),
    under: one(heads.map((each) => of(each).borderBottomColor)), over: of(foot).borderTopColor, row: of(rows[0]).backgroundColor, stripe: of(rows[1]).backgroundColor };
}"""


@pytest.fixture
def shown(request):
  """Opens a screen on its table: shown(screen, size, scheme)."""
  def opened(screen, size=DESK, scheme="light"):
    if screen == "rooms":
      page, _ = rooms.opened_at(request.getfixturevalue("lists_page")[0], size, scheme=scheme)
      if size[0] >= 840:
        page.locator(f'{AT["rooms"]}[data-can-delete="known"]').wait_for()
      return page
    still = request.getfixturevalue("still_page")[0]
    if screen == "roles":
      return roles.opened_on(still, roles.roles_stand(own=[*roles.OWN, *roles.MINE[1:]]), size, scheme=scheme)
    return projects.opened_on(still, deletes.delete_stand(), size, scheme=scheme)
  return opened


def table(page, screen):
  return page.locator(f"{AT[screen]} .nk-data-table")


def sliders(page, screen):
  return table(page, screen).get_by_role("button", name="Display options", exact=True)


def zebra(page):
  page.evaluate("() => window.nereusPrefs.set('zebra', 'on')")


def shot(page, name):
  if os.environ.get("NEREUS_SHOTS"):
    page.mouse.move(0, 0)
    page.wait_for_timeout(400)
    page.screenshot(path=str(pathlib.Path(os.environ["NEREUS_SHOTS"]) / f"{name}.png"))


def right(drawn, tones):
  assert drawn["strip"] == drawn["foot"] == tones["edge"], drawn
  assert drawn["head"] == tones["head"] and drawn["stripe"] == tones["stripe"], drawn
  assert drawn["under"] == drawn["over"] == tones["rule"], drawn
  # Each is told from the others, and from a row.
  assert len({drawn["strip"], drawn["head"], drawn["stripe"], drawn["row"]}) == 4, drawn


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("screen", SCREENS)
def test_the_strip_and_the_foot_are_one_tone_and_the_header_and_the_zebra_two_others(shown, screen, scheme):
  page = shown(screen, scheme=scheme)
  zebra(page)
  page.mouse.move(0, 0)
  table(page, screen).locator("tbody a").first.wait_for()
  right(table(page, screen).evaluate(DRAWN), TONES[scheme])
  shot(page, f"{screen}-{scheme}")


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("screen", SCREENS)
def test_they_stand_out_already_while_the_table_loads(shown, screen, scheme):
  from playwright.sync_api import expect
  page = shown(screen, scheme=scheme)
  zebra(page)
  held = []
  page.route(READS[screen], lambda route: held.append(route))
  page.reload()
  table(page, screen).locator("tbody .nk-skeleton").first.wait_for(state="attached")
  right(table(page, screen).evaluate(DRAWN), TONES[scheme])
  # No word of the foot is said before there is a list.
  expect(table(page, screen).locator(".nk-data-table-foot :is(button, select, span):visible")).to_have_count(0)
  before = table(page, screen).locator(".nk-data-table-foot").bounding_box()["height"]
  shot(page, f"{screen}-loading-{scheme}")
  page.unroute(READS[screen])
  for route in held:
    route.fallback()
  table(page, screen).locator("tbody a").first.wait_for()
  expect(sliders(page, screen)).to_be_visible()
  foot = table(page, screen).locator(".nk-data-table-foot").element_handle()
  page.wait_for_function("([node, height]) => node.getBoundingClientRect().height === height", arg=[foot, before])


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_the_strip_of_ticked_rows_is_on_a_ground_of_its_own(shown, scheme):
  from playwright.sync_api import expect
  page = shown("roles", scheme=scheme)
  strip = table(page, "roles").locator(".nk-data-table-strip")
  expect(strip).to_have_css("background-color", TONES[scheme]["edge"])
  roles.tick(page, "auditor").check()
  roles.tick(page, "builder").check()
  expect(strip).to_have_css("background-color", {"light": "rgb(243, 243, 243)", "dark": "rgb(24, 24, 24)"}[scheme])
  shot(page, f"roles-two-ticked-{scheme}")
  strip.get_by_role("button", name="Clear selection").click()
  expect(strip).to_have_css("background-color", TONES[scheme]["edge"])


@pytest.mark.parametrize("lang", ["en", "pt-BR"])
@pytest.mark.parametrize("screen", SCREENS)
def test_the_foot_takes_one_line_at_1024_px_in_both_languages(shown, screen, lang):
  from playwright.sync_api import expect
  page = shown(screen, (1024, 768))
  page.locator(f'[data-language="{lang}"]').first.dispatch_event("click")
  foot = table(page, screen).locator(".nk-data-table-foot")
  expect(foot).to_contain_text({"en": "Rows per page", "pt-BR": "Linhas por página"}[lang])
  status = foot.get_by_role("status")
  # The numbers are in sight; the whole sentence is read aloud.
  expect(status).to_have_text(re.compile({"en": r"^Showing 1 to \d+ of \d+$", "pt-BR": r"^Mostrando 1 a \d+ de \d+$"}[lang]))
  expect(foot.locator(".nk-data-table-brief")).to_be_visible()
  expect(foot.locator(".nk-data-table-brief")).to_have_text(re.compile({"en": r"^1 to \d+ of \d+$", "pt-BR": r"^1 a \d+ de \d+$"}[lang]))
  shot(page, f"{screen}-foot-{lang}")
  expect(foot).to_have_js_property("offsetHeight", 45)
  # Every word is whole and inside the card.
  page.wait_for_function("""(node) => { const edge = node.getBoundingClientRect(); return ![...node.querySelectorAll("span:not([role=status]), button, select")]
    .some((each) => { const at = each.getBoundingClientRect(); return at.width && (at.right > edge.right || at.left < edge.left || each.scrollWidth > Math.ceil(at.width)); }); }""", arg=foot.element_handle())


@pytest.mark.parametrize("width", [840, 1024, 1440])
@pytest.mark.parametrize("screen", SCREENS)
def test_the_sliders_open_the_options_by_the_mouse_at_the_foot_s_right_end(shown, screen, width):
  from playwright.sync_api import expect
  page = shown(screen, (width, 900))
  button = sliders(page, screen)
  expect(button).to_have_count(1)
  expect(button).to_have_attribute("title", "Display options")
  expect(page.get_by_role("button", name="Display options")).to_have_count(1)
  foot, at = table(page, screen).locator(".nk-data-table-foot").bounding_box(), button.bounding_box()
  assert at["width"] >= 24 and at["height"] >= 24
  assert foot["x"] + foot["width"] - 20 <= at["x"] + at["width"] <= foot["x"] + foot["width"], (foot, at)
  assert foot["y"] <= at["y"] and at["y"] + at["height"] <= foot["y"] + foot["height"], (foot, at)
  page.mouse.click(at["x"] + at["width"] / 2, at["y"] + at["height"] / 2)
  entry = page.get_by_role("menuitemcheckbox", name="Zebra rows")
  expect(entry).to_have_attribute("aria-checked", "true")
  expect(button).to_have_attribute("aria-expanded", "true")
  menu = page.locator(".nk-menu").bounding_box()
  assert menu["x"] >= 0 and menu["y"] >= 0 and menu["x"] + menu["width"] <= width and menu["y"] + menu["height"] <= at["y"], (menu, at)
  if screen == "rooms" and width == 1440:
    shot(page, "rooms-options-open-light")
  entry.click()
  expect(page.locator("html")).to_have_attribute("data-zebra", "off")
  expect(button).to_be_focused()
  page.reload()
  expect(page.locator("html")).to_have_attribute("data-zebra", "off")


@pytest.mark.parametrize("screen", SCREENS)
def test_the_sliders_are_used_by_the_keys_alone(shown, screen):
  from playwright.sync_api import expect
  page = shown(screen)
  # From the pager's last button, the next stop.
  table(page, screen).get_by_role("button", name="Next page").focus()
  page.keyboard.press("Tab")
  expect(sliders(page, screen)).to_be_focused()
  expect(sliders(page, screen)).not_to_have_css("outline-style", "none")
  page.keyboard.press("Enter")
  entry = page.get_by_role("menuitemcheckbox", name="Zebra rows")
  expect(entry).to_be_focused()
  page.keyboard.press("Escape")
  expect(entry).to_have_count(0)
  expect(sliders(page, screen)).to_be_focused()
  page.keyboard.press("Space")
  page.keyboard.press("Enter")
  expect(page.locator("html")).to_have_attribute("data-zebra", "off")
  expect(sliders(page, screen)).to_be_focused()


def test_a_long_list_of_an_opened_item_has_the_tones_and_the_sliders_too(still_page):
  from playwright.sync_api import expect
  stand = roles.roles_stand(own=[roles.role(roles.LONG, "release:releases:list,get", owner=roles.node("project", roles.org.PAY))])
  stand.bindings = [roles.binding(f"b-{at:02}", roles.LONG, roles.node("project", roles.org.PAY), user=f"person-{at:02}") for at in range(30)]
  stand.publish()
  page = roles.opened_on(still_page[0], stand, DESK, f"#/roles/{roles.LONG}?tab=bindings")
  holders = page.locator("#roles-holders")
  expect(holders).to_be_visible()
  expect(holders.get_by_role("button", name="Display options")).to_be_visible()
  drawn = holders.locator(".nk-data-table").evaluate(DRAWN)
  assert drawn["strip"] == drawn["foot"] == TONES["light"]["edge"] and drawn["head"] == TONES["light"]["head"], drawn


def test_a_table_that_loads_again_with_rows_ticked_has_the_strip_of_one_that_loads(shown):
  """A Reef's list that goes back to its first read: the strip then says nothing of the ticks, so it has the foot's tone."""
  page = shown("roles")
  drawn = page.evaluate("""async () => {
    const { dataTable } = await import("/data-table.js");
    const table = dataTable(document, {
      kind: "room", lang: () => "en", idOf: (each) => each, columns: [{ id: "name", label: () => "Name", value: (each) => each }],
      things: (n) => `${n} rooms`, select: { acts: () => ({}) },
    });
    document.body.append(table.node);
    const what = { items: ["billing", "ops"], label: "Rooms", empty: "", noMatch: "" };
    const tones = () => [".nk-data-table-strip", ".nk-data-table-foot"].map((at) => getComputedStyle(table.node.querySelector(at)).backgroundColor);
    table.draw(what);
    table.node.querySelector('[data-act="tick"]').click();
    const ticked = tones();
    table.draw({ ...what, items: [], loading: true });
    const loading = tones();
    table.draw(what);
    return { ticked, loading, back: tones() };
  }""")
  edge = TONES["light"]["edge"]
  assert drawn["loading"] == [edge, edge], drawn
  # The ticks were kept, and the strip says so again with the rows.
  assert drawn["ticked"] == drawn["back"] and drawn["back"][0] != edge, drawn


def test_a_click_outside_closes_the_options_and_changes_nothing(shown):
  from playwright.sync_api import expect
  page = shown("roles")
  sliders(page, "roles").click()
  entry = page.get_by_role("menuitemcheckbox", name="Zebra rows")
  expect(entry).to_be_visible()
  page.mouse.click(720, 850)
  expect(entry).to_have_count(0)
  expect(sliders(page, "roles")).to_have_attribute("aria-expanded", "false")
  expect(page.locator("html")).to_have_attribute("data-zebra", "on")


def test_a_read_under_the_open_options_leaves_them_open_and_working(shown):
  from playwright.sync_api import expect
  page = shown("rooms")
  sliders(page, "rooms").click()
  entry = page.get_by_role("menuitemcheckbox", name="Zebra rows")
  expect(entry).to_be_focused()
  row = table(page, "rooms").locator("tbody tr").first.element_handle()
  rooms.read_again(page)
  # The rows were drawn again under the menu.
  page.wait_for_function("(row) => !row.isConnected", arg=row)
  expect(entry).to_be_focused()
  expect(sliders(page, "rooms")).to_have_attribute("aria-expanded", "true")
  page.keyboard.press("Enter")
  expect(page.locator("html")).to_have_attribute("data-zebra", "off")
  expect(sliders(page, "rooms")).to_be_focused()


@pytest.mark.parametrize("size", [(840, 600), DESK])
def test_the_options_of_a_table_taller_than_the_window_stay_inside_it(still_page, size):
  from playwright.sync_api import expect
  page = roles.opened_on(still_page[0], roles.roles_stand(own=[roles.role(f"role-{at}", "release:releases:list") for at in range(1, 61)]), size)
  scroll = table(page, "roles").locator(".nk-data-table-scroll")
  page.wait_for_function("(node) => { node.scrollTop = node.scrollHeight; return node.scrollTop > 0; }", arg=scroll.element_handle())
  at = sliders(page, "roles").bounding_box()
  assert at["y"] + at["height"] <= size[1], at
  page.mouse.click(at["x"] + at["width"] / 2, at["y"] + at["height"] / 2)
  expect(page.get_by_role("menuitemcheckbox", name="Zebra rows")).to_be_focused()
  menu = page.locator(".nk-menu").bounding_box()
  assert menu["x"] >= 0 and menu["y"] >= 0 and menu["x"] + menu["width"] <= size[0] and menu["y"] + menu["height"] <= at["y"], (menu, at)


def test_the_sliders_and_their_choice_are_named_in_portuguese(shown):
  from playwright.sync_api import expect
  page = shown("rooms")
  rooms.in_portuguese(page)
  button = table(page, "rooms").get_by_role("button", name="Opções de exibição", exact=True)
  expect(button).to_have_attribute("title", "Opções de exibição")
  button.click()
  expect(page.get_by_role("menuitemcheckbox", name="Linhas zebradas")).to_be_visible()


RING = """(node) => {
  const box = node.getBoundingClientRect(), style = getComputedStyle(node);
  const by = parseFloat(style.outlineOffset) + parseFloat(style.outlineWidth);
  return { shown: node.matches(":focus-visible") && style.outlineStyle === "solid", room: parseFloat(style.outlineOffset),
    top: box.top - by, bottom: box.bottom + by, right: box.right + by };
}"""


@pytest.mark.parametrize("screen, name", [("roles", "team-lead"), ("rooms", "ops")])
def test_the_ring_of_a_name_and_of_the_way_back_are_clear_of_the_text_beside_them(shown, screen, name):
  """#4835: by the keyboard, a name's ring has room around its text, and the way back's stays in the bar, before the list's name."""
  page = shown(screen)
  link = table(page, screen).locator("td a", has_text=re.compile(f"^{name}$"))
  link.focus()
  page.keyboard.press("Shift+Tab")
  page.keyboard.press("Tab")
  ring = link.evaluate(RING)
  assert ring["shown"] and ring["room"] >= 3, ring
  page.keyboard.press("Enter")
  back = page.locator("#app-back")
  back.wait_for()
  back.focus()
  page.keyboard.press("Tab")
  page.keyboard.press("Shift+Tab")
  ring = back.evaluate(RING)
  bar = page.locator(".app-bar").bounding_box()
  text = page.locator("#app-titles").bounding_box()
  assert ring["shown"] and ring["top"] >= bar["y"] + 4 and ring["bottom"] <= bar["y"] + bar["height"] - 4, (ring, bar)
  assert ring["right"] <= text["x"] - 3, (ring, text)
