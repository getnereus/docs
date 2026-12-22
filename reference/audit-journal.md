# The audit journal

Who did what, to which object, and when, on the instance you are signed in to ([#3755](https://github.com/getnereus/nereus/issues/3755)):

```bash
nereus audit list
```

``` { .text .output title="output" }
WHEN (-03:00)   WHO  ACTION  OBJECT                OUTCOME
12-21 16:33:50  ana  delete  environment/old-demo  requested
12-21 16:33:52  ana  delete  environment/old-demo  errored

Entries of the last 24h. A longer period: nereus audit list --since 7d
```

It reads only the platform's trail, and changes nothing. This machine's own record is the audit journal: `nereus audit journal list`.

## Read the audit log

```bash
nereus audit list --since 7d
nereus audit list --only-changes
nereus audit list --output json
```

| Column | What it says |
|---|---|
| `WHEN` | when it happened, in the machine's time zone; `-` for a time that is none |
| `WHO` | who did it, in one of the forms below |
| `AGENT` | the agent the person's request claims; shown only when a row has one |
| `ACTION` | what was asked: `create`, `apply`, `delete` |
| `OBJECT` | `<kind>/<name>`, with the path of an object that has one: `project/acme/web` |
| `OUTCOME` | how it ended |

| `WHO` | Who |
|---|---|
| `ana` | a `User`, on the platform's word: a name alone is always one |
| `user:11111111` | a signed-in person you may not read the name of, or with no `User` |
| `user:11111111@id.example.com` | the same, when two issuers give the same subject |
| `nereid:openbao` | a Nereid |
| `local:f5198a52` | a person with no login, from a machine's journal |
| `user:11111111?`, `ana?` | a claim: only a machine's journal, or an actor of no known form, says so |

One row per entry: a write has its `requested`, then its outcome. Nothing is hidden by default.

The period is when the trail wrote the entry. An event that reached it late, after an outage or from a wrong clock, is shown with its own, older `WHEN`.

`--only-changes` leaves out `requested`, `started` and `unchanged`, and keeps what changed something or failed: `written`, `succeeded`, `held`, `refused`, `errored`, `failed`.

`--output json` prints the trail's lines as they are written, and the period on stderr.

Entries written before [#3764](https://github.com/getnereus/nereus/issues/3764) say `written` when the object did not change, even if nothing was written. The table shows them as `unchanged?`, and `--only-changes` keeps them; a usage reading not taken (`kept`) wrote nothing and shows `unchanged`.

When it cannot read the trail, it says why:

```text
✗ You are not signed in, so the audit log was not read.
  Sign in: nereus login
```

## Where the journal is

The journal is the installation's history from `nereus init` on, a file on the machine that runs `init`: one CloudEvent per line, each chained to the line before by its hash ([#2385](https://github.com/getnereus/nereus/issues/2385)).

One file per installation, under the CLI's state folder: `${XDG_STATE_HOME:-~/.local/state}/nereus/installations/<installation id>/audit/journal.jsonl`, the file `0600` in folders `0700`. `init` prints its path:

```text
Audit journal: ~/.local/state/nereus/installations/<installation id>/audit/journal.jsonl
```

A second `init` of the same installation continues the same chain. A run that fails before the cluster holds its Installation writes to the settings file's id, else to a journal of its own.

## What init records

Init started, each Reef and Nereid installed or failed, and init ended, succeeded or failed. A failed `init` still leaves its entries. [`nereus audit journal list`](../specs/cli/core.html#audit-journal) prints them, oldest first:

```bash
nereus audit journal list
```

``` { .text .output title="output" }
SEQUENCE  TIME                  TYPE                                     ACTOR           AGENT  CORRELATION  OUTCOME
1         2026-11-28T09:06:36Z  dev.getnereus.core.installation.init.v1  local:f5198a52         3f2a9c1d     started
2         2026-11-28T09:06:36Z  dev.getnereus.core.reef.installed.v1     local:f5198a52         3f2a9c1d     succeeded
3         2026-11-28T09:06:36Z  dev.getnereus.core.reef.installed.v1     local:f5198a52         3f2a9c1d     succeeded
4         2026-11-28T09:06:36Z  dev.getnereus.core.installation.init.v1  local:f5198a52         3f2a9c1d     succeeded

Next steps:

  nereus audit journal verify
```

`--since 1d12h` keeps the entries of the last day and a half (days `d`, hours `h` and minutes `m`); `--output json` prints the lines as they are written; `--installation <id>` reads another installation's journal.

## The entry

Each line is a CloudEvent 1.0 in its JSON format, the envelope of ADR 0035 (the platform's event contract: types by Reef, kind and verb, and the extensions `correlationid`, `actor` and `sequence`), with four extension attributes:

| Attribute | What it holds |
|---|---|
| `sequence` | 1 for the first entry, then one more per line |
| `previoushash` | `sha256:` and the SHA-256 of the line before, its bytes as written, without the newline |
| `correlationid` | the run's id, the same on every entry of one `init` |
| `actor` | who ran it, in one of the forms below |

The actor's forms, as ADR 0035 sets them:

| Form | Who | Where |
|---|---|---|
| `local:<hash>` | a person on this machine with no login, the first 8 hex digits of a salted hash of user and host | every entry the journal writes |
| `user:<subject>` | a signed-in person, by their token's subject; the issuer goes in `data.actor` | the trail's hand-over entry, in `data.sentBy` |
| `nereid:<name>` | a Nereid acting on its own account | the `audit` Reef's own entries in the trail (`nereid:apseudes`) |

A person's agent is never an actor: its claimed name goes only in `data.actor.agent`, beside the person's `user:` form, until an agent has an identity of its own.

The first entry's `previoushash` is the genesis value, `sha256:` and 64 zeros. The schema version is the type's `.v1` suffix and the `dataschema`; a renamed attribute is a new version.

## What it never holds

Never a secret, a token, a header or a value. A credential is named by its identity: the kubeconfig context's name, or a signed-in person's issuer, subject and token id.

The client's version, operating system, architecture and session id go in clear.

The operating system's user and the host name go in only as SHA-256 hashes, salted with a random value made at the installation's first entry and kept in its folder, outside `audit/`, never in the journal (LGPD).

!!! note
    Whoever holds both the salt and the journal can test a guessed user or host name against its hash.

## Verify it

[`nereus audit verify`](../specs/cli/core.html#audit-verify) recomputes the trail's chain on the machine, then finds in it the last entry this machine handed over:

```bash
nereus audit verify
```

``` { .text .output title="output" }
✓ The trail's chain holds: 15 entries, head sha256:5b7a02ce
✓ The local journal's head (sequence 14, sha256:9c41e0d2) is in the trail
```

A trail with no entry fails, since nothing was verified. With no journal here to compare, `verify` warns and says why. It fails when the instance is not the installation this machine knows at that address.

The journal alone, with no Nereus API:

```bash
nereus audit journal verify
```

``` { .text .output title="output" }
✓ Verified 4 entries of ~/.local/state/nereus/installations/0b5a3f2e-8c1d-4e7f-9a2b-3c4d5e6f7a8b/audit/journal.jsonl: the chain is whole, its head is sha256:ea72889cd7ff.

Next steps:

  nereus audit journal list
```

After a byte of entry 2 changed, it names the first broken entry and exits 1; a line removed or two lines swapped are named the same way (`Entry 2 is missing`, `Entry 2 is out of place`):

``` { .text .output title="output" }
✗ Entry 2 does not match the hash entry 3 carries: the journal was changed after it was written; check: nereus audit journal list --installation 0b5a3f2e-8c1d-4e7f-9a2b-3c4d5e6f7a8b --output json
```

## Handed over at login

At the end of `nereus login`, the CLI hands the journal over to the `audit` Reef's Nereid through the Nereus API, in batches of at most 1 MiB ([#2406](https://github.com/getnereus/nereus/issues/2406), ADR 0033).

It keeps the last sequence acknowledged and its hash in `watermark.json` beside the journal, and resumes from it:

```text
✓ Audit journal handed over: 4 entries sent
```

The trail records the hand-over in an entry of its own, which names who sent it: `data.sentBy` is `user:<subject>` and `data.actor` holds the person's `type`, `issuer` and `subject` ([#2516](https://github.com/getnereus/nereus/issues/2516)).

That form needs the toggle `handover-actor-v2` on ([Feature toggles](feature-toggles.md)). With it off, the API sends `<issuer>#<subject>` and the entry has no `data.actor`.

Entries handed over before keep `<issuer>#<subject>` in `data.sentBy`, with no `data.actor`: the chain is immutable, and `verify` reads neither field, so both forms verify.

`nereus audit list` and `nereus audit verify` never hand anything over. A hand-over that failed is tried again by the next `nereus login`, or now:

```bash
nereus audit journal handover
```

`--dry-run` says how many entries would be sent, and sends none. A journal bound to another instance is refused.

A `nereus init` run again while signed in to the same installation hands its entries over when it ends.

## Each write through the API

Each write through the Nereus API adds two events to the trail: `requested` before the write, then its outcome ([#2508](https://github.com/getnereus/nereus/issues/2508), ADR 0035). The API stamps the request's correlation id on the object it writes, as the annotation `getnereus.dev/correlation-id`:

```text
$ NEREUS_AGENT=ploto nereus secrets apply --from-file app.yaml
✓ secrets/vaults/default/secrets/app created

$ nereus audit list
WHEN (-03:00)   WHO             AGENT  ACTION   OBJECT      OUTCOME
12-01 07:14:03  ana             ploto  apply    secret/app  requested
12-01 07:14:03  ana             ploto  apply    secret/app  written
12-01 07:14:05  nereid:openbao  -      applied  secret/app  -
```

The actor is always the person. `NEREUS_AGENT`, which an agent's launcher sets, names the agent as a claim beside them. The CLI sends one correlation id per command, with its version, system and session; `--output json` prints it.

A write whose `requested` event the audit's Queue does not take is refused with `503 AuditUnavailable`, and nothing is written. A dry run emits nothing.

The outcome's `data.outcome` is `written`, `held`, `refused`, `errored`, or `unchanged` when the request wrote nothing: an apply of the same object, or a usage reading not taken (types `….unchanged.v1` and `….kept.v1`, [#3764](https://github.com/getnereus/nereus/issues/3764), ADR 0035).

A request that left its own object as it was and wrote another beside it has the type `….unchanged.v1`, the outcome `written` and `data.beside` set to `true`.

An `unchanged` or `kept` type with the outcome `written` and no `beside` is an event published before #3764: a `kept` one wrote nothing, an `unchanged` one may have written beside its object.

The API also writes the status of the core Nereid, `nereids/core`, with no request behind it. That write emits the same two events, with the actor `nereid:core` and `data.subresource` set to `status` ([#2672](https://github.com/getnereus/nereus/issues/2672)).

So is a write while the API has no Writer `api-audit`'s credential yet; `nereus doctor` names it in its `audit` row ([#2553](https://github.com/getnereus/nereus/issues/2553)).

```text
$ nereus secrets create demo --from-literal key=value
✗ the audit cannot record this write: the API has no Writer's credential yet (503)
  fix  nereus doctor
```

The API's `GET /metrics` counts every write it began with no event: `nereus_api_writes_unaudited_total{reason="toggle_off|no_credential|no_kind"}`.

The events are switched by the feature toggle `api-write-events`, off by default ([#2531](https://github.com/getnereus/nereus/issues/2531)): switched off, a write emits nothing and carries no correlation id.

While a write runs, every Kubernetes call the API makes for it carries the header `Audit-ID` ([#2622](https://github.com/getnereus/nereus/issues/2622)). Its value is the write's audit id, a uuid4 the API makes per write, and the write's events carry it in `data.auditid`.

The API server keeps that header as the audit Event's `auditID`, at every level and verb. Path B's events then join the trail's `data.auditid`, deletes and Secrets included.

The audit id is never the correlation id: a client chooses that one and can send it on two writes, which would make their `auditID`s collide.

An event's `subject` and `data.name` are the object's `metadata.name`. For a kind with ids, such as an Organization or a Project, that is its id, which stays the same across a rename ([ADR 0039](../adr/0039-object-identity.md), [#2803](https://github.com/getnereus/nereus/issues/2803)).

The outcome of a write on such an object adds `data.named`, its NAME and its path at the time of the event: `{"name": "web", "path": "acme/web"}`. Without a path from the tenancy tree, it keeps the NAME alone.

A delete takes the NAME from the object as the API read it just before deleting it. The `requested` event of a create by NAME still names the NAME, because the id is drawn only after it.

The Nereid that applies the object then emits `applied`, once per generation, with the same correlation id: the openbao Nereid for a Secret, once it is stored ([#2509](https://github.com/getnereus/nereus/issues/2509)).

It is switched by the toggle `nereid-applied-events`, off by default. A publish that fails is tried again on the next pass and never holds the Secret back.

A change made outside the API, a `kubectl edit`, has no correlation id ([#2543](https://github.com/getnereus/nereus/issues/2543)). The object keeps the last request's annotation, so the Nereid reads its `managedFields`: the id counts only when the API's write (`nereus-api`) made the spec.

euagore follows the same rule for the status transitions it publishes on `events-<reef>` ([#2546](https://github.com/getnereus/nereus/issues/2546)): the `ready` of a generation a `kubectl edit` made carries no correlation id.

A `deleted` never carries one, since the API stamps nothing on a delete and the annotation names the last write, not the request that deleted.

Who made such a change is in the Kubernetes audit log, not in the trail:

```text
$ kubectl -n team-a edit secret.secrets.getnereus.dev app
$ nereus audit list
WHEN (-03:00)   WHO             ACTION   OBJECT             OUTCOME
12-01 07:14:05  nereid:openbao  applied  secret/team-a/app  -
12-01 07:20:41  nereid:openbao  applied  secret/team-a/app  -
```

## What it does not prove yet

The chain shows a change in the middle of the file. It does not stop whoever owns the machine from rewriting the whole file, or from changing the last line before the hand-over holds its hash on both sides.

The proof against that is the journey's next steps ([#2173](https://github.com/getnereus/nereus/issues/2173)): the `audit` Reef's Nereids taking the journal over ([#2386](https://github.com/getnereus/nereus/issues/2386)), WORM storage and signed checkpoints.

Each append takes an exclusive lock on the file: a second run that cannot take it within 5 seconds fails and says so, and never writes out of order.
