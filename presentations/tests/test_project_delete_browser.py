"""A Project's Delete (#3722; the mockup docs/specs/0017-user-onboarding/project-picker-v2.html) in the real portal
(project-delete.js, projects.js, organizations.js) on the Organizations' stand-in API, which answers the delete in the
shapes the API's own test records (cli/tests/fixtures/project-delete.json, api/test_tenancy_delete.py): Delete on the row, its swipe on a phone and the item, only for who may; the dialog
says what the API's dry run says and asks for the name; a 409 lists what holds the Project; and what comes after: the list
without it, the focus on the next row, the active Project left, a second press, a Project already gone, an answer after the
person moved away and an API that does not answer. At 390 x 844, 412 x 640 (the owner's short phone) and a desktop. Skips
when there is no browser. NEREUS_SHOTS=<folder> keeps a picture of each dialog."""
import json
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


projects = load("projects_browser", HERE / "test_projects_browser.py")
org = projects.org
still_page = projects.still_page
baseline = org.baseline
PHONE, SHORT, DESK = org.PHONE, (412, 640), org.DESK
SIZES = [PHONE, SHORT, DESK]
ORG, PAY, CHECKOUT, API, HOOKS, LEDGER = org.ORG, org.PAY, org.CHECKOUT, org.API, org.HOOKS, org.LEDGER
ROUTE = "/v1/tenancy/projects/"
DIALOG = ".project-delete"
UNREACHABLE = "The API could not be reached: check the connection and try again."


def deletes(stand, dry=None):
  """The paths of the deletes sent: the dry runs, the acts, or both."""
  sent = [at for method, at, _ in stand.requests if method == "DELETE"]
  return [at for at in sent if dry is None or at.endswith("?dryRun=true") == dry]


# The API's own answers about the Project web: ready (its dry run), held, incomplete (stopped by a 403) and missing.
RECORDED = json.loads((HERE.parents[2] / "cli" / "tests" / "fixtures" / "project-delete.json").read_text())
SHAPES = {each["plural"]: each for each in [*RECORDED["ready"]["body"]["gone"], *RECORDED["held"]["body"]["error"]["holds"]]}


def said(plural, object_id, name, under, **more):
  """An object as the API says it, on the Project under: a recorded one of its kind, with these names. A node is on itself."""
  shape = SHAPES[plural]
  itself = shape["under"] == f"{shape['singular']} {shape['name']}"
  return {**shape, "id": object_id, "name": name, "under": f"project {name if itself else under}", **more}


def recorded(name):
  return RECORDED[name]["status"], RECORDED[name]["body"]


def in_use(*holds):
  return 409, {"error": {"code": "InUse", "message": "project payments holds 1 bucket (receipts): delete it first.\n  Nothing was changed.", "holds": list(holds)}}


def delete_stand(may=(ORG,), me=org.ME):
  """org_stand with the API's delete of a Project, and can-i delete yes at the nodes of may. ledger and webhooks hold
  nothing but their own team, of three and of one."""
  stand = org.org_stand(me=me)
  for node in may:
    stand.can[("delete", "projects", node)] = (200, {"allowed": True})
  for team, name, owner, people in (("team-ledger0000", "ledger", LEDGER, ["dora-lima", "bruno", "carla"]), ("team-webhooks00", "webhooks", HOOKS, ["bruno"])):
    stand.teams.append({"metadata": {"name": team}, "spec": {"name": name, "owner": {"kind": "Project", "id": owner}}})
    stand.members[team] = [org.member(team, each) for each in people]
  wrote = stand.wrote

  def answer(method, path, body):
    if method != "DELETE" or not path.startswith(ROUTE):
      return wrote(method, path, body)
    target, _, query = path[len(ROUTE):].partition("?")
    node = next((each for each in stand.projects if each["metadata"]["name"] == target), None)
    if node is None:
      return 404, {"error": {"code": "NotFound", "message": f"project {target} does not exist: see 'nereus project list'"}}
    name = node["spec"]["name"]
    holds = [said("projects", each["metadata"]["name"], each["spec"]["name"], name) for each in stand.projects if (each["spec"].get("parent") or {}).get("id") == target]
    for each in stand.reads["/v1/environment/environments"][1]["items"]:
      refs = [each["spec"].get("owner"), *(each["spec"].get("serves") or [])]
      if any(ref and ref.get("id", ref.get("name")) == target for ref in refs):
        holds.append(said("environments", each["metadata"]["name"], each["metadata"]["name"], name))
    teams = [each for each in stand.teams if (each["spec"].get("owner") or {}).get("id") == target]
    own = [each for each in teams if each["spec"]["name"] == name]
    holds += [said("teams", each["metadata"]["name"], each["spec"]["name"], name) for each in teams if each not in own]
    if holds:
      return in_use(*holds)
    gone = [said("teams", each["metadata"]["name"], name, name, members=len(stand.members[each["metadata"]["name"]])) for each in own] + [said("projects", target, name, name)]
    if query == "dryRun=true":
      return 200, {"result": "dryRun", "existed": True, "gone": gone}
    stand.projects.remove(node)
    stand.teams = [each for each in stand.teams if each not in own]
    return 200, {"result": "deleted", "existed": True, "gone": gone}

  stand.wrote = answer
  return stand


