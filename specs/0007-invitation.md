# 0007. Invitation: a link that lets one person into a team

**Status:** Proposed (2026-10-26); rewritten on 2026-12-10 by #2884 (an Invitation lands in a team and carries no e-mail), for spec 0017 (user onboarding), approach A.

From the owner's voice session of 2026-10-26 (raw data in Drive `#pontos/raw/2026-10-25`, voice files 113 to 119; order 20261026-0610), and the invitation slides of the first PoC's walkthrough deck (found by order 20261026-0042), ported after a public-by-design pass (ADR 0007). Rewritten after the user onboarding journey (spec 0017, #2879): the invitation no longer names a person by e-mail, it lands in a team.

## Intent

A person goes from "I have a link" to "I am in a team of a Project, with the access my team gives", without an administrator typing their e-mail anywhere. One command prints a link; whoever opens it and signs in through single sign-on (SSO) becomes a `User` of core (ADR 0006), created then or reused, and a `Member` of the invitation's team.

The first dive of the first version, a recorded conversation where the owner lets a second person in during the call, stays one of its uses: a link that lives five minutes and an access of two hours (`--invitation-expires 5m --access-expires 2h`).

**Simple on the surface, consistent underneath** (the owner's design principle, voice file 113): the root form `nereus invitation create` is the familiar, welcoming one; underneath, the invitation is a kind of the `authentication` Reef with the same verbs, output and errors as every other noun (ADR 0013).

## What changed from the first version

| The first version (2026-10-26) | Now (spec 0017, #2884) |
|---|---|
| `--to <email>`, an invitation for one e-mail | No e-mail, no `spec.to`: whoever opens the link and signs in accepts it. `--domain` narrows the verified e-mail that may. Since #3122 an optional `--email` (`spec.email`) makes it one person's: only a sign-in of that e-mail accepts it, and `googleSignup=invite` lets that e-mail sign in with Google while it is pending; nothing is sent, and the e-mail is shown whole to who may read the invitation (#3401; spec 0017, "Sign-up follows the instance's setting"). |
| The invitation lets a person into the instance | It lands in one team (`--team`, `--project`, `--organization`); the Organization and the Project follow from the team's owner. |
| `--invitation-expires` defaults to `5m` | `7d`, at most `30d`: a teammate's link travels by chat. `5m` keeps the dive. |
| `--access-expires` defaults to `24h`, written on the User (`spec.accessExpiresAt`) | Opt-in, none by default; it ends the `Member` (`spec.expiresAt`), never the User: an invitation into one team cannot cut a person's other teams. |
| A person who already has a User is refused | They accept: the invitation adds a `Member` for their User. |
| A name per invitation (`dive-01`) | Drawn, `inv-<6>`, unless given: an invitation names no person. |
| The link at `https://<host>/invitations/accept#<token>` | At the API's path on the portal's public host, `https://<portal>/v1/authentication/invitations/accept#<token>`: the routes that reach the API are `/v1`, the well-known documents and `/mcp`, on the portal's host too. The API answers the link's base as `acceptUrl` (the portal Mandate's `publicUrl` and the path, never the token) on create and on a new link, so every client prints the same one (#3334); with no `publicUrl`, the CLI keeps its own API address and prints a `note:` line saying how to set it (on stderr with `--output json` or `yaml`, so stdout stays what a script parses, #3340). A `publicUrl` with a path (`https://portal.example.com/portal`) gives the link at the root of its host: the routes that reach the API answer there. `nereus invitation accept` takes a link on the API's host or on the portal's public host of the instance it is signed in to, which the API names as `portalUrl` at `/.well-known/nereus-configuration` (#3340, open as the rest of that document: the portal's host is public); it asks before the token travels, so a link of another instance is refused naming the host to sign in to. |

## The scene that ends the slice

```bash
# The administrator invites into the team of the Project payments; the
# link goes to one person by chat
nereus invitation create --project payments --position backend

# carla, signed in with a login that has no User yet, accepts it from
# her terminal, pasting the link when asked
nereus login https://nereus.example.com
nereus invitation accept

# She may now do what her team's bindings give
nereus can-i create environment/environments --project payments
```

What `create` prints:

```text
✓ authentication/invitations/inv-7qk2m4 created
team:     payments (on project/acme/payments)
position: backend
link:     https://portal.example.com/v1/authentication/invitations/accept#k7Qp3...
expires:  in 7d (2026-12-17 10:12)
access:   lasting

Send the link to one person: it lets one person in, once. Anyone who has it can use it until then.

Next steps:

  nereus invitation get inv-7qk2m4
  nereus invitation list --project acme/payments
```

What `accept` prints, the link on the portal's host and the CLI signed in to `nereus.example.com`:

```text
✓ you are now in team payments of project/acme/payments, as core/users/carla
user:     core/users/carla created: your User on this Nereus
position: backend
access:   lasting

Next steps:

  nereus whoami
  nereus can-i create environment/environments --project acme/payments
```

The test scene runs it: `test/scene-authorization`, step 8b, invites into the team payments as its tech lead, a person with a login and no User accepts the link with the CLI, and `nereus can-i create environment/environments --project payments` answers yes for her; the same link refuses a second person.

## The commands

The canonical form lives in the Reef (ADR 0013, ADR 0010): `nereus authentication invitation <verb>`. The root form `nereus invitation <verb>` is an alias: the CLI runs exactly the same command, the way `kubectl` aliases do. The commands are the authentication deck's (`docs/specs/cli/reefs/authentication.yaml`, act Invitation).

| Verb | Does |
|---|---|
| `create [<name>]` | Creates the invitation and prints its link, once; the name is drawn when omitted. Fails when the name exists. |
| `accept [<link>]` | Accepts it as the person signed in: their User, made now when they have none (`--name` chooses its name), joins the team. With no link, or `-`, it reads the link from stdin (asked for, not echoed, at a terminal), so the link stays out of the shell's history and the process list. |
| `get <name>` | Shows one: its team, the state (`pending`, `accepted`, `expired`; under a Gate `waiting for approval`, `request rejected` or `request expired`), when it expires, who accepted it and until when their membership lasts. Never the link. |
| `list` | One row per invitation: `NAME`, `TEAM`, `POSITION`, `STATE`, `EXPIRES`, `ACCEPTED BY`; `--project` or `--organization` keeps the ones into teams on that node. |
| `apply`, `delete` | A new link for an invitation nobody accepted (the old one stops working), and revoking one: the invitation's life, #2888. |

The options of `create`:

| Option | Default | Meaning |
|---|---|---|
| `--team <t>` / `--project <p>` / `--organization <o>` | one required | Where the person lands: `--team` a team (with `--project` or `--organization` when two teams share its name), `--project` alone the Project's own team (the team of its name), `--organization` alone the Organization's `administrators` team. |
| `--position <name>` | none | The position on the `Member`. A position a binding of the team names is given only by who may create that binding (#1651). |
| `--domain <d>` | the default Mandate's allowed domains | Only a verified e-mail of this domain may accept; absent, the domains of the authentication Reef's default Mandate (its param `allowedDomains`, comma-separated, spec 0017) narrow it, when it names any: they are copied into `spec.domains` at create, and the acceptance holds those, whatever the Mandate says later. Into an Organization's `administrators` team, an access that expires lasts at most `30d`, and with no domain from either, `--access-expires` is required: an open link there would make anyone who opens it an administrator; one stored anyway is refused at accept too. |
| `--invitation-expires <duration>` | `7d` (at most `30d`) | How long the link works. |
| `--access-expires <duration>` | none (lasting) | How long the membership lasts after accepting. |
| `--dry-run` | | Shows the object that would be created, with `link: <generated on create>`, and changes nothing. |
| `--examples` | | The examples, each with a line saying what it does. |

**Durations follow Go's** ([`time.ParseDuration`](https://pkg.go.dev/time#ParseDuration)), with `d` added: one or more numbers each followed by `s`, `m` (minutes), `h` or `d`, such as `90s`, `30m`, `1h30m`, `2d`. There is no month unit, since `m` already means minutes: thirty days is `30d`. The total must be greater than zero.

The QR code of the first version (segno, `--qr-file`) is left for later: a teammate's link travels by chat, and the portal's screens (#2890) share it with the Web Share API.

## Accepting

1. The link opens a bare page served by the Nereus API at `/v1/authentication/invitations/accept`, which reads the token from the fragment. When the portal Reef has a `publicUrl`, the page sends the browser straight to the portal's accept screen (`/invitations/accept#<token>`, #2890, #3372), drawing nothing. With none, it shows a title, one line and `nereus invitation accept` with a Copy button, in English or Portuguese by the browser's language, and never the link or its token (#3372). The portal's screen shows the invitation from `POST /v1/authentication/invitations/accept/preview` (open, the token in the body) and posts the same token to accept it; its states are the mockup's, `docs/specs/0017-user-onboarding/invitation-accept.html`.
2. The person signs in through the authentication Reef's default Mandate (`nereus login`) and runs `nereus invitation accept`, pasting the link, which posts the token.
3. The API's route `POST /v1/authentication/invitations/accept` takes any valid token, with or without a User (the point is to get one), never a machine's. It checks, in this order: the token's hash matches an invitation; its creator still stands behind it, and so does who gave it its current link (#3865: when `spec.createdBy`, or `spec.renewedBy` since `spec.renewedAt`, names a User that is disabled, was deleted, or was made after that moment, a homonym, every use of the link, the preview and the sign-up's door included, answers the 404 of a link no invitation holds, which says nothing about the creator; nothing is written, so enabling the User gives the link back; `status.linkStopped`, answered and never stored, tells who reads the invitation `creatorDisabled`, `creatorGone`, `renewerDisabled` or `renewerGone`; a new link is refused while the creator is stopped, and replaces who renewed before; the keycloak Nereid leaves the e-mail of such an invitation out of the invited ones; and an invitation with no `createdBy` is unchanged); who gave the link (who renewed it, else who approved it, else its creator) still holds every rule the team gives, asked of the authorization Nereid each time the link is used, with the same 404 when they do not and a 503 when nobody answers; nothing is written, so the role given back gives the link back; one given through the emergency exit (`spec.emergencyExit`), one with no User kept, or an instance with no authorization Reef, asks nobody; it has not expired; nobody else accepted it; the person is not its creator (the User `spec.createdBy` names, refused with 409 Refused and the link still pending, #3372); the token carries a verified e-mail and, with `--domain` (else the Mandate's allowed domains), of that domain; the team still exists (the invitation stores the team's id at creation; a deleted team refuses with "the team of this invitation no longer exists"); the team still sits on the node of `spec.owner`, where the invitation was asked (#4339: a team moved since refuses with 409 Refused, in the preview and the sign-in too, and needs a new invitation).
4. It reuses the User linked to the token's issuer and `sub` (or linked now by its verified e-mail, the rule of spec 0011 decision 4), or creates one: its id generated as its name (ADR 0006, as the User's name in this slice), proposed from the display name (lowercase, hyphens, a numeric suffix on collision) unless `--name` gives it, always a name the keycloak Nereid can give as a username and owner name (3 to 63 characters, starting with a letter; `admin`, `root`, `system`, `nereus` and `nereus-*` reserved; any other refused with that rule, #3316), never a name a `Member` or a binding still names (the new User would inherit what they give); its e-mail the verified token's, never typed; its identity the token's issuer and `sub`. A verified e-mail that another User linked to another sign-in already holds is refused: linking a second sign-in is out of this slice.
5. It claims the invitation, writing `status` with the `resourceVersion` it read, so two people racing for one link cannot both get in; when the claim loses its race or fails, a User made for it is deleted. Then it records `status.memberAddedAt` and adds the `Member` (with the position, and `spec.expiresAt` when the invitation gave an access that expires): recorded first, a `Member` the write may have made and an administrator removed is never written again. An acceptance that stopped after the claim and before `status.memberAddedAt` finishes on the next try by the same person, while the link has not expired, and never over a `Member` that ended. A person already in the team stays as they are; a `Member` past its `spec.expiresAt` counts as absent, and this invitation's replaces it. Accepting again, by the person who accepted, changes nothing and says so while that `Member` is there and active; once it was removed or ended, the link is refused as used: it never brings a person back.

From then on, any client of the API works as that User, with what the team's bindings give. A `Member` past its `spec.expiresAt` gives nothing: the openfga Nereid writes no tuple for it on its next pass, and the API leaves it out of every decision on who is in a team (a caller's teams, who gets an alert, a Session's staff); the lists still show it. A position kept on a `Member` whose `spec.expiresAt` is dropped, extended or revived is asked as giving that position again. Deleting a User deletes their `Member`s first, and a new User (`nereus user create` or an invitation) never takes a name a `Member` or a binding still names.

**Accepting creates the person in core, never in Keycloak** (voice file 116). Core owns users and their linked identities (issuer and subject); an identity provider (Keycloak, Auth0) is a Nereid that only proves "this person is this subject at this provider". Swapping the provider loses no User.

**An identity is never linked to a User that has one by e-mail** (spec 0011). A person who signs in with another account than the one linked gets a second User.

## The objects

`Invitation`, a kind of `authentication.getnereus.dev/v1alpha1` (ADR 0009, `reefs/authentication/invitation.yaml`), cluster-scoped as the `Team` it lands in:

```yaml
apiVersion: authentication.getnereus.dev/v1alpha1
kind: Invitation
metadata:
  name: inv-7qk2m4
spec:
  team: tea-4m8q2x7k1p
  owner: {kind: Project, id: prj-2k9d7q1m3x}
  position: backend
  expiresAt: "2026-12-17T13:12:00Z"
  tokenHash: sha256:9f2c...
  createdBy: ana
status:
  acceptedAt: "2026-12-10T13:15:12Z"
  acceptedBy: carla
```

| Field | Written by | Meaning |
|---|---|---|
| `spec.team` | the API, from the CLI | The team's id (ADR 0039). |
| `spec.owner` | the API | The team's owner: the node the invitation is asked on. |
| `spec.position` | the API, from the CLI | The position on the `Member`; absent for most. |
| `spec.domain` | the API, from the CLI | The domain the verified e-mail must be of; absent for an open invitation. |
| `spec.email` | the API, from the CLI (`--email`, #3122) | The one e-mail that may accept, in lower case; absent for most invitations. Answered whole to who may read the invitation (#3401, until a real protection exists). |
| `spec.domains` | the API, from the Mandate | With no `spec.domain`: the authentication Mandate's `allowedDomains` at create, which the acceptance holds. |
| `spec.expiresAt` | the API, from `--invitation-expires` | When the link stops working. |
| `spec.accessExpires` | the API, from `--access-expires` | The membership's length, as given; absent, it lasts. |
| `spec.tokenHash` | the API | The SHA-256 of the link's token. The token itself is answered once, on create, and stored nowhere. |
| `spec.createdBy` | the API | The User who created it. |
| `spec.renewedBy`, `spec.renewedAt` | the API, on `apply` | The User who gave it its current link, and when (#3865); no `renewedBy` for a caller with no User. |
| `spec.emergencyExit` | the API | Whether who gave the current link passed by the emergency exit, so there is no right of theirs to ask again when the link is used: such a link works until it expires or its giver is disabled. Refused in a request. An Approval's decision keeps the same for its approver. |
| `status.acceptedAt`, `status.acceptedBy`, `status.memberExpiresAt` | the API | The acceptance, written once. |
| `status.linkStopped` | nobody: answered, never stored | Why a pending invitation's link lets no one in (#3865): `creatorDisabled`, `creatorGone`, `renewerDisabled` or `renewerGone`. |
| `status.requestEnded` | nobody: answered, never stored | How the request of one a Gate holds ended without a yes (#4418): `rejected` or `expired`. Never who decided nor their message, which are the Approval's. |

No Nereid serves the kind: the API keeps the objects, spec and status alike, as it keeps the teams reef's (`contracts.KINDS_SOME_NEREIDS_SERVE`). The `Member` of the teams reef gets `spec.expiresAt`, written from `--access-expires` when the invitation is accepted.

## Errors

Every message says what happened and how to fix it (ADR 0012), and shows the commands as the deck does:

```text
$ nereus invitation create --organization acme
✗ an invitation into the administrators team of an Organization needs --domain or --access-expires: an open link there would make anyone who opens it an administrator. Add one, such as --domain example.com

$ nereus invitation create --project payments --access-expires 1mo
✗ --access-expires 1mo is not a duration. Use numbers with s, m (minutes), h or d, such as 30m, 2h or 30d; there is no month unit.

$ nereus invitation accept
Paste the invitation link:
✗ this invitation was accepted already: each link lets one person in. Ask whoever invited you for a new invitation.

$ nereus invitation accept            # as the invitation's creator
Paste the invitation link:
✗ you created this invitation: send the link to the person it is for
```

On accepting, an expired invitation says so and asks for a new one; a token that matches none says it was mistyped or deleted; an e-mail outside `--domain` is refused without naming the domain; a deleted team says so.

## From the first PoC

| The first PoC | This slice |
|---|---|
| `platform authentication invite create` | `nereus authentication invitation create`, with the root alias `nereus invitation create`; the noun `invitation` was decided on 2026-10-22. |
| `--expires` (the invite), `--access-for` (the guest's access) | `--invitation-expires` (default `7d`), `--access-expires` (opt-in). |
| `--guest <email>`, a nominal invitation | Gone: an invitation names no person; `--domain` narrows who may accept. |
| `--organization`, `--project` | Where the person lands, through the team. |
| SSO plus the verified e-mail as the real gate | Kept: the invitation says where you go; SSO says who you are. |
| `invite delete`: closes the door, expels nobody | Kept for #2888. |
| `--max-uses`, `--type email`, a directory target (an OU, a group) | Left out: one invitation lets one person in. |
| The evaluation licence, its waiting queue and `license get` | Parked as an idea (below). |

## Out of this slice

- **Sending the invitation by e-mail.** A link goes by chat or a share sheet; e-mail delivery comes through a notification Reef, and only if it is easy (voice file 118).
- **Signing in from the browser on the accept page:** the portal's accept screen (#2890), where the bare page sends the browser.
- **The invitation's life:** `apply` (a new link), `delete` (revoke), the expired case on the screens (#2888).
- **The QR code** and `--qr-file`.
- **Evaluation licences with a waiting queue** (voice files 118, 119): kept as an idea, back when the sales demo is built.
- **`--max-uses`** and invitations for many people at once.
- **Linking a second identity** to a User.

## Security and quality attributes

Under the lens of the [OWASP Top 10:2025](https://owasp.org/Top10/2025/), this slice touches:

- **A01 Broken Access Control.** The API checks every condition when accepting, not the page: the token, the expiration, single use (the `resourceVersion` write), the domain, the team. Creating an invitation is asked as `authentication:invitations:create` and `teams:members:create` at the team's owner (never less than writing the Member it produces), and a position a binding names as creating that binding. The membership ends on the server, at the `Member`'s `spec.expiresAt`, whatever the client holds.
- **A04 Cryptographic Failures.** The token has 256 random bits (`secrets.token_urlsafe(32)`); only its SHA-256 is stored and compared in constant time, so reading the object does not reveal a link that works. It travels in the URL's fragment ([RFC 3986, section 3.5](https://datatracker.ietf.org/doc/html/rfc3986#section-3.5)), which browsers do not send in the request line, so it stays out of access logs and proxies. The accept page fetches nothing, runs only its own script (a CSP with its hash) and sends no referrer.
- **A06 Insecure Design.** An invitation with no e-mail is a bearer link: one use, an expiry with a maximum, the inviter sees who accepted, `--domain` (or the Mandate's allowed domains) narrows it, an open link into an Organization's `administrators` is refused and an access there lasts at most `30d`.
- **A07 Authentication Failures.** No identity is linked to a User that already has one; a new User comes only with a verified e-mail. Keycloak may sign in anyone, but a login with no User has no permission (spec 0011, decision 3), and accepting is the only thing it may do here.
- **A09 Security Logging and Alerting Failures.** The API logs each acceptance and each refusal with its reason and the identity's subject, never the token; each acceptance is in the audit trail, requested then its outcome, as the person signed in, with the invitation, the User (made or reused) and the Member; an Event per create, new link, refusal and delete comes with #2888.

Fitness functions of the slice: unit tests of the duration rule, of the checks in the acceptance order above, of the single-use race, of an expired `Member` giving no tuple, and of the alias running the canonical command (`api/test_invitation_routes.py`, `cli/tests/test_invitation_commands.py`, `controllers/openfga/test_tuples.py`); the `test/scene-authorization` step above.

## Open questions

- Is `--access-expires` on the `Member` enough, or should a team's binding carry its own end?
- Should the accept page show the team and the inviter before signing in (a preview route that reads an invitation by its token), as spec 0017's accept screen does?

## Learn more

- **Spec 0017 (user onboarding)**, sections "The invitation lands in a team", "Accepting by a person who already has a User" and "Who runs the acceptance".
- **The two expirations and "closes the door, expels nobody"** come from the first PoC's walkthrough deck (2026-10-22).
- **Durations:** Go's [`time.ParseDuration`](https://pkg.go.dev/time#ParseDuration), whose units are `ns`, `us`, `ms`, `s`, `m` and `h`; this slice keeps `s`, `m` and `h` and adds `d`.
- **Identity brokering:** [Keycloak, Server Administration Guide](https://www.keycloak.org/docs/latest/server_admin/index.html), where Keycloak brokers an external identity provider such as Google.
- **Security categories:** [OWASP Top 10:2025](https://owasp.org/Top10/2025/).
