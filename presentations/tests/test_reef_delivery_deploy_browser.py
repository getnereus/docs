"""A Delivery's Deploy in the real portal (#3724, static/reef-deploy.js), on a stand-in API: an image and a Build are deployed from the
+ and from an opened Delivery, what the API's dry run says is confirmed before anything is written, a refusal is said in the API's
words, one an Approval holds says so, a deploy with no answer is not sent twice in silence, and who may not deploy sees no action.
The objects are those of test_reef_delivery_screen_browser.py. At 390 x 844, 412 x 640 and 1440 x 900. NEREUS_SHOTS=<folder> keeps a
picture of each step. Skips when there is no browser."""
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


shown = load("reef_delivery_screen_browser", HERE / "test_reef_delivery_screen_browser.py")
forms = load("reef_screen_form_browser", HERE / "test_reef_screen_form_browser.py")
rooms = load("reef_rooms_screen_browser", HERE / "test_reef_rooms_screen_browser.py")
deletes, reefs, lists_page = shown.deletes, shown.reefs, shown.lists_page
PHONE, DESKTOP, SIZES = shown.PHONE, shown.DESKTOP, shown.SIZES
SCREEN_AT, PULL = shown.SCREEN_AT, shown.PULL
SHOP, BILLING, ORG = rooms.SHOP, rooms.BILLING, rooms.ORG
DIALOG = "dialog.nk-dialog"
IMAGE = "registry.example.com/hello:2.0"
DIGEST = f"sha256:{'5a' * 32}"
BUILT = f"{PULL}/hello@{DIGEST}"
NOW = f"{PULL}/hello:hello-a1b2c3d"
CATALOG = {"name": "catalog", "icon": "category", "screen": {"title": {"en": "Catalog"}, "kinds": [
  {"kind": "workloads", "title": {"en": "Workloads"}, "one": {"en": "workload"}, "command": "catalog workload", "empty": {"en": "A workload."}, "row": [{"en": "{type}"}],
   "fields": [{"id": "type", "path": ".spec.type", "label": {"en": "Type"}}]}]},
  "kinds": {"workloads": {"kind": "Workload", "owner": True, "served": True, "mandates": []}}}
WORKLOADS = [{"kind": "Workload", "metadata": {"name": name}, "spec": {"type": "web-app", "owner": owner}} for name, owner in (("hello", SHOP), ("shop", SHOP), ("reports", BILLING))]
ENVIRONMENTS = [{"kind": "Environment", "metadata": {"name": name, "namespace": "nereus"}, "spec": {}} for name in ("dev", "test")]


def build(name, day, phase="Succeeded", workload="hello"):
  return {"kind": "Build", "metadata": {"name": name, "creationTimestamp": f"2026-12-{day}T10:00:00Z"}, "spec": {"workload": workload, "branch": "main"},
          "status": {"phase": phase, **({"digest": DIGEST} if phase == "Succeeded" else {})}}


BUILDS = [build("hello-old", "01"), build("hello-new", "09"), build("hello-broken", "11", "Failed"), build("shop-one", "12", workload="shop")]
DENIED = ("user-1 may not deploy there: a deploy needs deploy on delivery/deliveries at the Workload's Project and deploy on environment/environments on the Environment.")
OUTSIDE = "workload hello belongs to project/prj-1, and environment test serves project/prj-2: a sub-project is served only when it is listed itself."


def refusal(status, code, message):
  return status, {"error": {"code": code, "message": f"{message} To see what you may do, run:\n  nereus can-i deploy environment/environments/test\nNothing was changed."}}


