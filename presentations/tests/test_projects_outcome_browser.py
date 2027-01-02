"""Creating, editing and deleting a Project, an Organization or an Environment ends in the outcome animation (#4471), in the
real portal on the Organizations' stand-in API: green onto what was saved, or onto the list without what was deleted; red with
why, the next step and what was typed kept; an answer that never came claims nothing the lists do not say, sends nothing again
before they are read, and never takes one made with other values for the one just typed; a write an approval holds says that it
waits. Phone and desktop, English and Portuguese. Skips when there is no browser."""
import datetime
import importlib.machinery
import importlib.util
import pathlib

import pytest

HERE = pathlib.Path(__file__).resolve().parent


def load(name, path):
  loader = importlib.machinery.SourceFileLoader(name, str(path))
  module = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
  loader.exec_module(module)
  return module


changes = load("outcome_changes", HERE / "test_organization_change_browser.py")
deletes = load("outcome_deletes", HERE / "test_project_delete_browser.py")
teams = load("outcome_teams", HERE / "test_teams_outcome_browser.py")
split = load("outcome_split", HERE / "test_portal_split_browser.py")
edits, org = changes.edits, changes.org
still_page = org.still_page
PHONE, DESK = org.PHONE, org.DESK
ORG, PAY, LEDGER, EMPTY, NOW = org.ORG, org.PAY, org.LEDGER, changes.EMPTY, org.NOW
PROJECTS, ORGANIZATIONS, ENVIRONMENTS = "/v1/tenancy/projects", "/v1/tenancy/organizations", "/v1/environment/environments"
MADE, MADE_ORG, NEW_ENV = "prj-5c5c5c5c5c", "org-6d6d6d6d6d", "payments-vcluster-1"
CLOCK = datetime.datetime.fromisoformat(NOW)
# Answered before anything is written (onboard.js, sure): any other 5xx may have been written (#4546).
FAILED = (503, {"error": {"code": "AuditUnavailable", "message": "The API failed to write it."}})
GATEWAY = (504, {})
ENDED = teams.ENDED
YES = (200, {"allowed": True})
press, covered, next_red, seen_green, whole, shot = teams.press, teams.covered, teams.next_red, teams.seen_green, teams.whole, teams.shot
HOLD, HELD = teams.HOLD, teams.HELD
AGAIN_FORM, AGAIN = teams.AGAIN_FORM, teams.AGAIN


def outcome_stand():
  """The changes' stand (Organizations renamed and deleted), a delete of a Project, and an API that keeps its Environments."""
  stand = changes.change_stand()
  stand.can.update({("delete", "projects", ORG): YES, ("apply", "projects", ORG): YES, ("projects", PAY): YES, ("projects", ORG): YES, ("organizations", None): YES})
  wrote, envs = stand.wrote, stand.reads[ENVIRONMENTS][1]["items"]
  refresh_reads(stand)

  def answer(method, path, body):
    target = path.rsplit("/", 1)[1].partition("?")[0]
    if method == "DELETE" and path.startswith(f"{PROJECTS}/"):
      node = stand.project(target)
      if node is None:
        return 404, {"error": {"code": "NotFound", "message": "it does not exist"}}
      if not path.endswith("?dryRun=true"):
        stand.projects.remove(node)
      return 200, {"result": "deleted", "existed": True, "gone": []}
    if path.startswith(f"{ENVIRONMENTS}/"):
      found = next((each for each in envs if each["metadata"]["name"] == target), None)
      if method == "PUT" and found and body.get("mustNotExist"):
        return 409, {"error": {"code": "AlreadyExists", "message": f"environments/{target} already exists"}}
      if method == "PUT":
        if found is None:
          found = {"metadata": {"name": target}, "status": {"phase": "Ready"}}
          envs.append(found)
        found["spec"] = body["spec"]
      elif found is None:
        return 404, {"error": {"code": "NotFound", "message": f"environments/{target} does not exist"}}
      else:
        envs.remove(found)
      refresh_reads(stand)
      return 200, {"result": "configured" if method == "PUT" else "deleted", "object": found}
    result = wrote(method, path, body)
    if path.startswith(ORGANIZATIONS):
      refresh_reads(stand)
    return result

  stand.wrote = answer
  return stand


def refresh_reads(stand):
  """The reads that follow the writes: each Environment by its name, and the Organizations."""
  for path in [each for each in stand.reads if each.startswith((f"{ENVIRONMENTS}/", f"{ORGANIZATIONS}/"))]:
    del stand.reads[path]
  for each in stand.reads[ENVIRONMENTS][1]["items"]:
    stand.reads[f"{ENVIRONMENTS}/{each['metadata']['name']}"] = (200, {"object": each, "deployers": None})
  stand.reads[ORGANIZATIONS] = (200, {"items": [{"metadata": {"name": each["id"]}, "spec": {"name": each["name"]}} for each in stand.me["organizations"]]})
  for each in stand.reads[ORGANIZATIONS][1]["items"]:
    stand.reads[f"{ORGANIZATIONS}/{each['metadata']['name']}"] = (200, {"object": each})


