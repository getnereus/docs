"""An invitation a Gate holds (#4405) in the real portal, on the stand-in APIs of the Teams screen (test_teams_browser.py)
and of the home with no Organization (test_onboard_browser.py): its row and its head say "Waiting for approval" with the
state's chip, a link opens its Approval only when the API lets the person read it, no action makes a new link, and the
person who creates one is told at once that it waits. Skips when there is no browser."""
import json
import pathlib

import pytest

HERE = pathlib.Path(__file__).resolve().parent


def load(name, path):
  import importlib.machinery
  import importlib.util
  loader = importlib.machinery.SourceFileLoader(name, str(path))
  module = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
  loader.exec_module(module)
  return module


teams = load("teams_browser", HERE / "test_teams_browser.py")
onboard = load("onboard_browser", HERE / "test_onboard_browser.py")
baseline = teams.baseline
still_page = baseline.still_page
PHONE, DESK, PAYMENTS, ONCALL = teams.PHONE, teams.DESK, teams.PAYMENTS, teams.ONCALL
INVITATIONS = "/v1/authentication/invitations"
HOLD = "authorization.getnereus.dev/approval"
APPROVAL = "inv-3oc4ll-create-0a1b"
APPROVAL_PATH = f"/v1/authorization/approvals/{APPROVAL}"
FORBIDDEN = (403, {"error": {"code": "Forbidden", "message": "no binding gives you get on it"}})
WAITING = {"en": "Waiting for approval", "pt-BR": "Esperando aprovação"}


class Stand(teams.Stand):
  """The Teams' stand, whose inv-3oc4ll a Gate holds, its Approval answered as given, and whose creates are held."""

  def __init__(self, approval=(200, {"object": {"metadata": {"name": APPROVAL}}}), written=True, **kwargs):
    super().__init__(**kwargs)
    self.reads[APPROVAL_PATH] = approval
    self.written = written
    self.annotate("inv-3oc4ll", APPROVAL)

  def annotate(self, name, approval):
    next(each for each in self.invitations if each["metadata"]["name"] == name)["metadata"]["annotations"] = {HOLD: approval}

  def computed(self, name, status, **spec):
    """What the API computes of an invitation (status.linkStopped, status.requestEnded), and who stands behind it."""
    one = next(each for each in self.invitations if each["metadata"]["name"] == name)
    one["status"] = {**(one.get("status") or {}), **status}
    one["spec"].update(spec)

  def wrote(self, method, path, body):
    code, answer = super().wrote(method, path, body)
    if (method, path) != ("POST", INVITATIONS):
      return code, answer
    name = answer["object"]["metadata"]["name"]
    self.annotate(name, f"{name}-create-0a1b")
    return code, {**answer, "held": {"approval": f"authorization/approvals/{name}-create-0a1b", "gate": "ops", "approvers": "user/carla", **({} if self.written else {"written": False})}}


def roles(page):
  """The actions of the chosen invitation, by role."""
  return page.locator("#teams-one [data-role]").evaluate_all("nodes => nodes.filter((node) => node.matches('button') && ['resend', 'copylink', 'revoke'].includes(node.dataset.role)).map((node) => node.dataset.role)")


def row_actions(page, name):
  """The actions of an invitation's row in the list, as its swipe or its hover shows them."""
  return page.locator(f'#teams-rows .nk-swipe[data-key="{name}"] .nk-swipe-acts button')


@pytest.mark.parametrize("size", [PHONE, DESK])
@pytest.mark.parametrize("lang", ["en", "pt-BR"])
def test_a_held_invitation_says_it_waits_and_links_to_its_approval(still_page, size, lang):
  opened, expect = still_page
  page = teams.opened_on(opened, Stand(), size, route="#/teams/invitations")
  if lang != "en":
    page.evaluate("localStorage.setItem('nereus.language', 'pt-BR')")
    page.reload()
    page.locator("#teams:not([hidden]) #teams-split:not([data-loading])").wait_for()
  row = page.locator('#teams-rows [data-id="inv-3oc4ll"]')
  expect(row.locator(".nk-state-chip")).to_have_text(WAITING[lang])
  # Only that one: a pending invitation, which the guest can accept, has no chip (#3515).
  expect(page.locator('#teams-rows [data-id="inv-1ab2cd"] .nk-state-chip')).to_have_count(0)
  page.evaluate("location.hash = '#/teams/invitations/inv-3oc4ll'")
  expect(page.locator("#teams-one .teams-tags .nk-state-chip")).to_have_text(WAITING[lang])
  expect(page.locator('#teams-one [data-role="held"] a')).to_have_attribute("href", f"#/authorization/approvals/{APPROVAL}")
  baseline.assert_no_overflow(page)


