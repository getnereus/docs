"""The one screen of every Reef (#3786, nds/patterns/reef-screen, ADR 0022) in the real portal: the scm Reef's Mirrors, drawn by
static/reef-screen.js from the declaration this repository ships (reefs/scm/screen.yaml), on a stand-in API. The list and
its item on a phone (390 x 844) and on a desktop, each state's words, what a contract or an object that lies cannot do, both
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
PHONE, DESKTOP = (390, 844), (1440, 900)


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


def api(answer=None, screen=SCREEN, served=True):
  return {"/v1/screens": (200, {"items": [], "reefs": [
    {"name": "edge", "icon": "web", "kinds": {}},
    {"name": "scm", "icon": "account-tree", "screen": screen, "kinds": {"mirrors": {"kind": "Mirror", "owner": False, "served": served}}},
  ]}), "/v1/scm/mirrors": (200, {"items": MIRRORS}) if answer is None else answer}


def answer_now(page, code, body):
  """What the API answers from here on."""
  page.route("**/v1/scm/mirrors", lambda route: route.fulfill(status=code, json=body))


def at(opened, size, start="#/scm/mirrors", answers=None, scheme="light"):
  page = opened(size, scheme, api=answers or api(), start=start)
  page.locator("nereus-reef-screen .nk-split:not([data-loading])").wait_for()
  return page


def test_the_menu_opens_the_reef_on_its_own_address_and_a_reef_with_no_screen_is_not_there_yet(lists_page):
  opened, expect = lists_page
  page = opened(DESKTOP, "light", api=api())
  expect(page.locator('#tabs [data-tab="scm"] .label')).to_have_text("SCM")
  expect(page.locator('#tabs [data-tab="edge"]')).to_have_count(0)
  page.locator('#tabs [data-tab="scm"]').click()
  expect(page.locator("nereus-reef-screen .nk-pane-row")).to_have_count(4)
  expect(page).to_have_url(re.compile("#/scm/mirrors$"))
  expect(page.locator('#reef-tabs [data-own="mirrors"]')).to_have_text("Mirrors4")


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
  expect(screen.locator(".nk-pairs dt")).to_have_text(["Name", "Source", "Pulled every", "Copy", "Branch", "Commit", "Last pull", "Mandate", "Created", "State"])
  expect(screen.locator(".nk-pairs dd").nth(5)).to_have_text(COMMIT)
  expect(screen.locator(".nk-item-head .nk-notice")).to_be_hidden()
  link = screen.locator(".nk-pairs a")
  expect(link).to_have_attribute("href", "https://git.example.com/acme/billing.git")
  expect(link).to_have_attribute("rel", "noopener noreferrer")


def test_a_mirror_that_failed_says_why_and_one_with_no_pull_says_so(lists_page):
  opened, expect = lists_page
  page = at(opened, DESKTOP, "#/scm/mirrors/legacy")
  notice = page.locator("nereus-reef-screen .nk-item-head .nk-notice")
  expect(notice).to_have_text("SyncFailed. The source answered 404: https://git.example.com/acme/legacy.git")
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
  page.locator("nereus-reef-screen .nk-pane-list .nk-refresh button").last.click()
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


@pytest.mark.parametrize("admin, lang, words", [
  (False, "en", "Nothing looks after Mirrors here yet: ask an administrator."), (False, "pt-BR", "Ninguém cuida de Mirrors aqui ainda: peça a um administrador."),
  (True, "en", "Nothing looks after Mirrors here yet."), (True, "pt-BR", "Ninguém cuida de Mirrors aqui ainda."),
])
def test_a_kind_nobody_looks_after_shows_its_objects_under_a_notice(lists_page, admin, lang, words):
  """The owner's words (2026-12-24); an administrator also gets the command that installs a Nereid, with no Nereid named."""
  opened, expect = lists_page
  person = {**navigation.ANA, "groups": ["nereus-admins"] if admin else ["shop"], "administrator": admin}
  page = opened(DESKTOP, "light", api=api(served=False), start="#/scm/mirrors", person=person)
  screen = page.locator("nereus-reef-screen")
  expect(screen.locator(".nk-pane-row")).to_have_count(4)
  page.evaluate("(lang) => { document.querySelector('nereus-reef-screen').lang = lang; }", lang)
  notice = screen.locator(".nk-reef-unserved")
  expect(notice.locator("span").first).to_have_text(words)
  expect(notice.locator("button")).to_have_count(1 if admin else 0)
  if admin:
    notice.locator("button").click()
    expect(page.locator("dialog[open] pre")).to_contain_text(re.compile(r"nereus nereid apply <nereid> \\\s+--reef scm"))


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
  page.locator('#tabs [data-tab="scm"]').click()
  expect(page.locator("nereus-reef-screen .nk-pane-row")).to_have_count(4)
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
    screen.api = { get: () => new Promise((done) => window.answers.push(done)) };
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
  expect(page.locator("nereus-reef-screen .nk-pane-row")).to_have_count(4)
  expect(page).to_have_url(re.compile("#/scm/mirrors$"))
  # The same from an item of it.
  page.locator('nereus-reef-screen .nk-pane-row[data-id="legacy"]').click()
  expect(page).to_have_url(re.compile("#/scm/mirrors/legacy$"))
  page.evaluate("(hash) => { location.hash = hash; }", address)
  expect(page.locator("nereus-reef-screen .nk-split")).to_have_attribute("data-pane", "list")
  expect(page).to_have_url(re.compile("#/scm/mirrors$"))


