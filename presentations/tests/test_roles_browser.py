"""The Roles screen (#3418, ADR 0027) in the real portal (index.html, app.js, roles.js, role-rules.js, kit.css, app.css) on the
Organizations' stand-in API with the authorization routes (api/authorization_routes.py): the menu offers it to who may list the
roles, asked late; the roles made here and the platform's, each with its rules in words beside the exact rule, who has it and where; what an
empty list, a refused one and one not read say; New role, Edit role and Delete, each sending what the CLI sends, and what the API
refuses said in one short sentence; every value as text; both languages. At 390 x 844, 412 x 640 (the owner's short
phone) and 1440 x 900. Screenshot baselines (#2706): roles-list and roles-item. NEREUS_UPDATE_BASELINES=1 writes them again
(docs/agent/decks.md); NEREUS_SHOTS=<folder> keeps a picture of each step."""
import copy
import pathlib

import pytest

import column_filter

HERE = pathlib.Path(__file__).resolve().parent


def load(name, path):
  import importlib.machinery
  import importlib.util
  loader = importlib.machinery.SourceFileLoader(name, str(path))
  module = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
  loader.exec_module(module)
  return module


users = load("users_browser", HERE / "test_users_browser.py")
org = users.org
baseline = org.baseline
still_page = baseline.still_page
PHONE, SHORT, DESK = users.PHONE, users.SHORT, users.DESK
SIZES = [PHONE, SHORT, DESK]
ROLES, BINDINGS = "/v1/authorization/roles", "/v1/authorization/bindings"
ANNOTATIONS = "authorization.getnereus.dev"
KINDS = "/v1/core/kinds"
CAN_I = "/v1/authorization/can-i"
OFFERED = [{"reef": reef, "kind": plural[:-1].capitalize(), "plural": plural} for reef, plural in (("build", "builds"), ("environment", "environments"), ("release", "releases"), ("teams", "teams"), ("teams", "members"))]
refused = users.refused
YES = (200, {"allowed": True})
# users.FINGERS, where the target of a box to tick is its whole line.
FINGERS = users.FINGERS.replace("input, a)", "input:not([type=checkbox]), label:has([type=checkbox]), a)")
# The API's own words (api/giving.py, api/last_administrator.py).
MORE = ("authorization/bindings/x: user ana does not hold release:releases:delete at project/payments, so role x cannot be given there: a person never gives more than they have. "
        "To see what ana may do, run:\n  nereus authorization can-i delete release/releases --owner project/payments\n  Nothing was changed.")
LAST = ("authorization/bindings/platform-admin: no other User that is not disabled administers the platform, and it always keeps one. Give the role administrator to another User first:\n"
        "  nereus authorization binding create <name> --role administrator --user <user>\n  Nothing was changed.")
LONG = "a-role-whose-name-is-as-long-as-the-platform-lets-a-name-be-ok1"


def green(page, expect, said):
  """The outcome told it over the form or the question, which then went (#4535; test_roles_outcome_browser.py has the rest), and no snack does."""
  expect(page.locator(".nk-outcome-said[role=status]")).to_have_text(said)
  expect(page.locator(".nk-snack")).to_have_count(0)


def made(page, expect, name):
  """New role's end (#4870): the dialog gone, the new row marked and with the focus, and a notice that names it."""
  expect(page.locator("dialog")).to_have_count(0)
  expect(page.locator(".nk-snack-text")).to_have_text(f"Role {name} created")
  expect(page.locator("#roles-rows [data-fresh]")).to_have_count(1)
  expect(row(page, name)).to_be_focused()


def red_of(page, expect, title, *lines):
  """The red over the form or the question: what was not done, why and what comes next."""
  red = page.locator('dialog .nk-outcome[data-kind="failed"]')
  expect(red).to_have_accessible_name(title)
  expect(red.locator("p")).to_have_text(list(lines))
  return red


class Reads(dict):
  """The reads of a stand: a role or a Binding nobody made is the API's own NotFound, as api/authorization_routes.py answers it."""

  def __contains__(self, path):
    return super().__contains__(path) or path.startswith((f"{ROLES}/", f"{BINDINGS}/"))

  def __missing__(self, path):
    return refused(404, "NotFound", f"{path} does not exist")


def rules(*texts):
  return [{"reef": reef, "kinds": kinds.split(","), "verbs": verbs.split(",")} for reef, kinds, verbs in (text.split(":") for text in texts)]


def role(name, *texts, owner=None, **annotations):
  marks = {f"{ANNOTATIONS}/{key.replace('_', '-')}": value for key, value in annotations.items()}
  return {"metadata": {"name": name, "uid": f"uid-{name}", "annotations": marks}, "spec": {"rules": rules(*texts), **({"owner": owner} if owner else {})}}


def binding(name, role_name, owner=None, held=False, **subject):
  marks = {f"{ANNOTATIONS}/approval": "apr-1"} if held else {}
  return {"metadata": {"name": name, "uid": f"uid-{name}", "annotations": marks}, "spec": {"role": role_name, **subject, **({"owner": owner} if owner else {})}}


def node(kind, name):
  return {"kind": kind, "id": name}


PLATFORM = [
  role("administrator", "*:*:*", "environment:environments:connect", built_in="true"), role("developer", "build:builds:list,get,create", "environment:environments:list,get"),
  role("environment-deployer", "environment:environments:deploy"), role("team-lead", "teams:members:*"),
]
OWN = [
  role("auditor", "*:*:list,get"), role("release-manager", "release:releases:list,get,create,apply,delete", "delivery:deliveries:deploy,get,list", owner=node("project", org.PAY)),
]


def roles_stand(me=users.ADMIN, own=OWN, platform=PLATFORM):
  """users_stand with the roles and the Bindings, as api/authorization_routes.py lists them: release-manager is a team's, a
  position's and a person's, and one Binding of it waits for its approval."""
  stand = users.users_stand(me=me)
  stand.reads = Reads(stand.reads)
  stand.roles = copy.deepcopy([*own, *platform])
  stand.bindings = [
    binding("platform-admin", "administrator", user="dora-lima"), binding("payments-developer", "developer", node("project", org.PAY), team=users.PAYMENTS),
    binding("rm-payments", "release-manager", node("project", org.PAY), team=users.PAYMENTS), binding("rm-lead", "release-manager", node("project", org.CHECKOUT), team=users.CHECKOUT, position="tech-lead"),
    binding("rm-bruno", "release-manager", node("project", org.PAY), user="bruno"), binding("rm-waits", "release-manager", node("environment", "staging"), held=True, user="carla"),
  ]
  publish = stand.publish

  def published():
    publish()
    stand.reads[ROLES] = (200, {"items": sorted(stand.roles, key=lambda each: each["metadata"]["name"])})
    stand.reads[BINDINGS] = (200, {"items": stand.bindings})
    for kind, items in ((ROLES, stand.roles), (BINDINGS, stand.bindings)):
      for each in items:
        stand.reads[f"{kind}/{each['metadata']['name']}"] = (200, {"object": each})
    stand.reads[KINDS] = (200, {"items": OFFERED})
  stand.publish = published
  wrote = stand.wrote

  def roles_wrote(method, path, body):
    target, _, query = path.partition("?")
    kind = next((each for each in (ROLES, BINDINGS) if target.startswith(f"{each}/")), None)
    if kind is None:
      return None
    items, name = stand.roles if kind == ROLES else stand.bindings, target.rsplit("/", 1)[1]
    found = next((each for each in items if each["metadata"]["name"] == name), None)
    if method == "PUT":
      if found and body["mustNotExist"]:
        return refused(409, "AlreadyExists")
      if found:
        found["spec"] = body["spec"]
        return 200, {"result": "configured", "existed": True, "object": found}
      items.append({"metadata": {"name": name, "uid": f"uid-{name}-{len(stand.requests)}", "creationTimestamp": org.NOW}, "spec": body["spec"]})
      return 200, {"result": "created", "existed": False, "object": items[-1]}
    if found is None:
      return refused(404, "NotFound")
    if kind == ROLES and any(each["spec"]["role"] == name for each in stand.bindings):
      return refused(409, "InUse")
    if query == "dryRun=true":
      return 200, {"result": "dryRun", "existed": True}
    items.remove(found)
    stand.reads.pop(target)
    return 200, {"result": "deleted", "existed": True}

  def answer(method, path, body):
    done = roles_wrote(method, path, body) or wrote(method, path, body)
    if path != "/v1/authorization/can-i":
      published()
    return done
  stand.wrote = answer
  published()
  return stand


def opened_on(opened, stand, size, route="#/roles", scheme="light"):
  page = opened(stand, size, scheme, org.NOW, route)
  page.locator("#roles:not([hidden]) :is(#roles-split:not([data-loading]):not([hidden]), #roles-whole:not([hidden]))").wait_for()
  page.locator("#tabs[data-ready]").wait_for(state="attached")
  return page


def names_are(page, expect, wanted):
  expect(page.locator("#roles-rows [data-kind=role]")).to_have_count(len(wanted))
  for at, name in enumerate(wanted):
    expect(page.locator("#roles-rows [data-kind=role]").nth(at)).to_have_attribute("data-id", name)


def row(page, name):
  return page.locator(f'#roles-rows [data-kind="role"][data-id="{name}"]')


def cell(page, name, column):
  """A cell of the desktop's table (#4687): From, Gives, Bindings or Can be given, in the row of that role."""
  at = ["Name", "From", "Gives", "Bindings", "Can be given"].index(column) + 2  # after its checkbox
  return page.locator("#roles-rows tbody tr", has=page.locator(f'[data-id="{name}"]')).locator(f"td:nth-child({at})")


def allows(page, size):
  """What the opened role allows, in words, and the exact rules: a table on a desktop (#4689), rows on a phone."""
  if size == DESK:
    return page.locator("#roles-allows [data-kind=rule]"), page.locator("#roles-allows td code")
  return page.locator("#roles-allows .role-rule-words"), page.locator("#roles-allows .role-rule-exact")


def holders(page, size):
  return page.locator("#roles-holders " + ("tbody tr" if size == DESK else ".nk-row"))


def holder(page, name, size):
  """One Binding: its row, who has it and where."""
  if size == DESK:
    line = page.locator("#roles-holders tbody tr", has=page.locator(f'[data-kind=binding][data-id="{name}"]'))
    return line, line.locator("[data-kind=binding]"), line.locator("td").last
  line = page.locator(f'[data-binding="{name}"]')
  return line, line.locator(".nk-row-title"), line.locator(".nk-row-line")


