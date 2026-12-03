# Second dataset: UltraFeedback revisions

This evaluation compares two published revisions of `HuggingFaceH4/ultrafeedback_binarized`, independently of the Intel/Argilla Orca pair. It finds **247 exact preference reversals**. A seeded sample of **30 reversed findings was manually inspected: all 30 are exact swaps**, including at the raw-string level.

## Why this pair

The [pinned current card](https://huggingface.co/datasets/HuggingFaceH4/ultrafeedback_binarized/blob/3949bf5f8c17c394422ccfab0c31ea9c20bdeb85/README.md) explicitly identifies the old revision and says that the later data addresses incorrect labels and TruthfulQA contamination. Its [pinned builder](https://huggingface.co/datasets/HuggingFaceH4/ultrafeedback_binarized/blob/3949bf5f8c17c394422ccfab0c31ea9c20bdeb85/create_dataset.py) loads the corrected upstream scores, removes contaminated prompts, selects the highest-score response and samples a rejected response. The [fix commit](https://huggingface.co/datasets/HuggingFaceH4/ultrafeedback_binarized/commit/6221885bf483a2f83790f725a6a50daec876c44f) and subsequent data upload are present in Hub history.

The bounded search inspected the H4 dataset and Argilla's UltraFeedback cleaned variant, their cards, and their commit histories. H4 was selected because its own card identifies a before/after pair. This is a revision comparison, not another reformat of the Intel data. It does not provide an exhaustive per-pair relabeling answer key like the Orca evaluation.

| Input | Revision | train_prefs | test_prefs | Total |
| --- | --- | ---: | ---: | ---: |
| Old | `292c16329d921287c4166934cac1a6ad1e13a6c5` | 61,966 | 2,000 | 63,966 |
| New | `3949bf5f8c17c394422ccfab0c31ea9c20bdeb85` | 61,135 | 2,000 | 63,135 |

Only the two preference splits are combined on each side. SFT and generation splits contain copies and are excluded. Explicit file selections and all four SHA-256 checksums are recorded under `second_dataset` in `examples/manifest.json`. Approximately 462 MB was downloaded. Both revisions use the existing `chat_last_turn` mapping; no new extraction rule was added.

## Results

| Class | Pair keys |
| --- | ---: |
| Same orientation | 20,550 |
| Reversed | 247 |
| Only in old | 42,784 |
| Only in new | 41,887 |
| Ambiguous | 669 |
| Total union | 106,137 |

There are **zero unparseable rows**. Ambiguity covers 385 old rows and 451 new rows. Classification counts refer to keys, not rows. Duplicate keys and identical normalized answers retain the existing abstention policy.

Of the 669 ambiguous keys, 666 have identical normalized answers and three repeat in the old revision. Among reversals, 229 stay in train, two stay in test, eight move from train to test, and eight move from test to train. Combining the preference splits avoids mistaking those movements for missing pairs.

The large old-only/new-only sets are a useful limitation test: rebuilding the dataset samples rejected answers again, so many surviving prompts receive a different answer pair. Removal of contaminated prompts also changes membership. Exact pair matching deliberately does not convert an answer replacement into a reversal. The count 247 is therefore not a count of every corrected score or every changed preference. No overall recall or quality-accuracy estimate is claimed without an independent complete answer key. Machine-readable counts and prompt-overlap diagnostics are in [second_dataset.json](../eval/second_dataset.json).

The prompt-overlap check makes this distinction concrete: 41,954 old-only keys still have their normalized prompt in the new revision, while 830 do not. All 41,887 new-only keys have a prompt already present in the old revision. These counts establish changes to pair membership; they do not assign a cause to each individual change.

## Review of 30 findings

Selection uses `random.Random(20261202).sample` without replacement from all 247 reversed findings sorted by pair key. Review inspected the prompt and both answer contents, the new chosen/rejected placement, and the original source coordinates. A separate direct-string check verifies prompt equality and both cross-answer equalities without relying on hashes or stored orientation bits. All 30 pass even before normalization.

The notes below identify the actual text inspected. This checks structural swaps, not whether the new answer is better. Some newly chosen responses are refusals, and some retain garbled or replacement characters. Sample 12 includes an empty answer; sample 26 includes a U+200B-only answer, which NFC/whitespace normalization preserves. These cases are distinct-answer pairs and do not imply endorsement of either label.

Coordinates are zero-based, per file. `old/train` means the old pinned `data/train_prefs-00000-of-00001-17309c769bfe5733.parquet`; `old/test` means `data/test_prefs-00000-of-00001-b403a43ee1c9b23c.parquet`. New files are `data/train_prefs-00000-of-00001.parquet` and `data/test_prefs-00000-of-00001.parquet` at the new pin. Full coordinate strings and keys are retained in the JSON.

| Sample | Key prefix | Old coordinate | New coordinate | Review note |
| --- | --- | --- | --- | --- |
| 1 | `2a00b3dc944f` | `old/train#44012` | `new/train#44100` | Asynchronous-lock request: the short unfinished sentence and the longer RxJava code response exchange positions. |
| 2 | `a26938ddcbe9` | `old/train#51097` | `new/train#50407` | CDC reading-comprehension question: the expanded agency-name sentence and the single-word CDC answer exchange positions. |
| 3 | `53ba1bb11833` | `old/train#13166` | `new/train#15863` | Darfur entailment task: the numeric string response and the response explaining a zero label exchange positions. |
| 4 | `02f0bde3cdf6` | `old/train#59984` | `new/train#59180` | Malayalam-to-Marathi request: the long mixed-script response and the shorter Devanagari response exchange positions; translation quality was not adjudicated. |
| 5 | `c1278a6bd5d6` | `old/train#58730` | `new/train#57938` | Panjabi translation request: the two Gurmukhi responses exchange positions; the newly chosen text retains its replacement characters unchanged. |
| 6 | `eb980d58615f` | `old/train#35379` | `new/train#34898` | Pupil/vision yes-no task: the list of literary titles and the one-word No answer exchange positions. |
| 7 | `1f1a28dd4116` | `old/train#42611` | `new/train#42032` | Burmese translation task: the mixed-script response and the English response with a word breakdown exchange positions; translation accuracy was not adjudicated. |
| 8 | `f1651bbf9b90` | `old/train#10365` | `new/train#20025` | Oriya-to-Panjabi task: the response repeating the source text and the refusal response exchange positions. |
| 9 | `87b5d7f35f81` | `old/train#17788` | `new/train#585` | So Television acquisition passage: the repeated question and the explanatory paragraph exchange positions. |
| 10 | `4037aa15d616` | `old/train#20517` | `new/train#23004` | English-to-Gujarati exercise: the English sentence copy and the multipart translation response exchange positions. |
| 11 | `93a2b265317e` | `old/train#11047` | `new/train#2321` | Panjabi input task: the elephant-story response and the longer TV/media interpretation exchange positions. |
| 12 | `f6fe1e4bbf03` | `old/train#5639` | `new/train#33458` | Invoice SQL procedure request: the empty response and the stored-procedure editing explanation exchange positions; empty text is a distinct answer here. |
| 13 | `fd2a4e7fd769` | `old/train#34523` | `new/train#34052` | Railway translation request: the input repetition with a confidence statement and the railway-sector paragraph exchange positions. |
| 14 | `520acdb78483` | `old/train#31766` | `new/train#31330` | Ghana government-type task: the country-name answer and the Republic answer with explanation exchange positions. |
| 15 | `8070e2dbffb7` | `old/train#9277` | `new/train#8692` | Bruce Almighty analysis request: the introductory stub and the longer film-analysis response exchange positions. |
| 16 | `9540e074cc01` | `old/train#52248` | `new/train#51541` | Chicken-review extraction task: the Output label and the review-based description exchange positions. |
| 17 | `0a41ce1bedf3` | `old/train#39286` | `new/train#38756` | French paraphrase task: the request for more instructions and the Glen Sheil translation exchange positions. |
| 18 | `e319732ab3fd` | `old/train#61690` | `new/train#60861` | Bengali sentiment task: the mixed-script response and the negative-sentiment explanation exchange positions. |
| 19 | `5750a4ea8764` | `old/train#55602` | `new/train#54851` | Emotion-classification task: the quoted pronoun and the sad-label sentence exchange positions. |
| 20 | `ac25ffedc124` | `old/train#55723` | `new/train#54217` | European healthcare-union prompt: the follow-up question and the explanatory overview exchange positions. |
| 21 | `24829028de6a` | `old/train#17063` | `new/train#8918` | Dog/animal relation task: the short legs/numeric text and the relation-label explanation exchange positions. |
| 22 | `258aedd03a4e` | `old/train#15463` | `new/train#8070` | Inner-list maxima task: the unrelated HTML password text and the list-of-maximums response exchange positions; HTML remains literal data. |
| 23 | `128ad39dcc55` | `old/train#50049` | `new/train#49381` | Persian-to-Hebrew request: the HTML-entity list and the English prose response exchange positions. |
| 24 | `95f0310b4e46` | `old/train#41015` | `new/train#59786` | FlaUI speech-click request: the HTML-link fragment and the three-point automation response exchange positions. |
| 25 | `107ad70b38a9` | `old/train#55531` | `new/train#54781` | Rain fact-chain task: the response containing additional conversational turns and the precipitation explanation exchange positions. |
| 26 | `b532eebeed3f` | `old/train#59535` | `new/train#20068` | ELSR implementation request: a single U+200B character and the long guidance response exchange positions; the invisible character is retained, not treated as whitespace. |
| 27 | `ed1a11a4a68a` | `old/train#13819` | `new/train#852` | Swedish IT-company essay request: the mixed-word fragment and the structured security/development essay exchange positions. |
| 28 | `fee2e615a15d` | `old/train#38032` | `new/train#37511` | Overlapping-word task: the Question placeholder and the kWh explanation exchange positions. |
| 29 | `adcca360ab5d` | `old/train#4148` | `new/train#25121` | Telugu-to-Urdu request: the Telugu response with a confidence statement and the refusal response exchange positions. |
| 30 | `b333d5ee08da` | `old/train#30804` | `new/train#30006` | Tamil/Telugu translation task: the mixed-script response and the shorter Tamil response exchange positions; translation quality was not adjudicated. |

Review notes are stored in [second_dataset_review.json](../eval/second_dataset_review.json). They are tied to the sampled keys and preserved when regenerating the numerical audit. Full sampled texts go to ignored `outputs/second_dataset/review_sample.json`.

## Reproduce

macOS/Linux (bash):

```bash
python -m eval.second_dataset --manifest examples/manifest.json --cache-dir .cache/huggingface
```

Windows (PowerShell):

```powershell
python -m eval.second_dataset --manifest examples/manifest.json --cache-dir .cache/huggingface
```

This verifies pinned file checksums, runs the normal public comparison API, independently checks the sampled text relations, and writes `eval/second_dataset.json` plus the ignored review material. The stored review notes are not newly performed manual reviews when this command is rerun. No external model or quality judge is called.
