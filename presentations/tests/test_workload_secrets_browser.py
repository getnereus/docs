"""A secret given to a Workload in the real portal (#4599), from the Workload's screen and from the Secret's, by the contracts this
repository ships: both cards, the form they share, a binding's Edit and Delete, and what each says while a list is on its way, is not read
or is refused. The stand-in answers what the API does (api/secrets_routes.py, nereus.workload_bindings). NEREUS_SHOTS=<folder> keeps a
picture of each screen. Skips when there is no browser."""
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


kinds = load("kind_forms", HERE / "kind_forms.py")
secrets = load("reef_secrets_screen_browser", HERE / "test_reef_secrets_screen_browser.py")
catalog = load("reef_catalog_screen_browser", HERE / "test_reef_catalog_screen_browser.py")
forms, deletes, refusal = kinds.forms, secrets.deletes, kinds.forms.refusal
lists_page = forms.lists_page
PHONE, SHORT, DESKTOP, SIZES = forms.PHONE, forms.SHORT, forms.DESKTOP, forms.SIZES
AT = "nereus-reef-screen:visible"
WORKLOAD, SECRET, BINDINGS = "#/catalog/workloads/hello", "#/secrets/secrets/team-a.smtp", "#/secrets/bindings"
LISTS = {"bindings": "/v1/secrets/bindings?environment=*", "secrets": "/v1/secrets/secrets", "workloads": "/v1/catalog/workloads", "deliveries": "/v1/delivery/deliveries", "environments": "/v1/environment/environments",
         **{each: f"/v1/catalog/{each}" for each in ("packages", "workloadtypes", "packagetypes")}, "vaults": "/v1/secrets/vaults?environment=*"}
FORBIDDEN = refusal(403, "Forbidden", "you may not list this")
BROKEN = refusal(502, "ClusterError", "the cluster did not answer")
WORKLOADS = [catalog.made("Workload", name, {"owner": catalog.SHOP, "type": "web-app", "audience": []}, "2026-12-01T10:00:00Z", "True", "NotApplicable", catalog.NO_RUNTIME) for name in ("hello", "idle", "report")]


def environment(name, phase="Ready", elsewhere=False, **metadata):
  at = {"nereid": "vcluster" if elsewhere else "k3d", "kubernetes": {"context": name, **({"secretRef": {"name": f"kubeconfig-{name}", "namespace": secrets.SYSTEM}} if elsewhere else {})}} if phase == "Ready" else {}
  return {"kind": "Environment", "metadata": {"name": name, "uid": f"uid-{name}", **metadata}, "spec": {}, "status": {"phase": phase, **at}}


def delivery(workload, at):
  return {"kind": "Delivery", "metadata": {"name": f"{workload}-{at}", "uid": f"uid-{workload}-{at}"}, "spec": {"workload": workload, "environment": at}, "status": {}}


# The person sees every Environment but hidden, which a Delivery names.
ENVIRONMENTS = [environment("shop-dev"), environment("shop-new", "Provisioning"), environment("shop-old", deletionTimestamp="2026-12-24T10:00:00Z"), environment("shop-prod", elsewhere=True), environment("shop-test")]
DELIVERIES = [*(delivery("hello", each) for each in ("shop-dev", "shop-new", "shop-old", "shop-prod", "shop-test", "hidden")), delivery("report", "shop-dev")]
SECRETS = [secrets.secret("team-a", "smtp", "2026-12-01T09:30:00Z", ["password", "username"], "2", updated="2026-12-20T16:02:00Z"),
           secrets.secret("team-a", "token", "2026-12-01T09:30:00Z", ["value"], "1", updated="2026-12-20T16:02:00Z"),
           # No folder has this name, so the API refuses it for a Workload.
           secrets.secret("default", "old.webhook", "2026-12-01T09:30:00Z", ["signing-key"], "1", updated="2026-12-20T16:02:00Z")]
# What the API takes away before it answers (secrets_service.without_values): given here, so a screen that drew it would be seen.
VALUE = "c2VjcmV0LXZhbHVl"
for each in SECRETS:
  each["spec"]["data"] = {key: {"ciphertext": VALUE} for key in each["spec"]["keys"]}
  each["metadata"]["annotations"] = {"kubectl.kubernetes.io/last-applied-configuration": VALUE}


def binding(workload="hello", at="shop-dev", name="smtp", secret="team-a/smtp", version="2", reason="Delivered", message="", keys=None, variables=None, restarted=None):
  """A Workload's Binding as the API answers it: no namespace, and its Environment in its status."""
  item = secrets.thing("SecretBinding", f"{workload}.{at}.{name}", "2026-12-20T09:00:00Z", {"secret": secret, "workload": workload, "environment": at, "name": name, **({"keys": keys} if keys else {}), **({"variables": variables} if variables else {})})
  item["metadata"] = {**{key: value for key, value in item["metadata"].items() if key != "namespace"}, "uid": f"uid-{workload}-{at}-{name}"}
  base = {"environment": at, "nereid": "openbao", "mandate": "openbao"}
  if version:
    return secrets.ready(item, {**base, "phase": "Ready", "version": version, "lastDeliveredAt": "2026-12-20T16:03:00Z", "delivery": f"{workload}-{at}", **({"variables": {"names": sorted(variables), "stamp": f"{secret}@{version} 2026-12-20T16:03:00Z"}} if variables else {}), **({"restartedAt": restarted} if restarted else {})}, True, reason, f"Delivered version {version}.")
  return secrets.ready(item, {**base, "phase": "Pending"}, False, reason, message)


# When a new value last asked a Workload to restart, and how the screens say it.
RESTARTED = "2026-12-20T16:03:00Z"
ONLY, RESTARTS = "My code only reads environment variables", "A new value restarts the Workload."
BOTH = "A new value of a variable restarts the Workload; a file is replaced."
WEBHOOK = secrets.secret("team-a", "webhook", "2026-12-01T09:30:00Z", ["signing-key"], "1", updated="2026-12-20T16:02:00Z")
MIXED = {"keys": {"username": "username"}, "variables": {"SMTP_PASSWORD": "password"}}
SMTP = f"{BINDINGS}/shop-dev/hello.shop-dev.smtp"


