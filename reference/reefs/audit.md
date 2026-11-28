# The audit Reef

Every command that reads where the installation's audit trail is kept and its state.

## Commands

- [`nereus audit trail list`](../../specs/cli/reefs/audit.html#trail-list) list shows who keeps the trail and how far it goes
- [`nereus audit trail get default`](../../specs/cli/reefs/audit.html#trail-get) get shows one Trail in the same columns

## Examples

### trail-list

The installation's one Trail, answered by the reference Nereid.

```bash
nereus audit trail list
```

``` { .text .output title="output" }
NAME     NEREID           READY  SEQUENCE  HEAD  HANDED OVER
default  reference-audit  True   0         -     -
```

### trail-get

The Trail default.

```bash
nereus audit trail get default
```

``` { .text .output title="output" }
NAME     NEREID           READY  SEQUENCE  HEAD  HANDED OVER
default  reference-audit  True   0         -     -
```
