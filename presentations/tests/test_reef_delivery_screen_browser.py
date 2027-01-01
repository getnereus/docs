"""The delivery Reef's Deliveries in the real portal (#3730), drawn by static/reef-screen.js from the declaration this repository
ships (reefs/delivery/screen.yaml), on a stand-in API: the list with its states, an opened Delivery with its facts, why it is
not Ready, what it points at, its Logs (the piece static/reef-logs.js) and Delete; who may not sees no action; a read that fails
and a delete that is refused say why. What the module does for any Reef is held by test_reef_screen_browser.py and test_reef_screen_delete_browser.py. At
390 x 844, 412 x 640 and 1440 x 900. NEREUS_UPDATE_BASELINES=1 writes the baselines again (docs/agent/decks.md);
NEREUS_SHOTS=<folder> keeps a picture of each step. Skips when there is no browser."""
import ast
import copy
import importlib.machinery
import importlib.util
import pathlib
import re

import pytest
import yaml

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parents[2]


def load(name, path):
  loader = importlib.machinery.SourceFileLoader(name, str(path))
  module = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
  loader.exec_module(module)
  return module


deletes = load("reef_screen_delete_browser", HERE / "test_reef_screen_delete_browser.py")
reefs = deletes.reefs
baseline, lists, lists_page = reefs.baseline, reefs.lists, reefs.lists_page
PHONE, SHORT, DESKTOP, SIZES = deletes.PHONE, deletes.SHORT, deletes.DESKTOP, deletes.SIZES
SCREEN = yaml.safe_load((REPO / "reefs" / "delivery" / "screen.yaml").read_text().replace("API_GROUP", "core.example.com"))["spec"]["screen"]
SCREEN_AT = "nereus-reef-screen:visible"
PULL = "main.registry.example.com"
HELLO, HELLO_WAS, SHOP, SITE = (f"sha256:{part * 10}{end}" for part, end in (("4f1c9a", "e07b"), ("9b2d17", "aa01"), ("c3e85f", "10d4"), ("77ab40", "5c2e")))
URL = "http://hello.dev.nereus.example.com"
NAMES = ["hello-dev", "reports-dev", "shop-dev", "site-dev", "tools-dev"]


def delivery(workload, image, created, reason=None, message="", digest=None, **more):
  """A Delivery as the kubernetes Nereid writes it: no phase, no Nereid and no Mandate in it, what was resolved and the
  namespace beside the digest, and the generation it looked at in the status, not in the condition. No reason: not looked at yet."""
  name = f"{workload}-dev"
  found = {"resolved": {"requestedAt": created, "image": image, "digest": digest, "port": 8080}, "digest": digest, "namespace": name} if digest else {}
  ready = {"type": "Ready", "status": "True" if reason == "Delivered" else "False", "reason": reason, "message": message, "lastTransitionTime": created}
  return {"apiVersion": "delivery.getnereus.dev/v1alpha1", "kind": "Delivery", "metadata": {"name": name, "uid": f"uid-{name}", "creationTimestamp": created, "generation": 1},
          "spec": {"workload": workload, "environment": "dev", "image": image, "requestedAt": created},
          "status": {**found, **more, "conditions": [ready], "observedGeneration": 1} if reason else {}}


DELIVERIES = [
  delivery("hello", f"{PULL}/hello:hello-a1b2c3d", "2026-12-05T10:00:00Z", "Delivered", "release/releases/hello-dev is running.", HELLO, previousDigest=HELLO_WAS, url=URL),
  delivery("reports", f"{PULL}/reports:latest", "2026-12-21T10:00:00Z", "ImageNotFound", f"The registry does not have the tag latest of the repository {PULL}/reports."),
  delivery("shop", f"{PULL}/shop:shop-a1b2c3d", "2026-12-06T10:00:00Z", "Delivering", "Waiting for release/releases/shop-dev to be Ready.", SHOP),
  # Its registry gave no answer after it ran: the Nereid asks again, and keeps what still runs and where it answers.
  delivery("site", f"{PULL}/site:next", "2026-12-07T10:00:00Z", "RegistryUnreachable", f"The registry of {PULL}/site:next gave no answer, so nothing is known about the image: timed out.", SITE,
           url="http://site.dev.nereus.example.com"),
  delivery("tools", f"{PULL}/tools:1.0", "2026-12-22T10:00:00Z"),
]
ENTRY = {"name": "delivery", "icon": "local-shipping", "screen": SCREEN, "kinds": {
  "deliveries": {"kind": "Delivery", "owner": False, "served": True, "mandates": [{"name": "kubernetes", "nereid": "kubernetes", "default": True}]}}}