def opened_at(opened, stand, size, route, language, ready):
  page = opened(stand, size, "light", NOW, route)
  if language != "en":
    page.evaluate(f"window.localStorage.setItem('nereus.language', '{language}')")
    page.reload()
    page.locator(f"html[lang={language}]").wait_for(state="attached")
  if size == DESK and ready == KNOWN and "?tab=" not in route:
    # A desktop asks only for what the screen shows (#4695): the table of Projects offers no Edit, a Project's Overview no New.
    ready = ready.replace("[data-can-edit=known]" if route == "#/projects" else "[data-rights=known]", "")
  page.locator(ready).first.wait_for(state="attached")
  return page


def entry(page, words):
  """The FAB's entry: the one it has, or the dial's; on a desktop the button over the Projects' table (#4695) or in an opened Project's tab (#4869)."""
  if page.viewport_size["width"] >= 840 and "#/projects" in page.url:
    page.locator("#projects-list .nk-data-table-tools [data-role]:visible, #projects .nk-itab-panel:not([inert]) .nk-itab-panel-head button", has_text=words).click()
    return
  fab = page.locator("#shell-fab")
  fab.wait_for()
  fab.click()
  if page.locator(".nk-sheet, dialog.env-wiz").count() == 0:
    page.locator("#shell-fab-items .nk-fab-menu-item", has_text=words).first.click()


def named(entry_words, field="refunds"):
  def act(page, expect, language):
    entry(page, entry_words[language])
    box = page.locator(".nk-sheet")
    box.locator('input[name="name"]').fill(field)
    return box
  return act


def edit_of(screen):
  def act(page, expect, language):
    box = edits.item_edit(page, expect, screen)
    box.locator('input[name="name"]').fill("books")
    return box
  return act


def delete_of(screen, name):
  def act(page, expect, language):
    changes.edits.item_press(page, screen, "delete", "^Delete|^Apagar")
    box = page.locator(changes.DIALOG)
    expect(box).to_have_attribute("data-state", "ready")
    box.locator("input").fill(name)
    return box
  return act


def new_environment(page, expect, language):
  entry(page, "nvironment")
  box = page.locator("dialog.env-wiz")
  expect(box.locator(".env-srv-foot [data-act='change']")).to_be_enabled()
  for step in range(4):
    box.locator('[data-act="next"]').click()
  expect(box.locator('[data-act="next"]')).to_have_text("Create")
  return box


def env_act(act_id):
  def act(page, expect, language):
    split.act(page, act_id)
    box = page.locator(".nk-dialog" if act_id == "delete" else ".nk-sheet")
    if act_id == "edit":
      box.locator('[data-expiry="7d"]').click()
    return box
  return act


class Act:
  """An action: where it is and what says that it is ready, how its box opens, its write, the titles, and what keeps what
  was typed; ok: the button that sends it; dialog: whether Back is a dialog's; unsent: how it says that it is not there."""

  def __init__(self, route, ready, box, write, titles, typed=None, ok="ok", dialog=False, unsent=None, project=None):
    self.route, self.ready, self.box, self.write, self.titles = route, ready, box, write, titles
    self.typed, self.ok, self.dialog, self.unsent, self.project = typed, ok, dialog, unsent, project


def titles(en, pt, name):
  return {"en": tuple(each.format(name) for each in en), "pt-BR": tuple(each.format(name) for each in pt)}


