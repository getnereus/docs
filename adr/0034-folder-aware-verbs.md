# 0034. Folder-aware verbs: nereus build, test, release and deploy read the folder in the CLI, and a Reef declares their platform step

!!! note "In short"
    Four words at the top of the CLI help a developer in their daily loop instead of standing in front of them: `nereus build`, `nereus test`, `nereus release` and `nereus deploy` find what the current folder produces, let the person pick, call the team's own recipe and record the run. Their local half lives in the CLI and works with no login, network or Reef; their platform step exists only when a Reef that declares it is installed. Status: Accepted (2026-11-30).

**Status:** Accepted (2026-11-30)

## Context

On 2026-11-27 the owner asked how Nereus can help developers in their daily loop instead of standing in front of them as a gate: the pieces exist (the catalog, the build, the delivery and the environment Reefs), what is missing is the command that joins them in the folder where the developer works. On 2026-11-30 the owner named the use case, inspired by Vercel, which detects the framework of a folder with no configuration and gives each branch a preview: `nereus build`, `nereus release`, `nereus deploy` and `nereus test`, each listing what the folder offers and letting the person pick one or several (#2501).

Three facts shape the answer:

- **The words are taken.** `nereus build` is the build Reef (the buildkit Nereid builds in the cluster from a commit of a Mirror), `nereus release` is the release Reef (Flux: repository, source, target), and `status`, `doctor` and `init` exist. Only `test` and `deploy` are free.
- **The IDP is one profile** (ADR 0014). A Nereus installation may have no build, delivery or catalog Reef at all, so a verb that assumes them leaks one profile into every other.
- **The folder is on the person's machine.** Detecting what a working tree produces needs that tree, must work offline and must never block the loop; a Nereid runs in the cluster and cannot see it. ADR 0004 already rules that a Reef extends the CLI with data, never with code that runs on the person's machine.

## Decision

**The four verbs live at the top level, next to the Reefs of the same name** (owner, 2026-11-30). The bare word, or the word followed by components, is the folder-aware verb; a kind or a verb of the Reef after it keeps today's behaviour, so `nereus build list` and `nereus build trigger <name>` still reach the build Reef. When a word after the verb is both a Reef verb and a component name, the Reef verb wins and the component is reached by its path or by `--component`. Later verbs follow the same rule: `affected`, `dev`, `promote`, `rollback`, `logs`, `secrets pull` (not `env pull`: `env` is the environment Reef's alias) and `adopt` (not `init`: taken).

**Two halves** (owner, 2026-11-30, after a second opinion):

- **The local half is in the CLI core, always there**, with or without login, network or Reefs: finding the components, resolving a name or a path, the picker, calling the recipe, the local journal, suggesting a version. It is a workspace engine, as generic as `--from-file`, not the IDP.
- **The platform step is declared by a Reef, as data in its contract**, and the CLI runs it through one generic executor only when that Reef is in the discovery cache (`GET /v1/discovery`). A declaration says which verb the Reef serves, which kind it creates and which fields come from the local selection, e.g. the delivery Reef serves `deploy` with a `Delivery` whose workload and image come from the component picked. Another Reef can take a verb without a CLI release. No client code is downloaded (ADR 0004), and a Reef never sends a recipe to run on the person's machine: a command from the server run locally is remote code execution dressed as data; an organization's convention reaches a repository through `nereus adopt`, which writes the declaration next to the code, reviewed in git (owner, 2026-12-02, after a second opinion). Until the contract carries the declaration, a table in the CLI stands in for it (stand-in, retired by the contract field).

**A verb is not the Reef of the same name.** The verb `build` builds the local tree; the build Reef builds in the cluster from a commit and is the verb's platform step only for a published build. The verb `release` cuts a version and pairs with the catalog's `Package` (ADR 0016), not with the Flux release Reef. The verb `deploy` pairs with `Delivery` (ADR 0020). The verb `test` has no Reef. The release Reef may be renamed later (owner, 2026-11-30: not now, not ruled out).

