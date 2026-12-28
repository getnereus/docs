"""The NDS's pieces of a live room (#4480): the agent's mark (nds/components/agent-mark), the rows of facts
(nds/components/fact-rows), the message with its answers (nds/components/message) and the bars of a live list
(nds/components/live-list), on the site the docs build publishes. The checks are those of the approved mockup's own script:
at 360, 390 and 412 px, the text at 100% and 130%, in both themes, no word breaks, no column is out of line and no button is
cut. Also the sizes of the marks and of the rows, a pair that stacks and comes back, the keyboard, and nothing that moves.
Skips when there is no browser."""
import functools
import http.server
import importlib.machinery
import importlib.util
import os
import pathlib
import re
import threading

import pytest

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parents[2]
# Where to keep pictures of the pages, for a person to look at; none by default.
SHOTS = os.environ.get("NEREUS_SHOTS")
PAGES = ["agent-mark", "fact-rows", "message", "live-list"]


def load(name, path):
  loader = importlib.machinery.SourceFileLoader(name, str(path))
  module = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
  loader.exec_module(module)
  return module


navigation = load("portal_navigation", HERE / "test_portal_navigation_browser.py")


@pytest.fixture
def opened(tmp_path):
  """Opens an entry's live page; every script error it throws, and every error the window hears, fails the test."""
  pytest.importorskip("playwright")
  from playwright import sync_api
  load("docs_nds", REPO / "scripts" / "docs" / "nds").publish(REPO, tmp_path)
  handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(tmp_path))
  handler.log_message = lambda *_: None
  server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
  threading.Thread(target=server.serve_forever, daemon=True).start()
  errors = []
  with sync_api.sync_playwright() as playwright:
    browser = navigation.chromium(playwright)

    def go(name, width=390, height=844, theme="light", lang="en", **options):
      page = browser.new_page(viewport={"width": width, "height": height}, **options)
      page.on("pageerror", lambda error: errors.append(str(error)))
      # A ResizeObserver's loop reaches the window's error event alone, never pageerror.
      page.on("console", lambda said: errors.append(said.text) if said.text.startswith("window error: ") else None)
      page.add_init_script("window.addEventListener('error', (event) => console.log(`window error: ${event.message}`))")
      page.goto(f"http://127.0.0.1:{server.server_address[1]}/nds/components/{name}/index.html?theme={theme}&lang={lang}")
      page.locator(".nds-demo").wait_for()
      return page

    yield go
    browser.close()
  server.shutdown()
  assert errors == []


# The text of the pieces made larger, as a person's own setting does; the change of size makes the pairs fit again.
GROW = """async (times) => {
  const all = [...document.querySelectorAll('.nds-demo, .nds-demo *')].map((node) => [node, getComputedStyle(node)])
    .map(([node, css]) => [node, parseFloat(css.fontSize), parseFloat(css.lineHeight)]);
  for (const [node, size, line] of all) { node.style.fontSize = size * times + 'px'; if (line) node.style.lineHeight = line * times + 'px'; }
  await new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done)));
}"""

# What is wrong on the page, one line each: the mockup's own checks (--fit), on the NDS's names.
FAULTS = """() => {
  const faults = [], root = document.querySelector('.nds-demo'), range = document.createRange();
  const said = (node) => `${node.className} "${node.textContent.replace(/\\s+/g, ' ').trim().slice(0, 40)}"`;
  const lines = () => { const tops = []; for (const each of range.getClientRects()) { if (each.width < 0.5) continue; if (!tops.some((top) => Math.abs(top - each.top) < each.height / 2)) tops.push(each.top); } return tops.length; };
  const wraps = (node) => { range.selectNodeContents(node); return lines() > 1; };
  const box = (node) => node.getBoundingClientRect();
  for (const node of root.querySelectorAll('.nk-agent-mark, .nk-agent-name, .nk-item-state, .nk-fact-label, .nk-card-title, .nk-button, .nk-state-chip, .nk-message-kind, .nk-message-time, .nk-message-more, .nk-stream-pill span, .nk-stream-count, .nk-stream-act, .nk-stream-divider, .nk-message-event b')) if (node.textContent.length < 40 && wraps(node)) faults.push(`wraps: ${said(node)}`);
  const walk = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
  for (let node = walk.nextNode(); node; node = walk.nextNode()) {
    // A line kept to one (an ellipsis) breaks no word, and one longer than its line has to break.
    if (getComputedStyle(node.parentElement).whiteSpace === 'nowrap') continue;
    // A person's text breaks after a hyphen (k3d-ops), as any prose does; a label breaks nowhere.
    const prose = node.parentElement.closest('.nk-message');
    for (const word of node.data.matchAll(/\\S+/g)) {
      if (word[0].length > 30) continue;
      for (const part of word[0].matchAll(prose ? /[^-]+-?|-/g : /.+/g)) {
        const from = word.index + part.index;
        range.setStart(node, from); range.setEnd(node, from + part[0].length);
        if (lines() > 1) faults.push(`a word breaks: "${word[0]}" in ${said(node.parentElement)}`);
      }
    }
  }
  for (const node of root.querySelectorAll('.nk-fact-label, .nk-fact-value, .nk-fact-line, .nk-identity-name')) if (node.scrollWidth > node.clientWidth + 1) faults.push(`cut: ${said(node)}`);
  // Each section is one sheet: its columns start at the same x in every card.
  for (const sheet of root.querySelectorAll(':scope > section')) {
    const column = [[], []];
    for (const row of sheet.querySelectorAll('.nk-fact')) {
      const pair = row.parentElement.matches('.nk-fact-pair') ? [...row.parentElement.children] : [row];
      const beside = pair.length > 1 && Math.abs(box(pair[0]).top - box(pair[1]).top) < 2;
      column[beside && pair[1] === row ? 1 : 0].push(row);
      if (!beside || pair[0] !== row) continue;
      for (const part of ['.nk-setting-lead', '.nk-fact-label', '.nk-fact-value']) {
        const [a, b] = pair.map((each) => box(each.querySelector(part)).top);
        if (Math.abs(a - b) > 1) faults.push(`two facts of one row start on different lines: ${part} of ${said(row)}, ${Math.abs(a - b)} px apart`);
      }
      for (const each of pair) for (const part of each.querySelectorAll('.nk-fact-label, .nk-fact-value, .nk-fact-line')) if (wraps(part)) faults.push(`shares a row and wraps: ${said(part)}`);
    }
    column.forEach((rows, at) => {
      for (const part of ['.nk-setting-lead', '.nk-fact-label']) {
        const places = rows.map((row) => Math.round(box(row.querySelector(part)).left));
        if (places.length && Math.max(...places) - Math.min(...places) > 1) faults.push(`column ${at + 1}: ${part} starts at ${[...new Set(places)].join(', ')} px`);
      }
    });
  }
  for (const node of root.querySelectorAll('button, .nk-agent-mark')) {
    if (!node.getClientRects().length) continue;
    const own = box(node), card = box(node.closest('.nk-card, li, .nk-identity, .nds-stage'));
    if (own.left < card.left - 1 || own.right > card.right + 1 || own.top < card.top - 1 || own.bottom > card.bottom + 1 || own.right > innerWidth) faults.push(`cut by an edge: ${said(node)}`);
  }
  // The sender's mark stands on the name's first line, at any text size.
  for (const node of root.querySelectorAll('.nk-message')) {
    const mark = box(node.querySelector('.nk-agent-mark'));
    range.selectNodeContents(node.querySelector('.nk-agent-name'));
    const [name] = range.getClientRects();
    const apart = Math.abs(mark.top + mark.height / 2 - (name.top + name.height / 2));
    if (apart > 1) faults.push(`the mark is ${apart} px off its name: ${said(node)}`);
  }
  for (const node of root.querySelectorAll('.nk-message, .nk-stream-wait, .nk-stream-filter, .nk-stream-search')) if (node.scrollWidth > node.clientWidth + 1) faults.push(`wider than its box: ${said(node)}`);
  if (document.documentElement.scrollWidth > innerWidth) faults.push(`the page is ${document.documentElement.scrollWidth} px wide`);
  return [...new Set(faults)];
}"""


