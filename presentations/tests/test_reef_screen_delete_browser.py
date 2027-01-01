"""Delete on the one screen of every Reef (#3786, ADR 0022) in the real portal: the scm Reef's Connections and Mirrors on a
stand-in API that answers can-i and the delete, the 409 InUse in the shape the API gives (api/test_delete_in_use.py). Delete in the item's bar only for who may; the
confirmation with the declared lines and the name to type; the item gone, or being deleted while it still goes; a refusal
with what uses the object; every other failure; and what changes, is pressed twice or is left meanwhile. At 390 x 844, 412 x 640 and a desktop. Skips when there is no
browser. NEREUS_SHOTS=<folder> keeps a picture of each dialog."""
import copy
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


reefs = load("reef_screen_browser", HERE / "test_reef_screen_browser.py")
lists_page = reefs.lists_page
PHONE, SHORT, DESKTOP = reefs.PHONE, reefs.SHORT, reefs.DESKTOP
SIZES = [PHONE, SHORT, DESKTOP]
DIALOG = ".project-delete"
CAN_I = "/v1/authorization/can-i"
BUILD = {
  "name": "build", "icon": "construction",
  "screen": {"title": {"en": "Build"}, "kinds": [
    {"kind": "triggers", "title": {"en": "Triggers"}, "one": {"en": "trigger"}, "command": "build trigger", "empty": {"en": "A trigger builds."}, "row": [{"en": "{branch}"}],
     "fields": [{"id": "branch", "path": ".spec.branch", "label": {"en": "Branch"}}]}]},
  "kinds": {"triggers": {"kind": "Trigger", "owner": False, "served": True, "mandates": []}},
}


class Api:
  """The API as the screen sees it: may answers can-i, held is what a delete answers when it is no yes, stays keeps what is
  deleted as being deleted. asked holds the can-i questions and sent the deletes, in order."""

  def __init__(self, page, mirrors, may, held=None, stays=False):
    self.items, self.may, self.held, self.stays = {"mirrors": copy.deepcopy(mirrors), "connections": copy.deepcopy(reefs.CONNECTIONS)}, may, held, stays
    # As the cluster gives them: what tells an object from one made again under its name.
    for each in [*self.items["mirrors"], *self.items["connections"]]:
      each["metadata"].setdefault("uid", f"uid-{each['metadata']['name']}")
    self.asked, self.sent, self.waiting, self.hold = [], [], [], False
    page.route(f"**{CAN_I}", self.can_i)
    page.route(re.compile(r"/v1/scm/(mirrors|connections)(/[^/?]+)?$"), self.answer)

  def can_i(self, route):
    # Create and Edit are asked too, and are not here (test_reef_screen_form_browser.py).
    if route.request.post_data_json["verb"] != "delete":
      route.fulfill(status=200, json={"allowed": False})
      return
    self.asked.append(route.request.post_data_json)
    status, body = self.may if isinstance(self.may, tuple) else (200, {"allowed": self.may})
    route.fulfill(status=status, json=body)

  def answer(self, route):
    _, plural, name = re.search(r"/v1/(scm)/(\w+)(?:/([^/?]+))?$", route.request.url).groups()
    if route.request.method != "DELETE":
      route.fulfill(status=200, json={"items": self.items[plural]})
      return
    self.sent.append(f"{plural}/{name}")
    if self.hold:
      self.waiting.append(route)
      return
    self.deleted(route, plural, name)

  def deleted(self, route, plural, name):
    if self.held == "abort":
      route.abort()
      return
    if self.held:
      route.fulfill(status=self.held[0], json=self.held[1])
      return
    if self.stays:
      self.named(plural, name)["metadata"]["deletionTimestamp"] = "2026-12-24T10:00:00Z"
    else:
      self.items[plural].remove(self.named(plural, name))
    route.fulfill(status=200, json={"result": "deleted"})

  def named(self, plural, name):
    return next(each for each in self.items[plural] if each["metadata"]["name"] == name)


def in_use(*used_by, hidden=0):
  return 409, {"error": {"code": "InUse", "message": "scm/mirrors/billing is used by some objects", "usedBy": list(used_by), **({"usedByHidden": hidden} if hidden else {}),
                         "fix": "Change or delete them first: nereus build trigger apply <trigger>", "changed": "Nothing was changed."}}


