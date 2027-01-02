# 0050. A Reef declares its widgets as data, and the portal draws them on a person's Home

!!! note "In short"
    A Reef's contract lists its widgets in `spec.widgets`, beside `spec.screen`: what each one reads, says and measures. The portal's kit draws them. A Nereid may only bring the chart of a widget its Reef declares. The API gives each person the widgets they may read. Status: Accepted (owner, 2027-01-01).

**Status:** Accepted (owner, 2027-01-01)

## What a person sees

Ana opens Add widget, sees what the installed Reefs offer her, and adds Usage's Week and Today:

```text
Usage                                              ← a group of her home
┌ Week ───────── Steady ┐ ┌ Today ── Within limit ┐
│ 50% used              │ │ +13 of +14            │
│ (the week's chart)    │ │ █████████████░        │
│ Forecast 88%          │ │ 1 left for today      │
└───────────────────────┘ └───────────────────────┘
```

Whoever writes a Home by hand finds the names with the CLI:

```console
$ nereus portal widget list
WIDGET                   TITLE      SIZES    REEF
authorization/approvals  Approvals  S, M, L  authorization
core/not-ready           Not ready  S, M, L  core
portal/attention         Attention  S, M, L  portal
portal/shortcuts         Shortcuts  M, L     portal
usage/today              Today      S, M     usage
usage/week               Week       S, M, L  usage
```

## Context

**Decided by the owner on 2026-12-31**, with the mockup of the portal's home (#4850): the home is groups the person places; every card is in a group and has a size; one arrangement serves phone and desktop; the home opens an approval and never decides it. **The rest of this page is a proposal.**

What exists today:

