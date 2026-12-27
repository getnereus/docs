"""A Build started and a Trigger made from the + in the real portal (#3724, #3727), by the forms this repository ships
(reefs/build/screen.yaml), in both languages: the Workload is chosen from its list, a Build takes a branch, a commit or neither, and
with no name typed the API makes one, which then opens. Neither shows an owner, which the API writes, nor is ever edited. What a form
does for any Reef is held by test_reef_screen_form_browser.py. At 390 x 844, 412 x 640 and 1440 x 900. NEREUS_SHOTS=<folder> keeps a
picture of each form. Skips when there is no browser."""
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
build = load("reef_build_screen_browser", HERE / "test_reef_build_screen_browser.py")
build.ITEMS = {"builds": build.BUILDS, "triggers": build.TRIGGERS}
# What GET /v1/screens says of the forms, from the CRDs, and that the API names a Build: held by cli/tests/test_reef_screen.py.
build.ENTRY["kinds"]["builds"]["nameless"] = True
for each in ("builds", "triggers"):
  build.ENTRY["kinds"][each]["createAt"] = ".spec.workload"
WORKLOADS = [{"metadata": {"name": name}, "spec": {"owner": build.SHOP}} for name in ("shop", "hello", "reports")]
TEXT, ASKED = {"type": "string", "required": False}, {"type": "string", "required": True}
JOINED = {"builds": {"workload": ASKED, "branch": TEXT, "commit": TEXT}, "triggers": {"workload": ASKED}}
forms, SAID, SCREEN_AT, SHOP = kinds.forms, kinds.SAID, kinds.SCREEN_AT, build.SHOP
lists_page = forms.lists_page
PHONE, SIZES = forms.PHONE, forms.SIZES
COMMIT = "77aa88b" + "0" * 33
OTHER = "99cc00d" + "1" * 33
WORDS = {
  "en": {"nameless": "Empty, the platform makes one.", "branch": "It builds the branch's last commit.", "commit": "All 40 digits; with no branch either, the last one read."},
  "pt-BR": {"nameless": "Vazio, a plataforma cria um.", "branch": "Ele faz o build do último commit do branch.", "commit": "Os 40 dígitos; sem branch também, o último lido."},
}
UNREACHED = "The API could not be reached: check the connection."


def opened_at(opened, size, start="builds", lang="en", **api):
  """gives: the Workload's owner and the commit it was last read at, which the API writes."""
  page, stand = kinds.opened_at(opened, size, build, start, JOINED, lang=lang, gives={"owner": SHOP, "commit": COMMIT}, products=WORKLOADS, of="catalog/workloads", **api)
  page.route("**/v1/catalog/workloads", lambda route: route.fulfill(status=200, json={"items": WORKLOADS}))
  return page, stand


def choose(sheet, workload):
  sheet.get_by_role("radiogroup", name="Workload").locator(f'[data-value="{workload}"]').click()


