"""Your profile's Machines (#3748, the mockup docs/specs/portal-pattern/platform-reefs.html) in the real portal on a stand-in API: the
person's own machines, read only, with no key's value; none, a refusal and a failed read say so. NEREUS_SHOTS=<folder> keeps a
picture. Skips when there is no browser."""
import re

import pytest
from test_portal_profile_browser import APPROVALS, navigation

portal_page = navigation.portal_page
PATH = "/v1/core/machines"
MODULUS = "c2FtcGxlLW1vZHVsdXM"


def machine(name, key, last=None):
  return {"metadata": {"name": name, "creationTimestamp": "2026-11-20T10:00:00Z"}, "spec": {"user": "ana", "publicKey": key}, "status": {"lastExchangeTime": last} if last else {}}


MACHINES = [
  machine("ana-laptop", {"kty": "OKP", "crv": "Ed25519", "x": MODULUS, "kid": "0123456789abcdef"}, "2026-11-24T11:40:00Z"),
  machine("shop-prometheus-with-a-name-as-long-as-one-may-be-in-this-list", {"kty": "RSA", "n": MODULUS, "e": "AQAB", "kid": "fedcba9876543210"}),
]


def machines(opened, answer, width=390, height=844, locale="en-US"):
  page = opened([APPROVALS], width=width, height=height, locale=locale, api={PATH: answer})
  with page.expect_request(re.compile(rf"{PATH}\?mine=true$")):
    page.evaluate("location.hash = '#/profile/machines'")
  return page, page.locator("#profile-machines")


@pytest.mark.parametrize("width, height", [(390, 844), (1440, 900)])
@pytest.mark.parametrize("locale", ["en-US", "pt-BR"])
def test_the_section_lists_the_person_s_machines_each_with_its_delete(portal_page, width, height, locale):
  opened, expect = portal_page
  page, box = machines(opened, (200, {"items": MACHINES}), width, height, locale)
  english = locale == "en-US"
  expect(box.locator(".nk-setting-label")).to_have_text([each["metadata"]["name"] for each in MACHINES])
  expect(box.locator(".nk-setting-line")).to_have_text([
    re.compile("^Ed25519 · signed in on Nov 24, " if english else "^Ed25519 · entrou em 24 de nov"), ("Key ID" if english else "ID da chave") + " 0123456789abcdef",
    "RSA · never signed in" if english else "RSA · nunca entrou", ("Key ID" if english else "ID da chave") + " fedcba9876543210"])
  expect(page.locator("#app-title")).to_have_text("Devices and keys" if english else "Dispositivos e chaves")
  for each in MACHINES:
    # The word, and for a reader the machine it deletes.
    expect(box.get_by_role("button", name=f"{'Delete' if english else 'Excluir'} {each['metadata']['name']}", exact=True)).to_have_text("Delete" if english else "Excluir")
  expect(page.locator("#profile")).not_to_contain_text(MODULUS)
  page.wait_for_function("""() => { const box = document.querySelector("#profile-machines"); return box.scrollWidth <= box.clientWidth + 1 && box.getBoundingClientRect().right <= innerWidth; }""")
  navigation.shot(page, f"machines-{locale}-{width}")
  # Another section shows its own cards, and the list is gone.
  page.evaluate("location.hash = '#/profile/you'")
  expect(page.locator("#profile-you")).to_be_visible()
  expect(box).to_have_count(0)


def test_no_machine_says_what_one_is_and_how_to_register_it(portal_page):
  opened, expect = portal_page
  _, box = machines(opened, (200, {"items": []}))
  expect(box.locator(".nk-setting-label")).to_have_text("A machine is a key you register, so a program signs in for you.")
  expect(box.locator(".nk-setting-line")).to_have_text("On the machine itself, run: nereus machine create <name>")


@pytest.mark.parametrize("locale, title, why", [
  ("en-US", "No access to machines", "This sign-in has no user, so it has no machines."), ("pt-BR", "Sem acesso a máquinas", "Este login não tem usuário, então não tem máquinas.")])
def test_a_refusal_is_a_plain_notice_with_nothing_to_try_again(portal_page, locale, title, why):
  """A login with no User, as the first administrator's: asked again, the API says the same."""
  opened, expect = portal_page
  said = "your login is no User's: a Machine is registered by the User who answers for it"
  _, box = machines(opened, (403, {"error": {"code": "Forbidden", "message": said}}), locale=locale)
  expect(box.locator(".nk-setting-label")).to_have_text(title)
  expect(box.locator(".nk-setting-line")).to_have_text(why)
  expect(box.get_by_role("alert")).to_have_count(0)
  expect(box.locator("button")).to_have_count(0)


