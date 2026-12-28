"""Environments' actions in the portal (#3200, for #3154, the rule of #3153), in the real portal (index.html, app.js,
actions.js, expiry.js, kit.css) on a stand-in API: the FAB offers New environment and Apply a file; the item's header has
its command bar, with its actions and Copy kubeconfig, and each row's menu is Edit and Delete (#3586); Delete asks first (typing the name when Workloads go with it) and sends
DELETE; Edit and Extend expiry show the edited object and send it (PUT), the expiry counted from the creation; with
nothing chosen the pane shows its counts, each a tap on its chip; with no Environments the list says what one is.
Skips when there is no browser."""
import datetime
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
split = load("portal_split", HERE / "test_portal_split_browser.py")
portal_page = navigation.portal_page

ENV = "/v1/environment/environments"
TEN_HOURS_AGO = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=10)).strftime("%Y-%m-%dT%H:%M:%SZ")


def answered(item):
  """The API's answer to a GET of one Environment: the object and who may deploy into it, null without the reefs that say it."""
  return 200, {"object": item, "deployers": None}


def writable(base=None):
  """The desktop's Environments, staging created ten hours ago with 12h to live, and the writes answered."""
  found = navigation.desktop_api(base)
  items = []
  for each in found[ENV][1]["items"]:
    if each["metadata"]["name"] == "staging":
      each = {**each, "metadata": {**each["metadata"], "creationTimestamp": TEN_HOURS_AGO}, "spec": {**each["spec"], "expires": "12h"}}
    items.append(each)
  writes = {f"{method} {ENV}/{name}": (200, {"result": "configured" if method == "PUT" else "deleted"})
            for method in ("PUT", "DELETE") for name in ("shop-dev", "staging", "billing-dev", "core-1")}
  # GET one, read again before a PUT (#3200): the spec as it is now.
  ones = {f"{ENV}/{each['metadata']['name']}": answered(each) for each in items}
  return {**found, ENV: (200, {"items": items}), **ones, **writes}


def opened_on(opened, width=1440, height=900, api=None, scheme="dark"):
  page = split.split(opened, width, height=height, api=api or writable())
  return page


def menu_labels(page):
  page.locator(".nk-menu .nk-menu-item").first.wait_for()
  return page.locator(".nk-menu .nk-menu-item").all_text_contents()


def row_menu(page, name):
  """A row's actions as the menu a long press, a right click or Shift+F10 opens (#3586; the gestures themselves are
  test_portal_environments_list_browser.py's)."""
  page.locator(f'#env-rows a[href="#/environments/{name}"]').click(button="right")


def item_act(page, expect, name, label):
  """An action of the item's command bar (#3800, #3586), once it is the one open."""
  page.locator(f'#env-rows a[href="#/environments/{name}"]').click()
  expect(page.locator("#env-name")).to_have_text(name)
  page.locator("#env-one .nk-item-own > [data-act]", has_text=label).click()


def picked(page, label):
  page.locator(".nk-menu .nk-menu-item", has_text=label).click()


def snack(page):
  return page.locator(".nk-snack")


def told(page, expect):
  """A snackbar on the list: Apply a file copies its command."""
  page.context.grant_permissions(["clipboard-read", "clipboard-write"])
  page.locator("#shell-fab").click()
  page.locator("#shell-fab-items .nk-fab-menu-item", has_text="Apply a file").click()
  page.locator('.nk-sheet [data-act="ok"]').click()
  expect(snack(page)).to_contain_text("Command copied")


def behind(page, expect, sheet, act):
  """What a sheet's Show button (yaml or cli) opens, read as text, its modal closed again: the sheet draws neither (#3409)."""
  expect(sheet.locator("pre")).to_have_count(0)
  sheet.locator(f'[data-act="{act}"]').click()
  shown = page.locator(".nk-cli .nk-term pre")
  shown.wait_for()
  text = shown.text_content()
  page.keyboard.press("Escape")
  expect(page.locator(".nk-cli")).to_have_count(0)
  return text


