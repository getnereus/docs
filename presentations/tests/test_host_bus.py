"""No browser of this suite connects to a D-Bus of the machine (#3835, conftest.py): on a machine whose session bus, system
bus and accessibility bus accept a connection and never answer it, a browser still opens its first page, and no bus saw a
connection. Without conftest.py that browser never answers `new_page()`: its main thread waits in `dbus_bus_register`,
under the accessibility bridge the first window starts. The silent bus is the sure form of what the machine's own buses
do to one browser in some thousands. Skips when there is no browser."""
import os
import pathlib
import select
import signal
import socket
import subprocess
import sys
import tempfile
import threading

import pytest

HERE = pathlib.Path(__file__).resolve().parent
# A browser opens its page in about a second; this is the limit for the whole inner run on a loaded machine, pytest's start included.
LIMIT = 60


def load(name, path):
  import importlib.machinery
  import importlib.util
  loader = importlib.machinery.SourceFileLoader(name, str(path))
  module = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
  loader.exec_module(module)
  return module


class SilentBus:
  """A bus that accepts every connection, counts it and never answers."""

  def __init__(self, path):
    self.address = f"unix:path={path}"
    self.clients = []
    self.listener = socket.socket(socket.AF_UNIX)
    self.listener.bind(str(path))
    self.listener.listen(64)
    threading.Thread(target=self.accept, daemon=True).start()

  def accept(self):
    while True:
      try:
        self.clients.append(self.listener.accept()[0])
      except OSError:
        return

  def close(self):
    # shutdown wakes the thread in accept(); close alone leaves it there.
    self.listener.shutdown(socket.SHUT_RDWR)
    self.listener.close()
    for client in self.clients:
      client.close()


def test_a_browser_opens_a_page():
  """The run the test below starts on a machine whose buses never answer; here, on this machine's."""
  pytest.importorskip("playwright")
  from playwright import sync_api
  navigation = load("portal_navigation_browser", HERE / "test_portal_navigation_browser.py")
  with sync_api.sync_playwright() as playwright:
    browser = navigation.chromium(playwright)
    page = browser.new_context().new_page()
    page.goto("about:blank")
    sync_api.expect(page).to_have_url("about:blank")
    browser.close()


# The variable each bus's address is read from.
BUSES = {"session": "DBUS_SESSION_BUS_ADDRESS", "system": "DBUS_SYSTEM_BUS_ADDRESS", "accessibility": "AT_SPI_BUS_ADDRESS"}


def descendants(pid):
  """The processes under pid, by /proc: Playwright starts the browser in a session of its own, so a group's kill misses it."""
  children = {}
  for entry in pathlib.Path("/proc").iterdir():
    if entry.name.isdigit():
      try:
        stat = (entry / "stat").read_text()
      except OSError:
        continue
      children.setdefault(int(stat.rsplit(")", 1)[1].split()[1]), []).append(int(entry.name))
  found, todo = [], [pid]
  while todo:
    for child in children.get(todo.pop(), []):
      found.append(child)
      todo.append(child)
  return found


def kill_tree(pid, wait=10):
  """Kills pid and the descendants it has now, each through a descriptor taken before any kill, so never a process that
  took a dead one's number; returns the ones still alive after `wait` seconds."""
  held = {}
  for each in [pid, *descendants(pid)]:
    try:
      held[os.pidfd_open(each)] = each
    except OSError:
      pass
  for descriptor in held:
    try:
      signal.pidfd_send_signal(descriptor, signal.SIGKILL)
    except OSError:
      pass
  alive = dict(held)
  # A process's descriptor reads as ready once it is dead, a zombie included.
  while alive:
    ready = select.select(list(alive), [], [], wait)[0]
    if not ready:
      break
    for descriptor in ready:
      del alive[descriptor]
  left = sorted(alive.values())
  for descriptor in held:
    os.close(descriptor)
  return sorted(held.values()), left


def test_a_bus_of_the_machine_that_never_answers_holds_no_browser_and_none_reaches_it():
  pytest.importorskip("playwright")
  with tempfile.TemporaryDirectory(prefix="bus-") as folder:
    buses = {name: SilentBus(pathlib.Path(folder) / name) for name in BUSES}
    env = {key: value for key, value in os.environ.items() if not key.startswith("PYTEST_")}
    for name, variable in BUSES.items():
      env[variable] = buses[name].address
    command = [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", f"{pathlib.Path(__file__).name}::test_a_browser_opens_a_page"]
    inner = subprocess.Popen(command, cwd=HERE, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    try:
      output = inner.communicate(timeout=LIMIT)[0]
    except subprocess.TimeoutExpired:
      # Past the limit the run goes with its driver and its browser, and with nothing else.
      killed, left = kill_tree(inner.pid)
      output = inner.communicate()[0]
      reached = {name: len(bus.clients) for name, bus in buses.items()}
      pytest.fail(f"the browser opened no page in {LIMIT} s on a machine whose buses never answer; connections they saw: {reached}; "
                  f"killed {len(killed)} processes of the run {killed}, still alive: {left}\n{output}")
    finally:
      reached = {name: len(bus.clients) for name, bus in buses.items()}
      for bus in buses.values():
        bus.close()
  assert inner.returncode == 0 and "1 passed" in output, output
  assert reached == {name: 0 for name in BUSES}