def test_a_failed_read_is_asked_again(portal_page):
  opened, expect = portal_page
  page, box = machines(opened, (503, {"error": {"code": "Unavailable", "message": ""}}))
  expect(box.get_by_role("alert")).to_have_text("Your machines could not be read.")
  page.stand.api[PATH] = (200, {"items": MACHINES})
  box.get_by_role("button", name="Try again").click()
  expect(box.locator(".nk-setting-label")).to_have_count(2)
  expect(box.get_by_role("alert")).to_have_count(0)
  expect(box).to_be_focused()


LAPTOP = "ana-laptop"


def asking(page, box, name=LAPTOP):
  """The confirmation of a machine's Delete, open."""
  box.get_by_role("button", name=f"Delete {name}", exact=True).click()
  dialog = page.locator(".nk-dialog")
  dialog.wait_for()
  return dialog


def confirmed(dialog, name=LAPTOP):
  dialog.get_by_role("textbox").fill(name)
  dialog.get_by_role("button", name="Delete", exact=True).click()


@pytest.mark.parametrize("width, height", [(390, 844), (1440, 900)])
def test_a_machine_is_deleted_once_its_name_is_typed(portal_page, width, height):
  opened, expect = portal_page
  page, box = machines(opened, (200, {"items": MACHINES}), width, height)
  dialog = asking(page, box)
  expect(dialog).to_contain_text("Delete ana-laptop?")
  expect(dialog).to_contain_text("Its key signs in no more, and its roles go with it.")
  expect(dialog.get_by_role("button", name="Delete", exact=True)).to_be_disabled()
  navigation.shot(page, f"machine-delete-{width}")
  # Cancel changes nothing, and gives the focus back.
  dialog.get_by_role("button", name="Cancel").click()
  expect(box.get_by_role("button", name=f"Delete {LAPTOP}", exact=True)).to_be_focused()
  assert not [each for each in page.stand.asked if each.startswith("DELETE")]
  page.stand.api[f"DELETE {PATH}/{LAPTOP}"] = (200, {"result": "deleted", "existed": True})
  dialog = asking(page, box)
  page.stand.api[PATH] = (200, {"items": MACHINES[1:]})
  confirmed(dialog)
  expect(box.locator(".nk-setting-label")).to_have_text([MACHINES[1]["metadata"]["name"]])
  expect(page.locator(".nk-outcome-said[role=status]")).to_have_text("Machine ana-laptop deleted")
  expect(page.locator(".nk-snack")).to_have_count(0)
  assert [each for each in page.stand.asked if each.startswith("DELETE")] == [f"DELETE {PATH}/{LAPTOP}"]
  # The button went with its machine: the focus is on the card.
  expect(box).to_be_focused()


def told(dialog, expect, title, lines, first):
  """The red that fills the question: what, why, the next step and its first way out, all read by a screen reader."""
  red = dialog.locator('.nk-outcome[data-kind="failed"]:not([inert])')
  expect(red).to_have_accessible_name(title)
  expect(red).to_have_accessible_description(" ".join(lines))
  expect(red.locator("p")).to_have_text(lines)
  expect(red.locator("button")).to_have_text(first)
  expect(red.locator("button").first).to_be_focused()
  expect(red).not_to_have_attribute("data-growing", "")
  return red


NOT, MAYBE = "ana-laptop was not deleted", "ana-laptop may not have been deleted"
LOOK = "Check your machines before you try again."


@pytest.mark.parametrize("answer, title, lines, first", [
  ((403, {"error": {"code": "Forbidden", "message": "machine ana-laptop is another User's. Nothing changed."}}), NOT, ["machine ana-laptop is another User's.", "Ask an administrator of the instance."], "Try again"),
  ((503, {"error": {"code": "WriteUnknown", "message": "it is not known whether it was deleted"}}), MAYBE, ["The instance failed.", LOOK], "Try again"),
  ((503, {"error": {"code": "AuditUnavailable", "message": "The store is away."}}), NOT, ["The store is away.", "Try again in a moment."], "Try again"),
  ((502, {}), MAYBE, ["The instance did not answer.", LOOK], "Try again"),
  ((404, {}), NOT, ["The instance refused it.", "Ask an administrator of the instance."], "Try again"),
  ((401, {}), NOT, ["Your sign-in ended.", "Sign in again."], "Sign in again"),
], ids=["403", "unknown", "503", "gateway", "proxy-404", "401"])
@pytest.mark.parametrize("width, height", [(390, 844), (1440, 900)])
def test_a_delete_refused_or_not_answered_says_so_and_the_machine_stays(portal_page, answer, title, lines, first, width, height):
  opened, expect = portal_page
  page, box = machines(opened, (200, {"items": MACHINES}), width, height)
  page.stand.api[f"DELETE {PATH}/{LAPTOP}"] = answer
  dialog = asking(page, box)
  confirmed(dialog)
  red = told(dialog, expect, title, lines, [first, "Back"])
  expect(page.locator(".nk-snack")).to_have_count(0)
  if first == "Sign in again":
    page.evaluate("() => { window.oidc.UserManager.prototype.signinRedirect = (asked) => { window.__signin = asked; return Promise.resolve(); }; }")
    red.locator("button").first.click()
    page.wait_for_function("() => window.__signin && window.__signin.state.route.startsWith('#/profile')")
  # Back keeps the name that was typed, and the machine is there.
  red.locator('[data-act="form"]').click()
  expect(dialog.locator(".nk-outcome")).to_have_count(0)
  expect(dialog.get_by_role("textbox")).to_have_value(LAPTOP)
  expect(box.locator(".nk-setting-label")).to_have_count(2)
  page.stand.api[f"DELETE {PATH}/{LAPTOP}"] = (200, {"result": "deleted", "existed": True})
  page.stand.api[PATH] = (200, {"items": MACHINES if title == MAYBE else MACHINES[1:]})
  dialog.get_by_role("button", name="Delete", exact=True).click()
  expect(dialog.locator('.nk-outcome[data-kind="saved"]')).to_have_accessible_name("Machine ana-laptop deleted")
  expect(dialog).to_have_count(0)


