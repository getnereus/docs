# The audit digest

`nemertes`, the strict Nereid of the audit Reef, signs one digest of the trail per interval and publishes it outside the trail ([ADR 0036](../adr/0036-audit-notary.md), [#2568](https://github.com/getnereus/nereus/issues/2568)). This page is the format, so a verifier can be written without Nereus's code.

## The note

A digest is a [C2SP signed note](https://c2sp.org/signed-note) signed with Ed25519: the text, a blank line, and one signature line.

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
| origin | `audit.<domain>/installations/<installation id>`, the `subject` of the trail's first line |
| `nereus-audit-digest v1` | the format and its version; never a decimal, so the note never parses as a [tlog-checkpoint](https://c2sp.org/tlog-checkpoint) |
| `time` | the interval's end, UTC, a multiple of the interval since the Unix epoch |
| `range <first> <last>` | the trail's sequences written since the previous digest |
| `head` | `sha256:` and the hash of line `<last>`, the chain's head at `time` |
| `previous` | `sha256:` and the hash of the previous note's bytes, its signature line included |

- **An empty interval** is `range <n+1> <n>`, repeating the previous `head`. The first digest's `previous` is `sha256:` and 64 zeros.
- **A line's hash** is the SHA-256 of the line as written, without its newline, as the trail's `previoushash` ([The audit journal](audit-journal.md)).
- **An interval nemertes missed** (it was down, or its store did not answer while the audit's Queue spilled to its volume, [#2621](https://github.com/getnereus/nereus/issues/2621)) gets no digest afterwards: the next digest covers every line since the last one, and the gap in `time` stays visible.

## The key

The key's name is the origin and `/digest`. The verifier key is the C2SP form: the name, the key hash and the public key.

```text
audit.example.com/installations/0b5a3f2e-8c1d-4e7f-9a2b-3c4d5e6f7a8b/digest+3f2a9c1d+AXk3pQ...
```

- **The key hash** is the first 4 bytes of SHA-256 of the name, a newline, the byte `0x01` and the 32-byte public key; 8 hex digits in the verifier key.
- **The signature line** is `— <name> ` and the base64 of the 4-byte key hash followed by the 64-byte Ed25519 signature of the text.

## Where they are

Each digest is a write-once object, `digests/<time>.note`, in the trail's bucket (locked as the segments are, [nemertes](https://github.com/getnereus/nereus/tree/main/controllers/nemertes)) and in the bucket the Mandate's param `publish` names, with its own credential.

## Verifying

Pin the verifier key once, away from Nereus, then check the trail against it through the Nereus API, or a copy of the two buckets' `digests/` and `segments/` with no API:

```bash
nereus audit key > audit.vkey
nereus audit checkpoint
nereus audit verify \
  --vkey "$(cat audit.vkey)" \
  --checkpoint audit.checkpoint
nereus audit verify \
  --vkey "$(cat audit.vkey)" \
  --checkpoint audit.checkpoint \
  --from-folder ./audit-copy
```

```text
✓ The newest digest (2026-12-02T10:00:00Z) is signed by the pinned key
✓ 37 digests chain back to the first, 4 of them empty
✓ Every range's chain matches its digest's head: 1342 entries in 19 segments
! 12 entries (1343 to 1354) are stored, not yet notarised
✓ The newest digest is 25m old, within 2h
✓ The trail extends the pinned checkpoint (2026-12-02T09:00:00Z); audit.checkpoint now holds 2026-12-02T10:00:00Z
```

A copy in files keeps no versions, so `--from-folder` says the versions were not checked.

**A rollback** (#2590): a store that serves an older prefix of the digests and segments holds every check of a chain, so two more refuse it, each failing in one line a script catches:

- **`--checkpoint <file>`** keeps the newest digest each green verify accepted. The next verify fails unless the served chain holds that note byte for byte (`does not extend the pinned checkpoint`), and leaves the file as it was. The first run creates it.
- **The newest digest's age** must stay under twice the interval, the smallest step between two signed digests in a row, or under `--max-age` (`older than`). With one digest and no `--max-age` there is no interval, so verify fails: a store rolled back to the first digest would pass otherwise.

```text
✗ the trail does not extend the pinned checkpoint of 2026-12-02T10:00:00Z, it serves no digest at that time: it was rolled back or replaced; check: nereus audit checkpoint
✗ the newest digest (2026-12-02T10:00:00Z) is 3h12m old, older than 2h: the trail was rolled back or the notary stopped signing; check: nereus audit checkpoint
```

The checks, in order:

1. Check the newest digest's signature with the pinned verifier key.
2. Check each digest's key names its signed time: a digest moved to another key is refused.
3. Walk `previous` back to the first digest: a digest removed or replaced breaks the walk.
4. Check the ranges follow each other, then recompute the chain from the segments' lines and compare each range's last line with its `head`.
5. A second version or a delete marker on any segment or digest is tampering: the store kept an overwrite.
6. With `--checkpoint`, the served digests hold the pinned one; then the newest digest's age against the local clock.
7. Lines after the newest digest are stored, not yet notarised: up to one interval, protected by the write-once store alone.

The CLI's verifier is `cli/src/nereus/audit_digest.py`; a test checks it against a note of Go's [`golang.org/x/mod/sumdb/note`](https://pkg.go.dev/golang.org/x/mod/sumdb/note), an implementation that is not Nereus's.
