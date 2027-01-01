# The checks

`make checks` runs seven checks locally, because CI is off, and records each result in `docs/checks/<name>.json`, which git ignores (#2539): a pull request carries the results in its description instead.

```bash
# The block a pull request's description carries: this checkout's last
# run of each check
scripts/checks/checks pr

# The last runs of one check, from this machine's history
scripts/checks/checks history test --last 5
```

Run one check alone with `make <name>`. Its record holds the result, the time, how many checks passed, the first failure, the commit and, on a clean checkout, its tree.

`scripts/checks/checks pr` still prints a record after the branch is reorganized into commits of the same tree ([#2734](https://github.com/getnereus/nereus/issues/2734)).

## Last runs

The last run of each check and end-to-end test on the machine that built this page.

<!-- checks:table -->
<!-- /checks:table -->

## make checks

The integration level is no part of it (#3451, #3452): `make test-integration-kube` and `make test-integration-browser` (the old `make deck-test`) run when `scripts/checks/which` names them, each recording itself; `make test-integration` runs both.

| Check | What it checks | Record |
|---|---|---|
| `lint` | ruff on the CLI, the Python scripts, the sessions sketch and nereid-sdk: pycodestyle, pyflakes, complexity at most 10 | `lint.json` |
| `test` | the unit tests of the CLI, the Nereids, the API, the hooks and the scripts, after `nereid-check` and `cli-check` | `test.json` |
| `docs-build` | the docs lint, then a strict build of the site | `docs-build.json` |
| `shellcheck` | shellcheck on every bash script of the repository | `shellcheck.json` |
| `kubeconfig-ban` | no kubeconfig access in the CLI outside `nereus init`, against an allowlist that only shrinks | `kubeconfig-ban.json` |
| `publish-path` | no `gh` call and no `ghcr.io` literal in the publish path but the configured default against an allowlist that only shrinks; a new configuration line or adapter file, listed in the check itself, is a review matter; in the `Makefile` only recipes that name `scripts/registry/` are read, so a script or `gh` behind a make variable is missed (#1561) | `publish-path.json` |
| `core-imports` | no core module of the `nereus` package imports a command (`nereus.commands`) or `nereus.cli`, which loads them all, at the top of a file or inside a function, read by import-linter against an allowlist that only shrinks (#4009) | `core-imports.json` |
| `color-ratchet` | a Reef's stylesheet's colors only as fallbacks of `--md-sys-*` tokens, against an allowlist that only shrinks (#2707) | `color-ratchet.json` |
| `spacing-ratchet` | every gap, padding and margin of the portal's and the Reefs' stylesheets a multiple of 4 px, or 2 px (NDS LH1), against an allowlist that only shrinks | `spacing-ratchet.json` |
| `frame-ratchet` | every screen served to the portal with its content in a frame of the kit (`.nk-split`), against an allowlist of named exceptions that only shrinks (#2954); and every list on the Split a table on a desktop, against a second one (#4693) | `frame-ratchet.json` |
| `action-ratchet` | every portal action in its place: no screen's own FAB, no menu outside the kit's, no screen's button in the top bar, no write sent outside the kit (`raw-write`, NDS AF1, #3508), against an allowlist that only shrinks (#3153) | `action-ratchet.json` |
| `oneshot-ratchet` | no browser test asserts on a value read once from the page (`count()`, `evaluate`, `text_content`...), which fails under load: it waits with `expect()` or `wait_for_function`, against an allowlist that only shrinks (#2263) | `oneshot-ratchet.json` |
| `size-ratchet` | `make test` stays a unit layer: no test sleeps (`time.sleep`, `asyncio.sleep` over 0.1 s), opens a socket or starts a binary other than a file of this repository, against an allowlist that only shrinks (#3454) | `size-ratchet.json` |
| `css-floor` | no CSS feature newer than the portal's browser floor (Safari 15.4) in the portal's and the Reefs' stylesheets, against an allowlist that only shrinks (#3046) | `css-floor.json` |
| `project-field` | no free-text Project field in a portal form: a form takes its Projects from the context panel's pick (`context.js`'s `chooseMany`, the Serves card), with no allowlist (#3295) | `project-field.json` |
| `mcp-coverage` | every Reef kind readable through the MCP server's generic tools (a list route on the Nereus API), against an allowlist that only shrinks (#2294), and every MCP tool declaring its arguments (#4292) | `mcp-coverage.json` |
| `denylist` | no name from the denylist each person keeps outside the repository (`--denylist` or `NEREUS_DENYLIST`) in the tracked files; skipped with a warning when there is none (#3068) | `denylist.json` |
| `retired-words` | no word the project retired (#3465: the old name of the end-to-end tests) in a file or a path, but in history (`docs/research`, the numbered specs, the accepted ADRs) and in `scripts/checks/retired-words-allowlist`, whose counts only go down (#3465) | `retired-words.json` |
| `ratchets` | no line, and no higher count, that the branch adds to a `scripts/checks/*-allowlist` since its merge-base with `origin/main` (#3435) | `ratchets.json` |
| `rule-tests` | the unit tests that hold a rule of the repository pass: they read the tree, start nothing and end in seconds, listed by file in the Makefile's `rule-test-packages` (#4165) | `rule-tests.json` |

## Before a pull request

Run what `scripts/checks/which` prints: `make checks`, then the end-to-end tests `scripts/checks/paths` names for the changed paths.

Beside each end-to-end test, `toggle: yes` says a feature toggle may stand in for it: an API behaviour merges with its feature off and runs the test after (#2539). `toggle: no (<path>)` names the path that keeps the test.

```bash
$ scripts/checks/which
make checks
make test-contract       toggle: yes
```

Then paste `scripts/checks/checks pr` into the pull request's description.

## End-to-end tests

An end-to-end test runs a Reef end to end on a throwaway k3d cluster, and `make test-e2e-<name>` records `test-e2e-<name>.json` beside the checks. End-to-end tests with the real tools run only on the owner's word.

| Test | Runs | When |
|---|---|---|
| `test-contract` | conformance and each Reef's phase with its reference Nereid, in four lanes on one cluster, and the environment, pronoe and tenancy phases on a second one when the machine has room | the change touches a cluster |
| `test-e2e` | the install, the gate's flow, no tool image and the in-place upgrade, on a cluster of their own | the batch |
| `test-e2e-platform` | the platform end to end, with the real tools | the owner's word |
| `test-e2e-idp` | the profile `internal-developer-platform`, the old `scene-idp` (#3465) | the owner's word |
| `test-e2e-security` | ZAP's baseline and Nuclei, anonymous, on the portal, the Nereus API and Keycloak of a throwaway Nereus; the reports in `docs/checks/security/`, never committed ([#923](https://github.com/getnereus/nereus/issues/923)) | the owner's word |
| `test-e2e-helm` | Nereus from the charts alone, no `nereus init` | the owner's word |
| `test-e2e-<reef>` | one Reef with its tool: `release`, `environment`, `messaging`, `delivery`, `build` | the owner's word |

## Next

[What is built](what-is-built.md) says what each Reef delivers today.
