# The feature toggles

The Nereus API and the Nereids read their feature toggles from the ConfigMap `nereus-features` in `nereus-system`, so a change that merges switched off is switched on in a running cluster without a deploy ([#2531](https://github.com/getnereus/nereus/issues/2531)).

## The keys

Each key is a toggle and its value is `on` or `off`. The keys today: `environment-serves` (an Environment that serves several Projects, ADR 0041, [#3291](https://github.com/getnereus/nereus/issues/3291)), `handover-actor-v2`, `nats-metrics` and `nereid-applied-events` (a Nereid's `applied` audit event, read by nereid-sdk, [#2509](https://github.com/getnereus/nereus/issues/2509)).

`environment-serves` guards only writes: while it is off, the API refuses a create or an apply whose `spec.serves` names Projects. The CLI relays that refusal for `nereus environment create` with `--project` given more than once.

On, it also turns on the reach check (ADR 0041, [#3299](https://github.com/getnereus/nereus/issues/3299)): a deploy outside the Projects an Environment serves is refused, and so is dropping a Project its Deliveries still use. `nereus delivery list --outside-reach` lists what it would refuse.

On the kubeconfig, before sign-in, the CLI reads the same key itself.

Reads stay on: `nereus environment list` shows the `SERVES` column whatever its value.

```console
$ nereus environment create web-staging --project portal --project website
✗ spec.serves is behind the feature toggle environment-serves, which is off. An operator switches it on with:
  kubectl -n nereus-system patch configmap nereus-features --type merge -p '{"data":{"environment-serves":"on"}}'
Nothing was changed.
```

A missing ConfigMap, a missing key and any other value are all off. After a failed read the last values read hold, all off before the first one. The API logs a bad value or a failed read once.

`api-write-events` is no longer a toggle ([#3900](https://github.com/getnereus/nereus/issues/3900)): the API's audit goes on by itself and has no off ([The API's writes](audit-journal.md)). An `off` there does nothing; an `on` from an older release activates the audit.

## Switch one

The chart does not create the ConfigMap, so a `helm upgrade` never resets a switch. `nereus init` creates it, empty, on a profile whose audit Reef has its Queue; elsewhere, create it once:

```bash
kubectl -n nereus-system create configmap nereus-features
```

Then patch the key. The API sees it within 5 seconds, the length of its cache:

```bash
kubectl \
  -n nereus-system \
  patch configmap nereus-features \
  --type merge \
  -p '{"data":{"nats-metrics":"on"}}'
```

Switch it off the same way, with `"off"`, or remove the key with `-p '{"data":{"nats-metrics":null}}'`.
