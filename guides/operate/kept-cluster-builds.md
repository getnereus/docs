# Build each commit of main on the kept cluster

The kept cluster `k3d-nereus` copies this repository and builds the image of `triton` from each new commit of `main` (#1613). It deploys nothing.

## Before you start

- The [kept cluster](kept-cluster.md) up, its Builds in gVisor, and a login with `nereus login`.
- The platform's GitHub App [registered](../access/github-app.md) and its Nereid `github` running, since this repository is private.
- A clone on `main`, and docker with a local image of `triton`.

## Steps

### 1. Let the platform read the repository

Forgejo, the namespace `builds` and the catalog may read this repository and nothing else. Without the catalog's line, a Workload says `SourceUnreachable`. `mandate apply` replaces every param, so name every one it already has (`nereus mandate get github`).

```bash
nereus mandate apply github \
  --reef authentication \
  --nereid github \
  --param appId=<id> \
  --param privateKey=<secret> \
  --param allow=nereus-system-forgejo:getnereus/nereus:contents=read \
  --param allow=builds:getnereus/nereus:contents=read \
  --param allow=nereus-system-catalog:getnereus/nereus:contents=read
nereus nereid apply buildkit \
  --reef build \
  --set BUILD_TOKEN_OWNERS=project/triton
nereus scm mirror create nereus \
  --from https://github.com/getnereus/nereus \
  --mandate forgejo
```

`BUILD_TOKEN_OWNERS` names the only owner whose Builds get that token.

### 2. Create the Registry and its Repository

The Registry keeps the images. `publish` is what creates a Repository, so it takes a first image: any local one of `triton`.

```bash
nereus catalog apply \
  --from-file test/contract/catalog.d/workload-types/service.yaml
nereus registry create k3d-nereus \
  --organization getnereus \
  --purge-unused 168h
docker tag localhost:5111/triton-controller:<version> triton:seed
nereus registry repository publish triton \
  --registry k3d-nereus \
  --image triton:seed
```

### 3. Create the Workload and the Trigger

The Workload says what its Dockerfile needs; the Trigger builds the current commit at once, then each new one.

```bash
nereus catalog workload create triton \
  --project triton \
  --type service \
  --audience agents \
  --audience people \
  --repository https://github.com/getnereus/nereus \
  --ref branch=main \
  --path controllers/triton \
  --context nereid-sdk=lib/nereid \
  --arg API_GROUP=core.getnereus.dev
nereus build trigger create triton \
  --workload triton \
  --project triton
```

## Check it worked

After a merge to `main`, the Mirror pulls the commit within 10 minutes and its Build appears by itself. Of several commits pulled together, only the last is built.

```bash
nereus build list
```

``` { .text .output title="output" }
BUILD           WORKLOAD  BRANCH  COMMIT   STATUS     DIGEST               AGE
triton-291ebee  triton    main    291ebee  Succeeded  sha256:79023b729815  2m
```

## Clean up

Deleting the Trigger stops the builds; the Builds it made stay.

```bash
nereus build trigger delete triton
```

## Next

- [Mirror a repository](../reefs/scm-mirror.md): what each status of the Mirror means.
- [The build Reef](../../reference/reefs/build.md): Builds and Triggers, every command.
