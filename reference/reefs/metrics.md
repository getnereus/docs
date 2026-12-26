# The metrics Reef

Every command of the metrics Reef: a source is declared, then it sends.

## Commands

- [`nereus metrics source create journeys`](../../specs/cli/reefs/metrics.html#source-create) A source has an owner and the only names it may write
- [`nereus metrics source list`](../../specs/cli/reefs/metrics.html#source-get) Each source, whose it is and what it may write
- [`nereus metrics source delete journeys`](../../specs/cli/reefs/metrics.html#source-delete) Delete ends the sending and keeps what was sent
- [`nereus metrics send journeys`](../../specs/cli/reefs/metrics.html#send) One number, sent through the Nereus API
- [`nereus metrics source get shop`](../../specs/cli/reefs/metrics.html#source-prometheus) A Prometheus signs in by itself, with a block already filled in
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

### source-prometheus

The block for prometheus.yml, with no secret in it.

```bash
nereus metrics source get shop \
  --output prometheus \
  --machine shop-prometheus \
  --role metrics-sender
```

``` { .text .output title="output" }
remote_write:
  - url: https://api.example.com/v1/metrics/sources/shop/write
    oauth2:
      grant_type: urn:ietf:params:oauth:grant-type:jwt-bearer
      client_id: machine:shop-prometheus
      client_certificate_key_file: /etc/prometheus/shop-prometheus.key
      client_certificate_key_id: 3f9a1c0d5e7b2a48
      signature_algorithm: RS256
      audience: core
      claims:
        aud:
          - core
          - https://api.example.com
        role: metrics-sender
      token_url: https://api.example.com/v1/machines/shop-prometheus/token
    write_relabel_configs:
      - source_labels: [__name__]
        regex: shop_.*
        action: keep
    metadata_config:
      send: false
    queue_config:
      max_samples_per_send: 1000
      max_shards: 1
      retry_on_http_429: true
✓ metrics/sources/shop: the remote_write block of machine shop-prometheus written
```

Prometheus signs only with RSA. The exit code is 1.

```bash
nereus metrics source get shop \
  --output prometheus \
  --machine owner-laptop \
  --role metrics-sender
```

``` { .text .output title="output" }
✗ machine owner-laptop has an Ed25519 key, and Prometheus signs only with an RSA one. Make another machine:
  nereus machine create <name> --key-type rsa
  Nothing was written.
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
