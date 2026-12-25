"""An Environment's detail as the approved mockup draws it (#3586, docs/specs/0017-user-onboarding/project-picker-v2.html),
in the real portal on a stand-in API: on a phone the health is four numbers on one line, Workloads and Serves are one line
each until a tap opens them, and the Serves card opens by itself while a served Project's team cannot deploy (owner,
2026-12-24); on a desktop both cards are open. The facts are the header's alone, the controls are the NDS's command bar
(#3800), the link over the title names where it returns, and an expired Environment speaks of the past.
NEREUS_DETAIL_SHOTS=<folder> keeps a picture of each state. Skips when there is no browser."""
import datetime
import os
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


serves = load("portal_serves", HERE / "test_portal_environment_serves_browser.py")
navigation = serves.navigation
portal_page = navigation.portal_page

ENV = serves.ENV
PHONE, DESK = (390, 844), (1440, 900)
ORGANIZATIONS = "/v1/tenancy/organizations"
BOUND = ["bound"] * 6
STUCK = ["bound", "bound", "bound", "bound", "notBound", "bound"]
STUCK_TWO = ["bound", "bound", "bound", "bound", "notBound", "notBound"]


def stand(rows=None):
  api = serves.with_deployers(serves.serving(), rows)
  return {**api, ORGANIZATIONS: (200, {"items": [{"metadata": {"name": "org-acme"}, "spec": {"name": "acme"}}]})}


def still(page):
  """Waits until the item has settled: it rises 6 px as it opens (nk-settle), so two boxes read meanwhile do not match (#4166)."""
  for _ in range(100):
    if not page.locator("#env-one").evaluate("one => one.getAnimations({ subtree: true }).filter((each) => each.animationName === 'nk-settle').length"):
      return
    page.wait_for_timeout(50)
  raise AssertionError("the item is still settling after 5 s")


def detail(opened, size, api=None, name="shop-dev", locale="en-US", scheme="light"):
  """The Environment name open by its route, its own signals drawn."""
  page = navigation.environments(navigation.home(opened([], width=size[0], height=size[1], scheme=scheme, locale=locale, api=api or stand())))
  page.evaluate("(hash) => { window.location.hash = hash; }", f"#/environments/{name}")
  page.locator("#env-name").filter(has_text=name).wait_for()
  page.locator("#env-one:not([data-loading])").wait_for()
  return page


def shot(page, name):
  folder = os.environ.get("NEREUS_DETAIL_SHOTS")
  if folder:
    pathlib.Path(folder).mkdir(parents=True, exist_ok=True)
    page.wait_for_timeout(400)
    page.screenshot(path=f"{folder}/{name}.png")


def polled(page, expect):
  """The shell's refresh pressed, once the list and the one Environment were read again and drawn."""
  asked = lambda: len([path for path in page.stand.asked if path == f"{ENV}/shop-dev"])
  before = asked()
  page.locator(".nk-refresh button:visible").first.click()
  for _ in range(100):
    if asked() > before:
      break
    page.wait_for_timeout(50)
  assert asked() > before, page.stand.asked[-8:]
  page.wait_for_load_state("networkidle")


def boxes(page, selector):
  """Each one's box, all read in one page call: a detail just drawn rises 6 px for 0.22 s (kit.css's nk-settle on what
  [data-settle] holds), and boxes read one call after the other differ by what it rose between them (#3284)."""
  return page.evaluate("""(selector) => [...document.querySelectorAll(selector)].map((each) => {
    const box = each.getBoundingClientRect();
    return { x: box.x, y: box.y, width: box.width, height: box.height };
  })""", selector)


def in_window(page, *selectors):
  width = page.viewport_size["width"]
  for selector in selectors:
    for each in page.locator(selector).all():
      if each.is_visible():
        box = each.bounding_box()
        assert box["x"] >= 0 and box["x"] + box["width"] <= width + 0.5, (selector, box)


