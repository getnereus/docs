"""The cards of an opened item and the Journeys screen in the NDS (#4429): on the site the docs build publishes, the card's page
folds such a card to its name and one line, marks its news with a dot until it is opened, and Reset layout brings back the
screen's own folded cards; the Journeys page shows each state the entry names on the approved mockup. Skips when there is no
browser."""
import importlib.machinery
import importlib.util
import pathlib
import shutil

import pytest
import yaml

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parents[2]
_loader = importlib.machinery.SourceFileLoader("nds_guideline_browser", str(HERE / "test_nds_guideline_browser.py"))
guideline = importlib.util.module_from_spec(importlib.util.spec_from_loader("nds_guideline_browser", _loader))
_loader.exec_module(guideline)
site = guideline.site
MOCKUP = "specs/board-journeys/journeys.html"


@pytest.fixture
def opened(site, tmp_path):
  """A page of the site at a size, the mockup beside it where the docs build puts it; no page may throw."""
  sync_api = pytest.importorskip("playwright.sync_api")
  (tmp_path / MOCKUP).parent.mkdir(parents=True)
  shutil.copyfile(REPO / "docs" / MOCKUP, tmp_path / MOCKUP)
  errors = []
  with sync_api.sync_playwright() as playwright:
    browser = guideline.navigation.chromium(playwright)

    def open_page(path, width, height):
      page = browser.new_page(viewport={"width": width, "height": height})
      page.on("pageerror", lambda error: errors.append(str(error)))
      page.goto(f"{site}{path}")
      return page, sync_api.expect

    yield open_page
    browser.close()
  assert errors == []


def test_an_opened_item_s_card_folds_to_its_name_and_a_line_and_a_dot_marks_its_news(opened):
  page, expect = opened("components/card/index.html?theme=dark", 390, 844)
  now = page.locator('[data-nds-state="summary"]')
  line = now.locator(".nk-card-summary")
  expect(line).to_have_text("Went red 25 min ago")
  expect(line).to_be_visible()
  # Under the name, not beside it.
  page.wait_for_function("""() => {
    const at = (part) => document.querySelector(`[data-nds-state="summary"] .nk-card-${part}`).getBoundingClientRect();
    return at("summary").top >= at("name").bottom - 1;
  }""")
  now.locator("[data-card-control=toggle]").click()
  expect(line).to_be_hidden()
  # Steps keeps its line on the open card.
  expect(now.locator("..").locator("[data-card=steps] .nk-card-summary")).to_be_visible()

  # News marks only the collapsed card, and opening it takes the dot away, also when it folds again.
  events = page.locator('[data-nds-state="news"]')
  expect(events.get_by_role("img", name="new since you folded it")).to_be_visible()
  expect(events.locator("..").locator(".nk-card-new")).to_have_count(1)
  events.locator("[data-card-control=toggle]").click()
  events.locator("[data-card-control=toggle]").click()
  expect(events.locator(".nk-card-summary")).to_be_visible()
  expect(events.locator(".nk-card-new")).to_have_count(0)


def test_reset_brings_back_the_cards_folded_in_the_screen_s_own_layout(opened):
  page, expect = opened("components/card/index.html?theme=light", 390, 844)
  figure = page.locator("figure").filter(has=page.locator('[data-nds-state="reset"]'))
  toggles = figure.locator("[data-card-control=toggle]")

  def expanded(*states):
    expect(toggles).to_have_count(len(states))
    for at, state in enumerate(states):
      expect(toggles.nth(at)).to_have_attribute("aria-expanded", state)

  expanded("true", "false", "false")
  toggles.nth(1).click()
  toggles.nth(0).click()
  expanded("false", "true", "false")
  figure.locator("[data-arrange=start]").click()
  figure.locator("[data-card=now] [data-card-control=down]").click()
  expect(figure.locator(".nk-card-summary:visible")).to_have_count(0)
  figure.locator("[data-arrange=reset]").click()
  expect(figure.locator(".nk-card-said")).to_have_text("Layout reset: the screen's own order")
  figure.locator("[data-arrange=done]").click()
  expect(figure.locator("[data-card]").first).to_have_attribute("data-card", "now")
  expanded("true", "false", "false")
  # Out of the mode the name is back over its line.
  expect(toggles.nth(1).locator(".nk-card-words > *")).to_have_text(["Steps", "3 of 6 closed · next: step 4"])


