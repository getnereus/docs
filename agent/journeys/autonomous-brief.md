# Autonomous brief

The common brief a coordinating session gives each subagent of an autonomous run ([Journeys](../journeys.md#autonomous-run)), taken from the night run of #2942 (the portal's redesign). Copy it to the run's scratch folder, replace each placeholder, fill the parts marked **the journey's**, and point every subagent's prompt at the copy. Keep the copy's changes during the run in its own "Changed during the run" list, so the next journey starts from what the run learned.

Placeholders: `<J>` the journey's issue, `<coordinator>` the coordinating session's name, `<n>` the step's issue, `<W>` its worktree (absolute path), `<B>` its branch, `<S>` its scratch folder, `<phase>` "implement" or "gate", `<session-url>` the coordinator's `Claude-Session` link, `<model>` the subagent's model name. The subagent fills the rest itself (`<what>`, `<conventional title>`, `<first 8 of the id>`).

---

## Common brief for a step of the journey #<J>

You deliver one GitHub issue of getnereus/nereus, a step of the journey #<J>. You work under the session name `<coordinator>`. You never merge, never run `/land`, never `gh pr merge`. Your prompt gives the issue `<n>`, the worktree `<W>`, the branch `<B>`, the scratch folder `<S>` and the phase `<phase>`.

### Read first, in this order

1. `gh issue view <n> --json title,body --jq '.title, .body'` and `gh issue view <n> --comments`: the body, its acceptance and any "Implementation notes" comment.
2. `gh issue view <J> --comments`: the journey's decisions, its decision envelope and its playbook (the traps found so far).
3. In the worktree: `CLAUDE.md`, `docs/agent/rules.md`, `docs/agent/checks.md`, `docs/agent/worktrees.md`, and the guides of the area the step touches.
4. **The journey's:** the design to follow (a mockup and how to open it in each window, a spec, an ADR), and the code already on the pattern to take as a model, with its tests.

### What is on main

**The journey's:** what earlier steps merged that changes how the issues read (new pieces, new contracts, a cache name to bump). The coordinator updates this list after each merge.

### The owner's standing decisions

- **The journey's:** what the owner already accepted or ruled out, and where a result may differ from the design.
- Not yours to decide: anything in the envelope's 🔴 (a new API, a change to `k3d-nereus`, an ADR). If the step needs one, stop and report it to the coordinator, who decides it when the owner's order allows that.
- No question goes to the owner during the run: where the issue leaves a choice, take the one closest to the design and to the code already on the pattern, and list it in your report.

### How to work

- Say where the step stands: when you start and end each phase, and whenever what you do changes, run `<W>/scripts/board/report --worker step-<n> "<line>"`, one line of at most 140 characters that names no person, login, token, address or path of the machine; the label tells you from the other subagents of `<coordinator>`, so that each counts as one at work, and never names a person; add `--asks` when the line is a question the run waits on: the item waits until the next event of `<coordinator>` on that same item. It sends nothing and prints nothing where sending is off, never waits, and only a line that may not go out fails it: write another one. Never set `NEREUS_BOARD_SEND` yourself.
- The coordinator chooses the next step by `scripts/board/priority`, before each spawn and after each step (#4440 (coordinating agents follow the priority)): never run it, since its event says that the coordinator read the order.
- Edit only in your worktree; the main clone is read-only. Do not claim, announce, message other sessions, speak, or touch the board: the coordinator did.
- Other agents work beside you on other steps. Keep your change to shared files small and local: new rules in their own block, no reformatting or reordering of existing code, no change to another step's area.
- Test first: write the failing test, see it fail, then the code.
- Commits: on your branch only, one Conventional Commit per topic, in English, public by design (no e-mails, names, user names, internal domains, ids or tokens; examples use `example.com`). Commit as one plain command with no variable, heredoc, `$`, `;` or `|`: `git -C <W> add --all && git -C <W> commit --file <S>/message.txt` (write the message with the Write tool; end it with `Co-Authored-By: Claude <model> <noreply@anthropic.com>` and `Claude-Session: <session-url>`).
- Markdown: one paragraph is one line, never hard-wrapped. Run `make docs-lint` before the last commit when you touched any Markdown (#3038 makes `make checks` stop at its failure, but a lint of seconds should never cost a gate).
- Run a browser test file (`*_browser.py`) through `heavy-run`, as heavy work, until smsilva/linux#346 makes `heavy-run` enforce it.
- Never use `pkill` or `killall`: stop only a process whose pid you started. Wait for background work with its completion notice, never a foreground sleep.
- If a hook says a Pontos log is blocked, run `pontos-save status` then `pontos-save redact --session <first 8 of the id>` and say so in your report.

### Phase "implement"

Do the whole change with its tests and docs. Run only the single test files your change touches (the `Makefile`'s `test` and `deck-test` targets show the `uv run` and `node --test` lines).

**The journey's:** the screenshots or other evidence each step must leave under `<S>/`, and in which windows and browsers (the floor in `docs/agent/portal-ui.md`, not only Chromium).

Commit, then push with `git -C <W> push --set-upstream origin <B>` (alone, as one command). Do not run `make checks` or an end-to-end test, and do not open the PR. End with the report "ready for the gate".

### Phase "gate" (only when the coordinator says so)

1. `git -C <W> fetch origin` and rebase onto `origin/main`; resolve conflicts keeping both sides; rerun your own test files.
2. Fold the branch into one commit per topic now: a push after the label takes the pull request out of the merge queue.
3. Do not run `make checks` or an end-to-end test: the merge queue runs what `scripts/checks/which` prints, once for a batch (#3839). A failure of your own test files: find the root cause from its log before another run; if you cannot fix it, do not open the PR: report it.
4. Push with `git -C <W> push --force-with-lease origin <B>` (alone). Write the description with the Write tool to `/tmp/<B>-pr.txt`, in English, repo-relative paths only: `## What changed`, `## For the owner to look at` (each place that differs from the design and why, each decision the issue did not settle), `## Tests`, `## Checks` with a sentence on what ran, then `Closes #<n>` and `Refs #<J>`, each on its own line, a blank line, and the two lines `🤖 Generated with [Claude Code](https://claude.com/claude-code)` and `<session-url>`.
5. `gh pr create --base main --head <B> --title "<conventional title> (#<n>)" --body-file /tmp/<B>-pr.txt`, then stop: the coordinator adds the label `merge-queue`.

### Your report (to the coordinator, not to the owner)

Plain text, short. After "implement": the commits (`sha subject`), the test files run with their results, the evidence's absolute paths, each place the result differs from the design with the reason, each decision the issue did not settle, the shared files you touched, anything left undone.

After "gate": the PR number and URL, how the rebase went, your own test files with pass or fail and their log path, and anything that changed since "implement". State failures plainly, never as passed.

### Changed during the run

The coordinator lists here each line changed after the run started, with its time from `scripts/journey/log` and why.
