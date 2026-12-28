"""What the Teams screen's other actions end in (#4470; the look is docs/specs/save-feedback/index.html, the rule AF5 of the
NDS's action feedback): New team, an invitation made and revoked, a member added, changed and removed, and Delete team. Each
fills its form, or the dialog that asked (the whole screen on a phone, #4624), with the outcome: green only once the API answered, onto the lists read again; red
with why, the next step, Try again (the same write) and the way back with what was typed kept; a title of its own for an answer
that never came, and the lists read again; a write an approval holds, neither. On a phone and on a desktop, in both languages.
NEREUS_SHOTS=<folder> keeps a picture of each. Skips when there is no browser."""
import importlib.machinery
import importlib.util
import os
import pathlib
import re

import pytest

HERE = pathlib.Path(__file__).resolve().parent
SHOTS = os.environ.get("NEREUS_SHOTS")


def load(name, path):
  loader = importlib.machinery.SourceFileLoader(name, str(path))
  module = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
  loader.exec_module(module)
  return module


gone = load("team_delete_browser_outcome", HERE / "test_team_delete_browser.py")
new = gone.new
teams, org = gone.teams, gone.org
still_page = teams.still_page
PHONE, DESK = new.PHONE, new.DESK
SHORT, SIDE = (412, 640), (844, 390)
PAY, PAYMENTS, ONCALL = new.PAY, teams.PAYMENTS, gone.TEAM
# Answered before anything is written (onboard.js, sure): any other 5xx may have been written (#4546).
FAILED = (503, {"error": {"code": "AuditUnavailable", "message": "The API failed to write it."}})
HELD = (409, {"error": {"code": "Held", "message": "it is held by authorization/approvals/hold-1, and takes no change before it is approved."}})
INVITATION = "inv-1ab2cd"
MEMBER = f"{PAYMENTS}.bruno"
ENDED = (401, {"error": {"code": "Unauthorized", "message": "invalid token"}})
# By whether the box is a dialog, with no form in it.
SIGN_IN = {"en": {True: ["Sign in again", "Back"], False: ["Sign in again", "Back to the form"]},
           "pt-BR": {True: ["Entrar de novo", "Voltar"], False: ["Entrar de novo", "Voltar ao formulário"]}}
COPY = {"en": "What you typed is still in the form: copy it, then sign in again.", "pt-BR": "O que você digitou continua no formulário: copie e entre de novo."}
AGAIN = {"en": ["Try again", "Back"], "pt-BR": ["Tentar de novo", "Voltar"]}
AGAIN_FORM = {"en": ["Try again", "Back to the form"], "pt-BR": ["Tentar de novo", "Voltar ao formulário"]}


# A write that was done and whose answer does not say it: cut, or the API's own (#4546).
UNSURE = pytest.mark.parametrize("how", ["dropped", "unknown"])
BINDING = ("PUT", "/v1/authorization/bindings/audit-developer")


def opened_at(opened, stand, size, route, language="en"):
  page = teams.opened_on(opened, stand, size, route)
  if language != "en":
    page.evaluate(f"window.localStorage.setItem('nereus.language', '{language}')")
    page.reload()
    page.locator(f"html[lang={language}] #teams:not([hidden]) #teams-split:not([data-loading])").wait_for()
  return page


def add_member(page, expect, language):
  page.locator("#shell-fab").click()
  box = page.locator(".teams-add")
  box.locator('input[name="user"]').fill("an")
  box.locator('[data-user="ana"]').click()
  box.locator('input[name="position"]').fill("backend")
  return box


def invite(page, expect, language):
  page.locator("#shell-fab").click()
  box = page.locator(".teams-add")
  box.locator('input[name="user"]').fill("new@example.com")
  box.locator('[data-act="ok"]').click()
  expect(box.locator('input[name="email"]')).to_have_value("new@example.com")
  return box


def new_team(page, expect, language):
  words = {"en": ("New team", "Create"), "pt-BR": ("Novo time", "Criar")}[language]
  new.new_team_from_the_fab(page, expect, *words)
  box = page.locator(f'.nk-sheet[aria-label="{words[0]}"]')
  # With no active Project, the Organization is the owner once can-i answered: Create before it asks for one.
  expect(box.locator("#team-new-owner .nk-pick-tile")).to_have_js_property("hidden", False)
  box.locator('input[name="name"]').fill("audit")
  return box


def of_member(label):
  def act(page, expect, language):
    teams.menu(page, page.locator(f'#teams-main [data-member="{MEMBER}"]'), label[language])
    return page.locator(".nk-dialog")
  return act


