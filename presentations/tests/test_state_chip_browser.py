"""The NDS state chip (#3515, nds/components/state-chip): a state is one chip, filled in its tone (ok, warning, error or
quiet), the same in a row and in a header, on a phone (390 x 844), in the real portal (index.html, app.js, projects.js,
teams.js, state.js, kit.css) on the stand-in APIs of the Environments (test_portal_navigation_browser.py) and of the
Organizations (test_organizations_browser.py): an expired Environment's row and head on the Environments screen and on a
Project's Environments tab, where its state is never written as plain text in the row's line; and an invitation's
Pending and Expired in its row and its head; and the entry's page (nds/components/state-chip) drawing each tone from
the portal's own module. Skips when there is no browser."""
import datetime
import functools
import http.server
import pathlib
import re
import threading

import pytest

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parents[2]


def load(name, path):
  import importlib.machinery
  import importlib.util
  loader = importlib.machinery.SourceFileLoader(name, str(path))
  module = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
  loader.exec_module(module)
  return module


navigation = load("portal_navigation", HERE / "test_portal_navigation_browser.py")
teams = load("teams_browser", HERE / "test_teams_browser.py")
org = teams.org
portal_page = navigation.portal_page
still_page = org.baseline.still_page
PHONE = (390, 844)
ENV = "/v1/environment/environments"

def is_chip(expect, chip, word, tone):
  """The chip, retried until the page gets there: its word and tone, filled (a background, no border) and a span, so it
  never reads as a button."""
  expect(chip).to_have_text(word)
  expect(chip).to_have_attribute("data-tone", tone)
  expect(chip).to_be_visible()
  expect(chip).to_have_js_property("tagName", "SPAN")
  expect(chip).not_to_have_css("background-color", "rgba(0, 0, 0, 0)")
  expect(chip).to_have_css("border-top-style", "none")
  # The approved mockup's chip (project-picker-v2.html .stc): 22 px high, a 6 px radius, a dot before the word.
  expect(chip).to_have_css("height", "22px")
  expect(chip).to_have_css("border-top-left-radius", "6px")


def test_an_expired_environment_s_chip_in_its_row_and_its_head_on_the_environments_screen(portal_page):
  opened, expect = portal_page
  api = navigation.desktop_api(navigation.expired_and_rejected())
  page = navigation.environments(navigation.home(opened([], width=PHONE[0], height=PHONE[1], scheme="light", api=api)))
  page.locator('#env-chips [data-filter="expired"]').click()
  row = page.locator("#env-expired .nk-pane-row").filter(has_text="demo")
  is_chip(expect, row.locator(".nk-state-chip"), "Expired", "warning")
  row.click()
  expect(page.locator("#env-name")).to_have_text("demo")
  is_chip(expect, page.locator("#env-one .nk-item-title .nk-state-chip"), "Expired", "warning")


def test_a_ready_environment_past_its_expiry_is_expired_on_the_environments_screen(portal_page):
  """One derivation for every screen (state.js's envStateOf): phase Ready and an expiresAt passed is Expired."""
  opened, expect = portal_page
  api = navigation.desktop_api()
  gone = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
  late = navigation.environment("pay-late", expiresAt=gone)
  api = {**api, ENV: (200, {"items": [*api[ENV][1]["items"], late]})}
  page = navigation.environments(navigation.home(opened([], width=PHONE[0], height=PHONE[1], scheme="light", api=api)))
  page.locator('#env-chips [data-filter="expired"]').click()
  row = page.locator("#env-expired .nk-pane-row").filter(has_text="pay-late")
  is_chip(expect, row.locator(".nk-state-chip"), "Expired", "warning")
  row.click()
  is_chip(expect, page.locator("#env-one .nk-item-title .nk-state-chip"), "Expired", "warning")


def expired_stand():
  """The Organizations' stand with pay-old, an expired Environment of payments."""
  stand = org.org_stand()
  status, items = stand.reads[ENV]
  old = {"metadata": {"name": "pay-old"}, "spec": {"owner": {"kind": "Project", "id": org.PAY}},
         "status": {"phase": "Expired", "nereid": "vcluster", "expiresAt": "2026-12-11T12:00:00Z"}}
  # pay-late: Ready by its phase, but its expiresAt passed (NOW is 2026-12-12T12:00:00Z).
  late = {"metadata": {"name": "pay-late"}, "spec": {"owner": {"kind": "Project", "id": org.PAY}},
          "status": {"phase": "Ready", "nereid": "vcluster", "expiresAt": "2026-12-12T11:00:00Z"}}
  stand.reads[ENV] = (status, {"items": [*items["items"], old, late]})
  return stand