def unbinds(page, name, said, size):
  """Asks to remove one access: ticked in the table and removed in its strip on a desktop, by its row's menu on a phone."""
  if size == DESK:
    holder(page, name, size)[0].get_by_role("checkbox").check()
    page.locator("#roles-holders").get_by_role("button", name="Remove access").click()
  else:
    page.get_by_role("button", name=f"More: {said}").click()
    page.locator('.nk-menu [role="menuitem"]', has_text="Remove access").click()


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("size", SIZES)
def test_the_list_of_the_roles_and_one_with_its_rules_and_who_has_it(still_page, size, scheme):
  opened, expect = still_page
  page = opened_on(opened, roles_stand(), size, scheme=scheme)
  if size == DESK:
    # A table at the whole width, by name (#4687); a row has no action of its own, and what is created is in its strip, not in the +.
    names_are(page, expect, ["administrator", "auditor", "developer", "environment-deployer", "release-manager", "team-lead"])
    expect(page.locator("#roles-rows thead th[aria-sort]")).to_have_text(["Name", "From", "Gives", "Bindings", "Can be given"])
    expect(cell(page, "release-manager", "Bindings")).to_have_text("3 · 1 waits")
    expect(cell(page, "auditor", "Bindings")).to_have_text("Nobody has it")
    expect(cell(page, "auditor", "From")).to_have_text("Created here")
    expect(cell(page, "administrator", "Gives")).to_have_text("Everything")
    expect(page.locator("#roles-rows button:not([data-act], [data-role])")).to_have_count(0)
    expect(page.locator(".nk-data-table-tools button")).to_have_text(["New binding", "New role"])
    expect(page.locator("#shell-fab")).to_be_hidden()
    expect(page.locator("#roles-one")).to_be_hidden()
  else:
    names_are(page, expect, ["auditor", "release-manager", "administrator", "developer", "environment-deployer", "team-lead"])
    expect(page.locator("#roles-rows .nk-group-title")).to_have_text(["Created here", "From the platform"])
    expect(row(page, "release-manager").locator(".nk-pane-row-meta")).to_have_text("2 rules · 3 Bindings · 1 waits")
    expect(row(page, "auditor").locator(".nk-pane-row-meta")).to_have_text("1 rule · nobody has it")
    expect(row(page, "administrator").locator(".nk-pane-row-meta")).to_have_text("gives everything · 1 Binding")
  if size != SHORT:
    baseline.matches(page, baseline.split_name("roles-list", size, scheme))
  row(page, "release-manager").click()
  said, rule = allows(page, size)
  turn = -1 if size == DESK else 1  # the table is by its first column
  expect(said).to_have_text(["See, create, change and delete Releases.", "See and deploy Deliveries."][::turn])
  expect(rule).to_have_text(["release:releases:list,get,create,apply,delete", "delivery:deliveries:deploy,get,list"][::turn])
  # The Bindings that give it now, the same count everywhere; the one that waits for approval is said apart.
  expect(page.locator("#roles-holders")).to_contain_text("Who has it3 · 1 waits for approval")
  expect(page.locator("#roles-facts div", has=page.get_by_text("Bindings", exact=True)).locator("dd")).to_have_text("3")
  expect(holders(page, size)).to_have_count(4)
  expect(holder(page, "rm-payments", size)[1]).to_have_text("Every member of payments")
  expect(holder(page, "rm-payments", size)[2]).to_have_text("Project payments and everything under it")
  expect(holder(page, "rm-lead", size)[1]).to_have_text("Whoever is tech-lead in checkout")
  expect(holder(page, "rm-waits", size)[0]).to_contain_text("Only Environment staging")
  expect(holder(page, "rm-waits", size)[0].locator(".nk-state-chip")).to_have_text("Waits for approval")
  # On a desktop it is in the shell's row (#4691); on a phone it may be in the bar's More: pressed there or in the bar, it opens the same sheet.
  page.locator('#shell-commands [data-act="command"]' if size == DESK else '#roles-one .nk-item-bar [data-act="cli"]').evaluate("(node) => node.click()")
  expect(page.locator(".nk-cli .nk-term").last).to_contain_text("nereus authorization role get release-manager")
  page.keyboard.press("Escape")
  baseline.assert_no_overflow(page)
  page.evaluate("document.activeElement && document.activeElement.blur()")
  if size != SHORT:
    baseline.matches(page, baseline.split_name("roles-item", size, scheme))


def filtered(page, text):
  """The table's own filter by name (#4767)."""
  column_filter.typed(page.locator("#roles-rows .nk-data-table"), "Name", text)


def many_stand(count=60):
  return roles_stand(own=[role(f"role-{at:02}", "build:builds:list") for at in range(1, count + 1)])


def test_a_role_opened_from_page_two_comes_back_to_page_two(still_page):
  """#4687: the page, the sort and the filter stay while a role is open, and the focus is back on its name."""
  opened, expect = still_page
  page = opened_on(opened, many_stand(), DESK)
  status = page.locator("#roles-rows .nk-data-table-foot [role=status]")
  expect(status).to_have_text("Showing 1 to 25 of 64")
  page.get_by_role("button", name="Next page").click()
  expect(status).to_have_text("Showing 26 to 50 of 64")
  row(page, "role-30").click()
  expect(page.locator("#roles-name")).to_have_text("role-30")
  expect(page.locator("#roles-list")).to_be_hidden()
  page.locator("#app-back").click()
  expect(status).to_have_text("Showing 26 to 50 of 64")
  expect(row(page, "role-30")).to_be_focused()
  # The link went back, and left no step to the role behind the list.
  page.go_forward()
  expect(page.locator("#roles-name")).to_have_text("role-30")
  page.go_back()
  expect(status).to_have_text("Showing 26 to 50 of 64")
  # The browser's own back does the same.
  row(page, "role-31").click()
  expect(page.locator("#roles-name")).to_have_text("role-31")
  page.go_back()
  expect(status).to_have_text("Showing 26 to 50 of 64")
  # A filter starts at its first page, and counts what it leaves out.
  filtered(page, "role-3")
  expect(status).to_have_text("Showing 1 to 10 of 10 (64 in all)")


def stepper(page):
  return page.locator("#app-step")


def step(page, way):
  return page.locator(f'#app-step [data-step="{way}"]')


def test_previous_and_next_follow_the_table_s_order_and_add_no_step_to_back(still_page):
  """#4689 (NDS NV7): the shell says the place in what the filter leaves, by the table's own sort; one Back gives the table."""
  opened, expect = still_page
  page = opened_on(opened, many_stand(), DESK)
  filtered(page, "role-")
  page.get_by_role("button", name="Name", exact=True).click()
  expect(page.locator("#roles-rows [data-kind=role]").first).to_have_text("role-60")
  row(page, "role-37").click()
  expect(stepper(page).get_by_role("status")).to_have_text("24 of 60")
  expect(step(page, "after")).to_have_accessible_name("Next: role-36")
  step(page, "after").focus()
  page.keyboard.press("Enter")
  expect(page.locator("#roles-name")).to_have_text("role-36")
  expect(page.locator("#app-title")).to_have_text("role-36")
  # The link pressed keeps the focus, so Enter goes on, over the page's end too.
  expect(step(page, "after")).to_be_focused()
  page.keyboard.press("Enter")
  expect(page.locator("#roles-name")).to_have_text("role-35")
  expect(stepper(page).get_by_role("status")).to_have_text("26 of 60")
  step(page, "before").click()
  expect(page.locator("#roles-name")).to_have_text("role-36")
  step(page, "after").click()
  expect(page.locator("#roles-name")).to_have_text("role-35")
  page.go_back()
  expect(page.locator("#roles-list")).to_be_visible()
  expect(page.locator("#roles-rows .nk-data-table-foot [role=status]")).to_have_text("Showing 26 to 50 of 60 (64 in all)")
  expect(row(page, "role-35")).to_be_focused()
  expect(stepper(page)).to_be_hidden()


def test_at_the_end_of_the_list_the_step_leads_nowhere_and_keeps_the_focus(still_page):
  opened, expect = still_page
  page = opened_on(opened, roles_stand(), DESK, "#/roles/auditor")
  expect(stepper(page).get_by_role("status")).to_have_text("2 of 6")
  step(page, "before").focus()
  page.keyboard.press("Enter")
  expect(page.locator("#roles-name")).to_have_text("administrator")
  expect(step(page, "before")).to_be_focused()
  expect(step(page, "before")).to_have_attribute("aria-disabled", "true")
  page.keyboard.press("Enter")
  expect(page.locator("#roles-name")).to_have_text("administrator")
  expect(stepper(page)).to_have_attribute("aria-label", "The item before or after, in the list's order")


def test_a_reload_brings_the_table_back_as_it_was_left(still_page):
  """The page, the sort, the filter and the ticks are in the browser's entry, and across the sign-in's redirect in the tab's
  storage; a role made again under a ticked name is not ticked."""
  opened, expect = still_page
  stand = many_stand()
  page = opened_on(opened, stand, DESK)
  status = page.locator("#roles-rows .nk-data-table-foot [role=status]")
  filtered(page, "role-")
  page.get_by_role("button", name="Name", exact=True).click()
  page.get_by_role("button", name="Next page").click()
  tick(page, "role-30").check()
  tick(page, "role-31").check()
  expect(said(page)).to_contain_text("2 selected")
  again = next(each for each in stand.roles if each["metadata"]["name"] == "role-31")
  again["metadata"] = {**again["metadata"], "uid": "uid-made-again"}
  stand.publish()
  for crossed in (False, True):
    if crossed:
      page.evaluate('() => window.history.replaceState(null, "", window.location.href)')
    page.reload()
    expect(status).to_have_text("Showing 26 to 50 of 60 (64 in all)")
    column_filter.kept(page.locator("#roles-rows .nk-data-table"), expect, "Name", "role-")
    expect(page.locator("#roles-rows [data-kind=role]").first).to_have_text("role-35")
    expect(tick(page, "role-30")).to_be_checked()
    expect(tick(page, "role-31")).not_to_be_checked()
    expect(said(page)).to_contain_text("1 no longer exists")
  # An opened role reloaded still has its place, and gives the same table.
  row(page, "role-30").click()
  expect(stepper(page).get_by_role("status")).to_have_text("31 of 60")
  page.reload()
  expect(stepper(page).get_by_role("status")).to_have_text("31 of 60")
  page.locator("#app-back").click()
  expect(status).to_have_text("Showing 26 to 50 of 60 (64 in all)")
  expect(tick(page, "role-30")).to_be_checked()


def signs_in(page, stand, subject):
  """The next load is this account's: its ID token, as oidc-client-ts gives it, and /v1/me."""
  page.unroute("**/vendor/oidc-client-ts-3.5.0.min.js")
  page.route("**/vendor/oidc-client-ts-3.5.0.min.js", lambda route: route.fulfill(content_type="text/javascript", body=org.navigation.OIDC.replace(
    'id_token: "id"', f'id_token: "id", profile: {{ sub: "{subject}" }}')))
  stand.me = {**stand.me, "sub": subject}


# What the tab keeps, its storage and the entry shown, holds a word.
IN_THE_TAB = "(word) => JSON.stringify([sessionStorage.getItem('nereus.back'), window.history.state]).includes(word)"
NOT_IN_THE_TAB = IN_THE_TAB.replace("=> ", "=> !", 1)


@pytest.mark.parametrize("way", ["the session ended", "signed out", "an older entry", "the same account"])
def test_a_table_kept_is_never_another_account_s(still_page, way):
  """#4689: on one tab, ana filters and ticks; whoever signs in next finds neither, on the address it lands on or by Back to an
  older entry, and nothing of them stays in the tab. The same account signing in again finds its table."""
  opened, expect = still_page
  stand = many_stand()
  page = opened_on(opened, stand, DESK)
  signs_in(page, stand, "sub-ana")
  page.reload()
  filtered(page, "role-3")
  for name in ("role-30", "role-31", "role-32"):
    tick(page, name).check()
  expect(strip(page).get_by_role("button", name="Delete 3 roles")).to_be_visible()
  page.wait_for_function(IN_THE_TAB, arg="role-30")
  signs_in(page, stand, "sub-ana" if way == "the same account" else "sub-bruno")
  if way == "an older entry":
    # Another page of the tab, as the sign-in's: Back reads the entry ana left with bruno signed in.
    page.goto(f"{stand.url}/?signed-in#/projects")
    page.locator("#projects:not([hidden])").wait_for()
    page.go_back()
  else:
    if way == "signed out":
      page.evaluate("() => sessionStorage.removeItem('nereus.back')")
    else:
      # The sign-in's redirect comes back on an entry with no state.
      page.evaluate('() => window.history.replaceState(null, "", window.location.href)')
    page.reload()
  page.locator("#roles-split:not([data-loading])").wait_for()
  if way == "the same account":
    column_filter.kept(page.locator("#roles-rows .nk-data-table"), expect, "Name", "role-3")
    expect(strip(page).get_by_role("button", name="Delete 3 roles")).to_be_visible()
    return
  expect(said(page)).to_have_text("64 roles · Tick rows to act on them")
  column_filter.kept(page.locator("#roles-rows .nk-data-table"), expect, "Name", None)
  expect(strip(page).get_by_role("button", name="Delete")).to_have_count(0)
  for word in ("role-3", "sub-ana"):
    page.wait_for_function(NOT_IN_THE_TAB, arg=word)


@pytest.mark.parametrize("size", [PHONE, SHORT])
def test_a_phone_s_role_has_no_stepper_and_its_main_actions_in_words(still_page, size):
  """#4689: New binding and Edit in words, the rest under More, Delete last; the arrow is the one way back."""
  opened, expect = still_page
  page = opened_on(opened, roles_stand(), size, "#/roles/auditor")
  bar = page.locator("#roles-one .nk-item-bar")
  expect(bar.locator("button:visible")).to_have_text(["New binding", "Edit", "More"])
  expect(stepper(page)).to_be_hidden()
  bar.get_by_role("button", name="More").click()
  items = page.locator('.nk-menu [role="menuitem"]')
  expect(items).to_have_count(2)
  expect(items.last).to_contain_text("Delete")


