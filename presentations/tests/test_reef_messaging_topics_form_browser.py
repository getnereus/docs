"""Create, Edit and Delete of a Topic in the real portal (#3724), by the form the messaging Reef declares
(cli/src/nereus/interfaces/messaging/screen.yaml), on a stand-in API that keeps them as the real one does (api/identified_routes.py):
a POST of a NAME, which gives the id, and a PUT and a DELETE by the id. Two Topics of one NAME under two owners come first: each is
made, told apart in the list, edited and deleted alone. What the form does for any Reef is held by test_reef_screen_form_browser.py,
and the owner taken from the bar by test_reef_rooms_screen_browser.py. At 390 x 844, 412 x 640 and 1440 x 900.
NEREUS_SHOTS=<folder> keeps a picture of each step. Skips when there is no browser."""
import copy
import importlib.machinery
import importlib.util
import pathlib
import re

import pytest

HERE = pathlib.Path(__file__).resolve().parent


def load(name, path):
  loader = importlib.machinery.SourceFileLoader(name, str(path))
  module = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
  loader.exec_module(module)
  return module


messaging = load("reef_messaging_screen_browser", HERE / "test_reef_messaging_screen_browser.py")
rooms = load("reef_rooms_screen_browser", HERE / "test_reef_rooms_screen_browser.py")
deletes, forms = messaging.deletes, rooms.forms
lists_page = messaging.lists_page
PHONE, DESKTOP, SIZES = deletes.PHONE, deletes.DESKTOP, deletes.SIZES
SCREEN_AT, ASKS, PLUS = messaging.SCREEN_AT, rooms.ASKS, rooms.PLUS
ORG, SHOP, BILLING = rooms.ORG, rooms.SHOP, rooms.BILLING
# The ids the API gives, in order.
IDS = ["tpc-3a5c7e9g1j", "tpc-4b6d8f0h2k"]
TEXT = {"type": "string", "required": False}
# What GET /v1/screens says of the form, from the CRD: held by cli/tests/test_reef_screen.py.
JOINED = {"apiVersion": "messaging.getnereus.dev/v1alpha1", "mandate": True, "identified": True, "mandates": messaging.MANDATES[:1], "form": {
  "access": {**TEXT, "enum": ["shared", "owner"], "default": "shared"}, "max-age": TEXT, "max-bytes": TEXT,
  "deletion-policy": {**TEXT, "enum": ["retain", "delete"], "default": "retain"}}}
AGE = "When it keeps them for less time, older messages are dropped and cannot come back."
WORDS = {
  "en": {"new": "New topic", "edit": "Edit orders", "labels": ["Name", "Owner", "Access", "Keeps messages for", "Keeps at most", "When deleted"],
         "help": ["Lowercase letters, digits and '-'.", "The place chosen in the bar.", "Who may use it, which never changes.", "A number and s, m, h or d, or empty for no limit.",
                  "A number and K, M or G, or empty for its Mandate's limit."],
         "picks": ["Shared", "Owner only", "Any message it holds is kept", "Any message it holds is deleted"], "made": "orders created"},
  "pt-BR": {"new": "Criar tópico", "edit": "Editar orders", "labels": ["Nome", "Dono", "Acesso", "Guarda mensagens por", "Guarda no máximo", "Ao apagar"],
            "help": ["Letras minúsculas, dígitos e '-'.", "O lugar escolhido na barra.", "Quem pode usar, o que nunca muda.", "Um número e s, m, h ou d, ou vazio para não ter limite.",
                     "Um número e K, M ou G, ou vazio para o limite do Mandate."],
            "picks": ["Compartilhado", "Só do dono", "Se guarda mensagens, elas ficam", "Se guarda mensagens, elas são apagadas"], "made": "Item criado: orders"},
}


def topic(object_id, owner, name="orders", created="2026-12-24T11:59:30Z", **spec):
  """One as the API keeps it, on its way to its Nereid."""
  return messaging.made("Topic", object_id, owner, created, name=name, **spec)


