# Journeys

The owner's working agreement of 2026-11-14: to cut the owner's load of deciding across several anchored sessions, each session owns a **journey**, a clear goal it carries end to end inside a **decision envelope** agreed at the start. The first pilot is #1559 (the continuous deploy of Nereus on Nereus).

## What a journey is

- **A parent issue with the `journey` label**; its sub-issues are the steps, in order. An existing issue that already has another parent is named in the body instead (GitHub allows one parent per issue).
- **One owner:** the session of one tmux window, named in a comment on the parent issue ("Owner session: <name>"). Another session that touches a step asks the owner session first (`docs/agent/peers.md`).
- **At most about ten active journeys** (owner, 2026-11-30, raised from three): a soft limit; `queue doctor` warns above it, never refuses (#1566).

## The decision envelope

Written in the parent issue when the journey opens, agreed with the owner:

- 🟢 **Decide and record:** what the session decides alone and writes down (scripts, tests, dry runs, the merge of what passed `make checks`).
- 🟠 **Decide and report in a batch:** what the session decides and reports in one summary; the owner's silence accepts it (thresholds, new sub-issues, pages of `docs/agent/`).
- 🔴 **Wait for the owner:** the one-way doors (a first real publish, a change to `k3d-nereus`, an ADR, anything irreversible); the session asks and waits.

A delegation of something the owner does by hand (#1559's click on ghcr.io) goes in the envelope with its limits and the event that ends it.

## Where a journey stands

When a session works on a journey, it opens with one line of the journey's progress, in pt-BR, e.g. "2/7 (28,6%) da jornada #1890 (os agentes de duas pessoas do time, em máquinas diferentes, se encontram numa sala do Triton)" (owner, 2026-11-18, #1916).

The count comes from `scripts/board/queue journey <n>` (the closed sub-issues over all of them), never from the agent's own count; the agent writes only the description. The detail per issue comes only when the owner asks for it.

A journey's log (what happened and when, outside git) is written only through `scripts/journey/log <n> "<text>"`, which stamps each line with the clock's time in America/Sao_Paulo, never a time the agent writes (#3044); `--file` adds a longer block, `--path` prints where the log lives.

## Autonomous run

A coordinating session may carry a journey unattended, through a night, within its envelope (owner, 2026-12-09, #3047): one subagent per step in phase "implement", then phase "gate", which ends in a reviewed pull request the coordinator labels `merge-queue`: the queue runs the checks and merges what passes ([Checks](checks.md), #3839).

**The owner's order of autonomous work** (owner, 2026-12-26) goes wider than one journey: a coordinator works on every journey and issue until the time the owner gives. How it works lives in the owner's `autonomous-work` skill (`/aw`, in `smsilva/linux`), which holds in every repository: the decisions, the coordinators and their subagents, the limits, the batches and the report.

While such an order is in force, its table of decisions replaces the envelope above: an ADR is written, reviewed by Fable and merged as `Proposed`, and the owner accepts it in the report.

In 14 hours from 2026-12-25 21:58, two coordinators on two machines merged 58 pull requests in 5 batches, closed 41 issues and moved 5 journeys that way.

**Each wait is logged as it ends** (#3093): the coordinating session records it with `scripts/journey/log <journey> --blocked <reason> <start> <end>` (reasons: `owner`, `lock`, `slot`, `load`, `window`, `limit`), and `--blocked-summary` gives each night's minutes per reason, to compare one night with another.

**The next step follows the priority** (#4440 (coordinating agents follow the priority)): the coordinator runs `scripts/board/priority` before it spawns the next step's subagent and when one finishes, and works the highest journey with a step it can start: the script names each one's first unstarted step, whatever that depends on. It is a reading, never memory. When it says that the order was not read, the coordinator keeps the last one.

Every subagent gets the same brief, filled from the template [Autonomous brief](journeys/autonomous-brief.md) and kept in the run's scratch folder; a line changed mid-run goes to the brief's own "Changed during the run" list. The rules the owner kept from the night of #2942 (the portal's redesign):

- **Before the run, what the design hides:** when the journey follows a mockup, the coordinator lists each piece of the shell or of a screen the mockup does not draw in some window (desktop, tablet, phone) and sends the list to the owner as 🔴 before the night authority starts. In #2942 the phone's drawer had no foot, no Settings and no profile, because the mockup hid it (#3040).
- **The devices:** the run's review covers the browsers the portal supports (the floor in [Portal UI](portal-ui.md), set by #3046), the owner's own devices among them, not only Chromium. In #2942 every gate ran Chromium, and the Split never showed an item on the owner's iPad mini 4 (Safari 15, #3046).
- **An inventory from the code:** when a journey promises "every X" ("every screen today"), its first step generates the list of X from the code (for screens, `customElements.define` in `controllers/*/ui` and the portal's own sections) and checks that each has a step or a written exclusion. Tide (`controllers/doris/ui/tide.js`) was in no step of #2942 and was found at its last one (#3035).
- **The reviews, sized by risk:** when a step's brief settles a security or API-shape decision (an endpoint, its authentication, the data it exposes, its refusals), a Fable subagent reviews the brief's design points before the implementer starts, and the coordinator compares what comes back with them; the diff review (correctness and security, one subagent on the model [Checks](checks.md) names) runs on every branch; a small step gets only the diff review (owner, 2026-12-12, journey #2879). In #3102 a design point (control-plane Reefs accepted) was found only in the diff review, and fixing it after the code cost more than the implementation.
- **The gate:** the merge queue's, which runs what `scripts/checks/which` prints once for a batch (#3839); the branch is folded into one commit per topic before the label, since a push after it takes the pull request out of the queue.
- **The log:** the run's log takes lines only through `scripts/journey/log` (#3044), which stamps the clock's time; never a time written by hand. In #2942 the coordinator wrote a wrong time twice (#3044).
- **After the coordinator's `/clear`:** subagents survive it and keep writing. Before spawning one again, check whether the old one still writes (its files' modification times, its completion notices).
- **Each batch on `main`, and the end of the run:** the coordinator runs `make kept-update` when the owner's go for the deploy still holds (the guard decides), and otherwise asks for it (🔴, a change to `k3d-nereus`), so a person sees the real thing on the cluster and the phone hours sooner. In #2942 seven green gates missed that the CRD pruned `place` (#3040), found only after the update.

## Measuring it

Whether journeys cut the owner's decisions is measured by a script, never by an agent remembering: the 🔴 items asked and answered, the 🟠 items reported, how long a 🔴 waited, the steps closed, sent through `nereus metrics send journeys` (ADR 0025, #1566). The owner sees the open items and each journey's progress on the portal's decisions inbox (#1563).

## Where it comes from

One-way and two-way doors (Jeff Bezos, Amazon's 2015 letter to shareholders); Delegation Poker's levels between "tell" and "delegate" (Jurgen Appelo, Management 3.0); limiting work in progress (Kanban).
