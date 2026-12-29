"""The words of a state, a tile and a mark keep 4.5:1 on what is behind them (#4597, NDS AC1), in both themes, measured in
headless Chromium on the portal's own kit.css, app.css and themes: a state's word in each tone, on a row, on the chosen row and in
an item's head; a tile's number that warns; and the letters of an agent that is away, in each of the 12 hues, whose square
fades and whose letters do not. A browser without color-mix() reads the row's own text instead. Skips when there is no
browser."""
import importlib.machinery
import importlib.util
import io
import pathlib

import pytest

HERE = pathlib.Path(__file__).resolve().parent
STATIC = HERE.parents[2] / "controllers" / "nereus-portal" / "static"
SHEETS = ("themes/light.css", "themes/dark.css", "kit.css", "app.css")
THEMES = ("light", "dark")
TONES = ("ok", "warn", "error", "neutral")
HUES = range(1, 13)
AA = 4.5
TEXT = {"light": [10, 10, 10], "dark": [245, 245, 245]}


def load(name, path):
  loader = importlib.machinery.SourceFileLoader(name, str(path))
  module = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
  loader.exec_module(module)
  return module


def row(tone, chosen):
  current = ' aria-current="true"' if chosen else ""
  return (f'<button type="button" class="nk-pane-row"{current}><span class="nk-pane-row-tile"></span><span class="nk-pane-row-name">storefront</span>'
          f'<span class="nk-item-state" data-tone="{tone}" data-probe="{"chosen" if chosen else "row"}.{tone}">Pending</span></button>')


BODY = f"""<div class="nk-split" data-panes="two"><div class="nk-pane-list"><div class="nk-pane-rows">
{"".join(row(tone, chosen) for tone in TONES for chosen in (False, True))}
</div></div><div class="nk-pane-item"><h2 class="nk-item-title"><span>storefront</span><span class="nk-item-state" data-tone="warn" data-probe="head.warn">Degraded</span></h2>
<div class="nk-tiles"><div class="nk-tile"><span class="nk-tile-label">Ready</span><b class="nk-tile-value" data-level="warning" data-probe="tile.warning">2/3</b></div></div></div></div>
<section class="nk-card"><span class="nk-state" data-tone="warn" data-probe="state.warn">Pending</span>
<span class="nk-card-summary" data-tone="warn" data-probe="summary.warn">1 waits</span></section>
<style>body {{ display: block; }} .env-wall {{ position: static; }} /* The wall covers its page, and the marks with it. */</style>
<div class="env-wall"><p class="wall-paused" data-probe="wall.paused">Paused</p><p data-tone="warn"><b data-probe="wall.warn">2</b></p></div>
<section class="nk-card nk-fact-card nk-room-list-card"><ul class="nk-room-list">
{"".join(f'<li data-phase="{phase}"><span class="nk-agent-mark" data-hue="{hue}" data-mark="{phase}.{hue}">ph</span></li>' for phase in ("away", "present") for hue in HUES)}
</ul></section>"""

# Each probe's word and what is behind it, as [r, g, b]: the colors as the canvas paints them, one over the other, from the
# page's own background to the element's; the opacity of anything around a word would be missed, so none is allowed.
MEASURE = """() => {
  const canvas = document.createElement("canvas").getContext("2d", { willReadFrequently: true });
  const painted = (colors) => {
    canvas.fillStyle = "#fff";
    canvas.fillRect(0, 0, 1, 1);
    for (const color of colors) { canvas.fillStyle = color; canvas.fillRect(0, 0, 1, 1); }
    return [...canvas.getImageData(0, 0, 1, 1).data].slice(0, 3);
  };
  return Object.fromEntries([...document.querySelectorAll("[data-probe]")].map((node) => {
    const behind = [];
    for (let each = node; each; each = each.parentElement) {
      const css = getComputedStyle(each);
      if (css.opacity !== "1") throw new Error(`${node.dataset.probe} is faded by ${each.className}`);
      behind.unshift(css.backgroundColor);
    }
    const word = getComputedStyle(node).color;
    return [node.dataset.probe, { word: painted([...behind, word]), behind: painted(behind), dot: getComputedStyle(node, "::before").backgroundColor === word,
      around: painted([getComputedStyle(node.parentElement).color]) }];
  }));
}"""


def luminance(color):
  parts = [each / 255 for each in color]
  red, green, blue = (each / 12.92 if each <= 0.04045 else ((each + 0.055) / 1.055) ** 2.4 for each in parts)
  return 0.2126 * red + 0.7152 * green + 0.0722 * blue


def ratio(one, other):
  dark, light = sorted((luminance(one), luminance(other)))
  return (light + 0.05) / (dark + 0.05)


