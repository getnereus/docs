"""Environments' New environment dialog (#3201, for #3154), in the real portal (index.html, app.js, actions.js, expiry.js,
kit.css, app.css) on a stand-in API: the FAB's New environment opens a dialog of four steps on a track (full screen on a
phone); a step opens only once those before it are done; changing the Organization clears the project; on a phone a
chosen list folds into one line with Change; the review shows a card per step and the command; Create sends what
`nereus environment create` would (PUT, mustNotExist, no --mandate for the default); Escape and Cancel send nothing.
Skips when there is no browser."""
import pathlib

import pytest

HERE = pathlib.Path(__file__).resolve().parent


def load(name, path):
  import importlib.machinery
  import importlib.util
  loader = importlib.machinery.SourceFileLoader(name, str(path))
  module = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
  loader.exec_module(module)
  return module


actions = load("portal_environment_actions", HERE / "test_portal_environment_actions_browser.py")
navigation = actions.navigation
portal_page = navigation.portal_page

ENV = actions.ENV
ORGANIZATIONS = [{"kind": "Organization", "metadata": {"name": f"org-{name}"}, "spec": {"name": name}} for name in ("acme", "globex")]
PROJECTS = [{"kind": "Project", "metadata": {"name": f"p-{name}"}, "spec": {"name": name, "parent": {"kind": "Organization", "id": f"org-{org}"}}}
            for name, org in (("shop", "acme"), ("web", "acme"), ("gates", "globex"))]
MANDATES = [
  {"kind": "Mandate", "metadata": {"name": "vcluster"}, "spec": {"reef": "environment", "nereid": "vcluster", "default": True}},
  {"kind": "Mandate", "metadata": {"name": "local"}, "spec": {"reef": "environment", "nereid": "k3d"}},
  {"kind": "Mandate", "metadata": {"name": "pg"}, "spec": {"reef": "database", "nereid": "cloudnative-pg", "default": True}},
]


def stand(base=None):
  """The Environments' writable stand, the tenancy's lists, the Mandates, and a create of shop-1 or core-9 answered."""
  found = actions.writable(base)
  created = {f"PUT {ENV}/{name}": (200, {"result": "created"}) for name in ("shop-1", "gates-1", "core-9")}
  return {**found, **created, "/v1/tenancy/organizations": (200, {"items": ORGANIZATIONS}), "/v1/tenancy/projects": (200, {"items": PROJECTS}),
          "/v1/core/mandates": (200, {"items": MANDATES})}


def opened_dialog(page, expect):
  page.locator("#shell-fab").click()
  page.locator("#shell-fab-items .nk-fab-menu-item", has_text="New environment").click()
  dialog = page.locator("dialog.env-wiz")
  expect(dialog).to_be_visible()
  expect(dialog.locator('[data-org="org-acme"]')).to_be_visible()
  return dialog


def desktop(opened, scheme="dark"):
  return navigation.environments(navigation.home(opened([], width=1440, height=900, scheme=scheme, api=stand())))


def phone(opened, scheme="dark"):
  return navigation.environments(navigation.home(opened([], width=390, height=844, scheme=scheme, api=stand())))


def still(dialog):
  """The dialog's box once its opening animation is over, polled from Python (the portal's CSP refuses
  wait_for_function's string)."""
  for _ in range(40):
    if dialog.evaluate("box => box.getAnimations().length") == 0:
      break
    dialog.page.wait_for_timeout(50)
  return dialog.bounding_box()


def markers(dialog):
  return dialog.locator(".env-track button[data-step]")


def states(dialog):
  return markers(dialog).evaluate_all("(each) => each.map((one) => one.dataset.st)")


def next_button(dialog):
  return dialog.locator('[data-act="next"]')


def puts(page):
  return [(key, body) for key, body in page.stand.bodies if key.startswith("PUT ")]