def revoke(page, expect, language):
  button = page.locator('#teams-one [data-role="revoke"]')
  button.wait_for(state="attached")
  if button.get_attribute("data-away") is None:
    button.click()
  else:
    # In the bar's More when the bar has no room for it.
    page.locator("#teams-one .nk-item-more").click()
    page.locator('.nk-menu [role="menuitem"]', has_text=re.compile("^(Revoke|Revogar)$")).click()
  return page.locator(".nk-dialog")


def delete_team(page, expect, language):
  gone.item_act(page)
  box = page.locator(gone.BOX)
  box.locator("input").fill("payments-oncall")
  return box


class Act:
  """An action: where it is, how its box opens, its write, the titles, the field that keeps what was typed."""

  def __init__(self, route, box, write, titles, typed=None, form=False, project=None):
    self.route, self.box, self.write, self.titles, self.typed, self.form, self.project = route, box, write, titles, typed, form, project


ACTS = {
  "new-team": Act("#/teams", new_team, ("PUT", "/v1/teams/teams/audit"), {
    "en": ("Team audit created", "Team audit was not created", "Team audit may not have been created"),
    "pt-BR": ("Time audit criado", "Time audit não foi criado", "Time audit talvez não tenha sido criado")}, ('input[name="name"]', "audit"), True, PAY),
  "add": Act(f"#/teams/open/{PAYMENTS}", add_member, ("PUT", f"/v1/teams/members/{PAYMENTS}.ana"), {
    "en": ("ana added to payments", "ana was not added to payments", "ana may not have been added to payments"),
    "pt-BR": ("ana adicionado a payments", "ana não foi adicionado a payments", "ana talvez não tenha sido adicionado a payments")}, ('input[name="position"]', "backend"), True),
  "invite": Act(f"#/teams/open/{PAYMENTS}", invite, ("POST", "/v1/authentication/invitations"), {
    "en": ("Invitation to payments made", "The invitation to payments was not made", "The invitation to payments may not have been made"),
    "pt-BR": ("Convite para payments criado", "O convite para payments não foi criado", "O convite para payments talvez não tenha sido criado")}, ('input[name="email"]', "new@example.com"), True),
  "remove": Act(f"#/teams/open/{PAYMENTS}/members/bruno", of_member({"en": "Remove from team", "pt-BR": "Remover do time"}), ("DELETE", f"/v1/teams/members/{MEMBER}"), {
    "en": ("bruno removed from payments", "bruno was not removed from payments", "bruno may not have been removed from payments"),
    "pt-BR": ("bruno removido de payments", "bruno não foi removido de payments", "bruno talvez não tenha sido removido de payments")}),
  "lead": Act(f"#/teams/open/{PAYMENTS}/members/bruno", of_member({"en": "Make lead", "pt-BR": "Tornar lead"}), ("PUT", f"/v1/teams/members/{MEMBER}"), {
    "en": ("bruno is now Lead of payments", "bruno was not made Lead of payments", "bruno may not have been made Lead of payments"),
    "pt-BR": ("bruno agora é Lead de payments", "bruno não virou Lead de payments", "bruno talvez não tenha virado Lead de payments")}),
  "revoke": Act(f"#/teams/invitations/{INVITATION}", revoke, ("DELETE", f"/v1/authentication/invitations/{INVITATION}"), {
    "en": ("The invitation of eli@example.com was revoked", "The invitation of eli@example.com was not revoked", "The invitation of eli@example.com may not have been revoked"),
    "pt-BR": ("O convite de eli@example.com foi revogado", "O convite de eli@example.com não foi revogado", "O convite de eli@example.com talvez não tenha sido revogado")}),
  "delete": Act(f"#/teams/teams/{ONCALL}", delete_team, ("DELETE", gone.path(ONCALL)), {
    "en": ("Team payments-oncall deleted", "Team payments-oncall was not deleted", "Team payments-oncall may not have been deleted"),
    "pt-BR": ("Time payments-oncall apagado", "Time payments-oncall não foi apagado", "Time payments-oncall talvez não tenha sido apagado")}, ("input", "payments-oncall")),
}
EACH = pytest.mark.parametrize("name", list(ACTS))
BOTH = pytest.mark.parametrize("size", [PHONE, DESK])


def asked(opened, expect, stand, name, size, language="en"):
  """The page and the box of the action, filled and not yet sent."""
  act = ACTS[name]
  page = opened_at(opened, stand, size, act.route, language)
  if act.project:
    page.evaluate(f"window.localStorage.setItem('nereus.project', JSON.stringify({{'{new.ORG}': '{act.project}'}}))")
    page.reload()
    page.locator("#teams:not([hidden]) #teams-split:not([data-loading])").wait_for()
  if name == "delete":
    page.locator('#teams-one[data-can-delete="yes"]').wait_for(state="attached")
  return page, act.box(page, expect, language)


def press(box):
  box.locator('[data-act="ok"]').click()


