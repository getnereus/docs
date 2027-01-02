"""#4904: choosing a period shows the change. The kit's segmented choice slides its fill from the option pressed before to the
one touched, takes a finger's height on a phone, and a chart moves its line to the new values without being emptied."""

import json
import re

import pytest

import test_portal_navigation_browser as navigation
from test_portal_navigation_browser import portal_page  # noqa: F401 (the fixture)
from test_portal_settings_browser import APPROVALS, NOTIFICATIONS, settings

SIZES = [(360, 680), (390, 844), (1280, 800)]
PATH = "**/v1/status/release/flux?range="

# The slide running now, held at a moment of it; null with none.
SLIDE = """(at) => {
  const found = document.getAnimations().find((each) => each.animationName === "nk-segment-slide");
  if (!found) return null;
  found.pause();
  found.currentTime = at;
  const button = found.effect.target;
  const fill = getComputedStyle(button, "::before");
  const moved = fill.transform === "none" ? new DOMMatrix() : new DOMMatrix(fill.transform);
  return { left: button.offsetLeft + parseFloat(fill.left) + moved.e, width: parseFloat(fill.width), height: parseFloat(fill.height),
           radius: fill.borderRadius, scale: [moved.a, moved.d], fill: fill.backgroundColor, duration: found.effect.getTiming().duration,
           moves: [...new Set(found.effect.getKeyframes().flatMap(Object.keys))].filter((key) => !["offset", "computedOffset", "easing", "composite"].includes(key)) };
}"""

# A click and the frame after it, in one turn of the page, with the slide held at its start: it is 200 ms, and a round trip
# to Python on a loaded machine would lose it.
PRESS = """async (button) => {
  button.click();
  await new Promise((resolve) => requestAnimationFrame(resolve));
  document.getAnimations().filter((each) => each.animationName === "nk-segment-slide").forEach((each) => each.pause());
}"""


def box(button):
  return button.evaluate("(b) => ({ left: b.offsetLeft, width: b.offsetWidth })")


def nereid(portal_page, width=390, height=844, scheme="light", locale="en-US", **more):
  opened, expect = portal_page
  page = navigation.detail(opened([], width=width, height=height, scheme=scheme, locale=locale, status=(200, navigation.SIGNALLED),
                                  detail=navigation.FLUX, start=f"{navigation.ROUTE}/1h", **more))
  expect(page.locator("#detail-body")).to_be_visible()
  # The skeleton shows the body too, and takes no press: wait for the first answer.
  expect(page.locator("#nereid")).not_to_have_attribute("data-loading", "")
  expect(page.locator("#nereid")).to_have_attribute("aria-busy", "false")
  return page, expect


def answer(value):
  """The Nereid's answer with series of another shape and size."""
  points = navigation.series(value, points=90, step=720)
  signals = {**navigation.DETAIL["signals"], "rate": value, "series": {key: points for key in navigation.DETAIL["signals"]["series"]}}
  return json.dumps({**navigation.DETAIL, "range": "24h", "signals": signals})


def held(page, wanted):
  """Holds the answer of one range until the test gives it."""
  routes = []
  page.route(PATH + wanted, lambda route: routes.append(route))
  return routes


def wait_for(page, done):
  for _ in range(60):
    if done():
      return
    page.wait_for_timeout(50)
  raise AssertionError("never happened")


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("width,height", SIZES)
def test_the_fill_slides_from_the_period_before_to_the_one_touched(portal_page, width, height, scheme):
  page, expect = nereid(portal_page, width, height, scheme)
  old, new = page.locator('#nereid [data-range="1h"]'), page.locator('#nereid [data-range="7d"]')
  was, now = box(old), box(new)
  new.evaluate(PRESS)
  expect(new).to_have_attribute("aria-pressed", "true")
  start = page.evaluate(SLIDE, 0)
  assert start is not None, "no fill slides"
  assert start["duration"] == 200 and start["fill"] != "rgba(0, 0, 0, 0)"
  assert abs(start["left"] - was["left"]) <= 1 and abs(start["width"] - was["width"]) <= 1, (start, was)
  middle = page.evaluate(SLIDE, 60)
  assert was["left"] + 1 < middle["left"] < now["left"] - 1, (was, middle, now)
  navigation.shot(page, f"slide-{width}-{scheme}")
  end = page.evaluate(SLIDE, 199.9)
  assert abs(end["left"] - now["left"]) <= 1 and abs(end["width"] - now["width"]) <= 1, (end, now)


