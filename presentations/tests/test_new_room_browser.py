"""New room in the large dialog (#4872, static/room-form.js; the mockup docs/specs/portal-pattern/new-screens.html): how long each message is
kept and how much space they may take, in the unit the person picks, which is what is stored and what the opened room says; what becomes of
them once the room is deleted; and the protocol, the installation's or one of the room's own, which is text and never markup. What the dialog
itself does is in test_new_dialog_browser.py, and who may create a room, and where, in test_reef_rooms_screen_browser.py."""
import importlib.machinery
import importlib.util
import pathlib
import re

import pytest
import wcag

HERE = pathlib.Path(__file__).resolve().parent


def load(name, path):
  loader = importlib.machinery.SourceFileLoader(name, str(path))
  module = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
  loader.exec_module(module)
  return module


rooms = load("new_room_rooms", HERE / "test_reef_rooms_screen_browser.py")
deletes, lists, lists_page, baseline = rooms.deletes, rooms.lists, rooms.lists_page, rooms.baseline
SHOP, ORG, WEB = rooms.SHOP, rooms.ORG, rooms.WEB
DIALOG = "dialog.nk-form-dialog"
SMALL, PHONE, TABLET, DESK = (360, 680), (390, 844), (768, 1024), (1280, 800)
SIZES = [SMALL, PHONE, TABLET, DESK]
OWN = "- Talk in <b>one</b> line.\n- <img src=x onerror=alert(1)> is text."
THEIRS = "The room protocol:\n\n- Claim <i>before</i> you take."
KEPT = "What you typed is still in the form."
READS = "What you typed is still in the form. Try again checks first whether it was created."
# Nothing wider than the dialog's body, and on touch nothing one presses under 44 px: a choice is as tall as its card.
FITS = """(box) => { const body = box.querySelector(".nk-form-dialog-body"), found = [];
  if (body.scrollWidth > body.clientWidth) found.push(`wide ${body.scrollWidth} > ${body.clientWidth}`);
  const edge = body.getBoundingClientRect().right;
  for (const each of body.querySelectorAll("*")) if (each.getClientRects().length && each.getBoundingClientRect().right > edge + 0.5) found.push(`past ${each.outerHTML.slice(0, 80)}`);
  for (const each of box.querySelectorAll("button, select, summary, textarea, input:not([type=radio]), label.nk-choice-pick")) {
    const tall = each.getBoundingClientRect().height;
    if (innerWidth < 840 && each.getClientRects().length && tall < 44) found.push(`${tall} ${each.outerHTML.slice(0, 80)}`);
  }
  return found; }"""


def opened(lists_page, size=DESK, project=SHOP, lang="en", scheme="light", places=None, **api):
  """New room opened by who may create one at the bar's place, or at the places given."""
  # The bar's panel keeps web closed under shop, which it is in: it is active as on coming back.
  inner = project == WEB
  page, stand = rooms.at_place(lists_page[0], size, places or {(project or ORG)["id"]: True}, None if inner else project, scheme=scheme, **api)
  if inner:
    page.evaluate("([org, web]) => localStorage.setItem('nereus.project', JSON.stringify({ [org]: web }))", [ORG["id"], WEB["id"]])
    page.reload()
  if lang != "en":
    rooms.in_portuguese(page)
  return page, stand, dialog(page)


def dialog(page):
  page.locator(rooms.PLUS).click()
  box = page.locator(DIALOG)
  box.wait_for()
  return box


def fits(page):
  """What FITS finds, none in the end: a box drawn by steps is looked at again."""
  page.wait_for_function(f"(at) => {{ const found = ({FITS})(document.querySelector(at)); document.body.dataset.fits = found.join(' | '); return !found.length; }}", arg=DIALOG)


def pick(box, value):
  box.locator(f'input[type="radio"][value="{value}"]').check()


def named(box, name="support"):
  box.locator('input[name="name"]').fill(name)


def create(box):
  box.locator('[data-act="ok"]').click()


def error(box, name):
  return box.locator(".nk-field", has=box.page.locator(f'[name="{name}"]')).locator(".nk-field-error")


def sent(stand):
  return [body["spec"] for _, body in stand.put]


def sums(box):
  return box.locator(".role-sum li")


