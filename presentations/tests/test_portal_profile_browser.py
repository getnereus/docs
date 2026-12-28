"""Your profile (#2952), a hub since #4373 (the mockup docs/specs/portal-pattern/your-profile.html), in the real portal (index.html, app.js,
profile.js, split.js, kit.css) with the webpush Reef's real screens on a stand-in API: a row per section, each saying where things
stand, never a zero that was not read; the section beside the hub, or in its place on one pane; the browsers and the machines in
Devices and keys, each switch in one place. NEREUS_SHOTS=<folder> keeps pictures. Skips when there is no browser."""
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


WAYS = "/v1/me/sign-ins"
MACHINES = "/v1/core/machines"
GOOGLE = {"provider": "google", "name": "Google", "linked": True, "account": "ana@example.com", "inUse": True}
MICROSOFT = {"provider": "microsoft", "name": "Microsoft", "linked": False, "inUse": False, "link": {"parameters": {"kc_action": "x"}, "answer": {"parameter": "s", "done": "d", "left": "l"}}}
MACHINE = {"metadata": {"name": "ana-laptop"}, "spec": {"publicKey": {"kty": "OKP", "crv": "Ed25519", "kid": "0123456789abcdef"}}, "status": {}}
PREFERENCES = "/v1/notifications/preferences"
ALL = {**API, WAYS: (200, {"items": [GOOGLE, MICROSOFT]}), MACHINES: (200, {"items": [MACHINE]}), PREFERENCES: (200, {"items": [{"spec": {"waiting": True, "decided": True, "ready": False}}]})}
ORGANIZATION = {"kind": "Organization", "id": "o1", "name": "tailwind"}
PERSON = {**navigation.ANA, "username": "ana", "user": "ana", "administrator": True, "organizations": [
  {"id": "o1", "name": "tailwind", "teams": [{"name": "platform", "owner": ORGANIZATION, "positions": ["owner"]}, {"name": "payments", "owner": {"kind": "Project", "id": "p1", "name": "shop"}, "positions": ["member"]}]}]}


def served(monkeypatch):
  """The files the webpush Reef's modules import, served beside them."""
  files = navigation.portal.files()
  monkeypatch.setattr(navigation.portal, "files", lambda: {**files, **{f"/reefs/webpush/ui/{path.name}": path for path in WEBPUSH.iterdir() if path.suffix in (".js", ".css")}})


def devices_tab(monkeypatch):
  """The webpush Reef's real Devices: its module as the stand's source."""
  served(monkeypatch)
  return {"reef": "webpush", "tab": "Devices", "element": "nereus-device-list", "module": "device-list.js", "icon": "devices", "place": "profile",
          "source": (WEBPUSH / "device-list.js").read_text()}


def notifications_tab(monkeypatch):
  """The webpush Reef's real Notifications."""
  served(monkeypatch)
  return {"reef": "webpush", "tab": "Notifications", "element": "nereus-devices", "module": "devices.js", "icon": "notifications", "place": "settings",
          "source": (WEBPUSH / "devices.js").read_text()}


def framed(item):
  """The Reef's screen as a destination of its own: this portal gives it the Split then, as an older one did inside the profile."""
  return {key: value for key, value in item.items() if key != "place"}


def profile(opened, monkeypatch, width=1440, height=900, locale="en-US", hash="#/profile/devices", api=None, person=None, **more):
  page = opened([notifications_tab(monkeypatch), devices_tab(monkeypatch), APPROVALS], width=width, height=height, locale=locale, api=ALL if api is None else api, person=person or PERSON, **more)
  page.evaluate(f"location.hash = {hash!r}")
  if hash.startswith("#/profile/devices"):
    screen(page).locator(".nk-settings .nk-setting-label:not(.nk-skeleton)").first.wait_for()
  else:
    page.locator("#profile-split").wait_for()
  return page


def screen(page):
  return page.locator("#profile nereus-device-list")


def hub(page, section=None):
  return page.locator(f'#profile-rows [data-section="{section}"]' if section else "#profile-rows .nk-pane-row")


def says(page, section):
  return hub(page, section).locator(".nk-pane-row-meta")


def device(page, name):
  return screen(page).locator(".nk-setting").filter(has_text=name)