def covered(expect, box, kind, title):
  panel = box.locator(f'.nk-outcome[data-kind="{kind}"]')
  expect(panel).to_be_visible()
  expect(panel).not_to_have_attribute("data-growing", "")
  expect(panel).to_have_accessible_name(title)
  return panel


def shot(page, name, size):
  if SHOTS:
    page.wait_for_timeout(700)
    page.screenshot(path=str(pathlib.Path(SHOTS) / f"{name}-{size[0]}.png"))


def whole(expect, page, panel):
  """The red whole in the window: its ways out in view, a finger's size, and nothing cut without a scroll."""
  for button in panel.locator("button").all():
    expect(button).to_be_in_viewport(ratio=1)
  page.wait_for_function("(core) => core.scrollHeight <= core.clientHeight + 1 || core.tabIndex === 0", arg=panel.locator(".nk-outcome-core").element_handle(), timeout=5000)


@EACH
@BOTH
@pytest.mark.parametrize("language", ["en", "pt-BR"])
def test_each_action_fails_in_red_tries_again_and_ends_in_green(still_page, name, size, language):
  opened, expect = still_page
  act, stand = ACTS[name], gone.Stand()
  saved, failed, _ = act.titles[language]
  stand.answers[act.write] = FAILED
  page, box = asked(opened, expect, stand, name, size, language)
  press(box)
  red = covered(expect, box, "failed", failed)
  expect(red.locator("button")).to_have_text((AGAIN_FORM if act.form else AGAIN)[language])
  expect(red.locator('[data-act="again"]')).to_be_focused()
  expect(red.locator(".nk-outcome-why p").first).to_be_visible()
  whole(expect, page, red)
  shot(page, f"{name}-failed-{language}", size)
  # Nothing of it is said by a snack.
  expect(page.locator(".nk-snack")).to_have_count(0)
  del stand.answers[act.write]
  held = stand.hold(*act.write)
  red.locator('[data-act="again"]').click()
  expect(red.locator('[data-act="again"]')).to_have_attribute("aria-busy", "true")
  held.set()
  covered(expect, box, "saved", saved)
  shot(page, f"{name}-saved-{language}", size)
  expect(box).to_have_count(0)
  expect(page.locator(".nk-outcome-said[role=status]")).to_have_text(saved)
  expect(page.locator(".nk-snack")).to_have_count(0)
  sent = stand.sent(*act.write)
  assert len(sent) == 2 and sent[0] == sent[1]
  # The person goes on from the screen: the focus is never lost to the page.
  new.until(page, "() => document.activeElement && document.activeElement !== document.body")


@EACH
@BOTH
@pytest.mark.parametrize("way", ["button", "Escape"])
def test_back_from_a_red_keeps_the_box_with_what_was_typed(still_page, name, size, way):
  opened, expect = still_page
  act, stand = ACTS[name], gone.Stand()
  stand.answers[act.write] = FAILED
  page, box = asked(opened, expect, stand, name, size)
  press(box)
  red = covered(expect, box, "failed", act.titles["en"][1])
  if way == "button":
    red.locator('[data-act="form"]').click()
  else:
    page.keyboard.press("Escape")
  expect(box.locator(".nk-outcome")).to_have_count(0)
  expect(box).to_be_visible()
  expect(box.locator("[inert]")).to_have_count(0)
  if act.typed:
    expect(box.locator(act.typed[0])).to_have_value(act.typed[1])
  new.until(page, "() => document.activeElement.closest('dialog')")
  # It works again.
  del stand.answers[act.write]
  press(box)
  covered(expect, box, "saved", act.titles["en"][0])
  expect(box).to_have_count(0)


def signs_in_again(page, expect, box, press_it, title, language, dialog):
  """The red of a sign-in that ended: its first button signs in, sends nothing, and in a form says first to copy what was
  typed, which is still under it."""
  page.evaluate("() => { window.oidc.UserManager.prototype.signinRedirect = (asked) => { window.__signin = asked; return Promise.resolve(); }; }")
  press_it()
  red = covered(expect, box, "failed", title)
  expect(red.locator("button")).to_have_text(SIGN_IN[language][dialog])
  expect(red.locator("button").first).to_be_focused()
  # The main way out, filled as Try again is; Back is outlined.
  expect(red.locator("button").first).not_to_have_css("background-color", "rgba(0, 0, 0, 0)")
  expect(red.locator("button").last).to_have_css("background-color", "rgba(0, 0, 0, 0)")
  if not dialog:
    expect(red.locator("p").last).to_have_text(COPY[language])
  writes = []
  page.on("request", lambda request: writes.append(request.url) if request.method != "GET" else None)
  red.locator('[data-act="signin"]').click()
  page.wait_for_function("() => window.__signin && window.__signin.state.route === window.location.hash")
  assert not [url for url in writes if "/can-i" not in url], writes
  red.locator('[data-act="form"]').click()
  expect(box.locator(".nk-outcome")).to_have_count(0)


