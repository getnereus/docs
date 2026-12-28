"""The one screen of every Reef (#3786, nds/patterns/reef-screen, ADR 0022) in the real portal: the scm Reef's
Connections and Mirrors, drawn by static/reef-screen.js from the declaration this repository ships (reefs/scm/screen.yaml), on a
stand-in API, and a made-up Reef for what no Reef declares yet. The list and its item on phones (390 x 844, 412 x 640) and on a desktop, each state's words, what a contract or an object that lies cannot do, both
languages, the way back, and the screenshot baselines in light and in dark. NEREUS_UPDATE_BASELINES=1 writes those again
(docs/agent/decks.md, Screenshot baselines). Skips when there is no browser."""
import copy
import importlib.machinery
import importlib.util
import pathlib
import re

import pytest
import yaml

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parents[2]
PHONE, SHORT, DESKTOP = (390, 844), (412, 640), (1440, 900)


def load(name, path):
  loader = importlib.machinery.SourceFileLoader(name, str(path))
  module = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
  loader.exec_module(module)
  return module


lists = load("portal_lists_baseline", HERE / "test_portal_lists_baseline_browser.py")
baseline, navigation, lists_page, portal_page = lists.baseline, lists.navigation, lists.lists_page, lists.navigation.portal_page
SCREEN = yaml.safe_load((REPO / "reefs" / "scm" / "screen.yaml").read_text().replace("API_GROUP", "core.example.com"))["spec"]["screen"]
COMMIT = "4f1c2a9be07d35a86c1f0e2b9d4478c6a5b3e210"


def mirror(name, reason="Synced", status="True", message="", created="2026-11-20T10:00:00Z", **more):
  ready = {"type": "Ready", "status": status, "reason": reason, "message": message, "lastTransitionTime": created}
  pulled = {"repository": f"acme/{name}", "branch": "main", "commit": COMMIT, "lastSync": "2026-11-24T20:21:00Z"} if status == "True" else {}
  return {"apiVersion": "scm.getnereus.dev/v1alpha1", "kind": "Mirror", "metadata": {"name": name, "creationTimestamp": created, "generation": 1},
          "spec": {"from": f"https://git.example.com/acme/{name}.git", "interval": "15m"}, "status": {"nereid": "forgejo", "mandate": "forgejo", "conditions": [ready], **pulled, **more}}


MIRRORS = [
  mirror("storefront"), mirror("billing"),
  mirror("legacy", "SyncFailed", "False", "The source answered 404: https://git.example.com/acme/legacy.git"),
  mirror("reports", "Syncing", "False", "The first pull is on its way"),
]


def connection(name, org, reason="Ready", message="", created="2026-11-09T10:00:00Z", spec=None, **status):
  ready = {"type": "Ready", "status": "True" if reason == "Ready" else "False", "reason": reason, "message": message, "lastTransitionTime": created}
  return {"apiVersion": "scm.getnereus.dev/v1alpha1", "kind": "Connection", "metadata": {"name": name, "creationTimestamp": created, "generation": 1},
          "spec": {"org": org, **(spec or {})}, "status": {"nereid": "github", "mandate": "github-scm", "conditions": [ready], **status}}


READ = {"contents": "read", "metadata": "read"}
CONNECTIONS = [
  connection("example", "example", spec={"default": True}, installationId=1234567, repositorySelection="all", permissions=READ),
  connection("labs", "example-labs", "NotInstalled", "The App is not installed on the organisation example-labs."),
  connection("some", "example-some", "NotAllRepositories", "The App is installed on a selection of its repositories.", installationId=3456789, repositorySelection="selected", permissions=READ),
]


# What the API joins of the kinds' CRDs for their forms (cli/tests/test_reef_screen.py holds it).
FORMS = {
  "connections": {"apiVersion": "scm.getnereus.dev/v1alpha1", "mandate": True, "form": {"org": {"type": "string", "required": True}, "default": {"type": "boolean", "required": False}}},
  "mirrors": {"apiVersion": "scm.getnereus.dev/v1alpha1", "mandate": True, "form": {"from": {"type": "string", "required": True}, "interval": {"type": "string", "required": False}}},
}


def api(answer=None, screen=SCREEN, served=True, connections=(200, {"items": CONNECTIONS}), more=()):
  return {"/v1/screens": (200, {"items": [], "reefs": [
    # The chart installs the tenancy everywhere; its screens, Organizations and Projects, are the portal's own (#3787).
    {"name": "tenancy", "icon": None, "kinds": {}},
    {"name": "edge", "icon": "web", "kinds": {}},
    {"name": "scm", "icon": "account-tree", "screen": screen, "kinds": {
      "connections": {"kind": "Connection", "owner": False, "served": served, "mandates": [{"name": "github-scm", "nereid": "github", "default": True}] if served else [], **FORMS["connections"]},
      "mirrors": {"kind": "Mirror", "owner": False, "served": served, "mandates": [{"name": "forgejo", "nereid": "forgejo", "default": True}] if served else [], **FORMS["mirrors"]},
    }}, *more,
  ]}), "/v1/scm/connections": connections, "/v1/scm/mirrors": (200, {"items": MIRRORS}) if answer is None else answer}


def answer_now(page, code, body):
  """What the API answers from here on."""
  page.route("**/v1/scm/mirrors", lambda route: route.fulfill(status=code, json=body))


def at(opened, size, start="#/scm/mirrors", answers=None, scheme="light", person=navigation.ANA):
  page = opened(size, scheme, api=answers or api(), start=start, person=person)
  page.locator("nereus-reef-screen .nk-split:not([data-loading])").wait_for()
  return page


def test_the_menu_opens_the_reef_on_its_own_address_and_one_with_no_screen_has_a_row(lists_page):
  opened, expect = lists_page
  page = opened(DESKTOP, "light", api=api())
  expect(page.locator('#tabs [data-tab="scm"] .label')).to_have_text("SCM")
  expect(page.locator('#tabs [data-tab="edge"] .label')).to_have_text("Edge")
  navigation.through_the_menu(page, "scm", "connections")
  expect(page.locator("nereus-reef-screen .nk-pane-row")).to_have_count(3)
  expect(page).to_have_url(re.compile("#/scm/connections$"))
  expect(page.locator("#reef-tabs [data-own]")).to_have_text(["Connections3", "Mirrors4"])


def test_beside_its_list_the_first_mirror_is_open_with_its_facts_and_fields(lists_page):
  opened, expect = lists_page
  page = at(opened, DESKTOP)
  screen = page.locator("nereus-reef-screen")
  expect(screen.locator(".nk-pane-row-name")).to_have_text(["billing", "legacy", "reports", "storefront"])
  expect(screen.locator(".nk-pane-row-meta").first).to_have_text("git.example.com/acme/billing.git")
  expect(screen.locator(".nk-pane-row .nk-state-chip")).to_have_text(["Ready", "Failed", "Syncing", "Ready"])
  expect(screen.locator(".nk-item-title")).to_contain_text("billing")
  expect(screen.locator(".nk-facts dt")).to_have_text(["Commit", "Branch", "Last pull"])
  expect(screen.locator(".nk-facts dd")).to_have_text(["4f1c2a9", "main", re.compile("Nov 24, 2026")])
  expect(screen.locator(".nk-card-title")).to_have_text(["Fields", "Points at1"])
  expect(screen.locator(".nk-subjects-side .nk-row")).to_have_text(["forgejoThe Nereid that looks after it"])
  expect(screen.locator(".nk-subjects-side a.nk-row")).to_have_attribute("href", "#/nereids/scm/forgejo")
  expect(screen.locator(".nk-about dt")).to_have_text(["Name", "Source", "Pulled every", "Copy", "Branch", "Commit", "Last pull", "Mandate", "Created"])
  expect(screen.locator(".nk-about dd").nth(5)).to_have_text(COMMIT)
  expect(screen.locator(".nk-item-head .nk-notice")).to_be_hidden()
  link = screen.locator(".nk-about a")
  expect(link).to_have_attribute("href", "https://git.example.com/acme/billing.git")
  expect(link).to_have_attribute("rel", "noopener noreferrer")