NAME = 'input[name="name"]'
KNOWN = "#projects[data-can-edit=known][data-can-delete=known][data-rights=known]"
KNOWN_ORG = "#organizations[data-can-edit-organization=known][data-can-delete-organization=known]"
NOT_THERE = "{} does not exist yet."
ACTS = {
  "new-project": Act("#/projects", KNOWN, named({"en": "New Project", "pt-BR": "Novo Projeto"}), ("POST", PROJECTS), titles(
    ("Project {} created", "Project {} was not created", "Project {} may not have been created"),
    ("Projeto {} criado", "Projeto {} não foi criado", "Projeto {} talvez não tenha sido criado"), "refunds"), (NAME, "refunds"), unsent=NOT_THERE.format("refunds")),
  "new-sub-project": Act(f"#/projects/projects/{PAY}?tab=subprojects", KNOWN, named({"en": "New sub-project", "pt-BR": "Novo subprojeto"}), ("POST", PROJECTS), titles(
    ("Sub-project {} created", "Sub-project {} was not created", "Sub-project {} may not have been created"),
    ("Subprojeto {} criado", "Subprojeto {} não foi criado", "Subprojeto {} talvez não tenha sido criado"), "refunds"), (NAME, "refunds"), unsent=NOT_THERE.format("refunds")),
  "new-project-of-an-organization": Act(org.OPENED, "#org-rows [data-kind=project]", named({"en": "New Project", "pt-BR": "Novo Projeto"}), ("POST", PROJECTS), titles(
    ("Project {} created", "Project {} was not created", "Project {} may not have been created"),
    ("Projeto {} criado", "Projeto {} não foi criado", "Projeto {} talvez não tenha sido criado"), "refunds"), (NAME, "refunds"), unsent=NOT_THERE.format("refunds")),
  "new-organization": Act("#/organizations", KNOWN_ORG, named({"en": "New organization", "pt-BR": "Nova organização"}), ("POST", ORGANIZATIONS), titles(
    ("Organization {} created", "Organization {} was not created", "Organization {} may not have been created"),
    ("Organização {} criada", "Organização {} não foi criada", "Organização {} talvez não tenha sido criada"), "refunds"), (NAME, "refunds"), unsent=NOT_THERE.format("refunds")),
  "edit-project": Act(f"#/projects/projects/{LEDGER}", KNOWN, edit_of("projects"), ("PATCH", f"{PROJECTS}/{LEDGER}"), {
    "en": ("Project books saved", "Project ledger was not saved", "Project ledger may not have been saved"),
    "pt-BR": ("Projeto books salvo", "Projeto ledger não foi salvo", "Projeto ledger talvez não tenha sido salvo")}, (NAME, "books"), unsent="It is not saved yet."),
  "edit-organization": Act(f"#/organizations/organizations/{EMPTY}", KNOWN_ORG, edit_of("org"), ("PATCH", f"{ORGANIZATIONS}/{EMPTY}"), {
    "en": ("Organization books saved", "Organization sandbox was not saved", "Organization sandbox may not have been saved"),
    "pt-BR": ("Organização books salva", "Organização sandbox não foi salva", "Organização sandbox talvez não tenha sido salva")}, (NAME, "books"), unsent="It is not saved yet."),
  "delete-project": Act(f"#/projects/projects/{LEDGER}", KNOWN, delete_of("projects", "ledger"), ("DELETE", f"{PROJECTS}/{LEDGER}"), titles(
    ("{} deleted", "{} was not deleted", "{} may not have been deleted"), ("{} apagado", "{} não foi apagado", "{} talvez não tenha sido apagado"), "ledger"), ("input", "ledger"), dialog=True),
  "delete-organization": Act(f"#/organizations/organizations/{EMPTY}", KNOWN_ORG, delete_of("org", "sandbox"), ("DELETE", f"{ORGANIZATIONS}/{EMPTY}"), titles(
    ("Organization {} deleted", "Organization {} was not deleted", "Organization {} may not have been deleted"),
    ("Organização {} apagada", "Organização {} não foi apagada", "Organização {} talvez não tenha sido apagada"), "sandbox"), ("input", "sandbox"), dialog=True),
  "new-environment": Act("#/environments", "#env-rows a", new_environment, ("PUT", f"{ENVIRONMENTS}/{NEW_ENV}"), titles(
    ("{} created", "{} was not created", "{} may not have been created"), ("{} criado", "{} não foi criado", "{} pode não ter sido criado"), NEW_ENV), ok="next", unsent=NOT_THERE.format(NEW_ENV), project=PAY),
  "edit-environment": Act("#/environments/pay-dev", "#env-one .nk-item-own", env_act("edit"), ("PUT", f"{ENVIRONMENTS}/pay-dev"), titles(
    ("{} saved", "{} was not saved", "{} may not have been saved"), ("{} salvo", "{} não foi salvo", "{} pode não ter sido salvo"), "pay-dev"), unsent="It is not saved yet."),
  "delete-environment": Act("#/environments/pay-dev", "#env-one .nk-item-own", env_act("delete"), ("DELETE", f"{ENVIRONMENTS}/pay-dev"), titles(
    ("{} deleted", "{} was not deleted", "{} may not have been deleted"), ("{} apagado", "{} não foi apagado", "{} pode não ter sido apagado"), "pay-dev"), dialog=True),
}
CREATES = [name for name in ACTS if name.startswith("new-")]
BY_ID = ("delete-project", "delete-organization")
EACH = pytest.mark.parametrize("name", list(ACTS))
BOTH = pytest.mark.parametrize("size", [PHONE, DESK])