def known(page, expect, section="projects"):
  expect(page.locator(f"#{section}")).to_have_attribute("data-can-delete", "known")


def item_delete(page, screen="projects"):
  """Presses the item's Delete, from the bar or, when it left the bar, from its More; of a Project's own screen on a desktop
  (#4695), from the shell's row."""
  if screen == "projects" and page.viewport_size["width"] >= 840:
    page.locator('#shell-commands [data-act="delete"]').click()
    return
  button = page.locator(f'#{screen}-one [data-role="delete"]')
  button.wait_for(state="attached")
  if button.get_attribute("data-away") is None:
    button.click()
  else:
    page.locator(f'#{screen}-one .nk-item-bar .nk-item-more').click()
    page.locator('.nk-menu [role="menuitem"]', has_text=re.compile("^Delete|^Apagar")).click()


def row_delete(page, project, size, screen="projects"):
  """Presses the row's Delete: pointed at on a desktop, by its menu (Shift+F10, as the long press) on a phone; in the table of
  Projects (#4695), ticked and from the strip."""
  if screen == "projects" and size == DESK:
    page.locator(f'#projects-rows [data-act="tick"][data-id="{project}"]').check()
    page.locator('#projects-rows [data-act="ticked-delete"]').click()
    return
  row = page.locator(f'#{screen}-rows [data-kind="project"][data-id="{project}"]')
  if size == DESK:
    row.hover(position={"x": 30, "y": 20})
    page.locator(f'#{screen}-rows .nk-swipe[data-key="{project}"] .nk-swipe-act[data-id="delete"]').click()
  else:
    row.focus()
    page.keyboard.press("Shift+F10")
    page.locator('.nk-menu [role="menuitem"]', has_text=re.compile("^Delete$|^Apagar$")).click()


def dialog_in(page, expect, state):
  box = page.locator(DIALOG)
  expect(box).to_have_attribute("data-state", state)
  return box


def fits(page, expect, box):
  """The dialog in the window, its buttons in view with no scroll of the dialog, and its text at most two sentences."""
  for button in box.locator(".nk-dialog-actions button").all():
    expect(button).to_be_in_viewport(ratio=1)
  projects.until(page, """() => { const node = document.querySelector(".project-delete"); return node.scrollHeight <= node.clientHeight + 1 && node.scrollWidth <= node.clientWidth + 1; }""")
  text = " ".join(box.locator(".project-delete-text").all_inner_texts())
  assert len(text.split()) <= 20 and len(re.findall(r"[.!?](?:\s|$)", text)) <= 2, text


def refresh(page, stand, path="/v1/tenancy/projects"):
  """The shell's refresh, as the live read runs it: the lists read again and drawn, also under an open dialog."""
  before = len(stand.got(path))
  page.evaluate("""() => { document.querySelector("#projects-rows [data-kind]").dataset.before = ""; document.querySelectorAll('[data-act="refresh"]').forEach((each) => each.click()); }""")
  projects.until(page, """() => !document.querySelector("#projects-rows [data-before]")""")
  assert len(stand.got(path)) > before


def asked_delete(stand):
  """The nodes asked by can-i delete, in order."""
  return [body["owner"]["id"] for body in stand.sent("POST", "/v1/authorization/can-i") if body.get("verb") == "delete"]


