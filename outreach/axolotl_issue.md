Optional advisory check for known dataset revisions

Would Axolotl consider an opt-in hook that checks raw training rows against
published dataset corrections before preprocessing?

[prefdiff](https://github.com/JOJOCUP1/prefdiff) checks exact normalized hashes
against pinned, hash-only registries. Its current evidence includes 1,966
recorded Orca swaps and 247 exact reversals between two H4 UltraFeedback
revisions, plus separately typed edited, corrected and removed records.
[Results and limits](https://github.com/JOJOCUP1/prefdiff/blob/main/eval/KNOWN_FIXES.md).

The hook would emit an advisory report with coordinates and source revisions,
without modifying data or blocking training. No model calls, fuzzy judgment or
hosted service is needed. A superseded version is relative to the cited source,
not proof that an answer is objectively incorrect. Unsupported formats and
duplicate matches are reported explicitly.

I can keep the integration external if that fits better. Is there a suitable
existing preprocessing hook? No training-quality benefit has been measured.