def asked(opened, expect, stand, name, size, language="en"):
  """The page and the box of the action, filled and not yet sent."""
  act = ACTS[name]
  page = opened_at(opened, stand, size, act.route, language, act.ready)
  if act.project:
    page.evaluate(f"window.localStorage.setItem('nereus.project', JSON.stringify({{'{ORG}': '{act.project}'}}))")
    page.reload()
    page.locator(act.ready).first.wait_for(state="attached")
  return page, act.box(page, expect, language)


def send(box, act):
  box.locator(f'[data-act="{act.ok}"]').last.click()


def cut_once_written(page, stand, act):
  """Once the write reached the API, what it holds cannot be read; returns what gives it back."""
  landed, kind = [], "/".join(act.write[1].split("/")[:4])
  stand.after = lambda method, path: landed.append(1) if (method, path) == act.write else None

  def cut(route):
    if landed and route.request.method == "GET" and kind in route.request.url:
      route.abort()
    else:
      route.fallback()
  page.route(f"**{kind}**", cut)
  return lambda: page.unroute(f"**{kind}**", cut)


def said_in(box):
  return box.locator('.nk-notice[role="alert"]:not([hidden]), .env-wiz-error:not(:empty)')


@EACH
@BOTH
@pytest.mark.parametrize("language", ["en", "pt-BR"])
def test_each_action_fails_in_red_tries_again_and_ends_in_green_with_no_snack(still_page, name, size, language):
  opened, expect = still_page
  act, stand = ACTS[name], outcome_stand()
  stand.answers[act.write] = FAILED
  page, box = asked(opened, expect, stand, name, size, language)
  send(box, act)
  red = covered(expect, box, "failed", act.titles[language][1])
  expect(red.locator("p").first).to_have_text({True: {"en": "The API failed: try again.", "pt-BR": "A API falhou: tente de novo."}[language], False: "The API failed to write it."}[name in ("edit-project", "edit-organization", "delete-project", "delete-organization")])
  expect(red.locator("button")).to_have_text((AGAIN if act.dialog else AGAIN_FORM)[language])
  whole(expect, page, red)
  shot(page, f"{name}-red-{language}", size)
  del stand.answers[act.write]
  red.locator('[data-act="again"]').click()
  covered(expect, box, "saved", act.titles[language][0])
  shot(page, f"{name}-green-{language}", size)
  expect(box).to_have_count(0)
  expect(page.locator(".nk-snack")).to_have_count(0)
  assert len(stand.sent(*act.write)) == 2


@EACH
@BOTH
@pytest.mark.parametrize("way", ["button", "Escape"])
def test_back_from_a_red_keeps_what_was_typed(still_page, name, size, way):
  opened, expect = still_page
  act, stand = ACTS[name], outcome_stand()
  stand.answers[act.write] = FAILED
  page, box = asked(opened, expect, stand, name, size)
  send(box, act)
  red = covered(expect, box, "failed", act.titles["en"][1])
  if way == "button":
    red.locator('[data-act="form"]').click()
  else:
    page.keyboard.press("Escape")
  expect(box.locator(".nk-outcome")).to_have_count(0)
  expect(box).to_be_visible()
  if act.typed:
    expect(box.locator(act.typed[0])).to_have_value(act.typed[1])
  if name == "edit-environment":
    expect(box.locator('[data-expiry="7d"]')).to_have_attribute("aria-pressed", "true")
  expect(box.locator(f'[data-act="{act.ok}"]').last).to_be_enabled()


@EACH
@pytest.mark.parametrize("language", ["en", "pt-BR"])
def test_a_sign_in_that_ended_leads_to_signing_in_again_with_nothing_lost(still_page, name, language):
  opened, expect = still_page
  act, stand = ACTS[name], outcome_stand()
  stand.answers[act.write] = ENDED
  page, box = asked(opened, expect, stand, name, DESK, language)
  teams.signs_in_again(page, expect, box, lambda: send(box, act), act.titles[language][1], language, act.dialog)
  if act.typed:
    expect(box.locator(act.typed[0])).to_have_value(act.typed[1])


@EACH
@BOTH
def test_an_answer_that_never_came_says_so_and_the_api_is_read_before_the_box_is_back(still_page, name, size):
  """Cut before the API got it: nothing is there, and the box says so."""
  opened, expect = still_page
  act, stand = ACTS[name], outcome_stand()
  page, box = asked(opened, expect, stand, name, size)
  page.route(f"**{act.write[1]}", lambda route: route.abort() if route.request.method == act.write[0] else route.fallback())
  send(box, act)
  red = covered(expect, box, "failed", act.titles["en"][2])
  expect(red.locator("p").nth(1)).to_contain_text("before you")
  shot(page, f"{name}-unknown", size)
  red.locator('[data-act="form"]').click()
  expect(box.locator(".nk-outcome")).to_have_count(0)
  if act.unsent:
    expect(said_in(box)).to_have_text(act.unsent)