@EACH
@pytest.mark.parametrize("language", ["en", "pt-BR"])
def test_a_sign_in_that_ended_leads_to_signing_in_again_with_nothing_lost(still_page, name, language):
  opened, expect = still_page
  act, stand = ACTS[name], gone.Stand()
  stand.answers[act.write] = ENDED
  page, box = asked(opened, expect, stand, name, DESK, language)
  signs_in_again(page, expect, box, lambda: press(box), act.titles[language][1], language, not act.form)
  if act.typed:
    expect(box.locator(act.typed[0])).to_have_value(act.typed[1])


@EACH
@BOTH
@pytest.mark.parametrize("answer", [(502, {}), org.WRITE_UNKNOWN], ids=["gateway", "unknown"])
def test_an_answer_that_never_came_has_a_title_of_its_own_and_the_lists_say_what_is_there(still_page, name, size, answer):
  opened, expect = still_page
  act, stand = ACTS[name], gone.Stand()
  stand.answers[act.write] = answer
  page, box = asked(opened, expect, stand, name, size)
  press(box)
  red = covered(expect, box, "failed", act.titles["en"][2])
  expect(red.locator("p").first).to_have_text(org.BROKE["en"])
  expect(red.locator("p").nth(1)).to_contain_text("Check the")
  shot(page, f"{name}-unknown", size)
  red.locator('[data-act="form"]').click()
  expect(box.locator(".nk-outcome")).to_have_count(0)
  expect(box).to_be_visible()
  said = {"new-team": "Team audit does not exist yet.", "add": "ana is not in payments yet.", "invite": "No invitation of new@example.com is there yet."}.get(name)
  if said:
    expect(box.locator(".nk-notice[role=alert]").first).to_have_text(said)


@UNSURE
@pytest.mark.parametrize("name", ["add", "invite", "delete"])
def test_an_unanswered_write_that_was_done_after_all_turns_green_on_the_way_back(still_page, name, how):
  """The write reaches the API and its answer is cut: the lists, read again before the box is back, show it done. A question
  about a member or an invitation reads them before it is told (test_list_row_browser.py)."""
  opened, expect = still_page
  act, stand = ACTS[name], gone.Stand()
  getattr(stand, how).add(act.write)
  page, box = asked(opened, expect, stand, name, DESK)
  press(box)
  red = covered(expect, box, "failed", act.titles["en"][2])
  getattr(stand, how).clear()
  red.locator('[data-act="form"]').click()
  covered(expect, box, "saved", act.titles["en"][0])
  expect(box).to_have_count(0)
  assert len(stand.sent(*act.write)) == 1


@UNSURE
@pytest.mark.parametrize("name", ["add", "invite", "new-team", "delete"])
def test_trying_again_a_write_that_was_done_does_it_once(still_page, name, how):
  opened, expect = still_page
  act, stand = ACTS[name], gone.Stand()
  getattr(stand, how).add(act.write)
  page, box = asked(opened, expect, stand, name, DESK)
  press(box)
  red = covered(expect, box, "failed", act.titles["en"][2])
  getattr(stand, how).clear()
  invitations, made = len(stand.invitations), stand.made
  red.locator('[data-act="again"]').click()
  covered(expect, box, "saved", act.titles["en"][0])
  expect(box).to_have_count(0)
  # A second invitation, or a second team, would be somebody's to clean up.
  assert (len(stand.invitations), stand.made) == (invitations, made)


def test_a_new_team_of_a_project_that_was_made_unanswered_says_what_it_still_wants(still_page):
  opened, expect = still_page
  act, stand = ACTS["new-team"], gone.Stand()
  stand.dropped.add(act.write)
  page, box = asked(opened, expect, stand, "new-team", PHONE)
  press(box)
  covered(expect, box, "failed", act.titles["en"][2]).locator('[data-act="form"]').click()
  expect(box.locator(".nk-notice[role=alert]").first).to_have_text("Team audit was created, without its developer binding: Create adds it.")
  stand.dropped.clear()
  press(box)
  covered(expect, box, "saved", act.titles["en"][0])
  expect(box).to_have_count(0)
  assert len(stand.sent("PUT", "/v1/authorization/bindings/audit-developer")) == 1
  assert stand.made == 1


