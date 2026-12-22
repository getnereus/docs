"""Edit Environment's Serves card (#3296, step 8 of the journey #3289), in the real portal (index.html, app.js,
serves.js, context.js, actions.js, kit.css, app.css) on the stand-in API of test_organizations_browser.py: the sheet takes
the Projects an Environment serves through the Serves card New environment shows, never a text box; it starts on the
Projects it serves; Change opens the context panel in its multi mode over the sheet, and each tick draws the card and the
edited object again; before Save it warns which Projects stop deploying there; one Project is sent as spec.owner, two or
more as spec.serves with no owner (the API computes it, ADR 0041); one that served Projects keeps one at least. The
active Project stays as it was. Skips when there is no browser."""
import copy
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


org = load("organizations_browser", HERE / "test_organizations_browser.py")
still_page = org.still_page
PAY, CHECKOUT, NOW = org.PAY, org.CHECKOUT, org.NOW
ENV = "/v1/environment/environments"


def edit_stand():
  """tree_stand's Environments (pay-dev for payments, checkout-dev for checkout), each read one by one as the API answers
  it ({"object": ...}), and a PUT answered."""
  stand = org.tree_stand()
  for item in stand.reads[ENV][1]["items"]:
    stand.reads[f"{ENV}/{item['metadata']['name']}"] = (200, {"object": item})
  stand.answers[("PUT", f"{ENV}/checkout-dev")] = (200, {"result": "configured"})
  return stand


def edit_sheet(page, env, lang="en"):
  page.evaluate(f"() => {{ window.location.hash = '#/environments/{env}'; }}")
  page.locator("#env-name").filter(has_text=env).wait_for()
  page.locator("#env-more").click()
  page.locator(".nk-menu .nk-menu-item", has_text="Edit").click()
  return page.locator(".nk-sheet").filter(has_text=f"{'Edit' if lang == 'en' else 'Editar'} {env}")


def many_panel(page):
  return page.locator('#context-panel[data-for="many"]')


@pytest.mark.parametrize("size", [org.PHONE, org.DESK])
def test_edit_environment_takes_its_projects_through_the_serves_card(still_page, size):
  opened, expect = still_page
  stand = edit_stand()
  page = opened(stand, size, "light", NOW, "#/environments")
  expect(page.locator("#environments .nk-pane-row-name")).to_have_count(3)
  # payments is the active Project.
  panel = org.open_panel(page)
  panel.locator(f'.nk-pick-choose[data-id="{PAY}"]').click()
  expect(page.locator('#context-crumb [aria-current="true"] .context-part-name')).to_have_text("payments")
  sheet = edit_sheet(page, "checkout-dev")
  # No text box and no single-Project field: the Serves card, on the Project it serves.
  expect(sheet.locator('input[name="project"]')).to_have_count(0)
  expect(sheet.locator(".nk-pfield")).to_have_count(0)
  card = sheet.locator(".env-srv-card")
  expect(card.locator(".env-srv-title")).to_have_text("1 Project")
  expect(card.locator(".env-srv-row .env-srv-path")).to_have_text(["checkout"])
  expect(sheet.locator(".env-srv-warn")).to_be_hidden()
  # Change: the context panel in its multi mode, over the sheet, checkout ticked.
  change = sheet.locator(".env-srv-foot [data-act='change']")
  change.click()
  chooser = many_panel(page)
  expect(chooser.locator(".nk-sheet-title")).to_have_text("Projects it serves")
  expect(chooser.locator(f'.nk-pick-choose[data-id="{CHECKOUT}"]')).to_have_attribute("aria-checked", "true")
  # Escape closes the panel only: the sheet stays, and the focus is back on Change.
  page.keyboard.press("Escape")
  expect(chooser).to_have_count(0)
  expect(sheet).to_be_visible()
  expect(change).to_be_focused()
  # payments ticked, checkout unticked: the card, the warning and the edited object follow each tick.
  change.click()
  chooser.locator(f'.nk-pick-choose[data-id="{PAY}"]').click()
  expect(card.locator(".env-srv-title")).to_have_text("2 Projects")
  expect(sheet.locator(".env-srv-warn")).to_be_hidden()
  chooser.locator(f'.nk-pick-choose[data-id="{CHECKOUT}"]').click()
  chooser.locator(".nk-picker-done").click()
  expect(chooser).to_have_count(0)
  expect(card.locator(".env-srv-row .env-srv-path")).to_have_text(["payments"])
  expect(card.locator(".env-srv-tag")).to_have_text("active")
  expect(sheet.locator(".env-srv-warn")).to_have_text("Stop deploying here once saved: checkout.")
  sheet.locator('[data-act="yaml"]').click()
  expect(page.locator(".nk-cli .nk-term pre")).to_contain_text(f"    id: {PAY}")
  page.keyboard.press("Escape")
  expect(page.locator(".nk-cli")).to_have_count(0)
  # Only for this form: the active Project stays payments.
  expect(page.locator('#context-crumb [aria-current="true"] .context-part-name')).to_have_text("payments")
  sheet.locator('[data-act="ok"]').click()
  expect(page.locator(".nk-snack")).to_contain_text("environments/checkout-dev configured")
  spec = stand.sent("PUT", f"{ENV}/checkout-dev")[-1]["spec"]
  assert spec["owner"] == {"kind": "Project", "id": PAY}
  assert "serves" not in spec