class Stand:
  """may: the verbs can-i allows on a Binding. held: what each PUT answers, in order: None a yes, "abort" for no answer, "taken" for one
  taken with no answer, a (status, body). hold: the method whose next request on one Binding waits for let_go(). lists: what a list answers in the place of its objects, "wait" for one that never answers."""

  def __init__(self, page, bindings=(), may=("create", "apply", "delete"), held=(), lists=None, **items):
    self.items = {"bindings": list(bindings), "secrets": SECRETS, "workloads": WORKLOADS, "deliveries": DELIVERIES, "environments": ENVIRONMENTS, **{each: [] for each in ("packages", "workloadtypes", "packagetypes", "vaults")}, **items}
    self.items = copy.deepcopy(self.items)
    self.hold, self.waiting = None, None
    self.may, self.held, self.lists, self.sent, self.asked, self.errors = may, list(held), lists or {}, [], [], []
    page.on("console", lambda each: self.errors.append(each.text))
    page.route("**/v1/authorization/can-i", self.can_i)
    page.route(re.compile(r"/v1/(secrets/(bindings|secrets|vaults)|catalog/\w+|delivery/deliveries|environment/environments)(\?|/|$)"), self.answer)

  def reached(self, page):
    """Waits for the request that is held."""
    for _ in range(100):
      if self.waiting:
        return
      page.wait_for_timeout(50)
    raise AssertionError("no request was held")

  def let_go(self):
    route, self.waiting = self.waiting, None
    self.answer(route)

  def can_i(self, route):
    self.asked.append(route.request.post_data_json)
    route.fulfill(status=200, json={"allowed": self.asked[-1]["verb"] in self.may and self.asked[-1]["kinds"] == "bindings"})

  def answer(self, route):
    path = route.request.url.split("//")[1].partition("/")[2].replace("%2A", "*")
    plural = next((each for each, at in LISTS.items() if f"/{path}" == at), None)
    if plural:
      held = self.lists.get(plural)
      if held != "wait":
        route.fulfill(status=held[0], json=held[1]) if held else route.fulfill(status=200, json={"items": self.items[plural]})
      return
    if route.request.method == self.hold:
      self.hold, self.waiting = None, route
      return
    name, at = re.fullmatch(r"v1/secrets/bindings/([a-z0-9.-]+)\?environment=([a-z0-9-]+)", path).groups()
    assert name.split(".")[1] == at
    had = next((each for each in self.items["bindings"] if each["metadata"]["name"] == name), None)
    if route.request.method == "GET":
      route.fulfill(status=200, json={"object": had}) if had else route.fulfill(status=404, json=refusal(404, "NotFound", f"binding {name} does not exist")[1])
      return
    if route.request.method == "DELETE":
      self.sent.append(("DELETE", name))
      self.items["bindings"].remove(had)
      route.fulfill(status=200, json={"result": "deleted"})
      return
    body = route.request.post_data_json
    assert set(body) == {"spec", "mustNotExist", "checked"} and set(body["spec"]) <= {"secret", "workload", "environment", "name", "keys", "variables"}
    self.sent.append((name, body))
    held = self.held.pop(0) if self.held else None
    if held == "abort":
      route.abort()
    elif isinstance(held, tuple):
      route.fulfill(status=held[0], json=held[1])
    elif had and body["mustNotExist"]:
      route.fulfill(status=409, json=refusal(409, "AlreadyExists", f"secrets/bindings/{name} already exists")[1])
    elif taken := self.taken(name, body["spec"]):
      route.fulfill(status=409, json=taken)
    else:
      self.write(name, body["spec"], had)
      made = next(each for each in self.items["bindings"] if each["metadata"]["name"] == name)
      route.abort() if held == "taken" else route.fulfill(status=200, json={"result": "configured" if had else "created", "object": made, "files": [], "variables": sorted(body["spec"].get("variables") or {})})

  def taken(self, name, spec):
    """The API's refusal of a variable another binding of the pair asks for (nereus.workload_bindings.refuse_taken), or None."""
    pair = (spec["workload"], spec["environment"])
    for variable in sorted(spec.get("variables") or {}):
      for each in self.items["bindings"]:
        other = each["spec"]
        if (other.get("workload"), other.get("environment")) == pair and each["metadata"]["name"] != name and variable in (other.get("variables") or {}):
          title, flags = f"{pair[0]}@{pair[1]}/{other['name']}", f"{other['name']} --workload {pair[0]} --environment {pair[1]}"
          return refusal(409, "VariableTaken", f"{pair[0]}@{pair[1]} already reads {variable} from the binding {title}: name another variable, or delete that binding first.\n  nereus secrets binding delete {flags}")[1]
    return None

  def write(self, name, spec, had=None):
    item = copy.deepcopy(had) if had else binding(spec["workload"], spec["environment"], spec["name"], version=None, reason="", message="")
    item["spec"] = spec
    if not had:
      item["status"] = {"environment": spec["environment"]}
    self.items["bindings"] = [each for each in self.items["bindings"] if each["metadata"]["name"] != name] + [item]

  def deliver(self):
    """The Nereid's own step: every Binding is delivered."""
    self.items["bindings"] = [binding(*(each["spec"][key] for key in ("workload", "environment", "name", "secret")), keys=each["spec"].get("keys"), variables=each["spec"].get("variables"),
                                       restarted=RESTARTED if each["spec"].get("variables") else None) for each in self.items["bindings"]]


def opened_at(opened, size, start, lang="en", scheme="light", wait=True, reefs_=("catalog", "secrets"), **api):
  entries = [{"catalog": catalog.ENTRY, "secrets": secrets.ENTRY}[each] for each in reefs_]
  page = opened(size, scheme, api=forms.reefs.api(more=entries))
  stand = Stand(page, **api)
  page.locator(f'#tabs [data-tab="{start.split("/")[1]}"]').wait_for(state="attached")
  page.evaluate("(hash) => { location.hash = hash; }", start)
  if wait:
    page.locator(f"{AT} .nk-split:not([data-loading])").wait_for()
  if lang != "en":
    kinds.rooms.in_portuguese(page)
  return page, stand


def card(page):
  return page.locator(f"{AT} .reef-given")


def option(sheet, title):
  return sheet.locator(".nk-pick-choose", has=sheet.page.locator(".nk-pick-title", has_text=re.compile(f"^{re.escape(title)}$")))


def change(page):
  """Presses the item's Edit, from the bar or from its More."""
  bar = page.locator(f"{AT} .nk-item-bar")
  button = bar.locator('[data-act="give"]')
  button.wait_for(state="attached")
  if button.get_attribute("data-away") is None:
    button.click()
  else:
    bar.locator(".nk-item-more").click()
    page.get_by_role("menuitem", name="Edit", exact=True).click()
  return page.locator(forms.SHEET)


def lines(where):
  return [each.locator(".nk-row-title, .nk-row-line, .nk-state-chip").all_inner_texts() for each in where.locator(".nk-row").all()]