def test_an_opened_role_s_own_tables_keep_the_focus_and_the_sort_across_a_read(still_page):
  opened, expect = still_page
  stand = roles_stand()
  page = opened_on(opened, stand, DESK, "#/roles/release-manager")
  where = page.locator("#roles-holders").get_by_role("button", name="Where", exact=True)
  where.click()
  where.click()
  expect(page.locator("#roles-holders th[data-sorted]")).to_have_attribute("aria-sort", "descending")
  stand.bindings.append(binding("rm-zoe", "release-manager", user="zoe"))
  stand.publish()
  page.locator(".nk-refresh:visible [data-act=refresh]").evaluate("node => node.click()")
  expect(page.locator("#roles-holders tbody tr")).to_have_count(5)
  expect(where).to_be_focused()
  expect(page.locator("#roles-holders th[data-sorted]")).to_have_attribute("aria-sort", "descending")


def test_a_role_opened_cold_comes_back_to_the_page_that_holds_it(still_page):
  opened, expect = still_page
  page = opened_on(opened, many_stand(), DESK, "#/roles/role-40")
  expect(page.locator("#roles-name")).to_have_text("role-40")
  page.locator("#app-back").click()
  expect(row(page, "role-40")).to_be_focused()
  expect(row(page, "role-40")).to_be_in_viewport(ratio=1)
  expect(page.locator("#roles-rows .nk-data-table-foot")).to_contain_text("Page 2 of 3")


def test_the_last_row_of_a_page_is_in_sight_when_its_role_closes(still_page):
  opened, expect = still_page
  page = opened_on(opened, many_stand(), DESK, "#/roles/role-20")
  expect(page.locator("#roles-name")).to_have_text("role-20")
  page.locator("#app-back").click()
  expect(row(page, "role-20")).to_be_focused()
  expect(row(page, "role-20")).to_be_in_viewport(ratio=1)


def test_a_role_opened_with_the_keyboard_has_the_focus_on_its_way_back(still_page):
  opened, expect = still_page
  page = opened_on(opened, roles_stand(), DESK)
  row(page, "developer").focus()
  page.keyboard.press("Enter")
  expect(page.locator("#roles-name")).to_have_text("developer")
  expect(page.locator("#app-back")).to_be_focused()
  page.keyboard.press("Enter")
  expect(row(page, "developer")).to_be_focused()


@pytest.mark.parametrize("way", ["arrow", "browser"])
def test_back_from_a_role_on_a_phone_gives_the_focus_to_its_name(still_page, way):
  opened, expect = still_page
  page = opened_on(opened, roles_stand(), PHONE)
  row(page, "developer").focus()
  page.keyboard.press("Enter")
  expect(page.locator("#roles-split")).to_have_attribute("data-pane", "item")
  if way == "arrow":
    page.locator("#app-back").focus()
    page.keyboard.press("Enter")
  else:
    page.go_back()
  expect(row(page, "developer")).to_be_focused()
  expect(row(page, "developer")).to_be_in_viewport(ratio=1)


def test_back_on_a_phone_leaves_the_focus_on_a_control_the_person_moved_to(still_page):
  opened, expect = still_page
  page = opened_on(opened, roles_stand(), PHONE)
  row(page, "developer").click()
  expect(page.locator("#roles-split")).to_have_attribute("data-pane", "item")
  moved = page.locator("#jump-open:visible, #avatar:visible").first
  moved.focus()
  page.go_back()
  expect(row(page, "developer")).to_be_visible()
  expect(moved).to_be_focused()


def test_an_open_role_deleted_elsewhere_leaves_the_focus_on_the_header(still_page):
  opened, expect = still_page
  stand = roles_stand()
  page = opened_on(opened, stand, DESK)
  row(page, "developer").click()
  expect(page.locator("#app-back")).to_be_focused()
  stand.roles[:] = [each for each in stand.roles if each["metadata"]["name"] != "developer"]
  stand.publish()
  page.locator(".nk-refresh:visible [data-act=refresh]").evaluate("node => node.click()")
  expect(page.locator("#roles-list")).to_be_visible()
  expect(row(page, "developer")).to_have_count(0)
  expect(page.get_by_role("button", name="Name", exact=True)).to_be_focused()


def test_a_long_name_leaves_its_chip_whole_in_the_table(still_page):
  opened, expect = still_page
  page = opened_on(opened, roles_stand(own=[role(LONG, "build:builds:list", approval="apr-3")]), DESK)
  chip = cell(page, LONG, "Name").locator(".nk-state-chip")
  expect(chip).to_have_text("Waits for approval")
  inside = "node => { const [chip, cell] = [node, node.closest('td')].map((each) => each.getBoundingClientRect()); return chip.right <= cell.right && chip.left >= cell.left; }"
  page.wait_for_function(inside, arg=chip.element_handle())
  page.wait_for_function("node => node.scrollWidth > node.clientWidth", arg=row(page, LONG).element_handle())


def test_the_column_the_table_is_sorted_by_stays_in_a_narrow_frame(still_page):
  opened, expect = still_page
  page = opened_on(opened, roles_stand(), DESK)
  place = page.locator("#roles-rows thead th[aria-sort]").nth(4)
  place.locator("[data-act=sort]").click()
  page.set_viewport_size({"width": 900, "height": 800})
  expect(place).to_be_visible()
  expect(place).to_have_attribute("aria-sort", "ascending")
  expect(cell(page, "auditor", "Can be given")).to_be_visible()
  page.locator("#roles-rows thead [data-act=sort]").nth(0).click()
  expect(place).to_be_hidden()
  baseline.assert_no_overflow(page)


def test_the_pager_never_breaks_in_two_lines(still_page):
  opened, expect = still_page
  page = opened_on(opened, many_stand(), (860, 800))
  page.locator('[data-language="pt-BR"]').first.dispatch_event("click")
  expect(page.get_by_role("button", name="Próxima página")).to_be_visible()
  tops = page.locator("#roles-rows .nk-data-table-pager button").evaluate_all("nodes => nodes.map((node) => Math.round(node.getBoundingClientRect().top))")
  assert len(tops) == 3 and len(set(tops)) == 1, tops


def test_a_header_sorts_the_table_and_says_so(still_page):
  opened, expect = still_page
  page = opened_on(opened, roles_stand(), DESK)
  heads = page.locator("#roles-rows thead th[aria-sort]")
  expect(heads.nth(0)).to_have_attribute("aria-sort", "ascending")
  heads.nth(0).locator("[data-act=sort]").click()
  expect(heads.nth(0)).to_have_attribute("aria-sort", "descending")
  names_are(page, expect, ["team-lead", "release-manager", "environment-deployer", "developer", "auditor", "administrator"])
  heads.nth(2).locator("[data-act=sort]").click()
  expect(heads.nth(0)).to_have_attribute("aria-sort", "none")
  expect(heads.nth(2)).to_have_attribute("aria-sort", "ascending")
  expect(heads.nth(2).locator("[data-act=sort]")).to_be_focused()
  # By how much it gives: the one that gives everything is the last.
  names_are(page, expect, ["auditor", "environment-deployer", "team-lead", "developer", "release-manager", "administrator"])


def test_the_table_turns_into_rows_in_a_window_of_a_phone_and_back(still_page):
  opened, expect = still_page
  page = opened_on(opened, roles_stand(), DESK)
  expect(page.locator("#roles-rows .nk-data-table")).to_be_visible()
  page.set_viewport_size({"width": 700, "height": 900})
  expect(page.locator("#roles-rows .nk-data-table")).to_have_count(0)
  expect(page.locator("#roles-rows .nk-pane-row")).to_have_count(6)
  expect(page.locator("#shell-fab")).to_be_visible()
  page.set_viewport_size({"width": 1024, "height": 768})
  expect(page.locator("#roles-rows .nk-data-table")).to_be_visible()
  expect(page.locator("#shell-fab")).to_be_hidden()
  baseline.assert_no_overflow(page)


CREATES = """() => [...document.querySelectorAll('.nk-data-table-tools button[data-role], #shell-fab')]
  .filter((node) => node.checkVisibility({ visibilityProperty: true })).map((node) => node.getAttribute("aria-label") || node.textContent)"""


def test_what_is_created_is_over_the_table_or_in_the_fab_never_in_both(still_page):
  """The same actions, on each side of the 840 px (#4690), with no reload; an opened role has neither, on a desktop as on a phone."""
  opened, expect = still_page
  page = opened_on(opened, roles_stand(), (840, 900))
  for width, creates in ((840, ["New binding", "New role"]), (839, ["Create"]), (840, ["New binding", "New role"])):
    page.set_viewport_size({"width": width, "height": 900})
    page.wait_for_function(f"creates => JSON.stringify(({CREATES})()) === JSON.stringify(creates)", arg=creates)
  # New is the last thing before the table's own controls for the keyboard, and no Tab from there leads to a FAB.
  page.locator(".nk-data-table-tools button", has_text="New role").focus()
  page.keyboard.press("Tab")
  expect(page.locator(".nk-data-table input[data-act=tick-page]")).to_be_focused()
  page.set_viewport_size({"width": 839, "height": 900})
  page.locator("#shell-fab").click()
  expect(page.get_by_role("menuitem")).to_have_text(["New binding", "New role"])
  # The dial left open goes with the FAB.
  page.set_viewport_size({"width": 840, "height": 900})
  expect(page.locator("#shell-fab-zone")).to_be_hidden()
  page.set_viewport_size({"width": 839, "height": 900})
  expect(page.locator("#shell-fab")).to_have_attribute("aria-expanded", "false")
  row(page, "auditor").click()
  for width in (839, 840):
    page.set_viewport_size({"width": width, "height": 900})
    expect(page.locator("#roles-one")).to_be_visible()
    page.wait_for_function(f"() => !({CREATES})().length")


# ---- The ticked rows (#4688).
MINE = [role(name, "build:builds:list") for name in ("auditor", "builder", "shipper")]
IN_USE = "Role release-manager is used by binding rm-bruno, rm-lead, rm-payments, rm-waits."


def tick(page, name):
  return page.get_by_role("checkbox", name=f"Select {name}", exact=True)


def strip(page):
  return page.locator("#roles-rows .nk-data-table-strip")


def said(page):
  return strip(page).locator("[role=status]")


def stripes(page):
  """The background of each row of the table's body, as drawn."""
  return page.locator("#roles-rows tbody tr").evaluate_all("(rows) => rows.map((row) => getComputedStyle(row).backgroundColor)")


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_zebra_rows_are_on_and_turned_off_by_the_keyboard_and_kept_across_a_reload(still_page, scheme):
  opened, expect = still_page
  page = opened_on(opened, roles_stand(own=[*OWN, *MINE[1:]]), DESK, scheme=scheme)
  on = stripes(page)
  assert on[1] != on[0] and on == [on[at % 2] for at in range(len(on))], on
  button = page.locator("#roles").get_by_role("button", name="Display options")
  button.focus()
  page.keyboard.press("Enter")
  entry = page.get_by_role("menuitemcheckbox", name="Zebra rows")
  expect(entry).to_be_focused()
  expect(entry).to_have_attribute("aria-checked", "true")
  expect(entry.locator("svg")).to_have_count(1)
  page.keyboard.press("Enter")
  expect(page.locator("html")).to_have_attribute("data-zebra", "off")
  expect(button).to_be_focused()
  page.reload()
  page.locator("#roles-rows tbody tr").first.wait_for()
  page.locator("#tabs[data-ready]").wait_for(state="attached")
  expect(page.locator("html")).to_have_attribute("data-zebra", "off")
  off = stripes(page)
  assert len(set(off)) == 1 and off[0] == on[0], off
  button.click()
  expect(entry).to_have_attribute("aria-checked", "false")
  page.keyboard.press("Enter")
  expect(page.locator("html")).to_have_attribute("data-zebra", "on")
  expect(button).to_be_focused()
  # A ticked row, a hovered one and a focused one are told apart by more than the colour: a bar, lines and a ring.
  tick(page, "builder").check()
  row(page, "developer").hover()
  page.wait_for_function("""() => { const rows = [...document.querySelectorAll('#roles-rows tbody tr')];
    const shadow = (of) => getComputedStyle(of.firstElementChild).boxShadow;
    const ticked = rows.find((each) => each.matches('[data-ticked]')), hovered = rows.find((each) => each.matches(':hover'));
    const plain = rows.find((each) => !each.matches('[data-ticked], :hover'));
    return shadow(plain) === 'none' && shadow(ticked).includes('4px') && shadow(hovered) !== 'none' && shadow(hovered) !== shadow(ticked); }""")
  tick(page, "auditor").focus()
  page.keyboard.press("Shift+Tab")
  page.keyboard.press("Tab")
  page.wait_for_function("() => getComputedStyle(document.activeElement).outlineStyle !== 'none'")
  page.evaluate("document.activeElement && document.activeElement.blur()")
  baseline.matches(page, baseline.split_name("roles-zebra", DESK, scheme))


