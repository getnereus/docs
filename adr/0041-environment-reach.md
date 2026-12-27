# 0041. Environment reach: an Environment serves only the Projects selected, one or many, never a whole Organization

!!! note "In short"
    An Environment serves only the Projects selected explicitly, one or many, each referenced by its id: a sub-project only when it is selected too, and never the whole Organization, since a new Project would get it by default. One selected Project keeps today's shape (`spec.owner` is that Project). Several make the owner their nearest common node and list them in `spec.serves`. A Delivery is refused when its Workload belongs to no Project the Environment serves. Status: Proposed.

**Status:** Accepted

## Context

ADR 0026 (the environment Reef) gives an Environment one `spec.owner`, a node of the tenancy tree (ADR 0015). The owner says who it is for. Two shapes work today: a Project owns it (`nereus environment create pr-123 --owner project/nereus`), or an Organization does (`--owner organization/acme`, `cli/tests/test_environment.py`). Since access flows down the tree (ADR 0027), the first serves the Project and its sub-projects, and the second serves every Project of the Organization.

The owner named a third case on 2026-12-14, in the design of the portal's Organization and Project screens: an Environment shared by a few Projects of an Organization, not all of them. A small Organization has one cloud cluster or one local cluster, and its two or three Projects deploy there. A larger one has a staging cluster for the web Projects and none for the others. One owner node cannot say "these three Projects": their nearest common node may be the Organization, which would also admit every other Project.

Two more facts frame it:

- **Nothing checks today that a Workload may go to an Environment.** `POST /v1/delivery/deliveries` (`api/delivery_routes.py`) requires that the Workload and the Environment exist, and the caller's rights; it never compares the Workload's owner with the Environment's. So "who it is for" is a label, not a rule.
- **The portal's mockup** (`docs/specs/0017-user-onboarding/project-picker.html`, the `Serves` field) lists the Projects an Environment serves, one or many, and the list can change later in Edit.

## Decision

**An Environment serves only the Projects selected, one or many** (owner, 2026-12-14):

| Serves | `spec.owner` | `spec.serves` |
|---|---|---|
| One selected Project, only that Project | that Project (today's shape) | absent |
| Several selected Projects, only those Projects | their nearest common node | the Projects, `[{kind: Project, id}]` |

**Never the whole Organization** (owner, 2026-12-14). An Environment that served every Project of its Organization would serve each new one by default, including a Project that must not use it: a Project is added to an Environment on purpose, one by one. A small Organization with one shared cluster lists its two or three Projects. So `--owner organization/<name>` with no `spec.serves`, which works today, is refused for a new Environment; an existing one keeps working until it is applied again with its Projects.

**A sub-project is served only when it is selected** (owner, 2026-12-14). Selecting a Project does not bring its sub-projects: a sub-project created later would get the Environment by default, the same risk as serving a whole Organization. Each Project served is listed explicitly, by its id. The portal's picker offers "Select with sub-projects" on a Project that has children, a shortcut that ticks the Project and its current descendants by name; a sub-project created afterwards gets nothing until someone selects it. With a single served Project, that Project is still the owner (`spec.owner`, no `spec.serves`): its sub-projects sit under the owner, so the bindings there (ADR 0027) let their people manage the Environment, but their Workloads cannot deploy to it unless the Environment lists them.

**The owner stays one node.** ADR 0015's rule holds: whatever points to the tree names one `owner`, and `catalog check` climbs one parent. The owner answers who manages the Environment: the bindings at that node (ADR 0027) decide who may change or delete it. With several Projects, it is the nearest node above all of them: `triton` and `presentations` give `reefs`, `cli` and `website` give the Organization. The API computes it from `spec.serves`; a person never writes it apart from the list.

**`spec.serves` answers who may deploy there, never who may manage it.** A Project listed there gains no right on the Environment itself. It only becomes a place its Workloads may go.

**A Delivery checks the reach.** The API refuses a Delivery whose Workload's Project is not exactly one of the Projects the Environment serves: its owner, when there is no `spec.serves`, or one of the listed Projects. The check compares the Project itself and never climbs the tree, so a sub-project of a served Project is refused. The refusal names the Environment, the Workload's Project and what the Environment serves, and the command that widens it.

**Removing a Project while it deploys there is refused** (owner, 2026-12-14). The API refuses to drop a Project from `spec.serves` while Deliveries of its Workloads run in the Environment, and the refusal lists them, so the person removes or moves them first.

**Deploying needs two rights** (owner, 2026-12-14): `deploy` on the Workload's Project, and `deploy` with the Environment as its target. Deploying there never needs the right to manage the Environment: the people who deploy are not the people who own it. The market draws the same line: Azure DevOps gives an environment's User role deployments without administration, Octopus Deploy scopes `DeploymentCreate` by Project and by Environment together, and GitLab's protected environments keep an "Allowed to deploy" list apart from Maintainer.

**The right on the Environment is a binding** (owner, 2026-12-14). A small built-in role, `environment-deployer`, holds `environment:environments:deploy`; a binding gives it to a team, so `can-i` and the audit see it like any other right. It is neither a list of teams kept on the Environment (a second authorization system outside the bindings) nor derived from `spec.serves` (that would fold the two checks into one).

**The binding points to the Environment itself** (owner, 2026-12-14), not to its owner node: the owner moves when `spec.serves` changes, and one node holds both production and preview Environments. A binding on one object extends ADR 0027, whose bindings sit on nodes of the tree today.

**Creating an Environment binds the served Projects' teams** (owner, 2026-12-14). The API writes an `environment-deployer` binding on the new Environment for the team of each Project in `spec.serves` (ADR 0040's team per Project), shown and removable, and removes it when the Project leaves the reach. A production Environment swaps it for a smaller team.

