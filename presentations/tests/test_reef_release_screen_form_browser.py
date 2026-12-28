"""Create and Edit of the release Reef's kinds in the real portal (#3729, #3786), from the forms this repository ships
(cli/src/nereus/interfaces/release/screen.yaml): a Release, a Source, a Repository and a Target are made from the + and changed by Edit, what the
form does not ask for stays, and what takes away what runs, or sends a secret elsewhere, asks for the name first. A Target asks for no namespace.
The stand-in API is the forms' own (test_reef_screen_form_browser.py), which also holds what a form does for any Reef; the objects are
those of test_reef_release_screen_browser.py. test_reef_catalog_screen_form_browser.py takes its helpers from here. In English and in
Portuguese, at 390 x 844, 412 x 640 and 1440 x 900. NEREUS_SHOTS=<folder> keeps a picture of each form. Skips when there is no browser."""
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


forms = load("reef_screen_form_browser", HERE / "test_reef_screen_form_browser.py")
release = load("reef_release_screen_browser", HERE / "test_reef_release_screen_browser.py")
lists_page = forms.lists_page
PHONE, SHORT, DESKTOP, SIZES = forms.PHONE, forms.SHORT, forms.DESKTOP, forms.SIZES
LANGUAGES = ["en", "pt-BR"]
SCREEN_AT, DIALOG = release.SCREEN_AT, "dialog.nk-dialog"
WORDS = {
  "en": {"new": "New {}", "edit": "Edit {}", "ask": "Change {}?", "created": "{} created", "saved": "{} saved", "name": "Lowercase letters, digits and '-'.", "locked": "It cannot change."},
  "pt-BR": {"new": "Criar {}", "edit": "Editar {}", "ask": "Alterar {}?", "created": "Item criado: {}", "saved": "Item salvo: {}", "name": "Letras minúsculas, dígitos e '-'.", "locked": "Este campo não muda."},
}
LATER = {"kept": [1, 2]}
TEXT = {"type": "string", "required": True}
# What GET /v1/screens says of each form, from the CRDs: held by cli/tests/test_reef_screen.py.
JOINED = {
  "releases": {"source": TEXT, "target": TEXT},
  "sources": {"repository": TEXT, "chart": TEXT, "version": TEXT},
  "repositories": {"type": {**TEXT, "enum": ["http", "oci", "git"]}, "url": TEXT},
  "targets": {"environment": {"type": "string", "required": False}},
}
ENVIRONMENTS = [{"apiVersion": "environment.getnereus.dev/v1alpha1", "kind": "Environment", "metadata": {"name": name, "uid": f"uid-{name}", "creationTimestamp": "2026-12-01T10:00:00Z"},
                 "spec": {"owner": {"kind": "Team", "id": "payers"}}, "status": {"conditions": [{"type": "Ready", "status": "True", "reason": "Ready", "message": ""}]}} for name in ("dev", "staging")]
