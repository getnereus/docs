# 0051. The portal Reef has a kind Home: the home an Organization gives to whoever never arranged their own

!!! note "In short"
    A `Home` belongs to an Organization and holds groups of cards and a list of shortcuts. Whoever never arranged their home sees it; the first change a person makes gives them a copy of their own, which no later change of the default touches. The Nereus API keeps it. Status: Accepted (owner, 2027-01-01).

**Status:** Accepted (owner, 2027-01-01)

## What an administrator types

`create` starts from the portal's own arrangement, so nobody begins with an empty file:

```console
$ nereus portal home create default --owner organization/acme --dry-run --output yaml > home.yaml

$ nereus portal home apply --from-file home.yaml
✓ portal/homes/default created

$ nereus portal home list
NAME     OWNER              GROUPS  CARDS  NOT OFFERED
default  organization/acme  2       5      -

$ nereus portal home get default --owner organization/acme
Name:       default
Owner:      organization/acme
Groups:
  Needs you  whole       portal/attention L, authorization/approvals M, core/not-ready M
  Usage      two-thirds  usage/week M, portal/shortcuts L
Shortcuts:  environment/prod-eu, screen/approvals

$ nereus portal home delete default --owner organization/acme
✓ portal/homes/default deleted
```

## Context

**Decided by the owner on 2026-12-31**, with the mockup of the portal's home (#4850):

- The home is groups the person places, one at least, each with a width and, when wanted, a title.
- Every card, the alerts included, is in a group and has a size. The shortcuts are one card.
- One arrangement serves phone and desktop.
- The kind `Home` exists in the `portal` Reef and holds the Organization's default. A person's own copy lives with their preferences, in the browser until #3632 (the portal's preferences follow the person) is done.

**The rest of this page is a proposal.**

What exists today: the `portal` Reef has no kind (`REEFS_WITHOUT_KINDS` in `cli/src/nereus/contracts.py`), the portal opens on Status for everyone, and a screen's card layout is in the browser (`nereus.cards.<screen>`).

## Decision

### The fields

```yaml
# home.yaml
apiVersion: portal.getnereus.dev/v1alpha1
kind: Home
metadata:
  name: default
spec:
  owner:
    kind: Organization
    name: acme
  groups:
    - name: Needs you
      width: whole
      cards:
        - {card: portal/attention, size: L}
        - {card: authorization/approvals, size: M}
        - {card: core/not-ready, size: M}
    - name: Usage
      width: two-thirds
      cards:
        - {card: usage/week, size: M}
        - {card: portal/shortcuts, size: L}
  shortcuts:
    - environment/prod-eu
    - screen/approvals
```

| Field | What it says |
|---|---|
| `owner` | the Organization; it never changes |
| `groups` | 1 to 12, in the order they are drawn |
| `groups[].name` | optional: the title, 1 to 40 characters, as the administrator writes it, in one language. With none the page draws no title, a screen reader hears "Group 2", its place on the page, and `get` shows `-` |
| `groups[].width` | `whole`, `two-thirds` or `one-third` of the page on a desktop; whole or half on a tablet; always whole on a phone |
| `groups[].cards` | the cards in order; it may be empty; 40 in the whole Home |
| `cards[].card` | `<reef>/<widget>`, as the ADR "A Reef declares its widgets as data" names it; once in a Home |
| `cards[].size` | `S`, `M` or `L`, one of those the widget offers |
| `cards[].folded` | optional, `true` to start folded |
| `shortcuts` | up to 24 places of the card `portal/shortcuts`: `<kind>/<name>`, or `screen/<screen>` |