ROWS = {
  "en-US": ["You", "Sign-in and security", "Access", "Devices and keys", "Notifications", "Preferences"],
  "pt-BR": ["Você", "Entrada e segurança", "Acesso", "Dispositivos e chaves", "Notificações", "Preferências"],
}
SAYS = {
  "en-US": {"you": "Ana Example · ana@example.com", "sign-in": "1 of 2 ways to sign in linked", "access": "Administrator · 1 Organization · 2 teams", "devices": "2 browsers · 1 machine", "notifications": "Not available on this device · 2 of 3 kinds", "preferences": "Auto theme · English"},
  "pt-BR": {"you": "Ana Example · ana@example.com", "sign-in": "1 de 2 formas de entrar vinculadas", "access": "Administrador · 1 Organização · 2 times", "devices": "2 navegadores · 1 máquina", "notifications": "Indisponíveis neste dispositivo · 2 de 3 tipos", "preferences": "Tema automático · Português"},
}


@pytest.mark.parametrize("width, height", [(390, 844), (1440, 900)])
@pytest.mark.parametrize("locale", list(ROWS))
def test_the_hub_has_six_rows_each_saying_where_things_stand(portal_page, monkeypatch, width, height, locale):
  opened, expect = portal_page
  page = profile(opened, monkeypatch, width=width, height=height, locale=locale, hash="#/profile")
  expect(hub(page).locator(".nk-pane-row-name")).to_have_text(ROWS[locale])
  for section, text in SAYS[locale].items():
    expect(says(page, section)).to_have_text(text)
  expect(page.locator("#profile-who")).to_contain_text("Ana Example")
  expect(page.locator("#profile-split")).to_have_attribute("data-panes", "two" if width >= 840 else "one")
  expect(page.locator("#reef-tabs [data-own]")).to_have_count(0)
  if width >= 840:
    # Beside the hub, You is open, and it is the row marked.
    expect(page.locator("#profile-title")).to_have_text(ROWS[locale][0])
    expect(page.locator('#profile-rows [aria-current="true"]')).to_have_attribute("data-section", "you")
  else:
    expect(page.locator("#profile-one")).to_be_hidden()
    expect(page.locator('#profile-rows [aria-current="true"]')).to_have_count(0)
  navigation.shot(page, f"hub-{locale}-{width}")


def test_a_row_says_what_was_not_read_and_no_zero_for_it(portal_page, monkeypatch):
  """Reading, a failed read and none are three things."""
  opened, expect = portal_page
  down = (503, {"error": {"code": "Unavailable", "message": "down"}})
  slow = {**ALL, WAYS: down, MACHINES: down}
  page = profile(opened, monkeypatch, width=390, height=844, hash="#/profile", api=slow, person={**navigation.ANA, "user": "ana", "administrator": True})
  expect(says(page, "sign-in")).to_have_text("Could not be read")
  expect(says(page, "devices")).to_have_text("2 browsers · Machines not read")
  expect(says(page, "access")).to_have_text("Administrator · Organizations not read")
  page.stand.delays[WAYS] = 2
  page.stand.api.update({WAYS: (200, {"items": [GOOGLE]}), MACHINES: (200, {"items": []})})
  page.evaluate("location.hash = '#/status'")
  navigation.through_the_menu(page, "status")
  navigation.open_profile(page)
  expect(says(page, "devices")).to_have_text("2 browsers · No machine")
  expect(says(page, "sign-in")).to_have_text("1 of 1 ways to sign in linked")


def test_a_row_reads_while_its_answer_is_on_the_way(portal_page, monkeypatch):
  opened, expect = portal_page
  # From before the page loads: the ways are read with it, for the menu (#4455).
  slow = {WAYS: 3, PATH: 2}
  page = opened([devices_tab(monkeypatch), APPROVALS], width=390, height=844, api=ALL, person=PERSON, before=lambda page: page.stand.delays.update(slow))
  page.evaluate("location.hash = '#/profile'")
  expect(says(page, "sign-in")).to_have_text("Reading…")
  expect(says(page, "devices")).to_have_text("Reading…")
  expect(says(page, "sign-in")).to_have_text(SAYS["en-US"]["sign-in"])
  expect(says(page, "devices")).to_have_text(SAYS["en-US"]["devices"])


