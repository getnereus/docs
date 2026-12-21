# The data Reef

Every command of the data Reef: a Product per ODCS contract, owned by a Team, governed and never stored.

## Commands

- [`nereus reef apply data`](../../specs/cli/reefs/data.html#reef-apply) The data Reef: one kind, Product
- [`nereus nereid apply reference-data`](../../specs/cli/reefs/data.html#nereid-apply) The reference-data Nereid makes the Reef's default Mandate
- [`nereus data product apply`](../../specs/cli/reefs/data.html#apply) Apply takes an ODCS contract, and the API checks it
- [`nereus data product get nereus-checks`](../../specs/cli/reefs/data.html#get) Each column with its classification
- [`nereus data product delete nereus-checks`](../../specs/cli/reefs/data.html#delete) Delete removes the Product, never data

## Examples

### reef-apply

Opt-in: no profile but reference applies it; a Product's owner is a Team of the teams Reef.

```bash
nereus reef apply data
```

``` { .text .output title="output" }
✓ core/reefs/data 0.1.0 created (data.getnereus.dev/v1alpha1: products)

Next steps:

  nereus data --help
  nereus nereid apply <nereid> --reef data
```

### nereid-apply

It records each contract and stores no data; the profile reference installs it for make test-contract.

```bash
nereus nereid apply reference-data \
  --reef data
```

``` { .text .output title="output" }
✓ core/nereids/reference-data created, Ready: see 'nereus data --help'
  core/mandates/reference-data created (reef: data, nereid: reference-data, default)

Next steps:

  nereus data product apply --from-file <contract>.odcs.yaml
```

### apply

Nereus's own check records, owned by the team platform.

```bash
nereus data product apply \
  --from-file nereus-checks.odcs.yaml
```

``` { .text .output title="output" }
✓ data/products/nereus-checks created (owner team/platform, classification internal, table check_runs)

Next steps:

  nereus data product get nereus-checks
```

team.name may hold the Team's id (tea-…) to avoid a name shared by Teams in other projects.

```bash
nereus data product apply \
  --from-file lake-runs.odcs.yaml
```

``` { .text .output title="output" }
✓ data/products/lake-runs created (owner team/lake, classification internal, table runs)

Next steps:

  nereus data product get lake-runs
```

Valid ODCS, whose schema requires no owner; Nereus's gate does.

```bash
nereus data product apply \
  --from-file no-owner.odcs.yaml
```

``` { .text .output title="output" }
✗ data/products/no-owner refused: the contract has no owner. Add team: {name: <team>}, the Team that owns the data (see 'nereus teams list')
```

Where the data lives is never in the contract.

```bash
nereus data product apply \
  --from-file with-servers.odcs.yaml
```

``` { .text .output title="output" }
✗ data/products/nereus-checks refused: the contract has a servers block: where the data lives is resolved per environment by a Mandate, not in the contract: remove servers
```

### get

```bash
nereus data product get nereus-checks
```

``` { .text .output title="output" }
PRODUCT        OWNER          VERSION  CLASSIFICATION  TABLES      NEREID          STATUS
nereus-checks  team/platform  1.0.0    internal        check_runs  reference-data  Ready
table check_runs: run_id (string, internal, primary key), suite (string, internal), started (timestamp, internal), duration_seconds (number, internal), status (string, internal)
sla: retention 90 d, freshness 1 d
```

### delete

```bash
nereus data product delete nereus-checks \
  --dry-run
```

``` { .text .output title="output" }
data/products/nereus-checks would be deleted; no data is removed: the data reef stores none.
Nothing changed (--dry-run).
```