def test_a_phone_s_health_is_four_numbers_on_one_line(portal_page):
  opened, expect = portal_page
  page = detail(opened, PHONE)
  expect(page.locator("#env-health .nk-tile-label")).to_have_text(["Nodes", "Pending", "CPU", "Memory"])
  expect(page.locator("#env-health .nk-tile-value")).to_have_text(["2/3", "0", "88%", "41%"])
  tiles = boxes(page, "#env-health-tiles .nk-tile")
  assert len({round(box["y"]) for box in tiles}) == 1 and tiles[0]["x"] < tiles[1]["x"] < tiles[2]["x"] < tiles[3]["x"], tiles
  # The levels stay: a node missing is amber, and the CPU's meter red.
  expect(page.locator("#env-health-nodes .nk-tile-value")).to_have_attribute("data-level", "warning")
  expect(page.locator("#env-health-cpu .nk-meter")).to_have_attribute("data-level", "error")
  # What the short line leaves out is in each tile's title: the whole label, and what the percentage is of.
  expect(page.locator("#env-health-cpu")).to_have_attribute("title", "CPU requested: 88% of capacity")
  in_window(page, "#env-health-tiles .nk-tile", "#env-health-tiles .nk-tile-value")
  shot(page, "phone-live")


def test_a_phone_s_health_says_no_data_and_why_it_is_under_pressure(portal_page):
  opened, expect = portal_page
  api = stand()
  signals = f"{ENV}/shop-dev/signals"
  health = {**api[signals][1]["health"], "state": "pressure", "reason": "memory at 93% of the quota", "nodes": {"ready": None, "total": None},
            "pending": 3, "cpu": None}
  api[signals] = (200, {**api[signals][1], "health": health})
  page = detail(opened, PHONE, api)
  expect(page.locator("#env-health-state")).to_have_text("Environment under pressure")
  expect(page.locator("#env-health-reason")).to_have_text("memory at 93% of the quota")
  expect(page.locator("#env-health .nk-tile-value")).to_have_text(["no data", "3", "no data", "41%"])
  expect(page.locator("#env-health-pending .nk-tile-value")).to_have_attribute("data-level", "warning")
  page.wait_for_function("() => new Set([...document.querySelectorAll('#env-health-tiles .nk-tile')].map((tile) => tile.offsetTop)).size === 1")
  page.wait_for_function("() => [...document.querySelectorAll('#env-health-tiles .nk-tile')].every((tile) => tile.scrollWidth <= tile.clientWidth)")


def test_a_phone_folds_workloads_and_serves_to_one_line_and_remembers_what_a_tap_opened(portal_page):
  opened, expect = portal_page
  page = detail(opened, PHONE)
  work, serve = page.locator("#wl-fold"), page.locator("#env-serves-card-fold")
  expect(work).to_have_attribute("aria-expanded", "false")
  expect(serve).to_have_attribute("aria-expanded", "false")
  expect(page.locator("#wl-title")).to_have_text("Workloads · 4")
  expect(work).to_contain_text("checkout, storefront, cart, search-api")
  expect(page.locator("#env-serves-title")).to_have_text("Serves · 6 Projects")
  expect(serve).to_contain_text("cli, reefs, triton, prj-hidden, website, docs")
  page.wait_for_function("() => ['wl-rows', 'env-serves'].every((id) => document.getElementById(id).offsetHeight <= 56)")
  expect(page.locator("#wl-table")).to_be_hidden()
  expect(page.locator("#env-serves-rows")).to_be_hidden()
  expect(page.locator("#env-serves-edit")).to_be_hidden()
  in_window(page, "#wl-fold", "#env-serves-card-fold")
  work.click()
  expect(work).to_have_attribute("aria-expanded", "true")
  expect(page.locator("#wl-table tbody tr")).to_have_count(4)
  expect(page.locator("#wl-table")).to_be_visible()
  expect(work).not_to_contain_text("storefront")
  serve.click()
  expect(page.locator("#env-serves-rows")).to_be_visible()
  expect(page.locator("#env-serves-edit")).to_be_visible()
  shot(page, "phone-cards-open")
  polled(page, expect)
  expect(work).to_have_attribute("aria-expanded", "true")
  expect(serve).to_have_attribute("aria-expanded", "true")
  # Folded again by hand, and still after a poll.
  work.click()
  expect(page.locator("#wl-table")).to_be_hidden()
  polled(page, expect)
  expect(work).to_have_attribute("aria-expanded", "false")


