# ✗ names: storage account is taken in Azure

`nereus init --target azure` stops at the names plan, before it creates anything in Azure.

## You see

``` { .text .output title="output" }
✗ names                         0.1s  storage account issuers0b7e4c1a93d24f6e is taken in Azure
  total                         0.2s  slo 20m, 0% green
  Record it for issuer.storage, then prepare the undercloud again with it:
    kubectl patch installations.installation.getnereus.dev tailwind --namespace nereus-system --type merge --patch '{"spec":{"naming":{"overrides":{"issuer":{"storage":"issuers0b7e4c1a93d24f6e2"}}}}}'
    nereus init --target azure
```

## Why

A storage account name is unique across Azure, and the issuer's is `issuers<id16>`. The likely owner is a deleted installation with the same id.

## Fix

In a terminal, run [`nereus init --target azure`](../../specs/cli/core.html#init) without `--yes`: it asks, and a yes records the name in the cluster and in the settings file, then prepares the undercloud again.

``` { .text .output title="output" }
? Use issuers0b7e4c1a93d24f6e2 for issuer.storage? (Y/n) y
✓ installation tailwind  naming.overrides.issuer.storage = issuers0b7e4c1a93d24f6e2
```

Or run the lines it printed. They use `kubectl` because an undercloud holds core alone, and no one can log in to it.

Where the instance offers sign-in, `init` prints [`nereus config installation set --naming-override`](../../specs/cli/core.html#installation-set) instead, which goes through the Nereus API.

## Check

The next `init` recreates the cluster with the new issuer and runs to the end: every line starts with `✓`.