@EACH
@pytest.mark.parametrize("answer", [GATEWAY, org.WRITE_UNKNOWN], ids=["gateway", "unknown"])
def test_an_answer_that_does_not_know_is_no_refusal(still_page, name, answer):
  opened, expect = still_page
  act, stand = ACTS[name], outcome_stand()
  stand.answers[act.write] = answer
  page, box = asked(opened, expect, stand, name, DESK)
  send(box, act)
  red = covered(expect, box, "failed", act.titles["en"][2])
  expect(red.locator("p").first).to_have_text(org.BROKE["en"])


@EACH
@pytest.mark.parametrize("how", ["dropped", "unknown"])
@pytest.mark.parametrize("way", ["again", "form"])
def test_a_write_done_with_its_answer_lost_turns_green_and_is_sent_once(still_page, name, way, how):
  opened, expect = still_page
  act, stand = ACTS[name], outcome_stand()
  getattr(stand, how).add(act.write)
  page, box = asked(opened, expect, stand, name, DESK)
  back = cut_once_written(page, stand, act)
  send(box, act)
  red = covered(expect, box, "failed", act.titles["en"][2])
  getattr(stand, how).clear()
  back()
  red.locator(f'[data-act="{way}"]').click()
  covered(expect, box, "saved", act.titles["en"][0])
  expect(box).to_have_count(0)
  # Deleted by its id: sent again, it can only find nothing.
  assert len(stand.sent(*act.write)) == (2 if name in BY_ID and way == "again" else 1)


@pytest.mark.parametrize("name", [name for name in ACTS if name not in BY_ID])
def test_nothing_is_sent_again_while_what_the_api_holds_cannot_be_read(still_page, name):
  opened, expect = still_page
  act, stand = ACTS[name], outcome_stand()
  unknown = act.titles["en"][2]
  stand.dropped.add(act.write)
  page, box = asked(opened, expect, stand, name, DESK)
  back = cut_once_written(page, stand, act)
  send(box, act)
  red = covered(expect, box, "failed", unknown)
  stand.dropped.clear()
  red = next_red(expect, box, red.locator('[data-act="again"]').click, unknown)
  red.locator('[data-act="form"]').click()
  expect(box.locator(".nk-outcome")).to_have_count(0)
  red = next_red(expect, box, lambda: send(box, act), unknown)
  assert len(stand.sent(*act.write)) == 1
  back()
  red.locator('[data-act="again"]').click()
  covered(expect, box, "saved", act.titles["en"][0])
  assert len(stand.sent(*act.write)) == 1


@pytest.mark.parametrize("name", CREATES)
def test_a_create_whose_answer_was_lost_is_known_past_its_box(still_page, name):
  opened, expect = still_page
  act, stand = ACTS[name], outcome_stand()
  stand.dropped.add(act.write)
  page, box = asked(opened, expect, stand, name, DESK)
  back = cut_once_written(page, stand, act)
  send(box, act)
  covered(expect, box, "failed", act.titles["en"][2]).locator('[data-act="form"]').click()
  expect(box.locator(".nk-outcome")).to_have_count(0)
  box.locator('[data-act="close"]').click()
  expect(box).to_have_count(0)
  stand.dropped.clear()
  box = act.box(page, expect, "en")
  red = next_red(expect, box, lambda: send(box, act), act.titles["en"][2])
  assert len(stand.sent(*act.write)) == 1
  back()
  red.locator('[data-act="again"]').click()
  covered(expect, box, "saved", act.titles["en"][0])
  assert len(stand.sent(*act.write)) == 1


@EACH
def test_a_write_an_approval_holds_is_neither_green_nor_red(still_page, name):
  opened, expect = still_page
  act, stand = ACTS[name], outcome_stand()
  stand.answers[act.write] = HELD
  page, box = asked(opened, expect, stand, name, DESK)
  seen_green(page)
  send(box, act)
  expect(page.locator('.nk-notice[role="alert"]:not([hidden]), .env-wiz-error, .nk-snack').filter(has_text="aits for an approval").first).to_be_visible()
  expect(page.locator(".nk-outcome")).to_have_count(0)
  org.until(page, "() => window.green === 0")