def opened_at(opened, size, start="#/scm/mirrors/billing", may=True, screen=None, mirrors=reefs.MIRRORS, wait=True, **api):
  page = opened(size, "light", api={**reefs.api(screen=screen or reefs.SCREEN, more=(BUILD,)), "/v1/build/triggers": (200, {"items": [
    {"apiVersion": "build.getnereus.dev/v1alpha1", "kind": "Trigger", "metadata": {"name": "hello"}, "spec": {"branch": "main"}, "status": {}}]})})
  page.locator('#tabs [data-tab="scm"]').wait_for(state="attached")
  stand = Api(page, mirrors, may, **api)
  page.evaluate("(hash) => { location.hash = hash; }", start)
  page.locator("nereus-reef-screen:visible .nk-split:not([data-loading])").wait_for()
  if wait:
    page.locator('nereus-reef-screen:visible[data-can-delete="known"]').wait_for()
  return page, stand


# The opened item's buttons: in its bar, or in the shell's over a table (#4694).
ITEM_BAR = "nereus-reef-screen:visible .nk-split:not([data-list='table']) .nk-item-bar, #shell-commands:visible"


ITEM_MORE = "nereus-reef-screen:visible .nk-itab-head [data-act='more']"


def acts(page):
  """What the header of an item in tabs offers: Edit when it is there, then its more menu."""
  page.locator(ITEM_MORE).click()
  menu = page.get_by_role("menuitem")
  menu.first.wait_for()
  found = ["Edit"] * page.locator("nereus-reef-screen:visible .nk-itab-head [data-act='edit']").count() + menu.all_inner_texts()
  page.keyboard.press("Escape")
  menu.first.wait_for(state="detached")
  return found


def press(page):
  """Presses the item's Delete, from its bar, the shell's over a table, or, when it left the bar, from its More. An item in tabs (#4867) has it
  in the more menu of its own header."""
  page.locator(f"{ITEM_BAR}, {ITEM_MORE}").locator("visible=true").first.wait_for()
  if page.locator(ITEM_MORE).count():
    page.locator(ITEM_MORE).click()
    page.get_by_role("menuitem", name=re.compile("^(Delete|Apagar)$")).click()
    return
  bar = page.locator(ITEM_BAR)
  button = bar.locator('[data-act="delete"]')
  button.wait_for(state="attached")
  if button.get_attribute("data-away") is None:
    button.click()
  else:
    bar.locator(".nk-item-more").click()
    page.locator('.nk-menu [role="menuitem"]', has_text=re.compile("^Delete$|^Apagar$")).click()


def dialog_in(page, expect, state="ready"):
  box = page.locator(DIALOG)
  expect(box).to_have_attribute("data-state", state)
  return box


def confirm(page, name="billing"):
  page.locator(f'{DIALOG} input[name="confirm-name"]').fill(name)
  page.locator(f'{DIALOG} [data-act="ok"]').click()


def told(page, expect, words):
  """The green's words, said again once it closed; no message says them too."""
  expect(page.locator(".nk-outcome-said")).to_have_text(words)
  expect(page.locator(DIALOG)).to_have_count(0)


def red(page, expect, title, why=None):
  """The red over the dialog, with its ways out in view."""
  panel = page.locator(f'{DIALOG} .nk-outcome[data-kind="failed"]')
  expect(panel.locator(".nk-outcome-title")).to_have_text(title)
  if why:
    expect(panel.locator(".nk-outcome-why")).to_contain_text(why)
  for act in ("again", "form"):
    expect(panel.locator(f'[data-act="{act}"]')).to_be_in_viewport(ratio=1)
  return panel


# The codes of a 503 that say what became of the delete; any other failure of the API may have done it.
SURE = ("ReefMissing", "Incomplete")


def refusal(page, expect, name, held, words):
  """The red a delete ends in, for what the stand answered it: held as Api takes it. None of the API's raw words."""
  unknown = held == "abort" or (held[0] >= 500 and held[1].get("error", {}).get("code") not in SURE)
  panel = red(page, expect, f"{name} may not have been deleted" if unknown else f"{name} was not deleted", words)
  expect(panel).not_to_contain_text("raw words")
  return panel


def go_back(expect, panel):
  """From the red to the dialog, as it was."""
  panel.locator('[data-act="form"]').click()
  expect(panel).to_have_count(0)


def fits(page, expect, box):
  """In the window, its buttons in view with no scroll, and two short sentences at most."""
  for button in box.locator(".nk-dialog-actions button").all():
    expect(button).to_be_in_viewport(ratio=1)
  # Clear of what is over them, and of the dialog's own edge.
  over, under = page.evaluate("""(at) => {
    const box = document.querySelector(at), actions = box.querySelector(".nk-dialog-actions"), last = actions.querySelector("button").getBoundingClientRect();
    const before = [...box.children].filter((each) => each !== actions && each.getClientRects().length).at(-1).getBoundingClientRect();
    return [last.top - before.bottom, box.getBoundingClientRect().bottom - last.bottom];
  }""", DIALOG)
  assert over >= 12 and 20 <= under <= 28, (over, under)
  page.wait_for_function("(at) => { const node = document.querySelector(at); return node.scrollHeight <= node.clientHeight + 1 && node.scrollWidth <= node.clientWidth + 1; }", arg=DIALOG)
  text = " ".join(box.locator(".project-delete-text").all_inner_texts())
  assert len(text.split()) <= 20 and len(re.findall(r"[.!?](?:\s|$)", text)) <= 2, text


