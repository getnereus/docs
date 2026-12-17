"""Edit Environment's Serves card (#3296, step 8 of the journey #3289), in the real portal (index.html, app.js,
serves.js, context.js, actions.js, kit.css, app.css) on the stand-in API of test_organizations_browser.py: the sheet takes
the Projects an Environment serves through the Serves card New environment shows, never a text box; it starts on the
Projects it serves; Change opens the context panel in its multi mode over the sheet, and each tick draws the card and the
edited object again; before Save it warns which Projects stop deploying there; one Project is sent as spec.owner, two or
more as spec.serves with no owner (the API computes it, ADR 0041); one that served Projects keeps one at least. The
active Project stays as it was. Skips when there is no browser."""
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
still_page = org.still_page
PAY, CHECKOUT, NOW = org.PAY, org.CHECKOUT, org.NOW
ENV = "/v1/environment/environments"


def edit_stand():
  """tree_stand's Environments (pay-dev for payments, checkout-dev for checkout), each read one by one, and a PUT answered."""
  stand = org.tree_stand()
  for item in stand.reads[ENV][1]["items"]:
    stand.reads[f"{ENV}/{item['metadata']['name']}"] = (200, item)
  stand.answers[("PUT", f"{ENV}/checkout-dev")] = (200, {"result": "configured"})
  return stand


def edit_sheet(page, env):
  page.evaluate(f"() => {{ window.location.hash = '#/environments/{env}'; }}")
  page.locator("#env-name").filter(has_text=env).wait_for()
  page.locator("#env-more").click()
  page.locator(".nk-menu .nk-menu-item", has_text="Edit").click()
  return page.locator(".nk-sheet").filter(has_text=f"Edit {env}")


def many_panel(page):
  return page.locator('#context-panel[data-for="many"]')


@pytest.mark.parametrize("size", [org.PHONE, org.DESK])
def test_edit_environment_takes_its_projects_through_the_serves_card(still_page, size):
  opened, expect = still_page
  stand = edit_stand()
  page = opened(stand, size, "light", NOW, "#/environments")
  expect(page.locator("#environments .nk-pane-row-name")).to_have_count(3)
  # payments is the active Project.
  panel = org.open_panel(page)
  panel.locator(f'.nk-pick-choose[data-id="{PAY}"]').click()
  expect(page.locator('#context-crumb [aria-current="true"] .context-part-name')).to_have_text("payments")
  sheet = edit_sheet(page, "checkout-dev")
  # No text box and no single-Project field: the Serves card, on the Project it serves.
  expect(sheet.locator('input[name="project"]')).to_have_count(0)
  expect(sheet.locator(".nk-pfield")).to_have_count(0)
  card = sheet.locator(".env-srv-card")
  expect(card.locator(".env-srv-title")).to_have_text("1 Project")
  expect(card.locator(".env-srv-row .env-srv-path")).to_have_text(["checkout"])
  expect(sheet.locator(".env-srv-warn")).to_be_hidden()
  # Change: the context panel in its multi mode, over the sheet, checkout ticked.
  change = sheet.locator(".env-srv-foot [data-act='change']")
  change.click()
  chooser = many_panel(page)
  expect(chooser.locator(".nk-sheet-title")).to_have_text("Projects it serves")
  expect(chooser.locator(f'.nk-pick-choose[data-id="{CHECKOUT}"]')).to_have_attribute("aria-checked", "true")
  # Escape closes the panel only: the sheet stays, and the focus is back on Change.
  page.keyboard.press("Escape")
  expect(chooser).to_have_count(0)
  expect(sheet).to_be_visible()
  expect(change).to_be_focused()
  # payments ticked, checkout unticked: the card, the warning and the edited object follow each tick.
  change.click()
  chooser.locator(f'.nk-pick-choose[data-id="{PAY}"]').click()
  expect(card.locator(".env-srv-title")).to_have_text("2 Projects")
  expect(sheet.locator(".env-srv-warn")).to_be_hidden()
  chooser.locator(f'.nk-pick-choose[data-id="{CHECKOUT}"]').click()
  chooser.locator(".nk-picker-done").click()
  expect(chooser).to_have_count(0)
  expect(card.locator(".env-srv-row .env-srv-path")).to_have_text(["payments"])
  expect(card.locator(".env-srv-tag")).to_have_text("active")
  expect(sheet.locator(".env-srv-warn")).to_have_text("Stop deploying here once saved: checkout.")
  expect(sheet.locator(".env-yaml")).to_contain_text(f"    id: {PAY}")
  # Only for this form: the active Project stays payments.
  expect(page.locator('#context-crumb [aria-current="true"] .context-part-name')).to_have_text("payments")
  sheet.locator('[data-act="ok"]').click()
  expect(page.locator(".nk-snack")).to_contain_text("environments/checkout-dev configured")
  spec = stand.sent("PUT", f"{ENV}/checkout-dev")[-1]["spec"]
  assert spec["owner"] == {"kind": "Project", "id": PAY}
  assert "serves" not in spec