# The release Reef once it has a screen: a Delivery then opens the Release of its name.
RELEASE = {"name": "release", "icon": "rocket-launch", "screen": {"title": {"en": "Release"}, "kinds": [
  {"kind": "releases", "title": {"en": "Releases"}, "one": {"en": "release"}, "command": "release", "empty": {"en": "A release installs a chart."},
   "fields": [{"id": "target", "path": ".spec.target", "label": {"en": "Target"}}]}]},
  "kinds": {"releases": {"kind": "Release", "owner": False, "served": True, "mandates": []}}}
# What the API takes out of a line (#4302), read from its own code: nereus is not installed where these tests run.
CODES = next(eval(compile(ast.Expression(node.value), "output.py", "eval"), {"re": re}) for node in ast.parse((REPO / "cli" / "src" / "nereus" / "output.py").read_text()).body
             if isinstance(node, ast.Assign) and node.targets[0].id == "CODES")
# What hello prints, and what a person reads.
PRINTED = ["\x1b[32mINFO\x1b[0m listening on :8080", "\x1b[1;31mERROR\x1b[0m rate(x[5m]) failed", "<img src=/v1/x onerror=\"document.title='owned'\"><script>document.title='owned'</script>"]
SAID = ["INFO listening on :8080", "ERROR rate(x[5m]) failed", PRINTED[2]]
NOT_REACHED = "delivery/deliveries/shop-dev has not reached its Environment yet: nothing to read."
LOGS = "dialog.nk-logs-sheet"
RELEASES = [{"apiVersion": "release.getnereus.dev/v1alpha1", "kind": "Release", "metadata": {"name": "hello-dev"}, "spec": {"target": "hello-dev"}, "status": {}}]


class Api(deletes.Api):
  """The delivery Reef's own routes on the stand-in of the delete's tests; reads is what the list answers when it is no list."""

  def __init__(self, page, may, held=None, stays=False):
    self.items, self.may, self.held, self.stays, self.reads = copy.deepcopy({"deliveries": DELIVERIES}), may, held, stays, None
    self.asked, self.sent, self.waiting, self.hold = [], [], [], False
    # The logs asked for, by name, and a refusal in place of them.
    self.followed, self.unread, self.silent = [], None, False
    page.route(f"**{deletes.CAN_I}", self.can_i)
    page.route(re.compile(r"/v1/delivery/deliveries(/[^/?]+)?$"), self.answer)
    page.route(re.compile(r"/v1/delivery/deliveries/[^/?]+/logs"), self.logs)

  def can_i(self, route):
    """may: yes or no to a delete, or the verbs the person has, one or a set. The Environment always says yes: what it refuses is
    held by test_reef_delivery_deploy_browser.py."""
    if route.request.post_data_json["reef"] == "environment":
      return route.fulfill(status=200, json={"allowed": True})
    if not isinstance(self.may, (str, set)):
      return super().can_i(route)
    self.asked.append(route.request.post_data_json)
    return route.fulfill(status=200, json={"allowed": self.asked[-1]["verb"] in ({self.may} if isinstance(self.may, str) else self.may)})

  def logs(self, route):
    self.followed.append(route.request.url.split("/deliveries/")[1])
    if self.silent:
      return None
    if self.unread:
      return route.fulfill(status=self.unread[0], json={"error": self.unread[1]})
    said = "".join(f"{CODES.sub('', line)}\n" for line in PRINTED)
    return route.fulfill(status=200, content_type="text/plain; charset=utf-8", body=said)

  def answer(self, route):
    name = re.search(r"/deliveries(?:/([^/?]+))?$", route.request.url).group(1)
    if route.request.method == "DELETE":
      self.sent.append(name)
      self.deleted(route, "deliveries", name)
    elif self.reads:
      route.fulfill(status=self.reads[0], json=self.reads[1])
    else:
      route.fulfill(status=200, json={"items": self.items["deliveries"]})