def test_an_expired_environment_s_chip_in_its_row_and_its_head_on_a_project_s_environments_tab(still_page):
  opened, expect = still_page
  stand = expired_stand()
  page = opened(stand, PHONE, "light", org.NOW, f"#/projects/open/{org.PAY}/environments")
  is_chip(expect, page.locator('#projects-rows [data-id="pay-dev"] .nk-state-chip'), "Ready", "ok")
  # The expired ones are out of the live rows, behind the Expired chip (#3586).
  page.locator("#projects-chips [data-status=expired]").click()
  row = page.locator('#projects-rows [data-kind="environment"][data-id="pay-old"]')
  is_chip(expect, row.locator(".nk-state-chip"), "Expired", "warning")
  # The state is the chip, never written again as plain text in the row's line (the own-state counter, #3515).
  expect(row.locator(".nk-pane-row-meta")).not_to_contain_text("Expired")
  row.click()
  expect(page.locator("#projects-name")).to_have_text("pay-old")
  is_chip(expect, page.locator("#projects-one .nk-item-title .nk-state-chip"), "Expired", "warning")
  org.until(page, CHIP_PLACE.replace("PREFIX", "projects"))
  # Ready by its phase, past its expiry: Expired here too, as on the Environments screen. On a phone the list is back first.
  page.locator("#app-back").click()
  late = page.locator('#projects-rows [data-kind="environment"][data-id="pay-late"]')
  is_chip(expect, late.locator(".nk-state-chip"), "Expired", "warning")
  late.click()
  expect(page.locator("#projects-name")).to_have_text("pay-late")
  is_chip(expect, page.locator("#projects-one .nk-item-title .nk-state-chip"), "Expired", "warning")


def test_an_organization_s_environments_tab_says_the_same_state_and_in_pt_br(still_page):
  opened, expect = still_page
  page = opened(expired_stand(), PHONE, "light", org.NOW, f"#/organizations/open/{org.ORG}/environments")
  late = page.locator('#org-rows [data-kind="environment"][data-id="pay-late"]')
  live, expired = page.locator("#org-chips [data-status=live]"), page.locator("#org-chips [data-status=expired]")
  is_chip(expect, page.locator('#org-rows [data-id="pay-dev"] .nk-state-chip'), "Ready", "ok")
  # The expired ones are out of the live rows, behind the Expired chip (#3586).
  expect(late).to_have_count(0)
  expired.click()
  is_chip(expect, late.locator(".nk-state-chip"), "Expired", "warning")
  # The chip's word is the screen's language (#3515).
  page.locator('[data-language="pt-BR"]').first.dispatch_event("click")
  is_chip(expect, late.locator(".nk-state-chip"), "Expirado", "warning")
  live.click()
  is_chip(expect, page.locator('#org-rows [data-id="pay-dev"] .nk-state-chip'), "Pronto", "ok")
  expired.click()
  # The filter finds the chip's word, the derived state too: Expirado holds pay-late, Ready by its phase.
  page.locator("#org-filter").fill("expirado")
  expect(page.locator("#org-rows [data-kind=environment]")).to_have_count(2)
  expect(late).to_be_visible()


# A header's name is whole (#3396: never cut, no ellipsis) and the chip sits beside its end, on the name's last line.
BESIDE_END_WHOLE = """() => {
  const name = document.getElementById("PREFIX-name");
  const lines = name.getClientRects();
  const last = lines[lines.length - 1];
  const chip = name.closest(".nk-item-title").querySelector(".nk-state-chip").getBoundingClientRect();
  const middle = chip.top + chip.height / 2;
  const whole = name.scrollWidth <= name.clientWidth + 1 && getComputedStyle(name).textOverflow !== "ellipsis";
  return chip.width > 0 && middle > last.top && middle < last.bottom && chip.left >= last.right && whole;
}"""

# A name one line high: never broken (shop-dev beside Failing; a hyphen-less name that fits a line).
ONE_LINE = """() => {
  const name = document.getElementById("PREFIX-name");
  // An inline name has one box per line it takes; its glyph box is taller than the line height, never twice it.
  return name.getClientRects().length === 1 && name.getBoundingClientRect().height < 2 * parseFloat(getComputedStyle(name).lineHeight);
}"""

