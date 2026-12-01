# Build, test and deploy from the folder

Run the team's own recipe for a component with `nereus build`, `nereus test` and `nereus deploy`, the folder-aware verbs of [ADR 0034](../../adr/0034-folder-aware-verbs.md). `build` and `test` need no login, network or Reef; `deploy` runs only when the delivery Reef is installed.

This is the first slice of journey [#2511](https://github.com/getnereus/nereus/issues/2511): one component, `triton`, named by its name or its path. Detection in any folder, the picker and the declaration next to the code come in the next steps.

## Before you start

- A checkout of `getnereus/nereus`: the verbs run the recipe at its root.
- Docker and the local registry `localhost:5111` for `build`: [Prepare the cluster](../../start/init.md) creates it.
- For `deploy`, the delivery Reef and the Environment you deploy to.

## Steps

### 1. Build the component

Name it, or give its path from the current folder (`nereus build controllers/triton`, or `nereus build .` inside it). The verb prints the recipe it calls, its output, then one line:

```console
$ nereus build triton
→ make nereid-sdk nereid-image-triton
...
✓ localhost:5111/triton-controller:0.1.75.dev17 pushed
✓ localhost:5111/triton-controller:0.1.75.dev17 built in 10.7s   (local only)
```

A verb or a kind of the Reef of the same name keeps reaching it: `nereus build list` still lists the build Reef's Builds. A component whose name is also one of those words is reached by its path or by `--component`.

### 2. Test it

```console
$ nereus test triton
→ make test-triton
...
✓ triton tested in 4.4s   (local only)
```

A recipe that fails ends the verb with its exit code.

### 3. Deploy it

`deploy` writes the component's `Delivery`, the way `nereus workload deploy` does, with the image of its last `nereus build`, or the one `--image` names:

```console
$ nereus deploy triton --environment dev
→ nereus workload deploy triton@dev --image localhost:5111/triton-controller:0.1.75.dev17
```

With no delivery Reef installed, it leads to it (exit 2):

```console
$ nereus deploy triton --environment dev
✗ nereus deploy needs the delivery Reef, which this instance does not have

Next steps:

  nereus reef create delivery
```

## Check it worked

Each run writes one line to the audit journal: the verb, the component, the recipe, the duration and the result. It goes to the journal of the last `nereus init`, or to this machine's own journal when there was none:

```console
$ nereus audit list
SEQUENCE  TIME                  TYPE                                        ACTOR           OUTCOME
1         2026-12-01T04:20:57Z  dev.getnereus.workspace.component.build.v1  local:9b085986  succeeded
```

## Next

- [Build a Nereid's image](image.md): what `make nereid-image-<name>` builds, and its labels.
- [Follow the golden path](../reefs/golden-path.md): a Workload from the catalog to an Environment.
