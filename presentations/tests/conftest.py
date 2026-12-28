"""No browser of these tests connects to a D-Bus of the machine: the session bus, the system bus or the accessibility bus (#3835).

Chromium connects to the session bus and to the system bus as it starts, on a thread of its own, and its main thread
registers on the accessibility bus when the first window, the first page a test opens, starts the accessibility bridge.
Now and then (1 start in some 3400 on a loaded machine, inside `scripts/checks/loopback`, where the session bus and the
system bus refuse the browser, which is root there) the two threads stop for good, each waiting for a mutex of libdbus:
the main thread in `atk_bridge_adaptor_init` > `atspi_get_a11y_bus` > `dbus_bus_register` >
`dbus_connection_send_with_reply_and_block`, the D-Bus thread in `dbus_bus_register`. A bus that accepts the connection
and never answers stops the main thread at the same place every time. It then answers nothing: Playwright gives
`new_page()` no timeout, and the test stood for the whole 300 s of pytest-timeout before any page of the portal opened.

Every worker of every run imports this file before a browser starts, however the tests were started (`make
test-integration-browser`, a file under `pytest` alone), and the driver and its browsers inherit the environment. The three
addresses name a file that is no socket, which refuses the connection at once (strace: every connect to it is
ECONNREFUSED, and none to another bus): there is no answer to wait for, the browser logs that it has no bus and goes on,
the same on every machine. The accessibility bus needs its own variable: without it libatspi reads the address from the
X11 property AT_SPI_BUS when DISPLAY is set, and connects. The browser still opens the X11 display itself, which is no
D-Bus. The tests read roles and names from Chromium's own accessibility tree, which needs no bus.
test_host_bus.py holds it.

Nor does a browser see a font the person installed (#3990): fontconfig reads fonts.conf, beside this file, which offers the
distribution's fonts alone, so a screenshot baseline is the same on a machine with Consolas or a Nerd Font and on one without.
test_host_fonts.py holds it.

A whole run that passes fails when baselines/ holds a picture no test compared (#4014): compared.py, whose hooks pytest reads
from here.

A merge round runs one case of each browser test function (#4626): one_case.py, whose hook pytest reads from here.

A test on still_page that fails says what its page was at (#4411): page_state.py, whose hook pytest reads from here.

Every screen a test takes a picture of is asked WCAG 2.2 AA (#4596): wcag.py, a plugin for the lines at the end of a run."""
import os
import pathlib

import wcag
from compared import pytest_sessionfinish, pytest_terminal_summary, pytest_testnodedown  # noqa: F401
from one_case import pytest_collection_modifyitems  # noqa: F401
from page_state import pytest_runtest_makereport  # noqa: F401


def pytest_configure(config):
  config.pluginmanager.register(wcag, "wcag")


# Refused at once (ECONNREFUSED), with no daemon to wait for.
NO_BUS = "unix:path=/dev/null"

os.environ["DBUS_SESSION_BUS_ADDRESS"] = NO_BUS
os.environ["DBUS_SYSTEM_BUS_ADDRESS"] = NO_BUS
os.environ["AT_SPI_BUS_ADDRESS"] = NO_BUS
os.environ["FONTCONFIG_FILE"] = str(pathlib.Path(__file__).resolve().parent / "fonts.conf")
