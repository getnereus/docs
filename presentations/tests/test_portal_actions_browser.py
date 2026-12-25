"""The kit's item actions beside its menu (#3153, PR 2; ADR 0038 amended, the mockup docs/specs/portal-pattern/actions.html),
in a real browser: a fixture screen, in its own shadow root with the kit linked from element.kit, imports
element.actionKit and calls confirm (.nk-dialog, the delete confirmation), sheet (.nk-sheet, a side sheet, the whole
window on a phone), snack (.nk-snack) and terminal (.nk-term, Copy in its title bar). The portal's real files on the
stand of the navigation tests, under its CSP: every wait polls from Python. Skips when there is no browser."""
import pathlib
import time

import pytest

HERE = pathlib.Path(__file__).resolve().parent


def load(name, path):
  import importlib.machinery
  import importlib.util
  loader = importlib.machinery.SourceFileLoader(name, str(path))
  module = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
  loader.exec_module(module)
  return module


navigation = load("portal_navigation_browser", HERE / "test_portal_navigation_browser.py")
portal_page = navigation.portal_page

# The fixture: a button per call of the kit, and every answer the kit gave, in order.
FIXTURE = """customElements.define("nereus-acts", class extends HTMLElement {
  async connectedCallback() {
    const root = this.attachShadow({ mode: "open" });
    const link = document.createElement("link");
    link.rel = "stylesheet";
    link.href = this.kit;
    const kit = await import(this.actionKit);
    const said = document.createElement("p");
    said.className = "said";
    const tell = (word) => { said.textContent += word + " "; };
    const button = (name, run) => {
      const each = document.createElement("button");
      each.type = "button";
      each.className = name;
      each.textContent = name;
      each.addEventListener("click", () => run(each));
      return each;
    };
    const runs = {
      remove: async (anchor) => tell("confirm:" + await kit.confirm(anchor, {
        verb: "delete", name: "trial-env-1702", what: "The k3d cluster and its 3 workloads go away. This cannot be undone.",
        command: "nereus environment delete trial-env-1702",
      })),
      edit: async (anchor) => {
        const body = document.createElement("div");
        const field = document.createElement("input");
        field.name = "owner";
        field.value = "web";
        field.setAttribute("aria-label", "Owner");
        body.append(field);
        tell("sheet:" + await kit.sheet(anchor, {
          title: "Edit trial-env-1702", body, verb: "Save",
          command: () => "nereus environment edit trial-env-1702 --owner " + field.value,
          save: () => field.value.trim() !== "",
        }));
      },
      purge: async (anchor) => tell("confirm:" + await kit.confirm(anchor, {
        verb: "delete", name: "core-1", what: "The vcluster cluster and its 3 workloads go away.",
        command: "nereus environment delete core-1", typeName: true,
      })),
      fields: async (anchor) => {
        const body = document.createElement("div");
        const name = kit.field(document, { name: "name", label: "Name", value: "core-1", readonly: true, help: "A name stays" });
        const project = kit.field(document, { name: "project", label: "Project", value: "core", required: true, help: "Its name, or its path" });
        const note = kit.field(document, { name: "note", label: "Note", optional: "optional: empty, nothing is noted" });
        body.append(kit.legend(document), name, project, note);
        tell("sheet:" + await kit.sheet(anchor, { title: "Edit core-1", body, verb: "Save", save: () => kit.checked(body) }));
      },
      snack: async (anchor) => tell("snack:" + await kit.snack(anchor, kit.doneText("Environment", "delete"), { action: "Undo", timeout: 60000 })),
      brief: async (anchor) => tell("snack:" + await kit.snack(anchor, "Kubeconfig copied", { timeout: 300 })),
      refuse: async (anchor) => tell("refused:" + await kit.refused(anchor, {
        what: "core-1 was not saved", why: "The API failed.", next: { label: "Try again", run: () => tell("run") },
      })),
      within: async (anchor) => {
        const body = document.createElement("div");
        body.append(button("inside", (each) => runs.refuse(each)));
        tell("sheet:" + await kit.sheet(anchor, { title: "Edit core-1", body, verb: "Save" }));
      },
      native: () => {
        // A screen's own <dialog>, with no key handler: the browser's Escape closes it, and it stays in the document.
        const box = document.createElement("dialog");
        box.className = "own";
        box.append(button("inside", (each) => runs.refuse(each)));
        root.append(box);
        box.showModal();
      },
      choose: async (anchor) => tell("menu:" + await kit.menu(anchor, [[{ id: "one", label: "One" }]])),
      term: () => root.querySelector(".place").replaceChildren(kit.terminal(document, "nereus environment delete trial-env-1702")),
    };
    const place = document.createElement("div");
    place.className = "place";
    root.append(link, said, ...Object.entries(runs).map(([name, run]) => button(name, run)), place);
  }
});
"""

