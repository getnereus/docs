# 0040. Organization creation and node teams: creating an Organization is a right granted by a binding, every tenancy node has its team, and developer and team-lead are built-in roles

!!! note "In short"
    Creating an Organization is a right of ADR 0027's model: a rule `tenancy:organizations:create` in a role bound at the instance. No instance setting chooses who may create one, and by default a User cannot. Whoever creates an Organization becomes a member of its `administrators` team, bound to `administrator` on it, and acts only where a binding reaches. Every Project gets a team of its own name, bound to `developer`, with its `tech-lead` position bound to `team-lead`. Those two roles join `administrator` as built in, shipped by the `authorization` Reef: they come back when deleted, but unlike `administrator` they can be edited. A team-lead manages members and invitations only for the team where it is `tech-lead`, checked by the API on every write and on invitation reads. Status: Accepted (owner, 2026-12-10).

**Status:** Accepted

## Context

Spec 0017 (user onboarding, journey #2879) needs three answers before its code: who may create an Organization, which teams a new Organization or Project starts with, and which roles those teams are bound to.

On 2026-12-07 the owner answered with an instance setting, `organizationCreation`: `invite-only` (the default, only `nereus-admins` and the `administrator` role) or `open` (any person with a User creates an Organization and becomes its administrator). Spec 0017 and #2881 (this ADR) record that answer. On 2026-12-10 the owner replaced it before the night run (journey #2879, comment of 2026-12-10). There is no global setting. Creating an Organization is a right of the current model, granted by a binding like any other.

ADR 0027 (teams, roles and Users) gives the model this ADR builds on. A role is a list of rules, `<reef>:<kinds>:<verbs>`. A binding gives a role to a team, a position in a team or, as the exception, one User, on a node of the tenancy tree or on the whole instance; it holds at that node and every node under it. A team sits on one node, and access derives from membership. Only `administrator` (`*:*:*`) is built in. `viewer`, `developer` and `team-lead` are samples a person applies by hand.

ADR 0039 (object identity) gives Organizations, Projects and, since #2883, Teams a random id in `metadata.name`. An Organization's NAME is unique on the instance, and a Team's NAME is unique per owner node, so every Organization can have its own `administrators` team and every Project its own team without collisions.

What the code does today, as #2880 (today's onboarding on the CLI, run on a throwaway cluster on 2026-12-10) found:

- A plain User's `nereus org create` is refused: `ana may not create tenancy/organizations at the instance`. A new Organization is checked on its parent, which for a root is the instance (`api/tenancy_routes.py`, `asked_nodes`). An existing one is checked on itself.
- `nereus org create` and `nereus proj create` make no team and no membership. #2887 builds that on this ADR.
- `nereus authorization role list` shows only `administrator` as built in. `reefs/authorization/admission.yaml` lets only `administrator`, with its exact `*:*:*` rule, carry the `built-in` annotation, and keeps that role from being changed or deleted.
- The sample `developer` (`reefs/authorization/samples/developer.yaml`) gives no `create` on environments. Spec 0017 expects a Project's member to answer yes to `nereus can-i create environment/environments`.

## Decision

### Creating an Organization is a right granted by a binding

**No `organizationCreation` setting** (owner, 2026-12-10). There is nothing to store, in core or in the tenancy Reef's Mandate, so the question #2881 left open (where the setting lives) disappears.

**The right is the rule `tenancy:organizations:create`, in a role bound at the instance**, which is the root of the tenancy tree: a binding with no `spec.owner` (ADR 0027). The check already in place asks for exactly this rule. A new root Organization is checked on the instance, and an existing one on itself.

**By default a User cannot create an Organization.** Logging in or having a User grants nothing (ADR 0027, spec 0011). Only `administrator` at the instance and the `nereus-admins` emergency exit can create one until someone binds the right to a User or a team.

**The right is given with ordinary commands**, through any role that carries the rule. For example, with the sample role the Reef ships for it:

```console
# A role that may only create Organizations
$ nereus authorization role create organization-creator \
    --rule tenancy:organizations:create
authorization/roles/organization-creator created

# ana may create her own Organizations
$ nereus authorization binding create ana-organization-creator \
    --role organization-creator \
    --user ana
authorization/bindings/ana-organization-creator created
```

**The `authorization` Reef ships `organization-creator` as a sample, not as a built-in role** (owner, 2026-12-10). No profile needs it on day one, so an administrator applies it, or writes their own, when someone must create Organizations.

**"Any person with a User may create an Organization" waits for a case** (owner, 2026-12-10). The former `open` mode has no subject today: a binding names a team, a position or one User, and teams sit on a tenancy node, never on the instance. When a case comes, a subject for every User of the instance (as OpenShift binds `system:authenticated:oauth`) gets its own ADR, rather than a setting.

**The right is harmless on the nodes that exist.** A binding at the instance does flow down to every node of the tree (ADR 0015, ADR 0027): `ana` holds `tenancy:organizations:create` on every Organization and Project. It grants nothing there, for two reasons. First, the rule names one kind and one verb: no read, no change, no delete, and no other kind. Second, an Organization is always a root (`reefs/tenancy/organizations.yaml`: "the root of the tree: it has no parent"), so creating one is only ever asked at the instance, never under an existing node. A User who holds the right therefore acts only on:

- the Organizations they created, through the `administrators` team they join (below);
- the Organizations, Projects or teams where a binding gives them a role, whether directly, through a team they were invited into, or through a position they hold.

**The API writes a new Organization's objects as itself, after checking the caller once** (spec 0017, "The API writes the onboarding objects"). It writes the Organization, its `administrators` team, the creator's `Member` and the team's `Binding` in one convergent operation. Before the operation the creator holds only the create right, so the writes cannot be checked as the creator's own. Each write is an apply keyed by a deterministic name: running it again converges, and nothing is rolled back.

**A NAME that exists is refused, unless the caller already administers it** (no confused deputy). Since the API writes as itself, a create whose Organization NAME already exists is refused as it is today (`AlreadyExists`), unless the caller already holds `administrator` on that Organization. Only then is it the caller's own retry, completing what a partial failure left. A convergent re-run therefore never writes the caller's `Member` into someone else's `administrators` team. The same holds for `proj create` and its Project's team.

### Every tenancy node has its team

**Every Organization has a team `administrators`** (owner the Organization). It is bound to `administrator` on that Organization by a binding at the Organization's node. The creator is its first member, in the position `owner`. Inviting a person into `administrators` makes them an administrator of that Organization and of everything under it, and of nothing else.

**Every Project has a team named after the Project** (owner the Project), with two bindings at the Project's node:

- `developer` to the whole team;
- `team-lead` to the team's position `tech-lead`.

The Project's creator is its first member, in the position `tech-lead`. Further teams in a Project come from `nereus teams create`, as today.

**Who may create a Project is unchanged:** any holder of `tenancy:projects:create` at the parent node, which in practice means a member of the Organization's `administrators` team.

**The node's team is created with the node, never inferred later.** A team is an object like any other: it can be renamed (ADR 0039) and its members change. The API refuses to remove the last member of an `administrators` team (spec 0017, #2889). The binding that gives the team its role is guarded too (see Consequences).

**The binding names follow the node, with no person's name in them**, so every Organization and Project spells them the same way. The implementation (#2887) picks the exact spelling within ADR 0039's grammar.

### The built-in roles: administrator, developer and team-lead

**`developer` and `team-lead` become built in, beside `administrator`** (owner, 2026-12-07): present on every instance that has the `authorization` Reef, and recreated when missing. Recreating means "create if missing", never an apply over an existing role, so a person's edits survive.

**The `authorization` Reef ships all three, and `nereus init` (#4295) recreates a missing one** (owner, 2026-12-10). Core checks nothing until that Reef is installed, so the roles arrive with the Reef that reads them, as ADR 0027 already has `administrator` do; `nereus init`, which the owner named on 2026-12-07, restores one a person deleted.

**`administrator` stays locked; `developer` and `team-lead` are editable** (owner, 2026-12-07). An instance may widen or narrow them. It cannot lock itself out by doing so, because `administrator` is never changed. `nereus authorization role list` shows all three as built in and marks which one is locked. The annotation that carries the difference is the implementation's choice. Today's `built-in` annotation and its admission policy keep meaning "locked", and stay `administrator`'s alone.

**What each role grants.** The owner's words (2026-12-07, spec 0017) are: `developer` gets "create, apply, list, get, delete on every kind of the Project's Reefs, nothing on authorization"; `team-lead` gets "developer, plus `authentication:invitations:*` and `teams:members:*`". The table below reads those words, narrowed so `developer` reads only the Reefs it names; the owner accepted it, narrow reads included (owner, 2026-12-10).

| Role | Rules | Meaning |
|---|---|---|
| `administrator` | `*:*:*` | Every verb on every kind of every Reef, present and future (ADR 0027, unchanged). |
| `developer` | `environment:environments:list,get,create,apply,delete`; `build:builds:list,get,create,apply,delete`; `delivery:deliveries:list,get,create,apply,delete`; `release:releases:list,get,create,apply,delete`; `tenancy:projects:list,get`; `teams:teams,members:list,get` | Reads and writes the workload a Project runs. Reads the Project and its teams. Reads and writes nothing on `authorization`, `authentication` or any other Reef. |
| `team-lead` | everything in `developer`; `teams:members:create,delete`; `authentication:invitations:*` | A developer who also brings people into the team and takes them out: invitations (#2884, #2888) and members (#2889), only on the team where it is `tech-lead`, for every write and for invitation reads (below). |

The Reef names are the ones the API checks: `environment`, `build`, `delivery` and `release` are each Reef's `REEF` (`cli/src/nereus/environment_service.py`, `release_service.py`, and so on).

**`developer` now creates Environments**, unlike the sample it replaces (#2880's finding 11). That matches spec 0017's journey, where a person invited into a Project's team creates an Environment there.

**`developer` reads only the Reefs it names, not `*:*:list,get`.** The samples' `*:*:list,get` reads every Reef at the node and below, present and future. That would include invitations, bindings, the `authentication` Reef's Tokens (whose spec names a `secretRef`), and any Reef added later, such as one holding secrets. Naming the Reefs keeps "nothing on authorization" true for reads too. Rules are additive (no deny, no exception to a `*`, as in Kubernetes RBAC), so a workload Reef installed later is not covered until it is added to the role.

**A workload Reef declares, in its manifest, the kinds a developer works with, and the `authorization` Reef adds them to the built-in roles when that Reef installs** (owner, 2026-12-10). #3102 builds it (see Consequences).

**`team-lead` reaches only its own team, checked by the API** (owner, 2026-12-10, spec 0017's A01 line; widened to every member and invitation route by the owner's acceptance of the review fixes, 2026-12-10). The rules `teams:members:create,delete` and `authentication:invitations:*`, bound at a Project, hold at that Project and every node under it, and ADR 0027's guard covers positions only. Alone, they would let a team-lead add anyone, themselves included, to any team under the Project, including one bound to a stronger role; remove the members of another team; and list, revoke or re-issue ("new link") another team's invitation, then accept the re-issued link itself, an escalation into that team. So the API adds a check of its own on every write to a team's members or invitations (adding or removing a member; creating, revoking or re-issuing an invitation) and on every read of invitations (list and get): it needs `administrator` on the team's node, or being that team's `tech-lead`. The rules stay in the role; the check narrows where they act. The check holds whatever role carries the rules, so a custom role with `teams:members:create` or `authentication:invitations:*` does not bypass it either.

**"`administrator` on the team's node" means a binding of the built-in `administrator` role** that reaches the caller (directly, through a team or through a position) at the team's node or above, the instance included. It is the role by name, not any role that happens to hold `*:*:*`: the built-in role is locked, so its name cannot be given to a narrower or wider set of rules, while a custom role's rules can change at any time.

**The position an invitation carries is checked against the inviter when the invitation is created** (ADR 0027's position guard). The API writes the `Member` itself when the invitation is accepted, so the guard cannot run against the inviter later. At creation, a position that a binding names (such as `tech-lead`) is accepted only from who may create bindings at that binding's node; otherwise a team-lead could mint new tech-leads with `--position tech-lead`.

**Bindings hold where they are made.** A role bound at a Project holds there and below (ADR 0027). The node teams' bindings sit on their own node, so a Project's developers can do nothing in a sibling Project or at the Organization.

## Prior art

- **OpenShift project self-provisioning** ([About project creation](https://github.com/openshift/openshift-docs/blob/main/modules/about-project-creation.adoc), [Disabling project self-provisioning](https://github.com/openshift/openshift-docs/blob/main/modules/disabling-project-self-provisioning.adoc)): "Access to the API is granted to developers with the `self-provisioner` role and the `self-provisioners` cluster role binding", and after creation "The API server then assigns the requesting user to the `admin` role for that project"; "You can prevent an authenticated user group from self-provisioning new projects". OpenShift also models the right to create the top node as a role plus a cluster-wide binding, with the creator made admin of what they created. Nereus takes the same shape with the opposite default: no one holds the binding until someone gives it.
- **Google Cloud's Project Creator role** ([Managing default organization access](https://docs.cloud.google.com/resource-manager/docs/default-access-control)): "When an organization resource is created, Google Cloud grants all users in your domain the Billing Account Creator and Project Creator roles by default", and "you can grant the Billing Account Creator and Project Creator roles to specific principals and remove the default domain-wide role assignments from the organization resource". Creating a node is a role bound on its parent, not a product setting. A role carrying `tenancy:organizations:create` at the instance follows it.
- **Kubernetes RBAC** ([Using RBAC Authorization](https://kubernetes.io/docs/reference/access-authn-authz/rbac/)), already credited in ADR 0027: "Permissions are purely additive (there are no "deny" rules)". That is why `developer` names its Reefs instead of excluding `authorization`.
- **GitHub teams** ([About teams](https://docs.github.com/en/organizations/organizing-members-into-teams/about-teams)), credited in ADR 0027: a team is both the org chart and the subject of access. Here every node starts with one, so access to a new Organization or Project has a team to derive from from the first minute.

## Consequences

- **ADR 0027 is rewritten in place** (`docs/agent/adr.md`, before v1.0.0): its paragraph on the roles now says that `developer` and `team-lead` are built in and editable, and points here.
- **The team-lead check** (every write to a team's members or invitations, create, delete and new link, and every read of its invitations, needs the built-in `administrator` bound at the team's node or above, or that team's `tech-lead` position) belongs to the API's member and invitation routes: #2889 (members) and #2884, #2888 (invitations). The invitation routes also check the invitation's position against the inviter at creation (ADR 0027's position guard).
- **A workload Reef's developer kinds in its manifest** are #3102: each CRD of the Reef declares its verbs in the annotation `<API_GROUP>/developer-verbs`, the Reef object carries them in `spec.developerKinds`, the Reef's install merges them into `developer` and `team-lead` (a person's own rules stay), and its delete takes away only the rules it added, recorded on each role.
- **#2887** (org create and proj create make their teams) builds on this ADR: the `administrators` team, the Project's team, the creator's `Member` and the bindings, written by the API as itself after one check, with a NAME that exists refused unless the caller administers it.
- **The `authorization` Reef** gains `developer` and `team-lead` as built-in, editable roles, replacing the samples of the same names, and a sample `organization-creator`. Its admission policy keeps `built-in` for the locked `administrator`. Editable built-in roles get their own marker, and `role list` shows them. Today `role list` shows only `administrator` as built in (#2880's finding 11).
- **`nereus init`** (#4295) recreates a missing built-in role without overwriting an edited one.
- **The last administrator stays whatever is deleted.** Corrected 2026-12-26 from the owner's decision on #3418 (the Roles screen) that the API refuses to remove the last administrator, which the implementation reads for an Organization too: the API also refuses to delete or change the binding that gives an Organization its last administrator ([ADR 0027](0027-teams-roles-and-users.md)). The `administrators` team itself is deleted only once no binding names it, so it is covered too.
- **#3081** (`nereus can-i --project` sends the NAME, never resolved to the node's id a binding stores since #2803): until it is fixed, `can-i` answers no for every node team's binding on an Organization or Project created after #2803, and `--user` reports the node as missing. Every new node gets bindings under this ADR, so the bug shows on every one of them. This ADR does not decide the fix.
- **#3083** (the reference authorization Nereid grants nothing through a team): the profile `reference` cannot prove access derived from a node team. A member of a Project's team is refused there, while the `openfga` Nereid allows it. Which scene proves team-derived access is #3083's to decide, not this ADR's.
- **Spec 0017** loses its `organizationCreation` section ("Who may create an Organization") and the setting's storage among its open points. Its "The API writes the onboarding objects" section checks "the right" instead of "the setting", and its A01 line names "the right" instead of "the setting" and states the team-lead check above for every member and invitation route. Its line that `nereus init` seeds `developer` and `team-lead` with `teams:members:*` follows this ADR: the `authorization` Reef ships them, `nereus init` only recreates a missing one, and `team-lead` holds `teams:members:create,delete`. That spec update is #2887's.
- **OWASP A01 (broken access control):** creating an Organization goes through the same check as every other write and fails closed. The creator's administrator role is scoped to the node created, the right to create grants nothing on existing nodes, and a NAME that exists is never taken over. A team-lead adds and removes members, and creates, reads, revokes and re-issues invitations, only for the team where it is `tech-lead`, and an invitation's position is checked against the inviter, so it cannot hand out more access than its team holds.

## Open questions

- **The position of an Organization's creator:** `owner` for now, as spec 0017 writes it. No binding names it, so it grants nothing beyond membership of `administrators`. Whether `owner` should carry anything (for example, deleting the Organization) is open.

*Origin: the owner's decisions of 2026-12-07 (spec 0017, PR #2878: a team per node, developer and team-lead built in and editable) and of 2026-12-10 on the journey #2879 (no `organizationCreation` setting: creating an Organization is a right of ADR 0027's model, granted by a binding; by default a User cannot; the creator joins the Organization's `administrators` team and acts only where a role reaches), the owner's acceptance on 2026-12-10 of every recommendation of the draft's open questions (the team-lead's reach, who ships the built-in roles, the rule table, workload Reefs installed later, a sample `organization-creator`, no subject for every User yet), the owner's acceptance on 2026-12-10 of the review fixes (the team-lead check on every member and invitation write and on invitation reads, an invitation's position checked against the inviter at creation, `administrator` meaning the built-in role by name, ADR 0027 pointing here, and spec 0017's drift handed to #2887), with the findings of #2880 and a second opinion on the Fable model; raw data in Drive `#pontos/raw/2026-12-07/` and `#pontos/raw/2026-12-10/`.*