def test_the_fab_offers_new_environment_and_apply_a_file(portal_page):
  opened, expect = portal_page
  page = opened_on(opened)
  zone = page.locator("#shell-fab-zone")
  expect(zone).to_be_visible()
  expect(page.locator("#shell-fab-items .nk-fab-menu-item")).to_have_text(["New environment", "Apply a file"])


def test_the_item_s_menu_and_the_shorter_one_of_each_row(portal_page):
  opened, expect = portal_page
  page = opened_on(opened)
  expect(page.locator("#env-name")).to_have_text("shop-dev")
  # The item's are in its command bar (#3800, #3586), with Copy kubeconfig.
  bar = page.locator("#env-one .nk-item-own > [data-act]")
  expect(bar).to_have_text(["Edit", "Extend expiry", "Events", "Copy kubeconfig", "Delete", "Command"])
  row_menu(page, "staging")
  # #3586: a row offers what its swipe does; Extend expiry and Events are the item's own.
  assert menu_labels(page) == ["Edit", "Delete"]
  expect(page.locator(".nk-menu .nk-menu-item[data-danger]")).to_have_text("Delete")


def test_delete_with_workloads_asks_to_type_the_name_then_sends_delete(portal_page):
  opened, expect = portal_page
  page = opened_on(opened)
  split.act(page, "delete")
  dialog = page.locator(".nk-dialog")
  expect(dialog.locator(".nk-dialog-title")).to_have_text("Delete shop-dev?")
  expect(dialog).to_contain_text("The vcluster cluster and its 4 workloads go away, and its kubeconfig stops working.")
  dialog.locator('[data-act="cli"]').click()
  expect(page.locator(".nk-cli .nk-term pre")).to_have_text("$ nereus environment delete shop-dev")
  page.keyboard.press("Escape")
  expect(page.locator(".nk-cli")).to_have_count(0)
  ok = dialog.locator('[data-act="ok"]')
  expect(ok).to_be_disabled()
  dialog.locator('input[data-act="name"]').fill("shop-dev")
  ok.click()
  expect(page.locator(".nk-outcome-said")).to_have_text("shop-dev deleted")
  assert f"DELETE {ENV}/shop-dev" in page.stand.asked


def test_delete_with_no_workloads_asks_without_the_name_and_cancel_sends_nothing(portal_page):
  opened, expect = portal_page
  page = opened_on(opened)
  row_menu(page, "billing-dev")
  picked(page, "Delete")
  dialog = page.locator(".nk-dialog")
  expect(dialog.locator('input[data-act="name"]')).to_have_count(0)
  dialog.locator('[data-act="cancel"]').click()
  expect(dialog).to_have_count(0)
  assert not [each for each in page.stand.asked if each.startswith("DELETE")]
  row_menu(page, "billing-dev")
  picked(page, "Delete")
  page.locator('.nk-dialog [data-act="ok"]').click()
  expect(page.locator(".nk-outcome-said")).to_have_text("billing-dev deleted")
  assert f"DELETE {ENV}/billing-dev" in page.stand.asked


def test_edit_shows_the_edited_object_and_sends_it(portal_page):
  opened, expect = portal_page
  page = opened_on(opened)
  page.locator('#env-rows a[href="#/environments/staging"]').click()
  expect(page.locator("#env-name")).to_have_text("staging")
  split.act(page, "edit")
  sheet = page.locator(".nk-sheet")
  expect(sheet.locator(".nk-sheet-title")).to_have_text("Edit staging")
  expect(sheet.locator('[name="name"]')).to_have_attribute("readonly", "")
  assert behind(page, expect, sheet, "cli") == "$ nereus environment apply \\\n    --from-file staging.yaml"
  # The Projects are the Serves card of New environment (#3296), never a text box: it starts on the Project it serves.
  # Choosing others in the context panel: test_portal_environment_edit_browser.py.
  expect(sheet.locator('[name="project"]')).to_have_count(0)
  expect(sheet.locator(".env-srv-row .env-srv-path")).to_have_text(["shop"])
  assert "    name: shop\n" in behind(page, expect, sheet, "yaml")
  sheet.locator('[data-act="ok"]').click()
  expect(page.locator(".nk-outcome-said")).to_have_text("staging saved")
  sent = [body for key, body in page.stand.bodies if key == f"PUT {ENV}/staging"]
  assert sent[-1]["spec"]["owner"] == {"kind": "Project", "name": "shop"}
  assert sent[-1]["spec"]["expires"] == "12h"