@pytest.mark.parametrize("wanted", ["1h", "24h", "7d"])
def test_the_fill_is_one_capsule_from_the_start_to_the_end(portal_page, wanted):
  """#4935: only transform moves, so the compositor draws the slide while the charts redraw, and nothing deforms it."""
  page, expect = nereid(portal_page, 360, 800, touch=True)
  page.locator('#nereid [data-range="5m"]').evaluate(PRESS)
  expect(page.locator('#nereid [data-range="5m"]')).to_have_attribute("aria-pressed", "true")
  page.evaluate("document.getAnimations().filter((each) => each.animationName === 'nk-segment-slide').forEach((each) => each.finish())")
  expect(page.locator("#nereid [data-slide]")).to_have_count(0)
  new = page.locator(f'#nereid [data-range="{wanted}"]')
  new.evaluate(PRESS)
  shapes = [page.evaluate(SLIDE, at) for at in (0, 60, 199.9)]
  assert all(shapes), "no fill slides"
  assert {key for shape in shapes for key in shape["moves"]} == {"transform"}, shapes
  assert len({json.dumps([shape[key] for key in ("width", "height", "radius", "scale")]) for shape in shapes}) == 1, shapes
  assert shapes[0]["scale"] == [1, 1] and shapes[0]["height"] == 44
  # A capsule, as its frame, not a circle; and the same box as the option's own background, which takes its place at rest.
  assert shapes[0]["width"] >= 1.3 * shapes[0]["height"] and float(shapes[0]["radius"].removesuffix("px")) >= 22, shapes[0]
  assert abs(shapes[0]["width"] - box(new)["width"]) < 0.51


def test_a_touch_paints_no_rectangle_over_the_option(portal_page):
  """#4935: a phone's browser paints its own highlight, a blue rectangle, over what a finger touched."""
  page, expect = nereid(portal_page, 360, 800, touch=True)
  expect(page.locator('#nereid [data-range="7d"]')).to_have_css("-webkit-tap-highlight-color", "rgba(0, 0, 0, 0)")


# From before the portal's first script: every slide of a choice and every line whose shape is rewritten in place (a move; a
# draw replaces the card, which writes no attribute of one on the page).
MOVES = """window.__moves = [];
new MutationObserver((changes) => changes.forEach(({ target, attributeName }) => {
  if (attributeName === "data-slide" || target.closest("#detail-plots")) window.__moves.push(attributeName);
})).observe(document, { subtree: true, attributes: true, attributeFilter: ["data-slide", "d"] });"""


@pytest.mark.parametrize("width,height", SIZES)
def test_the_first_draw_moves_nothing(portal_page, width, height):
  page, expect = nereid(portal_page, width, height, script=MOVES)
  expect(page.locator("#nereid")).to_have_attribute("aria-busy", "false")
  page.wait_for_timeout(800)
  moves = page.evaluate("window.__moves")
  assert moves == []


def test_a_refresh_of_the_same_period_moves_no_line(portal_page):
  page, expect = nereid(portal_page, clock=True, script=MOVES)
  expect(page.locator("#nereid")).to_have_attribute("aria-busy", "false")
  page.stand.details["release/flux"] = (200, json.loads(answer(0.9)))
  page.clock.run_for(31_000)
  expect(page.locator("#detail-plots .detail-value").first).to_contain_text("0.9")
  page.clock.run_for(1_000)
  moves = page.evaluate("window.__moves")
  assert moves == []


def test_a_second_press_starts_where_the_fill_is(portal_page):
  page, expect = nereid(portal_page)
  page.locator('#nereid [data-range="7d"]').evaluate(PRESS)
  held_at = page.evaluate(SLIDE, 30)
  page.locator('#nereid [data-range="1h"]').evaluate(PRESS)
  start = page.evaluate(SLIDE, 0)
  assert abs(start["left"] - held_at["left"]) <= 1 and abs(start["width"] - held_at["width"]) <= 1, (start, held_at)


def test_the_slide_is_taken_off_when_it_ends(portal_page):
  """By its own end, never by a clock: on a busy phone the slide starts late, and a timer would cut it (#4935)."""
  page, expect = nereid(portal_page)
  page.locator('#nereid [data-range="7d"]').evaluate(PRESS)
  page.wait_for_timeout(500)
  sliding = page.evaluate(SLIDE, 100)
  assert sliding is not None, "the slide was cut before its end"
  page.evaluate("document.getAnimations().filter((each) => each.animationName === 'nk-segment-slide').forEach((each) => each.finish())")
  expect(page.locator("#nereid [data-slide]")).to_have_count(0)