def shot(page, name, size):
  if os.environ.get("NEREUS_SHOTS"):
    page.wait_for_timeout(300)
    page.screenshot(path=str(pathlib.Path(os.environ["NEREUS_SHOTS"]) / f"{name}-{size[0]}.png"))


def rows(page):
  """The names in the list, of rows or of a table."""
  return page.locator("nereus-reef-screen:visible :is(.nk-pane-row-name, .nk-data-table a[data-kind])")


@pytest.mark.parametrize("size", SIZES)
def test_delete_says_the_declared_lines_asks_the_name_and_the_list_comes_back_without_it(lists_page, size):
  opened, expect = lists_page
  page, stand = opened_at(opened, size)
  shot(page, "item", size)
  press(page)
  box = dialog_in(page, expect)
  expect(box.locator("h2")).to_have_text("Delete billing?")
  expect(box.locator(".project-delete-text")).to_have_text("Its copy, acme/billing, is deleted. The source is not touched.")
  typed, ok = box.locator("input"), box.locator('[data-act="ok"]')
  expect(typed).to_be_focused()
  fits(page, expect, box)
  # The name whole and exact.
  for wrong in ("", "billin", "Billing", "billing ", " billing", "billing2"):
    typed.fill(wrong)
    expect(ok).to_be_disabled()
  page.keyboard.press("Enter")
  typed.fill("billing")
  expect(ok).to_be_enabled()
  shot(page, "confirm", size)
  assert stand.sent == []
  ok.click()
  expect(box).to_have_count(0)
  told(page, expect, "billing deleted")
  expect(rows(page)).to_have_text(["legacy", "reports", "storefront"])
  assert stand.sent == ["mirrors/billing"]
  expect(page).to_have_url(re.compile("#/scm/mirrors$"))
  expect(page.locator('nereus-reef-screen .nk-pane-row[data-id="legacy"]')).to_be_focused()
  expect(page.locator("nereus-reef-screen .nk-split")).to_have_attribute("data-pane", "item" if size == DESKTOP else "list")
  shot(page, "after", size)


def test_a_connection_and_a_mirror_with_no_copy_say_what_they_have(lists_page):
  opened, expect = lists_page
  page, _ = opened_at(opened, SHORT, "#/scm/connections/labs")
  press(page)
  expect(dialog_in(page, expect).locator(".project-delete-text")).to_have_text("The App stays installed on example-labs.")
  page.locator(f'{DIALOG} [data-act="cancel"]').click()
  page.evaluate("() => { location.hash = '#/scm/mirrors/legacy'; }")
  expect(page.locator("nereus-reef-screen .nk-item-title")).to_contain_text("legacy")
  press(page)
  expect(dialog_in(page, expect).locator(".project-delete-text")).to_have_text("The source is not touched.")


@pytest.mark.parametrize("may", [False, (503, {}), (404, {})])
@pytest.mark.parametrize("size", [PHONE, DESKTOP])
def test_who_may_not_and_who_was_not_answered_see_no_delete(lists_page, size, may):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, may=may)
  assert stand.asked[0] == {"verb": "delete", "reef": "scm", "kinds": "mirrors"}
  expect(page.locator('nereus-reef-screen [data-act="delete"]')).to_have_count(0)


def test_a_kind_that_declares_no_delete_asks_nothing_and_draws_none(lists_page):
  opened, expect = lists_page
  screen = copy.deepcopy(reefs.SCREEN)
  for kind in screen["kinds"]:
    kind.pop("delete")
  page, stand = opened_at(opened, DESKTOP, wait=False, screen=screen)
  expect(page.locator("nereus-reef-screen .nk-item-title")).to_contain_text("billing")
  expect(page.locator('nereus-reef-screen [data-act="delete"]')).to_have_count(0)
  assert stand.asked == []


def test_can_i_is_asked_at_the_object_s_owner_once_and_a_failed_one_with_the_next_read(lists_page):
  opened, expect = lists_page
  owned = copy.deepcopy(reefs.MIRRORS)
  for each in owned[:2]:
    each["spec"]["owner"] = {"kind": "Project", "id": "prj-pay"}
  page, stand = opened_at(opened, DESKTOP, may=(503, {}), mirrors=owned)
  assert [each.get("owner") for each in stand.asked] == [{"kind": "Project", "id": "prj-pay"}]
  stand.may = True
  page.evaluate("() => document.querySelector('nereus-reef-screen').refresh()")
  expect(page.locator('nereus-reef-screen [data-act="delete"]')).to_be_visible()
  page.locator('nereus-reef-screen .nk-pane-row[data-id="storefront"]').click()
  expect(page.locator("nereus-reef-screen .nk-item-title")).to_contain_text("storefront")
  page.evaluate("() => document.querySelector('nereus-reef-screen').refresh()")
  assert len(stand.asked) == 2


