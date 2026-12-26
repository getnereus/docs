# 0035. The platform's event contract: CloudEvents 1.0, types by Reef, kind and verb, and the extensions correlationid, actor and sequence

!!! note "In short"
    Every event Nereus writes is a CloudEvent 1.0 of type `dev.getnereus.<reef>.<kind>.<verb>.v1`, with three extensions: `correlationid`, `actor` and `sequence`. It replaces ADR 0019's CloudEvents sentence. Status: Accepted (2026-12-01).

**Status:** Accepted (2026-12-01)

## Context

Three producers already write CloudEvents, with no ADR behind them:

| Producer | Where | What it writes |
|---|---|---|
| The CLI's audit journal | `cli/src/nereus/audit.py`, [The audit journal](../reference/audit-journal.md) (#2385) | one CloudEvent per line of a hash-chained JSON Lines file, from `nereus init` on |
| apseudes, the `audit` Reef's permissive Nereid | `controllers/apseudes/` (ADR 0033, #2386) | the trail: the journal's lines handed over, then its own entries |
| euagore, the emitter of status transitions | `controllers/euagore/` (#2456) | a Reef's objects' `status.phase` changes, on the Topic `events-<reef>` |

The Nereus API's event per write (#2508) and a Nereid's `applied` (#2509) need the same contract before their first line of code. ADR 0019 still says `dev.getnereus.messaging.<kind>.created.v1` with an extension `thread`.

**Origin:** the owner's decisions of 2026-11-23 (decision 3) and 2026-11-28 (decisions 4, 7 and 8) on the journey #2173 (observable and auditable Nereids), and the owner's word on #2387 (one Topic per Reef, filtered by `type`); drafted for #2506. Raw data in Drive `#pontos/raw/2026-11-23/`, `#pontos/raw/2026-11-28/` and `#pontos/raw/2026-11-30/`.

## Decision

**Every event is a CloudEvent 1.0 in its JSON format.** The attributes below are the contract; each producer that differs today changes to it (the table at the end of this section).

### The attributes

| Attribute | Rule | Example |
|---|---|---|
| `specversion` | `1.0` | `1.0` |
| `id` | unique within its `source`; on NATS it is also the header `Nats-Msg-Id` | `5f0c2a9e-7b1d-4c3e-9a8f-2d6b1e0c4a7f.48213` |
| `source` | a URI-reference naming the scope its `sequence` counts in | `//secrets.getnereus.dev/namespaces/team-a/secrets/db-password` |
| `type` | `dev.getnereus.<reef>.<kind>.<verb>.v1` | `dev.getnereus.secrets.secret.ready.v1` |
| `subject` | the object the event is about: `<namespace>/<name>`, or `<name>` when cluster-scoped | `team-a/db-password` |
| `time` | RFC 3339 in UTC, the moment of the occurrence, not of the publish | `2026-11-30T14:02:11Z` |
| `datacontenttype` | `application/json` | `application/json` |
| `dataschema` | optional; when present, `https://getnereus.dev/schemas/<name>/v<n>` | `https://getnereus.dev/schemas/audit/v1` |
| `data` | the facts, never a secret (below) | `{"name": "db-password", "phase": "Ready", ...}` |

**The type.** `<reef>` is the Reef's name (`core` for the core), `<kind>` its kind in lowercase and singular (`secret`, `installation`, `trail`), `<verb>` what happened, in one lowercase word (`installed`, `ready`, `applied`, `handedover`). The suffix `.v1` is the schema version: a renamed or retyped attribute is a new version. The three producers already follow it.

**Status verbs come from the phases.** A status transition's verb is the lowercase `status.phase` it reached, taken from the Nereid contract's list of phases (`nereid.contract.PHASES`, from #2496: Pending, Ready, Failed, Rejected, Expired, so `pending`, `ready`, `failed`, `rejected`, `expired`), plus `deleted` from the watch. A phase added to the contract adds its verb; no producer keeps a list of its own.

### The extensions

CloudEvents extension names are lowercase letters and digits, at most 20 characters; the three below follow it.

**`correlationid`** (String) ties together the events of one request or run, as ADR 0019's `thread` did; `thread` is renamed. The CLI writes its run's id; the Nereus API stamps it on the object it writes (#2508), and every later event of that object carries it: a Nereid's `applied` (#2509), euagore's transitions. An event no request caused (a resync, a timer) has none.

```json
"correlationid": "9b2f6c1e-4d3a-4f8b-a1c7-0e5d9f3b2a68"
```

**`actor`** (String) is who caused the occurrence, as `<form>:<id>` (owner, 2026-12-01, #2506's question 1):

| Form | Who | Example |
|---|---|---|
| `user:<subject>` | a signed-in person, by the subject of their token; the issuer and the token id go in `data.actor` | `user:<sub8>` |
| `user:<subject>`, with `data.actor.machine` | a Machine's token (ADR 0032) acting for its User: that User's subject, the Machine named in `data.actor.machine` (owner, 2026-12-01, #2508) | `user:<sub8>` |
| `agent:<claimed name>` | never alone: a person's agent, in `data.actor.agent` beside `user:`, since an agent stays a claim until it has an identity of its own (#2042) | `agent:ploto` |
| `nereid:<name>` | a Nereid acting on its own account | `nereid:apseudes` |
| `local:<hash>` | a person on the machine with no login, the first 8 hex digits of a salted hash of user and host, as the journal writes | `local:f5198a52` |

The actor is the person, never the agent: a claimed name cannot take a person's place in the trail, and never a Machine: a machine's token is its User's act, so the trail names the User and keeps the Machine beside them. A status transition's actor is the Nereid that wrote the status (`status.nereid`).

```json
"actor": "user:<sub8>",
"data": {"actor": {"type": "person", "issuer": "https://login.example.com", "subject": "<sub8>", "tokenId": "<jti8>", "agent": "agent:ploto"}}
```

**`sequence`** (Integer, a JSON number) counts the events of one `source`: 1 for the first, then one more each, with no gap (owner, 2026-12-01, #2506's question 2: per `source`, not per `source` and `subject`). A consumer finds a gap per `source`. A producer that serves many objects gives each its own `source` (euagore: one per object), so its sequence needs no counter shared between replicas.

```json
"sequence": 3
```

The Nereus API's events take `//~api.<domain>/<reef>/<pod>` (#2508, #3829): one `source` per Reef and replica, so each replica counts its own sequence with no counter shared, and `id` is `<pod>.<boot>.<n>.<random>` (#3849), n counted across the replica's sources and `<random>` 128 bits drawn for each event, in hexadecimal. No two events share a `Nats-Msg-Id` in the audit's one stream, and no id can be derived from another one.

In a hash-chained file (the journal, the trail), `sequence` is the line's place in the chain and travels with `previoushash`, the SHA-256 of the line before; the trail begins with the journal's lines, unchanged. An event from another source enters a chain wrapped (apseudes's `carried`, its bytes in `data.line`), never with its own `sequence` rewritten. `previoushash` belongs to chained files only, never to an event on NATS.

### Identity, versions and what an event never holds

**`id` is also `Nats-Msg-Id`.** A producer that may publish the same event twice (two replicas, a retry, a resync) computes `id` from the object, so JetStream stores it once: euagore uses `<uid>.<resourceVersion>`. A single writer appending under a lock (the journal) may use a random UUID.

**The Nereus API takes an event as stored only when the Queue stored that event** (#3849). A repeat answered on the first attempt is a failure: a `requested` refuses its write with 503, an outcome is logged as lost and not tried again. A repeat answered to a retry is the event an earlier attempt stored, so a retry stays idempotent.

A consumer reads `id` as an opaque string. The API's events stored before #3849 keep their `<pod>.<boot>.<n>`, and the other producers keep their own forms.

**The `resourceVersion`.** An event about a Kubernetes object carries the object's `metadata.resourceVersion` in `data.resourceVersion`, next to `data.name` and `data.namespace`, so a consumer reads the object at that version or knows it saw a later one. An object's own version (a Secret's `status.version`) stays in `data.version`.

**Never a secret, never a value.** No token, header, password, key's name, `location` or condition `message`; a credential is named by its identity (an issuer, a subject, a token id), as ADR 0033 says. An event of a Secret carries its name, phase and version only (decision 8 of 2026-11-28).

**No personal data the audit does not need** (LGPD, decision 7 of 2026-11-28). In clear: the client's version, operating system, architecture and session id, the IP the entrance sees. The operating system's user and the host name go in only as SHA-256 hashes salted with the installation's salt, which never enters an event or the trail. Never an e-mail or a person's name; a person is their token's subject.

### The outcomes of the Nereus API's writes

`data.outcome` says how the request ended, and the type's verb what was asked or answered; `requested` has none ([#3764](https://github.com/getnereus/nereus/issues/3764), owner, 2026-12-22).

| `data.outcome` | The request |
|---|---|
| `written` | answered, and wrote |
| `held` | answered, its create held by a Gate (ADR 0031) |
| `unchanged` | answered that its object stays as it was, and no call it sent to Kubernetes wrote; the verb stays the result's word, `unchanged` or `kept` (a usage reading not taken) |
| `refused` | refused (4xx) |
| `errored` | failed (5xx, or an error) |

The answer is about the request's own object, so the API decides from every call the request sent, to any API group. A create, patch, delete or replace beside that object makes the request `written`: a creator's label cleared on a node, a RoleBinding made again, a status.

These calls wrote nothing: a read, a dry run, an access or token review, a call Kubernetes refused (4xx), and a replace answered with the `resourceVersion` it sent. When the API cannot tell (no answer, a 5xx), the outcome is `written`.

`nereus audit compare` matches the calls of a request that left its object unchanged by Audit-ID alone, and never counts it as trail-only.

A `written` outcome whose type says `unchanged` or `kept` carries `data.beside: true`, and no other event has the field. An `unchanged` or `kept` type with the outcome `written` and no `beside` is an event published before #3764: a `kept` one wrote nothing, an `unchanged` one may have written beside its object.

### The outcomes of a read of data

A read of a data Product's data through the Nereus API, a run of a fixed query or a page of a Table's rows, emits one event and no `requested`, since a read changes nothing ([#4285](https://github.com/getnereus/nereus/issues/4285)). Its types are `dev.getnereus.data.product.<verb>.v1`, its subject the Product.

| Verb and `data.outcome` | The read |
|---|---|
| `read` | answered with the data |
| `refused` | refused (4xx) |
| `errored` | failed (5xx, or an error) |

`data.read` holds `table` or `query`, `access`, `rows` (a count) and, for a refusal or a failure, `reason` (its code). It never holds a value, a parameter or a cursor, nor a table or a query the client sent that the Product does not have. A table whose name no table can have is left out.

The Product is the exception: a refused read keeps any well-shaped Product name the caller asked for, whether or not there is one, as a refused write does. There is no limit per `User`.

The event is published before the answer goes out: one the Queue does not store refuses the read with 503. It is tried once, for at most 3 seconds. With the audit not active yet, the read goes on and is counted, as a write is.

### Three retentions

| Retention | Where | How long | What it is for |
|---|---|---|---|
| The stream's buffer | NATS: `topic-events-<reef>`; the audit's Queue, `queue-audit` (#2507) | a Topic's `spec.maxAge`, 7 days for `events-<reef>` (#2495); the audit stream sized for a 60 h unattended outage (#2175), with no age limit (#3900) | carrying events; not a record |
| The trail | the `audit` Reef's `Trail` (ADR 0033) | `Trail.spec`: kept forever by the permissive Nereid, enforced on write-once storage by the strict one, extended by a `Hold` | the immutable record |
| The live view | the Nereus API and the portal (decision 4 of 2026-11-23) | the API's own window, decided with the live view | showing what happens now |

The three are set apart: shortening the buffer never shortens the trail, and the live view is never an audit source.

### The subjects on NATS

**One Topic per Reef, `events-<reef>`, filtered by `type`** (owner, 2026-11-28, #2387). A Topic's stream holds `topics.<topic>` and the tree under it (#2452); an event goes on `topics.events-<reef>.<kind>.<verb>.<namespace>.<name>`, so a filter by subject is a filter by `type` and object:

```text
topics.events-secrets.secret.ready.team-a.db-password
topics.events-secrets.secret.>          # every event of the kind Secret
topics.events-secrets.*.failed.>        # every failure in the Reef
```

**The audit stream is the Queue `audit` of the messaging Reef, its subjects `queues.audit.<reef>.<kind>`** (owner, 2026-12-01, #2507): the audit Reef asks the messaging Reef for a Queue, never NATS by name; its stream `queue-audit` captures `queues.audit` and the tree under it, as a Topic's (#2452), lives in the audit Reef's own NATS account (owner the Project `audit`, `access: owner`), so it overlaps no other stream, and a producer's permission names its own Reef only (the `Writer` of cut 2). apseudes carries each event as `carried` once its `source` names the Reef of its subject, and tells a repeat by its `source` and `id`. A repeat of a `source` and `id` whose bytes differ from the event carried is written as a `conflict` entry with both digests, then acknowledged, never dropped silently (owner, 2026-12-01, #2507).

**The Nereus API publishes on `queues.audit.~api.<reef>.<kind>`** (#3829). `~` is not valid in a Writer's subject, so only `api-audit`, on `*`, reaches it. A reader takes a `user:` actor as the platform's word only from that subject, which the trail keeps in `data.event.subject`; from any other it is a claim.

### Checked against nats-server 2.15.2

Read in the server's code at the tag `v2.15.2` (`server/stream.go`, `server/accounts.go`, `server/client.go`):

- **Subject overlap is refused per account.** Creating a stream checks its subjects against every other stream of the same JetStream account (`jsAccount.subjectsOverlap`, `SubjectsCollide`) and fails with error 10065, "subjects overlap with an existing stream". Streams in different accounts never collide, so the audit stream in its own account (decision 2 of 2026-11-23) may name any subject.
- **A message carries no auth context of its publisher.** The server adds `Nats-Request-Info` (the client's info) only when a message crosses accounts through a service import, and JetStream removes that header before storing a message. The `actor` is the producer's own statement; what makes it trustworthy is that only the producer's user may publish on its subjects (`controllers/nats/access.py`).
- **`republish` is a stream's option** (`src`, `dest`, `headers_only`): once a message is stored, the stream's leader publishes it again on a core NATS subject, with the headers `Nats-Stream`, `Nats-Sequence`, `Nats-Time-Stamp`, `Nats-Subject` and `Nats-Last-Sequence`. A destination that collides with the stream's own subjects is refused as a cycle. Core NATS keeps no copy, so `republish` can feed the live view but never the trail; no stream of Nereus uses it today.
- **Deduplication by `Nats-Msg-Id` lasts the stream's duplicate window**, 2 minutes by default (`StreamDefaultDuplicatesWindow`); `controllers/nats/broker.py` sends a Queue's `duplicateWindow` (#2507: an hour for the audit's Queue) and the server's default otherwise. A repeat after the window is stored again: euagore avoids it by reading the stream's last event per subject before it publishes again.

### What each producer changes

| Producer | Today | The contract | Change |
|---|---|---|---|
| euagore | `actor` is `nereid/<name>` | `nereid:<name>` | the form of the actor |
| euagore | `sequence` is a string (`"3"`) | an Integer (`3`) | the type of the sequence; `sequence_of` reads both meanwhile |
| euagore | the `resourceVersion` only inside `id` | `data.resourceVersion` too | one field in `data` |
| euagore | no `correlationid` | the object's correlation id, once #2508 stamps it | read it from the object |
| euagore | `VERBS` lists Pending, Ready and Failed | the verbs from `nereid.contract.PHASES` | done in #2514 (#2496) |
| the Nereus API (hand-over) | `data.sentBy` is `<issuer>#<subject>` (`api/audit_handover.py`) | `user:<subject>`, the issuer in `data.actor` | the form of the actor sent to apseudes |
| the audit journal page | cites ADR 0019's envelope; lists only `local:` | cites this ADR, the actor's forms | `docs/reference/audit-journal.md` |

The CLI's journal and apseudes's own entries need no change: their types, `actor`, Integer `sequence`, `correlationid` and salted hashes already match.

### Known gaps

- **An event the gate causes has no actor yet.** A held object's `rejected` and `expired` (ADR 0031, gates and approvals) carry no `status.nereid`, so euagore omits `actor` until the gate writes it (#2505).
- **euagore's sequence starts again at 1** for an object with no event left in the 7-day stream (#2495): a consumer reads a 1 after a higher number as a new start, not as a gap.
- **A name deleted and created again starts its sequence at 1** on the same `source`, since euagore's `source` is the namespace and name, with no uid (owner, 2026-12-02, #2515): a 1 after a `deleted` is a new object, not a gap.

## Prior art

- CloudEvents 1.0 ([spec](https://github.com/cloudevents/spec/blob/main/cloudevents/spec.md), [JSON format](https://github.com/cloudevents/spec/blob/main/cloudevents/formats/json-format.md)): the envelope, the naming rule of extensions, and the Integer type (a JSON number, 32 bits).
- The CloudEvents [Sequence extension](https://github.com/cloudevents/spec/blob/main/cloudevents/extensions/sequence.md): a String compared lexicographically, padded with zeros to sort. This ADR keeps an Integer instead (owner, 2026-12-01): two producers already write it, apseudes refuses anything else, a gap is a subtraction, and the String form would need a `.v2` of the journal and break the chains already written.
- The CloudEvents [Auth Context extension](https://github.com/cloudevents/spec/blob/main/cloudevents/extensions/authcontext.md) (`authtype`, `authid`, `authclaims`): the model of `actor`, which it says is "purely informational and is not intended to secure CloudEvents"; one attribute was kept for the trail's readers.
- NATS JetStream ([nats-server](https://github.com/nats-io/nats-server) at `v2.15.2`): `Nats-Msg-Id` deduplication, `republish`, the per-account check of overlapping subjects.

## Consequences

- The API's event per write (#2508), `applied` (#2509) and the audit stream (#2507) start from one contract; a consumer reads every producer the same way.
- euagore and the hand-over's actor change (the table above), each in its own issue.
- A consumer finds a lost event by `source` and `sequence`, and a repeat by `id`.
- Once the API's audit is active, a write the API cannot audit because it holds no Writer's credential is refused with 503, as one whose `requested` the Queue does not take, and every write the API begins with no event is counted by reason (owner, 2026-12-02, #2553).
- **The API's audit activates by itself and is on for good** (owner, 2026-12-23, #3830, #3900): once the API holds the credential of the Writer `api-audit`, it marks the Installation with `spec.audited: true`, which the kind's own rule never lets go back. There is no off and no emergency exit: a write is refused with 503 while NATS is down, the audit's Queue is full or the credential is gone, until the repair with the kubeconfig. The API refuses with 409 to remove what the audit rests on. The audit's Queue has no `maxAge`: an event waits until the trail takes it, and a full Queue refuses the write; how long the trail is kept is the audit Reef's `retention`, set per installation. Its own writes with no request behind them go on without the credential, counted, and `nereus doctor` fails. This replaces the toggle `api-write-events`, which the API wrote as `on`; the API no longer patches that ConfigMap. A cluster admin can still delete the Installation or the rule.
- The trail holds no secret and only salted hashes of the machine's user and host, so it can be immutable without holding what LGPD would make it erase.
- ADR 0019's CloudEvents sentence is amended by this ADR.

## Open questions

- **Which subject names a person** when an installation trusts more than one issuer: the token's `sub` is unique only per issuer; the User's id (spec 0011) is the other candidate.
- **Names with a dot, and cluster-scoped kinds, on a subject.** A Kubernetes name may hold `.`, which adds tokens to a NATS subject and escapes a filter with `*`; a cluster-scoped object has no namespace token. Not checked against each Reef's name rules; decided before euagore watches such a kind.
- **The schemas behind `dataschema`** are not published at their URLs yet.
- **The Integer's range** (CloudEvents: 32 bits) ends at 2,147,483,647 entries per source; not reached by any sizing today (#2175).

*Proposed 2026-11-30 and accepted by the owner on 2026-12-01 (the actor's form, the sequence per `source`, the sequence as an Integer), from the owner's decisions of 2026-11-23 and 2026-11-28 on #2173 and #2387, for #2506; the NATS points read in nats-server's code at `v2.15.2`. Raw data in Drive `#pontos/raw/2026-11-23/`, `#pontos/raw/2026-11-28/` and `#pontos/raw/2026-11-30/`.*

*Amended 2026-12-22 for #3829: the Nereus API's events take a subject and a `source` of their own; the subject checked by experiment on nats-server 2.15.2.*

*Amended 2026-12-23 for #3849: the Nereus API's `id` ends in a random part, and a repeat answered on the first attempt is an event not stored.*

*Amended 2026-12-23 from the owner's decisions on #3830: the API's events go on by themselves.*

*Amended 2026-12-26 (#4285, accepted by the owner): the events of a read of data.*