@pytest.mark.parametrize("name", CREATES)
@pytest.mark.parametrize("lost", [False, True])
def test_a_create_held_by_an_approval_says_that_it_waits(still_page, name, lost):
  opened, expect = still_page
  act, stand = ACTS[name], outcome_stand()
  wrote = stand.wrote

  def held(method, path, body):
    code, answer = wrote(method, path, body)
    if (method, path) != act.write:
      return code, answer
    items = {PROJECTS: stand.projects, ORGANIZATIONS: stand.reads[ORGANIZATIONS][1]["items"]}.get(path) or stand.reads[ENVIRONMENTS][1]["items"]
    items[-1]["metadata"]["annotations"] = {HOLD: "hold-1"}
    return code, {**answer, "held": {"approval": "hold-1"}}
  stand.wrote = held
  if lost:
    stand.dropped.add(act.write)
  page, box = asked(opened, expect, stand, name, DESK)
  seen_green(page)
  send(box, act)
  if lost:
    red = covered(expect, box, "failed", act.titles["en"][2])
    stand.dropped.clear()
    red.locator('[data-act="again"]').click()
  expect(page.locator(".nk-snack")).to_contain_text("waits for an approval")
  expect(box).to_have_count(0)
  org.until(page, "() => window.green === 0")
  assert len(stand.sent(*act.write)) == 1


def test_an_environment_made_with_another_expiry_is_no_green_for_the_one_chosen_since(still_page):
  opened, expect = still_page
  act, stand = ACTS["new-environment"], outcome_stand()
  stand.dropped.add(act.write)
  page, box = asked(opened, expect, stand, "new-environment", DESK)
  back = cut_once_written(page, stand, act)
  send(box, act)
  covered(expect, box, "failed", act.titles["en"][2]).locator('[data-act="form"]').click()
  expect(box.locator(".nk-outcome")).to_have_count(0)
  stand.dropped.clear()
  back()
  seen_green(page)
  box.locator('.env-rv-card [data-step="3"]').click()
  box.locator('[data-expiry="1d"]').click()
  send(box, act)
  send(box, act)
  expect(said_in(box)).to_contain_text(f"{NEW_ENV} exists already, with the Projects, the Mandate or the expiry sent before.")
  assert len(stand.sent(*act.write)) == 1
  org.until(page, "() => window.green === 0")


def test_an_edit_lost_and_then_changed_saves_what_is_typed_now(still_page):
  opened, expect = still_page
  act, stand = ACTS["edit-project"], outcome_stand()
  stand.dropped.add(act.write)
  page, box = asked(opened, expect, stand, "edit-project", DESK)
  back = cut_once_written(page, stand, act)
  send(box, act)
  covered(expect, box, "failed", act.titles["en"][2]).locator('[data-act="form"]').click()
  expect(box.locator(".nk-outcome")).to_have_count(0)
  stand.dropped.clear()
  back()
  box.locator(NAME).fill("tomes")
  send(box, act)
  covered(expect, box, "saved", "Project tomes saved")
  assert stand.sent(*act.write) == [{"name": "books"}, {"name": "tomes"}]


@BOTH
def test_a_name_saved_and_a_repository_that_was_not_is_said_saved_in_part(still_page, size):
  opened, expect = still_page
  act, stand = ACTS["edit-project"], outcome_stand()
  stand.answers[("PUT", f"{PROJECTS}/{LEDGER}")] = FAILED
  page, box = asked(opened, expect, stand, "edit-project", size)
  box.locator('input[name="repository"]').fill("https://git.example.com/example/books")
  send(box, act)
  red = covered(expect, box, "failed", "Project books was only partly saved")
  stand.answers.clear()
  red.locator('[data-act="again"]').click()
  covered(expect, box, "saved", "Project books saved")
  assert len(stand.sent(*act.write)) == 1


@pytest.mark.parametrize("name", ["new-project", "new-organization"])
def test_a_name_taken_before_the_lost_create_is_never_said_to_be_made(still_page, name):
  """The API held one of that name already: the list shows it, and it is not the one just typed."""
  opened, expect = still_page
  act, stand = ACTS[name], outcome_stand()
  taken = {"new-project": "checkout", "new-organization": "example"}[name]
  page, box = asked(opened, expect, stand, name, DESK)
  box.locator(NAME).fill(taken)
  page.route(f"**{act.write[1]}", lambda route: route.abort() if route.request.method == "POST" else route.fallback())
  seen_green(page)
  send(box, act)
  red = covered(expect, box, "failed", act.titles["en"][2].replace("refunds", taken))
  red.locator('[data-act="form"]').click()
  expect(box.locator(".nk-field-error")).to_have_text(f"{taken} exists already: choose another name.")
  org.until(page, "() => window.green === 0")


@pytest.mark.parametrize("name", ["delete-project", "delete-organization", "delete-environment"])
def test_one_that_somebody_else_deleted_first_says_so_in_green(still_page, name):
  opened, expect = still_page
  act, stand = ACTS[name], outcome_stand()
  stand.answers[act.write] = (404, {"error": {"code": "NotFound", "message": "it does not exist"}})
  page, box = asked(opened, expect, stand, name, DESK)
  send(box, act)
  covered(expect, box, "saved", act.titles["en"][0].replace(" deleted", " was already deleted"))
  expect(box).to_have_count(0)


