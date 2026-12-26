# 0032. Machines assume a role in a person's name: a key pair signs in, the Nereus API hands a short token that never exceeds the person

!!! note "In short"
    A `Machine` of core signs a short assertion with its own key and asks the Nereus API for a role bound to it; the API answers with a token of minutes that acts in the name of the machine's person and never grants more than that person holds. The first role is `usage-reporter`: the owner's status line reports the usage window with no login to expire. Status: Accepted (2026-11-28), amended 2026-12-05 and 2026-12-22.

**Status:** Accepted (2026-11-28), amended 2026-12-05 by ADR 0039 and 2026-12-22 (an RSA key and the RFC 7523 form; nothing signed before a restart of `pronoe` is accepted after it)

## Context

ADR 0025 (the metrics intake) decided machine identities: a `Machine` of core with a key pair made on the machine, an assertion checked by the Nereus API against its public key, and a short token of the API's own, with no login Nereid involved (ADR 0006 points there as the one exception to OIDC). It was step 7 of #1565 and is not built.

On 2026-11-28 the portal's Usage tab stayed at 66% for nine hours while the real share was 68%. The owner's status line runs `nereus usage report` detached, with the person's offline token. Two `nereus` processes refreshed that token 11 ms apart; Keycloak rotates refresh tokens with no reuse (`refreshTokenMaxReuse: 0`), so one of them lost the session, and every report after it failed silently. A separate change locks the refresh and makes the failure visible; this ADR removes the dependency itself: an unattended reporter should not ride on a person's interactive login.

Two facts shape the design. The usage window belongs to a person and an Anthropic account (`cli/src/nereus/usage_service.py`): the person comes from the token, never from the body. And ADR 0027 (teams, roles and Users) already gives `Role` and `Binding` on the tenancy tree, checked by the `openfga` Nereid, with rules `<reef>:<kinds>:<verbs>`.

The owner chose (2026-11-28): the machine acts in the person's name, as AWS's assume role (a principal trusted by a role gets short credentials of that role), and the first slice of machine identities is the usage report, ahead of the metrics.

## Decision

**A machine assumes a role; the token acts in its person's name.** Three objects say who may do what, in AWS's terms:

| AWS | Nereus | Says |
|---|---|---|
| the principal | `Machine` (core) | which key signs in, and which User answers for it |
| the role's permission policy | `Role` (authorization Reef, ADR 0027) | what the token may do |
| the role's trust policy | `Binding` of the Role to `machine:<name>` | which machines may assume it, and where (the node) |
| `sts:AssumeRole` | `POST /v1/machines/<name>/token` | the exchange: an assertion in, a token of minutes out |

**`Machine` is a kind of core** (`core.getnereus.dev/v1alpha1`), beside `User`, as ADR 0025 said. Its `spec`:

- `publicKey`: a public key as a JWK with its `kid`: Ed25519 (`kty: OKP`, `crv: Ed25519`), or RSA of 2048 bits or more (`kty: RSA`, `n`, `e`).
- `user`: the User who answers for the machine, written by the API from the creator's token, never from the body. Only that User, or an administrator, changes or deletes it.

**`nereus machine create owner-laptop`** (a person's login, ADR 0013's verbs) makes the key on the machine, at `~/.config/nereus/machines/<name>.key`, mode `0600`, never sent anywhere, and registers only the public key. `nereus machine rotate <name>` makes a new key and replaces the public one; `nereus machine delete <name>` revokes it; `list` and `get` show the machine, its User, its key id, its bindings and when it last signed in. `--key-type rsa` makes an RSA key (see Evolution).

**The trust is a `Binding`**, with a new subject type: `nereus authorization binding create --role usage-reporter --machine owner-laptop` (on the instance, on a node of the tree, or at one Environment, `--owner environment/staging`). Only the machine's User may bind a role to it, and only a role whose every rule that User holds at that node: a person never gives a machine more than they have. A person's or a team's binding follows the same rule ([ADR 0027](0027-teams-roles-and-users.md)).

