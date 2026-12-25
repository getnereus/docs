"""Why each Nereid has its name on the Status screen (#1730; the mockup docs/specs/portal-pattern/status-names.html; the NDS's
name-origin and outside-link): the meaning, quiet, beside the name in the list, and in the Nereid opened the origin under the
name with the link to the page it was taken from. The three are what an image says, untrusted and in English: text, never
markup, and a link only when it is one https address. A Nereid without them draws nothing of it. The entries' own pages, too."""
import functools
import http.server
import importlib.util
import pathlib
import threading

import pytest

HERE = pathlib.Path(__file__).parent
ROOT = HERE.parents[2]
spec = importlib.util.spec_from_file_location("portal_navigation", HERE / "test_portal_navigation_browser.py")
navigation = importlib.util.module_from_spec(spec)
spec.loader.exec_module(navigation)
portal_page = navigation.portal_page

THEOI = "https://www.theoi.com/Pontios/Nereides.html"
LONG = "Kymopoleia, the daughter of Poseidon who walks the waves and stills the storm sea, as long as an origin is (Hesiod, Theogony)".ljust(128, "x")
HOST = "a-very-long-name-of-a-site-that-keeps-going." * 4 + "example.com"
NAMES = {
  "leagore": {"nameOrigin": "Leagore, the Nereid who gathers the people (Hesiod, Theogony)", "nameMeaning": "gathers the people", "nameLink": THEOI},
  "flux": {"nameOrigin": LONG, "nameMeaning": "walks the waves and stills the storm sea", "nameLink": f"https://{HOST}/"},
  "openbao": {"nameOrigin": "<img src=x onerror=alert(1)>", "nameMeaning": "<b>vault</b>", "nameLink": "javascript:alert(1)"},
}
STATUS = {**navigation.SIGNALLED, "items": [{**item, **NAMES.get(item["nereid"], {})} for item in navigation.SIGNALLED["items"]]}
DETAILS = {
  **navigation.FLUX,
  **{f"{reef}/{nereid}": (200, {**navigation.DETAIL, "reef": reef, "nereid": nereid}) for reef, nereid in (("presentations", "leagore"), ("secrets", "openbao"), ("usage", "reference-usage"))},
}


def status(opened, width, height, **more):
  page = navigation.home(opened([], width=width, height=height, status=(200, STATUS), detail=DETAILS, **more))
  page.locator("#good .nk-pane-row").first.wait_for()
  return page


def until(page, js):
  """Waits until what the page computes is true: a layout settles after the first draw (#2263), and the portal's CSP refuses
  wait_for_function's string."""
  for _ in range(50):
    if page.evaluate(js):
      return
    page.wait_for_timeout(100)
  pytest.fail(f"never true on the page: {js}")


FITS = "() => document.documentElement.scrollWidth <= innerWidth"


def row(page, nereid):
  return page.locator(f'#status-rows a.nk-pane-row[href*="/{nereid}/"]')


def item(opened, nereid, width=390, height=844, **more):
  page = status(opened, width, height, **more)
  # Beside the list the first Nereid needing attention is open already, and a click on it would close it.
  if not (width > 600 and nereid == "flux"):
    row(page, nereid).click()
  page.locator("#detail-name", has_text=nereid).wait_for()
  navigation.detail(page)
  return page


def test_a_row_says_the_meaning_beside_the_name_and_nothing_when_there_is_none(portal_page):
  opened, expect = portal_page
  page = status(opened, 390, 844)
  name = row(page, "leagore").locator(".nk-pane-row-name")
  expect(name).to_have_text("leagore gathers the people")
  expect(name.locator(".nk-pane-row-meaning")).to_have_attribute("lang", "en")
  expect(row(page, "reference-usage").locator(".nk-pane-row-name")).to_have_text("reference-usage")
  expect(page.locator(".nk-pane-row-meaning")).to_have_count(3)
  navigation.shot(page, "name-origin-list-390")
  # An image's words are text, never markup.
  expect(row(page, "openbao").locator(".nk-pane-row-meaning")).to_have_text("<b>vault</b>")
  expect(page.locator(".nk-pane-row-meaning *")).to_have_count(0)


@pytest.mark.parametrize("width", [340, 1440])
def test_the_meaning_is_cut_before_the_name(portal_page, width):
  opened, _ = portal_page
  page = status(opened, width, 640)
  until(page, """() => {
    const name = document.querySelector('#status-rows a[href*="/flux/"] .nk-pane-row-name');
    const words = document.createRange();
    words.selectNodeContents(name.firstChild);
    const box = name.getBoundingClientRect();
    return words.getBoundingClientRect().right <= box.right && name.scrollWidth > name.clientWidth && box.height < 30;
  }""")
  until(page, FITS)


def test_the_search_marks_the_name_and_keeps_the_meaning(portal_page):
  opened, expect = portal_page
  page = status(opened, 390, 844)
  navigation.search(page, "leag")
  expect(row(page, "leagore").locator("mark")).to_have_text("leag")
  expect(row(page, "leagore").locator(".nk-pane-row-meaning")).to_have_text("gathers the people")