ENDED = {
  "rejected": {"en": ("Request rejected", "Its request was rejected, so the link lets no one in: revoke the invitation and create a new one."),
               "pt-BR": ("Pedido rejeitado", "O pedido dele foi rejeitado, então o link não deixa ninguém entrar: revogue o convite e crie outro.")},
  "expired": {"en": ("Request expired", "Its request expired, so the link lets no one in: revoke the invitation and create a new one."),
              "pt-BR": ("Pedido expirado", "O pedido dele expirou, então o link não deixa ninguém entrar: revogue o convite e crie outro.")},
}
STOPPED = {
  "creatorDisabled": {"en": ("Stopped", "creator disabled", "ana is disabled, so the link lets no one in until the User is enabled."),
                      "pt-BR": ("Parado", "criador desativado", "ana está desativado, então o link não deixa ninguém entrar até o User ser ativado.")},
  "creatorGone": {"en": ("Stopped", "creator gone", "The User who created it no longer exists"),
                  "pt-BR": ("Parado", "criador removido", "O User que o criou não existe mais")},
  "renewerDisabled": {"en": ("Stopped", "renewer disabled", "bruno is disabled, so the link lets no one in until the User is enabled."),
                      "pt-BR": ("Parado", "quem renovou foi desativado", "bruno está desativado")},
  "renewerGone": {"en": ("Stopped", "renewer gone", "The User who renewed it no longer exists"),
                  "pt-BR": ("Parado", "quem renovou foi removido", "O User que o renovou não existe mais")},
}
DETAILS_AND_REVOKE = {"en": ["Details", "Revoke"], "pt-BR": ["Detalhes", "Revogar"]}


def invitations_in(opened, stand, size, lang):
  page = teams.opened_on(opened, stand, size, route="#/teams/invitations")
  if lang != "en":
    page.evaluate("localStorage.setItem('nereus.language', 'pt-BR')")
    page.reload()
    page.locator("#teams:not([hidden]) #teams-split:not([data-loading])").wait_for()
  return page


def says_so_with_no_new_link(page, expect, name, role, lang, chip, note):
  """The row and the item of an invitation whose link lets no one in: the same chip, why, and only the revoke."""
  shown = page.locator(f'#teams-rows [data-id="{name}"] .nk-state-chip')
  expect(shown).to_have_text(chip)
  box, row = shown.bounding_box(), page.locator(f'#teams-rows [data-id="{name}"]').bounding_box()
  assert row["x"] <= box["x"] and box["x"] + box["width"] <= row["x"] + row["width"], "the chip fits its row"
  expect(row_actions(page, name)).to_have_text(DETAILS_AND_REVOKE[lang])
  page.evaluate(f"location.hash = '#/teams/invitations/{name}'")
  expect(page.locator("#teams-one .teams-tags .nk-state-chip")).to_have_text(chip)
  expect(page.locator(f'#teams-one [data-role="{role}"]')).to_contain_text(note)
  assert roles(page) == ["revoke"]
  baseline.assert_no_overflow(page)


