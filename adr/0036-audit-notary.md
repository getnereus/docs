# 0036. The strict audit Nereid's notary: a chain of signed digests, one C2SP signed note per interval, with a Merkle checkpoint as a later layer

!!! note "In short"
    nemertes keeps the trail in write-once segments and, every hour, signs a small digest of what it holds: a C2SP signed note chained to the one before and published outside. Anyone verifies it with a pinned key. Status: Accepted (2026-12-02).

**Status:** Accepted (2026-12-02)

## Context

ADR 0033 (the audit Reef: the rigour is the Nereid the Mandate names) gives the strict Nereid, nemertes, "signed checkpoints published outside the system".

It left two questions to this decision: build the notary or adopt one (#2173's open question 4), and retention over a chain.

What exists: every line of the trail carries `previoushash`, the SHA-256 of the line before ([The audit journal](../reference/audit-journal.md)). nemertes answers `NoDestination` today: no store, no key, no digest.

What the chain alone leaves open:

- A change to the last lines is not seen, since no later line carries their hash.
- Whoever writes the store can rewrite the whole chain.
- Nobody outside can tell which history was the real one at a given hour.

The open-source survey of 2026-12-02 found nothing to adopt as a running component:

| Option | Licence | Why it falls short here |
|---|---|---|
| [Trillian Tessera](https://github.com/transparency-dev/tessera) | Apache-2.0, v1.0.4 | A Go library, no Python binding; storage for POSIX, AWS (S3 plus MySQL beside it) and GCP, none for Azure; keeps its own copy of the entries; rewrites `checkpoint` in place, which Object Lock turns into a pile of locked versions |
| [Sigstore Rekor v2](https://github.com/sigstore/rekor-tiles) | Apache-2.0, v2.4.7 | Accepts only `hashedrekord` and `dsse` entries, and audit lines are neither; a private instance brings a TUF trust root for one user |
| [immudb](https://github.com/codenotary/immudb) | BSL 1.1 | Not open source; a database, not a log format |
| [Trillian v1](https://github.com/google/trillian) | Apache-2.0 | Maintenance mode; its README sends new operators to Tessera |
| Witness network ([C2SP tlog-witness](https://c2sp.org/tlog-witness)) | - | Cosigns only RFC 6962 checkpoints with consistency proofs; its `production` list is not open yet |

## Decision

**Build the thin layer in Python, adopt the formats.** The trail is a chain of signed digests, CloudTrail's model.

Each digest is a [C2SP signed note](https://c2sp.org/signed-note) signed with Ed25519. Nothing runs beside nemertes: no database, no log server, no sidecar.

### Segments

The trail is one write-once object per acknowledged batch, the lines byte for byte:

```text
segments/0000001201-0000001342.jsonl
```

The first and last sequence are zero-padded to 10 digits, the range of ADR 0035's Integer, so a listing sorts by sequence. A segment's first line carries, in `previoushash`, the hash of the previous segment's last line.

**The Nereid acknowledges only after the store confirms.** It answers the batch's watermark and advances `Trail.status` once the write succeeded. The store is the only state: on start, nemertes reads the newest segment's last line and resumes from it.

**Every write is a create, never an overwrite:** segments and digests are written with `If-None-Match: *`.

A refused create means the key exists: equal bytes make the batch idempotent, different bytes are a fork, refused. Two replicas cannot fork the chain either.

**A second version is tampering,** since Object Lock versions an overwrite rather than refusing it.

The verifier lists each key's versions. A second version or a delete marker on a segment or a digest is tampering: it names the key and reads the oldest version.

### Digests

**One note per interval, one hour by default, also when nothing was written,** so a missing hour is itself evidence. The Mandate's param `interval` changes it. The note is stored at `digests/<time>.note` and published outside.

```text
audit.example.com/installations/0b5a3f2e-8c1d-4e7f-9a2b-3c4d5e6f7a8b
nereus-audit-digest v1
time 2026-12-02T10:00:00Z
range 1201 1342
head sha256:5b7a02ce3f1d9a8e0c6b4f2a7d9e1c3b5a7f9e2d4c6b8a0f1e3d5c7b9a2e4f6d
previous sha256:9c41e0d27a3b5c8e1f4a6d9b2c5e8f1a3d6b9c2e5f8a1d4b7c0e3f6a9d2b5c8e

— audit.example.com/installations/0b5a3f2e-8c1d-4e7f-9a2b-3c4d5e6f7a8b/digest Uq3f9wAbC0dEfGh...
```

| Line | Value |
|---|---|
| origin | permanent and unique per installation, also the key's name before `/digest` |
| `nereus-audit-digest v1` | the format and its version |
| `time` | the interval's end, UTC |
| `range <first> <last>` | the sequences written in the interval |
| `head` | `sha256:` and the hash of line `<last>`, the chain's head at `time` |
| `previous` | `sha256:` and the hash of the previous note's bytes, its signature lines included |

**An empty interval is written `range <n+1> <n>`,** where `<n>` is the previous digest's last sequence, and repeats its `head`. The first digest's `previous` is 64 zeros; before any entry it reads `range 1 0`, genesis `head`.

**`previous` covers the signatures,** as CloudTrail's digest carries the previous digest's signature: a digest removed or replaced breaks the walk back.

**Domain separation:** the second line is not a decimal size, so the note never parses as a [tlog-checkpoint](https://c2sp.org/tlog-checkpoint). The future Merkle checkpoint uses another key.

### The key

- **First slice:** an Ed25519 key in a Kubernetes Secret, generated when nemertes is installed.
- **Per cloud, later:** a KMS key that never leaves it, with Ed25519 support checked before the first cloud slice (open questions).
- **Rotation is an audited entry** that names the new verifier key and the sequence it signs from. The digest at the rotation carries both signatures, which a signed note allows. The verifier takes a list of keys, each valid by sequence.

### Published outside

**A publisher is a scheme in nemertes's code, like the destination** (`SCHEMES` in `destination.py`), named by the Mandate's param `publish`. Each digest goes to the trail's store and to the publisher.

**The first slice publishes to a second bucket with its own credential.** It stands in for an account administered by other people (#241), and is named a stand-in in the slice that builds it.

### The verifier

`nereus audit verify --vkey <key>` computes everything on the person's machine:

1. Read the newest published digest and check its signature with the pinned key.
2. Walk `previous` back to the first digest, or to the oldest one kept.
3. For each range, read the segments, recompute the chain and compare with `head`.
4. Report the entries after the last digest as stored, not yet notarised.

**The format is checked by code that is not ours:** a test verifies a note with a vector from Go's `golang.org/x/mod/sumdb/note`. The format gets a reference page, so a second verifier can be written.

```text
$ nereus audit key
audit.example.com/installations/0b5a3f2e-8c1d-4e7f-9a2b-3c4d5e6f7a8b/digest+3f2a9c1d+AXk3pQ...

$ nereus audit checkpoint
audit.example.com/installations/0b5a3f2e-8c1d-4e7f-9a2b-3c4d5e6f7a8b
nereus-audit-digest v1
time 2026-12-02T10:00:00Z
range 1201 1342
head sha256:5b7a02ce3f1d9a8e0c6b4f2a7d9e1c3b5a7f9e2d4c6b8a0f1e3d5c7b9a2e4f6d
previous sha256:9c41e0d27a3b5c8e1f4a6d9b2c5e8f1a3d6b9c2e5f8a1d4b7c0e3f6a9d2b5c8e

— audit.example.com/installations/0b5a3f2e-8c1d-4e7f-9a2b-3c4d5e6f7a8b/digest Uq3f9wAbC0dEfGh...

$ nereus audit verify --vkey audit.example.com/installations/0b5a3f2e-8c1d-4e7f-9a2b-3c4d5e6f7a8b/digest+3f2a9c1d+AXk3pQ...
✓ The newest digest (2026-12-02T10:00:00Z) is signed by the pinned key
✓ 37 digests chain back to the first, 4 of them empty
✓ Every range's chain matches its digest's head: 1342 entries in 19 segments
! 12 entries (1343 to 1354) are stored, not yet notarised

$ nereus audit verify --vkey audit.example.com/installations/0b5a3f2e-8c1d-4e7f-9a2b-3c4d5e6f7a8b/digest+3f2a9c1d+AXk3pQ...
✗ segments/0000001201-0000001342.jsonl has 2 versions: the store kept an overwrite, which is tampering
```

### Retention over a chain

**Digests outlive segments.** A pruned trail verifies from the oldest segment kept: its first line's `previoushash` must equal the `head` of the digest that closes the range before it. Digests are small: about 8,760 a year.

### The Merkle layer, later, with a trigger and a deadline

**Trigger:** a party who may not read the trail must check that it only grew, or a single entry must be proven alone.

Then a second note per interval, a real tlog-checkpoint over the same lines, is added without touching lines or digests.

**Deadline: before the first segment's retention ends.** A Merkle root over a pruned prefix cannot be recomputed. So the Merkle layer, or each digest's compact range, must exist before the first segment may be deleted.

## Prior art

- [AWS CloudTrail log file integrity validation](https://docs.aws.amazon.com/awscloudtrail/latest/userguide/cloudtrail-log-file-validation-intro.html): an hourly digest, also when nothing was delivered, chained to the previous digest's hash and signature, verified by a command anyone can run. The model of this decision.
- C2SP: [signed-note](https://c2sp.org/signed-note), the digest's envelope and the verifier key's format; [tlog-checkpoint](https://c2sp.org/tlog-checkpoint), the format the digest must not be mistaken for and the Merkle layer will use; [tlog-witness](https://c2sp.org/tlog-witness), the cosigning that layer opens.
- [Trillian Tessera](https://github.com/transparency-dev/tessera): tile-based transparency logs; the candidate for serving the Merkle layer at scale.
- [Rekor v2](https://github.com/sigstore/rekor-tiles) ([GA announcement](https://blog.sigstore.dev/rekor-v2-ga/)): Sigstore's log, built on Tessera.
- Go's `golang.org/x/mod/sumdb/note`: the signed-note implementation behind Go's checksum database, the independent verifier of the test vectors.
- [Amazon S3 Object Lock](https://docs.aws.amazon.com/AmazonS3/latest/userguide/object-lock.html): write-once storage that versions an overwrite rather than refusing it.

## Consequences

- "Anyone can verify without trusting Nereus" does not depend on Nereus's code for the signature: the format is public and has other implementations.
- nemertes gains `cryptography` and an S3 client; `destination.py` is standard library only today.
- The notary (building, signing and verifying digests) makes no store call, so an Azure destination changes only the store's scheme.
- **Split view without witnesses:** whoever holds the key and writes the store can keep two histories. Only the outside publication defends, and in the first slice it is a stand-in.
- **The unsigned tail:** up to one interval of entries is protected only by the write-once store, as in CloudTrail; `verify` says so.
- A hash chain gives no short proofs: checking that one digest extends another means reading every line between them, until the Merkle layer.
- Every audited write waits for the store's confirmation, a latency floor the API's audited writes inherit.
- #2568 (nemertes signs a digest per interval) builds this decision.

## Open questions

- **Ed25519 in the clouds' key services:** whether Azure Key Vault and AWS KMS sign with Ed25519; signed-note also defines ECDSA, which the witness network does not accept for logs. Decided per cloud before its first slice.
- **`If-None-Match: *` on the local stores** that stand in for S3 in k3d: checked by the store's conformance test before any segment writer depends on it.
- **The object count and the flush window:** one object per batch cannot be compacted under write-once storage; a flush window (for example 1 second or 1 MiB) bounds it, measured before the first cloud slice.
- **The digests' own retention:** longer than the segments'; how much longer is decided with the default retention (#2173's open question 3).

*Origin: the owner's decisions of 2026-12-02 on issue #2565 (the direction, the three commands' names, the one-hour interval), after an open-source survey and a Fable second opinion that day. Raw data in Drive `#pontos/raw/2026-12-02/`.*
