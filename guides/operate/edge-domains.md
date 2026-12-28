# Update a cluster that has Zones

The edge Reef's kind `Zone` is now called `Domain`, and the `Domain` a registrar had is gone with its Nereid `godaddy` (#4625). Do this once, when you update a cluster that has either.

These commands were read in the code and have not yet been run on such a cluster.

The Routes stay as they are: none names a Zone, and nothing here changes a DNS record or the tunnel.

## Before you start

- A cluster where `kubectl get customresourcedefinitions` finds `zones.edge.getnereus.dev`.
- The CLI the cluster runs now: a newer one knows neither `nereus edge zone` nor `godaddy`.

## Steps

### 1. Note the Zones, then delete them

Keep each name and its Mandate: step 5 makes them again. A delete only forgets the Zone; the zone stays at Cloudflare.

```bash
nereus edge zone list
nereus edge zone delete example.com
```

### 2. Delete the registrar's Domains and the Nereid godaddy

Skip this when `nereus nereid list` shows no `godaddy`. Nothing changes at the registrar. Never run it after step 4: the same line then deletes the new Domains.

```bash
kubectl delete domains.edge.getnereus.dev --all
nereus nereid delete godaddy
```

### 3. Update the cluster

[Move it to this checkout](kept-update.md) or [to a new release](kept-upgrade.md). Both run [`nereus init`](../../specs/cli/core.html#init), which deletes the old kinds with your kubeconfig while no object of them exists.

With one left, `init` stops at the step `kinds`, changes neither kind and prints the `kubectl` lines that take the object out. Run them, then `init` again.

### 4. Apply the edge Reef and its Nereid

`make kept-update` does this itself when the Nereid runs an image of the local registry (`localhost:5111`); with one from `ghcr.io`, run the second command after it.

Never run [`nereus reef apply`](../../specs/cli/reefs/edge.html#apply-reef) before `init`: an API from before this change does not refuse it, and it would write the new Domain over the old one, whose objects `init` then no longer tells apart.

```bash
nereus reef apply edge
nereus nereid apply cloudflare --reef edge
```

From `init` until the end of this step, the Nereid `cloudflare` reads NotReady or `NotConformant`. The tunnel goes on carrying the Routes.

### 5. Create the Domains

[`nereus edge domain create`](../../specs/cli/reefs/edge.html#domain-create) takes the zone already at Cloudflare, so a delegated domain is Active at once.

```bash
nereus edge domain create example.com --mandate cloudflare
```

## Check it worked

The step `kinds` of `init` ended with `zones.edge.getnereus.dev retired`. The Nereid `cloudflare` is Ready, and each Domain is Active:

```bash
nereus nereid list
nereus edge domain list
nereus edge route list
```

## Next

- [Publish at a hostname](edge.md).