class Api(deletes.Api):
  """The Topics' own routes. may: the verbs can-i allows. places: the ids of the places it allows a create at. held: what the next
  write answers, "taken" for one taken with no answer and "abort" for one that never arrived."""

  def __init__(self, page, may, places, items, held):
    self.items, self.may, self.places, self.held, self.stays = {"topics": copy.deepcopy(list(items))}, may, places, held, False
    self.asked, self.sent, self.ids = [], [], list(IDS)
    page.route(f"**{deletes.CAN_I}", self.can_i)
    page.route(re.compile(r"/v1/messaging/topics(/[^/?]+)?(\?.*)?$"), self.answer)

  def can_i(self, route):
    question = route.request.post_data_json
    self.asked.append(question)
    here = question["verb"] != "create" or (question["reef"] == "messaging" and (question.get("owner") or {}).get("id") in self.places)
    route.fulfill(status=200, json={"allowed": question["verb"] in self.may and here})

  def answer(self, route):
    method, path = route.request.method, route.request.url.split("/v1/messaging/")[1]
    if method == "GET":
      route.fulfill(status=200, json={"items": self.items["topics"]})
      return
    self.sent.append((method, path, route.request.post_data_json if method != "DELETE" else None))
    held, self.held = self.held, None
    if held == "abort":
      route.abort()
    elif isinstance(held, tuple):
      route.fulfill(status=held[0], json=held[1])
    elif method == "DELETE":
      self.deleted(route, "topics", path.split("/")[1])
    else:
      found = self.written(method, path, route.request.post_data_json)
      if held == "taken":
        route.abort()
      elif found is None:
        route.fulfill(status=409, json={"error": {"code": "AlreadyExists", "message": "messaging/topics/orders already exists under project/acme/shop (id tpc-3a5c7e9g1j)"}})
      else:
        route.fulfill(status=200, json={"result": "created" if method == "POST" else "configured", "id": found["metadata"]["name"], "object": found})

  def written(self, method, path, body):
    """The one written; None when its owner has one of that NAME."""
    if method == "PUT":
      found = self.named("topics", path.split("/")[1])
      found["spec"] = body["spec"]
      return found
    assert path == "topics" and set(body) == {"name", "spec"}, (path, body)
    if any((each["spec"].get("name"), each["spec"]["owner"]) == (body["name"], body["spec"]["owner"]) for each in self.items["topics"]):
      return None
    found = topic(self.ids.pop(0), body["spec"]["owner"], body["name"])
    found["spec"] = {"access": "shared", "deletionPolicy": "retain", "mandate": "nats", **body["spec"], "name": body["name"]}
    self.items["topics"].append(found)
    return found


def opened_at(opened, size, name="", project=None, may=("create", "apply", "delete"), places=(ORG["id"], SHOP["id"], BILLING["id"]), items=(), held=None, lang="en"):
  entry = copy.deepcopy(messaging.ENTRY)
  entry["kinds"]["topics"].update(copy.deepcopy(JOINED))
  page = opened(size, "light", api={**rooms.reefs.api(more=(entry,)), **rooms.TENANCY, **{f"/v1/messaging/{plural}": (200, {"items": []}) for plural in ("queues", "readers", "writers")}}, person=rooms.PERSON)
  page.locator('#tabs [data-tab="messaging"]').wait_for(state="attached")
  stand = Api(page, may, places, items, held)
  go(page, name)
  page.locator(f"{SCREEN_AT} .nk-split:not([data-loading])").wait_for()
  if project:
    rooms.choose(page, project)
  page.locator(f'{SCREEN_AT}[data-can-delete="known"]').wait_for()
  if lang != "en":
    messaging.in_portuguese(page)
  return page, stand


def go(page, name=""):
  page.evaluate("(hash) => { location.hash = hash; }", f"#/messaging/topics{f'/{name}' if name else ''}")


def make(page, expect, object_id, path, **values):
  """Makes orders at the bar's place, and it opens at its id."""
  sheet = forms.create(page)
  expect(sheet.locator('[name="owner"]')).to_have_value(path)
  for name, value in {"name": "orders", **values}.items():
    sheet.locator(f'[name="{name.replace("_", "-")}"]').fill(value)
  forms.save(sheet)
  expect(sheet).to_have_count(0)
  expect(page).to_have_url(re.compile(f"#/messaging/topics/{object_id}$"))
  expect(page.locator(f"{SCREEN_AT} .nk-item-title")).to_contain_text("orders")
  expect(page.locator(f"{SCREEN_AT} .nk-facts dd").first).to_have_text(path)