# ---- The review's cases: a lost answer, and then other values, another clock, another object or another place.

def env_of(stand, name="pay-dev"):
  return next(each for each in stand.reads[ENVIRONMENTS][1]["items"] if each["metadata"]["name"] == name)


def lost_and_back(page, box, stand, act, expect, title):
  """The write lands, its answer and the reads after it are lost, and the form is back; returns what gives the reads back."""
  back = cut_once_written(page, stand, act)
  send(box, act)
  covered(expect, box, "failed", title).locator('[data-act="form"]').click()
  expect(box.locator(".nk-outcome")).to_have_count(0)
  stand.dropped.clear()
  return back


def tick(page, box, project):
  box.locator(".env-srv-foot [data-act='change']").click()
  panel = page.locator('#context-panel[data-for="many"]')
  panel.locator(f'.nk-pick-choose[data-id="{project}"]').click()
  panel.locator(".nk-picker-done").click()
  page.locator("#context-panel").wait_for(state="detached")


@pytest.mark.parametrize("field", ["projects", "expiry"])
def test_the_opening_values_typed_back_after_a_lost_edit_are_sent(still_page, field):
  """What was sent landed: the opening values are a change now, never "saved" over what is stored."""
  opened, expect = still_page
  act, stand = ACTS["edit-environment"], outcome_stand()
  before = dict(env_of(stand)["spec"])
  stand.dropped.add(act.write)
  page = opened_at(opened, stand, DESK, act.route, "en", act.ready)
  split.act(page, "edit")
  box = page.locator(".nk-sheet").filter(has_text="Edit pay-dev")
  change = (lambda: tick(page, box, org.CHECKOUT)) if field == "projects" else (lambda: box.locator('[data-expiry="7d"]').click())
  restore = change if field == "projects" else (lambda: box.locator('[data-expiry="never"]').click())
  change()
  back = lost_and_back(page, box, stand, act, expect, act.titles["en"][2])
  assert env_of(stand)["spec"] != before
  restore()
  back()
  send(box, act)
  covered(expect, box, "saved", act.titles["en"][0])
  assert len(stand.sent(*act.write)) == 2
  now = env_of(stand)["spec"]
  assert now["owner"]["id"] == PAY and "serves" not in now and now.get("expires") == before.get("expires")


def test_an_environment_of_an_organization_that_serves_no_project_keeps_its_owner_after_a_lost_edit(still_page):
  opened, expect = still_page
  stand = outcome_stand()
  before = dict(env_of(stand, "org-wide")["spec"])
  act = Act("#/environments/org-wide", "#env-one .nk-item-own", None, ("PUT", f"{ENVIRONMENTS}/org-wide"), None)
  stand.dropped.add(act.write)
  page = opened_at(opened, stand, DESK, act.route, "en", act.ready)
  split.act(page, "edit")
  box = page.locator(".nk-sheet").filter(has_text="Edit org-wide")
  tick(page, box, org.CHECKOUT)
  back = lost_and_back(page, box, stand, act, expect, "org-wide may not have been saved")
  assert env_of(stand, "org-wide")["spec"] != before
  tick(page, box, org.CHECKOUT)
  back()
  send(box, act)
  covered(expect, box, "saved", "org-wide saved")
  assert env_of(stand, "org-wide")["spec"] == before


@pytest.mark.parametrize("way", ["again", "form"])
def test_an_expiry_that_landed_is_the_one_sent_whatever_the_time_is_now(still_page, way):
  opened, expect = still_page
  act, stand = ACTS["edit-environment"], outcome_stand()
  env_of(stand)["metadata"]["creationTimestamp"] = (CLOCK - datetime.timedelta(days=2, hours=22, minutes=53)).strftime("%Y-%m-%dT%H:%M:%SZ")
  stand.dropped.add(act.write)
  page, box = asked(opened, expect, stand, "edit-environment", DESK)
  # So near its creation that the span is counted in minutes.
  box.locator('[data-expiry="1h"]').click()
  back = cut_once_written(page, stand, act)
  send(box, act)
  red = covered(expect, box, "failed", act.titles["en"][2])
  stand.dropped.clear()
  back()
  page.clock.set_fixed_time(CLOCK + datetime.timedelta(minutes=3))
  red.locator(f'[data-act="{way}"]').click()
  covered(expect, box, "saved", act.titles["en"][0])
  assert len(stand.sent(*act.write)) == 1


