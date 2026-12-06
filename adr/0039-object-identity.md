# 0039. Object identity: a random id is the object's name in the cluster, a NAME unique under its parent lives in the platform, with rename

!!! note "In short"
    Every object a tenant creates gets a random id, `<prefix>-<10 base32>`, generated once and never changed: it is the object's `metadata.name` and the base of every internal name a Nereid derives. The NAME a person types lives in `spec.name`, is unique under the object's direct parent, may be renamed, and is guarded by a claim object created before the object. Files and commands refer by the path of NAMEs, stored objects by id. Status: Accepted (2026-12-05).

**Status:** Accepted (2026-12-05)

## Context

Two Organizations of one Nereus instance that each create a Project `web` collide today: the second gets 409 `AlreadyExists`. Every write takes `metadata.name` from the name the person typed (`api/tenancy_routes.py` into `cli/src/nereus/tenancy_service.py`, and the same in the other reefs' routes and services), and almost every kind is cluster-scoped, so a name is unique across the whole instance. ADR 0015 (tenancy) says Nereus is born multi-tenant; in a SaaS instance tenants must be free to reuse names, and no ADR or test covers the same name in two Organizations. Journey #2555 (every object has an id) asks for it; this ADR is its step 0, #2556.

Facts read in the code (2026-12-05, `main` at `6b20d2b8`) that shape the decision:

- **Names are also references:** tenancy `spec.parent {kind, name}`, `owner {kind, name}` in teams, bindings, gates, roles, catalog, registries, repositories, builds and triggers, the Mandate's `match owner=<kind>/<name>` (`cli/src/nereus/mandate_match.py`), OpenFGA nodes `node:<kind>/<name>` (`controllers/openfga/tuples.py`), the namespace owner labels `owner-kind` and `owner-name` (`cli/src/nereus/cluster.py`), audit subjects (`api/audit_events.py`), the path output (`cli/src/nereus/names.py`) and the tenancy admission policy (`reefs/tenancy/admission.yaml`).
- **The create is not atomic:** the services read, refuse when the object exists, then create in a second call; a race between them answers 409 `Refused` instead of `AlreadyExists` (`cli/src/nereus/cluster.py`, `_refused`).
- **Nereids derive what they create from `metadata.name`:** the nats stream `topic-<name>` and Secret `<name>-topic`, cloudnative-pg `db-<name>`, the vcluster namespace `env-<nereid>-<env>` (the longest, checked against 63 characters), the zot namespace and PVC `registry-<name>`, buildkit's Jobs and Secrets, the kubernetes delivery's Target and namespace. A rename that moved them would lose data: the stream's messages, the database, the pushed images.
- **Three derived names are read or typed by people:** the Delivery's hostname `<workload>.<environment>.<host>` (`controllers/kubernetes/delivery.py`), the image repository `<registry>/<workload>:<build>` (`controllers/buildkit/builds.py`), and the NATS subject `topics.<name>`, which the apps read from their binding Secret and which some platform code writes by hand (`queues.audit`, the event emitter's `topics.events-<reef>`).
- **Not affected:** the Keycloak username comes from the person's e-mail, not from a CR name, and already survives a rename (`controllers/keycloak/keycloak.py`); Nereus creates no Namespace, it only records its owner (`cli/src/nereus/namespace_service.py`), and uses no tenant operator such as Capsule.
- **Precedents in the repository:** the Installation has a Kubernetes name, `spec.id` (UUIDv4, immutable) and `spec.alias` (#154, #251); a Machine binds its User by `spec.userUid`; a usage window's `metadata.name` is a hash and the person's name is kept in `spec.window`; `authorization.object_node` binds `<name>.<uid>` so a deleted and re-created object inherits nothing.

## Decision

**An object has an ID and a NAME, and nothing else** (owner, 2026-12-02): no alias.

- **The id** is random, generated once by the platform at create, never changed, independent of the NAME. It is the object's `metadata.name`, so Kubernetes, the Nereids and every stored reference use it.
- **The NAME** is what a person types and reads. It lives in `spec.name`, with the labels `getnereus.dev/name` and `getnereus.dev/parent` for selection, is unique under the object's direct parent, and may be renamed.

```yaml
apiVersion: messaging.getnereus.dev/v1alpha1
kind: Topic
metadata:
  name: tpc-7k3m9q2x4p                 # the id
  labels:
    getnereus.dev/name: events
    getnereus.dev/parent: prj-c4h8w1z6tn
spec:
  name: events                         # the NAME
  owner: {kind: Project, id: prj-c4h8w1z6tn}
```

### The id's grammar

**`<prefix>-<suffix>`: a prefix of three lowercase letters, a dash, and ten characters of lowercase Crockford base32** (`0-9` and `a-z` without `i`, `l`, `o`, `u`), 14 characters in all, about 50 random bits (owner, 2026-12-05): `tpc-7k3m9q2x4p`, `prj-c4h8w1z6tn`.

- **The prefix is declared by the kind's CRD** with the annotation `core.getnereus.dev/id-prefix: "tpc"`, and falls back to the first three letters of the kind in lowercase. Tenancy kinds come from each instance (ADR 0015), so the prefix cannot be a fixed table; two kinds of one Reef with the same fallback must declare one.
- **A NAME may never have the id's form** (`^[a-z]{3}-[0-9a-hjkmnp-tv-z]{10}$`), so an argument is an id or a NAME, never both, and no NAME shadows an id.
- **Length:** the longest derived name, the vcluster namespace `env-<nereid>-<id>`, reaches 33 of the 63 characters a Kubernetes name allows.
- **A collision of ids** is answered by Kubernetes with 409 on the object's create; the service draws a new id and tries again, a few times.

### The claim: one NAME under one parent, atomically

**Before the object, the shared service creates a `NameClaim`**, a cluster-scoped kind of `core.getnereus.dev/v1alpha1` whose `metadata.name` is a hash of (the parent's id, the kind's group and kind, the NAME). Kubernetes refuses a second object with that name, so the uniqueness holds under concurrent writes with no lock:

```yaml
apiVersion: core.getnereus.dev/v1alpha1
kind: NameClaim
metadata:
  name: nc-5q8w2k7m3x9p4t6r1z0v8n2c4h     # base32 of sha256(parent id, group/kind, NAME), cut
spec:
  parent: prj-c4h8w1z6tn
  kind: messaging.getnereus.dev/Topic
  name: events
  object: {namespace: nereus, name: tpc-7k3m9q2x4p, uid: 7d1c…}
```

- **Create:** generate the id; create the claim pointing to it (409: the NAME is taken, and the refusal names the existing object's path and id, ADR 0012); create the object; write its `uid` into the claim.
- **Garbage collection:** for a cluster-scoped kind the claim carries an `ownerReference` to the object, so deleting the object deletes the claim. Kubernetes lets a cluster-scoped dependent name only cluster-scoped owners, so for a namespaced kind (the Topic) a reconcile of the core deletes claims whose object is gone, and claims left without a `uid` past a grace period (a create that stopped between its two writes).
- **Where it lives:** in the shared `cli/src/nereus/<reef>_service.py`, which the API calls and the CLI calls directly on a kubeconfig, so both write through it.
- **A write that skips the claim fails closed at resolution:** an object found without its claim, or two objects with one NAME under one parent (a `kubectl apply` by hand), answer an error naming both ids, never one of them.
- **The parent:** the tenancy parent for tenancy kinds, the `owner` for the others, and the instance for roots (an Organization). Tenancy nodes share one claim space under a parent, whatever their kind, so a path of NAMEs through the tree is never ambiguous.

### Rename

**A rename changes the NAME only** (owner, 2026-12-02): the object, its id and everything a Nereid derived from it stay. The service creates the new claim (409: the new NAME is taken), patches `spec.name` and the label, then deletes the old claim. A rename that stops halfway leaves two claims on one object; the reconcile drops the one that no longer matches `spec.name`.

```text
# Rename a Topic: the id and the stream stay
$ nereus messaging topic rename events audit-events --owner project/acme/nereus/web
✓ messaging/topics/audit-events renamed (id tpc-7k3m9q2x4p)
```

### Paths of NAMEs, and resolution

**A path is the NAMEs from the root to the object, separated by `/`:** `acme/nereus/web` is the Project `web` under the Project `nereus` under the Organization `acme`. Commands and files use paths; stored objects use ids.

- **A command takes a path or an id wherever it took a name.** The kind comes from the command (`nereus messaging topic get`) or from the prefix of a flag (`--owner project/acme/nereus/web`). An id needs no scope.
- **A short NAME resolves only when it is not ambiguous for the caller:** the scope comes from the path, a flag, or the context's default Organization and Project (#1942).
- **Resolution sees only what the caller may see:** a NAME is looked up among the objects the caller may read; an ambiguity lists only those candidates, and an object the caller may not see answers as one that does not exist, so no refusal reveals another tenant's names.

```text
# Create a Topic: the NAME is the person's, the id is generated
$ nereus messaging topic create events --owner project/acme/nereus/web
✓ messaging/topics/events created (id tpc-7k3m9q2x4p, owner project/acme/nereus/web)

# The same NAME under another owner does not collide
$ nereus messaging topic create events --owner project/acme/infra/web
✓ messaging/topics/events created (id tpc-q2x4p7k3m9, owner project/acme/infra/web)

# The same NAME under the same owner is refused, naming the existing id
$ nereus messaging topic create events --owner project/acme/nereus/web
✗ messaging/topics/events already exists under project/acme/nereus/web (id tpc-7k3m9q2x4p). To change it, run:
  # write it as a file, then apply the file
  nereus messaging topic get tpc-7k3m9q2x4p --output yaml > events.yaml
  nereus messaging apply --from-file events.yaml

# List: the NAME first, the id one column away
$ nereus messaging topic list --owner project/acme/nereus/web
NAME     ID              OWNER
events   tpc-7k3m9q2x4p  project/acme/nereus/web

# Get by path or by id
$ nereus messaging topic get acme/nereus/web/events

$ nereus messaging topic get tpc-7k3m9q2x4p
```

### `apply` of a file

**A file's `metadata.name` is the NAME, and its references are paths:** the server resolves (parent, kind, NAME) to the existing id through the claim, whose name it computes, and updates that object, or creates it with a new id. A file never carries an id, so the same file serves the kept cluster and a `pr-<n>` vcluster, where the same NAMEs have other ids; `get --output yaml` writes the file back with NAMEs and paths.

```yaml
# topics/events.yaml: applied twice, one object, one id
apiVersion: messaging.getnereus.dev/v1alpha1
kind: Topic
metadata:
  name: events
spec:
  owner: project/acme/nereus/web
```

### Routes, refusals and audit

- **Routes take the id:** `GET`, `PUT`, `PATCH` and `DELETE /v1/<reef>/<plural>/{id}`. `POST /v1/<reef>/<plural>` creates with the NAME and the owner in the body, and the server generates the id. A path is looked up on the list route, `GET /v1/<reef>/<plural>?path=acme/nereus/web/events`, so its slashes never compete with `/{id}`; `apply` sends `PUT /v1/<reef>/<plural>?path=...`. A rename is `PATCH /{id}` with the new NAME.
- **Output lines and refusals name the object by its path and its id:** `messaging/topics/events (id tpc-7k3m9q2x4p)`, ADR 0013's full path with the id in the parenthesis.
- **Audit records the id as the subject**, stable across a rename, with the NAME and the path at the time of the event in its data (ADR 0035).

### Names a Nereid creates

**Internal names come from the id:** the nats streams, Secrets, users and accounts; cloudnative-pg's clusters; the vcluster namespace and release; zot's namespace, Service and PVC; buildkit's Jobs and Secrets; the kubernetes delivery's Target and namespace; the event emitter's per-object subject. A Nereid that derives them from `metadata.name` today keeps its code and gets the id.

**External names, kind by kind** (owner, 2026-12-05):

| Name | Default | A person may set it | Collision | On a rename |
|---|---|---|---|---|
| Delivery hostname | `<workload>.<environment>.<host>`, from the NAMEs | yes, `spec.hostname` | refused: a `NameClaim` on the hostname under the instance; the refusal names `--hostname` | a default hostname follows the new NAMEs and the old one stops answering; a set one stays |
| Image repository | `<registry>/<workload>`, from the NAME | yes, on the `Repository` | refused: a `NameClaim` on the path under the Registry, which may serve several tenants | a default path follows the new NAME; images already pushed stay at the old one, and Deliveries pin digests |
| NATS subject | `topics.<id>`, `queues.<id>` | no | none: ids are unique | nothing changes |
| Namespace owner label | the owner's id | no | none | nothing changes |

The NATS subject comes from the id because no person types it: the apps read it from their binding Secret, and the platform code that writes subjects by hand reads them from the Topic's `status` instead (journey step 6). A rename never breaks a subscriber.

**Later, a domain per Project** (owner, 2026-12-05): a Project gets its own domain and its Environments subdomains of it, so the same Workload and Environment NAMEs in different domains never meet; the hostname claim then lives under the domain instead of the instance.

### Kinds that keep their name

**Reef, Nereid, Mandate and User stay instance-wide** (owner, 2026-12-02), and keep `metadata.name` as their NAME, with no id, no claim and no rename: they are the platform's mechanism, a User's name is in its tokens and in OpenFGA, and ADR 0011 already makes Nereid names global. **Machine is unique per User:** its parent is its User, so `ana/laptop` and `bruno/laptop` coexist (amending ADR 0032).

**The platform's own tree keeps its names** (owner, 2026-12-06, #2803): the Organization `getnereus` and every node under it (`nereus`, `nereids`, `audit`, `platform`...), the tree `init` applies from `tenancy/`, keep their NAME as `metadata.name`, with `spec.name`, the label `getnereus.dev/platform` and a `NameClaim` like any node, so no tenant takes their NAMEs. The platform's code and its Nereids' RBAC name them (`owner: {kind: Project, name: nereids}`, `resourceNames: [nereids]`); giving them ids would make every Nereid resolve them on each pass and read the whole tree. A tenant's node named like one of them gets an id: only the platform's tree is exempt.

Kinds whose name the server makes today (a Delivery's `<workload>-<environment>`, a Notification's `n-<date>-<n>`, a Subscription's random name, a usage window's hash, a Member's `<team>.<member>`) take the id when their reef is ported, each in its own step-5 sub-issue.

### What stays redundant for now

With random ids, `<name>.<uid>` in `authorization.object_node` and the namespace's `owner-uid` annotation guard against a re-created object that an id already tells apart. They stay until step 3 (references by id) proves them unneeded.

### Third-party Nereids

**The contract changes for ADR 0011:** a Nereid must treat `metadata.name` as an opaque id, never parse it nor show it as the NAME; the NAME is `spec.name` (and the label), and the owner is a `{kind, id}`. Internal names derived from `metadata.name` need no change; external names follow the Reef's fields of the table above.

### Objects already stored

An object with no `spec.name` was made before this ADR: its NAME is its `metadata.name`, and resolution reads it so. Moving the objects stored on `k3d-nereus` to ids is the journey's step 9, a decision of the owner of its own (related #2428, the move of stored objects at upgrade).

## Prior art

- **Kubernetes object names and UIDs** ([Object Names and IDs](https://kubernetes.io/docs/concepts/overview/working-with-objects/names/)): every object has a name unique for its kind and a UID unique across the cluster's life; `generateName` makes a random name but is not idempotent under `apply`, which is why the claim resolves a NAME to an existing id instead.
- **Kubernetes garbage collection** ([Garbage Collection](https://kubernetes.io/docs/concepts/architecture/garbage-collection/)): "Cluster-scoped dependents can only specify cluster-scoped owners"; the reason a namespaced kind's claim is swept by a reconcile instead of an `ownerReference`.
- **Google Cloud's project ID and name** ([Creating and managing projects](https://cloud.google.com/resource-manager/docs/creating-managing-projects)): a project has a display name a person may change and an ID that is unique and cannot be changed; the NAME and the id take that split.
- **Stripe's prefixed ids** ([The Customer object](https://docs.stripe.com/api/customers/object)) and **AWS resource ids** ([Resource IDs](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/resource-ids.html)): `cus_…`, `i-…`, an id that says its kind; the three-letter prefix.
- **TypeID** ([jetify-com/typeid](https://github.com/jetify-com/typeid)): a type prefix in lowercase and a suffix in a modified base32, inspired by Stripe's prefixes; the grammar's shape, shorter here so derived names stay under 63 characters.
- **Crockford's Base32** ([crockford.com](https://www.crockford.com/base32.html)): an alphabet without the letters that read as digits; the suffix's alphabet.
- **Backstage entity references** ([References](https://backstage.io/docs/features/software-catalog/references)): `kind:namespace/name`, a reference by readable path; files refer by path the same way.
- **GitHub's repository rename** ([Renaming a repository](https://docs.github.com/en/repositories/creating-and-managing-repositories/renaming-a-repository)): `org/repo` renamed, with redirects from the old name; weighed for the Delivery hostname and left out of the first version, where the old hostname stops answering.
- **Crossplane claims** ([Claims](https://docs.crossplane.io/v1.20/concepts/claims/)): a namespaced claim bound to a cluster-scoped resource with a generated name; the `NameClaim` borrows the word and the binding, the other way round (the claim guards a NAME).
- **Capsule** ([projectcapsule/capsule](https://github.com/projectcapsule/capsule)): a tenant prefix forced on namespaces; weighed and not needed, since Nereus creates no Namespace and records its owner by id.

## Consequences

- Every reef's shared service generates the id, writes `spec.name` and the labels, and creates the claim; the API's routes move from `{name}` to `{id}` with a `?path=` lookup, one reef at a time (journey steps 1, 4 and 5).
- The create becomes atomic: a race answers `AlreadyExists` with the existing id, never `Refused`.
- Stored references move to `{kind, id}`: tenancy `spec.parent`, `owner`, the Mandate's `match`, the namespace owner label, OpenFGA nodes `node:<kind>/<id>`, audit subjects, the tenancy admission policy (step 3).
- Nereids keep deriving internal names from `metadata.name`, now an id; the Delivery hostname and the image repository gain a field a person may set and a claim that refuses a collision; the platform code that writes NATS subjects by hand reads them from the Topic's `status` (step 6).
- The CLI gains `rename` on every kind with an id, and every command that took a name takes a path or an id (ADR 0013 amended).
- ADR 0015 is amended: references by id in stored objects and by path in files, a NAME unique under its parent, the namespace owner label holding the owner's id.
- ADR 0032 is amended: Machine is unique per User, and its subject is `machine:<id>`.
- ADR 0011's contract for Nereids gains the opaque `metadata.name`.

## Open questions

- **The claim's hash:** which bytes are hashed and how many characters are kept; the resolver's internals, settled in step 1 (#2557).
- **Flag names for a scope** (`--owner` everywhere, or `--parent` for tenancy kinds as today): settled in step 2, with the resolver.
- **The redirect of an old hostname** after a rename, if a case asks for it.

*Origin: the owner's decisions of 2026-12-02 (journey #2555, reviewed by a second opinion on the Fable model) and of 2026-12-05 (the id's grammar; the external names: the Delivery hostname and the image repository from the NAMEs, set by a person and guarded against collisions, the NATS subjects from the id, a domain per Project later), in a design session with research by subagents; accepted by the owner the same day (PR #2771); raw data in `gdrive:#pontos/raw/2026-12-02/` and `gdrive:#pontos/raw/2026-12-05/`.*