@pytest.mark.parametrize("size", [PHONE, DESK])
@pytest.mark.parametrize("lang", ["en", "pt-BR"])
@pytest.mark.parametrize("ended", list(ENDED))
def test_an_invitation_whose_request_ended_says_how_and_offers_only_its_revoke(still_page, size, lang, ended):
  """#4418: also past its own expiry, and with the User behind it disabled, which would mend nothing if enabled; the API
  answers it to who may not read the Approval."""
  opened, expect = still_page
  stand = Stand(approval=FORBIDDEN)
  stand.annotate("inv-7qk2m4", "inv-7qk2m4-create-0a1b")
  for name in ("inv-3oc4ll", "inv-7qk2m4"):
    stand.computed(name, {"requestEnded": ended, "linkStopped": "creatorDisabled"})
  page = invitations_in(opened, stand, size, lang)
  for name in ("inv-3oc4ll", "inv-7qk2m4"):
    page.evaluate("location.hash = '#/teams/invitations'")
    says_so_with_no_new_link(page, expect, name, "held", lang, *ENDED[ended][lang])
    expect(page.locator('#teams-one [data-role="stopped"]')).to_have_count(0)
    expect(page.locator('#teams-one [data-role="held"] a')).to_have_count(0)


@pytest.mark.parametrize("size", [PHONE, DESK])
@pytest.mark.parametrize("lang", ["en", "pt-BR"])
@pytest.mark.parametrize("why", list(STOPPED))
def test_an_invitation_whose_link_stopped_says_why_and_offers_only_its_revoke(still_page, size, lang, why):
  opened, expect = still_page
  stand = Stand()
  stand.computed("inv-1ab2cd", {"linkStopped": why}, createdBy="ana", renewedBy="bruno")
  page = invitations_in(opened, stand, size, lang)
  chip, reason, note = STOPPED[why][lang]
  expect(page.locator('#teams-rows [data-id="inv-1ab2cd"]')).to_contain_text(f"inv-1ab2cd · {reason} · ")
  says_so_with_no_new_link(page, expect, "inv-1ab2cd", "stopped", lang, chip, note)


def test_a_link_this_screen_still_holds_is_not_offered_once_it_stopped(still_page):
  opened, expect = still_page
  stand = Stand()
  page = teams.opened_on(opened, stand, DESK, route="#/teams/invitations/inv-1ab2cd")
  page.locator('#teams-one [data-role="resend"]').click()
  expect(page.locator('[data-role="link-card"]')).to_be_visible()
  stand.computed("inv-1ab2cd", {"linkStopped": "renewerDisabled"}, renewedBy="ana")
  page.evaluate("location.hash = '#/teams/invitations'")
  page.locator('#teams-split .nk-refresh [data-act="refresh"]').first.click()
  expect(page.locator('#teams-rows [data-id="inv-1ab2cd"] .nk-state-chip')).to_have_text("Stopped")
  expect(row_actions(page, "inv-1ab2cd")).to_have_text(["Details", "Revoke"])
  page.evaluate("location.hash = '#/teams/invitations/inv-1ab2cd'")
  expect(page.locator('#teams-one [data-role="stopped"]')).to_be_visible()
  expect(page.locator('[data-role="link-card"]')).to_have_count(0)
  assert roles(page) == ["revoke"]


def test_a_held_invitation_offers_its_revoke_and_no_new_link(still_page):
  opened, expect = still_page
  page = teams.opened_on(opened, Stand(), DESK, route="#/teams/invitations/inv-1ab2cd")
  expect(page.locator('#teams-one [data-role="resend"]')).to_be_visible()
  assert roles(page) == ["resend", "copylink", "revoke"]
  # The list's own row says the same, before the invitation is chosen.
  expect(row_actions(page, "inv-1ab2cd")).to_have_text(["Details", "Copy a new link", "Resend", "Revoke"])
  expect(row_actions(page, "inv-3oc4ll")).to_have_text(["Details", "Revoke"])
  page.locator('#teams-rows [data-id="inv-3oc4ll"]').click()
  expect(page.locator('#teams-one [data-role="held"]')).to_be_visible()
  assert roles(page) == ["revoke"]
  expect(page.locator("#teams-one")).not_to_contain_text("Resend")


def test_a_person_who_may_not_read_the_approval_gets_no_link(still_page):
  opened, expect = still_page
  page = teams.opened_on(opened, Stand(approval=FORBIDDEN), DESK, route="#/teams/invitations/inv-1ab2cd")
  with page.expect_response(lambda answer: answer.url.endswith(APPROVAL_PATH)) as answered:
    page.locator('#teams-rows [data-id="inv-3oc4ll"]').click()
  assert answered.value.status == 403
  answered.value.finished()
  expect(page.locator('#teams-one [data-role="held"]')).to_contain_text("lets no one in")
  expect(page.locator('#teams-one [data-role="held"] a')).to_have_count(0)


