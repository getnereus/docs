# 0020. The board Reef: a person follows the journeys and sets their priority

**Status:** Proposed (2026-12-26), on #4427 (the board Reef's spec, kinds and CLI examples), step 1 of the journey #4426 (the board Reef, the Journeys screen and github-issues).

## Intent

A person sees which journeys are going on, what each one waits for and when it may end, and says which comes first. The coordinating agents read that order before they choose their next step.

## CLI

The outputs are examples, some rows left out, as the commands print them today. `list` prints the open journeys; a closed one is read with `get`.

```text
$ nereus board journey list
PRIORITY  JOURNEY  STEPS  AGENTS     OPEN PRS  FORECAST                           TITLE
1         9101     4/9    not known  2         50% by Wed · 85% by Fri next week  Backups restore themselves in a rehearsal every night
2         9131     5/7    not known  1         50% by Sun · 85% by Tue            Rate limits hold across every replica
3         9141     3/6    not known  1         50% by Mon · 85% by Wed            Secrets rotate with no caller noticing
5         9121     1/8    not known  1         too early to forecast              A new Reef installs with one command and no restart

$ nereus board journey get 9101
Journey:     9101
Title:       Backups restore themselves in a rehearsal every night
Priority:    1
State:       open, quiet
Steps:       4/9
Next:        9107 Compare the copy with the original
Owner:       halia
Agents:      not known
Open PRs:    2
Red rounds:  not known
Forecast:    50% by Wed · 85% by Fri next week
Read:        3m ago
URL:         https://git.example.com/example/api/issues/9101

# with the events of the agents and of the merge queue, two at work on a step:
$ nereus board journey get 9101
...
State:        open, moving
...
Agents:       2
At work:      halia on 9106 since 14m ago
At work:      halia step-9106 on 9106 since 3m ago
Last report:  3m ago, halia step-9106 on 9106: the tests pass
Open PRs:     2
Red rounds:   1 in the last 24h
...

$ nereus board item list --journey 9101
ORDER  ITEM  STATE       PULL REQUESTS  TITLE
4      9105  closed      -              Start an empty copy each night
5      9106  inProgress  9202 open      Restore the last backup into the copy
6      9107  todo        -              Compare the copy with the original
7      9108  inProgress  9203 queued    Show the last rehearsal in the portal

$ nereus board journey apply --from-file priority.yaml --dry-run
board/journeys order configured: 9141, 9101, 9131, 9121 (dry run)
It would replace version 7c1e90ab42d3: 9101, 9131, 9141, 9121

$ nereus board journey apply --from-file priority.yaml
✓ board/journeys order configured: 9141, 9101, 9131, 9121
It replaced version 7c1e90ab42d3: 9101, 9131, 9141, 9121
```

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
| `status.pullRequests` | the Nereid | `[{number, state, mergedAt, url}]`; `open` or `merged`, as the tool says; `mergedAt` on a merged one only |

An Item is `inProgress` when it is open and has an assignee in the tool, or an open pull request linked to it. A pull request closed without a merge is left out. `queued` and `red` are the merge queue's words, never stored: the API computes them ("Computed when it is read").

- **Added to the issue's contract:** `repository`, `mandate`, `closedAt`, and the `url` and `mergedAt` of a pull request. A number names one issue of one repository only; the Mandate tells a Nereid which objects are its own; the pace and the forecast count the days the steps closed; and the portal links a pull request without knowing the tool.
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

**A step in a repository the Mandate does not name is left out,** and so is a pull request there: the board shows what the Mandate names, never a private title it does not. `STEPS` counts the ones shown.

**What shows an hour late.** The Nereid `github-issues` reads the board again when GitHub says an issue or a pull request changed, and once an hour whatever it says. So a change that moves no date it looks at takes up to an hour: a new order of the steps, an issue deleted or transferred, a step changed under a closed journey, a pull request linked by hand.

- **The order of the steps is the one GitHub answers** in `subIssues`, and its documentation does not say which that is.
- **A journey moved to another repository is a new one,** with another name and no priority. The former stays while it holds a priority, `NotFound`, until a write of the order leaves it out.

A failed reading keeps the last status and sets `Ready=False`, reason `ReadFailed`, with why. `status.read` then says how old the status is. The other reason is `Read`.

