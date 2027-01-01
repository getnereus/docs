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
| `ACTION` | what was asked: `create`, `apply`, `delete`, or `read` for a data Product's data |
| `OBJECT` | `<kind>/<name>`, with the path of an object that has one: `project/acme/web` |
| `OUTCOME` | how it ended |
| `DETAIL` | what a [read of data](#each-read-of-a-data-products-data) was of; shown only when a row has one |

| `WHO` | Who |
|---|---|
| `ana` | a `User`, on the platform's word: a name alone is always one |
| `user:11111111` | a signed-in person you may not read the name of, or with no `User` |
| `user:11111111@id.example.com` | the same, when two issuers give the same subject |
| `nereid:openbao` | a Nereid |
| `local:f5198a52` | a person with no login, from a machine's journal |
| `user:11111111?`, `ana?` | a claim: the platform does not vouch for it |

A person is shown by name only when the Nereus API itself wrote the event; from any other source, the id is shown with `?`. Entries written before [#3829](https://github.com/getnereus/nereus/issues/3829) show the id with `?` too.

One row per entry: a write has its `requested`, then its outcome; a read of data has one row. Nothing is hidden by default.

The period is when the trail wrote the entry. An event that reached it late, after an outage or from a wrong clock, is shown with its own, older `WHEN`.

`--only-changes` leaves out `requested`, `started`, `unchanged` and `read`, and keeps what changed something or failed: `written`, `succeeded`, `held`, `refused`, `errored`, `failed`.

`--output json` prints the trail's lines as they are written, and the period on stderr. On a terminal, `json` escapes control characters as `\uXXXX`, here and in `nereus audit journal list`; redirected, it gives the bytes as stored.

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

`--dry-run` says how many entries would be sent, and sends none. A journal that is not this instance's is refused: [what ties an address](#what-ties-an-address-to-an-installation).

A `nereus init` run again while signed in to the same installation hands its entries over when it ends.

## The workspace journal

A run of `nereus build` or `nereus test` goes to the trail only when the instance signed in to knows the component ([#3756](https://github.com/getnereus/nereus/issues/3756)):

```text
✓ Runs recorded in the audit trail: 1 entry sent, head sha256:9c41e0d2
```

It knows it by the checkout's git remote, compared with what you may list:

| What names the remote | What it ties |
|---|---|
| a Project's `spec.repository` | every component of the checkout |
| a Workload's `spec.source.repository` | the component with its name or its `source.path` |

Any other run stays in the workspace journal, chained the same way and never sent, and the verb says why:

```text
- Kept in this machine's workspace journal, not in the audit trail: web: no Project or Workload you can read on this instance names this checkout's repository; it stays here for good, never sent later; see: nereus audit journal list --installation 7d1f0c52-3b9e-4a68-8f0d-2c6e5b4a3f19
```

So does a run made signed out, which never waits for a login, one with no answer from the instance, one at an address this machine did not sign in to, or one in a checkout with no remote.

`nereus audit journal list` and `verify` print the command that reads it:

```text
- Runs of build, test and deploy kept on this machine only: nereus audit journal list --installation 7d1f0c52-3b9e-4a68-8f0d-2c6e5b4a3f19
```

An https and an ssh remote of one repository match by host and path, without the user, the port and `.git`. These forms do not match, and the run stays here:

| Host | Forms that differ |
|---|---|
| Bitbucket Server | `ssh://<host>:7999/<project>/<repository>` and `https://<host>/scm/<project>/<repository>` |
| Azure DevOps | `v3/<organization>/<project>/<repository>` by ssh and `<organization>/<project>/_git/<repository>` by https |
| any | a host with `www.` and without it |

Declare in the Project the form `git remote -v` prints.

### A deploy

A `nereus deploy` changes the instance, so it goes to the trail of the instance it reaches, from any folder.

Each run asks the instance which installation it is, and that answer decides where the line goes:

| The instance in use | What `nereus deploy` does |
|---|---|
| says an installation this machine signed in to at that address | deploys, records in that installation's journal, hands it over |
| names none to you: you are not an admin | deploys, and keeps the line on this machine, saying why unless the API recorded the deploy |
| cannot be asked: no answer, an error, no installation Reef, no single installation named | refuses |
| says an installation this machine did not sign in to there | refuses, and `nereus login` ties it |

It is refused before it changes anything:

```text
✗ nothing was deployed: this machine did not sign in to installation 0b5a3f2e-8c1d-4e7f-9a2b-3c4d5e6f7a8b at http://localhost:8081; a deploy that cannot be recorded is not made

Next steps:

  nereus login
```

So is a deploy whose journal cannot take the line: one that is not a file, not read whole, cut short, not writable, locked by another run, or with a watermark of another installation.

The Nereus API records every deploy itself, whoever makes it, by `nereus deploy` or `nereus workload deploy` ([#3830](https://github.com/getnereus/nereus/issues/3830)):

```text
✓ delivery/deliveries/web-dev created
✓ Recorded in the audit trail by the Nereus API
```

The line of `nereus deploy` is the deploy's proof, with the checkout and the commit. Its `data.auditid` is the one of the API's events, so `nereus audit list` shows the deploy once, and `--output json` both entries.

Where the API records nothing, with no audit Reef, its audit switched off or not answering, the CLI says so. The API takes a hand-over from admins only, so anyone else's record then stays here:

```text
- Kept in this machine's workspace journal, not in the audit trail: web: this instance did not let you read which installation it is, and it takes a record in its audit trail only from an admin; it stays here for good, never sent later; see: nereus audit journal list --installation 7d1f0c52-3b9e-4a68-8f0d-2c6e5b4a3f19
```

A `build` or a `test` asks the same question first, and stays on this machine in each of the last three cases.

### What ties an address to an installation

`nereus login` and `nereus audit journal handover` tie the address in use to the installation the instance says it is. `nereus init` ties the address it gives its instance. A verb never does.

An installation has one tied address at a time: a new tie moves it.

| On this machine | The login ties the address when |
|---|---|
| no journal of that installation | always: there is nothing to hand, and the tie moves |
| a journal handed over before | the instance's trail holds the last entry this machine handed over |
| a journal never handed over | it is the last init's, and the installation is tied to no other address |

So an instance whose address changed, a port-forward's new port or `localhost` for `127.0.0.1`, is tied by a `nereus login` at the new one once something of its journal was handed over, or with no journal here.

A journal never handed over and tied to another address stays, and the login names the ways out:

```text
! the audit journal of installation 0b5a3f2e-8c1d-4e7f-9a2b-3c4d5e6f7a8b stays on this machine: nothing of it was handed over yet to tell this instance by, and this machine ties it to http://localhost:8080, not to http://127.0.0.1:8080; hand it over at http://localhost:8080 if that address still answers (nereus audit journal handover), else run that installation's init again on this machine, or move ~/.local/state/nereus/installations/0b5a3f2e-8c1d-4e7f-9a2b-3c4d5e6f7a8b away and sign in again: its lines stay in the folder you moved
```

The verb asks the instance again right before the hand-over, and sends nothing to one that became another installation meanwhile.

A person who reads the Installation and is not an admin has the hand-over refused, and the line stays:

```text
! this instance takes a record in its audit trail only from an admin: it stays in this machine's journal of installation 0b5a3f2e-8c1d-4e7f-9a2b-3c4d5e6f7a8b
```

A cluster made again at the same address is another installation: the next deploy is refused, and a login ties the address to the new one.

An instance that says it is an installation whose journal is not its own gets nothing, and the login says why:

```text
! this instance's audit log does not hold entry 14 of the audit journal of installation 0b5a3f2e-8c1d-4e7f-9a2b-3c4d5e6f7a8b, which this machine handed over: the journal is another instance's and stays on this machine
```

A `build` or a `test` of an unrelated folder that an older CLI left in an installation's journal, not handed over yet, is still sent at the next login: a journal is handed over whole.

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

A write whose `requested` event the audit's Queue does not store, one it answers as a repeat included, is refused with `503 AuditUnavailable`, and nothing is written. A dry run emits nothing.

The outcome's `data.outcome` is `written`, `held`, `refused`, `errored`, or `unchanged` when the request wrote nothing: an apply of the same object, or a usage reading not taken (types `….unchanged.v1` and `….kept.v1`, [#3764](https://github.com/getnereus/nereus/issues/3764), ADR 0035).

A request that left its own object as it was and wrote another beside it has the type `….unchanged.v1`, the outcome `written` and `data.beside` set to `true`.

An approval's `….approval.approved.v1`, with the outcome `written`, names in `data.target` the object that stands from then on, by its `reef`, `kind` and `name` ([#4854](https://github.com/getnereus/nereus/issues/4854)). That object's own create said `held`.

An `unchanged` or `kept` type with the outcome `written` and no `beside` is an event published before #3764: a `kept` one wrote nothing, an `unchanged` one may have written beside its object.

The API also writes the status of the core Nereid, `nereids/core`, with no request behind it. That write emits the same two events, with the actor `nereid:core` and `data.subresource` set to `status` ([#2672](https://github.com/getnereus/nereus/issues/2672)).

So is a write while the API has no Writer `api-audit`'s credential; `nereus doctor` names it in its `audit` row ([#2553](https://github.com/getnereus/nereus/issues/2553)).

```text
$ nereus secrets create demo --from-literal key=value
✗ the audit cannot record this write: the API has no Writer's credential (503)
  fix  nereus doctor
```

The API's `GET /metrics` counts every write, and every read of data, it began with no event: `nereus_api_writes_unaudited_total{reason="not_active|no_credential|no_kind"}`.

The audit goes on by itself once the API holds that credential ([#3830](https://github.com/getnereus/nereus/issues/3830)), and then it is on for good ([#3900](https://github.com/getnereus/nereus/issues/3900)): the API marks the `Installation`, and nothing turns it off.

```text
$ kubectl --namespace nereus-system patch installation acme --type merge --patch '{"spec":{"audited":false}}'
The Installation "acme" is invalid: <nil>: Invalid value: "object": the audit is on for good: it cannot be turned off
```

Before that, on a new installation or one with no audit Queue, a write goes on with no event, counted as `not_active`, and `nereus doctor` warns.

The Queue drops no event by its age: one waits there until the trail takes it. How long the trail is kept is another setting, the param `retention` of nemertes's Mandate (`5y`, for example).

There is no emergency exit. With NATS down, the Queue full or the credential gone, writes through the API answer 503 until someone repairs it with the kubeconfig.

The API's own writes with no request behind them, the core Nereid's status and the alerts' Notifications, go on without the credential, counted.

The API refuses with 409 to remove what the audit rests on, or to change the Queue:

- the audit and messaging Reefs
- the Queue `audit` and its Project
- the Mandate the Queue goes through, its Nereid, its match and its param `jetstream`
- the audit Reef's default Mandate and its Nereid; make another Mandate the default first

```text
$ nereus mandate delete nats
✗ mandate nats cannot be deleted: the audit of this installation is on for good, and its Queue audit goes through it. Nothing was changed.
```

The limit: a cluster admin can still delete the `Installation` or its kind's rule with `kubectl`. An API that is running stays active then, and marks an `Installation` made again.

While a write runs, every Kubernetes call the API makes for it carries the header `Audit-ID` ([#2622](https://github.com/getnereus/nereus/issues/2622)). Its value is the write's audit id, a uuid4 the API makes per write, and the write's events carry it in `data.auditid`.

The API server keeps that header as the audit Event's `auditID`, at every level and verb. Path B's events then join the trail's `data.auditid`, deletes and Secrets included.

The audit id is never the correlation id: a client chooses that one and can send it on two writes, which would make their `auditID`s collide.

An event's `subject` and `data.name` are the object's `metadata.name`. For a kind with ids, such as an Organization or a Project, that is its id, which stays the same across a rename ([ADR 0039](../adr/0039-object-identity.md), [#2803](https://github.com/getnereus/nereus/issues/2803)).

The outcome of a write on such an object adds `data.named`, its NAME and its path at the time of the event: `{"name": "web", "path": "acme/web"}`. Without a path from the tenancy tree, it keeps the NAME alone.

A delete takes the NAME from the object as the API read it just before deleting it. The `requested` event of a create by NAME still names the NAME, because the id is drawn only after it.

The Nereid that applies the object then emits `applied`, once per generation, with the same correlation id: the openbao Nereid for a Secret, once it is stored ([#2509](https://github.com/getnereus/nereus/issues/2509)).

It is switched by the toggle `nereid-applied-events`, off by default. A publish that fails is tried again on the next pass and never holds the Secret back.

A change made outside the API, a `kubectl edit`, has no correlation id ([#2543](https://github.com/getnereus/nereus/issues/2543)). The object keeps the last request's annotation, so the Nereid reads its `managedFields`: the id counts only when the API's write (`nereus-api`) made the spec.

Only the API can write under that name ([#4033](https://github.com/getnereus/nereus/issues/4033)). On every object of the platform's own groups, the admission policy `core-field-manager` refuses it to anybody else, the cluster's administrators included:

```text
$ kubectl patch environment env-1 --type merge --patch "$CHANGE" \
    --field-manager nereus-api
... denied request: Only the Nereus API writes as the field manager
nereus-api, the name that says a change went through it (#4033): ...
```

| Who else writes | What the policy does |
|---|---|
| Declares `nereus-api`, on a status or a dry run too | Refuses |
| Declares no name, and its User-Agent is `nereus-api` | Refuses |
| Adds a `nereus-api` entry to `managedFields`, or changes one | Refuses |
| Takes a field the API wrote, under its own name | Passes: the API's entry loses that field |
| Deletes the object, or writes one of Kubernetes' own kinds | Passes: not in the policy |

What the name proves: the API made that write, for an entry written since the policy is in force and with no `subresource`. An entry from before an upgrade stays as it was, whoever wrote it.

What it does not prove: that the spec is still what the API wrote. Whoever may write the object without the API can change it, or the correlation id on it, and leave the API's entry the newest.

The correlation id is then a lead, not evidence: the Kubernetes audit log is the record. An administrator of the cluster can also lift the policy.

The scale of an object (`/scale`) is outside the guarantee: Kubernetes shows a policy no `managedFields` there. Such an entry carries `subresource: scale`, and nothing in Nereus counts it.

No kind of the platform has a scale today.

A restored object keeps no entry of the API's: its next `applied` has no correlation id until the API writes it again.

Take `managedFields` out of the copy first. A restore that sends the saved entries, or puts them back later, can be refused.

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


## Each read of a data Product's data

Each run of a fixed query and each page of a Table's rows adds one event to the trail, granted or refused ([#4285](https://github.com/getnereus/nereus/issues/4285)). It is the same for the CLI, an MCP tool and a machine's token:

```text
$ nereus audit list
WHEN (-03:00)   WHO  ACTION  OBJECT          OUTCOME  DETAIL
12-26 09:12:40  ana  read    product/checks  read     table check_runs, 100 rows, access ana-checks
12-26 09:13:05  bia  read    product/checks  refused  table check_runs, AccessRequired
```

| Type | `data.outcome` | When |
|---|---|---|
| `dev.getnereus.data.product.read.v1` | `read` | the data was given |
| `dev.getnereus.data.product.refused.v1` | `refused` | the read was refused (4xx) |
| `dev.getnereus.data.product.errored.v1` | `errored` | the read failed (5xx, or an error) |

`subject` and `data.name` are the Product. `data.read` says what was read:

| Field of `data.read` | What it says |
|---|---|
| `table`, or `query` | the contract's table, or the fixed query |
| `access` | the Access it was read with |
| `rows` | how many rows were given |
| `reason` | the code of a refusal or a failure: `AccessRequired`, `BadCursor`, `NotReady` |

No event holds a row's value, a parameter or a cursor. A table or a query the Product does not have is a text the client sent, so it is left out.

A refusal made before the read begins, such as a machine with no right to `data/rows`, names the Product alone, with no `data.read`.

The event is published once the answer is known and before it goes out. When the audit's Queue does not take it, the read answers `503 AuditUnavailable` and no data goes out.

A refusal stays a refusal then, and its lost event is in the API's log.

Before the audit is active, on a new installation, a read goes on with no event and is counted as `not_active`, as a write is.

These leave no event:

- a request with no valid token, which names nobody
- an MCP call refused before it reaches the API's route: a tool not offered to the caller, or a wrong argument
- the page of no row (`limit=0`) a screen asks for to know whether the Access still stands, unless it is refused
- the live events of `nereus data event list`
- a read made in the store itself, with an Access's own credential

## What it does not prove yet

The chain shows a change in the middle of the file. It does not stop whoever owns the machine from rewriting the whole file, or from changing the last line before the hand-over holds its hash on both sides.

The proof against that is the journey's next steps ([#2173](https://github.com/getnereus/nereus/issues/2173)): the `audit` Reef's Nereids taking the journal over ([#2386](https://github.com/getnereus/nereus/issues/2386)), WORM storage and signed checkpoints.

Each append takes an exclusive lock on the file: a second run that cannot take it within 5 seconds fails and says so, and never writes out of order.