def test_a_desktop_keeps_both_cards_open_with_no_fold(portal_page):
  opened, expect = portal_page
  page = detail(opened, DESK)
  expect(page.locator("#wl-table")).to_be_visible()
  expect(page.locator("#env-serves-rows")).to_be_visible()
  expect(page.locator("#env-serves-edit")).to_be_visible()
  expect(page.locator("#wl-fold")).to_be_hidden()
  expect(page.locator("#env-serves-card-fold")).to_be_hidden()
  expect(page.locator("#env-health .nk-tile-label")).to_have_text(["Nodes ready", "Pods pending", "CPU requested", "Memory requested"])
  shot(page, "desktop-live")
  # Narrowed to one pane they fold, and side by side again they open.
  page.set_viewport_size({"width": 700, "height": 900})
  expect(page.locator("#wl-table")).to_be_hidden()
  expect(page.locator("#wl-title")).to_be_visible()
  page.set_viewport_size({"width": 1440, "height": 900})
  expect(page.locator("#wl-table")).to_be_visible()


@pytest.mark.parametrize("size", [PHONE, DESK])
def test_the_facts_are_the_header_s_alone(portal_page, size):
  opened, expect = portal_page
  page = detail(opened, size)
  expect(page.locator("#env-details")).to_have_count(0)
  expect(page.locator("#env-facts dt")).to_have_text(["Expires", "Nereid", "Kubernetes", "Supported until", "Serves"])
  expect(page.locator("#env-facts dd")).to_have_text(["Never", "vcluster", "1.36.2", "—", "6 Projects"])
  # What only the Details card showed: the owner is the line under the name, the newest version the notice.
  expect(page.locator("#env-owner")).not_to_be_empty()
  expect(page.locator("#env-upgrade")).to_contain_text("1.37.1")
  if size == PHONE:
    # The kit's one line, a choice the device keeps.
    expect(page.locator("#env-facts")).to_be_hidden()
    page.locator("#env-head .nk-facts-toggle").click()
  expect(page.locator("#env-facts")).to_be_visible()


def test_a_phone_s_header_has_the_way_back_over_the_title_and_the_controls_in_the_bar(portal_page):
  opened, expect = portal_page
  page = detail(opened, PHONE)
  back = page.locator("#env-back")
  expect(back).to_have_text("‹ All Environments")
  still(page)
  link, name = back.bounding_box(), page.locator("#env-name").bounding_box()
  assert link["y"] + link["height"] <= name["y"] + 1, (link, name)
  # No control beside the title: the bar under the header has them, Edit first; what does not fit is in More.
  expect(page.locator("#env-head .nk-item-top button")).to_have_count(0)
  bar = page.locator("#env-one .nk-item-bar")
  expect(bar.locator(".nk-item-own button").first).to_have_text("Edit")
  expect(bar.locator('[data-act="edit"]')).to_be_visible()
  expect(bar.locator(".nk-item-more")).to_be_visible()
  expect(page.locator("#env-close")).to_be_hidden()
  in_window(page, "#env-one .nk-item-bar button")
  # Edit is the main action (item-header.js's primary): it stays where nothing else fits.
  page.set_viewport_size({"width": 240, "height": 844})
  expect(bar.locator(".nk-item-own > button:not([data-away])")).to_have_text(["Edit"])
  page.set_viewport_size({"width": PHONE[0], "height": PHONE[1]})
  back.click()
  expect(page.locator("#env-list")).to_be_visible()
  expect(page.locator("#env-one")).to_be_hidden()
  expect(page).to_have_url(re.compile(r"#/environments$"))


