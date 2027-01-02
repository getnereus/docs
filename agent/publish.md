# Publishing on ghcr.io

`make promote` (#850, #1271) copies the seed images and the charts to `ghcr.io/getnereus/nereus` by digest. A package it creates there starts **private**, and only a person can make it public, once, in GitHub's UI (#1338).

```console
$ GHCR_USER=maria GHCR_TOKEN=... make promote
✓ ghcr.io/getnereus/nereus/forgejo-controller@sha256:...
! 1 package(s) answer only with a credential: GHCR creates a new package private, and its API cannot
  make it public (#1338). Once per package, open its settings, Danger Zone, Change visibility, Public (irreversible):
  ghcr.io/getnereus/nereus/forgejo-controller: https://github.com/orgs/getnereus/packages/container/nereus%2Fforgejo-controller/settings
  next: make promote CHECK=1 finds every one with no credential
```

Then check with no credential, as anyone pulling does: a private package fails with its settings link.

```console
$ make promote CHECK=1
✗ ghcr.io/getnereus/nereus/forgejo-controller:0.1.0 is private: make it public at https://github.com/orgs/getnereus/packages/container/nereus%2Fforgejo-controller/settings (Danger Zone, Change visibility, Public)
```

## Publishing a release

A release is published from `main`'s HEAD and tagged there by one command (#1350), with no version-bump commit and no release branch: a merge to `main` is what gets published.

```console
$ git switch main && git pull --ff-only
$ scripts/registry/release publish --dry-run
  would publish 0.1.7 from 3f1c2ab (main, after v0.1.6)
  ...
  flux-controller: :src-a17c9b3e01f2 exists, would reuse sha256:3c1e...
  doris-controller: inputs changed, would build :src-4f1e2d0c9a88
  nereus-api: platform image, would build at 0.1.7
  3 to build, 22 reused
  ...
! 1 package(s) not public on ghcr.io yet, each needs a click after the publish (docs/agent/publish.md):
  ghcr.io/getnereus/nereus/doris-controller
$ GHCR_USER=maria GHCR_TOKEN=... make release
building at 0.1.7 from 3f1c2ab (main)
...
promoted the images and the charts to ghcr.io/getnereus/nereus (cli/src/nereus/charts/nereus/images.lock packaged into the chart nereus)
built 3 image(s), reused 22; tagged and pushed v0.1.7 on 3f1c2ab
ok: promote CHECK=1 finds every package with the same digest
```

- **The version:** the next patch after the highest tag `v*`, reachable from `main` or not (`v0.1.6` sits on its old release branch's commit); `--version` names another.
- **Git keeps no version and no digest** (#186): the CLI reads its version from the tag (hatch-vcs: `0.1.7` on `v0.1.7`, `0.1.8.devN` after it, `nereus --version`), and so do the images, so the publish tags HEAD locally before the build, checks the CLI reads it, and deletes the tag if it fails before the push. The charts say `0.0.0-dev` in git: their version is set in the working tree for the packaging only and put back when it ends.
- **Every image by digest** (#1351): `make promote ONLY=images LOCK=<file>` writes `images.lock` into the chart `nereus`, one line per image, `<name>=<repository>:<tag>@sha256:<digest>`, the digest the target answered after the copy; the release packages it with the chart and removes it at the end (git ignores it). The chart runs the API and thetis as `<repository>@<digest>`, with no tag, and writes each Nereid's image into the Profile the same way, so a tag moved on ghcr.io changes nothing that runs, and an unchanged image keeps its Pod spec (#1574). A chart from git has no lock: it needs `image` and `thetis.image` given, and images built by hand (`nereids.registry=localhost:5111`, or `nereids.tag` given) keep their tag. `make test-e2e-helm-ghcr` fails on any Deployment that runs a `ghcr.io/getnereus/nereus` image with no digest.
- **Only what changed is built** (#1574): one platform version for people, and each image tagged by its inputs too, `:src-<hash>` (`make image-inputs`, `scripts/registry/image-inputs`): a sha256 of `git ls-tree` of its folder (and `lib/nereid/` when built with nereid-sdk) and its build arguments, at the committed tree. An image whose `:src-<hash>` the target already holds is reused: promote tags its digest with the new version too and the lock names that digest, so its Pod spec does not change and its Pod is not restarted. The API and thetis install the CLI at the release's version, so they are built every time. A reused image keeps the version label it was built at: the version in which it last changed. `make release REBUILD=1` builds every one, for a base image's update (#1604).
- **The dry run names the packages not public yet** (#3913), images and charts, so the clicks above are known before the tag is out: it asks ghcr.io with no credential and only warns, since a new package cannot be made public before its first push. When ghcr.io does not answer, it says `visibility not checked` and for how many packages.
- **The dry run ends with each component's own next version** (#4029), for `getnereus-nereid-sdk` and `flux` first, and nothing is tagged with it yet: the commits since the tag `<component>-v<x.y.z>` that touch its inputs, `feat` raising the MINOR and any other type the PATCH, a change of `lib/nereid/` alone only a Nereid's PATCH, and no commit the MAJOR. A component with no tag starts from the version its `cz.yaml` holds, as `getnereus-nereid-sdk` does, else from `0.1.0` (owner, 2026-12-24). It runs alone too: `scripts/registry/component-versions getnereus-nereid-sdk flux`.
- **It refuses** another publish holding the lock (a `flock` in the clone's git dir), a working tree with changes, a branch other than `main`, a HEAD that is not the remote's `main`, a version already tagged, a CLI that does not read the new tag, and nothing to publish since the last tag (no change under `api/`, `controllers/`, `lib/`, `cli/src/` or the `Makefile`).
- **The check again, later:** `make promote CHECK=1` on the tagged commit, with the `IMAGES=` and `REUSE=` the release printed (the reused images are not in the local registry), finds the images and the charts published at the tag by the digests the release pushed to the local registry (the charts say `0.0.0-dev` in git, so their files cannot be compared there): a chart changed at the right version answers another digest and fails.
- **Plain git only:** the remote is `NEREUS_RELEASE_REMOTE` (default `origin`) and the destination `NEREUS_PROMOTE_TARGET`; nothing in it calls `gh`.
- The first real publish of each new way of publishing waits for the owner's go (#1559's envelope).

## Publishing the CLI

After `make release`, an optional step publishes the CLI to the public repository `getnereus/install` (#1782), where anyone on Linux installs it with `curl -fsSL https://getnereus.github.io/install/install.sh | sh`: one GitHub Release per version, `v<x.y.z>`, with the wheel, `latest.json` (`version`, `wheel`, `sha256`) and `install.sh`. `make release` does not run it.

```console
$ make cli-publish
built nereus-0.1.22-py3-none-any.whl at v0.1.22 (9d0e886): 222 files, every file of cli/src/nereus/ inside
wrote /tmp/nereus-cli-publish.Ab12Cd/latest.json: {"version": "0.1.22", "wheel": "https://github.com/getnereus/install/releases/download/v0.1.22/nereus-0.1.22-py3-none-any.whl", "sha256": "627c..."}
dry run: nothing changes on GitHub (--publish runs it)
  would run: gh release create v0.1.22 ... --repo getnereus/install --title nereus\ 0.1.22 ... --latest
  would commit install.sh index.html README.md .nojekyll of deploy/install/ to getnereus/install's default branch when they changed, and push
$ make cli-publish PUBLISH=1
```

- **The wheel** is built at the tag (`VERSION=0.1.N`, default the highest tag `v*`) in a throwaway git worktree, so hatch-vcs reads the version from the tag; the script refuses a wheel whose name or `METADATA` says another version, or that misses any file of `cli/src/nereus/` (the charts, CRDs, manifests, assets and the Reefs and tree it links).
- **The charts inside the wheel are git's** (`0.0.0-dev`, no `images.lock`): only the charts `make release` pushes to ghcr.io carry the version and the digests.
- **Once, first:** `make cli-publish SETUP=1` says how it would create `getnereus/install` public, push `deploy/install/` (`install.sh`, `index.html`, `README.md`) to its default branch and turn on GitHub Pages from its root; `SETUP=1 PUBLISH=1` does it.
- **It refuses** a tag that does not exist and a release that exists, unless `FORCE=1`, which replaces its files. The credential is the gh CLI's.
- **The check:** `make cli-install-test` (about 30 seconds, docker and the network) builds the wheel from the working tree at a throwaway tag, serves it with `python3 -m http.server`, runs `install.sh` in a clean `ubuntu:24.04` container and requires `nereus --version` to print that version; a wrong sha256 installs nothing.
- The first real publish waits for the owner's go.

## Publishing the SDK

`make sdk-publish` publishes the Nereids' SDK (`lib/nereid`) to a public repository, `getnereus/pypi`, the record of the static package index that the Nereus instance itself will serve at `https://pypi.getnereus.dev/simple/` (#4017, ADR 0045 (the packages Reef)): the repository serves nobody. It is a dry run unless `PUBLISH=1`, which waits for the owner's go.

```console
$ make sdk-publish
read git@github.com:getnereus/pypi.git: 1 published wheel(s) on main
built getnereus_nereid_sdk-0.16.0-py3-none-any.whl at 9d0e886: 18 files, every file of lib/nereid/src/ inside, and the LICENSE
wrote the public repository's content into /tmp/nereus-sdk-publish.Ab12Cd:
  ...
dry run: nothing was sent (--publish pushes it to git@github.com:getnereus/pypi.git, one commit); the check, once pypi.getnereus.dev serves it:
  scripts/registry/sdk-check --package getnereus-nereid-sdk --version 0.16.0 --sha256 627c...
```

- **The name** is `getnereus-nereid-sdk` (owner, 2026-12-24), the only one a publish takes; the module stays `nereid`. Up to 0.15.0 it was `nereid-sdk`, never tagged nor published; a tag with that prefix is never picked (#4030).
- **The commit** must be on `main` of this checkout's `origin`, which a publish fetches first.
- **`PUBLISH=1`** is the only value that publishes; any other, `PUBLISH=0` too, is an error. It and `VERSION` count only after `make sdk-publish`, never from the environment (`PUBLISH=1 make sdk-publish` is a dry run).
- **A published version is never replaced:** the same bytes change nothing, other bytes are refused: bump the version instead.
- **What is published** is read from a clone of the public repository. When it cannot be read, was changed by hand or is another repository, the script refuses; only a repository with no commit counts as empty.
- **The mark** is `record.json`, which the first publish writes: it says the repository is the record of `pypi.getnereus.dev` and names its index pages. A repository with commits and without it is refused.
- **Its history** is read too. Any wheel ever dropped, renamed or changed stops every publish, and so does somebody else's commit in `packages/`, `simple/`, `record.json` or `withdrawn.json`; one in other files is only reported, by its hash. A commit on top does not undo it: put the branch back to the commit before it. A history rewritten by a forced push is not noticed. The one wheel that may be gone is a withdrawn one (below, "Taking a withdrawn version off the record").
- **The bytes** are the same for the same tag while `HATCHLING` in the script stays the same: hatchling writes its own version into the wheel.
- **The public commit** is unsigned, dated in UTC and by `Nereus <noreply@getnereus.dev>`, author and committer, whatever the checkout, the config or the environment say. Your git hooks run; a commit one of them changed is not pushed.
- **The repository** is `pypi` beside this checkout's `origin`, so git uses the same credential; `NEREUS_PYPI_REMOTE` names another. A user or a token in that URL goes to git only, never to the output.
- **The check,** `scripts/registry/sdk-check`, installs with `pip` and `uv` in clean environments from that index only and requires the digest the publish printed. It stops when `pip` still reads a setting of the machine.

Once, for the first publish, by the owner and in this order:

1. See the content before anything exists: `scripts/registry/sdk-publish --ref HEAD --first`.
2. Tag the merged commit whose `lib/nereid/pyproject.toml` has the version to publish, and push the tag: `git tag getnereus-nereid-sdk-v<version> <commit>`, `git push origin getnereus-nereid-sdk-v<version>`.
3. Create the repository with no file in it: `gh repo create getnereus/pypi --public`.
4. `make sdk-publish`, read the folder it names, then `make sdk-publish PUBLISH=1`.
5. Leave GitHub Pages off and make no DNS record by hand: the repository serves nobody.
6. On the machine that runs the instance, with the owner's go, the storage Reef, its `versity` Nereid and the Bucket: the work of #4118 (the storage Reef and its versity Nereid run on the instance, with the Bucket packages-pypi). The lock never changes once the Bucket is made:

   ```console
   $ nereus reef apply storage
   $ nereus nereid apply versity --reef storage
   $ nereus storage bucket create packages-pypi --owner project/core --object-lock governance --retention 1y --read-key
   ```

7. There too, write the key file and fill the Bucket, a dry run first (below).
8. Install the packages Reef's Nereid and its Route (below, "The host in front of the Bucket"): #4121 (pip installs the SDK from pypi.getnereus.dev, served by the instance).
9. Then run the `sdk-check` line the publish printed, from a machine with no credential.

Stand-in: the index published from a workstation, until the packages Reef publishes it (#2766).

### The Bucket behind the host

`make packages-fill HOST=pypi` sends the record's files to the write-once Bucket behind `pypi.getnereus.dev` (#4119), and is the restore as well: it sends only what the Bucket lacks. Run it where the instance runs, since the Bucket answers only there. It is a dry run unless `SEND=1`, which waits for the owner's go and needs `COMMIT`, the record's commit the dry run showed. The three count only on `make`'s command line.

```console
$ export NEREUS_PACKAGES_S3_URL=http://s3.example.com:7070 NEREUS_PACKAGES_KEY_FILE=<file>
$ make packages-fill HOST=pypi
read https://github.com/getnereus/pypi.git at 3f2a91c04be1d5b7a6f8e9c0d1b2a3f4e5c6d7b8, the record of pypi.getnereus.dev: 1 file(s) and 3 index page(s); not sent: README.md, record.json
read the bucket packages-pypi at http://s3.example.com:7070, Object Lock governance, 1y:
  missing  packages/getnereus_nereid_sdk-0.16.0-py3-none-any.whl  sha256 627c...
  missing  simple/getnereus-nereid-sdk/index.html  sha256 91b0...
  missing  simple/index.html  sha256 0c4e...
  missing  index.html  sha256 5d77...
dry run: nothing was sent (--send --commit 3f2a91c04be1d5b7a6f8e9c0d1b2a3f4e5c6d7b8 sends these 4, in this order; with make, SEND=1 COMMIT=<that commit>)
$ make packages-fill HOST=pypi SEND=1 COMMIT=3f2a91c04be1d5b7a6f8e9c0d1b2a3f4e5c6d7b8
```

The key file is written from the Bucket's Secret with no value on the screen. `nereus storage bucket get packages-pypi` names the Secret and its namespace, and the CLI never reads it, so an administrator uses `kubectl`:

```console
$ (umask 077; kubectl get secret packages-pypi-bucket --namespace <namespace> --output go-template='access-key-id={{index .data "access-key-id" | base64decode}}{{"\n"}}secret-access-key={{index .data "secret-access-key" | base64decode}}{{"\n"}}' > <file>)
```

- **The files go first and the index pages last,** each read back and compared with the record by sha256. A run that stops in the middle is finished by the next one; run again after that, it changes nothing.
- **A file under `packages/` with other bytes in the Bucket** stops the run before anything is sent. An index page that changed is written as a new version, so a bucket without Object Lock, or with no default retention, is refused.
- **A file under `packages/` that the record lacks** stops the run too: the record is older than the Bucket and would put old index pages back, or somebody else wrote to the Bucket. The message names the files. A withdrawn file, by its path and its sha256, does not stop it: it is not sent, and the run says that the Bucket still holds its bytes.
- **The key** is the Bucket's writer's, `access-key-id` and `secret-access-key` of its Secret. Give it by a file outside the repository that only you can read (`chmod 600`): `--key-file` or `NEREUS_PACKAGES_KEY_FILE` names it, and `scripts/registry/packages-fill --help` says its two lines. It is never an argument and never printed. A dry run needs it too.
- **The record** is `getnereus/<HOST>` on GitHub, from a fork's checkout too; `--record` or `NEREUS_PACKAGES_RECORD` names another https or ssh URL, or a clone, which is read at the commit it has checked out.
- **A file over 100 MiB** in the record is refused before the Bucket is read, and no proxy of the environment is used to reach the Bucket.
- **Any host's record works,** the charts' too: it needs its files under `packages/` and a `record.json` with `kind` (`record`), `host` and `index`, the pages that may change.

### The host in front of the Bucket

The `eupompe` Nereid (#4890, [`controllers/eupompe`](https://github.com/getnereus/nereus/tree/main/controllers/eupompe)) serves `pypi.getnereus.dev` from the Bucket. It is on the instance since 2027-01-01 (#4121, pip installs the SDK from pypi.getnereus.dev, served by the instance), and in no profile. To make it again, with the owner's go:

1. The Bucket `packages-pypi`, filled from the record, with its read-only key: `nereus storage bucket get packages-pypi` prints `read key: secret packages-pypi-bucket-read`. A Bucket made without `--read-key` gets one with `readKey: true` in its file and `nereus storage bucket apply`.
2. The cache rule at Cloudflare (below), before the Route makes the host public.
3. The Reef, the Nereid and, once the Nereid says `Serving`, the Route:

   ```console
   $ nereus reef create packages
   $ nereus nereid apply eupompe --reef packages --publish pypi
   $ nereus edge route create pypi --hostname pypi.getnereus.dev --endpoint packages/pypi
   ```

4. `nereus nereid get eupompe --output yaml`: its Ready condition says `Serving`. Any other reason names the file, the key or the Bucket that is missing. The table says `NotConformant` instead of Ready on an instance whose Reef has no kind yet (before #4933, the packages Reef has its three kinds); the host answers all the same, and `nereus reef apply packages`, then `nereus nereid apply eupompe --reef packages`, bring the kinds with nothing taken down. When the apply times out, for example with the Bucket still empty, the endpoint is not published and the Route says `NotPublished`: run the same apply again once the Nereid is Ready.
5. The DNS record, which the edge Reef's Mandate makes when it has an API token.
6. From a machine with no credential, the `sdk-check` line the publish printed, and a few paths that must answer `404`: `/v1/whoami`, `/realms/nereus`, `/packages/`.

After a publish there is nothing to do here but `make packages-fill`: until the Bucket is filled the host serves the list before it, with the reason `WaitingForBucket`. A file taken off the record stops being served in about seven minutes: up to five until the record is read again, and the time the kubelet takes to hand the new list over.

### The cache in front of the host

One cache rule of the `getnereus.dev` zone, made by hand in Cloudflare's dashboard (Caching > Cache Rules > Create rule), a stand-in until the `cloudflare` Nereid keeps it (#4931, a Route of the edge Reef says how its host is cached):

| Field | Value |
|---|---|
| Rule name | `pypi.getnereus.dev: cache by the origin's Cache-Control` |
| Expression | `(http.host eq "pypi.getnereus.dev")` |
| Cache eligibility | Eligible for cache |
| Edge TTL | Use cache-control header if present, bypass cache if not |
| Browser TTL | Respect origin TTL |

- **The times are the file server's:** a year for the files, five minutes for the indexes, none for a `404`.
- **Browser TTL is needed:** without it the zone's default raises the indexes' five minutes to four hours for whoever reads them.
- **Deploying the rule before the Route** makes the dashboard warn that the host has no proxied DNS record: choose "Ignore and deploy rule anyway", since the edge Reef makes the record.
- **The check:** `curl -sI https://pypi.getnereus.dev/simple/`, twice, says `cache-control: public, max-age=300` and `cf-cache-status: HIT`.
- **No limit per address** (owner, 2027-01-01): the Free plan has one rate limiting rule, and the login keeps it.

### Taking a withdrawn version off the record

`nereus packages release withdraw` stops the host's answer, and `make sdk-withdraw` is the record's side of it (#4974): the version's files and links leave `getnereus/pypi`, and its `withdrawn.json` lists them, in one commit. It is a dry run unless `PUBLISH=1`, which waits for the owner's go.

```console
$ make sdk-withdraw VERSION=0.16.0 REASON=secret
read git@github.com:getnereus/pypi.git on main; what a withdrawal of getnereus-nereid-sdk 0.16.0 changes there, in one commit:
  removed  packages/getnereus_nereid_sdk-0.16.0-py3-none-any.whl  sha256 627c...
  changed  simple/getnereus-nereid-sdk/index.html  its links to them gone
  added    withdrawn.json  1 more, reason secret, 1 in all
dry run: nothing was sent (--publish pushes it to git@github.com:getnereus/pypi.git, one commit; with make, PUBLISH=1)
what stays, and a person does:
  ...
```

- **The list is public:** each file's path, its sha256 and one reason of `secret`, `personal-data`, `legal`, `other`. Never write what leaked in the repository, a commit's message included.
- **It is one way:** `make sdk-publish` refuses an entry changed or removed later, a file taken off by another commit than the one that lists it, an entry for a file the history never held, and a withdrawn file that is back.
- **The version never comes back,** in any spelling (`1.0`, `1.0.0`, `v1.0`) and as no wheel nor source archive: `make sdk-publish` and `make sdk-publish-pypi` refuse it, and `make packages-fill` never sends its files, a restore included.
- **Then `make packages-fill HOST=pypi`,** so the Bucket gets the page without the link.
- **No byte is deleted.** The Bucket keeps them until its Object Lock ends, unless the gateway's root credential removes them sooner. The record's git history keeps them too, in every clone and fork.
- **Do not rewrite that history yet:** once its commits no longer hold the file, `make sdk-publish` refuses the record, since the list names what was never there. No command settles that today: ask the owner first.

### The same file on public PyPI

Public PyPI does not wait for `pypi.getnereus.dev` (owner, 2026-12-24). `make sdk-publish-pypi` takes the wheel from the record, the repository `make sdk-publish` pushes to, checks it and uploads that file, never another build (#4034). It is a dry run unless `PUBLISH=1`, which waits for the owner's go; `VERSION=0.N.0` names another version than the highest in the record; both count only on `make`'s command line.

```console
$ make sdk-publish-pypi
read git@github.com:getnereus/pypi.git: getnereus_nereid_sdk-0.16.0-py3-none-any.whl, 75288 bytes, sha256 627c..., which its link gives too
built getnereus_nereid_sdk-0.16.0-py3-none-any.whl at 9d0e886: 18 files, every file of lib/nereid/src/ inside, and the LICENSE
the wheel built from getnereus-nereid-sdk-v0.16.0, on the main of git@github.com:getnereus/nereus.git, has the same sha256
read https://pypi.org: getnereus-nereid-sdk 0.16.0 is not there (...)
dry run: nothing was sent and no token was read (--publish uploads that file to https://upload.pypi.org/legacy/)
```

1. Tag the merged commit and push the tag, then create the repository if it does not exist, as in the first publish above.
2. `make sdk-publish`, then `make sdk-publish PUBLISH=1`. The steps after it, up to the host answering, are no condition of the next ones.
3. `make sdk-publish-pypi`, and read what it would send.
4. Put the token where the script reads it (below), then `make sdk-publish-pypi PUBLISH=1`.
5. Run the `pip install --no-deps getnereus-nereid-sdk==<version>` it prints, in a new environment.

- **The check of the file** does not trust the record alone, a dry run too: the version has its release tag, the tag's commit is on `main` of `origin`, and the wheel built from that tag has the same sha256. Otherwise it is refused. The same tag gives the same bytes on Python 3.12 to 3.14, but not with another `HATCHLING`: upload a version before you change that pin.
- **From a fork** a publish to the real PyPI is refused: this checkout's `origin` must be `getnereus/nereus` and the record `getnereus/pypi`, by https or ssh, since the record and the release tag both follow `origin`. A dry run works there and prints both addresses; `make sdk-publish` works from a fork as before.
- **The token** goes into a file outside the repository that only you can read (`chmod 600`): `--token-file` or `NEREUS_PYPI_TOKEN_FILE` names it, and `scripts/registry/sdk-publish-pypi --help` says the default. The variable `NEREUS_PYPI_TOKEN` may hold the token instead. It is never an argument and never printed; a dry run does not read it.
- **The first upload** of a project needs a token of the whole account. Right after it, make a token for this project alone, put it in the file and delete the first one on PyPI.
- **A version on PyPI is never replaced:** the same file there changes nothing; any other file for that version, or a yanked one, is refused: publish a new version, in the record first.
- **The result** is read from PyPI's JSON API: the sha256 there must be the record's. An upload that ends with no clear answer (a timeout, a 5xx) is settled by that reading, never by a second upload. When it still says the file is not there, make a dry run some minutes later before you publish again.
- **A stand-in** for a test: `--remote` or `NEREUS_PYPI_REMOTE` for the record, and `--pypi-url` with `--upload-url`, always both, each https, or http on loopback.

## Publishing the docs

The docs site is published to the public repository `getnereus/docs` (#2016), which holds only the built site, and GitHub Pages serves it from the root of its default branch at `https://docs.getnereus.dev/`. CI is off, so it is published from a workstation, the way the CLI is.

```console
$ make docs-publish
built the docs at 879cc0e (240 pages, 632 files, 36M) into /tmp/nereus-docs-publish.Ab12Cd/site
wrote CNAME: docs.getnereus.dev
dry run: nothing changes on GitHub (--publish runs it)
  would commit 37 changed files of the site to getnereus/docs's main, and push
$ make docs-publish PUBLISH=1
pushed 879cc0e to getnereus/docs: https://docs.getnereus.dev/
```

- **When:** after every merge, by itself (owner, 2026-11-23, #2161). The hook `.claude/hooks/docs-publish-after-merge` runs after a `gh pr merge` and starts `scripts/docs/publish-main` in the background, which checks out `origin/main` in a throwaway worktree and runs `scripts/docs/publish --if-changed --publish` there: it publishes only when `docs/`, `mkdocs.yml` or `scripts/docs/` changed since the commit the last publish names. `scripts/merge/batch` merges from Python, which the hook never sees, so it starts `scripts/docs/publish-main` itself once a batch has merged a branch, and prints the same `tail -f` line (#3194). Its log is `~/.local/state/nereus/docs-publish.log`; a session whose merge failed to publish reads it and fixes the cause. By hand: `scripts/docs/publish-main`, or `--dry-run`.
- **The build** is `make docs-build`'s (`scripts/docs/build`, Zensical with `--strict`, so a broken link fails it) into a temporary folder, never `site/` in the checkout; `CNAME` and `.nojekyll` are written into it.
- **It refuses** a working tree with changes on `PUBLISH=1`: each publish is one commit `docs: <commit>` naming the source commit, and the history is kept (a few MB per publish; revisit if the repository passes 1 GB). A page the docs drop leaves the repository too.
- **Once, first:** `make docs-publish SETUP=1` says how it would create `getnereus/docs` public, push the site, turn on GitHub Pages from `main`'s root with the custom domain and enforce HTTPS; `SETUP=1 PUBLISH=1` does it. HTTPS is enforced only once GitHub has issued the domain's certificate, minutes after the DNS record answers: run it again then.
- **The DNS record,** by hand once in the Cloudflare zone of `getnereus.dev`: `docs` `CNAME` `getnereus.github.io`, **DNS only** (no proxy, so GitHub can issue the certificate). Made on 2026-11-21; the cloudflare Nereid takes it over with #577.
- **The check:** `test/docs-publish-test` (in `make test`) runs the script against a fake `gh` and a bare repository; after a real publish, `curl -sS https://docs.getnereus.dev/llms.txt` answers 200.
- `repo_url` and `edit_uri` in `mkdocs.yml` answer 404 to a reader until #9 opens `getnereus/nereus`.

Stand-in: the docs published from a workstation to GitHub Pages, until the platform builds and serves its own docs (#24, #577).

## The gh CLI's token as the credential

`make release` and `make promote` can take the gh CLI's token as `GHCR_TOKEN`, with no separate credential, when it holds the `write:packages` scope. Check it with `gh auth status`, which lists the `Token scopes`; when the scope is missing, add it with `gh auth refresh --scopes write:packages`.

```console
$ GHCR_USER=maria GHCR_TOKEN="$(gh auth token)" make release
```

Never print the token: at most its first 3 characters (`${GHCR_TOKEN:0:3}`). Found while publishing 0.1.14 (#1755).

## The published release's check

Once every package answers with no credential, `make test-contract FROM=ghcr` and `make test-e2e FROM=ghcr` (#1464) install what was published, as a person does: a k3d cluster made by hand, the charts `nereus-reefs` and `nereus` from `oci://ghcr.io/getnereus/nereus/charts` at the highest tag's version (`NEREUS_CHART_VERSION` names another) with helm, and thetis pulling the reference Nereids from ghcr.io, then the core's checks of `make test-contract` and `make test-e2e`, in a few minutes.

It is what a release names next, recorded in `docs/checks/test-contract-ghcr.json` and `docs/checks/test-e2e-ghcr.json`. `make test-e2e-helm-ghcr`, with every real tool (about 20 minutes), runs only on the owner's word (#1420's level 4).

## Why a click

- GitHub creates every new package private, and its REST API has no call to change a package's visibility ([Configuring a package's access control and visibility](https://docs.github.com/en/packages/learn-github-packages/configuring-a-packages-access-control-and-visibility)).
- A package linked to a repository "inherits the access permissions (but not the visibility) of the linked repository" (the same page), and `getnereus/nereus` is private until a first version (#9), so linking cannot make a package public.
- Public is irreversible: "Once you make a package public, you cannot make it private again." Only the owner's go makes a package public.

## The link to the repository

Every published image carries `org.opencontainers.image.source=https://github.com/getnereus/nereus` (the Makefile's `IMAGE_SOURCE_LABEL`), and each chart's `sources` in `Chart.yaml`, which Helm writes as the same OCI annotation. GHCR links the package to the repository, so it shows there and inherits the repository's access, which a publish with the repository's token (#1250) needs.

Stand-in: the click per new package, until GitHub exposes a package's visibility in its API or the repository is public.