class Api(shown.Api):
  """Deploys on the stand-in of the delivery's tests. may(question) answers can-i. refused, by dry run or not: what the next deploy
  answers, "abort" for no answer, "taken" for one done with no answer. deploys holds each one sent: (dry run, body)."""

  def __init__(self, page, may):
    super().__init__(page, may)
    self.deploys, self.refused, self.gate = [], {}, None
    self.builds = (200, {"items": BUILDS})
    page.route(re.compile(r"/v1/delivery/deliveries(\?dryRun=true)?$"), self.many)
    page.route("**/v1/build/builds", lambda route: route.fulfill(status=self.builds[0], json=self.builds[1]))

  def can_i(self, route):
    question = route.request.post_data_json
    self.asked.append(question)
    route.fulfill(status=200, json={"allowed": bool(self.may(question))})

  def many(self, route):
    if route.request.method != "POST":
      return self.answer(route)
    dry, body = route.request.url.endswith("?dryRun=true"), route.request.post_data_json
    self.deploys.append((dry, body))
    refused = self.refused.pop(dry, None)
    if refused == "abort":
      return route.abort()
    if refused and refused != "taken":
      return route.fulfill(status=refused[0], json=refused[1])
    workload, environment = body["target"].split("@")
    name = f"{workload}-{environment}"
    found = next((each for each in self.items["deliveries"] if each["metadata"]["name"] == name), None)
    spec = {"workload": workload, "environment": environment, "image": body.get("image") or BUILT, "requestedAt": f"2026-12-24T12:00:{len(self.deploys):02d}Z"}
    said = {"name": name, "exists": found is not None, "spec": spec}
    if dry:
      return route.fulfill(status=200, json={"result": "dryRun", **said, **({"held": {"gate": self.gate, "approvers": "team/ops"}} if self.gate else {})})
    if found is None:
      found = {"kind": "Delivery", "metadata": {"name": name, "uid": f"uid-{name}", "creationTimestamp": spec["requestedAt"], "generation": 0}, "status": {}}
      self.items["deliveries"].append(found)
    found["spec"] = spec
    found["metadata"]["generation"] += 1
    if refused == "taken":
      return route.abort()
    return route.fulfill(status=200, json={"result": "created", **said, "object": found})

  @property
  def written(self):
    return [body for dry, body in self.deploys if not dry]


def red(page, expect, sheet, title, why=None):
  panel = sheet.locator('.nk-outcome[data-kind="failed"]')
  expect(panel.locator(".nk-outcome-title")).to_have_text(title)
  if why:
    expect(panel.locator(".nk-outcome-why")).to_contain_text(why)
  for act in ("again", "form"):
    expect(panel.locator(f'[data-act="{act}"]')).to_be_in_viewport(ratio=1)
  return panel


def everything(question):
  return question["verb"] == "deploy"


def opened_at(opened, size, name="", may=everything, project=SHOP, person=rooms.PERSON):
  page = opened(size, "light", person=person, api={**reefs.api(more=(shown.ENTRY, CATALOG)), "/v1/delivery/deliveries": (200, {"items": shown.DELIVERIES}), "/v1/release/releases": (200, {"items": []}),
    "/v1/catalog/workloads": (200, {"items": WORKLOADS}), "/v1/environment/environments": (200, {"items": ENVIRONMENTS}), **rooms.TENANCY})
  page.locator('#tabs [data-tab="delivery"]').wait_for(state="attached")
  stand = Api(page, may)
  page.evaluate("(hash) => { location.hash = hash; }", "#/delivery/deliveries")
  page.locator(f"{SCREEN_AT} .nk-split:not([data-loading])").wait_for()
  if project:
    rooms.choose(page, project)
  if name:
    page.evaluate("(hash) => { location.hash = hash; }", f"#/delivery/deliveries/{name}")
  page.locator(f'{SCREEN_AT}[data-can-delete="known"]').wait_for()
  return page, stand


def asked_on_the_environment(page, stand, name="dev"):
  """Waits for the item's last question: it is asked once the Workloads are read, after the list's own."""
  question = {"verb": "deploy", "reef": "environment", "kinds": "environments", "name": name}
  for _ in range(50):
    if question in stand.asked:
      break
    page.wait_for_timeout(100)
  assert question in stand.asked
  page.locator(f'{SCREEN_AT}[data-can-delete="known"]').wait_for()


def press(page):
  """An opened Delivery's Deploy, from the bar or from its More."""
  bar = page.locator(f"{SCREEN_AT} .nk-item-bar")
  button = bar.locator('[data-act="deploy"]')
  button.wait_for(state="attached")
  if button.get_attribute("data-away") is None:
    button.click()
  else:
    bar.locator(".nk-item-more").click()
    page.locator('.nk-menu [role="menuitem"]', has_text=re.compile("^(Deploy|Fazer deploy)$")).click()
  return page.locator(forms.SHEET)


def choose(sheet, value):
  sheet.locator(f'[role="radio"][data-value="{value}"]').click()