def test_create_through_the_dialog_sends_what_the_cli_would(portal_page):
  opened, expect = portal_page
  page = desktop(opened)
  dialog = opened_dialog(page, expect)
  expect(dialog).to_have_attribute("aria-label", "New environment")
  expect(dialog.locator(".env-track-t")).to_have_text(["Organization and project", "Environment", "Expiry", "Review"])
  expect(dialog.locator(".env-track-v")).to_have_text(["Now", "Not yet", "Not yet", "Not yet"])
  expect(dialog.locator('[data-list="project"]')).to_contain_text("Pick an Organization to see its projects")
  dialog.locator('[data-org="org-acme"]').click()
  expect(dialog.locator('[data-list="project"] [data-project]')).to_have_count(2)
  dialog.locator('[data-project="p-shop"]').click()
  expect(dialog.locator('[data-project="p-shop"]')).to_have_attribute("aria-selected", "true")
  next_button(dialog).click()
  # Environment: the name suggested from the Project, the Mandates as cards with the default chosen, and no region.
  expect(dialog.locator('input[name="name"]')).to_have_value("shop-1")
  expect(dialog.locator(".env-kinds button[data-mandate]")).to_have_count(2)
  expect(dialog.locator('.env-kinds [data-mandate="vcluster"]')).to_have_attribute("aria-pressed", "true")
  expect(dialog.locator('.env-kinds [data-mandate="vcluster"]')).to_contain_text("vcluster (default)")
  expect(dialog.locator('.env-kinds [data-mandate="local"]')).to_contain_text("Nereid k3d")
  expect(dialog.locator(".env-region")).to_contain_text("no region to choose")
  next_button(dialog).click()
  expect(dialog.locator('input[name="expires"]')).to_have_value("4h")
  next_button(dialog).click()
  # Review: a card per step, each with a pencil back to it, then the command; Next says Create.
  expect(dialog.locator(".env-rv-card h3")).to_have_text(["1Organization and project", "2Environment", "3Expiry"])
  expect(dialog.locator(".env-rv-card")).to_contain_text(["acme", "shop-1", "4h"])
  term = dialog.locator(".nk-term pre")
  expect(term).to_contain_text("nereus environment create shop-1")
  expect(term).to_contain_text("--project acme/shop")
  expect(term).to_contain_text("--expires 4h")
  expect(term).not_to_contain_text("--mandate")
  expect(dialog.locator(".env-track-v")).to_have_text(["acme/shop", "shop-1", "4h", "Now"])
  expect(next_button(dialog)).to_have_text("Create")
  next_button(dialog).click()
  expect(dialog).to_have_count(0)
  expect(actions.snack(page)).to_contain_text("shop-1 created")
  assert puts(page)[-1] == (f"PUT {ENV}/shop-1", {"spec": {"owner": {"kind": "Project", "id": "p-shop"}, "expires": "4h"}, "mustNotExist": True})


def test_a_step_opens_only_once_those_before_it_are_done(portal_page):
  opened, expect = portal_page
  page = desktop(opened)
  dialog = opened_dialog(page, expect)
  assert states(dialog) == ["cur", "locked", "locked", "locked"]
  expect(markers(dialog).nth(1)).to_be_disabled()
  expect(next_button(dialog)).to_be_disabled()
  dialog.locator('[data-org="org-acme"]').click()
  expect(next_button(dialog)).to_be_disabled()
  dialog.locator('[data-project="p-web"]').click()
  expect(next_button(dialog)).to_be_enabled()
  assert states(dialog) == ["cur", "open", "locked", "locked"]
  markers(dialog).nth(1).click()
  name = dialog.locator('input[name="name"]')
  name.fill("staging")
  expect(dialog.locator(".env-name-err")).to_have_text("staging already exists: pick another name.")
  expect(next_button(dialog)).to_be_disabled()
  assert states(dialog) == ["done", "cur", "locked", "locked"]
  name.fill("Web_1")
  expect(dialog.locator(".env-name-err")).to_contain_text("Lowercase letters")
  name.fill("web-9")
  expect(dialog.locator(".env-name-err")).to_have_text("")
  # The expiry starts on 4h, ready: Review opens too.
  assert states(dialog) == ["done", "cur", "open", "open"]
  # A done step is a tap back to it.
  markers(dialog).nth(0).click()
  expect(dialog.locator('[data-project="p-web"]')).to_have_attribute("aria-selected", "true")


def test_changing_the_organization_clears_the_project(portal_page):
  opened, expect = portal_page
  page = desktop(opened)
  dialog = opened_dialog(page, expect)
  dialog.locator('[data-org="org-acme"]').click()
  dialog.locator('[data-project="p-shop"]').click()
  expect(next_button(dialog)).to_be_enabled()
  dialog.locator('[data-org="org-globex"]').click()
  expect(dialog.locator('[data-list="project"] [aria-selected="true"]')).to_have_count(0)
  expect(dialog.locator('[data-list="project"] [data-project] b')).to_have_text(["gates"])
  expect(next_button(dialog)).to_be_disabled()
  assert states(dialog) == ["cur", "locked", "locked", "locked"]
  # The search narrows a list.
  dialog.locator('input[data-find="org"]').fill("acm")
  expect(dialog.locator('[data-list="org"] [data-org]')).to_have_count(1)


