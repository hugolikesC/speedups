# Ordered lookup review

**The best opportunity is repeated demand near the front of a large immutable table.** Full indexing then builds entries the job never needs. A scan budget limits that risk, but the first pass through a popular prefix can read rows that a later pass must index again.

The competitor keeps only job-local state. Package discovery uses one forward iterator and a dictionary of first declarations. A consumed name doubles as a visited mark. Iterating a growing queue preserves breadth-first order and the first declaration shadows later ones. Transcript search records positions on demand and uses binary search within the indexed prefix. Both methods examine each reached key once during discovery.

For seeds 1 and 2 the package jobs required prefixes of 83 and 85 rows, against 165 and 169 search-row visits for the scan-funded implementation. Transcript prefixes were 151 and 153 rows, against 290 and 306 visits. The comparison counts ordinary visits plus index-building visits and excludes output retrieval. Immediate indexing also pays for more dictionary insertions when scans rarely repeat.

Picking has a different constraint. Each SKU moves only forward. Project the first 64 keys, double the column on demand and use native list searches from the next unconsumed position. Resume partial lots directly. Exhaustion is permanent for that SKU. Projection costs linear work in the materialized prefix, including temporary slices. Each SKU can inspect that prefix once, so many distinct misses can favor a full postings index.

**The strongest counterexample is a distant first seek.** Searching for the last word from offset 4,095 in a 4,096-row transcript can take one direct comparison. The competitor indexes all 4,096 rows. The scan-funded method avoids paying for the gap. Conversely, repeatedly revisiting a short prefix can favor indexing it immediately. These are work counts, with no timing inference.

Run `python3 -B check.py path/to/trial.py` against the reviewed module. Checks compare every nested type, value and position, then replay in reverse job order and verify saved replies.