def protocol_read(page, status=200, text=THEIRS):
  """The installation's protocol, and who asked for it."""
  asked = []

  def answer(route):
    asked.append(route.request.url)
    route.fulfill(status=status, json={"protocol": text} if status == 200 else {"error": {"code": "Forbidden" if status == 403 else "ReefMissing", "message": "raw words"}})

  page.route("**/v1/rooms/protocol", answer)
  return asked


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("size", SIZES, ids=lambda size: str(size[0]))
def test_it_holds_at_every_size_with_all_its_choices_open(lists_page, size, scheme):
  _, expect = lists_page
  page, _, box = opened(lists_page, size, scheme=scheme, touch=size[0] < 840)
  expect(box).to_have_accessible_name("New Room")
  expect(box.locator(".nk-form-dialog-title b")).to_have_text("Room")
  expect(box.locator(".nk-form-dialog-scope")).to_have_text("in Project shop")
  expect(box.locator('input[name="name"]')).to_be_focused()
  deletes.shot(page, f"new-room-open-{scheme}", size)
  for value in ("set", "own", "ours"):
    pick(box, value)
  fits(page)
  baseline.assert_no_overflow(page)
  for act in ("close", "cancel", "ok"):
    expect(box.locator(f'[data-act="{act}"]')).to_be_in_viewport(ratio=1)
  assert not wcag.broken(page, f"new-room-{size[0]}x{size[1]}-{scheme}", "")
  deletes.shot(page, f"new-room-full-{scheme}", size)
  # With each refusal under its field, too.
  box.locator('[name="max-age"]').fill("0")
  create(box)
  expect(box.locator(".nk-form-dialog-status")).to_have_text("3 fields to fix")
  fits(page)
  deletes.shot(page, f"new-room-wrong-{scheme}", size)


SAYS = {
  "en": {"age": "30 days", "size": "16 MB", "after": "Its messages are deleted", "labels": ("Messages kept", "Keeps at most", "Once the room is deleted"), "said": "Room support created", "open": "Open",
         "sums": ["Each message is kept for 30 days, then dropped.", "All together they take at most 16 MB; when full, the oldest are dropped first.", "After the room is deleted, its messages are deleted too.",
                  "Its agents get this room's own protocol."]},
  "pt-BR": {"age": "30 dias", "size": "16 MB", "after": "As mensagens dela são apagadas", "labels": ("Mensagens guardadas", "Guarda no máximo", "Depois que a sala é apagada"), "said": "Sala support criada", "open": "Abrir",
            "sums": ["Cada mensagem é guardada por 30 dias, e depois descartada.", "Juntas, ocupam no máximo 16 MB; quando enche, as mais antigas saem primeiro.",
                     "Depois que a sala é apagada, as mensagens são apagadas também.", "Os agentes dela recebem o protocolo próprio da sala."]},
}


@pytest.mark.parametrize("lang", sorted(SAYS))
@pytest.mark.parametrize("size", [PHONE, DESK], ids=lambda size: str(size[0]))
def test_what_is_picked_is_what_is_stored_and_what_the_opened_room_says(lists_page, size, lang):
  _, expect = lists_page
  page, stand, box = opened(lists_page, size, lang=lang)
  words = SAYS[lang]
  named(box)
  for value in ("set", "own", "delete", "ours"):
    pick(box, value)
  expect(box.locator("[data-amount$=M], [data-amount$=G]")).to_have_text([re.compile(r"^16\sMB$"), re.compile(r"^256\sMB$")])
  box.locator('[data-amount="7d"]').click()
  expect(box.locator('[name="max-age"]')).to_have_value("7")
  box.locator('[data-amount="30d"]').click()
  expect(box.locator('[data-amount="30d"]')).to_have_attribute("aria-pressed", "true")
  box.locator('[name="protocol"]').fill(OWN)
  expect(sums(box)).to_have_text(words["sums"])
  spec = {"owner": SHOP, "maxAge": "30d", "maxBytes": "16M", "deletionPolicy": "delete", "protocol": OWN}
  # The command, and the file it takes, hold the same: no flag takes a protocol.
  box.locator('[data-act="cli"]').click()
  shown = page.locator(".nk-cli pre")
  expect(shown).to_have_text(r"$ nereus rooms apply \ --from-file support.yaml")
  page.keyboard.press("Escape")
  box.locator('[data-act="yaml"]').click()
  file = rooms.yaml.safe_load(shown.inner_text())
  assert (file["apiVersion"], file["kind"], file["metadata"], file["spec"]) == ("rooms.getnereus.dev/v1alpha1", "Room", {"name": "support"}, spec)
  page.keyboard.press("Escape")
  create(box)
  expect(box).to_have_count(0)
  assert stand.put == [("rooms/rooms/support?create=true", {"spec": spec, "mustNotExist": True})]
  # The list tells it: its row, marked and with the focus, and a notice that leads to it.
  fresh = page.locator(f"{rooms.SCREEN_AT} [data-fresh]")
  expect(fresh).to_have_count(1)
  expect(fresh).to_contain_text("support")
  expect(fresh.locator(".nk-fresh")).to_have_count(1)
  page.wait_for_function("() => document.activeElement.closest('[data-fresh]')")
  snack = page.locator(".nk-snack")
  expect(snack.locator(".nk-snack-text")).to_have_text(words["said"])
  deletes.shot(page, f"new-room-made-{lang}", size)
  snack.get_by_role("button", name=words["open"]).click()
  for label, value in zip(words["labels"], (words["age"], words["size"], words["after"])):
    expect(rooms.rest(page, label)).to_have_text(value)
  held = page.locator(f"{rooms.SCREEN_AT} .nk-room-protocol")
  expect(held).to_have_text(OWN)
  expect(held.locator("*")).to_have_count(0)
  deletes.shot(page, f"new-room-opened-{lang}", size)