def test_each_row_opens_its_section_beside_the_hub(portal_page, monkeypatch):
  opened, expect = portal_page
  page = profile(opened, monkeypatch, hash="#/profile")
  cards = {"you": ["You", "This instance"], "sign-in": ["Ways to sign in", "This session", "Sign out"], "access": ["Your role", "Organizations and teams", "Groups of the login"], "devices": ["Your machines"]}
  for section, titles in cards.items():
    hub(page, section).click()
    expect(page.locator("#profile-title")).to_have_text(ROWS["en-US"][list(cards).index(section)])
    expect(page.locator("#profile-cards .nk-card-title")).to_have_text(titles)
    expect(hub(page, section)).to_have_attribute("aria-current", "true")
    assert navigation.at_hash(page) == f"#/profile/{section}"
    expect(page.locator("#app-title")).to_have_text(ROWS["en-US"][list(cards).index(section)])
    expect(page.locator("#app-subtitle")).to_have_text("Your profile")
    expect(page.locator("#app-back")).to_be_hidden()
    navigation.shot(page, f"section-{section}-1440")
  hub(page, "access").click()
  expect(page.locator("#profile-places .nk-setting-label")).to_have_text(["tailwind", "platform owner", "payments member"])
  expect(page.locator("#profile-places .nk-setting .nk-setting-line")).to_have_text(["Organization", "Team of tailwind", "Team of shop"])
  expect(page.locator("#profile-chips .nk-chip")).to_have_text(["nereus-admins", "nereus-users"])


# What has the focus, by its id or the section its row opens; None when it is on nothing, or on what is not drawn.
FOCUSED = """() => {
  const at = document.activeElement;
  return at === document.body || !at.getClientRects().length ? null : at.id || at.dataset.section || at.tagName;
}"""


def focused(page, wanted):
  page.wait_for_function(f"(wanted) => ({FOCUSED})() === wanted", arg=wanted)


def test_on_a_phone_a_section_has_one_way_back_and_one_title(portal_page, monkeypatch):
  """The bar's arrow and its title are the only ones: the section's own header is a wide window's."""
  opened, expect = portal_page
  page = profile(opened, monkeypatch, width=390, height=844, hash="#/profile")
  for section, title in zip(["you", "sign-in", "access", "devices", "notifications", "preferences"], ROWS["en-US"]):
    hub(page, section).click()
    expect(page.locator("#profile-hub")).to_be_hidden()
    # For a screen reader too: one heading names the section, one button goes back, and it says where.
    expect(page.get_by_role("heading", name=title, exact=True).and_(page.locator("h1, h2"))).to_have_count(1)
    expect(page.locator("#app-title")).to_have_text(title)
    # The avatar, named the same, opens the profile from every screen: no way back of the section's.
    expect(page.get_by_role("button", name="Your profile").and_(page.locator("#profile button, #app-back"))).to_have_count(1)
    expect(page.locator("#app-back")).to_have_attribute("aria-label", "Your profile")
    expect(page.locator("#profile-head")).to_be_hidden()
    focused(page, "app-back")
    navigation.shot(page, f"section-{section}-390")
    page.locator("#app-back").click()
    expect(page.locator("#profile-hub")).to_be_visible()
    assert navigation.at_hash(page) == "#/profile"
    # Back on the row that opened it.
    focused(page, section)


def test_the_focus_is_never_on_what_is_hidden_as_the_window_grows_and_turns(portal_page, monkeypatch):
  opened, expect = portal_page
  page = profile(opened, monkeypatch, width=390, height=844, hash="#/profile")
  hub(page, "access").click()
  focused(page, "app-back")
  page.set_viewport_size({"width": 1440, "height": 900})
  # Beside the hub there is no arrow: the section's own row has the focus, and the section its title.
  expect(page.locator("#app-back")).to_be_hidden()
  expect(page.locator("#profile-title")).to_be_visible()
  focused(page, "access")
  page.set_viewport_size({"width": 390, "height": 844})
  expect(page.locator("#profile-hub")).to_be_hidden()
  focused(page, "app-back")
  # What is still drawn keeps the focus: a control of the section, across the same turn.
  page.evaluate("location.hash = '#/profile/preferences/clock'")
  page.locator('#profile-cards [data-item="clock"] [aria-pressed="true"]').wait_for()
  page.set_viewport_size({"width": 1440, "height": 900})
  expect(page.locator("#profile-title")).to_be_visible()
  expect(page.locator('#profile-cards [data-item="clock"] [aria-pressed="true"]')).to_be_focused()


