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
- How a screen declares its actions for the bar: what is delivered so far is the title and the back arrow (`nereus-heading`); the form of the actions (a field of the same event or an event of their own) is still open.

*Origin: the owner's decisions of 2026-12-04 in #2703, after a second opinion on the Fable model, and the slices delivered on 2026-12-04 and 2026-12-05 (#2704, #2705, #2709, #2730); raw data in `gdrive:#pontos/raw/`.*