COPY = "Object.defineProperty(navigator, 'clipboard', { configurable: true, value: { writeText: async (text) => { document.body.dataset.wrote = text; } } })"
EDIT_WORDS = {
  "en": {"yaml": "Show YAML", "cli": "Show CLI command", "title": "checkout-dev as code", "view": "What to show", "copied": "Copied",
         "file": "The file: what Save applies, as the CLI takes it.", "runs": "The portal runs the same as this command.",
         "refused": "Save refuses the form until the expiry typed is valid.", "kept": "# checkout-dev.yaml: the expiry typed is not valid, so the current one is kept here"},
  "pt-BR": {"yaml": "Mostrar o YAML", "cli": "Mostrar o comando da CLI", "title": "checkout-dev como código", "view": "O que mostrar", "copied": "Copiado",
            "file": "O arquivo: o que o Save aplica, como a CLI o recebe.", "runs": "O portal faz o mesmo que este comando.",
            "refused": "O Save recusa o formulário até a validade digitada ser válida.", "kept": "# checkout-dev.yaml: a validade digitada não é válida, então a atual fica aqui"},
}


@pytest.mark.parametrize("size,lang,scheme", [(org.PHONE, "en", "light"), (org.DESK, "en", "light"), (org.PHONE, "pt-BR", "dark"), (org.DESK, "pt-BR", "dark")])
def test_the_yaml_and_the_command_show_only_behind_their_buttons(still_page, size, lang, scheme):
  """#3409: the sheet draws neither; each button opens the one modal on its view, the YAML highlighted and read from the
  fields when pressed, the two views switched inside it; Copy copies the text shown."""
  opened, expect = still_page
  words = EDIT_WORDS[lang]
  page = opened(edit_stand(), size, scheme, NOW, "#/environments")
  if lang != "en":
    page.locator(f'[data-language="{lang}"]').first.dispatch_event("click")
  expect(page.locator("#environments .nk-pane-row-name")).to_have_count(3)
  page.evaluate(COPY)
  sheet = edit_sheet(page, "checkout-dev", lang)
  yaml, cli = sheet.locator('[data-act="yaml"]'), sheet.locator('[data-act="cli"]')
  expect(yaml).to_have_text(words["yaml"])
  expect(cli).to_have_text(words["cli"])
  expect(sheet).not_to_contain_text("apiVersion")
  expect(sheet).not_to_contain_text("nereus environment apply")
  expect(page.locator("pre:visible")).to_have_count(0)
  org.baseline.assert_no_overflow(page)
  org.navigation.shot(page, f"3409-sheet-{size[0]}-{lang}")
  # Show YAML: the modal on the YAML, its file's name in the bar, the focus on Copy.
  yaml.click()
  modal = page.locator(".nk-cli")
  pre, views = modal.locator(".nk-term pre"), modal.locator(".nk-cli-views button")
  expect(modal.locator(".nk-cli-title")).to_have_text(words["title"])
  expect(modal.locator(".nk-cli-hint")).to_have_text(words["file"])
  expect(modal.locator(".nk-cli-views")).to_have_attribute("aria-label", words["view"])
  expect(views).to_have_text(["YAML", "CLI"])
  expect(views.nth(0)).to_have_attribute("aria-pressed", "true")
  expect(modal.locator(".nk-term-where")).to_have_text("checkout-dev.yaml")
  expect(modal.locator('[data-act="copy"]')).to_be_focused()
  expect(pre).to_contain_text(f"apiVersion: environment.getnereus.dev/v1alpha1\nkind: Environment\nmetadata:\n  name: checkout-dev\nspec:\n  owner:\n    kind: Project\n    id: {CHECKOUT}\n")
  expect(pre.locator(".nk-term-comment")).to_have_count(1)
  expect(pre.locator(".nk-term-key").first).to_have_text("apiVersion")
  expect(pre.locator(".nk-term-value", has_text="checkout-dev")).to_have_count(1)
  org.baseline.assert_no_overflow(page)
  org.navigation.shot(page, f"3409-yaml-{size[0]}-{lang}")
  modal.locator('[data-act="copy"]').click()
  expect(modal.locator('[data-act="copy"]')).to_have_text(words["copied"])
  org.until(page, "() => document.body.dataset.wrote === document.querySelector('.nk-cli .nk-term pre').textContent")
  # The other view, in the same modal: the command, and Copy copies it, less the prompt.
  views.nth(1).click()
  expect(views.nth(1)).to_have_attribute("aria-pressed", "true")
  expect(views.nth(0)).to_have_attribute("aria-pressed", "false")
  expect(modal.locator(".nk-cli-hint")).to_have_text(words["runs"])
  expect(modal.locator(".nk-term-where")).to_have_text("~")
  expect(pre).to_have_text("$ nereus environment apply \\\n    --from-file checkout-dev.yaml")
  org.navigation.shot(page, f"3409-cli-{size[0]}-{lang}")
  modal.locator('[data-act="copy"]').click()
  expect(page.locator("body")).to_have_attribute("data-wrote", "nereus environment apply \\\n    --from-file checkout-dev.yaml")
  # The focus stays inside; Escape closes the modal only and gives the focus back to the button that opened it.
  for _ in range(6):
    page.keyboard.press("Tab")
    org.until(page, "() => Boolean(document.activeElement.closest('.nk-cli'))")
  page.keyboard.press("Escape")
  expect(modal).to_have_count(0)
  expect(sheet).to_be_visible()
  expect(yaml).to_be_focused()
  # A field changed: the YAML follows it when the button is pressed again.
  sheet.locator('[data-expiry="never"]').click()
  yaml.click()
  expect(pre).not_to_contain_text("expires:")
  page.keyboard.press("Escape")
  expect(modal).to_have_count(0)
  sheet.locator('[name="expires"]').fill("30d")
  yaml.click()
  expect(pre).to_contain_text("  expires: ")
  page.keyboard.press("Escape")
  expect(modal).to_have_count(0)
  # An expiry it cannot read, which Save refuses: the file keeps the current one and says so, never "what Save applies".
  sheet.locator('[name="expires"]').fill("soon")
  yaml.click()
  expect(pre.locator(".nk-term-comment")).to_have_text(words["kept"])
  expect(modal.locator(".nk-cli-hint")).to_have_text(words["refused"])
  page.keyboard.press("Escape")
  expect(modal).to_have_count(0)
  sheet.locator('[name="expires"]').fill("30d")
  yaml.click()
  expect(modal.locator(".nk-cli-hint")).to_have_text(words["file"])
  page.keyboard.press("Escape")
  expect(modal).to_have_count(0)
  # Show CLI command: the same modal on its other view.
  cli.click()
  expect(views.nth(1)).to_have_attribute("aria-pressed", "true")
  expect(pre).to_contain_text("--from-file checkout-dev.yaml")
  page.keyboard.press("Escape")
  expect(cli).to_be_focused()


