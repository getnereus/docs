# Kinds

Read this before changing the fields of a kind (a CRD). A release only adds fields; a field leaves one release after nothing uses it, so any version can go back to the one before it.

## The rule

- **A kind keeps a field while stored objects use it** (owner, 2026-11-05, #1045): a chart upgrade replaces a kind's schema (Flux's `crds: CreateReplace`), and a field the new version drops no longer shows on a stored object, with no error. Add the new field, move the objects to it, then drop the old one.
- **Expand, then contract** (#1353): the two steps are never in the same release. Release N adds the new field, writes both and reads the new one, else the old one. Release N+1, or a later one, drops the old field, once no stored object holds it. #317 (remove the SLO's transitional azure field, one release after the cloud key) is the model.
- **A new field is optional:** an object written before it has none. Kubernetes validates a stored object on its next write, never on read: a new required field with no default under `spec` refuses every write to the object itself (its spec, labels or finalizers), and one inside `status` refuses the status writes, which [validate only the status](https://kubernetes.io/docs/tasks/extend-kubernetes/custom-resources/custom-resource-definitions/#status-subresource). A narrower `enum` or a stricter pattern refuses it too, unless the write leaves the value as it was, which never excuses a missing required field ([validation ratcheting](https://kubernetes.io/docs/tasks/extend-kubernetes/custom-resources/custom-resource-definitions/#validation-ratcheting), Kubernetes 1.30 or later). Each is a contraction, and waits as one.
- **A wider `enum` is not safe on the way back:** the older schema refuses the new value and the older code does not know it, while stored objects hold it. Release N accepts the value; release N+1, or a later one, is the first to write it.
- **A new version of a kind is served first, and becomes the storage version a release later:** once objects are stored at it, Kubernetes refuses the older CRD, since every version in `status.storedVersions` must be in `spec.versions`.

## Why a rollback needs it

`scripts/deploy/live --rollback` installs the chart `nereus-reefs` of the version before, and its schemas with it. The objects stay as the newer version wrote them.

- **After an expansion, the way back works:** the older schema drops the new field and the older code reads the old one, which is still written.
- **After both steps in one release, it does not:** the objects hold only the new field, the older schema drops it, and the older code finds neither.
- **What only the newer field held is lost** on the way back, whatever the rule: say so in the PR when that is a person's data.

## What checks it

| Check | What it sees | When |
|---|---|---|
| `cli/tests/test_crds.py` (`test_no_field_removed`) | a field or a version of a core kind that `origin/main` has and the branch does not; one dropped on purpose is a line of `cli/src/nereus/crds/removed.yaml`, with its reason | `make test` |
| `make test-e2e-rollback VERSION=0.1.2` | a field lost from the objects it wrote at the version before, after the upgrade and after the way back | only when a person runs it |

Two things are left to the author. The kinds of the Reefs (`reefs/`, `cli/src/nereus/interfaces/`) are in no static check, and none knows how many releases ago a field was replaced. In the cluster, #1059 (refuse a kind's upgrade while a stored object sets a dropped field) is not built.

## Learn more

[Parallel change](https://martinfowler.com/bliki/ParallelChange.html), also called expand and contract, by Danilo Sato on Martin Fowler's site.