def clean(page, stand):
  """No namespace, no reason code and no value on the screen, in the address or in the console."""
  shown = page.locator("body").inner_text() + page.url + "".join(stand.errors)
  assert not re.search(rf"namespace|nereus-system|NotDeployed|NotOffered|KeyMismatch|uid-|{VALUE}", shown, re.IGNORECASE), shown


# ---- The two journeys.

@pytest.mark.parametrize("size", SIZES)
def test_a_workload_gets_a_secret_from_its_screen_and_reads_the_row(lists_page, size):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, WORKLOAD)
  mine = card(page)
  expect(mine.locator(".nk-card-title")).to_have_text("Secrets0")
  expect(mine.get_by_text("No secret yet.")).to_be_visible()
  forms.shot(page, f"workload-empty-{size[0]}")
  mine.get_by_role("button", name="Add a secret").click()
  sheet = page.locator(forms.SHEET)
  expect(sheet.locator(".nk-sheet-title")).to_have_text("Add a secret to hello")
  expect(sheet.locator(".nk-field-label")).to_have_text(["Workload", "Environment", "Secret", "Keys", "Your code reads"])
  expect(sheet.locator('[name="workload"]')).to_have_value("hello")
  expect(option(sheet, "shop-dev")).to_have_attribute("aria-checked", "true")
  expect(option(sheet, "team-a/smtp")).to_contain_text("2 keys")
  expect(sheet.get_by_role("checkbox")).to_have_count(2)
  expect(sheet.locator(".reef-paths code")).to_have_text(["$SERVICE_BINDING_ROOT/smtp/password", "$SERVICE_BINDING_ROOT/smtp/username"])
  forms.fits(page, expect, sheet)
  sheet.locator(".nk-sheet-body").evaluate("(node) => node.scrollTo(0, 0)")
  forms.shot(page, f"add-{size[0]}")
  kinds.shows(page, expect, sheet, "nereus secrets binding create smtp --workload hello --environment shop-dev --secret team-a/smtp", "kind: SecretBinding", "name: hello.shop-dev.smtp")
  forms.save(sheet)
  expect(page.locator(".nk-outcome-said")).to_contain_text("hello@shop-dev/smtp created")
  expect(sheet).to_have_count(0)
  assert stand.sent == [("hello.shop-dev.smtp", {"spec": {"secret": "team-a/smtp", "workload": "hello", "environment": "shop-dev", "name": "smtp"}, "mustNotExist": True, "checked": True})]
  assert {"verb": "create", "reef": "secrets", "kinds": "bindings"} in stand.asked
  expect(page).to_have_url(re.compile(f"{WORKLOAD}$"))
  expect(mine.locator(".nk-row")).to_contain_text("2 files · not delivered yet")
  stand.deliver()
  expect(mine.locator(".nk-row")).to_contain_text("2 files · version 2", timeout=9000)
  assert lines(mine) == [["smtp", "team-a/smtp · shop-dev", "2 files · version 2", "Ready"]]
  forms.shot(page, f"workload-one-{size[0]}")
  clean(page, stand)
  mine.locator(".nk-row").click()
  expect(page).to_have_url(re.compile("#/secrets/bindings/shop-dev/hello.shop-dev.smtp$"))
  expect(page.locator(f"{AT} .nk-item-title")).to_contain_text("hello@shop-dev/smtp")


@pytest.mark.parametrize("size", SIZES)
def test_a_secret_is_given_to_a_workload_from_its_page_and_reads_the_row(lists_page, size):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, SECRET, bindings=[binding("report")])
  mine = card(page)
  expect(mine.locator(".nk-card-title")).to_have_text("Used by1")
  assert lines(mine) == [["report", "shop-dev · version 2", "Ready"]]
  mine.get_by_role("button", name="Give to a Workload").click()
  sheet = page.locator(forms.SHEET)
  expect(sheet.locator(".nk-sheet-title")).to_have_text("Give smtp to a Workload")
  expect(sheet.locator('[name="secret"]')).to_have_value("team-a/smtp")
  expect(option(sheet, "hello")).to_have_attribute("aria-checked", "true")
  expect(option(sheet, "hello")).to_contain_text("5 Environments")
  expect(option(sheet, "idle")).to_contain_text("Not delivered yet")
  # What cannot be chosen shows and says why; what the person may not list is named nowhere.
  for name, why in (("shop-new", "Still being made"), ("shop-old", "Being deleted"), ("shop-prod", "Cannot receive secrets yet")):
    expect(option(sheet, name)).to_contain_text(why)
    expect(option(sheet, name)).to_have_attribute("aria-disabled", "true")
    option(sheet, name).click(force=True)
    expect(option(sheet, "shop-dev")).to_have_attribute("aria-checked", "true")
  expect(sheet).not_to_contain_text("hidden")
  option(sheet, "shop-dev").focus()
  page.keyboard.press("ArrowDown")
  expect(option(sheet, "shop-test")).to_be_focused()
  expect(option(sheet, "shop-test")).to_have_attribute("aria-checked", "true")
  sheet.get_by_role("checkbox", name="username").click()
  expect(sheet.locator(".reef-paths code")).to_have_text(["$SERVICE_BINDING_ROOT/smtp/password"])
  forms.fits(page, expect, sheet)
  sheet.locator(".nk-sheet-body").evaluate("(node) => node.scrollTo(0, 0)")
  forms.shot(page, f"give-{size[0]}")
  forms.save(sheet)
  expect(sheet).to_have_count(0)
  assert stand.sent[0][1]["spec"] == {"secret": "team-a/smtp", "workload": "hello", "environment": "shop-test", "name": "smtp", "keys": {"password": "password"}}
  stand.deliver()
  expect(mine.locator(".nk-row").first).to_contain_text("version 2", timeout=9000)
  assert lines(mine) == [["hello", "shop-test · version 2", "Ready"], ["report", "shop-dev · version 2", "Ready"]]
  forms.shot(page, f"used-by-{size[0]}")
  clean(page, stand)


@pytest.mark.parametrize("start, opener", [(WORKLOAD, "Add a secret"), (SECRET, "Give to a Workload")])
def test_the_sheet_holds_together_on_a_phone_and_keeps_its_actions_over_the_keyboard(lists_page, start, opener):
  opened, expect = lists_page
  page, _ = opened_at(opened, PHONE, start)
  card(page).get_by_role("button", name=opener).click()
  sheet = page.locator(forms.SHEET)
  expect(sheet).to_be_visible()
  expect(option(sheet, "shop-dev")).to_be_visible()
  forms.holds_together(page)


# ---- The form's refusals and its unknown ends.

