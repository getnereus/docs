# The edge Reef

Every command of the edge Reef: domains and routes, in the order a person types them.

## Commands

- [`nereus reef apply edge`](../../specs/cli/reefs/edge.html#apply-reef) One command applies the edge Reef, with its kinds Route and Domain
- [`nereus nereid apply cloudflare`](../../specs/cli/reefs/edge.html#apply-cloudflare) The cloudflare Nereid runs the tunnel its Mandate names
- [`nereus edge domain create getnereus.dev`](../../specs/cli/reefs/edge.html#domain-create) A domain gets the nameservers that will answer for it
- [`nereus edge route create triton`](../../specs/cli/reefs/edge.html#route-hostname) A route makes a hostname reach the platform
- [`nereus edge endpoint list`](../../specs/cli/reefs/edge.html#endpoint-list) The Nereids say what they serve, never where it runs
- [`nereus edge route create triton`](../../specs/cli/reefs/edge.html#route-create) A route publishes a Reef's endpoint at a fixed address
- [`nereus edge apply`](../../specs/cli/reefs/edge.html#apply-file) One file applies every Route and Domain, each checked before any is written
- [`nereus edge route delete triton`](../../specs/cli/reefs/edge.html#route-delete) A delete waits until its Nereid takes away what it made, unless told not to

## Examples

### apply-reef

Apply the edge Reef.

```bash
nereus reef apply edge
```

``` { .text .output title="output" }
✓ core/reefs/edge 0.1.0 created

Next steps:

  nereus edge --help
  nereus nereid apply <nereid> --reef edge
```

### apply-cloudflare

Apply the cloudflare Nereid to the edge Reef.

```bash
nereus nereid apply cloudflare \
  --reef edge
```

``` { .text .output title="output" }
✓ core/nereids/cloudflare created, Ready

Next steps:

  nereus mandate create cloudflare --reef edge --nereid cloudflare --param tunnel=<tunnel> --param credentialsSecret=edge/<secret> --default
  nereus edge route create <name> --hostname <hostname>
```

### domain-create

Delegate the domain to the platform.

```bash
nereus edge domain create getnereus.dev \
  --mandate cloudflare
```

``` { .text .output title="output" }
✓ edge/domains/getnereus.dev created, waiting for its delegation
  nameservers: ada.ns.cloudflare.com, bob.ns.cloudflare.com
  point the registrar of getnereus.dev at them; the domain turns Active once Cloudflare sees it

Next steps:

  nereus edge domain get getnereus.dev
```

The portal lists the Domains and the Routes under **Edge**. An opened one says its facts, why it is not Ready and its Nereid, with **Delete** for who may.

The **+** creates one; a Domain and a Route never change.

### route-hostname

Carry Triton's hostname to the instance's entrance.

```bash
nereus edge route create triton \
  --hostname triton.getnereus.dev
```

``` { .text .output title="output" }
✓ edge/routes/triton created, Ready: https://triton.getnereus.dev

Next steps:

  nereus edge route get triton
```

### endpoint-list

What the Nereids serve at the instance's entrance.

```bash
nereus edge endpoint list
```

``` { .text .output title="output" }
REEF            ENDPOINT  NEREID         PROTOCOL  PATHS                      HOSTS               PUBLISHABLE  PUBLISHED  ROUTES
authentication  realm     keycloak       http      /realms/nereus,/resources  auth.example.com    yes          no         -
rooms           mcp       triton         http      /                          triton.example.com  yes          no         -
portal          web       nereus-portal  http      /                          portal.example.com  yes          no         -
```

### route-create

Publish Triton's MCP endpoint.

```bash
nereus edge route create triton \
  --hostname triton.example.com \
  --endpoint rooms/mcp
```

``` { .text .output title="output" }
✓ edge/routes/triton created, Ready: https://triton.example.com

Next steps:

  nereus edge route get triton
```

### apply-file

Apply a file: a Domain and a Route, in the file's order.

```bash
nereus edge apply \
  --from-file edge.yaml
```

``` { .text .output title="output" }
✓ edge/domains/example.com created
✓ edge/routes/triton created

Next steps:

  nereus edge route list
  nereus edge domain list
```

### route-delete

Delete the Route: it waits until its Nereid stopped carrying the hostname.

```bash
nereus edge route delete triton
```

``` { .text .output title="output" }
✓ edge/routes/triton deleted (its Nereid no longer carries the hostname)

Next steps:

  nereus edge route list
```