def test_a_slide_cut_short_leaves_nothing_behind(portal_page):
  """A choice hidden while its fill slides does not slide again when it shows (#4935)."""
  page, expect = nereid(portal_page)
  page.locator('#nereid [data-range="7d"]').evaluate(PRESS)
  expect(page.locator("#nereid [data-slide]")).to_have_count(1)
  page.evaluate("document.querySelector('#nereid .nk-segmented').style.display = 'none'")
  expect(page.locator("#nereid [data-slide]")).to_have_count(0)
  page.evaluate("document.querySelector('#nereid .nk-segmented').style.display = ''")
  running = page.evaluate(SLIDE, 0)
  assert running is None


# What passes its place in each choice on screen: an option its frame, a word its option, a frame the window.
PAST = """() => [...document.querySelectorAll(".nk-segmented")].filter((group) => group.getClientRects().length).flatMap((group) => {
  const frame = group.getBoundingClientRect();
  return [...group.children].flatMap((option) => {
    const words = document.createRange();
    words.selectNodeContents(option);
    const [word, box] = [words.getBoundingClientRect(), option.getBoundingClientRect()];
    const past = [box.right - frame.right, frame.left - box.left, word.right - box.right, box.left - word.left, frame.right - innerWidth];
    return past.some((each) => each > 0.5) ? [[option.textContent, past.map(Math.round)]] : [];
  });
})"""


@pytest.mark.parametrize("width", [360, 1280, 1920])
def test_no_option_of_the_wall_s_settings_passes_its_frame(portal_page, width):
  """#4935: its Items choice has seven options, under a finger too."""
  opened, expect = portal_page
  page = navigation.home(opened([], width=width, height=1080, touch=True, api=navigation.with_tenancy()))
  page.evaluate("location.hash = '#/wall/environments'")
  page.locator("#wall-settings").click()
  expect(page.locator("#wall-items button")).to_have_count(7)
  expect(page.locator("#wall-items button").last).to_be_visible()
  past = page.evaluate(PAST)
  assert past == []


@pytest.mark.parametrize("width", [320, 360])
@pytest.mark.parametrize("locale", ["pt-BR", "en-US"])
def test_no_word_of_preferences_passes_its_option(portal_page, width, locale):
  """#4935: in Portuguese "Automático" is twice as wide as the other themes."""
  opened, expect = portal_page
  page = opened([NOTIFICATIONS, APPROVALS], width=width, height=800, locale=locale, touch=True)
  page.evaluate("location.hash = '#/profile/preferences'")
  expect(page.locator("#profile .nk-segmented").first).to_be_visible()
  past = page.evaluate(PAST)
  assert past == []


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_an_option_answers_the_finger_before_it_is_released(portal_page, scheme):
  """#4935: its word takes the chosen one's ink, with no shape of its own beside the fill."""
  page, expect = nereid(portal_page, 360, 800, scheme)
  ink = page.locator('#nereid [data-range="1h"]').evaluate("(b) => getComputedStyle(b).color")
  new = page.locator('#nereid [data-range="7d"]')
  expect(new).not_to_have_css("color", ink)
  new.hover()
  page.mouse.down()
  expect(new).to_have_css("color", ink)
  expect(new).to_have_css("background-color", "rgba(0, 0, 0, 0)")
  page.mouse.up()
  expect(new).to_have_attribute("aria-pressed", "true")


def test_a_period_whose_answer_fails_is_said_and_the_retry_draws_it_whole(portal_page):
  page, expect = nereid(portal_page)
  routes = held(page, "24h")
  page.locator('#nereid [data-range="24h"]').click()
  wait_for(page, lambda: routes)
  routes[0].fulfill(status=500, content_type="application/json", body='{"error": {"code": 500, "message": "metrics are down"}}')
  # The error takes the pane's place, said with its reason: no empty chart and no line on its way.
  expect(page.locator("#detail-error")).to_be_visible()
  expect(page.locator("#detail-error-reason")).to_contain_text("metrics are down")
  expect(page.locator("#detail-body")).to_be_hidden()
  page.unroute(PATH + "24h")
  page.locator("#detail-retry").click()
  expect(page.locator("#detail-body")).to_be_visible()
  expect(page.locator("#detail-error")).to_be_hidden()
  line = page.locator("#detail-plots .chart-line").first
  expect(line).to_be_visible()
  expect(page.locator("#detail-plots [data-moving]")).to_have_count(0)
  expect(line).to_have_attribute("d", re.compile("^M"))


