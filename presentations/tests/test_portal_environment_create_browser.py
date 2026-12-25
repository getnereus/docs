"""Environments' New environment dialog (#3201; five steps since #3296), in the real portal (index.html, app.js,
env-create.js, context.js, expiry.js, actions.js, kit.css, app.css) on the stand-in API of test_organizations_browser.py:
five steps, one thing each (Projects, Mandate, Name, Expiry, Review), the Organization from the context; the Serves card
starts on the active Project and its Change opens the context panel in its multi mode, where "Select with sub-projects"
ticks a Project and those under it; the name is suggested from the first Project and the Mandate until the person types,
and checked as typed; the Expiry chips 1h, 4h, 1d, 7d, Never and Custom; the Review's cards with Edit, and the command;
Create sends what `nereus environment create --project a --project b` would. On a phone the dialog is the whole window
and its track one line. Skips when there is no browser."""
import copy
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


org = load("organizations_browser", HERE / "test_organizations_browser.py")
navigation = org.navigation
still_page = org.still_page
ORG, PAY, CHECKOUT, API, LEDGER, HOOKS, NOW = org.ORG, org.PAY, org.CHECKOUT, org.API, org.LEDGER, org.HOOKS, org.NOW
PHONE, DESK = org.PHONE, org.DESK
ENV = "/v1/environment/environments"

# The tenancy and the Mandates of the lists' baselines (test_portal_lists_baseline_browser.py): acme's shop and web, and
# a person in acme, so the context holds its Projects.
ORGANIZATIONS = [{"kind": "Organization", "metadata": {"name": f"org-{name}"}, "spec": {"name": name}} for name in ("acme", "globex")]
PROJECTS = [{"kind": "Project", "metadata": {"name": f"p-{name}"}, "spec": {"name": name, "parent": {"kind": "Organization", "id": f"org-{place}"}}}
            for name, place in (("shop", "acme"), ("web", "acme"), ("gates", "globex"))]
MANDATES = [
  {"kind": "Mandate", "metadata": {"name": "vcluster"}, "spec": {"reef": "environment", "nereid": "vcluster", "default": True}},
  {"kind": "Mandate", "metadata": {"name": "local"}, "spec": {"reef": "environment", "nereid": "k3d"}},
  {"kind": "Mandate", "metadata": {"name": "pg"}, "spec": {"reef": "database", "nereid": "cloudnative-pg", "default": True}},
]
PERSON = {**navigation.ANA, "organizations": [{"id": "org-acme", "name": "acme", "teams": []}]}


def stand():
  """The lists' baselines' reads: the tenancy's Organizations and Projects, and the Mandates."""
  return {"/v1/tenancy/organizations": (200, {"items": ORGANIZATIONS}), "/v1/tenancy/projects": (200, {"items": PROJECTS}),
          "/v1/core/mandates": (200, {"items": MANDATES})}


def wizard_stand(extra=0):
  """org_stand (payments with ledger, payments-api and webhooks under it, checkout, and their Environments), two Mandates,
  extra root Projects, and a create of any name answered."""
  found = org.org_stand()
  found.reads["/v1/core/mandates"] = (200, {"items": copy.deepcopy(MANDATES)})
  found.projects.extend({"metadata": {"name": f"prj-x{at:09d}"}, "spec": {"name": f"team-{at:02d}", "parent": {"kind": "Organization", "id": ORG}}} for at in range(extra))
  for name in ("payments-vcluster-1", "payments-local-1", "vcluster-1", "web-1", "wide-1"):
    found.answers[("PUT", f"{ENV}/{name}")] = (200, {"result": "created"})
  return found


def opened_wizard(still_page, size=DESK, scheme="light", active=PAY, extra=0):
  """The Environments screen with a Project made active from the context panel (none for None), and the dialog open."""
  opened, expect = still_page
  found = wizard_stand(extra)
  page = opened(found, size, scheme, NOW, "#/environments")
  expect(page.locator("#environments .nk-pane-row-name").first).to_be_visible()
  if active:
    panel = org.open_panel(page)
    panel.locator(f'.nk-pick-choose[data-id="{active}"]').click()
    expect(panel).to_have_count(0)
  page.locator("#shell-fab").click()
  page.locator("#shell-fab-items .nk-fab-menu-item", has_text="New environment").click()
  dialog = page.locator("dialog.env-wiz")
  expect(dialog.locator(".env-srv-foot [data-act='change']")).to_be_enabled()
  return page, dialog, found