@pytest.mark.parametrize("way", ["again", "form"])
def test_an_environment_somebody_made_again_under_the_name_is_never_deleted_by_a_retry(still_page, way):
  opened, expect = still_page
  act, stand = ACTS["delete-environment"], outcome_stand()
  env_of(stand)["metadata"]["uid"] = "uid-first"
  refresh_reads(stand)
  stand.dropped.add(act.write)
  page, box = asked(opened, expect, stand, "delete-environment", DESK)
  back = cut_once_written(page, stand, act)
  send(box, act)
  red = covered(expect, box, "failed", act.titles["en"][2])
  stand.dropped.clear()
  theirs = org.environment("pay-dev", "Project", PAY)
  theirs["metadata"]["uid"] = "uid-second"
  stand.reads[ENVIRONMENTS][1]["items"].append(theirs)
  refresh_reads(stand)
  back()
  red.locator(f'[data-act="{way}"]').click()
  covered(expect, box, "saved", act.titles["en"][0])
  expect(box).to_have_count(0)
  assert len(stand.sent(*act.write)) == 1
  expect(page.locator('#env-rows a[href="#/environments/pay-dev"]')).to_be_visible()


def test_a_rename_found_by_the_retry_whose_repository_fails_is_said_saved_in_part(still_page):
  opened, expect = still_page
  act, stand = ACTS["edit-project"], outcome_stand()
  stand.dropped.add(act.write)
  stand.answers[("PUT", f"{PROJECTS}/{LEDGER}")] = FAILED
  page, box = asked(opened, expect, stand, "edit-project", DESK)
  box.locator('input[name="repository"]').fill("https://git.example.com/example/books")
  back = cut_once_written(page, stand, act)
  send(box, act)
  red = covered(expect, box, "failed", act.titles["en"][2])
  stand.dropped.clear()
  back()
  next_red(expect, box, red.locator('[data-act="again"]').click, "Project books was only partly saved")
  assert len(stand.sent(*act.write)) == 1


def test_a_repository_typed_back_after_a_lost_edit_is_sent(still_page):
  opened, expect = still_page
  stand = outcome_stand()
  act = Act(ACTS["edit-project"].route, KNOWN, None, ("PUT", f"{PROJECTS}/{LEDGER}"), None)
  stand.dropped.add(act.write)
  page = opened_at(opened, stand, DESK, act.route, "en", act.ready)
  box = edits.item_edit(page, expect)
  field = box.locator('input[name="repository"]')
  was = field.input_value()
  field.fill("https://git.example.com/example/other")
  back = lost_and_back(page, box, stand, act, expect, "Project ledger may not have been saved")
  field.fill(was)
  back()
  send(box, act)
  covered(expect, box, "saved", "Project ledger saved")
  assert [each["spec"].get("repository", "") for each in stand.sent(*act.write)] == ["https://git.example.com/example/other", was]


@pytest.mark.parametrize("name", ["new-environment", "new-project-of-an-organization", "new-organization"])
def test_a_create_that_lands_after_the_browser_s_back_leaves_the_person_where_they_are(still_page, name):
  opened, expect = still_page
  act, stand = ACTS[name], outcome_stand()
  page, box = asked(opened, expect, stand, name, DESK)
  gate = stand.hold(*act.write)
  send(box, act)
  expect(box).to_have_attribute("data-holding", "")
  other = {"new-environment": "#/environments/checkout-dev", "new-project-of-an-organization": f"{org.OPENED}/teams", "new-organization": f"#/organizations/organizations/{EMPTY}"}[name]
  page.evaluate("(hash) => { window.location.hash = hash; }", other)
  gate.set()
  covered(expect, box, "saved", act.titles["en"][0])
  expect(box).to_have_count(0)
  page.wait_for_load_state("networkidle")
  expect(page).to_have_url(f"{stand.url}/{other}")


def test_a_created_environment_opens(still_page):
  opened, expect = still_page
  act, stand = ACTS["new-environment"], outcome_stand()
  page, box = asked(opened, expect, stand, "new-environment", DESK)
  send(box, act)
  covered(expect, box, "saved", act.titles["en"][0])
  expect(page).to_have_url(f"{stand.url}/#/environments/{NEW_ENV}")


@pytest.mark.parametrize("name", CREATES)
def test_a_create_held_with_no_word_on_its_approval_is_never_said_to_wait(still_page, name):
  opened, expect = still_page
  act, stand = ACTS[name], outcome_stand()
  stand.answers[act.write] = (200, {"result": "created", "id": MADE, "held": {"approval": "hold-1", "written": None, "reason": "ApprovalUnknown"}})
  page, box = asked(opened, expect, stand, name, DESK)
  send(box, act)
  said = page.locator(".nk-snack[data-refused] p")
  expect(said.first).to_contain_text("It is not known whether")
  expect(said.last).to_have_text("Ask an administrator to look for the request. With none, delete it and create it again.")
  expect(box).to_have_count(0)
