# The profiles

The seven built-in profiles, `audit-strict`, `core`, `internal-developer-platform`, `reference`, `reference-events`, `secrets` and `talks`, and what each installs. What a profile is: [Runtime install and profiles](../concepts/runtime-and-profiles.md).

## Choose one

[`nereus init --profile internal-developer-platform`](../specs/cli/core.html#init-profile) installs core, then the profile ([ADR 0014](../adr/0014-profiles.md), [#420](https://github.com/getnereus/nereus/issues/420)). An unknown profile is refused before anything changes:

``` { .text .output title="output" }
'minimal' is not a profile: audit-strict, core, internal-developer-platform, reference, reference-events, secrets, talks
```

[`nereus profile list`](../specs/cli/core.html#profile-list) lists the seven; `core` is the default. Profiles are built in; `profile create` is not built yet.

## core

No `--profile`, or `--profile core`, installs core alone with the tenancy Reef ([ADR 0015](../adr/0015-tenancy.md), [#646](https://github.com/getnereus/nereus/issues/646)): no other Reef, no Nereid.

## reference

`--profile reference` ([#1421](https://github.com/getnereus/nereus/issues/1421)) installs the reference Nereid of each Reef that has one, such as `reference-secrets` ([#486](https://github.com/getnereus/nereus/issues/486)), in place of the tools: the Reefs' kinds answer end to end and no tool image is pulled. `make test-contract` runs it.

The authorization Reef's, `reference-authorization`, is the gate Nereid of [ADR 0031](../adr/0031-gates-and-approvals.md) there: a held object stays `Pending` until its Approval is decided ([#2213](https://github.com/getnereus/nereus/issues/2213)).

The storage Reef, with `reference-storage`, is in this profile only: no other profile installs it ([#3600](https://github.com/getnereus/nereus/issues/3600)).

The data Reef, with `reference-data`, is in this profile only too ([#3597](https://github.com/getnereus/nereus/issues/3597)). So is the tables Reef, with `reference-tables`, whose Mandate names the database `checks` ([#3686](https://github.com/getnereus/nereus/issues/3686)).

The board Reef, with `reference-board` and its invented journeys, is in this profile only too ([#4428](https://github.com/getnereus/nereus/issues/4428)).

## audit-strict

`--profile audit-strict` ([#2570](https://github.com/getnereus/nereus/issues/2570)) installs the audit Reef's strict Nereid `nemertes`, with no Mandate, then `nats` with its Mandate `messaging-nats` (`jetstream: "true"`) and `openbao`, the secrets Reef's default.

The admin applies nemertes's Mandate, whose params name the write-once store ([nemertes](https://github.com/getnereus/nereus/tree/main/controllers/nemertes)). thetis creates the audit's Queue, and `make test-e2e-audit` runs it.

## reference-events

`--profile reference-events` ([#2491](https://github.com/getnereus/nereus/issues/2491)) installs the secrets Reef's `reference-secrets` and the messaging Reef's real Nereid `nats` with NATS and its Mandate `messaging-nats` (`jetstream: "true"`), messaging first.

thetis then creates the Topic `events-secrets` itself ([#2454](https://github.com/getnereus/nereus/issues/2454)) and euagore publishes a Secret's transitions on it. `make test-e2e-events` runs it; `reference` stays without any tool image, so `make test-contract` pulls no NATS.

## talks

`--profile talks` ([#1682](https://github.com/getnereus/nereus/issues/1682)) installs a platform for running talks at an event, from a conference down to a meetup or a workshop.

It holds the presentations Reef with `leagore` and only what it and its four screens need (the speaker's, the projector's, the staff's and the audience's).

- **Secrets, release and database:** `openbao`, `flux` and `cloudnative-pg`, which the others require.
- **Authentication:** Nereid `keycloak`, the speaker's and the staff's login.
- **Teams and authorization:** the `teams` Reef (the staff is a team) and Nereid `openfga` (the right to present is a rule).
- **The entrance and the portal:** the Gateway API CRDs, Istio and the Gateway `istio-system/ingress`, then Nereid `nereus-portal`.
- **Presentations:** Nereid `leagore` and its Database.

`make test-e2e-presentations` runs it. Credentials ([#1681](https://github.com/getnereus/nereus/issues/1681)) and events ([#1202](https://github.com/getnereus/nereus/issues/1202)) join it as they exist.

## internal-developer-platform

Each Nereid comes after the Nereids of the Reefs it requires. With this profile the instance offers sign-in, so `nereus status`, `reef` and `nereid` read through the Nereus API with your token.

- **Audit:** Nereid and Mandate `apseudes`, first, since it requires no Reef: it keeps the trail on its own volume and answers the Trail `default`, `Ready=False` until the CLI hands its journal over ([#2405](https://github.com/getnereus/nereus/issues/2405), [ADR 0033](../adr/0033-audit-reef.md)).
- **Secrets:** Nereid `openbao`, Mandate `default` and the vault `default` ([Keep a secret](../guides/reefs/secrets.md)).
- **Release:** Nereid `flux` and Mandate `flux` ([Release a chart](../guides/reefs/release.md)).
- **Database:** Nereid `cloudnative-pg`, which installs CloudNativePG through a Release, and Mandate `cloudnative-pg`.
- **Authentication:** Nereid `keycloak`, its Database `keycloak` and Mandate `keycloak` ([Turn on authentication](../guides/access/authentication.md)); Nereid `pronoe` and its Mandate `pronoe`, not the default, which serve the machine token exchange the Nereus API delegates ([#2395](https://github.com/getnereus/nereus/issues/2395)).
- **The entrance:** the Gateway API CRDs, Istio through the release Reef and the Gateway `istio-system/ingress` ([#951](https://github.com/getnereus/nereus/issues/951)).
- **Portal:** Nereid and Mandate `nereus-portal`, after the entrance ([#896](https://github.com/getnereus/nereus/issues/896)).
- **Notifications:** Nereid and Mandate `webpush`, after the portal: each Notification is pushed to its person's devices, and the contact of the VAPID key is the portal's `publicUrl` when it is https (a local k3d's is not: the Nereid is Ready with the reason `NoContact` and pushes nothing until a `contact` param is set) ([#2223](https://github.com/getnereus/nereus/issues/2223)).
- **Metrics:** Nereid and Mandate `victoriametrics` ([Collect metrics](../guides/reefs/metrics.md)).
- **Environment:** Nereid and Mandate `vcluster` ([#827](https://github.com/getnereus/nereus/issues/827)).
- **Catalog and delivery:** Nereids `catalog` and `kubernetes` ([Follow the golden path](../guides/reefs/golden-path.md)).
- **Teams and authorization:** the `teams` Reef and Nereid `openfga` ([Say who may do what](../guides/access/authorization.md)).
- **Registry:** Nereid `zot` ([Run a registry](../guides/reefs/registry.md)).
- **Messaging:** Nereid `nats` and Mandate `messaging-nats` ([Send messages](../guides/reefs/messaging.md)).
- **Build and scm:** Nereids `buildkit` and `forgejo`.
- **Usage and presentations:** Nereid `reference-usage` (the usage Reef's reference Nereid, until it has a real one) and Nereid `leagore`, so the portal shows the Usage and Presentations tabs ([#2018](https://github.com/getnereus/nereus/issues/2018)).

## The secrets Reef's key

OpenBao runs next to the Nereid `openbao`, which creates a non-exportable `rsa-4096` key and writes its public key in the Mandate's status; thetis checks it, and `init` prints its fingerprint.

The key lives on the volume `openbao-data` and OpenBao unseals itself, so a restarted Pod keeps it; only a lost volume makes a new key. The token and the unseal key are generated once, in Secrets, and never printed.

## The addresses on k3d

On k3d, `init` reads the ingress port from k3d and passes it as the chart's `ingress.address` ([#1079](https://github.com/getnereus/nereus/issues/1079)). A new portal Mandate gets `publicUrl=http://localhost:<port>`, and the keycloak Mandate `http://auth.localhost:<port>` ([#1933](https://github.com/getnereus/nereus/issues/1933)).

On another cluster `init` passes none, and the Mandates get no `publicUrl`; an existing Mandate is kept as it is. Set the portal's with `--param publicUrl=https://portal.example.com` on [`nereus mandate apply nereus-portal`](../specs/cli/core.html#mandate-apply).

A host no route names answers 404 from Envoy, and the portal answers on `localhost`:

```bash
curl \
  --include \
  --header "Host: no-route.example.com" \
  http://localhost:8080/
```

``` { .text .output title="output" }
HTTP/1.1 404 Not Found
server: istio-envoy
content-length: 0
```

## buildkit and forgejo

The profile's Mandate `buildkit` says `runtimeClass: gvisor`: every Build runs in the sandbox, a team's too ([#3978](https://github.com/getnereus/nereus/issues/3978)). A k3d cluster `init` creates has gVisor and its RuntimeClass.

On a cluster with none, `buildkit` is not Ready, with the reason `RuntimeClassMissing`, and neither is the profile. Install gVisor, or give up the sandbox: then only the operators' Builds run. Before the first install, use the values:

```yaml
installation:
  profile:
    name: internal-developer-platform
    nereids:
      params:
        buildkit:
          runtimeClass: ""
```

Once installed, change the Mandate, since thetis never changes one that exists ([#3976](https://github.com/getnereus/nereus/issues/3976)). Give every param it has: `apply` replaces them all.

```console
$ nereus mandate apply buildkit --reef build --nereid buildkit --param runtimeClass=
core/mandates/buildkit configured (reef: build, nereid: buildkit, default)
```

`forgejo` mirrors a repository through the scm Reef's default Mandate `forgejo` ([Mirror a repository](../guides/reefs/scm-mirror.md)). Forgejo copies from github.com alone until `nereus nereid apply forgejo --set MIRROR_ALLOWED_DOMAINS=git.example.com` names other hosts.

## Change what a profile installs

An installation leaves Nereids out, adds some, fixes an image or changes a Mandate's params in the values of the chart `nereus` ([#3361](https://github.com/getnereus/nereus/issues/3361)), under `installation.profile`:

```yaml
installation:
  profile:
    name: internal-developer-platform
    nereids:
      # Left out, each with its reason.
      exclude:
        - name: buildkit
          reason: the builds run elsewhere

      # Not in the profile; with no image, it follows the release's registry and tag.
      add:
        - reef: edge
          nereid: cloudflare
          mandates:
            - name: cloudflare
              default: true
              params: # never a secret, only the name of one
                tunnel: nereus
                credentialsSecret: edge/cloudflare-tunnel

      # An image fixed for a security fix or an incident, with its reason.
      images:
        keycloak:
          tag: "0.1.83"
          reason: security fix

      # Params of the profile's Mandates, by Mandate, over the profile's own; never a secret.
      params:
        buildkit:
          nodePool: builds
```

[`nereus init --values values.yaml`](../specs/cli/core.html#init-values) and `helm upgrade --install nereus <chart> --values values.yaml` take the same file. The chart renders the final list into the `Profile`, and thetis installs it and deletes a Nereid left out.

Give the file on every `init`: one without it installs the whole profile again.

A profile marks the Nereids nobody may leave out, and the chart refuses them:

``` { .text .output title="output" }
✗ values.yaml: openfga cannot be left out: the profile internal-developer-platform requires it
```

`init` also refuses, before anything changes, to leave out a Nereid another one requires:

``` { .text .output title="output" }
✗ values.yaml: keycloak requires the secrets reef, whose Nereid openbao is left out: leave keycloak out too
```

With `helm`, the release goes in and the `Profile`'s condition `Ready` says it, with the reason `ExcludeRefused`; nothing is deleted.

A Nereid taken out of `add` later stays installed: delete it with `nereus nereid delete`. Where Flux holds the release `nereus`, `init` refuses `--values`: write them in the `HelmRelease`'s `spec.values`.

`params` holds for a Mandate thetis creates: one already there keeps its own. The chart refuses a Mandate the profile does not have.

It also refuses a param another value gives: `metrics.scrapeInterval` for `scrapeInterval` of `victoriametrics`, `audit.queueMaxBytes` for `storeSize` of `messaging-nats`.

A profile also goes on a cluster that has core alone: run `nereus init --profile internal-developer-platform` again.

## Read what the last pass did

The `Profile` holds one line per step ([#3275](https://github.com/getnereus/nereus/issues/3275)):

```bash
kubectl get profiles.installation.getnereus.dev nereus \
  --output \
    jsonpath='{range .status.steps[*]}{.name}  {.message}{"\n"}{end}'
```

A line says what the last pass that ran the step did, so it keeps saying `created` until thetis runs that step again.

thetis runs the steps when something changed, while its last pass did not settle (a step waits, an image is missing), and every 30 minutes.

A second `nereus init` waits until the Profile is `Ready` for the spec it holds, not for a pass under way: right after it, some lines may say `unchanged` and others still `created`.

## Describe a profile

[`nereus profile describe internal-developer-platform`](../specs/cli/core.html#profile-describe) shows its ingress and each Nereid with its Reef, Mandate and who requires it, in order.

The order comes from each Nereid's image label `core.getnereus.dev/requires` ([#1368](https://github.com/getnereus/nereus/issues/1368)). With no registry answering, `describe` prints the order from the offline list `cli/src/nereus/requires.yaml`, and its last line says so.

## The proof

`make test-e2e-idp` proves the profile ([#1261](https://github.com/getnereus/nereus/issues/1261)): on a throwaway k3d cluster, every Nereid `Ready`, the portal answering, an app built by `buildkit` and deployed answering, and nothing left behind. It runs only on the owner's word ([#1420](https://github.com/getnereus/nereus/issues/1420)).