def test_a_room_with_no_limit_of_its_own_says_the_installation_s_and_no_number(lists_page):
  _, expect = lists_page
  page, stand, box = opened(lists_page)
  expect(box.locator("input[type=radio]:checked")).to_have_count(4)
  expect(sums(box)).to_have_text(["Messages are never dropped for their age.", "They take at most the installation's limit; when full, the oldest are dropped first.",
                                  "After the room is deleted, its messages stay stored.", "Its agents get the installation's protocol."])
  expect(box.locator(".nk-choice", has=page.locator('[value="shared"]'))).not_to_contain_text(re.compile(r"\d"))
  expect(box.locator(".nk-choice", has=page.locator('[value="theirs"]')).locator(".nk-choice-line")).to_have_text(
    "The room gets the installation's protocol as it is now. It can be changed later, on the room's Protocol card.")
  # No hole to fill in, before it has a name too.
  box.locator('[data-act="cli"]').click()
  expect(page.locator(".nk-cli pre")).to_have_text(r"$ nereus rooms create \ --owner project/acme/shop \ --deletion-policy retain")
  page.keyboard.press("Escape")
  named(box)
  box.locator('[data-act="cli"]').click()
  expect(page.locator(".nk-cli pre")).to_have_text(r"$ nereus rooms create support \ --owner project/acme/shop \ --deletion-policy retain")
  page.keyboard.press("Escape")
  create(box)
  expect(box).to_have_count(0)
  assert sent(stand) == [{"owner": SHOP, "deletionPolicy": "retain"}]
  page.locator(".nk-snack").get_by_role("button", name="Open").click()
  expect(rooms.rest(page, "Messages kept")).to_have_text("Always")
  expect(rooms.rest(page, "Keeps at most")).to_have_text("The installation's limit")
  expect(rooms.rest(page, "Once the room is deleted")).to_have_text("Its messages are kept")
  # The API wrote the installation's protocol in it: the card never calls it the room's own.
  expect(page.locator(f"{rooms.SCREEN_AT} .nk-room-protocol")).to_have_text(rooms.PROTOCOL)
  expect(page.locator(f"{rooms.SCREEN_AT} .nk-card-foot", has_text="Every agent that joins")).to_have_text("Every agent that joins gets it.")


def test_what_is_wrong_is_said_under_its_field_and_nothing_is_sent(lists_page):
  _, expect = lists_page
  page, stand, box = opened(lists_page)
  for value in ("set", "own", "ours"):
    pick(box, value)
  box.locator('[name="max-age"]').fill("1.5")
  box.locator('[name="max-bytes"]').fill("0")
  create(box)
  for name, why in (("name", "Type a name."), ("max-age", "Type a whole number above 0, such as 30."), ("max-bytes", "Type a whole number above 0, such as 16."),
                    ("protocol", "Write the protocol, or choose the installation's.")):
    expect(error(box, name)).to_have_text(why)
  expect(box.locator('input[name="name"]')).to_be_focused()
  named(box, "Design Review")
  create(box)
  expect(error(box, "name")).to_have_text("A name takes lowercase letters, digits and '-', starting with a letter, at most 36.")
  named(box, "ops")
  create(box)
  expect(error(box, "name")).to_have_text("Another room has this name: choose another.")
  named(box)
  box.locator('[name="max-age"]').fill("3651")
  # What the API counts, an emoji as one.
  box.locator('[name="protocol"]').fill("🐙" * 2001)
  expect(box.locator(".nk-count")).to_have_text("2,001 / 2,000")
  create(box)
  expect(error(box, "max-age")).to_have_text("A message is kept for 3,650 days at most: choose Always to keep it for longer.")
  expect(error(box, "protocol")).to_have_text("A protocol takes 2,000 characters at most: this one has 2,001.")
  assert stand.put == []
  # A choice with nothing to fill in takes its complaint with it.
  pick(box, "always")
  expect(error(box, "max-age")).to_be_hidden()
  box.locator('[name="protocol"]').fill("🐙" * 2000)
  box.locator('[name="max-bytes"]').fill("2")
  box.locator('[name="max-bytes-unit"]').select_option("G")
  create(box)
  expect(box).to_have_count(0)
  assert [(each["maxBytes"], len(each["protocol"]), "maxAge" in each) for each in sent(stand)] == [("2G", 2000, False)]


