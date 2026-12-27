# The data Reef

Every command of the data Reef: a Product per ODCS contract, owned by a Team, governed and never stored, and the Accesses its Team grants.

## Commands

- [`nereus reef apply data`](../../specs/cli/reefs/data.html#reef-apply) The data Reef: two kinds, Product and Access
- [`nereus nereid apply reference-data`](../../specs/cli/reefs/data.html#nereid-apply) The reference-data Nereid makes the Reef's default Mandate
- [`nereus data product apply`](../../specs/cli/reefs/data.html#apply) Apply takes an ODCS contract, and the API checks it
- [`nereus data product get nereus-checks`](../../specs/cli/reefs/data.html#get) Each column with its classification
- [`nereus data product describe nereus-checks`](../../specs/cli/reefs/data.html#describe) The fields, read before asking something of the data
- [`nereus data product delete nereus-checks`](../../specs/cli/reefs/data.html#delete) Delete removes the Product, never data
- [`nereus data send nereus-checks`](../../specs/cli/reefs/data.html#send) Send checks each record, and names a refused one by its line
- [`nereus authorization gate create platform-data-accesses`](../../specs/cli/reefs/data.html#access-create) A consumer asks; the owner Team's approvers decide
- [`nereus authorization approval approve live-view-checks-create-4c1e`](../../specs/cli/reefs/data.html#access-approve) Approved, the Access is Granted
- [`nereus data query list nereus-checks`](../../specs/cli/reefs/data.html#query) A query has a name, and needs a granted Access of one's own
- [`nereus data read lake-runs`](../../specs/cli/reefs/data.html#read) Read gives a table's rows, a page at a time, by the same Access
- [`nereus data event send nereus-checks`](../../specs/cli/reefs/data.html#event) What a run does now is an event, on a Topic of its own
- [`nereus data access apply`](../../specs/cli/reefs/data.html#access-apply) Apply takes Accesses from a file: created, or unchanged
- [`nereus data access delete live-view-checks`](../../specs/cli/reefs/data.html#access-delete) Delete revokes the Access, or withdraws it while Pending

## Examples

### reef-apply

Opt-in: no profile but reference applies it; a Product's owner is a Team of the teams Reef.

```bash
nereus reef apply data
```

``` { .text .output title="output" }
✓ core/reefs/data 0.1.0 created (data.getnereus.dev/v1alpha1: accesses, products)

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
✓ data/products/nereus-checks created (owner team/platform, classification internal, tables check_runs, check_steps)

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
PRODUCT        OWNER          VERSION  CLASSIFICATION  TABLES                  NEREID          STATUS
nereus-checks  team/platform  2.0.0    internal        check_runs,check_steps  reference-data  Ready
table check_runs: actor (string, internal, primary key), run_id (string, internal, primary key), suite (string, internal), status (string, internal), started (timestamp, internal), duration_seconds (number, internal), passed (integer, internal), failed (integer, internal), failure (string, internal), commit (string, internal), tree (string, internal), load (number, internal), machine (string, internal), layer (string, internal), budget_seconds (integer, internal), agent (string, internal), session_title (string, internal)
table check_steps: actor (string, internal, primary key), run_id (string, internal, primary key), position (integer, internal, primary key), name (string, internal), duration_ms (integer, internal), wait_ms (integer, internal), status (string, internal)
sla: retention 90 d, freshness 1 d
```

The portal lists the Products under **Data products**. An opened one says its owner, its version, its tables, and the Accesses and Tables of it. Its columns stay with the CLI.

The + takes a pasted contract, for who may create one for some Team. **Edit** and **Delete** show for who may at the owner Team.

### describe

```bash
nereus data product describe nereus-checks
```

``` { .text .output title="output" }
nereus-checks 2.0.0 (owner team/platform, classification internal)

check_runs: One row per run of a check suite on a machine.
  COLUMN            TYPE       VALUES               NOTES          DESCRIPTION
  actor             string                          key, required  The User who sent the run, as user:<subject>. The Nereus API writes it, from the token; a record that brings it is refused.
  run_id            string                          key, required  A UUID the machine makes when the run starts, unique per run.
  suite             string                          required       The check's name, as checks or test-contract; usually the make target that ran.
  status            string     pass, fail, stopped  required       How the run ended; stopped proves nothing.
  started           timestamp                       required       When the run started, in UTC, to the second.
  duration_seconds  number                                         How long the check's command ran, in whole seconds.
  ...
  status = pass: The check's command exited with 0.
  status = fail: It exited with another code.
  status = stopped: A signal ended it (an exit code of 128 or more), which proves nothing.

check_steps: One row per part of a run, for the checks that time their parts (the cluster tests).
  COLUMN       TYPE     VALUES  NOTES                                        DESCRIPTION
  actor        string           key, required                                The User who sent the step, as in check_runs; a run's steps are its own sender's.
  run_id       string           key, required, references check_runs.run_id  The run in check_runs this part belongs to.
  position     integer          key, required                                The step's place in its run, from 1.
  ...

Queries (nereus data query run nereus-checks <query>):
  last-check-runs  the last runs of each check
  last-failures    the last failed runs of each check, with the first test that failed
  last-runs        the last runs of each layer
  last-steps       the steps of each check's last passing run, and of its last run
  layer-budgets    each layer's time against its budget
  running          the runs going on now, and the ones that lost contact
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

### send

One JSON object per line; line 3 says duration_seconds as text. The exit code is 1.

```bash
nereus data send nereus-checks \
  --table check_runs \
  --from-file runs.jsonl
```

``` { .text .output title="output" }
2 records accepted, 1 refused (contract nereus-checks 2.0.0)
  line 3: duration_seconds is not a number
```

Before the product has a table.

```bash
nereus data send nereus-checks \
  --table check_runs \
  --from-file runs.jsonl
```

``` { .text .output title="output" }
✗ table check_runs of product nereus-checks has nowhere to live yet. Make it:
  nereus tables table create check-runs --product nereus-checks --table check_runs
  Nothing was kept.
```

### access-create

A Gate of data/accesses at the owner Team's Project holds a person who may request and not create.

```bash
nereus authorization gate create platform-data-accesses \
  --reef data \
  --kinds accesses \
  --verbs create \
  --approvers team/platform \
  --project core
```

``` { .text .output title="output" }
✓ authorization/gates/platform-data-accesses created

Next steps:

  nereus authorization gate list
```

A routine that always runs asks for a permanent access, and the approvers see it.

```bash
nereus data access create nightly-export \
  --product nereus-checks \
  --reason "the nightly export" \
  --expires never
```

``` { .text .output title="output" }
✓ data/accesses/nightly-export created (permanent access), waiting for approval (authorization/approvals/nightly-export-create-9b02; approvers: team/platform)

Next steps:

  nereus data access get nightly-export
```

A product that does not exist, as an administrator or whoever may create Accesses on the whole instance sees it; anyone else gets 403, never told which products exist.

```bash
nereus data access create live-view-checks \
  --product nope \
  --reason "test live view"
```

``` { .text .output title="output" }
✗ data/accesses/live-view-checks refused: product nope not found. To see the products, run:
  nereus data product list
```

The portal lists the Accesses beside the Products. An opened one says who asked, when it ends, why it is not granted and the Secret of its login by name, with **Delete** for who may.

The **+** asks for one: its Product, the reason and how long. It is drawn for who may ask for one of some Product, or whose request a Gate would hold, and offers those Products alone.

### access-approve

A member of team/platform approves.

```bash
nereus authorization approval approve live-view-checks-create-4c1e
```

``` { .text .output title="output" }
✓ authorization/approvals/live-view-checks-create-4c1e approved; data/accesses/live-view-checks released
```

### query

The product's fixed queries; anyone signed in reads the list.

```bash
nereus data query list nereus-checks
```

``` { .text .output title="output" }
QUERY            SHOWS
last-check-runs  the last runs of each check
last-failures    the last failed runs of each check, with the first test that failed
last-runs        the last runs of each layer
last-steps       the steps of each check's last passing run, and of its last run
layer-budgets    each layer's time against its budget
running          the runs going on now, and the ones that lost contact
```

Each layer's time: the sum of its checks' medians over their last 20 passing runs.

```bash
nereus data query run nereus-checks layer-budgets
```

``` { .text .output title="output" }
LAYER  MEDIAN  BUDGET  STATUS
unit   20m52s  10m     over budget
```

Without a granted Access to the product, an administrator included.

```bash
nereus data query run nereus-checks layer-budgets
```

``` { .text .output title="output" }
✗ reading nereus-checks needs an approved Access. Ask for one: nereus data access create <name> --product nereus-checks --reason "<why>"
```

The last 20 runs of each layer, with who sent and who ran each; no agent is a person's run.

```bash
nereus data query run nereus-checks last-runs
```

``` { .text .output title="output" }
LAYER  SUITE  STATUS  STARTED               DURATION  SENT BY  AGENT  SESSION TITLE     MACHINE
unit   test   pass    2026-12-22T10:00:00Z  20m52s    ana      ellie  the data queries  machine-0a1b2c3d
```

The last 5 failed runs of each check, with the first test that failed; last-check-runs gives the last 10 of each, whatever their result.

```bash
nereus data query run nereus-checks last-failures
```

``` { .text .output title="output" }
LAYER  SUITE  STARTED               DURATION  SENT BY  AGENT  SESSION TITLE     MACHINE           FAILURE
unit   test   2026-12-22T09:00:00Z  8m13s     ana      ellie  the data queries  machine-0a1b2c3d  test_runs.py::test_a_run
```

Each step of a check's last passing run, and of its last run when that is another.

```bash
nereus data query run nereus-checks last-steps
```

``` { .text .output title="output" }
SUITE          RUN STATUS  POSITION  STEP    STATUS  DURATION  WAIT
test-contract  pass        1         setup   pass    4s        0s
test-contract  pass        2         images  pass    1m01s     20s
```

### read

In the order of the primary key; the page says there are more, never how many.

```bash
nereus data read lake-runs \
  --limit 2
```

``` { .text .output title="output" }
run_id  status  passed
r1      pass    812
r2      fail    811

Next steps:

  nereus data read lake-runs --table runs --limit 2 --cursor 6f1d0c9b2e7a4853a1c4e8d07b9f3526d1e0a7c84b5f9362
```

Without a granted Access to the product, whoever sees or makes its Table included.

```bash
nereus data read lake-runs
```

``` { .text .output title="output" }
✗ reading lake-runs needs an approved Access. Ask for one: nereus data access create <name> --product lake-runs --reason "<why>"
```

### event

A file of JSON Lines: a run started, is alive or finished; all of them or none.

```bash
nereus data event send nereus-checks \
  --from-file events.jsonl
```

``` { .text .output title="output" }
✓ 1 event accepted (topic nereus-checks-live)
```

The last hour's events, then each new one; it needs a granted Access of your own.

```bash
nereus data event list nereus-checks \
  --follow
```

``` { .text .output title="output" }
TIME                  EVENT     SUITE                             BY            STATUS
2026-12-24T03:41:02Z  started   test-contract                     wanda         running
2026-12-24T04:03:10Z  finished  test-contract                     wanda         pass
```

What the agents do on the journeys: another product, on its own Topic.

```bash
nereus data event list nereus-board
```

``` { .text .output title="output" }
TIME                  EVENT          ITEM              BY               LINE
2026-12-26T19:02:11Z  item.claimed   example/api#9106  halia            -
2026-12-26T19:13:40Z  item.reported  example/api#9106  halia step-9106  the tests pass
```

What they add up to: the runs going on now.

```bash
nereus data query run nereus-checks running
```

``` { .text .output title="output" }
SUITE          LAYER     STATUS   ELAPSED  BUDGET  STEP       WAITS FOR  AGENT  SESSION TITLE  MACHINE
test-contract  contract  running  12m      20m     data reef  -          wanda  Data reefs     machine-0a1b2c3d
```

### access-apply

A file of Accesses, as 'get --output yaml' prints them; the API writes the owner.

```bash
nereus data access apply \
  --from-file live-view-checks.yaml
```

``` { .text .output title="output" }
data/accesses/live-view-checks unchanged

Next steps:

  nereus data access get live-view-checks
```

An Access never changes.

```bash
nereus data access apply \
  --from-file live-view-checks-never.yaml
```

``` { .text .output title="output" }
✗ data/accesses/live-view-checks does not change: another access is another request. Delete it and ask again:
  nereus data access delete live-view-checks
```

### access-delete

Revoking a Granted Access needs delete at the producer's node; whoever asked withdraws it only while its Approval is undecided.

```bash
nereus data access delete live-view-checks
```

``` { .text .output title="output" }
✓ data/accesses/live-view-checks deleted

Next steps:

  nereus data access list
```