def deletes(page):
  return len([each for each in page.stand.asked if each.startswith("DELETE")])


def lost(opened, expect, locale="en-US", title=MAYBE, answer=(504, {}), why="The instance did not answer."):
  """A delete whose answer never came: the machines are to be read before another is sent."""
  page, box = machines(opened, (200, {"items": MACHINES}), 1440, 900, **({"locale": locale} if locale != "en-US" else {}))
  page.stand.api[f"DELETE {PATH}/{LAPTOP}"] = answer
  dialog = asking(page, box)
  confirmed(dialog)
  return page, box, dialog, told(dialog, expect, title, [why, LOOK], ["Try again", "Back"])


UNKNOWN = {"answer": (503, {"error": {"code": "WriteUnknown", "message": "it is not known whether it was deleted"}}), "why": "The instance failed."}


@pytest.mark.parametrize("ended", [{}, UNKNOWN], ids=["gateway", "unknown"])
@pytest.mark.parametrize("way", ["again", "form"])
@pytest.mark.parametrize("now", ["gone", "registered again"])
def test_a_lost_delete_that_was_done_is_green_and_never_sent_to_another_machine_of_the_name(portal_page, way, now, ended):
  opened, expect = portal_page
  page, box, dialog, red = lost(opened, expect, **ended)
  other = {**MACHINES[0], "metadata": {**MACHINES[0]["metadata"], "uid": "another"}}
  page.stand.api[PATH] = (200, {"items": MACHINES[1:] if now == "gone" else [other, *MACHINES[1:]]})
  red.locator(f'[data-act="{way}"]').click()
  expect(dialog.locator('.nk-outcome[data-kind="saved"]')).to_have_accessible_name("Machine ana-laptop deleted")
  expect(dialog).to_have_count(0)
  assert deletes(page) == 1


def test_nothing_is_sent_again_while_the_machines_cannot_be_read(portal_page):
  opened, expect = portal_page
  page, box, dialog, red = lost(opened, expect)
  page.stand.api[PATH] = (502, {})
  red.locator('[data-act="again"]').click()
  red = told(dialog, expect, MAYBE, ["Your machines could not be read, so it is not known whether it was deleted.", LOOK], ["Try again", "Back"])
  assert deletes(page) == 1
  page.stand.api[PATH] = (401, {})
  red.locator('[data-act="again"]').click()
  told(dialog, expect, MAYBE, ["Your sign-in ended.", "Sign in again."], ["Sign in again", "Back"])
  assert deletes(page) == 1


@pytest.mark.parametrize("answer, title", [((404, {"error": {"code": "NotFound", "message": "no machine"}}), "Machine ana-laptop was already deleted")])
def test_a_machine_somebody_else_deleted_first_is_said_so(portal_page, answer, title):
  opened, expect = portal_page
  page, box = machines(opened, (200, {"items": MACHINES}))
  page.stand.api[f"DELETE {PATH}/{LAPTOP}"] = answer
  dialog = asking(page, box)
  page.stand.api[PATH] = (200, {"items": MACHINES[1:]})
  confirmed(dialog)
  expect(dialog.locator('.nk-outcome[data-kind="saved"]')).to_have_accessible_name(title)


@pytest.mark.parametrize("answer", [(200, {"held": {"gate": "machines"}}), (409, {"error": {"code": "Held", "message": "held"}})])
def test_a_delete_an_approval_holds_says_that_it_waits(portal_page, answer):
  opened, expect = portal_page
  page, box = machines(opened, (200, {"items": MACHINES}))
  page.stand.api[f"DELETE {PATH}/{LAPTOP}"] = answer
  dialog = asking(page, box)
  confirmed(dialog)
  expect(dialog).to_have_count(0)
  expect(page.locator(".nk-snack")).to_contain_text("ana-laptop waits for an approval: nothing changes before it is given.")
  expect(box.locator(".nk-setting-label")).to_have_count(2)