def test_a_mirror_that_failed_says_why_and_one_with_no_pull_says_so(lists_page):
  opened, expect = lists_page
  page = at(opened, DESKTOP, "#/scm/mirrors/legacy")
  notice = page.locator("nereus-reef-screen .nk-item-head .nk-notice")
  expect(notice).to_have_text("The source answered 404: https://git.example.com/acme/legacy.git")
  # The reason is a code: Show YAML has it, the screen never.
  expect(page.locator("nereus-reef-screen")).not_to_contain_text("SyncFailed")
  page.get_by_role("button", name="Show YAML").click()
  expect(page.locator("dialog[open] pre")).to_contain_text("reason: SyncFailed")
  page.keyboard.press("Escape")
  expect(notice).to_have_attribute("data-tone", "error")
  expect(page.locator("nereus-reef-screen .nk-facts dd")).to_have_text(["None yet", "Not known", "None yet"])
  page.locator('nereus-reef-screen .nk-pane-row[data-id="reports"]').click()
  expect(notice).to_have_attribute("data-tone", "neutral")
  expect(page).to_have_url(re.compile("#/scm/mirrors/reports$"))


def test_nothing_that_writes_is_drawn(lists_page):
  opened, expect = lists_page
  page = at(opened, DESKTOP)
  expect(page.locator("nereus-reef-screen .nk-item-bar .nk-bar-button:visible")).to_have_text(["Show YAML", "Command", "Close"])
  expect(page.locator(".nk-fab:visible")).to_have_count(0)
  expect(page.locator("nereus-reef-screen .nk-swipe")).to_have_count(0)
  for word in ("Create", "Edit", "Delete", "New mirror"):
    expect(page.locator("nereus-reef-screen").get_by_role("button", name=word)).to_have_count(0)


def test_a_kind_that_never_changes_and_declares_no_delete_says_so_to_everyone(lists_page):
  """With a delete, only who may delete reads it (test_reef_build_screen_browser.py); with none there is no right to ask."""
  opened, expect = lists_page
  screen = copy.deepcopy(SCREEN)
  mirrors = next(each for each in screen["kinds"] if each["kind"] == "mirrors")
  del mirrors["delete"]
  mirrors["fixed"] = {"en": "A mirror of {from} cannot change."}
  page = at(opened, DESKTOP, answers=api(screen=screen))
  expect(page.locator("nereus-reef-screen .nk-card-foot")).to_have_text(["A mirror of git.example.com/acme/billing.git cannot change."])


def test_show_yaml_and_the_command(lists_page):
  opened, expect = lists_page
  page = at(opened, DESKTOP)
  page.locator("nereus-reef-screen").get_by_role("button", name="Show YAML").click()
  modal = page.locator("dialog[open]")
  expect(modal.locator(".nk-cli-title")).to_have_text("billing as code")
  expect(modal.locator("pre")).to_contain_text("kind: Mirror")
  page.keyboard.press("Escape")
  page.locator('nereus-reef-screen [data-act="cli"]').click()
  expect(page.locator("dialog[open] pre")).to_contain_text("nereus scm mirror get billing")


def test_a_phone_opens_an_item_over_the_list_and_every_way_back_returns_to_it(lists_page):
  opened, expect = lists_page
  page = at(opened, PHONE)
  split = page.locator("nereus-reef-screen .nk-split")
  expect(split).to_have_attribute("data-pane", "list")
  baseline.assert_no_overflow(page)
  row = page.locator('nereus-reef-screen .nk-pane-row[data-id="legacy"]')
  row.click()
  expect(split).to_have_attribute("data-pane", "item")
  expect(page.locator("#app-title")).to_have_text("legacy")
  baseline.assert_no_overflow(page)
  page.locator("#app-back").click()
  expect(row).to_be_focused()
  expect(page).to_have_url(re.compile("#/scm/mirrors$"))
  row.click()
  expect(split).to_have_attribute("data-pane", "item")
  page.go_back()
  expect(split).to_have_attribute("data-pane", "list")


def test_the_filter_and_the_sort(lists_page):
  opened, expect = lists_page
  page = at(opened, DESKTOP)
  names = page.locator("nereus-reef-screen .nk-pane-row-name")
  find = page.get_by_label("Filter mirrors")
  find.fill("syncing")
  expect(names).to_have_text(["reports"])
  find.fill("nothing like it")
  expect(page.locator("nereus-reef-screen .nk-pane-none")).to_have_text("No mirror matches")
  find.fill("")
  page.locator("nereus-reef-screen .nk-chips .nk-chip").click()
  page.get_by_role("menuitemradio", name="Descending").click()
  expect(names).to_have_text(["storefront", "reports", "legacy", "billing"])


@pytest.mark.parametrize("size", [PHONE, DESKTOP])
def test_the_first_read_shows_the_skeleton_with_the_line_saying_updating(lists_page, size):
  opened, expect = lists_page
  page = opened(size, "light", api=api(), start="")
  page.locator('#tabs [data-tab="scm"]').wait_for(state="attached")
  held = []
  page.route("**/v1/scm/mirrors", lambda route: held.append(route))
  page.evaluate("() => { location.hash = '#/scm/mirrors'; }")
  split = page.locator("nereus-reef-screen .nk-split")
  expect(split).to_have_attribute("data-loading", "")
  line = split.locator(".nk-pane-list .nk-refresh")
  expect(line).to_contain_text("Updating")
  expect(line.get_by_text("Updating")).not_to_have_css("color", "rgba(0, 0, 0, 0)")
  expect(split.locator(".nk-pane-row")).to_have_count(3)
  held[0].continue_()
  expect(split.locator(".nk-pane-row")).to_have_count(4)
  expect(split).not_to_have_attribute("data-loading", "")


def test_an_empty_kind_says_what_one_does(lists_page):
  opened, expect = lists_page
  page = at(opened, DESKTOP, answers=api((200, {"items": []})))
  expect(page.locator("nereus-reef-screen .nk-empty-title")).to_have_text("No mirrors yet")
  expect(page.locator("nereus-reef-screen .nk-empty-text")).to_have_text("A mirror copies a Git repository here and keeps it in step.")
  expect(page.locator("nereus-reef-screen .nk-nothing h2")).to_have_text("Nothing to open yet")
  expect(page.locator("nereus-reef-screen .nk-pane-head")).to_be_hidden()


