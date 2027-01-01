"""The border of a text field (kit.css's .nk-field-input, #4871): its four sides are as thick as each other at any zoom of the browser, at
rest, with the focus and when refused. Measured on the pixels, in a sheet's body, which cuts what a field draws beyond its left and right
edges: the ring of the focus lost half of its sides there, and none of its top."""

import importlib.util
import io
import pathlib

import pytest

HERE = pathlib.Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("field_borders_browser", HERE / "test_import_browser.py")
browsers = importlib.util.module_from_spec(spec)
spec.loader.exec_module(browsers)
KIT = HERE.parents[2] / "controllers" / "nereus-portal" / "static" / "kit.css"
# Black lines on white, and nothing else drawn: what is measured is the lines alone. The body starts between two pixels.
PAGE = """<!DOCTYPE html><style>%s</style><style>
body { margin: 0; background: #fff; }
* { --nk-outline: #000 !important; --nk-primary: #000 !important; --nk-error: #000 !important; --nk-container-lowest: #fff !important; caret-color: #fff; }
.nk-sheet-body { position: absolute; top: 20.3px; left: 20.4px; width: 301.7px; height: 200px; }
.nk-field { margin-top: 9px; }
</style><div class="nk-sheet-body"><label class="nk-field"><input class="nk-field-input"></label></div>"""
ZOOMS = (0.67, 0.75, 0.8, 0.9, 1, 1.1, 1.25, 1.33, 1.5, 1.75, 2)
STATES = ("rest", "focus", "refused", "refused with the focus")
# CSS's zoom lays a page out as the browser's own does; a device's scale factor emulated by the driver only stretches it.
STATE = """([zoom, focus, refused]) => { document.documentElement.style.zoom = zoom;
  const field = document.querySelector(".nk-field"), input = field.querySelector("input");
  field.toggleAttribute("data-invalid", refused); focus ? input.focus() : input.blur();
  const { x, y, width, height } = input.getBoundingClientRect(); return [x + width * 0.7, y + height / 2].map(Math.round); }"""


def sides(page, at):
  """Each side's line across its middle, from out to in: how dark each pixel is."""
  from PIL import Image
  image = Image.open(io.BytesIO(page.screenshot())).convert("L")
  pixels, (wide, high), (x, y) = image.load(), image.size, at
  across, down = [255 - pixels[each, y] for each in range(wide)], [255 - pixels[x, each] for each in range(high)]
  lines = {"left": across[:x], "right": across[:x:-1], "top": down[:y], "bottom": down[:y:-1]}
  return {side: [dark for dark in line if dark] for side, line in lines.items()}


@pytest.fixture(scope="module")
def page():
  pytest.importorskip("playwright")
  from playwright import sync_api
  with sync_api.sync_playwright() as playwright:
    browser = browsers.chromium(playwright)
    page = browser.new_page(viewport={"width": 800, "height": 500})
    page.set_content(PAGE % KIT.read_text())
    yield page
    browser.close()


@pytest.mark.parametrize("state", STATES)
@pytest.mark.parametrize("zoom", ZOOMS)
def test_the_four_borders_of_a_field_are_as_thick_at_any_zoom(page, zoom, state):
  lines = sides(page, page.evaluate(STATE, [zoom, "focus" in state, "refused" in state]))
  assert all(lines.values()), lines
  assert len({str(line) for line in lines.values()}) == 1, lines


def test_the_focus_is_seen_on_a_refused_field(page):
  """Its ring is inside the red border, never in its place."""
  found = [sides(page, page.evaluate(STATE, [1, focus, True]))["left"] for focus in (False, True)]
  assert len(found[1]) > len(found[0])
