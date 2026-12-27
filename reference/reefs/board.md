# The board Reef

Every command of the board Reef: the journeys, their steps and the order a person gives them.

## Commands

- [`nereus reef apply board`](../../specs/cli/reefs/board.html#reef-apply) The board Reef: two kinds, Journey and Item
- [`nereus board journey list`](../../specs/cli/reefs/board.html#journey-list) The journeys come in the order a person gave them
- [`nereus board journey get 9101`](../../specs/cli/reefs/board.html#journey-get) One journey says what is next and who leads it
- [`nereus board journey apply`](../../specs/cli/reefs/board.html#journey-apply) One file holds the whole order, so there are no ties
- [`nereus board item list`](../../specs/cli/reefs/board.html#item-list) The steps of a journey, with their pull requests

## Examples

### reef-apply

Opt-in: no profile but reference applies it.

```bash
nereus reef apply board
```

``` { .text .output title="output" }
✓ core/reefs/board 0.1.0 created (board.getnereus.dev/v1alpha1: items, journeys)

Next steps:

  nereus board --help
  nereus nereid apply <nereid> --reef board
```

### journey-list

The open journeys, in priority order.

```bash
nereus board journey list
```

``` { .text .output title="output" }
PRIORITY  JOURNEY  STEPS  AGENTS     OPEN PRS  FORECAST                           TITLE
1         9101     4/9    not known  2         50% by Wed · 85% by Fri next week  Backups restore themselves in a rehearsal every night
2         9131     5/7    not known  1         50% by Sun · 85% by Tue            Rate limits hold across every replica
3         9141     3/6    not known  1         50% by Mon · 85% by Wed            Secrets rotate with no caller noticing
5         9121     1/8    not known  1         too early to forecast              A new Reef installs with one command and no restart
```

### journey-get

By its number in the board tool.

```bash
nereus board journey get 9101
```

``` { .text .output title="output" }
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
```

The same once the agents and the merge queue send their events.

```bash
nereus board journey get 9101
```

``` { .text .output title="output" }
Journey:      9101
Title:        Backups restore themselves in a rehearsal every night
Priority:     1
State:        open, moving
Steps:        4/9
Next:         9107 Compare the copy with the original
Owner:        halia
Agents:       2
At work:      halia on 9106 since 14m ago
At work:      halia step-9106 on 9106 since 3m ago
Last report:  3m ago, halia step-9106 on 9106: the tests pass
Open PRs:     2
Red rounds:   1 in the last 24h
Forecast:     50% by Wed · 85% by Fri next week
Read:         3m ago
URL:          https://git.example.com/example/api/issues/9101
```

### journey-apply

journeys: the numbers, the first one first; version: optional.

```bash
nereus board journey apply \
  --from-file priority.yaml
```

``` { .text .output title="output" }
✓ board/journeys order configured: 9141, 9101, 9131, 9121
It replaced version 7c1e90ab42d3: 9101, 9131, 9141, 9121

Next steps:

  nereus board journey list
```

### item-list

In the order of the steps.

```bash
nereus board item list \
  --journey 9101
```

``` { .text .output title="output" }
ORDER  ITEM  STATE       PULL REQUESTS  TITLE
4      9105  closed      -              Start an empty copy each night
5      9106  inProgress  9202 open      Restore the last backup into the copy
6      9107  todo        -              Compare the copy with the original
7      9108  inProgress  9203 queued    Show the last rehearsal in the portal
```