def fresh(page, workload="hello", environment="test"):
  sheet = forms.create(page)
  choose(sheet, workload)
  choose(sheet, environment)
  # Its Builds are read.
  sheet.locator('[role="radio"][data-value="image"]').wait_for()
  return sheet


def confirm(page):
  page.locator(DIALOG).locator('[data-act="ok"]').click()


def lines(page):
  return page.locator(f"{DIALOG} .nk-dialog-text")


WORDS = {
  "en": {"title": "New delivery", "labels": ["Workload", "Environment", "What to run", "Image"], "ask": "Deploy hello-test?", "will": f"It will run {IMAGE}.", "creates": "It creates hello-test in test.", "done": "Deploy of hello-test requested"},
  "pt-BR": {"title": "Criar delivery", "labels": ["Workload", "Ambiente", "O que rodar", "Imagem"], "ask": "Fazer deploy de hello-test?", "will": f"Vai rodar {IMAGE}.", "creates": "Isto cria hello-test em test.", "done": "Deploy pedido: hello-test"},
}


@pytest.mark.parametrize("lang", sorted(WORDS))
@pytest.mark.parametrize("size", SIZES)
def test_a_person_deploys_an_image_from_the_plus(lists_page, size, lang):
  opened, expect = lists_page
  page, stand = opened_at(opened, size)
  if lang != "en":
    rooms.in_portuguese(page)
  words = WORDS[lang]
  # Asked at the bar's Project, before the + is drawn.
  assert {"verb": "deploy", "reef": "delivery", "kinds": "deliveries", "owner": SHOP} in stand.asked
  sheet = fresh(page)
  expect(sheet.locator(".nk-sheet-title")).to_have_text(words["title"])
  # The newest Build of the Workload is chosen, and only what was built is offered.
  picks = sheet.locator('[role="radio"][data-value^="build/"]')
  expect(picks.locator(".nk-pick-title")).to_have_text(["build/hello-new", "build/hello-old"])
  expect(picks.first).to_have_attribute("aria-checked", "true")
  expect(sheet.locator('[name="image"]')).to_have_count(0)
  choose(sheet, "image")
  expect(sheet.locator(".nk-field-label")).to_have_text(words["labels"])
  sheet.locator('[name="image"]').fill(IMAGE)
  forms.fits(page, expect, sheet)
  expect(sheet).not_to_contain_text(re.compile("namespace|prj-", re.IGNORECASE), use_inner_text=True)
  deletes.shot(page, f"deploy-{lang}", size)
  sheet.locator('[data-act="cli"]').click()
  expect(page.locator(".nk-cli pre")).to_have_text(re.compile(rf"nereus workload deploy hello@test \\\s*--image {re.escape(IMAGE)}"))
  page.keyboard.press("Escape")
  forms.save(sheet)
  expect(page.locator(".nk-dialog-title")).to_have_text(words["ask"])
  expect(lines(page)).to_have_text([words["creates"], words["will"]])
  assert stand.deploys == [(True, {"target": "hello@test", "image": IMAGE})]
  expect(page.locator(f'{DIALOG} [data-act="ok"]')).to_be_in_viewport(ratio=1)
  page.wait_for_function("() => document.documentElement.scrollWidth <= innerWidth")
  deletes.shot(page, f"deploy-confirm-{lang}", size)
  confirm(page)
  expect(sheet).to_have_count(0)
  assert stand.written == [{"target": "hello@test", "image": IMAGE}]
  expect(page.locator(".nk-outcome-said")).to_have_text(words["done"])
  # It opens, and the list has it.
  expect(page.locator(f"{SCREEN_AT} .nk-item-title")).to_contain_text("hello-test")
  expect(page.locator(f'{SCREEN_AT} .nk-pane-row[data-id="hello-test"]')).to_have_count(1)
  deletes.shot(page, f"deployed-{lang}", size)