def next_button(dialog):
  return dialog.locator('[data-act="next"]')


def puts(found):
  return [(path, body) for method, path, body in found.requests if method == "PUT"]


def many_panel(page):
  return page.locator('#context-panel[data-for="many"]')


def test_two_projects_from_the_wizard_send_what_the_cli_would(still_page):
  page, dialog, found = opened_wizard(still_page)
  expect = still_page[1]
  expect(dialog).to_have_attribute("aria-label", "New environment")
  expect(dialog.locator(".env-track-t")).to_have_text(["Projects", "Mandate", "Name", "Expiry", "Review"])
  expect(dialog.locator(".env-track-v")).to_have_text(["Now", "Not yet", "Not yet", "Not yet", "Not yet"])
  # The Serves card starts on the active Project.
  card = dialog.locator(".env-srv-card")
  expect(card.locator(".env-srv-title")).to_have_text("1 Project")
  expect(card.locator(".env-srv-row")).to_have_count(1)
  expect(card.locator(f'.env-srv-row[data-project="{PAY}"]')).to_contain_text("payments")
  expect(card.locator(".env-srv-tag")).to_have_text("active")
  # Change: the context panel in its multi mode, a box per row, over the dialog.
  dialog.locator(".env-srv-foot [data-act='change']").click()
  panel = many_panel(page)
  expect(panel.locator(".nk-sheet-title")).to_have_text("Projects it serves")
  expect(panel.locator(".nk-picker-scope")).to_contain_text("A sub-project is served only when ticked. The active Project stays payments.")
  expect(panel.locator(f'.nk-pick-choose[data-id="{PAY}"]')).to_have_attribute("role", "checkbox")
  expect(panel.locator(f'.nk-pick-choose[data-id="{PAY}"]')).to_have_attribute("aria-checked", "true")
  panel.locator(f'.nk-pick-choose[data-id="{CHECKOUT}"]').click()
  expect(panel.locator(f'.nk-pick-choose[data-id="{CHECKOUT}"]')).to_have_attribute("aria-checked", "true")
  expect(panel.locator(f'.nk-pick-choose[data-id="{CHECKOUT}"]')).to_be_focused()
  expect(panel.locator(".nk-picker-done")).to_have_text("Done · 2 selected")
  # Each tick draws the card under it.
  expect(card.locator(".env-srv-title")).to_have_text("2 Projects")
  panel.locator(".nk-picker-done").click()
  expect(panel).to_have_count(0)
  expect(dialog).to_be_visible()
  expect(card.locator(".env-srv-line")).to_have_text("checkout, payments")
  # The active Project stays as it was.
  expect(page.locator('#context-crumb [aria-current="true"] .context-part-name')).to_have_text("payments")
  next_button(dialog).click()
  expect(dialog.locator('[data-mandate="vcluster"]')).to_have_attribute("aria-pressed", "true")
  expect(dialog.locator('[data-mandate="vcluster"]')).to_contain_text("vcluster (default)")
  next_button(dialog).click()
  expect(dialog.locator('input[name="name"]')).to_have_value("vcluster-1")
  next_button(dialog).click()
  expect(dialog.locator('[data-expiry="4h"]')).to_have_attribute("aria-pressed", "true")
  next_button(dialog).click()
  # Review: a card per step, each with Edit; the command behind its button.
  expect(dialog.locator(".env-rv-card h4")).to_have_text(["Projects", "Mandate", "Name", "Expiry"])
  expect(dialog.locator(".env-rv-card").nth(0)).to_contain_text("payments, checkout")
  expect(dialog.locator(".env-rv-card").nth(0)).to_contain_text("example")
  expect(dialog.locator(".env-track-v")).to_have_text(["2 Projects", "vcluster", "vcluster-1", "4h", "Now"])
  dialog.locator(".env-rv-cli [data-act='cli']").click()
  command = page.locator(".nk-cli pre")
  expect(command).to_contain_text("nereus environment create vcluster-1")
  expect(command).to_contain_text("--project example/payments")
  expect(command).to_contain_text("--project example/checkout")
  expect(command).to_contain_text("--expires 4h")
  expect(command).not_to_contain_text("--mandate")
  page.keyboard.press("Escape")
  expect(page.locator(".nk-cli")).to_have_count(0)
  expect(dialog).to_be_visible()
  expect(next_button(dialog)).to_have_text("Create")
  next_button(dialog).click()
  expect(dialog).to_have_count(0)
  assert puts(found)[-1] == (f"{ENV}/vcluster-1", {"spec": {"serves": [{"kind": "Project", "id": PAY}, {"kind": "Project", "id": CHECKOUT}], "expires": "4h"}, "mustNotExist": True})


