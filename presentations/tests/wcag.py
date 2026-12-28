"""WCAG 2.2 AA, asked with axe-core of every screen a test takes a picture of (#4596, the ADR "The portal follows WCAG 2.2 AA").
`matches` (test_approvals_baseline_browser.py) calls broken() on the page it has just compared, so a screen with a picture in
baselines/ is asked with no list of its own, at each size and scheme it has, and the portal starts no second time.

What fails today is in scripts/checks/wcag-allowlist, one line per rule and kind of element (KIND). Such an element passes on
any picture, a new one too; any other failure is refused. A line nothing fails any more is refused by a whole run alone, one
that asked every picture and passed: a run of one file says nothing of it.

What axe-core answers as incomplete, it could not be sure: the run's last lines count it, and it fails nothing. A rule of
axe-core that crashed also comes as incomplete, and fails the test. axe-core finds a part of the failures: the rest is looked
at by hand.

axe-core comes from scripts/checks/axe-core, pinned by version and sha256. It is evaluated in the page through the browser's
debugger, since the portal's CSP refuses a script tag, once per page. A document inside a frame is another page, and is not
asked here.

NEREUS_WCAG_RECORD=<folder> only records: each picture's failures go to <folder>/<picture>.json and none is refused. Then
`uv run --with pytest python docs/presentations/tests/wcag.py <folder>` prints the lines of the allowlist and, on stderr, the
count by rule. conftest.py registers this module as a plugin, for the end of a run."""
import collections
import functools
import json
import os
import pathlib
import re
import subprocess
import sys
import time

import compared
import pytest

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parents[2]
ALLOWLIST = "scripts/checks/wcag-allowlist"
FETCH = REPO / "scripts" / "checks" / "axe-core"
RECORD = "NEREUS_WCAG_RECORD"
# The rules of level A and AA of WCAG 2.0, 2.1 and 2.2, which has no new rule of level A that axe-core can ask.
TAGS = ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"]
LINE = re.compile(r"(?P<key>[a-z0-9-]+/[^\s:(]*[#.\[][^\s:(]*(?:\([^\s:]*\))?) #\d+(?: .*)?")
# What an element is, wherever it stands: its tag with its id, or with its classes; the classes of one screen alone (none of the
# kit's, nk-) come after the element of its shadow root. With neither, its tag and data attributes come after the nearest
# element around it that has one. A contrast adds its two colors. No position, no selector: they move with what is around.
KIND = """(element, colors) => {
  const up = (node) => node.parentElement || (node.getRootNode().host ?? null);
  const own = (node) => {
    const tag = node.localName;
    if (node.id) return `${tag}#${node.id}`;
    const classes = [...node.classList].sort();
    if (!classes.length) return "";
    const host = node.getRootNode().host;
    return `${host && !classes.some((each) => each.startsWith("nk-")) ? `${host.localName}>` : ""}${tag}.${classes.join(".")}`;
  };
  let kind = own(element);
  if (!kind) {
    let around = up(element);
    while (around && !own(around)) around = up(around);
    const data = element.getAttributeNames().filter((each) => each.startsWith("data-")).sort();
    kind = `${around ? `${own(around)}>` : ""}${element.localName}${data.map((each) => `[${each}]`).join("")}`;
  }
  return colors ? `${kind}(${colors.fgColor}-on-${colors.bgColor})` : kind;
}"""
# Of what axe-core preloads, only the media: no rule of TAGS reads the stylesheets it would request, and a test may count requests.
ASK = """async (tags) => {
  const kind = """ + KIND + """;
  const { violations, incomplete } = await window.axe.run(document, {
    runOnly: { type: "tag", values: tags }, resultTypes: ["violations", "incomplete"], elementRef: true, iframes: false, preload: { assets: ["media"] },
  });
  const checks = ({ any, all, none }) => [...any, ...all, ...none];
  return {
    failed: violations.map(({ id, help, helpUrl, nodes }) => ({
      id, help, helpUrl, nodes: nodes.map((node) => ({
        target: node.target.flat(Infinity).join(" "), html: node.html, failureSummary: node.failureSummary,
        kind: kind(node.element, checks(node).map(({ data }) => data).find((data) => data && data.fgColor)),
      })),
    })),
    unsure: Object.fromEntries(incomplete.map(({ id, nodes }) => [id, nodes.length])),
    crashed: incomplete.flatMap(({ id, nodes }) => nodes.flatMap(checks).filter((check) => check.id === "error-occurred")
      .map(({ data }) => `${id}: ${(data && data.message) || "no message"}`)),
  };
}"""
# The allowlist's lines a whole run found nothing to fail; what a whole run is, compared.py says.
UNFAILED = pytest.StashKey[list[str]]()
# What this process asked: {picture: {"failed": {"<rule>/<kind>": elements}, "unsure": {rule: elements}, "seconds": what asking took}}.
SEEN: dict[str, dict] = {}