def test_back_from_notifications_opened_in_devices_returns_to_devices_then_to_the_hub(portal_page, monkeypatch):
  """NDS NV2: the bar's arrow and the browser's own back walk the same way."""
  opened, expect = portal_page
  page = profile(opened, monkeypatch, width=390, height=844, hash="#/profile")
  hub(page, "devices").click()
  device(page, "This device").locator("a").click()
  expect(page.locator("#app-title")).to_have_text("Notifications")
  assert navigation.at_hash(page) == "#/profile/notifications"
  arrow = page.locator("#app-back")
  expect(arrow).to_have_attribute("aria-label", "Devices and keys")
  focused(page, "app-back")
  arrow.click()
  expect(page.locator("#app-title")).to_have_text("Devices and keys")
  assert navigation.at_hash(page) == "#/profile/devices"
  expect(arrow).to_have_attribute("aria-label", "Your profile")
  focused(page, "app-back")
  arrow.click()
  expect(page.locator("#profile-hub")).to_be_visible()
  assert navigation.at_hash(page) == "#/profile"
  page.go_forward()
  page.go_forward()
  expect(page.locator("#app-title")).to_have_text("Notifications")
  page.go_back()
  expect(page.locator("#app-title")).to_have_text("Devices and keys")
  # From the hub's row, or opened cold, Notifications returns to the hub.
  page.go_back()
  hub(page, "notifications").click()
  expect(arrow).to_have_attribute("aria-label", "Your profile")
  arrow.click()
  expect(page.locator("#profile-hub")).to_be_visible()
  page.evaluate("location.hash = '#/profile/notifications'")
  page.reload()
  expect(page.locator("#app-title")).to_have_text("Notifications")
  arrow.click()
  expect(page.locator("#profile-hub")).to_be_visible()


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_each_row_of_the_hub_ends_in_a_chevron_no_reader_hears(portal_page, monkeypatch, scheme):
  opened, expect = portal_page
  page = profile(opened, monkeypatch, width=390, height=844, hash="#/profile", scheme=scheme)
  marks = page.locator("#profile-rows .nk-pane-row-next")
  expect(marks).to_have_count(6)
  # Drawn in the line's own color, seen in both themes.
  # Read in one step: a redraw between two reads leaves the first icon out of the page, with no style.
  page.wait_for_function("""() => {
    const row = document.querySelector("#profile-rows .nk-pane-row");
    const fill = getComputedStyle(row.querySelector(".nk-pane-row-next svg")).fill;
    return fill !== "" && fill === getComputedStyle(row.querySelector(".nk-pane-row-meta")).color;
  }""", timeout=5000)
  for at in range(6):
    expect(marks.nth(at)).to_have_attribute("aria-hidden", "true")
    row, mark = page.locator("#profile-rows .nk-pane-row").nth(at).bounding_box(), marks.nth(at).bounding_box()
    # At the row's right end, in the middle of its height.
    assert 0 <= row["x"] + row["width"] - (mark["x"] + mark["width"]) <= 12
    assert abs(row["y"] + row["height"] / 2 - (mark["y"] + mark["height"] / 2)) <= 1


def test_a_former_address_opens_the_section_that_holds_what_it_showed(portal_page, monkeypatch):
  opened, expect = portal_page
  page = profile(opened, monkeypatch, width=390, height=844, hash="#/profile/profile")
  expect(page.locator("#profile-hub")).to_be_visible()
  page.evaluate("location.hash = '#/profile/machines'")
  expect(page.locator("#app-title")).to_have_text("Devices and keys")
  expect(page.locator("#profile-machines")).to_be_in_viewport()
  assert navigation.at_hash(page) == "#/profile/devices/machines"
  # A section nobody has leaves the hub.
  page.evaluate("location.hash = '#/profile/nothing'")
  expect(page.locator("#profile-hub")).to_be_visible()