def test_two_projects_are_sent_as_serves_and_none_left_is_refused(still_page):
  opened, expect = still_page
  stand = edit_stand()
  page = opened(stand, org.DESK, "light", NOW, "#/environments")
  expect(page.locator("#environments .nk-pane-row-name")).to_have_count(3)
  sheet = edit_sheet(page, "checkout-dev")
  card = sheet.locator(".env-srv-card")
  change = sheet.locator(".env-srv-foot [data-act='change']")
  # None left: the card says so, and Save is refused with the reason, on Change.
  change.click()
  chooser = many_panel(page)
  chooser.locator(f'.nk-pick-choose[data-id="{CHECKOUT}"]').click()
  chooser.locator(".nk-picker-done").click()
  expect(card.locator(".env-srv-title")).to_have_text("No Project")
  expect(sheet.locator(".env-srv-warn")).to_have_text("Stop deploying here once saved: checkout.")
  sheet.locator('[data-act="ok"]').click()
  expect(sheet.locator(".env-srv-missing")).to_be_visible()
  expect(change).to_be_focused()
  assert not stand.sent("PUT", f"{ENV}/checkout-dev")
  # The YAML of a form Save refuses never says it is what Save applies (#3409).
  sheet.locator('[data-act="yaml"]').click()
  expect(page.locator(".nk-cli .nk-term-comment")).to_have_text("# checkout-dev.yaml: no Project chosen, so Save does not apply it")
  expect(page.locator(".nk-cli-hint")).to_have_text("Save refuses the form until it serves a Project.")
  page.keyboard.press("Escape")
  expect(page.locator(".nk-cli")).to_have_count(0)
  # checkout and payments: spec.serves by id, no owner written (the API computes it); nothing stops deploying.
  change.click()
  chooser.locator(f'.nk-pick-choose[data-id="{CHECKOUT}"]').click()
  chooser.locator(f'.nk-pick-choose[data-id="{PAY}"]').click()
  chooser.locator(".nk-picker-done").click()
  expect(card.locator(".env-srv-title")).to_have_text("2 Projects")
  expect(card.locator(".env-srv-line")).to_have_text("checkout, payments")
  expect(sheet.locator(".env-srv-warn")).to_be_hidden()
  expect(sheet.locator(".env-srv-missing")).to_be_hidden()
  sheet.locator('[data-act="ok"]').click()
  expect(page.locator(".nk-snack")).to_contain_text("environments/checkout-dev configured")
  spec = stand.sent("PUT", f"{ENV}/checkout-dev")[-1]["spec"]
  assert spec["serves"] == [{"kind": "Project", "id": CHECKOUT}, {"kind": "Project", "id": PAY}]
  assert "owner" not in spec