@pytest.fixture
def drawn():
  """Draws the pieces in a theme; with `mix` false the browser knows no color-mix(), as Safari 15.4."""
  pytest.importorskip("playwright")
  from playwright import sync_api
  chromium = load("portal_navigation_browser", HERE / "test_portal_navigation_browser.py").chromium
  with sync_api.sync_playwright() as playwright:
    browser = chromium(playwright)

    def draw(theme, mix=True):
      css = "\n".join((STATIC / each).read_text() for each in SHEETS)
      if not mix:
        css = css.replace("color-mix(", "no-color-mix(")
      page = browser.new_page(viewport={"width": 1280, "height": 3000})
      page.set_content(f'<!DOCTYPE html><html lang="en" data-theme-shown="{theme}"><head><title>Words</title><style>{css}</style></head><body>{BODY}</body></html>')
      return page

    yield draw
    browser.close()


@pytest.mark.parametrize("theme", THEMES)
def test_every_state_s_word_and_a_tile_s_number_that_warns_are_read_on_what_is_behind_them(drawn, theme):
  seen = drawn(theme).evaluate(MEASURE)
  assert len(seen) == 2 * len(TONES) + 6
  low = {name: round(ratio(each["word"], each["behind"]), 2) for name, each in seen.items() if ratio(each["word"], each["behind"]) < AA}
  assert low == {}


@pytest.mark.parametrize("theme", THEMES)
def test_the_word_on_the_chosen_row_keeps_three_quarters_of_its_tone_and_its_dot_follows(drawn, theme):
  page = drawn(theme)
  seen = page.evaluate(MEASURE)
  tones = page.evaluate("""() => Object.fromEntries(Object.entries({ ok: "--nereus-success-text", warn: "--nereus-warning-text", error: "--nereus-error", neutral: "--nereus-on-surface-variant" })
    .map(([tone, token]) => { const probe = document.body.appendChild(document.createElement("i")); probe.style.color = `var(${token})`; return [tone, getComputedStyle(probe).color.match(/\\d+/g).map(Number)]; }))""")
  for tone in TONES:
    chosen = seen[f"chosen.{tone}"]
    mixed = [0.75 * own + 0.25 * text for own, text in zip(tones[tone], chosen["around"])]
    assert all(abs(a - b) <= 1 for a, b in zip(chosen["word"], mixed)), (tone, chosen["word"], mixed)
    assert chosen["dot"], tone


@pytest.mark.parametrize("theme", THEMES)
def test_a_browser_without_color_mix_reads_the_chosen_row_s_own_text(drawn, theme):
  seen = drawn(theme, mix=False).evaluate(MEASURE)
  for tone in TONES:
    chosen = seen[f"chosen.{tone}"]
    assert chosen["word"] == chosen["around"], tone
    assert ratio(chosen["word"], chosen["behind"]) >= AA, tone


def squares(page):
  """Each mark's letters, as declared, and its square, as painted: a pixel at the middle of its left edge, where no letter is."""
  from PIL import Image
  shot = Image.open(io.BytesIO(page.screenshot())).convert("RGB")
  marks = page.evaluate("""() => [...document.querySelectorAll("[data-mark]")].map((node) => { const box = node.getBoundingClientRect(), css = getComputedStyle(node);
    return { name: node.dataset.mark, at: [Math.round(box.left + 3), Math.round(box.top + box.height / 2)], out: [Math.round(box.right + 6), Math.round(box.top + box.height / 2)],
      letters: css.color.match(/[\\d.]+/g).map(Number), opacity: css.opacity }; })""")
  seen = {each["name"]: {**each, "square": shot.getpixel(tuple(each["at"])), "card": shot.getpixel(tuple(each["out"]))} for each in marks}
  assert [hue for hue in HUES if seen[f"present.{hue}"]["square"] == seen[f"present.{hue}"]["card"]] == [], "a mark is not in the picture"
  return seen


@pytest.mark.parametrize("theme", THEMES)
def test_an_away_agent_s_square_fades_and_its_letters_do_not(drawn, theme):
  seen = squares(drawn(theme))
  for hue in HUES:
    away, present = seen[f"away.{hue}"], seen[f"present.{hue}"]
    # A strong hue (the even ones, #4703) has letters made for a strong square: over the faded one they are the text's.
    letters = TEXT[theme] if hue % 2 == 0 else present["letters"]
    assert (away["opacity"], away["letters"]) == ("1", letters), hue
    faded = [0.45 * own + 0.55 * card for own, card in zip(present["square"], present["card"])]
    assert all(abs(a - b) <= 2 for a, b in zip(away["square"], faded)), (hue, away["square"], faded)
    assert ratio(away["letters"], away["square"]) >= AA, hue


@pytest.mark.parametrize("theme", THEMES)
def test_an_away_agent_s_letters_are_read_without_color_mix(drawn, theme):
  seen = squares(drawn(theme, mix=False))
  assert [hue for hue in HUES if seen[f"away.{hue}"]["opacity"] != "1" or ratio(seen[f"away.{hue}"]["letters"], seen[f"away.{hue}"]["square"]) < AA] == []