def opened_at(opened, size, name="", may=True, wait=True, scheme="light", reads=None, more=(), **api):
  page = opened(size, scheme, api={**reefs.api(more=(ENTRY, *more)), "/v1/delivery/deliveries": (200, {"items": DELIVERIES}), "/v1/release/releases": (200, {"items": RELEASES})})
  page.locator('#tabs [data-tab="delivery"]').wait_for(state="attached")
  stand = Api(page, may, **api)
  stand.reads = reads
  page.evaluate("(hash) => { location.hash = hash; }", f"#/delivery/deliveries/{name}" if name else "#/delivery")
  page.locator(f"{SCREEN_AT} .nk-split:not([data-loading])").wait_for()
  if wait:
    page.locator(f'{SCREEN_AT}[data-can-delete="known"]').wait_for()
  return page, stand


def read_again(page):
  page.evaluate("(at) => document.querySelector(at).refresh()", "nereus-reef-screen:not([hidden])")


def test_the_menu_has_the_deliveries_in_the_area_ship(lists_page):
  opened, expect = lists_page
  page, _ = opened_at(opened, DESKTOP, "hello-dev")
  page.evaluate("() => { location.hash = '#/status'; }")
  expect(page.locator("#status")).to_be_visible()
  # One area at a time (#4374): Status expanded its own (#4851).
  page.locator('#tabs button[data-area="ship"]').click()
  expect(page.locator('#tabs button[data-area="ship"]')).to_have_attribute("aria-expanded", "true")
  kinds = page.locator("#menu-panel-ship .menu-kinds", has=page.get_by_role("heading", name="Delivery", exact=True))
  expect(kinds.locator(".menu-row .label")).to_have_text(["Deliveries"])
  deletes.shot(page, "menu", DESKTOP)
  kinds.locator(".menu-row").click()
  expect(page).to_have_url(re.compile("#/delivery/deliveries"))
  expect(page.locator(f"{SCREEN_AT} .nk-pane-row-name")).to_have_text(NAMES)


@pytest.mark.parametrize("size", SIZES)
def test_the_deliveries_are_listed_with_their_states_and_what_runs_where(lists_page, size):
  opened, expect = lists_page
  page, _ = opened_at(opened, size, wait=False)
  screen = page.locator(SCREEN_AT)
  expect(screen.locator(".nk-pane-row-name")).to_have_text(NAMES)
  expect(screen.locator(".nk-pane-row .nk-state-chip")).to_have_text(["Ready", "Failed", "Delivering", "Pending", "Pending"])
  expect(screen.locator(".nk-pane-row-meta")).to_have_text([f"{name.removesuffix('-dev')} in dev" for name in NAMES])
  # Delivering in the tone of what is on its way, as one whose registry gave no answer and one not looked at yet.
  tones = [chip.evaluate("(node) => getComputedStyle(node).color") for chip in screen.locator(".nk-pane-row .nk-state-chip").all()]
  assert len(set(tones[:3])) == 3 and tones[2] == tones[3] == tones[4], tones
  deletes.shot(page, "deliveries", size)


