# NDS

The Nereus Design System (NDS) is the catalogue every portal screen is built from: each entry is a working page made of the portal's own modules, with a manifest that says what it is, how mature it is and who approved it (#3404).

No new screen is made without a mockup, the owner's approval and a versioned entry here.

## An entry

One folder per entry, under the folder of its kind:

```text
nds/
  components/list-row/
    entry.yaml    kind, maturity, version, approved or proposed (by, date), the mockup and the modules it shows
    index.html    the entry working, light and dark, at 390 px and on a desktop
```

The page imports the portal's modules (`controllers/nereus-portal/static/`), never a copy, so the entry and the portal cannot drift. `scripts/docs/tests/test_nds.py` refuses an `entry.yaml` without kind, maturity, version and exactly one of `approved` or `proposed`.

## Kinds

| Kind | What it is | Example |
|---|---|---|
| `component` | one piece a screen composes | `list-row` |
| `pattern` | pieces used together for one task | a wizard's steps |
| `screen` | a whole screen, built from components | the Teams screen |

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

## The themes

The themes are one list: `THEMES` in `controllers/nereus-portal/static/theme.js` (#3467). Settings, the header's theme button and every NDS entry read it, so a theme added to it is chosen in Settings and shown in the NDS with no other change. An entry page loads `theme.js` in its `<head>` and imports `nds/nds.js`, which draws the gallery (one frame per theme, each on a phone and on a desktop, and a picker at the top that shows one theme alone) and shows the theme named by `?theme=<id>`.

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