- **There is no status.** The API computes on read which cards are not offered now, as it computes Usage's figures.
- **The API keeps the kind**, as it keeps Teams: no Nereid acts on it. The Home and the places in `shortcuts` follow ADR 0039 (an object's name is an id, its NAME is unique under its owner): stored by id, written and shown by name.
- **An Organization has one Home, named `default`.** Another name is refused, which leaves room for more later without a new field.

### Who sees it and who writes it

- **Writing** asks the rule `portal:homes:create`, `apply` or `delete` at the Organization. The built-in role `administrator` has it; another role gets it with a rule, as for any kind.
- **The whole object** asks `portal:homes:list` or `get` there, since its shortcuts name places a reader may not see.
- **Its arrangement** goes to whoever may see the Organization, without what that person may not read. The portal uses only this one.
- **With no `Home`**, a person sees the arrangement the portal ships. It is also what `create` writes.
- A person in two Organizations sees the home of the one chosen in the portal's bar.

### The routes

| Route | Answers |
|---|---|
| `GET /v1/portal/homes?owner=organization/acme` | the Homes the caller may list |
| `GET /v1/portal/homes/{name}?owner=organization/acme` | `{"object": Home, "notOffered": ["rooms/here"]}`; 404 `NotFound` |
| `PUT /v1/portal/homes/{name}` | body `{"spec", "mustNotExist"}`: `create` or `apply`; `created`, `configured` or `unchanged`; 400 `Invalid`, 409 `AlreadyExists` |
| `DELETE /v1/portal/homes/{name}?owner=organization/acme` | `deleted`; everyone who never arranged goes back to the portal's own |
| `GET /v1/portal/arrangement?owner=organization/acme` | `{"from": "default", "revision": "...", "groups", "shortcuts"}` for the caller; `from` is `default` or `portal`, and `own` once #3632 is done |

The writes take `?dryRun=true`, as every other. The refusals are the API's, so the CLI, the portal and MCP give the same answer.

### A person's own copy

- **It is a whole copy, made at their first change**, not a list of differences. It keeps the `revision` of the default it came from.
- **It is one per Organization**, since its shortcuts are places of one. Until #3632 it is in the browser, as `nereus.home.<user id>.<organization id>`, and does not follow the person to another device.
- **A changed default reaches whoever never arranged**, the next time their portal reads it. Who did keeps theirs. Arrange shows them one line, "The Organization's home changed", with Preview and Keep mine; nothing is merged.
- **Reset layout deletes the copy**, and the person follows the default again.
- **The administrator never sees a person's copy**, nor how many people have one.

When #3632 is done, the portal sends the browser's copy to the account at the next sign-in, if the account has none. Nothing in the kind changes.

### A card whose widget is gone

A Reef is removed, or its new version drops a widget:

- **The entry stays and the card is not drawn**, in the default and in a person's copy. When the Reef is back, so is the card, in its place.
- **In Arrange**, a person's own copy shows its row as "Not available to you now", with Remove. The words are the same when the person lost the right to read it, so they do not tell which.
- **The administrator** sees it under NOT OFFERED in `list` and `get`.
- **A size the widget no longer offers** is drawn at the next smaller one it has, else at its smallest.
- **A group with no card left to draw** is not drawn.
- **A shortcut** to a place that is gone, or that the person may not see, follows the same rule.

**`apply` refuses a new card that no installed Reef offers**, which catches a typing mistake, and accepts one the stored Home already has. So a file that was applied once does not start to fail because a Reef left:

```console
$ nereus portal home apply --from-file home.yaml
Error: portal/homes/default was not applied: no installed Reef offers the card usage/weeks
  Cause: group Usage, card 1 names usage/weeks, and the usage Reef has no widget weeks
  Check: nereus portal widget list
  Fix:   write usage/week, or take the card out
Nothing was changed.
```

A group with no name is told by its place, as `group 2, card 1`. It refuses in the same way a new size the widget does not offer, a card named twice, a Home with no group, and a new shortcut to a place that does not exist.

### The audit trail and MCP

- **Audit:** each `create`, `apply` and `delete` is audited as every write of the API is: who asked, on which Home, when and how it ended (ADR 0035, the event contract). The trail holds no body, so it does not say what changed in the arrangement. Reads are not audited, and a copy kept in a browser never reaches the API.
- **MCP reads:** `nereus_list` and `nereus_get`, the generic tools, with nothing to declare (ADR 0029, a Reef's MCP tools).
- **MCP writes:** two task tools declared by the API, since it serves the kind with its own code: `portal_home_apply`, which covers `portal home create` and `portal home apply`, and `portal_home_delete`, which covers `portal home delete`. Both run as the person, with the same right and the same audit.

### Security

- **Access control (OWASP A01):** the API checks each write at the Organization, and leaves out of the arrangement what the reader may not see. A card in a Home gives no right: the widget's own read is still asked.
- **Injection (A03):** a group's name is plain text, up to 40 characters, never drawn as HTML. A card and a shortcut are names, never addresses, so a Home cannot send a person to another site.
- **Personal data:** a Home has no field for any, and its owner is an Organization. The key of the copy in the browser has ids only.

## Alternatives weighed

| Alternative | Why not |
|---|---|
| The default as a param of the portal's Mandate | one for the whole instance, written by who installs it, with no rights per Organization |
| The default in the Organization's own `spec` | tenancy's kinds come from each instance (ADR 0015), and the Reef that holds the tree would know the portal's cards |
| A person's copy as a `Home` too | a write per drag in the cluster and the trail, and what a person arranges open to who lists Homes |
| A copy as differences over the default | a changed default would move cards on a page the person arranged |
| `apply` only warns about an unknown card | a typing mistake becomes a hole in everyone's home |
| Remove the entry when its Reef leaves | removing a Reef and adding it again would erase the arrangement |
| The places inside the shortcuts card | taking the card off and adding it again would lose them |

## What the owner settled

Three questions the draft left open, answered by the owner on 2027-01-01:

1. **Only an Organization has a default.** The mockup says "an Organization or a Project". With two levels, a person in many Projects would need a rule for which one wins.
2. **A person has one copy per Organization**, since shortcuts and the default belong to it. Who is in only one sees no difference.
3. **The line that says the default changed is shown in Arrange only.** On the home it would interrupt people about a page they chose to replace.

## Prior art

- **[Grafana's preferences](https://grafana.com/docs/grafana/latest/administration/organization-preferences/):** a home dashboard is set for the server, an Organization, a Team or a user, and the user's own wins. Taken: the person first, then the Organization, then what is shipped. Left: the Team's level.
- **[Home Assistant's dashboards](https://www.home-assistant.io/dashboards/dashboards/):** a person's default wins over everyone's, and a dashboard a person takes control of no longer updates on its own. Taken: the copy. Changed: Reset layout undoes it here.
- **[Home Assistant's sections](https://www.home-assistant.io/dashboards/sections/):** cards in sections with a width, side by side on a wide screen and stacked on a phone. Taken: groups with a width, and one arrangement.
- **[Backstage's home page](https://backstage.io/docs/getting-started/homepage):** `defaultConfig` is the layout people see before they customise anything. Taken: that meaning of default. Left: a file of the app's configuration, which no Organization owns.
- **[Kubernetes' validation ratcheting](https://kubernetes.io/docs/tasks/extend-kubernetes/custom-resources/custom-resource-definitions/#validation-ratcheting):** an update is accepted when the part that is not valid did not change. Taken: a card already stored is not refused.

## Consequences

- `portal` leaves `REEFS_WITHOUT_KINDS` and ships a contract. The check that a Nereid serves every kind of its Reef has to know this one is the API's, or `nereus-portal` would stop being Ready.
- An instance that already has the portal gets the kind with `nereus reef apply portal`. Until then the portal shows its own arrangement.
- `Home` is the Reef's default kind, so `nereus portal get default` works too. The commands go first into the deck `docs/specs/cli/reefs/portal.yaml`, whose cover says the Reef has no kinds.
- The kind needs the widgets' names, so the ADR "A Reef declares its widgets as data" is accepted first or with it.
- Until #3632, clearing the browser loses a person's arrangement, and a second device starts from the default.

*Origin: asked by the owner on 2026-12-31 in #4855 (the portal Reef has a kind Home), from the approved mockup `docs/specs/portal-pattern/home.html` (#4850); raw data in `gdrive:#pontos/raw/2026-12-31/`.*