def test_a_workload_delivered_nowhere_and_no_key_ticked_are_said_and_nothing_is_sent(lists_page):
  opened, expect = lists_page
  page, stand = opened_at(opened, PHONE, SECRET)
  card(page).get_by_role("button").click()
  sheet = page.locator(forms.SHEET)
  option(sheet, "idle").click()
  expect(sheet).to_contain_text("It is not delivered to an Environment yet.")
  for name in ("password", "username"):
    sheet.get_by_role("checkbox", name=name).click()
  forms.save(sheet)
  expect(sheet.locator(".nk-field-error:visible")).to_have_text(["Choose an Environment it is delivered to.", "Tick one key at least."])
  forms.shot(page, "nothing-to-choose")
  assert stand.sent == []


def test_one_there_is_already_and_an_environment_the_api_refuses_are_said(lists_page):
  opened, expect = lists_page
  page, stand = opened_at(opened, PHONE, WORKLOAD, bindings=[binding()], held=[None, refusal(422, "NotOffered", "A secret for a Workload is not offered yet in environment shop-test.")])
  card(page).get_by_role("button").click()
  sheet = page.locator(forms.SHEET)
  expect(option(sheet, "team-a/smtp")).to_have_attribute("aria-checked", "true")
  forms.save(sheet)
  expect(sheet.locator(".reef-form-refusal")).to_have_text("hello already has smtp in shop-dev.")
  option(sheet, "shop-test").click()
  forms.save(sheet)
  expect(sheet.locator(".nk-field-error:visible")).to_have_text("shop-test: Cannot receive secrets yet.")
  assert len(stand.sent) == 2


@pytest.mark.parametrize("held, sent", [("taken", 1), ("abort", 2)])
def test_a_create_with_no_answer_is_told_and_never_sent_twice(lists_page, held, sent):
  opened, expect = lists_page
  page, stand = opened_at(opened, PHONE, WORKLOAD, held=[held])
  card(page).get_by_role("button").click()
  sheet = page.locator(forms.SHEET)
  expect(option(sheet, "team-a/smtp")).to_have_attribute("aria-checked", "true")
  forms.save(sheet)
  found = forms.red(expect, sheet, re.compile("hello@shop-dev/smtp may not have been created"))
  found.locator('[data-act="form"]').click()
  if held == "abort":
    expect(sheet.locator(".reef-form-refusal")).to_contain_text("hello@shop-dev/smtp does not exist yet.")
    forms.save(sheet)
  expect(sheet).to_have_count(0)
  expect(card(page).locator(".nk-row")).to_have_count(1)
  assert len(stand.sent) == sent


def test_a_secret_whose_name_is_no_folder_s_is_shown_and_not_given(lists_page):
  opened, expect = lists_page
  page, stand = opened_at(opened, PHONE, WORKLOAD)
  card(page).get_by_role("button").click()
  sheet = page.locator(forms.SHEET)
  one = option(sheet, "default/old.webhook")
  expect(one).to_contain_text("Its name cannot be a folder.")
  expect(one).to_have_attribute("aria-disabled", "true")
  one.click(force=True)
  expect(option(sheet, "team-a/smtp")).to_have_attribute("aria-checked", "true")
  forms.shot(page, "no-folder")
  sheet.locator('[data-act="cancel"]').click()
  page.evaluate("() => { location.hash = '#/secrets/secrets/default.old.webhook'; }")
  expect(page.locator(f"{AT} .nk-item-title")).to_contain_text("default/old.webhook")
  expect(card(page)).to_contain_text("No Workload uses it yet.")
  page.locator(f'{AT}[data-can-delete="known"]').wait_for()
  expect(card(page).get_by_role("button")).to_have_count(0)
  # The same page of one that can be given has it.
  page.evaluate("() => { location.hash = '#/secrets/secrets/team-a.smtp'; }")
  expect(card(page).get_by_role("button", name="Give to a Workload")).to_be_visible()
  clean(page, stand)


# ---- The cards while a list is not there.

def test_a_list_refused_draws_no_card_and_names_nothing(lists_page):
  opened, expect = lists_page
  page, stand = opened_at(opened, PHONE, WORKLOAD, lists={"bindings": FORBIDDEN}, bindings=[binding()])
  expect(page.locator(f"{AT} .nk-item-title")).to_contain_text("hello")
  expect(card(page)).to_have_count(0)
  expect(page.locator(AT)).not_to_contain_text("smtp")


def test_with_no_secrets_reef_a_workload_has_no_card(lists_page):
  opened, expect = lists_page
  page, _ = opened_at(opened, PHONE, WORKLOAD, reefs_=("catalog",))
  expect(page.locator(f"{AT} .nk-item-title")).to_contain_text("hello")
  expect(card(page)).to_have_count(0)


@pytest.mark.parametrize("held, words", [("wait", "Reading…"), (BROKEN, "It could not be read.")])
def test_a_list_on_its_way_or_not_read_is_said_with_no_button(lists_page, held, words):
  opened, expect = lists_page
  page, _ = opened_at(opened, PHONE, WORKLOAD, lists={"bindings": held})
  expect(card(page).get_by_role("status")).to_have_text(words)
  expect(card(page).get_by_role("button")).to_have_count(0)
  forms.shot(page, f"card-{'waiting' if held == 'wait' else 'failed'}")


def test_who_may_not_create_reads_the_rows_and_has_no_button(lists_page):
  opened, expect = lists_page
  page, stand = opened_at(opened, PHONE, WORKLOAD, bindings=[binding(version=None, reason="NotDeployed", message="It waits.")], may=())
  expect(card(page).locator(".nk-row")).to_contain_text("not delivered yet")
  expect(card(page).locator(".nk-state-chip")).to_have_text("Waiting")
  expect(card(page).get_by_role("button")).to_have_count(0)
  # The secrets are not listed: how many files is left out, and no name comes from the refusal.
  page, _ = opened_at(opened, PHONE, WORKLOAD, bindings=[binding()], lists={"secrets": FORBIDDEN})
  expect(card(page).locator(".nk-row-line").last).to_have_text("version 2")


@pytest.mark.parametrize("held, words", [(FORBIDDEN, "You may not see this list"), (BROKEN, "Try again")])
def test_a_choice_whose_list_is_not_read_says_so(lists_page, held, words):
  opened, expect = lists_page
  page, stand = opened_at(opened, PHONE, WORKLOAD, lists={"environments": held})
  card(page).get_by_role("button").click()
  sheet = page.locator(forms.SHEET)
  expect(sheet.locator(".reef-form-status").first).to_contain_text(words)
  expect(sheet).not_to_contain_text("shop-dev")
  if held is BROKEN:
    stand.lists = {}
    sheet.get_by_role("button", name="Try again").click()
    expect(option(sheet, "shop-dev")).to_have_attribute("aria-checked", "true")


