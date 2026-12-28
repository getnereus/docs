# Move the kept cluster to this checkout

`make kept-update` moves the kept cluster `k3d-nereus` to the build of this checkout: the CLI, the Nereus API, thetis and every local Nereid, keeping the Installation and every Reef, Nereid and secret (#2538).

## Before you start

- The kept cluster of [Rebuild the kept cluster](kept-cluster.md), and a clone at the commit to deliver.
- No need to wait for other sessions: `make kept-update` waits its turn for `kept` and the registry (`scripts/lock/resource --status`).
- With a Zone, the Nereid `godaddy` or a registrar's Domain in the cluster, [take them out first](edge-domains.md).

## Steps

### 1. Run it

```bash
make kept-update
```

It runs `make cli`, `make nereids` and [`nereus init`](../../specs/cli/core.html#init) in place, with the profile the cluster was installed with. Each step is one line, and the full output goes to the log whose `tail -f` line it prints first.

What the profile does not hold follows too. Each Reef installed outside the profile is applied again at the version the CLI pins (#2652); one the CLI pins none of is kept.

Each Nereid applied by hand that still runs an older digest is applied again at the new build, one at a time, keeping its `--set` values and bindings (#2676). One that does not come back Ready stops the run with its `fix` line.

A Deployment the chart `nereus` keeps (`core`, `thetis`) is never applied by hand: the Helm upgrade moves it, and a line says it was skipped (#2867).

It refuses `--create-cluster` and a cluster that is not there. `NAME=<cluster>` picks another cluster than `nereus`. An agent runs it only while the owner's go holds in its session (`/land e2e`, `/land e2e until HH:MM` before the end, or `/land e2e always`): the guard `.claude/hooks/guard-kept-cluster` refuses it otherwise.

### 2. Read the check at its end

`scripts/deploy/kept-smoke` ends the run, and also runs alone. It fails when the API's `/healthz` answers another `commit` than `git rev-parse --short HEAD`, or another `version` than the CLI's. It also fails when the API or a Nereid runs another digest than the one the registry holds for the CLI's version. Each failure names its `fix` line:

``` { .text .output title="output" }
✗ the API runs commit '68f72aeb', this checkout is a1d09fce
  fix  scripts/deploy/kept-update --name nereus
```

For `core` or `thetis` on another digest, the `fix` line is the update again, `the chart nereus keeps it: scripts/deploy/kept-update --name nereus`, never `nereus nereid apply`; when that run already happened at the same tag, see #3354.

A Nereid applied by hand with an image of another registry keeps it; its `fix` line is the `nereus nereid apply` of [Update the kept cluster without a rebuild](kept-cluster-update.md).

## Check it worked

The last line is `ok: the API and every Nereid run this build`.

## Next

- [Update the kept cluster without a rebuild](kept-cluster-update.md) to move one Nereid alone.
- [Upgrade the kept cluster to a new release](kept-upgrade.md).
- [Rebuild the kept cluster](kept-cluster.md) when an in-place update is not enough.