def test_a_desktop_s_bar_has_every_action_and_the_command(portal_page):
  opened, expect = portal_page
  page = detail(opened, DESK)
  bar = page.locator("#env-one .nk-item-bar")
  expect(page.locator("#env-back")).to_be_hidden()
  expect(page.locator("#env-close")).to_have_text("Close")
  expect(bar.locator(".nk-item-own > button")).to_have_text(["Edit", "Extend expiry", "Events", "Copy kubeconfig", "Delete", "Command"])
  bar.locator('[data-act="cli"]').click()
  expect(page.locator(".nk-cli .nk-term pre")).to_have_text("$ nereus environment get shop-dev")


def test_a_phone_s_serves_opens_by_itself_while_a_team_cannot_deploy_and_a_fold_by_hand_holds(portal_page):
  """Owner, 2026-12-24: the notice, New team and Bind again are never hidden behind a fold nobody asked for."""
  opened, expect = portal_page
  page = detail(opened, PHONE, stand(serves.deployers(*STUCK)))
  serve = page.locator("#env-serves-card-fold")
  expect(page.locator("#env-serves-stuck")).to_be_visible()
  expect(serve).to_have_attribute("aria-expanded", "true")
  expect(page.locator('#env-serves-stuck-rows [data-step="bind"]')).to_be_visible()
  expect(page.locator("#wl-fold")).to_have_attribute("aria-expanded", "false")
  page.locator("#env-serves").scroll_into_view_if_needed()
  shot(page, "phone-stuck")
  # Folded by hand, a poll with the same notice leaves it so.
  serve.click()
  expect(page.locator("#env-serves-stuck")).to_be_hidden()
  polled(page, expect)
  expect(serve).to_have_attribute("aria-expanded", "false")
  # Another Project stuck is another notice: it opens again.
  page.stand.api[f"{ENV}/shop-dev"] = stand(serves.deployers(*STUCK_TWO))[f"{ENV}/shop-dev"]
  polled(page, expect)
  expect(page.locator("#env-serves-stuck")).to_have_text("2 Projects cannot deploy here yet")
  expect(serve).to_have_attribute("aria-expanded", "true")


def test_a_fold_of_serves_holds_for_every_environment_but_a_notice_opens_it(portal_page):
  opened, expect = portal_page
  page = detail(opened, PHONE)
  serve = page.locator("#env-serves-card-fold")

  def show(name):
    page.evaluate("(name) => { window.location.hash = `#/environments/${name}`; }", name)
    expect(page.locator("#env-name")).to_have_text(name)

  # Opened on one, it is open on another; folded there, the first is folded too.
  serve.click()
  expect(serve).to_have_attribute("aria-expanded", "true")
  show("staging")
  expect(serve).to_have_attribute("aria-expanded", "true")
  serve.click()
  expect(serve).to_have_attribute("aria-expanded", "false")
  show("shop-dev")
  polled(page, expect)
  expect(serve).to_have_attribute("aria-expanded", "false")
  # A notice opens it there alone, and a fold on another one does not hide a notice nobody folded.
  page.stand.api[f"{ENV}/shop-dev"] = stand(serves.deployers(*STUCK))[f"{ENV}/shop-dev"]
  polled(page, expect)
  expect(serve).to_have_attribute("aria-expanded", "true")
  show("staging")
  expect(serve).to_have_attribute("aria-expanded", "false")
  serve.click()
  serve.click()
  expect(serve).to_have_attribute("aria-expanded", "false")
  show("shop-dev")
  expect(page.locator("#env-serves-stuck")).to_be_visible()
  expect(serve).to_have_attribute("aria-expanded", "true")


