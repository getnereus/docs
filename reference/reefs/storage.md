# The storage Reef

Every command of the storage Reef: a bucket per Bucket, owned by a node of the tenancy tree.

## Commands

- [`nereus reef apply storage`](../../specs/cli/reefs/storage.html#reef-apply) The storage Reef: one kind, Bucket
- [`nereus nereid apply seaweedfs`](../../specs/cli/reefs/storage.html#nereid-apply) The seaweedfs Nereid makes the Reef's default Mandate
- [`nereus storage bucket create nereus-backups`](../../specs/cli/reefs/storage.html#create) A Bucket names its owner, and create waits for Ready
- [`nereus storage bucket get nereus-backups`](../../specs/cli/reefs/storage.html#get) Ready, with its credentials in a Secret
- [`nereus storage bucket apply`](../../specs/cli/reefs/storage.html#apply) Apply takes a file: created, configured or unchanged
- [`nereus storage bucket delete nereus-backups`](../../specs/cli/reefs/storage.html#delete) Delete removes the bucket and its Secret

## Examples

### reef-apply

Opt-in: no profile but reference applies it.

```bash
nereus reef apply storage
```

``` { .text .output title="output" }
✓ core/reefs/storage 0.1.0 created (storage.getnereus.dev/v1alpha1: buckets)

Next steps:

  nereus storage --help
  nereus nereid apply <nereid> --reef storage
```

### nereid-apply

SeaweedFS's S3 gateway, opt-in; the reference Nereid stands in for it in make test-contract.

```bash
nereus nereid apply seaweedfs \
  --reef storage
```

``` { .text .output title="output" }
✓ core/nereids/seaweedfs created, Ready: see 'nereus storage --help'
  core/mandates/seaweedfs created (reef: storage, nereid: seaweedfs, default)

Next steps:

  nereus storage bucket create <name> --owner project/<name>
```

Versity Gateway, the write-once one: it publishes storage.getnereus.dev/object-lock.

```bash
nereus nereid apply versity \
  --reef storage
```

``` { .text .output title="output" }
✓ core/nereids/versity created, Ready: see 'nereus storage --help'
  core/mandates/versity created (reef: storage, nereid: versity)

Next steps:

  nereus storage bucket create <name> --owner project/<name> --object-lock compliance --retention 7d
```

### create

In nereus-system, for the Nereids' backups.

```bash
nereus storage bucket create nereus-backups \
  --owner project/nereids
```

``` { .text .output title="output" }
✓ storage/buckets/nereus-backups created, Ready (mandate: seaweedfs, nereid: seaweedfs)

Next steps:

  nereus storage bucket get nereus-backups
```

A write-once bucket: no object is deleted or changed for 7 days; placed on a Nereid that publishes storage.getnereus.dev/object-lock.

```bash
nereus storage bucket create trail \
  --owner project/nereids \
  --object-lock compliance \
  --retention 7d
```

``` { .text .output title="output" }
✓ storage/buckets/trail created, Ready (mandate: versity, nereid: versity)

Next steps:

  nereus storage bucket get trail
```

A second key that only reads, for a consumer that never writes, in a Secret of its own.

```bash
nereus storage bucket create packages-pypi \
  --owner project/core \
  --object-lock governance \
  --retention 1y \
  --read-key
```

``` { .text .output title="output" }
✓ storage/buckets/packages-pypi created, Ready (mandate: versity, nereid: versity)

Next steps:

  nereus storage bucket get packages-pypi
```

With no such Nereid, nothing is created.

```bash
nereus storage bucket create trail \
  --owner project/nereids \
  --object-lock compliance \
  --retention 7d
```

``` { .text .output title="output" }
✗ storage/buckets/trail: no Mandate enforces Object Lock: ask an administrator. None of reef storage goes to a Nereid that publishes storage.getnereus.dev/object-lock. Nothing would enforce its Object Lock. Install a storage Nereid that does (the storage reef's page lists them), then make its Mandate:
  nereus nereid apply <nereid> --reef storage
  nereus mandate create <mandate> --reef storage --nereid <nereid>
  Nothing was changed.
```

### get

```bash
nereus storage bucket get nereus-backups
```

``` { .text .output title="output" }
BUCKET          OWNER                   ENGINE  NEREID     STATUS  BINDING
nereus-backups  project/nereus/nereids  s3      seaweedfs  Ready   nereus-backups-bucket
endpoint: https://s3.example.com
binding: secret nereus-system/nereus-backups-bucket (type, provider, endpoint, bucket, region, access-key-id, secret-access-key)
```

A Bucket with a key that only reads: the same table, then the lines of its two keys.

```bash
nereus storage bucket get packages-pypi | grep 'read key'
```

``` { .text .output title="output" }
read key: secret packages-pypi-bucket-read (the same keys; it reads and lists, nothing else)
```

The portal lists the Buckets under **Storage**. An opened one says its owner, its object lock, the Secrets of its keys by name and why it is not Ready, with **Delete** for who may.

The **+** creates a Bucket at the place chosen in the bar, with an object lock or none. With no Mandate chosen, the API picks one, and one that has the object lock when it is asked for.

**Edit** changes its versioning, and nothing else: one with an object lock keeps every version.

The endpoint, and asking for the key that only reads, stay with the CLI.

### apply

```bash
nereus storage bucket apply \
  --from-file nereus-backups.yaml
```

``` { .text .output title="output" }
✓ storage/buckets/nereus-backups configured

Next steps:

  nereus storage bucket list
```

### delete

```bash
nereus storage bucket delete nereus-backups \
  --dry-run
```

``` { .text .output title="output" }
storage/buckets/nereus-backups would be deleted, with its binding Secret; a bucket that holds objects waits until it is emptied.
Nothing changed (--dry-run).
```
