"""Where the outcome of a question asked in a dialog is drawn (#4624, owner, 2026-12-28; the NDS's AF5), measured on the Teams'
Delete team, in the real portal on its stand-in API: over the whole screen on a phone, with a form's sizes, and in the dialog in
a wider window; grown from the pressed button, with no motion under prefers-reduced-motion and the same end. The question under
it stays as it was, scrolled too. A phone turned under a red, a keyboard still open, the green's way out, and a dialog in a
shadow root whose host is transformed and filtered. Screenshot baselines (#2706) of the two on a phone. Skips when there is no
browser."""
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


acts = load("teams_outcome_browser_dialog", HERE / "test_teams_outcome_browser.py")
saves = load("save_outcome_browser_dialog", HERE / "test_save_outcome_browser.py")
sheets = load("phone_sheets_browser_dialog", HERE / "test_phone_sheets_browser.py")
users = load("users_outcome_browser_dialog", HERE / "test_users_outcome_browser.py")
roles = load("roles_outcome_browser_dialog", HERE / "test_roles_outcome_browser.py")
gone, baseline = acts.gone, acts.new.baseline
still_page = acts.still_page
PHONE, DESK, SIDE = acts.PHONE, acts.DESK, acts.SIDE
# So low that the question scrolls.
LOW = (390, 360)
DELETE = acts.ACTS["delete"]
SAVED, FAILED = DELETE.titles["en"][:2]
KINDS = pytest.mark.parametrize("kind", ["saved", "failed"])

# The rectangle of an element, and the window's, as [left, top, width, height].
RECT = "(node) => { const at = node.getBoundingClientRect(); return [at.left, at.top, at.width, at.height]; }"


def asking(opened, expect, kind, size, moving=False, scheme=None):
  """Delete team's question, its name typed; the API deletes, or refuses."""
  stand = gone.Stand()
  if kind == "failed":
    stand.answers[DELETE.write] = acts.FAILED
  page, box = acts.asked(opened, expect, stand, "delete", size)
  if scheme:
    page.emulate_media(color_scheme=scheme)
  if moving:
    page.emulate_media(reduced_motion="no-preference")
  # The question at rest, after it popped in.
  page.wait_for_function("(box) => box.getAnimations().length === 0", arg=box.element_handle())
  return page, box


def covered(expect, box, kind):
  return acts.covered(expect, box, kind, SAVED if kind == "saved" else FAILED)


def rect(node):
  return node.evaluate(RECT)


def near(one, other):
  return len(one) == len(other) and all(abs(a - b) < 1 for a, b in zip(one, other))


def until(page, read, right):
  """What read() answers, once right() says it is; fails with the last answer."""
  held = []

  def wrong(_):
    held[:] = [read()]
    return [] if right(held[0]) else [f"still {held[0]}"]

  sheets.settled(page, wrong)
  return held[0]


def lands(page, panel, where):
  """The panel's rectangle is where() says, once the window settled."""
  until(page, lambda: [rect(panel), where()], lambda both: near(*both))


def clean(page):
  until(page, lambda: baseline.sheet_offenders(page), lambda found: found == [])


def refused(page, right):
  return until(page, lambda: baseline.sheet_offenders(page), right)


def past(start, edge):
  """The check's findings name a piece that passes the edge."""
  return lambda found: any(each.startswith(start) and each.endswith(f"the sheet ends at {edge}") for each in found)


def a_hole(found):
  return len(found) == 1 and found[0].startswith("PS1: ") and found[0].endswith("at most 32")


def look(panel):
  """What a form's outcome has: the mark's side, the title's and the reason's sizes."""
  return panel.evaluate("""(panel) => { const size = (name) => panel.querySelector(name) && getComputedStyle(panel.querySelector(name)).fontSize;
    return [getComputedStyle(panel.querySelector(".nk-outcome-mark")).width, size(".nk-outcome-title"), size(".nk-outcome-why p")]; }""")


