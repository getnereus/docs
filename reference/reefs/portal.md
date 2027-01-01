# The portal Reef

Nereus in the browser: a PWA that signs a person in, shows who they are and the instance's status, one card per Nereid naming the Reefs it serves.

## Commands

- [`nereus reef apply portal`](../../specs/cli/reefs/portal.html#reef-apply) The portal Reef, with no kinds
- [`nereus nereid apply nereus-portal`](../../specs/cli/reefs/portal.html#nereid-apply) The nereus-portal Nereid requires the authentication Reef
- [`nereus mandate apply nereus-portal`](../../specs/cli/reefs/portal.html#mandate-apply) The publicUrl writes the HTTPRoute
- [`curl https://portal.example.com/healthz`](../../specs/cli/reefs/portal.html#open) The PWA, its config, and the API behind the person's token
- [`nereus portal widget list`](../../specs/cli/reefs/portal.html#widget-list) The widgets a person may put on their Home
- [`nereus portal widget get usage/week`](../../specs/cli/reefs/portal.html#widget-get) One widget: what it says, reads and draws

## Examples

### reef-apply

The authentication Reef and a Nereid of it come first.

```bash
nereus reef apply portal
```

``` { .text .output title="output" }
✓ core/reefs/portal created (portal.getnereus.dev/v1alpha1)

Next steps:

  nereus portal --help
  nereus nereid apply <nereid> --reef portal
```

### nereid-apply

One process, two ports: 8080 the controller's, inside the cluster, 8081 the portal's.

```bash
nereus nereid apply nereus-portal \
  --reef portal
```

``` { .text .output title="output" }
✓ core/nereids/nereus-portal created, Ready, pinned to sha256:b4f9fe726220: see 'nereus portal --help'
  core/mandates/nereus-portal created (reef: portal, nereid: nereus-portal, default)

Next steps:

  nereus mandate apply nereus-portal --reef portal --nereid nereus-portal --param publicUrl=https://portal.example.com
```

### mandate-apply

The gateway parameter takes another Gateway, istio-system/ingress by default (#728); publicUrl is used by its origin, its path dropped: the invitation links and the API answer at the root of its host (#3340).

```bash
nereus mandate apply nereus-portal \
  --reef portal \
  --nereid nereus-portal \
  --param publicUrl=https://portal.example.com
```

``` { .text .output title="output" }
✓ core/mandates/nereus-portal configured (reef: portal, nereid: nereus-portal, default)

Next steps:

  nereus mandate list
```

### open

Open it on a phone and install it; the login is Authorization Code with PKCE.

```bash
curl https://portal.example.com/healthz
```

``` { .text .output title="output" }
ok
```

### widget-list

Each installed Reef's widgets that the person may read, by the name a Home gives them, and the portal's own cards.

```bash
nereus portal widget list
```

``` { .text .output title="output" }
WIDGET            TITLE      SIZES    REEF
core/not-ready    Not ready  M, L     core
portal/attention  Attention  S, M, L  portal
portal/shortcuts  Shortcuts  M, L     portal
usage/today       Today      S, M     usage
usage/week        Week       S, M, L  usage
```

### widget-get

A widget by the name a Home gives it; --output json and yaml give it as its Reef declares it.

```bash
nereus portal widget get usage/week
```

``` { .text .output title="output" }
Widget:  usage/week
Title:   Week
About:   How much of the week is used and its pace.
Sizes:   S, M, L
Reef:    usage
Drawn:   as stat
Reads:   usage/windows/weekly
```
