# 0020. The board Reef: a person follows the journeys and sets their priority

**Status:** Proposed (2026-12-26), on #4427 (the board Reef's spec, kinds and CLI examples), step 1 of the journey #4426 (the board Reef, the Journeys screen and github-issues).

## Intent

A person sees which journeys are going on, what each one waits for and when it may end, and says which comes first. The coordinating agents read that order before they choose their next step.

## CLI

The outputs are examples, some rows left out, as the commands print them today. `list` prints the open journeys; a closed one is read with `get`.

```text
$ nereus board journey list
PRIORITY  JOURNEY  STEPS  AGENTS     OPEN PRS  FORECAST               TITLE
1         9101     4/9    not known  2         too early to forecast  Backups restore themselves in a rehearsal every night
2         9131     5/7    not known  1         too early to forecast  Rate limits hold across every replica
3         9141     3/6    not known  1         too early to forecast  Secrets rotate with no caller noticing
5         9121     1/8    not known  1         too early to forecast  A new Reef installs with one command and no restart

$ nereus board journey get 9101
Journey:   9101
Title:     Backups restore themselves in a rehearsal every night
Priority:  1
State:     open
Steps:     4/9
Next:      9107 Compare the copy with the original
Owner:     halia
Agents:    not known
Open PRs:  2
Forecast:  too early to forecast
Read:      3m ago
URL:       https://git.example.com/example/api/issues/9101

$ nereus board item list --journey 9101
ORDER  ITEM  STATE       PULL REQUESTS  TITLE
4      9105  closed      -              Start an empty copy each night
5      9106  inProgress  9202 open      Restore the last backup into the copy
6      9107  todo        -              Compare the copy with the original
7      9108  inProgress  9203 open      Show the last rehearsal in the portal

# planned: #4438
$ nereus board journey apply --from-file priority.yaml
✓ board/journeys order configured: 9141, 9101, 9131, 9121
```

What comes later, in the same places:

| Where | What it will say | Issue |
|---|---|---|
| `AGENTS`, `Agents` | a number, such as `2` | #4434 (the agents' activity as events) |
| `State` | also where it is on the ladder, such as `open, moving` | #4434 |
| `PULL REQUESTS` | the merge queue's word, such as `9202 queued` | #4435 (merge queue rounds as events) |
| `Red rounds`, a new line of `get` | how many rounds were red, such as `1` | #4435 |
| `FORECAST`, `Forecast` | days, such as `50% by Tue · 85% by Thu` | #4437 (pace and forecast behind the API) |

`priority.yaml` holds the whole order, the first one first, and may say which order it was made from:

```yaml
version: 7c1e90ab42d3   # optional: the version of the order it was made from
journeys: [9141, 9101, 9131, 9121]
```

**The list comes in priority order.** ADR 0013 (command conventions) sorts every `list` by name, and says that a table whose order means something keeps it: here the order is the point. A journey with no priority comes after those with one, by number. `--sort-by .status.number` still sorts by any field. `board item list` comes in the order of the steps.

**`--from-file`, as every `apply`** (ADR 0013). The five verbs are enough; no `prioritize`.

## The kinds

`board.getnereus.dev/v1alpha1`, both cluster-scoped: they have no owner in the tenancy tree. The contract is `cli/src/nereus/interfaces/board/`.

| Field of a Journey | Who writes it | What it is |
|---|---|---|
| `spec.priority` | the API | its place, 1 first; unset, after the others |
| `status.number`, `title`, `url`, `state` | the Nereid | the parent issue; `open` or `closed` |
| `status.progress` | the Nereid | `{done, total}`: its Items, printed as `STEPS` |
| `status.next` | the Nereid | `{number, title}`: the first Item in `todo`; absent when none is |
| `status.owner` | the Nereid | the name of the session that leads it, or empty |
| `status.pullRequests` | the Nereid | `{open}`: the open ones of all its Items |
| `status.read` | the Nereid | when the tool was last read with success |
| `status.repository`, `mandate` | the Nereid | where the issue lives, and the Mandate it was read through |

| Field of an Item | Who writes it | What it is |
|---|---|---|
| `status.journey` | the Nereid | its Journey, by the object's name |
| `status.number`, `title`, `url`, `repository`, `mandate` | the Nereid | the sub-issue, as above |
| `status.order` | the Nereid | its place among the steps, 1 first |
| `status.state` | the Nereid | `todo`, `inProgress` or `closed` |
| `status.closedAt` | the Nereid | when it was closed, on a closed one only |
| `status.pullRequests` | the Nereid | `[{number, state, url}]`; `open` or `merged`, as the tool says |

An Item is `inProgress` when it is open and has an assignee in the tool, or an open pull request linked to it. A pull request closed without a merge is left out. `queued` and `red` are the merge queue's words, never stored: the API computes them ("Computed when it is read").