ACTS = {"reef": "acts", "tab": "Acts", "element": "nereus-acts", "module": "nereus-acts.js", "icon": "waves", "source": FIXTURE}


def on_acts(opened, width=1440, height=900, scheme="dark"):
  page = opened([ACTS, navigation.TIDE], width=width, height=height, scheme=scheme)
  page.locator('#tabs [data-tab="acts"]').click()
  page.locator("nereus-acts .remove").wait_for()
  return page


def still(page, timeout_ms=3000):
  """Waits until no animation runs, the page's and the fixture's shadow root's, polling from Python: the CSP refuses an eval."""
  end = time.monotonic() + timeout_ms / 1000
  running = "[document, document.querySelector('nereus-acts').shadowRoot].flatMap((root) => root.getAnimations()).filter((each) => each.playState === 'running').length"
  while page.evaluate(running) and time.monotonic() < end:
    page.wait_for_timeout(50)


def focused(page):
  """The id or class of what holds the focus inside the fixture's shadow root."""
  return page.evaluate("(() => { const at = document.querySelector('nereus-acts').shadowRoot.activeElement; return at ? (at.dataset.act || at.className) : ''; })()")


@pytest.mark.parametrize("width,height", [(1440, 900), (390, 844)])
def test_delete_asks_first_naming_the_item_what_goes_with_it_and_the_command(portal_page, width, height):
  opened, expect = portal_page
  page = on_acts(opened, width, height)
  page.locator("nereus-acts .remove").click()
  dialog = page.locator("nereus-acts .nk-dialog")
  expect(dialog).to_be_visible()
  expect(dialog).to_have_attribute("role", "alertdialog")
  expect(dialog.locator(".nk-dialog-title")).to_have_text("Delete trial-env-1702?")
  expect(dialog).to_contain_text("The k3d cluster and its 3 workloads go away.")
  # #3528: the command waits behind the compact button, never open in the dialog.
  expect(dialog.locator(".nk-term")).to_have_count(0)
  buttons = dialog.locator(".nk-dialog-actions button")
  expect(buttons).to_have_text(["Cancel", "Delete"])
  # Cancel holds the focus first: Enter never deletes by accident.
  assert focused(page) == "cancel"
  still(page)
  box = dialog.bounding_box()
  assert box["x"] >= 0 and box["x"] + box["width"] <= width and box["y"] >= 0 and box["y"] + box["height"] <= height
  navigation.shot(page, f"actions-dialog-{width}")
  dialog.locator('[data-act="cli"]').click()
  expect(page.locator(".nk-term")).to_contain_text("nereus environment delete trial-env-1702")
  page.keyboard.press("Escape")
  expect(page.locator(".nk-cli")).to_have_count(0)
  expect(dialog).to_be_visible()
  dialog.locator('[data-act="ok"]').click()
  expect(dialog).to_have_count(0)
  expect(page.locator("nereus-acts .said")).to_have_text("confirm:true ")
  assert focused(page) == "remove"


def test_cancel_escape_and_the_scrim_answer_no_and_leave_the_screen_as_it_was(portal_page):
  opened, expect = portal_page
  page = on_acts(opened)
  said = page.locator("nereus-acts .said")
  page.locator("nereus-acts .remove").click()
  page.locator('nereus-acts .nk-dialog [data-act="cancel"]').click()
  expect(said).to_have_text("confirm:false ")
  page.locator("nereus-acts .remove").click()
  page.locator("nereus-acts .nk-dialog").wait_for()
  page.keyboard.press("Escape")
  expect(said).to_have_text("confirm:false confirm:false ")
  expect(page.locator("nereus-acts .nk-dialog")).to_have_count(0)
  page.locator("nereus-acts .remove").click()
  page.locator("nereus-acts .nk-dialog").wait_for()
  still(page)
  page.mouse.click(8, 8)
  expect(said).to_have_text("confirm:false confirm:false confirm:false ")