def test_a_held_invitation_past_its_expiry_is_expired_and_takes_no_new_link(still_page):
  opened, expect = still_page
  stand = Stand()
  stand.annotate("inv-7qk2m4", "inv-7qk2m4-create-0a1b")
  page = teams.opened_on(opened, stand, DESK, route="#/teams/invitations/inv-7qk2m4")
  expect(page.locator("#teams-one .teams-tags .nk-state-chip")).to_have_text("Expired")
  assert roles(page) == ["revoke"]
  expect(row_actions(page, "inv-7qk2m4")).to_have_text(["Details", "Revoke"])
  # The approval alone would not make its link work: it needs a new one too.
  expect(page.locator('#teams-one [data-role="held"]')).to_contain_text("once its request is approved it also needs a new link")


def invited(page):
  """Invites dana by e-mail into the team payments, from the Add sheet."""
  page.locator("#shell-fab").click()
  dialog = page.locator(".teams-add")
  dialog.locator('input[name="user"]').fill("dana@example.com")
  dialog.locator('[data-act="ok"]').click()
  dialog.locator('input[name="email"]').wait_for()
  dialog.locator('[data-act="ok"]').click()


def test_the_person_who_invites_under_a_gate_is_told_that_it_waits(still_page):
  opened, expect = still_page
  page = teams.opened_on(opened, Stand(), DESK, route=f"#/teams/open/{PAYMENTS}")
  invited(page)
  expect(page.locator(".nk-snack")).to_contain_text("Invitation to payments made: it waits for an approval")
  expect(page.locator('#teams-one [data-role="held"]')).to_contain_text("lets no one in")
  # The link is shown once, held or not, so it can be copied while this screen has it; Resend would be refused.
  expect(page.locator('[data-role="link-card"] .teams-link-text')).to_contain_text("/invitations/accept#")
  assert roles(page) == ["copylink", "revoke"]


def test_an_invitation_nobody_can_approve_says_so_and_shows_no_link(still_page):
  opened, expect = still_page
  page = teams.opened_on(opened, Stand(written=False), DESK, route=f"#/teams/open/{PAYMENTS}")
  invited(page)
  expect(page.locator(".nk-snack")).to_contain_text("Nobody can approve the invitation to payments")
  expect(page.locator("#teams-one .teams-tags .nk-state-chip")).to_have_text("Waiting for approval")
  expect(page.locator('[data-role="link-card"]')).to_have_count(0)


@pytest.mark.parametrize("written", [True, False, None])
def test_the_first_invitations_after_a_new_organization_say_it_too(still_page, written):
  opened, expect = still_page
  stand = onboard.Stand()
  page = onboard.opened_on(opened, stand, PHONE)
  held = {"approval": "authorization/approvals/inv-1ab2cd-create-0a1b", **({} if written else {"written": written})}
  body = {"result": "created", "object": {"metadata": {"name": "inv-1ab2cd"}}, "token": onboard.TOKENS[0], "held": held}
  page.route(f"**{INVITATIONS}", lambda route: route.fulfill(status=200, content_type="application/json", body=json.dumps(body)))
  page.locator("#onboard-start").click()
  page.locator("#onboard-organization").fill("example")
  page.locator('[data-step-action="next"]').click()
  page.locator("#onboard-project").fill("payments")
  page.locator('[data-step-action="submit"]').click()
  page.locator("#onboard-invite").click()
  if written is None:
    expect(page.locator('.onboard-link [data-role="held"]')).to_contain_text("It is not known whether its approval was asked for")
  elif written:
    expect(page.locator('.onboard-link [data-role="held"]')).to_contain_text("Waiting for approval")
    expect(page.locator(".onboard-link-text")).to_contain_text("/invitations/accept#")
  else:
    expect(page.locator("#onboard-invite-refused")).to_contain_text("nobody can approve it")
    expect(page.locator(".onboard-link")).to_have_count(0)
  baseline.assert_no_overflow(page)