def shot(page, name, size):
  folder = os.environ.get("NEREUS_SHOTS")
  if folder:
    page.wait_for_timeout(300)
    page.screenshot(path=str(pathlib.Path(folder) / f"{name}-{size[0]}.png"))


def confirm(page, name):
  page.locator(f'{DIALOG} input[name="confirm-name"]').fill(name)
  page.locator(f'{DIALOG} [data-act="ok"]').click()


@pytest.mark.parametrize("size", SIZES)
def test_the_item_s_delete_says_what_goes_asks_the_name_and_the_list_comes_back_without_it(still_page, size):
  opened, expect = still_page
  stand = delete_stand()
  page = projects.opened_on(opened, stand, size, route=f"#/projects/projects/{LEDGER}")
  known(page, expect)
  shot(page, "item", size)
  item_delete(page)
  box = dialog_in(page, expect, "ready")
  expect(box.locator("h2")).to_have_text("Delete ledger?")
  expect(box.locator(".project-delete-text")).to_have_text("Its team ledger goes too, with 3 members. This cannot be undone.")
  expect(box.locator('input[name="confirm-name"]')).to_be_focused()
  ok = box.locator('[data-act="ok"]')
  expect(ok).to_be_disabled()
  fits(page, expect, box)
  # The name as it is, no part of it.
  box.locator("input").fill("ledge")
  expect(ok).to_be_disabled()
  box.locator("input").fill("ledger")
  expect(ok).to_be_enabled()
  shot(page, "ready", size)
  assert deletes(stand) == [f"{ROUTE}{LEDGER}?dryRun=true"]
  ok.click()
  expect(page.locator(DIALOG)).to_have_count(0)
  expect(page.locator(".nk-outcome-said")).to_have_text("ledger deleted")
  assert deletes(stand, dry=False) == [f"{ROUTE}{LEDGER}"]
  projects.rows_are(expect, page, [CHECKOUT, PAY, API, HOOKS])
  # Its item closed, the list shown, the focus on the row that came after it.
  expect(page).to_have_url(f"{stand.url}/#/projects")
  expect(page.locator("#projects-split")).to_have_attribute("data-pane", "list")
  expect(page.locator(f'#projects-rows [data-kind="project"][data-id="{API}"]')).to_be_focused()
  shot(page, "after", size)


@pytest.mark.parametrize("size", SIZES)
def test_the_row_s_delete_stays_on_the_list(still_page, size):
  opened, expect = still_page
  stand = delete_stand()
  page = projects.opened_on(opened, stand, size)
  known(page, expect)
  row_delete(page, HOOKS, size)
  dialog_in(page, expect, "ready")
  page.keyboard.type("webhooks")
  page.keyboard.press("Enter")
  expect(page.locator(".nk-outcome-said")).to_have_text("webhooks deleted")
  projects.rows_are(expect, page, [CHECKOUT, PAY, LEDGER, API])
  # The last row: the focus goes to the one before it.
  expect(page.locator(f'#projects-rows [data-kind="project"][data-id="{API}"]')).to_be_focused()
  expect(page).to_have_url(f"{stand.url}/#/projects")


def test_a_swipe_uncovers_delete_last_on_a_phone(still_page):
  opened, expect = still_page
  page = projects.opened_on(opened, delete_stand(), PHONE)
  known(page, expect)
  acts = page.locator(f'#projects-rows .nk-swipe[data-key="{LEDGER}"] .nk-swipe-act')
  projects.attributes_are(expect, acts, "data-id", ["new-env", "activate", "delete"])
  expect(acts.last).to_have_attribute("data-danger", "")
  row = page.locator(f'#projects-rows [data-kind="project"][data-id="{LEDGER}"]')
  box = row.bounding_box()
  y = box["y"] + box["height"] / 2
  page.mouse.move(340, y)
  page.mouse.down()
  for step in range(1, 9):
    page.mouse.move(340 - 30 * step, y + 2)
  page.mouse.up()
  expect(page.locator(f'#projects-rows .nk-swipe[data-key="{LEDGER}"]')).to_have_attribute("data-open", "")
  shot(page, "swipe", PHONE)
  acts.last.click()
  dialog_in(page, expect, "ready")


