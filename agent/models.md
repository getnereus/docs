# Subagent models

Which model and effort a subagent gets, by the size of its work (owner, 2026-12-19, from the triage of the phone review of #3395). Each issue's last line says it, as `Agent: <model> <effort>`, so the session that takes it does not choose again.

## The table

| The work | Model and effort |
|---|---|
| Small and local: one function, one CSS rule, its cause given in the issue | `sonnet`, effort `low` |
| Several call sites, a race, or a visual judgement | `sonnet`, effort `medium` |
| A kit or shell contract, a mockup, a check every screen follows | `opus`, effort `medium` |

## The rules

- **No haiku for code:** a fix in the portal touches a browser test, the word tables and the ratchets; a wrong try costs more than haiku saves.
- **A wrong result climbs one model:** it never gets a second try on the same model. Sonnet escalates to opus, opus to fable. A failing test follows [Checks](checks.md) first: a flake is not a wrong result.
- **The issue says it:** whoever files an issue ends it with its `Agent:` line, from this table; an issue that needs a decision first has `Agent: none yet`.
- **Reviews are not on this table:** the diff review (Opus for a small change, Fable for the API, authentication, security and shared contracts) and the security review keep their own rules in [Checks](checks.md).
