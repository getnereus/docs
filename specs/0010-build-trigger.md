# 0010. Build trigger: a new commit on a Mirror builds a Workload

**Status:** Proposed (2026-11-11)

From #914 (a push starts a build), with the owner's decisions of 2026-11-11 recorded on the issue.

## The answer

A `Trigger` of the build Reef names a Workload (here `triton`, the Workload of `test/scene-core-catalog.d/workloads/triton.yaml`, whose source is this repository). Its Nereid follows the scm Reef's Mirror of that Workload's repository and, whenever the Mirror's `status.commit` changes, creates a Build of that commit. Each Nereid writes only its own Reef's objects: the forgejo Nereid keeps the Mirror's commit, the buildkit Nereid creates the Builds.

```console
$ nereus scm mirror create nereus --from https://github.com/getnereus/nereus
✓ scm/mirrors/nereus created (mandate forgejo)

$ nereus build trigger create triton --workload triton
build/triggers/triton created (mandate: buildkit, nereid: buildkit)

Next steps:

  nereus build trigger get triton

$ git push origin main      # the Mirror pulls it on its interval

$ nereus build trigger list
TRIGGER  WORKLOAD  MIRROR  COMMIT   LAST BUILD      STATUS
triton   triton    nereus  a1b2c3d  triton-a1b2c3d  Ready

$ nereus build list
BUILD           WORKLOAD  BRANCH  COMMIT   INPUTS        STATUS     DIGEST        AGE
triton-a1b2c3d  triton    main    a1b2c3d  src-0f3e1a2b  Succeeded  sha256:4f2a…  2m
```

A commit that changes none of the Workload's inputs makes no Build (#4240):

```console
$ nereus build trigger get triton      # after a commit that changed only another folder
...
Commit:      f0e1d2c3b4a5968778695a4b3c2d1e0f12345678
Last Build:  triton-a1b2c3d
Status:      SameInputs
Message:     f0e1d2c changes none of its inputs: triton-a1b2c3d stands.
```

## Decided (owner, 2026-11-11)

