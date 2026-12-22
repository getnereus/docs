# The metrics Reef

Every command of the metrics Reef: a source is declared, then it sends.

## Commands

- [`nereus metrics source create journeys`](../../specs/cli/reefs/metrics.html#source-create) A source has an owner and the only names it may write
- [`nereus metrics source list`](../../specs/cli/reefs/metrics.html#source-get) Each source, whose it is and what it may write
- [`nereus metrics source delete journeys`](../../specs/cli/reefs/metrics.html#source-delete) Delete ends the sending and keeps what was sent
- [`nereus metrics send journeys`](../../specs/cli/reefs/metrics.html#send) One number, sent through the Nereus API
- [`nereus metrics send journeys`](../../specs/cli/reefs/metrics.html#send-file) [planned #1565] A file, a heartbeat and OpenTelemetry come next

## Examples

### source-create

Every metric it sends starts with journeys_.

```bash
nereus metrics source create journeys \
  --owner project/nereus \
  --prefix journeys_
```

``` { .text .output title="output" }
✓ metrics/sources/journeys created

Next steps:

  nereus metrics send journeys --name journeys_<name> --value <number>
```

A prefix is one source's alone.

```bash
nereus metrics source create decisions \
  --owner project/nereus \
  --prefix journeys_decisions_
```

``` { .text .output title="output" }
✗ metrics/sources/decisions: the prefix journeys_decisions_ overlaps journeys_, of the source journeys. Choose another with --prefix. Nothing was changed.
```

### source-get

```bash
nereus metrics source list
```

``` { .text .output title="output" }
SOURCE    OWNER                PREFIX
journeys  project/acme/nereus  journeys_
```

### source-delete

```bash
nereus metrics source delete journeys \
  --dry-run
```

``` { .text .output title="output" }
metrics/sources/journeys would be deleted; the samples it sent stay until they expire.
Nothing changed (--dry-run).
```

### send

The time is now, stamped by the CLI.

```bash
nereus metrics send journeys \
  --name journeys_decisions_open \
  --value 3 \
  --label journey=continuous-deploy
```

``` { .text .output title="output" }
✓ metrics/sources/journeys: 1 sample accepted
```

A name outside the source's prefix. The exit code is 1.

```bash
nereus metrics send journeys \
  --name nereid_requests_total \
  --value 1
```

``` { .text .output title="output" }
✗ nereid_requests_total is not a name journeys may write: its names start with journeys_. Nothing was sent.
```

### send-file

A batch, one JSON object per line.

```bash
nereus metrics send journeys \
  --from-file samples.jsonl
```

``` { .text .output title="output" }
✓ metrics/sources/journeys: 120 samples accepted
```