@pytest.mark.parametrize("theme", ["light", "dark"])
@pytest.mark.parametrize("name", PAGES)
def test_no_word_breaks_no_column_is_out_of_line_and_no_button_is_cut(opened, name, theme):
  found = []
  for width in (360, 390, 412, 1280):
    for times in (1, 1.3):
      for lang in ("en", "pt-BR") if name in ("message", "live-list") else ("en",):
        page = opened(name, width=width, theme=theme, lang=lang)
        page.evaluate(GROW, times)
        found += [f"{width} px {times:.0%} {lang}: {each}" for each in page.evaluate(FAULTS)]
        if SHOTS:
          page.screenshot(path=f"{SHOTS}/{name}-{width}-{times:.0%}-{theme}-{lang}.png".replace("%", ""), full_page=True)
        page.close()
  assert found == []


def test_the_marks_are_24_32_and_56_px_with_the_name_beside_each(opened):
  from playwright.sync_api import expect
  page = opened("agent-mark")
  for state, size in (("small", "24px"), ("medium", "32px"), ("large", "56px")):
    mark = page.locator(f'[data-nds-state="{state}"]')
    expect(mark).to_have_css("width", size)
    expect(mark).to_have_css("height", size)
  expect(page.locator('[data-nds-state="person"]')).to_have_css("border-radius", "50%")
  expect(page.locator('[data-nds-state="triton"] svg')).to_have_count(1)
  # The 12 hues, each drawn from its own token, none falling back to no colour.
  expect(page.locator("#nds-hues .nk-agent-mark")).to_have_count(12)
  page.wait_for_function("""() => { const fills = [...document.querySelectorAll('#nds-hues .nk-agent-mark')].map((mark) => getComputedStyle(mark).backgroundColor);
    return new Set(fills).size === 12 && !fills.includes('rgba(0, 0, 0, 0)'); }""")
  expect(page.locator(".nds-demo .nk-agent-mark:not([aria-hidden=true])")).to_have_count(0)
  # The name stands beside every mark.
  expect(page.locator(".nds-demo li:not(:has([data-nds-state=unknown])):not(:has(.nk-agent-name:not(:empty)))")).to_have_count(0)


def test_a_fact_is_40_px_or_more_and_a_row_that_opens_something_is_a_button_of_48_px_reached_by_the_keyboard(opened):
  from playwright.sync_api import expect
  page = opened("fact-rows")
  # The mockup's rhythm: 36 px of words, 4 px over and under them, and the line of 1 px between two rows.
  page.wait_for_function("""() => { const { height } = document.querySelector('[data-nds-state="fact"]').getBoundingClientRect(); return height >= 44 && height <= 45; }""")
  expect(page.locator('button.nk-fact[type="button"]:has(> svg.nk-fact-end)')).to_have_count(3)
  expect(page.locator("button.nk-fact")).to_have_count(3)
  page.wait_for_function("[...document.querySelectorAll('button.nk-fact')].every((row) => row.getBoundingClientRect().height >= 48)")
  expect(page.locator("div.nk-fact > svg.nk-fact-end")).to_have_count(0)
  # The heights are the row's own, whatever its padding and its words give.
  page.wait_for_function("""[...document.querySelectorAll('.nk-fact')].every((row) => { row.style.padding = '0'; return row.getBoundingClientRect().height >= (row.matches('button') ? 48 : 40); })""")
  page.locator('[data-nds-state="target"]').focus()
  page.keyboard.press("Enter")
  expect(page.locator(".nds-said")).to_have_text("Opens the claim")


