# 0045. The packages Reef: a Package, the Server that serves it and the Release that versions it, behind names Nereus owns

!!! note "In short"
    A `packages` Reef with three kinds, `Package`, `Server` and `Release`. A Server's URL is the contract and never changes; what backs it, and whether it is public or private, may. A version is published once, by digest, and never replaced; a bad one is yanked. Public packages are static files in a write-once Bucket that the Nereus instance serves itself; a public repository keeps the record of them and serves nobody. Private ones come second, on a host of their own, served by the scm Reef's Forgejo and read through the Nereus API. Status: Accepted (2027-01-01).

**Status:** Accepted (owner, 2027-01-01)

## Context

Nereus produces charts, images, the CLI's wheel, the Nereids' SDK and an install script. Each reaches a person by its own road, some of them named after the vendor that hosts it (`ghcr.io/getnereus/nereus/charts/...`), and the SDK is published nowhere. A name a person types into a script or a Dockerfile lasts longer than the choice of host behind it.

Today's `Package` belongs to the catalog Reef (ADR 0016, the catalog Reef: Workload and Package). It says where a thing is published, in one string that mixes the host, the path and sometimes the version. Nothing says who serves it, which files make a version, or whether a person with no account can read them.

Two facts limit the design:

- **The SDK comes before any Nereid.** The Nereids' images contain it, and a Nereid serves the index. So the images must be buildable from this repository alone, with no index of ours.
- **`pip` and `uv` choose between indexes by name.** With an extra index, `pip` may take a package of the same name from public PyPI. In the trial of #2766 (refine the packages reef), it preferred an unrelated `nereus` there to the CLI's own wheel.

## Decision

**A `packages` Reef, `packages.getnereus.dev/v1alpha1`, with three cluster-scoped kinds.** One writer per field (ADR 0005). The commands follow ADR 0013 (command conventions), and the deck will be `docs/specs/cli/reefs/packages.yaml`.

| Kind | Answers | `spec` (the person) | `status` (the Nereid only), beside the common contract |
|---|---|---|---|
| `Package` (default) | what is packaged? | `owner`, `type`, `server`, `name`, `audience`, `source` | |
| `Server` | where is it served? | `owner`, `type`, `url`, `access`, `backend`, `mandate` | |
| `Release` | which files make this version? | `owner`, `version`, `source`, `packages`, `publish` | `phase`; per Package its `url`, `digest` and `anonymous` |

```yaml
apiVersion: packages.getnereus.dev/v1alpha1
kind: Server
metadata: {name: pypi}
spec:
  owner: {kind: Project, id: core}
  type: pypi                           # helm | oci | pypi | http; immutable
  url: https://pypi.getnereus.dev      # immutable: the URL is the contract
  access: public                       # public | private; may change, the URL stays
  # mandate: <name>                    # which Nereid looks after it; absent, the Reef's default; immutable
  backend:
    type: static                       # static | proxy | registry | scm | external
    bucket: packages-pypi              # the storage Reef's write-once Bucket with the files
    record: https://github.com/getnereus/pypi   # the files and their digests, in public; serves nobody
---
apiVersion: packages.getnereus.dev/v1alpha1
kind: Package
metadata: {name: getnereus-nereid-sdk}
spec:
  owner: {kind: Project, id: core}
  type: pypi                           # its Server's type; immutable
  server: pypi                         # immutable
  name: getnereus-nereid-sdk           # its name there: no host, tag or digest
  audience: [people, programs]
  source: {repository: https://github.com/getnereus/nereus, ref: {branch: main}, path: lib/nereid}
```

```console
$ nereus packages list
NAME                   OWNER          TYPE   SERVER   LATEST   AGE
getnereus-nereid-sdk   Project/core   pypi   pypi     0.16.0   3d

$ nereus packages release create nereid-sdk-0-16-0 --version 0.16.0 --package getnereus-nereid-sdk
release nereid-sdk-0-16-0 created (candidate)

$ nereus packages release publish nereid-sdk-0-16-0
release nereid-sdk-0-16-0 published: 1 package, anonymous read verified
```

### The Server

