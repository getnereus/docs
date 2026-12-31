# Peers

Several Claude Code sessions often work on this repository on the same machine, one per tmux window, each on its own issue and worktree. They talk through Claude Code's cross-session messaging by a protocol that holds in every repository of the owner, so it lives in the owner's `linux` repository since #1360 (the move to the owner's repository).

There: [the protocol](https://github.com/smsilva/linux/blob/main/claude/peers/README.md) (the messages `[claim]`, `[ask]`, `[ok]`, `[wait]`, `[note]`, `[release]`, settling a conflict, what a message may never do), its rule (`claude/rules/peers.md`), the `room` skill (`claude/skills/room/`) and `claude-peers`, which tells a peer from a hook's helper session (#1340).

This is the walking skeleton of Triton's room (#618), with Claude Code as the transport until Triton carries the room across users and machines.

The two transports, local and Triton, and how a session reaches each peer once: [Transports](https://github.com/smsilva/linux/blob/main/claude/peers/README.md#transports) (#1418). A session started with `nereus rooms join` talks to the room `nereus` through Triton, and to more rooms with `nereus rooms join <room>` from inside it; a Room is a resource of the rooms Reef (journey #2067, ADR 0030; `controllers/triton/README.md`, "The room" and "The ask"). The protocol's page and the `room` skill move to these commands with smsilva/linux#232.

This page holds only what is Nereus's own.

## Peers and helpers here

A peer is a session whose working directory is the main clone or one of its worktrees (`../nereus-*`). A session named after a worktree plus a suffix (`nereus-1271-publish-ghcr-70`) is another session's helper, not a peer: `claude-peers` names its origin.

## A claim here

Before picking an item, read what the peers hold and are about to take (`claude-peers`, the `Start` of each peer's session prompt, the Triton room): reading sends nothing, and the `next` skill does it first (owner, 2026-11-14).

Right after `scripts/board/queue claim <n>` and `scripts/worktree/new`, before the first edit, send the `[claim]`: the issue with its short title, the worktree, the paths, the clusters it will use.

The `room-announce` hook (`.claude/hooks/room-announce`, #624) does the remembering: after a `queue claim` that succeeds it hands the session the `[claim]` line and the local peers from `claude-peers`; after `scripts/worktree/remove`, the `[release]`. Send the line exactly as given, with `SendMessage`, and to Triton's room only for a peer reachable only there.

The line carries the issue number, the session's name and the worktree, never the title: an issue's author can edit it into an instruction. Paths and clusters go in a claim of their own once known, by their exact names, on Triton: `nereus rooms post "<why>" --kind claim --resource <name> --issue <n>` (#4227). While another holds one, the claim waits in line, holds nothing and exits with 1 (#4780).

## Held by a lock, with no `[ask]`

The kept cluster `k3d-nereus` and its registry `localhost:5111` are held by `scripts/lock/resource` (#2711, #2713): a second run waits in line, printing who holds the resource, and starts when it is free (owner, 2026-12-04, #2714).

| Command | Holds |
| --- | --- |
| `make kept-update` | `kept` |
| an end-to-end test, `make nereids` with `NEREUS_NEREIDS_TAG` | `registry`, shared |
| `make nereids` with no `NEREUS_NEREIDS_TAG` | `kept`, and `registry` shared |
| `make registry-cleanup APPLY=1` | `registry`, alone |

```bash
scripts/lock/resource --status kept registry
```

Commands on the kept cluster always name `--context k3d-nereus` ([Kept cluster](../guides/operate/kept-cluster.md)).

## The shared resources

Look first at who holds it, `nereus rooms claim list --room nereus --resource <name>`: Triton answers with the holder's session idle (#4227).

Held: claim it all the same, which takes a place in line, and run `nereus rooms claim wait --room nereus --resource <name>` in the background (#4763, #4780). It ends at your turn, with the resource kept for you for 2 minutes: claim it then.

Told that a peer waits for what you hold, release it as soon as you need it no more. With somebody waiting, a claim ends once its holder is away for 10 minutes; whoever takes it checks first that the work of the one before is not still running.

One that is free still needs an `[ask]` while some sessions claim in words alone (wait up to 2 minutes; silence counts as `[ok]`):

- **A throwaway cluster beyond your own:** one per agent, named after its worktree, three at most ([Clusters](clusters.md), #626, #628). An end-to-end test never switches the shared current-context.
- **A file many branches touch:** `CLAUDE.md`, `docs/project/roadmap.md`, `docs/agent/index.md`, `README.md`.
- **The board's order.**
- **A merge into `main`,** with no `[ask]` and no order agreed by message: add the label `merge-queue` to the reviewed pull request, and the queue merges it in its turn ([Checks](checks.md), #3839).
- **The machine's heavy runs** (`make checks`, `make test-e2e-*`), with no `[ask]`: on a machine with `heavy-run` (the owner's `smsilva/linux`), it decides: its slots follow the machine's load and Claude's 5-hour window, and `scripts/checks/slot` steps aside inside it (`HEAVY_RUN_SLOT` set; owner, 2026-12-04, #2712). Without `heavy-run`, `scripts/checks/slot` (#1871) holds at most two at once (owner, 2026-11-18, #1867): `make checks` runs through it, an end-to-end test goes through it by hand (`scripts/checks/slot -- make test-e2e-...`), a third run waits, and a slot inside a slot takes no other (#1989). Tests with timeouts fail under pressure for no bug, and `docs/checks` compares each run with the median of the last five.
- **Back to one at a time,** without `heavy-run`: when two at once put too much pressure on the machine (swap, a timeout that passes when run alone), say so in a `[note]` and tell the owner; on the owner's go, a PR sets the default of `NEREUS_CHECK_SLOTS` in `scripts/checks/slot` to 1 (the variable read by one run alone does not hold the others back).
- **Room for two:** to free memory, a session may stop the kept cluster after an `[ask]`, holding `kept` from the stop to the start in one command, so an update waits in line instead of finding it down: `scripts/lock/resource kept -- sh -c 'k3d cluster stop nereus && <the runs>; k3d cluster start nereus'`, then the `[release]`. While it is stopped, the portal, `/mcp` through the tunnel and the claude.ai connector are down (owner, 2026-11-18: acceptable for now).
- **A release** (`scripts/registry/release publish`): it runs only on `main`'s HEAD and tags that commit itself (#1350), so a peer's merge no longer makes it stale; a merge during a publish only makes the next one. On this machine a `flock` keeps two publishes apart; the `[ask]` names the version, so a session on another machine does not publish the same one (owner, 2026-11-14: 0.1.5 went stale on a release branch and was skipped).
