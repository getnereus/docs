# The audit comparison

`nemertes` compares the trail (path A) with the API server's audit log (path B, the write-once bucket Vector writes to) every day and on demand, so a write the trail missed is found without anyone looking ([#2622](https://github.com/getnereus/nereus/issues/2622)).

```bash
nereus audit compare --since 24h
```

```text
✓ 1340 writes to the platform's groups in path B from 2026-12-02T10:00:00Z to 2026-12-03T09:59:00Z
✓ 1337 by the Nereus API in the trail: 1301 by object and resourceVersion, 36 by Audit-ID
✗ 1 write by the Nereus API in path B and not in the trail:
  2026-12-02T14:03:11Z create secrets/vaults/e2e-gap by system:serviceaccount:nereus-system:core audit 5d1c0b6e…
✓ 2 writes by Nereids and the platform's controllers (their own writes), path B only, as expected
✓ Every trail event with a resourceVersion is in path B

Next steps:

  nereus audit list --since 24h
```

It exits 1 on a gap or on a trail event path B does not hold, else 0. `--output json` prints the report; each list names at most 100, the counts are whole.

## Turn it on

```bash
kubectl \
  --namespace nereus-system \
  create secret generic nemertes-path-b \
  --from-literal=access=<reader> \
  --from-literal=secret=<secret>
nereus mandate apply audit-strict \
  --reef audit \
  --nereid nemertes \
  --default \
  --param destination=s3://trail \
  --param retention=7y \
  --param path-b=s3://path-b \
  --param compare=24h
```

| Param | Value |
|---|---|
| `path-b` | `s3://<bucket>`, the bucket Vector writes the audit log to, on the destination's `endpoint` |
| `compare` | how often the daily run compares, `<n>m`, `<n>h` or `<n>d`; `24h` when not given |

The Secret `nemertes-path-b` holds a reader of path B, never its writer. With no `path-b`, nothing is compared and the trail is kept as before.

## The daily run

nemertes keeps this schedule itself: it reads `status.compared` only when it starts, and ignores an `at` in the future, so a write to `trails/status` cannot suspend a run ([#2671](https://github.com/getnereus/nereus/issues/2671)).

Once `compare` has passed since the last run, a pass compares from where the last one ended up to a minute ago, 31 days at most (`message` names what it skipped), and writes the result to the Trail's status:

```bash
nereus audit trail get default --output yaml
```

```yaml
status:
  compared:
    at: "2026-12-03T10:00:00Z"
    since: "2026-12-02T09:59:00Z"
    until: "2026-12-03T09:59:00Z"
    writes: 1340
    matched: 1337
    gaps: 1
    trailOnly: 0
    outside: 0
    nereids: 2
```

The gauges `nemertes_compare_gaps`, `nemertes_compare_trail_only` and `nemertes_compare_last_success_timestamp_seconds` carry the same counts for an alert. A path B that does not answer keeps the last counts, with a `message`.

## How a write is matched

A write of path B is an accepted `create`, `update`, `patch`, `delete` or `deletecollection` of a `<reef>.<domain>` group, at `ResponseComplete`, not a dry run. It lands in exactly one row:

| Row | When |
|---|---|
| by object and resourceVersion | its group, namespace, name and the `resourceVersion` its response carries equal an outcome's in the trail |
| by Audit-ID | the API server authenticated the Nereus API's ServiceAccount, and its `auditID` equals an outcome's `data.auditid` (the header the API sets on every call of a write, [#2632](https://github.com/getnereus/nereus/pull/2632)) |
| gap | the Nereus API's ServiceAccount, and neither |
| Nereids and the platform's controllers | another ServiceAccount of the platform's namespace: its own status and finalizers |
| outside the Nereus API | anyone else, such as `kubectl` |

An outcome is a trail event of the Nereus API whose `data.outcome` is `written`, `held` or `unchanged`.

A `written` or `held` one with a `resourceVersion` that no write of path B holds, by either key, means path B lost lines.

An outcome `unchanged`, or `written` with the verb `unchanged` (the request wrote only other objects), names a `resourceVersion` it did not make: its calls match by Audit-ID alone, and it is never trail-only ([#3764](https://github.com/getnereus/nereus/issues/3764)).

Matches are searched 5 minutes beyond the window.

The API's own writes made outside a request (thetis's built-ins, sweepers) carry no stamp, so they show as gaps: each source gets an issue that gives it an event.

Every write made with the API's credential belongs in the trail. The core Nereid's status, which the API writes on a thread of its own, has its events as `nereid:core` and joins by its Audit-ID ([#2672](https://github.com/getnereus/nereus/issues/2672)).

The Notifications the audit Queue's alert webhook writes (`POST /v1/metrics/alerts`) have theirs as `nereid:victoriametrics`, the Nereid that points the VMAlertmanager at the API ([#2694](https://github.com/getnereus/nereus/issues/2694)).

## The node's disk

Path B loses no line while the store is down for 24 hours: Vector fills its buffer, stops reading, and the lines wait in the API server's rotated files on the node ([#3099](https://github.com/getnereus/nereus/issues/3099)). The node needs 5.7 GiB for it:

| On the node | Disk | Sized by |
|---|---|---|
| `/var/log/kubernetes/audit/` | 5.0 GiB | `audit-log-maxsize=100`, `audit-log-maxbackup=50`: 24 h of the measured 69 MB an hour, three times over, in 51 files |
| `/var/lib/vector/` | 768 MiB | the buffer's `max_size` of 640 MiB, which holds 512 MiB, and one 128 MiB data file more |

Vector's folder peaks in the drain, when it refills the buffer while files already sent wait to be deleted: 714 MiB measured.

`audit-log-maxage=2` keeps a file for the day after a 24 h outage, while Vector drains. `nereus init` sets the three flags on a cluster it creates; a cluster made before keeps its own until it is created again.

A cluster that writes over 208 MB of audit log an hour fills the 50 kept files in under 24 hours; the probe of `test/e2e/audit-gameday --probe` measures it.

## Learn more

- [The audit journal](audit-journal.md): the events of path A and the `Audit-ID` that joins the paths.
- [The audit digest](audit-digest.md): the signed digests of the same trail.
