# Read budget

What every session reads is held by `make docs-lint` (#2979): how it works is in [Saving tokens](tokens.md). This page is its data, and a change here is a change of Markdown only.

## The ceilings

Each file every session reads, and its ceiling in characters. A ceiling only goes down; the target is about 16000 in all (#2978).

| File | Characters |
|---|---:|
| `CLAUDE.md` | 7148 |
| `docs/agent/owner.md` | 4972 |
| `docs/agent/rules.md` | 21456 |

## The rules' titles

The bold text that opens each rule. Every title is in `CLAUDE.md` or a page of `docs/agent/`, as a bullet or a heading: a rule that moves keeps its title, and one that is deleted leaves this list in the same change.

- Public by design
- Commit only on a branch
- Ship on your own once the checks prove the change
- CI is off, the checks run locally
- Every change in its own git worktree
- The same quality for fewer tokens
- Session prompt before `/clear`
- Your name
- Speak
- By voice, from the terminal, the web and the phone
- Nereus is masculine in pt-BR
- Spoken summaries are off by default
- Every issue or PR number carries its short title
- A background run can be followed
- The owner is the only user for now, and for a good while
- Only the main session speaks aloud
- End of session as buttons
- Flag a long side quest, once
- The visual companion's content stays out of the terminal
- Decisions and spec reviews go through the visual companion
- Companion screens
- CLI commands are shown as a terminal
- No personal data in a command or a log
- A check's exceptions live in a ratchet
- A public doc never names where a secret file is saved
- Sensitive data goes to the private repository
- Security scan results go to the private repository
- The names
- The model's words, exactly
- Reference and fake are different words
- One writer per field
- A kind keeps a field while stored objects use it
- The API never names a Nereid
- What a Nereid publishes is untrusted input
- Every command follows ADR 0013
- Names are validated with `re.fullmatch`
- A CLI message says what is wrong and what to do in the person's terms
- The CLI's code never imports `click`
- Test runs never touch the person's own config
- The Nereus API is the one door, and it cannot lie
- A person or an agent reaches the platform through the CLI, which calls the API; `kubectl` is the last resort
- What every client must do alike lives behind the API, in a Nereid, never in the CLI
- Simple on the surface, consistent underneath
- Whatever the CLI reaches, MCP reaches
- A person's attention is one of the most important resources
- Production may break; when it does, stop the line
- One throwaway k3d cluster per agent, three at most
- Pillars
- Walking skeleton first
- CLI examples first
- Test-first, adjusted to agents
- The contract first
- Red proven
- The test frozen during the implementation
- An existing expectation changed to match the new output is a finding, not a fix
- The micro-cycle is optional
- Out of the rule
- Small
- Every fix gets an issue
- Metrics and real users inform, the owner decides
- Eat your own dog food
- An experience that works becomes an exploration of a possible feature
- Open source first, native first, build last
- Courtesy and respect
- Security from the first slice
- Credit what we use
- What an attempt teaches is kept
- Where a new pillar goes
- A phrase of the owner about practices or methodology does not pass by
- Every workaround is a feature waiting for the platform
- Conventional Commits
- Decisions go to `docs/adr/`
- `README.md` follows the behaviour
- Docs go straight to the point
- Which test level runs when
- Before a PR
- A PR names only what it closes as closing
- Relay each test run's comparison
- Durable decisions of the owner
- Every session records its metrics
- Every order records its evaluation