def refuses_in_use(stand):
  """The API's own words for a role a Binding names (cli/src/nereus/authorization_service.py, delete)."""
  wrote = stand.wrote

  def answer(method, path, body):
    done = wrote(method, path, body)
    if method == "DELETE" and done and done[0] == 409:
      return refused(409, "InUse", "role release-manager is used by binding rm-bruno, rm-lead, rm-payments, rm-waits.\n  Delete it first: nereus authorization binding delete rm-bruno")
    return done
  stand.wrote = answer
  return stand


def deletes_of(stand):
  return [each[1].rsplit("/", 1)[1] for each in users.writes(stand) if each[0] == "DELETE"]


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_the_strip_is_always_there_and_says_what_is_ticked(still_page, scheme):
  opened, expect = still_page
  page = opened_on(opened, roles_stand(own=[*OWN, *MINE[1:]]), DESK, scheme=scheme)
  expect(said(page)).to_have_text("8 roles · Tick rows to act on them")
  expect(strip(page).locator("button:visible")).to_have_text(["New binding", "New role"])
  top = page.locator("#roles-rows .nk-data-table-scroll").bounding_box()["y"]
  tick(page, "auditor").check()
  expect(said(page)).to_have_text("1 selected")
  expect(strip(page).locator("button:visible")).to_have_text(["Clear selection", "Delete"])
  tick(page, "builder").check()
  tick(page, "developer").check()
  expect(said(page)).to_have_text("3 selected · 2 of 3 can be deleted")
  expect(strip(page).locator("button:visible")).to_have_text(["Clear selection", "Delete 2 roles"])
  expect(tick(page, "developer")).to_be_focused()
  page.wait_for_function("top => Math.abs(document.querySelector('.nk-data-table-scroll').getBoundingClientRect().top - top) < 1", arg=top)
  # Told by more than the colour: a bar at its start and a heavier name.
  page.wait_for_function("""() => { const row = document.querySelector('#roles-rows tr[data-ticked]'); return getComputedStyle(row.querySelector('a')).fontWeight === '800' && getComputedStyle(row.firstElementChild).boxShadow !== 'none'; }""")
  page.evaluate("document.activeElement && document.activeElement.blur()")
  baseline.matches(page, baseline.split_name("roles-ticked", DESK, scheme))
  strip(page).get_by_role("button", name="Clear selection").click()
  expect(said(page)).to_have_text("8 roles · Tick rows to act on them")
  expect(page.locator("#roles-rows tbody input:checked")).to_have_count(0)
  expect(page.locator("#roles-rows thead input")).to_be_focused()


def test_the_header_ticks_the_page_and_the_ticks_stay_across_a_page_a_sort_a_filter_and_an_opened_role(still_page):
  opened, expect = still_page
  page = opened_on(opened, many_stand(), DESK)
  whole = page.get_by_role("checkbox", name="Select the 25 rows of this page")
  whole.check()
  expect(said(page)).to_have_text("25 selected · 22 of 25 can be deleted")
  whole.uncheck()
  expect(page.locator("#roles-rows tbody input:checked")).to_have_count(0)
  tick(page, "role-02").check()
  page.wait_for_function("node => node.indeterminate", arg=whole.element_handle())
  page.get_by_role("button", name="Next page").click()
  expect(said(page)).to_have_text("1 selected · 1 not on this page")
  tick(page, "role-30").check()
  expect(said(page)).to_have_text("2 selected · 1 not on this page · 2 of 2 can be deleted")
  row(page, "role-31").click()
  expect(page.locator("#roles-name")).to_have_text("role-31")
  page.locator("#app-back").click()
  expect(tick(page, "role-30")).to_be_checked()
  page.locator("#roles-rows thead [data-act=sort]").nth(0).click()
  expect(said(page)).to_contain_text("2 selected")
  filtered(page, "role-0")
  expect(tick(page, "role-02")).to_be_checked()
  expect(said(page)).to_have_text("2 selected · 1 hidden by the filter · 2 of 2 can be deleted")
  # No row is left and the header's checkbox takes no focus: what the strip says does.
  filtered(page, "no such role")
  expect(said(page)).to_have_text("2 selected · 2 hidden by the filter · 2 of 2 can be deleted")
  strip(page).get_by_role("button", name="Clear selection").click()
  expect(said(page)).to_be_focused()


def test_a_read_moves_no_row_while_one_is_ticked_and_the_gone_one_stays_counted(still_page):
  opened, expect = still_page
  stand = roles_stand(own=MINE)
  stand.bindings = stand.bindings[:2]
  stand.publish()
  page = opened_on(opened, stand, DESK)
  tick(page, "auditor").check()
  tick(page, "shipper").focus()
  page.keyboard.press("Space")
  before = ["administrator", "auditor", "builder", "developer", "environment-deployer", "shipper", "team-lead"]
  names_are(page, expect, before)
  stand.roles[:] = [role("aaa-new", "build:builds:list"), *[each for each in stand.roles if each["metadata"]["name"] != "auditor"]]
  stand.publish()
  # The portal reads by itself: the same read its poll makes, on coming back to the window.
  page.evaluate("() => { const now = Date.now; Date.now = () => now() + 60000; document.dispatchEvent(new Event('visibilitychange')); }")
  names_are(page, expect, [*[each for each in before if each != "auditor"], "aaa-new"])
  expect(said(page)).to_have_text("2 selected · 1 no longer exists")
  expect(tick(page, "shipper")).to_be_focused()
  expect(tick(page, "shipper")).to_be_checked()
  # The person's own refresh sorts it again.
  page.locator(".nk-refresh:visible [data-act=refresh]").evaluate("node => node.click()")
  names_are(page, expect, ["aaa-new", *[each for each in before if each != "auditor"]])
  expect(said(page)).to_have_text("2 selected · 1 no longer exists")


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_deleting_three_says_what_became_of_each_and_the_refused_one_stays_ticked(still_page, scheme):
  opened, expect = still_page
  stand = refuses_in_use(roles_stand(own=[*OWN, *MINE[1:]]))
  page = opened_on(opened, stand, DESK, scheme=scheme)
  for name in ("auditor", "release-manager", "shipper", "developer"):
    tick(page, name).check()
  strip(page).get_by_role("button", name="Delete 3 roles").click()
  dialog = page.locator(".nk-several")
  expect(dialog).to_have_accessible_name("Delete 3 roles?")
  expect(dialog.locator(".project-delete-name")).to_have_text(["auditor", "release-manager", "shipper"])
  expect(dialog.locator(".nk-dialog-text")).to_have_text("A role somebody has is not deleted, so nobody loses access. 1 selected is left out: you cannot delete it here.")
  # Enter never deletes by accident.
  expect(dialog.get_by_role("button", name="Cancel")).to_be_focused()
  assert deletes_of(stand) == []
  baseline.matches(page, baseline.split_name("roles-delete-several", DESK, scheme))
  dialog.get_by_role("button", name="Delete").click()
  expect(dialog).to_have_accessible_name("2 of 3 roles deleted")
  expect(dialog.locator(".project-delete-line")).to_have_text(["Deleted", IN_USE, "Deleted"])
  expect(dialog.locator(".nk-dialog-text")).to_have_text("The ones not deleted are still selected.")
  expect(dialog.get_by_role("button")).to_have_text(["Close"])
  assert deletes_of(stand) == ["auditor", "release-manager", "shipper"]
  baseline.matches(page, baseline.split_name("roles-deleted-some", DESK, scheme))
  page.keyboard.press("Enter")
  expect(dialog).to_have_count(0)
  names_are(page, expect, ["administrator", "builder", "developer", "environment-deployer", "release-manager", "team-lead"])
  expect(said(page)).to_have_text(f"2 selected · 1 of 2 can be deleted · Not deleted: {IN_USE}")
  expect(row(page, "release-manager").locator("xpath=..").locator(".nk-state-chip")).to_have_text("Not deleted")
  expect(page.locator("#roles-rows tbody input:focus")).to_have_count(1)
  # Its mark goes with its tick.
  tick(page, "release-manager").uncheck()
  expect(tick(page, "release-manager")).to_be_focused()
  expect(page.locator("#roles-rows .nk-state-chip")).to_have_count(0)


def test_a_role_made_again_under_its_name_is_never_deleted_by_the_tick_of_the_one_before(still_page):
  opened, expect = still_page
  stand = roles_stand(own=MINE)
  page = opened_on(opened, stand, DESK)
  for name in ("auditor", "builder", "shipper"):
    tick(page, name).check()

  def again(name, uid):
    next(each for each in stand.roles if each["metadata"]["name"] == name)["metadata"]["uid"] = uid
    stand.publish()

  # Seen by a read: the tick is gone, and the new one is not ticked.
  again("auditor", "uid-second")
  page.locator(".nk-refresh:visible [data-act=refresh]").evaluate("node => node.click()")
  expect(said(page)).to_have_text("3 selected · 1 no longer exists · 2 of 2 can be deleted")
  expect(tick(page, "auditor")).not_to_be_checked()
  # Seen by none: made again while the question is open.
  strip(page).get_by_role("button", name="Delete 2 roles").click()
  again("builder", "uid-third")
  dialog = page.locator(".nk-several")
  dialog.get_by_role("button", name="Delete").click()
  expect(dialog.locator(".project-delete-line")).to_have_text(["It was deleted and made again since you selected it: this one stays.", "Deleted"])
  dialog.get_by_role("button", name="Close").click()
  expect(row(page, "builder")).to_be_visible()
  expect(tick(page, "builder")).not_to_be_checked()
  assert deletes_of(stand) == ["shipper"]


def test_the_reasons_of_several_that_failed_are_read_with_the_keys_after_the_question_closed(still_page):
  opened, expect = still_page
  stand = roles_stand(own=MINE)
  wrote = stand.wrote
  stand.wrote = lambda method, path, body: refused(403, "Forbidden", f"no delete of {path.rsplit('/', 1)[1]} for you.") if method == "DELETE" else wrote(method, path, body)
  page = opened_on(opened, stand, DESK)
  for name in ("auditor", "shipper"):
    tick(page, name).check()
  strip(page).get_by_role("button", name="Delete 2 roles").click()
  page.locator('.nk-several [data-act="ok"]').click()
  page.locator('.nk-several [data-act="close"]').click()
  why = strip(page).locator("details")
  expect(why.locator("summary")).to_have_text("2 were not deleted: see why")
  expect(why.locator("li").first).to_be_hidden()
  why.locator("summary").focus()
  page.keyboard.press("Enter")
  expect(why.locator("li")).to_have_text(["auditor: No delete of auditor for you.", "shipper: No delete of shipper for you."])
  expect(why.locator("li").first).to_be_visible()
  baseline.assert_no_overflow(page)
  tick(page, "auditor").uncheck()
  expect(why).to_be_hidden()
  expect(said(page)).to_have_text("1 selected · Not deleted: No delete of shipper for you.")