def test_create_in_flight_is_busy_a_second_click_sends_nothing_and_a_refusal_brings_it_back(still_page):
  """#3397: Create is disabled with aria-busy while its slow PUT runs, a second click sends nothing, and after a refusal
  it is enabled again with the API's words."""
  page, dialog, found = opened_wizard(still_page)
  expect = still_page[1]
  path = f"{ENV}/payments-vcluster-1"
  found.answers[("PUT", path)] = (409, {"error": {"code": "Conflict", "message": "environments/payments-vcluster-1: exists. Nothing was changed."}})
  release = found.hold("PUT", path)
  for _ in range(4):
    next_button(dialog).click()
  expect(next_button(dialog)).to_have_text("Create")
  next_button(dialog).click()
  expect(next_button(dialog)).to_have_attribute("aria-busy", "true")
  expect(next_button(dialog)).to_be_disabled()
  next_button(dialog).click(force=True)
  release.set()
  expect(dialog.locator(".env-wiz-error")).to_contain_text("exists")
  expect(next_button(dialog)).not_to_have_attribute("aria-busy", "true")
  expect(next_button(dialog)).to_be_enabled()
  assert [at for at, _ in puts(found)] == [path]


REFUSED_CREATES = [
  ((403, {}), ["payments-vcluster-1 was not created", "You are not allowed to do this.", "Ask an administrator of its Organization."], None),
  ((502, {}), ["payments-vcluster-1 was not created", "The API failed."], "Try again"),
  ((409, {"error": {"code": "AlreadyExists", "message": "environments/payments-vcluster-1 already exists"}}), ["payments-vcluster-1 was not created", "environments/payments-vcluster-1 already exists"], "New environment"),
  (None, ["payments-vcluster-1 may not have been created", "The API could not be reached: check the connection."], "Try again"),
]


@pytest.mark.parametrize("answer,lines,step", REFUSED_CREATES, ids=["403", "502", "409", "lost"])
def test_a_create_that_fails_once_its_dialog_is_closed_says_what_why_and_the_next_step(still_page, answer, lines, step):
  """#3516: the dialog was closed while the PUT was on its way, so the kit's refusal says it over the screen."""
  page, dialog, found = opened_wizard(still_page)
  expect = still_page[1]
  path = f"{ENV}/payments-vcluster-1"
  made = found.answers.pop(("PUT", path))
  if answer:
    found.answers[("PUT", path)] = answer
  else:
    found.dropped.add(("PUT", path))
  release = found.hold("PUT", path)
  for _ in range(5):
    next_button(dialog).click()
  expect(next_button(dialog)).to_have_attribute("aria-busy", "true")
  page.keyboard.press("Escape")
  expect(dialog).to_have_count(0)
  release.set()
  said = page.locator(".nk-snack[data-refused]")
  expect(said.locator("p")).to_have_text(lines)
  expect(said.locator(".nk-snack-action")).to_have_text([step] if step else [])
  if step == "New environment":
    said.locator(".nk-snack-action").click()
    expect(page.locator("dialog.env-wiz")).to_be_visible()
  elif step:
    found.dropped.clear()
    if answer:
      found.answers[("PUT", path)] = made
      said.locator(".nk-snack-action").click()
      expect(page.locator(".nk-snack")).to_have_text("payments-vcluster-1 created")
      return
    # Lost, and now the API says it exists: it may be the one just made, so nothing says it was not.
    found.answers[("PUT", path)] = (409, {"error": {"code": "AlreadyExists", "message": "environments/payments-vcluster-1 already exists"}})
    said.locator(".nk-snack-action").click()
    expect(said.locator("p")).to_have_text(["payments-vcluster-1 may not have been created", "environments/payments-vcluster-1 already exists"])
    expect(said.locator(".nk-snack-action")).to_have_text("Refresh the list")


