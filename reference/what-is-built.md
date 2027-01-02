# What is built

What runs on `main` today, area by area, each with a status chip and where it is decided. [built]

Planned work and ideas are on the [roadmap](../project/roadmap.md); each Reef's commands are in [the Reef pages](reefs/secrets.md).

A chip says how far a feature is: `built` is code on `main`, `planned` has an issue that builds it, `idea` is still being refined.

## The CLI and the model

| Feature | What it gives | Status |
|---|---|---|
| `nereus init` | Prepares a cluster and installs nothing else; settings kept in a file. [ADR 0003](../adr/0003-init-and-nereids-at-runtime.md) | [built] |
| Time limit for `init` | A time SLO for `nereus init`, checked in CI. [spec 0004](../specs/0004-init-time-slo.md) | [built] |
| Installation identity | One `Installation` object per cluster, written by the first `init`. [spec 0006](../specs/0006-installation-identity.md) | [built] |
| Reefs at runtime | `nereus reef create | apply | list | delete`. [ADR 0010](../adr/0010-reefs-at-runtime.md) | [built] |
| Nereids at runtime | `nereus nereid apply` reads the image's labels from the registry. [ADR 0003](../adr/0003-init-and-nereids-at-runtime.md) | [built] |
| Required Reefs | A Nereid is refused when a Reef it requires is missing. [spec 0003](../specs/0003-nereid-conformance.md) | [built] |
| Commands from a Nereid | A Reef's command group is built from data in the Nereid's status. [ADR 0004](../adr/0004-reefs-extend-the-cli.md) | [built] |
| The CLI design commands | `reef`, `nereid`, `mandate` and the conventions. [ADR 0013](../adr/0013-command-conventions.md) | [built] |
| One writer per field | The CLI writes `spec`, a Nereid writes only `status`. [ADR 0005](../adr/0005-one-writer-per-field.md) | [built] |
| Profiles | `core` and `internal-developer-platform`; `nereus init --profile`, and `--values` for what an installation changes in it. [ADR 0014](../adr/0014-profiles.md) | [built] |
| `nereus doctor` | Whether an instance is healthy, from `GET /v1/doctor`, and whether this machine reaches it; `--fix` repairs what is safe here. [#799](https://github.com/getnereus/nereus/issues/799), [#2354](https://github.com/getnereus/nereus/issues/2354) | [built] |
| Swap checked in CI | Swapping a Nereid changes no command. [#124](https://github.com/getnereus/nereus/issues/124) | [built] |
| Untrusted Nereid output | What a Nereid publishes is untrusted input, with a test. [#134](https://github.com/getnereus/nereus/issues/134) | [built] |
| Nereid recovery | A Nereid that stops is reported and recovers by itself. [#133](https://github.com/getnereus/nereus/issues/133) | [built] |

## The Nereus API and MCP

| Feature | What it gives | Status |
|---|---|---|
| Nereus API | `core` in the cluster; `nereus whoami` calls `GET /v1/me`. [#607](https://github.com/getnereus/nereus/issues/607) | [built] |
| MCP tools from Reefs | A Reef declares tools; the API serves them at `/mcp`, and cuts an answer past 256 KiB, a list of what uses an object included. [ADR 0029](../adr/0029-mcp-tools.md) | [built] |
| Chosen MCP tools | `nereus mcp tool enable | disable` in the `Installation`. [#1809](https://github.com/getnereus/nereus/issues/1809) | [built] |
| `/mcp` in Claude Code | `nereus mcp client add claude-code`. [#1880](https://github.com/getnereus/nereus/issues/1880) | [built] |
| `nereus-mcp` retired | The instance's entrance serves `/mcp`. [#1810](https://github.com/getnereus/nereus/issues/1810) | [built] |

## Cloud and identity

| Feature | What it gives | Status |
|---|---|---|
| Reef kinds shipped by a Reef | The `cloud` Reef ships its kind `Cloud` and its Mandate. [spec 0005](../specs/0005-cloud-reef.md) | [built] |
| Cloud plans | A Nereid's plan is checked, approved and run with the person's login. [#307](https://github.com/getnereus/nereus/issues/307) | [built] |
| Requester tags | Every cloud resource says which installation created it and why. [#155](https://github.com/getnereus/nereus/issues/155) | [built] |
| Undercloud | `nereus init --target <name>` brings up the k3d undercloud. [#263](https://github.com/getnereus/nereus/issues/263) | [built] |
| Cloud grants | A Nereid that requires `cloud` is granted access by the person. [#310](https://github.com/getnereus/nereus/issues/310) | [built] |

## Reefs

| Feature | What it gives | Status |
|---|---|---|
| secrets | Vault and Secret, encrypted on the client. [#530](https://github.com/getnereus/nereus/issues/530) | [built] |
| release | Repository, Source, Target and Release. [ADR 0010](../adr/0010-reefs-at-runtime.md) | [built] |
| environment | An Environment per agent, with an expiry; the kept cluster `nereus`. [ADR 0026](../adr/0026-environment-reef.md) | [built] |
| catalog | `Workload`, `Package`, `WorkloadType` and `PackageType`. [ADR 0016](../adr/0016-catalog-reef.md) | [built] |
| database | A PostgreSQL per Database. [ADR 0017](../adr/0017-resource-reefs.md) | [built] |
| storage | An S3 Bucket and its binding Secret: a SeaweedFS bucket with a key of its own (the opt-in `seaweedfs` Nereid), a Versity Gateway bucket, write-once with S3 Object Lock when the Bucket asks (the opt-in `versity` Nereid, placed by the capability `storage.<domain>/object-lock`), or the reference Nereid's placeholder; with `--read-key`, a second key that only reads ([#4120](https://github.com/getnereus/nereus/issues/4120) (a Bucket has a second key that only reads)). [#3600](https://github.com/getnereus/nereus/issues/3600), [#3601](https://github.com/getnereus/nereus/issues/3601) | [built] |
| packages | The files of a public package host, each proved by its sha256 against the host's public record before it is served, with the opt-in `eupompe` Nereid ([#4890](https://github.com/getnereus/nereus/issues/4890) (the packages Reef's Nereid)). Its kinds `Server`, `Package` and `Release` say where a package is served and which version is published, read with no credential before it is said ([#4933](https://github.com/getnereus/nereus/issues/4933) (the packages Reef has its three kinds)); no file is pushed, no Route made and no version yanked by them yet. [ADR 0045](../adr/0045-packages-reef.md) | [built] |
| data | A `Product` per ODCS v3.2.0 contract, checked by the Nereus API (the official JSON Schema, an owner Team, a classification on every column, no servers block), and an `Access` to read one, held by a Gate until an approver of the owner Team grants it, with the reference Nereid only; its credential comes from the Nereid of the product's tables. `nereus data product describe` prints its fields in one compact answer, each column with its type, description and allowed values, the same through the API and the MCP tool `data_product_describe`, with no row and so with no `Access`. `nereus data send` sends its records through the Nereus API, which checks each against the contract and names a refused one by its line. `nereus data query` runs the fixed queries of `nereus-checks` for whoever holds a granted `Access` of their own, and for nobody else; `nereus data read` gives the rows of a product's table, a page of at most 100 at a time, by the same rule. `nereus data event` sends and lists what its runs do now, on a Topic of the messaging Reef, and the query `running` adds them up; the portal's Checks screen shows them live, and the runs already recorded in its History tab. [ADR 0043](../adr/0043-data-reefs.md) | [built] |
| tables | A `Table` per table of a data `Product`: its columns the contract's, its database the Mandate's, its rows only what `nereus data send` brings; one that holds rows is deleted only with its name given again. In a PostgreSQL `Database` with the opt-in `panope` Nereid, which also gives each `Granted` `Access` a role that only reads, and ends it with its open sessions; the reference Nereid makes no table. [ADR 0043](../adr/0043-data-reefs.md) | [built] |
| messaging | Topics and queues on NATS. [ADR 0019](../adr/0019-messaging-reef.md) | [built] |
| registry | Registry, Repository, publish and purge, with the `zot` Nereid. [ADR 0021](../adr/0021-registry-reef.md) | [built] |
| build | Builds of a Workload's source and Triggers on new commits. [spec 0009](../specs/0009-build-security.md) | [built] |
| scm | A GitHub App Mandate, a Forgejo `Mirror` and a one-hour `Token`. [ADR 0024](../adr/0024-scm-reef.md) | [built] |
| metrics | The `victoriametrics` Nereid. [#742](https://github.com/getnereus/nereus/issues/742) | [built] |
| board | `nereus board journey list`, `journey get`, `journey apply` (the order of the journeys, [#4438](https://github.com/getnereus/nereus/issues/4438)) and `item list`, through the Nereus API and MCP, and the portal's Journeys screen on a phone ([#4430](https://github.com/getnereus/nereus/issues/4430)), with one journey's five cards ([#4431](https://github.com/getnereus/nereus/issues/4431)), on a computer both side by side ([#4432](https://github.com/getnereus/nereus/issues/4432)), and the order changed there too ([#4439](https://github.com/getnereus/nereus/issues/4439)), over the invented journeys of the reference Nereid, or GitHub's through `github-issues` ([#4433](https://github.com/getnereus/nereus/issues/4433)), tried against a stand-in of GitHub only, on a cluster too (`make test-contract`). A change of the order is audited and announced as an event, and `scripts/board/priority` says which order an agent read ([#4440](https://github.com/getnereus/nereus/issues/4440)). [spec 0020](../specs/0020-board.md) | [built] |
| ideas | The `doris` Nereid and Tide, its portal tab. [#1106](https://github.com/getnereus/nereus/issues/1106) | [built] |
| portal | A PWA that says who you are. [spec 0008](../specs/0008-portal-first-slice.md) | [built] |
| usage | A coding agent's quota window and its forecast. [#1590](https://github.com/getnereus/nereus/issues/1590) | [built] |
| installation | `Installation` and `Profile`, with the `thetis` Nereid; up with core. [#1063](https://github.com/getnereus/nereus/issues/1063) | [built] |
| teams | `Team` and `Member` on the tenancy tree. [#1646](https://github.com/getnereus/nereus/issues/1646) | [built] |
| presentations | A deck kept by the platform and a Session to follow. [ADR 0028](../adr/0028-presentations-reef.md) | [built] |
| authorization | `Role` and `Binding`, asked before every read and write. [ADR 0027](../adr/0027-teams-roles-and-users.md) | [built] |
| authentication | The `pronoe` Nereid: a Machine's signed assertion exchanged for a token of ten minutes: the Nereus API delegates `POST /v1/machines/<name>/token` to it and verifies its tokens by its JWKS, with no signing key of its own; in the profile internal-developer-platform. [#2395](https://github.com/getnereus/nereus/issues/2395) | [built] |

## Building Nereids and the platform

| Feature | What it gives | Status |
|---|---|---|
| `nereid-sdk` | The Nereids' shared library, the package `getnereus-nereid-sdk`, used by five Nereids. [#754](https://github.com/getnereus/nereus/issues/754) | [built] |
| Nereid template | `scripts/nereid/new --reef <reef> --tool <tool>`. [#752](https://github.com/getnereus/nereus/issues/752) | [built] |
| Reference Nereids | `reference-build`, `reference-delivery`, `reference-registry`. [#1502](https://github.com/getnereus/nereus/issues/1502) | [built] |
| Checks on every pull request | Tests, deck tests, strict docs build, `shellcheck`. [#49](https://github.com/getnereus/nereus/issues/49) | [built] |
| Deploy `main` to live | `scripts/deploy/live`, and the line of `main`. [#162](https://github.com/getnereus/nereus/issues/162) | [built] |
