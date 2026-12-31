# 0006. Authentication is a Reef: the person signs in through OIDC, the platform proves itself through a Mandate, and the User belongs to core

!!! note "In short"
    `authentication` is a Reef: logins are always OIDC, the platform proves itself outwards through a Mandate per identity, and the User belongs to core. Status: Proposed (2026-10-17, rewritten 2026-10-25, 2026-11-09 and 2026-11-12, amended 2026-11-15, 2026-12-16 and 2026-12-23).

**Status:** Proposed (2026-10-17, rewritten 2026-10-25, 2026-11-09 and 2026-11-12, amended 2026-11-15, 2026-12-16 and 2026-12-23)

## Context

The first swap to prove is authentication: the same login and the same API working with Keycloak or with Auth0, side by side or one after the other, without losing anything (ownership, credentials, teams, authorship). Two things get in the way when a platform relies on one identity provider: the person is identified by the provider's `sub`, which changes with the provider, and teams are groups inside the provider.

The platform needs an identity too, towards the systems it acts on: a GitHub App to read a private repository (#927, the catalog Nereid's `SourceUnreachable` of #904), to clone one for a build (#1070) or to publish a package (#1250). #234 (the platform's own identity towards external systems) asked where it sits in the model. The first version of ADR 0024 (the scm Reef) put the App in the scm Reef; the owner moved it here on 2026-11-09, since a token for ghcr.io is not a source host's concern.

## Decision

**`authentication` is a Reef**, API group `authentication.getnereus.dev/v1alpha1` (ADR 0009). It answers two questions: who the person is (inwards, OIDC), and who the platform is towards an external system (outwards, a Mandate per identity).

**The contract of a login is always OIDC.** The API and the CLI only speak OIDC: a bearer token the API validates against a JWKS, plus authorization code with PKCE, device code and refresh for the CLI. Each authentication Nereid that serves login publishes in `status`: `issuer`, `jwksUrl`, `audience`, `cliClientId`, `authorizeParams` and `emailClaim`, and `breakGlass` (`sub` and `email`) when it has a break-glass login, which the API never takes for a User's (#3333). The contract binds only those Nereids (owner, 2026-11-10): one that publishes no `status.oidc`, as `github`, serves `Token` only and never takes part in a login.

The first one, the local `keycloak` Nereid (#407), writes them in its Mandate's `status.oidc`: `issuer`, `jwksUrl`, `audience` (`nereus-mcp`), `clientId` (`claude`, the claude.ai connector's public client, with PKCE S256), `cliClientId` (`nereus-cli`, the public client of `nereus login`, #605: PKCE S256 on a loopback callback, or the device flow), `authorizeParams`, `emailClaim`, `breakGlass` (the local user `nereus`: its realm id and its e-mail), and `storage: memory` while Keycloak runs in dev mode.

Two optional fields name the client a coding agent logs in to `/mcp` with (#1880): `mcpClientId` (`claude-code`, PKCE S256, `aud: nereus-mcp`) and `mcpCallbackPort` (`33418`), the one loopback port its redirect `http://localhost:<port>/callback` allows. The Nereus API publishes them at `/.well-known/nereus-configuration` beside `cliClientId`, and `nereus mcp client add claude-code` passes them to `claude mcp add`; a Nereid that leaves them out serves no coding agent.

One more names the client the portal signs in with (#4676): `portalClientId` (`nereus-portal`). The Nereus API takes the approval of a rooms Order only with a token of it (ADR 0049), and approves none while it is not published, or while another door has the same client.

**The protocol with the person's origin belongs to the Nereid.** Google, a corporate SAML IdP or GitHub are sources the Nereid brokers: a SAML IdP is an identity provider in a Keycloak realm or an enterprise connection in Auth0. There is no "SAML Nereid"; a lighter broker (Dex) would be another Nereid that still issues OIDC.

**Several Nereids at once, one default** (owner, 2026-11-10, #1311). The Reef takes keycloak, auth0, an Entra ID one and github side by side. Each Mandate binds the Reef to one Nereid with its parameters, and a request picks its Mandate by ADR 0017's selection rule (the Nereids that serve the request, then `match` on the nearest `owner`, then the default, then the only one). The credentials a Nereid needs are secrets, named in a parameter (`credentials=secret:google-sso`):

```bash
# The default Mandate: the platform's login
nereus nereid apply keycloak --reef authentication
nereus mandate create corporate \
  --reef authentication \
  --nereid keycloak \
  --param identityProvider=google \
  --param credentials=secret:google-sso \
  --default

# An Organization overrides it with another Nereid, for itself and its Projects
nereus nereid apply auth0 --reef authentication
nereus mandate create acme-auth0 \
  --reef authentication \
  --nereid auth0 \
  --match owner=organization/acme
```

- **The default Mandate** is the platform's login.
- **An Organization overrides it** with a Mandate whose `match` names it; the Mandate covers its Projects.
- **A Project, or several, may pick another Mandate** to compare two Nereids side by side (the comparator, #1316). The tenancy has no Team kind: "a team" is a `match` on its Projects (ADR 0015).
- **The e-mail domain is not a Mandate parameter:** the `matchEmailDomain` of the first versions is gone, and a domain belongs to an Organization (below).

**Identifier-first login, by e-mail domain only** (owner, 2026-11-10). The domain of the address points to the Organization that verified it (its `domains`, ADR 0015), and the Organization to its Mandate by `match`; a domain no Organization verified gets the default. Never per person: telling, before any password, whether an address exists or where it sits is user enumeration (OWASP A07). The address goes to the Nereid's issuer as OIDC's `login_hint`.

**`nereus login` asks nothing** (owner, 2026-11-10):

```bash
# The default Mandate, or the one used last
nereus login

# The Mandate of the address's domain; the address goes on as login_hint
nereus login --email maria@example.com

# One Mandate, by name
nereus login --mandate acme-auth0
```

**The API accepts the token of any Ready login Mandate, told apart by `iss`** (owner, 2026-11-10). The API reads the token's `iss`, finds the Mandate whose `status.oidc.issuer` equals it, and validates the token against that Mandate's `jwksUrl` and `audience`; any other issuer is refused.

**An issuer that cannot be read locks nobody out for an hour** (2026-12-23, #3857). The rule is the same for the people's issuer and the machines' (ADR 0032):

| The key set the API has | The token's key is in it | The token's key is not in it |
|---|---|---|
| read less than 300 seconds ago | verified | read again, 30 seconds after the last read at least: still missing, 401; the read fails, 503 |
| older, and read again | the new set replaces it and decides | 401 |
| older, and the read fails | verified, up to 3600 seconds after the set was read | 503 |
| none, or older than 3600 seconds | 503 | 503 |

- A failed read is tried again every 5 seconds while requests come. In the 30 seconds after a failure a known key does not wait: the last set answers, and the next try runs beside it. Later than that it waits for the read, and the last set answers only if the read fails.
- A read has 10 seconds in all (3 for the machines' issuer) and 1 MB, headers included; past either it is a failed read. Connecting has that time for itself. Only the keys of the login's own algorithm are kept.
- A changed Mandate is seen within 30 seconds, or 90 at most: past the 30 the last read still answers while a new one runs beside it.
- An issuer that answers with no key at all, or a new JWKS address, drops the last set.
- **Triton follows the same rule** (#3860) for the realm of its settings: `controllers/triton` holds the API's own two files, `key_sets.py` and `readings.py`, since the two images share no package, and a test keeps them equal.
- **Why:** a leaked key gains time only if the attacker also cuts the API off from the issuer, and an hour at most. Without the rule, an outage of the login locks out whoever must repair it, since the break glass has the same issuer.

- **An Organization may require its own Mandate** (`requireMandate: true`, ADR 0015): an e-mail of its verified domains then enters only with a token of the Mandate that matches the Organization ("enforce SSO").
- **Never per resource owner:** a person who works in two Projects with two Nereids keeps working with one token.

**Every login Nereid serves the same routes, to the Nereus API alone** (owner, 2026-12-15, #3339). Only the login Nereid holds the provider's admin credentials, so what the API must ask the provider goes through a route every Nereid that publishes `status.oidc` serves on its controller's port, inside the cluster. The API calls the Nereid of the Mandate whose `status.oidc.issuer` equals the person's `iss`, never the Reef's default one, over HTTP to that Nereid's Service, as the presentations Reef does (ADR 0028); the Nereid's NetworkPolicy lets only the API's pods in (ADR 0018), and none is ever a public route of the API. The routes speak of the platform's words, never the provider's: an "owner name", never a "username", so swapping Keycloak for Auth0 changes only that Nereid. A Nereid with no `status.oidc`, as `github`, serves none of them.

| Route | Body | Answers |
| --- | --- | --- |
| `PUT /owner-names/{name}` | `{"issuer", "sub"}`: the person, from a verified token | `200` the name is now (or already was) that account's; `409 NameTaken` another account holds it; `409 OwnerNameSet` the account already holds another owner name, named in `ownerName`; `400 Invalid` outside the owner-name rule; `404 UnknownIssuer` or `UnknownAccount` (an account the Nereid did not make included); `502` the provider refused the write; `503` the Nereid or the provider cannot answer now |
| `POST /sign-ins` | the same person | `200` with `items`, each way to sign in the login offers: `provider`, `name`, `linked`, and either its `account` or the `link` that links it (the parameters of the sign-in and how its answer reads), and `standsAlone: false` on one that is not enough to be the only one left, as a passkey ([spec 0021](../specs/0021-passkeys.md)), and `unnamedSession: true` on the one that began a session whose token names no provider; `404 UnknownIssuer` or `UnknownAccount`; `502` and `503` as above |
| `DELETE /sign-ins/{provider}` | the same person, and `session`, the one that asks | `200` the way is unlinked, its account signs the person in no more, every passkey of the person goes with it, and every other session of the person ends (#3806): `sessions` says `ended`, or `left` when some may be open; `404 NotLinked`; `409 LastSignIn` it is the only one; the rest as `POST /sign-ins` |
| `POST /sessions` | the same person | `200` with `sessions`, how many the person has open; `404`, `502` and `503` as `POST /sign-ins` |
| `DELETE /sessions` | the same person | `200` with `result: deleted` and `sessions`, how many ended: every one, the CLI's too (#4376); `502 SessionsLeft` some may be open; the rest as `POST /sessions` |
| `GET /sign-ups` | none | `200` with `items`, each way a person with an invitation may come in: `provider`, `name`, `verifiesEmail`, whether it proves an e-mail, and `signUp`, whether an account the login has not seen signs up through `POST /sign-ups`; `503` as above |
| `POST /sign-ups` | `{"provider", "issuer"}` | `200` with `location`, where one account the login has not seen signs up, for one request the API vouches for; `404 NotOffered` or `UnknownIssuer`; `502` and `503` as above |

The claim of an owner name is called at accept only, behind a valid invitation, so it is never a way to enumerate names. It makes the name the account's in the provider (a username in Keycloak), whose own uniqueness settles two claims of one name; the owner name itself is recorded by the Nereid's pass once the User exists, since it never changes once recorded. When the Nereid does not answer, accept goes on, and the User with no owner name carries a condition that says why; a person with no verified e-mail is refused instead, since their account may be gone (#3859). A generic discovery of a Reef's routes from `Reef.spec` waits for a third case of the API calling a Nereid.

The ways to sign in (#3797, [spec 0019](../specs/0019-sign-ins.md)) are called for the person of the request's own token, at `GET /v1/me/sign-ins` and `DELETE /v1/me/sign-ins/{provider}` of the Nereus API. A Nereid that serves neither answers `404`, and the portal then shows no card.

**A passkey is a way to sign in, never an identity of the User** (#284): it brings no new `sub`. It belongs to the login Nereid that made it and to that login's host, so it does not follow a swap: the person signs in another way and creates a new one.

Signing out everywhere (#4376) is called for the same person, at `DELETE /v1/me/sessions` of the Nereus API. A Nereid that serves no `/sessions` answers `404`, and the API then says that no session ended.

**A login Nereid may open its tool to an account it has not seen** (#3858, #3859), only when the Nereus API asks. The API asks at `POST /v1/authentication/invitations/sign-in`, after it checked that the link is pending and names no e-mail and no domain, and tells the Nereid nothing of the invitation. It passes the `location` on only when it is under the issuer and carries `client_id` and `request_uri` alone (a pushed request, RFC 9126). A Nereid that serves neither route answers `404`: the invitation's card then names no way, and nobody signs up through it.

**A machine is the one exception to OIDC** (owner, 2026-11-14): a `Machine` of core signs in with a key pair it made itself, and the Nereus API checks its assertion against the public key, with no login Nereid involved, so it holds the same on every installation. [The metrics intake ADR](0025-metrics-intake.md) holds the details.

**The person is a `User` of core, not a `sub`, and no authentication Nereid owns it.** `User` is a kind of `core.getnereus.dev/v1alpha1` (ADR 0009), like `Reef`, `Nereid` and `Mandate`: the person exists in the platform before, and independently of, any authentication Nereid. The platform generates the User's id. An authentication Nereid only links an external identity (its issuer and the token's `sub`) to a User; it never creates, keys or deletes the User, and the User is not keyed by a Nereid's name (the API never names a Nereid):

```yaml
apiVersion: core.getnereus.dev/v1alpha1
kind: User
metadata:
  name: u-7f3k2p
spec:
  name: maria
  email: maria@example.com
  identities:
    - {issuer: "http://localhost:8180/realms/nereus", sub: 3f2a9c1e-...}
    - {issuer: "https://example.us.auth0.com/", sub: "google-oauth2|1088..."}
```

The reason: a company changes its authentication tool far more often than its e-mail domain. Moving from Keycloak to Auth0, or to any other tool, must keep every User, and with it what each person owns. Owners, authorship and team members store the User's id, never a `sub`. Teams belong to the platform, not to the identity provider.

The tests sign in with a real Google account through single sign-on (SSO), brokered by the `keycloak` Nereid and then by an Auth0 one: the same User must come out of both.

**A new `sub` is linked only after an e-mail code.** The first login of any `sub` sends a single-use code to the token's verified e-mail, through a notification Reef whose Nereid can be a real mail server or a local one that writes the message where only an admin can read it. The code never appears in the API response or on the screen of the person logging in. A `sub` is never linked to an existing User because the e-mail matches: whoever controls an IdP that issues that e-mail would take the account. The code is also the way to prove an e-mail a provider does not vouch for (Microsoft's, #3783); it waits for a Nereid that sends mail, and until then such an e-mail is read nowhere.

**Two stand-ins in the first slice of teams and authorization** (owner, 2026-11-15, ADR 0027, spec 0011), until the notification Reef exists:

- **The first identity is linked by the token's verified e-mail.** An administrator creates the User with its e-mail (`nereus user create maria --email maria@example.com`); the first sign-in of a token with `email_verified: true` and that e-mail links its `{issuer, sub}` to the User. It trusts the `email_verified` claim of the instance's own issuer, also when that issuer brokered another identity provider. A token whose e-mail is not verified links nothing, and a second identity on the same User is not linked at all. The e-mail code above replaces it.
- **Or by a bearer invitation alone** (#3859): an invitation that names no e-mail and no domain is accepted by whoever holds its link, so the link is the proof and the token's e-mail is not asked for. The acceptance makes a new User with the token's `{issuer, sub}`; an e-mail the token does not call verified is compared with nothing and stored nowhere.
- **The User's id is the object's name** (`core/users/maria`), not an id the platform generates; `spec.email` is optional, present when a sign-in or an administrator gave it and unique among the Users that have one (`nereus user create` still asks for it), `spec.displayName` optional, and the identities are written only by the Nereus API. A generated id, with the name kept as a field, replaces it.

**The platform's identity towards an external system is a Mandate** (owner, 2026-11-09, #234). A GitHub App is a Mandate of the `github` Nereid: its id and its private key are Mandate parameters, the key a plain secret of the secrets Reef, read by the Nereid through a `SecretBinding` (ADR 0023's pattern). There is no `--vendor` and no `Application` kind: the model of ADR 0011 holds, and the CLI never names an implementation (`cli/tests/test_boundaries.py::test_the_cli_never_names_an_implementation`); `github` appears only in `nereid apply` and `mandate create`:

```bash
nereus secrets create github-app-key --from-env GITHUB_APP_KEY
nereus nereid apply github --reef authentication --reef scm
nereus mandate create github \
  --reef authentication \
  --nereid github \
  --param appId=123456 \
  --param privateKey=github-app-key
```

The `github` Mandate sits next to the login ones and is never the default (owner, 2026-11-10): a `Token` picks it as the only Nereid that mints tokens.

- **The App's status is the Mandate's status:** `Ready`, `NotInstalled`, `InvalidCredentials`, `NotRegistered` (neither `appId` nor `privateKey`: no App yet, run `app-register`, #1291) or `MissingParam` (only one of the two), with the App's installations and the permissions granted (`nereus mandate get github`). There is no `verify` command.
- **A second App is a second Mandate,** chosen with `--mandate` wherever a command needs the platform's identity, or by its `match`; with none, ADR 0017's selection rule among the Mandates that mint tokens.
- **The App has one webhook:** its secret is a Mandate parameter (`webhookSecret`), and its URL points at the scm Reef's receiver, which checks the signature (ADR 0024).
- **Creating the App from a manifest, in the browser,** is an action of the `github` Nereid (ADR 0010, Nereid actions; ADR 0004, the commands a Nereid publishes), not a flag of `mandate create`; the key goes from GitHub to the Nereid, never through the person's machine. The Nereid answers with the App's id and the key's secret name, and the CLI, as the person's client, writes them to the Mandate's `spec` (owner, 2026-11-09): one shape of Mandate for a new App and an existing one, and ADR 0005 holds (#1275).
- **The App stands for this installation of Nereus towards GitHub, not for an org** (owner, 2026-11-10): `app-register` names it `nereus-<installation>`, after the one Installation of the nereus namespace, without repeating the prefix and within GitHub's 34 characters; an installation named `nereus` gives `nereus-<org>`, from `--org`, since GitHub reserves the bare name for the account @nereus (owner, 2026-12-25, #4216); `--name` names it when that name is taken, since a name is unique across GitHub (#1291).
- **One `github` Nereid serves the authentication and the scm Reefs, opt-in:** the `internal-developer-platform` profile does not install it, since it needs an App the person owns.
- **The same App can broker a person's GitHub login** through the keycloak Nereid (#1282); the person stays a User of core.

**A consumer gets a short-lived credential as a `Token`, the Reef's first kind** (owner, 2026-11-09). A person or a Nereid asks it; the Nereid of the Mandate mints an installation token narrowed to one repository and to permissions no wider than the App's, writes it to a Secret in the requester's namespace, and refreshes it before its hour ends while the `Token` exists. A consumer never holds the App's key. The catalog Nereid is the first consumer (#1274); the build (#1070) and the publish copy (#1250) follow.

| Kind | `spec` (the person, or a Nereid as a client) | `status` (the Nereid only) |
|---|---|---|
| `Token` | `repository`, `permissions`, `mandate` (empty: ADR 0017's selection rule) | `observedGeneration`, `conditions`, `mandate`, `secretRef` (namespace and name), `expiresAt` |

```bash
nereus authentication token create catalog \
  --repository example/app \
  --permission contents=read
# ✓ authentication/tokens/catalog created (expires in 1h, mandate github)
```

## Prior art

- OpenID Connect Core 1.0, [Authentication Request](https://openid.net/specs/openid-connect-core-1_0.html#AuthRequest) and [ID Token Validation](https://openid.net/specs/openid-connect-core-1_0.html#IDTokenValidation): `login_hint` is a "hint to the Authorization Server about the login identifier the End-User might use to log in", and the issuer "MUST exactly match the value of the iss (issuer) Claim"; the address of `--email` and the way the API tells one Mandate's token from another's.
- OWASP, [Authentication Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html), "Authentication and Error Messages": "an application should respond (both HTTP and HTML) in a generic manner", whether or not the account exists; the reason the discovery looks at the domain, never at the person.
- Slack, [Set up SAML single sign-on for Slack](https://slack.com/help/articles/203772216-SAML-single-sign-on): "choose whether SSO is required for all members, required for all members excluding guests, or optional"; the shape of an Organization's `requireMandate`.
- GitHub, [Generating an installation access token for a GitHub App](https://docs.github.com/en/apps/creating-github-apps/authenticating-with-a-github-app/generating-an-installation-access-token-for-a-github-app): a token that expires after an hour, narrowed to repositories and permissions, the shape of `Token`.
- GitHub, [Registering a GitHub App from a manifest](https://docs.github.com/en/apps/sharing-github-apps/registering-a-github-app-from-a-manifest): the browser flow and the one-time code exchanged for the App's key.
- Flux, [GitRepository](https://fluxcd.io/flux/components/source/gitrepositories/), and Argo CD, [Private repositories](https://argo-cd.readthedocs.io/en/stable/user-guide/private-repositories/): both reach GitHub with a GitHub App's credential held by the controller, never by the person.

## Consequences

- Swapping Keycloak for Auth0 costs each person one login and one code; nothing they own changes hands, since the User stays in core and only gets one more identity.
- The `User` kind joins core next to the kinds of ADR 0014 (profiles: core is only the engine); the issue that builds it decides its exact fields.
- Each authentication Nereid must deliver a verified e-mail in the access token, under the claim it publishes in `emailClaim` (Auth0 needs a post-login Action for this), but for an account that signed up through a bearer invitation, which may have none.
- Authorization (who is admin, which teams) is the platform's job, outside the identity provider.
- The github Nereid sits next to keycloak, which unblocks #1282 (keycloak brokers a GitHub login through the App) and #91 (the auth0 Nereid). The order of that work: #1313 (several Nereids per Reef and the selection rule), #1314 (the API accepts several issuers, and `requireMandate`), #1315 (identifier-first login by e-mail domain).
- A login by e-mail tells which Nereid an Organization's domain uses, and nothing about a person: the answer is the same for every address of a domain (OWASP A07, user enumeration).
- The authentication Reef gains its first kind, `Token`: it leaves `contracts.REEFS_WITHOUT_KINDS` (#794) when #1274 builds it.
- The order of the work: #1273 (the github Nereid's Mandate proves a GitHub App installed), #1274 (the `Token`), #1275 (the App from a manifest); ADR 0024's Connection follows (#1281).
- OWASP A01 (broken access control: one repository per token, a Secret only in the requester's namespace), A02 (cryptographic failures: the App's key sealed on the client, never outside openbao in clear) and A07 (identification and authentication failures: an hour-long token instead of a personal one) are the categories the platform's identity touches.

## Open questions

- The workload identity of each Nereid towards a cloud (federation, no stored secret) stays with spec 0005 for the cloud Reef; a system that accepts no federation, as a GitHub App, gets a Mandate of this Reef. Whether an Entra ID app registration or a Slack app also becomes a Mandate here waits for its first use.
- **How the Nereid writes a `Token`'s Secret in the requester's namespace.** Recommendation for #1274: a Role on Secrets granted per namespace that asks a `Token`, never a ClusterRole, held by an admission policy to the Secrets the Nereid owns.
- **How a login learns the Project, when a Project has its own Mandate** (the comparator, #1316). A login has no `owner`, and the address's domain leads only to the Organization. Until #1316 decides, `--mandate` is the way.

*Rewritten 2026-10-25 from voice session; raw data in Drive #pontos/raw/2026-10-25.*

*Rewritten 2026-10-26 from order 20261026-0508 (divergence 3 of the idea timeline of 2026-10-25): the User belongs to core, independent of the authentication Nereid; raw data in Drive #pontos/raw/2026-10-25 (voice files 27, 28, 32 and 90).*

*Rewritten 2026-11-09 from the owner's decisions on #927 and #234 (the platform's identity towards an external system is a Mandate of this Reef, the `Token` is its kind; #1280); raw data in Drive `#pontos/raw/2026-11-09/`.*

*Rewritten 2026-11-12 from the owner's decisions of 2026-11-10 (#1311: several Nereids at once, login by e-mail domain, the tokens the API accepts); raw data in Drive `#pontos/raw/2026-11-10/` and `#pontos/raw/2026-10-24/0000-voice-07-platform-landscape-api-groups-controllers.md`.*

*Amended 2026-11-15 from the owner's decisions refining #897 into spec 0011 (decision 4: the first identity linked by verified e-mail, the User's name as its id, both stand-ins; ADR 0027); raw data in Drive `#pontos/raw/2026-11-15/`.*

*Amended 2026-12-16 from the owner's decisions of 2026-12-15 on #3339 (the routes every login Nereid serves, the claim of an owner name first); raw data in Drive `#pontos/raw/2026-12-15/`.*

*Amended 2026-12-23 from the decision on #3857, delegated by the owner (how long the last key set stands while its issuer cannot be read).*

*Amended 2026-12-23 from the design of #3783 (a Microsoft account signs up with an invitation), accepted by the owner on the same day: `spec.email` optional, a first identity from a bearer invitation alone, and the `/sign-ups` routes a login Nereid may offer (#3858, #3859).*

*Amended 2026-12-23 by #3894 (an invitation with no e-mail takes a Google account that is in no list): `signUp` in the answer of `GET /sign-ups`.*

*Amended 2026-12-23 by #3860 (Triton follows the rule of #3857 on an issuer's key set).*

*Amended 2026-12-25 by #4216 (the App's default name for an installation named `nereus`).*
