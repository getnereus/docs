# Private data

Read this before a command, a log line, an event or an error message that could name a person, before a doc that mentions a secret file, and before writing about a security scan. The rules in one line each: [Rules](rules.md).

## Public by design

Never commit e-mails, personal or company names, internal domains, tenant ids, account ids or tokens: the whole history becomes public. Examples use `example.com`, `maria@example.com`, `123456789012`, and `tailwind` for a company.

`scripts/checks/denylist` holds it (#3068): it reads a list of regexes kept **outside the repository**, since the list holds the names, from `--denylist` or `NEREUS_DENYLIST`, and refuses a match in the tracked files (`make denylist`, one of `make checks`), in a commit's added lines, author and committer (`.githooks/pre-commit`) and in its message (`.githooks/commit-msg`). It prints the path, the line and the rule's number, never the matched text. With no list it warns and passes.

## No personal data in a command or a log

- **No personal data in a command or a log** (owner's pillar, 2026-11-16, [vision](../vision.md)), a direction until Nereus has an audit trail: follow it in new work, never stop a change or rewrite a command for it. No option, argument or path takes an e-mail, a phone number, a document or a person's name: a person is a `User` or a team, by name or id. A log line, an event, an error message or an audit record carries ids. Personal data a feature needs goes in a request body, from a form, kept in one place the person can delete.
- **Its dates:** the pillar and the direction are the owner's (2026-11-16); the check that follows it (#1680) keeps a ratchet that only warns until there is an audit trail. Why, and the design to follow meanwhile: [Where it is heading](../vision.md).

## Security scan results

- **Security scan results go to the private repository** (owner, 2026-12-07, #2820): a scan's counts and every finding, of any severity (the rule ids, what was found, where), are recorded in `getnereus/internal`, never in a public issue, comment, PR description or commit message here. A PR says only that `make test-e2e-security` passed, through its `scripts/checks/checks pr` table; the fix of a finding is described as hardening, with its issue linking to the private record. `test/scene-security.accepted` stays code, its reasons short.
