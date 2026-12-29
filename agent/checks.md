# Checks

Read this before a pull request when `scripts/checks/which` prints more than `make docs-build`, when adding a folder, a check or an end-to-end test, and when reporting a test run. The rules in one line each: [Rules](rules.md).

## Which test level runs when

Installing the real tools makes a check slow, so the everyday checks use none (owner, 2026-11-12 and 2026-11-13, #1420, #1424).

| Level | What it proves | Command | When |
|---|---|---|---|
| static | the code and the docs are well formed (budget 1 minute) | `make static` (in `make checks`) | every PR |
| unit | one piece of code, no cluster (budget 10 minutes) | `make test` (in `make checks`) | every PR |
| integration | pieces together, in two parts under one budget of 8 minutes: the CLI against a real kube-apiserver and etcd from envtest's binaries, with no Nereid (`make test-integration-kube`, `test/integration`, #3452) and the screens in headless Chromium against a stubbed API (`make test-integration-browser`; the old `deck-test`); `make test-integration` runs both | `make test-integration-kube`, `make test-integration-browser` | by path (#3451): `scripts/checks/which` prints it when a change reaches a path that `scripts/checks/paths` maps to it; never in `make checks` |
| contract | a Reef and its Nereid keep the platform's contract | `make test-contract` (#3453), `make contract NEREID=<name>` | PR that touches a cluster, the phases its paths reach; `make nightly`, every phase (#4626) |
| end-to-end | the journeys across the platform | `make test-e2e` (#3453), `make test-e2e-presentations` | the batch, `make test-e2e` alone; `make nightly`, the presentations (#4626); never a PR |
| real tools | a real Nereid against the real tool: `make test-e2e-platform`, `make test-e2e-idp`, `make test-e2e-helm`, each Reef's end-to-end test | `make test-e2e-<name>` | only on the owner's word, never a gate (#3475) |

The real tools tests are `make test-e2e-<name>` (#3465), the platform one is `make test-e2e-platform`: the level comes from the named list `REAL_TOOLS_CHECKS` in `scripts/checks/checks`, never from the prefix `make test-e2e` shares, the history recorded under the old name reads under the new one, and an old target name fails with a hint that names its new target. The rollback drill, `make test-e2e-rollback` (#1353), is off by default: a person runs it, and no path in `scripts/checks/paths` asks for it.

The levels and their budgets are in [ADR 0042](../adr/0042-test-levels.md) (the test levels). "Integration" there is the level of the table, never a real-tools end-to-end test.

An end-to-end test runs the real tools (or a reference Nereid in their place) on a throwaway k3d cluster, written as the sequence of commands a person types. The first one is the test that ends the slice of [spec 0001](../specs/0001-first-slice.md) (2026-10-17), today `make test-e2e-platform`.

A Reef a tool serves joins the core once it has a reference Nereid (#1502); until then its end-to-end test stays whole as a real tools test. A release branch runs `make test-contract FROM=ghcr` and `make test-e2e FROM=ghcr` (#1464).

## Before a PR

Run the tests of what the change touches, then the reviews, then label the pull request `merge-queue`: the queue runs what `scripts/checks/which` prints (#1378), on this machine, once for the batch (#3839). The rules below on a gate run by hand hold when one is needed outside the queue (a red to reproduce, the owner's word):

- **The order, end-to-end tests last** (owner, 2026-12-10, #2267): `make checks` first, then the reviews (the diff review and the security review) and their fixes, and the cluster tests `which` names once, at the end, on the final head. A cluster test run before a review that asks for a fix is run again: on 2026-12-10 three PRs paid a whole gate twice that way. A fix after the cluster tests needs them again only when it changes a path their row in `scripts/checks/paths` names.
- **Who reviews a diff** (owner, 2026-12-25): a change to the API, authentication, security or a contract several parts share gets its diff review from Fable; anything outside those four is small and gets it from Opus, because Fable has a weekly limit of its own. The security review does not change.

- **Before the label, the expected rows the change probably outdates** (#4165): `scripts/checks/outdated` prints `path:line` and why when a command's `list` prints other columns (a `..HEADERS` of the CLI): the `expect_row` beside that call in a shell test of `test/` the change did not edit, or, once a file, the call whose kept output an `expect_row` reads. It reads nothing else: no unit or browser test, no screen, kind or route. It reads files and git, ends in seconds and informs: it exits 0, and a line is a place to read, not a failure. It matters most for `test/contract` and `test/e2e`, which the author does not run.

- **A batch, the cluster tests once for several branches** (owner, 2026-12-11, #2272): a step whose cluster tests go to a batch runs no `make checks` or cluster test of its own; it is pushed, and `scripts/merge/batch <branch>...` builds `origin/main` plus every branch in order (a generated file of `scripts/merge/generated`, a CLI deck or a Reef's reference page, rendered again, never merged; a branch that conflicts elsewhere leaves the batch), runs `make static` first as the pre-gate (every check of `make checks` but the unit tests, 174 s with a batch running on the machine, measured 2026-12-25 (#4165): a failure there is red at once, one `failed: make static check <name>` line per check, #3148, #3917), then `make checks` and the cluster tests `which` names for the whole batch at once, each through `heavy-run` and in its own worktree of the staging commit, since `checks record` lets one run per worktree (#3149), their records copied back to the staging worktree for `scripts/checks/checks pr`; a failed cluster test runs once more only when its log matches a known flaky step (below); after a red target, `make checks` or a cluster test after that retry, the others go on to their end, so one round shows every failure, one `failed:` line each, and nothing merges (owner, 2026-12-25, #4284); only `make test-e2e` does not start once a target is red (`not run (<target> was red)`), while one already running goes on; a half of a red batch (`--gate-only`) still ends at its first red, its other targets stopped and named as not finished (#3917); on green it merges each branch on the exact tree it tested, opening its PR when it has none. Red merges nothing, and each branch goes back to its own gate. `--static-check <name>` (repeatable) builds the same way and runs only those static checks, never pushing or merging. `--dry-run` prints the plan only. A stopped batch forwards the stop to the targets running and waits for their cleanup (a cluster test deletes its clusters) before it removes its staging worktrees (#3150), and then, up to the grace again, until no process works inside them any more, since `make` ends before the cluster test it started has cleaned up (#3159); a second stop ends the waits. Every branch still gets the diff review and the security review before it merges (owner, 2026-12-11): `--hold` runs the gate while the reviews run and merges nothing; on green it records the tested tree, each branch's sha and tree and the checks' report in the clone's git folder. When no review asked for a fix, `--tested <tree>` merges with no new gate only what that record holds: the same branches in the same order, on the same main, with the same shas (after a partial merge, the branches still to merge alone); anything else runs the gate again.

  ```console
  $ scripts/merge/batch --dry-run feat/3139-e2e-paths fix/3081-can-i-node-id
  staging: origin/main 653263f5a1c0d2e4b6f8091a2b3c4d5e6f708192 in /home/<user>/git/getnereus/nereus-batch-20261211-105754
    + feat/3139-e2e-paths: 1 commits
    + fix/3081-can-i-node-id: 2 commits
  which: make checks, make test-contract
  dry run: nothing run, pushed or merged
  ```

- **Testing two agents' work together means every ready branch of both, in one batch** (owner, 2026-12-15, #3289): when the owner asks for the work of two or more agents to be tested together, it means all of it: every branch either agent has ready goes into one `scripts/merge/batch`. That one batch is the owner's order, the exception to the queue: the agents agree on the whole set and its order before any gate starts, and stop any gate of their own; a branch that would conflict with another of the set (the same screenshot baselines, for example) is prepared so it can join (rebased onto the other's branch, its baselines regenerated) rather than left for a later batch, and leaving any branch out needs the owner's word first. A batch of 2026-12-15 took #3291's PR 2 (#3309) and #3306 (#3310) and left #3259 out without asking, because it shared the `organizations-context-*` baselines with #3306.

- **The merge queue: a label, not a message** (owner, 2026-12-12, #2274): after its diff and security reviews, a branch's author opens its pull request and adds the label `merge-queue` (the body says the reviews ran and which of the change's own tests passed; `make checks` and the cluster tests are the queue's, once for the batch); that is the whole hand-over to the integrator, and the only way to ask for a merge (#3839): no place in the order is agreed by message. The label is the authority to run the branch's make targets on the integrator's machine and to merge it: it counts only when someone with write access to the repository added it, and a push after it takes the pull request out of the queue (its new head was not reviewed): the push counts from the time GitHub received it (the repository's activity), never from a commit's date, and the batch gets each branch with the head the queue read (`--expect`), so a push in between makes it leave the batch. A fork's pull request or one onto another base than `main` never enters it. `scripts/merge/queue run` (one round) or `scripts/merge/queue watch` (a round every 2 minutes; it needs no session) takes the lock `merge-queue`, then the queued pull requests up to its cap in the order they were labelled, drafts aside, through one `scripts/merge/batch`. The cap starts at 3, grows by one after a full green batch up to its max (owner, 2026-12-24, #3839), 10 unless `scripts/merge/queue cap --max <n>` set another, which the next round reads with no change of code nor a restart (`--size <n>` sets what the next batch takes; `cap` alone shows them) and lowers by one after a red one, never under the least, whatever reds came before: 3, unless `scripts/merge/queue cap --min <n>` set another the same way (owner, 2026-12-25, #4186). A batch takes at least that many while they are queued, and with fewer it goes all the same; only a max under the least makes smaller batches. A red batch of several looks for its culprit in the same round (owner, 2026-12-12). When all that failed is static checks named by the `failed:` lines, they run on each pull request alone (`scripts/merge/batch --static-check`, one run at a time): the only red one leaves the queue and the others stay queued, with none or several red, or a run without a verdict, by halves (#3917). Any other red goes by paths first, the one pull request whose `scripts/checks/which` asks for the failed target (the batch's `failed:` lines; for `make test-contract`, the failed phase too) leaves the queue and the others stay queued, gated again before any merge; with no suspect or several (always for `make checks`, a `make static` that named no check or a core phase), the two halves are gated at once, each by `scripts/merge/batch --gate-only`, the green half merges (only the first when both are green), a red half of one leaves the queue and a red half of more stays queued for a smaller batch (from a batch the next one would take whole, no larger than the cap after the red, it is halved again in the same round, down to the one red alone). Red alone, a branch that left the batch or a batch that waits for the owner's word takes the pull request out of the queue (the label removed, a comment with the failure lines): fix it and add the label again. Any other end of the batch (main moved, a merge or a fetch that failed) changes nothing and stops `watch` for the integrator to look. When `watch` stops by itself (that end, 3 rounds that failed in a row, an exception), it sends one notification with the reason (`nereus notify`) to the `user/<name>` of `NEREUS_QUEUE_NOTIFY`, set in the shell that starts it and never written in the repository; unset, `watch` says at its start that nobody is told. A stop by a signal and a red batch send none, and a notification that fails or hangs is only logged (#4024). While a round runs a batch, main is frozen: the queue posts a `note` to the room `nereus` before the batch and a `release` when the round ends, whatever its end (#3229); a post that fails is only logged. The posts carry the agent only from a session connected to Triton (started by `nereus rooms join nereus` outside Claude Code); a join from inside a session has no bridge, Triton refuses the agent's post, and the queue posts it again as the person (`--as-person`). `watch` says on its first line who the posts will be from (#3238). `scripts/merge/queue status` shows the cap and the line; it and `run --dry-run` write nothing on GitHub, they only say which pull request would leave.
- **A network failure is no verdict of the merge queue** (#4338): it takes both signs, a log that says a name did not resolve (or no route to host) and a check of the network, made while the suites run, that got no answer. Nobody is blamed, nothing merges, and the labels and the cap stay. The queue waits for the network (30 minutes at most) and runs the round again (twice at most); past either, `watch` stops and `NEREUS_QUEUE_NOTIFY` is told, once the network is back (12 hours at most). Two failed checks in a row, 5 seconds apart, make an outage; one shorter than the 20 seconds between checks can pass unseen, and is an ordinary red. A test that passes alone after an outage is no recorded flake. The network found up: an ordinary red.

  ```console
  $ scripts/merge/queue run --dry-run
  queue: 3 queued, cap 2: #3212 feat/3200-item-actions 7003bd7e, #3213 fix/3146-project-path 13302d9a
  queue: dry run, no batch
  ```

- **What the merge queue is doing:** `scripts/merge/queue status` (owner, 2026-12-23, #3904, #3946): one line per suite on a timeline, what ran drawn solid and what is expected dashed. In a terminal it is live, with keys: up and down select a suite, Enter opens its phases, `a` all of them, `q` leaves. Piped, it prints one frame. It only reads: the watch and its log stay as they are.

  ```console
  $ scripts/merge/queue status
   MERGE QUEUE · batch of 2          ▶ 1 running · ◷ 1 waiting · ✔ 1 done
   RUNNING browser, 11 of ~15 min · nothing for you to do
   merges to main frozen
   since 17:59 · now 18:18 · ends ~18:44 if the slot were free now

   #3898  a Google account in no list signs up with an invitation
   #3897  the queue takes at most 3 pull requests a batch

                     18:00  18:15
   ▸ ✔ checks        ━━━╸     · │      5m24s
   ▸ ▶ browser       ·  ╺━━━━━━━│┄┄    11m · 90% of the tests
   ▸ ◷ contract      19 min, 1st in line · usually 11, longest 59
                     slot held by irving: test-e2e-idp, 16 min
   ▸ · e2e           after test-contract · needs a slot too
     · merge         #3898, #3897 · then the docs publish
                                └ now 18:18
   log tail -f /tmp/agent-batch-20261223-175951-test-integration-browser.log
  ```

  A failure is said first: the suite, its phase, the error line and the log. An open suite that passes closes by itself. The phases of a cluster test come from its timings file, and their order from `test/core` and `test/e2e/presentations` of the tree under test: the phase that runs is the one after the last that ended.

  Two more tabs (owner, 2026-12-24, #3995), on `tab` or `1` `2` `3`. AGENTS: what each agent session does, what it waits for and whether one asks for its person, the slots, the test clusters and whose they are, what decides a new slot, and what just ended.

  ```console
   MERGE QUEUE   AGENTS · 3 agents                       ▶ 1 working · ◷ 1 in line

   NO SESSION ASKS FOR YOU · 3 running, 1 in line
   now 03:54 · slots 4 of 4 held, set by cores · test clusters 2 of 3 · next run ends ~04:11
  ```

  There, `e` hides what just ended and `g` changes what decides a slot for the CPU and memory graphs. LOG: `l` opens the selected suite's log and follows it, `l` again closes it. A run nobody can be named for says so, never a guess; a session that ended its turn with a question reads as idle. `NEREUS_QUEUE_AGENT_STATUS` names another `agent-status`, for the tests.

  The batch's log says `asked 09:31`, never started: only `heavy-run` knows when a target gets its slot. The end is the median of each target's last 10 passing runs; a wait is never predicted, its cause is shown. Every line of the queue's log starts with the local date and time (owner, 2026-12-23), and `scripts/merge/queue run --all` puts every queued pull request in one batch, on the owner's word only.

- **Every suite on `main`:** `scripts/merge/suites` (#3946) runs them at once (one case of each browser test, as a round does) on `origin/main`, each in a worktree of its own and through `heavy-run`, on the same panel; it merges nothing. No suite waits for another, so up to 3 k3d clusters run at once, as `heavy-run` finds room (owner, 2026-12-23); a batch keeps its order. `scripts/merge/suites test-contract` runs one, `--dry-run` only says what would run. Ctrl-C stops the suites and waits for their clean-up.

- **Real tools are never a batch's gate** (owner, 2026-12-18, #3475): a batch of `scripts/merge/batch` neither runs nor waits for a real tools end-to-end test (`make test-e2e-platform`, `make test-e2e-idp`, `make test-e2e-events`, every name of `REAL_TOOLS_CHECKS`); it prints `not run: make test-e2e-idp (real tools: on the owner's word, never a gate)` and names each one in the PR's Checks section. There is no standing word for the batch: real tools run only when the owner asks, typically when a tool changes, and `scripts/checks/which` marks them as not a gate so the owner sees when one is worth asking for. `--owner-skips` stays valid and changes nothing (#3185).

- **Markdown files only:** `make docs-build` alone (owner, 2026-11-23: no test reads them), plus `make test-integration-browser` when one is a deck's under `docs/presentations/` (#3481: a deck embeds it).
- **Anything else:** `make checks`: lint, docs-build, shellcheck, kubeconfig-ban, publish-path (a `gh` call or a `ghcr.io` literal in the publish path, #1561; a new `CONFIGURATION` or `ADAPTER` entry in the check is a review matter), core-imports (a core module of the `nereus` package that imports a command, #4009), color-ratchet, spacing-ratchet (NDS LH1), frame-ratchet, action-ratchet, oneshot-ratchet (a browser test's assert on a value read once from the page, #2263), size-ratchet (a unit test that sleeps, starts a binary other than a file of this repository or opens a socket, #3454), css-floor, project-field (a free-text Project field in a portal form, #3295), removed-selectors (a data-role, id or class the change removes from the UI while an end-to-end test or a browser test still uses it, #3039), mcp-coverage, denylist, retired-words (a word the project retired, #3465), ratchets (an allowlist of `scripts/checks/` that grew, #3435) and rule-tests (the unit tests that hold a rule, below), then test (ADR 0042, "Test levels": `make static` runs the static ones; the browser tests, `make test-integration`, the old `make deck-test` which still works and says so, are no part of `make checks`: `scripts/checks/which` asks for them by path, #3451), the cheap checks first. It runs `make docs-lint` first and stops there when it fails, so a lint of seconds never costs a whole run (#3038). The `pre-commit` hook (`make hooks`, once per clone) runs `scripts/docs/lint --staged` on the Markdown a commit adds or changes and refuses the commit when it fails (#3304). The suites of `make test` over 20 s and `make test-integration` (when asked for) run with pytest-xdist, `NEREUS_TEST_WORKERS` workers (default 4, 0 for serial; #2270): about 12 minutes against 35 serial on 2026-12-11.
- **A rule test runs in `make static`** (#4165): a unit test that holds a rule of the repository rather than a behaviour is one when it reads the tree, starts nothing and ends in seconds (a long option with no short form, a Ready reason not classified, the CLI naming an Implementation, a screen with no baseline). It is listed by file in the Makefile's `rule-test-packages`, which `make rule-tests` runs side by side, so the merge queue's pre-gate and an author have its red in seconds; `make test` still runs it with its folder, so each check counts its own tests; `docs/presentations/tests/test_split_baselines.py`, `test_wcag.py` and `test_waits.py` beside it are the exception: `make test` does not run that folder, `make test-integration-browser` does, and its browser cases skip in `make static`, which has no playwright. `git` to list the tracked files is fine; a test that takes more than a few seconds stays in `make test` only.
- **A browser test waits with a function** (#4129): `wait_for_function("() => window.done")`, never `"window.done"`. The portal's CSP refuses the eval that polls a string, so such a wait passes when the condition already holds and fails on a loaded machine; `docs/presentations/tests/test_waits.py` refuses one written as a string or under a name.
- **A static failure stops the run before the unit tests** (owner, 2026-12-22, #3760): `make checks` runs docs-lint first and stops at its failure (#3038), then every static check, so one run lists every failure of about 3 minutes (174 s with a batch running on the machine, 2026-12-25), and starts `test` only when all of them passed: `run: test not started: lint failed.` No flag turns it off; `make test` runs the unit tests alone.
- **The unit packages run side by side** (owner, 2026-12-22, #3837): `make test` gives every command of the Makefile's `test-packages` to `scripts/checks/parallel`, which keeps `NEREUS_UNIT_WORKERS` workers busy in all (default 6: `cli` takes `NEREUS_TEST_WORKERS` of them, default 4, and decides the time; the other suites over 20 s take 2 and run next to it). A failure stops nothing, each package's output is printed whole when it ends, and the last line names every package that failed. A new package is one line in `test-packages`; `make test-packages` runs them one after the other, for a failure that only shows side by side.
- **A commit whose staged Python fails `make lint` is refused** (owner, 2026-12-22, #3761): `.githooks/pre-commit` runs `scripts/checks/lint_staged.py`, which reads the folders and their ruff configuration from `make -n lint` and checks the staged content only, so the gate finds no lint error a commit could have shown.
- **The cluster tests:** those the table `scripts/checks/paths` names for the changed paths (`make test-contract`, `make catalog-check`, `make test-e2e-presentations`, the portal's and leagore's screens on a phone, 2026-11-18), with `make test-contract` (every phase) for a path no row covers. A new folder gets its row in the same PR, by folder glob, not file by file. A row says what a path belongs to, never a make target for a level: `reef:<name>` for a Reef's phase of the contract tests, `component:<name>` for a component's (`webpush`, `pronoe`, `can-i`) (#2277, #3453): `scripts/checks/which --phases` prints the phases a change asks for, closed over the phases that read a Reef's kinds and what they need (`NEEDS` in `cli/src/nereus/affected.py`), `all` when any path is on a broad row or on no row, when a row names an unknown phase or one of the wrong kind or when the selection's own files change, `none` when no path asks for `make test-contract` at all. `test/core --level contract` reads it (`test/contract/select`) and skips the phases it does not name; `TEST_CONTRACT_PHASES=all` runs them all. `make test-e2e` (the gate's flow, no tool image, the in-place upgrade) is asked for by the files it runs (`test/e2e/gate`, `test/e2e/upgrade`) and by the reference Nereids (`controllers/reference/**`, whose pass counter the gate reads), with no contract phase of its own; a unit test there asks for neither. The batch runs it, after the contract tests and never beside them, with every contract phase as the safety net for any change that is not Markdown only (`scripts/merge/batch`); a failed phase of either level is named in the batch's `failed:` lines, one per phase. A unit test (`cli/tests/**`, `api/test_*.py`, `controllers/*/test_*.py`, `lib/**/tests/**`) asks for no cluster test, and a Reef's routes, commands and Nereid ask for its phase only (#3450); code several Reefs share stays on the broad rows and asks for `all`.
- **Helm for the kube tests** (#4629): the version is `MINIMUM["helm"]` of `cli/src/nereus/prerequisites.py`, the CLI's own (4.0.0 today). An older or missing `helm` ends the run before the first test, in one sentence.
- **The kube tests:** `make test-integration-kube` (the CLI against a real kube-apiserver and etcd, the pinned envtest binaries of `scripts/checks/envtest.pin` fetched once into `~/.cache/nereus/envtest/<version>` by `scripts/checks/envtest`; no Nereid, no k3d, no Docker; the CRDs of the core, catalog, tenancy, teams, presentations, authorization and build Reefs applied, with the admission policies of teams and authorization and the built-in role administrator; a kubeconfig, config, cache and state of its own, #1629) runs only when `scripts/checks/which` prints it, after `make checks`: the rows of `scripts/checks/paths` map to it `test/integration`, the catalog, tenancy, teams, presentations and authorization Reefs, the catalog commands, the cluster client, the core CRDs and the fetch script and its pin. A check that needs only a real API server and no Nereid goes in `test/integration`, not in a contract test. The two parts share the integration level's 8 minute budget and are recorded each under its own name; `make test-integration` runs both.
- **A merge round is short, the night is whole** (owner, 2026-12-28, #4626): a round runs `make checks`, the kube tests and the browser tests that `which` names, one case of each browser test function, and `make test-e2e`. `make nightly` runs the rest on `origin/main`: every case of the browser tests (`make test-integration-browser-full`), `make test-contract` with every phase and `make test-e2e-presentations`, each to `/tmp/nightly-<date>-<target>.log`. A red night is the first work of the day; it stops neither the queue nor a deploy. No agent runs a batch's suites by hand before the queue does. `NEREUS_BATCH_NIGHT` names what a batch leaves out; empty, the round runs every level again.
- **The browser tests:** `make test-integration-browser` (headless Chromium, one case of each test function, the one its name picks: `docs/presentations/tests/one_case.py`; workers: half the cores, 8 at most, or `NEREUS_BROWSER_WORKERS`) runs only when `scripts/checks/which` prints it, after `make checks`: a change to a path the rows of `scripts/checks/paths` map to it asks for it (the decks, the portal's static files, the screens of the Nereids, the NDS and the other files the tests load), and an API route does not; the tests read no `api/` file and no `docs/specs` mockup. A batch runs it with the cluster tests (#3451). Baselines are written again with every case, by the file under `pytest`, or the night finds the ones left behind. `scripts/checks/everyday` does not start it: run it by hand (`make test-integration-browser`, it records itself) before the PR when `which` names it. It runs in a network of its own with only the loopback and a dummy interface that leads nowhere, without which `navigator.onLine` is false and the portal says Offline (`scripts/checks/loopback`, #3504, #3510): a docker network that a cluster test's cluster brings up beside it would fail its browsers' requests in flight with `net::ERR_NETWORK_CHANGED`, so a test file run by hand under `pytest` alone is not shielded. Its browsers connect to no D-Bus of the machine either, the session bus, the system bus or the accessibility bus (`docs/presentations/tests/conftest.py`, #3835), however the tests are started: Chromium could stop for good on libdbus's mutexes when its first window started the accessibility bridge, which held one test's `new_page()` until the 300 s timeout. A test on the `still_page` fixture that fails also says what its page was at, under "Captured stdout teardown": the screen shown and its reason, what is still loading, the requests with no answer and those that failed, and the console (`docs/presentations/tests/page_state.py`, #4411). Read it before calling a timeout a slow machine.
- **More than one cluster test:** `scripts/checks/everyday` runs the everyday tests `which` names, `make test-contract`, `make test-e2e` and `make test-e2e-presentations`, each through `heavy-run` with its own log `/tmp/<agent>-<worktree>-<target>.log`: all at once when `heavy-run --status` shows two free slots or more, one after the other when it shows one (#3041; the fallback for #3004, a timeout that fires more on a busy machine). Any other target `which` names is not started and gets a `skipped:` line: a real tools end-to-end test is never a gate and runs only on the owner's word, `make catalog-check` runs on its own since it needs a cluster. The runner prints each start time with the `tail -f` of its log and each result with its duration, and exits 1 when a test fails. Start it with `run_in_background: true`; heavy-run's settle time may hold the second test for up to 90 s. An interrupt stops the tests and waits for them to delete their clusters. Each test records its own `docs/checks/<name>.json`, so `scripts/checks/checks pr` lists them as before.

  ```
  $ scripts/checks/everyday
  test-contract           started 10:02  tail -f /tmp/<agent>-nereus-3041-everyday-parallel-test-contract.log
  test-e2e-presentations  started 10:02  tail -f /tmp/<agent>-nereus-3041-everyday-parallel-test-e2e-presentations.log
  test-e2e-presentations  pass in 13m12s
  test-contract           pass in 9m40s
  ```

- **A known flaky step runs once more, never twice** (owner, 2026-12-10, #3140): `scripts/checks/flaky` lists each one as `<target> | <regex of its failure in the log> | #<issue> | owner <date>`; when a cluster test fails and its log matches a line, `scripts/checks/everyday` and `scripts/merge/batch` run it once more and say so, and any other failure is a real red. The list is a ratchet: `scripts/checks/flake --check` (in `make test`) refuses a line `origin/main` lacks unless it carries the owner's word, and a test refuses a line whose issue is closed.
- **A failed test of `make checks`, `make test-integration-browser` or `make test-integration-kube` runs once more, alone** (owner, 2026-12-24, #4047, #4077): in a batch of the merge queue, when all that failed in the target is up to 3 tests its pytest run names (in `make checks`, the unit suite's), `scripts/merge/batch` runs just those once, with the command and from the folder of the run that failed them, while the other targets go on. All pass, each run ending in one pytest summary of exactly those tests passed (one skipped or deselected proves nothing): the target passes, the log says `flake: <target> <test> failed and passed when run again alone`, the flake is kept on the machine by test name (`~/.local/state/nereus/merge-batches/flakes.json`: when, the batch, the log; written under a lock), commented on the open issue whose title or body holds the test function's name, or on a new one, and named in each pull request, on GitHub without the test's parameters; a comment that fails to post never changes the verdict, and a record that cannot be written is a red. Any fails again, or takes over 10 minutes: a real red, as before; a second run that a stop, or in a half another target's red, ended is not finished, never the target's red. The same test again within 24 hours is a real red with no second run (`rerun: none, ...`), also when the other half recorded it meanwhile (`flake: not counted, ...`); a flake that a red batch recorded does not count against its own halves (#4284). A failure that is not a named test (a static check, a collection error, a crash, a run cut short by a stop or a time limit of its own, a name that is not a plain path and function) is never run again. In its comments the queue leaves out the first failure of a target a flake made pass. The gates of the halves follow the same rule; the contract tests and the cluster tests keep the list of #3140.

  ```
  $ scripts/checks/everyday test-contract
  test-contract  fail in 11m02s
  retry: test-contract matched #3074
  test-contract  started 11:43  tail -f /tmp/<agent>-<worktree>-test-contract.log
  test-contract  pass in 9m10s
  ```

- **A flaky line closes with a test** (owner, 2026-12-18, #3455): the PR that closes its issue removes the line and adds a unit, integration or contract test that fails on the cause. `flake --check` refuses a removal without one (an edited line is a removal plus an addition); the exception is the trailer `Flake-without-test: owner <YYYY-MM-DD> #<issue>`. A check moved down is deleted from the cluster test in the same PR.

- **A feature toggle:** beside each cluster test, `which` says whether a toggle may stand in for it (`toggle: yes`, an API behaviour that merges with its feature off and runs the cluster test after) or names the path that keeps it (`toggle: no (<path>)`, #2539). Every design says whether its change uses a toggle.
- **The records:** each check and cluster test writes `docs/checks/<name>.json`, which git ignores so branches never conflict on it (#2539). After a gate run by hand, paste `scripts/checks/checks pr` into the PR's description, which carries the times (#1093); a batch pastes them only into a pull request it opens itself, and the queue's own log has the times of the others. A record counts for the branch by its commit or, on a clean checkout with no untracked file git does not ignore, by its tree (its row says `(same tree)`): squashing or rebasing into commits of the same tree after the gate keeps the records, a change to the tree needs the checks again (#2734).

**CI is off** (owner, 2026-10-29, for cost): every workflow in `.github/workflows/` (`ci.yaml`, `fake-controller.yaml`) is disabled on GitHub (re-enable one with `gh workflow enable <name>`), so a PR shows no checks and nobody waits for them; the PR's test plan says what ran locally.

## Relay each test run's comparison

Every run through `scripts/checks/checks record` (each check of `make checks`, each cluster test) ends with two lines (owner, 2026-11-14, #1513):

- `checks: <name> <result> in <s>s (<m>), N passed, N failed`
- how it compares with the earlier runs: the median of the last five passing runs, "slower" or "faster" only beyond 10% and 5 s, the failures against the run before.

Relay both lines as printed; never compute or estimate a comparison yourself. A run outside `record` (a contract) reports only its time.

The history lives outside git, one `<name>.jsonl` per check under `~/.local/state/nereus/checks/`: `scripts/checks/checks history <name> --last 5` shows it, `scripts/checks/checks import` seeds it from the records git holds. A cluster test's line keeps the time of each of its phases (`parts`: name, `ms`, `waitMs`, `result`, #2269): `make test-contract` names each Reef's phase after the Reef.

Each line also keeps the machine's load average at the start (`load`) and, for a red pytest run, the tests it names as failed (`failures`, #3449). `scripts/checks/checks layers` shows one row per test layer of journey #3448: its checks, the sum of their medians over the last 20 passing runs, its budget, and its reds on runs with a tree, a flake when the tree also passed, a stopped run in none. Read times there, never from prose.

```console
$ scripts/checks/checks layers
layer        checks                       median  budget  red (same tree)         runs
unit         test                         8m58s   10m     1 flaky, 45 real /235   1085
contract     catalog-check test-contract  9m40s   10m     3 flaky, 2 real /144    649
```

## Send the runs to a data product

`checks record` can also send each run to the data product `nereus-checks` (#3689): the run to its table `check_runs`, its parts to `check_steps`. **It is off** until a person names the product, in one variable of their own shell:

```bash
export NEREUS_CHECKS_SEND=https://nereus.example.com/v1/data/products/nereus-checks
```

Without it `record` opens no connection. An agent never sets it: the product may be a production instance's.

**Before turning it on**, once per instance, with the contract of `reefs/data/samples/nereus-checks.odcs.yaml`:

```bash
nereus data product apply --from-file reefs/data/samples/nereus-checks.odcs.yaml
nereus tables table create check-runs --product nereus-checks
nereus tables table create check-steps --product nereus-checks
nereus authorization role create data-records-sender --rule 'data:records:create' --project core
nereus authorization binding create checks-sender --role data-records-sender --user <user> --project core
```

No built-in role gives that right, and `core` stands for the Project of the Team that owns the product. The machine then sends as whoever ran `nereus login` on it, through `nereus data send`, never with a cluster's credential. Name only the instance that login is for: the CLI gives its token to the address in the variable.

**The check never depends on the send:** its result, its two lines and its exit code are the same.

- A send takes at most 10 s, once the check's time is taken, and says at most one line, on stderr, starting with `record:`.
- What was not confirmed waits for the next `record`, the oldest first, up to 100 runs a send. The local history stays the source, and a run sent twice adds nothing: its sender and its `run_id` are the primary key.
- One send runs at a time on a machine: a `record` that finds another one sending leaves its run to the next, and says so when that one has not ended in 5 min.
- A check never sees the variable, so the made-up runs of a test go nowhere. A `record` inside another one leaves its run to the outer one.
- A run a signal stopped is sent too, with the status `stopped`, not `fail`.

**What says who ran it, and where** (#3599): the run keeps these from its start in the local history, so a run another session sends later still names its own.

| Column | What it holds |
| --- | --- |
| `actor` | the User who sent the row, as `user:<subject>`; the Nereus API writes it (#4039), so neither `record` nor a file says it |
| `layer`, `budget_seconds` | the check's layer and its budget, as `checks layers` has them; none for a check of no layer |
| `agent` | `AGENT_NAME`; empty for a person's run |
| `session_title` | the session's title at the start, else `AGENT_TITLE`; cleaned as the other texts, then cut at 80 characters |

**A product already in use gets the new contract first**, before the `record` of a checkout with these columns sends to it. Otherwise the contract refuses the runs, and they are set aside in `.refused`:

```bash
nereus data product apply --from-file reefs/data/samples/nereus-checks.odcs.yaml
nereus tables table get check-runs --output yaml > check-runs.yaml
nereus tables table apply --from-file check-runs.yaml
```

**From a contract before 2.0.0, make the two Tables again** (#4039): the sender joined the primary key, and a Table's key never changes. A Table that holds rows is deleted with them only when its name is given again, on the go of whoever owns the data:

```bash
nereus tables table delete check-steps --confirm check-steps
nereus tables table delete check-runs --confirm check-runs
nereus data product apply --from-file reefs/data/samples/nereus-checks.odcs.yaml
nereus tables table create check-runs --product nereus-checks
nereus tables table create check-steps --product nereus-checks
```

Each machine then sends its local history again, 100 runs a `record`, once the `.confirmed` file of that product is moved out of `send/`, beside the history.

Then read them back, with a granted Access of your own; the number is the one `checks layers` prints for the same runs, except when a check was renamed or taken out of `LAYERS` since: its rows keep the old name, so it stays in the sum of its old layer:

```bash
nereus data access create layer-times --product nereus-checks --reason "the layers against their budgets"
nereus data query run nereus-checks layer-budgets
```

A run from before these columns is in no answer of a query, never counted as zero.

**What runs now is on a Topic, not in the table** (#3599). The installation makes that Topic by itself where the product is (thetis, #3981); `checks record` sends the events there while a check runs, with the same variable, and these read them back, with the same Access:

```bash
nereus data query run nereus-checks running
nereus data event list nereus-checks --follow
```

- The portal's Checks screen shows them as they come (#3766 (the test live view's screen)), on a large screen and on a phone. No check or layer is named in its code: a run gets a card once it has run for 30 s, so a renamed or split check needs no change there. Its History tab shows the last runs already recorded, a bar a run, grouped by layer, check, who ran it or machine, with the last failures and the first test of each that failed.
- A run says `started`, `alive` every 30 s and `finished`, each with its whole state and the `run_id` of its row in `check_runs`. A cluster test also says the part it is in and what it waits for.
- A process of its own sends them, so a slow or silent API never holds the check, which prints nothing about it.
- A refusal that will not pass by itself (no right, no Topic) ends the events of that run at the first one. The last reason is in `send/live`, until a run's events are taken.
- A `finished` that was not taken goes again after a minute, five times at most. A run stopped on purpose, its whole tree of processes too, says it `stopped` (#4197). A `record` killed with SIGKILL sends none: its run is `lost` after 2 min.
- The Checks screen shows a run as its record says once the record arrives, whatever its events say.

The state is in `send/`, beside the histories, one pair of files per product:

- **`<key>.confirmed`** has the ids already sent. Delete it to send every run again, to a product made anew for example.
- **`<key>.refused`** has the runs the contract does not take, set aside with the column and the reason, and said once. Delete it, after the contract is fixed, to try them again.
- **`machine`** has this machine's name in the records, made up at the first send (`machine-` and eight random digits), never the host's name. Write another one there, one that names no person.

What is sent is what the history has, with the local paths already out (`public()`), less the command and the text of a failure: `failure` is only the id of the first failed test (`cli/tests/test_a.py::test_one`), empty when the run names none, since a message may hold an address or a person's name. Every column is `internal` in the contract. A run from before #3689 has no `run_id` and is never sent.

## Ratchets, reference Nereids and fakes

- **A check's exceptions live in a ratchet** (owner, 2026-11-16, [vision](../vision.md)): when a new check finds what exists today, its exceptions go to an allowlist that only shrinks (the check fails on a new line or a higher count, compared with `origin/main`), and the change that fixes one lowers it in the same PR. `make ratchets` (`scripts/checks/ratchets`, #3435) makes that comparison for every `scripts/checks/*-allowlist` at once, with the merge-base of `HEAD` and `origin/main`, so a line `main` removed meanwhile never fails a branch. Three things pass: a list the merge-base does not have, the lines of a counter that its check's `KINDS` does not have there (both seeded with today's breaches), and the line of a file git sees as renamed, up to its old count. One line passes besides them, by the owner's decision of 2026-12-26 and named in the script: the Roles screen's in `scripts/checks/nds-screen-allowlist` (#3418, the Roles screen). With no `origin/main` or no merge-base it fails. Never add an exception to get a change through; fix it or ask the owner. The personal-data check (#1680) is the exception: its ratchet only warns until there is an audit trail (owner, 2026-11-16). Credit: [Ratchets in software development](https://qntm.org/ratchet) (qntm, 2021).
- **A PR that adds a ratchet stacks on the PRs that lower its counts** (owner, 2026-12-13, #2263): when another open PR changes what the new ratchet counts, branch the ratchet's PR from that one and pin the counts it leaves, so the batch merges them in order. Side by side, the batch stages both on `main` and goes red on the ratchet, a count higher than found (#3283 on #3282, a batch lost on 2026-12-13).
- **Reference and fake are different words** (owner, 2026-11-13, #486, #1422): a **reference Nereid** (`reference-release`, `reference-secrets`, `controllers/reference/`) stands in for a Reef with no tool and is the everyday check of the CLI, the API and their contracts; a **fake** stands in only for an external tool's API (`test/fake-github`, `controllers/openbao/contract/fakebao.py`), in a test of a real Nereid that runs on demand (`make contract`), never in `make test` or `make checks`. Never call a Nereid a fake.
- **Test runs never touch the person's own config:** own `XDG_CONFIG_HOME` and cache, and the CLI of the checkout (as `test/e2e/platform` does).

## Test-first, adjusted to agents

The rule and its first steps (the contract first, red proven, a changed expectation is a finding) are in [Rules](rules.md). The rest:

- **The test frozen during the implementation:** once committed, the agent that implements does not change it without saying why in the PR. Better, one subagent writes the test from the issue and another implements without having written it, so the test does not mirror the code.
- **The micro-cycle is optional:** once the behaviour's test exists and has failed, the unit may be written straight away.
- **Out of the rule:** exploratory spikes, documentation only, configuration only.
- Learn more: Kent Beck, *Test-Driven Development: By Example* (2002); Anthropic, [*Best practices for Claude Code*](https://code.claude.com/docs/en/best-practices). Freezing the test is the project's own choice.

## What a PR closes

- **A PR names only what it closes as closing** (geshtinanna, 2026-11-25, #2242): `Closes #N` for each issue the PR finishes, and `Refs #N` for one it only advances, each on a line of its own. GitHub closed #2242 at the merge of PR #2246, whose description said `Closes #2241. Part of #2242.`, though only one of #2242's 24 files had moved.