# The contrast of each mark's letters as drawn, whatever rule won: the ones under 4.5:1.
FAINT = """() => {
  const luminance = (css) => { const [r, g, b] = css.match(/[\\d.]+/g).slice(0, 3).map((part) => part / 255).map((part) => (part <= 0.04045 ? part / 12.92 : ((part + 0.055) / 1.055) ** 2.4)); return 0.2126 * r + 0.7152 * g + 0.0722 * b; };
  return [...document.querySelectorAll('.nds-demo .nk-agent-mark')].map((mark) => { const css = getComputedStyle(mark);
    const [light, dark] = [luminance(css.color), luminance(css.backgroundColor)].sort((a, b) => b - a);
    return [mark.textContent, (light + 0.05) / (dark + 0.05)]; }).filter(([, ratio]) => !(ratio >= 4.5)).map(([text, ratio]) => `${text} ${ratio.toFixed(2)}:1`);
}"""


@pytest.mark.parametrize("theme", ["light", "dark"])
def test_every_mark_s_letters_are_drawn_at_4_5_to_1_or_more(opened, theme):
  from playwright.sync_api import expect
  page = opened("agent-mark", theme=theme)
  expect(page.locator("#nds-hues .nk-agent-mark")).to_have_count(12)
  faint = page.evaluate(FAINT)
  assert faint == []


def test_a_fact_says_its_label_and_its_value_apart_and_a_target_answers_the_pointer(opened):
  from playwright.sync_api import expect
  page = opened("fact-rows")
  # A term and its definition in a row that is no button; a button is read whole, by its name.
  fact = page.locator('[data-nds-state="fact"]')
  expect(fact.get_by_role("term")).to_have_text("Messages sent")
  expect(fact.get_by_role("definition")).to_have_text("6 since 13:02")
  target = page.get_by_role("button", name="Holds registry, docs/reference/billing.md until 15:10")
  expect(target).to_have_count(1)
  expect(target).to_have_css("background-color", "rgba(0, 0, 0, 0)")
  target.hover()
  expect(target).not_to_have_css("background-color", "rgba(0, 0, 0, 0)")
  hovered = target.evaluate("(row) => getComputedStyle(row).backgroundColor")
  page.mouse.down()
  expect(target).not_to_have_css("background-color", hovered)
  page.mouse.up()


# Whether the two facts of the pair that shows a state stand side by side.
BESIDE = """([state, beside]) => { const [a, b] = [...document.querySelector(`[data-nds-state="${state}"]`).children].map((each) => each.getBoundingClientRect());
  return (Math.abs(a.top - b.top) < 1) === beside; }"""


def test_a_pair_stacks_when_it_does_not_fit_and_comes_back_when_it_does(opened):
  page = opened("fact-rows")
  page.wait_for_function(BESIDE, arg=["pair", True])
  page.wait_for_function(BESIDE, arg=["stacked", False])
  page.set_viewport_size({"width": 240, "height": 844})
  page.wait_for_function(BESIDE, arg=["pair", False])
  page.set_viewport_size({"width": 390, "height": 844})
  page.wait_for_function(BESIDE, arg=["pair", True])
  page.wait_for_function(BESIDE, arg=["stacked", False])


def test_a_value_that_grows_after_the_draw_and_a_panel_shown_later_are_fitted(opened):
  page = opened("fact-rows")
  page.wait_for_function(BESIDE, arg=["pair", True])
  # The root keeps its size: only the words change.
  page.evaluate("""() => { const demo = document.querySelector('.nds-demo'); demo.style.height = '2000px';
    document.querySelector('[data-nds-state="pair"] .nk-fact-value').firstChild.data = '13:02, an hour and twenty minutes ago'; }""")
  page.wait_for_function(BESIDE, arg=["pair", False])
  page.evaluate("document.querySelector('[data-nds-state=\"pair\"] .nk-fact-value').textContent = '13:02'")
  page.wait_for_function(BESIDE, arg=["pair", True])
  # A panel hidden as its words change, shown in a root of one size.
  page.evaluate("""() => { document.querySelector('#nds-agent').hidden = true; document.querySelector('#nds-agent').style.display = 'none';
    document.querySelector('[data-nds-state="pair"] .nk-fact-value').textContent = '13:02, an hour and twenty minutes ago'; }""")
  page.evaluate("() => new Promise((done) => setTimeout(done, 100))")
  page.evaluate("document.querySelector('#nds-agent').hidden = false; document.querySelector('#nds-agent').style.display = ''")
  page.wait_for_function(BESIDE, arg=["pair", False])
  # It settles: once fitted, nothing keeps writing the pairs.
  writes = page.evaluate("""async () => { await new Promise((done) => setTimeout(done, 100)); let count = 0;
    const seen = new MutationObserver((all) => { count += all.length; }); seen.observe(document.querySelector('.nds-demo'), { attributes: true, subtree: true });
    await new Promise((done) => setTimeout(done, 200)); return count; }""")
  assert writes == 0


@pytest.mark.parametrize("name", PAGES)
def test_reduced_motion_moves_nothing(opened, name):
  page = opened(name, reduced_motion="reduce")
  page.wait_for_function("""() => document.getAnimations().length === 0
    && [...document.querySelectorAll('.nds-demo .nk-agent-mark, .nds-demo .nk-fact, .nds-demo .nk-fact *, .nds-demo .nk-fact-pair, .nds-demo .nk-identity, .nds-demo [class^=nk-message], .nds-demo [class^=nk-stream]')]
      .filter((node) => !node.matches('.nk-button')).map((node) => getComputedStyle(node))
      .every((css) => css.animationName === 'none' && css.transitionDuration.split(', ').every((time) => parseFloat(time) === 0))""")