# From 600 px the titles stay beside the tile: they start right of it and level with it.
BESIDE_TILE = """() => {
  const tile = document.getElementById("PREFIX-head").querySelector(".nk-item-tile").getBoundingClientRect();
  const titles = document.getElementById("PREFIX-head").querySelector(".nk-item-titles").getBoundingClientRect();
  return titles.left >= tile.right && titles.top < tile.bottom;
}"""


# The chip sits 10 px after the name's last line, or, when it goes under the name, at the name's left edge.
CHIP_PLACE = """() => {
  // The name's words, not its box: the box ends with the 10 px space before the chip.
  const words = document.createRange();
  words.selectNodeContents(document.getElementById("PREFIX-name"));
  const lines = [...words.getClientRects()].filter((line) => line.width > 0);
  const last = lines[lines.length - 1];
  const chip = document.getElementById("PREFIX-head").querySelector(".nk-state-chip").getBoundingClientRect();
  if (chip.top >= last.bottom - 1) return Math.abs(chip.left - lines[0].left) < 1;
  return Math.abs(chip.left - last.right - 10) < 1.5;
}"""


def test_an_expired_invitation_s_head_keeps_its_chip_on_a_long_e_mail_s_first_line_and_the_e_mail_whole(still_page):
  opened, expect = still_page
  stand = teams.Stand()
  expired = next(each for each in stand.invitations if each["metadata"]["name"] == "inv-7qk2m4")
  expired["spec"]["email"] = "someone.with.a.long.address@example.com"
  page = teams.opened_on(opened, stand, PHONE, route="#/teams/invitations/inv-7qk2m4")
  is_chip(expect, page.locator("#teams-one .nk-item-title .nk-state-chip"), "Expired", "warning")
  expect(page.locator("#teams-name")).to_have_text("someone.with.a.long.address@example.com")
  org.until(page, BESIDE_END_WHOLE.replace("PREFIX", "teams"))


@pytest.mark.parametrize("name", ["shop-dev", "environmentnamelong"])
def test_on_a_phone_a_name_that_fits_a_line_is_never_broken_beside_its_chip(portal_page, name):
  """shop-dev beside Failing, and a name with no hyphen that fits a line, stay one line: the actions go under the titles
  first, and the chip goes under a name it does not fit beside, never through it."""
  opened, expect = portal_page
  api = navigation.desktop_api()
  if name != "shop-dev":
    api = {**api, ENV: (200, {"items": [*api[ENV][1]["items"], navigation.environment(name)]})}
  page = navigation.environments(navigation.home(opened([], width=PHONE[0], height=PHONE[1], scheme="light", api=api)))
  page.goto(page.url.split("#")[0] + f"#/environments/{name}")
  expect(page.locator("#env-name")).to_have_text(name)
  expect(page.locator("#env-one .nk-item-title .nk-state-chip")).to_be_visible()
  org.until(page, ONE_LINE.replace("PREFIX", "env"))
  org.until(page, BESIDE_TILE.replace("PREFIX", "env"))
  org.until(page, CHIP_PLACE.replace("PREFIX", "env"))
  if name != "shop-dev":
    # It fills its line, so the chip goes under it, at the name's left edge, not 10 px in.
    org.until(page, "() => document.getElementById('env-chip').getBoundingClientRect().top >= document.getElementById('env-name').getBoundingClientRect().bottom - 1")


def test_a_long_name_and_owner_keep_the_titles_beside_the_tile_from_600_px(portal_page):
  opened, expect = portal_page
  long = "a-long-environment-name-for-the-head-0123"
  owner = ("Project", "a-project-with-a-long-name-that-fills-the-owner-line-of-the-head")
  api = navigation.desktop_api()
  api = {**api, ENV: (200, {"items": [*api[ENV][1]["items"], navigation.environment(long, owner=owner)]})}
  page = navigation.environments(navigation.home(opened([], width=700, height=900, scheme="light", api=api)))
  page.goto(page.url.split("#")[0] + f"#/environments/{long}")
  expect(page.locator("#env-name")).to_have_text(long)
  is_chip(expect, page.locator("#env-one .nk-item-title .nk-state-chip"), "Ready", "ok")
  org.until(page, BESIDE_TILE.replace("PREFIX", "env"))
  # It fits its line whole, so it is never broken: the chip goes under it.
  org.until(page, ONE_LINE.replace("PREFIX", "env"))


