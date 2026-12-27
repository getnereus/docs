# The authorization Reef

Every command of the first slice: Users, teams, roles and bindings, and who may do what.

## Commands

- [`nereus reef apply authorization`](../../specs/cli/reefs/authorization.html#reef-apply) The authorization Reef brings roles and bindings
- [`nereus profile describe internal-developer-platform`](../../specs/cli/reefs/authorization.html#nereid-apply) openfga answers who may do what
- [`nereus user create ana`](../../specs/cli/reefs/authorization.html#user-create) A person is one User, whatever the login
- [`nereus user list`](../../specs/cli/reefs/authorization.html#user-list) Every User, and how many external accounts each has
- [`nereus user update ana`](../../specs/cli/reefs/authorization.html#user-update) Change only what you give, keep the rest
- [`nereus user disable bruno`](../../specs/cli/reefs/authorization.html#user-disable) Disable a User, and keep its teams and access
- [`nereus user enable bruno`](../../specs/cli/reefs/authorization.html#user-enable) Enable a User, with everything it had
- [`nereus machine create owner-laptop`](../../specs/cli/reefs/authorization.html#machine-create) A machine is a key pair its person registers
- [`nereus machine create shop-prometheus`](../../specs/cli/reefs/authorization.html#machine-create-rsa) An RSA key, for a client that signs only with RSA
- [`nereus machine list`](../../specs/cli/reefs/authorization.html#machine-list) Every machine, and the User who answers for it
- [`nereus authorization role list`](../../specs/cli/reefs/authorization.html#role-list) Four built-in roles, two examples to edit
- [`nereus authorization role get team-lead`](../../specs/cli/reefs/authorization.html#role-get) A role is a list of rules: Reef, kinds, verbs
- [`nereus authorization role create release-manager`](../../specs/cli/reefs/authorization.html#role-create) A new role takes the words the CLI already uses
- [`nereus authorization role delete administrator`](../../specs/cli/reefs/authorization.html#role-delete) The administrator role cannot be deleted
- [`nereus authorization binding create payments-developers`](../../specs/cli/reefs/authorization.html#binding-team) A binding gives a role to a team on a node
- [`nereus authorization binding create payments-leads`](../../specs/cli/reefs/authorization.html#binding-position) A position narrows the binding to the tech lead
- [`nereus authorization binding create ci-staging`](../../specs/cli/reefs/authorization.html#binding-environment) A binding at one Environment ends with it
- [`nereus authorization binding list`](../../specs/cli/reefs/authorization.html#binding-list) Every binding of a node, and who it reaches
- [`nereus authorization binding create bruno-releases`](../../specs/cli/reefs/authorization.html#binding-wider) Nobody gives more than they have
- [`nereus authorization binding delete ana-administrator`](../../specs/cli/reefs/authorization.html#binding-last-administrator) The last administrator stays
- [`nereus authorization can-i create environment/environments`](../../specs/cli/reefs/authorization.html#can-i-yes) Ana asks, and the answer names the binding
- [`nereus authorization can-i create environment/environments`](../../specs/cli/reefs/authorization.html#can-i-no) Bruno may not, and the answer says why
- [`nereus can-i create build/builds`](../../specs/cli/reefs/authorization.html#can-i-shortcut) The shortcut asks the same question
- [`nereus authorization can-i drive presentations/sessions/platform-day`](../../specs/cli/reefs/authorization.html#can-i-drive) Presenting is a right: a Session's speakers drive it
- [`nereus authorization can-i assist presentations/sessions/platform-day`](../../specs/cli/reefs/authorization.html#can-i-assist) The staff assists a Session, and never drives it
- [`nereus environment create staging`](../../specs/cli/reefs/authorization.html#enforce-denied) Bruno's environment is refused, politely
- [`nereus environment create staging`](../../specs/cli/reefs/authorization.html#enforce-allowed) Ana's environment is created
- [`nereus messaging reader create audit-feed`](../../specs/cli/reefs/authorization.html#enforce-namespace) A write into a namespace is asked at the namespace's owner too
- [`nereus teams member delete ana`](../../specs/cli/reefs/authorization.html#leave-team) [planned #1307] Leaving the team removes the access
- [`nereus environment list`](../../specs/cli/reefs/authorization.html#fail-closed) Without openfga, everything closes
- [`nereus authorization gate create payments-environments`](../../specs/cli/reefs/authorization.html#gate-create) A Gate says which requests wait, and for whom
- [`nereus environment create staging`](../../specs/cli/reefs/authorization.html#create-held) [planned #2119] The object exists at once, and stands Pending
- [`nereus authorization approval list`](../../specs/cli/reefs/authorization.html#approval-list) The approver sees what waits for a decision
- [`nereus authorization approval approve staging-create-7f3a`](../../specs/cli/reefs/authorization.html#approval-approve) Approving lifts the hold, and the Nereid provisions
- [`nereus authorization approval reject staging-create-7f3a`](../../specs/cli/reefs/authorization.html#approval-reject) Rejecting keeps the history, and provisions nothing
- [`nereus authorization approval get staging-create-7f3a`](../../specs/cli/reefs/authorization.html#approval-watch) Watch follows a request to its outcome
- [`nereus authorization can-i create environment/environments`](../../specs/cli/reefs/authorization.html#can-i-may-ask) No, but Bruno may ask

## Examples

### reef-apply

The kinds of the Reef.

```bash
nereus reef apply authorization
```

``` { .text .output title="output" }
✓ core/reefs/authorization created (authorization.getnereus.dev/v1alpha1: bindings, roles)

Next steps:

  nereus nereid apply openfga --reef authorization
```

### nereid-apply

The profile internal-developer-platform installs the Nereid and its default Mandate (an excerpt).

```bash
nereus profile describe internal-developer-platform
```

``` { .text .output title="output" }
NEREID           REEF            MANDATE                    REQUIRED BY
openfga          authorization   openfga (default)          -
```

### user-create

The tech lead.

```bash
nereus user create ana \
  --email ana@example.com
```

``` { .text .output title="output" }
✓ core/users/ana created
```

### user-list

The people of this instance.

```bash
nereus user list
```

``` { .text .output title="output" }
NAME   EMAIL              STATUS  IDENTITIES  AGE
ana    ana@example.com    active  2           2m
bruno  bruno@example.com  active  0           1m
```

### user-update

Ana's full name.

```bash
nereus user update ana \
  --display-name 'Ana Souza'
```

``` { .text .output title="output" }
✓ core/users/ana updated
```

### user-disable

Bruno leaves for a while.

```bash
nereus user disable bruno
```

``` { .text .output title="output" }
✓ core/users/bruno disabled: cannot sign in; teams and access stay
  2 pending invitations bruno made or renewed no longer let anybody in: inv-3hx9pa, inv-7qk2m4
```

### user-enable

Bruno is back.

```bash
nereus user enable bruno
```

``` { .text .output title="output" }
✓ core/users/bruno enabled
```

### machine-create

Ana registers her laptop: the private key stays on it.

```bash
nereus machine create owner-laptop
```

``` { .text .output title="output" }
✓ core/machines/owner-laptop created (key 3f9a1c0b7d2e4a68)

The private key is at <key file>, mode 0600, and never leaves this machine.

Next steps:

  nereus machine get owner-laptop
```

### machine-create-rsa

Ana registers a machine for Prometheus.

```bash
nereus machine create shop-prometheus \
  --key-type rsa
```

``` { .text .output title="output" }
✓ core/machines/shop-prometheus created (key 8c41e07ad95b2f36)

The private key is at <key file>, mode 0600, and never leaves this machine.

Next steps:

  nereus machine get shop-prometheus
```

### machine-list

The machines of this instance.

```bash
nereus machine list
```

``` { .text .output title="output" }
NAME             USER  KEY               TYPE     AGE
owner-laptop     ana   3f9a1c0b7d2e4a68  ed25519  5m
shop-prometheus  ana   8c41e07ad95b2f36  rsa      1m
```

### role-list

The roles of this instance.

```bash
nereus authorization role list
```

``` { .text .output title="output" }
NAME                  RULES                                                             BUILT IN
administrator         *:*:* and 1 more                                                  yes
developer             environment:environments:list,get,create,apply,delete and 5 more  -
environment-deployer  environment:environments:deploy                                   -
requester             *:*:list,get and 1 more                                           -
team-lead             environment:environments:list,get,create,apply,delete and 7 more  -
viewer                *:*:list,get                                                      -
```

### role-get

What a team lead may do.

```bash
nereus authorization role get team-lead
```

``` { .text .output title="output" }
team-lead: 8 rules
REEF            KINDS          VERBS
environment     environments   list,get,create,apply,delete
build           builds         list,get,create,apply,delete
delivery        deliveries     list,get,create,apply,delete,deploy
release         releases       list,get,create,apply,delete
tenancy         projects       list,get
teams           teams,members  list,get
teams           members        create,delete
authentication  invitations    *
```

### role-create

A role of this instance's own.

```bash
nereus authorization role create release-manager \
  --rule release:releases:create,apply,delete
```

``` { .text .output title="output" }
✓ authorization/roles/release-manager created

Next steps:

  nereus authorization binding create <name> --role release-manager --team <team> --project <project>
```

### role-delete

No one locks the instance out.

```bash
nereus authorization role delete administrator
```

``` { .text .output title="output" }
✗ authorization/roles/administrator is built in: it cannot be changed or deleted. To see who holds it, run:
  nereus authorization binding list --role administrator
  Nothing was changed.
```

### binding-team

Everyone in the team is a developer of the Project.

```bash
nereus authorization binding create payments-developers \
  --role developer \
  --team payments \
  --project payments
```

``` { .text .output title="output" }
✓ authorization/bindings/payments-developers created

Next steps:

  nereus authorization binding list --project payments
```

### binding-position

Only who holds the position.

```bash
nereus authorization binding create payments-leads \
  --role team-lead \
  --team payments \
  --position tech-lead \
  --project payments
```

``` { .text .output title="output" }
✓ authorization/bindings/payments-leads created

Next steps:

  nereus authorization binding list --project payments
```

### binding-environment

Ana lets her machine ci deploy into staging, and nowhere else.

```bash
nereus authorization binding create ci-staging \
  --role environment-deployer \
  --machine ci \
  --owner environment/staging
```

``` { .text .output title="output" }
✓ authorization/bindings/ci-staging created

Next steps:

  nereus authorization binding list --owner environment/staging
```

### binding-list

Who may do what on the Project.

```bash
nereus authorization binding list \
  --project payments
```

``` { .text .output title="output" }
NAME                 SUBJECT                  ROLE       ORGANIZATION  PROJECT
payments-developers  team/payments            developer  example       payments
payments-leads       team/payments/tech-lead  team-lead  example       payments
```

### binding-wider

Ana may bind roles on payments, and does not delete releases there.

```bash
nereus authorization binding create bruno-releases \
  --role release-manager \
  --user bruno \
  --owner project/payments
```

``` { .text .output title="output" }
✗ authorization/bindings/bruno-releases: user ana does not hold release:releases:delete at project/example/payments, so role release-manager cannot be given there: a person never gives more than they have. To see what ana may do, run:
  nereus authorization can-i delete release/releases --owner project/example/payments
  Nothing was changed.
```

### binding-last-administrator

The only binding that gives the platform an administrator; on a kubeconfig, with no API to ask, it is deleted.

```bash
nereus authorization binding delete ana-administrator
```

``` { .text .output title="output" }
✗ authorization/bindings/ana-administrator: no other User that has signed in and is not disabled administers the platform, and it always keeps one. Give the role administrator to another User, who signs in once, first:
  nereus authorization binding create <name> --role administrator --user <user>
  Nothing was changed.
```

### can-i-yes

Signed in as ana: with no --user, the question is about the caller.

```bash
nereus authorization can-i create environment/environments \
  --project payments
```

``` { .text .output title="output" }
yes: authorization/bindings/payments-leads gives team-lead to team/payments/tech-lead at project/payments
```

### can-i-no

About someone else.

```bash
nereus authorization can-i create environment/environments \
  --project payments \
  --user bruno
```

``` { .text .output title="output" }
no: no binding gives bruno create on environment/environments at project/payments

Next steps:

  nereus authorization binding list --project payments
```

### can-i-shortcut

Signed in as bruno: a developer creates builds.

```bash
nereus can-i create build/builds \
  --project payments
```

``` { .text .output title="output" }
yes: authorization/bindings/payments-developers gives developer to team/payments at project/payments
```

### can-i-drive

Ana is a speaker of platform-day.

```bash
nereus authorization can-i drive presentations/sessions/platform-day \
  --user ana
```

``` { .text .output title="output" }
yes: ana is a speaker of platform-day
```

### can-i-assist

Carla is on the staff team of platform-day.

```bash
nereus authorization can-i assist presentations/sessions/platform-day \
  --user carla
```

``` { .text .output title="output" }
yes: carla is on the staff of platform-day (team stage-2-staff)
```

### enforce-denied

Signed in as bruno.

```bash
nereus environment create staging \
  --project payments
```

``` { .text .output title="output" }
✗ environment/environments/staging: bruno may not create environment/environments at project/payments. To see who may, run:
  nereus authorization binding list --project payments
  Nothing was changed.
```

### enforce-allowed

Signed in as ana, the tech lead.

```bash
nereus environment create staging \
  --project payments
```

``` { .text .output title="output" }
✓ environment/environments/staging created (mandate: vcluster, nereid: vcluster)

Next steps:

  nereus environment get staging --watch
```

### enforce-namespace

Signed in as ana: a right on the Topic, none on project/payments, which owns apps.

```bash
nereus messaging reader create audit-feed \
  --topic events-secrets \
  --namespace apps
```

``` { .text .output title="output" }
✗ ana may not create messaging/readers in namespace apps: it belongs to project/payments.
  To see who may, run: nereus authorization binding list --project payments
```

### leave-team

Ana leaves the team.

```bash
nereus teams member delete ana \
  --team payments
```

``` { .text .output title="output" }
✓ teams/teams/payments/members/ana deleted
```

### fail-closed

A read while the Nereid does not answer.

```bash
nereus environment list
```

``` { .text .output title="output" }
✗ authorization does not answer (nereid: openfga): nothing is allowed until it is back. To see what is down, run:
  nereus doctor
  Nothing was changed.
```

### gate-create

Requests to create an Environment in payments wait for an approver.

```bash
nereus authorization gate create payments-environments \
  --reef environment \
  --kinds environments \
  --verbs create \
  --approvers team/payments/tech-lead \
  --project payments
```

``` { .text .output title="output" }
✓ authorization/gates/payments-environments created

Next steps:

  nereus authorization gate list
```

### create-held

A dry run says whose approval it would wait for, and writes nothing.

```bash
nereus environment create staging \
  --project payments \
  --dry-run
```

``` { .text .output title="output" }
would wait for approval: authorization/gates/payments-environments, approvers team/payments/tech-lead
environment/environments/staging would be created (mandate: vcluster, nereid: vcluster).
Nothing changed (--dry-run).
```

### approval-list

Every held request has one Approval.

```bash
nereus authorization approval list
```

``` { .text .output title="output" }
NAME                 TARGET                            VERB    REQUESTED BY  NEREID                   PHASE    AGE
staging-create-7f3a  environment/environments/staging  create  bruno         reference-authorization  Pending  2m
```

### approval-approve

Ana, of the tech lead team, decides.

```bash
nereus authorization approval approve staging-create-7f3a \
  --reason "sprint demo"
```

``` { .text .output title="output" }
✓ authorization/approvals/staging-create-7f3a approved; environment/environments/staging released
```

### approval-reject

Or the approver says no, with the reason.

```bash
nereus authorization approval reject staging-create-7f3a \
  --reason "use the shared staging"
```

``` { .text .output title="output" }
✓ authorization/approvals/staging-create-7f3a rejected; environment/environments/staging will not be provisioned
```

### approval-watch

Bruno follows his request: a line per phase, until it is provisioned.

```bash
nereus authorization approval get staging-create-7f3a \
  --watch
```

``` { .text .output title="output" }
staging-create-7f3a   environment/environments/staging   Pending
staging-create-7f3a   environment/environments/staging   Approved
staging-create-7f3a   environment/environments/staging   Provisioned
```

### can-i-may-ask

The answer to create is still no, and says who decides.

```bash
nereus authorization can-i create environment/environments \
  --project payments \
  --user bruno
```

``` { .text .output title="output" }
no, but may ask: authorization/gates/payments-environments holds create for team/payments/tech-lead's approval
```