def test_a_failed_first_read_says_nothing_changed_and_retry_reads_again(lists_page):
  opened, expect = lists_page
  page = at(opened, DESKTOP, answers=api((503, {})))
  empty = page.locator("nereus-reef-screen .nk-empty")
  expect(empty.locator(".nk-empty-title")).to_have_text("The mirrors could not be read")
  expect(empty.locator(".nk-empty-text")).to_have_text("Nothing was changed: the Nereus API did not answer.")
  answer_now(page, 200, {"items": MIRRORS})
  empty.get_by_role("button", name="Retry").click()
  expect(page.locator("nereus-reef-screen .nk-pane-row")).to_have_count(4)


def test_a_read_that_fails_later_keeps_the_list_and_says_so(lists_page):
  opened, expect = lists_page
  page = at(opened, DESKTOP)
  answer_now(page, 503, {})
  page.locator('nereus-reef-screen .nk-pane-list .nk-refresh [data-act="refresh"]').click()
  expect(page.locator("nereus-reef-screen .nk-pane-list .nk-refresh")).to_contain_text("Could not update")
  expect(page.locator("nereus-reef-screen .nk-pane-row")).to_have_count(4)


@pytest.mark.parametrize("lang, words", [("en", "You have no access to Mirrors here."), ("pt-BR", "Você não tem acesso a Mirrors aqui.")])
def test_who_may_not_list_the_kind_is_told_so_and_never_that_it_is_empty(lists_page, lang, words):
  """The owner's words (2026-12-24), one sentence, with no Retry: a refusal is an answer."""
  opened, expect = lists_page
  page = at(opened, DESKTOP, answers=api((403, {"error": {"code": "Forbidden", "message": "no"}}), served=False))
  page.evaluate("(lang) => { document.querySelector('nereus-reef-screen').lang = lang; }", lang)
  expect(page.locator("nereus-reef-screen .nk-empty")).to_have_text(words)
  expect(page.locator("nereus-reef-screen .nk-reef-unserved")).to_be_hidden()
  expect(page.locator("nereus-reef-screen .nk-empty button")).to_have_count(0)
  expect(page.locator("nereus-reef-screen .nk-nothing h2")).to_have_text("Nothing to open" if lang == "en" else "Não há o que abrir")


def unserved(missing, *names):
  """The scm Reef with nobody looking after it, and what the API says is missing (cli/tests/test_unserved.py holds its commands)."""
  command = {"mandate": "nereus mandate apply {0} --reef scm --nereid {0} --default", "ready": "nereus nereid get {0}", "nereid": "nereus nereid apply {0}"}[missing]
  answers = api(served=False)
  for kind in answers["/v1/screens"][1]["reefs"][2]["kinds"].values():
    kind["unserved"] = {"missing": missing, "steps": [{"nereid": name, "command": command.format(name)} for name in names]}
  return answers


NOBODY = {"en": "Nothing looks after Mirrors here yet", "pt-BR": "Ninguém cuida de Mirrors aqui ainda"}
ADMIN = {**navigation.ANA, "groups": ["nereus-admins"], "administrator": True}
SHOWS = {"en": "Show CLI command", "pt-BR": "Mostrar o comando da CLI"}


@pytest.mark.parametrize("lang, asks", [("en", "ask an administrator"), ("pt-BR", "peça a um administrador")])
def test_a_kind_nobody_looks_after_shows_its_objects_under_a_notice(lists_page, lang, asks):
  """The owner's words (2026-12-24): who is no administrator reads no Nereid's name and no command. The API gives them none."""
  opened, expect = lists_page
  answers = unserved("mandate", "forgejo")
  for each in answers["/v1/screens"][1]["reefs"]:
    for kind in each["kinds"].values():
      kind.pop("unserved", None)
  page = opened(DESKTOP, "light", api=answers, start="#/scm/mirrors", person={**navigation.ANA, "groups": ["shop"], "administrator": False})
  screen = page.locator("nereus-reef-screen")
  expect(screen.locator(".nk-pane-row")).to_have_count(4)
  page.evaluate("(lang) => { document.querySelector('nereus-reef-screen').lang = lang; }", lang)
  expect(screen.locator(".nk-reef-unserved")).to_have_text(f"{NOBODY[lang]}: {asks}.")
  expect(screen.locator(".nk-reef-unserved button")).to_have_count(0)


@pytest.mark.parametrize("size", [PHONE, DESKTOP])
@pytest.mark.parametrize("missing, names, lang, words, command", [
  ("mandate", ["forgejo"], "en", "The Nereid forgejo is installed, and no Mandate gives it this Reef.", "nereus mandate apply forgejo --reef scm --nereid forgejo --default"),
  ("mandate", ["forgejo"], "pt-BR", "A Nereid forgejo está instalada, e nenhum Mandate dá este Reef a ela.", "nereus mandate apply forgejo --reef scm --nereid forgejo --default"),
  ("ready", ["forgejo"], "en", "The Nereid forgejo is installed and not Ready yet.", "nereus nereid get forgejo"),
  ("ready", ["forgejo"], "pt-BR", "A Nereid forgejo está instalada e ainda não está pronta.", "nereus nereid get forgejo"),
  ("nereid", ["forgejo"], "en", f"{NOBODY['en']}.", "nereus nereid apply forgejo"),
  ("nereid", ["forgejo"], "pt-BR", f"{NOBODY['pt-BR']}.", "nereus nereid apply forgejo"),
  ("nereid", ["forgejo", "github"], "en", f"{NOBODY['en']}.", "nereus nereid apply github"),
])
def test_the_notice_gives_an_administrator_the_command_of_what_is_missing(lists_page, size, missing, names, lang, words, command):
  """#4549: the command runs as it is copied, and one for each Nereid when there are several."""
  opened, expect = lists_page
  page = opened(size, "light", api=unserved(missing, *names), start="#/scm/mirrors", person=ADMIN)
  page.locator("nereus-reef-screen .nk-split:not([data-loading])").wait_for()
  page.evaluate("(lang) => { document.querySelector('nereus-reef-screen').lang = lang; }", lang)
  notice = page.locator("nereus-reef-screen .nk-reef-unserved")
  expect(notice.locator("span").first).to_have_text(words)
  expect(notice.locator("button")).to_have_text([f"{SHOWS[lang]}: {name}" for name in names] if len(names) > 1 else [SHOWS[lang]])
  notice.locator("button").last.click()
  # As Copy gives it: a shell reads a line cut with a backslash as one.
  expect(page.locator("dialog[open] pre")).to_have_text(re.compile(r"^\$ " + r"(?: \\)?\s+".join(map(re.escape, command.split())) + "$"))


@pytest.mark.parametrize("size", [PHONE, DESKTOP])
@pytest.mark.parametrize("lang, words", [("en", "It needs a Nereid of your own."), ("pt-BR", "Falta uma Nereid sua.")])
def test_with_no_nereid_to_install_the_notice_leads_to_how_one_is_written(lists_page, size, lang, words):
  opened, expect = lists_page
  page = opened(size, "light", api=unserved("nereid"), start="#/scm/mirrors", person=ADMIN)
  page.locator("nereus-reef-screen .nk-split:not([data-loading])").wait_for()
  page.evaluate("(lang) => { document.querySelector('nereus-reef-screen').lang = lang; }", lang)
  notice = page.locator("nereus-reef-screen .nk-reef-unserved")
  expect(notice.locator("span").first).to_have_text(f"{NOBODY[lang]}. {words}")
  expect(notice.locator("button")).to_have_count(0)
  expect(notice.locator("a")).to_have_attribute("href", "https://docs.getnereus.dev/guides/build/new-nereid/")