def test_the_detail_cards_edit_opens_the_sheet_on_its_change(still_page):
  opened, expect = still_page
  stand = edit_stand()
  page = opened(stand, org.DESK, "light", NOW, "#/environments/checkout-dev")
  page.locator("#env-name").filter(has_text="checkout-dev").wait_for()
  page.locator("#env-serves-edit").click()
  sheet = page.locator(".nk-sheet").filter(has_text="Edit checkout-dev")
  expect(sheet.locator(".env-srv-foot [data-act='change']")).to_be_focused()


def deploys(*ids):
  """The one Environment's deployers as the API answers them (#3444): each Project bound."""
  return [{"project": each, "name": each, "state": "bound", "binding": "env-deployer-x", "team": each} for each in ids]


class Listed(dict):
  """The stand's reads, where GET of the Environments list, and of checkout-dev with its deployers, answer as the API did
  when that read arrived: before the edit while no PUT came before it, saved after. The portal asks a path again only
  once its answer on its way has come back, so the last GET of a path sent is the one being answered."""

  def __init__(self, stand, before, after):
    super().__init__(stand.reads)
    self.stand, self.before, self.after = stand, before, after
    # Set by a test: a read of the list from before the PUT fails (the API unreachable for it).
    self.refusing = False

  def saved(self, path):
    order = [(method, at) for method, at, _ in self.stand.requests if (method, at) in (("GET", path), ("PUT", f"{ENV}/checkout-dev"))]
    last = max(index for index, each in enumerate(order) if each == ("GET", path))
    return ("PUT", f"{ENV}/checkout-dev") in order[:last]

  def __getitem__(self, path):
    if path == ENV:
      if self.saved(path):
        return 200, {"items": self.after}
      return (503, {"error": {"code": "Unavailable", "message": "the API did not answer"}}) if self.refusing else (200, {"items": self.before})
    if path == f"{ENV}/checkout-dev":
      items, ids = (self.after, (CHECKOUT, PAY)) if self.saved(path) else (self.before, (CHECKOUT,))
      return 200, {"object": next(each for each in items if each["metadata"]["name"] == "checkout-dev"), "deployers": deploys(*ids)}
    return super().__getitem__(path)