# ---- The Bindings' own tab.

@pytest.mark.parametrize("size", SIZES)
def test_a_binding_is_made_from_the_plus_and_its_keys_changed(lists_page, size):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, BINDINGS)
  expect(page.locator(AT)).to_contain_text("A binding gives one secret to one Workload.")
  page.locator("#shell-fab").click()
  sheet = page.locator(forms.SHEET)
  expect(sheet.locator(".nk-sheet-title")).to_have_text("New binding")
  expect(option(sheet, "hello")).to_have_attribute("aria-checked", "true")
  expect(option(sheet, "shop-dev")).to_have_attribute("aria-checked", "true")
  forms.save(sheet)
  expect(page).to_have_url(re.compile("#/secrets/bindings/shop-dev/hello.shop-dev.smtp$"))
  expect(page.locator(AT).get_by_text("Its Nereid is delivering it.")).to_be_visible()
  stand.deliver()
  secrets.read_again(page)
  screen = page.locator(AT)
  expect(screen.locator(".nk-item-title")).to_contain_text("hello@shop-dev/smtp")
  expect(screen.locator(".nk-facts dd")).to_have_text(["hello", "shop-dev", "2"])
  expect(card(page).locator(".nk-card-title")).to_have_text("Your code reads2")
  expect(screen.locator(".nk-about dt")).to_have_text(["Name", "Environment", "Workload", "Secret", "Read as", "Version delivered", "Delivered", "Mandate", "Created"])
  expect(screen.locator(".nk-about dd").nth(4)).to_have_text("2 files")
  expect(screen.locator(".nk-row", has_text="Where it runs")).to_contain_text("shop-dev")
  expect(card(page).locator(".nk-card-foot")).to_have_text("A new value replaces the files.")
  forms.shot(page, f"binding-{size[0]}")
  sheet = change(page)
  expect(sheet.locator(".nk-sheet-title")).to_have_text("Edit hello@shop-dev/smtp")
  expect(sheet.get_by_role("radio")).to_have_count(0)
  expect(sheet.locator('.nk-field:has([name="workload"]) .nk-field-help')).to_have_text("Cannot change: create another.")
  sheet.get_by_role("checkbox", name="username").click()
  forms.fits(page, expect, sheet)
  forms.shot(page, f"edit-{size[0]}")
  forms.save(sheet)
  expect(sheet).to_have_count(0)
  assert stand.sent[-1] == ("hello.shop-dev.smtp", {"spec": {"secret": "team-a/smtp", "workload": "hello", "environment": "shop-dev", "name": "smtp", "keys": {"password": "password"}}, "mustNotExist": False, "checked": True})
  expect(card(page).locator("code")).to_have_text(["$SERVICE_BINDING_ROOT/smtp/password"])
  clean(page, stand)


def test_an_edit_never_writes_over_another_s(lists_page):
  opened, expect = lists_page
  page, stand = opened_at(opened, PHONE, f"{BINDINGS}/shop-dev/hello.shop-dev.smtp", bindings=[binding()])
  sheet = change(page)
  sheet.get_by_role("checkbox", name="username").click()
  stand.items["bindings"][0]["spec"]["keys"] = {"username": "username"}
  forms.save(sheet)
  expect(sheet.locator(".reef-form-refusal")).to_be_visible()
  assert stand.sent == []
  forms.save(sheet)
  expect(sheet).to_have_count(0)
  assert [body["spec"]["keys"] for _, body in stand.sent] == [{"password": "password"}]


def test_a_binding_that_renames_a_file_is_changed_with_the_cli(lists_page):
  opened, expect = lists_page
  page, _ = opened_at(opened, PHONE, f"{BINDINGS}/shop-dev/hello.shop-dev.smtp", bindings=[binding(keys={"pass": "password"})])
  expect(page.locator(f"{AT} .nk-card-foot", has_text="To change it, use nereus secrets binding apply.")).to_be_visible()
  expect(card(page).locator("code")).to_have_text(["$SERVICE_BINDING_ROOT/smtp/pass"])
  expect(page.locator(f'{AT} [data-act="edit"], {AT} [data-act="give"]')).to_have_count(0)


def test_a_binding_of_a_namespace_is_in_the_secret_s_card_and_is_changed_with_the_cli(lists_page):
  opened, expect = lists_page
  page, _ = opened_at(opened, PHONE, SECRET, bindings=[secrets.binding("app", "shop-dev", "team-a/smtp", version="2")])
  assert lines(card(page)) == [["app", "shop-dev · version 2", "Ready"]]
  card(page).locator(".nk-row").click()
  expect(page.locator(f"{AT} .nk-card-foot")).to_have_text("To change it, use nereus secrets binding apply.")
  expect(page.locator(f'{AT} [data-act="give"]')).to_have_count(0)


# ---- Variables (#4612).

def name_of(sheet, key):
  return sheet.locator(f'[name="variable-{key}"]')


def error_at(sheet, key):
  return sheet.locator(f'.reef-variables .nk-field:has([name="variable-{key}"]) .nk-field-error')


def variables_in(expect, sheet, words=ONLY):
  """Opens the names, closed at first."""
  summary = sheet.locator(".reef-variables summary")
  expect(summary).to_have_text(words)
  expect(sheet.locator(".reef-variables[open]")).to_have_count(0)
  summary.click()


