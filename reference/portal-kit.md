# The portal's kit

The portal serves `kit.css`, a small set of shared pieces, so every Reef screen shares one look (#2703, #2705). It uses only the portal's `--md-sys-*` tokens, each with a dark-scheme fallback.

The portal hands each screen the URL as `element.kit`, versioned, so a new kit reaches the phone at once. A screen links it inside its shadow root, before its own stylesheet, and skips it when `element.kit` is undefined:

```js
const kit = this.kit ? `<link rel="stylesheet" href="${esc(this.kit)}">` : "";
this.root.innerHTML = `${kit}<link rel="stylesheet" href="${new URL("screen.css", import.meta.url)}">...`;
```

## Pieces

| Piece | Markup |
| --- | --- |
| Tabs | `.nk-tabs` with `.nk-tab` buttons (`role="tab"`, `aria-selected`), and an optional `.nk-badge` for a count; a tab the shell draws may also have a mark ([What a screen declares](#what-a-screen-declares-to-the-shell)); the portal walks the row by the arrow keys, Home and End (`static/tabs.js`, #4495) |
| Section | `.nk-section`: a title over its rows |
| List and row | `.nk-list > li > .nk-row`: `.nk-row-icon` (40 px), `.nk-row-text` with `.nk-row-title` and `.nk-row-line`, `.nk-row-end` with `.nk-row-time` and `.nk-state[data-tone]` (`ok`, `warn`, `error`, `neutral`). A row that opens something is a `button` |
| Filter chips | `.nk-chips > .nk-chip` (`aria-pressed`) |
| Summary | `.nk-summary` with `.nk-summary-icon`, `.nk-summary-title` and `.nk-summary-line` |
| Empty state | `.nk-empty` with `.nk-empty-icon`, `.nk-empty-title`, `.nk-empty-text` and a `.nk-button` |
| Fold | `.nk-fold`: a text button that opens folded rows ("Show 2 expired") |
| Buttons | `.nk-button` (outlined), `.nk-button[data-tone="error"]` (outlined, an action that ends something: Sign out, #2952), `.nk-button[data-variant="text"]`, `.nk-button[data-variant="filled"]`, `.nk-button[data-variant="tonal"]` (the second of two actions, `data-tone="ok"` for the one that finishes), `data-size="large"` for one or two actions pressed without looking (`data-confirm="true"` while it asks for a second press, #4178; 96 px high, 72 px from a window of 840 px; #4012, `nds/components/button`), `.nk-fab`; a `.nk-button[aria-busy="true"]` turns a ring before its words while its write runs, and a disabled one is dimmed (#3516, NDS AF1) |
| Settings row | `.nk-setting`: a label and a line, with a control at the end, or under the label when the row is too narrow for both |
| Segmented choice | `.nk-segmented` with `role="group"` and a name: a `<button aria-pressed>` per option, two to five short words, all as wide as the widest while there is room, applied at once; the chosen one wears a chosen chip's teal, which slides to it from the one pressed before (`static/segmented.js`, on a page that loads it) |
| Switch | `.nk-switch`: a `button` with `role="switch"` and `aria-checked`, the control of an on-or-off setting (#2951) |
| Refresh line | `.nk-refresh` (#3510, the NDS's `refresh`): a dot, `.nk-refresh-text` saying how old the data is, `.nk-refresh-retry` after a failure and a `.nk-icon-action` that turns while `aria-busy`; `data-state` is `live`, `manual`, `updating`, `failed` or `offline`. `.nk-refresh-pull` is the pull's mark on a phone. The shell draws both (`refresh.js`) from a screen's `live`, `liveFrame` and `refresh()`; a screen draws none |
| FAB and speed dial | `.nk-fab-menu` (#3509, the NDS's `fab`): a `.nk-fab-menu-items` (`role="menu"`) of `.nk-fab-menu-item` choices (a label each, 44 px, no icon) over its `.nk-fab`, always the round 56 × 56 plus with no label; `data-open` turns the plus into a close in ink over a scrim; `.nk-fab[aria-busy="true"]` shows a spinner. The extended FAB of #3153 is retired (owner, 2026-12-20). The shell draws it from a screen's `actions`, and leaves it out while the screen says `list: "table"` (#4690); a screen draws none |
| Menu | `.nk-menu` (#3153, Material 3 Expressive): `.nk-menu-group` boxes of `.nk-menu-item` entries, the destructive ones last in red (`data-danger`), `aria-checked` for a radio. Drawn by `menu(anchor, groups)` of `actions.js` |
| Dialog | `.nk-dialog` (#3153): the delete confirmation, a modal `<dialog role="alertdialog">`: `.nk-dialog-icon`, `.nk-dialog-title`, `.nk-dialog-text`, the command behind a "Show CLI command" button (`commandButton`, which opens the `.nk-cli` modal over the dialog, #3528), and `.nk-dialog-actions` with Cancel beside `.nk-button[data-variant="filled"][data-tone="error"]` (with `spec.tone: "primary"` the filled button has no tone and the dialog's `data-tone="primary"` colours the icon, which `spec.icon` names, #3527). Drawn by `confirm(anchor, spec)` of `actions.js` |
| Side sheet | `.nk-sheet` (#3153): a modal side sheet, 400 px at the right, the whole window under 600 px: `.nk-sheet-head` (`.nk-sheet-title`, a close), `.nk-sheet-body` with the Show buttons (`.nk-cli-show`), and `.nk-sheet-actions`, whose Cancel and Close follow the page's language. On a phone its buttons, and a dialog's, are 44 px high. Drawn by `sheet(anchor, options)` |
| Dialog | `.nk-window` (#4753, the NDS's `dialog`): one thing whole, centred over the screen, up to 1120 by 780 px or, with `data-large`, up to 1200 px, and the whole screen under 700 px. `dialog.js`'s `windowIn(box, { lang, close, large, keys })` fills the box of `modal(anchor, build)` and answers its places (`title`, `tools`, `body`, `foot`) and `end()`; F changes its size, and `keys` adds keys, none taken from a field or from the browser. `message-window.js`'s `messageWindow(box, options)` is a message in it (#4781): `.nk-window-cards` holds the text, what its kind says and its delivery, each a `foldingCard` of `card.js` with its facts as `.nk-fields`; the steps (`.nk-steps`) are at the foot. Where the window has 900 px inside, on a screen of 996 px, the cards stand whole in two columns; under it they fold, a text of more than seven lines is cut with Show more, and the browser keeps what is folded (`nereus.cards.room-message`). `text-size.js`'s `sizeControl(doc, { target, lang })` is the size of the text, in the header of its card, kept in the browser too (`nereus.text-size`) |
| Form dialog | `.nk-form-dialog` (#4870, the NDS's `form-dialog`): what a New screen opens in, up to 1040 by 720 px, or as tall as a short form with `data-size="fit"`, and the whole screen under 600 px: `.nk-form-dialog-head` (a close, `.nk-form-dialog-title` with the kind in bold, `.nk-form-dialog-scope`), `.nk-form-dialog-fail` (what the API refused, over the form), `.nk-form-dialog-body` and `.nk-form-dialog-foot`. Drawn by `form-dialog.js`'s `formDialog(anchor, options)`, whose `save` answers as a sheet's; the screen then marks the new row (`data-fresh` and a `.nk-fresh`; a data table's `fresh` and `reveal(id)`) |
| List one searches | `.nk-search-list` (#4870): a choice among many in a form, the field and its `.nk-search-list-options` under it in the form's flow; the option with `data-every` takes them all. At most 50 are drawn, and a `.nk-search-list-more` under them says to type more (#4871). With `found`, the one chosen is confirmed in a `.nk-search-list-found` under it (`data-found`, #4871). Drawn by `search-list.js`'s `searchList(doc, options)` |
| Choices | `.nk-choices` (#4872): a choice among a few that each need a line, a `.nk-choice` per option with its native radio; the one chosen is framed and shows its `.nk-choice-inner`, such as an `.nk-amount`, a number and its unit over a few amounts said whole. `.nk-count` under a text says how much of its most it has, `data-over` past it. Drawn by `choices.js`'s `choices(doc, options)` and `amount(doc, options)` |
| Popover and picker | `.nk-sheet[data-form="popover"]` (#3292): a bottom sheet under 600 px (`.nk-sheet-handle` on top), from 600 px a 400 px popover placed under its anchor over no scrim. Inside, `.nk-picker`, one choice in a tree: `.nk-picker-org` (the Organization, a button with `.nk-picker-org-trail` "Change" for a person in several), `.nk-find.nk-picker-find`, `.nk-picker-recent` (`.nk-chips` of the recent choices), `.nk-picker-head` (Up and `.nk-picker-title`) and `.nk-picker-rows` of `.nk-pick`: a `.nk-pick-choose` (`role="radio"`, `aria-checked`: `.nk-pick-radio`, `.nk-pick-tile` of two letters in an 8 px rounded square, `.nk-pick-title` over `.nk-pick-line`) and a `.nk-pick-drill` for a node with children; the opened node is the first row, `data-self`, a line under it. Drawn with `modal(anchor, build)` of `actions.js`; the context panel (`context.js`) is the first, its multi mode for the Projects an Environment serves (#3296) the second |
| Field | `.nk-field` (#3200): a label over a white input (`surface-container-lowest`); `data-required` puts a red asterisk after the label, `.nk-field-optional` says why one may stay empty, `.nk-field-help` a line under it; `data-invalid` gives a 2 px red border and `.nk-field-error`, in place of the help. A read-only input is transparent with a dashed border; `.nk-field-legend` is the one "* required" line. Drawn by `field(doc, spec)`, `legend(doc)` and `checked(root)` of `actions.js`; `mark(box, text)` puts or takes an error |
| Outcome | `.nk-outcome` (#4461, the NDS's `outcome`), over the whole side sheet: `.nk-outcome-wash` and `.nk-outcome-fill` grow from the pressed button, with `data-kind` `saved` or `failed`, the `.nk-outcome-mark`, the `.nk-outcome-title`, and when it failed `.nk-outcome-why` and `.nk-outcome-ways` (Try again, Back to the form). In a `.nk-dialog` (#4470) too, with Back in the place of Back to the form, over the whole window under 600 px (#4624). Drawn by `sheet(anchor, options)` and `confirm(anchor, spec)` when given `feedback`, and by `settle()` in a box of the screen's own |
| Snackbar | `.nk-snack` (#3153): `.nk-snack-text` in the action's own verb, an optional `.nk-snack-action` (Undo) and `.nk-snack-close`, above the status bar. Drawn by `snack(anchor, words, options)` |
| Refusal | `.nk-snack[data-refused]` (#3516, NDS M2): `.nk-snack-what`, `.nk-snack-why` and either a `.nk-snack-next` sentence or the step's `.nk-snack-action`, and `.nk-snack-close`; it stays until closed or taken. Drawn by `refused(anchor, { what, why, next })` |
| Picker, multi mode | `.nk-sheet[data-for="many"]` (#3296): the popover above with a box to tick per row (`role="checkbox"`), a `.nk-pick-subs` under a Project with children ("Select with sub-projects · N", which ticks it and those under it now, by name, or clears them) and Done in `.nk-picker-foot`; a tick keeps it open. `.nk-picker-scope` on top, no Organization and no All Projects; the active Project stays as it was. Drawn by the context panel's `chooseMany(anchor, {values, pick})` (`context.js`), for the Serves card of New environment and Edit Environment, the one way a form takes a Project: `make project-field` refuses a text box for one |
| CLI command | `.nk-cli` (#3295): the "CLI command" modal, a bottom sheet under 600 px (`.nk-cli-handle`), a centred dialog from 600 px, over the form that opened it: `.nk-cli-head` (`.nk-cli-title`, `.nk-cli-hint`), `.nk-cli-body` with the `.nk-term`, which scrolls inside only when the command does not fit, and `.nk-cli-actions` (Close, Copy: "Copied" for 2 s, announced by `.nk-cli-said`); Escape and the scrim close it and the focus goes back; 200 ms in, 150 ms out, none under reduced motion. `.nk-cli-button` opens it: the terminal glyph and "Show CLI command" in a form, the glyph alone as a `.nk-icon-action` in an item's header. Drawn by `commandButton(doc, command, {compact, words})` and `commandModal(anchor, command, words)` of `actions.js`. With a YAML (#3409), `codeButtons(doc, {command, yaml, words})` draws `.nk-cli-show`, "Show YAML" beside "Show CLI command"; both open the modal, titled "<name> as code", on their own view of `.nk-cli-views` (YAML, CLI) |
| Terminal | `.nk-term` (#3153): the decks' palette, dark in either scheme: `.nk-term-bar` (three dots, `.nk-term-where`, `.nk-term-copy`, "Copied" for 2 s with `data-done`) over a `pre` of `.nk-term-prompt`, `-cli`, `-group`, `-verb`, `-name` and `-opt`; a YAML's `-comment`, `-key`, `-value` and `-number` (#3409). Drawn by `terminal(doc, command)` |
| Logs | `.nk-logs` (#3791, the NDS's `logs`), in a side sheet: `.nk-logs-bar` (Follow, the terminal's text, the command) over `.nk-logs-box` (`.nk-logs-lines`, which scrolls, and `.nk-logs-state`, what the log says of itself). Drawn by `logs.js`'s `logsSheet(anchor, options)` |
| Terminal's text | `.nk-term-tools`: A−, A+ and Wrap lines, each a `.nk-term-tool`, the choice kept in the browser (`nereus.term`). Drawn by `term-tools.js`'s `termTools(doc, options)`, which writes `--nk-term-size` and `data-wrap` on its target |

A piece joins the kit when two screens use it. Approvals (`controllers/openfga/ui/`) is the first screen on it.

A small example of each, as a screen writes it inside a card or a pane:

```html
<div class="nk-tabs" role="tablist">
  <button class="nk-tab" role="tab" aria-selected="true">To decide <span class="nk-badge">4</span></button>
  <button class="nk-tab" role="tab" aria-selected="false">History</button>
</div>

<div class="nk-chips">
  <button class="nk-chip" aria-pressed="true">All</button>
  <button class="nk-chip" aria-pressed="false">Environments</button>
</div>

<div class="nk-summary">
  <span class="nk-summary-icon"></span>
  <b class="nk-summary-title">2 requests wait for you</b>
  <span class="nk-summary-line">the oldest for ten minutes</span>
</div>

<h2 class="nk-section">Today</h2>
<ul class="nk-list">
  <li><button class="nk-row">
    <span class="nk-row-icon"></span>
    <span class="nk-row-text"><span class="nk-row-title">staging</span><span class="nk-row-line">create, asked by bruno</span></span>
    <span class="nk-row-end"><span class="nk-row-time">10 min</span><span class="nk-state" data-tone="warn">Pending</span></span>
  </button></li>
</ul>
<button class="nk-fold">Show 2 expired</button>

<div class="nk-empty">
  <span class="nk-empty-icon"></span>
  <b class="nk-empty-title">Nothing to decide</b>
  <p class="nk-empty-text">A new request shows here.</p>
  <button class="nk-button" data-variant="filled">New request</button>
</div>

<div class="nk-setting">
  <div class="nk-setting-text"><span class="nk-setting-label">Live updates</span><span class="nk-setting-line">Lists refresh while the screen is visible</span></div>
  <button class="nk-switch" role="switch" aria-checked="true"></button>
</div>
```

## The shell

The portal draws the shell around every screen (#2944, ADR 0038's amendment: the portal owns the shell, the Split and loading). A screen draws none of it and declares what it needs, as the last section but one says.

| Piece | Size | What it holds |
| --- | --- | --- |
| Menu | on a phone a drawer behind its button, or a bar at the bottom with five entries or fewer; from 600 px 244 px pinned beside the content (from 1000 px on a first visit), or away behind its button (#3787) | the areas, each opening its Reefs and their kinds downwards in place, one at a time (`menu.js`, #4374), and at its foot the account, whose small menu holds Your profile, the theme, the language, Settings and Sign out |
| Top bar | 48 + 56 px | option G (#3323), at every width: the context (#3292) on a 48 px row of its own, a breadcrumb `org / … / project` of the current Organization and the active Project whose parts open the context panel (`context.js`), folded to `org / … / project` when it does not fit, after a phone's drawer button, which stays there at every depth (#3512, NDS NV1), or before a phone's avatar when the menu is the bar at the bottom; under it a 56 px row with the back arrow, which goes up one level, the path (the place and the item's name) large, and the search as an icon that opens the field over that row (Esc or ✕ closes it); no action of a screen's |
| Tabs row | 42 px | the screen's declared tabs, or a Reef's screens |
| Status bar | 30 px, 26 px on a phone | whether the screen is live and when it last read (on Environments the Live chip opens Live or Manual), the instance and the language |
| FAB | the round plus, 56 × 56, at the bottom right above the status bar | the screen's declared actions (#3509): one acts at the first tap, its name the plus's `aria-label` and tooltip; two to six open the speed dial "Create"; no label, whether an item is open or not |

A piece a screen floats at the bottom adds `var(--nereus-shell-bottom, <fallback>)` to its `bottom`, so it stays above the status bar and the phone's menu.

## A Reef's kinds need no screen of their own

One module, `reef-screen.js`, draws the kinds of every Reef (#3786, ADR 0022: a Reef's contract declares its screen and the portal draws it).

It reads `reefs/<reef>/screen.yaml`: the texts in each language and, for each kind, its fields, row, facts and states.

The fields are in the `Reef` kind (`cli/src/nereus/crds/reef.yaml`). `nereus reef apply` refuses a path, a state or an id the Reef's kinds do not have.

Only the texts of `row`, `delete`, `fixed`, `sentence` and `commands` may name a field as `{id}`. Every other text is shown as it is, and an `{id}` in it is refused.

An opened item has one card per subject: what uses it, a card per field of the sort `list`, what it points at, and its fields.

A kind that declares its `sentence` opens in tabs instead (#4867, `static/item-tabs.js`, `nds/patterns/item-tabs`), under a header that stays:

- **Overview:** the sentence, a row for each other tab, and why the item is not ready.
- **A tab per kind that names it:** each `reference` with `used` whose `to` is this kind, counted.
- **Details:** every field, what the item points at, and its lists.

Each `command` is a part of Commands, the terminal at the top right: a large dialog headed by the item's name, and on a phone a panel. The open tab is in the address (`?tab=`).

```yaml
sentence:
  ready:                       # at most two sentences, each a list of wordings
    - - {en: "Keeps messages for {max-age}.", pt-BR: "Guarda mensagens por {max-age}."}
      - {en: Keeps each message until one worker takes it., pt-BR: Guarda cada mensagem até um worker pegar.}
  pending: [[{en: Not ready yet., pt-BR: Ainda não está pronta.}]]
  failed: [[{en: It may take no messages., pt-BR: Pode não receber mensagens.}]]
  empty: [[{en: No writer publishes on it yet., pt-BR: Nenhum escritor publica nela ainda.}]]
  under: {en: "{access}"}      # a quiet line beside the state
commands:                      # a part each of the panel Commands, with the command to copy
  - {title: {en: Connect to it, pt-BR: Conecte-se a ela}, line: {en: "It is in the Secret {secret}.", pt-BR: "Está no Secret {secret}."}, verb: get, comment: {en: "The queue, as YAML", pt-BR: "A fila, em YAML"}, options: [{name: output, value: yaml}]}
  - {title: {en: See who publishes on it, pt-BR: Ver quem publica nela}, line: {en: Every writer., pt-BR: Cada escritor.}, verb: list, kind: writers}
```

- **Wordings:** the first whose fields all have a value is said.
- **States:** a kind with a state gives `ready`, `pending` and `failed`; `deleting` and `empty` are optional. A state with no sentence says the kind's `empty` text.
- **`empty` in a sentence:** it takes the place of `ready` when nothing names the object and every list that could was read.
- **An option's `said`:** its words inside a sentence, in place of its `label`.
- **Two sorts:** `duration` reads `5d` as 5 days, and `size` reads `32G` as 32 GB.
- **A command:** `comment` is the line before it, which Copy leaves out. Each of `options` has a line of its own, and only these are taken: `output` for `get` and `list`; `since`, `once` and `reads` for `follow`; none for `join`. `title` and `comment` are one line each. `kind` runs `list` on another kind of the Reef.
- **Details:** a field that is a sentence by itself is left out of it.

A field of the sort `reference` names another kind (`to`, `line`). It is a row of Points at, and `used` makes it a row of the other's Used by. Both open only what the person's own lists hold.

When a list that could name the object was not read, Used by says so and gives no count.

A kind's `name` lists the parts of the name a person reads: `[vault, name]` shows `default.oauth` as `default/oauth`, and the command says the same. Its last part is always `name`.

A kind with `delete` gets Delete on an opened item, for who may:

```yaml
delete:
  - {en: "Its copy, {copy}, is deleted.", pt-BR: "A cópia, {copy}, é apagada."}
  - {en: The source is not touched., pt-BR: A origem não é alterada.}
```

The confirmation shows these lines and asks for the name.

A line whose field has no value is left out, and the first 2 that remain are drawn. `nereus reef apply` refuses lines that together say more than 2 sentences or 20 words in a language.

A Namespaced kind declares its `delete` as any other. The API keeps such a kind in one namespace, and the portal sends no delete when a list holds two objects of one name.

A kind with `fixed` never changes, and says so under Fields. When the kind also declares a `delete`, only who may delete the object reads it:

```yaml
fixed: {en: "A build cannot change: create another.", pt-BR: "Um build não muda: crie outro."}
```

A kind whose Nereid writes no Ready condition and no phase says so. Its list has no sort by state, and its objects no chip or notice. An object being deleted, held by a gate or failed still shows it:

```yaml
stateless: true
```

`nereus reef apply` refuses it on a kind that declares `states`, reasons or phases, or whose CRD has a printer column over `.status.conditions` or `.status.phase`.

A kind whose objects sit in an Environment says so, as a secret's Bindings do. The portal shows each as `dev/app`, filters by the Environment and gives the fact `environment`:

```yaml
in: environment
```

A kind that lists the Environments it allows, as a Vault does, declares no `in`. Its field on `.spec.allowedEnvironments`, `as: reference`, shows their names, and a form asks for them as boxes to tick.

Only the kinds the API gives so may have that field (`reef_screen.LISTS_ENVIRONMENTS`).

`nereus reef apply` refuses it on a kind the API does not list by Environment, and refuses such a kind without it. The kind has no `form` and no `name`, and of the pieces below it takes `give` alone.

A reason is a code: a screen shows the `word` its `states` give it, never the code, which is in Show YAML.

What only one Reef has is a piece of the portal, which a kind names, drawn where can-i allows it. An unknown name draws nothing:

- `purge`: a Registry's button, and the card of what a purge deletes.
- `deploy`: a Delivery's Create and Edit, a sheet that says what the API's dry run answers and asks before it deploys.
- `logs`: a Delivery's button, which opens what it prints.
- `secrets`: a Workload's card of the secrets it receives, by Environment, and the form that adds one.
- `used-by`: a Secret's card of the Workloads that receive it, and the form that gives it to one.
- `value`: a Secret's New secret, on the plus for who may `create`, and New value, on an opened one for who may `apply`. Each opens the CLI command in the form dialog, with Copy, and sends nothing.
- `give`: a binding's Create and Edit, that same form, and the card of the paths and the variables its code reads.
- `live`: a Room's Messages card and its Watch live, which gives the item's pane to its messages as they arrive. A sheet over it (`room-sheet.js`, #4485) shows its agents (those here now, or those of the last 24 hours, for Triton deletes a Peer 24 hours after it leaves), with the filter, and one agent. A message opens whole in a window (`message-window.js`, #4753), as three cards (#4781), and its two sides lead to their agents and back. It takes the whole window by the person's choice, and its search (`room-search.js`) opens from the bar's.
- `tools`: the Installation's card of its MCP tools, a switch per rule of `.spec.mcp.tools`, for who may `apply` `core/tools`, and the form that gives a rule to another tool or a whole Reef. Anyone else reads On or Off.

```yaml
pieces: [purge]
```

A kind with `form` gets Create, on the shell's plus, and Edit on an opened item, for who may:

```yaml
form:
  - {field: engine, once: true}
  - {field: endpoint, from: {list: edge/endpoints, value: [reef, endpoint], line: [nereid]}}
  - {field: nameservers, confirm: {en: What it serves may stop answering., pt-BR: O que ele serve pode parar de responder.}}
  - {field: interval, help: {en: "Minutes or hours, 1m at least."}, example: 10m}
```

- The name comes first and the Mandate last, neither declared. The Mandate is asked when there are two or more; the only one, when it is not the default, is shown locked.
- A field's `id` is the name of the command's flag: `last-pull` is `--last-pull`. Nothing checks it for a Reef that Nereus does not ship.
- `from` reads only an item's own keys, and does not offer an item with a `/` inside a part it joins.
- The box follows the field: a reference, `from`, `options` or a boolean is a choice; a list with `options` is chips; any other list or map is one box, one element a line; the rest is a text box.
- A required list with `options`, or an `enum`, whose field has a `none` gets that word as one more chip: it sends `[]`. With no chip pressed the form says that the field is missing, so an answer nobody gave is never sent.
- A choice that may be left out has one more option for that, worded by its field's `none`, or "None" when the field has none.
- The type and whether it is required come from the CRD, in `GET /v1/screens`.
- `once` is asked at creation and shown locked on Edit. `confirm` asks for the object's name before a changed field is saved, whichever way it changed: the form tells no less from more.
- `confirm` may name the value that comes, `{new}`, with a `cleared` to say in its place when the box is emptied. `replaced` is said after either when there was a value, which it may name as `{old}`. A link is named by its host.
- `createWith` is the command Create shows: `create` (the default), `apply`, or `file`. With `command` there is no form: the plus opens the command to copy. An `apply` or a `file` replaces an object of the same name, which the form refuses, so the line beside the command says it.
- `applyWith` is whose `apply --from-file` an Edit shows: `reef` (the default, `nereus registry apply`), or `kind` for a Reef with no apply of its own (`nereus audit hold apply`).
- `fixed` keeps Create and takes Edit away.
- `note` says under the fields what an Edit does not change, to who may edit.
- `apiWrites` lists what the API writes when nobody gives it, as `[.spec.mandate]`: the form need not ask for it, one it asks may stay empty, and with `.spec.mandate` the form asks for no Mandate.

An edit sends the object's whole spec with the changed fields alone, so what the form does not show stays. When the API's answer holds another value than the one asked for, the form stays open and names the field.

`nereus reef apply` refuses a form that leaves out a field the kind requires, writes one path twice, or asks for a field named like a secret, in any part of its path (`clientSecret`, `tokens`, `token.value`).

A name is a guess: mark a secret's field with `format: password` in the CRD, which is always refused.

A kind with a `name` of parts has no form, nor one whose name alone is no address to write at. `nereus reef apply` says why:

- a secret's Binding: two Environments may share its name.
- a messaging Reader or Writer: the same.

A kind the API only changes, as the Installation, has an Edit and no Create. `GET /v1/screens` says so with `changes`, which no Reef declares, and the contract names the command:

```yaml
form:
  - {field: alias}
  - field: public-url
    confirm: {en: "The login line shows {new} from now on."}
    cleared: {en: The portal shows no login line until the next release.}
    replaced: {en: "A machine that signs in at {old} may be refused."}
changeWith: config installation set
note: {en: The CLI changes the names given.}
```

- An Edit sends `PUT` with the changed fields alone, an emptied one as `""`, so each is a text directly under `.spec`.
- A change that asks for the name is first sent as a dry run. A refusal shows before the name is asked, and the value saved is the one the API gave back.
- The command has a flag for every field of the form. The YAML shows what the form writes.
- It takes no `once`, `createWith` or `applyWith`.

A Namespaced kind may have one. The form writes `PUT /v1/<reef>/<plural>/<name>`, where the API keeps the object, and a Create never replaces one that exists.

A Build may be created with no name: the form sends `POST /v1/build/builds` with the spec alone, and opens the one the API named. `GET /v1/screens` says so with `nameless`, which no Reef declares.

A field of `.spec` and one of `.status` with the same last key and the same label are one line of the item, the status's: a form asks for the first.

A kind whose CRD declares `core.getnereus.dev/id-prefix` has an id for a name, as a messaging Topic: its NAME is unique only under its owner (ADR 0039).

`GET /v1/screens` says `identified: true` of such a kind, and its contract declares nothing more:

- What points at one says its NAME too, in a line, a fact and a field, once its list is read.
- The list, the title and the name a Delete asks for are its NAME. Put `{owner}` in its `row` and its `delete`, since two owners may share a NAME.
- Its address and its `get` and `delete` commands take the id.
- Create sends `POST /v1/<reef>/<plural>` with `{name, spec}`, and Edit writes by the id.
- The file an Edit shows has the NAME, never the id.
- One made before ids has no Edit and no Delete: the item names `nereus <command> apply`.
- No field of its form writes `.spec.name`: the Name box does.

A kind the API makes from a whole document, as a data Product from its contract, has a form of one entry, a box of several lines:

```yaml
form:
  - field: contract
    document: {en: Contract, pt-BR: Contrato}
    help: {en: "Paste the product's ODCS v3.2.0 file: its id is the product's name."}
    confirm: {en: "A new Team revokes every access."}
createWith: file
applyWith: kind
```

- `document` is the box's label, and `field` the name the API takes the text by. The API reads it, YAML or JSON, and takes the name and the spec from it: the page parses nothing.
- Create sends `POST /v1/<reef>/<plural>` with `{<field>: <text>}`. A taken name is refused.
- Edit starts from `GET /v1/<reef>/<plural>/<name>/<field>` and sends `PUT` with the same body, unless the stored text changed meanwhile. Its help says that comments and what Nereus does not keep are not there.
- Edit asks for a dry run first. When its answer has `takesAway`, the form asks for the name with the `confirm` sentence, and then reads the stored text again before the write.
- It is the whole form: no name, no owner, no Mandate, and no `once`, `from` or `example`.
- `nereus reef apply` refuses it for a kind whose route takes no document, or under another name.
- `GET /v1/screens` says with `createOf` whose list tells where the person may make one, as `GET /v1/teams/teams?creates=data/products`.

A `help` and a `confirm` say one sentence each.

A form that names `owner` says a person gives it, by the place chosen in the bar: the active Project, or the Organization with "All Projects".

- Create shows it locked, sends it as `spec.owner`, and gives the command `--owner project/<organization>/<project>`. A bar changed while the form is open changes nothing in it.
- The plus is drawn once can-i answers yes to `create` at that place. A bar with no Organization, or whose Project was not read yet, has no plus. A question that failed is asked once more, then with the next read.
- Edit shows the stored owner locked, and sends it as it is.

Everywhere a screen shows an owner (`{owner}`, the search, Fields), it is the path from the tree the bar reads. An owner outside that tree shows its id. The search finds an object by its owner's id too.

The tree is read again with the lists, at most once a minute, and each time a Delete or an Edit opens. When it is not read in a second, that sheet shows the id.

Leave `owner` out when the API writes it: Create is asked at the instance, and nothing is sent for it.

A kind made of another object, as a data Access of its Product or a Build of its Workload, is asked where that object sits. `GET /v1/screens` says so with `createAt`, the field that names it, which no Reef declares.

- The plus is drawn when `GET /v1/data/products?creates=data/accesses` gives any Product, or `GET /v1/catalog/workloads?creates=build/builds` any Workload, and the form offers those alone. It is one request, whatever their number.
- The list holds only what the person may see and where the API takes their create, one that a Gate would hold too.
- The bar's place changes nothing in it.

A screen never shows a namespace. A kind whose command asks for one gets no screen until it stops asking.

The portal's own addresses come first: a Reef named like one of them (`settings`, `teams`) gets no screen.

Write a Web Component, as the rest of this page says, only for a screen that is not a list of kinds.

## A Reef's widgets for the Home

A Reef offers cards for a person's Home as data too: `spec.widgets` of its `Reef` document, `reefs/<reef>/widgets.yaml` ([ADR 0050](../adr/0050-reef-widgets.md)). `nereus reef apply` checks it, and `GET /v1/portal/widgets` gives each person the ones they may read.

A field may be `null`, or not there, in an answer: the week's forecast in its first hours, or today's goal on a day off. The widget then says less, never a gap or the word `null`:

- `unit`, `line` or a line of `row` that names such a field is left out.
- `figure` is what the widget is for: when it names such a field, as the week's once the window reset, the widget shows its `empty` text.

## A new screen fills a frame

A screen's root is a frame of the kit: today the Split below. The frame takes the whole content area of the shell, and its panes scroll (#2942, the mockup `docs/specs/portal-pattern/pattern-v2.html`).

`make frame-ratchet`, one of `make checks`, holds the rule (#2954). It reads each Reef module that defines a custom element, each section of the portal's `index.html` and its other pages, and fails with the file named.

A screen passes when its code, or a module it imports from its folder, writes the frame's class. A screen with a layout of its own is a line of `scripts/checks/frame-allowlist`, with its reason; the list only shrinks.

| Named exception | Why |
| --- | --- |
| The wall (`#env-wall`, inside Environments) | a board for a shared screen, spec 0018 |
| The presenter's, the follow and the shared deck pages | a whole window for a slide, outside the shell |
| Usage's Week and Days | a board only Usage uses, beside its Days off on the Split (#2950) |
| Tide | until its own step of the redesign |

Every screen on the Split also has a screenshot baseline at 1440 x 900 and 390 x 844, in light and in dark, compared in `make deck-test`.

## The Split frame

Everything that lists items is a Split: a list at the left and the chosen item at the right (#2945, the portal's redesign #2942). Environments and Status (#2947), drawn by the portal itself, are on it.

Reef screens on it: Approvals (#2948) and the presentations Reef's Sessions, Decks and Staff (#2949), whose three screens stay the tabs row and share its `ui/frame.js`.

```html
<div class="nk-split" data-pane="list">
  <section class="nk-pane-list">
    <div class="nk-pane-head">summary, filter field, chips</div>
    <div class="nk-pane-rows">groups of rows</div>
  </section>
  <section class="nk-pane-item">
    <div class="nk-nothing" hidden>nothing chosen</div>
    <header class="nk-item-head">name, state, facts, notices</header>
    <div class="nk-item-bar">the command bar</div>
    <div class="nk-item-body">main column and side column</div>
  </section>
</div>
```

The frame follows its own width: a screen in a narrower slot still adapts. The window counts once: under 840 px it is always one pane (#4012).

`split.js` writes the widths reached in `data-width` (`600 748 1008 1256`), and the rules read it, never a container query (#3046).

Another element with widths of its own gets them from `measure(element, steps)`, which `split.js` exports: `measure(board, [1000])` writes `data-width="1000"` from 1000 px, and an empty one under it.

| Frame's width | A window of | What changes |
| --- | --- | --- |
| under 600 px | a phone | the item's header scrolls with its body, and the paddings narrow |
| under 748 px | under 840 px, whatever the frame's width (#4012), or under 992 px with the menu pinned | one pane at a time: the one `data-pane` names |
| from 748 px | 840 px with the menu away, 992 px with it pinned | the list is a 340 px column beside the item |
| from 1008 px | 1008 px with the menu away, 1252 px with it pinned | the tiles of a card sit four in a row, not two |
| from 1256 px | 1500 px, with the menu pinned | the item's body gets its 320 px side column |

| Piece | Markup |
| --- | --- |
| Frame | `.nk-split` with `data-pane` (`list` or `item`), `data-panes` (`one` or `two`), `data-wide`, `data-width` (the widths reached), `data-density` (`comfortable` or `compact`) and, when asked for with `splitFrame(frame, { list: "table" })`, `data-list` (`table` or `rows`, #4687): one pane at every width, the list a table where two would fit |
| Data table | `dataTable(document, {...})` of `static/data-table.js` (#4687, NDS `data-table`) draws `.nk-data-table` in `.nk-pane-rows`; the screen draws it while `frame.table()` says so, and its rows otherwise. With `select` (#4688) its rows are ticked: `.nk-data-table-strip`, on top of the card and always there, says what is ticked. With none ticked it says how many items there are, in the words of the table's `things(n)`, also in a list with no `select` (#4782). The strip's right end is the one place of the list's commands (#4766): `.nk-data-table-tools`, the `actions` that make something, or `.nk-data-table-acts`, what acts on the ticked rows, the main one last; what does not fit goes into a More button, as in the item's bar, and then the strip's sentence shortens; while rows are ticked it has `data-ticks` and a ground of its own; with `offers(item)` (#4694) only a row the person may act on has a checkbox, and a page with none has no checkboxes. Where the items drawn are a part of what exists, `draw` takes the whole as `every` (#4695), and a tick outside the list is said as not in it, never as gone. A column's `chip(item)` draws a state chip as the cell, and `fit` gives each column the width its longest words ask for. On the first column `lead(item)` (#4695) gives the names above an item, drawn quiet before its own in the same link, and `hint(item)` the link's title, where it goes. `deleteSeveral` of `static/delete-several.js` asks with the names, with `lineOf` what goes with each, sends one call each and says what became of each; with `none` it only says why nothing ticked can go, with no Delete. The filter is one field at the strip's start (#4887, `static/table-filter.js`), `.nk-data-table-find`: each word typed must be found, with or without its accents, in what a cell says or in the column's `find(item)`, when it has words the cell has no room for, and is marked with a `mark`. `column:word` asks one column alone, named by its label as one word (`can-be-given:`) or by its id, in any language; the column's `.nk-data-table-filter`, in its header, writes it in the field, and its header has `data-filtered` while the field names it. `/` goes to the field from anywhere in the table, and from a column's header writes that column; ArrowDown and Enter go from it to the first row, and Escape clears it from the field, a row or a header, after a menu, a dialog or the ticks. Another language writes the column's name again. The table owns the text, keeps it with its state and says `4 of 5 Projects`; a screen declares its columns and has no filter code for the table. Where the list is rows, `rowsFilter(document, { id, lang, rows, filter, redraw })` of `static/table-filter.js` is the same field for the `.nk-pane-head`, on the same text, which the table's `filter` holds: `filter.keeps(item)` says which rows to draw, and `draw(left, all)`, once they are in place, marks the words (a column's own only in its piece of the row's line, which `writeLine(node, dotted([[column, text], ...]))` writes), says how many are left in `.nk-rows-said` over them and, with none, puts Clear the filter in the `.nk-pane-none`; with no number, for a list that is not there, it says nothing. `clearFilter()` shows every item, and `rest()` is what takes the focus when what held it is gone. With `own` (#4689) it is a list of the opened item's, in its card. The rows that stay have the themes' tones (#4754): `--nereus-table-edge` for the strip and the foot, `--nereus-table-head`, `--nereus-table-stripe` for a zebra row and `--nereus-table-rule` for the lines under the header and over the foot, from the first moment of a read; a theme without them gets the kit's greys. At the right end of the foot `.nk-data-table-display`, the sliders, opens Display options: a screen draws none of it. `onChange` hears each change, `state()` is what the table shows and `restore(saved)` brings it back: a screen keeps it with `trail.keepView(name, value)` and reads it once with `trail.view(name)` (`back.js`), so a reload finds the table's page, sort, filter and ticks. What is kept is the signed-in account's alone: another one on the same tab never gets it. The scroll is not kept: the row last seen is scrolled into view |
| List's pane | `.nk-pane-list`, with its own scroll: `.nk-pane-head`, `.nk-pane-rows` and an optional `.nk-pane-foot` |
| List's head | `.nk-pane-summary` (a `.nk-dot` in the tone, a `b` title, `.nk-pane-summary-line` and a refresh `.nk-icon-action`), `.nk-find` (the filter field) and `.nk-chips` with a `.nk-chip-count` in each chip. The field and the chips fold with the button `splitFrame` adds to a head, right under its `.nk-pane-list`, that holds a filter field when the frame is made; with no `.nk-pane-summary` the refresh line takes the button (#4013, `static/list-head.js`, `nds/components/list-head`), and the first chip of a group is its default. The two are moved into a `.nk-filter-fold`, which goes up and comes down with the list (#4400), so a screen finds them by id or class, never as children of the head. A summary drawn again whole goes in a `.nk-pane-summary-text` inside the `.nk-pane-summary` |
| Row | `.nk-pane-row`, a `button` or a link, `aria-current="true"` when chosen: `.nk-pane-row-tile`, `.nk-pane-row-name`, a `.nk-state-chip` (or a `.nk-item-state`) and `.nk-pane-row-meta`, one line; `.nk-group-title` over each group and `.nk-pane-none` when nothing matches |
| State chip | An item's own state (an Environment, an invitation, a served Project's right), in its row and in its header: `stateChip(document, state, word)` of `static/state.js` draws `.nk-state-chip[data-tone]` (`ok`, `warning`, `error`, `quiet`, and `info` and `over` in `--nereus-info` and `--nereus-over`, a day under and over its limit on Usage, #3622), filled, never outlined; its tone comes from the state (#3515, `nds/components/state-chip`). Its word reaches 4.5:1 on its tint in both themes (the light theme's `--nereus-success-text` and `--nereus-warning-text` a shade darker than the dot), and a dimmed row (`data-dim`) fades its other pieces, never the chip. `make action-ratchet` counts a state written as plain text beside a name (`own-state`) |
| State | `.nk-item-state[data-tone]` (`ok`, `warn`, `error`, `neutral`): a dot and a word, for a value of a setting or a Nereid's state. The amber word takes `--nereus-warning-text`, darker than the amber of fills in the light theme. On the chosen row the word and its dot are 75% their tone and 25% the row's text, so the word keeps 4.5:1 (#4597) |
| Agent's mark | Who spoke (#4480, `nds/components/agent-mark`): `agentMark(document, ref, { kind, size, hue })` of `static/agent-mark.js` draws `.nk-agent-mark`, 24 (`small`), 32 or 56 px (`large`): an agent `<owner>/<agent>` in one of 12 hues, its name's (`hueOf`) or, in a room, the one `hue(ref)` answers (#4703): `roomHues(peers, worn)` gives each Peer of the room, the oldest first, the hue of its name unless one before it wears it or one that looks like it, then the free one farthest from those worn; `hueIn(hues, ref)` reads it and `paintHues(root, hue)` changes the marks in place. A changed fill of a theme changes the table `GAPS` too, which a test reads from the tokens; `kind: "person"` in a circle, `kind: "triton"` with the hexagon, `kind: "program"` with the gear (#4627), a missing name as a neutral mark. `agentPair(document, from, to)`, each side `{ ref, kind }`, is the two marks of a direct message in the place of one (#4672). In the room's list of agents, the square of one that is away fades and its letters do not (#4597). `agentName(document, ref, { kind, owner, app })` is the name beside it, always there, a program's `app` before its login; with `owner: false` it leaves the owner out, for a list whose agents have one owner (`manyOwners(refs)` says, #4551) |
| Rows of facts | What is known of one thing (#4480, `nds/components/fact-rows`), from `static/fact-rows.js`: `factCard(document, title, ...rows)` of `factRow` (an icon, a small label over its value; with `open`, a button with a chevron; a `value` that is a list has a line for each) and `factPair`, two facts side by side while both fit; `identity(document, ref, { kind, line, state, tone })` over the cards. Call `watchFacts(root)` once drawn, which also follows words that change, and what it answers when the root leaves |
| Message | One message of a room, or an ask with its answers, on one surface (#4480, `nds/components/message`), from `static/message.js`: `message(document, data, { lang, replies, open, details, onWhole })` is an `<li>` for `messageList(document, label)`; `answer(surface, data)`, `setAsk(surface, state)` and `setClaim(surface, state, when)` change it in place; an agent's owner always stands beside its name, and a direct message says who wrote to whom on one line, with the pair of their marks (#4672); `arrive(node, { burst })` plays its coming in and `settle(node)` ends its being new; `findIn(root, word, staysCut)` marks a word, or each of a list, whatever the case and the accents, and opens the text it is in, but for one `staysCut(id)` says the person cut; `seenBy(data, lang)` says who sees a direct one, the title of whom it is to; the data's `via`, `app` and `unattended`, what the sender declared (#4627), draw a program with the gear and a line under the name, `Automation · CLI`, `through`, what Triton found (#4668), says `claude.ai` in the channel's place, and `writerOf(data, lang)` says the same to another screen; `presence(document, { from, state, when }, { lang })` is the line of an agent that `came` or `left`. The time ends the card, on the text's last line when it fits there. A text over seven lines is cut, with Show more: call `watchMessages(root)` once, and what it answers when the root leaves. Its texts are only ever text, but for the exact id of another message (#4702): with `lead(id, link)` and `known(id)` among the options, "message here" is written in its place and here is a link that calls `lead`; `nameLinks(root)` says of each link whose message it leads to once that is known, `showFound(node)` gives the message it led to a colour that fades by itself, `writeText(node, text, options)` writes such a text elsewhere, and `saidOf(text, lang)` gives its words alone, for a line that quotes it |
| Bars of a live list | Around a list that grows by itself (#4480, `nds/components/live-list`), from `static/live-list.js`, each `{ node, draw(state) }` and hidden while it has nothing to say: `waitBar` (what waits for an answer), `newPill` ("3 new messages", in a box with a position), `filterBar` (the agents that show) and `searchBar` (which result of how many). `newDivider(document, why)` is the line in the list where what is new starts (`new`, `away` or `paused`). `news(document, room)` is the one sentence a screen reader hears: `add({ ask })` per message, `say(text)` for what is no message, `stop()` when the list leaves |
| Item's pane | `.nk-pane-item`, with its own scroll |
| Item's header | `.nk-item-head`, which scrolls away with the body: `.nk-item-top` (`.nk-item-tile`, `.nk-item-titles` of `.nk-item-title` and `.nk-item-line`), then `.nk-facts` (a `div` per fact, `dt` over `dd`; an optional `.nk-facts-end` for a control of the whole item, beside a `dl.nk-facts-list` that then holds the facts), then optional `.nk-notice[data-tone]` lines (`warn`, `neutral`, `error`, `warning`: a caution with an icon, #3526) |
| Why the name | What an item's name means and where it comes from (#1730, `nds/components/name-origin`), untrusted text in English on every screen: `rowMeaning(document, meaning)` of `static/name-origin.js` draws `.nk-pane-row-meaning`, last in the row's `.nk-pane-row-name` after a space, cut before the name; `drawOrigin(block, { nameOrigin, nameLink })` fills a `.nk-item-origin`, last in `.nk-item-top`, with the origin and its link, and hides it with no origin |
| Outside link | A link to a page outside the portal (#1730, `nds/components/outside-link`): `outsideLink(document, address, label)` of `static/outside-link.js` draws `.nk-outside`, the label, the site's host in `.nk-outside-host`, the icon `open-in-new` and "opens outside the portal", in a new tab with `rel="noopener noreferrer"`, 44 px high for a finger; `null` for anything but one `https` address |
| Item's command bar | The NDS's item header (#3514, #3800, `nds/components/item-header`): a portal screen builds the header and its bar with `itemHeader(document, { icon, ids, tags, own })` of `static/item-header.js`, puts `head` and then `bar` in the item's pane, and draws the controls with its `act({ primary, secondary, others, yaml, command })` and the close's words with `say({ close, back })`. `.nk-item-bar` stays at the pane's top while the header scrolls away: the list's fold (`.nk-item-widen` with `data-split-widen`), then `.nk-item-own` (the item's own actions, the main one first and Delete last, a `.nk-item-rule`, Show YAML and Command), then More and `.nk-item-close` with `data-split-close`. Each is a `.nk-bar-button`, an icon (`data-icon`) and a word, `data-danger` in the error colour. What does not fit gets `data-away` and is listed in More, which shows only then. On a phone, where the frame's list is a table on a desktop (#4689), the bar says two main actions in words and all the rest is under More. `others` are entries `{ id, label, icon, danger, run(from) }`, what a ⋮ would hold; `pane(node)` adds a pane button before Close. On one pane the fold and Close are gone and the close is `.nk-item-back` with `data-split-close`, over the title, the list it returns to ("‹ All Projects"). There, once the title scrolls away, the header puts `.nk-item-compact` at the pane's top (#3776), the way back, the name and its state, where the top bar does not name the item already (one opened inside a Project, an Organization or a team), and the bar stays right under it (`--nk-item-top`); a screen does nothing for it. The facts fold with `factsFold(document, facts)` of `static/listrow.js`, whose `set(onePane)` a screen calls at the end of each draw; the choice is kept per screen, by the facts' id. A Reef's screen builds the same from `element.itemHeader` (below) |
| Item's body | `.nk-item-body`: `.nk-item-main` and `.nk-side` |
| Card | `.nk-card` with a `.nk-card-title`; two that go together in a `.nk-card-pair`, side by side with the same edges where the element around them has `data-width="500"` (`measure(element, [500])`, #4012) |
| Tiles | `.nk-tiles > .nk-tile`: `.nk-tile-label`, `.nk-tile-value`, an optional `.nk-tile-note` and `.nk-meter > .nk-meter-fill` (`data-level` `warning` or `error`), or a `<progress class="nk-meter">` where the screen writes no style. A `.nk-tile-value` takes `data-level` too: `warning` writes the number in `--nereus-warning-text` (#4597) |
| Table | `.nk-table` inside `.nk-table-scroll`, with `.nk-table-link` and `.nk-table-note`: a piece inside a card, never a frame. In a card the box reaches the card's edges, scrolls sideways with a shade at a hidden edge, and is a named region with `tabindex="0"` (#3036) |
| Pairs | `dl.nk-pairs`: `dt` at the left, `dd` at the right |
| Nothing chosen | `.nk-nothing`: `.nk-nothing-icon`, an `h2`, one sentence and up to three `.nk-tile` with the list's numbers |

### Its behaviour

`split.js`, served beside `kit.css`, wires a frame and writes its three attributes:

```js
const frame = splitFrame(element, {
  words: () => ({ widen: "Hide the list", narrow: "Show the list" }),
  onClose: () => { /* nothing chosen: the route becomes the list's */ },
  onLayout: () => { /* one pane became two, or two one: draw again */ },
});
frame.set({ chosen: true });
frame.two();
```

- **Side by side**, a list opens with its first item chosen. A click on the chosen row, or on the close button, leaves nothing chosen, and the item's pane says so (`.nk-nothing`).
- **The item at the whole width:** the command bar's fold (`data-split-widen`, "Hide the list") folds the list away. The same button, or Escape, brings the list back with the item still chosen; the close button brings it back with nothing chosen. It is not kept between visits.
- **One pane** (under 748 px, or in a window under 840 px): the fold is not there. A tap on a row opens the item, and the shell's back arrow returns to the list.

The portal's own screens import `split.js`. A Reef's screen receives its URL as `element.split`, set beside `element.kit`, and imports it:

```js
const { splitFrame } = await import(this.split);
```

A screen keeps another body for a portal that sets no `element.split`.

The chosen item's header is the NDS item header (#3617, `nds/components/item-header`). A Reef's screen receives its URL as `element.itemHeader`, builds the header before `splitFrame` wires the frame, and draws the portal's glyphs when it gives no `icon`:

```js
const { itemHeader } = await import(this.itemHeader);
const header = itemHeader(document, { tags: "nk-item-state" });
itemPane.insertBefore(header.head, itemBody);
itemPane.insertBefore(header.bar, itemBody);
header.name.textContent = item.name;
header.act({ item: item.id, primary: [approve], secondary: [reject], others: [{ id: "copy-link", label: "Copy link", icon: "link", run: copyLink }] });
header.say({ close: "Close", back: "All Requests" });
```

A portal that sets no `element.itemHeader` is an older one: the screen keeps the same body it has with no `element.split`.

A screen that is a frame sets `data-frame="split"` on its host. The shell then gives it the whole content area, with no padding and no scroll of its own: the panes scroll.

A screen whose tabs are not all lists sets it only while a Split tab shows: Usage's Days off is a Split, its Week and Days a board of its own, inside the area's padding (#2950).

## Loading and the arrival

One attribute on a frame, `data-loading`, turns the skeleton on, and removing it plays the arrival (#2946). A frame is a `.nk-split`, one of its panes or a card.

```js
import { loading, settle } from "/split.js";

loading(frame, true);   // before the first data: data-loading and aria-busy="true"
drawPlaceholders();     // every piece, with words of a typical length, aria-hidden and inert
// ... the answer arrives ...
drawData();             // under the skeleton
loading(frame, false);  // the arrival plays
settle(pane);           // a row was chosen: the pane fades in
```

- **The skeleton needs the boxes.** The screen draws its rows, its header, its facts and its cards before the data, so each box is at its final size and nothing jumps. Environments draws them from `placeholder()` of `environments.js`, Status from `placeholder()` and `detailPlaceholder()` of `status.js`, through the same code that draws the data.
- **Never on a refresh.** A frame that already shows data keeps it while it reads again.
- **The shell has one of its own, for a screen it does not know yet** (#4512). A link to a Reef's screen opens at once when the last visit's list has it (#4929). Otherwise the portal has not read which Reefs are installed: until then the shell shows the title, where it has the word of that address, and the kit's skeleton in the place of a list's rows (the template `opening` of `index.html`). It never shows Status or the Home in between, and the address stays as it was asked. The same rows wait in the screen's panel until its module is read. When the read fails, Try again takes their place.
- **Draw the data first, then take the attribute away.** `loading(frame, false)` reads the styles once before it removes the attribute, so pieces drawn under the skeleton arrive from it.

| While `data-loading` is set | On arrival |
| --- | --- |
| Every word of the frame is hidden; the Split's text pieces, a `.nk-button` and any `.nk-skeleton` box shimmer (1.3 s) | The words fade in (0.3 s) |
| `.nk-dot`, a state's dot, `.nk-spark` and `.nk-chip-count` are hidden | They fade in |
| `.nk-meter-fill` is empty | It fills (0.7 s) |
| `.nk-grow` (a bar, a chart's area) is at its base | It grows (0.6 s), each sibling 60 ms after the one before |
| `.nk-draw` (a line with `pathLength="1"`) is not drawn | It draws itself (0.9 s) |
| `[data-count-up]` shows its number | `loading(frame, false)` counts it up from zero (0.7 s) |

`.nk-skeleton` is the box of a piece the kit does not know, a chart drawn by a library for one: it shimmers until the frame arrives. Status's chart cards are the first user of `.nk-grow`, `.nk-draw` and `[data-count-up]`.

Usage's board is the second (#2950): its bars grow, the week's line draws itself and the share used counts up.

A choice answers at once: `settle(pane)` sets `data-settle`, and the pane's pieces fade in with a 6 px rise (0.22 s); `.nk-pane-row`, `.nk-chip` and `.nk-tab` change colour smoothly.

With `prefers-reduced-motion: reduce` the placeholder is flat and nothing moves: no shimmer, no growth, no count.

## What a screen declares to the shell

A screen draws no bar, no tabs and no "updated" line of its own. When `element.appBar` is `true` it sends a `nereus-heading` event (bubbling, composed), and the shell draws what it says while that screen is shown (ADR 0038's amendment):

```js
this.dispatchEvent(new CustomEvent("nereus-heading", { bubbles: true, composed: true, detail: {
  title: "env-pr-2799",
  back: false,
  tabs: [{ id: "decide", label: "To decide", count: 4 }, { id: "history", label: "History" }],
  tab: "decide",
  actions: [{ id: "new", label: "New request", icon: "add" }],
  live: { on: true, every: 30, updated: "2026-12-08T14:10:00Z" },
} }));
```

| Field | What it is | The shell draws | The shell calls |
| --- | --- | --- | --- |
| `title` | the item's name, or nothing for the screen's own name | the page's one `h1`, after the screen's name, in the top bar | |
| `back` | the word for where the arrow returns; `false` for a title with no arrow (the item beside its list) | the back arrow | `element.back()` |
| `tabs`, `tab` | up to six `{id, label, count, mark}` and the selected id | the tabs row, a count as a badge and a mark as an icon (below); with no tabs (an item over its table, #4694), `tab` still marks the row of the menu | `element.tab(id)` |
| `actions` | up to six `{id, label, icon}`, what the screen creates (#3153); `icon` a name of `icons.js` | the FAB at the bottom right, the round plus (#3509): one action acts at once, its name the plus's `aria-label` and tooltip; two to six the speed dial "Create" | `element.act(id)` |
| `list` | `"table"` while the screen's list is a table (#4690): what its frame's `table()` answers, sent again from `onLayout`; anything else is rows. A heading that leaves it out keeps the last one, so a screen that stops drawing a table sends `"rows"` | no FAB: the screen gives the same `actions` to its data table, which draws them as buttons in its strip. As rows, in a window under 840 px or a frame under 748 px, the FAB is back | nothing |
| `arrange` | for a screen whose cards reorder (#3631, the NDS card): `"off"`, or `"on"` while they do | Arrange at the end of the tabs' line; in the mode Reset layout and Done in the tabs' place, and no FAB | `element.arrange("start")`, `("reset")` and `("done")` |
| `full` | for a screen that offers the whole window (#4484, NDS NV6): `"off"`, or `"on"` while it has it | nothing: the button is the screen's; `"on"` takes the shell's bars away | `element.full(on)` |
| `step` | the id of a view of its own that a phone's back leaves (a room's Live), or nothing | nothing | `element.step(id)`, `""` when it was left |
| `stepper` | on a desktop, the opened item's place in its table's order (#4689, NDS NV7): `{at, of, before, after}`, each side `{hash, name}` or `null` at an end; `stepperIn(ids, id, hashOf)` of `static/stepper.js` makes it | "5 of 6" beside the title, with a link to the item before and after; a step takes the item's place in the browser's entry | nothing: the address changes |
| `commands` | the opened item's buttons while its list is a table (#4691), up to ten `{id, label, icon, danger}`; send `[]` when it is rows, or has no item | the NDS item header's bar in the row under the top bar, after the tabs and a line: the item's own in the order sent, the destructive ones after them, Delete last, then `yaml` and `command`; what does not fit goes under More | `element.act(id, from)`, `from` the button pressed, for a dialog's or a menu's anchor |
| `tag` | one short thing to say of the opened item that is no state of its own (#4695, "Not the active Project"): `{text, title, quiet}`, or nothing | a tag beside the name from a window of 840 px, given up before the name is cut | nothing |
| `find` | the name of a search that a view of the screen's has of its own (a live room's, #4485), or nothing | the bar's search icon with that name, which opens that search; Ctrl K stays the portal's own | `element.find()` |
| `live` | `{on, every, updated, reading, failed, event}` (#3510): whether the screen reads on its own and each how many seconds, when a read last worked (milliseconds or an ISO time), whether one is in flight, and whether the last one failed (`true`, or `"ended"` when the sign-in ended). A screen that follows a stream adds `event`, when its last event came, and the chip reads "Live · event 4 s ago" (#4436) | the refresh line, for an element that also gives its frame as `liveFrame`; else the status bar's chip, which stops saying Live after two missed beats of `every` | `element.refresh()` |

A tab's `mark` (#4757) says that something behind it failed, seen from the other tabs too:

```js
tabs: [{ id: "overview", label: "Overview", mark: { tone: "failed", label: "1 Environment failed" } }]
```

`failed` is the only tone, and `label`, up to 40 characters of plain text, is the icon's title and part of the tab's accessible name.

A mark of any other shape, or with no words, is not drawn. It takes no room of the row, so no tab moves as it comes or goes.

An opened Project's Overview has one while a live Environment of it is failed. A phone has no Overview tab, so no mark there.

After a read that failed, the mark stays with the list of the read before, as the Overview does, and the refresh line says the read failed; a list never read, or refused, has none.

From a window of 840 px the shell is two rows (#4691, `nds/patterns/list-and-item`): the top bar, and the row of the tabs and the item's buttons.

Where it says the place and the item's name is the shell's: a screen never reads it.

In a short bar `static/bar-fit.js` says what gives way first, the item's name last.

A field left out keeps what was declared; `null` clears it. The screen owns its state: after `tab(id)` it sends the event again with the new `tab`. The older `action: {id, label}` still reads as a list of one.

### The whole window and a view of its own

A screen offers full screen with `full: "off"` in its heading and the button of `element.fullKit` (`full.js`) in a row of its own, since the shell's bars go:

```js
const { fullButton } = await import(this.fullKit);
const turn = fullButton(document, { lang: this.lang, press: (on) => say({ full: on ? "on" : "off" }) });
this.full = (on) => { turn.set(on, this.lang); say({ full: on ? "on" : "off" }); };
```

The shell answers every change with `full(on)`: the press, the browser's back, Escape, and the choice kept on this device when the screen opens. The screen says it back in its heading.

In full screen the top bar, the tabs' row, the status bar and a phone's menu go, and `--nereus-shell-bottom` is `0px`.

The shell keeps the content clear of the phone's edges. From 600 px a pinned menu stays, and one put away goes with its button.

A view of its own (`step: "live"`) is one more step of the browser's history, under full screen. Back leaves full screen, then the view with `step("")`, then the screen.

A reload or the browser's forward asks for the view again with `step("live")`. The screen declares it once it shows, and never calls `pushState`.

### A sheet of its own and the phone's back

A screen that opens a sheet of its own (a `<dialog class="nk-sheet">`, as the picker of Journeys, #4430) gives it a step of the browser's history. A phone's back then closes the sheet and leaves the screen where it is.

`layer` comes from `element.backKit` (`back.js`):

```js
const { layer } = await import(this.backKit);
dialog.showModal();
const leave = layer(window, () => dialog.close());
```

The function given runs once, when the step is left by the browser's back or by `leave()`. Every other way to close the sheet (Escape, the scrim, a choice) calls `leave()`, never `dialog.close()`, so no step is left behind.

### An item at an address of its own

A screen that opens an item in its place (one journey, #4431) gives it an address under its own, `#/<reef>/<tab>/<item>`, and reads it from the hash.

- **To open:** `location.hash = "#/<reef>/<tab>/<item>"`, once the list's own address is the one shown.
- **To return:** `this.trail.up("#/<reef>/<tab>")` (`back.js`, NDS NV2 to NV4). The browser's back walks the same step.

### New screens

A screen with a New of its own opens it in the form dialog (`nds/components/form-dialog`, #4870), from `element.formKit` (`form-dialog.js`), and finds one among many with `element.searchKit` (`search-list.js`):

```js
const { formDialog, landed, rescope } = await import(this.formKit);
const { searchList } = await import(this.searchKit);
const { snack } = await import(this.actionKit);
const saved = await formDialog(button, { title: ["New ", "Room"], scope, size: "fit", body, verb: "Create", busy: "Creating…", touched, lost, save, feedback });
if (saved === "held") {
  await this.load();
  snack(button, `Room ${name} waits for approval`);
} else if (saved) {
  this.fresh = name;
  await landed(button, { said: `Room ${name} created`, action: "Open", open, read: this.load(), row: () => this.rowOf(name) });
}
```

`searchList` also takes `least` (how many letters open the list), `lead` (the icon at the field's start) and `found(item)` (what confirms the one chosen).

It answers `refresh()`, for when `items()` answers others, and `plain()`, which leaves a text field that suggests nothing.

`formDialog` resolves `true` for what was made and `"held"` for what an approval holds: the second waits, and is never said to be made.

The screen draws the row of `this.fresh` with `data-fresh` and a `.nk-fresh` beside its name; `landed` shows the notice and gives that row the focus, unless the person went on to something else.

`rescope(body, text)` changes the place the header names. A screen given no `formKit` (an older portal) keeps the form it had.

### The cards: collapse and reorder

A screen of cards takes the NDS card (`nds/components/card`, #3631) from `element.cardKit` (`card.js`). It draws each card with its id, inside a `.nk-card-column`:

```html
<section class="nk-card" data-card="week" data-card-name="Week">
  <h3 class="nk-card-title"><span class="nk-card-name">Week</span><span class="nk-card-figure" hidden>58%</span></h3>
  <div class="nk-card-body">…</div>
</section>
```

`cardBoard` folds and moves them, and keeps the layout in this browser under `nereus.cards.<screen>`. Every redraw goes through its `draw`, which keeps the focus:

```js
const { cardBoard } = await import(this.cardKit);
this.cards = cardBoard(board);
this.cards.draw(() => { board.innerHTML = html; }, { screen: "usage-week", own: ["week", "today", "pace"], lang: this.lang });
```

The cards of an opened item fold and reorder the same way (#4429). In place of the figure, each may carry a `.nk-card-summary` after its name: the line that answers for it while it is folded.

- `data-stays` keeps the line on the open card too.
- `data-tone="warn"` or `"error"` marks what needs the person.

The board takes four more things:

```js
const form = phone ? "phone" : "desk";
this.cards.news("9101", ["now", "events"]);
this.cards.draw(redraw, { screen: `journey.${form}`, own, folded: phone ? ["steps", "events"] : [], item: "9101", lang: this.lang });
```

- `screen`: one name per form factor keeps one layout for the phone and one for the computer.
- `folded`: the cards folded in the screen's own layout, which `Reset layout` brings back.
- `item`: the opened item; the layout is the same on every one, the news is each one's.
- `news(item, ids)`: marks the item's folded cards with a dot, from the next `draw` until the card is drawn open on that item. News from before the first `draw` waits for it.

The same drag moves the rows of any list (#4432): `dragOrder(box, { pick, onDrop })`, also from `element.cardKit`.

- `pick(event)`: answers `{ handle, piece, pieces }` for a press on a handle, or null.
- `onDrop(piece, to)`: says the new place.
- The piece dragged has `data-dragging`, and the one it lands beside `data-drop`, `before` or `after`. The list draws both, and keeps its own buttons and keys.

### The item's actions: the kit's menu

Changing and deleting live on the item, never in the top bar (#3153): at most two actions in its header, the rest in its ⋮, and the same ⋮ on its row.

An item that is a screen of its own on a desktop has its buttons in the row under the top bar (#4691, `commands`).

`menu(anchor, groups)`, from `element.actionKit` (`actions.js`), draws `.nk-menu` and resolves with the id picked, or `null`:

```js
const { menu } = await import(this.actionKit);
const picked = await menu(more, [
  [{ id: "edit", label: "Edit", icon: "edit" }, { id: "events", label: "Events", icon: "history" }],
  [{ id: "delete", label: "Delete", icon: "delete", danger: true }],
]);
```

The destructive entries go last, in a group of their own.

A list whose items hold others is a tree: `treeNodes(document, [{ id, depth, row, fold }])` of the same module draws its rows, with one column for the chevrons only when a row folds (#4011).

A Reef's rows take the NDS list row's actions (`nds/components/list-row`, #3622) from `element.listRow` (`listrow.js`): `swipeRow` wraps a row whose `data-id` is its key, and `swipeList` gives the list its swipe, long press and hover, as in Usage:

```js
const { swipeRow, swipeList } = await import(this.listRow);
row.replaceWith(swipeRow(document, row, actions, (id, from) => act(row.dataset.id, id, from)));
swipeList(rows).hint(listShown);
```

A pick of Delete asks first with `confirm(anchor, spec)`: the item's name, the command behind a button, and a red button repeating the verb (`icon`, `tone: "primary"` for a confirmation that deletes nothing). Cancel holds focus.

Its request is `deletion(url, accessToken)`, sent through `busy`; a change's is `amendment(url, body, accessToken)` (a PATCH) or `replacement(url, body, accessToken)` (a PUT).

Once done, `snack` says it in the action's own verb, from `doneText`:

```js
const { confirm, doneText, sheet, snack } = await import(this.actionKit);
if (picked === "delete" && await confirm(more, {
  verb: "delete",
  name: "trial-env-1702",
  what: "The k3d cluster and its 3 workloads go away. This cannot be undone.",
  command: "nereus environment delete trial-env-1702",
})) {
  // ... the API call ...
  snack(more, doneText("Environment", "delete"));   // "Environment deleted"
}
```

A change opens `sheet(anchor, options)`: the screen's fields in `body`, the command behind "Show CLI command" (a function is read when pressed), and `save(body)`, whose `false` or promise of it keeps it open. It resolves `true` once saved:

```js
const saved = await sheet(more, {
  title: "Edit trial-env-1702",
  body: fields,
  verb: "Save",
  command: () => `nereus environment edit trial-env-1702 --owner ${owner.value}`,
  save: () => owner.value.trim() !== "",
});
```

A sheet given `feedback` ends in the outcome (#4461, NDS AF5): a panel that grows from Save over the whole sheet. `save(body)`'s promise says which, and Try again calls it again:

```js
const saved = await sheet(edit, {
  title: "Edit team payments",
  body: fields,
  save: async () => {
    const answer = await send();                       // the API's answer, never before it
    if (answer.held) { return () => sayItWaits(); }     // the form stays, and says that it waits
    if (answer.late) {                                 // nobody knows: read the item again before the form is back
      return { known: false, why: "The API did not answer in time.", next: "Check the team before you save again.", check: readAgain };
    }
    return answer.ok ? true : { why: "The API failed.", next: "What you typed is still in the form. Try again in a moment." };
  },
  feedback: { saved: ["Team ", "payments", " saved"], failed: ["Team ", "payments", " was not saved"], unknown: ["Team ", "payments", " may not be saved"] },
});
```

- **Green**, on `true`: it stays about 1.9 s, or until a tap or a key, then the sheet closes and resolves `true`. Read the screen again as soon as the API answered, so the green goes onto the saved item.
- **Red**, on `{ why, next }`: it stays until Try again or Back to the form, which keeps what was typed.
- **Signed out**, on `signin: true` in a red: Sign in again takes the place of Try again and signs in where the person is, so `next` says to copy what was typed first.
- **Neither**, on `false`: the form stays. A function in its place says why, called once no red covers the form. A `save` that returns `true` with no promise sent nothing, and just closes.
- **Unknown**, on `known: false`: a red titled `unknown`, for an answer that never came. `check()` runs before the form is back, and may resolve to a function, called once it is, that says what it read. `save` then compares with it.
- **Changed meanwhile** (#4545): `save` of an edit reads the object just before it writes, and `meanwhile.js`'s `metOf` compares each field.
  - Changed by somebody else alone: the form takes the value it has now.
  - Changed by both, to two values: nothing is sent. A red line says so, `sayNow` puts the value it has now under the field, and the typed one stays for the next Save.
- **The browser's back** keeps the form while the write runs, is Back to the form on a red, and leaves a green to end.

- **Held**, on `{ held: true }` (#4470): the sheet closes and resolves `"held"`, and the screen says that it waits.

A question ends the same way (#4470): `confirm` stays while the write runs, and the outcome fills the dialog, with Back in the place of Back to the form.

On a phone, under 600 px, it covers the whole screen instead, as a form's does (#4624). The question stays a dialog, and Back shows it as it was.

It resolves `true` once the green went, `"held"` when an approval holds the write, `false` when the person left:

```js
const ended = await confirm(more, {
  verb: "remove", name: "ana", what: "ana leaves the team payments.",
  send: async () => {
    const answer = await remove();
    // A "check" that resolves true found it done after all: the red turns green.
    return answer.ok ? true : { known: !answer.late, why: "The API did not answer in time.", next: "Check the list before you try again.", check: gone };
  },
  feedback: { saved: ["", "ana", " removed from payments"], failed: ["", "ana", " was not removed from payments"], unknown: ["", "ana", " may not have been removed from payments"] },
});
```

A `modal` of the screen's own calls `settle(box, close, button, { send, feedback, waits, back })` from its button; `waits` are its other controls and `back` takes the focus when the box is back.

`project-delete.js`'s `deleteDialog` does it when given `feedback`. `fails(answer)` gives the red's words when they are the screen's own (#4535).

`feedback` may be a function, read when the outcome is drawn, for a title that follows what was typed.

A title is its parts, before the name, the name and after it, so a name never breaks in two lines. A long reason scrolls, the two buttons stay in view.

A small or repeated action keeps `snack`.

A sheet that applies a YAML passes it too, and gets "Show YAML" beside the command's button (#3409); `words` holds the texts in the screen's language:

```js
yaml: () => ({ name: "staging", file: "staging.yaml", text: objectYaml("staging", edited()) }),
words: texts.cli,
```

A sheet's fields come from the kit. `checked(body)` marks each empty required field, focuses the first and answers `false`, so Save refuses:

```js
const { field, legend, checked } = await import(this.actionKit);
const project = field(document, { name: "project", label: "Project", value: "core", required: true });
body.append(legend(document), project);
await sheet(more, { title: "Edit core-1", body, save: () => checked(body) });
```

A screen's own large dialog, such as Environments' New environment (#3201), takes `modal(anchor, build)`, the sheet's modal. `build(box, close)` fills the `<dialog>` and returns what takes the focus first; it resolves with what `close` was given:

```js
const name = await modal(fab, (box, close) => {
  box.className = "env-wiz";
  box.append(steps, pane, footer);
  create.addEventListener("click", () => close("core-1"));
  return first;
});
```

With a phone's keyboard open and at least 300 px left, every modal keeps to what is in view (NDS PS3, `nds/guidelines/phone-sheets/`): `modal` writes `data-keys`, `--nk-view-top` and `--nk-view-height` on the `<dialog>`.

The kit's sheets, dialogs and CLI modal use them already; a large dialog with its own CSS does it itself:

```css
.env-wiz[data-keys] {
  top: var(--nk-view-top);
  bottom: calc(100% - var(--nk-view-top) - var(--nk-view-height));
}
```

A delete that takes other things along passes `typeName: true` to `confirm`: the red button wakes only once the name is typed.

`snack(anchor, words, {action, timeout})` shows one snackbar at a time and resolves with the action's label (`"Undo"`) or `null`.

A refusal, or "nothing changed", is `refused`, never a `snack` (NDS M2, `nds/guidelines/messages/`): what did not happen, why, and the next step, as the message's button or, when the step is another person's, a sentence.

A missing field throws a `TypeError`. It stays until closed or taken, and resolves `true` once `run` was called, else `false`. When `run` throws or rejects, `refused` rejects with that error: `run` says its own failure.

Another screen of the shell or another language closes it (#3516). One that arrives after the person left stays, over the screen they are on.

```js
const { refused } = await import(this.actionKit);
await refused(save, { what: "shop-dev was not saved", why: "The API failed.", next: { label: "Try again", run: put } });
await refused(save, { what: "shop-dev was not saved", why: "You are not allowed to do this.", next: "Ask an administrator of this Environment." });
```

- **Where:** in the anchor's open `<dialog>` when there is one, else in the anchor's root. It resolves `false` when that dialog closes or a redraw takes it away.
- **Escape** closes it, unless a menu, a dialog, a sheet or the drawer is open: that one takes the first Escape, and a refusal inside a dialog goes with it.
- **Focus:** closed from inside, it goes back to `anchor`, or to the nearest control when `anchor` is gone or disabled. Pass the control pressed.
- **Limit:** it does not take the focus when it shows, and Tab reaches it after the other controls of its root.

`terminal(doc, command)` returns a `.nk-term` to place anywhere. Its Copy puts the command on the clipboard as typed; when the clipboard refuses, it selects the command and says "Selected", never "Copied".

`commandBody(doc, command, words)` returns `{ body, foot }`, for a dialog opened on demand that holds a command: `words.lines` over the terminal, and the Close and Copy that `formDialog` takes.

A screen never calls `terminal` itself.

`logsSheet(anchor, { name, read, command })` of `logs.js` opens the logs of what runs. `read(signal)` answers the API's `Response`, a stream of plain text; closing the sheet ends it:

```js
logsSheet(button, {
  name: "hello-dev",
  command: "nereus workload logs hello@dev",
  read: (signal) => fetch("/v1/delivery/deliveries/hello-dev/logs?follow=true", { headers, signal }),
});
```

The signal ends a request the API did not answer yet; a Reef's `api.get(path, { signal })` takes it.

The page keeps the last 2,000 lines, or fewer when they pass 500,000 characters in all, each cut at 4,000. `lang` is the page's when not given, and `signin()`, when given, is the step offered once the sign-in ended.

The dialog, the sheet, the snackbar and the terminal joined the kit ahead of their second use, for #3154 and #3155 (ADR 0038's amendment).

`make action-ratchet` refuses a screen's own FAB, a menu outside the kit's, a screen's button in the top bar and a write sent outside `actions.js` (`raw-write`, NDS AF1, #3508), against `scripts/checks/action-allowlist`, which only shrinks.

Every row of tabs answers the keyboard the same way (#4495, `static/tabs.js`): Left and Right move the focus round the row, Home and End go to its ends. Moving opens nothing; Enter or Space opens the tab.

The portal listens once for every `role="tablist"` with `role="tab"` buttons, in a Reef's open shadow root too, so a Reef writes no key handler.

The first key pressed on a tab gives the row its `tabindex`: `0` on the focused tab and `-1` on the others, so Tab leaves the row in one step.

Once the focus is out, the chosen tab has the `0`, and Tab enters the row there.

A Reef draws `role`, `aria-selected` and no `tabindex`. The first Tab into a row just drawn then lands on its first tab, or on its last with Shift+Tab.

An older portal has no such keys: there every tab stays reachable with Tab.

A Reef with several screens keeps its screens as the tabs row, and a screen's own tabs are not drawn there.

### What a screen offers to the search

The top bar's field (Ctrl K) searches what the page holds: the destinations, the tabs a loaded screen declared, the Nereids and the Environments read, and the settings. It calls no API.

A screen may add its own items with an optional method, which the shell calls on mounted screens only, a moment after the last key:

```js
search(text) {
  return this.decks.filter((deck) => deck.title.includes(text)).slice(0, 5)
    .map((deck) => ({ title: deck.title, line: "Deck in Presentations", route: `#/presentations/decks/${deck.id}` }));
}
```

| Field | What it is |
| --- | --- |
| `title` | the item's name, which the text is compared with |
| `line` | where it is, under the name |
| `route` | the hash that opens it, one of the same Reef's screens (`#/<reef>/<tab>/...`) |

It answers a list or a promise of one. The shell keeps five items at most and drops an item with no title or with another Reef's route.

A name that starts with the text comes before one that only holds it.

## Your profile: a hub of sections

Your profile (#4373), at `#/profile/<section>`, opens from the account's menu at the menu's foot, or the avatar on a phone with its bar.

Its hub is a list of rows on the Split, each with one line of where things stand, and the section opens beside it from 840 px.

The core draws You, Sign-in and security, Access, Devices and keys, and Preferences. Settings in the account's menu opens Preferences: the look, the language and time, the lists and the menu, and About.

No screen named Settings is left, and `#/settings/<tab>/<setting>` still opens what it named.

A Reef adds to the profile with `place` in its contract's screen; `GET /v1/screens` passes it on. With no `place`, the screen is a destination of the menu:

```json
{"tab": "Notifications", "element": "nereus-devices", "module": "devices.js", "icon": "notifications", "place": "settings"}
```

On one pane the shell's bar names the section and its arrow is the only way back, to where the person came from. A plain link to `#/profile/<section>` inside a section keeps that step.

Both `settings` and `profile` make the screen a section named by its `tab`, at `#/profile/<tab>`; one placed in `profile` and named Devices joins Devices and keys.

A name the portal or another Reef already uses becomes `<reef>-<tab>`. A Reef that needs settings adds a section, never a new destination.

The portal sets `section = true` on the element and gives it no `split` and no `itemHeader`: the section's header is the profile's, and the element draws its cards with the kit's `nk-settings`.

The webpush Reef's two screens (`controllers/webpush/ui/section.js`) are the example.

A row says only what was read. The element declares its line with `summary` in `nereus-heading`, `{ text }` once it has an answer, or `{ state: "reading" }` or `{ state: "failed" }`:

```js
this.dispatchEvent(new CustomEvent("nereus-heading", { detail: { title, summary: { text: "2 browsers" } }, bubbles: true, composed: true }));
```

A section tells the person of a failed read on its own card, and does not dispatch `nereus-error`.

General's Density and Open the first item reach every Split through `split.js`: `prefs.js` keeps them on `<html>`, and a frame `splitFrame` wires gets `data-density`, and `frame.first()` says whether to open the first item.

```js
const frame = splitFrame(element, { words, onClose, onLayout });
const chosen = route || (frame.first() ? rows[0] : null);
```
