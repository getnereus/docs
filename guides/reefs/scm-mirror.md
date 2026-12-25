# Mirror a repository

Copy a Git repository into the cluster, where the `forgejo` Nereid keeps it in a Forgejo it runs, pulled again on an interval. A public source needs no credential; a private one on GitHub is read with a short-lived token of the platform's GitHub App ([step 3](#3-mirror-a-private-repository)). Neither needs a [Connection](scm-connection.md).

## Before you start

- Logged in with `nereus login`: every `nereus scm` command goes through the Nereus API, never a kubeconfig. Creating and deleting need the group `nereus-admins`.
- The release Reef with the flux Nereid, and the secrets Reef with the openbao Nereid and the vault `default`: Forgejo comes from its upstream chart through the release Reef, and its admin is sealed into the vault.
- The profile `internal-developer-platform` brings the scm Reef and the forgejo Nereid already: then go to step 2.

## Steps

### 1. Apply the scm Reef and the forgejo Nereid

```bash
nereus reef apply scm
```

``` { .text .output title="output" }
✓ core/reefs/scm created (scm.getnereus.dev/v1alpha1: connections)
```

[`nereus nereid apply`](../../specs/cli/reefs/scm.html#mirror-apply) installs the Nereid. It makes its own Mandate `forgejo`, asks the release Reef for Forgejo (SQLite on a volume, no Ingress) and makes Forgejo's admin.

```bash
nereus nereid apply forgejo \
  --reef scm
```

``` { .text .output title="output" }
✓ core/nereids/forgejo created, Ready: see 'nereus scm --help'
  core/mandates/forgejo created (reef: scm, nereid: forgejo)

Next steps:

  nereus scm mirror create <name> --from https://github.com/<owner>/<repository>
```

Forgejo copies from `github.com` only. The Nereid's setting `MIRROR_ALLOWED_DOMAINS` adds hosts, comma-separated (`--set MIRROR_ALLOWED_DOMAINS=git.example.com`).

### 2. Mirror a repository

[`nereus scm mirror create`](../../specs/cli/reefs/scm.html#mirror-create) copies the repository at `--from`, pulled again every `--interval`. It goes through `--mandate`, else the Reef's default Mandate; a Mandate whose Nereid serves no mirrors, such as `github-scm`, is refused.

```bash
nereus scm mirror create nereus \
  --from https://github.com/getnereus/nereus \
  --interval 10m
```

``` { .text .output title="output" }
✓ scm/mirrors/nereus created (mandate forgejo)

Next steps:

  nereus scm mirror get nereus
```

A source is `https://`. A plain `http://` host in the cluster needs both `--allow-http` here and the setting `MIRROR_ALLOW_HTTP=true` on the Nereid.

### 3. Mirror a private repository

A private GitHub repository needs a line in the allowlist of the GitHub App's Mandate: Forgejo's namespace, the repository and `contents=read`. The App itself is [registered once](scm-connection.md).

```bash
nereus mandate apply github \
  --reef authentication \
  --nereid github \
  --param appId=<id> \
  --param privateKey=<secret> \
  --param allow=nereus-system-forgejo:example/private:contents=read
```

`nereus mandate apply` replaces every param, so name them all; repeat `--param allow=` for each line the Mandate already has.

```bash
nereus scm mirror create private \
  --from https://github.com/example/private
```

``` { .text .output title="output" }
✓ scm/mirrors/private created (mandate forgejo)

Next steps:

  nereus scm mirror get private
```

The Nereid asks a [Token](../../reference/reefs/authentication.md) for that repository alone, and the App's Nereid renews it before its hour ends. The first copy takes a minute or two, until the token reaches Forgejo's Pod.

Whoever may create a Mirror can copy any repository the allowlist names: list them one by one, not `*`.

### 4. Change a mirror

[`nereus scm apply`](../../specs/cli/reefs/scm.html#apply) changes a Mirror from its YAML, such as its `interval`. A plain `http://` source needs `--allow-http` here too.

`spec` is written whole: a field the file leaves out is removed, and a Mandate left out means the Reef's default.

```bash
nereus scm mirror get nereus \
  --output yaml > mirror.yaml
nereus scm apply \
  --from-file mirror.yaml
```

``` { .text .output title="output" }
scm/mirrors/nereus configured

Next steps:

  nereus scm mirror list
```

## Check it worked

[`nereus scm mirror list`](../../specs/cli/reefs/scm.html#mirror-list) shows the commit each copy holds: `Syncing` until the first pull, then `Ready`.

```bash
nereus scm mirror list
```

``` { .text .output title="output" }
MIRROR   FROM                                 MANDATE  IDENTITY  LAST SYNC             COMMIT   STATUS
nereus   https://github.com/getnereus/nereus  forgejo  -         2026-11-10T12:00:00Z  68d7a0d  Ready
outside  https://example.com/example/outside  forgejo  -         -                     -        SourceUnreachable
private  https://github.com/example/private   forgejo  github    2026-11-10T12:00:00Z  3c4d5e6  Ready
```

`IDENTITY` is the authentication Mandate that lends the token of a private source.

`nereus scm mirror get` adds the address the cluster clones from, the default branch, and the newest 50 branches, each with the commit at its tip and how old that commit is. The default branch is always among them, and a branch deleted at the source leaves the list after the next pull.

```bash
nereus scm mirror get nereus
```

``` { .text .output title="output" }
Name:         nereus
From:         https://github.com/getnereus/nereus
Interval:     10m
Mandate:      forgejo
Identity:     -
Nereid:       forgejo
Status:       Ready
Repository:   getnereus/nereus
Clone:        http://forgejo-http.nereus-system-forgejo.svc:3000/getnereus/nereus.git
Branch:       main
Commit:       68d7a0d6f1c2b3a4d5e6f708192a3b4c5d6e7f80
Last sync:    2026-11-10T12:00:00Z
Message:      getnereus/nereus holds 68d7a0d6f1c2 of main, pulled every 10m.

BRANCH         COMMIT   UPDATED
main           68d7a0d  4m
feat/greeting  3c4d5e6  1h
fix/health     a1b2c3d  6h
```

A Workload of that repository can be built from any of these branches: `nereus build create --workload <workload> --branch feat/greeting` builds the commit in the list ([the build Reef](../../reference/reefs/build.md)).

Any other status names what to fix:

| Status | Meaning |
|---|---|
| `SourceUnreachable` | a host outside `MIRROR_ALLOWED_DOMAINS`, a repository that is not there or is private with no line in the allowlist, or a plain `http://` source without `MIRROR_ALLOW_HTTP` |
| `WaitingForToken` | a private source's token is not minted yet, or has not reached Forgejo's Pod |
| `TokenRefused` | the GitHub App cannot lend the token and the source is not public; the message gives its reason, such as an App not installed on the account |
| `CredentialExpired` | the token expired and GitHub gave no new one; the copy keeps its last commit |
| `Taken` | another Mirror, the oldest, holds the same `<owner>/<repository>`, or Forgejo holds one there copied from another source |
| `NoMandate` | no scm Mandate names the forgejo Nereid |
| `WaitingForForgejo` | Forgejo is not up yet; the message gives the reason the Mandate `forgejo` carries |

## Clean up

`nereus scm mirror delete` removes the copy in Forgejo too, never the source.

```bash
nereus scm mirror delete nereus
```

## Next

- [Connect an organisation](scm-connection.md) to register the platform's GitHub App and check what it reaches.

## Learn more

- [The scm Reef](../../reference/reefs/scm.md): Connections and Mirrors, every command.