**The exchange.** The CLI signs a JWT with the machine's key: `iss` and `sub` `machine:<name>`, `aud` the Nereus API and the installation's address, `jti` used once, `iat`, and `exp` at most 60 seconds after `iat`, 600 for an RSA key. It sends it with the role: `POST /v1/machines/<name>/token {assertion, role}`. The API, in order:

1. Verifies the signature against the `Machine`'s public key, the `aud`, the times (30 seconds of clock skew) and that the `jti` was not seen while its assertion could still be accepted.
2. Finds a `Binding` of that role to `machine:<name>`; none is 403 with ADR 0012's cause and fix (the `binding create` to run). One at an Environment counts only for the Environment it was written for, by its uid ([ADR 0027](0027-teams-roles-and-users.md)): when that one was deleted, or made again under the name, the 403 says to apply the binding again (#3867). Only a caller whose assertion verified in step 1 reads it.
3. Checks that the machine's User still holds every rule of the role at the binding's node (the `openfga` check, as for any person); a User who lost a right takes it from the machine at the next exchange.
4. Answers with a token it signs itself (EdDSA, `kid`), valid 10 minutes: `sub` `machine:<name>`, `act` `{sub: user:<User name>}` (RFC 8693's actor claim, read the other way: the machine acts, in the User's name), `role`, `node`, `aud`, `exp`, `jti`.

The API's signing key is a secret of its own, made at install and rotated by a command; its public key is published at `/.well-known/nereus-configuration` beside the issuer of the person's tokens, so a Nereid could verify it later.

**The exchange sits behind a Nereid's contract** (owner, 2026-11-28). Checking an assertion, keeping a signing key and minting tokens is authentication, which the platform delivers through a Nereid of the `authentication` Reef, not through core. In this first slice the API runs it in process, behind two calls shaped like a Nereid's contract: `verify(assertion) -> machine` and `mint(machine, user, role) -> token`. Nothing else in the API touches the key or the claims, so moving the exchange out changes no route and no client.

**A request with a machine token.** The verifier tells the two tokens apart by `iss`. A machine token gives a `Principal` with the machine and the User; every check asks both: the route's question is checked for `machine:<name>` (through its binding) and for the User, and is allowed only when both answer yes. The usage routes key the window by `server.who(principal)`, and a machine principal carries its User's username, so the machine's report lands in the person's window, the same one the portal shows. The emergency exit of `api/authorization.py` (a token in `nereus-admins`) never applies to a machine token.

**The first role is `usage-reporter`**: one rule, `usage:windows:report`. The CLI reports with the machine when `nereus config` names one for usage (`usage_machine owner-laptop`, a flat key as the others), else with the person's token as today. It keeps the machine's token until a minute before it expires, beside the usage cache, under the same lock.

**Audit.** The API logs every exchange (machine, User, role, node, allowed or why not) and every request made with a machine token with both names, to the audit journal of #2385 when it exists.

**OpenFGA.** The model gains `type machine`, and `grant`'s subject accepts `machine`. The `Binding` writes the tuple; deleting the machine deletes its bindings and tuples.

## The order of the work

The thin slice first, end to end, then the rest:

1. `Machine` in core, `nereus machine create|get|list|delete`, the key on disk.
2. `machine` as a Binding subject, in the API and the OpenFGA model, with the no-escalation rule.
3. The exchange route and the API's signing key; the verifier accepts machine tokens, the check asks both subjects.
4. `nereus usage report` with `usage_machine`; the owner's status line switches to it.
5. `rotate`, the audit lines, the docs page.