@pytest.mark.parametrize("size", SIZES)
def test_two_topics_of_one_name_are_made_told_apart_and_each_edited_and_deleted_alone(lists_page, size):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, project=SHOP)
  screen = page.locator(SCREEN_AT)
  first, second = IDS
  make(page, expect, first, "project/acme/shop", max_age="30d")
  rooms.choose(page, BILLING)
  go(page)
  make(page, expect, second, "project/acme/billing")
  assert stand.sent == [("POST", "topics", {"name": "orders", "spec": {"owner": SHOP, "maxAge": "30d"}}), ("POST", "topics", {"name": "orders", "spec": {"owner": BILLING}})]
  assert [each["owner"] for each in stand.asked if each["verb"] == "create" and (each["reef"], each["kinds"]) == ("messaging", "topics")][-2:] == [SHOP, BILLING]

  go(page)
  expect(deletes.rows(page)).to_have_text(["orders", "orders"])
  messaging.metas(page, expect, size, ["project/acme/shop · Shared", "project/acme/billing · Shared"])
  deletes.shot(page, "topics-two", size)
  if size != DESKTOP:
    # A table is narrowed by its columns instead (test_reef_rooms_table_browser.py).
    # The search reads the owner's path too.
    find = screen.locator(".nk-find input")
    find.fill("acme/billing")
    expect(screen.locator(".nk-pane-row-meta")).to_have_text(["project/acme/billing · Shared"])
    find.fill(SHOP["id"])
    expect(screen.locator(".nk-pane-row-meta")).to_have_text(["project/acme/shop · Shared"])
    find.fill("")
    expect(deletes.rows(page)).to_have_count(2)

  # Each is edited alone, by its id, with its NAME typed for what may drop messages.
  del stand.sent[:]
  deletes.rows(page).first.click()
  sheet = forms.edit(page)
  expect(sheet.locator('[name="owner"]')).to_have_value("project/acme/shop")
  sheet.locator('[name="max-age"]').fill("7d")
  rooms.saved(page, sheet, "orders")
  expect(sheet).to_have_count(0)
  expect(screen.locator(".nk-facts dd")).to_have_text(["project/acme/shop", "Shared", "7d"])
  go(page, second)
  expect(screen.locator(".nk-facts dd")).to_have_text(["project/acme/billing", "Shared"])
  sheet = forms.edit(page)
  sheet.get_by_role("radio", name="Any message it holds is deleted").click()
  forms.save(sheet)
  expect(sheet).to_have_count(0)
  kept = {"access": "shared", "mandate": "nats", "name": "orders"}
  assert stand.sent == [
    ("PUT", f"topics/{first}", {"spec": {**kept, "deletionPolicy": "retain", "owner": SHOP, "maxAge": "7d"}, "mustNotExist": False}),
    ("PUT", f"topics/{second}", {"spec": {**kept, "deletionPolicy": "delete", "owner": BILLING}, "mustNotExist": False})]

  # And deleted alone: the dialog asks for its NAME and says whose it is.
  del stand.sent[:]
  expect(page.locator(f'{SCREEN_AT}[data-can-delete="known"]')).to_have_count(1)
  deletes.press(page)
  box = deletes.dialog_in(page, expect)
  expect(box.locator("h2")).to_have_text("Delete orders?")
  expect(box.locator(".project-delete-text")).to_have_text("It belongs to project/acme/billing: code that uses it may stop. Any message it holds is deleted.")
  deletes.fits(page, expect, box)
  deletes.shot(page, "topic-delete", size)
  # Its id is not what is asked.
  box.locator("input").fill(second)
  expect(box.locator('[data-act="ok"]')).to_be_disabled()
  deletes.confirm(page, "orders")
  expect(box).to_have_count(0)
  go(page)
  messaging.metas(page, expect, size, ["project/acme/shop · Shared"])
  assert stand.sent == [("DELETE", f"topics/{second}", None)]
  assert [each["metadata"]["name"] for each in stand.items["topics"]] == [first]


