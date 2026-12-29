"""The stand-in API of the tests that make and edit a Reef's kinds through the form its contract declares (#3724): the forms' own
(test_reef_screen_form_browser.py) on any Reef's routes, at the place of the portal's bar (test_reef_rooms_screen_browser.py). The
objects come from the test of that Reef's screen."""
import copy
import importlib.machinery
import importlib.util
import pathlib
import re

HERE = pathlib.Path(__file__).resolve().parent


def load(name, path):
  loader = importlib.machinery.SourceFileLoader(name, str(path))
  module = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
  loader.exec_module(module)
  return module


forms = load("reef_screen_form_browser", HERE / "test_reef_screen_form_browser.py")
rooms = load("reef_rooms_screen_browser", HERE / "test_reef_rooms_screen_browser.py")
ORG, SHOP, BILLING = rooms.ORG, rooms.SHOP, rooms.BILLING
SCREEN_AT, DIALOG = rooms.SCREEN_AT, "dialog.nk-dialog"
LANGS = ["en", "pt-BR"]
# What the address of a list and of a form's write may ask.
QUERY = r"(?:\?(?:environment=(?:\*|%2A)&?)?(?:create=true)?)?"
# The form's own words in each language: the name's label and its help, the owner's, the title of a new one and what is said once it is made.
SAID = {
  "en": {"name": "Name", "name-help": "Lowercase letters, digits and '-'.", "owner": "Owner", "owner-help": "The place chosen in the bar.", "new": "New {}", "made": "{} created",
         "edit": "Edit {}", "ask": "Change {}?", "saved": "{} saved"},
  "pt-BR": {"name": "Nome", "name-help": "Letras minúsculas, dígitos e '-'.", "owner": "Dono", "owner-help": "O lugar escolhido na barra.", "new": "Criar {}", "made": "Item criado: {}",
            "edit": "Editar {}", "ask": "Alterar {}?", "saved": "Item salvo: {}"},
}


class Stand(forms.Api):
  """places: what can-i answers to a create, by the id of the place; None, may says. creatable: what a kind made of another object may be
  made of (?creates=), by name; None, all of them when may has create. listed holds each question of those. gives: what the API writes in a new one's spec."""

  def __init__(self, page, entry, items, may, places=None, gives=None, creatable=None, products=(), of="data/products", **api):
    self.entry, self.places, self.gives, self.listed = entry, places, gives or {}, []
    self.creatable, self.products = creatable, products
    super().__init__(page, may, **api)
    self.items.update(copy.deepcopy(items))
    page.route(re.compile(rf"/v1/{entry['name']}/(\w+)(/[^/?]+)?{QUERY}$"), self.answer)
    page.route(re.compile(rf"/v1/{of}\?creates="), self.offers)

  def offers(self, route):
    self.listed.append(route.request.url.split("?creates=")[1])
    may = [each["metadata"]["name"] for each in self.products] if self.creatable is None and "create" in self.may else self.creatable or ()
    route.fulfill(status=200, json={"items": [each for each in self.products if each["metadata"]["name"] in may]})

  def can_i(self, route):
    question = route.request.post_data_json
    if self.places is None or question["verb"] != "create" or question["reef"] != self.entry["name"]:
      super().can_i(route)
      return
    self.asked.append(question)
    route.fulfill(status=200, json={"allowed": self.places.get((question.get("owner") or {}).get("id"), False)})

  def answer(self, route):
    plural, name = re.search(rf"/v1/\w+/(\w+)(?:/([^/?]+))?{QUERY}$", route.request.url).groups()
    asked, lists = "environment=" in route.request.url, "environments" in self.entry["kinds"].get(plural, {})
    if asked and not lists:
      # A kind that sits in an Environment, as the Bindings: the page's own answers have it.
      route.fallback()
      return
    # One that lists Environments is always asked with them.
    assert asked == lists, route.request.url
    if route.request.method == "POST":
      # A create with no name: the API makes one from the Workload and the commit, as a Build's, the only kind it names.
      assert plural == "builds", f"a POST of {plural}"
      spec = {**self.gives, **route.request.post_data_json["spec"]}
      self.sent.append((plural, route.request.post_data_json))
      self.marks.append(False)
      self.put(route, plural, f"{spec['workload']}-{spec['commit'][:7]}")
      return
    if route.request.method != "PUT":
      status, body = self.lists.get(plural) or (200, {"items": self.items[plural]})
      route.fulfill(status=status, json=body)
      return
    self.sent.append((f"{plural}/{name}", route.request.post_data_json))
    self.marks.append(route.request.url.endswith("create=true"))
    self.put(route, plural, name)

  def written(self, plural, name, spec):
    had = self.named(plural, name)
    kind = self.entry["kinds"][plural]
    new = {"apiVersion": kind["apiVersion"], "kind": kind["kind"], "metadata": {"name": name, "uid": f"uid-{name}", "creationTimestamp": "2026-12-24T11:59:30Z"}, "status": {}}
    found = {**(had or new), "spec": spec if had else {**self.gives, **spec}}
    self.items[plural] = [each for each in self.items[plural] if each["metadata"]["name"] != name] + [found]
    return found


