"""The NDS's logs (#3791, nds/components/logs, static/logs.js; the mockup docs/specs/portal-pattern/ship-reefs.html, a
Delivery's Logs), over a real HTTP stream a test writes byte by byte: each state and its words, a read again that repeats no
line, Follow and the place of who scrolls up, what an untrusted line may do, a fast log, the read that ends with the sheet, the
keyboard and what a screen reader hears, on a phone and on a desktop. Skips when there is no browser."""
import functools
import http.server
import json
import pathlib
import queue
import select
import socket
import struct
import threading
import time

import pytest

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parents[2]
PHONE, DESKTOP = (390, 844), (1440, 900)
SIZES = pytest.mark.parametrize("size", [PHONE, DESKTOP], ids=["phone", "desktop"])
STATIC = "/controllers/nereus-portal/static"
PAGE = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<script src="{STATIC}/theme.js"></script><link rel="stylesheet" href="{STATIC}/app.css"><link rel="stylesheet" href="{STATIC}/kit.css"></head>
<body><button type="button" id="opener">Logs</button></body></html>"""
END, CUT = object(), object()


def load(name, path):
  import importlib.machinery
  import importlib.util
  loader = importlib.machinery.SourceFileLoader(name, str(path))
  module = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
  loader.exec_module(module)
  return module


navigation = load("portal_navigation", HERE / "test_portal_navigation_browser.py")


class Log:
  """One read of the log: what the test makes the API answer, and whether the page left it."""

  def __init__(self, status=200, error=None, flood=None):
    self.status, self.error, self.flood = status, error, flood
    self.said, self.asked, self.left = queue.Queue(), threading.Event(), threading.Event()
    self.held = threading.Event()
    self.held.set()

  def print(self, *lines):
    self.write("".join(f"{line}\n" for line in lines))
    return self

  def write(self, text):
    self.said.put(text if isinstance(text, bytes) else text.encode())
    return self

  def end(self):
    self.said.put(END)
    return self

  def cut(self):
    self.said.put(CUT)
    return self


class Handler(http.server.SimpleHTTPRequestHandler):
  protocol_version = "HTTP/1.1"

  def log_message(self, *_):
    pass

  def end_headers(self):
    # The portal's own rule: nothing but its own files runs.
    self.send_header("Content-Security-Policy", "default-src 'self'")
    super().end_headers()

  def answer(self, status, kind, data):
    self.send_response(status)
    self.send_header("Content-Type", kind)
    self.send_header("Content-Length", str(len(data)))
    self.end_headers()
    self.wfile.write(data)

  def do_GET(self):
    if self.path == "/stand":
      return self.answer(200, "text/html; charset=utf-8", PAGE.encode())
    if not self.path.startswith("/v1/"):
      return super().do_GET()
    log = self.server.logs.get(timeout=10)
    log.asked.set()
    log.held.wait(20)
    if log.error is not None:
      return self.answer(log.status, "application/json", json.dumps(log.error).encode())
    self.close_connection = True
    self.send_response(200)
    self.send_header("Content-Type", "text/plain; charset=utf-8")
    self.send_header("Transfer-Encoding", "chunked")
    self.end_headers()
    self.stream(log)

  def stream(self, log):
    gone = select.poll()
    gone.register(self.connection, select.POLLRDHUP)
    try:
      while not self.server.closing.is_set():
        if gone.poll(0):
          log.left.set()
          return
        try:
          data = log.flood() if log.flood else log.said.get(timeout=0.02)
        except queue.Empty:
          continue
        if data is END:
          self.wfile.write(b"0\r\n\r\n")
          return
        if data is CUT:
          # A reset, as a network that goes away.
          self.connection.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, struct.pack("ii", 1, 0))
          self.connection.shutdown(socket.SHUT_RDWR)
          return
        self.wfile.write(b"%x\r\n%b\r\n" % (len(data), data))
    except OSError:
      log.left.set()


@pytest.fixture
def site():
  server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Handler, directory=str(REPO)))
  server.logs, server.closing, server.daemon_threads = queue.Queue(), threading.Event(), True
  threading.Thread(target=server.serve_forever, daemon=True).start()
  yield server
  server.closing.set()
  server.shutdown()


@pytest.fixture
def sheet(site):
  """sheet(size, *logs) opens the sheet from its button over the logs given, one per read; a script error or a refusal of the
  page's own rule fails the test."""
  pytest.importorskip("playwright")
  from playwright import sync_api
  errors = []
  with sync_api.sync_playwright() as playwright:
    browser = navigation.chromium(playwright)

    def opened(size, *logs, theme="light", lang="en", page=None, options=""):
      for log in logs:
        site.logs.put(log)
      if page is None:
        page = browser.new_page(viewport={"width": size[0], "height": size[1]}, color_scheme=theme, has_touch=size == PHONE)
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.on("console", lambda said: errors.append(said.text) if "Content Security Policy" in said.text else None)
        page.goto(f"http://127.0.0.1:{site.server_address[1]}/stand")
      page.evaluate("""async ([lang, options]) => {
        const { logsSheet } = await import("/controllers/nereus-portal/static/logs.js");
        const button = document.getElementById("opener");
        document.documentElement.lang = lang;
        button.onclick = () => {
          window.sheetClosed = false;
          logsSheet(button, { name: "hello-dev", command: "nereus workload logs hello@dev", read: () => fetch("/v1/logs?follow=true"),
            ...(options === "signin" ? { signin: () => { window.signed = true; } } : {}) }).then(() => { window.sheetClosed = true; });
        };
      }""", [lang, options])
      page.locator("#opener").click()
      return page

    yield opened
    browser.close()
  assert not errors, errors


