# 0047. The feedback Reef: a person is asked about what they just made, and the answer never holds their name

!!! note "In short"
    A `feedback` Reef with no kinds. When the Nereus API shows a person an Environment they created in the last 24 hours and it is Ready, a response header says there is a question. The CLI asks it after its own output, at a terminal only. The Nereid keeps the answer with the week and no person; apart from it, it keeps who was asked, only to space the questions out. Status: Proposed (2026-12-25), with five choices for the owner at the end.

**Status:** Proposed (2026-12-25)

## What a person types and sees

The Environment is Ready, and its creator looks at it. The question comes after the command's own output:

```console
$ nereus environment get shop-dev
ENVIRONMENT  ORGANIZATION  PROJECT  SERVES  NEREID    STATUS  SIZE   EXPIRES
shop-dev     acme          shop     shop    vcluster  Ready   small  -

You created the Environment shop-dev 12 minutes ago.
How satisfied or dissatisfied are you with creating an Environment?

  1 Very dissatisfied
  2 Dissatisfied
  3 Neither satisfied nor dissatisfied
  4 Satisfied
  5 Very satisfied
  Enter: not now

Your answer is kept without your name and cannot be taken back.
With few answers, the week may still tell who answered.
> 4
✓ feedback/answers sent. Thank you.
```

An operator reads the result, one row per feature and never one per answer:

```console
$ nereus feedback answer list
FEATURE             ASKED  ANSWERED  VERY DISSATISFIED  DISSATISFIED  NEITHER  SATISFIED  VERY SATISFIED
environment/create  9      6         0                  1             1        3          1
```

The prompt sends what this command sends, for whoever prefers to type it (`not-now` puts the question away):

```console
$ nereus feedback answer create 7f3a9c --satisfaction satisfied
✓ feedback/answers sent. Thank you.
```

Nobody is asked with `--output json` or `yaml`, without a terminal, in CI, as a machine, or through MCP. A command never fails, waits on the Nereid for long or changes its exit code because of a question.

## Context

