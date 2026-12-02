---
title: prefdiff watcher
sdk: docker
app_port: 7860
license: mit
---

# Dataset update watcher

Status: prepared, not deployed. `HF_TOKEN` is missing. CPU Basic has no hourly
compute charge, but current Hub documentation says creating compute Spaces
requires a paid account plan. No paid plan or hardware is requested here.
Free CPU Spaces sleep after inactivity, so this is not guaranteed always-on.
See https://huggingface.co/docs/hub/spaces-overview and
https://huggingface.co/docs/hub/spaces-gpus#sleep-time.

The watchlist is restricted to successfully audited repositories and their
audited file paths. New shards are outside its scope until separately audited.
It polls every six hours while awake, reads pinned revisions completely within
a 256 MiB budget, and notifies only for newly appearing exact old-version fixes
relative to the saved audit baseline. Existing old matches do not trigger it.
Source-specific removal overlaps require manual review and never trigger an
automatic message by themselves.

Set `HF_TOKEN` as a Space secret, `PREFDIFF_STATE_REPO` to the public hash-only
state dataset, and `PREFDIFF_POST=1` to enable posts. Otherwise it only prints
dry-run counts. Do not run other publishers concurrently with this watcher.

Before a message, tests pass and its numbers/checksums are committed to the
state dataset. A compare-and-swap commit stores a global pending claim before
posting. Restart, concurrent workers, ambiguous submission outcomes and rate
limits stop posting until that state is reviewed. At most one message per
dataset is allowed, and all state writes/messages are spaced by at least two
minutes. Existing related discussions conservatively suppress notifications.
An opt-out comment containing `prefdiff opt out`, the state's `opt_out` list,
or removal from the watchlist disables a dataset. Never clear a pending claim
without checking whether the message was accepted.

Deployment: `python -m scripts.release_tasks space` after credentials and the
account's free CPU eligibility are available. This creates only CPU Basic
resources and refuses to request paid hardware. Runtime logs contain exception
types only, never request headers or credentials. Hub-backed state survives
ephemeral Space filesystem resets. Sleeping time is a known coverage gap.
