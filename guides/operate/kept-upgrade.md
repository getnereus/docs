# Upgrade the kept cluster to a new release

Move the kept cluster `k3d-nereus` to the latest release of Nereus, keeping the Installation and every Reef, Nereid and secret.

These commands were read in the code and have not yet been run on a release upgrade.

## Before you start

- The kept cluster of [Rebuild the kept cluster](kept-cluster.md), running a version older than the release.
- A `nereus` [installed from a release](../../start/install.md), not by `make cli`, with `NEREUS_NEREIDS_REGISTRY` and `NEREUS_NEREIDS_TAG` unset.
- The owner runs it. An agent needs the owner's word, asks its [peers](../../agent/peers.md) first, and the guard `.claude/hooks/guard-kept-cluster` refuses its `nereus init` here.
- With a Zone, the Nereid `godaddy` or a registrar's Domain in the cluster, [take them out first](edge-domains.md).

## Steps

### 1. Get the release's CLI

[`nereus upgrade`](cli-update.md) installs the latest release. `nereus --version` then prints the version the cluster is going to run.

```bash
nereus upgrade
```

### 2. Keep what you set yourself

Read what the release `nereus` holds:

```bash
helm get values nereus \
  --kube-context k3d-nereus \
  --namespace nereus-system
```

Copy only what you set, such as `installation.profile.nereids` with its `images`, into a file for [`--values`](../../reference/profiles.md#change-what-a-profile-installs). Leave out `image`, `thetis`, `ingress`, `audit`, and the `registry` and `tag` of `installation.profile` and of its `nereids`: they could hold the cluster at its old build.

If you set NATS's `storeSize` yourself, check that it [has room for the board's events](https://github.com/getnereus/nereus/blob/main/controllers/nats/README.md#upgrading-with-a-small-store-4434-4475), 32M more.

### 3. Upgrade both charts

[`nereus init`](../../specs/cli/core.html#init) upgrades the cluster of the current kube context, whatever `--name` says, so select it first:

```bash
kubectl config use-context k3d-nereus
```

It runs `helm upgrade` on `nereus-reefs`, then on `nereus`, with the charts published at the CLI's version. Add `--values <file>` when step 2 gave one. With `--dry-run` first, it prints both commands and changes nothing.

```bash
nereus init \
  --target k3d \
  --use-current-context \
  --name nereus \
  --profile internal-developer-platform \
  --yes
```

Do not run `helm upgrade --reuse-values` in its place: on a cluster that [ran a checkout's build](kept-update.md), it keeps that build's images.

### 4. Move the Nereids it stopped at

`init` leaves the image of a Nereid applied by hand, and ends naming each one with a `fix` line. Run each line, then `init` again ([why](kept-cluster-update.md#5-move-each-nereid-applied-by-hand-that-should-change)).

The chart keeps `core` and `thetis`: they move with step 3, never with `nereus nereid apply`.

### 5. Move what the profile does not hold

`init` pointed the CLI at `localhost`; [log in](../../specs/cli/reefs/authentication.html#login) at the public address again:

```bash
nereus login https://api.getnereus.dev
```

Compare [`nereus reef list`](../../specs/cli/core.html#reef-list) and [`nereus nereid list`](../../specs/cli/core.html#nereid-list) with [`nereus profile describe internal-developer-platform`](../../specs/cli/core.html#profile-describe).

Apply each Reef the profile lacks, except `installation` and `tenancy`, which the charts keep. Then apply every Nereid it lacks, also one in a Reef it holds, such as `github`. Leave out Reefs and Nereids you built yourself. `apply` keeps the `--set` values. Triton, for one:

```bash
nereus reef apply rooms
```

```bash
nereus nereid apply triton --reef rooms
```

### 6. Restart the gateway, when istiod's values changed

The gateway's proxy reads them only when its Pod is created again.

```bash
kubectl \
  --context k3d-nereus \
  rollout restart deployment/istio-gateway \
  --namespace istio-system
```

## Check it worked

The Profile is Ready, [`nereus status`](../../specs/cli/core.html#status) shows every Reef Ready, and the public hostnames answer as after [a rebuild](kept-cluster.md#check-it-worked).

```bash
kubectl \
  --context k3d-nereus \
  get profiles.installation.getnereus.dev nereus
```

Ready does not prove the version. Each image below must come from `ghcr.io/getnereus/nereus`, at the version `nereus --version` prints; one from `localhost:5111` was left behind:

```bash
nereus nereid list
```

The realm's configuration has an `issuer` that starts with `https://`; with `--fail`, `curl` stops on an HTTP error:

```bash
curl \
  --fail \
  https://auth.getnereus.dev/realms/nereus/.well-known/openid-configuration
```

## Next

- [Move the kept cluster to this checkout](kept-update.md), for a commit that no release holds.
- [Update the kept cluster without a rebuild](kept-cluster-update.md), to move one Nereid alone.