@pytest.mark.parametrize("size", SIZES)
def test_a_project_that_holds_something_lists_it_with_where_it_is_and_opens_there(still_page, size):
  opened, expect = still_page
  stand = delete_stand()
  page = projects.opened_on(opened, stand, size, route=f"#/projects/projects/{PAY}")
  known(page, expect)
  item_delete(page)
  box = dialog_in(page, expect, "held")
  expect(box.locator("h2")).to_have_text("payments cannot be deleted yet")
  expect(box.locator(".project-delete-text")).to_have_text("It still holds these: delete or move them first.")
  expect(box.locator(".project-delete-name")).to_have_text(["payments-api", "ledger", "pay-dev", "shared-qa", "payments-oncall"])
  expect(box.locator(".project-delete-line", has_text="Sub-project in payments")).to_have_count(2)
  expect(box.locator("input")).to_have_count(0)
  fits(page, expect, box)
  shot(page, "held", size)
  box.locator('[data-act="open"]').click()
  expect(page).to_have_url(f"{stand.url}/#/projects/open/{PAY}/sub-projects")
  assert deletes(stand, dry=False) == []


@pytest.mark.parametrize("size", [SHORT, DESK])
def test_a_long_list_scrolls_inside_and_a_kind_with_no_screen_here_only_closes(still_page, size):
  opened, expect = still_page
  stand = delete_stand()
  names = [f"bucket-{at}-with-a-rather-long-name-that-wraps" for at in range(40)] + ["<img src=x onerror=alert(1)>"]
  stand.answers[("DELETE", f"{ROUTE}{LEDGER}?dryRun=true")] = in_use(*(said("buckets", each, each, "ledger") for each in names))
  page = projects.opened_on(opened, stand, size, route=f"#/projects/projects/{LEDGER}")
  known(page, expect)
  item_delete(page)
  box = dialog_in(page, expect, "held")
  expect(box.locator("li")).to_have_count(41)
  expect(box.locator("li").last).to_contain_text("<img src=x onerror=alert(1)>")
  expect(box.locator("li img")).to_have_count(0)
  fits(page, expect, box)
  # The keys reach what is out of sight.
  scrolls = box.locator(".project-delete-list")
  expect(scrolls).to_have_attribute("tabindex", "0")
  projects.until(page, """() => { const node = document.querySelector(".project-delete-list"); return node.scrollHeight > node.clientHeight; }""")
  expect(box.locator(".nk-dialog-actions button")).to_have_text(["Close"])
  shot(page, "long", size)
  box.locator('[data-act="cancel"]').click()
  expect(page.locator(DIALOG)).to_have_count(0)


@pytest.mark.parametrize("size", [PHONE, DESK])
def test_only_who_may_delete_a_project_sees_it(still_page, size):
  opened, expect = still_page
  # A right on payments-api alone: on it and on what is under it.
  stand = delete_stand(may=(API,))
  page = projects.opened_on(opened, stand, size, route=f"#/projects/projects/{LEDGER}")
  known(page, expect)
  if size == DESK:
    projects.attributes_are(expect, page.locator('#projects-rows [data-act="tick"]'), "data-id", [API, HOOKS])
    expect(page.locator('#shell-commands [data-act="command"]')).to_be_visible()
    expect(page.locator('#shell-commands [data-act="delete"]')).to_have_count(0)
  else:
    expect(page.locator("#projects-rows .nk-swipe-act[data-id=delete]")).to_have_count(2)
    for each in (API, HOOKS):
      expect(page.locator(f'#projects-rows .nk-swipe[data-key="{each}"] .nk-swipe-act[data-id="delete"]')).to_have_count(1)
    expect(page.locator('#projects-one [data-role="delete"]')).to_have_count(0)
  assert {"verb": "delete", "reef": "tenancy", "kinds": "projects", "owner": {"kind": "project", "id": API}} in stand.sent("POST", "/v1/authorization/can-i")