@pytest.mark.parametrize("stale", ["answered", "refused"])
def test_after_save_the_detail_shows_the_saved_object_at_once_and_a_read_from_before_never_draws_over_it(still_page, stale):
  """#3538: Save applies the PUT's answer (the object saved) to the detail and its Serves card at once, with the footer's
  time, and reads its deployers again for the Project added; a read of the list asked before the PUT, held until after
  the save, is dropped, answered or refused, and the list read again."""
  opened, expect = still_page
  stand = edit_stand()
  before = stand.reads[ENV][1]["items"]
  after = copy.deepcopy(before)
  saved = next(each for each in after if each["metadata"]["name"] == "checkout-dev")
  saved["spec"]["serves"] = [{"kind": "Project", "id": CHECKOUT}, {"kind": "Project", "id": PAY}]
  stand.answers[("PUT", f"{ENV}/checkout-dev")] = (200, {"result": "configured", "existed": True, "object": saved})
  stand.reads = Listed(stand, before, after)
  page = opened(stand, org.DESK, "light", NOW, "#/environments/checkout-dev")
  page.locator("#env-name").filter(has_text="checkout-dev").wait_for()
  title = page.locator("#env-serves-title")
  expect(title).to_have_text("Serves · 1 Project")
  tags = page.locator("#env-serves .env-deploy")
  expect(tags).to_have_count(1)
  # Any "2" the card's title shows from here, then any "1" after it, or the list's error shown at all: the saved object
  # drawn over by an older answer.
  page.evaluate("""() => {
    const title = document.getElementById("env-serves-title");
    const error = document.getElementById("env-error");
    new MutationObserver(() => {
      if (!error.hidden) { document.body.dataset.drawnOver = "error"; }
      else if (title.textContent.includes("2 Projects")) { document.body.dataset.savedSeen = "yes"; }
      else if (document.body.dataset.savedSeen === "yes") { document.body.dataset.drawnOver = title.textContent; }
    }).observe(document.getElementById("env-split"), { childList: true, characterData: true, subtree: true, attributes: true });
  }""")
  # A read of the list asked now, before the PUT, held until the save is drawn.
  held = stand.hold_once("GET", ENV)
  stand.reads.refusing = stale == "refused"
  asked = len(stand.got(ENV))
  page.locator("#env-refresh").dispatch_event("click")
  expect(page.locator("#env-refresh")).to_have_attribute("aria-busy", "true")
  sheet = edit_sheet(page, "checkout-dev")
  sheet.locator(".env-srv-foot [data-act='change']").click()
  chooser = many_panel(page)
  chooser.locator(f'.nk-pick-choose[data-id="{PAY}"]').click()
  chooser.locator(".nk-picker-done").click()
  expect(sheet.locator(".env-srv-card .env-srv-title")).to_have_text("2 Projects")
  sheet.locator('[data-act="ok"]').click()
  expect(page.locator(".nk-snack")).to_contain_text("environments/checkout-dev configured")
  # At once, while the read from before is still held: the saved object, its two Projects.
  expect(title).to_have_text("Serves · 2 Projects", timeout=1500)
  # The deployers of both, read again for the saved object, never only the one it had.
  expect(tags).to_have_text(["Deploys", "Deploys"])
  # The held read answers the object before the edit: dropped, and the list read again, which answers the saved one.
  held.set()
  org.until(page, f"() => document.getElementById('env-refresh').getAttribute('aria-busy') === 'false'")
  expect(title).to_have_text("Serves · 2 Projects")
  assert len(stand.got(ENV)) >= asked + 2
  expect(page.locator("body")).not_to_have_attribute("data-drawn-over", re.compile("."))


