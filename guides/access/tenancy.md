# Know whose each thing is

Build the installation's tenancy tree, Organizations with Projects under them, so every Workload, Environment and database names who it belongs to.

## Before you start

- A cluster from [Prepare the cluster](../../start/init.md), in any profile: `nereus init` installs the tenancy Reef, its admission policy and the tree in `tenancy/`. The Reef has no Nereid.
- [Tenancy and access](../../concepts/tenancy-and-access.md) explains the tree and what an `owner` points at.

## Steps

### 1. Create an Organization

[`nereus tenancy organization create`](../../specs/cli/reefs/tenancy.html#organization-create) makes the top of a tree, its boundary.

```bash
nereus tenancy organization create example
```

``` { .text .output title="output" }
✓ tenancy/organizations/example created (id org-4p7k3m9q2x)

Next steps:

  nereus tenancy organization list
```

### 2. Add a Project under it

[`nereus tenancy project create`](../../specs/cli/reefs/tenancy.html#project-create) needs a parent that exists; the line shows the full path. `--dry-run --output yaml` prints the object as `apply` takes it.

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

### 3. Nest a Project

A Project can sit under another [Project](../../specs/cli/reefs/tenancy.html#project-nested). A parent that does not exist is refused, and nothing is written.

```bash
nereus tenancy project create checkout --parent project/shop
```

``` { .text .output title="output" }
✓ tenancy/organizations/example/projects/shop/projects/checkout created (id prj-q2x4p7k3m9)

Next steps:

  nereus tenancy project list
```

### 4. Make a Project your default owner

[`nereus config set owner`](../../specs/cli/reefs/tenancy.html#config-owner) names the owner the next commands use when you give none.

```bash
nereus config set owner project/checkout
```

The kinds come from the installation, not the CLI: an installation whose `reefs/tenancy/` adds `Department` and `Squad` gets `nereus tenancy squad create` the same way. To keep the tree in files, [`nereus tenancy apply --from-file tenancy/`](../../specs/cli/reefs/tenancy.html#apply) writes parents before children.

### 5. Rename a Project

[`nereus tenancy project rename`](../../specs/cli/reefs/tenancy.html#rename) changes the name only: the id stays, and so does everything under the Project or that refers to it. An Organization is renamed the same way.

```bash
nereus tenancy project rename example/shop/checkout cart
```

``` { .text .output title="output" }
✓ tenancy/organizations/example/projects/shop/projects/cart renamed (id prj-q2x4p7k3m9)
✓ config: owner = project/example/shop/cart

Next steps:

  nereus tenancy project get example/shop/cart
```

Your default owner follows, on this machine. Change the name in your files too: `apply` creates another Project from a file that still has the old one.

In the portal, **Edit** is on the Project's own screen, and on a phone on its row too, for who may change it: its name and its repository. An Organization has it too, for its name.

## Check it worked

[`nereus tenancy project get`](../../specs/cli/reefs/tenancy.html#project-get) shows the full path and the boundary Organization.

```bash
nereus tenancy project get cart
```

``` { .text .output title="output" }
Name:        cart
Kind:        Project
Path:        tenancy/organizations/example/projects/shop/projects/cart
Parent:      Project/shop
Boundary:    Organization/example
Repository:  -
```

## Clean up

!!! warning "Deletes everything under it"
    `--cascade` also deletes the nodes, Environments and teams under it, only if you may delete each one. Anything else the Project owns, such as a bucket, refuses it before it starts. Preview it with `--dry-run`.

```bash
nereus tenancy project delete shop --cascade
```

In the portal, **Delete** is on the Project's own screen, and on a phone on its row too, for who may delete it. On a desktop, tick several in the list to delete them at once.

It deletes only a Project that holds nothing but its own team; otherwise it lists what the Project holds. An Organization is deleted the same way.

## Next

- [Authorize a team](authorization.md) on a Project of the tree.

## Learn more

- [The tenancy Reef](../../reference/reefs/tenancy.md): every command.
- [ADR 0015](../../adr/0015-tenancy.md): one tree of a fixed shape, with kinds from each installation.