def test_the_focus_finds_the_next_row_whatever_its_name(still_page):
  opened, expect = still_page
  odd = 'b"]odd'
  stand = roles_stand(own=[*MINE, role(odd, "build:builds:list")], platform=[])
  page = opened_on(opened, stand, DESK)
  for name in ("auditor", "builder", "shipper"):
    tick(page, name).check()
  strip(page).get_by_role("button", name="Delete 3 roles").click()
  page.locator('.nk-several [data-act="ok"]').click()
  green(page, expect, "Roles auditor, builder, shipper deleted")
  expect(page.locator("#roles-rows tbody a")).to_have_text([odd])
  expect(page.locator("#roles-rows tbody a")).to_be_focused()


def test_several_that_all_go_end_in_the_green(still_page):
  opened, expect = still_page
  stand = roles_stand(own=MINE)
  page = opened_on(opened, stand, DESK)
  for name in ("auditor", "shipper"):
    tick(page, name).check()
  strip(page).get_by_role("button", name="Delete 2 roles").click()
  page.locator('.nk-several [data-act="ok"]').click()
  green(page, expect, "Roles auditor, shipper deleted")
  names_are(page, expect, ["administrator", "builder", "developer", "environment-deployer", "team-lead"])
  expect(said(page)).to_have_text("5 roles · Tick rows to act on them")
  expect(row(page, "builder")).to_be_focused()
  assert deletes_of(stand) == ["auditor", "shipper"]


def test_one_ticked_is_asked_about_as_in_its_own_screen(still_page):
  opened, expect = still_page
  page = opened_on(opened, roles_stand(own=MINE), DESK)
  tick(page, "shipper").check()
  strip(page).get_by_role("button", name="Delete", exact=True).click()
  dialog = page.locator(".project-delete[data-state=ready]")
  expect(dialog.locator(".nk-dialog-title")).to_have_text("Delete shipper?")
  dialog.locator('[data-act="ok"]').click()
  green(page, expect, "Role shipper deleted")
  expect(said(page)).to_have_text("6 roles · Tick rows to act on them")


def test_can_i_is_asked_of_a_role_as_it_is_ticked_once_per_owner(still_page):
  opened, expect = still_page
  pay = node("project", org.PAY)
  stand = roles_stand(me=org.BOTH, own=[role("here", "build:builds:list", owner=pay), role("here-too", "build:builds:list", owner=pay), role("wide", "build:builds:list")])
  wrote = stand.wrote
  asked = []

  def answer(method, path, body):
    if path != CAN_I:
      return wrote(method, path, body)
    owner = (body.get("owner") or {}).get("id")
    if body["verb"] == "delete" and body["kinds"] == "roles":
      asked.append(owner)
      return 200, {"allowed": owner == org.PAY}
    return 200, {"allowed": body["verb"] in ("list", "get")}
  stand.wrote = answer
  page = opened_on(opened, stand, DESK)
  names_are(page, expect, ["administrator", "developer", "environment-deployer", "here", "here-too", "team-lead", "wide"])
  assert asked == []
  tick(page, "wide").check()
  expect(said(page)).to_have_text("1 selected · you cannot delete it here")
  expect(strip(page).locator("button:visible")).to_have_text(["Clear selection"])
  tick(page, "here").check()
  expect(said(page)).to_have_text("2 selected · 1 of 2 can be deleted")
  before = len(asked)
  tick(page, "here-too").check()
  expect(said(page)).to_have_text("3 selected · 2 of 3 can be deleted")
  assert len(asked) == before and org.PAY in asked


def test_the_ticks_are_a_desktop_s_alone(still_page):
  """#4688: under 840 px Roles shows no checkbox, and nothing ticked is lost on the way back."""
  opened, expect = still_page
  page = opened_on(opened, roles_stand(), DESK)
  tick(page, "auditor").check()
  page.set_viewport_size({"width": 839, "height": 900})
  expect(page.locator("#roles-rows .nk-pane-row")).to_have_count(6)
  expect(page.locator("#roles input[type=checkbox], .nk-data-table-strip")).to_have_count(0)
  page.set_viewport_size({"width": 1024, "height": 768})
  expect(tick(page, "auditor")).to_be_checked()
  baseline.assert_no_overflow(page)


@pytest.mark.parametrize("size", [PHONE, SHORT])
def test_a_phone_has_no_checkbox(still_page, size):
  opened, expect = still_page
  page = opened_on(opened, roles_stand(), size)
  expect(page.locator("#roles-rows .nk-pane-row")).to_have_count(6)
  expect(page.locator("#roles input[type=checkbox], .nk-data-table-strip")).to_have_count(0)


@pytest.mark.parametrize("size", [PHONE, SHORT])
def test_a_phone_s_opened_role_has_one_title_and_one_way_back(still_page, size):
  opened, expect = still_page
  page = opened_on(opened, roles_stand(), size, "#/roles/administrator")
  expect(page.locator("#app-title")).to_have_text("administrator")
  expect(page.locator("#app-subtitle")).to_have_text("Built in · it never changes")
  expect(page.get_by_text("administrator", exact=True).filter(visible=True)).to_have_count(1)
  expect(page.locator("#roles-back")).to_be_hidden()
  # What the bar has no room for stays: the mark and the facts, as the mockup.
  expect(page.locator("#roles-head .teams-tags")).to_have_text("Built in")
  expect(page.locator("#roles-facts")).to_be_visible()
  expect(page.locator("#roles-facts dt")).to_have_text(["Rules", "Bindings", "Can be given"])
  page.locator("#roles-main").evaluate("(node) => node.lastElementChild.scrollIntoView({ block: 'end' })")
  expect(page.get_by_text("administrator", exact=True).filter(visible=True)).to_have_count(1)
  page.locator("#app-back").click()
  expect(row(page, "administrator")).to_be_visible()
  expect(page.locator("#app-title")).to_have_text("Roles")


def test_a_rule_that_gives_everything_shows_a_notice_and_one_with_no_words_is_the_rule_itself(still_page):
  opened, expect = still_page
  stand = roles_stand(own=[role("odd", "*:projects:list,get")])
  page = opened_on(opened, stand, DESK, "#/roles/administrator")
  expect(page.locator("#roles-allows td", has=page.locator(".role-rule-warned"))).to_have_text("Do everything, in every Reef, but not connect to an Environment.")
  expect(page.locator("#roles-allows .role-rule-warned")).to_be_visible()
  page.locator("#app-back").click()
  expect(cell(page, "administrator", "Gives")).to_have_text("Everything")
  row(page, "odd").click()
  for each in allows(page, DESK):
    expect(each).to_have_text(["*:projects:list,get"])
  expect(page.locator("#roles-allows .role-rule-warned")).to_have_count(0)


@pytest.mark.parametrize("size", SIZES)
def test_a_long_name_many_bindings_and_markup_stay_inside_and_are_text(still_page, size):
  opened, expect = still_page
  stand = roles_stand(own=[role(LONG, "release:<img src=x onerror=window.bad=1>:list,get", owner=node("project", org.PAY))])
  stand.bindings = [binding(f"b-{at:02}", LONG, node("project", org.PAY), user=f"person-{at:02}") for at in range(30)]
  stand.publish()
  page = opened_on(opened, stand, size, f"#/roles/{LONG}")
  expect(holders(page, size)).to_have_count(25 if size == DESK else 20)
  expect(page.locator("#roles-main img")).to_have_count(0)
  baseline.assert_no_overflow(page)
  if size == DESK:
    # The table pages; under one page it has no foot.
    expect(page.locator("#roles-allows .nk-data-table-foot")).to_be_hidden()
    page.locator("#roles-holders").get_by_role("button", name="Next page").click()
    expect(holders(page, size)).to_have_count(5)
    page.wait_for_function("() => window.bad === undefined")
    return
  everyone = page.get_by_role("button", name="Show all")
  everyone.click()
  expect(page.locator("#roles-holders .nk-row")).to_have_count(30)
  expect(page.locator('[data-binding="b-20"]')).to_be_focused()
  page.wait_for_function("() => window.bad === undefined")


def test_the_filter_reads_names_and_what_a_rule_says(still_page):
  opened, expect = still_page
  page = opened_on(opened, roles_stand(), PHONE)
  page.locator("#roles-filter").fill("deliveries")
  names_are(page, expect, ["release-manager"])
  page.locator("#roles-filter").fill("nothing like it")
  expect(page.locator("#roles-rows .nk-pane-none")).to_have_text("No role matches the filter.")


def test_with_no_role_of_your_own_the_table_says_it_and_none_opens_alone(still_page):
  opened, expect = still_page
  page = opened_on(opened, roles_stand(own=[]), DESK)
  expect(page.locator("#roles-rows .nk-data-table-note")).to_have_text("No role of your own yet.")
  expect(page.locator("#roles-one")).to_be_hidden()


def test_a_binding_whose_team_or_person_is_gone_says_so(still_page):
  opened, expect = still_page
  stand = roles_stand()
  stand.bindings = [binding("a-team", "auditor", team="team-0000000000"), binding("b-user", "auditor", user="zoe")]
  stand.publish()
  page = opened_on(opened, stand, DESK, "#/roles/auditor")
  expect(page.locator("#roles-holders .nk-state-chip")).to_have_text(["Not found", "Not found"])


@pytest.mark.parametrize("size", SIZES)
def test_who_may_not_list_the_roles_is_told_so_and_the_menu_offers_none(still_page, size):
  opened, expect = still_page
  stand = roles_stand(me=org.BOTH, own=[], platform=[])
  page = opened_on(opened, stand, size)
  expect(page.locator("#roles-whole .nk-empty-title")).to_have_text("You may not see the roles of example")
  expect(page.locator('#tabs [data-tab="roles"]')).to_have_count(0)
  baseline.assert_no_overflow(page)


def test_an_organization_s_administrator_sees_theirs_and_that_the_platform_s_are_hidden(still_page):
  opened, expect = still_page
  stand = roles_stand(me=org.BOTH, platform=[])
  stand.can[("roles", org.ORG)] = YES
  stand.bindings = []
  stand.publish()
  page = opened_on(opened, stand, DESK, "#/roles/auditor")
  expect(page.locator('#tabs [data-tab="roles"]')).to_have_count(1)
  # A Binding elsewhere is not theirs to read: the screen says only what it saw.
  expect(page.locator("#roles-holders .role-none")).to_have_text("Nobody you can see has it.")
  page.locator("#app-back").click()
  expect(page.locator("#roles-rows .nk-data-table-note")).to_have_text("You may not see the platform's roles.")
  expect(cell(page, "auditor", "Bindings").get_by_label("Not known")).to_have_count(1)


def with_reefs(can):
  """A person of two Organizations on an instance whose Reefs make the phone's menu a drawer; can: what can-i says of the roles."""
  stand = roles_stand(me=org.BOTH, own=[], platform=[])
  stand.can[("roles", org.ORG)] = can
  stand.reads["/v1/screens"] = (200, {"items": [org.navigation.USAGE, *org.navigation.MORE]})
  return stand


def asked_of_roles(stand):
  return [body for body in stand.sent("POST", CAN_I) if body.get("kinds") == "roles"]


def test_a_reef_s_screen_asks_nothing_of_the_roles_until_the_menu_opens(still_page):
  """The staff screen of a talk among them: with the menu away, the shell asks for nothing it does not show."""
  opened, expect = still_page
  stand = with_reefs(YES)
  page = opened(stand, PHONE, "light", org.NOW, "#/usage/usage")
  page.locator("#screen:not([hidden])").wait_for()
  page.locator("#tabs[data-ready]").wait_for(state="attached")
  page.wait_for_load_state("networkidle")
  assert asked_of_roles(stand) == []
  page.locator("#menu").click()
  expect(page.locator('#tabs [data-tab="roles"]')).to_have_count(1)
  page.locator('#tabs button[data-area="work"]').click()
  expect(page.locator('#tabs [data-tab="roles"]')).to_be_visible()


def test_the_roles_entry_never_joins_the_area_a_person_is_reading(still_page):
  opened, expect = still_page
  stand = with_reefs(YES)
  gate = stand.hold("POST", CAN_I)
  page = opened(stand, PHONE, "light", org.NOW, "#/teams")
  page.locator("#tabs[data-ready]").wait_for(state="attached")
  with page.expect_response(lambda answer: answer.url.endswith(CAN_I) and "roles" in answer.request.post_data and org.ORG in answer.request.post_data):
    page.locator("#menu").click()
    expect(page.locator("#menu-panel-work[data-open]")).to_have_count(1)
    gate.set()
  page.wait_for_load_state("networkidle")
  expect(page.locator('#tabs [data-tab="roles"]')).to_have_count(0)
  page.keyboard.press("Escape")
  expect(page.locator('#tabs [data-tab="roles"]')).to_have_count(1)


