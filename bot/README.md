# Daily dataset watcher

[Watch datasets](https://github.com/JOJOCUP1/prefdiff/actions/workflows/watch-datasets.yml)
runs daily at **03:23 UTC (07:23 Tbilisi)** and supports manual runs.
It uses a standard Ubuntu GitHub-hosted runner in this public repository.
No Space, paid hardware or Hugging Face token is needed.

Each run calls `doctor` for every entry in [watchlist.json](watchlist.json),
currently 43 datasets. It resolves the latest Hub revision once per dataset,
reads only its listed file paths at that immutable revision, verifies file
sizes and records SHA-256 checksums. The existing 256 MiB per-dataset budget
remains. Newly added shards are outside the watchlist until reviewed.

Hugging Face access is anonymous and read-only. This watcher has no Hub upload,
commit, comment or discussion-creation code. The built-in GitHub token is used
only for this repository's issue API, with `contents: read` and `issues: write`.
The normal offline test suite runs before scanning or notifying.

## What triggers the issue

On the first run, compare the current result with the watchlist's pinned,
checksummed baseline. If the file bytes still match that baseline, reuse the
current scan instead of downloading and scanning identical data twice.

One issue named **Dataset watch results** holds all changes. Its managed section
includes a compact result snapshot for every successfully scanned dataset.
Later runs compare against that saved snapshot. It persists without relying on
an expiring Actions cache or artifact. An unchanged run makes no issue write.
Once created, the same issue is updated; a later change reopens it if closed.
Comments and text outside the managed section are preserved. Missing/corrupt
state, duplicate tracking issues or concurrent edits stop publication.

Results compare the doctor summary, per-fix status and old/fixed row counts,
and parse-reason counts. This catches changed match identities even when totals
stay equal. Revision-only changes and row reordering do not notify. Scanner or
registry updates can change results too; the report records their fingerprint.
A changed watchlist file selection starts again from its declared baseline.
Matches are agreement with published row versions, not a quality judgment.

Failed scans retain their prior result and never become a zero or an absence
claim. Other successful changes can still update the issue, with a failure
notice. The workflow fails visibly if any scan fails. HTTP 429 stops further
Hub requests and suppresses issue publication for that run.

Runs are serialized with a concurrency group. Issue creation is checked again
after scanning; an uncertain write is never retried automatically. The next run
reads the persisted issue before deciding whether anything changed.

## Run manually

From a development checkout with GitHub CLI access to this repository:

macOS/Linux (bash):

```bash
gh workflow run watch-datasets.yml --repo JOJOCUP1/prefdiff --ref main
```

Windows (PowerShell):

```powershell
gh workflow run watch-datasets.yml --repo JOJOCUP1/prefdiff --ref main
```

Set the workflow's `dry_run` input to `true` to check without updating an issue.
For a local read-only run after [development setup](../docs/installation.md):

macOS/Linux (bash):

```bash
python -m bot.watcher --watchlist bot/watchlist.json --output outputs/watcher
```

Windows (PowerShell):

```powershell
python -m bot.watcher --watchlist bot/watchlist.json --output outputs/watcher
```

Each run uploads `report.json` as the **dataset-watch-report** artifact for 14
days. It contains summaries, result fingerprints, revisions, checksums, limited
coordinate examples and errors, without answer text. The issue links to its run.
No full dataset downloads are uploaded as artifacts or retained in an Actions
cache. The job has a 45-minute limit.

GitHub schedules are best-effort: runs can be delayed or dropped, and public
repository schedules can be disabled after 60 days without activity. Closing
the tracking issue does not opt out; disable the workflow in Actions or remove
a dataset from the watchlist. See [GitHub schedule behavior](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule)
and [standard public-repository runner billing](https://docs.github.com/en/billing/concepts/product-billing/github-actions).

This replaces the optional Space watcher, whose deployment was refused with
HTTP 402. No Space or Hugging Face state dataset exists.

## Verified manual run

[The workflow_dispatch run on December 3, 2026](https://github.com/JOJOCUP1/prefdiff/actions/runs/47149880357)
passed on commit `8f88df4bebb645781441ca2b3b437b7e4b1f54b8` in 6 minutes 39 seconds.
Publishing was enabled. It checked all **43 datasets**, **278 selected files**
and **3,134,419 rows**: **0 changed results, 0 scan errors, no rate limit**.
No tracking issue was created because no result changed. Issue creation,
updates, duplicate prevention and failure handling are covered by offline tests;
this live run verified the unchanged-result path. The job passed 425 tests with
one opt-in network test skipped. Its compact JSON report is in the run artifact.