# ---- The message (nds/components/message).
MORE = """() => { const all = [...document.querySelectorAll('.nds-demo .nk-message')].map((node) => {
  const text = node.querySelector('.nk-message-text'), more = !node.querySelector('.nk-message-more').hidden, lines = (height) => Math.round(height / 20);
  return { more, right: more === lines(text.scrollHeight) > 7 && lines(text.clientHeight) <= 7 }; });
  return all.every((each) => each.right) && all.some((each) => each.more) && all.some((each) => !each.more); }"""


def test_show_more_stands_only_over_seven_lines_and_opens_the_whole_text(opened):
  from playwright.sync_api import expect
  page = opened("message")
  page.wait_for_function("document.querySelector('[data-nds-state=\"long\"] .nk-message-more').hidden === false")
  page.wait_for_function(MORE)
  long = page.locator('[data-nds-state="long"]')
  more = long.get_by_role("button", name="Show more")
  more.focus()
  page.keyboard.press("Enter")
  less = long.get_by_role("button", name="Show less")
  expect(less).to_be_focused()
  expect(less).to_have_attribute("aria-expanded", "true")
  page.wait_for_function("() => { const text = document.querySelector('[data-nds-state=\"long\"] .nk-message-text'); return text.scrollHeight <= text.clientHeight + 1; }")
  # A touch on the button is no touch on the message.
  expect(page.locator(".nds-said")).to_be_empty()
  less.click()
  expect(more).to_be_in_viewport()


def test_a_text_that_grows_is_measured_again_and_it_settles(opened):
  page = opened("message")
  shown = """([want]) => (!document.querySelector('[data-nds-state="message"] .nk-message-more').hidden) === want"""
  page.wait_for_function(shown, arg=[False])
  page.evaluate("""() => { const demo = document.querySelector('.nds-demo'); demo.style.height = '9000px';
    document.querySelector('[data-nds-state="message"] .nk-message-text').firstChild.data = 'one more line\\n'.repeat(9); }""")
  page.wait_for_function(shown, arg=[True])
  page.evaluate("document.querySelector('[data-nds-state=\"message\"] .nk-message-text').textContent = 'one line'")
  page.wait_for_function(shown, arg=[False])
  # Eight lines on a phone are fewer on a desktop, and again more on the phone.
  page.evaluate("document.querySelector('[data-nds-state=\"message\"] .nk-message-text').textContent = 'word '.repeat(75)")
  page.wait_for_function(shown, arg=[True])
  page.set_viewport_size({"width": 1280, "height": 844})
  page.wait_for_function(shown, arg=[False])
  page.set_viewport_size({"width": 390, "height": 844})
  page.wait_for_function(shown, arg=[True])
  # A message that comes later is watched too, hidden first and shown after.
  page.evaluate("""() => { const list = document.querySelector('.nk-messages'), copy = document.querySelector('[data-nds-state="message"]').closest('li').cloneNode(true);
    copy.id = 'later'; copy.style.display = 'none'; copy.querySelector('.nk-message-more').hidden = true; list.append(copy); }""")
  page.evaluate("() => new Promise((done) => setTimeout(done, 100))")
  page.evaluate("document.querySelector('#later').style.display = ''")
  page.wait_for_function("!document.querySelector('#later .nk-message-more').hidden")
  writes = page.evaluate("""async () => { await new Promise((done) => setTimeout(done, 100)); let count = 0;
    const seen = new MutationObserver((all) => { count += all.length; }); seen.observe(document.querySelector('.nds-demo'), { attributes: true, childList: true, subtree: true });
    await new Promise((done) => setTimeout(done, 200)); return count; }""")
  assert writes == 0


def test_a_touch_opens_the_message_and_its_mark_the_agent_and_the_keyboard_does_both(opened):
  from playwright.sync_api import expect
  page = opened("message")
  said = page.locator(".nds-said")
  first = page.locator('[data-nds-state="message"]')
  first.locator(".nk-message-text").click()
  expect(said).to_have_text("Opens m-0102")
  first.get_by_role("button", name="Details of thoe, bruno").click()
  expect(said).to_have_text("Opens bruno/thoe")
  first.get_by_role("button", name="thoe bruno Note 14:05 Open", exact=True).focus()
  page.keyboard.press("Enter")
  expect(said).to_have_text("Opens m-0102")
  # A touch that selected text opens nothing.
  said.evaluate("(node) => { node.textContent = ''; }")
  box = first.locator(".nk-message-text").bounding_box()
  page.mouse.move(box["x"] + 2, box["y"] + 10)
  page.mouse.down()
  page.mouse.move(box["x"] + 120, box["y"] + 10, steps=4)
  page.mouse.up()
  page.wait_for_function("String(getSelection())")
  expect(said).to_be_empty()
  # Triton is no agent to open; its message opens all the same.
  expect(page.locator(".nk-message", has=page.locator('[data-who="triton"]')).first.get_by_role("button", name="Details")).to_have_count(0)


def test_the_messages_are_a_list_the_answers_a_list_inside_and_the_kinds_are_in_english_in_both_languages(opened):
  from playwright.sync_api import expect
  for lang, answers in (("en", "Answers"), ("pt-BR", "Respostas")):
    page = opened("message", lang=lang)
    listed = page.locator("ol.nk-messages").first
    expect(listed).to_have_attribute("role", "list")
    expect(listed).to_have_attribute("aria-label", "nereus")
    # The history is no live region: only the bars' own one speaks.
    expect(page.locator(".nds-demo ol [aria-live], .nds-demo ol[aria-live], .nds-demo ol [role=status], .nds-demo [role=feed], .nds-demo [role=log]")).to_have_count(0)
    expect(page.get_by_role("list", name=answers, exact=True).first.locator("> li")).to_have_count(2)
    page.wait_for_function("""() => [...new Set([...document.querySelectorAll('.nk-message-kind')].map((kind) => kind.textContent))].sort().join() === 'Ask,Claim,Decided,Note,OK,Release,Wait'""")
    page.close()