# A board of an opened item, Now and Events, with Events folded in the screen's own layout: dots() names the cards with a dot.
BOARD = """async () => {
  const { cardBoard } = await import("/controllers/nereus-portal/static/card.js");
  const box = document.createElement("div");
  document.body.append(box);
  const board = cardBoard(box, { storage: () => null });
  const title = { now: '<span class="nk-card-name">Now</span>', events: '<span class="nk-card-name">Events</span>' };
  const show = (item) => board.draw(() => {
    box.innerHTML = `<div><div class="nk-card-column">${["now", "events"].map((id) => `<section class="nk-card" data-card="${id}" data-card-name="The ${id}">
      <h3 class="nk-card-title">${title[id]}<span class="nk-card-summary">its line</span></h3><div class="nk-card-body">…</div></section>`).join("")}</div></div>`;
  }, { screen: "journey.phone", own: ["now", "events"], folded: ["events"], item });
  const press = (id) => box.querySelector(`[data-card=${id}] [data-card-control=toggle]`).click();
  const dots = () => [...box.querySelectorAll(".nk-card-new")].map((dot) => dot.closest("[data-card]").dataset.card).join();
  const steps = [];
  const see = () => steps.push(dots());
  %s
  box.remove();
  return steps;
}"""


@pytest.mark.parametrize(("does", "seen"), [
  # The layout is one for every item: opened on b, the card is open on a too, so its news was seen when it folds again.
  ('show("a"); board.news("a", ["events"]); show("a"); see(); show("b"); see(); press("events"); show("a"); see(); press("events"); see();', ["events", "", "", ""]),
  # Opened on b and folded there, it was never open on a: the news stays.
  ('show("a"); board.news("a", ["events"]); show("b"); press("events"); press("events"); show("a"); see();', ["events"]),
  # Reset opens Now, folded by the person: its news was seen.
  ('show("a"); press("now"); board.news("a", ["now"]); show("a"); see(); board.arrange("reset"); see(); press("now"); see();', ["now", "", ""]),
  # The arrange mode folds every card and opens none.
  ('show("a"); board.news("a", ["events"]); show("a"); board.arrange("start"); see(); board.arrange("done"); see();', ["", "events"]),
  # News that comes before the first draw waits for the layout it gives: only the folded card is marked.
  ('board.news("a", ["now", "events"]); show("a"); see(); press("now"); see();', ["events", "events"]),
], ids=["opened-on-another-item", "never-open-on-this-one", "reset", "arranging", "before-the-first-draw"])
def test_news_is_marked_until_its_card_was_open_on_that_item(opened, does, seen):
  page, _ = opened("components/card/index.html?theme=light", 390, 844)
  steps = page.evaluate(BOARD % does)
  assert steps == seen


def test_a_title_that_marks_no_name_keeps_its_summary_and_its_dot(opened):
  page, _ = opened("components/card/index.html?theme=light", 390, 844)
  steps = page.evaluate(BOARD % """title.events = "What <b>happened</b>";
  const head = () => steps.push([...box.querySelectorAll("[data-card=events] .nk-card-words > *")].map((node) => node.textContent).join(" / "));
  show("a"); head(); board.news("a", ["events"]); show("a"); see();
  board.arrange("start"); steps.push(box.querySelector("[data-card=events] .nk-card-title").textContent);
  board.arrange("done"); head(); see();""")
  assert steps == ["What happened / its line", "events", "The events", "What happened / its line", "events"]


SHOWS = {
  "waiting": ("h1.title", "#9131"), "red": ("h1.title", "#9141"), "moving": ("h1.title", "#9101"), "quiet": ("h1.title", "#9171"),
  "too-early": (".fc", "Too early to forecast"), "pinned": ('[data-pin][aria-pressed="true"]', ""),
  "folded": ('[data-fold][aria-expanded="false"]', ""), "picker": (".prow[aria-current]", "9101"), "prioritise": ("[data-save]", "Save priority"),
  "journey": (".board [data-card=events] .nk-card-figure", "last event"), "arranging": ('[data-cards="reset"]', "Reset layout"),
}


@pytest.mark.parametrize("size", [(390, 844), (1280, 860)])
def test_the_journeys_page_shows_each_state_the_entry_names_on_the_mockup(opened, size):
  page, expect = opened("screens/journeys/index.html?theme=light", *size)
  expect(page.locator(".nds-head")).to_contain_text("Proposed: awaiting the owner's approval")
  entry = yaml.safe_load((REPO / "nds" / "screens" / "journeys" / "entry.yaml").read_text())
  assert [state.split(":")[0] for state in entry["usage"]["states"]] == list(SHOWS)
  length = page.evaluate("history.length")
  for state, (selector, words) in SHOWS.items():
    section = page.locator(f'[data-nds-state="{state}"]')
    section.scroll_into_view_if_needed()
    expect(section).to_have_attribute("data-ready", "")
    frame = section.locator("iframe").content_frame
    expect(frame.locator(f"{selector}:visible").first).to_be_visible()
    expect(frame.locator(f"{selector}:visible").first).to_contain_text(words)
    expect(frame.locator("html")).to_have_attribute("data-theme", "light")
  # The states are shown with no trace in the page's history.
  page.wait_for_function("(length) => history.length === length", arg=length)
