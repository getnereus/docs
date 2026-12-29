# NDS

The Nereus Design System (NDS) is the catalogue every portal screen is built from: each entry is a working page made of the portal's own modules, with a manifest that says what it is, how mature it is and who approved it (#3404).

No new screen is made without a mockup, the owner's approval and a versioned entry here.

## An entry

One folder per entry, under the folder of its kind:

```text
nds/
  components/list-row/
    entry.yaml    kind, maturity, version, approved or proposed (by, date), the mockup, the modules it shows, its usage,
                  and what describes it on /nds/: its line, its drawing, the version each state came in
    index.html    the entry working, light and dark, at 390 px and on a desktop; on the site, live.html
  guidelines/action-feedback/
    entry.yaml    the same head, and its rules
    index.html    one block per rule (data-nds-rule="AF1"), the do beside the don't
```

The page imports the portal's modules (`controllers/nereus-portal/static/`), never a copy, so the entry and the portal cannot drift. `scripts/docs/tests/test_nds.py` refuses an `entry.yaml` without kind, maturity, version and exactly one of `approved` or `proposed`.

## Kinds

| Kind | What it is | Example |
|---|---|---|
| `component` | one piece a screen composes | `list-row` |
| `pattern` | pieces used together for one task | a wizard's steps |
| `screen` | a whole screen, built from components | the Teams screen |
| `guideline` | rules that cross components and screens, with no pieces and no task of their own | `action-feedback` |

A card, a row or a sheet is a `component` even when one screen alone uses it: only an entry of kind `screen` takes a screen off `scripts/checks/nds-screen-allowlist` (`serves-deployers` became a component for that, owner, 2026-12-19).

## Usage

A component, a pattern and a screen say how they are used in `usage:`, six lists of one-line sentences, drawn by the docs build on the entry's page, and by `nds/nds.js` above the gallery (#3508):

```yaml
usage:
  when: [When to use it.]
  not-when: [When not to, and what to use instead.]
  states: ["open: its actions uncovered."]   # "<name>: <sentence>"
  content: [What it holds, in which order.]
  do: [What to do with it.]
  dont: [What not to do.]
follows: [action-feedback]   # the guidelines it implements
components: [list-row]       # a pattern's or a screen's pieces
```

`usage:` is required from Beta on; an Alpha entry is free to change and may go without it (owner, 2026-12-19). Each state's name has an element with `data-nds-state="<name>"` on the entry's page (written as `data-nds-state="<name>"` or `dataset.ndsState = "<name>"`), so the page shows every state it names. A state is best drawn in its own child of `.nds-demo`: on the site it shows alone, and where one child holds several states the one chosen is outlined.

## What describes an entry