def test_an_address_never_puts_the_focus_on_what_destroys(portal_page, monkeypatch):
  """One Enter after a link: the card has the focus, never its Sign out, Unlink or Delete."""
  opened, expect = portal_page
  page = profile(opened, monkeypatch, hash="#/profile/sign-in/signout")
  expect(page.locator("#profile-signout")).to_be_focused()
  page.evaluate("location.hash = '#/profile/sign-in/sign-ins'")
  expect(page.locator("#profile-sign-ins")).to_be_focused()
  page.evaluate("location.hash = '#/profile/machines'")
  page.locator('#profile-machines [data-machine="ana-laptop"]').wait_for()
  expect(page.locator("#profile-machines")).to_be_focused()


def test_access_says_who_is_no_administrator_and_nothing_of_other_roles(portal_page, monkeypatch):
  """GET /v1/me says only whether the person is an administrator: another role on the instance is not denied."""
  opened, expect = portal_page
  page = profile(opened, monkeypatch, hash="#/profile/access", person={**PERSON, "administrator": False})
  expect(page.locator("#profile-role")).to_have_text("Not an administrator")
  expect(page.locator("#profile-access")).not_to_contain_text("No role")


def test_the_browsers_this_one_first_with_no_switch_of_their_own(portal_page, monkeypatch):
  opened, expect = portal_page
  page = profile(opened, monkeypatch)
  # The portal answers this device (no push key on the stand: it holds no Subscription), then the others by their last push.
  expect(screen(page).locator(".nk-setting-label")).to_have_text(["This device", "Firefox on Linux", "Chrome on Android", "Safari on iOS"])
  expect(screen(page).get_by_role("switch")).to_have_count(0)
  expect(screen(page).locator('[data-action="sign-out"]')).to_have_count(0)
  expect(device(page, "This device").locator("a")).to_have_attribute("href", "#/profile/notifications")
  expect(page.locator("#profile-machines .nk-setting-label")).to_have_text("ana-laptop")
  # Never a destination of the menu.
  expect(page.locator('#tabs [data-tab="webpush"]')).to_have_count(0)


def test_another_browser_takes_a_test_and_is_removed_after_a_second_tap(portal_page, monkeypatch):
  opened, expect = portal_page
  page = profile(opened, monkeypatch, width=390, height=844)
  chrome = device(page, "Chrome on Android")
  chrome.locator('[data-action="test"]').click()
  expect(chrome).to_contain_text("Sent. Look at your lock screen.", timeout=10000)
  chrome.locator('[data-action="remove"]').click()
  expect(chrome.locator('[data-action="remove"]')).to_have_text("Remove it")
  expect(chrome.locator('[data-action="remove"]')).to_be_focused()
  page.stand.api[PATH] = (200, {"items": SUBSCRIPTIONS[1:]})
  chrome.locator('[data-action="remove"]').click()
  expect(chrome).to_have_count(0)
  assert f"POST {PATH}/s-3f9a1c/test" in page.stand.asked and f"DELETE {PATH}/s-3f9a1c" in page.stand.asked
  # A stopped browser takes no test; Remove stays.
  expect(device(page, "Safari on iOS").locator('[data-action="test"]')).to_have_count(0)
  expect(device(page, "Safari on iOS").locator('[data-action="remove"]')).to_be_visible()
  page.locator("#app-back").click()
  expect(says(page, "devices")).to_have_text("1 browser · 1 machine")


def test_browsers_that_cannot_be_read_say_so_and_are_read_again(portal_page, monkeypatch):
  opened, expect = portal_page
  api = {**ALL, PATH: (503, {"error": {"code": "Unavailable", "message": "The devices are away."}})}
  page = opened([devices_tab(monkeypatch), APPROVALS], width=1440, height=900, api=api, person=PERSON)
  page.evaluate("location.hash = '#/profile/devices'")
  expect(screen(page).get_by_role("alert").first).to_be_visible()
  expect(says(page, "devices")).to_have_text("Devices not read · 1 machine")
  page.stand.api[PATH] = ALL[PATH]
  screen(page).locator('[data-action="retry"]').click()
  expect(device(page, "Firefox on Linux")).to_be_visible()
  expect(says(page, "devices")).to_have_text("2 browsers · 1 machine")