@KINDS
@pytest.mark.parametrize("moving", [False, True])
def test_on_a_phone_the_outcome_of_a_question_is_the_window_s(still_page, kind, moving):
  opened, expect = still_page
  page, box = asking(opened, expect, kind, PHONE, moving)
  page.evaluate(saves.NO_END)
  acts.press(box)
  panel = covered(expect, box, kind)
  lands(page, panel, lambda: [0, 0, *PHONE])
  lands(page, panel.locator(".nk-outcome-fill"), lambda: [0, 0, *PHONE])
  # Nothing of the page or of the question is over it, to its corners.
  page.wait_for_function("""([w, h]) => { const root = document.querySelector(".nk-outcome").getRootNode();
    return [[2, 2], [w - 2, 2], [2, h - 2], [w - 2, h - 2]].every(([x, y]) => root.elementFromPoint(x, y).closest(".nk-outcome")); }""", arg=list(PHONE))
  until(page, lambda: look(panel), lambda sizes: sizes == ["96px", "24px", "16px" if kind == "failed" else None])
  if kind == "failed":
    # The ways out at the bottom, one over the other, as a form's.
    until(page, lambda: rect(panel.locator('[data-act="form"]')),
          lambda at: abs(at[1] + at[3] - (PHONE[1] - 24)) < 1 and at[0] == 24 and at[2] == PHONE[0] - 48 and at[3] >= 48)
    expect(panel.locator("button")).to_have_text(["Try again", "Back"])


@pytest.mark.parametrize("screen", ["users", "roles"])
def test_the_ways_out_keep_their_size_in_the_other_screens_that_size_their_buttons(still_page, screen):
  """app.css gives every button of these screens' dialogs a finger's 44 px, as the Teams'; the outcome's are its own 48."""
  opened, expect = still_page
  its = {"users": users, "roles": roles}[screen]
  stand = its.the_stand()
  stand.answers[its.ACTS["delete"][2]] = acts.FAILED
  page, box = its.asked(opened, stand, "delete", PHONE)
  its.send(box)
  panel = box.locator('.nk-outcome[data-kind="failed"]:not([data-growing])')
  expect(panel).to_be_visible()
  until(page, lambda: [rect(way)[3] for way in panel.locator("button").all()], lambda heights: heights == [48, 48])


@KINDS
@pytest.mark.parametrize("moving", [False, True])
def test_on_a_computer_it_is_the_dialog_s(still_page, kind, moving):
  opened, expect = still_page
  page, box = asking(opened, expect, kind, DESK, moving)
  page.evaluate(saves.NO_END)
  acts.press(box)
  panel = covered(expect, box, kind)
  # In the middle of the window, with a dialog's sizes.
  until(page, lambda: [rect(panel), rect(box)], lambda both: near(*both) and both[1][2] == 420 and both[1][3] < DESK[1] - 32
        and abs(both[1][0] + both[1][2] / 2 - DESK[0] / 2) <= 1 and abs(both[1][1] + both[1][3] / 2 - DESK[1] / 2) <= 1)
  until(page, lambda: look(panel), lambda sizes: sizes == ["64px", "20px", "14px" if kind == "failed" else None])


@KINDS
def test_on_a_phone_it_grows_from_the_pressed_button_to_the_farthest_corner(still_page, kind):
  opened, expect = still_page
  page, box = asking(opened, expect, kind, PHONE, moving=True)
  page.evaluate(saves.RECORD)
  left, top, width, height = rect(box.locator('[data-act="ok"]'))
  acts.press(box)
  covered(expect, box, kind)
  fill = page.evaluate("() => window.played.find((each) => each.of === 'nk-outcome-fill')")
  small, large = (re.search(r"^circle\(([\d.]+)px at ([\d.]+)px ([\d.]+)px\)$", frame["clipPath"]).groups() for frame in fill["frames"])
  radius, x, y = map(float, large)
  assert float(small[0]) == 0 and small[1:] == large[1:]
  assert abs(x - left - width / 2) <= 1.5 and abs(y - top - height / 2) <= 1.5
  assert radius ** 2 >= max(x, PHONE[0] - x) ** 2 + max(y, PHONE[1] - y) ** 2


@pytest.mark.parametrize("moving", [False, True])
@pytest.mark.parametrize("size", [PHONE, LOW])
def test_back_shows_the_question_as_it_was(still_page, size, moving):
  """Also one taller than the window, scrolled to its end. With motion, the red ends in the middle of the button it came from."""
  opened, expect = still_page
  page, box = asking(opened, expect, "failed", size, moving)
  box.evaluate("(box) => { box.scrollTop = box.scrollHeight; }")
  asked = [rect(box), box.evaluate("(box) => box.scrollTop")]
  left, top, width, height = rect(box.locator('[data-act="ok"]'))
  assert size == PHONE or asked[1] > 0
  acts.press(box)
  panel = covered(expect, box, "failed")
  lands(page, panel, lambda: [0, 0, *size])
  # The question under the red is where it was.
  until(page, lambda: [rect(box), box.evaluate("(box) => box.scrollTop")], lambda now: near(now[0], asked[0]) and abs(now[1] - asked[1]) < 1)
  if moving:
    # From here on only Back's own motion is recorded.
    page.evaluate(saves.RECORD)
  panel.locator('[data-act="form"]').click()
  expect(box.locator(".nk-outcome")).to_have_count(0)
  if moving:
    played = page.evaluate("() => window.played")
    for part in ("nk-outcome-fill", "nk-outcome-wash"):
      (move,) = [each for each in played if each["of"] == part]
      ends = [re.search(r"^circle\(([\d.]+)px at (-?[\d.]+)px (-?[\d.]+)px\)$", frame["clipPath"]).groups() for frame in move["frames"]]
      assert float(ends[0][0]) > 0 and float(ends[1][0]) == 0, ends
      # The circle's centre is told from the panel's corner.
      for _, x, y in ends:
        x, y = move["at"]["left"] + float(x), move["at"]["top"] + float(y)
        assert abs(x - left - width / 2) <= 1.5 and abs(y - top - height / 2) <= 1.5, (part, x, y, [left, top, width, height])
  lands(page, box, lambda: asked[0])
  expect(box.locator("input")).to_have_value("payments-oncall")


