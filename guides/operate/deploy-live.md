# Deploy to the live cluster

Upgrade the `live` cluster in place from the published charts, check it with the smoke test, and go back one version.

## Before you start

- `live` is today the kept cluster `k3d-nereus` (see [Rebuild the kept cluster](kept-cluster.md)). The end-to-end tests use it too: the script refuses it without `--allow-kept-cluster`; ask the other sessions first.
- A clone of the repository: the script runs on your machine, by hand (#914).
- `NEREUS_LIVE_CONTEXT=k3d-nereus` exported, the kubeconfig context the script uses; `kubectl --context k3d-nereus get nodes` answers.

## Steps

### 1. See the plan

A dry run reads what `live` runs, prints every command and changes nothing.

```bash
scripts/deploy/live --allow-kept-cluster --dry-run
```

### 2. Deploy and test

The script upgrades `nereus-reefs`, then `nereus`, from `oci://ghcr.io/getnereus/nereus/charts`, records the commit of the version's tag as the annotation `deploy.getnereus.dev/commit` on `nereus-system`, then runs the smoke test. Without `--version`, the charts stay at the version `live` runs.

```bash
scripts/deploy/live --allow-kept-cluster
```

The first run on a cluster, or one over a local build, has no version to keep, so it names one; the first also names the installation.

```bash
scripts/deploy/live \
  --allow-kept-cluster \
  --version 0.1.2 \
  --installation-name nereus
```

Each upgrade runs with `--force-conflicts` (the chart decides over a field another manager changed) and `--rollback-on-failure`. When one fails, both charts go back to the last verified version. When there is none, or that fails too, or you press Ctrl-C, the error says what each chart runs and the `--version` that brings both together.

A killed run leaves a release pending, which Helm refuses to upgrade: the next run prints the command that mends it.

### 3. Drop values the chart owns now

A release installed by hand or by `nereus init` may hold values such as an `image` in the local registry. `--reset-values` drops them; give the installation's name again.

```bash
scripts/deploy/live \
  --allow-kept-cluster \
  --version 0.1.2 \
  --reset-values \
  --installation-name nereus
```

### 4. Install a published version

`--version` takes the two charts at that version and the commit of its tag, and refuses one with no tag or no chart. It does not check that the version passed [the published release's check](../../agent/publish.md#the-published-releases-check).

```bash
scripts/deploy/live --allow-kept-cluster --version 0.1.2
```

After the smoke test passes, the namespace records the version (`deploy.getnereus.dev/version`) and the one before it (`previous-version`); until then the new one is `unverified-version`, which a later `--smoke-only` that passes also clears. A local build is no previous version: nothing to roll back to.

### 5. Go back to the previous version

`--rollback` installs the previous version from its published charts, or, after a failed smoke test, the version that passed last, and runs the smoke test. It is refused twice in a row, and when `live` runs another version than the recorded one; the error names the `--version` to use.

The release keeps its values: one set for the newer version also reaches the older chart, which may not know it. `--reset-values` drops them all.

```bash
scripts/deploy/live --allow-kept-cluster --rollback
```

### 6. Verify main before it is published

`scripts/deploy/line` compares the new `main` with the last green commit, else the highest tag, on the paths a release is built from, and runs `make test-contract` and `make test-e2e` on it in a kept worktree. A merge that changed none of those paths is green by inheritance.

```bash
scripts/deploy/line run
```

``` { .text .output title="output" }
fetch: origin/main is dde5f73 (last verified none)
paths: changed since v0.1.8: api/ cli/ controllers/ Makefile
tests: make test-contract test-e2e on dde5f73 in ../nereus-line
ok: test-contract and test-e2e passed in 13m05s
publish: off (would run: make release)
== line green: dde5f73
```

A failed test marks the line red, keeps its log in `~/.local/state/nereus/line/<commit>.log` and exits non-zero. `run --publish` runs `make release` only after green tests; a file `.deploy-paused` in the main clone's root suspends every run.

## Check it worked

The smoke test only reads, then records an unverified version that passed: every Deployment of `nereus-system` rolled out, the annotation `deploy.getnereus.dev/commit` equals the commit, the API answers `/healthz`, and [`nereus doctor`](../../specs/cli/core.html#doctor) passes. Run it alone: it expects the commit of the version `live` runs, or of `--ref`.

```bash
scripts/deploy/live --allow-kept-cluster --smoke-only
```

`scripts/deploy/line status` shows the last verified commit and whether the line is paused.

```bash
scripts/deploy/line status
```

``` { .text .output title="output" }
main     dde5f73  green  2026-11-15 05:25  test-contract,test-e2e 13m05s
paused   no   (<main clone>/.deploy-paused)
```

## Next

- [Meet the time SLO](slo.md) for the tests the line runs.

## Learn more

- `scripts/deploy/live --help`: every option and variable; the repository holds no address or token.
- Rehearse both ways, optionally: `make test-e2e-rollback VERSION=0.1.2`.
- The line is a stand-in: on the platform, k3d-nereus mirrors `main` and builds it (#159, #1613).
