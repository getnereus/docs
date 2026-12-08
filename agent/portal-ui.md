# Portal UI

How to build a Reef's screen in the portal so every screen shares one look (#2703): compose the portal's kit, take every color from the portal's tokens, and let two checks hold the line.

## Build with the kit and the tokens

- **Compose the kit's pieces, never draw your own.** The kit is `controllers/nereus-portal/static/kit.css` (#2705); its header lists the pieces (`.nk-tabs`, `.nk-section`, `.nk-list` and `.nk-row`, `.nk-chips`, `.nk-summary`, `.nk-empty`, `.nk-fold`, `.nk-button`, `.nk-fab`, `.nk-setting`, `.nk-desk`, the desktop's 1440 px centred frame from a 1280 px window, #2816). A screen links it inside its shadow root from the URL the portal gives it (`element.kit`). A piece joins the kit when two screens use it.
- **A screen that lists items is a Split** (#2945, the redesign #2942): the kit's `.nk-split` frame, a list at the left and the chosen item at the right, with its behaviour in `static/split.js` (one pane or two by the frame's own width, the item at the whole width, nothing chosen). Its pieces and widths are in `docs/reference/portal-kit.md`; the kit asks every width of the frame with a container query, never of the window.
- **Take colors from the Material 3 tokens.** A Reef's stylesheet (`controllers/<reef>/ui/*.css`) uses `var(--md-sys-color-*)` and the other `--md-sys-*` tokens the portal sets, so the screen follows the portal's theme. A literal color is allowed only as the token's fallback, for a screen shown by an older portal: `var(--md-sys-color-primary, #000)`, also nested as `var(--md-sys-color-primary, var(--nereus-accent, #000))`.
- **Float over the shell, never under it.** The portal's shell (#2944) keeps a status line at the window's bottom, and a bar under it on a phone. A piece a screen floats there (the kit's `.nk-fab`, a snackbar) adds `var(--nereus-shell-bottom, <fallback>)` to its `bottom`: the portal sets it on the page and a custom property reaches the shadow root. The shell is the portal's: a screen never draws a menu, a top bar, a tabs row or a status bar of its own.

## The checks

- **The color ratchet** (`make color-ratchet`, one of `make checks`, #2707): `scripts/checks/color-ratchet` counts, per Reef stylesheet, every hex, `rgb()` or `hsl()` color outside the fallback of a `var(--md-sys-*, ...)`, and compares it with `scripts/checks/color-allowlist`, which holds today's counts and only shrinks. A new color fails with its file and line; a removed one fails too until its file's count is lowered in the same PR. A file not listed has a count of 0, so a new screen starts clean.
- **The screenshot baselines** (#2706, in progress) catch the visual drift a color count cannot see: a piece that moves, a spacing that changes, a token the portal renames.
