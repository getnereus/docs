# The catalog Reef

Every command that says what Nereus has: what runs, what is published, and whether it holds together.

## Commands

- [`nereus catalog apply`](../../specs/cli/reefs/catalog.html#workload-apply) One apply registers the repository
- [`nereus catalog workload create edge-cloudflare`](../../specs/cli/reefs/catalog.html#workload-create) create writes an entry from flags
- [`nereus catalog list`](../../specs/cli/reefs/catalog.html#workload-list) list searches by type
- [`nereus catalog delete openbao`](../../specs/cli/reefs/catalog.html#workload-delete) delete never touches what runs
- [`nereus catalog workload delete hello`](../../specs/cli/reefs/catalog.html#workload-delete-in-use) A workload still in use is not deleted, and every one that uses it is named
- [`nereus catalog workload delete hello`](../../specs/cli/reefs/catalog.html#workload-delete-credentials) A workload's readers, writers and tokens go with it, once its name is given
- [`nereus catalog package create nereus`](../../specs/cli/reefs/catalog.html#package-apply) A Package says where it is published
- [`nereus catalog workload-type list`](../../specs/cli/reefs/catalog.html#workload-type-list) A type is a name plus answers
- [`nereus catalog check`](../../specs/cli/reefs/catalog.html#check) A contradiction fails, a gap points
- [`nereus catalog check`](../../specs/cli/reefs/catalog.html#check-contradiction) A contradiction fails the command

## Examples

### workload-apply

The files of catalog/ are the truth; Triton already exists and is imported the same way.

```bash
nereus catalog apply \
  --from-file catalog/
```

``` { .text .output title="output" }
✓ catalog/workloadtypes/controller created
✓ catalog/workloadtypes/service created
✓ catalog/packagetypes/cli created
✓ catalog/packagetypes/image created
✓ catalog/workloads/flux created (owner: project/nereids, type: controller)
✓ catalog/workloads/keycloak created (owner: project/nereids, type: controller)
✓ catalog/workloads/openbao created (owner: project/nereids, type: controller)
✓ catalog/workloads/triton created (owner: project/triton, type: service)
✓ catalog/packages/nereus created (owner: project/core, type: cli, registry: pypi)
✓ catalog/packages/openbao-image created (owner: project/nereids, type: image, registry: oci)

Next steps:

  nereus catalog check
```

### workload-create

No --owner: the current owner is used and named in the output.

```bash
nereus catalog workload create edge-cloudflare \
  --type controller \
  --audience none \
  --repository https://github.com/getnereus/nereus \
  --ref branch=main \
  --path controllers/edge-cloudflare/ \
  --dry-run
```

``` { .text .output title="output" }
catalog/workloads/edge-cloudflare would be created (owner: project/nereids, type: controller)
Nothing changed (--dry-run).
```

### workload-list

The catalog lists what it has, one row per Workload.

```bash
nereus catalog list \
  --type service
```

``` { .text .output title="output" }
WORKLOAD  ORGANIZATION  PROJECT        TYPE     AUDIENCE        STATUS
triton    getnereus     nereus/triton  service  agents, people  DeploymentNotFound
```

The portal shows the same under **Catalog**: each kind's list, the chosen one with why it is not Ready, what it points at and what uses it, and **Delete** for who may.

The **+** creates an entry or a type, and **Edit** changes one. Whoever creates an entry says who uses it, or presses **Nobody**: the form is not sent without an answer.

What the form does not ask for, such as a Workload's port, chart and runtime, is the CLI's, and **Edit** keeps it.

### workload-delete

The entry leaves the catalog; the Deployment, if any, stays.

```bash
nereus catalog delete openbao
```

``` { .text .output title="output" }
✓ catalog/workloads/openbao deleted
```

### workload-delete-in-use

Delete a workload that a trigger and a delivery name.

```bash
nereus catalog workload delete hello
```

``` { .text .output title="output" }
✗ catalog/workloads/hello is used by 2 objects:
  build/trigger/hello
  delivery/delivery/hello-dev
  Delete them first:
    nereus build trigger delete <trigger>
    nereus delivery delete <delivery>
  Nothing was changed.
```

### workload-delete-credentials

How many go is said before the name is asked for.

```bash
nereus catalog workload delete hello
```

``` { .text .output title="output" }
catalog/workloads/hello has 1 reader and 1 writer, which go with it, their credentials revoked:
  messaging/readers/hello@dev/orders
  messaging/writers/hello@dev/billing
Type the workload's name to delete it: hello
catalog/workloads/hello waits: 1 reader and 1 writer left to revoke
✓ catalog/workloads/hello deleted, with 1 reader and 1 writer
  Their credentials are revoked.
```

With `--wait=false` it exits 1 while one is left: the workload is not being deleted, and the command is run again.

```bash
nereus catalog workload delete hello \
  --confirm hello \
  --wait false
```

``` { .text .output title="output" }
✗ catalog/workloads/hello stays until 1 reader and 1 writer are revoked.

Next steps:

  nereus catalog workload delete hello
```

### package-apply

The same verbs, the kind in the path.

```bash
nereus catalog package create nereus \
  --project core \
  --type cli \
  --registry pypi \
  --name nereus \
  --audience people \
  --audience programs \
  --ref branch=main \
  --path cli/ \
  --dry-run
```

``` { .text .output title="output" }
catalog/packages/nereus would be created (owner: project/core, type: cli, registry: pypi)
Nothing changed (--dry-run).
```

### workload-type-list

The shapes of what runs, and what each one answers.

```bash
nereus catalog workload-type list
```

``` { .text .output title="output" }
TYPE         RUNS    TRIGGER         STATUS
controller   always  event           Ready
function     once    request, event  Ready
job          once    schedule        Ready
service      always  request         Ready
static-site  always  request         Ready
web-app      always  request         Ready
worker       always  event           Ready
```

### check

The fixture of Nereus's contract test today: no contradiction, and each gap with its issue.

```bash
nereus catalog check
```

``` { .text .output title="output" }
✓ tenancy: 1 organization, 5 projects, every owner resolves
✓ types: every workload type and package type resolves, every registry allowed
! catalog/workloads/triton: audience people, agents, no edge reef (#470)
! catalog/workloads/triton: uses nats, no messaging reef (#576)
! catalog/packages/nereus: not found on pypi
0 contradictions, 3 gaps
```

### check-contradiction

An owner that does not exist, a registry the type does not allow, an audience missing.

```bash
nereus catalog check
```

``` { .text .output title="output" }
✗ catalog/workloads/api: owner project/ghost does not exist
✗ catalog/packages/base-image: type image takes the registries oci, not pypi
✗ catalog/workloads/worker: audience is missing
3 contradictions, 0 gaps
```