@pytest.mark.parametrize("size", SIZES)
def test_a_secret_is_given_as_a_variable_from_a_workload_s_screen_edited_and_read_in_its_row(lists_page, size):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, WORKLOAD, secrets=[*SECRETS, WEBHOOK])
  mine = card(page)
  mine.get_by_role("button", name="Add a secret").click()
  sheet = page.locator(forms.SHEET)
  option(sheet, "team-a/webhook").click()
  expect(sheet.locator(".reef-paths code")).to_have_text(["$SERVICE_BINDING_ROOT/webhook/signing-key"])
  expect(name_of(sheet, "signing-key")).to_be_hidden()
  variables_in(expect, sheet)
  expect(sheet.locator(".reef-variables")).to_contain_text(RESTARTS)
  expect(sheet.get_by_label("Variable for signing-key", exact=True)).to_have_value("WEBHOOK_SIGNING_KEY")
  expect(sheet.locator(".reef-paths code")).to_have_text(["WEBHOOK_SIGNING_KEY"])
  # The other secret has its own names, and the choice of variables stays.
  option(sheet, "team-a/smtp").click()
  expect(sheet.locator(".reef-paths code")).to_have_text(["SMTP_PASSWORD", "SMTP_USERNAME"])
  forms.fits(page, expect, sheet)
  if size[0] < 600:
    page.wait_for_function("() => document.querySelector('.reef-variables summary').getBoundingClientRect().height >= 44")
  sheet.locator(".reef-variables").evaluate("(node) => node.scrollIntoView({ block: 'end' })")
  forms.shot(page, f"add-variables-{size[0]}")
  kinds.shows(page, expect, sheet, "nereus secrets binding create smtp --workload hello --environment shop-dev --secret team-a/smtp --variable SMTP_PASSWORD=password --variable SMTP_USERNAME=username", "variables:", "SMTP_PASSWORD: password")
  forms.save(sheet)
  expect(sheet).to_have_count(0)
  spec = {"secret": "team-a/smtp", "workload": "hello", "environment": "shop-dev", "name": "smtp"}
  assert stand.sent == [("hello.shop-dev.smtp", {"spec": {**spec, "variables": {"SMTP_PASSWORD": "password", "SMTP_USERNAME": "username"}}, "mustNotExist": True, "checked": True})]
  expect(mine.locator(".nk-row")).to_contain_text("2 variables · not delivered yet")
  stand.deliver()
  expect(mine.locator(".nk-row")).to_contain_text("2 variables · version 2", timeout=9000)
  expect(mine.locator(".nk-row-line")).to_have_text(["team-a/smtp · shop-dev", "2 variables · version 2", re.compile("^Last restart: .*Dec.*2026")])
  forms.shot(page, f"workload-variables-{size[0]}")
  mine.locator(".nk-row").click()
  screen = page.locator(AT)
  expect(screen.locator(".nk-item-title")).to_contain_text("hello@shop-dev/smtp")
  expect(card(page).locator("code")).to_have_text(["SMTP_PASSWORD", "SMTP_USERNAME"])
  expect(card(page).locator(".nk-card-foot")).to_have_text(RESTARTS)
  expect(screen.locator(".nk-about dt")).to_have_text(["Name", "Environment", "Workload", "Secret", "Read as", "Version delivered", "Delivered", "Last restart", "Mandate", "Created"])
  expect(screen.locator(".nk-about dd").nth(4)).to_have_text("2 variables")
  forms.shot(page, f"binding-variables-{size[0]}")
  sheet = change(page)
  expect(name_of(sheet, "password")).to_have_value("SMTP_PASSWORD")
  expect(sheet.locator(".reef-variables")).to_have_attribute("open", "")
  name_of(sheet, "password").fill("MAIL_PASSWORD")
  # An emptied name is a file.
  name_of(sheet, "username").fill("")
  expect(sheet.locator(".reef-paths code")).to_have_text(["MAIL_PASSWORD", "$SERVICE_BINDING_ROOT/smtp/username"])
  expect(sheet.locator(".reef-variables > .nk-field-help")).to_have_text(BOTH)
  forms.fits(page, expect, sheet)
  forms.shot(page, f"edit-variables-{size[0]}")
  forms.save(sheet)
  expect(sheet).to_have_count(0)
  assert stand.sent[-1] == ("hello.shop-dev.smtp", {"spec": {**spec, "keys": {"username": "username"}, "variables": {"MAIL_PASSWORD": "password"}}, "mustNotExist": False, "checked": True})
  expect(card(page).locator("code")).to_have_text(["MAIL_PASSWORD", "$SERVICE_BINDING_ROOT/smtp/username"])
  expect(card(page).locator(".nk-card-foot")).to_have_text(BOTH)
  expect(screen.locator(".nk-about dd").nth(4)).to_have_text("1 file, 1 variable")
  clean(page, stand)


def test_an_edit_of_a_binding_the_cli_made_with_both_keeps_what_it_has(lists_page):
  opened, expect = lists_page
  page, stand = opened_at(opened, PHONE, SMTP, bindings=[binding(**MIXED)])
  sheet = change(page)
  expect(name_of(sheet, "password")).to_have_value("SMTP_PASSWORD")
  expect(name_of(sheet, "username")).to_have_value("")
  expect(sheet.locator(".reef-paths code")).to_have_text(["SMTP_PASSWORD", "$SERVICE_BINDING_ROOT/smtp/username"])
  forms.save(sheet)
  expect(sheet).to_have_count(0)
  assert stand.sent == []
  # A key ticked again gets back the name it had.
  sheet = change(page)
  tick = sheet.get_by_role("checkbox", name="password")
  tick.click()
  expect(name_of(sheet, "password")).to_have_count(0)
  tick.click()
  expect(name_of(sheet, "password")).to_have_value("SMTP_PASSWORD")
  # Closed, all of it is files.
  sheet.locator(".reef-variables summary").click()
  expect(sheet.locator(".reef-paths code")).to_have_text(["$SERVICE_BINDING_ROOT/smtp/password", "$SERVICE_BINDING_ROOT/smtp/username"])
  forms.save(sheet)
  expect(sheet).to_have_count(0)
  assert stand.sent[-1][1]["spec"] == {"secret": "team-a/smtp", "workload": "hello", "environment": "shop-dev", "name": "smtp"}


def test_a_key_given_as_a_file_and_as_a_variable_is_changed_with_the_cli(lists_page):
  opened, expect = lists_page
  page, _ = opened_at(opened, PHONE, SMTP, bindings=[binding(keys={"password": "password"}, variables={"SMTP_PASSWORD": "password"})])
  expect(page.locator(f"{AT} .nk-card-foot", has_text="To change it, use nereus secrets binding apply.")).to_be_visible()
  expect(card(page).locator("code")).to_have_text(["$SERVICE_BINDING_ROOT/smtp/password", "SMTP_PASSWORD"])
  expect(page.locator(f'{AT} [data-act="give"]')).to_have_count(0)


def test_a_name_the_api_would_refuse_is_said_at_its_field_before_the_press(lists_page):
  opened, expect = lists_page
  page, stand = opened_at(opened, PHONE, WORKLOAD)
  card(page).get_by_role("button").click()
  sheet = page.locator(forms.SHEET)
  expect(option(sheet, "team-a/smtp")).to_have_attribute("aria-checked", "true")
  variables_in(expect, sheet)
  for name, why in (("1A", "Use letters, digits and '_', no digit first, 128 at most."), ("NEREUS_X", "The platform keeps this name: choose another."), ("SMTP_USERNAME", "Another key has this name: choose another.")):
    name_of(sheet, "password").fill(name)
    expect(error_at(sheet, "password")).to_have_text(why)
    expect(name_of(sheet, "password")).to_have_attribute("aria-invalid", "true")
  forms.shot(page, "variables-refused")
  forms.save(sheet)
  expect(name_of(sheet, "password")).to_be_focused()
  assert stand.sent == []
  name_of(sheet, "password").fill("A")
  expect(sheet.locator(".nk-field-error:visible")).to_have_count(0)


