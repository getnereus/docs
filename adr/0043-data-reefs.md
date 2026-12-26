# 0043. Data reefs: storage, tables, query and data, with data contracts, temporary access and the lake

!!! note "In short"
    Data gets four small Reefs, one contract each: `storage` (`Bucket`), `tables` (`Table`), `query` (`Endpoint`) and `data` (`Product`, `Access`), which governs and never stores. A product is declared by an Open Data Contract Standard (ODCS) v3.2.0 file that carries only the data's shape, never where it lives; the Nereus API checks it against the official ODCS JSON Schema, then the owner and classification Nereus itself requires. Access is an `Access` the producer's approvers grant, turned into a credential the store expires and drops (a PostgreSQL role with `VALID UNTIL`), and its `delete` also ends the consumer's open sessions. The first table is PostgreSQL; Apache Iceberg behind Apache Polaris comes second. Nereus's own check records are the first product.

**Status:** Accepted (2026-12-20, amended 2026-12-21, 2026-12-22, 2026-12-24, 2026-12-25 and 2026-12-26)

## Context

- **Nereus's own records need a home.** The test live view of #3448 (Journey: the tests follow the test pyramid) needs every machine's check records; today they live in one file per machine (`~/.local/state/nereus/checks/<name>.jsonl`), unreachable from other machines and from the portal. #1741 (the cloudnative-pg Nereid backs up each Database) needs object storage, and no object store runs on `k3d-nereus`.
- **ADR 0017 (resource Reefs)** foresees `storage` with `Bucket` and leaves the lake to come "one by one when `catalog check` points at the gap". The gap is now Nereus's own.
- **#2668 (a data reef: data contracts, a catalog and access requests between squads)** asked for governed data after *Agentic AI for Platform Engineering* (chapter 2: contracts, a catalog, access requests, federated computational governance). #2675 listed its six open decisions; the owner chose on 2026-12-20 to start them on Nereus's own records (journey #3596, Data reefs foundation).
- **Small Reefs** (owner, 2026-12-10): small contracts that work together as one capability, never one broad Reef every Nereid must implement in full.
- **ADR 0025 (the metrics intake)** sets the pattern: records enter only through the Nereus API, from a declared source, as versioned JSON Lines. **ADR 0031 (gates and approvals)** holds a request in `Pending` for an approver.

## Decision

### 1. Four Reefs, the governance one of its own

| Reef | Contract | Kinds | First Nereid | Later Nereids |
|---|---|---|---|---|
| `storage` | where bytes live | `Bucket` | `seaweedfs` | `versity` (write-once), cloud buckets |
| `tables` | named tables with a schema, in an engine | `Table` | `panope` (PostgreSQL, on `database`) | `polaris` (Iceberg REST Catalog), `lakekeeper` |
| `query` | a SQL endpoint that answers as the real person or agent | `Endpoint` | `trino` | `duckdb` |
| `data` | governance: a contract, an owner, a classification, consumers | `Product`, `Access` | Nereus's own | none |

Each is an API group `<reef>.getnereus.dev/v1alpha1` with a reference Nereid and contract tests (ADR 0042). **`data` never stores data:** a `Product` names its output ports (a `Table`, a `Database`, a `Topic`). Its kinds are `Product` and `Access`, not `DataProduct` and `DataAccess`: the Reef already says data (owner, 2026-12-21). It is not a kind of `catalog`: ADR 0016 keeps `catalog` for software (Workload and Package, the file is the truth) with no `Resource` kind.

`Bucket` follows ADR 0017's shape: `owner`, `engine`, and the fields every engine understands (`versioning`, `lifecycle`, `objectLock` with `mode` and `retention`). A Nereid that enforces Object Lock publishes that capability, and a `Bucket` that asks for it reaches only such Nereids. `Table` has `owner`, `engine` (`postgres`, `iceberg`), the `Product` which of its tables it is, and its schema; the Nereus API writes the owner's node and the schema from the Product, never from the client. Where it lives is its Mandate's parameter (`database`; for `iceberg` a `Bucket` and a catalog), never its spec. It is made by its own command, never by applying the Product; an apply takes a new column of the contract and refuses one gone or changed; one that holds rows is deleted only with its name given again (amended with #3686, 2026-12-21, and #4050, 2026-12-24).

### 2. The contract is an ODCS file, checked by the Nereus API, and Nereus adds its own gate