- **The URL is the contract, the backend is not.** `url` and `type` are immutable. `access` may change, and `backend` may move from static files to a proxy, a registry or a server of ours, and nobody changes what they type. In the first version that holds between the backends of one Nereid (see The Nereid of the Reef).
- **Who may read is a field, and it may change** (owner, 2026-12-24): `access` is `public` or `private` for the whole Server, with every Package in it, and the URL stays the same either way: a private Server's host leads to the Nereus API (see Private packages). npm, Docker Hub and Google Artifact Registry allow the same switch. Making a Server public asks for a confirmation, since a copy already taken cannot be called back. Making one private is refused while its backend cannot ask for a credential: a read could otherwise go around the API. The server of the static files never asks, so the backend moves first. A publish verifies the result: a public file is found with no credential, a private one is refused.
- **`external` names a server Nereus does not run,** such as `https://pypi.org`, so a Package published there is described the same way.
- **Nereus's own instance has one public Server per type, each on its own host:** `charts` (helm), `pypi` (pypi), `get` (http) and, later, `oci` (oci). Its private packages go to other Servers, on their own hosts. This is a convention of that instance, not a rule of the schema. `npm` and `maven` come with a first package.

### The Nereid of the Reef

Decided by the owner on 2027-01-01, after a second opinion:

- **The packages Reef's Nereid looks after a Server,** and after `Package` and `Release` too, as every Nereid serves each kind of its Reef (#2065, a Nereid reconciles every kind of each reef it looks after). `spec.mandate`, optional and immutable, names which one, as on a `Registry`; absent, it is the Reef's default. A `backend.type` its Nereid does not serve makes the Server not Ready, with the reason: it never picks another Nereid.
- **It creates what a Server needs in other Reefs,** first the edge Reef's `Route`, as the `cloudnative-pg` Nereid creates objects of the release Reef. There the names are fixed at the install; here they come from the Server, so an admission policy limits the Nereid to Routes marked as its own that name an endpoint of this Reef.
- **A Route a person made is never touched.** When its hostname and endpoint are the Server's, the Server is Ready and its status says the Route is not its own.
- **A public Server needs the right to create a Route too.** The Nereid writes the Route without going through the Nereus API, so the API checks that right of the person who creates a public Server, or makes one public.
- **A Server that still has Packages is not deleted:** the command refuses and names them. With none left it asks for a confirmation, since the host stops answering.
- **The limit of the first version:** since the Mandate is fixed, a backend that only another Nereid serves means deleting the Server, its Packages first, and creating them again, with the host down in between. Moving between backends of the same Nereid changes nothing for who installs. A move with no stop gets its own design when a second Nereid exists.