@pytest.mark.parametrize("listed", [True, False])
def test_a_name_another_binding_has_is_refused_at_its_field(lists_page, listed):
  """Said from the list before the press; one the list does not have yet is the API's to refuse, at the same field."""
  opened, expect = lists_page
  other = binding(name="mail", secret="team-a/token", variables={"SMTP_PASSWORD": "value"})
  page, stand = opened_at(opened, PHONE, WORKLOAD, bindings=[other] if listed else [])
  said = "hello already reads SMTP_PASSWORD from mail in shop-dev."
  card(page).get_by_role("button").click()
  sheet = page.locator(forms.SHEET)
  expect(option(sheet, "team-a/smtp")).to_have_attribute("aria-checked", "true")
  variables_in(expect, sheet)
  if listed:
    expect(error_at(sheet, "password")).to_have_text(said)
    # Another Environment has none of that name.
    option(sheet, "shop-test").click()
    expect(error_at(sheet, "password")).to_be_hidden()
    option(sheet, "shop-dev").click()
  else:
    expect(error_at(sheet, "password")).to_be_hidden()
    stand.items["bindings"] = [other]
  forms.save(sheet)
  expect(error_at(sheet, "password")).to_have_text(said)
  expect(name_of(sheet, "password")).to_be_focused()
  expect(sheet.locator(".reef-form-refusal")).to_be_hidden()
  forms.shot(page, f"variables-taken-{listed}")
  name_of(sheet, "password").fill("MAIL_PASSWORD")
  expect(error_at(sheet, "password")).to_be_hidden()
  forms.save(sheet)
  expect(sheet).to_have_count(0)
  assert [sorted(body["spec"]["variables"]) for _, body in stand.sent] == [["SMTP_PASSWORD", "SMTP_USERNAME"], ["MAIL_PASSWORD", "SMTP_USERNAME"]]
  clean(page, stand)


def test_an_edit_never_writes_over_another_s_variable(lists_page):
  opened, expect = lists_page
  page, stand = opened_at(opened, PHONE, SMTP, bindings=[binding(**MIXED)])
  sheet = change(page)
  name_of(sheet, "password").fill("MINE")
  stand.items["bindings"][0]["spec"]["variables"] = {"THEIRS": "password"}
  forms.save(sheet)
  expect(sheet.locator(".reef-form-refusal")).to_be_visible()
  expect(sheet).to_contain_text("Now: username, THEIRS=password")
  expect(name_of(sheet, "password")).to_have_value("MINE")
  assert stand.sent == []
  forms.save(sheet)
  expect(sheet).to_have_count(0)
  assert [body["spec"]["variables"] for _, body in stand.sent] == [{"MINE": "password"}]


def test_an_edit_takes_another_s_variable_when_its_own_change_was_taken_back(lists_page):
  """The name is typed back while the Binding is read: only the other person changed it, so the form takes theirs."""
  opened, expect = lists_page
  page, stand = opened_at(opened, PHONE, SMTP, bindings=[binding(**MIXED)])
  sheet = change(page)
  name_of(sheet, "password").fill("MINE")
  stand.hold = "GET"
  forms.save(sheet)
  stand.reached(page)
  name_of(sheet, "password").fill("SMTP_PASSWORD")
  stand.items["bindings"][0]["spec"]["variables"] = {"THEIRS": "password"}
  stand.let_go()
  expect(sheet.locator(".reef-form-refusal")).to_be_visible()
  expect(name_of(sheet, "password")).to_have_value("THEIRS")
  expect(sheet.locator(".reef-paths code")).to_have_text(["THEIRS", "$SERVICE_BINDING_ROOT/smtp/username"])
  forms.save(sheet)
  expect(sheet).to_have_count(0)
  assert stand.sent == []


def test_a_name_typed_while_it_saves_is_never_taken_for_the_one_sent(lists_page):
  opened, expect = lists_page
  page, stand = opened_at(opened, PHONE, SMTP, bindings=[binding(**MIXED)], held=["taken"])
  sheet = change(page)
  name_of(sheet, "password").fill("SENT")
  stand.hold = "PUT"
  forms.save(sheet)
  stand.reached(page)
  name_of(sheet, "password").fill("LATER")
  stand.let_go()
  forms.red(expect, sheet, re.compile("hello@shop-dev/smtp may not have been saved")).locator('[data-act="form"]').click()
  # What is there is this form's own: nobody else changed it.
  expect(sheet.locator(".reef-form-refusal")).to_have_text("It is not saved yet.")
  expect(name_of(sheet, "password")).to_have_value("LATER")
  forms.save(sheet)
  expect(sheet).to_have_count(0)
  assert [body["spec"]["variables"] for _, body in stand.sent] == [{"SENT": "password"}, {"LATER": "password"}]


def test_a_refusal_of_the_name_sent_is_said_at_its_field_whatever_was_typed_since(lists_page):
  opened, expect = lists_page
  page, stand = opened_at(opened, PHONE, WORKLOAD)
  card(page).get_by_role("button").click()
  sheet = page.locator(forms.SHEET)
  expect(option(sheet, "team-a/smtp")).to_have_attribute("aria-checked", "true")
  variables_in(expect, sheet)
  stand.hold = "PUT"
  forms.save(sheet)
  stand.reached(page)
  name_of(sheet, "password").fill("LATER")
  stand.items["bindings"] = [binding(name="mail", secret="team-a/token", variables={"SMTP_PASSWORD": "value"})]
  stand.let_go()
  expect(error_at(sheet, "password")).to_have_text("hello already reads SMTP_PASSWORD from mail in shop-dev.")
  expect(name_of(sheet, "password")).to_be_focused()
  forms.save(sheet)
  expect(sheet).to_have_count(0)
  assert [sorted(body["spec"]["variables"]) for _, body in stand.sent] == [["SMTP_PASSWORD", "SMTP_USERNAME"], ["LATER", "SMTP_USERNAME"]]