def test_select_with_sub_projects_ticks_a_project_and_those_under_it(still_page):
  page, dialog, _ = opened_wizard(still_page)
  expect = still_page[1]
  dialog.locator(".env-srv-foot [data-act='change']").click()
  panel = many_panel(page)
  subs = panel.locator(f'.nk-pick-subs[data-subs="{PAY}"]')
  expect(subs).to_have_text("Select with sub-projects · 4")
  subs.click()
  expect(subs).to_have_text("Clear with sub-projects · 4")
  expect(subs).to_be_focused()
  expect(panel.locator(".nk-picker-done")).to_have_text("Done · 4 selected")
  panel.locator(".nk-picker-done").click()
  card = dialog.locator(".env-srv-card")
  expect(card.locator(".env-srv-title")).to_have_text("4 Projects")
  expect(card.locator(".env-srv-line")).to_have_text("payments (4)")
  # The first three, and Show all in place up to ten.
  expect(card.locator(".env-srv-row")).to_have_count(3)
  card.locator("[data-act='all']").click()
  expect(card.locator(".env-srv-row")).to_have_count(4)
  expect(card.locator("[data-act='all']")).to_have_text("Show fewer")
  expect(card.locator(".env-srv-row .env-srv-path")).to_have_text(["payments", "payments/ledger", "payments/payments-api", "payments/payments-api/webhooks"])
  # Clear with sub-projects takes them all away again, and Next waits for one.
  dialog.locator(".env-srv-foot [data-act='change']").click()
  panel.locator(f'.nk-pick-subs[data-subs="{PAY}"]').click()
  expect(panel.locator(".nk-picker-done")).to_have_text("Done · 0 selected")
  panel.locator(".nk-picker-done").click()
  expect(card.locator(".env-srv-note")).to_have_text("None yet: choose at least one")
  expect(dialog.locator(".env-srv-foot [data-act='change']")).to_have_text("Choose Projects")
  expect(next_button(dialog)).to_be_disabled()


def test_the_name_follows_the_choices_until_typed_and_is_checked_as_typed(still_page):
  page, dialog, _ = opened_wizard(still_page)
  expect = still_page[1]
  for _ in range(2):
    next_button(dialog).click()
  name = dialog.locator('input[name="name"]')
  expect(name).to_have_value("payments-vcluster-1")
  expect(name).to_be_focused()
  # Back to the Mandate: another one changes the name, while nobody typed it.
  dialog.locator('.env-track [data-step="1"]').click()
  dialog.locator('[data-mandate="local"]').click()
  expect(dialog.locator(".env-track-v").nth(2)).to_have_text("payments-local-1")
  next_button(dialog).click()
  expect(name).to_have_value("payments-local-1")
  said = dialog.locator(".env-name-said")
  for bad, why in (("Web_1", "Lowercase letters, digits and hyphens, starting with a letter and ending with a letter or a digit."),
                   ("web-", "Lowercase letters, digits and hyphens, starting with a letter and ending with a letter or a digit."),
                   ("a" * 42, "At most 41 characters."), ("pay-dev", "pay-dev already exists: pick another name."), ("", "A name is needed.")):
    name.fill(bad)
    expect(said).to_have_text(why)
    expect(name).to_have_attribute("aria-invalid", "true")
    expect(next_button(dialog)).to_be_disabled()
  name.fill("web-1")
  expect(said).to_have_text("Lowercase letters, digits and hyphens")
  expect(next_button(dialog)).to_be_enabled()
  # Typed, it no longer follows the Mandate.
  dialog.locator('.env-track [data-step="1"]').click()
  dialog.locator('[data-mandate="vcluster"]').click()
  next_button(dialog).click()
  expect(name).to_have_value("web-1")