def test_what_came_from_outside_is_text_and_a_kind_nobody_knows_is_shown_as_it_came(opened):
  page = opened("message")
  found = page.evaluate("""async () => { const { message } = await import('/controllers/nereus-portal/static/message.js');
    const evil = '<img src=x onerror=window.hit=1> https://example.com/a?b=1';
    const node = message(document, { id: evil, from: `${evil}/${evil}`, kind: 'constructor', text: evil, when: evil, to: evil, resources: [evil], issue: evil, answers: { from: evil, text: evil } });
    document.querySelector('.nk-messages').append(node);
    const triton = message(document, { id: 'm', from: 'triton', kind: 'note', text: 'x', when: '1' });
    await new Promise((done) => setTimeout(done, 100));
    return { made: node.querySelectorAll('img, a').length, hit: window.hit, kind: node.querySelector('.nk-message-kind').textContent, text: node.querySelector('.nk-message-text').textContent === evil,
      hexagon: triton.querySelectorAll('[data-who="triton"]').length }; }""")
  assert found == {"made": 0, "hit": None, "kind": "constructor", "text": True, "hexagon": 0}


def test_an_answer_an_ask_s_state_and_a_claim_given_back_change_in_place(opened):
  from playwright.sync_api import expect
  page = opened("message")
  ask = page.locator('[data-nds-state="ask"]')
  expect(ask).to_contain_text("Waits for an answer")
  head = ask.get_by_role("button", name=re.compile("^halia .* Open$"))
  head.focus()
  page.evaluate("""async () => { const m = await import('/controllers/nereus-portal/static/message.js');
    const surface = document.querySelector('[data-nds-state="ask"]').closest('li');
    m.answer(surface, { id: 'm-9', from: 'bruno/thoe', kind: 'ok', text: 'Go on.', when: '14:25' });
    m.setAsk(surface, 'answered');
    m.setClaim(document.querySelector('[data-nds-state="claim"]').closest('li'), 'given-back', '14:40'); }""")
  expect(head).to_be_focused()
  surface = page.locator("li", has=ask).first
  expect(surface.get_by_role("list", name="Answers").locator("> li")).to_have_count(1)
  expect(ask).to_contain_text("Answered, not decided")
  expect(ask.locator(".nk-state-chip")).to_have_count(1)
  expect(page.locator('[data-nds-state="claim"] .nk-state-chip')).to_have_text("Given back 14:40")


def test_a_message_rises_once_and_shows_it_is_new_until_it_is_settled(opened):
  from playwright.sync_api import expect
  # Its animation is held at its start, so what plays is read however slow the machine is, then let go to its end.
  arrive = """async (burst) => { const m = await import('/controllers/nereus-portal/static/message.js');
    const node = m.message(document, { id: 'm-new', from: 'ana/doto', kind: 'note', text: 'Hello.', when: '14:30' });
    node.id = 'arrived'; document.querySelector('.nk-messages').append(node); m.arrive(node, { burst }); node.getAnimations().forEach((each) => each.pause()); }"""
  for burst, name in ((False, "nk-message-rise"), (True, "nk-message-fade")):
    page = opened("message")
    page.evaluate(arrive, burst)
    came = page.locator("#arrived")
    expect(came).to_have_css("animation-name", name)
    page.evaluate("document.querySelector('#arrived').getAnimations().forEach((each) => each.finish())")
    expect(page.locator("#arrived[data-arrive]")).to_have_count(0)
    expect(came).to_have_css("animation-name", "none")
    expect(came.locator("[data-new]")).to_have_count(1)
    expect(came.locator(".nk-message-new")).to_be_hidden()
    page.evaluate("async () => (await import('/controllers/nereus-portal/static/message.js')).settle(document.querySelector('#arrived'))")
    expect(page.locator("#arrived[data-new], #arrived [data-new]")).to_have_count(0)
    page.close()
  # With reduced motion nothing plays, nothing waits for an end that never comes, and the word says it.
  page = opened("message", reduced_motion="reduce")
  page.evaluate(arrive, False)
  expect(page.locator("#arrived")).to_have_css("animation-name", "none")
  expect(page.locator("#arrived[data-arrive]")).to_have_count(0)
  expect(page.locator("#arrived .nk-message-new")).to_have_text("New")
  expect(page.locator("#arrived .nk-message-new")).to_be_visible()


def test_the_word_searched_is_marked_where_it_stands_and_opens_a_text_that_hides_it(opened):
  from playwright.sync_api import expect
  page = opened("message")
  find = "async (word) => { (await import('/controllers/nereus-portal/static/message.js')).findIn(document.querySelector('.nds-demo'), word); }"
  # A letter whose lower case is longer (I with a dot) moves no mark, and the word is no pattern.
  words = "\u0130\u0130 the Registry (a+b)."
  text = page.locator('[data-nds-state="message"] .nk-message-text')
  text.evaluate("(node, words) => { node.textContent = words; }", words)
  marks = page.locator("mark.nk-message-hit")
  page.evaluate(find, "REGISTRY")
  expect(text.locator("mark")).to_have_text(["Registry"])
  expect(text).to_have_text(words)
  page.evaluate(find, "(a+b)")
  expect(marks).to_have_text(["(a+b)"])
  long = page.locator('[data-nds-state="long"]')
  page.evaluate(find, "the last line")
  expect(marks).to_have_text(["the last line"])
  expect(long.get_by_role("button", name="Show less")).to_be_visible()
  page.evaluate(find, "")
  expect(marks).to_have_count(0)
  expect(text).to_have_text(words)
  expect(long.get_by_role("button", name="Show more")).to_be_visible()


