# The settings file

The file `~/.config/nereus/init.yaml` holds the settings of [`nereus init`](../specs/cli/core.html#init): written once with `--generate-file`, read by every plain `nereus init`.

A setting comes from its flag, else from the file, else from its default, in that order. An unknown key is an error.

## The file

Two YAML documents, written by `nereus init --generate-file`: an `InitConfig`, how to build the platform from this machine, and the `Installation`, as it goes to the cluster.

The first `init` writes the installation's `id` into the file, so a cluster recreated from it is the same installation.

```bash
cat ~/.config/nereus/init.yaml
```

``` { .text .output title="output" }
apiVersion: core.getnereus.dev/v1alpha1
kind: InitConfig
spec:
  profile: core
  ingressPort: 8080
  undercloud:
    create: false
    name: nereus
    auditLog: true
---
apiVersion: core.getnereus.dev/v1alpha1
kind: Installation
metadata:
  name: nereus
spec:
  alias: nereus
```

## InitConfig

Every key lives under `spec` of the `InitConfig` document.

| Key | Flag | Default |
|---|---|---|
| `profile` | `--profile` | `core` |
| `ingressPort` | `--ingress-port` | `8080` |
| `cloud` | `--target` | absent (`k3d`) |
| `undercloud.create` | `--create-cluster` | `false` |
| `undercloud.name` | `--name` | `nereus` |
| `undercloud.auditLog` | `--audit-log`, `--no-audit-log` | `true` |

`profile` is what `init` installs after core: `core` (nothing more), `internal-developer-platform` or `secrets` ([ADR 0014](../adr/0014-profiles.md), the profiles). A cloud target takes no profile yet.

`ingressPort` is the host port of the cluster's ingress gateway, from 1 to 65535, mapped on the loopback only to port 80 of the load balancer of a cluster `init` creates.

`cloud` names the Nereid of the cloud Reef whose cloud the cluster bootstraps. It is absent for a local `k3d` cluster, and it cannot be `k3d`.

`undercloud.create` creates the cluster, or reuses it when it exists. `undercloud.name` is the name of the cluster to create.

`undercloud.auditLog` turns on the API server's audit log on a cluster `init` creates: the body of every write to the platform's groups, never a Secret's ([#2614](https://github.com/getnereus/nereus/issues/2614)). A reused cluster keeps what it was made with.

A Journey or an Item of the [board Reef](reefs/board.md) logs no body either ([#4428](https://github.com/getnereus/nereus/issues/4428)). The API server reads its policy only when it starts, and `init` writes it only for a cluster it creates.

So a cluster made before that rule logs the titles of the journeys until you do one of these, before `nereus reef apply board`:

- Create the cluster again.
- Add the rule to its policy, `~/.local/state/nereus/k3d/<cluster>/audit/policy.yaml`, before the one with `level: RequestResponse`, and restart the server node with `docker restart k3d-<cluster>-server-0`:

```yaml
- level: Metadata
  verbs: [create, update, patch, delete, deletecollection]
  resources:
    - group: board.getnereus.dev
      resources: [journeys, "journeys/*", items, "items/*"]
```

On any other cluster, the same rule goes in the policy its API server reads.

The log takes up to 5.0 GiB of the node's disk: [The node's disk](audit-compare.md#the-nodes-disk). A quiet cluster kept for long stays at about 3.2 GiB, 48 h of 69 MB an hour, since `audit-log-maxage=2` deletes first.

## Installation

The second document names the installation, after the cluster unless `--installation-name` says otherwise ([spec 0006](../specs/0006-installation-identity.md)).

| Key | Meaning | Written by |
|---|---|---|
| `metadata.name` | The installation's name | `--installation-name` |
| `spec.alias` | The installation's alias | `init`, from the name |
| `spec.id` | The installation's UUID | the first `init` |
| `spec.naming.overrides` | Names that differ from the default | the author |

## Next

[Initialise the platform](../start/init.md) reads this file; the [Glossary](glossary.md) holds the words.