def test_a_phone_s_bind_again_leaves_the_card_open_on_its_result(portal_page):
  opened, expect = portal_page
  page = detail(opened, PHONE, stand(serves.deployers(*STUCK)))
  page.stand.api[f"PUT {ENV}/shop-dev"] = (200, {"result": "configured"})
  page.locator('#env-serves-stuck-rows [data-step="bind"]').wait_for()
  page.stand.api[f"{ENV}/shop-dev"] = stand(serves.deployers(*BOUND))[f"{ENV}/shop-dev"]
  page.locator('#env-serves-stuck-rows [data-step="bind"]').click()
  expect(page.locator("#env-serves-stuck")).to_be_hidden()
  expect(page.locator("#env-serves-rows .env-deploy")).to_have_text(["Deploys"] * 5)
  expect(page.locator("#env-serves-rows")).to_be_visible()


@pytest.mark.parametrize("size", [PHONE, DESK])
@pytest.mark.parametrize("tab, words", [("#/projects/open/prj-nereus/environments/shop-dev", "‹ Environments of nereus"),
                                        ("#/organizations/open/org-acme/environments/shop-dev", "‹ Environments of acme"),
                                        # A NAME the person may not read is never its id.
                                        ("#/projects/open/prj-hidden/environments/shop-dev", "‹ Environments")])
def test_opened_from_a_tab_the_link_names_it_and_returns_there(portal_page, size, tab, words):
  opened, expect = portal_page
  page = detail(opened, size)
  # What "Open in Environments" leaves in the history (back.js, #3513): the tab it was opened from.
  page.evaluate("""(from) => {
    const mark = history.state.nereusBack;
    history.replaceState(history.state, "", from);
    history.pushState({ nereusBack: { at: mark.at + 1, prev: from, from: { at: mark.at, hash: from, of: "#/environments/shop-dev" } } }, "", "#/environments/shop-dev");
  }""", tab)
  page.reload()
  page.locator("#env-name").filter(has_text="shop-dev").wait_for()
  back = page.locator("#env-back")
  expect(back).to_have_text(words)
  expect(back).to_be_visible()
  expect(page.locator("#env-close")).to_be_hidden()
  if size == DESK:
    shot(page, "desktop-from-tab")
    # Another one chosen in the list was not opened from there: Close is back, the link gone.
    serves.split.row(page, "staging").click()
    expect(page.locator("#env-name")).to_have_text("staging")
    expect(back).to_be_hidden()
    expect(page.locator("#env-close")).to_be_visible()
    page.go_back()
    expect(page.locator("#env-name")).to_have_text("shop-dev")
  back.click()
  page.wait_for_url(re.compile(re.escape(tab) + "$"))


def expired(workloads=True):
  gone = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=3)).strftime("%Y-%m-%dT%H:%M:%SZ")
  api = stand(serves.deployers(*STUCK))
  items = [{**each, "spec": {**each["spec"], "expires": "2h"},
            "status": {**each["status"], "phase": "Expired", "expiresAt": gone,
                       "conditions": [{"type": "Ready", "status": "False", "reason": "Expired", "message": f"Expired at {gone}: its vcluster and namespace were removed."}]}}
           if each["metadata"]["name"] == "shop-dev" else each for each in api[ENV][1]["items"]]
  api[ENV] = (200, {"items": items})
  if not workloads:
    api["/v1/environment/workloads"] = (200, {"items": []})
  return api


