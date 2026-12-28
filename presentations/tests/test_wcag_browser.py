"""The check of WCAG 2.2 AA itself (#4596, wcag.py), on small pages of its own: a text of low contrast and a button with no
name are refused and named, inside a shadow root too and under a CSP that refuses scripts; a listed kind of element passes on
any picture, and another of the same rule does not; what axe-core is unsure of is counted, never refused; and `matches` asks it
of every screen it takes a picture of. Skips when there is no browser."""
import importlib.machinery
import importlib.util
import pathlib

import pytest
import wcag

HERE = pathlib.Path(__file__).resolve().parent
SCREEN = "home-390x844-light"
LISTED = "color-contrast/p#faint(#cccccc-on-#ffffff) #1\nbutton-name/button#mute #1\n"
HEAD = """<!DOCTYPE html><html lang="en"><head><title>Home</title>
<meta http-equiv="Content-Security-Policy" content="script-src 'none'"><style>button { width: 40px; height: 40px }</style></head><body style="background: #fff; color: #000"><main>"""
GOOD = f"{HEAD}<p>Ready</p><button>Save</button></main></body></html>"
BAD = f'{HEAD}<p id="faint" style="color: #ccc">Ready</p><button id="mute"></button></main></body></html>'
SHADOW = f'{HEAD}<div id="host"><template shadowrootmode="open"><button class="mute"></button></template></div></main></body></html>'
SMALL = f"{HEAD}" + '<button aria-label="{0}" style="width: 10px; height: 10px; padding: 0; border: 0">{0}</button>'.format("x") * 3 + "</main></body></html>"
UNSURE = f'{HEAD}<p style="background: linear-gradient(#fff, #000); color: #777">Ready</p></main></body></html>'


def load(name, path):
  loader = importlib.machinery.SourceFileLoader(name, str(path))
  module = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
  loader.exec_module(module)
  return module


@pytest.fixture
def page():
  pytest.importorskip("playwright")
  from playwright import sync_api
  chromium = load("portal_navigation_browser", HERE / "test_portal_navigation_browser.py").chromium
  with sync_api.sync_playwright() as playwright:
    browser = chromium(playwright)
    yield browser.new_page(viewport={"width": 390, "height": 844})
    browser.close()


@pytest.fixture(autouse=True)
def apart(monkeypatch):
  """What these pages count is no screen's: it stays out of the run's report and of the folder of a recording run."""
  monkeypatch.setattr(wcag, "SEEN", {})
  monkeypatch.delenv(wcag.RECORD, raising=False)


def test_a_text_of_low_contrast_and_a_button_with_no_name_are_refused_and_named(page):
  page.set_content(BAD)
  said = wcag.broken(page, SCREEN, "")
  for words in (SCREEN, "color-contrast", "#faint", "insufficient color contrast", "button-name", "#mute", "discernible text"):
    assert words in said, said


def test_a_screen_that_follows_the_rules_passes(page):
  page.set_content(GOOD)
  assert wcag.broken(page, SCREEN, "") == ""


def test_a_button_in_a_shadow_root_is_asked_too(page):
  page.set_content(SHADOW)
  said = wcag.broken(page, SCREEN, "")
  assert "button-name" in said and "#host button" in said, said


def test_the_target_size_of_wcag_2_2_is_asked(page):
  page.set_content(SMALL)
  assert "target-size" in wcag.broken(page, SCREEN, "")


def test_a_listed_kind_passes_on_any_picture_and_another_of_the_same_rule_does_not(page):
  page.set_content(BAD)
  assert wcag.broken(page, SCREEN, LISTED) == wcag.broken(page, "new-390x844-dark", LISTED) == ""
  page.set_content(BAD.replace("<button", '<button class="second"></button><button'))
  said = wcag.broken(page, SCREEN, LISTED)
  assert "[button.second]" in said and "button#mute" not in said and "color-contrast" not in said, said


def test_a_listed_text_in_other_colors_is_another_failure(page):
  page.set_content(BAD.replace("#ccc", "#ddd"))
  said = wcag.broken(page, SCREEN, LISTED)
  assert "p#faint(#dddddd-on-#ffffff)" in said and "fix the shared piece, or ask the owner" in said, said


def test_a_picture_asked_twice_keeps_what_failed_the_first_time(page):
  page.set_content(BAD)
  wcag.broken(page, SCREEN, LISTED)
  page.set_content(GOOD)
  wcag.broken(page, SCREEN, LISTED)
  assert "button-name/button#mute" in wcag.SEEN[SCREEN]["failed"]


def test_every_element_that_is_new_is_named(page):
  page.set_content(GOOD.replace("<button>", "".join(f'<button id="b{number}"></button>' for number in range(43)) + "<button>"))
  said = wcag.broken(page, SCREEN, "button-name/button#b0 #1\n")
  assert [number for number in range(43) if f"[button#b{number}]" not in said] == [0]


@pytest.mark.parametrize(("html", "kind"), [
  ('<button id="save" class="b a"></button>', "button#save"),
  ('<button class="b a" data-id="ana"></button>', "button.a.b"),
  ('<div class="row"><p><button data-row="7" data-act="open"></button></p></div>', "div.row>button[data-act][data-row]"),
  ('<div class="host"><template shadowrootmode="open"><button class="run"></button></template></div>', "div>button.run"),
  ('<div class="host"><template shadowrootmode="open"><button class="nk-button run"></button></template></div>', "button.nk-button.run"),
  ('<div class="host"><template shadowrootmode="open"><p><button></button></p></template></div>', "div.host>button"),
])
def test_an_element_s_kind_is_its_own_and_never_where_it_stands(page, html, kind):
  page.set_content(f"{HEAD}{html}</main></body></html>")
  wcag.broken(page, SCREEN, "")
  assert wcag.SEEN[SCREEN]["failed"] == {f"button-name/{kind}": 1}


def test_a_rule_of_axe_that_crashed_fails_the_test(page):
  page.set_content(GOOD)
  page.evaluate(wcag.source())
  page.evaluate("""() => {
    const run = window.axe.run;
    window.axe.run = (...given) => run(...given).then((answer) => {
      answer.incomplete.push({ id: "button-name", nodes: [{ any: [], all: [], none: [{ id: "error-occurred", data: { message: "it broke" } }] }] });
      return answer;
    });
  }""")
  with pytest.raises(pytest.fail.Exception, match="button-name: it broke"):
    wcag.broken(page, SCREEN, "")


def test_what_axe_is_unsure_of_is_counted_and_never_refused(page):
  page.set_content(UNSURE)
  assert wcag.broken(page, SCREEN, "") == ""
  assert wcag.SEEN[SCREEN]["unsure"] == {"color-contrast": 1}


@pytest.mark.parametrize("picture", ["", "home: 12 pixels differ"])
def test_the_picture_s_comparison_asks_it_and_says_both(page, monkeypatch, picture):
  baseline = load("approvals_baseline_browser", HERE / "test_approvals_baseline_browser.py")
  monkeypatch.setattr(baseline, "pictured", lambda page, name: picture)
  page.set_content(BAD)
  with pytest.raises(pytest.fail.Exception) as failure:
    baseline.matches(page, SCREEN)
  assert "button-name" in str(failure.value) and picture in str(failure.value)
