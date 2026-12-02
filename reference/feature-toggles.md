# The feature toggles

The Nereus API reads its feature toggles from the ConfigMap `nereus-features` in `nereus-system`, so a change that merges switched off is switched on in a running cluster without a deploy ([#2531](https://github.com/getnereus/nereus/issues/2531)).

## The keys

Each key is a toggle and its value is `on` or `off`. The keys today: `api-write-events`, `handover-actor-v2` and `nats-metrics`.

A missing ConfigMap, a missing key, any other value and a failed read are all off. The API logs a bad value or a failed read once.

## Switch one

The chart does not create the ConfigMap, so a `helm upgrade` never resets a switch. Create it once:

```bash
kubectl -n nereus-system create configmap nereus-features
```

Then patch the key. The API sees it within 5 seconds, the length of its cache:

```bash
kubectl -n nereus-system patch configmap nereus-features --type merge -p '{"data":{"nats-metrics":"on"}}'
```

Switch it off the same way, with `"off"`, or remove the key with `-p '{"data":{"nats-metrics":null}}'`.