# The contrast of each text as drawn, over what is painted under it: the ones under 4.5:1.
DIM = """(chosen) => {
  const ink = document.createElement('canvas').getContext('2d', { willReadFrequently: true });
  const over = (css) => { ink.fillStyle = css; ink.fillRect(0, 0, 1, 1); };
  const read = () => [...ink.getImageData(0, 0, 1, 1).data].slice(0, 3);
  const luminance = (rgb) => { const [r, g, b] = rgb.map((part) => part / 255).map((part) => (part <= 0.04045 ? part / 12.92 : ((part + 0.055) / 1.055) ** 2.4)); return 0.2126 * r + 0.7152 * g + 0.0722 * b; };
  const found = [];
  for (const node of document.querySelectorAll(chosen)) {
    if (!node.getClientRects().length || ![...node.childNodes].some((each) => each.nodeType === 3 && each.data.trim())) continue;
    const under = []; for (let each = node; each; each = each.parentElement) under.unshift(getComputedStyle(each).backgroundColor);
    over('#fff'); under.forEach(over); const back = luminance(read()); over(getComputedStyle(node).color); const front = luminance(read());
    const ratio = (Math.max(back, front) + 0.05) / (Math.min(back, front) + 0.05);
    if (!(ratio >= 4.5)) found.push(`${node.className} "${node.textContent.slice(0, 30)}" ${ratio.toFixed(2)}:1`);
  }
  return found;
}"""


def legible(page):
  """Waits until every word is drawn at 4.5:1 or more; a wait that ends says which are not."""
  from playwright.sync_api import TimeoutError as Late
  try:
    page.wait_for_function(f"() => ({DIM})('.nds-demo *').length === 0", timeout=10_000)
  except Late:
    pytest.fail(f"under 4.5:1: {page.evaluate(DIM, '.nds-demo *')}")


@pytest.mark.parametrize("theme", ["light", "dark"])
def test_every_word_is_drawn_at_4_5_to_1_or_more_still_new_hovered_and_pressed(opened, theme):
  from playwright.sync_api import expect
  page = opened("live-list", theme=theme, reduced_motion="reduce")
  legible(page)
  for bar in page.locator(".nds-demo button:visible:not(:disabled)").all():
    bar.hover()
    legible(page)
  page.close()
  page = opened("message", theme=theme, reduced_motion="reduce")
  legible(page)
  page.evaluate("async () => (await import('/controllers/nereus-portal/static/message.js')).findIn(document.querySelector('.nds-demo'), 'the')")
  legible(page)
  resting = "(node) => getComputedStyle(node).backgroundColor"
  for state in ("message", "ask", "direct", "new", "claim"):
    node = page.locator(f'[data-nds-state="{state}"]')
    page.mouse.move(0, 0)
    before = node.evaluate(resting)
    node.locator(".nk-message-text").hover()
    expect(node).not_to_have_css("background-color", before)
    hovered = node.evaluate(resting)
    legible(page)
    page.mouse.down()
    expect(node).not_to_have_css("background-color", hovered)
    legible(page)
    page.mouse.up()


# ---- The bars of a live list (nds/components/live-list).
def test_each_bar_says_its_count_acts_and_leaves_when_it_has_nothing_to_say(opened):
  from playwright.sync_api import expect
  page = opened("live-list")
  said = page.locator(".nds-said")
  for name, does in (("2 asks wait for an answer · 1 outside the filter", "To the ask that waits"), ("3 new messages", "To the new messages"),
                     ("2 new answers above", "To the new messages"), ("Back to live", "To the new messages"), ("Show all", "Shows all")):
    page.get_by_role("button", name=name, exact=True).click()
    expect(said).to_have_text(does)
  expect(page.locator('[data-nds-state="filter"]')).to_contain_text("Only halia, thoe · 4 from others arrived")
  gone = page.evaluate("""async () => { const m = await import('/controllers/nereus-portal/static/live-list.js');
    const wait = m.waitBar(document, () => {}), pill = m.newPill(document, () => {}), filter = m.filterBar(document, () => {});
    const at = () => [wait, pill, filter].map((each) => each.node.hidden), first = at();
    wait.draw({ count: 1 }); pill.draw({ count: 1 }); filter.draw({ names: ['a', 'b', 'c', 'd'] }); const shown = at(), words = [wait, pill, filter].map((each) => each.node.textContent);
    wait.draw({ count: 0 }); pill.draw({ count: 0 }); filter.draw({ names: [] }); return { first, shown, words, last: at() }; }""")
  assert gone == {"first": [True] * 3, "shown": [False] * 3, "words": ["1 ask waits for an answer", "1 new message", "Only a, b +2Show all"], "last": [True] * 3}


def test_a_hidden_piece_is_not_drawn_in_a_shadow_root_which_has_the_kit_alone(opened):
  page = opened("live-list")
  drawn = page.evaluate("""async () => { const l = await import('/controllers/nereus-portal/static/live-list.js'), m = await import('/controllers/nereus-portal/static/message.js');
    const root = document.body.appendChild(document.createElement('div')).attachShadow({ mode: 'open' }), kit = document.createElement('link');
    kit.rel = 'stylesheet'; kit.href = '/controllers/nereus-portal/static/kit.css'; const loaded = new Promise((done) => { kit.onload = done; }); root.append(kit); await loaded;
    const search = l.searchBar(document, {}); search.draw({ total: 0 });
    root.append(l.waitBar(document, () => {}).node, l.newPill(document, () => {}).node, l.filterBar(document, () => {}).node, search.node, m.message(document, { from: 'ana/doto', kind: 'note', text: 'x' }));
    const all = [...root.querySelectorAll('[hidden]')]; return [all.length, all.filter((each) => getComputedStyle(each).display !== 'none').map((each) => each.className)]; }""")
  assert drawn == [6, []]