VALUES = {"replicas": 2, "admin": {"user": "ops"}}
# A form's kind: its words by language, what a new one is given, and a change with what it asks before it is sent.
CASES = {
  "releases": {
    "one": {"en": "release", "pt-BR": "release"}, "labels": {"en": ["Name", "Source", "Target"], "pt-BR": ["Nome", "Source", "Target"]},
    "helps": {"en": ["Only the CLI gives the chart other values."], "pt-BR": ["Só a CLI dá outros valores ao chart."]},
    "create": {"name": "grafana-two", "pick": {1: "grafana", 2: "identity"}, "spec": {"sourceRef": {"name": "grafana"}, "targetRef": {"name": "identity"}},
               "command": "nereus release create grafana-two --source grafana --target identity"},
    "edit": {"name": "grafana", "stored": {"mandate": "flux", "values": VALUES, "secrets": ["default/grafana"]}, "pick": {2: "identity"}, "spec": {"targetRef": {"name": "identity"}},
             "says": {"en": ["It is uninstalled from the target it has, and what it runs there stops."], "pt-BR": ["Ele é desinstalado do target atual, e o que roda lá para."]}},
  },
  "sources": {
    "one": {"en": "source", "pt-BR": "source"}, "labels": {"en": ["Name", "Repository", "Chart", "Version"], "pt-BR": ["Nome", "Repositório", "Chart", "Versão"]},
    "helps": {"en": ["Its name in the repository.", "One version, or a range such as 8.x."], "pt-BR": ["O nome dele no repositório.", "Uma versão, ou uma faixa como 8.x."]},
    "create": {"name": "loki", "pick": {1: "example-charts"}, "fill": {"chart": "loki", "version": "6.x"}, "spec": {"repositoryRef": {"name": "example-charts"}, "chart": {"name": "loki", "version": "6.x"}},
               "command": "nereus release source create loki --repository example-charts --chart loki --version 6.x"},
    "edit": {"name": "grafana", "stored": {}, "fill": {"version": "9.x"}, "spec": {"chart": {"name": "grafana", "version": "9.x"}}, "says": None},
  },
  "repositories": {
    "one": {"en": "repository", "pt-BR": "repositório"}, "labels": {"en": ["Name", "Type", "Address"], "pt-BR": ["Nome", "Tipo", "Endereço"]},
    "helps": {"en": ["https://, http://, oci:// or ssh://; only the CLI gives it a secret."], "pt-BR": ["https://, http://, oci:// ou ssh://; só a CLI dá um secret a ele."]},
    "create": {"name": "team-charts", "pick": {1: "oci"}, "fill": {"url": "oci://registry.example.com/team"}, "spec": {"type": "oci", "url": "oci://registry.example.com/team"},
               "command": "nereus release repository create team-charts --type oci --url oci://registry.example.com/team"},
    "edit": {"name": "nereus-charts", "stored": {}, "fill": {"url": "oci://other.example.com/charts"}, "spec": {"url": "oci://other.example.com/charts"},
             "says": {"en": ["Its secret, when it has one, is sent to the new address."], "pt-BR": ["O secret dele, quando há um, é enviado ao novo endereço."]}},
  },
  "targets": {
    "one": {"en": "target", "pt-BR": "target"}, "labels": {"en": ["Name", "Environment"], "pt-BR": ["Nome", "Ambiente"]},
    "helps": {"en": ["With none, releases go to this cluster."], "pt-BR": ["Sem nenhum, os releases vão para este cluster."]},
    "create": {"name": "shop", "pick": {1: "dev"}, "spec": {"environmentRef": {"name": "dev"}}, "command": "nereus release target create shop --environment dev"},
    "edit": {"name": "dev-tools", "stored": {}, "pick": {1: "staging"}, "spec": {"environmentRef": {"name": "staging"}},
             "says": {"en": ["What its releases run is uninstalled from where it is now."], "pt-BR": ["O que os releases dele rodam é desinstalado de onde está agora."]}},
  },
}


class Api(forms.Api):
  """The stand-in of the forms' tests on the routes of one more Reef."""

  def __init__(self, page, reef, items, may, **api):
    super().__init__(page, may, **api)
    self.reef, self.items = reef, copy.deepcopy(items)
    page.route(re.compile(rf"/v1/{reef}/(\w+)(/[^/?]+)?(\?create=true)?$"), self.answer)

  def answer(self, route):
    found = re.search(rf"/v1/{self.reef}/(\w+)(?:/([^/?]+))?(?:\?create=true)?$", route.request.url)
    if not found:
      super().answer(route)
    elif route.request.method != "PUT":
      status, body = self.lists.get(found[1]) or (200, {"items": self.items[found[1]]})
      route.fulfill(status=status, json=body)
    else:
      self.sent.append((f"{found[1]}/{found[2]}", route.request.post_data_json))
      self.marks.append((route.request.url.endswith("?create=true"), route.request.post_data_json.get("mustNotExist")))
      self.put(route, *found.groups()[:2])


def with_forms(entry, joined, mandate=()):
  """A Reef's entry of GET /v1/screens with what the API joins of each form."""
  entry = copy.deepcopy(entry)
  for plural, kind in entry["kinds"].items():
    kind.update(apiVersion=f"{entry['name']}.getnereus.dev/v1alpha1", mandate=plural in mandate, **({"form": joined[plural]} if plural in joined else {}))
  return entry


