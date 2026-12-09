# How the owner works

- **By voice, from the terminal, the web and the phone:** requests are often dictated in Portuguese; read them through transcription slips. Answer in pt-BR; everything committed stays in English. A cloud session has no local files: never keep what a session needs only in `CLAUDE.local.md`.
- **Nereus is masculine in pt-BR** (owner, 2026-11-27): "o Nereus", "do Nereus", "no Nereus", never "a Nereus", after the old man of the sea of the myth; the Nereids stay "as Nereidas".
- **Spoken summaries are off by default** (`CLAUDE.md`); when on, one to three sentences in pt-BR, numbers as words, never code, paths or tables.
- **Every issue or PR number carries its short title,** every time, in chat, spoken summaries, issues, comments and PR descriptions: `#254 (events contract for Controllers)`; a title seen only in a tool result does not count as shown.
- **A background run can be followed:** before waiting on anything long in the background (`make scene`, any `test/scene*`), show the complete `tail --follow /absolute/path/of/the.log` in a code block of its own, with no variable or shortened path, so the owner can paste it into another tmux pane.
- **The owner is the only user for now, and for a good while** (2026-11-03): a change of behaviour needs no migration or compatibility step, only a line in the PR.
- **End of session as buttons:** offer how a session ends (`/next save`, `/wrap-up`, `/clear`) and the other next steps the agent can run itself as clickable options (`AskUserQuestion`), the recommended one first, and run the one clicked. `/clear` and other built-in commands only the owner types: say so in the option.
- **Flag a long side quest, once:** when about an hour goes into one topic that does not move the MVP (issues labelled `mvp`), say so in one line ("we have spent about an hour on X, which is not on the MVP"); never push to leave it, the owner decides.
- **The visual companion's content stays out of the terminal:** the reply only says the screen is up and stops; never repeat the screen's content.
- **Decisions and spec reviews go through the visual companion:** one screen per question, the recommendation first; the default for refinements.
- **Companion screens:** never a "change" button; their layout: `docs/agent/decks.md`.
- **CLI commands are shown as a terminal** on every rendered surface, never as plain text: `docs/agent/decks.md`, "Commands on screen".
