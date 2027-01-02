# Screen reviews

Every new screen of the portal starts as a mockup that a person approves, and a screen already built is reviewed again when something looks wrong. This page says what both look at.

## The basis

| What | What it gives |
|---|---|
| [The design system (NDS)](https://docs.getnereus.dev/nds/) | the pieces, the patterns and the rules every screen shares; where another source disagrees, the NDS wins |
| [Material Design 3](https://m3.material.io/) | the base the NDS starts from: sizes, emphasis, windows, movement |
| [The ten usability heuristics](https://www.nngroup.com/articles/ten-usability-heuristics/) | whether a person knows where they are, what happened and how to go back |
| [WCAG 2.2, level AA](../adr/0048-the-portal-follows-wcag-2-2-aa.md) | whether everyone can use it |

## What is looked at

- **The content first:** what the screen is for, and whether everything else gives way to it.
- **A phone and a desktop, as one system:** from 320 px wide, a phone on its side and with its keyboard open, up to a wide window, in light and dark.
- **The layout:** nothing cut or overlapped, nothing past the right edge, edges that line up, no column left empty beside a small thing.
- **Cohesion:** the same thing has the same shape, the same name and the same place on every screen.
- **Every state, with hard content:** empty, loading, failed, refused, one item and many, and a name much longer than the example.
- **The words:** the real terms, and an error that says what is wrong and how to fix it.

## Accessibility

Automatic tests hold the contrast of texts, the name of each control and the size of its target. A review goes through what they cannot see:

- The whole task is done with the keyboard alone, and the focus is always seen.
- Color never says something alone.
- At 320 px of width, and with the text at 200%, nothing is lost.
- Whoever asked for reduced motion gets none that is not needed.
- A screen reader says an error without the focus moving.

The portal was not yet tested by people who use a screen reader every day.

## What a review leaves

- **Each fault** has a measure or a picture, its cause, the rule it breaks and how much it hurts, from 1 (only looks) to 4 (stops the person).
- **A fault in a shared piece** is fixed in the piece, for every screen that uses it.
- **A new look** is drawn beside today's, in at most three options, and a person chooses before it is built.
- **A rule that was missing** is proposed in the NDS, and holds once it is approved there.