def expecting():
  from playwright import sync_api
  return sync_api.expect


def state_is(page, state, sentence):
  expect = expecting()
  expect(page.locator(".nk-logs")).to_have_attribute("data-state", state)
  expect(page.locator(".nk-logs-said")).to_have_text(sentence)


def lines_are(page, *lines):
  expecting()(page.locator(".nk-logs-line")).to_have_text(list(lines))


AT_END = "() => { const at = document.querySelector('.nk-logs-lines'); return at.scrollHeight - at.scrollTop - at.clientHeight <= 2; }"
SCROLLS = "() => { const at = document.querySelector('.nk-logs-lines'); return at.scrollHeight > at.clientHeight + 200; }"


def long_log(count=200):
  return Log().print(*[f"line {at}" for at in range(count)])


@SIZES
def test_it_reads_then_prints_each_line_as_text_and_closing_it_ends_the_read(sheet, size):
  expect = expecting()
  log = Log()
  log.held.clear()
  page = sheet(size, log)
  expect(page.get_by_role("dialog", name="Logs of hello-dev")).to_be_visible()
  state_is(page, "reading", "Reading the log…")
  log.print("listening on :8080", "", "ready").held.set()
  lines_are(page, "listening on :8080", "", "ready")
  state_is(page, "printing", "The log is running.")
  log.print("GET / 200 4ms")
  lines_are(page, "listening on :8080", "", "ready", "GET / 200 4ms")
  page.get_by_role("button", name="Close").click()
  expect(page.locator("dialog")).to_have_count(0)
  expect(page.locator("#opener")).to_be_focused()
  assert log.left.wait(10), "the read goes on after the sheet closed"


@SIZES
@pytest.mark.parametrize("way", ["escape", "answer", "removed"])
def test_the_read_ends_however_the_sheet_closes(sheet, size, way):
  log = Log()
  if way == "answer":
    log.held.clear()
  page = sheet(size, log)
  assert log.asked.wait(10)
  if way == "removed":
    state_is(page, "quiet", "Nothing printed yet.")
    page.evaluate("() => document.querySelector('dialog').remove()")
  else:
    page.keyboard.press("Escape")
  page.wait_for_function("() => window.sheetClosed")
  # Closed before the API answered: the answer that comes is left at once.
  log.held.set()
  assert log.left.wait(10), "the read goes on after the sheet closed"


@SIZES
def test_a_log_that_printed_nothing_says_so_until_the_first_line(sheet, size):
  expect = expecting()
  log = Log()
  page = sheet(size, log)
  state_is(page, "quiet", "Nothing printed yet.")
  expect(page.locator(".nk-logs-said")).to_be_visible()
  expect(page.locator(".nk-logs-state button")).to_be_hidden()
  log.print("ready")
  lines_are(page, "ready")
  state_is(page, "printing", "The log is running.")


