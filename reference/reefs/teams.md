# The teams Reef

Every command of the first slice: teams on the tenancy tree, their members and positions.

## Commands

- [`nereus reef apply teams`](../../specs/cli/reefs/teams.html#reef-apply) The teams Reef brings teams and members
- [`nereus teams create payments`](../../specs/cli/reefs/teams.html#team-create) A team sits on a node of the tenancy tree
- [`nereus teams create billing`](../../specs/cli/reefs/teams.html#team-missing-owner) A team whose owner does not exist is refused
- [`nereus teams member create ana`](../../specs/cli/reefs/teams.html#member-lead) Ana joins as the tech lead: a position
- [`nereus teams member create bruno`](../../specs/cli/reefs/teams.html#member-developer) Bruno joins with no position
- [`nereus teams get payments`](../../specs/cli/reefs/teams.html#team-get) The team shows its members and positions
- [`nereus teams list`](../../specs/cli/reefs/teams.html#team-list) Every team, its owner and how many members
- [`nereus teams delete payments`](../../specs/cli/reefs/teams.html#team-delete-refused) A team with members is not deleted
- [`nereus teams member delete bruno`](../../specs/cli/reefs/teams.html#member-delete) Bruno leaves the team
- [`nereus teams leave payments`](../../specs/cli/reefs/teams.html#team-leave) Ana leaves the team herself
- [`nereus teams leave administrators`](../../specs/cli/reefs/teams.html#last-administrator) The last administrator stays
- [`nereus teams member apply`](../../specs/cli/reefs/teams.html#last-administrator-expiry) An expiresAt never takes the last administrator
- [`nereus teams apply`](../../specs/cli/reefs/teams.html#team-apply) A file of teams and members, applied again with no change
- [`nereus teams get payments`](../../specs/cli/reefs/teams.html#team-onboarded) A new Project's team comes with its tech lead
- [`nereus teams create payments-oncall`](../../specs/cli/reefs/teams.html#team-second) A second team on the Project, such as its on-call
- [`nereus teams member create ana`](../../specs/cli/reefs/teams.html#team-ambiguous) A team name held twice asks for its owner

## Examples

### reef-apply

The kinds of the Reef, with no Nereid.

```bash
nereus reef apply teams
```

``` { .text .output title="output" }
✓ core/reefs/teams created (teams.getnereus.dev/v1alpha1: members, teams)

Next steps:

  nereus teams --help
```

### team-create

The team of the payments Project.

```bash
nereus teams create payments \
  --project payments
```

``` { .text .output title="output" }
✓ teams/teams/payments created (id tea-8h2c5d7f9g)

Next steps:

  nereus authorization binding create payments --role <role> --team payments --project payments
  nereus invitation create --team payments --project payments
  nereus teams member create <user> --team payments --project payments
```

### team-missing-owner

No Project billing yet.

```bash
nereus teams create billing \
  --project billing
```

``` { .text .output title="output" }
✗ teams/teams/billing: its owner project/billing does not exist: see 'nereus tenancy project list'
```

### member-lead

A member with a position.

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

### member-developer

A member like most.

```bash
nereus teams member create bruno \
  --team payments
```

``` { .text .output title="output" }
✓ teams/teams/payments/members/bruno created

Next steps:

  nereus teams get payments
```

### team-get

Who is in the team.

```bash
nereus teams get payments
```

``` { .text .output title="output" }
payments (id tea-8h2c5d7f9g): 2 members, owner project/example/payments
MEMBER  POSITION   USER
ana     tech-lead  core/users/ana
bruno   -          core/users/bruno

Next steps:

  nereus authorization binding create <name> --role <role> --team payments --owner project/example/payments
```

### team-list

The teams of the platform.

```bash
nereus teams list
```

``` { .text .output title="output" }
NAME      ORGANIZATION  PROJECT   MEMBERS  AGE
payments  example       payments  2        5m
```

### team-delete-refused

Two members still in it.

```bash
nereus teams delete payments
```

``` { .text .output title="output" }
✗ teams/teams/payments has 2 members (ana, bruno): delete them first:
  nereus teams member delete ana --team payments
  Nothing was changed.
```

### member-delete

The team keeps its other members.

```bash
nereus teams member delete bruno \
  --team payments
```

``` { .text .output title="output" }
✓ teams/teams/payments/members/bruno deleted

Next steps:

  nereus teams get payments
```

### team-leave

Your own membership, no right over the team needed.

```bash
nereus teams leave payments
```

``` { .text .output title="output" }
✓ teams/teams/payments/members/ana deleted

Next steps:

  nereus teams list
```

### last-administrator

An Organization keeps at least one administrator.

```bash
nereus teams leave administrators
```

``` { .text .output title="output" }
✗ teams/teams/administrators/members/ana: ana is the last administrator of organization/acme, and an Organization keeps at least one. Add another administrator first, then remove this one:
  nereus teams member create <user> --team administrators --owner organization/acme
  Nothing was changed.
```

### last-administrator-expiry

ana.yaml gives ana, the only administrator with no expiresAt, one.

```bash
nereus teams member apply \
  --from-file ana.yaml
```

``` { .text .output title="output" }
✗ teams/teams/administrators/members/ana: ana is the last administrator of organization/acme with no expiresAt, and the access of the others ends on its own. An Organization keeps at least one administrator: add one with no expiresAt first, then give this one an expiresAt:
  nereus teams member create <user> --team administrators --owner organization/acme
  Nothing was changed.
```

### team-apply

Teams first, then their members.

```bash
nereus teams apply \
  --from-file payments.yaml
```

``` { .text .output title="output" }
✓ teams/teams/payments created
✓ teams/teams/payments/members/ana created
✓ teams/teams/payments/members/bruno created

Next steps:

  nereus teams list
```

### team-onboarded

Right after nereus tenancy organization create acme --project payments.

```bash
nereus teams get payments \
  --project payments
```

``` { .text .output title="output" }
payments (id tea-8h2c5d7f9g): 1 member, owner project/acme/payments
MEMBER  POSITION   USER
ana     tech-lead  core/users/ana

Next steps:

  nereus authorization binding create payments --role <role> --team payments --project payments
```

### team-second

The on-call rotation of the Project payments.

```bash
nereus teams create payments-oncall \
  --project payments
```

``` { .text .output title="output" }
✓ teams/teams/payments-oncall created (id tea-3n6r9t2v5x)

Next steps:

  nereus authorization binding create payments-oncall --role <role> --team payments-oncall --project payments
  nereus invitation create --team payments-oncall --project payments
  nereus teams member create <user> --team payments-oncall --project payments
```

### team-ambiguous

The Projects web and shop each have a team named payments.

```bash
nereus teams member create ana \
  --team payments
```

``` { .text .output title="output" }
✗ 2 teams are named payments: on project/acme/web and on project/example/shop. Name its owner with:
  nereus teams member create ana --team payments --project <project>
  Nothing was changed.
```
