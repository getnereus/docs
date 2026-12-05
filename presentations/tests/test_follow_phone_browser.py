"""The follow page on a phone (#2770): no control covers the slide and the page uses the whole width, in English and
Portuguese at 340, 390 and 412 px, in headless Chromium.

- The pace thermometer (#1723) has a row of its own above the engine's bottom bar, and the stage ends above it: the buttons'
  box never overlaps the slide's source line or its content box; with the thermometer off the stage has its old height back.
- The page's main box takes the viewport's width while the questions are open: the old `body.questions` class took the
  `.questions` mark's rules (a fixed box, left 50%, shrunk to half the screen), so the slide and the sheets were drawn in a
  narrow column and a sheet's text broke one letter per line.
- The rating sheet is opaque and as wide as the screen, shows its comment's whole placeholder, and after Send its confirmation
  reads on whole lines inside it, with nothing of the sheet left floating; the talk's clock is whole, inside the screen.

The server is test_pace_browser's stand with a deck whose first slide has a source line (every name invented); a failure
keeps a screenshot (NEREUS_SHOTS when set, else under tmp_path). Skips with no browser."""
import datetime
import json
import os
import pathlib
import subprocess
import sys

import pytest
from test_drive_browser import LANGS, chromium
from test_feedback_browser import SENT
from test_follow_browser import CODE, HERE, ro
from test_pace_browser import Pacing
from test_questions_browser import FOLLOW, follower

PHONES = (340, 390, 412)
OUTLINE = """deck:
  name: phone
  title: "Phone deck"
  subtitle: "A deck for a phone"
  pt:
    title: "Deck do celular"
    subtitle: "Um deck para um celular"
acts:
  - name: phone
    title: "Phone"
    pt:
      title: "Celular"
slides:
  - name: sourced
    act: phone
    topic: "A slide with a source"
    message: "The source line sits at the bottom of the slide"
    animations: none
    screen:
      - "**One:** the first line"
      - "**Two:** the second line"
    source: "Randell, Fifty Years of Software Engineering (2018)"
    pt:
      topic: "Um slide com fonte"
      message: "A linha da fonte fica no fim do slide"
      screen:
        - "**Um:** a primeira linha"
        - "**Dois:** a segunda linha"
      source: "Randell, Fifty Years of Software Engineering (2018)"
  - name: closing
    act: phone
    topic: "Closing"
    message: "Thank you"
    animations: none
    pt:
      topic: "Encerramento"
      message: "Obrigado"
"""
# The boxes the thermometer must not cover: the source line, the slide's content box (its box less its padding) and the bar.
THERMOMETER = """() => {
  const box = (node) => { const r = node.getBoundingClientRect(); return { left: r.left, right: r.right, top: r.top, bottom: r.bottom }; };
  const slide = document.querySelector('.slide.on');
  const pad = parseFloat(getComputedStyle(slide).paddingBottom);
  const content = box(slide);
  content.bottom -= pad;
  const buttons = [...document.querySelectorAll('#thermometer button')].map(box);
  const row = document.querySelector('#thermometer').getBoundingClientRect();
  return { width: innerWidth, thermometer: box(document.querySelector('#thermometer')), buttons, row: row.height > 0,
           source: box([...slide.querySelectorAll('.src')].find((node) => node.getClientRects().length > 0)), content, bar: box(document.querySelector('nav.bar')), pad,
           body: box(document.body), scroll: document.documentElement.scrollWidth };
}"""
PAD = "() => parseFloat(getComputedStyle(document.querySelector('.slide.on')).paddingBottom)"
SHEET = """() => {
  const box = (node) => { const r = node.getBoundingClientRect(); return { left: r.left, right: r.right, top: r.top, bottom: r.bottom, width: r.width, height: r.height }; };
  const sheet = document.querySelector('#rate');
  const area = document.querySelector('#rate-text');
  const placeholder = area.placeholder;
  const typed = area.value;
  area.value = placeholder;
  const fits = area.scrollHeight <= area.clientHeight + 1;
  area.value = typed;
  const inside = [...sheet.children].filter((node) => node.getClientRects().length > 0).map((node) => ({ id: node.id || node.className, ...box(node) }));
  const clocks = [...document.querySelectorAll('#questions, .clock')].filter((node) => node.getClientRects().length > 0).map((node) => (
    { id: node.id || node.className, ...box(node), cut: node.scrollWidth > node.clientWidth + 1 }));
  const color = getComputedStyle(sheet).backgroundColor.match(/[\\d.]+/g).map(Number);
  return { width: innerWidth, height: innerHeight, scroll: document.documentElement.scrollWidth, body: box(document.body), sheet: box(sheet),
           alpha: color.length > 3 ? color[3] : 1, fits, placeholder, status: box(document.querySelector('#rate-status')), inside, clocks };
}"""


