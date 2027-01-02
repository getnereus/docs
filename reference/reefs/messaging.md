# The messaging Reef

Every command of the messaging Reef: topics, queues, readers and writers, the engine under the rooms Reef.

## Commands

- [`nereus reef apply messaging`](../../specs/cli/reefs/messaging.html#apply-reef) One command applies the messaging Reef and its kinds
- [`nereus nereid apply nats`](../../specs/cli/reefs/messaging.html#apply-nats) [planned #1597] The nats Nereid looks after topics and queues
- [`nereus messaging topic create orders`](../../specs/cli/reefs/messaging.html#topic-create) A topic carries each message to everyone who listens
- [`nereus messaging topic get orders`](../../specs/cli/reefs/messaging.html#topic-get) One topic shows where to reach it, and delete removes it
- [`nereus messaging topic delete orders`](../../specs/cli/reefs/messaging.html#topic-delete) A topic that a reader still names is not deleted, and every one that uses it is named
- [`nereus messaging topic create events`](../../specs/cli/reefs/messaging.html#topic-apply) A topic from a file: the dry run writes it, apply takes it
- [`nereus messaging queue create builds`](../../specs/cli/reefs/messaging.html#queue-create) A queue keeps each message until one worker takes it
- [`nereus messaging queue get builds`](../../specs/cli/reefs/messaging.html#queue-get) A queue names its stream, and delete keeps its messages
- [`nereus messaging queue delete builds`](../../specs/cli/reefs/messaging.html#queue-delete) A queue that a writer still names is not deleted, and every one that uses it is named
- [`nereus messaging queue create scratch`](../../specs/cli/reefs/messaging.html#queue-apply) A queue from a file, whose delete drops its messages
- [`nereus messaging reader create audit-feed`](../../specs/cli/reefs/messaging.html#reader-create) A reader reads one topic from its own namespace, and never publishes
- [`nereus messaging reader create audit-feed`](../../specs/cli/reefs/messaging.html#reader-create-workload) One Workload reads a topic, with a credential its code gets as files
- [`nereus messaging reader get audit-feed`](../../specs/cli/reefs/messaging.html#reader-get) One reader shows where its credential is, and delete takes it back
- [`nereus messaging reader create audit-feed`](../../specs/cli/reefs/messaging.html#reader-apply) A reader from a file: the dry run writes it, apply takes it
- [`nereus messaging writer create orders`](../../specs/cli/reefs/messaging.html#writer-create) A writer publishes on one subject of a queue, and never reads it
- [`nereus messaging writer create billing`](../../specs/cli/reefs/messaging.html#writer-create-workload) One Workload publishes on a queue, with a credential its code reads as files
- [`nereus messaging writer create billing`](../../specs/cli/reefs/messaging.html#writer-create-variable) Code that reads only variables gets the ones it asks for, and a new value restarts that Workload alone
- [`nereus messaging writer get messaging`](../../specs/cli/reefs/messaging.html#writer-get) One writer shows where its credential is, and delete takes it back
- [`nereus messaging writer create billing`](../../specs/cli/reefs/messaging.html#writer-apply) A writer from a file: the dry run writes it, apply takes it
- [`nereus messaging topic sample`](../../specs/cli/reefs/messaging.html#sample) Each apply has a sample next to it: the file it takes

## Examples

### apply-reef

Apply the messaging Reef.

```bash
nereus reef apply messaging
```

``` { .text .output title="output" }
✓ core/reefs/messaging 0.1.0 created (messaging.getnereus.dev/v1alpha1: queues, topics)

Next steps:

  nereus messaging --help
  nereus nereid apply <nereid> --reef messaging
```

### apply-nats

Apply the nats Nereid to the messaging Reef.

```bash
nereus nereid apply nats \
  --reef messaging
```

``` { .text .output title="output" }
✓ core/nereids/nats created, Ready, pinned to sha256:<digest>: see 'nereus messaging --help'

Next steps:

  nereus mandate create messaging-nats --reef messaging --nereid nats --match engine=nats --param jetstream=true
```

### topic-create

A topic for the orders, owned by a project.

```bash
nereus messaging topic create orders \
  --project triton \
  --engine nats
```

``` { .text .output title="output" }
✓ messaging/topics/orders created (id tpc-7k3m9q2x4p, owner project/triton, mandate messaging-nats, nereid nats)

Next steps:

  nereus messaging topic get tpc-7k3m9q2x4p
```

The portal shows the Reef under **Network**, in **Messaging**: a tab each for its topics, queues, readers and writers, with what each one is, what uses it and why it is not Ready.

### topic-get

Every detail of one topic.

```bash
nereus messaging topic get orders
```

``` { .text .output title="output" }
Name:             orders
Id:               tpc-7k3m9q2x4p
Organization:     getnereus
Project:          nereus/triton
Engine:           nats
Mandate:          nats
Nereid:           nats
Deletion policy:  retain
Max age:          unlimited
Max bytes:        default
Access:           shared
Ready:            True
Connection:       secret nereus-system/tpc-7k3m9q2x4p-topic (host, port, uri, subject)
```

The portal lists the Topics and the Queues under **Messaging**. An opened one says who may use it, its limits, what a delete does to its messages and why it is not Ready, with **Delete** for who may.

One that a Reader or a Writer still names is not deleted, and the portal names what uses it.

The Readers and the Writers have their tabs, by their Environment. An opened one says its Topic or its Queue and its Secret, with **Delete** for who may. The CLI creates one.

One in no Environment, as the platform's own Writers, is listed with no action: the CLI looks after it.

The **+** creates a Topic or a Queue at the place chosen in the bar.

**Edit** changes how long and how much a Topic keeps, once its name is typed, and what a delete of a Topic or a Queue does to its messages.

Two owners may each have a Topic of one name: the owner beside it tells them apart.

### topic-delete

Delete a topic that two readers name.

```bash
nereus messaging topic delete orders
```

``` { .text .output title="output" }
✗ topic/orders is used by 2 objects:
  messaging/reader/billing/orders-in
  messaging/reader/shop/orders-in
  Delete them first: nereus messaging reader delete <reader> --namespace <namespace>
  Nothing was changed.
```

### topic-apply

The YAML of a topic, written by a dry run.

```bash
nereus messaging topic create events \
  --project triton \
  --engine nats \
  --dry-run \
  --output yaml
```

``` { .text .output title="output" }
apiVersion: messaging.getnereus.dev/v1alpha1
kind: Topic
metadata:
  name: events
spec:
  owner:
    kind: Project
    name: triton
  engine: nats
```

### queue-create

A queue for the builds to run.

```bash
nereus messaging queue create builds \
  --project triton \
  --engine nats
```

``` { .text .output title="output" }
✓ messaging/queues/builds created (mandate: messaging-nats, nereid: nats)

Next steps:

  nereus messaging queue get builds
```

### queue-get

Every detail of one queue.

```bash
nereus messaging queue get builds
```

``` { .text .output title="output" }
Name:             builds
Organization:     getnereus
Project:          nereus/triton
Engine:           nats
Mandate:          nats
Nereid:           nats
Deletion policy:  retain
Max bytes:        default
When full:        default
Access:           shared
Ready:            True
Connection:       secret nereus-system/builds-queue (host, port, uri, subject, stream)
```

### queue-delete

Delete a queue that two writers name.

```bash
nereus messaging queue delete builds
```

``` { .text .output title="output" }
✗ queue/builds is used by 2 objects:
  messaging/writer/billing/builds-out
  messaging/writer/shop/builds-out
  Delete them first: nereus messaging writer delete <writer> --namespace <namespace>
  Nothing was changed.
```

### queue-apply

The YAML of a queue, written by a dry run.

```bash
nereus messaging queue create scratch \
  --project triton \
  --engine nats \
  --deletion-policy delete \
  --dry-run \
  --output yaml
```

``` { .text .output title="output" }
apiVersion: messaging.getnereus.dev/v1alpha1
kind: Queue
metadata:
  name: scratch
spec:
  owner:
    kind: Project
    name: triton
  engine: nats
  deletionPolicy: delete
```

### reader-create

A reader of the secrets' events, for the code of the namespace apps.

```bash
nereus messaging reader create audit-feed \
  --topic events-secrets \
  --namespace apps
```

``` { .text .output title="output" }
✓ messaging/readers/apps/audit-feed created
Secret audit-feed-reader ready in namespace apps: it reads topic events-secrets, and never publishes on it.

Next steps:

  nereus messaging reader get audit-feed --namespace apps
```

### reader-create-workload

The Workload hello, in the Environment dev, reads the topic events-secrets.

```bash
nereus messaging reader create audit-feed \
  --topic events-secrets \
  --workload hello \
  --environment dev
```

``` { .text .output title="output" }
✓ messaging/readers/hello@dev/audit-feed created
  hello@dev reads its files in $SERVICE_BINDING_ROOT/audit-feed: uri, username, password, apiPrefix, consumer, host, inboxPrefix, port, provider, stream, subject, type
  hello@dev restarts once to get the files.
  A new credential replaces the files; nothing restarts.

Next steps:

  nereus messaging reader get audit-feed --workload hello --environment dev
```

In the portal it is **New reader**, on an opened topic of the Messaging screen: it asks for the name, the Workload and the Environment, and shows this command. Who may not create one sees no button.

### reader-get

Every detail of one reader.

```bash
nereus messaging reader get audit-feed \
  --namespace apps
```

``` { .text .output title="output" }
Name:         audit-feed
Namespace:    apps
Topic:        events-secrets
Nereid:       nats
Ready:        True
Connection:   secret apps/audit-feed-reader (host, port, uri, username, password, inboxPrefix, subject, stream, consumer, apiPrefix)
```

### reader-apply

The YAML of a reader, written by a dry run.

```bash
nereus messaging reader create audit-feed \
  --topic events-secrets \
  --namespace apps \
  --dry-run \
  --output yaml
```

``` { .text .output title="output" }
apiVersion: messaging.getnereus.dev/v1alpha1
kind: Reader
metadata:
  name: audit-feed
  namespace: apps
spec:
  topic: events-secrets
```

### writer-create

A writer of your own on the audit's queue, in nereus-system, on a subject no Reef of the platform has.

```bash
nereus messaging writer create orders \
  --queue audit \
  --subject orders \
  --namespace nereus-system
```

``` { .text .output title="output" }
✓ messaging/writers/nereus-system/orders created
Secret orders-writer ready in namespace nereus-system: it publishes on queue audit, subject orders, and never reads it.

Next steps:

  nereus messaging writer get orders --namespace nereus-system
```

### writer-create-workload

The Workload hello, in the Environment dev, publishes on the queue jobs.

```bash
nereus messaging writer create billing \
  --queue jobs \
  --subject orders \
  --workload hello \
  --environment dev
```

``` { .text .output title="output" }
✓ messaging/writers/hello@dev/billing created
  hello@dev reads its files in $SERVICE_BINDING_ROOT/billing: uri, username, password, host, inboxPrefix, port, provider, stream, subject, type
  hello@dev restarts once to get the files.
  A new credential replaces the files; nothing restarts.

Next steps:

  nereus messaging writer get billing --workload hello --environment dev
```

In the portal it is **New writer**, on the Writers tab of an opened queue of the Messaging screen: it asks for the subject too, and shows this command. Who may not create one sees no button.

### writer-create-variable

The Workload hello, in the Environment dev, publishes on the queue jobs with two variables.

```bash
nereus messaging writer create billing \
  --queue jobs \
  --subject orders \
  --workload hello \
  --environment dev \
  --variable NATS_URL=uri \
  --variable NATS_PASSWORD=password
```

``` { .text .output title="output" }
✓ messaging/writers/hello@dev/billing created
  hello@dev reads 2 variables: NATS_PASSWORD, NATS_URL
  hello@dev restarts once to get the variables.
  A new value restarts hello@dev.

Next steps:

  nereus messaging writer get billing --workload hello --environment dev
```

### writer-get

Every detail of one writer.

```bash
nereus messaging writer get messaging \
  --namespace nereus-system
```

``` { .text .output title="output" }
Name:         messaging
Namespace:    nereus-system
Queue:        audit
Subject:      messaging
Nereid:       nats
Ready:        True
Connection:   secret nereus-system/messaging-writer (host, port, uri, username, password, inboxPrefix, subject, stream)
```

### writer-apply

The YAML of a writer, written by a dry run.

```bash
nereus messaging writer create billing \
  --queue audit \
  --subject billing \
  --namespace apps \
  --dry-run \
  --output yaml
```

``` { .text .output title="output" }
apiVersion: messaging.getnereus.dev/v1alpha1
kind: Writer
metadata:
  name: billing
  namespace: apps
spec:
  queue: audit
  subject: billing
```

### sample

The file, with the real group.

```bash
nereus messaging writer sample
```

``` { .text .output title="output" }
apiVersion: messaging.getnereus.dev/v1alpha1
kind: Writer
metadata:
  name: checkout
spec:
  queue: invoices
  subject: created
```