def test_delete_is_last_of_the_item_s_own_in_the_error_colour_and_leaves_an_open_dialog_its_way_back(lists_page):
  opened, expect = lists_page
  page, stand = opened_at(opened, DESKTOP, may=(503, {}))
  yaml = page.locator("nereus-reef-screen .nk-item-bar .nk-bar-button", has_text="Show YAML")
  yaml.focus()
  stand.may = True
  page.evaluate("() => document.querySelector('nereus-reef-screen').refresh()")
  button = page.locator('nereus-reef-screen [data-act="delete"]')
  expect(button).to_be_visible()
  expect(yaml).to_be_focused()
  expect(page.locator("nereus-reef-screen .nk-item-bar .nk-bar-button:visible")).to_have_text(["Delete", "Show YAML", "Command", "Close"])
  expect(button).to_have_attribute("data-danger", "")
  page.wait_for_function("""() => {
    const [remove, yaml] = ["Delete", "Show YAML"].map((word) => [...document.querySelectorAll("nereus-reef-screen .nk-item-bar .nk-bar-button")].find((each) => each.textContent.trim() === word));
    return getComputedStyle(remove).color !== getComputedStyle(yaml).color;
  }""")


@pytest.mark.parametrize("size", SIZES)
def test_a_mirror_in_use_lists_what_uses_it_and_each_opens(lists_page, size):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, held=in_use("build/build/hello-1", "build/trigger/hello", "delivery/delivery/apps/hello-dev", hidden=2))
  press(page)
  confirm(page)
  box = dialog_in(page, expect, "held")
  expect(box.locator("h2")).to_have_text("billing cannot be deleted yet")
  expect(box.locator(".project-delete-text")).to_have_text("These still use it: change or delete them first. 2 more are hidden from you.")
  expect(box.locator("li")).to_have_text(["build/hello-1Build", "trigger/helloBuild", "delivery/hello-devDelivery"])
  expect(box).not_to_contain_text("apps")
  fits(page, expect, box)
  shot(page, "refused", size)
  link = box.locator("a")
  expect(link).to_have_count(1)
  page.wait_for_function("(at) => document.querySelector(`${at} a`).getBoundingClientRect().height >= 44", arg=DIALOG)
  link.click()
  expect(box).to_have_count(0)
  expect(page).to_have_url(re.compile("#/build/triggers/hello$"))
  expect(page.locator("nereus-reef-screen:visible .nk-item-title")).to_contain_text("hello")
  assert stand.sent == ["mirrors/billing"]


@pytest.mark.parametrize("size", SIZES)
def test_a_long_list_scrolls_inside_and_the_buttons_stay(lists_page, size):
  opened, expect = lists_page
  page, _ = opened_at(opened, size, held=in_use(*[f"build/trigger/a-trigger-with-a-long-name-{at:03}" for at in range(130)]))
  press(page)
  confirm(page)
  box = dialog_in(page, expect, "held")
  expect(box.locator("li")).to_have_count(101)
  expect(box.locator("li").last).to_have_text("And 30 more.")
  fits(page, expect, box)
  shot(page, "refused-long", size)
  box.locator('[data-act="cancel"]').click()
  expect(rows(page)).to_have_count(4)


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("held, words", [
  ((403, reefs.FORBIDDEN), "You may not delete billing: ask an administrator."), ((500, {}), "The API failed before it confirmed."),
  ((422, {"error": {"code": "Invalid", "message": "raw words"}}), "The API refused it: ask an administrator."),
  ((409, {"error": {"code": "Refused", "message": "acme/billing still has 2 <b>tags</b>: delete them first. Then try again.\n  Nothing was changed."}}), "acme/billing still has 2 <b>tags</b>: delete them first."),
  ("abort", "The connection dropped before the API answered."),
])
def test_any_other_failure_is_said_with_its_reason_and_the_dialog_stays(lists_page, size, held, words):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, held=held)
  press(page)
  confirm(page)
  unknown = held == "abort" or held[0] == 500
  panel = red(page, expect, "billing may not have been deleted" if unknown else "billing was not deleted", words)
  shot(page, f"failed-{held if held == 'abort' else held[0]}", size)
  stand.held = None
  panel.locator('[data-act="again"]').click()
  told(page, expect, "billing deleted")
  assert stand.sent == ["mirrors/billing"] * 2