def test_the_search_says_which_of_how_many_steps_and_is_closed_by_escape(opened):
  from playwright.sync_api import expect
  page = opened("live-list")
  bar = page.locator('[data-nds-state="search"]')
  said = page.locator(".nds-said")
  expect(bar.get_by_role("status")).to_have_text("2 of 5")
  field = bar.get_by_role("searchbox", name="Search this room")
  field.fill("queue")
  expect(said).to_have_text("Looks for queue")
  page.keyboard.press("Enter")
  expect(said).to_have_text("Earlier")
  bar.get_by_role("button", name="Later result").click()
  expect(said).to_have_text("Later")
  bar.get_by_role("button", name="Search earlier messages").click()
  expect(said).to_have_text("Reads an earlier page")
  field.focus()
  page.keyboard.press("Escape")
  expect(said).to_have_text("Closes the search")
  none = page.locator('[data-nds-state="none"]')
  expect(none.get_by_role("status")).to_have_text("No result")
  expect(none.get_by_role("button", name="Earlier result")).to_be_disabled()
  hidden = page.locator('[data-nds-state="hidden-hits"]')
  expect(hidden).to_contain_text("3 in agents the filter hides.")
  hidden.get_by_role("button", name="Show them").click()
  expect(said).to_have_text("Shows all")
  # Every target is 44 px or more.
  page.wait_for_function("![...document.querySelectorAll('.nds-demo button, .nds-demo .nk-find')].some((each) => each.getClientRects().length && each.getBoundingClientRect().height < 44)")


def test_a_screen_reader_hears_one_sentence_for_what_came_and_never_the_history(opened):
  from playwright.sync_api import expect
  page = opened("live-list")
  # The clock is the test's own, so the rhythm is held however slow the machine is.
  page.evaluate("""async () => { window.live = await import('/controllers/nereus-portal/static/live-list.js'); let now = 0, due = null;
    const view = { performance: { now: () => now }, setTimeout: (run, wait) => { due = { run, at: now + wait }; return 1; }, clearTimeout: () => { due = null; } };
    window.pass = (time) => { now += time; if (due && due.at <= now) { const { run } = due; due = null; run(); } };
    window.region = live.news({ createElement: (tag) => document.createElement(tag), defaultView: view }, 'nereus'); region.node.id = 'heard'; document.body.append(region.node);
    region.add(); region.add({ ask: true }); region.add(); pass(1199); }""")
  heard = page.locator("#heard")
  expect(heard).to_have_attribute("aria-live", "polite")
  expect(heard).to_have_css("width", "1px")
  expect(heard).to_be_empty()
  page.evaluate("pass(1)")
  first = "3 new messages in nereus. 1 of them asks for an answer."
  expect(heard).to_have_text(first)
  page.evaluate("region.add(); pass(7999)")
  expect(heard).to_have_text(first)
  page.evaluate("pass(1)")
  expect(heard).to_have_text("1 new message in nereus.")
  page.evaluate("region.add(); region.stop(); pass(9000)")
  expect(heard).to_have_text("1 new message in nereus.")
  for key, words in (("lost", "Connection lost. Reconnecting."), ("again", "Live again.")):
    page.evaluate("(key) => region.say(live.WORDS.en[key])", key)
    expect(heard).to_have_text(words)


def test_a_text_of_4_kib_with_a_long_word_a_link_line_breaks_and_emoji_stays_in_its_surface(opened):
  page = opened("message", width=360)
  found = page.evaluate("""async () => { const { fitMessages, message } = await import('/controllers/nereus-portal/static/message.js');
    const word = 'x'.repeat(900), link = `https://example.com/${'a/'.repeat(300)}`, text = `${word}\\n\\n${link}\\n${'one 🧾 more line\\n'.repeat(200)}`.slice(0, 4096);
    const node = message(document, { id: 'm-4k', from: 'ana/doto', kind: 'note', when: '14:40', text }), list = document.querySelector('.nk-messages'); list.append(node);
    fitMessages(node);
    const part = node.querySelector('.nk-message-text'), more = node.querySelector('.nk-message-more'), wide = () => document.documentElement.scrollWidth > innerWidth || part.scrollWidth > part.clientWidth + 1;
    const cut = [Math.round(part.clientHeight / 20), more.hidden, wide()]; more.click();
    return { length: text.length, cut, whole: part.scrollHeight <= part.clientHeight + 1, wide: wide(), same: part.textContent === text }; }""")
  assert found == {"length": 4096, "cut": [7, False, False], "whole": True, "wide": False, "same": True}


IMPORT = "const m = await import('/controllers/nereus-portal/static/message.js'), l = await import('/controllers/nereus-portal/static/live-list.js'), list = document.querySelector('.nk-messages');"


def test_the_edge_of_a_surface_follows_its_ask_and_its_being_new(opened):
  page = opened("message", reduced_motion="reduce")
  seen = page.evaluate("async () => { " + IMPORT + """
    const node = m.message(document, { from: 'ana/doto', kind: 'ask', text: 'x' }), edge = () => { const css = getComputedStyle(node, '::before'); return css.content === 'none' ? '' : css.backgroundColor; }; list.append(node);
    const seen = [edge()]; m.arrive(node); seen.push(edge()); m.settle(node); seen.push(edge()); m.setAsk(node, 'answered'); seen.push(edge()); m.setAsk(node, 'open'); seen.push(edge());
    const reply = m.answer(node, { from: 'ana/halia', kind: 'ok', text: 'y' }); m.setAsk(node, 'answered'); m.arrive(reply); seen.push(edge()); return seen; }""")
  waits, fresh = seen[0], seen[1]
  assert waits and fresh and waits != fresh
  assert seen == [waits, fresh, waits, "", waits, ""]