Three keys of `entry.yaml` say how `/nds/` presents the entry (#3672). They are descriptions, not the entry: writing or changing one bumps no version and needs no approval. A new entry brings its `line`, and its `drawing` unless it is a guideline: `scripts/docs/tests/test_nds.py` refuses one without them. `since` may be left out while every state came in the same version.

```yaml
line: Folds to its header; a board of them reorders.
since: {expanded: 0.1.0, summary: 0.3.0}
drawing: >-
  <span class="nds-box nds-pad"><span class="nds-row"><b>Now</b>{icon:expand-more}</span></span>
```

| Key | What it holds | Without it |
|---|---|---|
| `line` | one line of at most 80 characters, under the entry's name | no line |
| `since` | for a state, or a guideline's rule, the version the entry first named it in; the ones of the entry's own version come first, under "New in"; it names every state, none above the entry's version | one list, in the order of `usage:` |
| `drawing` | a small picture of the piece for its card, 176 x 112 px: `b`, `br`, `i` and `span`, with `class`, `data-hue`, `data-on`, `data-tone` and `data-variant`; `{icon:<name>}` is an icon of `icons.js` | the entry's title; a guideline draws its rule ids, filled where a check holds the rule |

A drawing uses the kit's own classes (`nk-button`, `nk-chip`, `nk-state-chip`...) and, for the rest, the shapes in `nds/nds.css` (`nds-box`, `nds-row`, `nds-bar`...); its colours come from the theme.

## Guidelines and their rules

A guideline's rules are data in its `entry.yaml`, each `{id, rule, check | judgement}`, exactly one of the two:

```yaml
rules:
  - id: AF1
    rule: A control that sends a write goes through the kit's busy button.
    check: action-ratchet raw-write                # <check> <counter>, a script of scripts/checks/ and one of its KINDS
  - id: AF3
    rule: While its write runs the control is disabled and marked aria-busy.
    check: controllers/nereus-portal/test_actions.mjs   # or a test's path in the repository: test_*.py, test_*.mjs or *.test.*
  - id: AF5
    rule: The outcome is said where the person looks.
    judgement: no check reads the words' meaning     # why no check can see it
```

Known limits of AF1's counter (`raw-write`): a write behind a screen's own helper counts where the helper sends it; a read sent as POST (`can-i`) counts; a method held in a variable, or lowercase in an unlisted callee, is not seen.

A code comment, an allowlist reason and an issue cite a rule by its id: `NDS AF1`. An id is used once in the whole NDS. A new counter's allowlist is seeded with today's breaches and only shrinks (`docs/agent/checks.md`).

The maturities keep their meaning for a guideline: Alpha, written, its checks may still be missing; Beta, its checks run, with an allowlist of today's breaches that only shrinks; Stable, only when every allowlist its checks name is empty for the rule's counter (owner, 2026-12-19), so Stable on the `/nds/` page means the portal obeys it.

A guideline about moving between screens may also list `journeys:` (#3513), walked in the portal by one test (`docs/presentations/tests/test_back_journeys_browser.py`): from `start`, the `clicks` (selectors, in order) reach `opens`, the last control says `says`, then each Back reaches the next route of `back`. A `{name}` is an id of the test's stand-in API. A journey from a table to its item (#4689, NDS NV7) is walked at the one `size` it names, goes back by its `leave` control or the browser's own back, and finds the words of `shows` in the table's foot.

```yaml
journeys:
  - name: an Environment opened from a Project
    start: "#/projects/open/{payments}"
    clicks: ['#projects-rows [data-id="shared-qa"]', '#projects-one [data-role="env-screen"]']
    opens: "#/environments/shared-qa"
    says: Open in Environments
    back: ["#/projects/open/{payments}/environments/shared-qa"]
```

## What nds-check refuses

`make nds-check` (`scripts/checks/nds-check`) refuses, besides a screen with no Stable entry and an action of the mockup with no issue (#3407):

- a Beta or Stable component, pattern or screen with no `usage:`;
- a `modules:` that is no list of paths;
- a state with no `data-nds-state` on its page;
- a rule with neither `check` nor `judgement`;
- a `check` that is not a check of `scripts/checks/` with counters (`KINDS`) and one of them, nor an existing test file of the repository (`test_*.py`, `test_*.mjs`, `*.test.*`);
- a rule id used twice in one guideline or across them;
- a `follows` name that is no guideline, a `components` name that is no entry;
- a Stable guideline whose allowlist still has a line of its counter;
- a `line`, a `since` or a `drawing` that is there and breaks its shape (the page is still built, without it).

One screen module is held by a pattern and needs no entry of kind `screen` (owner, 2026-12-24): `reef-screen.js`, which draws every Reef's screen, by the entry `nds/patterns/reef-screen`. The entry must be of kind `pattern`, approved, and list the module. Every other screen needs its own Stable entry.

`scripts/docs/tests/test_nds.py` holds the shape of `usage:` and `rules:`, and fixtures for each refusal.

## Maturities

| Maturity | Meaning |
|---|---|
| `Alpha` | drawn and approved, used by one screen at most; it may change without notice |
| `Beta` | used by the portal; changes bump the version and keep the approval |
| `Stable` | used by every screen it fits; a change needs a new approval |
| `Deprecated` | kept until no screen uses it; never in a new screen |

## Propose and approve an entry

1. Draw the mockup (`docs/specs/<spec>/*.html`) and open an issue that links it.
2. The owner reviews it and approves it in the issue, naming the day.
3. Build the entry: the module in the portal, its page here and `entry.yaml` with `approved: {by: owner, date: <day>}` and version `0.1.0`. An entry may instead be published as `proposed: {by: <agent>, date: <day>}`, its page showing the banner "Proposed: awaiting the owner's approval": the owner approves it on the published `/nds/` page, and the approval swaps `proposed` for `approved` and drops the banner in a small PR.
4. A change to an entry bumps its version; a new maturity or a changed look needs the owner's approval again.

A guideline has no mockup step: it is published as `proposed` and approved on the published `/nds/` page.

## The themes

The themes are one list: `THEMES` in `controllers/nereus-portal/static/theme.js` (#3467). The profile's Preferences and every NDS entry read it, so a theme added to it is chosen in Preferences and shown in the NDS with no other change; the menu holds Auto, Light and Dark alone (#4374).

An entry page loads `theme.js` in its `<head>` and imports `nds/nds.js`, which draws the entry's usage or rules and the gallery (one frame per theme, each on a phone and on a desktop, and a picker at the top that shows one theme alone) and shows the theme named by `?theme=<id>`.

The usage and the rules come from the `entry.json` the docs build writes beside `entry.yaml` (#3508); served from the repository's tree, without it, they are not drawn.

To add a theme:

1. Write `controllers/nereus-portal/static/themes/<id>.css` like `themes/dark.css`: only colour tokens (`--page`, `--card`, `--line`, `--text`, `--muted`, `--primary-bg`, `--primary-text`, the `--nereus-*` and `--md-sys-color-*` roles), scoped to `:root[data-theme-shown="<id>"]`.
2. Add one line to `THEMES`: `{ id, name, base: "light" | "dark", bar, sheet: "themes/<id>.css" }`. `base` is the device scheme Automatic follows (the first theme of a base is the one Automatic shows) and the browser's `color-scheme`; `bar` is the status bar colour. Add `names: { "pt-BR": "..." }` for a label in Portuguese.
3. Optional: put the markers `/* BEGIN m3-tokens ... */ /* END m3-tokens */` (copy them from `themes/dark.css`) in the file and run `controllers/nereus-portal/m3-tokens`, which writes the `--nereus-*` roles of the theme's base over its palette.
4. Add the stylesheet to `SHELL` in `static/sw.js` and bump its cache name.

```bash
make nds-check
make docs-build
```

The docs site publishes this folder under `/nds/` (`scripts/docs/nds`, run after every build):

```bash
make docs-build
```

Of the portal (`controllers/nereus-portal/static/`) the site serves only what the pages use: every script, stylesheet and module they link or import, and what those import, followed transitively (`import`, `export ... from`, `import()`, `@import`), plus the themes' stylesheets, which `theme.js` loads by a path built at run time (#3429). The set is derived from the pages, so `modules:` in an `entry.yaml` is documentation, never what gets published; a reference to a portal file that does not exist stops the build with the page's name.

`/nds/` itself is an index of every entry, a tab per kind, what waits for the owner's approval first: `scripts/docs/nds` generates it from the `entry.yaml` files at every build (#3669), so a new entry shows up there without an edit. The docs site's Reference links to it.

Each entry's page is generated too (`scripts/docs/nds_pages.py`, #3672), as the mockup `docs/specs/nds-index/index-v1.html` draws it: its states one at a time, when to use it, what to do, and its facts. The address alone chooses the tab (`#when`, `#do`, `#about`) and the state (`#state-<name>`, or a rule's id, `#AF1`), so each has a link and opens with no script. The entry's own `index.html` is published beside it as `live.html`, and the page frames it once per theme, `live.html?theme=<id>&show=<state>`; opened alone, it is the gallery of every state in every theme.
