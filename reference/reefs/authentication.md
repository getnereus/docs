# The authentication Reef

Who the person is, and who the platform is towards the systems it acts on.

## Commands

- [`nereus login`](../../specs/cli/reefs/authentication.html#login) The browser opens, and the login comes back to the terminal
- [`nereus login`](../../specs/cli/reefs/authentication.html#login-device) A machine with no browser logs in from another device
- [`nereus login`](../../specs/cli/reefs/authentication.html#login-initial-admin) A new instance has one obvious way in: its initial admin
- [`nereus login`](../../specs/cli/reefs/authentication.html#login-refresh) A new token without the browser, with the groups read again
- [`nereus logout`](../../specs/cli/reefs/authentication.html#logout) Logging out ends the session at the identity provider too
- [`nereus logout`](../../specs/cli/reefs/authentication.html#logout-all) One command ends every session of yours in Nereus, on every device
- [`nereus whoami`](../../specs/cli/reefs/authentication.html#whoami) The Nereus API says who you are
- [`nereus whoami`](../../specs/cli/reefs/authentication.html#whoami-organizations) whoami lists your Organizations, or says you have none yet
- [`nereus authentication app-register`](../../specs/cli/reefs/authentication.html#app-register) With no App yet, the Nereid creates it in the browser
- [`nereus authentication token create catalog`](../../specs/cli/reefs/authentication.html#token-create) A Token lends one repository for an hour
- [`nereus authentication token create source`](../../specs/cli/reefs/authentication.html#token-create-workload) One Workload reads a token as one file, renewed every hour
- [`nereus authentication token create source`](../../specs/cli/reefs/authentication.html#token-create-variable) As a variable, each renewal restarts the Workload: every hour
- [`nereus authentication token apply`](../../specs/cli/reefs/authentication.html#token-apply) apply changes a Token from its file
- [`nereus authentication token list`](../../specs/cli/reefs/authentication.html#token-list) list shows each Token, never its value
- [`nereus invitation create`](../../specs/cli/reefs/authentication.html#invitation-create) An invitation is a link into one team, and names no one
- [`nereus invitation accept`](../../specs/cli/reefs/authentication.html#invitation-accept) Accepting makes the User, and puts it in the team
- [`nereus invitation list`](../../specs/cli/reefs/authentication.html#invitation-list) list and get show who accepted, never the link
- [`nereus invitation create`](../../specs/cli/reefs/authentication.html#invitation-ambiguous) A team name held twice asks for its owner
- [`nereus invitation accept`](../../specs/cli/reefs/authentication.html#invitation-accept-member) A person who has a User joins one more team
- [`nereus invitation accept`](../../specs/cli/reefs/authentication.html#invitation-accept-refused) An expired or revoked link lets no one in
- [`nereus invitation list`](../../specs/cli/reefs/authentication.html#invitation-life) The list offers a new link or a revoke
- [`nereus invitation apply inv-1ab2cd`](../../specs/cli/reefs/authentication.html#invitation-apply) apply gives an expired invitation a new link
- [`nereus invitation delete inv-5rw8ne`](../../specs/cli/reefs/authentication.html#invitation-delete) delete revokes an invitation, and its link stops at once

## Examples

### login

Authorization code with PKCE, on a listener of 127.0.0.1.

```bash
nereus login
```

``` { .text .output title="output" }
Opening https://auth.example.com/realms/nereus/protocol/openid-connect/auth?... in the browser.
logged in as ana-silva (nereus-users), issuer https://auth.example.com/realms/nereus

Next steps:

  nereus whoami
  https://portal.example.com/#/profile/sign-in   (link another way to sign in, optional)
```

### login-device

The device grant: open the page elsewhere and type the code.

```bash
nereus login \
  --use-device-code
```

``` { .text .output title="output" }
Open https://auth.example.com/realms/nereus/device and enter ABCD-EFGH (expires in 10 minutes).
logged in as ana-silva (nereus-users), issuer https://auth.example.com/realms/nereus

Next steps:

  nereus whoami
  https://portal.example.com/#/profile/sign-in   (link another way to sign in, optional)
```

### login-initial-admin

The password goes to the clipboard, never to the terminal.

```bash
nereus login \
  --initial-admin
```

``` { .text .output title="output" }
The initial admin's password is in your clipboard (user nereus). Paste it on the login page.
Opening https://auth.example.com/realms/nereus/protocol/openid-connect/auth?... in the browser.
logged in as nereus (nereus-admins), issuer https://auth.example.com/realms/nereus

Next steps:

  nereus whoami
```

### login-refresh

Renew the session, so a group joined since the last login shows.

```bash
nereus login \
  --refresh
```

``` { .text .output title="output" }
token refreshed for ana-silva, valid until 14:05
```

### logout

Revoke the session, then delete the credentials.

```bash
nereus logout
```

``` { .text .output title="output" }
logged out nereus@example.com: session revoked, ~/.config/nereus/credentials deleted
```

### logout-all

How many sessions would end; none does.

```bash
nereus logout \
  --all \
  --dry-run
```

``` { .text .output title="output" }
would sign out everywhere: 4 sessions would end, ~/.config/nereus/credentials would be deleted
```

### whoami

GET /v1/me with the token of nereus login.

```bash
nereus whoami
```

``` { .text .output title="output" }
ana-silva (nereus-admins, nereus-users)
```

### whoami-organizations

A User in two teams of one Organization.

```bash
nereus whoami
```

``` { .text .output title="output" }
ana-silva (nereus-users)
User: core/users/ana
Organizations: acme (teams administrators as owner, web)
```

A User in no team yet, with no role that creates an Organization.

```bash
nereus whoami
```

``` { .text .output title="output" }
bruno (nereus-users)
User: core/users/bruno
Organizations: none yet

You belong to no Organization, and no role of yours creates one: pass your User name, bruno, to an administrator, who adds you to a team.

Next steps:

  nereus status
```

A binding gives the User create on tenancy/organizations.

```bash
nereus whoami
```

``` { .text .output title="output" }
carla (nereus-users)
User: core/users/carla
Organizations: none yet

You belong to no Organization, and you may create one.

Next steps:

  nereus org create <name>
```

### app-register

An action the github Nereid publishes under the Reef.

```bash
nereus authentication app-register \
  --mandate team \
  --org example-team
```

``` { .text .output title="output" }
→ opening the browser to create the GitHub App "nereus-prod"
✓ secrets/team-app-key stored by the Nereid (the key never reaches this machine)
✓ secrets/team-webhook-secret and secrets/team-oauth-client stored by the Nereid
✓ core/mandates/team configured (appId 900001, privateKey team-app-key, webhookSecret team-webhook-secret)

Next steps:

  Install it on the org: https://github.com/apps/nereus-prod/installations/new
  nereus mandate get team
```

### token-create

A token to read one repository, from the default Mandate.

```bash
nereus authentication token create catalog \
  --repository example/app \
  --permission contents=read
```

``` { .text .output title="output" }
✓ authentication/tokens/catalog created (expires in 1h, mandate github)

Next steps:

  nereus authentication token get catalog
```

### token-create-workload

The Workload hello, in the Environment dev, reads one repository.

```bash
nereus authentication token create source \
  --repository example/app \
  --permission contents=read \
  --workload hello \
  --environment dev
```

``` { .text .output title="output" }
✓ authentication/tokens/hello@dev/source created
  hello@dev reads its files in $SERVICE_BINDING_ROOT/source: token
  hello@dev restarts once to get the files.
  A new credential replaces the files; nothing restarts.

Next steps:

  nereus authentication token get source --workload hello --environment dev
```

In the portal it is **New token**, on the Authentication screen, under **Security**: it asks for the name, the repository, the permissions, the Workload and the Environment, and shows this command. Who may not create one sees no button.

A new token replaces the file every hour, and nothing restarts. A token already read works until its hour ends, also after a delete.

The Mandate's `allow` names `nereus-system` for these tokens, as in `--param allow=nereus-system:example/app:contents=read`. That entry is for every token given to any Workload, in every Environment, and for the platform's own: it cannot name one Workload.

### token-create-variable

The same token as the variable GITHUB_TOKEN.

```bash
nereus authentication token create source \
  --repository example/app \
  --permission contents=read \
  --workload hello \
  --environment dev \
  --variable GITHUB_TOKEN=token
```

``` { .text .output title="output" }
✓ authentication/tokens/hello@dev/source created
  hello@dev reads 1 variable: GITHUB_TOKEN
  hello@dev restarts once to get the variable.
  A new value restarts hello@dev.

Next steps:

  nereus authentication token get source --workload hello --environment dev
```

A token is renewed every hour, and each renewal restarts the Workload. The file is replaced with no restart.

### token-apply

The file is what token get --output yaml prints, edited.

```bash
nereus authentication token apply \
  --from-file token.yaml
```

``` { .text .output title="output" }
authentication/tokens/catalog configured
! authentication/tokens/catalog changed: contents=read -> write

Next steps:

  nereus authentication token get catalog
```

What a file with other permissions would change, changing nothing.

```bash
nereus authentication token apply \
  --from-file token.yaml \
  --dry-run
```

``` { .text .output title="output" }
authentication/tokens/catalog would be configured
! authentication/tokens/catalog would change: contents=read -> write, packages=write removed
Nothing changed (--dry-run).
```

### token-list

Every Token.

```bash
nereus authentication token list
```

``` { .text .output title="output" }
TOKEN    NAMESPACE      REPOSITORY   PERMISSIONS    MANDATE  EXPIRES  STATUS
catalog  nereus-system  example/app  contents=read  github   1h       Ready
source   hello@dev      example/app  contents=read  github   52m      Ready
```

The portal lists these Tokens under **Security**, in **Authentication**, the platform's own and those given to a Workload. An opened one says what it reaches, when it expires and why it is not Ready, never its value.

One given to a Workload says `hello@dev` to who may see that Workload and that Environment, and to anyone else only that it is given. **New token** makes one. It never changes: who may deletes it.

One of the platform's own is made here, and edited and deleted there too. Opened, it also names the Secret that holds it. One of another namespace is not in the portal: `--namespace` lists it here.

### invitation-create

Into the team of the Project payments, as a backend member: the link goes to one person.

```bash
nereus invitation create \
  --project payments \
  --position backend
```

``` { .text .output title="output" }
✓ authentication/invitations/inv-7qk2m4 created: accepted with Google or Microsoft by whoever holds the link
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

### invitation-accept

Signed in with a login that has no User yet: the link, pasted when asked, makes one from the verified token.

```bash
nereus invitation accept
```

``` { .text .output title="output" }
Paste the invitation link:
✓ you are now in team payments of project/acme/payments, as core/users/carla
user:     core/users/carla created: your User on this Nereus
position: backend
access:   lasting

Next steps:

  nereus whoami
  nereus can-i create environment/environments --project acme/payments
```

### invitation-list

The invitations into the teams of the Project payments.

```bash
nereus invitation list \
  --project payments
```

``` { .text .output title="output" }
NAME        TEAM             POSITION  STATE                 EXPIRES  ACCEPTED BY
inv-3hx9pa  payments-oncall            pending               in 5m
inv-7qk2m4  payments         backend   accepted                       carla
inv-9cx2ka  payments                   waiting for approval  in 7d
inv-x4w8tn  payments                   request rejected      in 5d

Next steps:

  nereus invitation delete inv-x4w8tn   # its request was rejected: invite again
```

### invitation-ambiguous

Two Projects each have a team named payments.

```bash
nereus invitation create \
  --team payments
```

``` { .text .output title="output" }
✗ 2 teams are named payments: on project/acme/web and on project/example/shop. Name its owner with:
  nereus invitation create --team payments --project <project>
  Nothing was changed.
```

### invitation-accept-member

ana, already in payments, accepts the link of the on-call team.

```bash
nereus invitation accept
```

``` { .text .output title="output" }
Paste the invitation link:
✓ you are now in team payments-oncall of project/acme/payments, as core/users/ana
access:   until in 2h (2026-12-10 12:14)

Next steps:

  nereus whoami
  nereus can-i create environment/environments --project acme/payments
```

### invitation-accept-refused

Past its expiry.

```bash
nereus invitation accept
```

``` { .text .output title="output" }
Paste the invitation link:
✗ this invitation expired at 2026-12-10T10:17:00Z. Ask whoever invited you for a new invitation. Nothing was changed.
```

### invitation-life

Every invitation into the teams of the Project payments, expired ones included.

```bash
nereus invitation list \
  --project payments
```

``` { .text .output title="output" }
NAME        TEAM             POSITION  STATE     EXPIRES  ACCEPTED BY
inv-5rw8ne  payments                   pending   in 7d
inv-3hx9pa  payments-oncall            accepted           ana
inv-7qk2m4  payments         backend   accepted           carla
inv-1ab2cd  payments                   expired   2d ago

Next steps:

  nereus invitation apply inv-1ab2cd    # a new link for the expired one
  nereus invitation delete inv-5rw8ne   # revoke it
```

### invitation-apply

The same team and position, a new token and a new expiry.

```bash
nereus invitation apply inv-1ab2cd
```

``` { .text .output title="output" }
✓ authentication/invitations/inv-1ab2cd configured
team:     payments (on project/acme/payments)
link:     https://portal.example.com/v1/authentication/invitations/accept#Hn4vR...
expires:  in 7d (2026-12-17 10:20)
access:   lasting

The old link no longer works. Send this one to one person: it lets one person in, once.

Next steps:

  nereus invitation get inv-1ab2cd
```

### invitation-delete

A pending invitation sent to the wrong chat.

```bash
nereus invitation delete inv-5rw8ne
```

``` { .text .output title="output" }
✓ authentication/invitations/inv-5rw8ne deleted

Next steps:

  nereus invitation list --project acme/payments
```
