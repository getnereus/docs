# Clusters

Read this before creating, deleting or naming a k3d cluster, and before writing an end-to-end test phase that creates one. The rule in one line: [Rules](rules.md).

## The kept cluster

- **`k3d-nereus` is production** (owner, 2026-10-30, #628; it was two clusters in all, #556): it runs Triton and is the dogfood and inception of Nereus (Nereus runs on Nereus). Never delete it, recreate it or run a test in it.
- **Name it:** any command on the kept cluster names it (`--context k3d-nereus`).
- **The guard:** `.claude/hooks/guard-kept-cluster` refuses an agent's `nereus init` that would land on it (#822): `--create-cluster` with no `--name`, `--name nereus`, or the current context. It also refuses `make kept-update`, also inside a tmux window, unless the owner's go holds: the mark `/land e2e` left on the session (#2538), its `until HH:MM` before the end, or its `always`, which also holds after a `/clear` or a resume of the session. The owner's own terminal has no hook.

## The throwaway clusters

- **One per agent, for tests** (`make test-e2e-platform`, `make test-e2e-release`, `make test-e2e-environment`), three at most at a time.
- **The name** comes from `test/lib/cluster` (#883): `nereus-scn-<id>-<six characters of a UUID>`, with the whole id of its worktree: `nereus-scn-883-a3f9c2` from `../nereus-883-<slug>`, `nereus-scn-20261103-1450-a3f9c2` from an order's worktree, `nereus-scn-main-a3f9c2` from the main clone.
- **A re-run keeps the name:** `.scene-clusters/<test>`, which git ignores, keeps it and says which test a cluster is for; `--name` overrides it.
- **The test deletes the cluster when it ends.**
- **The machine is checked first** (#4576): before anything is built, a helm older than 4, or port 5111 held by another than Nereus's registry, ends the test with what to do.
- **The host's search domains answer NXDOMAIN** in a throwaway cluster's CoreDNS (#4576): the test names a ConfigMap in `NEREUS_K3D_DNS`, mounted only into a cluster it creates, never the kept one.
- **A failed test says why a Nereid is not Ready** (#4576): the reason and message of its `Ready` condition, printed before the cluster is deleted.
- **A fourth is refused:** before anything else, a test that would make a fourth cluster refuses with a line naming the three and exits non-zero. Inside a heavy-run slot (`HEAVY_RUN_SLOT` set), heavy-run has admitted the test by the machine's load and the count does not refuse (#3183); by hand, the limit holds. A test started from a shell inside a heavy-run slot (`HEAVY_RUN_SLOT` inherited) skips both limits: start tests through `heavy-run` or `scripts/merge/batch`, never from inside another slot.
- **A phase that creates a cluster** calls `test_e2e_parallel_cluster`; it counts toward the three, outside a heavy-run slot (inside one, heavy-run admitted the test's own cluster only, and its phases' clusters are not counted: #3183). A test stopped by a signal (`checks record` forwards it to the test's process group, #2624) stops its phases and deletes their clusters.
- **`make test-contract` with every phase asks for a second cluster** (#3950, `test/lib/second`): `environment`, `pronoe` and `tenancy` run there beside the lanes, on the images of the first. It is a second `heavy-run`, with its own slot, asked for once the images are built. With no slot by the time the lanes end, or after 10 minutes, the three run on the first cluster after the lanes, so the first never waits for a slot. A run narrowed to some phases has one cluster. A stop deletes both.
- **An orphan is deleted by the next test** (owner, 2026-12-20, #2640): a test killed with SIGKILL runs no trap and leaves its cluster. Each test's reservation holds its pid and start time; the next test's admit deletes a throwaway cluster whose reservation names a process that has ended, and prints `Deleted orphan cluster <name>`. A cluster with no reservation is never touched; one kept with `--keep-cluster` gives its reservation up when its test ends.
- **Its own kubeconfig:** a test exports a kubeconfig of its own, in a private folder (`mktemp`, mode 0700) deleted when it ends, and fails when the shared current-context moved (#626).
- **Never delete a cluster you did not create** (an orphan the admit deletes is the one exception); with three running, show them (`k3d cluster list`) and wait.

## The caches are not clusters

The end-to-end tests' pull-through caches (`test/lib/cache`, #563) are k3d registries: three containers (`k3d-nereus-cache-docker`, `-quay`, `-ghcr`) on `127.0.0.1` that the tests keep between runs, so a second run pulls nothing from the internet.

## When production breaks

- **Production may break; when it does, stop the line** (owner, 2026-11-04, #946): the owner is the only user of the kept cluster, so a deploy goes there on the owner's go even when it may break it. When it breaks, everything else stops until it is fixed and back; then what let it break becomes an issue, because the goal is a better deploy, with fewer and fewer incidents. The fix goes to the system, never to a person. This is about deploying: tests stay on the throwaway clusters (next rule). Learn more: [jidoka](https://global.toyota/en/company/vision-and-philosophy/production-system/) (Sakichi Toyoda, Toyota) and [andon](https://mag.toyota.co.uk/andon-toyota-production-system/), where any team member may stop the line; [If it hurts, do it more often](https://martinfowler.com/bliki/FrequencyReducesDifficulty.html) (Martin Fowler, 2011); [the error budget policy](https://sre.google/workbook/error-budget-policy/) (Steven Thurgood, Google), which halts changes until the service is back and is no punishment; [blameless postmortems](https://sre.google/sre-book/postmortem-culture/) (John Lunney and Sue Lueder, Google).
