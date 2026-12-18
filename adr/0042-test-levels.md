# 0042. Test levels: static, unit, integration, contract, end-to-end and real tools, each with a proof, a need, a budget and a make target

!!! note "In short"
    The suite is a pyramid by time and cost. Six levels, from the base up: static (`make static`), unit (`make test`), integration (`make test-integration`), contract (`make test-contract`), end-to-end (`make test-e2e`) and real tools (`make test-e2e-<name>`). A check lives at the lowest level that proves it, each level has a time budget that is a ratchet and only goes down, and the slow levels run only where a change reaches them.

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
| integration | `make test-integration` | pieces work together: the screens in headless Chromium against a stubbed API; the API and its CRDs against a real kube-apiserver and etcd, with no controllers (#3452) | headless Chromium; kube-apiserver and etcd | 8 minutes | by path |
| contract | `make test-contract` | a Reef and its Nereid keep the platform's contract: conformance, and each Reef's phase with its reference Nereid; a Nereid against a fake of its tool (`make contract NEREID=`) | a k3d cluster with reference Nereids, or a fake | 10 minutes | the Reef's phases on a pull request, all of them in the batch |
| end-to-end | `make test-e2e` | the journeys work across the platform: `init`, `upgrade`, `images`, the gate, the presentations | a k3d cluster | 15 minutes | the batch |
| real tools | `make test-e2e-<name>` | a real Nereid does its work against the real tool in `k3d-nereus` | a k3d cluster with the real tools | none | after the merge, on the owner's word, never a pull request's gate |

`make checks` keeps its name: what every pull request runs, its help naming the levels it runs: static, unit and integration. The integration level stays in `make checks` until #3451 (`deck-test` leaving `make checks`) moves it by path. Its checks keep their own names, each recorded in `docs/checks/<name>.json`; `make static` runs the static ones of `make checks` in their order.

**A check lives at the lowest level that proves it.** A test that a lower level could prove is moved down and deleted from the level above in the same change. When a higher-level test finds an error and no lower-level test fails, a lower-level test is written first.

**A budget is a ratchet that only goes down.** `scripts/checks/checks layers` shows each level's median over the last passing runs against its budget and its reds on the same tree, so a level over budget is visible and a flake is told from a real red. A level that exceeds its budget gets a cut, not a larger number.

**The slow levels run only where a change reaches them.** `scripts/checks/paths` maps a changed path to the scenes and the phases it reads; a path no row covers asks for the broadest level.

**The old names stay as aliases while they are in use:** `make deck-test` says it is now `make test-integration` and runs it; its recorded history (`deck-test.jsonl`) counts under `test-integration`, so the medians survive the rename. The aliases are removed by a closing issue once no doc, skill or session prompt names the old name.

## Prior art

- Ham Vocke, [The Practical Test Pyramid](https://martinfowler.com/articles/practical-test-pyramid.html) (martinfowler.com, 2018): "Push your tests as far down the test pyramid as you can"; a higher-level test that finds an error with no lower-level test failing asks for a lower-level test; pipeline stages follow speed and scope.
- Martin Fowler, [TestPyramid](https://martinfowler.com/bliki/TestPyramid.html) (2012): broad-stack tests are brittle, expensive to write and slow to run.
- Sunit Parekh, [Guidelines for Structuring Automated Tests](https://www.thoughtworks.com/insights/blog/guidelines-structuring-automated-tests) (Thoughtworks, 2014): unit tests in about 5 minutes, 10 at most; up to 30 minutes from check-in to deployment.
- Fabio Pereira, [Introducing the Software Testing Cupcake (Anti-Pattern)](https://www.thoughtworks.com/insights/blog/introducing-software-testing-cupcake-anti-pattern) (Thoughtworks, 2014): test a feature at the level closest to the code.
- Gayathri Mohan, [Seven guiding principles in testing](https://www.thoughtworks.com/insights/blog/testing/seven-guiding-principles-testing) (Thoughtworks, 2021): the test pyramid should produce faster feedback.
- Marcos Brizeno, [Write better tests in 5 steps](https://www.thoughtworks.com/insights/blog/write-better-tests-5-steps) (Thoughtworks, 2014): an unreliable test is rewritten at a lower level or quarantined, never just re-run.
- Kubernetes' make targets (`make test`, `make test-integration`, `make test-e2e`), and its `test/integration` (an API server and etcd, no controllers); controller-runtime's envtest; Google's test sizes (*Software Engineering at Google*, ch. 11).

## Consequences

- The targets read the same as Kubernetes' and the pyramid's, so a contributor finds a level without learning our words.
- Each level has one place for its budget and one rule for where a check belongs, so the cuts of journey #3448 (the integration level against envtest, scene-core split into contract and end-to-end, `deck-test` leaving `make checks`) have a name to land on.
- The real-tools scenes become `make test-e2e-<name>` in a second step (#3465); `make test-contract` and `make test-e2e` are born when scene-core splits (#3453). Until then a level may have no target yet.
- Two names work for a while, and the history of the old one is read under the new.

*Origin: the owner, 2026-12-18, journey #3448 (the tests follow the test pyramid) and #3210 (the names of the check targets and the test kinds); the table and the choices are the comment of that day on #3210; raw data in Drive `#pontos/raw/2026-12-18/`.*