def test_roles_not_read_are_said_and_tried_again(still_page):
  opened, expect = still_page
  stand = roles_stand()
  stand.reads[ROLES] = (503, {"error": {"code": "AuthorizationDown", "message": "openfga: connection refused"}})
  page = opened_on(opened, stand, PHONE)
  expect(page.locator("#roles-whole .nk-empty-title")).to_have_text("The roles could not be read")
  expect(page.locator("#roles")).not_to_contain_text("openfga")
  stand.publish()
  page.get_by_role("button", name="Try again").click()
  expect(row(page, "auditor")).to_be_visible()


def test_bindings_not_read_never_say_that_nobody_has_it(still_page):
  opened, expect = still_page
  stand = roles_stand()
  stand.reads[BINDINGS] = (503, {"error": {"code": "Unavailable", "message": "x"}})
  page = opened_on(opened, stand, DESK, "#/roles/auditor")
  expect(page.locator("#roles-holders .role-none")).to_have_text("Who has it could not be read.")
  page.locator("#app-back").click()
  expect(cell(page, "auditor", "Bindings").get_by_label("Not known")).to_have_count(1)


def test_the_screen_speaks_portuguese(still_page):
  opened, expect = still_page
  page = opened_on(opened, roles_stand(), DESK, "#/roles/auditor")
  page.locator('[data-language="pt-BR"]').first.dispatch_event("click")
  expect(allows(page, DESK)[0]).to_have_text("Ver tudo, em todos os Reefs.")
  page.locator("#app-back").click()
  expect(page.locator("#roles-rows thead th[aria-sort]")).to_have_text(["Nome", "Origem", "Dá", "Bindings", "Pode ser dado"])
  expect(page.locator("#roles-rows .nk-data-table-foot")).to_contain_text("Mostrando 1 a 6 de 6")
  expect(said(page)).to_have_text("6 papéis · Marque linhas para agir sobre elas")


# ---- New role, Edit role and Delete.
# The form of a role: New role is a dialog (#4870), Edit role and New binding the sheet.
SHEET = "dialog:is(.nk-sheet, .nk-form-dialog)"


def new_role(page, alone=False):
  """Presses New role over the desktop's table (#4687), or on a phone the + once it shows the actions the person has: New role alone, or Create, a dial, with New binding too. Read before
  can-i answered it is still hidden, or has one action of the two."""
  if page.locator("#roles-split").get_attribute("data-list") == "table":
    page.locator(".nk-data-table-tools button[data-role]").nth(0 if alone else 1).filter(has_text="New role").click()
  else:
    page.locator(f'#shell-fab[aria-label="{"New role" if alone else "Create"}"]:visible').click()
    if not alone:
      page.get_by_role("menuitem", name="New role").click()
  page.locator(f"{SHEET} .role-form").wait_for()


def chip(page, group, name):
  """A choice of the rule being written: a kind (kinds) or an action (verbs), * being the one that takes them all."""
  return page.locator(f'{SHEET} [data-chips="{group}"] [data-id="{name}"]')


def write_rule(page):
  """The card of a new rule: a role with none has it open, once the instance said what it offers."""
  page.locator(f'{SHEET} :is([data-act="add-rule"], .role-editor input[name="reef"])').first.wait_for()
  if not page.locator(f'{SHEET} .role-editor').count():
    page.locator(f'{SHEET} [data-act="add-rule"]').click()
  page.locator(f'{SHEET} .role-editor input[name="reef"]').wait_for()


def choose_reef(page, name):
  page.locator(f'{SHEET} .role-editor input[name="reef"]').click()
  page.locator(f'{SHEET} .nk-search-list-options [data-id="{name}"]').click()


def add_rule(page, reef, kinds, verbs):
  write_rule(page)
  choose_reef(page, reef)
  for kind in kinds:
    chip(page, "kinds", kind).click()
  for verb in verbs:
    chip(page, "verbs", verb).click()
  page.locator(f'{SHEET} [data-act="rule-add"]').click()


def row_act(page, name, act, size):
  """Presses a role's action: on a desktop in the shell's row over its own screen (#4691), a row of the table having none (#4687); by its menu (Shift+F10, as the long press) on a phone."""
  if size == DESK:
    row(page, name).click()
    page.locator(f'#shell-commands [data-act="{act}"]').click()
  else:
    label = page.locator(f'#roles-rows .nk-swipe[data-key="{name}"] .nk-swipe-act[data-id="{act}"]').get_attribute("title")
    row(page, name).focus()
    page.keyboard.press("Shift+F10")
    page.locator('.nk-menu [role="menuitem"]', has_text=label).click()


def in_view(page, expect, selector):
  for button in page.locator(selector).all():
    expect(button).to_be_in_viewport(ratio=1)


@pytest.mark.parametrize("size", SIZES)
def test_a_role_is_made_of_what_the_instance_offers_and_marked_in_the_list(still_page, size):
  opened, expect = still_page
  stand = roles_stand()
  page = opened_on(opened, stand, size)
  new_role(page)
  expect(page.locator(f"{SHEET} .role-gives")).to_have_text("Nobody gets anything until you give this role.")
  # Nothing named and no rule: said beside each, and nothing sent.
  page.locator(f'{SHEET} [data-act="ok"]').click()
  expect(page.locator(f"{SHEET} .nk-field-error:not([hidden])")).to_have_text(["Name is required.", "A role needs one rule at least."])
  page.locator(f'{SHEET} input[name="name"]').fill("shipper")
  write_rule(page)
  page.locator(f'{SHEET} .role-editor input[name="reef"]').click()
  reefs = page.locator(f"{SHEET} .nk-search-list-options li")
  expect(reefs).to_have_count(5)
  for at, name in enumerate(["*", "build", "environment", "release", "teams"]):
    expect(reefs.nth(at)).to_have_attribute("data-id", name)
  # Connect is offered where it means something: on Environments (#3440).
  expect(chip(page, "verbs", "connect")).to_have_count(0)
  choose_reef(page, "environment")
  chip(page, "kinds", "environments").click()
  expect(chip(page, "verbs", "connect")).to_have_count(1)
  chip(page, "verbs", "see").click()
  expect(page.locator(f"{SHEET} .role-says")).to_have_text("This rule: See Environments.")
  baseline.assert_no_overflow(page)
  if size != DESK:
    page.wait_for_function(FINGERS, arg=SHEET, timeout=5000)
  users.shot(page, "role-new", size)
  page.locator(f'{SHEET} [data-act="rule-add"]').click()
  add_rule(page, "release", ["releases"], ["see", "create"])
  page.locator(f'{SHEET} [data-act="cli"]').click()
  told = page.locator(".nk-cli .nk-term").last
  for part in ("nereus authorization role create shipper", "--rule 'environment:environments:list,get'", "--rule 'release:releases:list,get,create'"):
    expect(told).to_contain_text(part)
  page.keyboard.press("Escape")
  page.locator(f'{SHEET} [data-act="ok"]').click()
  made(page, expect, "shipper")
  row(page, "shipper").click()
  expect(allows(page, size)[1]).to_have_text(["environment:environments:list,get", "release:releases:list,get,create"][::-1 if size == DESK else 1])
  assert users.writes(stand) == [("PUT", f"{ROLES}/shipper", {"spec": {"owner": {"kind": "Organization", "id": org.ORG}, "rules": rules("environment:environments:list,get", "release:releases:list,get,create")}, "mustNotExist": True})]


def test_a_new_role_sits_where_the_person_says_and_only_where_they_may(still_page):
  opened, expect = still_page
  stand = roles_stand(me=org.BOTH, platform=[])
  stand.can[("roles", org.ORG)] = YES
  page = opened_on(opened, stand, DESK)
  new_role(page, alone=True)
  # Not the whole installation: can-i said no there, and yes at the Organization.
  place = page.locator(f'{SHEET} [data-pick="owner"]')
  expect(place).to_contain_text("Organization example")
  place.click()
  expect(page.locator('.nk-menu [role^="menuitem"]')).to_have_text(["Organization example", "Another Project…"])
  page.keyboard.press("Escape")
  page.locator(f'{SHEET} input[name="name"]').fill("ours")
  add_rule(page, "build", ["*"], ["*"])
  page.locator(f'{SHEET} [data-act="ok"]').click()
  expect(page.locator(SHEET)).to_have_count(0)
  assert users.writes(stand)[0][2]["spec"]["owner"] == {"kind": "Organization", "id": org.ORG}


@pytest.mark.parametrize("size", SIZES)
def test_edit_says_how_many_bindings_a_change_reaches_and_marks_what_is_new(still_page, size):
  opened, expect = still_page
  stand = roles_stand()
  page = opened_on(opened, stand, size)
  row_act(page, "release-manager", "edit", size)
  gives = page.locator(f"{SHEET} .role-gives")
  # Four Bindings, one of which waits for its approval and gives nothing yet.
  expect(gives).to_have_text("It changes at once for the 3 Bindings of this role.")
  ok = page.locator(f'{SHEET} [data-act="ok"]')
  expect(ok).to_be_disabled()
  page.get_by_role("button", name="Delete the rule: See and deploy Deliveries.").click()
  add_rule(page, "*", [], ["*"])
  expect(page.locator(f"{SHEET} .role-rule-new")).to_have_text(["new"])
  expect(gives).to_have_attribute("data-tone", "warning")
  expect(gives).to_contain_text("Whoever has it may do everything, but not connect to an Environment.")
  expect(gives).to_contain_text("It changes at once for the 3 Bindings of this role. 1 rule added, 1 removed.")
  in_view(page, expect, f"{SHEET} .nk-sheet-actions button")
  baseline.assert_no_overflow(page)
  users.shot(page, "role-edit", size)
  page.locator(f'{SHEET} [data-act="yaml"]').click()
  expect(page.locator(".nk-cli .nk-term").last).to_contain_text("kind: Role")
  page.keyboard.press("Escape")
  ok.click()
  green(page, expect, "Role release-manager saved")
  assert users.writes(stand) == [("PUT", f"{ROLES}/release-manager", {"spec": {"owner": node("project", org.PAY), "rules": rules("release:releases:list,get,create,apply,delete", "*:*:*")}, "mustNotExist": False})]


def test_a_role_another_person_changed_meanwhile_is_not_written_over(still_page):
  opened, expect = still_page
  stand = roles_stand()
  page = opened_on(opened, stand, DESK, "#/roles/auditor")
  page.locator('#shell-commands [data-act="edit"]').click()
  add_rule(page, "build", ["builds"], ["see"])
  stand.roles[0]["spec"] = {"rules": rules("teams:teams:list")}
  stand.publish()
  page.locator(f'{SHEET} [data-act="ok"]').click()
  red_of(page, expect, "Role auditor was not saved", "It changed meanwhile: close and open it again.", KEPT)
  assert users.writes(stand) == []


KEPT = "What you typed is still in the form."
COPY = "What you typed is still in the form: copy it, then sign in again."


@pytest.mark.parametrize("status, code, message, said", [
  (403, "Forbidden", MORE, "It allows more than you have there: ask an administrator."), (403, "Forbidden", "you may not apply roles", "You may not do this: ask an administrator."),
  (503, "AuthorizationDown", "openfga is down", "The platform could not check it, so nothing changed."),
  (409, "Conflict", "another change of who may do what is being written: run it again. Nothing was changed.", "Another change was being written: try again."),
  (401, "Unauthorized", "the token expired", "Your session ended: sign in again."),
])
def test_a_refused_role_says_why_in_one_sentence_and_keeps_the_form(still_page, status, code, message, said):
  opened, expect = still_page
  stand = roles_stand()
  stand.answers[("PUT", f"{ROLES}/shipper")] = refused(status, code, message)
  page = opened_on(opened, stand, SHORT)
  new_role(page)
  page.locator(f'{SHEET} input[name="name"]').fill("shipper")
  add_rule(page, "build", ["builds"], ["see"])
  page.locator(f'{SHEET} [data-act="ok"]').click()
  fail = page.locator(f"{SHEET} .nk-form-dialog-fail")
  expect(fail.locator("b, p")).to_have_text(["Role shipper was not created", said, COPY if status == 401 else KEPT])
  expect(page.locator(f"{SHEET} .role-rule-exact")).to_have_text("build:builds:list,get")


