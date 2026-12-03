# Check registered versions

macOS/Linux (bash):

```bash
prefdiff doctor data.parquet --json outputs/doctor.json --csv outputs/doctor.csv --html outputs/doctor.html
```

Windows (PowerShell):

```powershell
prefdiff doctor data.parquet --json outputs/doctor.json --csv outputs/doctor.csv --html outputs/doctor.html
```

For Hub inputs, add `--revision FULL_COMMIT_HASH` and repeat `--file` for each
physical shard or split. Multiple files require an explicit selection. The
bundled `registry/index.json` covers five source families. Override it with
`--registry-index PATH`. JSON/CSV contain every known fix; HTML displays the
first 50 matches plus all ambiguity and parse diagnostics.

The command detects scalar preferences, strict ChatML/end-token preferences,
chosen/rejected message arrays, instruction/input/output, question/answer,
prompt/response, prompt/completion, instruction/response, messages and
multiple-choice rows. Chat extraction uses the last user before the final
assistant. Unsupported formats fail clearly; mixed files retain unparseable
coordinates. Existing preference mappings work through `--mapping`.
For unary KTO `prompt`/`completion` or `messages` rows, a Boolean `label=true`
is required when a label is present. Negative labels are excluded from positive
answer matching and listed with coordinates in the parse/exclusion diagnostics;
the presence of an old answer under `label=false` does not teach that answer as
preferred. A single positive completion cannot establish a full pair reversal.

Each fix has old/fixed row counts and a count of parseable rows matching neither
version. More than one match on either side is ambiguous. A row can match
multiple fixes, so global row counts deduplicate coordinates and exclude
ambiguous matches. A removal has no replacement row: absence is not evidence
that a curator applied that removal. These checks do not infer provenance or
answer quality, and exact matching misses text edits and unsupported wrappers.

macOS/Linux (bash):

```bash
prefdiff propose data.parquet --output-dir outputs/proposal
```

Windows (PowerShell):

```powershell
prefdiff propose data.parquet --output-dir outputs/proposal
```

This writes a copy in the same physical format and `PR.md`/`proposal.json`.
It never uploads anything. Replacements are verified against pinned source
checksums and registered fixed fingerprints. Unchanged columns and row order
are preserved, though serialization and compression can differ. The output
directory must be empty. It skips duplicates, both-version matches, overlapping
changes, scored preference rewrites, different chat histories and chosen-only
changes that cannot determine a rejected answer. Alpaca rows with a separate
rendered `text` column abstain to avoid leaving a stale training representation.
Response rows with known companion `answer_only`, translated answer, or `text`
columns also abstain; replacing the main answer alone would leave them stale.
Removal entries drop rows only with `--include-removals`; review their
source-specific rationale first. A question removed from one training set can
still be appropriate in another dataset's evaluation split.

The canonical registry has `schema_version: 1`, registry IDs, JSONL paths,
SHA-256 checksums, source pins/files/checksums, evidence links and source license
notes. Each JSONL row contains a stable ID, change type, old/fixed fingerprints
and old/fixed file coordinates. Fingerprints contain hashes only. The older
`intel_orca_argilla.jsonl` remains a compatibility export for `check-registry`,
not an additional catalog in the index.

Physical inputs may be JSONL, a JSON row array, Parquet, Arrow IPC, CSV, or a ZIP with exactly one CSV member (256 MiB expanded archive limit). CSV row zero is the first record after the header. Unary labeled preferences are reported but require a reviewed group update for proposals; changing one positive completion can conflict with a negative row.