def test_sign_out_is_in_sign_in_and_security_and_signs_the_person_out(portal_page, monkeypatch):
  opened, expect = portal_page
  page = profile(opened, monkeypatch, hash="#/profile/sign-in")
  # The stand's sign-in library has no sign-out: give it one that says it ran.
  page.evaluate("() => { window.oidc.UserManager.prototype.signoutRedirect = function () { document.body.dataset.signedOut = 'yes'; return Promise.resolve(); }; }")
  # The step Back keeps in the tab (#3513) leaves with the person.
  page.evaluate("window.sessionStorage.setItem('nereus.back', '{}')")
  # Every device (#4376) is the row beside it, and this one asks nothing.
  expect(page.locator("#profile-leave .nk-setting-label")).to_have_text(["This device", "Every device"])
  expect(page.locator("body")).not_to_have_attribute("data-signed-out", "yes")
  page.locator('#profile-signout [data-action="signout"]').click()
  expect(page.locator("body")).to_have_attribute("data-signed-out", "yes")
  page.wait_for_function("() => window.sessionStorage.getItem('nereus.back') === null")


SESSIONS = "/v1/me/sessions"
COUNTED = (200, {"result": "deleted", "sessions": 4})
NO_SIGN_OUT = (404, {"error": {"code": "NoSignOut", "message": "..."}})
LEFT = (503, {"error": {"code": "SessionsLeft", "message": "..."}})


@pytest.fixture
def everywhere(portal_page, monkeypatch):
  """everywhere(counted, *ends): Sign-in and security open, the dry run answered counted and each write the next of ends, None for an
  answer that never comes; page.sent is what was asked for, in order, the portal's own sign-out among it."""
  opened, expect = portal_page

  def run(counted, *ends, width=1440, height=900, locale="en-US"):
    sent, left = [], list(ends)

    def answer(route):
      dry = route.request.url.endswith("?dryRun=true")
      done = "count" if dry else "end"
      sent.append(done if route.request.method == "DELETE" else f"{route.request.method} {done}")
      found = counted if dry else left.pop(0)
      route.abort() if found is None else route.fulfill(status=found[0], json=found[1])
    page = profile(opened, monkeypatch, width=width, height=height, locale=locale, hash="#/profile/sign-in")
    page.route(re.compile(re.escape(SESSIONS)), answer)
    page.expose_function("told", sent.append)
    page.evaluate("""() => {
      window.oidc.UserManager.prototype.signoutRedirect = () => { window.told('signed out'); return Promise.resolve(); };
    }""")
    page.sent = sent
    return page, expect
  return run


def ask(page, expect):
  page.locator("#profile-signout-all button").click()
  dialog = page.locator(".nk-dialog")
  expect(dialog.locator('[data-act="cancel"]')).to_be_focused()
  return dialog


def red(dialog, expect, title, lines, buttons):
  out = dialog.locator('.nk-outcome[data-kind="failed"]:not([inert])')
  expect(out).to_have_accessible_name(title)
  expect(out.locator("p")).to_have_text(lines)
  expect(out.locator("button")).to_have_text(buttons)
  expect(out).not_to_have_attribute("data-growing", "")
  return out


EVERY = {
  "en-US": ("Every device", "Every browser and the CLI ask you to sign in again", "Sign out all", "Sign out of every device?",
            "4 sessions end. A device already open may go on for a few minutes.", "Signed out everywhere"),
  "pt-BR": ("Todos os dispositivos", "Todos os navegadores e a CLI pedem que você entre de novo", "Sair de todos", "Sair de todos os dispositivos?",
            "4 sessões serão encerradas. Um dispositivo já aberto pode continuar por alguns minutos.", "Você saiu de todos os dispositivos"),
}