def test_a_phone_turned_under_a_red_moves_it_to_the_dialog_and_back(still_page):
  opened, expect = still_page
  page, box = asking(opened, expect, "failed", LOW)
  box.evaluate("(box) => { box.scrollTop = box.scrollHeight; }")
  acts.press(box)
  panel = covered(expect, box, "failed")
  lands(page, panel, lambda: [0, 0, *LOW])
  for size in (SIDE, DESK):
    page.set_viewport_size({"width": size[0], "height": size[1]})
    until(page, lambda: [rect(panel), rect(box)], lambda both: near(*both) and both[0][2] == 420)
    acts.whole(expect, page, panel)
  page.set_viewport_size({"width": PHONE[0], "height": PHONE[1]})
  lands(page, panel, lambda: [0, 0, *PHONE])
  acts.whole(expect, page, panel)
  panel.locator('[data-act="form"]').click()
  expect(box.locator(".nk-outcome")).to_have_count(0)
  expect(box.locator('[data-act="ok"]')).to_be_in_viewport()


def test_with_the_keyboard_open_the_ways_out_are_over_it(still_page):
  """NDS PS3: as much of the screen as is in view, then all of it once the keyboard goes."""
  opened, expect = still_page
  page, box = asking(opened, expect, "failed", PHONE)
  sheets.keyboard(page)
  expect(box).to_have_attribute("data-keys", "")
  acts.press(box)
  panel = covered(expect, box, "failed")
  lands(page, panel, lambda: [0, 0, PHONE[0], PHONE[1] - sheets.KEYBOARD])
  acts.whole(expect, page, panel)
  until(page, lambda: rect(panel.locator('[data-act="form"]')), lambda at: at[1] + at[3] <= PHONE[1] - sheets.KEYBOARD)
  sheets.keyboard(page, top=120)
  lands(page, panel, lambda: [0, 120, PHONE[0], PHONE[1] - sheets.KEYBOARD])
  page.evaluate(sheets.SHUT)
  lands(page, panel, lambda: [0, 0, *PHONE])


def test_the_green_covers_the_screen_until_it_is_gone(still_page):
  """Its way out is of the whole dialog, the question never seen again under it."""
  opened, expect = still_page
  page, box = asking(opened, expect, "saved", PHONE, moving=True)
  page.evaluate("""() => { window.leaving = []; const animate = Element.prototype.animate;
    Element.prototype.animate = function (...given) {
      const made = animate.apply(this, given);
      if (this.matches("dialog") && !(given[1] || {}).pseudoElement) {
        const see = () => { const panel = this.querySelector(".nk-outcome"), at = panel && this.isConnected && panel.getBoundingClientRect();
          if (at) { window.leaving.push([at.left, at.top, at.width, at.height]); requestAnimationFrame(see); } };
        requestAnimationFrame(see);
      }
      return made;
    }; }""")
  acts.press(box)
  covered(expect, box, "saved")
  expect(box).to_have_count(0)
  seen = page.evaluate("() => window.leaving")
  assert seen and all(near(each, [0, 0, *PHONE]) for each in seen), seen


# A screen as a Reef's: a shadow root with the kit's stylesheet, in a host that would hold a fixed box (a transform, a filter).
REEF = """async (ends) => {
  const { confirm } = await import("/actions.js");
  const host = document.createElement("div");
  host.id = "a-reef";
  host.style.cssText = "position: absolute; left: 40px; top: 60px; width: 200px; height: 200px; transform: translate(10px, 20px); filter: blur(0px);";
  const root = host.attachShadow({ mode: "open" });
  const sheet = document.createElement("link");
  sheet.rel = "stylesheet";
  sheet.href = "/kit.css";
  const from = document.createElement("button");
  root.append(sheet, from);
  document.body.append(host);
  await new Promise((done) => { sheet.onload = done; });
  confirm(from, { verb: "delete", name: "storytelling", what: "Its address stops working.",
    send: async () => ends === "saved" || { why: "3 sessions show it.", next: "Delete them first." },
    feedback: { saved: ["", "storytelling", " deleted"], failed: ["", "storytelling", " was not deleted"], unknown: ["", "storytelling", " may not have been deleted"] } });
}"""


