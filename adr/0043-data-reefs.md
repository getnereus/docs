# 0043. Data reefs: storage, tables, query and data, with data contracts, temporary access and the lake

!!! note "In short"
    Data gets four small Reefs, one contract each: `storage` (`Bucket`), `tables` (`Table`), `query` (`Endpoint`) and `data` (`DataProduct`, `DataAccess`), which governs and never stores. A product is declared by an Open Data Contract Standard (ODCS) file, linted offline, plus the owner and classification Nereus itself requires. Access is a `DataAccess` the producer's approvers grant, turned into a credential the store expires and drops (a PostgreSQL role with `VALID UNTIL`), and its `delete` also ends the consumer's open sessions. The first table is PostgreSQL; Apache Iceberg behind Apache Polaris comes second. Nereus's own check records are the first product.

**Status:** Accepted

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
| `tables` | named tables with a schema, in an engine | `Table` | `postgres-tables` (on `database`) | `polaris` (Iceberg REST Catalog), `lakekeeper` |
| `query` | a SQL endpoint that answers as the real person or agent | `Endpoint` | `trino` | `duckdb` |
| `data` | governance: a contract, an owner, a classification, consumers | `DataProduct`, `DataAccess` | Nereus's own | none |

Each is an API group `<reef>.getnereus.dev/v1alpha1` with a reference Nereid and contract tests (ADR 0042). **`data` never stores data:** a `DataProduct` names its output ports (a `Table`, a `Database`, a `Topic`). It is not a kind of `catalog`: ADR 0016 keeps `catalog` for software (Workload and Package, the file is the truth) with no `Resource` kind.

`Bucket` follows ADR 0017's shape: `owner`, `engine`, and the fields every engine understands (`versioning`, `lifecycle`, `objectLock` with `mode` and `retention`). A Nereid that enforces Object Lock publishes that capability, and a `Bucket` that asks for it reaches only such Nereids. `Table` has `owner`, `engine` (`postgres`, `iceberg`), its schema, and where it lives (a `Database`; for `iceberg` a `Bucket` and a catalog).

### 2. The contract is an ODCS file, and Nereus adds its own gate

A `DataProduct` is declared by an [Open Data Contract Standard](https://bitol-io.github.io/open-data-contract-standard/latest/) file (ODCS, the Bitol project of the Linux Foundation, Apache-2.0), linted offline by the [`datacontract` CLI](https://cli.datacontract.com) (MIT). The PoC linted ODCS v3.1.0 with `datacontract` 1.3.0 in a network namespace with no network.

ODCS's schema does not require an owner: the PoC's contract with no `team` passed the lint. So **the hard gate is Nereus's own:** a product with no owner, no classification on its columns or no schema is refused at admission, after the ODCS lint.

```console
$ nereus data product apply --from-file nereus-checks.odcs.yaml
dataproduct/nereus-checks created (owner team/platform, classification internal, table check_runs on postgres)

$ nereus data product apply --from-file no-owner.odcs.yaml
error: dataproduct/no-owner refused: the contract has no owner
```

### 3. The producer's approvers approve

A `DataAccess` is created on the producer's node; the consumer holds a `request` right there, so by ADR 0031 the Gate's approvers are the producer's. An `internal` product's access is approved by its owner's team; an auto-approval Gate for `internal` products is a later decision.

```console
$ nereus data access create live-view-checks --product nereus-checks --reason "test live view, #3448"
dataaccess/live-view-checks Pending (waits for an approver of team/platform)

$ nereus authorization approval approve live-view-checks
dataaccess/live-view-checks Granted
```

### 4. Temporary access is a credential the store expires, and `delete` ends the sessions

A granted `DataAccess` becomes a credential the store itself expires: on PostgreSQL a login role with `VALID UNTIL` and `SELECT` on the product's tables; later a Polaris catalog role with vended credentials. An `Approval`'s expiry stays the request's deadline, not the access's.

The PoC showed that `VALID UNTIL` refuses new logins after the expiry **but leaves an open session running**. So the Nereid, on the expiry and on `delete`, terminates the role's sessions (`pg_terminate_backend`) before it drops the role, and the revocation is immediate.

### 5. The lake: PostgreSQL first, Iceberg behind Polaris second

The first `Table` engine is `postgres`, in a `Database` of the `cloudnative-pg` Nereid. Apache Iceberg behind the Iceberg REST Catalog of Apache Polaris, with its data in a SeaweedFS `Bucket`, is the second engine, and `check_runs` migrates to it. The object store is SeaweedFS (Apache-2.0): MinIO's repository was archived on 2026-04-25.

### 6. Records through the API, checks off the data path

Records enter only through the Nereus API: `nereus data send <product> --from-file <file>` sends versioned JSON Lines, checked against the contract (ADR 0025's pattern). Freshness and quality are checked by a scheduled query (`max(started)`, later an Iceberg snapshot's time), retention by a scheduled delete, never on every record; backups go to a `storage` bucket.

## The PoC

Run on 2026-12-20, by a script on a throwaway k3d cluster, not a Nereid: the `cloudnative-pg` chart 0.29.1 (checked by SHA-256), the operator 1.30.1 and PostgreSQL 18.6, each pinned by digest as `controllers/cloudnative-pg/cloudnative_pg.py` pins them. The consumer connects over TCP with a password, as a consumer would.

The contract, linted with no network (`unshare -rn`, `datacontract` 1.3.0):

```console
$ datacontract lint nereus-checks.odcs.yaml
🟢 Data contract is valid. Ran 1 checks.

$ datacontract lint no-owner.odcs.yaml        # the same contract with no team
🟢 Data contract is valid. Ran 1 checks.
```

The access, as the consumer `live_view_checks` on the product's table `check_runs`:

```console
== before: no DataAccess, no role
$ SELECT count(*) FROM check_runs;
  FATAL:  password authentication failed for user "live_view_checks"

== before the grant: the role exists, no SELECT on the table
$ SELECT count(*) FROM check_runs;
  ERROR:  permission denied for table check_runs

== during: DataAccess granted (SELECT, VALID UNTIL in 75 s)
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
- A consumer's credential is a password; its rotation and where the consumer keeps it is the `data` Nereid's to settle.

## Open questions

- Whether the API runs a product's fixed queries or hands the consumer a connection: the first slice runs them through the API (#3597).
- SeaweedFS's STS with Polaris, proved in #3602 before Iceberg; RustFS or Polaris's no-STS mode if it fails.
- The names `Endpoint` and `Table`, and `nereus data send`, settled with the first slice of each Reef.

## Alternatives

- One `data` Reef holding tables, query and governance: a broad Reef every Nereid must implement (owner, 2026-12-10, 2026-12-20).
- `DataProduct` as a kind of `catalog`: `catalog` has no `Resource` kind and keeps software apart from data (ADR 0016).
- Iceberg in the first slice: it depends on SeaweedFS's STS with Polaris, still to prove, and row and column rules need Trino.
- DuckLake as the lake: whoever holds the catalog's and the bucket's credentials reads everything.
- MinIO (archived) and Garage (AGPL, no Object Lock) as the object store.

*Origin: the owner's decisions of 2026-12-04 (#2675) and 2026-12-20 (journey #3596), in the design sessions of the data reefs; design in Drive `#pontos/beach/proposals/20261219-1011-data-reefs-design/`, raw data in `#pontos/raw/2026-12-19/` and `#pontos/raw/2026-12-20/`. Accepted by the owner on 2026-12-20, after the PoC.*