def test_extend_expiry_counts_the_value_from_the_creation(portal_page):
  opened, expect = portal_page
  page = opened_on(opened)
  # The page's clock fixed at exactly ten hours after the creation: what the sheet counts never depends on how long the
  # run took (batch 16 saw 843m on a loaded machine).
  created = datetime.datetime.strptime(TEN_HOURS_AGO, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=datetime.timezone.utc)
  page.clock.set_fixed_time(created + datetime.timedelta(hours=10))
  item_act(page, expect, "staging", "Extend expiry")
  sheet = page.locator(".nk-sheet")
  expires = sheet.locator('[name="expires"]')
  expect(expires).to_be_focused()
  # The chips are New environment's (#3413), with Custom pressed for a value none of them says.
  expect(sheet.locator(".nk-expiry-presets [data-expiry]")).to_have_text(["1h", "4h", "1d", "7d", "Never", "Custom"])
  expect(sheet.locator('[data-expiry="custom"]')).to_have_attribute("aria-pressed", "true")
  # The row wraps flush with the field, as in the portal's other chip rows (#3438): no kit padding, no sideways scroll.
  presets = sheet.locator(".nk-expiry-presets")
  page.wait_for_function("(row) => { const style = getComputedStyle(row); return style.paddingLeft === '0px' && style.overflowX === 'visible'; }", arg=presets.element_handle())
  # It starts on the end its Nereid wrote: two hours from now (created ten hours ago with 12h).
  expect(sheet.locator(".nk-expiry-read")).to_contain_text("in 2 hours")
  expires.fill("4h")
  # Created ten hours ago: four hours from now is 14h from its creation.
  expect(sheet.locator(".nk-expiry-read")).to_contain_text("in 4 hours")
  expect(sheet.locator(".nk-expiry-read code")).to_have_text("--expires 14h")
  expect(sheet.locator('[data-expiry="4h"]')).to_have_attribute("aria-pressed", "true")
  # Custom, tapped, is the one chip pressed, as in New environment, and keeps the text to type over.
  sheet.locator('[data-expiry="custom"]').click()
  expect(sheet.locator('[data-expiry="custom"]')).to_have_attribute("aria-pressed", "true")
  expect(sheet.locator('[data-expiry="4h"]')).to_have_attribute("aria-pressed", "false")
  expect(expires).to_be_focused()
  expect(expires).to_have_value("4h")
  assert "  expires: 14h\n" in behind(page, expect, sheet, "yaml")
  sheet.locator('[data-expiry="never"]').click()
  expect(sheet.locator(".nk-expiry-read")).to_contain_text("Never expires")
  expires.fill("10")
  sheet.locator(".nk-expiry-read [data-fix]").click()
  expect(expires).to_have_value("10h")
  sheet.locator('[data-act="ok"]').click()
  expect(page.locator(".nk-outcome-said")).to_have_text("staging saved")
  sent = [body for key, body in page.stand.bodies if key == f"PUT {ENV}/staging"]
  assert sent[-1]["spec"]["expires"] == "20h"