def test_a_state_or_a_language_nobody_knows_draws_no_word_and_the_next_one_is_shown(opened):
  page = opened("message")
  seen = page.evaluate("async () => { " + IMPORT + """
    const ask = m.message(document, { from: 'ana/doto', kind: 'ask', text: 'x' }, { lang: 'constructor' }), claim = m.message(document, { from: 'ana/doto', kind: 'claim', resources: ['a'], text: 'x' }); list.append(ask, claim);
    const chip = (node) => { const each = node.querySelector('.nk-state-chip'); return each.getClientRects().length ? each.textContent : ''; }, seen = [];
    m.setAsk(ask, 'constructor'); m.setClaim(claim, 'constructor'); seen.push(chip(ask), chip(claim)); m.setAsk(ask, 'open'); m.setClaim(claim, 'held'); seen.push(chip(ask), chip(claim));
    const bar = l.waitBar(document, () => {}, { lang: 'constructor' }); bar.draw({ count: 1 }); return [...seen, bar.node.textContent]; }""")
  assert seen == ["", "", "Waits for an answer", "Holding", "1 ask waits for an answer"]


def test_a_name_that_turns_the_direction_turns_nothing_after_it(opened):
  page = opened("message", width=1280)
  turned = page.evaluate("async () => { " + IMPORT + """
    const evil = '\\u202eabc', node = m.message(document, { from: 'ana/doto', kind: 'claim', resources: [evil, 'second'], issue: evil, minutes: 25, to: evil, text: 'x', answers: { from: evil, text: 'the words after' } }); list.append(node);
    const filter = l.filterBar(document, () => {}); filter.draw({ names: [evil, 'second'], others: 14 }); list.after(filter.node);
    const range = document.createRange(), turned = [];
    for (const line of [...node.querySelectorAll('.nk-message-ref, .nk-message-said'), filter.node.querySelector('.nk-stream-words')]) {
      const walk = document.createTreeWalker(line, NodeFilter.SHOW_TEXT);
      for (let each = walk.nextNode(); each; each = walk.nextNode()) {
        if (each.data.includes('\\u202e') || each.data.trim().length < 2) continue;
        const at = (from) => { range.setStart(each, from); range.setEnd(each, from + 1); return range.getBoundingClientRect().left; }, first = each.data.search(/\\S/), last = each.data.trimEnd().length - 1;
        if (last > first && at(first) >= at(last)) turned.push(each.data);
      }
    }
    return turned; }""")
  assert turned == []


def test_the_focus_goes_to_the_message_when_show_more_leaves_and_its_words_follow_the_language(opened):
  from playwright.sync_api import expect
  page = opened("message", lang="pt-BR")
  long = page.locator('[data-nds-state="long"]')
  long.get_by_role("button", name="Mostrar mais", exact=True).click()
  less = long.get_by_role("button", name="Mostrar menos", exact=True)
  expect(less).to_be_focused()
  long.locator(".nk-message-text").evaluate("(text) => { text.textContent = 'one line'; }")
  expect(less).to_have_count(0)
  expect(long.locator("button.nk-message-head")).to_be_focused()


def test_the_field_takes_the_focus_of_a_step_that_is_disabled(opened):
  from playwright.sync_api import expect
  page = opened("live-list")
  page.evaluate("async () => { " + IMPORT + " window.bar = l.searchBar(document, {}); bar.node.id = 'steps'; document.body.append(bar.node); bar.draw({ at: 1, total: 2 }); }")
  bar = page.locator("#steps")
  later = bar.get_by_role("button", name="Later result")
  later.focus()
  page.evaluate("bar.draw({ at: 2, total: 2 })")
  expect(later).to_be_focused()
  page.evaluate("bar.draw({ at: 1, total: 1 })")
  expect(bar.get_by_role("searchbox")).to_be_focused()
  # A focus elsewhere stays there.
  close = bar.get_by_role("button", name="Close search")
  close.focus()
  page.evaluate("bar.draw({ at: 1, total: 2 }); bar.draw({ total: 0 })")
  expect(close).to_be_focused()


def test_an_agent_that_comes_or_leaves_is_a_line_of_the_list_and_arrives_as_a_message_does(opened):
  from playwright.sync_api import expect
  for lang, came, left in (("en", "doto ana came", "ione carla left"), ("pt-BR", "doto ana chegou", "ione carla saiu")):
    page = opened("message", lang=lang, reduced_motion="reduce")
    for state, words in (("came", came), ("left", left)):
      line = page.locator(f'li.nk-message-event[data-nds-state="{state}"]')
      expect(line.locator(".nk-message-said")).to_have_text(words)
      expect(line.locator(".nk-agent-mark")).to_have_css("width", "24px")
      expect(line.get_by_role("button")).to_have_count(0)
    page.evaluate("async () => { " + IMPORT + " const node = document.querySelector('.nk-message-event'); m.arrive(node); }")
    expect(page.locator(".nk-message-event[data-new] .nk-message-new")).to_be_visible()
    legible(page)
    page.close()


def test_the_new_divider_is_a_separator_that_says_why(opened):
  from playwright.sync_api import expect
  for lang, words in (("en", ["New", "Came while it was away", "Came while paused"]), ("pt-BR", ["Novas", "Chegaram enquanto esteve fora", "Chegaram durante a pausa"])):
    page = opened("live-list", lang=lang)
    for state, word in zip(("divider", "divider-away", "divider-paused"), words):
      line = page.locator(f'[data-nds-state="{state}"]')
      expect(line).to_have_text(word)
      expect(line).to_have_role("separator")
      expect(line).to_have_accessible_name(word)
    page.close()