def test_an_expired_invitation_has_the_chip_and_a_pending_one_none_as_the_mockup(still_page):
  """The approved mockup (project-picker-v2.html, owner 2026-12-20): only an expired invitation has a chip, Expired; a
  pending one has none, its line says when it expires."""
  opened, expect = still_page
  page = teams.opened_on(opened, teams.Stand(), PHONE, route="#/teams/invitations")
  expect(page.locator('#teams-rows [data-id="inv-1ab2cd"] .nk-state-chip')).to_have_count(0)
  is_chip(expect, page.locator('#teams-rows [data-id="inv-7qk2m4"] .nk-state-chip'), "Expired", "warning")
  # A state is said once (owner, 2026-12-20): the row's line keeps only the date beside the chip.
  expired_line = page.locator('#teams-rows [data-id="inv-7qk2m4"] .nk-pane-row-meta')
  expect(expired_line).to_have_text("inv-7qk2m4 · team payments · 2026-12-10")
  expect(expired_line).not_to_contain_text(re.compile(r"expir", re.IGNORECASE))
  # A pending one keeps "expires <day>": expires is not its state (owner, 2026-12-20); Pending is not said again.
  pending_line = page.locator('#teams-rows [data-id="inv-1ab2cd"] .nk-pane-row-meta')
  # The mockup's inviteLine (project-picker-v2.html): <id> · team <name> · expires <date>, in the row and the head.
  expect(pending_line).to_have_text("inv-1ab2cd · team payments · expires 2026-12-19")
  expect(page.locator('#teams-rows [data-id="inv-3oc4ll"] .nk-pane-row-meta')).to_have_text("inv-3oc4ll · team payments-oncall · expires 2026-12-19")
  expect(pending_line).not_to_contain_text(re.compile(r"pending", re.IGNORECASE))
  page.locator('#teams-rows [data-id="inv-1ab2cd"]').click()
  expect(page.locator("#teams-name")).to_have_text("eli@example.com")
  expect(page.locator("#teams-item-line")).to_have_text("inv-1ab2cd · team payments · expires 2026-12-19")
  expect(page.locator("#teams-one .nk-item-title .nk-state-chip")).to_have_count(0)
  page.locator("#app-back").click()
  page.locator('#teams-rows [data-id="inv-7qk2m4"]').click()
  is_chip(expect, page.locator("#teams-one .nk-item-title .nk-state-chip"), "Expired", "warning")



@pytest.fixture
def nds_url():
  handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(REPO))
  handler.log_message = lambda *_: None
  server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
  threading.Thread(target=server.serve_forever, daemon=True).start()
  yield f"http://127.0.0.1:{server.server_address[1]}/nds/components/state-chip/index.html"
  server.shutdown()


def test_the_nds_page_draws_each_tone_in_a_row_and_in_a_header(nds_url):
  pytest.importorskip("playwright")
  from playwright import sync_api
  expect = sync_api.expect
  errors = []
  with sync_api.sync_playwright() as playwright:
    browser = navigation.chromium(playwright)
    page = browser.new_page(viewport={"width": PHONE[0], "height": PHONE[1]})
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(f"{nds_url}?theme=light")
    # The row beside the Expired chip keeps only the time, never "expired" again.
    expect(page.locator("#nds-rows .nk-pane-row").nth(1).locator(".nk-pane-row-meta")).not_to_contain_text(re.compile(r"expir", re.IGNORECASE))
    expect(page.locator(".nds-proposed")).to_have_count(0)
    # The mockup's dot before the word: 6 px, round, in the tone (the word may be a shade darker, for AA).
    page.wait_for_function("""() => [...document.querySelectorAll(".nk-state-chip")].every((chip) => {
      const dot = getComputedStyle(chip, "::before");
      return dot.width === "6px" && dot.borderTopLeftRadius === "50%" && !["rgba(0, 0, 0, 0)", "transparent"].includes(dot.backgroundColor);
    })""")
    for tone, word in (("ok", "Ready"), ("warning", "Expired"), ("error", "Can't deploy"), ("quiet", "Going up"), ("info", "Under limit"), ("over", "Over limit")):
      is_chip(expect, page.locator(f'#nds-rows [data-nds-state="{tone}"]'), word, tone)
      is_chip(expect, page.locator(f'#nds-heads .nk-state-chip[data-tone="{tone}"]'), word, tone)
    browser.close()
  assert errors == []