def test_an_edit_of_an_environment_with_no_expiry_presses_never_and_sends_none(portal_page):
  opened, expect = portal_page
  api = writable()
  bare = lambda each: {**each, "spec": {key: value for key, value in each["spec"].items() if key != "expires"},
                       "status": {key: value for key, value in (each.get("status") or {}).items() if key != "expiresAt"}}
  items = [bare(each) if each["metadata"]["name"] == "staging" else each for each in api[ENV][1]["items"]]
  api = {**api, ENV: (200, {"items": items}), f"{ENV}/staging": answered(next(each for each in items if each["metadata"]["name"] == "staging"))}
  page = opened_on(opened, api=api)
  page.goto(page.url.split("#")[0] + "#/environments/staging")
  expect(page.locator("#env-name")).to_have_text("staging")
  split.act(page, "edit")
  sheet = page.locator(".nk-sheet")
  expect(sheet.locator('[data-expiry="never"]')).to_have_attribute("aria-pressed", "true")
  expect(sheet.locator('[aria-pressed="true"]')).to_have_count(1)
  sheet.locator('[data-act="ok"]').click()
  expect(page.locator(".nk-outcome-said")).to_have_text("staging saved")
  sent = [body for key, body in page.stand.bodies if key == f"PUT {ENV}/staging"]
  assert "expires" not in sent[-1]["spec"]


def test_nothing_chosen_shows_the_counts_and_a_tap_applies_its_chip(portal_page):
  opened, expect = portal_page
  page = opened_on(opened)
  page.locator("#env-close").click()
  nothing = page.locator("#env-nothing")
  expect(nothing.locator("h2")).to_have_text("Pick an environment")
  expect(nothing).to_contain_text("Hold a row, or point at it, to edit or delete it without opening it.")
  expect(page.locator("#env-nothing-tiles .nk-tile-label")).to_have_text(["Ready", "Attention", "Newer version", "Expired"])
  expect(page.locator("#env-one .nk-item-bar")).to_be_hidden()
  page.locator('#env-nothing-tiles button[data-filter="attention"]').click()
  expect(page.locator('#env-chips [data-filter="attention"]')).to_have_attribute("aria-pressed", "true")


def test_copy_kubeconfig_copies_the_command(portal_page):
  opened, expect = portal_page
  page = opened_on(opened)
  page.context.grant_permissions(["clipboard-read", "clipboard-write"])
  split.act(page, "kubeconfig")
  expect(snack(page)).to_contain_text("Command copied")
  assert page.evaluate("navigator.clipboard.readText()") == "nereus environment credentials shop-dev"


def test_apply_a_file_copies_its_command(portal_page):
  opened, expect = portal_page
  page = opened_on(opened)
  page.context.grant_permissions(["clipboard-read", "clipboard-write"])
  page.locator("#shell-fab").click()
  page.locator("#shell-fab-items .nk-fab-menu-item", has_text="Apply a file").click()
  sheet = page.locator(".nk-sheet")
  assert behind(page, expect, sheet, "cli") == "$ nereus environment apply \\\n    --from-file environment.yaml"
  sheet.locator('[data-act="ok"]').click()
  expect(snack(page)).to_contain_text("Command copied")
  assert page.evaluate("navigator.clipboard.readText()") == "nereus environment apply \\\n    --from-file environment.yaml"


@pytest.mark.parametrize("scheme", ["dark", "light"])
def test_a_phone_reaches_the_row_s_menu(portal_page, scheme):
  opened, expect = portal_page
  page = navigation.environments(navigation.home(opened([], width=390, height=844, scheme=scheme, api=writable())))
  navigation.shot(page, f"environments-actions-phone-{scheme}")
  row_menu(page, "staging")
  assert menu_labels(page) == ["Edit", "Delete"]
  box = page.locator(".nk-menu").bounding_box()
  assert box["x"] >= 0 and box["x"] + box["width"] <= 390


def test_a_phone_s_snackbar_keeps_its_text_on_one_line(portal_page):
  """#3243: on Environments the snackbar lands in the document, under app.css's full-width button; its close keeps its own
  size, so "Command copied" reads on one line instead of one letter per line."""
  opened, expect = portal_page
  page = navigation.environments(navigation.home(opened([], width=390, height=844, api=writable())))
  told(page, expect)
  bar = snack(page).bounding_box()
  close = snack(page).locator(".nk-snack-close").bounding_box()
  assert bar["height"] <= 56, bar
  assert close["width"] <= 48, close