def test_a_command_with_a_value_to_fill_in_is_never_shown_nor_one_the_api_did_not_give(lists_page):
  opened, expect = lists_page
  answers = unserved("nereid", "forgejo")
  answers["/v1/screens"][1]["reefs"][2]["kinds"]["mirrors"]["unserved"]["steps"][0]["command"] = "nereus nereid apply <nereid>"
  del answers["/v1/screens"][1]["reefs"][2]["kinds"]["connections"]["unserved"]
  page = opened(DESKTOP, "light", api=answers, start="#/scm/mirrors", person=ADMIN)
  notice = page.locator("nereus-reef-screen .nk-reef-unserved")
  expect(notice).to_have_text(f"{NOBODY['en']}.")
  page.locator("#reef-tabs [data-own]", has_text="Connections").click()
  expect(notice).to_have_text("Nothing looks after Connections here yet.")


def test_the_api_decides_who_reads_what_is_missing(lists_page):
  """Somebody who may read the Nereids and is no administrator."""
  opened, expect = lists_page
  page = opened(DESKTOP, "light", api=unserved("mandate", "forgejo"), start="#/scm/mirrors", person={**navigation.ANA, "groups": ["shop"], "administrator": False})
  notice = page.locator("nereus-reef-screen .nk-reef-unserved")
  expect(notice.locator("span").first).to_have_text("The Nereid forgejo is installed, and no Mandate gives it this Reef.")
  expect(notice.locator("button")).to_have_count(1)


def test_a_kind_somebody_looks_after_has_no_notice(lists_page):
  opened, expect = lists_page
  page = at(opened, PHONE)
  expect(page.locator("nereus-reef-screen .nk-reef-unserved")).to_be_hidden()


@pytest.mark.parametrize("locale, words", [("en-US", "This page does not exist."), ("pt-BR", "Esta página não existe.")])
@pytest.mark.parametrize("address", ["#/registry/repositories/shop", "#/scm/gone"])
def test_an_old_link_to_a_reef_that_is_not_installed_says_the_page_does_not_exist(portal_page, address, locale, words):
  opened, expect = portal_page
  page = opened([], api=api(), locale=locale)
  page.locator('#tabs [data-tab="scm"]').wait_for(state="attached")
  page.evaluate("(hash) => { location.hash = hash; }", address)
  expect(page.locator("#screen .nk-empty:visible")).to_have_text(words)
  expect(page.locator("#status")).to_be_hidden()
  # The menu leads out of it, and the address goes with it.
  navigation.through_the_menu(page, "scm")
  expect(page.locator("nereus-reef-screen .nk-pane-row")).to_have_count(3)
  expect(page.locator("#screen .nk-empty:visible")).to_have_count(0)


def test_a_link_opened_cold_to_a_reef_that_is_not_installed_says_so_too(lists_page):
  opened, expect = lists_page
  page = opened(PHONE, "light", api=api(), start="#/registry/repositories/shop")
  expect(page.locator("#screen .nk-empty:visible")).to_have_text("This page does not exist.")


def test_a_link_to_a_mirror_that_is_gone_shows_its_list_and_says_so(lists_page):
  opened, expect = lists_page
  page = at(opened, PHONE, "#/scm/mirrors/gone")
  expect(page.locator(".nk-snack")).to_contain_text("There is no mirror gone")
  expect(page.locator("nereus-reef-screen .nk-split")).to_have_attribute("data-pane", "list")
  expect(page).to_have_url(re.compile("#/scm/mirrors$"))


@pytest.mark.parametrize("size, title", [(PHONE, None), (DESKTOP, "billing")])
def test_an_open_mirror_deleted_meanwhile_gives_way_to_its_list_and_says_so(lists_page, size, title):
  opened, expect = lists_page
  page = at(opened, size, "#/scm/mirrors/legacy")
  screen = page.locator("nereus-reef-screen")
  expect(screen.locator(".nk-item-title")).to_contain_text("legacy")
  answer_now(page, 200, {"items": [each for each in MIRRORS if each["metadata"]["name"] != "legacy"]})
  page.evaluate("() => { document.querySelector('nereus-reef-screen').refresh(); }")
  expect(page.locator(".nk-snack")).to_contain_text("There is no mirror legacy")
  expect(screen.locator(".nk-pane-row-name")).to_have_text(["billing", "reports", "storefront"])
  expect(page).to_have_url(re.compile("#/scm/mirrors$"))
  if title:
    expect(screen.locator(".nk-item-title")).to_contain_text(title)
  else:
    expect(screen.locator(".nk-split")).to_have_attribute("data-pane", "list")


def test_a_slow_answer_of_an_older_read_is_dropped(lists_page):
  opened, expect = lists_page
  page = at(opened, DESKTOP)
  rows = page.locator("nereus-reef-screen .nk-pane-row-name")
  # Two reads whose answers wait here, in the order they were asked.
  page.evaluate("""() => {
    const screen = document.querySelector("nereus-reef-screen");
    window.answers = [];
    const none = () => new Response(JSON.stringify({ items: [] }), { headers: { "content-type": "application/json" } });
    screen.api = { get: async (path) => (path.endsWith("/mirrors") ? new Promise((done) => window.answers.push(done)) : none()) };
    window.reads = [screen.refresh(), screen.refresh()];
  }""")
  answered = """async ([turn, items]) => {
    window.answers[turn](new Response(JSON.stringify({ items }), { headers: { "content-type": "application/json" } }));
    await window.reads[turn];
  }"""
  page.evaluate(answered, [1, [mirror("newest")]])
  expect(rows).to_have_text(["newest"])
  # The older read is over when this returns: what it would draw is drawn.
  page.evaluate(answered, [0, MIRRORS])
  expect(rows).to_have_text(["newest"])


@pytest.mark.parametrize("address", ["#/scm", "#/scm/"])
def test_the_reef_s_own_address_opens_its_first_kind(lists_page, address):
  opened, expect = lists_page
  page = at(opened, PHONE, address)
  expect(page.locator("nereus-reef-screen .nk-pane-row")).to_have_count(3)
  expect(page).to_have_url(re.compile("#/scm/connections$"))
  # The same from an item of it.
  page.locator('nereus-reef-screen .nk-pane-row[data-id="labs"]').click()
  expect(page).to_have_url(re.compile("#/scm/connections/labs$"))
  page.evaluate("(hash) => { location.hash = hash; }", address)
  expect(page.locator("nereus-reef-screen .nk-split")).to_have_attribute("data-pane", "list")
  expect(page).to_have_url(re.compile("#/scm/connections$"))