@pytest.mark.parametrize("size", SIZES)
def test_a_rule_still_in_the_editor_stops_the_save(still_page, size):
  """A choice made and not added is never left out in silence: Save stops there, and the focus is on the editor."""
  opened, expect = still_page
  stand = roles_stand()
  page = opened_on(opened, stand, size)
  new_role(page)
  page.locator(f'{SHEET} input[name="name"]').fill("shipper")
  add_rule(page, "build", ["builds"], ["see"])
  write_rule(page)
  choose_reef(page, "release")
  chip(page, "kinds", "releases").click()
  save, error = page.locator(f'{SHEET} [data-act="ok"]'), page.locator(f"{SHEET} .role-editor > .nk-field-error")
  save.click()
  expect(error).to_have_text("Add this rule first, or cancel it.")
  expect(error).to_be_in_viewport()
  expect(page.locator(f"{SHEET} .role-editor :focus")).to_have_count(1)
  assert users.writes(stand) == []
  chip(page, "verbs", "create").click()
  expect(error).to_be_hidden()
  save.click()
  expect(error).to_be_visible()
  expect(page.locator(f'{SHEET} [data-act="rule-add"]')).to_be_focused()
  page.locator(f'{SHEET} [data-act="rule-add"]').click()
  # An editor opened with nothing chosen holds nothing back.
  write_rule(page)
  save.click()
  made(page, expect, "shipper")
  assert users.writes(stand)[0][2]["spec"]["rules"] == rules("build:builds:list,get", "release:releases:create")


def test_a_connect_chosen_leaves_with_its_chip(still_page):
  opened, expect = still_page
  stand = roles_stand()
  stand.reads[KINDS] = (200, {"items": [*OFFERED, {"reef": "environment", "kind": "Class", "plural": "classes"}]})
  page = opened_on(opened, stand, DESK)
  new_role(page)
  write_rule(page)
  choose_reef(page, "environment")
  for group, name in (("kinds", "environments"), ("verbs", "connect"), ("verbs", "see"), ("kinds", "classes"), ("kinds", "environments")):
    chip(page, group, name).click()
  expect(chip(page, "verbs", "connect")).to_have_count(0)
  expect(page.locator(f"{SHEET} .role-says")).to_have_text("This rule: See Classes.")


def asks(gate="payments"):
  """can-i's no to a create that a Gate would hold for the person (ADR 0031)."""
  return 200, {"allowed": False, "ask": {"gate": f"authorization/gates/{gate}", "approvers": []}}


def held_by_gate(stand, kind, items):
  """The API's answer to that create: the object written with the hold, and its Approval."""
  wrote = stand.wrote

  def held(method, path, body):
    done = wrote(method, path, body)
    if method == "PUT" and path.startswith(kind):
      items[-1]["metadata"]["annotations"] = {f"{ANNOTATIONS}/approval": "apr-2"}
      stand.publish()
      return 200, {**done[1], "held": {"approval": "apr-2", "gate": "payments", "approvers": [], "written": True}}
    return done
  stand.wrote = held


@pytest.mark.parametrize("size", [PHONE, DESK])
def test_a_role_a_gate_holds_is_offered_and_says_that_it_waits(still_page, size):
  opened, expect = still_page
  stand = roles_stand(me=org.BOTH)
  stand.can[("roles", org.ORG)] = asks()
  held_by_gate(stand, ROLES, stand.roles)
  page = opened_on(opened, stand, size)
  new_role(page, alone=True)
  # Said before the button is pressed, of the place chosen.
  gives = page.locator(f"{SHEET} .role-gives")
  expect(gives).to_have_text("Nobody gets anything until you give this role. It waits for approval first.")
  page.locator(f'{SHEET} input[name="name"]').fill("shipper")
  add_rule(page, "build", ["builds"], ["see"])
  expect(gives).to_contain_text("It waits for approval first.")
  page.locator(f'{SHEET} [data-act="ok"]').click()
  expect(page.locator(".nk-snack")).to_contain_text("Role shipper waits for approval")
  # In the list, marked, with the focus on it.
  expect(row(page, "shipper")).to_be_focused()
  state = page.locator("#roles-rows [data-fresh] .nk-state-chip")
  expect(state).to_have_text("Waits for approval")
  expect(state).to_be_visible()


def test_a_role_that_waits_for_approval_offers_no_edit(still_page):
  """The API refuses every change of it until then (409 Held), whoever asks."""
  opened, expect = still_page
  page = opened_on(opened, roles_stand(own=[*OWN, role("waiting", "build:builds:list", approval="apr-3")]), DESK, "#/roles/waiting")
  expect(page.locator("#roles-fields .nk-state-chip")).to_have_text("Waits for approval")
  expect(page.locator('#shell-commands [data-act="delete"]')).to_have_count(1)
  expect(page.locator('#shell-commands [data-act="edit"]')).to_have_count(0)
  page.locator("#app-back").click()
  expect(page.locator("#roles-rows .nk-state-chip")).to_have_text("Waits for approval")
  row(page, "auditor").click()
  expect(page.locator('#shell-commands [data-act="edit"]')).to_have_count(1)


def test_a_place_where_the_person_may_create_says_nothing_of_approval(still_page):
  """A Gate at the installation, and a right of their own at the Organization: each place says its own."""
  opened, expect = still_page
  stand = roles_stand(me=org.BOTH)
  stand.can.update({("roles", None): asks(), ("roles", org.ORG): YES})
  page = opened_on(opened, stand, DESK)
  new_role(page, alone=True)
  gives = page.locator(f"{SHEET} .role-gives")
  expect(gives).to_have_text("Nobody gets anything until you give this role.")
  chosen(page, "owner", "The whole installation")
  expect(gives).to_contain_text("It waits for approval first.")
  chosen(page, "owner", "Organization example")
  expect(gives).to_have_text("Nobody gets anything until you give this role.")


def test_a_taken_name_is_said_beside_it(still_page):
  opened, expect = still_page
  page = opened_on(opened, roles_stand(), PHONE)
  new_role(page)
  page.locator(f'{SHEET} input[name="name"]').fill("administrator")
  add_rule(page, "build", ["builds"], ["see"])
  page.locator(f'{SHEET} [data-act="ok"]').click()
  expect(page.locator(f"{SHEET} .nk-field-error:not([hidden])")).to_have_text("Another role has this name: choose another.")


def test_what_the_instance_offers_not_read_is_said_and_read_again(still_page):
  opened, expect = still_page
  stand = roles_stand()
  stand.reads[KINDS] = (503, {"error": {"code": "Unavailable", "message": "x"}})
  page = opened_on(opened, stand, PHONE)
  new_role(page)
  expect(page.locator(f"{SHEET} .role-hint")).to_have_text("What this instance offers could not be read.")
  stand.publish()
  page.locator(f'{SHEET} [data-act="kinds-again"]').click()
  choose_reef(page, "release")
  expect(chip(page, "kinds", "releases")).to_be_visible()


@pytest.mark.parametrize("size", SIZES)
def test_a_role_nobody_has_is_deleted_in_two_presses_with_its_buttons_in_view(still_page, size):
  opened, expect = still_page
  stand = roles_stand()
  page = opened_on(opened, stand, size)
  row_act(page, "auditor", "delete", size)
  dialog = page.locator(".project-delete[data-state=ready]")
  expect(dialog.locator(".nk-dialog-title")).to_have_text("Delete auditor?")
  expect(dialog.locator(".nk-dialog-text")).to_have_text("Nobody has it, so nobody loses access.")
  expect(dialog.locator("input")).to_have_count(0)
  in_view(page, expect, ".project-delete button")
  users.shot(page, "role-delete", size)
  dialog.locator('[data-act="ok"]').click()
  green(page, expect, "Role auditor deleted")
  left = ["release-manager", "administrator", "developer", "environment-deployer", "team-lead"]
  names_are(page, expect, sorted(left) if size == DESK else left)
  assert [each[:2] for each in users.writes(stand)] == [("DELETE", f"{ROLES}/auditor?dryRun=true"), ("DELETE", f"{ROLES}/auditor")]


@pytest.mark.parametrize("size", SIZES)
def test_a_role_in_use_is_not_deleted_and_says_who_has_it(still_page, size):
  opened, expect = still_page
  stand = roles_stand()
  page = opened_on(opened, stand, size)
  row_act(page, "release-manager", "delete", size)
  dialog = page.locator(".project-delete[data-state=held]")
  expect(dialog.locator(".nk-dialog-title")).to_have_text("release-manager is still in use")
  expect(dialog.locator(".project-delete-name")).to_have_text(["bruno", "Whoever is tech-lead in checkout", "Every member of payments", "carla"])
  expect(dialog.locator('[data-act="ok"]')).to_have_count(0)
  in_view(page, expect, ".project-delete button")
  users.shot(page, "role-held", size)
  assert [each[:2] for each in users.writes(stand)] == [("DELETE", f"{ROLES}/release-manager?dryRun=true")]


def test_the_platform_s_roles_are_never_deleted_here_and_its_administrator_never_edited(still_page):
  opened, expect = still_page
  page = opened_on(opened, roles_stand(), DESK, "#/roles/administrator")
  bar = page.locator("#shell-commands")
  expect(page.locator("#roles-allows .role-card-foot")).to_contain_text("To give less than this, make a role of your own.")
  expect(bar.locator('[data-act="edit"], [data-act="delete"]')).to_have_count(0)
  page.locator("#app-back").click()
  row(page, "developer").click()
  expect(bar.locator('[data-act="edit"]')).to_have_count(1)
  expect(bar.locator('[data-act="delete"]')).to_have_count(0)


def test_who_may_only_see_the_roles_has_no_button_and_is_told_why(still_page):
  opened, expect = still_page
  stand = roles_stand(me=org.BOTH)
  # A yes to list alone: every other right at the instance and at the Organization is a no.
  wrote = stand.wrote
  stand.wrote = lambda method, path, body: (200, {"allowed": body["verb"] == "list"}) if path.endswith("/can-i") and body.get("reef") == "authorization" else wrote(method, path, body)
  page = opened_on(opened, stand, DESK, "#/roles/auditor")
  expect(page.locator(".role-note")).to_have_text("You may see the roles, not change them: ask an administrator.")
  # What anybody who reads it may do is all there is.
  expect(page.locator("#shell-commands [data-act]:visible")).to_have_text(["Command"])
  expect(page.locator("#shell-fab")).to_be_hidden()
  page.locator("#app-back").click()
  expect(page.locator("#roles-rows .nk-data-table")).to_be_visible()
  expect(page.locator(".nk-data-table-tools button[data-role]")).to_have_count(0)
  expect(page.locator("#shell-fab")).to_be_hidden()


# ---- New binding and Remove access.
def bind_from(page, name, size):
  row_act(page, name, "bind", size)
  page.locator(f"{SHEET} .role-form").wait_for()


def chosen(page, field, label):
  page.locator(f'{SHEET} [data-pick="{field}"]').click()
  page.locator('.nk-menu [role="menuitemradio"]', has_text=label).first.click()