**With no Reef installed:** `test` and `build` run locally and end with "local only"; `release` suggests the version and creates the tag without registering a `Package`; `deploy`, which has no useful local half, fails naming the missing Reef and the command that installs it, as the CLI leads out of its dead ends (#2249).

**Naming a component** (owner, 2026-11-30): every verb takes components as positional arguments, each either its exact name (`triton`) or its path (`controllers/triton`, from the current folder or the repository root), several at once and mixed; `--component` is the same as a flag. A name that matches two components is exit 2 listing their paths; an unknown one is exit 2 with the valid names and the nearest suggestion.

```console
$ nereus build triton euagore
$ nereus build controllers/triton lib/nereid-sdk
$ nereus deploy triton --environment dev
```

**The folder rule:** like `git`, the current directory decides what is offered: at the repository root every component, inside `controllers/triton/` only Triton's; `--path` overrides it and `--all` ignores it.

**Finding what a folder produces, in three layers:** a convention (the path gives the type: `controllers/<name>/` is a Nereid image, `lib/<name>/` a wheel), then detection (`Dockerfile`, `pyproject.toml`, `Chart.yaml`, `package.json`, a make target that matches), then a declaration next to the code only for exceptions, whose one job is to map a component to the recipe's entry point. The recipe stays in the team's tool: `make`, `docker` and `helm` keep working alone, and the verb only chooses, calls and records.

**The interactive rule:** on a terminal, with no component given, a multi-select picker, then the equivalent command with names printed before it runs. Off a terminal, or with `--yes`, `--output json` or any selection, the verb never asks: a missing choice is exit 2 listing the valid values. `--list` prints what would be offered and runs nothing; `--dry-run` prints the recipe calls. Deploy never guesses the target (ADR 0020): a picker is the person choosing.

```console
$ nereus build
? Components to build (space selects, enter runs)
  [x] triton      controllers/triton   image
  [ ] euagore     controllers/euagore  image
  [ ] nereid-sdk  lib/nereid-sdk       wheel
→ nereus build triton
triton:dev-feat-1234  built in 42s (median 51s)

$ nereus build | cat
error: no component chosen; valid values: triton, euagore, nereid-sdk
```

**The release version is suggested, and the person chooses** (owner, 2026-11-30): at the repository root on a branch, a pre-release of everything; on `main`, a release; inside a component's folder of a monorepo, only that component; in a monorepo the person can still pick the components. The suggestion comes from the Conventional Commits since the component's last tag; `--version` wins.

**Deploy targets come from the platform:** only the Environments the API says the person may deploy to (ADR 0026, the environment Reef); one behind a soft gate (ADR 0031) is offered as "ask for approval". The CLI keeps no list of its own.

**Accepted defaults** (owner, 2026-11-30): `nereus status` inside a folder shows the folder first, with `--platform` for today's rows; the declaration reuses the catalog's `Workload` and `Package` next to the code plus one recipe field; `secrets pull` comes last, only for work Environments, and is audited; repositories outside Nereus are a later trial.

**Who records a run** (owner, 2026-12-01, after both flows were weighed in [#2512](https://github.com/getnereus/nereus/issues/2512)): the verb, one line of the audit journal per run; `make` never calls the CLI. `make` is the team's recipe the verb calls on the developer's machine, a stand-in until the declaration next to the code.

**A run reaches the platform** (owner, 2026-12-03, [#2600](https://github.com/getnereus/nereus/issues/2600): signed in, a verb that only runs `make` is a harmless alias): the line carries the commit, whether the tree was dirty and the digest a push printed, never the recipe's output nor the environment.

**Where a run goes:** signed in, the verb's runs go to the audit trail of the instance's installation once the verb ends, through the login's hand-over (#2406); signed out after a login, they wait in that instance's journal for the next login to it; a machine that never signed in keeps them local. A failed hand-over warns and never fails the verb.

**The instance never picks a journal** (security review of #2600): the login binds the instance's URL to the installation it names, and refuses one bound to another URL, or whose journal on the machine is another init's; a journal bound to another instance is never handed over.

**Future direction: the verbs leave the core as `nereus-<verb>` executables** (owner, 2026-12-02, [#2521](https://github.com/getnereus/nereus/issues/2521)). Nereus is an API, an extension of the Kubernetes API composed of Reefs, and an Internal Developer Platform is one profile of it: the core must not become an IDP. The local half stays in the core for now, to avoid a large change, but it is a step, not the target: the verbs are to move to executables found on the `PATH` (`nereus-build`, `nereus-test`, ...), as kubectl plugins installed through krew and `gh` extensions are, so the CLI core stays agnostic and a profile such as the IDP brings its verbs with it. The plugin stays an executable the person installs, never code the server delivers (ADR 0004 holds); the trigger to start is a need the core's data table and the declaration next to the code cannot meet, or the IDP profile shipping as an installable set.

**Open questions:**

- **One version per repository or per component.** Provisional: per component for wheels and charts (tags such as `triton/v1.4.0`), the single line for Nereid images; settled in the release slice.
- **The picker library.** The CLI has `rich` and `typer`; a small multi-select dependency is chosen in the picker slice.

## Prior art

- **Vercel CLI** (`vercel build`, `vercel deploy --prebuilt`, `vercel promote`, `vercel rollback`): detection of the framework built into the client, the build run locally, the deploy only sending what was built, and promote and rollback moving a build instead of rebuilding. The split of this ADR is the same.
- **kubectl** (discovery and plugins): verbs fixed in the binary, resources from the server's discovery, plugins found on the `PATH` and never delivered by the server.
- **Netlify and Backstage** (`netlify.toml`, `catalog-info.yaml`): the declaration lives next to the code, not in the platform.
- **Nx and Turborepo** ("affected"): what changed decides what to build and test; path prefixes are enough at first.
- **Conventional Commits and release-please**: the next version suggested from the commit types, per component in a monorepo.
- **Terraform providers**: client code downloaded and pinned with signatures and a lockfile, the cost this ADR avoids by keeping ADR 0004.

## Consequences

- ADR 0013 (command conventions) gains the folder-aware verbs as a second shape next to `nereus <reef> <kind> <verb>`.
- The first slice, after the journey opens: `nereus build triton` and `nereus test triton` proven with the network off and an empty discovery cache, one journal line each; `nereus deploy triton --environment <env>` creating a `Delivery` through the path of `nereus workload deploy` only when `delivery` is in discovery, else the dead-end message.
- A Reef's contract grows a field that declares the verbs it serves; until then the CLI's table is a stand-in.
- The verbs are always in `--help` and completion, which never call the API.

*Origin: the owner's decisions of 2026-11-30 on #2501, with second opinions from an agent on the Fable model; raw data in Drive `#pontos/raw/2026-11-30/`.*