@pytest.mark.parametrize("size", SIZES)
def test_a_delivery_says_where_it_answers_its_facts_and_what_it_points_at(lists_page, size):
  opened, expect = lists_page
  page, _ = opened_at(opened, size, "hello-dev")
  screen = page.locator(SCREEN_AT)
  expect(screen.locator(".nk-item-title")).to_contain_text("hello-dev")
  expect(screen.locator(".nk-facts dt")).to_have_text(["Address", "Workload", "Environment"])
  expect(screen.locator(".nk-facts dd")).to_have_text([URL, "hello", "dev"])
  expect(screen.locator(".nk-about dt")).to_have_text(["Name", "Address", "Workload", "Environment", "Image", "Digest resolved", "Digest before", "Created"])
  expect(screen.locator(".nk-about dd")).to_have_text(["hello-dev", URL, "hello", "dev", f"{PULL}/hello:hello-a1b2c3d", HELLO, HELLO_WAS, re.compile("Dec 5, 2026")])
  # On this stand-in no other Reef has a screen, so both are named and open nothing; the Release is not named yet.
  expect(screen.locator(".nk-subjects-side .nk-row")).to_have_text(["catalog/workloads/helloWhat it runs", "environment/environments/devWhere it runs"])
  expect(screen.locator(".nk-subjects-side a.nk-row")).to_have_count(0)
  expect(screen.locator(".nk-item-head .nk-notice")).to_be_hidden()
  # No Deploy and no Edit in this part, and no Logs with no right to them.
  for name in ("Deploy", "Edit", "Logs"):
    expect(screen.get_by_role("button", name=name)).to_have_count(0)
  expect(page.locator(".nk-fab:visible")).to_have_count(0)
  expect(screen.locator(".nk-card-foot")).to_have_count(0)
  expect(screen).not_to_contain_text(re.compile("namespace", re.IGNORECASE))
  deletes.shot(page, "delivery", size)
  screen.locator(".nk-subjects-side .nk-row").last.scroll_into_view_if_needed()
  deletes.shot(page, "delivery-end", size)


def test_a_delivery_opens_its_release_once_that_reef_has_a_screen(lists_page):
  opened, expect = lists_page
  page, _ = opened_at(opened, PHONE, "hello-dev", more=(RELEASE,))
  row = page.locator(f"{SCREEN_AT} a.nk-row", has_text="Installs it")
  expect(row.locator(".nk-row-title")).to_have_text("release/hello-dev")
  row.click()
  expect(page).to_have_url(re.compile("#/release/releases/hello-dev$"))


@pytest.mark.parametrize("name, tone, words, facts, digest", [
  ("reports-dev", "error", f"The registry does not have the tag latest of the repository {PULL}/reports.", ["None", "reports", "dev"], "Not known"),
  ("shop-dev", "neutral", "Delivering. Waiting for release/releases/shop-dev to be Ready.", ["None", "shop", "dev"], SHOP),
  ("site-dev", "neutral", f"The registry of {PULL}/site:next gave no answer, so nothing is known about the image: timed out.", ["http://site.dev.nereus.example.com", "site", "dev"], SITE),
])
@pytest.mark.parametrize("size", [PHONE, DESKTOP])
def test_a_delivery_that_is_not_ready_says_why_and_keeps_what_runs(lists_page, size, name, tone, words, facts, digest):
  opened, expect = lists_page
  page, _ = opened_at(opened, size, name)
  screen = page.locator(SCREEN_AT)
  notice = screen.locator(".nk-item-head .nk-notice")
  expect(notice).to_have_text(words)
  expect(notice).to_have_attribute("data-tone", tone)
  expect(screen.locator(".nk-facts dd")).to_have_text(facts)
  expect(screen.locator(".nk-about dd").nth(5)).to_have_text(digest)
  # The item's own chip has the tone of its row's, never the one of a Delivery that is well.
  colour = "(node) => getComputedStyle(node).color"
  row, well = (page.locator(f'{SCREEN_AT} .nk-pane-row[data-id="{each}"] .nk-state-chip').evaluate(colour) for each in (name, "hello-dev"))
  assert row != well
  expect(screen.locator(".nk-item-head .nk-state-chip")).to_have_css("color", row)
  deletes.shot(page, f"delivery-{name}", size)