@pytest.mark.parametrize("size", SIZES)
def test_a_role_is_given_to_a_team_and_the_foot_says_it_before_the_button(still_page, size):
  opened, expect = still_page
  stand = roles_stand()
  page = opened_on(opened, stand, size)
  bind_from(page, "release-manager", size)
  gives = page.locator(f"{SHEET} .role-gives")
  expect(gives).to_have_text("Choose a role, and who gets it.")
  expect(page.locator(f"{SHEET} .role-form")).to_contain_text("This role can only be given in Project payments and under it.")
  # A project's role starts at its own place, whatever the bar holds.
  expect(page.locator(f'{SHEET} [data-pick="where"]')).to_contain_text("Project payments")
  page.locator(f'{SHEET} [data-act="ok"]').click()
  expect(page.locator(f"{SHEET} .role-form > .nk-notice")).to_have_text("Team is required.")
  chosen(page, "team", "payments-oncall")
  expect(gives).to_have_text("Every member of payments-oncall will have release-manager in Project payments and everything under it.")
  in_view(page, expect, f"{SHEET} .nk-sheet-actions button")
  baseline.assert_no_overflow(page)
  if size != DESK:
    page.wait_for_function(users.FINGERS, arg=SHEET, timeout=5000)
  users.shot(page, "role-bind", size)
  page.locator(f'{SHEET} [data-act="cli"]').click()
  told = page.locator(".nk-cli .nk-term").last
  for part in ("nereus authorization binding create payments-oncall-release-manager-", "--role release-manager", f"--team {users.ONCALL}", f"--owner project/{org.PAY}"):
    expect(told).to_contain_text(part)
  page.keyboard.press("Escape")
  page.locator(f'{SHEET} [data-act="ok"]').click()
  green(page, expect, "release-manager given to payments-oncall")
  expect(holders(page, size)).to_have_count(5)
  [(method, path, body)] = users.writes(stand)
  assert method == "PUT" and path.startswith(f"{BINDINGS}/payments-oncall-release-manager-")
  assert body == {"spec": {"role": "release-manager", "team": users.ONCALL, "owner": {"kind": "Project", "id": org.PAY}}, "mustNotExist": True}


def test_a_role_that_gives_everything_warns_and_a_position_or_a_person_may_have_it(still_page):
  opened, expect = still_page
  stand = roles_stand()
  page = opened_on(opened, stand, DESK)
  bind_from(page, "administrator", DESK)
  gives = page.locator(f"{SHEET} .role-gives")
  page.locator(f'{SHEET} [data-id="position"]').click()
  chosen(page, "team", "checkout")
  # It starts at the narrowest place the bar holds, and the whole installation is the person's own pick.
  expect(gives).to_have_text("Whoever is tech-lead in checkout will have administrator in Organization example and everything under it.")
  chosen(page, "where", "The whole installation")
  expect(gives).to_have_text("Whoever is tech-lead in checkout will have administrator in the whole installation.")
  expect(gives).to_have_attribute("data-tone", "warning")
  page.locator(f'{SHEET} [data-id="user"]').click()
  page.locator(f'{SHEET} input[name="user"]').fill("eli")
  expect(gives).to_have_text("eli will have administrator in the whole installation.")
  page.locator(f'{SHEET} [data-act="ok"]').click()
  green(page, expect, "administrator given to eli")
  assert users.writes(stand)[0][2]["spec"] == {"role": "administrator", "user": "eli"}


def test_the_same_access_given_twice_is_said_by_the_api(still_page):
  opened, expect = still_page
  stand = roles_stand()
  page = opened_on(opened, stand, PHONE)
  for time in range(2):
    bind_from(page, "release-manager", PHONE)
    page.locator(f'{SHEET} [data-id="user"]').click()
    page.locator(f'{SHEET} input[name="user"]').fill("eli")
    page.locator(f'{SHEET} [data-act="ok"]').click()
    if not time:
      expect(page.locator(SHEET)).to_have_count(0)
      page.locator("#app-back").click()
  # The API says it, from what it holds: the screen's own list may be old.
  red_of(page, expect, "release-manager was not given to eli", "They have this role there already.", KEPT)
  assert len(users.writes(stand)) == 2


@pytest.mark.parametrize("status, code, message, said", [
  (403, "Forbidden", MORE, "It allows more than you have in Project payments: choose another role, or ask an administrator."), (422, "SubjectNotFound", "core/users/zoe does not exist", "Nobody has this handle."),
  (403, "Forbidden", "only an administrator may", "You may not do this: ask an administrator."), (401, "Unauthorized", "the token expired", "Your session ended: sign in again."),
  (409, "Conflict", "another change of who may do what is being written: run it again. Nothing was changed.", "Another change was being written: try again."),
])
def test_what_the_api_refuses_to_give_is_said_in_the_screen_s_words(still_page, status, code, message, said):
  opened, expect = still_page
  stand = roles_stand()
  wrote = stand.wrote
  stand.wrote = lambda method, path, body: refused(status, code, message) if method == "PUT" and path.startswith(BINDINGS) else wrote(method, path, body)
  page = opened_on(opened, stand, SHORT)
  bind_from(page, "release-manager", SHORT)
  page.locator(f'{SHEET} [data-id="user"]').click()
  page.locator(f'{SHEET} input[name="user"]').fill("zoe")
  page.locator(f'{SHEET} [data-act="ok"]').click()
  red_of(page, expect, "release-manager was not given to zoe", said, COPY if status == 401 else KEPT)


def test_a_held_binding_says_that_it_waits(still_page):
  opened, expect = still_page
  # Nobody whose create the API allows is ever held: can-i's no, with who may be asked, is what offers it.
  stand = roles_stand(me=org.BOTH)
  stand.can.update({("roles", org.ORG): YES, ("bindings", org.PAY): asks()})
  held_by_gate(stand, BINDINGS, stand.bindings)
  page = opened_on(opened, stand, PHONE)
  bind_from(page, "release-manager", PHONE)
  chosen(page, "team", "payments-oncall")
  expect(page.locator(f"{SHEET} .role-gives")).to_have_text("Every member of payments-oncall will have release-manager in Project payments and everything under it. It waits for approval first.")
  page.locator(f'{SHEET} [data-act="ok"]').click()
  expect(page.locator(".nk-snack")).to_contain_text("release-manager waits for approval: payments-oncall")
  expect(page.locator("#roles-holders .nk-state-chip")).to_have_count(2)


@pytest.mark.parametrize("size", SIZES)
def test_an_access_is_removed_from_its_row_with_what_is_lost_said_first(still_page, size):
  opened, expect = still_page
  stand = roles_stand()
  page = opened_on(opened, stand, size, "#/roles/release-manager")
  unbinds(page, "rm-payments", "Every member of payments", size)
  dialog = page.locator(".project-delete[data-state=ready]")
  expect(dialog.locator(".nk-dialog-title")).to_have_text("Remove release-manager from payments?")
  expect(dialog.locator(".nk-dialog-text")).to_have_text("Its members lose this role in Project payments and everything under it.")
  in_view(page, expect, ".project-delete button")
  users.shot(page, "role-unbind", size)
  dialog.locator('[data-act="ok"]').click()
  green(page, expect, "release-manager removed from payments")
  expect(holders(page, size)).to_have_count(3)
  if size == DESK:
    # Nothing stays ticked, and the focus is on the row that took its place.
    expect(page.locator("#roles-holders [data-ticked]")).to_have_count(0)
    expect(page.locator("#roles-holders [data-act=tick]").nth(2)).to_be_focused()
  assert [each[:2] for each in users.writes(stand)] == [("DELETE", f"{BINDINGS}/rm-payments?dryRun=true"), ("DELETE", f"{BINDINGS}/rm-payments")]


@pytest.mark.parametrize("size", SIZES)
def test_the_last_administrator_stays_and_the_dialog_says_so_plainly(still_page, size):
  opened, expect = still_page
  stand = roles_stand()
  stand.answers[("DELETE", f"{BINDINGS}/platform-admin?dryRun=true")] = (409, {"error": {"code": "Refused", "message": LAST, "lastAdministrator": "only"}})
  page = opened_on(opened, stand, size, "#/roles/administrator")
  unbinds(page, "platform-admin", "dora-lima", size)
  dialog = page.locator(".project-delete[data-state=failed]")
  expect(dialog.locator(".nk-dialog-text")).to_have_text("The last administrator stays: make somebody else one first.")
  expect(dialog.locator("button")).to_have_count(1)
  in_view(page, expect, ".project-delete button")


def removable(page, expect, names):
  """Of the opened role's Bindings, the table's strip offers to remove the access of these alone, each ticked alone; two are not removed at once."""
  strip_of = page.locator("#roles-holders .nk-data-table-strip")
  boxes = page.locator("#roles-holders [data-act=tick]")
  for box in boxes.all():
    box.check()
    mine = box.get_attribute("data-id") in names
    if not mine:
      expect(strip_of.get_by_role("status")).to_contain_text("you cannot remove it here")
    expect(strip_of.get_by_role("button", name="Remove access")).to_have_count(1 if mine else 0)
    box.uncheck()
  for box in boxes.all()[:2]:
    box.check()
  expect(strip_of.get_by_role("status")).to_contain_text("2 selected · remove access from one at a time")
  expect(strip_of.get_by_role("button", name="Remove access")).to_have_count(0)


def test_a_button_shows_only_at_the_place_where_the_person_may(still_page):
  opened, expect = still_page
  stand = roles_stand(me=org.BOTH)
  stand.can[("roles", org.ORG)] = YES
  # A yes at one Project alone: the Binding at the other, and the one on an Environment, keep no button.
  stand.can[("delete", "bindings", org.PAY)] = YES
  page = opened_on(opened, stand, DESK, "#/roles/release-manager")
  removable(page, expect, ["rm-bruno", "rm-payments"])
  # No right to give a role anywhere: neither the item nor the + offers it.
  expect(page.locator('#shell-commands [data-act="bind"]')).to_have_count(0)
  page.locator("#app-back").click()
  expect(page.locator(".nk-data-table-tools button")).to_have_text(["New role"])


def test_an_environment_s_access_is_removed_by_who_may_at_that_environment(still_page):
  """The API asks the delete at the live Environment's node, <name>.<uid>, which the Binding's own mark names (#3867)."""
  opened, expect = still_page
  stand = roles_stand(me=org.BOTH)
  stand.bindings[-1]["metadata"]["annotations"]["environment.getnereus.dev/environment-uid"] = "u-1"
  stand.can.update({("roles", org.ORG): YES, ("delete", "bindings", "staging.u-1"): YES})
  page = opened_on(opened, stand, DESK, "#/roles/release-manager")
  removable(page, expect, ["rm-waits"])


def test_new_binding_shows_only_on_a_role_the_person_may_give(still_page):
  opened, expect = still_page
  stand = roles_stand(me=org.BOTH, own=[role("theirs", "build:builds:list", owner=node("project", "prj-elsewhere")), role("ours", "build:builds:list", owner=node("project", org.PAY))])
  stand.can.update({("roles", org.ORG): YES, ("bindings", org.ORG): YES})
  page = opened_on(opened, stand, DESK, "#/roles/ours")
  expect(page.locator('#shell-commands [data-act="bind"]')).to_have_count(1)
  page.evaluate("location.hash = '#/roles/theirs'")
  expect(page.locator("#roles-name")).to_have_text("theirs")
  expect(page.locator('#shell-commands [data-act="bind"]')).to_have_count(0)
  # The table still gives another role, and offers none that has no place here.
  page.locator("#app-back").click()
  page.locator(".nk-data-table-tools button", has_text="New binding").click()
  page.locator(f'{SHEET} [data-pick="role"]').click()
  offered = page.locator('.nk-menu [role="menuitemradio"]')
  expect(offered.filter(has_text="ours")).to_have_count(1)
  expect(offered.filter(has_text="theirs")).to_have_count(0)


@pytest.mark.parametrize("size", [PHONE, SHORT])
def test_nothing_covers_a_row_s_button_on_a_phone(still_page, size):
  """Wherever the page is scrolled: the shell's + leaves an opened role, whose own bar gives New binding."""
  opened, expect = still_page
  page = opened_on(opened, roles_stand(), size, "#/roles/release-manager")
  expect(page.locator("#roles-holders .role-more")).to_have_count(4)
  expect(page.locator('#roles-one [data-role="bind"]')).to_be_visible()
  expect(page.locator("#shell-fab")).to_be_hidden()
  for more in page.locator("#roles-holders .role-more").all():
    for block in ("start", "center", "end"):
      page.wait_for_function("""([node, block]) => { node.scrollIntoView({ block }); const box = node.getBoundingClientRect();
        const at = document.elementFromPoint(box.x + box.width / 2, box.y + box.height / 2); return node.contains(at) || Boolean(at.closest('header, #tabs, .nk-item-bar, footer')) }""", arg=[more.element_handle(), block], timeout=5000)
  page.locator("#app-back").click()
  expect(page.locator("#shell-fab")).to_be_visible()