def test_the_dialog_keeps_the_focus_inside_it(portal_page):
  opened, expect = portal_page
  page = on_acts(opened)
  page.locator("nereus-acts .remove").click()
  page.locator("nereus-acts .nk-dialog").wait_for()
  seen = set()
  for _ in range(6):
    page.keyboard.press("Tab")
    seen.add(page.evaluate("(() => { const at = document.querySelector('nereus-acts').shadowRoot.activeElement; return Boolean(at && at.closest('.nk-dialog')); })()"))
  assert seen == {True}


@pytest.mark.parametrize("width,height", [(1440, 900), (390, 844)])
def test_edit_opens_a_side_sheet_on_a_desktop_and_the_whole_window_on_a_phone(portal_page, width, height):
  opened, expect = portal_page
  page = on_acts(opened, width, height)
  page.locator("nereus-acts .edit").click()
  sheet = page.locator("nereus-acts .nk-sheet")
  expect(sheet).to_be_visible()
  expect(sheet).to_have_attribute("role", "dialog")
  expect(sheet).to_have_attribute("aria-label", "Edit trial-env-1702")
  expect(sheet.locator(".nk-sheet-title")).to_have_text("Edit trial-env-1702")
  # The field takes the focus; the footer repeats the verb.
  expect(sheet.locator("input")).to_be_focused()
  expect(sheet.locator(".nk-sheet-actions button")).to_have_text(["Cancel", "Save"])
  still(page)
  box = sheet.bounding_box()
  if width >= 600:
    assert box["width"] == pytest.approx(400, abs=1) and box["x"] + box["width"] == pytest.approx(width, abs=1), box
  else:
    assert box["width"] == pytest.approx(width, abs=1) and box["height"] == pytest.approx(height, abs=1), box
  navigation.shot(page, f"actions-sheet-{width}")
  # The command waits behind its button (#3409) and follows what is typed, read when the button is pressed.
  expect(sheet.locator(".nk-term")).to_have_count(0)
  expect(sheet.locator('[data-act="yaml"]')).to_have_count(0)
  term = page.locator("nereus-acts .nk-cli .nk-term pre")
  for owner in ("web", "data"):
    sheet.locator("input").fill(owner)
    sheet.locator('[data-act="cli"]').click()
    expect(term).to_have_text(f"$ nereus environment edit trial-env-1702 \\\n    --owner {owner}")
    # With no YAML the modal has one view, its title the command's.
    expect(page.locator("nereus-acts .nk-cli-views")).to_have_count(0)
    page.keyboard.press("Escape")
    expect(term).to_have_count(0)
    assert focused(page) == "cli"
  sheet.locator('[data-act="ok"]').click()
  expect(sheet).to_have_count(0)
  expect(page.locator("nereus-acts .said")).to_have_text("sheet:true ")


def test_a_sheet_that_refuses_its_save_stays_open_and_its_close_answers_no(portal_page):
  opened, expect = portal_page
  page = on_acts(opened)
  page.locator("nereus-acts .edit").click()
  sheet = page.locator("nereus-acts .nk-sheet")
  sheet.locator("input").fill("")
  sheet.locator('[data-act="ok"]').click()
  expect(sheet).to_be_visible()
  expect(page.locator("nereus-acts .said")).to_have_text("")
  sheet.locator('[data-act="close"]').click()
  expect(sheet).to_have_count(0)
  expect(page.locator("nereus-acts .said")).to_have_text("sheet:false ")
  assert focused(page) == "edit"


@pytest.mark.parametrize("width,height", [(1440, 900), (390, 844)])
def test_the_snackbar_says_the_verb_above_the_status_bar_and_its_action_answers(portal_page, width, height):
  opened, expect = portal_page
  page = on_acts(opened, width, height)
  page.locator("nereus-acts .snack").click()
  snack = page.locator("nereus-acts .nk-snack")
  expect(snack).to_have_attribute("role", "status")
  expect(snack.locator(".nk-snack-text")).to_have_text("Environment deleted")
  still(page)
  box, bar = snack.bounding_box(), page.locator("#status-bar").bounding_box()
  assert box["y"] + box["height"] <= bar["y"] + 0.5, (box, bar)
  assert box["x"] >= 0 and box["x"] + box["width"] <= width
  navigation.shot(page, f"actions-snack-{width}")
  # One at a time: a second replaces the first, which answers nothing.
  page.locator("nereus-acts .snack").click()
  expect(page.locator("nereus-acts .nk-snack")).to_have_count(1)
  expect(page.locator("nereus-acts .said")).to_have_text("snack:null ")
  snack.locator('[data-act="action"]').click()
  expect(snack).to_have_count(0)
  expect(page.locator("nereus-acts .said")).to_have_text("snack:null snack:Undo ")


