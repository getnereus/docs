# The audit Reef

Every command that reads where the installation's audit trail is kept, and asks for a period of it to be held or exported.

## Commands

- [`nereus audit trail list`](../../specs/cli/reefs/audit.html#trail-list) list shows who keeps the trail and how far it goes
- [`nereus audit trail get default`](../../specs/cli/reefs/audit.html#trail-get) get shows one Trail in the same columns
- [`nereus audit hold create case-0001`](../../specs/cli/reefs/audit.html#hold-create) create asks for a period to be kept, with no file to write
- [`nereus audit hold apply`](../../specs/cli/reefs/audit.html#hold-apply) apply asks for a period to be kept beyond the retention
- [`nereus audit hold list`](../../specs/cli/reefs/audit.html#hold-list) list shows each period and whether its Nereid keeps it
- [`nereus audit hold get case-0001`](../../specs/cli/reefs/audit.html#hold-get) get shows one Hold, why it is kept and what its Nereid says
- [`nereus audit hold delete case-0001`](../../specs/cli/reefs/audit.html#hold-delete) delete ends the Hold, never a line of the trail
- [`nereus audit export create q1-2026`](../../specs/cli/reefs/audit.html#export-create) create asks for a period packaged for an auditor, with no file to write
- [`nereus audit export apply`](../../specs/cli/reefs/audit.html#export-apply) apply asks for a period packaged for an auditor
- [`nereus audit export sample`](../../specs/cli/reefs/audit.html#export-sample) sample writes the file apply takes
- [`nereus audit export list`](../../specs/cli/reefs/audit.html#export-list) list shows each period and whether its package exists
- [`nereus audit export get q1-2026`](../../specs/cli/reefs/audit.html#export-get) get shows one Export and its package
- [`nereus audit export download q1-2026`](../../specs/cli/reefs/audit.html#export-download) download writes the package to a folder for the auditor
- [`nereus audit export delete q1-2026`](../../specs/cli/reefs/audit.html#export-delete) delete ends the request, never a line of the trail

## Examples

### trail-list

The installation's one Trail, answered by the reference Nereid.

```bash
nereus audit trail list
```

``` { .text .output title="output" }
NAME     NEREID           READY  SEQUENCE  HEAD  HANDED OVER  STORE
default  reference-audit  True   0         -     -            -
```

### trail-get

The Trail default.

```bash
nereus audit trail get default
```

``` { .text .output title="output" }
NAME     NEREID           READY  SEQUENCE  HEAD  HANDED OVER  STORE
default  reference-audit  True   0         -     -            -
```

The portal shows the Trail under **Security**, in **Audit**, and only reads it: how many entries it has, its last hash and what waits to be stored.

The last comparison with the cluster is there too, when its Nereid makes one. The entries stay with `nereus audit list`.

### hold-create

```bash
nereus audit hold create case-0001 \
  --from 2026-01-01 \
  --to 2026-03-31 \
  --reason "case 0001, kept until it closes"
```

``` { .text .output title="output" }
✓ audit/holds/case-0001 created: from 2026-01-01 to 2026-03-31
```

### hold-apply

hold.yaml: a Hold of audit.getnereus.dev/v1alpha1, case-0001, from 2026-01-01 to 2026-03-31, with its reason.

```bash
nereus audit hold apply \
  --from-file hold.yaml
```

``` { .text .output title="output" }
✓ audit/holds/case-0001 created
```

### hold-list

nemertes, with no destination in its Mandate's params.

```bash
nereus audit hold list
```

``` { .text .output title="output" }
NAME       FROM        TO          READY  REASON
case-0001  2026-01-01  2026-03-31  False  NoDestination
```

The portal lists the Holds and the Exports beside the Trail. An opened one says its period, why it was asked and why it is not Ready, with **Delete** for who may. An Export's package is downloaded with the CLI.

The **+** creates one from its period and its reason. **Edit** changes them, and asks for the name first when a day of the period changes.

### hold-get

The Hold case-0001.

```bash
nereus audit hold get case-0001
```

``` { .text .output title="output" }
Name:     case-0001
Path:     audit/holds/case-0001
From:     2026-01-01
To:       2026-03-31
Why:      case 0001, kept until it closes
Ready:    False (NoDestination)
Message:  nemertes keeps nothing: its Mandate's params name no destination; name one with 'nereus mandate apply <name> --reef audit --nereid nemertes --default --param destination=<scheme>://<where>'
```

### hold-delete

The case closed.

```bash
nereus audit hold delete case-0001
```

``` { .text .output title="output" }
✓ audit/holds/case-0001 deleted
```

### export-create

```bash
nereus audit export create q1-2026 \
  --from 2026-01-01 \
  --to 2026-03-31 \
  --reason "external audit of 2026 Q1"
```

``` { .text .output title="output" }
✓ audit/exports/q1-2026 created: from 2026-01-01 to 2026-03-31
```

### export-apply

export.yaml: an Export of audit.getnereus.dev/v1alpha1, q1-2026, from 2026-01-01 to 2026-03-31, with its reason.

```bash
nereus audit export apply \
  --from-file export.yaml
```

``` { .text .output title="output" }
✓ audit/exports/q1-2026 created
```

### export-sample

the Reef's sample, with the real group, ready to edit.

```bash
nereus audit export sample
```

``` { .text .output title="output" }
apiVersion: audit.getnereus.dev/v1alpha1
kind: Export
metadata:
  name: q1-2026
spec:
  from: '2026-01-01'
  to: '2026-03-31'
  reason: external audit of 2026 Q1
```

### export-list

nemertes, with no destination in its Mandate's params.

```bash
nereus audit export list
```

``` { .text .output title="output" }
NAME     FROM        TO          READY  REASON
q1-2026  2026-01-01  2026-03-31  False  NoDestination
```

### export-get

The Export q1-2026.

```bash
nereus audit export get q1-2026
```

``` { .text .output title="output" }
Name:     q1-2026
Path:     audit/exports/q1-2026
From:     2026-01-01
To:       2026-03-31
Ready:    False (NoDestination)
Message:  nemertes keeps nothing: its Mandate's params name no destination; name one with 'nereus mandate apply <name> --reef audit --nereid nemertes --default --param destination=<scheme>://<where>'
Address:  -
Digest:   -
```

### export-download

The Export q1-2026, packaged by apseudes.

```bash
nereus audit export download q1-2026
```

``` { .text .output title="output" }
✓ audit/exports/q1-2026 written to ./q1-2026: 1639 entries from 2026-01-01 to 2026-03-31
✓ The digest matches the Export's status: sha256:203e8994a1c0…
✓ The chain holds from entry 412 to entry 2050

Next steps:

  nereus audit verify --from-folder ./q1-2026
  less ./q1-2026/entries.csv
```

### export-delete

The auditor has it.

```bash
nereus audit export delete q1-2026
```

``` { .text .output title="output" }
✓ audit/exports/q1-2026 deleted
```
