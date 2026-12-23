# 0033. The audit Reef: the trail's destination is a kind, its rigour is the Nereid the Mandate names

!!! note "In short"
    The `audit` Reef keeps the installation's audit trail. The CLI starts it at `nereus init`, the Reef's Nereid takes it over through the Nereus API, and the Mandate chooses how strictly it is kept: a permissive Nereid for a demo, a strict one for a regulated company. Status: Accepted (2026-11-28, amended 2026-12-22).

**Status:** Accepted (2026-11-28, amended 2026-12-22)

## Context

The journey #2173 (observable and auditable Nereids) asks for an audit trail that is immutable and that anyone can verify without trusting Nereus. On 2026-11-28 the owner decided that the audit is a Reef with a Nereid per level of rigour, that it holds everything from `nereus init` on, and that it comes before the messaging slice.

The floor is already in the core: `nereus init` writes a journal on the machine that runs it (#2385, [The audit journal](../reference/audit-journal.md)), one CloudEvent 1.0 per line, each line chained to the one before by `previoushash`, the SHA-256 of that line's bytes as written. `nereus audit list` prints it and `nereus audit verify` checks its chain. Init happens before any Nereid exists, and the swap of the audit Nereid itself must be recorded, so no Nereid can be the first writer.

What the journal leaves open, and this decision answers:

- The journal is one file on one machine: nobody else can read it, and a change to its last line is not seen by `verify`, since no later entry carries that line's hash.
- A demo and a regulated company need different rigour from the same API. The owner's example: a company with offices in Brazil, listed on the New York Stock Exchange and with a branch in Europe, which must meet Sarbanes-Oxley, Brazil's LGPD and the European Union's rules at once.
- In production the destination may be a storage with limited access, and the Nereid that writes there needs the right to write, which may depend on a Reef installed after `audit`.

## Decision

**The Reef is `audit.getnereus.dev/v1alpha1`. A Nereid decides where the trail is kept and how strictly, never whether it exists.** The CLI writes the journal from init whatever is installed; the Reef's Nereid takes it over and writes every later entry.

**Three kinds, one delivered first.**

| Kind | What it answers | Served by |
|---|---|---|
| `Trail` | where the trail is kept, for how long, and its state: `Ready`, the last sequence, the last hash, the hand-over's watermark | both Nereids; the permissive one came first |
| `Export` | a person's request for a period of the trail, for an auditor | both Nereids: the permissive one answers `Packaged` (#2422) |
| `Hold` | a person's request that a period is kept beyond its retention (a legal hold) | both Nereids: the permissive one answers `Kept` (#2422) |

One writer per field (ADR 0005): a person writes `spec`, the Nereid writes `status`. An installation has one `Trail`, named `default` and created with the Reef. `Trail.spec` holds what a person decides about the trail, its retention; how the Nereid reaches the destination (the storage account, the container, the identity that writes) is in `Mandate.spec.params` (ADR 0011). There is no separate kind for the storage while a trail has one destination; one comes when a trail has two, such as the secondary write-once storage of #2173's step 4.

**A `Hold` exists because the retention ends.** The strict Nereid keeps each period for the retention and may delete it afterwards; a `Hold` keeps one period beyond that, for a lawsuit or an investigation, without raising the whole trail's retention. It creates no storage and copies nothing: the Nereid marks the objects that hold the period, so the strict Nereid writes the trail in segments, one object per range. Creating and removing a `Hold` are audited. With the permissive Nereid, which deletes nothing, a `Hold` changes nothing: it answers `Ready=True`, reason `Kept`. An `Export` is what becomes something new: a package of the period's lines with the proof of their chain. The permissive Nereid answers it `Ready=True`, reason `Packaged`, with the count of the trail's lines in the period and their SHA-256 digest in its status (0 lines while the trail awaits the hand-over). Both Nereids serve the three kinds, so the Reef has no entry in the list of kinds only some Nereids serve (#2422). The entries are not a kind: they are read through the Reef's read API and never written by a person.

**The level of rigour is the Nereid the Mandate names.** Both are Nereus's own code, so they take sea names, as `doris`, `thetis` and `leagore` do: `apseudes`, the one who does not lie, and `nemertes`, the unerring one. Both join the reserved list, so no agent session gets them.

| | `apseudes`, the permissive Nereid | `nemertes`, the strict Nereid (step 3 of #2173) |
|---|---|---|
| For | a demo, a local installation | a regulated company |
| Where the trail is kept | a hash-chained JSON Lines file on the Nereid's own volume, the journal's format | write-once storage in an account administered by other people |
| Proof beyond the chain | none | signed checkpoints published outside the system |
| Retention | recorded in `Trail.spec`, not enforced: nothing is deleted | enforced by the storage; a `Hold` extends it |
| Reefs required | none | `secrets` only when the destination leaves no other way |

**The Reef comes first in the profile.** Each Nereid declares the Reefs it requires in its image's labels, and thetis runs it after their Nereids. The permissive Nereid requires none, so it is installed first. A strict Nereid whose destination needs a stored secret requires `secrets` and is installed after it; nothing is lost in between, because the CLI's journal holds every entry until the hand-over.

**The strict Nereid's write credential is an identity, not a stored secret, where the destination allows it.** Both clouds checked accept a Kubernetes ServiceAccount token from a cluster's own issuer in exchange for a short-lived credential: a federated identity credential on Microsoft Entra, and an IAM role with an OIDC identity provider on AWS (`AssumeRoleWithWebIdentity`). Both read the issuer's discovery document and keys, and AWS requires the issuer to be public and on `https`; a cluster whose issuer the cloud cannot reach falls back to a stored secret and so requires `secrets`. The write-once guarantees checked: on Azure a locked time-based retention policy can be extended but never shortened or deleted, by anyone; on Amazon S3, Object Lock in compliance mode cannot be shortened or removed by any user, the root user included. Granting the right to write on the storage is itself an audited action and belongs to people other than those who administer the instance (separation of duties, #241).

**The hand-over: the CLI sends the journal's lines through the Nereus API, the Nereid checks the chain and appends them unchanged.** The trail's first lines are the journal's lines, byte for byte, so the journal's hashes hold in the trail and the journal's head hash is found in it. Then the Nereid writes its own first entry, which records the hand-over and its watermark, and every later entry.

- **Batches by sequence range, with a size cap.** The CLI sends the lines in order, at most 1 MiB per request; the local file is never split to be sent.
- **A watermark on both sides:** the last sequence the Nereid acknowledged and that line's hash. The Nereid answers each batch with its new watermark and writes it in `Trail.status`; the CLI keeps it in the installation's folder and resumes from it after a failure or in a later run.
- **Idempotent:** a batch at or below the watermark is accepted without writing when its hashes match what the trail holds, and refused when they do not, since it is a different history. A batch that skips a sequence is refused.
- **A request refused for its size** makes the CLI send half the batch, down to one line; one line over the limit is an error that names the entry.
- **The watermark closes the journal's last-line gap** for what was handed over: the last line's hash is held on both sides.

The local journal stays on the machine as the person's own copy.

**Who sends the hand-over, and when: the CLI at the end of `nereus login`** (owner, 2026-11-28, #2386, #2406). It is the first moment the CLI holds a token: the first `nereus init` never calls the Nereus API, and every route of the API asks for a token. An `init` run again while signed in to that same installation hands its entries over when it ends (#3755). Only the admins may hand over in this first slice, as only they read the trail (`POST /v1/audit/trails/default/handover`; owner, 2026-11-28), so no other signed-in person can start or seal the trail; the authorization Reef widens it later; the Nereid records who sent it in its hand-over entry (`data.sentBy`). A hand-over left pending is tried again by the next `nereus login`, or sent by `nereus audit journal handover`; no command that reads the trail hands anything over (owner, 2026-12-22, #3755). On an installation where nobody ever logs in, the journal stays on the machine and the Trail answers `AwaitingHandOver`. The Nereid refuses a journal line that claims to be one of its own entries (its types, its actor or its source), so no line sent can fake the hand-over.

**A line the CLI writes after the hand-over reaches the trail inside an entry of the Nereid.** A second `init` while the API is down still writes to the local journal; those lines chain to the journal, not to the trail, so they cannot be appended unchanged. The Nereid writes one entry of its own per such line, carrying the line verbatim, so both chains still verify and nothing the CLI did stays only on one machine. The watermark covers them as it covers the first hand-over.

```text
$ nereus init --profile internal-developer-platform
...
✓ audit/trails/default Ready (apseudes)
✓ Audit journal handed over: 14 entries sent

$ nereus audit trail get default
NAME     NEREID    READY  SEQUENCE  HEAD             HANDED OVER
default  apseudes  True   17        sha256:5b7a02ce  14 (sha256:9c41e0d2)

$ nereus audit list
WHEN (-03:00)   WHO              ACTION      OBJECT                                             OUTCOME
11-28 06:06:41  local:f5198a52   init        installation/0b5a3f2e-8c1d-4e7f-9a2b-3c4d5e6f7a8b  succeeded
11-28 06:06:44  nereid:apseudes  handedover  trail/default                                      succeeded

Entries of the last 24h. A longer period: nereus audit list --since 7d

$ nereus audit verify
✓ The trail's chain holds: 17 entries, head sha256:5b7a02ce
✓ The local journal's head (sequence 14, sha256:9c41e0d2) is in the trail
```

**`verify` never trusts the Nereid's word.** The CLI reads the trail's lines through the read API and recomputes the chain on the person's machine, then finds in the trail the last line of the local journal it acknowledged. When it compares nothing it says so and why, and it fails when the instance is not the installation this machine knows at that address. `nereus audit list` and `nereus audit verify` read only the trail, never the local journal in its place: when the trail cannot be read, they say why. The local journal is read by `nereus audit journal list` and `verify` (owner, 2026-12-22, #3755).

**The read API is `list` and `get` of entries, by sequence and by time.** It is designed so that a cache can sit in front of it later without changing what a person types; the trail stays the source, and a cached answer is never what `verify` reads.

**The swap of the audit Nereid is recorded on three sides.** The outgoing Nereid's last entry names its successor; the successor's first entry carries the outgoing chain's head hash; the CLI's local journal records the swap as well, so the record never depends on the piece being replaced (the question #1136 left open).

**Credentials are named by identity, never by secret,** as in the journal: no token, header or value ever reaches the trail, and the machine's user and host name arrive only as the salted hashes the CLI wrote.

**The kubeconfig context's name stays in clear, and reading the trail is a right of the authorization Reef.** The journal names the credential `nereus init` used by its context (`data.credential.context`), and the hand-over sends the lines unchanged. On a cloud cluster the name may hold an account id: it is technical data that says where an action happened, which an auditor asks first, so it is kept, and the trail is read only by those the authorization Reef allows.

**Stand-ins, the first slice only:** the permissive Nereid alone; `Trail` alone; no retention enforced; the entries are those of init, the hand-over and the Reef's own actions, until step 2 of #2173 adds the Nereus API's event per write.

## Prior art

- AWS CloudTrail's log file integrity validation: digest files chained by hash and signed, verified by a command anyone can run.
- Certificate Transparency and the transparency logs that followed it: an append-only log whose head is published as a signed checkpoint that third parties can witness. The current formats are the C2SP specifications [tlog-tiles](https://c2sp.org/tlog-tiles), [tlog-checkpoint](https://c2sp.org/tlog-checkpoint) and [signed-note](https://c2sp.org/signed-note), implemented by [Trillian Tessera](https://github.com/transparency-dev/tessera) (a Go library, Apache-2.0, with POSIX, AWS and GCP storage) and used by [Rekor v2](https://blog.sigstore.dev/rekor-v2-ga/).
- The clouds' write-once storage: [immutable storage for Azure blobs](https://learn.microsoft.com/en-us/azure/storage/blobs/immutable-storage-overview) and [Amazon S3 Object Lock](https://docs.aws.amazon.com/AmazonS3/latest/userguide/object-lock.html); and their federation with a cluster's issuer, [Microsoft Entra workload identity federation](https://learn.microsoft.com/en-us/entra/workload-id/workload-identity-federation-create-trust) and [IAM OIDC identity providers](https://docs.aws.amazon.com/IAM/latest/UserGuide/id_roles_providers_create_oidc.html).
- Kubernetes: a Reef's level of rigour chosen by configuration rather than by another API, as a StorageClass chooses how a volume is kept.
- Git: a history in which each entry carries the hash of the one before.

## Consequences

- The trail exists from the first second of an installation, and a demo pays only for a file on a volume.
- The same commands serve a demo and a regulated company; moving from one to the other is a change of Mandate, itself recorded.
- The permissive level is tamper-evident only against a change that leaves the head alone: whoever can write the Nereid's volume can rewrite the whole chain. It is named permissive for that reason, and the strict Nereid's write-once storage and signed checkpoints are what a regulated company needs.
- The Nereus API gains a write route that takes up to 1 MiB, and the Nereid is on the path of every audited write: while it is down, the CLI falls back to the local journal and hands over later.
- An immutable trail cannot be cleaned later, so what an entry may hold is decided before it is written, and pseudonymisation happens at the source.
- The Reef depends on no other Reef, and every other Reef's installation is recorded by it.

## Open questions

- **Retention on a chain:** deleting the oldest entries breaks a verification from the first line. Pruning needs segments whose first line carries the previous segment's last hash and a checkpoint that outlives them; decided with the strict Nereid, with the default retention (#2173's open question 3).
- **Build the notary or adopt one** (#2173's open question 4), decided with the strict Nereid. What is known: a C2SP checkpoint's third line is the root of an RFC 6962 Merkle tree, so the chain's head cannot be published as one; a Merkle tree can be computed over the lines' hashes later without changing the lines, so the journal's format does not close that door. Tessera lists no Azure storage.
- **A write-only role on Azure:** the built-in role that writes blobs also deletes them; a custom role without delete is to be checked with the strict Nereid.

*Origin: the owner's decisions of 2026-11-28 in a design session on the platform's events and the audit, recorded on #2173 and #2386; the journal of #2385. Raw data in Drive `#pontos/raw/2026-11-28/`.*

*Amended 2026-12-22 from the owner's decisions on #3755: `list` and `verify` read only the trail and never hand over; the local journal has its own commands, `nereus audit journal`; every hand-over refuses a journal that is not the instance's (ADR 0034, the folder-aware verbs).*

*Amended 2026-12-22 from #3756: a machine also keeps a workspace journal, the runs of the folder-aware verbs that no instance is known to own (ADR 0034); it is handed to no instance.*