REFUSALS = [
  (404, "NotFound", "delivery/hello-dev does not exist", "delivery/hello-dev does not exist", None),
  (409, "NotReached", "delivery/hello-dev has not reached its Environment yet: nothing to read.\n\nNext steps:\n\n  nereus delivery get hello-dev --watch\n", "delivery/hello-dev has not reached its Environment yet: nothing to read.", "Read again"),
  (409, "NoPod", "delivery/hello-dev has no started Pod yet: nothing to read.\n\nNext steps:\n\n  nereus delivery get hello-dev --watch\n", "delivery/hello-dev has no started Pod yet: nothing to read.", "Read again"),
  (409, "NotReady", "environment dev is Pending, not Ready: no kubeconfig yet.\n\nNext steps:\n\n  nereus environment get dev --watch\n", "environment dev is Pending, not Ready: no kubeconfig yet.", "Read again"),
  (409, "Refused", "the kubeconfig of environment dev, in the Secret env-kubernetes-dev/dev-kubeconfig, is not YAML: refused, nothing was read", "the kubeconfig of environment dev, in the Secret dev-kubeconfig, is not YAML: refused, nothing was read", "Read again"),
  (403, "Forbidden", "you may not logs Deliveries", "you may not logs Deliveries. Ask an administrator for access.", None),
  (503, "ReefMissing", "the delivery reef is not installed", "the delivery reef is not installed", "Read again"),
  (401, "Unauthorized", "invalid token", "Your sign-in ended", "Sign in again"),
]


@SIZES
@pytest.mark.parametrize("status,code,message,shown,step", REFUSALS, ids=[each[1] for each in REFUSALS])
def test_a_refusal_before_the_first_line_is_said_in_the_api_s_words_with_what_can_help(site, sheet, size, status, code, message, shown, step):
  expect = expecting()
  page = sheet(size, Log(status, {"error": {"code": code, "message": message}}), options="signin")
  state_is(page, "refused", shown)
  expect(page.locator(".nk-logs-said")).to_be_visible()
  button = page.locator(".nk-logs-state button")
  if step is None:
    expect(button).to_be_hidden()
    return
  expect(button).to_have_text(step)
  if step == "Sign in again":
    button.click()
    page.wait_for_function("() => window.signed === true")
    return
  site.logs.put(Log().print("ready"))
  button.focus()
  page.keyboard.press("Enter")
  lines_are(page, "ready")
  # The button went away with the refusal: the focus is on the lines, never lost.
  expect(page.locator(".nk-logs-lines")).to_be_focused()


@SIZES
def test_a_failure_after_the_first_line_is_the_stream_s_last_line_and_never_drawn_as_one(sheet, size):
  expect = expecting()
  log = Log().print("ready", '\x15{"code": "Unreadable", "message": "the logs of hello could not be read: 500 it broke"}').end()
  page = sheet(size, log)
  state_is(page, "refused", "the logs of hello could not be read: 500 it broke")
  lines_are(page, "ready")
  expect(page.locator(".nk-logs-state button")).to_have_text("Read again")


@SIZES
def test_a_stream_that_is_cut_keeps_its_lines_and_reading_again_repeats_none(site, sheet, size):
  expect = expecting()
  log = Log().print("one", "two")
  page = sheet(size, log)
  lines_are(page, "one", "two")
  log.cut()
  state_is(page, "cut", "The connection was cut.")
  lines_are(page, "one", "two")
  # The API gives the log from its start again: the lines stay until it comes, then it takes their place.
  second = Log()
  site.logs.put(second)
  page.get_by_role("button", name="Read again").click()
  state_is(page, "reading", "Reading the log…")
  lines_are(page, "one", "two")
  second.print("one", "two", "three")
  lines_are(page, "one", "two", "three")
  state_is(page, "printing", "The log is running.")
  second.end()
  state_is(page, "ended", "The log ended.")
  expect(page.get_by_role("button", name="Read again")).to_be_visible()
  # Refused this time: what was read before stays.
  site.logs.put(Log(409, {"error": {"code": "NoPod", "message": "no started Pod yet"}}))
  page.get_by_role("button", name="Read again").click()
  state_is(page, "refused", "no started Pod yet")
  lines_are(page, "one", "two", "three")
  # The API answered and what runs now printed nothing: the lines of before are not its log.
  silent = Log()
  site.logs.put(silent)
  page.get_by_role("button", name="Read again").click()
  state_is(page, "quiet", "Nothing printed yet.")
  expect(page.locator(".nk-logs-line")).to_have_count(0)
  silent.print("four")
  lines_are(page, "four")