def test_the_active_project_deleted_leaves_the_bar_for_its_parent(still_page):
  opened, expect = still_page
  stand = delete_stand()
  page = projects.opened_on(opened, stand, DESK, route=f"#/projects/projects/{HOOKS}")
  page.locator('#shell-commands [data-act="activate"]').click()
  current = page.locator('#context-crumb .context-part[aria-current="true"]')
  expect(current).to_contain_text("webhooks")
  known(page, expect)
  item_delete(page)
  dialog_in(page, expect, "ready")
  confirm(page, "webhooks")
  expect(page.locator(".nk-outcome-said")).to_have_text("webhooks deleted")
  expect(current).to_contain_text("payments-api")
  projects.rows_are(expect, page, [API])
  expect(page.locator(f'#projects-rows [data-kind="project"][data-id="{API}"]')).to_be_focused()


def test_a_second_press_sends_nothing_more_and_nothing_closes_the_dialog_meanwhile(still_page):
  opened, expect = still_page
  stand = delete_stand()
  gate = stand.hold("DELETE", f"{ROUTE}{LEDGER}")
  page = projects.opened_on(opened, stand, PHONE, route=f"#/projects/projects/{LEDGER}")
  known(page, expect)
  item_delete(page)
  box = dialog_in(page, expect, "ready")
  box.locator("input").fill("ledger")
  page.evaluate("""() => { const ok = document.querySelector('.project-delete [data-act="ok"]'); ok.click(); ok.click(); }""")
  expect(box.locator('[data-act="ok"]')).to_have_attribute("aria-busy", "true")
  box.locator("input").press("Enter")
  page.keyboard.press("Escape")
  expect(box).to_be_visible()
  expect(box.locator('[data-act="cancel"]')).to_be_disabled()
  gate.set()
  expect(page.locator(".nk-outcome-said")).to_have_text("ledger deleted")
  assert deletes(stand, dry=False) == [f"{ROUTE}{LEDGER}"]


def test_a_project_deleted_by_someone_else_is_said_and_leaves_the_list(still_page):
  opened, expect = still_page
  stand = delete_stand()
  page = projects.opened_on(opened, stand, DESK, route=f"#/projects/projects/{LEDGER}")
  known(page, expect)
  stand.projects = [each for each in stand.projects if each["metadata"]["name"] != LEDGER]
  item_delete(page)
  expect(page.locator(".nk-snack")).to_contain_text("ledger was already deleted")
  expect(page.locator(DIALOG)).to_have_count(0)
  projects.rows_are(expect, page, [CHECKOUT, PAY, API, HOOKS])
  assert deletes(stand, dry=False) == []


def test_what_holds_it_by_the_time_of_the_delete_is_said_in_the_same_dialog(still_page):
  opened, expect = still_page
  stand = delete_stand()
  stand.answers[("DELETE", f"{ROUTE}{LEDGER}")] = in_use(said("buckets", "receipts", "receipts", "ledger"))
  page = projects.opened_on(opened, stand, SHORT, route=f"#/projects/projects/{LEDGER}")
  known(page, expect)
  item_delete(page)
  dialog_in(page, expect, "ready")
  confirm(page, "ledger")
  box = dialog_in(page, expect, "held")
  expect(box.locator("li")).to_have_text(["receiptsBucket in ledger"])
  expect(page.locator(f'#projects-rows [data-kind="project"][data-id="{LEDGER}"]')).to_have_count(1)


def test_an_answer_after_the_person_moved_away_changes_no_address(still_page):
  opened, expect = still_page
  stand = delete_stand()
  page = projects.opened_on(opened, stand, DESK, route="#/projects")
  known(page, expect)
  # A dry run still on its way: the dialog goes with the screen, and its answer is dropped.
  gate = stand.hold("DELETE", f"{ROUTE}{LEDGER}?dryRun=true")
  row_delete(page, LEDGER, DESK)
  dialog_in(page, expect, "checking")
  page.evaluate("window.location.hash = '#/teams'")
  expect(page.locator(DIALOG)).to_have_count(0)
  gate.set()
  page.evaluate("window.location.hash = '#/projects'")
  expect(page.locator("#projects")).to_be_visible()
  # The delete itself on its way: it is told, where the person is now.
  gate = stand.hold("DELETE", f"{ROUTE}{LEDGER}")
  row_delete(page, LEDGER, DESK)
  dialog_in(page, expect, "ready")
  confirm(page, "ledger")
  expect(page.locator(f'{DIALOG}[data-holding]')).to_have_count(1)
  page.evaluate("window.location.hash = '#/teams'")
  expect(page.locator("#teams")).to_be_visible()
  gate.set()
  expect(page.locator(".nk-outcome-said")).to_have_text("ledger deleted")
  expect(page).to_have_url(re.compile(r"#/teams"))
  page.evaluate("window.location.hash = '#/projects'")
  projects.rows_are(expect, page, [CHECKOUT, PAY, API, HOOKS])