def test_a_403_asks_the_right_again(lists_page):
  opened, expect = lists_page
  page, stand = opened_at(opened, DESKTOP, held=(403, reefs.FORBIDDEN))
  press(page)
  confirm(page)
  red(page, expect, "billing was not deleted").locator('[data-act="form"]').click()
  expect(page.locator(f"{DIALOG} .nk-outcome")).to_have_count(0)
  stand.may = False
  page.keyboard.press("Escape")
  expect(page.locator('nereus-reef-screen [data-act="delete"]')).to_have_count(0)


@pytest.mark.parametrize("size", [PHONE, DESKTOP])
def test_what_still_goes_is_shown_as_being_deleted_until_it_is_gone(lists_page, size):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, stays=True)
  press(page)
  confirm(page)
  view = page.locator("nereus-reef-screen:visible")
  told(page, expect, "Deleting billing")
  expect(view.locator(".nk-item-title .nk-state-chip")).to_have_text("Deleting")
  expect(view.locator('[data-act="delete"]')).to_have_count(0)
  expect(view.locator(".nk-item-head .nk-notice")).to_be_hidden()
  shot(page, "deleting", size)
  stand.items["mirrors"].remove(stand.named("mirrors", "billing"))
  # Read again on its own.
  expect(page.locator(".nk-snack")).to_contain_text("billing deleted", timeout=8000)
  expect(rows(page)).to_have_text(["legacy", "reports", "storefront"])
  expect(page).to_have_url(re.compile("#/scm/mirrors$"))
  assert stand.sent == ["mirrors/billing"]


def test_one_delete_is_sent_however_often_it_is_pressed_and_nothing_closes_the_dialog_meanwhile(lists_page):
  opened, expect = lists_page
  page, stand = opened_at(opened, DESKTOP)
  stand.hold = True
  press(page)
  box = dialog_in(page, expect)
  box.locator("input").fill("billing")
  with page.expect_request(lambda request: request.method == "DELETE"):
    page.evaluate("""() => { const ok = document.querySelector('.project-delete [data-act="ok"]'); ok.click(); ok.click(); ok.disabled = false; ok.click(); }""")
  page.keyboard.press("Enter")
  page.keyboard.press("Escape")
  expect(box).to_be_visible()
  expect(box.locator('[data-act="cancel"]')).to_be_disabled()
  assert stand.sent == ["mirrors/billing"]
  stand.deleted(stand.waiting[0], "mirrors", "billing")
  told(page, expect, "billing deleted")
  assert stand.sent == ["mirrors/billing"]


def test_a_mirror_gone_under_the_open_dialog_keeps_it_and_sends_no_delete(lists_page):
  """The live refresh closes the item, not the dialog the person is typing in."""
  opened, expect = lists_page
  page, stand = opened_at(opened, PHONE)
  press(page)
  box = dialog_in(page, expect)
  stand.items["mirrors"].remove(stand.named("mirrors", "billing"))
  page.evaluate("() => document.querySelector('nereus-reef-screen').refresh()")
  expect(rows(page)).to_have_text(["legacy", "reports", "storefront"])
  expect(box).to_be_visible()
  confirm(page)
  told(page, expect, "billing was already deleted")
  assert stand.sent == []


def test_a_lost_answer_tried_again_reads_the_list_first(lists_page):
  """The delete ran and its answer was lost: the second press sends none."""
  opened, expect = lists_page
  page, stand = opened_at(opened, SHORT, held="abort")
  press(page)
  confirm(page)
  panel = red(page, expect, "billing may not have been deleted")
  stand.items["mirrors"].remove(stand.named("mirrors", "billing"))
  stand.held = None
  panel.locator('[data-act="again"]').click()
  told(page, expect, "billing deleted")
  expect(rows(page)).to_have_text(["legacy", "reports", "storefront"])
  assert stand.sent == ["mirrors/billing"]


@pytest.mark.parametrize("size", [SHORT, DESKTOP])
def test_two_items_of_one_name_send_no_delete(lists_page, size):
  """The address says the name alone, so the API would choose which one goes."""
  opened, expect = lists_page
  other = reefs.mirror("billing", created="2026-12-01T10:00:00Z")
  other["metadata"]["uid"] = "uid-other"
  page, stand = opened_at(opened, size, "#/scm/mirrors", mirrors=[*reefs.MIRRORS, other], wait=False)
  page.locator('nereus-reef-screen .nk-pane-row[data-id="billing"]').nth(1).click()
  press(page)
  confirm(page)
  red(page, expect, "billing was not deleted", "More than one item has this name: ask an administrator.")
  assert stand.sent == []


