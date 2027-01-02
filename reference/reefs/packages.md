# The packages Reef

Every command of the packages Reef: what is packaged, where it is served and which version is published.

## Commands

- [`nereus reef apply packages`](../../specs/cli/reefs/packages.html#reef-apply) The packages Reef: Package, Server and Release
- [`nereus packages server create pypi`](../../specs/cli/reefs/packages.html#server-create) A Server is a URL that never changes
- [`nereus packages create example-sdk`](../../specs/cli/reefs/packages.html#create) A Package says what, and on which Server
- [`nereus packages release create example-sdk-0-16-0`](../../specs/cli/reefs/packages.html#release) A Release is a candidate, then published
- [`nereus packages release withdraw example-sdk-0-16-0`](../../specs/cli/reefs/packages.html#withdraw) A version published by mistake is withdrawn
- [`nereus packages apply`](../../specs/cli/reefs/packages.html#change) What cannot be called back asks for the name

## Examples

### reef-apply

Opt-in, and the same command upgrades a Reef applied before it had kinds.

```bash
nereus reef apply packages
```

``` { .text .output title="output" }
✓ core/reefs/packages 0.1.0 created (packages.getnereus.dev/v1alpha1: packages, releases, servers)

Next steps:

  nereus packages --help
  nereus nereid apply <nereid> --reef packages
```

### server-create

A public one needs the right to create a Route too.

```bash
nereus packages server create pypi \
  --owner project/core \
  --type pypi \
  --url https://pypi.example.com \
  --access public \
  --backend static \
  --bucket packages-pypi \
  --record https://github.com/example/pypi
```

``` { .text .output title="output" }
✓ server pypi created (mandate: packages-eupompe, nereid: eupompe)

Next steps:

  nereus packages server get pypi
```

A backend its Nereid does not serve is said, never Ready.

```bash
nereus packages server list
```

``` { .text .output title="output" }
NAME      OWNER         TYPE  URL                       ACCESS  BACKEND   STATUS            AGE
pypi      project/core  pypi  https://pypi.example.com  public  static    Serving           3d
pypi-org  project/core  pypi  https://pypi.org          public  external  BackendNotServed  3d
```

### create

```bash
nereus packages create example-sdk \
  --owner project/core \
  --type pypi \
  --server pypi \
  --name example-sdk \
  --audience people
```

``` { .text .output title="output" }
✓ package example-sdk created

Next steps:

  nereus packages package get example-sdk
```

### release

With no --owner, the first package's owner.

```bash
nereus packages release create example-sdk-0-16-0 \
  --version 0.16.0 \
  --package example-sdk
```

``` { .text .output title="output" }
✓ release example-sdk-0-16-0 created (candidate)

Next steps:

  nereus packages release get example-sdk-0-16-0
```

No file is pushed: one that is not in the record is refused.

```bash
nereus packages release publish example-sdk-0-17-0
```

``` { .text .output title="output" }
✗ packages/releases/example-sdk-0-17-0 cannot be published: NotInRecord: the record holds no file of example-sdk 0.17.0
  This publishes files its server's record already holds, and pushes none: put them in the record, then wait for it to be Ready:
  nereus packages release get example-sdk-0-17-0
  Nothing was changed.
```

### withdraw

What it would do, before it is done.

```bash
nereus packages release withdraw example-sdk-0-16-0 \
  --reason secret \
  --dry-run
```

``` { .text .output title="output" }
release example-sdk-0-16-0 would be withdrawn (reason: secret): nobody would install version 0.16.0 again, who pinned it included, and it is never published again.
These files would no longer be served:
  https://pypi.example.com/packages/example_sdk-0.16.0-py3-none-any.whl
Nothing takes a withdrawal back. What is then left for a person to do, its Nereid lists once it is withdrawn.
Nothing changed (--dry-run).
```

The same version is never released again.

```bash
nereus packages release create example-sdk-again \
  --version 0.16.0 \
  --package example-sdk
```

``` { .text .output title="output" }
✗ packages/releases/example-sdk-again: version 0.16.0 of example-sdk was withdrawn, and is never published again: release a new version. Nothing was changed.
```

### change

One file with the three kinds: Servers first, then Packages, then Releases.

```bash
nereus packages apply \
  --from-file packages.yaml
```

``` { .text .output title="output" }
✓ packages/servers/pypi created
✓ packages/packages/example-sdk created

Next steps:

  nereus packages server list
  nereus packages package list
```

A private Server made public, in a script.

```bash
nereus packages apply \
  --from-file oci.yaml
```

``` { .text .output title="output" }
✗ packages/servers/oci: anyone will read every package of https://oci.example.com, and a copy already taken cannot be called back. Give the server's name to confirm: --confirm oci. Nothing was changed.
```