def test_the_snackbar_goes_by_itself_and_its_close_dismisses_it(portal_page):
  opened, expect = portal_page
  page = on_acts(opened)
  page.locator("nereus-acts .brief").click()
  expect(page.locator("nereus-acts .nk-snack")).to_have_count(0, timeout=3000)
  expect(page.locator("nereus-acts .said")).to_have_text("snack:null ")
  page.locator("nereus-acts .snack").click()
  page.locator('nereus-acts .nk-snack [data-act="close"]').click()
  expect(page.locator("nereus-acts .said")).to_have_text("snack:null snack:null ")


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_the_terminal_copies_the_command_as_typed_and_says_copied_for_two_seconds(portal_page, scheme):
  opened, expect = portal_page
  page = on_acts(opened, scheme=scheme)
  page.context.grant_permissions(["clipboard-read", "clipboard-write"])
  page.locator("nereus-acts .term").click()
  term = page.locator("nereus-acts .nk-term")
  expect(term.locator(".nk-term-verb")).to_have_text("delete")
  expect(term.locator(".nk-term-name")).to_have_text("trial-env-1702")
  # The decks' palette, dark in either scheme.
  assert page.evaluate("getComputedStyle(document.querySelector('nereus-acts').shadowRoot.querySelector('.nk-term')).backgroundColor") == "rgb(7, 11, 20)"
  copy = term.locator(".nk-term-copy")
  expect(copy).to_have_text("Copy")
  copy.click()
  expect(copy).to_have_text("Copied")
  expect(copy).to_have_attribute("data-done", "")
  navigation.shot(page, f"actions-terminal-{scheme}")
  assert page.evaluate("navigator.clipboard.readText()") == "nereus environment delete trial-env-1702"
  expect(copy).to_have_text("Copy", timeout=3500)
  expect(copy).not_to_have_attribute("data-done", "")


def test_a_delete_that_takes_workloads_along_waits_for_the_name_typed(portal_page):
  """#3200: with workloads, the dialog asks to type the name; the red button wakes only on the exact name."""
  opened, expect = portal_page
  page = on_acts(opened)
  page.locator("nereus-acts .purge").click()
  dialog = page.locator("nereus-acts .nk-dialog")
  typed = dialog.locator('.nk-field input[data-act="name"]')
  expect(dialog.locator(".nk-field-label")).to_have_text("Type core-1 to confirm")
  ok = dialog.locator('[data-act="ok"]')
  expect(ok).to_be_disabled()
  # The field holds the focus: the name is what comes next.
  assert focused(page) == "name"
  typed.fill("core-")
  expect(ok).to_be_disabled()
  typed.fill("core-1")
  expect(ok).to_be_enabled()
  # Enter in the field confirms once the name is right.
  typed.press("Enter")
  expect(dialog).to_have_count(0)
  expect(page.locator("nereus-acts .said")).to_have_text("confirm:true ")