def test_the_screen_follows_the_language(lists_page):
  opened, expect = lists_page
  page = at(opened, DESKTOP)
  page.evaluate("() => document.querySelector('nereus-reef-screen').lang = 'pt-BR'")
  screen = page.locator("nereus-reef-screen")
  expect(screen.locator(".nk-about dt").nth(1)).to_have_text("Origem")
  expect(screen.locator(".nk-pane-row .nk-state-chip")).to_have_text(["Pronto", "Falhou", "Sincronizando", "Pronto"])
  expect(screen.get_by_role("button", name="Mostrar o YAML")).to_be_visible()


def test_a_contract_and_an_object_that_lie_run_nothing_and_link_nowhere(lists_page):
  """OWASP A03: markup is text, a javascript: or a dressed address is no link, a path to a prototype finds nothing."""
  opened, expect = lists_page
  bad = '<img src=x onerror="document.title=1">'
  screen = copy.deepcopy(SCREEN)
  screen["kinds"] = [kind] = [each for each in screen["kinds"] if each["kind"] == "mirrors"]
  kind["empty"] = kind["one"] = {"en": bad}
  kind["fields"][1] = {"id": "proto", "path": ".spec.constructor", "label": {"en": "Proto"}}
  kind["fields"][2] = {"id": "markup", "path": ".spec.interval", "label": {"en": bad}}
  screen["kinds"].append({**kind, "kind": "../../me"})
  lying = mirror("lying", "SyncFailed", "False", bad)
  lying["spec"] = {"from": "javascript:document.title=1", "interval": bad}
  dressed = mirror("dressed")
  dressed["spec"]["from"] = "https://git.example.com@evil.example/x"
  page = at(opened, DESKTOP, "#/scm/mirrors/lying", api((200, {"items": [lying, dressed, {"metadata": {}}, None, 1]}), screen))
  view = page.locator("nereus-reef-screen")
  expect(view.locator(".nk-pane-row")).to_have_count(2)
  expect(view.locator(".nk-item-head .nk-notice")).to_contain_text(bad)
  expect(view.locator(".nk-about dt", has_text=bad)).to_have_count(1)
  expect(view.locator(".nk-about dt", has_text="Proto")).to_have_count(0)
  expect(view.locator("img, .nk-about a")).to_have_count(0)
  view.locator('.nk-pane-row[data-id="dressed"]').click()
  expect(view.locator(".nk-item-title")).to_contain_text("dressed")
  expect(view.locator(".nk-about a")).to_have_count(0)
  expect(page.locator("#reef-tabs [data-own]")).to_have_count(1)
  assert "1" != page.title()


def test_the_connections_stand_beside_the_mirrors_read_only(lists_page):
  opened, expect = lists_page
  page = at(opened, DESKTOP, "#/scm/connections")
  screen = page.locator("nereus-reef-screen")
  expect(screen.locator(".nk-pane-row-name")).to_have_text(["example", "labs", "some"])
  expect(screen.locator(".nk-pane-row-meta")).to_have_text(["example", "example-labs", "example-some"])
  expect(screen.locator(".nk-pane-row .nk-state-chip")).to_have_text(["Ready", "Failed", "Failed"])
  expect(screen.locator(".nk-facts dd")).to_have_text(["example", "All", "Yes"])
  expect(screen.locator(".nk-about dt")).to_have_text(["Name", "Organisation", "Default", "Repositories", "Permissions", "Installation", "Mandate", "Created"])
  expect(screen.locator(".nk-about dd").nth(4)).to_have_text("contents=read, metadata=read")
  screen.locator('.nk-pane-row[data-id="labs"]').click()
  expect(screen.locator(".nk-item-head .nk-notice")).to_have_text("The App is not installed on the organisation example-labs.")
  expect(screen.locator(".nk-about dd")).to_have_text(["labs", "example-labs", "No", "Not known", "Not known", "None", "github-scm", re.compile("Nov 9, 2026")])
  # One Nereid: neither its name in a row nor the chips.
  expect(screen.get_by_role("group", name="Nereid")).to_be_hidden()
  expect(screen.locator(".nk-item-bar .nk-bar-button:visible")).to_have_text(["Show YAML", "Command", "Close"])


# A made-up Reef (owner, 2026-12-24): a name of parts, a list, a kind with two Nereids, and references inside
# it and to the scm Reef's Mirrors.
SAFE = {
  "name": "safe", "icon": "lock",
  "screen": {"title": {"en": "Safe"}, "kinds": [
    {"kind": "secrets", "title": {"en": "Secrets"}, "one": {"en": "secret"}, "command": "safe", "empty": {"en": "A secret is kept."}, "name": ["vault", "name"], "row": [{"en": "{keys}"}], "facts": ["vault"],
     "fields": [{"id": "vault", "path": ".spec.vault", "label": {"en": "Vault"}}, {"id": "keys", "path": ".spec.keys", "label": {"en": "Keys"}, "as": "list", "none": {"en": "It holds no key."}}]},
    {"kind": "bindings", "title": {"en": "Bindings"}, "one": {"en": "binding"}, "command": "safe binding", "empty": {"en": "A binding delivers a secret."}, "row": [{"en": "{secret}"}], "facts": ["secret"],
     "fields": [
       {"id": "secret", "path": ".spec.secret", "label": {"en": "Secret"}, "as": "reference", "to": "safe/secrets", "line": {"en": "What it delivers"}, "used": {"en": "Delivers it"}},
       {"id": "mirror", "path": ".spec.mirror", "label": {"en": "Mirror"}, "as": "reference", "to": "scm/mirrors", "line": {"en": "Where it reads"}, "used": {"en": "Reads it"}},
     ]},
  ]},
  "kinds": {
    "secrets": {"kind": "Secret", "owner": False, "served": True, "mandates": [{"name": "vaulted", "nereid": "vaulted", "default": True}]},
    "bindings": {"kind": "Binding", "owner": False, "served": True, "mandates": [{"name": "a", "nereid": "vaulted", "default": True}, {"name": "b", "nereid": "reference-safe", "default": False}]},
  },
}


def kept(kind, name, spec, nereid="vaulted", **metadata):
  ready = {"type": "Ready", "status": "True", "reason": "Ready", "message": ""}
  return {"apiVersion": "safe.getnereus.dev/v1alpha1", "kind": kind, "metadata": {"name": name, "creationTimestamp": "2026-11-20T10:00:00Z", **metadata}, "spec": spec, "status": {"nereid": nereid, "conditions": [ready]}}


SECRETS = [kept("Secret", "default.oauth", {"vault": "default", "keys": {"client-id": "GOOGLE_CLIENT_ID", "client-secret": "GOOGLE_CLIENT_SECRET"}}), kept("Secret", "team.smtp", {"vault": "team"})]
BINDINGS = [
  kept("Binding", "signer", {"secret": "default/oauth", "mirror": "billing"}, namespace="tools"),
  kept("Binding", "courier", {"secret": "team/gone", "mirror": "billing"}, "reference-safe", namespace="shop"),
]


def safe(bindings=(200, {"items": BINDINGS}), mirrors=None):
  return {**api(mirrors, more=(SAFE,)), "/v1/safe/secrets": (200, {"items": SECRETS}), "/v1/safe/bindings": bindings}