def test_no_environments_says_what_one_is_and_points_at_the_fab(portal_page):
  opened, expect = portal_page
  api = {**writable(), ENV: (200, {"items": []}), "/v1/environment/workloads": (200, {"items": []})}
  page = navigation.home(opened([], width=1440, height=900, api=api))
  navigation.through_the_menu(page, "environments")
  empty = page.locator("#env-empty")
  expect(empty).to_be_visible()
  expect(empty.locator("h2")).to_have_text("No environments yet")
  expect(empty).to_contain_text("Create the first with the button at the bottom right")
  expect(empty.locator("button")).to_have_count(0)
  expect(page.locator("#shell-fab-zone")).to_be_visible()


# Found by the Fable review of #3200.
def test_tab_reaches_save_past_the_expiry_field_s_help(portal_page):
  opened, expect = portal_page
  page = opened_on(opened)
  item_act(page, expect, "staging", "Extend expiry")
  sheet = page.locator(".nk-sheet")
  expect(sheet.locator('[name="expires"]')).to_be_focused()
  reached = set()
  for _ in range(30):
    page.keyboard.press("Tab")
    reached.add(page.evaluate("document.activeElement && (document.activeElement.dataset.act || document.activeElement.tagName)"))
  assert {"SUMMARY", "ok", "cancel"} <= reached