@pytest.mark.parametrize("name", list(ACTS))
def test_a_write_an_approval_holds_is_neither_green_nor_red(still_page, name):
  opened, expect = still_page
  act, stand = ACTS[name], gone.Stand()
  stand.answers[act.write] = HELD
  page, box = asked(opened, expect, stand, name, PHONE)
  page.evaluate("() => { window.seen = 0; new MutationObserver(() => { window.seen += document.querySelectorAll('.nk-outcome').length; }).observe(document.body, { childList: true, subtree: true }); }")
  press(box)
  if name in ("remove", "lead", "revoke"):
    # A question goes, and the screen says it.
    expect(page.locator(".nk-snack")).to_contain_text("takes no change before it is approved")
    expect(box).to_have_count(0)
  else:
    words = "It waits for an approval" if name == "delete" else "takes no change before it is approved"
    expect(box.locator(".nk-notice[role=alert][data-tone=warning]").first).to_contain_text(words)
    expect(box).to_be_visible()
  new.until(page, "() => window.seen === 0")


def test_a_new_team_that_waits_for_an_approval_says_so_with_no_green(still_page):
  opened, expect = still_page
  stand = gone.Stand()
  stand.answers[ACTS["new-team"].write] = (200, {"result": "created", "id": "team-held", "held": {"approval": "authorization/approvals/hold-1"}})
  page, box = asked(opened, expect, stand, "new-team", PHONE)
  press(box)
  expect(page.locator(".nk-snack .nk-snack-text")).to_have_text("Team audit waits for an approval: nothing changes before it is given.")
  expect(box).to_have_count(0)
  expect(page.locator(".nk-outcome")).to_have_count(0)


@pytest.mark.parametrize("size", [SHORT, SIDE, (320, 568)])
@pytest.mark.parametrize("name", ["remove", "delete"])
def test_a_red_in_a_dialog_is_whole_on_a_short_window(still_page, name, size):
  opened, expect = still_page
  act, stand = ACTS[name], gone.Stand()
  stand.answers[act.write] = (403, {"error": {"code": "Forbidden", "message": "dora-lima may not do it: only a tech-lead of the team payments, or an administrator of its Organization, may change its members."}})
  page, box = asked(opened, expect, stand, name, size)
  press(box)
  red = covered(expect, box, "failed", act.titles["en"][1])
  whole(expect, page, red)
  shot(page, f"{name}-short", size)
  # The panel covers a phone's window (#4624); in a wider one it is the dialog's size and place, also of one that was scrolled.
  same = "(panel) => { const a = panel.getBoundingClientRect(), b = innerWidth < 600 ? new DOMRect(0, 0, innerWidth, innerHeight) : panel.parentNode.getBoundingClientRect(); return ['left', 'top', 'width', 'height'].every((each) => Math.abs(a[each] - b[each]) < 1); }"
  page.wait_for_function(same, arg=red.element_handle(), timeout=5000)


def test_reduced_motion_or_not_a_dialog_s_fill_grows_from_its_button(still_page):
  opened, expect = still_page
  act, stand = ACTS["remove"], gone.Stand()
  page, box = asked(opened, expect, stand, "remove", DESK)
  page.emulate_media(reduced_motion="no-preference")
  page.evaluate("""() => { const animate = Element.prototype.animate; window.grown = [];
    Element.prototype.animate = function (frames, options) {
      if (this.className === "nk-outcome-fill") {
        const box = this.closest("dialog"), ok = box.querySelector('[data-act="ok"]').getBoundingClientRect(), at = box.getBoundingClientRect();
        const [, x, y] = frames[0].clipPath.match(/at ([\\d.]+)px ([\\d.]+)px/).map(Number);
        window.grown.push(Math.hypot(x - (ok.left + ok.width / 2 - at.left), y - (ok.top + ok.height / 2 - at.top)));
      }
      return animate.call(this, frames, options);
    }; }""")
  press(box)
  covered(expect, box, "saved", act.titles["en"][0])
  new.until(page, "() => window.grown.length === 1 && window.grown[0] < 1")


# ---- An answer that never came, and what is known after it.

HOLD = "authorization.getnereus.dev/approval"


def unread(page, stand, act):
  """Once the write reached the API, the lists cannot be read; returns what gives them back."""
  landed = []
  stand.after = lambda method, path: landed.append(1) if (method, path) == act.write else None

  def cut(route):
    if landed and route.request.method == "GET" and not route.request.url.endswith("/v1/core/users"):
      route.abort()
    else:
      route.fallback()
  page.route("**/v1/**", cut)
  return lambda: page.unroute("**/v1/**", cut)


def next_red(expect, box, press_it, title):
  """The red that takes the place of the one shown, or that follows the box."""
  box.evaluate("(box) => box.querySelectorAll('.nk-outcome').forEach((each) => each.setAttribute('data-old', ''))")
  press_it()
  red = box.locator(".nk-outcome:not([data-old])")
  expect(red).to_have_accessible_name(title)
  expect(red).not_to_have_attribute("data-growing", "")
  expect(box.locator(".nk-outcome")).to_have_count(1)
  return red


