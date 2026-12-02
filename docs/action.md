# GitHub Action

Use full Hugging Face revision hashes. Mappings are JSON strings, not shell commands. File lists are newline separated, so train/test selections stay explicit.

```yaml
name: Preference comparison
on: pull_request
permissions:
  contents: read
  pull-requests: write
jobs:
  compare:
    runs-on: ubuntu-latest
    steps:
      - uses: JOJOCUP1/prefdiff@v0.2.0
        id: diff
        with:
          dataset: owner/preference-data
          old-revision: FULL_OLD_40_CHARACTER_COMMIT_HASH
          new-revision: FULL_NEW_40_CHARACTER_COMMIT_HASH
          old-mapping: '{"prompt":"prompt","chosen":"chosen","rejected":"rejected"}'
          new-mapping: '{"prompt":"prompt","chosen":"chosen","rejected":"rejected"}'
          old-files: data/train.parquet
          new-files: data/train.parquet
      - uses: actions/upload-artifact@v4
        with:
          name: preference-report
          path: |
            ${{ steps.diff.outputs.summary }}
            ${{ steps.diff.outputs.html }}
```

Replace the example dataset, pins and file paths. The action installs its checked-out package code and uses the public Python API. It always appends counts and parse-failure totals to the workflow job summary. On PR events it also posts one comment per invocation; set `comment: 'false'` to disable comments. A read-only token, such as a fork PR token, can prevent commenting while leaving the summary and report available. No comment is attempted on events without a PR. Posting targets GitHub.com.

Only counts and revision IDs enter the comment. The self-contained HTML artifact contains the first 50 reversed pairs plus full summary and exception sections. Source text stays in that artifact, rather than a potentially long PR comment. The action does not change dataset labels or publish a corrected dataset.

The repository's manual Tests workflow has a network switch. When enabled it checks the pinned Hub reference and runs this action against two identical pinned Intel revisions, writing real summary/report artifacts. Normal pushes run only offline tests.