def opened_on(opened, size, entry, items, start, lang="en", may=("create", "apply"), **api):
  """start: a kind, or a kind and a name."""
  reef = entry["name"]
  page = opened(size, "light", api=forms.reefs.api(more=(entry,)))
  page.locator(f'#tabs [data-tab="{reef}"]').wait_for(state="attached")
  stand = Api(page, reef, items, may, **api)
  page.evaluate("(hash) => { location.hash = hash; }", f"#/{reef}/{start}")
  page.locator(f"{SCREEN_AT} .nk-split:not([data-loading])").wait_for()
  page.locator(f'{SCREEN_AT}[data-can-delete="known"]').wait_for()
  if lang != "en":
    release.in_portuguese(page)
  return page, stand


def opened_at(opened, size, start, lang="en", **api):
  page, stand = opened_on(opened, size, with_forms(release.ENTRY, JOINED, mandate=("releases",)), release.OBJECTS, start, lang, **api)
  page.route(re.compile(r"/v1/environment/environments(\?.*)?$"), lambda route: route.fulfill(json={"items": ENVIRONMENTS}))
  return page, stand


def given(sheet, labels, asked):
  """Fills the boxes, and presses the choices and the chips of the field at each place of the form."""
  for name, value in asked.get("fill", {}).items():
    sheet.locator(f'[name="{name}"]').fill(value)
  for at, value in asked.get("pick", {}).items():
    sheet.get_by_role("radiogroup", name=labels[at]).locator(f'[role="radio"][data-value="{value}"]').click()
  for at, values in asked.get("press", {}).items():
    for value in values:
      sheet.get_by_role("group", name=labels[at]).locator(f'[data-value="{value}"]').click()


def made(page, stand, expect, size, lang, plural, case):
  """Makes one from the +, as the case says, and reads what was sent, said and opened."""
  words, labels, asked = WORDS[lang], case["labels"][lang], case["create"]
  name = asked["name"]
  sheet = forms.create(page)
  expect(sheet.locator(".nk-sheet-title")).to_have_text(words["new"].format(case["one"][lang]))
  expect(sheet.locator(".nk-field-label")).to_have_text(labels)
  expect(sheet.locator(".nk-field-help")).to_have_text([words["name"], *case["helps"][lang]])
  expect(sheet.locator('[name="name"]')).to_be_focused()
  no_namespace(expect, sheet)
  forms.fits(page, expect, sheet)
  sheet.locator('[name="name"]').fill(name)
  given(sheet, labels, asked)
  sheet.locator('[name="name"]').scroll_into_view_if_needed()
  forms.shot(page, f"create-{plural}-{lang}-{size[0]}")
  sheet.locator('[data-act="cli"]').click()
  shown = page.locator(".nk-cli pre")
  # A long command goes on in the next line, after a backslash. The CLI's parser takes this one: cli/tests/test_reef_screen.py.
  expect(shown).to_have_text(re.compile(r"^\s*\$ " + r"[\s\\]+".join(re.escape(word) for word in asked["command"].split(" ")) + r"\s*$"))
  page.keyboard.press("Escape")
  sheet.locator('[data-act="yaml"]').click()
  expect(shown).to_contain_text(f"name: {name}")
  no_namespace(expect, shown)
  page.keyboard.press("Escape")
  forms.save(sheet)
  expect(sheet).to_have_count(0)
  assert stand.sent == [(f"{plural}/{name}", {"spec": asked["spec"], "mustNotExist": True})]
  assert stand.marks == [(True, True)]
  assert {"verb": "create", "reef": stand.reef, "kinds": plural} in stand.asked
  expect(page.locator(".nk-outcome-said")).to_contain_text(words["created"].format(name))
  expect(page).to_have_url(re.compile(f"#/{stand.reef}/{plural}/{name}$"))