@pytest.mark.parametrize("size", [PHONE, DESKTOP])
def test_a_404_of_the_delete_with_the_item_still_listed_is_a_refusal(lists_page, size):
  """The list held it a moment before: what the API did not find is the address, and nothing was deleted."""
  opened, expect = lists_page
  page, stand = opened_at(opened, size, held=(404, {"error": {"code": "NotFound", "message": "mirror billing not found"}}))
  page.evaluate("""() => {
    window.saidDeleting = false;
    new MutationObserver(() => { window.saidDeleting ||= [...document.querySelectorAll(".nk-snack, .nk-state-chip")].some((each) => each.textContent.includes("Deleting")); })
      .observe(document.body, { subtree: true, childList: true, characterData: true });
  }""")
  press(page)
  confirm(page)
  panel = red(page, expect, "billing was not deleted", "The API refused it: ask an administrator.")
  panel.locator('[data-act="form"]').click()
  expect(panel).to_have_count(0)
  page.locator(f'{DIALOG} [data-act="cancel"]').click()
  view = page.locator("nereus-reef-screen:visible")
  expect(view.locator(".nk-item-title")).to_contain_text("billing")
  expect(view.locator('[data-act="delete"]')).to_have_count(1)
  page.wait_for_function("() => window.saidDeleting === false")
  assert stand.sent == ["mirrors/billing"]


def test_a_mirror_gone_meanwhile_sends_no_delete_and_is_said(lists_page):
  opened, expect = lists_page
  page, stand = opened_at(opened, SHORT)
  press(page)
  stand.items["mirrors"].remove(stand.named("mirrors", "billing"))
  confirm(page)
  told(page, expect, "billing was already deleted")
  expect(rows(page)).to_have_count(3)
  assert stand.sent == []


@pytest.mark.parametrize("change", ["uid", "creationTimestamp", "another-copy"])
@pytest.mark.parametrize("size", [SHORT, DESKTOP])
def test_a_mirror_changed_meanwhile_is_not_deleted_and_the_step_opens_it_as_it_is(lists_page, size, change):
  opened, expect = lists_page
  page, stand = opened_at(opened, size)
  press(page)
  now = stand.named("mirrors", "billing")
  if change == "another-copy":
    now["status"]["repository"] = "acme/other"
  else:
    now["metadata"][change] = {"uid": "uid-made-again", "creationTimestamp": "2026-12-24T10:00:00Z"}[change]
  confirm(page)
  message = page.locator(".nk-snack")
  expect(message).to_contain_text("billing was not deleted")
  expect(message).to_contain_text("It changed meanwhile.")
  assert stand.sent == []
  shot(page, "changed", size)
  message.get_by_role("button", name="Delete again").click()
  box = dialog_in(page, expect)
  if change == "another-copy":
    expect(box.locator(".project-delete-text")).to_contain_text("acme/other")
  confirm(page)
  told(page, expect, "billing deleted")
  assert stand.sent == ["mirrors/billing"]


@pytest.mark.parametrize("way", ["Escape", "cancel", "back"])
@pytest.mark.parametrize("size", [PHONE, SHORT])
def test_a_dialog_left_open_closes_and_the_portal_answers_again(lists_page, size, way):
  """#4073 (a confirmation left open froze the portal on a phone)."""
  opened, expect = lists_page
  page, stand = opened_at(opened, size, "#/scm/mirrors", wait=False)
  page.locator('nereus-reef-screen .nk-pane-row[data-id="billing"]').click()
  press(page)
  box = dialog_in(page, expect)
  if way == "Escape":
    page.keyboard.press("Escape")
  elif way == "cancel":
    box.locator('[data-act="cancel"]').click()
  else:
    page.go_back()
  expect(box).to_have_count(0)
  if way == "back":
    expect(page.locator("nereus-reef-screen .nk-split")).to_have_attribute("data-pane", "list")
  else:
    away = page.locator('nereus-reef-screen [data-act="delete"]').get_attribute("data-away") is not None
    expect(page.locator("nereus-reef-screen").locator(".nk-item-more" if away else '[data-act="delete"]')).to_be_focused()
    page.locator("#app-back").click()
  page.locator('nereus-reef-screen .nk-pane-row[data-id="legacy"]').click()
  expect(page.locator("nereus-reef-screen .nk-item-title")).to_contain_text("legacy")
  assert stand.sent == []