The kinds come in two steps: first with their status alone and the Route made by hand left as it is, then with the Nereid making the Route, once a Route says how its host is cached (#4931), so that no host becomes public with no cache.

### The public hosts

Decided by the owner on 2026-12-24:

- **The instance serves them,** no longer GitHub Pages, through Routes of the edge Reef, one per host: `pypi`, `charts` and `get`.
- **The files live in Nereus's own storage from the first step:** a write-once Bucket (Object Lock) of the storage Reef (ADR 0043, data reefs), whose `versity` Nereid is installed on the instance first.
- **The lock is `governance`, one year.** It never changes once the Bucket is created. The writer cannot shorten it, and only the gateway's root credential can remove a version sooner; with `compliance` nobody could, not even for a secret or a person's data. It keeps each version's bytes for that time and no longer: after it the writer's key can delete them, and at any time it can write a new version under the same name. So what is served is held by the record's digest, and the lock is the second copy's guard.
- **A second command fills the Bucket from the record,** run where the instance runs, since the store answers only inside the cluster and a publish runs on a workstation. The publish pushes the record; the same command is the restore.
- **People always download from the platform's own address,** such as `pypi.getnereus.dev`, whatever holds the files. Moving them to another backend is another Bucket, filled from the record, and changes nothing for who installs.
- **AWS S3 and Azure storage come later,** as other backends of the storage Reef. A Bucket's contract today is S3 alone: `engine` takes only `s3`, and its address and Secret are S3's. AWS S3 fits it with a Nereid of its own. Azure Blob does not speak S3, so it needs a decision on that contract first.
- **The Bucket is never the only copy.** One public repository per host, `getnereus/pypi` the first, stays as the record of the files and their digests. It serves nobody.
- **Public PyPI does not wait for our host:** the command that uploads there, the work of #4034 (the SDK on public PyPI too), reads a clone of the record and checks the file against the release tag.
- **A cache at Cloudflare in front,** long for the files and short for the indexes, and a tunnel only for the packages, so that anonymous reads can be stopped, and later limited, without touching `api` and `auth`. Today both tunnels end at the same entrance on the same machine: the cache and the file server's limits are what holds an abuse back, not the tunnel (see below). The zone is on the Free plan, and its rule follows the times the file server sends (question 8).
- **Container images come last** and stay at ghcr.io meanwhile. `oci.getnereus.dev` needs ADR 0021 (the registry Reef) changed, in a decision of its own.

Proposed, not yet decided:

- **A small Nereid of the packages Reef** publishes the endpoints `packages/pypi`, `packages/charts` and `packages/get`. Its controller talks to the Kubernetes API and reads the record. Its file server, a pod apart, answers people: a namespace of its own, no ServiceAccount token, egress to the Bucket only, `GET` and `HEAD` only, and limits.
- **The record says what is served.** The controller hands the file server the record's paths and digests, and nothing else is answered. A file is served only while its bytes match its digest; one that is missing or differs is named in the Nereid's status, and the others stay served.
- **A publish takes nothing down.** The controller keeps the last list it proved until the Bucket holds the new index and every file it names, and while the record cannot be read. A file taken off the record stops being answered at once. The endpoint is withdrawn only when no index can be proved. After an empty Bucket is filled, every file matching is the proof of the restore.
- **A file published by mistake is answered in this order:** replace the secret, since copies may have been taken; take the file off the record's list, so the host stops answering it; purge the cache; delete it from public PyPI; then remove the bytes from the Bucket and from the record's history. No command does any of it today.
- **One key reads, another writes.** Today a Bucket has one key, its writer's: a read-only one is missing from the storage Reef's contract and from `versity`, and comes first.
- **A Route names the endpoint,** `packages/pypi`, never the instance's entrance alone. A test asks the host for the paths of the API, the login and the portal, and gets 404.
- **The packages' tunnel is an edge Mandate of its own.** Every tunnel ends at the instance's one entrance today; sending this one straight to the file server takes the packages off the shared entrance, and needs a change in the `cloudflare` Nereid. The machine and the storage gateway stay shared.

### The Package

- **A Package has one Server and its type,** checked by the CLI and the Nereid, since a CRD's own rules cannot read another object.
- **The same thing served in two places is two Packages.** A chart served from `index.yaml` and as an OCI artifact is two. So is the SDK, on `pypi.getnereus.dev` and on public PyPI (an `external` Server), with the same file and the same digest in both.
- **`Package` moves here from the catalog Reef,** which keeps `Workload`. The catalog's `registry` becomes `type`, and the parts of its `name` go to the Server's `url`, the Package's `name` and the Release's `status`.

### The Release

- **A Release starts as a candidate,** with each file's digest recorded. An Environment tests that digest, and publishing is the promotion of the same bytes, never a new build. `spec.publish` goes from `false` to `true` only.
- **A published version is never replaced.** The same bytes change nothing, other bytes are refused, and a mistake is corrected by a new version.
- **`digest` is what the Server's protocol addresses:** the file's sha256 for `helm`, `pypi` and `http`, the manifest's digest for `oci`.
- **A public Release is published only after a read with no credential returned that digest.** A read with no answer is `Unreachable`, never `NotFound`.
- **"Release" means the artifacts of a version.** Today's release Reef, in Helm's sense, becomes `application` (#2768, rename the release reef to application) before this Reef ships in a profile. `nereus release` stays the folder's verb (ADR 0034, folder-aware verbs), and its platform step will write a `Release` of this Reef.
- **A bad version is yanked, never deleted** (owner, 2026-12-24), where the protocol can (PEP 592): who pinned it still installs it, and a new install passes it by.

### Python packages

- **The public index is static:** PEP 503 pages, a `#sha256=` on every link, relative links, and tagged versions only.
- **The names:** the SDK is `getnereus-nereid-sdk`, its module still `nereid`; the CLI is `getnereus-cli`, its commands still `nereus` and `nrs`. The SDK is renamed before its first publish and published before the CLI.
- **The SDK is also on public PyPI, under the same name.** This holds the name against dependency confusion: whichever of the two an installer picks, it finds Nereus's package.
- **The SDK's documented command names one index:** `--index-url` with `--no-deps`, and the dependencies, which are on PyPI, in a second step.

### Private packages, after the public ones

- **A private package needs a Server that authenticates.** The file server of the public hosts never asks who reads. `pip` and `uv` send HTTP Basic, with a token as the password.
- **A private read goes through the Nereus API** (owner, 2026-12-24), the one door of ADR 0018 (the Nereus API is the one door, and the Kubernetes API stays behind it): the person's credential is a Nereus token, one rule says who may read, and the package server behind sees only a service identity. A public read never passes there. The cost: every private download needs the API up, and the right to read needs its own design, since today's `/v2` is for administrators only.
- **One Forgejo** (owner, 2026-12-24): the scm Reef's instance, which a Nereid already runs for that Reef (ADR 0024), serves the private packages through its package registry, which speaks PyPI. There is no second one to run. A reader never talks to it, since the API is in front; what reads there is a service identity limited to packages, with no right on the Mirrors. The security design comes before it serves any.
- **A host of their own** (owner, 2026-12-24): Nereus's private packages are never on `pypi.getnereus.dev`. `access` is the whole Server's: public and private Packages never share a Server, so an anonymous index never shows a private name.

### Before the Reef exists

**The first publishes are scripts, with no CRD of this Reef:** `scripts/registry/sdk-publish` (#4017, nereid-sdk installs from pypi.getnereus.dev) and the charts' step (#2767, the charts served at charts.getnereus.dev). Each is a dry run by default, refuses to replace a version, and writes the record; the Bucket is filled from the record by a second command. The kinds come later and describe what is published. A fresh installation never needs a package from itself.

## What the alternatives cost

| Alternative | What it costs |
|---|---|
| Keep `Package` in the catalog Reef and add fields | No new Reef and no migration. But the catalog, which describes software, would also own hosts, digests and publishing. |
| Only the vendors' addresses (ghcr.io, `github.io`, PyPI) | Nothing to run. But a change of host breaks every script and Dockerfile that names the old one. |
| Public PyPI alone for Python | The best-known road, and `pip install` needs no option. But the host is not ours, nothing there is private, and Nereus does not use its own capability. |
| GitHub Pages for the public hosts, the plan until 2026-12-24 | Nothing to run, and it answers while the instance is down. But Nereus would not use its own storage and edge Reefs. |
| A plain volume first, the Bucket later | Fewer pieces before the first install. But nothing would hold a version in place, and the files would move once. |
| Forgejo for the public packages too | One server for public and private. But one that takes uploads and logins would face anonymous readers. |
| All types on one host | One DNS record and one certificate. But one backend would answer every protocol, and moving one type would move all. |
| A plain redirect to ghcr.io for `oci` | The cheapest front. In the trial, Helm failed with every redirect, and Docker with every one that rewrites the path; only a proxy that handles tokens worked with crane, Helm and Docker. |

## Security

- **A01, broken access control:** a private read goes through the Nereus API and is refused with no credential or no right, the backend refuses a read that goes around the API, and a test proves both. A private package's name does not appear in a public index. Making a Server public asks for a confirmation.
- **A05, security misconfiguration:** the public hosts' file server only reads, holds no Kubernetes credential, and a test proves that its host answers nothing else of the instance.
- **A08, software and data integrity failures:** every file is addressed by digest, the served bytes are compared with the record's, a version is never replaced, and publishing moves the tested bytes. Signatures and SBOMs are #1355 (published images and charts are signed and carry an SBOM).
- **A10, server-side request forgery:** the Nereid reads URLs a person wrote, so it follows the SDK's address rules (`nereid.addresses`): https and global addresses only.
- **Personal data:** a commit to the record carries the project's identity, and a package's metadata names no person.

## Prior art

- **Python's simple repository API** ([PyPA specification](https://packaging.python.org/en/latest/specifications/simple-repository-api/), from PEP 503): the static index, the normalized names, and "Each file URL SHOULD include a hash".
- **`pip`** ([pip install](https://pip.pypa.io/en/stable/cli/pip_install/)): `--extra-index-url` for private packages "is unsafe", "a class of security issue known as dependency confusion". The reason for one index per command and for holding the name on PyPI.
- **`uv`** ([Package indexes](https://docs.astral.sh/uv/concepts/indexes/)): "By default, uv will stop at the first index on which a given package is available", for the same reason.
- **PyPI's yanking** ([documentation](https://docs.pypi.org/project-management/yanking/)): "a non-destructive alternative to deletion", the model for withdrawing a version without replacing it.
- **Forgejo's package registry** ([packages](https://forgejo.org/docs/latest/user/packages/), [PyPI](https://forgejo.org/docs/latest/user/packages/pypi/)): who reads a package follows its owner's visibility. A version that exists is refused, but it can be deleted and published again.

## Consequences

- A host can change its backend with no change for the people who install from it, and with no stop while the same Nereid serves both. In exchange, Nereus must keep each name alive: a lost domain or DNS record breaks every install.
- **When the instance is down, installs from its hosts fail,** unless the cache holds both the index and the file. `versity` runs one replica, so its restart counts too.
- **The instance itself is installed and restored from this repository, the vendors' registries, ghcr.io and a clone of the records,** never from a host it serves. The install script, the CLI and the charts must each keep such a second road, and a test of that path must name none of the three hosts.
- Each static host is one more public repository, Bucket and Route to look after.
- A wrong publish is not undone: a yank only keeps new installs away, where the protocol has one, and Object Lock keeps the bytes for its year. The dry run and the candidate exist for that.
- A private download depends on the Nereus API being up, and private packages are one more host to keep.
- Making a Server private does not call back the copies taken while it was public.
- The SDK on two indexes is two publishes of the same file, and the second can fail alone.
- The catalog Reef loses `Package` and `PackageType`: a deletion, not a conversion, since the kept cluster held no object of either when it was checked (2026-12-05). ADRs 0015, 0016, 0034 and 0037 change with it.
- For a short time the tree holds two kinds named `Package`, in two groups. No shipped profile installs the new one before the old one leaves.
- Forgejo alone does not guarantee that a version is never replaced, so the Nereid has to compare the served digest with the Release's.

## Questions settled

The numbers are the ones other pages cite. The owner settled 1 to 7 on 2027-01-01; a review by an agent on the Fable model still comes when each is implemented.

1. **Which Nereid serves a Server?** The packages Reef's own, named by `spec.mandate` (see The Nereid of the Reef).
2. **`PackageType`** is dropped. Its one rule becomes "a Package's type is its Server's type", and nothing reads the name.
3. **Telling a chart from an image on an `oci` Server:** `spec.content` (`image`, `chart`, `files`), required for `oci` only, immutable. #954 (a Delivery honours the Workload's chart) needs it.
4. **Where Nereus's own Servers and Packages are written:** a root `packages/`, created with the first script that reads it.
5. **Where a Release is recorded before its kind exists:** `releases/<version>.yaml` on the `get` Server and, until it exists, beside the files in their host's record. A host with several packages needs the package's name in the path too. No file in git holds a version.
6. **A Server backed by the registry Reef's `Registry`:** `backend: {type: registry, registry: <name>}`. The Registry stays private (ADR 0021), so such a Server is not public by itself.
7. **The backend type of the scm Reef's Forgejo:** a fifth type, `backend: {type: scm, mandate: <name>}`, named after the Reef and not the product, so another source host with a package registry fits it too.
8. **The cache's times.** The [shortest edge time](https://developers.cloudflare.com/cache/how-to/edge-browser-cache-ttl/) of a [cache rule](https://developers.cloudflare.com/cache/how-to/cache-rules/) depends on the zone's plan (two hours on the free one). *Recommended:* a year for the files and five minutes for the indexes, or a purge at each publish and yank when the plan does not go that low. *Done (2027-01-01, #4122):* the zone is on the Free plan, whose two hours are the shortest time a rule can set by itself. The rule sets none: it follows the file server's `Cache-Control`, a year for the files and five minutes for the indexes, so no purge is needed at a publish. A file taken off the record still needs one, since the edge keeps it for a year.

*Origin: the owner's decisions of 2026-12-05 in #2766 and of 2026-12-24 in the journey #4015 (Nereus serves its own packages), which put the SDK first and moved the public hosts to the instance's own storage. Earlier discussions: raw data in Drive `#pontos/raw/2026-11-21/2249-voice-artifact-distribution-stable-urls.md` and `#pontos/raw/2026-11-24/2104-voice-idea-nereus-package-serving-urls.md`; the days of the decisions are in `#pontos/raw/2026-12-05/` and `#pontos/raw/2026-12-24/`. Rewritten 2026-12-24 from the draft that served the public hosts from GitHub Pages; raw data in the same folder.*