- **Added to the issue's contract:** `repository`, `mandate`, `closedAt` and the `url` of a pull request. A number names one issue of one repository only; the Mandate tells a Nereid which objects are its own; the pace and the forecast count the days the steps closed; and the portal links a pull request without knowing the tool.
- **`progress`, not `steps`:** the common contract (spec 0003, Nereid conformance) has a `status.steps`, the steps of a Nereid's own work, and it stays as it is.

### Names

The object is named `<owner>-<repository>-<hash>-<number>`. People type the number, and the API finds the object: digits alone are never a name. A number that two repositories have is refused with `409`, and the message lists the names to type.

| Repository | Number | Name |
|---|---|---|
| `example/api` | 9101 | `example-api-2d2582a082-9101` |
| `a-b/c` | 9101 | `a-b-c-4e84717d75-9101` |
| `a/b-c` | 9101 | `a-b-c-b88f83c840-9101` |
| `example/a-repository-with-a-name-too-long-to-keep` | 7 | `example-a-repository-with-a-name-too-lon-8e8cbc0403-7` |

1. The full repository name, `<owner>/<repository>`, is put in lowercase.
2. The hash is the first ten hexadecimal digits of its SHA-256.
3. The readable part is the same text, each run of other characters than `a-z` and `0-9` one hyphen, with `r-` before one that starts with a digit, cut at 40 characters, with no hyphen at either end.

The hash is always there: `a-b/c` and `a/b-c` read alike, and so do two long names once cut. No dot is used, since the audit trail and the authorization of an object take letters, digits and hyphens only. A Nereid never writes over an object whose `status.repository` is another. The rule has one implementation, `nereid.board_names` of the nereid-sdk, which the Nereids import and the Nereus API reads through a link (`nereus.board_names`); the test of this table holds it.

### Who makes them

The Nereid makes a Journey or an Item when it reads the tool, with an empty spec, and then writes `status` only (ADR 0005, one writer per field). An issue that is closed keeps its object. After a whole reading that did not find one, of those it made (`status.mandate`):

- **A Journey that holds a priority stays,** with `Ready=False`, reason `NotFound`, and keeps its place until a write of the order leaves it out. A reading never undoes what a person decided.
- **A Journey with no priority goes,** and so does an Item. The delete names the version of the object the Nereid read, so a priority written in between saves it.
- **No finalizer on either kind,** an exception to rule 4 of the common contract ([spec 0003](0003-nereid-conformance.md)): the Nereid makes nothing outside the object, and an object that waits as `Terminating` would take a priority and lose it. So a delete has no moment in between: a priority written before it is a conflict that stops the delete, and one written after it finds no object.
- **A Journey that is being deleted takes no priority:** somebody else's finalizer may still hold one as `Terminating`. The API refuses the order that names it (#4438).
- **The reference Nereid leaves with its journeys:** when another Nereid takes the Reef's default Mandate, it deletes what it made, priorities included. Invented journeys never stay among the real ones.

A failed or partial reading deletes nothing: one page missing is a partial reading.

A failed reading keeps the last status and sets `Ready=False`, reason `ReadFailed`, with why. `status.read` then says how old the status is. The other reason is `Read`.

## The priority