# WCAG contrast of a chip's word on its tint, as the person sees it (owner, 2026-12-20: at least 4.5:1, AA): the colours
# resolved by a canvas (color-mix included), the tint over what is behind the chip, and both through the opacity of the
# chip and its ancestors (a dimmed row) over that background. The lowest ratio of the chips the selector names.
CONTRAST = """(selector) => {
  const canvas = document.createElement("canvas");
  canvas.width = canvas.height = 1;
  const pen = canvas.getContext("2d", { willReadFrequently: true });
  const rgba = (text) => {
    pen.clearRect(0, 0, 1, 1);
    pen.fillStyle = "#000";
    pen.fillStyle = text;
    pen.fillRect(0, 0, 1, 1);
    const [r, g, b, a] = pen.getImageData(0, 0, 1, 1).data;
    return [r, g, b, a / 255];
  };
  const over = (top, under) => top.slice(0, 3).map((value, at) => value * top[3] + under[at] * (1 - top[3]));
  const backdrop = (element) => {
    for (let node = element.parentElement; node; node = node.parentElement) {
      const colour = rgba(getComputedStyle(node).backgroundColor);
      if (colour[3] > 0.99) return colour.slice(0, 3);
    }
    return [255, 255, 255];
  };
  const luminance = (rgb) => {
    const [r, g, b] = rgb.map((value) => { const c = value / 255; return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4; });
    return 0.2126 * r + 0.7152 * g + 0.0722 * b;
  };
  const ratio = (a, b) => { const [x, y] = [luminance(a), luminance(b)].sort((m, n) => n - m); return (x + 0.05) / (y + 0.05); };
  const chips = [...document.querySelectorAll(selector)];
  if (!chips.length) return 0;
  return Math.min(...chips.map((chip) => {
    let alpha = 1;
    for (let node = chip; node; node = node.parentElement) alpha *= parseFloat(getComputedStyle(node).opacity);
    const behind = backdrop(chip);
    const style = getComputedStyle(chip);
    const tint = over(rgba(style.backgroundColor), behind);
    const word = over(rgba(style.color), tint);
    return ratio(over([...word, alpha], behind), over([...tint, alpha], behind));
  }));
}"""


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_each_tone_s_word_reaches_aa_on_its_tint(nds_url, scheme):
  pytest.importorskip("playwright")
  from playwright import sync_api
  with sync_api.sync_playwright() as playwright:
    browser = navigation.chromium(playwright)
    page = browser.new_page(viewport={"width": PHONE[0], "height": PHONE[1]})
    page.goto(f"{nds_url}?theme={scheme}")
    for tone in ("ok", "warning", "error", "quiet", "info", "over"):
      page.wait_for_function(f"() => ({CONTRAST})('#nds-rows .nk-state-chip[data-tone=\"{tone}\"]') >= 4.5", timeout=5000)
    browser.close()


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_an_expired_chip_in_a_dimmed_row_reaches_aa(portal_page, scheme):
  opened, expect = portal_page
  api = navigation.desktop_api(navigation.expired_and_rejected())
  page = navigation.environments(navigation.home(opened([], width=PHONE[0], height=PHONE[1], scheme=scheme, api=api)))
  page.locator('#env-chips [data-filter="expired"]').click()
  expect(page.locator("#env-expired .nk-pane-row[data-dim] .nk-state-chip")).to_have_count(2)
  org.until(page, f"() => ({CONTRAST})('#env-expired .nk-pane-row[data-dim] .nk-state-chip') >= 4.5")


def test_a_chosen_dimmed_row_dims_its_name_and_its_line_alike(portal_page):
  """The chosen row's line is brighter than the rest of a row (.85); a dimmed row still fades it as much as its name."""
  opened, expect = portal_page
  api = navigation.desktop_api(navigation.expired_and_rejected())
  page = navigation.environments(navigation.home(opened([], width=1280, height=900, scheme="light", api=api)))
  page.locator('#env-chips [data-filter="expired"]').click()
  row = page.locator("#env-expired .nk-pane-row").filter(has_text="demo")
  row.click()
  expect(row).to_have_attribute("aria-current", "true")
  expect(row).to_have_attribute("data-dim", "")
  org.until(page, """() => {
    const row = [...document.querySelectorAll('#env-expired .nk-pane-row[aria-current="true"][data-dim]')][0];
    if (!row) return false;
    const faded = (node) => { let alpha = 1; for (; node && node !== row; node = node.parentElement) alpha *= parseFloat(getComputedStyle(node).opacity); return alpha; };
    const name = faded(row.querySelector(".nk-pane-row-name"));
    const line = faded(row.querySelector(".nk-pane-row-meta"));
    return name < 1 && Math.abs(name - line) < 0.01;
  }""")