def test_the_api_s_refusal_of_a_protocol_shows_in_its_field(lists_page):
  _, expect = lists_page
  message = 'Room "support" is invalid: spec.protocol: Too long: may not be more than 2000 characters'
  _, stand, box = opened(lists_page, held=(422, {"error": {"code": "Refused", "message": message}}))
  named(box)
  pick(box, "ours")
  box.locator('[name="protocol"]').fill(OWN)
  create(box)
  expect(error(box, "protocol")).to_have_text(message)
  expect(box.locator('[name="protocol"]')).to_be_focused()
  expect(box.locator(".nk-form-dialog-fail")).to_be_hidden()


@pytest.mark.parametrize("status, code, why", [
  (409, "LimitReached", "The installation has all the rooms it may have: delete one, or ask an administrator."),
  (403, "Forbidden", "You may not do this: ask an administrator."),
])
def test_a_refusal_is_said_over_the_form_which_keeps_what_was_typed(lists_page, status, code, why):
  _, expect = lists_page
  _, stand, box = opened(lists_page, held=(status, {"error": {"code": code, "message": "rooms/rooms/support: raw words, run 'nereus mandate apply'"}}))
  named(box)
  create(box)
  fail = box.locator(".nk-form-dialog-fail")
  expect(fail.locator("b")).to_have_text("Room support was not created")
  expect(fail.locator("p")).to_have_text([why, KEPT])
  stand.held = None
  fail.locator('[data-act="again"]').click()
  expect(box).to_have_count(0)
  assert len(stand.put) == 2


def test_the_installation_s_protocol_is_read_when_it_is_asked_for_and_is_text(lists_page):
  _, expect = lists_page
  page, _, box = opened(lists_page)
  asked = protocol_read(page)
  peek = box.locator(".room-peek")
  expect(peek.locator("summary")).to_have_text("Read the installation's protocol")
  assert asked == []
  peek.locator("summary").click()
  expect(peek.locator(".nk-room-protocol")).to_have_text(THEIRS)
  expect(peek.locator(".nk-room-protocol *")).to_have_count(0)
  # Not read again, and nothing typed by it: leaving asks nothing.
  peek.locator("summary").click()
  peek.locator("summary").click()
  expect(peek.locator(".nk-room-protocol")).to_be_visible()
  assert len(asked) == 1
  box.locator('[data-act="cancel"]').click()
  expect(box).to_have_count(0)


def test_who_may_not_read_the_installation_s_protocol_is_told_so_and_a_failed_read_is_tried_again(lists_page):
  _, expect = lists_page
  page, _, box = opened(lists_page)
  protocol_read(page, 503)
  peek = box.locator(".room-peek")
  peek.locator("summary").click()
  expect(peek.locator("p")).to_have_text("It could not be read. The room gets it all the same.")
  protocol_read(page, 403)
  peek.locator('[data-act="read-protocol"]').click()
  expect(peek.locator("p")).to_have_text("You may not read it here. The room gets it all the same.")
  expect(peek.locator("button")).to_have_count(0)


def test_its_owner_is_the_bar_s_place_or_what_it_is_in_where_the_person_may(lists_page):
  """Asked of can-i: shop, which web is in, is not offered to who may not create a room there."""
  _, expect = lists_page
  page, stand, box = opened(lists_page, project=WEB, places={WEB["id"]: True, ORG["id"]: True})
  owner = box.locator('[data-pick="owner"]')
  expect(owner).to_be_enabled()
  expect(owner.locator(".team-owner-path")).to_have_text("Project shop/web")
  owner.click()
  menu = page.locator(".nk-menu [role^=menuitem]")
  expect(menu).to_have_text(["Project shop/web", "Organization acme"])
  menu.last.click()
  expect(owner).to_be_focused()
  expect(box.locator(".nk-form-dialog-scope")).to_have_text("in Organization acme")
  named(box)
  create(box)
  expect(box).to_have_count(0)
  assert [each["owner"] for each in sent(stand)] == [ORG]