def test_a_chosen_mandate_and_no_expiry_go_into_the_command_and_the_body(portal_page):
  opened, expect = portal_page
  page = desktop(opened)
  dialog = opened_dialog(page, expect)
  dialog.locator('[data-org="org-globex"]').click()
  dialog.locator('[data-project="p-gates"]').click()
  next_button(dialog).click()
  dialog.locator('.env-kinds [data-mandate="local"]').click()
  expect(dialog.locator('.env-kinds [data-mandate="local"]')).to_have_attribute("aria-pressed", "true")
  next_button(dialog).click()
  dialog.locator('.nk-expiry-presets [data-preset="never"]').click()
  expect(dialog.locator(".env-track-v").nth(2)).to_have_text("Now")
  next_button(dialog).click()
  term = dialog.locator(".nk-term pre")
  expect(term).to_contain_text("--mandate local")
  expect(term).not_to_contain_text("--expires")
  expect(dialog.locator(".env-track-v").nth(2)).to_have_text("Never")
  # The pencil goes back to its step.
  dialog.locator('.env-rv-card [data-step="1"]').click()
  expect(dialog.locator('input[name="name"]')).to_have_value("gates-1")
  next_button(dialog).click()
  next_button(dialog).click()
  next_button(dialog).click()
  expect(actions.snack(page)).to_contain_text("gates-1 created")
  assert puts(page)[-1] == (f"PUT {ENV}/gates-1", {"spec": {"owner": {"kind": "Project", "id": "p-gates"}, "mandate": "local"}, "mustNotExist": True})


def test_escape_and_cancel_send_nothing(portal_page):
  opened, expect = portal_page
  page = desktop(opened)
  dialog = opened_dialog(page, expect)
  dialog.locator('[data-org="org-acme"]').click()
  page.keyboard.press("Escape")
  expect(dialog).to_have_count(0)
  expect(page.locator("#env-rows")).to_be_visible()
  dialog = opened_dialog(page, expect)
  expect(dialog.locator('[data-project]')).to_have_count(0)
  dialog.locator('[data-act="cancel"]').click()
  expect(dialog).to_have_count(0)
  dialog = opened_dialog(page, expect)
  dialog.locator('[data-act="close"]').click()
  expect(dialog).to_have_count(0)
  assert puts(page) == []


def test_a_refused_create_keeps_the_dialog_and_says_why(portal_page):
  opened, expect = portal_page
  api = {**stand(), f"PUT {ENV}/shop-1": (409, {"error": {"message": "environments/shop-1 already exists."}})}
  page = navigation.environments(navigation.home(opened([], width=1440, height=900, api=api)))
  dialog = opened_dialog(page, expect)
  dialog.locator('[data-org="org-acme"]').click()
  dialog.locator('[data-project="p-shop"]').click()
  for _ in range(4):
    next_button(dialog).click()
  expect(dialog.locator(".env-wiz-error")).to_have_text("environments/shop-1 already exists.")
  expect(dialog).to_be_visible()


@pytest.mark.parametrize("scheme", ["dark", "light"])
def test_a_phone_folds_a_chosen_list_into_one_line_with_change(portal_page, scheme):
  opened, expect = portal_page
  page = phone(opened, scheme)
  dialog = opened_dialog(page, expect)
  box = still(dialog)
  assert (box["x"], box["y"], box["width"], box["height"]) == (0, 0, 390, 844)
  expect(dialog.locator(".env-track-t")).to_have_text(["Project", "Details", "Expiry", "Review"])
  navigation.shot(page, f"environments-create-project-phone-{scheme}")
  dialog.locator('[data-org="org-acme"]').click()
  fold = dialog.locator('.env-fold[data-fold="org"]')
  expect(fold).to_contain_text("acme")
  expect(dialog.locator('input[data-find="org"]')).to_have_count(0)
  dialog.locator('[data-project="p-shop"]').click()
  expect(dialog.locator('.env-fold[data-fold="project"]')).to_contain_text("acme/shop")
  navigation.shot(page, f"environments-create-folded-phone-{scheme}")
  fold.locator('[data-reopen="org"]').click()
  expect(dialog.locator('input[data-find="org"]')).to_be_focused()
  expect(dialog.locator('.env-fold[data-fold="project"]')).to_be_visible()
  dialog.locator('[data-org="org-acme"]').click()
  for step in ("details", "expiry", "review"):
    next_button(dialog).click()
    navigation.shot(page, f"environments-create-{step}-phone-{scheme}")
  expect(next_button(dialog)).to_be_in_viewport()


