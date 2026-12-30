# The installation Reef

Every command of the installation Reef: who this installation is, and the profile it runs.

## Commands

- [`nereus installation list`](../../specs/cli/reefs/installation.html#installation-list) One Installation says where its API is
- [`nereus installation get nereus-local`](../../specs/cli/reefs/installation.html#installation-get) Its id never changes, and its audit stays on
- [`nereus installation profile list`](../../specs/cli/reefs/installation.html#profile-list) The installed Profile says how far its steps went
- [`nereus installation profile get nereus`](../../specs/cli/reefs/installation.html#profile-get) One Profile says why it is not Ready

## Examples

### installation-list

The Installation, the Reef's default kind.

```bash
nereus installation list
```

``` { .text .output title="output" }
NAME          ALIAS             URL
nereus-local  Example Platform  https://nereus.example.com
```

### installation-get

Who the installation is.

```bash
nereus installation get nereus-local
```

``` { .text .output title="output" }
NAME          ALIAS             ID
nereus-local  Example Platform  3f2c0d4e-8b1a-4c2d-9e3f-0a1b2c3d4e5f
url: https://nereus.example.com
time zone: Europe/Lisbon
audit: on
```

### profile-list

What this installation runs.

```bash
nereus installation profile list
```

``` { .text .output title="output" }
NAME    PROFILE                      STEPS  STATUS
nereus  internal-developer-platform  41/41  Ready
```

### profile-get

Its Reefs, and what it leaves out.

```bash
nereus installation profile get nereus
```

``` { .text .output title="output" }
NAME    PROFILE                      STEPS  STATUS
nereus  internal-developer-platform  41/41  Ready
reefs: teams, secrets, authentication, messaging, rooms, registry
left out: victoriametrics
```

A step waits.

```bash
nereus installation profile get nereus
```

``` { .text .output title="output" }
NAME    PROFILE                      STEPS  STATUS
nereus  internal-developer-platform  30/41  Waiting
reefs: teams, secrets, authentication, messaging, rooms, registry
ready: Waiting: nereid triton: nereid triton requires the messaging reef, whose Nereid nats is Pending
```

The portal shows the installed Profile to administrators, under **Installation**: its profile, its Reefs, its gates, what it leaves out and why it is not Ready.

A second tab, **Installations**, shows who the installation is: its alias, its id, its addresses, its time zone and its audit.

Who may change it edits its alias and the address people log in at there. Another address, or a cleared one, asks for the installation's name first:

- the login line shows the new address at once; with none, it is gone until the next release;
- a machine that signs in at the old address may be refused;
- the DNS and the entrance do not change.

Who may `apply` `core/tools` turns the MCP tools on and off there too, one tool or every tool of a Reef, as `nereus mcp tool enable` and `disable` do.

The portal asks before each change and says which tools it changes. Those you may not call are counted, with no name.

The portal only reads the Profile. The steps and the names given stay with the CLI: see `nereus config installation set`.