def test_an_https_address_opens_and_no_other(lists_page):
  opened, expect = lists_page
  page, stand = opened_at(opened, DESKTOP, "hello-dev")
  address = page.locator(f"{SCREEN_AT} .nk-about dd").nth(1)
  expect(address.locator("a")).to_have_count(0)
  stand.items["deliveries"][0]["status"]["url"] = "https://hello.dev.nereus.example.com"
  read_again(page)
  expect(address.locator("a")).to_have_attribute("href", "https://hello.dev.nereus.example.com/")


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("name", ["hello-dev", "reports-dev"])
def test_delete_says_what_stops_and_that_it_leaves_the_image(lists_page, size, name):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, name)
  # A Delivery has no owner of its own: the right is asked on the instance, as the API asks it.
  assert stand.asked[-1] == {"verb": "delete", "reef": "delivery", "kinds": "deliveries"}
  deletes.press(page)
  box = deletes.dialog_in(page, expect)
  expect(box.locator("h2")).to_have_text(f"Delete {name}?")
  expect(box.locator(".project-delete-text")).to_have_text([f"{name.removesuffix('-dev')} no longer runs in dev. This does not delete its image."])
  deletes.fits(page, expect, box)
  deletes.shot(page, f"delete-{name}", size)
  deletes.confirm(page, name)
  expect(box).to_have_count(0)
  expect(page.locator(".nk-outcome-said")).to_have_text(f"{name} deleted")
  expect(deletes.rows(page)).to_have_text([each for each in NAMES if each != name])
  assert stand.sent == [name]


def press_logs(page):
  """Presses the item's Logs, from the bar or, when it left the bar, from its More."""
  bar = page.locator(f"{SCREEN_AT} .nk-item-bar")
  button = bar.locator('[data-act="logs"]')
  button.wait_for(state="attached")
  if button.get_attribute("data-away") is None:
    button.click()
  else:
    bar.locator(".nk-item-more").click()
    page.locator('.nk-menu [role="menuitem"]', has_text=re.compile("^Logs$")).click()


@pytest.mark.parametrize("size", SIZES)
def test_a_person_with_the_right_reads_a_delivery_s_logs_as_plain_text(lists_page, size):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, "hello-dev", may={"logs", "delete"})
  # Asked on the Delivery, which has no owner of its own, as the API asks it.
  assert {"verb": "logs", "reef": "delivery", "kinds": "deliveries"} in stand.asked
  press_logs(page)
  sheet = page.locator(LOGS)
  expect(sheet.locator(".nk-sheet-title")).to_have_text("Logs of hello-dev")
  expect(sheet.locator(".nk-logs-line")).to_have_text(SAID)
  expect(sheet.locator(".nk-logs-said")).to_have_text("The log ended.")
  # A line is what a workload wrote: text, never a tag of the page.
  expect(sheet.locator(".nk-logs-lines img, .nk-logs-lines script")).to_have_count(0)
  expect(page).not_to_have_title("owned")
  assert stand.followed == ["hello-dev/logs?follow=true"]
  expect(sheet).not_to_contain_text(re.compile("namespace", re.IGNORECASE))
  expect(sheet.locator('[data-act="close"]')).to_be_in_viewport(ratio=1)
  page.wait_for_function("() => document.documentElement.scrollWidth <= innerWidth")
  deletes.shot(page, "logs", size)
  sheet.locator(".nk-logs-bar").get_by_role("button", name="Show CLI command").click()
  expect(page.locator("dialog[open]").last).to_contain_text(re.compile(r"nereus workload logs hello@dev \\\s+--follow"))
  page.keyboard.press("Escape")
  sheet.locator('[data-act="close"]').click()
  expect(sheet).to_have_count(0)
  # The place is given back: the bar's own Logs, or its More.
  page.wait_for_function("(at) => document.querySelector(at).contains(document.activeElement)", arg="nereus-reef-screen:not([hidden]) .nk-item-bar")
  assert stand.sent == []