@pytest.mark.parametrize("scheme", ["dark", "light"])
def test_the_kit_s_fields_mark_the_required_ones_and_refuse_an_empty_one(portal_page, scheme):
  """#3200, the kit's .nk-field (ADR 0038's amendment, for #3154 and #3155): a red asterisk after a required label, one
  "* required" legend, the optional ones saying why; an empty required field gets a 2 px red border and its message, and
  Save keeps the sheet open with the focus on it. A field is white (surface-container-lowest); a read-only one is
  transparent with a dashed border."""
  opened, expect = portal_page
  page = on_acts(opened, scheme=scheme)
  page.locator("nereus-acts .fields").click()
  sheet = page.locator("nereus-acts .nk-sheet")
  expect(sheet.locator(".nk-field-legend")).to_have_text("* required")
  expect(sheet.locator(".nk-field[data-required] .nk-field-label")).to_have_text("Project")
  star = page.evaluate("getComputedStyle(document.querySelector('nereus-acts').shadowRoot.querySelector('.nk-field[data-required] .nk-field-label'), '::after').content")
  assert star == '"*"'
  expect(sheet.locator('.nk-field:has([name="note"]) .nk-field-optional')).to_have_text("optional: empty, nothing is noted")
  read_only = sheet.locator('[name="name"]')
  assert read_only.evaluate("el => getComputedStyle(el).borderStyle") == "dashed"
  assert read_only.evaluate("el => getComputedStyle(el).backgroundColor") == "rgba(0, 0, 0, 0)"
  project = sheet.locator('[name="project"]')
  lowest = project.evaluate("el => getComputedStyle(el).getPropertyValue('--nk-field-bg').trim()")
  assert lowest
  project.fill("")
  sheet.locator('[data-act="ok"]').click()
  expect(sheet).to_be_visible()
  field = sheet.locator('.nk-field:has([name="project"])')
  expect(field).to_have_attribute("data-invalid", "")
  expect(field.locator(".nk-field-error")).to_have_text("Project is required.")
  assert project.evaluate("el => getComputedStyle(el).borderTopWidth") == "2px"
  assert focused(page) == "nk-field-input"
  expect(project).to_have_attribute("aria-invalid", "true")
  still(page)
  navigation.shot(page, f"actions-fields-{scheme}")
  # Typed again, it is mended at once; Save closes.
  project.fill("portal")
  expect(field).not_to_have_attribute("data-invalid", "")
  sheet.locator('[data-act="ok"]').click()
  expect(page.locator("nereus-acts .said")).to_have_text("sheet:true ")


# ---------- A refusal (#3516, NDS M2) ----------


def refusal(page):
  return page.locator("nereus-acts .nk-snack[data-refused]")


@pytest.mark.parametrize("opener", ["within", "native"])
@pytest.mark.parametrize("width,height", [(1440, 900), (390, 844)])
def test_a_refusal_in_an_open_dialog_can_be_used(portal_page, width, height, opener):
  opened, expect = portal_page
  page = on_acts(opened, width, height)
  page.locator(f"nereus-acts .{opener}").click()
  page.locator("nereus-acts dialog .inside").click()
  expect(page.locator("nereus-acts dialog[open] .nk-snack-what")).to_have_text("core-1 was not saved")
  still(page)
  box = refusal(page).bounding_box()
  assert box["x"] >= 0 and box["x"] + box["width"] <= width and box["y"] + box["height"] <= height, box
  refusal(page).get_by_role("button", name="Try again").click(timeout=3000)
  expect(refusal(page)).to_have_count(0)
  expect(page.locator("nereus-acts .said")).to_have_text("run refused:true ")
  assert focused(page) == "inside"


@pytest.mark.parametrize("opener,answers", [("within", {"sheet:false", "refused:false"}), ("native", {"refused:false"})])
def test_an_open_dialog_s_escape_is_its_own_and_its_refusal_goes_with_it(portal_page, opener, answers):
  opened, expect = portal_page
  page = on_acts(opened)
  page.locator(f"nereus-acts .{opener}").click()
  page.locator("nereus-acts dialog .inside").click()
  expect(refusal(page)).to_be_visible()
  page.keyboard.press("Escape")
  expect(page.locator("nereus-acts dialog[open]")).to_have_count(0)
  expect(refusal(page)).to_have_count(0)
  expect(page.locator("nereus-acts .said")).to_contain_text("refused:false")
  page.wait_for_function("""(answers) => {
    const said = document.querySelector("nereus-acts").shadowRoot.querySelector(".said").innerText.split(/\\s+/).filter(Boolean);
    return [...new Set(said)].sort().join(" ") === answers;
  }""", arg=" ".join(sorted(answers)))