@pytest.mark.parametrize("size", SIZES)
def test_a_person_deploys_a_build_over_what_runs(lists_page, size):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, "hello-dev")
  asked_on_the_environment(page, stand)
  sheet = press(page)
  expect(sheet.locator(".nk-sheet-title")).to_have_text("Deploy hello-dev")
  expect(sheet.locator('[name="workload"]')).to_have_attribute("readonly", "")
  expect(sheet.locator('[name="environment"]')).to_have_value("dev")
  expect(sheet.locator('[role="radio"][data-value="build/hello-new"]')).to_have_attribute("aria-checked", "true")
  choose(sheet, "build/hello-old")
  sheet.locator('[data-act="cli"]').click()
  expect(page.locator(".nk-cli pre")).to_have_text(re.compile(r"nereus workload deploy hello@dev \\\s*--build hello-old"))
  page.keyboard.press("Escape")
  forms.save(sheet)
  expect(lines(page)).to_have_text([f"It runs {NOW} now.", f"It will run {BUILT}."])
  # A digest breaks: the end of what will run is read.
  page.wait_for_function("(at) => [...document.querySelectorAll(at)].every((each) => each.scrollWidth <= each.clientWidth)", arg=f"{DIALOG} .nk-dialog-text")
  deletes.shot(page, "deploy-over", size)
  # Cancel writes nothing, and the sheet stays.
  page.locator(DIALOG).locator('[data-act="cancel"]').click()
  expect(sheet).to_have_count(1)
  assert stand.written == []
  forms.save(sheet)
  confirm(page)
  expect(sheet).to_have_count(0)
  assert stand.written == [{"target": "hello@dev", "build": "hello-old"}]
  expect(page.locator(f"{SCREEN_AT} .nk-item-title")).to_contain_text("hello-dev")
  expect(page.locator(f"{SCREEN_AT} .nk-about")).to_contain_text(BUILT)
  # Its Nereid has not looked at it yet, so it is read again until it has.
  expect(page.locator(f'{SCREEN_AT} .nk-pane-row[data-id="hello-dev"] .nk-state-chip')).to_have_text("Pending")
  found = stand.named("deliveries", "hello-dev")
  found["status"]["observedGeneration"] = found["metadata"]["generation"]
  expect(page.locator(f'{SCREEN_AT} .nk-pane-row[data-id="hello-dev"] .nk-state-chip')).to_have_text("Ready", timeout=8000)


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("dry", [True, False])
@pytest.mark.parametrize("answer, words", [(refusal(403, "Forbidden", DENIED), DENIED), (refusal(422, "OutsideReach", OUTSIDE), OUTSIDE)])
def test_a_refusal_is_said_in_the_api_s_words_and_keeps_the_sheet(lists_page, size, dry, answer, words):
  opened, expect = lists_page
  page, stand = opened_at(opened, size)
  stand.refused[dry] = answer
  sheet = fresh(page)
  forms.save(sheet)
  if not dry:
    confirm(page)
  red(page, expect, sheet, "Deploy of hello was not requested" if dry else "Deploy of hello-test was not requested", words)
  deletes.shot(page, f"deploy-refused-{answer[0]}-{dry}", size)
  sheet.locator('.nk-outcome [data-act="form"]').click()
  expect(sheet.locator(".nk-outcome")).to_have_count(0)
  expect(page.locator(DIALOG)).to_have_count(0)
  expect(sheet.locator('[role="radio"][data-value="test"]')).to_have_attribute("aria-checked", "true")
  assert len(stand.written) == (0 if dry else 1)
  assert not any(each["metadata"]["name"] == "hello-test" for each in stand.items["deliveries"])


def test_a_refused_image_is_said_at_its_box_and_an_empty_one_is_not_sent(lists_page):
  opened, expect = lists_page
  page, stand = opened_at(opened, PHONE)
  sheet = forms.create(page)
  forms.save(sheet)
  expect(sheet.locator(".nk-field-error:visible")).to_have_text(["Workload is required.", "Environment is required."])
  choose(sheet, "hello")
  choose(sheet, "test")
  choose(sheet, "image")
  forms.save(sheet)
  expect(forms.error_of(sheet, "image")).to_have_text("Image is required.")
  assert stand.deploys == []
  sheet.locator('[name="image"]').fill("hello")
  stand.refused[True] = (400, {"error": {"code": "Invalid", "message": "--image takes an image with a tag or a digest, as registry.example.com/hello:a1b2c3d, not 'hello'"}})
  forms.save(sheet)
  expect(forms.error_of(sheet, "image")).to_have_text("Image takes an image with a tag or a digest, as registry.example.com/hello:a1b2c3d, not 'hello'")
  assert stand.written == []