@KINDS
@pytest.mark.parametrize("size", [PHONE, DESK])
def test_a_reef_s_dialog_ends_the_same_way(still_page, kind, size):
  opened, expect = still_page
  page = acts.opened_at(opened, gone.Stand(), size, "#/teams")
  page.evaluate(saves.NO_END)
  page.evaluate(REEF, kind)
  box = page.locator("#a-reef .nk-dialog")
  box.locator('[data-act="ok"]').click()
  panel = acts.covered(expect, box, kind, "storytelling deleted" if kind == "saved" else "storytelling was not deleted")
  until(page, lambda: [rect(panel), [0, 0, *PHONE] if size == PHONE else rect(box)],
        lambda both: near(*both) and both[0][2] == (PHONE[0] if size == PHONE else 420))


def test_an_outcome_over_the_window_is_measured_as_the_sheet_on_top(still_page):
  """The baselines' own check (NDS PS1, PS4): the window is its edge, its own boxes that scroll hide
  nothing, and one that does not cover the window is measured against the dialog."""
  opened, expect = still_page
  page, box = asking(opened, expect, "failed", PHONE)
  acts.press(box)
  panel = covered(expect, box, "failed")
  clean(page)
  # A piece past the window's edge, in the box that scrolls and beside it.
  for name in (".nk-outcome-title", '[data-act="form"]'):
    panel.locator(name).evaluate("(piece) => { piece.style.position = 'relative'; piece.style.left = '200px'; }")
    refused(page, past("PS4: ", 390))
    panel.locator(name).evaluate("(piece) => piece.removeAttribute('style')")
  # A hole between its mark and its words.
  panel.locator(".nk-outcome-mark").evaluate("(mark) => { mark.style.marginBottom = '80px'; }")
  refused(page, a_hole)
  with pytest.raises(AssertionError, match="PS1"):
    baseline.assert_no_overflow(page)
  panel.locator(".nk-outcome-mark").evaluate("(mark) => mark.removeAttribute('style')")
  clean(page)
  # One that leaves a strip of the window is no sheet on top.
  panel.evaluate("(panel) => { panel.style.right = '10px'; }")
  edge = round(rect(box)[0] + rect(box)[2])
  refused(page, past("PS4: section.nk-outcome ", edge))


@KINDS
def test_a_form_s_outcome_over_the_window_is_measured_too(still_page, kind):
  opened, expect = still_page
  stand = saves.made.Stand()
  if kind == "failed":
    stand.answers[saves.WRITE] = saves.FAILED
  page, form = saves.editing(opened, stand, PHONE)
  page.evaluate(saves.NO_END)
  form.locator('[data-act="ok"]').click()
  panel = saves.covered(expect, form, kind)
  clean(page)
  panel.locator(".nk-outcome-mark").evaluate("(mark) => { mark.style.marginBottom = '80px'; }")
  refused(page, a_hole)


def test_an_outcome_in_the_dialog_is_measured_against_the_dialog(still_page):
  opened, expect = still_page
  page, box = asking(opened, expect, "failed", DESK)
  acts.press(box)
  panel = covered(expect, box, "failed")
  until(page, lambda: baseline.sheet_offenders(page), lambda found: not [each for each in found if each.startswith("PS4")])
  panel.evaluate("(panel) => { panel.style.right = '-20px'; }")
  edge = round(rect(box)[0] + rect(box)[2])
  refused(page, past("PS4: section.nk-outcome ", edge))


@pytest.mark.parametrize("scheme", ["light", "dark"])
@KINDS
def test_the_outcome_of_a_question_looks_as_the_mockup_on_a_phone(still_page, kind, scheme):
  opened, expect = still_page
  page, box = asking(opened, expect, kind, PHONE, scheme=scheme)
  # The green stays while the picture is taken.
  page.evaluate(saves.NO_END)
  acts.press(box)
  covered(expect, box, kind)
  page.mouse.move(0, 0)
  baseline.assert_no_overflow(page)
  baseline.matches(page, baseline.split_name(f"teams-delete-{kind}", PHONE, scheme))
