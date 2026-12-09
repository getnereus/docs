# How we work

- **Good enough first, then iterate:** ship the thinnest slice that works end to end, get feedback, widen it. Polishing comes after something runs. "To require perfection is to invite paralysis" (David Bayles and Ted Orland, *Art & Fear*). "Most platform efforts fail not by starting too small, but by starting too broad": start from the Thinnest Viable Platform (Kaspar von Grünberg and Luca Galante, *Thinking in Platforms*, p. 29-30; [Thinking in platforms](../thinking-in-platforms.md)).
- **Open source first:** before building, look for an open source tool that already does it (see "Open source first, native first, build last" in [Rules](rules.md)).
- **Languages:** conversation with the owner in Portuguese (pt-BR); everything versioned (files, code, comments, commits, issues, PRs) in English.
- **Small context:** durable rules live in these guides and in the ADRs; `CLAUDE.md` only references them.

## Durable decisions

- **Durable decisions of the owner:** the repository stays private until a first version of the product exists (#9); CLI first, the portal after; at the end of each MVP wave, the `panel` skill convenes a stakeholder panel that proposes improvements as `proposed-by-agent` issues.

## By voice

- **By voice, from the terminal, the web and the phone:** requests are often dictated in Portuguese; read them through transcription slips. Answer in pt-BR; everything committed (code, docs, issues, PRs) stays in English. A cloud session has no local files: whatever a session needs lives in this file or on GitHub, never only in `CLAUDE.local.md`.
- **Spoken summaries are off by default** (`CLAUDE.md`). When the owner turns them on: one to three sentences in pt-BR, ending with the turn's question, if any; numbers and issue references as words ("issue oitenta e um"), no code, paths or tables. Subagents never call `speak`, and every prompt given to one says so.