def test_an_item_says_what_it_points_at_and_what_uses_it_and_each_opens(lists_page):
  opened, expect = lists_page
  page = at(opened, DESKTOP, "#/safe/bindings/signer", safe())
  view = page.locator("nereus-reef-screen:visible")
  points = view.locator(".nk-card", has_text="Points at").locator(".nk-row")
  expect(points).to_have_text(["secret/default/oauthWhat it delivers", "mirror/billingWhere it reads", "vaultedThe Nereid that looks after it"])
  # Inside the Reef.
  points.nth(0).click()
  expect(page).to_have_url(re.compile("#/safe/secrets/default.oauth$"))
  expect(view.locator(".nk-item-title")).to_contain_text("default/oauth")
  used = view.locator(".nk-card", has_text="Used by").locator(".nk-row")
  expect(used).to_have_text(["binding/signerDelivers it"])
  used.click()
  expect(page).to_have_url(re.compile("#/safe/bindings/signer$"))
  # And to another Reef's screen, whose item says it back.
  view.locator(".nk-row", has_text="mirror/billing").click()
  expect(page).to_have_url(re.compile("#/scm/mirrors/billing$"))
  expect(view.locator(".nk-card-title").first).to_have_text("Used by2")
  expect(view.locator(".nk-subjects-lead .nk-row")).to_have_text(["binding/courierReads it", "binding/signerReads it"])


def held_bindings(page, start):
  """The first read of the safe Reef's bindings, held: start is opened by hand, once the hold is on."""
  held = []
  page.route("**/v1/safe/bindings", lambda route: held.append(route))
  with page.expect_request("**/v1/safe/bindings"):
    page.evaluate("(hash) => { location.hash = hash; }", start)
  return held


FORBIDDEN = {"error": {"code": "Forbidden", "message": "no"}}


def test_only_what_the_person_may_see_is_listed_and_a_missing_one_opens_nothing(lists_page):
  opened, expect = lists_page
  page = at(opened, DESKTOP, "#/scm/connections", safe())
  held = held_bindings(page, "#/scm/mirrors/billing")
  view = page.locator("nereus-reef-screen:visible")
  # The wait is said, so the line going away is the answer drawn: a refusal says nothing (owner, 2026-12-24).
  expect(view.locator(".nk-subjects-lead")).to_have_text("Used byReading what uses it…")
  held[0].fulfill(status=403, json=FORBIDDEN)
  expect(view.locator(".nk-card-title")).to_have_text(["Fields", "Points at1"])
  page = at(opened, DESKTOP, "#/safe/bindings/courier", safe(mirrors=(403, FORBIDDEN)))
  view = page.locator("nereus-reef-screen:visible")
  expect(view.locator("div.nk-row")).to_have_text(["secret/team/goneWhat it delivers", "mirror/billingWhere it reads"])
  expect(view.locator("a.nk-row")).to_have_text(["reference-safeThe Nereid that looks after it"])


@pytest.mark.parametrize("lang, title, words", [("en", "Used by", "What uses it could not be read."), ("pt-BR", "Usado por", "Não foi possível ler o que usa este item.")])
@pytest.mark.parametrize("start", ["#/scm/mirrors/billing", "#/safe/secrets/default.oauth"])
def test_what_uses_an_item_and_was_not_read_is_never_said_as_nothing(lists_page, start, lang, title, words):
  """A list of another Reef, and one of the item's own."""
  opened, expect = lists_page
  page = at(opened, DESKTOP, start, safe(bindings=(503, {})))
  view = page.locator("nereus-reef-screen:visible")
  view.evaluate("(node, lang) => { node.lang = lang; }", lang)
  used = view.locator(".nk-card", has_text=title)
  expect(used).to_have_text(f"{title}{words}")
  # Read at last, it is what it is: here, two or one, with its count.
  page.route("**/v1/safe/bindings", lambda route: route.fulfill(status=200, json={"items": BINDINGS}))
  view.evaluate("(node) => node.refresh()")
  expect(used.locator(".nk-card-count")).to_have_text("2" if "mirrors" in start else "1")
  expect(used.locator(".nk-card-foot")).to_have_count(0)


@pytest.mark.parametrize("lang, title, words", [("en", "Used by", "The rest could not be read."), ("pt-BR", "Usado por", "Não foi possível ler o resto.")])
def test_with_one_of_two_lists_not_read_the_count_is_not_said(lists_page, lang, title, words):
  opened, expect = lists_page
  deep = {**copy.deepcopy(SAFE), "name": "deep"}
  for each in deep["screen"]["kinds"]:
    each["command"] = each["command"].replace("safe", "deep")
  answers = {**safe(), **api(more=(SAFE, deep)), "/v1/deep/secrets": (200, {"items": []}), "/v1/deep/bindings": (503, {})}
  page = at(opened, DESKTOP, "#/scm/mirrors/billing", answers)
  view = page.locator("nereus-reef-screen:visible")
  view.evaluate("(node, lang) => { node.lang = lang; }", lang)
  used = view.locator(".nk-card", has_text=title)
  expect(used.locator(".nk-row")).to_have_count(2)
  expect(used.locator(".nk-card-title")).to_have_text(title)
  expect(used.locator(".nk-card-foot")).to_have_text(words)


@pytest.mark.parametrize("lang, words", [("en", "Used byReading what uses it…"), ("pt-BR", "Usado porLendo o que usa este item…")])
def test_a_wait_for_what_uses_an_item_is_said(lists_page, lang, words):
  opened, expect = lists_page
  page = at(opened, DESKTOP, "#/scm/connections", safe())
  held = held_bindings(page, "#/scm/mirrors/billing")
  view = page.locator("nereus-reef-screen:visible")
  view.evaluate("(node, lang) => { node.lang = lang; }", lang)
  lead = view.locator(".nk-subjects-lead")
  expect(lead).to_have_text(words)
  held[0].fulfill(status=200, json={"items": BINDINGS})
  expect(lead.locator(".nk-card-count")).to_have_text("2")
  expect(lead.locator(".nk-card-foot")).to_have_count(0)


def test_what_uses_an_item_arriving_leaves_an_open_dialog_its_way_back(lists_page):
  opened, expect = lists_page
  page = at(opened, DESKTOP, "#/scm/connections", safe())
  held = held_bindings(page, "#/scm/mirrors/billing")
  view = page.locator("nereus-reef-screen:visible")
  button = view.locator(".nk-item-bar .nk-bar-button", has_text="Show YAML")
  button.click()
  expect(page.get_by_role("dialog")).to_be_visible()
  held[0].fulfill(status=200, json={"items": BINDINGS})
  expect(view.locator(".nk-subjects-lead .nk-card-title")).to_have_text("Used by2")
  expect(page.get_by_role("dialog")).to_be_visible()
  page.keyboard.press("Escape")
  expect(page.get_by_role("dialog")).to_be_hidden()
  expect(button).to_be_focused()


@pytest.mark.parametrize("row", ["The Nereid that looks after it", "git.example.com"])
def test_what_uses_an_item_arriving_leaves_the_focus_on_its_row(lists_page, row):
  """A row of Points at, and a link of Fields."""
  opened, expect = lists_page
  page = at(opened, DESKTOP, "#/scm/connections", safe())
  held = held_bindings(page, "#/scm/mirrors/billing")
  view = page.locator("nereus-reef-screen:visible")
  link = view.locator(".nk-subjects-side a", has_text=row)
  link.focus()
  expect(link).to_be_focused()
  held[0].fulfill(status=200, json={"items": BINDINGS})
  expect(view.locator(".nk-subjects-lead .nk-card-title")).to_have_text("Used by2")
  expect(link).to_be_focused()