def test_a_refused_image_is_said_in_portuguese_at_its_box(lists_page):
  opened, expect = lists_page
  page, stand = opened_at(opened, PHONE)
  rooms.in_portuguese(page)
  sheet = fresh(page)
  choose(sheet, "image")
  sheet.locator('[name="image"]').fill("a b")
  stand.refused[True] = (400, {"error": {"code": "Invalid", "message": "--image takes an image with a tag or a digest, as registry.example.com/hello:a1b2c3d, not 'a b'"}})
  forms.save(sheet)
  expect(forms.error_of(sheet, "image")).to_have_text("Este campo leva uma imagem com uma tag ou um digest.")
  assert stand.written == []


def test_a_long_image_is_confirmed_with_its_digest(lists_page):
  opened, expect = lists_page
  page, stand = opened_at(opened, PHONE)
  sheet = fresh(page)
  choose(sheet, "image")
  image = f"registry.example.com/{'/'.join(['deep' * 10] * 9)}/hello:2.0@{DIGEST}"
  assert 440 < len(image) <= 512
  sheet.locator('[name="image"]').fill(image)
  forms.save(sheet)
  expect(lines(page).last).to_have_text(re.compile(rf"^It will run registry\.example\.com/.*….*/hello:2\.0@{DIGEST}\.$"))
  deletes.shot(page, "deploy-long", PHONE)
  confirm(page)
  expect(sheet).to_have_count(0)
  assert stand.written == [{"target": "hello@test", "image": image}]


@pytest.mark.parametrize("may, plus", [(everything, 1), (lambda question: question["verb"] == "deploy" and "owner" in question, 0)], ids=["administrator", "deployer of a Project"])
def test_with_no_place_in_the_bar_the_plus_is_who_may_deploy_anywhere_s(lists_page, may, plus):
  opened, expect = lists_page
  page, stand = opened_at(opened, PHONE, may=may, project=None, person=reefs.navigation.ANA)
  expect(page.locator(".nk-fab:visible")).to_have_count(plus)
  assert {"verb": "deploy", "reef": "delivery", "kinds": "deliveries"} in stand.asked
  if plus:
    forms.save(fresh(page))
    confirm(page)
    expect(page.locator(f"{SCREEN_AT} .nk-item-title")).to_contain_text("hello-test")


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("by", ["answer", "object"])
def test_a_deploy_an_approval_holds_says_so_before_and_after(lists_page, size, by):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, "hello-dev")
  # The object as the API holds one (api/holds.py), or what a held create's dry run answers (api/server.py, held_act).
  stand.named("deliveries", "hello-dev")["metadata"]["annotations"] = {"authorization.getnereus.dev/approval": "hello-dev-1"}
  if by == "answer":
    stand.gate = "deploys"
  sheet = press(page)
  expect(sheet.locator('[role="radio"][data-value="build/hello-new"]')).to_have_attribute("aria-checked", "true")
  forms.save(sheet)
  expect(lines(page).last).to_have_text("Nothing runs until its Approval.")
  deletes.shot(page, "deploy-held", size)
  confirm(page)
  expect(page.locator(".nk-snack")).to_contain_text("hello-dev waits for its Approval")
  assert len(stand.written) == 1


@pytest.mark.parametrize("happened", ["taken", "abort"])
def test_a_deploy_with_no_answer_is_not_sent_again_in_silence(lists_page, happened):
  opened, expect = lists_page
  page, stand = opened_at(opened, PHONE)
  stand.refused[False] = happened
  sheet = fresh(page)
  forms.save(sheet)
  confirm(page)
  panel = red(page, expect, sheet, "Deploy of hello-test may not have been requested")
  assert len(stand.written) == 1
  panel.locator('[data-act="again"]').click()
  if happened == "taken":
    expect(sheet).to_have_count(0)
    expect(page.locator(".nk-outcome-said")).to_have_text("Deploy of hello-test requested")
    assert len(stand.written) == 1
    return
  expect(lines(page).last).to_have_text("The last try had no answer: this may deploy it twice.")
  deletes.shot(page, "deploy-doubt", PHONE)
  confirm(page)
  expect(sheet).to_have_count(0)
  assert len(stand.written) == 2


