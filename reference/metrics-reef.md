# Inside the metrics Reef

What the Nereid `victoriametrics` of the metrics Reef installs to keep the platform's metrics in [VictoriaMetrics](https://docs.victoriametrics.com/) (Apache-2.0) ([#742](https://github.com/getnereus/nereus/issues/742)). The queries are in [Collect metrics](../guides/reefs/metrics.md).

## The operator

The Nereid asks the release Reef for the [VictoriaMetrics operator](https://docs.victoriametrics.com/operator/) (chart `victoria-metrics-operator` 0.68.1, operator v0.75.0, pinned by digest), released by the flux Mandate into the namespace `metrics-system`.

The operator turns a few Kubernetes kinds into running VictoriaMetrics components, as CloudNativePG turns a `Cluster` into PostgreSQL.

## VMSingle

One VictoriaMetrics server, `vmsingle-nereus` in `nereus-system`: it stores the samples on a 2Gi volume for 14 days and answers the Prometheus query API on port 8428. It also serves vmui, the web UI, at `/vmui`.

## VMAgent

The scraper, `vmagent-nereus`, reads the targets the Nereid's scrape objects name and writes the samples to the VMSingle with the Prometheus remote write protocol.

It reads only the scrape objects labelled with the Nereid's name, so another tool's objects never change what it collects.

It scrapes every 30s by default. The chart's `metrics.scrapeInterval` sets it: thetis writes it into the Mandate `victoriametrics` as the param `scrapeInterval` ([#2199](https://github.com/getnereus/nereus/issues/2199)).

The value is whole seconds from 10s to 60s, one value across the Nereid's Mandates. Any other value is refused by `nereus nereid apply`; the Nereid writes nothing and reports `InvalidScrapeInterval`.

The admission policy pins the VMAgent at the interval read at `nereus nereid apply`: after changing the param, apply the Nereid again.

## What it scrapes

The VMPodScrape `nereids` selects every pod labelled `core.getnereus.dev/metrics: "true"` in `nereus-system`, on its port `http` and path `/metrics`. Each Nereid built on nereid-sdk carries that label ([#741](https://github.com/getnereus/nereus/issues/741)), so no Nereid is ever named.

A pod also labelled `core.getnereus.dev/metrics-port` is scraped on its port `metrics` instead, since its command port lets in only the Nereus API: apseudes, doris and leagore ([#2444](https://github.com/getnereus/nereus/issues/2444)), or since its metrics are private: reference-usage ([#3757](https://github.com/getnereus/nereus/issues/3757)).

The label `nereid` of each series comes from the pod's `app.kubernetes.io/name`, never from what the pod serves, so no pod can pose as a Nereid.

The VMNodeScrape `kubelet-cadvisor` reads each node's kubelet at `/metrics/cadvisor`: CPU and memory per container. A target that fails shows as down, and nothing else stops.

The VMServiceScrape `kubernetes-apiserver` reads the Kubernetes API server's `/metrics` through the Service `kubernetes` in `default` ([#2417](https://github.com/getnereus/nereus/issues/2417)) and keeps only `apiserver_resource_objects` (Kubernetes 1.34 on) and `apiserver_storage_objects` (before it).

They count the objects of each kind, which a Nereid's screen in the portal shows.

The VMPodScrape `ingress` reads the entrance's Istio gateway ([#2379](https://github.com/getnereus/nereus/issues/2379)): the pods `istio=gateway` of `istio-system`, on Envoy's port `http-envoy-prom` (15090) at `/stats/prometheus`, keeping only `istio_requests_total` and `istio_request_duration_milliseconds_bucket`.

Every request that enters the instance goes through the gateway, so these series count a Workload's requests, errors and latency by the Service its route points to, with no mesh.

The VMPodScrape `kube-state-metrics` reads [kube-state-metrics](https://github.com/kubernetes/kube-state-metrics) ([#2177](https://github.com/getnereus/nereus/issues/2177)), which the Nereid also asks the release Reef for: chart 9.1.0, v2.20.0 pinned by digest, in `metrics-system`. The Nereid does not wait for it: it logs a Release not Ready.

It reads only pods, Deployments, ResourceQuotas and VerticalPodAutoscalers, through a Role in each namespace it reads, and no Secret. It exposes only the series the portal reads.

An Environment's health in the portal ([#2306](https://github.com/getnereus/nereus/issues/2306)): the nodes that answer, the pods pending, and the CPU and memory requested, of the namespace's ResourceQuota, else of the nodes' capacity.

It is under pressure when a pod is pending, a node does not answer or a meter passes 70%.

It reads `nereus-system` and each namespace a Ready Environment lists in `status.kubernetes.namespaces` ([#2305](https://github.com/getnereus/nereus/issues/2305)), but only one a Nereid made for a tenant ([#2348](https://github.com/getnereus/nereus/issues/2348)).

That is a Target's namespace, which the Nereid `flux` makes before its HelmRelease with the label `release.getnereus.dev/target`, or an Environment's `env-*`. A platform namespace such as `builds` never carries the label.

Kubernetes' own and the platform's namespaces are also refused by name, at the Nereid and at admission.

Only the Nereid serving the release Reef, or a cluster admin, may set, change or remove that label. A Target's namespace made before #2348, by Helm, has no label: a cluster admin adopts it once.

```bash
kubectl label namespace shop release.getnereus.dev/target=shop
```

Its one ClusterRole lists and watches the CustomResourceDefinitions, cluster-scoped: its Custom Resource State needs them to find the VPA's kind.

The Nereid also releases the [Vertical Pod Autoscaler](https://github.com/kubernetes/autoscaler/tree/master/vertical-pod-autoscaler)'s recommender ([#2205](https://github.com/getnereus/nereus/issues/2205)): chart 0.17.0, VPA 1.8.1 pinned by digest, in `metrics-system`, with no updater and no webhook.

It writes one VerticalPodAutoscaler per Nereid Deployment, `updateMode: "Off"`: a CPU and a memory request are recommended, never applied. The recommender has a Role in `nereus-system` and no ClusterRole.

The recommender keeps the history in the VPA's checkpoints in `nereus-system`: a recommendation takes about 24 h after it starts and survives its restarts.

Its series keep their own `namespace` and `pod` (`honorLabels: true`): those of the pods they describe.

## Usage readings

Each usage window's reading is two series, published by `reference-usage` ([#3757](https://github.com/getnereus/nereus/issues/3757)):

```text
$ kubectl exec deployment/reference-usage --namespace nereus-system -- python -c "import urllib.request; print(urllib.request.urlopen('http://127.0.0.1:9090/metrics').read().decode())" | grep '^nereus_usage'
nereus_usage_window_used_ratio{account="5be07c1a",user="850f4383",window="weekly"} 0.34
nereus_usage_window_reset_timestamp_seconds{account="5be07c1a",user="850f4383",window="weekly"} 1.798344e+09
```

Only the VMAgent reaches that port: the NetworkPolicy `reference-usage` lets in the Nereus API on port 8080, the portal on the screen's port 8086 and the VMAgent on 9090. A cluster admin reads it as above.

Whoever queries the metrics Reef's VMSingle sees every person's series, under their random ids.

The history of the last 14 days, as a query:

```text
nereus_usage_window_used_ratio{window="weekly"}
```

| Label | What it holds |
|---|---|
| `window` | `weekly`, the only name published |
| `user` | a random id, the same on each window of a person, kept in `status.seriesUser`: a name or an e-mail never leads to it |
| `account` | a random id of the person's account, kept in `status.seriesAccount`, never made from the account's key; `none` for a reading with no account |

A person has at most 5 accounts published, the ones read last.

A window that is deleted, reset since its reading, of no person or with an account that is no key has no series from the next pass (5s).

A deleted window's samples already collected stay in the VMSingle for up to 14 days, under the old ids.

A person who deletes every window of theirs gets new `user` and `account` ids with the next report.

## The contract

The Mandate `victoriametrics` publishes `status.query.url`, the in-cluster address of the query API, `status.query.scrapeInterval` (`30s`), `status.query.queueRateWindow` (`6h`, [#2620](https://github.com/getnereus/nereus/issues/2620)) and its Ready condition, which `nereus mandate get victoriametrics` shows.

It names no backend: another Nereid of the metrics Reef would publish the same fields.

The Nereus API keeps the status signals one scrape interval and steps the detail's 5m and 1h ranges by it.

## The audit Queue's alerts

vmalert, beside VictoriaMetrics, records when the audit Queue fills at its recent rate and alerts at 48 h, 12 h and 4 h ([#2620](https://github.com/getnereus/nereus/issues/2620)).

`nereus status` prints it after the table, and a firing 12 h or 4 h alert turns `messaging/nats` Degraded (`AuditQueueFilling`):

```bash
nereus status
```

```text
Queues
  messaging/queues/audit  81% full, full in 1d 23h (at the last 6h's rate): AuditQueueFull48h firing
```

While the write-once store is down, nemertes spills the Queue to its volume and the Queue stays near empty. The time to full is then the spill's, and the line says so:

```text
  messaging/queues/audit  1% full, full in 3h 40m (the spill on nemertes's volume, at the last 6h's rate): AuditQueueFull4h firing
```

The Mandate's param `queueRateWindow` sets the rate's window (`6h`, `5m` to `24h`). Its param `alertTo` names who is told: `user/<name>`, or every Member of `team/<name>`.

The VMAlertmanager calls the Nereus API's `POST /v1/metrics/alerts` with the token of the Secret `victoriametrics-alert-token`. The API writes one Notification per person, delivered by Web Push.

The 48 h and 12 h alerts are a `note`, the 4 h one an `ask`, and its resolution a `done`. The text says the Queue's fill and time to full as the API reads them, never the alert's labels.

`nereus status` says who each alert tells, or `no one told` with the fix.

Alertmanager's config sits in the pinned spec of the VMAlertmanager, never in a Secret.

## Samples from outside the cluster

A script, a pipeline or an agent sends its own metrics with `nereus metrics send`, as a declared source ([#3758](https://github.com/getnereus/nereus/issues/3758), [ADR 0025](../adr/0025-metrics-intake.md)). The commands are in [The metrics Reef](reefs/metrics.md).

- **The source:** a `MetricSource` has an owner, an Organization or a Project, and a prefix. Every metric it sends starts with the prefix, and no two sources' prefixes overlap.
- **The right:** `create` on `metrics/samples` at the source's owner, apart from the rights on the source.
- **The path:** `POST /v1/metrics/sources/<name>` on the Nereus API, as `application/vnd.nereus.metrics.v1+jsonl`, one sample per line. The API checks each sample and hands the good ones to the Nereid, which writes them to the VMSingle.
- **The credential:** the API calls the Nereid with a ServiceAccount token for the audience `nereus-metrics` alone, which the Nereid checks with a TokenReview.
- **The stamped labels:** `source`, and `owner` as `project/<id>`. A sample that brings either, `nereid`, a label under `getnereus.dev/` or a name starting with `__` is refused.
- **`job`, `instance` and `namespace`** are accepted as they come ([#3808](https://github.com/getnereus/nereus/issues/3808)). The platform's queries select metric names that no source may write.
- **Reserved prefixes:** no source takes one of the platform's or its tools', such as `nereus_`, `kube_`, `container_` or `workqueue_`. A source declared with `workqueue_` before it was reserved keeps sending, but `apply` refuses it: delete it and declare one with another prefix.
- **The time:** no older than 7 days and at most 5 minutes ahead. The same series and time sent twice is one sample, so a retry is safe.

| Limit | Value |
|---|---|
| Request | 1 MiB, 1000 samples |
| Line | 64 KiB |
| Requests of a source | 60 per minute |
| Series of a source | 1000 over the 14 days kept |
| Labels of a sample | 20 |

A refused sample is named by its line, with the reason, and the others are kept. The audit records who sent, the source and the counts, never a sample.

## A Prometheus outside the cluster

A Prometheus, 3.8 or later, sends its series to a source with its own `remote_write`, at `POST /v1/metrics/sources/<name>/write` ([#3809](https://github.com/getnereus/nereus/issues/3809)). [Connect a Prometheus](../guides/reefs/prometheus.md) has the steps. The CLI prints the block:

```bash
nereus metrics source get shop \
  --output prometheus \
  --machine shop-prometheus \
  --role metrics-sender \
  > remote-write.yml
```

Its `oauth2` signs in by itself, as a machine with an RSA key ([#3811](https://github.com/getnereus/nereus/issues/3811)). `max_samples_per_send` is needed: Prometheus sends 2000 by default, and the limit is 1000.

It asks `POST /v1/machines/<name>/token`, with the form of [RFC 7523](https://www.rfc-editor.org/rfc/rfc7523), 10 seconds before each token ends. The role is the assertion's signed claim `role`; a form field `role` is not read.

| Token answer | `error` | When |
|---|---|---|
| 200 | none | `access_token`, `token_type` and `expires_in` |
| 400 | `invalid_grant` | The assertion does not verify, was used, names an address that is not the instance's, or has no claim `role` |
| 400 | `unauthorized_client` | No binding gives the machine the role, or its User lost a right of it |
| 400, 413 | `invalid_request`, `unsupported_grant_type` | The form is out of shape, past 64 KiB, or its assertion past 8192 characters |
| 503 | `temporarily_unavailable` | It may pass by itself, as in the 30 seconds after the exchange starts |

On any of these refusals Prometheus asks again, and its samples wait in its write-ahead log, for about two hours.

The right, the prefix, the labels, the time and the limits are those above; both paths share the 60 requests a minute. The 1 MiB holds for the compressed body and for the size it declares.

A batch that passes 1 MiB once decompressed is answered 413, and Prometheus drops it: with many long labels, lower `max_samples_per_send`.

A refused sample shows in Prometheus' own log:

```text
server returned HTTP status 400 Bad Request: 1 of 40 samples refused: up is not a name shop may write: its names start with shop_
```

| Answer | When | What Prometheus does |
|---|---|---|
| 204 | Every sample kept, or only metadata or stale markers | goes on |
| 400 | Some samples refused, the others kept; or a body that is no remote write 1.0, nothing kept | logs it, drops the batch |
| 401 | The token is invalid or expired | logs it, drops the batch |
| 413 | Past the size, the samples or the series of a request | logs it, drops the batch |
| 415 | Another version, as 2.0, or another encoding; the `Accept` header names 1.0 | logs it, drops the batch |
| 429 | Past the rate, with `Retry-After` | waits, with `retry_on_http_429` |
| 503 | The token cannot be checked now, or the Nereid did not confirm | sends the batch again |

- **A stale marker**, which Prometheus sends when a series ends, is not written; the audit counts it apart. Any other NaN and the infinities are refused.
- **A classic histogram** arrives as its `_bucket`, `_sum` and `_count` series and is kept. A native histogram is refused, and an exemplar is left out.

## Who reaches it

The query API has no credentials yet. A NetworkPolicy, applied by `nereus nereid apply`, lets only the VMAgent, vmalert, the Nereus API and the Nereid itself reach port 8428.

Another lets only the Nereus API and the VMAgent reach the Nereid's own port, where the API hands over the samples of the next section.

Three more policies let only vmalert reach Alertmanager and nothing reach vmalert or the VMAgent. A port-forward is not subject to them.

Deleting series takes a random key nobody is given (`-deleteAuthKey`, from the Secret `victoriametrics-delete-key`). An admission policy holds every object the Nereid writes to its name and its whole spec.

## The proof

`make test-e2e-metrics` installs the Reef on a throwaway cluster and runs the three queries of [Collect metrics](../guides/reefs/metrics.md), expecting one series per Nereid.

It also sends a sample with `nereus metrics send`, and reads it back with a query. A real Prometheus outside the cluster signs in with the printed block and sends one series, read back again after its first token ended.