@pytest.mark.parametrize("locale", list(EVERY))
def test_every_device_asks_with_the_count_ends_every_session_then_leaves_this_browser(everywhere, locale):
  page, expect = everywhere(COUNTED, COUNTED, width=412, height=640, locale=locale)
  title, line, verb, question, text, done = EVERY[locale]
  row = page.locator("#profile-signout-all")
  expect(row.locator(".nk-setting-label")).to_have_text(title)
  expect(row.locator(".nk-setting-line")).to_have_text(line)
  expect(row.locator("button")).to_have_text(verb)
  dialog = ask(page, expect)
  expect(dialog.locator("h2")).to_have_text(question)
  expect(dialog.locator(".nk-dialog-text")).to_have_text([text])
  # Both buttons in view on a small phone, with nothing to scroll.
  for act in ("cancel", "ok"):
    expect(dialog.locator(f'[data-act="{act}"]')).to_be_in_viewport(ratio=1)
  page.wait_for_function("() => (e => e.scrollHeight <= e.clientHeight)(document.querySelector('.nk-dialog'))")
  navigation.shot(page, f"profile-every-device-asks-{locale}")
  assert page.sent == ["count"]
  dialog.locator('[data-act="ok"]').click()
  expect(dialog.locator('.nk-outcome[data-kind="saved"]')).to_have_accessible_name(done)
  expect(dialog).to_have_count(0)
  page.wait_for_function("() => document.querySelector('.nk-dialog') === null")
  for _ in range(50):
    if "signed out" in page.sent:
      break
    page.wait_for_timeout(100)
  assert page.sent == ["count", "end", "signed out"]


def test_every_device_cancelled_ends_nothing_and_the_focus_goes_back(everywhere):
  page, expect = everywhere(COUNTED)
  ask(page, expect).locator('[data-act="cancel"]').click()
  expect(page.locator("#profile-signout-all button")).to_be_focused()
  assert page.sent == ["count"]


@pytest.mark.parametrize("counted", [(503, {"error": {"code": "Unavailable", "message": "..."}}), None], ids=["refused", "silent"])
def test_every_device_asks_with_no_number_when_the_sessions_were_not_counted(everywhere, counted):
  page, expect = everywhere(counted)
  expect(ask(page, expect).locator(".nk-dialog-text")).to_have_text(["A device already open may go on for a few minutes."])


@pytest.mark.parametrize("answer, why", [(LEFT, "Some of your sessions may still be open."), ((504, {}), "The API failed before it said whether it was done."),
                                         (None, "The API could not be reached: check the connection."), ((200, {}), "The API failed before it said whether it was done.")],
                         ids=["left", "gateway", "silent", "broken"])
def test_an_end_nobody_knows_is_said_and_this_browser_stays_until_it_is_done(everywhere, answer, why):
  page, expect = everywhere(COUNTED, answer, COUNTED)
  dialog = ask(page, expect)
  dialog.locator('[data-act="ok"]').click()
  out = red(dialog, expect, "You may not be signed out everywhere", [why, "Try again in a minute."], ["Try again", "Back"])
  assert page.sent == ["count", "end"]
  navigation.shot(page, "profile-every-device-unknown")
  out.locator('[data-act="again"]').click()
  expect(dialog).to_have_count(0)
  page.wait_for_timeout(500)
  assert page.sent == ["count", "end", "end", "signed out"]


def test_back_from_a_red_leaves_this_browser_signed_in(everywhere):
  page, expect = everywhere(COUNTED, LEFT)
  dialog = ask(page, expect)
  dialog.locator('[data-act="ok"]').click()
  red(dialog, expect, "You may not be signed out everywhere", ["Some of your sessions may still be open.", "Try again in a minute."], ["Try again", "Back"]).locator('[data-act="form"]').click()
  dialog.locator('[data-act="cancel"]').click()
  expect(page.locator("#profile-signout-all button")).to_be_focused()
  assert page.sent == ["count", "end"]


@pytest.mark.parametrize("answer, title, lines, first", [
  ((403, {"error": {"code": "Forbidden", "message": "..."}}), "You were not signed out everywhere", ["You are not allowed to do this.", "Sign out on each device."], "Try again"),
  ((401, {"error": {"code": "Unauthorized", "message": "..."}}), "You may not be signed out everywhere", ["Your sign-in ended", "Sign in again."], "Sign in again"),
], ids=["forbidden", "signed-out"])
def test_a_refusal_says_why_and_a_sign_in_that_ended_leaves_it_unsure(everywhere, answer, title, lines, first):
  """Another tab may have ended every session, this one too: a 401 never says that nothing ended."""
  page, expect = everywhere(COUNTED, answer, answer)
  dialog = ask(page, expect)
  dialog.locator('[data-act="ok"]').click()
  red(dialog, expect, title, lines, [first, "Back"]).locator('[data-act="form"]').click()
  dialog.locator('[data-act="cancel"]').click()
  # This browser would leave only after the dialog closed.
  expect(page.locator("#profile-signout-all button")).to_be_focused()
  assert page.sent == ["count", "end"]