def test_the_same_image_deployed_again_with_no_answer_is_told_from_the_one_before(lists_page):
  """The Delivery has the image already: only when it was asked says whether the lost deploy was done."""
  opened, expect = lists_page
  page, stand = opened_at(opened, DESKTOP, "hello-dev")
  sheet = press(page)
  choose(sheet, "image")
  expect(sheet.locator('[name="image"]')).to_have_value(NOW)
  stand.refused[False] = "abort"
  forms.save(sheet)
  expect(lines(page)).to_have_text(["It has this image already: its tag is read again.", f"It will run {NOW}."])
  confirm(page)
  red(page, expect, sheet, "Deploy of hello-dev may not have been requested").locator('[data-act="form"]').click()
  expect(sheet.locator(".reef-form-refusal")).to_have_text("It was not requested yet.")
  forms.save(sheet)
  expect(lines(page).last).to_have_text("The last try had no answer: this may deploy it twice.")


def test_a_lost_deploy_that_landed_is_no_green_for_the_next_one(lists_page):
  """Another image was chosen since: going back says that the first was deployed, and that this one was not."""
  opened, expect = lists_page
  page, stand = opened_at(opened, DESKTOP)
  stand.refused[False] = "abort"
  sheet = fresh(page)
  forms.save(sheet)
  confirm(page)
  panel = red(page, expect, sheet, "Deploy of hello-test may not have been requested")
  panel.locator('[data-act="form"]').click()
  expect(sheet.locator(".reef-form-refusal")).to_have_text("It was not requested yet.")
  # It lands late, and the next image is refused before it is sent.
  first = stand.written[-1]
  stand.items["deliveries"].append({"kind": "Delivery", "metadata": {"name": "hello-test", "uid": "uid-hello-test", "creationTimestamp": "2026-12-24T12:00:00Z", "generation": 1},
    "spec": {"workload": "hello", "environment": "test", "image": first.get("image") or BUILT, "requestedAt": "2026-12-24T12:00:09Z"}, "status": {}})
  choose(sheet, "image")
  sheet.locator('[name="image"]').fill("registry.example.com/hello:3.0")
  stand.refused[True] = refusal(403, "Forbidden", DENIED)
  forms.save(sheet)
  red(page, expect, sheet, "Deploy of hello was not requested").locator('[data-act="form"]').click()
  expect(sheet.locator(".nk-outcome")).to_have_count(0)
  expect(sheet).to_be_visible()
  expect(sheet.locator(".reef-form-refusal")).to_have_text("The deploy before this one was requested; this one was not.")
  expect(sheet.locator('[name="image"]')).to_have_value("registry.example.com/hello:3.0")
  assert len(stand.written) == 1


@pytest.mark.parametrize("size", SIZES)
def test_a_deploy_of_somebody_else_after_a_lost_answer_is_shown_before_another_is_sent(lists_page, size):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, "hello-dev")
  sheet = press(page)
  expect(sheet.locator('[role="radio"][data-value="build/hello-new"]')).to_have_attribute("aria-checked", "true")
  stand.refused[False] = (503, {"error": {"code": "Unavailable", "message": "try again"}})
  forms.save(sheet)
  confirm(page)
  panel = red(page, expect, sheet, "Deploy of hello-dev may not have been requested")
  stand.named("deliveries", "hello-dev")["spec"]["image"] = f"{PULL}/hello:other"
  panel.locator('[data-act="again"]').click()
  expect(lines(page).first).to_have_text(f"It runs {PULL}/hello:other now.")
  page.locator(f'{DIALOG} [data-act="cancel"]').click()
  expect(sheet.locator(".nk-outcome")).to_have_count(0)
  expect(sheet).to_be_visible()
  assert len(stand.written) == 1


def test_try_again_after_a_refusal_asks_no_second_time_for_what_was_agreed(lists_page):
  opened, expect = lists_page
  page, stand = opened_at(opened, DESKTOP)
  stand.refused[False] = refusal(403, "Forbidden", DENIED)
  sheet = fresh(page)
  forms.save(sheet)
  confirm(page)
  red(page, expect, sheet, "Deploy of hello-test was not requested").locator('[data-act="again"]').click()
  expect(sheet).to_have_count(0)
  expect(page.locator(".nk-outcome-said")).to_have_text("Deploy of hello-test requested")
  expect(page.locator(".nk-snack")).to_have_count(0)
  assert len(stand.written) == 2


