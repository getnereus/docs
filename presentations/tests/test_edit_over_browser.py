"""An edit never writes over somebody else's change in silence (#4545, meanwhile.js), in the real portal on the outcomes'
stand-in APIs: Edit Environment's Projects and expiry, Edit profile's e-mail, Edit Project's name and repository, Edit
Organization's name, and Edit teams after a lost answer. The change of somebody else comes between the opening and Save, and
between a lost answer and Try again; on the same field to another value, to the same one, and on another field. Skips when
there is no browser."""
import copy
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


nodes = load("projects_outcome_edit_over", HERE / "test_projects_outcome_browser.py")
people = load("users_outcome_edit_over", HERE / "test_users_outcome_browser.py")
org = nodes.org
still_page, covered, shot = nodes.still_page, nodes.covered, nodes.shot
PHONE, DESK = nodes.PHONE, nodes.DESK
LEDGER, CHECKOUT = nodes.LEDGER, org.CHECKOUT
UNKNOWN = org.WRITE_UNKNOWN
CHANGED = {"en": "It changed meanwhile: check it and save again.", "pt-BR": "Houve uma mudança nesse meio-tempo: confira e salve de novo."}
UNCHECKED = "The API could not check it: try again."
NOT_YET = "It is not saved yet."
OURS, THEIRS = "https://git.example.com/example/ours", "https://git.example.com/example/theirs"
ENV = f"{nodes.ENVIRONMENTS}/pay-dev"
BORN = nodes.CLOCK - datetime.timedelta(hours=2)
SHIPPING = next(each["metadata"]["name"] for each in org.SUBPROJECTS)