def changed(page, stand, expect, size, lang, plural, case):
  """Changes one, as the case says: what it asks first, and the whole spec sent with the rest of it as it was."""
  words, labels, asked = WORDS[lang], case["labels"][lang], case["edit"]
  name = asked["name"]
  stored = stand.named(plural, name)["spec"]
  stored.update({**asked["stored"], "later": LATER})
  wanted = {**copy.deepcopy(stored), **asked["spec"]}
  release.read_again(page)
  sheet = forms.edit(page)
  expect(sheet.locator(".nk-sheet-title")).to_have_text(words["edit"].format(name))
  expect(sheet.locator(".nk-field-label")).to_have_text(labels)
  expect(sheet.locator(".nk-field-help")).to_have_text([words["locked"], *case["helps"][lang]])
  expect(sheet.locator('[name="name"]')).to_have_attribute("readonly", "")
  no_namespace(expect, sheet)
  forms.fits(page, expect, sheet)
  given(sheet, labels, asked)
  forms.shot(page, f"edit-{plural}-{lang}-{size[0]}")
  forms.save(sheet)
  if asked["says"]:
    confirmed(page, stand, expect, words["ask"].format(name), asked["says"][lang], name, f"confirm-{plural}-{lang}-{size[0]}")
  expect(sheet).to_have_count(0)
  assert stand.sent == [(f"{plural}/{name}", {"spec": wanted, "mustNotExist": False})]
  assert stand.marks == [(False, False)]
  expect(page.locator(".nk-outcome-said")).to_contain_text(words["saved"].format(name))


def confirmed(page, stand, expect, title, says, name, shot):
  """Types the name once the dialog said what is lost, with nothing sent before."""
  asks = page.locator(DIALOG)
  expect(asks.locator(".nk-dialog-title")).to_have_text(title)
  expect(asks.locator(".nk-dialog-text")).to_have_text(says)
  expect(asks.locator('[data-act="ok"]')).to_be_disabled()
  for button in asks.locator(".nk-dialog-actions button").all():
    expect(button).to_be_in_viewport(ratio=1)
  forms.shot(page, shot)
  assert stand.sent == []
  asks.locator("input").fill(name)
  asks.locator('[data-act="ok"]').click()


def no_namespace(expect, piece):
  expect(piece).not_to_contain_text(re.compile(rf"namespace|{release.SYSTEM}|-ns\b", re.IGNORECASE), use_inner_text=True)


@pytest.mark.parametrize("lang", LANGUAGES)
@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("plural", sorted(CASES))
def test_each_kind_is_created_from_the_plus_and_opens(lists_page, plural, size, lang):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, plural, lang)
  made(page, stand, expect, size, lang, plural, CASES[plural])


@pytest.mark.parametrize("lang", LANGUAGES)
@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("plural", sorted(CASES))
def test_each_kind_is_edited_and_keeps_what_the_form_does_not_ask(lists_page, plural, size, lang):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, f"{plural}/{CASES[plural]['edit']['name']}", lang)
  changed(page, stand, expect, size, lang, plural, CASES[plural])


def test_a_choice_says_what_it_is_and_never_a_namespace(lists_page):
  opened, expect = lists_page
  page, _ = opened_at(opened, PHONE, "releases")
  sheet = forms.create(page)
  expect(sheet.get_by_role("radiogroup", name="Source").get_by_role("radio")).to_have_text(["grafanagrafana 8.x · example-charts", "keycloakkeycloakx 7.0.1 · identity-charts", "lostlost 1.0.0 · gone"])
  expect(sheet.get_by_role("radiogroup", name="Target").get_by_role("radio")).to_have_text(["dev-toolsdev", "identityThis cluster", "nextstaging"])


@pytest.mark.parametrize("plural, name, asked, says", [
  ("releases", "keycloak", {"pick": {1: "grafana"}}, ["What it runs now is replaced by the new source's chart."]),
  ("releases", "grafana", {"pick": {1: "keycloak", 2: "identity"}},
   ["What it runs now is replaced by the new source's chart.", "It is uninstalled from the target it has, and what it runs there stops."]),
  ("sources", "grafana", {"fill": {"chart": "loki"}}, ["What its releases run now is replaced by the new chart."]),
  ("sources", "grafana", {"pick": {1: "identity-charts"}}, ["What its releases run now is replaced by the new repository's chart."]),
])
def test_what_takes_away_what_runs_asks_for_the_name_and_a_no_writes_nothing(lists_page, plural, name, asked, says):
  opened, expect = lists_page
  page, stand = opened_at(opened, SHORT, f"{plural}/{name}")
  sheet = forms.edit(page)
  given(sheet, CASES[plural]["labels"]["en"], asked)
  forms.save(sheet)
  asks = page.locator(DIALOG)
  expect(asks.locator(".nk-dialog-text")).to_have_text(says)
  for button in asks.locator(".nk-dialog-actions button").all():
    expect(button).to_be_in_viewport(ratio=1)
  asks.locator('[data-act="cancel"]').click()
  expect(asks).to_have_count(0)
  expect(sheet).to_be_visible()
  assert stand.sent == []


