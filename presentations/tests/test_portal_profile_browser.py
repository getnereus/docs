"""Your profile (#2952, the journey #2942) in the real portal (index.html, app.js, profile.js, split.js, kit.css) with the webpush
Reef's real Devices tab (controllers/webpush/ui/device-list.js) on a stand-in API: the More card opens Devices, a tab of the profile
placed there by the Reef's contract, never a destination; every device a row of the kit's Split, this one first; the chosen one
is the item, this one with its switches and Sign out, another with Send a test and Remove. Skips when there is no browser."""
import pathlib
import re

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

WEBPUSH = HERE.parents[2] / "controllers" / "webpush" / "ui"
PATH = "/v1/notifications/subscriptions"


def subscription(name, agent, last=None, gone=False):
  status = {"phase": "Failed", "conditions": [{"type": "Ready", "status": "False", "reason": "EndpointGone", "lastTransitionTime": "2026-12-01T09:00:00Z"}]} if gone \
    else {"phase": "Active", **({"lastDelivered": last} if last else {})}
  return {"metadata": {"name": name, "creationTimestamp": "2026-11-20T10:00:00Z"}, "spec": {"agent": agent}, "status": status}


SUBSCRIPTIONS = [
  subscription("s-3f9a1c", "Chrome on Android", last="2026-12-01T10:00:00Z"),
  subscription("s-07b2de", "Firefox on Linux", last="2026-12-02T10:00:00Z"),
  subscription("s-aa0001", "Safari on iOS", gone=True),
]
API = {
  PATH: (200, {"items": SUBSCRIPTIONS}),
  f"DELETE {PATH}/s-3f9a1c": (200, {}),
  f"POST {PATH}/s-3f9a1c/test": (201, {"object": {"metadata": {"name": "test-1"}}}),
  "/v1/notifications/notifications/test-1": (200, {"object": {"metadata": {"name": "test-1"}, "status": {"deliveries": [{"subscription": "s-3f9a1c", "state": "Delivered"}]}}}),
}


# A destination beside it, so the menu is complete when the stand opens the portal.
APPROVALS = {"reef": "authorization", "tab": "Approvals", "element": "nereus-approvals", "module": "approvals.js", "icon": "shield"}


def devices_tab(monkeypatch):
  """The webpush Reef's real Devices tab: its module as the stand's source, the files it imports served beside it."""
  files = navigation.portal.files()
  monkeypatch.setattr(navigation.portal, "files", lambda: {**files, **{f"/reefs/webpush/ui/{path.name}": path for path in WEBPUSH.iterdir() if path.suffix in (".js", ".css")}})
  return {"reef": "webpush", "tab": "Devices", "element": "nereus-device-list", "module": "device-list.js", "icon": "devices", "place": "profile",
          "source": (WEBPUSH / "device-list.js").read_text()}


def profile(opened, monkeypatch, width=1440, height=900, locale="en-US", hash="#/profile/devices", api=None):
  page = opened([devices_tab(monkeypatch), APPROVALS], width=width, height=height, locale=locale, api=API if api is None else api)
  page.evaluate(f"location.hash = {hash!r}")
  if hash.startswith("#/profile/devices"):
    page.locator("#profile nereus-device-list .nk-pane-row").first.wait_for()
  else:
    page.locator("#profile-you").wait_for()
  return page


def screen(page):
  return page.locator("#profile nereus-device-list")


def test_the_more_card_opens_the_devices_tab_on_the_split_with_this_device_first(portal_page, monkeypatch):
  opened, expect = portal_page
  page = profile(opened, monkeypatch, hash="#/profile")
  expect(page.locator("#reef-tabs [data-own]")).to_have_text(["Profile", "Devices", "Machines"])
  expect(page.locator("#profile-devices .nk-setting-label")).to_have_text("Devices")
  page.locator('#profile-devices [data-open="devices"]').click()
  screen(page).locator(".nk-pane-row").first.wait_for()
  assert navigation.at_hash(page) == "#/profile/devices"
  expect(page.locator('#reef-tabs [data-own="devices"]')).to_have_attribute("aria-selected", "true")
  expect(page.locator("#profile-cards")).to_be_hidden()
  devices = screen(page)
  expect(devices).to_have_attribute("data-frame", "split")
  # The portal answers this device (no push key on the stand: it holds no Subscription), then the others by their last push.
  expect(devices.locator(".nk-pane-row-name")).to_have_text(["This device", "Firefox on Linux", "Chrome on Android", "Safari on iOS"])
  expect(devices.locator(".nk-group-title")).to_have_text(["This device · 1", "Other devices · 3"])
  expect(devices.locator(".nk-pane-row .nk-item-state")).to_have_text(["Push off", "Push on", "Push on", "Stopped"])
  expect(devices.locator("#summary-title")).to_have_text("4 devices")
  expect(devices.locator("#summary-line")).to_have_text("2 receive push")
  expect(devices.locator("#chips .nk-chip")).to_have_text([re.compile("^All\\s*4$"), re.compile("^Push on\\s*2$"), re.compile("^Stopped\\s*1$")])
  # Side by side the first is chosen: this device, with its switches and Sign out; the path names it.
  expect(devices.locator('.nk-pane-row[aria-current="true"] .nk-pane-row-name')).to_have_text("This device")
  expect(page.locator("#app-title")).to_have_text("This device")
  expect(page.locator("#app-subtitle")).to_have_text("Your profile")
  expect(devices.locator('.nk-item-own [data-action="sign-out"]')).to_have_text("Sign out")
  expect(devices.locator('#body .nk-switch[data-action="toggle"]')).to_be_disabled()
  expect(devices.locator('#body .nk-switch[data-action="count"]')).to_be_visible()
  expect(page.locator("#shell-live")).to_be_visible()
  # Never a destination of the menu, never a tab of Settings.
  expect(page.locator('#tabs [data-tab="webpush"]')).to_have_count(0)
  devices.locator("#find").fill("android")
  expect(devices.locator(".nk-pane-row-name")).to_have_text(["Chrome on Android"])