def test_what_the_api_really_says_it_holds(still_page):
  opened, expect = still_page
  stand = delete_stand()
  stand.answers[("DELETE", f"{ROUTE}{LEDGER}?dryRun=true")] = recorded("held")
  page = projects.opened_on(opened, stand, SHORT, route=f"#/projects/projects/{LEDGER}")
  known(page, expect)
  item_delete(page)
  box = dialog_in(page, expect, "held")
  expect(box.locator(".project-delete-line")).to_have_text(["Sub-project in ledger", "Team in web", "Environment in web", "Binding in web", "Bucket in web"])
  fits(page, expect, box)


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("by", ["item", "row"])
def test_the_list_drawn_again_under_the_dialog_keeps_it_and_a_cancel_gives_the_focus_back(still_page, size, by):
  opened, expect = still_page
  stand = delete_stand()
  page = projects.opened_on(opened, stand, size, route=f"#/projects/projects/{LEDGER}" if by == "item" else "#/projects")
  known(page, expect)
  if by == "item":
    item_delete(page)
  else:
    row_delete(page, LEDGER, size)
  box = dialog_in(page, expect, "ready")
  box.locator("input").fill("ledg")
  refresh(page, stand)
  expect(box.locator("input")).to_have_value("ledg")
  expect(box.locator("input")).to_be_focused()
  page.keyboard.press("Escape")
  expect(page.locator(DIALOG)).to_have_count(0)
  if size == DESK:
    expect(page.locator('#shell-commands [data-act="delete"]' if by == "item" else '#projects-rows [data-act="ticked-delete"]')).to_be_focused()
  elif by == "row":
    expect(page.locator(f'#projects-rows [data-kind="project"][data-id="{LEDGER}"]')).to_be_focused()
  elif page.locator('#projects-one [data-role="delete"]').get_attribute("data-away") is None:
    expect(page.locator('#projects-one [data-role="delete"]')).to_be_focused()
  else:
    expect(page.locator("#projects-one .nk-item-bar .nk-item-more")).to_be_focused()
  assert deletes(stand, dry=False) == []


def test_a_refresh_asks_no_right_again_and_a_failed_question_is_asked_at_the_next(still_page):
  opened, expect = still_page
  stand = delete_stand(may=())
  stand.can[("delete", "projects", PAY)] = (429, {"error": {"code": "TooManyRequests", "message": "slow down"}})
  page = projects.opened_on(opened, stand, DESK)
  known(page, expect)
  # The Organization first, then its Projects side by side, which arrive in any order (#4649)
  first = asked_delete(stand)
  assert first[0] == ORG and sorted(first[1:]) == sorted([CHECKOUT, PAY])
  stand.can[("delete", "projects", PAY)] = (200, {"allowed": True})
  refresh(page, stand)
  expect(page.locator('#projects-rows [data-act="tick"]')).to_have_count(4)
  assert asked_delete(stand) == [*first, PAY]
  refresh(page, stand)
  known(page, expect)
  assert asked_delete(stand) == [*first, PAY]


