# 0038. The portal owns the bar and a kit of pieces, and a Reef's screen composes them

!!! note "In short"
    The portal draws the top app bar and the navigation; a Reef's screen only declares its title and back arrow. The portal serves a versioned kit of pieces built on the `--md-sys-*` tokens, and a screen composes it instead of drawing its own. A piece joins the kit when two screens use it. A colour ratchet and screenshot baselines in the checks hold the line. Status: Proposed (2026-12-05).

**Status:** Proposed (2026-12-05)

## Context

ADR 0022 (reef screens in the portal) lets a Reef add a screen as a Web Component its Nereid serves, with its own shadow DOM and its own styles, and named seven `--nereus-*` custom properties as its theme. By 2026-12-04 three screens (Approvals, Environments, Presentations) each drew their own header, tabs, rows and chips. On the phone the owner found "it got messy after the last changes": the menu button and the avatar sat on two lines, and no two screens followed one pattern (#2703, the portal's screens share one look). The eight Reef stylesheets held 124 six-digit hex colours, 54 of them outside any `var(...)`; Approvals used `--md-sys-*` and Presentations `--nereus-surface-container-*`, neither in ADR 0022's list.

The owner asked "What will keep visual cohesion for the next screens?". A second opinion on the Fable model proposed an order, which the owner approved on 2026-12-04, with this ADR written last, from what the first slices proved. They are delivered:

- #2704 (the portal owns the top app bar): the menu, the screen's title, its actions and the avatar on one line.
- #2705 (a `kit.css` served by the portal): tabs, section, list row, filter chips, summary, empty state, fold, buttons and setting row, with Approvals rebuilt on it.
- #2709 (Environments, Presentations, Devices and the drawer on the kit): the drawer in three groups.
- #2730 (Presentations Staff on the kit): a screen that opens one item sets its title and back arrow in the portal's bar through a `nereus-heading` event.

## Decision

**The portal owns the top app bar and the navigation, and a screen declares its title and actions.** The bar (the menu, the title, the actions and the avatar) and the drawer or tab bar are the portal's, drawn once, outside every screen. The portal tells a screen it owns the bar by setting `element.appBar = true`. A screen that opens one item dispatches `nereus-heading` (a `CustomEvent`, `bubbles` and `composed`, whose `detail` is `{title, back}`); the portal shows that title and a back arrow in its bar and calls the screen's `back()` when the arrow is tapped; a `title` of `null` gives the bar back to the portal. A screen given no `appBar` (an older portal) draws its own heading, as before. A screen never draws a second bar of its own.

**The portal serves a versioned kit of pieces, built on the `--md-sys-*` tokens, and a screen composes it.** The portal gives each screen the kit's URL as `element.kit` (today `/kit.css`, served and versioned with the portal, so a new kit reaches the phone with the next portal), and the screen links it first in its shadow root, before its own stylesheet. The kit's pieces use only the portal's tokens: the Material 3 system tokens (`--md-sys-color-*`, `--md-sys-shape-*`) and the portal's type scale; each fallback is the dark scheme, for a screen shown by an older portal. A screen's own stylesheet holds only what is its own (layout, a piece no other screen has) and reads colours from the same tokens. The contract between the portal and a screen's look is the tokens and the kit, not a private list of properties: ADR 0022's theme line says so (rewritten on 2026-12-05).

**A piece joins the kit when two screens use it.** A piece only one screen needs stays in that screen's stylesheet; when a second screen needs it, it moves to the kit, both screens use the kit's piece, and the kit's header lists it. The kit never grows ahead of its uses, and no screen keeps a copy of a piece the kit already has.

**The checks enforce it, in two layers:**

- #2707 (a ratchet in `make checks`): a colour in a Reef stylesheet (`controllers/*/ui/*.css`) appears only as the fallback of a `var(--md-sys-*, ...)`, with an allowlist of today's exceptions that only shrinks.
- #2706 (a screenshot baseline of Approvals at phone width, light and dark, compared in the checks): a change that moves the look shows as a difference to review.

## Prior art

These are the sources of the second opinion behind #2703:

- **Shopify App Bridge and Polaris** ([App Bridge](https://shopify.dev/docs/api/app-bridge), [Polaris](https://polaris.shopify.com/)): the admin owns the title bar and the navigation, and an embedded app declares its title and actions through App Bridge instead of drawing them; Polaris is the shared set of pieces apps compose.
- **Backstage's core components** ([Backstage](https://backstage.io/docs/getting-started/app-custom-theme/)): a plugin's page composes the app's `Page`, `Header` and `Content` and follows its theme, rather than styling a page of its own.
- **Material 3 design tokens** ([Design tokens](https://m3.material.io/foundations/design-tokens/overview)): reference tokens feed system tokens (`md.sys.color.*`, `md.sys.shape.*`), which feed component tokens; a component reads the system layer, so one theme changes every screen.
- **Salesforce Lightning Design System's styling hooks** ([Styling hooks](https://www.lightningdesignsystem.com/platforms/lightning/styling-hooks/)): CSS custom properties are the public contract that crosses the shadow boundary of a component, and anything else is private.
- **The "two uses" rule** ([GOV.UK Design System contribution criteria](https://design-system.service.gov.uk/community/contribution-criteria/), [EightShapes](https://medium.com/eightshapes-llc)): a component is added to the shared system once it is shown to be useful in more than one service or product, not ahead of a need.

## Consequences

- Every screen shares the bar, the tabs, the rows and the chips; a new screen starts from the kit and writes little CSS of its own.
- ADR 0022's element keeps its shadow DOM and its own stylesheet; what changes is what it reads: the tokens and the kit, not seven `--nereus-*` properties.
- A change to the kit changes every screen at once: the screenshot baselines (#2706) show it, and the kit's pieces are changed with that in mind.
- The kit is versioned with the portal, not with a Reef: a Reef that needs a new piece asks the portal for it, or keeps it as its own until a second screen needs it.
- `appBar`, `kit` and `nereus-heading` are additive to ADR 0022's interface: `contractVersion` stays, and a screen shown by an older portal falls back to its own heading and the kit's dark fallbacks.

**Open questions:**

- How far the kit's version is pinned: today a screen links whatever kit its portal serves; whether a screen may ask for a kit version, and what a breaking change of a piece means, is undecided.
- Whether the kit's pieces become custom elements of their own one day, instead of classes in a stylesheet.
- ~~How a screen declares its actions for the bar.~~ Settled by the amendment of 2026-12-08 below: a field of the same `nereus-heading` event.

*Origin: the owner's decisions of 2026-12-04 in #2703, after a second opinion on the Fable model, and the slices delivered on 2026-12-04 and 2026-12-05 (#2704, #2705, #2709, #2730); raw data in `gdrive:#pontos/raw/`.*

## Amendment (2026-12-08): the shell, the Split, and a screen that declares its tabs, its main action and its live state

The portal's redesign (#2942, the mockup `docs/specs/portal-pattern/pattern-v2.html`) widens what the portal owns and what a screen declares. The decision above stands; this adds to it. The status stays Proposed.

**What the portal owns now.**

- **The shell** (#2944): the menu (pinned beside the screen on a desktop, a drawer or the tab bar on a phone; its areas open in place and the account is at its foot, #4374), a path row with the place and the item's name, a tabs row, and a status bar that says whether what is on screen is live and when it was last read.
- **The Split** (#2945): the kit's frame for a screen that lists items, `.nk-split`, a list beside the chosen item, one pane under a frame of 748 px, with its behaviour in `split.js`.
- **Loading** (#2946): the skeleton and the arrival live in the kit, turned on by one attribute on a frame, `data-loading`.

**What a screen declares** (#2948). The `nereus-heading` event carries three more fields, and the portal draws them only while that screen is shown:

| Field | Shape | Drawn by the shell as | The shell calls |
| --- | --- | --- | --- |
| `tabs`, `tab` | up to six `{id, label, count}`, and the id of the selected one | the tabs row, a count as a badge | `element.tab(id)` |
| `action` | `{id, label}` or `null` | one button at the end of the path row | `element.act(id)` |
| `live` | `{on, updated}` or `null` (`updated` an ISO 8601 time) | the status bar: "Live" or "Manual", and "updated" with the time | nothing |

- A field left out keeps what was declared; `null` (or an empty list of tabs) clears it. The screen stays the owner of its state: a pick in the shell only calls the method, and the screen answers with a new event saying what is selected.
- `back: false` declares a title with no back arrow: the item beside its list, which is closed in the frame, not by going back.
- The fields are additive, as `appBar` and `kit` were: a screen that declares none shows as before, and a screen under an older portal draws its own tabs when `element.appBar` is not `true`.
- A Reef with several screens keeps them as the tabs of the row; a screen's own tabs are then not drawn.

**How a Reef's screen gets the Split.** The portal sets `element.split`, the URL of `split.js`, beside `element.kit`; the screen imports it (`const { splitFrame } = await import(this.split)`) and keeps another body for a portal that gives none. A screen that is a frame sets `data-frame="split"` on its host, and the shell gives it the whole content area, with no padding and no scroll of the area: the panes scroll.

**Approvals** is the first Reef's screen on the contract and on the Split (#2948).

**Alternatives set aside.**

- *An event per field* (`nereus-tabs`, `nereus-action`): three listeners and three orders of arrival for what is one statement about one screen.
- *The shell's tabs as links to routes of the screen:* a screen's tabs are its state, not places; a route per tab would put every screen's views in the portal's router.
- *Passing the `splitFrame` function as a property:* a URL is what `kit` already is, a screen can tell "no Split here" before it draws, and the module is cached with the shell.
- *A custom element for the Split* (`<nereus-split>`): the open question on the kit's pieces as elements stays open; one piece should not answer it alone.
- *A copy of `split.js` in each Reef:* the behaviour would drift from the kit's CSS, which is the portal's.
- *The whole content area for every screen:* a screen that is a page of sections needs the area's padding and scroll; the frame is what asks for the whole area.

**Open questions:**

- ~~Whether a screen may declare more than one action, or an action with a menu: today it is one button.~~ Settled by the amendment of 2026-12-11 below: up to six actions, drawn as one FAB or a FAB menu.
- Whether a Reef with several screens may also show a screen's own tabs (a second row), or must fold them into its screens.
- Whether the shell should refuse the contract by version (`contractVersion`) once a breaking change is needed: today every field is additive.
- Whether the portal's own screens (Status, Environments) move to the event whole: today they send `live` through it, and their title and back arrow are still read by the shell directly.

*Origin: the owner's mockup approved on 2026-12-08 (#2942) and its slices (#2944, #2945, #2946, #2948); raw data in `gdrive:#pontos/raw/`.*

## Amendment (2026-12-11): one place for each kind of action

The portal's actions had no place of their own (#3153): a screen's main action in the top bar, two screens with a FAB of their own as well, a ⋮ in the top bar holding a view setting (Live or Manual), and each item's change and delete drawn by its screen. The owner approved the mockup `docs/specs/portal-pattern/actions.html` on 2026-12-11, after Material 3 Expressive's FAB menu and menus. The decisions above stand; this adds to them. The status stays Proposed.

**Creating starts from the FAB, which the shell draws from what a screen declares.** The `nereus-heading` event's `action` becomes `actions`, up to six `{id, label, icon}`; an older screen's `action` reads as a list of one. The shell draws, at the bottom right above the status bar at every width: for one action an extended FAB with its label; for two to six a FAB menu "Create", whose plus turns into a close as its entries rise as pills; for none, nothing. While an item is open the FAB folds to its plus, its label kept as its tooltip. A pick calls the screen's `act(id)`, as before. A screen draws no FAB of its own: Decks and Drive keep theirs only for a portal that does not own the bar.

**Changing and deleting live on the item.** At most two actions in sight in the item's header, the rest in its ⋮, and the same ⋮ on its row. The kit draws that menu: the portal gives a screen `element.actionKit`, the URL of `actions.js`, whose `menu(anchor, groups)` draws `.nk-menu` in Material 3 Expressive's groups, the destructive entries last, in red, in a group of their own.

**The top bar keeps only the path and the search.** A view setting is no action: Live or Manual moves from the Environments' ⋮ in the top bar to the status bar's Live chip.

**A piece of an approved mockup may join the kit ahead of its second use** when the issues that will use it are named (owner, 2026-12-11): `.nk-fab-menu` and `.nk-menu` join now, for #3154 (Environments creates, edits and deletes from the portal) and #3155 (Presentations, Usage and Approvals take the portal's actions). The two-uses rule above stands for every other piece.

**A ratchet holds it:** `make action-ratchet`, one of `make checks`, refuses a screen's own FAB, a menu outside the kit's and a screen's button in the top bar, against `scripts/checks/action-allowlist`, which only shrinks (today: the two FABs kept for an older portal, and the menus of Decks' rows, Usage's Week card and Approvals' Numbers period, until #3155).

**Alternatives set aside.**

- *The main action kept in the top bar, the FAB only on a phone:* two places for one action, and the bar crowded beside the search and the path.
- *A FAB per screen, drawn by the screen:* each would float at its own height and fold its own way; the shell knows the status bar and whether an item is open.
- *A menu per screen with a shared stylesheet only:* the focus, the keys, the placement and the destructive group would drift; the behaviour belongs with the piece, as the Split's does in `split.js`.

*Origin: the owner's approval of the mockup on 2026-12-11 (#3153); raw data in `gdrive:#pontos/raw/`.*

## Amendment (2026-12-29): a screen that lists items is one pane, a table on a desktop

The owner approved the mockup `docs/specs/portal-pattern/desktop-table.html` on 2026-12-28 (#4685): beside its item a list keeps 340 px, too few for a kind's columns, and the item loses them. The status stays Proposed.

**The frame for a screen that lists items shows one pane at every width.** It is still the Split: a screen asks for it with `splitFrame(frame, { list: "table" })`. Where two panes would fit (a window of 840 px or more and a frame of 748 px or more) the list is the NDS's `data-table` at the whole width, and a name opens the item at the whole width; under that nothing changes, the list is rows.

**Over a table the screen's actions are the table's buttons, not the FAB,** from the same `actions` a screen draws a phone's FAB from. A row has no action of its own.

Screens move one at a time, Roles first (#4687); a screen that has not moved keeps the list beside its item. The two-pane layout leaves when the last one has moved.

**From a window of 840 px the shell has two rows over a screen** (#4691), in place of the path row, the title row and the tabs row. The top bar says where the person is: the menu button, the Organization and the Projects, a line, then the way back, the path, the opened item's name (the page's one `h1`) and previous and next, with the search at its right. The row under it has the tabs and, after a line, the opened item's buttons, on every tab. The item's state and facts are in its Fields card, never in the bar. In a short bar the Projects' parents go behind "…" first, then the path is cut, and the item's name last. Under 840 px the shell is as it was.

**A screen declares its item's buttons and the shell draws them:** `commands` in the same `nereus-heading`, up to ten `{id, label, icon, danger}`, drawn with the NDS item header's bar and answered by `act(id, from)`. They move there where the list is a table, not at every width from 840 px: with the menu pinned the frame of a window up to about 900 px is under 748 px, so the list is rows and the item keeps its own header and bar. A screen whose list still stands beside its item keeps its buttons in the item's own header, since the row spans both. Where the shell says the place and the item's name is the shell's: a screen never reads it.

*Origin: the owner's approval of the mockup and its plan on 2026-12-28 (#4685, #4686, #4691).*