Metrics (#1565 step 7 onwards) reuse the same `Machine` and exchange: `--machine` on a source becomes a binding of a sender role.

## Evolution

- **The exchange moves to an `sts` Nereid of the `authentication` Reef** (#2395, owner, 2026-11-28): the Nereus API delegates `verify` and `mint` to the default Mandate's Nereid, as for any Reef, and only verifies the tokens by the JWKS it publishes; the signing key leaves the API. It is separate from the login Nereids, so the exchange still holds the same with Keycloak, Auth0 or any other (ADR 0025's reason). Whether `Machine` itself stays in core beside `User` is decided then. Decided (owner, 2026-11-28): the Nereid is `pronoe` (Pronoe, a Nereid of Hesiod's *Theogony*, `controllers/pronoe`); `Machine` stays in core, and the API passes the Machine's public key in `verify`, so the Nereid reads no core object; the exchange takes only the Mandates of the Reef whose status holds `sts` (ADR 0017, only the Nereids that serve the request take part), so the login's Mandate stays the Reef's default. The contract is one call, `exchange(assertion, machine, user, role, node) -> token`: the Nereid verifies the assertion and mints only then, and its caller is authenticated by a ServiceAccount token through a TokenReview, so only the Nereus API may call it (owner, 2026-11-28, after a security review found that a separate `mint` signed whatever claims any caller that reached its port sent; the NetworkPolicy stays as a second layer). That token is projected for the audience `nereus-sts` alone, never the pod's default one, so it is worthless against the Kubernetes API: the Nereid, or anyone who reads the call, gains none of the API's rights (a second review). Done in PR 2 of #2395: the API calls that Mandate's Nereid on its Service once the Machine, its User, the Binding and the `openfga` check stand; before any of them, the API checks the assertion with the Machine's public key, every rule but the `jti`, so a caller without the machine's key gets 401 and never a 403 that would tell its Bindings, Roles or User (a third review), and the Nereid checks everything again, the `jti` too, before it mints; verifies the machines' tokens by the JWKS its `status.sts` names (issuer `nereus-sts`), and holds no signing key; the Secret `nereus-api-signing` and its mount left the install, and the profile internal-developer-platform installs `pronoe` with a Mandate that is not the default.

### An RSA key and the RFC 7523 form, for a client that signs in by itself

**A program that already speaks OAuth signs in as a `Machine` with no Nereus process beside it** (owner, 2026-12-22). The first is Prometheus, which sends its series to the metrics intake (ADR 0025). It signs only with RSA and sends the form body of RFC 7523, so the exchange takes both beside what the CLI uses.

```bash
nereus machine create shop-prometheus --key-type rsa
```

```text
✓ core/machines/shop-prometheus created (key 3f9a1c0d5e7b2a48)

The private key is at ~/.config/nereus/machines/shop-prometheus.key, mode 0600, and never leaves this machine.
```

- **A `Machine`'s key is Ed25519, the default, or RSA,** for a client that signs only with RSA. `--key-type` takes `ed25519` or `rsa`. The CLI makes an RSA key of 2048 bits; the API refuses one below that at registration, since Prometheus takes a key of 1024 with no warning, and one above 4096, so that checking a signature stays cheap.
- **An RSA key's `kid`** is the first 16 hex characters of the sha256 of the public key in DER, the shape of an Ed25519 one's.
- **The algorithm is pinned to the registered key's type,** never read from the assertion's header: `OKP` is EdDSA, `RSA` is RS256 alone. The Nereus API and `pronoe` both hold it.
- **How long an assertion may live follows the key's type:** 60 seconds for Ed25519, as before; 600 for RSA, which is what Prometheus signs and cannot change. The `jti` is remembered until the assertion can no longer be accepted: its `exp` plus the 30 seconds of skew.
- **The API may register an RSA key before `pronoe` takes one:** in an upgrade the API moves first, and until `pronoe` is updated too (by thetis within minutes, or by `nereus nereid apply pronoe` for one applied by hand) an RSA `Machine` that signs in gets 401 and no token; after that it signs in with no new registration.
- **The token route takes a second body,** told apart by its content type, at the same path:

| | JSON, the CLI's | Form, RFC 7523 |
|---|---|---|
| Content type | `application/json` | `application/x-www-form-urlencoded` |
| Fields | `assertion`, `role` | `grant_type` (`urn:ietf:params:oauth:grant-type:jwt-bearer`), `assertion` |
| The role | the field `role` | the signed claim `role` |
| Answer | `token`, `expiresAt` | `access_token`, `token_type` (`Bearer`), `expires_in` (seconds) |
| Refusal | ADR 0012's error | OAuth's `error` and `error_description` with its status, 400 (RFC 6749, 5.2); a 503 stays a 503 |

- **In the form, the role comes from the signed claim only.** A form field `role` is never read, since nothing signs it. An assertion with no `role` claim is refused.
- **In the JSON, an assertion with a `role` claim gets no other role:** a body that asks for another one is refused, 403. The CLI signs no such claim, so nothing changes for it.
- **The answer to the form always has `access_token` and `expires_in`:** without either, Prometheus loses samples with no error.
- **The audience is the same in both bodies** ("The audience names the installation", below), and every other rule of the exchange holds the same: the `Binding`, the User's own rights, the token of ten minutes, the audit line.
- **A token that cannot be checked is 503, never 401.** That holds when the Mandates or the JWKS cannot be read. Prometheus drops a batch on a 401 and retries on a 503. While the JWKS cannot be read, the last set still checks the keys it has for an hour (ADR 0006, #3857).

What a person puts in `prometheus.yml` is printed by `nereus metrics source get shop --output prometheus --machine shop-prometheus --role metrics-sender` ([ADR 0025](0025-metrics-intake.md) shows the block). It needs Prometheus 3.8 or later.

**The proof of concept** (2026-12-22, Prometheus v3.17.0 against a test token endpoint and receiver, not the Nereus API): 12 renewals with no sample lost; the token endpoint down, or answering 401 or 500, only delayed the samples; a 401 from the receiver dropped 11,505 samples until the token's own renewal; a replaced key file was used with no restart, under the same key id.

The slices are the last two of step 9 in ADR 0025's order of the work: the RSA key, in `pronoe` first and then in the API; then the form body, proved by a real Prometheus that signs in with `oauth2`.

## The audience names the installation

An assertion is for one installation, and says so (owner, 2026-12-26). Its `aud` is a list: `core`, the Nereus API, and the address the machine calls, as `["core", "https://api.example.com"]`.

- **The CLI writes the address it is about to call,** from `NEREUS_API_URL` or its config, never from an answer. A refusal never makes it sign again in another form.
- **The API compares it with the addresses the installation is published at:** the Installation's `url` and `publicUrl`, the chart's `ingress.address` and the portal's `publicUrl`. The request's `Host` is not one of them. Any other address is 401, code `OtherAddress`, after the signature is checked and before the exchange's Nereid is asked, so no `jti` is spent.
- **Several addresses of one installation are all its own.** The names of the loopback on one port are one address.
- **`pronoe` looks for `core` alone,** as before: it knows no address, and only the Nereus API calls it.
- **Prometheus signs the same list:** its `audience` takes one text, so the printed block names the list in `claims.aud`, which Prometheus writes over it.

**The transition:** an assertion whose `aud` is `core` alone still signs in, so no machine stops when the API is updated first. So does one whose address cannot be compared, because the installation knows no address of its own or the machine calls its own loopback (a port-forward). An API of before takes the list too, since it holds `core`. The exchange's log line names the form of each sign-in, and `nereus_machine_exchanges_total{audience="address|former|unchecked"}` counts them; when the last two stay at zero, `FORMER_ACCEPTED` in `api/machine_address.py` ends the transition.

## Prior art

- AWS IAM roles and `sts:AssumeRole`: a trust policy names who may assume a role, the permission policy what it grants, and the credentials last minutes.
- GitHub Apps: a JWT signed with the App's private key is exchanged for an installation token of an hour.
- OAuth 2.0 Token Exchange (RFC 8693): the `act` claim names who acts for whom; JWT client assertions (RFC 7523) for the signed request, and its JWT bearer grant for the form body.
- Prometheus' [`oauth2`](https://prometheus.io/docs/prometheus/latest/configuration/configuration/#oauth2): the first client that signs in with that grant.
- Kubernetes RBAC: a `RoleBinding` subject may be a ServiceAccount as well as a user.

## Out of scope

- A pipeline signing in with its own OIDC issuer (federation, no stored key): ADR 0025 leaves it for later, and so does this one.
- Several API replicas sharing the `jti` memory: one replica today; a shared store comes with the second.
- A portal screen for machines.

## The builder's calls

Settled while writing, after a builder's read (2026-11-28); each can be changed in review:

- **Names are unique per User** (amended 2026-12-05 by ADR 0039, object identity): a Machine's parent is its User, so `ana/laptop` and `bruno/laptop` coexist; the Machine's `metadata.name` is a random id, and the subject is `machine:<id>`. Until that change is built, names are global, like other core objects: `owner-laptop` taken by one person is refused (409) to another.
- **A machine's role holds concrete rules only** in this slice: no `*` in a rule bound to a machine, so the no-escalation check is one `/v1/check` question per rule, asked for the User at the binding's node.
- **The check path:** `/v1/check` takes the subject as `machine:<name>` beside `user:<name>`; the `Binding` gains `spec.machine`, flat beside `spec.team` and `spec.user`, and the `openfga` Nereid writes its tuple as for the other subjects. A person's request asks exactly what it asks today; only a machine token asks twice (the machine, then the User).
- **The usage routes:** they are `anyone` today (any token with a User), and stay so for people. For a machine token `anyone` is not enough: the machine's role must cover the route's reef, kind and verb. The window's PUT declares the verb `report`, the word of the CLI and of the role's rule; its node is the instance.
- **The `Principal`** gains `machine` and `actor` (the User's name), with no groups. The User is read by name; a User deleted or unlinked fails the next exchange (403) and the next request with a live token.
- **The API's signing key** is a Secret the install writes (`nereus init`, and the k3d dev path), never the API at runtime. `rotate` adds a new `kid`, publishes both, and drops the old one after the token's lifetime.
- **The `jti` memory** is in the `pronoe` process, one replica, its Deployment `Recreate`, so an update never runs two memories. A restart forgets it, so `pronoe` refuses (503) any assertion whose `iat` is not later than its own start plus the 30 seconds of skew: nothing signed before a restart is accepted after it. Sign-ins fail for about 30 seconds after a restart, and clients retry.
- **`nereus machine create`** calls its own route (`/v1/core/machines`), which writes `spec.user` from the token; `status.lastExchangeTime` is written at most every five minutes.

## Open questions

- None the owner must answer before the build.

## Consequences

- Core gains `Machine`; the authorization Reef gains `machine` as a subject; the Nereus API becomes an issuer of its own short tokens, with a key to keep and rotate.
- The usage report stops depending on a person's login: a lost session no longer freezes the portal.
- A machine never holds more than its person, and loses a right at its next exchange when the person does.
- OWASP A01 (broken access control: the double check, no escalation), A02 (cryptographic failures: Ed25519, keys at `0600`), A07 (identification and authentication failures: no shared secret, single-use assertions, tokens of minutes) and A09 (logging failures: the audit lines) are the categories this touches.
- ADR 0025's machine section points here for the exchange and the roles.
- Two kinds of key to keep and rotate. An RSA key's id is written in `prometheus.yml`, so a rotation changes the key file and that line, and reloads Prometheus.
- A `Machine` revoked before its token ends loses the samples sent until then: Prometheus drops what a 401 or a 403 refuses.
- A stolen RSA assertion is worth more time than an Ed25519 one, ten minutes against one; the `jti` still allows it once.
- Prometheus 3.8 or later.
- OWASP A02 (cryptographic failures): RSA of 2048 bits or more, and an algorithm the header cannot choose.

## Origin

The owner's request of 2026-11-28, after the Usage tab froze at 66% (investigated with a Fable agent the same day); the owner chose the machine acting in the person's name and the token exchange the same day, asked for the exchange to sit behind a Nereid's contract with an `sts` Nereid as its destination (#2395), and accepted this ADR the same day (PR #2393). Raw data in `#pontos/raw/2026-11-28/`.

*Amended 2026-12-22 (an RSA key and the RFC 7523 form) from the owner's decision for #3765, after a proof of concept.*

*Amended 2026-12-22 (nothing signed before a restart of `pronoe` is accepted after it) in the review of #3810, decided with the owner's delegation.*

*Amended 2026-12-23 (the statuses of the form's refusals, and a signed role in the JSON body) while building #3811, accepted by the owner the same day.*
