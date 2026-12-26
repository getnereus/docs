"""What a page of the portal was at when its test failed (#4411): a wait that ends after 30 s names only the element that did
not come, and the same words stand for a portal that never started, a screen still loading and a read with no answer. The
still_page fixture watches each page it opens and, when its test fails, prints what it saw, which pytest shows under
"Captured stdout teardown". conftest.py takes the hook from here."""
import time
import urllib.parse

import pytest

FAILED = pytest.StashKey[bool]()
# How long the page has to answer: one whose main thread is stuck never does.
ANSWER_MS = 5000
NOW = """() => {
  const main = document.querySelector("main");
  const reason = document.getElementById("reason");
  return {
    address: window.location.pathname + window.location.hash,
    screens: main ? [...main.children].filter((each) => each.id && each.checkVisibility()).map((each) => each.id) : [],
    reason: reason && reason.checkVisibility() ? reason.textContent : "",
    loading: [...document.querySelectorAll("[data-loading]")].map((each) => `${each.id || each.tagName}${each.checkVisibility() ? "" : " (hidden)"}`),
    online: navigator.onLine,
  };
}"""


@pytest.hookimpl(wrapper=True)
def pytest_runtest_makereport(item, call):
  report = yield
  if report.when == "call":
    item.stash[FAILED] = report.failed
  return report


def failed(node) -> bool:
  """Whether the test's own body failed, for a fixture that is ending."""
  return node.stash.get(FAILED, False)


def named(request) -> str:
  url = urllib.parse.urlsplit(request.url)
  return f"{request.method} {url.path}{'?' + url.query if url.query else ''}"


class Watch:
  """The requests, the errors and the warnings of a page, from the moment it is made; said() is the text."""

  def __init__(self, page):
    self.page, self.began, self.waiting, self.lost, self.refused, self.console = page, time.monotonic(), {}, [], [], []
    self.last = "none"
    page.on("request", self.asked)
    page.on("requestfinished", lambda request: self.waiting.pop(request, None))
    page.on("requestfailed", self.dropped)
    page.on("response", lambda response: self.refused.append(f"{response.status} {named(response.request)}") if response.status >= 400 else None)
    page.on("console", lambda message: self.console.append(message.text) if message.type in ("error", "warning") else None)
    page.on("pageerror", lambda error: self.console.append(f"uncaught: {error}"))

  def at(self) -> str:
    return f"{time.monotonic() - self.began:.1f} s"

  def asked(self, request):
    self.waiting[request] = self.at()
    self.last = f"{named(request)}, asked at {self.at()}"

  def dropped(self, request):
    self.waiting.pop(request, None)
    self.lost.append(f"{named(request)}: {request.failure}, at {self.at()}")

  def said(self) -> str:
    try:
      now = self.page.locator("html").evaluate(NOW, timeout=ANSWER_MS)
    except Exception as error:
      now = {"the page did not answer": str(error).splitlines()[0]}
    rows = {
      **now,
      "requests with no answer": [f"{named(request)}, asked at {at}" for request, at in self.waiting.items()],
      "requests that failed": self.lost,
      "answers of 400 and above": self.refused,
      "last request": self.last,
      "console": self.console,
    }
    return "\n".join([f"the page at the failure, {self.at()} after it was made:", *(f"  {name}: {value}" for name, value in rows.items())])