**The nearest common node is the owner** (owner, 2026-12-14), not always the Organization: management stays with the people closest to the Projects served, instead of every shared Environment falling to the Organization's `administrators`.

**The commands** (ADR 0013), with the active Project of #1942 (contexts per instance, with the default Organization and Project):

```console
# The active Project: no flag
$ nereus environment create pr-123

# Several Projects: --project repeats
$ nereus environment create web-staging \
    --project nereus/cli \
    --project website
environment/environments/web-staging created (serves cli, website; owner Organization/getnereus)

# Change what it serves later
$ nereus environment apply web-staging \
    --project nereus/cli \
    --project website \
    --project project-1
```

`nereus environment list` gains a `SERVES` column: one Project's path, or the first Projects and a count.

**The portal** shows the `Serves` field as one card: the count and the top-level Projects grouped (`nereus (7), website (5)`), the first three Projects, "Show all" in place up to ten and in the context panel past ten, and one "Change" that opens the panel with checkboxes. Editing an Environment shows the same field, and warns which Projects stop deploying there.

## Prior art

- GitHub's organization secrets and variables: "Repository access", with "All repositories" or "Selected repositories" (`selected_repository_ids` in the REST API).
- Terraform Cloud's variable sets: "Apply globally" or "Apply to specific projects and workspaces".
- Vercel's shared environment variables, linked to the Projects chosen.
- Argo CD's `AppProject`: its `destinations` list where the Applications of a project may deploy, the same question asked from the other side.

## Consequences

- One selected Project keeps today's objects. An Environment owned by an Organization today keeps working, and lists its Projects the next time it is applied.
- The Delivery check is new. Before it is turned on, a run lists the Deliveries it would refuse today, so none breaks silently.
- Moving from several Projects to one, or back, changes `spec.owner`, so the people who manage the Environment change with it. The API answers with the new owner, and the portal warns before saving.

## Delivery in two slices

Today's code is short of the first right: `POST /v1/delivery/deliveries` asks `deploy` on the whole instance (`authorization.instance(..., verb="deploy")` in `api/delivery_routes.py`), not on the Workload's Project, and the built-in `developer` role gets `list, get, create, apply, delete` on deliveries from the Reef's install (`reefs/delivery/deliveries.yaml`, ADR 0040), without `deploy`.

1. **With no new model** (owner, 2026-12-14): the POST asks `deploy` on the Workload's owner; the reach check refuses what is outside it; a second check (`authorization.Also`) asks `environment:environments:deploy` on the Environment's owner node; `developer` gains `deploy` on deliveries; and before the checks are turned on, a dry run lists the Deliveries they would refuse.
2. **The binding on the Environment** (delivered, #3300): a binding that points to one object, the `environment-deployer` role, and the bindings written when an Environment is created or its reach changes. The Environment is the node `node:environment/<name>.<uid>` under its owner; a binding on it names the bare name and carries the Environment's uid in an annotation, and grants only while that uid is the live Environment's ([ADR 0027](0027-teams-roles-and-users.md)). The Environment records, in an annotation the API owns, the Projects whose binding was written. Every apply, an unchanged one included, writes the bindings of the Projects served and not recorded, to each Project's team, named `<environment>-<project id>-deployer-<digest>` and labelled for the Project, and records them. The record keeps only that a binding was written: every apply finds the bindings labelled for the Environment and deletes those whose Project it no longer serves, so one whose delete failed is found again by its labels (#3446); a Project that leaves serves leaves the record, and deleting the Environment deletes its bindings.

A binding a person removed stays recorded, so it is not written again while its Project stays served. One that could not be written (no team yet, a role `environment-deployer` that is not the built-in one, a write that failed) is not recorded: the apply says why and what to run, never fails, and the next apply writes it. `nereus environment get` shows each served Project and whether its team may deploy, and a deploy refused for a Project served but not bound says so, only to a person who may get the Environment, asked where its GET asks, at its owner (#3446): everyone else reads the same words whatever exists (#3299).

**A Delivery's logs and its Delete ask as its deploy does** (owner, 2026-12-26): `logs` or `delete` at the owner of its Workload, and `deploy` on its Environment. A Workload or an Environment that is gone is asked on the instance.

**Reading a Delivery asks at the owner of its Workload too** (owner, 2026-12-26): `list` or `get` there, or on the instance. Its Environment is not asked. A Delivery the person may not read is left out of the list, and its `GET` answers as a name that does not exist.

A removal by hand is not a lasting revoke (owner, 2026-12-17): whoever may apply the Environment can take the Project out of serves and put it back, and its binding is written again. To keep a served Project's team from deploying, stop serving the Project.

*Origin: the owner's decisions of 2026-12-14 in the design session of the Organization and Project screens (branch `docs/org-mockup`): an Environment serves the Projects selected, one or several, changeable later. Raw data in `#pontos/raw/2026-12-13/` and `#pontos/raw/2026-12-14/`. Rewritten the same day: no Environment serves a whole Organization, since a new Project would get it by default; then the open questions were settled (refused removal, two rights to deploy, the binding on the Environment, the nearest common node), after a second opinion that compared them with Azure DevOps, Octopus Deploy, GitLab and Argo CD.*

*Rewritten 2026-12-17: the second slice delivered (#3300), then its bindings recorded on the Environment and bound by a uid annotation, after the owner's review; raw data in Drive `#pontos/raw/2026-12-17/`.*