def keep(page, tmp_path, name):
  folder = pathlib.Path(os.environ.get("NEREUS_SHOTS") or tmp_path)
  folder.mkdir(parents=True, exist_ok=True)
  path = folder / f"{name}.png"
  page.screenshot(path=str(path))
  return path


class Phone(Pacing):
  """Pacing's stand with the sourced deck, a talk's clock in the stream and the rating's route."""

  def __init__(self, directory):
    super().__init__(directory)
    outline = pathlib.Path(directory) / "phone.yaml"
    outline.write_text(OUTLINE)
    subprocess.run([sys.executable, str(HERE / "render-outline"), str(outline), "--split", "--output", str(pathlib.Path(directory) / "phone.html")],
                   check=True, capture_output=True)
    self.deck = (pathlib.Path(directory) / "phone.html").read_bytes()
    self.engine = True
    self.slides = [{"name": f"s{n}", "title": f"Slide {n + 1}", "message": ""} for n in range(ro.deck_steps(self.deck.decode()))]

  def state(self):
    now = datetime.datetime.now(datetime.timezone.utc)
    return {**super().state(), "talk": 3600, "questions": 600, "started": (now - datetime.timedelta(minutes=2)).isoformat()}

  def posted(self, path, body):
    if path == f"{FOLLOW}/feedback":
      return 201, "application/json", json.dumps({"result": "created", "at": "2026-12-01T17:32:00Z"}).encode(), False
    return super().posted(path, body)


@pytest.mark.parametrize("lang", LANGS)
@pytest.mark.parametrize("width", PHONES)
def test_the_thermometer_has_a_row_above_the_bar_and_never_covers_the_slide(tmp_path, lang, width):
  sync_api = pytest.importorskip("playwright.sync_api")
  stand = Phone(tmp_path)
  try:
    with sync_api.sync_playwright() as playwright:
      browser = chromium(playwright)
      page, errors = follower(browser, playwright, lang, width)
      page.goto(f"{stand.url}/p/{CODE}", wait_until="load")
      page.locator(".slide.on .src:visible").wait_for(state="visible", timeout=5000)
      off = page.evaluate(PAD)
      stand.thermometer = True
      page.locator("#thermometer").wait_for(state="visible", timeout=5000)
      found = page.evaluate(THERMOMETER)
      wrong = []
      if found["source"]["bottom"] > found["thermometer"]["top"]:
        wrong.append(f"the buttons cover the source line ({found['source']['bottom']:.0f} px against {found['thermometer']['top']:.0f})")
      if found["content"]["bottom"] > found["thermometer"]["top"]:
        wrong.append(f"the buttons cover the slide's content box ({found['content']['bottom']:.0f} px against {found['thermometer']['top']:.0f})")
      if found["thermometer"]["bottom"] > found["bar"]["top"] + 0.5:
        wrong.append(f"the buttons cover the bar ({found['thermometer']['bottom']:.0f} px against {found['bar']['top']:.0f})")
      if abs(found["body"]["right"] - found["body"]["left"] - found["width"]) > 0.5 or found["scroll"] > found["width"]:
        wrong.append(f"the page's main box is {found['body']['right'] - found['body']['left']:.0f} px of {found['width']}")
      if found["pad"] <= off:
        wrong.append("the stage keeps its height while the buttons show")
      if width == 390:
        keep(page, tmp_path, f"2770-thermometer-{lang}")
      if wrong:
        pytest.fail(f"language {lang}, width {width} px: " + "; ".join(wrong) + f" (screenshot {keep(page, tmp_path, f'thermometer-{lang}-{width}')})")
      stand.thermometer = False
      page.locator("#thermometer").wait_for(state="hidden", timeout=5000)
      assert page.evaluate(PAD) == off, "the stage takes its height back"
      assert errors == [] and page.evaluate("window.__csp") == []
      browser.close()
  finally:
    stand.close()