@pytest.mark.parametrize("lang", kinds.LANGS)
@pytest.mark.parametrize("size", SIZES)
def test_a_build_of_a_branch_starts_with_no_name_and_opens(lists_page, size, lang):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, lang=lang)
  assert stand.listed == ["build/builds"] and "create" not in {each["verb"] for each in stand.asked}
  sheet, said, words = forms.create(page), SAID[lang], WORDS[lang]
  expect(sheet.locator(".nk-sheet-title")).to_have_text(said["new"].format("build"))
  expect(sheet.locator(".nk-field-label")).to_have_text([said["name"], "Workload", "Branch", "Commit"])
  expect(sheet.locator(".nk-field-help")).to_have_text([words["nameless"], words["branch"], words["commit"]])
  expect(sheet.locator(".nk-field[data-required] .nk-field-label")).to_have_text(["Workload"])
  expect(sheet.get_by_role("radio")).to_have_text(["hello", "reports", "shop"])
  forms.fits(page, expect, sheet)
  choose(sheet, "hello")
  sheet.locator('[name="branch"]').fill("fix/health")
  forms.shot(page, f"create-build-{lang}-{size[0]}")
  kinds.shows(page, expect, sheet, "nereus build create --workload hello --branch fix/health", "kind: Build", "<name>", "branch: fix/health")
  forms.save(sheet)
  expect(sheet).to_have_count(0)
  # The spec alone: the API refuses any other key beside it.
  assert stand.sent == [("builds", {"spec": {"workload": "hello", "branch": "fix/health"}})]
  expect(page.locator(".nk-outcome-said")).to_contain_text(said["made"].format("hello-77aa88b"))
  expect(page).to_have_url(re.compile("#/build/builds/hello-77aa88b$"))
  expect(page.locator(f"{SCREEN_AT} .nk-item-title")).to_contain_text("hello-77aa88b")
  forms.shot(page, f"created-build-{lang}-{size[0]}")
  # Followed on its screen, as its Nereid writes it.
  stand.named("builds", "hello-77aa88b")["status"] = {"nereid": "buildkit", "phase": "Running", "commit": COMMIT, "conditions": [{"type": "Ready", "status": "False", "reason": "Building", "message": "The build runs."}]}
  kinds.rooms.read_again(page)
  expect(page.locator(f"{SCREEN_AT} .nk-item-head .nk-state-chip")).to_have_text({"en": "Running", "pt-BR": "Em execução"}[lang])
  expect(page.locator(f"{SCREEN_AT} .nk-about dt", has_text="Commit")).to_have_count(1)


@pytest.mark.parametrize("lang", kinds.LANGS)
@pytest.mark.parametrize("size", SIZES)
def test_a_trigger_is_made_of_a_workload_of_the_list_and_opens(lists_page, size, lang):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, "triggers", lang)
  assert "build/triggers" in stand.listed and "create" not in {each["verb"] for each in stand.asked}
  sheet, said = forms.create(page), SAID[lang]
  expect(sheet.locator(".nk-sheet-title")).to_have_text(said["new"].format("trigger"))
  expect(sheet.locator(".nk-field-label")).to_have_text([said["name"], "Workload"])
  expect(sheet.locator(".nk-field-help")).to_have_text([said["name-help"]])
  forms.fits(page, expect, sheet)
  sheet.locator('[name="name"]').fill("nightly")
  choose(sheet, "reports")
  forms.shot(page, f"create-trigger-{lang}-{size[0]}")
  kinds.shows(page, expect, sheet, "nereus build trigger create nightly --workload reports", "kind: Trigger", "name: nightly", "workload: reports")
  forms.save(sheet)
  expect(sheet).to_have_count(0)
  assert stand.sent == [("triggers/nightly", {"spec": {"workload": "reports"}, "mustNotExist": True})] and stand.marks == [True]
  expect(page.locator(".nk-outcome-said")).to_contain_text(said["made"].format("nightly"))
  expect(page).to_have_url(re.compile("#/build/triggers/nightly$"))


def test_a_build_with_a_name_is_created_by_it_and_with_a_commit(lists_page):
  opened, expect = lists_page
  page, stand = opened_at(opened, PHONE)
  sheet = forms.create(page)
  sheet.locator('[name="name"]').fill("mine")
  choose(sheet, "hello")
  sheet.locator('[name="commit"]').fill(OTHER)
  forms.save(sheet)
  expect(page).to_have_url(re.compile("#/build/builds/mine$"))
  assert stand.sent == [("builds/mine", {"spec": {"workload": "hello", "commit": OTHER}, "mustNotExist": True})] and stand.marks == [True]


def test_what_is_missing_or_wrong_is_said_at_its_box_and_sends_nothing(lists_page):
  opened, expect = lists_page
  page, stand = opened_at(opened, PHONE)
  sheet = forms.create(page)
  sheet.locator('[name="name"]').fill("My Build")
  forms.save(sheet)
  expect(forms.error_of(sheet, "name")).to_have_text("A name takes lowercase letters, digits and '-'.")
  expect(sheet).to_contain_text("Workload is required.")
  assert stand.sent == []


