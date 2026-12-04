"""Every row of controls a person uses from a phone fits, in English and Portuguese, at 340, 360, 390 and 412 px (#1834,
docs/agent/decks.md, "Screens on a phone", rule 2). One matrix of screen x language x width, and a failure names all three
and the control, and keeps a screenshot (in NEREUS_SHOTS when set, else next to pytest's output under tmp_path).

The screens and where each is measured, with this file's helpers reused and nothing duplicated:
- the deck engine's bottom bar, the fullest it gets (End, the room's turn, the clock with its pace mark, the pace gauge):
  here, at the four widths (test_gauge_browser.py measures the gauge's own line at 340 and 412 px);
- the drive screen (the Sessions list, the buttons' screen and the stage's app bar, in the portal's shadow root, over the
  words of drive.js): test_drive_browser.py, on a stand-in for the portal and the API with a scripted Session, no cluster;
- the Decks tab: test_decks_m3_browser.py; the Staff screen: test_staff_browser.py.
The last test fails when one of those files stops covering the four widths, so the matrix cannot shrink unseen. Skips with
no browser."""
import os
import pathlib

import pytest

import test_decks_m3_browser
import test_drive_browser
import test_staff_browser
from test_drive_browser import LANGS, chromium
from test_gauge_browser import CLOCKS, LABEL, clock
from test_follow_browser import LISTENER
from test_portal_mode import portal, serve
from test_steps import GOTO, RECORD, render

WIDTHS = (340, 360, 390, 412)
# Every visible control of the bar, and what each shows as text, measured in the page.
BAR = """() => {
  const width = document.documentElement.clientWidth;
  const bar = document.querySelector('nav.bar').getBoundingClientRect();
  const label = (node) => node.id || node.className || node.tagName.toLowerCase();
  const boxes = [...document.querySelectorAll('nav.bar button, nav.bar #clock > *')].filter((node) => node.getClientRects().length > 0).map((node) => {
    const r = node.getBoundingClientRect();
    // The text's own width against the control's box (a button's ::after hit area widens its scrollWidth, so that is no measure).
    const range = document.createRange();
    range.selectNodeContents(node);
    const text = range.getBoundingClientRect().width;
    const cut = node.scrollWidth > node.clientWidth + 1 && getComputedStyle(node).overflow !== 'visible' || text > node.clientWidth + 1;
    return { control: label(node), left: r.left, right: r.right, cut };
  });
  return { width, scroll: document.documentElement.scrollWidth, bar: { left: bar.left, right: bar.right }, boxes };
}"""


def problems(found):
  """What is wrong with a measured bar, one line per control; empty when it fits."""
  wrong = []
  if found["scroll"] > found["width"]:
    wrong.append(f"horizontal scroll: {found['scroll']} px of content in {found['width']} px")
  for box in found["boxes"]:
    if box["left"] < found["bar"]["left"] - 0.5 or box["right"] > found["bar"]["right"] + 0.5:
      wrong.append(f"{box['control']} runs past the bar ({box['left']:.0f} to {box['right']:.0f} px, bar {found['bar']['left']:.0f} to {found['bar']['right']:.0f})")
    if box["cut"]:
      wrong.append(f"{box['control']} cuts its text")
  return wrong


def keep(page, tmp_path, name):
  folder = pathlib.Path(os.environ.get("NEREUS_SHOTS") or tmp_path)
  folder.mkdir(parents=True, exist_ok=True)
  path = folder / f"{name}.png"
  page.screenshot(path=str(path))
  return path


@pytest.mark.parametrize("lang", LANGS)
@pytest.mark.parametrize("width", WIDTHS)
def test_the_deck_engine_s_bottom_bar_fits_in_both_languages_at_every_phone_width(tmp_path, lang, width):
  sync_api = pytest.importorskip("playwright.sync_api")
  total = render(tmp_path, "storytelling", mode="drive")
  server = serve(tmp_path, portal.csp("https://auth.example.com"))
  try:
    with sync_api.sync_playwright() as playwright:
      browser = chromium(playwright)
      page = browser.new_page(viewport={"width": width, "height": 800})
      page.add_init_script(f"try {{ localStorage.setItem('deck.motion', 'off'); localStorage.setItem('deck.lang', '{lang}'); }} catch (e) {{}}" + RECORD + LISTENER)
      page.goto(f"http://127.0.0.1:{server.server_address[1]}/storytelling.html", wait_until="load")
      # The last step, End and the room's turn on offer, the pace mark and the gauge showing: the fullest the bar gets.
      assert page.evaluate(GOTO, total - 1) == total - 1
      page.evaluate("""() => {
        document.dispatchEvent(new CustomEvent('nereus-ending', {detail: {show: true, label: 'End'}}));
        document.dispatchEvent(new CustomEvent('nereus-turn', {detail: {show: true, label: 'Rate', part: 'rating'}}));
      }""")
      for short in CLOCKS[lang]:
        clock(page, short, {"show": True, "slow": 10, "fast": 12, "text": "▲ 12  ▼ 10", "label": LABEL[lang]})
        wrong = problems(page.evaluate(BAR))
        if wrong:
          shot = keep(page, tmp_path, f"deck-bar-{lang}-{width}")
          pytest.fail(f"the deck engine's bottom bar, language {lang}, width {width} px, clock {short!r}: " + "; ".join(wrong) + f" (screenshot {shot})")
      browser.close()
  finally:
    server.shutdown()


def marks(test, name):
  return sorted({value for mark in test.pytestmark if mark.name == "parametrize" and mark.args[0] == name for value in mark.args[1]})


def test_the_other_screens_keep_measuring_the_four_widths_in_both_languages():
  assert tuple(test_drive_browser.WIDTHS) == WIDTHS and tuple(test_drive_browser.LANGS) == ("en", "pt"), "the drive screen's test measures fewer phones"
  for module, name in ((test_decks_m3_browser, "the Decks tab"), (test_staff_browser, "the Staff screen")):
    test = module.test_no_control_runs_past_the_screen_in_either_language
    assert marks(test, "width") == sorted(WIDTHS) and marks(test, "locale") == ["en-US", "pt-BR"], f"{name}'s test measures fewer phones or languages"