- **The build Reef turns a commit into a Build**, not the scm Reef's webhook receiver: no Nereid writes another Reef's objects.
- **Webhook or watching is the Mirror's choice.** The forgejo Nereid already reads each Mirror's head on every pass (15 s), which is the watching mode; Forgejo's webhook, which shortens that by at most one pass, is a later slice (`nereus scm mirror create --webhook`). The build side is the same for both.
- **The opt-in is a kind of the build Reef, `Trigger`**, not a field of the Workload: the catalog Reef stays as it is, and deleting the Trigger stops it.
- **A new Trigger builds the commit the Mirror holds now**, without waiting for the next one: its list shows a result at once.
- **A burst of pushes builds the last commit only:** while a Build of the Trigger is not over (no phase yet, `Pending` or `Running`), nothing new starts, which bounds the builds, as spec 0009 asks.
- **A commit is built only when the inputs of the Workload changed since the last Build that succeeded** (owner, 2026-12-25, #4240). The inputs are the Workload's own `spec.source.path`, `dockerfile`, `contexts` and `args`: the Nereid holds no list of images. A failed Build does not count, and a commit whose inputs cannot be read is built: never a silent skip.
- **Deleting a Trigger keeps its Builds:** a Build is an image in the registry; the Trigger only automates them.

## The `Trigger` kind

Cluster-scoped, as a Build, a Workload and a Mirror are (`reefs/build/triggers.yaml`).

- `spec.workload` (required, never changes): the Workload of the catalog Reef it builds.
- `spec.owner` (an Organization or a Project): the owner of every Build it creates; absent, the Workload's, as a Build created by hand takes it, since every object has an owner (ADR 0015). The Nereus API writes it in a new Trigger, and the Nereid gives it to the Builds of one stored without it.
- `spec.mandate`: a build Mandate, so the Nereid that serves it and builds; absent, the Reef's default.
- `status`: `nereid`, `mirror` (the Mirror it follows), `branch`, `commit` (the last commit it saw on the Mirror), `lastBuild` (the Build it created last, or the one that stands for `commit`), `read` (what the Workload is built from at the last commit read, path by path, so a commit is read once), `reading` (the Job, and the Token, that read a commit now) and the `Ready` condition.

## What the Nereid does on each pass

1. Reads the Workload. None: `NoWorkload`. A Workload with no `spec.source.repository`: `NoSource`.
2. Finds the Mirror whose `spec.from` is that repository (same host, owner and name, any case, with or without `.git`). None: `NoMirror`. More than one: the oldest, as the forgejo Nereid does.
3. The Mirror is not `Ready`: `MirrorNotReady`. The Workload names a branch other than the Mirror's `status.branch`: `OtherBranch` (a Mirror follows its default branch only).
4. The Build it made last is `Pending` or `Running`: nothing new (`Building`); intermediate commits are skipped, so a burst of pushes builds the last one.
5. No Build of the Mirror's commit exists for this Trigger, and its last Build of this Workload that succeeded recorded its inputs: the Nereid reads the commit's (`Fetching` meanwhile, see "The inputs"). The same: no Build, `Ready` is `True` with reason `SameInputs`, and `lastBuild` is the one that stands. Different, or not readable: step 6.
6. Otherwise, when no Build of the Mirror's commit exists for this Trigger, it creates `<trigger>-<first 7 digits of the commit>` (the Trigger's name cut to 55 characters), with the Workload, the full commit, the branch the Mirror follows (#3790), the Trigger's owner and Mandate, and the label `build.getnereus.dev/trigger: <trigger>`. A Build of that name that is not this Trigger's: `NameTaken`. Then `Ready`, with `commit` and `lastBuild`.

The details of those steps:

- A Build with no phase yet counts as not over, as `Pending` does (step 4).
- `status.commit` is the Mirror's commit the Trigger saw on its last pass, built or not yet.
- The cut name loses a trailing hyphen before `-<commit>`, so it never holds `--`.
- The Build carries the Trigger's `spec.mandate` only when it names one; with none, the Build names none either and gets the Reef's default, as a Build created by hand.

A new Trigger builds the commit the Mirror holds when it is created. A Build it created is never deleted by it: deleting the Trigger leaves its Builds.

## The inputs (#4240)

The hash of a Workload's inputs at a commit, `src-<sha256>`, covers its `path`, its `contexts` with their names, its `args`, the git tree id of each of those folders at the commit, and the blob id of the `.gitattributes` of every folder above them, or that there is none. A tree id changes with any file under the folder, so nothing has to be compared file by file; a `.gitattributes` above the folder changes what git checks out in it (line endings, for one) with the same tree id, so it is hashed on its own. A `dockerfile` the Workload names (#4099) adds its path, its blob id, and those of the `.dockerignore` next to it (`<dockerfile>.dockerignore`) and of the `.gitattributes` above it, never the rest of its folder; one that is a symbolic link, or is reached through a folder that is one, has no id to read here, so every commit is built. With no `dockerfile` the hash is the one of before. `status.inputs` of a Build holds the hash of what that Build was made from: its own fetch says the tree ids it cloned, and the hash takes the path, dockerfile, contexts and arguments its build Job got, so a Workload changed while a Build waited is never recorded wrong. A Build made by hand has it too, but only this Trigger's own Builds stand for a commit.

**Where the tree ids of a new commit are read from:** a Job of the namespace `builds`, made for the Trigger (`0-inputs-<hash of the Trigger's uid>`), with what a Build's fetch may do: git alone, 443 to public addresses, and a private repository's Token under the same rule (`BUILD_TOKEN_OWNERS`). It fetches the commit's trees with no file content (`--filter=blob:none`), checks nothing out, and writes one line per path to its termination message. It needs no permission the Nereid did not have. Forgejo's copy was the other way: it asks for a credential of Forgejo in a Nereid that reads no Secret, a way to its Service, and is not what a Build clones.

**Before anything is read,** the Nereid runs the gates of a Build that refuse it for good (its owner, the sandbox, its Mandate's mode and egress hosts): a Trigger whose Build would be refused gets no Job and no Token, only that Build, which says why. **However a reading ends,** its Job and Token go: when it was read or could not be, and when the Trigger stops waiting for it in another way (the Mirror not Ready, the Workload with no source, the last Build deleted, the Trigger held or without its Mandate). `status.reading` is written before they are made and cleared after they are deleted, so a pass that stopped halfway leaves none. **A reading has a bound:** the Job ends in 5 minutes, and a Token still pending 5 minutes after it was asked counts as not readable, so the commit is built.

A burst of commits starts the reading again for the newest one each time, so while commits come faster than a reading takes, the Trigger stays in `Fetching`; it reads the last one once they stop.

What always builds, as before: the first Build, one after a Build that recorded no inputs (made before #4240), a Workload whose `path` is the whole repository (its tree changes with every commit), a folder that is a symbolic link, and any failure on the way (`builds` not proven contained yet, no token, a failed Job, an answer that is not one id per path).

What the hash does not see: a base image whose tag moved, and a package a `RUN` downloads. `nereus build create` builds the commit again by hand.

## Security (OWASP)

- **A08, software and data integrity:** only the commits a Mirror pulled are built, from the repository the Workload names; nothing outside the cluster can name a commit. The Forgejo webhook slice adds its signature check before it changes anything.
- **A01, broken access control:** a Trigger's Builds carry its owner, so the gates of spec 0009 hold: in portable mode only an operator's Builds run, a team's ends `SandboxRequired`. A Trigger cannot give its Builds an owner the person could not give a Build by hand (the CLI checks it as for `nereus build create`).
- **CI/CD-SEC-04, poisoned pipeline execution:** a Mirror pulls a branch, never a fork's pull request.
- **Bounded builds:** at most one Build of a Trigger runs at a time (step 4), and one Job that reads its folders, of 5 minutes at most.
- **What the repository says is untrusted:** the folders' names are checked before they reach the Job, by its environment and never its script, and its answer counts only as one 40-digit id (or, for a `.gitattributes`, none) per path asked, in order and of its kind, from the Pod of that very Job. Whoever may push can at most have a commit built, or their own left out.

## Stand-ins

None: the trigger watches the Mirror's status; the webhook is a later slice, not a stand-in.

## Done when

- `make test`: the buildkit Nereid's unit tests cover each step above; the CLI's cover `nereus build trigger create|list|get|delete`.
- `make scene-build` (owner, 2026-11-12): a Build fetches its Workload's repository from upstream, and its fetch never reaches a private address (#1141), so a fake Git host in the cluster cannot end in `Succeeded`. The scene has two acts instead. First, a public repository: a Mirror `build-fixtures` of `getnereus/build-fixtures` on GitHub, a Workload `fixtures` of its `main` and the Trigger `fixtures`, which builds the Mirror's commit at once, `Succeeded` with the registry's digest; this repository and its Workload `triton` take their place once it is public (#1337), since a Mirror of a private repository needs a credential (#1396). Second, a push: a Mirror `app` of the fake Git host and a Trigger `app`; a commit on the fake reaches the Mirror within a pass and makes a Build of that commit, whose fetch fails since the host is private. The rule of a burst of pushes (one Build at a time, the last commit) stays in the unit tests, since the fake's fetch fails in seconds.

## What is left to other issues

- Forgejo's webhook (`--webhook` on a Mirror), which updates the Mirror's commit at once.
- A branch other than the Mirror's default branch.
- A quota per repository across Triggers.

## Learn more

- OWASP, [Top 10 CI/CD Security Risks, CICD-SEC-04](https://owasp.github.io/www-project-top-10-ci-cd-security-risks/CICD-SEC-04-Poisoned-Pipeline-Execution).
- Flux, [image automation](https://fluxcd.io/flux/components/image/): a controller that follows a source and acts on a new revision, the shape a Trigger takes here.