@pytest.mark.parametrize("lang", sorted(WORDS))
@pytest.mark.parametrize("size", SIZES)
def test_the_form_of_a_new_topic_and_the_command_it_shows(lists_page, size, lang):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, project=SHOP, lang=lang)
  words, sheet = WORDS[lang], forms.create(page)
  expect(sheet.locator(".nk-sheet-title")).to_have_text(words["new"])
  expect(sheet.locator(".nk-field-label")).to_have_text(words["labels"])
  expect(sheet.locator(".nk-field-help")).to_have_text(words["help"])
  expect(sheet.locator("[role=radio] .nk-pick-title")).to_have_text(words["picks"])
  expect(sheet).not_to_contain_text(re.compile(r"namespace|nereus-system|prj-", re.IGNORECASE), use_inner_text=True)
  forms.fits(page, expect, sheet)
  sheet.locator('[name="name"]').fill("orders")
  sheet.get_by_role("radio", name=words["picks"][1]).click()
  sheet.locator('[name="max-age"]').fill("30d")
  sheet.locator('[name="max-bytes"]').fill("16M")
  sheet.locator('[name="name"]').scroll_into_view_if_needed()
  deletes.shot(page, f"topic-create-{lang}", size)
  shown = page.locator(".nk-cli pre")
  sheet.locator('[data-act="cli"]').click()
  expect(shown).to_have_text(re.compile(r"^\$ nereus messaging topic create orders[\s\\]+--owner project/acme/shop[\s\\]+--access owner[\s\\]+--max-age 30d[\s\\]+--max-bytes 16M$"))
  page.keyboard.press("Escape")
  sheet.locator('[data-act="yaml"]').click()
  expect(shown).to_contain_text("name: orders")
  expect(shown).not_to_contain_text("namespace")
  page.keyboard.press("Escape")
  forms.save(sheet)
  expect(sheet).to_have_count(0)
  assert stand.sent == [("POST", "topics", {"name": "orders", "spec": {"owner": SHOP, "access": "owner", "maxAge": "30d", "maxBytes": "16M"}})]
  expect(page.locator(".nk-outcome-said")).to_contain_text(words["made"])


@pytest.mark.parametrize("lang", sorted(WORDS))
@pytest.mark.parametrize("size", SIZES)
def test_the_form_of_an_edit_locks_what_never_changes_and_shows_the_file_s_command(lists_page, size, lang):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, IDS[0], items=[topic(IDS[0], SHOP, access="owner", maxAge="30d")], lang=lang)
  words, sheet = WORDS[lang], forms.edit(page)
  assert {"verb": "apply", "reef": "messaging", "kinds": "topics", "owner": SHOP} in stand.asked
  expect(sheet.locator(".nk-sheet-title")).to_have_text(words["edit"])
  expect(sheet.locator(".nk-field-label")).to_have_text(words["labels"])
  for name, value in (("name", "orders"), ("owner", "project/acme/shop"), ("access", words["picks"][1])):
    expect(sheet.locator(f'[name="{name}"]')).to_have_value(value)
    expect(sheet.locator(f'[name="{name}"]')).to_have_attribute("readonly", "")
  forms.fits(page, expect, sheet)
  deletes.shot(page, f"topic-edit-{lang}", size)
  shown = page.locator(".nk-cli pre")
  sheet.locator('[data-act="cli"]').click()
  expect(shown).to_have_text(re.compile(r"^\$ nereus messaging topic apply[\s\\]+--from-file orders\.yaml$"))
  page.keyboard.press("Escape")
  sheet.locator('[data-act="yaml"]').click()
  expect(shown).to_contain_text("name: orders")
  expect(shown).not_to_contain_text(IDS[0])
  page.keyboard.press("Escape")
  sheet.locator('[name="max-age"]').fill("1h")
  forms.save(sheet)
  asks = page.locator(ASKS)
  expect(asks.locator(".nk-dialog-title")).to_have_text("Change orders?" if lang == "en" else "Alterar orders?")
  expect(asks.locator('[data-act="ok"]')).to_be_disabled()
  if lang == "en":
    expect(asks.locator(".nk-dialog-text")).to_have_text(AGE)
  page.keyboard.press("Escape")
  expect(asks).to_have_count(0)
  assert stand.sent == []


def test_a_name_its_owner_has_is_said_at_the_name_and_the_api_says_what_is_no_name(lists_page):
  opened, expect = lists_page
  page, stand = opened_at(opened, PHONE, project=SHOP, items=[topic(IDS[0], SHOP)])
  sheet = forms.create(page)
  sheet.locator('[name="name"]').fill("orders")
  forms.save(sheet)
  expect(forms.error_of(sheet, "name")).to_have_text("This name is taken: choose another.")
  line = "'tpc-0000000001' is not a valid topic name: it has the form of an id (<3 letters>-<10 characters>)"
  stand.held = (400, {"error": {"code": "Invalid", "message": line}})
  sheet.locator('[name="name"]').fill("tpc-0000000001")
  forms.save(sheet)
  expect(forms.error_of(sheet, "name")).to_contain_text(line)
  assert len(stand.items["topics"]) == 1


