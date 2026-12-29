# Can a fresh heading scanner beat the reference?

This follow-up compares fifteen implementations of one operation on in-memory Markdown text. Given an ordered tuple of pages, call `headings(text)` once per page and return a tuple of complete heading tuples. Include every page, including pages with no headings. This is a scanner study. Link resolution, caching by URL and reusing an answer across files are outside the operation.

## Fixed population and split

Use all 2,983 Markdown paths in speedups revision `c6df6b581edf1bdd4b9f9fbedf5dd04d752cb649`, 15,402,531 bytes. Check [the original manifest](../real-docs/corpus.json) and source bytes, sort by ASCII path, then decode the bytes as UTF-8 without translating line endings. Assign each path to development if the SHA-256 digest of its original bytes, interpreted as a big-endian integer, has remainder zero modulo three. All others go to confirmation. Equal blobs must stay together and each path still contributes its own page. The manifest yields 980 development pages and 2,003 confirmation pages with no equal blobs between them.

The holdout is for timing and selection. These texts were already public and share a repository, authorship conventions and templates. A difference on these pages need not transfer to unrelated projects. Keep the actual confirmation texts out of every candidate process until the selection is frozen. Registration may read and fingerprint both sets with the independent oracle.

## Exact operation

Use just the `re` import, `MARKER` assignment and `headings` function from the [original workload](../real-docs/workload.py) as Reference. The other arms are DA through DO in letter order. Each receives the original page strings. No arm receives expected answers, labels, paths, corpus statistics or preprocessed text.

* Split on LF only. Up to three leading spaces are allowed. Outside a fence, a run of at least three backticks or at least three tildes opens a fence even with other text on the line. Only the same character repeated at least as many times and followed solely by spaces or tabs closes it. An unterminated fence hides the remainder.
* Outside fences, accept one to six initial hashes followed by a space, tab or line end. Remove surrounding spaces and tabs. Remove a final run of hashes only if the entire title consists of hashes or the run follows a space or tab. Trim any newly exposed trailing spaces and tabs. A carriage return is ordinary text. Preserve exact integer levels and string titles, empty titles, duplicates, order, inline markup and Unicode.
* Check exact built-in tuple and element types and every value against a separate line-based implementation. Before timing, test all arms without a clock in fresh processes on both builds. The fixed probe includes duplicate and empty pages, missing final LF, malformed fences, Unicode, carriage returns, long marker runs, near misses and deterministic mixtures. Synthetic tests guard the contract but cannot prove equivalence on every string.

## Lock and isolation

Before any timings freeze the plan, harness, oracle, source manifest, Reference and all fifteen reviewed submissions with SHA-256. Retain the source for each slot. The operator must audit sources for the submission rules before running them. Only `re` may be imported. No I/O, lookup of corpus answers, shared state across requests, reflection or hidden setup. The harness is for trusted, audited code. Process isolation is for measurement and fault containment.

Use regular GIL CPython 3.13 and 3.15 on one arm64 Mac with automatic garbage collection enabled and `PYTHONHASHSEED=391627`. Run one child at a time, with no site processing or bytecode writes. Supply source bytes and decoded pages before the clock. Check that `re` is absent. Collect garbage before dispatch. Each child starts its own `perf_counter_ns` immediately before making the module namespace, compiling the source and executing it. Charge imports, regex compilation, all scanner calls and construction of the complete outer tuple. Stop before validation and serialization. No pilot, warmup, precompiled entry or previous call in the child. Interpreter startup, loading the supplied data, parent work and process exit are excluded. The operating system may retain file caches.

A child has a five-second wall deadline including startup and output transport. Keep timeouts, worker failures, exceptions, type failures and wrong answers visible. A failed probe on either build excludes the arm on both. A failed measured call invalidates that arm's stage on that build and cancels its remaining calls on that build. Keep the scheduled slots as explicit omissions. No substitution, trimming, rerun or adjustment. A missing Reference invalidates its comparisons. No selection if Reference is incomplete on either development build. An invalid confirmation pair makes the primary verdict inconclusive.

## Development and frozen choice

For each build use sixteen rounds on the full development panel. Index the arms Reference, DA, …, DO from zero. Start from `0, 1, 15, 2, 14, 3, 13, 4, 12, 5, 11, 6, 10, 7, 9, 8`. Add the zero-based round number modulo sixteen to each index. Reverse each order on 3.15. With all arms present, every arm occupies every position once and each ordered neighbor pair occurs once per build. Do not move later slots to fill a failure.

Within each round divide Reference nanoseconds by the candidate nanoseconds. Above one favors the candidate. For each build take the median of those paired ratios, averaging the two central ratios exactly. To qualify, a candidate must pass both probes and all development observations on both builds. Choose the highest lower build median, then the highest other build median, then the earliest slot alphabetically. Use exact rational arithmetic for all selection and win decisions. Choose even if all candidates lose. If none qualify, report that outcome and stop.

Write and publish a choice record binding both probe records, both development records and the full eligible ranking before confirmation. No second finalist, replacement, changed code or revised threshold after this point.

## Primary held-out comparison

On the confirmation panel run twelve fresh pairs per build with only Reference and the frozen choice. Reference runs first on even zero-based rounds on 3.13 and odd rounds on 3.15. Report both paired medians. **A gain requires both confirmation medians strictly above one.** A complete pair of builds missing that criterion does not demonstrate a gain under this rule.

Publish both raw stages, failures, each complete arm's duration range and median, paired wins, ties and losses, paired ratio range and median for each build. Keep exploratory development results separate from confirmation. These are repeated measurements on two fixed panels, with no claim of statistical independence. An offline check must reconstruct the locks, schedules, answer fingerprints, selection and tables. A separate replay computes exact answers with the clock disabled. Neither check independently authenticates a recorded duration.