@SIZES
def test_a_log_that_ends_with_nothing_says_so(sheet, size):
  page = sheet(size, Log().end())
  state_is(page, "ended", "It printed nothing.")


@SIZES
def test_follow_keeps_the_last_line_in_view_stops_when_the_person_scrolls_up_and_goes_on_when_asked(sheet, size):
  expect = expecting()
  log = long_log()
  page = sheet(size, log)
  follow = page.get_by_role("button", name="Follow")
  lines = page.locator(".nk-logs-lines")
  expect(page.locator(".nk-logs-line")).to_have_count(200)
  page.wait_for_function(AT_END)
  expect(follow).to_have_attribute("aria-pressed", "true")
  log.print("line 200")
  expect(page.locator(".nk-logs-line").last).to_be_in_viewport()
  # Up: it stops, and what is read stays where it is while lines come.
  lines.hover()
  page.mouse.wheel(0, -900)
  expect(follow).to_have_attribute("aria-pressed", "false")
  page.wait_for_function("() => { const top = document.querySelector('.nk-logs-lines').scrollTop; const still = window.top_ === top; window.top_ = top; return still; }", polling=200)
  held = lines.evaluate("(at) => at.scrollTop")
  log.print(*[f"later {at}" for at in range(50)])
  expect(page.locator(".nk-logs-line")).to_have_count(251)
  page.wait_for_function("(held) => document.querySelector('.nk-logs-lines').scrollTop === held", arg=held)
  # Asked: it goes to the end and follows again.
  follow.click()
  expect(follow).to_have_attribute("aria-pressed", "true")
  page.wait_for_function(AT_END)
  log.print("the last")
  expect(page.get_by_text("the last", exact=True)).to_be_in_viewport()
  # The keyboard scrolls it too, and reaching the end by hand asks for the same.
  lines.focus()
  page.keyboard.press("PageUp")
  expect(follow).to_have_attribute("aria-pressed", "false")
  page.keyboard.press("End")
  expect(follow).to_have_attribute("aria-pressed", "true")
  # Pressed while on, it stops with no scroll.
  follow.click()
  expect(follow).to_have_attribute("aria-pressed", "false")
  log.print(*[f"unseen {at}" for at in range(30)])
  expect(page.locator(".nk-logs-line")).to_have_count(282)
  expect(page.locator(".nk-logs-line").last).not_to_be_in_viewport()


@SIZES
def test_an_untrusted_line_is_text_with_no_code_no_hidden_character_and_a_bound(sheet, size):
  expect = expecting()
  log = Log().print("<img src=/v1/x onerror=\"document.title='owned'\"><script>document.title='owned'</script>", "\x1b[1;31mERROR\x1b[0m it \x1b]0;title\x07broke", "pay \u202eexe.gpj\u202c now\x00\x08", "x" * (1024 * 1024), "after")
  page = sheet(size, log)
  rows = page.locator(".nk-logs-line")
  expect(rows).to_have_count(5)
  expect(rows.nth(0)).to_have_text("<img src=/v1/x onerror=\"document.title='owned'\"><script>document.title='owned'</script>")
  expect(page.locator(".nk-logs-lines :is(img, script, a)")).to_have_count(0)
  page.wait_for_function("(wanted) => JSON.stringify([...document.querySelectorAll('.nk-logs-line')].slice(1, 3).map((each) => each.textContent)) === JSON.stringify(wanted)", arg=["ERROR it broke", "pay exe.gpj now"])
  expect(rows.nth(3).locator(".nk-logs-more")).to_have_text("… 1,044,576 more characters")
  page.wait_for_function("() => document.querySelectorAll('.nk-logs-line')[3].textContent.length < 4100")
  expect(rows.nth(4)).to_have_text("after")
  expect(page).not_to_have_title("owned")
  page.wait_for_function("() => document.documentElement.scrollWidth <= innerWidth && document.querySelector('dialog').scrollWidth <= document.querySelector('dialog').clientWidth")


@SIZES
def test_a_character_split_between_two_chunks_is_whole(sheet, size):
  log = Log()
  page = sheet(size, log)
  state_is(page, "quiet", "Nothing printed yet.")
  whole = "olá 😀 日本\n".encode()
  for at in range(len(whole)):
    log.write(whole[at:at + 1])
  lines_are(page, "olá 😀 日本")