def test_a_delivery_changed_under_the_confirmation_gets_no_deploy(lists_page):
  opened, expect = lists_page
  page, stand = opened_at(opened, DESKTOP, "hello-dev")
  sheet = press(page)
  expect(sheet.locator('[role="radio"][data-value="build/hello-new"]')).to_have_attribute("aria-checked", "true")
  forms.save(sheet)
  expect(lines(page).first).to_be_visible()
  stand.named("deliveries", "hello-dev")["spec"]["image"] = f"{PULL}/hello:other"
  confirm(page)
  expect(sheet.locator(".reef-form-refusal")).to_have_text("It changed meanwhile: deploy again to see how.")
  assert stand.written == []
  forms.save(sheet)
  expect(lines(page).first).to_have_text(f"It runs {PULL}/hello:other now.")


def test_builds_that_may_not_be_read_leave_an_image(lists_page):
  opened, expect = lists_page
  page, stand = opened_at(opened, PHONE)
  stand.builds = (403, {})
  sheet = fresh(page)
  expect(sheet.locator('[role="radio"][data-value="image"]')).to_have_attribute("aria-checked", "true")
  expect(sheet.locator('[name="image"]')).to_be_visible()
  expect(sheet.locator(".reef-form-status:visible")).to_have_text("You may not see this list: ask an administrator.")


# Each right alone, and none: what the API asks for is both.
@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("may", [
  lambda question: False,
  lambda question: question["verb"] != "deploy",
  lambda question: question["verb"] == "deploy" and question["reef"] == "environment",
  lambda question: question["verb"] == "deploy" and question.get("owner") == BILLING,
], ids=["nothing", "all but deploy", "the Environment alone", "another Project"])
def test_there_is_no_deploy_without_the_right(lists_page, size, may):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, may=may)
  expect(page.locator(".nk-fab:visible")).to_have_count(0)
  page.evaluate("(hash) => { location.hash = hash; }", "#/delivery/deliveries/hello-dev")
  expect(page.locator(f"{SCREEN_AT} .nk-item-title")).to_contain_text("hello-dev")
  asked_on_the_environment(page, stand)
  expect(page.locator(f'{SCREEN_AT} .nk-item-bar [data-act="deploy"]')).to_have_count(0)
  assert stand.deploys == []


def test_the_right_on_the_deliveries_alone_draws_the_plus_and_no_deploy_on_an_item(lists_page):
  """The + knows no Environment yet: the API's dry run says no to the one chosen."""
  opened, expect = lists_page
  page, stand = opened_at(opened, DESKTOP, "hello-dev", may=lambda question: question["verb"] == "deploy" and question["reef"] == "delivery")
  asked_on_the_environment(page, stand)
  expect(page.locator("#shell-fab")).to_be_visible()
  expect(page.locator(f'{SCREEN_AT} .nk-item-bar [data-act="deploy"]')).to_have_count(0)


@pytest.mark.parametrize("where, drawn", [
  # On the Environment itself; on the instance alone, as for one that is gone; and nowhere.
  ("dev", 1), (None, 1), ("other", 0),
])
def test_logs_and_delete_are_asked_at_the_workload_s_owner_and_on_the_environment(lists_page, where, drawn):
  opened, expect = lists_page

  def may(question):
    if question["reef"] == "environment":
      return question.get("name") == where
    return question["verb"] in ("logs", "delete") and question.get("owner") == SHOP

  page, stand = opened_at(opened, DESKTOP, "hello-dev", may=may)
  asked_on_the_environment(page, stand)
  bar = page.locator(f"{SCREEN_AT} .nk-item-bar")
  page.locator(f'{SCREEN_AT}[data-can-delete="known"]').wait_for()
  for act in ("logs", "delete"):
    expect(bar.locator(f'[data-act="{act}"]')).to_have_count(drawn)
    assert {"verb": act, "reef": "delivery", "kinds": "deliveries", "owner": SHOP} in stand.asked
    assert {"verb": act, "reef": "delivery", "kinds": "deliveries"} not in stand.asked


def test_the_right_at_another_project_draws_no_logs_and_no_delete(lists_page):
  opened, expect = lists_page
  page, stand = opened_at(opened, DESKTOP, "hello-dev", may=lambda question: question["reef"] == "environment" or question.get("owner") == BILLING)
  asked_on_the_environment(page, stand)
  page.locator(f'{SCREEN_AT}[data-can-delete="known"]').wait_for()
  expect(page.locator(f'{SCREEN_AT} .nk-item-bar [data-act="logs"], {SCREEN_AT} .nk-item-bar [data-act="delete"]')).to_have_count(0)