def test_another_device_takes_a_test_and_is_removed_after_a_second_tap(portal_page, monkeypatch):
  opened, expect = portal_page
  page = profile(opened, monkeypatch)
  devices = screen(page)
  devices.locator('[data-pick="s-3f9a1c"]').click()
  expect(devices.locator("#name")).to_have_text("Chrome on Android")
  expect(devices.locator("#facts dd").first).to_have_text("Phone")
  expect(devices.locator('.nk-item-own [data-action="sign-out"]')).to_have_count(0)
  devices.locator('.nk-item-own [data-action="test"]').click()
  expect(devices.locator("#body .nk-notice")).to_have_text("Sent. Look at your lock screen.", timeout=10000)
  devices.locator('.nk-item-own [data-action="remove"]').click()
  expect(devices.locator('.nk-item-own [data-action="remove"]')).to_have_text("Remove it")
  devices.locator('.nk-item-own [data-action="remove"]').click()
  expect(devices.locator('[data-pick="s-3f9a1c"]')).to_have_count(0)
  assert f"POST {PATH}/s-3f9a1c/test" in page.stand.asked and f"DELETE {PATH}/s-3f9a1c" in page.stand.asked
  # A stopped device takes no test; Remove stays.
  devices.locator('[data-pick="s-aa0001"]').click()
  expect(devices.locator('.nk-item-own [data-action="test"]')).to_have_count(0)
  expect(devices.locator('.nk-item-own [data-action="remove"]')).to_be_visible()


def test_a_device_is_removed_from_more_too_when_the_bar_has_no_room(portal_page, monkeypatch):
  opened, expect = portal_page
  page = profile(opened, monkeypatch)
  devices = screen(page)
  devices.locator('[data-pick="s-3f9a1c"]').click()
  expect(devices.locator("#name")).to_have_text("Chrome on Android")
  devices.locator(".nk-item-bar").evaluate("(bar) => { bar.style.maxWidth = '210px'; }")
  remove = devices.locator('.nk-item-own [data-action="remove"]')
  expect(remove).to_have_attribute("data-away", "")
  more, picked = devices.locator(".nk-item-more"), devices.locator('.nk-menu-item[data-id="remove"]')
  more.click()
  expect(picked).to_have_text("Remove")
  picked.click()
  expect(remove).to_have_text("Remove it")
  more.click()
  expect(picked).to_have_text("Remove it")
  picked.click()
  expect(devices.locator('[data-pick="s-3f9a1c"]')).to_have_count(0)
  assert f"DELETE {PATH}/s-3f9a1c" in page.stand.asked


def test_sign_out_on_this_device_s_item_signs_the_person_out(portal_page, monkeypatch):
  opened, expect = portal_page
  page = profile(opened, monkeypatch)
  # The stand's sign-in library has no sign-out: give it one that says it ran.
  page.evaluate("window.oidc.UserManager.prototype.signoutRedirect = function () { document.body.dataset.signedOut = 'yes'; return Promise.resolve(); }")
  # The step Back keeps in the tab (#3513) leaves with the person.
  page.evaluate("window.sessionStorage.setItem('nereus.back', '{}')")
  screen(page).locator('.nk-item-own [data-action="sign-out"]').click()
  expect(page.locator("body")).to_have_attribute("data-signed-out", "yes")
  page.wait_for_function("() => window.sessionStorage.getItem('nereus.back') === null")