@SIZES
def test_how_much_is_left_out_reads_in_order_after_a_line_of_right_to_left_letters(sheet, size):
  expect = expecting()
  page = sheet(size, Log().print("\u05d0" * 5000))
  expect(page.locator(".nk-logs-more")).to_have_text("… 1,000 more characters")
  # On one row, so that only the direction can put the number before its ellipsis.
  page.get_by_role("button", name="Wrap lines").click()
  page.wait_for_function("""() => {
    const text = document.querySelector(".nk-logs-more").firstChild;
    const left = (at) => {
      const range = document.createRange();
      range.setStart(text, at);
      range.setEnd(text, at + 1);
      return range.getBoundingClientRect().left;
    };
    return left(0) < left(2) && left(2) < left(text.length - 1);
  }""")


# The processor time the page's own thread took for each drawing of the log, over some of them: a machine under load makes a
# drawing late, never dearer.
DRAWN = """() => { window.drawn = 0; new MutationObserver(() => { window.drawn += 1; }).observe(document.querySelector(".nk-logs-lines pre"), { childList: true }); }"""


def cost_of_a_drawing(page, drawings=10):
  devtools = page.context.new_cdp_session(page)
  devtools.send("Performance.enable", {"timeDomain": "threadTicks"})
  page.evaluate(DRAWN)

  def spent():
    took = {each["name"]: each["value"] for each in devtools.send("Performance.getMetrics")["metrics"]}["TaskDuration"]
    return took, page.evaluate("() => window.drawn")
  before, first = spent()
  page.wait_for_function("(most) => window.drawn >= most", arg=first + drawings)
  after, last = spent()
  return (after - before) * 1000 / (last - first)


@SIZES
@pytest.mark.parametrize("line,each,kept", [("GET /orders/{at} 200 6ms", 200, 2000), ("{at} " + "wrapped " * 499, 20, 125)], ids=["short", "long"])
def test_a_fast_log_leaves_the_page_usable_and_keeps_a_bounded_number_of_lines(sheet, size, line, each, kept):
  expect = expecting()
  sent = [0]

  def flood():
    # Up to 20 thousand short lines, or 2 thousand of about 4,000 characters, a second.
    time.sleep(0.01)
    start = sent[0]
    sent[0] += each
    return "".join(line.format(at=f"{at:07}") + "\n" for at in range(start, sent[0])).encode()

  page = sheet(size, Log(flood=flood))
  expect(page.get_by_text("Older lines were dropped.")).to_have_count(1)
  cost = cost_of_a_drawing(page)
  assert cost < 250, f"a drawing took {cost:.0f} ms of the page's thread"
  # Never past the bound, whichever drawing is looked at.
  most = page.evaluate("""() => new Promise((done) => {
    let [most, looks] = [0, 0];
    new MutationObserver(() => {
      most = Math.max(most, document.querySelectorAll(".nk-logs-line").length);
      if ((looks += 1) === 5) done(most);
    }).observe(document.querySelector(".nk-logs-lines pre"), { childList: true });
  })""")
  assert kept - 5 <= most <= kept + 5
  page.wait_for_function(AT_END)
  page.get_by_role("button", name="Follow").click()
  expect(page.get_by_role("button", name="Follow")).to_have_attribute("aria-pressed", "false")
  page.get_by_role("button", name="Close").click()
  expect(page.locator("dialog")).to_have_count(0)


@SIZES
def test_what_is_read_stays_in_its_place_while_older_lines_go_away_over_it(sheet, size):
  expect = expecting()
  log = long_log(2000)
  page = sheet(size, log)
  rows = page.locator(".nk-logs-line")
  expect(rows).to_have_count(2000)
  page.wait_for_function(AT_END)
  page.get_by_role("button", name="Follow").click()
  expect(page.get_by_role("button", name="Follow")).to_have_attribute("aria-pressed", "false")
  page.evaluate("""() => {
    const top = document.querySelector(".nk-logs-lines").getBoundingClientRect().top;
    window.mark = [...document.querySelectorAll(".nk-logs-line")].find((each) => each.getBoundingClientRect().bottom > top + 20);
    window.was = window.mark.getBoundingClientRect().top;
  }""")
  log.print(*[f"later {at}" for at in range(500)])
  expect(rows.first).to_have_text("line 500")
  expect(rows.last).to_have_text("later 499")
  page.wait_for_function("() => window.mark.isConnected && Math.abs(window.mark.getBoundingClientRect().top - window.was) <= 2")