def test_the_focus_stays_on_the_row_of_an_object_when_others_come_before_it(lists_page):
  opened, expect = lists_page
  later = [kept("Binding", "zeta", {"mirror": "billing"}, namespace="tools")]
  page = at(opened, DESKTOP, "#/scm/mirrors/billing", safe(bindings=(200, {"items": later})))
  view = page.locator("nereus-reef-screen:visible")
  zeta = view.locator(".nk-subjects-lead a", has_text="binding/zeta")
  zeta.focus()
  expect(zeta).to_be_focused()
  page.route("**/v1/safe/bindings", lambda route: route.fulfill(status=200, json={"items": BINDINGS + later}))
  view.evaluate("(node) => node.refresh()")
  expect(view.locator(".nk-subjects-lead a")).to_have_count(3)
  expect(zeta).to_be_focused()


# The cards as they are read and as they are seen: down a column, then down the next.
SEEN = """() => {
  const cards = [...document.querySelectorAll("nereus-reef-screen .nk-subjects .nk-card")].filter((each) => each.getClientRects().length).map((each) => ({ title: each.querySelector(".nk-card-title span").textContent, box: each.getBoundingClientRect() }));
  const seen = [...cards].sort((a, b) => Math.round(a.box.left) - Math.round(b.box.left) || a.box.top - b.box.top);
  return [cards, seen].map((all) => all.map((each) => each.title).join());
}"""


@pytest.mark.parametrize("sizes", [(DESKTOP, PHONE), (PHONE, DESKTOP), (SHORT, (1024, 768))])
def test_the_cards_are_read_in_the_order_they_are_seen_at_each_width(lists_page, sizes):
  opened, expect = lists_page
  page = at(opened, sizes[0], "#/scm/mirrors/billing", safe())
  view = page.locator("nereus-reef-screen:visible")
  expect(view.locator(".nk-subjects-lead .nk-card-title")).to_have_text("Used by2")
  for size in sizes:
    page.set_viewport_size({"width": size[0], "height": size[1]})
    roomy = size == DESKTOP
    page.wait_for_function("(roomy) => document.querySelector('nereus-reef-screen .nk-pane-item').dataset.width === (roomy ? '760' : '')", arg=roomy)
    expect(view.locator(".nk-card-title")).to_have_text(["Used by2", "Fields", "Points at1"] if roomy else ["Used by2", "Points at1", "Fields"])
    read, seen = page.evaluate(SEEN)
    assert read == seen, size


def test_a_card_draws_a_hundred_rows_and_says_how_many_more(lists_page):
  opened, expect = lists_page
  many = [kept("Binding", f"b{at:03}", {"mirror": "billing"}, namespace="tools") for at in range(103)]
  secrets = [kept("Secret", "default.big", {"vault": "default", "keys": [f"k{at}" for at in range(101)]})]
  page = at(opened, DESKTOP, "#/scm/mirrors/billing", {**safe(bindings=(200, {"items": many})), "/v1/safe/secrets": (200, {"items": secrets})})
  view = page.locator("nereus-reef-screen:visible")
  used = view.locator(".nk-subjects-lead .nk-card")
  expect(used.locator(".nk-card-title")).to_have_text("Used by103")
  expect(used.locator(".nk-row")).to_have_count(100)
  expect(used.locator(".nk-card-foot")).to_have_text("And 3 more.")
  page.evaluate("() => { location.hash = '#/safe/secrets/default.big'; }")
  keys = view.locator(".nk-card", has_text="Keys")
  expect(keys.locator(".nk-card-title")).to_have_text("Keys101")
  expect(keys.locator("li")).to_have_count(100)
  view.evaluate("(node) => { node.lang = 'pt-BR'; }")
  expect(keys.locator(".nk-card-foot")).to_have_text("E mais 1.")


def test_the_cards_of_an_item_are_named_in_portuguese(lists_page):
  opened, expect = lists_page
  page = at(opened, DESKTOP, "#/scm/mirrors/billing", safe())
  view = page.locator("nereus-reef-screen:visible")
  view.evaluate("(node) => { node.lang = 'pt-BR'; }")
  expect(view.locator(".nk-card-title")).to_have_text(["Usado por2", "Campos", "Aponta para1"])
  expect(view.locator(".nk-subjects-side .nk-row")).to_have_text(["forgejoA Nereid responsável"])


def test_an_address_that_names_a_namespace_does_not_exist(lists_page):
  opened, expect = lists_page
  page = opened(DESKTOP, "light", api=safe(), start="#/safe/bindings/tools/signer")
  expect(page.locator("#screen .nk-empty:visible")).to_have_text("This page does not exist.")
  expect(page.locator("nereus-reef-screen:visible")).to_have_count(0)


def test_what_uses_an_item_is_read_again_with_it_and_stays_when_that_read_fails(lists_page):
  opened, expect = lists_page
  page = at(opened, DESKTOP, "#/scm/mirrors/billing", safe())
  view = page.locator("nereus-reef-screen:visible")
  rows = view.locator(".nk-subjects-lead .nk-row")
  expect(rows).to_have_count(2)
  again = """async () => {
    const read = new Promise((done) => new PerformanceObserver((list, all) => list.getEntries().some((each) => each.name.endsWith("/safe/bindings")) && (all.disconnect(), done())).observe({ type: "resource" }));
    await Promise.all([read, document.querySelector("nereus-reef-screen").refresh()]);
  }"""
  page.route("**/v1/safe/bindings", lambda route: route.fulfill(status=503, json={}))
  page.evaluate(again)
  expect(rows).to_have_count(2)
  expect(view.locator(".nk-refresh:visible").first).to_contain_text("Updated")
  page.route("**/v1/safe/bindings", lambda route: route.fulfill(status=200, json={"items": BINDINGS[:1]}))
  page.evaluate(again)
  expect(rows).to_have_count(1)


def test_a_kind_with_two_nereids_names_them_and_filters_by_them(lists_page):
  opened, expect = lists_page
  page = at(opened, DESKTOP, "#/safe/bindings", safe())
  view = page.locator("nereus-reef-screen:visible")
  chips = view.get_by_role("group", name="Nereid").get_by_role("button")
  expect(chips).to_have_text(["All", "vaulted", "reference-safe"])
  meta = view.locator(".nk-pane-row-meta")
  expect(meta).to_have_text(["reference-safe · team/gone", "vaulted · default/oauth"])
  chips.nth(2).click()
  expect(meta).to_have_text(["reference-safe · team/gone"])
  expect(chips.nth(2)).to_have_attribute("aria-pressed", "true")
  expect(chips.nth(2)).to_be_focused()
  view.get_by_label("Filter bindings").fill("oauth")
  expect(view.locator(".nk-pane-none")).to_have_text("No binding of reference-safe matches")
  # Another tab starts with no filter.
  page.locator('#reef-tabs [data-own="secrets"]').click()
  expect(view.get_by_role("group", name="Nereid")).to_be_hidden()
  expect(view.locator(".nk-pane-row-name")).to_have_text(["default/oauth", "team/smtp"])
  page.locator('#reef-tabs [data-own="bindings"]').click()
  expect(meta).to_have_count(2)