def test_the_keyboard_slides_it_too(portal_page):
  page, expect = nereid(portal_page)
  new = page.locator('#nereid [data-range="24h"]')
  new.focus()
  page.evaluate("document.addEventListener('click', () => requestAnimationFrame(() => { const a = document.getAnimations().find((each) => each.animationName === 'nk-segment-slide'); window.__slid = Boolean(a); }))")
  page.keyboard.press("Enter")
  expect(new).to_have_attribute("aria-pressed", "true")
  wait_for(page, lambda: page.evaluate("window.__slid === true"))


def test_a_choice_the_screen_draws_anew_slides_too(portal_page):
  """Preferences draws its card again on a pick (settings.js): the fill still comes from the option before."""
  opened, expect = portal_page
  page = settings(opened, width=390, height=844)
  # Read, pressed and read again in one turn of the page: the card is drawn again when data comes, and its buttons are gone.
  picked = page.evaluate(f"""async () => {{
    const group = document.querySelector("#profile .nk-segmented");
    const old = group.querySelector(':scope > [aria-pressed="true"]');
    const other = [...group.querySelectorAll(':scope > [aria-pressed="false"]')].at(-1);
    const picked = {{ left: old.offsetLeft, value: other.dataset.value }};
    await ({PRESS})(other);
    return {{ ...picked, start: ({SLIDE})(0) }};
  }}""")
  start = picked["start"]
  assert start is not None, "no fill slides"
  assert abs(start["left"] - picked["left"]) <= 1, (start, picked)
  chosen = page.locator("#profile .nk-segmented >> nth=0").locator(f'[data-value="{picked["value"]}"]')
  expect(chosen).to_have_attribute("aria-pressed", "true")


def test_a_choice_inside_a_shadow_root_slides(portal_page):
  page, expect = nereid(portal_page)
  slid = page.evaluate("""async () => {
    const host = document.createElement("div");
    document.body.append(host);
    const root = host.attachShadow({ mode: "open" });
    const link = Object.assign(document.createElement("link"), { rel: "stylesheet", href: "/kit.css" });
    root.append(link);
    await new Promise((resolve) => link.addEventListener("load", resolve));
    const group = Object.assign(document.createElement("span"), { className: "nk-segmented" });
    for (const name of ["One", "Two"]) {
      const button = Object.assign(document.createElement("button"), { type: "button", textContent: name });
      button.setAttribute("aria-pressed", String(name === "One"));
      button.addEventListener("click", () => [...group.children].forEach((each) => each.setAttribute("aria-pressed", String(each === button))));
      group.append(button);
    }
    root.append(group);
    group.lastChild.click();
    await new Promise((resolve) => requestAnimationFrame(resolve));
    return root.getAnimations().map((each) => each.animationName);
  }""")
  assert slid == ["nk-segment-slide"]


@pytest.mark.parametrize("locale", ["en-US", "pt-BR"])
@pytest.mark.parametrize("width,height", SIZES[:2])
def test_a_finger_has_44_px_and_nothing_passes_the_edge(portal_page, width, height, locale):
  page, expect = nereid(portal_page, width, height, locale=locale, touch=True)
  measure = """() => {
    const shown = [...document.querySelectorAll('.nk-segmented button')].filter((e) => e.offsetParent && e.getClientRects().length);
    return { lowest: Math.round(Math.min(...shown.map((e) => e.getBoundingClientRect().height)) * 100) / 100,
             out: shown.filter((e) => e.getBoundingClientRect().right > innerWidth + 0.5).map((e) => e.textContent),
             scroll: document.documentElement.scrollWidth > innerWidth };
  }"""
  found = page.evaluate(measure)
  assert found["lowest"] >= 44 and found["out"] == [] and not found["scroll"], found
  page.evaluate("location.hash = '#/profile/preferences'")
  expect(page.locator("#profile .nk-segmented").first).to_be_visible()
  found = page.evaluate(measure)
  assert found["lowest"] >= 44 and found["out"] == [] and not found["scroll"], found


def test_a_desktop_with_a_mouse_keeps_the_compact_choice(portal_page):
  page, expect = nereid(portal_page, 1280, 800)
  expect(page.locator('#nereid [data-range="1h"]')).to_have_css("height", "36px")