@SIZES
def test_the_keyboard_goes_round_the_sheet_and_the_focus_starts_on_the_lines(sheet, size):
  expect = expecting()
  page = sheet(size, long_log())
  expect(page.locator(".nk-logs-line")).to_have_count(200)
  expect(page.locator(".nk-logs-lines")).to_be_focused()
  for name in ["Close", "Follow", "Smaller text", "Larger text", "Wrap lines", "Show CLI command"]:
    page.keyboard.press("Tab")
    expect(page.get_by_role("button", name=name)).to_be_focused()
  page.keyboard.press("Tab")
  expect(page.locator(".nk-logs-lines")).to_be_focused()
  # The command opens over the sheet; Escape closes it alone.
  page.keyboard.press("Shift+Tab")
  page.keyboard.press("Enter")
  modal = page.get_by_role("dialog", name="CLI command")
  expect(modal.locator("pre")).to_contain_text("nereus workload logs hello@dev")
  expect(modal).to_contain_text("The portal shows the same as this command.")
  page.keyboard.press("Escape")
  expect(modal).to_have_count(0)
  expect(page.get_by_role("button", name="Show CLI command")).to_be_focused()
  page.keyboard.press("Escape")
  expect(page.locator("dialog")).to_have_count(0)
  expect(page.locator("#opener")).to_be_focused()


@SIZES
def test_a_screen_reader_hears_the_log_s_state_and_never_each_line(sheet, size):
  expect = expecting()
  log = Log()
  log.held.clear()
  page = sheet(size, log)
  lines = page.get_by_role("log", name="What it prints")
  expect(lines).to_have_attribute("aria-live", "off")
  expect(page.locator(".nk-logs [role=status]")).to_have_count(1)
  page.evaluate("""() => {
    window.heard = [];
    const said = document.querySelector(".nk-logs [role=status]");
    new MutationObserver(() => window.heard.push(said.textContent)).observe(said, { childList: true, characterData: true, subtree: true });
  }""")
  log.held.set()
  for at in range(5):
    log.print(f"line {at}")
    expect(page.locator(".nk-logs-line")).to_have_count(at + 1)
  log.cut()
  state_is(page, "cut", "The connection was cut.")
  page.wait_for_function("() => JSON.stringify(window.heard) === JSON.stringify(['The log is running.', 'The connection was cut.'])")


@SIZES
def test_the_size_and_the_wrapping_of_the_text_change_and_stay_for_the_next_log(sheet, size):
  expect = expecting()
  wide = "w" * 400
  page = sheet(size, Log().print(wide, *[f"line {at}" for at in range(100)]))
  lines = page.locator(".nk-logs-lines")
  wrap, larger, smaller = (page.get_by_role("button", name=name) for name in ("Wrap lines", "Larger text", "Smaller text"))
  expect(page.locator(".nk-logs-line")).to_have_count(101)
  # As the drawing, lines wrap until the person says otherwise.
  expect(wrap).to_have_attribute("aria-pressed", "true")
  expect(lines).to_have_css("font-size", "13px")
  page.wait_for_function("() => { const at = document.querySelector('.nk-logs-lines'); return at.scrollWidth <= at.clientWidth; }")
  wrap.click()
  expect(wrap).to_have_attribute("aria-pressed", "false")
  page.wait_for_function("() => { const at = document.querySelector('.nk-logs-lines'); return at.scrollWidth > at.clientWidth && document.documentElement.scrollWidth <= innerWidth; }")
  larger.focus()
  for _ in range(8):
    page.keyboard.press("Enter")
  expect(lines).to_have_css("font-size", "19px")
  # At its limit it says so and keeps the focus.
  expect(larger).to_have_attribute("aria-disabled", "true")
  expect(larger).to_be_focused()
  # The last line stays in view through it all.
  page.wait_for_function(AT_END)
  expect(page.get_by_role("button", name="Follow")).to_have_attribute("aria-pressed", "true")
  smaller.click()
  expect(lines).to_have_css("font-size", "18px")
  expect(larger).to_have_attribute("aria-disabled", "false")
  page.keyboard.press("Escape")
  expect(page.locator("dialog")).to_have_count(0)
  page.reload()
  sheet(size, Log().print("ready"), page=page)
  expect(page.locator(".nk-logs-lines")).to_have_css("font-size", "18px")
  expect(page.get_by_role("button", name="Wrap lines")).to_have_attribute("aria-pressed", "false")


