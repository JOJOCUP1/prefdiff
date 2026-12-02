Optional check for published dataset revisions before training

Would an optional pre-training dataset-version check be useful in TRL examples?
I built [prefdiff](https://github.com/JOJOCUP1/prefdiff), a local exact-hash checker
with pinned evidence for published dataset changes. It recovers 1,966 recorded
Orca swaps with 100% precision/recall against that revision's markers, and finds
247 exact reversals between two pinned H4 UltraFeedback revisions.

The proposed integration is advisory and opt-in: call
`prefdiff.warn_if_superseded(train_dataset)` before tokenization, report source
coordinates, and let the user review the cited revision. No automatic filtering,
model calls or training-blocking default. Re-rated labels are not objective
answer-quality ground truth; unsupported formats and duplicates abstain.

Measured results: [Orca](https://github.com/JOJOCUP1/prefdiff/blob/main/eval/RESULTS.md),
[registries](https://github.com/JOJOCUP1/prefdiff/blob/main/eval/KNOWN_FIXES.md).
There is a small [TRL example](https://github.com/JOJOCUP1/prefdiff/blob/main/examples/trl_check.py).
I would welcome guidance on whether this belongs in an example or an external
integration. This does not claim a measured training-quality benefit.