@pytest.mark.parametrize("width, height", [(390, 844), (412, 640), (1440, 900)])
def test_the_nereid_opened_says_its_origin_and_links_the_page_outside(portal_page, width, height):
  opened, expect = portal_page
  page = item(opened, "leagore", width, height)
  block = page.locator("#detail-origin")
  expect(block.locator(".nk-item-line")).to_have_text(NAMES["leagore"]["nameOrigin"])
  expect(block.locator(".nk-item-line")).to_have_attribute("lang", "en")
  link = block.get_by_role("link", name="Source: www.theoi.com opens outside the portal")
  for name, value in (("href", THEOI), ("target", "_blank"), ("rel", "noopener noreferrer")):
    expect(link).to_have_attribute(name, value)
  until(page, "() => document.getElementById('detail-origin').getBoundingClientRect().top >= document.getElementById('detail-nereid').getBoundingClientRect().bottom")
  navigation.shot(page, f"name-origin-item-{width}")
  if width < 600:
    until(page, "() => document.querySelector('#detail-origin a').getBoundingClientRect().height >= 44")
  else:
    # Beside a list the origin starts where the name does.
    until(page, """() => {
      const words = document.createRange();
      words.selectNodeContents(document.querySelector("#detail-origin .nk-item-line"));
      return Math.abs(words.getBoundingClientRect().left - document.getElementById("detail-name").getBoundingClientRect().left) <= 1;
    }""")


@pytest.mark.parametrize("width, height", [(340, 640), (412, 640), (1024, 600)])
def test_the_longest_origin_and_site_wrap_whole_and_nothing_is_out_of_reach(portal_page, width, height):
  opened, expect = portal_page
  page = item(opened, "flux", width, height)
  block = page.locator("#detail-origin")
  expect(block.locator(".nk-item-line")).to_have_text(LONG)
  until(page, """() => {
    const block = document.getElementById("detail-origin");
    return [block, ...block.querySelectorAll("p, a, span")].every((e) => e.scrollWidth <= e.clientWidth + 1 || getComputedStyle(e).display === "inline");
  }""")
  until(page, FITS)
  navigation.shot(page, f"name-origin-longest-{width}")
  until(page, """() => {
    const [pane, box] = ["nereid", "detail-origin"].map((id) => document.getElementById(id).getBoundingClientRect());
    return box.left >= pane.left && box.right <= pane.right;
  }""")
  for reached in (block.locator("a"), page.locator('#detail-facts [data-range="7d"]'), page.locator("#detail-body > *:visible").last):
    reached.scroll_into_view_if_needed()
    expect(reached).to_be_in_viewport()


def test_a_text_that_is_markup_is_text_and_a_link_that_is_no_https_address_is_none(portal_page):
  opened, expect = portal_page
  page = item(opened, "openbao")
  expect(page.locator("#detail-origin")).to_have_text("<img src=x onerror=alert(1)>")
  expect(page.locator("#detail-origin img, #detail-origin a")).to_have_count(0)


def test_a_nereid_with_no_origin_has_no_block_even_after_one_that_has(portal_page):
  opened, expect = portal_page
  page = item(opened, "leagore", 1440, 900)
  expect(page.locator("#detail-origin")).to_be_visible()
  row(page, "reference-usage").click()
  expect(page.locator("#detail-name")).to_have_text("reference-usage")
  expect(page.locator("#detail-origin")).to_be_hidden()


def test_in_pt_br_the_portal_s_words_change_and_the_image_s_stay_in_english(portal_page):
  opened, expect = portal_page
  page = item(opened, "leagore", locale="pt-BR")
  expect(page.locator("#detail-origin .nk-item-line")).to_have_text(NAMES["leagore"]["nameOrigin"])
  expect(page.locator("#detail-origin a")).to_have_text("Fonte: www.theoi.com abre fora do portal")


@pytest.fixture(scope="module")
def site():
  handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(ROOT))
  handler.log_message = lambda *args: None
  server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
  threading.Thread(target=server.serve_forever, daemon=True).start()
  yield f"http://127.0.0.1:{server.server_address[1]}"
  server.shutdown()


@pytest.mark.parametrize("entry, states", [("name-origin", ["meaning", "cut", "origin", "no-link", "none"]), ("outside-link", ["short", "long"])])
def test_the_nds_page_of_the_entry_draws_each_state(site, entry, states):
  pytest.importorskip("playwright")
  from playwright import sync_api
  with sync_api.sync_playwright() as playwright:
    browser = navigation.chromium(playwright)
    page = browser.new_page(viewport={"width": 390, "height": 844}, reduced_motion="reduce")
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(f"{site}/nds/components/{entry}/index.html?theme=light")
    for state in states:
      sync_api.expect(page.locator(f'[data-nds-state="{state}"]').first).to_be_visible()
    until(page, FITS)
    page.goto(f"{site}/nds/components/{entry}/index.html")
    sync_api.expect(page.locator("iframe")).to_have_count(4)
    assert errors == []
    browser.close()