def test_with_reduced_motion_the_choice_simply_changes(portal_page):
  page, expect = nereid(portal_page)
  page.emulate_media(reduced_motion="reduce")
  new = page.locator('#nereid [data-range="7d"]')
  new.evaluate(PRESS)
  expect(new).to_have_attribute("aria-pressed", "true")
  running = page.evaluate(SLIDE, 0)
  piece = new.evaluate("(b) => getComputedStyle(b, '::before').content")
  assert running is None and piece == "none", (running, piece)
  expect(new).not_to_have_css("background-color", "rgba(0, 0, 0, 0)")


# Each frame of the first card's chart, until asked to stop: on a phone its line's path, on a desktop what its canvas holds.
SAMPLE = """() => {
  window.__frames = [];
  const read = () => {
    const card = document.querySelector('#detail-plots .detail-card[data-key="rate"]');
    const canvas = card && card.querySelector("canvas");
    if (canvas) {
      const data = canvas.getContext("2d").getImageData(0, 0, canvas.width, canvas.height).data;
      let ink = 0;
      let sum = 0;
      for (let at = 3; at < data.length; at += 4) {
        if (data[at]) { ink += 1; sum = (sum * 31 + at + data[at]) % 1000000007; }
      }
      window.__frames.push({ ink, shape: String(sum) });
    } else {
      const line = card && card.querySelector(".chart-line");
      window.__frames.push({ ink: line && line.getBoundingClientRect().height > 0 ? 1000 : 0, shape: line ? line.getAttribute("d") : "" });
    }
    if (window.__frames.length < 600 && !window.__stop) requestAnimationFrame(read);
  };
  window.__stop = false;
  read();
}"""


def change_of_period(page, expect):
  """1h to 24h with the answer held, then given: the frames of the first chart from before the tap to after the answer."""
  routes = held(page, "24h")
  page.wait_for_timeout(1500)
  page.evaluate(SAMPLE)
  new = page.locator('#nereid [data-range="24h"]')
  new.click()
  # The option touched is the chosen one before the answer comes.
  expect(new).to_have_attribute("aria-pressed", "true")
  wait_for(page, lambda: routes)
  page.wait_for_timeout(200)
  routes[0].fulfill(status=200, content_type="application/json", body=answer(0.9))
  expect(page.locator("#detail-plots .detail-value").first).to_contain_text("0.9")
  page.wait_for_timeout(1500)
  return page.evaluate("() => { window.__stop = true; return window.__frames; }")


@pytest.mark.parametrize("width,height", SIZES)
def test_the_line_moves_to_the_new_values_and_the_chart_is_never_emptied(portal_page, width, height):
  page, expect = nereid(portal_page, width, height)
  if width >= 1280:
    expect(page.locator("#detail-plots canvas").first).to_be_visible()
  frames = change_of_period(page, expect)
  assert min(frame["ink"] for frame in frames) > 100, [frame["ink"] for frame in frames]
  shapes = [frame["shape"] for frame in frames]
  between = set(shapes) - {shapes[0], shapes[-1]}
  assert shapes[0] != shapes[-1]
  assert len(between) >= 5, f"the line jumps: {len(between)} shapes between"


@pytest.mark.parametrize("width,height", SIZES[1:])
def test_with_reduced_motion_the_line_changes_at_once(portal_page, width, height):
  page, expect = nereid(portal_page, width, height)
  page.emulate_media(reduced_motion="reduce")
  if width >= 1280:
    expect(page.locator("#detail-plots canvas").first).to_be_visible()
  frames = change_of_period(page, expect)
  assert min(frame["ink"] for frame in frames) > 100
  shapes = [frame["shape"] for frame in frames]
  # A canvas draws the tooltip-less chart once: the shape before, the shape after.
  assert len(set(shapes)) == 2, len(set(shapes))


def test_an_answer_that_comes_late_for_an_older_choice_changes_nothing(portal_page):
  page, expect = nereid(portal_page)
  routes = held(page, "24h")
  page.locator('#nereid [data-range="24h"]').click()
  wait_for(page, lambda: routes)
  page.locator('#nereid [data-range="7d"]').click()
  navigation.wait_range_asked(page, "7d")
  value = page.locator("#detail-plots .detail-value").first
  expect(page.locator("#nereid")).to_have_attribute("aria-busy", "false")
  shown = value.inner_text()
  routes[0].fulfill(status=200, content_type="application/json", body=answer(0.9))
  page.wait_for_timeout(500)
  expect(value).to_have_text(shown)
  expect(page.locator('#nereid [data-range="7d"]')).to_have_attribute("aria-pressed", "true")