def read(text: str) -> frozenset[str]:
  """The allowlist's lines, each `<rule>/<kind>`."""
  lines: set[str] = set()
  for number, line in enumerate(text.splitlines(), 1):
    if not line.strip() or line.startswith("# ") or line == "#":
      continue
    match = LINE.fullmatch(line)
    if not match:
      raise ValueError(f"{ALLOWLIST}, line {number}: {line!r} is not `<rule>/<kind> #<issue>`, the kind with an id, a class or a data attribute")
    if match["key"] in lines:
      raise ValueError(f"{ALLOWLIST}, line {number}: {match['key']} is written twice")
    lines.add(match["key"])
  return frozenset(lines)


@functools.cache
def allowed() -> frozenset[str]:
  return read((REPO / ALLOWLIST).read_text())


@functools.cache
def source() -> str:
  """axe-core's script; the fetch answers from its cache, with no network."""
  fetched = subprocess.run([str(FETCH)], capture_output=True, text=True, timeout=300)
  if fetched.returncode:
    pytest.fail(f"no axe-core: run scripts/checks/axe-core once, with a network (these tests have none)\n{fetched.stderr}")
  return pathlib.Path(fetched.stdout.strip()).read_text()


def ask(page) -> dict:
  """axe-core's answer for the page."""
  if not page.evaluate("() => Boolean(window.axe)"):
    page.evaluate(source())
  answer = page.evaluate(ASK, TAGS)
  if answer["crashed"]:
    pytest.fail("axe-core could not finish, so the screen was not asked: " + "; ".join(answer["crashed"]))
  return answer


def elements(count: int) -> str:
  return f"{count} element{'' if count == 1 else 's'}"


def described(rule: dict, nodes: list[dict]) -> str:
  """A rule the screen breaks: each element and its kind, and how to fix it, said once for the elements it is the same for."""
  lines = [f"  {rule['id']}: {elements(len(nodes))}. {rule['help']} ({rule['helpUrl']})"]
  fixes = collections.defaultdict(list)
  for node in nodes:
    fixes[node["failureSummary"]].append(node)
  for fix, same in fixes.items():
    lines += [f"    {node['target']} [{node['kind']}]" for node in same]
    lines += [f"      {same[0]['html'][:200]}", "      " + fix.replace("\n", "\n      ")]
  return "\n".join(lines)


def broken(page, name: str, listed: str | None = None) -> str:
  """What the screen of baselines/<name>.png breaks that the allowlist (its text, the repository's by default) does not hold; ""
  for nothing."""
  began = time.monotonic()
  answer = ask(page)
  seconds = time.monotonic() - began
  failed = collections.Counter(f"{rule['id']}/{node['kind']}" for rule in answer["failed"] for node in rule["nodes"])
  note(name, {"failed": dict(failed), "unsure": answer["unsure"], "seconds": seconds})
  if folder := os.environ.get(RECORD):
    pathlib.Path(folder).mkdir(parents=True, exist_ok=True)
    (pathlib.Path(folder) / f"{name}.json").write_text(json.dumps({"name": name, **SEEN[name], "rules": answer["failed"]}, indent=1))
    return ""
  known = allowed() if listed is None else read(listed)
  said = []
  for rule in answer["failed"]:
    if new := [node for node in rule["nodes"] if f"{rule['id']}/{node['kind']}" not in known]:
      said.append(described(rule, new))
  if said:
    said = [f"{name}: the screen breaks WCAG 2.2 AA (nds/guidelines/accessibility says what a screen must do):", *said,
            f"  Fix it: {ALLOWLIST} holds what failed before the check, and takes no new line.",
            "  An old failure whose colors or classes this change moved comes as a new one: fix the shared piece, or ask the owner."]
  return "\n".join(said)