A `Product` is declared by an [Open Data Contract Standard](https://bitol-io.github.io/open-data-contract-standard/latest/) v3.2.0 file (ODCS, the Bitol project of the Linux Foundation, Apache-2.0). The CLI reads the file and sends it whole; **the Nereus API checks it**, never the CLI, so a portal gets the same answer: against the official ODCS v3.2.0 JSON Schema, vendored in the Reef with its source, tag and SHA-256 (`reefs/data/odcs/`). The [`datacontract` CLI](https://cli.datacontract.com) (MIT) is not used by Nereus, to keep one vendor's tool off the path; a person may still run it locally.

**The contract carries no physical detail of the real resource:** no server, host, port, database or environment. The team declares only the data's shape; where it lives is resolved per environment by Mandates (ADR 0017, #3598). A contract with a `servers` block is refused.

ODCS's schema does not require an owner: the PoC's contract with no `team` passed it. So **the hard gate is Nereus's own:** a product with no owner (`team.name`, which must name one Team of the teams Reef), no schema, an object with no properties or a column with no classification is refused, after the JSON Schema. The `Product` kind holds the same gate at admission.

```console
$ nereus data product apply --from-file nereus-checks.odcs.yaml
✓ data/products/nereus-checks created (owner team/platform, classification internal, tables check_runs, check_steps)

$ nereus data product apply --from-file no-owner.odcs.yaml
✗ data/products/no-owner refused: the contract has no owner. Add team: {name: <team>}, the Team that owns the data (see 'nereus teams list')
```

### 3. The producer's approvers approve

An `Access` is created on the producer's node; the consumer holds a `request` right there, so by ADR 0031 the Gate's approvers are the producer's. An `internal` product's access is approved by its owner's team; an auto-approval Gate for `internal` products is a later decision.

```console
$ nereus data access create live-view-checks --product nereus-checks --reason "test live view, #3448"
✓ data/accesses/live-view-checks created (access for 8h), waiting for approval (authorization/approvals/live-view-checks-create-4c1e; approvers: team/platform)

$ nereus authorization approval approve live-view-checks-create-4c1e
✓ authorization/approvals/live-view-checks-create-4c1e approved; data/accesses/live-view-checks released

$ nereus data access delete live-view-checks
✓ data/accesses/live-view-checks deleted
```

The hold is a Gate by configuration only, as a Room's (#2102): the Nereus API writes the `Access` on the node the Product's owner Team sits on (its `spec.owner`), and a Gate of `data/accesses` there lists the owner Team as its approvers; the data Reef writes no approval flow of its own (amended with #3597, 2026-12-21).

### 4. Temporary access is a credential the store expires, and `delete` ends the sessions

A granted `Access` becomes a credential the store itself expires: on PostgreSQL a login role with `VALID UNTIL` and `SELECT` on the product's tables; later a Polaris catalog role with vended credentials. An `Approval`'s expiry stays the request's deadline, not the access's.

How long the access lasts is the request's `--expires` (`spec.expires`): people get a temporary access by default, the data Mandate's `accessExpires` (8h), and a routine that always runs may ask for a permanent one with `--expires never`, a role with no `VALID UNTIL`; the held line says `permanent access` before anyone decides. Recertifying permanent grants is a later issue (amended with #3597, 2026-12-21).

The PoC showed that `VALID UNTIL` refuses new logins after the expiry **but leaves an open session running**. So the Nereid, on the expiry and on `delete`, terminates the role's sessions (`pg_terminate_backend`) before it drops the role, and the revocation is immediate.

How it works (amended with #3688, 2026-12-22):

- **The Nereid of the product's tables makes the credential** (`panope`), since it owns the store; the `data` Nereid answers the `Access` and each writes its own part of the status (ADR 0005, one writer per field).
- **One Secret per `Access`**, `<access>-access`, in the Service Binding layout. The API and the CLI name it and never read it.
- **A role is ended, never kept for later:** each pass ends every role whose `Access` does not stand now, so a missed event leaves nothing open. An `Access` made again gets another role and password, and so does a credential that lost its Secret or its role: that is its rotation in this first cut.
- **All of a product's tables in one Database**, or no credential: one Secret opens one Database.
- **The API runs a product's fixed queries** (amended with #3599, 2026-12-22), and a consumer may still connect with its own credential. A query is asked by its name, never as SQL, by whoever holds a granted `Access` of their own, and the Nereid runs it as that `Access`'s role: PostgreSQL refuses it too once the access ended.
- **The API also reads a Table's rows, a page at a time** (amended 2026-12-25, #4051): by the fixed queries' own rule for a person, a granted `Access` of the caller's own asked on every page and the Nereid reading as that `Access`'s role, in the order of the primary key, at most 100 rows a page and never a count. A machine also needs `get` on `data/rows`, a right apart from the one on `data/queries`, which was given for fixed answers. The page's cursor is the Nereid's, random and kept in its memory.
- **The audit trail keeps each read of data** (amended with #4285, 2026-12-26): each run of a fixed query and each page of rows, granted or refused, is one event (ADR 0035, the platform's event contract) with who, the product, the table or the query, the `Access` and the number of rows. Never a value, a parameter or the cursor. When the audit's Queue does not take it, the read is refused with 503 and no data goes out. A read made in the store itself, with an `Access`'s own credential, does not pass through the API and is not in it.
- **What a run does now goes as events, never as records** (amended with #3599, 2026-12-24): `nereus data event send` puts `started`, `alive` and `finished` on the Topic `nereus-checks-live`, which thetis makes where the product is (#3981), each a CloudEvent (ADR 0035) of type `dev.getnereus.data.run.<word>.v1` whose `source` is its sender's run and whose data is the run's whole state. The API reads the last hour back for the query `running` and keeps nothing. Reading asks for a granted `Access`, sending for `create` on `data/records`; the audit takes `started` and `finished`, never `alive`.

### 5. The lake: PostgreSQL first, Iceberg behind Polaris second

The first `Table` engine is `postgres`, in a `Database` of the `cloudnative-pg` Nereid. Apache Iceberg behind the Iceberg REST Catalog of Apache Polaris, with its data in a SeaweedFS `Bucket`, is the second engine, and `check_runs` migrates to it. The object store is SeaweedFS (Apache-2.0): MinIO's repository was archived on 2026-04-25.

### 6. Records through the API, checks off the data path

Records enter only through the Nereus API: `nereus data send <product> --from-file <file>` sends versioned JSON Lines, checked against the contract (ADR 0025's pattern). Freshness and quality are checked by a scheduled query (`max(started)`, later an Iceberg snapshot's time), retention by a scheduled delete, never on every record; backups go to a `storage` bucket.

```console
$ nereus data send nereus-checks --table check_runs --from-file runs.jsonl
2 records accepted, 1 refused (contract nereus-checks 1.0.0)
  line 3: duration_seconds is not a number
```

How it works (amended with #3686, 2026-12-21):

- **Its own right:** `create` on `data/records` at the node of the Product's owner Team, for a person or a machine; no right on the contract gives it, and no Gate holds it, since a record is no object.
- **The API checks, the Nereid writes:** the API checks each record against the Table's columns, copied from the contract, and hands the good ones to the Nereid of the Table's Mandate over HTTP inside the cluster, with a ServiceAccount token of its own for the audience `nereus-tables` that the Nereid checks with a TokenReview, as the machine token exchange does (ADR 0032). The contract between them is in `api/tables_nereid.py`.
- **A repeated record adds nothing:** the contract's primary key tells it by its value (1 and 1.0 are one, as an instant written in two zones is), so a table needs one, and a file is sent again with no harm.
- **The API writes who sent a row, where the contract says so** (amended with #4039, 2026-12-24): a column marked with ODCS's own `customProperties`, `nereusWrites: actor`, takes `user:<subject>` from the token, as a live event does. A record that brings it is refused, and so is a sender whose User cannot be read. A mark Nereus does not know refuses the contract. In the primary key, two senders may use one id.
- **A Table is closed before it is deleted**, or given to a Product made again under its name: the Nereid closes one that holds no row, so no record lands in between, and opens it again when the write never comes.
- **A Table with rows goes only by its name** (owner, 2026-12-24, amended with #4050): the API compares the name the request gives, whole and exact, refuses any other and says how many rows would be lost. The word that the rows may go travels in the same close, with the Table's uid; the Nereid keeps it beside the close, never on the object, so nobody who edits a Table can forge it. It ends with the close, and a delete made later keeps the rows; when the API's own delete fails, the word stands until then (60 s) for a delete made past the API too. A tool of the MCP server may not give the name.
- **A refusal** carries the line, the column and the reason, never a value; the audit keeps the sender, the product, the table and the counts.

## The PoC

Run on 2026-12-20, by a script on a throwaway k3d cluster, not a Nereid: the `cloudnative-pg` chart 0.29.1 (checked by SHA-256), the operator 1.30.1 and PostgreSQL 18.6, each pinned by digest as `controllers/cloudnative-pg/cloudnative_pg.py` pins them. The consumer connects over TCP with a password, as a consumer would.

The contract, linted with no network (`unshare -rn`, `datacontract` 1.3.0; Nereus itself checks it against the ODCS JSON Schema instead, section 2):

```console
$ datacontract lint nereus-checks.odcs.yaml
🟢 Data contract is valid. Ran 1 checks.

$ datacontract lint no-owner.odcs.yaml        # the same contract with no team
🟢 Data contract is valid. Ran 1 checks.
```

The access, as the consumer `live_view_checks` on the product's table `check_runs`:

```console
== before: no Access, no role
$ SELECT count(*) FROM check_runs;
  FATAL:  password authentication failed for user "live_view_checks"

== before the grant: the role exists, no SELECT on the table
$ SELECT count(*) FROM check_runs;
  ERROR:  permission denied for table check_runs

== during: Access granted (SELECT, VALID UNTIL in 75 s)
$ SELECT count(*) FROM check_runs;
  2
$ INSERT INTO check_runs VALUES ('r3','unit',now(),1,'pass');
  ERROR:  permission denied for table check_runs

== after VALID UNTIL: a new login is refused, a session opened before it is not
$ SELECT count(*) FROM check_runs;
  FATAL:  password authentication failed for user "live_view_checks"
  long session: opened|2
  long session: still open after expiry|2

== renewed, then deleted while a session is open: terminate the role's sessions, drop the role
  sessions terminated: 1
  open session: FATAL:  terminating connection due to administrator command
$ SELECT count(*) FROM check_runs;
  FATAL:  password authentication failed for user "live_view_checks"
```

## Prior art

- The data product, its contract and federated computational governance: data mesh, by Zhamak Dehghani ([Data Mesh Principles and Logical Architecture](https://martinfowler.com/articles/data-mesh-principles.html), 2020; not opened in this session); *Agentic AI for Platform Engineering* (Reichert, Duarte, Nagase; Packt, 2026), chapter 2.
- [ODCS](https://github.com/bitol-io/open-data-contract-standard) (Bitol, Linux Foundation) and the [`datacontract` CLI](https://github.com/datacontract/datacontract-cli).
- [Apache Iceberg](https://iceberg.apache.org) and its REST Catalog, [Apache Polaris](https://polaris.apache.org), [Trino](https://trino.io), [SeaweedFS](https://github.com/seaweedfs/seaweedfs), [Versity Gateway](https://github.com/versity/versitygw).
- PostgreSQL's [`VALID UNTIL`](https://www.postgresql.org/docs/current/sql-createrole.html), which applies to password authentication only.

## Consequences

- ADR 0017's table gains `tables`, `query` and `data`; `storage` moves up, because Nereus itself asks for it.
- The write-once store of #2566 becomes a `Bucket` served by `versity`.
- Every Nereid of these Reefs follows ADR 0042: contract tests against its reference Nereid, the real tool only in a real-tools test on a throwaway cluster.
- The metrics intake (ADR 0025) and the data intake share one pattern.
- A consumer's credential is a password; where it is kept and how it is made again is settled in section 4 (#3688).

## Open questions

- SeaweedFS's STS with Polaris, proved in #3602 before Iceberg; RustFS or Polaris's no-STS mode if it fails.
- The name `Endpoint`, settled with the first slice of its Reef (`Table` and `nereus data send`: #3686).

## Alternatives

- One `data` Reef holding tables, query and governance: a broad Reef every Nereid must implement (owner, 2026-12-10, 2026-12-20).
- `Product` as a kind of `catalog`: `catalog` has no `Resource` kind and keeps software apart from data (ADR 0016).
- Iceberg in the first slice: it depends on SeaweedFS's STS with Polaris, still to prove, and row and column rules need Trino.
- The `datacontract` CLI as the check in the API: one vendor's tool on the path of every write; the official JSON Schema is the standard's own (owner, 2026-12-21).
- Where the data lives in the contract (ODCS `servers`): the same contract would name one environment's host; Mandates resolve it per environment instead (owner, 2026-12-21).
- DuckLake as the lake: whoever holds the catalog's and the bucket's credentials reads everything.
- MinIO (archived) and Garage (AGPL, no Object Lock) as the object store.

*Origin: the owner's decisions of 2026-12-04 (#2675) and 2026-12-20 (journey #3596), in the design sessions of the data reefs; design in Drive `#pontos/beach/proposals/20261219-1011-data-reefs-design/`, raw data in `#pontos/raw/2026-12-19/` and `#pontos/raw/2026-12-20/`. Accepted by the owner on 2026-12-20, after the PoC; amended on 2026-12-21 with #3597 (the kind names, the API's check against the vendored JSON Schema, no `servers` in a contract; the `Access` held by a Gate by configuration only, and permanent access with `--expires never`), and with #3686 (the `Table` made by its own command, the records' right, the API's call to its Nereid); on 2026-12-22 with #3688 (who makes an `Access`'s credential, its Secret and its end), and with #3599 (the API runs the fixed queries, as the `Access`'s own role); on 2026-12-25 with #4051 (the API reads a Table's rows, a page at a time).*