@pytest.mark.parametrize("held, before, sent", [
  ("taken", [], 1),
  # Another owner's of that NAME is never taken for the one sent, nor one its own owner had already.
  ("abort", [topic("tpc-9z8y7x6w5v", BILLING)], 2),
  ("abort", [topic("tpc-9z8y7x6w5v", SHOP)], 2),
], ids=["mine", "another-owner's", "older"])
def test_after_a_lost_answer_only_the_topic_sent_is_taken_for_it(lists_page, held, before, sent):
  opened, expect = lists_page
  page, stand = opened_at(opened, DESKTOP, project=SHOP, items=before, held=held)
  sheet = forms.create(page)
  sheet.locator('[name="name"]').fill("orders")
  forms.save(sheet)
  forms.red(expect, sheet, "orders may not have been created").locator('[data-act="again"]').click()
  if before and before[0]["spec"]["owner"] == SHOP:
    expect(forms.error_of(sheet, "name")).to_have_text("This name is taken: choose another.")
  else:
    expect(sheet).to_have_count(0)
    expect(page).to_have_url(re.compile(f"#/messaging/topics/{IDS[0]}$"))
  assert [method for method, *_ in stand.sent] == ["POST"] * sent


def test_an_edit_of_a_topic_deleted_meanwhile_never_reaches_the_other_of_its_name(lists_page):
  opened, expect = lists_page
  page, stand = opened_at(opened, DESKTOP, IDS[0], items=[topic(IDS[0], SHOP), topic(IDS[1], BILLING)])
  sheet = forms.edit(page)
  sheet.locator('[name="max-age"]').fill("7d")
  stand.items["topics"] = stand.items["topics"][1:]
  rooms.saved(page, sheet, "orders")
  forms.told(expect, sheet, "orders was deleted meanwhile.")
  assert stand.sent == []


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("may, places, seen", [
  ((), (), []),
  (("create",), (BILLING["id"],), []),
  (("create",), (SHOP["id"],), ["create"]),
  (("apply",), (), ["edit"]),
  (("delete",), (), ["delete"]),
], ids=["nothing", "create-elsewhere", "create-here", "edit", "delete"])
def test_each_right_draws_its_own_action_and_no_other(lists_page, size, may, places, seen):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, project=SHOP, may=may, places=places, items=[topic(IDS[0], SHOP)])
  expect(page.locator(PLUS)).to_have_count(1 if "create" in seen else 0)
  go(page, IDS[0])
  expect(page.locator(f"{SCREEN_AT} .nk-item-title")).to_contain_text("orders")
  page.locator(f'{SCREEN_AT}[data-can-delete="known"]').wait_for()
  for each in ("edit", "delete"):
    expect(page.locator(f'{SCREEN_AT} .nk-item-bar [data-act="{each}"]')).to_have_count(1 if each in seen else 0)
  assert stand.sent == []


def test_a_write_the_api_refuses_says_so_and_changes_nothing(lists_page):
  opened, expect = lists_page
  page, stand = opened_at(opened, PHONE, IDS[0], items=[topic(IDS[0], SHOP, maxAge="30d")], held=(403, rooms.reefs.FORBIDDEN))
  sheet = forms.edit(page)
  sheet.locator('[name="max-age"]').fill("7d")
  rooms.saved(page, sheet, "orders")
  forms.told(expect, sheet, "You may not do this: ask an administrator.")
  expect(sheet.locator('[name="max-age"]')).to_have_value("7d")
  assert stand.items["topics"][0]["spec"]["maxAge"] == "30d"


@pytest.mark.parametrize("lang, line", [("en", "To change it, use nereus messaging topic apply."), ("pt-BR", "Para alterar, use nereus messaging topic apply.")])
@pytest.mark.parametrize("size", SIZES)
def test_a_topic_made_before_ids_has_no_edit_and_no_delete_and_names_the_command(lists_page, size, lang, line):
  """The API's routes take an id, so either would answer 404."""
  opened, expect = lists_page
  older = topic("wakeups", SHOP)
  del older["spec"]["name"]
  page, stand = opened_at(opened, size, "wakeups", items=[older, topic(IDS[0], SHOP)], lang=lang)
  screen = page.locator(SCREEN_AT)
  expect(screen.locator(".nk-item-title")).to_contain_text("wakeups")
  expect(screen.locator(".nk-card-foot")).to_have_text(line)
  expect(screen.locator('.nk-item-bar [data-act="edit"], .nk-item-bar [data-act="delete"]')).to_have_count(0)
  deletes.shot(page, f"topic-older-{lang}", size)
  # The next one, with an id, has both.
  go(page, IDS[0])
  expect(screen.locator(".nk-card-foot")).to_have_count(0)
  expect(screen.locator('.nk-item-bar [data-act="edit"], .nk-item-bar [data-act="delete"]')).to_have_count(2)


