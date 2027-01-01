# Connect a Prometheus

Send the series of a Prometheus of yours to the platform, with no token to copy or renew.

## Before you start

- Prometheus 3.8 or later: an older one has no `jwt-bearer` sign-in.
- The Nereus API at an address that Prometheus reaches over https, and the metrics Reef, from [Collect metrics](metrics.md).
- The authorization Reef with its default Mandate, and the Mandate of the `pronoe` Nereid in the authentication Reef: without either, no machine signs in. The profile internal-developer-platform installs both.
- A Project of yours, here `project/shop`, where you hold `create` on `metrics/samples`: a machine never gets more than its person has.

## Steps

### 1. Declare the source

Its prefix is the only one the Prometheus may write ([`nereus metrics source create`](../../specs/cli/reefs/metrics.html#source-create)):

```bash
nereus metrics source create shop --owner project/shop --prefix shop_
```

Only the series whose name starts with the prefix leave your Prometheus. The others are dropped, with no line in its log. To send those of a job under the prefix, rename them in `prometheus.yml`:

```yaml
scrape_configs:
  - job_name: shop
    metric_relabel_configs:
      - source_labels: [__name__]
        regex: (.+)
        target_label: __name__
        replacement: shop_$1
```

### 2. Make the machine

Prometheus signs in as this machine, and it signs only with an RSA key. The command prints the path of the private key, on your computer:

```bash
nereus machine create shop-prometheus --key-type rsa
```

Make one machine per source: a token holds at the node of one binding, so a machine with the role in two places may be refused in one.

### 3. Let the machine send

A role that only sends samples:

```bash
nereus authorization role create metrics-sender \
  --rule metrics:samples:create
```

Given to the machine at the source's owner:

```bash
nereus authorization binding create shop-prometheus \
  --role metrics-sender \
  --machine shop-prometheus \
  --owner project/shop
```

### 4. Print the block

The file holds the whole `remote_write`, and no secret ([`nereus metrics source get`](../../specs/cli/reefs/metrics.html#source-prometheus)):

```bash
nereus metrics source get shop \
  --output prometheus \
  --machine shop-prometheus \
  --role metrics-sender \
  > remote-write.yml
```

``` { .text .output title="output" }
✓ metrics/sources/shop: the remote_write block of machine shop-prometheus written
```

A line that starts with `!` is a warning: a role or a binding not found or not yours to read, a second binding elsewhere, or an address only your computer reaches.

### 5. Give both to Prometheus

Copy the private key to `/etc/prometheus/shop-prometheus.key` on the machine that runs Prometheus, readable by its user alone (`--key-file` in step 4 names another path). Then delete the original on your computer: whoever holds it signs in as the machine. Put the block in `prometheus.yml`, then check the file and reload Prometheus:

```bash
promtool check config /etc/prometheus/prometheus.yml
```

## Check it worked

A query returns a series with the labels `source` and `owner`, which the platform stamps. The port-forward is the one of [Collect metrics](metrics.md):

```bash
curl \
  --get \
  --data-urlencode 'query={source="shop"}' \
  http://localhost:8428/api/v1/query
```

Nothing there? Prometheus' own log says what the Nereus API answered, with the command that fixes it. While the sign-in is refused, the samples wait in Prometheus for about two hours.

## Clean up

Deleting the machine ends the sign-in; a token already given lasts ten minutes at most.

```bash
nereus authorization binding delete shop-prometheus
nereus machine delete shop-prometheus
nereus metrics source delete shop
```

## Next

- [Inside the metrics Reef](../../reference/metrics-reef.md#a-prometheus-outside-the-cluster): the limits, and what each answer means to Prometheus.