def test_the_expiry_chips_and_custom(still_page):
  page, dialog, found = opened_wizard(still_page)
  expect = still_page[1]
  for _ in range(3):
    next_button(dialog).click()
  chips = dialog.locator(".nk-expiry-chips [data-expiry]")
  expect(chips).to_have_text(["1h", "4h", "1d", "7d", "Never", "Custom"])
  expect(dialog.locator(".nk-expiry-custom")).to_be_hidden()
  # Custom shows the field, prefilled with the value chosen.
  dialog.locator('[data-expiry="1d"]').click()
  dialog.locator('[data-expiry="custom"]').click()
  typed = dialog.locator('input[name="expires"]')
  expect(typed).to_be_visible()
  expect(typed).to_have_value("1d")
  expect(typed).to_be_focused()
  said = dialog.locator(".nk-expiry-said")
  typed.fill("2w")
  expect(said).to_have_text("Expires in 2 weeks, sent as 14d.")
  for bad, why in (("12", "A number needs its unit: m, h, d or w."), ("3y", '"y" is not a unit: use m, h, d or w.'), ("0h", "A number from 1 to 9999.")):
    typed.fill(bad)
    expect(said).to_have_text(why)
    expect(typed).to_have_attribute("aria-invalid", "true")
    expect(next_button(dialog)).to_be_disabled()
  typed.fill("2w")
  expect(dialog.locator(".env-track-v").nth(3)).to_have_text("Now")
  next_button(dialog).click()
  expect(dialog.locator(".env-rv-card").nth(3)).to_contain_text("2w, sent as 14d")
  expect(dialog.locator(".env-track-v").nth(3)).to_have_text("2w")
  # Edit on a card goes back to its step; Never sends no --expires.
  dialog.locator('.env-rv-card [data-step="3"]').click()
  dialog.locator('[data-expiry="never"]').click()
  expect(dialog.locator(".nk-expiry-custom")).to_be_hidden()
  # Custom after Never opens empty, its error quiet until typed in, and Next stays disabled (#3466).
  dialog.locator('[data-expiry="custom"]').click()
  expect(typed).to_have_value("")
  expect(said).to_have_text("")
  expect(dialog.locator(".nk-expiry-custom")).not_to_have_attribute("data-invalid", "")
  expect(typed).to_have_attribute("aria-invalid", "false")
  expect(next_button(dialog)).to_be_disabled()
  typed.press_sequentially("3")
  typed.press("Backspace")
  expect(said).to_have_text("A duration is needed.")
  expect(dialog.locator(".nk-expiry-custom")).to_have_attribute("data-invalid", "")
  expect(next_button(dialog)).to_be_disabled()
  dialog.locator('[data-expiry="never"]').click()
  next_button(dialog).click()
  expect(dialog.locator(".env-rv-card").nth(3)).to_contain_text("Never")
  next_button(dialog).click()
  expect(dialog).to_have_count(0)
  assert puts(found)[-1] == (f"{ENV}/payments-vcluster-1", {"spec": {"owner": {"kind": "Project", "id": PAY}}, "mustNotExist": True})


def test_escape_and_the_close_send_nothing(still_page):
  page, dialog, found = opened_wizard(still_page)
  expect = still_page[1]
  page.keyboard.press("Escape")
  expect(dialog).to_have_count(0)
  page.locator("#shell-fab").click()
  page.locator("#shell-fab-items .nk-fab-menu-item", has_text="New environment").click()
  dialog.locator('[data-act="close"]').click()
  expect(dialog).to_have_count(0)
  assert puts(found) == []


def test_with_no_active_project_the_card_asks_for_one(still_page):
  page, dialog, _ = opened_wizard(still_page, active=None)
  expect = still_page[1]
  expect(dialog.locator(".env-srv-title")).to_have_text("No Project")
  expect(dialog.locator(".env-srv-note")).to_have_text("None yet: choose at least one")
  expect(next_button(dialog)).to_be_disabled()
  expect(dialog.locator('.env-track [data-step="1"]')).to_be_disabled()


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_a_phone_s_dialog_is_the_whole_window_and_its_track_one_line(still_page, scheme):
  page, dialog, found = opened_wizard(still_page, PHONE, scheme)
  expect = still_page[1]
  expect(dialog.locator(".env-track")).to_be_hidden()
  compact = dialog.locator(".env-track-c")
  expect(compact.locator(".env-track-where")).to_have_text("Step 1 of 5 · Projects")
  expect(compact.locator("small")).to_have_text("Then Mandate, Name, Expiry, Review")
  expect(compact.locator(".env-track-segs i[data-done]")).to_have_count(1)
  box = dialog.bounding_box()
  assert (box["x"], box["y"], box["width"], box["height"]) == (0, 0, 390, 844)
  dialog.locator(".env-srv-foot [data-act='change']").click()
  panel = many_panel(page)
  panel.locator(f'.nk-pick-choose[data-id="{CHECKOUT}"]').click()
  panel.locator(".nk-picker-done").click()
  next_button(dialog).click()
  expect(compact.locator(".env-track-where")).to_have_text("Step 2 of 5 · Mandate")
  expect(compact.locator("small")).to_have_text("2 Projects")
  for _ in range(3):
    next_button(dialog).click()
  expect(compact.locator("small")).to_have_text("2 Projects · vcluster · vcluster-1 · 4h")
  expect(next_button(dialog)).to_be_in_viewport()
  next_button(dialog).click()
  expect(dialog).to_have_count(0)
  assert puts(found)[-1][1]["spec"]["serves"] == [{"kind": "Project", "id": PAY}, {"kind": "Project", "id": CHECKOUT}]


