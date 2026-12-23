# Build, test and deploy from the folder

Run the team's own recipe for a component with `nereus build`, `nereus test` and `nereus deploy`, the folder-aware verbs of [ADR 0034](../../adr/0034-folder-aware-verbs.md). `build` and `test` need no login, network or Reef; `deploy` runs only when the delivery Reef is installed.

Part of journey [#2511](https://github.com/getnereus/nereus/issues/2511). Here the components come by convention: each `controllers/<name>/` with a `Dockerfile` and a `nereid-image-<name>` make target, tested by `make test-<name>` or pytest, and each `lib/<name>/` with a `pyproject.toml`, built by `uv build`. In any other repository the recipe is detected (step 6).

## Before you start

- A git checkout.
- Docker and the local registry `localhost:5111` for `build`: [Prepare the cluster](../../start/init.md) creates it.
- For `deploy`, the delivery Reef and the Environment you deploy to.

## Steps

### 1. See what a verb offers

`--list` runs nothing: inside a component's folder it shows that one, elsewhere every one; `--output json` serves an agent:

```console
$ cd controllers/euagore
$ nereus build --list
COMPONENT  PATH                 BUILD                                         TEST  FROM
euagore    controllers/euagore  make nereid-sdk && make nereid-image-euagore  -     Makefile
```

A component with no recipe for the verb is refused before anything runs:

```console
$ nereus test euagore
✗ euagore has no test recipe: no make target test-euagore

Next steps:

  nereus test --list
```

### 2. Build the component

Name it, or give its path from the current folder (`nereus build controllers/triton`, or `nereus build .` inside it); with no name, inside a component's folder the verb takes that one. The verb prints the recipe it calls, its output, then one line:

```console
$ nereus build triton
→ make nereid-sdk
...
→ make nereid-image-triton
...
✓ localhost:5111/triton-controller:0.1.75.dev17 pushed
✓ localhost:5111/triton-controller:0.1.75.dev17 built in 10.7s   (local only)
```

From the root of the checkout with no name, a terminal shows a picker ([#2524](https://github.com/getnereus/nereus/issues/2524)): space marks, enter confirms, and a component with no recipe for the verb is shown but cannot be marked:

```console
$ nereus build
? Components to build (space marks, enter confirms)
   ○ apseudes   controllers/apseudes
 » ● euagore    controllers/euagore
   ○ triton     controllers/triton
   - nereid     lib/nereid (no build recipe)
→ make nereid-sdk
```

`--parallel N` runs up to N components at once after their shared prerequisite, each line named by its component; a failure starts no other ([#2573](https://github.com/getnereus/nereus/issues/2573)):

```console
$ nereus build euagore triton --parallel 2
→ make nereid-sdk
...
→ [euagore] make nereid-image-euagore
→ [triton]  make nereid-image-triton
[euagore] ✓ localhost:5111/euagore:0.1.80.dev27 pushed
✓ localhost:5111/euagore:0.1.80.dev27 built in 0.8s   (local only)
[triton]  ✓ localhost:5111/triton-controller:0.1.80.dev27 pushed
✓ localhost:5111/triton-controller:0.1.80.dev27 built in 0.8s   (local only)
```

Off a terminal, or with nothing marked, the verb refuses (exit 2) with the valid values:

```console
$ nereus build < /dev/null
✗ no component chosen; valid values: apseudes, euagore, ..., triton

Next steps:

  nereus build --list
```

A verb or kind of the Reef of the same name keeps reaching it (`nereus build list`); a component of that name is reached by its path or `--component`.

### 3. Test it

```console
$ nereus test triton
→ make test-triton
...
✓ triton tested in 4.4s   (local only)
```

A recipe that fails ends the verb with its exit code.

### 4. Deploy it

`deploy` writes the component's `Delivery`, the way `nereus workload deploy` does, with the image of its last `nereus build` in this checkout; with none, it asks for `--image`. The Workload has the component's name, and the delivery Reef refuses one the catalog does not have:

```console
$ nereus deploy triton --environment dev
→ nereus workload deploy triton@dev --image localhost:5111/triton-controller:0.1.75.dev17
✓ delivery/deliveries/triton-dev created
✓ Recorded in the audit trail by the Nereus API
```

`--environment` is repeatable. With none, a terminal shows the Environments: mark one or more `Ready` ones, each its own journal line:

```console
$ nereus deploy triton
? Environments to deploy triton to (space marks, enter confirms)
   ● dev       vcluster   Ready
 » ● staging   vcluster   Ready
   - demo      vcluster   Expired (not selectable)
→ nereus workload deploy triton@dev --image localhost:5111/triton-controller:0.1.75.dev17
→ nereus workload deploy triton@staging --image localhost:5111/triton-controller:0.1.75.dev17
```

Off a terminal it refuses with the Ready ones (exit 2):

```console
$ nereus deploy triton < /dev/null
✗ no environment chosen; valid values: dev, staging

Next steps:

  nereus deploy triton --environment dev
```

With no delivery Reef installed, it leads to it (exit 2):

```console
$ nereus deploy triton --environment dev
✗ nereus deploy needs the delivery Reef, which this instance does not have

Next steps:

  nereus reef create delivery
```

### 5. See what your change touches

Before a PR, `nereus affected` names the components whose folders the branch changes and the checks it needs, each with the path that asked for it and its toggle, from the table `scripts/checks/paths`. `--checks` prints the lines `scripts/checks/which` prints:

```console
$ nereus affected
COMPONENT  PATH
triton     controllers/triton

CHECK            WHY                           TOGGLE
make checks      controllers/triton/server.py  -
make test-contract  controllers/triton/server.py  no

$ nereus affected --checks
make checks
make test-contract          toggle: no (controllers/triton/server.py)
```

### 6. Use it in any repository

Outside Nereus the recipe comes from the files, by the CLI's table `recipes.toml`: the team's script (Makefile, Taskfile, justfile, `package.json`), else a `Dockerfile` as the build, else the command of Maven, Gradle, .NET, Python, Cargo or Go.

A root with a recipe is one component; otherwise each project up to three folders down is one ([#2577](https://github.com/getnereus/nereus/issues/2577)), its recipe run in its folder. Hidden, ignored and `node_modules`-like folders are skipped:

```console
$ cd ~/src/shop
$ nereus test --list
COMPONENT     PATH               BUILD           TEST           FROM
apps-web      apps/web           npm run build   -              package.json
payments      services/payments  docker build .  go test ./...  Dockerfile go.mod
services-web  services/web       -               npm test       package.json
$ cd services/payments && nereus test --dry-run
→ go test ./...   (payments, from go.mod, in .)
```

Exceptions go to a committed `.nereus/config.yaml`, ranked first ([ADR 0037](../../adr/0037-declaration-next-to-code.md)); `nereus adopt` writes a skeleton per gap.

Two folders of one name are named by their paths.

## Check it worked

Each run writes one line to the audit journal: the component, the recipe, the duration, the result, the agent `NEREUS_AGENT` names, the branch and a salted id of the worktree, never its path. `--stats` reads them back:

```console
$ nereus build --stats
COMPONENT  AGENT  WORKTREE  RUNS  FAILED  MEDIAN  LAST
triton     nana   3f9c1a2e  3     1       41.0s   2026-12-03 19:40
```

A run no instance knows stays on this machine: [where a run goes](../../reference/audit-journal.md#the-workspace-journal).

## Next

- [Build a Nereid's image](image.md): what `make nereid-image-<name>` builds, and its labels.
- [Follow the golden path](../reefs/golden-path.md): a Workload from the catalog to an Environment.
