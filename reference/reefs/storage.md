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