@pytest.mark.parametrize("answer, field, words", [
  (forms.refusal(400, "Invalid", "--commit takes a full commit: 40 lowercase hexadecimal digits, not 'a1'"), "commit", "Commit takes a full commit: 40 lowercase hexadecimal digits, not 'a1'"),
  (forms.refusal(400, "Invalid", "--branch takes a branch's name as Git takes it, not 'a1'"), "branch", "Branch takes a branch's name as Git takes it, not 'a1'"),
  (forms.refusal(422, "NoBranch", "branch a1 does not exist in the Mirror app.\n  The branches that exist: main"), None, "branch a1 does not exist in the Mirror app."),
  (forms.refusal(403, "Forbidden", "raw words"), None, "You may not do this: ask an administrator."),
])
def test_a_refused_build_says_why_and_keeps_what_was_typed(lists_page, answer, field, words):
  opened, expect = lists_page
  page, stand = opened_at(opened, PHONE, held=[answer])
  sheet = forms.create(page)
  choose(sheet, "hello")
  sheet.locator(f'[name="{field or "branch"}"]').fill("a1")
  forms.save(sheet)
  if field:
    expect(forms.error_of(sheet, field)).to_have_text(words)
  else:
    forms.told(expect, sheet, words)
  expect(sheet.locator(f'[name="{field or "branch"}"]')).to_have_value("a1")
  assert len(stand.sent) == 1 and len(stand.items["builds"]) == len(build.BUILDS)


@pytest.mark.parametrize("held, sent", [("taken", 1), ("abort", 2)])
def test_a_build_with_no_name_and_no_answer_is_never_started_twice(lists_page, held, sent):
  """hello had a Build before: only one made since the form opened is taken for the one sent."""
  opened, expect = lists_page
  page, stand = opened_at(opened, PHONE, held=[held])
  sheet = forms.create(page)
  choose(sheet, "hello")
  forms.save(sheet)
  forms.red(expect, sheet, "build may not have been created", UNREACHED).locator('[data-act="again"]').click()
  expect(sheet).to_have_count(0)
  expect(page.locator(".nk-outcome-said")).to_contain_text("hello-77aa88b created")
  expect(page).to_have_url(re.compile("#/build/builds/hello-77aa88b$"))
  assert len(stand.sent) == sent


def test_a_name_typed_after_a_lost_answer_starts_no_second_build(lists_page):
  opened, expect = lists_page
  page, stand = opened_at(opened, PHONE, held=["taken"])
  sheet = forms.create(page)
  choose(sheet, "hello")
  forms.save(sheet)
  found = forms.red(expect, sheet, "build may not have been created", UNREACHED)
  page.route("**/v1/build/builds", lambda route: route.abort())
  forms.back(expect, found)
  page.unroute("**/v1/build/builds")
  sheet.locator('[name="name"]').fill("mine")
  forms.save(sheet)
  # The one there is not called as typed.
  expect(sheet.locator('.nk-outcome[data-kind="saved"]')).to_have_accessible_name("hello-77aa88b created")
  expect(page).to_have_url(re.compile("#/build/builds/hello-77aa88b$"))
  assert len(stand.sent) == 1


@pytest.mark.parametrize("start", ["builds/hello-a1b2c3d", "triggers/hello"])
@pytest.mark.parametrize("may, pluses", [(("create", "apply"), 1), (("apply",), 0)])
def test_the_plus_is_for_who_may_create_and_nobody_edits(lists_page, start, may, pluses):
  opened, expect = lists_page
  page, stand = opened_at(opened, forms.DESKTOP, start, may=may)
  expect(page.locator(".nk-fab:visible")).to_have_count(pluses)
  expect(page.locator(f'{SCREEN_AT} [data-act="edit"]')).to_have_count(0)
  assert "apply" not in {each["verb"] for each in stand.asked}


@pytest.mark.parametrize("lang", kinds.LANGS)
@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("start", ["builds", "triggers"])
def test_who_may_build_one_workload_alone_is_offered_that_one_alone(lists_page, start, size, lang):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, start, lang, may=(), creatable=["hello"])
  sheet = forms.create(page)
  expect(sheet.get_by_role("radio")).to_have_text(["hello"])
  forms.fits(page, expect, sheet)
  forms.shot(page, f"one-workload-{start}-{lang}-{size[0]}")
  assert stand.listed.count(f"build/{start}") == 2