@pytest.mark.parametrize("lang, words, said", [("en", ONLY, "64 variables at most: untick a key or empty a name."), ("pt-BR", "Meu código só lê variáveis de ambiente", "No máximo 64 variáveis: desmarque uma chave ou apague um nome.")])
def test_more_variables_than_the_api_takes_stop_the_press(lists_page, lang, words, said):
  opened, expect = lists_page
  many = secrets.secret("team-a", "many", "2026-12-01T09:30:00Z", [f"key-{each:02}" for each in range(65)], "1", updated="2026-12-20T16:02:00Z")
  page, stand = opened_at(opened, PHONE, WORKLOAD, lang=lang, secrets=[many])
  card(page).get_by_role("button").click()
  sheet = page.locator(forms.SHEET)
  expect(sheet.get_by_role("checkbox")).to_have_count(65)
  variables_in(expect, sheet, words)
  expect(sheet.locator(".nk-field-error:visible")).to_have_text([said])
  forms.save(sheet)
  expect(sheet.locator(".nk-field-error:visible")).to_have_text([said])
  forms.shot(page, f"variables-many-{lang}")
  assert stand.sent == []
  name_of(sheet, "key-64").fill("")
  expect(sheet.locator(".nk-field-error:visible")).to_have_count(0)
  forms.save(sheet)
  expect(sheet).to_have_count(0)
  assert len(stand.sent[0][1]["spec"]["variables"]) == 64 and stand.sent[0][1]["spec"]["keys"] == {"key-64": "key-64"}


def test_two_keys_that_read_alike_open_with_two_names(lists_page):
  opened, expect = lists_page
  alike = secrets.secret("team-a", "db", "2026-12-01T09:30:00Z", ["a-b", "a.b"], "1", updated="2026-12-20T16:02:00Z")
  page, _ = opened_at(opened, PHONE, WORKLOAD, secrets=[alike])
  card(page).get_by_role("button").click()
  sheet = page.locator(forms.SHEET)
  expect(sheet.get_by_role("checkbox")).to_have_count(2)
  variables_in(expect, sheet)
  expect(sheet.locator(".reef-paths code")).to_have_text(["DB_A_B", "DB_A_B_2"])
  expect(sheet.locator(".nk-field-error:visible")).to_have_count(0)


@pytest.mark.parametrize("held, sent", [("taken", 1), ("abort", 2)])
def test_a_variable_with_no_answer_is_looked_for_before_it_is_sent_again(lists_page, held, sent):
  opened, expect = lists_page
  page, stand = opened_at(opened, PHONE, WORKLOAD, held=[held])
  card(page).get_by_role("button").click()
  sheet = page.locator(forms.SHEET)
  expect(option(sheet, "team-a/smtp")).to_have_attribute("aria-checked", "true")
  variables_in(expect, sheet)
  forms.save(sheet)
  found = forms.red(expect, sheet, re.compile("hello@shop-dev/smtp may not have been created"))
  found.locator('[data-act="form"]').click()
  if held == "abort":
    expect(sheet.locator(".reef-form-refusal")).to_contain_text("hello@shop-dev/smtp does not exist yet.")
    forms.save(sheet)
  expect(sheet).to_have_count(0)
  expect(card(page).locator(".nk-row")).to_contain_text("2 variables")
  assert len(stand.sent) == sent


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("size", [PHONE, DESKTOP])
def test_the_variables_in_portuguese(lists_page, size, scheme):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, WORKLOAD, lang="pt-BR", scheme=scheme, bindings=[binding(**MIXED, restarted=RESTARTED)])
  expect(card(page).locator(".nk-row-line")).to_have_text(["team-a/smtp · shop-dev", "1 arquivo, 1 variável · versão 2", re.compile("^Último reinício: .*dez.*2026")])
  forms.shot(page, f"workload-variables-pt-{scheme}-{size[0]}")
  card(page).get_by_role("button", name="Adicionar um segredo").click()
  sheet = page.locator(forms.SHEET)
  option(sheet, "team-a/token").click()
  variables_in(expect, sheet, "Meu código só lê variáveis de ambiente")
  expect(sheet.locator(".reef-variables")).to_contain_text("Um valor novo reinicia o Workload.")
  expect(sheet.get_by_label("Variável para value", exact=True)).to_have_value("TOKEN_VALUE")
  sheet.get_by_label("Variável para value", exact=True).fill("SMTP_PASSWORD")
  expect(sheet.locator(".nk-field-error:visible")).to_have_text(["hello já lê SMTP_PASSWORD de smtp em shop-dev."])
  sheet.locator(".reef-variables").evaluate("(node) => node.scrollIntoView({ block: 'end' })")
  forms.shot(page, f"add-variables-pt-{scheme}-{size[0]}")
  clean(page, stand)


@pytest.mark.parametrize("lang, said", [("en", "hello in shop-dev loses this secret. The secret stays in its vault."), ("pt-BR", "hello em shop-dev perde este segredo. O segredo continua no seu vault.")])
@pytest.mark.parametrize("size", SIZES)
def test_delete_says_who_loses_the_secret_with_its_buttons_in_view(lists_page, size, lang, said):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, f"{BINDINGS}/shop-dev/hello.shop-dev.smtp", bindings=[binding(), binding("report")], lang=lang)
  deletes.press(page)
  box = deletes.dialog_in(page, expect)
  expect(box.locator(".project-delete-text")).to_have_text(said)
  deletes.fits(page, expect, box)
  forms.shot(page, f"delete-{lang}-{size[0]}")
  deletes.confirm(page, "hello@shop-dev/smtp")
  expect(box).to_have_count(0)
  assert stand.sent == [("DELETE", "hello.shop-dev.smtp")]
  expect(deletes.rows(page)).to_have_text(["report@shop-dev/smtp"])


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("size", [PHONE, DESKTOP])
def test_the_screens_in_portuguese(lists_page, size, scheme):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, WORKLOAD, lang="pt-BR", scheme=scheme, bindings=[binding(), binding(name="token", secret="team-a/token", version=None, reason="NotDeployed", message="It waits.")])
  expect(card(page).locator(".nk-card-title")).to_have_text("Segredos2")
  assert lines(card(page)) == [["smtp", "team-a/smtp · shop-dev", "2 arquivos · versão 2", "Pronto"], ["token", "team-a/token · shop-dev", "1 arquivo · ainda não entregue", "Aguardando"]]
  forms.shot(page, f"workload-pt-{scheme}-{size[0]}")
  card(page).get_by_role("button", name="Adicionar um segredo").click()
  sheet = page.locator(forms.SHEET)
  expect(sheet.locator(".nk-sheet-title")).to_have_text("Adicionar um segredo a hello")
  expect(sheet.locator(".nk-field-label")).to_have_text(["Workload", "Ambiente", "Segredo", "Chaves", "Seu código lê"])
  expect(option(sheet, "shop-prod")).to_contain_text("Ainda não recebe segredos")
  forms.shot(page, f"add-pt-{scheme}-{size[0]}")
  clean(page, stand)