def test_an_invitation_whose_answer_was_lost_is_never_sent_again_while_the_lists_cannot_be_read(still_page):
  opened, expect = still_page
  act, stand = ACTS["invite"], gone.Stand()
  unknown = act.titles["en"][2]
  stand.dropped.add(act.write)
  page, box = asked(opened, expect, stand, "invite", DESK)
  back = unread(page, stand, act)
  press(box)
  red = covered(expect, box, "failed", unknown)
  stand.dropped.clear()
  red = next_red(expect, box, red.locator('[data-act="again"]').click, unknown)
  expect(red.locator("p").first).to_have_text("The team could not be read, so it is not known whether it was done.")
  red.locator('[data-act="form"]').click()
  expect(box.locator(".nk-outcome")).to_have_count(0)
  red = next_red(expect, box, lambda: press(box), unknown)
  assert len(stand.sent(*act.write)) == 1
  # Closed and asked anew, it is still the same invitation.
  red.locator('[data-act="form"]').click()
  expect(box.locator(".nk-outcome")).to_have_count(0)
  box.locator('[data-act="close"]').click()
  expect(box).to_have_count(0)
  box = act.box(page, expect, "en")
  red = next_red(expect, box, lambda: press(box), unknown)
  back()
  red.locator('[data-act="again"]').click()
  covered(expect, box, "saved", act.titles["en"][0])
  assert len(stand.sent(*act.write)) == 1


@pytest.mark.parametrize("name, language, said", [
  ("invite", "en", "The invitation of new@example.com exists already, with what was sent before (position: backend). To change it, revoke it and invite again."),
  ("invite", "pt-BR", "O convite de new@example.com já existe, com o que foi enviado antes (posição: backend). Para mudar, revogue o convite e convide de novo."),
  ("add", "en", "ana is in payments already, with what was sent before (position: backend). To change it, remove ana from the team and add again."),
  ("add", "pt-BR", "ana já está em payments, com o que foi enviado antes (posição: backend). Para mudar, remova ana do time e adicione de novo."),
])
@pytest.mark.parametrize("held", [False, True])
def test_a_write_done_with_the_earlier_values_is_no_green_for_the_ones_typed_since(still_page, name, language, said, held):
  opened, expect = still_page
  act, stand = ACTS[name], gone.Stand()
  stand.dropped.add(act.write)
  page, box = asked(opened, expect, stand, name, DESK, language)
  position = box.locator('input[name="position"]')
  position.fill("backend")
  back = unread(page, stand, act)
  press(box)
  red = covered(expect, box, "failed", act.titles[language][2])
  red.locator('[data-act="form"]').click()
  expect(box.locator(".nk-outcome")).to_have_count(0)
  stand.dropped.clear()
  if name == "add":
    stand.answers[act.write] = (409, {"error": {"code": "AlreadyExists", "message": "ana is in payments already"}})
  if held:
    (stand.invitations if name == "invite" else stand.members[PAYMENTS])[-1]["metadata"]["annotations"] = {HOLD: "hold-1"}
  back()
  seen_green(page)
  position.fill("frontend")
  press(box)
  notice = box.locator(".nk-notice[role=alert]").first
  expect(notice).to_contain_text(said)
  waits = {"en": "waits for an approval", "pt-BR": "espera uma aprovação"}[language]
  if held:
    expect(notice).to_contain_text(waits)
  else:
    expect(notice).to_have_text(said)
  expect(position).to_have_value("frontend")
  new.until(page, "() => window.green === 0")
  assert len(stand.sent(*act.write)) == (1 if name == "invite" else 2)
  # What was sent, typed again, is the write that was done.
  position.fill("backend")
  press(box)
  if held:
    expect(page.locator(".nk-snack")).to_contain_text(waits)
  else:
    covered(expect, box, "saved", act.titles[language][0])
  expect(box).to_have_count(0)


def test_an_invitation_made_with_another_expiration_is_no_green_for_the_one_chosen_since(still_page):
  opened, expect = still_page
  act, stand = ACTS["invite"], gone.Stand()
  stand.dropped.add(act.write)
  page, box = asked(opened, expect, stand, "invite", DESK)
  back = unread(page, stand, act)
  press(box)
  covered(expect, box, "failed", act.titles["en"][2]).locator('[data-act="form"]').click()
  expect(box.locator(".nk-outcome")).to_have_count(0)
  stand.dropped.clear()
  back()
  box.locator('[data-expiry="1d"]').click()
  press(box)
  expect(box.locator(".nk-notice[role=alert]").first).to_have_text("The invitation of new@example.com exists already, with what was sent before (no position). To change it, revoke it and invite again.")
  assert len(stand.sent(*act.write)) == 1


