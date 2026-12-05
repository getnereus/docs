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
| Tabs | `.nk-tabs` with `.nk-tab` buttons (`role="tab"`, `aria-selected`), and an optional `.nk-badge` for a count |
| Section | `.nk-section`: a title over its rows |
| List and row | `.nk-list > li > .nk-row`: `.nk-row-icon` (40 px), `.nk-row-text` with `.nk-row-title` and `.nk-row-line`, `.nk-row-end` with `.nk-row-time` and `.nk-state[data-tone]` (`ok`, `warn`, `error`, `neutral`). A row that opens something is a `button` |
| Filter chips | `.nk-chips > .nk-chip` (`aria-pressed`) |
| Summary | `.nk-summary` with `.nk-summary-icon`, `.nk-summary-title` and `.nk-summary-line` |
| Empty state | `.nk-empty` with `.nk-empty-icon`, `.nk-empty-title`, `.nk-empty-text` and a `.nk-button` |
| Fold | `.nk-fold`: a text button that opens folded rows ("Show 2 expired") |
| Buttons | `.nk-button` (outlined), `.nk-button[data-variant="text"]`, `.nk-button[data-variant="filled"]`, `.nk-fab` |
| Settings row | `.nk-setting`: a label and a line, with a control at the end |

A piece joins the kit when two screens use it. Approvals (`controllers/openfga/ui/`) is the first screen on it.