def test_a_reader_of_a_topic_made_before_ids_is_told_no_command(lists_page):
  opened, expect = lists_page
  page, _ = opened_at(opened, DESKTOP, "wakeups", may=(), items=[topic("wakeups", SHOP)])
  expect(page.locator(rooms.TITLE)).to_have_text("orders")
  expect(page.locator(f"{SCREEN_AT} .nk-card-foot")).to_have_count(0)


# Another Project, given the name shop after the first became shop-legacy.
LATER = {"kind": "Project", "id": "prj-5n7p9r1t3v"}


def renamed(page, status=200):
  """The tree as others left it while this tab was open."""
  placed = [(SHOP, "shop-legacy"), (LATER, "shop"), (BILLING, "billing")]
  items = [{"kind": "Project", "metadata": {"name": node["id"]}, "spec": {"name": name, "parent": ORG}} for node, name in placed]
  page.route("**/v1/tenancy/projects", lambda route: route.fulfill(status=status, json={"items": items} if status == 200 else {"error": {"code": "Internal", "message": "no"}}))


def owner_said(page, expect):
  """What the open item's Delete says of its owner, then what its Edit does."""
  deletes.press(page)
  box = deletes.dialog_in(page, expect)
  text = box.locator(".project-delete-text").inner_text()
  page.keyboard.press("Escape")
  expect(box).to_have_count(0)
  sheet = forms.edit(page)
  whose = sheet.locator('[name="owner"]').input_value()
  page.keyboard.press("Escape")
  expect(sheet).to_have_count(0)
  return text.split(":")[0], whose


@pytest.mark.parametrize("size", [PHONE, DESKTOP])
def test_a_delete_and_an_edit_name_the_owner_by_a_tree_read_when_they_open(lists_page, size):
  """shop was renamed and another shop made while the tab was open: the old tree would name the wrong Project."""
  opened, expect = lists_page
  page, _ = opened_at(opened, size, IDS[0], items=[topic(IDS[0], SHOP), topic(IDS[1], LATER)])
  expect(page.locator(f"{SCREEN_AT} .nk-about dd", has_text="project/")).to_have_text("project/acme/shop")
  renamed(page)
  assert owner_said(page, expect) == ("It belongs to project/acme/shop-legacy", "project/acme/shop-legacy")
  go(page, IDS[1])
  expect(page.locator(f"{SCREEN_AT} .nk-about dd", has_text="project/")).to_have_text("project/acme/shop")
  page.locator(f'{SCREEN_AT}[data-can-delete="known"]').wait_for()
  assert owner_said(page, expect) == ("It belongs to project/acme/shop", "project/acme/shop")


def test_a_tree_that_cannot_be_read_leaves_the_owner_s_id_in_the_delete_and_the_edit(lists_page):
  opened, expect = lists_page
  page, _ = opened_at(opened, PHONE, IDS[0], items=[topic(IDS[0], SHOP)])
  renamed(page, status=500)
  assert owner_said(page, expect) == (f"It belongs to project/{SHOP['id']}", f"project/{SHOP['id']}")
  # No answer at all is waited for a moment only.
  page.unroute("**/v1/tenancy/projects")
  page.route("**/v1/tenancy/projects", lambda route: None)
  assert owner_said(page, expect) == (f"It belongs to project/{SHOP['id']}", f"project/{SHOP['id']}")


def test_the_list_read_again_has_the_tree_read_again_at_most_once_a_minute(lists_page):
  opened, expect = lists_page
  page, _ = opened_at(opened, DESKTOP, items=[topic(IDS[0], SHOP), topic(IDS[1], LATER)])
  messaging.metas(page, expect, DESKTOP, ["project/acme/shop · Shared", f"project/{LATER['id']} · Shared"])
  renamed(page)
  asked = []
  page.on("request", lambda request: asked.append(request.url) if request.url.endswith("/v1/tenancy/projects") else None)
  rooms.read_again(page)
  page.evaluate("async (at) => { await document.querySelector(at).refresh(); }", "nereus-reef-screen:not([hidden])")
  assert asked == []
  page.evaluate("() => { const now = Date.now.bind(Date); Date.now = () => now() + 61000; }")
  rooms.read_again(page)
  messaging.metas(page, expect, DESKTOP, ["project/acme/shop-legacy · Shared", "project/acme/shop · Shared"])
  rooms.read_again(page)
  page.evaluate("async (at) => { await document.querySelector(at).refresh(); }", "nereus-reef-screen:not([hidden])")
  assert len(asked) == 1
