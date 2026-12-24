# The environment Reef

Every command of the environment Reef: an environment per agent, made by a Nereid, gone at its expiry.

## Commands

- [`nereus reef apply environment`](../../specs/cli/reefs/environment.html#setup) The environment Reef, the vcluster Nereid and its default Mandate
- [`nereus environment create a`](../../specs/cli/reefs/environment.html#create) An environment of its own, for an hour
- [`nereus mandate create heavy`](../../specs/cli/reefs/environment.html#size) A bigger environment, for Nereus itself
- [`nereus environment list`](../../specs/cli/reefs/environment.html#list) Two agents, two environments, and the time each one has left
- [`nereus environment create web-staging`](../../specs/cli/reefs/environment.html#serves) One environment, shared by a few Projects
- [`nereus environment events`](../../specs/cli/reefs/environment.html#events) What happened to the environments in the last minutes, one line each
- [`nereus environment credentials a > a.kubeconfig`](../../specs/cli/reefs/environment.html#credentials) Its kubeconfig, served by the Nereus API
- [`nereus environment delete a`](../../specs/cli/reefs/environment.html#delete) Deleting it removes the vcluster, then its namespace
- [`nereus environment create c`](../../specs/cli/reefs/environment.html#expires) At its expiry, its Nereid removes it by itself
- [`nereus environment create nereus`](../../specs/cli/reefs/environment.html#nereus) The kept cluster is the environment nereus, made through its own Mandate

## Examples

### setup

The vcluster Nereid requires the release Reef: it asks it for the vcluster chart.

```bash
nereus reef apply environment
```

``` { .text .output title="output" }
✓ core/reefs/environment 0.1.0 created (environment.getnereus.dev/v1alpha1: environments)

Next steps:

  nereus environment --help
  nereus nereid apply <nereid> --reef environment
```

### create

Who it is for, and for how long.

```bash
nereus environment create a \
  --project nereus \
  --expires 1h
```

``` { .text .output title="output" }
✓ environment/environments/a created (mandate: vcluster, nereid: vcluster)

Next steps:

  nereus environment get a --watch
```

### size

A Mandate whose Environments are of size platform.

```bash
nereus mandate create heavy \
  --reef environment \
  --nereid vcluster \
  --param size=platform
```

``` { .text .output title="output" }
✓ core/mandates/heavy created (reef: environment, nereid: vcluster)

Next steps:

  nereus mandate list
```

### list

Its Nereid, its state, and when it goes.

```bash
nereus environment list
```

``` { .text .output title="output" }
ENVIRONMENT  ORGANIZATION  PROJECT  SERVES  NEREID    STATUS  SIZE   EXPIRES
a            getnereus     nereus   nereus  vcluster  Ready   small  58m
b            getnereus     nereus   nereus  vcluster  Ready   small  58m
```

### serves

Two Projects: their nearest common node owns it (toggle environment-serves).

```bash
nereus environment create web-staging \
  --project portal \
  --project website
```

``` { .text .output title="output" }
✓ environment/environments/web-staging created (mandate: vcluster, nereid: vcluster)
  ✓ portal's team may deploy here (binding web-staging-prj-4k2m9x7q1b-deployer-1a2b3c4d5e)
  ✗ website's team may not deploy here yet: the team website does not exist

Next steps:

  nereus teams create website --owner project/acme/website
  nereus environment get web-staging --output yaml > web-staging.yaml
  nereus environment apply --from-file web-staging.yaml
  nereus environment get web-staging --watch
```

Why a served Project's team may not deploy yet, as the API says it in `cause`, the first that applies. The list may grow: show the `reason` of a cause you do not know.

| Cause | Why | What to do |
|---|---|---|
| `ProjectMissing` | The Project does not exist | Create it, or stop serving it, then apply again |
| `TeamMissing` | The Project has no team of its name, `missingTeam` | Create the team, then apply again |
| `RoleChanged` | The role `environment-deployer` is not the built-in one | Restore the role, then apply again |
| `BindingTaken` | A person made or changed the binding of that name | What `then` says |
| `NotWritten` | No apply has written the binding yet (read) | Apply again |
| `WriteFailed` | The binding could not be written (apply) | Apply again |

### events

```bash
nereus environment events \
  --since 10m
```

``` { .text .output title="output" }
TIME      ENVIRONMENT      EVENT      DETAIL
10:03:08  e2e-idp-ploto    requested  by project/example/ploto
10:05:46  e2e-idp-ploto    ready      in 2m38s
10:06:10  e2e-helm-oxossi  deleting   after 8m40s
```

### credentials

```bash
kubectl get namespaces \
  --kubeconfig a.kubeconfig
```

``` { .text .output title="output" }
NAME              STATUS   AGE
default           Active   42s
kube-node-lease   Active   42s
kube-public       Active   42s
kube-system       Active   42s
```

### delete

Waits until its Nereid removed what it made.

```bash
nereus environment delete a
```

``` { .text .output title="output" }
2026-10-30T19:40:35Z  … release    Deleting release/releases/env-a: Flux uninstalls the vcluster chart.
2026-10-30T19:40:36Z  · namespace  Deleting the namespace env-vcluster-a.
2026-10-30T19:40:56Z  ✓ release    release/releases/env-a deleted.
2026-10-30T19:40:56Z  … namespace  Deleting the namespace env-vcluster-a.
✓ environment/environments/a deleted

Next steps:

  nereus environment list
```

### expires

An environment for one minute.

```bash
nereus environment create c \
  --project nereus \
  --expires 1m
```

``` { .text .output title="output" }
✓ environment/environments/c created (mandate: vcluster, nereid: vcluster)

Next steps:

  nereus environment get c --watch
```

### nereus

The CLI's first setup registers the kept k3d cluster; vcluster stays the default.

```bash
nereus environment create nereus \
  --project nereus \
  --mandate local
```

``` { .text .output title="output" }
✓ environment/environments/nereus created (mandate: local, nereid: k3d)

Next steps:

  nereus environment get nereus --watch
```