def test_a_phone_shows_one_pane_a_tap_opens_the_device_and_the_back_arrow_returns(portal_page, monkeypatch):
  opened, expect = portal_page
  page = profile(opened, monkeypatch, width=390, height=844)
  devices = screen(page)
  expect(devices.locator("#frame")).to_have_attribute("data-panes", "one")
  expect(devices.locator('.nk-pane-row[aria-current="true"]')).to_have_count(0)
  devices.locator('[data-pick="s-07b2de"]').click()
  expect(devices.locator("#name")).to_have_text("Firefox on Linux")
  expect(page.locator("#app-back")).to_be_visible()
  page.locator("#app-back").click()
  expect(devices.locator("#list")).to_be_visible()
  expect(devices.locator('.nk-pane-row[aria-current="true"]')).to_have_count(0)


def test_the_devices_tab_speaks_portuguese(portal_page, monkeypatch):
  opened, expect = portal_page
  page = profile(opened, monkeypatch, locale="pt-BR")
  devices = screen(page)
  expect(page.locator("#reef-tabs [data-own]")).to_have_text(["Perfil", "Dispositivos", "Máquinas"])
  expect(devices.locator(".nk-group-title")).to_have_text(["Este dispositivo · 1", "Outros dispositivos · 3"])
  expect(devices.locator('.nk-item-own [data-action="sign-out"]')).to_have_text("Sair")


# The browser's install prompt (#2894), stood in for: a beforeinstallprompt whose prompt() counts its calls and whose userChoice
# settles when the test chooses; it answers whether the page kept it (preventDefault).
INSTALL_PROMPT = """() => {
  const event = new Event("beforeinstallprompt", { cancelable: true });
  window.__prompted = 0;
  event.prompt = () => { window.__prompted += 1; return Promise.resolve(); };
  event.userChoice = new Promise((resolve) => { window.__choose = (outcome) => resolve({ outcome, platform: "web" }); });
  window.dispatchEvent(event);
  return event.defaultPrevented;
}"""


def test_install_the_portal_shows_only_with_a_kept_prompt_prompts_on_click_and_hides_after_the_choice(portal_page, monkeypatch):
  """#2894: no Install the portal until the browser offers it; its event kept (no banner, no prompt of its own), the profile's
  This session offers it; a click calls the browser's prompt once, and the line goes once the person has chosen."""
  opened, expect = portal_page
  page = profile(opened, monkeypatch, width=1280, height=800, hash="#/profile")
  expect(page.locator("#profile-session")).to_be_visible()
  expect(page.locator("#profile-install")).to_have_count(0)
  assert page.evaluate(INSTALL_PROMPT) is True
  row = page.locator("#profile-session #profile-install")
  expect(row.locator(".nk-setting-label")).to_have_text("Install the portal")
  assert page.evaluate("window.__prompted") == 0
  row.locator('[data-install]').click()
  assert page.evaluate("window.__prompted") == 1
  # A second click while the browser asks prompts nothing more.
  row.locator('[data-install]').click(force=True)
  assert page.evaluate("window.__prompted") == 1
  page.evaluate("window.__choose('dismissed')")
  expect(page.locator("#profile-install")).to_have_count(0)
  # The Install button that had the keyboard's focus is gone: the focus goes to Sign out, not to the body.
  expect(page.locator("#profile-signout button")).to_be_focused()


def test_a_late_install_offer_keeps_the_focus_where_it_was(portal_page, monkeypatch):
  """#2894: the browser's offer may come while the person is on Sign out or Copy: the card redraws with the Install row, and the
  focus stays on the same control."""
  opened, expect = portal_page
  page = profile(opened, monkeypatch, width=1280, height=800, hash="#/profile")
  expect(page.locator("#profile-session")).to_be_visible()
  page.locator("#profile-signout button").focus()
  assert page.evaluate(INSTALL_PROMPT) is True
  expect(page.locator("#profile-install")).to_have_count(1)
  expect(page.locator("#profile-signout button")).to_be_focused()
  page.locator("#profile-copy").focus()
  page.evaluate("window.dispatchEvent(new Event('appinstalled'))")
  expect(page.locator("#profile-install")).to_have_count(0)
  expect(page.locator("#profile-copy")).to_be_focused()


def test_install_the_portal_goes_once_the_portal_is_installed_and_speaks_portuguese(portal_page, monkeypatch):
  opened, expect = portal_page
  page = profile(opened, monkeypatch, width=1280, height=800, locale="pt-BR", hash="#/profile")
  page.evaluate(INSTALL_PROMPT)
  expect(page.locator("#profile-install .nk-setting-label")).to_have_text("Instalar o portal")
  expect(page.locator('#profile-install [data-install]')).to_have_text("Instalar")
  page.evaluate("window.dispatchEvent(new Event('appinstalled'))")
  expect(page.locator("#profile-install")).to_have_count(0)
  assert page.evaluate("window.__prompted") == 0