def test_an_answer_after_back_is_said_and_moves_nobody(lists_page):
  opened, expect = lists_page
  page, stand = opened_at(opened, PHONE, "#/build/triggers", wait=False)
  page.evaluate("() => { location.hash = '#/scm/mirrors/billing'; }")
  stand.hold = True
  press(page)
  with page.expect_request(lambda request: request.method == "DELETE"):
    confirm(page)
  page.go_back()
  expect(page).to_have_url(re.compile("#/build/triggers$"))
  stand.deleted(stand.waiting[0], "mirrors", "billing")
  expect(page.locator(DIALOG)).to_have_count(0)
  told(page, expect, "billing deleted")
  expect(page).to_have_url(re.compile("#/build/triggers$"))
  expect(page.locator("nereus-reef-screen:visible .nk-pane-row-name")).to_have_text(["hello"])


def test_the_item_drawn_again_under_the_dialog_keeps_it_and_a_cancel_gives_the_focus_back(lists_page):
  opened, expect = lists_page
  page, stand = opened_at(opened, DESKTOP)
  press(page)
  box = dialog_in(page, expect)
  box.locator("input").fill("bil")
  stand.named("mirrors", "billing")["status"]["branch"] = "next"
  page.evaluate("() => document.querySelector('nereus-reef-screen').refresh()")
  expect(page.locator("nereus-reef-screen .nk-facts dd").nth(1)).to_have_text("next")
  expect(box.locator("input")).to_have_value("bil")
  page.keyboard.press("Escape")
  expect(page.locator('nereus-reef-screen [data-act="delete"]')).to_be_focused()


@pytest.mark.parametrize("size", [SHORT, DESKTOP])
def test_a_contract_and_an_answer_that_lie_are_text_and_leave_the_buttons_in_view(lists_page, size):
  """OWASP A03: markup is text, and no line, name or value takes the buttons out of the window."""
  opened, expect = lists_page
  bad = '<img src=x onerror="document.title=1">'
  screen = copy.deepcopy(reefs.SCREEN)
  screen["kinds"][1]["delete"] = [{"en": f"{bad} {{copy}}"}, {"en": "word " * 39}, {"en": "A third."}]
  name = "a" * 253
  long = reefs.mirror(name)
  long["status"]["repository"] = "x" * 3000
  page, _ = opened_at(opened, size, f"#/scm/mirrors/{name}", screen=screen, mirrors=[long], held=in_use(f"build/trigger/{bad[:8]}", "javascript:x/y/z", "https://evil.example/x"))
  press(page)
  box = dialog_in(page, expect)
  expect(box.locator(".project-delete-text")).to_contain_text(bad)
  expect(box.locator(".project-delete-text")).not_to_contain_text("A third.")
  expect(box.locator("label")).to_contain_text(f"Type {name} to confirm")
  for button in box.locator(".nk-dialog-actions button").all():
    expect(button).to_be_in_viewport(ratio=1)
  page.wait_for_function("(at) => { const node = document.querySelector(at); return node.scrollWidth <= node.clientWidth + 1; }", arg=DIALOG)
  shot(page, "lies", size)
  confirm(page, name)
  box = dialog_in(page, expect, "held")
  expect(box.locator("img")).to_have_count(0)
  # Its one link is the portal's own.
  expect(box.locator("a")).to_have_count(1)
  expect(box.locator("a")).to_have_attribute("href", re.compile("^#/build/triggers/"))
  assert page.title() != "1"


@pytest.mark.parametrize("size", SIZES)
def test_the_dialog_in_portuguese(lists_page, size):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, held=in_use("build/trigger/hello", hidden=1))
  page.evaluate("() => { document.querySelector('nereus-reef-screen').lang = 'pt-BR'; }")
  press(page)
  box = dialog_in(page, expect)
  expect(box.locator("h2")).to_have_text("Apagar billing?")
  expect(box.locator(".project-delete-text")).to_have_text("A cópia, acme/billing, é apagada. A origem não é alterada.")
  expect(box.locator("label")).to_contain_text("Digite billing para confirmar")
  fits(page, expect, box)
  shot(page, "confirm-pt", size)
  confirm(page)
  box = dialog_in(page, expect, "held")
  expect(box.locator("h2")).to_have_text("Ainda não dá para apagar billing")
  expect(box.locator(".project-delete-text")).to_have_text("Estes ainda usam este item: altere ou apague antes. Há mais 1 que você não pode ver.")
  fits(page, expect, box)
  shot(page, "refused-pt", size)
  box.locator('[data-act="cancel"]').click()
  stand.held = None
  press(page)
  confirm(page)
  told(page, expect, "Item apagado: billing")


@pytest.mark.parametrize("size", [PHONE, DESKTOP])
@pytest.mark.parametrize("answer", ["abort", (503, {"error": {"code": "Unavailable", "message": "try again"}})])
def test_a_delete_with_no_answer_may_have_been_done_and_try_again_reads_first(lists_page, size, answer):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, held=answer)
  press(page)
  confirm(page)
  panel = red(page, expect, "billing may not have been deleted", "Check the list before you delete again.")
  shot(page, "unknown", size)
  stand.items["mirrors"].remove(stand.named("mirrors", "billing"))
  panel.locator('[data-act="again"]').click()
  told(page, expect, "billing deleted")
  expect(rows(page)).to_have_text(["legacy", "reports", "storefront"])
  expect(page.locator(".nk-snack")).to_have_count(0)
  assert stand.sent == ["mirrors/billing"]