def stamp(at):
  """As the form writes a time: the page's zone is UTC."""
  return at.astimezone(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M")


class Field:
  """A field of an edit: its box, its write, how it is typed, read in the form and read and changed in what the API holds.
  mine, theirs: the person's value and somebody else's, as the API holds them; shown: theirs as the form says it."""

  def __init__(self, act, write, name, mine, theirs, shown=None):
    self.act, self.write, self.name, self.mine, self.theirs, self.shown = act, write, name, mine, theirs, shown or theirs
    self.route, self.ready = nodes.ACTS[act].route if act in nodes.ACTS else "#/users/bruno", nodes.ACTS[act].ready if act in nodes.ACTS else None

  def stand(self):
    if self.act == "edit-profile":
      return people.the_stand()
    stand = nodes.outcome_stand()
    for each in stand.reads[nodes.ENVIRONMENTS][1]["items"]:
      each["metadata"]["creationTimestamp"] = BORN.astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    nodes.refresh_reads(stand)
    return stand

  def opened(self, opened, expect, stand, size, language="en"):
    if self.act == "edit-profile":
      page, box = people.asked(opened, stand, "edit-profile", size, language)
      return page, box
    page = nodes.opened_at(opened, stand, size, self.route, language, self.ready)
    if self.act == "edit-environment":
      nodes.split.act(page, "edit")
      box = page.locator(".nk-sheet")
      expect(box).to_be_visible()
      return page, box
    return page, nodes.edits.item_edit(page, expect, "org" if self.act == "edit-organization" else "projects")

  def input(self, box):
    return box.locator(f'input[name="{self.name}"]')

  def fill(self, page, box, value):
    self.input(box).fill(value)

  def typed(self, expect, box):
    expect(self.input(box)).to_have_value(self.mine)

  def object(self, stand):
    if self.act == "edit-profile":
      return next(each for each in stand.users if each["metadata"]["name"] == "bruno")
    if self.act == "edit-environment":
      return nodes.env_of(stand)
    return stand.project(LEDGER)

  def held(self, stand):
    return self.object(stand)["spec"].get(self.name)

  def put(self, stand, value):
    """Somebody else's save, or the undoing of one: what the API holds from here on."""
    spec = self.object(stand)["spec"]
    if value is None:
      spec.pop(self.name, None)
    else:
      spec[self.name] = value
    (stand.publish if self.act == "edit-profile" else lambda: nodes.refresh_reads(stand))()

  def now(self, box):
    return box.locator(".nk-field", has=box.page.locator(f'input[name="{self.name}"]')).locator(".nk-field-help")


class OrgName(Field):
  def object(self, stand):
    return next(each for each in stand.me["organizations"] if each["id"] == nodes.EMPTY)

  def held(self, stand):
    return self.object(stand)["name"]

  def put(self, stand, value):
    self.object(stand)["name"] = value
    nodes.refresh_reads(stand)


class Expiry(Field):
  """Typed as a date, whose span from the creation is the same at any minute."""

  def fill(self, page, box, value):
    self.input(box).fill(stamp(BORN + datetime.timedelta(days=int(value[:-1]))))

  def typed(self, expect, box):
    expect(self.input(box)).to_have_value(stamp(BORN + datetime.timedelta(days=int(self.mine[:-1]))))


class Serves(Field):
  def fill(self, page, box, value):
    for project in value:
      nodes.tick(page, box, project)

  def typed(self, expect, box):
    expect(box.locator(".env-srv-title")).to_have_text("2 Projects")
    expect(box.locator(".env-srv-card")).to_contain_text("checkout")

  def held(self, stand):
    spec = self.object(stand)["spec"]
    return sorted(each["id"] for each in (spec.get("serves") or [spec["owner"]]))

  def put(self, stand, value):
    spec = self.object(stand)["spec"]
    spec.pop("owner", None)
    spec.pop("serves", None)
    if value is None:
      spec["owner"] = {"kind": "Project", "id": nodes.PAY}
    else:
      spec["serves"] = [{"kind": "Project", "id": each} for each in sorted({nodes.PAY, *value})]
    nodes.refresh_reads(stand)

  def now(self, box):
    return box.locator(".env-sheet-serves > .nk-field-help")


FIELDS = {
  "environment-projects": Serves("edit-environment", ("PUT", ENV), None, [CHECKOUT], [SHIPPING]),
  "environment-expiry": Expiry("edit-environment", ("PUT", ENV), "expires", "9d", "4d"),
  "profile-email": Field("edit-profile", ("PATCH", f"{people.USERS}/bruno"), "email", "bruno.lima@example.com", "bruno@other.example.com"),
  "project-name": Field("edit-project", ("PATCH", f"{nodes.PROJECTS}/{LEDGER}"), "name", "books", "accounts"),
  "project-repository": Field("edit-project", ("PUT", f"{nodes.PROJECTS}/{LEDGER}"), "repository", OURS, THEIRS),
  "organization-name": OrgName("edit-organization", ("PATCH", f"{nodes.ORGANIZATIONS}/{nodes.EMPTY}"), "name", "acme", "example-labs"),
}
EACH = pytest.mark.parametrize("name", list(FIELDS))
BOTH = pytest.mark.parametrize("size", [PHONE, DESK])


def same(field, stand, value):
  """Whether the API holds a value of the field."""
  return field.held(stand) == (sorted({nodes.PAY, *value}) if isinstance(field, Serves) else value)


def send(box):
  box.locator('.nk-sheet-actions [data-act="ok"]').click()


def told(expect, box, field, language="en"):
  """The form is back: the red line, their value under the field, and the person's own still in it."""
  expect(box.locator(".nk-outcome")).to_have_count(0)
  notice = box.locator('.nk-notice[role="alert"]:not([hidden])')
  expect(notice).to_have_text(CHANGED[language])
  expect(notice).to_have_attribute("data-tone", "error")
  shown = {Expiry: lambda: stamp(BORN + datetime.timedelta(days=4)), Serves: lambda: None}.get(type(field), lambda: field.shown)()
  now = "Now: " if language == "en" else "Agora: "
  if shown is None:
    expect(field.now(box)).to_contain_text(now)
    expect(field.now(box)).to_contain_text("payments")
    expect(field.now(box)).not_to_contain_text("checkout")
  else:
    expect(field.now(box)).to_have_text(f"{now}{shown}")
  field.typed(expect, box)


def writes(stand, field):
  return stand.sent(*field.write)


@EACH
@pytest.mark.parametrize("size, language", [(PHONE, "en"), (PHONE, "pt-BR"), (DESK, "en")])
def test_a_field_somebody_else_changed_too_is_told_with_both_values_and_saved_only_on_purpose(still_page, name, size, language):
  opened, expect = still_page
  field, stand = FIELDS[name], FIELDS[name].stand()
  page, box = field.opened(opened, expect, stand, size, language)
  field.fill(page, box, field.mine)
  field.put(stand, field.theirs)
  send(box)
  told(expect, box, field, language)
  if field.act == "edit-environment" and size != DESK:
    # Its Change (40 px) and its expiry chips (32 px) are under a finger's 44 px in the kit's own styles; every other button is not.
    nodes.edits.fits(page, expect, box, DESK)
    for button in box.locator("button:visible:not(.nk-chip):not([data-act='change'])").all():
      nodes.edits.holds(button, "(node) => node.offsetHeight >= 44 && node.offsetWidth >= 44")
  else:
    nodes.edits.fits(page, expect, box, size)
  shot(page, f"edit-over-{name}-{language}", size)
  assert writes(stand, field) == [] and same(field, stand, field.theirs)
  # On purpose now.
  send(box)
  expect(box).to_have_count(0)
  assert len(writes(stand, field)) == 1 and same(field, stand, field.mine)


@EACH
def test_the_same_value_from_both_is_no_conflict_and_sends_nothing(still_page, name):
  opened, expect = still_page
  field, stand = FIELDS[name], FIELDS[name].stand()
  page, box = field.opened(opened, expect, stand, DESK)
  field.fill(page, box, field.mine)
  field.put(stand, field.mine)
  send(box)
  expect(box).to_have_count(0)
  assert writes(stand, field) == [] and same(field, stand, field.mine)


@pytest.mark.parametrize("typed, stored", [("9d", "216h"), ("1d", "24h"), ("2d", "2880m")])
def test_the_span_typed_stored_in_another_unit_is_no_conflict_and_sends_nothing(still_page, typed, stored):
  opened, expect = still_page
  field = FIELDS["environment-expiry"]
  stand = field.stand()
  page, box = field.opened(opened, expect, stand, DESK)
  field.fill(page, box, typed)
  field.put(stand, stored)
  send(box)
  expect(box).to_have_count(0)
  assert writes(stand, field) == [] and same(field, stand, stored)


def test_a_span_rewritten_in_another_unit_is_nobody_s_change(still_page):
  opened, expect = still_page
  field = FIELDS["environment-expiry"]
  stand = field.stand()
  field.put(stand, "1d")
  page, box = field.opened(opened, expect, stand, DESK)
  field.fill(page, box, field.mine)
  field.put(stand, "24h")
  send(box)
  expect(box).to_have_count(0)
  assert len(writes(stand, field)) == 1 and same(field, stand, field.mine)


@BOTH
@pytest.mark.parametrize("mine, other", [
  ("environment-projects", "environment-expiry"), ("environment-expiry", "environment-projects"),
  ("project-name", "project-repository"), ("project-repository", "project-name"),
])
def test_another_field_somebody_else_changed_stays_as_they_left_it(still_page, mine, other, size):
  opened, expect = still_page
  field, theirs, stand = FIELDS[mine], FIELDS[other], FIELDS[mine].stand()
  page, box = field.opened(opened, expect, stand, size)
  field.fill(page, box, field.mine)
  theirs.put(stand, theirs.theirs)
  send(box)
  expect(box).to_have_count(0)
  assert same(field, stand, field.mine) and same(theirs, stand, theirs.theirs)
  assert len(writes(stand, field)) == 1


@pytest.mark.parametrize("size", [PHONE])
def test_an_e_mail_saved_on_a_user_somebody_disabled_leaves_it_disabled(still_page, size):
  opened, expect = still_page
  field, stand = FIELDS["profile-email"], FIELDS["profile-email"].stand()
  page, box = field.opened(opened, expect, stand, size)
  field.object(stand)["spec"]["disabled"] = True
  stand.publish()
  send(box)
  expect(box).to_have_count(0)
  assert field.object(stand)["spec"]["disabled"] is True and same(field, stand, field.mine)


@EACH
@BOTH
def test_between_a_lost_answer_and_try_again_somebody_s_change_is_told(still_page, name, size):
  opened, expect = still_page
  field, stand = FIELDS[name], FIELDS[name].stand()
  page, box = field.opened(opened, expect, stand, size)
  field.fill(page, box, field.mine)
  stand.answers[field.write] = UNKNOWN
  send(box)
  red = box.locator('.nk-outcome[data-kind="failed"]')
  expect(red).to_contain_text("may not have been saved")
  del stand.answers[field.write]
  field.put(stand, field.theirs)
  red.locator('[data-act="again"]').click()
  told(expect, box, field)
  assert len(writes(stand, field)) == 1 and same(field, stand, field.theirs)
  send(box)
  expect(box).to_have_count(0)
  assert len(writes(stand, field)) == 2 and same(field, stand, field.mine)


@EACH
def test_the_form_back_from_a_lost_answer_tells_somebody_s_change(still_page, name):
  opened, expect = still_page
  field, stand = FIELDS[name], FIELDS[name].stand()
  page, box = field.opened(opened, expect, stand, DESK)
  field.fill(page, box, field.mine)
  stand.answers[field.write] = UNKNOWN
  send(box)
  red = box.locator('.nk-outcome[data-kind="failed"]')
  expect(red).to_be_visible()
  del stand.answers[field.write]
  field.put(stand, field.theirs)
  red.locator('[data-act="form"]').click()
  told(expect, box, field)
  assert len(writes(stand, field)) == 1


def unread_after(page, stand, field):
  """The write lands, and neither its answer nor a read after it comes; returns what gives the reads back."""
  stand.dropped.add(field.write)
  back = nodes.cut_once_written(page, stand, type("Write", (), {"write": field.write}))

  def again():
    back()
    stand.dropped.clear()
  return again


@EACH
def test_a_save_that_landed_unseen_and_was_undone_is_said_before_it_is_sent_again(still_page, name):
  opened, expect = still_page
  field, stand = FIELDS[name], FIELDS[name].stand()
  was = None if name == "environment-projects" else copy.deepcopy(field.held(stand))
  page, box = field.opened(opened, expect, stand, DESK)
  field.fill(page, box, field.mine)
  again = unread_after(page, stand, field)
  send(box)
  red = box.locator('.nk-outcome[data-kind="failed"]')
  expect(red).to_be_visible()
  assert same(field, stand, field.mine)
  field.put(stand, was)
  again()
  red.locator('[data-act="again"]').click()
  expect(box.locator('.nk-notice[role="alert"]:not([hidden])')).to_have_text(NOT_YET)
  assert len(writes(stand, field)) == 1 and not same(field, stand, field.mine)
  send(box)
  expect(box).to_have_count(0)
  assert len(writes(stand, field)) == 2 and same(field, stand, field.mine)


@EACH
def test_a_read_that_fails_before_the_write_is_said_and_nothing_is_sent(still_page, name):
  opened, expect = still_page
  field, stand = FIELDS[name], FIELDS[name].stand()
  page, box = field.opened(opened, expect, stand, DESK)
  field.fill(page, box, field.mine)
  path = f"**{field.write[1]}"
  page.route(path, lambda route: route.fulfill(status=200, json={}) if route.request.method == "GET" else route.fallback())
  send(box)
  red = box.locator('.nk-outcome[data-kind="failed"]')
  expect(red).to_contain_text("was not saved")
  expect(red.locator("p").first).to_have_text(UNCHECKED)
  assert writes(stand, field) == []
  page.unroute(path)
  red.locator('[data-act="again"]').click()
  expect(box).to_have_count(0)
  assert len(writes(stand, field)) == 1 and same(field, stand, field.mine)


def emptied(stand, field):
  """No owner and no serves: the one way the API takes an Environment with no Project (ADR 0041)."""
  spec = field.object(stand)["spec"]
  spec.pop("serves", None)
  spec.pop("owner", None)
  nodes.refresh_reads(stand)


def serves_none(stand, field):
  return not {"owner", "serves"} & set(field.object(stand)["spec"])


def untick_after_two_lost(page, expect, box, stand, field):
  """A Project ticked and saved unseen, unticked, and that Save with no sure answer: the next one goes through."""
  nodes.tick(page, box, CHECKOUT)
  stand.dropped.add(field.write)
  act = nodes.ACTS["edit-environment"]
  nodes.lost_and_back(page, box, stand, act, expect, act.titles["en"][2])()
  stand.after = None
  stand.dropped.clear()
  assert field.held(stand) == [CHECKOUT]
  nodes.tick(page, box, CHECKOUT)
  stand.answers[field.write] = UNKNOWN
  send(box)
  red = box.locator('.nk-outcome[data-kind="failed"]')
  expect(red).to_be_visible()
  del stand.answers[field.write]
  red.locator('[data-act="form"]').click()
  expect(box.locator(".nk-outcome")).to_have_count(0)
  expect(box.locator(".env-srv-missing")).to_be_hidden()
  send(box)
  expect(box).to_have_count(0)
  assert len(writes(stand, field)) == 3 and serves_none(stand, field)


def test_an_environment_opened_with_no_project_goes_back_to_none_after_two_lost_answers(still_page):
  """What the form may be saved with follows what it opened with, never what a lost Save left there."""
  opened, expect = still_page
  field = FIELDS["environment-projects"]
  stand = field.stand()
  emptied(stand, field)
  page, box = field.opened(opened, expect, stand, DESK)
  untick_after_two_lost(page, expect, box, stand, field)


def test_an_environment_somebody_emptied_is_saved_with_none(still_page):
  """The Projects went while the person changed the expiry: none is what stands, so the next Save asks for none."""
  opened, expect = still_page
  field, expiry = FIELDS["environment-projects"], FIELDS["environment-expiry"]
  stand = field.stand()
  page, box = expiry.opened(opened, expect, stand, DESK)
  expiry.fill(page, box, expiry.mine)
  expiry.put(stand, expiry.theirs)
  emptied(stand, field)
  send(box)
  told(expect, box, expiry)
  expect(box.locator(".env-srv-missing")).to_be_hidden()
  send(box)
  expect(box).to_have_count(0)
  assert len(writes(stand, field)) == 1 and same(expiry, stand, expiry.mine) and serves_none(stand, field)


def test_an_environment_somebody_emptied_goes_back_to_none_after_two_lost_answers(still_page):
  opened, expect = still_page
  field, expiry = FIELDS["environment-projects"], FIELDS["environment-expiry"]
  stand = field.stand()
  page, box = expiry.opened(opened, expect, stand, DESK)
  expiry.fill(page, box, expiry.mine)
  expiry.put(stand, expiry.theirs)
  emptied(stand, field)
  send(box)
  told(expect, box, expiry)
  untick_after_two_lost(page, expect, box, stand, field)


def test_the_last_project_of_an_environment_is_still_kept(still_page):
  """One that serves Projects keeps one at least, also when somebody else chose them since."""
  opened, expect = still_page
  field = FIELDS["environment-projects"]
  stand = field.stand()
  page, box = field.opened(opened, expect, stand, DESK)
  nodes.tick(page, box, nodes.PAY)
  send(box)
  expect(box.locator(".env-srv-missing")).to_be_visible()
  assert writes(stand, field) == []


@pytest.mark.parametrize("answered", [True, False], ids=["answered", "answer lost"])
def test_a_name_saved_before_the_repository_met_somebody_s_change_is_said_saved(still_page, answered):
  """The repository changed between the read and the rename: the name is there, and only the repository is to choose, also
  when the rename landed with its answer lost."""
  opened, expect = still_page
  name, repository = FIELDS["project-name"], FIELDS["project-repository"]
  stand = name.stand()
  page, box = name.opened(opened, expect, stand, DESK)
  name.fill(page, box, name.mine)
  repository.fill(page, box, repository.mine)
  stand.after = lambda method, path: repository.put(stand, repository.theirs) if (method, path) == name.write else None
  if not answered:
    stand.dropped.add(name.write)
  send(box)
  told(expect, box, repository)
  expect(name.now(box)).to_have_text("The name was saved.")
  assert len(writes(stand, name)) == 1 and writes(stand, repository) == []
  assert same(name, stand, name.mine) and same(repository, stand, repository.theirs)
  stand.after = None
  send(box)
  expect(box).to_have_count(0)
  assert len(writes(stand, name)) == 1 and len(writes(stand, repository)) == 1 and same(repository, stand, repository.mine)


# ---- Edit teams: a team's place is there or not, so only a lost answer leaves something to write over.
def adding(opened, stand, size, language="en"):
  page = people.users.opened_on(opened, stand, size, route="#/users/bruno")
  if language != "en":
    page.evaluate(f"window.localStorage.setItem('nereus.language', '{language}')")
    page.reload()
    page.locator(f"html[lang={language}]").wait_for(state="attached")
  page.locator('#users-teams [data-role="teams"]').click()
  box = page.locator(".nk-sheet")
  people.pick(box, "add", people.CHECKOUT)
  return page, box


def leave(stand):
  """Somebody else takes bruno out of the checkout's team."""
  stand.members[people.CHECKOUT] = [each for each in stand.members[people.CHECKOUT] if each["spec"]["user"] != "bruno"]
  stand.publish()


@BOTH
def test_a_team_added_with_its_answer_lost_is_seen_at_once_so_nobody_s_removal_is_undone(still_page, size):
  opened, expect = still_page
  stand = people.the_stand()
  write = ("PUT", f"{people.MEMBERS}/{people.CHECKOUT}.bruno")
  stand.dropped.add(write)
  page, box = adding(opened, stand, size)
  send(box)
  covered(expect, box, "saved", "bruno saved")
  leave(stand)
  expect(box).to_have_count(0)
  assert len(stand.sent(*write)) == 1 and people.CHECKOUT not in people.teams_of(stand, "bruno")


@BOTH
@pytest.mark.parametrize("language", ["en", "pt-BR"])
def test_a_team_added_unseen_and_then_removed_by_somebody_is_said_before_it_is_added_again(still_page, size, language):
  opened, expect = still_page
  stand = people.the_stand()
  write = ("PUT", f"{people.MEMBERS}/{people.CHECKOUT}.bruno")
  stand.dropped.add(write)
  page, box = adding(opened, stand, size, language)
  page.route(f"**{people.MEMBERS}", lambda route: route.abort())
  send(box)
  red = box.locator('.nk-outcome[data-kind="failed"]')
  expect(red).to_be_visible()
  assert people.CHECKOUT in people.teams_of(stand, "bruno")
  leave(stand)
  page.unroute(f"**{people.MEMBERS}")
  stand.dropped.clear()
  red.locator('[data-act="again"]').click()
  expect(box.locator('.nk-notice[role="alert"]:not([hidden])')).to_have_text("checkout: It is not saved yet." if language == "en" else "checkout: Ainda não foi salvo.")
  nodes.edits.fits(page, expect, box, size)
  shot(page, f"edit-over-teams-{language}", size)
  assert len(stand.sent(*write)) == 1 and people.CHECKOUT not in people.teams_of(stand, "bruno")
  send(box)
  expect(box).to_have_count(0)
  assert people.CHECKOUT in people.teams_of(stand, "bruno")