- A Reef declares the screen of its kinds as data, `spec.screen` (ADR 0022, a Reef's screens in the portal). Its `Reef` document holds `spec.screen` and nothing else, and `nereus reef apply` refuses more (`cli/src/nereus/reef_screen.py`).
- A Nereid's contract names Web Components in `screens`. Usage has only that: the Nereid `reference` serves `<nereus-usage>`, and the Reef declares no `spec.screen`.
- `GET /v1/usage/windows/weekly` gives the caller's own week, with its forecast, its pace and its days. The mockup's `/v1/usage/week` and `/v1/usage/today` do not exist.
- `GET /v1/screens` asks for `list` on the whole instance, so it cannot be the list of what each person may read.

## Decision

**A widget belongs to its Reef.** The Reef declares its name, words, sizes and data, so the widget is the same whichever Nereid serves the Reef. It is data: no code, no HTML, no address.

### What a Reef declares

Usage's whole file. `API_GROUP` is filled in by the CLI, as in every contract:

```yaml
# reefs/usage/widgets.yaml
apiVersion: API_GROUP/v1alpha1
kind: Reef
metadata:
  name: usage
spec:
  widgets:
    - name: week
      title: {en: Week, pt-BR: Semana}
      about: {en: How much of the week is used and its pace., pt-BR: Quanto da semana foi usado e o ritmo.}
      sizes: [S, M, L]
      read: usage/windows/weekly
      draw: stat
      fields:
        - {id: used, path: .week.used}
        - {id: forecast, path: .week.forecast}
        - id: pace
          path: .week.pace
          options:
            - {value: steady, tone: ok, label: {en: Steady, pt-BR: Estável}}
            - {value: slow, tone: attention, label: {en: Slow down, pt-BR: Desacelere}}
            - {value: push, tone: quiet, label: {en: Room to use more, pt-BR: Dá para usar mais}}
            - {value: final, tone: quiet, label: {en: Week done, pt-BR: Semana encerrada}}
      figure: {en: "{used}%"}
      unit: {en: used, pt-BR: usados}
      state: pace
      line: {en: "Forecast {forecast}%", pt-BR: "Previsão de {forecast}%"}
      empty: {en: No reading of this week yet., pt-BR: Ainda não há leitura desta semana.}

    - name: today
      title: {en: Today, pt-BR: Hoje}
      about: {en: Today's use against today's goal., pt-BR: O uso de hoje diante da meta do dia.}
      sizes: [S, M]
      read: usage/windows/weekly
      draw: meter
      fields:
        - {id: spent, path: .today.spent}
        - {id: goal, path: .today.goal}
        - {id: left, path: .today.left}
        - id: side
          path: .today.side
          options:
            - {value: within, tone: ok, label: {en: Within limit, pt-BR: Dentro do limite}}
            - {value: under, tone: ok, label: {en: Under limit, pt-BR: Abaixo do limite}}
            - {value: over, tone: attention, label: {en: Over limit, pt-BR: Acima do limite}}
      figure: {en: "+{spent}"}
      unit: {en: "of +{goal}", pt-BR: "de +{goal}"}
      state: side
      line: {en: "{left} left for today", pt-BR: "Restam {left} para hoje"}
      meter: {part: spent, whole: goal}
      empty: {en: No reading of this week yet., pt-BR: Ainda não há leitura desta semana.}
```

| Field | What it says |
|---|---|
| `name` | unique in the Reef, lowercase, up to 40 characters |
| `title`, `about` | the card's name, and one sentence for the gallery |
| `sizes` | one or more of `S`, `M`, `L` |
| `read` | the one thing it reads: `<reef>/<list>` or `<reef>/<list>/<name>`, never an address |
| `draw` | the shape, below |
| `fields` | as in `spec.screen`: `id`, `path`, `as`, `options`. An option also has a `tone`: `ok`, `attention`, `failed` or `quiet` |
| `figure`, `unit`, `line` | texts that may hold `{id}`; `figure` is the key figure |
| `state` | the field shown as the chip; the word comes from its options, so colour never says it alone |
| `empty` | the sentence when there is nothing to show yet |
| `opens` | a kind of the Reef; left out, the Reef's own screen |
| `asks` | `true` when its items wait for the person; the Attention card adds them up |

**The API computes, the widget says.** Usage's answer gains two objects, `week` (`used`, `forecast`, `pace`) and `today` (`spent`, `goal`, `left`, `side`), whole numbers from the rules it already has, both `null` once the window reset. A path has no index and no filter (ADR 0022), so "the day that is today" is the API's to find.

### The shapes the kit draws

| `draw` | Draws | Needs |
|---|---|---|
| `stat` | the figure, the state and the line | `figure` |
| `meter` | the same, and a bar of a part of a whole | `figure` and `meter: {part, whole}` |
| `states` | how many objects are in each state, as one bar and its words | a list, and `by`, a field with options |
| `list` | how many, and the first items | a list, and `row`, its lines as in `spec.screen` |

A fifth, `trend` (a line over time), is in the mockup and waits for the first widget that needs it: Week has a chart of its own. Another shape needs two Reefs that ask for it, the rule of ADR 0038 (the portal owns the bar and a kit of pieces).

### Sizes

- **S:** the figure and the state.
- **M:** also the line, the bar or the chart, and up to three rows.
- **L:** its group's whole row, and up to ten rows.
- The sizes are steps, never pixels: on a phone every card takes the whole width.

### A chart of its own: a Nereid's `widgets`

The exception, for a chart the kit does not draw. The Nereid's contract names, beside `screens`, the Web Component for a widget **its Reef already declares**:

```yaml
# the contract of the Nereid that serves the usage Reef (JSON on the wire)
contractVersion: 3
widgets:
  - name: week                  # spec.widgets of its Reef has it
    element: nereus-usage-week
    module: week.js
assets: [week.css]
```

- The entry has these three fields only. The rules of a served screen hold (ADR 0022): the file list, the `nereus-` prefix, the shadow DOM, data through `/v1` only.
- The portal sets `size` (`M` or `L`) and `data`, the answer it already read, beside `api`, `lang` and `kit`.
- **The portal always draws the title, the state and the fold.** The component fills the body at M and L; S, a folded card and the gallery are drawn from the Reef's data.
- With no such Nereid, or when the component fails, the card shows the Reef's `draw`. After a failure it adds "The chart did not load."
- An entry whose name the Reef does not declare is ignored. The list is additive, so `contractVersion` stays.

### What a card shows

Every widget's card says which Reef it comes from, in a quiet line under the title, at every size, folded, empty and not read (#4896, every widget's card on the Home says which Reef it comes from). The name is the portal's own for that Reef, never a text of the declaration: a title is words its Reef chose, and may read as one of the portal's. The portal's own cards, Approvals and Audit among them, have no such line, which is how the two are told apart.

| State | The card shows |
|---|---|
| Folded | one row: title, figure and state; for a `list`, how many and the first item |
| Nothing yet (a 404, or a field of `figure` with no value) | the `empty` sentence |
| Asks, with nothing waiting | not drawn |
| Not read (no answer, or a 5xx) | the chip "Not read", "The usage Reef did not answer", the time last read and Try again. No old figure, and folded it still says "Not read" |
| Not allowed | not drawn, not offered, not counted |

