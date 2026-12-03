---
title: prefdiff watcher
sdk: docker
app_port: 7860
license: mit
---

# Dataset update watcher

Status on 2026-12-03: deployment blocked. The authenticated CPU Basic creation
request for `matejoju/prefdiff-watcher` returned HTTP 402: Docker Spaces require
a PRO subscription, including on free CPU Basic hardware. No Space or state
dataset was created and no paid plan was requested. Dry-run deployment is ready
once the account is eligible. This is separate from the discussion-posting quota. CPU Basic has no hourly compute charge, but Docker Spaces currently
require a paid personal plan. No paid plan or hardware is requested.
Free CPU Spaces sleep after inactivity, so this is not guaranteed always-on.
See [Space eligibility](https://huggingface.co/docs/hub/spaces-overview) and
[sleep time](https://huggingface.co/docs/hub/spaces-gpus#sleep-time).

The watchlist is restricted to successfully audited repositories and their
audited file paths. New shards are outside its scope until separately audited.
It polls every six hours while awake, reads pinned revisions completely within
a 256 MiB budget, and notifies only for newly appearing exact old-version fixes
relative to the saved audit baseline. Existing old matches do not trigger it.
Source-specific removal overlaps require manual review and never trigger an
automatic message by themselves.

Dry-run mode is the default (`PREFDIFF_POST=0`). It reads public datasets with
no token, prints candidate counts, and makes no remote writes. It needs no
Space secret or state dataset. It does not record progress across restarts;
it repeats the comparison to the audited baseline on each poll.

Posting is a separate, manually configured mode. It requires `PREFDIFF_POST=1`,
a restricted `HF_TOKEN` Space secret, and `PREFDIFF_STATE_REPO` pointing to an
initialized public hash-only state dataset. Never enable it while another
publisher is running. This release deploys only dry-run mode.

Before a message, tests pass and its numbers/checksums are committed to the
state dataset. A compare-and-swap commit stores a global pending claim before
posting. Restart, concurrent workers, ambiguous submission outcomes and rate
limits stop posting until that state is reviewed. At most one message per
dataset is allowed, and all state writes/messages are spaced by at least two
minutes. Existing related discussions conservatively suppress notifications.
An opt-out comment containing `prefdiff opt out`, the state's `opt_out` list,
or removal from the watchlist disables a dataset. Never clear a pending claim
without checking whether the message was accepted.

Deploy from a source checkout after the test suite passes. Set `HF_TOKEN` in
the local publishing environment; it is used only for creation and upload and
is never copied into the Space. The helper creates only CPU Basic hardware,
sets `PREFDIFF_POST=0` at creation, then uploads the committed source. It stops
if account eligibility blocks creation, without creating an unused state repo.

macOS/Linux (bash):

```bash
python -m scripts.release_tasks space
```

Windows (PowerShell):

```powershell
python -m scripts.release_tasks space
```

Runtime logs contain exception types only, never request headers or credentials.
Sleeping time is a known coverage gap. No core CLI operation requires the Space.
