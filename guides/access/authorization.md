# Authorize a team

Give a team a role on a node of the tenancy tree: every member gets it by joining and loses it by leaving, and the Nereus API asks the authorization Reef before every read and write.

## Before you start

- A cluster from [Prepare the cluster](../../start/init.md) with `--profile internal-developer-platform`: it brings the teams Reef, the authorization Reef and its Nereid `openfga` with the default Mandate that turns the check on. Before that Mandate exists, only `nereus-admins` passes.
- A Project to own the team, from [Know whose each thing is](tenancy.md): `project/payments` below.
- [Tenancy and access](../../concepts/tenancy-and-access.md) tells a User, a Team, a Role and a Binding apart.

## Steps

### 1. Register the people

[`nereus user create`](../../specs/cli/reefs/authorization.html#user-create) records the e-mail the person's first sign-in is matched with. A login with no User may do nothing.

```bash
nereus user create ana --email ana@example.com
```

``` { .text .output title="output" }
✓ core/users/ana created
```

```bash
nereus user create bruno --email bruno@example.com
```

``` { .text .output title="output" }
✓ core/users/bruno created

Next steps:

  nereus teams create <team> --owner project/<project>
```

### 2. Make the team and name its tech lead

[`nereus teams create`](../../specs/cli/reefs/teams.html#team-create) makes the team under its Project; [`nereus teams member create`](../../specs/cli/reefs/teams.html#member-lead) adds a member, here with the position `tech-lead`.

```bash
nereus teams create payments --owner project/payments
```

``` { .text .output title="output" }
✓ teams/teams/payments created

Next steps:

  nereus teams member create <user> --team payments
```

```bash
nereus teams member create ana \
  --team payments \
  --position tech-lead
```

``` { .text .output title="output" }
✓ teams/teams/payments/members/ana created

Next steps:

  nereus teams get payments
```

### 3. Give the team a role

[`nereus authorization role list`](../../specs/cli/reefs/authorization.html#role-list) shows the roles: `administrator` is built in and cannot change; `developer`, `team-lead` and `environment-deployer` are built in and editable; `viewer` and `requester` are examples to edit. [`nereus authorization binding create`](../../specs/cli/reefs/authorization.html#binding-team) makes every member a developer of the Project.

`environment-deployer` holds `deploy` on Environments: every apply of an Environment binds it on the Environment itself for the team of each Project it serves and has not bound yet (#3300), and unbinds each Project it no longer serves (#3446). [`nereus environment get`](../../specs/cli/reefs/environment.html) shows which teams may deploy there, and why one may not yet.

To give one more team, person or machine a role at a single Environment, name it in [`--owner`](../../specs/cli/reefs/authorization.html#binding-environment), as `environment/staging`. Only the role's rules on `environment/environments` count there. The binding ends with that Environment: one made again under the same name needs the binding applied again.

```bash
nereus authorization binding create payments-developers \
  --role developer \
  --team payments \
  --owner project/payments
```

``` { .text .output title="output" }
✓ authorization/bindings/payments-developers created

Next steps:

  nereus authorization binding list --owner project/payments
```

You give only what you have: a role with a rule you do not hold at that node is [refused](../../specs/cli/reefs/authorization.html#binding-wider), and so is a new member of a team that has more than you. The [last administrator](../../specs/cli/reefs/authorization.html#binding-last-administrator) of the platform or of an Organization stays.

In the portal, **Roles** opens each role in tabs: **Rules**, **Bindings**, **Details**. **New role** makes one of only the rules needed, and **Edit** reaches everyone who has it at once. **New binding** gives one; it suggests people only if you may list Users. **Remove access**, there or on a team's **Access**, ends it.

### 4. Give one position a role

With [`--position`](../../specs/cli/reefs/authorization.html#binding-position), only the team's tech lead gets `team-lead`, which may create Environments.

```bash
nereus authorization binding create payments-leads \
  --role team-lead \
  --team payments \
  --position tech-lead \
  --owner project/payments
```

``` { .text .output title="output" }
✓ authorization/bindings/payments-leads created

Next steps:

  nereus authorization binding list --owner project/payments
```

### 5. Give a namespace its owner

A write into a Kubernetes namespace is asked at the namespace's owner too, so name it with [`nereus tenancy namespace apply`](../../specs/cli/reefs/tenancy.html#namespace-apply). A namespace with no owner is checked on the whole instance.

```bash
nereus tenancy namespace apply apps --owner project/payments
```

``` { .text .output title="output" }
✓ tenancy/namespaces/apps configured: owned by project/payments

Next steps:

  nereus tenancy namespace list
```

### 6. Know what a role on the whole installation opens

A Binding with no `--owner` counts everywhere. There, a rule also opens what belongs to other people:

| Rule | Opens |
| --- | --- |
| `core:doctor:get` | the detail and the fix of each line of `nereus doctor` |
| `core:tools:apply` | turning the installation's MCP tools on and off |
| `notifications:notifications:create` | sending a notification to any User |
| `notifications:notifications:list` with `core:users:list` | the list of every User's notifications |
| `notifications:notifications:<verb>` with `core:users:get` | reading, replacing or deleting any User's notification |
| `core:machines:<verb>` with `core:users:<verb>` | every User's Machines, but for their keys |
| the two of the Machines with `apply`, and `authorization:bindings:apply` | replacing the key of another User's Machine, which then acts with its roles |

`administrator` has them all. A role of your own with `*:*:list,get` holds both rights, so it reads everybody's notifications too: bind it at a Project or an Organization, with `--owner`, unless the person may.

## Check it worked

[`nereus authorization binding list`](../../specs/cli/reefs/authorization.html#binding-list) shows who holds what on the Project.

```bash
nereus authorization binding list --owner project/payments
```

``` { .text .output title="output" }
NAME                 SUBJECT                         ROLE       OWNER
mobile-leads         team/payments-mobile/tech-lead  team-lead  project/payments
payments-developers  team/payments                   developer  project/payments
payments-leads       team/payments/tech-lead         team-lead  project/payments
```

[`nereus authorization can-i`](../../specs/cli/reefs/authorization.html#can-i-yes) answers with the binding that allows it. With no `--user` it asks about you.

```bash
nereus authorization can-i create environment/environments \
  --owner project/payments \
  --user ana
```

``` { .text .output title="output" }
yes: authorization/bindings/payments-leads gives team-lead to team/payments/tech-lead at project/payments
```

A machine that asks about itself gets yes only where its token, its bindings and its User all allow it. When the token or the bindings refuse it, the answer says which.

A machine's list needs that yes at the node of its token too, whatever owner it names.

Signed in as Bruno, creating an Environment there is refused, and nothing changes:

```bash
nereus environment create staging --owner project/payments
```

``` { .text .output title="output" }
✗ environment/environments/staging: bruno may not create environment/environments at project/payments. To see who may, run:
  nereus authorization binding list --owner project/payments
  Nothing was changed.
```

## Next

- [Know whose each thing is](tenancy.md): the tree a binding reaches down.

## Learn more

- [The authorization Reef](../../reference/reefs/authorization.md) and [the teams Reef](../../reference/reefs/teams.md): every command, presenting rights included.
- [ADR 0027](../../adr/0027-teams-roles-and-users.md): users, teams, roles and bindings.