def test_a_list_is_a_card_of_its_own(lists_page):
  opened, expect = lists_page
  page = at(opened, DESKTOP, "#/safe/secrets/default.oauth", safe())
  view = page.locator("nereus-reef-screen:visible")
  keys = view.locator(".nk-card", has_text="Keys")
  expect(keys.locator(".nk-card-title")).to_have_text("Keys2")
  expect(keys.locator("li")).to_have_text(["client-idGOOGLE_CLIENT_ID", "client-secretGOOGLE_CLIENT_SECRET"])
  view.locator('.nk-pane-row[data-id="team.smtp"]').click()
  expect(keys).to_have_text("KeysIt holds no key.")


@pytest.mark.parametrize("size", [PHONE, DESKTOP])
def test_no_screen_shows_a_namespace(lists_page, size):
  """Owner, 2026-12-24: SAFE's bindings sit in tools and shop."""
  opened, expect = lists_page
  page = at(opened, size, "#/safe/bindings", safe())
  view = page.locator("nereus-reef-screen:visible")
  held = re.compile("tools|shop|namespace", re.IGNORECASE)
  expect(view.locator(".nk-pane-row")).to_have_count(2)
  expect(view).not_to_contain_text(held)
  view.locator('.nk-pane-row[data-id="courier"]').click()
  expect(page).to_have_url(re.compile("#/safe/bindings/courier$"))
  expect(view.locator(".nk-item-title")).to_contain_text("courier")
  expect(view).not_to_contain_text(held)
  view.locator('[data-act="cli"]:visible').first.click()
  dialog = page.get_by_role("dialog")
  expect(dialog).to_contain_text("nereus safe binding get courier")
  expect(dialog).not_to_contain_text("--namespace")
  page.keyboard.press("Escape")
  page.evaluate("() => { location.hash = '#/scm/mirrors/billing'; }")
  expect(view.locator(".nk-subjects-lead .nk-row")).to_have_count(2)
  expect(view.locator(".nk-subjects-lead")).not_to_contain_text(held)


def test_show_yaml_keeps_the_object_s_namespace(lists_page):
  opened, expect = lists_page
  page = at(opened, DESKTOP, "#/safe/bindings/courier", safe())
  page.locator("nereus-reef-screen:visible").get_by_role("button", name="Show YAML").click()
  expect(page.get_by_role("dialog").locator("pre")).to_contain_text("namespace: shop")


def test_a_long_word_of_the_notice_breaks_on_a_phone(lists_page):
  """An address or a name with nowhere to break: cut at the right before, with its end out of reach."""
  opened, expect = lists_page
  long = "a_repository_with_a_very_long_name_and_nowhere_to_break" * 2
  failed = mirror("legacy", "SyncFailed", "False", f"The source answered 404: {long}.git")
  page = at(opened, PHONE, "#/scm/mirrors/legacy", {**api(), "/v1/scm/mirrors": (200, {"items": [failed]})})
  notice = page.locator("nereus-reef-screen:visible .nk-item-head .nk-notice")
  expect(notice).to_contain_text(long)
  ends = notice.evaluate("""(node) => {
    const range = document.createRange();
    range.selectNodeContents(node);
    return [range.getBoundingClientRect().right, node.getBoundingClientRect().right, innerWidth];
  }""")
  assert ends[0] <= ends[1] <= ends[2], ends


@pytest.mark.parametrize("size", [PHONE, SHORT, DESKTOP])
@pytest.mark.parametrize("start", ["#/scm/connections/some", "#/scm/mirrors/legacy", "#/safe/secrets/default.oauth", "#/safe/bindings/signer"])
def test_an_open_item_fits_its_window_and_its_last_card_is_reached(lists_page, size, start):
  opened, expect = lists_page
  page = at(opened, size, start, safe())
  view = page.locator("nereus-reef-screen:visible")
  page.wait_for_function("() => document.documentElement.scrollWidth <= innerWidth && [...document.querySelectorAll('nereus-reef-screen .nk-pane-item')].every((pane) => pane.scrollWidth <= pane.clientWidth)")
  about = view.locator(".nk-about > div").last
  about.scroll_into_view_if_needed()
  expect(about).to_be_in_viewport(ratio=1)
  # A row takes a finger.
  page.wait_for_function("() => [...document.querySelectorAll('nereus-reef-screen a.nk-row')].every((row) => !row.checkVisibility() || row.offsetHeight >= 44)")


@pytest.mark.parametrize("locale, words", [("en", "This Reef has no screen yet: use it with the CLI."), ("pt-BR", "Este Reef ainda não tem tela: use pela CLI.")])
@pytest.mark.parametrize("size", [PHONE, SHORT, DESKTOP])
def test_an_installed_reef_with_no_screen_says_so_with_its_command(lists_page, size, locale, words):
  opened, expect = lists_page
  page = opened(size, "light", api=api(), start="#/edge/domains/x")
  view = page.locator("nereus-reef-bare")
  expect(view).to_be_visible()
  view.evaluate("(node, lang) => { node.lang = lang; }", locale)
  expect(view.locator("h2")).to_have_text(words)
  expect(page.locator("#app-title")).to_have_text("Edge")
  expect(page.locator("#reef-tabs [data-own]:visible")).to_have_count(0)
  view.get_by_role("button").click()
  expect(page.get_by_role("dialog")).to_contain_text(re.compile(r"nereus edge \\?\s*--help"))
  page.keyboard.press("Escape")
  # From there to a Reef that has one, and to one that is not installed.
  page.evaluate("() => { location.hash = '#/scm/mirrors'; }")
  expect(page.locator("nereus-reef-screen .nk-pane-row").first).to_be_visible()
  expect(view).to_be_hidden()
  page.evaluate("() => { location.hash = '#/registry'; }")
  expect(page.locator("#screen .nk-empty:visible")).to_have_text("This page does not exist.")


# The names of the pictures, written out: test_split_baselines.py reads what each screen has.
@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("size", [PHONE, DESKTOP])
@pytest.mark.parametrize("name, start, answer", [
  ("reef-screen", "#/scm/mirrors", None),
  ("reef-screen-item", "#/scm/mirrors/legacy", None),
  ("reef-screen-empty", "#/scm/mirrors", (200, {"items": []})),
  ("reef-screen-refused", "#/scm/mirrors", (403, {"error": {"code": "Forbidden", "message": "no"}})),
  ("reef-screen-unserved", "#/scm/mirrors", "unserved"),
  ("reef-screen-connection", "#/scm/connections/some", None),
  ("reef-screen-used", "#/safe/secrets/default.oauth", "safe"),
])
def test_the_screen_matches_its_baseline(lists_page, name, start, answer, size, scheme):
  opened, _ = lists_page
  # The notice of a kind nobody looks after gives its command to an administrator alone.
  person = {**navigation.ANA, "administrator": answer == "unserved"}
  page = at(opened, size, start, unserved("nereid", "forgejo") if answer == "unserved" else safe() if answer == "safe" else api(answer), scheme, person)
  baseline.matches(page, lists.name_of(name, size, scheme))
