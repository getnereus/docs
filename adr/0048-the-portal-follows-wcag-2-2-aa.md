# 0048. The portal follows WCAG 2.2, level AA, on the base of Material 3

!!! note "In short"
    Every screen of the portal and every piece of the design system follows WCAG 2.2, level AA. The browser tests ask axe-core of each screen they take a picture of, and refuse a new failure. A person looks at the rest. Status: Accepted (owner, 2026-12-28).

**Status:** Accepted (owner, 2026-12-28). The owner decided to adopt WCAG 2.2 AA and to check it with axe-core on 2026-12-27, and accepted how the check works, below, the day after.

## Context

The portal is built on the tokens of Material Design 3, which plans contrast and touch targets. Nothing here said what a screen must reach for a person who uses a keyboard, a screen reader, a magnifier or larger text.

Nothing checked it either. A few browser tests hold the contrast or the keyboard's path of one piece, and none asks a standard's rules of a whole screen.

The browser tests already open the portal's screens and compare each with a picture, on a phone and on a desktop, most of them in light and in dark.

## Decision

1. **The rule is WCAG 2.2, levels A and AA**, for every screen of the portal and every piece of the Nereus Design System. Material 3 stays the base. Where the two differ, the stricter one is the aim and WCAG is the floor: a target of 48 px, never under 24.

2. **What a screen must do is written in plain words** in the design system's guideline, `nds/guidelines/accessibility/`, each rule with an id (NDS AC1 to AC10).

3. **The browser tests ask axe-core of every screen with a picture**, right after the picture is compared, on the page already open. A new screen with a picture is asked with no list to update.

4. **What fails today is listed** in `scripts/checks/wcag-allowlist`, one line per rule and kind of element: an id, or a component's classes, with the two colors for a contrast. Any other failure is refused, on every picture, and the list only shrinks.

    A line nothing fails any more is refused by a run of the whole suite, which asks every picture. A run of one file says nothing of it.

    What is lost: a known kind that fails on one more screen passes, until #4597 (fix what the check finds) fixes that kind everywhere. So does a different fault of the same rule in the same kind of element, such as another wrong child in `dl#detail-facts`, or another name that leaves out the text of `button.nk-message-head` or `button.nk-room-open`.

5. **What axe-core could not be sure of** (its answer `incomplete`) is counted at the end of the run, and never fails it. A rule of axe-core that crashed is not such an answer: it fails the test.

6. **axe-core is pinned by version and sha256**, fetched once from the npm registry into a cache outside the repository. No copy is in the tree, and it is never shipped.

7. **The check is a floor, not the proof.** Its authors say it finds [57% of the issues on average](https://github.com/dequelabs/axe-core#readme). The main journeys are also walked by a person, with the keyboard and with a screen reader.

### What the check does not see

- A screen with no picture.
- The contrast it is unsure of: on 337 of the 649 pictures of 2026-12-28 at least one text's contrast was left for a person.
- Three criteria of WCAG 2.2 that axe-core has no rule for: 3.2.6 (help in the same place), 3.3.7 (nothing asked twice) and 3.3.8 (signing in with no puzzle).
- Four rules its authors call experimental, which it skips: `css-orientation-lock`, `p-as-heading`, `table-fake-caption` and `td-has-header`.
- The document inside a frame, such as a deck's preview.
- The rules that need a person: what a color means, whether the focus is hidden, whether an error's words help.

## Prior art

- [WCAG 2.2](https://www.w3.org/TR/WCAG22/) (W3C Recommendation): the rule itself.
- [axe-core](https://github.com/dequelabs/axe-core) by Deque (MPL-2.0): the engine of the check, and the split between what fails and what needs a review.
- [Material Design 3, accessibility](https://m3.material.io/foundations/overview/principles): the base, and the 48 px target.
- [Ratchets in software development](https://qntm.org/ratchet) (qntm, 2021): the list that only shrinks.

## Consequences

- A change that takes the name of a button, or a contrast axe-core can measure, fails, and the message names the screen, the rule, the element and how to fix it.
- A change that fixes a kind of element everywhere takes its line out in the same pull request.
- The browser suite takes longer: in the whole run of 2026-12-28, axe-core took 529 seconds of the workers' time over the 649 pictures, about 132 seconds on four workers. That is about 12 seconds over the 120 that #4596 (the check) asks for, a time the owner accepted on 2026-12-28.
- The first run on a machine needs the network once, to fetch axe-core.
- An upgrade of axe-core may bring new rules, so the pin and the list change in one pull request, with the owner's word when the list grows.
- "Follows WCAG 2.2 AA" is not said to anybody outside while the list has a line or the pass by hand is not done.

## Open questions

- Who does the pass by hand, how often, and with which screen reader.
- Whether a rule of level AAA, such as reduced motion for every animation, joins the rule.

## Origin

Asked by the owner on 2026-12-27 as #4595 (the portal follows WCAG 2.2 AA); the check is #4596 (the browser tests ask WCAG 2.2 AA of every screen). Raw data in that session's Pontos log.