def test_an_edit_of_an_environment_that_expires_meanwhile_saves_its_project_with_the_expiry_untouched(portal_page):
  """An expired one has no Edit (#3586): the one left is a menu opened while it was live."""
  opened, expect = portal_page
  now = datetime.datetime.now(datetime.timezone.utc)
  gone = (now + datetime.timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
  api = writable()
  items = [{**each, "spec": {**each["spec"], "expires": "2h"}, "status": {**each["status"], "expiresAt": gone}} if each["metadata"]["name"] == "staging" else each
           for each in api[ENV][1]["items"]]
  api = {**api, ENV: (200, {"items": items}), f"{ENV}/staging": answered(next(each for each in items if each["metadata"]["name"] == "staging"))}
  page = opened_on(opened, api=api)
  page.goto(page.url.split("#")[0] + "#/environments/staging")
  expect(page.locator("#env-name")).to_have_text("staging")
  row_menu(page, "staging")
  assert menu_labels(page)[0] == "Edit"
  page.clock.set_fixed_time(now + datetime.timedelta(hours=2))
  picked(page, "Edit")
  sheet = page.locator(".nk-sheet")
  expect(sheet.locator(".nk-expiry-read")).to_contain_text("passed")
  sheet.locator('[data-act="ok"]').click()
  expect(page.locator(".nk-outcome-said")).to_have_text("staging saved")
  sent = [body for key, body in page.stand.bodies if key == f"PUT {ENV}/staging"]
  assert sent[-1]["spec"] == {"owner": {"kind": "Project", "name": "shop"}, "expires": "2h"}


def fab_box(page):
  return page.locator("#shell-fab").bounding_box()


def test_a_phone_shows_no_fab_over_an_environment_open_alone_and_create_once_back(portal_page):
  """#3253: Create belongs to the list; an Environment open on one pane takes the screen, where it does nothing, so no FAB
  covers its cards. Back on the list, Create is there again."""
  opened, expect = portal_page
  page = navigation.environments(navigation.home(opened([], width=390, height=844, api=writable())))
  expect(page.locator("#shell-fab-zone")).to_be_visible()
  page.locator('#env-rows a[href="#/environments/staging"]').click()
  expect(page.locator("#env-head")).to_be_visible()
  expect(page.locator("#shell-fab-zone")).to_be_hidden()
  page.go_back()
  expect(page.locator("#shell-fab-zone")).to_be_visible()


def test_a_desktop_keeps_create_beside_an_open_environment(portal_page):
  """#3253: beside the list, Create still acts on the list, folded to its plus."""
  opened, expect = portal_page
  page = opened_on(opened)
  page.locator('#env-rows a[href="#/environments/staging"]').click()
  expect(page.locator("#env-head")).to_be_visible()
  expect(page.locator("#shell-fab-zone")).to_be_visible()


def test_a_phone_s_fab_rises_above_the_snackbar(portal_page):
  """#3253, Material 3: a snackbar sits above the FAB, which rises while it shows and comes back once it goes."""
  opened, expect = portal_page
  page = navigation.environments(navigation.home(opened([], width=390, height=844, api=writable())))
  rest = fab_box(page)
  told(page, expect)
  bar = snack(page).bounding_box()
  for _ in range(40):
    risen = fab_box(page)
    if risen["y"] + risen["height"] <= bar["y"]:
      break
    page.wait_for_timeout(25)
  assert risen["y"] + risen["height"] <= bar["y"], (risen, bar)
  snack(page).locator(".nk-snack-close").click()
  for _ in range(40):
    back = fab_box(page)
    if abs(back["y"] - rest["y"]) < 1:
      break
    page.wait_for_timeout(25)
  assert abs(back["y"] - rest["y"]) < 1, (back, rest)


def test_a_phone_s_fab_that_comes_back_under_a_snackbar_rises_above_it(portal_page):
  """#3253: a snackbar shown over an Environment open alone, then back to the list, where the FAB comes back while the
  snackbar still shows: it rises above it there too, never under it for the snackbar's 5 s."""
  opened, expect = portal_page
  page = navigation.environments(navigation.home(opened([], width=390, height=844, api=writable())))
  page.context.grant_permissions(["clipboard-read", "clipboard-write"])
  page.locator('#env-rows a[href="#/environments/staging"]').click()
  expect(page.locator("#env-head")).to_be_visible()
  expect(page.locator("#shell-fab-zone")).to_be_hidden()
  split.act(page, "kubeconfig")
  expect(snack(page)).to_contain_text("Command copied")
  bar = snack(page).bounding_box()
  page.go_back()
  expect(page.locator("#shell-fab-zone")).to_be_visible()
  for _ in range(40):
    risen = fab_box(page)
    if risen["y"] + risen["height"] <= bar["y"]:
      break
    page.wait_for_timeout(25)
  assert risen["y"] + risen["height"] <= bar["y"], (risen, bar)


def test_an_expired_environment_s_detail_speaks_of_the_past(portal_page):
  """#3532: no "Expires in 0m" line, no raw ISO timestamp in the reason, and the Expires fact says how long ago."""
  opened, expect = portal_page
  gone = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
  message = f"Expired at {gone}: its vcluster and namespace were removed."
  api = writable()
  items = [{**each, "spec": {**each["spec"], "expires": "2h"},
            "status": {**each["status"], "phase": "Expired", "expiresAt": gone,
                       "conditions": [{"type": "Ready", "status": "False", "reason": "Expired", "message": message}]}}
           if each["metadata"]["name"] == "staging" else each for each in api[ENV][1]["items"]]
  api = {**api, ENV: (200, {"items": items}), f"{ENV}/staging": answered(next(each for each in items if each["metadata"]["name"] == "staging"))}
  page = opened_on(opened, api=api)
  page.goto(page.url.split("#")[0] + "#/environments/staging")
  expect(page.locator("#env-name")).to_have_text("staging")
  # One sentence says it (#3586), in place of the Nereid's own; the rest of the past is test_portal_environment_detail_browser.py's.
  expect(page.locator("#env-reason")).to_be_hidden()
  expect(page.locator("#env-expiry")).to_contain_text("with its workloads")
  expect(page.locator("#env-expiry")).not_to_contain_text(re.compile(r"Expires|\d{4}-\d\d-\d\dT"))
  expect(page.locator("#env-facts")).to_contain_text("1h ago")
