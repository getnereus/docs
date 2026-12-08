# Checks

Read this before a pull request when `scripts/checks/which` prints more than `make docs-build`, when adding a folder, a check or a scene, and when reporting a test run. The rules in one line each: [Rules](rules.md).

## Which test level runs when

Installing the real tools makes a check slow, so the everyday checks use none (owner, 2026-11-12 and 2026-11-13, #1420, #1424).

| Level | What it proves | Command | When |
|---|---|---|---|
| Unit | functions, CLI parsing, the reference Nereids' code | `make checks` | before every PR |
| Core | the API, the Reefs, the Mandates, thetis, the CLI, conformance, with a reference Nereid in place of every tool, and the Reefs no tool serves (catalog, tenancy) | `make scene-core` (about 6 minutes) | before a PR that touches a cluster |
| Contract | a tool's Nereid against a fake of its tool's API, no cluster | `make contract NEREID=<name>` (`openbao` today, #1422) | only when the owner asks |
| Integration | the real tools together: `make scene`, `make scene-idp`, `make scene-helm`, each Reef's scene (`make help` marks them) | `make scene-<name>` | only on the owner's word |

A Reef a tool serves joins the core once it has a reference Nereid (#1502); until then its scene stays whole as integration. A release branch runs `make scene-core FROM=ghcr` (#1464).

## Before a PR

Run what `scripts/checks/which` prints (#1378), all locally:

- **Markdown files only:** `make docs-build` alone (owner, 2026-11-23: no test reads them).
- **Anything else:** `make checks`: lint, test, deck-test, docs-build, shellcheck, kubeconfig-ban, color-ratchet and mcp-coverage.
- **The scenes:** those the table `scripts/checks/paths` names for the changed paths (`make scene-core`, `make catalog-check`, `make scene-presentations`, the owner's standing word for the portal's and leagore's screens, 2026-11-18), with `make scene-core` for a path no row covers. A new folder gets its row in the same PR.
- **A feature toggle:** beside each scene, `which` says whether a toggle may stand in for it (`toggle: yes`, an API behaviour that merges with its feature off and runs the scene after) or names the path that keeps it (`toggle: no (<path>)`, #2539). Every design says whether its change uses a toggle.
- **The records:** each check and scene writes `docs/checks/<name>.json`, which git ignores so branches never conflict on it (#2539). Paste `scripts/checks/checks pr` into the PR's description, which carries the times (#1093).

**CI is off** (owner, 2026-10-29, for cost): every workflow in `.github/workflows/` (`ci.yaml`, `fake-controller.yaml`) is disabled on GitHub (re-enable one with `gh workflow enable <name>`), so a PR shows no checks and nobody waits for them; the PR's test plan says what ran locally.

## Relay each test run's comparison

Every run through `scripts/checks/checks record` (each check of `make checks`, each scene) ends with two lines (owner, 2026-11-14, #1513):

- `checks: <name> <result> in <s>s (<m>), N passed, N failed`
- how it compares with the earlier runs: the median of the last five passing runs, "slower" or "faster" only beyond 10% and 5 s, the failures against the run before.

Relay both lines as printed; never compute or estimate a comparison yourself. A run outside `record` (a contract) reports only its time.

The history lives outside git, one `<name>.jsonl` per check under `~/.local/state/nereus/checks/`: `scripts/checks/checks history <name> --last 5` shows it, `scripts/checks/checks import` seeds it from the records git holds.