@pytest.mark.parametrize("lang", LANGS)
@pytest.mark.parametrize("width", PHONES)
def test_the_rating_sheet_is_opaque_and_whole_and_the_page_uses_the_full_width(tmp_path, lang, width):
  sync_api = pytest.importorskip("playwright.sync_api")
  stand = Phone(tmp_path)
  stand.step = len(stand.slides) - 1
  stand.turns = {"questions_open": "2026-12-01T17:30:00Z", "rating_open": "2026-12-01T17:31:00Z"}
  try:
    with sync_api.sync_playwright() as playwright:
      browser = chromium(playwright)
      page, errors = follower(browser, playwright, lang, width)
      page.goto(f"{stand.url}/p/{CODE}", wait_until="load")
      page.locator("#rate").wait_for(state="visible", timeout=5000)
      page.locator("#questions").wait_for(state="visible", timeout=5000)
      for phase in ("before", "after"):
        if phase == "after":
          page.click("#rate-4")
          page.click("#rate-send")
          page.wait_for_function(SENT, timeout=5000)
        found = page.evaluate(SHEET)
        wrong = []
        if abs(found["body"]["width"] - found["width"]) > 0.5 or found["scroll"] > found["width"]:
          wrong.append(f"the page's main box is {found['body']['width']:.0f} px of {found['width']}")
        if found["alpha"] != 1:
          wrong.append(f"the sheet is translucent (alpha {found['alpha']})")
        if found["sheet"]["left"] > 0.5 or found["sheet"]["right"] < found["width"] - 0.5:
          wrong.append(f"the sheet is {found['sheet']['width']:.0f} px of {found['width']}")
        if not found["fits"]:
          wrong.append(f"the comment's placeholder {found['placeholder']!r} is cut")
        if phase == "after" and found["status"]["width"] <= 200:
          wrong.append(f"the confirmation is {found['status']['width']:.0f} px wide")
        for part in found["inside"]:
          if part["left"] < found["sheet"]["left"] - 0.5 or part["right"] > found["sheet"]["right"] + 0.5 or \
             part["top"] < found["sheet"]["top"] - 0.5 or part["bottom"] > found["sheet"]["bottom"] + 0.5:
            wrong.append(f"{part['id']} floats outside the sheet")
        for clock in found["clocks"]:
          if clock["left"] < 0 or clock["top"] < 0 or clock["right"] > found["width"] + 0.5 or clock["bottom"] > found["height"] or clock["cut"]:
            wrong.append(f"the clock {clock['id']} is cut or outside the screen ({clock['left']:.0f},{clock['top']:.0f} to {clock['right']:.0f},{clock['bottom']:.0f})")
        if width == 390:
          keep(page, tmp_path, f"2770-rating-{phase}-{lang}")
        if wrong:
          pytest.fail(f"language {lang}, width {width} px, {phase} Send: " + "; ".join(wrong) + f" (screenshot {keep(page, tmp_path, f'rating-{phase}-{lang}-{width}')})")
      assert errors == [] and page.evaluate("window.__csp") == []
      browser.close()
  finally:
    stand.close()