@pytest.mark.parametrize("status, code, words", [
  (503, "AuditUnavailable", "The API failed: try again."),
  (503, "WriteUnknown", "The API failed before it said whether it was done."),
  (502, "", "The API failed before it said whether it was done."),
  (429, "TooManyRequests", "Too many requests: wait a moment and try again."),
  (409, "Conflict", "It changed meanwhile: try again."),
])
def test_a_delete_that_failed_says_why_and_can_be_pressed_again(still_page, status, code, words):
  opened, expect = still_page
  stand = delete_stand()
  stand.answers[("DELETE", f"{ROUTE}{LEDGER}")] = (status, {"error": {"code": code, "message": "nereus project list"}} if code else {})
  page = projects.opened_on(opened, stand, SHORT, route=f"#/projects/projects/{LEDGER}")
  known(page, expect)
  item_delete(page)
  box = dialog_in(page, expect, "ready")
  reads = len(stand.got("/v1/tenancy/projects"))
  confirm(page, "ledger")
  red = box.locator('.nk-outcome[data-kind="failed"]')
  expect(red).to_have_accessible_name("ledger may not have been deleted" if code in ("", "WriteUnknown") else "ledger was not deleted")
  expect(red.locator("p").first).to_have_text(words)
  # A 5xx may have deleted it: the lists are read again. A refusal changed nothing.
  if status >= 500:
    for _ in range(50):
      if len(stand.got("/v1/tenancy/projects")) > reads:
        break
      page.wait_for_timeout(100)
    assert len(stand.got("/v1/tenancy/projects")) == reads + 1
  else:
    assert len(stand.got("/v1/tenancy/projects")) == reads
  stand.answers.clear()
  red.locator('[data-act="form"]').click()
  expect(red).to_have_count(0)
  fits(page, expect, box)
  box.locator('[data-act="ok"]').click()
  expect(page.locator(".nk-outcome-said")).to_have_text("ledger deleted")


def test_a_delete_stopped_midway_says_so_reads_the_lists_again_and_goes_on(still_page):
  opened, expect = still_page
  stand = delete_stand()
  stand.answers[("DELETE", f"{ROUTE}{LEDGER}")] = recorded("incomplete")
  page = projects.opened_on(opened, stand, SHORT, route=f"#/projects/projects/{LEDGER}")
  known(page, expect)
  item_delete(page)
  box = dialog_in(page, expect, "ready")
  # Its team went before it stopped.
  stand.teams = [each for each in stand.teams if each["spec"]["name"] != "ledger"]
  row = page.locator(f'#projects-rows [data-kind="project"][data-id="{LEDGER}"]')
  expect(row).to_contain_text("1 team")
  confirm(page, "ledger")
  red = box.locator('.nk-outcome[data-kind="failed"]')
  expect(red.locator("p").first).to_have_text("Only a part of it was deleted: try again to finish.")
  shot(page, "incomplete", SHORT)
  expect(row).not_to_contain_text("1 team")
  stand.answers.clear()
  red.locator('[data-act="again"]').click()
  expect(page.locator(".nk-outcome-said")).to_have_text("ledger deleted")
  projects.rows_are(expect, page, [CHECKOUT, PAY, API, HOOKS])


@pytest.mark.parametrize("size", [SHORT, DESK])
def test_two_projects_of_one_name_are_told_apart_by_their_parent(still_page, size):
  opened, expect = still_page
  stand = delete_stand()
  twin = "prj-d4d4d4d4d4"
  stand.projects.append({"metadata": {"name": twin}, "spec": {"name": "ledger", "parent": {"kind": "Organization", "id": ORG}}})
  page = projects.opened_on(opened, stand, size, route=f"#/projects/projects/{LEDGER}")
  known(page, expect)
  item_delete(page)
  box = dialog_in(page, expect, "ready")
  expect(box.locator("h2")).to_have_text("Delete ledger in payments?")
  fits(page, expect, box)
  shot(page, "twin", size)
  box.locator('[data-act="cancel"]').click()
  expect(page.locator(DIALOG)).to_have_count(0)
  page.evaluate(f"window.location.hash = '#/projects/projects/{twin}'")
  if size == DESK:
    expect(page.locator("#app-subtitle")).to_have_text("Projects")
  else:
    expect(page.locator(f'#projects-one [data-role="delete"][data-project="{twin}"]')).to_be_attached()
  item_delete(page)
  expect(dialog_in(page, expect, "ready").locator("h2")).to_have_text("Delete ledger in example?")
  confirm(page, "ledger")
  expect(page.locator(".nk-outcome-said")).to_have_text("ledger in example deleted")
  assert deletes(stand, dry=False) == [f"{ROUTE}{twin}"]
  projects.rows_are(expect, page, [CHECKOUT, PAY, LEDGER, API, HOOKS])


