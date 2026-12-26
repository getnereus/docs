# The tables Reef

Every command of the tables Reef: the table of a data Product, its columns the contract's.

## Commands

- [`nereus reef apply tables`](../../specs/cli/reefs/tables.html#reef-apply) The tables Reef: one kind, Table
- [`nereus nereid apply panope`](../../specs/cli/reefs/tables.html#nereid-apply) The Mandate names the database the tables live in
- [`nereus tables table create check-runs`](../../specs/cli/reefs/tables.html#create) Create copies the columns of the Product's contract
- [`nereus tables table apply`](../../specs/cli/reefs/tables.html#apply) Apply takes a new column of the contract, and only that
- [`nereus tables table list`](../../specs/cli/reefs/tables.html#list) The list says where each table lives
- [`nereus tables table delete check-runs`](../../specs/cli/reefs/tables.html#delete) A table that holds rows goes only when its name is given again

## Examples

### reef-apply

Opt-in: no profile but reference applies it; a Table is of a Product of the data Reef.

```bash
nereus reef apply tables
```

``` { .text .output title="output" }
✓ core/reefs/tables 0.1.0 created (tables.getnereus.dev/v1alpha1: tables)

Next steps:

  nereus tables --help
  nereus nereid apply <nereid> --reef tables
```

### nereid-apply

Each Table is a table in a PostgreSQL Database, which it asks the database Reef for; opt-in.

```bash
nereus nereid apply panope \
  --reef tables
```

``` { .text .output title="output" }
✓ core/nereids/panope created, Ready: see 'nereus tables --help'
  core/mandates/panope created (reef: tables, nereid: panope, default)
  networkpolicies/panope applied (only core and vmagent-nereus reach panope); validatingadmissionpolicies/controller-panope-secrets, -accesses and -access-status applied (of Secrets it writes only an Access's, and on an Access only its own finalizer and note)

Next steps:

  nereus tables table create <name> --product <product>
```

Again, so that it may use the database the Mandate names now, and no other.

```bash
nereus nereid apply panope \
  --reef tables
```

``` { .text .output title="output" }
✓ core/nereids/panope configured, Ready, pinned to sha256:3f2a9c1d7e4b: validatingadmissionpolicy/controller-panope-pinned updated, role/controller-panope updated; see 'nereus tables --help'
```

The one of make test-contract: it keeps the primary keys of the records in memory and makes no table.

```bash
nereus nereid apply reference-tables \
  --reef tables
```

``` { .text .output title="output" }
✓ core/nereids/reference-tables created, Ready: see 'nereus tables --help'
  networkpolicies/reference-tables applied (only core and vmagent-nereus reach reference-tables)

Next steps:

  nereus mandate create reference-tables --reef tables --nereid reference-tables --param database=<database> --default
```

### create

check-runs is the contract's check_runs: an object's name takes no underscore.

```bash
nereus tables table create check-runs \
  --product nereus-checks
```

``` { .text .output title="output" }
✓ tables/tables/check-runs created (engine postgres, product nereus-checks)

Next steps:

  nereus tables table get check-runs
```

A product with several tables, and a name that is none of them: --table says which.

```bash
nereus tables table create runs \
  --product nereus-checks
```

``` { .text .output title="output" }
✗ tables/tables/runs refused: none of the tables of product nereus-checks is named runs: say which one with --table: check_runs, check_steps
```

### apply

After the Product's contract gained a column; the file is what 'get --output yaml' prints.

```bash
nereus tables table apply \
  --from-file check-runs.yaml
```

``` { .text .output title="output" }
✓ tables/tables/check-runs configured (engine postgres, product nereus-checks)

Next steps:

  nereus tables table get check-runs
```

A column that changed its type, or is gone, is refused.

```bash
nereus tables table apply \
  --from-file check-runs.yaml
```

``` { .text .output title="output" }
✗ tables/tables/check-runs refused: column duration_seconds changed from number to string, and a column's type never changes. Nothing was changed.
```

### list

```bash
nereus tables table list
```

``` { .text .output title="output" }
NAME        ENGINE    WHERE            PRODUCT        STATUS
check-runs  postgres  database/checks  nereus-checks  Ready
```

The portal lists the Tables under **Tables**. An opened one says its product, its database, its columns and why it is not Ready, with **Delete** for who may, which takes only a table with no rows.

**Read the rows** shows them 20 at a time, as `nereus data read` does, to who holds a granted Access to its product; anyone else is led to asking for one.

The rows leave the page when that Access ends, or within about a minute when somebody ends it early.

The **+** makes one of a Product, which gives its columns. It is drawn for who may make one of some Product, and offers those Products alone. A new column of the contract is taken with the CLI's `apply`.

### delete

```bash
nereus tables table delete check-runs
```

``` { .text .output title="output" }
✗ tables/tables/check-runs holds 1204 rows at this moment, and a delete loses them and any that land before it.
  To delete it with its rows, give its name:
  nereus tables table delete check-runs --confirm check-runs
  Nothing was changed.
```

With its name, it goes with its rows.

```bash
nereus tables table delete check-runs \
  --confirm check-runs
```

``` { .text .output title="output" }
✓ tables/tables/check-runs deleted, with the 1204 rows it held

Next steps:

  nereus tables table list
```

One that holds none goes, once its Nereid removed it.

```bash
nereus tables table delete check-steps
```

``` { .text .output title="output" }
✓ tables/tables/check-steps deleted

Next steps:

  nereus tables table list
```