def opened_at(opened, size, screen, start, joined, lang="en", project=None, may=("create", "apply"), mandate=None, more=(), lists=None, **api):
  """The portal at start of the Reef whose screen's test is given, each form with the types joined gives, by its plural. mandate: whether
  the form asks for one, by default unless it is audit's. more: other Reefs' entries, and lists: what their lists answer, by their path."""
  entry = copy.deepcopy(screen.ENTRY)
  for plural, form in joined.items():
    entry["kinds"][plural].update(apiVersion=f"{entry['name']}.getnereus.dev/v1alpha1", mandate=entry["name"] != "audit" if mandate is None else mandate, form=form)
  answers = {**forms.reefs.api(more=(entry, *more)), **rooms.TENANCY, **{path: (200, {"items": items}) for path, items in (lists or {}).items()}}
  reefs = answers["/v1/screens"][1]
  reefs["reefs"] = [each for each in reefs["reefs"] if each["name"] != entry["name"] or each is entry]
  page = opened(size, "light", api=answers, person=rooms.PERSON)
  page.locator(f'#tabs [data-tab="{entry["name"]}"]').wait_for(state="attached")
  stand = Stand(page, entry, screen.ITEMS, may, **api)
  page.evaluate("(hash) => { location.hash = hash; }", f"#/{entry['name']}/{start}")
  page.locator(f"{SCREEN_AT} .nk-split:not([data-loading])").wait_for()
  if project:
    rooms.choose(page, project)
  page.locator(f'{SCREEN_AT}[data-can-delete="known"]').wait_for()
  if lang != "en":
    rooms.in_portuguese(page)
  return page, stand


def shows(page, expect, sheet, command, *file):
  """The sheet's command is this one, whatever line it breaks at, and its file has these lines."""
  shown = page.locator(".nk-cli pre")
  sheet.locator('[data-act="cli"]').click()
  expect(shown).to_have_text(re.compile(r"^\s*\$ " + r"[\s\\]+".join(re.escape(word) for word in command.split(" ")) + r"\s*$"))
  page.keyboard.press("Escape")
  expect(shown).to_have_count(0)
  sheet.locator('[data-act="yaml"]').click()
  for each in file:
    expect(shown).to_contain_text(each)
  expect(shown).not_to_contain_text("namespace")
  page.keyboard.press("Escape")
  expect(shown).to_have_count(0)


def confirmed(page, expect, sheet, lang, name, sentence, picture):
  """A Save of a change the form confirms: nothing is sent before the name is typed."""
  forms.save(sheet)
  asks = page.locator(DIALOG)
  expect(asks.locator(".nk-dialog-title")).to_have_text(SAID[lang]["ask"].format(name))
  expect(asks.locator(".nk-dialog-text")).to_have_text([sentence])
  expect(asks.locator('[data-act="ok"]')).to_be_disabled()
  for button in asks.locator(".nk-dialog-actions button").all():
    expect(button).to_be_in_viewport(ratio=1)
  forms.shot(page, picture)
  asks.locator("input").fill(name)
  asks.locator('[data-act="ok"]').click()
  expect(sheet).to_have_count(0)
