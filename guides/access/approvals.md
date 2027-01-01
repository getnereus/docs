# Ask for an approval

Hold the creation of a kind until someone approves it: a person who may only request it is held in `Pending`, not refused, and an approver decides from the CLI, the portal or the phone.

## Before you start

- A cluster with `--profile internal-developer-platform`: the authorization Reef, its Nereid `openfga` with the default Mandate, and the notifications Reef.
- A Project and its people, from [Authorize a team](authorization.md): `project/triton` below, with `alice`, who may create Rooms there, and `dave`, who may not.
- [ADR 0031](../../adr/0031-gates-and-approvals.md) says what a Gate holds and who may approve.

## Steps

### 1. Hold a kind with a Gate

[`nereus authorization gate create`](../../specs/cli/reefs/authorization.html#gate-create) holds every `create` of the kind under the Project. Without `--approvers`, whoever may create it there approves; `--approvers user/<name>` adds someone who may not, and tells them by push.

```bash
nereus authorization gate create triton-rooms \
  --reef rooms \
  --kinds rooms \
  --verbs create \
  --project triton
```

### 2. Let the requester ask

A Role with `request` and without `create` makes a person ask instead of being refused.

```bash
nereus authorization role create rooms-requester \
  --rule 'rooms:rooms:request,get,list' \
  --project triton
```

``` { .text .output title="output" }
✓ authorization/roles/rooms-requester created
```

```bash
nereus authorization binding create dave-rooms \
  --role rooms-requester \
  --user dave \
  --project triton
```

``` { .text .output title="output" }
✓ authorization/bindings/dave-rooms created
```

[`nereus authorization can-i`](../../specs/cli/reefs/authorization.html#can-i-may-ask) then answers dave with "no, but may ask", naming the Gate and its approvers.

### 3. Ask

dave creates the Room as usual. The object is written and held: its Nereid does nothing until the decision.

```bash
nereus rooms create planning --project triton
```

It prints `created, waiting for approval`, naming the Approval (`authorization/approvals/planning-create-<id>`) and its approvers. The Room reads `Ready=False` with the reason `WaitingApproval`, and dave gets a Notification, Waiting for approval.

### 4. Decide

The approver lists the requests waiting, reads one and decides it with a reason.

```bash
nereus authorization approval approve planning-create-<id> \
  --reason "sprint planning"
```

``` { .text .output title="output" }
✓ authorization/approvals/planning-create-aaed approved; rooms/rooms/planning released
```

[`nereus authorization approval reject`](../../specs/cli/reefs/authorization.html#approval-reject) takes the same arguments and leaves the object `Rejected`. A request no one decides expires after the Gate's `--expires` (7 days by default).

To approve all of one person's waiting requests, give `--requested-by` instead of a name; each one is still its own decision, and `--yes` skips the prompt.

A request the API refuses on its own (already decided, say) fails alone and the others go on; when the API itself fails (the sign-in expired, no answer, a 5xx) the command stops there and names the requests it did not try.

```bash
nereus authorization approval approve \
  --requested-by dave \
  --project triton
```

``` { .text .output title="output" }
2 waiting from dave in project/triton:
  Room         project/triton  planning
  Environment  project/triton  env-planning
Approve all 2? [y/N]: y
✓ 2 approved
```

### 5. Decide on the phone

In the portal installed as an app, turn on **Receive notifications**. A request then reaches the approver's phone as **Approval needed**, with **Approve** and **Reject** buttons that open it in **Approvals**.

An invitation under a Gate is asked for the same way. Keep its link, shown once: it works only after the approval, until it expires.

```bash
nereus invitation create --project triton
```

Until then, `nereus invitation list` and the portal's **Teams** → **Invitations** show it waiting, with no new link. `nereus invitation get <name>` names the Approval, which the portal links to.

Both also say when the request is rejected or expires: then run `nereus invitation delete <name>` and create another.

### 6. List what is held before an upgrade

An object held by a Gate has no effect until its approval: a Member, a Binding, a Role, a Team, a Gate, a Session or a Machine gives nobody anything while it waits, nor after its request was rejected or expired ([#4322](https://github.com/getnereus/nereus/issues/4322)).

An instance upgraded from a version before this rule applies it on the first pass of the `openfga` Nereid, a few seconds after it starts: whoever had access through a held object loses it at once. As an administrator, list the requests before you upgrade:

```bash
nereus authorization approval list
```

Read the rows of the `authorization`, `teams` and `presentations` Reefs and of `core/machines` whose phase is not `Approved`. Approve the `Pending` ones that must keep working; delete the object of a `Rejected` or `Expired` one and create it again.

## Check it worked

The released object turns Ready, and `nereus authorization approval get <name>` shows who decided, when and why.

## Clean up

```bash
nereus authorization gate delete triton-rooms
```

Requests already decided stay as they are; a Room asked for after the delete is created at once.

## Next

- [Authorize a team](authorization.md): the roles that say who may create, and so who approves.
- [Prepare the cluster](../../start/init.md): the profile that brings the notifications Reef.