@pytest.mark.parametrize("size", [PHONE, SHORT])
def test_closing_the_logs_before_the_api_answers_cancels_the_request(lists_page, size):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, "hello-dev", may={"logs"})
  stand.silent = True
  press_logs(page)
  sheet = page.locator(LOGS)
  expect(sheet.locator(".nk-logs-said")).to_have_text("Reading the log…")
  with page.expect_event("requestfailed", lambda request: "/logs?follow=true" in request.url, timeout=5000):
    sheet.locator('[data-act="close"]').click()
  expect(sheet).to_have_count(0)
  assert stand.followed == ["hello-dev/logs?follow=true"]


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("name, status, error, words", [
  ("shop-dev", 409, {"code": "NotReached", "message": f"{NOT_REACHED}\n\nNext steps:\n\n  nereus delivery get shop-dev --watch\n"}, NOT_REACHED),
  # The right was taken since can-i answered: the API decides.
  ("hello-dev", 403, {"code": "Forbidden", "message": "user-1 may not logs delivery/deliveries on the instance."}, "user-1 may not logs delivery/deliveries on the instance. Ask an administrator for access."),
])
def test_logs_the_api_refuses_are_said_in_its_words(lists_page, size, name, status, error, words):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, name, may={"logs"})
  stand.unread = (status, error)
  press_logs(page)
  sheet = page.locator(LOGS)
  expect(sheet.locator(".nk-logs-said")).to_have_text(words)
  expect(sheet.locator(".nk-logs-line")).to_have_count(0)
  expect(sheet).not_to_contain_text("Next steps")
  deletes.shot(page, f"logs-refused-{status}", size)
  if status == 409:
    stand.unread = None
    sheet.get_by_role("button", name="Read again").click()
    expect(sheet.locator(".nk-logs-line")).to_have_text(SAID)


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("name, may", [
  ("hello-dev", {"get", "list", "apply", "delete", "deploy"}),
  # Nothing of it ever ran, so there is nothing to read.
  ("reports-dev", {"logs", "delete"}),
])
def test_there_is_no_logs_without_the_right_or_before_anything_ran(lists_page, size, name, may):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, name, may=may)
  bar = page.locator(f"{SCREEN_AT} .nk-item-bar")
  expect(bar.locator('[data-act="delete"]')).to_have_count(1)
  expect(bar.locator('[data-act="logs"]')).to_have_count(0)
  if bar.locator(".nk-item-more").is_visible():
    bar.locator(".nk-item-more").click()
    expect(page.locator('.nk-menu [role="menuitem"]', has_text="Logs")).to_have_count(0)
  assert stand.followed == []


def test_a_can_i_that_fails_draws_no_logs(lists_page):
  opened, expect = lists_page
  page, stand = opened_at(opened, DESKTOP, "hello-dev", may=(503, {"error": {"code": "Down", "message": "no"}}))
  expect(page.locator(f"{SCREEN_AT} .nk-item-title")).to_contain_text("hello-dev")
  expect(page.locator(f'{SCREEN_AT} [data-act="logs"]')).to_have_count(0)


def test_a_delivery_still_going_is_shown_as_being_deleted(lists_page):
  """What the kubernetes Nereid does: its finalizer keeps the Delivery until what runs is gone."""
  opened, expect = lists_page
  page, stand = opened_at(opened, DESKTOP, "hello-dev", stays=True)
  deletes.press(page)
  deletes.confirm(page, "hello-dev")
  expect(page.locator(deletes.DIALOG)).to_have_count(0)
  expect(page.locator(f'{SCREEN_AT} .nk-pane-row[data-id="hello-dev"] .nk-state-chip')).to_have_text("Deleting")
  expect(page.locator(f'{SCREEN_AT} [data-act="delete"]')).to_have_count(0)
  assert stand.sent == ["hello-dev"]


