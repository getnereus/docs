# Publish at a hostname

Publish a Reef's endpoint, here Triton, at a hostname of your own domain, while Nereus runs on your machine behind a Cloudflare tunnel.

## Before you start

- A cluster from [Prepare the cluster](../../start/init.md) with the secrets Reef: the Nereid `cloudflare` requires it, and makes the vault `edge`.
- A domain, a Cloudflare account on the free plan, and a named tunnel's credentials from `cloudflared tunnel create nereus`, in `~/.cloudflared/<UUID>.json`.
- The machine's way out to UDP port 7844. With it closed the tunnel runs over HTTP/2 (TCP 7844), and does not notice by itself that a network change cut it.

## Steps

### 1. Apply the edge Reef

[`nereus reef apply edge`](../../specs/cli/reefs/edge.html#apply-reef) adds the kinds `Domain` and `Route`.

```bash
nereus reef apply edge
```

``` { .text .output title="output" }
✓ core/reefs/edge 0.1.0 created
```

### 2. Apply the Nereid cloudflare

[`nereus nereid apply cloudflare`](../../specs/cli/reefs/edge.html#apply-cloudflare) looks after the domain and the tunnel.

```bash
nereus nereid apply cloudflare --reef edge
```

``` { .text .output title="output" }
✓ core/nereids/cloudflare created, Ready
```

### 3. Keep the tunnel's credentials and name the tunnel

Keep the credentials file as the secret `edge/cloudflare-tunnel` with `nereus secrets create edge/cloudflare-tunnel --from-file credentials.json=<file>` ([Keep a secret](../reefs/secrets.md)). Then the Mandate names the tunnel and that secret.

```bash
nereus mandate create cloudflare \
  --reef edge \
  --nereid cloudflare \
  --param tunnel=nereus \
  --param credentialsSecret=edge/cloudflare-tunnel \
  --default
```

``` { .text .output title="output" }
✓ core/mandates/cloudflare created (reef: edge, nereid: cloudflare, default)
```

### 4. Delegate the domain

[`nereus edge domain create`](../../specs/cli/reefs/edge.html#domain-create) has Cloudflare manage the domain and prints its nameservers; point your registrar at them.

```bash
nereus edge domain create getnereus.dev --mandate cloudflare
```

``` { .text .output title="output" }
✓ edge/domains/getnereus.dev created, waiting for its delegation
  nameservers: ada.ns.cloudflare.com, bob.ns.cloudflare.com
  point the registrar of getnereus.dev at them; the domain turns Active once Cloudflare sees it
```

### 5. Carry the hostname through the tunnel

[`nereus edge route create`](../../specs/cli/reefs/edge.html#route-hostname) carries a hostname to the ingress gateway. Create the routes right after the Mandate: until one exists, the tunnel answers 404 for every hostname.

```bash
nereus edge route create triton --hostname triton.getnereus.dev
```

``` { .text .output title="output" }
✓ edge/routes/triton created, Ready: https://triton.getnereus.dev
```

A route may also name the endpoint a Reef publishes, never a cluster, a namespace, a Service or a port (#1951). [`nereus edge endpoint list`](../../specs/cli/reefs/edge.html#endpoint-list) shows every endpoint the Nereids publish, with the hostnames each one serves; none is published by default. The Nereid's own apply grants one, then the route names it:

```bash
nereus edge endpoint list
nereus nereid apply triton --reef rooms --publish mcp
nereus edge route create triton \
  --hostname triton.getnereus.dev \
  --endpoint rooms/mcp
```

The tunnel carries the hostname only when the endpoint is publishable, granted and served on that hostname; otherwise the route says why (`NotPublished`, `NotServed`, `NoEndpoint`, or `Exposes` when the hostname also serves an endpoint that may not leave the cluster: the tunnel carries the whole hostname). The kept cluster's routes move to endpoints with #2011.

Only a Nereid with an HTTPRoute of its own on the hostname counts for `Exposes`: what a Nereid says in its status alone never takes another Nereid's route off the air.

Any other HTTPRoute the entrance's Gateway admits on the hostname makes the route `Exposes` too, naming it as `<namespace>/<name>`: one with no Nereid label (the chart's `core`, one a Release made), one of another namespace, or one whose Nereid publishes no granted endpoint there. Give such a host its own hostname, or publish its endpoint.

## Check it worked

`nereus edge domain list` shows the domain Active once the delegation arrives, and `nereus edge route list` shows every hostname the platform answers; then `https://triton.getnereus.dev` answers.

```bash
nereus edge route list
```

``` { .text .output title="output" }
NAME     HOSTNAME               ENDPOINT  MANDATE     READY   URL
auth     auth.getnereus.dev     -         cloudflare  True    https://auth.getnereus.dev
portal   portal.getnereus.dev   -         cloudflare  True    https://portal.getnereus.dev
triton   triton.getnereus.dev   -         cloudflare  True    https://triton.getnereus.dev
```

When the machine loses its network, the addresses answer again by themselves within a minute or two of its return. Until then `nereus status` shows the Nereid `cloudflare` NotReady, saying which tunnel is down.

```bash
nereus status
```

## Next

- [Rebuild the kept cluster](kept-cluster.md), which publishes Triton, the realm and the portal this way.
- [Update a cluster that has Zones](edge-domains.md), the old name of the kind Domain.

## Learn more

- With a Cloudflare API token in a secret of the vault `edge` (`--param apiTokenSecret=edge/cloudflare-token` on the Mandate), the Nereid creates or adopts the tunnel itself, with no `cloudflared tunnel create` ([#1961](https://github.com/getnereus/nereus/issues/1961), `deploy/edge/README.md`).
- ADR 0005: Nereids publish their endpoints and commands in `status`.