@pytest.mark.parametrize("name, status", [("remove", 404), ("add", 409)])
def test_a_retry_that_meets_the_write_done_claims_nothing_while_the_lists_cannot_be_read(still_page, name, status):
  opened, expect = still_page
  act, stand = ACTS[name], gone.Stand()
  unknown = act.titles["en"][2]
  stand.dropped.add(act.write)
  page, box = asked(opened, expect, stand, name, DESK)
  back = unread(page, stand, act)
  press(box)
  red = covered(expect, box, "failed", unknown)
  stand.dropped.clear()
  stand.answers[act.write] = (status, {"error": {"code": {404: "NotFound", 409: "AlreadyExists"}[status], "message": "what the API found"}})
  red = next_red(expect, box, red.locator('[data-act="again"]').click, unknown)
  assert len(stand.sent(*act.write)) == 2
  back()
  red.locator('[data-act="form"]').click()
  covered(expect, box, "saved", act.titles["en"][0])


def test_a_new_team_whose_retry_exists_while_the_teams_cannot_be_read_claims_nothing(still_page):
  opened, expect = still_page
  act, stand = ACTS["new-team"], gone.Stand()
  stand.dropped.add(act.write)
  page, box = asked(opened, expect, stand, "new-team", DESK)
  unread(page, stand, act)
  press(box)
  red = covered(expect, box, "failed", act.titles["en"][2])
  stand.dropped.clear()
  next_red(expect, box, red.locator('[data-act="again"]').click, act.titles["en"][2])


def seen_green(page):
  page.evaluate("() => { window.green = 0; new MutationObserver(() => { window.green += document.querySelectorAll('.nk-outcome[data-kind=saved]').length; }).observe(document.body, { childList: true, subtree: true }); }")


@pytest.mark.parametrize("way", ["again", "form"])
@pytest.mark.parametrize("name", ["invite", "add", "lead"])
def test_a_held_write_whose_answer_was_lost_says_that_it_waits(still_page, name, way):
  opened, expect = still_page
  act, stand = ACTS[name], gone.Stand()

  def hold(method, path):
    if (method, path) == act.write:
      items = stand.invitations if name == "invite" else stand.members[PAYMENTS]
      items[-1]["metadata"]["annotations"] = {HOLD: "hold-1"}
  stand.after = hold
  stand.dropped.add(act.write)
  page, box = asked(opened, expect, stand, name, DESK)
  seen_green(page)
  press(box)
  if name != "lead":
    red = covered(expect, box, "failed", act.titles["en"][2])
    stand.dropped.clear()
    if name == "add":
      stand.answers[act.write] = (409, {"error": {"code": "AlreadyExists", "message": "ana is in payments already"}})
    red.locator(f'[data-act="{way}"]').click()
  expect(page.locator(".nk-snack")).to_contain_text("waits for an approval")
  expect(box).to_have_count(0)
  new.until(page, "() => window.green === 0")


@pytest.mark.parametrize("project", [None, PAY])
def test_a_held_team_whose_answer_was_lost_says_that_it_waits(still_page, project):
  opened, expect = still_page
  act, stand = ACTS["new-team"], gone.Stand()
  stand.after = lambda method, path: stand.teams[-1]["metadata"].update(annotations={HOLD: "hold-1"}) if (method, path) == act.write else None
  stand.dropped.add(act.write)
  page = new.opened_with(opened, stand, DESK, project=project)
  box = new_team(page, expect, "en")
  seen_green(page)
  press(box)
  covered(expect, box, "failed", act.titles["en"][2]).locator('[data-act="form"]').click()
  if project:
    expect(box.locator(".nk-notice[role=alert]").first).to_have_text("Team audit waits for an approval, without its developer binding: Create adds it.")
    stand.dropped.clear()
    press(box)
  expect(page.locator(".nk-snack .nk-snack-text")).to_have_text("Team audit waits for an approval: nothing changes before it is given.")
  expect(box).to_have_count(0)
  new.until(page, "() => window.green === 0")


@pytest.mark.parametrize("language, what", [("en", "Team audit waits for an approval, without its developer binding"), ("pt-BR", "O time audit espera uma aprovação, sem o binding de developer")])
def test_a_held_team_whose_binding_was_refused_says_first_that_it_waits(still_page, language, what):
  opened, expect = still_page
  act, stand = ACTS["new-team"], gone.Stand()
  stand.answers[act.write] = (200, {"result": "created", "id": "team-held", "held": {"approval": "authorization/approvals/hold-1"}})
  stand.answers[("PUT", "/v1/authorization/bindings/audit-developer")] = (403, {"error": {"code": "Forbidden", "message": "you may not create bindings"}})
  page, box = asked(opened, expect, stand, "new-team", DESK, language)
  press(box)
  expect(page.locator(".nk-snack[data-refused] p")).to_have_text([what, "you may not create bindings"])


