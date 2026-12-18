# 0042. Test levels: static, unit, integration, contract, end-to-end and real tools, each with a proof, a need, a budget and a make target

!!! note "In short"
    The suite is a pyramid by time and cost. Six levels, from the base up: static (`make static`), unit (`make test`), integration (`make test-integration`), contract (`make test-contract`), end-to-end (`make test-e2e`) and real tools (`make test-e2e-<name>`). A check lives at the lowest level that proves it, each level has a time budget, and a level over it raises an alert for the owner to prioritise, never a block. The slow levels run only where a change reaches them.

**Status:** Proposed

## Context

`make checks` ran static checks, `make test` and `make deck-test`, and no target name said which level of the test pyramid it was. A read of the check history on 2026-12-18 (journey #3448) found the pyramid inverted by time: the scenes a pull request pays cost about 2.6 times the base, `make scene-core` takes about 30 minutes against a budget of 10, and a change to one unit test asked for the whole scene.

The levels had no shared names, so a budget had nowhere to be written and a check had no rule for where it belongs. The owner chose the names on 2026-12-18 (#3210): the pyramid's own words and Kubernetes' make targets, with no term of our own.

## Decision

**Six levels** (owner, 2026-12-18):

| Level | Target | What it proves | What it needs | Budget | When it runs |
|---|---|---|---|---|---|
| static | `make static` | the code and the docs are well formed: lint, the ratchets, the docs build | nothing | 1 minute | every pull request |
| unit | `make test` (alias `make test-unit`) | one piece of code does what it says | no cluster, browser, network or sleep | 10 minutes | every pull request |
| integration | `make test-integration`, which runs its two parts: `make test-integration-kube` and `make test-integration-browser` | pieces work together: the CLI and its CRDs against a real kube-apiserver and etcd, with no controllers (the kube part, #3452); the screens in headless Chromium against a stubbed API (the browser part) | headless Chromium; kube-apiserver and etcd | 8 minutes | by path (`scripts/checks/which`, #3451: `deck-test` left `make checks`) |
| contract | `make test-contract` (target, #3453) | a Reef and its Nereid keep the platform's contract: conformance, and each Reef's phase with its reference Nereid; a Nereid against a fake of its tool (`make contract NEREID=`) | a k3d cluster with reference Nereids, or a fake | 10 minutes | the Reef's phases on a pull request; all of them in the batch (`make scene-core` is the alias that runs both levels, #3453) |
| end-to-end | `make test-e2e` (target, #3453) | the journeys work across the platform: `init`, `upgrade`, `images`, the gate, the presentations | a k3d cluster | 15 minutes | the batch (`make scene-core` is the alias that runs both levels, #3453) |
| real tools | `make test-e2e-<name>` (target, #3465) | a real Nereid does its work against the real tool, on a throwaway k3d cluster; the continual read-only checks run in `k3d-nereus` | a k3d cluster with the real tools | none | on the owner's word, never a pull request's gate (true since #3475) |

`make checks` keeps its name: what every pull request runs, its help naming the levels it runs: static, unit and integration. Its checks keep their own names, each recorded in `docs/checks/<name>.json`; `make static` runs the static ones of `make checks` in their order.

**A check lives at the lowest level that proves it.** A test that a lower level could prove is moved down and deleted from the level above in the same change. When a higher-level test finds an error and no lower-level test fails, a lower-level test is written first.

**A level over its time budget raises an alert and opens an issue for the owner to prioritise, never a block:** an urgent delivery may matter more than cutting a test's time.

The time is the median of the last passing runs (`scripts/checks/checks layers`), read with the machine's load in mind. The budgets were set near today's medians, so the alert is a prompt to look, not a verdict. The same command shows each level's reds on the same tree, so a flake is told from a real red. The issue opener is a step of journey #3472 (the health of Nereus at a glance).

**The slow levels run only where a change reaches them.** A row of `scripts/checks/paths` maps a path to a Reef or a component, and the level decides where it runs: on the pull request, in the batch or after the merge.

A path no row covers asks for `make test-contract`, every contract phase (a row says `reef:<name>` or `component:<name>`, never a make target, #3453). The batch runs every contract phase and `make test-e2e` as a safety net, as Google's TAP does: the affected tests before the merge, everything after. Fine-grained phase selection is to be re-weighed once contract fits its budget.

**Real tools run in two modes.** The full test, `make test-e2e-<name>`, on a throwaway cluster, only on the owner's word, typically when a tool changes. And continual read-only fitness functions in `k3d-nereus`: a red alerts and opens an issue, never blocks. Each level's time budget is itself a fitness function. Journey #3472 defines and shows them. Real tools has no time budget.

**Names.** The level names stay in English. The repository's docs and scripts once called the real-tools scenes "integration scenes" and `scene-core` "Core"; they now say "real tools" and `scene-core`, and "integration" is only the level of the table. `scripts/checks/checks layers` still calls the levels "layers".

**The batch** is `scripts/merge/batch`: origin/main plus the ready branches, tested together before the merge.

**The old names stay as aliases while they are in use:** `make deck-test` says it is now `make test-integration-browser` and runs it; its recorded history (`deck-test.jsonl`, and `test-integration.jsonl` from before the level split in two) counts under `test-integration-browser`, so the medians survive the rename. The aliases are removed by a closing issue once no doc, skill or session prompt names the old name.

## Prior art

- Ham Vocke, [The Practical Test Pyramid](https://martinfowler.com/articles/practical-test-pyramid.html) (martinfowler.com, 2018): "Push your tests as far down the test pyramid as you can"; a higher-level test that finds an error with no lower-level test failing asks for a lower-level test; pipeline stages follow speed and scope.
- Martin Fowler, [TestPyramid](https://martinfowler.com/bliki/TestPyramid.html) (2012): broad-stack tests are brittle, expensive to write and slow to run.
- Sunit Parekh, [Guidelines for Structuring Automated Tests](https://www.thoughtworks.com/insights/blog/guidelines-structuring-automated-tests) (Thoughtworks, 2014): unit tests in about 5 minutes, 10 at most; up to 30 minutes from check-in to deployment.
- Fabio Pereira, [Introducing the Software Testing Cupcake (Anti-Pattern)](https://www.thoughtworks.com/insights/blog/introducing-software-testing-cupcake-anti-pattern) (Thoughtworks, 2014): test a feature at the level closest to the code.
- Gayathri Mohan, [Seven guiding principles in testing](https://www.thoughtworks.com/insights/blog/testing/seven-guiding-principles-testing) (Thoughtworks, 2021): the test pyramid should produce faster feedback.
- Marcos Brizeno, [Write better tests in 5 steps](https://www.thoughtworks.com/insights/blog/write-better-tests-5-steps) (Thoughtworks, 2014): an unreliable test is rewritten at a lower level or quarantined, never just re-run.
- Neal Ford, Rebecca Parsons and Patrick Kua, *Building Evolutionary Architectures* (O'Reilly): the fitness function, an automated check of an architectural characteristic, here the time budget of a level and the read-only checks of the real tools.
- Kubernetes' make targets (`make test`, `make test-integration`, `make test-e2e`), and its `test/integration` (an API server and etcd, no controllers); controller-runtime's envtest; Google's test sizes (*Software Engineering at Google*, ch. 11).

## Consequences

- The targets read the same as Kubernetes' and the pyramid's, so a contributor finds a level without learning our words.
- Each level has one place for its budget and one rule for where a check belongs, so the cuts of journey #3448 (the integration level against envtest, scene-core split into contract and end-to-end, `deck-test` leaving `make checks`) have a name to land on.
- Two names work for a while, and the history of the old one is read under the new.

## Migration

- The integration level left `make checks` in #3451: `scripts/checks/which` asks for it by path.
- `make test-contract` and `make test-e2e` are the two halves `scene-core` split into (#3453): the contract tests run the Reefs' phases in four lanes on one cluster, the end-to-end tests run the gate's flow, no tool image anywhere and the in-place upgrade on a cluster of their own; a level may still have no target of its own for a part of its checks.
- The real-tools scenes become `make test-e2e-<name>` in a second step (#3465).

*Origin: the owner, 2026-12-18, journey #3448 (the tests follow the test pyramid) and #3210 (the names of the check targets and the test kinds); the table and the choices are the comment of that day on #3210; raw data in Drive `#pontos/raw/2026-12-18/`.*
