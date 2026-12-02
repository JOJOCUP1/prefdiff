1/9 I built prefdiff: a local CLI for exact dataset-version checks, readable reports and reviewable copy updates. No model calls. https://github.com/JOJOCUP1/prefdiff

2/9 Five preference datasets have 100+ old-version matches from reversals, chosen-answer changes or corrections. Controls, fixtures, KTO, edits, removals and incomplete parsing are excluded. Three evaluation copies form a separate tier.

3/9 Orca: 1,966/1,966 recorded swaps recovered, 100% precision/recall against revision markers. H4 Orca retains 1,890 in train + 76 in test. These are stored labels, not evidence of model exposure or independent answer quality.

4/9 UltraFeedback: 247 exact reversals between two pinned H4 revisions. Another 1,734 chosen-answer changes and 793 TruthfulQA-linked removals are separate types; they are not all pair flips.

5/9 The catalog also records 47,399 Alpaca output edits, 10 GSM8K corrections + 110 removals, and 85 explicit MMLU label replacements. A source-specific removal is not a universal recommendation to delete a question.

6/9 SQL finds the same exact swaps faster in the recorded benchmark. Prefdiff adds extraction, coordinates, reports and downstream review. Duplicates abstain; unsupported rows are listed. Negative KTO completions do not count as positive answers.

7/9 Doctor checks registered versions. Propose writes a copy and PR description without uploading it. GenRM and Zangs proposals each update 1,966 rows. Public submissions and hosted publication remain pending credentials.

8/9 The three-seed training recipe has not run on a GPU here. No effect size or training benefit is claimed. Colab: https://colab.research.google.com/github/JOJOCUP1/prefdiff/blob/main/experiments/dpo_effect/colab.ipynb

9/9 The loose 22-of-43 inventory includes tiny matches, formatting/wording edits, removals and fixtures. It is not the headline or a prevalence estimate. Tiers: https://github.com/JOJOCUP1/prefdiff/blob/main/eval/HUB_TIERS.md