@pytest.mark.parametrize("size", [PHONE, DESK])
def test_an_expired_environment_speaks_of_the_past(portal_page, size):
  opened, expect = portal_page
  page = detail(opened, size, expired())
  expect(page.locator("#env-chip")).to_have_text("Expired")
  expect(page.locator("#env-expiry")).to_have_text(re.compile(r"^Expired on .*\d{4}.*, with its workloads\.$"))
  expect(page.locator("#env-expiry")).not_to_contain_text(re.compile(r"\d{4}-\d\d-\d\dT"))
  expect(page.locator("#env-reason")).to_be_hidden()
  expect(page.locator("#env-upgrade")).to_be_hidden()
  expect(page.locator("#env-health")).to_be_hidden()
  expect(page.locator("#env-facts dt")).to_have_text(["Ended", "Nereid", "Kubernetes", "Served"])
  expect(page.locator("#env-facts dd").first).to_have_text("3d ago")
  expect(page.locator("#wl-title")).to_have_text("Workloads it ran · 4")
  expect(page.locator("#env-serves-title")).to_have_text("Served · 6 Projects")
  if size == PHONE:
    # Its team cannot deploy to what is gone: nothing opens by itself.
    expect(page.locator("#env-serves-card-fold")).to_have_attribute("aria-expanded", "false")
    page.locator("#env-serves-card-fold").click()
    page.locator("#wl-fold").click()
  expect(page.locator("#env-serves-rows")).to_be_visible()
  expect(page.locator("#env-serves-stuck")).to_be_hidden()
  expect(page.locator("#env-serves-edit")).to_be_hidden()
  expect(page.locator("#env-serves-rule")).to_be_hidden()
  # The table names what ran, never a state of now.
  expect(page.locator("#wl-table tbody tr").first.locator("td").first).to_be_visible()
  expect(page.locator("#wl-table tbody tr").first.locator("td").nth(2)).to_be_hidden()
  # Nothing that changes it but Delete, in the bar nor in its row's menu.
  expect(page.locator("#env-one .nk-item-own > [data-act]")).to_have_text(["Events", "Delete", "Command"])
  shot(page, f"{'phone' if size == PHONE else 'desktop'}-expired")
  if size == DESK:
    page.locator('#env-chips [data-filter="expired"]').click()
    page.locator('#env-expired a[href="#/environments/shop-dev"]').click(button="right")
    expect(page.locator(".nk-menu .nk-menu-item")).to_have_text(["Delete"])


def test_past_its_expiry_and_not_yet_expired_it_keeps_its_nereid_s_reason_in_the_screen_s_time(portal_page):
  """The time passed and its Nereid has not ended it yet: the reason stays, its timestamp in the person's format."""
  opened, expect = portal_page
  api = expired()
  message = "Expiring since 2026-11-26T19:00:40Z: the vcluster is being removed."
  for each in api[ENV][1]["items"]:
    if each["metadata"]["name"] == "shop-dev":
      each["status"].update(phase="Progressing", conditions=[{"type": "Ready", "status": "False", "reason": "Expiring", "message": message}])
  page = detail(opened, PHONE, api)
  expect(page.locator("#env-chip")).to_have_text("Expired")
  expect(page.locator("#env-expiry")).to_have_text(re.compile(r"^Expired on "))
  expect(page.locator("#env-reason")).to_be_visible()
  expect(page.locator("#env-reason")).to_have_text(re.compile(r"Expiring since Nov 2[67], 2026, \d\d:\d\d.*: the vcluster is being removed\.$"))


def test_an_expired_environment_with_nothing_delivered_says_so_in_the_past(portal_page):
  opened, expect = portal_page
  page = detail(opened, PHONE, expired(workloads=False))
  expect(page.locator("#wl-fold")).to_contain_text("nothing was delivered")
  page.locator("#wl-fold").click()
  expect(page.locator("#wl-empty")).to_have_text("Nothing was delivered here.")


def test_the_detail_speaks_portuguese(portal_page):
  opened, expect = portal_page
  page = detail(opened, PHONE, expired(), locale="pt-BR")
  expect(page.locator("#env-back")).to_have_text("‹ Todos os ambientes")
  expect(page.locator("#env-expiry")).to_have_text(re.compile(r"^Expirou em .*, com seus workloads\.$"))
  expect(page.locator("#env-facts dt")).to_have_text(["Terminou", "Nereid", "Kubernetes", "Atendeu"])
  expect(page.locator("#wl-title")).to_have_text("Workloads que rodou · 4")
  expect(page.locator("#env-serves-title")).to_have_text("Atendeu · 6 Projects")
  page.evaluate("() => { window.location.hash = '#/environments/staging'; }")
  expect(page.locator("#env-name")).to_have_text("staging")
  expect(page.locator("#env-health .nk-tile-label")).to_have_text(["Nodes", "Pendentes", "CPU", "Memória"])
  expect(page.locator("#env-one .nk-item-own button").first).to_have_text("Editar")