@SIZES
@pytest.mark.parametrize("lang", ["en", "pt-BR"])
def test_the_controls_stand_on_one_line_a_finger_wide_on_a_phone_in_both_languages(sheet, size, lang):
  expect = expecting()
  page = sheet(size, Log().print("ready").end(), lang=lang)
  words = {"en": ("Logs of hello-dev", "Follow", "The log ended.", "Read again", "Show CLI command"), "pt-BR": ("Logs de hello-dev", "Seguir", "O log terminou.", "Ler de novo", "Mostrar o comando da CLI")}[lang]
  expect(page.get_by_role("heading", name=words[0])).to_be_visible()
  state_is(page, "ended", words[2])
  for name in (words[1], words[3], words[4]):
    expect(page.get_by_role("button", name=name)).to_be_visible()
  page.wait_for_function("""(least) => {
    const bar = [...document.querySelectorAll(".nk-logs-bar button")].map((each) => each.getBoundingClientRect());
    const all = [...document.querySelectorAll("dialog button")].filter((each) => each.getClientRects().length).map((each) => each.getBoundingClientRect());
    const middle = (each) => Math.round(each.top + each.height / 2);
    return bar.length === 5 && bar.every((each) => Math.abs(middle(each) - middle(bar[0])) <= 1) && all.every((each) => each.height >= least && each.width >= least && each.right <= innerWidth);
  }""", arg=44 if size == PHONE else 32)


CONTRAST = """() => {
  const canvas = document.createElement("canvas").getContext("2d", { willReadFrequently: true });
  const rgb = (color) => { canvas.clearRect(0, 0, 1, 1); canvas.fillStyle = color; canvas.fillRect(0, 0, 1, 1); return [...canvas.getImageData(0, 0, 1, 1).data]; };
  const light = (color) => rgb(color).slice(0, 3).map((each) => each / 255).map((each) => (each <= 0.04045 ? each / 12.92 : ((each + 0.055) / 1.055) ** 2.4)).reduce((sum, each, at) => sum + each * [0.2126, 0.7152, 0.0722][at], 0);
  const under = light(getComputedStyle(document.querySelector(".nk-logs-box")).backgroundColor);
  return [".nk-logs-line", ".nk-logs-more", ".nk-logs-note", ".nk-logs-said"].every((name) => {
    const over = light(getComputedStyle(document.querySelector(name)).color);
    return (Math.max(over, under) + 0.05) / (Math.min(over, under) + 0.05) >= 4.5;
  });
}"""


@SIZES
@pytest.mark.parametrize("theme", ["light", "dark"])
def test_every_word_of_it_is_read_in_light_and_in_dark(sheet, size, theme):
  expect = expecting()
  log = Log().print("y" * 5000)
  page = sheet(size, log, theme=theme)
  expect(page.locator("html")).to_have_attribute("data-theme-shown", theme)
  expect(page.locator(".nk-logs-more")).to_have_count(1)
  log.cut()
  state_is(page, "cut", "The connection was cut.")
  page.wait_for_function(CONTRAST)


@SIZES
@pytest.mark.parametrize("theme", ["light", "dark"])
def test_the_entry_shows_each_state_and_opens_the_sheet(sheet, site, size, theme):
  expect = expecting()
  page = sheet(size, Log().print("ready"), theme=theme)
  # The entry's page writes its own script, as every entry's: it is served with no rule against one.
  page.route("**/nds/components/logs/index.html*", lambda route: route.fulfill(body=(REPO / "nds/components/logs/index.html").read_text(), content_type="text/html"))
  page.goto(f"http://127.0.0.1:{site.server_address[1]}/nds/components/logs/index.html?theme={theme}")
  for state in ["reading", "printing", "quiet", "refused", "cut", "ended"]:
    expect(page.locator(f'[data-nds-state="{state}"] .nk-logs')).to_have_attribute("data-state", state)
  page.wait_for_function("() => document.documentElement.scrollWidth <= innerWidth")
  page.locator("#nds-open").click()
  expect(page.locator("dialog .nk-logs-line").first).to_have_text("listening on :8080")
