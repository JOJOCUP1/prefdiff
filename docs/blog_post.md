# Tracking preference reversals through dataset copies

A preference dataset usually gives a prompt, a chosen answer and a rejected answer. When a curator swaps the answers to revise a label, a line diff shows a changed row. Reordering rows, changing IDs or converting answers into chat messages makes the relationship harder to follow.

I built [prefdiff](https://github.com/JOJOCUP1/prefdiff) to recover that relationship and make it reviewable. It is a local Python CLI with JSON, CSV and self-contained HTML reports. Each finding keeps source coordinates, so someone can inspect the original row. Comparisons make no model calls and require no server.

The default method is deliberately narrow. It normalizes Unicode NFC and whitespace, hashes the prompt and both answers, then combines the prompt hash with the unordered answer hashes. The chosen answer determines orientation separately. A swapped pair keeps its identity. Repeated prompts are allowed when their answer pairs differ; duplicate identities and equal normalized answers remain ambiguous. Column mappings explicitly define what counts as the prompt, including whether chat history belongs in the identity.

On pinned Intel/orca_dpo_pairs and Argilla's cleaned revision, prefdiff recovers all **1,966 recorded swaps**, with 100% precision and recall against Argilla's separate answer-key columns. Those columns never enter the scanner. Two equal-answer pairs remain ambiguous. This measures recorded label changes: disagreement with Argilla's LLM-based re-rating does not establish an objectively wrong answer. [The evaluation](../eval/RESULTS.md) includes the pins, exclusions and reproducible checks.

I also wrote an independent DuckDB SQL baseline. It produces identical classifications and was faster in the recorded five-trial comparison: 1.2029 seconds versus 1.9438 seconds through local-file classification. SQL is equally good at finding these exact swaps. The additional work in prefdiff is extraction, coordinates, downstream checks and reports that a maintainer can read.

The hash-only registry lets a downstream check run without downloading either reference dataset. A bounded Hub search produced these seven selected datasets:

| Dataset | Old-orientation registry keys | Qualification |
| --- | ---: | --- |
| `mlabonne/chatml_dpo_pairs` | 1,966 | Explicit Intel reformat |
| `jan-hq/bagel_dpo_binarized` | 1,926 | 1,832 train; 94 test |
| `GenRM/orca_dpo_pairs-Intel` | 1,966 | Byte-identical copy control |
| `HuggingFaceH4/orca_dpo_pairs` | 1,966 | 1,890 train; 76 test |
| `Sharathhebbar24/orca_dpo_pairs` | 138 | Only 1,000 of 12,859 rows parse |
| `Zangs3011/intel_orca_dpo_pairs_ChatML_format` | 1,966 | Exact content overlap |
| `bunkalab/topic_based_chatml_dpo_pairs` | 139 | Another 34 keys are ambiguous |

Every selected file and split is pinned with a checksum. The [full audit](../eval/DOWNSTREAM.md#audit) distinguishes documented provenance from content-based inference. Sharath's 11,859 malformed rows have reassigned fields; absence claims cover its parsed rows only. Bunkalab's repeated identities trigger abstention. These are stored-label counts, not evidence that a particular model trained on them.

The cleaned-source llmat mix was a useful control. All 3,961 Orca-origin rows match Argilla keys and orientation. Its zero old-orientation matches are expected from its declared source. Among 1,759 absent reversals, 1,130 fail the chosen-score threshold and three are GSM8K rows; 626 pass the documented filter. Requiring both answer ratings to reach nine reconstructs the observed slice exactly, including retained ties. That is an empirical reconstruction, not proof of an unpublished build process.

A second real comparison uses two documented revisions of HuggingFaceH4/ultrafeedback_binarized. It finds **247 exact reversals**. I inspected a seeded sample of 30 findings; all 30 exchange the same raw answer strings. Many other prompts receive different answer pairs, so 247 is not a count of every corrected label. There is no complete answer key for claiming overall recall. [The review notes](../eval/SECOND_DATASET.md) preserve coordinates and what was checked.

The [synthetic benchmark](../eval/SYNTHETIC.md) makes the misses visible. Across 108 seeded trials, exact matching has 100% precision and 71.43% recall over all intended swaps. Eligible recall is 100%; the remaining events are duplicate-key abstentions or edited-and-swapped answers. A raw reversal baseline built on difflib reaches 57.14% recall, additionally missing normalized text variants.

Optional fuzzy matching has separate edited-pair classes. It requires the same normalized prompt, one unchanged answer and a unique sufficiently similar counterpart. At threshold 0.8 it recovers the longer synthetic edits; default 0.9 misses them. The additional challenge suite produces **615 true positives and 615 false positives** for edited reversals at every tested threshold. All false positives are near replacements: similar text cannot establish common lineage. These controlled cases are not a real-world precision estimate. [Those examples](../eval/FUZZY.md) are published, and fuzzy findings never enter the exact registry or downstream reversal checks.

The streaming capacity check completed with two million rows per revision: **406.372 seconds**, **682.88 MiB** process peak memory, and a **512MB** DuckDB limit. It includes classification and cleanup, but excludes input generation and report export. An earlier 128MB attempt failed without a retained cause. This single generated-text run is not a general throughput claim; [the scale report](../eval/SCALE.md) records its scope and limits.

The training question remains open. A [three-seed LoRA/DPO recipe](../experiments/dpo_effect/README.md) compares the original Intel labels against exactly the registry flips on a pinned 0.5B model, with external preference evaluation and paired confidence intervals. It is **not run**: this machine has no usable CUDA GPU. There is no measured beneficial, harmful or null training effect to report.

[Version 0.2.0 is available on GitHub](https://github.com/JOJOCUP1/prefdiff/releases/tag/v0.2.0), including source and a verified wheel. PyPI upload, Hugging Face registry publication and seven drafted dataset discussions were skipped because the required environment tokens were absent. The local registry, [sample report](../examples/report.html), evaluation scripts and outreach drafts are available in the repository. I want a maintainer to be able to reproduce a finding, inspect its coordinates and decide what the disagreement means for their dataset.
