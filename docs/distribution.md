# Source archive review

| Release | Compressed bytes | Decimal MB | Files |
| --- | ---: | ---: | ---: |
| 0.3.0 | 10,709,010 | 10.71 | 192 |
| 0.3.1 | 9,240,797 | 9.24 | 111 |

Reduction: 1,468,213 bytes (13.71%). The 0.3.0 release files were not replaced.

The old archive included full evaluation outputs, the 3.11 MB audit manifest,
the HTML sample, a 1.02 MB watcher list, publication material and the redundant
1.38 MB legacy Orca export. These are uncompressed sizes and stay in the Git
repository; they are excluded from the new archive.

The archive keeps package code, tests, small test fixtures and imported test
helpers, build metadata, README, LICENSE and CHANGELOG. The five runtime
registries and their index remain unchanged: 52,344 entries available offline.
Their hashes dominate the remaining compressed size. A source archive is for
building and testing the package; reproducing the full audit or deploying the
watcher requires a source checkout with its evidence and watchlist.

The wheel is built from the sdist. Both archives pass strict Twine checks;
archive inspection verifies scope, runtime registry checksums and entry counts.
[Release verification](releases.md) records the clean environment checks and URLs.