The portal reads every 30 seconds while the page is visible, never in the background (#1775, each reef and each Nereid exposes widgets). Cards with the same `read` share one request, so Week and Today cost one.

### Who may read it

**The API answers it; the portal never works out a right.** `GET /v1/portal/widgets` is open to any User and gives only the widgets that person may read. For each one the API asks what the route of its `read` asks: Usage's own windows, any User; Audit's entries, who may list them.

```json
{"items": [{"name": "usage/week", "reef": "usage", "sizes": ["S", "M", "L"], "draw": "stat",
            "component": {"element": "nereus-usage-week", "module": "week.js"}, "...": "the rest as declared"}]}
```

The list decides what is offered. **The read itself decides what is shown:** a 403 there takes the card off, even when the list was older. A widget left out is not named in the answer.

### How a Home names it

**`<reef>/<widget>`**, as `usage/week`: the Reef, never the Nereid, so changing the Nereid changes no Home. `portal/attention` and `portal/shortcuts` are the portal's own, drawn by it and declared in no contract. `core` declares its widgets in the same form, shipped with the platform. The ADR "The portal Reef has a kind Home" says what a Home holds.

### What `nereus reef apply` refuses

```console
$ nereus reef apply usage --from-file ./reefs/usage/
Error: the usage Reef was not applied: its widget today is not valid
  Cause: widgets.yaml: meter.whole names the field target, and the widget has no such field
  Fix:   use one of spent, goal, left, side, or declare target in its fields
Nothing was changed.
```

- A key it does not know, a missing required one, a name used twice, or over 12 widgets.
- `sizes` that is empty, repeats one or has another value.
- A `read` outside its own Reef, one the API does not serve, or one with a scheme, a query or a dot segment.
- A `path` with an index or a filter, or that the answer does not have. A kind's fields come from its CRD. An answer computed by the API, as Usage's, is in a table of the CLI that a test holds against the API, as ADR 0022 does for its routes.
- A text, a `state` or a shape that names a field not declared, or a shape without what it needs.
- A field of `state` or `by` with an option that has no `tone`, or a text with no `en`.
- A field named like a secret or a namespace.
- `opens` with a kind the Reef does not have, or `asks` on a shape that is not a `list`.
- `attention` or `shortcuts` in the `portal` Reef: those names are taken.

A `Reef` document may then hold `screen`, `widgets` or both, still one per contract. The portal checks again what it reads, and leaves out a widget it does not know how to draw.

### Security

- **Access control (OWASP A01):** the API decides at the list and at each read, with the person's token.
- **Injection (A03):** a contract holds text and is drawn as text, never as HTML. `read` is a name checked against the API's routes, never an address, so a contract sends the portal nowhere.
- **Integrity (A08):** a declared widget runs no code. A component runs in the portal's origin, as a served screen does, and ADR 0022's open question on isolating it covers both.
- **Audit:** reading a widget adds nothing to what its route already audits. The write of a Reef's contract is audited as it is today.

## Alternatives weighed

| Alternative | Why not |
|---|---|
| Every widget a Web Component (the first idea of #1775) | code in the portal for a number and a bar, and a look per Reef |
| The Nereid declares Week whole, with a `summary` address (the mockup) | the name and the words would change with the Nereid, and a Home would break when it is swapped |
| A route per widget that gives ready texts, `/v1/usage/widgets/week` | every Reef writes a route, and the API writes a page's words in each language |
| `may: false` in the list, instead of leaving the widget out | it tells a person what exists and is closed to them |
| `widgets` inside `GET /v1/screens` | that route asks for a right on the whole instance |
| Free sizes, in columns and rows | the same card would need a layout per screen, against one arrangement |

## What the owner settled

Three questions the draft left open, answered by the owner on 2027-01-01:

1. **The Reef names Week.** The mockup lets the Nereid declare it whole; here the Reef declares it and the Nereid brings only the chart, so a Home survives a change of Nereid.
2. **The `trend` shape is left out** until a widget needs it: nothing would use or prove it now.
3. **A Nereid's own widget** (#1775: leagore's p95 and errors) is not in this ADR. `core` can list the Nereids that are not Ready first, and #738 (each Nereid's golden signals) brings the data.

## Prior art

- **[Homepage](https://gethomepage.dev/configs/services/):** a service's widget is declared in YAML with the list of `fields` to show. Taken: a widget as data. Left: its address and key in the same file.
- **[Backstage's home page](https://backstage.io/docs/getting-started/homepage):** plugins contribute widgets, and the app's configuration sets the first layout. Taken: a widget comes from the part that owns its data. Left: a widget as code, and sizes in grid columns.
- **[Android's app widgets](https://developer.android.com/develop/ui/views/appwidgets/overview):** plan sizes as "size buckets", and show more as the widget grows. Taken: S, M and L.
- **[Grafana's visualizations](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/):** a stat, a bar gauge and a table are named shapes over data. Taken: a short list of named shapes.

## Consequences

- A Reef adds a widget with no portal release, unless it needs a new shape.
- ADR 0022's sentence that a `Reef` document holds `spec.screen` and nothing else changes with this one.
- The `Reef` kind gains `spec.widgets` and the `Nereid` kind `status.widgets`, both optional (an added field, as [Kinds](../agent/kinds.md) asks). An older CLI refuses a contract with `widgets`, so the CLI is upgraded first.
- A Nereid that serves many Reefs brings charts only for its first Reef, as its screens do today.
- `nereus portal widget list` and `get` are the only verbs: nobody writes a widget. MCP reaches the list through the generic reads, which have to learn this name, since no CRD has it.
- The first slice is Week and Today, from the gallery to the card (#4853, a Reef declares widgets and the portal's Home offers them).

*Origin: asked by the owner on 2026-12-31 in #4853, from the approved mockup `docs/specs/portal-pattern/home.html` (#4850) and #1775 (2026-11-17); raw data in `gdrive:#pontos/raw/2026-12-31/`.*

*Rewritten 2027-01-02 from the owner's decision of 2027-01-01 on #4896; raw data in `gdrive:#pontos/raw/2027-01-02/`.*