def test_one_made_again_under_the_name_after_a_lost_answer_is_not_deleted(lists_page):
  opened, expect = lists_page
  page, stand = opened_at(opened, DESKTOP, held="abort")
  press(page)
  confirm(page)
  panel = red(page, expect, "billing may not have been deleted")
  stand.named("mirrors", "billing")["metadata"]["uid"] = "uid-of-another"
  stand.held = None
  panel.locator('[data-act="again"]').click()
  told(page, expect, "billing deleted")
  expect(rows(page)).to_have_text(["billing", "legacy", "reports", "storefront"])
  assert stand.sent == ["mirrors/billing"]


def test_back_after_a_lost_answer_reads_and_a_delete_not_done_keeps_the_name_typed(lists_page):
  opened, expect = lists_page
  page, stand = opened_at(opened, PHONE, held="abort")
  press(page)
  confirm(page)
  red(page, expect, "billing may not have been deleted").locator('[data-act="form"]').click()
  box = page.locator(DIALOG)
  expect(box.locator(".nk-outcome")).to_have_count(0)
  expect(box.locator('input[name="confirm-name"]')).to_have_value("billing")
  stand.held = None
  box.locator('[data-act="ok"]').click()
  told(page, expect, "billing deleted")
  assert stand.sent == ["mirrors/billing"] * 2


def test_a_delete_with_the_sign_in_ended_asks_to_sign_in_again(lists_page):
  opened, expect = lists_page
  page, _ = opened_at(opened, DESKTOP, held=(401, {"error": {"code": "Unauthenticated", "message": "no token"}}))
  press(page)
  confirm(page)
  panel = page.locator(f'{DIALOG} .nk-outcome[data-kind="failed"]')
  expect(panel.locator(".nk-outcome-title")).to_have_text("billing was not deleted")
  expect(panel.locator('[data-act="signin"]')).to_be_visible()


def test_a_delete_an_approval_holds_says_that_it_waits(lists_page):
  opened, expect = lists_page
  page, _ = opened_at(opened, DESKTOP, held=(409, {"error": {"code": "Held", "message": "waits for its Approval"}}))
  press(page)
  confirm(page)
  # Neither green nor red: the dialog says it, as a Project's does.
  expect(page.locator(f"{DIALOG} .nk-notice")).to_have_text("billing waits for an approval: nothing changes before it is given.")
  expect(page.locator(".nk-outcome")).to_have_count(0)
  page.keyboard.press("Escape")
  expect(page.locator(DIALOG)).to_have_count(0)
  expect(page.locator("nereus-reef-screen:visible .nk-item-title")).to_contain_text("billing")


def test_a_delete_the_api_failed_says_so_in_portuguese(lists_page):
  opened, expect = lists_page
  page, _ = opened_at(opened, DESKTOP, held=(503, {"error": {"code": "Unavailable", "message": "raw words"}}))
  page.evaluate("() => { document.querySelector('nereus-reef-screen').lang = 'pt-BR'; }")
  press(page)
  confirm(page)
  panel = red(page, expect, "Item talvez não apagado: billing", "A API falhou antes de confirmar.")
  expect(panel).not_to_contain_text("conexão")


@pytest.mark.parametrize("when", ["first", "again"])
def test_a_list_the_api_does_not_find_is_no_deleted_item(lists_page, when):
  """A 404 of the list says nothing of the item: nothing is said to be gone, and no delete is sent on it."""
  opened, expect = lists_page
  page, stand = opened_at(opened, DESKTOP, held="abort" if when == "again" else None)
  press(page)
  if when == "again":
    confirm(page)
    panel = red(page, expect, "billing may not have been deleted")
  page.route(re.compile(r"/v1/scm/mirrors$"), lambda route: route.fulfill(status=404, json={"error": {"code": "NotFound", "message": "no such path"}}))
  if when == "again":
    panel.locator('[data-act="again"]').click()
  else:
    confirm(page)
  # The second red grows over the first, which then goes.
  expect(page.locator(f"{DIALOG} .nk-outcome-why", has_text="The API could not check it: try again.")).to_be_visible()
  expect(page.locator(f"{DIALOG} .nk-outcome")).to_have_count(1)
  red(page, expect, "billing may not have been deleted" if when == "again" else "billing was not deleted")
  assert stand.sent == (["mirrors/billing"] if when == "again" else [])