@pytest.mark.parametrize("answer", ["came", "lost", "lost and unread"])
def test_one_that_waits_for_an_approval_is_never_said_to_be_created(lists_page, answer):
  """A lost answer settles at once when the API can be read; when it cannot, Try again reads it first."""
  _, expect = lists_page
  page, stand, box = opened(lists_page)
  named(box)
  rooms.made_now(page, stand)
  stand.gate, stand.held = {"approval": "apr-1"}, None if answer == "came" else "taken"
  stand.one = 503 if answer == "lost and unread" else None
  create(box)
  if stand.one:
    expect(box.locator(".nk-form-dialog-fail b")).to_have_text("Room support may not have been created")
    stand.one = None
    box.locator('.nk-form-dialog-fail [data-act="again"]').click()
  expect(page.locator(".nk-snack")).to_contain_text("Room support waits for approval")
  expect(box).to_have_count(0)
  expect(deletes.rows(page)).to_have_text(sorted([*rooms.NAMES, "support"]))
  expect(page.locator("[data-fresh], .nk-fresh")).to_have_count(0)
  expect(page.locator(".nk-snack")).not_to_contain_text("created")
  assert len(stand.put) == 1


def test_an_answer_that_never_came_claims_nothing_and_the_room_is_made_once(lists_page):
  _, expect = lists_page
  page, stand, box = opened(lists_page, held="taken")
  rooms.made_now(page, stand)
  named(box)
  create(box)
  fail = box.locator(".nk-form-dialog-fail")
  # It was taken, with the installation's protocol in it: the read after it finds it, or says it cannot tell.
  expect(box).to_have_count(0)
  expect(fail).to_have_count(0)
  expect(page.locator(".nk-snack-text")).to_have_text("Room support created")
  assert len(stand.put) == 1


def test_one_that_could_not_be_read_either_is_not_known_and_try_again_reads_first(lists_page):
  _, expect = lists_page
  page, stand, box = opened(lists_page, held="taken")
  rooms.made_now(page, stand)
  stand.one = 503
  named(box)
  create(box)
  fail = box.locator(".nk-form-dialog-fail")
  expect(fail.locator("b")).to_have_text("Room support may not have been created")
  expect(fail.locator("p").last).to_have_text(READS)
  stand.one = None
  fail.locator('[data-act="again"]').click()
  expect(box).to_have_count(0)
  assert len(stand.put) == 1


def test_what_was_changed_after_a_lost_answer_is_written_over_that_room_and_its_own_protocol_goes(lists_page):
  _, expect = lists_page
  page, stand, box = opened(lists_page, held="taken")
  stand.one = 503
  rooms.made_now(page, stand)
  named(box)
  pick(box, "ours")
  box.locator('[name="protocol"]').fill(OWN)
  create(box)
  expect(box.locator(".nk-form-dialog-fail b")).to_have_text("Room support may not have been created")
  pick(box, "theirs")
  stand.one = stand.held = None
  create(box)
  expect(box).to_have_count(0)
  assert [(path, body["spec"]["protocol"], body["mustNotExist"]) for path, body in stand.put] == [("rooms/rooms/support?create=true", OWN, True), ("rooms/rooms/support", "", False)]


def test_leaving_asks_only_once_something_was_typed(lists_page):
  _, expect = lists_page
  page, stand, box = opened(lists_page)
  page.keyboard.press("Escape")
  expect(box).to_have_count(0)
  box = dialog(page)
  pick(box, "delete")
  box.locator('[data-act="cancel"]').click()
  asks = page.locator("dialog.nk-dialog")
  expect(asks).to_contain_text("The room is not created.")
  asks.locator('[data-act="ok"]').click()
  expect(box).to_have_count(0)
  assert stand.put == []


def test_who_went_to_the_shell_while_the_list_was_read_again_keeps_the_focus_there(lists_page):
  """The focus is the page's: the Reef's screen has none of its own while it is in the shell."""
  _, expect = lists_page
  page, _, box = opened(lists_page)
  held = []
  page.route(re.compile(r"/v1/rooms/roomsessions$"), lambda route: held.append(route))
  named(box)
  with page.expect_request(re.compile(r"/v1/rooms/roomsessions$")):
    create(box)
  expect(box).to_have_count(0)
  crumb = page.locator('#context-crumb .context-part[aria-current="true"]')
  crumb.focus()
  page.unroute(re.compile(r"/v1/rooms/roomsessions$"))
  for route in held:
    route.fulfill(status=200, json={"items": []})
  expect(page.locator(f"{rooms.SCREEN_AT} [data-fresh]")).to_have_count(1)
  expect(crumb).to_be_focused()