An order of the open journeys, 1, 2, 3, with no ties. No schema can say that of two objects, so the API keeps it (#4438 (a journey's priority written through the API)).

- **One write takes the whole order,** a list of journeys. The API numbers them 1 to n, so a move renumbers every journey between the old place and the new one. Moving the third to the first turns `9101, 9131, 9141` into `9141, 9101, 9131`: three writes. The others are not touched.
- **A journey left out of the list loses its priority.** An open one then comes last, by number.
- **A list with a journey the API does not know is refused** whole, and nothing is written.
- **A closed journey leaves a gap** until the next write: 1, 2, 3, 5 is a valid order. The place on the screen, "2 of 4", counts rows; `PRIORITY` is the number stored.
- **The order has a `version`:** a digest of every journey that holds a priority, in order, closed ones included. The list answers it. So a journey that closes, or arrives with no priority, does not change it.
- **Two writers at once: one wins, the other is told.** A write carries the version it started from. When the order has changed since, the answer is `409 OrderChanged` with the current one, and nothing is written. A list that names a journey closed meanwhile gets the same answer, whatever its version, and the message names that journey: read the order and leave it out, since the version alone did not change.
- **Where the version comes from:** the screen sends the one the person was looking at. The CLI sends the file's, and reads the current one only when the file has none: then the file wins over any earlier change.
- **The same order again is `unchanged`,** even with an old version, so applying a file twice is no error. Same means the same open journeys in the same order: a closed one that still holds a priority is not compared, and keeps it until a write changes the order.
- **One write at a time,** under a lock that every replica of the API sees. Between two objects of one write a reader may see a tie, broken by number. A write cut halfway leaves an order with a tie or a gap, never a lost journey: the caller gets an error, reads the order and writes it again.

Every write is audited, and announced as `dev.getnereus.board.journey.prioritized.v1` with the new order and its version. The version is what a coordinating agent says it read (#4440 (coordinating agents follow the priority)).

## Computed when it is read

The API adds these to a Journey's answer, beside `spec` and `status`. No Nereid stores them, so there is one implementation for every tool, and the CLI, the portal and MCP show the same.

| Field | What it is | Filled by |
|---|---|---|
| `activity` | `{agents, last}`: the agents on it now, or `not known`, and the last report | #4434 (the agents' activity as events) |
| `queue`, on an Item | `[{number, state}]`: its open pull requests whose last queue event says `queued` or `red` | #4435 (merge queue rounds as events) |
| `redRounds` | how many of the queue's events said `red`, over every pull request of the journey | #4435 |
| `pace` | `{mergedPerHour, mergedPerDay, stepsClosedByDay}` | #4437 (pace and forecast behind the API) |
| `forecast` | `{p50, p85, histogram}`, or `{tooEarly: true}` below three closed steps | #4437 |
| `state` | `waits`, `red`, `moving` or `quiet`: where it is on the ladder below | each step its own rung |

**One source for the queue.** `queue` and `redRounds` read the same events, and the tool's reading has no word on either. In `9202 queued` the CLI and the screen show the word of `queue` when there is one, else the tool's. A pull request the tool says is merged has none.

**`forecast.histogram`** is `[{date, share}]`: the share of the simulated runs that ended on each day, in order, adding up to 1. It is what the chart draws; `p50` and `p85` are read from it.

**`state`** is what puts a journey on the main shot. It is beside `status.state`, which only says `open` or `closed`. The first rule that holds wins:

| State | When | Filled by |
|---|---|---|
| `waits` | an agent's newest event on one of its Items asks the owner something | #4436 (the live Journeys screen), which adds the event |
| `red` | an Item's `queue` holds a `red` of the last hour | #4435 |
| `moving` | `activity.agents` is 1 or more | #4434 |
| `quiet` | none of the above | #4434 |

A rung whose events do not come yet never holds. When the agents are `not known`, `quiet` says only that nothing was heard, and `activity` says so. How long a red stays on the main shot is the screen's.

Until each step is in, `AGENTS` reads `not known` and `FORECAST` reads `too early to forecast`: never a guess.

## Security

- **Broken access control (OWASP A01), who reads:** `list` and `get` on `board/journeys` and `board/items`, asked on the whole instance. Titles may come from a private repository, so being signed in is not enough. An administrator of the instance has it. Anyone else gets it from a role bound at the instance. Without it, a journey that exists and one that does not get the same answer.
- **Broken access control, who writes:** the priority takes `apply` on `board/journeys`, on the instance, decided by the API for the CLI, the portal and MCP alike. The screen hides `Prioritise` from who may not, which protects nothing by itself.
- **One view for all:** who may read one journey reads every one. An installation that reads repositories for different audiences needs a finer rule first.
- **The owner's name:** `status.owner` is the name of an agent's session, shown to whoever may read the journey. The schema takes a short lowercase word or nothing, so no address or full name fits. It grants nothing.
- **Injection (OWASP A03):** titles, comments and links come from people outside Nereus. The Nereid cleans them, and the schema is the second wall: 256 characters, one line, no control character and none that turns the direction of the text; links are `https` only, with no quote, space or user part. Markup passes, so the portal writes a title as text, never as HTML or Markdown, and the CLI prints it as it is.
- **A comment is not proof:** anyone who may comment can write "Owner session:". The Nereid takes it only from who may write to the repository.
- **Instructions hidden in a title** (prompt injection): an agent that reads a journey reads data. It takes the order from `priority` and the numbers, never from a title.
- **Logging and monitoring (OWASP A09):** each change of the order is an audit record with the `User` by id. No title goes to a log.
- **The API server's audit log:** a write of a Journey or an Item, or of its status, is logged with who and what, never with a body, since that log may go to a write-once store. A cluster made before this rule keeps its old policy: [what to change](../reference/settings.md#initconfig).

## Walking skeleton

1. The kinds, their samples and this page (#4427).
2. A reference Nereid with invented journeys, the read routes, the CLI and MCP (#4428 (the reference Nereid for board)).
3. In any order: the tool (#4433 (the Nereid github-issues)), the events (#4434), the pace and the forecast (#4437), the priority (#4438).

## Acceptance

- **Here:** the tests of the contract, with no cluster: the schemas, the samples, the names, and `nereus reef apply board` against the tests' stand-in.
- **In #4428:** a real API server takes both kinds, refuses a bad name, a priority of 0 and a title with a control character, and prunes an Item's spec.

## Out of scope

Acting on an issue through Nereus, GitHub Projects, and other tools as Nereids of `board`: #137 (the board skill into the Platform API).