@pytest.mark.parametrize("name", ["new-team", "add", "delete", "edit"])
def test_a_hold_met_on_try_again_is_said_once_the_panel_is_gone(still_page, name):
  """Under the panel the form is inert, and a screen reader would miss it."""
  opened, expect = still_page
  stand = gone.Stand()
  if name == "edit":
    write = ("PUT", f"/v1/teams/teams/{PAYMENTS}")
    page = new.opened_with(opened, stand, PHONE, project=PAY)
    page.evaluate(f"() => {{ window.location.hash = '#/teams/teams/{PAYMENTS}'; }}")
    page.locator('#teams-one [data-role="edit"]').click()
    box = new.edit_sheet(page)
    box.locator('input[name="description"]').fill("Pays the bills")
  else:
    write = ACTS[name].write
    page, box = asked(opened, expect, stand, name, PHONE)
  stand.answers[write] = FAILED
  page.evaluate("""() => { window.under = 0; new MutationObserver(() => {
    if (document.querySelector(".nk-outcome") && [...document.querySelectorAll("dialog .nk-notice[role=alert]:not([hidden])")].some((each) => each.textContent)) { window.under += 1; }
  }).observe(document.body, { childList: true, subtree: true, attributes: true }); }""")
  press(box)
  red = box.locator('.nk-outcome[data-kind="failed"]')
  expect(red).not_to_have_attribute("data-growing", "")
  stand.answers[write] = HELD
  red.locator('[data-act="again"]').click()
  expect(box.locator(".nk-outcome")).to_have_count(0)
  expect(box.locator(".nk-notice[role=alert][data-tone=warning]").first).to_contain_text("approv")
  new.until(page, "() => window.under === 0")


@pytest.mark.parametrize("there", [True, False])
def test_a_new_team_whose_binding_ended_unknown_reads_it_before_it_says_what_is_missing(still_page, there):
  opened, expect = still_page
  act, stand = ACTS["new-team"], gone.Stand()
  stand.answers[BINDING] = org.WRITE_UNKNOWN
  held = {"object": {"metadata": {"name": "audit-developer"}, "spec": {"role": "developer", "team": "audit", "owner": {"kind": "Project", "id": PAY}}}}
  stand.reads[BINDING[1]] = (200, held) if there else (404, {"error": {"code": "NotFound", "message": "no binding"}})
  page, box = asked(opened, expect, stand, "new-team", DESK)
  press(box)
  covered(expect, box, "saved", act.titles["en"][0])
  expect(box).to_have_count(0)
  if there:
    page.wait_for_function("() => !document.querySelector('.nk-snack')")
  else:
    expect(page.locator(".nk-snack[data-refused] p")).to_have_text(["Team audit created, maybe without its developer binding", org.BROKE["en"]])


@pytest.mark.parametrize("language, lines", [
  ("en", ["It is not known whether audit waits for approval", "It was saved, but the API could not tell whether its approval was asked for.", "Ask an administrator to look for the request. With none, delete it and create it again."]),
  ("pt-BR", ["Não se sabe se audit espera aprovação", "Foi salvo, mas a API não soube dizer se a aprovação foi pedida.", "Peça a quem administra que procure o pedido. Se não houver, exclua e crie de novo."]),
])
def test_a_hold_whose_approval_nobody_knows_is_never_said_to_wait(still_page, language, lines):
  opened, expect = still_page
  stand = gone.Stand()
  stand.answers[ACTS["new-team"].write] = (200, {"result": "created", "id": "team-held", "held": {"approval": "authorization/approvals/hold-1", "written": None, "reason": "ApprovalUnknown"}})
  page, box = asked(opened, expect, stand, "new-team", PHONE, language)
  press(box)
  expect(page.locator(".nk-snack[data-refused] p")).to_have_text(lines)
  expect(box).to_have_count(0)


@pytest.mark.parametrize("name, language, undo", [
  ("add", "en", "remove the person from the team and add them again."), ("add", "pt-BR", "remova a pessoa do time e adicione de novo."),
  ("invite", "en", "revoke the invitation and invite again."), ("invite", "pt-BR", "revogue o convite e convide de novo."),
])
def test_what_to_undo_when_nobody_knows_an_approval_is_the_membership_or_the_invitation(still_page, name, language, undo):
  opened, expect = still_page
  stand = gone.Stand()
  held = {"approval": "authorization/approvals/hold-1", "written": None, "reason": "ApprovalUnknown"}
  stand.answers[ACTS[name].write] = (200, {"result": "created", "object": {"metadata": {"name": "inv-1ab2cd"}}, "held": held})
  page, box = asked(opened, expect, stand, name, PHONE, language)
  press(box)
  expect(page.locator(".nk-snack[data-refused] p").last).to_contain_text(undo)
