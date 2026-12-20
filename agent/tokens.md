# Saving tokens

The owner's pillar (2026-11-02, #809): the same quality for fewer tokens. Before an activity, weigh whether it can be done as well for less, do the cheaper way, or suggest it when the choice is the owner's. Quality comes first: a saving that brings rework is no saving.

## The practices

1. **One order per session.** Every call reads the whole context again, so a long session is the main cost. Finish an order, then `/clear` or a new session. A `UserPromptSubmit` hook warns the owner and the agent once the context of a call passes 200k tokens, or `CLAUDE_CONTEXT_TOKENS_REFERENCE` when it is set.
2. **Filter tool output.** Use `--quiet`, `--json` with `--jq`, `tail`, or `Read` with `offset` and `limit`: whatever enters the context is read again on every later call. A `PostToolUse` hook on `Bash` and `Read` warns when one output passes 10k characters.
3. **Subagents for mechanical work only**, on a lighter model, with a short brief and a one-line report. What takes a few calls is done directly. A subagent that runs an end-to-end test waits for it to end and reports its verdict: its brief says so, since a subagent that stops while its test still runs leaves the wait, the reading and the commit to the main session (owner, 2026-11-08).
4. **Shorter answers:** the outcome and the next decision, with no recap of what the owner has already seen.

Both hooks are `scripts/metrics/tokens`, set in `.claude/settings.json`. They warn and never block, and whatever goes wrong in them, the session carries on.

## What a session reads on a trigger

The other pages of `docs/agent/` are read when their topic comes up, and a session does not open one by itself: on 2026-12-08 the sessions that edited `cli/` and `api/` opened neither page (#2978). So a hook says it at that moment (#3012):

```
guide-on-trigger: first edit under cli/ in this session: read docs/agent/cli.md before going on
```

- `.claude/hooks/guide-on-trigger`, a `PreToolUse` hook on `Edit`, `Write`, `Bash` and `Read`, adds the line once per page and per session; a subagent counts on its own.
- A page the session already read gets no line. The hook never blocks.
- The map from a path or a command to its page is the table of [Triggers](triggers.md): a new row there needs no change in the hook.

## What every session reads

`CLAUDE.md`, `docs/agent/owner.md` and `docs/agent/rules.md` are read by every session, so they are held by `make docs-lint` (#2979):

- **A ceiling per file,** in characters, in [Read budget](read-budget.md). A file above its ceiling fails. A ceiling more than 300 characters above its file fails until it is lowered in the same change, and a ceiling higher than on `origin/main` fails: it only goes down. The target is about 16k characters in all (#2978).
- **A manifest of the rules' titles,** in the same page: the bold text that opens a bullet. Every title is in `CLAUDE.md` or a page of `docs/agent/`, as a bullet or a heading, so a rule that moves to its topic's page keeps its title and none is lost. A new rule adds its title; a deleted one removes it, where the pull request shows it.
- **A long rule keeps one short line** in `docs/agent/rules.md`, with its "never", its issue number and what triggers the read of its page; the detail and the date live in the page.

## When the context warning fires

| Situation | Do |
|---|---|
| Work finished or at a stopping point | `/wrap-up`, then `/clear` |
| Mid-task with little left (a few calls: a push, a PR, a merge) | Finish it in this session, then `/wrap-up` and `/clear` |
| Mid-task with much left (several steps, files or PRs) and the work has an issue | `/rollover`: the handoff goes on the issue and a new session carries on |
| Mid-task with much left and no issue | `/compact` |
| Nothing pending, all of it in a PR or an issue | `/clear` |

Suggest `/rollover` only when much is left (owner, 2026-11-03): it costs about a dozen calls on the long context plus a new session reading the issue again, so with a few calls left, finishing here is cheaper. `/rollover` is the owner's manual trigger while it is evaluated, compared with `/compact` on cost and rework. No `/compact` before `/wrap-up`: it spends tokens summarizing a conversation about to be cleared, and takes details the wrap-up needs.

## Knowing whether it worked

Compare one week with the one before, at the Friday summary. Figures go to `getnereus/internal`, never here.

```bash
scripts/metrics/order summary --file metrics/orders/2026-W45.csv
scripts/metrics/tokens report --file metrics/orders/2026-W45.csv
```

| Practice | Should go down or hold | Read it in |
|---|---|---|
| All of them, the result | tokens and cost per order | `order summary` |
| 1, one order per session | orders per session (to 1), mean and peak context | `tokens report` |
| 2, filter tool output | big outputs, of all outputs | `tokens report` |
| 3, subagents | tokens per agent in an order | `order summary` |
| 4, shorter answers | output tokens per order | the week's CSV |
| The guard: quality holds | review rounds | `order summary` |

Orders differ in size, so a few of them show a direction, not a proof. A week counts as better only when the cost per order falls and the review rounds hold.