## The priority

An order of the open journeys, 1, 2, 3, with no ties. No schema can say that of two objects, so the API keeps it (#4438 (a journey's priority written through the API)).

- **One write takes the whole order,** a list of journeys. The API numbers them 1 to n, so a move renumbers every journey between the old place and the new one. Moving the third to the first turns `9101, 9131, 9141` into `9141, 9101, 9131`: the three change. The others are not touched.
- **A journey left out of the list loses its priority.** An open one then comes last, by number.
- **A list with a journey the API does not know is refused** whole, and nothing is written.
- **A closed journey leaves a gap** until the next write: 1, 2, 3, 5 is a valid order. The place on the screen, "2 of 4", counts rows; `PRIORITY` is the number stored.
- **The order has a `version`:** a digest of every journey that holds a priority, in order, closed ones included. The list answers it. So a journey that closes, or arrives with no priority, does not change it.
- **Two writers at once: one wins, the other is told.** A write carries the version it started from. When the order has changed since, the answer is `409 OrderChanged` with the current one, and nothing is written. A list that names a journey closed meanwhile gets the same answer, whatever its version, and the message names that journey: read the order and leave it out, since the version alone did not change.
- **Where the version comes from:** the screen sends the one the person was looking at. The CLI sends the file's, and reads the current one only when the file has none: then the file wins over any earlier change, and the command prints the order it replaced, with its version. Keep the version in the file (`--dry-run --output yaml` prints it), so that an order somebody else wrote since is refused and shown, never replaced unseen.
- **The same order again is `unchanged`,** even with an old version, so applying a file twice is no error. With an old version it is answered only from a reading under the Lease, since what is read without it may be the middle of another person's write. Same means the same open journeys in the same order: a closed one that still holds a priority is not compared, and keeps it until a write changes the order.
- **Never a tie, at any moment.** Kubernetes writes one object at a time, so the API clears the journeys left out, parks each one that moves at a number nobody holds, and then places each. Between two writes a reader may see gaps or a mixed order, never two journeys with one number. A tie somebody makes with `kubectl` is broken by number, and the next order repairs it.
- **One write at a time,** under the Lease `board-order`, which every replica of the API sees. An order waits up to 10 seconds for the one before it, then gets `409 Conflict`. The Lease lasts 30 seconds and is never renewed: a writer starts no write later than 15 seconds after it asked for the Lease, so one that stalled never goes on after another began. The Lease of a pod that died blocks every order for its whole 30 seconds, counted from the first order that finds it.
- **A write cut halfway** answers `503 Incomplete`: too late, a journey deleted or closed meanwhile, or a refusal of the cluster. When the cluster did not say whether it wrote, the Lease stays until it expires. Nothing is rolled back, and a journey of the list that had a priority still has one. The CLI does not try again by itself: read the order and write it again.

Every write is audited: the event says the order before and after, by version, and its journeys. The version is what a coordinating agent says it read (#4440 (coordinating agents follow the priority)).

**A saved order is announced** (#4439 (Prioritise on the screen)) on the Topic of `nereus-board` as `dev.getnereus.board.journey.prioritized.v1`. Its data is `{version, previous, replaced, journeys}`: the two versions, and the journeys before and after as the answer of the write says them. The actor is who the token names.

- **Only an order that changed:** never one that is `unchanged`, refused, cut halfway or a dry run. An order whose last write got no answer and was in fact whole reads `unchanged` when it is written again, so nothing announces it.
- **After the write, and apart from it:** the answer does not wait for the Topic. With no Topic, or one that does not answer, the order stands and the API's log says that it was not announced; nothing sends it later. A coordinating agent reads the order itself before each step, so it loses no order with the event.
- **Two orders are told as they were saved:** each takes its time and its place in the queue while the write still holds its Lease. Two replicas of the API may still send theirs in another order, so a reader follows `previous` to `version`.
- **Only the API writes it:** a sender's is refused, and so are its columns, whatever contract the installation keeps.

**An agent says which order it read** (#4440 (coordinating agents follow the priority)): `scripts/board/priority` reads `nereus board journey list --with-version` and sends `dev.getnereus.board.journey.priorityread.v1`, whose data is `{order, agent, version}`. It is the one `journey.*` type the API takes from a sender.

- **It names no journey and no item:** it is of the order of them all, so it counts as nobody's work.
- **The agent is its sender's word,** as in every `item.*` event: a sender may name any agent, and the actor is who the token names. The API checks the form of the version, 12 characters, and not that such an order was.
- **The screen draws it only for an order it knows:** the one there now, or one that an event of a saved order names.

## Computed when it is read

The API adds these to a Journey's answer, beside `spec` and `status`. No Nereid stores them, so there is one implementation for every tool, and the CLI, the portal and MCP show the same.

| Field | What it is | Filled by |
|---|---|---|
| `activity`, on an Item too | `{agents, working, last, asks}`: how many are on it now, or `not known`; who, on which item and since when; the last report; and the questions that wait for the owner, the newest first | #4434 (the agents' activity as events), `asks` #4436 (the live Journeys screen) |
| `queue`, on an Item | `[{number, state, at}]`: its open pull requests whose last round says `queued` or `red`, and when; absent when none does | #4435 (merge queue rounds as events) |
| `redRounds` | `{count, hours, last}`: how many rounds were red in the last `hours` (24), over every pull request of the journey; `count` is `not known` when it could not be read; `last` is when the newest one known went red, absent with none | #4435 |
| `pace` | `{mergedPerHour, mergedPerDay, stepsClosedByDay}`: the last is 7 numbers, today last | #4437 (pace and forecast behind the API) |
| `forecast` | `{p50, p85, histogram, beyond?}`, `{tooEarly: true}`, or `{noneLeft: true}`; with `words`, always | #4437 |
| `state` | `waits`, `red`, `moving` or `quiet`: where it is on the ladder below | each step its own rung |

**One source for the queue.** `queue` and `redRounds` read the same events, and the tool's reading has no word on either. In `9203 queued` the CLI and the screen show the word of `queue` when there is one, else the tool's. A pull request the tool says is merged has none.

**The queue's rounds** (#4435). The merge queue sends `queued` when a round takes a pull request, `red` when a suite failed in a round that had it, and `merged` when it merges it; nobody else sends these three. Each names the pull request, the round's id and, on a red, the suite. An event is still only its sender's word, so a reader trusts this much:

- **A red round is counted once, by its id,** whoever says it, however often, and however many of the journey's pull requests it had. The count is of rounds, not of faults: a round is red for every pull request in it.
- **The pull requests are the tool's.** An event counts for the journey whose Items have its pull request, matched by repository and number, whatever item and journey it names. One on any other counts for nothing.
- **Nobody makes another's count fall.** No event takes a red back. The word of a pull request is `red` while the last round of any sender is: a sender's next round, or its merge, ends that sender's own red alone. Which of its rounds is the next one goes by its own clock, since an event sent again may arrive late. But whoever may send may add a red that never was.
- **The count covers the last 24 hours,** the longer read below. When that read did not fit, or the Topic dropped or does not keep a part of the day, or there is no Topic, or the product's contract is older than these types, the count is `not known`, never `0`. Who is at work comes from the short read and never waits for it.
- **With the short read alone,** `queue` and the rung `red` go by the last 35 minutes.
- **`red` comes once the queue has looked for the culprit:** a round that ends with no verdict or by a stop, that search included, sends none. One run again after a lost network is the same round.
- **`queued` is said for 3 hours at most,** for the rounds that send nothing more.
- **`queued` and `red` say nothing of an agent,** so they never turn `not known` into `0`.

**Who is at work** (#4434). The API reads the last day of the events of the product `nereus-board` and stores nothing. A read has 2 seconds in all, and what it said serves every reader for 3 seconds more, a failure too. It takes the last 35 minutes first, which say who is at work, and then the rest of the day, if that fits: a sender with many old events hides nobody. In the 35 minutes a sender has at most 700 events for each replica of the API, by the pace below. When those 35 minutes hold more than 20,000 events, the newest 20,000 are read, the last ones first, as many as come in the 2 seconds; the rest of the day is not:

- **A worker** is the sender, the agent and its subagent's label together. Its claim, report, question or opened pull request on an item is a sign of work there. One on two items is one agent of the journey, and two senders with one agent's name are two.
- **The steps are the tool's.** An event on an item that is no step of the journey counts for nothing in it, whatever journey it names; so a new step shows once the Nereid has read it.
- **It ends** with the agent's release of that item, with an `item.closed` of the same sender, or, for everybody, when the tool says the item closed. It also ends 15 minutes after its newest sign: an agent that stopped with no release leaves by itself.
- **The order and every time shown are the Topic's,** when it took the event, never the sender's `at`. Two events sent at once may be taken in another order: a claim taken after its own release shows for 15 minutes at most.
- **`since`** is its first sign after the last end, at most a day ago, and **`last`** the newest report or question of that day. When the rest of the day did not fit, a `last` older than 35 minutes is left out. A `since` whose beginning is not in what was read has `atLeast: true` beside it, which the CLI prints as `since at least 14m ago`.
- **With nobody at work,** `agents` is `not known` when an item in progress had no event in those 15 minutes, and `0` otherwise. It is also `not known`, with the ones heard still in `working`, when more than 20,000 events came and the ones read do not reach back 15 minutes: somebody may be missing. With no Topic, or with one that does not answer, it is always `not known`, and the rest of the answer comes all the same.
- **A question waits** (#4436 (the live Journeys screen)) from the agent's `item.asked` to the next event of the same sender and agent on the same item, whatever its worker, or to the tool's closing of the item. Another agent's event, and one on another item, end nothing. It outlives the 15 minutes of an agent at work, but not the day that is read: a question of yesterday no longer shows, and one older than 35 minutes is left out when the rest of the day did not fit. When more than 20,000 events came in those 35 minutes, a question older than the ones read is left out too, however recent, and no field of the answer says so.
- **What is only claimed:** the API knows who sent an event, from the token, and when it came. The agent, its label, the journey, the item, the line and the time are the sender's word. So nobody ends the work of another sender's agent, whatever the name. But a sender may put a line under any agent's name.
- **How long they last:** 90 days, or 32M, the oldest first. A sender may put 20 a minute, in each replica of the API. One that never stops still fills the 32M in about a day, and the older history goes.

**`forecast.histogram`** is `[{date, share}]`: the share of the simulated runs that ended on each day, in order, adding up to 1 with `beyond`. It is what the chart draws; `p50` and `p85` are read from it.

**The forecast** (#4437) is a Monte Carlo simulation of 10,000 runs. Each run draws a day of the journey's own history at random, with replacement, for each day from tomorrow on, until the steps left are done.

- **The history** is the steps closed on each day since the first closing, the days with none included. Days are UTC's, and today counts once a step closes in it.
- **Too early** (`tooEarly`): below three closed steps, when they closed on one day only, or when a closed one has no `closedAt`.
- **More than a year:** a run stops there. `beyond` is the share of those runs, and a percentile among them is `null`.
- **No day is promised** with no step left (`noneLeft`), nor for a closed journey, which has no `forecast`.
- **The same everywhere:** the inputs are the seed of the random numbers, so every replica of the API gives the same dates, and keeps them while the inputs are the same.
- **`words`** holds, for `en` and `pt-BR`, the `line` to print, and `p50` and `p85` apart for the marks of the chart. The API makes them (`board_words.py`), and the CLI and the portal print them: a weekday, `next week` for the calendar's next one, then whole weeks from today, never a month.

**`pace`** looks at the last 7 days. `mergedPerHour` and `mergedPerDay` are the mean of the pull requests merged in the 168 hours before the read, with three significant digits; a `mergedAt` still to come is not counted; one linked to two Items counts once. When a merged one has no `mergedAt`, as in an Item written before that field, both read `not known`, never lower than they are. So does `stepsClosedByDay` when a closed step has no `closedAt`. Only the API gives the pace; the CLI has no line for it.

**`state`** is what puts a journey on the main shot. It is beside `status.state`, which only says `open` or `closed`. The first rule that holds wins:

| State | When | Filled by |
|---|---|---|
| `waits` | `activity.asks` holds a question: an agent's newest event on one of its open Items is `item.asked` | #4436 (the live Journeys screen) |
| `red` | an Item's `queue` holds a `red` of the last hour | #4435 (merge queue rounds as events) |
| `moving` | `activity.agents` is 1 or more | #4434 |
| `quiet` | none of the above | #4434 |

A closed journey has no `state`. A rung whose events do not come yet never holds. When the agents are `not known`, `quiet` says only that nothing was heard, and `activity` says so. How long a red stays on the main shot is the screen's.

## The screen

The portal's Journeys screen (#4430 (the Journeys list on a phone)) comes with the Nereid that serves the Reef ([ADR 0022](../adr/0022-reef-screens-in-the-portal.md)); the approved mockup is `board-journeys/journeys.html`. It reads `GET /v1/board/journeys` when it opens and every 30 seconds with Live on, follows the events (below), and writes the priority alone.

- **The main shot** is the first journey of the ladder above, the higher priority first on one rung. A journey the person goes to stays there until a cut, and a pinned one through every cut.
- **A `state` the API does not send yet is not `quiet`:** the journey keeps its row, with no tag, and never folds behind the quiet ones.
- **A figure the API does not send is not drawn:** no zero stands for "not known".
- **What the API says is `not known` is said in those words.** The main shot also holds the last report, with who, on which step and how long ago; with no report, who came to work last.
- **A person who may not read** gets "Try again" only with Live off, when nothing else reads again.

### Live

With Live on, the screen follows `GET /v1/data/products/nereus-board/events/follow` (#4436 (the live Journeys screen)), by the reader the Checks screen has. That needs an Access to the data product. Without one, or with no Topic, the screen has its 30-second reading alone.

- **A cut:** a journey that begins to wait takes the main shot, when it is the ladder's first. One that goes red takes it for 20 seconds, then the ladder is read again. When neither takes it, the main shot stays, also on the journey the person went to. A snack names every journey with news, three at most and then a count. The API's `asks` and `redRounds.last` say when, so a question or a red already seen cuts nothing.
- **A held cut:** under Pin, or while the person reads one journey, a snack says it and nothing moves. It happens once the pin is off or the person is back, if it is still so. A list read under an open picker waits for it to close, and never cuts over the journey chosen there.
- **What is read again:** the journey an event names, by its own route, and its steps when it is open; never the list. It waits 5.5 seconds, since the API's read of the events takes up to 2 seconds and serves for 3 more. The events that come meanwhile share that one reading.
- **The Events card** adds the last hour of the stream. An event shows only on a step the tool gives, and a pull request's only when that step has it. An agent's line is text, 140 characters at most, never a link; an address that is not `https` is left out.
- **The status bar** says how old the last event is: "Live · event 4 s ago".
- **A lost stream** keeps the journeys, and the status bar says "Could not update" with when the events were last heard, as on Checks (owner, 2026-12-26). It is lost after two tries in a row that failed, or when nothing was heard of it for a minute, and it is then opened again. One that opened again and held for 3 seconds is lost no more. The 30-second reading goes on.
- **Under a finger** nothing is drawn. A cut keeps the focus, and the rows in view where they are.

The thresholds are in `controllers/reference/ui/journeys-live.js`.

### Prioritise

`Prioritise`, at the head of the list, puts it in the person's hands (#4439 (Prioritise on the screen)): up and down on each row, a drag too on a computer, then `Cancel` or `Save priority`.

- **Who has it:** the screen asks `can-i` for `apply` on `board/journeys`. A no, or no answer, leaves the numbers and no control; no answer is asked again with the next list.
- **What it sends:** every journey of the list, in order, with the version the list had when the mode opened. So a journey that had no priority gets one. One that GitHub no longer has (`NotFound`) is not in the mode nor in what is sent, so the next saved order takes it out.
- **While it is open** the list, its news and its cuts wait; Save and Cancel bring them. The cards of the main shot go on, on a computer. Opening a journey's address ends the mode, with nothing written.
- **Once saved,** a snack names the journey that went furthest, and of two that went as far the one that went up. A list asked for before the save is left out.
- **A refused save** keeps the person's order on the screen and says why, with the next step: `See the order now` when somebody else saved first, a journey is no longer open or the write was cut halfway; `Try again` when another order was being saved. Once the mode is closed, the refusal goes with it.
- **A save with no answer** may be written: the screen says it is not known, with `See the order now`, and `Save priority` sends it again. When the order there by then is one the person sent, that save is made from it, and nobody else is blamed.
- **The Events card** of every journey has "ana moved #9141 to priority 1", from the event of the saved order, and "halia read the new priority", from the agent's own (#4440 (coordinating agents follow the priority)), once for each agent and version, and never for a version that is no order it knows.

### One journey

The title on the main shot opens one journey (#4431 (one journey's screen with five cards)), at `#/board/journeys/<name>`. A number works too, when one repository has it.

- **What it reads besides:** `GET /v1/board/items?journey=<name>`, and `GET /v1/board/journeys/<name>` only when the list does not hold it, as a closed one.
- **Five cards** fold and reorder: Now, Steps, Forecast, Pace and Events. On a phone only Now starts open. The layout is the person's, the same on every journey, kept in the browser as `nereus.cards.journey.phone`; what no longer fits in it is left out.
- **Events holds what the answers date:** a step closed, a pull request merged, a round of the queue, who came to work and each step's last report. The last hour of the agents' events joins them, from the stream.
- **A dot on a folded card** says that what it holds changed since the last reading; time that passed is no news.
- **A link** opens an address of the tool only when it is `https`.

### On a computer

From a window of 840 px, where the portal's menu leaves the screen 748 px as the kit's Split asks (#4432 (the Journeys screen on a desktop)), the two screens are one: the main shot with its five cards, and the others beside it, by priority.

- **The cards** all start open, in one column, or two that are one order once the screen itself has 996 px (a window of 1240 px with the portal's menu open). `Arrange` drags them too. The layout is apart from the phone's, `nereus.cards.journey.desk`.
- **An address** `#/board/journeys/<name>` puts its journey on the main shot. Once another takes it, the address is the list's again. A closed journey stands there with the way back.
- **The picker** is a menu under the position. `Fold` leaves the cards and shows every journey in the column.

## Security

- **Broken access control (OWASP A01), who reads:** `list` and `get` on `board/journeys` and `board/items`, asked on the whole instance. Titles may come from a private repository, so being signed in is not enough. An administrator of the instance has it. Anyone else gets it from a role bound at the instance. Without it, a journey that exists and one that does not get the same answer.
- **Broken access control, who writes:** the priority takes `apply` on `board/journeys`, on the instance, and `list` there too, since a refusal tells the order as it is; decided by the API for the CLI, the portal and MCP alike. The screen hides `Prioritise` from who may not, which protects nothing by itself.
- **One view for all:** who may read one journey reads every one. An installation that reads repositories for different audiences needs a finer rule first.
- **The owner's name:** `status.owner` is the name of an agent's session, shown to whoever may read the journey. The schema takes a short lowercase word or nothing, so no address or full name fits. It grants nothing.
- **The agents' words:** `activity` shows the names of the agents' sessions and their last line to whoever may read the journey, with no Access to the product `nereus-board`. That covers the questions in `asks` too, on the journey and on its steps. It never shows who sent them. The API refuses a line over 140 characters or with a control character; that it names nobody is its sender's care (`scripts/board/outgoing.py`).
- **The queue's words:** a round's event names a pull request, a round's id and a suite, never a log's text or a path (`scripts/board/rounds.py`). The count informs a person; no gate, merge or priority may go by it.
- **The order's event is the API's own:** a sender's `dev.getnereus.board.journey.*` is refused, whatever the contract an installation keeps.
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

## Learn more

How the forecast works, each page opened on 2026-12-26:

- [Reckoning with Reality with Probabilistic Forecasting](https://www.industriallogic.com/blog/reckoning-with-reality-with-probabilistic-forecasting/), Joshua Kerievsky, 2023: the daily throughput and 10,000 Monte Carlo simulations give a range of dates.
- [Create Faster and More Accurate Forecasts using Probabilities](https://www.scrum.org/resources/blog/create-faster-and-more-accurate-forecasts-using-probabilities), Julia Wester, 2020: the outcomes as a histogram, with lines at percentiles such as 50% and 85%.
- [Bootstrapping (statistics)](https://en.wikipedia.org/wiki/Bootstrapping_(statistics)), Wikipedia: drawing from one's own data, with replacement.