def test_a_login_that_cannot_do_it_says_so_in_the_button_s_place(everywhere):
  page, expect = everywhere(NO_SIGN_OUT)
  page.locator("#profile-signout-all button").click()
  row = page.locator("#profile-signout-all")
  expect(row.locator(".nk-setting-line")).to_have_text("Your login cannot sign you out everywhere from here")
  expect(row.locator("button")).to_have_count(0)
  expect(row).to_be_focused()
  expect(page.locator(".nk-dialog")).to_have_count(0)
  expect(page.locator("#profile-signout button")).to_have_count(1)
  navigation.shot(page, "profile-every-device-none")


@pytest.mark.parametrize("width, height", [(412, 640), (1440, 900)])
def test_each_team_shows_the_person_s_position_beside_its_name(portal_page, monkeypatch, width, height):
  """#4377: a chip per position, and none for a team the API gives none of."""
  opened, expect = portal_page
  teams = [{"name": "platform", "owner": ORGANIZATION, "positions": ["owner", "tech-lead", "p" * 63]}, {"name": "payments", "owner": ORGANIZATION}]
  page = profile(opened, monkeypatch, width=width, height=height, hash="#/profile/access", person={**PERSON, "organizations": [{"id": "o1", "name": "tailwind", "teams": teams}]})
  rows = page.locator("#profile-places .profile-nested")
  expect(rows.nth(0).locator(".nk-state-chip")).to_have_text(["owner", "tech-lead", "p" * 63])
  expect(rows.nth(1).locator(".nk-setting-label")).to_have_text("payments")
  expect(rows.nth(1).locator(".nk-state-chip")).to_have_count(0)
  expect(page.locator("#profile-places > .nk-setting-line")).to_have_text("Where you belong, and as what")
  page.wait_for_function("() => [...document.querySelectorAll('#profile-places *')].every(e => e.getBoundingClientRect().right <= innerWidth)")
  navigation.shot(page, f"profile-positions-{width}")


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
  """#2894: no Install the portal until the browser offers it; its event kept (no banner, no prompt of its own), You offers it; a
  click calls the browser's prompt once, and the line goes once the person has chosen."""
  opened, expect = portal_page
  page = profile(opened, monkeypatch, width=1280, height=800, hash="#/profile")
  expect(page.locator("#profile-place")).to_be_visible()
  expect(page.locator("#profile-install")).to_have_count(0)
  assert page.evaluate(INSTALL_PROMPT) is True
  row = page.locator("#profile-place #profile-install")
  expect(row.locator(".nk-setting-label")).to_have_text("Install the portal")
  assert page.evaluate("window.__prompted") == 0
  row.locator('[data-install]').click()
  assert page.evaluate("window.__prompted") == 1
  # A second click while the browser asks prompts nothing more.
  row.locator('[data-install]').click(force=True)
  assert page.evaluate("window.__prompted") == 1
  page.evaluate("window.__choose('dismissed')")
  expect(page.locator("#profile-install")).to_have_count(0)
  # The Install button that had the keyboard's focus is gone: the focus stays on its card, not on the body.
  expect(page.locator("#profile-place")).to_be_focused()


def test_a_redraw_keeps_the_focus_where_it_was(portal_page, monkeypatch):
  """#2894: the browser's offer may come while the person is on a control: the section is drawn again, and the focus stays."""
  opened, expect = portal_page
  page = profile(opened, monkeypatch, width=1280, height=800, hash="#/profile/sign-in")
  page.locator("#profile-signout button").focus()
  assert page.evaluate(INSTALL_PROMPT) is True
  expect(page.locator("#profile-signout button")).to_be_focused()
  page.locator("#profile-copy").focus()
  page.evaluate("window.dispatchEvent(new Event('appinstalled'))")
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