@pytest.mark.parametrize("size", [SHORT, DESK])
def test_an_api_that_does_not_answer_says_so_and_can_be_asked_again(still_page, size):
  opened, expect = still_page
  stand = delete_stand()
  page = projects.opened_on(opened, stand, size, route=f"#/projects/projects/{LEDGER}")
  known(page, expect)
  dry = f"**{ROUTE}{LEDGER}?dryRun=true"
  page.route(dry, lambda route: route.abort())
  item_delete(page)
  box = dialog_in(page, expect, "failed")
  expect(box.locator("h2")).to_have_text("ledger was not deleted")
  expect(box.locator(".project-delete-text")).to_have_text(UNREACHABLE)
  shot(page, "unreachable", size)
  page.unroute(dry)
  box.locator('[data-act="again"]').click()
  dialog_in(page, expect, "ready")
  # The API deletes it, and its answer never comes: the red says so; tried again, it is gone, by the one before.
  stand.dropped.add(("DELETE", f"{ROUTE}{LEDGER}"))
  confirm(page, "ledger")
  red = box.locator('.nk-outcome[data-kind="failed"]')
  expect(red).to_have_accessible_name("ledger may not have been deleted")
  shot(page, "no-answer", size)
  stand.dropped.clear()
  red.locator('[data-act="again"]').click()
  expect(page.locator(".nk-outcome-said")).to_have_text("ledger deleted")
  projects.rows_are(expect, page, [CHECKOUT, PAY, API, HOOKS])
  expect(page.locator(f'#projects-rows [data-kind="project"][data-id="{API}"]')).to_be_focused()


def test_a_right_taken_away_meanwhile_is_one_short_sentence(still_page):
  opened, expect = still_page
  stand = delete_stand()
  stand.answers[("DELETE", f"{ROUTE}{LEDGER}?dryRun=true")] = (403, {"error": {"code": "Forbidden", "message": "tenancy/projects/ledger: dora-lima may not delete tenancy/projects at project/ledger."}})
  page = projects.opened_on(opened, stand, PHONE, route=f"#/projects/projects/{LEDGER}")
  known(page, expect)
  item_delete(page)
  box = dialog_in(page, expect, "failed")
  expect(box.locator(".project-delete-text")).to_have_text("You may not delete ledger.")
  expect(box.locator(".nk-dialog-actions button")).to_have_text(["Close"])
  # The rights held here were old: they are asked again.
  org.until(page, "() => document.querySelector('#projects').dataset.canDelete === 'known'")
  assert asked_delete(stand) == [ORG, ORG]


def test_the_dialog_in_portuguese(still_page):
  opened, expect = still_page
  stand = delete_stand()
  page = projects.opened_on(opened, stand, SHORT, route=f"#/projects/projects/{LEDGER}")
  known(page, expect)
  page.evaluate("() => { localStorage.setItem('nereus.language', 'pt-BR'); }")
  page.reload()
  known(page, expect)
  item_delete(page)
  box = dialog_in(page, expect, "ready")
  expect(box.locator("h2")).to_have_text("Apagar ledger?")
  expect(box.locator(".project-delete-text")).to_have_text("O time ledger vai junto, com 3 membros. Não dá para desfazer.")
  expect(box.locator(".nk-dialog-actions button")).to_have_text(["Cancelar", "Apagar"])
  fits(page, expect, box)
  shot(page, "portuguese", SHORT)


@pytest.mark.parametrize("size", [PHONE, DESK])
def test_an_opened_organization_s_projects_tab_deletes_one_too(still_page, size):
  opened, expect = still_page
  stand = delete_stand()
  page = org.opened_on(opened, stand, size, route=f"{org.OPENED}/projects/{LEDGER}")
  known(page, expect, "organizations")
  item_delete(page, "org")
  dialog_in(page, expect, "ready")
  confirm(page, "ledger")
  expect(page.locator(".nk-outcome-said")).to_have_text("ledger deleted")
  projects.attributes_are(expect, page.locator('#org-rows [data-kind="project"]'), "data-id", [CHECKOUT, PAY, API, HOOKS])
  expect(page.locator(f'#org-rows [data-id="{API}"]')).to_be_focused()
  expect(page.locator('#reef-tabs [data-own="projects"] .tab-count')).to_have_text("4")
  # One that holds something opens on its own screen, on the tab that lists it.
  row_delete(page, API, size, "org")
  dialog_in(page, expect, "held").locator('[data-act="open"]').click()
  expect(page).to_have_url(f"{stand.url}/#/projects/open/{API}/sub-projects")
