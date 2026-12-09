# Triggers

The map of `.claude/hooks/guide-on-trigger` (#3012): on a session's first touch of an area, the hook names the guide page to read. How it works is in [Saving tokens](tokens.md). This page is its data, and a change here is a change of Markdown only.

## The map

A `path` row matches an `Edit` or a `Write` of a file under that folder of the checkout; a `command` row matches a `Bash` call that runs those words.

| Kind | Match | Page |
|---|---|---|
| path | `cli/` | `docs/agent/cli.md` |
| path | `api/` | `docs/agent/api.md` |
| path | `docs/specs/` | `docs/agent/pillars.md` |
| path | `docs/adr/` | `docs/agent/adr.md` |
| command | `k3d cluster` | `docs/agent/clusters.md` |
| command | `gh pr create` | `docs/agent/checks.md` |

A new row needs no change in the hook: `test/guide-on-trigger` checks that each page exists.