def note(name: str, seen: dict) -> None:
  """Keeps what a picture answered, with what it answered before: a test may ask one twice, and two workers may ask the same."""
  before = SEEN.get(name, {"failed": {}, "unsure": {}, "seconds": 0})
  SEEN[name] = {what: {key: max(before[what].get(key, 0), seen[what].get(key, 0)) for key in {**before[what], **seen[what]}} for what in ("failed", "unsure")}
  SEEN[name]["seconds"] = before["seconds"] + seen["seconds"]


def by_rule(failed: dict[str, int]) -> collections.Counter:
  count = collections.Counter()
  for key, number in failed.items():
    count[key.partition("/")[0]] += number
  return count


def total(pictures: dict[str, dict], what: str) -> list[str]:
  """`<rule>: <n> elements on <m> pictures`, the most common first."""
  count, on = collections.Counter(), collections.Counter()
  for seen in pictures.values():
    rules = by_rule(seen[what])
    count.update(rules)
    on.update(rules.keys())
  return [f"{rule}: {elements(number)} on {on[rule]} pictures" for rule, number in count.most_common()]


def unfailed(pictures: set[str], listed: frozenset[str]) -> list[str]:
  """The allowlist's lines nothing fails any more, once every picture was asked; none before."""
  if not pictures or not pictures <= SEEN.keys():
    return []
  return sorted(listed - {key for seen in SEEN.values() for key in seen["failed"]})


@pytest.hookimpl(optionalhook=True)
def pytest_testnodedown(node) -> None:
  for name, seen in getattr(node, "workeroutput", {}).get("wcag", {}).items():
    note(name, seen)


def pytest_sessionfinish(session: pytest.Session, exitstatus: int) -> None:
  output = getattr(session.config, "workeroutput", None)
  if output is not None:
    output["wcag"] = SEEN
    return
  if exitstatus != pytest.ExitCode.OK or os.environ.get(RECORD) or not compared.whole(session.config):
    return
  pictures = {path.stem for path in (HERE / "baselines").glob("*.png") if not path.name.endswith((".actual.png", ".diff.png"))}
  if lines := unfailed(pictures, allowed()):
    session.config.stash[UNFAILED] = lines
    session.exitstatus = pytest.ExitCode.TESTS_FAILED


def pytest_terminal_summary(terminalreporter) -> None:
  # `FAIL:` is the line scripts/checks/checks counts and keeps as the first failure.
  for line in terminalreporter.config.stash.get(UNFAILED, []):
    terminalreporter.write_line(f"FAIL: {ALLOWLIST}: {line}: nothing fails it any more: take its line out")
  if not SEEN:
    return
  judged = f"recorded in {os.environ[RECORD]}, none refused" if os.environ.get(RECORD) else f"what is not in {ALLOWLIST} refused"
  terminalreporter.write_line(f"WCAG 2.2 AA: {len(SEEN)} pictures asked in {sum(seen['seconds'] for seen in SEEN.values()):.0f} s of the workers' time; what fails, {judged}: {'; '.join(total(SEEN, 'failed')) or 'nothing'}")
  terminalreporter.write_line(f"WCAG 2.2 AA: axe-core is unsure of, for a person to look at: {'; '.join(total(SEEN, 'unsure')) or 'nothing'}")


def main(arguments: list[str]) -> None:
  """Prints the allowlist's lines of a recording run's folder, and the count by rule on stderr."""
  if len(arguments) != 1 or not pathlib.Path(arguments[0]).is_dir():
    sys.exit(f"Usage: wcag.py <folder>, one that a run with {RECORD}=<folder> wrote")
  pictures = {seen["name"]: seen for seen in (json.loads(path.read_text()) for path in pathlib.Path(arguments[0]).glob("*.json"))}
  print(*(f"{key} #4597" for key in sorted({key for seen in pictures.values() for key in seen["failed"]})), sep="\n")
  print(f"{len(pictures)} pictures", *total(pictures, "failed"), sep="\n", file=sys.stderr)


if __name__ == "__main__":
  main(sys.argv[1:])