@pytest.mark.parametrize("redraw", [
  "at.shadowRoot.querySelector('.nk-snack').remove()",
  "at.shadowRoot.replaceChildren(at.shadowRoot.querySelector('.said'))",
  "(window.kept = at).remove()",
])
def test_a_redraw_that_takes_the_refusal_away_answers_false_and_leaves_no_observer(portal_page, redraw):
  opened, expect = portal_page
  page = on_acts(opened)
  # Counted in an attribute, which expect() reads from its own world: wait_for_function adds an observer to the page's.
  page.evaluate("""() => {
    const count = document.documentElement.dataset;
    count.watching = 0;
    const { observe, disconnect } = MutationObserver.prototype;
    MutationObserver.prototype.observe = function (...given) { if (!this.counted) { this.counted = true; count.watching = Number(count.watching) + 1; } return observe.apply(this, given); };
    MutationObserver.prototype.disconnect = function () { if (this.counted) { this.counted = false; count.watching = Number(count.watching) - 1; } return disconnect.call(this); };
  }""")
  page.locator("nereus-acts .refuse").click()
  expect(refusal(page)).to_be_visible()
  # Two: one for the refusal's own place, one for the page's language (#3516).
  expect(page.locator("html")).to_have_attribute("data-watching", "2")
  page.evaluate("(() => { const at = document.querySelector('nereus-acts'); window.said = at.shadowRoot.querySelector('.said'); " + redraw + "; })()")
  expect(page.locator("html")).to_have_attribute("data-watching", "0")
  page.wait_for_function("() => window.said.textContent === 'refused:false '")


def test_escape_closes_a_refusal_from_its_anchor_and_from_inside_it(portal_page):
  opened, expect = portal_page
  page = on_acts(opened)
  page.locator("nereus-acts .refuse").click()
  expect(refusal(page)).to_be_visible()
  page.keyboard.press("Escape")
  expect(refusal(page)).to_have_count(0)
  expect(page.locator("nereus-acts .said")).to_have_text("refused:false ")
  page.locator("nereus-acts .refuse").click()
  refusal(page).get_by_role("button", name="Try again").focus()
  page.keyboard.press("Escape")
  expect(page.locator("nereus-acts .said")).to_have_text("refused:false refused:false ")
  assert focused(page) == "refuse"
  # A snack keeps its own ways out: Escape is none of them.
  page.locator("nereus-acts .snack").click()
  page.keyboard.press("Escape")
  page.wait_for_timeout(100)
  expect(page.locator("nereus-acts .nk-snack")).to_have_count(1)


def test_one_escape_does_one_thing_the_menu_or_the_sheet_first_then_the_refusal_then_the_screen(portal_page):
  opened, expect = portal_page
  page = on_acts(opened)
  # What the screen does with an Escape nobody took, as split.js reads it.
  page.evaluate("() => { window.screens = 0; document.addEventListener('keydown', (event) => { if (event.key === 'Escape' && !event.defaultPrevented) window.screens += 1; }); }")
  for opener, over in (("choose", ".nk-menu"), ("edit", "dialog[open]")):
    page.locator("nereus-acts .refuse").click()
    page.locator(f"nereus-acts .{opener}").click()
    expect(page.locator(f"nereus-acts {over}")).to_be_visible()
    page.keyboard.press("Escape")
    expect(page.locator(f"nereus-acts {over}")).to_have_count(0)
    expect(refusal(page)).to_be_visible()
    page.keyboard.press("Escape")
    expect(refusal(page)).to_have_count(0)
    page.wait_for_function("() => window.screens === 0")
  page.keyboard.press("Escape")
  page.wait_for_function("() => window.screens === 1")
  # A sheet a screen draws itself (aria-modal), whose own key handler hides it and lets the Escape go on.
  page.locator("nereus-acts .refuse").click()
  page.evaluate("""() => {
    const own = document.createElement("div");
    own.setAttribute("aria-modal", "true");
    own.tabIndex = -1;
    own.textContent = "own sheet";
    own.addEventListener("keydown", () => { own.hidden = true; });
    document.querySelector("nereus-acts").shadowRoot.append(own);
    own.focus();
  }""")
  page.keyboard.press("Escape")
  page.wait_for_timeout(100)
  expect(refusal(page)).to_be_visible()
  page.locator("nereus-acts .refuse").focus()
  page.keyboard.press("Escape")
  expect(refusal(page)).to_have_count(0)


@pytest.mark.parametrize("lose", ["anchor.disabled = true", "anchor.remove()"])
def test_a_refusal_whose_anchor_cannot_take_the_focus_gives_it_to_a_control_nearby(portal_page, lose):
  opened, expect = portal_page
  page = on_acts(opened)
  page.locator("nereus-acts .refuse").click()
  page.evaluate("(() => { const anchor = document.querySelector('nereus-acts').shadowRoot.querySelector('.refuse'); " + lose + "; })()")
  refusal(page).locator('[data-act="close"]').click()
  expect(refusal(page)).to_have_count(0)
  assert focused(page) == "remove"