@pytest.mark.parametrize("scheme", ["dark", "light"])
def test_the_desktop_dialog_at_each_step(portal_page, scheme):
  opened, expect = portal_page
  page = desktop(opened, scheme)
  dialog = opened_dialog(page, expect)
  box = still(dialog)
  assert box["width"] >= 1200 and box["height"] >= 780
  navigation.shot(page, f"environments-create-project-desktop-{scheme}")
  dialog.locator('[data-org="org-acme"]').click()
  dialog.locator('[data-project="p-shop"]').click()
  # On a desktop the lists stay side by side: nothing folds.
  expect(dialog.locator(".env-fold")).to_have_count(0)
  for step in ("details", "expiry", "review"):
    next_button(dialog).click()
    navigation.shot(page, f"environments-create-{step}-desktop-{scheme}")


# Found by the Fable review of #3201.
def to_expiry(page, expect):
  dialog = opened_dialog(page, expect)
  dialog.locator('[data-org="org-acme"]').click()
  dialog.locator('[data-project="p-shop"]').click()
  next_button(dialog).click()
  next_button(dialog).click()
  expect(dialog.locator('input[name="expires"]')).to_be_visible()
  return dialog


def test_a_double_click_on_next_at_expiry_reaches_review_and_creates_nothing(portal_page):
  opened, expect = portal_page
  page = desktop(opened)
  dialog = to_expiry(page, expect)
  next_button(dialog).dblclick()
  expect(next_button(dialog)).to_have_text("Create")
  expect(dialog).to_be_visible()
  assert puts(page) == []
  # Reached by keyboard, Review holds the focus on its pane: a held Enter does not create.
  markers(dialog).nth(2).click()
  dialog.locator('input[name="expires"]').focus()
  next_button(dialog).focus()
  page.keyboard.press("Enter")
  expect(next_button(dialog)).to_have_text("Create")
  expect(dialog.locator(".env-wiz-pane")).to_be_focused()
  page.keyboard.press("Enter")
  assert puts(page) == []


def test_a_cleared_name_stays_cleared_and_a_mandate_keeps_the_focus(portal_page):
  opened, expect = portal_page
  page = desktop(opened)
  dialog = to_expiry(page, expect)
  markers(dialog).nth(1).click()
  dialog.locator('input[name="name"]').fill("")
  local = dialog.locator('.env-kinds [data-mandate="local"]')
  local.focus()
  page.keyboard.press("Enter")
  expect(local).to_have_attribute("aria-pressed", "true")
  expect(local).to_be_focused()
  expect(dialog.locator('input[name="name"]')).to_have_value("")
  expect(next_button(dialog)).to_be_disabled()


# #3256: the current marker is the primary fill with no ring, the expiry field is about 16ch wide and takes any positive
# span, the Review's command spans its cards and its pane shows no focus ring, Region says where it runs.
def test_the_dialog_s_marker_expiry_field_review_and_region(portal_page):
  opened, expect = portal_page
  page = desktop(opened)
  dialog = to_expiry(page, expect)
  current = dialog.locator('.env-track [data-st="cur"] .env-track-dot')
  assert current.evaluate("dot => getComputedStyle(dot).boxShadow") == "none"
  label = dialog.locator('.env-track [data-st="cur"] .env-track-t')
  assert label.evaluate("t => getComputedStyle(t).color") == current.evaluate("dot => getComputedStyle(dot).backgroundColor")
  expect(dialog.locator(".env-wiz-lead")).to_contain_text("extended later from the item's menu.")
  expires = dialog.locator('input[name="expires"]')
  assert expires.bounding_box()["width"] <= 200
  expires.fill("3m")
  expect(dialog.locator(".nk-expiry-read")).to_contain_text("--expires 3m")
  expect(next_button(dialog)).to_be_enabled()
  next_button(dialog).click()
  expect(dialog.locator(".nk-term pre")).to_contain_text("--expires 3m")
  expect(dialog.locator(".env-rv-card").nth(1)).to_contain_text("Where the Nereid runs")
  term, cards = dialog.locator(".nk-term").bounding_box(), dialog.locator(".env-rv-cards").bounding_box()
  assert term["x"] == cards["x"] and term["width"] <= cards["width"]
  pane = dialog.locator(".env-wiz-pane")
  expect(pane).to_be_focused()
  assert pane.evaluate("p => getComputedStyle(p).outlineStyle") == "none"