@pytest.mark.parametrize("size", SIZES)
def test_the_longest_names_leave_the_buttons_in_view(lists_page, size):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, "hello-dev", wait=False)
  long = {"workload": "w" * 63, "environment": "e" * 63}
  stand.items["deliveries"][0]["spec"].update(long)
  read_again(page)
  expect(page.locator(f"{SCREEN_AT} .nk-about dd").nth(2)).to_have_text(long["workload"])
  page.locator(f'{SCREEN_AT}[data-can-delete="known"]').wait_for()
  deletes.press(page)
  box = deletes.dialog_in(page, expect)
  expect(box.locator(".project-delete-text")).to_contain_text("This does not delete its image.")
  deletes.fits(page, expect, box)
  deletes.shot(page, "delete-long", size)


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("may", [False, "apply"])
def test_who_may_not_delete_reads_it_all_and_sees_no_action(lists_page, size, may):
  opened, expect = lists_page
  page, _ = opened_at(opened, size, "hello-dev", may=may)
  screen = page.locator(SCREEN_AT)
  expect(screen.locator(".nk-facts dd")).to_have_text([URL, "hello", "dev"])
  expect(screen.locator('[data-act="delete"]')).to_have_count(0)
  expect(page.locator(".nk-fab:visible")).to_have_count(0)
  deletes.shot(page, "reader", size)


def test_who_may_delete_and_no_more_sees_delete(lists_page):
  opened, expect = lists_page
  page, _ = opened_at(opened, DESKTOP, "hello-dev", may="delete")
  expect(page.locator(f'{SCREEN_AT} .nk-item-bar [data-act="delete"]')).to_have_count(1)


@pytest.mark.parametrize("size", SIZES)
def test_a_failed_read_says_so_and_who_may_not_list_is_told(lists_page, size):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, wait=False, reads=(503, {"error": {"code": "ReefMissing", "message": "no"}}))
  screen = page.locator(SCREEN_AT)
  expect(screen.locator(".nk-pane-rows .nk-empty-title")).to_have_text("The deliveries could not be read")
  deletes.shot(page, "failed", size)
  stand.reads = (403, reefs.FORBIDDEN)
  screen.locator(".nk-pane-rows").get_by_role("button", name="Retry").click()
  expect(screen.locator(".nk-pane-rows .nk-empty-title")).to_have_text("You have no access to Deliveries here.")
  stand.reads = (200, {"items": []})
  read_again(page)
  expect(screen.locator(".nk-pane-rows")).to_contain_text("A delivery runs a Workload in an environment.")
  deletes.shot(page, "empty", size)
  stand.reads = None
  read_again(page)
  expect(deletes.rows(page)).to_have_count(5)


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("held, words", [
  ((403, reefs.FORBIDDEN), "You may not delete hello-dev: ask an administrator."),
  # A Delivery is never in use, so a 409 is the cluster's own no, in its words (api/test_delivery_routes.py).
  ((409, {"error": {"code": "Refused", "message": "admission refused the delivery"}}), "admission refused the delivery"),
  ((503, {"error": {"code": "ReefMissing", "message": "raw words"}}), "The API failed: try again."),
  ("abort", "The connection dropped before the API answered."),
])
def test_a_delete_that_is_refused_says_why_and_the_delivery_stays(lists_page, size, held, words):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, "hello-dev", held=held)
  deletes.press(page)
  deletes.confirm(page, "hello-dev")
  box = page.locator(deletes.DIALOG)
  panel = deletes.refusal(page, expect, "hello-dev", held, words)
  deletes.shot(page, f"refused-{held if isinstance(held, str) else held[0]}", size)
  deletes.go_back(expect, panel)
  box.locator('[data-act="cancel"]').click()
  expect(page.locator(f"{SCREEN_AT} .nk-item-title")).to_contain_text("hello-dev")
  assert len(stand.items["deliveries"]) == 5