def test_two_projects_are_sent_as_serves_and_none_left_is_refused(still_page):
  opened, expect = still_page
  stand = edit_stand()
  page = opened(stand, org.DESK, "light", NOW, "#/environments")
  expect(page.locator("#environments .nk-pane-row-name")).to_have_count(3)
  sheet = edit_sheet(page, "checkout-dev")
  card = sheet.locator(".env-srv-card")
  change = sheet.locator(".env-srv-foot [data-act='change']")
  # None left: the card says so, and Save is refused with the reason, on Change.
  change.click()
  chooser = many_panel(page)
  chooser.locator(f'.nk-pick-choose[data-id="{CHECKOUT}"]').click()
  chooser.locator(".nk-picker-done").click()
  expect(card.locator(".env-srv-title")).to_have_text("No Project")
  expect(sheet.locator(".env-srv-warn")).to_have_text("Stop deploying here once saved: checkout.")
  sheet.locator('[data-act="ok"]').click()
  expect(sheet.locator(".env-srv-missing")).to_be_visible()
  expect(change).to_be_focused()
  assert not stand.sent("PUT", f"{ENV}/checkout-dev")
  # checkout and payments: spec.serves by id, no owner written (the API computes it); nothing stops deploying.
  change.click()
  chooser.locator(f'.nk-pick-choose[data-id="{CHECKOUT}"]').click()
  chooser.locator(f'.nk-pick-choose[data-id="{PAY}"]').click()
  chooser.locator(".nk-picker-done").click()
  expect(card.locator(".env-srv-title")).to_have_text("2 Projects")
  expect(card.locator(".env-srv-line")).to_have_text("checkout, payments")
  expect(sheet.locator(".env-srv-warn")).to_be_hidden()
  expect(sheet.locator(".env-srv-missing")).to_be_hidden()
  sheet.locator('[data-act="ok"]').click()
  expect(page.locator(".nk-snack")).to_contain_text("environments/checkout-dev configured")
  spec = stand.sent("PUT", f"{ENV}/checkout-dev")[-1]["spec"]
  assert spec["serves"] == [{"kind": "Project", "id": CHECKOUT}, {"kind": "Project", "id": PAY}]
  assert "owner" not in spec


def test_the_detail_cards_edit_opens_the_sheet_on_its_change(still_page):
  opened, expect = still_page
  stand = edit_stand()
  page = opened(stand, org.DESK, "light", NOW, "#/environments/checkout-dev")
  page.locator("#env-name").filter(has_text="checkout-dev").wait_for()
  page.locator("#env-serves-edit").click()
  sheet = page.locator(".nk-sheet").filter(has_text="Edit checkout-dev")
  expect(sheet.locator(".env-srv-foot [data-act='change']")).to_be_focused()