def test_the_screen_follows_the_language(lists_page):
  opened, expect = lists_page
  page = at(opened, DESKTOP)
  page.evaluate("() => document.querySelector('nereus-reef-screen').lang = 'pt-BR'")
  screen = page.locator("nereus-reef-screen")
  expect(screen.locator(".nk-pairs dt").nth(1)).to_have_text("Origem")
  expect(screen.locator(".nk-pane-row .nk-state-chip")).to_have_text(["Pronto", "Falhou", "Sincronizando", "Pronto"])
  expect(screen.get_by_role("button", name="Mostrar o YAML")).to_be_visible()


def test_a_contract_and_an_object_that_lie_run_nothing_and_link_nowhere(lists_page):
  """OWASP A03: markup is text, a javascript: or a dressed address is no link, a path to a prototype finds nothing."""
  opened, expect = lists_page
  bad = '<img src=x onerror="document.title=1">'
  screen = copy.deepcopy(SCREEN)
  kind = screen["kinds"][0]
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
  expect(view.locator(".nk-pairs dt", has_text=bad)).to_have_count(1)
  expect(view.locator(".nk-pairs dt", has_text="Proto")).to_have_count(0)
  expect(view.locator("img, .nk-pairs a")).to_have_count(0)
  view.locator('.nk-pane-row[data-id="dressed"]').click()
  expect(view.locator(".nk-item-title")).to_contain_text("dressed")
  expect(view.locator(".nk-pairs a")).to_have_count(0)
  expect(page.locator("#reef-tabs [data-own]")).to_have_count(1)
  assert "1" != page.title()


# The names of the pictures, written out: test_split_baselines.py reads what each screen has.
@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("size", [PHONE, DESKTOP])
@pytest.mark.parametrize("name, start, answer", [
  ("reef-screen", "#/scm/mirrors", None),
  ("reef-screen-item", "#/scm/mirrors/legacy", None),
  ("reef-screen-empty", "#/scm/mirrors", (200, {"items": []})),
  ("reef-screen-refused", "#/scm/mirrors", (403, {"error": {"code": "Forbidden", "message": "no"}})),
  ("reef-screen-unserved", "#/scm/mirrors", "unserved"),
])
def test_the_screen_matches_its_baseline(lists_page, name, start, answer, size, scheme):
  opened, _ = lists_page
  page = at(opened, size, start, api(served=False) if answer == "unserved" else api(answer), scheme)
  baseline.matches(page, lists.name_of(name, size, scheme))