@pytest.mark.parametrize("size", [PHONE, SHORT])
def test_the_screen_in_portuguese(lists_page, size):
  opened, expect = lists_page
  page, stand = opened_at(opened, size, "hello-dev")
  page.evaluate("() => { for (const each of document.querySelectorAll('nereus-reef-screen')) each.lang = 'pt-BR'; }")
  screen = page.locator(SCREEN_AT)
  expect(screen.locator(".nk-facts dt")).to_have_text(["Endereço", "Workload", "Ambiente"])
  expect(screen.locator(".nk-pane-row .nk-state-chip")).to_have_text(["Pronto", "Falhou", "Em entrega", "Pendente", "Pendente"])
  expect(screen.locator(".nk-pane-row-meta").first).to_have_text("hello em dev")
  expect(screen.locator(".nk-subjects-side .nk-row")).to_have_text(["catalog/workloads/helloO que ela roda", "environment/environments/devOnde ela roda"])
  deletes.press(page)
  box = deletes.dialog_in(page, expect)
  expect(box.locator(".project-delete-text")).to_have_text("hello não roda mais em dev. Isso não apaga a imagem dela.")
  deletes.fits(page, expect, box)
  deletes.shot(page, "delete-pt", size)
  box.locator('[data-act="cancel"]').click()
  # One with nothing found yet says so in Portuguese too.
  page.evaluate("() => { location.hash = '#/delivery/deliveries/tools-dev'; }")
  expect(screen.locator(".nk-item-title")).to_contain_text("tools-dev")
  expect(screen.locator(".nk-facts dd")).to_have_text(["Nenhum", "tools", "dev"])
  expect(screen.locator(".nk-about dt")).to_have_text(["Nome", "Endereço", "Workload", "Ambiente", "Imagem", "Digest resolvido", "Digest anterior", "Criação"])
  expect(screen.locator(".nk-about dd").nth(5)).to_have_text("Desconhecido")
  expect(screen.locator(".nk-about dd").nth(6)).to_have_text("Nenhum")
  stand.reads = (200, {"items": []})
  read_again(page)
  expect(screen.locator(".nk-pane-rows")).to_contain_text("Uma delivery roda um Workload em um ambiente.")


def test_a_delivery_deployed_again_is_not_ready_until_its_nereid_looks(lists_page):
  opened, expect = lists_page
  page, stand = opened_at(opened, DESKTOP, "hello-dev")
  again = stand.items["deliveries"][0]
  again["metadata"]["generation"] = 2
  again["spec"]["image"] = f"{PULL}/hello:hello-d4e5f60"
  read_again(page)
  screen = page.locator(SCREEN_AT)
  expect(screen.locator(".nk-item-head .nk-state-chip")).to_have_text("Pending")
  expect(screen.locator('.nk-pane-row[data-id="hello-dev"] .nk-state-chip')).to_have_text("Pending")
  # What was said of the image before is not said of this one.
  expect(screen.locator(".nk-item-head .nk-notice")).to_be_hidden()
  again["status"]["observedGeneration"] = 2
  read_again(page)
  expect(screen.locator(".nk-item-head .nk-state-chip")).to_have_text("Ready")


def test_a_delivery_moved_under_the_open_dialog_is_not_deleted(lists_page):
  opened, expect = lists_page
  page, stand = opened_at(opened, DESKTOP, "hello-dev")
  deletes.press(page)
  deletes.dialog_in(page, expect)
  stand.items["deliveries"][0]["spec"]["environment"] = "stage"
  deletes.confirm(page, "hello-dev")
  expect(page.locator(".nk-snack")).to_contain_text("hello-dev was not deleted")
  assert stand.sent == []


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("size", [PHONE, DESKTOP])
@pytest.mark.parametrize("name", ["", "site-dev"])
def test_the_screen_matches_its_baseline(lists_page, name, size, scheme):
  """The list, which on a desktop opens its first, and one that is not Ready with its notice."""
  opened, _ = lists_page
  page, _ = opened_at(opened, size, name, wait=size == DESKTOP or bool(name), scheme=scheme)
  baseline.matches(page, lists.name_of("reef-delivery-item" if name else "reef-delivery", size, scheme))
