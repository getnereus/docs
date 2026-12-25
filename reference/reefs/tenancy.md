# The tenancy Reef

Every command of the tenancy Reef: whose a thing is, as a tree of Organizations and Projects.

## Commands

- [`nereus reef apply tenancy`](../../specs/cli/reefs/tenancy.html#reef-apply) The tenancy Reef, with the kinds of this instance
- [`nereus status`](../../specs/cli/reefs/tenancy.html#status) No Nereid by design: the tenancy Reef is Ready with none
- [`nereus tenancy organization create example`](../../specs/cli/reefs/tenancy.html#organization-create) Another boundary: an Organization, the root of its tree
- [`nereus tenancy project create shop`](../../specs/cli/reefs/tenancy.html#project-create) A Project under the Organization, the path from the root
- [`nereus tenancy project create checkout`](../../specs/cli/reefs/tenancy.html#project-nested) A Project under another Project
- [`nereus tenancy project list`](../../specs/cli/reefs/tenancy.html#project-list) Each Project with its parent, the path only in get
- [`nereus tenancy project get checkout`](../../specs/cli/reefs/tenancy.html#project-get) One Project in full: its path and its boundary
- [`nereus tenancy apply`](../../specs/cli/reefs/tenancy.html#apply) Nereus's own tree, from files, parents before children
- [`nereus tenancy project rename example/shop store`](../../specs/cli/reefs/tenancy.html#rename) A new name, and everything else stays
- [`nereus tenancy project delete shop`](../../specs/cli/reefs/tenancy.html#delete) A node that holds something waits for it
- [`nereus tenancy project delete shop`](../../specs/cli/reefs/tenancy.html#delete-cascade) A node and everything under it, deepest first
- [`nereus tenancy namespace apply apps`](../../specs/cli/reefs/tenancy.html#namespace-apply) A namespace has one owner in the tree, set only by the API
- [`nereus tenancy namespace list`](../../specs/cli/reefs/tenancy.html#namespace-list) Every namespace that has an owner, and whose it is
- [`nereus tenancy namespace delete apps`](../../specs/cli/reefs/tenancy.html#namespace-delete) Delete takes the owner away, the namespace stays
- [`nereus config set owner project/triton`](../../specs/cli/reefs/tenancy.html#config-owner) The current owner in the CLI's config, so --owner is optional
- [`nereus tenancy organization create acme`](../../specs/cli/reefs/tenancy.html#organization-onboarding) An Organization comes with its first Project and teams
- [`nereus tenancy project create checkout`](../../specs/cli/reefs/tenancy.html#project-onboarding) Each new Project gets its own team
- [`nereus tenancy project create checkout`](../../specs/cli/reefs/tenancy.html#onboarding-again) Running it again converges, and never takes over
- [`nereus tenancy organization create acme`](../../specs/cli/reefs/tenancy.html#onboarding-reef-missing) With no teams Reef, nothing is written

## Examples

### reef-apply

The CRDs of this instance, from its reefs/tenancy/.

```bash
nereus reef apply tenancy \
  --from-file reefs/tenancy/
```

``` { .text .output title="output" }
✓ core/reefs/tenancy created (tenancy.getnereus.dev/v1alpha1: organizations, projects)

Next steps:

  nereus tenancy organization create <organization>
```

### status

Right after a plain init: core, and the tenancy Reef every profile applies.

```bash
nereus status
```

``` { .text .output title="output" }
REEF     NEREID      VERSION  STATUS  AGE
core     core        0.1.0    Ready   2m
tenancy  core        0.1.0    Ready   2m
```

### organization-create

On the kubeconfig, before any sign-in: the node alone, with no parent.

```bash
nereus tenancy organization create example
```

``` { .text .output title="output" }
✓ tenancy/organizations/example created (id org-4p7k3m9q2x)

Next steps:

  nereus tenancy project create <name> --organization example
  nereus tenancy organization list
```

### project-create

A repository, under the Organization.

```bash
nereus tenancy project create shop \
  --parent organization/example \
  --repository https://github.com/example/shop
```

``` { .text .output title="output" }
✓ tenancy/organizations/example/projects/shop created (id prj-c4h8w1z6tn)

Next steps:

  nereus tenancy project list
```

### project-nested

A part of the shop, inside it.

```bash
nereus tenancy project create checkout \
  --parent project/shop
```

``` { .text .output title="output" }
✓ tenancy/organizations/example/projects/shop/projects/checkout created (id prj-q2x4p7k3m9)

Next steps:

  nereus tenancy project list
```

### project-list

One row per Project, in the tree's order.

```bash
nereus tenancy project list
```

``` { .text .output title="output" }
ORGANIZATION  PROJECT         ID              REPOSITORY
example       shop            prj-c4h8w1z6tn  https://github.com/example/shop
example       shop/checkout   prj-q2x4p7k3m9  -
getnereus     nereus          prj-7k3m9q2x4p  https://github.com/getnereus/nereus
getnereus     nereus/core     prj-m9q2x4p7k3  -
getnereus     nereus/docs     prj-x4p7k3m9q2  -
getnereus     nereus/nereids  prj-3m9q2x4p7k  -
getnereus     nereus/triton   prj-9q2x4p7k3m  -
```

### project-get

The path climbs spec.parent to the root.

```bash
nereus tenancy project get checkout
```

``` { .text .output title="output" }
Name:        checkout
ID:          prj-q2x4p7k3m9
Kind:        Project
Path:        tenancy/organizations/example/projects/shop/projects/checkout
Parent:      project/example/shop
Boundary:    organization/example
Repository:  -
```

### apply

The Organization and the Projects of this repository, in tenancy/: init wrote them.

```bash
nereus tenancy apply \
  --from-file tenancy/
```

``` { .text .output title="output" }
tenancy/organizations/getnereus unchanged
tenancy/organizations/getnereus/projects/nereus unchanged
tenancy/organizations/getnereus/projects/nereus/projects/core unchanged
tenancy/organizations/getnereus/projects/nereus/projects/docs unchanged
tenancy/organizations/getnereus/projects/nereus/projects/nereids unchanged
tenancy/organizations/getnereus/projects/nereus/projects/triton unchanged

Next steps:

  nereus tenancy --help
```

### rename

By its name, its path from the root or its id.

```bash
nereus tenancy project rename example/shop store
```

``` { .text .output title="output" }
✓ tenancy/organizations/example/projects/store renamed (id prj-c4h8w1z6tn)

Next steps:

  nereus tenancy project get example/store
```

A name taken under the same parent is refused.

```bash
nereus tenancy project rename example/store payments
```

``` { .text .output title="output" }
✗ tenancy/organizations/example/projects/payments is taken: a name is unique under its parent. Nothing was changed.
```

### delete

A Project with a child is refused.

```bash
nereus tenancy project delete shop
```

``` { .text .output title="output" }
✗ project shop holds 1 project (checkout): delete it first, or see what goes with it:
  nereus tenancy project delete shop --cascade --dry-run
  Nothing was changed.
```

### delete-cascade

First what it would delete.

```bash
nereus tenancy project delete shop \
  --cascade \
  --dry-run
```

``` { .text .output title="output" }
tenancy/organizations/example/projects/shop/projects/checkout deleted (dry run)
tenancy/organizations/example/projects/shop deleted (dry run)
```

### namespace-apply

Whoever may apply namespaces at project/payments, and on the instance to claim one no one owns.

```bash
nereus tenancy namespace apply apps \
  --owner project/payments
```

``` { .text .output title="output" }
✓ tenancy/namespaces/apps configured: owned by project/example/payments

Next steps:

  nereus tenancy namespace list
```

### namespace-list

Each kept by a check at its owner.

```bash
nereus tenancy namespace list
```

``` { .text .output title="output" }
NAME  OWNER
apps  project/example/payments
```

### namespace-delete

Whoever may delete namespaces at project/payments.

```bash
nereus tenancy namespace delete apps
```

``` { .text .output title="output" }
✓ tenancy/namespaces/apps deleted: it was owned by project/example/payments; the namespace stays

Next steps:

  nereus tenancy namespace list
```

### config-owner

The node the next commands are for.

```bash
nereus config set owner project/triton
```

``` { .text .output title="output" }
✓ config: owner = project/triton
```

### organization-onboarding

Signed in, holding create on tenancy/organizations: the creator lands in both teams.

```bash
nereus tenancy organization create acme \
  --project payments
```

``` { .text .output title="output" }
✓ tenancy/organizations/acme created (id org-4p7k3m9q2x)
✓ teams/teams/administrators created (owner organization/acme; you are its owner)
✓ tenancy/organizations/acme/projects/payments created (id prj-c4h8w1z6tn)
✓ teams/teams/payments created (owner project/payments; you are its tech-lead)

Next steps:

  nereus teams get payments --owner project/payments
  nereus tenancy project create <name> --organization acme
  nereus tenancy organization list
```

### project-onboarding

A second Project of acme, by its administrator.

```bash
nereus tenancy project create checkout \
  --organization acme
```

``` { .text .output title="output" }
✓ tenancy/organizations/acme/projects/checkout created (id prj-q2x4p7k3m9)
✓ teams/teams/checkout created (owner project/checkout; you are its tech-lead)

Next steps:

  nereus teams get checkout --owner project/checkout
  nereus tenancy project list
```

### onboarding-again

The same command again, by the Project's administrator: nothing to write.

```bash
nereus tenancy project create checkout \
  --organization acme
```

``` { .text .output title="output" }
✓ tenancy/organizations/acme/projects/checkout unchanged (id prj-q2x4p7k3m9)
✓ teams/teams/checkout unchanged (owner project/checkout; you are its tech-lead)

Next steps:

  nereus teams get checkout --owner project/checkout
  nereus tenancy project list
```

### onboarding-reef-missing

An instance whose profile has no teams Reef.

```bash
nereus tenancy organization create acme \
  --project payments
```

``` { .text .output title="output" }
✗ the teams reef is not installed, and a new node's team needs it (ADR 0040): install a profile with it (internal-developer-platform, talks), or run 'nereus reef apply teams'. Nothing was changed.
```