The owner wants Nereus to ask a person, seldom, how satisfied they are with what they just used (#885, the journey of feedback on what a person just used). The decisions of 2026-12-24: a Reef named `feedback`, an Environment that is Ready first, a Database of the Nereid's own, and a published copy with no names. This ADR settles the rest; no code starts before the owner's word.

What the code says today:

- **An Environment does not keep who created it.** It keeps its owner node, and a correlation id that only the audit can turn into a person.
- **Nothing says "Ready for the first time".** The `Ready` condition keeps only its last change, so an Environment that fails and recovers looks new.
- **The API's answers share no envelope:** one Environment comes as `{"object", "deployers"}`, a list as `{"items"}`.
- **A Reef may have no kinds.** `ideas` has none: its parameters live in its Mandate, and the API asks its Nereid over HTTP.

## Decision

1. **No kinds.** An answer is a record, not a desired state, so nothing would reconcile it. The Reef's settings are parameters of its Mandate, as in `ideas`; #4105 (the interval, the daily limit and the switch) names them.

2. **The API writes who created an Environment**, the User's id, when it serves the create, in the annotation `core.getnereus.dev/created-by` that a secret's binding already has. A client's own value is dropped, and an apply keeps the first one. An Environment without it is never asked about.

3. **An occasion is seen on a read, with no watch.** When an answer already shows a person an Environment they created less than 24 hours ago, and it is Ready, the API asks the Nereid whether to ask. Every other request costs nothing. Counting from the creation, not from `Ready`, keeps a recovery from looking new.

4. **The occasion travels in a header**, `X-Nereus-Feedback: <id>`, at most one per answer, and `GET /v1/feedback/occasions/<id>` gives the words. No body changes, so a script, `--output json` and an MCP tool never see it. The words come from the API, in the language of `Accept-Language`, so the CLI and the portal say the same.

5. **An occasion lives 24 hours from the creation, and is settled once.** An answer or "not now" settles it on every surface. One person's occasion is a `404` for anybody else.

6. **The Nereid keeps two tables with no key between them**, in a PostgreSQL `Database` made through the database Reef:

    | Table | Holds | Why |
    |---|---|---|
    | asked | the User's id, the feature, the object, when, and answered or not now | spaces the questions out and gives the answer rate |
    | answers | a random id, the feature, the answer, the surface, the week, the version of Nereus | the result; what #4107 (the answers as a data Product) publishes |

7. **The audit records that a person sent an answer, never which one.** An answer keeps only the week, so the time in the audit does not lead to a row by itself.

8. **The commands follow ADR 0013 (command conventions):** `answer` is the noun, with `create` and `list`. It takes no `get`, `apply` or `delete`, because no single answer is ever shown or changed. Any User answers their own occasion; `list` asks the authorization Reef for `list` on `feedback/answers`.

9. **An agent reads and never answers.** `list` reaches MCP as a tool of the Reef (ADR 0029, MCP tools built from the Reefs). `create` stays out, with its reason in the CLI-only list: an opinion is a person's.

10. **Feedback never gets in the way.** With no Reef, no Mandate, or a Nereid that does not answer within 300 ms, there is no header and no message.

### The words

Five points, the negative end first, every point in words. "Not now" is not a point.

| | English | pt-BR |
|---|---|---|
| Question | How satisfied or dissatisfied are you with creating an Environment? | Qual é a sua satisfação ou insatisfação com a criação de um ambiente? |
| 1 | Very dissatisfied | Muito insatisfeito |
| 2 | Dissatisfied | Insatisfeito |
| 3 | Neither satisfied nor dissatisfied | Nem satisfeito nem insatisfeito |
| 4 | Satisfied | Satisfeito |
| 5 | Very satisfied | Muito satisfeito |
| Apart | Not now | Agora não |

The middle stays because, in the studies #885 read, a midpoint made answers more reliable: without it, people picked one of the points beside it at random. Those sources lean to seven points; five fit a phone and a terminal, and that is our own choice.

## For the owner to choose

Accepting this ADR accepts each recommendation; say the number to change one.

1. **Where the question appears.** After an answer that shows the Environment, or after any command, as #4104 (the CLI asks about an Environment that is Ready) says today. *Recommended:* the first. It costs other requests nothing and the subject is on screen; who never looks at the Environment again is not asked.
2. **Header or field.** A field in the body is easier to find in the API's reference, but changes each route's answer and reaches scripts and agents. *Recommended:* the header.
3. **An answer with no link to its person.** The link would let a person change or erase an answer. *Recommended:* no link. #4110 (a person's feedback is erased) then erases only who was asked, and the question says so.
4. **Few answers.** With one answer, `list` tells the operator what that person said. *Recommended:* show it, since the question warns; hiding a feature below five answers would show nothing for months.
5. **The words** in the table above, in both languages. *Recommended:* as written.

## Prior art

- **[Formbricks](https://github.com/formbricks/formbricks)** (AGPLv3, with enterprise parts under another licence) is the closest ready tool: surveys inside a product, self-hosted. Not taken: it is a whole application beside Nereus, and its page names no terminal.
- **[PostHog](https://posthog.com/docs/self-host)** (MIT for the self-hosted version) asks for 4 vCPUs and 16 GB of memory, with ClickHouse and Kafka among its services. Not taken: too much for one question.
- **A standard:** a search of OpenTelemetry and OpenFeature found conventions for feature flags, none for a person's rating.
- **The scale**, from the sources read in part for #885: Krosnick and Presser, [Handbook of Survey Research, chapter 9](https://web.stanford.edu/dept/communication/faculty/krosnick/docs/2010/2010%20Handbook%20of%20Survey%20Research.pdf) (2010), for the midpoint and the words; Müller and Sedley, [HaTS](https://research.google.com/pubs/archive/43221.pdf) (2014), for the negative end first and for asking seldom.
- **Nereus itself:** the presentations Reef already takes a rating from 1 to 5 from an audience, and the `ideas` Reef has no kinds.

## Consequences

- **#4104 changes with choice 1**, and #4110 with choice 3. #4110 also has to clear `created-by`, which stays on the Environment as long as it lives, for whoever may read it.
- **Some people are never asked:** one whose Environment took over a day to be Ready or approved, and one who only reads it with `--output json`.
- **An answer is a sign to look at, not a statistic:** Nereus has few users. The usage and audit Reefs show failures without interrupting anybody; #4104 says whether the rating adds to them.
- **A second feature** needs its own rule for "this person just did this" in the API and its own words, not a new kind.
- **`feedback` joins the CLI's short list of Reefs with no kinds**, with `ideas` and `portal`.

*Origin: the owner's decisions of 2026-12-24 in the journey #885. The search of the voice notes from 2026-10-24 to 2026-11-29 found satisfaction as one of three measures, beside performance and cost (`#pontos/raw/2026-10-24/0000-voice-04-xp-2026-agent-coordinator.md`), and one question from 1 to 5 per order (`#pontos/raw/2026-11-01/0000-voice-11-how-to-run-week-orders-addendum.md`), which the owner later stopped; none about asking the users of a feature.*
