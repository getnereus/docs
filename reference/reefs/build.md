# The build Reef

Every command that builds an image from a Workload's source inside the cluster.

## Commands

- [`nereus build create hello-1`](../../specs/cli/reefs/build.html#build-create) create builds a Workload at the commit its Nereid read
- [`nereus build create`](../../specs/cli/reefs/build.html#build-create-unnamed) With no name, the API makes one from the Workload and the commit
- [`nereus build create`](../../specs/cli/reefs/build.html#build-create-branch) With --branch, the API builds the commit at the head of that branch
- [`nereus build get hello-1`](../../specs/cli/reefs/build.html#build-get) get shows the digest the registry answered
- [`nereus build list`](../../specs/cli/reefs/build.html#build-list) list shows every build, a line each
- [`nereus build get app-1`](../../specs/cli/reefs/build.html#build-private) A private repository is fetched with a token for that build alone
- [`nereus build delete hello-1`](../../specs/cli/reefs/build.html#build-delete) delete removes the Build and its Job, never the image
- [`nereus build trigger create triton`](../../specs/cli/reefs/build.html#trigger-create) trigger create builds a Workload on each new commit of its Mirror
- [`nereus build trigger list`](../../specs/cli/reefs/build.html#trigger-list) trigger list shows the commit each one saw and its last Build
- [`nereus build trigger get triton`](../../specs/cli/reefs/build.html#trigger-get) trigger get shows the Mirror it follows and the commit it saw
- [`nereus build trigger delete triton`](../../specs/cli/reefs/build.html#trigger-delete) trigger delete stops new Builds and leaves the ones it made

## Examples

### build-create

Two Jobs in the namespace builds: fetch, then build and push.

```bash
nereus build create hello-1 \
  --workload hello
```

``` { .text .output title="output" }
build/builds/hello-1 created (mandate: buildkit, nereid: buildkit)

Next steps:

  nereus build get hello-1
```

### build-create-unnamed

The Workload and the first 7 digits of the commit its Nereid read; when a Trigger has the Workload's name, that Build is the Trigger's, and this one takes -2.

```bash
nereus build create \
  --workload hello
```

``` { .text .output title="output" }
build/builds/hello-9f8e7d6 created (mandate: buildkit, nereid: buildkit)

Next steps:

  nereus build get hello-9f8e7d6
```

### build-create-branch

The commit comes from the Mirror of the Workload's repository; the Build keeps the branch and the commit.

```bash
nereus build create \
  --workload hello \
  --branch feat/greeting
```

``` { .text .output title="output" }
build/builds/hello-3c4d5e6 created (mandate: buildkit, nereid: buildkit)

Next steps:

  nereus build get hello-3c4d5e6
```

### build-get

Its phase, image and digest.

```bash
nereus build get hello-1
```

``` { .text .output title="output" }
Name:          hello-1
Workload:      hello
Commit:        a1b2c3d4e5f60718293a4b5c6d7e8f9012345678
Organization:  -
Project:       -
Mandate:       -
Nereid:        buildkit
Phase:         Succeeded
Inputs:        src-0f3e1a2b0f3e1a2b0f3e1a2b0f3e1a2b0f3e1a2b0f3e1a2b0f3e1a2b0f3e1a2b
Image:         localhost:31874/hello:hello-1
Digest:        sha256:3517762d3517762d3517762d3517762d3517762d3517762d3517762d3517762d
Job:           hello-1
```

### build-list

The Workload, the branch when it was made from one, the commit, the inputs, the phase and the digest.

```bash
nereus build list
```

``` { .text .output title="output" }
BUILD          WORKLOAD  BRANCH         COMMIT   INPUTS        STATUS     DIGEST               AGE
hello-1        hello     -              a1b2c3d  src-0f3e1a2b  Succeeded  sha256:3517762d3517  1h
hello-2        hello     -              -        -             Pending    -                    5m
hello-3c4d5e6  hello     feat/greeting  3c4d5e6  src-7c41d09e  Running    -                    5s
```

The portal shows the same under **Build**: the tabs **Builds** and **Triggers**, each with its list, the chosen item and **Delete** for who may.

The **+** starts a Build of a Workload, from a branch, a commit or the last commit read, and makes a Trigger. With no name typed, a Build takes the one the API makes. Neither is ever edited.

Who may create one at a Workload's owner and get that Workload needs no right on the whole installation: with no owner named, the API takes the Workload's before it asks for the right. The **+** offers those Workloads alone.

An `apply` that names no owner on a Build or a Trigger that exists keeps the owner it has, and takes the right to `apply` there, so the same file can be applied twice.

One stored with no owner stays with none until the file names it.

### build-private

An allow line for builds on the App's Mandate, then the Build.

```bash
nereus build get app-1
```

``` { .text .output title="output" }
Name:      app-1
Workload:  app
Phase:     Running
Message:   source fetched at a1b2c3d from https://github.com/example/app with a token for example/app (contents=read)
```

### build-delete

The image it pushed stays in its Repository.

```bash
nereus build delete hello-1
```

``` { .text .output title="output" }
build/builds/hello-1 deleted

Next steps:

  nereus build list
```

### trigger-create

The Mirror nereus copies the source of the Workload triton.

```bash
nereus build trigger create triton \
  --workload triton
```

``` { .text .output title="output" }
build/triggers/triton created (mandate: buildkit, nereid: buildkit)

Next steps:

  nereus build trigger get triton
```

A Trigger with no owner builds as its Workload's owner, so where there is no sandbox its Builds end `SandboxRequired`.

### trigger-list

After a push, once the Mirror pulled it.

```bash
nereus build trigger list
```

``` { .text .output title="output" }
TRIGGER  WORKLOAD  MIRROR  COMMIT   LAST BUILD      STATUS
triton   triton    nereus  a1b2c3d  triton-a1b2c3d  Ready
```

### trigger-get

Its Mirror, branch, commit and last Build.

```bash
nereus build trigger get triton
```

``` { .text .output title="output" }
Name:          triton
Workload:      triton
Organization:  getnereus
Project:       nereus/triton
Mandate:       -
Nereid:        buildkit
Mirror:        nereus
Branch:        main
Commit:        a1b2c3d4e5f60718293a4b5c6d7e8f9012345678
Last Build:    triton-a1b2c3d
Status:        Ready
```

### trigger-delete

No new Build of triton; triton-a1b2c3d stays.

```bash
nereus build trigger delete triton
```

``` { .text .output title="output" }
build/triggers/triton deleted; the Builds it created stay

Next steps:

  nereus build trigger list
```