def test_the_type_of_a_repository_alone_asks_nothing(lists_page):
  opened, expect = lists_page
  page, stand = opened_at(opened, PHONE, "repositories/example-charts")
  sheet = forms.edit(page)
  given(sheet, CASES["repositories"]["labels"]["en"], {"pick": {1: "oci"}})
  forms.save(sheet)
  expect(sheet).to_have_count(0)
  assert stand.sent == [("repositories/example-charts", {"spec": {"type": "oci", "url": "https://charts.example.com"}, "mustNotExist": False})]


def test_a_target_of_no_environment_is_this_cluster_s_and_names_no_namespace(lists_page):
  """The API writes the namespace (#4585)."""
  opened, expect = lists_page
  page, stand = opened_at(opened, PHONE, "targets")
  sheet = forms.create(page)
  sheet.locator('[name="name"]').fill("tools")
  forms.save(sheet)
  expect(sheet).to_have_count(0)
  assert stand.sent == [("targets/tools", {"spec": {}, "mustNotExist": True})]


@pytest.mark.parametrize("may, creates, edits", [((), 0, 0), (("create",), 1, 0), (("apply",), 0, 1), ((503, {}), 0, 0)])
def test_each_right_draws_its_own_and_who_has_none_sees_no_action(lists_page, may, creates, edits):
  opened, expect = lists_page
  page, _ = opened_at(opened, DESKTOP, "releases/grafana", may=may)
  expect(page.locator(".nk-fab:visible")).to_have_count(creates)
  expect(page.locator(f'{SCREEN_AT} [data-act="edit"]')).to_have_count(edits)


@pytest.mark.parametrize("plural, held, field, words", [
  ("repositories", forms.refusal(422, "Invalid", 'Repository "team-charts" is invalid: spec.url: Invalid value: should match the pattern'), "url", 'Repository "team-charts" is invalid: spec.url: Invalid value'),
  ("sources", forms.refusal(409, "AlreadyExists", "release/sources/loki already exists"), "name", "This name is taken: choose another."),
  # No box is at fault alone: over the form.
  ("releases", forms.refusal(422, "Missing", "reef release has no default Mandate: name one with --mandate"), None, "reef release has no default Mandate"),
])
def test_a_refusal_is_said_where_it_belongs_and_keeps_what_was_typed(lists_page, plural, held, field, words):
  opened, expect = lists_page
  page, stand = opened_at(opened, SHORT, plural, held=[held])
  asked = CASES[plural]["create"]
  sheet = forms.create(page)
  sheet.locator('[name="name"]').fill(asked["name"])
  given(sheet, CASES[plural]["labels"]["en"], asked)
  forms.save(sheet)
  if field:
    expect(forms.error_of(sheet, field)).to_contain_text(words)
    expect(forms.error_of(sheet, field)).to_be_in_viewport()
  else:
    forms.told(expect, sheet, words)
  for name, value in asked.get("fill", {}).items():
    expect(sheet.locator(f'[name="{name}"]')).to_have_value(value)
  expect(sheet.locator('[role="radio"][aria-checked="true"]')).to_have_count(len(asked["pick"]))
  assert len(stand.sent) == 1


def test_a_release_is_not_sent_while_its_source_cannot_be_chosen(lists_page):
  opened, expect = lists_page
  page, stand = opened_at(opened, PHONE, "releases")
  stand.lists["sources"] = forms.refusal(403, "Forbidden", "no")
  sheet = forms.create(page)
  expect(sheet).to_contain_text("You may not see this list: ask an administrator.")
  sheet.locator('[name="name"]').fill("grafana-two")
  given(sheet, CASES["releases"]["labels"]["en"], {"pick": {2: "identity"}})
  forms.save(sheet)
  expect(sheet).to_contain_text("Source is required.")
  assert stand.sent == []