@pytest.mark.parametrize("size, width", [((1440, 900), 876), ((800, 900), 560), ((700, 844), 560)])
def test_the_dialog_s_width_and_its_head_and_actions_that_hold_still(still_page, size, width):
  page, dialog, _ = opened_wizard(still_page, size, extra=12)
  expect = still_page[1]
  # 15 Projects ticked: the card shows three and sends the rest to the panel; Create stays in sight.
  dialog.locator(".env-srv-foot [data-act='change']").click()
  panel = many_panel(page)
  ids = panel.locator('.nk-picker-rows > .nk-pick > .nk-pick-choose[aria-checked="false"]').evaluate_all("(each) => each.map((one) => one.dataset.id)")
  for id in ids:
    panel.locator(f'.nk-pick-choose[data-id="{id}"]').click()
  expect(panel.locator(".nk-picker-done")).to_have_text("Done · 14 selected")
  panel.locator(".nk-picker-done").click()
  more = dialog.locator(".env-srv-more")
  expect(more).to_have_text("+11 more · Show all 14")
  assert round(dialog.bounding_box()["width"]) == width
  for _ in range(4):
    next_button(dialog).click()
  pane = dialog.locator(".env-wiz-pane")
  assert pane.evaluate("p => getComputedStyle(p).overflowY") == "auto"
  assert pane.evaluate("p => getComputedStyle(p).scrollbarGutter") == "stable"
  expect(next_button(dialog)).to_be_in_viewport()
  expect(dialog.locator(".env-wiz-head")).to_be_in_viewport()
  dialog.locator('.env-rv-card [data-step="0"]').click()
  more.click()
  expect(many_panel(page)).to_be_visible()


def test_sub_projects_of_one_parent_suggest_the_parent_s_name_with_or_without_the_parent_chosen(still_page):
  """#3533: the suggested name takes the last segment of the chosen Projects' longest common parent (payments for ledger
  and payments-api, and for payments chosen with its sub-projects); unrelated Projects get no Project prefix (the
  two-Projects test above)."""
  page, dialog, _ = opened_wizard(still_page)
  expect = still_page[1]
  dialog.locator(".env-srv-foot [data-act='change']").click()
  panel = many_panel(page)
  panel.locator(f'.nk-pick-subs[data-subs="{PAY}"]').click()
  expect(panel.locator(".nk-picker-done")).to_have_text("Done · 4 selected")
  panel.locator(f'.nk-pick-choose[data-id="{PAY}"]').click()
  expect(panel.locator(f'.nk-pick-choose[data-id="{PAY}"]')).to_have_attribute("aria-checked", "false")
  expect(panel.locator(".nk-picker-done")).to_have_text("Done · 3 selected")
  panel.locator(".nk-picker-done").click()
  expect(panel).to_have_count(0)
  for _ in range(2):
    next_button(dialog).click()
  expect(dialog.locator('input[name="name"]')).to_have_value("payments-vcluster-1")
  # The parent ticked as well, as "with sub-projects" gives it: it is itself the common parent.
  dialog.locator('.env-track [data-step="0"]').click()
  dialog.locator(".env-srv-foot [data-act='change']").click()
  many_panel(page).locator(f'.nk-pick-choose[data-id="{PAY}"]').click()
  expect(many_panel(page).locator(".nk-picker-done")).to_have_text("Done · 4 selected")
  many_panel(page).locator(".nk-picker-done").click()
  expect(many_panel(page)).to_have_count(0)
  for _ in range(2):
    next_button(dialog).click()
  expect(dialog.locator('input[name="name"]')).to_have_value("payments-vcluster-1")
