# 0046. The docs engine: Zensical takes over from MkDocs, in its classic theme

!!! note "In short"
    The site moves from MkDocs with Material to Zensical, by the same team, before the maintenance of Material ends on 2027-05-05. A trial on the whole site gave the same pages: same headings, same look, same files for an AI. It needs the `classic` theme, one line of CSS, and our build hook turned into plain steps, because Zensical runs no hooks. Status: Proposed (2026-12-25).

**Status:** Proposed (2026-12-25)

## Context

The site is built by MkDocs 1.6.1 with Material for MkDocs 9.8.2, both pinned. MkDocs 1.x has had no maintenance since August 2024. Material's team fixes critical bugs and security vulnerabilities [through May 5, 2027](https://squidfunk.github.io/mkdocs-material/blog/2025/11/05/zensical/), "when upstream maintenance ends". After that, a site already published stays up, but nobody fixes the tool that builds it.

The same team writes Zensical, which reads `mkdocs.yml`. Engines on Node (Starlight, Docusaurus, VitePress, Fumadocs) were weighed and rejected before this trial (owner, 2026-11-20): every page uses the Python-Markdown syntax, and they add nothing to the files for an AI nor to the reader mode.

### The trial

Zensical 0.1.8 built a copy of this repository's docs on 2026-12-25, beside a build by today's engine. 258 pages were compared.

| Asked of the engine | Result with Zensical |
|---|---|
| A broken link fails the build | Yes, with `--strict`: a missing page, a missing anchor and a missing image each exit 1, as today. |
| A page out of the menu builds, with no `not_in_nav` | Yes, as today |
| The menu names a page that does not exist | Zensical says nothing. `scripts/docs/ai` refuses it, as it does today through the hook. |
| The same content | Same heading ids on the 258 pages; same text on 257. The other is `reference/checks`, whose table our hook fills. |
| The terminal look | The same colours, fonts and sizes in the light and the dark theme on the two pages measured, with `theme.variant: classic`. The default theme changes sizes and line heights. |
| The reader mode's browser test | Passes after one line in `extra.css`, `html { scrollbar-gutter: auto; }`. Without it the article is 351 px wide on a phone, under the test's 360. |
| The files for an AI | `llms.txt`, `llms-full.txt` and `ai.json` are byte for byte the same |
| Search | Works, in a new dialog |

One thing is missing: **Zensical has no `hooks`** ([its migration page](https://zensical.org/compatibility/configuration/) lists the key as not supported yet). Ours does three jobs: it fills the table of `reference/checks`, writes the files for an AI, and copies the design system under `/nds/`.

## Decision

**The site moves to Zensical, pinned to one version, with `theme.variant: classic`.** The move is one pull request, merged before May 2027:

1. **The hook becomes steps.** One script prepares the sources (the table of `reference/checks`), builds, then runs `scripts/docs/ai` and `scripts/docs/nds` over the site. `make docs-build` and `scripts/docs/publish` call that script, so the two cannot differ. `scripts/docs/mkdocs_hook.py` goes.
2. **The output folder comes from the settings.** Zensical has no `--site-dir`, so the script writes a copy of `mkdocs.yml` with its own `site_dir`; the publish builds in a temporary folder as it does today.
3. **`make docs` starts `zensical serve`.** `scripts/docs-serve` and its test match on the new command's name. The live preview has no files for an AI and no `/nds/`: whoever works on those runs `make docs-build`.
4. **The look does not change in that pull request.** The default theme of Zensical is a choice of its own, for later.

`mkdocs.yml` keeps its name and its syntax, so going back is the revert of one pull request while MkDocs still runs.

## Prior art

- [Zensical](https://zensical.org/) and [Material for MkDocs](https://squidfunk.github.io/mkdocs-material/), by the same team: the engine chosen and the one it replaces.
- [MkDocs](https://www.mkdocs.org/): the settings file and the Markdown syntax every page keeps.

## Consequences

- The site stays on an engine somebody maintains, and no page changes.
- A broken link still stops the build, and the message now shows its line in the page.
- The order of the build is in one script, where today it is in a hook the engine calls.
- The live preview loses what the hook adds after a build.
- Zensical is young: 0.1.8 came out the day before the trial, and PyPI lists it as beta. The pin, and the comparison above run again on each new version, limit that.

## Open questions

- **When:** the recommendation is January to March 2027. That leaves two months before the maintenance ends, and gives the 0.1 line time to settle.
- **Hooks:** if Zensical supports them before the move, step 1 may keep the hook. Plain steps are still the simpler choice, because they depend on no engine.

## Origin

Asked by the owner on 2026-11-20 as #1987 (the docs built by Zensical, and an ADR on the docs engine), part of #1985 (the restructured docs). The trial and its figures are of 2026-12-25; raw data in that session's Pontos log.
