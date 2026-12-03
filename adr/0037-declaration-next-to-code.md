# 0037. The declaration next to the code: the team's script first, .nereus/config.yaml only for exceptions, and nereus adopt

!!! note "In short"
    The folder-aware verbs need no file to work: convention and detection cover the components, and the team's own script is the declaration. When a component is an exception, `nereus adopt` writes it to `.nereus/config.yaml` at the repository's root, committed and reviewed in git. A machine's run statistics stay in its state folder, attributed to the agent and the worktree that ran them. Status: Accepted (2026-12-03).

**Status:** Accepted (2026-12-03)

## Context

ADR 0034 (folder-aware verbs) finds what a folder produces in three layers: a convention, then detection, then "a declaration next to the code only for exceptions, whose one job is to map a component to the recipe's entry point".

ADR 0034 also decided that a Reef never sends a recipe to run on the person's machine, and that an organization's convention reaches a repository through `nereus adopt`, which writes the declaration next to the code, reviewed in git. Step 4 of journey #2511, issue #2606, designs that layer.

The first idea was ADR 0016's catalog file (`catalog/workloads/<name>.yaml`) with a recipe field. A second opinion found the repository's own `catalog/` stopped on 2026-11-03: 3 commits, 5 Workloads for 28 folders in `controllers/`, read routinely only by `test/scene-core-catalog`, never by the verbs. Its fate was decided apart, in #2608: ADR 0016's amendment of 2026-12-03 made it the fixture of that scene, `test/scene-core-catalog.d/`.

A PoC listed what detection leaves without a recipe. A demo monorepo (a Node `api/`, a Go `worker/` with a Dockerfile) left nothing. Nereus left 26 Nereids without `test`, only `make test-triton` exists, and `lib/nereid` without `build` nor `test`: gaps of Nereus's own convention, not exceptions.

## Decision

**No recipe in the catalog** (owner, 2026-12-03): a Workload or a Package is meant for the API, and a recipe never comes from it. The catalog's objects get no recipe field.

**The team's own script is the declaration** (owner, 2026-12-03). The recipe stays in the team's tool (a Makefile target, a `package.json` script), which detection already reads first (#2563). Nereus closes its gaps by widening its convention, not by declaring: a folder with `test_*.py` files is tested by `uv run pytest <folder>`, and a `lib/<name>/` with a `pyproject.toml` is built by `uv build` and tested by `uv run pytest`.

**An exception goes to `.nereus/config.yaml`** at the repository's root, in a hidden folder so it does not clutter the developers' editor (owner, 2026-12-03). It lists only the exceptions, each by its path, never the inventory of components:

```yaml
components:
  legacy:
    path: services/legacy/
    build: make dist
    test: ./run-tests.sh
```

A recipe is a string split into arguments and run without a shell, in the component's folder. The CLI reads it only from the checkout, never from the API. It ranks first: the file, then the team's script and detection, then the convention; `--list` and `--dry-run` name the source of each recipe ("from `.nereus/config.yaml`").

**Committed, and guarded against being ignored** (second opinion, from the documentation of Vercel, Netlify, Nx, Turborepo, Terraform and mise). Those tools keep their committed file visible and only their disposable state hidden, so a hidden folder invites ignoring it whole.

Four guards: a `.nereus/.gitignore` that denies by default (`*`, `!.gitignore`, `!config.yaml`), written by whichever command creates the folder first; `nereus adopt` prints the `git add` to run; `--dry-run` names the recipe's source; a warning when `config.yaml` exists but git ignores it.

**`nereus adopt` writes only exceptions** (owner, 2026-12-03). It lists every component with its recipe and source, and writes `.nereus/config.yaml` only for the components detection leaves without one, with a skeleton for the team to fill; `--dry-run` writes nothing. With no exception it writes no file and says so. An existing entry is never overwritten.

```text
$ nereus adopt
api      build  npm run build     package.json
         test   npm test          package.json
worker   build  docker build .    Dockerfile
         test   go test ./...     go.mod
legacy   -      no recipe found   written to .nereus/config.yaml
✓ .nereus/config.yaml: 1 component to fill
Next steps:
  edit .nereus/config.yaml
  git add .nereus/.gitignore .nereus/config.yaml
```

**Local state, split by lifetime** (owner, 2026-12-03, after the second opinion). What belongs to the working tree (the picker's last choice, the detection's cache) goes to `.nereus/local/`, ignored. A machine's runs and durations stay in its state folder (`~/.local/state/nereus/`), beside the audit journal, where they survive `git clean -fdx` and the removal of a worktree.

**Every run says who ran it** (owner, 2026-12-03). Many agents run on one machine, each with subagents, each subagent in its own worktree; they write the same journal under its lock. A verb's line adds `agent` (from `NEREUS_AGENT`, a claim, never an identity, as #2508 sends it to the API), `branch`, and `worktree`, a salted id of the checkout's path, as the journal already salts the user and the host: never the path itself, which names the person's home.

## Prior art

- **Vercel** ([Project linking](https://vercel.com/docs/cli/project-linking), [Project configuration](https://vercel.com/docs/project-configuration)): `vercel.json` "lives in your repository and gets version-controlled"; `.vercel/` holds the local link.
- **Netlify** ([File-based configuration](https://docs.netlify.com/build/configure-builds/file-based-configuration/), [Monorepos](https://docs.netlify.com/build/configure-builds/monorepos/)): `netlify.toml` committed, `.netlify/state.json` local.
- **Nx** ([Project configuration](https://nx.dev/docs/reference/project-configuration)): tasks inferred from the ecosystem's files, `project.json` only to add or override; `.nx/` cache ignored.
- **Turborepo** ([Configuring tasks](https://turborepo.dev/docs/crafting-your-repository/configuring-tasks), [Add to an existing repository](https://turborepo.dev/docs/getting-started/add-to-existing-repository)): `turbo.json` at the root and per package, the tasks running the packages' own scripts; "Add `.turbo` to your `.gitignore`".
- **Terraform** ([Dependency lock file](https://developer.hashicorp.com/terraform/language/files/dependency-lock)): the committed lock file lives beside `.terraform/`, not inside it.
- **mise** ([Configuration](https://mise.jdx.dev/configuration.html)): `.mise/config.toml` among its accepted places, the one precedent of a committed file in a hidden folder, and `mise.local.toml` kept out of version control.

## Consequences

- A repository works with the verbs and no Nereus file; most never get one.
- The declaration is reviewed in git like any code; the guards catch a `.nereus/` ignored whole.
- Nereus's own gaps close in its convention (`cli/src/nereus/workspace.py`), with no file in its repository.
- Runs can be counted per agent and per worktree, on the machine and in the trail once signed in (#2600).

**Open, later:**

- An organization's convention through `adopt`: a Reef may offer templates of the declaration as data, never a command to run.
- Railpack (#2578) and Cloud Native Buildpacks (#2579) as later detection layers, in Ideas for the owner's triage.
- A `.nereus/config.yaml` per folder, the nearest winning, as Turborepo and Netlify do, only if a monorepo needs it.

**Implementation, as sub-issues of #2511:** the widened convention for Nereus's tests and `lib/`; `.nereus/config.yaml` read by the verbs, with its guards; `nereus adopt`; the run's `agent`, `branch` and `worktree`, and the local statistics.

*Origin: the owner's decisions of 2026-12-03 in the session that closed #2600, with two second opinions on the Fable model; raw data in `gdrive:#pontos/raw/`.*