EVENTS = "/v1/environment/events"
EVENT_REFUSALS = [
  ("404", (404, {}), {"en": "The API has no events to read here", "pt-BR": "A API não tem eventos para ler aqui"}),
  ("403", (403, {}), {"en": "You are not allowed to read the events", "pt-BR": "Você não pode ler os eventos"}),
  ("403-says", (403, {"error": {"code": "Forbidden", "message": "only an administrator may read the events"}}), {"en": "only an administrator may read the events", "pt-BR": "only an administrator may read the events"}),
  ("500", (500, {}), {"en": "The API failed while reading them", "pt-BR": "A API falhou ao lê-los"}),
  ("none", None, {"en": "The API could not be reached", "pt-BR": "Não foi possível falar com a API"}),
]


@pytest.mark.parametrize("lang", ["en", "pt-BR"])
@pytest.mark.parametrize("case,answer,words", EVENT_REFUSALS, ids=[each[0] for each in EVENT_REFUSALS])
def test_the_events_sheet_says_in_words_why_the_events_could_not_be_read_never_a_path_and_a_code(still_page, case, answer, words, lang):
  """#3699: a refusal, a failure or no answer says what happened in the person's language, with Try again that reads again."""
  opened, expect = still_page
  stand = edit_stand()
  if answer:
    stand.reads[EVENTS] = answer
  page = opened(stand, org.PHONE, "light", NOW, "#/environments")
  if lang != "en":
    page.locator(f'[data-language="{lang}"]').first.dispatch_event("click")
  if not answer:
    page.route(re.compile(r".*/v1/environment/events.*"), lambda route: route.abort())
  expect(page.locator("#environments .nk-pane-row-name")).to_have_count(3)
  page.evaluate("() => { window.location.hash = '#/environments/checkout-dev'; }")
  page.locator("#env-name").filter(has_text="checkout-dev").wait_for()
  page.locator("#env-more").click()
  page.locator(".nk-menu .nk-menu-item", has_text="Events").click()
  sheet = page.locator(".nk-sheet")
  said = sheet.locator(".env-events")
  expect(said).to_contain_text(words[lang])
  text = said.inner_text()
  assert "/v1" not in text and not re.search(r"\b\d{3}\b", text), text
  retry = sheet.locator(".env-events-retry")
  expect(retry).to_have_text("Try again" if lang == "en" else "Tentar de novo")
  if answer:
    stand.reads[EVENTS] = (200, {"items": []})
    retry.click()
    expect(said).to_contain_text("No events in the last 2 hours." if lang == "en" else "Nenhum evento nas últimas 2 horas.")
    expect(retry).to_be_hidden()


def test_a_user_disabled_while_the_portal_is_open_gets_the_full_screen_from_the_events_sheet_too(still_page):
  """#3699 keeps #3333's rule: a read refused UserDisabled shows the full screen that says so, not only a line in the sheet."""
  opened, expect = still_page
  stand = edit_stand()
  message = "your account is disabled: ask an administrator"
  stand.reads[EVENTS] = (403, {"error": {"code": "UserDisabled", "message": message}})
  page = opened(stand, org.PHONE, "light", NOW, "#/environments")
  expect(page.locator("#environments .nk-pane-row-name")).to_have_count(3)
  page.evaluate("() => { window.location.hash = '#/environments/checkout-dev'; }")
  page.locator("#env-name").filter(has_text="checkout-dev").wait_for()
  page.locator("#env-more").click()
  page.locator(".nk-menu .nk-menu-item", has_text="Events").click()
  expect(page.locator("#reason")).to_have_text(message)
