# 0044. The Nereus API never lifts its own guards: it creates an admission policy and replaces only the ones named for it, and its writes of ClusterRoles and CRDs are held to their shapes

!!! note "In short"
    The Nereus API acts on the cluster with its own ServiceAccount, and admission policies hold what that account may do. So the account must never be able to change one of those policies, by any road. Its role keeps `create` on admission policies (a create never replaces an object, and a policy can only refuse more), loses `update` but for the policies of the reefs the platform ships, listed by name, and holds no `patch` and no `delete`. The two other roads to the same end are closed by policies the API cannot touch: its writes of ClusterRoles (it holds `escalate`) are held to the Nereids' Mandate rule and the reefs' gate and events roles, and its writes of CustomResourceDefinitions to a reef's own group, with no conversion webhook, never to the kinds the chart `nereus-reefs` installs, and never to a change of the `audit` and `authorization` reefs' kinds. No request goes through the installer: the API keeps applying a reef in one step. **The three cuts are built.** They keep the API off its own guards; they do not contain code running as the API, which keeps much (see [What stays possible](#what-stays-possible)).

**Status:** Accepted (2026-12-23, by the owner)

## Context

The Nereus API is the one door (ADR 0018): it acts on the cluster with its own ServiceAccount, `core`, for a person it has checked. What limits that account is RBAC and, where RBAC cannot narrow a rule, a ValidatingAdmissionPolicy the chart `nereus` installs beside it: `core-push-tokens` (the push tokens it may mint, #1328), `core-token-grants` (the one RoleBinding it may make, #3650), `core-namespace-owner` (#2478) and `core-name-claims` (ADR 0039). Each Nereid is held the same way by the policies its install writes (`controller-<nereid>-*`).

Since #1322 the same account holds `get`, `create` and `update` on every `validatingadmissionpolicy` and its binding, because a reef's contract may carry admission policies and `nereus reef apply` goes through the API. So code running as the API can rewrite the policies that limit it (#1500, found by a security review of #1328).

The first decision on #1500 (2026-12-22) was to take the policies out of the API's flow: the API would record a request and thetis, the installer (ADR 0014), would write the policy after refusing reserved names. Reading the code against it on 2026-12-23 found four things it did not weigh:

- **The policies are one road of three.** The account also holds `escalate` on ClusterRoles, with `patch`, `create` and `update` on all of them (#1323 for a Mandate's grant, #2213 for a reef's gate role): one patch of its own ClusterRole `core` gives it any verb, the policies' included. And it holds `create` and `update` on every CustomResourceDefinition of the cluster: a conversion webhook set on a CRD that a controller with wide rights reads lets it rewrite what that controller applies. Taking the policy verbs away alone moves the hole by one request.
- **An admission policy cannot guard admission policies.** Kubernetes exempts ValidatingAdmissionPolicies and their bindings from every policy made through its API, so no policy can refuse the API's write of a name such as `core-*`. RBAC is the only guard there, and RBAC narrows `update` by name and `create` not at all.
- **`create` is safe only once every guard is in the cluster.** A create never replaces an object that exists, and a policy can only refuse requests: a new one never allows what another refuses. But a guard a later release brings is not there yet, and a compromised API can create its name first (see [Before a release that adds a guard](#before-a-release-that-adds-a-guard)).
- **thetis is not always there.** The chart installs thetis only with a profile (`installation.profile.name`; empty is "core alone, with no thetis"), so a reef that carries a policy could not be applied on that installation. And a request written by the API and carried out by an installer with wide rights is a new road from the attacker to those rights, which asks for a validation that the smaller change does not need.

Who writes which policy today: the chart `nereus` writes the four `core-*`; the chart `nereus-reefs` writes tenancy's; thetis, or the CLI on a kubeconfig, writes every `controller-<nereid>-*` and the policies of the reefs a profile applies; the API writes a reef's policies on `reef apply` (named `<name>.<reef>.<domain>` by the contract's own check) and `controller-<nereid>-token-secrets` before it grants a Nereid its Role on a Token's Secrets (#3650).

## Decision

**The Nereus API's account can never change what guards it: not a policy, not its own rights, by any write it holds.** That is the goal, reached when the three cuts below are in. Each rule is proven on a real kube-apiserver with the chart's own objects, asked as that account, in the cut that brings it: all three are.

- **Admission policies: create, never change.** The API's ClusterRole holds `get` and `create` on ValidatingAdmissionPolicies and their bindings, `update` only on the policies of the reefs the platform ships, by name (`resourceNames`, kept equal to the pinned contracts by a test), and no `patch` and no `delete`. A policy that is in the cluster and that the API may not replace is taken when it is the same and refused when it differs, before anything is written.
- **The names say who owns a policy.** A reef's policy is named `<name>.<reef>.<domain>`; a policy of the platform or of a Nereid has no dot in its name. The API replaces the first kind only, and only the platform's own reefs' until the installer names another (open question below).
- **ClusterRoles: only the shapes the API needs.** The policy `core-cluster-roles`, installed by the chart, lets the API's account write a ClusterRole only when it is `controller-<nereid>`, updated, with every new rule being the Mandate rule (#406), or `reef-<reef>-gate` or `reef-<reef>-events`, with rules on that reef's own group alone, read on its kinds and write on their status. Its own role, thetis's and every other are refused. `escalate` stays in RBAC until #1501 (a Nereid writes its Mandates' status with no per-name grant) and the reefs' roles no longer need it.
- **CustomResourceDefinitions: only a reef's own.** The policy `core-crds` lets the API's account write a CRD only in a reef's group (never the core's), carrying its reef's label, never one that belongs to another reef or to none, never with a conversion webhook, and never with an owner it adds. The policy also narrows what the API may change, since a schema rewrites what readers get as a webhook does: no kind of the reefs the chart `nereus-reefs` installs (`tenancy`, `installation`), no change of a kind of `audit` or `authorization`, and for every other the same names, scope and subresources. The contract's own check refuses any `spec.conversion` but `{strategy: None}` to every caller, before anything is written.
- **The order of a reef's install:** its policies, then its kinds, then its roles, then the `Reef` object. A kind is never created before its policy; a policy is enforced a moment after it is created, so the order narrows the window and does not prove it empty.
- **The installer keeps its rights and takes no request.** thetis and a person on the cluster's own credential replace any policy, as before. Nothing the API writes tells thetis what to write.

What stays possible for code running as the API, said plainly: it can create a new policy that refuses requests anywhere in the cluster (a denial of service, undone by deleting that policy, which no policy can prevent); it can weaken a policy of a reef the platform ships, which is the write #1500 leaves it; and it keeps every write its role gives it on the reefs' kinds.

### What each cut brings

The decision holds only when all three are in. Each cut ships alone and closes one road.

| Cut | What it brings | State |
|---|---|---|
| 1. Admission policies | `update` by name instead of on every policy; a policy that differs is refused; a reef's policies before its kinds. Closes the direct write of a guard | Built |
| 2. ClusterRoles | The policy `core-cluster-roles`. Closes the API's patch of its own role, and of any other but in the shapes of a Mandate's grant and of a reef's roles | Built |
| 3. CustomResourceDefinitions | The policy `core-crds`. Closes the write of any CRD but a reef's own, any conversion webhook, any write of the kinds the chart `nereus-reefs` installs, and any change of those of `audit` and `authorization` | Built |

**What cut 2 holds a write to.** Every write is a create or an update by the account `core`; everyone else's is untouched.

| ClusterRole | Verb | Held to |
|---|---|---|
| `controller-<nereid>` | update | Its rules stay as they are; only the rule of a Mandate's grant comes, changes or goes (read on Mandates, status of named ones). Labels and aggregation stay. Owners and finalizers are not held |
| `reef-<reef>-gate` | create, update | Rules on the group `<reef>.<domain>` alone, never the platform's: read on kinds by name, `get`, `patch` and `update` on their status |
| `reef-<reef>-events` | create, update | The same, with the read alone |
| Any other, `core` and `token-writer` included | none | Refused |

A reef's role carries that reef's labels and no other the API adds, since Kubernetes' `admin`, `edit` and `view` pick roles up by label.

**What cut 3 holds a write to.** The API creates and updates a CustomResourceDefinition in one place, a reef's apply; its role gives it no patch, no delete and no write of the status. The group is `<reef>.<domain>`, never the platform's `core.<domain>`, with that reef's label on the object before and after. No conversion but `None`: a webhook set by someone else on a reef's kind is dropped by the next apply, never kept or moved. No owner added, since one that does not exist has the garbage collector delete the kind with every object of it. That a version still stored is never dropped is Kubernetes' own refusal.

**The schema is a road too.** Proven on a real kube-apiserver, as the API's account: a `default` added to a field is what every reader of an object without it gets; a field dropped is pruned from what is read, and lost at the object's next write; put back with a default, the attacker's value stands where the owner's was. A default in `profiles.installation.<domain>` was an order to thetis, which reconciles it with wide rights. No expression tells a good schema from a bad one, so the policy holds who may change it:

| Kinds of | Create | Update |
|---|---|---|
| `tenancy`, `installation`: the reefs the chart `nereus-reefs` installs (a test keeps the list equal to the chart's) | Refused | Refused, the same definition included |
| `audit`, `authorization` | Taken | Only with the same `spec` |
| Any other reef | Taken | The schema and the versions may change. `spec.names`, `spec.scope` and each version's `subresources` stay, a new version has the subresources of one that was there, and no finalizer is added |

A new version is held to the subresources of an old one because one with no `status` subresource would let a write of the spec write the status.

**What a person sees.** `nereus reef apply` of a reef whose kinds are the cluster's still says `unchanged`. One that would change a kind held here is refused before anything is written, a dry run too: `HeldByChart` for the chart's reefs, with `nereus init` as the way, and `KindKept` for the rest, with the line that makes the change on the cluster's own credential.

### What stays possible

With the three cuts, code running as the API may still:

- **choose the defaults and the pruning of every other reef's kinds**, the platform's reefs included (all but `tenancy`, `installation`, `audit` and `authorization`): a default its readers take for the owner's word, a field dropped and lost at the next write, a rule loosened, a version no longer served. The Nereids that read those kinds act on what the changed schema gives them;
- **choose the schema of a kind it creates**, in any `<reef>.<domain>` group but the chart's. That holds for `audit` and `authorization` while they are not there: on core alone, with no profile, the API installs them, so they are born with the schema it sends, and stay with it until someone with the cluster's credential changes it. A profile that holds them has its installer write them again;
- **create an admission policy that refuses everything**, anywhere in the cluster, which no cut closes;
- **slip a policy named `core-cluster-roles` or `core-crds` in between the chart's check and Helm's write**, unless the API is stopped first. It takes a release that finds no such policy: the one that brings the cut, and the first upgrade after a `helm rollback` to before it, which removes the policy. The next upgrade's check finds the object, and none follows the write;
- **within the shapes `core-cluster-roles` allows**, let a Nereid write the status of a Mandate that is not its own, let the gate Nereid write the status of any reef's kinds and euagore read them, or empty a reef's two roles;
- **set an owner or a finalizer on a role it may write** (`controller-<nereid>`, a reef's two): the policy does not hold them. An owner that does not exist has the garbage collector delete the role, and what is bound to it loses those rights until its install writes it again. It gives the API no right;
- **write every kind its role names**, and patch any namespace's labels (an open question below);
- **choose the mode of `builds` through a Mandate** (owner, 2026-12-24, accepted, #3976): the installer sets that namespace's Pod Security level and policies from two params of the build Reef's Mandate, `runtimeClass` and `nodePool`, and an empty `runtimeClass` turns the sandbox off. The installer checks the form of both and takes nothing else from the Mandate. These guard the builds, not the API's account ([spec 0009](../specs/0009-build-security.md#the-mandate-sets-the-mode)).

The three cuts keep the API from lifting its guards. They do not contain a compromised API.

### Before a release that adds a guard

The API may create an admission policy, so one compromised before a guard arrives can create an object of its name first. What Helm does then, measured on a real kube-apiserver with Helm 4:

- With the flags of `nereus init` (`--take-ownership --force-conflicts`) it adopts the object, whoever made it.
- A plain `helm upgrade` stops at an object without Helm's marks: `invalid ownership metadata`. One that carries them it adopts when it applies on the client side (Helm 3, and Helm 4 for a release Helm 3 made).
- An adopted object keeps the fields the chart does not set. A planted `matchConditions` of `false` leaves the guard installed and matching nothing, and an owner whose delete removes the policy stays.

**`core-cluster-roles` and `core-crds` look for that themselves,** with one helper of the chart (`_guard.tpl`). The chart looks for the policy and its binding before it renders, and stops the release when one is not of this release or holds a field, a label or an annotation the chart does not write (Flux's labels aside). The line names it, and the two commands that clear it: the API scaled to 0 first, then the delete. It is not the `kubectl patch` that replaces a reef's or a Nereid's policy in place: that one writes the `spec` alone, and would keep a planted owner or label. A render that reaches no cluster (`helm template`) cannot look.

**The four guards of before do not** (`core-push-tokens`, `core-token-grants`, `core-namespace-owner`, `core-name-claims`): a field added to one while the API could still update them, before cut 1, stays through every upgrade. A guard to come needs the helper in its template: `core-field-manager` has it, the policy that keeps the field manager `nereus-api` for the API (#4033). It holds everyone but the API, which by this decision can neither change nor delete it.

**A harmless mark stops the release too:** `kubectl apply` leaves `kubectl.kubernetes.io/last-applied-configuration`, another tool the label `app.kubernetes.io/instance`. Neither is allowed by name, since a tool that prunes deletes by such a mark. When that is all the line names and someone knows who put it there, remove the mark (`kubectl label` or `kubectl annotate`, the key followed by `-`) and upgrade again. A default that a future Kubernetes adds to the `spec` of these two kinds would stop every upgrade as well, until the chart knows the field: `test_guard_adoption.py` fails first, when the pinned kube-apiserver moves.

Any other object the chart stops at was not made by the chart: treat the API as compromised. Stop it (`kubectl scale deployment core --namespace nereus-system --replicas 0`), delete the policy and its binding, compare the ClusterRole `core` and the four older `core-*` policies with the chart's, then upgrade.

## Prior art

- **Kubernetes, [Validating Admission Policy](https://kubernetes.io/docs/reference/access-authn-authz/validating-admission-policy/), "API kinds exempt from admission validation":** "you can't create a ValidatingAdmissionPolicy that prevents changes to ValidatingAdmissionPolicyBindings"; the admission configuration kinds are exempt from policies created through the REST API. The source says the same (`excludedResources` in `staging/src/k8s.io/apiserver/pkg/admission/plugin/policy/generic/plugin.go`, read at v1.33.0).
- **Kubernetes, [Using RBAC Authorization](https://kubernetes.io/docs/reference/access-authn-authz/rbac/):** `resourceNames` cannot narrow `create`, "because the name of the new object may not be known at authorization time"; and a role is changed to hold more than its writer holds only with the `escalate` verb ("Privilege escalation prevention and bootstrapping").
- **The stop-gap #1501 named and set aside** (2026-11-13): a policy that lets the API patch only `controller-*` and only their Mandate rule. It becomes a rule here, since #1501 waited more than a release.
- **ADR 0014** (profiles): thetis's rights are wide by nature, which is why it takes no request from the API. **ADR 0031** (gates and approvals): admission is the cluster's second line behind the API; this decision keeps the second line out of the first one's reach.

## Consequences

- `nereus reef apply` stays one step, with or without thetis, for a reef applied the first time, applied again unchanged, or shipped by the platform.
- **One flow narrows:** a reef the platform does not ship (`--from-file`, `--image`) whose policy text changed is refused through the API, with the line that replaces that one policy in place, on the cluster's own credential: no moment without a policy. A contract that uses `REEF_KINDS` changes its policy with every kind it adds, so such a reef meets this at its next kind.
- **A kind that fails leaves its policies behind.** The policies come first, so when the server refuses a kind they stay, over the old kind or none, and the `Reef` does not record the version. The error says so. The contract with the kind corrected is taken; one whose policy changed too is refused once, with the same line.
- The first decision on #1500 is replaced: no request kind, no validation in thetis, no wait in the CLI. The writes of #1476 (nereid apply through the API) do not inherit a path from this decision; they still need their own.
- An instance upgraded keeps every policy it has, untouched; a rollback of the whole release gives the verb back. Nothing is migrated.
- **An old API under the new role fails two writes,** while a release rolls out, or after a rollback of the image alone: `nereus authentication token create`, when the Nereid's policy exists, and the apply again of a reef the platform does not ship and that carries a policy. It asks for `update`, gets a 403 and does not know the policy is the same. Nothing is lost: the writes work once the new API serves. Roll back the whole release, never the image alone. With Helm 4, a rollback to a revision made before #3902 (the chart stops claiming the rules of the ClusterRole euagore) needs `--force-conflicts` ([Install with Helm](../guides/operate/helm.md#7-go-back-to-an-earlier-version)): without it the rollback stops half way, the old API under the new policies.
- A shape changed in `cluster.reef_roles` or in a Mandate's grant changes in `cluster.api_cluster_roles_policy` in the same pull request, and what `contracts` lets a CRD carry in `cluster.api_crds_policy`, or the API is refused its own write.
- **A reef's kind has no conversion webhook,** whoever applies it. No reef the platform ships has one.
- **A new schema of `audit` or `authorization` does not come through the API.** A profile that holds the reef brings it (thetis). Where a person applied the reef by hand, the first apply after a release that changed it is refused, once per kind, with the line for the cluster's own credential. `scripts/deploy/kept-update`, which applies again the reefs outside the profile, stops there too.
- **A reef that gives a kind another short name, category or subresource is refused,** with the same line. In the history of the shipped reefs only `tenancy` did so on a kind that stayed, and its chart brings it.
- Cuts 2 and 3 add two more policies that guard the API (`core-cluster-roles`, `core-crds`), each with its twin in the CLI's package and a test that keeps the chart's copy equal, as the four before them.
- The proof is in `make test-integration-kube`: the chart's role and policies on a real kube-apiserver, each forbidden write asked as the API's account and refused, each allowed one taken. The tests: `test/integration/test_api_guards.py` (cuts 1 and 2), `test_api_crds.py` (cut 3), and `test_guard_adoption.py` for an object made before the release.

## Open questions

- **Replacing the policy of a reef the platform does not ship, in one step:** the installer could give the API `update` on the names it finds (a ClusterRole thetis keeps, listing the policies named `<name>.<reef>.<domain>` and labelled with a Reef that exists and is not the platform's). It restores the flow where thetis runs and lets the API weaken those policies too. Not decided: no such reef is installed anywhere today.
- **The denial of service by a created policy:** only a manifest-based admission policy, read from the API server's disk, can guard policies (the Kubernetes page above, in its note on manifest-based admission control); a cluster the platform does not start cannot be asked for it.
- **The namespaces:** the API's account patches any namespace's labels, Pod Security's included; `core-namespace-owner` holds only who sets the owner labels. Its own issue.

*Origin: a design session of 2026-12-23 by an agent on the Fable model, to whom the owner delegated the night's decisions (2026-12-22, ADRs included), on #1500; it replaces the decision of 2026-12-22 on that issue, taken before the code was read. Raw data in Drive `#pontos/raw/2026-12-23/`.*
