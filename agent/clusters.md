# Clusters

Read this before creating, deleting or naming a k3d cluster, and before writing a scene phase that creates one. The rule in one line: [Rules](rules.md).

## The kept cluster

- **`k3d-nereus` is production** (owner, 2026-10-30, #628; it was two clusters in all, #556): it runs Triton and is the dogfood and inception of Nereus (Nereus runs on Nereus). Never delete it, recreate it or run a test in it.
- **Name it:** any command on the kept cluster names it (`--context k3d-nereus`).
- **The guard:** `.claude/hooks/guard-kept-cluster` refuses an agent's `nereus init` that would land on it (#822): `--create-cluster` with no `--name`, `--name nereus`, or the current context. It also refuses `make kept-update`, also inside a tmux window, unless the owner's `/land e2e` left its mark on the session (#2538). The owner's own terminal has no hook.

## The throwaway clusters

- **One per agent, for tests** (`make scene`, `make scene-release`, `make scene-environment`), three at most at a time.
- **The name** comes from `test/scene-cluster` (#883): `nereus-scn-<id>-<six characters of a UUID>`, with the whole id of its worktree: `nereus-scn-883-a3f9c2` from `../nereus-883-<slug>`, `nereus-scn-20261103-1450-a3f9c2` from an order's worktree, `nereus-scn-main-a3f9c2` from the main clone.
- **A re-run keeps the name:** `.scene-clusters/<scene>`, which git ignores, keeps it and says which scene a cluster is for; `--name` overrides it.
- **The scene deletes the cluster when it ends.**
- **A fourth is refused:** before anything else, a scene that would make a fourth cluster refuses with a line naming the three and exits non-zero.
- **A phase that creates a cluster** calls `scene_parallel_cluster`; it counts toward the three. A scene stopped by a signal (`checks record` forwards it to the scene's process group, #2624) stops its phases and deletes their clusters.
- **Its own kubeconfig:** a scene exports a kubeconfig of its own, in a private folder (`mktemp`, mode 0700) deleted when it ends, and fails when the shared current-context moved (#626).
- **Never delete a cluster you did not create;** with three running, show them (`k3d cluster list`) and wait.

## The caches are not clusters

The scenes' pull-through caches (`test/scene-cache`, #563) are k3d registries: three containers (`k3d-nereus-cache-docker`, `-quay`, `-ghcr`) on `127.0.0.1` that the scenes keep between runs, so a second run pulls nothing from the internet.
